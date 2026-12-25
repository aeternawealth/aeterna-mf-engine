"""PMS research in the same pattern as the fund pages (site/records.py): the hub with the three rated groups, and one page
per discretionary strategy. Ratings come from tools/pms_build.py (docs/thesis_pms_ratings.md); nothing is rated here.
Pages carry no distributor registration and no platform names (AGENTS.md, "PMS ratings")."""
import json
from collections import Counter

import records as RC
from records import RATED, crumbs, facts, growth, lineup, mname, ok, points, sect, signed, tick_label

GROUPS = (("Large and multi cap", "large-and-multi-cap", "Mostly shares of larger companies, or a mix of sizes."), ("Mid and small cap", "mid-and-small-cap", "Mostly shares of mid-sized and smaller companies. Wider swings."),
          ("Hybrid and multi-asset", "hybrid", "Shares with bonds, gold or cash alongside."), ("Debt", "debt", "Bonds and other loans."))
SAY = {"A+": "one of the strongest records in its group", "A": "a strong record for its group", "B": "in line with its group", "C": "behind most of its group"}


def pc(v, d=1):
    return f"{v:.{d}f}%".replace("-", "−") if ok(v) else ""


def firm(s):
    import re
    t = re.sub(r"(?i)\b(private|pvt\.?|public) (limited|ltd\.?)\b|\b(llp|limited|ltd\.?)\b", "", s).strip(" ,.")
    return " ".join(w.upper() if w.upper() in ("ICICI", "HDFC", "UTI", "SBI", "NJ", "PMS", "LIC", "ASK", "JM", "IIFL", "DSP") else w for w in t.split())


def yname(s):
    y = (s.get("yard") or {}).get("name") or ""
    return y.replace(" TRI", "")


def strategy_page(B, D, s, peers, dup):
    e, r, b, m = B.e, s["r"], s.get("b") or [], s.get("m") or {}
    path = f"/pms/{s['mslug']}/{s['slug']}/"
    tier = s.get("tier") if s.get("tier") in RATED else None
    house, y = firm(s["manager"]), yname(s)
    ys = f"the {y} index" if y and "fund" not in y.lower() and s["group"] == "Equity" else (y[0].lower() + y[1:] if y else "its yardstick")
    A, Y = s.get("apmi") or {}, s.get("yr") or {}
    r3, y3 = A.get("r3y"), Y.get("r3y")
    if tier:
        slipped = tier in ("A+", "A") and ok(r3, y3) and r3 <= y3        # letters move only at a quarterly review
        say = f"Rated {tier} at the {mname(D['review'], True).split()[0]} review. It has slipped since, and its rating is looked at again at the next one." if slipped else f"Rated {tier}: {SAY[tier]}."
    elif s.get("pending"):
        say = "Not rated yet. Its first rating comes at the next quarterly review."
    else:
        say = "Not rated. " + (str(s.get("why_unrated") or "Its record is too short, or it is too small, to judge fairly.").rstrip(".") + ".")
    if ok(r3, y3):
        say += f" Over three years it returned {pc(r3)} a year, after its fees, {RC.ahead((r3 - y3) / 100, 'its index' if s['group'] == 'Equity' else 'its yardstick')}."
    since = s["months"][0] if s.get("months") else None
    sub = f"{e(s['group'])} PMS from {e(house)}" + (f", {B.cr(s['aum'])}" if ok(s.get("aum")) else "")
    lu = lineup(peers, s, name=lambda x: x["name"], url=lambda x: f"/pms/{x['mslug']}/{x['slug']}/") if tier else ""
    title = s["name"] if not dup else f"{s['name']}, {house}"
    top = (f'<div class="wrap ro">{crumbs([("PMS research", "/pms/")])}<div class="ro-g"><div><h1>{e(s["name"])}</h1><p class="ro-s">{sub}</p><p class="ro-a">{e(say)}</p></div>'
           + (f'<p class="bigt g-{RC.CLS[tier]}"><span class="vh">Rating </span>{tier}</p>' if tier else "") + f"</div>{lu}"
           + (f'<p class="lu-c">All {len(peers)} strategies in “{e(s["peer_group"].lower())}”, the highest score on the left. <a href="/pms/#{dict((a, c) for a, c, _ in GROUPS).get(s["peer_group"], "")}">See the list</a></p>' if lu else "") + "</div>")
    # growth, from the month before the first return
    g = ""
    if len(r) >= 13 and ok(*r):
        y0, m0 = int(since[:4]), int(since[5:7])
        first = f"{y0 - (m0 == 1)}-{(m0 - 2) % 12 + 1:02d}"
        va, vb = [1.0], [1.0]
        for x in r:
            va.append(va[-1] * (1 + x / 100))
        bb = b if len(b) == len(r) and ok(*b) else None
        for x in bb or []:
            vb.append(vb[-1] * (1 + x / 100))
        g = growth([first] + list(s["months"]), va, vb if bb else None, s["name"], y or "its yardstick")
    rows = ""
    for k, lab in (("r1y", "1 year"), ("r2y", "2 years, a year"), ("r3y", "3 years, a year"), ("r5y", "5 years, a year")):
        if not ok(A.get(k)):
            continue
        d = A[k] - Y[k] if ok(Y.get(k)) else None
        rows += (f'<tr><th scope="row">{lab}</th><td><b>{pc(A[k])}</b></td><td>{pc(Y.get(k)) or "–"}</td><td class="{"up" if ok(d) and d > 0 else "dn" if ok(d) else ""}">{signed(d / 100) if ok(d) else "–"}</td></tr>')
    tbl = f'<table class="rt"><thead><tr><th><span class="vh">Period</span></th><th scope="col">This strategy</th><th scope="col">Index</th><th scope="col">Difference</th></tr></thead><tbody>{rows}</tbody></table>' if rows else ""
    s1 = sect("Has it beaten its index?" if s["group"] == "Equity" else "Has it beaten its yardstick?", g + tbl, note=f"Its yardstick is {e(ys)}, the one its returns follow most closely. Returns are after all fees and before your own tax." if y else "Returns are after all fees and before your own tax.")
    p = []
    if ok(m.get("max_dd")):
        p.append((pc(abs(m["max_dd"]), 0), "Its deepest fall, month-end to month-end, since " + mname(since, True) + (f". Its yardstick fell {pc(abs(m['bench_dd']), 0)}." if ok(m.get("bench_dd")) else ".")))
    if s["group"] == "Equity" and ok(m.get("down_capture"), m.get("up_capture")):
        dc = m["down_capture"] * 100
        p.append((f"{max(dc, 0):.0f}%", f"In months when the index fell, it lost ₹{dc:.0f} for every ₹100 the index lost." if dc >= 0 else "In months when the index fell, it gained."))
        p.append((f"{m['up_capture'] * 100:.0f}%", f"In months when the index rose, it gained ₹{m['up_capture'] * 100:.0f} for every ₹100."))
    if ok(m.get("worst_month"), m.get("best_month")):
        p.append((f"{pc(m['worst_month'], 0)} to {pc(m['best_month'], 0)}", "Its worst and best single months."))
    if ok(m.get("hit_12m")):
        p.append((f"{m['hit_12m'] * 100:.0f}%", "Of all one-year periods, the share in which it was ahead of its yardstick."))
    s2 = sect("What happened when markets fell?" if s["group"] == "Equity" else "Has it been steady?", points(p[:4]))
    cal = [(yy, c) for yy, c in sorted((s.get("cal") or {}).items()) if ok(c.get("r"))]
    cr = "".join(f'<tr><th scope="row">{yy}{"" if c["n"] == 12 else ", from " + mname(c["from"])[:3] if yy == cal[0][0] else ", to " + mname(c["to"])[:3]}</th><td><b>{pc(c["r"])}</b></td><td>{pc(c.get("b")) or "–"}</td>'
                 + (f'<td class="{"up" if c["r"] > c["b"] else "dn"}">{signed((c["r"] - c["b"]) / 100)}</td>' if ok(c.get("b")) else "<td>–</td>") + "</tr>" for yy, c in cal)
    s3 = sect("Year by year", f'<table class="rt"><thead><tr><th><span class="vh">Year</span></th><th scope="col">This strategy</th><th scope="col">{"Index" if s["group"] == "Equity" else "Yardstick"}</th><th scope="col">Difference</th></tr></thead><tbody>{cr}</tbody></table>' if len(cal) > 1 else "")
    s4 = sect("Before you put ₹50 lakh in", '<ul class="pl"><li>Does it do something your funds do not? Compare its largest holdings with theirs.</li><li>What does it cost in a good year? Ask for the fixed fee, the profit share and the exit charge in rupees.</li>'
              "<li>Every sale the manager makes is taxed in your hands that year.</li><li>Who runs it, and have they run it for all of this record?</li></ul>", note="The shares sit in your own demat account, and ₹50 lakh is SEBI’s minimum for any PMS.")
    s5 = sect("The facts", facts([("Portfolio manager", e(s["manager"].replace("Llp", "LLP"))), ("Assets in this strategy", B.cr(s["aum"]) if ok(s.get("aum")) else ""), ("Yardstick", e(y)), ("Reported since", mname(since) if since else ""),
                                      ("Rank", f"{s['rank']} of {s['of']}" if tier else ""), ("Score", f"{s['score']:.0f} of 100" if tier and ok(s.get("score")) else ""), ("Data to", mname(D["as_of"])), ("Source", "APMI monthly reports")]))
    desc = f"{title}: " + (f"rated {tier}, {s['rank']} of {s['of']} in its group. " if tier else "") + (f"3-year return {pc(r3)} a year after fees. " if ok(r3) else "") + f"Returns, falls and record against {ys}, to {mname(D['as_of'])}."
    B.write(path, B.page(f"{title} PMS: returns, rating and record | Aeterna Wealth", desc, path, top + s1 + s2 + s3 + s4 + s5 + (RC.JS if g else ""),
                         ld=(B.crumbs_ld([("Home", "/"), ("PMS research", "/pms/"), (s["name"], path)]),)))
    return path


def build(B, urls):
    D = json.loads((B.S / "data" / "pms.json").read_text(encoding="utf-8"))
    RC.B = B
    S = [s for s in D["strategies"] if s.get("service") == "D" and s.get("months")]
    dup = Counter(s["name"].lower() for s in S)
    G = {}
    for s in S:
        if s.get("rank"):
            G.setdefault(s["peer_group"], []).append(s)
    for L in G.values():
        L[:] = sorted((s for s in L if s.get("tier") in RATED), key=lambda s: s["rank"])      # one waiting for its first review has a rank but no rating yet
        for i, s in enumerate(L):
            s["rank"], s["of"] = i + 1, len(L)
    n = 0
    for s in S:
        urls.append((strategy_page(B, D, s, G.get(s.get("peer_group"), []), dup[s["name"].lower()] > 1), "monthly", "0.6"))
        n += 1
    e = B.e
    rated = sum(1 for s in S if s.get("tier"))
    body = (f'<div class="wrap ro"><h1>Is the PMS earning its fee?</h1><p class="ro-a">Portfolio managers report {D["n_all"]:,} strategies to their association. We read them every month, measure each against the index it really follows, after fees, and rate the {rated} with a long enough record.</p>'
            '<p class="jump">' + "".join(f'<a href="#{i}">{g}</a>' for g, i, _ in GROUPS if g in G) + "</p></div>")
    for g, i, t in GROUPS:
        L = [s for s in G.get(g, []) if s.get("tier")]
        if not L:
            continue
        tr, last, mixed = "", None, [s["tier"] for s in L] != sorted((s["tier"] for s in L), key=RATED.index)      # no dividing lines where letters overlap
        for s in L:
            A, Y = s.get("apmi") or {}, s.get("yr") or {}
            d = A["r3y"] - Y["r3y"] if ok(A.get("r3y"), Y.get("r3y")) else None
            tr += (f'<tr{" class=nw" if last and last != s["tier"] and not mixed else ""}><td class="n">{s["rank"]}</td><th scope="row"><a href="/pms/{s["mslug"]}/{s["slug"]}/">{e(s["name"])}<small>{e(firm(s["manager"]))}</small></a></th><td class="t">{tick_label(s["tier"])}</td>'
                   f'<td class="ph">{pc(A.get("r1y")) or "–"}</td><td>{pc(A.get("r3y")) or "–"}</td><td class="{"up" if ok(d) and d > 0 else "dn" if ok(d) else ""}">{signed(d / 100) if ok(d) else "–"}</td><td class="ph">{B.cr(s["aum"])}</td></tr>')
            last = s["tier"]
        body += (f'<section class="rl" id="{i}"><div class="wrap"><h2>{g}</h2><p class="rs-n" style="margin:0 0 26px">{t}</p>{lineup(L, name=lambda x: x["name"], url=lambda x: f"/pms/{x["mslug"]}/{x["slug"]}/")}'
                 + RC.table(tr, "index" if g not in ("Debt", "Hybrid and multi-asset") else "yardstick").replace(">Fund<", ">Strategy<").replace("Deepest fall", "Assets").replace('class="lt"', 'class="lt cut"' if len(L) > 30 else 'class="lt"')
                 + (f'<button type="button" class="all">Show all {len(L)}</button>' if len(L) > 30 else "") + "</div></section>")
    nr = sorted((s for s in S if not s.get("tier")), key=lambda s: s["name"].lower())
    body += (f'<div class="wrap"><details class="un"><summary>{len(nr)} not rated: too small, or too short a record</summary><ul class="nl two">'
             + "".join(f'<li><a href="/pms/{s["mslug"]}/{s["slug"]}/">{e(s["name"])}</a>, {e(firm(s["manager"]))}</li>' for s in nr) + "</ul></details></div>")
    body += (f'<div class="wrap"><p class="lt-n">Returns are a year, after all fees and before your own tax, as managers report them to APMI, to {mname(D["as_of"], True)}. “Against” is the difference from each strategy’s own yardstick over three years, in points a year. '
             f"Strategies under ₹75 crore, or with too short a record, are not rated; nor are those where each client approves every trade. Ratings change at quarterly reviews; the next uses data to {mname(D['next_review'], True)}. They describe the record so far and are not a forecast. "
             '<a href="/method/#pms">How we rate</a></p></div>')
    body += '<script>document.querySelectorAll(".all").forEach(function(b){b.onclick=function(){b.previousElementSibling.classList.remove("cut");b.remove()}})</script>'
    B.write("/pms/", B.page("PMS returns and ratings in India, after fees | Aeterna Wealth", f"{rated} portfolio management strategies rated after fees against the index each one follows, from {D['n_all']:,} reported to APMI. Data to {mname(D['as_of'], True)}.",
                            "/pms/", body, ld=(B.crumbs_ld([("Home", "/"), ("PMS research", "/pms/")]),)))
    urls.append(("/pms/", "monthly", "0.9"))
    print(f"PMS: {n} strategy pages, {rated} rated")
