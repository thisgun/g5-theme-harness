<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/*
 * 홈의 큰 배너. gt_display_banner() 가 부르며 $result 는 노출 중인 배너다. 그림이 없는 배너는 건너뛴다.
 * 배너관리의 「대체텍스트」에 | 가 있으면 그림 위에 글로 얹는다: 작은 글 | 큰 글 | 설명 | 단추 글(뒤의 둘은 없어도 된다)
 * 큰 글에 앞뒤를 띄어 쓴 / 를 넣으면 거기서 줄을 바꾸고 뒤쪽을 강조색으로 낸다.
 * | 가 없으면 글까지 그려 넣은 그림으로 보고 그림만 낸다.
 */
$gt_slides = array();
$gt_has_copy = false;
while ($row = sql_fetch_array($result)) {
    $gt_file = G5_DATA_PATH.'/banner/'.$row['bn_id'];
    $gt_size = is_file($gt_file) ? @getimagesize($gt_file) : false;
    if (!$gt_size) continue;
    $gt_copy = strpos($row['bn_alt'], '|') !== false ? array_pad(array_map('trim', explode('|', $row['bn_alt'], 4)), 4, '') : null;
    if ($gt_copy) $gt_has_copy = true;
    $gt_slides[] = array('row' => $row, 'size' => $gt_size, 'copy' => $gt_copy);
}
if (!$gt_slides) return;
$gt_total = count($gt_slides);
?>
<section class="gt-hero<?php echo $gt_has_copy ? '' : ' is-plain'; ?>" data-gt-hero aria-roledescription="carousel" aria-label="주요 소식">
    <div class="gt-hero__track" data-gt-track>
        <?php foreach ($gt_slides as $gt_i => $gt_slide) {
            $row = $gt_slide['row'];
            $gt_copy = $gt_slide['copy'];
            $gt_url = trim($row['bn_url']);
            $gt_href = '';
            if ($gt_url !== '' && $gt_url[0] === '#') $gt_href = $gt_url;
            elseif ($gt_url !== '' && $gt_url !== 'http://') $gt_href = G5_SHOP_URL.'/bannerhit.php?bn_id='.$row['bn_id'];
            $gt_tag = $gt_href !== '' ? 'a href="'.gt_e($gt_href).'"'.($row['bn_new_win'] ? ' target="_blank" rel="noopener"' : '').' draggable="false"'.(trim($row['bn_alt']) === '' ? ' aria-label="배너 '.($gt_i + 1).' 자세히 보기"' : '') : 'div';
        ?>
        <div class="gt-hero__slide<?php echo $gt_copy ? ' has-copy' : ''; ?>" role="group" aria-roledescription="slide" aria-label="<?php echo ($gt_i + 1).' / '.$gt_total; ?>">
            <<?php echo $gt_tag; ?>>
                <img src="<?php echo G5_DATA_URL.'/banner/'.$row['bn_id'].'?'.preg_replace('/[^0-9]/', '', $row['bn_time']); ?>" width="<?php echo $gt_slide['size'][0]; ?>" height="<?php echo $gt_slide['size'][1]; ?>" alt="<?php echo $gt_copy ? '' : get_text($row['bn_alt']); ?>"<?php echo $gt_i === 0 ? ' fetchpriority="high"' : ' loading="lazy"'; ?>>
                <?php if ($gt_copy) { ?>
                <span class="gt-hero__copy">
                    <?php if ($gt_copy[0] !== '') { ?><span class="gt-hero__eyebrow"><?php echo get_text($gt_copy[0]); ?></span><?php } ?>
                    <strong><?php echo preg_replace('# / (.+)$#u', '<br><em>$1</em>', get_text($gt_copy[1])); ?></strong>
                    <?php if ($gt_copy[2] !== '') { ?><span class="gt-hero__desc"><?php echo get_text($gt_copy[2]); ?></span><?php } ?>
                    <?php if ($gt_href !== '') { ?><span class="gt-btn gt-btn--fill"><?php echo $gt_copy[3] !== '' ? get_text($gt_copy[3]) : '자세히 보기'; ?></span><?php } ?>
                </span>
                <?php } ?>
            </<?php echo $gt_href !== '' ? 'a' : 'div'; ?>>
        </div>
        <?php } ?>
    </div>
    <?php if ($gt_total > 1) { ?>
    <div class="gt-hero__control">
        <span class="gt-hero__count"><b data-gt-now>1</b> / <?php echo $gt_total; ?></span>
        <span class="gt-hero__bars" aria-hidden="true"><?php for ($gt_i = 0; $gt_i < $gt_total; $gt_i++) echo '<i data-gt-bar'.($gt_i === 0 ? ' class="is-on"' : '').'></i>'; ?></span>
        <button type="button" class="gt-round" data-gt-prev><?php echo gt_icon('prev'); ?><span class="gt-sr">이전 배너</span></button>
        <button type="button" class="gt-round" data-gt-next><?php echo gt_icon('next'); ?><span class="gt-sr">다음 배너</span></button>
        <button type="button" class="gt-round" data-gt-pause aria-pressed="false"><?php echo gt_icon('pause').gt_icon('play'); ?><span class="gt-sr">자동 넘김 멈춤</span></button>
    </div>
    <?php } ?>
</section>
