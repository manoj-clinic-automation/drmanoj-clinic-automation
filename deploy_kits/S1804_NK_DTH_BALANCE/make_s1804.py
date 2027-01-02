#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1804.py <live lab_collect.py> <to> -- anchored edits: balance and discount on the DTH paid entry, and the balance received later."""
import hashlib
import sys

b = open(sys.argv[1], "rb").read()
assert hashlib.md5(b).hexdigest()[:8] == "bdcbecca", "not at its pin"
t = b.decode("utf-8")


def one(a, z):
    global t
    assert t.count(a) == 1, (t.count(a), a[:80])
    t = t.replace(a, z)


one("""        except Exception:                                                  # noqa: BLE001 (another worker added it)
            pass
    c.commit()
    return c
""", """        except Exception:                                                  # noqa: BLE001 (another worker added it)
            pass
    for k in ("dbal", "ddisc"):                                            # S1804: what a DTH cash patient still owes, and was let off
        if k not in J.cols(c, "lab_collect"):
            try:
                c.execute("ALTER TABLE lab_collect ADD COLUMN %s REAL" % k)
            except Exception:                                              # noqa: BLE001 (another worker added it)
                pass
    c.execute("CREATE TABLE IF NOT EXISTS lab_dth_rcv (id INTEGER PRIMARY KEY AUTOINCREMENT, cid INTEGER NOT NULL, receipt_no TEXT, amt REAL NOT NULL DEFAULT 0, disc REAL NOT NULL DEFAULT 0,"
              " who TEXT, at TEXT NOT NULL, gone_at TEXT, gone_by TEXT)")
    c.commit()
    return c


def rupees(v, what):
    \"\"\"S1804: a typed amount in whole rupees; None when empty or 0.\"\"\"
    v = re.sub(r"[,\\s₹]", "", str(v or ""))
    if v and not re.fullmatch(r"\\d{1,6}", v):
        raise ValueError("%s सही नहीं — सिर्फ़ नंबर लिखें" % what)
    return int(v or 0) or None


def dth_rcv(c, rid):
    return c.execute("SELECT id, receipt_no, amt, disc, who, at FROM lab_dth_rcv WHERE cid=? AND gone_at IS NULL ORDER BY id", (rid,)).fetchall()


def dth_left(c, rid):
    \"\"\"S1804: what is still due of a DTH cash entry.\"\"\"
    x = c.execute("SELECT dbal FROM lab_collect WHERE id=?", (rid,)).fetchone()
    return max(0, round(((x[0] if x else 0) or 0) - sum((r[2] or 0) + (r[3] or 0) for r in dth_rcv(c, rid)), 2))


def dth_balances(c, its, u):
    \"\"\"S1804: the DTH cash patients with a balance, oldest first, each with the boxes to take it; what was taken today stays below, to be undone.\"\"\"
    out, n, total = "", 0, 0
    for r in rows(c, "kind IN ('dth_opd','dth_ipd') AND state<>'cancelled' AND COALESCE(dbal,0)>0"):
        left = dth_left(c, r["id"])
        got = [x for x in dth_rcv(c, r["id"]) if x[5][:10] == J.today()]
        if not left and not got:
            continue
        i, nm = r["id"], (item_of(its, r) or {}).get("name") or ""
        h = "<div class='ln'><b>%s%s</b></div><div class='sm2 mu'>%s · %s</div>" % (
            esc(("IPD %s" % r["ipd_no"]) if r["ipd_no"] else "Slip %s" % (r["slip_no"] or "")), (" · " + esc(nm)) if nm else "", esc(J.dm(r["day"])), "बाकी %s" % J.inr(left) if left else "बाकी पूरा")
        if left:
            n, total = n + 1, total + left
            h = ("<div class='row'><div class='f1'>%s</div><button class='bt2' onclick=\\"cshow('rb%d',1)\\">पैसा मिला</button></div><div id='rb%d' style='display:none'><div class='pay'><div><div class='lbl'>Receipt no.</div>"
                 "<input class='in' id='rr%d' inputmode='numeric'></div><div><div class='lbl'>Amount ₹</div><input class='in' id='ra%d' inputmode='numeric' maxlength='6' value='%d'></div><div><div class='lbl'>Discount ₹</div>"
                 "<input class='in' id='rd%d' inputmode='numeric' maxlength='6'></div></div>%s<button class='big dark' onclick=\\"cpost({a:'dth_rcv',id:%d,receipt:cv('rr%d'),amt:cv('ra%d'),disc:cv('rd%d'),wid:'r%d'},this)\\">Save</button></div>") % (
                     h, i, i, i, i, left, i, errbox("r%d" % i), i, i, i, i, i)
        for x in got:
            h += "<div class='row'><div class='f1 sm2'>✓ आज मिला%s%s%s</div>%s</div>" % (
                (" · R-%s" % esc(x[1])) if x[1] else "", (" · %s" % J.inr(x[2])) if x[2] else "", (" · Discount %s" % J.inr(x[3])) if x[3] else "",
                "<button class='x' onclick=\\"arm(this,function(){cpost({a:'dth_rcv_x',id:%d})})\\">हटाएँ</button>" % x[0] if x[4] == u or is_owner(u) else "")
        out += "<div class='cd'>%s</div>" % h
    return "<section><h2>बाकी पैसा · %d%s</h2>%s</section>" % (n, (" · %s" % J.inr(total)) if total else "", out) if out else ""
""")
one("""    x = c.execute("SELECT amt FROM lab_collect WHERE id=?", (r["id"],)).fetchone() if "amt" in J.cols(c, "lab_collect") else None
    return ((" · R-%s" % r["receipt_no"]) if r["receipt_no"] else "") + ((" · %s" % J.inr(x[0])) if x and x[0] else "")
""", """    x = c.execute("SELECT amt, dbal, ddisc FROM lab_collect WHERE id=?", (r["id"],)).fetchone() or (None, None, None)
    left = dth_left(c, r["id"]) if x[1] else 0
    return "".join(((" · R-%s" % r["receipt_no"]) if r["receipt_no"] else "", (" · %s" % J.inr(x[0])) if x[0] else "", (" · Balance %s" % J.inr(left)) if left else " · Balance मिला" if x[1] else "",
                    (" · Discount %s" % J.inr(x[2])) if x[2] else ""))
""")
one("""            return "रसीद %s पहले से %s (%s) पर लिखी है।" % (rc, ("IPD %s" % i) if i else "स्लिप %s" % s, J.dm(d))
    return None
""", """            return "रसीद %s पहले से %s (%s) पर लिखी है।" % (rc, ("IPD %s" % i) if i else "स्लिप %s" % s, J.dm(d))
    x = c.execute("SELECT at FROM lab_dth_rcv WHERE receipt_no=? AND gone_at IS NULL AND at>=?", (rc, d60)).fetchone()      # S1804
    return "रसीद %s पहले से एक बाकी पैसे पर लिखी है (%s)।" % (rc, J.dm(x[0][:10])) if x else None
""")
one("""            amt = ("<div><div class='lbl'>Amount ₹ <span class='hint'>रसीद में लिखी रकम</span></div><input class='in' id='da' inputmode='numeric' maxlength='6' "
                   "style='width:100%'></div>") if""", """            amt = ("<div class='pay'><div><div class='lbl'>Amount ₹</div><input class='in' id='da' inputmode='numeric' maxlength='6'></div><div><div class='lbl'>Balance ₹</div><input class='in' id='db' "
                   "inputmode='numeric' maxlength='6'></div><div><div class='lbl'>Discount ₹</div><input class='in' id='dx' inputmode='numeric' maxlength='6'></div></div><div class='sm2 mu'>Amount = रसीद की रकम। "
                   "Balance और Discount सिर्फ़ हो तो लिखें।</div>") if""")
one("amt:cv('da'),urgent:", "amt:cv('da'),bal:cv('db'),disc:cv('dx'),urgent:")
one("""            body = form + batch + "<section>""", """            if kind in ("dth_opd", "dth_ipd"):
                batch += dth_balances(c, its, u)                           # S1804
            body = form + batch + "<section>""")
one("            slip = ipd = rc = amt = None\n", "            slip = ipd = rc = amt = bal = disc = None\n")
one("""                amt = int(v) if v else None
""", """                amt = int(v) if v else None
                try:
                    bal, disc = rupees(j.get("bal"), "Balance"), rupees(j.get("disc"), "Discount")      # S1804
                except ValueError as ex:
                    return _bad(str(ex))
""")
one("""                no = [x for x, y in (("रसीद नं.", rc), ("रकम", amt)) if not y]
                if no:
                    asks.append("%s नहीं लिखी। पैसा अभी नहीं मिला है तो Save दोबारा दबाएँ।" % " और ".join(no))
""", """                no = [x for x, y in (("रसीद नं.", rc), ("रकम", amt)) if not y]
                if no and (amt or rc or not (bal or disc)):                # S1804: all of it still due, or let off: no receipt yet
                    asks.append("%s नहीं लिखी। पैसा बाकी है तो Balance में लिखें; नहीं तो Save दोबारा दबाएँ।" % " और ".join(no))
""")
one("""receipt_no, urgent, state, who, at, amt)"
                      " VALUES (?,?,'DTH',?,?,?,?,?,'here',?,?,?)",""", """receipt_no, urgent, state, who, at, amt, dbal, ddisc)"
                      " VALUES (?,?,'DTH',?,?,?,?,?,'here',?,?,?,?,?)",""")
one("else 0, u, J.stamp(), amt))", "else 0, u, J.stamp(), amt, bal, disc))")
one("""        if a == "dth_send":
""", """        if a in ("dth_rcv", "dth_rcv_x"):                                  # S1804: a balance received, or that taken back the same day
            if not may_dth(u):
                return _bad("ये आपके लिए नहीं", 403)
            if a == "dth_rcv_x":
                x = c.execute("SELECT who, at FROM lab_dth_rcv WHERE id=? AND gone_at IS NULL", (J.as_int(j.get("id")) or 0,)).fetchone()
                if not x or x[1][:10] != J.today() or not (x[0] == u or is_owner(u)):
                    return _bad("ये अब हटाया नहीं जा सकता")
                c.execute("UPDATE lab_dth_rcv SET gone_at=?, gone_by=? WHERE id=?", (J.stamp(), u, J.as_int(j.get("id"))))
                c.commit()
                return jsonify({"ok": True})
            c.execute("BEGIN IMMEDIATE")                                   # two taps at once: the second sees the first
            r = one(c, J.as_int(j.get("id")))
            left = dth_left(c, r["id"]) if r and r["state"] != "cancelled" and r["kind"] in ("dth_opd", "dth_ipd") else 0
            if not left:
                return _bad("इसका पैसा बाकी नहीं है। पेज दोबारा खोलें।")
            try:
                amt, disc = rupees(j.get("amt"), "Amount") or 0, rupees(j.get("disc"), "Discount") or 0
            except ValueError as ex:
                return _bad(str(ex))
            rc = J.norm_num(j.get("receipt")) or None
            if rc and not re.fullmatch(r"\\d{1,7}", rc):
                return _bad("रसीद नं. सही नहीं")
            if not amt + disc:
                return _bad("Amount या Discount लिखें")
            if amt + disc > left:
                return _bad("बाकी सिर्फ़ %s है" % J.inr(left))
            asks = [x for x in (receipt_used(c, rc, "", None, J.today()) if rc else None, "रसीद नं. नहीं लिखी। सही है तो Save दोबारा।" if amt and not rc else None) if x]
            if asks and not j.get("confirm"):
                return jsonify({"ok": False, "warn": " ".join(asks)})
            c.execute("INSERT INTO lab_dth_rcv (cid, receipt_no, amt, disc, who, at) VALUES (?,?,?,?,?,?)", (r["id"], rc, amt, disc, u, J.stamp()))
            c.commit()
            return jsonify({"ok": True})
        if a == "dth_send":
""")
open(sys.argv[2], "wb").write(t.encode("utf-8"))
