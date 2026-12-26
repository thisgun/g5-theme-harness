<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/* 항목(진료과목, 서비스, 사업 분야). 앞의 글과 사진 한 장, 제목 3 마다 항목 하나다. */
$gt_doc = gt_doc($gt_page_id);
if (!$gt_doc) return;
$gt_id = gt_e($gt_page_id);
?>
<section class="gt-sec" id="<?php echo $gt_id; ?>" aria-labelledby="<?php echo $gt_id; ?>-title">
    <div class="gt-sec__in gt-list">
        <div class="gt-list__aside">
            <?php echo gt_doc_head($gt_page_id, $gt_doc, $gt_doc['html']); ?>
            <?php if ($gt_doc['images']) { ?><figure class="gt-photo gt-reveal"><?php echo gt_doc_image($gt_doc['images'][0]); ?></figure><?php } ?>
        </div>
        <?php if ($gt_doc['items']) { ?>
        <ul class="gt-list__items gt-reveal-group">
            <?php foreach ($gt_doc['items'] as $gt_item) { ?>
            <li><h3><?php echo $gt_item['title']; ?></h3><?php echo $gt_item['html']; ?></li>
            <?php } ?>
        </ul>
        <?php } ?>
    </div>
</section>
