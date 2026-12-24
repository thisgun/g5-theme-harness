<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

include_once(G5_THEME_PATH.'/inc/gt.lib.php');

$gt_company = gt_company();
$gt_name = isset($gt_company['상호']) ? $gt_company['상호'] : $config['cf_title'];
$gt_tel = isset($gt_company['전화']) ? $gt_company['전화'] : '';
?>
<footer class="gt-footer">
    <div class="gt-footer__in">
        <ul class="gt-footer__policy">
            <li><a href="<?php echo get_pretty_url('content', 'company'); ?>">회사소개</a></li>
            <li><a href="<?php echo get_pretty_url('content', 'provision'); ?>">이용약관</a></li>
            <li><a href="<?php echo get_pretty_url('content', 'privacy'); ?>"><strong>개인정보처리방침</strong></a></li>
            <?php if (gt_uses_shop() && defined('G5_COMMUNITY_USE') && G5_COMMUNITY_USE) { ?>
            <li><?php echo gt_is_shop_page() ? gt_link(array('name' => '커뮤니티', 'url' => G5_URL.'/')) : gt_link(array('name' => '쇼핑몰', 'url' => G5_SHOP_URL.'/')); ?></li>
            <?php } ?>
        </ul>
        <div class="gt-footer__main">
            <div class="gt-footer__about">
                <p class="gt-footer__name"><?php echo gt_e($gt_name); ?></p>
                <?php if ($gt_company) { ?>
                <dl class="gt-footer__company">
                    <?php foreach ($gt_company as $gt_label => $gt_value) { if ($gt_label === '상호') continue; ?>
                    <div><dt><?php echo gt_e($gt_label); ?></dt><dd><?php echo gt_e($gt_value); ?></dd></div>
                    <?php } ?>
                </dl>
                <?php } ?>
            </div>
            <div class="gt-footer__support">
                <h2>고객센터</h2>
                <?php if ($gt_tel !== '') { ?><p class="gt-footer__tel"><a href="tel:<?php echo gt_e(preg_replace('/[^0-9+]/', '', $gt_tel)); ?>"><?php echo gt_e($gt_tel); ?></a></p><?php } ?>
                <?php if ($gt_config['service_hours'] !== '') { ?><p><?php echo gt_e($gt_config['service_hours']); ?></p><?php } ?>
                <ul><?php foreach (gt_support_links() as $gt_item) echo '<li>'.gt_link($gt_item).'</li>'; ?></ul>
            </div>
        </div>
        <p class="gt-footer__copy">&copy; <?php echo date('Y', G5_SERVER_TIME); ?> <?php echo gt_e($gt_name); ?>. All rights reserved.</p>
    </div>
</footer>
<button type="button" class="gt-up" data-gt-up hidden><?php echo gt_icon('up'); ?><span class="gt-sr">맨 위로</span></button>
<?php
if ($config['cf_analytics']) {
    echo $config['cf_analytics'];
}
