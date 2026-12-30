/* /contact/: three choices write the first WhatsApp message */
(function () {
  var box = document.querySelector('[data-first]');
  if (!box) return;
  var form = box.querySelector('form'), text = box.querySelector('[data-t]'), link = box.querySelector('.fm-out a');
  var val = function (id) { var e = form.querySelector('#' + id) || form.querySelector('input[name="' + id + '"]:checked'); return e ? e.value : ''; };
  form.addEventListener('change', function () {
    var sum = val('fs'), how = val('fh');
    var t = 'Hello Aeterna, we would like to talk about ' + val('fw') + '.' + (sum ? ' It is ' + sum + '.' : '') + (how ? ' ' + how : '');
    text.textContent = t;
    link.href = link.href.split('?')[0] + '?text=' + encodeURIComponent(t);
  });
})();

/* /how-we-are-paid/: a sum, and a year's commission on it at the industry's average */
document.addEventListener('DOMContentLoaded', function () {
  var box = document.querySelector('[data-rs]'), i = document.getElementById('rs');
  if (!box || !window.KT) return;
  var k = box.dataset.rs.split(',').map(Number), near = function (v) { var s = v < 1000 ? 10 : 100; return KT.inr(Math.round(v / s) * s); };
  i.addEventListener('input', function () {
    var v = KT.parse(i.value);
    if (!(v > 0)) return;
    ['a', 'b', 'c'].forEach(function (n, j) { box.querySelector('[data-' + n + ']').textContent = near(v * k[j] / 100); });
  });
});
