"""앞뒤 화면 비교: 사라진 띠처럼 화면 검사가 모르는 변화를 찾는가"""
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

import compare_shots

TOOL = Path(compare_shots.__file__)


@pytest.fixture
def folders(tmp_path):
    made = tmp_path / "before", tmp_path / "after"
    for folder in made:
        folder.mkdir()
    return made


def save(folder, name, height=200, band=0, color=(255, 255, 255)):
    image = Image.new("RGB", (100, height), color)
    image.paste((40, 50, 40), (0, 0, 100, band))
    image.save(folder / name)


def test_same_screens_are_only_counted(folders):
    for folder in folders:
        save(folder, "home-375.png", band=36)
    assert compare_shots.report(*folders) == ["그림 1장 가운데 달라진 화면 0장"]


def test_lost_band_is_listed_with_height(folders):
    save(folders[0], "home-375.png", height=236, band=36)
    save(folders[1], "home-375.png", height=200)
    first = compare_shots.report(*folders)[0]
    assert "home-375.png" in first and "위에서 0px" in first and "높이 -36px" in first


def test_height_change_alone_is_listed(folders):
    save(folders[0], "faq-375.png", height=200)
    save(folders[1], "faq-375.png", height=240)
    assert "높이 +40px" in compare_shots.report(*folders)[0]


def test_change_in_one_color_channel_counts(folders):
    save(folders[0], "a.png")
    save(folders[1], "a.png", color=(255, 255, 225))
    assert compare_shots.report(*folders)[0].startswith("100.0%")


def test_most_changed_screen_comes_first(folders):
    for name, band in (("little.png", 10), ("much.png", 120)):
        save(folders[0], name)
        save(folders[1], name, band=band)
    assert ["much" in line for line in compare_shots.report(*folders)[:2]] == [True, False]


def test_missing_and_new_screens_are_listed(folders):
    save(folders[0], "gone.png")
    save(folders[1], "new.png")
    assert compare_shots.report(*folders)[:2] == ["뒤에 없음: gone.png", "새로 생김: new.png"]


def test_empty_folder_stops_with_a_reason(folders):
    done = subprocess.run([sys.executable, str(TOOL), *map(str, folders)], capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 2 and "그림이 없습니다" in done.stderr
