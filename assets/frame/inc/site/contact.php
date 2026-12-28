<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/*
 * 문의와 예약. 앞의 글은 왼쪽, 제목 3 부터는 오른쪽 상자다.
 * 시안의 예약 폼처럼 받은 값을 둘 곳이 코어에 없다. gt.config.php 의 contact_board 가 있으면 누구나 쓰는 비밀글로,
 * 없으면 운영자와 본인만 보는 1:1 문의(회원만)로 잇는다.
 */
$gt_doc = gt_doc($gt_page_id);
if (!$gt_doc) return;
$gt_id = gt_e($gt_page_id);
$gt_board = gt_contact_board();
$gt_write = G5_BBS_URL.'/qawrite.php';
?>
<section class="gt-sec" id="<?php echo $gt_id; ?>" aria-labelledby="<?php echo $gt_id; ?>-title">
    <div class="gt-sec__in gt-contact">
        <div>
            <?php echo gt_doc_head($gt_page_id, $gt_doc, $gt_doc['html']); ?>
            <?php if (gt_phone() !== '') { ?><p class="gt-contact__call gt-reveal"><a href="<?php echo gt_e(gt_phone_url()); ?>"><span class="gt-sr">전화 </span><?php echo gt_e(gt_phone()); ?></a></p><?php } ?>
        </div>
        <div class="gt-contact__box gt-reveal">
            <?php foreach ($gt_doc['items'] as $gt_item) { ?><h3><?php echo $gt_item['title']; ?></h3><?php echo $gt_item['html']; ?><?php } ?>
            <?php if ($gt_board !== '') { ?>
            <p><a class="gt-btn gt-btn--fill" href="<?php echo gt_e(G5_BBS_URL.'/write.php?bo_table='.$gt_board); ?>">문의 남기기</a></p>
            <p class="gt-contact__note">로그인하지 않아도 쓸 수 있고, 내용은 비밀글로 올라갑니다. 제목과 이름은 목록에 보이니 연락처는 본문에 적어 주세요.</p>
            <?php } else { ?>
            <p><a class="gt-btn gt-btn--fill" href="<?php echo gt_e($is_member ? $gt_write : G5_BBS_URL.'/login.php?url='.urlencode($gt_write)); ?>">1:1 문의 남기기</a></p>
            <p class="gt-contact__note">로그인한 뒤 쓸 수 있고, 쓴 글은 운영자와 본인만 볼 수 있습니다.</p>
            <?php } ?>
        </div>
    </div>
</section>
