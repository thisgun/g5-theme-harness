<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/* 커뮤니티 홈. gt.config.php 의 feed 에 적은 차례대로 구역을 낸다. 구역의 모양은 inc/feed/ 의 파일 하나씩이다. */
include_once(G5_THEME_PATH.'/head.php');
?>
<div class="gt-feed gt-reveal-group">
    <?php
    foreach ($gt_config['feed'] as $gt_feed_id => $gt_shape) {
        $gt_shape_file = G5_THEME_PATH.'/inc/feed/'.preg_replace('/[^a-z0-9_]/', '', $gt_shape).'.php';
        if (is_file($gt_shape_file)) include $gt_shape_file;
    }
    ?>
</div>
<?php
include_once(G5_THEME_PATH.'/tail.php');
