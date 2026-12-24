<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/* 분류 바로 가기. 할인상품을 켠 사이트는 마지막 칸이 할인상품이다. */
$gt_has_sale = isset($gt_types[5]);
$gt_shortcuts = gt_category_shortcuts($gt_has_sale ? 7 : 8);
if (count($gt_shortcuts) < 2) return;
?>
<nav class="gt-quick" aria-label="분류 바로 가기">
    <ul class="gt-quick__board">
        <?php foreach ($gt_shortcuts as $gt_item) { ?>
        <li><a href="<?php echo gt_e($gt_item['url']); ?>">
            <span class="gt-quick__icon"><?php echo gt_item_image($gt_item['item'], 160, ''); ?></span>
            <?php echo gt_e($gt_item['name']); ?>
        </a></li>
        <?php } ?>
        <?php if ($gt_has_sale) { ?>
        <li class="is-sale"><a href="<?php echo gt_e($gt_types[5]['url']); ?>">
            <span class="gt-quick__icon"><?php echo gt_icon('percent'); ?></span>
            <?php echo gt_e($gt_types[5]['name']); ?>
        </a></li>
        <?php } ?>
    </ul>
</nav>
