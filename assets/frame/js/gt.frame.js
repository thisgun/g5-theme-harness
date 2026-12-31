/* 머리(투명에서 불투명으로, 펼침 메뉴), 서랍과 검색 창, 맨 위로, 큰 배너, 상품 줄, 탭, 장바구니 개수의 동작 */
(function () {
  'use strict';

  var CLOSE_DELAY = 140;       // 메뉴와 패널 사이를 지날 때 닫히지 않게 기다리는 시간
  var HERO_INTERVAL = 5000;
  var DRAG_START = 6;          // 이만큼 움직여야 끌기로 본다. 그보다 작으면 누른 것이다
  var RELATED_GAP = 16; // 관련상품 사이의 간격. gt.inner.css 의 칸 폭도 이 값으로 셈한다
  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function all(selector, root) {
    return Array.prototype.slice.call((root || document).querySelectorAll(selector));
  }

  // 밝은 화면과 어두운 화면. 처음 정하는 일은 head 안의 스크립트(inc/theme.head.php)가 한다
  function setupMode() {
    var root = document.documentElement;
    var buttons = all('[data-gt-mode]');
    function show() {
      buttons.forEach(function (button) { button.setAttribute('aria-pressed', String(root.getAttribute('data-theme') === 'dark')); });
    }
    buttons.forEach(function (button) {
      button.addEventListener('click', function () {
        var mode = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
        root.setAttribute('data-theme', mode);
        try { localStorage.setItem('gt-mode', mode); } catch (error) { /* 저장을 막은 브라우저에서는 이 화면에서만 바뀐다 */ }
        show();
      });
    });
    show();
  }

  function setupHeader() {
    var header = document.querySelector('[data-gt-header]');
    var mark = document.querySelector('[data-gt-top]');
    var up = document.querySelector('[data-gt-up]');
    if (!header || !mark || !('IntersectionObserver' in window)) return;
    new IntersectionObserver(function (entries) {
      var away = !entries[entries.length - 1].isIntersecting;
      header.classList.toggle('is-stuck', away);
      if (up) up.hidden = !away;
    }).observe(mark);
    if (up) up.addEventListener('click', function () {
      window.scrollTo({ top: 0, behavior: reduced ? 'auto' : 'smooth' });
    });
  }

  function setupMenus() {
    var menus = all('[data-gt-menu]');

    function set(menu, open) {
      clearTimeout(menu.gtTimer);
      menu.classList.toggle('is-open', open);
      var button = menu.querySelector(':scope > button');
      if (button) button.setAttribute('aria-expanded', String(open));
      if (open) menus.forEach(function (other) { if (other !== menu) set(other, false); });
    }

    menus.forEach(function (menu) {
      var button = menu.querySelector(':scope > button');
      var byHover = false;
      menu.addEventListener('pointerenter', function (event) {
        if (event.pointerType !== 'mouse') return;
        byHover = !menu.classList.contains('is-open');
        set(menu, true);
      });
      menu.addEventListener('pointerleave', function (event) {
        if (event.pointerType !== 'mouse') return;
        clearTimeout(menu.gtTimer);
        menu.gtTimer = setTimeout(function () { set(menu, false); }, CLOSE_DELAY);
      });
      if (button) button.addEventListener('click', function () {
        // 마우스를 올려 막 열린 메뉴를 바로 누르면 닫히지 않고 열린 채로 둔다
        set(menu, byHover || !menu.classList.contains('is-open'));
        byHover = false;
      });
      else {
        menu.addEventListener('focusin', function (event) {
          if (event.target.matches(':focus-visible')) set(menu, true);
        });
        // 손가락에는 올려 두기가 없다. 첫 번째 누름은 하위 메뉴를 열고, 두 번째 누름이 링크로 간다
        var link = menu.querySelector(':scope > a');
        var touched = false;
        link.addEventListener('pointerdown', function (event) { touched = event.pointerType === 'touch'; });
        link.addEventListener('click', function (event) {
          if (touched && !menu.classList.contains('is-open')) {
            event.preventDefault();
            set(menu, true);
          }
          touched = false;
        });
      }
      menu.addEventListener('focusout', function (event) {
        if (event.relatedTarget && !menu.contains(event.relatedTarget)) set(menu, false);
      });
    });
    // 마우스로 연 메뉴는 초점이 밖에 있으므로 문서 전체에서 받는다
    document.addEventListener('keydown', function (event) {
      if (event.key !== 'Escape') return;
      menus.forEach(function (menu) {
        if (!menu.classList.contains('is-open')) return;
        if (menu.contains(document.activeElement)) menu.querySelector(':scope > button, :scope > a').focus();
        set(menu, false);
      });
    });
    document.addEventListener('pointerdown', function (event) {
      menus.forEach(function (menu) { if (!menu.contains(event.target)) set(menu, false); });
    });
  }

  function setupDialogs() {
    all('[data-gt-open]').forEach(function (button) {
      var dialog = document.getElementById(button.getAttribute('data-gt-open'));
      if (!dialog || !dialog.showModal) return;
      button.addEventListener('click', function () { dialog.showModal(); });
      dialog.addEventListener('click', function (event) {
        var box = dialog.getBoundingClientRect();
        var outside = event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom;
        // 키보드로 누른 단추는 좌표가 0 이라 바깥으로 보이므로, 창 자신을 눌렀을 때만 본다
        if (event.target === dialog && outside) dialog.close();
        // 이 화면 안으로 가는 링크(#구역)는 화면이 바뀌지 않으니 창을 닫아야 간 곳이 보인다
        if (event.target.closest('[data-gt-close], a[href*="#"]')) dialog.close();
      });
    });
  }

  function setupHero(hero) {
    var track = hero.querySelector('[data-gt-track]');
    var slides = all('.gt-hero__slide', track);
    var now = hero.querySelector('[data-gt-now]');
    var pause = hero.querySelector('[data-gt-pause]');
    if (slides.length < 2) return;
    var paused = reduced;
    var held = false;

    function index() { return Math.round(track.scrollLeft / track.clientWidth); }
    function go(next) {
      var to = (next + slides.length) % slides.length;
      track.scrollTo({ left: to * track.clientWidth, behavior: reduced ? 'auto' : 'smooth' });
    }
    function showPaused() {
      if (!pause) return;
      pause.setAttribute('aria-pressed', String(paused));
    }

    var bars = all('[data-gt-bar]', hero);
    track.addEventListener('scroll', function () {
      if (now) now.textContent = String(index() + 1);
      bars.forEach(function (bar, order) { bar.classList.toggle('is-on', order === index()); });
    }, { passive: true });
    hero.querySelector('[data-gt-prev]').addEventListener('click', function () { go(index() - 1); });
    hero.querySelector('[data-gt-next]').addEventListener('click', function () { go(index() + 1); });
    pause.addEventListener('click', function () { paused = !paused; showPaused(); });
    showPaused();

    hero.addEventListener('pointerenter', function () { held = true; });
    hero.addEventListener('pointerleave', function () { held = false; });
    setInterval(function () {
      // 마우스로 누른 단추에 남은 초점은 멈출 이유가 아니다. 키보드로 들어와 있을 때만 멈춘다
      if (paused || held || document.hidden || hero.querySelector(':focus-visible')) return;
      go(index() + 1);
    }, HERO_INTERVAL);
    setupDrag(track, function (from, distance) {
      var step = Math.abs(distance) > track.clientWidth * 0.12 ? (distance < 0 ? 1 : -1) : 0;
      go(Math.min(slides.length - 1, Math.max(0, Math.round(from / track.clientWidth) + step)));
    });
  }

  // 손가락은 브라우저의 스크롤이 맡고, 마우스만 직접 끈다. settle(처음 자리, 끈 거리)이 놓았을 때 멈출 곳으로 보낸다
  function setupDrag(track, settle) {
    var start = null;
    track.addEventListener('pointerdown', function (event) {
      if (event.pointerType !== 'mouse' || event.button !== 0) return;
      start = { x: event.clientX, left: track.scrollLeft, moved: false };
    });
    window.addEventListener('pointermove', function (event) {
      if (!start) return;
      var distance = event.clientX - start.x;
      if (!start.moved && Math.abs(distance) < DRAG_START) return;
      start.moved = true;
      track.classList.add('is-dragging');
      track.scrollLeft = start.left - distance;
    });
    window.addEventListener('pointerup', function (event) {
      if (!start) return;
      var drag = start;
      start = null;
      if (!drag.moved) return;
      settle(drag.left, event.clientX - drag.x);
      setTimeout(function () { track.classList.remove('is-dragging'); }, reduced ? 0 : 450);
    });
    // 브라우저가 그림 끌기를 시작하면 pointerup 이 오지 않는다
    track.addEventListener('dragstart', function (event) { event.preventDefault(); });
    window.addEventListener('pointercancel', function () {
      if (!start) return;
      start = null;
      track.classList.remove('is-dragging');
    });
    track.addEventListener('click', function (event) {
      if (track.classList.contains('is-dragging')) event.preventDefault();
    }, true);
  }

  // 더 갈 곳이 없는 쪽의 단추를 숨긴다. 누르던 단추가 사라지면 초점을 잃으므로 반대쪽으로 옮긴다
  function showWays(prev, next, atStart, atEnd) {
    var used = document.activeElement;
    prev.hidden = atStart;
    next.hidden = atEnd;
    if (used === next && atEnd && !atStart) prev.focus();
    if (used === prev && atStart && !atEnd) next.focus();
  }

  // 옆으로 미는 상품 줄
  function setupRail(rail) {
    var track = rail.querySelector('[data-gt-track]');
    var prev = rail.querySelector('[data-gt-prev]');
    var next = rail.querySelector('[data-gt-next]');
    if (!track || !track.children.length) return;

    function step() {
      var second = track.children[1];
      return second ? second.offsetLeft - track.children[0].offsetLeft : track.clientWidth;
    }
    function to(left) {
      track.scrollTo({ left: Math.round(left / step()) * step(), behavior: reduced ? 'auto' : 'smooth' });
    }
    function update() {
      showWays(prev, next, track.scrollLeft < 2, track.scrollLeft + track.clientWidth > track.scrollWidth - 2);
    }
    function page() { return Math.max(1, Math.floor(track.clientWidth / step())) * step(); }

    prev.addEventListener('click', function () { to(track.scrollLeft - page()); });
    next.addEventListener('click', function () { to(track.scrollLeft + page()); });
    track.addEventListener('scroll', update, { passive: true });
    window.addEventListener('resize', update);
    setupDrag(track, function () { to(track.scrollLeft); });
    update();
  }

  function setupTabs(list) {
    var tabs = all('[role="tab"]', list);
    function select(tab, focus) {
      tabs.forEach(function (other) {
        var on = other === tab;
        other.setAttribute('aria-selected', String(on));
        other.tabIndex = on ? 0 : -1;
        document.getElementById(other.getAttribute('aria-controls')).hidden = !on;
      });
      if (focus) tab.focus();
    }
    tabs.forEach(function (tab, index) {
      tab.addEventListener('click', function () { select(tab, false); });
      tab.addEventListener('keydown', function (event) {
        var to = { ArrowRight: index + 1, ArrowLeft: index - 1, Home: 0, End: tabs.length - 1 }[event.key];
        if (to === undefined) return;
        event.preventDefault();
        select(tabs[(to + tabs.length) % tabs.length], true);
      });
    });
  }

  // 목록의 「담기」는 코어의 스크립트가 맡고, 담은 뒤 장바구니 상자를 다시 불러온다. 그 답에 든 개수를 머리에도 옮긴다
  function setupCartCount() {
    var badge = document.querySelector('[data-gt-cart-count]');
    if (!badge || !window.jQuery) return;
    window.jQuery(document).ajaxSuccess(function (event, xhr, settings) {
      if (String(settings.url).indexOf('action=refresh_cart') === -1) return;
      var box = new DOMParser().parseFromString(xhr.responseText, 'text/html').querySelector('.cart-count');
      if (!box) return;
      var count = parseInt(box.textContent, 10) || 0;
      badge.textContent = String(count);
      badge.hidden = count < 1;
    });
  }

  // 옵션이 있는 상품의 「담기」 창: 열리면 첫 칸으로, 닫히면 누른 단추로 초점을 돌리고 Esc 로 닫는다
  function setupCartLayer() {
    if (!window.jQuery || !document.querySelector('.gt-card .btn_cart')) return;
    var opener = null;
    function layer() { return document.querySelector('.gt-card .sct_cartop'); }
    document.addEventListener('click', function (event) {
      var button = event.target.closest('.gt-card .btn_cart');
      if (button) opener = button;
      if (event.target.closest('.cartopt_close_btn') && opener) setTimeout(function () { opener.focus(); }, 0);
    });
    window.jQuery(document).ajaxSuccess(function (event, xhr, settings) {
      if (String(settings.data).indexOf('action=get_item_option') === -1) return;
      var first = layer() && layer().querySelector('select');
      if (first) first.focus();
    });
    document.addEventListener('keydown', function (event) {
      var close = event.key === 'Escape' && layer() && layer().querySelector('.cartopt_close_btn');
      if (close) close.click();
    });
  }

  // 운영자가 쓴 표의 짧은 칸은 낱말을 지킨다(gt.inner.css, gt.site.css). 긴 주소가 든 표는 그러면 화면 밖으로 나가므로,
  // 아무 데서나 끊었을 때보다 넓어지는 표만 골라 끊는다
  function setupWrittenTables() {
    var tables = all('#bo_v_con table, #ctt_con table, .gt-main--home table');
    if (!tables.length) return;
    function widths(tight) {
      tables.forEach(function (table) { table.classList.toggle('gt-tight', tight); });
      return tables.map(function (table) { return table.offsetWidth; });
    }
    var measured = 0;
    function fit() {
      if (measured === window.innerWidth) return; // 휴대폰은 주소창이 접힐 때도 resize 를 보낸다
      measured = window.innerWidth;
      var tight = widths(true);
      var loose = widths(false);
      tables.forEach(function (table, n) { table.classList.toggle('gt-tight', loose[n] > tight[n] + 1); });
    }
    fit();
    window.addEventListener('resize', fit);
  }

  function won(text) { return Number(text.replace(/\D/g, '')); }

  // 코어의 목록 스킨은 정가와 판매가가 같아도 정가에 줄을 그어 할인처럼 보인다. 싸지 않은 상품의 정가는 뺀다
  function dropFalseDiscounts() {
    all('.sct_cost .sct_dict').forEach(function (before) {
      var listed = won(before.textContent);
      var now = won(before.parentNode.textContent.replace(before.textContent, ''));
      if (now && now >= listed) before.remove();
    });
  }

  // 상품 상세의 값: 싸졌으면 몇 퍼센트인지 적고, 싸지 않으면 정가 줄을 뺀다. 홈의 카드(main.gt.skin.php)처럼 내림한다
  function setupItemPrice() {
    var row = document.querySelector('.sit_ov_tbl .tr_price');
    var before = row && row.previousElementSibling;
    var strong = row && row.querySelector('strong');
    if (!before || !strong) return;
    var listed = won(before.querySelector('td').textContent);
    var price = document.getElementById('it_price');
    var now = price ? Number(price.value) : won(strong.textContent);
    if (now >= listed) { before.remove(); return; }
    var percent = Math.floor((listed - now) / listed * 100);
    if (!(now > 0) || percent < 1) return;
    var off = document.createElement('span');
    off.className = 'gt-off';
    off.innerHTML = '<span class="sound_only">할인율 </span>';
    off.append(percent + '%');
    strong.before(off, ' ');
  }

  // 상품 상세의 작은 사진: 코어는 70px 짜리를 주므로 이미 받은 큰 사진으로 바꾸고, 지금 보이는 사진을 표시한다
  function setupItemPictures() {
    var list = document.getElementById('sit_pvi_thumb');
    var small = all('.img_thumb', list || document.createElement('ul'));
    var big = all('#sit_pvi_big > a:not(#popup_item_image)');
    var pairs = small.map(function (link, n) { return [link.querySelector('img'), big[n] && big[n].querySelector('img')]; });
    if (!pairs.length || small.length !== big.length || !pairs.every(function (pair) { return pair[0] && pair[1]; })) return;
    pairs.forEach(function (pair) { pair[0].src = pair[1].src; });
    list.classList.add('is-sharp');
    function mark() {
      small.forEach(function (link, n) {
        var on = big[n].classList.contains('visible');
        link.classList.toggle('is-on', on);
        if (on) link.setAttribute('aria-current', 'true'); else link.removeAttribute('aria-current');
      });
    }
    var watcher = new MutationObserver(mark);
    big.forEach(function (link) { watcher.observe(link, { attributes: true, attributeFilter: ['class'] }); });
    mark();
  }

  // 기본 스킨은 관련 상품이 설명보다 먼저 나와, 사려는 상품을 다 읽기 전에 다른 상품이 끼어든다
  function setupItemOrder() {
    var info = document.getElementById('sit_info');
    var related = document.getElementById('sit_rel');
    if (info && related) info.after(related);
  }

  // 관련상품을 코어에 든 Swiper 로 넘긴다. 스킨은 같은 목록을 bxSlider 로 복제해 붙이므로 그보다 먼저 이름을 바꿔 걸리지 않게 한다.
  // Swiper 가 없는 옛 판에서는 손대지 않는다. 그때는 gt.inner.css 가 옆으로 미는 줄로 보여 준다
  function setupRelated() {
    var track = document.querySelector('#sit_rel .scr_10');
    if (!track || !window.Swiper || track.closest('.bx-viewport')) return;
    var box = document.createElement('div');
    box.className = 'gt-related swiper-container';
    track.before(box);
    box.append(track);
    track.className = 'swiper-wrapper';
    [].forEach.call(track.children, function (item) { item.classList.add('swiper-slide'); });
    function button(name, label, path) {
      var made = document.createElement('button');
      made.type = 'button';
      made.className = 'gt-round gt-related__' + name;
      made.innerHTML = '<svg class="gt-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' + path + '"/></svg><span class="gt-sr">' + label + '</span>';
      return made;
    }
    var prev = button('prev', '이전 상품', 'M15 5l-7 7 7 7');
    var next = button('next', '다음 상품', 'M9 5l7 7-7 7');
    var bar = document.createElement('div');
    bar.className = 'gt-related__bar';
    bar.append(prev, next);
    box.append(bar);
    var picture = track.querySelector('img');
    if (picture && picture.getAttribute('height') > 0) box.style.setProperty('--shot', picture.getAttribute('width') / picture.getAttribute('height'));

    // Swiper 는 칸 폭을 정수로 올려 더해, 다 들어가는 줄도 칸마다 1px 까지 넘친 것으로 본다. 그만큼은 갈 곳이 없는 것이다
    function update() {
      var fits = this.minTranslate() - this.maxTranslate() <= track.children.length;
      showWays(prev, next, fits || this.isBeginning, fits || this.isEnd);
    }
    // 4.0.7 의 preventClicks 는 1px 만 움직여도 링크를 막는다. 끌었는지는 아래에서 다른 줄과 같은 기준으로 가른다
    var swiper = new window.Swiper(box, {
      slidesPerView: 'auto', spaceBetween: RELATED_GAP, speed: reduced ? 0 : 400, grabCursor: true,
      threshold: DRAG_START, preventClicks: false, preventClicksPropagation: false,
      on: { progress: update, resize: update }
    });
    var from = null;
    var dragged = false;
    track.addEventListener('pointerdown', function (event) { from = event.clientX; dragged = false; });
    window.addEventListener('pointermove', function (event) { if (from !== null && Math.abs(event.clientX - from) >= DRAG_START) dragged = true; });
    window.addEventListener('pointerup', function () { from = null; });
    track.addEventListener('dragstart', function (event) { event.preventDefault(); });
    track.addEventListener('click', function (event) { if (dragged && event.detail) event.preventDefault(); }, true); // Enter 로 누른 것은 detail 이 0 이다
    function page() { return Math.max(1, Math.floor((swiper.width + RELATED_GAP) / (swiper.slidesSizesGrid[0] + RELATED_GAP))); }
    prev.addEventListener('click', function () { swiper.slideTo(Math.max(0, swiper.activeIndex - page())); });
    next.addEventListener('click', function () { swiper.slideTo(Math.min(track.children.length - 1, swiper.activeIndex + page())); });
    // 키보드로 화면 밖의 상품에 닿으면 브라우저가 상자를 직접 밀어 자리가 어긋난다. 그 상품까지 넘기고 상자는 되돌린다
    track.addEventListener('focusin', function (event) {
      if (!event.target.matches(':focus-visible')) return;
      box.scrollLeft = 0;
      var item = event.target.closest('.swiper-slide');
      var place = item.getBoundingClientRect();
      var seen = box.getBoundingClientRect();
      if (place.left < seen.left - 2 || place.right > seen.right + 2) swiper.slideTo([].indexOf.call(track.children, item));
    });
    update.call(swiper);
  }

  function start() {
    setupMode();
    setupWrittenTables();
    dropFalseDiscounts();
    setupItemPrice();
    setupItemPictures();
    setupItemOrder();
    setupRelated();
    setupHeader();
    setupMenus();
    setupDialogs();
    setupCartCount();
    setupCartLayer();
    all('[data-gt-hero]').forEach(setupHero);
    all('[data-gt-rail]').forEach(setupRail);
    all('[data-gt-tabs]').forEach(setupTabs);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, { once: true });
  else start();
})();
