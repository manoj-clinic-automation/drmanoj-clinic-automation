#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1806.py <live folder> <to folder> -- anchored edits to lab_dthfix.py, lab_correct.py and lab_collect.py: the DTH paid patients' money against Labmate, the hospital's bill, paid to credit."""
import hashlib
import os
import sys

PIN = {"lab_correct.py": "f335a505", "lab_collect.py": "fc5179f0", "lab_dthfix.py": "bca8767e"}
T = {}
for n, p in PIN.items():
    b = open(os.path.join(sys.argv[1], n), "rb").read()
    assert hashlib.md5(b).hexdigest()[:8] == p, n + " not at its pin"
    T[n] = b.decode("utf-8")


def one(n, a, z):
    assert T[n].count(a) == 1, (n, T[n].count(a), a[:80])
    T[n] = T[n].replace(a, z)


F = "lab_dthfix.py"
one(F, """Nothing here imports a page module""", """S1806, a DTH cash patient's money (his "balance and discount", "payment ... with the discharge payment in hospital bill", "converted from paid to Ayushman or TPA"):
  amt     amount + balance is not the bill's amount in Labmate, or the discount differs; one receipt over two samples of an IPD is taken together
  rno     an OPD receipt number that differs, where reception wrote none
For these two 'Labmate is right' goes to the DTH staff's own page, who wrote them. An IPD patient's receipt number, which Labmate has no place for, answers the morning list by itself.
Nothing here imports a page module""")
one(F, """def near(a, b):""", """PAID = ("dth_ipd", "dth_opd")
DK = ("amt", "rno")                                                        # the lines the DTH staff answer


def money(c):
    \"\"\"{entry id: {amt, bal, disc, rc, got, off, left, rcs}} of the paid entries with any money or receipt written. got / off: of the balance, received / let off later.\"\"\"
    if not {"amt", "dbal", "ddisc"} <= set(J.cols(c, "lab_collect")) or not J.has(c, "lab_dth_rcv"):
        return {}
    out = {}
    for i, a, b, d, rc in c.execute("SELECT id, amt, dbal, ddisc, receipt_no FROM lab_collect WHERE kind IN ('dth_ipd','dth_opd') AND state<>'cancelled' AND (amt IS NOT NULL OR dbal IS NOT NULL"
                                    " OR ddisc IS NOT NULL OR receipt_no IS NOT NULL)"):
        out[i] = {"amt": a or 0, "bal": b or 0, "disc": d or 0, "rc": rc, "got": 0, "off": 0, "rcs": [rc] if rc else [], "any": bool(a or b or d)}
    for i, rc, a, d in c.execute("SELECT cid, receipt_no, amt, disc FROM lab_dth_rcv WHERE gone_at IS NULL ORDER BY id"):
        if i in out:
            o = out[i]
            o["got"], o["off"] = o["got"] + (a or 0), o["off"] + (d or 0)
            o["rcs"] += [rc] if rc else []
    for o in out.values():
        o["left"] = max(0, o["bal"] - o["got"] - o["off"])
        o["due"] = o["amt"] + o["bal"] - o["off"]                          # what the patient pays in all: Labmate's amount
        o["less"] = o["disc"] + o["off"]
    return out


def same_money(o, b):
    return abs(o["due"] - (b["net"] or 0)) < 1 and (abs(o["less"] - (b["disc"] or 0)) < 1)


def paid_lines(E, B, M, seen):
    \"\"\"The lines amt and rno. seen: the bills for which reception wrote a receipt number (lab_correct compares that one).\"\"\"
    out = {}
    for e in E:
        b, o = B.get(e["bk"]), M.get(e["id"])
        if not b or not o or e["kind"] not in PAID or family(b["company"]) in ("dth_ayushman", "dth_tpa"):
            continue
        if o["any"] and not same_money(o, b):
            L = [x for x in E if e["ipd"] and o["rc"] and x["ipd"] == e["ipd"] and x["kind"] == e["kind"] and B.get(x["bk"]) and (M.get(x["id"]) or {}).get("rc") == o["rc"]]
            net, due = sum(B[x["bk"]]["net"] or 0 for x in L), [M[x["id"]]["due"] for x in L]
            if not (len(L) > 1 and (abs(net - sum(due)) < 1 or abs(net - max(due)) < 1)):
                ours = " + ".join([J.inr(o["amt"] + o["got"])] * bool(o["amt"] + o["got"]) + ["Balance %s" % J.inr(o["left"])] * bool(o["left"])) or "No amount"
                out["%s|amt" % e["bk"]] = {"bkey": e["bk"], "kind": "amt", "day": b["day"], "ours": ours + (" · Discount %s" % J.inr(o["less"]) if o["less"] else ""),
                                           "lab": J.inr(b["net"] or 0) + (" · Discount %s" % J.inr(b["disc"]) if b["disc"] else "")}
        if e["kind"] == "dth_opd" and o["rc"] and e["bk"] not in seen:
            r = J.receipt_of(b["oth"])
            if r != o["rc"]:
                out["%s|rno" % e["bk"]] = {"bkey": e["bk"], "kind": "rno", "day": b["day"], "ours": "R-%s" % o["rc"], "lab": "R-%s" % r if r else "Not entered"}
    return out


def receipts(c, since):
    \"\"\"The morning list's question 'DTH PAID: receipt number' answered from the DTH entry: the number, or that there is none yet (a balance, a discount, the hospital's bill).\"\"\"
    if not J.has(c, "lab_answer"):
        return 0
    E, B = look(c, since)
    M, n = money(c), 0
    for e in E:
        b, o = B.get(e["bk"]), M.get(e["id"])
        if not b or not o or e["kind"] not in PAID or family(b["company"]) not in ("dth_ipd", "dth_opd") or J.receipt_of(b["oth"]):
            continue
        v = o["rcs"][0] if o["rcs"] else None
        if not v and (o["amt"] or not o["any"]):
            continue                                                       # paid, and the number not written: the list asks
        last = c.execute("SELECT value, via FROM lab_answer WHERE kind='bill' AND key=? AND field='receipt' ORDER BY id DESC LIMIT 1", (e["bk"],)).fetchone()
        if last and (last[1] != "dth" or last[0] == v):
            continue
        c.execute("INSERT INTO lab_answer (kind, key, field, value, old, who, at, via, note) VALUES ('bill',?,'receipt',?,?,'dth',?,'dth',?)",
                  (e["bk"], v, last[0] if last else None, J.stamp(), None if v else "no receipt yet: the DTH entry"))
        n += 1
    return n


def asked(c):
    \"\"\"For the DTH page: [(the line, the entry's id)] of which the lab says that Labmate is right.\"\"\"
    if not J.has(c, "lab_fix"):
        return []
    L = c.execute("SELECT key, bkey, kind, day, ours, lab FROM lab_fix WHERE gone_at IS NULL AND right_at IS NOT NULL AND kind IN ('amt','rno') ORDER BY day, key").fetchall()
    if not L:
        return []
    by, out = {}, []
    for e in look(c, str(J.setting_fin("lab.journey.since", "") or J.today())[:10])[0]:      # with the bills not linked yet, as differ() sees them
        if e["bk"] and e["kind"] in PAID:
            by.setdefault(e["bk"], e["id"])
    for k, bk, kind, day, ours, lab in L:
        if bk in by:
            out.append(({"key": k, "bkey": bk, "kind": kind, "day": day, "ours": ours, "lab": lab}, by[bk]))
    return out


def stands(c, who, key):
    \"\"\"The DTH staff: our entry is right. The line goes back to the lab, with who said so.\"\"\"
    c.execute("UPDATE lab_fix SET right_at=NULL, right_by=NULL, kept_at=?, kept_by=? WHERE key=? AND kind IN ('amt','rno') AND right_at IS NOT NULL", (J.stamp(), who, key))


def set_kind(c, who, i, k):
    \"\"\"One DTH entry, and reception's with it, becomes of another kind.\"\"\"
    was, sid, bk = c.execute("SELECT e.kind, e.sample_id, COALESCE(e.bkey, m.bkey) FROM lab_collect e LEFT JOIN lab_match m ON m.sample_id=e.sample_id WHERE e.id=?", (i,)).fetchone()
    c.execute("UPDATE lab_collect SET kind=? WHERE id=?", (k, i))
    J.add_event(c, "dth_kind", who, sid, bk, value=k, detail=json.dumps({"entry": i, "was": was}))
    if sid:
        c.execute("UPDATE lab_sample SET kind=? WHERE id=? AND kind IN ('dth_ayushman','dth_tpa','dth_ipd')", (k, sid))


def near(a, b):""")
one(F, """    k = ("src", "ref", "day", "company", "net", "ipd", "req", "name", "lab")""", """    k = ("src", "ref", "day", "company", "net", "ipd", "req", "name", "lab", "disc", "oth")""")
one(F, "ipd_no, req_no, name, srlno FROM bills", "ipd_no, req_no, name, srlno, disc, oth_refno FROM bills")
one(F, """    out, said = {}, set()
""", """    out, said = {}, set()
    seen = set(r[0] for r in c.execute("SELECT m.bkey FROM lab_match m JOIN lab_sample s ON s.id=m.sample_id WHERE m.bkey IS NOT NULL AND s.cancelled_at IS NULL AND s.receipt_no IS NOT NULL"))
    out.update(paid_lines(E, B, money(c), seen))
""")
C = "lab_correct.py"
one(C, '"nobill": "No bill in Labmate"}', '"nobill": "No bill in Labmate", "amt": "DTH amount", "rno": "DTH receipt no."}')
one(C, 'if x["kind"] in ("co", "nobill") else "Reception"', 'if x["kind"] in DTHK else "Reception"')
one(C, "ORDER = list(WHAT)\n", "ORDER = list(WHAT)\nDTHK = (\"co\", \"nobill\", \"amt\", \"rno\")                                   # what stands against the DTH entry; amt and rno are answered by the DTH staff (S1806)\n")
one(C, """    return x["kind"] in ("pay", "slip", "ipd", "receipt") and""", """    return x["kind"] in ("pay", "slip", "ipd", "receipt", "amt", "rno") and""")
one(C, """"Send it to reception')\\">Labmate is right""".replace('"Send', "'Send"), """'Send it to %s')\\">Labmate is right""")
one(C, """(LINK, _q(a="right", k=x["key"]))
        return _card(c, x, ours if can_be_right(x) else "", "Checked by %s: reception is right" % W.display(x["kept_by"])""", """(LINK, _q(a="right", k=x["key"]), "DTH" if x["kind"] in ("amt", "rno") else "reception")
        return _card(c, x, ours if can_be_right(x) else "", "Checked by %s: %s is right" % (W.display(x["kept_by"]), "the DTH entry" if x["kind"] in DTHK else "reception")""")
one(C, """rows(c, "gone_at IS NULL AND right_at IS NOT NULL")""", """rows(c, "gone_at IS NULL AND right_at IS NOT NULL AND kind NOT IN ('amt','rno')")""")
one(C, """            if not x["right_at"]:""", """            if x["kind"] in ("amt", "rno"):                                # S1806
                return bad("The DTH staff answer this one.", 403)
            if not x["right_at"]:""")
one(C, """    for k, o in old.items():
        if not o["gone_at"] and k not in cur:
            c.execute("UPDATE lab_fix SET gone_at=? WHERE key=?", (now, k))
    c.commit()
""", """    for k, o in old.items():
        if not o["gone_at"] and k not in cur:
            c.execute("UPDATE lab_fix SET gone_at=? WHERE key=?", (now, k))
    c.commit()
    try:                                                                   # S1806: the receipt numbers the DTH staff wrote
        import lab_dthfix as F                                             # noqa: PLC0415
        F.receipts(c, since())
        c.commit()
    except Exception as ex:                                                # noqa: BLE001 -- the morning list asks, as before
        c.rollback()
        print("lab_correct: the DTH receipts were not carried over: %r" % ex, file=sys.stderr)
""")
L = "lab_collect.py"
one(L, """ who TEXT, at TEXT NOT NULL, gone_at TEXT, gone_by TEXT)")
    c.commit()
""", """ who TEXT, at TEXT NOT NULL, gone_at TEXT, gone_by TEXT)")
    if "via" not in J.cols(c, "lab_dth_rcv"):                              # S1806: 'hospital' = paid with the hospital's discharge bill
        try:
            c.execute("ALTER TABLE lab_dth_rcv ADD COLUMN via TEXT")
        except Exception:                                                  # noqa: BLE001 (another worker added it)
            pass
    c.commit()
""")
one(L, """def dth_rcv(c, rid):
    return c.execute("SELECT id, receipt_no, amt, disc, who, at FROM""", """def dth_asked(c, its):
    \"\"\"S1806: what the lab asks the DTH staff: their amount or receipt number is not Labmate's.\"\"\"
    import lab_dthfix as F                                                 # noqa: PLC0415
    out, n, done = "", 0, set()
    for x, i in F.asked(c):
        if i in done:
            continue
        done.add(i)
        r = one(c, i)
        a = c.execute("SELECT amt, dbal, ddisc FROM lab_collect WHERE id=?", (i,)).fetchone()
        b = c.execute("SELECT name FROM bills WHERE source=? AND refno=?", tuple(x["bkey"].split("|", 1))).fetchone()
        n += 1
        v = lambda y: int(round(y)) if y else ""                           # noqa: E731
        out += ("<div class='cd' style='border-left:5px solid #9E2318'><div class='ln'><b>%s · %s</b> · %s</div><div class='sm2'>आपने लिखा: <b>%s</b></div><div class='sm2'>Labmate में: <b>%s</b></div><div><div class='lbl'>Receipt no.</div>"
                "<input class='in' id='ar%d' inputmode='numeric' value='%s' style='width:100%%'></div><div class='pay'><div><div class='lbl'>Amount ₹</div><input class='in' id='aa%d' inputmode='numeric' maxlength='6' value='%s'></div>"
                "<div><div class='lbl'>Balance ₹</div><input class='in' id='ab%d' inputmode='numeric' maxlength='6' value='%s'></div><div><div class='lbl'>Discount ₹</div><input class='in' id='ad%d' inputmode='numeric' maxlength='6' "
                "value='%s'></div></div>%s<div class='row'><button class='bt f1' onclick=\\"cpost({a:'dth_fix',id:%d,receipt:cv('ar%d'),amt:cv('aa%d'),bal:cv('ab%d'),disc:cv('ad%d'),wid:'a%d'},this)\\">सुधारकर Save</button>"
                "<button class='bt2' onclick=\\"cpost({a:'dth_stands',id:%d,wid:'a%d'},this)\\">हमारा सही है</button></div></div>") % (
                    esc(("IPD %s" % r["ipd_no"]) if r["ipd_no"] else "Slip %s" % (r["slip_no"] or "")), esc(J.dm(r["day"])), esc((b or ("",))[0] or ""), esc(x["ours"]), esc(x["lab"]), i, esc(r["receipt_no"] or ""), i, v(a[0]), i, v(a[1]),
                    i, v(a[2]), errbox("a%d" % i), i, i, i, i, i, i, i, i)
    return "<section><h2>लैब पूछ रही है · %d</h2>%s</section>" % (n, out) if n else ""


def dth_convert(c, its, ipd):
    \"\"\"S1806: a paid patient who became Ayushman / TPA: that IPD's paid entries, each with the two taps.\"\"\"
    ls = ""
    if ipd:
        for r in rows(c, "kind='dth_ipd' AND ipd_no=? AND state<>'cancelled' AND day>=?", (ipd, since(60)))[::-1]:
            i, nm = r["id"], (item_of(its, r) or {}).get("name") or ""
            ls += ("<div class='cd'><div class='ln'><b>IPD %s · %s</b>%s</div><div class='sm2 mu'>IPD paid%s</div>%s<div class='row'>%s</div></div>") % (
                esc(ipd), esc(J.dm(r["day"])), (" · " + esc(nm)) if nm else "", esc(dth_paid_words(c, r)), errbox("v%d" % i),
                "".join("<button class='bt2 f1' onclick=\\"cpost({a:'dth_conv',id:%d,to:'%s',wid:'v%d'},this)\\">%s करें</button>" % (i, k, i, J.KIND_EN[k]) for k in ("dth_ayushman", "dth_tpa")))
        ls = ls or "<div class='cd'>इस IPD की कोई paid एंट्री नहीं मिली।</div>"
    return ("<section><details%s><summary style='min-height:44px;font-weight:700;color:#0B5F5F'>Paid मरीज़ Ayushman / TPA में बदल गया?</summary><div class='cd'><div class='sm2'>जो पैसा मरीज़ दे चुका है, वह paid ही रहेगा। "
            "सिर्फ़ वही जाँच बदलें जिसका पैसा अब Ayushman / TPA से आएगा।</div><div class='lbl'>IPD no.</div><div class='row'><input class='in f1' id='vi' inputmode='numeric' maxlength='7' value='%s'><button class='bt2' "
            "onclick=\\"location.href='%s?t=ipd&conv='+encodeURIComponent(cv('vi'))\\">खोजें</button></div></div>%s</details></section>") % (" open" if ipd else "", esc(ipd or ""), DTH, ls)


def dth_rcv(c, rid):
    return c.execute("SELECT id, receipt_no, amt, disc, who, at, via FROM""")
one(L, """maxlength='6'></div></div>%s<button class='big dark' onclick=\\"cpost({a:'dth_rcv',id:%d,""", """maxlength='6'></div></div><label class='row' style='font-size:15px'><input type='checkbox' id='rh%d' style='width:22px;height:22px'> <b>पैसा hospital के discharge बिल में मिला</b></label>"
                 "%s<button class='big dark' onclick=\\"cpost({a:'dth_rcv',hosp:document.getElementById('rh%d').checked?1:0,id:%d,""")
one(L, """h, i, i, i, i, left, i, errbox("r%d" % i), i, i, i, i, i)""", """h, i, i, i, i, left, i, i, errbox("r%d" % i), i, i, i, i, i, i)""")
one(L, """(" · R-%s" % esc(x[1])) if x[1] else "", (" · %s" % J.inr(x[2]))""", """(" · R-%s" % esc(x[1])) if x[1] else " · hospital बिल" if x[6] else "", (" · %s" % J.inr(x[2]))""")
one(L, """                batch += dth_balances(c, its, u)                           # S1804
""", """                try:
                    form = dth_asked(c, its) + form                        # S1806
                except Exception as ex:                                    # noqa: BLE001 -- the page without it
                    print("lab_collect: lab_dthfix: %r" % ex, file=sys.stderr)
                batch += dth_balances(c, its, u)                           # S1804
            if kind == "dth_ipd":
                batch += dth_convert(c, its, J.norm_num(re.sub(r"\\D", "", request.args.get("conv") or "")[:7]) or None)
""")
one(L, """            if asks and not j.get("confirm"):
                return jsonify({"ok": False, "warn": " ".join(asks)})
            c.execute("INSERT INTO lab_dth_rcv (cid, receipt_no, amt, disc, who, at) VALUES (?,?,?,?,?,?)", (r["id"], rc, amt, disc, u, J.stamp()))
""", """            hosp = bool(j.get("hosp"))                                     # S1806
            if hosp and rc:
                return _bad("Hospital बिल में मिला है तो रसीद नं. खाली रखें")
            if hosp:
                asks = []
            if asks and not j.get("confirm"):
                return jsonify({"ok": False, "warn": " ".join(asks)})
            c.execute("INSERT INTO lab_dth_rcv (cid, receipt_no, amt, disc, who, at, via) VALUES (?,?,?,?,?,?,?)", (r["id"], rc, amt, disc, u, J.stamp(), "hospital" if hosp and amt else None))
""")
one(L, """        if a in ("dth_rcv", "dth_rcv_x"): """, """        if a in ("dth_fix", "dth_stands", "dth_conv"):                     # S1806
            if not may_dth(u):
                return _bad("ये आपके लिए नहीं", 403)
            import lab_dthfix as F                                         # noqa: PLC0415
            r = one(c, J.as_int(j.get("id")))
            if r is None or r["state"] == "cancelled" or r["kind"] not in ("dth_opd", "dth_ipd"):
                return _bad("ये एंट्री अब नहीं है। पेज दोबारा खोलें।")
            m = F.money(c).get(r["id"]) or {"amt": 0, "got": 0, "off": 0}
            if a == "dth_conv":
                k = str(j.get("to") or "")
                if k not in ("dth_ayushman", "dth_tpa") or r["kind"] != "dth_ipd":
                    return _bad("Ayushman या TPA चुनें")
                if m["amt"] + m["got"] and not j.get("confirm"):
                    return jsonify({"ok": False, "warn": "इस जाँच के %s मरीज़ दे चुका है। वह पैसा मरीज़ को वापस हो गया है तो ही Save दोबारा।" % J.inr(m["amt"] + m["got"])})
                F.set_kind(c, u, r["id"], k)
                J.add_event(c, "dth_conv", u, r["sample_id"], r["bkey"], value=k, detail=json.dumps({"entry": r["id"], "receipt": r["receipt_no"], "money": m}))
                c.execute("UPDATE lab_collect SET amt=NULL, dbal=NULL, ddisc=NULL, receipt_no=NULL WHERE id=?", (r["id"],))
                c.execute("UPDATE lab_dth_rcv SET gone_at=?, gone_by=? WHERE cid=? AND gone_at IS NULL", (J.stamp(), u, r["id"]))
                c.commit()
                return jsonify({"ok": True})
            L = [x for x, i in F.asked(c) if i == r["id"]]
            if not L:
                return _bad("ये अब बाकी नहीं है। पेज दोबारा खोलें।")
            if a == "dth_stands":
                for x in L:
                    F.stands(c, u, x["key"])
                c.commit()
                return jsonify({"ok": True})
            try:
                amt, bal, disc = rupees(j.get("amt"), "Amount"), rupees(j.get("bal"), "Balance"), rupees(j.get("disc"), "Discount")
            except ValueError as ex:
                return _bad(str(ex))
            rc = J.norm_num(j.get("receipt")) or None
            if rc and not re.fullmatch(r"\\d{1,7}", rc):
                return _bad("रसीद नं. सही नहीं")
            if not (amt or bal or disc):
                return _bad("Amount, Balance या Discount लिखें")
            if (bal or 0) < m["got"] + m["off"]:
                return _bad("Balance में से %s मिल चुका है; Balance इससे कम नहीं हो सकता" % J.inr(m["got"] + m["off"]))
            if amt and not rc and not j.get("confirm"):
                return jsonify({"ok": False, "warn": "रसीद नं. नहीं लिखी। सही है तो Save दोबारा।"})
            J.add_event(c, "dth_money", u, r["sample_id"], r["bkey"], value=json.dumps([rc, amt, bal, disc]), detail=json.dumps({"entry": r["id"], "receipt": r["receipt_no"], "money": m}))
            c.execute("UPDATE lab_collect SET receipt_no=?, amt=?, dbal=?, ddisc=? WHERE id=?", (rc, amt, bal, disc, r["id"]))
            for x in L:
                F.stands(c, u, x["key"])
            c.commit()
            import lab_correct as X                                        # noqa: PLC0415
            X.fresh(c)
            return jsonify({"ok": True})
        if a in ("dth_rcv", "dth_rcv_x"): """)
for n in PIN:
    open(os.path.join(sys.argv[2], n), "wb").write(T[n].encode("utf-8"))
