/* Sponsored Projects and Consultancy Projects, following the official pages: one list in the official order,
   10 to a page, a "Search Project" box and Previous/Next. The page names its data file in data-px-src;
   each row is [title, sponsoring agency, department, [people], dates]. Styles: publications.css. */
/* Continuing Education, Conferences, Workshops: the entries are in the page; the search box filters them as you type. */
(function () {
  'use strict';
  var list = document.getElementById('ceList');
  if (!list) return;
  var form = document.getElementById('ceFind'), q = document.getElementById('ceQ');
  var count = document.getElementById('ceCount'), none = document.getElementById('ceNone'), live = document.getElementById('ceLive');
  var items = [].slice.call(list.children), noun = form.getAttribute('data-noun') || 'programme';
  var fold = function (s) { return String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase(); };
  var text = items.map(function (li) { return fold(li.textContent); });
  function apply(announce) {
    var terms = fold(q.value.trim()).split(/\s+/).filter(Boolean), shown = 0;
    items.forEach(function (li, i) {
      var ok = terms.every(function (t) { return text[i].indexOf(t) >= 0; });
      li.hidden = !ok;
      if (ok) shown++;
    });
    count.innerHTML = '<b>' + shown + '</b> ' + (terms.length ? 'of ' + items.length + ' ' : '') + noun + (shown === 1 && !terms.length ? '' : 's');
    none.hidden = shown > 0;
    if (announce) live.textContent = shown ? shown + ' ' + noun + (shown === 1 ? '' : 's') + ' found.' : 'No ' + noun + 's found.';
    var url = location.pathname + (q.value.trim() ? '?q=' + encodeURIComponent(q.value.trim()) : '');
    history.replaceState(null, '', url);
  }
  var p = new URLSearchParams(location.search);
  q.value = (p.get('q') || p.get('Search_Data') || '').trim();
  if (q.value) apply(false);
  var timer = 0;
  q.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(function () { apply(true); }, 250); });
  form.addEventListener('submit', function (e) { e.preventDefault(); clearTimeout(timer); apply(true); });
})();

(function () {
  'use strict';
  var doc = document;
  var app = doc.getElementById('pjApp');
  if (!app) return;
  var SRC = app.getAttribute('data-px-src');
  var PAGE = 10;
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var form = doc.getElementById('pxFind'), qIn = doc.getElementById('pxQ'), reset = doc.getElementById('pxReset');
  var head = doc.getElementById('pxResH'), count = doc.getElementById('pxCount'), out = doc.getElementById('pxList');
  var pages = doc.getElementById('pxPages'), live = doc.getElementById('pxLive');
  var LIST = location.pathname;
  var NAME = doc.getElementById('ipTitle').textContent;
  var rows = null, hay = [], timer = 0, firstRun = true;

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function num(n) { return Number(n).toLocaleString('en-IN'); }
  function fold(s) { return String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase(); }

  function readUrl() {
    var p = new URLSearchParams(location.search);
    var page = parseInt(p.get('page') || p.get('pageNumber') || '1', 10);
    return { q: (p.get('q') || p.get('Search_Data') || '').trim(), page: page > 0 ? page : 1 };
  }
  function toUrl(s) {
    var p = new URLSearchParams();
    if (s.q) p.set('q', s.q);
    if (s.page > 1) p.set('page', s.page);
    var q = p.toString();
    return LIST + (q ? '?' + q : '');
  }
  function marker(q) {
    var terms = q.split(/\s+/).filter(function (t) { return t.length > 1; })
      .sort(function (a, b) { return b.length - a.length; })
      .map(function (t) { return t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); });
    return terms.length ? new RegExp('(' + terms.join('|') + ')', 'ig') : null;
  }
  function hl(text, re) {
    if (!re) return esc(text);
    return String(text).split(re).map(function (part, i) { return i % 2 ? '<mark>' + esc(part) + '</mark>' : esc(part); }).join('');
  }
  /* "Name (Role)" -> name, then the role as a tag */
  function person(p, re) {
    var m = /^(.*?)\s*\(([^()]*)\)\s*$/.exec(p);
    var name = m ? m[1] : p, role = m ? m[2] : '';
    return '<li><i class="bi bi-person" aria-hidden="true"></i><span>' + (name ? hl(name, re) : '<span class="pj-none">Name not given</span>') + '</span>' +
      (role ? '<span class="pj-role">' + esc(role) + '</span>' : '') + '</li>';
  }
  function item(r, re) {
    return '<li class="pj-item"><h3>' + hl(r[0], re) + '</h3>' +
      '<dl class="pj-meta">' +
      (r[1] ? '<div><dt>Sponsoring Agency</dt><dd>' + hl(r[1], re) + '</dd></div>' : '') +
      (r[2] ? '<div><dt>Department</dt><dd>' + hl(r[2], re) + '</dd></div>' : '') + '</dl>' +
      '<div class="pj-foot">' +
      (r[3].length ? '<ul class="pj-people" aria-label="Investigators">' + r[3].map(function (p) { return person(p, re); }).join('') + '</ul>' : '') +
      (r[4] ? '<p class="pj-dates"><i class="bi bi-calendar3" aria-hidden="true"></i><span class="ix-sr">Duration: </span>' + esc(r[4].replace(/ - /, ' – ')) + '</p>' : '') +
      '</div></li>';
  }
  function haystack(i) {
    if (hay[i] == null) { var r = rows[i]; hay[i] = fold(r[0] + ' ' + r[1] + ' ' + r[2] + ' ' + r[3].join(' ') + ' ' + r[4]); }
    return hay[i];
  }
  function pager(s, total) {
    var last = Math.max(1, Math.ceil(total / PAGE));
    if (last === 1) { pages.hidden = true; pages.innerHTML = ''; return; }
    pages.hidden = false;
    function link(p, label, rel) {
      if (p < 1 || p > last) return '<span class="px-off" aria-disabled="true">' + label + '</span>';
      return '<a href="' + esc(toUrl({ q: s.q, page: p })) + '" data-page="' + p + '" rel="' + rel + '">' + label + '</a>';
    }
    pages.innerHTML =
      link(s.page - 1, '<i class="bi bi-chevron-left" aria-hidden="true"></i>Previous<span class="ix-sr"> page</span>', 'prev') +
      '<form class="px-jump" id="pxJump" novalidate><label for="pxPageN">Page</label>' +
      '<input id="pxPageN" type="number" inputmode="numeric" min="1" max="' + last + '" value="' + Math.min(s.page, last) + '">' +
      '<span>of ' + num(last) + '</span><button type="submit">Go<span class="ix-sr"> to page</span></button></form>' +
      link(s.page + 1, 'Next<span class="ix-sr"> page</span><i class="bi bi-chevron-right" aria-hidden="true"></i>', 'next');
  }
  function render(s, focus) {
    qIn.value = s.q;
    reset.hidden = !s.q;
    var terms = fold(s.q).split(/\s+/).filter(Boolean), hits = [];
    for (var i = 0; i < rows.length; i++) {
      var ok = true;
      for (var t = 0; t < terms.length; t++) if (haystack(i).indexOf(terms[t]) < 0) { ok = false; break; }
      if (ok) hits.push(i);
    }
    var last = Math.max(1, Math.ceil(hits.length / PAGE));
    if (s.page > last && hits.length) { s.page = last; history.replaceState(null, '', toUrl(s)); }
    var start = (s.page - 1) * PAGE, re = marker(s.q);
    head.textContent = s.q ? 'Results for “' + s.q + '”' : 'All projects';
    if (!hits.length) {
      count.innerHTML = '<b>0</b> projects';
      out.innerHTML = '<li class="px-none"><p><strong>No projects match your search.</strong></p><p>Check the spelling or use fewer words.</p></li>';
    } else {
      var page = hits.slice(start, start + PAGE);
      count.innerHTML = 'Showing <b>' + num(start + 1) + '–' + num(start + page.length) + '</b> of <b>' + num(hits.length) + '</b>';
      out.innerHTML = page.map(function (i) { return item(rows[i], re); }).join('');
    }
    pager(s, hits.length);
    doc.title = (s.q ? 'Search: ' + s.q + ' | ' : '') + NAME + (s.page > 1 ? ' (page ' + s.page + ')' : '') + ' | NIT Rourkela';
    if (!firstRun) live.textContent = hits.length ? num(hits.length) + ' projects. Page ' + s.page + ' of ' + num(last) + '.' : 'No projects found.';
    firstRun = false;
    if (focus) { head.focus({ preventScroll: true }); head.scrollIntoView({ block: 'start', behavior: still ? 'auto' : 'smooth' }); }
  }
  function go(s, push, focus) {
    history[push ? 'pushState' : 'replaceState'](null, '', toUrl(s));
    render(s, focus);
  }

  form.addEventListener('submit', function (e) { e.preventDefault(); clearTimeout(timer); if (rows) go({ q: qIn.value.trim(), page: 1 }, true, true); });
  qIn.addEventListener('input', function () {
    clearTimeout(timer);
    timer = setTimeout(function () { if (rows) go({ q: qIn.value.trim(), page: 1 }, false, false); }, 300);
  });
  reset.addEventListener('click', function () { go({ q: '', page: 1 }, true, false); qIn.focus(); });
  pages.addEventListener('click', function (e) {
    var a = e.target.closest('a[data-page]');
    if (!a || !rows || e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault();
    go(Object.assign(readUrl(), { page: +a.getAttribute('data-page') }), true, true);
  });
  pages.addEventListener('submit', function (e) {
    e.preventDefault();
    var inp = doc.getElementById('pxPageN'), p = parseInt(inp.value, 10), max = +inp.max;
    go(Object.assign(readUrl(), { page: Math.min(Math.max(p || 1, 1), max) }), true, true);
  });
  window.addEventListener('popstate', function () { if (rows) render(readUrl(), true); });

  fetch(SRC).then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (data) {
    rows = data;
    var s = readUrl();
    if (location.search && toUrl(s) !== location.pathname + location.search) history.replaceState(null, '', toUrl(s));
    if (s.q || s.page > 1) render(s, false);
    else { pager(s, rows.length); firstRun = false; }
  }).catch(function () {
    count.innerHTML = '<span class="px-busy">Search is unavailable right now. Please reload the page.</span>';
  });

})();

/* Figures count up once when they come into view (same as the publications page). */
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
