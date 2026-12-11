#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""data_s1219.py -- S1219's data step (his words 20:48-20:53 11-Dec, D1363): the Medical PC to Sanjeevni and LAB UPS SMALL 2026 to NK
Pathology (F-2111); the extra battery place of a new UPS retired (F-2110); each statement payment made the PAPER's own payment through
the sorting desk's Save (F-2109). Through the app itself (supplier_statement.heal_s1219), under ONE write lock, as the first active
owner login; a second run changes nothing. Prints plain lines; the last one starts 'DATA: ' (or 'DATA FAILED: '). No patient detail:
machine names, a supplier's paper and amounts.

    ASSETS_DB=<assets.db> python3 -B data_s1219.py --app <the app folder> [--dry]
"""
import sys

ARGS = sys.argv[1:]
CHANGE_WORDS = ("moved to", "retired", "now the paper's own", "battery set moved", "battery place now")


def run(ar, dry=False):
    from flask import g
    ss = sys.modules.get("supplier_statement")
    if ss is None or not ss.MOUNTED or getattr(ss, "VERSION_S1219", "") != "S1219":
        return None, "supplier_statement.py S1219 is not mounted"
    with ar.app.test_request_context("/s1219/data"):
        db = ar.get_db()
        u = db.execute("SELECT * FROM users WHERE role='owner' AND active=1 ORDER BY id LIMIT 1").fetchone()
        if u is None:
            return None, "no owner login on this database"
        g.user = {"id": u["id"], "username": u["username"], "role": "owner", "display_name": "S1219 data step (his word 20:53 11-Dec)"}
        ss.ensure(db)
        db.commit()
        db.execute("BEGIN IMMEDIATE")
        try:
            rep = ss.heal_s1219(db)
            if dry:
                db.rollback()
            else:
                db.commit()
        except Exception as ex:                                      # noqa: BLE001
            db.rollback()
            return None, repr(ex)[:200]
    return rep, ""


def changes(rep):
    return [l for l in rep if any(w in l for w in CHANGE_WORDS)]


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
    print("DATA: %d change(s) . " % len(changes(rep)) + " . ".join(rep))
