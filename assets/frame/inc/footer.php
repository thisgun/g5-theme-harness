<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

include_once(G5_THEME_PATH.'/inc/gt.lib.php');

$gt_company = gt_company();
$gt_name = isset($gt_company['상호']) ? $gt_company['상호'] : $config['cf_title'];
$gt_tel = isset($gt_company['전화']) ? $gt_company['전화'] : '';
$gt_news = gt_news_board();
$gt_action = gt_is_form_page() ? null : gt_action();
?>
<footer class="gt-footer">
    <div class="gt-footer__in">
        <div class="gt-footer__main">
            <div class="gt-footer__support">
                <h2>고객센터</h2>
                <?php if ($gt_tel !== '') { ?><p class="gt-footer__tel"><a href="tel:<?php echo gt_e(preg_replace('/[^0-9+]/', '', $gt_tel)); ?>"><?php echo gt_e($gt_tel); ?></a></p><?php } ?>
                <?php if ($gt_config['service_hours'] !== '') { ?><p><?php echo gt_e($gt_config['service_hours']); ?></p><?php } ?>
                <p><a class="gt-btn" href="<?php echo G5_BBS_URL; ?>/qalist.php">1:1 문의하기</a></p>
            </div>
            <div>
                <h2><?php echo gt_uses_shop() ? '쇼핑 안내' : '이용 안내'; ?></h2>
                <ul class="gt-footer__links"><?php foreach (gt_support_links() as $gt_item) if ($gt_item['name'] !== '1:1 문의') echo '<li>'.gt_link($gt_item).'</li>'; ?></ul>
            </div>
            <div>
                <h2>둘러보기</h2>
                <ul class="gt-footer__links">
                    <li><a href="<?php echo get_pretty_url('content', 'company'); ?>">회사소개</a></li>
                    <?php if (gt_uses_shop() && defined('G5_COMMUNITY_USE') && G5_COMMUNITY_USE) { ?>
                    <li><?php echo gt_is_shop_page() ? gt_link(array('name' => '커뮤니티', 'url' => G5_URL.'/')) : gt_link(array('name' => '쇼핑몰', 'url' => G5_SHOP_URL.'/')); ?></li>
                    <?php } ?>
                    <li><a href="<?php echo G5_BBS_URL; ?>/new.php">새 글</a></li>
                </ul>
            </div>
            <?php if ($gt_news !== '') { ?>
            <div class="gt-footer__news"><?php echo latest('theme/gt_list', $gt_news, 4, 40); ?></div>
            <?php } ?>
        </div>
        <ul class="gt-footer__policy">
            <li><a href="<?php echo get_pretty_url('content', 'provision'); ?>">이용약관</a></li>
            <li><a href="<?php echo get_pretty_url('content', 'privacy'); ?>"><strong>개인정보처리방침</strong></a></li>
            <?php foreach (isset($gt_config['footer_pages']) ? $gt_config['footer_pages'] : array() as $gt_page_id) if ($gt_item = gt_page_link($gt_page_id)) echo '<li>'.gt_link($gt_item).'</li>'; ?>
        </ul>
        <?php if ($gt_company) { ?>
        <dl class="gt-footer__company">
            <?php foreach ($gt_company as $gt_label => $gt_value) { ?>
            <div><dt><?php echo gt_e($gt_label); ?></dt><dd><?php echo gt_e($gt_value); ?></dd></div>
            <?php } ?>
        </dl>
        <?php } ?>
        <p class="gt-footer__copy">&copy; <?php echo date('Y', G5_SERVER_TIME); ?> <?php echo gt_e($gt_name); ?>. All rights reserved.</p>
    </div>
</footer>
<?php if ($gt_action) { // 휴대폰 아래에 붙는 단추 ?>
<div class="gt-bar">
    <?php if (gt_phone() !== '') { ?><a class="gt-btn" href="<?php echo gt_e(gt_phone_url()); ?>"><?php echo gt_icon('phone'); ?>전화하기</a><?php } ?>
    <?php echo gt_link($gt_action, 'gt-btn gt-btn--cta'); ?>
</div>
<?php } ?>
<button type="button" class="gt-up" data-gt-up hidden><?php echo gt_icon('up'); ?><span class="gt-sr">맨 위로</span></button>
<?php
if ($config['cf_analytics']) {
    echo $config['cf_analytics'];
}
