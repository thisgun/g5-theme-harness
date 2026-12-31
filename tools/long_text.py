"""글 제목, 상품 이름, 닉네임이 길 때 화면이 버티는지 본다. check_site.py 와 check_member.py 가 화면을 잴 때마다 부른다.

시험용 사이트의 글은 제목이 짧아, 긴 제목 하나에 화면이 옆으로 밀리는 테마도 검사를 통과한다. 그래서 열어 놓은 화면의 이름만 긴 글로
바꿔 한 번 더 재고 바로 되돌린다. 브라우저 안에서만 바뀌고 사이트의 자료는 그대로다.
"""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

SWAP = Path(__file__).with_name("long_text.js").read_text(encoding="utf-8")
MEASURE = Path(__file__).with_name("check_site.js").read_text(encoding="utf-8")
# 코어의 최신글이 자르는 길이(40자)에 맞춘다. 끝의 낱말은 주소나 모델명처럼 줄이 바뀌지 않는 글이다
WORDS = {"title": "제목이 길어도 칸을 밀지 않고 줄이 바뀌거나 줄어듭니다 LongModelName", "nick": "열두글자까지긴닉네임입니다"}
# 글이 길어져서 생기는 문제만 본다. 색, 글꼴, 그림은 보통 때 이미 쟀다
KINDS = ("wide", "squeezed", "overlap", "covered", "beneath", "broken", "spill", "edge")
MOST = 4  # 한 화면에서 종류마다 알리는 개수


def place(told: str) -> str:
    """「div#a 「글」 12px」 에서 글과 크기를 뺀, 문제가 난 자리."""
    return re.sub(r"「[^」]*」|-?\d+px$", "", told)


def added(before: list[str], after: list[str]) -> list[str]:
    """after 에서 before 에 있던 만큼을 덜어 낸 나머지. 이름이 바뀌면 같은 문제도 글이 달라지므로 자리로 세고, 글까지 같은 것부터 던다."""
    same = Counter(before)
    left = []
    for told in after:
        if same[told]:
            same[told] -= 1
        else:
            left.append(told)
    known = Counter(place(told) for told in same.elements())
    found = []
    for told in left:
        if known[place(told)]:
            known[place(told)] -= 1
        else:
            found.append(told)
    return found


def fresh(before: dict, after: dict) -> dict:
    """긴 글을 넣고 새로 생긴 문제만 남긴 값. 나머지 항목은 비운다."""
    found = {key: [] if isinstance(value, list) else 0 for key, value in after.items()}
    for kind in KINDS:
        found[kind] = added(before.get(kind, []), after.get(kind, []))[:MOST]
    if after["overflow"] > before["overflow"] + 1:
        found["overflow"] = after["overflow"]
        found["wide"] = found["wide"] or after.get("wide", [])[:MOST]
    return {**found, "gone": after.get("gone", [])[:MOST]}


def measure_long(browser_page) -> dict | None:
    """열려 있는 화면의 이름을 긴 글로 바꿔 재고 되돌린다. 바꿀 이름이 없으면 None 을 낸다."""
    seen = browser_page.evaluate(f"words => ({SWAP})({MEASURE}, words)", WORDS)
    return fresh(seen["before"], seen["after"]) if seen else None
