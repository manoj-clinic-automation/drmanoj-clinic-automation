#!/usr/bin/env python3
# =============================================================================================================================
#  names_learn.py · kit S1104_NAMES_LEARNER (06-Dec-2026, Sanjeevni session 618) · S617_BUILD_SEQUENCE item SJ-1 · F-1992
#
#  The bill-name learner (item_check.learn, S454 11.2) lives inside purchase_app.sarvam_compare, which runs only when a page that
#  calls it is opened (his Sarvam / items pages, the trial summary while purchase.sarvam_trial_until had not passed -- 02-Dec).
#  This job runs that same function on a schedule -- 00:05 (after the 23:59 rematch links the day's scans, before the 00:12
#  order book and the 00:20 nightly check) and 18:05 -- so every linked scan is compared and every learnable printed name is
#  learnt whether or not anyone opens a page. Nothing new is decided here: purchase_app.py is not touched (step 5's list).
#  Writes: what sarvam_compare writes (purchase_sarvam_check, s454_item_name) + one heartbeat setting names.learn_last.
#  S1107 (06-Dec, SJ-2): after the learn, the map's six new columns are filled (bill_name.fill: item key, certainty, source, times
#  seen, first / last seen) -- the first run after install is the backfill of every linked paper since 10-Oct (item_check WIDE_FROM).
#  Run:  python3 names_learn.py      (FINANCE_DB, ASSETS_DB, SPINE_DB for a walk)
# =============================================================================================================================
import datetime as dt
import json
import os
import sqlite3
import sys

KIT_S1104 = "S1104_NAMES_LEARNER"
HERE = os.path.dirname(os.path.abspath(__file__))
HEART = "names.learn_last"
KIT_S1107 = "S1107_BILL_NAME_MAP"


def now_iso():
    return dt.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def counts(con):
    def one(sql):
        try:
            return int(con.execute(sql).fetchone()[0] or 0)
        except sqlite3.Error:
            return 0
    return dict(names=one("SELECT COUNT(*) FROM s454_item_name"), checks=one("SELECT COUNT(*) FROM purchase_sarvam_check"),
                links=one("SELECT COUNT(*) FROM purchase_scan_link"),
                unchecked=one("SELECT COUNT(*) FROM purchase_scan_link l WHERE NOT EXISTS (SELECT 1 FROM purchase_sarvam_check s "
                              "WHERE s.asset_bill_id=l.asset_bill_id AND s.bill_id=l.bill_id)"))


def heartbeat(con, d):
    try:
        con.execute("CREATE TABLE IF NOT EXISTS setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
        con.execute("INSERT INTO setting (key, value, note) VALUES (?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                    (HEART, json.dumps(d, sort_keys=True), "S1104: the names learner's last run (written by names_learn.py)"))
        con.commit()
    except sqlite3.Error:
        pass


def map_fill(con):
    """S1107: bill_name.fill with the evidence spine (SPINE_DB). Never stops the learner: an error is reported in the heartbeat."""
    try:
        import bill_name as BN                                # noqa: PLC0415 -- beside this file
        import item_name as IN                                # noqa: PLC0415
        sp = IN.Spine(os.environ.get("SPINE_DB") or None)
        try:
            f = BN.fill(con, sp)
            f["seen"] = int(con.execute("SELECT COUNT(*) FROM s454_item_name_seen").fetchone()[0] or 0)
            f["spine"] = bool(sp.ok)
            return f
        finally:
            sp.close()
    except Exception as e:                                    # noqa: BLE001
        return dict(error=repr(e)[:160])


def run(con, pa):
    """One pass: sarvam_compare (compare every linked scan not yet compared, then learn). Returns the result dict."""
    pa._ensure(con)
    before = counts(con)
    acon = pa._assets_con()
    if acon is None:
        r = dict(at=now_iso(), ok=False, why="the asset app's database is not reachable", **{"names_total": before["names"]})
        heartbeat(con, r)
        return r
    acon.close()
    n = pa.sarvam_compare(con)
    after = counts(con)
    r = dict(at=now_iso(), ok=True, compared=int(n or 0), names_new=after["names"] - before["names"], names_total=after["names"],
             links=after["links"], unchecked=after["unchecked"], map=map_fill(con))
    heartbeat(con, r)
    return r


def main(argv):
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import purchase_app as pa                                 # noqa: PLC0415 -- beside this file
    pa._assets_db = os.environ.get("ASSETS_DB", pa._assets_db)
    con = sqlite3.connect(os.environ.get("FINANCE_DB", os.path.join(HERE, "finance.db")), timeout=60)
    con.row_factory = sqlite3.Row
    try:
        r = run(con, pa)
    finally:
        con.close()
    if r.get("ok"):
        print("S1104 learn %s: compared %d . names learnt +%d (map %d) . links %d, not compared %d"
              % (r["at"], r["compared"], r["names_new"], r["names_total"], r["links"], r["unchecked"]))
        m = r.get("map") or {}
        if "error" in m:
            print("S1107 map: NOT filled -- %s" % m["error"])
        else:
            print("S1107 map: rows %d . keyed %d (no key %d) . changed %d . papers seen %d%s"
                  % (m["rows"], m["keyed"], m["no_key"], m["changed"], m["seen"], "" if m.get("spine") else " . SPINE NOT READ"))
    else:
        print("S1104 learn %s: %s -- nothing compared (map %d)" % (r["at"], r["why"], r["names_total"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
