<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/* 첫 화면의 사례(inc/site/cases.php). 분류가 있으면 분류를, 없으면 날짜를 제목 위에 낸다. 글이 없으면 아무것도 내지 않는다. */
if (empty($list)) return;

include_once(G5_LIB_PATH.'/thumbnail.lib.php');
?>
<ul class="gt-cases">
    <?php foreach ($list as $gt_i => $gt_post) {
        // 비밀글의 사진과 본문은 내지 않는다
        $gt_thumb = $gt_i > 0 || $gt_post['icon_secret'] ? array() : get_list_thumbnail($bo_table, $gt_post['wr_id'], 900, 600, false, true);
        $gt_words = gt_excerpt($gt_post, $gt_i > 0 ? 110 : 240);
        $gt_url = get_pretty_url($bo_table, $gt_post['wr_id']);
    ?>
    <li class="gt-reveal<?php echo !empty($gt_thumb['src']) ? ' has-pic' : ''; ?>">
        <?php if (!empty($gt_thumb['src'])) { ?><a class="gt-photo" href="<?php echo $gt_url; ?>" tabindex="-1" aria-hidden="true"><img src="<?php echo $gt_thumb['src']; ?>" alt="" width="900" height="600" loading="lazy"></a><?php } ?>
        <div>
            <span><?php echo gt_e(!empty($gt_post['ca_name']) ? $gt_post['ca_name'] : str_replace('-', '.', substr($gt_post['wr_datetime'], 0, 10))); ?></span>
            <h3><a href="<?php echo $gt_url; ?>"><?php if ($gt_post['icon_secret']) echo '<span class="gt-sr">비밀글 </span>'; echo $gt_post['subject']; ?></a></h3>
            <?php if ($gt_words !== '') { ?><p><?php echo $gt_words; ?></p><?php } ?>
        </div>
    </li>
    <?php } ?>
</ul>
