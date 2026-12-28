<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

// 게시판의 최신 글: 제목, 댓글 수, 날짜
if (($gt_board = gt_readable_board($gt_feed_id)) !== '') echo latest('theme/gt_list', $gt_board, 5, 60);
