<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/*
 * 커뮤니티 홈(inc/feed/)과 오른쪽 칸(inc/aside/)이 쓰는 자료 읽기.
 * 게시판을 넘나들며 글과 댓글을 모으므로, 지금 보는 사람이 읽을 수 있는 게시판만 보고 비밀글은 뺀다.
 */

/** 지금 보는 사람이 읽을 수 있는 게시판. SQL 의 in () 안에 넣는 글자다. */
function gt_readable_board_ids()
{
    global $g5, $member;

    static $ids = null;
    if ($ids !== null) return $ids;
    if (function_exists('g5_visible_board_ids')) return $ids = g5_visible_board_ids(true);
    // 코어에 위 함수가 없는 판: 본인확인이나 그룹 접근 권한이 필요한 게시판은 아예 뺀다
    $level = (int) $member['mb_level'];
    $found = array();
    $result = sql_query(" select a.bo_table from {$g5['board_table']} a join {$g5['group_table']} b on a.gr_id = b.gr_id
                where a.bo_list_level <= {$level} and a.bo_read_level <= {$level} and a.bo_use_cert = '' and b.gr_use_access = 0 ");
    while ($row = sql_fetch_array($result)) $found[] = "'".sql_real_escape_string($row['bo_table'])."'";
    return $ids = $found ? implode(',', $found) : "''";
}

/**
 * 글과 댓글을 모을 게시판(글이 많은 차례로 100개까지). 코어의 「새글」처럼 전체 검색에서 뺀 게시판과 모바일 전용 게시판은 뺀다.
 * 항목: name, paid(글을 읽을 때 포인트가 드는가). 아이디로 찾는다.
 * 코어의 새글 표를 읽지 않는 까닭: 며칠 지난 글을 지우므로 글이 뜸한 사이트에서는 비어 있다.
 */
function gt_talking_boards()
{
    global $g5;

    static $boards = null;
    if ($boards !== null) return $boards;
    $boards = array();
    $result = sql_query(" select bo_table, bo_subject, bo_read_point from {$g5['board_table']} where bo_use_search = 1 and bo_device <> 'mobile' and bo_table in (".gt_readable_board_ids().")
                order by bo_count_write + bo_count_comment desc limit 100 ");
    while ($row = sql_fetch_array($result)) $boards[$row['bo_table']] = array('name' => $row['bo_subject'], 'paid' => $row['bo_read_point'] < 0);
    return $boards;
}

/**
 * 게시판마다 같은 질의를 한 번에 묻는다. $select 의 {write} 는 글 표, {board} 는 게시판의 차례(0부터)로 바뀐다.
 * 게시판마다 글자 비교 방식(collation)이 다르면 합칠 수 없으므로, 여기서는 숫자와 날짜만 고르고 글은 gt_write_row() 로 읽는다.
 */
function gt_ask_boards($tables, $select, $order)
{
    global $g5;

    $rows = array();
    if (!$tables) return $rows;
    $parts = array();
    foreach (array_values($tables) as $n => $table) $parts[] = 'select * from ('.str_replace(array('{write}', '{board}'), array($g5['write_prefix'].$table, $n), $select).') t'.$n;
    $result = sql_query(implode(' union all ', $parts).' order by '.$order);
    while ($row = sql_fetch_array($result)) $rows[] = array('table' => $tables[(int) $row['board_no']]) + $row;
    return $rows;
}

function gt_write_row($table, $wr_id)
{
    global $g5;

    return sql_fetch(" select wr_subject, wr_content, wr_name from {$g5['write_prefix']}{$table} where wr_id = ".(int) $wr_id);
}

/** 최근 댓글. 비밀 댓글, 비밀글에 달린 댓글, 포인트를 내야 읽는 게시판의 댓글은 뺀다. 항목: text, name, time, board, url */
function gt_recent_comments($limit)
{
    $boards = array_filter(gt_talking_boards(), function ($board) { return !$board['paid']; });
    $limit = (int) $limit;
    $rows = gt_ask_boards(array_keys($boards), "select {board} as board_no, c.wr_id, c.wr_parent, c.wr_datetime from {write} c join {write} p on p.wr_id = c.wr_parent
                where c.wr_is_comment = 1 and c.wr_option not like '%secret%' and p.wr_option not like '%secret%' order by c.wr_id desc limit {$limit}", "wr_datetime desc limit {$limit}");
    $comments = array();
    foreach ($rows as $row) {
        $write = gt_write_row($row['table'], $row['wr_id']);
        $text = $write ? gt_cut($write['wr_content'], 60) : '';
        if ($text === '') continue;
        $comments[] = array('text' => $text, 'name' => $write['wr_name'], 'time' => $row['wr_datetime'], 'board' => $boards[$row['table']]['name'],
            'url' => get_pretty_url($row['table'], $row['wr_parent']).'#c_'.(int) $row['wr_id']);
    }
    return $comments;
}

/**
 * 게시판마다 최근 글 100개를 모아 많이 본 순서로 낸다. 운영자의 글(news_board)은 뺀다. 항목: subject, comments, board, url
 * 최근 $days 일의 글이 먼저다. 모자라면 그보다 오래된 글로 채운다.
 */
function gt_best_posts($limit, $days = 30)
{
    global $gt_config;

    $boards = gt_talking_boards();
    unset($boards[$gt_config['news_board']]);
    $since = date('Y-m-d H:i:s', G5_SERVER_TIME - $days * 86400);
    $rows = gt_ask_boards(array_keys($boards), "select {board} as board_no, wr_id, wr_hit, wr_comment, wr_datetime, wr_datetime >= '{$since}' as is_new from {write}
                where wr_is_comment = 0 and wr_option not like '%secret%' order by wr_id desc limit 100", 'is_new desc, wr_hit desc, wr_datetime desc limit '.(int) $limit);
    usort($rows, function ($a, $b) { return $b['wr_hit'] - $a['wr_hit']; });
    $posts = array();
    foreach ($rows as $row) {
        $write = gt_write_row($row['table'], $row['wr_id']);
        if (!$write) continue;
        $posts[] = array('subject' => $write['wr_subject'], 'comments' => (int) $row['wr_comment'], 'board' => $boards[$row['table']]['name'], 'url' => get_pretty_url($row['table'], $row['wr_id']));
    }
    return $posts;
}

/** 관리자 「FAQ관리」의 질문과 답 */
function gt_faqs($limit)
{
    global $g5;

    $faqs = array();
    if (empty($g5['faq_table']) || empty($g5['faq_master_table'])) return $faqs;
    $result = sql_query(" select a.fa_subject, a.fa_content from {$g5['faq_table']} a join {$g5['faq_master_table']} b on a.fm_id = b.fm_id
                order by b.fm_order, b.fm_id, a.fa_order, a.fa_id limit ".(int) $limit, false);
    while ($result && $row = sql_fetch_array($result)) $faqs[] = array('question' => gt_plain($row['fa_subject'], 80), 'answer' => conv_content($row['fa_content'], 1));
    return $faqs;
}

/** 커뮤니티 구역의 머리: 제목과 「더보기」 */
function gt_panel_head($name, $url = '', $more = '더보기')
{
    return '<header><h2>'.gt_e($name).'</h2>'.($url !== '' ? '<a class="gt-latest__more" href="'.gt_e($url).'">'.$more.'<span class="gt-sr"> '.gt_e($name).'</span></a>' : '').'</header>';
}
