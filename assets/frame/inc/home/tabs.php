<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/* 탭과 상품 묶음. 부르기 전에 $gt_tabs(아이디 => 이름, 카드)와 $gt_tabs_id, $gt_text 를 정한다. */
$gt_tabs = array_filter($gt_tabs, function ($gt_tab) { return $gt_tab['cards'] !== ''; });
if (!$gt_tabs) return;
reset($gt_tabs);
$gt_first = key($gt_tabs);

$gt_buttons = '';
if (count($gt_tabs) > 1) {
    $gt_buttons = '<div class="gt-tabs" role="tablist" aria-labelledby="'.$gt_tabs_id.'" data-gt-tabs>';
    foreach ($gt_tabs as $gt_key => $gt_tab) {
        $gt_on = $gt_key === $gt_first;
        $gt_buttons .= '<button type="button" role="tab" id="'.$gt_tabs_id.'-tab-'.$gt_key.'" aria-controls="'.$gt_tabs_id.'-'.$gt_key.'" aria-selected="'.($gt_on ? 'true' : 'false').'"'.($gt_on ? '' : ' tabindex="-1"').'>'.gt_e($gt_tab['name']).'</button>';
    }
    $gt_buttons .= '</div>';
}
?>
<section class="gt-section" aria-labelledby="<?php echo $gt_tabs_id; ?>">
    <?php echo gt_section_head($gt_tabs_id, $gt_text, $gt_buttons); ?>
    <?php foreach ($gt_tabs as $gt_key => $gt_tab) { ?>
    <div id="<?php echo $gt_tabs_id.'-'.$gt_key; ?>"<?php if ($gt_buttons !== '') echo ' role="tabpanel" aria-labelledby="'.$gt_tabs_id.'-tab-'.$gt_key.'"'.($gt_key === $gt_first ? '' : ' hidden'); ?>>
        <?php echo $gt_tab['cards']; ?>
    </div>
    <?php } ?>
</section>
