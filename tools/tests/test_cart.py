"""장바구니 검사를 작은 가짜 쇼핑몰에서 돌려 본다. 무엇이 잘못돼도 담은 것을 비워야 한다."""
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import check_site
import pytest
from check_site import ERROR, WARN, first_with, item_to_buy, look_around, visit_cart

ITEM = "/shop/item.php?it_id=1"
CLEAR = """<button onclick="if (confirm('비울까요')) location = '/clear'; return false; 'alldelete'">비우기</button>"""


class Shop:
    def __init__(self):
        self.cart, self.button, self.can_clear = [], """<button class="sit_btn_cart" onclick="location='/add'">담기</button>""", True
        self.items = {}

    def page(self, path):
        if path == "/add":
            self.cart.append(1)
        if path == "/clear" and self.can_clear:
            self.cart.clear()
        if path in self.items:
            return self.items[path]
        if path == ITEM:
            return f'<div id="sit_ov_btn">{self.button}</div>'
        if path == "/shop/orderform.php":
            return "<p>주문서</p>"
        if not self.cart:
            return '<table><tr><td class="empty_table">비었습니다</td></tr></table>' + CLEAR  # 코어도 단추를 남긴다
        return CLEAR + """<div id="sod_bsk_act"><button onclick="location='/shop/orderform.php'">주문하기</button></div>"""


@pytest.fixture
def shop():
    state = Shop()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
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
