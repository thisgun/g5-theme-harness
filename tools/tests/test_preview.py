"""진짜 PHP 로 라우터를 돌려 본다. PHP 가 없는 곳에서는 건너뛴다."""
import hashlib
import os
import shutil
import socket
import subprocess
import time
import urllib.error
import urllib.request

import pytest
from clone_theme import clone
from live_theme import LiveThemeError, look_at
from preview import HOST, command, fixed_domain, problem_with

PHP = shutil.which("php")


def free_port():
    with socket.socket() as probe:
        probe.bind((HOST, 0))
        return probe.getsockname()[1]


@pytest.fixture
def served(install):
    if not PHP:
        pytest.skip("PHP 가 없습니다")
    clone(install, "my-theme", "내 테마", "")
    port = free_port()
    server = subprocess.Popen(command(PHP, install, port), env={**os.environ, "G5_PREVIEW_THEME": "my-theme"}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def get(path, headers=None):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"http://{HOST}:{port}{path}", headers=headers or {}), timeout=10) as response:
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
    yield install, get
    server.terminate()
    server.wait(10)


def test_shows_the_new_theme_without_touching_the_core(served):
    install, get = served
    before = hashlib.sha256((install / "common.php").read_bytes()).hexdigest()
    real_line = (install / "common.php").read_text(encoding="utf-8").split("__LINE__")[0].count("\n") + 1

    # 강제로 basic 을 넣는 줄이 있어도 새 테마가 나오고, 오류에 찍히는 줄 번호도 어긋나지 않는다
    assert get("/") == (200, f"my-theme my-theme {real_line} index.php")
    assert get("/shop/")[1] == "shop my-theme /shop/index.php"
    assert get("/shop/index.php?a=1")[0] == 200
    assert hashlib.sha256((install / "common.php").read_bytes()).hexdigest() == before


def test_says_that_it_is_a_preview(served):
    # 켜진 테마를 물을 때(upgrade_theme.py --site) 미리보기를 실제 사이트로 잘못 읽지 않게 한다
    _, get = served
    with pytest.raises(LiveThemeError, match="미리보기"):
        look_at(get.address)


def test_serves_files_but_not_private_ones(served):
    install, get = served
    private = [".env", ".git/config", "data/session/sess_1", "data/dbconfig.php.bak", "data/log/a.log", "../secret.txt", "lib/conf.inc"]
    for path in [*private, "data/file/free/1.jpg", "data/banner/5"]:
        (install / path).parent.mkdir(parents=True, exist_ok=True)
        (install / path).write_text("파일", encoding="utf-8")

    assert get("/js/common.js") == (200, "var ok = 1;\n")
    assert get("/data/file/free/1.jpg") == (200, "파일")
    assert get("/data/banner/5?2026") == (200, "파일")  # 코어는 배너 그림을 확장자 없이 둔다
    for path in ["/none.php", "/data/dbconfig.php", "/DATA/dbconfig.php", "/data%5cdbconfig.php", "/data/file/../dbconfig.php",
                 *(f"/{p}" for p in private), "/%2e%2e/secret.txt", "/js/%2e%2e/%2e%2e/secret.txt", "/%2eenv", "/%5c.env", "/js%5c..%5c.env",
                 "//.git/config", "//x/.env", "/.git%5cconfig", "/ENV~1", "/GIT~1/config", "/.env%00.js"]:
        assert get(path) == (404, "404"), path


def test_answers_only_to_this_computer(served):
    _, get = served

    assert get("/", {"Host": "evil.test"})[0] == 403
    assert get("/", {"Host": "localhost:1"})[0] == 200


def test_short_addresses_work_like_the_core_rules(served):
    install, get = served
    echo = "<?php\ninclude_once('../common.php');\nksort($_GET);\necho $_SERVER['SCRIPT_NAME'].' '.http_build_query($_GET);\n"
    for path in ("bbs/board.php", "bbs/content.php", "shop/item.php", "shop/list.php"):
        (install / path).parent.mkdir(exist_ok=True)
        (install / path).write_text(echo, encoding="utf-8")

    assert get("/free")[1] == "/bbs/board.php bo_table=free&rewrite=1"
    assert get("/free/12?page=3")[1] == "/bbs/board.php bo_table=free&page=3&rewrite=1&wr_id=12"
    assert get("/content/company")[1] == "/bbs/content.php co_id=company&rewrite=1"
    assert get("/shop/list-10")[1] == "/shop/list.php ca_id=10&rewrite=1"
    assert get("/shop/desk01")[1] == "/shop/item.php it_id=desk01&rewrite=1"
    assert get("/shop/")[1] == "shop my-theme /shop/index.php"  # 있는 폴더가 먼저다
    assert get("/none/none.jpg")[0] == 404


def test_folders_can_be_made_before_the_core_is_read(served):
    install, get = served
    (install / "early.php").write_text("<?php mkdir(__DIR__.'/data/tmp'); echo count(scandir(__DIR__.'/data/tmp')); rmdir(__DIR__.'/data/tmp'); echo is_dir(__DIR__.'/data/tmp') ? 'left' : 'gone';", encoding="utf-8")

    assert get("/early.php") == (200, "2gone")


def test_shows_the_member_form_to_the_super_admin_but_does_not_let_it_be_saved(served):
    # 코어는 최고관리자에게 정보 수정 화면을 열지 않는다. 계정이 관리자 하나뿐인 설치본에서도 그 화면을 볼 수 있어야 한다
    install, get = served
    common = (install / "common.php").read_text(encoding="utf-8")
    (install / "common.php").write_text(common.replace("<?php", "<?php $is_admin = isset($_GET['who']) ? $_GET['who'] : '';", 1), encoding="utf-8", newline="\n")
    pages = ("bbs/member_confirm.php", "bbs/register_form.php", "bbs/register_form_update.php", "bbs/board.php")
    for path in pages:
        (install / path).parent.mkdir(exist_ok=True)
        (install / path).write_text("<?php\ninclude_once('../common.php');\necho '['.$is_admin.']';\n", encoding="utf-8")

    assert [get(f"/{path}?who=super")[1] for path in pages] == ["[]", "[]", "[super]", "[super]"]
    assert get("/bbs/register_form.php?who=group")[1] == "[group]"
    assert get("/bbs/register_form.php")[1] == "[]"


CORE_CACHE = r"""<?php
function add_replace($tag, $func, $priority = 8, $args = 1) { $GLOBALS['hooks'][$tag] = $func; }
function run_replace($tag, ...$args) { return isset($GLOBALS['hooks'][$tag]) ? call_user_func_array($GLOBALS['hooks'][$tag], $args) : $args[0]; }
define('G5_DATA_PATH', __DIR__.'/data');
class FileCache {
    function get($key) { return is_file(G5_DATA_PATH.'/cache/'.$key.'.php') ? file_get_contents(G5_DATA_PATH.'/cache/'.$key.'.php') : false; }
    function save($key, $data) { file_put_contents(G5_DATA_PATH.'/cache/'.$key.'.php', $data); }
}
function get_cachemanage_instance() { $made = run_replace('get_cachemanage_instance', null); return $made === null ? new FileCache() : $made; }
function g5_get_cache($key) { $cache = get_cachemanage_instance(); return get_class($cache) === 'FileCache' ? $cache->get($key) : run_replace('g5_get_cache_replace', false, $cache, $key, 0); }
function g5_set_cache($key, $data) { $cache = get_cachemanage_instance(); if (get_class($cache) === 'FileCache') $cache->save($key, $data); }
function g5_delete_cache_by_prefix($key) {
    $cache = get_cachemanage_instance();
    $files = get_class($cache) === 'FileCache' ? array_map('unlink', glob(G5_DATA_PATH.'/cache/'.$key.'*')) : null;
    return (bool) run_replace('g5_delete_cache_by_prefix', $files, $key, $cache);
}
"""


def test_a_preview_leaves_no_links_for_the_next_preview(served):
    # 코어의 최신글 캐시에는 그 화면의 주소가 통째로 들어간다. 포트가 다른 미리보기끼리 같은 파일을 써서, 이미 끈 미리보기의 링크가 한 시간 동안 나왔다
    install, get = served
    (install / "corecache.php").write_text(CORE_CACHE, encoding="utf-8")
    common = (install / "common.php").read_text(encoding="utf-8")
    (install / "common.php").write_text(common.replace("<?php", "<?php require_once __DIR__.'/corecache.php';", 1), encoding="utf-8", newline="\n")
    page = "<?php\ninclude_once('./common.php');\n"
    (install / "latest.php").write_text(page + "echo var_export(g5_get_cache('latest-free-a'), true); g5_set_cache('latest-free-a', 'preview'); g5_set_cache('latest-qa-a', 'preview');", encoding="utf-8")
    (install / "written.php").write_text(page + "echo var_export(g5_delete_cache_by_prefix('latest-free-'), true);", encoding="utf-8")
    cache = install / "data/cache"
    cache.mkdir(parents=True)
    (cache / "latest-free-a.php").write_text("old", encoding="utf-8")

    assert get("/latest.php") == (200, "false")
    assert {file.name: file.read_text(encoding="utf-8") for file in cache.iterdir()} == {"latest-free-a.php": "old"}
    # 글을 쓰면 코어가 그 게시판의 캐시를 실제 사이트의 것까지 비운다. 그 일은 미리보기에서도 그대로 한다
    assert get("/written.php") == (200, "true")
    assert list(cache.iterdir()) == []


def test_says_so_when_the_core_looks_different(served):
    install, get = served
    (install / "common.php").write_text("<?php\n$config['cf_theme'] = 'basic';\n", encoding="utf-8")

    status, body = get("/")

    assert status == 500 and "common.php" in body


def test_refuses_to_start_on_a_wrong_folder_or_theme(install, tmp_path):
    assert "설치 폴더가 아닙니다" in problem_with(tmp_path / "none", "basic")
    assert "테마가 없습니다" in problem_with(install, "none")
    assert "영문 소문자" in problem_with(install, "../basic")
    assert problem_with(install, "basic") is None


def test_notices_a_fixed_domain(install):
    assert fixed_domain(install) == ""
    (install / "config.php").write_text("<?php\n// define('G5_DOMAIN', 'http://old.test');\ndefine('G5_DOMAIN', 'http://shop.test');\n", encoding="utf-8")
    assert fixed_domain(install) == "http://shop.test"
