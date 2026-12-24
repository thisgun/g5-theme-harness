<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/* 홈의 큰 배너. gt_display_banner() 가 부르며 $result 는 노출 중인 배너다. 그림이 없는 배너는 건너뛴다. */
$gt_slides = array();
while ($row = sql_fetch_array($result)) {
    $gt_file = G5_DATA_PATH.'/banner/'.$row['bn_id'];
    $gt_size = is_file($gt_file) ? @getimagesize($gt_file) : false;
    if ($gt_size) $gt_slides[] = array('row' => $row, 'size' => $gt_size);
}
if (!$gt_slides) return;
$gt_total = count($gt_slides);
?>
<section class="gt-hero" data-gt-hero aria-roledescription="carousel" aria-label="주요 소식">
    <div class="gt-hero__track" data-gt-track>
        <?php foreach ($gt_slides as $gt_i => $gt_slide) {
            $row = $gt_slide['row'];
            $gt_url = trim($row['bn_url']);
            $gt_href = '';
            if ($gt_url !== '' && $gt_url[0] === '#') $gt_href = $gt_url;
            elseif ($gt_url !== '' && $gt_url !== 'http://') $gt_href = G5_SHOP_URL.'/bannerhit.php?bn_id='.$row['bn_id'];
            $gt_img = '<img src="'.G5_DATA_URL.'/banner/'.$row['bn_id'].'?'.preg_replace('/[^0-9]/', '', $row['bn_time']).'" width="'.$gt_slide['size'][0].'" height="'.$gt_slide['size'][1].'" alt="'.get_text($row['bn_alt']).'"'.($gt_i === 0 ? ' fetchpriority="high"' : ' loading="lazy"').'>';
        ?>
        <div class="gt-hero__slide" role="group" aria-roledescription="slide" aria-label="<?php echo ($gt_i + 1).' / '.$gt_total; ?>">
            <?php echo $gt_href !== '' ? '<a href="'.gt_e($gt_href).'"'.($row['bn_new_win'] ? ' target="_blank" rel="noopener"' : '').' draggable="false">'.$gt_img.'</a>' : $gt_img; ?>
        </div>
        <?php } ?>
    </div>
    <?php if ($gt_total > 1) { ?>
    <div class="gt-hero__control">
        <button type="button" data-gt-prev><?php echo gt_icon('prev'); ?><span class="gt-sr">이전 배너</span></button>
        <span class="gt-hero__count"><b data-gt-now>1</b> / <?php echo $gt_total; ?></span>
        <button type="button" data-gt-next><?php echo gt_icon('next'); ?><span class="gt-sr">다음 배너</span></button>
        <button type="button" data-gt-pause aria-pressed="false"><?php echo gt_icon('pause').gt_icon('play'); ?><span class="gt-sr">자동 넘김 멈춤</span></button>
    </div>
    <?php } ?>
</section>
