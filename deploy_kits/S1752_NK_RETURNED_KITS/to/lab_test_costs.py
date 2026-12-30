#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_test_costs.py -- S1722_LAB_COST_LIST (NK Pathology, session 818, 29-Dec-2026; his words 20:11 and 20:13): the first view of /finance/lab/tests/costs,
every test one by one. For him and Dr Bhawna alone.

  1  the tests without a cost, on top, by kind (semi-automatic, electrolyte, hormones ...), the busiest first
  2  the tests whose cost is not what the last purchase bill says
  3  every other test in use
Each row: the price we charge, what the test costs us, and what the lab's scanned purchase bills say, with a button that puts that figure in the box.

ONE STORE. The price is lab_master's own (lab_answer m_rate, written by lab_master.save on every key of the test, with the MRPs of the packages); the cost is its
m_cost. Nothing is kept here but how many tests one pack gives, when he corrects it: lab_answer kind m_pack, key = the item's name on the bill.
The bills are the Scan App's (assets.db: bills, bill_items, lane lab_purchase), opened read-only; a page joined to a bill is read as part of it (S1752). A cost from a bill is never in force by itself.
Cost from a bill = the pack's price with GST / the tests in the pack. A bottle in ml counts as 1 ml a test until he types otherwise."""
import json
import os
import re
import sqlite3
import sys

from flask import Response, jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_masters_page as P                                               # noqa: E402
import lab_staff as LS                                                     # noqa: E402
import lab_master as M                                                     # noqa: E402
import lab_test_list as TL                                                 # noqa: E402

KIT = "S1752_NK_RETURNED_KITS"
P.KINDS = tuple(P.KINDS) + ("m_pack", "m_bottle")                        # m_bottle: S1724, what the lab staff type (lab_bottles)
KINDS = (("semi", "Semi-automatic (biochemistry)"), ("ele", "Electrolyte machine"), ("hor", "Hormones and vitamins"), ("ser", "Cards, kits and serology"),
         ("hae", "Haematology and clotting"), ("uri", "Urine and stool"), ("cul", "Stains and cultures"), ("flu", "Fluids and semen"),
         ("bio", "Biopsy and cytology"), ("oth", "Others"), ("out", "Sent to an outside lab: type what they charge us"))
ELE = ("sodium", "potassium", "lm:G02S01T76", "chloride", "lm:G02S01T86")
CARDS = ("lm:G02S02T04", "lm:G02S02T30", "lm:G08S02T19")                   # troponin I and T, the malaria card
GROUP = dict(zip(TL.GROUPS, ("semi", "hae", "hor", "ser", "uri", "cul", "flu", "bio")))
GROUP.update({TL.HA: "hae", TL.BI: "semi"})
# an item on a bill -> the test it is for, and the tests in a pack when its name does not say (VIDAS strips come 60 to a box)
RULES = tuple((re.compile(rx, re.I), i, n) for rx, i, n in (
    (r"VIDAS.*TSH", "lm:G06S02T03", 60), (r"^TSH\b", "lm:G06S02T03", None), (r"VIDAS.*\bF\s*T\s*4", "x:ft4", 60), (r"VIDAS.*\bT4", "x:t4", 60), (r"VIDAS.*\bT3", "x:t3", 60),
    (r"VIDAS.*VIT\w*\s*B\s*-?12", "lm:G07S01T01", 60), (r"^VIT\w*\s*B\s*-?12", "lm:G07S01T01", None), (r"VIT\w*\s*D\b", "vitamin d", 60),
    (r"\bHBA1C\b", "lm:G01S03T18", None), (r"\bB\W*HCG\b", "lm:G06S01T54", None), (r"PROLACTIN", "lm:G06S01T10", 60),
    (r"^HCV\b.*CARD", "lm:G08S01T93", 1), (r"^HIV\b.*CARD", "hiv aids", 1), (r"^HBSAG\b", "lm:G08S02T13", 1), (r"MALARIA.*(CARD|ANTIGEN)", "lm:G08S02T19", 1),
    (r"TYPHOID CARD IG", "lm:G08S02T23", 1), (r"TYPH(OID|IDOT)", "lm:G08S02T23", None), (r"DENGUE", "lm:G08S01T20", 1), (r"\bWIDAL\b", "lm:G08S01T21", None), (r"^ASO\b.*TEST", "lm:G08S03T03", None),
    (r"^(RPR|VDRL)\b", "vdrl", None), (r"\bCRP\b", "lm:G08S03T02", None), (r"\bRA\b.*(TURBI|FACTOR|LATEX)", "r a factor quantitative", None),
    (r"^CREATININE", "creatinine", None), (r"^UREA\b", "urea", None), (r"^URIC", "uric acid", None), (r"^(SGPT|ALT)\b", "sgpt", None), (r"^(SGOT|AST)\b", "sgot", None),
    (r"^(ALP|ALK)", "alkaline phosphatase", None), (r"^AMYLASE", "amylase", None), (r"^LIPASE", "lm:G02S02T23", None), (r"^CHOLEST", "cholesterol", None),
    (r"^TRIGLY", "triglycerides", None), (r"^GLUCOSE", "lm:G02S01T06", None), (r"^CALCIUM", "calcium", None), (r"^PHOSPH", "phosphorous", None), (r"^BILIRUBIN", "lm:G02S01T13", None),
    (r"^GGT", "lm:G02S01T41", None), (r"^ADA\b", "lm:G02S03T03", None), (r"^MAGNES", "lm:G02S01T51", None), (r"^CP?K\W*MB", "cpk mb", None), (r"^CP?K\b(?!\W*MB)", "cpk", None), (r"^PPD\b", "mantoux", None),
    (r"^ESR TUBE", "lm:G01S01T12", 1)))
SUMS = (("lm:G06S02T10", ("x:t4", "lm:G06S02T03")), ("free thyroid profile", ("x:ft4", "lm:G06S02T03")))      # his word: T4 + TSH, FT4 + TSH
RETURNED = {"2217": re.compile(r"(TSH|B\s*-?12|HBA1C)\b.*FINOVA", re.I)}                           # B12, TSH and HbA1c of this bill went back (his pen on it)
ADS = re.compile(r"TREATMENT|AMC|WANTED|PRINTED|MACHINE|SYRINGE|TIPE?S|BATTERY", re.I)


def assets():
    return os.environ.get("ASSETS_DB", "/root/assetapp/assets.db")


def pack_of(name):
    """(how many, 'tests' or 'ml') as the item's own name says it, or (None, None)"""
    m = re.search(r"(\d+)\s*(?:TESTS?|T)\b", name, re.I)
    if m:
        return int(m.group(1)), "tests"
    m = re.search(r"(\d+)\s*X\s*(\d+)\s*ML", name, re.I)
    if m:
        return int(m.group(1)) * int(m.group(2)), "ml"
    m = re.search(r"(\d+)\s*ML", name, re.I)
    return (int(m.group(1)), "ml") if m else (None, None)


def box_of(name):
    """S1724: (bottles in the box, ml in each) of an item that comes in bottles, else None"""
    if pack_of(name)[1] != "ml":
        return None
    m = re.search(r"(\d+)\s*X\s*(\d+)\s*ML", name, re.I)
    return (int(m.group(1)), int(m.group(2))) if m else (1, pack_of(name)[0])


def bills(ans, path=None):
    """What the lab's scanned bills say -> ({test id: the newest item that fits}, [items that belong to no single test], [bills scanned in part])"""
    best, rest, part = {}, {}, []
    try:
        c = sqlite3.connect("file:%s?mode=ro" % (path or assets()), uri=True, timeout=10)
    except sqlite3.Error:
        return best, [], None
    try:
        rows = c.execute("SELECT b.id, b.vendor, b.bill_no, b.bill_date, b.total_amount, i.item_name, i.rate, i.amount, i.quantity FROM bills b JOIN bills p ON p.id=b.id OR p.page_of=b.id JOIN bill_items i ON i.bill_id=p.id "
                         "WHERE b.lane='lab_purchase' AND COALESCE(b.status,'')<>'rejected' AND b.dup_of IS NULL AND b.page_of IS NULL AND b.bill_date IS NOT NULL ORDER BY b.bill_date, b.id, i.id").fetchall()
    except sqlite3.Error:
        return best, [], None
    finally:
        c.close()
    by = {}
    for r in rows:
        by.setdefault(r[0], []).append(r)
    cut = {}
    for xs in by.values():
        _i, vendor, no, day, tot = xs[0][:5]
        s = sum(x[7] or 0 for x in xs)
        f = tot / s if tot and s else 1.0                                  # GST on top, or a discount, spread over the bill
        if f > 1.19 and all(x[7] is not None for x in xs):
            cut[(str(no), day)] = (vendor, no, day, tot, tot - s)
        elif not f > 1.19:
            cut.pop((str(no), day), None)
        f = f if .7 <= f <= 1.19 and all(x[7] is not None for x in xs) else 1.0
        for x in xs:
            name, rate = re.sub(r"\b(\d+)[DO](?=\s*X\s*\d)", r"\g<1>0", M._clean(x[5])), x[7] / x[8] if x[7] and x[8] else x[6]
            if not rate or rate <= 0 or (str(no) in RETURNED and RETURNED[str(no)].search(name)):
                continue
            hit = next(((i, n) for rx, i, n in RULES if rx.search(name)), None)
            d = {"item": name, "price": round(rate * f, 2), "vendor": M._clean(vendor), "no": str(no or ""), "day": day}
            if hit is None:
                if not ADS.search(name):
                    rest[P._sq(name)] = d
                continue
            n, unit = pack_of(name)
            if hit[1] == 1 and unit != "tests":
                n, unit = 1, "tests"
            elif n is None and hit[1]:
                n, unit = hit[1], "guess"
            a = max((ans.get((k, P._sq(name), "tests")) or {"id": 0} for k in ("m_pack", "m_bottle")), key=lambda x: x["id"])      # S1724: his figure or the staff's, the later one
            typed = P.num(a.get("value"))
            d.update(key=P._sq(name), n=typed or n, unit=("staff" if a["kind"] == "m_bottle" else "typed") if typed else unit)
            if typed:
                d.update(by=LS.who_name(a["who"]), at=a["at"])
            if not d["n"]:
                rest[P._sq(name)] = d
                continue
            d["cost"] = round(d["price"] / d["n"], 2)
            old = best.get(hit[0])
            if old and old["key"] != d["key"]:
                d["also"] = "%s: %s a test, %s" % (old["item"], P.inr(old["cost"]), M._day(old["day"]))
            elif old and old.get("also"):
                d["also"] = old["also"]
            best[hit[0]] = d
    for i, ks in SUMS:
        if i not in best and all(k in best for k in ks):
            best[i] = {"cost": round(sum(best[k]["cost"] for k in ks), 2), "sum": True, "day": max(best[k]["day"] for k in ks)}
    return best, sorted(rest.values(), key=lambda d: d["item"].lower()), sorted(cut.values(), key=lambda x: x[2])


def kind(t):
    if t["w"] != "NK":
        return "out"
    return "ele" if t["id"] in ELE else "ser" if t["id"] in CARDS else GROUP.get(t["group"], "oth")


def rows(c, L, path=None):
    """[{id, name, kind, price, pan, cost, total, why, n, bill}] of the tests in use, the bills' other items, the bills scanned in part"""
    import lab_volumes as V                                                # noqa: PLC0415
    try:
        S = V.state(c)
        n = dict((t["id"], V.done(S, t, S["months"])) for t in S["tests"])
    except Exception:                                                      # noqa: BLE001 -- the list stands without the counts
        n = {}
    best, rest, part = bills(L["ans"], path)
    out = []
    for t in L["tests"]:
        i = t["id"]
        if t["old"] or not t["on"] or i in V.NOT_COSTED or i in V.AS_CBC or t["group"] not in TL.GROUPS and not n.get(i):
            continue
        cost = None if i in V.BORROWED and not t["cost"]["now_by"] else t["cost"]["now"]
        s, no, _ask = M.cost([i], L["by"])
        total = cost is None and i in TL.PANELS and not no
        b = best.get(i)
        out.append({"id": i, "name": t["name"], "words": t["words"], "kind": kind(t), "price": t["rate"], "pan": t["pan"], "cost": s if total else cost, "total": total,
                    "why": M.why(t, "now") if cost is not None else "", "n": n.get(i, 0), "bill": b})
    return out, rest, part


def split(rs):
    """the four parts of the page: S1724, first what the lab staff typed and he has not taken yet"""
    key = lambda r: (-r["n"], r["name"].lower())                           # noqa: E731
    new = sorted((r for r in rs if not r["total"] and r["bill"] and r["bill"].get("unit") == "staff" and (r["cost"] is None or abs(r["bill"]["cost"] - r["cost"]) >= .005)), key=key)
    at = set(r["id"] for r in new)
    rs = [r for r in rs if r["id"] not in at]
    miss = sorted((r for r in rs if r["cost"] is None), key=key)
    diff = sorted((r for r in rs if r["cost"] is not None and not r["total"] and r["bill"] and abs(r["bill"]["cost"] - r["cost"]) > max(1.0, r["cost"] * .1)), key=key)
    at = set(r["id"] for r in diff)
    return new, miss, diff, sorted((r for r in rs if r["cost"] is not None and r["id"] not in at), key=key)


CSS = """<style>.cl th{white-space:nowrap}.cl input{min-height:42px;border:1px solid #7C8F88;border-radius:9px;text-align:right;padding:0 8px;font-weight:700;font-size:16px;background:#fff;width:92px}
.cl input.ed{border:2px solid #0B5F5F;background:#E2F1F0}.cl input.no{border:2px solid #7A4510;background:#FFF4E5}.cl input.pk{width:66px;font-weight:600;font-size:14px;min-height:36px}.cl td{vertical-align:middle}
.cl td:first-child{min-width:190px}.cl td small{display:block;font-weight:500;color:#2C3A36;font-size:12px}.cl td.bl{text-align:left;white-space:normal;min-width:300px;font-weight:500;font-size:14px}.cl td.bl b{font-size:16px}
.cl tr.g td{background:#D3E2DD;font-weight:700;text-align:left;padding:8px 10px}.chips{display:flex;flex-wrap:wrap;gap:8px}.chips a{display:inline-flex;gap:6px;align-items:center;min-height:40px;padding:0 12px;border:1px solid #7A4510;border-radius:20px;background:#FFF4E5;color:#6B3A0A;text-decoration:none;font-weight:600;font-size:14px}
details.cd summary{cursor:pointer;font-weight:700;color:#073F3F;min-height:32px}.use{min-height:38px}.pg h2{margin-top:6px}.pg .find{max-width:420px}</style>"""


def _n(x):
    return ("%.2f" % x).rstrip("0").rstrip(".")


def _bill(r):
    b = r["bill"]
    if not b:
        return "<span class='mu'>not on a scanned bill</span>"
    a = "<b data-bc>%s</b> a test " % P.inr(b["cost"]) + "<button class='b use' data-use='%s'>Use</button>" % P.esc(r["id"])
    if b.get("sum"):
        return a + "<small>T4 and TSH added, from their bills</small>"
    how = {"tests": "tests in the pack", "ml": "tests: 1 ml each, change it if less", "guess": "tests in a box, the usual number", "typed": "tests in the pack, typed by %s" % P.esc(b.get("by")),
           "staff": "tests in the pack, typed by %s, %s" % (P.esc(b.get("by")), M._day(b.get("at")))}[b["unit"]]
    return a + "<small>%s · %s · %s, bill %s, %s</small><small><input class='pk' inputmode='numeric' data-pk='%s' data-price='%s' data-v='%s' value='%s' aria-label='Tests in a pack'> %s</small>%s" % (
        P.esc(b["item"]), P.inr(b["price"]), P.esc(b["vendor"].title()), P.esc(b["no"]), M._day(b["day"]), P.esc(b["key"]), b["price"], _n(b["n"]), _n(b["n"]), how,
        "<small>Before it: %s</small>" % P.esc(b["also"]) if b.get("also") else "")


def _row(r):
    i, price = P.esc(r["id"]), "" if r["price"] is None else _n(r["price"])
    cost = "" if r["cost"] is None else _n(r["cost"])
    return "<tr data-id='%s' data-w='%s'><td>%s%s</td><td>%s</td><td>%s</td><td>%s</td><td class='bl'>%s</td></tr>" % (
        i, P.esc((r["name"] + " " + r["words"]).lower()), P.esc(r["name"]), "<small>%s</small>" % P.esc(r["why"]) if r["why"] else "", r["n"] or "–",
        "<span class='mu'>only in a panel</span>" if r["pan"] else "<input inputmode='numeric' data-r='%s' data-v='%s' value='%s' aria-label='Price of %s'>" % (i, price, price, P.esc(r["name"])),
        "%s<small>its tests added</small>" % P.inr(r["cost"]) if r["total"] else "<input inputmode='decimal' data-c='%s' data-v='%s' value='%s' class='%s' aria-label='Cost of %s'>" % (
            i, cost, cost, "" if cost else "no", P.esc(r["name"])), _bill(r))


HEAD = "<table class='cl'><thead><tr><th>Test</th><th>Done since April</th><th>Price we charge ₹</th><th>Costs us ₹</th><th style='text-align:left'>What the last purchase bill says</th></tr></thead><tbody>"


def _table(rs, ids=False):
    h = HEAD
    for k, name in KINDS:
        xs = [r for r in rs if r["kind"] == k]
        if xs:
            h += "<tr class='g'%s><td colspan='5'>%s · %d</td></tr>" % (" id='k-%s'" % k if ids else "", P.esc(name), len(xs)) + "".join(_row(r) for r in xs)
    return "<div class='tw'>" + h + "</tbody></table></div>"


JS = r"""(function(){var busy=0;
function all(q){return [].slice.call(document.querySelectorAll(q))}
function clean(i,d){var v=i.value.replace(d?/[^0-9.]/g:/[^0-9]/g,'').slice(0,8);if(v!==i.value)i.value=v}
function mark(i){i.className=(i.className.replace(/ ?(ed|no)\b/g,'')+(i.value!==i.getAttribute('data-v')?' ed':i.hasAttribute('data-c')&&!i.value?' no':'')).trim()}
function ch(){var o={r:{},c:{},k:{},n:0};[['r','data-r'],['c','data-c'],['k','data-pk']].forEach(function(x){all('['+x[1]+']').forEach(function(i){if(i.value!==i.getAttribute('data-v')){o[x[0]][i.getAttribute(x[1])]=i.value;o.n++}})});return o}
function s(a,n){return n?n+' '+a+(n===1?'':'s'):''}
function bar(){var o=ch(),b=document.getElementById('bar');if(!o.n){b.className='bar';b.innerHTML='';return}
 b.className='bar on';b.innerHTML="<div><b>"+[s('price',Object.keys(o.r).length),s('cost',Object.keys(o.c).length),s('pack size',Object.keys(o.k).length)].filter(Boolean).join(', ')+" changed</b><span class='s'>Not saved yet</span></div><button class='b u' data-undo>Undo</button><button class='b v' data-save"+(busy?' disabled':'')+">"+(busy?'Saving…':'Save')+"</button>"}
function same(i,a){all('['+a+']').forEach(function(x){if(x!==i&&x.getAttribute(a)===i.getAttribute(a)){x.value=i.value;per(x)}})}
function per(i){var n=Number(i.value),e=i.closest('td').querySelector('[data-bc]');if(n>0)e.textContent='₹'+String(+(Number(i.getAttribute('data-price'))/n).toFixed(2));mark(i)}
document.addEventListener('input',function(e){var i=e.target;
 if(i.id==='q'){var w=i.value.toLowerCase().split(/\s+/).filter(Boolean);all('tr[data-id]').forEach(function(t){t.style.display=w.every(function(x){return t.getAttribute('data-w').indexOf(x)>=0})?'':'none'});all('tr.g').forEach(function(t){t.style.display=w.length?'none':''});if(w.length)all('details[data-rest]').forEach(function(d){d.open=true});return}
 if(i.hasAttribute('data-pk')){clean(i);per(i);same(i,'data-pk')}else if(i.hasAttribute('data-r')){clean(i);mark(i)}else if(i.hasAttribute('data-c')){clean(i,1);mark(i)}else return;bar()});
document.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;
 if(b.hasAttribute('data-use')){var t=b.closest('tr'),i=t.querySelector('[data-c]');i.value=t.querySelector('[data-bc]').textContent.replace(/[^0-9.]/g,'');mark(i);bar()}
 else if(b.hasAttribute('data-undo')){all('[data-v]').forEach(function(i){i.value=i.getAttribute('data-v');if(i.hasAttribute('data-pk'))per(i);else mark(i)});bar()}
 else if(b.hasAttribute('data-save')&&!busy){var o=ch();busy=1;bar();fetch(location.pathname,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({ver:VER,rates:o.r,costs:o.c,packs:o.k})}).then(function(r){return r.json()}).then(function(j){busy=0;if(j.ok){all('[data-v]').forEach(function(i){i.setAttribute('data-v',i.value)});location.reload()}else{bar();alert(j.error||'Not saved')}}).catch(function(){busy=0;bar();alert('No network. Nothing is lost here; press Save again.')})}});
window.addEventListener('beforeunload',function(e){if(ch().n){e.preventDefault();e.returnValue=''}});bar()})();"""


def seg(on, base):
    return "<div class='seg' role='group' aria-label='What to see'>" + "".join("<button type='button' onclick=\"location.href='%s'\" class='%s'>%s</button>" % (
        base + q, "on" if k == on else "", t) for k, q, t in (("tests", "", "Each test"), ("packs", "?v=packs", "Packages"))) + "</div>"


def page(C):
    """C = lab_costs: its frame and its style"""
    c, bad = C._open()
    if bad:
        return bad
    try:
        L = M.master(c)
        rs, rest, part = rows(c, L)
    finally:
        c.close()
    new, miss, diff, other = split(rs)
    now, never = [r for r in miss if r["n"]], [r for r in miss if not r["n"]]
    h = CSS + "<div class='hero'>" + seg("tests", C.COSTS) + ("<p>The price here is the one price of the system: the same one Tests and packages, the Estimate and the packages' MRP use. Change it here or there, it "
                                                              "changes in both. Only you and Dr Bhawna see this page.</p></div>")
    h += "<input id='q' class='f find' type='search' autocomplete='off' placeholder='Find a test' aria-label='Find a test'>"
    if new:
        h += "<h2>Typed by the lab staff, for you to accept · %d</h2><p class='mu' style='margin:0'>They typed how many tests a box gives. Press Use to take the cost it gives, then Save. If a number looks wrong, type your own.</p>" % len(new) + _table(new)
    h += "<h2>No cost yet · %d done since April</h2>" % len(now)
    if now:
        h += "<div class='chips'>" + "".join("<a href='#k-%s'>%s <b>%d</b></a>" % (k, P.esc(nm.split(":")[0]), sum(r["kind"] == k for r in now)) for k, nm in KINDS if any(r["kind"] == k for r in now)) + "</div>" + _table(now, True)
    if never:
        h += "<details class='cd' data-rest><summary>No cost yet, and not done since April · %d</summary>%s</details>" % (len(never), _table(never))
    if diff:
        h += "<h2>The last bill says something else · %d</h2><p class='mu' style='margin:0'>Nothing changes until you press Use and Save. The bill's figure does not count controls, repeats or strips lost.</p>" % len(diff) + _table(diff)
    h += "<details class='cd' data-rest><summary>Every other test · %d</summary>%s</details>" % (len(other), _table(other))
    if part:
        h += "<div class='cd'><h2>Bills scanned in part</h2><p>Only their last page is in the Scan App, so the items on the first page are missing here. Scan the first page and they come by themselves.</p>" + "".join(
            "<p><b>%s, bill %s, %s</b>: %s of %s not listed</p>" % (P.esc(str(v).title()), P.esc(no), M._day(d), P.inr(round(x)), P.inr(t)) for v, no, d, t, x in part) + "</div>"
    elif part is None:
        h += "<p class='warn'>The scanned bills could not be read just now.</p>"
    if rest:
        h += "<details class='cd'><summary>On the bills, but for no single test · %d</summary>%s</details>" % (len(rest), "".join(
            "<p>%s · %s · bill %s, %s</p>" % (P.esc(d["item"]), P.inr(d["price"]), P.esc(d["no"]), M._day(d["day"])) for d in rest))
    return C._page("What each test costs us", M.PAGE, "Back to tests and packages", h + "<div class='bar' id='bar' role='status'></div>", "var VER=%d;" % L["ver"] + JS)


def api():
    u = P.user()
    if not P.may(u):
        return P._bad("Not permitted.", 403)
    j = request.get_json(silent=True) if request.is_json else None
    rates, costs, packs = ((j or {}).get(k) or {} for k in ("rates", "costs", "packs")) if isinstance(j, dict) else ({}, {}, {})
    if not all(isinstance(x, dict) for x in (rates, costs, packs)) or not (rates or costs or packs) or len(packs) > 200:
        return P._bad("Nothing to save.")
    size = {}
    for k, v in packs.items():
        x = P.num(v)
        if x is None or not 1 <= x <= 100000 or not re.match(r"^[a-z0-9]+$", str(k)):
            return P._bad("Type how many tests one pack gives.")
        size[k] = x
    if rates or costs:
        c = P.con_ro()
        try:
            by = M.master(c)["by"]
        finally:
            c.close()
        want = {}
        for i, v in costs.items():
            t = by.get(i)
            if t is None:
                return P._bad("Unknown test.")
            k = t["cost"]
            want[i] = {"now": v, "em": v} if k["em"] is None or k["em"] == k["now"] else {"now": v}      # not a matter of the biochemistry machine: one cost
        r = M.save({"ver": j.get("ver"), "rates": rates, "cards": {}, "costs": want, "packs": []}, u)
        if r[1] != 200:
            return r
    if size:
        c = P.con_rw()
        try:
            c.execute("BEGIN IMMEDIATE")
            ans = P.answers(c)
            for k, x in size.items():
                M._put(c, "m_pack", k, "tests", _n(x), (ans.get(("m_pack", k, "tests")) or {}).get("value"), u, None, "costs")
            c.commit()
        finally:
            c.close()
    return jsonify({"ok": True})


if __name__ == "__main__":
    c_ = P.con_ro()
    L_ = M.master(c_)
    rs_, rest_, part_ = rows(c_, L_)
    c_.close()
    new_, miss_, diff_, other_ = split(rs_)
    print("NO COST %d done since April, %d not done; the bill differs %d; others %d; other items %d; part bills %s" % (
        sum(1 for r in miss_ if r["n"]), sum(1 for r in miss_ if not r["n"]), len(diff_), len(other_), len(rest_), "none" if not part_ else ", ".join(str(x[1]) for x in part_)))
    for k_, n_ in KINDS:
        print("  %s: %d" % (n_, sum(1 for r in miss_ if r["n"] and r["kind"] == k_)))
    for r in new_ + miss_ + diff_ + other_:
        if r["bill"]:
            print("  %-34s now %-7s bill %-7s %s" % (r["name"][:34], r["cost"], r["bill"]["cost"], json.dumps(dict((k, r["bill"].get(k)) for k in ("item", "price", "n", "unit", "day")), ensure_ascii=False)))
