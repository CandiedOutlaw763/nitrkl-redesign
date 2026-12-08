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
