"""쇼핑몰이 아닌 첫 화면과 로그인 화면의 머리·꼬리를 코어 흉내 위에서 그려 본다. PHP 가 없는 곳에서는 건너뛴다."""
import json
import re
import shutil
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
$is_member = $site['member']; $is_admin = $site['admin']; $member = array('mb_level' => 1, 'mb_nick' => '김'); $urlencode = '';
$_SERVER['SCRIPT_NAME'] = $site['script'];
function get_content_db($id) { global $site; return isset($site['pages'][$id]) ? array('co_id' => $id, 'co_html' => 1, 'co_subject' => $site['pages'][$id][0], 'co_content' => $site['pages'][$id][1]) : array(); }
function conv_content($t, $html, $filter = true) { return preg_replace('#<script.*?</script>#s', '', $t); }
function get_board_db($t) { return in_array($t, array('notice', 'photo', 'adult', 'club'), true) ? array('bo_table' => $t, 'bo_list_level' => 1, 'bo_read_level' => $t === 'photo' && !empty($GLOBALS['site']['closed']) ? 2 : 1, 'bo_device' => 'both', 'gr_id' => $t, 'bo_use_cert' => $t === 'adult' ? 'adult' : '') : array(); }
function get_group($id) { return array('gr_id' => $id, 'gr_use_access' => $id === 'club' ? 1 : 0); }
function latest($skin, $table, $rows, $len) { return '<b>'.$skin.':'.$table.'</b>'; }
function get_pretty_url($a, $b = '') { return '/'.$a.'/'.$b; } function get_text($t) { return htmlspecialchars($t, ENT_QUOTES); }
function clean_xss_tags($t) { return $t; } function correct_goto_url($u) { return $u; } function get_menu_db() { return array(array('me_name' => '소개', 'me_link' => '/about', 'me_target' => 'self')); }
function get_boxcart_datas_count() { return 0; } function add_stylesheet() {} function add_javascript() {}
function sql_query($q) { return null; } function sql_fetch_array($r) { return null; } function sql_fetch($q) { return null; } function sql_real_escape_string($t) { return $t; }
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
    for name in ("latest", "outlogin", "poll", "visit", "connect", "popular"):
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


def test_the_footer_works_without_the_theme_header(render):
    assert "<footer" in render("include 'tail.php';", community=False, settings={"use_shop": False})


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
