#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1086.py -- kit S1086_ONE_ITEM_LIST (03-Dec-2026, Sanjeevni S604). The walk on a COPY of the live database, the live readings and the
live spine (both read only); nothing of the live estate is written.
  python walk_s1086.py NEW_FINANCE_DIR COPY_DB READINGS LIVE_SPINE SCRATCH [OLD_FINANCE_DIR] [--control]
NEW_FINANCE_DIR: a layout of /root/finance with the kit's files (spine/ inside). --control: the same steps with the LIVE files (old rules):
the nightly check must stay red there (ghost / double rows), so the walk is proven able to fail.
Prints one line per check and last 'S1086 walk N/M' (or 'CONTROL: ...')."""
import json
import os
import sqlite3
import subprocess
import sys

A = sys.argv[1:]
CONTROL = "--control" in A
A = [a for a in A if a != "--control"]
FIN, DB, READ, LSP, SCR = A[:5]
PY = sys.executable
RES = []
TOUCH_OK = {"marg_item_rename", "marg_item_rename_event", "audit_log", "stock_of_record", "stock_record_meta", "doctor_run", "doctor_finding"}


def ok(name, cond, detail=""):
    RES.append(bool(cond))
    print("%s %s%s" % ("OK " if cond else "RED", name, (" -- " + str(detail)[:200]) if detail else ""))


def run(args, cwd, env=None, t=900):
    e = dict(os.environ)
    e.update(env or {})
    p = subprocess.run([PY, "-B", "-W", "ignore"] + args, cwd=cwd, env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=t)
    return p.returncode, p.stdout.decode("utf-8", "replace")


def counts(db):
    c = sqlite3.connect(db)
    try:
        return {t: c.execute('SELECT COUNT(*) FROM "%s"' % t).fetchone()[0]
                for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
    finally:
        c.close()


def doctor(db, spine):
    rc, out = run(["data_doctor.py", "run", "--db", db, "--spine", spine], FIN, dict(FINANCE_DB=db, SPINE_DB=spine), 600)
    c = sqlite3.connect(db)
    try:
        rid = c.execute("SELECT MAX(id) FROM doctor_run").fetchone()[0]
        by = {}
        for code, n in c.execute("SELECT code, COUNT(*) FROM doctor_finding WHERE run_id=? GROUP BY code", (rid,)):
            by[code] = n
        fails = [r[0] for r in c.execute("SELECT detail FROM doctor_finding WHERE run_id=? AND code='CHECK_FAILED'", (rid,))]
    finally:
        c.close()
    return rc, by, fails, out.strip().splitlines()[-1:] if out.strip() else []


before = counts(DB)
NSP = os.path.join(SCR, "spine1", "spine.db")
os.makedirs(os.path.dirname(NSP), exist_ok=True)
ENV = dict(FINANCE_DB=DB, SPINE_DB=LSP, TZ="Asia/Kolkata")
OLDFIN = A[5] if len(A) > 5 else None
if os.path.isdir(READ):                                         # one still copy of the readings for every build of this walk
    import shutil
    shutil.copytree(READ, os.path.join(SCR, "readings"))
    READ = os.path.join(SCR, "readings")
BSP = os.path.join(SCR, "spine0", "spine.db")
if OLDFIN and not CONTROL:                                      # the baseline: the live spine_build on the same readings, before any join
    os.makedirs(os.path.dirname(BSP), exist_ok=True)
    rc0, out0 = run(["spine_build.py", "--readings", READ, "--out", BSP, "--finance-db", DB], os.path.join(OLDFIN, "spine"), ENV, 900)
    print("NOTE baseline spine (live code, same readings): rc %s" % rc0)

# 1. the joins, read from the live spine's closings
if CONTROL:
    joined = 0
else:
    rc, out = run(["rename_auto.py", "run", "--db", DB, "--spine", LSP], FIN, ENV, 300)
    last = out.strip().splitlines()[-1] if out.strip() else ""
    ok("W01 rename_auto runs on the copy", rc == 0 and " run " in last, last)
    for ln in out.splitlines()[:-1]:
        print("CHANGE join:" + ln)
    c = sqlite3.connect(DB)
    joined = c.execute("SELECT COUNT(*) FROM marg_item_rename WHERE planned_by='marg closing (S1086)' AND undone_at IS NULL").fetchone()[0]
    c.close()
    rc2, out2 = run(["rename_auto.py", "run", "--db", DB, "--spine", LSP], FIN, ENV, 300)
    ok("W02 a second run joins nothing more (never twice)", rc2 == 0 and out2.strip().endswith("joined 0"), out2.strip().splitlines()[-1:])

# 2. the spine rebuilt from the live readings on the copy (the live spine untouched)
rc, out = run(["spine_build.py", "--readings", READ, "--out", NSP, "--finance-db", DB], os.path.join(FIN, "spine"), ENV, 900)
ok("W03 the spine builds from the live readings and its gate passes", rc == 0 and os.path.exists(NSP), (out.strip().splitlines() or [""])[-1])
if os.path.exists(NSP):
    a, b = sqlite3.connect(BSP if os.path.exists(BSP) else LSP), sqlite3.connect(NSP)
    newest = a.execute("SELECT MAX(as_on) FROM sp_close").fetchone()[0]
    ta = a.execute("SELECT ROUND(SUM(units),3) FROM sp_close WHERE as_on=?", (newest,)).fetchone()[0]
    tb = b.execute("SELECT ROUND(SUM(units),3) FROM sp_close WHERE as_on=?", (newest,)).fetchone()[0]
    ok("W04 the newest closing's total is the same on both spines (a join moves no stock)", ta == tb, "%s vs %s at %s" % (ta, tb, newest))
    ma = a.execute("SELECT ROUND(SUM(units),3) FROM sp_move WHERE kind NOT IN ('RENAME_SPLIT')").fetchone()[0]
    mb = b.execute("SELECT ROUND(SUM(units),3) FROM sp_move WHERE kind NOT IN ('RENAME_SPLIT')").fetchone()[0]
    ok("W05 every sale, purchase and opening is the same on both spines", ma == mb, "%s vs %s" % (ma, mb))
    rs = b.execute("SELECT ROUND(SUM(units),3) FROM sp_move WHERE kind='RENAME_SPLIT'").fetchone()[0] or 0
    ok("W06 the size splits net to nothing", abs(float(rs)) < 0.001, rs)
    if not CONTROL and joined:
        al = {r[0]: r[2] for r in b.execute("SELECT alias, k20, kind FROM sp_alias WHERE kind IN ('rename','rename_family')")}
        c = sqlite3.connect(DB)
        new20 = [r[0] for r in c.execute("SELECT new20 FROM marg_item_rename WHERE planned_by='marg closing (S1086)' AND undone_at IS NULL")]
        c.close()
        ok("W07 every join is in the new spine as a rename or a size of its family", all(n.strip() in al for n in new20), [n for n in new20 if n.strip() not in al])
    a.close()
    b.close()

# 3. the stock of record on the copy against the new spine, then the nightly check
SP = NSP if os.path.exists(NSP) else LSP
rc, out = run(["stock_record.py", "--build", "--force"], FIN, dict(FINANCE_DB=DB, SPINE_DB=SP), 600)
ok("W08 the stock of record builds on the copy", rc == 0 and '"ok": true' in out, (out.strip().splitlines() or [""])[-1][-160:])
rc, by, fails, last = doctor(DB, SP)
print("NOTE doctor:", by, last)
if CONTROL:
    red = by.get("GHOST_ROW", 0) + by.get("DOUBLE_ROW", 0)
    print("CONTROL: %s went red as they must" % ("ghost / double rows %d" % red) if red else "CONTROL: nothing went red -- the walk cannot fail")
    sys.exit(0)
ok("W09 the nightly check runs, no check failed", rc == 0 and not fails, fails)
for code, w in (("GHOST_ROW", "W10"), ("DOUBLE_ROW", "W11"), ("LEDGER_GHOST", "W12"), ("UNROWED", "W13")):
    ok("%s %s at 0" % (w, code), by.get(code, 0) == 0, by.get(code, 0))

# 4. the item ledger reads the joins as one item (through its own find)
sys.path.insert(0, FIN)
os.environ["SPINE_DB"] = SP
import item_ledger as IL                                       # noqa: E402
fc = sqlite3.connect(DB)
IL._db = lambda: fc
sp = IL.spine_con(SP)
c = sqlite3.connect(DB)
J = c.execute("SELECT old_name, new_name FROM marg_item_rename WHERE planned_by='marg closing (S1086)' AND undone_at IS NULL").fetchall()
bad = []
for o, n in J:
    rows = IL.find(sp, n, 50)
    if not [r for r in rows if not r.get("gone") and n.upper() in [x.upper() for x in (IL.item(sp, r["key"]) or {}).get("names", [])]]:
        bad.append(n)
ok("W14 each joined item is found live on the ledger", not bad, bad)
st = [r for r in IL.find(sp, "AN", 50) if not r.get("gone") and r.get("record")]
ok("W15 the search list's figures come from the stock of record", len(st) > 0, len(st))

# 5. undo takes every join back; a run after it makes none again; nothing else of the copy changed
rc, out = run(["rename_auto.py", "undo", "all", "--db", DB], FIN, ENV, 120)
ok("W16 undo takes every join back", rc == 0 and ("taken back %d" % joined) in out, out.strip().splitlines()[-1:])
rc, out = run(["rename_auto.py", "run", "--db", DB, "--spine", LSP], FIN, ENV, 300)
ok("W17 a taken-back join is never made again", out.strip().endswith("joined 0"), out.strip().splitlines()[-1:])
after = counts(DB)
moved = sorted(t for t in set(before) | set(after) if before.get(t) != after.get(t) and t not in TOUCH_OK)
ok("W18 no other table of the copy changed", not moved, moved)
n = sum(RES)
print("S1086 walk %d/%d" % (n, len(RES)))
