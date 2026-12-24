<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

$gt_reviews = gt_recent_reviews(4);
if (!$gt_reviews) return;
$gt_summary = gt_review_summary();
$gt_side = '<div class="gt-score"><b>'.number_format($gt_summary['score'], 1).'</b><div>'.gt_stars($gt_summary['score'])
    .'<p>후기 '.number_format($gt_summary['count']).'개의 평균</p>'.gt_more_link(G5_SHOP_URL.'/itemuselist.php', '후기 모두 보기').'</div></div>';
?>
<section class="gt-section" aria-labelledby="gt-reviews">
    <?php echo gt_section_head('gt-reviews', gt_home_text('reviews', '사용후기'), $gt_side); ?>
    <ul class="gt-reviews gt-reveal-group">
        <?php foreach ($gt_reviews as $gt_item) { ?>
        <li class="gt-review">
            <a href="<?php echo shop_item_url($gt_item['it_id']); ?>#sit_use">
                <span class="gt-card__img"><?php echo gt_lazy(get_itemuselist_thumbnail($gt_item['it_id'], $gt_item['is_content'], 600, 600)); ?></span>
                <?php echo gt_stars($gt_item['is_score']); ?>
                <strong class="gt-review__title"><?php echo get_text($gt_item['is_subject']); ?></strong>
                <span class="gt-review__text"><?php echo gt_e(gt_plain($gt_item['is_content'], 160)); ?></span>
                <span class="gt-review__item"><?php echo get_text($gt_item['it_name']); ?></span>
                <span class="gt-review__meta"><?php echo get_text($gt_item['is_name']); ?> · <time datetime="<?php echo substr($gt_item['is_time'], 0, 10); ?>"><?php echo str_replace('-', '.', substr($gt_item['is_time'], 0, 10)); ?></time></span>
            </a>
        </li>
        <?php } ?>
    </ul>
</section>
