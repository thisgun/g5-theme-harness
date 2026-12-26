"""관리자 「테마설정」 목록에 나오는 대표 그림(screenshot.png)을 새 테마의 첫 화면으로 만든다.

    python tools/theme_image.py <그누보드5 설치 폴더> <테마 폴더 이름> <미리보기 주소>

미리보기(tools/preview.py)를 켜 둔 채로, 테마를 다 만든 뒤에 돌린다. 있던 그림은 새로 찍은 것으로 바꾼다.
쇼핑몰 홈이 대표 화면이면 주소 뒤에 /shop 을 붙인다. 그림이 없으면 목록에 「NO SCREENSHOT」이 나와 여러 테마를 구별할 수 없다.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from console import use_utf8

VIEW = {"width": 1200, "height": 900}
SCALE = 0.5  # 관리자의 「상세보기」가 폭 600으로 보여 준다
SETTLE_MS = 1000
TIMEOUT_MS = 30000
IMAGE_NAME = "screenshot.png"
HIDE_POPUPS = "#hd_pop {display: none !important}"  # 관리자가 띄운 팝업레이어는 테마의 모습이 아니다
STYLES = "() => [...document.querySelectorAll('link[rel=stylesheet]')].map(e => e.href)"


class ImageError(Exception):
    """사용자에게 그대로 보여 줄 문제."""


def new_page(browser):
    return browser.new_page(viewport=VIEW, device_scale_factor=SCALE, reduced_motion="reduce")


def take(page, address: str, theme: str, target: Path) -> None:
    """첫 화면을 찍는다. 다른 테마가 나오는 주소면 찍지 않는다."""
    response = page.goto(address, wait_until="load", timeout=TIMEOUT_MS)
    if response and response.status >= 400:
        raise ImageError(f"화면이 열리지 않습니다(HTTP {response.status}): {address}")
    used = {name for href in page.evaluate(STYLES) for name in re.findall(r"/theme/([^/]+)/", href)}
    if theme not in used:
        raise ImageError(f"{address} 는 {theme} 테마가 아닙니다(나온 테마: {', '.join(sorted(used)) or '없음'}). 미리보기의 주소인지 보세요")
    page.add_style_tag(content=HIDE_POPUPS)
    page.wait_for_timeout(SETTLE_MS)
    page.screenshot(path=str(target))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="관리자 테마 목록에 나올 대표 그림을 만든다")
    parser.add_argument("install", type=Path)
    parser.add_argument("theme")
    parser.add_argument("address", help="찍을 화면의 미리보기 주소. 예) http://127.0.0.1:8750, http://127.0.0.1:8750/shop")
    args = parser.parse_args(argv)
    use_utf8()
    folder = args.install.resolve() / "theme" / args.theme
    if not folder.is_dir():
        print(f"테마가 없습니다: {folder}", file=sys.stderr)
        return 1

    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import sync_playwright

    with sync_playwright() as play:
        browser = play.chromium.launch()
        try:
            take(new_page(browser), args.address.rstrip("/") + "/", args.theme, folder / IMAGE_NAME)
        except (ImageError, PlaywrightError) as error:
            print(str(error).splitlines()[0], file=sys.stderr)
            return 1
        finally:
            browser.close()
    print(f"만들었습니다: {folder / IMAGE_NAME}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
