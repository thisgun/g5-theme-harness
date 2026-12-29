"""새 테마를 원래 사이트를 바꾸지 않고 본다.

PHP 내장 서버를 다른 포트에 띄우고, 그 서버에서만 테마 이름을 바꾼다(tools/preview/router.php). 관리자 화면의 테마 설정과
코어 파일은 그대로고, 코어의 캐시도 읽거나 새로 쓰지 않는다. DB 는 원래 사이트와 같은 것을 쓰므로, 여기서 쓴 글이나 주문은 진짜로 저장된다.

    python tools/preview.py <그누보드5 설치 폴더> <테마 폴더 이름> --php <php 실행 파일>

끝낼 때는 Ctrl+C.
"""
from __future__ import annotations

import argparse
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
    args = parser.parse_args(argv)
    use_utf8()
    install = args.install.resolve()
    problem = problem_with(install, args.theme)
    if problem is None and port_is_busy(args.port):
        problem = f"{args.port} 포트를 다른 프로그램이 쓰고 있습니다. --port 로 바꾸세요"
    if problem:
        print(problem, file=sys.stderr)
        return 1
    if fixed_domain(install):
        print("주의: config.php 의 G5_DOMAIN 에 주소가 적혀 있어 화면의 링크가 실제 사이트로 나갑니다. 주소창에 직접 넣어 보세요", file=sys.stderr)
    print(f"미리보기: http://{HOST}:{args.port}/  (테마 {args.theme}, 끝내려면 Ctrl+C)", flush=True)
    server = subprocess.Popen(command(args.php, install, args.port), env={**os.environ, "G5_PREVIEW_THEME": args.theme})
    try:
        return server.wait()
    except KeyboardInterrupt:
        return 0
    finally:
        server.terminate()


if __name__ == "__main__":
    raise SystemExit(main())
