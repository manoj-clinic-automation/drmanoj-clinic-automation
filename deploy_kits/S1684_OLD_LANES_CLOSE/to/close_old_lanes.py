#!/usr/bin/env python3
"""close_old_lanes.py -- kit S1684_OLD_LANES_CLOSE (the parent, S799, 26-Dec-2026; D12_PARENT_REVIEW §3 C; his YES 21:03 IST).

ONE data step on finance.db, his word first (given): the old lanes nothing works any more are closed WITH A REASON, never deleted.
  recon_exception  kind 'return_flagged', status 'open'  -> 'resolved', resolution: superseded by the Returns desk and the approvals queue
  recon_exception  kind 'clinic_holiday', status 'open'  -> 'resolved', resolution: no counter sheet on an off day
  clinic_money_flag code 'not_filled' on a SUNDAY, still live (open / explained / cannot / to_owner) -> 'reconciled' (sync_flags never
                   re-opens a reconciled flag), owner_note: no counter sheet on an off day
Left alone: the September-October total_diff / not_filled flags (his word not given), docterz_vs_upi (his parking, D996).

    python3 close_old_lanes.py --dry  [db]     what it would close (counts and days only)
    python3 close_old_lanes.py --apply [db] <undo.json>   one transaction; writes the undo file FIRST (ids and the old values)
    python3 close_old_lanes.py --undo [db] <undo.json>    puts every changed row back as it was, if no one changed it since
No patient data is read or printed: ids, kinds, codes, days and counts."""
import datetime as dt
import json
import os
import sqlite3
import sys

BY = "owner word 26-Dec 21:03 (S1684)"
WHY = {"return_flagged": "superseded by the Returns desk and the approvals queue (D12, S1684)",
       "clinic_holiday": "no counter sheet on an off day (D12, S1684)"}
FLAG_WHY = "no counter sheet on an off day (D12, S1684)"
LIVE = ("open", "explained", "cannot", "to_owner")


def now():
    return (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)).strftime("%Y-%m-%dT%H:%M:%S")


def pick(con):
    rx = [dict(zip(("id", "kind", "business_date", "status", "resolution", "closed_by", "closed_at"), r)) for r in con.execute(
        "SELECT id, kind, business_date, status, resolution, closed_by, closed_at FROM recon_exception WHERE status='open' AND kind IN "
        "('return_flagged','clinic_holiday') ORDER BY id")]
    fl = [dict(zip(("id", "business_date", "status", "reconciled_by", "reconciled_at", "owner_note"), r)) for r in con.execute(
        "SELECT id, business_date, status, reconciled_by, reconciled_at, owner_note FROM clinic_money_flag WHERE code='not_filled' AND status IN "
        "(%s) ORDER BY id" % ",".join("?" * len(LIVE)), LIVE)]
    fl = [r for r in fl if dt.date.fromisoformat(r["business_date"][:10]).weekday() == 6]
    return rx, fl


def say(rx, fl):
    by = {}
    for r in rx:
        by.setdefault(r["kind"], []).append(r["business_date"])
    parts = ["%s %d (%s to %s)" % (k, len(v), min(v), max(v)) for k, v in sorted(by.items())]
    parts.append("Sunday not_filled %d (%s)" % (len(fl), ", ".join(r["business_date"] for r in fl)))
    return " . ".join(parts)


def main(a):
    mode = a[0] if a else ""
    db = a[1] if len(a) > 1 else "/root/finance/finance.db"
    con = sqlite3.connect(db, timeout=30)
    con.execute("PRAGMA busy_timeout=15000")
    if mode == "--dry":
        rx, fl = pick(con)
        print("DRY " + say(rx, fl))
        return 0
    if mode == "--apply" and len(a) > 2:
        undo = a[2]
        if os.path.exists(undo):
            print("REFUSED: %s exists -- already applied once (run --undo first, or read it)" % undo)
            return 2
        con.execute("BEGIN IMMEDIATE")
        rx, fl = pick(con)
        with open(undo, "w", encoding="utf-8") as fh:
            json.dump({"at": now(), "recon_exception": rx, "clinic_money_flag": fl}, fh)
        os.chmod(undo, 0o600)
        t = now()
        for r in rx:
            con.execute("UPDATE recon_exception SET status='resolved', resolution=?, closed_by=?, closed_at=? WHERE id=? AND status='open'",
                        (WHY[r["kind"]], BY, t, r["id"]))
        for r in fl:
            con.execute("UPDATE clinic_money_flag SET status='reconciled', reconciled_by=?, reconciled_at=?, owner_note=? WHERE id=? AND status=?",
                        (BY, t.replace("T", " "), FLAG_WHY, r["id"], r["status"]))
        con.commit()
        rx2, fl2 = pick(con)
        print("APPLIED " + say(rx, fl) + " . left open of these: %d" % (len(rx2) + len(fl2)))
        return 0 if not rx2 and not fl2 else 1
    if mode == "--undo" and len(a) > 2:
        with open(a[2], encoding="utf-8") as fh:
            u = json.load(fh)
        con.execute("BEGIN IMMEDIATE")
        n = 0
        for r in u["recon_exception"]:
            n += con.execute("UPDATE recon_exception SET status=?, resolution=?, closed_by=?, closed_at=? WHERE id=? AND closed_by=?",
                             (r["status"], r["resolution"], r["closed_by"], r["closed_at"], r["id"], BY)).rowcount
        for r in u["clinic_money_flag"]:
            n += con.execute("UPDATE clinic_money_flag SET status=?, reconciled_by=?, reconciled_at=?, owner_note=? WHERE id=? AND reconciled_by=?",
                             (r["status"], r["reconciled_by"], r["reconciled_at"], r["owner_note"], r["id"], BY)).rowcount
        con.commit()
        print("UNDONE %d of %d row(s)" % (n, len(u["recon_exception"]) + len(u["clinic_money_flag"])))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
