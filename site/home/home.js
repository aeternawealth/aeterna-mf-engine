/* The home page (Jan 2027, fourth design). The page is complete without this file. */
(function () {
  var root = document.documentElement;
  var view = document.querySelector('.hx[data-view="home"]');
  if (!view) return;

  // this page's header and footer show with the home view; the site's own show with the app's other views
  function chrome() { root.classList.toggle('hx-off', view.hidden); }
  if ('MutationObserver' in window) new MutationObserver(chrome).observe(view, { attributes: true, attributeFilter: ['hidden'] });
  chrome();

  // light or dark: the site's own key, so the choice holds on every page
  document.querySelectorAll('[data-hx-theme]').forEach(function (b) {
    b.addEventListener('click', function () {
      var next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem('aw-theme', next); } catch (e) {}
      document.querySelectorAll('[data-theme-set]').forEach(function (x) { x.setAttribute('aria-pressed', x.getAttribute('data-theme-set') === next); });
    });
  });

  // phone menu: Escape closes it and returns focus; a click outside closes it
  var menu = document.querySelector('.hx-menu');
  if (menu) {
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && menu.open) { menu.open = false; menu.querySelector('summary').focus(); }
    });
    document.addEventListener('click', function (e) { if (menu.open && !menu.contains(e.target)) menu.open = false; });
  }

  // the sample review on a phone: the kept rows are folded behind one control
  var fold = document.querySelector('[data-hx-fold]'), hold = document.getElementById('hx-hold');
  if (fold && hold) {
    fold.setAttribute('data-label', fold.textContent);
    fold.addEventListener('click', function () {
      var all = hold.classList.toggle('hx-all');
      fold.setAttribute('aria-expanded', all ? 'true' : 'false');
      fold.textContent = all ? 'Show only what changes' : fold.getAttribute('data-label');
      fold.previousElementSibling.hidden = all;
    });
  }

  // the tax example arrives once, when it is first seen
  var tax = document.querySelector('.hx-tax[data-hx-reveal]');
  if (tax) {
    if ('IntersectionObserver' in window) {
      var io = new IntersectionObserver(function (es) {
        es.forEach(function (e) { if (e.isIntersecting) { tax.classList.add('hx-in'); io.disconnect(); } });
      }, { threshold: 0.25 });
      io.observe(tax);
    } else { tax.classList.add('hx-in'); }
  }

  // phone: a slim bar with the one action, between the first screen's button and the last
  var bar = document.querySelector('[data-hx-askbar]');
  var marks = document.querySelectorAll('[data-hx-cta]');
  if (bar && marks.length && 'IntersectionObserver' in window) {
    var seen = new Set();
    var io2 = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) seen.add(e.target); else seen.delete(e.target); });
      bar.hidden = seen.size > 0;
    });
    marks.forEach(function (m) { io2.observe(m); });
  }
})();
