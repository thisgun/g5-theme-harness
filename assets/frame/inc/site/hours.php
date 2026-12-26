<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/* 시간표와 오늘 상태. 문서의 표는 요일, 시간(09:30 ~ 18:30), 쉬는 시간의 차례다. 읽지 못한 요일은 시간표를 보라고만 한다. */
$gt_doc = gt_doc($gt_page_id);
if (!$gt_doc) return;
$gt_id = gt_e($gt_page_id);
$gt_today = gt_today($gt_doc);
?>
<section class="gt-sec" id="<?php echo $gt_id; ?>" aria-labelledby="<?php echo $gt_id; ?>-title">
    <div class="gt-sec__in gt-hours">
        <div class="gt-today gt-reveal" data-state="<?php echo $gt_today['state']; ?>">
            <h2 class="gt-hours__title" id="<?php echo $gt_id; ?>-title"><?php echo $gt_doc['title']; ?></h2>
            <p class="gt-today__badge"><?php echo gt_e($gt_today['badge']); ?></p>
            <p class="gt-today__text"><?php echo gt_e($gt_today['text']); ?></p>
            <p class="gt-today__note">공휴일은 반영되지 않으니 공지사항을 함께 확인해 주세요.</p>
        </div>
        <div class="gt-hours__table gt-reveal"><?php echo $gt_today['table']; ?></div>
    </div>
</section>
