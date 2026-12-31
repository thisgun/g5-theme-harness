"""커뮤니티와 쇼핑몰을 함께 쓰는 사이트의 띠, 커뮤니티 홈, 오른쪽 칸을 코어 흉내 위에서 그려 본다. PHP 가 없는 곳에서는 건너뛴다."""
import json
import re
import sqlite3

import pytest
import test_site_php
from test_site_php import render  # noqa: F401  (픽스처)

# 게시판을 넘나드는 질의는 시험이 준 자료로 답하고, 물은 질의를 남긴다. 고르고 줄 세우는 일은 SQL 이 하므로 그것은 아래에서 sqlite 로 따로 돌려 본다
DATABASE = r"""
$queries = array();
register_shutdown_function(function () { global $queries; file_put_contents(__DIR__.'/queries.json', json_encode($queries)); });
function sql_query($q, $error = true) {
    global $site, $queries;
    $queries[] = $q;
    if (strpos($q, 'faq') !== false) $rows = $site['faqs'];
    elseif (strpos($q, 'from board') !== false) $rows = $site['boards'];
    elseif (strpos($q, 'union all') !== false) $rows = $site[strpos($q, 'wr_parent') !== false ? 'comments' : 'posts'];
    else $rows = array();
    return new ArrayObject(array('rows' => $rows));
}
function sql_fetch_array($r) { $rows = $r['rows']; $row = array_shift($rows); $r['rows'] = $rows; return $row; }
function sql_fetch($q) { global $site; return preg_match('/from w_\w+ where wr_id = (\d+)/', $q, $m) && isset($site['writes'][$m[1]]) ? $site['writes'][$m[1]] : null; }
function get_shop_category_array() { return array(); }
if (!function_exists('mb_strlen')) { function mb_strlen($t) { return iconv_strlen($t, 'UTF-8'); } function mb_substr($t, $from, $n) { return iconv_substr($t, $from, $n, 'UTF-8'); } }
$g5 += array('write_prefix' => 'w_', 'faq_table' => 'faq', 'faq_master_table' => 'faq_master');
function outlogin($skin) { return '[로그인 '.$skin.']'; } function poll($skin) { global $site; return $site['poll']; }
function popular($skin, $count, $days) { return '[인기 '.$skin.']'; } function visit($skin) { return '[방문 '.$skin.']'; } function connect($skin) { return " <b>3</b>\n"; }
"""
STUB = "function sql_query($q) { $GLOBALS['asked'][] = $q; return null; } function sql_fetch_array($r) { return null; } function sql_fetch($q) { return null; }"
ON = {"services": {"community": "커뮤니티", "shop": "쇼핑몰"}, "aside": ["login", "comments", "popular", "poll", "visit"], "color_mode": True,
      "feed": {"best": "best", "free": "list", "photo": "photo", "faq": "faq", "../secret": "../../gt.config"}, "talk_boards": ["free"]}
BOARDS = [{"bo_table": "free", "bo_subject": "자유", "bo_read_point": 0}, {"bo_table": "notice", "bo_subject": "공지", "bo_read_point": 0}, {"bo_table": "paid", "bo_subject": "유료", "bo_read_point": -10}]
DATA = {"boards": BOARDS, "posts": [], "comments": [], "writes": {}, "faqs": [], "poll": ""}


@pytest.fixture
def show(render, monkeypatch):  # noqa: F811
    assert STUB in test_site_php.CORE
    core = test_site_php.CORE.replace(STUB, DATABASE).replace("array('notice',", "array('free', 'notice',")
    (render.folder / "core.php").write_text(core, encoding="utf-8")

    def run(settings=None, code="include 'index.php';", **site):
        return render(code, settings=ON if settings is None else settings, **{**DATA, **site})

    run.folder = render.folder
    run.queries = lambda: json.loads((render.folder / "queries.json").read_text(encoding="utf-8"))
    return run


def posts(*hits):
    """많이 본 글로 뽑힌 줄. 글 1, 글 2, … 의 조회 수를 준다."""
    return {"posts": [{"board_no": 0, "wr_id": n, "wr_hit": hit, "wr_comment": 0, "wr_datetime": "2026-01-04 09:00:00"} for n, hit in enumerate(hits, 1)],
            "writes": {n: {"wr_subject": f"글 {n}", "wr_content": "", "wr_name": ""} for n in range(1, len(hits) + 1)}}


@pytest.fixture
def tables():
    """질의를 진짜로 돌려 볼 게시판 셋: 자유, 공지, 유료"""
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    for name in ("free", "notice", "paid"):
        db.execute(f"create table w_{name} (wr_id int, wr_parent int, wr_is_comment int, wr_option, wr_hit int, wr_comment int, wr_datetime)")

    def add(table, number, hit=0, day="2026-01-04", parent=None, option=""):
        db.execute(f"insert into w_{table} values (?, ?, ?, ?, ?, 0, ?)", (number, parent or number, int(parent is not None), option, hit, day + " 09:00:00"))

    add.ask = lambda queries, word: [dict(row) for q in queries if "union all" in q and word in q for row in db.execute(q)]
    yield add
    db.close()


def test_nothing_of_the_community_shows_until_it_is_turned_on(show):
    html = show({})

    assert not re.search(r"gt-switch|gt-aside|gt-cols|gt-feed|data-gt-mode", html) and 'class="gt-band"' in html


def test_the_strip_marks_where_the_visitor_is(show):
    html = show()

    assert re.findall(r'<li><a href="([^"]+)"( aria-current="true")?>(커뮤니티|쇼핑몰)</a>', html[:html.index("<header")]) == [("http://site.test/", ' aria-current="true"', "커뮤니티"), ("/shop/", "", "쇼핑몰")]
    assert html.count("data-gt-mode") == 1 and 'class="gt-band"' not in html


@pytest.mark.parametrize("off", [{"settings": {**ON, "use_shop": False}}, {"community": False, "code": "include 'inc/header.php';"}])
def test_a_site_with_one_of_the_two_has_no_strip(show, off):
    html = show(**off)

    assert "gt-switch" not in html and html.count("data-gt-mode") == 2  # 머리와 서랍에 하나씩


def test_the_home_follows_the_order_of_the_settings_and_opens_only_known_shapes(show):
    html = show(**posts(5, 50, 7), faqs=[{"fa_subject": "<p>배송은?</p>", "fa_content": "<p>이틀</p><script>x()</script>"}])

    places = [html.index(mark) for mark in ("gt-latest--rank", "theme/gt_list:free", "theme/gt_grid:photo", "gt-latest--faq")]
    assert places == sorted(places)
    assert re.findall(r"글 \d", html[html.index("gt-latest--rank"):html.index("</ol>")]) == ["글 2", "글 3", "글 1"]
    assert "배송은?" in html and "<p>이틀</p>" in html and "x()" not in html


def test_a_ranking_of_a_few_posts_is_left_out(show):
    assert "gt-latest--rank" not in show(**posts(5, 50))


def test_the_ranking_takes_new_posts_first_and_fills_up_with_old_favorites(show, tables):
    show()
    tables("free", 1, 900, "2025-01-01"), tables("notice", 1, 9999), tables("paid", 1, 30)
    [tables("free", n, n) for n in range(2, 5)]
    pick = lambda: [(row["board_no"], row["wr_id"]) for row in tables.ask(show.queries(), "wr_hit")]

    assert pick() == [(1, 1), (0, 4), (0, 3), (0, 2), (0, 1)]  # 운영자의 글(notice)은 조회가 많아도 없고, 모자란 자리만 옛 글이 채운다
    tables("free", 5, 1)
    assert (0, 1) not in pick()


def test_boxes_beside_the_page_leave_out_what_is_empty_and_step_aside_for_forms(show):
    comment = {"board_no": 0, "wr_id": 8, "wr_parent": 3, "wr_datetime": "2026-01-04 09:00:00"}
    html = show(comments=[comment], writes={8: {"wr_content": "1<2\n<b>좋아요</b> & 감사", "wr_name": "이<i>"}})

    assert "[로그인 theme/basic]" in html and "[인기 theme/gt_rank]" in html and "지금 3명이" in html and "gt-box--poll" not in html
    assert 'href="/free/3#c_8"' in html and "1&lt;2 &lt;b&gt;좋아요&lt;/b&gt; &amp; 감사" in html and "이&lt;i&gt;" in html  # 댓글은 글자 그대로다
    assert "gt-box--comments" not in show()
    page = "include 'head.php'; include 'tail.php';"
    assert "gt-aside" in show(code=page, script="/bbs/board.php")
    assert not re.search("gt-aside|gt-cols", show(code=page, script="/bbs/write.php"))


def test_a_member_board_is_not_read_for_someone_who_may_not_open_it(show):
    show()
    first = next(q for q in show.queries() if "bo_read_level" in q)
    db = sqlite3.connect(":memory:")
    db.execute("create table board (bo_table, gr_id, bo_list_level int, bo_read_level int, bo_use_cert)")
    db.execute("create table grp (gr_id, gr_use_access int)")
    db.executemany("insert into grp values (?, ?)", [("open", 0), ("club", 1)])
    db.executemany("insert into board values (?, ?, ?, ?, ?)", [("free", "open", 1, 1, ""), ("read2", "open", 1, 2, ""), ("list2", "open", 2, 1, ""), ("adult", "open", 1, 1, "adult"), ("clubroom", "club", 1, 1, "")])

    assert [row[0] for row in db.execute(first)] == ["free"]


def test_secret_and_paid_writings_never_come_out(show, tables):
    show()
    tables("free", 1), tables("free", 2, option="html1,secret")
    tables("free", 3, parent=1), tables("free", 4, parent=1, option="secret"), tables("free", 5, parent=2)
    tables("paid", 1), tables("paid", 2, parent=1), tables("notice", 1), tables("notice", 2, parent=1, day="2026-01-05")
    asked = show.queries()

    assert [row["wr_id"] for row in tables.ask(asked, "wr_hit") if row["board_no"] == 0] == [1]
    assert [(row["board_no"], row["wr_id"]) for row in tables.ask(asked, "wr_parent")] == [(1, 2), (0, 3)]  # 새 댓글부터


def test_settings_survive_the_script_that_picks_the_mode_first(show):
    """head.sub.php 가 theme.head.php 를 먼저 읽은 화면에서도 틀의 설정이 살아 있어야 한다."""
    config = show.folder / "gt.config.php"
    config.write_text(re.sub(r"'color_mode'\s*=>\s*false", "'color_mode' => true", config.read_text(encoding="utf-8")), encoding="utf-8")
    code = "function early() { include 'inc/theme.head.php'; } early(); $gt_config = null; include 'inc/gt.lib.php'; echo '|'.$gt_config['news_board'];"
    # render 는 gt.lib.php 를 먼저 읽으므로, 그 함수들을 두 번 만들지 않게 설정 한 줄만 다시 돌린다
    line = next(line for line in (show.folder / "inc/gt.lib.php").read_text(encoding="utf-8").splitlines() if "/gt.config.php'" in line)
    html = show(code=code.replace("include 'inc/gt.lib.php';", line.split("//")[0]))

    assert "data-theme" in html and html.endswith("|notice")


def test_a_board_that_may_be_listed_but_not_read_stays_closed(show):
    assert "theme/gt_grid:photo" in show() and "theme/gt_grid:photo" not in show(closed=True)


def test_a_wide_section_leaves_the_grid_and_the_rest_stay_in_it(show):
    for name in ("hero", "band"):
        (show.folder / f"inc/feed/wide_{name}.php").write_text(f"<?php echo '[{name}]';", encoding="utf-8")
    html = show({**ON, "feed": {"hero": "wide_hero", "free": "list", "photo": "photo", "band": "wide_band", "notice": "list"}})
    main = html[html.index("<main"):html.index("</main>")]

    assert re.findall(r'<div class="gt-feed|\[hero\]|\[band\]|theme/gt_\w+:\w+', main) == ["[hero]", '<div class="gt-feed', "theme/gt_list:free", "theme/gt_grid:photo", "[band]", '<div class="gt-feed', "theme/gt_list:notice"]
    assert main.count("<div") == main.count("</div>")
    assert "gt-header--over" in html and "<h1" not in main  # 첫 구역이 큰 그림이면 머리가 그 위에 뜨고, 그 글이 h1 이다
    assert "gt-aside" not in html  # 폭을 다 쓰는 구역 옆에는 칸을 둘 자리가 없다
    assert "gt-aside" in show({**ON, "feed": {"hero": "wide_hero"}}, code="include 'head.php'; include 'tail.php';", script="/bbs/board.php")


def test_a_theme_whose_settings_have_no_feed_still_opens(show):
    """새 틀을 얹었지만 설정 파일은 예전 것인 테마"""
    assert "gt-aside" in show(ON, code="unset($gt_config['feed']); define('_INDEX_', true); include 'head.php'; include 'tail.php';")
