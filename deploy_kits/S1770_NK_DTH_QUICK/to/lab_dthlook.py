#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_dthlook.py -- S1769_NK_DTH_PAPER (NK Pathology, session 829, 31-Dec-2026; his 14:35: "it should allow printing so that staff can check it and then the page itself can be updated by me or my
assistant ... include them only if you think they are required"; 14:36: "It will be read only on the computer"). WHAT DTH'S PAPERS ARE NEEDED FOR, one page for the computer.

  GET  /finance/lab/dthpay/look         1. what needs only a yes; 2. what is to be seen on paper, with the answer typed beside it; 3. what is answered; 4. what our own data settled
  GET  /finance/lab/dthpay/look/print   the paper list, A4, for the staff (Hindi heads)
  POST /finance/lab/dthpay/look/do      {"a": "ans", "k": row, "v": answer, "of": case, "month", "ipd", "note"} / {"a": "back", "k": row}

S1770: lab.db is written every few seconds, so the rows are kept by what they are made of, not by the file's time: DTH's tables and the register must be the same; new lab bills are taken in behind the page,
ten minutes apart. An answer is put into the kept rows. A row's number is written down (dthlook_no), so the printed paper and the screen agree for good.

Two kinds of rows. A STAY (k = 's...') that DTH's monthly sheets or Labmate have and our discharge register has not: its answer is kept in dthlook (lab.db, new, nothing is ever deleted from it) and moves no
total and no month. A LINE (k = 'l<file>.<line>') of a statement of DTH that has no case yet: its answer is the pick of the statement's own page, so it is paid only by that page's Confirm button."""
import hashlib
import os
import pickle
import sys
import tempfile
import threading
import time

from flask import Response, jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_dthpay as P                                                     # noqa: E402
import lab_dthread as X                                                    # noqa: E402

J, LS, esc, No = P.J, P.LS, P.esc, P.No
SCHEMA = "CREATE TABLE IF NOT EXISTS dthlook (id INTEGER PRIMARY KEY AUTOINCREMENT, k TEXT NOT NULL, ans TEXT NOT NULL, of TEXT, month TEXT, note TEXT, name TEXT, amt REAL, who TEXT, at TEXT NOT NULL, gone_at TEXT, gone_by TEXT)"
NUMBERS = "CREATE TABLE IF NOT EXISTS dthlook_no (k TEXT PRIMARY KEY, a TEXT NOT NULL, n INTEGER NOT NULL)"
# answer: (Hindi, English, what it does: Hindi, English)
STAY = {"paid": ("पैसा आया", "Paid by DTH", "निपट गया। महीना लिखा रहता है।", "Settled. The month is kept with it."),
        "unpaid": ("पैसा नहीं आया", "Not paid", "“DTH पर बाक़ी” में रहता है।", "Kept as still owed by DTH, with its total shown below."),
        "cash": ("मरीज़ ने cash दिया", "Patient paid cash", "निपट गया। DTH पर कुछ बाक़ी नहीं।", "Settled. Nothing is owed by DTH."),
        "other": ("Ayushman / TPA नहीं था", "Not Ayushman or TPA", "निपट गया। DTH पर कुछ बाक़ी नहीं।", "Settled. Nothing is owed by DTH."),
        "same": ("दूसरे केस का हिस्सा", "Part of another stay", "निपट गया। नोट में उस केस का IPD लिखें।", "Settled. Write that stay's IPD in the note."),
        "nf": ("काग़ज़ में नहीं मिला", "Not found on paper", "लिखा रहता है, कुछ नहीं बदलता।", "Kept as not found. Nothing changes.")}
LINE = {"ipd": ("इस IPD का है", "It is this IPD", "Statement में ये केस जुड़ जाता है। Paid तभी होगा जब statement पक्का होगा।", "The case is joined to the statement's line. It is paid only when the statement is confirmed."),
        "none": ("हमारे register में नहीं", "Not in our register", "पैसा statement में गिना जाता है, बिना केस के।", "The money counts in the statement, with no case of ours."),
        "nf": ("काग़ज़ में नहीं मिला", "Not found on paper", "लाइन खुली रहती है।", "The line stays open.")}
_kept, _busy = {}, threading.Lock()


def ensure(c):
    c.execute(SCHEMA)
    c.execute(NUMBERS)


def key_of(s):
    return "s" + hashlib.sha256(("%s|%s|%s" % (s["scheme"], s["a"], " ".join(s["fold"]))).encode()).hexdigest()[:14]


def signs(c):
    """(where the rows are kept, what they are made of: another = made again; the day and the lab's bills: another = made again behind the page)."""
    p = next((r[2] for r in c.execute("PRAGMA database_list") if r[1] == "main"), "")
    h = hashlib.md5(b"S1770")
    for t in ("admissions", "stmt_lines", "dthpay_in", "dthpay_read", "dthpay_line", "dthpay_stmt"):
        if J.has(c, t):
            h.update(t.encode())
            for r in c.execute("SELECT * FROM " + t):
                h.update(repr(r).encode())
    s2 = [J.today()] + [c.execute(q).fetchone() for t, q in (("bills", "SELECT COUNT(*), SUM(net), SUM(COALESCE(cancelled,0)) FROM bills"), ("admissions_labmate", "SELECT COUNT(*), MAX(last_bill) FROM admissions_labmate")) if J.has(c, t)]
    return os.path.join(os.path.dirname(os.path.abspath(p)), "cache", "dthlook.pkl"), h.hexdigest(), repr(s2)


def keep(f, d):
    """For both workers of the service; on this server, readable by it alone."""
    try:
        os.makedirs(os.path.dirname(f), exist_ok=True)
        n, t = tempfile.mkstemp(dir=os.path.dirname(f), prefix="dthlook_")                                # made 0600
        with os.fdopen(n, "wb") as h:
            pickle.dump(d, h)
        os.replace(t, f)
    except OSError as ex:
        print("lab_dthlook: the rows are not kept: %s" % type(ex).__name__, file=sys.stderr)


def made(c):
    f, s1, s2 = signs(c)
    d = {"d": X.lookup(c), "s1": s1, "s2": s2, "t": time.time()}
    keep(f, d)
    return d


def behind():
    """The rows made again while the page is already shown; left out if an answer or a statement came in between."""
    global _kept
    try:
        c = J.con()
        try:
            d = {"d": X.lookup(c), "t": time.time()}
            f, d["s1"], d["s2"] = signs(c)
            if d["s1"] == _kept.get("s1"):
                keep(f, d)
                _kept = d
        finally:
            c.close()
    except Exception as ex:                                                # noqa: BLE001 -- the kept rows stand; the next look tries again
        print("lab_dthlook: not made again: %s" % type(ex).__name__, file=sys.stderr)
    finally:
        _busy.release()


def data(c):
    """X.lookup, kept: made again at once when DTH's tables or the register change, behind the page when only lab bills came."""
    global _kept
    f, s1, s2 = signs(c)
    if _kept.get("s1") != s1:
        d = {}
        try:
            with open(f, "rb") as h:
                d = pickle.load(h)
        except Exception:                                                  # noqa: BLE001 -- none kept yet, or of another shape: made again
            d = {}
        _kept = d if d.get("s1") == s1 else made(c)
    if _kept["s2"] != s2 and not 0 <= time.time() - _kept["t"] < 600 and not c.in_transaction and _busy.acquire(False):
        threading.Thread(target=behind, daemon=True).start()
    return _kept["d"]


def numbers(c, letter, ks):
    """{row: its number}, given once and never again to another."""
    N = dict(c.execute("SELECT k, n FROM dthlook_no WHERE a=?", (letter,)))
    new, tx = [k for k in ks if k not in N], c.in_transaction
    top = max(N.values(), default=0)
    for k in new:
        top += 1
        N[k] = top
        c.execute("INSERT OR IGNORE INTO dthlook_no (k, a, n) VALUES (?,?,?)", (k, letter, top))
    if new and not tx:
        c.commit()
    return N


def answers(c):
    return dict((r[0], dict(zip(("k", "ans", "of", "month", "note", "who", "at"), r))) for r in c.execute("SELECT k, ans, of, month, note, who, at FROM dthlook WHERE gone_at IS NULL ORDER BY id"))


def rows(c):
    """(rows with their state: 'tap', 'paper' or 'done'; what our data settled). The number of a row is its own: it does not change when another is answered."""
    d, A = data(c), answers(c)
    out, NA, NB = [], numbers(c, "A", [key_of(s) for s in d["stays"]]), numbers(c, "B", ["l%d.%d" % (o["i"], o["r"]["n"]) for o in d["lines"]])
    held = set(x["key"] for o in d["lines"] if o["r"]["how"] == "said" and o["r"]["x"] for x in [o["r"]["x"]] + list(o["r"].get("also") or ()))
    for s in d["stays"]:
        a = A.get(key_of(s))
        out.append(dict(kind="stay", k=key_of(s), no="A%d" % NA[key_of(s)], name=s["name"], scheme=s["scheme"], a=s["a"], b=s["b"], amt=s["amt"], ipd=s["ipd"], src=s["src"], offers=[[s["near"]]] if s["near"] else [], ans=a, sheet=None,
                        state="done" if a and a["ans"] != "no" else "tap" if s["near"] and not a else "paper"))
    for o in d["lines"]:
        r, k = o["r"], "l%d.%d" % (o["i"], o["r"]["n"])
        a, of = A.get(k), [q for q in o["offers"] if not any(x["key"] in held for x in q)]                     # a case another line was given is not asked again
        said = r["how"] in ("said", "not")
        if a and a["ans"] in ("yes", "ipd", "none") and not said:          # taken back on the statement's own page
            a = None
        out.append(dict(kind="line", k=k, no="B%d" % NB[k], name=r["name"], scheme=o["scheme"], month=o["month"], i=o["i"], a=r["doa"], b=r["dod"] or r["doa"], amt=r["amt"], ipd="", src="", offers=of, ans=a, asked=bool(o["offers"] or o["listed"] or r.get("known")), sheet=o["sheet"], r=r,
                        state="done" if said or a and a["ans"] == "nf" else "paper" if a else "tap" if of or o["listed"] else "paper", listed=o["listed"]))
    return out, d["settled"]


# ------------------------------------------------------------------------------------------------------------ the taps
def drop(c, u, k):
    c.execute("UPDATE dthlook SET gone_at=?, gone_by=? WHERE k=? AND gone_at IS NULL", (J.stamp(), u, k))


def act(c, u, j):
    ensure(c)
    a, k = j.get("a"), str(j.get("k") or "")
    r = next((r for r in rows(c)[0] if r["k"] == k), None)
    if not r:
        raise No("ये लाइन अब यहाँ नहीं है। पेज फिर से खोलें।", "This row is not here any more. Please open the page again.")
    if a == "back":
        if r["kind"] == "line" and r["r"]["how"] in ("said", "not"):
            X.act(c, u, {"a": "pick", "id": r["i"], "n": r["r"]["n"], "key": ""})
            r["r"].update(how="ask", x=None, also=None)
            if not r["asked"]:                                             # what to ask was not looked for when it was answered: the rows are made again
                _kept["s1"] = None
        drop(c, u, k)
        return {"ok": True}
    if a != "ans":
        raise No("ये नहीं हो सका।", "Not saved.")
    x = []
    v, of, month, note = str(j.get("v") or ""), str(j.get("of") or ""), str(j.get("month") or ""), " ".join(str(j.get("note") or "").split())[:200]
    if r["state"] == "done":
        raise No("इसका जवाब लिखा जा चुका है। पहले “बदलें” दबाएँ।", "This is answered already. Tap Change first.")
    if v in ("yes", "no") and r["state"] != "tap":
        raise No("ये अब सवालों में नहीं है। पेज फिर से खोलें।", "This is not among the questions any more. Please open the page again.")
    if v == "yes" and not any(code(o) == of for o in r["offers"]):
        raise No("ये केस नहीं मिला। पेज फिर से खोलें।", "This case was not found. Please open the page again.")
    if r["kind"] == "stay":
        if v not in ("yes", "no") and v not in STAY:
            raise No("जवाब चुनें।", "Please choose the answer.")
        if v == "paid" and (not P.YM.match(month) or not X.LOOK_FROM[:7] <= month <= J.today()[:7]):
            raise No("किस महीने पैसा आया, वो चुनें।", "Please choose the month it was paid.")
        if v == "same" and not note:
            raise No("किस केस का हिस्सा है? नोट में उसका IPD लिखें।", "Part of which stay? Please write its IPD in the note.")
    else:
        if v not in ("yes", "no") and v not in LINE:
            raise No("जवाब चुनें।", "Please choose the answer.")
        if v == "ipd":
            x = [by_ipd(c, r, j.get("ipd"))]
            of = x[0]["key"]
        if v in ("yes", "ipd", "none"):
            X.act(c, u, {"a": "pick", "id": r["i"], "n": r["r"]["n"], "key": "none" if v == "none" else of})
            x = x or next((o for o in r["offers"] if code(o) == of), []) if v != "none" else []
            r["r"].update(how="said" if x else "not", x=x[0] if x else None, also=x[1:], known=1)
    drop(c, u, k)
    c.execute("INSERT INTO dthlook (k, ans, of, month, note, name, amt, who, at) VALUES (?,?,?,?,?,?,?,?,?)", (k, v, of, month if v == "paid" else "", note, r["name"], r["amt"], u, J.stamp()))
    return {"ok": True}


def by_ipd(c, r, ipd):
    """The one case of this IPD near the line's day, whose money has not come."""
    n = P.digits(ipd)
    if not n:
        raise No("IPD नंबर लिखें।", "Please type the IPD number.")
    H = [x for x in X.pool(c) if P.digits(x["ipd"]) == n]
    if not H:
        raise No("ये IPD हमारे पास नहीं है।", "We have no case with this IPD.")
    near = [x for x in H if X.far(X.start_of(x) or (x["month"] or "2000-01") + "-15", r["a"]) <= 60] if r["a"] else H
    if not near:
        raise No("इस IPD की तारीख़ statement से नहीं मिलती।", "This IPD is of another time: its days do not agree with the statement.")
    free = [x for x in near if not x["done"]]
    if not free:
        raise No("इस IPD का पैसा पहले आ चुका है।", "This IPD is paid already.")
    if len(free) > 1:
        raise No("इस IPD के %d केस हैं। Statement वाले पेज पर सही केस चुनें।" % len(free), "This IPD has %d lines in our register. Please choose the right one on the statement's page." % len(free))
    return free[0]


def do():
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    en, was = P.eng(u) if u else True, None
    if not isinstance(j, dict):
        return jsonify(ok=False, error="JSON only"), 415
    if not P.may_enter(u):
        return jsonify(ok=False, error="You can see this, not change it." if en else "ये आपके लिए नहीं है।"), 403
    c = J.con()
    try:
        ensure(c)
        X.ensure(c)
        was = data(c)                                                      # before the book is locked: it may take seconds
        c.execute("BEGIN IMMEDIATE") if not c.in_transaction else None
        was = data(c)
        r = act(c, u, j)
        c.commit()
        if _kept.get("s1") and _kept["d"] is was:                          # the answer is in the kept rows: they stand for the new state
            f, _kept["s1"], _ = signs(c)
            keep(f, _kept)
        return jsonify(r)
    except No as ex:
        c.rollback()
        return jsonify(ok=False, error=ex.args[1 if en else 0]), 400
    except Exception:
        _kept["s1"] = None                                                 # what is kept may hold an answer that was not written
        raise
    finally:
        c.close()


# ------------------------------------------------------------------------------------------------------------ the page
code = lambda o: "+".join(x["key"] for x in o)                             # noqa: E731 -- one case, or the two register lines of one stay
span = lambda a, b: "—" if not a else P.dm(a) if not b or b == a else "%s → %s" % (P.dm(a)[:-5] if a[:4] == b[:4] else P.dm(a), P.dm(b))              # noqa: E731
CSS = ("<style>main{max-width:1680px!important}.lk{width:100%;border-collapse:collapse;font-size:15px}.lk th{position:sticky;top:0;background:#E8EFEF;color:#1E2A2A;font-size:13px;padding:9px 10px;z-index:1}.lk td{padding:9px 10px;vertical-align:middle}"
       ".lk tbody.g:hover td{background:#F6FAFA}.lk tbody.g{border-bottom:1px solid #C9D3D3}.lk tbody.g td{border-bottom:0}.lk .no{color:#4A5656;font-variant-numeric:tabular-nums;white-space:nowrap;width:1%}.lk .nm{font-weight:600;min-width:150px}.lk .d{white-space:nowrap}.lk .l{border-left:2px solid #C9D3D3}"
       ".lk .b{min-height:38px;padding:0 12px;font-size:14px;white-space:nowrap}.lk input,.lk select{min-height:38px;font-size:15px;padding:0 8px}.an{display:flex;gap:6px;align-items:center;flex-wrap:nowrap}.an .nt{width:150px}"
       ".ct{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}.ct a{background:#fff;border:1px solid #DDE4E4;border-radius:12px;padding:12px 16px;text-decoration:none;color:#1E2A2A;display:flex;flex-direction:column}.ct b{font-size:28px;line-height:1.15;color:#0B5F5F}.hx{display:flex;justify-content:space-between;align-items:center;gap:16px}"
       "summary::before{content:'\\25B8';margin-right:8px;color:#0B5F5F}details[open]>summary::before{content:'\\25BE'}summary{cursor:pointer;font-size:18px;font-weight:700;min-height:40px;display:flex;align-items:center}h3{margin:10px 0 0;font-size:16px}.fx{display:grid;grid-template-columns:max-content 1fr;gap:4px 16px;font-size:14px;margin-top:8px}</style>")
SCRIPT = r"""<script>(function(){var U='%s/look/do';function snd(b,el){el.disabled=true;say(SV);fetch(U,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json()}).then(function(j){if(!j.ok){el.disabled=false;say(j.error||NO,'bad');return}
try{sessionStorage.setItem('lkY',String(window.scrollY))}catch(e){}location.reload()}).catch(function(){el.disabled=false;say(NC,'bad')})}
document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('button[data-k]');if(!b)return;var k=b.getAttribute('data-k'),v=b.getAttribute('data-v');if(v==='back'){snd({a:'back',k:k},b);return}if(v){snd({a:'ans',k:k,v:v,of:b.getAttribute('data-of')||''},b);return}
var t=b.closest('.an'),q=function(n){var x=t.querySelector('[name='+n+']');return x?x.value:''};snd({a:'ans',k:k,v:q('v'),month:q('month'),ipd:q('ipd'),note:q('note')},b)});
function sh(s){var t=s.closest('.an'),m=t.querySelector('[name=month]'),i=t.querySelector('[name=ipd]');if(m)m.hidden=s.value!=='paid';if(i)i.hidden=s.value!=='ipd'}
document.addEventListener('change',function(e){if(e.target.name==='v'){sh(e.target);var t=e.target.closest('.an'),f=t.querySelector('[name=month]:not([hidden]),[name=ipd]:not([hidden])');if(f)f.focus()}});[].forEach.call(document.querySelectorAll('.an select[name=v]'),sh);
document.addEventListener('keydown',function(e){if(e.key==='Enter'&&e.target.tagName==='INPUT'){var t=e.target.closest('.an');if(t){e.preventDefault();t.querySelector('button').click()}}});
try{var y=sessionStorage.getItem('lkY');if(y!==null){sessionStorage.removeItem('lkY');window.scrollTo(0,+y)}}catch(e){}})();</script>""" % P.BASE


def seen(r, T):
    return {"sheet": T("DTH की sheet", "DTH's sheet"), "lab": "Labmate", "both": T("DTH की sheet, Labmate", "DTH's sheet, Labmate")}[r["src"]]


def where(r, T):
    if r["kind"] == "stay":
        return seen(r, T)
    return "<a href='%s/in/see?id=%d'>Statement %s</a>" % (P.BASE, r["i"], P.mn(r["month"]))


def cand(o, r, T, en):
    """Our register's side of a question, as cells."""
    x, amt = o[0], sum(y["ours"] or 0 for y in o)
    d = X.start_of(x)
    std = T("पैसा आ चुका", "paid") if x.get("done") else T("Excel में paid %s", "paid %s in the Excel") % esc(x["xl"]) if x["xl"] else ""
    if len(o) > 1:
        std = T("register में दो लाइन: ₹ %s", "two lines in the register: ₹ %s") % " + ₹ ".join(P.inr(y["ours"]) for y in o)
    if x.get("in"):
        std = T("Labmate में, डिस्चार्ज नहीं लिखा", "in Labmate, no discharge written")
    return "<td class='nm l'>%s%s</td><td>%s</td><td class=d>%s</td><td class=r>%s</td>" % (
        esc(" / ".join(dict.fromkeys(y["name"] for y in o))), "<div class=sm style='font-weight:400'>%s</div>" % std if std else "", esc(x["ipd"] or "—"), span(d, x["dod"]) if d else P.mn(x["month"]) if x["month"] else "—",
        P.inr(amt) if abs(amt - r["amt"]) <= 1 else "<span class=bad>%s</span>" % P.inr(amt))


def look(c, u):
    en, can = P.eng(u), P.may_enter(u)
    T = (lambda h, e: e) if en else (lambda h, e: h)                       # noqa: E731
    ensure(c)
    X.ensure(c)
    R, settled = rows(c)
    tap, paper, done = ([r for r in R if r["state"] == w] for w in ("tap", "paper", "done"))
    btn = lambda r, v, w, of="", cl="b": "<button class='%s' data-k='%s' data-v='%s' data-of='%s'>%s</button>" % (cl, r["k"], v, esc(of), w) if can else ""           # noqa: E731
    H = lambda *w: "<thead><tr>%s</tr></thead>" % "".join("<th%s>%s</th>" % (" class=r" if x == "₹" else "", x) for x in w)                        # noqa: E731
    money = lambda q: P.inr(sum(r["amt"] for r in q))                       # noqa: E731
    PT, KD, DY = T("मरीज़", "Patient"), T("किस्म", "Kind"), T("दिन", "Days")
    h = CSS + "<h1 style='font-size:22px;margin:2px 0 0'>%s</h1>" % T("काग़ज़ से मिलाना", "Check against paper") + "<div class=ct>%s</div>" % "".join("<a href='#%s'><b>%d</b><span>%s</span></a>" % x for x in (
        ("tap", len(tap), T("सिर्फ़ हाँ या नहीं", "need only a yes or no")), ("paper", len(paper), T("काग़ज़ में देखने हैं", "to check on paper")), ("done", len(done), T("जवाब मिल गए", "answered")), ("settled", len(settled), T("बिना काग़ज़ निपटे", "settled without paper"))))
    # 1. one tap
    h += "<section id=tap><h2>1. %s</h2><div class=sm>%s</div>" % (T("क्या ये एक ही मरीज़ है?", "Is this the same patient?"), T("बाएँ DTH का, दाएँ हमारे register का। वही हो तो “हाँ”। पक्का न हो तो “काग़ज़ में देखें”।", "DTH's on the left, our register's on the right. Tap Yes if it is the same stay. If you are not sure, send it to the paper list."))
    if tap:
        h += "<table class=lk>" + H("", T("कहाँ से", "From"), PT, KD, DY, "₹", T("हमारे register में", "In our register"), "IPD", DY, "₹", "", "")
        for r in tap:
            of = r["offers"] or [None]
            for n, o in enumerate(of):
                left = "" if n else "".join("<td rowspan=%d class='%s'>%s</td>" % (len(of), cl, w) for cl, w in (("no", r["no"]), ("", where(r, T)), ("nm", esc(r["name"])), ("", P.SCHEMES[r["scheme"]]), ("d", span(r["a"], r["b"])), ("r", P.inr(r["amt"]))))
                if n == 0:
                    left = "<tbody class=g><tr>" + left
                else:
                    left = "<tr>" + left
                mid = cand(o, r, T, en) + "<td>%s</td>" % btn(r, "yes", T("हाँ, यही है", "Yes, same"), code(o), "b g") if o else "<td class=l colspan=4>%s</td><td>%s</td>" % (
                    T("हमारे register में नहीं। DTH की महीने की sheet में इसी दिन, इतने ही ₹ में है।", "Not in our register. DTH's own monthly sheet has it, with the same day and rupees."), btn(r, "none", T("बिना केस के गिनें", "Count it, no case"), "", "b g"))
                h += left + mid + ("" if n else "<td rowspan=%d>%s</td>" % (len(of), btn(r, "no", T("काग़ज़ में देखें", "Check on paper")))) + "</tr>"
            h += "</tbody>"
        h += "</table>"
    else:
        h += "<div class=ok>%s</div>" % T("कोई सवाल बाक़ी नहीं।", "Nothing left to answer here.")
    # 2. on paper
    h += "</section><section id=paper><div class=hx><h2>2. %s</h2>%s</div>" % (T("काग़ज़ में देखें", "Check on paper"), "<a class='b g' href='%s/look/print' target=_blank rel=noopener>%s</a>" % (P.BASE, T("प्रिंट करें (A4)", "Print for the staff (A4)")) if paper else "")
    ms, m = [], J.today()[:7]
    while m >= X.LOOK_FROM[:7]:
        ms.append(m)
        m = "%04d-%02d" % ((int(m[:4]), int(m[5:]) - 1) if m[5:] != "01" else (int(m[:4]) - 1, 12))
    mon = "<select name=month aria-label='%s' hidden><option value=''>%s</option>%s</select>" % (T("महीना", "Month"), T("महीना", "Month paid"), "".join("<option value=%s>%s</option>" % (x, P.mn(x)) for x in ms))

    def form(r):
        if not can:
            return ""
        w = STAY if r["kind"] == "stay" else LINE
        return "<div class=an><select name=v aria-label='%s'><option value=''>%s</option>%s</select>%s<input name=note class=nt maxlength=200 placeholder='%s' aria-label='%s'><button class='b g' data-k='%s'>%s</button></div>" % (
            T("जवाब", "Answer"), T("जवाब चुनें", "Choose the answer"), "".join("<option value=%s>%s</option>" % (k, T(*x[:2])) for k, x in w.items()), mon if r["kind"] == "stay" else "<input name=ipd inputmode=numeric placeholder=IPD aria-label=IPD style='width:100px' hidden>",
            T("नोट", "Note"), T("नोट", "Note"), r["k"], T("सेव", "Save"))
    undo = lambda r: "<div><button class=b style='min-height:28px;font-size:12px;padding:0 8px' data-k='%s' data-v=back>%s</button></div>" % (r["k"], T("सवालों में वापस", "Back to 1")) if r["ans"] and can else ""      # noqa: E731
    for kind, t, sub in (("stay", T("A. जो केस हमारे discharge register में नहीं हैं", "A. Stays not in our discharge register"), T("DTH के रजिस्टर और slip में देखें: पैसा आया या नहीं।", "Look in DTH's register and the slips: was it paid?")),
                         ("line", T("B. Statement की लाइनें, जिनका केस नहीं मिला", "B. Statement lines with no case found"), T("DTH ने पैसा दे दिया है। सिर्फ़ मरीज़ का IPD चाहिए।", "DTH has paid these. Only the patient's IPD is needed."))):
        q = [r for r in paper if r["kind"] == kind]
        if q:
            h += "<h3>%s · %d · ₹ %s</h3><div class=sm>%s</div><table class=lk>" % (t, len(q), money(q), sub) + H("", PT, KD, "IPD" if kind == "stay" else "Statement", DY if kind == "stay" else T("भर्ती", "Admitted"), "₹", T("कहाँ दिखा", "Seen in") if kind == "stay" else T("DTH की महीने की sheet में", "On DTH's monthly sheet"), T("जवाब", "What the paper shows"))
            for r in q:
                s = r["sheet"]
                h += "<tbody class=g><tr><td class=no>%s</td><td class=nm>%s%s</td><td>%s</td><td>%s</td><td class=d>%s</td><td class=r>%s</td><td>%s</td><td>%s</td></tr></tbody>" % (
                    r["no"], esc(r["name"]), undo(r), P.SCHEMES[r["scheme"]], esc(r["ipd"] or "—") if kind == "stay" else where(r, T), span(r["a"], r["b"]), P.inr(r["amt"]), seen(r, T) if kind == "stay" else "—" if not s else "%s · %s · ₹ %s" % (esc(s["name"]), span(s["a"], s["b"]), P.inr(s["amt"])), form(r))
            h += "</table>"
    if paper:
        h += "<details><summary class=sm style='font-size:14px;font-weight:600'>%s</summary><div class=fx>%s</div></details>" % (T("कौन-सा जवाब क्या करता है", "What each answer does"), "".join("<b>%s</b><span>%s</span>" % (T(*x[:2]), T(*x[2:])) for x in list(STAY.values()) + [LINE["ipd"], LINE["none"]])
                                                                                                                                     + "<b></b><span>%s</span>" % T("कोई जवाब DTH से आए पैसे का जोड़ या महीने नहीं बदलता।", "No answer changes the money received from DTH or any month's figure."))
    else:
        h += "<div class=ok>%s</div>" % T("काग़ज़ में देखने को कुछ नहीं बचा।", "Nothing is left to check on paper.")
    # 3. answered
    owe = [r for r in done if r["kind"] == "stay" and r["ans"]["ans"] == "unpaid"]
    h += "</section><section id=done><h2>3. %s · %d</h2>%s" % (T("जवाब मिल गए", "Answered"), len(done), "<div class=sum><span>%s</span><span>₹ %s</span></div>" % (T("DTH पर बाक़ी, जो register में नहीं: %d केस", "Still owed by DTH and not in the register: %d stays") % len(owe), money(owe)) if owe else "")
    if done:
        h += "<table class=lk>" + H("", PT, KD, DY, "₹", T("जवाब", "Answer"), T("नोट", "Note"), T("किसने", "By"), "")
        for r in done:
            a, x = r["ans"], r.get("r", {}).get("x")
            if r["kind"] == "stay":
                w = T(*STAY[a["ans"]][:2]) if a["ans"] in STAY else T("वही केस: %s", "Same stay as %s") % esc(r["offers"][0][0]["name"] if r["offers"] and code(r["offers"][0]) == a["of"] else T("register वाला", "the register's"))
                w += " · " + P.mn(a["month"]) if a["month"] else ""
            else:
                w = "%s · IPD %s" % (esc(x["name"]), esc(x["ipd"] or "—")) if x else T(*LINE["none" if r["r"]["how"] == "not" else "nf"][:2])
            h += "<tbody class=g><tr><td class=no>%s</td><td class=nm>%s</td><td>%s</td><td class=d>%s</td><td class=r>%s</td><td>%s</td><td>%s</td><td class=sm>%s</td><td>%s</td></tr></tbody>" % (
                r["no"], esc(r["name"]), P.SCHEMES[r["scheme"]], span(r["a"], r["b"]), P.inr(r["amt"]), w, esc(a["note"] if a else ""), "%s<br>%s %s" % (esc(LS.who_name(a["who"])), P.dm(a["at"][:10]), a["at"][11:16]) if a else T("statement के पेज पर", "on the statement's page"), btn(r, "back", T("बदलें", "Change")))
        h += "</table>"
    else:
        h += "<div class=sm>%s</div>" % T("अभी कोई जवाब नहीं।", "No answers yet.")
    # 4. settled by the data
    h += "</section><section id=settled><details><summary>4. %s · %d</summary><div class=sm>%s</div>" % (T("बिना काग़ज़ निपटे", "Settled without paper"), len(settled), T("ये हमारे अपने data से मिल गए। कोई ग़लत लगे तो उसका statement खोलकर “ये नहीं है” दबाएँ। Paid तभी होंगे जब statement पक्का होगा।", "Our own data settled these. If one looks wrong, open its statement and tap “Not this one”. A line is paid only when its statement is confirmed."))
    if settled:
        h += "<table class=lk>" + H(PT, KD, DY, "₹", T("कहाँ से", "From"), T("हमारे register में", "In our register"), T("क्यों", "Why"))
        for s in settled:
            x = s.get("x")
            h += "<tbody class=g><tr><td class=nm>%s</td><td>%s</td><td class=d>%s</td><td class=r>%s</td><td>%s</td><td>%s</td><td>%s</td></tr></tbody>" % (
                esc(s["name"]), P.SCHEMES[s["scheme"]], span(s["a"], s["b"]), P.inr(s["amt"]), "<a href='%s/in/see?id=%d'>Statement %s</a>" % (P.BASE, s["i"], P.mn(s["month"])) if s.get("i") else T("DTH की sheet", "DTH's sheet") if s["why"] == "date" else "Labmate",
                "%s · IPD %s · ₹ %s" % (esc(x["name"]), esc(x["ipd"] or "—"), " + ₹ ".join(P.inr(y["ours"]) for y in [x] + (s.get("also") or []))) if x else "—", T(*X.WHY[s["why"]]))
        h += "</table>"
    return P.shell(en, "Check against paper", "/look", h + "</details></section>" + SCRIPT, u)


# ------------------------------------------------------------------------------------------------------------ the paper
PRINT_CSS = """@page{size:A4 landscape;margin:11mm 9mm 13mm;@bottom-left{content:"NK Pathology · DTH Ayushman / TPA";font:9px sans-serif;color:#444}@bottom-right{content:"Page " counter(page) " / " counter(pages);font:9px sans-serif;color:#444}}
*{box-sizing:border-box}body{margin:0;font-family:'Noto Sans Devanagari','Nirmala UI',Arial,sans-serif;font-size:12px;line-height:1.35;color:#000;background:#fff}h1{font-size:17px;margin:0}h2{font-size:14px;margin:12px 0 4px;break-after:avoid}p{margin:3px 0}
table{border-collapse:collapse;width:100%}thead{display:table-header-group}tr{break-inside:avoid}th,td{border:1px solid #555;padding:4px 6px;text-align:left;vertical-align:top}th{background:#E6E6E6;font-size:11px;-webkit-print-color-adjust:exact;print-color-adjust:exact}.r{text-align:right;white-space:nowrap}.nw{white-space:nowrap}
.tk{line-height:1.75}.tk span{white-space:nowrap;margin-right:12px}.bx{display:inline-block;width:11px;height:11px;border:1.3px solid #000;margin-right:4px;vertical-align:-1px}.ln{display:inline-block;border-bottom:1px solid #000;width:90px}.nt{width:15%}.sg{display:flex;gap:28px;align-items:baseline;margin-bottom:6px}.sg h1{flex:1}
.bar{padding:10px 14px;background:#0B5F5F;display:flex;gap:12px;align-items:center;color:#fff;margin-bottom:12px}.bar button{min-height:40px;padding:0 18px;font-size:15px;font-weight:600;border:0;border-radius:8px;cursor:pointer}@media screen{main{max-width:1080px;margin:0 auto;padding:0 12px 40px}}@media print{.bar{display:none}}"""


def sheet(c, u):
    """The paper list for the staff: Hindi heads, names and figures as they are. Only what is not answered."""
    ensure(c)
    X.ensure(c)
    q = [r for r in rows(c)[0] if r["state"] == "paper"]
    A, B = [r for r in q if r["kind"] == "stay"], [r for r in q if r["kind"] == "line"]
    bx = lambda *w: "<div class=tk>%s</div>" % " ".join("<span><i class=bx></i>%s</span>" % x for x in w)                             # noqa: E731
    H = lambda *w: "<table><thead><tr>%s</tr></thead><tbody>" % "".join("<th>%s</th>" % x for x in w)                               # noqa: E731
    t = lambda h, e: h                                                     # noqa: E731
    h = "<div class=sg><h1>DTH का रजिस्टर और slip देखकर भरें</h1><span>किसने देखा: <i class=ln style='width:180px'></i></span><span>तारीख़: <i class=ln></i></span></div><p>तारीख़ %s · कुल %d मरीज़ · हर मरीज़ के सामने सही खाने में ✓ लगाएँ। नाम की spelling थोड़ी अलग हो सकती है, तारीख़ और रक़म भी मिलाएँ। बीच के जो नंबर नहीं हैं, उन्हें देखने की ज़रूरत नहीं।</p>" % (P.dm(J.today()), len(q))
    if A:
        h += "<h2>A. इन मरीज़ों का पैसा आया या नहीं? (%d)</h2>" % len(A) + H("नं.", "मरीज़", "किस्म", "IPD", "जाँच के दिन", "₹", "रजिस्टर में क्या मिला", "नोट")
        for r in A:
            h += "<tr><td class=nw>%s</td><td><b>%s</b></td><td>%s</td><td>%s</td><td class=nw>%s</td><td class=r>%s</td><td>%s</td><td class=nt></td></tr>" % (
                r["no"], esc(r["name"]), P.SCHEMES[r["scheme"]], esc(r["ipd"] or ""), span(r["a"], r["b"]), P.inr(r["amt"]),
                bx("पैसा आया, महीना <i class=ln></i>", "पैसा नहीं आया", "मरीज़ ने cash दिया", "Ayushman / TPA नहीं था", "दूसरे केस का हिस्सा, IPD <i class=ln></i>", "नहीं मिला"))
        h += "</tbody></table>"
    if B:
        h += "<h2>B. इनका पैसा DTH दे चुका है। सिर्फ़ IPD ढूँढें (%d)</h2>" % len(B) + H("नं.", "मरीज़", "किस्म", "Statement", "भर्ती", "₹", "रजिस्टर में क्या मिला", "नोट")
        for r in B:
            h += "<tr><td class=nw>%s</td><td><b>%s</b></td><td>%s</td><td class=nw>%s</td><td class=nw>%s</td><td class=r>%s</td><td>%s</td><td class=nt></td></tr>" % (
                r["no"], esc(r["name"]), P.SCHEMES[r["scheme"]], P.mn(r["month"]), span(r["a"], r["b"]), P.inr(r["amt"]), bx("IPD <i class=ln></i>", "हमारे register में नहीं", "नहीं मिला"))
        h += "</tbody></table>"
    h += "" if q else "<p>काग़ज़ में देखने को कुछ नहीं है।</p>"
    return Response("<!doctype html><html lang=hi><head><meta charset=utf-8><title>DTH Ayushman TPA %s</title><link rel=stylesheet href='%s'><style>%s</style></head><body><div class=bar><button onclick='window.print()'>Print</button><span>A4, landscape</span></div><main>%s</main></body></html>" % (
        J.today(), LS.DEVA, PRINT_CSS, h), mimetype="text/html", headers={"Cache-Control": "no-store"})


def attach(bp):
    """Called by lab_dthread.attach."""
    bp.add_url_rule(P.BASE + "/look", "s1768_look", P.frame(look))
    bp.add_url_rule(P.BASE + "/look/print", "s1769_print", P.frame(sheet))
    bp.add_url_rule(P.BASE + "/look/do", "s1769_do", do, methods=["POST"])
