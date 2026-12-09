/* Seminars: the upcoming and completed lists are in the page; "Search Seminar" filters them as you type.
   ViewSeminar (?s=u12 or ?s=c34) shows one seminar's details, in the official order, from /_q/seminars/. */
(function () {
  'use strict';
  var doc = document;
  var fold = function (s) { return String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase(); };
  var esc = function (s) { return String(s).replace(/[&<>"']/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; }); };

  /* ---------- Lists ---------- */
  var list = doc.getElementById('smList');
  if (list) {
    var form = doc.getElementById('smFind'), q = doc.getElementById('smQ');
    var count = doc.getElementById('smCount'), none = doc.getElementById('smNone'), live = doc.getElementById('smLive');
    var items = [].slice.call(list.querySelectorAll('.sm-item'));
    var months = [].slice.call(list.querySelectorAll('.sm-month'));
    var text = items.map(function (li) { return fold(li.textContent + ' ' + (li.getAttribute('data-s') || '')); });
    var apply = function (announce) {
      var terms = fold(q.value.trim()).split(/\s+/).filter(Boolean), shown = 0;
      items.forEach(function (li, i) {
        var ok = terms.every(function (t) { return text[i].indexOf(t) >= 0; });
        li.hidden = !ok;
        if (ok) shown++;
      });
      months.forEach(function (m) { m.hidden = !m.querySelector('.sm-item:not([hidden])'); });
      count.innerHTML = '<b>' + shown + '</b> ' + (terms.length ? 'of ' + items.length + ' ' : '') + 'seminar' + (shown === 1 && !terms.length ? '' : 's');
      none.hidden = shown > 0;
      if (announce) live.textContent = shown ? shown + ' seminar' + (shown === 1 ? '' : 's') + ' found.' : 'No seminars found.';
      history.replaceState(null, '', location.pathname + (q.value.trim() ? '?q=' + encodeURIComponent(q.value.trim()) : ''));
      try { sessionStorage.setItem('smBack', location.pathname + location.search); } catch (e) { /* storage off */ }
    };
    var p = new URLSearchParams(location.search);
    q.value = (p.get('q') || p.get('Search_Data') || '').trim();
    if (q.value) apply(false);
    try { sessionStorage.setItem('smBack', location.pathname + location.search); } catch (e) { /* storage off */ }
    var timer = 0;
    q.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(function () { apply(true); }, 250); });
    form.addEventListener('submit', function (e) { e.preventDefault(); clearTimeout(timer); apply(true); });
  }

  /* ---------- Details ---------- */
  var box = doc.getElementById('smDetail');
  if (box) {
    var LISTS = { u: '/Research/Seminars/', c: '/Research/ClosedSeminars/' };
    var p2 = new URLSearchParams(location.search);
    var m = /^([uc])(\d+)$/.exec(p2.get('s') || '');
    var backA = doc.getElementById('smBack');
    if (m) backA.href = LISTS[m[1]];
    try {
      var back = sessionStorage.getItem('smBack');
      if (back && /^\/Research\/(Closed)?Seminars\//.test(back)) backA.href = back;
    } catch (e) { /* storage off */ }
    if (m && m[1] === 'c') backA.lastChild.textContent = 'Back to completed seminars';

    var missing = function (old) {
      box.removeAttribute('aria-busy');
      box.innerHTML = '<div class="px-none"><p><strong>' + (old ? 'This link points to a seminar on the old website.' : 'This seminar could not be found.') + '</strong></p>' +
        '<p>Search for it by its title or the speaker’s name in the seminar lists.</p>' +
        '<p class="ix-btns"><a class="ix-btn" href="/Research/Seminars/">Upcoming seminars <i class="bi bi-arrow-right" aria-hidden="true"></i></a> ' +
        '<a class="ix-btn ix-btn--line" href="/Research/ClosedSeminars/">Completed seminars <i class="bi bi-arrow-right" aria-hidden="true"></i></a></p></div>';
    };
    if (!m) { missing(p2.has('id')); return; }

    var FIELDS = ['Seminar Title', 'Seminar Type', 'Department', 'Speaker Name', 'Speaker Type', 'Venue', 'Date and Time', 'Contact', 'Abstract'];
    fetch('/_q/seminars/' + m[1] + '.json').then(function (r) {
      if (!r.ok) throw new Error(r.status);
      return r.json();
    }).then(function (all) {
      var rec = all[+m[2] - 1];
      if (!rec) throw new Error('none');
      doc.getElementById('ipTitle').textContent = rec[0];
      var lede = doc.getElementById('pxLede');
      lede.textContent = [rec[1], rec[2]].filter(Boolean).join(' · ');
      lede.hidden = !lede.textContent;
      doc.title = rec[0] + ' | NIT Rourkela';
      var rows = FIELDS.map(function (k, i) {
        var v = rec[i];
        if (!v) return '';
        return '<div class="px-row' + (k === 'Abstract' ? ' px-row--abs sm-abs' : '') + '"><dt>' + k + '</dt><dd>' + (k === 'Abstract' ? v : esc(v)) + '</dd></div>';
      }).join('');
      box.innerHTML = '<p class="sm-type sm-t' + rec[9] + '">' + esc(rec[1]) + (m[1] === 'c' ? ' <span class="sm-done">Completed</span>' : '') + '</p><dl class="px-facts">' + rows + '</dl>';
      box.removeAttribute('aria-busy');
    }).catch(function () { missing(false); });
  }
})();

/* Figures count up once when they come into view (same as the other Research pages). */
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
