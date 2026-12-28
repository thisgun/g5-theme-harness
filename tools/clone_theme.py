"""그누보드5 기본 테마를 새 이름으로 복제하고, 반응형 틀(머리·꼬리·홈·색·글꼴·움직임)을 얹는다.

    python tools/clone_theme.py <설치 폴더> <새 테마 폴더 이름> --name "테마 이름" [--maker "만든 이"]

- `theme/basic` 은 읽기만 한다. 코어 파일과 DB, 관리자 설정은 건드리지 않는다.
- 새 테마는 화면 하나로 PC 와 휴대폰을 모두 보여 준다. 그래서 `mobile/` 은 복제하지 않는다.
- 복제할 때의 원본 해시를 `origin.json` 에 남긴다. 그누보드5 를 올린 뒤 check_theme 이 원본이 바뀐 파일을 알려 준다.
- 틀의 파일도 함께 적어 둔다. 틀이 바뀐 뒤 upgrade_theme 이 이것으로 옛 틀을 찾는다.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

from console import use_utf8

FRAME = Path(__file__).resolve().parent.parent / "assets" / "frame"
SOURCE = "basic"
ORIGIN_FILE = "origin.json"
THEME_ID = re.compile(r"^[a-z0-9][a-z0-9_-]{1,49}$")
SKIPPED_DIRS = {"mobile"}
SKIPPED_FILES = {"css/mobile.css", "css/mobile_shop.css", "screenshot.png"}
TEXT_FILES = {".css", ".js", ".php", ".txt", ".html", ".svg"}
STYLES = ["gt.tokens.css", "gt.frame.css", "gt.inner.css", "gt.tone.css", "gt.motion.css"]
SCRIPTS = ["gt.frame.js", "gt.reveal.js"]
FONT_CSS = "https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css"
# 원본 스타일에 박힌 파란색을 테마의 색 변수로 바꾼다. 값은 css/gt.tokens.css 에서 정한다
COLORS = {
    "var(--gt-accent)": ["#3a8afd", "#3b8afc"],
    "var(--gt-accent-strong)": ["#1471f6", "#2172f8", "#1c70e9", "#2375eb", "#2176f1", "#253dbe", "#4158d1", "#558ab7"],
    "var(--gt-accent-soft)": ["#edf3fc", "#eff5ff", "#e2eaf6", "#d6e9ff", "#bed4f4", "#9ed4ff"],
}
# 흰 바탕, 회색 글자, 옅은 선도 토큰으로 바꾼다. 그래야 바탕에 색이 돌거나 어두운 화면에서 흰 상자와 묻힌 글자가 남지 않는다.
# 값은 (이 밝기 이상, 바꿀 이름)이고 밝은 쪽부터 본다. None 은 그대로 둔다: 어두운 바탕과 그 위의 밝은 글자는 짝이라 함께 남겨야 한다
NEUTRALS = {
    "color": [(0xd0, None), (0x60, "--gt-ink-2"), (0, "--gt-ink")],
    "background": [(0xfa, "--gt-raised"), (0xf0, "--gt-surface-2"), (0xd8, "--gt-surface-3"), (0, None)],
    "border": [(0xfa, "--gt-raised"), (0x98, "--gt-line"), (0x60, "--gt-line-strong"), (0, "--gt-ink")],
}
# 모서리는 원본의 값을 그대로 두되 토큰보다 크지 않게 한다. 기본 모습은 같고, 각진 시안에서 토큰을 0 으로 두면 스킨도 각진다
CORNERS = [(6, "--gt-radius-s"), (8, "--gt-radius"), (9999, "--gt-radius-pill")]
CORNER = re.compile(r"(border(?:-(?:top|bottom)-(?:left|right))?-radius\s*:)([^;}]*)", re.I)
PIXELS = re.compile(r"(?<![\w.])([1-9]\d*)px")
NEUTRAL_SPREAD = 20  # 빨강·초록·파랑의 차이가 이보다 작으면 회색으로 본다
RULE = re.compile(r"\{([^{}]*)\}")
PAINT = re.compile(r"(?<![\w-])(color|background|border)((?:-(?:top|right|bottom|left))?(?:-color)?\s*:)([^;]*)", re.I)
HEX = re.compile(r"#(?:[0-9a-f]{6}|[0-9a-f]{3})\b", re.I)
WHITE_TEXT = re.compile(r"(?<![\w-])(color\s*:\s*)#fff(?:fff)?\b", re.I)
ON_ACCENT = re.compile(r"background[\w-]*\s*:[^;]*var\(--gt-accent(?:-strong)?\)")
NO_LINK = "0"
STYLE_ORDER = 100  # 스킨의 스타일(0~20)보다 뒤에 온다


class CloneError(Exception):
    """사용자에게 그대로 보여 줄 문제."""


def digest(path: Path) -> str:
    # 줄바꿈만 다른 사본을 바뀐 파일로 보지 않는다
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def blob_id(data: bytes) -> str:
    """git 이 이 내용에 붙이는 번호. 저장소의 기록에서 그때의 파일을 다시 꺼낼 수 있다."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def origin_text(origin: dict) -> str:
    return json.dumps(origin, ensure_ascii=False, indent=1) + "\n"


def replace_once(text: str, old: str, new: str, what: str) -> str:
    if text.count(old) != 1:
        raise CloneError(f"원본의 모양이 달라 고치지 못했습니다({what}). 그누보드5 판을 확인하세요")
    return text.replace(old, new)


def patch_config(text: str) -> str:
    """화면을 하나로 쓴다고 알리고, 관리자가 테마를 켤 때 회원·쇼핑몰 스킨도 이 테마의 것으로 바꿀지 묻게 한다."""
    # 이 값이 있어야 휴대폰에서도 이 테마의 화면이 나온다
    text = replace_once(text, "define('G5_THEME_DEVICE', '')", "define('G5_THEME_DEVICE', 'pc')", "theme.config.php 의 G5_THEME_DEVICE")
    text, count = re.subn(r"('set_default_skin'\s*=>\s*)false", r"\1true", text)
    if count != 1:
        raise CloneError("원본의 모양이 달라 고치지 못했습니다(theme.config.php 의 set_default_skin). 그누보드5 판을 확인하세요")
    # 테마에 mobile 폴더가 없으므로 휴대폰용 스킨 설정은 건드리지 않게 비운다(비운 값은 코어가 건너뛴다)
    return re.sub(r"('(?:cf_mobile_\w+_skin|qa_mobile_skin|de_shop_mobile_skin)'\s*=>\s*)'[^']*'", r"\1''", text)


def patch_head_sub(text: str) -> str:
    """원본 head.sub.php 에 화면 폭 설정과 틀의 스타일·스크립트를 더한다. 나머지는 원본 그대로다."""
    meta = (
        "// 반응형: 화면 하나로 모든 폭을 보여 준다\n"
        "echo '<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">'.PHP_EOL;\n"
        "echo '<meta name=\"format-detection\" content=\"telephone=no\">'.PHP_EOL;\n"
        "include G5_THEME_PATH.'/inc/theme.head.php'; // 밝은 화면과 어두운 화면\n\n"
        "if($config['cf_add_meta'])"
    )
    text = replace_once(text, "if($config['cf_add_meta'])", meta, "head.sub.php 의 cf_add_meta")
    lines = ["// 테마의 색·글꼴·틀. 스킨의 스타일 뒤에 온다"]
    lines.append(f"add_stylesheet('<link rel=\"stylesheet\" href=\"{FONT_CSS}\">', {STYLE_ORDER});")
    lines += [f"add_stylesheet('<link rel=\"stylesheet\" href=\"'.G5_THEME_CSS_URL.'/{name}\">', {STYLE_ORDER});" for name in STYLES]
    lines += [f"add_javascript('<script src=\"'.G5_THEME_JS_URL.'/{name}\" defer></script>', {STYLE_ORDER});" for name in SCRIPTS]
    anchor = "if(!defined('G5_IS_ADMIN'))\n    echo $config['cf_add_script'];"
    text = replace_once(text, anchor, "\n".join(lines) + "\n\n" + anchor, "head.sub.php 의 cf_add_script").rstrip()
    # 원본은 PHP 를 닫지 않고 끝난다. 닫고 끝나는 판에서는 다시 연다
    opening = "" if text.rfind("<?php") > text.rfind("?>") else "<?php "
    return text + f"\n{opening}include G5_THEME_PATH.'/inc/login.head.php'; // 로그인과 비밀번호 확인 화면의 머리\n"


def patch_tail_sub(text: str) -> str:
    """로그인 화면을 닫는 자리. 코어의 마지막 신호보다 앞이다."""
    event = "run_event('tail_sub');"
    return replace_once(text, event, "include G5_THEME_PATH.'/inc/login.tail.php'; " + event, "tail.sub.php 의 tail_sub")


def recolor(css: str) -> str:
    for variable, colors in COLORS.items():
        for color in colors:
            css = re.sub(rf"{color}\b", variable, css, flags=re.I)
    css = CORNER.sub(lambda m: m[1] + PIXELS.sub(lambda size: corner(int(size[1])), m[2]), css)
    return RULE.sub(lambda rule: "{" + recolor_rule(rule[1]) + "}", css)


def corner(size: int) -> str:
    return f"min({size}px, var({next(name for limit, name in CORNERS if size <= limit)}))"


def recolor_rule(body: str) -> str:
    """규칙 하나의 무채색을 바꾼다. 강조색 바탕 위의 흰 글자는 강조색과 짝이 되는 이름으로 바꾼다."""
    if ON_ACCENT.search(body):
        body = WHITE_TEXT.sub(r"\1var(--gt-on-accent)", body)
    return PAINT.sub(lambda m: m[1] + m[2] + HEX.sub(lambda color: neutral(m[1].lower(), color[0]), m[3]), body)


def neutral(kind: str, color: str) -> str:
    digits = color[1:] if len(color) == 7 else "".join(c * 2 for c in color[1:])
    channels = [int(digits[i:i + 2], 16) for i in (0, 2, 4)]
    if max(channels) - min(channels) > NEUTRAL_SPREAD:
        return color
    name = next(name for floor, name in NEUTRALS[kind] if sum(channels) / 3 >= floor)
    return f"var({name})" if name else color


def patch_readme(text: str, name: str, maker: str) -> str:
    """관리자 테마 목록에 나오는 이름. 라이선스 줄은 원본(LGPL 2.1) 그대로 둔다.

    코어는 여덟 줄에 모두 값이 있다고 믿고 읽어, 빈 줄이 하나라도 있으면 관리자 화면에 PHP 경고를 낸다.
    주소 자리의 0 은 PHP 에서 거짓이라 「링크 없음」이 된다."""
    fields = {"Theme Name": name, "Theme URI": NO_LINK, "Maker": maker.strip() or "-", "Maker URI": NO_LINK, "Version": "1.0.0",
              "Detail": "그누보드5 기본 테마(베이직)를 바탕으로 만든 반응형 테마입니다."}
    for key, value in fields.items():
        text, count = re.subn(rf"^{key}:.*$", lambda _: f"{key}: {value}", text, count=1, flags=re.M)
        if count != 1:
            raise CloneError(f"원본 readme.txt 에 {key} 줄이 없습니다")
    if "LESSER GENERAL PUBLIC LICENSE" not in text:
        raise CloneError("원본 readme.txt 에 라이선스 줄이 없습니다")
    return text


PATCHES = {"theme.config.php": patch_config, "head.sub.php": patch_head_sub, "tail.sub.php": patch_tail_sub}


def source_files(source: Path) -> list[str]:
    found = (p.relative_to(source) for p in source.rglob("*") if p.is_file())
    return sorted(p.as_posix() for p in found if p.parts[0] not in SKIPPED_DIRS and p.as_posix() not in SKIPPED_FILES)


def frame_files() -> list[str]:
    return sorted(p.relative_to(FRAME).as_posix() for p in FRAME.rglob("*") if p.is_file())


def g5_version(install: Path) -> str:
    text = (install / "version.php").read_text(encoding="utf-8") if (install / "version.php").is_file() else ""
    found = re.search(r"define\('G5_GNUBOARD_VER',\s*'([^']+)'\)", text)
    return found.group(1) if found else ""


def read_text(path: Path) -> str:
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def copy_file(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)


def clone(install: Path, theme: str, name: str, maker: str) -> Path:
    source = install / "theme" / SOURCE
    target = install / "theme" / theme
    if not THEME_ID.match(theme):
        raise CloneError("테마 폴더 이름은 영문 소문자로 시작하고 소문자, 숫자, -, _ 만 씁니다")
    if not (source / "head.sub.php").is_file():
        raise CloneError(f"원본 테마가 없습니다: {source}")
    if target.exists():
        raise CloneError(f"이미 있는 폴더라 덮어쓰지 않습니다: {target}")

    # 쓰기 전에 모두 고쳐 보고, 하나라도 맞지 않으면 아무것도 만들지 않는다
    files = source_files(source)
    patched = {path: patch(read_text(source / path)) for path, patch in PATCHES.items()}
    patched["readme.txt"] = patch_readme(read_text(source / "readme.txt"), name, maker)

    patched |= {path: recolor(read_text(source / path)) for path in files if path.endswith(".css")}

    # 다 만든 뒤에 이름을 바꾼다. 중간에 멈춰도 반쪽짜리 테마가 남지 않는다
    building = target.with_name(f".{theme}.{os.getpid()}")
    try:
        for path in files:
            if path in patched:
                write_text(building / path, patched[path])
            else:
                copy_file(source / path, building / path)
        for path in frame_files():
            # 저장소를 Windows 에서 받으면 틀의 줄바꿈이 CRLF 다. 원본 테마의 파일과 같은 LF 로 맞춘다
            if Path(path).suffix in TEXT_FILES:
                write_text(building / path, read_text(FRAME / path))
            else:
                copy_file(FRAME / path, building / path)
        origin = {"source": SOURCE, "version": g5_version(install), "files": {path: digest(source / path) for path in files},
                  "frame": {path: blob_id((building / path).read_bytes()) for path in frame_files()}}
        write_text(building / ORIGIN_FILE, origin_text(origin))
        building.rename(target)
    finally:
        if building.exists():
            shutil.rmtree(building)
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="그누보드5 기본 테마를 복제해 반응형 틀을 얹는다")
    parser.add_argument("install", type=Path)
    parser.add_argument("theme")
    parser.add_argument("--name", required=True)
    parser.add_argument("--maker", default="")
    args = parser.parse_args(argv)
    use_utf8()
    try:
        target = clone(args.install.resolve(), args.theme, args.name, args.maker)
    except CloneError as error:
        print(error, file=sys.stderr)
        return 1
    print(f"만들었습니다: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
