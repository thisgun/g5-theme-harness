"""긴 글을 넣어 보는 검사(tools/long_text.py). 자료가 짧아 보이지 않던 결함을 찾고, 멀쩡한 짜임은 지나가는지 본다."""
import check_site
import pytest
from check_site import ERROR, MEASURE
from long_text import fresh, measure_long
from test_check_site import serve

STYLE = "<style>* {font-family: Pretendard, sans-serif; box-sizing: border-box} body, p, h1, ul {margin: 0; padding: 0} li {list-style: none} a {display: block}</style>"
POST = "/bbs/board.php?bo_table=free&wr_id="


def look(browser, html, width=375):
    """(보통 때 잰 값, 긴 글을 넣고 새로 생긴 문제, 다 끝난 뒤의 본문)"""
    page = browser.new_page(viewport={"width": width, "height": 700})
    page.set_content(STYLE + html)
    before = page.evaluate(MEASURE)
    untouched = page.evaluate("() => document.body.innerHTML")
    found = measure_long(page) or {}
    after = page.evaluate("() => document.body.innerHTML")
    page.close()
    assert after == untouched  # 화면을 원래대로 돌려놓는다
    return before, found


def row(style="", title="짧은 제목", link=POST + "1", date='<time style="flex: none">12-31</time>'):
    return f'<li style="display: flex; gap: 8px"><a href="{link}" style="{style}">{title}</a>{date}</li>'


def test_finds_a_title_that_pushes_the_page_sideways(browser):
    before, found = look(browser, f'<ul>{row("white-space: nowrap")}</ul>')

    assert before["overflow"] == 0
    assert found["overflow"] > 0


def test_a_title_that_wraps_or_ends_in_dots_is_fine(browser):
    dots = "white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0"
    wraps = "min-width: 0; overflow-wrap: anywhere"
    _, found = look(browser, f"<ul>{row(dots)}{row(wraps, '다른 제목', POST + '2')}</ul>")

    assert not any(found.values())


@pytest.mark.parametrize("html", [
    '<a href="/shop/item.php?it_id=1" style="white-space: nowrap">사과</a>',
    '<a href="/shop/apple-1" style="white-space: nowrap">사과</a>',
    '<a href="/free/12" style="white-space: nowrap">짧은 주소의 글</a>',
    '<a href="/free/%EC%A0%9C%EB%AA%A9/" style="white-space: nowrap">글 이름 주소의 글</a>',
    '<a href="/shop/%EC%82%AC%EA%B3%BC/" style="white-space: nowrap">사과</a>',
    '<script>var g5_url = "http://site.test/gnu5"</script><a href="/gnu5/free/12" style="white-space: nowrap">하위 폴더의 글</a>',
    '<div class="gt-box__meta" style="display: flex; margin-left: 200px"><span>자유</span><span style="white-space: nowrap">회원</span></div>',
    '<h1 id="sit_title" style="white-space: nowrap">사과</h1>',
    '<h1><span class="bo_v_tit" style="white-space: nowrap">제목</span></h1>',
    '<span class="sv_member" style="display: block; white-space: nowrap; margin-left: 200px">회원</span>',
])
def test_every_kind_of_name_is_made_long(browser, html):
    assert look(browser, html)[1]["overflow"] > 0


def test_words_of_the_theme_itself_stay_as_they_are(browser):
    # 여러 상품에 똑같이 붙는 단추와, 글쓰기·목록으로 가는 링크는 자료가 아니다
    style = "white-space: nowrap"
    html = "".join(f'<a style="{style}" href="{link}">{text}</a>' for link, text in [
        ("/shop/item.php?it_id=1", "자세히 보기"), ("/shop/item.php?it_id=2", "자세히 보기"), ("/bbs/write.php?bo_table=free&wr_id=1&w=u", "수정하기"), ("/bbs/board.php?bo_table=free", "목록으로")])

    assert not any(look(browser, html)[1].values())


@pytest.mark.parametrize("html", [
    '<nav><a style="white-space: nowrap" href="{0}1">이용안내</a></nav>',
    '<a class="gt-btn" style="white-space: nowrap" href="/shop/item.php?it_id=1">지금 예약하기</a>',
    '<a style="white-space: nowrap" href="/content/company">회사 소개</a>',
    '<a style="white-space: nowrap" href="/free/write">글쓰기</a>',
])
def test_a_menu_or_a_button_that_leads_to_one_post_is_not_a_name(browser, html):
    assert not any(look(browser, html.format(POST))[1].values())


def test_a_badge_before_the_name_is_passed_over(browser):
    item = '<a href="/shop/item.php?it_id={}"><strong>BEST</strong> <span style="white-space: nowrap">{}</span></a>'

    assert look(browser, item.format(1, "사과즙 한 상자") + item.format(2, "배즙 한 상자"))[1]["overflow"] > 0


def test_what_can_be_scrolled_to_is_not_gone(browser):
    table = f'<table><tr><td style="white-space: nowrap"><a href="{POST}1">짧은 제목</a></td><td>12-31</td></tr></table>'

    assert look(browser, f'<div style="overflow-x: auto">{table}</div>')[1]["gone"] == []
    assert look(browser, f'<div style="overflow-x: hidden">{table}</div>')[1]["gone"] == ["td 「12-31」"]


def test_a_new_problem_is_found_among_old_ones_of_the_same_kind(browser):
    # 전부터 눌려 있던 글이 여럿이어도, 긴 글 때문에 새로 눌린 글을 묻지 않는다
    old = '<p style="width: 30px; word-break: break-all">전부터세로로눌린글</p>' * 5 + '<a style="width: 30px; word-break: break-all" href="/bbs/faq.php">전부터세로로눌린글</a>'
    new = f'<a style="width: 50px; word-break: break-all" href="{POST}1">짧은 제목</a>'

    before, found = look(browser, old + new)
    assert len(before["squeezed"]) == 4
    assert [told.split()[0] for told in found["squeezed"]] == ["a"]
    assert not any(look(browser, old + f'<a style="overflow-wrap: anywhere" href="{POST}1">짧은 제목</a>')[1].values())


def test_links_back_to_the_post_on_the_screen_are_not_names(browser):
    # 글 아래 목록의 정렬 링크와 「댓글로 문의하기」는 지금 보는 글의 주소를 쓴다
    page = browser.new_page(viewport={"width": 375, "height": 700})
    links = [("&sst=wr_hit", "조회"), ("#bo_vc", "댓글로 문의하기")]
    serve(page, {POST + "7": STYLE + "".join(f'<a style="white-space: nowrap" href="{POST}7{end}">{text}</a>' for end, text in links)})
    page.goto(f"http://site.test{POST}7")

    assert measure_long(page) is None
    page.close()


def test_finds_the_title_of_a_post_whose_skin_was_made_anew(browser):
    page = browser.new_page(viewport={"width": 375, "height": 700})
    serve(page, {POST + "7": f'<title>창가 자리 &gt; 자유게시판 | 사이트</title>{STYLE}<h2>자유게시판</h2><h1 style="white-space: nowrap">창가 자리</h1>'})
    page.goto(f"http://site.test{POST}7")

    assert measure_long(page)["overflow"] > 0
    page.close()


def test_a_price_or_a_place_next_to_the_title_is_not_a_name(browser):
    # 그림 위의 표지는 지역과 값만 보여 준다. 같은 글의 제목은 아래 목록에 있다
    label = '<a style="white-space: nowrap" href="{0}1"><span>서울 성동구</span> <b>22만원</b></a>'.format(POST)
    card = f'<a style="overflow-wrap: anywhere" href="{POST}1"><h3>창가 책상 두 자리 비었어요</h3></a>'

    assert not any(look(browser, label + card)[1].values())


def test_a_title_cut_short_by_the_core_is_still_a_name(browser):
    cut = f'<a style="white-space: nowrap" href="{POST}1">창가 책상 두…</a>'
    card = f'<a style="overflow-wrap: anywhere" href="{POST}1"><h3>창가 책상 두 자리 비었어요</h3></a>'

    assert look(browser, cut + card)[1]["overflow"] > 0


def test_the_title_is_made_long_and_not_the_summary_under_it(browser):
    card = '<a href="{}1"><strong style="white-space: {}">제목</strong><p style="white-space: {}">제목보다 긴 요약 글입니다</p></a>'

    assert look(browser, card.format(POST, "nowrap", "normal"))[1]["overflow"] > 0
    assert not any(look(browser, card.format(POST, "normal; overflow-wrap: anywhere", "nowrap"))[1].values())


def test_finds_a_date_pushed_out_of_a_box_that_cuts_it(browser):
    # 넘친 것을 상자가 잘라 버리면 화면은 밀리지 않지만 날짜가 사라진다
    _, found = look(browser, f'<ul style="overflow: hidden">{row("white-space: nowrap; flex: none")}</ul>')

    assert found["overflow"] == 0
    assert found["gone"] == ["time 「12-31」"]


def test_finds_text_that_runs_out_of_a_box_with_a_fixed_height(browser):
    _, found = look(browser, f'<div style="width: 120px; height: 44px; border: 1px solid #999"><a href="{POST}1">짧은 제목</a></div>')

    assert found["spill"]


def test_a_problem_that_was_already_there_is_not_told_again():
    before = {"overflow": 20, "spill": ["p 「가」 → div#a"], "weak": []}
    after = {"overflow": 20, "spill": ["p 「긴 글」 → div#a", "p 「긴 글」 → div#b"], "weak": ["p 「긴 글」 2.0"]}

    found = fresh(before, after)

    assert found["overflow"] == 0
    assert found["spill"] == ["p 「긴 글」 → div#b"]
    assert not found["weak"]  # 색은 글의 길이와 상관없다


def test_the_check_tells_which_page_broke_with_long_text(browser):
    page = browser.new_page()
    serve(page, {"/": f"<h1>홈</h1>{STYLE}<ul>{row('white-space: nowrap')}</ul>"})

    found, _ = check_site.visit(page, "http://site.test/", "/", "mine", None)
    page.close()

    told = [f for f in found if f.code == "overflow"]
    assert {(f.level, f.page.partition(" @")[0]) for f in told} == {(ERROR, "/ (긴 글)")}
    assert "375" in " ".join(f.page for f in told)
