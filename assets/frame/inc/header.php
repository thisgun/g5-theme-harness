<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/*
 * 커뮤니티와 쇼핑몰이 함께 쓰는 머리. head.php, shop/shop.head.php, 로그인 화면의 inc/login.head.php 가 부른다.
 * GT_HERO 가 정의된 화면(첫 화면에 큰 그림이 있는 홈)에서는 그림 위에 투명하게 떠 있다가 스크롤하면 바탕이 생긴다.
 */
include_once(G5_THEME_PATH.'/inc/gt.lib.php');
include_once(G5_THEME_PATH.'/inc/gt.home.php');

$gt_is_shop = gt_is_shop_page();
$gt_categories = $gt_is_shop ? gt_category_items() : array();
$gt_nav = $gt_is_shop ? gt_shop_types() : gt_menu_items();
$gt_q = isset($_GET[$gt_is_shop ? 'q' : 'stx']) && is_string($_GET[$gt_is_shop ? 'q' : 'stx']) ? clean_xss_tags($_GET[$gt_is_shop ? 'q' : 'stx'], 1, 1) : '';
$gt_quick = $gt_is_shop ? array_merge($gt_nav, $gt_categories) : $gt_nav; // 휴대폰에서 옆으로 미는 메뉴
$gt_services = gt_services();
$gt_notice = array('name' => $gt_config['notice_text'], 'url' => $gt_config['notice_url']);
// 두 곳을 오가는 띠가 있으면 띠가 두 줄이 되지 않게, 운영자가 적은 안내만 낸다
if ($gt_notice['name'] === '' && !$gt_services && $gt_first_benefit = current(gt_benefits())) {
    $gt_notice = array('name' => $gt_first_benefit['title'], 'url' => $gt_first_benefit['url']);
}
$gt_action = gt_action();
$gt_cart_count = gt_uses_shop() ? (int) get_boxcart_datas_count() : 0;
?>
<a class="gt-skip" href="#container">본문 바로가기</a>
<div class="gt-top-mark" data-gt-top aria-hidden="true"></div>
<?php
if (defined('_INDEX_')) include G5_BBS_PATH.'/newwin.inc.php'; // 팝업레이어
?>
<?php if (!$gt_services || $gt_notice['name'] !== '') { ?>
<div class="gt-band">
    <div class="gt-band__in">
        <?php if ($gt_notice['name'] !== '') { ?>
        <p class="gt-band__notice"><?php echo $gt_notice['url'] !== '' ? gt_link($gt_notice) : gt_e($gt_notice['name']); ?></p>
        <?php } ?>
        <?php if (!$gt_services) { ?>
        <ul class="gt-band__links">
            <?php foreach (gt_account_links() as $gt_item) echo '<li>'.gt_link($gt_item).'</li>'; ?>
            <?php foreach (array_slice(gt_support_links(), 0, 3) as $gt_item) echo '<li>'.gt_link($gt_item).'</li>'; ?>
        </ul>
        <?php } ?>
    </div>
</div>
<?php } ?>
<?php if ($gt_services) { ?>
<div class="gt-switch">
    <div class="gt-switch__in">
        <nav aria-label="커뮤니티와 쇼핑몰">
            <ul class="gt-switch__tabs">
                <?php foreach ($gt_services as $gt_item) { ?>
                <li><a href="<?php echo gt_e($gt_item['url']); ?>"<?php echo $gt_item['current'] ? ' aria-current="true"' : ''; ?>><?php echo gt_e($gt_item['name']); ?></a></li>
                <?php } ?>
            </ul>
        </nav>
        <ul class="gt-switch__links">
            <?php foreach (array_merge($gt_is_shop ? array() : array(array('name' => '새 글', 'url' => G5_BBS_URL.'/new.php')), array_slice(gt_support_links(), $gt_is_shop ? 0 : 1, $gt_is_shop ? 4 : 2), gt_account_links()) as $gt_item) echo '<li>'.gt_link($gt_item).'</li>'; ?>
        </ul>
        <?php echo gt_mode_button(); ?>
    </div>
</div>
<?php } ?>
<header class="gt-header<?php echo defined('GT_HERO') ? ' gt-header--over' : ''; ?>" data-gt-header>
    <div class="gt-header__in">
        <button type="button" class="gt-header__btn gt-header__menu" data-gt-open="gt-drawer" aria-haspopup="dialog"><?php echo gt_icon('menu'); ?><span class="gt-sr">전체 메뉴</span></button>
        <p class="gt-logo"><a href="<?php echo gt_e(gt_home_url()); ?>"><?php echo gt_logo(); ?></a></p>

        <nav class="gt-nav" aria-label="주 메뉴">
            <ul>
                <?php if ($gt_categories) { ?>
                <li class="gt-nav__item gt-nav__item--mega" data-gt-menu>
                    <button type="button" class="gt-nav__link gt-nav__all" aria-expanded="false"><?php echo gt_icon('menu'); ?>전체 카테고리</button>
                    <div class="gt-mega">
                        <ul class="gt-mega__in">
                            <?php foreach ($gt_categories as $gt_item) { ?>
                            <li>
                                <?php echo gt_link($gt_item, 'gt-mega__title'); ?>
                                <?php if ($gt_item['children']) { ?>
                                <ul><?php foreach ($gt_item['children'] as $gt_child) echo '<li>'.gt_link($gt_child).'</li>'; ?></ul>
                                <?php } ?>
                            </li>
                            <?php } ?>
                        </ul>
                    </div>
                </li>
                <?php } ?>
                <?php foreach ($gt_nav as $gt_key => $gt_item) { ?>
                <li class="gt-nav__item<?php echo $gt_is_shop && $gt_key === 5 ? ' is-sale' : ''; // 5 는 할인상품 ?>"<?php echo $gt_item['children'] ? ' data-gt-menu' : ''; ?>>
                    <?php echo gt_link($gt_item, 'gt-nav__link'); ?>
                    <?php if ($gt_item['children']) { ?>
                    <div class="gt-sub"><ul><?php foreach ($gt_item['children'] as $gt_child) echo '<li>'.gt_link($gt_child).'</li>'; ?></ul></div>
                    <?php } ?>
                </li>
                <?php } ?>
                <?php if (!$gt_nav && !$gt_categories && $is_admin) { ?>
                <li class="gt-nav__item"><a class="gt-nav__link" href="<?php echo G5_ADMIN_URL; ?>/menu_list.php">메뉴를 설정하세요</a></li>
                <?php } ?>
            </ul>
        </nav>

        <div class="gt-header__tools">
            <?php if (!$gt_services) echo gt_mode_button('gt-mode--bar'); ?>
            <?php if ($gt_action) { ?>
            <?php if (gt_phone() !== '') { ?><a class="gt-header__tel" href="<?php echo gt_e(gt_phone_url()); ?>"><?php echo gt_icon('phone'); ?><span class="gt-sr">전화 </span><?php echo gt_e(gt_phone()); ?></a><?php } ?>
            <?php echo gt_link($gt_action, 'gt-btn gt-btn--cta gt-header__cta'); ?>
            <?php } ?>
            <?php if ($gt_is_shop) { ?>
            <form class="gt-find" method="get" action="<?php echo G5_SHOP_URL; ?>/search.php" role="search">
                <label for="gt-find-input" class="gt-sr">상품 검색</label>
                <input type="search" id="gt-find-input" name="q" value="<?php echo gt_e(stripslashes($gt_q)); ?>" minlength="2" maxlength="40" required placeholder="상품을 찾아보세요" autocomplete="off">
                <button type="submit"><?php echo gt_icon('search'); ?><span class="gt-sr">검색하기</span></button>
            </form>
            <?php } ?>
            <button type="button" class="gt-header__btn gt-header__search<?php echo $gt_is_shop ? '' : ' is-only'; ?>" data-gt-open="gt-search" aria-haspopup="dialog"><?php echo gt_icon('search'); ?><span class="gt-sr">검색</span></button>
            <div class="gt-account" data-gt-menu>
                <button type="button" class="gt-header__btn" aria-expanded="false"><?php echo gt_icon('user'); ?><span class="gt-sr"><?php echo $is_member ? '회원 메뉴' : '로그인과 회원가입'; ?></span></button>
                <div class="gt-sub gt-sub--end">
                    <?php if ($is_member) { ?><p class="gt-account__name"><?php echo get_text($member['mb_nick']); ?>님</p><?php } ?>
                    <ul><?php foreach (gt_account_links() as $gt_item) echo '<li>'.gt_link($gt_item).'</li>'; ?></ul>
                </div>
            </div>
            <?php if (gt_uses_shop()) { ?>
            <a class="gt-header__btn gt-header__wish" href="<?php echo G5_SHOP_URL; ?>/wishlist.php"><?php echo gt_icon('heart'); ?><span class="gt-sr">위시리스트</span></a>
            <a class="gt-header__btn gt-header__cart" href="<?php echo G5_SHOP_URL; ?>/cart.php"><?php echo gt_icon('cart'); ?><span class="gt-sr">장바구니</span><span class="gt-header__count" data-gt-cart-count<?php echo $gt_cart_count > 0 ? '' : ' hidden'; ?>><?php echo $gt_cart_count; ?></span></a>
            <?php } ?>
        </div>
    </div>
    <?php if ($gt_quick) { ?>
    <nav class="gt-quickrow" aria-label="빠른 메뉴">
        <ul><?php foreach ($gt_quick as $gt_key => $gt_item) echo '<li>'.gt_link($gt_item, $gt_is_shop && $gt_item['url'] === shop_type_url(5) ? 'is-sale' : '').'</li>'; ?></ul>
    </nav>
    <?php } ?>
</header>

<dialog id="gt-search" class="gt-search" aria-label="검색">
    <form method="get" action="<?php echo $gt_is_shop ? G5_SHOP_URL : G5_BBS_URL; ?>/search.php">
        <?php if (!$gt_is_shop) { ?>
        <input type="hidden" name="sfl" value="wr_subject||wr_content">
        <input type="hidden" name="sop" value="and">
        <?php } ?>
        <label for="gt-search-input" class="gt-sr">검색어</label>
        <input type="search" id="gt-search-input" name="<?php echo $gt_is_shop ? 'q' : 'stx'; ?>" value="<?php echo gt_e(stripslashes($gt_q)); ?>" minlength="2" maxlength="<?php echo $gt_is_shop ? 40 : 20; ?>" required placeholder="두 글자 이상 입력하세요" autocomplete="off">
        <button type="submit" class="gt-search__submit"><?php echo gt_icon('search'); ?><span class="gt-sr">검색하기</span></button>
    </form>
    <button type="button" class="gt-header__btn" data-gt-close><?php echo gt_icon('close'); ?><span class="gt-sr">검색 닫기</span></button>
</dialog>

<dialog id="gt-drawer" class="gt-drawer" aria-label="전체 메뉴">
    <div class="gt-drawer__top">
        <p class="gt-drawer__hello"><?php echo $is_member ? get_text($member['mb_nick']).'님, 반갑습니다' : '로그인하고 이용하세요'; ?></p>
        <?php if (!$gt_services) echo gt_mode_button(); ?>
        <button type="button" class="gt-header__btn" data-gt-close><?php echo gt_icon('close'); ?><span class="gt-sr">메뉴 닫기</span></button>
    </div>
    <ul class="gt-drawer__account"><?php foreach (gt_account_links() as $gt_item) echo '<li>'.gt_link($gt_item).'</li>'; ?></ul>
    <nav aria-label="전체 메뉴">
        <?php if ($gt_is_shop && $gt_nav) { ?>
        <ul class="gt-drawer__quick"><?php foreach ($gt_nav as $gt_item) echo '<li>'.gt_link($gt_item, $gt_item['url'] === shop_type_url(5) ? 'is-sale' : '').'</li>'; ?></ul>
        <?php } ?>
        <ul class="gt-drawer__list">
            <?php foreach ($gt_is_shop ? $gt_categories : $gt_nav as $gt_item) { ?>
            <li>
                <?php if ($gt_item['children']) { ?>
                <details>
                    <summary><?php echo gt_e($gt_item['name']); ?></summary>
                    <ul>
                        <li><?php echo gt_link(array('name' => '전체 보기', 'url' => $gt_item['url'], 'target' => $gt_item['target'])); ?></li>
                        <?php foreach ($gt_item['children'] as $gt_child) echo '<li>'.gt_link($gt_child).'</li>'; ?>
                    </ul>
                </details>
                <?php } else { echo gt_link($gt_item); } ?>
            </li>
            <?php } ?>
        </ul>
    </nav>
    <ul class="gt-drawer__support">
        <?php if (gt_uses_shop() && defined('G5_COMMUNITY_USE') && G5_COMMUNITY_USE) { ?>
        <li><?php echo $gt_is_shop ? gt_link(array('name' => '커뮤니티', 'url' => G5_URL.'/')) : gt_link(array('name' => '쇼핑몰', 'url' => G5_SHOP_URL.'/')); ?></li>
        <?php } ?>
        <?php foreach (gt_support_links() as $gt_item) echo '<li>'.gt_link($gt_item).'</li>'; ?>
    </ul>
</dialog>
