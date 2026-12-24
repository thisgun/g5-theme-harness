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
</ul></nav></div></header>
<dialog id="gt-drawer" class="gt-drawer"><button type="button" data-gt-close>닫기</button></dialog>
<main id="container" class="gt-main gt-main--home">
<section class="gt-hero" data-gt-hero><div class="gt-hero__track" data-gt-track>
<div class="gt-hero__slide"><a href="#hit">1</a></div><div class="gt-hero__slide">2</div><div class="gt-hero__slide">3</div></div>
<div class="gt-hero__control"><button type="button" data-gt-prev>이전</button><b data-gt-now>1</b><button type="button" data-gt-next>다음</button><button type="button" data-gt-pause aria-pressed="false">멈춤</button></div></section>
<section class="gt-section" style="padding-top: 900px"><h2 class="gt-reveal" id="one">구역</h2></section>
<ul class="gt-reveal-group" id="cards"><li style="height:200px">1</li><li style="height:200px">2</li></ul>
<div style="height: 1800px"></div></main>
<button type="button" class="gt-up" data-gt-up hidden>위로</button>
<script>{js}</script></body></html>"""


def render():
    css = "\n".join((FRAME / "css" / name).read_text(encoding="utf-8") for name in ("gt.tokens.css", "gt.frame.css", "gt.motion.css"))
    js = "\n".join((FRAME / "js" / name).read_text(encoding="utf-8") for name in ("gt.frame.js", "gt.reveal.js"))
    return HTML.replace("{css}", "*, :after, :before {box-sizing: border-box} ul {margin:0; padding:0; list-style:none} button {font-size: 14px}" + css).replace("{js}", js)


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


CLEAR, WHITE = "rgba(0, 0, 0, 0)", "rgb(255, 255, 255)"


def test_header_is_clear_over_the_picture_and_solid_after_scrolling(page):
    page.mouse.move(700, 600)
    until_style(page, ".gt-header", "backgroundColor", CLEAR)
    assert style(page, ".gt-header", "color") == WHITE
    assert not page.is_visible(".gt-up")

    scroll(page, 500)
    until_style(page, ".gt-header", "backgroundColor", WHITE)
    assert page.evaluate("document.querySelector('.gt-header').getBoundingClientRect().top") == 0
    page.wait_for_selector(".gt-up", state="visible")

    scroll(page, 0)
    until_style(page, ".gt-header", "backgroundColor", CLEAR)


def test_open_menu_gives_the_header_a_background(page):
    page.hover("#mega > button")
    page.wait_for_selector(".gt-mega", state="visible")
    until_style(page, ".gt-header", "backgroundColor", WHITE)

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
