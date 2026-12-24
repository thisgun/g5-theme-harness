<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/* 할인상품 가운데 할인율이 높은 세 가지. 정가보다 내리지 않은 상품과 값이 없는 전화 문의 상품은 뺀다. 옵션까지 모두 품절인지는 코어만 알므로 gt_sale_ids() 가 거른다. 끝나는 날은 영카트에 넣을 자리가 없어 보여 주지 않는다. */
if (!isset($gt_types[5])) return;
$gt_ids = gt_sale_ids(3);
if (!$gt_ids) return;
$gt_cards = gt_item_cards(array('type' => 5, 'where' => "it_id in ('".implode("','", $gt_ids)."')", 'order' => 'it_price / it_cust_price, it_id', 'count' => 3, 'css' => 'gt-cards--deal'));
?>
<section class="gt-sale" aria-labelledby="gt-sale">
    <div class="gt-sale__in">
        <?php echo gt_section_head('gt-sale', gt_home_text('sale', $gt_types[5]['name']), gt_more_link($gt_types[5]['url'], '할인상품 모두 보기')); ?>
        <?php echo $gt_cards; ?>
    </div>
</section>
