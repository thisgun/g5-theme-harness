<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/*
 * 로그인한 사람의 화면에만 쓰는 스타일을 더하고, 밝은 화면과 어두운 화면을 정한다.
 * 화면이 그려지기 전에 정해야 번쩍이지 않으므로 head 안에서 바로 돈다. 단추는 js/gt.frame.js 가 맡는다.
 * 코어의 alert() 는 함수 안에서 이 파일을 읽어 $gt_config 가 보이지 않을 수 있다. 그래서 설정을 따로 읽는다.
 */
if (!defined('G5_IS_ADMIN') && (!empty($GLOBALS['is_member']) || basename($_SERVER['SCRIPT_NAME']) === 'orderinquiryview.php')) { // 손님도 주문 상세는 본다
    add_stylesheet('<link rel="stylesheet" href="'.G5_THEME_CSS_URL.'/gt.member.css">', 101);
}
$gt_mode_config = call_user_func(function () { include G5_THEME_PATH.'/gt.config.php'; return $gt_config; });
if (!empty($gt_mode_config['color_mode']) && !defined('G5_IS_ADMIN')) {
    add_stylesheet('<link rel="stylesheet" href="'.G5_THEME_CSS_URL.'/gt.dark.css">', 102);
?>
<meta name="color-scheme" content="light dark">
<script>(function (root, mode) { try { mode = localStorage.getItem('gt-mode'); } catch (e) {} root.setAttribute('data-theme', mode === 'dark' || mode === 'light' ? mode : (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light')); })(document.documentElement);</script>
<?php }
