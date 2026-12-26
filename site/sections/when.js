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
