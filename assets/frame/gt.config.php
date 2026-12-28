<?php
if (!defined('_GNUBOARD_')) exit; // 개별 페이지 접근 불가

/*
 * 이 테마의 틀 설정. 색과 글꼴은 css/gt.tokens.css 에서 바꾼다.
 */
$gt_config = array(
    // 쇼핑몰을 쓰는 사이트인가. 병원·회사·단체처럼 팔지 않는 사이트는 false 로 둔다.
    // 영카트가 설치돼 있어도 장바구니와 상품 메뉴가 나오지 않고, /shop/ 은 첫 화면으로 간다.
    'use_shop' => true,

    // 로고: 'text' 는 사이트 이름을 글자로, 'image' 는 아래 주소의 그림으로 낸다.
    'logo_type'  => 'text',
    'logo_text'  => '',   // 비우면 환경설정의 홈페이지 제목
    'logo_light' => '',   // 밝은 바탕 위의 로고 그림 주소
    'logo_dark'  => '',   // 히어로 위의 로고 그림 주소. 비우면 logo_light

    // 머리 위 안내 띠. 비우면 쇼핑몰의 첫 번째 혜택(쿠폰, 가입 포인트, 배송비)을 대신 낸다.
    'notice_text' => '',
    'notice_url'  => '',

    // 쇼핑몰 홈의 구역 제목과 설명. 이름을 비우면 상품 유형의 이름을 쓴다.
    // 설명에는 상품을 고른 기준만 적는다. 고르는 순서는 inc/home/ 의 구역 파일이 정한다.
    'home' => array(
        'best'    => array('name' => '후기가 많은 베스트', 'text' => '인기상품을 후기가 많은 순서로 모았어요.'),
        'sale'    => array('name' => '지금 할인 폭이 큰 상품', 'text' => '할인상품 가운데 정가보다 많이 내린 순서예요.'),
        'new'     => array('name' => '새로 들어왔어요', 'text' => '최신상품을 먼저 만나 보세요.'),
        'picks'   => array('name' => '골라 둔 상품', 'text' => ''),
        'reviews' => array('name' => '써 본 사람들의 후기', 'text' => '최근에 올라온 후기예요.'),
        'news'    => array('name' => '새 소식', 'text' => ''), // 쇼핑몰이 아닌 첫 화면의 news 구역
        'cases'   => array('name' => '사례', 'text' => ''), // 쇼핑몰이 아닌 첫 화면의 cases 구역. 예) 납품 사례
        'talk'       => array('name' => '커뮤니티 이야기', 'text' => ''), // 아래 넷은 커뮤니티와 쇼핑몰을 함께 쓰는 사이트의 구역
        'best_posts' => array('name' => '많이 본 글', 'text' => ''),
        'faq'        => array('name' => '자주 묻는 질문', 'text' => ''),
        'items'      => array('name' => '쇼핑몰 새 상품', 'text' => ''),
    ),

    // 커뮤니티와 쇼핑몰을 함께 쓰는 사이트: 맨 위에 두 곳을 오가는 띠를 낸다. 비우면 나오지 않는다.
    // 예) array('community' => '커뮤니티', 'shop' => '쇼핑몰')
    'services' => array(),

    // 커뮤니티 홈의 구역과 순서: '게시판 아이디' => '모양'. 비우면 게시판마다 최신 글을 낸다.
    // 모양: list 최신 글, photo 사진 격자, best 많이 본 글, faq 자주 묻는 질문, items 쇼핑몰 새 상품. 모양 이름은 inc/feed/ 의 파일 이름이다.
    // 화면 폭을 다 쓰는 구역은 wide_ 로 시작하는 파일로 만든다. 하나라도 있으면 첫 화면에는 오른쪽 칸(aside)이 나오지 않는다.
    // best, faq, items 는 게시판이 아니므로 앞에는 모양과 같은 이름을 적는다. list 와 best, faq 는 반 줄, photo 와 items 는 한 줄을 쓴다.
    // 예) array('best' => 'best', 'notice' => 'list', 'free' => 'list', 'faq' => 'faq', 'gallery' => 'photo', 'items' => 'items')
    'feed' => array(),

    // 커뮤니티 화면의 오른쪽 칸: login 로그인, comments 최근 댓글, popular 인기 검색어, poll 설문조사, visit 접속자. 비우면 칸이 없다.
    'aside' => array(),

    // 쇼핑몰 홈의 talk 구역에 새 글을 보여 줄 게시판(셋까지). 위의 services 를 켜야 나온다
    'talk_boards' => array(),

    // 밝은 화면과 어두운 화면을 바꾸는 단추. 처음에는 보는 사람의 기기 설정을 따른다. 색은 css/gt.tokens.css 의 data-theme="dark" 에서 정한다.
    'color_mode' => false,

    // 쇼핑몰이 아닌 첫 화면의 구역과 순서: '내용관리 문서의 아이디' => '모양'. 비우면 게시판마다 최신 글을 낸다.
    // 모양: hero 큰 그림, hours 시간표와 오늘 상태, list 항목, steps 순서, people 사람, news 새 글, contact 문의, place 오시는 길, page 글과 사진,
    //       compare 나란히 견주는 제품, facts 숫자와 연혁, certs 인증서, cases 사례.
    // 모양 이름은 inc/site/ 의 파일 이름이다. 게시판에서 오는 news 와 cases 말고는 문서가 없으면 그 구역이 빠진다.
    // 예) array('hero' => 'hero', 'hours' => 'hours', 'service' => 'list', 'news' => 'news', 'contact' => 'contact', 'location' => 'place')
    'sections' => array(),
    'hours_words' => array('open' => '영업', 'closed' => '휴무'), // 오늘 상태에 쓰는 말. 병원은 진료, 휴진

    'hide_kicker' => false, // 문서의 제목을 구역 제목 위의 작은 글로 내지 않으려면 true. 큰 그림의 작은 글은 남는다

    // contact 구역의 단추가 갈 게시판. 비우면 1:1 문의로 가는데, 1:1 문의는 회원만 쓴다. 손님의 문의를 받으려면 여기에 적는다.
    // 비밀글 사용이 「무조건」이고 손님도 쓸 수 있는 게시판만 받는다. 아니면 1:1 문의로 간다.
    'contact_board' => '',

    // 사이트에서 가장 바라는 행동(예약, 상담 신청). 이름을 적으면 머리와 큰 그림에 단추가, 휴대폰 아래에 전화와 단추가 붙는다.
    // 주소가 # 으로 시작하면 첫 화면의 그 구역으로 간다. 예) 'name' => '예약하기', 'url' => '#contact'
    'action' => array('name' => '', 'url' => ''),

    // 꼬리와 news 구역에 새 글을 보여 줄 게시판. 비우면 나오지 않는다.
    'news_board' => 'notice',
    'photo_board' => '', // news 구역에 작은 사진과 함께, cases 구역에 크게 보여 줄 게시판
    'footer_pages' => array(), // 꼬리의 약관 옆에 더할 내용관리 문서의 아이디. 문서가 있을 때만 나온다

    // 회사 정보: 쇼핑몰을 쓰면 쇼핑몰 설정의 사업자 정보가 먼저다. 쇼핑몰이 없는 사이트만 여기에 적는다.
    'company' => array(
        // '상호' => '', '대표' => '', '주소' => '', '사업자등록번호' => '', '전화' => '',
    ),
    'service_hours' => '',  // 고객센터 시간. 예) 평일 10:00 - 17:00
);
