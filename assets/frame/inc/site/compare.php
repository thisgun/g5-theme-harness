<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/*
 * 나란히 견주는 제품이나 요금. 제목 3 마다 하나: 그림, 설명, 이름과 값의 표.
 * 표의 줄은 차례로 높이를 맞추므로 제품마다 같은 순서로 적는다. 하나도 없으면 구역이 빠진다.
 */
$gt_doc = gt_doc($gt_page_id);
if (!$gt_doc || !$gt_doc['items']) return;
$gt_id = gt_e($gt_page_id);
$gt_goods = array();
foreach ($gt_doc['items'] as $gt_item) {
    list($gt_rows, $gt_text) = gt_table_rows($gt_item['html']);
    $gt_goods[] = array('rows' => $gt_rows, 'html' => $gt_text) + $gt_item;
}
$gt_lines = max(array_map('count', array_column($gt_goods, 'rows')));
$gt_pictures = array_filter(array_column($gt_goods, 'images'));
?>
<section class="gt-sec" id="<?php echo $gt_id; ?>" aria-labelledby="<?php echo $gt_id; ?>-title">
    <div class="gt-sec__in">
        <?php echo gt_doc_head($gt_page_id, $gt_doc, $gt_doc['html']); ?>
        <div class="gt-compare<?php echo $gt_pictures ? ' has-pic' : ''; ?>" style="--gt-rows:<?php echo $gt_lines; ?>">
            <?php foreach ($gt_goods as $gt_item) { ?>
            <article class="gt-compare__one">
                <?php if ($gt_pictures) { ?><div class="gt-compare__pic"><?php if ($gt_item['images']) echo gt_doc_image($gt_item['images'][0]); ?></div><?php } ?>
                <h3><?php echo $gt_item['title']; ?></h3>
                <div class="gt-compare__text"><?php echo $gt_item['html']; ?></div>
                <?php echo gt_rows($gt_item['rows']); ?>
            </article>
            <?php } ?>
        </div>
    </div>
</section>
