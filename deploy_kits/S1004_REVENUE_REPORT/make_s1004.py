#!/usr/bin/env python3
"""make_s1004.py -- S1004_REVENUE_REPORT: makes the TO files from the FROM bytes. Every anchor must occur exactly once.
    python3 make_s1004.py <from_dir> <to_dir>      (from_dir holds slip_adjust.py and desk_money.py)
The FROM is checked by its first eight hex; the TO is checked by the installer against TO_PINS.md5 (no hash literal here)."""
import hashlib
import os
import sys

FROM = {"slip_adjust.py": "fe1d6c29", "desk_money.py": "54ba2a00"}


def rep(text, old, new, name):
    n = text.count(old)
    if n != 1:
        sys.exit("ANCHOR %s: found %d times: %r" % (name, n, old[:80]))
    return text.replace(old, new, 1)


def slip_adjust(t):
    t = rep(t, 'CANCEL_HOW = {"returned":',
            '# S1004_REVENUE_REPORT (S563, 29-Nov-2026, D1109 screen 6): his revenue report mounted from init() (revenue_report.py);\n'
            '# the month page and month_summary count a part given back in cash as a refund, not a discount; F-1814.\n'
            'CANCEL_HOW = {"returned":', "sa-head")
    t = rep(t, '''    app.register_blueprint(bp)
    return bp
''', '''    app.register_blueprint(bp)
    try:                                                   # S1004 (D1109 screen 6): his revenue report, beside this file
        import revenue_report                              # noqa: PLC0415
        revenue_report.init(app, db_getter, require_fn, audit_fn, unit=unit)
    except Exception as _ex_rv:                            # noqa: BLE001 -- the slips work without it
        import sys as _sys                                 # noqa: PLC0415
        print("revenue_report NOT mounted: %s" % _ex_rv, file=_sys.stderr)
    return bp
''', "sa-init")
    t = rep(t, '''        raise AdjustError("%s fee %s se zyada nahi ho sakta." % (SL._rs(amount_p), SL._rs(fee_p)))
    now = _stamp()
''', '''        raise AdjustError("%s fee %s se zyada nahi ho sakta." % (SL._rs(amount_p), SL._rs(fee_p)))
    if _s962_col(con) and con.execute("SELECT 1 FROM slip_adjust WHERE slip_id=? AND item_id IS NULL AND kind='discount' "
                                      "AND refund_t='cash' AND state IN ('pending','approved')", (slip_id,)).fetchone():
        raise AdjustError("Is parchi par cash wapas (refund) likha hai — Sir badlenge.")   # S1004 F-1814, as add_discount
    now = _stamp()
''', "sa-f1814")
    t = rep(t, '''    rows = month_rows(con, ym)
    disc = [r for r in rows if r["kind"] in ("discount", "free")]
    return dict(approved_p=sum(r["amount_p"] for r in disc if r["state"] == "approved"),
                pending_p=sum(r["amount_p"] for r in disc if r["state"] == "pending"),
                lines=len(disc), pending=len([r for r in rows if r["state"] == "pending"]),
''', '''    rows = month_rows(con, ym)
    disc = [r for r in rows if r["kind"] in ("discount", "free") and (r.get("refund_t") or "") != "cash"]   # S1004
    refs = [r for r in rows if r["kind"] == "discount" and (r.get("refund_t") or "") == "cash" and r["state"] in ("pending", "approved")]
    return dict(approved_p=sum(r["amount_p"] for r in disc if r["state"] == "approved"),
                pending_p=sum(r["amount_p"] for r in disc if r["state"] == "pending"),
                refund_part_p=sum(r["amount_p"] for r in refs), refund_parts=len(refs),
                lines=len(disc), pending=len([r for r in rows if r["state"] == "pending"]),
''', "sa-summary")
    t = rep(t, '''    disc = [r for r in rows if r["kind"] in ("discount", "free")]
    canc = [r for r in rows if r["kind"] == "cancel"]
''', '''    disc = [r for r in rows if r["kind"] in ("discount", "free") and (r.get("refund_t") or "") != "cash"]   # S1004: a cash part
    refs = [r for r in rows if r["kind"] == "discount" and (r.get("refund_t") or "") == "cash"]              # refund is a refund
    canc = [r for r in rows if r["kind"] == "cancel"]
    rday = lambda r: (r.get("made_at") or r["day"])[:10] if (r.get("refund_t") or "") == "cash" else r["day"]
    last = min(SL._today(), (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)).isoformat())
''', "sa-html-disc")
    t = rep(t, '''    out.append('<div class="card"><p style="font-size:19px;margin:0"><b>%s</b> approved on %d line%s · %s pending · %d rejected · %d radd after billing</p></div>'
               % (SL._rs(tot(disc, "approved")), len([r for r in disc if r["state"] == "approved"]), "" if len(disc) == 1 else "s",
                  SL._rs(tot(disc, "pending")), len([r for r in rows if r["state"] == "rejected"]), len([r for r in canc if r["state"] == "approved"])))
''', '''    nref = [r for r in refs if r["state"] in ("approved", "pending")]
    out.append('<div class="card"><p style="font-size:19px;margin:0"><b>%s</b> discounts approved on %d line%s · %s pending · %d rejected'
               ' · <b>%s</b> given back in cash on %d line%s · %d radd after billing</p>'
               '<p class="sm" style="margin:4px 0 0"><a href="/finance/slips/revenue?d=%s">The revenue report, day by day</a>'
               ' — billed, discounts, refunds, who and how much.</p></div>'
               % (SL._rs(tot(disc, "approved")), len([r for r in disc if r["state"] == "approved"]),
                  "" if len([r for r in disc if r["state"] == "approved"]) == 1 else "s",
                  SL._rs(tot(disc, "pending")), len([r for r in rows if r["state"] == "rejected"]),
                  SL._rs(sum(r["amount_p"] for r in nref)), len(nref), "" if len(nref) == 1 else "s",
                  len([r for r in canc if r["state"] == "approved"]), last))
''', "sa-html-card")
    t = rep(t, '''        ' class="dim"' if r["state"] == "rejected" else "", SL._dmy(r["day"])[:6], "OPD" if r["series"] == "opd" else "XP", r["slip_no"],''',
            '''        ' class="dim"' if r["state"] == "rejected" else "",
        '<a href="/finance/slips/revenue?d=%s">%s</a>' % (SL._esc(rday(r)), SL._esc(SL._dmy(rday(r))[:6])), "OPD" if r["series"] == "opd" else "XP", r["slip_no"],''',
            "sa-html-day")
    return t


def desk_money(t):
    t = rep(t, 'VERSION = "S998 1"\n', 'VERSION = "S998 1"\n# S1004 (S563, 29-Nov-2026) F-1816: after a part refund the words say Docterz needs no change.\n', "dm-head")
    t = rep(t, '''        words += " Shaam ko reception Docterz mein theek kare."
''', '''        words += (" Shaam ko reception Docterz mein radd kare." if kind == "refund_whole" and s["day"] == SL._today()
                  else " Docterz mein kuch badalna nahi.")   # S1004 F-1816: a part, or an earlier day's slip -- S1001
''', "dm-words")
    return t


def main():
    src, dst = sys.argv[1], sys.argv[2]
    os.makedirs(dst, exist_ok=True)
    for name, fn in (("slip_adjust.py", slip_adjust), ("desk_money.py", desk_money)):
        raw = open(os.path.join(src, name), "rb").read()
        h = hashlib.md5(raw).hexdigest()
        if h[:8] != FROM[name]:
            sys.exit("FROM %s is %s, not %s" % (name, h[:8], FROM[name]))
        out = fn(raw.decode("utf-8")).encode("utf-8")
        open(os.path.join(dst, name), "wb").write(out)
        print("%s %s -> %s" % (name, h[:8], hashlib.md5(out).hexdigest()[:8]))


if __name__ == "__main__":
    main()
