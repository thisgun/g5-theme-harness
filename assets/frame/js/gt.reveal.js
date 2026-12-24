/*
 * 스크롤 등장 연출. 화면에 들어온 요소를 아래에서 떠오르게 한다. 내릴 때도 올릴 때도 들어올 때마다 다시 재생한다.
 *
 * - PHP 파일에는 클래스만 단다. gt-reveal 은 그 요소가, gt-reveal-group 은 그 요소의 자식들이 저마다 등장한다.
 * - 준비되면 문서 뿌리에 data-reveal-ready 를 단다. css/gt.motion.css 는 이 속성이 있을 때만 요소를 숨기므로,
 *   스크립트가 돌지 않거나 움직임을 줄인 환경에서는 내용이 처음부터 보인다.
 */
(function () {
  'use strict';

  var TARGETS = '.gt-reveal, .gt-reveal-group > *';
  var SHOWN = 'data-revealed';
  var LAST_STEP = 6;
  // 화면 끝의 이만큼은 아직 들어오지 않은 것으로 본다. 아래쪽은 떠오르는 거리의 한도(gt.motion.css 의 40px)와 같아야
  // 막 들어온 요소가 켜졌다 꺼졌다를 되풀이하지 않는다. 위쪽은 따라다니는 머리의 가장 낮은 높이보다 작게 둔다.
  var TOP_INSET = 56;
  var BOTTOM_INSET = 40;

  if (!('IntersectionObserver' in window) || !('MutationObserver' in window)) return;
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  function targets() {
    return Array.prototype.slice.call(document.querySelectorAll(TARGETS));
  }

  // 문서의 맨 위나 맨 아래에 붙어, 끝까지 스크롤해도 여유를 넘지 못하는 요소인지
  function isStuckAtPageEdge(rect) {
    return rect.bottom + window.scrollY <= TOP_INSET
      || rect.top + window.scrollY >= document.documentElement.scrollHeight - BOTTOM_INSET;
  }

  // 함께 들어온 형제끼리 차례를 매겨 띄운다
  function reveal(elements) {
    var steps = new Map();
    elements.forEach(function (element) {
      if (element.hasAttribute(SHOWN)) return;
      var step = steps.get(element.parentElement) || 0;
      steps.set(element.parentElement, step + 1);
      element.setAttribute(SHOWN, String(Math.min(step, LAST_STEP)));
    });
  }

  function start() {
    // 켜는 선과 끄는 선을 달리 둔다. 조금이라도 보이는 요소는 끄지 않아 끝에 걸쳐도 깜빡이지 않는다
    var leaving = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) entry.target.removeAttribute(SHOWN);
      });
      reveal(entries.filter(function (entry) {
        return entry.isIntersecting && isStuckAtPageEdge(entry.boundingClientRect);
      }).map(function (entry) { return entry.target; }));
    });
    var entering = new IntersectionObserver(function (entries) {
      reveal(entries.filter(function (entry) { return entry.isIntersecting; }).map(function (entry) { return entry.target; }));
    }, { rootMargin: '-' + TOP_INSET + 'px 0px -' + BOTTOM_INSET + 'px 0px' });

    var watched = new WeakSet();
    function watch() {
      targets().forEach(function (element) {
        if (watched.has(element)) return;
        watched.add(element);
        leaving.observe(element);
        entering.observe(element);
      });
    }

    // 이미 화면에 보이던 것은 숨기지 않는다. 보이다가 사라졌다 다시 뜨면 깜빡임이다
    targets().forEach(function (element) {
      var rect = element.getBoundingClientRect();
      if (rect.bottom > 0 && rect.top < window.innerHeight) element.setAttribute(SHOWN, 'instant');
    });
    document.documentElement.setAttribute('data-reveal-ready', '');
    watch();

    // 늦게 불러와 끼워 넣는 요소도 지켜본다. 한 프레임에 한 번만 훑는다
    var scheduled = false;
    new MutationObserver(function () {
      if (scheduled) return;
      scheduled = true;
      requestAnimationFrame(function () { scheduled = false; watch(); });
    }).observe(document.body, { childList: true, subtree: true });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, { once: true });
  else start();
})();
