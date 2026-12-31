#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_dthauto.py -- S1775_NK_DTH_AUTO (NK Pathology, session 829, 31-Dec-2026; his 19:56: "The system can also confirm such statements if the data says what you are saying ... only the differences should come
to me", and his 20:01 "yes" to the rule below). THE SYSTEM CONFIRMS WHAT AGREES; A PERSON ANSWERS ONLY THE DIFFERENCES.

A statement (PDF) of DTH that was read, whose lines add up to its printed total, is confirmed by the system as soon as it is there: login 'system' on the statement and on each of its lines.
  paid by itself     the case is found (lab_dthread's rules: name, day and rupees, or DTH's own sheet, or the discharge Excel) and the rupees are ours; or a person has answered that line before
  asked, not paid    'amt'  DTH's rupees are not ours · 'name'  the name is written quite otherwise, or the days are apart with nothing to explain it · 'find'  no case, or more than one
A case the discharge Excel has as paid is not asked: nothing changes by it. A line that is asked stands on the statement without a case (so the statement's total stays right) until it is answered; its case stays owed.
dthpay_ask (lab.db): one row a line asked, its answer, who and when; "Change" opens it again. Taking a whole statement back (he alone, on its page) also takes the system off that statement: dthpay_off.
A statement that does not add up is not confirmed: it is named in the same list.

  asks(c)                                    the lines still to answer, with the cases to offer
  POST /finance/lab/dthpay/ask/do            {"a": "yes", "id", "key"?} {"a": "ipd", "id", "ipd"} {"a": "no", "id"} {"a": "back", "id"}
  sweep(c, hold=())                          confirms what can be; called when a PDF was read, or its kind, total or a line was put right"""
import fcntl
import json
import os
import sys
import tempfile
import threading

from flask import jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_dthlook as K                                                    # noqa: E402
import lab_dthpay as P                                                     # noqa: E402
import lab_dthread as X                                                    # noqa: E402

J, LS, esc, No = P.J, P.LS, P.esc, P.No
KIT = "S1775_NK_DTH_AUTO"
WHO = "system"
WAITS = "waits for an answer"
LIKE = .75                                                                 # below it a name is asked
SCHEMA = ("CREATE TABLE IF NOT EXISTS dthpay_ask (id INTEGER PRIMARY KEY AUTOINCREMENT, inn INTEGER NOT NULL, n INTEGER NOT NULL, stmt INTEGER NOT NULL, kind TEXT NOT NULL, key TEXT, name TEXT, doa TEXT, dod TEXT,"
          " amt REAL, lines TEXT, at TEXT NOT NULL, ans TEXT, of TEXT, who TEXT, ans_at TEXT, gone_at TEXT)",
          "CREATE TABLE IF NOT EXISTS dthpay_off (inn INTEGER PRIMARY KEY, who TEXT, at TEXT NOT NULL)")
COLS = ("id", "inn", "n", "stmt", "kind", "key", "name", "doa", "dod", "amt", "lines", "ans", "of", "who", "ans_at")
_kept = {}


def ensure(c):
    for s in SCHEMA:
        c.execute(s)


def all_(c, where=""):
    if not J.has(c, "dthpay_ask"):
        return []
    return [dict(zip(COLS, r)) for r in c.execute("SELECT %s FROM dthpay_ask WHERE gone_at IS NULL%s ORDER BY id" % (", ".join(COLS), where))]


# ------------------------------------------------------------------------------------------------------------ the rule
def doubt(r, xs_share, parts=()):
    """Why this line is asked: 'find', 'amt', 'name'; '' when it is not."""
    x = r["x"]
    if r["how"] in ("nil", "not", "said"):                                 # no rupees, or a person has said it
        return ""
    if r["how"] != "sure" or not x:
        return "find"
    if x["xl"]:                                                            # paid already in the Excel: nothing changes
        return ""
    if X.alike(X.fold(r["name"]), x["fold"]) < LIKE:
        return "name"
    if not r.get("why"):
        d = x["doa"] if x["doa"] and not x.get("in") else x.get("first") or ""
        if d and r["doa"] and X.far(d, r["doa"]) > 3:
            return "name"
    if not r.get("also") and x["key"] not in parts and not X.same_amt(x, r["amt"], xs_share):
        return "amt"
    return ""


def plan(c, i, hold=()):
    """What the system would write for this file, or None when it does not confirm it."""
    d = X.load(c, i)
    if not d or d["stmt"] or d["state"] != "ok" or d["scheme"] not in P.SCHEMES or not d["month"]:
        return None
    if c.execute("SELECT 1 FROM dthpay_off WHERE inn=?", (i,)).fetchone() or X.twin(c, d):
        return None
    M, _, adds, _, sig = X.stand(c, d)
    if not adds or not M:
        return None
    sh, parts = X.share(d["month"]), set(r["x"]["key"] for r in M if r["x"] and r.get("why") == "part")           # one stay in two lines: together the register's rupees
    return d, [(r, ("name" if (i, r["n"]) in hold and r["x"] else "") or doubt(r, sh, parts)) for r in M], sig


def write(c, d, Q):
    import lab_dthpdf as F                                                 # noqa: PLC0415
    on, i = F.after(d["month"]), d["id"]
    st = c.execute("INSERT INTO dthpay_stmt (scheme, paid_on, total, note, who, at, closed_at, closed_by) VALUES (?,?,?,?,?,?,?,?)", (d["scheme"], on, d["total"], "read from the PDF, confirmed by the system", WHO, J.stamp(), J.stamp(), WHO)).lastrowid
    n = 0
    for r, w in Q:
        if r["how"] == "nil":
            continue
        if w:
            ln = P.put_line(c, WHO, {"name": r["name"][:60]}, "paid", on, r["amt"], st, WAITS)
            c.execute("INSERT INTO dthpay_ask (inn, n, stmt, kind, key, name, doa, dod, amt, lines, at) VALUES (?,?,?,?,?,?,?,?,?,?,?)", (
                i, r["n"], st, w, K.code([r["x"]] + list(r.get("also") or ())) if r["x"] else "", r["name"][:80], r["doa"], r["dod"], r["amt"], json.dumps([ln]), J.stamp()))
            continue
        G = [r["x"]] + list(r.get("also") or ()) if r["x"] else []
        ls = put(c, WHO, G, r, on, st)
        n += len(G)
        if not G or not r["x"]["xl"]:                                        # settled: the rupees are ours, or Labmate's bills; not a difference to be asked again on that page
            c.execute("UPDATE dthpay_line SET decided='ok' WHERE id IN (%s)" % ",".join("?" * len(ls)), ls)
    c.execute("INSERT INTO dthpay_file (stmt, mime, data, who, at) SELECT ?, 'application/pdf', data, who, at FROM dthpay_in WHERE id=?", (st, i))
    c.execute("UPDATE dthpay_in SET stmt=? WHERE id=?", (st, i))
    P.log(c, WHO, "confirmed by the system: %d cases, %d asked" % (n, sum(1 for _, w in Q if w)), "", st)
    return st


def put(c, u, G, r, on, st):
    """The payment of one line of the statement: its case, or the two of one stay; without a case, the name alone."""
    if not G:
        return [P.put_line(c, u, {"name": r["name"][:60]}, "paid", on, r["amt"], st, "not with us")]
    return [P.put_line(c, u, x, "paid", on, x["ours"], st, "") for x in G[1:]] + [P.put_line(c, u, G[0], "paid", on, round(r["amt"] - sum(x["ours"] or 0 for x in G[1:]), 2), st, "")]


def sweep(c, hold=()):
    """Confirms every statement that is ready. Counted before the book is locked, and counted again if something moved meanwhile. [(file, statement)]."""
    import lab_dthpdf as F                                                 # noqa: PLC0415
    P.ensure(c)
    F.ensure(c)
    X.ensure(c)
    ensure(c)
    c.commit()
    out = []
    with open(os.path.join(tempfile.gettempdir(), "nk_dthauto.lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        for (i,) in c.execute("SELECT id FROM dthpay_in WHERE gone_at IS NULL AND stmt IS NULL AND scheme IS NOT NULL AND month IS NOT NULL ORDER BY month, scheme, id").fetchall():
            for _ in range(3):
                s = K.signs(c)[1]
                q = plan(c, i, hold)
                c.rollback()
                if not q:
                    break
                c.execute("BEGIN IMMEDIATE")
                try:
                    if K.signs(c)[1] != s:
                        c.rollback()
                        continue
                    out.append((i, write(c, q[0], q[1])))
                    c.commit()
                    break
                except Exception:
                    c.rollback()
                    raise
    return out


def run():
    """Behind a page or after a reading. Never the reason those fail: what was not confirmed can still be confirmed by hand."""
    try:
        c = J.con()
        try:
            sweep(c)
        finally:
            c.close()
    except Exception as ex:                                                # noqa: BLE001
        print("lab_dthauto: not confirmed by the system: %s" % type(ex).__name__, file=sys.stderr)


def later():
    threading.Thread(target=run, daemon=True).start()


def undone(c, u, i):
    """The statement of this file was taken back: its questions go, and the system leaves it to him."""
    ensure(c)
    c.execute("UPDATE dthpay_ask SET gone_at=? WHERE inn=? AND gone_at IS NULL", (J.stamp(), i))
    c.execute("INSERT OR REPLACE INTO dthpay_off (inn, who, at) VALUES (?,?,?)", (i, u, J.stamp()))


# ------------------------------------------------------------------------------------------------------------ what is asked
def asks(c):
    """[(the line asked, the cases to offer [[case]] or [[case, case]])]. The offers are looked for again when the register or a payment changed."""
    A = all_(c, " AND ans IS NULL")
    if not A:
        return []
    s = K.signs(c)[1]
    if _kept.get("s") != s or _kept.get("a") != [a["id"] for a in A]:
        xs = X.pool(c)
        by, busy = dict((x["key"], x) for x in xs), set(k for a in A for k in (a["key"] or "").split("+") if k)
        out = {}
        for a in A:
            own = X.picked(a["key"], by, set()) if a["key"] else []
            if own:
                out[a["id"]] = [own]
                continue
            f = X.fold(a["name"])
            sh = [(X.alike(f, t["fold"]), t) for t in xs.sheet if a["doa"] and X.far(t["a"], a["doa"]) <= 10]
            sh = [q for q in sh if q[0] >= .8]
            Z = X.offers({"name": a["name"], "doa": a["doa"] or "", "amt": a["amt"]}, max(sh, key=lambda q: q[0])[1] if sh else None, xs, busy)
            out[a["id"]] = Z
        _kept.update(s=s, a=[a["id"] for a in A], o=out)
    return [(a, _kept["o"].get(a["id"], [])) for a in A]


def waiting(c):
    """The cases still owed that an unanswered line may be."""
    return set(k for a in all_(c, " AND ans IS NULL") for k in (a["key"] or "").split("+") if k)


def broken(c):
    """The files read, of a known kind and month, not confirmed by the system: [(id, kind, month, why)], why: 'sum', 'twin' or 'off'."""
    ensure(c)
    out = []
    for i, k, m in c.execute("SELECT i.id, i.scheme, i.month FROM dthpay_in i JOIN dthpay_read r ON r.inn=i.id WHERE i.gone_at IS NULL AND i.stmt IS NULL AND i.scheme IS NOT NULL AND i.month IS NOT NULL AND r.state='ok' ORDER BY i.month, i.scheme"):
        d = X.load(c, i)
        s = round(sum(r["amt"] or 0 for r in d["rows"]), 2)
        out.append((i, k, m, "off" if c.execute("SELECT 1 FROM dthpay_off WHERE inn=?", (i,)).fetchone() else "twin" if X.twin(c, d) else "sum" if d["total"] is None or abs(s - d["total"]) > 1 else "off" if k not in P.SCHEMES else "soon"))
    return out


# ------------------------------------------------------------------------------------------------------------ the list
def where(c):
    return dict((r[0], r[1:]) for r in c.execute("SELECT id, scheme, month FROM dthpay_in"))


def section(c, u, T):
    ensure(c)
    can, en = P.may_enter(u), P.eng(u)
    A, bad, W = asks(c), [b for b in broken(c) if b[3] != "soon"], where(c)
    done = all_(c, " AND ans IS NOT NULL")
    n = c.execute("SELECT COUNT(*) FROM dthpay_stmt WHERE gone_at IS NULL AND closed_by=?", (WHO,)).fetchone()[0]
    if not (A or bad or done or n):
        return ""
    btn = lambda a, cl, w, k="": "<button class='b%s' data-ask=%d data-a=%s%s>%s</button>" % (cl, a["id"], k and "yes" or w[0], " data-key='%s'" % esc(k) if k else "", w[1])           # noqa: E731
    h = "<section id=asks><h2>%s</h2>" % (T("ये %d लाइनें बताएँ", "Only these %d need an answer" if len(A) != 1 else "Only %d needs an answer") % len(A) if A else T("कुछ बताना नहीं है", "Nothing needs an answer"))
    if n:
        h += "<div class=sm>%s</div>" % (T("%d statement system ने खुद पक्के किए: जहाँ नाम, तारीख़ और रक़म मिले। नीचे की लाइनें जवाब तक paid नहीं हैं।", "The system confirmed %d statements by itself, where name, date and amount agree. The lines below are not marked paid until you answer.") % n)
    for i, k, m, why in bad:
        h += "<div class='kd' style='grid-template-columns:minmax(0,1fr);background:#FFF9EE'><div><b>%s · %s</b>: %s</div><div class=f><a class=b href='%s/in/see?id=%d'>%s</a></div></div>" % (
            P.SCHEMES.get(k, "Ayushman + TPA"), P.mn(m), {"sum": T("लाइनों का जोड़ छपे कुल से नहीं मिलता।", "its lines do not add up to the printed total."), "twin": T("इस महीने का statement पहले से पक्का है।", "this month's statement is confirmed already.")}.get(
                why, T("वापस लिया गया: हाथ से पक्का करें।", "taken back: it waits for a confirm by hand.")), P.BASE, i, T("देखें", "See it"))
    for a, Z in A:
        k, m = W.get(a["inn"], ("", ""))
        q = {"amt": T("DTH की रक़म हमारी रक़म से अलग है। Paid मानें?", "DTH paid another amount than ours. Count it as paid?"), "name": T("नाम या तारीख़ अलग लिखी है। क्या यही मरीज़ है?", "The name or the day is written differently. Is it the same patient?")}.get(
            a["kind"], T("ये कौन-सा केस है?", "Which case of ours is it?") if Z else T("मिलता-जुलता कोई केस नहीं मिला। IPD पता हो तो लिखें।", "No case like it was found. Type the IPD number if you know it."))
        days = P.dm(a["doa"]) if a["doa"] else "—"
        h += ("<div class='kd ask' style='grid-template-columns:minmax(0,1fr);background:#FFF9EE'><div class=t><span>%s</span><span>₹ %s</span></div><div class=sm>%s</div><div><b>%s</b></div>" % (
            esc(a["name"]), P.inr(a["amt"]), T("DTH के statement में: %s %s, भर्ती %s", "On DTH's statement: %s %s, admitted %s") % (P.SCHEMES.get(k, ""), P.mn(m), days), q))
        for G in Z:
            x = G[0]
            d = x["doa"] if x["doa"] and not x.get("in") else x.get("first") or x["doa"]
            h += "<div class=f style='align-items:center'><span style='flex:1 1 240px'>%s: <b>%s</b> · IPD %s · %s · ₹ %s</span>%s</div>" % (
                T("हमारा केस", "Ours"), esc(" + ".join(y["name"] for y in G)), esc(x["ipd"] or "—"), P.dm(d) if d else P.mn(x["month"]) if x["month"] else "—", " + ".join(P.inr(y["ours"]) for y in G),
                btn(a, " g", ("yes", T("हाँ, paid", "Yes, paid") if a["kind"] == "amt" else T("यही मरीज़ है, paid", "Same patient, paid")), K.code(G)) if can else "")
        if can:
            if a["kind"] == "find":
                h += "<div class=f><label>IPD<input data-ipd=%d class=m inputmode=numeric autocomplete=off style='width:120px'></label><button class=b data-ask=%d data-a=ipd>%s</button>%s</div>" % (a["id"], a["id"], T("इस IPD का है", "It is this IPD"), btn(a, "", ("no", T("हमारे पास नहीं", "Not with us"))))
            else:
                h += "<div class=f>%s</div>" % btn(a, "", ("no", T("नहीं, बाकी रखें", "No, keep it unpaid")))
        h += "</div>"
    if done:
        w = {"no": T("paid नहीं किया", "not marked paid"), "yes": T("paid", "paid"), "ipd": T("paid", "paid")}
        h += "<details><summary style='cursor:pointer;min-height:36px'>%s</summary>%s</details>" % (T("जवाब दिए: %d", "Answered: %d") % len(done), "".join(
            "<div class=f style='align-items:center'><span style='flex:1 1 240px'><b>%s</b> · %s %s · ₹ %s · %s · %s, %s</span>%s</div>" % (
                esc(a["name"]), P.SCHEMES.get(W.get(a["inn"], ("",))[0], ""), P.mn(W.get(a["inn"], ("", ""))[1]), P.inr(a["amt"]), w.get(a["ans"], ""), esc(LS.who_name(a["who"])), P.dm(a["ans_at"]), btn(a, "", ("back", T("बदलें", "Change"))) if can else "") for a in done[::-1]))
    return h + "</section>" + (JS if can else "")


JS = r"""<script>document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('button[data-ask]');if(!b)return;var i=+b.getAttribute('data-ask'),p=document.querySelector('[data-ipd="'+i+'"]');b.disabled=true;say(SV);
try{sessionStorage.setItem('askY',String(window.scrollY))}catch(x){}
fetch('%s/ask/do',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({a:b.getAttribute('data-a'),id:i,key:b.getAttribute('data-key')||'',ipd:p?p.value:''})}).then(function(r){return r.json()}).then(function(j){if(!j.ok){b.disabled=false;say(j.error||NO,'bad');return}location.reload()}).catch(function(){b.disabled=false;say(NC,'bad')})});
try{var ay=sessionStorage.getItem('askY');if(ay!==null){sessionStorage.removeItem('askY');window.scrollTo(0,+ay)}}catch(x){}</script>""" % P.BASE


# ------------------------------------------------------------------------------------------------------------ the answer
def act(c, u, j, xs):
    a = next((q for q in all_(c) if q["id"] == j.get("id")), None)
    if not a or type(j.get("id")) is not int:
        raise No("ये लाइन अब यहाँ नहीं है। पेज फिर से खोलें।", "This line is not here any more. Please open the page again.")
    v, st = j.get("a"), a["stmt"]
    on = c.execute("SELECT paid_on FROM dthpay_stmt WHERE id=? AND gone_at IS NULL", (st,)).fetchone()
    old = [r for r in P.lines(c, " AND stmt=?", (st,)) if r["id"] in json.loads(a["lines"] or "[]")]
    if not on or not old:
        raise No("ये statement बदल चुका है। पेज फिर से खोलें।", "This statement has changed. Please open the page again.")
    G = []
    if v == "back":
        if not a["ans"]:
            raise No("इसका जवाब अभी नहीं दिया गया।", "This is not answered yet.")
        P.drop_lines(c, u, old, "answer taken back")
        ls = [P.put_line(c, WHO, {"name": (a["name"] or "")[:60]}, "paid", on[0], a["amt"], st, WAITS)]
        c.execute("UPDATE dthpay_ask SET ans=NULL, of=NULL, who=NULL, ans_at=NULL, lines=? WHERE id=?", (json.dumps(ls), a["id"]))
        P.log(c, u, "answer taken back", "%s %s" % (a["ans"], a["of"] or ""), st, ls[0])
        keep(c, a, "")
        return {"ok": True}
    if a["ans"]:
        raise No("इसका जवाब लिखा जा चुका है। पहले “बदलें” दबाएँ।", "This is answered already. Tap Change first.")
    if v in ("yes", "ipd"):
        if v == "ipd":
            G = [K.by_ipd(c, {"a": a["doa"] or ""}, j.get("ipd"))]
        else:
            by, k = dict((x["key"], x) for x in xs), str(j.get("key") or "")
            if k not in [K.code(z) for q, Z in asks(c) if q["id"] == a["id"] for z in Z]:
                raise No("ये केस नहीं मिला। पेज फिर से खोलें।", "This case was not found. Please open the page again.")
            G = X.picked(k, by, set())
        pd = P.paid(c)
        if not G or any(x["key"] in pd for x in G):
            raise No("इस केस का पैसा आ चुका है। पेज फिर से खोलें।", "This case is paid already. Please open the page again.")
    elif v != "no":
        raise No("ये नहीं हो सका।", "Not saved.")
    P.drop_lines(c, u, old, "answered")
    ls = put(c, u, G, a, on[0], st)
    c.execute("UPDATE dthpay_line SET decided='ok' WHERE id IN (%s)" % ",".join("?" * len(ls)), ls)       # said here: not asked again under Differences
    c.execute("UPDATE dthpay_ask SET ans=?, of=?, who=?, ans_at=?, lines=? WHERE id=?", (v, K.code(G) if G else "", u, J.stamp(), json.dumps(ls), a["id"]))
    keep(c, a, K.code(G) if G else "none")
    return {"ok": True}


def keep(c, a, k):
    """The answer is also the line's own on its statement: should the statement be taken back, it is not asked again."""
    r = c.execute("SELECT picks FROM dthpay_read WHERE inn=?", (a["inn"],)).fetchone()
    p = json.loads((r and r[0]) or "{}")
    p.pop(str(a["n"]), None)
    if k:
        p[str(a["n"])] = k
    c.execute("UPDATE dthpay_read SET picks=? WHERE inn=?", (json.dumps(p), a["inn"]))


def do():
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    en = P.eng(u) if u else True
    if not isinstance(j, dict):
        return jsonify(ok=False, error="JSON only"), 415
    if not P.may_enter(u):
        return jsonify(ok=False, error="You can see this, not change it." if en else "ये आपके लिए नहीं है।"), 403
    c = J.con()
    try:
        P.ensure(c)
        X.ensure(c)
        ensure(c)
        asks(c)                                                            # counted before the book is locked
        xs = X.pool(c)
        c.commit()
        c.execute("BEGIN IMMEDIATE")
        r = act(c, u, j, xs)
        c.commit()
        return jsonify(r)
    except No as ex:
        c.rollback()
        return jsonify(ok=False, error=ex.args[1 if en else 0]), 400
    finally:
        c.close()


def attach(bp):
    """Called by lab_dthsum.py."""
    X.LATER, X.UNDONE = later, undone
    LS.LOGIN_NAMES.setdefault(WHO, "System")
    bp.add_url_rule(P.BASE + "/ask/do", "s1775_do", do, methods=["POST"])
