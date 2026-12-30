"""상품 상세 화면. 기본 스킨의 짜임과 원본 스타일을 작게 옮겨 놓고 틀의 스타일과 스크립트를 얹어 본다."""
import pytest
from conftest import FRAME

ORIGINAL = """* {box-sizing: border-box} body, h1, h2, h3, h4, p, ul {margin: 0; padding: 0} h1, h2, h3, h4 {font-size: 1em} ul {list-style: none} body {font-size: 12px}
#sit_inf :is(h2, h3), #sit_dvr h2 {position: absolute; font-size: 0; line-height: 0} #sit_inf_open {width: 100%} .sit_ov_tbl {width: 100%} .sit_ov_tbl td {padding: 10px 0}
#sit_pvi_thumb img {border: 1px solid} #btn_wish i {font-size: 1.6em} #sit_ov_btn::after {display: block; content: ""} #sit_ov_btn button {width: 186px; height: 50px; margin-right: 5px} .sit_btn_wish {width: 65px; height: 50px}"""
DOT = "data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw=="
EXPLAN = """<h3 id="title">첫 제목</h3><p id="text">설명 글</p><p id="cut1"><img src="{dot}" width="600" height="300"></p><p id="cut2"><img src="{dot}" width="600" height="300"></p>
<h4>제품 정보</h4><table id="spec"><tbody><tr><th>소재</th><td>알루미늄</td></tr></tbody></table><table id="layout"><tbody><tr><td>왼쪽</td><td>오른쪽</td></tr></tbody></table><ul id="care"><li>마른 천으로 닦는다</li></ul>"""
ITEM = """<!doctype html><html lang="ko"><meta charset="utf-8"><style>{css}</style><main id="container"><div class="shop-content"><div id="sit">
<div id="sit_ov_from"><div id="sit_ov_wrap"><div id="sit_pvi"><div id="sit_pvi_big"><a class="popup_item_image visible"><img src="{dot}#big1"></a><a class="popup_item_image"><img src="{dot}#big2"></a><a id="popup_item_image" class="popup_item_image">확대</a></div>
<ul id="sit_pvi_thumb"><li><a class="img_thumb"><img src="{dot}#small1" width="70" height="70"></a></li><li><a class="img_thumb"><img src="{dot}#small2" width="70" height="70"></a></li></ul></div>
<section id="sit_ov"><h2 id="sit_title">상품</h2><div class="sit_info"><table class="sit_ov_tbl"><colgroup><col class="grid_3"><col></colgroup><tbody>{price}<tr id="maker"><th scope="row">제조사</th><td>우리</td></tr></tbody></table></div>
<div id="sit_ov_btn"><button class="sit_btn_cart">장바구니</button><button class="sit_btn_buy">바로구매</button><a class="sit_btn_wish">찜</a></div></section></div></div>
<section id="sit_rel"><h2>관련상품</h2></section>
<section id="sit_info"><div id="sit_tab"><ul class="tab_con"><li id="sit_inf"><h2 class="contents_tit"><span>상품 정보</span></h2><h3 id="hidden">상품 상세설명</h3><div id="sit_inf_explan">{explan}</div>
<h3 id="notice">상품 정보 고시</h3><table id="sit_inf_open"><tbody><tr><th scope="row">색상</th><td>상품페이지 참고</td></tr></tbody></table></li></ul></div></section>
</div></div></main><script>{js}</script></html>"""
PRICE = """<tr id="before"><th scope="row">시중가격</th><td>{before}원</td></tr><tr class="tr_price"><th scope="row">판매가격</th><td><strong>{now}원</strong><input type="hidden" id="it_price" value="{value}"></td></tr>"""


def price(before, now):
    return PRICE.format(before=f"{before:,}", now=f"{now:,}", value=now)


@pytest.fixture
def item(browser):
    pages = []

    def show(rows=price(59000, 41000), width=1440, explan=EXPLAN, change=lambda html: html):
        css = ORIGINAL + "".join((FRAME / f"css/{name}.css").read_text(encoding="utf-8") for name in ("gt.tokens", "gt.inner", "gt.tone"))
        html = change(ITEM).replace("{explan}", explan).replace("{price}", rows).replace("{dot}", DOT).replace("{css}", css)
        page = browser.new_page(viewport={"width": width, "height": 900})
        pages.append(page)
        page.crashes = []
        page.on("pageerror", lambda error: page.crashes.append(str(error)))
        page.set_content(html.replace("{js}", (FRAME / "js/gt.frame.js").read_text(encoding="utf-8")))
        return page

    yield show
    for page in pages:
        page.close()


def style(page, selector, name):
    return page.evaluate("([s, n]) => getComputedStyle(document.querySelector(s))[n]", [selector, name])


def size(page, selector, name="fontSize"):
    return float(style(page, selector, name).removesuffix("px"))


def test_headings_the_seller_wrote_are_seen_and_the_skins_own_stay_hidden(item):
    page = item()

    assert size(page, "#title") > size(page, "#text") >= 15
    assert style(page, "#title", "position") == "static"
    assert size(page, "#hidden") == 0
    assert size(page, "#notice") > 15  # 고시 표에는 이름이 있어야 위의 설명과 나뉜다


def test_tables_and_lists_the_seller_wrote_have_a_shape(item):
    page = item()
    wide = page.evaluate("spec.offsetWidth / document.querySelector('#sit_inf_explan').offsetWidth")

    assert wide == 1 and style(page, "#spec td", "borderBottomWidth") == "1px" and size(page, "#spec th", "paddingTop") >= 10
    assert style(page, "#layout td", "borderBottomWidth") == "0px"  # 사진을 나란히 놓으려고 쓴 표에는 선을 긋지 않는다
    assert style(page, "#care", "listStyleType") == "disc"


def test_pictures_cut_into_pieces_join_without_a_gap(item):
    page = item()

    assert page.evaluate("cut2.querySelector('img').getBoundingClientRect().top - cut1.querySelector('img').getBoundingClientRect().bottom") == 0


def test_a_small_picture_among_words_keeps_the_gap_between_paragraphs(item):
    page = item(explan='<p id="one">웃는 글 <img src="{dot}" width="16" height="16"></p><p id="two">다음 글</p>')

    assert page.evaluate("two.getBoundingClientRect().top - one.getBoundingClientRect().bottom") >= 6


@pytest.mark.parametrize("width", [375, 1440])
def test_short_cells_beside_a_long_one_stay_in_one_piece(item, width):
    page = item(width=width, explan="<table><tr><th>사이즈</th><th>총장</th><th>비고</th></tr><tr><td>102cm</td><td>64</td><td>" + "입고 때마다 조금씩 다를 수 있습니다 " * 4 + "</td></tr></table>")
    lines = page.evaluate("[...document.querySelectorAll('#sit_inf_explan :is(th, td):not(:last-child)')].map(e => { const r = document.createRange(); r.selectNodeContents(e); return r.getClientRects().length; })")

    assert lines == [1, 1, 1, 1]


@pytest.mark.parametrize("width", [375, 1440])
def test_a_table_that_only_places_things_is_left_alone(item, width):
    inner = "<table><tr><th>이름</th><td>값</td></tr></table>"
    page = item(width=width, explan=f'<table id="outer"><tr><td id="cell">{inner}</td><td>글</td></tr></table><table id="four"><tr>' + "<td>글</td>" * 4 + "</tr></table>")

    assert style(page, "#cell", "borderBottomWidth") == "0px" and style(page, "#four", "display") == "table"


def test_the_price_leads_and_shows_how_much_is_off(item):
    page = item()

    assert page.inner_text(".tr_price td").split() == ["할인율", "30%", "41,000원"]  # 홈의 카드처럼 내림한다. 「할인율」은 화면 읽기 프로그램만 읽는다
    assert size(page, ".tr_price strong") >= 26
    assert "line-through" in style(page, "#before td", "textDecorationLine")
    assert page.evaluate("maker.offsetHeight") <= 34


@pytest.mark.parametrize("before, now", [(41000, 41000), (30000, 41000)])
def test_an_item_that_is_not_cheaper_shows_no_old_price(item, before, now):
    page = item(price(before, now))

    assert page.locator("#before").count() == 0 and page.locator(".gt-off").count() == 0


def test_a_price_below_zero_is_not_a_discount(item):
    page = item(PRICE.format(before="59,000", now="-1", value=-1))

    assert page.locator(".gt-off").count() == 0


@pytest.mark.parametrize("answer", ["전화문의", "판매중지"])
def test_an_item_without_a_price_keeps_its_row(item, answer):
    page = item(f'<tr id="ask"><th scope="row">판매가격</th><td>{answer}</td></tr>')

    assert page.inner_text("#ask").split() == ["판매가격", answer]


def test_small_pictures_are_sharp_and_mark_the_one_on_show(item):
    page = item()
    assert page.evaluate("[...document.querySelectorAll('.img_thumb img')].map(e => e.src.split('#')[1])") == ["big1", "big2"]
    assert page.evaluate("document.querySelector('.img_thumb img').getBoundingClientRect().width") > 100

    marked = "[...document.querySelectorAll('.img_thumb')].map(e => e.classList.contains('is-on'))"
    assert page.evaluate(marked) == [True, False]
    page.evaluate("document.querySelectorAll('#sit_pvi_big > a').forEach((e, n) => e.classList.toggle('visible', n === 1))")  # 코어의 스크립트가 하는 일
    page.wait_for_function(marked + "[1]")


def test_the_picture_on_show_is_told_to_screen_readers(item):
    assert item().evaluate("[...document.querySelectorAll('.img_thumb')].map(e => e.getAttribute('aria-current'))") == ["true", None]


@pytest.mark.parametrize("change", [
    lambda html: html.replace('<img src="{dot}#small2" width="70" height="70">', ""),  # 작은 사진 하나를 만들지 못했다
    lambda html: html.replace('<li><a class="img_thumb"><img src="{dot}#small2" width="70" height="70"></a></li>', ""),
    lambda html: html.replace('<section id="sit_rel"><h2>관련상품</h2></section>', ""),
])
def test_a_missing_part_does_not_stop_the_other_scripts(item, change):
    page = item(change=change)

    assert page.crashes == [] and page.locator(".gt-off").count() == 1


@pytest.mark.parametrize("count, place", [(5, "sticky"), (10, "static")])
def test_the_pictures_follow_only_when_all_of_them_fit(item, count, place):
    page = item(change=lambda html: html.replace("</ul></div>\n<section id=\"sit_ov\">", "<li></li>" * (count - 2) + "</ul></div>\n<section id=\"sit_ov\">"))

    assert page.locator("#sit_pvi_thumb li").count() == count and style(page, "#sit_pvi", "position") == place


def test_the_description_comes_before_related_items(item):
    page = item()

    assert page.evaluate("[...document.querySelector('#sit').children].map(e => e.id)") == ["sit_ov_from", "sit_info", "sit_rel"]


@pytest.mark.parametrize("width", [375, 1440])
def test_the_buttons_reach_the_edge_of_the_column(item, width):
    page = item(width=width)

    assert page.evaluate("document.querySelector('#sit_ov_btn').getBoundingClientRect().right - document.querySelector('.sit_btn_wish').getBoundingClientRect().right") == pytest.approx(0, abs=0.5)
