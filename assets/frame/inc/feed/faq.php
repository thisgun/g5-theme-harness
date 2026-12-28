<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

// 관리자 「FAQ관리」의 앞쪽 질문
$gt_faqs = gt_faqs(6);
if (!$gt_faqs) return;
$gt_text = gt_home_text('faq', '자주 묻는 질문');
?>
<section class="gt-latest--faq gt-latest--wide">
    <?php echo gt_panel_head($gt_text['name'], G5_BBS_URL.'/faq.php'); ?>
    <div class="gt-faqs">
    <?php foreach ($gt_faqs as $gt_faq) { ?>
    <details name="gt-faq">
        <summary><?php echo gt_e($gt_faq['question']); ?></summary>
        <div><?php echo $gt_faq['answer']; ?></div>
    </details>
    <?php } ?>
    </div>
</section>
