<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/* 홈의 상품 카드. item_list 가 부르며 $this 는 item_list 다. 상품이 없으면 아무것도 내지 않아 구역째 빠진다. */
$gt_rows = array_filter((array) $list);
if (!$gt_rows) return;
?>
<ul class="gt-cards gt-reveal-group">
<?php foreach ($gt_rows as $row) {
    $gt_name = get_text(stripslashes($row['it_name']));
    $gt_price = (int) get_price($row);
    $gt_list_price = (int) $row['it_cust_price'];
    $gt_off = (!$row['it_tel_inq'] && $gt_list_price > $gt_price && $gt_price > 0) ? (int) floor(($gt_list_price - $gt_price) / $gt_list_price * 100) : 0;
    $gt_soldout = is_soldout($row['it_id'], true);
?>
    <li class="gt-card<?php echo $gt_soldout ? ' is-soldout' : ''; ?>">
        <a href="<?php echo shop_item_url($row['it_id']); ?>">
            <span class="gt-card__img"><?php echo get_it_image($row['it_id'], $this->img_width, $this->img_height, '', '', $gt_name); ?><?php if ($gt_soldout) { ?><span class="gt-card__soldout">품절</span><?php } ?></span>
            <span class="gt-card__name"><?php echo $gt_name; ?></span>
            <?php if ($this->view_it_basic && $row['it_basic']) { ?><span class="gt-card__desc"><?php echo gt_e(strip_tags(stripslashes($row['it_basic']))); ?></span><?php } ?>
            <span class="gt-card__price">
                <?php if ($gt_off > 0) { ?><em><?php echo $gt_off; ?>%</em><?php } ?>
                <strong><?php echo display_price($gt_price, $row['it_tel_inq']); ?></strong>
                <?php if ($gt_off > 0) { ?><del><span class="gt-sr">정가 </span><?php echo display_price($gt_list_price); ?></del><?php } ?>
            </span>
        </a>
    </li>
<?php } ?>
</ul>
