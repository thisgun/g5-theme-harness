"""장바구니 검사를 작은 가짜 쇼핑몰에서 돌려 본다. 무엇이 잘못돼도 담은 것을 비워야 한다."""
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import check_member
import check_site
import pytest
from check_site import ERROR, WARN, first_with, item_to_buy, look_around, visit_cart

ITEM = "/shop/item.php?it_id=1"
CLEAR = """<button onclick="if (confirm('비울까요')) location = '/clear'; return false; 'alldelete'">비우기</button>"""

TAKE = """<button onclick="location = '/take?' + [...document.querySelectorAll('[name^=ct_chk]:checked')].map(e => e.nextElementSibling.value); 'seldelete'">선택삭제</button>"""


class Shop:
    def __init__(self):
        self.cart, self.button, self.can_clear = [], """<button class="sit_btn_cart" onclick="location='/add'">담기</button>""", True
        self.items, self.order_form = {}, "<p>주문서</p>"

    def page(self, path):
        if path == "/add":
            self.cart.append("1")
        if path.startswith("/take?") and self.can_clear:
            self.cart = [item for item in self.cart if item not in path.partition("?")[2].split(",")]
        if path == "/shop/cart.php":
            self.selected = False  # 코어도 장바구니를 열면 주문 선택을 되돌린다
        if path == "/clear" and self.can_clear:
            self.cart.clear()
        if path in self.items:
            return self.items[path]
        if path == ITEM:
            return f'<div id="sit_ov_btn">{self.button}</div>'
        if path == "/shop/orderform.php":
            self.selected = True
            return self.order_form
        if not self.cart:
            return '<table><tr><td class="empty_table">비었습니다</td></tr></table>' + CLEAR  # 코어도 단추를 남긴다
        rows = "".join(f'<input type="checkbox" name="ct_chk[{n}]" checked><input type="hidden" name="it_id[{n}]" value="{item}">' for n, item in enumerate(self.cart))
        return CLEAR + rows + TAKE + """<div id="sod_bsk_act"><button onclick="location='/shop/orderform.php'">주문하기</button></div>"""


@pytest.fixture
def shop():
    state = Shop()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/pay.js":
                time.sleep(5)  # 결제사의 스크립트는 첫 접속에 늦게 온다
            body = f'<!doctype html><meta charset="utf-8"><style>* {{font-family: Pretendard}}</style><body>{state.page(self.path)}'.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    state.base = f"http://127.0.0.1:{server.server_port}/"
    yield state
    server.shutdown()
    server.server_close()


@pytest.fixture
def page(browser):
    opened = browser.new_page()
    yield opened
    opened.close()


def run(page, shop):
    return [(f.level, f.code) for f in visit_cart(page, shop.base, ITEM, "mine", None)]


def test_puts_one_item_in_and_takes_it_out(page, shop):
    assert run(page, shop) == [(WARN, "cart")]  # 가짜 쇼핑몰에는 휴대폰용 주문서가 없다
    assert shop.cart == []


def test_waits_for_an_order_form_that_loads_a_slow_script_from_outside(page, shop, monkeypatch):
    page.set_default_navigation_timeout(4000)  # 다른 화면은 바쁜 컴퓨터에서도 이 안에 열린다
    monkeypatch.setattr(shop, "order_form", '<script src="/pay.js"></script><p>주문서</p>')

    assert run(page, shop) == [(WARN, "cart")]


def test_empties_the_cart_even_when_measuring_breaks(page, shop, monkeypatch):
    from playwright.sync_api import Error

    def broken(*args):
        assert shop.cart  # 담은 뒤에 깨진다
        raise Error("화면이 닫혔습니다")

    monkeypatch.setattr(check_site, "measure_widths", broken)

    assert run(page, shop) == [(ERROR, "cart")]
    assert shop.cart == []


def test_says_so_when_the_cart_cannot_be_emptied(page, shop):
    shop.can_clear = False

    assert (ERROR, "cart-left") in run(page, shop)


def test_an_item_that_needs_an_option_does_not_stop_the_check(page, shop, monkeypatch):
    monkeypatch.setattr(check_site, "ADD_TIMEOUT_MS", 500)
    shop.button = """<button class="sit_btn_cart" onclick="alert('선택옵션을 고르세요')">담기</button>"""

    found = visit_cart(page, shop.base, ITEM, "mine", None)

    assert [(f.level, f.code) for f in found] == [(WARN, "cart")] and "선택옵션을 고르세요" in found[0].detail


def test_picks_an_item_that_can_be_bought_without_choosing(page, shop):
    paths = [f"/shop/item.php?it_id={name}" for name in ("option", "soldout", "plain", "later")]
    buy = '<div id="sit_ov_btn"><button class="sit_btn_cart">담기</button></div>'
    shop.items = dict(zip(paths, ['<select class="it_option"><option>선택</option></select>' + buy, "<p>품절</p>", buy, buy]))

    assert item_to_buy(page, shop.base, paths) == paths[2]
    assert item_to_buy(page, shop.base, paths[:2]) == paths[0]  # 모두 안 되면 첫 상품으로 까닭을 알린다
    assert item_to_buy(page, shop.base, []) is None


def test_finds_the_first_page_that_shows_what_is_wanted(page, shop):
    secret, post, gallery = (f"/bbs/board.php?bo_table=a&wr_id={n}" for n in range(3))
    shop.items = {secret: '<div id="pw_confirm">비밀글</div>', post: '<article id="bo_v">글</article>', gallery: '<div id="bo_gall"></div>'}

    assert first_with(page, shop.base, [secret, post, gallery], "#bo_v") == post
    assert first_with(page, shop.base, [secret, post, gallery], "#bo_gall") == gallery
    assert first_with(page, shop.base, [secret], "#bo_v") is None


def test_a_page_that_does_not_open_is_passed_over(page, shop):
    post = "/bbs/board.php?bo_table=a&wr_id=1"
    shop.items = {post: '<article id="bo_v">글</article>'}

    assert first_with(page, shop.base, ["http://127.0.0.1:1/", post], "#bo_v") == post


def test_follows_a_post_that_only_its_board_links_to(page, shop, monkeypatch):
    board, secret, post = "/bbs/board.php?bo_table=a", "/bbs/board.php?bo_table=a&wr_id=1", "/bbs/board.php?bo_table=a&wr_id=2"
    shop.items = {post: '<article id="bo_v">글</article>'}
    links = {"/": [board], board: [secret, post]}
    monkeypatch.setattr(check_site, "visit", lambda page, base, path, *rest: ([], [base.rstrip("/") + link for link in links.get(path, [])]))

    seen = look_around(page, shop.base, "mine", [], None, False)[1]

    assert board in seen and post in seen and secret not in seen


def test_a_member_with_an_empty_cart_gets_one_item_that_is_taken_out_again(page, shop, monkeypatch):
    carts = []
    monkeypatch.setattr(check_site, "measure_widths", lambda *args: carts.append(list(shop.cart)) or [])

    check_member.look_at_orders(page, shop.base, [ITEM], "mine", None)

    assert carts == [["1"], ["1"]] and shop.cart == []  # 담은 장바구니와 주문서를 보고 뺐다


def test_what_the_member_puts_in_while_the_check_runs_is_left_alone(page, shop, monkeypatch):
    monkeypatch.setattr(check_site, "measure_widths", lambda *args: "7" in shop.cart or shop.cart.append("7") or [])  # 다른 브라우저에서 담는다
    monkeypatch.setattr(check_site, "measure_filled", lambda *args: check_site.measure_widths() and [])

    check_member.look_at_orders(page, shop.base, [ITEM], "mine", None)

    assert shop.cart == ["7"]


def test_a_test_item_that_cannot_be_taken_out_of_a_members_cart_is_told(page, shop):
    shop.can_clear = False

    assert (ERROR, "cart-left") in [(f.level, f.code) for f in check_member.look_at_orders(page, shop.base, [ITEM], "mine", None)]


def test_what_a_member_already_put_in_the_cart_is_left_alone(page, shop):
    shop.cart = ["전부터 있던 것"]
    opened = []
    page.on("request", lambda request: opened.append(request.url))

    found = check_member.look_at_orders(page, shop.base, [ITEM], "mine", None)

    assert shop.cart == ["전부터 있던 것"] and not shop.selected
    assert not [url for url in opened if "/add" in url or "/take" in url or "/clear" in url]
    assert [(f.level, f.code) for f in found] == [(WARN, "cart")]  # 가짜 쇼핑몰에는 휴대폰용 주문서가 없다


def test_a_cart_that_does_not_open_is_not_taken_for_an_empty_one(page, shop, monkeypatch):
    monkeypatch.setattr(shop, "page", lambda path: "<p>점검 중</p>")

    found = check_member.look_at_orders(page, shop.base, [ITEM], "mine", None)

    assert [(f.level, f.code) for f in found] == [(ERROR, "cart")]


def test_a_shop_without_an_item_to_put_in_says_so(page, shop):
    assert [(f.level, f.code) for f in check_member.look_at_orders(page, shop.base, [], "mine", None)] == [(WARN, "cart")]
