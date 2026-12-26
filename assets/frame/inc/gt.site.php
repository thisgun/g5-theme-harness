<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/* 쇼핑몰이 아닌 첫 화면의 구역(inc/site/)이 쓰는 자료. 글은 모두 내용관리 문서에서 온다. PHP 의 dom 확장이 있어야 한다. */

/**
 * 내용관리 문서를 구역이 쓰기 좋게 나눈다. 문서가 없거나 비었으면 null.
 *   title  본문의 첫 제목 1·2. 없으면 문서 제목
 *   kicker title 을 본문에서 가져왔을 때의 문서 제목(낼 때 gt_e() 를 거친다)
 *   html   첫 제목 3 앞의 본문(사진 제외), images 그 사진들
 *   items  제목 3 마다 하나: title, html, images
 * title 과 html 은 코어가 거른 HTML 이라 그대로 낸다.
 */
function gt_doc($co_id)
{
    static $docs = array();
    if (array_key_exists($co_id, $docs)) return $docs[$co_id];

    $co = gt_content($co_id);
    if (!$co) return $docs[$co_id] = null;

    $html = gt_fill_words(conv_content($co['co_content'], $co['co_html'], 1));
    $title = '';
    if (preg_match('#<h([12])\b[^>]*>(.*?)</h\1>#is', $html, $found, PREG_OFFSET_CAPTURE)) {
        $title = trim(preg_replace('#<br\b[^>]*>#i', '<br>', strip_tags($found[2][0], '<br>')));
        $html = substr_replace($html, '', $found[0][1], strlen($found[0][0]));
    }
    $parts = preg_split('#<h3\b[^>]*>(.*?)</h3>#is', $html, -1, PREG_SPLIT_DELIM_CAPTURE);
    $doc = gt_doc_part(array_shift($parts)) + array(
        'title' => $title !== '' ? $title : gt_e($co['co_subject']),
        'kicker' => $title !== '' ? $co['co_subject'] : '',
        'items' => array(),
    );
    foreach (array_chunk($parts, 2) as $part) {
        $doc['items'][] = array('title' => trim(strip_tags($part[0], '<em><br>'))) + gt_doc_part($part[1]);
    }
    $file = G5_DATA_PATH.'/content/'.$co_id.'_h'; // 문서의 「상단이미지」
    if (!$doc['images'] && is_file($file)) $doc['images'][] = array('src' => G5_DATA_URL.'/content/'.$co_id.'_h?'.filemtime($file), 'alt' => '');
    return $docs[$co_id] = $doc;
}

/** 본문 한 토막에서 사진을 떼어 내고, 남은 빈 문단을 지우고, 짝이 안 맞는 태그를 맞춘다. */
function gt_doc_part($html)
{
    $body = gt_dom($html)->getElementsByTagName('body')->item(0);
    $images = array();
    foreach (iterator_to_array($body->getElementsByTagName('img')) as $img) {
        $images[] = array('src' => $img->getAttribute('src'), 'alt' => $img->getAttribute('alt'));
        $img->parentNode->removeChild($img);
    }
    foreach (iterator_to_array($body->getElementsByTagName('p')) as $p) {
        if (gt_is_blank($p->ownerDocument->saveHTML($p))) $p->parentNode->removeChild($p);
    }
    return array('html' => gt_inner_html($body), 'images' => $images);
}

function gt_dom($html)
{
    $dom = new DOMDocument();
    $before = libxml_use_internal_errors(true);
    $dom->loadHTML('<html><head><meta http-equiv="Content-Type" content="text/html; charset=utf-8"></head><body>'.$html.'</body></html>');
    libxml_clear_errors();
    libxml_use_internal_errors($before);
    return $dom;
}

/** 본문을 첫 번호 목록의 앞과, 그 목록부터의 뒤로 나눈다. 다른 목록 안의 번호 목록은 세지 않는다. */
function gt_split_steps($html)
{
    $dom = gt_dom($html);
    $path = new DOMXPath($dom);
    $list = $path->query('//ol[not(ancestor::li)]')->item(0);
    if (!$list) return array($html, '');

    $list->removeAttribute('style');
    $list->setAttribute('class', 'gt-reveal-group');
    $steps = '';
    for ($node = $list; $node; $node = $next) {
        $next = $node->nextSibling;
        $steps .= $dom->saveHTML($node);
        $node->parentNode->removeChild($node);
    }
    return array(gt_inner_html($dom->getElementsByTagName('body')->item(0)), $steps);
}

function gt_inner_html($node)
{
    $html = '';
    foreach ($node->childNodes as $child) $html .= $node->ownerDocument->saveHTML($child);
    return trim($html);
}

/** 문서의 사진. 첫 화면 위쪽의 것만 바로 불러온다. */
function gt_doc_image($image, $lazy = true)
{
    return '<img src="'.gt_e($image['src']).'" alt="'.gt_e($image['alt']).'"'.($lazy ? ' loading="lazy"' : ' fetchpriority="high"').'>';
}

/** 구역 머리글. $html 은 제목 아래의 글이다. */
function gt_doc_head($id, $doc, $html)
{
    return '<header class="gt-section__head gt-reveal"><div>'
        .($doc['kicker'] !== '' ? '<p class="gt-kicker">'.gt_e($doc['kicker']).'</p>' : '')
        .'<h2 id="'.gt_e($id).'-title">'.$doc['title'].'</h2>'.$html.'</div></header>';
}

/**
 * 시간표 문서의 표를 읽는다. 첫 칸이 요일, 둘째가 여는 시간, 셋째가 쉬는 시간이다.
 * 요일마다 array(여는 분, 닫는 분, 쉬는 시작, 쉬는 끝), 쉬는 날은 false 다. 읽지 못한 요일은 없다.
 * 두 번째로 내는 HTML 은 오늘 줄에 표시를 단 것이다.
 */
function gt_hours_table($html, $today)
{
    $dom = gt_dom($html);
    $days = array();
    $unsure = array(); // 「격주 토」, 「둘째 일」 처럼 매주가 아닌 요일은 열고 닫는 것을 단정하지 않는다
    foreach ($dom->getElementsByTagName('tr') as $row) {
        $cells = array();
        foreach ($row->childNodes as $cell) if (in_array($cell->nodeName, array('th', 'td'), true)) $cells[] = $cell;
        $names = count($cells) > 1 ? gt_week_days($cells[0]->textContent) : array();
        if (!$names) continue;
        if (preg_match('/격주|(?:첫|둘|셋|넷|다섯)째|\d째|마지막\s*(?:주|[일월화수목금토](?:요일)?(?![가-힣]))/u', $row->textContent)) {
            $unsure += array_flip($names);
            continue;
        }
        $open = gt_time_range($cells[1]->textContent);
        $rest = isset($cells[2]) ? gt_time_range($cells[2]->textContent) : null;
        if (!$open && !preg_match('/휴|쉽|쉬/u', $cells[1]->textContent)) continue;
        foreach ($names as $day) $days[$day] = $open ? array_merge($open, $rest ? $rest : array(0, 0)) : false;
        if (!$open) $cells[1]->setAttribute('class', 'is-off');
        if (!in_array($today, $names, true)) continue;
        $row->setAttribute('class', 'is-today');
        $mark = $dom->createElement('span', '오늘');
        $mark->setAttribute('class', 'gt-hours__mark');
        $cells[0]->appendChild($mark);
    }
    return array(array_diff_key($days, $unsure), gt_inner_html($dom->getElementsByTagName('body')->item(0)));
}

/** 「월·수·금」, 「화~목」, 「평일」, 「일·공휴일」 에서 요일 번호(일 0 ~ 토 6)를 뽑는다. */
function gt_week_days($text)
{
    $names = array('일' => 0, '월' => 1, '화' => 2, '수' => 3, '목' => 4, '금' => 5, '토' => 6);
    $text = str_replace(array('평일', '매일', '주말', '공휴일', '요일'), array('월~금', '월~일', '토·일', '', ''), $text);
    if (!preg_match_all('/(?<![가-힣])([일월화수목금토])(?:\s*[~∼～〜\-–]\s*([일월화수목금토]))?(?![가-힣])/u', $text, $found, PREG_SET_ORDER)) return array();
    $days = array();
    foreach ($found as $one) {
        $day = $names[$one[1]];
        $days[] = $day;
        for ($last = isset($one[2]) ? $names[$one[2]] : $day; $day !== $last; ) $days[] = $day = ($day + 1) % 7;
    }
    return array_values(array_unique($days));
}

/** 「09:30 ~ 18:30」 을 자정부터 센 분으로. 「18:00 ~ 02:00」 처럼 자정을 넘기면 닫는 때가 1440 을 넘는다. */
function gt_time_range($text)
{
    if (!preg_match('/(\d{1,2}):(\d{2})\s*[~∼～〜\-–]\s*(\d{1,2}):(\d{2})/u', $text, $t)) return null;
    $from = $t[1] * 60 + $t[2];
    $to = $t[3] * 60 + $t[4];
    return array($from, $to > $from ? $to : $to + 1440);
}

function gt_time_text($minutes)
{
    $hour = (int) floor($minutes / 60) % 24;
    $rest = $minutes % 60;
    if ($hour === 0 && $rest === 0) return '자정';
    return ($hour < 12 ? '오전 ' : '오후 ').($hour > 12 ? $hour - 12 : $hour).'시'.($rest ? ' '.$rest.'분' : '');
}

/** 지금의 상태: state, badge, text. $words 는 array('open' => '진료', 'closed' => '휴진') 같은 말이다. */
function gt_today_status($days, $day, $now, $words)
{
    $names = array('일', '월', '화', '수', '목', '금', '토');
    $open = $words['open'];
    if (!isset($days[$day])) return array('state' => '', 'badge' => $open.' 시간 안내', 'text' => '오늘 '.$open.' 여부는 시간표에서 확인해 주세요.');

    $night = isset($days[($day + 6) % 7]) ? $days[($day + 6) % 7] : false; // 어제 문을 열어 자정을 넘긴 시간
    if ($night && $now < $night[1] - 1440) return array('state' => 'open', 'badge' => '지금 '.$open.' 중', 'text' => gt_time_text($night[1]).'까지입니다.');

    $next = '';
    for ($i = 1; $i <= 7 && $next === ''; $i++) {
        $one = ($day + $i) % 7;
        if (!isset($days[$one])) break; // 모르는 요일을 건너뛰고 그다음 날이라고 말하지 않는다
        if (!empty($days[$one])) $next = ' 다음 '.$open.' 시간은 '.$names[$one].'요일 '.gt_time_text($days[$one][0]).'부터입니다.';
    }
    if (!$days[$day]) return array('state' => 'closed', 'badge' => '오늘 '.$words['closed'], 'text' => '오늘은 '.$words['closed'].'입니다.'.$next);

    list($from, $to, $rest, $back) = $days[$day];
    if ($now < $from) return array('state' => 'before', 'badge' => $open.' 전', 'text' => '오늘은 '.gt_time_text($from).'부터 '.gt_time_text($to).'까지입니다.');
    if ($now >= $to) return array('state' => 'closed', 'badge' => $open.' 마감', 'text' => '오늘 '.$open.' 시간이 끝났습니다.'.$next);
    if ($now >= $rest && $now < $back) return array('state' => 'rest', 'badge' => '쉬는 시간', 'text' => gt_time_text($back).'에 다시 시작합니다. 오늘은 '.gt_time_text($to).'까지입니다.');
    return array('state' => 'open', 'badge' => '지금 '.$open.' 중', 'text' => '오늘은 '.gt_time_text($to).'까지입니다.');
}

/** 시간표 문서에서 셈한 오늘 상태와, 오늘 줄에 표시를 단 표(table). 서버의 시각을 쓴다. */
function gt_today($doc)
{
    global $gt_config;

    $day = (int) date('w', G5_SERVER_TIME);
    $now = (int) date('G', G5_SERVER_TIME) * 60 + (int) date('i', G5_SERVER_TIME);
    list($days, $table) = gt_hours_table($doc['html'], $day);
    return gt_today_status($days, $day, $now, $gt_config['hours_words']) + array('table' => $table);
}

/** 첫 화면이 읽는데 내용관리에 없거나 비어 있는 문서의 아이디 */
function gt_missing_docs()
{
    global $gt_config;

    $missing = array();
    foreach ($gt_config['sections'] as $co_id => $shape) {
        if ($shape === 'news') continue;
        $co = get_content_db($co_id);
        if (empty($co['co_id']) || gt_is_blank($co['co_content'])) $missing[] = $co_id;
    }
    return $missing;
}
