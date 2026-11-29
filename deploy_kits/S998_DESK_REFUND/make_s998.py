#!/usr/bin/env python3
"""make_s998.py -- S998_DESK_REFUND: makes the TO files from the FROM bytes. Every anchor must occur exactly once.
    python3 make_s998.py <from_dir> <to_dir>      (both hold slip_adjust.py, parchi_desk.py, slip_log.py)"""
import hashlib
import os
import sys

FROM = {"slip_adjust.py": "7d44cf3e", "parchi_desk.py": "08680822", "slip_log.py": "3395e71c"}


def rep(text, old, new, name):
    n = text.count(old)
    if n != 1:
        sys.exit("ANCHOR %s: found %d times: %r" % (name, n, old[:80]))
    return text.replace(old, new, 1)


SA_BLOCK = r'''

# ---------------------------------------------------------------- S998 (D1109 screen 1): the desk's Refund / Discount
# The owner, 28-Nov-2026 13:10-13:42 IST: Shavez approves by himself, each one told to the owner -- a refund up to Rs 600; a
# discount up to Rs 300 on a consultation, Rs 100 on an X-ray, Rs 500 on a procedure (per slip line); above it waits for him.
# Every refund is paid in cash. desk_money.py (the desk's panel) is the one caller of add_opd_discount and own_ok.
OWN_LIMITS_DEFAULT = {"refund": 60000, "consult": 30000, "xray": 10000, "proc": 50000}   # paise
OWN_LOGINS_DEFAULT = "shavez,manoj"


def own_limits(con):
    """{refund, consult, xray, proc} in paise -- setting slips.own_limit (JSON, paise) over the defaults."""
    out = dict(OWN_LIMITS_DEFAULT)
    try:
        r = con.execute("SELECT value FROM setting WHERE key='slips.own_limit'").fetchone()
        if r and (r[0] or "").strip():
            for k, v in json.loads(r[0]).items():
                if k in out and int(v) >= 0:
                    out[k] = int(v)
    except Exception:                                      # noqa: BLE001 -- a bad setting: the defaults
        pass
    return out


def own_logins(con):
    try:
        r = con.execute("SELECT value FROM setting WHERE key='slips.own_logins'").fetchone()
        v = (r[0] if r and (r[0] or "").strip() else OWN_LOGINS_DEFAULT)
    except Exception:                                      # noqa: BLE001
        v = OWN_LOGINS_DEFAULT
    return [x.strip().lower() for x in v.replace(";", ",").split(",") if x.strip()]


def add_opd_discount(con, who, slip_id, amount_p, fee_p, note="", refund_cash=False, _commit=True):
    """S998: a discount on an OPD consultation (no slip line: item_id NULL), or -- refund_cash -- part of a paid consultation
    given back in cash. One live row per OPD slip (an earlier one is marked 'replaced', never deleted)."""
    ensure(con)
    SL = _SL()
    s = con.execute("SELECT * FROM slip WHERE id=? AND state='ok' AND series='opd'", (slip_id,)).fetchone()
    if s is None:
        raise AdjustError("OPD parchi nahi mili.")
    if (_now().date() - dt.date.fromisoformat(s["day"])).days > SL.LATE_DAYS:
        raise AdjustError("Yeh parchi %d din se purani hai." % SL.LATE_DAYS)
    if amount_p is None or amount_p <= 0:
        raise AdjustError("Rupaye likhein (jaise 100).")
    if fee_p and amount_p > fee_p:
        raise AdjustError("%s fee %s se zyada nahi ho sakta." % (SL._rs(amount_p), SL._rs(fee_p)))
    now = _stamp()
    con.execute("UPDATE slip_adjust SET state='replaced' WHERE slip_id=? AND item_id IS NULL AND kind='discount' "
                "AND state IN ('pending','approved')", (slip_id,))
    cur = con.execute("INSERT INTO slip_adjust (slip_id, item_id, kind, amount_p, reason, note, day, made_by, made_at) "
                      "VALUES (?,NULL,'discount',?,?,?,?,?,?)", (slip_id, int(amount_p), "other", (note or "")[:120], s["day"], who, now))
    if refund_cash and _s962_col(con):
        con.execute("UPDATE slip_adjust SET refund_t='cash' WHERE id=?", (cur.lastrowid,))
    con.execute("UPDATE slip SET updated_by=?, updated_at=? WHERE id=?", (who, now, slip_id))
    _audit_safe(con, cur.lastrowid, "slip_discount_opd", None,
                json.dumps({"slip": slip_id, "amount_p": int(amount_p), "refund_cash": bool(refund_cash)}), who)
    if _commit:
        con.commit()
    return cur.lastrowid


def own_ok(con, who, adj_id, note="own limit (S998)", _commit=True):
    """S998: a pending entry approved at once by its own maker -- only a login named in slips.own_logins, only for an entry
    the desk found within that login's own limit (desk_money decides the limit). A cancel takes its slip out as decide() does."""
    ensure(con)
    a = con.execute("SELECT * FROM slip_adjust WHERE id=?", (adj_id,)).fetchone()
    if a is None or a["state"] != "pending":
        raise AdjustError("Pehle hi tay ho chuka.")
    if (a["made_by"] or "").lower() != (who or "").lower() or (who or "").lower() not in own_logins(con):
        raise AdjustError("Apni limit sirf %s ke liye." % ", ".join(x.title() for x in own_logins(con)))
    now = _stamp()
    con.execute("UPDATE slip_adjust SET state='approved', checked_by=?, checked_at=?, check_note=? WHERE id=? AND state='pending'",
                (who, now, note[:120], adj_id))
    if a["kind"] == "cancel":
        s = con.execute("SELECT state FROM slip WHERE id=?", (a["slip_id"],)).fetchone()
        if s is not None and s["state"] == "ok":
            con.execute("UPDATE slip SET state='cancelled', note=?, updated_by=?, updated_at=? WHERE id=?",
                        ("radd after billing (%s)" % CANCEL_HOW[a["cancel_how"]][1], who, now, a["slip_id"]))
    _audit_safe(con, adj_id, "slip_adjust_own_ok", json.dumps({"state": "pending"}), json.dumps({"state": "approved", "note": note}), who)
    if _commit:
        con.commit()
    return "approved"


# ---------------------------------------------------------------- reading'''


def make_sa(t):
    t = rep(t, 'def add_discount(con, who, slip_id, item_id, amount_p, free, reason, note=""):',
            'def add_discount(con, who, slip_id, item_id, amount_p, free, reason, note="", refund_cash=False, _commit=True):', "sa1")
    t = rep(t, '''    now = _stamp()
    con.execute("UPDATE slip_adjust SET state='replaced' WHERE item_id=? AND kind IN ('discount','free') AND state IN ('pending','approved')",''',
            '''    if _s962_col(con) and con.execute("SELECT 1 FROM slip_adjust WHERE item_id=? AND state IN ('pending','approved') "
                                      "AND refund_t='cash'", (item_id,)).fetchone():   # S998: cash already went back on this line
        raise AdjustError("Is line par cash wapas (refund) likha hai — Sir badlenge.")
    now = _stamp()
    con.execute("UPDATE slip_adjust SET state='replaced' WHERE item_id=? AND kind IN ('discount','free') AND state IN ('pending','approved')",''', "sa9")
    t = rep(t, '''                json.dumps({"kind": kind, "amount_p": int(amount_p), "reason": reason, "item": item_id}), who)
    con.commit()
    return cur.lastrowid''', '''                json.dumps({"kind": kind, "amount_p": int(amount_p), "reason": reason, "item": item_id}), who)
    if _commit:                                            # S998: the desk commits the entry and its approval together
        con.commit()
    return cur.lastrowid''', "sa10")
    t = rep(t, '''        raise AdjustError("Is parchi ka radd pehle se likha hai.")
''', '''        raise AdjustError("Is parchi ka radd pehle se likha hai.")
    if _s962_col(con) and con.execute("SELECT 1 FROM slip_adjust WHERE slip_id=? AND kind='discount' AND refund_t='cash' "
                                      "AND state IN ('pending','approved')", (slip_id,)).fetchone():   # S998: part already given back
        raise AdjustError("Is parchi par cash wapas likha hai — Sir badlenge.")
''', "sa13")
    t = rep(t, 'def add_cancel(con, who, slip_id, clinic_id, how, note="", tender=""):',
            'def add_cancel(con, who, slip_id, clinic_id, how, note="", tender="", _commit=True):', "sa11")
    t = rep(t, '''                                                                       "refund_t": tender}), who)
    con.commit()
    return cur.lastrowid''', '''                                                                       "refund_t": tender}), who)
    if _commit:                                            # S998
        con.commit()
    return cur.lastrowid''', "sa12")
    t = rep(t, '    con.execute("UPDATE slip_item SET discount_p=? WHERE id=?", (int(amount_p), item_id))\n',
            '    if refund_cash and _s962_col(con):                     # S998: part of a paid line given back in cash\n'
            '        con.execute("UPDATE slip_adjust SET refund_t=\'cash\' WHERE id=?", (cur.lastrowid,))\n'
            '    con.execute("UPDATE slip_item SET discount_p=? WHERE id=?", (int(amount_p), item_id))\n', "sa2")
    t = rep(t, '        how, tender = "returned", how.split("_", 1)[1]\n',
            '        how, tender = "returned", "cash"                   # S998 (D1109): every refund is paid in cash\n', "sa3")
    t = rep(t, '\n\n# ---------------------------------------------------------------- reading', SA_BLOCK, "sa4")
    t = rep(t, '''            if r["kind"] == "cancel" else ("%s %s: %s" % (r["item_name"] or "", r.get("side") or "",
                                                           "FREE" if r["kind"] == "free" else ("discount " if english else "chhoot ") + SL._rs(r["amount_p"])))''',
            '''            if r["kind"] == "cancel" else ("%s %s: %s" % (r["item_name"] or ("Consultation" if r.get("series") == "opd" else ""),
                                                           r.get("side") or "",
                                                           "FREE" if r["kind"] == "free" else (
                                                               ("refund (cash) " if english else "cash wapas ") if (r.get("refund_t") or "") == "cash"
                                                               else ("discount " if english else "chhoot ")) + SL._rs(r["amount_p"])))''', "sa5")
    t = rep(t, '''        SL._esc((r["item_name"] or "—") + ((" " + r["side"]) if r.get("side") else "")) if r["kind"] != "cancel" else "radd after billing",''',
            '''        SL._esc((r["item_name"] or ("Consultation" if r.get("series") == "opd" else "—")) + ((" " + r["side"]) if r.get("side") else "")) if r["kind"] != "cancel" else "radd after billing",''', "sa6")
    t = rep(t, '''        ("FREE" if r["kind"] == "free" else SL._rs(r["amount_p"])) if r["kind"] != "cancel" else SL._esc(CANCEL_HOW.get(r["cancel_how"], ("", ""))[1]),''',
            '''        ("FREE" if r["kind"] == "free" else SL._rs(r["amount_p"]) + (" (refund, cash)" if (r.get("refund_t") or "") == "cash" else ""))
        if r["kind"] != "cancel" else SL._esc(CANCEL_HOW.get(r["cancel_how"], ("", ""))[1]),''', "sa7")
    t = rep(t, 'APPROVERS_DEFAULT = "shavez,manoj,bhawna"\n',
            'APPROVERS_DEFAULT = "shavez,manoj,bhawna"\n# S998_DESK_REFUND (S560, 29-Nov-2026, D1109): own limits + own_ok + the OPD discount below; refunds always cash.\n', "sa8")
    return t


def make_pd(t):
    t = rep(t, '''        print("evening_check NOT mounted: %s" % _ex_s960, file=_sys.stderr)
    return bp''', '''        print("evening_check NOT mounted: %s" % _ex_s960, file=_sys.stderr)
    try:                                                 # S998 (D1109): the desk's Refund / Discount panel, its three doors
        import desk_money                                # noqa: PLC0415
        desk_money.init(app, db_getter, require_fn, audit_fn, unit)
    except Exception as _ex_s998:                        # noqa: BLE001 -- the desk as it was, and said
        import sys as _sys                               # noqa: PLC0415
        print("desk_money NOT mounted: %s" % _ex_s998, file=_sys.stderr)
    return bp''', "pd1")
    t = rep(t, '''    try:                                                 # S757 (D875): the Check karein strip; a lab report's blood slip''',
            '''    try:                                                 # S998 (D1109): Refund / Discount at the very top of the desk
        import desk_money                                # noqa: PLC0415
        html = html.replace('<div id="missing"></div>', '<div id="missing"></div>' + desk_money.desk_box(con, eng), 1)
    except Exception:                                    # noqa: BLE001 -- the desk as it was
        pass
    try:                                                 # S757 (D875): the Check karein strip; a lab report's blood slip''', "pd2")
    t = rep(t, '# S654_SLIP_TOOLS (session 354, 25-Oct-2026; D789): No. / Hatao on the day\'s rows -- api_renumber / api_void below.\n',
            '# S654_SLIP_TOOLS (session 354, 25-Oct-2026; D789): No. / Hatao on the day\'s rows -- api_renumber / api_void below.\n'
            '# S998_DESK_REFUND (S560, 29-Nov-2026; D1109): desk_money.py\'s Refund / Discount box at the top, its doors mounted by init().\n', "pd3")
    return t


def make_sl(t):
    t = rep(t, '''            '<label class="chk"><input type="radio" name="how" value="returned_cash" required> Cash mein lautaye</label>'
            '<label class="chk"><input type="radio" name="how" value="returned_upi"> UPI se lautaye</label>'
''', '''            '<label class="chk"><input type="radio" name="how" value="returned_cash" required> Fee lautai (hamesha cash)</label>'
''', "sl1")
    t = rep(t, '''        a = adj.get(it["id"])
        state = ""
        if a:
            state = ' <span class="sm">%s — %s</span>' % ("FREE" if a["kind"] == "free" else "chhoot " + _rs(a["amount_p"]),   # S639''',
            '''        a = adj.get(it["id"])
        state = ""
        if a and a["state"] in ("pending", "approved") and (a.get("refund_t") or "") == "cash":   # S998: cash went back -- no chhoot form
            parts.append('<span class="sm">%s %s — cash wapas %s (%s)</span>' % (_esc(it["name"]), _esc(it.get("side") or ""), _rs(a["amount_p"]),
                                                                              "manzoor" if a["state"] == "approved" else "manzoori baaki"))
            continue
        if a:
            state = ' <span class="sm">%s — %s</span>' % ("FREE" if a["kind"] == "free" else ("cash wapas " if (a.get("refund_t") or "") == "cash" else "chhoot ") + _rs(a["amount_p"]),   # S639 . S998''', "sl3")
    t = rep(t, '''    Cash / UPI and the slip carries the Refunded tag at once (the approval still follows)."""''',
            '''    Cash / UPI and the slip carries the Refunded tag at once (the approval still follows). S998 (D1109): every refund is paid
    in cash -- the UPI choice is gone (the door maps an old form's UPI to cash); the desk's top panel is the quick way."""''', "sl2")
    return t


def main():
    src, dst = sys.argv[1], sys.argv[2]
    os.makedirs(dst, exist_ok=True)
    for name, fn in (("slip_adjust.py", make_sa), ("parchi_desk.py", make_pd), ("slip_log.py", make_sl)):
        b = open(os.path.join(src, name), "rb").read()
        h = hashlib.md5(b).hexdigest()[:8]
        if h != FROM[name]:
            sys.exit("FROM %s is %s, not %s" % (name, h, FROM[name]))
        out = fn(b.decode("utf-8"))
        with open(os.path.join(dst, name), "wb") as fh:
            fh.write(out.encode("utf-8"))
        print("MADE %s %s -> %s" % (name, h, hashlib.md5(out.encode("utf-8")).hexdigest()[:8]))


if __name__ == "__main__":
    main()
