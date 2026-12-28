<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

include_once(G5_LIB_PATH.'/thumbnail.lib.php');
?>
<article class="gt-latest gt-latest--wide gt-latest--grid">
    <header>
        <h2><a href="<?php echo get_pretty_url($bo_table); ?>"><?php echo $bo_subject; ?></a></h2>
        <a class="gt-latest__more" href="<?php echo get_pretty_url($bo_table); ?>">더보기<span class="gt-sr"> <?php echo $bo_subject; ?></span></a>
    </header>
    <?php if (empty($list)) { ?>
    <p class="gt-empty">게시물이 없습니다.</p>
    <?php } else { ?>
    <ul>
        <?php foreach ($list as $gt_post) {
            // 비밀글의 사진은 내지 않는다
            $gt_thumb = $gt_post['icon_secret'] ? array() : get_list_thumbnail($bo_table, $gt_post['wr_id'], 480, 360, false, true);
        ?>
        <li>
            <a href="<?php echo get_pretty_url($bo_table, $gt_post['wr_id']); ?>">
                <span class="gt-latest__photo"><?php if (!empty($gt_thumb['src'])) { ?><img src="<?php echo $gt_thumb['src']; ?>" alt="" width="480" height="360" loading="lazy"><?php } ?></span>
                <span class="gt-latest__subject"><?php if ($gt_post['icon_secret']) echo '<span class="gt-sr">비밀글 </span>'; echo $gt_post['subject']; ?></span>
                <span class="gt-latest__by"><?php echo get_text($gt_post['wr_name']); ?><time datetime="<?php echo substr($gt_post['wr_datetime'], 0, 10); ?>"><?php echo $gt_post['datetime2']; ?></time></span>
            </a>
        </li>
        <?php } ?>
    </ul>
    <?php } ?>
</article>
