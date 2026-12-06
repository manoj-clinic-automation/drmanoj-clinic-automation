#!/usr/bin/env python3
# walk_s1104.py · kit S1104_NAMES_LEARNER -- on COPIES of the finance and asset databases, never the live ones.
#   python3 walk_s1104.py <finance dir> <finance copy.db> <assets copy.db> [--control]
# Runs the job exactly as cron will (python3 names_learn.py in the finance dir) and checks what it did.
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile

FIN, FDB, ADB = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv
PY = os.environ.get("WALK_PY", sys.executable)
_KD = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [FIN] + [x for x in sys.path if os.path.abspath(x or ".") not in (_KD, os.path.abspath(FIN))]   # the folder given, never the kit's own copy
TMP = tempfile.mkdtemp(prefix="w1104_")
RES = []


def ok(name, cond, note=""):
    RES.append((name, bool(cond)))
    print(("ok   " if cond else "RED  ") + name + ((" -- " + str(note)[:180]) if note else ""))


def fresh(tag):
    p = os.path.join(TMP, tag + ".db")
    shutil.copyfile(FDB, p)
    return p


def job(dbp, adb=ADB):
    env = dict(os.environ, FINANCE_DB=dbp, ASSETS_DB=adb, TZ="Asia/Kolkata", PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([PY, "-B", os.path.join(FIN, "names_learn.py")], cwd=FIN, env=env, capture_output=True, text=True, timeout=900)
    return r.returncode, (r.stdout.strip().splitlines() or [""])[-1], r.stderr[-300:]


def q(dbp, sql, a=()):
    c = sqlite3.connect(dbp)
    try:
        return c.execute(sql, a).fetchall()
    finally:
        c.close()


def names(dbp):
    return {(r[0], r[1]): r[2] for r in q(dbp, "SELECT supplier_norm, scan_norm, marg_item FROM s454_item_name")}


def others(dbp):
    out = {}
    for t in ("purchase_bill", "purchase_line", "purchase_scan_link", "purchase_scan_state", "purchase_order", "purchase_order_line", "order_book_line"):
        try:
            out[t] = q(dbp, "SELECT COUNT(*), COALESCE(MAX(rowid),0) FROM %s" % t)[0]
        except sqlite3.Error:
            out[t] = None
    return out


def step(name, fn):
    try:
        fn()
    except Exception as e:                                    # noqa: BLE001
        ok(name, False, "%s: %s" % (type(e).__name__, e))


BASE = names(FDB)


def n01():
    p = fresh("n01")
    c = sqlite3.connect(p)
    c.execute("INSERT INTO setting (key, value) VALUES ('purchase.sarvam_trial_until','2026-01-01') ON CONFLICT(key) DO UPDATE SET value=excluded.value")
    gone = c.execute("DELETE FROM purchase_sarvam_check WHERE asset_bill_id IN (SELECT asset_bill_id FROM purchase_scan_link WHERE linked_at >= '2026-12-01')").rowcount
    c.commit(); c.close()
    before = others(p)
    rc, line, err = job(p)
    left = q(p, "SELECT COUNT(*) FROM purchase_scan_link l WHERE NOT EXISTS (SELECT 1 FROM purchase_sarvam_check s WHERE s.asset_bill_id=l.asset_bill_id AND s.bill_id=l.bill_id)")[0][0]
    ok("N01 the trial date long past, the job still compares every linked scan (%d December checks taken away, back)" % gone,
       rc == 0 and line.startswith("S1104 learn ") and left == 0, line or err)
    ok("N02 nothing else written (bills, lines, links, scan states, orders, the order book)", others(p) == before)
    hb = q(p, "SELECT value FROM setting WHERE key='names.learn_last'")
    d = json.loads(hb[0][0]) if hb else {}
    ok("N03 the heartbeat names.learn_last says ok with its counts", d.get("ok") is True and d.get("unchecked") == 0 and d.get("names_total", 0) >= len(BASE), d)
    rc2, line2, _ = job(p)
    ok("N04 a second run: nothing new compared, nothing new learnt", rc2 == 0 and " compared 0 " in line2 and "+0 " in line2, line2)


def n05():
    p = fresh("n05")
    c = sqlite3.connect(p); c.execute("DELETE FROM s454_item_name"); c.commit(); c.close()
    rc, line, err = job(p)
    got = names(p)
    same = sum(1 for k, v in got.items() if BASE.get(k) == v)
    moved = [(k, BASE[k], v) for k, v in got.items() if k in BASE and BASE[k] != v]
    # a learnt name whose Marg line now carries another name (a Marg rename / Amir's correction since it was learnt) is relearnt on
    # Marg's CURRENT name -- right, not a clash. A clash = the old Marg name is still on that bill's current Marg lines.
    clash, renamed = [], []
    if moved:
        import item_check as IC                               # noqa: PLC0415 -- from the finance dir given
        c = sqlite3.connect(p); c.row_factory = sqlite3.Row
        bills = {(r[0], r[1]): r[2] for r in c.execute("SELECT supplier_norm, scan_norm, bill_id FROM s454_item_name")}
        o = sqlite3.connect(FDB); o.row_factory = sqlite3.Row
        obill = {(r[0], r[1]): r[2] for r in o.execute("SELECT supplier_norm, scan_norm, bill_id FROM s454_item_name")}
        for k, was, now in moved:
            b = c.execute("SELECT * FROM purchase_bill WHERE id=?", (obill.get(k),)).fetchone()
            cur = {x["item"] for x in IC.marg_lines(c, dict(b))} if b else set()
            (clash if was in cur else renamed).append("%s: %s -> %s" % (k[0][:12], was, now))
        c.close(); o.close()
    ok("N05 the map taken away: the job learns it again from the papers (%d of %d; %d on Marg's current name), no learnt name pointing elsewhere"
       % (same, len(BASE), len(renamed)), rc == 0 and len(BASE) and same >= 0.6 * len(BASE) and not clash,
       ("clash: " + " | ".join(clash)) if clash else ((" | ".join(renamed)) or line or err))


def n06():
    p = fresh("n06")
    if not BASE:
        ok("N06 a struck pair is never learnt again", False, "no learnt names in the copy"); return
    (sn, scn), mi = sorted(BASE.items())[0]
    c = sqlite3.connect(p)
    c.execute("CREATE TABLE IF NOT EXISTS s454_item_name_struck (supplier_norm TEXT, scan_norm TEXT, marg_item TEXT, struck_by TEXT, struck_at TEXT)")
    cols = [r[1] for r in c.execute("PRAGMA table_info(s454_item_name_struck)")]
    vals = dict(supplier_norm=sn, scan_norm=scn, marg_item=mi, struck_by="walk", struck_at="2026-12-06T00:00:00")
    use = [k for k in cols if k in vals]
    c.execute("INSERT INTO s454_item_name_struck (%s) VALUES (%s)" % (",".join(use), ",".join("?" * len(use))), [vals[k] for k in use])
    c.execute("DELETE FROM s454_item_name"); c.commit(); c.close()
    rc, line, err = job(p)
    ok("N06 a pair he struck is not learnt again", rc == 0 and (sn, scn) not in names(p) and len(names(p)) > 0, line or err)


def n07():
    p = fresh("n07")
    rc, line, err = job(p, adb=os.path.join(TMP, "no_such_assets.db"))
    ok("N07 the asset app's database not there: says so, exit 0, the map untouched", rc == 0 and "not reachable" in line and names(p) == BASE, line or err)


for n, f in (("N01", n01), ("N05", n05), ("N06", n06), ("N07", n07)):
    step(n, f)
shutil.rmtree(TMP, ignore_errors=True)
good = sum(1 for _, v in RES if v)
if CONTROL:
    print("CONTROL: %d/%d went red as they must" % (sum(1 for _, v in RES if not v), len(RES)))
else:
    print("S1104 walk %d/%d" % (good, len(RES)))
