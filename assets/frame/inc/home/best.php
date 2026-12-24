<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/*
 * 인기상품을 후기가 많은 순서로. 첫 장이 큰 격자는 아홉 칸일 때 빈자리 없이 찬다.
 * 후기 있는 상품이 다섯도 안 되면 순위를 매길 근거가 없으므로 유형 이름과 관리자의 순서로 낸다.
 */
if (!isset($gt_types[4])) return;

$gt_reviewed = "it_use_cnt > 0";
$gt_is_ranked = gt_type_count(4, $gt_reviewed) >= 5;
$gt_base = $gt_is_ranked ? array('type' => 4, 'where' => $gt_reviewed, 'order' => 'it_use_cnt desc, it_use_avg desc, it_id') : array('type' => 4);
$gt_rank = $gt_is_ranked ? 'gt-cards--rank' : '';
$gt_tabs = array('all' => array('name' => '전체', 'cards' => gt_item_cards($gt_base + array('count' => $gt_is_ranked ? 9 : 8, 'css' => $gt_is_ranked ? 'gt-cards--rank gt-cards--best' : ''))));
$gt_roots = gt_type_categories(4, 4, 4, $gt_is_ranked ? $gt_reviewed : '');
if (count($gt_roots) > 1) foreach ($gt_roots as $gt_ca => $gt_name) {
    $gt_tabs[$gt_ca] = array('name' => $gt_name, 'cards' => gt_item_cards($gt_base + array('category' => (string) $gt_ca, 'count' => 8, 'css' => $gt_rank)));
}
$gt_tabs_id = 'gt-best';
$gt_text = $gt_is_ranked ? gt_home_text('best', $gt_types[4]['name']) : array('name' => $gt_types[4]['name'], 'text' => '');
include G5_THEME_PATH.'/inc/home/tabs.php';
