<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

if (!isset($gt_types[3])) return;
$gt_cards = gt_item_cards(array('type' => 3, 'count' => 10, 'css' => 'gt-cards--rail'));
if ($gt_cards === '') return;
?>
<section class="gt-section" aria-labelledby="gt-new">
    <?php echo gt_section_head('gt-new', gt_home_text('new', $gt_types[3]['name']), gt_more_link($gt_types[3]['url'], '최신상품 모두 보기')); ?>
    <div class="gt-rail" data-gt-rail>
        <?php echo $gt_cards; ?>
        <button type="button" class="gt-round gt-rail__prev" data-gt-prev hidden><?php echo gt_icon('prev'); ?><span class="gt-sr">이전 상품</span></button>
        <button type="button" class="gt-round gt-rail__next" data-gt-next hidden><?php echo gt_icon('next'); ?><span class="gt-sr">다음 상품</span></button>
    </div>
</section>
