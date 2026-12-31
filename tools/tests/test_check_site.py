import io
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace

import check_site
import pytest
from conftest import FRAME, ROOT
from check_site import ERROR, WARN, Finding, MEASURE, WIDTHS, discover, judge, load_images, main, matching, measure_states, merge_widths, page_path, pale_ground, search_pages, widths_for
from check_site import PHP_ERROR

CLEAN = {"overflow": 0, "wide": [], "squeezed": [], "faint": [], "weak": [], "vanished": [], "overlap": [], "covered": [], "beneath": [], "broken": [], "spill": [], "edge": [], "offTone": [], "fonts": [], "images": [], "stretched": [], "h1": 1, "header": 1, "coreSkins": [], "themes": ["mine"]}


def codes(**changes):
    return {(f.level, f.code) for f in judge("/", 375, {**CLEAN, **changes}, "mine")}


def test_a_clean_page_has_no_findings():
    assert codes() == set()


def test_judges_each_problem():
    assert codes(overflow=12, wide=["div.a 12px"]) == {(ERROR, "overflow")}
    assert codes(wide=["div.a 12px"]) == {(WARN, "cut-off")}
    assert codes(squeezed=["td 「안녕하세요」"]) == {(ERROR, "squeezed")}
    assert codes(faint=["strong 「62,000」"]) == {(ERROR, "faint")}
    assert codes(weak=["dt 「연락처」 2.4"]) == {(WARN, "weak")}
    assert codes(stretched=["img.a 90×225"]) == {(ERROR, "stretched")}
    assert codes(overlap=["h2 「쿠폰」 ↔ p 「안내」"]) == {(ERROR, "overlap")}
    assert codes(covered=["p 「상품 이름」 ← button#cart"]) == {(ERROR, "covered")}
    assert codes(beneath=["a 「분류」"]) == {(ERROR, "beneath")}
    assert codes(broken=["th 「전화번호」"]) == {(WARN, "broken")}
    assert codes(spill=["p 「둘째 줄」 → p#box"]) == {(ERROR, "spill")}
    assert codes(edge=["fieldset#a 16px"]) == {(WARN, "edge")}
    assert codes(offTone=["a 글 rgb(103, 148, 211)"]) == {(WARN, "off-tone")}
    assert codes(images=["a.png"]) == {(ERROR, "image")}
    assert codes(themes=["mine", "basic"]) == {(ERROR, "theme")}
    assert codes(coreSkins=["skin/shop/basic"]) == {(WARN, "core-skin")}
    assert codes(h1=2) == {(WARN, "h1")}
    assert codes(h1=0, header=0) == set()  # 새 창 화면은 머리가 없다


WHITE, PALE, BLUSH, DARK = [255, 255, 255], [241, 245, 243], [252, 240, 240], [20, 30, 28]


@pytest.mark.parametrize(("grounds", "color"), [
    ([[WHITE, 2000], [PALE, 2300]], "#f1f5f3"),
    ([[WHITE, 2000], [PALE, 1100], [BLUSH, 1200]], "#fcf0f0"),  # 옅은 색을 여러 가지로 나눠 깔아도 흰 바탕의 글이 적다
    ([[WHITE, 2300], [PALE, 2000]], ""),
    ([[PALE, 200]], ""),  # 글이 몇 줄뿐인 화면
    ([[DARK, 3000], [PALE, 900]], ""),  # 어두운 화면의 밝은 딱지
    ([[[254, 254, 254], 900]], ""),
    ([], ""),
])
def test_tells_when_more_text_lies_on_a_pale_color_than_on_white(grounds, color):
    assert pale_ground(grounds) == color
    assert codes(grounds=grounds) == ({(WARN, "tinted-text")} if color else set())


def test_counts_the_letters_on_each_ground_of_the_page_body(browser):
    seen = measure(browser, """<header style="background: #eef">머리의 글은 세지 않는다</header><main id="container"><section style="background: #f1f5f3"><p>다섯글자다</p><p hidden>숨은 글</p></section>
        <section><p>흰바탕</p><div style="background: linear-gradient(#fff, #eee)">모르는 바탕</div></section></main>""")

    assert sorted(seen["grounds"], key=str) == [[[241, 245, 243], 5], [[255, 255, 255], 3]]


@pytest.mark.parametrize(("form", "twice"), [
    ('<form id="ask" novalidate><input required></form>', ["form#ask"]),
    ('<form id="ask" novalidate><input class="required"></form>', ["form#ask"]),
    ('<form id="ask" novalidate><input aria-required="true"></form>', []),
    ('<form id="ask" novalidate><select required><option></select></form>', ["form#ask"]),
    ('<form id="ask" novalidate><input type="tel" required><input type="checkbox" required></form>', []),  # 코어가 보지 않는 칸
    ('<form id="core"><input required></form>', []),  # 코어의 폼은 알림 창 하나로만 알린다
])
def test_a_form_with_its_own_notes_is_not_also_stopped_by_the_core(browser, form, twice):
    seen = measure(browser, form + "<script>function wrestSubmit() {} for (const one of document.forms) one.onsubmit = wrestSubmit;</script>")

    assert seen["twice"] == twice
    assert codes(twice=twice) == ({(WARN, "twice")} if twice else set())


def test_same_problem_on_several_widths_is_told_once():
    found = [Finding(WARN, "h1", f"/a @{w}", "h1 이 2개입니다") for w in (1440, 375)] + [Finding(WARN, "h1", "/b @375", "h1 이 2개입니다")]

    assert [f.page for f in merge_widths(found)] == ["/a @1440·375", "/b @375"]


def test_finds_one_page_of_each_kind():
    base = "http://site.test/"
    links = ["http://other.test/shop/item.php?it_id=9", base + "shop/cart.php", base + "shop/item.php?it_id=1", base + "shop/item.php?it_id=2",
             base + "shop/list.php?ca_id=10", base + "bbs/board.php?bo_table=free&wr_id=3", base + "bbs/board.php?bo_table=free"]

    assert discover(links, base) == ["/shop/item.php?it_id=1", "/shop/list.php?ca_id=10", "/bbs/board.php?bo_table=free", "/bbs/board.php?bo_table=free&wr_id=3"]


def test_page_argument_may_drop_the_leading_slash():
    assert page_path("shop/item.php?it_id=1") == "/shop/item.php?it_id=1"
    assert page_path("/shop/") == "/shop/"
    assert page_path("http://site.test/bbs/faq.php?a=1") == "/bbs/faq.php?a=1"


def test_tells_php_errors_from_writing_about_them():
    assert PHP_ERROR.search("<b>Warning</b>:  Undefined variable $a in <b>/www/a.php</b> on line <b>3</b>")
    assert not PHP_ERROR.search("<p>Warning: 이 글은 경고문입니다</p>")


def test_measures_overflow_squeezed_text_and_fonts(browser):
    page = browser.new_page(viewport={"width": 375, "height": 700})
    page.set_content("""<style>* {font-family: Pretendard, sans-serif} body {margin: 0}</style>
      <div id="wide" style="width: 500px">넓음</div>
      <div style="overflow-x: auto"><table id="scrolls" style="width: 900px"><tr><td>표</td></tr></table></div>
      <div style="width: 30px"><p id="tall" style="width: 30px; word-break: break-all">세로로눌린긴글자</p></div>
      <p id="old" style="font-family: Batang">옛 글꼴</p>""")

    seen = page.evaluate(MEASURE)
    page.close()

    assert seen["overflow"] == 125
    assert seen["wide"] == ["div#wide 125px"]  # 제 안에서 미는 표는 넘친 것이 아니다
    assert [text.split()[0] for text in seen["squeezed"]] == ["p#tall"]
    assert seen["fonts"] == ["Batang (p#old)"]


def test_a_title_inside_an_inline_block_of_words_is_not_squeezed(browser):
    # 휴대폰 게시판 목록은 제목 상자를 줄 안에 이어지게 한다. 그런 상자의 폭은 0 으로 읽힌다
    seen = measure(browser, '<div><div style="display: inline"><a>' + "두 줄이 넘게 이어지는 넉넉한 폭의 긴 제목입니다 " * 5 + "</a></div></div>")

    assert seen["squeezed"] == []


def test_measures_text_that_melts_into_its_background(browser):
    page = browser.new_page(viewport={"width": 375, "height": 700})
    page.set_content("""<div style="background: #212a37; color: #fff"><strong id="melted" style="color: #1b1c1e">62,000</strong> <span>원</span></div>
      <p id="grey" style="color: #767676">보통 회색</p>
      <div style="position: relative"><img alt="" width="200" height="60" src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7">
        <p style="position: absolute; top: 0; color: #fff">사진 위 흰 글</p></div>""")

    seen = page.evaluate(MEASURE)
    page.close()

    assert [text.split()[0] for text in seen["faint"]] == ["strong#melted"]


def test_measures_text_that_is_only_hard_to_read(browser):
    seen = measure(browser, '<div style="background: #161f1b"><p id="menu" style="color: #465168">쿠폰</p><p style="color: #a9b0ab">안내</p><i style="color: #465168">★</i></div>')

    assert seen["faint"] == []
    assert [text.split()[0] for text in seen["weak"]] == ["p#menu"]


def test_text_kept_only_for_screen_readers_is_not_measured(browser):
    seen = measure(browser, """<div style="position: absolute; width: 1px; height: 1px; overflow: hidden">관리자님 로그인 중 <a id="out">로그아웃하기</a></div>
        <table style="position: absolute; clip-path: inset(50%); width: 20px"><tr><th style="width: 20px; word-break: break-all">배송지정보</th></tr></table>""")

    assert seen["squeezed"] == []


def test_measures_a_picture_pulled_out_of_shape(browser):
    picture = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
    drawing = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 200 200'/%3E"  # 스스로 비율을 지켜 그려진다
    seen = measure(browser, f"""<img id="pulled" alt="" src="{picture}" style="width: 90px; height: 225px"><img alt="" src="{picture}" style="width: 90px; height: 92px">
        <img alt="" src="{picture}" style="width: 90px; height: 225px; object-fit: cover">
        <img alt="" src="{picture}" style="box-sizing: content-box; width: 100px; height: 100px; padding: 0 30px"><img alt="" src="{drawing}" style="width: 90px; height: 225px">""")

    assert seen["stretched"] == ["img#pulled 90×225"]


def test_searches_for_words_that_exist_so_the_result_list_is_seen():
    titles = [("/bbs/board.php?bo_table=free&wr_id=3", "[공지] 가을 모임 안내"), ("/shop/item.php?it_id=1", "3 스톤 디퓨저"), ("/bbs/board.php?bo_table=free&wr_id=4", "다른 글")]

    assert search_pages(titles) == ["/bbs/search.php?sfl=wr_subject&stx=%EA%B3%B5%EC%A7%80", "/shop/search.php?q=%EC%8A%A4%ED%86%A4"]
    assert search_pages([("/shop/item.php?it_id=1", "1+1")]) == []


def measure(browser, html, width=375):
    page = browser.new_page(viewport={"width": width, "height": 700})
    page.set_content("<style>* {font-family: Pretendard, sans-serif; box-sizing: border-box} body, p, h2 {margin: 0} fieldset {border: 0; margin: 0}</style>" + html)
    seen = page.evaluate(MEASURE)
    page.close()
    return seen


def test_measures_a_note_that_covers_its_title(browser):
    seen = measure(browser, """<section style="position: relative; height: 80px"><h2 id="title" style="font-size: 20px; background: #fff">다운로드 쿠폰</h2>
        <p id="note" style="position: absolute; top: 4px; right: 0; font-size: 14px">회원이시라면 쿠폰을 다운로드한 뒤 바로 사용하실 수 있습니다</p></section>""")

    assert len(seen["overlap"]) == 1 and "h2#title" in seen["overlap"][0] and "p#note" in seen["overlap"][0]


def test_text_under_an_opaque_layer_or_in_another_slide_is_not_an_overlap(browser):
    seen = measure(browser, """<div style="position: relative; height: 60px"><p>아래에 깔린 글자입니다</p><div style="position: absolute; inset: 0; background: #fff"><p>위에 뜬 창의 글자입니다</p></div></div>
        <div style="overflow: hidden; width: 200px; height: 30px; position: relative"><p>첫째 장</p><p style="position: absolute; left: 0; top: 40px">둘째 장</p></div><p style="margin-top: -4px">다음 문단</p>
        <h2 style="font-size: 30px; line-height: 1">줄 간격이 좁은 제목은 두 줄이 되어도 겹치지 않는다</h2>""")

    assert seen["overlap"] == []


def test_measures_what_runs_out_of_its_box(browser):
    seen = measure(browser, """<p id="alert" style="height: 50px; line-height: 50px; background: #f2838f; color: #000">약관과 개인정보 수집에 동의하셔야 회원가입을 하실 수 있습니다. 끝까지 읽어 주세요</p>
        <div style="height: 80px"></div><div style="height: 20px; overflow: hidden; background: #eee"><p>잘라 내는<br>상자</p></div>
        <div style="height: 20px"><p>바탕이 없는<br>상자</p></div>""")

    assert len(seen["spill"]) == 1 and seen["spill"][0].endswith("→ p#alert")


def test_measures_a_box_that_crosses_the_page_margin(browser):
    seen = measure(browser, """<main id="container" class="gt-main--page" style="padding: 0 16px"><fieldset id="wide" style="width: 355px; background: #eee">검색</fieldset>
        <div id="row" style="margin: 0 -8px"><p style="padding: 0 8px">바탕이 없는 짜임 상자</p></div><div style="overflow-x: auto"><table style="width: 700px"><tr><td>표</td></tr></table></div></main>""")

    assert seen["edge"] == ["fieldset#wide 12px"]


TOKENS = "<style>:root {--gt-ink: #151311; --gt-brand: #96562f; --gt-sale: #b83d27} body {color: var(--gt-ink)}</style>"


def test_measures_colors_the_theme_does_not_have(browser):
    html = """<p id="slate" style="background: #434a54; color: #fff">청회색</p><p id="blue" style="color: #6794d3">파랑</p><p style="color: var(--gt-sale)">할인</p>
        <p style="color: #7d4a2a">같은 계열</p><p style="color: #777">회색</p><a class="sns-icon" style="background: #1ec800">간편 로그인</a><div id="bo_v_con"><p style="color: blue">글쓴이가 칠한 글</p></div>"""

    assert [text.split()[0] for text in measure(browser, TOKENS + html)["offTone"]] == ["p#slate", "p#blue"]
    assert measure(browser, html)["offTone"] == []  # 테마의 색을 모르면 판단하지 않는다


def test_a_narrow_cell_counts_without_its_padding(browser):
    seen = measure(browser, """<ul style="padding: 0; list-style: none; width: 310px"><li style="float: left; width: 20%"><a id="cell" style="display: block; padding: 0 10px; font-size: 14px">드로잉 &amp; 페인팅 (1)</a></li></ul>""")

    assert [text.split()[0] for text in seen["squeezed"]] == ["a#cell"]


def test_the_first_screens_are_seen_at_more_widths():
    assert set(widths_for("/shop/")) == set(widths_for("/")) == {*WIDTHS, 1280, 1024}
    assert widths_for("/shop/cart.php") == WIDTHS
    assert set(widths_for("/shop/orderform.php#담은_뒤")) == {*WIDTHS, 1280, 1024}  # 두 칸으로 나뉘어 왼쪽 칸이 가장 좁은 폭


def test_sees_a_broken_picture_that_loads_only_when_near(browser):
    page = browser.new_page(viewport={"width": 375, "height": 700})
    page.route("**/*", lambda route: route.fulfill(status=404, body="") if route.request.url.endswith(".png")
               else route.fulfill(content_type="text/html", body='<div style="height: 9000px"></div><img loading="lazy" src="gone.png" width="50" height="50" alt="">'))
    page.goto("http://site.test/")
    assert page.evaluate(MEASURE)["images"] == []

    load_images(page)

    assert [url.rsplit("/", 1)[-1] for url in page.evaluate(MEASURE)["images"]] == ["gone.png"]
    page.close()


MIXED = "color-mix(in srgb, #fff 96%, transparent)"


@pytest.mark.parametrize("cover", [
    f'<div style="position: absolute; inset: 0; background: {MIXED}"><p>위에 뜬 창의 글자입니다</p></div>',
    '<div style="position: absolute; inset: 0; background: linear-gradient(#fff, #fff)"><p>위에 뜬 창의 글자입니다</p></div>',
    '<div style="position: relative; top: -24px"><div style="position: absolute; z-index: 10; inset: 0 0 auto; height: 40px; background: #fff"><p>위에 뜬 창의 글자입니다</p></div></div>',
])
def test_a_layer_that_hides_the_text_below_is_not_an_overlap(browser, cover):
    below = '<p style="position: relative; z-index: 5; width: max-content">아래에 깔린 글자</p>' if "z-index: 10" in cover else "<p>아래에 깔린 글자</p>"

    assert measure(browser, f'<div style="position: relative; height: 60px">{below}{cover}</div>')["overlap"] == []


@pytest.mark.parametrize("html", [
    '<div style="position: relative; height: 60px"><h2 style="font-size: 24px">다운로드 쿠폰 안내</h2><a style="position: absolute; top: 4px; left: 40px; background: #222; color: #fff">바로 받기</a></div>',
    '<a style="display: inline-block; background: #222; color: #fff; padding: 8px">첫째 단추 글자</a><a style="display: inline-block; background: #eee; margin-left: -60px; padding: 8px">둘째 단추 글자</a>',
])
def test_a_button_that_cuts_the_text_below_is_an_overlap(browser, html):
    assert len(measure(browser, html)["overlap"]) == 1


def test_reads_colors_made_by_mixing(browser):
    mix = "color-mix(in srgb, #eee 90%, #000)"
    spill = measure(browser, f'<div id="low" style="height: 20px; background: {mix}"><p>두 줄이 되는<br>글</p></div>')["spill"]
    faint = measure(browser, '<p id="dim" style="color: color-mix(in srgb, #fff 95%, #000)">묻힌 글</p>')["faint"]
    strange = measure(browser, TOKENS + '<p id="blue" style="background: color-mix(in srgb, #2266ff 80%, #000)">파랑</p><p style="background: color-mix(in srgb, var(--gt-sale) 80%, #000)">할인</p>')["offTone"]

    assert spill and spill[0].endswith("→ div#low")
    assert faint and "p#dim" in faint[0]
    assert [text.split()[0] for text in strange] == ["p#blue"]


def test_a_label_set_on_the_upper_border_is_not_a_spill(browser):
    assert measure(browser, '<div style="margin-top: 30px; border: 1px solid #000; height: 80px"><span style="display: inline-block; margin-top: -16px; background: #fff">상자 이름표</span></div>')["spill"] == []


@pytest.mark.parametrize("place", ['class="sit_use_p"', 'class="con_inner"', 'id="ans_con"', 'class="hd_pops_con"'])
def test_colors_in_written_content_are_the_writers_choice(browser, place):
    assert measure(browser, TOKENS + f'<div {place}><p style="color: blue">글쓴이가 칠한 글</p></div>')["offTone"] == []


PIXEL = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"


@pytest.mark.parametrize("html, block", [
    ('<div style="position: relative; height: 80px"><p id="name">알루미늄 모니터 받침대</p><button id="cart" style="position: absolute; top: 10px; left: 60px; width: 140px; height: 30px; border: 0; background: #222; color: #fff"></button></div>', "button#cart"),
    ('<div style="position: relative; height: 80px"><p id="name" style="width: max-content">정가 78,000원</p><button id="line" style="position: absolute; top: 9px; left: 20px; width: 140px; height: 40px; border: 1px solid #222; background: none"></button></div>', "button#line"),
    (f'<div style="position: relative; height: 80px"><p id="name" style="width: max-content">각도 조절 노트북 스탠드</p><img id="photo" alt="" src="{PIXEL}" style="position: absolute; top: 0; left: 100px; width: 53px; height: 53px"></div>', "img#photo"),
])
def test_measures_text_that_a_button_or_a_picture_hides(browser, html, block):
    seen = measure(browser, html)["covered"]

    assert len(seen) == 1 and seen[0].startswith("p#name") and seen[0].endswith(f"← {block}")


def test_layers_that_do_not_hide_part_of_a_text_are_fine(browser):
    seen = measure(browser, f"""<div style="position: relative; height: 60px"><p>창이 통째로 덮은 글</p><div style="position: absolute; inset: 0; background: #fff"></div></div>
        <div style="position: relative; height: 60px"><img alt="" src="{PIXEL}" style="width: 200px; height: 60px"><p style="position: absolute; top: 10px; left: 10px">사진 위의 글</p></div>
        <div style="position: sticky; top: 0; margin-bottom: -20px; height: 30px; background: #fff"></div><p>따라오는 머리 아래의 글</p>
        <p style="margin-bottom: -10px">바탕이 있는 다음 문단</p><p style="background: #eee">은 글자를 가리지 않는다</p>""")

    assert seen["covered"] == []


HEADER = '<header class="gt-header" style="position: {}; top: 0; right: 0; left: 0; z-index: 9; height: 100px; background: {}"><a>메뉴</a></header>'
PICTURE = '<img alt="" style="display: block; width: 300px; height: 300px" src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7">'


@pytest.mark.parametrize("position, ground, body, block", [
    ("sticky", "#fff", '<p id="path" style="margin: -20px 0 0">집 분류 경로</p>', "p#path"),
    ("sticky", "#fff", f'<div style="margin-top: -20px">{PICTURE}</div>', "img"),
    ("fixed", "#fff", '<p id="path" style="margin: 0">집 분류 경로</p>', "p#path"),
    ("absolute", "transparent", f'{PICTURE}<h1 id="hero" style="position: absolute; top: 60px; margin: 0">첫 화면 제목</h1>', "h1#hero"),
    ("sticky", "color-mix(in srgb, #fff 96%, transparent)", f'<div style="margin-top: -20px">{PICTURE}</div>', "img"),
    ("sticky", "#fff", '<input id="word" placeholder="찾을 말" style="display: block; height: 44px; margin-top: -30px">', "input#word"),
    ("sticky", "#fff", '<iframe id="clip" style="display: block; border: 0; margin-top: -30px"></iframe>', "iframe#clip"),
])
def test_measures_what_starts_beneath_the_header(browser, position, ground, body, block):
    seen = measure(browser, f'<body style="margin: 0">{HEADER.format(position, ground)}<main id="container">{body}</main>')["beneath"]

    assert len(seen) == 1 and seen[0].startswith(block)


@pytest.mark.parametrize("position, ground, body", [
    ("sticky", "#fff", '<p style="margin: 0">집 분류 경로</p>'),
    ("absolute", "transparent", f'{PICTURE}<h1 style="position: absolute; top: 120px; margin: 0">첫 화면 제목</h1>'),  # 투명한 머리 밑에 사진을 까는 것은 일부러 한 짜임이다
    ("fixed", "#fff", '<p style="margin: 0; padding-top: 100px">집 분류 경로</p><p style="position: fixed; top: 10px">떠 있는 안내</p>'),
    ("sticky", "#fff", '<div style="position: absolute; top: 10px; z-index: 20; background: #fff">머리 위에 띄운 창</div>'),
])
def test_a_page_that_starts_below_the_header_is_fine(browser, position, ground, body):
    assert measure(browser, f'<body style="margin: 0">{HEADER.format(position, ground)}<main id="container">{body}</main>')["beneath"] == []


def test_a_header_that_follows_the_scroll_may_pass_over_text(browser):
    page = browser.new_page(viewport={"width": 375, "height": 600})
    page.set_content(f'<body style="margin: 0">{HEADER.format("sticky", "#fff")}<main id="container">' + "<p>글</p>" * 80 + "</main>")
    page.evaluate("() => scrollTo(0, 300)")

    assert page.evaluate(MEASURE)["beneath"] == []
    page.close()


def test_measures_a_short_word_cut_in_two(browser):
    seen = measure(browser, """<table><tr><th id="phone" style="width: 40px; max-width: 40px; padding: 0; font-size: 14px; word-break: break-all">전화번호</th></tr></table>
        <p id="date" style="width: 50px; font-size: 14px">26-09-09</p><p style="width: 80px; font-size: 14px">띄어 쓴 말은 낱말에서 바뀐다</p>""")

    assert [text.split()[0] for text in seen["broken"]] == ["th#phone", "p#date"]


def test_a_card_a_little_wider_than_a_squeezed_cell_counts_when_its_text_is_long(browser):
    text = "갤러리에서는 이미지와 작업 결과를 보여 주는 동시에 그 장면이 만들어진 맥락을 함께 기록합니다"
    seen = measure(browser, f'<ul style="padding: 0; list-style: none"><li style="width: 68px"><p id="card" style="font-size: 14px">{text}</p></li><li style="width: 160px"><p style="font-size: 14px">{text}</p></li></ul>')

    assert [found.split()[0] for found in seen["squeezed"]] == ["p#card"]


PAPER = "<style>:root {--gt-surface: #f6f3ec; --gt-raised: #fbf9f4; --gt-ink: #262420; --gt-on-band: #ffffff} body {background: var(--gt-surface)}</style>"


def test_measures_white_left_on_a_tinted_page(browser):
    html = '<div id="left" style="height: 40px; background: #fff">남은 흰 바탕</div><div style="height: 40px; background: var(--gt-raised)">밝은 종이색</div><i style="display: block; width: 10px; height: 10px; background: #fff"></i>'

    assert [text.split()[0] for text in measure(browser, PAPER + html)["offTone"]] == ["div#left"]
    assert measure(browser, PAPER.replace("#f6f3ec", "#ffffff") + html)["offTone"] == []
    assert measure(browser, PAPER.replace("#fbf9f4", "#ffffff") + html)["offTone"] == []  # 흰 상자를 일부러 쓰는 테마


def test_white_left_is_found_with_only_the_page_and_box_colors_changed(browser):
    tokens = (FRAME / "css/gt.tokens.css").read_text(encoding="utf-8").replace("--gt-surface: #ffffff", "--gt-surface: #f6f3ec").replace("--gt-raised: var(--gt-surface)", "--gt-raised: #fbf9f4")
    html = f'<style>{tokens}</style><div id="left" style="height: 40px; background: #fff">남은 흰 바탕</div><div style="height: 40px; background: var(--gt-surface-2)">토큰의 옅은 회색</div>'

    assert [text.split()[0] for text in measure(browser, html)["offTone"]] == ["div#left"]


@pytest.mark.parametrize("html", ['<button class="review_detail">내용보기</button>', '<button class="sit_use_li_title">후기 제목</button>',
                                  '<div class="sqa_con_btn"><button>내용보기</button></div>', '<div class="sct_40"><div class="list-10-btn"><button class="sct_cart">담기</button></div></div>'])
def test_a_button_under_the_pointer_keeps_its_letters_apart_from_its_ground(browser, html):
    page = browser.new_page()
    styles = "".join((FRAME / f"css/{name}.css").read_text(encoding="utf-8") for name in ("gt.tokens", "gt.tone"))
    page.set_content(f'<style>#container .review_detail, #container button {{background: #fff}}{styles}</style><main id="container">{html}</main>')
    page.hover("button")
    ground, letters, fill = page.eval_on_selector("button", "e => [getComputedStyle(e).backgroundColor, getComputedStyle(e).color, getComputedStyle(document.documentElement).getPropertyValue('--gt-ink')]")
    page.close()

    assert (ground, letters, fill) == ("rgb(27, 28, 30)", "rgb(255, 255, 255)", "#1b1c1e")


def framed(html, original):
    """원본 스킨의 스타일 뒤에 틀의 스타일을 얹은 화면"""
    styles = "".join((FRAME / f"css/{name}.css").read_text(encoding="utf-8") for name in ("gt.tokens", "gt.inner", "gt.tone"))
    styles = styles.replace("--gt-surface: #ffffff", "--gt-surface: #f6f3ec").replace("--gt-raised: var(--gt-surface)", "--gt-raised: #fbf9f4")
    return f'<style>* {{box-sizing: border-box}} body {{margin: 0}} {original}{styles}</style><main id="container">{html}</main>'


def test_the_consent_table_is_readable_on_a_phone(browser):
    original = ".fregister_terms {border: 1px solid} .fregister_terms div {padding: 20px} .fregister_terms table {width: 100%; border-collapse: collapse; font-size: 14px} .fregister_terms :is(th, td) {width: 33.33%; padding: 10px; border: 1px solid}"
    html = """<div style="padding: 0 20px"><section id="fregister_private" class="fregister_terms"><div><table><tr><td>이용자 식별 및 본인여부 확인</td><td>아이디, 이름, 비밀번호</td><td>회원 탈퇴 시까지</td></tr>
        <tr><td>고객서비스 이용에 관한 통지,<br>CS대응을 위한 이용자 식별</td><td>연락처 (이메일, 휴대전화번호)</td><td>회원 탈퇴 시까지</td></tr></table></div></section></div>"""

    assert measure(browser, framed(html, original))["squeezed"] == []


COMMENT_ORIGINAL = """.bo_vc_w_info {margin: 10px 0; float: left} .bo_vc_w_info .frm_input {float: left; margin-right: 5px; height: 40px}
    .frm_input {width: 380px}"""  # 파이어폭스는 size=25 인 입력 칸을 글꼴에 따라 이만큼 넓게 그린다


@pytest.mark.parametrize("width, same_row", [(375, False), (768, True)])
def test_name_and_password_of_a_guest_comment_keep_their_size_in_every_browser(browser, width, same_row):
    html = '<div class="bo_vc_w_info"><input class="frm_input" size="25" placeholder="이름"><input type="password" class="frm_input" size="25" placeholder="비밀번호"></div>'
    page = browser.new_page(viewport={"width": width, "height": 600})
    page.set_content(framed(html, COMMENT_ORIGINAL))
    name, password = (box.bounding_box() for box in page.locator(".frm_input").all())
    page.close()

    assert (name["y"] == password["y"]) == same_row
    assert password["x"] + password["width"] <= width
    assert same_row or password["y"] - (name["y"] + name["height"]) >= 5


def test_the_search_results_do_not_keep_the_white_ground(browser):
    original = ".sch_res_list li {background: #fff; border-bottom: 1px solid #ececec}"
    html = '<section class="sch_res_list"><div class="search_board_result"><ul><li><p>찾은 글의 본문</p></li></ul></div></section>'

    assert measure(browser, framed(html, original))["offTone"] == []


@pytest.mark.parametrize("width, expected", [(375, 375), (1280, 420)])
def test_the_option_window_of_the_list_view_lies_over_the_row(browser, width, expected):
    original = ".sct_40 {margin: 0; padding: 0} .sct_40 .sct_li {position: relative; list-style: none} .sct_40 .sct_img {float: left} .sct_cartop_wr {position: absolute; top: 0; left: 0; width: 100%; height: 100%}"
    html = """<ul class="sct_40"><li class="sct_li"><div class="sct_img"><a><img width="112" height="112"></a><div class="cart-layer sct_cartop"><div class="sct_cartop_wr">
        <form><select><option>색상</option></select><button>담기</button></form></div></div></div><div class="sct_ct_wrap">상품 이름</div></li></ul>"""
    page = browser.new_page(viewport={"width": width, "height": 800})
    page.set_content(framed(html, original))
    row, window = (page.locator(selector).bounding_box() for selector in (".sct_li", ".sct_cartop_wr"))
    page.close()

    assert round(window["width"]) == expected
    assert (round(window["y"]), round(window["x"] + window["width"])) == (round(row["y"]), round(row["x"] + row["width"]))


def test_opens_the_list_view_and_every_tab(browser):
    page = browser.new_page()
    page.set_content("""<main id="container"><ul id="sct_lst"><li><button class="sct_lst_list" onclick="document.title += 'L'">리스트</button></li><li><button class="sct_lst_gallery" onclick="document.title += 'G'">격자</button></li></ul></main>""")
    measure_states(page, "/shop/list.php?ca_id=10", "mine", None)
    assert page.title() == "LG"  # 보기를 쿠키로 기억하므로 되돌려 놓는다

    page.set_content("""<main id="container"><div id="sit_tab"><ul class="tab_tit">%s</ul></div><p id="cost" style="position: relative; display: none">글이 있는 줄<button id="over" style="position: absolute; left: 20px; top: 0; width: 60px; height: 30px; background: #222; border: 0"></button></p></main>"""
                     % "".join(f"""<li><button onclick="document.title += {n}; document.querySelector('#cost').style.display = {n} === 2 ? 'block' : 'none'">탭 {n}</button></li>""" for n in range(1, 4)))
    found = measure_states(page, "/shop/item.php?it_id=1", "mine", None)
    assert page.title() == "23"  # 첫 탭은 이미 보이는 화면이다
    assert [f.page for f in found if f.code == "covered"] == ["/shop/item.php?it_id=1 (탭 2) @1440·768·375"]
    page.close()


def test_a_button_that_cannot_be_pressed_does_not_stop_the_check(browser, monkeypatch):
    monkeypatch.setattr(check_site, "ADD_TIMEOUT_MS", 300)
    page = browser.new_page()
    layer = '<div style="position: fixed; inset: 0"></div>'
    html = '<main id="container"><button class="sct_lst_list">리스트</button><button class="sct_lst_gallery">격자</button><div id="sit_tab"><div class="tab_tit"><button>하나</button><button>둘</button></div></div></main>'
    page.set_content(html + layer)
    found = measure_states(page, "/shop/list.php", "mine", None)
    assert [(f.level, f.code, f.page) for f in found] == [(WARN, "state", "/shop/list.php (리스트형 보기)"), (WARN, "state", "/shop/list.php (탭 2)")]

    page.set_content("<style>button {display: none}</style>" + html)
    assert measure_states(page, "/shop/list.php", "mine", None) == []  # 테마가 뺀 단추는 볼 것이 없다
    page.close()


def test_collects_every_address_of_one_kind():
    base = "http://site.test/"
    links = [base + "bbs/board.php?bo_table=free", base + "bbs/board.php?bo_table=gallery", base + "bbs/board.php?bo_table=free", "http://other.test/bbs/board.php?bo_table=x"]

    assert matching(links, base, check_site.DISCOVER[2]) == ["/bbs/board.php?bo_table=free", "/bbs/board.php?bo_table=gallery"]


def test_the_report_survives_a_korean_windows_pipe(monkeypatch):
    pipe = io.TextIOWrapper(io.BytesIO(), encoding="cp949")
    monkeypatch.setattr("sys.stdout", pipe)
    monkeypatch.setattr(check_site, "check", lambda *args: ([Finding(ERROR, "overflow", "/ @375", "넘칩니다")], 1, []))

    assert main(["http://site.test", "--theme", "mine"]) == 1
    pipe.flush()
    assert "— 넘칩니다" in pipe.buffer.getvalue().decode("utf-8")


def serve(page, pages):
    """주소마다 정해 둔 HTML 을 돌려주는 사이트. 없는 주소는 404 다. 연 주소의 목록을 낸다."""
    opened = []

    def answer(route):
        path = route.request.url.removeprefix("http://site.test")
        opened.append(path)
        body = pages.get(path)
        route.fulfill(status=200 if body is not None else 404, content_type="text/html; charset=utf-8", body=body or "")

    page.route("http://site.test/**", answer)
    return opened


def test_a_message_the_core_editor_always_causes_is_not_the_themes_error(browser):
    # 코어의 편집기는 unload 를 쓴다. 새 크롬은 그때마다 콘솔에 오류로 적지만 화면은 멀쩡하고 테마가 고칠 수 없다
    page = browser.new_page()
    script = "<script>console.error('Permissions policy violation: unload is not allowed in this document.'); console.error('테마의 오류')</script>"
    serve(page, {"/bbs/write.php?bo_table=free": f"<h1>글쓰기</h1>{script}"})

    found, _ = check_site.visit(page, "http://site.test/", "/bbs/write.php?bo_table=free", "mine", None)
    page.close()

    assert [f.detail for f in found if f.code == "console"] == ["테마의 오류"]


class Engine:
    """Playwright 의 브라우저 하나. 설치돼 있지 않으면 launch 가 예외를 낸다."""

    def __init__(self, installed):
        self.installed, self.opened = installed, 0

    def launch(self):
        self.opened += 1
        if not self.installed:
            raise RuntimeError("Executable doesn't exist")
        return self


def test_the_asked_engine_is_opened_and_never_replaced_by_another():
    # 사파리 계열로 봐 달라고 했는데 크롬으로 열면, 보지 않은 것을 통과로 알리게 된다
    webkit, chromium = Engine(installed=True), Engine(installed=True)
    assert check_site.open_browser(SimpleNamespace(webkit=webkit, chromium=chromium), "webkit") is webkit

    with pytest.raises(check_site.EngineMissing, match="playwright install webkit"):
        check_site.open_browser(SimpleNamespace(webkit=Engine(installed=False), chromium=chromium), "webkit")
    assert chromium.opened == 0


def test_the_report_names_the_browser_when_it_is_not_the_usual_one(capsys):
    check_site.report([], 3, [], "없음")
    check_site.report([], 3, [], "없음", "webkit")

    assert capsys.readouterr().out.splitlines() == ["화면 3개, 오류 0, 주의 0", "webkit 으로 본 화면 3개, 오류 0, 주의 0"]


def test_pages_with_a_server_error_are_all_named(capsys):
    # 같은 말이어도 까닭은 화면마다 다를 수 있다
    check_site.report([Finding(ERROR, "status", f"/{n}", "HTTP 500") for n in range(5)], 5, [], "없음")

    assert len(capsys.readouterr().out.splitlines()) == 6


def test_a_problem_of_every_page_is_told_in_one_line(capsys):
    everywhere = [Finding(ERROR, "overflow", f"/{n} @375", "꼬리가 넘칩니다") for n in range(5)]
    check_site.report([*everywhere, Finding(WARN, "h1", "/a @375", "h1 이 2개입니다"), Finding(WARN, "h1", "/b @375", "h1 이 2개입니다")], 7, [], "없음")

    assert capsys.readouterr().out.splitlines() == ["[오류] overflow: /0 @375, /1 @375, /2 @375 외 2곳 — 꼬리가 넘칩니다", "[주의] h1: /a @375 — h1 이 2개입니다",
                                                    "[주의] h1: /b @375 — h1 이 2개입니다", "화면 7개, 오류 5, 주의 2"]


@pytest.mark.parametrize("name, mobile", [("chromium", True), ("webkit", True), ("firefox", False)])
def test_the_phone_window_leaves_out_what_firefox_refuses(name, mobile):
    assert ("is_mobile" in check_site.phone_options(name)) == mobile


REGISTER_PAGE = """<form id="fregister" method="POST" action="/bbs/register_form.php" onsubmit="return this.agree.checked && this.agree2.checked">
  <input type="checkbox" name="agree" value="1" style="display: none"><input type="checkbox" name="agree2" value="1" style="display: none"><button type="submit">가입</button></form>"""


def test_sees_the_sign_up_form_that_comes_after_the_terms(browser):
    page = browser.new_page()
    serve(page, {"/bbs/register.php": REGISTER_PAGE, "/bbs/register_form.php": '<form id="fregisterform"><input style="width: 900px"></form>'})

    found, _ = check_site.visit(page, "http://site.test/", "/bbs/register.php", "mine", None)
    assert {f.page.partition(" @")[0] for f in found if f.code == "overflow"} == {"/bbs/register.php (동의한 뒤)"}
    page.close()


def test_a_shop_that_is_not_used_is_not_visited(browser):
    page = browser.new_page()
    links = '<a href="/shop/item.php?it_id=1">상품</a><a href="/bbs/board.php?bo_table=free">자유</a>'
    pages = {"/": links, "/bbs/board.php?bo_table=free": '<main id="container"><a href="/bbs/write.php?bo_table=free">글쓰기</a></main>', "/bbs/write.php?bo_table=free": "글쓰기", "/shop/item.php?it_id=1": "상품", "/shop/": "쇼핑몰"}
    opened = serve(page, pages)

    _, seen, _, _ = check_site.look_around(page, "http://site.test/", "mine", [], None, only=False, shop=False)
    assert seen == ["/", "/bbs/board.php?bo_table=free", "/bbs/write.php?bo_table=free"]
    assert not any(path.startswith("/shop/") for path in opened)
    page.close()


def test_the_find_account_boxes_fit_a_phone(browser):
    original = "#find_info .new_win_con {float: left; width: 460px; padding: 40px 100px}"
    html = '<div style="padding: 0 16px"><div id="find_info" class="new_win"><div class="new_win_con"><h3>이메일로 찾기</h3></div><div class="new_win_con"><h3>본인인증으로 찾기</h3></div></div></div>'

    assert measure(browser, framed(html, original))["overflow"] <= 1


def test_finds_headings_that_vanish_inside_what_the_seller_wrote(browser):
    html = '<style>#sit_inf h3 {position: absolute; font-size: 0; line-height: 0}</style><div id="sit_inf"><h3>상품 상세설명</h3><div id="sit_inf_explan"><h3 id="mine">첫 제목</h3><p>글</p></div></div>'
    seen = measure(browser, html)["vanished"]

    assert len(seen) == 1 and seen[0].startswith("h3#mine")  # 스킨이 숨긴 제 제목은 문제가 아니다
    assert codes(vanished=seen) == {(ERROR, "vanished")}


def test_what_a_closed_answer_holds_is_not_on_the_screen(browser):
    answer = '<details style="border: 1px solid #000" {}><summary>질문</summary><div style="height: 10px"><p>첫째 줄<br>둘째 줄<br>셋째 줄</p></div></details><p>다음 글</p>'

    assert measure(browser, answer.format(""))["spill"] == [] and measure(browser, answer.format("open"))["spill"] != []


def test_one_line_lies_between_an_item_and_its_related_items(browser):
    original = "#sit_ov_from {border-bottom: 1px solid #ddd} #sit_siblings {border-top: 1px solid #ddd} #sit_rel {border-top: 1px solid #ddd}"
    page = browser.new_page()
    page.set_content(framed('<div id="sit_ov_from"><div id="sit_siblings"><a>이전상품</a></div></div><section id="sit_rel"><h2>관련상품</h2></section>', original))
    lines = page.evaluate("['#sit_ov_from', '#sit_siblings', '#sit_rel'].map(s => getComputedStyle(document.querySelector(s))).reduce((n, c) => n + parseFloat(c.borderTopWidth) + parseFloat(c.borderBottomWidth), 0)")
    page.close()

    assert lines == 1


def test_payment_logos_keep_a_light_ground_on_a_dark_page(browser):
    """로고는 흰 바탕에 맞춰 그린 그림이라 어두운 칸에서는 보이지 않는다. 글자로 된 결제수단은 화면을 따른다"""
    dark = (FRAME / "css/gt.dark.css").read_text(encoding="utf-8")
    html = '<div id="sod_frm"><div id="sod_frm_paysel"><label class="lb_icon bank_icon">무통장입금</label><label class="lb_icon some_pay">간편결제</label></div></div>'
    page = browser.new_page()
    page.set_content(framed(html, "#sod_frm_paysel .lb_icon {background: #fff}") + f"<style>{dark}</style>")
    page.evaluate("document.documentElement.dataset.theme = 'dark'")
    bank, logo = page.evaluate("[...document.querySelectorAll('.lb_icon')].map(e => Math.min(...getComputedStyle(e).backgroundColor.match(/[\\d.]+/g).slice(0, 3).map(Number)))")
    page.close()

    assert logo > 230
    assert bank < 80


def test_sees_a_plain_board_as_well_as_a_picture_board(browser):
    page = browser.new_page()
    boards = {"gallery": '<ul id="bo_gall"></ul>', "free": '<div id="bo_list"></div>'}
    pages = {f"/bbs/board.php?bo_table={name}": f'<main id="container">{body}</main>' for name, body in boards.items()}
    serve(page, {"/": "".join(f'<a href="{path}">게시판</a>' for path in pages), **pages})

    _, seen, _, _ = check_site.look_around(page, "http://site.test/", "mine", [], None, only=False, shop=False)
    page.close()

    assert seen == ["/", *pages]


def test_opens_a_board_group_named_only_in_the_new_posts_filter(browser):
    page = browser.new_page()
    chooser = '<select name="gr_id"><option value="">전체그룹<option value="empty">빈 그룹<option value="community">커뮤니티<option value="shop">쇼핑몰</select>'
    boards = '<div class="latest_wr"><div class="lt_wr">자유게시판</div></div>'
    serve(page, {"/": "홈", "/bbs/new.php": chooser, "/bbs/group.php?gr_id=empty": '<div class="latest_wr"></div>', "/bbs/group.php?gr_id=community": boards, "/bbs/group.php?gr_id=shop": boards})

    _, seen, _, _ = check_site.look_around(page, "http://site.test/", "mine", [], None, only=False, shop=False)
    page.close()

    assert seen == ["/", "/bbs/new.php", "/bbs/group.php?gr_id=community"]


GROUP_ORIGINAL = """.latest_wr::after {content: ""; display: block; clear: both} .lt_wr {width: 32%} .lat {position: relative; background: #fff}
.lat .lat_title {display: block; line-height: 45px} .lat .lt_more {position: absolute; top: 11px; right: 0} .lat .lt_cmt {background: #e9eff5; color: #3a8afd}
.lat li .fa-lock {color: #4f818c; background: #cbe3e8; border: 1px solid #cbe3e8}"""


def test_boards_of_a_group_have_room_on_a_phone(browser):
    one = '<div style="float:left;{}" class="lt_wr"><div class="lat"><h2 class="lat_title"><a href="#">자유게시판</a></h2><ul><li><i class="fa fa-lock"></i><a href="#">글 제목</a> <span class="lt_cmt">3</span></li></ul><a href="#" class="lt_more">더보기</a></div></div>'
    body = '<div class="latest_wr">' + one.format("") + one.format("margin-left:2%") * 2 + one.format("") + "</div>"
    page = browser.new_page(viewport={"width": 375, "height": 800})
    page.set_content(framed(body, GROUP_ORIGINAL))
    boxes = "[...document.querySelectorAll('.lt_wr')].map(e => e.getBoundingClientRect()).map(r => [Math.round(r.left), Math.round(r.top), Math.round(r.width)])"
    phone = page.evaluate(boxes)
    page.set_viewport_size({"width": 1280, "height": 800})
    wide = page.evaluate(boxes)
    badge, lock, box = page.evaluate("['.lt_cmt', '.fa-lock', '.lat'].map(s => getComputedStyle(document.querySelector(s)).backgroundColor)")
    page.close()

    assert len({left for left, _, _ in phone}) == 1 and min(width for _, _, width in phone) > 300
    assert len({top for _, top, _ in wide[:3]}) == 1 and wide[3][0] == wide[0][0] and len({width for _, _, width in wide}) == 1
    assert badge != "rgb(233, 239, 245)" and lock != "rgb(203, 227, 232)"
    assert box == "rgb(251, 249, 244)"  # 테마의 --gt-raised. 먼저 복제한 테마의 스킨에는 흰색이 박혀 있다


def styled(theme):
    return f'<link rel="stylesheet" href="/theme/{theme}/css/default.css">'


def first_look(browser, pages, wait=300, base="http://site.test/"):
    page = browser.new_page()
    serve(page, pages)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(check_site, "SHOWN_TIMEOUT_MS", wait)
        found = check_site.not_shown(page, base, "mine")
    page.close()
    return found


def test_a_site_that_shows_the_asked_theme_is_looked_at(browser):
    assert first_look(browser, {"/": styled("mine")}) == []


def test_looks_at_the_place_the_other_pages_are_opened_from(browser):
    # 검사는 늘 주소의 맨 위에서 /bbs/login.php 같은 화면을 연다. 하위 폴더만 보고 믿으면 맨 위의 다른 사이트에 비밀번호를 넣게 된다
    (found,) = first_look(browser, {"/g5/": styled("mine"), "/": styled("basic")}, base="http://site.test/g5/")

    assert found.code == "theme" and "http://site.test/ " in found.detail


def test_a_home_that_sends_you_to_another_site_is_an_error_even_with_the_same_theme(browser):
    page = browser.new_page()
    serve(page, {"/": "<script>location.replace('http://other.test/')</script>"})
    page.route("http://other.test/**", lambda route: route.fulfill(status=200, content_type="text/html", body=styled("mine")))
    (found,) = check_site.not_shown(page, "http://site.test/", "mine")
    page.close()

    assert found.level == ERROR and "http://other.test/" in found.detail


@pytest.mark.parametrize("home", ["<script>location.replace('/shop/')</script>", """<body onload="location.href = '/shop/'">""", '<meta http-equiv="refresh" content="0;url=/shop/">'])
def test_a_home_that_sends_you_on_is_judged_by_where_it_leads(browser, home):
    assert first_look(browser, {"/": home, "/shop/": styled("mine")}, wait=5000) == []
    assert [f.code for f in first_look(browser, {"/": home, "/shop/": styled("basic")}, wait=1000)] == ["theme"]


def test_a_site_that_shows_another_theme_is_an_error_that_names_it(browser):
    (found,) = first_look(browser, {"/": "<title>남의 집</title>" + styled("basic") + styled("mine-next")})

    assert (found.level, found.code, found.page) == (ERROR, "theme", "/")
    assert all(word in found.detail for word in ("mine ", "basic", "mine-next", "남의 집"))


def test_a_page_that_only_mentions_the_theme_does_not_show_it(browser):
    body = '<a href="/theme/mine/css/default.css">mine</a><img src="/theme/mine/img/logo.png"><link rel="icon" href="/theme/mine/favicon.ico">'

    assert [f.code for f in first_look(browser, {"/": body})] == ["theme"]


def test_a_home_that_does_not_open_says_so_instead_of_blaming_the_theme(browser, monkeypatch):
    assert [(f.code, f.detail) for f in first_look(browser, {})] == [("status", "HTTP 404")]
    assert [f.code for f in first_look(browser, {"/": "<b>Fatal error</b>: 무엇 in <b>/a.php</b> on line <b>3</b>"})] == ["php"]

    page = browser.new_page()
    page.route("http://site.test/**", lambda route: route.abort())
    monkeypatch.setattr(check_site, "SHOWN_TIMEOUT_MS", 300)
    assert [f.code for f in check_site.not_shown(page, "http://site.test/", "mine")] == ["load"]
    page.close()


def test_a_broken_home_of_the_asked_theme_is_still_looked_at(browser):
    # 그 테마가 나왔으면 멈추지 않는다. 오류는 이어서 그 화면을 재는 쪽이 적는다
    assert first_look(browser, {"/": styled("mine") + "<b>Warning</b>: 무엇 in <b>/a.php</b> on line <b>3</b>"}) == []


@pytest.fixture
def wrong_site():
    """검사할 포트에 떠 있는 남의 사이트. 받은 요청을 적어 둔다."""
    asked = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            asked.append(self.path)
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write('<title>남의 집</title><h1>멀쩡한 화면</h1><form name="flogin"><input id="login_id"><input id="login_pw"><button type="submit">로그인</button></form>'.encode())

        do_POST = do_GET

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield SimpleNamespace(base=f"http://127.0.0.1:{server.server_port}", asked=asked)
    server.shutdown()
    server.server_close()


@pytest.mark.parametrize("tool, more", [("check_site.py", ["--dark"]), ("check_member.py", [])])
def test_the_check_stops_at_the_door_of_a_wrong_site(browser, wrong_site, tool, more):
    """browser 는 Playwright 가 없을 때 건너뛰려고 받는다. 회원 검사는 남의 사이트에 비밀번호를 넣기 전에 멈춰야 한다."""
    env = {**os.environ, "G5_ID": "kim", "G5_PW": "s3cret-pw"}
    done = subprocess.run([sys.executable, str(ROOT / "tools" / tool), wrong_site.base, "--theme", "mine", *more], env=env, capture_output=True, encoding="utf-8", timeout=60)

    assert done.returncode == 1, done.stderr
    assert "[오류] theme: /" in done.stdout and "화면 0개, 오류 1, 주의 0" in done.stdout
    assert {path for path in wrong_site.asked if path != "/favicon.ico"} == {"/"}


@pytest.mark.parametrize("path, name", [
    ("/", "home"),
    ("/bbs/profile.php?mb_id=kim", "bbs_profile_php_mb_id"),
    ("/bbs/formmail.php?mb_id=kim&name=%EA%B9%80", "bbs_formmail_php_mb_id_name"),
    ("/bbs/memo_form.php?me_recv_mb_id=kim", "bbs_memo_form_php_me_recv_mb_id"),
    ("/shop/orderinquiryview.php?od_id=20261231&uid=abc", "shop_orderinquiryview_php_od_id_uid"),
    ("/bbs/board.php?bo_table=free&wr_id=3", "bbs_board_php_bo_table_free_wr_id_3"),
    ("/bbs/memo.php?kind=send", "bbs_memo_php_kind_send"),
    ("/shop/cart.php#담은_뒤", "shop_cart_php_담은_뒤"),
])
def test_a_picture_name_tells_the_screen_but_not_whose_it_is(path, name):
    assert check_site.shot_name(path) == name
