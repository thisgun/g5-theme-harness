"""미리보기나 실제 사이트를 브라우저로 열어 테마의 화면을 검사한다. 읽기만 한다. --cart 를 줄 때만 상품 하나를 담았다가 비운다.

    python tools/check_site.py <사이트 주소> --theme <테마 폴더 이름> [--cart] [--shots <폴더>] [--page <주소> ...]

홈, 게시판 목록·글, 분류 목록, 상품 상세, 장바구니, 로그인, 회원가입 같은 화면을 스스로 찾아 폭 375·768·1440 에서 본다.
오류가 하나라도 있으면 1 로 끝난다.
"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urljoin, urlsplit

WIDTHS = (1440, 768, 375)
HEIGHT = 900
SETTLE_MS = 250
ADD_TIMEOUT_MS = 8000
PHONE_AGENT = "Mozilla/5.0 (Linux; Android 14; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36"
ERROR, WARN = "오류", "주의"
# 글자로 나온 PHP 오류. 본문 글이 우연히 맞지 않게 파일과 줄 번호까지 본다
PHP_ERROR = re.compile(r"(?:Warning|Notice|Deprecated|Fatal error|Parse error)</?b?>?:.{0,400}? on line ", re.S)
FIXED_PAGES = ["/", "/bbs/faq.php", "/bbs/qalist.php", "/bbs/new.php", "/bbs/search.php?sfl=wr_subject&stx=test",
               "/bbs/login.php", "/bbs/register.php", "/content/company", "/bbs/content.php?co_id=privacy"]
SHOP_PAGES = ["/shop/", "/shop/listtype.php?type=1", "/shop/cart.php", "/shop/search.php?q=%EC%83%81%ED%92%88",
              "/shop/orderinquiry.php", "/shop/itemuselist.php", "/shop/itemqalist.php", "/shop/couponzone.php"]
# 홈에서 첫 링크를 찾아 들어가 보는 화면
DISCOVER = [r"/shop/item\.php\?it_id=|/shop/(?!list-|type-)[^/?.]+$", r"/shop/list\.php\?ca_id=|/shop/list-", r"/bbs/board\.php\?bo_table=\w+$",
            r"/bbs/board\.php\?bo_table=\w+&wr_id=\d+"]

MEASURE = r"""() => {
  const view = document.documentElement.clientWidth;
  const name = e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + [...e.classList].slice(0, 2).map(c => '.' + c).join('');
  const shown = e => { const s = getComputedStyle(e), r = e.getBoundingClientRect(); return s.visibility !== 'hidden' && s.display !== 'none' && r.width > 1 && r.height > 1; };
  const clipped = e => { for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) { if (getComputedStyle(p).overflowX !== 'visible') return true; } return false; };
  const wide = [...document.body.querySelectorAll('*')].filter(e => shown(e) && e.getBoundingClientRect().right > view + 1 && !clipped(e));
  const outer = wide.filter(e => !wide.includes(e.parentElement));
  const fonts = new Map();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    const e = n.parentElement;
    if (!n.textContent.trim() || !shown(e) || /^(SCRIPT|STYLE|NOSCRIPT)$/.test(e.tagName)) continue;
    const first = getComputedStyle(e).fontFamily.split(',')[0].replace(/["']/g, '').trim();
    if (!/^(pretendard|fontawesome)/i.test(first) && !fonts.has(first)) fonts.set(first, name(e));
  }
  // 글이 한두 글자씩 끊겨 세로로 눌린 자리
  const squeezed = [...document.body.querySelectorAll('td, th, li, a, p, span, strong, h1, h2, h3, h4')].filter(e => {
    const text = [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent.trim()).join('');
    if (text.length < 4 || !shown(e)) return false;
    const range = document.createRange(); range.selectNodeContents(e);
    const tops = new Set([...range.getClientRects()].filter(r => r.width > 1).map(r => Math.round(r.top / 4)));
    const box = e.getBoundingClientRect();
    return tops.size >= 3 && Math.min(box.width, e.closest('td, th, li, div').clientWidth) < 56;
  });
  // 바탕색과 거의 같은 글자색. 바탕을 확실히 아는 글자만 잰다(사진 위와 떠 있는 요소는 건너뛴다)
  const rgb = text => { const v = /^rgba?\(/.test(text) && text.match(/[\d.]+/g).map(Number); return v ? [v[0], v[1], v[2], v[3] ?? 1] : null; };
  const light = c => { const [r, g, b] = c.map(v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b; };
  const media = [...document.querySelectorAll('img, video, canvas, iframe')].filter(shown).map(e => e.getBoundingClientRect());
  const backdrop = e => {
    for (let p = e; p; p = p.parentElement) {
      const s = getComputedStyle(p), c = rgb(s.backgroundColor);
      if (s.backgroundImage !== 'none' || s.opacity !== '1' || !c || (c[3] > 0 && c[3] < 1)) return null;
      if (c[3] === 1) return c;
      if (/absolute|fixed|sticky/.test(s.position)) return null;
    }
    return [255, 255, 255, 1];
  };
  const faint = [...document.body.querySelectorAll('*')].filter(e => {
    if (!shown(e) || /^(SCRIPT|STYLE|NOSCRIPT|OPTION)$/.test(e.tagName) || e.closest('svg, :disabled')) return false;
    if (![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) return false;
    const box = e.getBoundingClientRect(), ink = rgb(getComputedStyle(e).color), back = backdrop(e);
    if (!ink || !back || media.some(m => m.left < box.right && m.right > box.left && m.top < box.bottom && m.bottom > box.top)) return false;
    const [a, b] = [light(ink.slice(0, 3).map((v, i) => v * ink[3] + back[i] * (1 - ink[3]))), light(back.slice(0, 3))];
    return (Math.max(a, b) + .05) / (Math.min(a, b) + .05) < 1.7;
  });
  const inHead = [...document.querySelectorAll('.gt-header')].length;
  return {
    overflow: document.documentElement.scrollWidth - view,
    wide: outer.slice(0, 6).map(e => name(e) + ' ' + Math.round(e.getBoundingClientRect().right - view) + 'px'),
    squeezed: squeezed.slice(0, 4).map(e => name(e) + ' 「' + e.textContent.trim().slice(0, 12) + '」'),
    faint: faint.slice(0, 4).map(e => name(e) + ' 「' + e.textContent.trim().slice(0, 12) + '」'),
    fonts: [...fonts].slice(0, 4).map(([f, e]) => f + ' (' + e + ')'),
    images: [...document.images].filter(i => i.complete && !i.naturalWidth && i.currentSrc && shown(i)).slice(0, 4).map(i => i.currentSrc),
    h1: document.querySelectorAll('h1').length,
    header: inHead,
    coreSkins: [...new Set([...document.styleSheets].map(s => (s.href || '').match(/^https?:\/\/[^/]+(?:\/(?!theme\/)[^/]+)*?\/(skin\/\w+\/[^/]+)\//)).filter(m => m && !m[0].includes('/theme/')).map(m => m[1]))],
    themes: [...new Set([...document.styleSheets].map(s => (s.href || '').match(/\/theme\/([^/]+)\//)).filter(Boolean).map(m => m[1]))],
  };
}"""


@dataclass(frozen=True)
class Finding:
    level: str
    code: str
    page: str
    detail: str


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


def discover(hrefs: list[str], base: str) -> list[str]:
    """화면의 링크에서 종류마다 하나씩 골라 주소를 낸다."""
    host = urlsplit(base).netloc
    paths = []
    for href in hrefs:
        parts = urlsplit(href)
        if parts.netloc == host:
            paths.append(parts.path + (f"?{parts.query}" if parts.query else ""))
    return [found for pattern in DISCOVER if (found := next((p for p in paths if re.search(pattern, p)), None))]


def page_path(text: str) -> str:
    """--page 로 받은 값을 사이트 안의 주소로 바꾼다. 앞의 / 는 없어도 된다(Git Bash 는 / 로 시작하는 값을 폴더로 바꾼다)."""
    parts = urlsplit(text)
    path = parts.path if parts.netloc else text.split("?")[0]
    query = parts.query if parts.netloc else text.partition("?")[2]
    return "/" + path.lstrip("/") + (f"?{query}" if query else "")


def measure_widths(browser_page, path: str, theme: str, shots: Path | None) -> list[Finding]:
    """지금 열려 있는 화면을 폭마다 잰다."""
    measured = []
    for width in WIDTHS:
        browser_page.set_viewport_size({"width": width, "height": HEIGHT})
        browser_page.wait_for_timeout(SETTLE_MS)
        measured += judge(path, width, browser_page.evaluate(MEASURE), theme)
        if shots:
            name = re.sub(r"[^\w]+", "_", path).strip("_") or "home"
            browser_page.screenshot(path=str(shots / f"{name}-{width}.png"), full_page=True)
    return merge_widths(measured)


def measure_filled(browser_page, path: str, theme: str, shots: Path | None) -> list[Finding]:
    found = measure_widths(browser_page, path + "#담은_뒤", theme, shots)
    return [Finding(f.level, f.code, f"{path} (담은 뒤)", f.detail) for f in found]


def measure_phone_order(browser_page, base: str, theme: str, shots: Path | None) -> list[Finding]:
    """휴대폰으로 열면 코어가 다른 주문서를 낸다. 같은 장바구니를 휴대폰인 것처럼 열어 잰다."""
    context = browser_page.context.browser.new_context(
        user_agent=PHONE_AGENT, viewport={"width": WIDTHS[-1], "height": HEIGHT}, is_mobile=True, has_touch=True,
        reduced_motion="reduce", storage_state=browser_page.context.storage_state())
    try:
        phone = context.new_page()
        phone.goto(urljoin(base, "/shop/orderform.php"), wait_until="load")
        phone.wait_for_timeout(SETTLE_MS)
        if not phone.locator(".sod_frm_mobile").count():
            return [Finding(WARN, "cart", "/shop/orderform.php (휴대폰)", "휴대폰용 주문서가 나오지 않아 재지 못했습니다")]
        if shots:
            phone.screenshot(path=str(shots / "shop_orderform_php_휴대폰.png"), full_page=True)
        return judge("/shop/orderform.php (휴대폰)", WIDTHS[-1], phone.evaluate(MEASURE), theme)
    finally:
        context.close()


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
    with browser_page.expect_navigation(wait_until="load"):
        browser_page.locator("#sod_bsk_act button", has_text="주문").first.click()
    browser_page.goto(urljoin(base, "/shop/orderform.php"), wait_until="load")
    if "/shop/orderform.php" not in browser_page.url:
        return found + [Finding(WARN, "cart", "/shop/orderform.php", "주문서가 열리지 않아 재지 못했습니다")]
    found += measure_filled(browser_page, "/shop/orderform.php", theme, shots)
    return found + measure_phone_order(browser_page, base, theme, shots)


def visit_cart(browser_page, base: str, item: str, theme: str, shots: Path | None) -> list[Finding]:
    """상품 하나를 담아 장바구니와 주문서를 재고, 중간에 무엇이 잘못돼도 끝에 비운다. 주문은 하지 않는다."""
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
        found += empty_cart(browser_page, base)
        browser_page.remove_listener("dialog", accept)
    return found


def visit(browser_page, base: str, path: str, theme: str, shots: Path | None, optional: bool = False) -> tuple[list[Finding], list[str] | None]:
    """한 화면을 열어 잰다. 없어도 되는 화면(optional)이 404 면 링크 자리에 None 을 돌려준다."""
    from playwright.sync_api import Error as PlaywrightError

    problems: list[Finding] = []
    host = urlsplit(base).netloc

    def on_console(message):
        source = (message.location or {}).get("url", "")
        if message.type == "error" and (not source or urlsplit(source).netloc == host):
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
        hrefs = browser_page.evaluate("() => [...document.querySelectorAll('a[href]')].map(a => a.href)")
        return problems + measured, hrefs
    finally:
        for event, handler in handlers.items():
            browser_page.remove_listener(event, handler)


def check(base: str, theme: str, extra: list[str], shots: Path | None, only: bool, cart: bool) -> tuple[list[Finding], int, list[str]]:
    from playwright.sync_api import sync_playwright

    findings, seen, skipped = [], [], []
    with sync_playwright() as play:
        browser = play.chromium.launch()
        # 움직임을 줄이면 등장 전이라 숨은 내용 때문에 잘못 재지 않는다
        page = browser.new_page(reduced_motion="reduce")
        queue = list(extra) if only else [*FIXED_PAGES, *SHOP_PAGES, *extra]
        done, hrefs = set(), []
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
            if not queue and not only:
                queue = [p for p in discover(hrefs, base) if p not in done]
        if cart:
            item = next((p for p in [*extra, *seen] if re.search(DISCOVER[0], p)), None)
            findings += visit_cart(page, base, item, theme, shots) if item else [Finding(WARN, "cart", "/shop/", "상품 화면을 찾지 못했습니다")]
        browser.close()
    return findings, len(seen), skipped


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="그누보드5 테마의 화면 검사")
    parser.add_argument("base")
    parser.add_argument("--theme", required=True)
    parser.add_argument("--page", action="append", default=[], help="더 볼 주소(여러 번). 예) shop/item.php?it_id=...")
    parser.add_argument("--only", action="store_true", help="--page 로 준 화면만 본다")
    parser.add_argument("--cart", action="store_true", help="상품 하나를 담아 장바구니와 주문서도 본다. 끝에 비운다(주문은 하지 않는다)")
    parser.add_argument("--shots", type=Path, help="화면 그림을 남길 폴더")
    args = parser.parse_args(argv)
    if args.shots:
        args.shots.mkdir(parents=True, exist_ok=True)
    findings, count, skipped = check(args.base.rstrip("/") + "/", args.theme, [page_path(p) for p in args.page], args.shots, args.only, args.cart)
    for f in sorted(findings, key=lambda f: f.level != ERROR):
        print(f"[{f.level}] {f.code}: {f.page} — {f.detail}")
    if skipped:
        print(f"건너뜀(이 사이트에 없는 화면): {', '.join(skipped)}")
    errors = sum(f.level == ERROR for f in findings)
    print(f"화면 {count}개, 오류 {errors}, 주의 {len(findings) - errors}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
