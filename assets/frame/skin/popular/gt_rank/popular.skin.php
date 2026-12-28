<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

if (empty($list)) return;
?>
<section class="gt-box gt-box--popular">
    <header><h2>인기 검색어</h2></header>
    <ol>
        <?php foreach ($list as $gt_row) { ?>
        <li><a href="<?php echo G5_BBS_URL; ?>/search.php?sfl=wr_subject&amp;sop=and&amp;stx=<?php echo urlencode($gt_row['pp_word']); ?>"><span class="gt-latest__subject"><?php echo get_text($gt_row['pp_word']); ?></span></a></li>
        <?php } ?>
    </ol>
</section>
