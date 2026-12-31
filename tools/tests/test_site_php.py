"""쇼핑몰이 아닌 첫 화면과 로그인 화면의 머리·꼬리를 코어 흉내 위에서 그려 본다. PHP 가 없는 곳에서는 건너뛴다."""
import json
import re
import shutil
import sqlite3
import subprocess

import pytest
from conftest import FRAME

PHP = shutil.which("php")
# 코어에서 이 화면들이 부르는 것만 흉내 낸다. 2026-01-05 는 월요일이다
CORE = r"""<?php
error_reporting(E_ALL); ini_set('display_errors', '1'); date_default_timezone_set('Asia/Seoul');
$site = json_decode(file_get_contents(__DIR__.'/site.json'), true);
define('_GNUBOARD_', true); define('G5_USE_SHOP', true); define('G5_COMMUNITY_USE', $site['community']);
define('G5_THEME_PATH', __DIR__); define('G5_THEME_SHOP_PATH', __DIR__.'/shop'); define('G5_THEME_URL', '/theme'); define('G5_SHOP_SKIN_PATH', __DIR__.'/nowhere');
define('G5_URL', 'http://site.test'); define('G5_BBS_URL', '/bbs'); define('G5_SHOP_URL', '/shop'); define('G5_DATA_PATH', __DIR__.'/data'); define('G5_DATA_URL', '/data');
define('G5_THEME_CSS_URL', '/css'); define('G5_THEME_JS_URL', '/js'); define('G5_LIB_PATH', __DIR__.'/lib'); define('G5_BBS_PATH', __DIR__.'/lib');
define('G5_SERVER_TIME', strtotime($site['now'])); define('G5_TIME_YMDHIS', $site['now']); define('G5_TIME_YMD', substr($site['now'], 0, 10));
$g5 = array('title' => '화면', 'board_table' => 'board', 'group_table' => 'grp', 'g5_shop_coupon_zone_table' => 'coupon', 'g5_shop_item_table' => 'item', 'g5_shop_category_table' => 'category'); $default = array('de_send_cost_case' => '', 'de_send_cost_limit' => '', 'de_send_cost_list' => ''); $config = array('cf_title' => '우리 병원', 'cf_analytics' => '', 'cf_use_point' => 0, 'cf_register_point' => 0);
$is_member = $site['member']; $is_admin = $site['admin']; $member = array('mb_level' => $site['admin'] ? 10 : 1, 'mb_nick' => '김'); $urlencode = '';
$_SERVER['SCRIPT_NAME'] = $site['script'];
function get_content_db($id) { global $site; return isset($site['pages'][$id]) ? array('co_id' => $id, 'co_html' => 1, 'co_subject' => $site['pages'][$id][0], 'co_content' => $site['pages'][$id][1]) : array(); }
function conv_content($t, $html, $filter = true) { return preg_replace('#<script.*?</script>#s', '', $t); }
function get_board_db($t) { $site_ask = $GLOBALS['site']['board'] ?? array(); return in_array($t, array('notice', 'photo', 'adult', 'club'), true) ? array('bo_table' => $t, 'bo_list_level' => $site_ask['list'] ?? 1, 'bo_read_level' => $t === 'photo' && !empty($GLOBALS['site']['closed']) ? 2 : 1, 'bo_device' => 'both', 'gr_id' => $t, 'bo_use_cert' => $t === 'adult' ? 'adult' : '', 'bo_use_secret' => $site_ask['secret'] ?? 0, 'bo_write_level' => $site_ask['write'] ?? 1) : array(); }
function get_group($id) { return array('gr_id' => $id, 'gr_use_access' => $id === 'club' ? 1 : 0); }
function latest($skin, $table, $rows, $len) { return '<b>'.$skin.':'.$table.'</b>'; }
function get_pretty_url($a, $b = '') { return '/'.$a.'/'.$b; } function get_text($t) { return htmlspecialchars($t, ENT_QUOTES); }
function clean_xss_tags($t) { return $t; } function correct_goto_url($u) { return $u; } function get_menu_db() { return array(array('me_name' => '소개', 'me_link' => '/about', 'me_target' => 'self')); }
function cut_str($t, $n) { return mb_substr($t, 0, $n); } function get_list_thumbnail($table, $id) { return array('src' => '/thumb/'.$id.'.jpg'); }
function get_boxcart_datas_count() { return 0; } function add_stylesheet($html) { $GLOBALS['sheets'][] = $html; } function add_javascript() {}
function sql_query($q) { $GLOBALS['asked'][] = $q; return null; } function sql_fetch_array($r) { return null; } function sql_fetch($q) { return null; } function sql_real_escape_string($t) { return $t; }
function goto_url($u) { exit('[이동 '.$u.']'); }
/** 코어의 alert() 처럼 함수 안에서 머리 파일을 읽는다. */
function alert_page() { include G5_THEME_PATH.'/inc/login.head.php'; echo '[알림]'; include G5_THEME_PATH.'/inc/login.tail.php'; }
"""
DEFAULTS = {"community": True, "now": "2026-01-05 10:00:00", "member": False, "admin": "", "script": "/index.php", "pages": {}}
HOURS = ("진료시간", "<table><thead><tr><th>요일</th><th>시간</th><th>점심</th></tr></thead><tbody>"
         "<tr><th>월·수·금</th><td>09:30 ~ 18:30</td><td>13:00 ~ 14:00</td></tr><tr><th>화~목 <em>야간</em></th><td>09:30 ~ 20:30</td><td>없음</td></tr>"
         "<tr><th>토</th><td>09:30 ~ 14:00</td><td>없음</td></tr><tr><th>일·공휴일</th><td>휴진</td><td>-</td></tr></tbody></table>")


@pytest.fixture
def render(tmp_path):
    if not PHP:
        pytest.skip("PHP 가 없습니다")
    shutil.copytree(FRAME, tmp_path, dirs_exist_ok=True)
    (tmp_path / "core.php").write_text(CORE, encoding="utf-8")
    (tmp_path / "shop/_common.php").write_text("<?php include_once dirname(__DIR__).'/core.php';", encoding="utf-8")
    (tmp_path / "lib").mkdir()
    for name in ("thumbnail", "latest", "outlogin", "poll", "visit", "connect", "popular"):
        (tmp_path / f"lib/{name}.lib.php").write_text("<?php\n", encoding="utf-8")
    (tmp_path / "lib/newwin.inc.php").write_text("<?php\n", encoding="utf-8")
    (tmp_path / "head.sub.php").write_text("<?php\n", encoding="utf-8")
    (tmp_path / "tail.sub.php").write_text("<?php\n", encoding="utf-8")

    def run(code="include 'index.php';", settings=None, **site):
        """settings 는 gt.config.php 를 읽은 뒤 덮어쓸 값이다."""
        (tmp_path / "site.json").write_text(json.dumps(DEFAULTS | site), encoding="utf-8")
        (tmp_path / "settings.json").write_text(json.dumps(settings or {}), encoding="utf-8")
        merge = "$gt_config = array_replace($gt_config, json_decode(file_get_contents('settings.json'), true));"
        start = f"chdir({tmp_path.as_posix()!r}); include 'core.php'; include 'inc/gt.lib.php'; {merge} {code}"
        # -n(설정 없이)을 쓰지 않는다. 리눅스에서는 dom 과 iconv 가 설정으로 불러오는 확장이라 사라진다
        done = subprocess.run([PHP, "-r", start], capture_output=True, text=True, encoding="utf-8")
        assert done.returncode == 0 and not re.search("Warning|Notice|Deprecated|Fatal", done.stdout), done.stdout + done.stderr
        return done.stdout

    run.folder = tmp_path
    return run


def home(render, sections, settings=None, **site):
    return render(settings={"use_shop": False, "sections": sections, **(settings or {})}, **site)


def test_the_order_and_the_shapes_come_from_the_settings(render):
    pages = {"hero": ("작은 글", "<h2>큰 글<br>둘째 줄</h2><p>설명</p><p><img src='/a.jpg' alt='진료실'></p><p><img src='/b.jpg' alt=''></p>"),
             "service": ("하는 일", "<p>앞글</p><h3>첫째 &amp; 일</h3><p>설명 하나</p><h3>둘째 일</h3><p>설명 둘</p><script>alert(1)</script>")}
    html = home(render, {"hero": "hero", "news": "news", "service": "list", "gone": "people"}, {"photo_board": "photo"}, pages=pages)

    assert re.findall(r'<section class="[\w -]+" id="(\w+)"', html) == ["hero", "news", "service"]  # 없는 문서의 구역은 빠진다
    assert "gt-header--over" in html and re.findall(r"<h1[^>]*>(.*?)</h1>", html) == ["큰 글<br>둘째 줄"]
    assert html.count("gt-hero__slide") == 2 and "<p></p>" not in html and "<figcaption aria-hidden=\"true\">진료실" in html
    assert "<h3>첫째 &amp; 일</h3><p>설명 하나</p>" in html and "script>alert" not in html
    assert "theme/gt_list:notice" in html and "theme/gt_photo:photo" in html
    assert "gt-setup" not in html


def test_a_home_without_a_big_picture_keeps_a_solid_header_and_one_title(render):
    html = home(render, {"service": "list"}, pages={"service": ("하는 일", "<p>글</p>")})

    assert "gt-header--over" not in html and re.findall(r"<h1[^>]*>(.*?)</h1>", html) == ["우리 병원"]


def test_without_sections_the_home_still_lists_the_boards(render):
    assert "gt-boards" in render()


def test_the_admin_is_told_which_pages_are_missing(render):
    html = home(render, {"hero": "hero", "news": "news", "map": "place", "empty": "page"}, admin="super", pages={"empty": ("빈 글", "<p>&nbsp;</p>")})

    assert "(hero, map, empty)" in html


def test_example_texts_never_reach_a_real_site(render):
    (render.folder / "sample").mkdir()
    (render.folder / "sample/hero.html").write_text("<!-- 문서 제목: 예시 --><h2>예시 큰 글</h2>", encoding="utf-8")

    assert "예시 큰 글" not in home(render, {"hero": "hero"}, admin="super")


@pytest.mark.parametrize("now, state, words", [
    ("2026-01-05 08:00:00", "before", "오전 9시 30분부터 오후 6시 30분까지"),
    ("2026-01-05 10:00:00", "open", "오후 6시 30분까지"),
    ("2026-01-05 13:30:00", "rest", "오후 2시에 다시 시작"),
    ("2026-01-05 19:00:00", "closed", "다음 진료 시간은 화요일 오전 9시 30분부터"),
    ("2026-01-03 15:00:00", "closed", "다음 진료 시간은 월요일"),  # 토요일 마감 뒤에는 일요일을 건너뛴다
    ("2026-01-04 10:00:00", "closed", "오늘은 휴진입니다"),
])
def test_todays_state_is_read_from_the_table(render, now, state, words):
    html = home(render, {"hours": "hours"}, {"hours_words": {"open": "진료", "closed": "휴진"}}, now=now, pages={"hours": HOURS})

    assert f'data-state="{state}"' in html and words in html
    assert html.count('class="is-today"') == 1 and html.count("gt-hours__mark") == 1


@pytest.mark.parametrize("now, state", [("2026-01-06 01:00:00", "open"), ("2026-01-06 03:00:00", "before"), ("2026-01-05 23:00:00", "open")])
def test_hours_past_midnight_belong_to_the_day_before(render, now, state):
    pages = {"hours": ("영업시간", "<table><tr><td>매일</td><td>18:00 ~ 02:00</td></tr></table>")}

    html = home(render, {"hours": "hours"}, now=now, pages=pages)
    assert f'data-state="{state}"' in html and ("오전 2시까지" in html)


def test_a_table_it_cannot_read_makes_no_claim(render):
    html = home(render, {"hours": "hours"}, pages={"hours": ("시간", "<table><tr><td>월요일</td><td>전화로 문의</td></tr></table>")})

    assert 'data-state=""' in html and "시간표에서 확인해 주세요" in html


@pytest.mark.parametrize("mark", "~∼～〜-–")
def test_every_kind_of_wave_dash_is_read(render, mark):
    pages = {"hours": ("시간", f"<table><tr><td>월{mark}금</td><td>09:00 {mark} 18:00</td></tr></table>")}

    assert "다음 영업 시간은 화요일 오전 9시부터" in home(render, {"hours": "hours"}, now="2026-01-05 19:00:00", pages=pages)


def test_a_day_it_cannot_read_is_not_skipped_as_if_closed(render):
    rows = "<tr><td>월·수</td><td>09:00 ~ 18:00</td></tr><tr><td>화</td><td>전화로 문의</td></tr>"
    html = home(render, {"hours": "hours"}, now="2026-01-05 19:00:00", pages={"hours": ("시간", f"<table>{rows}</table>")})

    assert 'data-state="closed"' in html and "다음 영업 시간" not in html


@pytest.mark.parametrize("day, hours", [("격주 토", "09:00 ~ 13:00"), ("둘째·넷째 토", "휴무"), ("토", "09:00 ~ 13:00 (마지막 토요일 휴무)")])
def test_days_that_are_not_every_week_make_no_claim(render, day, hours):
    rows = f"<tr><td>토</td><td>09:00 ~ 13:00</td></tr><tr><td>{day}</td><td>{hours}</td></tr>"
    html = home(render, {"hours": "hours"}, now="2026-01-03 10:00:00", pages={"hours": ("시간", f"<table>{rows}</table>")})

    assert 'data-state=""' in html


def test_the_last_reception_time_is_not_a_last_week(render):
    rows = "<tr><td>월</td><td>09:00 ~ 18:00 (마지막 접수 17:30)</td></tr>"

    assert 'data-state="open"' in home(render, {"hours": "hours"}, pages={"hours": ("시간", f"<table>{rows}</table>")})


def test_embedded_maps_and_videos_survive(render):
    frame = '<iframe src="https://map.test/a"></iframe>'
    pages = {"map": ("길", f"<p>{frame}</p>"), "film": ("영상", "<p>앞글</p><p><video src='/a.mp4'></video></p><p><b>&nbsp;</b></p>")}
    html = home(render, {"map": "place", "film": "list"}, pages=pages)

    assert re.search(r'<figure class="gt-photo gt-reveal"><iframe', html) and html.count("<iframe") == 1
    assert "<video" in html and "<p><b>" not in html and "<p></p>" not in html


def test_steps_wrapped_in_a_box_keep_their_tags_paired(render):
    body = "<div><p>앞글</p><ul><li>안쪽<ol><li>가</li></ol></li></ul><ol><li>예약</li></ol><p>뒷글</p></div>"
    html = home(render, {"visit": "steps"}, pages={"visit": ("순서", body)})

    assert "<ol><li>가</li></ol></li></ul></div></div></header>" in html
    assert '<div class="gt-steps"><ol class="gt-reveal-group"><li>예약</li></ol><p>뒷글</p></div>' in html


def test_boards_that_ask_for_more_than_a_level_stay_off_the_home(render):
    for board in ("adult", "club"):
        shown = lambda **site: f"gt_photo:{board}" in home(render, {"news": "news"}, {"photo_board": board}, **site)
        assert not shown() and shown(admin="super")
        # 자기 게시판이나 그룹의 화면에서는 $is_admin 이 채워지지만, 다른 게시판까지 맡은 것은 아니다
        assert not shown(admin="board") and not shown(admin="group")


def test_a_core_that_judges_each_board_is_trusted(render):
    core = "function g5_board_visible($board, $read = false) { return $read && $board['bo_table'] === 'club'; } include 'index.php';"
    shown = lambda board, **site: f"gt_photo:{board}" in home(render, {"news": "news"}, {"photo_board": board}, code=core, **site)

    assert shown("club") and not shown("adult") and not shown("adult", admin="board")  # club 의 그룹 회원에게는 보인다


JUDGING_CORE = "function g5_board_visible($board, $read = false) { return true; } "  # latest() 가 스스로 가리는 판. 여기서 미리 빼면 그룹 회원이 자기 게시판을 못 본다


@pytest.mark.parametrize("core, admin, boards", [("", "", ["free"]), ("", "board", ["free"]), ("", "group", ["free"]), ("", "super", ["free", "adult", "clubroom"]),
                                                 (JUDGING_CORE, "", ["free", "adult", "clubroom"])])
def test_the_plain_home_leaves_out_closed_boards_unless_the_core_judges_them(render, core, admin, boards):
    asked = json.loads(render(core + "include 'index.php'; echo '[질의]'.json_encode($asked);", admin=admin).split("[질의]")[1])
    db = sqlite3.connect(":memory:")
    db.execute("create table board (bo_table, bo_subject, gr_id, bo_order int, bo_list_level int, bo_device, bo_use_cert)")
    db.execute("create table grp (gr_id, gr_order int, gr_use_access int)")
    db.executemany("insert into grp values (?, ?, ?)", [("open", 1, 0), ("club", 2, 1)])
    db.executemany("insert into board values (?, '', ?, ?, 1, 'both', ?)", [("free", "open", 1, ""), ("adult", "open", 2, "adult"), ("clubroom", "club", 3, "")])

    assert [row[0] for row in db.execute(next(q for q in asked if "bo_list_level" in q))] == boards


def test_the_footer_works_without_the_theme_header(render):
    assert "<footer" in render("include 'tail.php';", community=False, settings={"use_shop": False})


@pytest.mark.parametrize("site, loaded", [
    ({"member": True}, True), ({"member": False}, False),
    ({"member": False, "script": "/shop/orderinquiryview.php"}, True),  # 손님도 주문번호로 여는 화면
])
def test_styles_for_members_are_loaded_only_where_needed(render, site, loaded):
    # 코어의 alert() 처럼 함수 안에서 읽어도 로그인한 것을 알아야 한다
    html = render(code="$sheets = array(); (function () { include 'inc/theme.head.php'; })(); echo implode($sheets);", **site)

    assert ("gt.member.css" in html) is loaded


def test_steps_people_contact_and_place(render):
    pages = {"visit": ("순서", '<p>앞글</p><ol style="x"><li><strong>예약</strong> 전화 <em>5분</em></li></ol><h3>준비물</h3><ul><li>신분증</li></ul>'),
             "team": ("사람들", "<h3><em>원장</em> 김</h3><p><img src='/k.jpg' alt=''></p><p>한마디</p><h3>이</h3><p>글</p>"),
             "ask": ("문의", "<p>앞글</p><h3>적어 주세요</h3><p>이름</p>"), "map": ("길", "<p><img src='/m.png' alt='지도'></p><h3>주소</h3><p>3층</p>")}
    shapes = {"visit": "steps", "team": "people", "ask": "contact", "map": "place"}
    html = home(render, shapes, {"company": {"전화": "02-000-0000"}}, pages=pages)

    assert '<ol class="gt-reveal-group"><li><strong>예약' in html and '<div class="gt-note gt-reveal"><h3>준비물' in html
    assert "<h3><em>원장</em> 김</h3><p>한마디</p>" in html and html.count("no-photo") == 1
    assert "/bbs/login.php?url=%2Fbbs%2Fqawrite.php" in html and 'href="tel:020000000"' in html
    assert "has-map" in html and 'alt="지도"' in html
    assert 'href="/bbs/qawrite.php"' in home(render, shapes, pages=pages, member=True)


def test_an_installed_shop_can_be_left_unused(render):
    shown, hidden = render(settings={"use_shop": True}), render(settings={"use_shop": False})

    assert "/shop/cart.php" in shown and "/shop/" not in hidden
    assert render("chdir('shop'); include 'index.php';", settings={"use_shop": False}) == "[이동 http://site.test/]"
    # 커뮤니티를 끈 채로 쇼핑몰도 안 쓰면 두 첫 화면이 서로에게 보내며 끝없이 돈다
    assert "gt-boards" in render(settings={"use_shop": False}, community=False)


def test_the_wanted_action_is_offered_everywhere_but_on_forms(render):
    settings = {"action": {"name": "예약 <하기>", "url": "#ask"}, "company": {"전화": "02-000-0000"}, "use_shop": False}
    html = render(settings=settings)

    assert html.count('href="http://site.test/#ask"') == 2 and "예약 &lt;하기&gt;" in html and html.count("tel:020000000") >= 2
    assert '<div class="gt-bar">' in html and "gt-bar" not in render(settings=settings, script="/bbs/write.php")
    assert "gt-bar" not in render() and "gt-header__cta" not in render() and "gt-header__tel" not in render()


LOGIN = "include 'inc/login.head.php'; echo '[로그인]'; include 'inc/login.tail.php';"


def test_login_screens_are_wrapped_and_others_are_not(render):
    html = render(LOGIN, script="/bbs/login.php")
    assert html.index("<header") < html.index("<main") < html.index("[로그인]") < html.index("</main>") < html.index("<footer")
    assert render(LOGIN, script="/bbs/memo.php") == "[로그인]"
    # 알림 화면은 함수 안에서 열려 사이트의 변수가 없다. 두르려 하면 PHP 경고가 난다
    assert render("alert_page();", script="/bbs/member_confirm.php") == "[알림]"
    # 코어는 ?gt_scope=1 을 전역 변수로 푼다
    assert render("$gt_scope = '1'; alert_page();", script="/bbs/member_confirm.php") == "[알림]"


def test_more_footer_pages_only_when_they_exist(render):
    html = render(settings={"footer_pages": ["fee", "gone"]}, pages={"fee": ("비급여 <안내>", "<p>글</p>")})

    assert 'href="/content/fee">비급여 &lt;안내&gt;</a>' in html and "gone" not in html


ROWS = "<table><tbody><tr><th>{0}</th><td>{1}</td></tr><tr><th>관리</th><td>한 해에 한 번</td></tr></tbody></table>"


def test_products_are_compared_row_by_row(render):
    body = ("<h2>대표 제품</h2><p>앞글</p><h3>큰 것</h3><p><img src='/a.svg' alt='큰 것 그림'></p><p>설명</p>" + ROWS.format("크기", "1,200mm")
            + "<h3>작은 것</h3><p>설명 둘</p><table><tr><th>크기</th><td>300mm</td></tr></table>")
    html = home(render, {"goods": "compare"}, pages={"goods": ("제품", body)})

    assert html.count("<article") == 2 and "--gt-rows:2" in html  # 표의 줄이 가장 많은 제품에 맞춘다
    assert "<dt>크기</dt><dd>1,200mm</dd>" in html and "<table" not in html
    assert 'alt="큰 것 그림"' in html and html.count("gt-compare__pic") == 2  # 사진이 하나라도 있으면 자리를 맞춘다
    assert "gt-compare__pic" not in home(render, {"goods": "compare"}, pages={"goods": ("제품", "<h3>가</h3><p>글</p>")})
    assert 'id="goods"' not in home(render, {"goods": "compare"}, pages={"goods": ("제품", "<p>글뿐</p>")})


def test_company_numbers_and_history(render):
    body = "<h2>함께 만듭니다</h2><p>앞글</p>" + ROWS.format("납품한 곳", "1,200<em>곳</em>") + "<h3>걸어온 길</h3>" + ROWS.format("2020년", "<strong>공장 이전</strong>")
    html = home(render, {"about": "facts"}, pages={"about": ("회사", body)})

    assert html.count("<dl") == 2 and "<table" not in html
    assert "<dt>납품한 곳</dt><dd>1,200<em>곳</em></dd>" in html
    assert re.search(r"<h3[^>]*>걸어온 길</h3>.*<dt>2020년</dt><dd><strong>공장 이전</strong></dd>", html, re.S)
    assert "<dl" not in home(render, {"about": "facts"}, pages={"about": ("회사", "<p>글뿐</p>")})


def test_papers_open_at_full_size(render):
    body = "<h3>품질 인증</h3><p><img src='/iso.jpg' alt=''></p><p>번호 1</p><h3>준비 중</h3><p>곧 올립니다</p>"
    html = home(render, {"papers": "certs"}, pages={"papers": ("인증", body)})

    assert re.search(r'<a href="/iso\.jpg"[^>]*>.*?품질 인증 크게 보기', html) and html.count("/iso.jpg") == 2
    assert "<h3>준비 중</h3><p>곧 올립니다</p>" in html
    assert 'id="papers"' not in home(render, {"papers": "certs"}, pages={"papers": ("인증", "<p>글뿐</p>")})


def test_cases_come_from_a_board_and_are_never_called_a_missing_page(render):
    settings = {"photo_board": "photo", "home": {"cases": {"name": "납품 사례", "text": ""}}}
    code = "function gt_fake() {} include 'index.php';"
    html = home(render, {"work": "cases", "gone": "certs"}, settings, admin="super", code=code)

    assert "theme/gt_case:photo" in html and ">납품 사례</h2>" in html
    assert "(gone)" in html
    assert 'id="work"' not in home(render, {"work": "cases"})  # 게시판을 정하지 않았으면 제목도 나오지 않는다


def test_a_secret_case_shows_neither_its_picture_nor_its_words(render):
    code = r"""include 'inc/gt.home.php'; include 'inc/gt.site.php'; $bo_table = 'photo'; $bo_subject = '사례';
        $post = array('wr_id' => 1, 'subject' => '제목', 'wr_datetime' => '2026-01-05 10:00:00', 'ca_name' => '', 'icon_secret' => '', 'wr_option' => 'html1', 'wr_content' => '<p>첫 줄</p><p>둘째 &amp; 줄</p>');
        $list = array($post, array('wr_id' => 2, 'icon_secret' => '<i></i>', 'wr_content' => '숨길 내용') + $post); include 'skin/latest/gt_case/latest.skin.php';
        $list = array_reverse($list); echo '[뒤집음]'; include 'skin/latest/gt_case/latest.skin.php';
        echo gt_excerpt(array('wr_option' => '', 'wr_content' => 'A<5 이고 B') + $post, 50);
        $list = array(); echo '[빔]'; include 'skin/latest/gt_case/latest.skin.php';"""
    html = render(code)

    assert "/thumb/1.jpg" in html and "첫 줄 둘째 &amp; 줄" in html
    assert "/thumb/2.jpg" not in html and "숨길 내용" not in html and "비밀글" in html
    assert html.endswith("A&lt;5 이고 B[빔]")  # HTML 을 쓰지 않은 글의 < 는 글자다


def test_the_sample_folder_can_be_named_in_a_real_page(render):
    pages = {"service": ("하는 일", "<p><img src='{sample}/a.svg' alt=''></p>"), "story": ("이야기", "<p><img src='{sample}/b.svg' alt=''></p>")}
    html = home(render, {"service": "list", "story": "page"}, pages=pages)

    assert "/theme/sample/a.svg" in html and "/theme/sample/b.svg" in html and "{sample}" not in html


def test_the_small_title_can_be_turned_off(render):
    pages = {"hero": ("큰 그림", "<h2>큰 글</h2>"), "service": ("하는 일", "<h2>제목</h2><p>글</p>"), "story": ("이야기", "<h2>제목</h2><p>글</p>")}
    sections = {"hero": "hero", "service": "list", "story": "page"}
    shown, hidden = home(render, sections, pages=pages), home(render, sections, {"hide_kicker": True}, pages=pages)

    assert all(name in shown for name in ("하는 일", "이야기", "큰 그림"))
    assert "하는 일" not in hidden and "이야기" not in hidden and "큰 그림" in hidden  # 큰 그림 위의 작은 글은 시안의 글이다


ASK = {"contact_board": "notice"}


@pytest.mark.parametrize("board, open_to_all", [({"secret": 2, "write": 1}, True), ({"secret": 1, "write": 1}, False), ({"secret": 2, "write": 2}, False), ({"secret": 2, "write": 1, "list": 2}, False)])
def test_visitors_can_ask_only_on_a_board_that_always_hides_the_post(render, board, open_to_all):
    pages = {"ask": ("문의", "<p>앞글</p>")}
    html, admin = (home(render, {"ask": "contact"}, ASK, pages=pages, board=board, admin=who) for who in ("", "super"))

    assert ('href="/bbs/write.php?bo_table=notice"' in html) == open_to_all
    assert ("1:1 문의 남기기" in html) != open_to_all and ("1:1 문의 남기기" in admin) != open_to_all  # 관리자에게도 손님과 같은 단추를 보인다
    assert "contact_board" not in html and ("contact_board" in admin) != open_to_all


def test_the_sample_menu_is_read_only_in_the_preview(render):
    (render.folder / "sample").mkdir()
    (render.folder / "sample/menu.txt").write_text("\ufeff제품 | #goods\r\n  큰 것 | /content/big\r\n\r\n문의\n", encoding="utf-8", newline="")

    assert "제품" not in home(render, {})
    items = json.loads(render("echo json_encode(gt_sample_menu(file_get_contents('sample/menu.txt')));"))
    assert [(item["name"], item["url"]) for item in items] == [("제품", "http://site.test/#goods"), ("문의", "#")]
    assert [child["name"] for child in items[0]["children"]] == ["큰 것"]


def test_menu_names_survive_letters_that_hold_a_line_break_byte(render):
    # 「업」의 마지막 바이트(0x85)를 줄바꿈으로 읽어 「창업 안내」가 두 줄로 잘렸다. 첫 화면이 멈춘 테마도 있었다
    items = json.loads(render("echo json_encode(gt_sample_menu('창업 안내 | #start\n  기업 소개 | #about\r\n사업 | #biz'));"))
    assert [(item["name"], [child["name"] for child in item["children"]]) for item in items] == [("창업 안내", ["기업 소개"]), ("사업", [])]


def test_cells_carry_the_name_of_their_column(render):
    table = "<table><thead><tr><th>검사</th><th>언제</th><th>기록</th></tr></thead><tbody><tr><th>재질</th><td>처음</td><td>증명서</td></tr></tbody></table>"
    html = home(render, {"visit": "steps"}, pages={"visit": ("순서", "<ol><li>하나</li></ol><h3>검사</h3>" + table)})

    assert '<th>재질</th><td data-label="언제">처음</td><td data-label="기록">증명서</td>' in html


def test_a_table_with_merged_cells_is_left_as_a_table(render):
    table = "<table><thead><tr><th>구분</th><th>항목</th><th>값</th></tr></thead><tbody><tr><th rowspan='2'>가</th><td>나</td><td>1</td></tr><tr><td>다</td><td>2</td></tr></tbody></table>"

    assert "data-label" not in home(render, {"visit": "steps"}, pages={"visit": ("순서", "<ol><li>하나</li></ol><h3>표</h3>" + table)})


def test_a_long_table_can_be_read_cell_by_cell(render):
    table = ("<table><thead><tr><th>사진</th><th>이름</th><th>전화</th></tr></thead><tbody>"
             '<tr><td><img src="/a.jpg" alt="김밥" width="400" height="300"></td><td>참치김밥 <em>새 메뉴</em></td><td><a href="tel:021234567">02-123-4567</a></td></tr>'
             "<tr><td></td><td>라면</td></tr><tr><td> </td><td>&nbsp;</td><td></td></tr><tr><td></td><td><em>계절 메뉴</em></td></tr></tbody></table>")
    code = """include_once 'inc/gt.home.php'; include_once 'inc/gt.site.php'; $doc = gt_doc('menu'); $rows = gt_table_cells($doc['items'][0]['raw']);
        echo json_encode(array($doc['items'][0]['url'], $doc['items'][1]['url'], $rows, gt_table_cell($rows[1], 2), gt_table_cell($rows[1], 2, 'img')));"""
    url, no_url, rows, missing, no_image = json.loads(render(code, pages={"menu": ("메뉴", '<h3><a href="/board/menu">김밥</a></h3>' + table + "<h3>국수</h3><p>글</p>")}))

    assert (url, no_url) == ("/board/menu", "")
    assert len(rows) == 3 and rows[2][1]["note"] == "계절 메뉴"  # 표 머리와 빈 줄만 빠진다. 이름을 통째로 기울여도 남는다
    photo, name, phone = rows[0]
    assert photo["img"] == {"src": "/a.jpg", "alt": "김밥", "width": 400, "height": 300}
    assert (name["text"], name["note"]) == ("참치김밥", "새 메뉴") and "<em>" in name["html"]
    assert (phone["text"], phone["url"]) == ("02-123-4567", "tel:021234567")
    assert (missing, no_image) == ("", None)
