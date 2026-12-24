/* The home page (Jan 2027): the call-back form and the phone booking bar. Nothing else on the page needs a script. */
(function(){
  var view = document.querySelector('[data-view="home"]');
  if (!view) return;

  /* call-back form: to the owner's enquiries sheet when the app has a lead address (window.aeLead), otherwise WhatsApp
     opens with the details filled in. The thank-you message says which happened. */
  var f = document.getElementById('axBook');
  if (f) f.addEventListener('submit', function(ev){
    ev.preventDefault();
    if (!f.checkValidity()) { f.reportValidity(); return; }
    var v = function(n){ var el = f.elements[n]; return el ? (el.type === 'checkbox' ? (el.checked ? 'yes' : '') : (el.value || '').trim()) : ''; };
    if (v('website')) return;   // only bots fill the hidden field
    var name = v('name'), first = name.split(/\s+/)[0];
    var msg = 'Free family review. Mutual funds: ' + (v('size') || 'not given') + (v('abroad') ? '. Someone in the family lives outside India.' : '.');
    var done = f.parentNode.querySelector('.ax-done'), out = done.querySelector('[data-msg]');
    done.querySelector('[data-n]').textContent = first ? ', ' + first : '';
    function show(t){ out.textContent = t; f.hidden = true; done.hidden = false; done.focus(); }
    if (window.aeLeadOn && window.aeLead) {
      window.aeLead({name: name, phone: v('phone'), city: v('city'), interest: 'Free review', message: msg});
      show('We’ll message you on WhatsApp within one working day to fix a time for your review.');
    } else {
      var text = 'Hello Aeterna, I’d like a free written review of my family’s mutual funds. Name: ' + name + '. Mobile: ' + v('phone')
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
