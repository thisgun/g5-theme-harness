"""명령줄 도구가 함께 쓰는 출력 설정."""
from __future__ import annotations

import sys


def use_utf8() -> None:
    """한국어 Windows 는 파일이나 다른 프로그램으로 넘기는 출력을 cp949 로 써서, 그 표에 없는 글자(—)에서 멈춘다."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
