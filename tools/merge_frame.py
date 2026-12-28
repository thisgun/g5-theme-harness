"""옛 틀, 새 틀, 테마의 파일을 견주어 합친다. upgrade_theme.py 가 쓴다. 파일을 읽거나 쓰지 않는다.

틀이 고친 것은 받고, 테마가 바꾼 것은 지킨다. 스타일은 속성 하나씩 견주고, 둘 다 바꾼 속성은 테마의 값을 남기고 알린다.
PHP 와 스크립트는 뜻을 알 수 없으므로 겹친 곳에 충돌 표시를 남겨 사람이 정하게 한다.
"""
from __future__ import annotations

import difflib
import re
import subprocess
import tempfile
from collections import Counter
from pathlib import Path
from typing import NamedTuple

MINE, OLD, NEW = "테마", "옛 틀", "새 틀"
CONFLICT = re.compile(rf"^<<<<<<< {MINE}\n(.*?)^\|\|\|\|\|\|\| {OLD}\n(.*?)^=======\n(.*?)^>>>>>>> {NEW}\n?", re.S | re.M)
MARKER = re.compile(rf"^(?:<<<<<<< {MINE}|\|\|\|\|\|\|\| {OLD}|>>>>>>> {NEW})$", re.M)
# 한 줄짜리 규칙: 선택자, 속성들. 한 줄짜리 @media 안에 규칙이 하나인 것도 읽는다
RULE_LINE = re.compile(r"^\s*((?:@media[^{}]*\{\s*)?[^{}@/][^{}]*?)\s*\{([^{}]*)\}(?:\s*\})?\s*(?:/\*[^*]*\*/)?\s*$")
# 색·간격 토큰 한 줄. 이름(--)이 다르면 적은 차례와 상관이 없다
TOKEN_LINE = re.compile(r"^\s*(--[\w-]+)\s*:\s*([^;{}]*);\s*(?:/\*[^*]*\*/)?\s*$")
COMMENT_LINE = re.compile(r"^\s*(?:/\*(?:(?!\*/).)*\*/\s*)*$")
# 문자열을 먼저 읽어야 그 안의 // 와 /* 를 설명으로 보지 않는다
QUOTED = r"""('(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*")"""
STYLE_COMMENT = re.compile(QUOTED + r"|/\*.*?(?:\*/|\Z)", re.S)
CODE_COMMENT = re.compile(QUOTED + r"|/\*.*?(?:\*/|\Z)|(?<!\S)//[^\n]*", re.S)
SEMICOLON = re.compile(r";(?![^(]*\))")
SIDES = {"top", "right", "bottom", "left"}
STANDALONE = {"border-collapse", "border-spacing"}  # 이름만 비슷하고 border 에 들어 있지 않은 속성
# 줄여 쓴 속성과, 이름으로는 알 수 없는 그 안의 속성
SHORTHANDS = {"inset": SIDES, "font": {"line-height"}, "gap": {"row-gap", "column-gap"}, "place-items": {"align-items", "justify-items"},
              "place-content": {"align-content", "justify-content"}, "place-self": {"align-self", "justify-self"},
              "flex-flow": {"flex-direction", "flex-wrap"}, "grid-area": {"grid-row", "grid-column", "grid-row-start", "grid-row-end", "grid-column-start", "grid-column-end"}}
FUNCTION = re.compile(r"^[ \t]*function\s+&?(gt_\w+)\s*\((.*?)\)\s*\{", re.M | re.S)
CALL = re.compile(r"(?<![\w$>:'\"])(?<!function )(gt_\w+)\s*\(")
# 이름을 글자로 넘겨 부르는 것
CALLBACK = re.compile(r"\b(?:array_\w+|u\w*sort|call_user_func\w*|preg_replace_callback|add_event|add_replace)\s*\([^;]*?['\"](gt_\w+)['\"]")
CLASS_NAME = re.compile(r"\.(gt-[\w-]+)")


class Merged(NamedTuple):
    text: str
    conflicts: int
    notes: list[str]


class Rule(NamedTuple):
    line: str
    key: str  # 선택자. 빈 줄과 설명 줄은 빈 글자
    values: dict[str, str]


class UnreadableError(Exception):
    """안전하게 나눠 읽을 수 없는 스타일. 사람이 합친다."""


def merge_text(name: str, mine: str, old: str, new: str) -> Merged:
    is_style = name.endswith(".css")
    notes: list[str] = []

    joined = merge_lines(mine, old, new)
    moved = moved_rules(old, new) if is_style else set()

    def settle(hunk: re.Match[str]) -> str:
        inside = ends_in_comment(theme_side(joined[:hunk.start()]), is_style)
        settled = settle_hunk(hunk[1], hunk[2], hunk[3], is_style, inside, moved)
        if settled is None:
            return hunk[0]
        notes.extend(settled[1])
        return settled[0]

    text = CONFLICT.sub(settle, joined)
    return Merged(text, len(CONFLICT.findall(text)), notes)


def merge_lines(mine: str, old: str, new: str) -> str:
    with tempfile.TemporaryDirectory() as folder:
        paths = [Path(folder, name) for name in ("mine", "old", "new")]
        for path, text in zip(paths, (mine, old, new)):
            path.write_bytes(encode(text))
        labels = [part for label in (MINE, OLD, NEW) for part in ("-L", label)]
        done = subprocess.run(["git", "merge-file", "-p", "--diff3", *labels, *map(str, paths)], capture_output=True)
    if done.returncode < 0 or done.returncode > 127:  # 그 아래는 충돌의 수다
        raise RuntimeError(f"git merge-file 이 실패했습니다: {done.stderr.decode('utf-8', 'replace').strip()}")
    return decode(done.stdout)


def decode(data: bytes) -> str:
    """UTF-8 이 아닌 글자가 섞여 있어도 그대로 되돌릴 수 있게 읽는다."""
    return data.decode("utf-8", "surrogateescape").replace("\r\n", "\n")


def encode(text: str) -> bytes:
    return text.encode("utf-8", "surrogateescape")


def has_conflict(text: str) -> bool:
    return bool(MARKER.search(text))


def theme_side(text: str) -> str:
    """아직 정하지 않은 충돌을 테마의 것으로 읽는다."""
    return CONFLICT.sub(lambda hunk: hunk[1], text)


def frame_changes(text: str) -> list[list[str]]:
    """남은 충돌마다 틀이 실제로 바꾼 줄. 테마가 크게 새로 쓴 곳은 충돌이 길어 이것부터 보는 편이 빠르다."""
    return [[f"{line[0]} {line[1:]}" for line in difflib.unified_diff(hunk[2].splitlines(), hunk[3].splitlines(), lineterm="", n=0)
             if not line.startswith(("---", "+++", "@@"))] for hunk in CONFLICT.finditer(text)]


def without_comments(text: str, is_style: bool = False) -> str:
    return (STYLE_COMMENT if is_style else CODE_COMMENT).sub(lambda found: found[1] or " ", text)


def ends_in_comment(text: str, is_style: bool) -> bool:
    """여기까지 읽었을 때 아직 닫히지 않은 설명 안인가."""
    last = None
    for last in (STYLE_COMMENT if is_style else CODE_COMMENT).finditer(text):
        pass
    return bool(last) and last[0].startswith("/*") and not last[0].endswith("*/")


def is_comment_body(text: str) -> bool:
    """여러 줄 설명의 가운데 토막(* 로 시작하는 줄들)인가."""
    body = text.strip()
    return all(line.lstrip().startswith("*") for line in body.splitlines()) and "*/" not in body.removesuffix("*/")


def bare(text: str, is_style: bool) -> list[str]:
    """설명, 빈 줄, 들여쓰기를 뺀 줄."""
    return [line.strip() for line in without_comments(text, is_style).splitlines() if line.strip()]


def settle_hunk(mine: str, old: str, new: str, is_style: bool, inside: bool, moved: set[str]) -> tuple[str, list[str]] | None:
    """겹친 곳을 스스로 정할 수 있으면 (글, 알릴 것), 아니면 None. inside 는 여러 줄 설명의 안에서 시작하는가."""
    if inside:
        return (mine, []) if all(map(is_comment_body, (mine, old, new))) else None
    bare_mine, bare_old, bare_new = (bare(text, is_style) for text in (mine, old, new))
    if bare_old == bare_new or bare_mine == bare_new:
        return mine, []
    if bare_mine == bare_old:
        return new, []
    if not is_style:
        return None
    try:
        rules = [read_rules(text) for text in (mine, old, new)]
        if moved & ({rule.key for rule in rules[1]} ^ {rule.key for rule in rules[2]}):
            return None
        return merge_rules(*rules)
    except UnreadableError:
        only_added = not bare_old and is_whole_rules(mine) and is_whole_rules(new)
        return (new + mine, []) if only_added else None  # 테마의 규칙이 뒤라야 같은 곳에서 이긴다


def is_whole_rules(text: str) -> bool:
    """처음부터 끝까지 온전한 규칙만 있는 스타일인가. 규칙의 속성 몇 줄이나 괄호 한쪽은 아니다."""
    depth = 0
    for mark in re.findall(r"[{};]", STYLE_COMMENT.sub(" ", text)):
        depth += {"{": 1, "}": -1, ";": 0}[mark]
        if depth < 0 or mark == ";" and depth == 0:
            return False
    return depth == 0 and "}" in text


def moved_rules(old: str, new: str) -> set[str]:
    """틀이 다른 자리로 옮겼을 수 있는 규칙: 파일 전체에서 센 수가 그대로인 선택자."""
    was, now = (Counter(found[1] for line in text.splitlines() if (found := RULE_LINE.match(line))) for text in (old, new))
    return {key for key in was if was[key] == now[key]}


def read_rules(text: str) -> list[Rule]:
    rules: list[Rule] = []
    for line in text.splitlines():
        if COMMENT_LINE.match(line):
            rules.append(Rule(line, "", {}))
            continue
        token = TOKEN_LINE.match(line)
        found = token or RULE_LINE.match(line)
        if not found or any(rule.key == found[1] for rule in rules):
            raise UnreadableError(line)
        rules.append(Rule(line, found[1], {found[1]: found[2].strip()} if token else read_values(found[2])))
    return rules


def read_values(body: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for part in SEMICOLON.split(without_comments(body, is_style=True)):
        if not part.strip():
            continue
        name, colon, value = part.partition(":")
        if not colon or name.strip() in values:
            raise UnreadableError(part)
        values[name.strip()] = value.strip()
    return values


def merge_rules(mine: list[Rule], old: list[Rule], new: list[Rule]) -> tuple[str, list[str]]:
    was = {rule.key: rule for rule in old if rule.key}
    now = {rule.key: rule for rule in new if rule.key}
    have = {rule.key: rule for rule in mine if rule.key}
    orders = [[key for key in side if key in was and key in now and key in have and not key.startswith("--")] for side in (have, was, now)]
    if orders[0] != orders[1] or orders[1] != orders[2]:
        raise UnreadableError("규칙의 차례가 다르다")
    notes = [f"테마가 빼거나 옮긴 규칙을 틀이 고쳤습니다: {key}" for key in was if key not in have and key in now and now[key].values != was[key].values]
    # 틀이 더한 규칙은 새 틀에서 앞에 있던 규칙 바로 뒤에 둔다. 앞의 규칙은 덮고, 그 뒤의 테마 규칙에는 진다
    added: dict[str, list[str]] = {"": []}
    place = ""
    for key, rule in now.items():
        if key in have:
            place = key
        elif key not in was:
            added.setdefault(place, []).append(rule.line)
    lines = added[""]
    for rule in mine:
        if not rule.key or (rule.key not in was and rule.key not in now):
            lines.append(rule.line)
        elif rule.key not in now:
            if rule.values != was[rule.key].values:
                lines.append(rule.line)
                notes.append(f"틀에서 없어진 규칙이지만 테마가 고친 것이라 남깁니다: {rule.key}")
        else:
            before = was[rule.key].values if rule.key in was else {}
            values, kept = merge_values(rule.key, rule.values, before, now[rule.key].values)
            notes += kept
            lines.append(rule.line if values == rule.values else now[rule.key].line if values == now[rule.key].values else write_rule(rule, values))
        lines += added.get(rule.key, []) if rule.key else []
    return "".join(line + "\n" for line in lines), notes


def merge_values(key: str, mine: dict[str, str], old: dict[str, str], new: dict[str, str]) -> tuple[dict[str, str], list[str]]:
    by_theme = {name for name in mine | old if mine.get(name) != old.get(name)}
    by_frame = {name for name in new | old if new.get(name) != old.get(name)}
    if any(overlaps(one, two) for one in by_theme for two in by_frame):
        raise UnreadableError(key)
    notes = [f"둘 다 바꿔 테마의 값을 남깁니다: {key} {{ {name}: {mine.get(name, '없음')} }} (새 틀은 {new.get(name, '없음')})"
             for name in [*new, *(name for name in old if name not in new)]
             if name in by_theme & by_frame and mine.get(name) != new.get(name)]
    taken = by_frame - by_theme
    values = {name: new[name] if name in taken else value for name, value in mine.items() if name not in taken or name in new}
    values |= {name: new[name] for name in new if name in taken}
    if list(new.items()) != list(old.items()) and not keeps_order(values, mine, new):
        raise UnreadableError(key)
    return values, notes


def keeps_order(values: dict[str, str], mine: dict[str, str], new: dict[str, str]) -> bool:
    """서로 덮는 속성의 앞뒤가 테마와 새 틀에서 모두 같은가."""
    def order(side: dict[str, str], one: str, two: str) -> bool | None:
        return list(side).index(one) < list(side).index(two) if one in side and two in side else None

    pairs = [(one, two) for one in values for two in values if list(values).index(one) < list(values).index(two) and overlaps(one, two)]
    return all({order(mine, *pair), order(new, *pair)} - {None} == {True} for pair in pairs)


def overlaps(one: str, two: str) -> bool:
    """줄여 쓴 속성(padding)과 풀어 쓴 속성(padding-top)처럼 뒤에 적은 것이 앞의 것을 덮는가. 모르면 덮는다고 본다."""
    if one == two or {one, two} & STANDALONE:
        return False
    if "radius" in one or "radius" in two:
        return one.endswith("radius") and two.endswith("radius") and "border-radius" in (one, two)
    if two in SHORTHANDS.get(one, ()) or one in SHORTHANDS.get(two, ()) or "all" in (one, two):
        return True
    (root, _, rest), (other_root, _, other_rest) = one.partition("-"), two.partition("-")
    if root == other_root and root in ("margin", "padding", "border", "inset"):
        sides = {rest.partition("-")[0], other_rest.partition("-")[0]}
        return not (len(sides) == 2 and sides <= SIDES)
    return one.startswith(two + "-") or two.startswith(one + "-")


def write_rule(rule: Rule, values: dict[str, str]) -> str:
    start, end = RULE_LINE.match(rule.line).span(2)
    body = " ".join(f"{name}: {value};" for name, value in values.items())
    return f"{rule.line[:start]} {body} {rule.line[end:]}"


def functions(files: dict[str, str]) -> dict[str, list[tuple[str, str]]]:
    """틀과 테마의 함수(gt_)가 있는 파일과 인자."""
    found: dict[str, list[tuple[str, str]]] = {}
    for path, text in files.items():
        for name, arguments in FUNCTION.findall(without_comments(text)) if path.endswith(".php") else []:
            found.setdefault(name, []).append((path, " ".join(arguments.split())))
    return found


def calls(files: dict[str, str]) -> dict[str, list[str]]:
    """부르는 함수마다 그 파일."""
    found: dict[str, list[str]] = {}
    for path, text in files.items():
        if path.endswith(".php"):
            code = without_comments(text)
            for name in {*CALL.findall(code), *CALLBACK.findall(code)}:
                found.setdefault(name, []).append(path)
    return found


def check_functions(before: dict[str, str], after: dict[str, str]) -> tuple[list[str], list[str]]:
    """사이트를 멈추게 할 것(오류)과 살펴볼 것(알림). 처음부터 그랬던 것은 세지 않는다."""
    was, now = functions(before), functions(after)
    errors = [f"같은 함수가 두 번 있습니다: {name}() — {', '.join(path for path, _ in places)}"
              for name, places in now.items() if len(places) > max(1, len(was.get(name, [])))]
    was_missing = calls(before).keys() - was.keys()
    errors += [f"없는 함수를 부릅니다: {name}() — {', '.join(callers)}"
               for name, callers in sorted(calls(after).items()) if name not in now and name not in was_missing]
    untouched = calls({path: text for path, text in after.items() if before.get(path) == text})
    notes = []
    for name in was.keys() & now.keys():
        if len(was[name]) == len(now[name]) == 1 and was[name][0][1] != now[name][0][1] and name in untouched:
            notes.append(f"인자가 바뀐 함수를 부릅니다: {name}({now[name][0][1]}) — {', '.join(untouched[name])}")
    return errors, sorted(notes)


def check_classes(old: dict[str, str], new: dict[str, str], own: dict[str, str]) -> list[str]:
    """틀이 새로 쓰기 시작한 이름을 테마의 스타일이 이미 쓰고 있으면 틀의 모양이 테마의 구역에 섞인다."""
    def names(files: dict[str, str]) -> set[str]:
        return {name for text in files.values() for name in CLASS_NAME.findall(without_comments(text, is_style=True))}

    added = names(new) - names(old)
    return [f"틀이 새로 쓰는 이름을 테마도 씁니다: {', '.join(sorted(shared))} — {path}"
            for path, text in own.items() if (shared := added & names({path: text}))]
