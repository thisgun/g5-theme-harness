<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

echo popular('theme/gt_rank', 5, 7); // 최근 7일의 검색어 다섯 개
