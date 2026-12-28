<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

// 쇼핑몰의 새 상품. 커뮤니티에서 쇼핑몰로 가는 길이다
$gt_types = gt_uses_shop() ? gt_shop_types() : array();
if (!isset($gt_types[3])) return;
$gt_cards = gt_item_cards(array('type' => 3, 'count' => 8, 'css' => 'gt-cards--rail'));
if ($gt_cards === '') return;
add_stylesheet('<link rel="stylesheet" href="'.G5_THEME_CSS_URL.'/gt.home.css">', 101);
add_javascript('<script src="'.G5_THEME_JS_URL.'/theme.shop.list.js"></script>', 10); // 카드의 「담기」
$gt_text = gt_home_text('items', '쇼핑몰 새 상품');
?>
<section class="gt-latest--wide">
    <?php echo gt_panel_head($gt_text['name'], $gt_types[3]['url']); ?>
    <div class="gt-rail" data-gt-rail>
        <?php echo $gt_cards; ?>
        <button type="button" class="gt-round gt-rail__prev" data-gt-prev hidden><?php echo gt_icon('prev'); ?><span class="gt-sr">이전 상품</span></button>
        <button type="button" class="gt-round gt-rail__next" data-gt-next hidden><?php echo gt_icon('next'); ?><span class="gt-sr">다음 상품</span></button>
    </div>
</section>
