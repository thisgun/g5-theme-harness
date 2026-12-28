<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

// 여러 게시판에서 최근에 많이 본 글. 몇 개 안 되면 순위라고 하기 어려우므로 뺀다
$gt_posts = gt_best_posts(5);
if (count($gt_posts) < 3) return;
$gt_text = gt_home_text('best_posts', '많이 본 글');
?>
<section class="gt-latest gt-latest--rank">
    <?php echo gt_panel_head($gt_text['name'], G5_BBS_URL.'/new.php', '새 글 보기'); ?>
    <ol>
        <?php foreach ($gt_posts as $gt_post) { ?>
        <li>
            <a href="<?php echo gt_e($gt_post['url']); ?>">
                <span class="gt-latest__subject"><?php echo get_text($gt_post['subject']); ?></span>
                <?php if ($gt_post['comments']) { ?><span class="gt-latest__count"><span class="gt-sr">댓글 </span><?php echo $gt_post['comments']; ?></span><?php } ?>
                <span class="gt-latest__where"><?php echo get_text($gt_post['board']); ?></span>
            </a>
        </li>
        <?php } ?>
    </ol>
</section>
