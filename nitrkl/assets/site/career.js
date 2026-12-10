/* Job Openings: days left that update by themselves, a category filter, and search on the closed advertisements. */
(function () {
  'use strict';
  var DAY = 864e5;
  var now = new Date(); var today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());

  /* ---- open advertisements ---- */
  var cards = [].slice.call(document.querySelectorAll('.jb-card[data-close]'));
  var stillOpen = cards.filter(function (c) {
    var p = c.getAttribute('data-close').split('-');
    if (p.length !== 3) return true;
    var left = Math.round((Date.UTC(+p[0], +p[1] - 1, +p[2]) - today) / DAY);
    if (left < 0) { c.hidden = true; c.setAttribute('data-past', ''); return false; }
    var l = c.querySelector('.jb-left');
    if (l) l.textContent = left === 0 ? 'Closes today' : left === 1 ? '1 day left' : left + ' days left';
    c.classList.toggle('jb-soon', left <= 7);
    c.setAttribute('data-left', left);
    return true;
  });

  function setN(key, n) {
    [].forEach.call(document.querySelectorAll('[data-jb-n="' + key + '"]'), function (e) { e.textContent = n; });
  }
  if (cards.length) {
    setN('open', stillOpen.length);
    setN('week', stillOpen.filter(function (c) { return +c.getAttribute('data-left') <= 7; }).length);
    ['faculty', 'nonteaching', 'fellow'].forEach(function (k) {
      setN(k, stillOpen.filter(function (c) { return c.getAttribute('data-cat') === k; }).length);
    });
  }

  var tabs = [].slice.call(document.querySelectorAll('.jb-tab'));
  function show(cat) {
    var n = 0;
    stillOpen.forEach(function (c) { var on = cat === 'all' || c.getAttribute('data-cat') === cat; c.hidden = !on; if (on) n++; });
    tabs.forEach(function (t) { t.setAttribute('aria-pressed', t.getAttribute('data-cat') === cat ? 'true' : 'false'); });
    var board = document.querySelector('.jb-board');
    var empty = board && board.parentNode.querySelector('.jb-empty');
    if (empty) empty.hidden = n > 0;
  }
  tabs.forEach(function (t) {
    var cat = t.getAttribute('data-cat');
    var b = t.querySelector('b');
    if (b) b.textContent = cat === 'all' ? stillOpen.length : stillOpen.filter(function (c) { return c.getAttribute('data-cat') === cat; }).length;
    t.addEventListener('click', function () { show(cat); });
  });
  if (cards.length) show('all');

  /* ---- closed advertisements: search ---- */
  var q = document.getElementById('jbQ');
  if (q) {
    var rows = [].slice.call(document.querySelectorAll('.jb-archive .jb-past > li'));
    var heads = [].slice.call(document.querySelectorAll('.jb-archive .jb-y'));
    var out = document.getElementById('jbN');
    var empty = document.querySelector('.jb-archive ~ .jb-empty');
    var chips = document.querySelector('.ix-chips');
    rows.forEach(function (r) { r._t = r.querySelector('.jb-past-t'); r._raw = r._t.textContent; r._hay = r.textContent.toLowerCase(); });
    var esc = function (s) { return s.replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
    var timer;
    q.addEventListener('input', function () {
      clearTimeout(timer);
      timer = setTimeout(function () {
        var v = q.value.trim().toLowerCase(), words = v.split(/\s+/).filter(Boolean), n = 0;
        rows.forEach(function (r) {
          var on = words.every(function (w) { return r._hay.indexOf(w) > -1; });
          r.hidden = !on; if (on) n++;
          if (!words.length) { r._t.textContent = r._raw; return; }
          var re = new RegExp('(' + words.map(function (w) { return w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }).join('|') + ')', 'gi');
          r._t.innerHTML = esc(r._raw).replace(re, '<mark>$1</mark>');
        });
        heads.forEach(function (h) {
          var list = h.nextElementSibling;
          h.hidden = list && ![].some.call(list.children, function (li) { return !li.hidden; });
          if (list) list.hidden = h.hidden;
        });
        if (chips) chips.hidden = !!words.length;
        out.textContent = words.length ? (n === 1 ? '1 advertisement matches' : n + ' advertisements match') : '';
        if (empty) empty.hidden = n > 0;
      }, 120);
    });
  }
}());
