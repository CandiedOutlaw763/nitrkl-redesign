/* NIT Rourkela: shared polish for our redesigned sections. Cards and rows fade up each time they scroll into view,
   scrolling down or back up, including rows a page draws later (search results, next page). Off for reduced motion. */
(function () {
  'use strict';
  var still = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (still || !('IntersectionObserver' in window)) return;
  var SEL = '.ix-figs > div, .ix-cards > li, .ix-units > li, .ix-paths > li, .ix-path > li, .ix-notes > li, .ix-sub > li, .ix-flow > li, ' +
    '.px-list > li, .sm-item, .fs-people > li, .jb-card, .jb-path, .jb-past-i, ' +
    '.ipr-docs > li, .ipr-reach > li, .ipr-people > li, .ipr-pair > div';
  document.documentElement.classList.add('pl-js');
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (e) { e.target.classList.toggle('pl-in', e.isIntersecting); });
  }, { rootMargin: '0px 0px -24px 0px', threshold: 0 });
  function scan() {
    var i = 0;
    [].forEach.call(document.querySelectorAll(SEL), function (el) {
      if (el.classList.contains('pl-rv')) return;
      el.classList.add('pl-rv');
      el.style.setProperty('--pl-d', (i++ % 6) * 0.06 + 's');
      io.observe(el);
    });
  }
  scan();
  var queued = false;
  new MutationObserver(function () {
    if (queued) return;
    queued = true;
    requestAnimationFrame(function () { queued = false; scan(); });
  }).observe(document.getElementById('ipBody') || document.body, { childList: true, subtree: true });
  window.addEventListener('beforeprint', function () {
    [].forEach.call(document.querySelectorAll('.pl-rv'), function (el) { el.classList.add('pl-in'); });
  });
})();
