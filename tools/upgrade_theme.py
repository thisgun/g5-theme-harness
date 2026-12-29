"""이미 만든 테마에 새 틀(assets/frame)을 얹는다. 테마가 고친 것은 지키고, 틀이 고친 것을 받는다.

    python tools/upgrade_theme.py plan  <설치 폴더> <테마 폴더 이름>              합친 결과를 작업 폴더에만 만든다
    python tools/upgrade_theme.py apply <설치 폴더> <테마 폴더 이름> --as <이름>   테마를 그 이름으로 복사한 것에 넣는다
    python tools/upgrade_theme.py apply <설치 폴더> <테마 폴더 이름> --site <주소>  검사하고 테마에 넣는다
    python tools/upgrade_theme.py undo  <설치 폴더> <테마 폴더 이름>              넣기 전으로 되돌린다

- 작업 폴더(기본 `_workspace/upgrade/<테마>`)의 `before/` 는 테마의 사본, `ready/` 는 넣을 파일이다.
- 충돌 표시가 남은 파일은 `ready/` 에서 고친다. `conflicts.txt` 에 틀이 실제로 바꾼 줄만 모아 둔다. 넣지 않을 파일은 `ready/` 에서 지우고, 테마의 다른 파일도 고쳐야 하면 `ready/` 에 넣는다.
- `--site` 는 실제 사이트의 주소다. 첫 화면을 열어 지금 켜진 테마를 본다. 켜진 테마에는 같은 것을 넣은 사본(`--as`)이 있을 때만 넣는다.
- 옛 틀은 복제할 때 `origin.json` 에 적어 둔 것을 이 저장소의 기록에서 꺼낸다. 적혀 있지 않은 테마는 `--from <커밋>` 으로 알려 준다.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import clone_theme
import merge_frame
from clone_theme import ORIGIN_FILE, SOURCE, THEME_ID, write_text
from console import use_utf8
from live_theme import LiveThemeError, look_at
from merge_frame import decode, encode

WORK = Path(__file__).resolve().parent.parent / "_workspace" / "upgrade"
PLAN_FILE = "plan.json"
CONFLICT_FILE = "conflicts.txt"
FRAME_KEY = "frame"
COPY_KEY = "copy"  # 마지막으로 만든 사본의 폴더 이름
WORKERS = 8


class UpgradeError(Exception):
    """사용자에게 그대로 보여 줄 문제."""


def git(*arguments: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(["git", "-C", str(clone_theme.FRAME), *arguments], capture_output=True)


def recorded_frame(theme: Path) -> dict[str, str]:
    """테마를 만들거나 마지막으로 틀을 얹은 때의 틀: 파일마다 git 의 내용 번호."""
    origin = theme / ORIGIN_FILE
    return json.loads(origin.read_text(encoding="utf-8")).get(FRAME_KEY, {}) if origin.is_file() else {}


def frame_at(commit: str) -> dict[str, str]:
    found = git("rev-parse", "--verify", "--quiet", "--end-of-options", commit + "^{commit}")
    if found.returncode:
        raise UpgradeError(f"이 저장소에 없는 커밋입니다: {commit}")
    listed = git("ls-tree", "-r", "-z", found.stdout.decode().strip())
    lines = [line.split("\t", 1) for line in listed.stdout.decode("utf-8").split("\0") if line]
    if not lines:
        raise UpgradeError(f"그 커밋에는 틀(assets/frame)이 없습니다: {commit}")
    return {path: about.split()[2] for about, path in lines}


def read_old(ids: dict[str, str], paths: list[str]) -> dict[str, bytes]:
    """옛 틀에서 필요한 파일만 꺼낸다."""
    with ThreadPoolExecutor(WORKERS) as pool:
        found = dict(zip(paths, pool.map(lambda path: git("cat-file", "blob", ids[path]), paths)))
    if missing := [path for path, done in found.items() if done.returncode]:
        raise UpgradeError("이 저장소의 기록에 테마를 만들 때의 틀이 없습니다. git clone 으로 받은 저장소에서 실행하거나 "
                           f"--from <커밋> 으로 가장 가까운 때를 알려 주세요: {', '.join(missing)}")
    return {path: normal(path, done.stdout) for path, done in found.items()}


def is_text(path: str) -> bool:
    return Path(path).suffix in clone_theme.TEXT_FILES


def normal(path: str, data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n") if is_text(path) else data


def files_in(folder: Path) -> dict[str, bytes]:
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in sorted(folder.rglob("*")) if path.is_file()}


def texts(files: dict[str, bytes]) -> dict[str, str]:
    return {path: merge_frame.theme_side(decode(data)) for path, data in files.items() if is_text(path)}


def joined(before: dict[str, bytes], ready: dict[str, bytes]) -> dict[str, bytes]:
    """ready 를 얹은 테마. 줄바꿈은 테마의 것을 따른다."""
    def ending(path: str, data: bytes) -> bytes:
        data = normal(path, data)
        return data.replace(b"\n", b"\r\n") if is_text(path) and b"\r\n" in before.get(path, b"") else data

    return before | {path: ending(path, data) for path, data in ready.items()}


class Upgrade:
    """합친 결과. 아직 어디에도 쓰지 않았다."""

    def __init__(self, theme: dict[str, bytes], old_ids: dict[str, str]):
        self.theme = theme
        self.new = {path: normal(path, (clone_theme.FRAME / path).read_bytes()) for path in clone_theme.frame_files()}
        self.new_ids = {path: clone_theme.blob_id(data) for path, data in self.new.items()}
        self.old_ids = old_ids
        self.changed = [path for path in self.new if self.new_ids[path] != old_ids.get(path)]
        self.old = read_old(old_ids, [path for path in self.changed if path in old_ids])
        self.ready: dict[str, bytes] = {}
        self.report: dict[str, list[str]] = {}
        for path in self.changed:
            self.decide(path)
        for path in old_ids.keys() - self.new.keys() & theme.keys():
            self.tell("틀에서 없어진 파일(지우지 않는다. 쓰지 않으면 손으로 지운다)", path)

    def tell(self, title: str, line: str) -> None:
        self.report.setdefault(title, []).append(line)

    def decide(self, path: str) -> None:
        new, old = self.new[path], self.old.get(path)
        mine = normal(path, self.theme[path]) if path in self.theme else None
        if mine == new:
            return
        if mine is None:
            if old is not None or self.is_unused_folder(path):
                self.tell("테마가 빼고 쓰지 않는 파일(넣지 않는다)", path)
                return
            self.ready[path] = new
            self.tell("새 파일", path)
        elif mine == old:
            self.ready[path] = new
            self.tell("고친 적이 없어 새 틀로 바꾸는 파일", path)
        elif old is None:
            self.tell("같은 이름의 파일을 테마가 먼저 만들었다(테마의 것을 둔다)", path)
        elif not is_text(path):
            self.tell("테마가 바꾼 그림(테마의 것을 둔다)", path)
        else:
            merged = merge_frame.merge_text(path, decode(mine), decode(old), decode(new))
            self.ready[path] = encode(merged.text)
            self.tell("합친 파일", path + (f" — 정해야 할 곳 {merged.conflicts}군데" if merged.conflicts else ""))
            for note in merged.notes:
                self.tell("스스로 정한 것", f"{path}: {note}")

    def is_unused_folder(self, path: str) -> bool:
        """옛 틀에 있던 폴더를 테마가 통째로 뺐는가. 그 폴더에 새로 생긴 파일도 쓰지 않는다."""
        folder = path.rpartition("/")[0] + "/"
        return any(name.startswith(folder) for name in self.old_ids) and not any(name.startswith(folder) for name in self.theme)

    def checks(self) -> tuple[list[str], list[str]]:
        errors, notes = merge_frame.check_functions(texts(self.theme), texts(joined(self.theme, self.ready)))
        head = decode(self.theme.get("head.sub.php", b""))
        if unloaded := [name for name in (*clone_theme.STYLES, *clone_theme.SCRIPTS) if f"/{name}" not in head]:
            notes.append(f"head.sub.php 가 부르지 않아 화면에 나오지 않는 틀의 파일: {', '.join(unloaded)}")
        styles = [path for path in self.changed if path.endswith(".css")]
        own = {path: text for path, text in texts(self.theme).items() if path.endswith(".css") and path not in self.new}
        notes += merge_frame.check_classes({path: decode(self.old[path]) for path in styles if path in self.old},
                                           {path: decode(self.new[path]) for path in styles}, own)
        return errors, notes


def theme_folder(install: Path, theme: str) -> Path:
    folder = install / "theme" / theme
    if not THEME_ID.match(theme) or theme == SOURCE:
        raise UpgradeError(f"복제해 만든 테마의 폴더 이름을 적어 주세요: {theme}")
    if not (folder / "theme.config.php").is_file():
        raise UpgradeError(f"테마가 없습니다: {folder}")
    return folder


def plan(folder: Path, work: Path, commit: str) -> list[str]:
    if work.exists():
        raise UpgradeError(f"작업 폴더가 이미 있어 덮어쓰지 않습니다: {work}\n이어서 하려면 apply 를, 새로 하려면 그 폴더를 옮기거나 --work 로 다른 폴더를 적으세요")
    old_ids = frame_at(commit) if commit else recorded_frame(folder)
    if not old_ids:
        raise UpgradeError("이 테마에는 어느 틀로 만들었는지 적혀 있지 않습니다. 테마를 만들거나 마지막으로 틀을 얹은 때의 커밋을 --from 으로 알려 주세요"
                           "(git log --oneline -- assets/frame)")
    upgrade = Upgrade(files_in(folder), old_ids)
    if not upgrade.ready:
        return [*describe(upgrade.report), "새 틀에서 넣을 것이 없습니다" if upgrade.report else "새 틀에서 바뀐 것이 없습니다"]
    errors, notes = upgrade.checks()

    # 다 만든 뒤에 이름을 바꾼다. 중간에 멈춰도 반쪽짜리 작업 폴더가 남지 않는다
    building = work.with_name(f".{work.name}.{os.getpid()}")
    try:
        shutil.copytree(folder, building / "before")
        for path, data in upgrade.ready.items():
            put_file(building / "ready" / path, data)
        unsettled = [path for path, data in upgrade.ready.items() if is_text(path) and merge_frame.has_conflict(decode(data))]
        planned = {"theme": folder.name, "conflicts": unsettled, "old": old_ids, "new": upgrade.new_ids}
        write_text(building / PLAN_FILE, json.dumps(planned, ensure_ascii=False, indent=1) + "\n")
        if unsettled:
            write_text(building / CONFLICT_FILE, "".join(describe_conflicts(path, decode(upgrade.ready[path])) for path in unsettled))
        building.rename(work)
    finally:
        shutil.rmtree(building, ignore_errors=True)

    sections = upgrade.report | ({"고쳐야 넣을 수 있는 것": errors} if errors else {}) | ({"살펴볼 것": notes} if notes else {})
    todo = f". 틀이 바꾼 줄은 {CONFLICT_FILE} 에 있습니다. ready/ 에서 충돌 표시를 고친 뒤 apply 하세요" if unsettled else ""
    return [*describe(sections), "", f"작업 폴더: {work}", f"정해야 할 파일 {len(unsettled)}개{todo}"]


def describe(sections: dict[str, list[str]]) -> list[str]:
    return [line for title, items in sections.items() for line in (f"[{title}] {len(items)}", *(f"  {item}" for item in items))]


def describe_conflicts(path: str, text: str) -> str:
    changes = merge_frame.frame_changes(text)
    return "".join(f"== {path} ({order}/{len(changes)})\n" + "".join(line + "\n" for line in lines) + "\n" for order, lines in enumerate(changes, 1))


def conflicted(work: Path) -> list[str]:
    """아직 정하지 않은 파일. 충돌이 있던 파일은 가운데 줄(=======)만 남은 것도 찾는다."""
    had = json.loads((work / PLAN_FILE).read_text(encoding="utf-8"))["conflicts"]
    return [path for path, data in files_in(work / "ready").items() if is_text(path)
            and (merge_frame.has_conflict(decode(data)) or (path in had and "=======" in decode(data).split("\n")))]


def put_file(target: Path, data: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    waiting = target.with_name(f".{target.name}.{os.getpid()}")
    waiting.write_bytes(data)
    os.replace(waiting, target)


def read_plan(folder: Path, work: Path) -> tuple[dict[str, bytes], dict[str, bytes]]:
    if not (work / PLAN_FILE).is_file():
        raise UpgradeError(f"작업 폴더가 없습니다. plan 을 먼저 하세요: {work}")
    planned = json.loads((work / PLAN_FILE).read_text(encoding="utf-8"))
    if planned["theme"] != folder.name:
        raise UpgradeError(f"이 작업 폴더는 다른 테마({planned['theme']})의 것입니다: {work}")
    before, ready = files_in(work / "before"), files_in(work / "ready")
    origin = json.loads(before.get(ORIGIN_FILE, b"{}")) | {FRAME_KEY: put_on(before, ready, planned["old"], planned["new"])}
    return before, joined(before, ready | {ORIGIN_FILE: encode(clone_theme.origin_text(origin))})


def put_on(before: dict[str, bytes], ready: dict[str, bytes], old: dict[str, str], new: dict[str, str]) -> dict[str, str]:
    """테마가 이제 어느 틀을 담고 있는가. ready 에서 지워 넣지 않은 파일은 옛 틀로 남겨 다음에 다시 알린다."""
    has_new = {path for path, blob in new.items() if path in ready or (path in before and clone_theme.blob_id(normal(path, before[path])) == blob)}
    return {path: new[path] if path in has_new else old[path] for path in sorted(new.keys() | old.keys()) if path in has_new or path in old}


def refuse_changed(now: dict[str, bytes], expected: list[dict[str, bytes]], message: str) -> None:
    """파일마다 expected 가운데 하나와 같아야 한다."""
    paths = sorted(now.keys() | {path for files in expected for path in files})
    if changed := [path for path in paths if all(files.get(path) != now.get(path) for files in expected)]:
        raise UpgradeError(f"{message}: {', '.join(changed[:10])}")


def find_php(given: str | None) -> str | None:
    return given or shutil.which("php")


def lint(php: str, folder: Path, paths: list[str]) -> list[str]:
    try:
        with ThreadPoolExecutor(WORKERS) as pool:
            done = list(pool.map(lambda path: subprocess.run([php, "-l", str(folder / path)], capture_output=True), paths))
    except OSError as error:
        raise UpgradeError(f"PHP 를 실행하지 못했습니다: {php} ({error.strerror})") from error
    return [f"PHP 문법 오류: {path}" for path, result in zip(paths, done) if result.returncode]


def refuse_live(folder: Path, work: Path, before: dict[str, bytes], after: dict[str, bytes], site: str) -> None:
    """켜진 테마면 같은 것을 넣은 사본이 있어야 지나간다. 켜졌는지 알 수 없어도 멈춘다."""
    if not site:
        raise UpgradeError("지금 켜진 테마인지 확인해야 합니다. 실제 사이트의 주소를 --site 로 알려 주세요. 사본에 먼저 넣으려면 --as 를 쓰세요")
    live = look_at(site)
    style = next((path for path in sorted(before) if path.startswith("css/") and path.endswith(".css")), None)
    if not style or not live.serves(f"theme/{folder.name}/{style}", before[style]):
        raise UpgradeError(f"이 설치 폴더의 사이트가 아닙니다. {site} 에서 이 테마의 파일을 찾지 못했습니다: theme/{folder.name}/{style or 'css/'}")
    if folder.name not in live.themes:
        return
    copy_name = json.loads((work / PLAN_FILE).read_text(encoding="utf-8")).get(COPY_KEY, "")
    copy = folder.with_name(copy_name) if copy_name else None
    if not copy or not copy.is_dir():
        raise UpgradeError(f"지금 사이트에 켜져 있는 테마입니다: {folder.name}\n--as {folder.name}-next 로 사본에 먼저 넣고, 미리보기로 검사한 뒤 다시 하세요. 그 이름의 옛 사본이 있으면 먼저 지우세요")
    refuse_changed(files_in(copy), [after], f"사본({copy_name})이 지금 넣을 것과 달라 멈췄습니다. 사본을 지우고 --as 로 다시 만들어 검사하세요")


def apply(folder: Path, work: Path, copy_name: str, php: str | None, site: str) -> list[str]:
    if not php:
        raise UpgradeError("PHP 를 찾지 못해 문법을 검사할 수 없습니다. 그 사이트가 쓰는 php 실행 파일을 --php 로 알려 주세요")
    before, after = read_plan(folder, work)
    ready = work / "ready"
    unsettled = conflicted(work)
    problems = [f"충돌 표시가 남아 있습니다: {path}" for path in unsettled]
    problems += merge_frame.check_functions(texts(before), texts(after))[0]
    problems += lint(php, ready, [path for path in files_in(ready) if path.endswith(".php") and path not in unsettled])
    if problems:
        raise UpgradeError("\n".join([*problems, f"고칠 곳: {ready}"]))
    refuse_changed(files_in(folder), [before], "plan 을 한 뒤에 테마가 바뀌어 멈췄습니다. 넣다가 끊긴 것이면 undo 를 먼저 하세요")

    target = folder
    if copy_name:
        target = folder.with_name(copy_name)
        if not THEME_ID.match(copy_name) or target.exists():
            raise UpgradeError(f"새 폴더 이름이 아니라 복사하지 않습니다: {copy_name}")
        building = target.with_name(f".{copy_name}.{os.getpid()}")
        try:
            for path, data in after.items():
                put_file(building / path, data)
            building.rename(target)
        finally:
            shutil.rmtree(building, ignore_errors=True)
        planned = json.loads((work / PLAN_FILE).read_text(encoding="utf-8")) | {COPY_KEY: copy_name}
        write_text(work / PLAN_FILE, json.dumps(planned, ensure_ascii=False, indent=1) + "\n")
    else:
        refuse_live(folder, work, before, after, site)
        try:
            write_changes(folder, before, after)
        except BaseException:
            write_changes(folder, files_in(folder), before)
            raise
    count = sum(before.get(path) != data for path, data in after.items())
    return [f"넣었습니다: {target} (파일 {count}개)",
            "이제 check_theme.py 와 check_site.py 로 검사하고 compare_shots.py 로 앞의 화면과 견주세요"]


def write_changes(folder: Path, now: dict[str, bytes], wanted: dict[str, bytes]) -> None:
    for path, data in wanted.items():
        if now.get(path) != data:
            put_file(folder / path, data)
    for path in now.keys() - wanted.keys():
        (folder / path).unlink()
        for parent in (folder / path).parents:
            if parent == folder or any(parent.iterdir()):
                break
            parent.rmdir()


def undo(folder: Path, work: Path) -> list[str]:
    before, after = read_plan(folder, work)
    now = files_in(folder)
    refuse_changed(now, [before, after], "apply 를 한 뒤에 테마가 바뀌어 멈췄습니다")  # 넣다가 끊겨 섞여 있어도 되돌린다
    write_changes(folder, now, before)
    return [f"넣기 전으로 되돌렸습니다: {folder}"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="이미 만든 테마에 새 틀을 얹는다")
    parser.add_argument("command", choices=("plan", "apply", "undo"))
    parser.add_argument("install", type=Path)
    parser.add_argument("theme")
    parser.add_argument("--work", type=Path, help="작업 폴더. 비우면 _workspace/upgrade/<테마>")
    parser.add_argument("--from", dest="commit", default="", help="plan: 옛 틀의 커밋")
    parser.add_argument("--as", dest="copy_name", default="", help="apply: 테마를 이 이름으로 복사한 것에 넣는다")
    parser.add_argument("--site", default="", help="apply: 실제 사이트의 주소. 켜진 테마인지 본다")
    parser.add_argument("--php", help="apply: 문법을 검사할 php 실행 파일")
    args = parser.parse_args(argv)
    use_utf8()
    try:
        folder = theme_folder(args.install.resolve(), args.theme)
        work = (args.work or WORK / args.theme).resolve()
        if args.command == "plan":
            lines = plan(folder, work, args.commit)
        elif args.command == "apply":
            lines = apply(folder, work, args.copy_name, find_php(args.php), args.site)
        else:
            lines = undo(folder, work)
    except (UpgradeError, LiveThemeError) as error:
        print(error, file=sys.stderr)
        return 1
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
