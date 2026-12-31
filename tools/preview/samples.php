<?php
/*
 * 미리보기의 예시 게시판. tools/preview.py --sample-boards 로 켰을 때만 라우터가 부른다.
 *
 * 테마의 sample/boards.json 에 적은 게시판과 글을 임시 표에 넣고, 그 표로 실제 표를 가린다. 임시 표는 이 요청의 접속에서만 보이고 요청이 끝나면 사라진다.
 * 내용관리 문서를 여는 화면(bbs/content.php)에서는 sample/아이디.html 도 같은 방법으로 얹는다. 첫 화면은 테마가 그 파일을 스스로 읽으므로 얹지 않는다.
 * 넣기가 끝나면 접속을 읽기 전용으로 바꾼다. 임시 표에는 계속 쓸 수 있지만 실제 표에는 DB 가 쓰기를 거절하므로, 조회수도 남지 않는다.
 */
if (PHP_SAPI !== 'cli-server') {
    exit;
}

/** 화면을 보는 데 필요한 보내기(POST): 로그인, 비밀번호 확인, 가입 약관 동의, 자동등록방지, 입력값 확인, 상품의 옵션 고르기 */
const G5_PREVIEW_VIEWING_POSTS = '#^/(bbs/(login_check|password_check|member_confirm|register|register_form|write_token|ajax\.[a-z_.]+)|shop/itemoption|plugin/kcaptcha/[a-z0-9_]+)\.php$#i';

/** 주소를 여는 것만으로도 저장하거나 지우거나 보내는 화면 */
const G5_PREVIEW_SAVING = '#/[^/]*(update|delete|move|good|leave|cancel|recommendmail|errormail|password_lost2|_send)[^/]*\.php$#i';

/**
 * 예시를 얹은 동안 닫을 요청인가. 읽기 전용 접속은 DB 만 막는다. 결제 취소, 메일, 올린 파일은 DB 가 거절해도 이미 나갔거나 남으므로,
 * 보내기는 화면을 보는 데 필요한 것만 연다.
 */
function g5_preview_is_closed($script, $method)
{
    if (preg_match(G5_PREVIEW_SAVING, $script)) {
        return true;
    }
    return !in_array($method, array('GET', 'HEAD'), true) && !preg_match(G5_PREVIEW_VIEWING_POSTS, $script);
}

function g5_preview_samples_stop($why)
{
    http_response_code(500);
    header('Content-Type: text/plain; charset=utf-8');
    exit('미리보기의 예시 게시판: '.$why);
}

/** 한 문장이라도 실패하면 거기서 멈춘다. 가리지 못한 채 넣으면 예시 글이 실제 표로 들어간다. */
function g5_preview_run($sql)
{
    global $g5;

    if (sql_query($sql, false)) {
        return;
    }
    $error = $g5['connect_db'] ? mysqli_error($g5['connect_db']) : '';
    g5_preview_samples_stop('DB 가 거절했습니다. 임시 표를 만들 권한(CREATE TEMPORARY TABLES)이 있는지 보세요. 실제 표는 바뀌지 않았습니다. '.$error);
}

/** 이 요청에서만 $table 자리에 임시 표가 보이게 한다. $from 은 짜임을 가져올 표, $copy 면 그 안의 줄도 옮긴다. */
function g5_preview_hide($table, $from, $copy)
{
    g5_preview_run("create temporary table g5_preview_new like `{$from}`");
    if ($copy) {
        g5_preview_run("insert into g5_preview_new select * from `{$from}`");
    }
    g5_preview_run("alter table g5_preview_new rename `{$table}`");
}

function g5_preview_insert($table, $values)
{
    $set = array();
    foreach ($values as $name => $value) {
        $set[] = "`{$name}` = '".sql_real_escape_string((string) $value)."'";
    }
    g5_preview_run("insert into `{$table}` set ".implode(', ', $set));
}

function g5_preview_value($from, $name, $default)
{
    return isset($from[$name]) ? $from[$name] : $default;
}

/** 게시판의 글과 댓글을 넣고 array(글 수, 댓글 수, 공지 글 번호들) 을 돌려준다. 첫 글이 가장 새 글이다. */
function g5_preview_insert_posts($table, $posts)
{
    $total = count($posts);
    $notices = array();
    $comments = 0;
    foreach ($posts as $n => $post) {
        $id = $n + 1;
        $time = date('Y-m-d H:i:s', time() - (int) round(g5_preview_value($post, 'days', $n) * 86400) - $id * 60);
        $row = array(
            'wr_id' => $id, 'wr_num' => $n - $total, 'wr_parent' => $id, 'wr_comment' => count(g5_preview_value($post, 'comments', array())),
            'ca_name' => g5_preview_value($post, 'category', ''), 'wr_option' => 'html1'.(empty($post['secret']) ? '' : ',secret'),
            'wr_subject' => $post['subject'], 'wr_content' => $post['content'], 'wr_seo_title' => 'sample-'.$id,
            'wr_name' => g5_preview_value($post, 'name', '글쓴이'), 'wr_hit' => g5_preview_value($post, 'hit', 0), 'wr_datetime' => $time, 'wr_last' => $time, 'wr_ip' => '203.0.113.1',
        );
        foreach (g5_preview_value($post, 'fields', array()) as $no => $value) {
            $row['wr_'.(int) $no] = $value;
        }
        g5_preview_insert($table, $row);
        if (!empty($post['notice'])) {
            $notices[] = $id;
        }
    }
    foreach ($posts as $n => $post) {
        foreach (g5_preview_value($post, 'comments', array()) as $order => $comment) {
            $comments++;
            g5_preview_insert($table, array(
                'wr_id' => $total + $comments, 'wr_num' => $n - $total, 'wr_parent' => $n + 1, 'wr_is_comment' => 1, 'wr_comment' => $order + 1,
                'wr_name' => $comment[0], 'wr_content' => $comment[1], 'wr_datetime' => date('Y-m-d H:i:s', time() - 60), 'wr_ip' => '203.0.113.1',
            ));
        }
    }
    return array($total, $comments, $notices);
}

/** 게시판 설정 한 줄. 적지 않은 것은 본뜬 게시판의 값을 따르되, 누구나 읽을 수 있고 포인트가 들지 않게 한다. */
function g5_preview_board_row($id, $board, $base, $counts)
{
    $row = array(
        'bo_table' => $id, 'bo_subject' => $board['name'], 'bo_mobile_subject' => $board['name'], 'bo_skin' => $board['skin'], 'bo_mobile_skin' => $board['skin'], 'bo_device' => 'both',
        'bo_use_category' => empty($board['categories']) ? 0 : 1, 'bo_category_list' => g5_preview_value($board, 'categories', ''),
        'bo_count_write' => $counts[0], 'bo_count_comment' => $counts[1], 'bo_notice' => implode(',', $counts[2]),
        'bo_list_level' => 1, 'bo_read_level' => 1, 'bo_comment_level' => 1, 'bo_write_level' => g5_preview_value($board, 'write_level', 1),
        'bo_read_point' => 0, 'bo_write_point' => 0, 'bo_comment_point' => 0, 'bo_download_point' => 0,
        'bo_upload_count' => g5_preview_value($board, 'upload_count', 0), 'bo_use_secret' => empty($board['secret_only']) ? 1 : 2, 'bo_use_cert' => '', 'bo_use_search' => 1, 'bo_sort_field' => '',
        'bo_include_head' => '_head.php', 'bo_include_tail' => '_tail.php', 'bo_content_head' => '', 'bo_content_tail' => '', 'bo_mobile_content_head' => '', 'bo_mobile_content_tail' => '',
    );
    for ($no = 1; $no <= 10; $no++) {
        $row['bo_'.$no.'_subj'] = isset($board['field_names'][$no]) ? $board['field_names'][$no] : '';
        $row['bo_'.$no] = '';
    }
    return array_merge($base, $row);
}

/** 글이 있는 실제 게시판은 가리지 않는다. 내용관리 문서처럼, 없거나 빈 자리에만 예시가 나온다. */
function g5_preview_has_posts($id)
{
    global $g5;

    return sql_fetch("select bo_table from `{$g5['board_table']}` where bo_table = '{$id}'", false)
        && sql_fetch("select wr_id from `{$g5['write_prefix']}{$id}` limit 1", false);
}

/** 얹을 게시판: 예시에 적혀 있고, 실제 게시판이 없거나 비어 있는 것 */
function g5_preview_boards_to_add($samples)
{
    $boards = array();
    foreach ($samples as $id => $board) {
        if (!preg_match('/^[a-z0-9_]{1,20}$/i', $id)) {
            g5_preview_samples_stop('쓸 수 없는 게시판 아이디입니다: '.$id);
        }
        if (!g5_preview_has_posts($id)) {
            $boards[$id] = $board;
        }
    }
    return $boards;
}

function g5_preview_add_faq($faqs)
{
    global $g5;

    $master = $faqs ? sql_fetch("select fm_id from `{$g5['faq_master_table']}` order by fm_order, fm_id limit 1", false) : null;
    if (!$master || sql_fetch("select fa_id from `{$g5['faq_table']}` limit 1", false)) {
        return;
    }
    g5_preview_hide($g5['faq_table'], $g5['faq_table'], false);
    foreach ($faqs as $order => $faq) {
        g5_preview_insert($g5['faq_table'], array('fm_id' => $master['fm_id'], 'fa_subject' => $faq[0], 'fa_content' => $faq[1], 'fa_order' => $order));
    }
}

/** 얹을 문서: 테마의 sample/ 에 있고, 내용관리에는 없거나 비어 있는 것. 아이디 => 본문 */
function g5_preview_docs_to_add($folder)
{
    global $g5;

    $docs = array();
    foreach (glob($folder.'/*.html') ?: array() as $file) {
        $id = basename($file, '.html');
        if (!preg_match('/^[a-z0-9_]{1,20}$/', $id)) {
            continue;
        }
        $co = sql_fetch("select co_content from `{$g5['content_table']}` where co_id = '{$id}'", false);
        $text = $co ? html_entity_decode(strip_tags($co['co_content'], '<img><iframe><video><audio><embed><object>'), ENT_QUOTES, 'UTF-8') : '';
        if (preg_match('/^[\s\x{00a0}]*$/u', $text)) {
            $docs[$id] = file_get_contents($file);
        }
    }
    return $docs;
}

function g5_preview_add_docs($docs)
{
    global $g5;

    if (!$docs) {
        return;
    }
    g5_preview_hide($g5['content_table'], $g5['content_table'], true);
    foreach ($docs as $id => $html) {
        g5_preview_run("delete from `{$g5['content_table']}` where co_id = '{$id}'");
        g5_preview_insert($g5['content_table'], array(
            'co_id' => $id, 'co_html' => 1, 'co_subject' => preg_match('/<!--\s*문서 제목:\s*(.+?)\s*-->/u', $html, $found) ? $found[1] : $id, 'co_content' => $html,
            'co_seo_title' => $id, 'co_skin' => 'theme/basic', 'co_mobile_skin' => 'theme/basic', 'co_tag_filter_use' => 1,
        ));
    }
}

/** common.php 가 DB 에 이어진 바로 뒤에 라우터가 부른다. */
function g5_preview_samples()
{
    global $g5;

    $folder = G5_PATH.'/theme/'.getenv('G5_PREVIEW_THEME').'/sample';
    $data = array('boards' => array()); // 문서만 있는 테마에는 boards.json 이 없다
    if (is_file($folder.'/boards.json')) {
        $data = json_decode((string) file_get_contents($folder.'/boards.json'), true);
        if (empty($data['boards'])) {
            g5_preview_samples_stop('sample/boards.json 을 읽지 못했습니다. '.json_last_error_msg());
        }
    }
    $base = sql_fetch("select b.* from `{$g5['board_table']}` b join `{$g5['group_table']}` g on g.gr_id = b.gr_id where g.gr_use_access = 0 order by b.bo_table = 'free' desc, b.bo_table limit 1", false);
    if (!$base && $data['boards']) {
        g5_preview_samples_stop('짜임을 본뜰 게시판이 없습니다. 접근 제한이 없는 그룹에 게시판이 하나는 있어야 합니다.');
    }
    $boards = g5_preview_boards_to_add($data['boards']);

    // 빈 값을 넣는 칸이 많아 넣는 동안만 느슨하게 한다
    $mode = sql_fetch('select @@session.sql_mode as mode', false);
    g5_preview_run("set session sql_mode = ''");
    g5_preview_hide($g5['board_table'], $g5['board_table'], true);
    // 코어의 get_uniqid() 는 이 표에 넣기를 성공할 때까지 돈다. 가리지 않으면 글쓰기 화면이 끝나지 않는다
    g5_preview_hide($g5['uniqid_table'], $g5['uniqid_table'], false);
    foreach ($boards as $id => $board) {
        $table = $g5['write_prefix'].$id;
        g5_preview_hide($table, $g5['write_prefix'].$base['bo_table'], false);
        $counts = g5_preview_insert_posts($table, $board['posts']);
        g5_preview_run("delete from `{$g5['board_table']}` where bo_table = '{$id}'");
        g5_preview_insert($g5['board_table'], g5_preview_board_row($id, $board, $base, $counts));
    }
    if ($_SERVER['SCRIPT_NAME'] === '/bbs/content.php') {
        g5_preview_add_docs(g5_preview_docs_to_add($folder));
    }
    g5_preview_add_faq(g5_preview_value($data, 'faq', array()));
    g5_preview_run("set session sql_mode = '".sql_real_escape_string($mode['mode'])."'");
    g5_preview_run('set session transaction read only');
}
