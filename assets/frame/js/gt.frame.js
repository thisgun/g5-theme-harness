/* 머리(투명에서 불투명으로, 펼침 메뉴), 서랍과 검색 창, 맨 위로, 큰 배너의 동작 */
(function () {
  'use strict';

  var CLOSE_DELAY = 140;       // 메뉴와 패널 사이를 지날 때 닫히지 않게 기다리는 시간
  var HERO_INTERVAL = 5000;
  var DRAG_START = 6;          // 이만큼 움직여야 끌기로 본다. 그보다 작으면 누른 것이다
  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function all(selector, root) {
    return Array.prototype.slice.call((root || document).querySelectorAll(selector));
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
      menu.addEventListener('keydown', function (event) {
        if (event.key !== 'Escape' || !menu.classList.contains('is-open')) return;
        (menu.querySelector(':scope > button, :scope > a')).focus();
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
        if (event.target.closest('[data-gt-close]')) dialog.close();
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

    track.addEventListener('scroll', function () { if (now) now.textContent = String(index() + 1); }, { passive: true });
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
    window.addEventListener('resize', function () { track.scrollLeft = index() * track.clientWidth; });

    // 손가락은 브라우저의 스크롤이 맡고, 마우스만 직접 끈다
    var start = null;
    track.addEventListener('pointerdown', function (event) {
      if (event.pointerType !== 'mouse' || event.button !== 0) return;
      start = { x: event.clientX, left: track.scrollLeft, slide: index(), moved: false };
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
      var distance = event.clientX - drag.x;
      var step = Math.abs(distance) > track.clientWidth * 0.12 ? (distance < 0 ? 1 : -1) : 0;
      go(Math.min(slides.length - 1, Math.max(0, drag.slide + step)));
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

  function start() {
    setupHeader();
    setupMenus();
    setupDialogs();
    all('[data-gt-hero]').forEach(setupHero);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, { once: true });
  else start();
})();
