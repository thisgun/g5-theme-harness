// 글 제목, 상품 이름, 닉네임을 긴 글로 바꾸기 전과 뒤를 measure 로 재고 되돌린다. long_text.py 가 브라우저 안에서 부른다.
// 바꾸고 되돌리는 것이 한 번의 호출 안에서 끝나 화면의 다른 스크립트가 끼어들지 못한다
(measure, words) => {
  // 사이트의 주소(코어가 화면에 적어 두는 g5_url) 아래의 경로
  const base = (() => { try { return new URL(window.g5_url).pathname.replace(/\/$/, ''); } catch { return ''; } })();
  const inside = (pathname, search) => (base && pathname.startsWith(base + '/') ? pathname.slice(base.length) : pathname) + search;
  // 코어의 짧은 주소: /게시판/번호, /게시판/글-이름/, /shop/상품, /shop/상품-이름/
  const POST = /^\/bbs\/board\.php\?(?=.*\bbo_table=)(?=.*\bwr_id=\d)|^\/(?!(?:shop|bbs|content|group|adm|data|theme|skin|plugin|mobile|page)\/)\w+\/(?!(?:write|rss)\/?(?:\?|$))[^/?.]+\/?(?=\?|$)/;
  const ITEM = /^\/shop\/item\.php\?.*\bit_id=|^\/shop\/(?!list-|type-)[^/?.]+\/?(?=\?|$)/;
  const path = a => { try { const u = new URL(a.getAttribute('href'), document.baseURI.startsWith('http') ? document.baseURI : 'http://page.test/'); return inside(u.pathname, u.search); } catch { return ''; } };
  const now = inside(location.pathname, location.search);
  // 어느 글이나 상품으로 가는지. 정렬이나 쪽 번호가 달라도 같은 글이면 같다
  const goal = to => { const u = new URL(to, 'http://page.test/'), of = key => u.searchParams.get(key); return of('it_id') ?? (of('wr_id') ? of('bo_table') + '/' + of('wr_id') : u.pathname); };

  const said = e => e.textContent.replace(/\s+/g, ' ').trim();
  // 값, 날짜, 개수(22만원, 12-31, 3개)는 이름이 아니다
  const lettered = text => (text.match(/\p{L}/gu) ?? []).length > 1 && !/^[^\p{L}]*\d[\d.,]*\s*\p{L}{1,3}$/u.test(text.trim());
  const nodes = root => { const list = [], walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); for (let n = walk.nextNode(); n; n = walk.nextNode()) list.push(n); return list; };

  // 상자에 잘리지 않아 볼 수 있는 글인지. 옆으로 밀어서 볼 수 있는 상자(overflow: auto)는 자르는 것이 아니다
  const visible = node => {
    const e = node.parentElement, range = document.createRange();
    if (!e.checkVisibility({ visibilityProperty: true, opacityProperty: true })) return false;
    range.selectNodeContents(node);
    return [...range.getClientRects()].some(r => {
      let [left, top, right, bottom] = [r.left, r.top, r.right, r.bottom];
      for (let p = e; p && p !== document.body; p = p.parentElement) {
        const s = getComputedStyle(p), box = p.getBoundingClientRect();
        if (/hidden|clip/.test(s.overflowX)) [left, right] = [Math.max(left, box.left), Math.min(right, box.right)];
        if (/hidden|clip/.test(s.overflowY)) [top, bottom] = [Math.max(top, box.top), Math.min(bottom, box.bottom)];
      }
      return right - left > 2 && bottom - top > 2;
    });
  };

  // 이름일 수 있는 글 조각을 그럴듯한 차례로 낸다. 요약보다 제목 자리의 글이 먼저다
  const NAME = 'h1, h2, h3, h4, strong, b, .gt-review__item, [class*="subject"], [class*="tit"], [class*="name"]';
  const candidates = root => {
    const byLength = list => list.filter(n => lettered(n.data) && visible(n)).sort((a, b) => b.data.trim().length - a.data.trim().length);
    return [...new Set([...byLength([...root.querySelectorAll(NAME)].flatMap(nodes)), ...byLength(nodes(root))])];
  };
  // 메뉴와 단추에 적은 글은 글 하나를 가리켜도 테마의 글이다. 지금 보는 글로 돌아오는 링크는 정렬이나 문의하기 단추고, 댓글로 가는 링크(#c_1)에는 제목이 없다
  const fixed = a => a.closest('nav, .gt-hero, .gt-drawer') || a.matches('[class*="btn"]') || /^#c_/.test(a.hash);
  const links = [...document.querySelectorAll('a[href]')].map(a => ({ a, to: path(a) })).filter(({ a, to }) => (POST.test(to) || ITEM.test(to)) && goal(to) !== goal(now) && !fixed(a))
    .map(({ a, to }) => ({ to: goal(to), nodes: candidates(a) }));
  // 여러 글에 똑같이 붙는 글(BEST, 자세히 보기)은 이름이 아니다
  const goals = new Map();
  for (const { to, nodes } of links) for (const n of nodes) { const text = n.data.trim(); goals.set(text, (goals.get(text) ?? new Set()).add(to)); }
  const named = links.map(({ to, nodes }) => ({ to, node: nodes.find(n => goals.get(n.data.trim()).size === 1) })).filter(l => l.node);
  // 같은 글로 가는 링크가 여럿이면 가장 긴 것이 제목이다. 지역이나 분류만 보여 주는 표지는 뺀다(코어가 줄인 제목은 앞부분이 같다)
  const plain = node => node.data.trim().replace(/(…|\.{3})$/, '');
  const full = new Map();
  for (const { to, node } of named) if (plain(node).length > (full.get(to) ?? '').length) full.set(to, plain(node));

  const slots = new Map();
  const add = (node, text) => { if (node && !slots.has(node)) slots.set(node, text); };
  named.filter(({ to, node }) => full.get(to).startsWith(plain(node))).forEach(({ node }) => add(node, words.title));
  document.querySelectorAll('.bo_v_tit, #sit_title').forEach(e => add(candidates(e)[0], words.title));
  // 스킨을 새로 짠 테마의 글 제목. 코어는 창 제목을 「글 제목 > 게시판 이름」으로 적는다
  if (POST.test(now) || ITEM.test(now)) {
    document.querySelectorAll('h1, h2').forEach(e => { if (said(e).length > 1 && document.title.trim().startsWith(said(e))) add(candidates(e)[0], words.title); });
  }
  document.querySelectorAll('.sv_member, .sv_guest, .gt-box__meta > :nth-child(2), .gt-latest__by').forEach(e => add(candidates(e)[0], words.nick));
  if (!slots.size) return null;

  // 같은 줄이나 카드에 있던 날짜, 값, 댓글 수. 이름이 길어져 상자 밖으로 밀리면 잘려 사라진다
  const rows = new Set([...slots.keys()].map(n => n.parentElement.closest('li, tr, article') ?? n.parentElement.parentElement));
  const beside = [...new Set([...rows].flatMap(nodes))].filter(n => n.data.trim() && !slots.has(n) && visible(n));
  const before = measure(true);
  const old = [...slots.keys()].map(n => [n, n.data]);
  try {
    slots.forEach((text, node) => { node.data = text; });
    const after = measure(true);
    const name = e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + [...e.classList].slice(0, 2).map(c => '.' + c).join('');
    after.gone = [...new Set(beside.filter(n => !visible(n)).map(n => name(n.parentElement) + ' 「' + n.data.trim().slice(0, 12) + '」'))];
    return { before, after };
  } finally {
    old.forEach(([node, text]) => { node.data = text; });
  }
}
