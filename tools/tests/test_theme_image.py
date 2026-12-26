import struct

import pytest
from theme_image import ImageError, main, new_page, take

STYLE = '<link rel="stylesheet" href="/theme/my-theme/css/gt.tokens.css"><style>body {margin: 0; background: #14785a} #hd_pop {position: fixed; inset: 0; background: red}</style>'


@pytest.fixture
def home(browser):
    """서버 없이 여는 첫 화면. 주소마다 다른 본문을 낸다"""
    pages = {"/": "<p>첫 화면</p>", "/popup/": '<div id="hd_pop">팝업</div><p>첫 화면</p>'}
    page = new_page(browser)
    page.route("**/*", lambda route: route.fulfill(content_type="text/html; charset=utf-8", body=f"<!doctype html>{STYLE}{pages.get(route.request.url.removeprefix('http://g5.test'), '')}"))
    yield page
    page.close()


def test_takes_the_first_screen_at_the_size_the_admin_list_shows(home, tmp_path):
    take(home, "http://g5.test/", "my-theme", tmp_path / "screenshot.png")
    png = (tmp_path / "screenshot.png").read_bytes()

    assert png.startswith(b"\x89PNG")
    assert struct.unpack(">II", png[16:24]) == (600, 450)


def test_leaves_the_popup_layers_out(home, tmp_path):
    take(home, "http://g5.test/", "my-theme", tmp_path / "plain.png")
    take(home, "http://g5.test/popup/", "my-theme", tmp_path / "popup.png")

    assert (tmp_path / "plain.png").read_bytes() == (tmp_path / "popup.png").read_bytes()


def test_does_not_take_another_theme(home, tmp_path):
    with pytest.raises(ImageError, match="other-theme"):
        take(home, "http://g5.test/", "other-theme", tmp_path / "screenshot.png")

    assert not (tmp_path / "screenshot.png").exists()


def test_stops_when_there_is_no_such_theme(install, capsys):
    assert main([str(install), "no-theme", "http://127.0.0.1:1"]) == 1
    assert "테마가 없습니다" in capsys.readouterr().err
