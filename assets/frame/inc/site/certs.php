<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/* 인증서, 특허증, 상장. 제목 3 마다 하나: 이름, 사진, 번호와 기간. 사진을 누르면 원본이 열린다. 하나도 없으면 구역이 빠진다. */
$gt_doc = gt_doc($gt_page_id);
if (!$gt_doc || !$gt_doc['items']) return;
$gt_id = gt_e($gt_page_id);
?>
<section class="gt-sec" id="<?php echo $gt_id; ?>" aria-labelledby="<?php echo $gt_id; ?>-title">
    <div class="gt-sec__in">
        <?php echo gt_doc_head($gt_page_id, $gt_doc, $gt_doc['html']); ?>
        <ul class="gt-certs gt-reveal-group">
            <?php foreach ($gt_doc['items'] as $gt_item) { ?>
            <li>
                <?php if ($gt_item['images']) { ?><a href="<?php echo gt_e($gt_item['images'][0]['src']); ?>" target="_blank" rel="noopener"><?php echo gt_doc_image(array('alt' => '') + $gt_item['images'][0]); ?><span class="gt-sr"><?php echo strip_tags($gt_item['title']); ?> 크게 보기(새 창)</span></a><?php } ?>
                <h3><?php echo $gt_item['title']; ?></h3><?php echo $gt_item['html']; ?>
            </li>
            <?php } ?>
        </ul>
    </div>
</section>
