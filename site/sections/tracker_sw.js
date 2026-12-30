/* lets /portfolio-tracker/ open without a signal: the newest copy when it comes within a second or so, the last one kept when the signal is weak or gone.
   Files whose address carries their version never change, so the kept one is used at once.
   It keeps the site's own files only, one version of each. A family's list is in the page's storage, never here. */
var BOX='aeterna-tracker-7';
self.addEventListener('install',function(){self.skipWaiting()});
self.addEventListener('activate',function(e){e.waitUntil(caches.keys().then(function(k){return Promise.all(k.filter(function(x){return x.indexOf('aeterna-tracker-')===0&&x!==BOX}).map(function(x){return caches.delete(x)}))}).then(function(){return self.clients.claim()}))});
function keep(box,req,r){var u=new URL(req.url||req,location.origin).href;return box.matchAll(u,{ignoreSearch:true}).then(function(){return box.keys(u,{ignoreSearch:true})}).then(function(old){return Promise.all(old.filter(function(q){return q.url!==u}).map(function(q){return box.delete(q)}))}).then(function(){return box.put(u,r)})}
/* a new page is kept only after every script and style it names is: otherwise a weak signal on the day of a change would leave a page that cannot open */
function whole(box,req,r){return r.clone().text().then(function(t){var need=(t.match(/\/assets\/[^"'\s>]+[?&]v=[\w.]+/g)||[]).filter(function(x,i,a){return a.indexOf(x)===i});
 return Promise.all(need.map(function(x){var u=new URL(x,location.origin).href;return box.match(u).then(function(h){return h||fetch(u).then(function(q){if(!q.ok)throw Error(u);return keep(box,u,q)})})}))}).then(function(){return keep(box,req,r)},function(){})}
self.addEventListener('fetch',function(e){var u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==location.origin)return;
 var fixed=/^\/fonts\//.test(u.pathname)||/^\/assets\/pdf-/.test(u.pathname)||/^\/assets\//.test(u.pathname)&&/[?&]v=/.test(u.search);
 var work=caches.open(BOX).then(function(box){return box.match(u.href).then(function(old){if(old&&fixed)return[old];
  var net=fetch(e.request).then(function(r){if(r.ok&&r.type==='basic')e.waitUntil((e.request.mode==='navigate'?whole:keep)(box,e.request,r.clone()));return r});
  if(!old)return[fixed?net.catch(function(){return box.match(u.href,{ignoreSearch:true}).then(function(h){if(!h)throw 0;return h})}):net];
  return[Promise.race([net.catch(function(){return old}),new Promise(function(go){setTimeout(function(){go(old)},e.request.mode==='navigate'?3000:1200)})]),net.catch(function(){})]})});
 e.respondWith(work.then(function(w){return w[0]}).catch(function(){return Response.error()}));e.waitUntil(work.then(function(w){return w[1]},function(){}))});
/* the first visit loads its files before this worker is awake: the page then sends their addresses */
self.addEventListener('message',function(e){if(!e.data||!Array.isArray(e.data.keep))return;e.waitUntil(caches.open(BOX).then(function(box){return Promise.all(e.data.keep.filter(function(x){return new URL(x,location.origin).origin===location.origin}).map(function(x){return box.match(x).then(function(h){return h||fetch(x).then(function(r){if(r.ok)return keep(box,x,r)},function(){})})}))}))});
