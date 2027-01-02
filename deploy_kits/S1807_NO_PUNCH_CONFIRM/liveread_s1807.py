#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""liveread_s1807.py -- before anything is placed: the new files over THIS server's own month, on a COPY of the register's database. Nothing live is written.
  python3 liveread_s1807.py <root holding the new staff_register/ staff_ledger.py ...> <live staff_register dir> <scratch>
Prints counts, never a name or an amount. Last line 'LIVEREAD S1807: OK' or what is wrong."""
import glob, importlib.util, json, logging, os, shutil, sqlite3, sys
NEW, LIVE, SCR = [os.path.abspath(x) for x in sys.argv[1:4]]
D = os.path.join(SCR, "lr")
os.makedirs(D)
for f in glob.glob(LIVE + "/*.json") + glob.glob(LIVE + "/*.jsonl") + glob.glob(NEW + "/staff_register/*.py"):
    if ".bak" not in os.path.basename(f):
        shutil.copy(f, D)
DBL = os.environ.get("LR_DB") or os.path.join(LIVE, "staff_register.db")
src, dst = sqlite3.connect("file:%s?mode=ro" % DBL, uri=True), sqlite3.connect(D + "/lr.db")
src.backup(dst)
src.close(), dst.close()
os.environ.update(SR_DB_PATH=D + "/lr.db", ATT_REGISTER_DB=D + "/lr.db", STAFF_REGISTER_DB=D + "/lr.db", NTFY_URL="")
sys.path[:0] = [D, NEW]
spec = importlib.util.spec_from_file_location("staff_register", D + "/staff_register.py")
M = importlib.util.module_from_spec(spec)
sys.modules["staff_register"] = M
spec.loader.exec_module(M)
logging.getLogger("werkzeug").disabled = True
S, N = sys.modules.get("salary_month"), sys.modules.get("no_punch")
if S is None or S.SR is not M or N is None or N.SR is not M or not hasattr(N, "answers"):
    print("LIVEREAD S1807: the new files did not load")
    sys.exit(1)
bad = []
M.current_user = lambda req: {"user": "manoj", "role": "override", "via": "sso", "caps": {k: True for k in ("active", "maker", "check", "salary", "lock", "present", "override")}}
C = M.app.test_client()
con = M.get_db()
if os.path.abspath(con.execute("PRAGMA database_list").fetchone()[2]) != os.path.abspath(D + "/lr.db"):
    print("LIVEREAD S1807: the copy is not what was opened")
    sys.exit(1)
ym = (N._months(con) or [M._ym_shift(M._today()[:7], -1)])[0]
fig = lambda: json.dumps(S._engine().compute(ym)["staff"], sort_keys=True, default=str)      # noqa: E731
page = lambda: C.get("/register/salary/flow?ym=%s&step=1" % ym)                              # noqa: E731
F0, r = fig(), page()
if r.status_code != 200 or 'aria-current="step"' not in r.get_data(as_text=True):
    bad.append("step 1 does not draw (%d)" % r.status_code)
open_month = bool(N._months(con))
rows = N.answers(con, ym)
if rows is None and ym >= N.FROM_YM:
    bad.append("the punch feed cannot be read")
rows = rows or []
if open_month and rows and "own answer about their no-punch days" not in r.get_data(as_text=True):
    bad.append("the staff's table is not on the step")
tried = 0
if open_month:
    con.execute("DROP TABLE IF EXISTS no_punch_confirm")
    con.commit()
    for s in con.execute("SELECT staff_id, name FROM staff WHERE active=1").fetchall():
        d, ok = N.open_days(con, s["staff_id"])
        if not ok or not d:
            continue
        real, M.staff_for_user = M.staff_for_user, lambda c, u, i=s["staff_id"]: i
        try:
            N.confirm("walk", sorted(d), False)
        except PermissionError as ex:
            bad.append("a word was refused: %s" % ex)
        M.staff_for_user = real
        tried += 1
    con2 = M.get_db()
    left = [x for x in N.answers(con2, ym) or [] if x["left"] and not x["at"]]
    if left:
        bad.append("%d still unanswered after all confirmed" % len(left))
    if fig() != F0:
        bad.append("the month's figures moved")
print("   %s: %d of the staff have no-punch days, %d of them open; on the copy all %d confirmed, the month's figures the same" % (ym, len(rows), sum(1 for x in rows if x["left"]), tried))
print("LIVEREAD S1807: " + ("OK" if not bad else "; ".join(bad)[:600]))
sys.exit(0 if not bad else 1)
