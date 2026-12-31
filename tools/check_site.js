// 한 화면을 재는 함수. check_site.py 가 브라우저 안에서 부른다. 읽기만 한다. 알릴 때 읽기 쉽게 종류마다 몇 개만 내고, all 이면 모두 낸다
all => {
  const view = document.documentElement.clientWidth;
  const name = e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + [...e.classList].slice(0, 2).map(c => '.' + c).join('');
  // 화면 읽기 프로그램에만 들려주려고 1px 로 접거나 잘라 낸 글. 화면에는 없다
  const folded = new Map();
  const tucked = e => {
    if (!e || e === document.body) return false;
    if (!folded.has(e)) {
      const s = getComputedStyle(e), r = e.getBoundingClientRect();
      folded.set(e, s.clipPath === 'inset(50%)' || (s.overflowX !== 'visible' && s.position === 'absolute' && r.width <= 1 && r.height <= 1) || tucked(e.parentElement));
    }
    return folded.get(e);
  };
  // checkVisibility: 닫힌 <details> 의 내용은 크기가 있어도 화면에 없다
  const shown = e => { if (!e.checkVisibility()) return false; if (tucked(e)) return false; const s = getComputedStyle(e), r = e.getBoundingClientRect(); return s.visibility !== 'hidden' && s.display !== 'none' && r.width > 1 && r.height > 1; };
  const clipped = e => { for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) { if (getComputedStyle(p).overflowX !== 'visible') return true; } return false; };
  const wide = [...document.body.querySelectorAll('*')].filter(e => shown(e) && e.getBoundingClientRect().right > view + 1 && !clipped(e));
  const outer = wide.filter(e => !wide.includes(e.parentElement));
  const fonts = new Map();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    const e = n.parentElement;
    if (!n.textContent.trim() || !shown(e) || /^(SCRIPT|STYLE|NOSCRIPT)$/.test(e.tagName)) continue;
    const first = getComputedStyle(e).fontFamily.split(',')[0].replace(/["']/g, '').trim();
    if (!/^(pretendard|fontawesome)/i.test(first) && !fonts.has(first)) fonts.set(first, name(e));
  }
  // 글이 한두 글자씩 끊겨 세로로 눌린 자리
  const squeezed = [...document.body.querySelectorAll('td, th, li, a, p, span, strong, h1, h2, h3, h4')].filter(e => {
    const text = [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent.trim()).join('');
    if (text.length < 4 || !shown(e)) return false;
    const range = document.createRange(); range.selectNodeContents(e);
    const tops = new Set([...range.getClientRects()].filter(r => r.width > 1).map(r => Math.round(r.top / 4)));
    const s = getComputedStyle(e);
    const room = e.getBoundingClientRect().width - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight);
    let box = e.closest('td, th, li, div'); while (box && !box.clientWidth) box = box.parentElement; // 줄 안에 이어지는 요소(display: inline)는 폭이 0 으로 읽힌다
    const cell = Math.min(room, (box ?? document.body).clientWidth);
    return tops.size >= 3 && cell < 56 || tops.size >= 5 && cell < 80;
  });
  // 바탕색과 거의 같은 글자색. 바탕을 확실히 아는 글자만 잰다(사진 위와 떠 있는 요소는 건너뛴다)
  // color-mix() 나 oklch() 로 만든 색은 계산값도 rgb() 가 아니므로, 한 점을 칠해 보고 읽는다
  const pen = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d', { willReadFrequently: true });
  const painted = new Map();
  const paint = text => {
    if (!painted.has(text)) { pen.clearRect(0, 0, 1, 1); pen.fillStyle = text; pen.fillRect(0, 0, 1, 1); const d = pen.getImageData(0, 0, 1, 1).data; painted.set(text, [d[0], d[1], d[2], d[3] / 255]); }
    return painted.get(text);
  };
  const rgb = text => { if (!/^rgba?\(/.test(text)) return CSS.supports('color', text) ? paint(text) : null; const v = text.match(/[\d.]+/g).map(Number); return [v[0], v[1], v[2], v[3] ?? 1]; };
  const light = c => { const [r, g, b] = c.map(v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b; };
  const media = [...document.querySelectorAll('img, video, canvas, iframe')].filter(shown).map(e => e.getBoundingClientRect());
  const backdrop = e => {
    for (let p = e; p; p = p.parentElement) {
      const s = getComputedStyle(p), c = rgb(s.backgroundColor);
      if (s.backgroundImage !== 'none' || s.opacity !== '1' || !c || (c[3] > 0 && c[3] < 1)) return null;
      if (c[3] === 1) return c;
      if (/absolute|fixed|sticky/.test(s.position)) return null;
    }
    return [255, 255, 255, 1];
  };
  const contrast = new Map();
  for (const e of document.body.querySelectorAll('*')) {
    if (!shown(e) || /^(SCRIPT|STYLE|NOSCRIPT|OPTION)$/.test(e.tagName) || e.closest('svg, :disabled')) continue;
    if (![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
    const box = e.getBoundingClientRect(), ink = rgb(getComputedStyle(e).color), back = backdrop(e);
    if (!ink || !back || media.some(m => m.left < box.right && m.right > box.left && m.top < box.bottom && m.bottom > box.top)) continue;
    const [a, b] = [light(ink.slice(0, 3).map((v, i) => v * ink[3] + back[i] * (1 - ink[3]))), light(back.slice(0, 3))];
    contrast.set(e, (Math.max(a, b) + .05) / (Math.min(a, b) + .05));
  }
  // 본문의 글이 어떤 색 위에 몇 글자씩 놓였나. 바탕을 모르는 글(사진 위, 떠 있는 것)과 상자 안에서 스크롤되는 약관은 세지 않는다
  const grounded = new Map();
  for (const e of (document.querySelector('#container') || document.body).querySelectorAll('*')) {
    if (/^(SCRIPT|STYLE|NOSCRIPT|OPTION|TEXTAREA)$/.test(e.tagName) || e.closest('svg, dialog')) continue;
    const count = [...e.childNodes].reduce((sum, n) => sum + (n.nodeType === 3 ? n.textContent.trim().length : 0), 0);
    const back = count && shown(e) && backdrop(e);
    if (back) grounded.set(back.slice(0, 3).join(), (grounded.get(back.slice(0, 3).join()) || 0) + count);
  }
  // 코어의 wrest.js 는 모든 폼의 onsubmit 을 가로채 required 칸이 비면 알림 창을 띄운다. 제 안내를 쓰는 폼(novalidate)에서는 두 번 알리게 된다.
  // 전화번호(tel)나 체크박스처럼 wrest.js 가 보지 않는 칸은 세지 않는다
  const watched = e => /^(text|hidden|file|password|select-one|textarea)$/.test(e.type) && e.matches('[required], .required');
  const twice = [...document.querySelectorAll('form[novalidate]')].filter(f => f.onsubmit?.name === 'wrestSubmit' && [...f.elements].some(watched));
  const between = (low, high) => [...contrast].filter(([, ratio]) => ratio >= low && ratio < high);
  const lettered = e => [...e.childNodes].some(n => n.nodeType === 3 && /[\p{L}\p{N}]/u.test(n.textContent)); // 별점의 ★ 같은 모양은 글이 아니다
  // 폭과 높이를 따로 못박아 찌그러진 사진. 잘라서 맞춘 것(object-fit)은 괜찮다
  // SVG 는 상자가 달라도 스스로 비율을 지켜 그려지므로 뺀다
  const stretched = [...document.images].filter(i => {
    const s = getComputedStyle(i);
    if (!shown(i) || !i.naturalWidth || !i.naturalHeight || s.objectFit !== 'fill' || /^data:image\/svg|\.svg([?#]|$)/i.test(i.currentSrc)) return false;
    const [w, h] = [i.clientWidth - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight), i.clientHeight - parseFloat(s.paddingTop) - parseFloat(s.paddingBottom)];
    return Math.min(w, h) >= 24 && Math.abs(Math.log((w / h) / (i.naturalWidth / i.naturalHeight))) > Math.log(1.15);
  });
  // 화면에 실제로 칠해지는 글줄과 그림. 잘려서 보이지 않는 부분은 뺀다
  const paints = c => { const v = rgb(c); return !!v && v[3] > 0; };
  const boxed = s => paints(s.backgroundColor) || s.backgroundImage !== 'none' || ['Top', 'Bottom'].some(d => parseFloat(s['border' + d + 'Width']) > 0 && paints(s['border' + d + 'Color']));
  const seenPart = (e, r) => {
    let [left, top, right, bottom] = [r.left, r.top, r.right, r.bottom];
    for (let p = e; p && p !== document.body; p = p.parentElement) {
      const s = getComputedStyle(p);
      if (s.opacity === '0' || s.position === 'fixed' || p.tagName === 'DIALOG' || s.clip !== 'auto' || s.clipPath !== 'none') return null;
      if (s.overflowX === 'visible' && s.overflowY === 'visible') continue;
      const box = p.getBoundingClientRect();
      if (s.overflowX !== 'visible') [left, right] = [Math.max(left, box.left), Math.min(right, box.right)];
      if (s.overflowY !== 'visible') [top, bottom] = [Math.max(top, box.top), Math.min(bottom, box.bottom)];
    }
    return right - left > 2 && bottom - top > 2 ? { left, top, right, bottom } : null;
  };
  const lines = [];
  const words = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = words.nextNode(); n; n = words.nextNode()) {
    const e = n.parentElement;
    if (!n.textContent.trim() || !shown(e) || /^(SCRIPT|STYLE|NOSCRIPT|OPTION|TEXTAREA)$/.test(e.tagName)) continue;
    const range = document.createRange(); range.selectNodeContents(n);
    for (const r of range.getClientRects()) {
      const part = r.width > 2 && r.height > 2 && seenPart(e, r);
      if (part) lines.push({ e, text: n.textContent.trim(), ...part });
    }
  }
  const quote = l => name(l.e) + ' 「' + l.text.slice(0, 12) + '」';

  // 글 위에 다른 글이 겹친 자리. 글자의 위아래 여백은 빼고 재고, 위에 놓인 쪽의 상자가 아래 글줄을 통째로 가리면 덮은 것이지 겹친 것이 아니다
  const covers = (e, common, under) => {
    for (let p = e; p && p !== common; p = p.parentElement) {
      const s = getComputedStyle(p), c = rgb(s.backgroundColor), box = p.getBoundingClientRect();
      if (((c && c[3] >= .5) || s.backgroundImage !== 'none') && box.left <= under.left + 2 && box.right >= under.right - 2 && box.top <= under.top + 2 && box.bottom >= under.bottom - 2) return true;
    }
    return false;
  };
  const layer = (e, common) => { for (let p = e, z = 0; ; p = p.parentElement) { if (!p || p === common) return z; const s = getComputedStyle(p); if (s.position !== 'static') z = parseInt(s.zIndex) || z || .5; } };
  const above = (a, b, common) => { const d = layer(a, common) - layer(b, common); return d ? d > 0 : !!(b.compareDocumentPosition(a) & Node.DOCUMENT_POSITION_FOLLOWING); };
  const cores = lines.map(l => { const cut = (l.bottom - l.top) * .2; return { ...l, top: l.top + cut, bottom: l.bottom - cut }; }).sort((a, b) => a.top - b.top);
  const overlap = new Map();
  cores.forEach((a, i) => {
    for (let k = i + 1; k < cores.length && cores[k].top < a.bottom; k++) {
      const b = cores[k];
      if (a.e.contains(b.e) || b.e.contains(a.e)) continue;
      const w = Math.min(a.right, b.right) - Math.max(a.left, b.left), h = Math.min(a.bottom, b.bottom) - b.top;
      const smaller = Math.min((a.right - a.left) * (a.bottom - a.top), (b.right - b.left) * (b.bottom - b.top));
      if (w < 4 || h < 3 || w * h < smaller * .2) continue;
      let common = a.e; while (!common.contains(b.e)) common = common.parentElement;
      const key = name(a.e) + name(b.e);
      const [top, under] = above(a.e, b.e, common) ? [a, b] : [b, a];
      if (!overlap.has(key) && !covers(top.e, common, under)) overlap.set(key, quote(a) + ' ↔ ' + quote(b));
    }
  });

  // 단추나 사진이 글줄의 한쪽만 가린 자리. 통째로 덮은 것은 일부러 띄운 창이고, 스크롤을 따라오는 머리는 원래 글 위를 지나간다
  const follows = e => { for (let p = e; p; p = p.parentElement) if (/fixed|sticky/.test(getComputedStyle(p).position)) return true; return false; };
  const blocks = [...document.body.querySelectorAll('*')].filter(e => {
    if (!shown(e) || e.closest('svg')) return false;
    const s = getComputedStyle(e), c = rgb(s.backgroundColor);
    const lined = ['Left', 'Top', 'Bottom'].every(d => parseFloat(s['border' + d + 'Width']) > 0 && paints(s['border' + d + 'Color'])); // 테두리만 있는 단추도 글자를 가른다
    return (e.tagName === 'IMG' || (((c && c[3] >= .5) || lined) && layer(e, document.body) > 0)) && !follows(e);
  }).map(e => ({ e, part: seenPart(e, e.getBoundingClientRect()) })).filter(b => b.part);
  const covered = new Map();
  for (const l of cores) for (const { e, part } of blocks) {
    if (e.contains(l.e)) continue;
    const w = Math.min(l.right, part.right) - Math.max(l.left, part.left), h = Math.min(l.bottom, part.bottom) - Math.max(l.top, part.top);
    if (w < 4 || h < 3 || (w >= l.right - l.left - 2 && h >= l.bottom - l.top - 2)) continue;
    let common = l.e; while (!common.contains(e)) common = common.parentElement;
    if (above(e, l.e, common) && !covered.has(l.e)) covered.set(l.e, quote(l) + ' ← ' + name(e));
  }

  // 맨 위에서 이미 머리 밑에 들어간 본문. 스크롤하면 머리가 글 위를 지나가므로 맨 위에서만 잰다. 투명한 머리 밑에 까는 사진은 일부러 한 짜임이다
  const beneath = new Map();
  const head = document.querySelector('.gt-header');
  if (head && shown(head) && scrollY < 1) {
    const bar = head.getBoundingClientRect(), ground = rgb(getComputedStyle(head).backgroundColor);
    const media = ground && ground[3] >= .5 ? ', img, video, iframe, canvas' : '';
    const blocks = [...document.querySelectorAll(`#container :is(input, select, textarea${media})`)].filter(shown).map(e => ({ e, text: e.alt || e.placeholder || e.title || '그림이나 입력 칸', ...seenPart(e, e.getBoundingClientRect()) }));
    for (const l of [...cores.filter(l => l.e.closest('#container')), ...blocks]) {
      const w = Math.min(l.right, bar.right) - Math.max(l.left, bar.left), h = Math.min(l.bottom, bar.bottom) - Math.max(l.top, bar.top);
      if (!(w >= 4 && h >= 3) || beneath.has(l.e)) continue; // 잘려서 보이지 않는 것은 자리가 없어 여기서 빠진다
      let common = l.e; while (!common.contains(head)) common = common.parentElement;
      if (above(head, l.e, common)) beneath.set(l.e, quote(l));
    }
  }

  // 띄어쓰기 없는 짧은 낱말이나 날짜가 두 줄로 끊긴 자리
  const broken = new Map();
  for (const l of lines) {
    if (l.text.length < 2 || l.text.length > 10 || /\s/.test(l.text) || broken.has(l.e)) continue;
    if (lines.some(o => o.e === l.e && o.text === l.text && o.top >= l.bottom - 2)) broken.set(l.e, quote(l));
  }

  // 바탕이나 테두리가 있는 상자의 위아래로 흘러나온 글과 그림. 테두리에 걸쳐 놓은 이름표는 문제가 아니다
  const icons = [...document.body.querySelectorAll('img, i, a, span')].filter(e => shown(e) && (e.tagName === 'IMG' || /url\(/.test(getComputedStyle(e).backgroundImage)))
    .map(e => ({ e, text: e.getAttribute('alt') || e.title || '그림', part: seenPart(e, e.getBoundingClientRect()) })).filter(l => l.part).map(l => ({ e: l.e, text: l.text, ...l.part }));
  const spill = new Map();
  for (const l of [...lines, ...icons]) {
    const middle = (l.top + l.bottom) / 2;
    for (let p = l.e; p && p !== document.body; p = p.parentElement) {
      const s = getComputedStyle(p), box = p.getBoundingClientRect();
      if (s.display !== 'inline' && boxed(s) && (middle > box.bottom + 1 || l.bottom < box.top)) { if (!spill.has(p)) spill.set(p, quote(l) + ' → ' + name(p)); break; }
      if (/absolute|fixed/.test(s.position)) break;
    }
  }

  // 본문의 양옆 여백을 넘어간 상자. 옆으로 미는 줄과 바탕 없는 짜임 상자는 문제가 아니다
  const page = document.querySelector('#container.gt-main--page');
  const past = [];
  if (page) {
    const s = getComputedStyle(page), box = page.getBoundingClientRect();
    const [from, to] = [box.left + parseFloat(s.paddingLeft), box.right - parseFloat(s.paddingRight)];
    for (const e of page.querySelectorAll('*')) {
      const r = e.getBoundingClientRect(), over = Math.max(r.right - to, from - r.left), own = getComputedStyle(e);
      if (over <= 2 || !shown(e) || clipped(e) || r.right <= 0 || past.some(([p]) => p.contains(e))) continue;
      if (!boxed(own) && !/^(IMG|INPUT|SELECT|TEXTAREA|BUTTON)$/.test(e.tagName)) continue;
      let floats = false; for (let p = e; p && p !== page; p = p.parentElement) floats ||= /absolute|fixed/.test(getComputedStyle(p).position);
      if (!floats) past.push([e, over]);
    }
  }

  // 테마의 색 변수(--gt-…)에 없는 색 계열. 다른 회사의 단추와 글쓴이가 꾸민 본문은 보지 않는다
  const hue = c => { const [r, g, b] = c.map(v => v / 255), x = Math.max(r, g, b), d = x - Math.min(r, g, b); if (d < .045) return null;
    return (60 * (x === r ? (g - b) / d : x === g ? (b - r) / d + 2 : (r - g) / d + 4) + 360) % 360; };
  const rules = [...document.styleSheets].flatMap(sheet => { try { return [...sheet.cssRules]; } catch { return []; } }).filter(r => r.selectorText === ':root');
  const probe = document.body.appendChild(document.createElement('i'));
  const known = rules.flatMap(r => [...r.style].filter(p => p.startsWith('--gt-'))).map(p => {
    probe.style.color = ''; probe.style.color = `var(${p}, transparent)`;
    return CSS.supports('color', getComputedStyle(probe).getPropertyValue(p).trim()) ? rgb(getComputedStyle(probe).color) : null;
  }).filter(c => c && c[3] > 0).map(c => hue(c.slice(0, 3))).filter(h => h !== null);
  const strange = c => { const v = rgb(c); if (!v || v[3] < .1) return false; const h = hue(v.slice(0, 3)); return h !== null && known.length > 0 && !known.some(k => Math.min(Math.abs(k - h), 360 - Math.abs(k - h)) <= 35); };
  // 색이 도는 바탕 위에 남은 흰 바탕. 테마가 상자나 단추의 색으로 흰색을 정했거나, 바탕으로 쓰는 토큰의 색 그대로면 문제가 아니다
  const plain = c => Math.min(...c.slice(0, 3)) >= 225 && Math.max(...c.slice(0, 3)) - Math.min(...c.slice(0, 3)) <= 3;
  const grounds = new Map(rules.flatMap(r => [...r.style].filter(p => /^--gt-(surface|raised|fill)/.test(p))).map(p => { probe.style.color = `var(${p})`; return [p, rgb(getComputedStyle(probe).color)]; }));
  probe.remove();
  const tinted = grounds.has('--gt-surface') && !['--gt-surface', '--gt-raised', '--gt-fill'].some(p => grounds.has(p) && plain(grounds.get(p)));
  const isGround = v => [...grounds.values()].some(g => g.slice(0, 3).every((n, i) => Math.abs(n - v[i]) <= 1));
  const leftover = (e, c) => { const r = e.getBoundingClientRect(), v = rgb(c); return tinted && r.width > 30 && r.height > 14 && v && v[3] > .5 && plain(v) && !isGround(v); };
  const offTone = new Map();
  if (known.length || tinted) for (const e of document.body.querySelectorAll('*')) {
    if (!shown(e) || e.closest('svg, iframe, [class*="sns"], [id*="sns"], [class*="pay"], [id*="settle"], #bo_v_con, #sit_inf_explan, #ctt_con, #ans_con, .sit_use_p, .sit_qa_con, .review_detail, .con_inner, .hd_pops_con')) continue;
    const s = getComputedStyle(e), text = [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    const [what, c] = text && strange(s.color) ? ['글', s.color] : strange(s.backgroundColor) || leftover(e, s.backgroundColor) ? ['바탕', s.backgroundColor]
      : parseFloat(s.borderTopWidth) > 0 && strange(s.borderTopColor) ? ['테두리', s.borderTopColor] : parseFloat(s.borderBottomWidth) > 0 && strange(s.borderBottomColor) ? ['테두리', s.borderBottomColor] : [];
    const kind = what && (what === '바탕' && leftover(e, c) ? name(e) : what + c); // 흰 바탕은 색이 모두 같으므로 자리마다 알린다
    if (what && !offTone.has(kind)) offTone.set(kind, name(e) + ' ' + what + ' ' + c);
  }
  // 글쓴이가 본문에 쓴 글의 크기가 0 인 자리. 스킨이 제 제목을 숨기려고 쓴 규칙이 본문 안의 제목까지 숨긴다
  const vanished = [...document.querySelectorAll(':is(#sit_inf_explan, #sit_dvr, #sit_ex, #bo_v_con, #ctt_con) *')].filter(e =>
    e.checkVisibility() && !tucked(e) && lettered(e) && !/^(SCRIPT|STYLE)$/.test(e.tagName) && parseFloat(getComputedStyle(e).fontSize) < 1);
  const inHead = [...document.querySelectorAll('.gt-header')].length;
  const most = count => all ? Infinity : count;
  return {
    overflow: document.documentElement.scrollWidth - view,
    wide: outer.slice(0, most(6)).map(e => name(e) + ' ' + Math.round(e.getBoundingClientRect().right - view) + 'px'),
    squeezed: squeezed.slice(0, most(4)).map(e => name(e) + ' 「' + e.textContent.trim().slice(0, 12) + '」'),
    faint: between(0, 1.7).slice(0, most(4)).map(([e]) => name(e) + ' 「' + e.textContent.trim().slice(0, 12) + '」'),
    weak: between(1.7, 3).filter(([e]) => lettered(e)).slice(0, most(4)).map(([e, ratio]) => name(e) + ' 「' + e.textContent.trim().slice(0, 12) + '」 ' + ratio.toFixed(1)),
    grounds: [...grounded].map(([color, count]) => [color.split(',').map(Number), count]),
    twice: twice.slice(0, most(4)).map(name),
    stretched: stretched.slice(0, most(4)).map(i => name(i) + ' ' + i.clientWidth + '×' + i.clientHeight),
    vanished: vanished.slice(0, most(4)).map(e => name(e) + ' 「' + e.textContent.trim().slice(0, 12) + '」'),
    overlap: [...overlap.values()].slice(0, most(4)),
    covered: [...covered.values()].slice(0, most(4)),
    beneath: [...beneath.values()].slice(0, most(4)),
    broken: [...broken.values()].slice(0, most(4)),
    spill: [...spill.values()].slice(0, most(4)),
    edge: past.slice(0, most(4)).map(([e, over]) => name(e) + ' ' + Math.round(over) + 'px'),
    offTone: [...offTone.values()].slice(0, most(6)),
    fonts: [...fonts].slice(0, most(4)).map(([f, e]) => f + ' (' + e + ')'),
    images: [...document.images].filter(i => i.complete && !i.naturalWidth && i.currentSrc && shown(i)).slice(0, most(4)).map(i => i.currentSrc),
    h1: document.querySelectorAll('h1').length,
    header: inHead,
    coreSkins: [...new Set([...document.styleSheets].map(s => (s.href || '').match(/^https?:\/\/[^/]+(?:\/(?!theme\/)[^/]+)*?\/(skin\/\w+\/[^/]+)\//)).filter(m => m && !m[0].includes('/theme/')).map(m => m[1]))],
    themes: [...new Set([...document.styleSheets].map(s => (s.href || '').match(/\/theme\/([^/]+)\//)).filter(Boolean).map(m => m[1]))],
  };
}
