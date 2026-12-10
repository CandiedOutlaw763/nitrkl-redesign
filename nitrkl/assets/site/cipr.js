/* CIPR patent lists: every row is in the page; this shows 10 at a time (as the official page does), with a search
   that filters as you type and highlights the match. State lives in the address (?q=&page=). */
(function () {
  'use strict';
  var doc = document;
  var table = doc.getElementById('iprTable');
  var noun = (table && table.getAttribute('data-noun')) || 'records';
  if (!table) return;
  var PAGE = 10;
  var form = doc.getElementById('iprFind'), q = doc.getElementById('iprQ'), head = doc.getElementById('iprH');
  var count = doc.getElementById('iprCount'), none = doc.getElementById('iprNone'), pages = doc.getElementById('iprPages');
  var rows = [].slice.call(table.tBodies[0].rows);
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var fold = function (s) { return String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase(); };
  var esc = function (s) { return String(s).replace(/[&<>"']/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; }); };
  var cells = rows.map(function (r) { return [].map.call(r.cells, function (c) { return c.textContent; }); });
  var plain = rows.map(function (r) { return [].map.call(r.cells, function (c) { return !c.children.length; }); }); // cells with links keep their markup
  var text = cells.map(function (c) { return fold(c.join(' ')); });
  var title = head.textContent;

  function state() {
    var p = new URLSearchParams(location.search);
    return { q: (p.get('q') || p.get('Search_Data') || '').trim(), page: Math.max(1, parseInt(p.get('page') || p.get('pageNumber') || '1', 10) || 1) };
  }
  function toUrl(s) {
    var p = new URLSearchParams();
    if (s.q) p.set('q', s.q);
    if (s.page > 1) p.set('page', s.page);
    var t = p.toString();
    return location.pathname + (t ? '?' + t : '');
  }
  function mark(str, terms) {
    var out = esc(str);
    if (!terms.length) return out;
    var f = fold(str), hits = [];
    terms.forEach(function (t) {
      var i = f.indexOf(t);
      while (i >= 0) { hits.push([i, i + t.length]); i = f.indexOf(t, i + t.length); }
    });
    if (!hits.length || f.length !== str.length) return out;
    hits.sort(function (a, b) { return a[0] - b[0]; });
    var res = '', at = 0;
    hits.forEach(function (h) {
      if (h[0] < at) return;
      res += esc(str.slice(at, h[0])) + '<mark>' + esc(str.slice(h[0], h[1])) + '</mark>';
      at = h[1];
    });
    return res + esc(str.slice(at));
  }
  function pager(s, last) {
    if (last <= 1) { pages.hidden = true; pages.innerHTML = ''; return; }
    pages.hidden = false;
    var link = function (p, label, rel) {
      if (p < 1 || p > last) return '<span class="px-off" aria-disabled="true">' + label + '</span>';
      return '<a href="' + esc(toUrl({ q: s.q, page: p })) + '" data-page="' + p + '" rel="' + rel + '">' + label + '</a>';
    };
    pages.innerHTML =
      link(s.page - 1, '<i class="bi bi-chevron-left" aria-hidden="true"></i>Previous<span class="ix-sr"> page</span>', 'prev') +
      '<form class="px-jump" id="iprJump" novalidate><label for="iprPageN">Page</label>' +
      '<input id="iprPageN" type="number" inputmode="numeric" min="1" max="' + last + '" value="' + s.page + '">' +
      '<span>of ' + last + '</span><button type="submit">Go<span class="ix-sr"> to page</span></button></form>' +
      link(s.page + 1, 'Next<span class="ix-sr"> page</span><i class="bi bi-chevron-right" aria-hidden="true"></i>', 'next');
  }
  function render(s, focus) {
    q.value = s.q;
    var terms = fold(s.q).split(/\s+/).filter(Boolean);
    var hit = [];
    rows.forEach(function (r, i) { if (terms.every(function (t) { return text[i].indexOf(t) >= 0; })) hit.push(i); });
    var last = Math.max(1, Math.ceil(hit.length / PAGE));
    if (s.page > last) s.page = last;
    var from = (s.page - 1) * PAGE, show = hit.slice(from, from + PAGE);
    rows.forEach(function (r) { r.hidden = true; });
    show.forEach(function (i) {
      var r = rows[i];
      [].forEach.call(r.cells, function (c, k) { if (plain[i][k]) c.innerHTML = mark(cells[i][k], k ? terms : []); });
      r.hidden = false;
    });
    head.textContent = s.q ? 'Results for “' + s.q + '”' : title;
    count.innerHTML = hit.length ? 'Showing <b>' + (from + 1) + '</b> to <b>' + (from + show.length) + '</b> of <b>' + hit.length + '</b> ' + noun +
      (s.q ? ' (filtered from ' + rows.length + ')' : '') : '<b>0</b> ' + noun;
    none.hidden = hit.length > 0;
    pager(s, last);
    if (focus) { head.focus({ preventScroll: true }); head.scrollIntoView({ block: 'start', behavior: still ? 'auto' : 'smooth' }); }
  }
  function go(s, focus, replace) {
    history[replace ? 'replaceState' : 'pushState'](null, '', toUrl(s));
    render(s, focus);
  }

  render(state(), false);
  var timer = 0;
  q.addEventListener('input', function () {
    clearTimeout(timer);
    timer = setTimeout(function () { go({ q: q.value.trim(), page: 1 }, false, true); }, 250);
  });
  form.addEventListener('submit', function (e) { e.preventDefault(); clearTimeout(timer); go({ q: q.value.trim(), page: 1 }, true, false); });
  pages.addEventListener('click', function (e) {
    var a = e.target.closest('a[data-page]');
    if (!a || e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault();
    go({ q: state().q, page: +a.getAttribute('data-page') }, true, false);
  });
  pages.addEventListener('submit', function (e) {
    e.preventDefault();
    var n = parseInt(doc.getElementById('iprPageN').value, 10) || 1;
    var last = +doc.getElementById('iprPageN').max;
    go({ q: state().q, page: Math.min(Math.max(1, n), last) }, true, false);
  });
  addEventListener('popstate', function () { render(state(), false); });
})();

/* Figures count up once when they come into view (same as the Research pages). */
(function () {
  'use strict';
  if (matchMedia('(prefers-reduced-motion: reduce)').matches || !('IntersectionObserver' in window)) return;
  [].forEach.call(document.querySelectorAll('[data-px-count]'), function (el) {
    var end = +el.getAttribute('data-px-count');
    if (!end) return;
    var io = new IntersectionObserver(function (es) {
      if (!es[0].isIntersecting) return;
      io.disconnect();
      var t0 = performance.now();
      (function step(t) {
        var k = Math.min(1, Math.max(0, (t - t0) / 1200));
        el.textContent = Math.round(end * (1 - Math.pow(1 - k, 3))).toLocaleString('en-IN');
        if (k < 1) requestAnimationFrame(step);
      })(t0);
    }, { threshold: 0.6 });
    io.observe(el);
  });
})();
