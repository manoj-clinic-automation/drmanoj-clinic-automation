#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1802.py <live lab_collect.py> <to> -- anchored edits: the DTH paid entry (OPD, IPD paid) has the receipt number and the amount."""
import hashlib
import sys

b = open(sys.argv[1], "rb").read()
assert hashlib.md5(b).hexdigest()[:8] == "2f8dff00", "not at its pin"
t = b.decode("utf-8")


def one(a, z):
    global t
    assert t.count(a) == 1, (t.count(a), a[:80])
    t = t.replace(a, z)


one("""    for s in SCHEMA:
        c.execute(s)
    c.commit()
    return c
""", """    for s in SCHEMA:
        c.execute(s)
    if "amt" not in J.cols(c, "lab_collect"):                              # S1802: what a DTH cash patient paid at DTH, by its receipt
        try:
            c.execute("ALTER TABLE lab_collect ADD COLUMN amt REAL")
        except Exception:                                                  # noqa: BLE001 (another worker added it)
            pass
    c.commit()
    return c


def dth_paid_words(c, r):
    \"\"\"S1802: ' · R-2096 · ₹600' of a DTH cash entry, what there is of it.\"\"\"
    x = c.execute("SELECT amt FROM lab_collect WHERE id=?", (r["id"],)).fetchone() if "amt" in J.cols(c, "lab_collect") else None
    return ((" · R-%s" % r["receipt_no"]) if r["receipt_no"] else "") + ((" · %s" % J.inr(x[0])) if x and x[0] else "")


def receipt_used(c, rc, kind, ipd, day):
    \"\"\"S1802: another DTH entry of the last 60 days with this receipt number (the same IPD's own second sample is not one).\"\"\"
    d60 = (dt.date.fromisoformat(day) - dt.timedelta(days=60)).isoformat()
    for d, i, s in c.execute("SELECT day, ipd_no, slip_no FROM lab_collect WHERE receipt_no=? AND state<>'cancelled' AND day>=? AND kind IN ('dth_opd','dth_ipd')", (rc, d60)):
        if not (kind == "dth_ipd" and i == ipd):
            return "रसीद %s पहले से %s (%s) पर लिखी है।" % (rc, ("IPD %s" % i) if i else "स्लिप %s" % s, J.dm(d))
    return None
""")
one("""    num = ("IPD %s" % r["ipd_no"]) if r["ipd_no"] else ("Slip %s%s" % (r["slip_no"] or "", (" · R-%s" % r["receipt_no"])
                                                                       if r["receipt_no"] else ""))
""", """    num = (("IPD %s" % r["ipd_no"]) if r["ipd_no"] else "Slip %s" % (r["slip_no"] or "")) + dth_paid_words(c, r)
""")
one("""            form = ("<section><div class='cd'>%s%s<label""", """            amt = ("<div><div class='lbl'>Amount ₹ <span class='hint'>रसीद में लिखी रकम</span></div><input class='in' id='da' inputmode='numeric' maxlength='6' "
                   "style='width:100%'></div>") if kind in ("dth_opd", "dth_ipd") and (request.args.get("t") or "opd") in DTH_T else ""      # S1802
            if kind == "dth_ipd":
                f = ("<div><div class='lbl'>IPD no.</div><input class='in' id='di' inputmode='numeric' style='width:100%'></div><div><div class='lbl'>Receipt no. "
                     "(R-)</div><input class='in' id='dr' inputmode='numeric' style='width:100%'></div>")
            f += amt
            form = ("<section><div class='cd'>%s%s<label""")
one("receipt:cv('dr'),ipd:cv('di'),urgent:", "receipt:cv('dr'),ipd:cv('di'),amt:cv('da'),urgent:")
one("""            slip = ipd = rc = None
            if kind == "dth_opd":
""", """            slip = ipd = rc = amt = None
            asks = []                                                      # S1802: everything to ask, in one line
            if kind in ("dth_opd", "dth_ipd"):
                v = re.sub(r"[,\\s₹]", "", str(j.get("amt") or ""))
                if v and not (re.fullmatch(r"\\d{1,6}", v) and int(v) > 0):
                    return _bad("रकम सही नहीं — सिर्फ़ नंबर लिखें")
                amt = int(v) if v else None
            if kind == "dth_opd":
""")
one("""                w = slip_taken(c, slip, t)
                if w:
                    return _bad(w)
            else:
""", """                w = slip_taken(c, slip, t)
                if w:
                    return _bad(w)
            else:
                if kind == "dth_ipd":
                    rc = J.norm_num(j.get("receipt")) or None
                    if rc and not re.fullmatch(r"\\d{1,7}", rc):
                        return _bad("रसीद नं. सही नहीं")
""")
one("""                             (kind, ipd, t)).fetchone() and not j.get("confirm"):
                    return jsonify({"ok": False, "warn": "IPD %s का एक सैंपल अभी यहीं / रास्ते में है — दूसरा है तो Save "
                                                         "दोबारा" % ipd})
                w = J.ipd_warning(c, ipd)
                if w and not j.get("confirm"):
                    return jsonify({"ok": False, "warn": w})
            c.execute("INSERT INTO lab_collect (kind, staff, place, day, slip_no, ipd_no, receipt_no, urgent, state, who, at)"
                      " VALUES (?,?,'DTH',?,?,?,?,?,'here',?,?)", (kind, u, t, slip, ipd, rc,
                                                                    1 if j.get("urgent") else 0, u, J.stamp()))
""", """                             (kind, ipd, t)).fetchone():
                    asks.append("IPD %s का एक सैंपल अभी यहीं / रास्ते में है — दूसरा है तो Save दोबारा" % ipd)
                w = J.ipd_warning(c, ipd)
                if w:
                    asks.append(w)
            if kind in ("dth_opd", "dth_ipd"):
                w = receipt_used(c, rc, kind, ipd, t) if rc else None
                if w:
                    asks.append(w)
                no = [x for x, y in (("रसीद नं.", rc), ("रकम", amt)) if not y]
                if no:
                    asks.append("%s नहीं लिखी। पैसा अभी नहीं मिला है तो Save दोबारा दबाएँ।" % " और ".join(no))
            if asks and not j.get("confirm"):
                return jsonify({"ok": False, "warn": " ".join(asks)})
            c.execute("INSERT INTO lab_collect (kind, staff, place, day, slip_no, ipd_no, receipt_no, urgent, state, who, at, amt)"
                      " VALUES (?,?,'DTH',?,?,?,?,?,'here',?,?,?)", (kind, u, t, slip, ipd, rc,
                                                                      1 if j.get("urgent") else 0, u, J.stamp(), amt))
""")
open(sys.argv[2], "wb").write(t.encode("utf-8"))
