"""장바구니 검사를 작은 가짜 쇼핑몰에서 돌려 본다. 무엇이 잘못돼도 담은 것을 비워야 한다."""
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import check_site
import pytest
from check_site import ERROR, WARN, visit_cart

ITEM = "/shop/item.php?it_id=1"
CLEAR = """<button onclick="if (confirm('비울까요')) location = '/clear'; return false; 'alldelete'">비우기</button>"""


class Shop:
    def __init__(self):
        self.cart, self.button, self.can_clear = [], """<button class="sit_btn_cart" onclick="location='/add'">담기</button>""", True

    def page(self, path):
        if path == "/add":
            self.cart.append(1)
        if path == "/clear" and self.can_clear:
            self.cart.clear()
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
