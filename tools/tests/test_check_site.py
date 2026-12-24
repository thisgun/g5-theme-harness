import pytest
from check_site import ERROR, WARN, Finding, MEASURE, WIDTHS, discover, judge, load_images, merge_widths, page_path, search_pages, widths_for
from check_site import PHP_ERROR

CLEAN = {"overflow": 0, "wide": [], "squeezed": [], "faint": [], "overlap": [], "spill": [], "edge": [], "offTone": [], "fonts": [], "images": [], "h1": 1, "header": 1, "coreSkins": [], "themes": ["mine"]}


def codes(**changes):
    return {(f.level, f.code) for f in judge("/", 375, {**CLEAN, **changes}, "mine")}


def test_a_clean_page_has_no_findings():
    assert codes() == set()


def test_judges_each_problem():
    assert codes(overflow=12, wide=["div.a 12px"]) == {(ERROR, "overflow")}
    assert codes(wide=["div.a 12px"]) == {(WARN, "cut-off")}
    assert codes(squeezed=["td 「안녕하세요」"]) == {(ERROR, "squeezed")}
    assert codes(faint=["strong 「62,000」"]) == {(ERROR, "faint")}
    assert codes(overlap=["h2 「쿠폰」 ↔ p 「안내」"]) == {(ERROR, "overlap")}
    assert codes(spill=["p 「둘째 줄」 → p#box"]) == {(ERROR, "spill")}
    assert codes(edge=["fieldset#a 16px"]) == {(WARN, "edge")}
    assert codes(offTone=["a 글 rgb(103, 148, 211)"]) == {(WARN, "off-tone")}
    assert codes(images=["a.png"]) == {(ERROR, "image")}
    assert codes(themes=["mine", "basic"]) == {(ERROR, "theme")}
    assert codes(coreSkins=["skin/shop/basic"]) == {(WARN, "core-skin")}
    assert codes(h1=2) == {(WARN, "h1")}
    assert codes(h1=0, header=0) == set()  # 새 창 화면은 머리가 없다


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


def test_measures_text_that_melts_into_its_background(browser):
    page = browser.new_page(viewport={"width": 375, "height": 700})
    page.set_content("""<div style="background: #212a37; color: #fff"><strong id="melted" style="color: #1b1c1e">62,000</strong> <span>원</span></div>
      <p id="grey" style="color: #767676">보통 회색</p>
      <div style="position: relative"><img alt="" width="200" height="60" src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7">
        <p style="position: absolute; top: 0; color: #fff">사진 위 흰 글</p></div>""")

    seen = page.evaluate(MEASURE)
    page.close()

    assert [text.split()[0] for text in seen["faint"]] == ["strong#melted"]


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
