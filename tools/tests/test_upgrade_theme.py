"""이미 만든 테마에 새 틀 얹기: 테마를 잃지 않고, 확인되지 않은 것은 넣지 않는가"""
import json
import shutil
import subprocess
from types import SimpleNamespace

import pytest

import clone_theme
import upgrade_theme

THEME = "acme-shop"
CSS = ".gt-a { color: blue; }\n\n.gt-b { top: 0; }\n"


def git(folder, *args):
    subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
                    "-c", "core.autocrlf=false", *args], check=True, capture_output=True)


def tree(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


class Bench:
    """작은 틀 저장소와, 그 틀로 만든 테마"""

    def __init__(self, install, root):
        self.install, self.repo, self.work = install, root / "repo", root / "work"
        self.live = {"basic"}  # 사이트에 켜져 있는 테마
        self.site_folder = install  # 그 사이트의 설치 폴더
        self.frame = self.repo / "assets" / "frame"

    @property
    def theme(self):
        return self.install / "theme" / THEME

    def put(self, path, text):
        target = self.frame / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode())

    def commit(self):
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "frame")

    def edit(self, path, text):
        target = self.theme / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode())

    def run(self, command, *args):
        """넣을 때는 사이트 주소를 준다. 사본에 넣을 때는 필요 없다."""
        if command == "apply" and "--as" not in args:
            args = ("--site", "http://site.test", *args)
        return self.run_plain(command, *args)

    def run_plain(self, command, *args):
        return upgrade_theme.main([command, str(self.install), THEME, "--work", str(self.work), *args])

    def look_at(self, site):
        """사이트를 대신한다. 켜진 테마와, 그 사이트의 폴더에 같은 파일이 있는지를 낸다."""
        def serves(path, data):
            file = self.site_folder / path
            return file.is_file() and file.read_bytes() == data

        return SimpleNamespace(themes=self.live, serves=serves)

    def ready(self, path):
        return self.work / "ready" / path


@pytest.fixture
def bench(install, tmp_path, monkeypatch):
    made = Bench(install, tmp_path)
    made.put("css/gt.a.css", CSS)
    made.put("css/gt.b.css", CSS)
    made.put("inc/gt.lib.php", "<?php\nfunction gt_e()\n{\n}\n")
    made.put("inc/site/hero.php", "<?php\n")
    git(tmp_path, "init", "-q", str(made.repo))
    made.commit()
    monkeypatch.setattr(clone_theme, "FRAME", made.frame)
    monkeypatch.setattr(upgrade_theme, "find_php", lambda given: "php")
    monkeypatch.setattr(upgrade_theme, "lint", lambda *_: [])
    monkeypatch.setattr(upgrade_theme, "look_at", made.look_at)
    clone_theme.clone(install, THEME, "아크메", "")
    return made


def test_planning_changes_nothing_in_the_install(bench):
    before = tree(bench.install)
    bench.put("css/gt.a.css", CSS + ".gt-c { top: 0; }\n")
    assert bench.run("plan") == 0
    assert tree(bench.install) == before
    assert tree(bench.work / "before") == tree(bench.theme)


def test_untouched_files_follow_the_frame_and_edited_files_are_merged(bench):
    bench.edit("css/gt.b.css", CSS.replace("blue", "red"))
    for name in ("a", "b"):
        bench.put(f"css/gt.{name}.css", CSS.replace("top: 0", "top: 1px"))
    bench.put("inc/new.php", "<?php\n")
    assert bench.run("plan") == 0 and bench.run("apply") == 0
    theme = tree(bench.theme)
    assert theme["css/gt.a.css"].decode() == CSS.replace("top: 0", "top: 1px")
    assert theme["css/gt.b.css"].decode() == CSS.replace("top: 0", "top: 1px").replace("blue", "red")
    assert "inc/new.php" in theme


def test_next_upgrade_starts_from_the_frame_that_was_put_on(bench):
    bench.put("css/gt.a.css", CSS.replace("top: 0", "top: 1px"))
    bench.commit()
    bench.run("plan"), bench.run("apply")
    shutil.rmtree(bench.work)
    bench.put("css/gt.a.css", CSS.replace("top: 0", "top: 2px"))
    assert bench.run("plan") == 0
    assert "top: 2px" in bench.ready("css/gt.a.css").read_text(encoding="utf-8")
    assert not upgrade_theme.conflicted(bench.work)


def test_file_that_was_left_out_is_offered_again(bench):
    for name in ("a", "b"):
        bench.put(f"css/gt.{name}.css", CSS.replace("top: 0", "top: 1px"))
    bench.put("inc/new.php", "<?php\n")
    bench.commit()
    bench.run("plan")
    bench.ready("css/gt.a.css").unlink()
    bench.ready("inc/new.php").unlink()
    assert bench.run("apply") == 0
    shutil.rmtree(bench.work)
    assert bench.run("plan") == 0
    assert bench.ready("css/gt.a.css").exists() and bench.ready("inc/new.php").exists()
    assert not bench.ready("css/gt.b.css").exists()


def test_theme_without_a_record_needs_the_commit(bench, capsys):
    origin = json.loads((bench.theme / "origin.json").read_text(encoding="utf-8"))
    del origin["frame"]
    bench.edit("origin.json", json.dumps(origin))
    bench.put("css/gt.a.css", CSS.replace("top: 0", "top: 1px"))
    assert bench.run("plan") == 1 and "--from" in capsys.readouterr().err
    assert not bench.work.exists()
    assert bench.run("plan", "--from", "HEAD") == 0
    assert bench.run("apply") == 0
    assert "top: 1px" in (bench.theme / "css/gt.a.css").read_text(encoding="utf-8")


@pytest.mark.parametrize("commit", ["nowhere", "--output=x"])
def test_unknown_commit_is_refused(bench, capsys, commit):
    assert bench.run("plan", f"--from={commit}") == 1
    assert "커밋" in capsys.readouterr().err


def test_frame_that_was_never_committed_cannot_be_the_base(bench, capsys):
    bench.put("css/gt.a.css", CSS.replace("top: 0", "top: 1px"))
    bench.run("plan"), bench.run("apply")
    shutil.rmtree(bench.work)
    bench.put("css/gt.a.css", CSS.replace("top: 0", "top: 2px"))
    assert bench.run("plan") == 1
    assert "css/gt.a.css" in capsys.readouterr().err


def test_files_and_folders_the_theme_removed_stay_removed(bench, capsys):
    (bench.theme / "css/gt.a.css").unlink()
    shutil.rmtree(bench.theme / "inc/site")
    bench.put("css/gt.a.css", CSS.replace("top: 0", "top: 1px"))
    bench.put("inc/site/facts.php", "<?php\n")
    bench.run("plan")
    assert not bench.ready("css/gt.a.css").exists() and not bench.ready("inc/site/facts.php").exists()
    out = capsys.readouterr().out
    assert "css/gt.a.css" in out and "inc/site/facts.php" in out


def test_theme_file_with_the_name_of_a_new_frame_file_is_kept(bench, capsys):
    bench.edit("inc/site/compare.php", "<?php // mine\n")
    bench.put("inc/site/compare.php", "<?php // frame\n")
    bench.run("plan")
    assert not bench.ready("inc/site/compare.php").exists()
    assert "inc/site/compare.php" in capsys.readouterr().out


def test_conflict_blocks_the_apply_until_it_is_settled(bench, capsys):
    bench.edit("inc/gt.lib.php", "<?php\nfunction gt_e()\n{\n    return 1;\n}\n")
    bench.put("inc/gt.lib.php", "<?php\nfunction gt_e()\n{\n    return 2;\n}\n")
    bench.run("plan")
    before = tree(bench.theme)
    listed = (bench.work / "conflicts.txt").read_text(encoding="utf-8")
    assert "inc/gt.lib.php" in listed and "+     return 2;" in listed and "return 1" not in listed
    assert bench.run("apply") == 1 and "inc/gt.lib.php" in capsys.readouterr().err
    assert tree(bench.theme) == before
    bench.ready("inc/gt.lib.php").write_text("<?php\nfunction gt_e()\n{\n    return 3;\n}\n", encoding="utf-8")
    assert bench.run("apply") == 0
    assert b"return 3" in (bench.theme / "inc/gt.lib.php").read_bytes()


def test_leftover_of_a_conflict_blocks_the_apply(bench, capsys):
    bench.edit("js/a.js", "a = 1\n")
    bench.put("js/a.js", "a = 0\n")
    bench.commit()
    origin = json.loads((bench.theme / "origin.json").read_text(encoding="utf-8"))
    del origin["frame"]
    bench.edit("origin.json", json.dumps(origin))
    bench.put("js/a.js", "a = 2\n")
    bench.run("plan", "--from", "HEAD")
    bench.ready("js/a.js").write_text("a = 1\n=======\na = 2\n", encoding="utf-8")
    assert bench.run("apply") == 1 and "js/a.js" in capsys.readouterr().err


def test_function_defined_twice_blocks_the_apply(bench, capsys):
    bench.edit("inc/mine.php", "<?php\nfunction gt_rows()\n{\n}\n")
    bench.put("inc/gt.lib.php", "<?php\nfunction gt_e()\n{\n}\nfunction gt_rows()\n{\n}\n")
    bench.run("plan")
    assert "gt_rows" in capsys.readouterr().out
    assert bench.run("apply") == 1
    # 테마의 다른 파일은 ready 에 고친 것을 넣으면 함께 들어간다
    bench.ready("inc/mine.php").write_text("<?php\n", encoding="utf-8")
    assert bench.run("apply") == 0
    assert (bench.theme / "inc/mine.php").read_bytes() == b"<?php\n"


def test_theme_changed_after_the_plan_is_not_overwritten(bench, capsys):
    bench.put("css/gt.a.css", CSS.replace("top: 0", "top: 1px"))
    bench.run("plan")
    bench.edit("css/gt.a.css", "/* 그 뒤에 고침 */\n")
    assert bench.run("apply") == 1 and "css/gt.a.css" in capsys.readouterr().err
    assert (bench.theme / "css/gt.a.css").read_text(encoding="utf-8") == "/* 그 뒤에 고침 */\n"


def test_copy_is_made_for_a_live_theme(bench):
    bench.live = {THEME}
    bench.put("css/gt.a.css", CSS.replace("top: 0", "top: 1px"))
    before = tree(bench.theme)
    bench.run("plan")
    assert bench.run("apply", "--as", "acme-next") == 0
    assert tree(bench.theme) == before
    assert b"top: 1px" in (bench.install / "theme/acme-next/css/gt.a.css").read_bytes()
    assert bench.run("apply", "--as", "acme-next") == 1  # 있는 폴더는 덮어쓰지 않는다
    assert bench.run("apply") == 0
    assert tree(bench.theme) == tree(bench.install / "theme/acme-next")


def test_a_live_theme_is_not_touched_before_a_copy_is_seen(bench, capsys):
    bench.live = {THEME}
    bench.put("css/gt.a.css", CSS.replace("top: 0", "top: 1px"))
    before = tree(bench.theme)
    bench.run("plan")
    assert bench.run("apply") == 1 and f"--as {THEME}-next" in capsys.readouterr().err
    assert bench.run("apply", "--as", "acme-next") == 0
    # 사본을 본 뒤에 넣을 것을 고쳤으면 그 사본은 본 것이 아니다
    bench.ready("css/gt.a.css").write_bytes(CSS.replace("top: 0", "top: 2px").encode())
    assert bench.run("apply") == 1 and "css/gt.a.css" in capsys.readouterr().err
    shutil.rmtree(bench.install / "theme/acme-next")
    assert bench.run("apply") == 1
    assert tree(bench.theme) == before


def test_the_live_theme_must_be_known(bench, capsys, tmp_path):
    bench.put("css/gt.a.css", CSS.replace("top: 0", "top: 1px"))
    before = tree(bench.theme)
    bench.run("plan")
    assert bench.run_plain("apply") == 1 and "--site" in capsys.readouterr().err
    bench.site_folder = tmp_path  # 똑같이 basic 을 쓰는 다른 설치본의 주소
    assert bench.run("apply") == 1 and "이 설치 폴더의 사이트가 아닙니다" in capsys.readouterr().err
    bench.site_folder = bench.install
    assert tree(bench.theme) == before
    bench.live = set()  # 테마를 쓰지 않는 사이트
    assert bench.run("apply") == 0


def test_a_live_theme_can_be_put_back_at_once(bench):
    bench.put("css/gt.a.css", CSS.replace("top: 0", "top: 1px"))
    before = tree(bench.theme)
    bench.run("plan"), bench.run("apply")
    bench.live = {THEME}
    assert bench.run_plain("undo") == 0 and tree(bench.theme) == before


def test_undo_brings_the_theme_back(bench):
    bench.put("css/gt.a.css", CSS.replace("top: 0", "top: 1px"))
    bench.put("inc/more/new.php", "<?php\n")
    before = tree(bench.theme)
    bench.run("plan"), bench.run("apply")
    assert tree(bench.theme) != before
    assert bench.run("undo") == 0
    assert tree(bench.theme) == before
    assert not (bench.theme / "inc/more").exists()


def test_undo_finishes_an_apply_that_was_killed(bench, capsys):
    for name in ("a", "b"):
        bench.put(f"css/gt.{name}.css", CSS.replace("top: 0", "top: 1px"))
    before = tree(bench.theme)
    bench.run("plan")
    shutil.copyfile(bench.ready("css/gt.a.css"), bench.theme / "css/gt.a.css")
    assert bench.run("apply") == 1 and "undo" in capsys.readouterr().err
    assert bench.run("undo") == 0
    assert tree(bench.theme) == before


def test_undo_refuses_when_the_theme_was_edited_later(bench, capsys):
    bench.put("css/gt.a.css", CSS.replace("top: 0", "top: 1px"))
    bench.run("plan"), bench.run("apply")
    bench.edit("css/gt.b.css", "/* 나중 */\n")
    assert bench.run("undo") == 1 and "css/gt.b.css" in capsys.readouterr().err
    assert (bench.theme / "css/gt.b.css").read_text(encoding="utf-8") == "/* 나중 */\n"


def test_line_endings_of_the_theme_are_kept(bench):
    bench.edit("css/gt.a.css", CSS.replace("\n", "\r\n"))
    bench.put("css/gt.a.css", CSS.replace("top: 0", "top: 1px"))
    bench.run("plan"), bench.run("apply")
    assert (bench.theme / "css/gt.a.css").read_bytes() == CSS.replace("top: 0", "top: 1px").replace("\n", "\r\n").encode()


def test_a_plan_is_never_overwritten(bench, capsys):
    bench.put("css/gt.a.css", CSS.replace("top: 0", "top: 1px"))
    bench.run("plan")
    bench.ready("css/gt.a.css").write_text("손으로 고침", encoding="utf-8")
    assert bench.run("plan") == 1 and str(bench.work) in capsys.readouterr().err
    assert bench.ready("css/gt.a.css").read_text(encoding="utf-8") == "손으로 고침"


def test_a_plan_that_stops_halfway_leaves_nothing(bench, monkeypatch):
    def stop(*_):
        raise OSError("디스크가 찼다")

    bench.put("css/gt.a.css", CSS.replace("top: 0", "top: 1px"))
    monkeypatch.setattr(upgrade_theme, "write_text", stop)
    with pytest.raises(OSError):
        bench.run("plan")
    assert [p.name for p in bench.work.parent.iterdir() if "work" in p.name] == []


def test_an_apply_that_stops_halfway_puts_the_theme_back(bench, monkeypatch):
    for name in ("a", "b"):
        bench.put(f"css/gt.{name}.css", CSS.replace("top: 0", "top: 1px"))
    before = tree(bench.theme)
    bench.run("plan")
    real, count = upgrade_theme.put_file, []

    def stop_at_second(*args):
        count.append(1)
        if len(count) == 2:
            raise OSError("디스크가 찼다")
        real(*args)

    monkeypatch.setattr(upgrade_theme, "put_file", stop_at_second)
    with pytest.raises(OSError):
        bench.run("apply")
    assert tree(bench.theme) == before


@pytest.mark.parametrize("theme", ["basic", "../basic", "nowhere"])
def test_only_themes_made_here_are_touched(bench, capsys, theme):
    assert upgrade_theme.main(["plan", str(bench.install), theme, "--work", str(bench.work)]) == 1
    assert capsys.readouterr().err and not bench.work.exists()


def test_wrong_php_path_is_explained(bench, monkeypatch, capsys):
    monkeypatch.undo()
    monkeypatch.setattr(clone_theme, "FRAME", bench.frame)
    bench.put("inc/new.php", "<?php\n")
    bench.run("plan")
    assert bench.run("apply", "--php", str(bench.work / "no-php")) == 1 and "no-php" in capsys.readouterr().err


def test_apply_before_plan_explains(bench, capsys):
    assert bench.run("apply") == 1 and "plan" in capsys.readouterr().err


def test_a_plan_for_another_theme_is_refused(bench, capsys):
    clone_theme.clone(bench.install, "other", "다른 테마", "")
    bench.put("css/gt.a.css", CSS.replace("top: 0", "top: 1px"))
    bench.run("plan")
    assert upgrade_theme.main(["apply", str(bench.install), "other", "--site", "http://site.test", "--work", str(bench.work)]) == 1
    assert THEME in capsys.readouterr().err


def test_frame_file_that_the_page_does_not_load_is_told(bench, capsys):
    head = (bench.theme / "head.sub.php").read_text(encoding="utf-8")
    bench.edit("head.sub.php", "".join(line for line in head.splitlines(keepends=True) if "gt.tone.css" not in line))
    bench.put("css/gt.a.css", CSS.replace("top: 0", "top: 1px"))
    bench.run("plan")
    out = capsys.readouterr().out
    assert "head.sub.php" in out and "gt.tone.css" in out and "gt.inner.css" not in out


def test_apply_needs_php(bench, monkeypatch, capsys):
    monkeypatch.setattr(upgrade_theme, "find_php", lambda given: None)
    bench.put("css/gt.a.css", CSS.replace("top: 0", "top: 1px"))
    before = tree(bench.theme)
    bench.run("plan")
    assert bench.run("apply") == 1 and "--php" in capsys.readouterr().err
    assert tree(bench.theme) == before


def test_nothing_to_put_on_is_told(bench, capsys):
    assert bench.run("plan") == 0
    assert "바뀐 것이 없습니다" in capsys.readouterr().out and not bench.work.exists()


@pytest.mark.skipif(not shutil.which("php"), reason="PHP 가 없다")
def test_broken_php_blocks_the_apply(bench, monkeypatch, capsys):
    monkeypatch.undo()
    monkeypatch.setattr(clone_theme, "FRAME", bench.frame)
    bench.put("inc/new.php", "<?php\nif (\n")
    before = tree(bench.theme)
    bench.run("plan")
    assert bench.run("apply") == 1 and "inc/new.php" in capsys.readouterr().err
    assert tree(bench.theme) == before
