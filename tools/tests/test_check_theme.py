import pytest
from check_theme import ERROR, WARN, check, main
from clone_theme import clone


@pytest.fixture
def theme(install):
    return clone(install, "my-theme", "내 테마", "")


def codes(install, level=None):
    return {(f.code, f.path) for f in check(install, "my-theme") if level in (None, f.level)}


def test_a_fresh_clone_is_clean(install, theme):
    assert check(install, "my-theme") == []
    assert main([str(install), "my-theme"]) == 0


def edit(path, old, new):
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")


@pytest.mark.parametrize("path, old", [
    ("tail.sub.php", "html_end()"),
    ("tail.sub.php", "run_event('tail_sub')"),
    ("inc/header.php", "newwin.inc.php"),
    ("inc/footer.php", "cf_analytics"),
    ("head.sub.php", "cf_add_script"),
    ("head.php", 'id="container"'),
])
def test_reports_a_removed_core_hook(install, theme, path, old):
    edit(theme / path, old, "x")

    assert ("missing-hook", path) in codes(install, ERROR)
    assert main([str(install), "my-theme"]) == 1


def test_reports_a_theme_that_would_look_for_mobile_screens(install, theme):
    edit(theme / "theme.config.php", "'pc'", "''")

    assert ("device", "theme.config.php") in codes(install, ERROR)


def test_reports_a_missing_license(install, theme):
    edit(theme / "readme.txt", "LESSER GENERAL PUBLIC LICENSE", "내 마음대로")

    assert ("license", "readme.txt") in codes(install, ERROR)


def test_reports_local_addresses_serif_and_open_files(install, theme):
    (theme / "js/x.js").write_text('fetch("http://127.0.0.1/a")', encoding="utf-8")
    (theme / "css/x.css").write_text("h1 {font-family: 'Nanum Myeongjo', serif}", encoding="utf-8")
    (theme / "css/y.css").write_text("h1 {font-family: Pretendard, sans-serif}", encoding="utf-8")
    (theme / "open.php").write_text("<?php echo 1;", encoding="utf-8")

    found = codes(install)

    assert {("local-address", "js/x.js"), ("serif-font", "css/x.css"), ("direct-access", "open.php")} == found


def test_tells_when_the_original_changed_after_the_clone(install, theme):
    source = install / "theme/basic/skin/board/basic/list.skin.php"
    source.write_bytes(source.read_bytes().replace(b"\n", b"\r\n"))
    assert codes(install) == set()  # 줄바꿈만 다르면 바뀐 것이 아니다

    source.write_text("<?php if (!defined('_GNUBOARD_')) exit; // 보안 수정\n", encoding="utf-8")

    assert codes(install, WARN) == {("origin", "skin/board/basic/list.skin.php")}


def test_tells_when_the_original_gained_a_file(install, theme):
    (install / "theme/basic/skin/board/basic/new.skin.php").write_text("<?php\n", encoding="utf-8")

    assert codes(install, WARN) == {("origin", "skin/board/basic/new.skin.php")}
