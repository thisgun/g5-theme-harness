import pytest
from check_theme import ERROR, WARN, check, main
from clone_theme import clone
from php_text import without_comments


@pytest.fixture
def theme(install):
    """다 만들어 대표 그림까지 찍은 테마"""
    made = clone(install, "my-theme", "내 테마", "")
    (made / "screenshot.png").write_bytes(b"\x89PNG\r\n\x1a\n....")
    return made


def codes(install, level=None):
    return {(f.code, f.path) for f in check(install, "my-theme") if level in (None, f.level)}


def test_a_finished_clone_is_clean(install, theme):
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


@pytest.mark.parametrize("path, part", [("head.sub.php", "inc/login.head.php"), ("tail.sub.php", "inc/login.tail.php")])
def test_reports_login_parts_that_nobody_calls(install, theme, path, part):
    edit(theme / path, part, "x")
    assert ("missing-hook", path) in codes(install, ERROR)

    (theme / part).unlink()  # 이 틀이 생기기 전에 만든 테마
    assert ("missing-hook", path) not in codes(install, ERROR)


def test_reports_a_theme_that_would_look_for_mobile_screens(install, theme):
    edit(theme / "theme.config.php", "'pc'", "''")

    assert ("device", "theme.config.php") in codes(install, ERROR)


def test_reports_a_missing_license(install, theme):
    edit(theme / "readme.txt", "LESSER GENERAL PUBLIC LICENSE", "내 마음대로")

    assert ("license", "readme.txt") in codes(install, ERROR)


@pytest.mark.parametrize("old, new", [("Maker: -", "Maker:"), ("Theme URI: 0\n", ""), ("Version: 1.0.0", "버전: 1.0.0")])
def test_reports_a_readme_the_admin_theme_list_cannot_read(install, theme, old, new):
    edit(theme / "readme.txt", old, new)

    assert ("readme", "readme.txt") in codes(install, ERROR)


def test_wants_a_real_png_for_the_admin_theme_list(install, theme):
    (theme / "screenshot.png").write_bytes(b"\xff\xd8\xff\xe0 jpg")
    assert codes(install) == {("screenshot", "screenshot.png")}

    (theme / "screenshot.png").unlink()
    assert codes(install, WARN) == {("screenshot", "screenshot.png")}


def test_reports_local_addresses_serif_and_open_files(install, theme):
    (theme / "js/x.js").write_text('fetch("http://127.0.0.1/a")', encoding="utf-8")
    (theme / "css/x.css").write_text("h1 {font-family: 'Nanum Myeongjo', serif}", encoding="utf-8")
    (theme / "css/y.css").write_text("h1 {font-family: Pretendard, sans-serif}", encoding="utf-8")
    (theme / "open.php").write_text("<?php echo 1;", encoding="utf-8")

    found = codes(install)

    assert {("local-address", "js/x.js"), ("serif-font", "css/x.css"), ("direct-access", "open.php")} == found


@pytest.mark.parametrize("color, told", [("#ffffff", False), ("#FFF", False), ("rgb(255 255 255)", False), ("#f5f7f2", True), ("#faf9f6", True), ("#ffe4c4", True), ("#17191c", False)])
def test_wants_a_white_page_under_the_text(install, theme, color, told):
    edit(theme / "css/gt.tokens.css", "--gt-surface: #ffffff;", f"--gt-surface: {color};")  # 처음부터 어두운 시안은 말하지 않는다

    assert (("tinted-page", "css/gt.tokens.css") in {(f.code, f.path) for f in check(install, theme.name)}) == told


def test_a_page_color_left_in_a_comment_is_not_read(install, theme):
    edit(theme / "css/gt.tokens.css", "--gt-surface: #ffffff;", "/* --gt-surface: #f5f7f2; */ --gt-surface: #ffffff;")

    assert "tinted-page" not in {f.code for f in check(install, theme.name)}


def test_tells_when_the_original_changed_after_the_clone(install, theme):
    source = install / "theme/basic/skin/board/basic/list.skin.php"
    source.write_bytes(source.read_bytes().replace(b"\n", b"\r\n"))
    assert codes(install) == set()  # 줄바꿈만 다르면 바뀐 것이 아니다

    source.write_text("<?php if (!defined('_GNUBOARD_')) exit; // 보안 수정\n", encoding="utf-8")

    assert codes(install, WARN) == {("origin", "skin/board/basic/list.skin.php")}


def test_tells_when_the_original_gained_a_file(install, theme):
    (install / "theme/basic/skin/board/basic/new.skin.php").write_text("<?php\n", encoding="utf-8")

    assert codes(install, WARN) == {("origin", "skin/board/basic/new.skin.php")}


@pytest.mark.parametrize("comment", ["// {}", "# {}", "/* {} */"])
def test_a_hook_left_only_in_a_comment_is_missing(install, theme, comment):
    hook = "run_event('tail_sub')"
    edit(theme / "tail.sub.php", hook, comment.format(hook))

    assert ("missing-hook", "tail.sub.php") in codes(install, ERROR)


@pytest.mark.parametrize("new", ['run_event("tail_sub")', "run_event( 'tail_sub' )", 'run_event ( "tail_sub")'])
def test_a_hook_is_found_however_it_is_quoted_and_spaced(install, theme, new):
    edit(theme / "tail.sub.php", "run_event('tail_sub')", new)

    assert check(install, "my-theme") == []


def test_the_pc_setting_in_a_comment_does_not_count_but_double_quotes_do(install, theme):
    config = theme / "theme.config.php"
    edit(config, "define('G5_THEME_DEVICE', 'pc')", 'define("G5_THEME_DEVICE", "pc")')
    assert check(install, "my-theme") == []

    edit(config, 'define("G5_THEME_DEVICE", "pc")', "define('G5_THEME_DEVICE', '') /* define('G5_THEME_DEVICE', 'pc') */")
    assert ("device", "theme.config.php") in codes(install, ERROR)


def test_the_direct_access_guard_in_a_comment_does_not_count(install, theme):
    (theme / "inc/extra.php").write_text("<?php\n// if (!defined('_GNUBOARD_')) exit;\necho 1;\n", encoding="utf-8")

    assert ("direct-access", "inc/extra.php") in codes(install, ERROR)


@pytest.mark.parametrize("source, kept, gone", [
    ("<?php $u = 'http://a.b/c'; hook(); ?>", ["http://a.b/c", "hook()"], []),
    ('<?php $u = "a // b # c /* d"; hook();', ["a // b # c /* d", "hook()"], []),
    ("<?php $u = 'it\\'s // here'; hook();", ["// here", "hook()"], []),
    ("<?php // gone ?>\n<p># 1 // 그대로</p>", ["<p># 1 // 그대로</p>"], ["gone"]),
    ("<script>var a = 1; // js</script><?php /* gone\ngone2 */ hook();", ["// js", "hook()"], ["gone"]),
    ("<?php\n$t = <<<HTML\n// 'text\nHTML;\nhook(); // gone\n", ["// 'text", "hook()"], ["gone"]),
    ("<?php\n#[Attr]\nhook(); # gone", ["#[Attr]", "hook()"], ["gone"]),
    ("<?php hook(); /* 닫지 않음", ["hook()"], ["닫지 않음"]),
    ("<?= $a // gone\n?><b>x</b>", ["$a", "<b>x</b>"], ["gone"]),
])
def test_only_php_comments_are_dropped(source, kept, gone):
    code = without_comments(source)

    assert all(part in code for part in kept) and not any(part in code for part in gone)
