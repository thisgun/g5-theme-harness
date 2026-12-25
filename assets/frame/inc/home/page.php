<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/*
 * 글로 된 구역(가게 이야기, 이용 방법, 매장 안내). shop/index.php 의 순서에 '@아이디' 로 넣으면
 * 관리자 「게시판관리 > 내용관리」의 그 문서를 읽는다. 문서가 없으면 구역이 빠진다.
 * 순서 있는 목록은 번호 붙은 단계로, 표는 이름과 값의 줄로 보인다. 구역마다 다른 짜임은 .gt-page--아이디 로 준다.
 */
$gt_page = gt_page_section($gt_page_id);
if (!$gt_page) return;
$gt_id = 'gt-page-'.gt_e($gt_page_id);
?>
<section class="gt-section gt-page gt-page--<?php echo gt_e($gt_page_id).($gt_page['image'] ? ' has-image' : ''); ?>" aria-labelledby="<?php echo $gt_id; ?>">
    <div class="gt-page__text gt-reveal-group">
        <?php if ($gt_page['kicker'] !== '') { ?><p class="gt-kicker"><?php echo gt_e($gt_page['kicker']); ?></p><?php } ?>
        <h2 id="<?php echo $gt_id; ?>"><?php echo $gt_page['title']; ?></h2>
        <?php echo $gt_page['html']; ?>
    </div>
    <?php if ($gt_page['image']) { ?>
    <div class="gt-page__image gt-reveal"><img src="<?php echo gt_e($gt_page['image']['url']); ?>" width="<?php echo $gt_page['image']['width']; ?>" height="<?php echo $gt_page['image']['height']; ?>" alt="" loading="lazy"></div>
    <?php } ?>
</section>
