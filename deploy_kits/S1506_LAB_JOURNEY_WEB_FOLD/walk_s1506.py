#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1506.py <folder with the NEW lab files> <folder with the OLD lab files> <finance folder> <the lab folder> <scratch folder>
S1506_LAB_JOURNEY_WEB_FOLD (NK Pathology, session 744, 20-Dec-2026). lab_journey_web.py folded: old beside new, each mounted whole
(the lab door) on its own copy of <lab folder>/lab.db, the clock frozen alike: the same 40 taps of every kit's actions on the one
POST door (/finance/lab/j/api) as four logins, in the same order, and the module list -- every answer and every row the taps wrote
must be alike. Then eight mutants of the new file (one folded part out each): each must answer differently somewhere, or is named
equivalent on this data. Prints case names, counts and digests only. Last lines: MUTANTS red/n . WALK equal/cases."""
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
    app = Flask("w1506")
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

    c = J.con()
    L = J.ledger(c)
    opn = [r["bkey"] for r in L["open"] if r["due"] > 3]
    old = [r["bkey"] for r in L["open"] if r.get("backlog")]
    sids = [r[0] for r in c.execute("SELECT id FROM lab_sample WHERE cancelled_at IS NULL ORDER BY id DESC LIMIT 3")]
    c.close()
    k = (opn + ["x|y"] * 4)[:4]
    o = (old + ["x|z"])[:1]
    s = (sids + [999999] * 3)[:3]
    T = [("pay part by reception", "shivani", {"a": "pay", "bk": k[0], "cash": 1, "from": "Patient"}),
         ("pay by a staff for", "shivani", {"a": "pay", "bk": k[1], "cash": 1, "from": "Vikki"}),
         ("pay as the desk", "bhawna", {"a": "pay", "bk": k[2], "upi": 2, "from": "Patient"}),
         ("pay too much", "shivani", {"a": "pay", "bk": k[3], "cash": 9999999}),
         ("pay by a lab login", "sukhveer", {"a": "pay", "bk": k[3], "cash": 1}),
         ("part ok all", "bhawna", {"a": "part_ok_all"}), ("part ok by reception", "shivani", {"a": "part_ok", "id": 1}),
         ("part no unknown", "manoj", {"a": "part_no", "id": 999999}),
         ("bk paid", "manoj", {"a": "bk", "bk": o[0], "k": "bk_paid"}), ("bk owed", "manoj", {"a": "bk", "bk": o[0], "k": "bk_owed", "staff": "Vikki"}),
         ("bk by the lab", "sukhveer", {"a": "bk", "bk": o[0], "k": "bk_paid"}), ("kept", "shivani", {"a": "kept", "sid": s[0]}),
         ("kept undo", "shivani", {"a": "kept", "sid": s[0], "undo": 1}),
         ("bal take", "shivani", {"a": "bal_take", "bk": k[0], "cash": 1}), ("bal take many", "shivani", {"a": "bal_take_many", "staff": "Vikki", "bks": k[:2]}),
         ("bal take many empty", "shivani", {"a": "bal_take_many"}), ("bal release", "shivani", {"a": "bal_release", "bk": k[1], "doc": "bhawna"}),
         ("bal release no doc", "shivani", {"a": "bal_release", "bk": k[1], "doc": "x"}),
         ("bal letgo by reception", "shivani", {"a": "bal_letgo", "bk": k[2], "reason": "made up"}),
         ("bal letgo by the desk", "bhawna", {"a": "bal_letgo", "bk": k[2], "reason": "made up reason"}),
         ("book now", "shivani", {"a": "book", "items": [], "slot": "now"}), ("book cancel unknown", "shivani", {"a": "book_cancel", "id": 999999}),
         ("save with a booking", "shivani", {"a": "save", "bk": 999999, "day": fixed[:10], "kind": "lab", "lab": "901"}),
         ("save", "shivani", {"a": "save", "day": fixed[:10], "kind": "lab", "lab": "902", "slip": "8250", "cash": 300}),
         ("save again", "shivani", {"a": "save", "day": fixed[:10], "kind": "lab", "lab": "902", "slip": "8250", "cash": 300}),
         ("save by the lab", "sukhveer", {"a": "save", "day": fixed[:10], "kind": "lab", "lab": "903"}),
         ("correct", "shivani", {"a": "correct", "id": s[1], "slip": "8251"}), ("cancel unknown", "shivani", {"a": "cancel", "id": 999999}),
         ("handover", "shivani", {"a": "handover", "id": s[2], "to": "मरीज़"}), ("still", "shivani", {"a": "still", "id": s[2]}),
         ("tap", "sukhveer", {"a": "tap", "id": s[0], "k": "lab_ok"}), ("seen", "bhawna", {"a": "seen", "id": 999999}),
         ("ps", "sukhveer", {"a": "ps", "place": "lab", "qty": 1}), ("place", "sukhveer", {"a": "place", "id": s[1], "lab": "Agilus"}),
         ("back", "sukhveer", {"a": "back", "id": s[1]}), ("made", "sukhveer", {"a": "made", "id": s[1]}),
         ("test is", "bhawna", {"a": "test_is", "id": s[0]}), ("slip cancel", "shivani", {"a": "slip_cancel", "slip": "8299"}),
         ("nobody", "", {"a": "pay", "bk": k[0], "cash": 1}), ("not json", "shivani", "x")]
    for case, u, body in T:
        tap(case, u, body)
    WHO["user"] = "manoj"
    r = cl.get("/finance/lab/api/modules")
    res["the module list"] = "%s %s" % (r.status_code, hashlib.md5(r.get_data()).hexdigest()[:12])
    for u, p in (("manoj", "/finance/lab/r/balance"), ("shivani", "/finance/lab/r/balance"), ("bhawna", "/finance/lab/r/balance"),
                 ("bhawna", "/finance/lab/payments"), ("bhawna", "/finance/lab/api/payments")):
        WHO["user"] = u
        r = cl.get(p)
        res[p + " as " + u] = "%s %s" % (r.status_code, hashlib.md5(r.get_data()).hexdigest()[:12])
    c = sqlite3.connect(db)
    for t in OWN:
        if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone():
            res["rows of " + t] = hashlib.md5(json.dumps(c.execute("SELECT * FROM %s ORDER BY 1" % t).fetchall(), default=str).encode()).hexdigest()[:12]
    c.close()
    res["_n"] = "%d open, %d old, %d samples" % (len(opn), len(old), len(sids))
    with open(out, "w") as fh:
        json.dump(res, fh, sort_keys=True)
    for p in (db, db + "-wal", db + "-shm"):
        try:
            os.remove(p)
        except OSError:
            pass


MUTANTS = (
    ("m1 api: S1342's payments", '    if a in ("pay", "part_ok", "part_no", "part_ok_all"):                 # was S1342', '    if False:'),
    ("m2 api: S1336's backlog taps", '    if a in ("bk", "kept"):                                               # was S1336', '    if False:'),
    ("m3 api: S1334's balance taps", '    if a in ("bal_take", "bal_take_many", "bal_release", "bal_letgo"):    # was S1334', '    if False:'),
    ("m4 api: S1297's bookings", '    if a in ("book", "book_cancel") or (a == "save" and j.get("bk")):     # was S1297', '    if False:'),
    ("m5 attach: S1342's pages", '    bp.add_url_rule(PAY_PAGE, "s1342_payments", payments_page)            # was S1342', '    pass'),
    ("m6 rec_tabs: S1334's Balance tab", '    return h[:i] + tab + h[i:] if i >= 0 else h', '    return h'),
    ("m7 rec_balance_page: S1336's link", '    if getattr(r, "status_code", 200) == 200 and may_backlog(u):          # was S1336', '    if False:'),
    ("m8 modules: S1343's day statement", '    mods.append({"id": "lab.day_statement"', '    mods.append if False else None; ({"id": "lab.day_statement"'),
)


def one(folder, fin, lab, tmp, tag, fixed):
    out = os.path.join(tmp, tag)
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "--run", folder, fin, lab, out, fixed],
                       capture_output=True, text=True, timeout=900, env=dict(os.environ, PYTHONHASHSEED="1506"))
    if not os.path.isfile(out):
        print("RED %s did not run: %s" % (tag, (p.stderr or p.stdout).strip()[-400:]))
        return None
    return json.load(open(out))


def main():
    if sys.argv[1:2] == ["--run"]:
        return run(*sys.argv[2:7])
    NEW, OLD, FIN, LAB, TMP = (os.path.abspath(x) for x in sys.argv[1:6])
    os.makedirs(TMP, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="w1506_", dir=TMP)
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
    src = open(os.path.join(NEW, "lab_journey_web.py"), encoding="utf-8").read()
    pick = os.environ.get("W1506_MUTANTS", "1")
    chosen = [m for m in MUTANTS if pick == "1" or m[0].split()[0] in pick.split(",")] if pick != "0" else []
    red, same = 0, []
    for tag, a, b in chosen:
        if src.count(a) != 1:
            print("RED mutant %s: its anchor is not in the new file once" % tag)
            continue
        md = os.path.join(tmp, "dir_" + tag.split()[0])
        shutil.copytree(NEW, md, ignore=shutil.ignore_patterns("__pycache__", "*.db", "*.bak*"))
        open(os.path.join(md, "lab_journey_web.py"), "w", encoding="utf-8").write(src.replace(a, b))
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
