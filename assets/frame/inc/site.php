<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/*
 * 쇼핑몰이 아닌 사이트의 첫 화면. index.php 가 부른다.
 * 구역의 순서와 모양은 gt.config.php 의 sections 가, 글은 관리자 「게시판관리 > 내용관리」의 문서가 정한다.
 */
include_once(G5_THEME_PATH.'/inc/gt.home.php');
include_once(G5_THEME_PATH.'/inc/gt.site.php');

add_stylesheet('<link rel="stylesheet" href="'.G5_THEME_CSS_URL.'/gt.home.css">', 101);
add_stylesheet('<link rel="stylesheet" href="'.G5_THEME_CSS_URL.'/gt.site.css">', 101);

// 큰 그림이 맨 위에 있을 때만 머리를 그 위에 투명하게 얹는다
if (reset($gt_config['sections']) === 'hero' && gt_doc(key($gt_config['sections']))) define('GT_HERO', true);

include_once(G5_THEME_PATH.'/head.php');

foreach ($gt_config['sections'] as $gt_page_id => $gt_shape) {
    include G5_THEME_PATH.'/inc/'.($gt_shape === 'page' ? 'home' : 'site').'/'.$gt_shape.'.php';
}

$gt_missing = $is_admin || gt_is_preview() ? gt_missing_docs() : array();
if ($gt_missing) { // 미리보기와 관리자에게만 보인다 ?>
<p class="gt-setup">운영자 안내: 내용관리에 없거나 비어 있는 문서가 있습니다(<?php echo gt_e(implode(', ', $gt_missing)); ?>). 채우기 전까지 실제 사이트에서는 그 구역이 빠집니다.</p>
<?php }
if (($is_admin || gt_is_preview()) && !empty($gt_config['contact_board']) && gt_contact_board() === '') { ?>
<p class="gt-setup">운영자 안내: 문의를 받을 게시판(contact_board)을 쓰지 못해 1:1 문의로 잇습니다. 게시판관리에서 비밀글 사용을 「무조건」으로, 목록보기·글읽기·글쓰기 권한을 1로 정하세요.</p>
<?php }

include_once(G5_THEME_PATH.'/tail.php');
