<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

// 커뮤니티의 새 글. 쇼핑몰에서 커뮤니티로 가는 길이다
$gt_talk = '';
foreach (gt_services() ? array_slice($gt_config['talk_boards'], 0, 3) : array() as $gt_board) {
    if (($gt_board = gt_readable_board($gt_board)) !== '') $gt_talk .= latest('theme/gt_list', $gt_board, 5, 60);
}
if ($gt_talk === '') return;
?>
<section class="gt-section" aria-labelledby="gt-talk">
    <?php echo gt_section_head('gt-talk', gt_home_text('talk', '커뮤니티 이야기'), gt_more_link(G5_URL.'/', '커뮤니티 가기')); ?>
    <div class="gt-boards"><?php echo $gt_talk; ?></div>
</section>
