"""PHP 파일에서 주석을 걷어내고, 따옴표와 빈칸이 달라도 같은 코드를 찾는다. 파일을 실행하지 않고 PHP 도 필요 없다."""
from __future__ import annotations

import re

OPEN = re.compile(r"<\?(?:php\b|=)?", re.I)
# 글(따옴표, heredoc)을 주석보다 먼저 읽는다. 'http://…' 의 // 는 주석이 아니다. 한 줄 주석은 ?> 앞에서도 끝난다. #[ 는 주석이 아니라 속성이다
PART = re.compile(r"""
    (?P<text>'(?:\\.|[^'\\])*' | "(?:\\.|[^"\\])*" | <<<[ \t]*(?P<q>['"]?)(?P<tag>\w+)(?P=q)\r?\n.*?^[ \t]*(?P=tag)\b)
  | (?P<comment>/\*.*?(?:\*/|\Z) | (?://|\#(?!\[))(?:(?!\?>)[^\n])*)
  | (?P<close>\?>)
""", re.S | re.X | re.M)


def without_comments(source: str) -> str:
    """PHP 구역의 주석만 뺀다. 바깥의 HTML 과 스크립트는 그대로 둔다."""
    kept, at = [], 0
    while start := OPEN.search(source, at):
        kept.append(source[at:start.end()])
        at = start.end()
        while part := PART.search(source, at):
            kept.append(source[at:part.start()])
            kept.append(" " if part["comment"] else part.group())
            at = part.end()
            if part["close"]:
                break
        else:
            break  # 닫는 ?> 가 없으면 파일 끝까지 PHP 다
    return "".join(kept) + source[at:]


def compact(code: str) -> str:
    """빈칸을 없애고 따옴표를 한 가지로 맞춘다."""
    return re.sub(r"\s+", "", code).replace('\\"', '"').replace('"', "'")


def has_code(source: str, needle: str) -> bool:
    return compact(needle) in compact(without_comments(source))
