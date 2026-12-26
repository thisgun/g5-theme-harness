<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

if (defined('GT_LOGIN')) { // login.head.php 가 두른 화면
    echo '</main>';
    include_once(G5_THEME_PATH.'/inc/footer.php');
}
