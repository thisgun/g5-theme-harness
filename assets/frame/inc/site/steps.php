<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/* 순서(처음 오시는 분, 진행 과정). 번호 목록이 단계다: 굵은 글이 이름, 기울임이 걸리는 시간. 제목 3 부터는 아래의 안내 상자다. */
$gt_doc = gt_doc($gt_page_id);
if (!$gt_doc) return;
$gt_id = gt_e($gt_page_id);
list($gt_lead, $gt_steps) = gt_split_steps($gt_doc['html']);
?>
<section class="gt-sec" id="<?php echo $gt_id; ?>" aria-labelledby="<?php echo $gt_id; ?>-title">
    <div class="gt-sec__in">
        <?php echo gt_doc_head($gt_page_id, $gt_doc, $gt_lead); ?>
        <?php if ($gt_steps !== '') { ?><div class="gt-steps"><?php echo $gt_steps; ?></div><?php } ?>
        <?php foreach ($gt_doc['items'] as $gt_item) { ?>
        <div class="gt-note gt-reveal"><h3><?php echo $gt_item['title']; ?></h3><?php echo $gt_item['html']; ?></div>
        <?php } ?>
    </div>
</section>
