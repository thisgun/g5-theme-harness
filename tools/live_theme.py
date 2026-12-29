"""사이트에 지금 켜져 있는 테마를 그 사이트의 첫 화면에서 알아낸다.

DB 의 설정이나 관리자 화면을 열지 않는다. common.php 에 테마를 못박은 설치본에서도 실제로 보이는 것이 답이다.
"""
from __future__ import annotations

import re
import urllib.request
from dataclasses import dataclass
from http.client import HTTPException

TIMEOUT_SECONDS = 15
PREVIEW_HEADER = "X-G5-Preview"  # tools/preview/router.php 가 붙인다
THEME_PATH = re.compile(r"/theme/([A-Za-z0-9_-]+)/")
ROOT = re.compile(r"""var g5_url\s*=\s*["']([^"']*)["']""")  # 코어의 head.sub.php 가 모든 화면에 넣는 줄


class LiveThemeError(Exception):
    """켜진 테마를 알아내지 못한 까닭. 사용자에게 그대로 보여 준다."""


def fetch(address: str) -> tuple[bytes, bool]:
    """받은 내용과, 미리보기가 답했는지."""
    if not re.match(r"https?://", address):
        raise LiveThemeError(f"사이트 주소는 http:// 나 https:// 로 시작해야 합니다: {address}")
    try:
        with urllib.request.urlopen(urllib.request.Request(address, headers={"User-Agent": "Mozilla/5.0"}), timeout=TIMEOUT_SECONDS) as answer:
            return answer.read(), PREVIEW_HEADER in answer.headers
    except (OSError, ValueError, HTTPException) as error:  # 404·500 과 시간 초과는 OSError, 잘못 적은 주소는 ValueError 다
        raise LiveThemeError(f"사이트를 열지 못해 켜진 테마를 알 수 없습니다: {address} ({error})") from error


@dataclass(frozen=True)
class LiveSite:
    themes: set[str]  # 첫 화면이 파일을 부르는 테마의 폴더 이름. 테마를 쓰지 않는 사이트면 비어 있다
    root: str  # 그누보드5가 설치된 주소

    def serves(self, path: str, data: bytes) -> bool:
        """설치 폴더의 그 파일과 같은 것을 내는가. 다른 설치본의 주소를 가려낸다."""
        try:
            return fetch(f"{self.root}/{path}")[0].replace(b"\r\n", b"\n") == data.replace(b"\r\n", b"\n")
        except LiveThemeError:
            return False


def look_at(site: str) -> LiveSite:
    body, is_preview = fetch(site)
    if is_preview:
        raise LiveThemeError(f"미리보기의 주소입니다. 실제 사이트의 주소를 적어 주세요: {site}")
    page = body.decode("utf-8", "replace")
    root = ROOT.search(page)
    if not root:
        raise LiveThemeError(f"그누보드5의 화면이 아니라 켜진 테마를 알 수 없습니다: {site}")
    return LiveSite(set(THEME_PATH.findall(page)), root[1].rstrip("/"))
