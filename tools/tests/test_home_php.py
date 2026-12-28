"""틀의 PHP 를 코어 흉내 위에서 그려 본다. PHP 가 없는 곳에서는 건너뛴다."""
import json
import re
import shutil
import sqlite3
import subprocess

import pytest
from conftest import FRAME

PHP = shutil.which("php")
# 코어에서 틀이 부르는 것만 흉내 낸다. G5_SHOP_SKIN_PATH 는 새로 설치한 사이트처럼 테마 밖을 가리킨다.
# 자료는 시험이 $site 로 준다. SQL 은 풀지 않고, 어느 표에서 무엇을 묻는지만 보고 답한다
CORE = r"""<?php
error_reporting(E_ALL); ini_set('display_errors', '1');
define('_GNUBOARD_', true); define('G5_THEME_PATH', __DIR__); define('G5_THEME_URL', '/theme'); define('G5_THEME_SHOP_PATH', __DIR__.'/shop');
define('G5_SHOP_SKIN_PATH', __DIR__.'/nowhere'); define('G5_DATA_PATH', __DIR__.'/data'); define('G5_DATA_URL', '/data');
define('G5_SHOP_URL', '/shop'); define('G5_BBS_URL', '/bbs'); define('G5_TIME_YMDHIS', '2026-01-01 00:00:00'); define('G5_TIME_YMD', '2026-01-01');
define('G5_USE_SHOP', true); define('G5_THEME_CSS_URL', '/css'); define('G5_THEME_JS_URL', '/js');
$site = json_decode(file_get_contents(__DIR__.'/site.json'), true);
$g5 = array('g5_shop_banner_table' => 'banner', 'g5_shop_category_table' => 'category', 'g5_shop_item_table' => 'item',
    'g5_shop_coupon_zone_table' => 'coupon', 'g5_shop_item_use_table' => 'review');
$config = $site['config'] + array('cf_title' => '가게 & 집', 'cf_register_point' => 0, 'cf_use_point' => 0);
$default = $site['default'] + array('de_type1_list_use' => 1, 'de_type2_list_use' => 1, 'de_type3_list_use' => 1, 'de_type4_list_use' => 1, 'de_type5_list_use' => 1,
    'de_send_cost_case' => '', 'de_send_cost_limit' => '', 'de_send_cost_list' => '');
$is_member = !empty($site['member']); $member = array('mb_id' => $is_member ? 'kim' : '');
$queries = array();
register_shutdown_function(function () { global $queries; file_put_contents(__DIR__.'/queries.json', json_encode($queries)); });
function items_of($q) {
    global $site;
    preg_match("/it_type(\\d) = '1'/", $q, $type); preg_match("/ca_id like '(\\w+)%'/", $q, $category); preg_match('/limit (\\d+)/', $q, $limit);
    $picked = preg_match('/it_id in \\(([^)]*)\\)/', $q, $ids) ? $ids[1] : null;
    $rows = array_filter($site['items'], function ($row) use ($q, $type, $category, $picked) {
        return ($picked === null || strpos($picked, "'".$row['it_id']."'") !== false) && (!$type || $row['type'] == $type[1]) && (!$category || strpos($row['ca_id'], $category[1]) === 0)
            && (strpos($q, 'it_use_cnt > 0') === false || $row['it_use_cnt'] > 0)
            && (strpos($q, 'it_cust_price > it_price') === false || $row['it_cust_price'] > $row['it_price']);
    });
    return array_slice(array_values($rows), 0, $limit ? $limit[1] : null);
}
function rows_of($q) {
    global $site, $queries;
    $queries[] = $q;
    if (strpos($q, 'from banner') !== false) return $site['banners'];
    if (strpos($q, 'from coupon') !== false) return $site['coupons'];
    if (strpos($q, 'from review') !== false) return strpos($q, 'avg(') !== false ? array(array('cnt' => count($site['reviews']), 'score' => 4.25)) : $site['reviews'];
    if (strpos($q, 'ca_name from category') !== false) return array(array('ca_id' => '10', 'ca_name' => '가구'), array('ca_id' => '20', 'ca_name' => '조명'));
    if (strpos($q, 'it_sc_type') !== false) return array(array('cnt' => $site['own_shipping']));
    if (strpos($q, 'ca_root') !== false) {
        $counts = array_count_values(array_map(function ($row) { return substr($row['ca_id'], 0, 2); }, items_of(preg_replace('/limit .*/', '', $q))));
        return array_map(function ($root) use ($counts) { return array('ca_root' => (string) $root, 'cnt' => $counts[$root]); }, array_keys(array_filter($counts, function ($n) { return $n >= 4; })));
    }
    if (strpos($q, 'count(*)') !== false) return array(array('cnt' => count(items_of($q))));
    if (strpos($q, 'from item') !== false) return items_of($q);
    throw new Exception('시험이 모르는 질의: '.$q);
}
function sql_real_escape_string($t) { return addslashes($t); }
function sql_query($q) { return new ArrayObject(array('rows' => rows_of($q))); }
function sql_fetch_array($r) { $rows = $r['rows']; $row = array_shift($rows); $r['rows'] = $rows; return $row; }
function sql_fetch($q) { $rows = rows_of($q); return $rows ? $rows[0] : null; }
function add_stylesheet() {} function add_javascript() {}
function get_content_db($id) { global $site; return isset($site['pages'][$id]) ? $site['pages'][$id] + array('co_id' => $id, 'co_html' => 1) : array(); }
function conv_content($t, $html, $filter = true) { return $filter ? preg_replace('#<script.*?</script>#s', '', $t) : $t; }
function get_text($t) { return htmlspecialchars($t, ENT_QUOTES); }
function get_shop_category_array() { return array('10' => array('text' => array('ca_id' => '10', 'ca_name' => '가구', 'url' => '/shop/list-10')), '20' => array('text' => array('ca_id' => '20', 'ca_name' => '조명', 'url' => '/shop/list-20'))); }
function shop_type_url($t) { return '/shop/type-'.$t; } function shop_item_url($id) { return '/shop/'.$id; }
function get_price($row) { return $row['it_price']; } function is_soldout($id) { return strpos($id, 'sold') !== false; }
function is_coupon_downloaded($mb_id, $cz_id) { return $mb_id === 'kim' && $cz_id == 1; }
function display_price($p, $tel = 0) { return $tel ? '전화문의' : number_format($p).'원'; }
function get_it_image($id, $w, $h, $a, $b, $alt) { return '<img src="/item/'.$id.'-'.$w.'" alt="'.$alt.'">'; }
function get_itemuselist_thumbnail($id, $html, $w, $h) { return '<img src="/item/'.$id.'" alt="">'; }
if (!function_exists('mb_strlen')) { function mb_strlen($t) { return iconv_strlen($t, 'UTF-8'); } function mb_substr($t, $from, $n) { return iconv_substr($t, $from, $n, 'UTF-8'); } }
class item_list {
    public $img_width, $img_height, $css = ''; private $skin, $query;
    function __construct($skin, $mod, $row, $w, $h) { $this->skin = $skin; $this->img_width = $w; $this->img_height = $h; }
    function set_query($q) { $this->query = $q; } function set_css($css) { $this->css = $css; }
    function run() {
        if (!is_file($this->skin)) return $this->skin.' 파일을 찾을 수 없습니다.';
        $list = rows_of($this->query);
        ob_start(); include $this->skin; return ob_get_clean();
    }
}
"""
GIF = bytes.fromhex("47494638396101000100800000000000ffffff21f90401000000002c00000000010001000002024401003b")
BANNER = {"bn_id": 7, "bn_url": "http://", "bn_alt": "새 의자", "bn_time": "2026-01-01 00:00:00", "bn_new_win": 0}
EMPTY = {"config": {}, "default": {}, "banners": [], "coupons": [], "items": [], "reviews": [], "own_shipping": 0, "pages": {}}


def item(number, kind, **more):
    return {"it_id": f"{kind}-{number}", "type": kind, "ca_id": "1010", "it_name": f"상품 {number}", "it_basic": "", "it_price": 900, "it_cust_price": 0,
            "it_tel_inq": 0, "it_use_cnt": 0, "it_use_avg": "0.0", "it_img1": "", **more}


@pytest.fixture
def render(tmp_path):
    if not PHP:
        pytest.skip("PHP 가 없습니다")
    shutil.copytree(FRAME, tmp_path, dirs_exist_ok=True)
    (tmp_path / "core.php").write_text(CORE, encoding="utf-8")
    (tmp_path / "shop/_common.php").write_text("<?php include_once dirname(__DIR__).'/core.php';", encoding="utf-8")
    (tmp_path / "shop/shop.head.php").write_text("<?php echo defined('GT_HERO') ? '[머리: 투명]' : '[머리: 바탕]';", encoding="utf-8")
    (tmp_path / "shop/shop.tail.php").write_text("<?php echo '[꼬리]';", encoding="utf-8")
    for path in ("banner/7", "coupon/a.gif"):
        (tmp_path / "data" / path).parent.mkdir(parents=True)
        (tmp_path / "data" / path).write_bytes(GIF)

    def run(file="index.php", **site):
        (tmp_path / "site.json").write_text(json.dumps(EMPTY | site), encoding="utf-8")
        code = f"chdir({(tmp_path / 'shop').as_posix()!r}); include {file!r};"
        # -n(설정 없이)을 쓰지 않는다. 리눅스에서는 dom 과 iconv 가 설정으로 불러오는 확장이라 사라진다
        done = subprocess.run([PHP, "-r", code], capture_output=True, text=True, encoding="utf-8")
        assert done.returncode == 0, done.stdout + done.stderr
        assert "Warning" not in done.stdout and "Deprecated" not in done.stdout, done.stdout
        return done.stdout

    run.folder = tmp_path
    run.queries = lambda: json.loads((tmp_path / "queries.json").read_text(encoding="utf-8"))
    return run


def test_an_empty_shop_has_no_empty_sections(render):
    html = render()

    assert "<section" not in html and "gt-quick" not in html
    assert "[머리: 바탕]" in html  # 배너가 없으면 머리가 투명해지지 않는다


def test_shop_home_works_on_a_fresh_install_that_points_at_the_core_skin(render):
    html = render(items=[item(1, 4, it_name="의자", it_basic="A &amp; B", it_cust_price=1000), item("x", 4, it_tel_inq=1)])

    assert "찾을 수 없습니다" not in html and render.folder.as_posix() not in html
    assert "의자" in html and "10%" in html and "&amp;amp;" not in html
    assert html.count("<section") == 1  # 상품이 없는 구역은 제목째 빠진다
    assert html.count('class="btn_cart') == 1  # 전화 문의 상품은 담을 수 없다


def test_ranks_only_when_there_are_enough_reviews(render):
    few = render(items=[item(n, 4, it_use_cnt=1 if n < 4 else 0) for n in range(8)])
    many = render(items=[item(n, 4, it_use_cnt=9 - n, ca_id="1010" if n < 4 else "2010") for n in range(8)])

    assert "gt-card__rank" not in few and '<h2 id="gt-best">인기상품</h2>' in few
    assert "gt-card__rank" in many and "gt-card--big" in many and "후기가 많은" in many
    assert re.findall(r'role="tab" [^>]*>([^<]+)<', many) == ["전체", "가구", "조명"]


def test_the_sale_section_holds_only_items_with_a_lower_price(render):
    assert 'id="gt-sale"' not in render(items=[item(1, 5), item(2, 5, it_cust_price=800)])
    assert 'id="gt-sale"' in render(items=[item(1, 5, it_cust_price=1800)])
    # 옵션이 모두 품절이면 코어의 is_soldout() 만 안다. 그런 상품 대신 다음 상품이 나온다
    html = render(items=[item("sold", 5, it_cust_price=1900), *[item(n, 5, it_cust_price=1800) for n in range(3)]])
    assert "품절" not in html.split('id="gt-sale"')[1].split("</section>")[0] and html.count("/shop/5-") == 3


def test_a_banner_without_copy_is_shown_whole(render):
    html = render(banners=[BANNER, {**BANNER, "bn_id": 8}])  # 8 은 그림 파일이 없다

    assert html.count('class="gt-hero__slide') == 1 and 'alt="새 의자"' in html
    assert "is-plain" in html and "[머리: 바탕]" in html  # 글까지 그려 넣은 그림은 머리로 가리지 않는다


def test_banner_copy_comes_from_the_alternative_text(render):
    html = render(banners=[{**BANNER, "bn_alt": "가을 <준비> | 새 의자가 왔어요", "bn_url": "/shop/1"}])

    assert "is-plain" not in html and 'alt=""' in html
    assert "[머리: 투명]" in html and html.index("[머리") < html.index("gt-hero")
    assert "<strong>새 의자가 왔어요</strong>" in html and "가을 &lt;준비&gt;" in html and "gt-hero__desc" not in html
    assert 'aria-label="배너 1 자세히 보기"' in render(banners=[{**BANNER, "bn_alt": "", "bn_url": "/shop/1"}])


def test_benefits_say_only_what_the_shop_gives(render):
    # 쿠폰존은 그림이 없는 쿠폰을 보여 주지 않는다
    coupons = [{"cz_id": 1, "cz_file": "a.gif"}, {"cz_id": 2, "cz_file": "gone.gif"}, {"cz_id": 3, "cz_file": ""}]
    html = render(coupons=coupons, config={"cf_use_point": 1, "cf_register_point": 1000})
    assert "쿠폰이 1장" in html and "1,000포인트" in html

    shipping = {"de_send_cost_case": "차등", "de_send_cost_limit": "50000", "de_send_cost_list": "3000"}
    assert ">50,000원부터 배송비가 없어요" in render(default=shipping)
    assert "기본 배송 상품은 50,000원부터" in render(default=shipping, own_shipping=2)
    assert "gt-benefit" not in render(coupons=coupons[1:])
    assert "gt-benefit" not in render(coupons=coupons, member=1)  # 이미 받은 쿠폰은 다시 받을 수 없다


@pytest.mark.parametrize("case, limits, costs, expected", [
    ("무료", "", "", 0),
    ("차등", "20000;30000;40000", "4000;3000;2000", 40000),
    ("차등", "20000;30000", "3000;0", 20000),
    ("차등", "50000;30000", "3000;2500", 50000),  # 금액을 섞어 적으면 코어는 먼저 맞는 칸을 쓴다
    ("차등", "50000;30000", "0;3000", 0),
    ("차등", "50,000", "3,000", 50000),
    ("차등", "", "", None),
    ("", "50000", "3000", None),
])
def test_free_shipping_follows_the_core_rule(render, case, limits, costs, expected):
    (render.folder / "shop/free.php").write_text(f"""<?php include '_common.php'; include '../inc/gt.lib.php'; include '../inc/gt.home.php';
      echo json_encode(gt_free_shipping_from('{case}', '{limits}', '{costs}'));""", encoding="utf-8")

    assert json.loads(render("free.php")) == expected


def test_reviews_show_the_text_without_its_markup(render):
    html = render(items=[item(1, 1)], reviews=[{"it_id": "1-1", "it_name": "의자", "is_score": 4, "is_subject": "좋아요", "is_name": "김", "is_time": "2026-01-02 03:04:05",
                                               "is_content": "<p>앉기</p><p>편해요<script>x</script> &amp; 튼튼</p>"}])

    assert "앉기 편해요x &amp; 튼튼" in html and "2026.01.02" in html and "4.3" in html


def test_an_image_logo_keeps_its_name_whichever_picture_is_hidden(render):
    (render.folder / "shop/logo.php").write_text("""<?php include '_common.php'; include '../inc/gt.lib.php';
      $gt_config['logo_type'] = 'image'; $gt_config['logo_light'] = '/a.svg'; echo gt_logo();""", encoding="utf-8")

    html = render("logo.php")

    assert '<span class="gt-sr">가게 &amp; 집</span>' in html and html.count('alt=""') == 2


@pytest.fixture
def database():
    """나오면 안 되는 자료를 섞어 둔 작은 가게. 틀이 보낸 SQL 을 그대로 돌려 본다."""
    base = {"ca_id": "1010", "it_use": 1, "it_price": 900, "it_cust_price": 1000, "it_tel_inq": 0, "it_soldout": 0, "it_use_cnt": 0, "it_use_avg": 0,
            "it_sc_type": 0, "it_order": 0, "it_sum_qty": 0, "it_img1": "", "it_name": "이름", **{f"it_type{n}": 1 for n in range(1, 6)}}
    items = {"good": {"it_use_cnt": 3}, "unused": {"it_use": 0, "it_use_cnt": 9, "it_sum_qty": 9, "it_sc_type": 3}, "closed": {"ca_id": "1020", "it_use_cnt": 9, "it_sum_qty": 9, "it_sc_type": 3},
             "tel": {"it_tel_inq": 1}, "sold": {"it_soldout": 1}, "free": {"it_price": 0}, "same": {"it_cust_price": 900}}
    tables = {
        "item": [{"it_id": key, **base, **more} for key, more in items.items()],
        "category": [{"ca_id": "10", "ca_name": "가구", "ca_use": 1}, {"ca_id": "1010", "ca_name": "의자", "ca_use": 1}, {"ca_id": "1020", "ca_name": "닫음", "ca_use": 0}],
        "coupon": [{"cz_id": n, "cz_type": kind, "cz_start": start, "cz_end": end, "cz_file": "a.gif"} for n, kind, start, end in
                   [(1, 0, "2025-12-01", "2026-02-01"), (2, 0, "2025-01-01", "2025-02-01"), (3, 0, "2026-03-01", "2026-04-01"), (4, 1, "2025-12-01", "2026-02-01")]],
        "review": [{"is_id": n, "it_id": it, "is_confirm": ok, "is_score": score} for n, it, ok, score in [(1, "good", 1, 5), (2, "good", 0, 1), (3, "unused", 1, 1), (4, "closed", 1, 1)]],
    }
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    for name, rows in tables.items():
        columns = ", ".join(f"{key} {'integer' if isinstance(value, int) else 'text'}" for key, value in rows[0].items())
        db.execute(f"create table {name} ({columns})")
        db.executemany(f"insert into {name} values ({', '.join('?' * len(rows[0]))})", [tuple(row.values()) for row in rows])
    yield lambda sql: [dict(row) for row in db.execute(sql.replace("left(ca_id, 2)", "substr(ca_id, 1, 2)"))]
    db.close()


def test_what_visitors_must_not_see_never_reaches_the_home(render, database):
    render(items=[item(n, kind, it_use_cnt=1, it_cust_price=1000) for n in range(5) for kind in range(1, 6)], config={"cf_use_point": 1, "cf_register_point": 10},
           default={"de_send_cost_case": "무료"}, reviews=[{"it_id": "1-1", "it_name": "의자", "is_score": 4, "is_subject": "", "is_name": "", "is_time": "2026-01-02", "is_content": ""}])
    queries = [sql for sql in render.queries() if "from banner" not in sql]
    found = {sql: database(sql) for sql in queries}

    def answers(part):
        picked = [rows for sql, rows in found.items() if part in sql]
        assert picked, part
        return picked

    shown = [row["it_id"] for sql, rows in found.items() if " from item" in sql for row in rows if "it_id" in row]
    assert "good" in shown and not {"unused", "closed"} & set(shown)
    assert all([row["it_id"] for row in rows] == ["good"] for rows in answers("it_price > 0"))  # 할인
    assert answers("it_sc_type") == [[{"cnt": 0}]]
    assert [[row["cz_id"] for row in rows] for rows in answers("from coupon")] == [[1]] * len(answers("from coupon"))
    assert [[row["is_id"] for row in rows] for rows in answers("u.*")] == [[1]]
    assert answers("avg(") == [[{"cnt": 1, "score": 5.0}]]


def test_the_picture_is_not_asked_larger_than_its_source(render):
    (render.folder / "data/item").mkdir()
    (render.folder / "data/item/second.gif").write_bytes(GIF)
    first, second = item(1, 1, it_img1="", it_img2="second.gif"), item(2, 1, it_img1="gone.gif", it_img2="second.gif")

    html = render(items=[first, second])

    assert "/item/1-1-1" in html and "/item/1-2-1" in html  # 원본이 1px 이다. 코어처럼 있는 첫 그림을 본다


def test_the_fourth_part_of_the_banner_text_names_the_button(render):
    banner = {**BANNER, "bn_alt": "12월 원두 | 월요일에 볶은 원두를 / 그 주에 받아 보세요 | 설명 | 원두 <고르기>", "bn_url": "/shop/1"}
    html = render(banners=[banner])

    assert "원두 &lt;고르기&gt;</span>" in html and "자세히 보기</span>" not in html
    assert "<strong>월요일에 볶은 원두를<br><em>그 주에 받아 보세요</em></strong>" in html
    assert "자세히 보기</span>" in render(banners=[{**banner, "bn_alt": "작은 글 | 큰 글 | 설명"}])
    assert "<strong>1/2 크기</strong>" in render(banners=[{**banner, "bn_alt": "작은 글 | 1/2 크기"}])  # 띄어 쓴 / 만 줄을 바꾼다


PAGE = r"""<?php include './_common.php'; include G5_THEME_PATH.'/inc/gt.lib.php'; include G5_THEME_PATH.'/inc/gt.home.php';
$gt_page_id = 'story'; include G5_THEME_PATH.'/inc/home/page.php';"""


def test_a_written_page_becomes_a_home_section(render):
    (render.folder / "shop/page.php").write_text(PAGE, encoding="utf-8")
    body = "<h2 class='x'>한 번에 5kg씩,<br class='y'>한 가지만 &amp; 천천히</h2><p>본문</p><script>alert(1)</script><h2>둘째 제목</h2>"
    story = {"co_subject": "가게 <이야기>", "co_content": body}

    html = render("page.php", pages={"story": story})
    assert re.search(r'<h2 id="gt-page-story">한 번에 5kg씩,<br>한 가지만 &amp; 천천히</h2>', html)
    assert html.count("5kg") == 1 and "<p>본문</p>" in html and "<h2>둘째 제목</h2>" in html and "script" not in html
    assert "가게 &lt;이야기&gt;</p>" in html and "<img" not in html and "has-image" not in html

    (render.folder / "data/content").mkdir()
    (render.folder / "data/content/story_h").write_bytes(GIF)
    assert "has-image" in render("page.php", pages={"story": story}) and 'width="1"' in render("page.php", pages={"story": story})

    plain = render("page.php", pages={"story": {**story, "co_content": "<p>제목이 없는 글</p>"}})
    assert '<h2 id="gt-page-story">가게 &lt;이야기&gt;</h2>' in plain and "gt-kicker" not in plain
    assert render("page.php").strip() == "" == render("page.php", pages={"story": {**story, "co_content": "<p> </p>"}}).strip()


def test_a_written_page_fills_in_the_shop_words_like_the_core(render):
    (render.folder / "shop/page.php").write_text(PAGE, encoding="utf-8")
    page = {"co_subject": "매장", "co_content": "<h2>{{회사명}} 오시는 길</h2><p>{{사업장주소}} / {{대표전화번호}} / {{운영자E-mail}} / {{쇼핑몰명}} / {{없는말}}</p>"}

    html = render("page.php", pages={"story": page}, default={"de_admin_company_name": "나무 & 돌", "de_admin_company_addr": "어느 길 $1", "de_admin_company_tel": "02-000-0000", "de_admin_email": "a@site.test"})

    assert "나무 &amp; 돌 오시는 길</h2>" in html
    assert "<p>어느 길 $1 / 02-000-0000 / a@site.test / 가게 &amp; 집 / {{없는말}}</p>" in html
    assert "<p></p>" in render("page.php", pages={"story": {**page, "co_content": "<h2>길</h2><p>{{팩스번호}}</p>"}})


def test_the_home_order_takes_written_pages(render):
    path = render.folder / "shop/index.php"
    source = path.read_text(encoding="utf-8")
    assert "'talk')" in source
    path.write_text(source.replace("'talk')", "'@story', 'talk')"), encoding="utf-8")

    html = render(pages={"story": {"co_subject": "이야기", "co_content": "<p>본문</p>"}}, items=[item(1, 4)])
    assert html.index("gt-best") < html.index("gt-page-story")


TITLE = r"""<?php include './_common.php'; include G5_THEME_PATH.'/inc/gt.lib.php'; $g5 += json_decode($config['g5'], true); echo gt_page_title();"""


@pytest.mark.parametrize("g5, expected", [
    ({"title": "노트북 스탠드 후기 > 자유게시판", "board_title": "자유게시판"}, "자유게시판"),
    ({"title": "데스크 상품리스트"}, "데스크"),
    ({"title": "주방 &amp; <b>식탁</b> 상품리스트"}, "주방 &amp; 식탁"),
    ({"title": "주문서 작성"}, "주문서 작성"),
])
def test_the_page_title_is_the_name_of_the_place(render, g5, expected):
    (render.folder / "shop/title.php").write_text(TITLE, encoding="utf-8")

    assert render("title.php", config={"g5": json.dumps(g5)}) == expected


def test_items_can_be_picked_without_a_type(render):
    """분류나 조건만으로 고르는 구역. 상품 유형은 1~5 뿐이라 0 을 물으면 질의가 깨진다"""
    (render.folder / "shop/pick.php").write_text("<?php include './_common.php'; include '../inc/gt.lib.php'; include '../inc/gt.home.php'; echo gt_item_cards(array('category' => '10'));", encoding="utf-8")
    html = render("pick.php", items=[item(1, 1), item(2, 3), item(3, 1, ca_id="2010")])

    assert ("상품 1" in html, "상품 2" in html, "상품 3" in html) == (True, True, False)
    assert "it_type0" not in " ".join(render.queries())
