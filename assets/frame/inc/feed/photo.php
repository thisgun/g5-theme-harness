<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

// 사진 게시판: 한 줄을 다 쓰는 사진 격자
if (($gt_board = gt_readable_board($gt_feed_id)) !== '') echo latest('theme/gt_grid', $gt_board, 8, 40);
