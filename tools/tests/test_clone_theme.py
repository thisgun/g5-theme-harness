import json
import re

import pytest
from clone_theme import CloneError, clone, frame_files, main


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


@pytest.mark.parametrize("name", ["", "../x", "내테마", "-x", "A", "a/b"])
def test_rejects_unsafe_folder_names(install, name):
    with pytest.raises(CloneError):
        clone(install, name, "내 테마", "")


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
        if len(copied) == 3:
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
