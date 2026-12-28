<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/* 숫자로 보는 회사와 연혁. 앞의 표가 숫자이고 첫 줄을 가장 크게 낸다. 제목 3 마다 하나씩, 그 아래의 표가 연도와 한 일이다. */
$gt_doc = gt_doc($gt_page_id);
if (!$gt_doc) return;
$gt_id = gt_e($gt_page_id);
list($gt_rows, $gt_lead) = gt_table_rows($gt_doc['html']);
?>
<section class="gt-sec" id="<?php echo $gt_id; ?>" aria-labelledby="<?php echo $gt_id; ?>-title">
    <div class="gt-sec__in">
        <div class="gt-facts<?php echo $gt_doc['images'] ? ' has-pic' : ''; ?>">
            <?php if ($gt_doc['images']) { ?><figure class="gt-photo gt-reveal"><?php echo gt_doc_image($gt_doc['images'][0]); ?></figure><?php } ?>
            <div>
                <?php echo gt_doc_head($gt_page_id, $gt_doc, $gt_lead).gt_rows($gt_rows, 'gt-facts__list gt-reveal'); ?>
            </div>
        </div>
        <?php foreach ($gt_doc['items'] as $gt_item) { list($gt_rows, $gt_text) = gt_table_rows($gt_item['html']); ?>
        <div class="gt-history">
            <div class="gt-history__head gt-reveal"><h3><?php echo $gt_item['title']; ?></h3><?php echo $gt_text; ?></div>
            <?php echo gt_rows($gt_rows, 'gt-reveal-group'); ?>
        </div>
        <?php } ?>
    </div>
</section>
