import json
import re

import pytest
from clone_theme import CloneError, clone, frame_files, main, recolor


def tree(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def test_copies_the_theme_with_the_frame_and_leaves_everything_else_alone(install):
    before = tree(install)

    target = clone(install, "my-theme", "내 테마", "만든 이")

    after = tree(install)
    assert {path: after[path] for path in before} == before
    assert all(path in before or path.startswith("theme/my-theme/") for path in after)
    assert (target / "skin/board/basic/list.skin.php").is_file()
    assert all((target / path).is_file() for path in frame_files())


def test_uses_one_responsive_screen_for_every_device(install):
    target = clone(install, "my-theme", "내 테마", "")

    assert "define('G5_THEME_DEVICE', 'pc')" in (target / "theme.config.php").read_text(encoding="utf-8")
    assert not (target / "mobile").exists() and not (target / "css/mobile.css").exists()
    head = (target / "head.sub.php").read_text(encoding="utf-8")
    assert head.index('name="viewport"') < head.index("cf_add_meta")


def test_theme_styles_come_after_skin_styles(install):
    head = (clone(install, "my-theme", "내 테마", "") / "head.sub.php").read_text(encoding="utf-8")

    assert head.index("gt.tokens.css") < head.index("gt.frame.css") < head.index("gt.inner.css") < head.index("gt.tone.css")
    assert set(re.findall(r"gt\.\w+\.css\">', (\d+)\)", head)) == {"100"}


def test_keeps_the_license_and_changes_the_name(install):
    readme = (clone(install, "my-theme", "내 테마", "새 사람") / "readme.txt").read_text(encoding="utf-8")

    assert "Theme Name: 내 테마" in readme and "Maker: 새 사람" in readme
    assert "LESSER GENERAL PUBLIC LICENSE" in readme


def admin_reads(readme):
    """관리자 테마설정(adm/admin.lib.php 의 get_theme_info)이 readme.txt 를 읽는 방법. 줄마다 하나라도 맞지 않으면 PHP 경고가 뜬다."""
    keys = ["Theme Name", "Theme URI", "Maker", "Maker URI", "Version", "Detail", "License", "License URI"]
    return {key: re.match(rf"^{key}:(.+)$", line.strip(), re.I)[1].strip() for key, line in zip(keys, readme.splitlines())}


@pytest.mark.parametrize("maker, shown", [("새 사람", "새 사람"), ("", "-")])
def test_the_admin_theme_list_can_read_every_line_of_the_readme(install, maker, shown):
    info = admin_reads((clone(install, "my-theme", "내 테마", maker) / "readme.txt").read_text(encoding="utf-8"))

    assert (info["Theme Name"], info["Maker"]) == ("내 테마", shown)
    # PHP 에서 "0" 은 거짓이라, 관리자 화면이 갈 곳 없는 링크를 만들지 않는다
    assert (info["Theme URI"], info["Maker URI"]) == ("0", "0")


def test_turns_the_original_blue_into_the_theme_color(install):
    css = (clone(install, "my-theme", "내 테마", "") / "css/default.css").read_text(encoding="utf-8")

    assert "a {color:var(--gt-accent)}" in css
    assert "#3a8afd1a" in css  # 투명도가 붙은 다른 색은 건드리지 않는다


def test_records_where_the_copy_came_from(install):
    origin = json.loads((clone(install, "my-theme", "내 테마", "") / "origin.json").read_text(encoding="utf-8"))

    assert origin["source"] == "basic" and origin["version"] == "5.6.0"
    assert "skin/board/basic/list.skin.php" in origin["files"] and "mobile/head.php" not in origin["files"]


def test_never_overwrites_an_existing_theme(install):
    clone(install, "my-theme", "내 테마", "")
    before = tree(install)

    with pytest.raises(CloneError, match="덮어쓰지 않습니다"):
        clone(install, "my-theme", "다른 이름", "")
    assert tree(install) == before


@pytest.mark.parametrize("name", ["", "../x", "내테마", "-x", "A", "Ab", "myTheme", "a/b"])
def test_rejects_unsafe_folder_names(install, name):
    before = tree(install)

    with pytest.raises(CloneError, match="테마 폴더 이름"):
        clone(install, name, "내 테마", "")
    assert tree(install) == before


def test_refuses_an_original_without_its_license(install):
    readme = install / "theme/basic/readme.txt"
    readme.write_text(readme.read_text(encoding="utf-8").replace("GNU LESSER GENERAL PUBLIC LICENSE", "내 마음대로"), encoding="utf-8")
    before = tree(install)

    with pytest.raises(CloneError, match="라이선스"):
        clone(install, "my-theme", "내 테마", "")
    assert tree(install) == before


def test_creates_nothing_when_the_original_looks_different(install, capsys):
    (install / "theme/basic/head.sub.php").write_text("<?php\n", encoding="utf-8")

    assert main([str(install), "my-theme", "--name", "내 테마"]) == 1
    assert "head.sub.php" in capsys.readouterr().err
    assert not (install / "theme/my-theme").exists()


def test_reads_windows_line_endings(install):
    path = install / "theme/basic/head.sub.php"
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))

    assert "gt.frame.css" in (clone(install, "my-theme", "내 테마", "") / "head.sub.php").read_text(encoding="utf-8")


def test_a_clone_that_stops_halfway_leaves_nothing(install, monkeypatch):
    before = tree(install / "theme")
    copied = []

    def full_disk(source, target):
        copied.append(target)
        if len(copied) == 2:
            raise OSError("디스크가 가득 찼습니다")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())

    monkeypatch.setattr("clone_theme.copy_file", full_disk)
    with pytest.raises(OSError):
        clone(install, "my-theme", "내 테마", "")

    assert tree(install / "theme") == before
    assert [p.name for p in (install / "theme").iterdir()] == ["basic"]


def test_offers_its_own_skins_but_leaves_phone_skins_alone(install):
    config = (clone(install, "my-theme", "내 테마", "") / "theme.config.php").read_text(encoding="utf-8")

    assert "'set_default_skin' => true" in config and "'de_shop_skin' => 'basic'" in config
    # 테마에 mobile 폴더가 없으니 없는 스킨을 가리키게 두지 않는다
    assert all(f"'{key}' => ''" in config for key in ("cf_mobile_member_skin", "qa_mobile_skin", "de_shop_mobile_skin"))


def test_writes_one_kind_of_line_ending(install, tmp_path, monkeypatch):
    frame = tmp_path / "frame"
    (frame / "css").mkdir(parents=True)
    (frame / "css/gt.tokens.css").write_bytes(b"a {}\r\nb {}\r\n")
    (frame / "logo.png").write_bytes(b"\x89PNG\r\n")
    monkeypatch.setattr("clone_theme.FRAME", frame)

    target = clone(install, "my-theme", "내 테마", "")

    assert (target / "css/gt.tokens.css").read_bytes() == b"a {}\nb {}\n"
    assert (target / "logo.png").read_bytes() == b"\x89PNG\r\n"  # 그림은 한 글자도 바꾸지 않는다


def test_the_login_screens_get_the_header_and_footer(install):
    target = clone(install, "my-theme", "내 테마", "")
    head, tail = ((target / name).read_text(encoding="utf-8") for name in ("head.sub.php", "tail.sub.php"))

    # 본보기의 head.sub.php 는 PHP 를 닫고 끝난다. 다시 열지 않으면 코드가 글자로 나간다
    assert head.rstrip().splitlines()[-1].startswith("<?php include G5_THEME_PATH.'/inc/login.head.php';")
    assert tail.index("inc/login.tail.php") < tail.index("run_event('tail_sub')")


def test_the_header_line_joins_an_open_php_block(install):
    path = install / "theme/basic/head.sub.php"
    path.write_text(path.read_text(encoding="utf-8") + "<body>\n<?php\nif ($is_member) {\n}", encoding="utf-8")

    head = (clone(install, "my-theme", "내 테마", "") / "head.sub.php").read_text(encoding="utf-8")
    assert "}\ninclude G5_THEME_PATH.'/inc/login.head.php';" in head


@pytest.mark.parametrize("before, after", [
    (".a{color:#333;background:#fff}", ".a{color:var(--gt-ink);background:var(--gt-raised)}"),
    (".a {color:#777}", ".a {color:var(--gt-ink-2)}"),
    (".a{background:#f7f7f7 url(a.png) no-repeat}", ".a{background:var(--gt-surface-2) url(a.png) no-repeat}"),
    (".a{border:1px solid #dde7e9;border-top-color:#383838}", ".a{border:1px solid var(--gt-line);border-top-color:var(--gt-ink)}"),
    # 어두운 바탕과 그 위의 흰 글자는 짝이라 그대로 둔다
    (".a{background:#000;color:#fff}", ".a{background:#000;color:#fff}"),
    # 색이 있는 것과 투명도가 붙은 것, 그림자는 무채색이 아니다
    (".a{color:#e8180d;background:#ffffff80;box-shadow:0 0 5px #ddd}", ".a{color:#e8180d;background:#ffffff80;box-shadow:0 0 5px #ddd}"),
    # 강조색 단추의 흰 글자는 강조색이 밝아지는 어두운 화면에서 함께 바뀌어야 한다
    ("@media print{.a{background:#3a8afd;color:#fff}}", "@media print{.a{background:var(--gt-accent);color:var(--gt-on-accent)}}"),
    # 이름이 색처럼 보이는 선택자는 건드리지 않는다
    ("#fff .color:hover{margin:0}", "#fff .color:hover{margin:0}"),
])
def test_turns_whites_and_grays_into_theme_colors(before, after):
    assert recolor(before) == after


def test_the_color_mode_is_decided_before_the_page_is_painted(install):
    head = (clone(install, "my-theme", "내 테마", "") / "head.sub.php").read_text(encoding="utf-8")

    assert head.index("inc/theme.head.php") < head.index("gt.tokens.css")


@pytest.mark.parametrize("before, after", [
    (".a{border-radius:3px}", ".a{border-radius:min(3px, var(--gt-radius-s))}"),
    (".a{border-radius: 5px 0 0 5px !important}", ".a{border-radius: min(5px, var(--gt-radius-s)) 0 0 min(5px, var(--gt-radius-s)) !important}"),
    (".a{border-top-left-radius:8px;border-radius:30px}", ".a{border-top-left-radius:min(8px, var(--gt-radius));border-radius:min(30px, var(--gt-radius-pill))}"),
    # 동그라미와 0, 이름만 닮은 것은 그대로 둔다
    (".a{border-radius:50%;border-radius:0;padding:3px}", ".a{border-radius:50%;border-radius:0;padding:3px}"),
])
def test_corners_follow_the_theme_without_changing_the_default_look(before, after):
    assert recolor(before) == after
