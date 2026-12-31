"""로그인해야 보이는 화면을 검사한다. 재는 법은 check_site.py 와 같다.

    G5_ID=아이디 G5_PW=비밀번호 python tools/check_member.py <사이트 주소> --theme <테마 폴더 이름> [--cart | --no-shop] [--dark] [--engine webkit|firefox] [--shots <폴더>]

마이페이지, 주문 내역과 상세, 위시리스트, 1:1 문의, 정보 수정, 글과 글쓰기, 그리고 작은 창으로 뜨는 쪽지·포인트·스크랩·쿠폰·배송지·프로필·메일·후기·상품 문의를 본다.
첫 화면에 그 테마가 나오지 않으면 로그인하지 않고 오류로 멈춘다. 로그인 정보는 환경 변수로만 받는다. 명령에 적으면 기록에 남는다. 주문과 문의가 있는 회원으로 돌려야 볼 것이 많다. 자료가 없는 화면은 건너뛴다.
--cart 를 주면 주문서도 본다. 로그인한 주문서에는 배송지 목록, 쿠폰, 포인트처럼 손님에게 없는 칸이 있다. 장바구니가 비었을 때만 상품 하나를 담았다가 그것만 빼고, 담아 둔 것이 있으면 그대로 두고 그것으로 본다. 주문은 하지 않는다.
회원의 장바구니는 어디서 로그인하든 하나라서, 같은 회원으로 --cart 를 함께 돌리지 않는다.
저장하거나 보내지 않고, 읽은 것으로 바뀌지 않게 받은 쪽지는 열지 않는다. 다만 보기만 해도 코어에 남는 것이 있다: 최근 접속과 첫 로그인 포인트, 열어 본 글(12개까지)의 조회수, 읽을 때 포인트를 받는 게시판이면 깎인 포인트.
화면 그림에는 그 회원의 이름, 주소, 전화가 찍히고 파일 이름에는 아이디가 들어간다. 저장소에 올리지 않는다.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from dataclasses import replace
from pathlib import Path
from urllib.parse import parse_qs, quote, urljoin, urlsplit

import check_site
from check_site import (ENGINES, ERROR, HEIGHT, ITEM, PHP_ERROR, SHOP, WARN, WIDTHS, EngineMissing, Finding, item_to_buy, matching, measure_orders, measure_widths,
                        next_pages, not_dark, not_shown, open_browser, report, visit, visit_cart)
from console import use_utf8

LOGIN = "/bbs/login.php"
CONFIRM = "/bbs/member_confirm.php?url=register_form.php"
CART = "/shop/cart.php"
# 장바구니에서 이 번호의 상품만 고른다. 고른 수를 낸다
PICK = """number => {
  const rows = [...document.querySelectorAll("input[name^='it_id[']")].map(e => [e.value === number, document.querySelector(`input[name="${e.name.replace('it_id', 'ct_chk')}"]`)]);
  rows.forEach(([mine, box]) => { if (box) box.checked = mine; });
  return rows.filter(([mine]) => mine).length;
}"""
PAGES = ["/", "/shop/", "/shop/mypage.php", "/shop/orderinquiry.php", "/shop/wishlist.php", "/bbs/qalist.php", "/bbs/qawrite.php", CONFIRM]
WINDOWS = ["/bbs/memo.php?kind=recv", "/bbs/memo.php?kind=send", "/bbs/memo_form.php", "/bbs/point.php", "/bbs/scrap.php",
           "/shop/coupon.php", "/shop/orderaddress.php", "/bbs/profile.php?mb_id={id}", "/bbs/formmail.php?mb_id={id}&name={id}"]
# 목록에서 첫 링크를 찾아 들어가 보는 화면
DETAILS = [r"^/shop/orderinquiryview\.php\?", r"^/bbs/qaview\.php\?", r"^/bbs/memo_view\.php\?(?=.*kind=send)", r"^/bbs/scrap_popin\.php\?"]
ITEM_WINDOWS = ["/shop/itemuseform.php?it_id=", "/shop/itemqaform.php?it_id="]
WAIT_MS = 10000


class LoginFailed(Exception):
    """사용자에게 그대로 보여 줄 문제."""


def log_in(page, base: str, member: str, password: str) -> None:
    from playwright.sync_api import Error as PlaywrightError

    page.set_viewport_size({"width": WIDTHS[0], "height": HEIGHT})
    try:
        page.goto(urljoin(base, LOGIN), wait_until="load")
        page.fill("#login_id", member, timeout=WAIT_MS)
        page.fill("#login_pw", password, timeout=WAIT_MS)
        with page.expect_navigation(wait_until="load", timeout=WAIT_MS):
            page.locator("form[name=flogin] [type=submit]").first.click(timeout=WAIT_MS)
    except PlaywrightError as error:
        # 도구의 자세한 기록에는 넣은 값이 섞일 수 있어 첫 줄도 옮기지 않는다
        raise LoginFailed(f"로그인 화면을 쓰지 못했습니다({type(error).__name__}). 주소와 로그인 스킨을 확인하세요") from None
    if not signed_in(page):
        raise LoginFailed("로그인하지 못했습니다. G5_ID 와 G5_PW 를 확인하세요")


def signed_in(page) -> bool:
    return page.locator("a[href*='logout.php']").count() > 0


def signed_out_on_the_way(page, base: str) -> list[Finding]:
    """다 보고 나서 아직 로그인해 있는지 본다. 풀렸으면 그 뒤의 화면은 건너뛰거나 손님으로 본 것이라 결과를 믿을 수 없다."""
    from playwright.sync_api import Error as PlaywrightError

    try:
        page.goto(base, wait_until="load")
        if signed_in(page):
            return []
    except PlaywrightError:
        pass
    return [Finding(ERROR, "login", "/", "끝나고 보니 로그인이 풀려 있습니다. 손님으로 본 화면이 섞였을 수 있으니 다시 돌리세요")]


def turned_away(page, base: str, path: str) -> str | None:
    """열어 보고 볼 것이 있는지 본다. 자료나 권한이 없으면 코어는 알림을 띄우고 창을 닫거나 다른 곳으로 보낸다. 볼 수 없으면 그 까닭을 낸다.
    열리지 않는 화면과 서버 오류는 볼 것이 없는 것이 아니라 문제다. 그대로 두면 이어서 재는 visit 이 오류로 적는다."""
    from playwright.sync_api import Error as PlaywrightError

    page.set_viewport_size({"width": WIDTHS[0], "height": HEIGHT})
    messages: list[str] = []

    def dismiss(dialog):
        messages.append(" ".join(dialog.message.split())[:60])
        dialog.dismiss()

    page.on("dialog", dismiss)
    try:
        response = page.goto(urljoin(base, path), wait_until="load")
        page.wait_for_timeout(check_site.SETTLE_MS)
        if messages:
            return messages[0]
        if response and response.status >= 400:
            return "없는 화면" if response.status == 404 and path != "/" else None
        return None if urlsplit(page.url).path == urlsplit(path).path else "다른 화면으로 옮겨 감"
    except PlaywrightError:
        page.wait_for_timeout(check_site.SETTLE_MS)
        return messages[0] if messages else None
    finally:
        page.remove_listener("dialog", dismiss)


def item_number(item: str) -> str:
    """상품 주소의 번호. 짧은 주소를 쓰는 사이트는 주소의 끝이 상품 번호다."""
    parts = urlsplit(item)
    return parse_qs(parts.query).get("it_id", [parts.path.rstrip("/").rpartition("/")[2]])[0]


def item_windows(items: list[str]) -> list[str]:
    """첫 상품의 후기 쓰기와 문의 쓰기 창."""
    if not items:
        return []
    return [address + quote(item_number(items[0])) for address in ITEM_WINDOWS]


def measure_member_form(page, password: str, theme: str, shots: Path | None) -> list[Finding]:
    """비밀번호를 넣어야 나오는 정보 수정 화면을 잰다. 저장하지 않는다."""
    from playwright.sync_api import Error as PlaywrightError

    label = "/bbs/register_form.php (정보 수정)"
    page.set_viewport_size({"width": WIDTHS[0], "height": HEIGHT})
    field = "#container form:has([name=mb_password])"
    try:
        page.fill(f"{field} [name=mb_password]", password, timeout=WAIT_MS)
        with page.expect_navigation(wait_until="load", timeout=WAIT_MS):
            page.locator(f"{field} [type=submit]").first.click(timeout=WAIT_MS)
    except PlaywrightError as error:
        return [Finding(WARN, "state", label, f"비밀번호를 넣고 넘어가지 못해 재지 못했습니다({type(error).__name__})")]
    if not page.locator("#fregisterform").count():
        return [Finding(WARN, "state", label, "정보 수정 화면이 나오지 않아 재지 못했습니다. 실제 사이트에서는 코어가 최고관리자를 막습니다. 보통 회원으로 로그인하거나 미리보기(tools/preview.py) 주소로 돌려 보세요")]
    broken = [Finding(ERROR, "php", label, "PHP 경고나 오류가 화면에 나옵니다")] if PHP_ERROR.search(page.content()) else []
    return broken + measure_widths(page, label, theme, shots)


def take_out(page, base: str, item: str) -> list[Finding]:
    """시험으로 담은 상품만 장바구니에서 뺀다. 보는 동안 그 회원이 다른 곳에서 담은 것이 섞였을 수 있어 비우기를 쓰지 않는다."""
    from playwright.sync_api import Error as PlaywrightError

    number = item_number(item)
    try:
        page.set_viewport_size({"width": WIDTHS[0], "height": HEIGHT})
        page.goto(urljoin(base, CART), wait_until="load")
        if page.evaluate(PICK, number):
            with page.expect_navigation(wait_until="load"):
                page.locator("button[onclick*='seldelete']").first.click()
            page.goto(urljoin(base, CART), wait_until="load")
        if not page.evaluate(PICK, number) and page.locator(".empty_table, #sod_bsk_act").count():
            return []
        reason = "선택삭제를 눌렀지만 남아 있습니다"
    except PlaywrightError as error:
        reason = str(error).splitlines()[0]
    return [Finding(ERROR, "cart-left", CART, f"시험으로 담은 상품을 빼지 못했습니다. 그 회원의 장바구니를 확인하세요: {reason}")]


def look_at_orders(page, base: str, items: list[str], theme: str, shots: Path | None) -> list[Finding]:
    """회원의 장바구니와 주문서를 본다. 비었을 때만 하나를 담았다가 그것만 뺀다. 담아 둔 것은 그 회원의 것이라 건드리지 않는다."""
    from playwright.sync_api import Error as PlaywrightError

    def accept(dialog):
        dialog.accept()

    page.set_viewport_size({"width": WIDTHS[0], "height": HEIGHT})
    try:
        page.goto(urljoin(base, CART), wait_until="load")
        if page.locator(".empty_table").count():
            item = item_to_buy(page, base, items)
            return visit_cart(page, base, item, theme, shots, lambda *where: take_out(*where, item)) if item else [Finding(WARN, "cart", CART, "담아 볼 상품을 찾지 못해 주문서를 보지 못했습니다")]
        if not page.locator("#sod_bsk_act").count():
            return [Finding(ERROR, "cart", CART, "장바구니에 빈 목록도 주문하기도 없어 주문서를 보지 못했습니다")]
        page.on("dialog", accept)
        try:
            return measure_orders(page, base, theme, shots)
        finally:
            page.goto(urljoin(base, CART), wait_until="load")  # 주문하기를 누르면 재고를 잡아 둔다. 장바구니를 다시 열면 코어가 되돌린다
            page.remove_listener("dialog", accept)
    except PlaywrightError as error:
        return [Finding(ERROR, "cart", CART, f"장바구니와 주문서를 끝까지 보지 못했습니다: {str(error).splitlines()[0]}")]


def look_around(page, base: str, theme: str, member: str, password: str, shots: Path | None, shop: bool = True, dark: bool = False, cart: bool = False) -> tuple[list[Finding], list[str], list[str]]:
    """그 테마가 나오는지 보고 로그인해 회원의 화면을 차례로 본다. 지적, 본 주소, 건너뛴 주소를 낸다."""
    if stop := not_shown(page, base, theme):  # 엉뚱한 사이트에 비밀번호를 넣지 않는다
        return stop, [], []
    log_in(page, base, member, password)
    if dark and (light := not_dark(page)):
        return light, ["/"], []
    page.evaluate("() => { window.name = 'win_scrap'; }")  # 스크랩 창은 제 이름을 확인하고 연다. 이름은 화면을 옮겨도 남는다
    findings, seen, skipped, hrefs = [], [], {}, []

    def look(paths: list[str]) -> None:
        for path in paths:
            if path in (*seen, *skipped) or not shop and re.search(SHOP, path):
                continue
            if reason := turned_away(page, base, path):
                skipped[path] = reason
                continue
            seen.append(path)
            found, links = visit(page, base, path, theme, shots)
            findings.extend(found)
            hrefs.extend(links or [])
            if path == CONFIRM:
                findings.extend(measure_member_form(page, password, theme, shots))

    look(PAGES)
    look(next_pages(page, base, hrefs, {}, shop))
    look([path.format(id=quote(member)) for path in WINDOWS])
    look([found[0] for pattern in DETAILS if (found := matching(hrefs, base, pattern))])
    items = matching(hrefs, base, ITEM)
    look(item_windows(items))
    if cart:
        findings.extend(look_at_orders(page, base, items, theme, shots))
    findings.extend(signed_out_on_the_way(page, base))
    return findings, seen, [f"{path} ({reason})" for path, reason in skipped.items()]


def without_names(findings: list[Finding], skipped: list[str]) -> tuple[list[Finding], list[str]]:
    """화면에 적을 결과에서 회원의 아이디와 주문의 열쇠를 가린다. 결과는 보고나 자동 시험의 기록에 옮겨지기 쉽다."""
    def hide(text: str) -> str:
        return re.sub(r"\b(mb_id|name|uid)=[^&\s)]+", r"\1=…", text)

    return [replace(found, page=hide(found.page)) for found in findings], [hide(line) for line in skipped]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="로그인한 화면 검사. 아이디와 비밀번호는 환경 변수 G5_ID, G5_PW 로 준다")
    parser.add_argument("base")
    parser.add_argument("--theme", required=True)
    parts = parser.add_mutually_exclusive_group()
    parts.add_argument("--cart", action="store_true", help="장바구니와 주문서도 본다. 비었으면 상품 하나를 담았다가 그것만 빼고, 담아 둔 것이 있으면 그대로 둔다(주문은 하지 않는다)")
    parts.add_argument("--no-shop", action="store_true", help="쇼핑몰을 쓰지 않는 사이트: 쇼핑몰 화면을 보지 않는다")
    parser.add_argument("--dark", action="store_true", help="어두운 화면으로 본다(gt.config.php 의 color_mode 를 켠 테마)")
    parser.add_argument("--engine", choices=ENGINES, default=ENGINES[0], help="여는 브라우저 엔진. 사파리는 webkit 이다")
    parser.add_argument("--shots", type=Path, help="화면 그림을 남길 폴더. 회원의 개인정보가 찍힌다")
    args = parser.parse_args(argv)
    use_utf8()
    member, password = os.environ.get("G5_ID", ""), os.environ.get("G5_PW", "")
    if not member or not password:
        print("로그인할 회원을 환경 변수 G5_ID 와 G5_PW 로 주세요", file=sys.stderr)
        return 2
    if args.shots:
        args.shots.mkdir(parents=True, exist_ok=True)

    from playwright.sync_api import sync_playwright

    with sync_playwright() as play:
        try:
            browser = open_browser(play, args.engine)
        except EngineMissing as error:
            print(error, file=sys.stderr)
            return 2
        page = browser.new_page(reduced_motion="reduce", color_scheme="dark" if args.dark else "light")
        try:
            findings, seen, skipped = look_around(page, args.base.rstrip("/") + "/", args.theme, member, password, args.shots, not args.no_shop, args.dark, args.cart)
        except LoginFailed as error:
            print(error, file=sys.stderr)
            return 2
        finally:
            browser.close()
    findings, skipped = without_names(findings, skipped)
    return report(findings, len(seen), skipped, "볼 것이 없는 화면", args.engine)


if __name__ == "__main__":
    raise SystemExit(main())
