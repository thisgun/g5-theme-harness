<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/* 커뮤니티의 오른쪽 칸. gt.config.php 의 aside 에 적은 차례대로 낸다. 상자의 모양은 inc/aside/ 의 파일 하나씩이다. */
?>
<aside class="gt-aside" aria-label="커뮤니티 소식">
    <?php
    foreach ($gt_config['aside'] as $gt_box) {
        $gt_box_file = G5_THEME_PATH.'/inc/aside/'.preg_replace('/[^a-z0-9_]/', '', $gt_box).'.php';
        if (is_file($gt_box_file)) include $gt_box_file;
    }
    ?>
</aside>
