#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""resync_s1000.py -- S1000_STOCK_RETURN_NAME: the ONE-TIME re-sync of the days whose bills NOW match STOCK (the name field).
  python3 resync_s1000.py plan  FINDIR DB      -- read only: every pharmacy day since 01-Nov whose STOCK bills differ old -> new
  python3 resync_s1000.py apply FINDIR DB      -- the unapproved ones through day_resync.noncash_day (the existing re-sync path);
                                                  Darpan's stored handover of that day re-decided through darpan_kal._decide
                                                  (the path every save takes); ONE audit_log row per day (action s1000_resync)
  python3 resync_s1000.py undo  FINDIR DB      -- every s1000_resync row not yet undone: its rows out, Darpan's day as it was
A day APPROVED or LOCKED by the owner is never touched: it is listed.  Prints dates, bill numbers and rupees only -- never a name,
a mobile or a clinic ID.  Last line: RESYNC <mode> ok=1 ..."""
import datetime as dt
import json
import os
import sqlite3
import sys

KIT = "S1000_STOCK_RETURN_NAME"
VIA = "S1000 re-sync"
WHO = "S1000_STOCK_RETURN_NAME"
SINCE = os.environ.get("S1000_SINCE") or "2026-11-01"   # the walk confines itself to its made-up 2099 days
UNIT = "medical"
OPEN = ("submitted", "draft")
ACT, ACT_UNDO = "s1000_resync", "s1000_resync_undo"


def rs(p):
    return "Rs %s" % "{:,}".format(int(p or 0) // 100)


def now_iso():
    return dt.datetime.now().replace(microsecond=0).isoformat()


def has(con, t):
    return con.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table','view') AND name=?", (t,)).fetchone() is not None


def rows(con, table, where, args):
    if not has(con, table):
        return []
    cur = con.execute("SELECT * FROM %s WHERE %s ORDER BY rowid" % (table, where), args)
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def kal_scope(iso, eid):
    """Darpan's stored handover of one day: every row _decide may write (the day, the owed-back row, the [kal] movement, its cover,
    the reason checks, the S879 mark)."""
    return [("darpan_kal_day", "unit=? AND business_date=?", (UNIT, iso)),
            ("darpan_kal_owed", "unit=? AND business_date=?", (UNIT, iso)),
            ("cash_movement", "day_entry_id=? AND reference LIKE ?", (eid, "[kal] %s ->%%" % iso)),
            ("cash_handover_cover", "unit=? AND covers_date=?", (UNIT, iso)),
            ("darpan_kal_check", "unit=? AND business_date=?", (UNIT, iso)),
            ("darpan_kal_s879", "unit=? AND business_date=?", (UNIT, iso))]


def kal_snap(con, iso, eid):
    return {t: rows(con, t, w, a) for t, w, a in kal_scope(iso, eid)}


def kal_restore(con, iso, eid, before):
    for t, w, a in kal_scope(iso, eid):
        if not has(con, t):
            continue
        con.execute("DELETE FROM %s WHERE %s" % (t, w), a)
        for r in before.get(t, []):
            ks = list(r)
            con.execute("INSERT INTO %s (%s) VALUES (%s)" % (t, ",".join(ks), ",".join("?" * len(ks))), [r[k] for k in ks])


def survey(con, sa):
    """[(day_entry row, added {(d,b):kind}, lost {(d,b):kind})] -- the days whose STOCK bills differ between S982's rule and the
    name field."""
    out = []
    for e in con.execute("SELECT id, business_date, status FROM day_entry WHERE unit=? AND business_date>=? ORDER BY business_date",
                         (UNIT, SINCE)).fetchall():
        new = sa.stock_bills(con, UNIT, e["business_date"], e["business_date"], True)
        old = sa.stock_bills(con, UNIT, e["business_date"], e["business_date"], False)
        add = {k: v for k, v in new.items() if k not in old}
        lost = {k: v for k, v in old.items() if k not in new}
        if add or lost:
            out.append((e, add, lost))
    return out


def amount_of(con, eid, iso, bill):
    r = con.execute("SELECT net_p FROM sale_bill WHERE unit=? AND business_date=? AND bill_no=?", (UNIT, iso, bill)).fetchone() \
        if has(con, "sale_bill") else None
    if r is not None:
        return int(r[0] or 0)
    for raw, amt in con.execute("SELECT raw_text, amount_p FROM sale_item_review WHERE day_entry_id=?", (eid,)):
        try:
            j = json.loads(raw or "{}")
        except ValueError:
            j = {}
        if isinstance(j, dict) and str(j.get("bill_no") or "").strip().upper() == bill:
            return int(amt or 0)
    return None


def main(argv):
    mode, fin, db = argv[1], os.path.abspath(argv[2]), os.path.abspath(argv[3])
    sys.path[:] = [fin] + [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
    os.environ["FINANCE_DB"] = db
    con = sqlite3.connect(db, timeout=60)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA busy_timeout=60000")
    if mode == "undo":                                  # reads its own audit rows only: runs on any files
        return undo(con)
    import stock_adj as sa
    if not hasattr(sa, "KIT_S1000"):
        print("RESYNC %s ok=0 stock_adj.py is not S1000's" % mode)
        return 2
    import day_resync as dr
    sv = survey(con, sa)
    hw, pw = dr.words(con, "noncash.home_words", dr.HOME_DEFAULT), dr.words(con, "noncash.proc_words", dr.PROC_DEFAULT)
    n_open = n_appr = n_done = n_lost = 0
    if mode == "apply" and not sa.field_on(con):
        print("RESYNC apply ok=1 the setting %s is 0 (S982 exactly) -- nothing done" % sa.FIELD_KEY)
        return 0
    for e, add, lost in sv:
        iso, eid, st = e["business_date"], e["id"], e["status"]
        words = ["%s %s %s" % (b, k, rs(abs(amount_of(con, eid, iso, b) or 0))) for (d, b), k in sorted(add.items())]
        for (d, b), k in sorted(lost.items()):
            n_lost += 1
            print("  LOST      %s  %s %s is no longer STOCK (a clinic ID on the bill) -- its row stays; a person decides" % (iso, b, k))
        if not add:
            continue
        if st not in OPEN:
            n_appr += 1
            print("  APPROVED  %s  (%s) %s -- NOT changed; the owner decides" % (iso, st, " · ".join(words)))
            continue
        n_open += 1
        if mode != "apply":
            v, line = dr.noncash_day(con, e, hw, pw, apply=False)
            print("  WOULD     %s  (%s) newly STOCK: %s | %s %s" % (iso, st, " · ".join(words), v, line.split("  ", 1)[-1][:160]))
            continue
        con.execute("BEGIN IMMEDIATE")
        try:
            # S2 (cold review): the status read again INSIDE the transaction -- a day approved since the survey is listed, never touched
            st2 = con.execute("SELECT status FROM day_entry WHERE id=?", (eid,)).fetchone()
            if st2 is None or st2[0] not in OPEN:
                con.rollback()
                n_open -= 1
                n_appr += 1
                print("  APPROVED  %s  (%s since the survey) %s -- NOT changed; the owner decides" % (
                    iso, st2[0] if st2 else "gone", " · ".join(words)))
                continue
            mx_nc = con.execute("SELECT COALESCE(MAX(id),0) FROM day_noncash_bill").fetchone()[0]
            mx_ad = con.execute("SELECT COALESCE(MAX(id),0) FROM cash_adjustment").fetchone()[0]
            v, line = dr.noncash_day(con, e, hw, pw, apply=True, commit=False, via=VIA)
            nc = rows(con, "day_noncash_bill", "day_entry_id=? AND id>?", (eid, mx_nc))
            ad = rows(con, "cash_adjustment", "day_entry_id=? AND id>?", (eid, mx_ad))
            # S1 (cold review): the half-hourly day_resync may have booked the newly matched bills itself between the files being
            # placed and this re-sync.  Those rows are claimed here too (once: never when an earlier S1000 row of the day stands),
            # so the undo returns the day to S982's books whoever wrote them.
            claimed = claimed_days(con)
            raced = []
            if eid not in claimed:
                ids_nc, ids_ad = {r["id"] for r in nc}, {r["id"] for r in ad}
                for (d, b), k in sorted(add.items()):
                    for r in rows(con, "day_noncash_bill", "day_entry_id=? AND UPPER(bill_no)=?", (eid, b)):
                        if r["id"] not in ids_nc and sa.is_stock_row(r.get("head"), r.get("head_text")):
                            nc.append(r); ids_nc.add(r["id"]); raced.append(b)
                    for r in rows(con, "cash_adjustment", "day_entry_id=? AND reason LIKE ?", (eid, sa.ADJ_WORD + b + ":%")):
                        if r["id"] not in ids_ad:
                            ad.append(r); ids_ad.add(r["id"]); raced.append(b)
            kal = None
            try:
                import darpan_kal as dk
                row = dk._row(con, iso)
                if row and row.get("handed_p") is not None:
                    calc = dk.compute_day(con, iso)
                    # S1: re-decided whenever the stored expected figure is not the books' own, whoever wrote the rows
                    if (nc or ad) or row.get("expected_p") != calc.get("expected_p"):
                        before = kal_snap(con, iso, eid)
                        dk._decide(con, iso, calc, row, WHO)
                        kal = dict(before=before, after=kal_snap(con, iso, eid), expected_before_p=row.get("expected_p"),
                                   expected_after_p=calc.get("expected_p"))
            except ImportError:
                kal = None
            if nc or ad or kal:
                con.execute("INSERT INTO audit_log (table_name, row_id, action, before_json, after_json, by_whom, at) "
                            "VALUES ('day_entry', ?, ?, ?, ?, ?, ?)",
                            (eid, ACT, json.dumps(dict(kal_before=(kal or {}).get("before")), default=str),
                             json.dumps(dict(kit=KIT, date=iso, noncash=nc, adjustments=ad, kal=kal, booked_before=sorted(set(raced))),
                                        default=str), WHO, now_iso()))
                n_done += 1
            con.commit()
        except Exception:
            con.rollback()
            raise
        kw = "" if not kal else " | Darpan's stored handover re-decided: expected %s -> %s" % (
            rs(kal["expected_before_p"]), rs(kal["expected_after_p"]))
        rw = "" if not raced else " | already booked by the half-hourly re-sync: %s (claimed for the undo)" % ", ".join(sorted(set(raced)))
        print("  %-9s %s  %s%s%s" % ("ADDED" if (nc or ad or kal) else v, iso, line.split("  ", 1)[-1][:180], kw, rw))
    print("RESYNC %s ok=1 days=%d unapproved=%d approved_listed=%d written=%d lost=%d" % (
        mode, len(sv), n_open, n_appr, n_done, n_lost))
    return 0


def claimed_days(con):
    """day_entry ids holding an S1000 re-sync row not yet undone."""
    done = {int(json.loads(r[0] or "{}").get("of", 0)) for r in con.execute("SELECT after_json FROM audit_log WHERE action=?", (ACT_UNDO,))}
    return {r[1] for r in con.execute("SELECT id, row_id FROM audit_log WHERE action=?", (ACT,)) if r[0] not in done}


def undo(con):
    done = {int(json.loads(r[0] or "{}").get("of", 0)) for r in con.execute("SELECT after_json FROM audit_log WHERE action=?", (ACT_UNDO,))}
    n = kept = 0
    for a in con.execute("SELECT id, row_id, after_json FROM audit_log WHERE action=? ORDER BY id DESC", (ACT,)).fetchall():
        if a["id"] in done:
            continue
        j = json.loads(a["after_json"] or "{}")
        iso, eid = j.get("date"), a["row_id"]
        st = con.execute("SELECT status FROM day_entry WHERE id=?", (eid,)).fetchone()
        if st is None or st[0] not in OPEN:
            kept += 1
            print("  KEPT      %s  approved since the re-sync (%s) -- not undone; a person decides" % (iso, st[0] if st else "gone"))
            continue
        con.execute("BEGIN IMMEDIATE")
        try:
            out = []
            for t, key in (("day_noncash_bill", "noncash"), ("cash_adjustment", "adjustments")):
                for r in j.get(key) or []:
                    cur = rows(con, t, "id=?", (r["id"],))
                    if cur and {k: str(v) for k, v in cur[0].items()} == {k: str(v) for k, v in r.items()}:
                        con.execute("DELETE FROM %s WHERE id=?" % t, (r["id"],))
                        out.append("%s %s" % (t, r.get("bill_no") or str(r.get("reason") or "")[:30]))
                    else:
                        out.append("%s id %s changed or gone -- left" % (t, r["id"]))
            kal = j.get("kal")
            if kal:
                now = kal_snap(con, iso, eid)
                if json.loads(json.dumps(now, default=str)) == kal["after"]:
                    kal_restore(con, iso, eid, kal["before"])
                    out.append("Darpan's stored handover as it was")
                else:
                    out.append("Darpan's stored handover changed since -- left as it is")
            con.execute("INSERT INTO audit_log (table_name, row_id, action, before_json, after_json, by_whom, at) VALUES ('day_entry', ?, ?, ?, ?, ?, ?)",
                        (eid, ACT_UNDO, None, json.dumps(dict(kit=KIT, of=a["id"], date=iso, undone=out)), WHO, now_iso()))
            con.commit()
        except Exception:
            con.rollback()
            raise
        n += 1
        print("  UNDONE    %s  %s" % (iso, " · ".join(out)))
    print("RESYNC undo ok=1 undone=%d kept=%d" % (n, kept))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
