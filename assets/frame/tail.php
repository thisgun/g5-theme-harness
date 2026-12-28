<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

include_once(G5_THEME_PATH.'/inc/gt.lib.php'); // 게시판이 머리 파일을 따로 정하면 head.php 를 거치지 않고 온다

if (G5_COMMUNITY_USE === false && gt_uses_shop()) {
    include_once(G5_THEME_SHOP_PATH.'/shop.tail.php');
    return;
}
?>
</main>
<?php
if (defined('GT_ASIDE')) {
    include G5_THEME_PATH.'/inc/aside.php';
    echo '</div>';
}
include_once(G5_THEME_PATH.'/inc/footer.php');
include_once(G5_THEME_PATH.'/tail.sub.php');
