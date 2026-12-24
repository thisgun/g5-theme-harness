<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/*
 * 홈의 상품 카드. item_list 가 부르며 $this 는 item_list 다. 상품이 없으면 아무것도 내지 않아 구역째 빠진다.
 * 「담기」는 상품 목록과 같은 스크립트(js/theme.shop.list.js)가 맡는다. sct_li, sct_btn, btn_cart, cart-layer 는 그 스크립트가 찾는 이름이다.
 */
$gt_rows = array_filter((array) $list);
if (!$gt_rows) return;
$gt_names = gt_category_names();
$gt_is_rank = strpos($this->css, 'gt-cards--rank') !== false;
$gt_is_best = strpos($this->css, 'gt-cards--best') !== false && count($gt_rows) >= 5;
$gt_css = $gt_is_best ? $this->css : trim(str_replace('gt-cards--best', '', $this->css));
?>
<ul class="gt-cards <?php echo $gt_css; ?><?php echo strpos($gt_css, 'gt-cards--rail') === false ? ' gt-reveal-group' : ''; ?>"<?php echo strpos($gt_css, 'gt-cards--rail') !== false ? ' data-gt-track' : ''; ?>>
<?php foreach (array_values($gt_rows) as $gt_i => $row) {
    $gt_name = get_text(stripslashes($row['it_name']));
    $gt_price = (int) get_price($row);
    $gt_list_price = (int) $row['it_cust_price'];
    $gt_off = (!$row['it_tel_inq'] && $gt_list_price > $gt_price && $gt_price > 0) ? (int) floor(($gt_list_price - $gt_price) / $gt_list_price * 100) : 0;
    $gt_soldout = is_soldout($row['it_id'], true);
    $gt_is_big = $gt_is_best && $gt_i === 0;
    $gt_root = substr($row['ca_id'], 0, 2);
?>
    <li class="gt-card sct_li<?php echo ($gt_is_big ? ' gt-card--big' : '').($gt_soldout ? ' is-soldout' : ''); ?>">
        <a href="<?php echo shop_item_url($row['it_id']); ?>">
            <span class="gt-card__img"><?php echo gt_item_image($row, $gt_is_big ? 1200 : $this->img_width, $gt_name); ?><?php if ($gt_is_rank) { ?><span class="gt-card__rank"><span class="gt-sr">순위 </span><?php echo $gt_i + 1; ?></span><?php } ?><?php if ($gt_soldout) { ?><span class="gt-card__soldout">품절</span><?php } ?></span>
            <?php if (isset($gt_names[$gt_root])) { ?><span class="gt-card__cat"><?php echo gt_e($gt_names[$gt_root]); ?></span><?php } ?>
            <span class="gt-card__name"><?php echo $gt_name; ?></span>
            <?php if ($gt_is_big && $row['it_basic']) { ?><span class="gt-card__desc"><?php echo gt_e(gt_plain($row['it_basic'], 80)); ?></span><?php } ?>
            <span class="gt-card__price">
                <?php if ($gt_off > 0) { ?><em><?php echo $gt_off; ?>%</em><?php } ?>
                <strong><?php echo display_price($gt_price, $row['it_tel_inq']); ?></strong>
                <?php if ($gt_off > 0) { ?><del><span class="gt-sr">정가 </span><?php echo display_price($gt_list_price); ?></del><?php } ?>
            </span>
            <?php if ($row['it_use_cnt'] > 0) { ?><span class="gt-card__score"><i aria-hidden="true">★</i><span class="gt-sr">별점 </span><?php echo gt_e($row['it_use_avg']); ?> (후기 <?php echo number_format($row['it_use_cnt']); ?>)</span><?php } ?>
        </a>
        <?php if (!$gt_soldout && !$row['it_tel_inq']) { ?>
        <div class="sct_btn"><button type="button" class="btn_cart gt-add" data-it_id="<?php echo gt_e($row['it_id']); ?>"><?php echo gt_icon('plus'); ?>담기<span class="gt-sr">: <?php echo $gt_name; ?></span></button></div>
        <div class="cart-layer"></div>
        <?php } ?>
    </li>
<?php } ?>
</ul>
