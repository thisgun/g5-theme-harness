<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/* 새 글. gt.config.php 의 news_board 는 제목과 날짜로, photo_board 는 작은 사진과 함께 낸다. 읽을 수 있는 게시판만 나온다. */
$gt_news = gt_news_board();
$gt_photos = gt_news_board('photo_board');
if ($gt_news === '' && $gt_photos === '') return;
$gt_id = gt_e($gt_page_id);
?>
<section class="gt-sec" id="<?php echo $gt_id; ?>" aria-labelledby="<?php echo $gt_id; ?>-title">
    <div class="gt-sec__in">
        <?php echo gt_section_head($gt_page_id.'-title', gt_home_text('news', '새 소식')); ?>
        <div class="gt-news<?php echo $gt_news !== '' && $gt_photos !== '' ? ' is-split' : ''; ?>">
            <?php if ($gt_news !== '') { ?><div class="gt-reveal"><?php echo latest('theme/gt_list', $gt_news, 5, 60); ?></div><?php } ?>
            <?php if ($gt_photos !== '') { ?><div class="gt-reveal"><?php echo latest('theme/gt_photo', $gt_photos, 3, 60); ?></div><?php } ?>
        </div>
    </div>
</section>
