<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/* 쇼핑몰이 아닌 첫 화면의 구역(inc/site/)이 쓰는 자료. 글은 모두 내용관리 문서에서 온다. PHP 의 dom 확장이 있어야 한다. */

/**
 * 내용관리 문서를 구역이 쓰기 좋게 나눈다. 문서가 없거나 비었으면 null.
 *   title  본문의 첫 제목 1·2. 없으면 문서 제목
 *   kicker title 을 본문에서 가져왔을 때의 문서 제목(낼 때 gt_e() 를 거친다)
 *   html   첫 제목 3 앞의 본문(사진 제외), images 그 사진들, raw 사진까지 든 본문(gt_table_cells() 로 읽는다)
 *   items  제목 3 마다 하나: title, url(제목에 건 링크), html, images, raw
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
        $doc['items'][] = array('title' => trim(strip_tags($part[0], '<em><br>')), 'url' => gt_link_in(gt_dom($part[0]))) + gt_doc_part($part[1]);
    }
    $file = G5_DATA_PATH.'/content/'.$co_id.'_h'; // 문서의 「상단이미지」
    if (!$doc['images'] && is_file($file)) $doc['images'][] = array('src' => G5_DATA_URL.'/content/'.$co_id.'_h?'.filemtime($file), 'alt' => '');
    return $docs[$co_id] = $doc;
}

/** 본문 한 토막에서 사진을 떼어 내고, 남은 빈 문단을 지우고, 짝이 안 맞는 태그를 맞춘다. */
function gt_doc_part($html)
{
    $body = gt_dom($html)->getElementsByTagName('body')->item(0);
    $raw = gt_inner_html($body);
    $images = array();
    foreach (iterator_to_array($body->getElementsByTagName('img')) as $img) {
        $images[] = array('src' => $img->getAttribute('src'), 'alt' => $img->getAttribute('alt'));
        $img->parentNode->removeChild($img);
    }
    foreach (iterator_to_array($body->getElementsByTagName('p')) as $p) {
        if (gt_is_blank($p->ownerDocument->saveHTML($p))) $p->parentNode->removeChild($p);
    }
    foreach ($body->getElementsByTagName('table') as $table) gt_label_cells($table);
    return array('html' => gt_inner_html($body), 'images' => $images, 'raw' => $raw);
}

/** 그 안의 첫 링크의 주소. 없으면 빈 글자다. */
function gt_link_in($node)
{
    $link = $node->getElementsByTagName('a')->item(0);
    return $link ? $link->getAttribute('href') : '';
}

/**
 * 메뉴판, 매장, 부서, 일정처럼 한 줄이 자료 하나인 표를 줄마다 칸으로 읽는다. 표 머리와 빈 줄은 뺀다.
 *   text 글자(기울임 제외), note 기울임으로 적은 딱지, html 칸의 HTML, url 첫 링크, img 첫 사진(src, alt, width, height. 없으면 null)
 * html 말고는 모두 글자이므로 낼 때 gt_e() 를 거친다(사진은 gt_doc_image() 가 거친다). 사진이 든 표는 문서의 html 이 아니라 raw 를 준다.
 * 표 머리(thead)가 없으면 첫 줄도 자료로 읽는다.
 */
function gt_table_cells($html)
{
    $rows = array();
    foreach (gt_dom($html)->getElementsByTagName('tr') as $line) {
        if ($line->parentNode->nodeName === 'thead') continue;
        $cells = array();
        foreach ($line->childNodes as $cell) if (in_array($cell->nodeName, array('th', 'td'), true)) $cells[] = gt_cell_parts($cell);
        if (implode('', array_column($cells, 'text')).implode('', array_column($cells, 'note')) !== '') $rows[] = $cells;
    }
    return $rows;
}

function gt_cell_parts($cell)
{
    $parts = array('html' => gt_inner_html($cell), 'url' => gt_link_in($cell), 'img' => null, 'note' => '');
    if ($img = $cell->getElementsByTagName('img')->item(0)) {
        $parts['img'] = array('src' => $img->getAttribute('src'), 'alt' => $img->getAttribute('alt'), 'width' => (int) $img->getAttribute('width'), 'height' => (int) $img->getAttribute('height'));
    }
    if ($em = $cell->getElementsByTagName('em')->item(0)) {
        $parts['note'] = gt_one_line($em->textContent);
        $em->parentNode->removeChild($em);
    }
    return $parts + array('text' => gt_one_line($cell->textContent));
}

/** 줄의 칸 하나. 운영자가 칸을 빼먹어도 화면이 깨지지 않는다. */
function gt_table_cell($row, $order, $key = 'text')
{
    if (isset($row[$order])) return $row[$order][$key];
    return $key === 'img' ? null : '';
}

/** 편집기가 넣은 줄바꿈과 붙임 빈칸을 한 칸으로 줄인다. */
function gt_one_line($text)
{
    return trim(preg_replace('/[\s\x{00a0}]+/u', ' ', $text));
}

/** 표 머리가 있으면 칸마다 그 열의 이름을 단다. 휴대폰에서는 머리가 숨고 이 이름이 값 앞에 나온다. 합친 칸이 있으면 열을 셀 수 없어 그대로 둔다. */
function gt_label_cells($table)
{
    $head = $table->getElementsByTagName('thead')->item(0);
    if (!$head || preg_match('/<t[hd]\b[^>]*\s(?:col|row)span=/i', gt_inner_html($table))) return;
    $names = array();
    foreach ($table->getElementsByTagName('tr') as $line) {
        $order = 0;
        foreach ($line->childNodes as $cell) {
            if (!in_array($cell->nodeName, array('th', 'td'), true)) continue;
            if ($line->parentNode === $head) $names[$order] = trim($cell->textContent);
            elseif ($order > 0 && !empty($names[$order])) $cell->setAttribute('data-label', $names[$order]);
            $order++;
        }
    }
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
        .($doc['kicker'] !== '' && !gt_hides_kicker() ? '<p class="gt-kicker">'.gt_e($doc['kicker']).'</p>' : '')
        .'<h2 id="'.gt_e($id).'-title">'.$doc['title'].'</h2>'.$html.'</div></header>';
}

/** 본문의 첫 표를 줄마다 array(이름, 값) 으로 읽고, 표를 뺀 나머지 글을 함께 낸다. 칸이 하나뿐인 줄과 표 머리는 세지 않는다. */
function gt_table_rows($html)
{
    $dom = gt_dom($html);
    $table = $dom->getElementsByTagName('table')->item(0);
    if (!$table) return array(array(), $html);

    $rows = array();
    foreach ($table->getElementsByTagName('tr') as $line) {
        if ($line->parentNode->nodeName === 'thead') continue;
        $cells = array();
        foreach ($line->childNodes as $cell) if (in_array($cell->nodeName, array('th', 'td'), true)) $cells[] = gt_inner_html($cell);
        if (count($cells) > 1) $rows[] = $cells;
    }
    $table->parentNode->removeChild($table);
    return array($rows, gt_inner_html($dom->getElementsByTagName('body')->item(0)));
}

function gt_rows($rows, $class = '')
{
    if (!$rows) return '';
    $html = '<dl'.($class !== '' ? ' class="'.$class.'"' : '').'>';
    foreach ($rows as $row) $html .= '<div><dt>'.$row[0].'</dt><dd>'.$row[1].'</dd></div>';
    return $html.'</dl>';
}

/** 글의 앞부분을 글자만 낸다. 비밀글이면 빈 글자다. */
function gt_excerpt($post, $length)
{
    if (!empty($post['icon_secret']) || empty($post['wr_content'])) return '';
    $text = $post['wr_content'];
    if (!empty($post['wr_option']) && strpos($post['wr_option'], 'html') !== false) { // 문단끼리 붙지 않게 띄우고 태그를 지운다
        $text = html_entity_decode(strip_tags(str_replace('<', ' <', $text)), ENT_QUOTES, 'UTF-8');
    }
    return gt_e(cut_str(trim(preg_replace('/[\s\x{00a0}]+/u', ' ', $text)), $length));
}

/**
 * 누구나 글을 남길 문의 게시판(gt.config.php 의 contact_board). 연락처가 적힌 글이 드러나지 않도록,
 * 비밀글을 「무조건」 쓰고 손님도 쓸 수 있는 게시판만 낸다. 아니면 빈 글자다.
 */
function gt_contact_board()
{
    $table = gt_news_board('contact_board');
    if ($table === '') return '';
    $board = get_board_db($table, true);
    $group = get_group($board['gr_id'], true);
    // 지금 보는 사람이 아니라 손님을 기준으로 본다. 그래야 관리자도 설정이 틀린 것을 안다
    $is_open = max($board['bo_list_level'], $board['bo_read_level'], $board['bo_write_level']) <= 1 && $board['bo_use_cert'] === '' && empty($group['gr_use_access']);
    return $is_open && (int) $board['bo_use_secret'] === 2 ? $table : '';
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
        if (in_array($shape, array('news', 'cases'), true)) continue; // 게시판에서 온다
        $co = get_content_db($co_id);
        if (empty($co['co_id']) || gt_is_blank($co['co_content'])) $missing[] = $co_id;
    }
    return $missing;
}
