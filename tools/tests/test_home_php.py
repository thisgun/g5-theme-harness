"""틀의 PHP 를 코어 흉내 위에서 그려 본다. PHP 가 없는 곳에서는 건너뛴다."""
import shutil
import subprocess

import pytest
from conftest import FRAME

PHP = shutil.which("php")
# 코어에서 틀이 부르는 것만 흉내 낸다. G5_SHOP_SKIN_PATH 는 새로 설치한 사이트처럼 테마 밖을 가리킨다
CORE = r"""<?php
error_reporting(E_ALL); ini_set('display_errors', '1');
define('_GNUBOARD_', true); define('G5_THEME_PATH', __DIR__); define('G5_THEME_SHOP_PATH', __DIR__.'/shop');
define('G5_SHOP_SKIN_PATH', __DIR__.'/nowhere'); define('G5_DATA_PATH', __DIR__.'/data'); define('G5_DATA_URL', '/data');
define('G5_SHOP_URL', '/shop'); define('G5_TIME_YMDHIS', '2026-01-01 00:00:00'); define('G5_USE_SHOP', true);
$g5 = array('g5_shop_banner_table' => 'banner'); $config = array('cf_title' => '가게 & 집');
$default = array('de_type1_list_use' => 1, 'de_type2_list_use' => 1);
$banners = json_decode(getenv('BANNERS'), true);
function sql_real_escape_string($t) { return addslashes($t); }
function sql_query($q) { global $banners; return new ArrayObject(array('rows' => $banners)); }
function sql_fetch_array($r) { $rows = $r['rows']; $row = array_shift($rows); $r['rows'] = $rows; return $row; }
function get_text($t) { return htmlspecialchars($t, ENT_QUOTES); }
function shop_type_url($t) { return '/shop/type-'.$t; } function shop_item_url($id) { return '/shop/'.$id; }
function get_price($row) { return $row['it_price']; } function is_soldout() { return false; }
function display_price($p) { return number_format($p).'원'; } function get_it_image() { return '<img alt="">'; }
class item_list {
    public $img_width = 1, $img_height = 1, $view_it_basic = true; private $skin, $type;
    function __construct($skin) { $this->skin = $skin; } function set_type($t) { $this->type = $t; } function set_view() {}
    function run() {
        if (!is_file($this->skin)) return $this->skin.' 파일을 찾을 수 없습니다.';
        $list = $this->type === 1 ? array(array('it_id' => 'a1', 'it_name' => '의자', 'it_basic' => 'A &amp; B', 'it_price' => 900, 'it_cust_price' => 1000, 'it_tel_inq' => 0)) : array();
        ob_start(); include $this->skin; return ob_get_clean();
    }
}
"""
GIF = bytes.fromhex("47494638396101000100800000000000ffffff21f90401000000002c00000000010001000002024401003b")
BANNER = {"bn_id": 7, "bn_url": "http://", "bn_alt": "새 의자", "bn_time": "2026-01-01 00:00:00", "bn_new_win": 0}


@pytest.fixture
def render(tmp_path):
    if not PHP:
        pytest.skip("PHP 가 없습니다")
    shutil.copytree(FRAME, tmp_path, dirs_exist_ok=True)
    (tmp_path / "core.php").write_text(CORE, encoding="utf-8")
    (tmp_path / "shop/_common.php").write_text("<?php include_once dirname(__DIR__).'/core.php';", encoding="utf-8")
    (tmp_path / "shop/shop.head.php").write_text("<?php echo defined('GT_HERO') ? '[머리: 투명]' : '[머리: 바탕]';", encoding="utf-8")
    (tmp_path / "shop/shop.tail.php").write_text("<?php echo '[꼬리]';", encoding="utf-8")
    (tmp_path / "data/banner").mkdir(parents=True)
    (tmp_path / "data/banner/7").write_bytes(GIF)

    def run(file, banners="[]"):
        # env 를 통째로 바꾸면 Windows 에서 PHP 가 뜨지 않을 수 있어 스크립트로 넣는다
        code = f"putenv('BANNERS='.{banners!r}); chdir({(tmp_path / 'shop').as_posix()!r}); include {file!r};"
        done = subprocess.run([PHP, "-n", "-r", code], capture_output=True, text=True, encoding="utf-8")
        assert done.returncode == 0, done.stdout + done.stderr
        assert "Warning" not in done.stdout and "Deprecated" not in done.stdout, done.stdout
        return done.stdout

    run.folder = tmp_path
    return run


def test_shop_home_works_on_a_fresh_install_that_points_at_the_core_skin(render):
    html = render("index.php")

    assert "찾을 수 없습니다" not in html and str(render.folder.as_posix()) not in html
    assert "의자" in html and "10%" in html
    assert "A &amp; B" in html and "&amp;amp;" not in html
    assert html.count("<section") == 1  # 상품이 없는 구역은 제목째 빠진다
    assert "[머리: 바탕]" in html  # 배너가 없으면 머리가 투명해지지 않는다


def test_a_banner_makes_the_header_clear(render):
    import json

    html = render("index.php", json.dumps([BANNER, {**BANNER, "bn_id": 8}]))  # 8 은 그림 파일이 없다

    assert "[머리: 투명]" in html and html.index("[머리") < html.index("gt-hero")
    assert html.count("gt-hero__slide") == 1 and 'alt="새 의자"' in html


def test_an_image_logo_keeps_its_name_whichever_picture_is_hidden(render):
    (render.folder / "shop/logo.php").write_text("""<?php include '_common.php'; include '../inc/gt.lib.php';
      $gt_config['logo_type'] = 'image'; $gt_config['logo_light'] = '/a.svg'; echo gt_logo();""", encoding="utf-8")

    html = render("logo.php")

    assert '<span class="gt-sr">가게 &amp; 집</span>' in html and html.count('alt=""') == 2
