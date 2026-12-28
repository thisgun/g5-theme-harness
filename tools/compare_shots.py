"""새 틀을 얹기 전과 뒤의 화면 그림을 견주어, 달라진 화면을 많이 달라진 순서로 알린다.

    python tools/compare_shots.py <앞의 그림 폴더> <뒤의 그림 폴더>

두 폴더는 check_site.py 의 --shots 로 남긴다. 그림은 바꾸지 않는다.
check_site.py 는 「있어야 할 것이 사라진 화면」을 모른다. 뜻하지 않게 바뀐 화면은 이 비교로 찾는다.
"""
from __future__ import annotations

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

from PIL import Image, ImageChops

from console import use_utf8

TONE_GAP = 16  # 글자 가장자리의 옅은 차이는 세지 않는다
SMALL = 0.002  # 이보다 적게 달라진 화면은 개수만 센다(조회수, 자동등록방지 그림)
WORKERS = 6
Image.MAX_IMAGE_PIXELS = None  # 긴 화면은 그림이 커서 경고가 난다. 스스로 찍은 그림만 읽는다


class Change(NamedTuple):
    name: str
    ratio: float  # 함께 있는 높이 안에서 달라진 넓이
    before: tuple[int, int]
    after: tuple[int, int]
    top: int  # 처음 달라진 높이

    @property
    def is_small(self) -> bool:
        return self.before == self.after and self.ratio <= SMALL


def compare(before: Path, after: Path) -> Change:
    with Image.open(before) as one, Image.open(after) as two:
        first, second = one.convert("RGB"), two.convert("RGB")
    size = (min(first.width, second.width), min(first.height, second.height))
    box = (0, 0, *size)
    gap = ImageChops.difference(first.crop(box), second.crop(box))
    strongest = ImageChops.lighter(ImageChops.lighter(*gap.split()[:2]), gap.split()[2])
    mask = strongest.point(lambda value: 255 if value > TONE_GAP else 0)
    where = mask.getbbox()
    return Change(before.name, mask.histogram()[255] / (size[0] * size[1]), first.size, second.size, where[1] if where else size[1])


def describe(change: Change) -> str:
    grown = change.after[1] - change.before[1]
    height = f", 높이 {grown:+d}px" if grown else ""
    return f"{change.ratio * 100:5.1f}%  {change.name} — 위에서 {change.top}px 부터{height}"


def names(folder: Path) -> set[str]:
    return {path.name for path in folder.glob("*.png")}


def report(before: Path, after: Path) -> list[str]:
    old, new = names(before), names(after)
    shared = sorted(old & new)
    with ThreadPoolExecutor(WORKERS) as pool:
        changes = list(pool.map(lambda name: compare(before / name, after / name), shared))
    seen = sorted((c for c in changes if not c.is_small), key=lambda c: c.ratio, reverse=True)
    lines = [describe(change) for change in seen]
    lines += [f"뒤에 없음: {name}" for name in sorted(old - new)]
    lines += [f"새로 생김: {name}" for name in sorted(new - old)]
    return lines + [f"그림 {len(shared)}장 가운데 달라진 화면 {len(seen)}장"]


def main() -> int:
    use_utf8()
    parser = argparse.ArgumentParser(description="앞과 뒤의 화면 그림을 견준다")
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    for folder in (args.before, args.after):
        if not folder.is_dir() or not names(folder):
            print(f"그림이 없습니다: {folder}. check_site.py 를 --shots 와 함께 먼저 돌리세요", file=sys.stderr)
            return 2
    print("\n".join(report(args.before, args.after)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
