/* the message at the foot of /invest/portfolio-review/: what is typed becomes the WhatsApp message. Nothing leaves the page before that. */
document.querySelectorAll("[data-rv-send]").forEach(function(f){var t=f.querySelector("textarea"),a=f.querySelector("a"),base=a.href.split("?")[0];function put(){a.href=base+"?text="+encodeURIComponent(t.value)}t.addEventListener("input",put);put()});
