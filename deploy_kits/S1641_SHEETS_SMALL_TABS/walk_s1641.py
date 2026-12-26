"""walk_s1641.py -- S1641_SHEETS_SMALL_TABS: a small tab's daily change no longer holds a book; a big tab's loss still does.
    walk_s1641.py <dir with sheets_pull.py>       (made-up conf, fake Google, a temp folder)   Last line: RESULT S1641 n/m"""
import importlib.util, io, os, shutil, subprocess, sys, tempfile, contextlib
D = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__))
res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  -- " + str(w)[:300]))
def harness(extra_conf=""):
    W = tempfile.mkdtemp(prefix="w1641_")
    s = importlib.util.spec_from_file_location("sp%d" % len(res), os.path.join(D, "sheets_pull.py")); sp = importlib.util.module_from_spec(s); s.loader.exec_module(sp)
    open(W + "/conf", "w").write("SHEETS=ID_A:tracker\nSHEETS_DIR=%s/sheets\nSA_JSON=%s/sa.json\nAPI_MIN_INTERVAL_S=0\n%s" % (W, W, extra_conf))
    open(W + "/sa.json", "w").write("{}"); sp.CONF_PATH = W + "/conf"
    B = {"Callbacks_Today": 9, "Calls": 200, "Log": 30, "Old": 5}
    class WS:
        def __init__(self, t, n): self.title, self.n = t, n
        def get_all_values(self): return ([["h"]] + [["r%d" % i] for i in range(self.n - 1)]) if self.n else []
    class SH:
        title = "T"
        def worksheets(self): return [WS(t, n) for t, n in B.items()]
    class GC:
        def open_by_key(self, sid): return SH()
    sp.open_client = lambda conf: GC()
    def run():
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:
                c = sp.main(["sheets_pull.py", "run"])
            except SystemExit as ex:
                c = ex.code
        return c, buf.getvalue()
    return W, B, run
W, B, run = harness(); run()
B["Callbacks_Today"] = 7; c, o = run()
ok("T01 Callbacks_Today 9 -> 7 (the tracker's real case) no longer holds the book", c == 0 and "HOLD" not in o, (c, o[-300:]))
B["Callbacks_Today"] = 0; B.pop("Old"); c, o = run()
ok("T02 a small tab to zero, a small tab gone: not held", c == 0, (c, o[-300:]))
B["Calls"] = 150; c, o = run()
ok("T03 a big tab losing 50 of 200 (25%) is still held", c == 42 and "HOLD tracker / Calls : 200 rows last run, 150 now" in o, (c, o[-300:]))
B["Calls"] = 200; run(); B["Calls"] = 172; c, o = run()
ok("T04 a big tab losing 28 of 200 (14%) passes the guard as before", c == 0, (c, o[-300:]))
B["Log"] = 0; c, o = run()
ok("T05 a 30-row tab to ZERO is held (it loses 30, past 25)", c == 42 and "Log : 30 rows last run, ZERO now" in o, (c, o[-300:]))
shutil.rmtree(W, ignore_errors=True)
W, B, run = harness("SHRINK_MIN_ROWS=0\n"); run(); B["Callbacks_Today"] = 7; c, o = run()
ok("T06 SHRINK_MIN_ROWS=0 in the conf gives the old guard back (9 -> 7 held)", c == 42, (c, o[-200:]))
shutil.rmtree(W, ignore_errors=True)
p = subprocess.run([sys.executable, "-B", os.path.join(H, "walk_s1639_sheets.py"), D], capture_output=True, text=True)
ok("T07 S1639's sheets walk (the --accept door) all green on this file", "WALK sheets 11/11" in p.stdout, p.stdout[-300:])
print("RESULT S1641 %d/%d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)
