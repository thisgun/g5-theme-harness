<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/* 추천상품과 히트상품 */
$gt_tabs = array();
foreach (array(2, 1) as $gt_type) {
    if (!isset($gt_types[$gt_type])) continue;
    $gt_tabs[$gt_type] = array('name' => $gt_types[$gt_type]['name'], 'cards' => gt_item_cards(array('type' => $gt_type, 'count' => 8)));
}
$gt_tabs_id = 'gt-picks';
$gt_text = gt_home_text('picks', $gt_tabs ? reset($gt_tabs)['name'] : '');
include G5_THEME_PATH.'/inc/home/tabs.php';
