<?php
include_once('./_common.php');

if (!defined('_INDEX_')) define('_INDEX_', true);

include_once(G5_THEME_PATH.'/inc/gt.lib.php');

ob_start();
gt_display_banner('메인', 'mainbanner.gt.skin.php'); // 관리자 「배너관리」의 메인 배너
$gt_hero = trim(ob_get_clean());
if ($gt_hero !== '') define('GT_HERO', true);

include_once(G5_THEME_SHOP_PATH.'/shop.head.php');
echo $gt_hero;

foreach (gt_shop_types() as $gt_type => $gt_item) {
    $list = new item_list(GT_SHOP_SKIN_PATH.'/main.gt.skin.php', 4, 2, 600, 600);
    $list->set_type($gt_type);
    $list->set_view('it_cust_price', true);
    $list->set_view('it_icon', true);
    $list->set_view('star', true);
    $gt_cards = trim($list->run());
    if ($gt_cards === '') continue;
?>
<section class="gt-section" aria-labelledby="gt-type-<?php echo $gt_type; ?>">
    <header class="gt-section__head gt-reveal">
        <h2 id="gt-type-<?php echo $gt_type; ?>"><?php echo gt_e($gt_item['name']); ?></h2>
        <a href="<?php echo gt_e($gt_item['url']); ?>">전체 보기<span class="gt-sr"> <?php echo gt_e($gt_item['name']); ?></span></a>
    </header>
    <?php echo $gt_cards; ?>
</section>
<?php
}

include_once(G5_THEME_SHOP_PATH.'/shop.tail.php');
