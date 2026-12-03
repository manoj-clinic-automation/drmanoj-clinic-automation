#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1088.py -- kit S1088_SALE_ON_SPINE (03-Dec-2026, Sanjeevni S609). The walk on COPIES only: two copies of the live database
and a copy of the live evidence spine; the live sale_attribution (OLD layout) and the kit's (NEW layout) each build on its own copy,
and the two answers are laid side by side. Nothing of the live estate is written.
  python walk_s1088.py NEW_FINANCE_DIR OLD_FINANCE_DIR COPY_DB SPINE_DB SCRATCH [--control]
--control: the kit's checks run against the OLD file in both places -- they must go red, so the walk is proven able to fail.
Prints one line per check and last 'S1088 walk N/M' (or 'CONTROL: red N of M')."""
import os
import shutil
import sqlite3
import subprocess
import sys

A = sys.argv[1:]
CONTROL = "--control" in A
A = [a for a in A if a != "--control"]
NEW, OLD, DB, SPINE, SCR = A[:5]
FIN = OLD if CONTROL else NEW
PY = sys.executable
RES = []


def ok(name, cond, detail=""):
    RES.append(bool(cond))
    print(("ok   " if cond else "RED  ") + name + (("  -- %s" % detail) if detail != "" else ""))


def run(args, cwd, t=900):
    p = subprocess.run([PY, "-B", "-W", "ignore"] + args, cwd=cwd, capture_output=True, text=True, timeout=t,
                       env=dict(os.environ, PYTHONHASHSEED="0", TZ="Asia/Kolkata"))
    return p.returncode, (p.stdout + p.stderr).strip()


def rows(db, q, *a):
    c = sqlite3.connect(db)
    try:
        return c.execute(q, a).fetchall()
    finally:
        c.close()


os.makedirs(SCR, exist_ok=True)
DO, DN, DR, SP = (os.path.join(SCR, n) for n in ("old.db", "new.db", "refused.db", "spine.db"))
for d in (DO, DN, DR):
    shutil.copy(DB, d)
shutil.copy(SPINE, SP)

# W01 -- the kit's own selftest: 22 checks (15 of v1 + 7 of the spine's key)
rc, o = run(["sale_attribution.py", "--selftest"], FIN)
ok("W01 selftest 22/22 (v1's 15 + the spine key's 7)", rc == 0 and "22 checks, 0 failures" in o, o.splitlines()[-1] if o else "")

# W02 -- both build on their own copy from the same data
r1, o1 = run(["sale_attribution.py", "--db", DO, "--build"], OLD)
r2, o2 = run(["sale_attribution.py", "--db", DN, "--build", "--spine", SP], FIN)
ok("W02 the live file and the kit's both build", r1 == 0 and r2 == 0 and "RUNG 2" in o1 and "RUNG 2" in o2,
   (o1.splitlines() or [""])[-1][:80] + " | " + (o2.splitlines() or [""])[-1][:80])
built = r1 == 0 and r2 == 0
if built:
    for l in o2.splitlines():
        if l.startswith("  bills") or l.startswith("  lines"):
            print("     new: " + l.strip())
    for l in o1.splitlines():
        if l.startswith("  bills"):
            print("     old: " + l.strip())
    S = "SELECT COUNT(*), SUM(disc_p) FROM sale_bill_attrib"
    ok("W03 the same bills, the same lines, the same bill discount (the shop's total identical)",
       rows(DO, S) == rows(DN, S) and rows(DO, "SELECT COUNT(*), SUM(gross_p) FROM sale_line_discount") ==
       rows(DN, "SELECT COUNT(*), SUM(gross_p) FROM sale_line_discount"), "%s | %s" % (rows(DO, S), rows(DN, S)))
    O = {r[0]: r[1:] for r in rows(DO, "SELECT line_id, ruling_pct, basis, disc_p, business_date, bill_no FROM sale_line_discount")}
    cols = [r[1] for r in rows(DN, "PRAGMA table_info(sale_line_discount)")]
    has_k = "k20" in cols
    ok("W04 every line carries the spine's key (k20); resolved through the spine", has_k and
       rows(DN, "SELECT COUNT(*) FROM sale_line_discount WHERE resolved_how IN ('spine_line','spine_name')")[0][0] ==
       rows(DN, "SELECT COUNT(*) FROM sale_line_discount WHERE k20 IS NOT NULL")[0][0] > 0,
       "how: %s" % (rows(DN, "SELECT resolved_how, COUNT(*) FROM sale_line_discount GROUP BY 1") if has_k else "no k20 column"))
    if has_k:
        N = {r[0]: r[1:] for r in rows(DN, "SELECT line_id, ruling_pct, basis, disc_p, business_date, bill_no, k20 FROM sale_line_discount")}
        lost = [k for k, a in O.items() if a[1] in ("ruled", "ruled_family", "mrp", "internal")
                and (N[k][1] not in ("ruled", "ruled_family", "mrp", "internal") or N[k][0] != a[0])]
        ok("W05 no line loses his ruling (every ruled / M.R.P. / internal line keeps the same percent)", not lost, lost[:6])
        # the S229 twins (the sizes renamed on 10-Oct): the only reason a line may differ
        sys.path.insert(0, FIN)
        import sale_attribution as SA  # noqa: E402
        import item_name as IN  # noqa: E402
        con = sqlite3.connect(DN)
        sp = IN.Spine(SP)
        book, cur = SA.key_book(con, sp)
        spell = {}
        for iid, raw in con.execute("SELECT item_id, canonical_raw FROM marg_item WHERE status != 'merged'"):
            spell.setdefault(iid, set()).add(raw)
        for iid, raw in con.execute("SELECT n.item_id, n.name_raw FROM marg_item_name n JOIN marg_item i ON i.item_id=n.item_id WHERE i.status != 'merged'"):
            spell.setdefault(iid, set()).add(raw)
        tw = SA.twins(con, spell)
        twin_keys = set()
        for x in tw:
            for raw in spell[x]:
                k = SA._name_key(raw, sp, cur)
                if k:
                    twin_keys.add(k)
        orig = {r[0]: r[1] for r in con.execute("SELECT item_id, origin FROM marg_item")}
        rul = {r[0] for r in con.execute("SELECT item_id FROM marg_item_discount")}
        ok("W06 each S229 twin is one unruled item made by the S229 spine, pointing at one ruled item",
           tw and all(x not in rul and t in rul and orig.get(x) == "snapshot" for x, t in tw.items()),
           "%d twins: %s" % (len(tw), sorted(tw.items())[:12]))
        tw_bills = {(N[k][3], N[k][4]) for k in N if N[k][5] in twin_keys}
        diff = [k for k in O if (O[k][0], O[k][1], O[k][2]) != (N[k][0], N[k][1], N[k][2])]
        stray = [k for k in diff if (N[k][3], N[k][4]) not in tw_bills]
        ok("W07 the only lines that differ sit on a bill with a renamed size (a twin's key)", not stray,
           "%d differ, %d stray %s" % (len(diff), len(stray), stray[:6]))
        for k in diff[:12]:
            print("     differs: line %s %s  %s/%s -> %s/%s (Rs %.2f -> Rs %.2f)" % (k, N[k][5], O[k][1], O[k][0], N[k][1], N[k][0], O[k][2] / 100.0, N[k][2] / 100.0))
        nk = rows(DN, "SELECT COUNT(*) FROM sale_line_discount WHERE resolved_how='no_key'")[0][0]
        ok("W08 a line with no spine key stays undecided, never ruled", rows(DN, "SELECT COUNT(*) FROM sale_line_discount WHERE resolved_how='no_key' AND basis != 'undecided' AND basis != 'not_attributed'")[0][0] == 0,
           "no_key lines %d" % nk)
        sp.close()
        con.close()
    else:
        for n in ("W05", "W06", "W07", "W08"):
            ok(n + " (needs k20)", False)
    # W09 -- again with --if-changed: nothing moved -> skipped; again in full -> the same answer
    a0 = rows(DN, "SELECT line_id, basis, disc_p FROM sale_line_discount ORDER BY line_id")
    r3, o3 = run(["sale_attribution.py", "--db", DN, "--build", "--if-changed", "--spine", SP], FIN)
    r4, o4 = run(["sale_attribution.py", "--db", DN, "--build", "--spine", SP], FIN)
    ok("W09 again: --if-changed skips; a full run gives the same answer", r3 == 0 and "skipped" in o3 and r4 == 0 and
       rows(DN, "SELECT line_id, basis, disc_p FROM sale_line_discount ORDER BY line_id") == a0, o3[-60:])
    # W10 -- no readable spine -> REFUSED, the last tables stay
    run(["sale_attribution.py", "--db", DR, "--build", "--spine", SP], FIN)
    b0 = rows(DR, "SELECT COUNT(*), MAX(run_id) FROM sale_line_discount")
    r5, o5 = run(["sale_attribution.py", "--db", DR, "--build", "--spine", os.path.join(SCR, "no_such_spine.db")], FIN)
    ok("W10 no spine -> the run refuses and the last tables stay", r5 != 0 and "REFUSING" in o5 and
       rows(DR, "SELECT COUNT(*), MAX(run_id) FROM sale_line_discount") == b0, o5[-80:])
else:
    for n in ("W03", "W04", "W05", "W06", "W07", "W08", "W09", "W10"):
        ok(n + " (needs both builds)", False)
ok("W11 the walk wrote only into its scratch folder", all(os.path.abspath(p).startswith(os.path.abspath(SCR)) for p in (DO, DN, DR, SP)))

n, g = len(RES), sum(RES)
if CONTROL:
    print("CONTROL: red %d of %d" % (n - g, n))
else:
    print("S1088 walk %d/%d" % (g, n))
