/* Publications and Patents, following the official page: the six publication types (Article, Conference,
   Inbook, Ebook, Book, Manual) over one list in the official order, a search box, and Previous/Next.
   /_q/pubs/meta.json holds counts; /_q/pubs/sK.json hold the rows, `per` to a file, each
   [type, year, title, authors, rest-of-citation, doi]; a row's number is its place in the list, from 1.
   The details page (/Research/ViewPublication/?n=NUMBER) reads /_q/pubs/d/K.json, 100 records a file. */
(function () {
  'use strict';
  var doc = document;
  var DATA = '/_q/pubs/';
  var LIST = '/Research/PublicationsPatents/';
  var VIEW = '/Research/ViewPublication/';
  var PAGE = 10;
  var TYPES = { a: 'Article', c: 'Conference', i: 'Inbook', e: 'Ebook', b: 'Book', m: 'Manual' };
  var OUT_MSG = 'This link shall take you to a page/website outside this website. For any query regarding the contents of the linked page/website, please contact the administrator of the concerned website.';
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches;

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function num(n) { return Number(n).toLocaleString('en-IN'); }
  function json(url) {
    return fetch(url).then(function (r) { if (!r.ok) throw new Error(url); return r.json(); });
  }
  function fold(s) { return String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase(); }
  /* The official records often hold the DOI in a broken form: wrapped twice ("https://doi.org/https://doi.org/10..."),
     with spaces, a leading slash, %2F, or a plain web address in its place. Make a working link where that is certain;
     otherwise show the text without a link. */
  function doiLink(d) {
    var raw = String(d || '').trim(), prev;
    /* words typed after the DOI ("... This", "... Get rights and content", "... Sadhana(...)") are not part of it */
    var s = raw.replace(/\s+[A-Z][a-z]{2,}.*$/, '').replace(/\s+/g, '');
    if (!raw) return null;
    try { s = decodeURIComponent(s); } catch (e) {}
    do {
      prev = s;
      s = s.replace(/^(?:https?:)?\/*(?:dx\.)?d*oi\.org\/+/i, '').replace(/^(?:https?:\/\/)?doi:/i, '').replace(/^[:\/]+/, '');
    } while (s !== prev);
    s = s.replace(/#.*$/, '').replace(/(.)https?:\/\/.*$/i, '$1').replace(/DigitalObjectIdentifier.*$/i, '')
      .replace(/\.(?:Epub|I\.F\.).*$/i, '').replace(/,(?:19|20)\d\d$/, '').replace(/[.,;]+$/, '');
    if (/^0\.\d{4,9}\//.test(s)) s = '1' + s;
    if (/^10\.\d{4,9}\/\S+$/.test(s)) return { href: 'https://doi.org/' + encodeURI(s), doi: s };
    if (/^https?:\/\/[^\s\/]+\.\S+$/i.test(raw)) return { href: raw, doi: '' };
    return null;
  }
  function doiHtml(d, cls, label) {
    var l = doiLink(d);
    if (!l) return '<span class="' + cls.replace(' px-out', '') + ' px-doi-plain">DOI ' + esc(d) + '</span>';
    return '<a class="' + cls + '" href="' + esc(l.href) + '" target="_blank" rel="noopener">' +
      (label || (l.doi ? 'DOI ' + esc(l.doi) : 'Online version')) +
      ' <i class="bi bi-box-arrow-up-right" aria-hidden="true"></i><span class="ix-sr"> (opens ' + (l.doi ? 'doi.org' : 'the publisher’s page') + ' in a new tab)</span></a>';
  }
  function tag(t, y) {
    return '<p class="px-tags"><span class="px-type px-t-' + esc(t) + '">' + esc(TYPES[t] || 'Publication') + '</span>' +
      (y ? '<span>' + esc(y) + '</span>' : '') + '</p>';
  }
  /* Same confirmation the site gives every link that leaves it (GIGW). */
  doc.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a.px-out');
    if (a && !window.confirm(OUT_MSG)) e.preventDefault();
  });

  /* Figures count up once when they come into view. */
  [].forEach.call(doc.querySelectorAll('[data-px-count]'), function (el) {
    var end = +el.getAttribute('data-px-count');
    if (still || !('IntersectionObserver' in window) || !end) return;
    var io = new IntersectionObserver(function (es) {
      if (!es[0].isIntersecting) return;
      io.disconnect();
      var t0 = performance.now();
      (function step(t) {
        var k = Math.min(1, Math.max(0, (t - t0) / 1200));
        el.textContent = num(Math.round(end * (1 - Math.pow(1 - k, 3))));
        if (k < 1) requestAnimationFrame(step);
      })(t0);
    }, { threshold: 0.6 });
    io.observe(el);
  });

  /* ================= List ================= */
  var app = doc.getElementById('pxApp');
  if (app) list(app);

  function list(app) {
    var form = doc.getElementById('pxFind'), qIn = doc.getElementById('pxQ'), reset = doc.getElementById('pxReset');
    var tabs = doc.getElementById('pxTabs');
    var head = doc.getElementById('pxResH'), count = doc.getElementById('pxCount'), out = doc.getElementById('pxList');
    var pages = doc.getElementById('pxPages'), live = doc.getElementById('pxLive');
    var meta = null, shards = [], all = null, hay = [], timer = 0, firstRun = true;

    function readUrl() {
      var p = new URLSearchParams(location.search);
      var page = parseInt(p.get('page') || p.get('pageNumber') || '1', 10);
      return {
        q: (p.get('q') || p.get('Search_Data') || '').trim(),
        type: TYPES[p.get('type')] ? p.get('type') : '',
        page: page > 0 ? page : 1
      };
    }
    function toUrl(s) {
      var p = new URLSearchParams();
      if (s.q) p.set('q', s.q);
      if (s.type) p.set('type', s.type);
      if (s.page > 1) p.set('page', s.page);
      var q = p.toString();
      return LIST + (q ? '?' + q : '');
    }
    function filtered(s) { return !!(s.q || s.type); }
    function shard(k) {
      if (!shards[k]) shards[k] = json(DATA + 's' + k + '.json');
      return shards[k];
    }
    function loadAll() {
      if (all) return Promise.resolve(all);
      var ks = [];
      for (var k = 0; k * meta.per < meta.n; k++) ks.push(shard(k));
      return Promise.all(ks).then(function (parts) { all = [].concat.apply([], parts); return all; });
    }
    function haystack(i) {
      if (hay[i] == null) { var r = all[i]; hay[i] = fold(r[2] + ' ' + r[3] + ' ' + r[4] + ' ' + r[5] + ' ' + r[1]); }
      return hay[i];
    }

    function rowsFor(s) {
      var start = (s.page - 1) * PAGE;
      if (!filtered(s)) {
        if (start >= meta.n) return Promise.resolve({ total: meta.n, rows: [] });
        var k = Math.floor(start / meta.per);
        return shard(k).then(function (rows) {
          var off = start - k * meta.per;
          return { total: meta.n, rows: rows.slice(off, off + PAGE).map(function (r, j) { return { n: start + j + 1, r: r }; }) };
        });
      }
      return loadAll().then(function () {
        var terms = fold(s.q).split(/\s+/).filter(Boolean), hits = [];
        for (var i = 0; i < all.length; i++) {
          if (s.type && all[i][0] !== s.type) continue;
          if (terms.length) {
            var h = haystack(i), ok = true;
            for (var t = 0; t < terms.length; t++) if (h.indexOf(terms[t]) < 0) { ok = false; break; }
            if (!ok) continue;
          }
          hits.push(i);
        }
        return { total: hits.length, rows: hits.slice(start, start + PAGE).map(function (i) { return { n: i + 1, r: all[i] }; }) };
      });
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
    function item(x, re) {
      var r = x.r, href = VIEW + '?n=' + x.n;
      return '<li class="px-t-' + esc(r[0]) + '">' + tag(r[0], r[1]) +
        '<h3><a href="' + href + '">' + hl(r[2], re) + '</a></h3>' +
        (r[3] ? '<p class="px-by">' + hl(r[3], re) + '</p>' : '') +
        (r[4] ? '<p class="px-in">' + hl(r[4], re) + '</p>' : '') +
        '<p class="px-links"><a class="px-det" href="' + href + '">Details<span class="ix-sr">: ' + esc(r[2]) + '</span>' +
        ' <i class="bi bi-arrow-right" aria-hidden="true"></i></a>' +
        (r[5] ? doiHtml(r[5], 'px-doi px-out') : '') +
        '</p></li>';
    }

    function setTabs(s) {
      [].forEach.call(tabs.querySelectorAll('a'), function (a) {
        var on = (a.getAttribute('data-type') || '') === s.type;
        if (on) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current');
        a.href = toUrl({ q: s.q, type: a.getAttribute('data-type') || '', page: 1 });
      });
    }

    function pager(s, total) {
      var last = Math.max(1, Math.ceil(total / PAGE));
      if (last === 1) { pages.hidden = true; pages.innerHTML = ''; return; }
      pages.hidden = false;
      function link(p, label, rel) {
        if (p < 1 || p > last) return '<span class="px-off" aria-disabled="true">' + label + '</span>';
        return '<a href="' + esc(toUrl({ q: s.q, type: s.type, page: p })) + '" data-page="' + p + '" rel="' + rel + '">' + label + '</a>';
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
      reset.hidden = !filtered(s);
      setTabs(s);
      app.setAttribute('aria-busy', 'true');
      if (filtered(s) && !all) count.innerHTML = '<span class="px-busy">Loading all ' + num(meta.n) + ' publications…</span>';
      return rowsFor(s).then(function (res) {
        var last = Math.max(1, Math.ceil(res.total / PAGE));
        if (s.page > last && res.total) { s.page = last; history.replaceState(null, '', toUrl(s)); return render(s, focus); }
        var re = marker(s.q);
        head.textContent = s.q ? 'Results for “' + s.q + '”' + (s.type ? ' in ' + TYPES[s.type] : '') : (s.type ? TYPES[s.type] : 'All publications');
        if (!res.total) {
          count.innerHTML = '<b>0</b> publications';
          out.innerHTML = '<li class="px-none"><p><strong>No publications match your search.</strong></p>' +
            '<p>Check the spelling, use fewer words, or choose “All” above the list.</p></li>';
        } else {
          var a = (s.page - 1) * PAGE + 1, b = a + res.rows.length - 1;
          count.innerHTML = 'Showing <b>' + num(a) + '–' + num(b) + '</b> of <b>' + num(res.total) + '</b>';
          out.innerHTML = res.rows.map(function (x) { return item(x, re); }).join('');
        }
        pager(s, res.total);
        doc.title = (s.q ? 'Search: ' + s.q + ' | ' : '') + 'Publications and Patents' + (s.page > 1 ? ' (page ' + s.page + ')' : '') + ' | NIT Rourkela';
        if (!firstRun) live.textContent = res.total ? num(res.total) + ' publications. Page ' + s.page + ' of ' + num(last) + '.' : 'No publications found.';
        firstRun = false;
        try { sessionStorage.setItem('pxBack', toUrl(s)); } catch (e) { /* storage off */ }
        if (focus) { head.focus({ preventScroll: true }); head.scrollIntoView({ block: 'start', behavior: still ? 'auto' : 'smooth' }); }
      }).catch(function () {
        count.innerHTML = '<span class="px-busy">The publication list could not be loaded. Please reload the page.</span>';
      }).then(function () { app.setAttribute('aria-busy', 'false'); });
    }
    function go(s, push, focus) {
      history[push ? 'pushState' : 'replaceState'](null, '', toUrl(s));
      return render(s, focus);
    }

    form.addEventListener('submit', function (e) { e.preventDefault(); clearTimeout(timer); go({ q: qIn.value.trim(), type: readUrl().type, page: 1 }, true, true); });
    qIn.addEventListener('input', function () {
      clearTimeout(timer);
      timer = setTimeout(function () { go({ q: qIn.value.trim(), type: readUrl().type, page: 1 }, false, false); }, 350);
    });
    reset.addEventListener('click', function () { go({ q: '', type: '', page: 1 }, true, false); qIn.focus(); });
    tabs.addEventListener('click', function (e) {
      var a = e.target.closest('a[data-type]');
      if (!a || e.ctrlKey || e.metaKey || e.shiftKey) return;
      e.preventDefault();
      go({ q: readUrl().q, type: a.getAttribute('data-type'), page: 1 }, true, false);
    });
    pages.addEventListener('click', function (e) {
      var a = e.target.closest('a[data-page]');
      if (!a || e.ctrlKey || e.metaKey || e.shiftKey) return;
      e.preventDefault();
      go(Object.assign(readUrl(), { page: +a.getAttribute('data-page') }), true, true);
    });
    pages.addEventListener('submit', function (e) {
      e.preventDefault();
      var inp = doc.getElementById('pxPageN'), p = parseInt(inp.value, 10), max = +inp.max;
      go(Object.assign(readUrl(), { page: Math.min(Math.max(p || 1, 1), max) }), true, true);
    });
    window.addEventListener('popstate', function () { render(readUrl(), true); });

    json(DATA + 'meta.json').then(function (m) {
      meta = m;
      var s = readUrl();
      if (location.search && toUrl(s) !== location.pathname + location.search) history.replaceState(null, '', toUrl(s));
      if (filtered(s) || s.page > 1) render(s, false);
      else { setTabs(s); pager(s, m.n); firstRun = false; }
    }).catch(function () {
      count.innerHTML = '<span class="px-busy">Search is unavailable right now. Please reload the page.</span>';
    });
  }

  /* ================= Details: the official label-and-value table ================= */
  var det = doc.getElementById('pxDetail');
  if (det) detail(det);

  function detail(box) {
    var p = new URLSearchParams(location.search);
    var n = parseInt(p.get('n') || '', 10);
    var backA = doc.getElementById('pxBack');
    try {
      var back = sessionStorage.getItem('pxBack');
      if (backA && back && back.indexOf(LIST) === 0) backA.href = back;
    } catch (e) { /* storage off */ }

    function missing(old) {
      box.removeAttribute('aria-busy');
      box.innerHTML = '<div class="px-none"><p><strong>' + (old ? 'This link points to a publication on the old website.' : 'This publication could not be found.') + '</strong></p>' +
        '<p>Search for it by its title or an author’s name in the publication list.</p>' +
        '<p><a class="ix-btn" href="' + LIST + '">Search publications <i class="bi bi-arrow-right" aria-hidden="true"></i></a></p></div>';
    }
    if (!(n >= 1)) { missing(p.has('id')); return; }

    json(DATA + 'd/' + Math.floor((n - 1) / 100) + '.json').then(function (bucket) {
      var rec = bucket[String(n)];
      if (!rec) throw new Error('none');
      var title = rec.title || 'Publication details';
      doc.getElementById('ipTitle').textContent = title;
      var lede = doc.getElementById('pxLede');
      if (rec.authors) { lede.textContent = rec.authors; lede.hidden = false; }
      doc.title = title + ' | NIT Rourkela';

      var rows = rec.f.map(function (row) {
        var k = row[0], v = row[1];
        if (k === 'Keywords' && rec.kw && rec.kw.length) {
          v = '<ul class="px-kw">' + rec.kw.map(function (w) { return '<li>' + esc(w) + '</li>'; }).join('') + '</ul>';
        }
        return '<div class="px-row' + (k === 'Abstract' ? ' px-row--abs' : '') + '"><dt>' + esc(k) + '</dt><dd>' + v + '</dd></div>';
      }).join('');
      box.innerHTML = tag(rec.t, rec.y) + '<dl class="px-facts">' + rows + '</dl>' +
        (rec.doi && doiLink(rec.doi) ? '<p class="ix-btns">' + doiHtml(rec.doi, 'ix-btn px-out', 'Read the publication') + '</p>' : '');
      // Links that leave the site (the DOI value comes from the data) open in a new tab, like the official site
      Array.prototype.forEach.call(box.querySelectorAll('a[href^="http"]'), function (a) {
        a.target = '_blank';
        a.rel = 'noopener';
      });
      box.removeAttribute('aria-busy');
    }).catch(function () { missing(false); });
  }
})();
