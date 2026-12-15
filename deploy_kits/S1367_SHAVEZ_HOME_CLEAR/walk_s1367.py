#!/usr/bin/env python3
"""walk_s1367.py <dir holding shavez_home.py> [--out FILE] -> 'RESULT S1367 n/10'. No real data. CONTROL: S1355's shavez_home.py -> 1/10."""
import os, re, shutil, sqlite3, subprocess, sys, tempfile
sys.dont_write_bytecode = True
K = os.path.dirname(os.path.abspath(__file__)); D = sys.argv[1]; RES = []
def ok(n, c, why=""):
    RES.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:160]))
sys.path = [D] + [x for x in sys.path if os.path.abspath(x or ".") != K]
import shavez_home as sv
h = sv.page_html("", "/portal", "/portal?tiles=1"); bar = sv.bar_html("<title>T</title>")
if "--out" in sys.argv: open(sys.argv[sys.argv.index("--out") + 1], "w", encoding="utf-8").write(h)
ok("L1 no link to the owner's console; his own console", 'href="/portal/console"' not in h and 'href="/portal/console/staff"' in h)
ok("L2 the console's own lists and counts", "/portal/console/staff/api/lists" in h and "mycard" not in h)
ok("L3 the morning card is read", "'/finance/subah/api/card'+Q" in h)
ok("L4 the work given to him is drawn", "d.tasks" in h)
ok("L5 a list that cannot be read says so", "abhi nahi khula" in h and "function FAIL" in h)
ok("L6 Stock milaan opens the count page", 'href="/finance/stockmatch/count"' in h)
ok("L7 the bar takes the owner's links off", "/finance/purchase/page/check" in bar and sv.BAR_ID in bar)
js = "\n;\n".join(re.findall(r"<script>(.*?)</script>", h + bar, re.S)); t = tempfile.mkdtemp(prefix="w1367_")
if shutil.which("node"):
    f = os.path.join(t, "p.js"); open(f, "w", encoding="utf-8").write(js); ok("L8 the scripts parse", subprocess.run(["node", "--check", f], capture_output=True).returncode == 0 and "__" not in h.replace("__ckbar", ""))
else: ok("L8 the scripts are whole", js.count("{") == js.count("}") and js.count("(") == js.count(")"))
db = os.path.join(t, "a.db"); c = sqlite3.connect(db); c.executescript("CREATE TABLE settings(key TEXT PRIMARY KEY,value TEXT);CREATE TABLE users(id INTEGER PRIMARY KEY,username TEXT,role TEXT,active INT);"
    "INSERT INTO users VALUES(1,'own','owner',1),(2,'manager','manager',1);INSERT INTO settings VALUES('portal_bar.who','bhawna, shavez');"); c.commit()
g = lambda: c.execute("SELECT value FROM settings").fetchone()[0]
run = lambda a: subprocess.run([sys.executable, "-B", os.path.join(K, "data_s1367.py"), db, a], capture_output=True, text=True).returncode
a = (run("do"), g(), run("do"), g(), run("undo"), g())
ok("D1 the bar's list gains the manager login once, undo takes it off", sv.VERSION == "S1367" and a == (0, "bhawna, shavez, manager", 0, "bhawna, shavez, manager", 0, "bhawna, shavez"), a)
fd = os.path.join(t, "f.db"); c = sqlite3.connect(fd); c.executescript("CREATE TABLE business_unit(code TEXT PRIMARY KEY,name TEXT NOT NULL);INSERT INTO business_unit VALUES('stockmatch','x');"
    "CREATE TABLE unit_role(id INTEGER PRIMARY KEY,unit TEXT NOT NULL REFERENCES business_unit(code),username TEXT,role TEXT,active INT,note TEXT);CREATE TABLE audit_log(id INTEGER PRIMARY KEY,table_name TEXT,row_id INT,action TEXT,before_json TEXT,after_json TEXT,by_whom TEXT,at TEXT);"); c.commit()
run = lambda a: subprocess.run([sys.executable, "-B", os.path.join(K, "data_s1367_count.py"), fd, a], capture_output=True, text=True).returncode
g = lambda: (c.execute("SELECT GROUP_CONCAT(unit||role||active) FROM (SELECT * FROM unit_role ORDER BY unit)").fetchone()[0], c.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0])
a = (run("do"), g(), run("do"), g(), run("undo"), g()); on = "stockcountmaker1,stockmatchviewer1"
ok("D2 his stock counting is switched on once, audited; undo switches it off", sv.VERSION == "S1367" and a == (0, (on, 1), 0, (on, 1), 0, (on.replace("1", "0"), 2)), a)
shutil.rmtree(t, ignore_errors=True); print("RESULT S1367 %d/%d" % (sum(RES), len(RES)))
