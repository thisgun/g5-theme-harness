"""사이트에 지금 켜져 있는 테마를 그 사이트의 화면에서 알아내는가"""
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from live_theme import LiveSite, LiveThemeError, look_at


@pytest.fixture
def site():
    """정해 준 첫 화면과 파일만 내는 사이트"""
    page = {"status": 200, "headers": {}, "body": "", "files": {}}

    class Answer(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/":
                self.send_response(200 if self.path in page["files"] else 404)
                self.end_headers()
                self.wfile.write(page["files"].get(self.path, b""))
                return
            self.send_response(page["status"])
            for name, value in page["headers"].items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(page["body"].encode("utf-8"))

        def log_message(self, *_):
            pass

    server = HTTPServer(("127.0.0.1", 0), Answer)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    page["address"] = f"http://127.0.0.1:{server.server_port}"
    yield page
    server.shutdown()
    server.server_close()


def test_reads_the_theme_from_the_first_page(site):
    site["body"] = '<link href="http://site.test/theme/acme-shop/css/default.css"><script>var g5_theme = "/theme/acme-shop/js/a.js"; var g5_url = "";</script>'
    assert look_at(site["address"]).themes == {"acme-shop"}


def test_tells_whether_the_site_serves_the_same_file(site):
    site["body"] = f'<script>var g5_url = "{site["address"]}/g5";</script>'
    site["files"]["/g5/theme/acme/css/gt.a.css"] = b"a {}\r\n"  # 하위 폴더에 설치한 사이트
    seen = look_at(site["address"])
    assert seen == LiveSite(set(), f"{site['address']}/g5")
    assert seen.serves("theme/acme/css/gt.a.css", b"a {}\n")
    assert not seen.serves("theme/acme/css/gt.a.css", b"b {}\n") and not seen.serves("theme/acme/css/none.css", b"")


def test_a_site_without_a_theme_has_none(site):
    site["body"] = '<script>var g5_url       = "http://site.test";</script>'
    assert look_at(site["address"]).themes == set()


def test_does_not_guess_from_a_page_that_is_not_gnuboard(site):
    site["body"] = "<h1>점검 중입니다</h1>"
    with pytest.raises(LiveThemeError, match="알 수 없습니다"):
        look_at(site["address"])


def test_the_preview_is_not_the_real_site(site):
    site["headers"], site["body"] = {"X-G5-Preview": "1"}, '<link href="/theme/acme-shop/a.css">'
    with pytest.raises(LiveThemeError, match="미리보기"):
        look_at(site["address"])


@pytest.mark.parametrize("status", [404, 500])
def test_a_page_that_does_not_open_is_told(site, status):
    site["status"], site["body"] = status, '<link href="/theme/acme-shop/a.css">'
    with pytest.raises(LiveThemeError, match=str(status)):
        look_at(site["address"])


@pytest.mark.parametrize("address", ["file:///C:/a.html", "site.test", "http://127.0.0.1:1", "http://[", ""])
def test_a_wrong_address_is_told(address):
    with pytest.raises(LiveThemeError):
        look_at(address)
