"""틀의 스타일과 스크립트를 진짜 브라우저에서 움직여 본다. PHP 없이, 같은 이름을 쓰는 작은 화면으로 본다."""
import re

import pytest
from conftest import FRAME

HTML = """<!doctype html><html lang="ko"><meta charset="utf-8"><style>{css}</style>
<body><div class="gt-top-mark" data-gt-top></div>
<header class="gt-header gt-header--over" data-gt-header><div class="gt-header__in">
<button type="button" class="gt-header__btn gt-header__menu" id="open" data-gt-open="gt-drawer">메뉴</button><p class="gt-logo"><a href="#">로고</a></p>
<nav class="gt-nav"><ul>
<li class="gt-nav__item gt-nav__item--mega" data-gt-menu id="mega"><button type="button" class="gt-nav__link" aria-expanded="false">카테고리</button><div class="gt-mega"><ul class="gt-mega__in"><li><a href="#">데스크</a></li></ul></div></li>
<li class="gt-nav__item" data-gt-menu id="sub"><a class="gt-nav__link" href="#news">소식</a><div class="gt-sub"><ul><li><a href="#">공지</a></li></ul></div></li>
<li class="gt-nav__item is-sale" id="sale"><a class="gt-nav__link" href="#">할인상품</a></li></ul></nav>
<form class="gt-find"><input type="search"><button type="submit" id="find">찾기</button></form></div></header>
<dialog id="gt-drawer" class="gt-drawer"><button type="button" data-gt-close>닫기</button><a href="#one" id="inside">구역으로</a><a href="javascript:void 0" id="away">다른 화면</a></dialog>
<main id="container" class="gt-main gt-main--home">
<section class="gt-hero" data-gt-hero><div class="gt-hero__track" data-gt-track>
<div class="gt-hero__slide"><a href="#hit">1<span class="gt-hero__copy" id="copy"><span class="gt-btn gt-btn--fill" id="more">자세히 보기</span></span></a></div><div class="gt-hero__slide">2</div><div class="gt-hero__slide">3</div></div>
<div class="gt-hero__control"><button type="button" data-gt-prev>이전</button><b data-gt-now>1</b><button type="button" data-gt-next>다음</button><button type="button" data-gt-pause aria-pressed="false">멈춤</button></div></section>
<section class="gt-section" style="padding-top: 900px"><h2 class="gt-reveal" id="one">구역</h2></section>
<ul class="gt-reveal-group" id="cards"><li style="height:200px">1</li><li style="height:200px">2</li></ul>
<div style="height: 1800px"></div>
<div class="gt-rail" data-gt-rail id="rail"><ul class="gt-cards gt-cards--rail" data-gt-track>{cards}</ul>
<button type="button" class="gt-round gt-rail__prev" data-gt-prev hidden>이전</button><button type="button" class="gt-round gt-rail__next" data-gt-next hidden>다음</button></div>
<div class="gt-tabs" role="tablist" data-gt-tabs><button type="button" role="tab" id="t1" aria-controls="p1" aria-selected="true">하나</button><button type="button" role="tab" id="t2" aria-controls="p2" aria-selected="false" tabindex="-1">둘</button></div>
<div id="p1">첫 묶음</div><div id="p2" hidden>둘째 묶음</div>
<div class="gt-card"><button type="button" class="btn_cart" id="add">담기</button><div class="cart-layer"></div></div></main>
<span data-gt-cart-count hidden>0</span>
<button type="button" data-gt-mode id="mode" aria-pressed="false">어두운 화면</button>
<button type="button" class="gt-up" data-gt-up hidden>위로</button>
<script>{js}</script></body></html>"""


def render():
    css = "\n".join((FRAME / "css" / name).read_text(encoding="utf-8") for name in ("gt.tokens.css", "gt.frame.css", "gt.home.css", "gt.motion.css"))
    js = "\n".join((FRAME / "js" / name).read_text(encoding="utf-8") for name in ("gt.frame.js", "gt.reveal.js"))
    # 코어의 담기 스크립트가 보내는 신호만 흉내 낸다: done(보낸 주소, 보낸 값, 받은 HTML)
    js = "window.jQuery = () => ({ajaxSuccess: f => (window.sent ||= []).push(f)}); window.done = (url, data, text) => sent.forEach(f => f({}, {responseText: text}, {url, data}));" + js
    cards = "".join(f'<li class="gt-card"><a href="#card">상품 {n}</a></li>' for n in range(12))
    return HTML.replace("{cards}", cards).replace("{css}", "*, :after, :before {box-sizing: border-box} ul {margin:0; padding:0; list-style:none} button {font-size: 14px}" + css).replace("{js}", js)


@pytest.fixture
def page(browser):
    opened = browser.new_page(viewport={"width": 1440, "height": 900})
    opened.set_content(render())
    yield opened
    opened.close()


def style(page, selector, name):
    return page.evaluate("([s, n]) => getComputedStyle(document.querySelector(s))[n]", [selector, name])


def until(page, expression, arg=None):
    """정해진 시간 대신 상태가 될 때까지 기다린다. 끝내 안 되면 여기서 실패한다."""
    page.wait_for_function(expression, arg=arg, timeout=5000)


def until_style(page, selector, name, value):
    until(page, "([s, n, v]) => getComputedStyle(document.querySelector(s))[n] === v", [selector, name, value])


def until_slide(page, number):
    """번호가 바뀌고 미끄러짐도 멈출 때까지"""
    until(page, """n => { const t = document.querySelector('[data-gt-track]'), s = t.children[n - 1];
      return document.querySelector('[data-gt-now]').textContent === String(n)
        && Math.abs(s.getBoundingClientRect().left - t.getBoundingClientRect().left) < 2 && !t.classList.contains('is-dragging'); }""", number)


def scroll(page, y):
    page.evaluate("y => window.scrollTo(0, y)", y)


CLEAR, WHITE, INK = "rgba(0, 0, 0, 0)", "rgb(255, 255, 255)", "rgb(27, 28, 30)"
SOLID = "color(srgb 1 1 1 / 0.96)"


def test_header_is_clear_over_the_picture_and_solid_after_scrolling(page):
    page.mouse.move(700, 600)
    until_style(page, ".gt-header", "backgroundColor", CLEAR)
    assert style(page, ".gt-header", "color") == INK
    page.add_style_tag(content=":root {--gt-hero-ink: #fff; --gt-hero-tint: #222; --gt-hero-sale: #fff; --gt-hero-point: #e9c9a0}")  # 어두운 사진을 쓰는 테마
    assert style(page, ".gt-header", "color") == style(page, ".gt-hero", "color") == style(page, "#sale > a", "color") == WHITE
    assert style(page, "#find", "color") == INK  # 검색 상자는 늘 밝은 바탕이다
    page.hover("#more")
    until_style(page, "#more", "backgroundColor", "rgb(233, 201, 160)")  # 올린 단추도 어두운 배너의 색을 쓴다
    until_style(page, "#more", "color", "rgb(34, 34, 34)")  # 글자색도 바탕처럼 서서히 바뀐다
    assert not page.is_visible(".gt-up")

    scroll(page, 500)
    until_style(page, ".gt-header", "backgroundColor", SOLID)
    assert style(page, ".gt-header", "color") == INK
    assert page.evaluate("document.querySelector('.gt-header').getBoundingClientRect().top") == 0
    page.wait_for_selector(".gt-up", state="visible")

    scroll(page, 0)
    until_style(page, ".gt-header", "backgroundColor", CLEAR)


def test_open_menu_gives_the_header_a_background(page):
    page.hover("#mega > button")
    page.wait_for_selector(".gt-mega", state="visible")
    until_style(page, ".gt-header", "backgroundColor", SOLID)

    page.click("#mega > button")  # 마우스를 올려 열린 메뉴를 누르면 닫히지 않는다
    page.wait_for_timeout(400)
    assert page.is_visible(".gt-mega")
    page.mouse.move(700, 850)
    page.wait_for_selector(".gt-mega", state="hidden")


def test_menus_work_with_the_keyboard(page):
    page.focus("#mega > button")
    page.keyboard.press("Enter")
    assert page.get_attribute("#mega > button", "aria-expanded") == "true"
    page.keyboard.press("Escape")
    assert page.get_attribute("#mega > button", "aria-expanded") == "false"

    page.wait_for_selector(".gt-mega", state="hidden")
    page.keyboard.press("Tab")
    page.wait_for_selector("#sub .gt-sub", state="visible")
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.textContent") == "공지"


def test_drawer_opens_and_closes(page):
    page.set_viewport_size({"width": 375, "height": 800})
    is_open = "document.getElementById('gt-drawer').open"
    page.click("#open")
    until(page, is_open)
    until(page, "document.getAnimations().length === 0")
    page.mouse.click(365, 400)  # 바깥
    until(page, "!" + is_open)

    page.click("#open")
    page.focus("[data-gt-close]")
    page.keyboard.press("Enter")
    until(page, "!" + is_open)


def test_banner_moves_by_button_and_by_mouse_drag_without_following_the_link(page):
    page.click("[data-gt-next]")
    until_slide(page, 2)
    page.click("[data-gt-prev]")
    until_slide(page, 1)

    page.mouse.move(1000, 400)
    page.mouse.down()
    page.mouse.move(600, 400, steps=8)
    page.mouse.up()
    until_slide(page, 2)
    assert "#hit" not in page.url
    page.click("[data-gt-prev]")
    until_slide(page, 1)
    page.mouse.click(700, 300)
    until(page, "location.hash === '#hit'")


def test_blocks_appear_again_every_time_in_both_directions(page):
    until_style(page, "#one", "opacity", "0")
    for y, opacity in ((1300, "1"), (3000, "0"), (1300, "1"), (0, "0")):  # 화면 밖으로 완전히 나가면 다시 기다린다
        scroll(page, y)
        until_style(page, "#one", "opacity", opacity)
        if opacity == "1":
            until_style(page, "#cards > li:last-child", "opacity", "1")


def test_reduced_motion_shows_everything_at_once(browser):
    page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
    page.set_content(render())
    until_style(page, "#one", "opacity", "1")
    assert page.get_attribute("[data-gt-pause]", "aria-pressed") == "true"
    page.close()


def test_first_touch_opens_the_submenu_and_the_second_follows_the_link(browser):
    page = browser.new_page(viewport={"width": 1180, "height": 800}, has_touch=True)
    page.set_content(render())
    page.tap("#sub > a")
    page.wait_for_selector("#sub .gt-sub", state="visible")
    assert page.evaluate("location.hash") == ""
    page.tap("#sub > a")
    until(page, "location.hash === '#news'")
    page.close()


def test_a_drag_that_the_browser_cancels_does_not_stick_to_the_mouse(page):
    page.mouse.move(1000, 400)
    page.mouse.down()
    page.mouse.move(900, 400, steps=4)
    page.evaluate("window.dispatchEvent(new PointerEvent('pointercancel'))")
    left = page.evaluate("document.querySelector('[data-gt-track]').scrollLeft")
    page.mouse.move(300, 400, steps=4)
    assert page.evaluate("document.querySelector('[data-gt-track]').scrollLeft") <= left
    page.mouse.up()


def test_escape_closes_a_menu_that_the_mouse_opened(page):
    page.hover("#mega > button")
    page.wait_for_selector(".gt-mega", state="visible")
    page.keyboard.press("Escape")

    page.wait_for_selector(".gt-mega", state="hidden")
    assert page.evaluate("document.activeElement === document.body")  # 밖에 있던 초점은 옮기지 않는다


def test_the_same_banner_stays_when_the_width_changes(page):
    page.click("[data-gt-prev]")
    until_slide(page, 3)
    for width in (375, 1024, 1440):
        page.set_viewport_size({"width": width, "height": 900})
        page.wait_for_timeout(200)
        until_slide(page, 3)


def test_a_row_of_items_moves_by_button_and_by_mouse_and_never_loses_focus(page):
    left = "document.querySelector('#rail [data-gt-track]').scrollLeft"
    prev, following = "#rail [data-gt-prev]", "#rail [data-gt-next]"
    page.locator("#rail").scroll_into_view_if_needed()
    assert not page.is_visible(prev) and page.is_visible(following)

    box = page.locator("#rail [data-gt-track]").bounding_box()
    page.mouse.move(box["x"] + 800, box["y"] + 20)
    page.mouse.down()
    page.mouse.move(box["x"] + 300, box["y"] + 20, steps=8)
    page.mouse.up()
    until(page, left + " > 200")
    assert "#card" not in page.url

    page.wait_for_selector(prev, state="visible")
    page.focus(following)
    for _ in range(4):
        if not page.is_visible(following):
            break
        page.keyboard.press("Enter")
        page.wait_for_timeout(600)
    assert not page.is_visible(following)
    assert page.evaluate("document.activeElement.matches('#rail [data-gt-prev]')")


def test_tabs_change_by_mouse_and_arrow_keys(page):
    page.click("#t2")
    assert page.is_visible("#p2") and not page.is_visible("#p1")
    page.keyboard.press("ArrowRight")
    assert page.is_visible("#p1") and page.evaluate("document.activeElement.id") == "t1"
    assert page.get_attribute("#t2", "tabindex") == "-1"


def test_adding_an_item_updates_the_count_and_the_option_box_returns_focus(page):
    page.evaluate("""done('/shop/ajax.action.php?action=refresh_cart', '', '<div><span class="cart-count">3</span></div>')""")
    assert page.is_visible("[data-gt-cart-count]") and page.text_content("[data-gt-cart-count]") == "3"

    page.click("#add")
    page.evaluate("""() => { const box = document.querySelector('.cart-layer'); box.classList.add('sct_cartop');
      box.innerHTML = '<select><option>크기</option></select><button type="button" class="cartopt_close_btn">닫기</button>';
      box.lastChild.onclick = () => { box.className = 'cart-layer'; box.innerHTML = ''; };
      done('/shop/ajax.action.php', 'action=get_item_option&it_id=1', ''); }""")
    assert page.evaluate("document.activeElement.tagName") == "SELECT"
    page.keyboard.press("Escape")
    until(page, "document.activeElement.id === 'add'")


def test_a_link_to_a_place_on_this_page_closes_the_drawer(page):
    page.set_viewport_size({"width": 375, "height": 800})
    page.click("#open")
    page.click("#away")
    assert page.evaluate("document.querySelector('#gt-drawer').open")
    page.click("#inside")
    until(page, "!document.querySelector('#gt-drawer').open")


def test_the_mode_button_turns_the_page_dark_and_back(page):
    light = style(page, "body", "backgroundColor")
    page.click("#mode")

    assert page.get_attribute("#mode", "aria-pressed") == "true" and page.evaluate("document.documentElement.dataset.theme") == "dark"
    assert style(page, "body", "backgroundColor") != light
    page.click("#mode")
    assert page.get_attribute("#mode", "aria-pressed") == "false" and style(page, "body", "backgroundColor") == light


def test_the_mode_button_leaves_the_bar_on_a_phone(page):
    """휴대폰에서는 서랍 안의 단추를 쓴다"""
    page.evaluate("document.querySelector('.gt-header__in').insertAdjacentHTML('beforeend', '<button type=button class=\"gt-header__btn gt-mode gt-mode--bar\" id=bar>어두운 화면</button>')")

    assert style(page, "#bar", "display") != "none"
    page.set_viewport_size({"width": 375, "height": 800})
    assert style(page, "#bar", "display") == "none"


def test_a_price_is_crossed_out_only_when_the_item_is_cheaper_now(browser):
    """코어의 목록 스킨은 정가와 판매가가 같아도 정가에 줄을 긋는다"""
    costs = {"same": "46,000원 <span class='sct_dict'>46,000원</span>", "sale": "62,000원 <span class='sct_dict'>78,000원</span>", "ask": "전화문의 <span class='sct_dict'>9,000원</span>"}
    page = browser.new_page()
    page.set_content(render().replace("<body>", "<body>" + "".join(f'<div class="sct_cost" id="{name}">{cost}</div>' for name, cost in costs.items())))

    assert [page.locator(f"#{name} .sct_dict").count() for name in costs] == [0, 1, 1]
    page.close()


def test_every_corner_can_be_squared_from_the_tokens():
    fixed = [(path.name, line.strip()[:80]) for path in (FRAME / "css").glob("*.css") for line in path.read_text(encoding="utf-8").splitlines()
             if any(re.search(r"(?<![\w.(])[1-9]\d*px", value) for value in re.findall(r"border-radius:([^;}]*)", line))]

    assert fixed == []


SITE = """<!doctype html><html lang="ko" data-theme="{theme}"><meta charset="utf-8"><style>*, :after, :before {{box-sizing: border-box}} h3, p, dl, dd, ol {{margin: 0; padding: 0}} {css}</style>
<main id="container" class="gt-main {main}">{body}</main></html>"""


def site(browser, body, width, theme="light", more=(), main="gt-main--home"):
    css = "\n".join((FRAME / "css" / name).read_text(encoding="utf-8") for name in ("gt.tokens.css", "gt.frame.css", "gt.inner.css", "gt.tone.css", "gt.home.css", "gt.site.css", *more))
    opened = browser.new_page(viewport={"width": width, "height": 900})
    opened.set_content(SITE.format(theme=theme, css=css, body=body, main=main))
    return opened


def test_compared_rows_stay_level_when_one_product_says_more(browser):
    one = "<article class='gt-compare__one'><h3>제품</h3><div class='gt-compare__text'>{text}</div><dl><div><dt>크기</dt><dd>{size}</dd></div><div class='last'><dt>관리</dt><dd>한 번</dd></div></dl></article>"
    body = "<div class='gt-sec__in'><div class='gt-compare' style='--gt-rows:2'>" + one.format(text="짧다", size="작다") + one.format(text="긴 설명 " * 40, size="아주 긴 값 " * 20) + "</div></div>"
    page = site(browser, body, 1280)
    tops = page.evaluate("[...document.querySelectorAll('.last')].map(e => e.getBoundingClientRect().top)")
    page.set_viewport_size({"width": 375, "height": 900})
    lefts = page.evaluate("[...document.querySelectorAll('article')].map(e => e.getBoundingClientRect().left)")
    page.close()

    assert tops[0] == pytest.approx(tops[1], abs=1) and lefts[0] == lefts[1]


@pytest.mark.parametrize("count", [3, 4, 5, 6, 7])
def test_the_last_step_is_never_left_alone(browser, count):
    page = site(browser, "<div class='gt-sec__in'><div class='gt-steps'><ol>" + "<li><strong>단계</strong>설명</li>" * count + "</ol></div></div>", 1024)
    for width in (1024, 1200, 1280, 1366, 1440, 1920):
        page.set_viewport_size({"width": width, "height": 900})
        tops = page.evaluate("[...document.querySelectorAll('li')].map(e => Math.round(e.getBoundingClientRect().top))")
        assert tops.count(tops[-1]) > 1, (width, tops)
    page.close()


def test_hints_in_dark_fields_can_be_read(browser):
    page = site(browser, "<input id='hint' placeholder='검색어'><div id='sch_res_detail'><div class='switch_field'><label id='and'>AND</label></div></div><p id='ink' style='color: var(--gt-ink-2)'>글</p>", 1280, "dark")
    page.add_style_tag(content=".switch_field label {box-shadow: inset 0 1px 3px rgba(0, 0, 0, 0.3)}")
    hint, ink = page.evaluate("[getComputedStyle(hint, '::placeholder').color, getComputedStyle(ink).color]")
    shadow = style(page, "#and", "boxShadow")
    page.close()

    assert hint == ink and shadow == "none"


def test_four_products_never_leave_one_alone(browser):
    page = site(browser, "<div class='gt-sec__in'><div class='gt-compare' style='--gt-rows:0'>" + "<article class='gt-compare__one'><h3>제품</h3><div>글</div></article>" * 4 + "</div></div>", 768)
    for width in (768, 900, 1024, 1200, 1440):
        page.set_viewport_size({"width": width, "height": 900})
        tops = page.evaluate("[...document.querySelectorAll('article')].map(e => Math.round(e.getBoundingClientRect().top))")
        assert tops.count(tops[-1]) > 1, (width, tops)
    page.close()


@pytest.mark.parametrize("box", ["gt-note", "gt-contact", "gt-section__head"])
def test_tables_written_in_a_page_fill_their_box(browser, box):
    page = site(browser, f"<section class='gt-sec'><div class='{box}'><div id='box'><table><tr><th id='name'>검사</th><td>값</td></tr></table></div></div></section>", 1280)
    wide = page.evaluate("document.querySelector('table').offsetWidth / document.querySelector('#box').offsetWidth")
    align, line = style(page, "#name", "textAlign"), style(page, "#name", "borderBottomWidth")
    page.close()

    assert wide == 1 and align == "left" and line == "1px"


def test_a_wide_table_becomes_named_lines_on_a_phone(browser):
    row = "<tr><th>압력, 누설 시험</th><td data-label='언제'>재료가 들어올 때</td><td data-label='무엇을'>새는 곳이 없는지</td></tr>"
    page = site(browser, f"<div class='gt-note'><table><thead><tr><th>검사</th><th>언제</th><th>무엇을</th></tr></thead><tbody>{row}</tbody></table></div>", 375)
    head, label, wide = page.is_visible("thead"), page.evaluate("getComputedStyle(document.querySelector('td'), '::before').content"), page.evaluate("document.querySelector('td').offsetWidth")
    page.set_viewport_size({"width": 1280, "height": 900})
    page.close()

    assert not head and label == '"언제"' and wide > 280


def test_names_in_a_table_stay_in_one_piece(browser):
    page = site(browser, "<div class='gt-section__head'><table><tr><th id='name'><span>대중교통</span></th><td>○○역에서 00번 버스, 산업단지 입구에서 내려 걸어서 00분</td></tr><tr><th>방문하실 때</th><td>공장 안을 보시려면 하루 전에 약속을 잡아 주세요. 안전모는 저희가 드립니다.</td></tr></table></div>", 375)
    lines = page.evaluate("document.querySelector('#name span').getClientRects().length")
    page.close()

    assert lines == 1


WRITTEN = [("gt-main--page", "<div id='ctt_con'>{}</div>"), ("gt-main--page", "<div id='bo_v_con'>{}</div>"), ("gt-main--home", "<div class='gt-section__head'>{}</div>")]


@pytest.mark.parametrize(("main", "box"), WRITTEN)
def test_short_cells_of_a_written_table_are_not_cut_letter_by_letter(browser, main, box):
    way = "<table><tr><th><span>자가용</span></th><td>나들목에서 읍내 삼거리까지 15분, 거기서 다리까지 10분이에요. 내비게이션이 산길로 안내하면 다리 이름을 찍으세요.</td></tr></table>"
    plain = way.replace("th>", "td>")  # 편집기로 만든 표에는 이름 칸이 없는 것이 많다
    price = "<table><thead><tr><th>객실</th><th>평일</th><th>금요일</th></tr></thead><tbody><tr><td>너럭바위</td><td>{}</td><td>물가에서 가장 가까운 집이라 주말에는 석 달 앞까지 예약이 차 있을 때가 많아요</td></tr></tbody></table>"
    cells = price.format("<span>190,000원</span>") + price.format("<p><span>190,000원</span></p>")
    page = site(browser, box.format(way + plain + cells), 320, main=main)
    page.add_script_tag(path=str(FRAME / "js" / "gt.frame.js"))
    lines = page.evaluate("[...document.querySelectorAll('table span')].map(e => e.getClientRects().length)")
    page.close()

    assert lines == [1, 1, 1, 1]


@pytest.mark.parametrize(("main", "box"), WRITTEN)
@pytest.mark.parametrize("cells", ["<td>{}</td>", "<td>{}</td><td>누리집</td>", "<td>누리집</td><td>{}</td>", "<td>누리집</td><td>{}</td><td>예약</td>"])
def test_a_long_address_does_not_push_a_written_table_out(browser, main, box, cells):
    link = "https://example.com/" + "a" * 90
    page = site(browser, box.format("<table><tr>" + cells.format(link) + "</tr></table>"), 1440, main=main)
    page.add_script_tag(path=str(FRAME / "js" / "gt.frame.js"))
    page.set_viewport_size({"width": 375, "height": 900})
    page.wait_for_timeout(100)
    right = page.evaluate("document.querySelector('table').getBoundingClientRect().right")
    page.close()

    assert right <= 375


@pytest.mark.parametrize(("skin", "html"), [
    ("#bo_list .bo_tit .new_icon", "<div id='bo_list'><div class='bo_tit'><span class='new_icon'>N</span></div></div>"),
    ("#bo_gall .bo_tit .new_icon", "<div id='bo_gall'><div class='bo_tit'><span class='new_icon'>N</span></div></div>"),
    (".lt li .new_icon", "<ul class='lt'><li><span class='new_icon'>N</span></li></ul>"),
])
def test_the_mark_of_a_new_post_takes_the_themes_colors(browser, skin, html):
    core = f"<style>{skin} {{ color: #23db79; background: #b9ffda; }}</style>"
    page = site(browser, core + html + "<i id='want' style='color: var(--gt-accent); background: var(--gt-accent-soft)'></i>", 1280, "dark")
    seen = [[style(page, one, name) for name in ("color", "backgroundColor")] for one in (".new_icon", "#want")]
    page.close()

    assert seen[0] == seen[1]


def test_links_in_the_big_picture_keep_its_ink_when_the_screen_is_dark(browser):
    page = site(browser, "<section class='gt-top'><div class='gt-top__lead'><p id='lead'>글 <a href='#a' id='link'>제품 비교하기</a></p></div></section>", 1280, "dark")
    page.add_style_tag(content="a {color: #fff; text-decoration: none}")
    same, line = style(page, "#link", "color") == style(page, "#lead", "color"), style(page, "#link", "textDecorationLine")
    page.close()

    assert same and line == "underline"


def test_the_scrap_button_grows_with_its_letters(browser):
    core = "<style>#bo_v_share .btn { display: inline-block; box-sizing: border-box; width: 80px; height: 35px; padding: 0 10px; line-height: 35px; }</style>"  # 코어가 폭을 못박는다
    opened = site(browser, core + '<div id="bo_v_share" style="font-size: 20px"><a class="btn btn_b03" href="#"><i style="display: inline-block; width: 20px"></i> 스크랩</a></div>', 375)

    name, button = opened.evaluate("""() => {
      const button = document.querySelector('.btn'), name = document.createRange();
      name.selectNodeContents(button.lastChild);
      return [name, button].map(e => e.getBoundingClientRect().toJSON());
    }""")
    opened.close()

    assert name["height"] < 35 and name["right"] <= button["right"]  # 한 줄이고 단추 안에 있다


ADDRESSES = """<style>#sod_frm table {width: 100%} #sod_frm .tbl_frm01 td {line-height: 45px} .btn_frmline {display: inline-block; height: 30px; padding: 0 10px; line-height: 30px}
#sod_frm_taker .order_choice_place {position: relative; padding-left: 10px} #sod_frm_taker .tbl_frm01 .btn_frmline {position: absolute; top: 8px; right: 10px}</style>
<div id="sod_frm"><section id="sod_frm_taker"><div class="tbl_frm01"><table><tr><td><div class="order_choice_place">
<input type="radio" id="same"> <label for="same">주문자와 동일</label> <input type="radio" id="base"> <label for="base">기본배송지</label> <input type="radio" id="last"> <label for="last">최근배송지(우리 부모님 댁)</label>
<input type="radio" id="new"> <label for="new">신규배송지</label> <a href="#" id="order_address" class="btn_frmline">배송지목록</a></div></td></tr></table></div></section></div>"""  # 코어가 단추를 오른쪽 위에 띄운다


@pytest.mark.parametrize("width", [1440, 1024, 768, 375, 320])
def test_a_member_can_pick_every_address_on_the_order_form(browser, width):
    opened = site(browser, ADDRESSES, width)
    apart, hidden = opened.evaluate("""() => {
      const box = e => e.getBoundingClientRect(), at = e => [box(e).left + box(e).width / 2, box(e).top + box(e).height / 2];
      const radios = [...document.querySelectorAll('input')], button = box(document.querySelector('#order_address'));
      const meets = e => box(e).left < button.right && box(e).right > button.left && box(e).top < button.bottom && box(e).bottom > button.top;
      return [radios.filter(e => Math.abs(at(e)[1] - at(e.labels[0])[1]) > 8).map(e => e.id), radios.flatMap(e => [e, e.labels[0]]).filter(meets).map(e => e.id || e.htmlFor)];
    }""")
    opened.close()

    assert hidden == []  # 배송지목록 단추에 가리지 않는다
    assert apart == []  # 동그라미와 이름이 다른 줄로 갈라지지 않는다


POINTS = """<style>.sod_frm_point {padding: 10px; text-align: right} .sod_frm_point label {float: left; line-height: 30px} #od_temp_point {height: 30px}</style>
<div class="sod_frm_mobile" id="sod_frm"><div class="sod_frm_point"><div id="use"><input type="hidden"><label for="od_temp_point">사용 포인트(100점 단위)</label> <input type="text" id="od_temp_point" value="0" size="30"> 점</div>
<div id="sod_frm_pt_info"><span><strong>보유포인트</strong>5,000점</span></div></div></div>"""  # size 를 크게 줘 파이어폭스처럼 기본 폭이 넓은 입력 칸을 흉내 낸다


@pytest.mark.parametrize("width", [375, 320])
def test_the_points_to_use_stay_on_one_line_on_a_phone(browser, width):
    opened = site(browser, POINTS, width)
    row, field = opened.evaluate("['#use', '#od_temp_point'].map(s => document.querySelector(s).getBoundingClientRect().toJSON())")
    opened.close()

    assert row["height"] < 45 and field["width"] >= 72 and field["right"] < row["right"]


FOOTER = """</main><footer class="gt-footer"><div class="gt-footer__in"><div class="gt-footer__main"><div class="gt-footer__support"><h2>고객센터</h2></div><div><h2>이용 안내</h2></div>
<div class="gt-footer__news"><section class="gt-latest"><header><h2>공지사항</h2></header><ul><li><a href="#"><span class="gt-latest__subject">자리를 내놓을 때 월세와 관리비를 나눠 적어 주세요, 자리가 다 차면 고쳐 주세요</span><time>12.30</time></a></li></ul></section></div></div></div></footer>"""


@pytest.mark.parametrize("width", [1440, 768, 375, 320])
def test_a_long_notice_does_not_push_the_footer_out(browser, width):
    # 격자의 칸은 줄지 않는 제목만큼 넓어진다. 꼬리는 모든 화면에 있어 그만큼 모든 화면이 옆으로 밀렸다
    page = site(browser, FOOTER, width)  # 본문 상자는 넘친 것을 잘라 숨기므로 그 밖에 둔다
    wide = page.evaluate("document.documentElement.scrollWidth")
    page.close()

    assert wide == width


LATEST = """<article class="gt-latest"><header><h2>자유게시판</h2></header><ul><li><a href="#"><span class="gt-latest__subject">자리를 내놓을 때 월세와 관리비를 나눠 적어 주세요, 자리가 다 차면 고쳐 주세요</span><time>12.30</time></a></li></ul></article>"""

COMMENTS = """<section class="gt-box gt-box--comments"><ul><li><a href="#"><span class="gt-box__text">댓글</span><span class="gt-box__meta"><span>자리를 구하는 사람들의 게시판</span>
  <span>스무글자까지되는아주긴닉네임을쓰는회원님</span><time>12.30</time></span></a></li></ul></section>"""


@pytest.mark.parametrize("block, width", [(f'<div class="gt-boards">{LATEST}{LATEST}</div>', 375), (f'<div class="gt-cols gt-cols--home"><div></div><aside class="gt-aside">{COMMENTS}</aside></div>', 320),
                                          (f'<div class="gt-cols gt-cols--home"><div></div><aside class="gt-aside">{COMMENTS}</aside></div>', 1280)], ids=["boards", "aside-phone", "aside-pc"])
def test_a_long_title_in_a_list_does_not_push_the_page_out(browser, block, width):
    # 열의 폭을 정하지 않은 격자는 안에서 가장 긴 제목만큼 넓어진다
    page = site(browser, f"</main>{block}", width, more=("gt.community.css",))
    wide = page.evaluate("document.documentElement.scrollWidth")
    page.close()

    assert wide == width


@pytest.mark.parametrize("nick", ["열글자되는긴닉네임요", "스무글자까지되는아주긴닉네임을쓰는회원님"])
@pytest.mark.parametrize("width", [768, 1280])
def test_a_long_nickname_does_not_cover_the_next_cell_of_the_board_list(browser, width, nick):
    # 폭이 100% 를 넘지 못하게 한 프로필 사진은 칸의 폭에 세지 않아, 사진만큼 이름이 옆 칸의 조회 수를 덮었다
    name = '<span class="sv_wrap" style="position: relative"><a class="sv_member" href="#"><span class="profile_img"><img src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7" width="22" height="22" alt="" style="max-width: 100%"></span>NICK</a><span class="sv" style="display: block; position: absolute">쪽지보내기</span></span>'
    page = site(browser, f"""<div id="bo_list"><div class="tbl_wrap"><table style="width: 100%"><tr><td class="td_subject"><div class="bo_tit">{"긴 제목 " * 30}</div></td>
      <td class="td_name sv_use">{name.replace("NICK", nick)}</td><td class="td_num"><span id="hit">34</span></td></tr></table></div></div>""", width)

    # 이름을 누르면 나오는 메뉴는 이름과 달리 잘리지 않아야 한다
    ends = page.evaluate("[document.querySelector('.sv_member').getBoundingClientRect().right, document.querySelector('.td_num').getBoundingClientRect().left]")
    cut = page.evaluate("['.td_name', '.sv_wrap'].filter(s => getComputedStyle(document.querySelector(s)).overflowX !== 'visible')")
    page.close()

    assert ends[0] <= ends[1] + 1
    assert cut == []


@pytest.mark.parametrize(("columns", "count", "lines"), [("one", 4, "1110"), ("one", 5, "11110"), ("two", 4, "1100"), ("two", 5, "11110")])
def test_every_question_but_the_last_row_has_a_line_under_it(browser, columns, count, lines):
    # 두 칸일 때 마지막 줄의 왼쪽 선을 빼는 규칙이, 한 칸으로 놓은 목록에서는 끝에서 둘째의 선을 지웠다
    questions = "".join(f"<details><summary>질문 {n}</summary><div>답</div></details>" for n in range(count))
    page = site(browser, f'<section class="gt-latest gt-latest--faq"><div{" class=gt-faqs" if columns == "two" else ""}>{questions}</div></section>', 1024, more=("gt.community.css",))

    drawn = page.evaluate("[...document.querySelectorAll('details')].map(d => parseFloat(getComputedStyle(d).borderBottomWidth) ? 1 : 0).join('')")
    page.close()

    assert drawn == lines
