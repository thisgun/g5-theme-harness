<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

include G5_THEME_PATH.'/gt.config.php'; // include_once 로 읽으면 안 된다. theme.head.php 가 먼저 읽은 화면에서 설정이 비게 된다

// 코어의 G5_SHOP_SKIN_PATH 는 관리자의 스킨 설정을 따라 테마 밖을 가리킬 수 있다. 홈의 스킨은 늘 테마 안에서 읽는다
if (!defined('GT_SHOP_SKIN_PATH')) define('GT_SHOP_SKIN_PATH', G5_THEME_PATH.'/skin/shop/basic');

/** 글자를 HTML 속성과 본문에 안전하게 넣는다. */
function gt_e($text)
{
    return htmlspecialchars((string) $text, ENT_QUOTES, 'UTF-8', false);
}

/**
 * 본문 맨 위의 제목. 코어의 문서 제목에는 「3 페이지」, 「상품리스트」, 「글 제목 > 게시판」 같은 꼬리가 붙어 있다.
 * 화면에는 게시판과 분류의 이름만 크게 보여 준다. 글 제목은 게시판 스킨이 바로 아래에 낸다.
 */
function gt_page_title()
{
    global $g5;

    $title = !empty($g5['board_title']) ? $g5['board_title'] : preg_replace('/ 상품리스트$/u', '', $g5['title']);
    return gt_e(strip_tags($title));
}

function gt_uses_shop()
{
    global $gt_config;

    return defined('G5_USE_SHOP') && G5_USE_SHOP && (!isset($gt_config['use_shop']) || $gt_config['use_shop']);
}

/** tools/preview.py 가 띄운 미리보기인가. 실제 사이트에서는 늘 false 다. */
function gt_is_preview()
{
    return PHP_SAPI === 'cli-server' && getenv('G5_PREVIEW_THEME') !== false;
}

/** 지금 화면이 쇼핑몰 쪽인가. 커뮤니티를 끈 사이트는 게시판도 쇼핑몰 머리를 쓴다. */
function gt_is_shop_page()
{
    return gt_uses_shop() && (defined('_SHOP_') || (defined('G5_COMMUNITY_USE') && G5_COMMUNITY_USE === false));
}

function gt_home_url()
{
    return gt_is_shop_page() ? G5_SHOP_URL.'/' : G5_URL.'/';
}

/** 맨 위 띠에서 오갈 커뮤니티와 쇼핑몰. 둘 중 하나라도 쓰지 않으면 비어 있다. */
function gt_services()
{
    global $gt_config;

    if (empty($gt_config['services']) || !gt_uses_shop() || (defined('G5_COMMUNITY_USE') && G5_COMMUNITY_USE === false)) return array();
    $urls = array('community' => G5_URL.'/', 'shop' => G5_SHOP_URL.'/');
    $services = array();
    foreach ($gt_config['services'] as $id => $name) {
        if (isset($urls[$id])) $services[] = array('name' => $name, 'url' => $urls[$id], 'current' => ($id === 'shop') === gt_is_shop_page());
    }
    return $services;
}

/** 화면 폭을 다 쓰는 구역인가. 모양의 이름이 wide_ 로 시작한다. */
function gt_is_wide_shape($shape)
{
    return strpos($shape, 'wide_') === 0;
}

/** 커뮤니티 화면에 오른쪽 칸을 낼까. 입력하는 화면과, 폭을 다 쓰는 구역이 있는 첫 화면에는 내지 않는다. */
function gt_has_aside()
{
    global $gt_config;

    if (defined('_INDEX_') && !empty($gt_config['feed']) && array_filter($gt_config['feed'], 'gt_is_wide_shape')) return false;
    return !empty($gt_config['aside']) && !gt_is_shop_page() && !gt_is_form_page();
}

/** 밝은 화면과 어두운 화면을 바꾸는 단추. 켜지 않았으면 빈 글자다. */
function gt_mode_button($class = '')
{
    global $gt_config;

    if (empty($gt_config['color_mode'])) return '';
    return '<button type="button" class="gt-header__btn gt-mode'.($class ? ' '.$class : '').'" data-gt-mode aria-pressed="false">'.gt_icon('sun').gt_icon('moon').'<span class="gt-sr">어두운 화면</span></button>';
}

/** 관리자 「메뉴설정」의 메뉴. 항목: name, url, target, children */
function gt_menu_items()
{
    $sample = G5_THEME_PATH.'/sample/menu.txt';
    if (gt_is_preview() && is_file($sample)) return gt_sample_menu(file_get_contents($sample));

    $items = array();
    foreach ((array) get_menu_db(0, true) as $row) {
        if (empty($row['me_name'])) continue;
        $children = array();
        foreach ((array) (isset($row['sub']) ? $row['sub'] : array()) as $sub) {
            if (empty($sub['me_name'])) continue;
            $children[] = array('name' => $sub['me_name'], 'url' => $sub['me_link'], 'target' => $sub['me_target'], 'children' => array());
        }
        $items[] = array('name' => $row['me_name'], 'url' => $row['me_link'], 'target' => $row['me_target'], 'children' => $children);
    }
    return $items;
}

/** 쇼핑몰 분류(1·2단계) */
function gt_category_items()
{
    $items = array();
    if (!gt_uses_shop()) return $items;
    foreach ((array) get_shop_category_array(true) as $first) {
        if (empty($first['text'])) continue;
        $children = array();
        foreach ($first as $key => $second) {
            if ($key === 'text' || empty($second['text'])) continue;
            $children[] = array('name' => $second['text']['ca_name'], 'url' => $second['text']['url'], 'target' => 'self', 'children' => array());
        }
        $items[] = array('name' => $first['text']['ca_name'], 'url' => $first['text']['url'], 'target' => 'self', 'children' => $children, 'id' => $first['text']['ca_id']);
    }
    return $items;
}

/** 쇼핑몰 설정에서 켠 상품 유형 */
function gt_shop_types()
{
    global $default;

    $types = array();
    foreach (array(1 => '히트상품', 2 => '추천상품', 3 => '최신상품', 4 => '인기상품', 5 => '할인상품') as $type => $name) {
        if (!empty($default['de_type'.$type.'_list_use'])) {
            $types[$type] = array('name' => $name, 'url' => shop_type_url($type), 'target' => 'self', 'children' => array());
        }
    }
    return $types;
}

/** 노출 중인 배너를 테마의 스킨으로 낸다. 코어의 display_banner() 와 고르는 조건과 순서가 같다. */
function gt_display_banner($position, $skin)
{
    global $g5;

    $result = sql_query(" select * from {$g5['g5_shop_banner_table']}
                where '".G5_TIME_YMDHIS."' between bn_begin_time and bn_end_time
                  and bn_device in ('both', 'pc') and bn_position = '".sql_real_escape_string($position)."'
                order by bn_order, bn_id desc ");
    include GT_SHOP_SKIN_PATH.'/'.$skin;
}

/** 머리 오른쪽과 서랍에 함께 쓰는 회원 링크 */
function gt_account_links()
{
    global $is_member, $is_admin, $urlencode;

    if (!$is_member) {
        return array(
            array('name' => '로그인', 'url' => G5_BBS_URL.'/login.php?url='.$urlencode),
            array('name' => '회원가입', 'url' => G5_BBS_URL.'/register.php'),
        );
    }
    $links = array();
    if ($is_admin) $links[] = array('name' => '관리자', 'url' => correct_goto_url(G5_ADMIN_URL));
    if (gt_uses_shop()) $links[] = array('name' => '마이페이지', 'url' => G5_SHOP_URL.'/mypage.php');
    $links[] = array('name' => '정보수정', 'url' => G5_BBS_URL.'/member_confirm.php?url='.G5_BBS_URL.'/register_form.php');
    $links[] = array('name' => '로그아웃', 'url' => G5_BBS_URL.'/logout.php');
    return $links;
}

/** 고객 지원 링크 */
function gt_support_links()
{
    $links = array();
    if (gt_uses_shop()) $links[] = array('name' => '주문조회', 'url' => G5_SHOP_URL.'/orderinquiry.php');
    $links[] = array('name' => '자주 묻는 질문', 'url' => G5_BBS_URL.'/faq.php');
    $links[] = array('name' => '1:1 문의', 'url' => G5_BBS_URL.'/qalist.php');
    if (gt_uses_shop()) {
        $links[] = array('name' => '사용후기', 'url' => G5_SHOP_URL.'/itemuselist.php');
        $links[] = array('name' => '상품문의', 'url' => G5_SHOP_URL.'/itemqalist.php');
        $links[] = array('name' => '쿠폰존', 'url' => G5_SHOP_URL.'/couponzone.php');
        $links[] = array('name' => '개인결제', 'url' => G5_SHOP_URL.'/personalpay.php');
    } else {
        $links[] = array('name' => '새 글', 'url' => G5_BBS_URL.'/new.php');
    }
    return $links;
}

/** 꼬리의 회사 정보. 빈 칸은 뺀다. */
function gt_company()
{
    global $default, $gt_config;

    $company = $gt_config['company'];
    if (gt_uses_shop() && !empty($default['de_admin_company_name'])) {
        $company = array(
            '상호' => $default['de_admin_company_name'],
            '대표' => $default['de_admin_company_owner'],
            '주소' => trim($default['de_admin_company_zip'].' '.$default['de_admin_company_addr']),
            '사업자등록번호' => $default['de_admin_company_saupja_no'],
            '통신판매업신고번호' => $default['de_admin_tongsin_no'],
            '부가통신사업신고번호' => $default['de_admin_buga_no'],
            '전화' => $default['de_admin_company_tel'],
            '팩스' => $default['de_admin_company_fax'],
            '개인정보보호책임자' => $default['de_admin_info_name'],
            '이메일' => $default['de_admin_info_email'],
        );
    }
    return array_filter(array_map('trim', $company), 'strlen');
}

/** 대표 전화. 적지 않았으면 빈 글자다. */
function gt_phone()
{
    $company = gt_company();
    return isset($company['전화']) ? $company['전화'] : '';
}

function gt_phone_url()
{
    return 'tel:'.preg_replace('/[^0-9+]/', '', gt_phone());
}

/** 미리보기에서만 쓰는 예시 메뉴: 한 줄에 「이름 | 주소」, 들여 쓴 줄은 바로 위 메뉴의 아래 메뉴다. # 으로 시작하는 주소는 첫 화면의 구역이다. */
function gt_sample_menu($text)
{
    $items = array();
    foreach (preg_split('/\R/u', preg_replace('/^\x{FEFF}/u', '', $text)) as $line) {
        list($name, $url) = array_map('trim', explode('|', $line.'|'));
        if ($name === '') continue;
        $item = array('name' => $name, 'url' => $url === '' ? '#' : ($url[0] === '#' ? G5_URL.'/'.$url : $url), 'target' => 'self', 'children' => array());
        if ($items && ctype_space($line[0])) $items[count($items) - 1]['children'][] = $item;
        else $items[] = $item;
    }
    return $items;
}

/** 문서 제목을 구역 제목 위의 작은 글로 내지 않는가(gt.config.php 의 hide_kicker) */
function gt_hides_kicker()
{
    global $gt_config;

    return !empty($gt_config['hide_kicker']);
}

/** 사이트에서 가장 바라는 행동(gt.config.php 의 action). 이름이 없으면 null. */
function gt_action()
{
    global $gt_config;

    if (empty($gt_config['action']['name'])) return null;
    $url = !empty($gt_config['action']['url']) ? $gt_config['action']['url'] : G5_BBS_URL.'/qalist.php';
    return array('name' => $gt_config['action']['name'], 'url' => $url[0] === '#' ? G5_URL.'/'.$url : $url);
}

/** 입력하는 화면인가. 아래에 붙는 단추가 칸을 가리므로 여기서는 내지 않는다. */
function gt_is_form_page()
{
    return in_array(basename($_SERVER['SCRIPT_NAME']), array('write.php', 'qawrite.php', 'login.php', 'password.php', 'password_lost.php', 'member_confirm.php', 'register.php', 'register_form.php'), true);
}

/** 내용관리에 있는 문서의 링크. 없으면 null. */
function gt_page_link($co_id)
{
    $co = get_content_db($co_id);
    return empty($co['co_id']) ? null : array('name' => $co['co_subject'], 'url' => get_pretty_url('content', $co_id));
}

/** 새 글을 보여 줄 게시판($key 는 gt.config.php 의 이름). 지금 보는 사람이 읽을 수 없거나 없는 게시판이면 빈 글자다. */
function gt_news_board($key = 'news_board')
{
    global $gt_config;

    return gt_readable_board(isset($gt_config[$key]) ? $gt_config[$key] : '');
}

/** 게시판의 아이디. 지금 보는 사람이 볼 수 없거나 없는 게시판이면 빈 글자다. */
function gt_readable_board($table)
{
    global $member, $is_admin;

    $table = preg_replace('/[^a-z0-9_]/i', '', (string) $table);
    if ($table === '' || !function_exists('latest')) return '';
    $board = get_board_db($table, true);
    if (empty($board['bo_table']) || max($board['bo_list_level'], $board['bo_read_level']) > $member['mb_level'] || $board['bo_device'] === 'mobile') return '';
    // 코어가 게시판마다 권한을 가려 주는 판에서는 그 판단을 따른다
    if (function_exists('g5_board_visible')) return g5_board_visible($board, true) ? $table : '';
    // 게시판·그룹 관리자는 자기 화면에서도 $is_admin 이 채워지므로, 모든 게시판을 보는 최고관리자만 가린다
    if ($is_admin === 'super') return $table;
    // 본인확인이나 그룹 접근 권한이 있어야 보는 게시판의 제목과 사진을 첫 화면에 내지 않는다
    $group = get_group($board['gr_id'], true);
    return $board['bo_use_cert'] === '' && empty($group['gr_use_access']) ? $table : '';
}

function gt_link($item, $class = '')
{
    $blank = isset($item['target']) && $item['target'] === 'blank';
    return '<a href="'.gt_e($item['url']).'"'.($class ? ' class="'.$class.'"' : '').($blank ? ' target="_blank" rel="noopener"' : '').'>'.gt_e($item['name']).'</a>';
}

function gt_logo()
{
    global $config, $gt_config;

    $name = $gt_config['logo_text'] !== '' ? $gt_config['logo_text'] : $config['cf_title'];
    if ($gt_config['logo_type'] !== 'image' || $gt_config['logo_light'] === '') {
        return '<span class="gt-logo__text">'.gt_e($name).'</span>';
    }
    $dark = $gt_config['logo_dark'] !== '' ? $gt_config['logo_dark'] : $gt_config['logo_light'];
    // 두 그림은 머리의 상태에 따라 하나씩 숨으므로, 이름은 늘 남는 글자로 둔다
    return '<span class="gt-sr">'.gt_e($name).'</span>'
        .'<img class="gt-logo__img gt-logo__img--light" src="'.gt_e($gt_config['logo_light']).'" alt="">'
        .'<img class="gt-logo__img gt-logo__img--dark" src="'.gt_e($dark).'" alt="">';
}

/** 선 아이콘. 글꼴 아이콘과 달리 굵기와 크기가 머리의 글자와 맞는다. */
function gt_icon($name)
{
    static $paths = array(
        'menu'   => '<path d="M3 6h18M3 12h18M3 18h18"/>',
        'close'  => '<path d="M5 5l14 14M19 5L5 19"/>',
        'search' => '<circle cx="11" cy="11" r="7"/><path d="M16.5 16.5L21 21"/>',
        'user'   => '<circle cx="12" cy="8" r="4"/><path d="M4 21c1-4.5 4-6.5 8-6.5s7 2 8 6.5"/>',
        'cart'   => '<path d="M6 8h12l1 13H5L6 8z"/><path d="M9 8V6.5a3 3 0 016 0V8"/>',
        'heart'  => '<path d="M12 20s-7.5-4.6-7.5-10.2A4.2 4.2 0 0112 7.4a4.2 4.2 0 017.5 2.4C19.5 15.4 12 20 12 20z"/>',
        'percent' => '<circle cx="7.5" cy="7.5" r="2.5"/><circle cx="16.5" cy="16.5" r="2.5"/><path d="M18.5 5.5l-13 13"/>',
        'phone'  => '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 005 5L15 13l5 2v4a2 2 0 01-2 2A16 16 0 013 6a2 2 0 012-2"/>',
        'plus'   => '<path d="M12 5v14M5 12h14"/>',
        'up'     => '<path d="M12 20V5M5.5 11.5L12 5l6.5 6.5"/>',
        'prev'   => '<path d="M15 5l-7 7 7 7"/>',
        'next'   => '<path d="M9 5l7 7-7 7"/>',
        'sun'    => '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"/>',
        'moon'   => '<path d="M20 14.5A8.5 8.5 0 019.5 4a8.5 8.5 0 1010.5 10.5z"/>',
        'pause'  => '<path d="M9 6v12M15 6v12"/>',
        'play'   => '<path d="M8 5.5v13l10.5-6.5z"/>',
    );
    return '<svg class="gt-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'.$paths[$name].'</svg>';
}
