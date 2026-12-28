<?php
include_once('./_common.php');

if (!defined('_INDEX_')) define('_INDEX_', true);

include_once(G5_THEME_PATH.'/inc/gt.lib.php');
include_once(G5_THEME_PATH.'/inc/gt.home.php');

if (!gt_uses_shop()) goto_url(G5_URL.'/'); // 쇼핑몰을 쓰지 않는 사이트

add_stylesheet('<link rel="stylesheet" href="'.G5_THEME_CSS_URL.'/gt.home.css">', 101);
add_javascript('<script src="'.G5_THEME_JS_URL.'/theme.shop.list.js"></script>', 10); // 카드의 「담기」

ob_start();
gt_display_banner('메인', 'mainbanner.gt.skin.php'); // 관리자 「배너관리」의 메인 배너
$gt_hero = trim(ob_get_clean());
// 글까지 그려 넣은 배너(is-plain)는 머리로 가리지 않는다
if ($gt_hero !== '' && strpos($gt_hero, 'gt-hero is-plain') === false) define('GT_HERO', true);

include_once(G5_THEME_SHOP_PATH.'/shop.head.php');
echo $gt_hero;

$gt_types = gt_shop_types();
// 구역의 순서. @ 로 시작하는 것은 내용관리의 문서다(inc/home/page.php). 예) '@story'
foreach (array('quick', 'benefits', 'best', 'picks', 'sale', 'new', 'reviews', 'talk') as $gt_section) {
    $gt_page_id = ltrim($gt_section, '@');
    include G5_THEME_PATH.'/inc/home/'.($gt_page_id === $gt_section ? $gt_section : 'page').'.php';
}

include_once(G5_THEME_SHOP_PATH.'/shop.tail.php');
