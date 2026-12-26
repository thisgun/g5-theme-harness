<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/* 사람(의료진, 강사, 구성원). 제목 3 마다 한 사람(기울임이 직함), 그 아래에 사진, 한마디, 이름과 값의 표. */
$gt_doc = gt_doc($gt_page_id);
if (!$gt_doc || !$gt_doc['items']) return;
$gt_id = gt_e($gt_page_id);
?>
<section class="gt-sec" id="<?php echo $gt_id; ?>" aria-labelledby="<?php echo $gt_id; ?>-title">
    <div class="gt-sec__in">
        <?php echo gt_doc_head($gt_page_id, $gt_doc, $gt_doc['html']); ?>
        <ul class="gt-people gt-reveal-group">
            <?php foreach ($gt_doc['items'] as $gt_item) { ?>
            <li class="gt-people__one<?php echo $gt_item['images'] ? '' : ' no-photo'; ?>">
                <?php if ($gt_item['images']) { ?><figure class="gt-photo"><?php echo gt_doc_image($gt_item['images'][0]); ?></figure><?php } ?>
                <div><h3><?php echo $gt_item['title']; ?></h3><?php echo $gt_item['html']; ?></div>
            </li>
            <?php } ?>
        </ul>
    </div>
</section>
