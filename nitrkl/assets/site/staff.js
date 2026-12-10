/* Faculty and Staff directories: every person is in the page; this shows 24 at a time with a search
   (name, department, designation or email) that filters as you type, and the official A–Z letters.
   State lives in the address (?q=&letter=&page=); the official ?Search_Data=, ?SearchAlpha= and ?pageNumber= work too. */
(function () {
  'use strict';
  var doc = document;
  var list = doc.getElementById('fsList');
  if (!list) return;
  var PAGE = 24;
  var form = doc.getElementById('fsFind'), q = doc.getElementById('fsQ'), head = doc.getElementById('fsH');
  var count = doc.getElementById('fsCount'), none = doc.getElementById('fsNone'), pages = doc.getElementById('fsPages');
  var az = doc.getElementById('fsAz');
  var noun = list.getAttribute('data-noun') || 'people';
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var fold = function (s) { return String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase(); };
  var esc = function (s) { return String(s).replace(/[&<>"']/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; }); };
  var items = [].slice.call(list.children).map(function (li) {
    var marks = [].slice.call(li.querySelectorAll('[data-m]'));
    return {
      li: li,
      l: li.getAttribute('data-l'),
      text: fold(li.getAttribute('data-s') || li.textContent),
      marks: marks.map(function (el) { return [el, el.textContent]; })
    };
  });
  var title = head.textContent;

  /* A photo that fails to load becomes the person's initials */
  function initials(img) {
    var li = img.closest('.fs-person');
    var name = li ? li.querySelector('h3').textContent : '';
    var ini = name.replace(/^(dr|prof)\.?\s+/i, '').split(/[\s.]+/).filter(Boolean);
    var span = doc.createElement('span');
    span.className = 'fs-ini';
    span.setAttribute('aria-hidden', 'true');
    span.textContent = ((ini[0] || '')[0] || '') + (ini.length > 1 ? ini[ini.length - 1][0] : '');
    img.replaceWith(span);
  }
  list.addEventListener('error', function (e) { if (e.target.tagName === 'IMG') initials(e.target); }, true);
  [].forEach.call(list.querySelectorAll('img'), function (img) { if (img.complete && !img.naturalWidth && img.getAttribute('src')) initials(img); });

  function state() {
    var p = new URLSearchParams(location.search);
    var l = (p.get('letter') || p.get('SearchAlpha') || '').trim().toUpperCase();
    return {
      q: (p.get('q') || p.get('Search_Data') || '').trim(),
      l: /^[A-Z]$/.test(l) ? l : '',
      page: Math.max(1, parseInt(p.get('page') || p.get('pageNumber') || '1', 10) || 1)
    };
  }
  function toUrl(s) {
    var p = new URLSearchParams();
    if (s.q) p.set('q', s.q);
    if (s.l) p.set('letter', s.l);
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
  function letters(s) {
    if (!az) return;
    [].forEach.call(az.querySelectorAll('a[data-l]'), function (a) {
      var l = a.getAttribute('data-l');
      a.href = toUrl({ q: s.q, l: l, page: 1 });
      if (l === s.l) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current');
    });
  }
  function pager(s, last) {
    if (last <= 1) { pages.hidden = true; pages.innerHTML = ''; return; }
    pages.hidden = false;
    var link = function (p, label, rel) {
      if (p < 1 || p > last) return '<span class="px-off" aria-disabled="true">' + label + '</span>';
      return '<a href="' + esc(toUrl({ q: s.q, l: s.l, page: p })) + '" data-page="' + p + '" rel="' + rel + '">' + label + '</a>';
    };
    pages.innerHTML =
      link(s.page - 1, '<i class="bi bi-chevron-left" aria-hidden="true"></i>Previous<span class="ix-sr"> page</span>', 'prev') +
      '<form class="px-jump" id="fsJump" novalidate><label for="fsPageN">Page</label>' +
      '<input id="fsPageN" type="number" inputmode="numeric" min="1" max="' + last + '" value="' + s.page + '">' +
      '<span>of ' + last + '</span><button type="submit">Go<span class="ix-sr"> to page</span></button></form>' +
      link(s.page + 1, 'Next<span class="ix-sr"> page</span><i class="bi bi-chevron-right" aria-hidden="true"></i>', 'next');
  }
  function render(s, focus) {
    q.value = s.q;
    var terms = fold(s.q).split(/\s+/).filter(Boolean);
    var hit = items.filter(function (it) {
      return (!s.l || it.l === s.l) && terms.every(function (t) { return it.text.indexOf(t) >= 0; });
    });
    var last = Math.max(1, Math.ceil(hit.length / PAGE));
    if (s.page > last) s.page = last;
    var from = (s.page - 1) * PAGE, show = hit.slice(from, from + PAGE);
    items.forEach(function (it) { it.li.hidden = true; });
    show.forEach(function (it) {
      it.marks.forEach(function (m) { m[0].innerHTML = mark(m[1], terms); });
      it.li.hidden = false;
    });
    var label = s.q ? 'Results for “' + s.q + '”' : title;
    if (s.l) label += (s.q ? ', ' : ': ') + 'names starting with ' + s.l;
    head.textContent = label;
    count.innerHTML = hit.length ? 'Showing <b>' + (from + 1) + '</b> to <b>' + (from + show.length) + '</b> of <b>' + hit.length + '</b> ' + noun +
      (s.q || s.l ? ' (filtered from ' + items.length + ')' : '') : '<b>0</b> ' + noun;
    none.hidden = hit.length > 0;
    letters(s);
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
    timer = setTimeout(function () { go({ q: q.value.trim(), l: state().l, page: 1 }, false, true); }, 250);
  });
  form.addEventListener('submit', function (e) { e.preventDefault(); clearTimeout(timer); go({ q: q.value.trim(), l: state().l, page: 1 }, true, false); });
  if (az) az.addEventListener('click', function (e) {
    var a = e.target.closest('a[data-l]');
    if (!a || e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault();
    go({ q: state().q, l: a.getAttribute('data-l'), page: 1 }, true, false);
  });
  pages.addEventListener('click', function (e) {
    var a = e.target.closest('a[data-page]');
    if (!a || e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault();
    var s = state();
    go({ q: s.q, l: s.l, page: +a.getAttribute('data-page') }, true, false);
  });
  pages.addEventListener('submit', function (e) {
    e.preventDefault();
    var n = parseInt(doc.getElementById('fsPageN').value, 10) || 1;
    var last = +doc.getElementById('fsPageN').max;
    var s = state();
    go({ q: s.q, l: s.l, page: Math.min(Math.max(1, n), last) }, true, false);
  });
  addEventListener('popstate', function () { render(state(), false); });
})();

/* All Publications (?id=<user id>, as the profile pages link it): the person's card, figures and every
   publication listed for them, with a filter. Data: /_q/allpubs/<id>.json */
(function () {
  'use strict';
  var doc = document;
  var box = doc.getElementById('fsPubs');
  if (!box) return;
  var OUT_MSG = 'This link shall take you to a page/website outside this website. For any query regarding the contents of the linked page/website, please contact the administrator of the concerned website.';
  var CLS = { Article: 'a', Inproceedings: 'c', Proceedings: 'c', Inbook: 'i', Book: 'b', EditedBook: 'e', Misc: 'm' };
  var LABEL = { Inproceedings: 'Conference', EditedBook: 'Edited book', Inbook: 'Book chapter' };
  var fold = function (s) { return String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase(); };
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; }); };
  var num = function (n) { return Number(n).toLocaleString('en-IN'); };
  var id = (new URLSearchParams(location.search).get('id') || '').trim();

  function missing(old) {
    box.removeAttribute('aria-busy');
    box.innerHTML = '<div class="px-none"><p><strong>' + (old ? 'No publications are listed for “' + esc(id) + '”.' : 'Choose a faculty member to see their publications.') + '</strong></p>' +
      '<p>Each faculty member’s profile links to their full list. You can also search every publication of the Institute.</p>' +
      '<p class="ix-btns"><a class="ix-btn" href="/FacultyStaff/Faculty/">Faculty Directory <i class="bi bi-arrow-right" aria-hidden="true"></i></a> ' +
      '<a class="ix-btn ix-btn--line" href="/Research/PublicationsPatents/">Publications and Patents <i class="bi bi-arrow-right" aria-hidden="true"></i></a></p></div>';
  }
  if (!/^[\w.-]+$/.test(id)) { missing(false); return; }

  fetch('/_q/allpubs/' + encodeURIComponent(id) + '.json').then(function (r) { if (!r.ok) throw new Error('none'); return r.json(); }).then(function (d) {
    var pubs = d.p || [];
    doc.title = d.n + ': All Publications | NIT Rourkela';
    var lede = doc.getElementById('pxLede');
    if (lede) lede.textContent = 'Every publication listed for ' + d.n + (d.d ? ', ' + d.d : '') + '.';
    var count = function (keys) { return pubs.filter(function (p) { return keys.indexOf(p[0]) >= 0; }).length; };
    var pic = d.img ? '<img src="' + esc(d.img) + '" alt="" width="96" height="96" decoding="async">' :
      '<span class="fs-ini" aria-hidden="true">' + esc(d.n.split(/\s+/).map(function (w) { return w[0]; }).filter(Boolean).slice(0, 1).concat(d.n.split(/\s+/).length > 1 ? [d.n.split(/\s+/).pop()[0]] : []).join('')) + '</span>';
    var reach = (d.e ? '<li><i class="bi bi-envelope" aria-hidden="true"></i><span class="ix-sr">Email: </span><a href="mailto:' + esc(d.e) + '">' + esc(d.e) + '</a></li>' : '') +
      (d.prof ? '<li><a href="' + esc(d.prof) + '"' + (/^http/.test(d.prof) ? ' target="_blank" rel="noopener"' : '') + '>View profile <i class="bi bi-arrow-right" aria-hidden="true"></i></a></li>' : '');
    var items = pubs.map(function (p, i) {
      var label = LABEL[p[0]] || p[0] || 'Publication';
      return '<li data-i="' + i + '"><p class="fs-cite">' + esc(p[1]) + '</p><p class="px-tags pj-meta"><span class="px-type px-t-' + (CLS[p[0]] || 'm') + '">' + esc(label) + '</span>' +
        (p[2] ? '<a class="px-out" href="' + esc(p[2]) + '" target="_blank" rel="noopener">View details <i class="bi bi-box-arrow-up-right" aria-hidden="true"></i><span class="ix-sr"> (opens in a new tab)</span></a>' : '') + '</p></li>';
    }).join('');
    box.innerHTML =
      '<section class="ix-sec" aria-label="Faculty member"><div class="fs-owner"><div class="fs-pic">' + pic + '</div><div><p class="fs-owner-n">' + esc(d.n) + '</p>' +
      (d.d ? '<p class="fs-desig">' + esc(d.d) + '</p>' : '') + (d.dept ? '<p class="fs-dept">' + esc(d.dept) + '</p>' : '') +
      (reach ? '<ul class="fs-links fs-links--owner">' + reach + '</ul>' : '') + '</div></div></section>' +
      (pubs.length ? '<form class="px-find" id="fsPubFind" role="search" aria-label="Search these publications"><label for="fsPubQ">Search these publications</label>' +
        '<div class="px-find-row"><div class="px-q"><input id="fsPubQ" type="search" autocomplete="off" spellcheck="false" placeholder="Search by title, co-author, journal or year"><i class="bi bi-search" aria-hidden="true"></i></div></div></form>' +
        '<div class="px-status"><h2 id="fsPubH" tabindex="-1">Publications</h2><p class="px-count" id="fsPubCount" aria-live="polite"></p></div>' +
        '<ol class="fs-pubs" id="fsPubList">' + items + '</ol><p class="px-none" id="fsPubNone" hidden><strong>No publications match your search.</strong> Check the spelling or use fewer words.</p>'
        : '<div class="px-none"><p><strong>No publications are listed for ' + esc(d.n) + ' yet.</strong></p></div>');
    box.removeAttribute('aria-busy');
    if (!pubs.length) return;
    var q = doc.getElementById('fsPubQ'), cnt = doc.getElementById('fsPubCount'), none = doc.getElementById('fsPubNone');
    var lis = [].slice.call(doc.getElementById('fsPubList').children);
    var text = pubs.map(function (p) { return fold(p[1] + ' ' + (LABEL[p[0]] || p[0])); });
    function apply() {
      var terms = fold(q.value).split(/\s+/).filter(Boolean), n = 0;
      lis.forEach(function (li, i) {
        var ok = terms.every(function (t) { return text[i].indexOf(t) >= 0; });
        li.hidden = !ok;
        if (ok) n++;
      });
      cnt.innerHTML = terms.length ? '<b>' + num(n) + '</b> of <b>' + num(pubs.length) + '</b> publications' : '<b>' + num(pubs.length) + '</b> publications';
      none.hidden = n > 0;
    }
    var p0 = new URLSearchParams(location.search).get('q');
    if (p0) q.value = p0;
    apply();
    var t = 0;
    q.addEventListener('input', function () { clearTimeout(t); t = setTimeout(apply, 200); });
    doc.getElementById('fsPubFind').addEventListener('submit', function (e) { e.preventDefault(); apply(); });
  }).catch(function () { missing(true); });

  /* Same confirmation the site gives every link that leaves it (GIGW) */
  box.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a.px-out');
    if (a && !window.confirm(OUT_MSG)) e.preventDefault();
  });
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

/* Profile pages: open/close all sections, open the one a link points to, and print everything */
(function () {
  var accs = document.querySelectorAll('.pf2-acc');
  if (!accs.length) return;
  var btn = document.querySelector('[data-pf-all]');
  function sync() {
    if (!btn) return;
    var all = [].every.call(accs, function (d) { return d.open; });
    btn.textContent = all ? 'Close all sections' : 'Open all sections';
    btn.setAttribute('aria-pressed', all ? 'true' : 'false');
  }
  if (btn) btn.addEventListener('click', function () {
    var open = ![].every.call(accs, function (d) { return d.open; });
    [].forEach.call(accs, function (d) { d.open = open; });
    sync();
  });
  [].forEach.call(accs, function (d) { d.addEventListener('toggle', sync); });
  function fromHash() {
    var t = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (t && t.classList.contains('pf2-acc')) { t.open = true; t.scrollIntoView(); }
  }
  window.addEventListener('hashchange', fromHash);
  fromHash();
  var was = [];
  window.addEventListener('beforeprint', function () { was = [].map.call(accs, function (d) { return d.open; }); [].forEach.call(accs, function (d) { d.open = true; }); });
  window.addEventListener('afterprint', function () { [].forEach.call(accs, function (d, i) { d.open = was[i]; }); sync(); });
  sync();
})();

/* Profile pages: a figure tile opens the section it points to (even when the address already has that #) */
(function () {
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a.pf2-stat[href^="#"]');
    if (!a) return;
    var t = document.getElementById(a.getAttribute('href').slice(1));
    if (t && t.tagName === 'DETAILS') { t.open = true; }
  });
})();
