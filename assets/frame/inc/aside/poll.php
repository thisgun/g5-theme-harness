<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

if ($gt_poll = trim((string) poll('theme/basic'))) echo '<div class="gt-box gt-box--poll">'.$gt_poll.'</div>';
