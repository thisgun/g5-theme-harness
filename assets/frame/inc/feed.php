<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/*
 * 커뮤니티 홈. gt.config.php 의 feed 에 적은 차례대로 구역을 낸다. 구역의 모양은 inc/feed/ 의 파일 하나씩이다.
 * 이름이 wide_ 로 시작하는 모양은 상자 격자 밖에서 화면 폭을 다 쓴다. 나머지는 이어진 것끼리 한 격자에 담는다.
 */
if (reset($gt_config['feed']) === 'wide_hero') define('GT_HERO', true); // 머리가 첫 구역 위에 투명하게 얹힌다
include_once(G5_THEME_PATH.'/head.php');

$gt_in_grid = false;
foreach ($gt_config['feed'] as $gt_feed_id => $gt_shape) {
    $gt_shape_file = G5_THEME_PATH.'/inc/feed/'.preg_replace('/[^a-z0-9_]/', '', $gt_shape).'.php';
    if (!is_file($gt_shape_file)) continue;
    if ($gt_in_grid === gt_is_wide_shape($gt_shape)) {
        echo $gt_in_grid ? '</div>' : '<div class="gt-feed gt-reveal-group">';
        $gt_in_grid = !$gt_in_grid;
    }
    include $gt_shape_file;
}
if ($gt_in_grid) echo '</div>';

include_once(G5_THEME_PATH.'/tail.php');
