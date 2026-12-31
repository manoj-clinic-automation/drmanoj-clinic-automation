#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_dthsum.py -- S1773_NK_DTH_ONEVIEW (NK Pathology, session 829, 31-Dec-2026; his 16:05: "this page should also be displaying that single source of data"; his 18:08 "Yes" to: a summary on top,
matched cases out of "to check", one button for the cases found paid on DTH's older statements). WHERE EVERY UNPAID CASE STANDS, on top of /finance/lab/dthpay.

  held(c)   {case: where DTH has paid it, not confirmed yet}: matched in a statement that waits for its confirm, or found on one of the older statements (table dthpay_seen)
  POST /finance/lab/dthpay/sum/do    {"a": "old", "sig"}: those of the older statements are paid, in one tap; {"a": "back"}: taken back, by him alone
  GET  /finance/lab/dthpay/sum/book  the older statements, one PDF

dthpay_seen (lab.db): case, the statement's month, its rupees, the page of the PDF. It is filled on the server, never from the repository, and pays nothing by itself: the tap writes an ordinary line of
lab_dthpay (no statement; the note says which month's), which Old cases can take back one by one. dthpay_book: the PDF itself, carried by the nightly encrypted copy."""
import hashlib
import os
import sys
import time

from flask import Response, jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_dthauto as A                                                    # noqa: E402
import lab_dthlook as K                                                    # noqa: E402
import lab_dthpay as P                                                     # noqa: E402
import lab_dthread as X                                                    # noqa: E402

J, LS, esc, No = P.J, P.LS, P.esc, P.No
KIT = "S1775_NK_DTH_AUTO"
SCHEMA = ("CREATE TABLE IF NOT EXISTS dthpay_seen (key TEXT PRIMARY KEY, month TEXT NOT NULL, amt REAL NOT NULL, page INTEGER, at TEXT NOT NULL, gone_at TEXT)",
          "CREATE TABLE IF NOT EXISTS dthpay_book (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, data BLOB NOT NULL, at TEXT NOT NULL)")
NOTE = "older statement "                                                  # how a line of this tap is known again
FROM = "2024-10"                                                           # DTH's statements reach the discharges from here on; before it, the register alone
YEAR = "2026-04"
_kept = {}


def ensure(c):
    for s in SCHEMA:
        c.execute(s)


def after(m):
    y, n = int(m[:4]), int(m[5:7])
    return "%04d-%02d" % ((y, n + 1) if n < 12 else (y + 1, 1))


def month_of(x):
    """The month a case is counted in: the register's own for the years before this one, else the discharge."""
    return (x["month"] if x["fy"] < "2026-27" and x["month"] else x["dod"] or x["doa"] or x["month"] or "")[:7]


def matched(c):
    """({case: (file, kind, month)} of the statements that wait for a confirm, [(file, still to answer, adds up)]). Kept while the statements, their answers and the register are the same, ten minutes at most."""
    s1 = K.signs(c)[1]
    if _kept.get("s1") != s1 or time.time() - _kept["t"] > 600:
        xs, out, st = X.pool(c), {}, []
        for (i,) in c.execute("SELECT id FROM dthpay_in WHERE gone_at IS NULL AND stmt IS NULL AND scheme IS NOT NULL AND month IS NOT NULL ORDER BY month, scheme").fetchall():
            d = X.load(c, i)
            if d["state"] != "ok":
                continue
            M, _, adds, ask, _ = X.stand(c, d, xs)
            st.append((i, ask, adds))
            for r in M:
                for x in [r["x"]] + list(r.get("also") or ()) if r["x"] else ():
                    out[x["key"]] = (i, d["scheme"], d["month"])
        _kept.update(s1=s1, t=time.time(), m=(out, st))
    return _kept["m"]


def seen(c):
    return dict((r[0], r) for r in c.execute("SELECT key, month, amt, page FROM dthpay_seen WHERE gone_at IS NULL"))


def held(c):
    """{case: {"t": 's' or 'o', "month", "id" or "page", "amt"}} for the cases still owed, which DTH has paid already by a statement in hand."""
    ensure(c)
    M, S, said, W = matched(c)[0], seen(c), P.said(c), A.waiting(c)
    out = {}
    for x in P.left(c):
        k = x["key"]
        if k in M:
            out[k] = {"t": "s", "id": M[k][0], "month": M[k][2]}
        elif k in W:                                                       # S1775: on a confirmed statement, its line asked
            out[k] = {"t": "q", "month": ""}
        elif k in S and k not in said:                                     # what someone has said by hand stands
            out[k] = {"t": "o", "month": S[k][1], "amt": S[k][2], "page": S[k][3]}
    return out


def word(h, T):
    """Where such a case stands, with the way to the paper."""
    if h["t"] == "q":
        return "<span class=bad>%s</span> <a href='%s#asks'>%s</a>" % (T("Statement में है, जवाब बाकी", "On a statement, waits for an answer"), P.BASE, T("जवाब दें", "Answer it"))
    if h["t"] == "s":
        return "<span class=ok>%s</span> <a href='%s/in/see?id=%d'>%s</a>" % (T("मिल गया, पक्का करना बाकी", "Matched, waits for the confirm"), P.BASE, h["id"], T("%s का statement देखें", "See the %s statement") % P.mn(h["month"]))
    return "<span class=ok>%s</span> <a href='%s/sum/book#page=%d' target=_blank rel=noopener>%s</a>" % (T("पुराने statement में मिला, पक्का करना बाकी", "On an older statement, waits for the confirm"), P.BASE, h["page"] or 1, T("%s का statement देखें", "See the %s statement") % P.mn(h["month"]))


def olds(c, H=None):
    """(the cases of the older statements that wait, their seal)."""
    H = held(c) if H is None else H
    L = [dict(x, h=H[x["key"]]) for x in P.left(c) if H.get(x["key"], {}).get("t") == "o"]
    L = sorted(L, key=lambda x: (x["h"]["month"], x["doa"] or "", x["key"]))
    return L, hashlib.sha256(repr([(x["key"], x["h"]["month"], x["h"]["amt"]) for x in L]).encode()).hexdigest()[:16]


def mine(c):
    return [r for r in P.lines(c, " AND stmt IS NULL AND state='paid'") if (r["note"] or "").startswith(NOTE)]


# ------------------------------------------------------------------------------------------------------------ the page's top
def summary(c, u, T):
    H, can, en = held(c), P.may_enter(u), P.eng(u)
    said, L = P.said(c), P.left(c)
    no = [x for x in L if said.get(x["key"], {}).get("state") == "unpaid"]                                 # looked for already, and not paid
    wait, true, ask_ = [x for x in L if H.get(x["key"], {}).get("t") in ("s", "o")], [x for x in L if x["key"] not in H], [x for x in L if H.get(x["key"], {}).get("t") == "q"]
    st = matched(c)[1]
    ready = sum(1 for _, ask, adds in st if adds and not ask)
    last = (c.execute("SELECT MAX(month) FROM dthpay_in WHERE gone_at IS NULL").fetchone() or [None])[0] or J.today()[:7]
    rs = lambda q: P.inr(sum(x["ours"] or 0 for x in q))                    # noqa: E731
    row = lambda w, q, b=0, cl="": "<tr%s><td>%s</td><td class=r>%s</td><td class=r>%s</td></tr>" % (cl, w if not b else "<b>%s</b>" % w, len(q) if not b else "<b>%d</b>" % len(q), rs(q) if not b else "<b>%s</b>" % rs(q))      # noqa: E731
    was = lambda a, z: [x for x in true if a <= month_of(x) < z]            # noqa: E731
    pre = lambda m: "%s" % P.mn("%04d-%02d" % ((int(m[:4]), int(m[5:]) - 1) if m[5:] != "01" else (int(m[:4]) - 1, 12)))                  # noqa: E731
    nxt = after(last)
    parts = [(T("%s से पहले के discharge", "Discharged before %s") % P.mn(FROM), was("", FROM)), (T("%s से %s", "Discharged %s to %s") % (P.mn(FROM), pre(YEAR)), was(FROM, YEAR)),
             (T("%s से %s", "Discharged %s to %s") % (P.mn(YEAR), P.mn(last)), was(YEAR, nxt)), (T("%s से आगे: DTH का statement अभी आना है", "From %s: DTH's statement is still to come") % P.mn(nxt), was(nxt, "9999"))]
    h = ("<style>.sm0{width:100%%;border-collapse:collapse}.sm0 td{padding:9px 10px;border-bottom:1px solid #DDE4E4}.sm0 td.r{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}.sm0 tr.i td:first-child{padding-left:26px}.sm0 tr:last-child td{border-bottom:0}</style>"
         "<section id=sum><h2>%s</h2><table class=sm0><thead><tr><td></td><td class=r>%s</td><td class=r>₹</td></tr></thead><tbody>") % (T("DTH पर क्या बाकी है", "What DTH still owes"), T("केस", "Cases"))
    h += (row(T("DTH दे चुका, आपके पक्का करने का इंतज़ार", "Paid by DTH's statements, waiting for your confirm") if can else T("", "Paid by DTH's statements, not confirmed yet"), wait, 1) if wait else "") + (
        row(T("DTH के statement में, नीचे जवाब बाकी", "On DTH's statements, waiting for an answer below"), ask_, 1) if ask_ else "") + row(T("सच में बाकी", "Truly left"), true, 1)
    h += "".join(row(w, q, 0, " class=i") for w, q in parts if q) + "</tbody></table>"
    if no:
        h += "<div class=sm>%s</div>" % T("इनमें %d केस देखे जा चुके हैं: पैसा नहीं आया।", "Of those left, checked by hand and not paid: %d.") % len(no)
    if st:
        h += "<div class=f><span>%s</span><a class=b href='#pdfs'>%s</a></div>" % (T("%d में से %d statement पक्के करने को तैयार", "%d statements in hand, %d ready to confirm") % (len(st), ready), T("Statements पर जाएँ", "Go to the statements"))
    O, sig = olds(c, H)
    book = c.execute("SELECT 1 FROM dthpay_book LIMIT 1").fetchone()
    if O:
        h += "</section><section id=olds><h2>%s</h2><div>%s</div>" % (T("पुराने statement में मिले: %d केस", "Found on DTH's older statements: %d cases") % len(O), T("DTH ने इनके ₹ %s दिए हैं। हमारे register में ये unpaid हैं।", "DTH paid ₹ %s for them. Our register has them as unpaid.") % P.inr(sum(x["h"]["amt"] for x in O)))
        if can:
            h += "<button class='b g big' data-sum=old data-sig=%s>%s</button>" % (sig, T("ये %d केस paid पक्के करें", "Confirm these %d as paid") % len(O))
        h += "<details><summary style='cursor:pointer;min-height:36px'>%s</summary><div class=w><table><thead><tr><th>IPD</th><th>Patient</th><th>%s</th><th>%s</th><th class=r>%s</th><th class=r>%s</th><th>Statement</th></tr></thead><tbody>%s</tbody></table></div></details>" % (
            T("सूची देखें", "See the list"), T("किस्म", "Kind"), T("भर्ती", "Admitted"), T("हमारा ₹", "Ours ₹"), T("DTH ने दिया ₹", "DTH paid ₹"), "".join(
                "<tr><td>%s</td><td><b>%s</b></td><td>%s</td><td class=nw>%s</td><td class=r>%s</td><td class='r%s'>%s</td><td class=nw>%s</td></tr>" % (
                    esc(x["ipd"] or "—"), esc(x["name"] or "—"), P.SCHEMES.get(x["scheme"], "—"), P.dm(x["doa"]) if x["doa"] else P.mn(x["month"]), P.inr(x["ours"]), "" if abs((x["ours"] or 0) - x["h"]["amt"]) <= 1 else " bad", P.inr(x["h"]["amt"]),
                    "<a href='%s/sum/book#page=%d' target=_blank rel=noopener>%s</a>" % (P.BASE, x["h"]["page"] or 1, P.mn(x["h"]["month"])) if book else P.mn(x["h"]["month"])) for x in O))
    B = mine(c)
    if B:
        h += "<div class=f><span class=ok>%s</span>%s</div>" % (T("पुराने statement के %d केस paid पक्के हो चुके", "%d cases of the older statements are confirmed as paid") % len(B), "<button class=b data-sum=back>%s</button>" % T("वापस लें", "Take it back") if LS.is_owner(u) else "")
    return h + "</section>" + asked(c, u, T) + (SCRIPT if can else "")


SCRIPT = r"""<script>document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('button[data-sum]');if(!b)return;b.disabled=true;say(SV);fetch('%s/sum/do',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({a:b.getAttribute('data-sum'),sig:b.getAttribute('data-sig')||''})}).then(function(r){return r.json()}).then(function(j){if(!j.ok){b.disabled=false;say(j.error||NO,'bad');return}location.reload()}).catch(function(){b.disabled=false;say(NC,'bad')})});</script>""" % P.BASE


def asked(c, u, T):
    try:
        return A.section(c, u, T)
    except Exception as ex:                                                # noqa: BLE001 -- never the reason the rest is not shown
        print("lab_dthsum: the lines to answer are left out: %s" % type(ex).__name__, file=sys.stderr)
        return "<section id=asks class=bad>%s</section>" % T("जवाब वाली लाइनें अभी नहीं दिख रहीं।", "The lines to answer cannot be shown now.")


def top(old):
    def f(c, u, T):
        try:
            h = summary(c, u, T)
        except Exception as ex:                                            # noqa: BLE001 -- never the reason the page does not open
            print("lab_dthsum: the summary is left out: %s" % type(ex).__name__, file=sys.stderr)
            h = "<section class=bad>%s</section>" % T("ऊपर का जोड़ अभी नहीं दिख रहा।", "The summary cannot be shown now.")
        return h + (old(c, u, T) if old else "")
    return f


# ------------------------------------------------------------------------------------------------------------ the tap
def act(c, u, j):
    ensure(c)
    if j.get("a") == "old":
        L, sig = olds(c)
        if not L or sig != j.get("sig"):
            raise No("बीच में कुछ बदल गया। पेज फिर से खोलकर देखें।", "Something changed meanwhile. Please open the page again and look once more.")
        for x in L:
            P.put_line(c, u, x, "paid", after(x["h"]["month"]), x["h"]["amt"], None, NOTE + x["h"]["month"])
        P.log(c, u, "older statements confirmed: %d" % len(L))
        return {"ok": True, "n": len(L)}
    if j.get("a") == "back":
        if not LS.is_owner(u):
            raise No("ये सिर्फ़ Dr Manoj कर सकते हैं।", "Only Dr Manoj can do this.")
        B = mine(c)
        P.drop_lines(c, u, B, "older statements taken back")
        return {"ok": True, "n": len(B)}
    raise No("ये नहीं हो सका।", "Not saved.")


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
        held(c)                                                            # counted before the book is locked: it may take seconds
        c.execute("BEGIN IMMEDIATE") if not c.in_transaction else None
        r = act(c, u, j)
        c.commit()
        return jsonify(r)
    except No as ex:
        c.rollback()
        return jsonify(ok=False, error=ex.args[1 if en else 0]), 400
    finally:
        c.close()


def book(c, u):
    ensure(c)
    r = c.execute("SELECT data FROM dthpay_book ORDER BY id DESC LIMIT 1").fetchone()
    if not r:
        return Response("", 404)
    return Response(bytes(r[0]), mimetype="application/pdf", headers={"Cache-Control": "private, no-store", "Content-Disposition": "inline; filename=older_statements.pdf", "X-Content-Type-Options": "nosniff"})


def attach(bp):
    """Called by lab_dthpdf.py, after its own part of the page's top."""
    P.TOP, P.HELD, P.HELDW = top(P.TOP), held, word
    A.attach(bp)
    bp.add_url_rule(P.BASE + "/sum/do", "s1773_do", do, methods=["POST"])
    bp.add_url_rule(P.BASE + "/sum/book", "s1773_book", P.frame(book))
