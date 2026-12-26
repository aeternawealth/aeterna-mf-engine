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
