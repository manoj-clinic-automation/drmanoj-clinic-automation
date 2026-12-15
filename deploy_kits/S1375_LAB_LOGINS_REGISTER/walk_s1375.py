#!/usr/bin/env python3
"""walk_s1375.py <staff_home.py> <staff_register.py> <data_s1375.py> -- a made-up register. 'RESULT S1375 n/7'. CONTROL: the home before -> red."""
import ast, contextlib, importlib.util, io, os, re, shutil, sqlite3, sys, tempfile
sys.dont_write_bytecode = True
H, R, DS = sys.argv[1:4]; T = tempfile.mkdtemp(prefix="w1375_"); RES = []
def ok(n, k, w=""):
    RES.append(bool(k)); print(("PASS " if k else "FAIL ") + n + ("" if k else " -- " + str(w)[:220]))
_av = sys.argv; src = open(DS, encoding="utf-8").read().replace("sys.exit(main(sys.argv[1], sys.argv[2]))", "")
D = {"__name__": "d"}; exec(compile(src, DS, "exec"), D)
def mk(rows):
    p = os.path.join(T, "r%d.db" % len(os.listdir(T))); c = sqlite3.connect(p)
    c.execute("CREATE TABLE staff (staff_id INTEGER PRIMARY KEY, name TEXT, active INTEGER, username TEXT)")
    c.execute("CREATE TABLE audit_log (entity TEXT, entity_ref TEXT, action TEXT, old_value TEXT, new_value TEXT, actor TEXT, ts TEXT, note TEXT)")
    c.executemany("INSERT INTO staff VALUES (?,?,?,?)", rows); c.commit(); c.close(); return p
def run(p, m):
    b = io.StringIO()
    with contextlib.redirect_stdout(b): D["main"](p, m)
    return b.getvalue().strip()
def all_(p): return sqlite3.connect(p).execute("SELECT * FROM staff ORDER BY staff_id").fetchall()
f = next(n for n in ast.parse(open(R, encoding="utf-8").read()).body if isinstance(n, ast.FunctionDef) and n.name == "staff_for_user")
G = {}; exec(compile(ast.Module(body=[f], type_ignores=[]), R, "exec"), G)
def sid(p, u):
    c = sqlite3.connect(p); c.row_factory = sqlite3.Row; return G["staff_for_user"](c, u)
B = [(6, "Sukhveer T", 1, "sukhveer"), (7, "Ranjeet K", 1, "ranjeet"), (9, "Sandip J", 1, "sandip"), (10, "Surendra P", 1, "surendra"), (11, "Vicky S", 1, None), (12, "Darpan", 1, "darpan"), (13, "Ranjeet Old", 0, "x")]
p = mk(B); a = all_(p)
ok("D1 today: the register does not know ranjit, sandeep, vikky", [sid(p, u) for u in ("sukhveer", "ranjit", "sandeep", "surendra", "vikky")] == [6, None, None, 10, None])
run(p, "check"); ok("D2 the check changes nothing", all_(p) == a)
o = run(p, "do"); ok("D3 all five find their own row; nobody else's row moved", [sid(p, u) for u in ("sukhveer", "ranjit", "sandeep", "surendra", "vikky")] == [6, 7, 9, 10, 11] and all_(p)[5:] == a[5:] and "3 named" in o, o)
ok("D4 a second run names nobody", "0 named" in run(p, "do"))
run(p, "undo"); ok("D5 undo puts back what stood there", [(r[0], r[3] or None) for r in all_(p)] == [(r[0], r[3]) for r in a], all_(p))
q = mk([(1, "Ranjit A", 1, None), (2, "Ranjeet B", 1, None), (3, "Sandip J", 1, "boss")]); b = all_(q); o = run(q, "do")
ok("D6 two people fit, or the row has another login: not named, and said", all_(q) == b and "ranjit NOT NAMED (2" in o and "sandeep NOT NAMED (his row" in o, o)
h = open(H, encoding="utf-8").read()
ok("H1 the home: no 'Aaj ka kaam' button for a list never started", "k.hidden=off;if(off)return;" in h and "d.error==='off'" in h)
shutil.rmtree(T, ignore_errors=True); print("RESULT S1375 %d/%d" % (sum(RES), len(RES)))
