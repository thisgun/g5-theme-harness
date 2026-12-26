<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/*
 * 코어는 로그인과 비밀번호 확인 화면을 머리와 꼬리 없이 연다. 다른 화면과 이어지게 여기서 두른다. 닫는 쪽은 login.tail.php 다.
 * head.sub.php 의 끝에서 부른다. 코어의 alert() 는 함수 안에서 같은 파일을 읽는데, 거기서는 사이트의 변수가 보이지 않아 머리를 만들 수 없다.
 */
$gt_scope = new stdClass(); // 함수 안이면 $GLOBALS 의 것과 다르다. 코어가 주소의 값을 전역 변수로 풀기 때문에 있는지만 보면 속는다
if (isset($GLOBALS['gt_scope']) && $GLOBALS['gt_scope'] === $gt_scope && !defined('G5_IS_ADMIN') && in_array(basename($_SERVER['SCRIPT_NAME']), array('login.php', 'password.php', 'member_confirm.php'), true)) {
    define('GT_LOGIN', true);
    include_once(G5_LIB_PATH.'/latest.lib.php');
    include_once(G5_THEME_PATH.'/inc/header.php');
    echo '<main id="container" class="gt-main gt-main--page gt-main--login" tabindex="-1">';
}
