/* The home page (Jan 2027): the fund finder on the opening figure, the review form and the phone bar. */
(function(){
  var view = document.querySelector('[data-view="home"]');
  if (!view) return;

  /* the fund finder: every dot is one fund (same order as the rows in #ax-data, written by site/home_page.py from
     funds.json). Typing a name or touching a dot reads out what that fund's own page publishes. */
  (function(){
    var src = document.getElementById('ax-data'), read = document.getElementById('ax-read'), q = document.getElementById('ax-q'),
        opts = document.getElementById('ax-opts'), plot = view.querySelector('.ax-plot');
    if (!src || !read || !plot) return;
    var D; try { D = JSON.parse(src.textContent); } catch (e) { return; }
    var F = D.f, idle = read.innerHTML, cur = -1, act = -1, shown = [];
    function esc(s){ return String(s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
    function ord(n){ var t = n % 100; return n + (t >= 10 && t <= 20 ? 'th' : ({1:'st',2:'nd',3:'rd'})[n % 10] || 'th'); }
    function pc(x){ return x === 0 ? '0.0%' : (x > 0 ? '+' : '\u2212') + Math.abs(x).toFixed(1) + '%'; }
    function svgs(){ return [].slice.call(plot.querySelectorAll('svg.ax-dots')); }
    function select(i){
      if (cur === i) return;
      cur = i;
      svgs().forEach(function(s){
        var old = s.querySelector('circle.on'); if (old) old.classList.remove('on');
        var ring = s.querySelector('.ax-ring'), c = i < 0 ? null : s.querySelector('circle[data-i="' + i + '"]');
        if (c) { c.classList.add('on'); ring.setAttribute('cx', c.getAttribute('cx')); ring.setAttribute('cy', c.getAttribute('cy')); }
        else { ring.setAttribute('cx', -99); ring.setAttribute('cy', -99); }
      });
      if (i < 0) { read.innerHTML = idle; return; }
      var f = F[i], amc = f[8] >= 0 ? D.amc[f[8]] : null;
      read.innerHTML = '<p class="ax-read-name"><a href="' + esc(f[6]) + '">' + esc(f[0]) + '</a></p>'
        + '<p><b>' + ord(f[2]) + ' of ' + f[3] + '</b> Regular plans in ' + esc(f[1]) + '. <b>' + pc(f[4]) + ' a year</b> against its index over three years. '
        + 'Rated <b>' + esc(f[5]) + '</b> (' + esc(D.word[f[5]] || '') + ' in its group)' + (f[7] ? ', with a flag explained on its page' : '') + '.</p>'
        + '<p class="ax-read-foot">A track record, not a forecast. '
        + (amc ? 'Scheme documents (SID and KIM): <a href="' + esc(amc[1]) + '" target="_blank" rel="noopener">' + esc(amc[0]) + '</a>.' : 'Read the scheme documents on the fund house\u2019s website.') + '</p>';
    }
    /* the nearest dot to the pointer, in the drawing that is showing */
    function nearest(ev){
      var s = svgs().filter(function(x){ return x.getBoundingClientRect().width > 0; })[0]; if (!s) return -1;
      var r = s.getBoundingClientRect(), vb = s.viewBox.baseVal, k = vb.width / r.width, x = (ev.clientX - r.left) * k, y = (ev.clientY - r.top) * k;
      var best = -1, bd = Math.pow(22 * k, 2), cs = s.querySelectorAll('circle[data-i]');
      for (var j = 0; j < cs.length; j++) { var dx = cs[j].cx.baseVal.value - x, dy = cs[j].cy.baseVal.value - y, d = dx * dx + dy * dy; if (d < bd) { bd = d; best = +cs[j].getAttribute('data-i'); } }
      return best;
    }
    plot.addEventListener('pointermove', function(ev){ if (ev.pointerType === 'mouse') { var i = nearest(ev); if (i >= 0) select(i); } });
    plot.addEventListener('click', function(ev){ var i = nearest(ev); if (i >= 0) select(i); });
    if (!q || !opts) return;
    function close(){ opts.hidden = true; q.setAttribute('aria-expanded', 'false'); q.removeAttribute('aria-activedescendant'); act = -1; }
    function mark(){ [].forEach.call(opts.children, function(li, n){ li.setAttribute('aria-selected', n === act ? 'true' : 'false'); });
      if (act >= 0 && opts.children[act]) { q.setAttribute('aria-activedescendant', opts.children[act].id); opts.children[act].scrollIntoView({block: 'nearest'}); } }
    function list(){
      var words = q.value.toLowerCase().split(/\s+/).filter(Boolean); shown = [];
      if (!words.length || q.value.trim().length < 2) { close(); return; }
      for (var i = 0; i < F.length && shown.length < 40; i++) { var n = F[i][0].toLowerCase(); if (words.every(function(w){ return n.indexOf(w) >= 0; })) shown.push(i); }
      shown.sort(function(a, b){ return F[a][0].localeCompare(F[b][0]); }); shown = shown.slice(0, 7);
      opts.innerHTML = shown.map(function(i, n){ return '<li role="option" id="ax-o' + n + '" data-i="' + i + '" aria-selected="false">' + esc(F[i][0]) + '<small>' + esc(F[i][1]) + '</small></li>'; }).join('')
        + '<li class="ax-none" role="presentation">' + (shown.length ? 'Not here? ' : 'No actively managed equity fund by that name. ') + '<a href="/mutual-funds/">Every fund record</a></li>';
      opts.hidden = false; q.setAttribute('aria-expanded', 'true'); act = shown.length ? 0 : -1; mark();
    }
    function pick(i){ q.value = F[i][0]; close(); select(i); }
    q.addEventListener('input', list);
    q.addEventListener('focus', function(){ if (q.value.trim().length >= 2) list(); });
    q.addEventListener('keydown', function(ev){
      if (opts.hidden) return;
      if (ev.key === 'ArrowDown') { ev.preventDefault(); act = Math.min(shown.length - 1, act + 1); mark(); }
      else if (ev.key === 'ArrowUp') { ev.preventDefault(); act = Math.max(0, act - 1); mark(); }
      else if (ev.key === 'Enter') { ev.preventDefault(); if (act >= 0) pick(shown[act]); }
      else if (ev.key === 'Escape') close();
    });
    opts.addEventListener('pointerdown', function(ev){ var li = ev.target.closest('li[data-i]'); if (li) { ev.preventDefault(); pick(+li.getAttribute('data-i')); } });
    document.addEventListener('pointerdown', function(ev){ if (!ev.target.closest('.ax-combo')) close(); });
  })();

  /* call-back form: to the owner's enquiries sheet when the app has a lead address (window.aeLead), otherwise WhatsApp
     opens with the details filled in. The thank-you message says which happened. */
  var f = document.getElementById('axBook');
  if (f) f.addEventListener('submit', function(ev){
    ev.preventDefault();
    if (!f.checkValidity()) { f.reportValidity(); return; }
    var v = function(n){ var el = f.elements[n]; return el ? (el.type === 'checkbox' ? (el.checked ? 'yes' : '') : (el.value || '').trim()) : ''; };
    if (v('website')) return;   // only bots fill the hidden field
    var name = v('name'), first = name.split(/\s+/)[0];
    var msg = 'Free family review. Invested: ' + (v('size') || 'not given') + (v('abroad') ? '. Someone in the family lives outside India.' : '.');
    var done = f.parentNode.querySelector('.ax-done'), out = done.querySelector('[data-msg]');
    done.querySelector('[data-n]').textContent = first ? ', ' + first : '';
    function show(t){ out.textContent = t; f.hidden = true; done.hidden = false; done.focus(); }
    if (window.aeLeadOn && window.aeLead) {
      window.aeLead({name: name, phone: v('phone'), city: v('city'), interest: 'Free review', message: msg});
      show('We’ll message you on WhatsApp within one working day to fix a time for your review.');
    } else {
      var text = 'Hello Aeterna, I’d like a free written review of my family’s investments. Name: ' + name + '. Mobile: ' + v('phone')
        + (v('city') ? '. City: ' + v('city') : '') + '. ' + msg;
      window.open('https://wa.me/' + f.getAttribute('data-wa') + '?text=' + encodeURIComponent(text), '_blank', 'noopener');
      show('WhatsApp has opened with your details: press send, and we’ll reply within one working day to fix a time for your review.');
    }
  });

  /* phone booking bar: shown once the hero is off screen, hidden while the booking form is on screen or another view is open */
  var bar = document.querySelector('.ax-bar'), hero = view.querySelector('[data-hero]'), book = document.getElementById('book');
  function viewOn(){ var on = !view.hidden; document.body.classList.toggle('ax-off', !on); document.body.classList.toggle('ax-has-bar', on && !!bar); }
  viewOn();
  if ('MutationObserver' in window) new MutationObserver(viewOn).observe(view, {attributes: true, attributeFilter: ['hidden']});
  if (bar && 'IntersectionObserver' in window) {
    var heroOut = false, bookIn = false;
    var upd = function(){ bar.classList.toggle('show', heroOut && !bookIn); };
    if (hero) new IntersectionObserver(function(es){ heroOut = !es[es.length - 1].isIntersecting; upd(); }).observe(hero);
    if (book) new IntersectionObserver(function(es){ bookIn = es[es.length - 1].isIntersecting; upd(); }).observe(book);
  } else if (bar) bar.classList.add('show');
})();
