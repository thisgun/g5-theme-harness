import re

import check_member
import check_site
import pytest
from check_site import WINDOW_WIDTHS, widths_for
from test_check_site import serve

BASE = "http://site.test/"
LOGIN = """<form name="flogin" onsubmit="location.href = this.mb_id.value + this.mb_password.value === 'kimpw' ? '/in' : '/bbs/login.php'; return false">
  <input id="login_id" name="mb_id"><input id="login_pw" name="mb_password"><button type="submit">로그인</button></form>"""
STYLE = "/theme/mine/css/default.css"
IN = f'<link rel="stylesheet" href="{STYLE}"><a href="/bbs/logout.php">로그아웃</a>'
AWAY = "<script>alert('자료가 없습니다.'); location.replace('/in')</script>"


@pytest.fixture(autouse=True)
def quick(monkeypatch):
    """여기서는 무엇을 여는지만 본다. 폭마다 자리 잡기를 기다리지 않는다"""
    monkeypatch.setattr(check_site, "SETTLE_MS", 10)
    monkeypatch.setattr(check_site, "SHOWN_TIMEOUT_MS", 1000)


def tour(browser, pages, shop=True, dark=False, change=None, cart=False):
    """change 는 연 주소의 목록을 받아 그때그때 다르게 답하는 함수다: 돌려준 것이 없으면 pages 대로 답한다."""
    page = browser.new_page()
    opened = serve(page, {"/bbs/login.php": LOGIN, "/in": IN, "/": IN, STYLE: "", **pages})
    if change:
        page.route("http://site.test/**", lambda route: change(route, opened) or route.fallback())
    result = check_member.look_around(page, BASE, "mine", "kim", "pw", None, shop, dark, cart)
    page.close()
    return result, opened


def test_small_windows_are_seen_at_their_own_width():
    assert widths_for("/bbs/memo.php?kind=recv") == widths_for("/shop/orderaddress.php") == widths_for("/shop/itemuseform.php?it_id=1") == WINDOW_WIDTHS
    assert WINDOW_WIDTHS not in (widths_for("/shop/couponzone.php"), widths_for("/bbs/member_confirm.php"))


def test_a_wrong_password_stops_the_check(browser):
    page = browser.new_page()
    serve(page, {"/": IN, STYLE: "", "/bbs/login.php": LOGIN})

    with pytest.raises(check_member.LoginFailed) as error:
        check_member.look_around(page, BASE, "mine", "kim", "wrong", None)
    page.close()
    assert "wrong" not in str(error.value)


def test_a_login_form_it_cannot_use_does_not_leak_what_it_typed(browser, monkeypatch):
    monkeypatch.setattr(check_member, "WAIT_MS", 200)
    page = browser.new_page()
    serve(page, {"/": IN, STYLE: "", "/bbs/login.php": '<input id="login_id"><input id="login_pw" readonly>'})

    with pytest.raises(check_member.LoginFailed) as error:
        check_member.look_around(page, BASE, "mine", "kim", "s3cret-pw", None)
    page.close()
    assert "s3cret-pw" not in str(error.value)


def codes(found):
    return {(f.code, f.page) for f in found if f.level == check_site.ERROR}


def test_a_screen_that_does_not_open_is_an_error_not_an_empty_one(browser):
    def broken(route, _):
        if route.request.url.endswith("/shop/mypage.php"):
            route.abort()
            return True
        if route.request.url.endswith("/shop/coupon.php"):
            route.fulfill(status=500, body="")
            return True

    (found, _, skipped), _ = tour(browser, {}, change=broken)

    assert {("load", "/shop/mypage.php"), ("status", "/shop/coupon.php")} <= codes(found)
    assert not [line for line in skipped if "mypage" in line or "coupon" in line]


def test_a_home_that_is_missing_is_an_error(browser):
    (found, _, _), _ = tour(browser, {"/": None})

    assert ("status", "/") in codes(found)


def test_a_login_that_runs_out_on_the_way_is_an_error(browser):
    def logged_out(route, opened):
        if route.request.url == BASE and "/shop/coupon.php" in opened:
            route.fulfill(status=200, content_type="text/html", body="guest")
            return True

    (found, _, _), _ = tour(browser, {}, change=logged_out)

    assert ("login", "/") in codes(found)
    assert "login" not in {code for code, _ in codes(tour(browser, {})[0][0])}


def test_dark_asked_from_a_theme_without_it_is_an_error(browser):
    assert codes(tour(browser, {}, dark=True)[0][0]) == {("dark", "/")}


def test_does_not_log_in_to_a_site_that_shows_another_theme(browser):
    (found, _, _), opened = tour(browser, {"/": IN.replace("mine", "basic")})

    assert codes(found) == {("theme", "/")}
    assert "/bbs/login.php" not in opened


def test_the_report_hides_who_logged_in():
    found = [check_site.Finding("오류", "overflow", "/bbs/profile.php?mb_id=kim @375", "넘침")]

    hidden, skipped = check_member.without_names(found, ["/bbs/formmail.php?mb_id=kim&name=kim (자료가 없습니다.)", "/shop/orderinquiryview.php?od_id=1&uid=abc (없는 화면)"])

    assert hidden[0].page == "/bbs/profile.php?mb_id=… @375"
    assert skipped == ["/bbs/formmail.php?mb_id=…&name=… (자료가 없습니다.)", "/shop/orderinquiryview.php?od_id=1&uid=… (없는 화면)"]


def test_follows_an_order_a_question_and_a_sent_note(browser):
    pages = {
        "/shop/orderinquiry.php": '<a href="/shop/orderinquiryview.php?od_id=1&uid=a">1</a><a href="/shop/orderinquiryview.php?od_id=2&uid=b">2</a>',
        "/shop/orderinquiryview.php?od_id=1&uid=a": '<p style="width: 900px">주문 상세</p>',
        "/bbs/qalist.php": '<a href="/bbs/qaview.php?qa_id=7">문의</a>', "/bbs/qaview.php?qa_id=7": "문의 내용",
        "/bbs/memo.php?kind=recv": '<a href="/bbs/memo_view.php?me_id=3&kind=recv">안 읽은 쪽지</a>',
        "/bbs/memo.php?kind=send": '<a href="/bbs/memo_view.php?me_id=4&kind=send">보낸 쪽지</a>', "/bbs/memo_view.php?me_id=4&kind=send": "쪽지",
    }
    (found, seen, _), opened = tour(browser, pages)

    assert {f.page.partition(" @")[0] for f in found if f.code == "overflow"} == {"/shop/orderinquiryview.php?od_id=1&uid=a"}
    assert {"/bbs/qaview.php?qa_id=7", "/bbs/memo_view.php?me_id=4&kind=send"} <= set(seen)
    assert not any("me_id=3" in path for path in opened)  # 받은 쪽지를 열면 읽은 것이 된다


def test_a_screen_with_nothing_to_show_is_skipped(browser):
    (found, seen, skipped), _ = tour(browser, {"/shop/orderaddress.php": AWAY, "/shop/mypage.php": "마이페이지"})

    assert "/shop/orderaddress.php (자료가 없습니다.)" in skipped and "/shop/coupon.php (없는 화면)" in skipped
    assert "/shop/mypage.php" in seen
    assert not [f for f in found if "orderaddress" in f.page]


def test_a_window_that_tells_there_is_nothing_and_stays_open_is_skipped(browser):
    (found, _, skipped), _ = tour(browser, {"/shop/orderaddress.php": "<script>alert('배송지 목록 자료가 없습니다.'); window.close()</script>"})

    assert "/shop/orderaddress.php (배송지 목록 자료가 없습니다.)" in skipped and not [f for f in found if f.code == "dialog"]


def test_opens_the_member_form_behind_the_password_but_does_not_save(browser):
    confirm = """<div id="container"><form onsubmit="location.href = this.mb_password.value === 'pw' ? '/bbs/register_form.php' : '/'; return false">
      <input type="password" name="mb_password"><input type="submit" value="확인"></form></div>"""
    form = '<form id="fregisterform" action="/bbs/register_form_update.php"><input style="width: 900px"><button type="submit">정보수정</button></form>'
    (found, _, _), opened = tour(browser, {check_member.CONFIRM: confirm, "/bbs/register_form.php": form})

    assert {f.page.partition(" @")[0] for f in found if f.code == "overflow"} == {"/bbs/register_form.php (정보 수정)"}
    assert not any("update" in path for path in opened)


def test_opens_the_windows_of_a_post_and_an_item(browser):
    pages = {"/": IN + '<a href="/bbs/board.php?bo_table=free">자유</a><a href="/bbs/board.php?bo_table=free&wr_id=3">글</a><a href="/shop/item.php?it_id=9">상품</a>',
             "/bbs/board.php?bo_table=free": '<div id="bo_list"></div>',
             "/bbs/board.php?bo_table=free&wr_id=3": '<div id="bo_v"><a href="/bbs/scrap_popin.php?bo_table=free&wr_id=3">스크랩</a></div>',
             "/bbs/scrap_popin.php?bo_table=free&wr_id=3": "<script>if (window.name !== 'win_scrap') location.replace('/in')</script>스크랩하기",
             "/shop/item.php?it_id=9": "상품", "/shop/itemuseform.php?it_id=9": "후기 쓰기", "/shop/itemqaform.php?it_id=9": AWAY}
    (_, seen, skipped), _ = tour(browser, pages)

    assert {"/bbs/scrap_popin.php?bo_table=free&wr_id=3", "/shop/itemuseform.php?it_id=9"} <= set(seen)
    assert "/shop/itemqaform.php?it_id=9 (자료가 없습니다.)" in skipped


def test_a_site_without_a_shop_is_not_asked_for_orders(browser):
    _, opened = tour(browser, {}, shop=False)

    assert not [path for path in opened if re.match("/shop/", path)]


def test_the_order_form_is_seen_only_when_asked(browser, monkeypatch):
    asked = []
    monkeypatch.setattr(check_member, "look_at_orders", lambda page, base, items, theme, shots: asked.append(items) or [])
    pages = {"/": IN + '<a href="/shop/item.php?it_id=9">상품</a>', "/shop/item.php?it_id=9": "상품"}

    tour(browser, pages)
    assert asked == []

    tour(browser, pages, cart=True)
    assert asked == [["/shop/item.php?it_id=9"]]


def test_asks_for_the_login_through_the_environment(monkeypatch, capsys):
    monkeypatch.delenv("G5_ID", raising=False)
    monkeypatch.delenv("G5_PW", raising=False)

    assert check_member.main(["http://site.test", "--theme", "mine"]) == 2
    assert "G5_ID" in capsys.readouterr().err
