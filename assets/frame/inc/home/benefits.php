<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

$gt_cards = array_slice(gt_benefits(), 0, 2);
if (!$gt_cards) return;

$gt_art = array(
    'coupon' => '<path class="a" d="M10 50h180v26a14 14 0 000 28v26H10v-26a14 14 0 000-28z"/><path class="c" d="M132 58v10m0 10v10m0 10v10m0 10v6"/><path class="b" d="M34 76h72v10H34zM34 96h46v10H34z"/>',
    'point'  => '<ellipse class="d" cx="100" cy="168" rx="82" ry="9"/><circle class="b" cx="66" cy="112" r="54"/><circle class="a" cx="122" cy="104" r="62"/><circle class="b" cx="122" cy="104" r="50"/><path class="e" d="M110 130V80h16a15 15 0 010 30h-16"/>',
    'box'    => '<ellipse class="d" cx="102" cy="170" rx="82" ry="9"/><rect class="a" x="30" y="62" width="140" height="104" rx="10"/><path class="b" d="M88 62h24v44l-12-9-12 9z"/><rect class="b" x="46" y="138" width="34" height="14" rx="3"/>',
);
?>
<section class="gt-benefits gt-reveal-group<?php echo count($gt_cards) < 2 ? ' is-single' : ''; ?>" aria-label="혜택">
    <?php foreach ($gt_cards as $gt_item) { ?>
    <article class="gt-benefit gt-benefit--<?php echo $gt_item['art']; ?>">
        <p class="gt-benefit__label"><?php echo gt_e($gt_item['label']); ?></p>
        <h2><?php echo gt_e($gt_item['title']); ?></h2>
        <p><?php echo gt_e($gt_item['text']); ?></p>
        <a class="gt-btn" href="<?php echo gt_e($gt_item['url']); ?>"><?php echo gt_e($gt_item['link']); ?></a>
        <svg class="gt-benefit__art" viewBox="0 0 200 180" aria-hidden="true"><?php echo $gt_art[$gt_item['art']]; ?></svg>
    </article>
    <?php } ?>
</section>
