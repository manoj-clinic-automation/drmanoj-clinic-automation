#!/usr/bin/env python3
"""make_s1006.py -- S1006_SMALL_FIXES_S563: makes the TO files from the FROM bytes. Every anchor must occur exactly once.
    python3 make_s1006.py <from_dir> <to_dir>
from_dir holds the seven files flat (the installer copies them there from their homes):
  slip_log.py (/root/finance) . slip_adjust.py (/root/finance) . phone_check.py (/root/finance) . clinic_lists.py (/root/finance) . owner_sheets.py (/root/finance)
  month_read.py (/root/finance) . cert_land.py (/root/wa) . code_bundle.py (/root/state_backup)
The FROM is checked by its first eight hex; the TO by the installer against TO_PINS.md5 (no hash literal here)."""
import hashlib
import os
import sys

FROM = {"slip_log.py": "2f8867bd", "slip_adjust.py": "45bc8be5", "phone_check.py": "d881a873", "clinic_lists.py": "f24aea0c", "owner_sheets.py": "5c6d94f1",
        "month_read.py": "d4e5cb02", "cert_land.py": "0d7c6942", "code_bundle.py": "2f474dba"}


def rep(text, old, new, name):
    n = text.count(old)
    if n != 1:
        sys.exit("ANCHOR %s: found %d times: %r" % (name, n, old[:80]))
    return text.replace(old, new, 1)


def slip_adjust(t):
    t = rep(t, '''# the month page and month_summary count a part given back in cash as a refund, not a discount; F-1814.
''', '''# the month page and month_summary count a part given back in cash as a refund, not a discount; F-1814.
# S1006 (S563, 30-Nov-2026): a pending entry on a VOID slip leaves the approval list and the pending sums (seven waited for ever).
''', "sa-head")
    t = rep(t, '''                       "WHERE a.state='pending' ORDER BY a.day, a.id").fetchall()''',
            '''                       "WHERE a.state='pending' AND NOT (s.state='void' AND a.kind IN ('discount','free') "
                       "AND COALESCE(a.refund_t,'')<>'cash') ORDER BY a.day, a.id").fetchall()   # S1006''', "sa-pending")
    t = rep(t, '''def month_rows(con, ym):''', '''def _s1006_gone(r):
    """S1006: a waiting chhoot / Free (no money moved) on a VOID slip -- left out of his list and the pending sums. A waiting radd
    or cash given back on a void slip stays: money left the drawer, and he decides it."""
    return r.get("slip_state") == "void" and r.get("kind") in ("discount", "free") and (r.get("refund_t") or "") != "cash"


def month_rows(con, ym):''', "sa-gone")
    t = rep(t, '''    rows = con.execute("SELECT a.*, s.series, s.slip_no, s.clinic_id AS sid_clinic, i.name AS item_name, i.side, i.price_p, i.kind AS item_kind "''',
            '''    rows = con.execute("SELECT a.*, s.series, s.slip_no, s.clinic_id AS sid_clinic, i.name AS item_name, i.side, i.price_p, i.kind AS item_kind, "
                       "s.state AS slip_state "''', "sa-rows")
    t = rep(t, '''                pending_p=sum(r["amount_p"] for r in disc if r["state"] == "pending"),''',
            '''                pending_p=sum(r["amount_p"] for r in disc if r["state"] == "pending" and not _s1006_gone(r)),''', "sa-sum-p")
    t = rep(t, '''                lines=len(disc), pending=len([r for r in rows if r["state"] == "pending"]),''',
            '''                lines=len(disc), pending=len([r for r in rows if r["state"] == "pending" and not _s1006_gone(r)]),''', "sa-sum-n")
    t = rep(t, '''    tot = lambda rs, st: sum(r["amount_p"] for r in rs if r["state"] == st)''',
            '''    tot = lambda rs, st: sum(r["amount_p"] for r in rs if r["state"] == st and not (st == "pending" and _s1006_gone(r)))''', "sa-tot")
    t = rep(t, '''        SL._esc(("%s %s" % (r["state"], r["checked_by"])).strip() + ((" — " + r["check_note"]) if r["check_note"] else ""))) for r in rows)''',
            '''        SL._esc(("slip void — not counted" if (r["state"] == "pending" and _s1006_gone(r)) else
                 ("%s %s" % (r["state"], r["checked_by"])).strip()) + ((" — " + r["check_note"]) if r["check_note"] else ""))) for r in rows)''',
            "sa-cell")
    return t


def slip_log(t):
    return rep(t, '''        con.execute("UPDATE slip SET state='void', note=?, updated_by=?, updated_at=? WHERE id=?",
                    (why or "same-day correction", who, now, sid))
    else:''', '''        con.execute("UPDATE slip SET state='void', note=?, updated_by=?, updated_at=? WHERE id=?",
                    (why or "same-day correction", who, now, sid))
        try:                                             # S1006: its waiting chhoot (no money moved) goes with it; a waiting
            con.execute("UPDATE slip_adjust SET state='replaced', checked_by=?, checked_at=?, check_note='slip void (Hatao)' "
                        "WHERE slip_id=? AND state='pending' AND kind IN ('discount','free') AND COALESCE(refund_t,'')<>'cash'",
                        (who, now, sid))         # radd or cash given back stays for him -- money left the drawer
        except Exception:                                # noqa: BLE001 -- no slip_adjust table (or no refund_t): nothing taken back
            pass
    else:''', "sl-void")


def phone_check(t):
    t = rep(t, '''stderr=subprocess.STDOUT, timeout=240)''', '''stderr=subprocess.STDOUT, timeout=420)   # S1006 F-1785: 240 -> 420 s''', "pc-t")
    t = rep(t, '''"the clinic doctor did not finish in 4 minutes"''', '''"the clinic doctor did not finish in 7 minutes"''', "pc-w")
    return t


def clinic_lists(t):
    return rep(t, '''    return _shell("X-ray & procedures", "".join(out))''',
               '''    return _shell("X-ray list" if tab == "xray" else "Procedures", "".join(out))   # S1006 F-1775''', "cl-h")


def owner_sheets(t):
    t = rep(t, '''from flask import Blueprint, jsonify, redirect, request''', '''from flask import Blueprint, g, jsonify, redirect, request''', "os-imp")
    t = rep(t, '''<title>X-rays &amp; procedures</title>''', '''<title>Procedures &amp; prices</title>''', "os-title")
    t = rep(t, '''<h1>X-rays &amp; procedures</h1>''', '''<h1>Procedures &amp; prices</h1>''', "os-h1")
    t = rep(t, '''    return redirect("/finance/clinic/sheets" + q)''',
            '''    if (request.values.get("from") or "") == "xp":        # S1006 F-1775: a save from his X-rays page's Prices tab goes back there
        import urllib.parse                                # noqa: PLC0415
        return redirect("/finance/slips/xray?" + urllib.parse.urlencode(
            [("tab", "prices"), ("kind", kind)] + ([("m", msg), ("c", "bad" if bad else "ok")] if msg else [])))
    return redirect("/finance/clinic/sheets" + q)''', "os-back")
    t = rep(t, '''    return _shell("".join(body), msg, cls)''',
            '''    html = _shell("".join(body), msg, cls)
    if getattr(g, "xp_inner", False):                      # S1006 F-1775: drawn inside the X-rays page -- its forms say so
        html = html.replace("</form>", "<input type='hidden' name='from' value='xp'></form>")
    return html''', "os-page")
    return t


def month_read(t):
    t = rep(t, '''("xray", "X-ray", t[1], P["lists"]), ("proc", "Procedures", t[2], P["lists"])):''',
            '''("xray", "X-ray", t[1], P["lists_x"]), ("proc", "Procedures", t[2], P["lists"])):   # S1006 F-1775''', "mr-head")
    t = rep(t, '''films_href=P["film"], bills_href=P["xcost"], lists_href=P["lists"])''',
            '''films_href=P["film"], bills_href=P["xcost"], lists_href=P["lists_x"])   # S1006 F-1775: the X-rays list''', "mr-x")
    return t


def cert_land(t):
    t = rep(t, '''        if len(f) >= 2 and f[0] == "virtualhost":''', '''        if len(f) >= 2 and f[0].lower() == "virtualhost":   # S1006 F-1785: LiteSpeed writes it either way''', "cl-vh")
    t = rep(t, '''        elif inside and len(f) >= 2 and f[0] == "vhRoot":''', '''        elif inside and len(f) >= 2 and f[0].lower() == "vhroot":''', "cl-root")
    t = rep(t, '''        if s.startswith("vhssl") and s.endswith("{"):''', '''        if s.lower().startswith("vhssl") and s.endswith("{"):''', "cl-ssl")
    t = rep(t, '''            if len(f) >= 2 and f[0] == "keyFile" and key is None:''', '''            if len(f) >= 2 and f[0].lower() == "keyfile" and key is None:''', "cl-key")
    t = rep(t, '''            elif len(f) >= 2 and f[0] == "certFile" and cert is None:''', '''            elif len(f) >= 2 and f[0].lower() == "certfile" and cert is None:''', "cl-cert")
    return t


def code_bundle(t):
    return rep(t, '''    "root/deploy/clinic_doctor.py",                                    # v1.9 (S661, AF-30): the self-repair doctor itself
''', '''    "root/deploy/clinic_doctor.py",                                    # v1.9 (S661, AF-30): the self-repair doctor itself
    "root/deploy/cert_doctor.py",                                      # S1006 (F-1774): the certificate doctor (S983)
''', "cb-allow")


FIX = {"slip_log.py": slip_log, "slip_adjust.py": slip_adjust, "phone_check.py": phone_check, "clinic_lists.py": clinic_lists, "owner_sheets.py": owner_sheets,
       "month_read.py": month_read, "cert_land.py": cert_land, "code_bundle.py": code_bundle}


def main():
    src, dst = sys.argv[1], sys.argv[2]
    os.makedirs(dst, exist_ok=True)
    for name, fn in FIX.items():
        raw = open(os.path.join(src, name), "rb").read()
        h = hashlib.md5(raw).hexdigest()
        if h[:8] != FROM[name]:
            sys.exit("FROM %s is %s, not %s" % (name, h[:8], FROM[name]))
        out = fn(raw.decode("utf-8")).encode("utf-8")
        open(os.path.join(dst, name), "wb").write(out)
        print("%s %s -> %s" % (name, h[:8], hashlib.md5(out).hexdigest()[:8]))


if __name__ == "__main__":
    main()
