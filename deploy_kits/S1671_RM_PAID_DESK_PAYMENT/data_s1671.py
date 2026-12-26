#!/usr/bin/env python3
"""data_s1671.py -- S1671_RM_PAID_DESK_PAYMENT, the data step, beside the app (the REAL app loaded, as rm.py --sync does):
    python3 -B data_s1671.py <assets.db> [--app <the app folder>] [--dry] [--undo]
Every R&M job already marked Paid gets the desk's payment for its paper(s) once, by the same code a save runs (rm_pay.sync_all);
a re-run writes nothing. --undo voids every payment R&M wrote (kept on record, audited) -- the desk then reads those papers as it
did before the kit. --dry: everything worked out and rolled back. Prints job numbers, paper stamps and amounts only."""
import os
import sys

DB = sys.argv[1]
APPD = sys.argv[sys.argv.index("--app") + 1] if "--app" in sys.argv else os.path.dirname(os.path.abspath(DB))
DRY, UNDO = "--dry" in sys.argv, "--undo" in sys.argv
os.environ["ASSETS_DB"] = DB
sys.path.insert(0, APPD)
os.chdir(APPD)
import asset_register as A                                           # noqa: E402
from flask import g                                                  # noqa: E402

RM, SD = sys.modules.get("rm"), sys.modules.get("sorting_desk")
if RM is None or not hasattr(RM, "_s1671_mod") or SD is None:
    print("S1671 data step NOT run: the S1671 rm.py (or the sorting desk) is not mounted in the app -- nothing written")
    sys.exit(1)
with A.app.test_request_context():
    g.user = {"id": None, "username": "s1671", "display_name": "S1671 (install)", "role": "owner", "active": 1}
    db = A.get_db()
    M = RM._s1671_mod()
    M.ensure(db)
    if UNDO:
        now, n = M._now(SD), 0
        for o in db.execute("SELECT * FROM rm_desk_pay WHERE voided_at='' ORDER BY id").fetchall():
            p = M._pay(db, o["payment_id"])
            if p is not None and not p["voided_at"]:
                M._void(SD, db, p, "S1671 undone", "S1671 (undo)", now)
                n += 1
            db.execute("UPDATE rm_desk_pay SET voided_at=?, voided_by=?, why=? WHERE id=?", (now, "S1671 (undo)", "S1671 undone", o["id"]))
        print("S1671 data step UNDONE: %d payment(s) R&M wrote voided (kept on record)" % n)
    else:
        r = RM._s1671(db)
        if r is None or r.get("failed"):
            db.rollback()
            print("S1671 data step FAILED (%s) -- nothing written" % (r,))
            sys.exit(1)
        lines = []
        for o in db.execute("SELECT * FROM rm_desk_pay WHERE voided_at='' ORDER BY job_id").fetchall():
            p = M._pay(db, o["payment_id"])
            st = [RM._stamp(SD._row(db, b)) for b in sorted(SD._s560_pay_bills(db, p["id"]))]
            lines.append("%s -> %s %s %s" % (RM.job_no(o["job_id"]), ",".join(st), RM.rs(p["amount"]), p["mode"]))
        print("S1671 data step: %d payment(s) written, %d changed, %d voided; R&M payments on the desk now: %s"
              % (r["made"], r["changed"], r["voided"], "; ".join(lines) or "none"))
    if DRY:
        db.rollback()
        print("(dry: nothing written)")
    else:
        db.commit()
