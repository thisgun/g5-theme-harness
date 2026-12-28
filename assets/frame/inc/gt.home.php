<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/* 쇼핑몰 홈의 구역이 쓰는 자료. 문구가 아니라 관리자가 넣은 값에서 만든다. */

/** 구역의 제목과 설명 */
function gt_home_text($key, $fallback = '')
{
    global $gt_config;

    $text = isset($gt_config['home'][$key]) ? $gt_config['home'][$key] : array();
    return array(
        'name' => !empty($text['name']) ? $text['name'] : $fallback,
        'text' => !empty($text['text']) ? $text['text'] : '',
    );
}

/** 구역 머리글. $side 는 오른쪽에 놓을 HTML 이다. */
function gt_section_head($id, $text, $side = '')
{
    return '<header class="gt-section__head gt-reveal"><div><h2 id="'.gt_e($id).'">'.gt_e($text['name']).'</h2>'
        .($text['text'] !== '' ? '<p>'.gt_e($text['text']).'</p>' : '').'</div>'.$side.'</header>';
}

function gt_more_link($url, $label)
{
    return '<a class="gt-more" href="'.gt_e($url).'">'.gt_e($label).'</a>';
}

/** 팔고 있는 상품만 고르는 조건. 코어가 숨기는 상품과, 상품 화면이 막는 사용 중지 분류의 상품도 함께 뺀다. */
function gt_item_where()
{
    global $g5;

    return " it_use = '1' and ca_id in ( select ca_id from {$g5['g5_shop_category_table']} where ca_use = '1' ) ".(function_exists('shop_item_visibility_sql') ? ' and '.shop_item_visibility_sql('') : '');
}

/**
 * 상품 카드 묶음. 상품이 없으면 빈 글자다.
 * $option: type(상품 유형 1~5. 0 이면 유형을 가리지 않는다), category(1단계 분류), where(더할 조건), order(정렬), count(개수), css(묶음의 클래스)
 * where 와 order 는 SQL 그대로 들어간다. 주소에서 온 값을 넣지 않는다.
 */
function gt_item_cards($option)
{
    global $g5;

    $option += array('type' => 0, 'category' => '', 'where' => '', 'order' => 'it_order, it_id desc', 'count' => 8, 'css' => '');
    $where = ($option['type'] ? "it_type".(int) $option['type']." = '1' and " : '').gt_item_where();
    if ($option['category'] !== '') $where .= " and ca_id like '".sql_real_escape_string($option['category'])."%' ";
    if ($option['where'] !== '') $where .= ' and '.$option['where'];
    $cards = new item_list(GT_SHOP_SKIN_PATH.'/main.gt.skin.php', $option['count'], 1, 600, 600);
    $cards->set_query(" select * from {$g5['g5_shop_item_table']} where {$where} order by {$option['order']} limit ".(int) $option['count']);
    $cards->set_css($option['css']);
    return trim($cards->run());
}

/** 상품 유형에서 상품이 많은 1단계 분류. 카드 한 줄을 채우지 못하는 분류는 뺀다. */
function gt_type_categories($type, $limit, $minimum = 4, $where = '')
{
    global $g5;

    $names = gt_category_names();
    $found = array();
    $result = sql_query(" select left(ca_id, 2) as ca_root, count(*) as cnt from {$g5['g5_shop_item_table']}
                where it_type".(int) $type." = '1' and ".gt_item_where().($where !== '' ? ' and '.$where : '')."
                group by ca_root having cnt >= ".(int) $minimum." order by cnt desc, ca_root limit ".(int) $limit);
    while ($row = sql_fetch_array($result)) {
        if (isset($names[$row['ca_root']])) $found[$row['ca_root']] = $names[$row['ca_root']];
    }
    return $found;
}

/** 할인율이 높은 할인상품의 번호. 살 수 있는 것만 고르고, SQL 에 넣을 수 있게 막아 둔 값이다. */
function gt_sale_ids($limit)
{
    global $g5;

    $ids = array();
    $result = sql_query(" select it_id from {$g5['g5_shop_item_table']}
                where it_type5 = '1' and it_tel_inq = '0' and it_soldout = '0' and it_price > 0 and it_cust_price > it_price and ".gt_item_where()."
                order by it_price / it_cust_price, it_id limit ".((int) $limit * 4));
    while (count($ids) < $limit && $row = sql_fetch_array($result)) {
        if (!is_soldout($row['it_id'], true)) $ids[] = sql_real_escape_string($row['it_id']);
    }
    return $ids;
}

/** 이 유형의 상품 가운데 조건에 맞는 것의 개수 */
function gt_type_count($type, $where)
{
    global $g5;

    $row = sql_fetch(" select count(*) as cnt from {$g5['g5_shop_item_table']} where it_type".(int) $type." = '1' and ".gt_item_where()." and {$where} ");
    return (int) $row['cnt'];
}

/** 분류 번호 => 이름 */
function gt_category_names()
{
    global $g5;
    static $names = null;

    if ($names !== null) return $names;
    $names = array();
    $result = sql_query(" select ca_id, ca_name from {$g5['g5_shop_category_table']} where ca_use = '1' ");
    while ($row = sql_fetch_array($result)) $names[$row['ca_id']] = $row['ca_name'];
    return $names;
}

/** 1단계 분류와 그 대표 상품. 많이 팔리고 후기가 많은 상품이 대표다. 상품이 없는 분류는 뺀다. */
function gt_category_shortcuts($limit)
{
    global $g5;

    $shortcuts = array();
    foreach (gt_category_items() as $item) {
        if (count($shortcuts) >= $limit) break;
        if (empty($item['id'])) continue;
        $row = sql_fetch(" select * from {$g5['g5_shop_item_table']}
                    where ca_id like '".sql_real_escape_string($item['id'])."%' and ".gt_item_where()."
                    order by it_sum_qty desc, it_use_cnt desc, it_id limit 1 ");
        if (empty($row['it_id'])) continue;
        $shortcuts[] = array('name' => $item['name'], 'url' => $item['url'], 'item' => $row);
    }
    return $shortcuts;
}

/** 지금 받을 수 있는 혜택: 쿠폰존의 쿠폰, 가입 포인트, 배송비 없는 금액. 관리자 설정에 있는 것만 나온다. */
function gt_benefits()
{
    global $g5, $config, $default, $is_member, $member;

    if (!gt_uses_shop()) return array();
    $benefits = array();

    // 쿠폰존은 그림이 없는 쿠폰을 보여 주지 않는다. 포인트로 바꾸는 쿠폰과 이미 받은 쿠폰은 세지 않는다
    $coupons = 0;
    $result = sql_query(" select cz_id, cz_file from {$g5['g5_shop_coupon_zone_table']}
                where cz_type = '0' and cz_start <= '".G5_TIME_YMD."' and cz_end >= '".G5_TIME_YMD."' ");
    while ($row = sql_fetch_array($result)) {
        if (!$row['cz_file'] || !is_file(G5_DATA_PATH.'/coupon/'.$row['cz_file'])) continue;
        if (!$is_member || !is_coupon_downloaded($member['mb_id'], $row['cz_id'])) $coupons++;
    }
    if ($coupons > 0) {
        $benefits[] = array('art' => 'coupon', 'label' => '쿠폰존', 'title' => '지금 받을 수 있는 쿠폰이 '.number_format($coupons).'장 있어요',
            'text' => '쿠폰을 먼저 받고 주문서에서 골라 쓰세요.', 'link' => '쿠폰 받으러 가기', 'url' => G5_SHOP_URL.'/couponzone.php');
    }
    $point = (int) $config['cf_register_point'];
    if (!$is_member && $config['cf_use_point'] && $point > 0) {
        $benefits[] = array('art' => 'point', 'label' => '처음 오셨다면', 'title' => '회원가입하면 '.number_format($point).'포인트를 드려요',
            'text' => '가입을 마치면 바로 쌓이고, 모은 포인트는 마이페이지에서 볼 수 있어요.', 'link' => '회원가입하기', 'url' => G5_BBS_URL.'/register.php');
    }
    $free_from = gt_free_shipping_from($default['de_send_cost_case'], $default['de_send_cost_limit'], $default['de_send_cost_list']);
    if ($free_from !== null) {
        // 배송비를 따로 정한 상품은 이 규칙을 따르지 않고 금액에도 들지 않는다. 그런 상품을 팔면 제목부터 조건을 밝힌다
        $row = sql_fetch(" select count(*) as cnt from {$g5['g5_shop_item_table']} where it_sc_type > '".($free_from > 0 ? 0 : 1)."' and ".gt_item_where());
        $has_own = $row['cnt'] > 0;
        $benefits[] = array('art' => 'box', 'label' => '배송비',
            'title' => ($has_own ? '기본 배송 상품은 ' : '').($free_from > 0 ? number_format($free_from).'원부터 배송비가 없어요' : ($has_own ? '배송비가 없어요' : '모든 주문의 배송비가 없어요')),
            'text' => $has_own ? '배송비를 따로 정한 상품은 상품 화면의 안내를 따라요.' : '주문서에서 배송비를 다시 확인할 수 있어요.', 'link' => '상품 둘러보기', 'url' => gt_first_type_url());
    }
    return $benefits;
}

function gt_first_type_url()
{
    $types = gt_shop_types();
    return $types ? reset($types)['url'] : G5_SHOP_URL.'/search.php';
}

/**
 * 이 금액부터는 늘 배송비가 없는 금액. 조건이 없으면 0, 배송비를 정하지 않았으면 null.
 * 코어의 get_sendcost() 처럼 적힌 순서대로 처음 맞는 칸의 배송비를 쓴다. 관리자가 금액을 섞어 적어도 맞는다.
 */
function gt_free_shipping_from($case, $limits, $costs)
{
    if ($case === '무료') return 0;
    if ($case !== '차등' || !preg_match('/[0-9]/', (string) $limits)) return null;
    $limits = array_map('intval', preg_replace('/[^0-9]/', '', explode(';', $limits)));
    $costs = array_map('intval', preg_replace('/[^0-9]/', '', explode(';', (string) $costs)));
    $amounts = array_unique(array_merge(array(0), $limits));
    rsort($amounts);
    $free_from = null;
    foreach ($amounts as $amount) {
        foreach ($limits as $index => $limit) {
            if ($amount >= $limit) continue;
            if (!empty($costs[$index])) return $free_from;
            break;
        }
        $free_from = $amount;
    }
    return $free_from;
}

/** 확인된 후기의 개수와 평균. 볼 수 없는 상품의 후기는 세지 않는다. */
function gt_review_summary()
{
    global $g5;

    $row = sql_fetch(" select count(*) as cnt, avg(is_score) as score from {$g5['g5_shop_item_use_table']}
                where is_confirm = '1' and it_id in ( select it_id from {$g5['g5_shop_item_table']} where ".gt_item_where()." ) ");
    return array('count' => (int) $row['cnt'], 'score' => round((float) $row['score'], 1));
}

/** 최근 후기. 한 상품의 후기만 이어지지 않게 상품마다 가장 새 것 하나만 고른다. */
function gt_recent_reviews($limit)
{
    global $g5;

    $reviews = array();
    $result = sql_query(" select u.*, i.it_name from {$g5['g5_shop_item_use_table']} u
                join ( select max(is_id) as is_id from {$g5['g5_shop_item_use_table']} where is_confirm = '1' group by it_id ) last on last.is_id = u.is_id
                join ( select it_id, it_name from {$g5['g5_shop_item_table']} where ".gt_item_where()." ) i on i.it_id = u.it_id
                order by u.is_id desc limit ".(int) $limit);
    while ($row = sql_fetch_array($result)) $reviews[] = $row;
    return $reviews;
}

/** 별점. 숫자는 읽어 주고 별은 그림으로만 둔다. */
function gt_stars($score)
{
    $percent = max(0, min(100, round((float) $score * 20)));
    return '<span class="gt-stars"><span class="gt-sr">별점 5점에 '.gt_e($score).'점</span><i aria-hidden="true" style="--gt-score:'.$percent.'%"></i></span>';
}

/** 상품 사진. 코어의 썸네일은 원본보다 큰 크기를 주면 둘레를 비워 두므로, 원본의 짧은 변보다 크게 부르지 않는다. */
function gt_item_image($item, $size, $alt)
{
    // 코어처럼 1번부터 보아 처음 나오는 그림을 쓴다
    for ($i = 1; $i <= 10; $i++) {
        $file = empty($item['it_img'.$i]) ? '' : G5_DATA_PATH.'/item/'.$item['it_img'.$i];
        $source = $file !== '' && is_file($file) ? @getimagesize($file) : false;
        if (!$source || $source[2] < 1 || $source[2] > 3) continue;
        $size = min($size, $source[0], $source[1]);
        break;
    }
    return gt_lazy(get_it_image($item['it_id'], $size, $size, '', '', $alt, true));
}

/** 화면 아래쪽의 그림은 가까워졌을 때 불러온다. */
function gt_lazy($img)
{
    return strpos($img, 'loading=') === false ? str_replace('<img ', '<img loading="lazy" ', $img) : $img;
}

/** 편집기로 쓴 글에서 글자만 뽑아 줄인다. */
function gt_plain($html, $length)
{
    return gt_cut(html_entity_decode(strip_tags(preg_replace('#<(br|/p|/div)[^>]*>#i', ' ', $html)), ENT_QUOTES, 'UTF-8'), $length);
}

/** 태그가 없는 글을 한 줄로 만들어 줄인다. */
function gt_cut($text, $length)
{
    $text = trim(preg_replace('/[\s\x{00a0}]+/u', ' ', $text));
    return mb_strlen($text, 'UTF-8') > $length ? mb_substr($text, 0, $length, 'UTF-8').'…' : $text;
}

/** 문서에 적은 {{회사명}} 같은 말을 쇼핑몰설정의 값으로 바꾼다. 코어의 내용 화면(bbs/content.php)과 같은 말을 쓴다. */
function gt_fill_words($html)
{
    global $config, $default;

    $keys = array(
        '회사명' => 'company_name', '상호' => 'company_name', '대표자명' => 'company_owner', '사업자등록번호' => 'company_saupja_no',
        '대표전화번호' => 'company_tel', '팩스번호' => 'company_fax', '통신판매업신고번호' => 'company_tongsin_no',
        '사업장우편번호' => 'company_zip', '사업장주소' => 'company_addr', '운영자명' => 'name', '관리자명' => 'name',
        '운영자e-mail' => 'email', '관리자e-mail' => 'email', '정보관리책임자명' => 'info_name',
        '정보관리책임자e-mail' => 'info_email', '정보책임자e-mail' => 'info_email',
    );
    $words = array('{{쇼핑몰명}}' => gt_e($config['cf_title']), '{{홈페이지제목}}' => gt_e($config['cf_title']));
    foreach ($keys as $word => $key) $words['{{'.$word.'}}'] = gt_e(isset($default['de_admin_'.$key]) ? $default['de_admin_'.$key] : '');
    return str_ireplace(array_keys($words), array_values($words), $html);
}

/** 글도 사진도 지도·동영상도 없는 HTML 인가 */
function gt_is_blank($html)
{
    $text = html_entity_decode(strip_tags($html, '<img><iframe><video><audio><embed><object>'), ENT_QUOTES, 'UTF-8');
    return preg_match('/^[\s\x{00a0}]*$/u', $text) === 1;
}

/**
 * 내용관리의 문서. 없거나 비었으면 미리보기에서만 테마의 sample/아이디.html 을 대신 읽는다.
 * 실제 사이트에서는 예시 글을 읽지 않으므로 손님에게 나가지 않는다.
 */
function gt_content($co_id)
{
    $co = get_content_db($co_id);
    $sample = G5_THEME_URL.'/sample';
    if (!empty($co['co_id']) && !gt_is_blank($co['co_content'])) return array('co_content' => str_replace('{sample}', $sample, $co['co_content'])) + $co;

    $file = G5_THEME_PATH.'/sample/'.preg_replace('/[^a-z0-9_]/', '', $co_id).'.html';
    if (!gt_is_preview() || !is_file($file)) return array();
    $html = str_replace('{sample}', $sample, file_get_contents($file));
    return array('co_id' => $co_id, 'co_html' => 1, 'co_content' => $html,
        'co_subject' => preg_match('/<!--\s*문서 제목:\s*(.+?)\s*-->/u', $html, $found) ? $found[1] : $co_id);
}

/**
 * 관리자 「내용관리」의 문서를 홈의 구역으로 쓴다. 문서가 없거나 비었으면 null.
 * title 은 본문의 첫 제목(h1~h6), kicker 는 문서 제목, image 는 「상단 이미지」다. 본문에 제목이 없으면 문서 제목이 title 이 된다.
 * title 과 html 은 코어가 거른 HTML 이라 그대로 내고, kicker 는 낼 때 gt_e() 를 거친다.
 */
function gt_page_section($co_id)
{
    $co = gt_content($co_id);
    if (!$co) return null;

    $html = gt_fill_words(conv_content($co['co_content'], $co['co_html'], 1));
    $kicker = $co['co_subject'];
    $title = '';
    if (preg_match('#<h([1-6])\b[^>]*>(.*?)</h\1>#is', $html, $found, PREG_OFFSET_CAPTURE)) {
        $title = trim(preg_replace('#<br\b[^>]*>#i', '<br>', strip_tags($found[2][0], '<br>')));
        $html = substr_replace($html, '', $found[0][1], strlen($found[0][0]));
    }
    if ($title === '') {
        $title = gt_e($kicker);
        $kicker = '';
    }

    if (gt_hides_kicker()) $kicker = '';

    $file = G5_DATA_PATH.'/content/'.$co['co_id'].'_h';
    $size = is_file($file) ? @getimagesize($file) : false;
    return array(
        'title' => $title, 'kicker' => $kicker, 'html' => $html,
        'image' => $size ? array('url' => G5_DATA_URL.'/content/'.$co['co_id'].'_h?'.filemtime($file), 'width' => $size[0], 'height' => $size[1]) : null,
    );
}
