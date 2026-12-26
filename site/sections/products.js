/* /invest/deposits-and-schemes/ on a phone: each scheme shows its name, its sum and its lock; the rest opens at a press. Without a script all of it shows */
(function () {
  var t = document.querySelector('.pr-sch');
  if (!t) return;
  [].forEach.call(t.tBodies[0].rows, function (r) {
    var td = document.createElement('td'), b = document.createElement('button');
    td.className = 'pr-x'; td.setAttribute('role', 'cell');
    b.type = 'button'; b.textContent = 'Who it is for, and the tax'; b.setAttribute('aria-expanded', 'false');
    b.addEventListener('click', function () { b.setAttribute('aria-expanded', String(r.classList.toggle('open'))); });
    td.appendChild(b); r.appendChild(td);
  });
  t.classList.add('cut');
})();
