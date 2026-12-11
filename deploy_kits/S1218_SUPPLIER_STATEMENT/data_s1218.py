#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""data_s1218.py -- S1218's data step: his 18:46 machine list (ten new machine records + manojz mapped onto the existing laptop
record) and B-0432 as a statement (its ten lines). Through the app itself (supplier_statement.seed), under ONE write lock, as the
first active owner login; a second run changes nothing. Prints plain lines; the last one starts 'DATA: ' (or 'DATA FAILED: ').
No patient detail anywhere: machine names, a supplier's bill numbers and amounts.

    ASSETS_DB=<assets.db> python3 -B data_s1218.py --app <the app folder> [--dry]
"""
import sys

ARGS = sys.argv[1:]


def run(ar, dry=False):
    from flask import g
    ss = sys.modules.get("supplier_statement")
    if ss is None or not ss.MOUNTED:
        return None, "supplier_statement.py S1218 is not mounted"
    with ar.app.test_request_context("/s1218/data"):
        db = ar.get_db()
        u = db.execute("SELECT * FROM users WHERE role='owner' AND active=1 ORDER BY id LIMIT 1").fetchone()
        if u is None:
            return None, "no owner login on this database"
        g.user = {"id": u["id"], "username": u["username"], "role": "owner", "display_name": "S1218 data step (his OK 18:56 11-Dec)"}
        ss.ensure(db)
        db.execute("BEGIN IMMEDIATE")
        try:
            rep = ss.seed(db, who="S1218 data step", uid=u["id"])
            if dry:
                db.rollback()
            else:
                db.commit()
        except Exception as ex:                                      # noqa: BLE001
            db.rollback()
            return None, repr(ex)[:200]
    return rep, ""


if __name__ == "__main__":
    app = ARGS[ARGS.index("--app") + 1]
    sys.path.insert(0, app)
    import asset_register as AR                                      # noqa: E402
    rep, why = run(AR, "--dry" in ARGS)
    if rep is None:
        print("DATA FAILED: " + why)
        sys.exit(1)
    for line in rep:
        print("  " + line)
    print("DATA: " + " . ".join(rep))
