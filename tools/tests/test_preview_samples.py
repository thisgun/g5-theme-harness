"""예시 게시판(sample/boards.json)을 얹은 미리보기. DB 대신 물은 문장을 적어 두고, 실제 표를 건드리지 않는지 그 차례로 본다."""
import json
import re

import pytest
from conftest import ROOT
from preview import problem_with_samples

# 코어가 DB 에 이어진 뒤 테마를 정하기까지의 줄만 흉내 낸다. 물은 문장은 asked.json 에 남는다
CORE = r"""<?php
define('_GNUBOARD_', true);
define('G5_PATH', __DIR__);
define('G5_TIMEZONE', 'Asia/Seoul');
define('G5_TIME_YMD', '2026-01-05');
$g5 = array('board_table' => 'g5_board', 'group_table' => 'g5_group', 'faq_table' => 'g5_faq', 'faq_master_table' => 'g5_faq_master', 'content_table' => 'g5_content', 'write_prefix' => 'g5_write_', 'uniqid_table' => 'g5_uniqid', 'connect_db' => null);
$asked = array();
$db = json_decode(file_get_contents(__DIR__.'/db.json'), true);
register_shutdown_function(function () { global $asked; file_put_contents(__DIR__.'/asked.json', json_encode($asked, JSON_UNESCAPED_UNICODE)); });
function sql_query($sql, $error = false) { global $asked, $db; $asked[] = $sql; return $db['fails'] === '' || strpos($sql, $db['fails']) === false; }
function sql_fetch($sql, $error = false) {
    global $asked, $db;
    $asked[] = $sql;
    if (strpos($sql, 'sql_mode') !== false) return array('mode' => 'STRICT');
    if (strpos($sql, 'g5_group') !== false) return $db['base'];
    if (preg_match('/from `g5_write_(\w+)`/', $sql, $found)) return in_array($found[1], $db['full'], true) ? array('wr_id' => 1) : null;
    if (preg_match("/from `g5_board` where bo_table = '(\w+)'/", $sql, $found)) return in_array($found[1], $db['boards'], true) ? array('bo_table' => $found[1]) : null;
    if (preg_match("/from `g5_content` where co_id = '(\w+)'/", $sql, $found)) return isset($db['docs'][$found[1]]) ? array('co_content' => $db['docs'][$found[1]]) : null;
    if (strpos($sql, 'g5_faq_master') !== false) return array('fm_id' => 3);
    if (strpos($sql, 'g5_faq') !== false) return $db['faqs'] ? array('fa_id' => 1) : null;
    return null;
}
function sql_real_escape_string($text) { return addslashes($text); }
$config = array('cf_theme' => 'basic', 'cf_optimize_date' => '2026-01-01');
    if (defined('G5_TIMEZONE')) sql_query(" set time_zone = '".G5_TIMEZONE."'");
if(isset($config['cf_theme']) && trim($config['cf_theme'])) {
    define('G5_THEME_PATH', G5_PATH.'/theme/'.$config['cf_theme']);
}
$line = __LINE__;
"""
BASE = {"bo_table": "free", "gr_id": "community", "bo_skin": "basic", "bo_notice": "9"}
POST = {"subject": "창가 자리 '둘'", "content": "<p>본문</p>"}
SAMPLES = {
    "boards": {
        "seats": {"name": "자리 찾기", "skin": "basic", "categories": "서울|경기", "field_names": {"1": "월세"},
                  "posts": [{**POST, "category": "서울", "fields": {"1": 20}, "comments": [["묻는이", "아직 있나요?"]]}, {**POST, "secret": True}, {**POST, "notice": True}]},
        "notice": {"name": "공지", "skin": "basic", "posts": [POST]},
    },
    "faq": [["얼마인가요?", "<p>무료</p>"]],
}


@pytest.fixture
def ask(install, serve):
    """예시를 얹어 화면 하나를 열고 (상태, 본문, 물은 문장들) 을 돌려준다."""
    (install / "common.php").write_text(CORE, encoding="utf-8", newline="\n")

    def run(path="/", samples=SAMPLES, on=True, post=False, **db):
        folder = install / "theme/my-theme/sample"
        folder.mkdir(exist_ok=True)
        if samples is not None:
            (folder / "boards.json").write_text(json.dumps(samples, ensure_ascii=False), encoding="utf-8")
        (install / "db.json").write_text(json.dumps({"boards": [], "full": [], "faqs": False, "docs": {}, "fails": "", "base": BASE, **db}), encoding="utf-8")
        asked = install / "asked.json"
        asked.unlink(missing_ok=True)
        status, body = serve(**({"G5_PREVIEW_SAMPLES": "1"} if on else {}))(path, data=b"" if post else None)
        return status, body, json.loads(asked.read_text(encoding="utf-8")) if asked.exists() else []

    return run


def changed(asked):
    """임시 표로 가리기 전에 실제 표를 바꾸려 한 문장. 없어야 한다."""
    hidden, wrong = {"g5_preview_new"}, []
    for sql in asked:
        if found := re.match(r"\s*alter table g5_preview_new rename `(\w+)`", sql):
            hidden.add(found.group(1))
        elif (found := re.match(r"\s*(?:insert into|update|delete from|drop table|alter table|create table) `?(\w+)", sql)) and found.group(1) not in hidden:
            wrong.append(sql)
    return wrong


def test_samples_stay_out_unless_asked_for(ask):
    status, body, asked = ask(on=False)

    assert status == 200 and body.startswith("my-theme my-theme")
    assert len(asked) == 1  # 코어의 time_zone 뿐이다


def test_samples_live_only_in_temporary_tables(ask):
    status, body, asked = ask()
    whole = "\n".join(asked)

    assert (status, body.split()[0]) == (200, "my-theme")
    assert changed(asked) == []
    assert asked[-1].strip() == "set session transaction read only"  # 그 뒤로는 DB 가 실제 표에 쓰는 것을 거절한다
    assert "sql_mode = 'STRICT'" in asked[-2]  # 넣느라 느슨하게 한 설정은 되돌린다
    assert "`bo_table` = 'seats'" in whole and "`bo_1_subj` = '월세'" in whole and "`gr_id` = 'community'" in whole
    assert "`wr_1` = '20'" in whole and "`ca_name` = '서울'" in whole and r"창가 자리 \'둘\'" in whole
    assert "`wr_option` = 'html1,secret'" in whole
    assert "`bo_notice` = '3'" in whole and "`bo_notice` = '9'" not in whole  # 본뜬 게시판의 공지 번호를 물려받지 않는다
    assert "아직 있나요?" in whole and "얼마인가요?" in whole


def test_the_core_can_still_take_a_number_for_the_writing_screen(ask):
    # 코어는 번호 표에 넣기를 성공할 때까지 돈다. 읽기 전용이 되기 전에 가리지 않으면 글쓰기 화면이 끝나지 않는다
    _, _, asked = ask()

    assert asked.index("alter table g5_preview_new rename `g5_uniqid`") < asked.index("set session transaction read only")


def test_comments_sit_under_their_post(ask):
    _, _, asked = ask()
    seats = [sql for sql in asked if sql.startswith("insert into `g5_write_seats`")]

    assert [re.search(r"`wr_num` = '(-?\d+)'", sql).group(1) for sql in seats] == ["-3", "-2", "-1", "-3"]
    assert "`wr_parent` = '1'" in seats[3] and "`wr_id` = '4'" in seats[3] and "`wr_is_comment` = '1'" in seats[3]


def test_a_board_with_posts_is_shown_as_it_is(ask):
    _, _, asked = ask(boards=["notice", "seats"], full=["notice"], faqs=True)
    whole = "\n".join(asked)

    assert "rename `g5_write_notice`" not in whole and "set `bo_table` = 'notice'" not in whole
    assert "rename `g5_write_seats`" in whole  # 만들기만 하고 빈 게시판에는 예시를 얹는다
    assert "rename `g5_faq`" not in whole


@pytest.mark.parametrize("step", ["create temporary table", "insert into g5_preview_new", "rename `g5_board`", "rename `g5_write_seats`", "read only"])
def test_stops_when_a_step_fails_before_a_real_table_is_changed(ask, step):
    # 가리기에 실패했는데 그대로 넣으면 예시 글이 실제 게시판에 들어간다
    status, body, asked = ask(fails=step)

    assert status == 500 and "예시 게시판" in body
    assert step in asked[-1] and changed(asked) == []


def test_says_so_when_there_is_no_open_board_to_copy(ask):
    status, body, asked = ask(base=None)

    assert status == 500 and "본뜰 게시판이 없습니다" in body and changed(asked) == []


def test_saving_screens_are_closed_while_samples_are_on(install, ask):
    # 가린 표가 있을 때 저장하면 저장된 것처럼 보이고 사라진다
    closed = ("bbs/write_update.php", "bbs/delete.php", "bbs/good.php", "shop/cartupdate.php", "shop/orderinquirycancel.php", "shop/ordererrormail.php")
    opened = ("bbs/write.php", "shop/ordersendcost.php", "bbs/ajax.mb_email.php")
    for path in (*closed, *opened):
        (install / path).parent.mkdir(exist_ok=True)
        (install / path).write_text("<?php\ninclude_once('../common.php');\necho 'ran';\n", encoding="utf-8")

    for path in closed:
        status, body, asked = ask(f"/{path}?wr_id=1")
        assert status == 403 and "저장" in body and asked == [], path
        assert ask(f"/{path}", on=False)[:2] == (200, "ran"), path
    for path in opened:
        assert ask(f"/{path}")[:2] == (200, "ran"), path


def test_only_the_posts_needed_to_look_around_are_open(install, ask):
    # 읽기 전용 접속은 DB 만 막는다. 올린 그림과 결제사로 간 요청은 되돌릴 수 없어서, 이름을 모르는 화면으로 보내는 것도 닫는다
    closed = ("plugin/editor/upload.php", "shop/unknown.php", "bbs/write.php")
    opened = ("bbs/login_check.php", "bbs/register_form.php", "bbs/ajax.mb_id.php", "plugin/kcaptcha/kcaptcha_mp3.php", "shop/itemoption.php")
    for path in (*closed, *opened):
        (install / path).parent.mkdir(parents=True, exist_ok=True)
        (install / path).write_text("<?php\necho 'ran';\n", encoding="utf-8")

    assert [ask(f"/{path}", post=True)[0] for path in closed] == [403] * len(closed)
    assert [ask(f"/{path}", post=True)[1] for path in opened] == ["ran"] * len(opened)
    assert ask(f"/{closed[0]}", post=True, on=False)[:2] == (200, "ran")


def test_the_daily_cleaning_waits_while_samples_are_on(install, ask):
    # 최고관리자가 열면 코어가 하루에 한 번 탈퇴한 회원의 사진까지 치운다. DB 는 거절되고 사진만 지워지면 안 된다
    (install / "day.php").write_text("<?php\ninclude_once('./common.php');\necho $config['cf_optimize_date'];\n", encoding="utf-8")

    assert ask("/day.php")[1] == "2026-01-05"
    assert ask("/day.php", on=False)[1] == "2026-01-01"


def test_says_so_when_the_core_has_no_place_for_samples(install, ask):
    (install / "common.php").write_text(CORE.replace("if (defined('G5_TIMEZONE'))", "if (true)"), encoding="utf-8", newline="\n")

    status, body, asked = ask()

    assert status == 500 and "예시 게시판" in body and asked == []


BOARD = {"name": "자리", "skin": "basic", "posts": [POST]}


@pytest.mark.parametrize(("more", "value"), [({}, "1"), ({"secret_only": True}, "2")])
def test_a_board_may_take_secret_posts_only(ask, more, value):
    _, _, asked = ask(samples={"boards": {"ask": {**BOARD, **more}}})
    row = next(sql for sql in asked if sql.startswith("insert into `g5_board`"))

    assert f"`bo_use_secret` = '{value}'" in row


@pytest.fixture
def docs(install, ask):
    """예시 문서 셋을 두고 화면 하나를 열어 (본문, 물은 문장들) 을 돌려준다."""
    folder = install / "theme/my-theme/sample"
    folder.mkdir(exist_ok=True)
    (folder / "price.html").write_text("<!-- 문서 제목: 요금 '안내' -->\n<h2>한 채 요금</h2>", encoding="utf-8")
    (folder / "way.html").write_text("<h2>오시는 길</h2>", encoding="utf-8")
    (folder / "not a doc.html").write_text("<p>아이디가 될 수 없는 이름</p>", encoding="utf-8")
    (install / "bbs").mkdir(exist_ok=True)
    (install / "bbs/content.php").write_text("<?php\ninclude_once('../common.php');\necho 'ran';\n", encoding="utf-8")
    return lambda path="/bbs/content.php?co_id=price", **more: ask(path, **more)[1:]


def test_a_document_not_made_yet_is_shown_from_the_samples(docs):
    body, asked = docs()
    added = [sql for sql in asked if sql.startswith("insert into `g5_content`")]

    assert body == "ran" and len(added) == 2 and changed(asked) == []
    assert "`co_id` = 'price'" in added[0] and "`co_subject` = '요금 \\'안내\\''" in added[0] and "<h2>한 채 요금</h2>" in added[0]
    assert "`co_subject` = 'way'" in added[1]
    assert asked.index(added[-1]) < asked.index("set session transaction read only")


def test_a_document_that_is_written_is_shown_as_it_is(docs):
    _, asked = docs(docs={"price": "<p>실제 요금</p>", "way": "<p>&nbsp;</p>"})
    added = [sql for sql in asked if sql.startswith("insert into `g5_content`")]

    assert len(added) == 1 and "'way'" in added[0]


def test_other_screens_do_not_think_the_documents_are_made(docs):
    # 첫 화면은 아직 없는 문서를 운영자에게 알린다. 거기서도 얹으면 그 안내가 사라진다
    _, asked = docs("/")

    assert not any("g5_content" in sql for sql in asked)


def test_a_theme_with_documents_only_needs_no_boards(install, docs):
    _, asked = docs(samples=None, base=None)

    assert any(sql.startswith("insert into `g5_content`") for sql in asked) and not any("g5_write_" in sql for sql in asked)
    assert problem_with_samples(install, "my-theme") is None


@pytest.mark.parametrize(("samples", "word"), [
    ("{", "읽지 못했습니다"),
    ([], "boards"),
    ({"boards": {}}, "boards"),
    ({"boards": {"a`b": BOARD}}, "a`b"),
    ({"boards": {"seats": {**BOARD, "postz": []}}}, "postz"),
    ({"boards": {"seats": {"name": "자리", "skin": "basic"}}}, "posts"),
    ({"boards": {"seats": {**BOARD, "skin": "theme/none"}}}, "theme/none"),
    ({"boards": {"seats": {**BOARD, "posts": [{"subject": "제목만"}]}}}, "content"),
    ({"boards": {"seats": {**BOARD, "posts": [{**POST, "city": "서울"}]}}}, "city"),
    ({"boards": {"seats": {**BOARD, "posts": [{**POST, "fields": {"11": "x"}}]}}}, "fields"),
    ({"boards": {"seats": {**BOARD, "posts": [{**POST, "comments": ["글만"]}]}}}, "comments"),
    ({"boards": {"seats": BOARD}, "faq": [["묻기만"]]}, "faq"),
])
def test_mistakes_in_the_samples_are_named_before_the_server_starts(install, samples, word):
    folder = install / "theme/basic/sample"
    folder.mkdir()
    (folder / "boards.json").write_text(samples if isinstance(samples, str) else json.dumps(samples), encoding="utf-8")

    assert word in problem_with_samples(install, "basic")


def test_good_samples_pass(install):
    assert "sample/boards.json" in problem_with_samples(install, "basic")
    (install / "theme/basic/sample").mkdir()
    seats = {**SAMPLES["boards"]["seats"], "skin": "theme/basic"}
    (install / "theme/basic/sample/boards.json").write_text(json.dumps({**SAMPLES, "boards": {"seats": seats}}), encoding="utf-8")

    assert problem_with_samples(install, "basic") is None


def test_the_example_in_the_guide_works_as_written(install):
    guide = (ROOT / "references/g5-theme.md").read_text(encoding="utf-8")
    (install / "theme/basic/sample").mkdir()
    (install / "theme/basic/skin/board/rooms").mkdir()
    (install / "theme/basic/sample/boards.json").write_text(re.search(r"```json\n(.*?)```", guide, re.S).group(1), encoding="utf-8")

    assert problem_with_samples(install, "basic") is None
