"""미리보기나 실제 사이트를 브라우저로 열어 테마의 화면을 검사한다. 읽기만 한다. --cart 를 줄 때만 상품 하나를 담았다가 비운다.

    python tools/check_site.py <사이트 주소> --theme <테마 폴더 이름> [--cart | --no-shop] [--dark] [--engine webkit|firefox] [--shots <폴더>] [--page <주소> ...]

홈, 게시판 목록·글, 갤러리 게시판, 분류 목록, 상품 상세, 장바구니, 로그인, 회원가입 같은 화면을 스스로 찾아 폭 375·768·1440 에서 본다.
첫 화면은 1024·1280 도 보고, 분류 목록은 리스트형 보기를, 상품 상세는 탭을, 회원가입은 약관에 동의한 뒤의 화면을 열어 본다.
화면마다 글 제목·상품 이름·닉네임을 브라우저 안에서만 긴 글로 바꿔 한 번 더 재고, 새로 생긴 문제를 「(긴 글)」로 알린다(long_text.py).
어두운 화면이 있는 테마는 --dark 로 한 번 더 돌린다. 로그인해야 보이는 화면은 check_member.py 가 본다.
--engine 은 여는 브라우저를 바꾼다(webkit 은 사파리 계열). 다 만든 뒤 두 엔진으로 한 번씩 더 돌린다.
쇼핑몰을 쓰지 않는 사이트는 --no-shop 으로 쇼핑몰 화면을 뺀다. 손님이 쓸 수 있는 게시판이면 글쓰기 화면도 본다(쓰지는 않는다).
첫 화면에 --theme 의 테마가 나오지 않으면(주소나 포트가 틀렸거나 다른 테마가 켜진 사이트) 다른 화면을 열지 않고 오류로 멈춘다.
오류가 하나라도 있으면 1 로 끝난다.
"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit

from check_theme import LIGHT_PAGE, NEAR_WHITE
from console import use_utf8
from long_text import MEASURE, measure_long

WIDTHS = (1440, 768, 375)
MIDDLE_WIDTHS = (1280, 1024)  # 머리의 메뉴와 첫 화면의 격자가 바뀌는 폭. 첫 화면에서만 더 본다
WINDOW_WIDTHS = (640, 375)  # 코어가 작은 새 창으로 여는 화면
WINDOW = re.compile(r"^/(?:bbs/(?:memo|point|scrap|profile|formmail)|shop/(?:coupon\.|orderaddress|item(?:use|qa)form))")
HEIGHT = 900
SETTLE_MS = 250
LONG = "(긴 글)"  # 이름을 긴 글로 바꿔 잰 결과에 붙이는 표시
ENGINES = ("chromium", "webkit", "firefox")  # webkit 은 사파리(아이폰의 모든 브라우저)와 같은 엔진이다
# 코어의 편집기가 unload 를 써서 새 크롬이 글쓰기 화면마다 적는 말. 화면은 멀쩡하고 테마가 고칠 수 없다
CORE_CONSOLE = "Permissions policy violation: unload is not allowed"
ORDER_TIMEOUT_MS = 90000  # 주문서는 결제사의 스크립트를 바깥에서 불러와 첫 접속에 오래 걸릴 수 있다
ADD_TIMEOUT_MS = 8000
SHOWN_TIMEOUT_MS = 5000  # 첫 화면이 다른 주소로 넘기는 사이트는 넘어간 화면까지 기다려야 테마가 보인다
IMAGE_TIMEOUT_MS = 8000
PHONE_AGENT = "Mozilla/5.0 (Linux; Android 14; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36"
ERROR, WARN = "오류", "주의"
FEW_LETTERS = 300  # 밝은 바탕의 글이 이보다 적은 화면(로그인 상자)은 바탕색을 따지지 않는다
SAME_PAGES = 3  # 머리나 꼬리의 같은 문제가 이보다 많은 화면에서 나오면 한 줄로 묶어 알린다
# 문제가 난 요소까지 적는 것만 묶는다. PHP 오류나 HTTP 500 은 말이 같아도 화면마다 까닭이 다르다
SAME_PLACE = {"overflow", "cut-off", "squeezed", "faint", "weak", "stretched", "overlap", "covered", "beneath", "broken", "spill", "gone", "edge", "off-tone", "font", "image"}
# 글자로 나온 PHP 오류. 본문 글이 우연히 맞지 않게 파일과 줄 번호까지 본다
PHP_ERROR = re.compile(r"(?:Warning|Notice|Deprecated|Fatal error|Parse error)</?b?>?:.{0,400}? on line ", re.S)
REGISTER = "/bbs/register.php"
FIXED_PAGES = ["/", "/bbs/faq.php", "/bbs/qalist.php", "/bbs/new.php", "/bbs/search.php?sfl=wr_subject&stx=test",
               "/bbs/login.php", REGISTER, "/bbs/password_lost.php", "/content/company", "/bbs/content.php?co_id=privacy"]
SHOP = r"^/shop/"
SHOP_PAGES = ["/shop/", "/shop/listtype.php?type=1", "/shop/cart.php", "/shop/search.php?q=%EC%83%81%ED%92%88",
              "/shop/orderinquiry.php", "/shop/itemuselist.php", "/shop/itemqalist.php", "/shop/couponzone.php"]
# 홈에서 첫 링크를 찾아 들어가 보는 화면
DISCOVER = [r"/shop/item\.php\?it_id=|/shop/(?!list-|type-)[^/?.]+$", r"/shop/list\.php\?ca_id=|/shop/list-", r"/bbs/board\.php\?bo_table=\w+$",
            r"/bbs/board\.php\?bo_table=\w+&wr_id=\d+"]
# 결과가 있는 검색 화면을 보려고, 열어 본 글과 상품의 제목(코어가 붙이는 이름)에서 첫 낱말을 가져다 찾는다
TITLES = "() => [...document.querySelectorAll('#sit_title, .bo_v_tit')].map(e => e.textContent.trim())"
SEARCH = [(DISCOVER[3], "/bbs/search.php?sfl=wr_subject&stx="), (DISCOVER[0], "/shop/search.php?q=")]
ITEM, LIST, BOARD, POST = DISCOVER
# 게시판 그룹 화면은 화면의 링크로는 잘 이어지지 않아, 새글 화면의 그룹 고르개에서 주소를 만든다
GROUP = r"/bbs/group\.php\?gr_id="
GROUPS = "() => [...document.querySelectorAll('select[name=gr_id] option')].filter(o => o.value).map(o => new URL('/bbs/group.php?gr_id=' + encodeURIComponent(o.value), location.href).href)"
# 화면이 부르는 스타일의 테마. 링크나 그림의 주소에 이름만 나온 것은 세지 않는다
THEMES = r"""() => [...new Set([...document.querySelectorAll('link[rel~=stylesheet][href]')].map(e => e.href.match(/\/theme\/([^/]+)\//)).filter(Boolean).map(m => m[1]))]"""
SCHEME = "() => matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'"  # 지금 보고 있는 화면이 밝은 쪽인지
MAX_PEEKS = 12  # 살 수 있는 상품, 읽을 수 있는 글, 갤러리 게시판을 찾느라 열어 보는 화면 수
WORD = re.compile(r"[가-힣A-Za-z]{2,}")



@dataclass(frozen=True)
class Finding:
    level: str
    code: str
    page: str
    detail: str


def pale_ground(grounds: list) -> str:
    """밝은 화면의 글이 흰 바탕보다 색이 도는 옅은 바탕에 더 많으면 그 가운데 가장 많이 쓴 색. 아니면 빈 글자.

    grounds: [[빨강, 초록, 파랑], 글자 수] 의 목록. 어두운 화면과 글이 몇 줄뿐인 화면은 가리지 않는다.
    """
    light = [(color, count) for color, count in grounds if sum(color) / 3 >= LIGHT_PAGE]
    pale = [(color, count) for color, count in light if min(color) < NEAR_WHITE]
    on_light, on_pale = sum(count for _, count in light), sum(count for _, count in pale)
    if on_light < FEW_LETTERS or on_light * 2 < sum(count for _, count in grounds) or on_pale * 2 <= on_light:
        return ""
    return "#" + "".join(f"{round(channel):02x}" for channel in max(pale, key=lambda item: item[1])[0])


def judge(page: str, width: int, seen: dict, theme: str) -> list[Finding]:
    """한 화면을 한 폭에서 잰 값으로 문제를 가른다."""
    where = f"{page} @{width}"
    found = []
    if seen["overflow"] > 1:
        found.append(Finding(ERROR, "overflow", where, f"가로로 {seen['overflow']}px 넘칩니다: {', '.join(seen['wide']) or '요소를 못 찾음'}"))
    elif seen["wide"]:
        found.append(Finding(WARN, "cut-off", where, f"화면 밖에 걸친 요소: {', '.join(seen['wide'])}"))
    if seen["squeezed"]:
        found.append(Finding(ERROR, "squeezed", where, f"글이 좁은 칸에 세로로 눌렸습니다: {', '.join(seen['squeezed'])}"))
    if seen["faint"]:
        found.append(Finding(ERROR, "faint", where, f"글자색이 바탕색과 거의 같아 읽히지 않습니다: {', '.join(seen['faint'])}"))
    if seen["weak"]:
        found.append(Finding(WARN, "weak", where, f"글자가 흐려 읽기 어렵습니다(명암비 3 미만): {', '.join(seen['weak'])}"))
    if pale := pale_ground(seen.get("grounds", [])):
        found.append(Finding(WARN, "tinted-text", where, f"본문의 글이 흰 바탕보다 옅은 색 바탕({pale})에 더 많이 놓였습니다. 글이 많은 구역을 흰 바탕으로 바꾸세요"))
    if seen.get("twice"):
        found.append(Finding(WARN, "twice", where, f"빈 칸을 두 번 알립니다(화면의 안내와 코어의 알림 창). required 대신 aria-required 를 쓰세요: {', '.join(seen['twice'])}"))
    if seen["stretched"]:
        found.append(Finding(ERROR, "stretched", where, f"사진의 비율이 찌그러졌습니다: {', '.join(seen['stretched'])}"))
    if seen["vanished"]:
        found.append(Finding(ERROR, "vanished", where, f"본문에 쓴 글이 보이지 않습니다(글자 크기 0): {', '.join(seen['vanished'])}"))
    if seen["overlap"]:
        found.append(Finding(ERROR, "overlap", where, f"글 위에 글이 겹쳤습니다: {', '.join(seen['overlap'])}"))
    if seen["covered"]:
        found.append(Finding(ERROR, "covered", where, f"단추나 사진이 글을 가렸습니다: {', '.join(seen['covered'])}"))
    if seen["beneath"]:
        found.append(Finding(ERROR, "beneath", where, f"본문의 맨 위가 머리 밑에 가렸습니다: {', '.join(seen['beneath'])}"))
    if seen["broken"]:
        found.append(Finding(WARN, "broken", where, f"짧은 낱말이 두 줄로 끊겼습니다: {', '.join(seen['broken'])}"))
    if seen["spill"]:
        found.append(Finding(ERROR, "spill", where, f"내용이 상자 밖으로 흘러나왔습니다(높이를 고정했는지 보세요): {', '.join(seen['spill'])}"))
    if seen.get("gone"):
        found.append(Finding(ERROR, "gone", where, f"긴 이름에 밀려 옆의 글이 사라졌습니다: {', '.join(seen['gone'])}"))
    if seen["edge"]:
        found.append(Finding(WARN, "edge", where, f"본문의 양옆 여백을 넘어간 상자: {', '.join(seen['edge'])}"))
    if seen["offTone"]:
        found.append(Finding(WARN, "off-tone", where, f"테마의 색에 없는 색 계열: {', '.join(seen['offTone'])}"))
    if seen["fonts"]:
        found.append(Finding(WARN, "font", where, f"Pretendard 가 아닌 글자: {', '.join(seen['fonts'])}"))
    if seen["images"]:
        found.append(Finding(ERROR, "image", where, f"그림이 깨졌습니다: {', '.join(seen['images'])}"))
    others = [name for name in seen["themes"] if name != theme]
    if others:
        found.append(Finding(ERROR, "theme", where, f"다른 테마의 스타일을 씁니다: {', '.join(others)}"))
    if seen["coreSkins"]:
        found.append(Finding(WARN, "core-skin", where, f"테마 밖의 스킨을 씁니다: {', '.join(seen['coreSkins'])}. 관리자의 스킨 설정에서 (테마) 스킨을 고르세요"))
    if seen["header"] and seen["h1"] != 1:
        found.append(Finding(WARN, "h1", where, f"h1 이 {seen['h1']}개입니다"))
    return found


def judge_both(browser_page, page: str, width: int, theme: str) -> list[Finding]:
    """열려 있는 화면을 그대로 한 번, 이름을 긴 글로 바꿔 한 번 잰다."""
    found = judge(page, width, browser_page.evaluate(MEASURE), theme)
    long = measure_long(browser_page)
    return found + (judge(f"{page} {LONG}", width, long, theme) if long else [])


def merge_widths(findings: list[Finding]) -> list[Finding]:
    """폭과 상관없는 같은 문제는 한 번만 알린다."""
    merged, order = {}, []
    for f in findings:
        page, _, width = f.page.partition(" @")
        key = (f.level, f.code, page, f.detail)
        if key not in merged:
            order.append(key)
            merged[key] = []
        merged[key].append(width)
    return [Finding(level, code, f"{page} @{'·'.join(merged[(level, code, page, detail)])}", detail) for level, code, page, detail in order]


def matching(hrefs: list[str], base: str, pattern: str) -> list[str]:
    """화면의 링크 가운데 이 사이트의 한 종류 주소를 나온 차례대로 겹치지 않게 낸다."""
    host = urlsplit(base).netloc
    parts = [urlsplit(href) for href in hrefs]
    paths = [p.path + (f"?{p.query}" if p.query else "") for p in parts if p.netloc == host]
    return [path for path in dict.fromkeys(paths) if re.search(pattern, path)]


def discover(hrefs: list[str], base: str) -> list[str]:
    """화면의 링크에서 종류마다 하나씩 골라 주소를 낸다."""
    return [found[0] for pattern in DISCOVER if (found := matching(hrefs, base, pattern))]


def search_pages(titles: list[tuple[str, str]]) -> list[str]:
    """(주소, 제목) 목록에서 글과 상품의 제목을 골라, 결과가 나올 검색 화면의 주소를 낸다."""
    pages = []
    for pattern, address in SEARCH:
        word = next((found.group() for path, title in titles if re.search(pattern, path) and (found := WORD.search(title))), None)
        if word:
            pages.append(address + quote(word))
    return pages


def page_path(text: str) -> str:
    """--page 로 받은 값을 사이트 안의 주소로 바꾼다. 앞의 / 는 없어도 된다(Git Bash 는 / 로 시작하는 값을 폴더로 바꾼다)."""
    parts = urlsplit(text)
    path = parts.path if parts.netloc else text.split("?")[0]
    query = parts.query if parts.netloc else text.partition("?")[2]
    return "/" + path.lstrip("/") + (f"?{query}" if query else "")


def widths_for(path: str) -> tuple[int, ...]:
    if WINDOW.search(path):
        return WINDOW_WIDTHS
    # 주문서는 두 칸으로 나뉘는 1024px 에서 왼쪽 칸이 가장 좁다
    many = path in ("/", "/shop/") or path.startswith("/shop/orderform.php")
    return tuple(sorted({*WIDTHS, *MIDDLE_WIDTHS}, reverse=True)) if many else WIDTHS


def load_images(browser_page) -> None:
    """화면에 가까워져야 불러오는 그림도 지금 불러온다. 기다리지 않으면 깨진 그림을 놓치고 화면 그림에는 빈칸으로 남는다."""
    from playwright.sync_api import TimeoutError as PlaywrightTimeout

    browser_page.evaluate("() => document.querySelectorAll('img[loading=lazy]').forEach(e => { e.loading = 'eager'; })")
    try:
        browser_page.wait_for_function("() => [...document.images].every(e => e.complete)", timeout=IMAGE_TIMEOUT_MS)
    except PlaywrightTimeout:
        pass  # 느린 그림 하나 때문에 화면 검사를 그만두지 않는다


def without_values(text: str) -> str:
    """주소에서 회원의 아이디와 이름, 주문의 열쇠를 가린다. 결과와 그림은 보고나 자동 시험의 기록에 옮겨지기 쉽다."""
    return re.sub(r"\b(\w*mb_id|name|uid)=[^&\s)]+", r"\1=…", text)


def shot_name(path: str) -> str:
    """화면 그림의 파일 이름. 어느 화면인지는 남기고 누구의 화면인지는 뺀다."""
    return re.sub(r"[^\w]+", "_", re.sub(r"\bod_id=\d+", "od_id", without_values(path))).strip("_") or "home"


def measure_widths(browser_page, path: str, theme: str, shots: Path | None) -> list[Finding]:
    """지금 열려 있는 화면을 폭마다 잰다."""
    measured = []
    load_images(browser_page)
    for width in widths_for(path):
        browser_page.set_viewport_size({"width": width, "height": HEIGHT})
        browser_page.wait_for_timeout(SETTLE_MS)
        measured += judge_both(browser_page, path, width, theme)
        if shots:
            browser_page.screenshot(path=str(shots / f"{shot_name(path)}-{width}.png"), full_page=True)
    return merge_widths(measured)


def measure_states(browser_page, path: str, theme: str, shots: Path | None) -> list[Finding]:
    """처음에는 숨어 있는 모습을 눌러서 잰다: 상품 목록의 리스트형 보기, 상품 상세의 둘째 탭부터."""
    from playwright.sync_api import Error as PlaywrightError

    def press(button, label: str) -> list[Finding] | None:
        """누른다. 테마가 뺀 단추면 None, 누르지 못했으면 그 까닭을 낸다."""
        browser_page.set_viewport_size({"width": WIDTHS[0], "height": HEIGHT})
        if not button.count() or not button.is_visible():
            return None
        try:
            button.click(timeout=ADD_TIMEOUT_MS)
        except PlaywrightError as error:
            return [Finding(WARN, "state", f"{path} ({label})", f"단추를 누르지 못해 재지 못했습니다: {str(error).splitlines()[0]}")]
        browser_page.evaluate("() => scrollTo(0, 0)")
        return []

    def opened(button, label: str) -> list[Finding]:
        failed = press(button, label)
        return measure_widths(browser_page, f"{path} ({label})", theme, shots) if failed == [] else failed or []

    found = opened(browser_page.locator("#container .sct_lst_list").first, "리스트형 보기")
    if found == [] or found[0].code != "state":
        # 코어가 고른 보기를 쿠키로 기억해, 두면 뒤의 목록도 이 모습으로 나온다
        found += press(browser_page.locator("#container .sct_lst_gallery").first, "격자 보기로 되돌리기") or []
    tabs = browser_page.locator("#sit_tab .tab_tit button")
    for index in range(1, tabs.count()):
        found += opened(tabs.nth(index), f"탭 {index + 1}")
    return found


def measure_register_form(browser_page, theme: str, shots: Path | None) -> list[Finding]:
    """약관에 동의하면 나오는 가입 정보 화면을 잰다. 가입은 하지 않는다."""
    from playwright.sync_api import Error as PlaywrightError

    label = f"{REGISTER} (동의한 뒤)"
    browser_page.set_viewport_size({"width": WIDTHS[0], "height": HEIGHT})
    if not browser_page.locator("#fregister").count():
        return []
    try:
        # 그림으로 바꾼 체크 칸은 눌리지 않는 테마가 있어 값을 직접 넣는다
        browser_page.evaluate("() => document.querySelectorAll('#fregister input[name^=agree]').forEach(e => { e.checked = true; })")
        with browser_page.expect_navigation(wait_until="load", timeout=ADD_TIMEOUT_MS):
            browser_page.locator("#fregister [type=submit]").first.click(timeout=ADD_TIMEOUT_MS)
    except PlaywrightError as error:
        return [Finding(WARN, "state", label, f"약관에 동의하고 넘어가지 못해 재지 못했습니다: {str(error).splitlines()[0]}")]
    if not browser_page.locator("#fregisterform").count():
        return [Finding(WARN, "state", label, "가입 정보 화면이 나오지 않아 재지 못했습니다(본인확인을 먼저 하는 사이트일 수 있습니다)")]
    broken = [Finding(ERROR, "php", label, "PHP 경고나 오류가 화면에 나옵니다")] if PHP_ERROR.search(browser_page.content()) else []
    return broken + measure_widths(browser_page, label, theme, shots)


def measure_filled(browser_page, path: str, theme: str, shots: Path | None) -> list[Finding]:
    found = measure_widths(browser_page, path + "#담은_뒤", theme, shots)
    return [Finding(f.level, f.code, f.page.replace("#담은_뒤", " (담은 뒤)"), f.detail) for f in found]


class EngineMissing(Exception):
    """고른 브라우저를 열 수 없다"""


def open_browser(play, engine: str):
    """고른 엔진만 연다. 없다고 다른 것으로 바꿔 열면 보지 않은 것을 본 것처럼 알리게 된다."""
    try:
        return getattr(play, engine).launch()
    except Exception as error:
        raise EngineMissing(f"{engine} 을 열지 못했습니다. python -m playwright install {engine} 로 설치하세요: {str(error).splitlines()[0]}") from error


def phone_options(engine: str) -> dict:
    """휴대폰인 것처럼 여는 창의 설정. 파이어폭스는 is_mobile 을 받지 않는다."""
    options = {"user_agent": PHONE_AGENT, "viewport": {"width": WIDTHS[-1], "height": HEIGHT}, "has_touch": True}
    return options if engine == "firefox" else {**options, "is_mobile": True}


def measure_phone_order(browser_page, base: str, theme: str, shots: Path | None) -> list[Finding]:
    """휴대폰으로 열면 코어가 다른 주문서를 낸다. 같은 장바구니를 휴대폰인 것처럼 열어 잰다."""
    browser = browser_page.context.browser
    context = browser.new_context(
        **phone_options(browser.browser_type.name),
        reduced_motion="reduce", storage_state=browser_page.context.storage_state(), color_scheme=browser_page.evaluate(SCHEME))
    try:
        phone = context.new_page()
        phone.goto(urljoin(base, "/shop/orderform.php"), wait_until="load", timeout=ORDER_TIMEOUT_MS)
        phone.wait_for_timeout(SETTLE_MS)
        if not phone.locator(".sod_frm_mobile").count():
            return [Finding(WARN, "cart", "/shop/orderform.php (휴대폰)", "휴대폰용 주문서가 나오지 않아 재지 못했습니다")]
        if shots:
            phone.screenshot(path=str(shots / "shop_orderform_php_휴대폰.png"), full_page=True)
        return judge_both(phone, "/shop/orderform.php (휴대폰)", WIDTHS[-1], theme)
    finally:
        context.close()


def first_with(browser_page, base: str, paths: list[str], wanted: str, peeked: dict | None = None) -> str | None:
    """차례로 열어 보고 wanted(선택자)가 있는 첫 화면의 주소를 낸다. peeked 를 주면 열어 본 화면을 거기에 적어 다시 열지 않는다."""
    from playwright.sync_api import Error as PlaywrightError

    def shows(path: str) -> bool:
        try:
            browser_page.goto(urljoin(base, path), wait_until="domcontentloaded")
            return browser_page.query_selector(wanted) is not None
        except PlaywrightError:
            browser_page.wait_for_timeout(SETTLE_MS)  # 뒤늦게 뜨는 브라우저의 오류 화면이 다음 이동을 끊지 않게 기다린다
            return False

    peeked = {} if peeked is None else peeked
    for path in paths[:MAX_PEEKS]:
        if (path, wanted) not in peeked:
            peeked[path, wanted] = shows(path)
        if peeked[path, wanted]:
            return path
    return None


def item_to_buy(browser_page, base: str, items: list[str]) -> str | None:
    """고를 옵션 없이 바로 담을 수 있는 첫 상품. 없으면 까닭을 알릴 수 있게 첫 상품을 낸다."""
    return first_with(browser_page, base, items, "body:not(:has(select.it_option)) #sit_ov_btn .sit_btn_cart") or next(iter(items), None)


def next_pages(browser_page, base: str, hrefs: list[str], peeked: dict, shop: bool = True) -> list[str]:
    """링크에서 찾은 볼 화면. 글은 비밀글이 아닌 것으로 고르고, 목록의 짜임이 다른 갤러리와 글 목록 게시판, 손님이 쓸 수 있는 글쓰기, 게시판 그룹 하나를 더한다."""
    posts = matching(hrefs, base, POST)
    readable = first_with(browser_page, base, posts, "#bo_v", peeked)
    boards = matching(hrefs, base, BOARD)
    gallery, plain = (first_with(browser_page, base, boards, wanted, peeked) for wanted in ("#bo_gall", "#bo_list"))
    writable = first_with(browser_page, base, boards, "#container a[href*='/write.php?bo_table=']", peeked)
    found = [path for path in discover(hrefs, base) if shop or not re.search(SHOP, path)]
    group = first_with(browser_page, base, matching(hrefs, base, GROUP), ".lt_wr", peeked)  # 볼 게시판이 없는 그룹은 지나친다
    return [readable if readable and path == posts[0] else path for path in found] + [path for path in (gallery, plain, writable and writable.replace("board.php", "write.php"), group) if path]


def add_to_cart(browser_page, base: str, item: str, messages: list[str]) -> str | None:
    """상품을 담는다. 담지 못했으면 그 까닭을 돌려준다."""
    from playwright.sync_api import TimeoutError as PlaywrightTimeout

    browser_page.set_viewport_size({"width": WIDTHS[0], "height": HEIGHT})
    browser_page.goto(urljoin(base, item), wait_until="load")
    button = browser_page.query_selector("#sit_ov_btn .sit_btn_cart")
    if not button:
        return "담기 단추가 없습니다(품절이거나 전화 문의 상품)"
    try:
        with browser_page.expect_navigation(wait_until="load", timeout=ADD_TIMEOUT_MS):
            button.click()
    except PlaywrightTimeout:
        return f"담기를 눌러도 넘어가지 않습니다{': ' + messages[-1][:80] if messages else ''}. 옵션이 없는 상품을 --page 로 주세요"
    return None


def empty_cart(browser_page, base: str) -> list[Finding]:
    """담은 것을 비우고, 정말 비었는지 본다."""
    from playwright.sync_api import Error as PlaywrightError

    try:
        browser_page.set_viewport_size({"width": WIDTHS[0], "height": HEIGHT})
        browser_page.goto(urljoin(base, "/shop/cart.php"), wait_until="load")
        # 비우기 단추는 빈 장바구니에도 남아 있으므로, 비었는지는 코어의 빈 목록 표시로 본다
        button = browser_page.query_selector("button[onclick*='alldelete']")
        if button and not browser_page.query_selector(".empty_table"):
            with browser_page.expect_navigation(wait_until="load"):
                button.click()
            browser_page.goto(urljoin(base, "/shop/cart.php"), wait_until="load")
        if browser_page.query_selector(".empty_table"):
            return []
        reason = "비우기를 눌렀지만 상품이 남아 있습니다"
    except PlaywrightError as error:
        reason = str(error).splitlines()[0]
    return [Finding(ERROR, "cart-left", "/shop/cart.php", f"시험으로 담은 상품을 비우지 못했습니다. 관리자에서 확인하세요: {reason}")]


def measure_orders(browser_page, base: str, theme: str, shots: Path | None) -> list[Finding]:
    """담은 상품이 있는 장바구니, 주문서, 휴대폰용 주문서를 차례로 잰다."""
    browser_page.goto(urljoin(base, "/shop/cart.php"), wait_until="load")
    if browser_page.locator(".empty_table").count():
        return [Finding(WARN, "cart", "/shop/cart.php", "담기를 눌렀지만 장바구니가 비어 있습니다")]
    found = measure_filled(browser_page, "/shop/cart.php", theme, shots)
    # 주문서는 장바구니의 주문하기를 거쳐야 열린다
    browser_page.set_viewport_size({"width": WIDTHS[0], "height": HEIGHT})
    with browser_page.expect_navigation(wait_until="commit"):
        browser_page.locator("#sod_bsk_act button", has_text="주문").first.click()
    browser_page.goto(urljoin(base, "/shop/orderform.php"), wait_until="load", timeout=ORDER_TIMEOUT_MS)
    if "/shop/orderform.php" not in browser_page.url:
        return found + [Finding(WARN, "cart", "/shop/orderform.php", "주문서가 열리지 않아 재지 못했습니다")]
    found += measure_filled(browser_page, "/shop/orderform.php", theme, shots)
    return found + measure_phone_order(browser_page, base, theme, shots)


def visit_cart(browser_page, base: str, item: str, theme: str, shots: Path | None, put_back=empty_cart) -> list[Finding]:
    """상품 하나를 담아 장바구니와 주문서를 재고, 중간에 무엇이 잘못돼도 끝에 비운다(put_back). 주문은 하지 않는다."""
    from playwright.sync_api import Error as PlaywrightError

    messages: list[str] = []

    def accept(dialog):
        messages.append(dialog.message)
        dialog.accept()

    browser_page.on("dialog", accept)
    found: list[Finding] = []
    try:
        reason = add_to_cart(browser_page, base, item, messages)
        found += [Finding(WARN, "cart", item, reason)] if reason else measure_orders(browser_page, base, theme, shots)
    except PlaywrightError as error:
        found.append(Finding(ERROR, "cart", item, f"장바구니와 주문서를 끝까지 보지 못했습니다: {str(error).splitlines()[0]}"))
    finally:
        found += put_back(browser_page, base)
        browser_page.remove_listener("dialog", accept)
    return found


def visit(browser_page, base: str, path: str, theme: str, shots: Path | None, optional: bool = False) -> tuple[list[Finding], list[str] | None]:
    """한 화면을 열어 잰다. 없어도 되는 화면(optional)이 404 면 링크 자리에 None 을 돌려준다."""
    from playwright.sync_api import Error as PlaywrightError

    problems: list[Finding] = []
    host = urlsplit(base).netloc

    def on_console(message):
        source = (message.location or {}).get("url", "")
        if message.type == "error" and CORE_CONSOLE not in message.text and (not source or urlsplit(source).netloc == host):
            problems.append(Finding(ERROR, "console", path, message.text[:200]))

    def on_error(error):
        problems.append(Finding(ERROR, "script", path, str(error)[:200]))

    dialogs = []

    def on_dialog(dialog):
        dialogs.append(dialog.message)
        dialog.dismiss()

    handlers = {"console": on_console, "pageerror": on_error, "dialog": on_dialog}
    for event, handler in handlers.items():
        browser_page.on(event, handler)
    try:
        browser_page.set_viewport_size({"width": WIDTHS[0], "height": HEIGHT})
        try:
            response = browser_page.goto(urljoin(base, path), wait_until="load", timeout=30000)
        except PlaywrightError as error:
            browser_page.wait_for_timeout(SETTLE_MS)  # 뒤늦게 뜨는 브라우저의 오류 화면이 다음 이동을 끊지 않게 기다린다
            return [Finding(ERROR, "load", path, str(error).splitlines()[0])], []
        status = response.status if response else 0
        if status == 404 and optional:
            return [], None
        if status >= 400:
            return [Finding(ERROR, "status", path, f"HTTP {status}")], []
        if PHP_ERROR.search(browser_page.content()):
            problems.append(Finding(ERROR, "php", path, "PHP 경고나 오류가 화면에 나옵니다"))
        if dialogs:
            problems.append(Finding(WARN, "dialog", path, f"알림 창이 떠서 화면을 끝까지 보지 못했을 수 있습니다: {dialogs[0][:80]}"))
        measured = measure_widths(browser_page, path, theme, shots)
        if re.search(f"{ITEM}|{LIST}", path):
            measured += measure_states(browser_page, path, theme, shots)
        hrefs = browser_page.evaluate("() => [...document.querySelectorAll('a[href]')].map(a => a.href)")
        if path == REGISTER:
            measured += measure_register_form(browser_page, theme, shots)
        return problems + measured, hrefs
    finally:
        for event, handler in handlers.items():
            browser_page.remove_listener(event, handler)


def look_around(page, base: str, theme: str, extra: list[str], shots: Path | None, only: bool, shop: bool = True) -> tuple[list[Finding], list[str], list[str], list[str]]:
    """정해 둔 화면과, 거기서 링크로 이어지는 화면을 본다. 지적, 본 주소, 없어서 건너뛴 주소, 모은 링크를 낸다."""
    findings, seen, skipped, hrefs, titles = [], [], [], [], []
    queue = list(extra) if only else [*FIXED_PAGES, *(SHOP_PAGES if shop else []), *extra]
    done, peeked = set(), {}
    while queue:
        path = queue.pop(0)
        if path in done:
            continue
        done.add(path)
        # 홈과 사용자가 준 주소, 화면의 링크로 찾은 주소는 반드시 열려야 한다
        optional = path != "/" and path not in extra and path in (*FIXED_PAGES, *SHOP_PAGES)
        found, links = visit(page, base, path, theme, shots, optional)
        (skipped if links is None else seen).append(path)
        findings += found
        hrefs += links or []
        if links is not None:
            titles += [(path, title) for title in page.evaluate(TITLES)]
            hrefs += page.evaluate(GROUPS)
        if not queue and not only:
            queue = [p for p in [*next_pages(page, base, hrefs, peeked, shop), *search_pages(titles)] if p not in done]
    return findings, seen, skipped, hrefs


def not_shown(browser_page, base: str, theme: str) -> list[Finding]:
    """첫 화면을 열어 그 테마가 나오는지 본다. 나오지 않으면 그 까닭을 낸다. 그대로 재면 엉뚱한 사이트를 보고 오류가 없다고 알리게 된다."""
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import TimeoutError as PlaywrightTimeout

    top = urljoin(base, "/")  # 다른 화면을 모두 여기서부터 연다
    status, failed = 0, ""
    try:
        response = browser_page.goto(top, wait_until="domcontentloaded")
        status = response.status if response else 0
    except PlaywrightError as error:
        failed = str(error).splitlines()[0]  # 열리자마자 다른 주소로 넘기는 첫 화면도 여기로 온다. 넘어간 화면을 기다려 본다
    try:
        browser_page.wait_for_function(f"theme => ({THEMES})().includes(theme)", arg=theme, timeout=SHOWN_TIMEOUT_MS)
        if urlsplit(browser_page.url).netloc == urlsplit(top).netloc:
            return []
        return [Finding(ERROR, "theme", "/", f"첫 화면이 다른 주소로 넘깁니다: {browser_page.url}. 그 주소로 검사하세요")]
    except PlaywrightTimeout:
        pass  # 나오지 않았다. 아래에서 까닭을 찾는다
    except PlaywrightError as error:
        failed = failed or str(error).splitlines()[0]
    if failed and urlsplit(browser_page.url).netloc != urlsplit(top).netloc:
        return [Finding(ERROR, "load", "/", failed)]
    if status >= 400:
        return [Finding(ERROR, "status", "/", f"HTTP {status}")]
    try:
        themes, title, html = browser_page.evaluate(THEMES), browser_page.title().strip()[:40], browser_page.content()
    except PlaywrightError as error:
        return [Finding(ERROR, "load", "/", failed or str(error).splitlines()[0])]
    if PHP_ERROR.search(html):
        return [Finding(ERROR, "php", "/", "PHP 경고나 오류가 화면에 나옵니다")]
    seen = f"나온 테마: {', '.join(themes)}" if themes else "테마의 스타일이 하나도 없습니다"
    return [Finding(ERROR, "theme", "/", f"{theme} 테마가 {top} 에 나오지 않아 검사를 멈춥니다. {seen}, 화면 제목: {title or '없음'}. 주소와 포트가 맞는지, 그 테마가 켜져 있는지 보세요")]


def not_dark(browser_page) -> list[Finding]:
    """어두운 화면으로 보기로 했는데 지금 화면이 밝으면 그 지적을 낸다."""
    if browser_page.evaluate("() => document.documentElement.dataset.theme") == "dark":
        return []
    return [Finding(ERROR, "dark", "/", "어두운 화면이 켜지지 않습니다. gt.config.php 의 color_mode 를 보세요")]


def check(base: str, theme: str, extra: list[str], shots: Path | None, only: bool, cart: bool, shop: bool = True, dark: bool = False, engine: str = ENGINES[0]) -> tuple[list[Finding], int, list[str]]:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as play:
        browser = open_browser(play, engine)
        # 움직임을 줄이면 등장 전이라 숨은 내용 때문에 잘못 재지 않는다
        page = browser.new_page(reduced_motion="reduce", color_scheme="dark" if dark else "light")
        if stop := not_shown(page, base, theme) or (not_dark(page) if dark else []):
            browser.close()
            return stop, 0, []
        findings, seen, skipped, hrefs = look_around(page, base, theme, extra, shots, only, shop)
        if cart:
            given = [p for p in extra if re.search(ITEM, p)]
            item = item_to_buy(page, base, list(dict.fromkeys([*given, *[p for p in seen if re.search(ITEM, p)], *matching(hrefs, base, ITEM)])))
            findings += visit_cart(page, base, item, theme, shots) if item else [Finding(WARN, "cart", "/shop/", "상품 화면을 찾지 못했습니다")]
        browser.close()
    return findings, len(seen), skipped


def report(findings: list[Finding], count: int, skipped: list[str], why: str, engine: str = ENGINES[0]) -> int:
    """결과를 적고 끝낼 때의 값을 낸다. 오류가 있으면 1 이다."""
    same: dict[tuple[str, str, str], list[str]] = {}
    for f in sorted(findings, key=lambda f: f.level != ERROR):
        same.setdefault((f.level, f.code, f.detail), []).append(f.page)
    for (level, code, detail), pages in same.items():
        # 머리와 꼬리의 문제는 모든 화면에서 똑같이 나온다
        shown = pages if code not in SAME_PLACE or len(pages) <= SAME_PAGES else [f"{', '.join(pages[:SAME_PAGES])} 외 {len(pages) - SAME_PAGES}곳"]
        for page in shown:
            print(f"[{level}] {code}: {page} — {detail}")
    if skipped:
        print(f"건너뜀({why}): {', '.join(skipped)}")
    errors = sum(f.level == ERROR for f in findings)
    name = "" if engine == ENGINES[0] else f"{engine} 으로 본 "
    print(f"{name}화면 {count}개, 오류 {errors}, 주의 {len(findings) - errors}")
    return 1 if errors else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="그누보드5 테마의 화면 검사")
    parser.add_argument("base")
    parser.add_argument("--theme", required=True)
    parser.add_argument("--page", action="append", default=[], help="더 볼 주소(여러 번). 예) shop/item.php?it_id=...")
    parser.add_argument("--only", action="store_true", help="--page 로 준 화면만 본다")
    parts = parser.add_mutually_exclusive_group()
    parts.add_argument("--no-shop", action="store_true", help="쇼핑몰을 쓰지 않는 사이트: 쇼핑몰 화면을 보지 않는다")
    parts.add_argument("--cart", action="store_true", help="상품 하나를 담아 장바구니와 주문서도 본다. 끝에 비운다(주문은 하지 않는다)")
    parser.add_argument("--dark", action="store_true", help="어두운 화면으로 본다(gt.config.php 의 color_mode 를 켠 테마)")
    parser.add_argument("--engine", choices=ENGINES, default=ENGINES[0], help="여는 브라우저 엔진. 사파리는 webkit 이다")
    parser.add_argument("--shots", type=Path, help="화면 그림을 남길 폴더")
    args = parser.parse_args(argv)
    use_utf8()
    if args.shots:
        args.shots.mkdir(parents=True, exist_ok=True)
    try:
        findings, count, skipped = check(args.base.rstrip("/") + "/", args.theme, [page_path(p) for p in args.page], args.shots, args.only, args.cart, not args.no_shop, args.dark, args.engine)
    except EngineMissing as error:
        print(error, file=sys.stderr)
        return 2
    return report(findings, count, skipped, "이 사이트에 없는 화면", args.engine)


if __name__ == "__main__":
    raise SystemExit(main())
