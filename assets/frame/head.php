<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

include_once(G5_THEME_PATH.'/inc/gt.lib.php');

if (G5_COMMUNITY_USE === false && gt_uses_shop()) {
    define('G5_IS_COMMUNITY_PAGE', true);
    include_once(G5_THEME_SHOP_PATH.'/shop.head.php');
    return;
}

include_once(G5_THEME_PATH.'/head.sub.php');
include_once(G5_LIB_PATH.'/latest.lib.php');
include_once(G5_LIB_PATH.'/outlogin.lib.php');
include_once(G5_LIB_PATH.'/poll.lib.php');
include_once(G5_LIB_PATH.'/visit.lib.php');
include_once(G5_LIB_PATH.'/connect.lib.php');
include_once(G5_LIB_PATH.'/popular.lib.php');
if (gt_has_aside() || (defined('_INDEX_') && !empty($gt_config['feed']))) {
    include_once(G5_THEME_PATH.'/inc/gt.community.php');
    add_stylesheet('<link rel="stylesheet" href="'.G5_THEME_CSS_URL.'/gt.community.css">', 101);
}
include_once(G5_THEME_PATH.'/inc/header.php');
if (gt_has_aside()) {
    define('GT_ASIDE', true);
    echo '<div class="gt-cols'.(defined('_INDEX_') ? ' gt-cols--home' : '').'">';
}
?>
<main id="container" class="gt-main <?php echo defined('_INDEX_') ? 'gt-main--home' : 'gt-main--page'; ?>" tabindex="-1">
    <?php if (defined('GT_HERO')) { // 첫 화면의 큰 글이 h1 이다 ?>
    <?php } elseif (defined('_INDEX_')) { ?>
    <h1 class="gt-sr"><?php echo get_text($config['cf_title']); ?></h1>
    <?php } elseif (empty($co['co_id'])) { // 내용관리 문서는 스킨이 제목을 낸다 ?>
    <h1 id="container_title" class="gt-title"><?php echo gt_page_title(); ?></h1>
    <?php } ?>
