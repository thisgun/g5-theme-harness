<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

$gt_online = (int) trim(strip_tags(connect('theme/basic'))); // 스킨이 숫자만 낸다
?>
<div class="gt-box gt-box--visit">
    <?php echo visit('theme/basic'); ?>
    <p><a href="<?php echo G5_BBS_URL; ?>/current_connect.php">지금 <?php echo number_format($gt_online); ?>명이 보고 있어요</a></p>
</div>
