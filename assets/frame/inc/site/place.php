<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/* 오시는 길. 앞의 글과 지도(그림이나 삽입한 지도), 제목 3 이 주소, 그 아래 표가 교통편이다. */
$gt_doc = gt_doc($gt_page_id);
if (!$gt_doc) return;
$gt_id = gt_e($gt_page_id);
$gt_map = $gt_doc['images'] ? gt_doc_image($gt_doc['images'][0]) : '';
$gt_lead = $gt_doc['html'];
if (preg_match('#<iframe\b.*?</iframe>#is', $gt_lead, $gt_found)) { // 삽입한 지도가 그림보다 먼저다
    $gt_map = $gt_found[0];
    $gt_part = gt_doc_part(str_replace($gt_map, '', $gt_lead)); // 지도를 감싸던 빈 문단까지 지운다
    $gt_lead = $gt_part['html'];
}
?>
<section class="gt-sec" id="<?php echo $gt_id; ?>" aria-labelledby="<?php echo $gt_id; ?>-title">
    <div class="gt-sec__in">
        <?php echo gt_doc_head($gt_page_id, $gt_doc, $gt_lead); ?>
        <div class="gt-place<?php echo $gt_map !== '' ? ' has-map' : ''; ?>">
            <?php if ($gt_map !== '') { ?><figure class="gt-photo gt-reveal"><?php echo $gt_map; ?></figure><?php } ?>
            <?php if ($gt_doc['items']) { ?>
            <div class="gt-reveal"><?php foreach ($gt_doc['items'] as $gt_item) echo '<h3>'.$gt_item['title'].'</h3>'.$gt_item['html']; ?></div>
            <?php } ?>
        </div>
    </div>
</section>
