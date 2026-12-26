/* the letter to a bank or an app: one press copies it. Without a script, or where copying is not allowed, the button stays hidden */
(function () {
  var b = document.querySelector('[data-copy]');
  if (!b || !navigator.clipboard) return;
  var sheet = b.closest('.kt-sheet'), label = b.textContent, n = 0;
  b.hidden = false;
  b.setAttribute('aria-live', 'polite');
  b.addEventListener('click', function () {
    var t = [].map.call(sheet.querySelectorAll(':scope > p, :scope > ol > li'), function (e) { return (e.tagName === 'LI' ? ++n + '. ' : '') + e.textContent; }).join('\n\n');
    n = 0;
    navigator.clipboard.writeText(t).then(function () { b.textContent = 'Copied'; }, function () { b.textContent = 'Select it to copy'; });
    setTimeout(function () { b.textContent = label; }, 2500);
  });
})();
/* a link to a section that a phone keeps folded opens it first */
(function () {
  function to(id) { var s = id && document.getElementById(id), x = s && s.closest('.wh-later'); if (x) x.open = true; }
  to(location.hash.slice(1));
  document.addEventListener('click', function (e) { var a = e.target.closest('a[href^="#"]'); if (a) to(a.getAttribute('href').slice(1)); });
})();
