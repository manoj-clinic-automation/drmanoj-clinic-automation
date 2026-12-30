#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_costs.py -- S1445_LAB_TESTS_PACKAGES (NK Pathology, session 732, 18-Dec-2026): what each package costs NK, and the month's expenses that every
patient carries (screens 1b and 1c of the canvas 'Tests and packages'; his words of 18-Dec-2026 07:11 and 07:19). For him and Dr Bhawna alone.

  /finance/lab/tests/costs      every test one by one (lab_test_costs.py, S1722); with ?v=packs every package in use: price, tests, vials, what is left, the share of the fixed costs, the profit; the lowest first
  /finance/lab/tests/expenses   month by month: salaries, electricity, internet, waste, machines; the patients from Labmate; what each patient carries

His rules: electricity = the ICICI account's bill, one third of it the lab's . biomedical waste 900 a month . a machine has three lines: AMC, breakdowns,
replacement . NOTHING is put for the machines he has ('they have all paid back to us'); a machine still to be bought has a place, its price is put aside
month by month at 7% a year as on the X-ray page . the DTH lab is a group of its own, with a switch, on.

THE STORE: lab.db's lab_answer, kind m_exp, key doc, field all: the whole sheet as one JSON a save, with the one before it as old. The bank's lines are
read from finance.db (icici_statement_line), the patients from Labmate's bills in lab.db; neither is ever written."""
import datetime as dt
import json
import os
import re
import sys

from flask import Response, jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_masters_page as P                                               # noqa: E402
import lab_master as M                                                     # noqa: E402

KIT = "S1445_LAB_TESTS_PACKAGES"
COSTS, EXPENSES = M.PAGE + "/costs", M.PAGE + "/expenses"
FIRST = "2026-04"                                                          # the sheet begins here; later the last twelve whole months
RATE = 7.0                                                                 # % a year on money put aside (the X-ray page's)
KINDS = (("amc", "Machine service (AMC)"), ("fix", "Machine breakdowns"), ("other", "Other yearly and one-time bills"))
LABS = (("NK", "NK lab"), ("DTH", "DTH lab"))
WORDS = "PVVNL,UPPCL,ELECTRICITY,BIJLI,PASCHIMANCHAL,POWER CORP"
START = {"mode": "now", "vials": 25, "visit": 100, "dth": 1, "part": 3, "reag": 53700,
         "heads": [{"id": "sal", "name": "Salaries", "lab": "NK", "std": 70000, "v": {}}, {"id": "ele", "name": "Electricity", "lab": "NK", "std": None, "v": {}},
                   {"id": "net", "name": "Internet and phone", "lab": "NK", "std": 2500, "v": {}}, {"id": "bmw", "name": "Biomedical waste", "lab": "NK", "std": 900, "v": {}},
                   {"id": "oth", "name": "Other", "lab": "NK", "std": 1500, "v": {}}, {"id": "dth", "name": "Laptop, UPS, other", "lab": "DTH", "std": None, "v": {}}],
         "bills": [{"what": "Mini VIDAS AMC", "kind": "amc", "lab": "NK", "amt": 33099, "yearly": 1, "from": "2026-12"}], "new": []}
P.KINDS = tuple(P.KINDS) + ("m_exp",)


def _ym(y, m):
    return "%04d-%02d" % (y + (m - 1) // 12, (m - 1) % 12 + 1)


def months(today=None):
    """the whole months the sheet shows: from April 2026, never more than twelve"""
    d = today or dt.datetime.now(P.IST).date()
    out = [_ym(d.year, d.month - k) for k in range(12, 0, -1)]
    return [m for m in out if m >= FIRST]


def name(ym):
    return dt.date(int(ym[:4]), int(ym[5:]), 1).strftime("%b")


def doc(c):
    """(the sheet in force, the id of its last save)"""
    r = c.execute("SELECT value, id FROM lab_answer WHERE kind='m_exp' AND key='doc' AND field='all' AND status IS NULL ORDER BY id DESC LIMIT 1").fetchone() if P._has(c, "lab_answer") else None
    d = json.loads(json.dumps(START))
    if r:
        try:
            d.update(json.loads(r[0]))
        except ValueError:
            pass
    return d, (r[1] if r else 0)


def patients(c, ms):
    """{month: the patients on Labmate's bills of the lab PC}, the sugar camps' 7000 and 8000 series and the cancelled ones apart"""
    out = dict((m, 0) for m in ms)
    if not ms or not P._has(c, "bills"):
        return out
    J = M._journey()
    last = ms[-1] + "-31"
    for d, srl in c.execute("SELECT bill_date, srlno FROM bills WHERE source='labpc' AND bill_date>=? AND bill_date<=? AND COALESCE(cancelled,0)=0", (ms[0] + "-01", last)):
        if not J.is_bulk(srl) and str(d)[:7] in out:
            out[str(d)[:7]] += 1
    return out


def electricity(ms):
    """{month: the whole bill the ICICI account paid in it}"""
    out, con = {}, P._fin()
    if con is None or not ms:
        return out
    words = [w.strip().upper() for w in (P.setting("packs.electricity_words", WORDS) or WORDS).split(",") if w.strip()]
    try:
        rows = con.execute("SELECT txn_date, description, withdrawal_p FROM icici_statement_line WHERE withdrawal_p>0 AND txn_date>=? AND txn_date<=?", (ms[0] + "-01", ms[-1] + "-31")).fetchall()
    except Exception:                                                      # noqa: BLE001 -- no statement table, or not readable: the sheet says so
        return out
    for d, what, p in rows:
        if any(w in str(what or "").upper() for w in words):
            out[str(d)[:7]] = out.get(str(d)[:7], 0) + p / 100.0
    return out


def fund(price, years):
    """what is put aside a month so that the price is there after so many years (xray_place.fund_month, 7% a year)"""
    n, i = years * 12, (1 + RATE / 100.0) ** (1 / 12.0) - 1
    return price * i / ((1 + i) ** n - 1)


def cell(h, m, ms, ele, part):
    """(the figure of one head in one month, how it came): typed, the last month typed before it, the starting figure, the bank's or the bank's average"""
    if m in h["v"]:
        return h["v"][m], "typed"
    if h["id"] == "ele":
        if m in ele:
            return round(ele[m] / part), "bank"
        known = [ele[x] for x in ms if x in ele]
        return (round(sum(known) / len(known) / part), "avg") if known else (0, "none")
    before = [x for x in sorted(h["v"]) if x < m]
    if before:
        return h["v"][before[-1]], "before"
    return h.get("std") or 0, "std"


def live_bill(b, ms):
    """a yearly bill always counts; a one-time bill for the twelve months after it"""
    if b.get("yearly"):
        return True
    y, m = int(b["from"][:4]), int(b["from"][5:])
    return bool(ms) and _ym(y, m + 12) > ms[-1]


def work(d, ms, pats, ele):
    """the sheet worked out: {"rows": [{lab, id, name, cells, how, total, fixed}], "all": [by month], "share", "spent", "patients"}"""
    rows = []
    for lab, _n in LABS:
        for h in d["heads"]:
            if h["lab"] == lab:
                xs = [cell(h, m, ms, ele, d["part"]) for m in ms]
                rows.append({"lab": lab, "id": h["id"], "name": h["name"], "cells": [x[0] for x in xs], "how": [x[1] for x in xs], "fixed": 0})
        for k, n in KINDS:
            a = sum(b["amt"] for b in d["bills"] if b["kind"] == k and b["lab"] == lab and live_bill(b, ms)) / 12.0
            rows.append({"lab": lab, "id": k, "name": n, "cells": [a] * len(ms), "how": ["bills"] * len(ms), "fixed": 1})
        a = sum(fund(x["price"], x["years"]) for x in d["new"] if x["lab"] == lab)
        rows.append({"lab": lab, "id": "new", "name": "Machine replacement", "cells": [a] * len(ms), "how": ["new"] * len(ms), "fixed": 1})
    al = [sum(r["cells"][i] for r in rows if r["lab"] == "NK" or d["dth"]) for i in range(len(ms))]
    use = [i for i, m in enumerate(ms) if pats.get(m)]                     # a month whose bills are not here is left out of the share
    spent, n = sum(al[i] for i in use), sum(pats[ms[i]] for i in use)
    return {"rows": rows, "all": al, "spent": spent, "patients": n, "share": spent / n if n else 0.0}


def sheet(c):
    d, ver = doc(c)
    ms = months()
    pats, ele = patients(c, ms), electricity(ms)
    return d, ver, ms, pats, ele, work(d, ms, pats, ele)


def short(c):
    """what the tests and packages page needs"""
    d, _v, _ms, _p, _e, w = sheet(c)
    return {"mode": d["mode"], "vials": d["vials"], "visit": d["visit"], "share": w["share"]}


def reagents(c, L, ms):
    """the tests billed in the sheet's months at what each costs, a month -- only a check beside the reagent bills. None = cannot be said"""
    if not ms or not (P._has(c, "bill_tests") and P._has(c, "bills")):
        return None
    code, rows = {}, L["m5"]["by_key"]
    for t in L["tests"]:
        for k in t["keys"]:
            x = k[3:] if k.startswith("lm:") else (rows.get(k) or {}).get("code5")
            if x:
                code.setdefault(x, t["id"])
    by, seen = {}, set()
    for ref, d, tc in c.execute("SELECT b.refno, b.bill_date, t.code FROM bills b JOIN bill_tests t ON t.source=b.source AND t.refno=b.refno WHERE b.source='labpc' AND "
                                "b.bill_date>=? AND b.bill_date<=? AND COALESCE(b.cancelled,0)=0", (ms[0] + "-01", ms[-1] + "-31")):
        seen.add(str(d)[:7])
        i = code.get(str(tc or "").strip())
        if i and i not in by.setdefault(ref, []):
            by[ref].append(i)
    s = sum(M.cost(v, L["by"], "now")[0] for v in by.values())
    return s / len(seen) if seen else None


# ------------------------------------------------------------------------------------------------------------- saving
def _money(v, top=5000000):
    x = P.num(v)
    return x if x is not None and 0 <= x <= top else None


def clean(j, ms):
    """The sheet as the page sends it -> (the sheet, what is wrong)."""
    txt = lambda v, n: re.sub(r"\s+", " ", str(v or "")).strip()[:n]                                       # noqa: E731
    d = {"mode": "em" if j.get("mode") == "em" else "now", "dth": 1 if j.get("dth") else 0, "heads": [], "bills": [], "new": []}
    for k, what in (("vials", "Vials, needle, printing"), ("visit", "A home visit"), ("reag", "Reagent bills")):
        d[k] = _money(j.get(k))
        if d[k] is None:
            return None, "%s: type the amount in rupees." % what
    part = P.num(j.get("part"))
    if part is None or not 1 <= part <= 20:
        return None, "The lab's part of the electricity bill: type 3 for one third."
    d["part"] = part
    ids = set()
    for h in (j.get("heads") or [])[:40]:
        i, nm = txt(h.get("id"), 20), txt(h.get("name"), 60)
        if not re.match(r"^[a-z0-9]+$", i) or i in ids or i in ("amc", "fix", "other", "new") or h.get("lab") not in ("NK", "DTH"):
            return None, "An expense is not right. Open the page again."
        if not nm:
            return None, "Type the name of the new expense."
        ids.add(i)
        v = {}
        for m, x in (h.get("v") or {}).items():
            if not re.match(r"^20\d\d-(0[1-9]|1[0-2])$", str(m)):
                return None, "An expense is not right. Open the page again."
            if str(x).strip() == "":
                continue
            v[m] = _money(x)
            if v[m] is None:
                return None, "%s, %s: type the amount in rupees." % (nm, name(m))
        d["heads"].append({"id": i, "name": nm, "lab": h["lab"], "std": _money(h.get("std")) if h.get("std") is not None else None, "v": v})
    if "ele" not in ids:
        return None, "The electricity line cannot be removed."
    for b in (j.get("bills") or [])[:100]:
        nm, a = txt(b.get("what"), 80), _money(b.get("amt"))
        if not nm and str(b.get("amt") or "").strip() == "":
            continue
        if not nm or not a or b.get("kind") not in dict(KINDS) or b.get("lab") not in ("NK", "DTH") or not re.match(r"^20\d\d-(0[1-9]|1[0-2])$", str(b.get("from"))):
            return None, "%s: type what it is and the amount." % (nm or "A bill")
        d["bills"].append({"what": nm, "kind": b["kind"], "lab": b["lab"], "amt": a, "yearly": 1 if b.get("yearly") else 0, "from": b["from"]})
    for x in (j.get("new") or [])[:20]:
        nm, p, y = txt(x.get("what"), 80), _money(x.get("price"), 50000000), P.num(x.get("years"))
        if not nm and str(x.get("price") or "").strip() == "":
            continue
        if not nm or not p or y is None or not 1 <= y <= 30 or x.get("lab") not in ("NK", "DTH"):
            return None, "%s: type the machine, its price and the years it will last." % (nm or "The new machine")
        d["new"].append({"what": nm, "price": p, "years": y, "lab": x["lab"]})
    return d, None


def api():
    u = P.user()
    if not P.may(u):
        return P._bad("Not permitted.", 403)
    j = request.get_json(silent=True) if request.is_json else None
    if not isinstance(j, dict) or not isinstance(j.get("doc"), dict):
        return P._bad("Nothing to save.")
    d, bad = clean(j["doc"], months())
    if bad:
        return P._bad(bad)
    c = P.con_rw()
    try:
        c.execute("BEGIN IMMEDIATE")
        was, ver = doc(c)
        if ver != int(P.num(j.get("ver")) or 0):
            return P._bad("This was changed by someone else a moment ago. Open the page again; nothing is saved.", 409)
        prev = dict((h["id"], h) for h in was["heads"])
        for h in d["heads"]:                                               # what the page showed is what is kept: one month typed moves no other, a month still to come begins from the last
            if h["id"] != "ele" and h["v"]:
                h["v"].update(dict((m, cell(prev.get(h["id"]) or dict(h, v={}), m, [], {}, 1)[0]) for m in months() if m not in h["v"]))
        M._put(c, "m_exp", "doc", "all", json.dumps(d, ensure_ascii=False), json.dumps(was, ensure_ascii=False) if ver else None, u, None)
        c.commit()
    finally:
        c.close()
    return jsonify({"ok": True})


# ------------------------------------------------------------------------------------------------------------- the pages
CSS = M.CSS + """.pg{max-width:1240px;margin:0 auto;padding:14px 14px 110px;display:flex;flex-direction:column;gap:14px}.tw{background:#fff;border:1px solid #A9BAB3;border-radius:10px;overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:15px}th{background:#F3EAF8;color:#5B2C83;font-size:13px;text-align:right;padding:8px 10px;vertical-align:bottom}th:first-child,td:first-child{text-align:left}
td{border-top:1px solid #C5D2CD;text-align:right;padding:6px 10px;font-weight:600;white-space:nowrap}td:first-child{white-space:normal;min-width:150px}td small{color:#7A4510;font-weight:600}.pf{color:#1B5E38}.ls{color:#9B1C1C}.warn{color:#9B1C1C;font-weight:700}
.ex td{padding:4px 5px}.ex input{width:84px;min-height:42px;border:1px solid #A9BAB3;border-radius:8px;text-align:right;padding:0 7px;font-weight:600;background:#fff}.ex input.nm{width:180px;text-align:left}.ex input.bank{background:#EDF7F1;border-color:#1B5E38}.ex input.avg{background:#FFF4E5;border-color:#B7791F}.ex input.ed{border:2px solid #5B2C83}
.ex tr.xg td{background:#D3E2DD;font-weight:700;padding:8px 10px;text-align:left}.ex tr.xs td{font-weight:700;padding:9px 12px 9px 5px}.ex tr.xc td{background:#F3EAF8;color:#5B2C83;font-weight:700;padding:9px 12px 9px 5px}.ex tr.xs td:first-child,.ex tr.xc td:first-child,.ex tr.xf td:first-child{padding-left:10px}.ex tr.xf td{padding:9px 12px 9px 5px}
.hero{display:flex;align-items:center;gap:16px;flex-wrap:wrap}.hero .bx{background:#5B2C83;color:#fff;border-radius:10px;padding:8px 18px 12px;font-weight:600}.hero .bx b{display:block;font-size:34px;line-height:1.2}.hero p{flex:1 1 320px;margin:0;line-height:1.5}
.g2{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:14px;align-items:start}.cd{background:#fff;border:1px solid #A9BAB3;border-radius:10px;padding:12px;display:flex;flex-direction:column;gap:10px}.cd p{margin:0;font-size:13px;color:#2C3A36;line-height:1.45}
.rw{display:flex;gap:8px;flex-wrap:wrap;align-items:end}.rw .l{flex:1 1 90px}.rw .l.w{flex:2 1 190px}.rw .x{align-self:end}.kv{display:flex;align-items:center;justify-content:space-between;gap:10px;font-weight:600}.kv input{width:120px;min-height:44px;border:1px solid #7C8F88;border-radius:9px;text-align:right;padding:0 10px;font-weight:700;font-size:17px}
.pg a{color:#5B2C83;font-weight:700}.seg{max-width:440px}.seg button{padding:0 10px}@media(max-width:820px){.pg{padding:12px 10px 110px}.ex th:first-child,.ex td:first-child{position:sticky;left:0;background:#fff;z-index:1}.ex th:first-child,.ex tr.xc td:first-child{background:#F3EAF8}.ex tr.xg td:first-child{background:#D3E2DD}.ex input.nm{width:164px;font-size:14px}}
"""


def _page(title, back, label, body, js=""):
    return Response("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>" + title +
                    "</title><link rel='stylesheet' href='https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700&amp;display=swap'><style>" + CSS + "</style></head><body><div class='hd'><h1>" +
                    title + "</h1><a href='" + back + "'>" + label + "</a></div><div class='pg'>" + body + "</div>" + ("<script>" + js + "</script>" if js else "") + "</body></html>",
                    mimetype="text/html", headers={"Cache-Control": "no-store"})


def _open():
    if not P.may():
        return None, Response("Not permitted.", status=403, mimetype="text/plain")
    try:
        return P.con_ro(), None
    except Exception:                                                      # noqa: BLE001
        return None, Response("The lab database is not readable just now.", status=503, mimetype="text/plain")


def rs(x):
    n = int(abs(x) + .5)
    return ("−" if x < 0 and n else "") + P.inr(n)


def lines(L, short_, mode):
    """[(profit, name, price, tests, left, share, no cost for, to confirm)] of the packages in use, the lowest profit first"""
    out, sh, short_name = [], int(short_["share"] + .5), lambda i: re.sub(r" \(.*$", "", L["by"][i]["name"])
    for p in L["packs"]:
        if p["on"] and p["tests"] and p["price"]:
            s, no, ask = M.cost(p["tests"], L["by"], mode)
            t = int(s + .5)
            left = p["price"] - t - short_["vials"]
            out.append((left - sh, p["name"], p["price"], t, left, sh, [short_name(i) if i in L["by"] else i for i in no], [short_name(i) for i in ask]))
    return sorted(out, key=lambda x: (x[0], x[1]))


def costs_page():
    if request.method == "POST" or not (request.args.get("m") or request.args.get("v") == "packs"):       # S1722: each test first
        try:
            import lab_test_costs as T                                     # noqa: PLC0415
        except Exception:                                                  # noqa: BLE001 -- without that file the packages stand as they did
            T = None
        if T is not None:
            return T.api() if request.method == "POST" else T.page(sys.modules[__name__])
        if request.method == "POST":
            return P._bad("Not saved.", 503)
    c, bad = _open()
    if bad:
        return bad
    try:
        L, sh = M.master(c), short(c)
    finally:
        c.close()
    mode = request.args.get("m") if request.args.get("m") in M.MODES else sh["mode"]
    xs = lines(L, sh, mode)
    loss, bare = sum(x[0] < 0 for x in xs), sum(x[4] < 0 for x in xs)
    say = ("%d of %d make%s a loss once fixed costs are shared. " % (loss, len(xs), "s" if loss == 1 else "") if loss else "None of the %d makes a loss. " % len(xs)) + (
        "%d lose%s on tests alone." % (bare, "s" if bare == 1 else "") if bare else "None loses on tests alone." if loss else "")
    h = ("<div class='seg'><button type='button' onclick=\"location.href='%s'\">Each test</button><button type='button' class='on'>Packages</button></div>" % COSTS +
         "<div class='hero'><div class='seg' role='group' aria-label='Biochemistry machine' style='flex:1 1 320px'>" + "".join(
        "<button type='button' onclick=\"location.href='%s?m=%s'\" class='%s'>%s</button>" % (COSTS, m, "on" if m == mode else "", t) for m, t in (("now", "Semi-automatic (in use)"), ("em", "EM200 (proposed)"))) +
        "</div><p>Fixed costs: <b>%s for each patient</b>, from <a href='%s'>Monthly expenses</a>. Lowest profit first. Only you and Dr Bhawna see this page.</p></div>" % (rs(sh["share"]), EXPENSES))
    h += "<div class='%s'>%s</div>" % ("warn" if loss else "pf", say)
    h += "<div class='tw'><table><thead><tr><th>Package</th><th>Price</th><th>Cost of tests</th><th>Vials, needle, printing</th><th>Left from the price</th><th>Share of fixed costs</th><th>Profit</th></tr></thead><tbody>"
    for pr, nm, price, t, left, share, no, ask in xs:
        note = ("no cost yet: " + ", ".join(no) if no else "") + ("; " if no and ask else "") + ("to confirm: " + ", ".join(ask) if ask else "")
        h += "<tr><td>%s%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td class='%s'>%s%s</td></tr>" % (
            P.esc(nm), " <small>%s</small>" % P.esc(note) if note else "", rs(price), rs(t), rs(sh["vials"]), rs(left), rs(share), "ls" if pr < 0 else "pf", rs(pr),
            " · %d%%" % int(pr * 100 / price + .5) if pr > 0 else "")
    return _page("What each package costs us", M.PAGE, "Back to tests and packages", h + "</tbody></table></div>")


JS = r"""(function(){
var D=window.DATA,d=JSON.parse(JSON.stringify(D.doc)),b0=JSON.stringify(D.doc),busy=0,said='';
function $(i){return document.getElementById(i)}
function E(s){return String(s==null?'':s).replace(/[&<>"']/g,function(m){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]})}
function n0(x){return Math.round(x).toLocaleString('en-IN')}
function inr(x){return (x<0?'−':'')+'₹'+n0(Math.abs(x))}
function num(v){return Number(String(v).replace(/,/g,''))||0}
function avg(){var k=D.ms.filter(function(m){return D.ele[m]!=null}),s=0;k.forEach(function(m){s+=D.ele[m]});return k.length?Math.round(s/k.length/(num(d.part)||1)):0}
function cell(h,m){if(h.v[m]!=null&&h.v[m]!=='')return [num(h.v[m]),'typed'];if(h.id==='ele')return D.ele[m]!=null?[Math.round(D.ele[m]/(num(d.part)||1)),'bank']:[avg(),avg()?'avg':'none'];
 var o=D.doc.heads.filter(function(x){return x.id===h.id})[0],b=o?Object.keys(o.v).filter(function(x){return x<m}).sort():[];return b.length?[num(o.v[b[b.length-1]]),'before']:[num(h.std),'std']}
function plus(f){var y=+f.slice(0,4)+1;return y+f.slice(4)}
function live(b){return b.yearly||plus(b.from)>D.ms[D.ms.length-1]}
function bills(k,lab){var s=0;d.bills.forEach(function(b){if(b.kind===k&&b.lab===lab&&live(b))s+=num(b.amt)});return s/12}
function fund(p,y){var n=y*12,i=Math.pow(1.07,1/12)-1;return n>0?p*i/(Math.pow(1+i,n)-1):0}
function neu(lab){var s=0;d['new'].forEach(function(x){if(x.lab===lab)s+=fund(num(x.price),num(x.years))});return s}
function rows(lab){return d.heads.filter(function(h){return h.lab===lab}).map(function(h){return {h:h,c:D.ms.map(function(m){return cell(h,m)})}}).concat(D.kinds.map(function(k){var a=bills(k[0],lab);return {n:k[1],c:D.ms.map(function(){return [a,'bills']})}}),[{n:'Machine replacement',c:D.ms.map(function(){return [neu(lab),'new']})}])}
function work(){var all=D.ms.map(function(){return 0}),s=0,p=0;['NK','DTH'].forEach(function(lab){if(lab==='DTH'&&!d.dth)return;rows(lab).forEach(function(r){r.c.forEach(function(x,i){all[i]+=x[0]})})});
 D.ms.forEach(function(m,i){if(D.pats[m]){s+=all[i];p+=D.pats[m]}});return {all:all,s:s,p:p,sh:p?s/p:0}}
function row(r){var t=0;r.c.forEach(function(x){t+=x[0]});if(!r.h&&!t&&r.n===D.kinds[2][1])return '';if(!r.h)return "<tr class='xf'><td>"+E(r.n)+"</td>"+r.c.map(function(x){return '<td>'+(x[0]?n0(x[0]):'–')+'</td>'}).join('')+'<td>'+(t?n0(t):'–')+'</td></tr>';
 return "<tr><td><input class='nm' data-hn='"+r.h.id+"' value='"+E(r.h.name)+"' aria-label='Name of the expense'></td>"+r.c.map(function(x,i){var m=D.ms[i],v=r.h.v[m];return "<td><input inputmode='numeric' data-h='"+r.h.id+"' data-m='"+m+"' class='"+(x[1]==='bank'?'bank':x[1]==='avg'?'avg':'')+"' value='"+(v!=null&&v!==''?n0(num(v)):x[0]?n0(x[0]):'')+"' aria-label='"+E(r.h.name+' '+D.mn[i])+"'></td>"}).join('')+"<td data-t='"+r.h.id+"'>"+(t?n0(t):'–')+"</td></tr>"}
function table(){var w=work(),c=D.ms.length+2,h="<thead><tr><th>Expense ₹</th>"+D.mn.map(function(x){return '<th>'+x+'</th>'}).join('')+"<th>Total</th></tr></thead><tbody>";
 h+=rows('NK').map(row).join('')+"<tr class='xg'><td colspan='"+c+"'>DTH lab <button class='sw"+(d.dth?' on':'')+"' data-dth aria-pressed='"+!!d.dth+"' style='margin-left:10px'>"+(d.dth?'Counted':'Not counted')+"</button></td></tr>"+rows('DTH').map(row).join('').replace(/<tr/g,d.dth?'<tr':"<tr style='opacity:.45'");
 $('tb').innerHTML=h+foot(w)+'</tbody>'}
function foot(w){var s=0;w.all.forEach(function(x){s+=x});return "<tr class='xs' data-ft><td>All expenses</td>"+w.all.map(function(x){return '<td>'+n0(x)+'</td>'}).join('')+'<td>'+n0(s)+"</td></tr><tr class='xf' data-ft><td>Patients, from Labmate</td>"+D.ms.map(function(m){return '<td>'+(D.pats[m]?n0(D.pats[m]):'no bills here')+'</td>'}).join('')+'<td>'+n0(w.p)+"</td></tr><tr class='xc' data-ft><td>Each patient carries</td>"+D.ms.map(function(m,i){return '<td>'+(D.pats[m]?inr(w.all[i]/D.pats[m]):'–')+'</td>'}).join('')+'<td>'+(w.p?inr(w.sh):'–')+'</td></tr>'}
function top(){var w=work(),a=D.ms.length;$('sh').textContent=w.p?inr(w.sh):'–';$('say').innerHTML=w.p?E(inr(w.s)+' spent'+(a?' from '+D.mn[0]+' to '+D.mn[a-1]:'')+', shared by '+n0(w.p)+' patients. ')+'<b>Type the real figures over these.</b> The share moves as you type.':'Labmate’s bills are not here yet.'}
function soft(){var w=work();[].forEach.call(document.querySelectorAll('[data-ft]'),function(x){x.remove()});$('tb').querySelector('tbody').insertAdjacentHTML('beforeend',foot(w));d.heads.forEach(function(h){var t=0,e=document.querySelector("[data-t='"+h.id+"']");D.ms.forEach(function(m){t+=cell(h,m)[0]});if(e)e.textContent=t?n0(t):'–'});top();bar()}
function opt(xs,v){return xs.map(function(x){return "<option value='"+x[0]+"'"+(String(x[0])===String(v)?' selected':'')+'>'+E(x[1])+'</option>'}).join('')}
var LB=[['NK','NK lab'],['DTH','DTH lab']];
function bl(){$('bl').innerHTML=d.bills.map(function(b,i){return "<div class='rw' data-b='"+i+"'><label class='l w'>What is it<input data-f='what' value='"+E(b.what)+"' placeholder='Like a repair or a licence'></label><label class='l'>₹ in all<input inputmode='numeric' data-f='amt' value='"+E(b.amt===''?'':n0(num(b.amt)))+"'></label><label class='l'>Kind<select data-f='kind'>"+opt([['amc','AMC'],['fix','Breakdown'],['other','Other']],b.kind)+"</select></label><label class='l'>Lab<select data-f='lab'>"+opt(LB,b.lab)+"</select></label><label class='l'>Comes<select data-f='yearly'>"+opt([[1,'Every year'],[0,'Once']],b.yearly)+"</select></label>"+(Number(b.yearly)?'':"<label class='l'>Month<select data-f='from'>"+opt(D.pick,b.from)+"</select></label>")+"<button class='x' data-bx='"+i+"' aria-label='Remove this bill'>×</button></div>"}).join('')}
function nw(){$('nw').innerHTML=d['new'].map(function(x,i){return "<div class='rw' data-n='"+i+"'><label class='l w'>Machine<input data-f='what' value='"+E(x.what)+"' placeholder='Like the EM200'></label><label class='l'>Price ₹<input inputmode='numeric' data-f='price' value='"+E(x.price===''?'':n0(num(x.price)))+"'></label><label class='l'>Lasts, years<input inputmode='numeric' data-f='years' value='"+E(x.years)+"'></label><label class='l'>Lab<select data-f='lab'>"+opt(LB,x.lab)+"</select></label><button class='x' data-nx='"+i+"' aria-label='Remove this machine'>×</button><p style='flex:1 1 100%' data-put></p></div>"}).join('');put()}
function put(){d['new'].forEach(function(x,i){var e=document.querySelector("[data-n='"+i+"'] [data-put]");if(e)e.textContent=num(x.price)&&num(x.years)?inr(fund(num(x.price),num(x.years)))+' a month put aside, so the price is there when it wears out.':''})}
function bar(){var b=$('bar'),ch=JSON.stringify(d)!==b0;if(!ch){b.className='bar'+(said?' on ok':'');b.innerHTML=said?'<div>'+E(said)+'</div>':'';return}
 b.className='bar on';b.innerHTML="<div><b>Each patient carries "+(work().p?inr(work().sh):'–')+"</b><span class='s'>Not saved yet</span></div><button class='b u' data-undo>Undo</button><button class='b v' data-save"+(busy?' disabled':'')+">"+(busy?'Saving…':'Save')+"</button>"}
function all(){table();top();bl();nw();['vials','visit','part','reag'].forEach(function(k){$(k).value=k==='part'?d[k]:n0(num(d[k]))});[].forEach.call(document.querySelectorAll('[data-mode]'),function(x){x.className=x.getAttribute('data-mode')===d.mode?'on':''});bar()}
function digits(i){var q=i.value.replace(/[^0-9]/g,'').slice(0,8);i.value=q===''?'':n0(Number(q));return q===''?'':Number(q)}
function head(id){return d.heads.filter(function(h){return h.id===id})[0]}
document.addEventListener('input',function(e){var i=e.target,g=function(x){return i.getAttribute(x)};said='';
 if(g('data-h')){head(g('data-h')).v[g('data-m')]=digits(i);i.className='ed';soft()}
 else if(g('data-hn')){head(g('data-hn')).name=i.value;bar()}
 else if(i.id==='part'){d.part=i.value.replace(/[^0-9.]/g,'');i.value=d.part;table();top();bar()}
 else if(['vials','visit','reag'].indexOf(i.id)>=0){d[i.id]=digits(i);bar()}
 else if(g('data-f')&&i.tagName==='INPUT')field(i)});
function field(i){var f=i.getAttribute('data-f'),r=i.closest('[data-b],[data-n]'),b=r.hasAttribute('data-b')?d.bills[r.getAttribute('data-b')]:d['new'][r.getAttribute('data-n')];
 b[f]=f==='amt'||f==='price'?digits(i):f==='years'||f==='yearly'?Number(String(i.value).replace(/[^0-9]/g,'')):i.value;if(f==='yearly')bl();table();top();put();bar()}
document.addEventListener('change',function(e){if(e.target.tagName==='SELECT'&&e.target.getAttribute('data-f'))field(e.target)});
document.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;var g=function(x){return b.getAttribute(x)},a=function(x){return b.hasAttribute(x)};said='';
 if(a('data-dth')){d.dth=d.dth?0:1;table();top();bar()}
 else if(a('data-mode')){d.mode=g('data-mode');all()}
 else if(a('data-addh')){d.heads.push({id:'x'+Date.now().toString(36),name:'',lab:g('data-addh'),std:null,v:{}});table();bar();var q=document.querySelectorAll('.nm');[].forEach.call(q,function(x){if(!x.value)x.focus()})}
 else if(a('data-addb')){d.bills.push({what:'',kind:'fix',lab:'NK',amt:'',yearly:0,from:D.pick[0][0]});bl();bar()}
 else if(a('data-addn')){d['new'].push({what:'',price:'',years:7,lab:'NK'});nw();bar()}
 else if(a('data-bx')){d.bills.splice(Number(g('data-bx')),1);all()}else if(a('data-nx')){d['new'].splice(Number(g('data-nx')),1);all()}
 else if(a('data-undo')){d=JSON.parse(b0);all()}
 else if(a('data-save')&&!busy){busy=1;bar();fetch(location.pathname,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({ver:D.ver,doc:d})}).then(function(r){return r.json()}).then(function(j){busy=0;if(j.ok){b0=JSON.stringify(d);location.reload()}else{bar();alert(j.error||'Not saved')}}).catch(function(){busy=0;bar();alert('No network. Nothing is lost here; press Save again.')})}});
window.addEventListener('beforeunload',function(e){if(JSON.stringify(d)!==b0){e.preventDefault();e.returnValue=''}});
all()})();"""


def expenses_page():
    if request.method == "POST":
        return api()
    c, bad = _open()
    if bad:
        return bad
    try:
        d, ver, ms, pats, ele, _w = sheet(c)
        try:
            reag = reagents(c, M.master(c), ms)
        except Exception:                                                  # noqa: BLE001 -- only a check: the sheet stands without it
            reag = None
    finally:
        c.close()
    now = dt.datetime.now(P.IST).date()
    pick = [[m, "%s %s" % (name(m), m[:4])] for m in (_ym(now.year, now.month - k) for k in range(12))]
    data = {"doc": d, "ver": ver, "ms": ms, "mn": [name(m) for m in ms], "pats": pats, "ele": ele, "kinds": KINDS, "pick": pick}
    none = [name(m) for m in ms if m not in ele]
    h = "<div class='hero'><div class='bx'><b id='sh'></b>for each patient, in every package</div><p id='say'></p></div><div class='tw'><table class='ex' id='tb'></table></div>"
    h += "<div class='rw'><button class='b' data-addh='NK'>Add an expense</button><button class='b' data-addh='DTH'>Add a DTH lab expense</button></div>"
    h += "<p class='mu' style='margin:0'>" + ("Electricity is read from the ICICI account, the lab's part of it (green)." + (
        " No bill was found there for %s, so the average stands (amber)." % ", ".join(none) if none else "") if ele else "No electricity bill was found in the ICICI account for these months. Type it.") + \
        " A figure you type stays, and a new month begins from the month before. Salaries, internet and other began from your June 2026 sheet. The sugar camps are left out of the patients; DTH's other patients are counted.</p>"
    h += ("<div class='g2'><div class='cd'><h2>AMC, breakdowns and other bills</h2><p>Each is spread over 12 months. A bill that comes once stops counting a year after its month.</p><div id='bl' class='col'></div>"
          "<div><button class='b' data-addb>Add a bill</button></div></div><div class='cd'><h2>A new machine</h2><p>The machines you have are not counted: they have paid back. When you plan to buy one, type it here and "
          "its price is put aside month by month, at 7% a year, as on the X-ray page.</p><div id='nw' class='col'></div><div><button class='b' data-addn>Add a new machine</button></div></div>")
    kv = lambda t, i: "<div class='kv'><label for='%s'>%s</label><input id='%s' inputmode='decimal'></div>" % (i, t, i)        # noqa: E731
    h += ("<div class='cd'><h2>For each patient</h2><div class='seg' role='group' aria-label='Biochemistry runs on'><button data-mode='now'>Semi-automatic now</button><button data-mode='em'>EM200</button></div>"
          "<p>Both costs of each test are kept. Change this the day the EM200 starts.</p>" + kv("Vials, needle, printing ₹", "vials") + kv("A home visit, extra ₹", "visit") +
          kv("The lab pays one part in", "part") + "<p>3 means one third of the electricity bill.</p></div>")
    h += ("<div class='cd'><h2>Reagents: a check, not added</h2><p>They are already in the cost of each test. This only shows whether those costs are right.</p>" + kv("Reagent bills, a month ₹", "reag") +
          "<div class='kv'><span>By the tests billed, about</span><b>%s</b></div></div></div>" % (rs(round(reag, -2)) if reag else "Cannot be said yet"))
    h += "<div class='bar' id='bar' role='status'></div>"
    js = "window.DATA=" + json.dumps(data, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", " ").replace("\u2029", " ") + ";" + JS
    return _page("Monthly expenses: what each patient carries", COSTS + "?v=packs", "Back to costs", h, js)


def attach(bp, fin_db_getter):
    """Called by lab_door after lab_master."""
    P._fin_db = fin_db_getter
    bp.add_url_rule(COSTS, "s1445_costs", costs_page, methods=["GET", "POST"])
    bp.add_url_rule(EXPENSES, "s1445_expenses", expenses_page, methods=["GET", "POST"])
    return bp


# ================================================================ S1741_EXPENSE_TABLE (the parent, session 828, 30-Dec-2026; D1768, planned_S828_lab_costs)
def month(c, ym):
    """One month of this sheet for the parent's nightly expense feed: {"ym", "heads": [{id, name, lab, amount (rupees or None), basis, note}], "total"}.
    READS ONLY; the sheet and its pages are as they were. Its own rules: a typed figure, else the last typed before it, else the starting one; electricity =
    the lab's part of the bill the ICICI account paid (the average of the known months while that month's is not there). What a single month needs that the
    sheet's twelve columns do not: a yearly bill counts a twelfth from its own month on, a bill that came once for the twelve months from it. The reagent
    figure is the sheet's own ('a check' there, since each test carries its cost; here, where a month's net is wanted, it stands for the bills)."""
    d, _ver = doc(c)
    ms = sorted(set(months()) | {ym})
    ele, out = electricity(ms), []
    for h in d["heads"]:
        x, how = cell(h, ym, ms, ele, d["part"])
        note = {"bank": "from the ICICI account", "avg": "the average of the months in the bank, until this month's bill is there", "typed": "typed on the sheet",
                "before": "the last figure typed"}.get(how, "")
        out.append({"id": h["id"], "name": h["name"], "lab": h["lab"], "amount": None if how == "none" else x, "basis": "feed" if how in ("bank", "typed") else "std", "note": note})
    for lab, _n in LABS:
        for k, n in KINDS:
            mine = [b for b in d["bills"] if b["kind"] == k and b["lab"] == lab and b["from"] <= ym and (b.get("yearly") or ym < _ym(int(b["from"][:4]), int(b["from"][5:]) + 12))]
            out.append({"id": k if lab == "NK" else "dth_" + k, "name": n, "lab": lab, "amount": sum(b["amt"] for b in mine) / 12.0, "basis": "spread", "note": " · ".join(b["what"] for b in mine)})
        mine = [x for x in d["new"] if x["lab"] == lab]
        out.append({"id": "new" if lab == "NK" else "dth_new", "name": "Machine replacement", "lab": lab, "amount": sum(fund(x["price"], x["years"]) for x in mine),
                    "basis": "spread", "note": " · ".join(x["what"] for x in mine)})
    out.append({"id": "reag", "name": "Reagents and kits", "lab": "NK", "amount": d["reag"], "basis": "std", "note": "until the scanned bills of the pathology lane replace it"})
    return {"ym": ym, "heads": out, "total": sum(h["amount"] or 0 for h in out if h["lab"] == "NK")}


if __name__ == "__main__":
    import sqlite3
    c_, f_ = P.con_ro(), sys.argv[1] if len(sys.argv) > 1 else ""
    if f_:
        fc = sqlite3.connect("file:%s?mode=ro" % f_, uri=True)
        P._fin_db = lambda: fc
    d_, _v, ms_, p_, e_, w_ = sheet(c_)
    print("EXPENSES %s; patients %s; ICICI electricity %s; a patient carries %.2f" % (" ".join(ms_), " ".join(str(p_[m]) for m in ms_), " ".join("%s:%d" % (m, e_[m]) for m in ms_ if m in e_) or "none", w_["share"]))
    xs_ = lines(M.master(c_), short(c_), "now")
    print("COSTS %d packages, %d below zero; no cost for: %s" % (len(xs_), sum(x[0] < 0 for x in xs_), ", ".join(sorted(set(n for x in xs_ for n in x[6]))) or "none"))
    c_.close()
