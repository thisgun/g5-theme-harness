"""새 테마의 파일을 검사한다. 읽기만 한다.

    python tools/check_theme.py <그누보드5 설치 폴더> <테마 폴더 이름> [--php <php 실행 파일>]

- 코어가 기대하는 자리(훅, 전역 변수, 마지막 처리)가 남아 있는지
- 관리자 테마 목록이 읽는 readme.txt 와 대표 그림
- 라이선스 줄, 로컬 주소, 명조 글꼴, 직접 접근 막기
- 복제한 뒤에 그누보드5 의 원본 테마가 바뀌었는지(보안 수정이 새 테마에는 저절로 오지 않는다)

오류가 하나라도 있으면 1 로 끝난다.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from clone_theme import ORIGIN_FILE, digest, read_text, source_files
from console import use_utf8
from php_text import has_code, without_comments

ERROR, WARN = "오류", "주의"
PAGE_COLOR = re.compile(r"--gt-surface:\s*([^;]+);")  # 첫 값이 밝은 화면의 것이다
LIGHT_PAGE, NEAR_WHITE = 200, 254  # 평균이 앞의 값보다 밝고 가장 어두운 채널이 뒤의 값보다 낮으면, 밝지만 흰색은 아니다

# 파일마다 꼭 남아 있어야 하는 것: (찾을 글, 없으면 무엇이 안 되는지). PHP 주석 안의 것은 세지 않고, 따옴표와 빈칸은 달라도 된다
CALLED_PARTS = [
    ("head.sub.php", "inc/login.head.php", "로그인 화면에 머리와 꼬리가 나오지 않습니다"),
    ("tail.sub.php", "inc/login.tail.php", "로그인 화면에 머리와 꼬리가 나오지 않습니다"),
    ("head.sub.php", "inc/theme.head.php", "어두운 화면으로 바뀌지 않습니다"),
]
REQUIRED = {
    "head.sub.php": [
        ('name="viewport"', "휴대폰에서 PC 화면이 축소되어 나옵니다"),
        ("cf_add_meta", "관리자가 넣은 메타 태그가 나오지 않습니다"),
        ("cf_add_script", "관리자가 넣은 스크립트가 나오지 않습니다"),
        ("head_css_url", "플러그인이 스타일을 바꾸는 훅이 끊깁니다"),
        ("var g5_url", "코어 스크립트가 쓰는 전역 변수가 없습니다"),
        ("jquery-1.12.4.min.js", "코어와 스킨의 스크립트가 돌지 않습니다"),
        ("/common.js", "코어의 공통 스크립트가 없습니다"),
        ("/wrest.js", "입력 칸 검사가 돌지 않습니다"),
    ],
    "tail.sub.php": [
        ("run_event('tail_sub')", "플러그인이 화면 끝에 넣는 훅이 끊깁니다"),
        ("html_end()", "스타일과 스크립트가 화면에 들어가지 않습니다"),
    ],
    "inc/header.php": [
        ("newwin.inc.php", "관리자가 만든 팝업레이어가 나오지 않습니다"),
        ('href="#container"', "본문 바로가기가 없습니다"),
    ],
    "inc/footer.php": [
        ("cf_analytics", "방문 분석 코드가 나오지 않습니다"),
        ("'privacy'", "개인정보처리방침 링크가 없습니다"),
    ],
    "head.php": [('id="container"', "코어가 본문을 찾는 이름이 없습니다")],
    "shop/shop.head.php": [('id="container"', "코어가 본문을 찾는 이름이 없습니다")],
}
# 코어(adm/admin.lib.php 의 get_theme_info)가 readme.txt 의 첫 줄부터 이 차례로 읽는다
README_LINES = ["Theme Name", "Theme URI", "Maker", "Maker URI", "Version", "Detail", "License", "License URI"]
PNG = b"\x89PNG\r\n\x1a\n"
LOCAL_ADDRESS = re.compile(r"https?://(?:localhost|127\.|192\.168\.|10\.\d)[^\s\"'<>]*", re.I)
SERIF = re.compile(r"font-family\s*:[^;}]*(?:(?<![\w-])serif|batang|바탕|myeongjo|명조|georgia|times)", re.I)
GUARD = re.compile(r"defined\(\s*['\"]_GNUBOARD_['\"]\s*\)|include_once\(\s*['\"][./]*_?common\.php")
TEXT_SUFFIXES = {".php", ".css", ".js"}


@dataclass(frozen=True)
class Finding:
    level: str
    code: str
    path: str
    detail: str


def check_required(theme: Path) -> list[Finding]:
    found = []
    for path, rules in REQUIRED.items():
        if not (theme / path).is_file():
            if path.startswith("shop/"):
                continue
            found.append(Finding(ERROR, "missing-file", path, "파일이 없습니다"))
            continue
        text = read_text(theme / path)
        found += [Finding(ERROR, "missing-hook", path, f"{needle} 이(가) 없습니다. {why}") for needle, why in rules if not has_code(text, needle)]
    for path, part, why in CALLED_PARTS:
        # 그 파일이 없는 옛 테마는 빼고, 새 틀의 파일만 옮기고 부르는 줄을 빠뜨린 테마를 잡는다
        if (theme / part).is_file() and (theme / path).is_file() and not has_code(read_text(theme / path), part):
            found.append(Finding(ERROR, "missing-hook", path, f"{part} 을(를) 부르지 않습니다. {why}"))
    return found


def check_config(theme: Path) -> list[Finding]:
    text = read_text(theme / "theme.config.php") if (theme / "theme.config.php").is_file() else ""
    if not has_code(text, "define('G5_THEME_DEVICE', 'pc')"):
        return [Finding(ERROR, "device", "theme.config.php", "G5_THEME_DEVICE 가 'pc' 가 아닙니다. 휴대폰에서 이 테마에 없는 모바일 화면을 찾습니다")]
    return []


def check_license(theme: Path) -> list[Finding]:
    text = read_text(theme / "readme.txt") if (theme / "readme.txt").is_file() else ""
    if "LESSER GENERAL PUBLIC LICENSE" not in text:
        return [Finding(ERROR, "license", "readme.txt", "기본 테마에서 온 파일이 있으므로 LGPL 2.1 표시를 남겨야 합니다")]
    return []


def check_admin_list(theme: Path) -> list[Finding]:
    """관리자 「테마설정」 목록이 읽는 이름과 대표 그림."""
    found = []
    lines = read_text(theme / "readme.txt").splitlines() if (theme / "readme.txt").is_file() else []
    padded = lines + [""] * len(README_LINES)
    if bad := [key for key, line in zip(README_LINES, padded) if not re.match(rf"{key}:.+", line.strip(), re.I)]:
        found.append(Finding(ERROR, "readme", "readme.txt", f"관리자 테마설정에 PHP 경고가 뜹니다. 값이 비었거나 차례가 다른 줄: {', '.join(bad)}. 주소가 없으면 0, 만든 이가 없으면 - 를 적으세요"))
    picture = theme / "screenshot.png"
    if not picture.is_file() or not picture.read_bytes().startswith(PNG):
        found.append(Finding(WARN, "screenshot", "screenshot.png", "관리자 테마설정에 대표 그림이 나오지 않습니다. 다 만든 뒤 tools/theme_image.py 로 찍으세요"))
    return found


def check_text(theme: Path) -> list[Finding]:
    found = []
    for file in sorted(p for p in theme.rglob("*") if p.is_file() and p.suffix in TEXT_SUFFIXES):
        path, text = file.relative_to(theme).as_posix(), file.read_text(encoding="utf-8", errors="replace")
        if local := LOCAL_ADDRESS.search(text):
            found.append(Finding(ERROR, "local-address", path, f"내 컴퓨터의 주소가 들어 있습니다: {local.group(0)}"))
        # sans-serif 는 고딕이다
        if file.suffix == ".css" and SERIF.search(text.replace("sans-serif", "")):
            found.append(Finding(WARN, "serif-font", path, "명조 글꼴을 씁니다. 글자는 모두 Pretendard 가 기본입니다"))
        if file.suffix == ".php" and not GUARD.search(without_comments(text)):
            found.append(Finding(ERROR, "direct-access", path, "주소로 바로 열 수 있습니다. 첫 줄에 _GNUBOARD_ 검사를 넣으세요"))
    return found


def check_page_color(theme: Path) -> list[Finding]:
    """밝은 화면의 바탕에 색이 돌면 대비가 충분해도 글이 바탕에 섞여 보인다. 처음부터 어두운 시안은 보지 않는다."""
    path = "css/gt.tokens.css"
    if not (theme / path).is_file():
        return []
    value = PAGE_COLOR.search(re.sub(r"/\*.*?\*/", "", read_text(theme / path), flags=re.S))
    color = rgb(value.group(1).strip()) if value else None
    if color is None or sum(color) / 3 < LIGHT_PAGE or min(color) >= NEAR_WHITE:
        return []
    return [Finding(WARN, "tinted-page", path, f"밝은 화면의 바탕(--gt-surface)에 색이 돕니다: {value.group(1).strip()}. 사용자가 이 색을 직접 정하지 않았으면 #ffffff 로 두고, 색은 --gt-surface-2 와 강조색으로 내세요")]


def rgb(text: str) -> tuple[int, ...] | None:
    """#fff, #ffffff, rgb() 만 읽는다. 다른 표기는 None 이다."""
    if short := re.fullmatch(r"#([0-9a-f])([0-9a-f])([0-9a-f])", text, re.I):
        return tuple(int(c * 2, 16) for c in short.groups())
    if long := re.fullmatch(r"#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})", text, re.I):
        return tuple(int(c, 16) for c in long.groups())
    if call := re.match(r"rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)", text, re.I):
        return tuple(int(c) for c in call.groups())
    return None


def check_origin(install: Path, theme: Path) -> list[Finding]:
    """복제한 뒤 바뀐 원본. 새 테마가 고치지 않은 파일이면 원본으로 바꾸면 되고, 고친 파일이면 손으로 옮겨야 한다."""
    if not (theme / ORIGIN_FILE).is_file():
        return [Finding(WARN, "origin", ORIGIN_FILE, "복제 기록이 없어 원본이 바뀌었는지 알 수 없습니다")]
    origin = json.loads(read_text(theme / ORIGIN_FILE))
    source = install / "theme" / origin["source"]
    found = []
    for path, before in origin["files"].items():
        if not (source / path).is_file():
            found.append(Finding(WARN, "origin", path, "원본 테마에서 없어진 파일입니다"))
        elif digest(source / path) != before:
            found.append(Finding(WARN, "origin", path, f"복제한 뒤({origin['version']}) 원본이 바뀌었습니다. 바뀐 내용을 새 테마에도 옮기세요"))
    for path in source_files(source) if source.is_dir() else []:
        if path not in origin["files"]:
            found.append(Finding(WARN, "origin", path, f"복제한 뒤({origin['version']}) 원본에 새로 생긴 파일입니다. 새 테마에도 필요한지 보세요"))
    return found


def check_php(theme: Path, php: str) -> list[Finding]:
    def lint(file: Path) -> Finding | None:
        run = subprocess.run([php, "-n", "-l", str(file)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if run.returncode == 0:
            return None
        lines = (run.stdout + run.stderr).strip().splitlines()
        return Finding(ERROR, "php", file.relative_to(theme).as_posix(), lines[0] if lines else "문법 오류")

    with ThreadPoolExecutor(max_workers=4) as pool:
        return [f for f in pool.map(lint, sorted(theme.rglob("*.php"))) if f]


def check(install: Path, theme_id: str, php: str | None = None) -> list[Finding]:
    theme = install / "theme" / theme_id
    if not theme.is_dir():
        return [Finding(ERROR, "missing-theme", theme_id, "테마 폴더가 없습니다")]
    found = check_required(theme) + check_config(theme) + check_license(theme) + check_admin_list(theme) + check_text(theme) + check_page_color(theme) + check_origin(install, theme)
    return found + (check_php(theme, php) if php else [])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="그누보드5 테마의 파일 검사")
    parser.add_argument("install", type=Path)
    parser.add_argument("theme")
    parser.add_argument("--php", help="PHP 문법까지 볼 때 쓸 실행 파일")
    args = parser.parse_args(argv)
    use_utf8()
    findings = check(args.install.resolve(), args.theme, args.php)
    for f in sorted(findings, key=lambda f: f.level != ERROR):
        print(f"[{f.level}] {f.code}: {f.path} — {f.detail}")
    errors = sum(f.level == ERROR for f in findings)
    print(f"오류 {errors}, 주의 {len(findings) - errors}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
