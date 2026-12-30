<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

$q = isset($_GET['q']) ? clean_xss_tags($_GET['q'], 1, 1) : '';

include_once(G5_THEME_PATH.'/head.sub.php');
include_once(G5_LIB_PATH.'/outlogin.lib.php');
include_once(G5_LIB_PATH.'/poll.lib.php');
include_once(G5_LIB_PATH.'/visit.lib.php');
include_once(G5_LIB_PATH.'/connect.lib.php');
include_once(G5_LIB_PATH.'/popular.lib.php');
include_once(G5_LIB_PATH.'/latest.lib.php');

add_javascript('<script src="'.G5_JS_URL.'/owlcarousel/owl.carousel.min.js"></script>', 10);
add_stylesheet('<link rel="stylesheet" href="'.G5_JS_URL.'/owlcarousel/owl.carousel.css">', 0);
include_once(G5_THEME_PATH.'/inc/header.php');

$gt_is_item = isset($it_id) && isset($it['it_id']) && $it_id === $it['it_id'];
// 관련상품을 넘기는 Swiper. 코어에 든 것을 쓴다. 없는 옛 판에서는 옆으로 미는 줄로 남는다(js/gt.frame.js 의 setupRelated)
if ($gt_is_item && is_file(G5_PATH.'/'.G5_JS_DIR.'/swiper/swiper.min.js')) {
    add_stylesheet('<link rel="stylesheet" href="'.G5_JS_URL.'/swiper/swiper.min.css">', 0);
    add_javascript('<script src="'.G5_JS_URL.'/swiper/swiper.min.js"></script>', 10);
}
$gt_content_class = 'shop-content'
    .($gt_is_item ? ' is_item' : '')
    .(defined('IS_SHOP_SEARCH') && IS_SHOP_SEARCH ? ' is_search' : '')
    .(defined('_INDEX_') ? ' is_index' : '')
    .(defined('G5_IS_COMMUNITY_PAGE') && G5_IS_COMMUNITY_PAGE ? ' is_community' : '');
?>
<main id="container" class="gt-main gt-main--shop <?php echo defined('_INDEX_') ? 'gt-main--home' : 'gt-main--page'; ?>" tabindex="-1">
    <div class="<?php echo $gt_content_class; ?>">
        <?php if (defined('_INDEX_')) { ?>
        <h1 class="gt-sr"><?php echo get_text($config['cf_title']); ?></h1>
        <?php } elseif ($gt_is_item) { // 상품 이름은 상품 상세 스킨이 크게 보여 준다 ?>
        <h1 class="gt-sr"><?php echo get_text($g5['title']); ?></h1>
        <?php } elseif (empty($co['co_id'])) { // 내용관리 문서는 스킨이 제목을 낸다 ?>
        <h1 id="wrapper_title" class="gt-title"><?php echo gt_page_title(); ?></h1>
        <?php } ?>
