import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
FRAME = ROOT / "assets" / "frame"

# 원본 테마에서 복제 도구가 기대하는 자리만 담은 작은 본보기. 진짜 원본은 저장소에 넣지 않는다
CONFIG = "<?php\nif (!defined('_GNUBOARD_')) exit;\nif(! defined('G5_THEME_DEVICE')) define('G5_THEME_DEVICE', '');\nif(! defined('G5_COMMUNITY_USE')) define('G5_COMMUNITY_USE', true);\n$theme_config = array('set_default_skin' => false, 'cf_member_skin' => 'basic', 'cf_mobile_member_skin' => 'basic', 'qa_mobile_skin' => 'basic', 'de_shop_skin' => 'basic', 'de_shop_mobile_skin' => 'basic');\n"
HEAD_SUB = """<?php
if (!defined('_GNUBOARD_')) exit;
?>
<head>
<?php
if($config['cf_add_meta'])
    echo $config['cf_add_meta'].PHP_EOL;
echo run_replace('head_css_url', '');
?>
<script>
var g5_url       = "";
</script>
<?php
add_javascript('<script src="'.G5_JS_URL.'/jquery-1.12.4.min.js"></script>', 0);
add_javascript('<script src="'.G5_JS_URL.'/common.js"></script>', 0);
add_javascript('<script src="'.G5_JS_URL.'/wrest.js"></script>', 0);
if(!defined('G5_IS_ADMIN'))
    echo $config['cf_add_script'];
?>
</head>
"""
README = """Theme Name: 베이직
Theme URI: http://example.com/
Maker: 만든 이
Maker URI: http://example.com
Version: 3.0.0
Detail: 설명
License: GNU LESSER GENERAL PUBLIC LICENSE Version 2.1
License URI: http://www.gnu.org/licenses/old-licenses/lgpl-2.1.html"""
COMMON = """<?php
define('_GNUBOARD_', true);
define('G5_PATH', __DIR__);
$config = array('cf_theme' => 'basic');
$config['cf_theme'] = 'basic';

if(isset($config['cf_theme']) && trim($config['cf_theme'])) {
    define('G5_THEME_PATH', G5_PATH.'/theme/'.$config['cf_theme']);
}
$line = __LINE__;
"""


@pytest.fixture
def install(tmp_path):
    """작은 그누보드5 설치 폴더"""
    root = tmp_path / "g5"
    files = {
        "common.php": COMMON,
        "index.php": "<?php\ninclude_once('./common.php');\necho $config['cf_theme'].' '.basename(G5_THEME_PATH).' '.$line.' '.basename(__FILE__);\n",
        "shop/_common.php": "<?php\ninclude_once('../common.php');\n",
        "shop/index.php": "<?php\ninclude_once('./_common.php');\necho 'shop '.$config['cf_theme'].' '.$_SERVER['SCRIPT_NAME'];\n",
        "data/dbconfig.php": "<?php\necho 'secret';\n",
        "js/common.js": "var ok = 1;\n",
        "version.php": "<?php\ndefine('G5_GNUBOARD_VER', '5.6.0');\n",
        "theme/basic/theme.config.php": CONFIG,
        "theme/basic/head.sub.php": HEAD_SUB,
        "theme/basic/head.php": "<?php if (!defined('_GNUBOARD_')) exit;\n",
        "theme/basic/tail.sub.php": "<?php if (!defined('_GNUBOARD_')) exit;\nrun_event('tail_sub');\necho html_end();\n",
        "theme/basic/readme.txt": README,
        "theme/basic/css/default.css": "a {color:#3A8AFD}\nb {color:#3a8afd1a}\n",
        "theme/basic/css/mobile.css": "a {}\n",
        "theme/basic/skin/board/basic/list.skin.php": "<?php if (!defined('_GNUBOARD_')) exit;\n",
        "theme/basic/mobile/head.php": "<?php\n",
    }
    for path, text in files.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text, encoding="utf-8", newline="\n")
    return root


@pytest.fixture
def serve(install):
    """install 의 my-theme 을 진짜 PHP 와 라우터로 띄운다. serve(환경 변수) 가 주소를 여는 함수를 돌려준다."""
    from clone_theme import clone
    from preview import HOST, command

    php = shutil.which("php")
    if not php:
        pytest.skip("PHP 가 없습니다")
    clone(install, "my-theme", "내 테마", "")
    servers = []

    def start(**env):
        with socket.socket() as probe:
            probe.bind((HOST, 0))
            port = probe.getsockname()[1]
        servers.append(subprocess.Popen(command(php, install, port), env={**os.environ, "G5_PREVIEW_THEME": "my-theme", **env}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))

        def get(path, headers=None, data=None):
            try:
                with urllib.request.urlopen(urllib.request.Request(f"http://{HOST}:{port}{path}", headers=headers or {}, data=data), timeout=10) as response:
                    return response.status, response.read().decode()
            except urllib.error.HTTPError as error:
                return error.code, error.read().decode()

        get.address = f"http://{HOST}:{port}/"
        for _ in range(100):
            try:
                socket.create_connection((HOST, port), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        return get

    yield start
    for server in servers:
        server.terminate()
        server.wait(10)


@pytest.fixture
def served(install, serve):
    return install, serve()


@pytest.fixture(scope="session")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as play:
        try:
            opened = play.chromium.launch()
        except sync_api.Error as error:
            pytest.skip(f"Chromium 이 없습니다: {str(error).splitlines()[0]}")
        yield opened
        opened.close()
