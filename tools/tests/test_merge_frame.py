"""옛 틀·새 틀·테마 합치기: 테마의 모습은 지키고 틀이 고친 것은 받는가"""
import pytest

import merge_frame


def merge(mine, old, new, name="css/a.css"):
    return merge_frame.merge_text(name, mine, old, new)


def test_changes_in_different_places_are_joined():
    old = "a\nb\nc\nd\ne\n"
    merged = merge("A\nb\nc\nd\ne\n", old, "a\nb\nc\nd\nE\n", "js/a.js")
    assert (merged.text, merged.conflicts, merged.notes) == ("A\nb\nc\nd\nE\n", 0, [])


def test_one_line_rule_changed_on_both_sides_takes_both_changes():
    merged = merge(".b { color: red; margin: 0; }\n", ".b { color: blue; margin: 0; }\n", ".b { color: blue; margin: 0; top: 1px; }\n")
    assert (merged.text, merged.conflicts) == (".b { color: red; margin: 0; top: 1px; }\n", 0)


def test_same_property_keeps_the_theme_value_and_tells():
    merged = merge(".b { color: red; }\n", ".b { color: blue; }\n", ".b { color: green; }\n")
    assert (merged.text, merged.conflicts) == (".b { color: red; }\n", 0)
    assert "red" in merged.notes[0] and "green" in merged.notes[0] and ".b" in merged.notes[0]


def test_property_dropped_by_the_frame_is_dropped():
    merged = merge(".b { color: red; top: 0; }\n", ".b { color: blue; top: 0; }\n", ".b { color: blue; }\n")
    assert merged.text == ".b { color: red; }\n"


def test_new_rule_comes_before_the_theme_rules():
    merged = merge(".b { color: red; }\n.mine { top: 0; }\n", ".b { color: blue; }\n", ".b { color: blue; }\n.new { left: 0; }\n")
    assert merged.conflicts == 0
    assert merged.text.index(".new") < merged.text.index(".mine")
    assert ".b { color: red; }" in merged.text


OWN = "\n/* 테마 */\n.b { top: 1px; }\n@media (min-width: 9px) {\n  .b { top: 2px; }\n  .b { left: 0; }\n}\n"


def test_rules_both_sides_added_at_the_same_place_are_both_kept():
    """읽을 수 없는 모양(여러 줄짜리 @media, 같은 선택자 두 번)이어도 서로 더하기만 했으면 정할 것이 없다."""
    old, added = ".a { top: 0; }\n", "\n/* 틀 */\n.new { color: red; }\n"
    merged = merge(old + OWN, old, old + added)

    assert (merged.text, merged.conflicts) == (old + added + OWN, 0)


@pytest.mark.parametrize("added", ["  top: 1px;\n", ".new { left: 0;\n", "@import 'a.css';\n"])
def test_pieces_that_are_not_whole_rules_are_left_to_people(added):
    old = ".a {\n}\n"
    merged = merge(old.replace("{\n", "{\n" + OWN), old, old.replace("{\n", "{\n" + added))

    assert merged.conflicts == 1


def test_rule_removed_by_the_theme_stays_removed_and_is_told():
    merged = merge(".a { top: 1px; }\n", ".a { top: 0; }\n.b { color: blue; }\n", ".a { top: 0; }\n.b { color: green; }\n")
    assert (merged.text, merged.conflicts) == (".a { top: 1px; }\n", 0)
    assert ".b" in merged.notes[0]


def test_rule_inside_one_line_media_query_is_merged():
    old = "@media (min-width: 9px) { .b { color: blue; top: 0; } }\n"
    merged = merge(old.replace("blue", "red"), old, old.replace("top: 0", "top: 1px"))
    assert (merged.text, merged.conflicts) == ("@media (min-width: 9px) { .b { color: red; top: 1px; } }\n", 0)


@pytest.mark.parametrize("mine, old, new", [
    # 줄임 속성과 풀어 쓴 속성은 순서에 따라 뜻이 바뀐다
    (".b { padding: 9px; }\n", ".b { padding: 0; }\n", ".b { padding: 0; padding-top: 4px; }\n"),
    # 대신 쓸 값을 같은 이름으로 두 번 적은 규칙
    (".b { height: 1px; }\n", ".b { height: 100vh; height: 100dvh; }\n", ".b { height: 90vh; height: 90dvh; }\n"),
    # 한 줄짜리 규칙이 아닌 것
    (".b {\n  color: red;\n}\n", ".b {\n  color: blue;\n}\n", ".b {\n  color: green;\n}\n"),
])
def test_rules_it_cannot_read_safely_are_left_to_people(mine, old, new):
    merged = merge(mine, old, new)
    assert merged.conflicts == 1 and merge_frame.has_conflict(merged.text)


@pytest.mark.parametrize("mine, old, new", [
    ("padding-top: 4px; color: red;", "padding-top: 4px;", "padding: 0; padding-top: 4px;"),  # 뒤에 붙이면 padding-top 이 죽는다
    ("padding-top: 4px; padding: 0; color: red;", "padding-top: 4px; padding: 0;", "padding: 0; padding-top: 4px;"),  # 차례만 고쳤다
    ("top: 5px;", "top: 0;", "top: 0; inset: 0;"),
    ("line-height: 2;", "line-height: 1;", "line-height: 1; font: 14px/1 a;"),
    ("border-top: 0;", "border-top: 1px;", "border-top: 1px; border-color: red;"),
    ("margin-left: 9px;", "margin-left: 0;", "margin-left: 0; margin-inline: 0;"),
    ("row-gap: 9px;", "row-gap: 0;", "row-gap: 0; gap: 0;"),
])
def test_values_that_would_cancel_each_other_are_left_to_people(mine, old, new):
    assert merge(*(f".b {{ {body} }}\n" for body in (mine, old, new))).conflicts == 1


def test_sides_do_not_cancel_each_other():
    merged = merge(".b { margin-top: 9px; }\n", ".b { margin-top: 0; }\n", ".b { margin-top: 0; margin-left: 4px; }\n")
    assert (merged.text, merged.conflicts) == (".b { margin-top: 9px; margin-left: 4px; }\n", 0)


def test_new_rule_that_overrides_an_earlier_one_stays_after_it():
    narrow = "@media (max-width: 9px) { .a { color: green; } }\n"
    merged = merge(".a { color: red; }\n", ".a { color: blue; }\n", ".a { color: blue; }\n" + narrow)
    assert (merged.text, merged.conflicts) == (".a { color: red; }\n" + narrow, 0)


def test_rules_in_another_order_are_left_to_people():
    one, two = ".a { top: 0; }\n", ".b { top: 0; }\n"
    assert merge(one.replace("0", "1px") + two, one + two, two + one).conflicts == 1


def test_rule_between_comments_is_not_a_comment():
    old = ".x { left: 0; }\n/* s */ .a { top: 0; } /* e */\n"
    merged = merge(old.replace("left: 0", "left: 1px"), old, old.replace("top: 0", "top: 9px"))
    assert merged.conflicts == 1 or "top: 9px" in merged.text


def test_theme_colors_are_merged_one_by_one():
    old = "  --gt-ink: #111; /* 글자 */\n  --gt-line: #ddd;\n"
    merged = merge(old.replace("#111", "#123"), old, "  --gt-ink: #111; /* 글자 */\n  --gt-line: #ccc;\n  --gt-new: 0px;\n")
    assert (merged.text, merged.conflicts) == ("  --gt-ink: #123; /* 글자 */\n  --gt-line: #ccc;\n  --gt-new: 0px;\n", 0)


def test_border_radius_is_not_part_of_border():
    merged = merge(".b { border: 0; }\n", ".b { border: 1px; border-radius: 4px; }\n".replace("; border-radius: 4px", ""), ".b { border: 1px; border-radius: 4px; }\n")
    assert (merged.text, merged.conflicts) == (".b { border: 0; border-radius: 4px; }\n", 0)


@pytest.mark.parametrize("comment", ["// 새 설명", "/* 새 설명 */"])
def test_frame_change_in_comments_only_keeps_the_theme(comment):
    merged = merge("'a' => 'mine', // 설명\n", "'a' => '', // 설명\n", f"'a' => '', {comment}\n", "gt.config.php")
    assert (merged.text, merged.conflicts) == ("'a' => 'mine', // 설명\n", 0)


def test_comment_line_inside_a_block_comment_keeps_the_theme():
    text = "/*\n * 머리\n * 인자: a\n */\n$a = 1;\n"
    merged = merge(text.replace("인자: a", "인자: a, 내 것"), text, text.replace("인자: a", "인자: a, b"), "inc/a.php")
    assert (merged.text, merged.conflicts) == (text.replace("인자: a", "인자: a, 내 것"), 0)


@pytest.mark.parametrize("mine, old, new", [
    ("$a = 'https://mine';", "$a = 'https://old';", "$a = 'https://new';"),
    ("$m = 'a // one';", "$m = 'a // old';", "$m = 'a // new';"),
    ("$h = 'image/*'; $lim = 5; $g = '*/';", "$h = 'image/*'; $lim = 1; $g = '*/';", "$h = 'image/*'; $lim = 2; $g = '*/';"),
    ("$a = 9\n    * 1.1;", "$a = 5\n    * 1.1;", "$a = 5\n    * 1.2;"),
    ("$a = 'x  y';$b = 1;", "$a = 'x y';", "$a = 'x   y';"),
])
def test_words_and_sums_are_not_comments(mine, old, new):
    assert merge(mine + "\n", old + "\n", new + "\n", "inc/a.php").conflicts == 1


def test_php_changed_on_both_sides_is_a_conflict():
    merged = merge("$a = 1;\n", "$a = 0;\n", "$a = 2;\n", "inc/a.php")
    assert merged.conflicts == 1
    assert merge_frame.theme_side(merged.text) == "$a = 1;\n"


def php(body):
    return "<?php\n" + body


def test_function_that_the_frame_also_gained_is_an_error():
    before = {"inc/mine.php": php("function gt_rows($a)\n{\n}\n")}
    after = before | {"inc/gt.site.php": php("function gt_rows($a, $b = '')\n{\n}\n")}
    errors, _ = merge_frame.check_functions(before, after)
    assert len(errors) == 1 and "gt_rows" in errors[0] and "inc/mine.php" in errors[0] and "inc/gt.site.php" in errors[0]


def test_function_twice_in_one_file_is_an_error():
    one = php("function gt_a()\n{\n}\n")
    errors, _ = merge_frame.check_functions({"a.php": one}, {"a.php": one + "function gt_a($b)\n{\n}\n"})
    assert len(errors) == 1


def test_function_the_theme_already_defined_twice_is_not_reported():
    files = {"a.php": php("if (1) {\n    function gt_a()\n    {\n    }\n}\n"), "b.php": php("function gt_a()\n{\n}\n")}
    assert merge_frame.check_functions(files, files) == ([], [])


def test_call_to_a_function_that_disappeared_is_an_error():
    before = {"inc/gt.lib.php": php("function gt_old()\n{\n}\n"), "inc/mine.php": php("echo gt_old();\n")}
    errors, _ = merge_frame.check_functions(before, before | {"inc/gt.lib.php": php("")})
    assert len(errors) == 1 and "gt_old" in errors[0] and "inc/mine.php" in errors[0]


@pytest.mark.parametrize("line", ["echo gt_none();", "$a = array_filter($a, 'gt_none');", "add_event('tail_sub', 'gt_none');"])
def test_new_file_that_calls_a_missing_function_is_an_error(line):
    errors, _ = merge_frame.check_functions({}, {"skin/new.php": php(line + "\n")})
    assert len(errors) == 1 and "gt_none" in errors[0] and "skin/new.php" in errors[0]


@pytest.mark.parametrize("line", ["// gt_none() 이 낸다", "/** gt_none() 이 낸다 */", "$_COOKIE['gt_none'];", "$a->gt_none();"])
def test_words_that_are_not_calls_are_ignored(line):
    assert merge_frame.check_functions({}, {"skin/new.php": php(line + "\n")}) == ([], [])


def test_function_inside_a_comment_does_not_count():
    errors, _ = merge_frame.check_functions({}, {"a.php": php("/* function gt_a() {} */\n$b = 'image/*'; gt_a(); /* x */\n")})
    assert len(errors) == 1 and "gt_a" in errors[0]


def test_call_that_was_already_missing_is_not_reported():
    files = {"a.php": php("if (function_exists('gt_none')) gt_none();\n")}
    assert merge_frame.check_functions(files, files) == ([], [])


def test_lines_the_frame_changed_are_listed_for_each_conflict():
    text = "x\n<<<<<<< 테마\nmine\n||||||| 옛 틀\nsame\nold\n=======\nsame\nnew\n>>>>>>> 새 틀\ny\n"
    assert merge_frame.frame_changes(text) == [["- old", "+ new"]]


def test_changed_arguments_are_told_only_for_files_that_still_call_the_old_way():
    before = {"lib.php": php("function gt_a($key)\n{\n}\n"), "mine.php": php("gt_a('x');\n"), "frame.php": php("gt_a('x');\n")}
    after = before | {"lib.php": php("function gt_a($table)\n{\n}\n"), "frame.php": php("gt_a($t);\n")}
    errors, notes = merge_frame.check_functions(before, after)
    assert errors == [] and len(notes) == 1 and "mine.php" in notes[0] and "frame.php" not in notes[0]


def test_class_names_the_frame_newly_uses_are_told():
    notes = merge_frame.check_classes({"css/a.css": ".gt-a { top: 0; }"}, {"css/a.css": ".gt-a { top: 0; } .gt-compare { top: 0; }"},
                                      {"css/mine.css": ".gt-a { left: 0; } .gt-compare { left: 0; }"})
    assert len(notes) == 1 and "gt-compare" in notes[0] and "css/mine.css" in notes[0]
