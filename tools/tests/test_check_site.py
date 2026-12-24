from check_site import ERROR, WARN, Finding, MEASURE, discover, judge, merge_widths, page_path
from check_site import PHP_ERROR

CLEAN = {"overflow": 0, "wide": [], "squeezed": [], "faint": [], "fonts": [], "images": [], "h1": 1, "header": 1, "coreSkins": [], "themes": ["mine"]}


def codes(**changes):
    return {(f.level, f.code) for f in judge("/", 375, {**CLEAN, **changes}, "mine")}


def test_a_clean_page_has_no_findings():
    assert codes() == set()


def test_judges_each_problem():
    assert codes(overflow=12, wide=["div.a 12px"]) == {(ERROR, "overflow")}
    assert codes(wide=["div.a 12px"]) == {(WARN, "cut-off")}
    assert codes(squeezed=["td 「안녕하세요」"]) == {(ERROR, "squeezed")}
    assert codes(faint=["strong 「62,000」"]) == {(ERROR, "faint")}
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
