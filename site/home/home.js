/* Home page (Dec 2026): the race, the market map and the sieve. Called by the app once its fund list has loaded:
   AWHome(S) with S.funds (funds-lite.json), S.meta and S.urls (fund code -> page). */
window.AWHome = function (S) {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  if (!$("hxRace")) return;
  var root = $("hxRace").closest(".hx");
  var reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  var coarse = matchMedia("(hover: none)").matches;
  var MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  var mlabel = function (s) { return MON[+s.slice(5, 7) - 1] + " " + s.slice(0, 4); };
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };
  var sgn = function (v, d) { var s = Math.abs(v).toFixed(d); return (+s === 0 ? "" : v > 0 ? "+" : "−") + s; };
  var pctx = function (r) { return sgn((r - 1) * 100, 0) + "%"; };          // a ratio as a percentage lead: 1.34 -> +34%
  var pts = function (x) { return x == null ? "–" : sgn(x * 100, 1) + " pts"; };
  var url = function (f) { return (S.urls && S.urls[f.code]) || "/mutual-funds/"; };
  var col = function (n) { return getComputedStyle(root).getPropertyValue(n).trim(); };
  var title = function (n) { return /[a-z]/.test(n) ? n : n.toLowerCase().replace(/\b([a-z])/g, function (c) { return c.toUpperCase(); }).replace(/\b(Sbi|Icici|Hdfc|Uti|Dsp|Lic|Hsbc|Itc|Psu|Elss|Esg|Mnc|Bse|Nifty|Idfc|Jm|Pgim|Iti|Nj|Trust|Bnp)\b/g, function (w) { return ["Nifty", "Trust"].indexOf(w) >= 0 ? w : w.toUpperCase(); }); };
  var short = function (n) { return title(n).replace(/\s+Fund$/i, "").replace(/\s+-\s+Regular.*$/i, ""); };
  var TIERW = { "A+": "A+", "A": "A", "B": "B", "C": "C", "Unrated": "Unrated" };
  var BL = { "NIFTY 500": "Nifty 500 TRI", "NIFTY 100": "Nifty 100 TRI", "NIFTY MIDCAP 150": "Nifty Midcap 150 TRI", "NIFTY SMALLCAP 250": "Nifty Smallcap 250 TRI",
             "NIFTY LARGEMIDCAP 250": "Nifty LargeMidcap 250 TRI", "NIFTY500 MULTICAP 50:25:25": "Nifty 500 Multicap 50:25:25 TRI" };
  var reg = S.funds.filter(function (f) { return f.plan_type === "Regular" && f.category !== "Index Fund"; });

  /* ================================================================ the race */
  var CATS = [["Flexi Cap", "flexi-cap"], ["Large Cap", "large-cap"], ["Mid Cap", "mid-cap"], ["Small Cap", "small-cap"], ["Large & Mid Cap", "large-mid-cap"],
              ["Multi Cap", "multi-cap"], ["Focused", "focused"], ["ELSS", "elss"], ["Value / Contra", "value-contra"]];
  var cv = $("hxRace"), ctx = cv.getContext("2d"), box = $("hxBox"), tip = $("hxTip"), scrub = $("hxScrub");
  var benchP = fetch("/data/series/bench.json").then(function (r) { return r.json(); });
  var cache = {}, R = null, cur = 0, timer = null, follow = null, hover = null, W = 0, H = 0, played = false;
  var PAD = { l: 52, r: 14, t: 16, b: 26 };

  $("hxChips").innerHTML = CATS.map(function (c, i) { return '<button type="button" aria-pressed="' + (i === 0) + '" data-i="' + i + '">' + esc(c[0]) + "</button>"; }).join("");
  $("hxChips").addEventListener("click", function (e) {
    var b = e.target.closest("button"); if (!b) return;
    [].forEach.call($("hxChips").children, function (x) { x.setAttribute("aria-pressed", x === b); });
    pick(+b.dataset.i, false);
  });

  function pick(i, animate) {
    var c = CATS[i];
    if (!cache[c[1]]) cache[c[1]] = fetch("/data/series/" + c[1] + ".json").then(function (r) { return r.json(); });
    Promise.all([cache[c[1]], benchP]).then(function (a) { R = build(c[0], a[0], a[1]); follow = null; $("hxFollow").value = ""; ready(animate); })
      .catch(function () { $("hxTallyK").textContent = "The race could not be loaded. Please refresh the page."; });
  }

  function build(cat, ser, bench) {
    var funds = reg.filter(function (f) { return f.category === cat; });
    var bkey = (funds.find(function (f) { return f.benchmark; }) || {}).benchmark;
    var B = bench.tri[bkey]; if (!B) return null;
    var start = ser.months.indexOf("2013-01"); if (start < 0) start = 0;
    var months = ser.months.slice(start), bOff = bench.months.indexOf(months[0]);
    var lines = [];
    funds.forEach(function (f) {
      var nav = ser.nav[String(f.code)]; if (!nav) return;
      var v = [], i0 = -1;
      for (var t = 0; t < months.length; t++) {
        var n = nav[start + t], b = B[bOff + t];
        if (i0 < 0 && n != null && b != null) i0 = t;
        v.push(i0 >= 0 && n != null && b != null ? (n / nav[start + i0]) / (b / B[bOff + i0]) : null);
      }
      if (i0 >= 0 && i0 < months.length - 6) lines.push({ f: f, v: v, i0: i0 });
    });
    var lo = 1, hi = 1;
    lines.forEach(function (L) { L.v.forEach(function (x) { if (x != null) { if (x < lo) lo = x; if (x > hi) hi = x; } }); });
    return { cat: cat, bench: BL[bkey] || bkey, months: months, lines: lines, lo: Math.max(lo, 0.3), hi: Math.min(hi, 4) };
  }

  function size() {
    var r = box.getBoundingClientRect(), d = window.devicePixelRatio || 1;
    W = r.width; H = r.height; cv.width = Math.round(W * d); cv.height = Math.round(H * d); ctx.setTransform(d, 0, 0, d, 0, 0);
    PAD.l = W < 480 ? 46 : 54;
  }
  var X = function (t) { return PAD.l + (W - PAD.l - PAD.r) * t / (R.months.length - 1); };
  var Y = function (r) { var a = Math.log(R.lo * 0.96), b = Math.log(R.hi * 1.04); return PAD.t + (H - PAD.t - PAD.b) * (1 - (Math.log(r) - a) / (b - a)); };

  function draw() {
    if (!R || !W) return;
    ctx.clearRect(0, 0, W, H);
    var ink = col("--ink"), ink2 = col("--ink-2"), rule = col("--rule"), ahead = col("--hx-ahead"), behind = col("--hx-behind"), line = col("--hx-line");
    ctx.font = "12px " + col("--f-body"); ctx.textBaseline = "middle";
    [0.5, 0.67, 1.5, 2, 3].forEach(function (g) {
      if (g < R.lo * 0.96 || g > R.hi * 1.04) return;
      var y = Y(g); ctx.strokeStyle = rule; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(PAD.l, y); ctx.lineTo(W - PAD.r, y); ctx.stroke();
      ctx.fillStyle = ink2; ctx.textAlign = "right"; ctx.fillText(g >= 1 ? (g === 1.5 ? "+50%" : g + "×") : "−" + Math.round((1 - g) * 100) + "%", PAD.l - 8, y);
    });
    ctx.textAlign = "center"; ctx.fillStyle = ink2;
    for (var t = 0; t < R.months.length; t++) if (R.months[t].slice(5) === "01" && (+R.months[t].slice(0, 4)) % (W < 560 ? 3 : 2) === 1) ctx.fillText(R.months[t].slice(0, 4), X(t), H - 10);
    var alpha = R.lines.length > 40 ? 0.42 : 0.55, followed = null;
    R.lines.forEach(function (L) {
      if (L.i0 > cur) return;
      var last = L.v[cur]; if (last == null) return;
      if (follow && L.f.code === follow) { followed = L; return; }
      ctx.globalAlpha = hover && hover !== L ? alpha * 0.45 : hover === L ? 1 : alpha;
      ctx.strokeStyle = last >= 1 ? ahead : behind; ctx.lineWidth = hover === L ? 2.2 : 1.15; path(L);
    });
    ctx.globalAlpha = 1;
    var y1 = Y(1); ctx.strokeStyle = line; ctx.lineWidth = 2.2; ctx.beginPath(); ctx.moveTo(PAD.l, y1); ctx.lineTo(X(cur), y1); ctx.stroke();
    ctx.fillStyle = line; ctx.textAlign = "left"; ctx.font = "600 12px " + col("--f-body");
    var bw = ctx.measureText(R.bench).width; ctx.fillStyle = col("--paper"); ctx.globalAlpha = 0.85; ctx.fillRect(PAD.l + 6, y1 - 20, bw + 8, 16); ctx.globalAlpha = 1;
    ctx.fillStyle = line; ctx.fillText(R.bench, PAD.l + 10, y1 - 12);
    ctx.textAlign = "right"; ctx.fillText("level", PAD.l - 8, y1);
    if (followed) {
      ctx.strokeStyle = ink; ctx.lineWidth = 2.6; path(followed);
      var yy = Y(followed.v[cur]); ctx.fillStyle = ink; ctx.beginPath(); ctx.arc(X(cur), yy, 4, 0, 7); ctx.fill();
    }
    $("hxYear").textContent = R.months[cur].slice(0, 4);
  }
  function path(L) {
    ctx.beginPath(); var on = false;
    for (var t = L.i0; t <= cur; t++) { var v = L.v[t]; if (v == null) { on = false; continue; } var x = X(t), y = Y(v); if (on) ctx.lineTo(x, y); else { ctx.moveTo(x, y); on = true; } }
    ctx.stroke();
  }

  function side() {
    if (!R) return;
    var run = R.lines.filter(function (L) { return L.i0 <= cur && L.v[cur] != null; });
    var up = run.filter(function (L) { return L.v[cur] >= 1; });
    $("hxTallyK").textContent = "Ahead of the " + R.bench + " at the end of " + mlabel(R.months[cur]) + ", among the " + R.cat + " funds running";
    $("hxAhead").textContent = up.length; $("hxOf").textContent = "of " + run.length;
    $("hxSplitA").style.width = (run.length ? up.length / run.length * 100 : 0) + "%";
    $("hxWhen").textContent = mlabel(R.months[cur]);
    var top = run.slice().sort(function (a, b) { return b.v[cur] - a.v[cur]; }).slice(0, 5);
    $("hxStand").innerHTML = top.map(function (L) {
      return '<li><a href="' + url(L.f) + '">' + esc(short(L.f.name)) + '</a><span class="' + (L.v[cur] < 1 ? "neg" : "") + '">' + pctx(L.v[cur]) + "</span></li>";
    }).join("");
    if (follow) {
      var L = R.lines.find(function (x) { return x.f.code === follow; });
      if (L) {
        var v = L.v[cur];
        $("hxFcard").innerHTML = "<b>" + esc(short(L.f.name)) + "</b> joined the race in " + mlabel(R.months[L.i0]) + ". " +
          (v == null || L.i0 > cur ? "It had not started by " + mlabel(R.months[cur]) + "." : "At the end of " + mlabel(R.months[cur]) + " it was " + (v >= 1 ? pctx(v) + " ahead of" : pctx(v).replace("−", "") + " behind") + " the index.") +
          " Rated " + esc(TIERW[L.f.tier] || "–") + " today. <a href=\"" + url(L.f) + '">Open the fund</a>';
      }
    } else $("hxFcard").innerHTML = "";
  }

  function ready(animate) {
    if (!R) return;
    size();
    scrub.max = R.months.length - 1;
    $("hxFollowList").innerHTML = R.lines.map(function (L) { return '<option value="' + esc(title(L.f.name)) + '">'; }).join("");
    stop();
    if (animate && !reduce) { cur = 0; play(); } else { cur = R.months.length - 1; scrub.value = cur; draw(); side(); }
  }
  function play() {
    stop(); if (cur >= R.months.length - 1) cur = 0;
    var step = Math.max(18, 6500 / R.months.length), lastT = 0;
    function tick(ts) {
      if (ts - lastT >= step) { lastT = ts; cur++; scrub.value = cur; draw(); side(); }
      if (cur < R.months.length - 1) timer = requestAnimationFrame(tick); else timer = null;
    }
    timer = requestAnimationFrame(tick);
  }
  function stop() { if (timer) cancelAnimationFrame(timer); timer = null; }
  $("hxPlay").addEventListener("click", function () { if (!R) return; cur = 0; play(); });
  scrub.addEventListener("input", function () { stop(); cur = +scrub.value; draw(); side(); });
  $("hxFollow").addEventListener("input", function () {
    var q = this.value.trim().toLowerCase(); if (!R) return;
    var L = q.length > 2 && R.lines.find(function (x) { return title(x.f.name).toLowerCase() === q || x.f.name.toLowerCase() === q; }) || (q.length > 3 && R.lines.find(function (x) { return x.f.name.toLowerCase().indexOf(q) >= 0; }));
    follow = L ? L.f.code : null; draw(); side();
  });

  function nearest(mx, my) {
    if (!R) return null;
    var t = Math.round((mx - PAD.l) / (W - PAD.l - PAD.r) * (R.months.length - 1));
    t = Math.max(0, Math.min(cur, t)); var best = null, bd = 14;
    R.lines.forEach(function (L) { var v = L.v[t]; if (v == null || L.i0 > cur) return; var d = Math.abs(Y(v) - my); if (d < bd) { bd = d; best = L; } });
    return best ? { L: best, t: t } : null;
  }
  function showTip(n, mx, my, link) {
    if (!n) { tip.hidden = true; return; }
    var v = n.L.v[n.t];
    tip.innerHTML = "<b>" + esc(short(n.L.f.name)) + "</b>" + mlabel(R.months[n.t]) + ": " + (v >= 1 ? pctx(v) + " ahead of" : pctx(v).replace("−", "") + " behind") + " the index since " + mlabel(R.months[n.L.i0]) +
      "<br>Rated " + esc(TIERW[n.L.f.tier] || "–") + " today" + (link ? '<br><a href="' + url(n.L.f) + '">Open the fund</a>' : "");
    tip.hidden = false;
    var tw = tip.offsetWidth, th = tip.offsetHeight;
    tip.style.left = Math.max(4, Math.min(W - tw - 4, mx + 14)) + "px"; tip.style.top = Math.max(4, Math.min(H - th - 4, my - th - 10)) + "px";
  }
  cv.addEventListener("mousemove", function (e) {
    if (coarse) return; var r = cv.getBoundingClientRect(), n = nearest(e.clientX - r.left, e.clientY - r.top);
    var h = n ? n.L : null; if (h !== hover) { hover = h; draw(); } showTip(n, e.clientX - r.left, e.clientY - r.top, false);
    cv.style.cursor = n ? "pointer" : "crosshair";
  });
  cv.addEventListener("mouseleave", function () { hover = null; tip.hidden = true; draw(); });
  cv.addEventListener("click", function (e) {
    var r = cv.getBoundingClientRect(), n = nearest(e.clientX - r.left, e.clientY - r.top);
    if (coarse) { tip.style.pointerEvents = "auto"; hover = n ? n.L : null; draw(); showTip(n, e.clientX - r.left, e.clientY - r.top, true); return; }
    if (n) location.href = url(n.L.f);
  });
  var rz; addEventListener("resize", function () { clearTimeout(rz); rz = setTimeout(function () { size(); draw(); if (mapReady) layout(); }, 150); });
  pick(0, !played); played = true;

  /* ================================================================ the market map */
  var mcv = $("hxMapCv"), mctx = mcv.getContext("2d"), mbox = $("hxMap"), mtip = $("hxMapTip");
  var FAM = ["Equity", "Hybrid", "Debt"], mode = "tier", tiles = [], groups = [], mW = 0, mH = 0, mapReady = false, mq = "", mfocus = -1, mhov = null;
  var wall = reg.filter(function (f) { return f.aum_cr > 0; });
  var catOrder = [];
  wall.forEach(function (f) { if (catOrder.indexOf(f.category) < 0) catOrder.push(f.category); });

  function squarify(items, x, y, w, h, out) {     // items: [{v,...}] sorted desc; lays them in rows (Bruls, Huizing and van Wijk)
    var total = items.reduce(function (s, a) { return s + a.v; }, 0), i = 0;
    while (i < items.length) {
      var shortSide = Math.min(w, h), row = [], sum = 0, worst = Infinity;
      while (i < items.length) {
        var it = items[i], s2 = sum + it.v, area = s2 / total * w * h, mx = Math.max.apply(null, row.map(function (r) { return r.v; }).concat(it.v)), mn = Math.min.apply(null, row.map(function (r) { return r.v; }).concat(it.v));
        var rowLen = area / shortSide, wr = Math.max((mx / s2 * area) / rowLen / rowLen, rowLen * rowLen / (mn / s2 * area));
        if (row.length && wr > worst) break;
        worst = wr; row.push(it); sum = s2; i++;
      }
      var areaR = sum / total * w * h, thick = areaR / shortSide, off = 0;
      row.forEach(function (r) {
        var len = r.v / sum * shortSide;
        if (w >= h) out.push({ it: r, x: x, y: y + off, w: thick, h: len }); else out.push({ it: r, x: x + off, y: y, w: len, h: thick });
        off += len;
      });
      if (w >= h) { x += thick; w -= thick; } else { y += thick; h -= thick; }
      total -= sum;
    }
    return out;
  }
  function layout() {
    var r = mbox.getBoundingClientRect(), d = window.devicePixelRatio || 1;
    mW = r.width; mH = r.height; mcv.width = Math.round(mW * d); mcv.height = Math.round(mH * d); mctx.setTransform(d, 0, 0, d, 0, 0);
    var cats = catOrder.map(function (c) {
      var fs = wall.filter(function (f) { return f.category === c; }).map(function (f) { return { v: Math.max(f.aum_cr, 30), f: f }; }).sort(function (a, b) { return b.v - a.v; });
      return { v: fs.reduce(function (s, a) { return s + a.v; }, 0), c: c, fs: fs };
    }).sort(function (a, b) { return b.v - a.v; });
    groups = squarify(cats, 0, 0, mW, mH, []); tiles = [];
    groups.forEach(function (g) {
      var head = g.w > 70 && g.h > 46 ? 17 : 0;
      squarify(g.it.fs, g.x + 1, g.y + 1 + head, g.w - 2, g.h - 2 - head, []).forEach(function (t) { t.f = t.it.f; tiles.push(t); });
      g.head = head;
    });
    mapReady = true; mdraw();
  }
  function mix(a, b, k) { var p = function (h) { h = h.replace("#", ""); if (h.length === 3) h = h.replace(/./g, "$&$&"); return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)]; };
    var x = p(a), y = p(b); return "rgb(" + x.map(function (v, i) { return Math.round(v + (y[i] - v) * k); }).join(",") + ")"; }
  function colour(f) {
    var neutral = col("--surface"), up = col("--hx-ahead") || col("--teal-2"), dn = col("--hx-behind");
    if (mode === "tier") return col({ "A+": "--t-ap", "A": "--t-a", "B": "--t-b", "C": "--t-c" }[f.tier] || "--t-u");
    var v = mode === "ex3" ? f.excess_3Y : mode === "ex1m" ? f.excess_1M : f.nav_chg_1d, cap = mode === "ex3" ? 0.08 : mode === "ex1m" ? 0.04 : 0.02;
    if (v == null) return col("--rule");
    var k = Math.min(1, Math.abs(v) / cap); return mix(neutral.charAt(0) === "#" ? neutral : "#ffffff", v >= 0 ? up : dn, 0.18 + 0.82 * k);
  }
  function lum(c) { var m = c.match(/\d+/g); if (c.charAt(0) === "#") { var h = c.slice(1); if (h.length === 3) h = h.replace(/./g, "$&$&"); m = [h.slice(0, 2), h.slice(2, 4), h.slice(4, 6)].map(function (x) { return parseInt(x, 16); }); }
    return m ? (0.299 * m[0] + 0.587 * m[1] + 0.114 * m[2]) / 255 : 1; }
  function mdraw() {
    if (!mapReady) return;
    var paper = col("--surface"), ink = col("--ink"), q = mq;
    mctx.clearRect(0, 0, mW, mH); mctx.textBaseline = "top";
    tiles.forEach(function (t, i) {
      var hit = !q || (t.f.name + " " + t.f.amc).toLowerCase().indexOf(q) >= 0;
      var c = colour(t.f); mctx.globalAlpha = hit ? 1 : 0.18; mctx.fillStyle = c; mctx.fillRect(t.x, t.y, t.w, t.h);
      mctx.strokeStyle = paper; mctx.lineWidth = 1; mctx.strokeRect(t.x + 0.5, t.y + 0.5, t.w - 1, t.h - 1);
      if (t.w > 64 && t.h > 26 && hit) {
        mctx.fillStyle = lum(c) > 0.55 ? "#14211e" : "#ffffff"; mctx.font = "500 11.5px " + col("--f-body");
        var s = short(t.f.name), maxW = t.w - 8; while (s.length > 4 && mctx.measureText(s).width > maxW) s = s.slice(0, -2);
        if (s !== short(t.f.name)) s = s.replace(/\s*\S?$/, "") + "…";
        mctx.fillText(s, t.x + 4, t.y + 4);
        if (t.h > 42) { mctx.font = "11px " + col("--f-body"); mctx.globalAlpha = 0.8; mctx.fillText(mode === "tier" ? (t.f.tier || "") : pts(mode === "ex3" ? t.f.excess_3Y : mode === "ex1m" ? t.f.excess_1M : t.f.nav_chg_1d).replace(" pts", mode === "day" ? "%" : " pts"), t.x + 4, t.y + 19); }
      }
      if (i === mfocus || t === mhov) { mctx.globalAlpha = 1; mctx.strokeStyle = ink; mctx.lineWidth = 2; mctx.strokeRect(t.x + 1, t.y + 1, t.w - 2, t.h - 2); }
    });
    mctx.globalAlpha = 1;
    groups.forEach(function (g) {
      mctx.strokeStyle = col("--paper"); mctx.lineWidth = 2; mctx.strokeRect(g.x, g.y, g.w, g.h);
      if (g.head) { mctx.fillStyle = col("--paper"); mctx.fillRect(g.x + 1, g.y + 1, g.w - 2, g.head); mctx.fillStyle = ink; mctx.font = "600 11.5px " + col("--f-body");
        var s = g.it.c; while (s.length > 3 && mctx.measureText(s).width > g.w - 8) s = s.slice(0, -1); mctx.fillText(s, g.x + 4, g.y + 4); }
    });
    legend();
  }
  function legend() {
    var L = mode === "tier" ? [["A+", "--t-ap"], ["A", "--t-a"], ["B", "--t-b"], ["C", "--t-c"], ["Unrated", "--t-u"]].map(function (x) { return '<span><i style="background:' + col(x[1]) + '"></i>' + x[0] + "</span>"; }).join("")
      : '<span><i style="background:' + col("--hx-behind") + '"></i>Behind</span><span><i style="background:' + col("--surface") + ';outline:1px solid ' + col("--rule") + '"></i>Level</span><span><i style="background:' + col("--hx-ahead") + '"></i>Ahead</span>';
    var note = { tier: "Rating within its own category this month. Tile size: assets under management.", ex3: "Three-year return a year against the category's yardstick, after expenses.", ex1m: "Last month's return against the yardstick.", day: "Change in NAV on the latest day, not against an index." }[mode];
    $("hxLegend").innerHTML = L + '<span style="flex-basis:100%">' + note + " Past returns, not a forecast.</span>";
  }
  function at(mx, my) { for (var i = 0; i < tiles.length; i++) { var t = tiles[i]; if (mx >= t.x && mx < t.x + t.w && my >= t.y && my < t.y + t.h) return t; } return null; }
  function mshow(t, link) {
    if (!t) { mtip.hidden = true; return; }
    var f = t.f;
    mtip.innerHTML = "<b>" + esc(title(f.name)) + "</b>" + esc(f.category) + ", rated " + esc(f.tier || "–") + (f.peer_rank && f.tier !== "Unrated" ? ", " + f.peer_rank + " of " + f.peer_count : "") +
      "<br>3 years against its yardstick: " + pts(f.excess_3Y) + "<br>Assets: ₹" + Math.round(f.aum_cr).toLocaleString("en-IN") + " cr" + (link ? '<br><a href="' + url(f) + '">Open the fund</a>' : "");
    mtip.hidden = false; var tw = mtip.offsetWidth, th = mtip.offsetHeight, cx = t.x + t.w / 2, cy = t.y;
    mtip.style.left = Math.max(4, Math.min(mW - tw - 4, cx - tw / 2)) + "px"; mtip.style.top = (cy - th - 8 > 0 ? cy - th - 8 : Math.min(mH - th - 4, t.y + t.h + 8)) + "px";
  }
  mcv.addEventListener("mousemove", function (e) { if (coarse) return; var r = mcv.getBoundingClientRect(), t = at(e.clientX - r.left, e.clientY - r.top);
    if (t !== mhov) { mhov = t; mdraw(); } mshow(t, false); mcv.style.cursor = t ? "pointer" : "default"; });
  mcv.addEventListener("mouseleave", function () { mhov = null; mtip.hidden = true; mdraw(); });
  mcv.addEventListener("click", function (e) { var r = mcv.getBoundingClientRect(), t = at(e.clientX - r.left, e.clientY - r.top); if (!t) return;
    if (coarse) { mtip.style.pointerEvents = "auto"; mhov = t; mdraw(); mshow(t, true); } else location.href = url(t.f); });
  mcv.addEventListener("keydown", function (e) {
    if (!tiles.length) return;
    if (e.key === "ArrowRight" || e.key === "ArrowDown") { mfocus = (mfocus + 1) % tiles.length; } else if (e.key === "ArrowLeft" || e.key === "ArrowUp") { mfocus = (mfocus - 1 + tiles.length) % tiles.length; }
    else if (e.key === "Enter" && mfocus >= 0) { location.href = url(tiles[mfocus].f); return; } else return;
    e.preventDefault(); mdraw(); mshow(tiles[mfocus], false);
  });
  $("hxModes").addEventListener("click", function (e) { var b = e.target.closest("button"); if (!b) return; mode = b.dataset.m;
    [].forEach.call($("hxModes").children, function (x) { x.setAttribute("aria-pressed", x === b); }); mdraw(); });
  $("hxWallQ").addEventListener("input", function () { mq = this.value.trim().toLowerCase(); mq = mq.length > 1 ? mq : ""; mdraw(); });
  if ("IntersectionObserver" in window) { var io = new IntersectionObserver(function (es) { if (es[0].isIntersecting) { io.disconnect(); layout(); } }, { rootMargin: "300px" }); io.observe(mbox); } else layout();

  /* ================================================================ the sieve */
  var famC = function (f) { return f.asset_class === "Hybrid" ? "h" : f.asset_class === "Debt" ? "d" : "e"; };
  var TESTS = [function () { return true; }, function (f) { return f.gate === "ok"; }, function (f) { return f.excess_3Y != null && f.excess_3Y > 0; }, function (f) { return f.tier === "A" || f.tier === "A+"; }];
  var passes = reg.map(function (f) { var n = 0; while (n < TESTS.length && TESTS[n](f)) n++; return n; });   // how many questions each plan answers well
  var FO = { e: 0, h: 1, d: 2 };
  var order = reg.map(function (f, i) { return i; }).sort(function (a, b) { return FO[famC(reg[a])] - FO[famC(reg[b])] || (reg[b].score || 0) - (reg[a].score || 0); });
  var rows = [].slice.call(document.querySelectorAll("#hxSteps .hx-dots"));
  function dots(me) {
    rows.forEach(function (el, k) {
      el.innerHTML = order.filter(function (i) { return passes[i] > k; }).map(function (i) { return '<i class="' + famC(reg[i]) + (i === me ? " me" : "") + '"></i>'; }).join("");
    });
  }
  dots(-1);
  var fq = $("hxFindQ"), fl = $("hxFindList"), sel = -1, hits = [];
  function listHits() {
    var q = fq.value.trim().toLowerCase(), w = q.split(/\s+/).filter(Boolean);
    hits = q.length < 2 ? [] : reg.map(function (f, i) { return i; }).filter(function (i) { var h = (reg[i].name + " " + reg[i].amc + " " + reg[i].category).toLowerCase(); return w.every(function (x) { return h.indexOf(x) >= 0; }); }).slice(0, 8);
    sel = -1; fl.hidden = !hits.length; fq.setAttribute("aria-expanded", hits.length > 0);
    fl.innerHTML = hits.map(function (i, k) { return '<li role="option" data-k="' + k + '">' + esc(short(reg[i].name)) + "<small>" + esc(reg[i].category) + "</small></li>"; }).join("");
  }
  function verdict(i) {
    var f = reg[i], n = passes[i], yard = f.bench_label || BL[f.benchmark] || "its yardstick";
    var Q = ["It is a Regular plan we track.", "It has a long enough record to judge.",
             "Over three years it is ahead of " + esc(yard) + " by " + pts(f.excess_3Y) + " a year, after expenses.",
             "It is rated " + esc(f.tier) + " this month, " + f.peer_rank + " of " + f.peer_count + " in " + esc(f.peer_group || f.category) + "."];
    var stop = ["", "It is too young to judge yet: it needs at least three years of prices (one for liquid, overnight and money market funds).",
                "Over three years it is " + (f.excess_3Y == null ? "not yet measurable against its yardstick." : "behind " + esc(yard) + " by " + pts(-f.excess_3Y).replace("+", "") + " a year, after expenses.") + (f.tier === "A" || f.tier === "A+" ? " Its recent record still earns it an " + esc(f.tier) + " rating this month." : ""),
                "It is rated " + esc(f.tier) + " this month" + (f.peer_rank && f.tier !== "Unrated" ? ", " + f.peer_rank + " of " + f.peer_count + " in " + esc(f.peer_group || f.category) : "") + "."];
    var html = "<b>" + esc(title(f.name)) + "</b><ol start=\"2\">";
    for (var k = 1; k < 4; k++) { if (k < n) html += '<li><span class="ok">Yes.</span> ' + Q[k] + "</li>"; else { html += '<li><span class="no">Stops here.</span> ' + stop[k] + "</li>"; break; } }
    if (n === 4) html += "<li>It reaches the end of the sieve.</li>";
    html += '</ol><p style="margin-top:8px"><a href="' + url(f) + '">Open the fund page</a> or <a href="/invest/portfolio-review/">ask us to review everything you hold</a>.</p>';
    $("hxVerdict").innerHTML = html; dots(i); fl.hidden = true; fq.setAttribute("aria-expanded", "false");
  }
  fq.addEventListener("input", listHits);
  fq.addEventListener("keydown", function (e) {
    if (fl.hidden) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); sel = (sel + (e.key === "ArrowDown" ? 1 : -1) + hits.length) % hits.length;
      [].forEach.call(fl.children, function (li, k) { li.setAttribute("aria-selected", k === sel); }); }
    else if (e.key === "Enter") { e.preventDefault(); verdict(hits[Math.max(0, sel)]); fq.value = title(reg[hits[Math.max(0, sel)]].name); }
    else if (e.key === "Escape") fl.hidden = true;
  });
  fl.addEventListener("mousedown", function (e) { var li = e.target.closest("li"); if (!li) return; e.preventDefault(); var i = hits[+li.dataset.k]; fq.value = title(reg[i].name); verdict(i); });
};
