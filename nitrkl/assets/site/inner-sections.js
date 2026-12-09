/* NIT Rourkela: behaviour for the section components of redesigned inner pages (inner-sections.css).
   Steps (.ix-steps): the line joining the numbers grows and shrinks with the scroll position, and
   each number fills in once the line reaches it, in both directions: scrolling back up empties
   them again. Without the script, or for readers who ask for less motion, every step is shown
   complete. */
(function () {
  'use strict';
  var lists = [].slice.call(document.querySelectorAll('.ix-steps'));
  if (!lists.length) return;
  var motion = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  if (motion && motion.matches) return;

  // The reading line: a step counts as reached once its number passes 65% of the window's height
  var MARK = 0.65;

  var states = lists.map(function (list) {
    list.classList.add('is-live');
    return { list: list, items: [].slice.call(list.children), done: -1 };
  });

  var update = function () {
    var line = window.innerHeight * MARK;
    states.forEach(function (s) {
      if (!s.items.length) return;
      var first = s.items[0].getBoundingClientRect();
      var last = s.items[s.items.length - 1].getBoundingClientRect();
      // centre of the first and last numbers (the number sits at the top of each step: 48px, 40px on phones)
      var half = (parseFloat(getComputedStyle(s.items[0], '::before').height) || 48) / 2;
      var start = first.top + half;
      var end = last.top + half;
      var span = Math.max(end - start, 1);
      var done = Math.max(0, Math.min(1, (line - start) / span));
      if (Math.abs(done - s.done) > 0.001) {
        s.done = done;
        s.list.style.setProperty('--ix-done', done.toFixed(4));
      }
      s.items.forEach(function (li) {
        var top = li.getBoundingClientRect().top + half;
        li.classList.toggle('is-in', top <= line);
      });
    });
  };

  var queued = false;
  var onScroll = function () {
    if (queued) return;
    queued = true;
    window.requestAnimationFrame(function () { queued = false; update(); });
  };

  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll, { passive: true });
  update();

  // A reader who turns on "reduce motion" while the page is open gets every step complete at once
  if (motion && motion.addEventListener) {
    motion.addEventListener('change', function (e) {
      if (!e.matches) return;
      window.removeEventListener('scroll', onScroll);
      window.removeEventListener('resize', onScroll);
      states.forEach(function (s) {
        s.list.classList.remove('is-live');
        s.list.style.removeProperty('--ix-done');
        s.items.forEach(function (li) { li.classList.remove('is-in'); });
      });
    });
  }
})();

/* "On this page" for pages whose parts are not all h2 headings (form sections, sections named by
   aria-label): inner.js follows h2 headings only, so this marks the part being read the same way,
   with is-active and aria-current="location". */
(function () {
  'use strict';
  var links = [].slice.call(document.querySelectorAll('.ip-toc a[href^="#"]'));
  if (!links.length) return;
  var targets = links.map(function (a) { return document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1))); });
  if (targets.every(function (t) { return !t || t.tagName === 'H2'; })) return; // inner.js has these

  var current = null;
  var update = function () {
    var line = window.innerHeight * 0.35;
    var active = null;
    targets.forEach(function (t, i) { if (t && t.getBoundingClientRect().top < line) active = i; });
    if (active === current) return;
    current = active;
    links.forEach(function (a, i) {
      var on = i === active;
      a.classList.toggle('is-active', on);
      if (on) a.setAttribute('aria-current', 'location'); else a.removeAttribute('aria-current');
    });
  };
  var queued = false;
  var onScroll = function () {
    if (queued) return;
    queued = true;
    window.requestAnimationFrame(function () { queued = false; update(); });
  };
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll, { passive: true });
  update();
})();

/* Policy chapters (.ix-acc): a button to open or close every chapter at once, a link to a
   chapter opens it, and every chapter is printed open. Without scripts each chapter still
   opens on its own (<details>). */
(function () {
  'use strict';
  var accs = [].slice.call(document.querySelectorAll('.ix-acc'));
  if (!accs.length) return;

  accs.forEach(function (acc) {
    var items = [].slice.call(acc.querySelectorAll(':scope > details'));
    if (items.length < 2) return;
    var bar = document.createElement('div');
    bar.className = 'ix-acc-bar';
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'ix-acc-all';
    bar.appendChild(btn);
    acc.parentNode.insertBefore(bar, acc);
    function sync() {
      var allOpen = items.every(function (d) { return d.open; });
      var noun = acc.getAttribute('data-noun') || 'chapters';
      btn.innerHTML = '<i class="bi bi-list-ul" aria-hidden="true"></i>' + (allOpen ? 'Close all ' : 'Open all ') + noun;
      btn.setAttribute('aria-expanded', allOpen ? 'true' : 'false');
    }
    btn.addEventListener('click', function () {
      var open = !items.every(function (d) { return d.open; });
      items.forEach(function (d) { d.open = open; });
      sync();
    });
    items.forEach(function (d) { d.addEventListener('toggle', sync); });
    sync();
  });

  function openFor(hash) {
    if (!hash || hash.length < 2) return null;
    var el = document.getElementById(decodeURIComponent(hash.slice(1)));
    var d = el && (el.tagName === 'DETAILS' ? el : el.closest('details'));
    if (d && d.closest('.ix-acc')) { d.open = true; return d; }
    return null;
  }
  openFor(location.hash);
  window.addEventListener('hashchange', function () { openFor(location.hash); });
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href^="#"]');
    if (!a) return;
    var d = openFor(a.getAttribute('href'));
    if (d) {
      e.preventDefault();
      var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      d.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' });
      history.replaceState(null, '', a.getAttribute('href'));
      d.querySelector('summary').focus({ preventScroll: true });
    }
  });

  var closed = [];
  window.addEventListener('beforeprint', function () {
    closed = [].slice.call(document.querySelectorAll('.ix-acc details:not([open])'));
    closed.forEach(function (d) { d.open = true; });
  });
  window.addEventListener('afterprint', function () { closed.forEach(function (d) { d.open = false; }); closed = []; });
})();

/* 4. HPC: copy buttons on scripts, and the cluster racks that fill in on view */
(function () {
  var doc = document;
  var live = null;
  function say(t) {
    if (!live) { live = doc.createElement('p'); live.className = 'ix-sr'; live.setAttribute('aria-live', 'polite'); doc.body.appendChild(live); }
    live.textContent = '';
    setTimeout(function () { live.textContent = t; }, 50);
  }
  if (navigator.clipboard && window.isSecureContext !== false) {
    doc.querySelectorAll('.ix-copy[hidden]').forEach(function (b) {
      b.hidden = false;
      var label = b.querySelector('span');
      var orig = label.textContent;
      var timer;
      b.addEventListener('click', function () {
        var code = doc.getElementById(b.getAttribute('aria-controls'));
        if (!code) return;
        navigator.clipboard.writeText(code.textContent.replace(/\s+$/, '') + '\n').then(function () {
          b.classList.add('is-done'); label.textContent = 'Copied';
          say((b.getAttribute('data-what') || 'Script') + ' copied to the clipboard');
          clearTimeout(timer);
          timer = setTimeout(function () { b.classList.remove('is-done'); label.textContent = orig; }, 2000);
        }, function () { say('Could not copy. Select the text and copy it instead.'); });
      });
    });
  }
  var racks = doc.querySelectorAll('.ix-rack');
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!racks.length || reduce || !('IntersectionObserver' in window)) return;
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (e) {
      if (!e.isIntersecting) return;
      e.target.classList.add('is-in');
      io.unobserve(e.target);
    });
  }, { threshold: 0.35 });
  racks.forEach(function (r) {
    var box = r.getBoundingClientRect();
    if (box.top < innerHeight && box.bottom > 0) return;
    r.classList.add('is-wait');
    io.observe(r);
  });
})();
