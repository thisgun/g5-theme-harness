<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

$gt_comments = gt_recent_comments(5);
if (!$gt_comments) return;
?>
<section class="gt-box gt-box--comments">
    <?php echo gt_panel_head('최근 댓글', G5_BBS_URL.'/new.php?view=c'); ?>
    <ul>
        <?php foreach ($gt_comments as $gt_comment) { ?>
        <li>
            <a href="<?php echo gt_e($gt_comment['url']); ?>">
                <span class="gt-box__text"><?php echo gt_e($gt_comment['text']); ?></span>
                <span class="gt-box__meta"><span><?php echo get_text($gt_comment['board']); ?></span><span><?php echo get_text($gt_comment['name']); ?></span><time datetime="<?php echo substr($gt_comment['time'], 0, 10); ?>"><?php echo substr($gt_comment['time'], 5, 5); ?></time></span>
            </a>
        </li>
        <?php } ?>
    </ul>
</section>
