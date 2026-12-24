<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가
?>
<article class="gt-latest">
    <header>
        <h2><a href="<?php echo get_pretty_url($bo_table); ?>"><?php echo $bo_subject; ?></a></h2>
        <a class="gt-latest__more" href="<?php echo get_pretty_url($bo_table); ?>">더보기<span class="gt-sr"> <?php echo $bo_subject; ?></span></a>
    </header>
    <?php if (empty($list)) { ?>
    <p class="gt-empty">게시물이 없습니다.</p>
    <?php } else { ?>
    <ul>
        <?php foreach ($list as $gt_post) { ?>
        <li>
            <a href="<?php echo get_pretty_url($bo_table, $gt_post['wr_id']); ?>">
                <span class="gt-latest__subject"><?php
                    if ($gt_post['icon_secret']) echo '<i class="fa fa-lock" aria-hidden="true"></i><span class="gt-sr">비밀글</span> ';
                    echo $gt_post['subject'];
                ?></span>
                <?php if ($gt_post['comment_cnt']) { ?><span class="gt-latest__count"><span class="gt-sr">댓글 </span><?php echo $gt_post['comment_cnt']; ?></span><?php } ?>
                <time datetime="<?php echo substr($gt_post['wr_datetime'], 0, 10); ?>"><?php echo $gt_post['datetime2']; ?></time>
            </a>
        </li>
        <?php } ?>
    </ul>
    <?php } ?>
</article>
