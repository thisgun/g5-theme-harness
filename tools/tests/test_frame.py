"""틀의 스타일과 스크립트를 진짜 브라우저에서 움직여 본다. PHP 없이, 같은 이름을 쓰는 작은 화면으로 본다."""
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
