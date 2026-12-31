"""새 테마를 원래 사이트를 바꾸지 않고 본다.

PHP 내장 서버를 다른 포트에 띄우고, 그 서버에서만 테마 이름을 바꾼다(tools/preview/router.php). 관리자 화면의 테마 설정과
코어 파일은 그대로고, 코어의 캐시도 읽거나 새로 쓰지 않는다. DB 는 원래 사이트와 같은 것을 쓰므로, 여기서 쓴 글이나 주문은 진짜로 저장된다.

    python tools/preview.py <그누보드5 설치 폴더> <테마 폴더 이름> --php <php 실행 파일>

--sample-boards 를 주면 테마의 sample/boards.json 에 적은 게시판과 글을 얹어 보여 준다(tools/preview/samples.php). 아직 만들지 않은 게시판의
화면을 볼 때 쓴다. 내용관리 문서를 따로 여는 화면에는 sample/아이디.html 이 나온다. 임시 표에만 넣고, 켜져 있는 동안은 저장하는 화면을 닫고 DB 도 읽기 전용으로 쓰므로 실제 자료는 바뀌지 않는다.

끝낼 때는 Ctrl+C.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
from pathlib import Path

from console import use_utf8

ROUTER = Path(__file__).resolve().parent / "preview" / "router.php"
DEFAULT_PORT = 8750
HOST = "127.0.0.1"
THEME_ID = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
SAMPLES = "sample/boards.json"
BOARD_ID = re.compile(r"^[a-z0-9_]{1,20}$", re.I)
BOARD_NEEDS, BOARD_MAY = {"name", "skin", "posts"}, {"categories", "field_names", "write_level", "upload_count", "secret_only"}
POST_NEEDS, POST_MAY = {"subject", "content"}, {"name", "days", "category", "hit", "fields", "comments", "secret", "notice"}
FIELD_NUMBERS = {str(number) for number in range(1, 11)}


def problem_with(install: Path, theme: str) -> str | None:
    """서버를 띄우기 전에 막아야 할 문제. 없으면 None."""
    if not THEME_ID.match(theme):
        return f"테마 폴더 이름은 영문 소문자, 숫자, -, _ 만 씁니다: {theme}"
    if not (install / "common.php").is_file():
        return f"그누보드5 설치 폴더가 아닙니다(common.php 없음): {install}"
    if not (install / "data" / "dbconfig.php").is_file():
        return "아직 설치를 마치지 않은 그누보드5 입니다(data/dbconfig.php 없음)"
    if not (install / "theme" / theme / "theme.config.php").is_file():
        return f"테마가 없습니다: theme/{theme}"
    return None


def wrong_names(given: object, needs: set[str], may: set[str]) -> str:
    """빠졌거나 모르는 이름. 잘못 적은 이름은 말없이 빠져 화면만 이상해지므로 짚어 준다."""
    if not isinstance(given, dict):
        return "이름과 값의 묶음이 아닙니다"
    missing, unknown = sorted(needs - set(given)), sorted(set(given) - needs - may)
    return "; ".join(text for names, text in ((missing, f"빠진 것 {', '.join(missing)}"), (unknown, f"모르는 이름 {', '.join(unknown)}")) if names)


def are_pairs(rows: object) -> bool:
    return isinstance(rows, list) and all(isinstance(row, list) and len(row) == 2 and all(isinstance(text, str) for text in row) for row in rows)


def problem_with_post(post: object) -> str:
    if wrong := wrong_names(post, POST_NEEDS, POST_MAY):
        return wrong
    if not isinstance(fields := post.get("fields", {}), dict) or set(fields) - FIELD_NUMBERS:
        return 'fields 는 {"1": 값, …, "10": 값} 으로 적습니다'
    return "" if are_pairs(post.get("comments", [])) else "comments 는 [[이름, 글], …] 로 적습니다"


def problem_with_board(theme_path: Path, board_id: str, board: object) -> str:
    if not BOARD_ID.match(board_id):
        return "게시판 아이디는 영문, 숫자, _ 로 20자까지입니다"
    if wrong := wrong_names(board, BOARD_NEEDS, BOARD_MAY):
        return wrong
    skin = str(board["skin"])
    if skin.startswith("theme/") and not (theme_path / "skin/board" / skin[6:]).is_dir():
        return f"스킨이 없습니다: {skin}"
    if not isinstance(names := board.get("field_names", {}), dict) or set(names) - FIELD_NUMBERS:
        return 'field_names 는 {"1": 이름, …, "10": 이름} 으로 적습니다'
    if not isinstance(board["posts"], list):
        return "posts 는 글의 목록입니다"
    return next((f"{number}번째 글: {wrong}" for number, post in enumerate(board["posts"], 1) if (wrong := problem_with_post(post))), "")


def problem_with_samples(install: Path, theme: str) -> str | None:
    """예시 게시판 파일에서 고칠 것. 없으면 None."""
    theme_path = install / "theme" / theme
    if not (theme_path / SAMPLES).is_file():
        # 게시판 없이 문서만 예시로 두는 테마도 있다
        return None if any((theme_path / "sample").glob("*.html")) else f"예시 게시판 파일이 없습니다: theme/{theme}/{SAMPLES}"
    try:
        data = json.loads((theme_path / SAMPLES).read_text(encoding="utf-8"))
    except ValueError as error:
        return f"{SAMPLES} 을 읽지 못했습니다: {error}"
    if not isinstance(data, dict) or not isinstance(data.get("boards"), dict) or not data["boards"]:
        return f'{SAMPLES}: {{"boards": {{"아이디": {{…}}}}}} 로 적습니다'
    for board_id, board in data["boards"].items():
        if wrong := problem_with_board(theme_path, board_id, board):
            return f"{SAMPLES}, 게시판 {board_id}: {wrong}"
    return None if are_pairs(data.get("faq", [])) else f"{SAMPLES}: faq 는 [[질문, 답], …] 로 적습니다"


def fixed_domain(install: Path) -> str:
    """config.php 에 못박은 주소. 있으면 코어가 모든 링크를 그 주소로 만들어 미리보기 밖으로 나간다."""
    config = install / "config.php"
    found = re.search(r"^\s*define\(\s*'G5_DOMAIN'\s*,\s*'([^']+)'", config.read_text(encoding="utf-8", errors="replace"), re.M) if config.is_file() else None
    return found.group(1) if found else ""


def port_is_busy(port: int) -> bool:
    with socket.socket() as probe:
        probe.settimeout(0.5)
        return probe.connect_ex((HOST, port)) == 0


def command(php: str, install: Path, port: int) -> list[str]:
    # opcache 가 켜져 있으면 메모리에서 바꾼 common.php 대신 예전 것을 쓸 수 있어 끈다
    return [php, "-d", "opcache.enable=0", "-d", "opcache.enable_cli=0", "-S", f"{HOST}:{port}", "-t", str(install), str(ROUTER)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="그누보드5 테마 미리보기 서버")
    parser.add_argument("install", type=Path)
    parser.add_argument("theme")
    parser.add_argument("--php", default=shutil.which("php") or "php", help="사이트가 쓰는 PHP 실행 파일")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--sample-boards", action="store_true", help=f"테마의 {SAMPLES} 에 적은 게시판과 글, sample/ 의 문서를 얹어 보여 준다. 저장은 되지 않는다")
    args = parser.parse_args(argv)
    use_utf8()
    install = args.install.resolve()
    problem = problem_with(install, args.theme)
    if problem is None and args.sample_boards:
        problem = problem_with_samples(install, args.theme)
    if problem is None and port_is_busy(args.port):
        problem = f"{args.port} 포트를 다른 프로그램이 쓰고 있습니다. --port 로 바꾸세요"
    if problem:
        print(problem, file=sys.stderr)
        return 1
    if fixed_domain(install):
        print("주의: config.php 의 G5_DOMAIN 에 주소가 적혀 있어 화면의 링크가 실제 사이트로 나갑니다. 주소창에 직접 넣어 보세요", file=sys.stderr)
    print(f"미리보기: http://{HOST}:{args.port}/  (테마 {args.theme}, 끝내려면 Ctrl+C)", flush=True)
    if args.sample_boards:
        print("예시 게시판을 얹었습니다. 글이 있는 실제 게시판은 그대로 나오고, 이 미리보기에서는 저장이 되지 않습니다", flush=True)
    env = {**os.environ, "G5_PREVIEW_THEME": args.theme, "G5_PREVIEW_SAMPLES": "1" if args.sample_boards else ""}
    server = subprocess.Popen(command(args.php, install, args.port), env=env)
    try:
        return server.wait()
    except KeyboardInterrupt:
        return 0
    finally:
        server.terminate()


if __name__ == "__main__":
    raise SystemExit(main())
