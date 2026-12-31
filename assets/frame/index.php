<?php
if (!defined('_INDEX_')) define('_INDEX_', true);
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

include_once(G5_THEME_PATH.'/inc/gt.lib.php');

if (G5_COMMUNITY_USE === false && gt_uses_shop()) {
    include_once(G5_THEME_SHOP_PATH.'/index.php');
    return;
}

if (!empty($gt_config['sections'])) {
    include G5_THEME_PATH.'/inc/site.php';
    return;
}

if (!empty($gt_config['feed'])) {
    include G5_THEME_PATH.'/inc/feed.php';
    return;
}

include_once(G5_THEME_PATH.'/head.php');

// 지금 보는 사람이 볼 수 있는 게시판만 보여 준다. 코어의 latest() 가 스스로 가리지 않는 판에서는
// 본인확인이나 그룹 접근 권한이 필요한 게시판을 최고관리자에게만 낸다
$gt_open_only = $is_admin === 'super' || function_exists('g5_board_visible') ? '' : " and a.bo_use_cert = '' and coalesce(b.gr_use_access, 0) = 0 ";
$gt_boards = array();
$gt_result = sql_query(" select a.bo_table, a.bo_subject
            from {$g5['board_table']} a left join {$g5['group_table']} b on (a.gr_id = b.gr_id)
            where a.bo_device <> 'mobile' and a.bo_list_level <= '".(int) $member['mb_level']."' {$gt_open_only}
            order by b.gr_order, a.bo_order ");
while ($gt_row = sql_fetch_array($gt_result)) $gt_boards[] = $gt_row['bo_table'];
?>
<section class="gt-section gt-boards gt-reveal-group" aria-label="최신 글">
    <?php foreach ($gt_boards as $gt_board) echo latest('theme/gt_list', $gt_board, 5, 40); ?>
</section>
<?php
include_once(G5_THEME_PATH.'/tail.php');
