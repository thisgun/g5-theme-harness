<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/* 사례(납품, 시공, 작업). gt.config.php 의 photo_board 의 최신 글 넷: 첫 글은 사진과 함께 크게, 나머지는 줄로 낸다. */
$gt_board = gt_news_board('photo_board');
$gt_list = $gt_board !== '' ? latest('theme/gt_case', $gt_board, 4, 80) : '';
if (trim($gt_list) === '') return; // 글이 없으면 제목만 남기지 않는다
$gt_id = gt_e($gt_page_id);
$gt_text = gt_home_text('cases', '사례');
?>
<section class="gt-sec" id="<?php echo $gt_id; ?>" aria-labelledby="<?php echo $gt_id; ?>-title">
    <div class="gt-sec__in">
        <?php echo gt_section_head($gt_page_id.'-title', $gt_text, gt_more_link(get_pretty_url($gt_board), $gt_text['name'].' 모두 보기')); ?>
        <?php echo $gt_list; ?>
    </div>
</section>
