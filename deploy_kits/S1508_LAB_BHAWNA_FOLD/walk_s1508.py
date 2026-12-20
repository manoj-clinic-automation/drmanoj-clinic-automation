#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1508.py <folder with the NEW lab files> <folder with the OLD lab files> <finance folder> <the lab folder> <scratch folder>
S1508_LAB_BHAWNA_FOLD (NK Pathology, session 744, 20-Dec-2026). lab_bhawna.py folded: old beside new, each mounted whole on its own
copy of <lab folder>/lab.db, the clock frozen alike: Dr Bhawna's home feed and the lab staff's feed as five logins each, the report
page, the off-time box and 'Called' -- every answer and every row alike. Then four mutants of the new file. Prints digests only.
Last lines: MUTANTS red/n . WALK equal/cases."""
import datetime as dt
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
OWN = ("lab_sample", "lab_event", "lab_match", "staff_balance", "lab_ps", "lab_book", "lab_slip_cancel", "lab_alert", "lab_bal", "lab_booking")


def run(folder, fin, lab, out, fixed):
    tmp = os.path.dirname(out)
    db = os.path.join(tmp, os.path.basename(out) + ".db")
    os.makedirs(os.path.join(tmp, "dth_" + os.path.basename(out)), exist_ok=True)
    a = sqlite3.connect("file:%s?mode=ro" % os.path.join(lab, "lab.db"), uri=True, timeout=30)
    b = sqlite3.connect(db)
    a.backup(b)
    a.close()
    b.close()
    fdb = os.environ.get("FIN_DB", os.path.join(fin, "finance.db"))
    os.environ.update(LAB_HOME=tmp, LAB_DB=db, LAB_DTH_DB=os.path.join(tmp, "dth_" + os.path.basename(out), "lab.db"), FIN_DB=fdb,
                      LAB_PUSH_STUB=os.path.join(tmp, "p.jsonl"), LAB_DISC_SINCE="off", LAB_DELTA_SPAWN="0",
                      LAB_MASTERS_SRC=os.environ.get("LAB_MASTERS_SRC", os.path.join(lab, "masters", "masters_sources.json")))
    os.environ.setdefault("HOME_FRAME", "/root/portal/home_frame.py")
    sys.path.insert(0, fin)
    sys.path.insert(0, folder)
    f = sqlite3.connect("file:%s?mode=ro" % fdb, uri=True, timeout=10, check_same_thread=False)
    WHO = {"user": ""}
    fa = type(sys)("finance_app")
    fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
    sys.modules["finance_app"] = fa
    from flask import Flask
    import lab_journey as J
    F = dt.datetime.fromisoformat(fixed)
    J.now = lambda: F
    import lab_door
    app = Flask("w1508")
    lab_door.init(app, lambda: f)
    cl = app.test_client()
    res = {}

    def tap(case, u, body):
        WHO["user"] = u
        try:
            r = cl.post("/finance/lab/j/api", json=body)
            j = r.get_json(silent=True)
            res[case] = "%s %s" % (r.status_code, hashlib.md5(json.dumps(j, sort_keys=True, default=str).encode()).hexdigest()[:12])
        except Exception as ex:                                            # noqa: BLE001
            res[case] = "raised %s" % type(ex).__name__

    def get(case, u, p):
        WHO["user"] = u
        try:
            r = cl.get(p)
            res[case] = "%s %s" % (r.status_code, hashlib.md5(r.get_data()).hexdigest()[:12])
        except Exception as ex:                                            # noqa: BLE001
            res[case] = "raised %s" % type(ex).__name__
    for u in ("bhawna", "manoj", "shivani", "sukhveer", ""):
        get("her home's feed as " + (u or "nobody"), u, "/finance/lab/api/bhawna_home")
    for u, q in (("sukhveer", ""), ("ranjit", ""), ("manoj", "?as=sukhveer"), ("bhawna", ""), ("", "")):
        get("the lab staff's feed as " + (u or "nobody") + q, u, "/finance/lab/api/staff_home" + q)
    get("the report page", "bhawna", "/finance/lab/report?k=x|y")
    WHO["user"] = "sukhveer"
    for case, body in (("off-time box", {"ipd": "1234"}), ("off-time box, no IPD", {})):
        r = cl.post("/finance/lab/api/offtime", json=body)
        res[case] = "%s %s" % (r.status_code, hashlib.md5(json.dumps(r.get_json(silent=True), sort_keys=True).encode()).hexdigest()[:12])
    WHO["user"] = "bhawna"
    r = cl.post("/finance/lab/api/bhawna_called", json={"bkey": "x|y", "rid": 1})
    res["called"] = "%s %s" % (r.status_code, hashlib.md5(r.get_data()).hexdigest()[:12])
    c = sqlite3.connect(db)
    for t in OWN:
        if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone():
            res["rows of " + t] = hashlib.md5(json.dumps(c.execute("SELECT * FROM %s ORDER BY 1" % t).fetchall(), default=str).encode()).hexdigest()[:12]
    c.close()
    res["_n"] = "her feed, the staff's feed, the off-time box"
    with open(out, "w") as fh:
        json.dump(res, fh, sort_keys=True)
    for p in (db, db + "-wal", db + "-shm"):
        try:
            os.remove(p)
        except OSError:
            pass


MUTANTS = (
    ("m1 home_data: S1334's balance line", '        d["balance"] = J.bal_line(c)', '        d["balance"] = None'),
    ("m2 home_data: S1408's sugar", '        d["sugar"] = W.sugar_counts()', '        d["sugar"] = None'),
    ("m3 attach: S1338's staff feed", '    bp.add_url_rule(API_STAFF, "s1338_staff_home", api_staff)              # was S1338', '    pass'),
    ("m4 attach: S1338's off-time box", '    bp.add_url_rule(API_OFFTIME, "s1338_offtime", api_offtime, methods=["POST"])', '    pass'),
)


def one(folder, fin, lab, tmp, tag, fixed):
    out = os.path.join(tmp, tag)
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "--run", folder, fin, lab, out, fixed],
                       capture_output=True, text=True, timeout=900, env=dict(os.environ, PYTHONHASHSEED="1508"))
    if not os.path.isfile(out):
        print("RED %s did not run: %s" % (tag, (p.stderr or p.stdout).strip()[-400:]))
        return None
    return json.load(open(out))


def main():
    if sys.argv[1:2] == ["--run"]:
        return run(*sys.argv[2:7])
    NEW, OLD, FIN, LAB, TMP = (os.path.abspath(x) for x in sys.argv[1:6])
    os.makedirs(TMP, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="w1508_", dir=TMP)
    os.chmod(tmp, 0o700)
    fixed = dt.datetime.now(IST).replace(hour=16, minute=5, second=0, microsecond=0).isoformat()
    o, n = one(OLD, FIN, LAB, tmp, "old", fixed), one(NEW, FIN, LAB, tmp, "new", fixed)
    if o is None or n is None:
        print("WALK 0/1")
        return
    cases = [k for k in o if not k.startswith("_")]
    eq = 0
    for k in cases:
        if o[k] == n.get(k):
            eq += 1
        else:
            print("RED %s: old %s | new %s" % (k, o[k], n.get(k)))
    src = open(os.path.join(NEW, "lab_bhawna.py"), encoding="utf-8").read()
    pick = os.environ.get("W1508_MUTANTS", "1")
    chosen = [m for m in MUTANTS if pick == "1" or m[0].split()[0] in pick.split(",")] if pick != "0" else []
    red, same = 0, []
    for tag, a, b in chosen:
        if src.count(a) != 1:
            print("RED mutant %s: its anchor is not in the new file once" % tag)
            continue
        md = os.path.join(tmp, "dir_" + tag.split()[0])
        shutil.copytree(NEW, md, ignore=shutil.ignore_patterns("__pycache__", "*.db", "*.bak*"))
        open(os.path.join(md, "lab_bhawna.py"), "w", encoding="utf-8").write(src.replace(a, b))
        m = one(md, FIN, LAB, tmp, tag.split()[0], fixed)
        if m is not None and any(o[k] != m.get(k) for k in cases):
            red += 1
        else:
            same.append(tag.split()[0])
    if chosen:
        print("MUTANTS %d/%d red%s" % (red, len(chosen), "; equivalent on this data: " + ", ".join(same) if same else ""))
    shutil.rmtree(tmp, ignore_errors=True)
    print("WALK %d/%d (%s)" % (eq, len(cases), o.get("_n")))


if __name__ == "__main__":
    main()
