<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/*
 * 큰 그림. 문서의 제목 1·2 가 큰 글, 문서 제목이 그 위의 작은 글, 본문의 사진이 넣은 차례로 넘어간다.
 * 사진의 대체 텍스트는 사진 아래의 설명이 된다. 단추는 gt.config.php 의 action 이다.
 */
$gt_doc = gt_doc($gt_page_id);
if (!$gt_doc) return;
$gt_id = gt_e($gt_page_id);
$gt_total = count($gt_doc['images']);
$gt_h = defined('GT_HERO') ? 'h1' : 'h2';
$gt_action = gt_action();
?>
<section class="gt-top<?php echo $gt_total ? '' : ' is-plain'; ?>" id="<?php echo $gt_id; ?>" aria-labelledby="<?php echo $gt_id; ?>-title"<?php echo $gt_total > 1 ? ' data-gt-hero' : ''; ?>>
    <div class="gt-top__in">
        <div class="gt-top__copy">
            <?php if ($gt_doc['kicker'] !== '') { ?><p class="gt-top__kicker"><?php echo gt_e($gt_doc['kicker']); ?></p><?php } ?>
            <<?php echo $gt_h; ?> id="<?php echo $gt_id; ?>-title"><?php echo $gt_doc['title']; ?></<?php echo $gt_h; ?>>
            <div class="gt-top__lead"><?php echo $gt_doc['html']; ?></div>
            <?php if ($gt_action) { ?>
            <div class="gt-top__actions">
                <?php echo gt_link($gt_action, 'gt-btn gt-btn--cta'); ?>
                <?php if (gt_phone() !== '') { ?><a class="gt-btn gt-btn--over" href="<?php echo gt_e(gt_phone_url()); ?>"><?php echo gt_icon('phone'); ?>전화 <?php echo gt_e(gt_phone()); ?></a><?php } ?>
            </div>
            <?php } ?>
        </div>
        <?php if ($gt_total) { ?>
        <div class="gt-top__photos" data-gt-track>
            <?php foreach ($gt_doc['images'] as $gt_i => $gt_image) { ?>
            <figure class="gt-top__photo gt-hero__slide">
                <?php echo gt_doc_image($gt_image, $gt_i > 0); ?>
                <?php if ($gt_image['alt'] !== '') { ?><figcaption aria-hidden="true"><?php echo gt_e($gt_image['alt']); ?></figcaption><?php } ?>
            </figure>
            <?php } ?>
        </div>
        <?php } ?>
        <?php if ($gt_total > 1) { ?>
        <div class="gt-top__control">
            <button type="button" data-gt-prev><?php echo gt_icon('prev'); ?><span class="gt-sr">이전 사진</span></button>
            <span class="gt-top__dots" aria-hidden="true"><?php for ($gt_i = 0; $gt_i < $gt_total; $gt_i++) echo '<i data-gt-bar'.($gt_i === 0 ? ' class="is-on"' : '').'></i>'; ?></span>
            <button type="button" data-gt-next><?php echo gt_icon('next'); ?><span class="gt-sr">다음 사진</span></button>
            <button type="button" data-gt-pause aria-pressed="false"><?php echo gt_icon('pause').gt_icon('play'); ?><span class="gt-sr">자동 넘김 멈춤</span></button>
        </div>
        <?php } ?>
    </div>
</section>
