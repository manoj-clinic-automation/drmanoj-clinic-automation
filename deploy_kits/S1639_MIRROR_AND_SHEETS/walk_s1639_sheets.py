"""walk_s1639 (sheets half): sheets_pull.py's 'run --accept <label>' on a made-up conf, fake Google, a temp export folder."""
import importlib.util, io, json, os, shutil, sys, tempfile, contextlib
D = sys.argv[1]
W = tempfile.mkdtemp(prefix="w1639s_")
s = importlib.util.spec_from_file_location("sp", os.path.join(D, "sheets_pull.py")); sp = importlib.util.module_from_spec(s); s.loader.exec_module(sp)
res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  -- " + str(w)[:300]))
conf_p = os.path.join(W, "conf"); open(conf_p, "w").write("SHEETS=ID_A:tracker,ID_B:audit\nSHEETS_DIR=%s/sheets\nSA_JSON=%s/sa.json\nAPI_MIN_INTERVAL_S=0\n" % (W, W))
open(os.path.join(W, "sa.json"), "w").write("{}")
sp.CONF_PATH = conf_p
BOOKS = {"ID_A": {"Calls": 50, "Notes": 5}, "ID_B": {"Verdicts": 40}}
class WS:
    def __init__(self, t, n): self.title, self.n = t, n
    def get_all_values(self): return [["h"]] + [["r%d" % i] for i in range(self.n - 1)]
class SH:
    def __init__(self, sid): self.sid = sid; self.title = sid
    def worksheets(self): return [WS(t, n) for t, n in BOOKS[self.sid].items()]
class GC:
    def open_by_key(self, sid): return SH(sid)
sp.open_client = lambda conf: GC()
def run(*argv):
    buf = io.StringIO(); code = None
    with contextlib.redirect_stdout(buf):
        try:
            code = sp.main(["sheets_pull.py"] + list(argv))
        except SystemExit as ex:
            code = ex.code
    sp.ACCEPT.clear() if hasattr(sp, "ACCEPT") else None
    return code, buf.getvalue()
c1, o1 = run("run")
ok("S01 first run exports both books", c1 == 0 and os.path.exists(W + "/sheets/tracker/Calls.csv"), o1[-300:])
BOOKS["ID_A"]["Calls"] = 3                       # the tracker's Calls tab shrinks
c2, o2 = run("run")
ok("S02 a shrunk tab is refused (exit 42), the old export stands", c2 == 42 and sum(1 for _ in open(W + "/sheets/tracker/Calls.csv")) == 50, (c2, o2[-300:]))
ok("S03 the HOLD line names the tab and its counts", "HOLD tracker / Calls : 50 rows last run, 3 now" in o2, o2[-400:])
BOOKS["ID_B"]["Verdicts"] = 1                    # and the other book shrinks too
c3, o3 = run("run", "--accept", "tracker")
held = os.path.join(W, "sheets", "_held"); hs = os.listdir(held) if os.path.isdir(held) else []
ok("S04 --accept tracker takes the tracker's new size once", sum(1 for _ in open(W + "/sheets/tracker/Calls.csv")) == 3, o3[-400:])
ok("S05 ... its previous export is kept whole under _held/", len(hs) == 1 and sum(1 for _ in open(os.path.join(held, hs[0], "Calls.csv"))) == 50 if hs else False, hs)
ok("S06 ... logged as ACCEPTED", "ACCEPTED (run --accept tracker): tracker / Calls : 50 rows last run, 3 now" in o3, o3[-500:])
ok("S07 the other book keeps the guard (audit refused, exit 42)", c3 == 42 and "HOLD audit / Verdicts" in o3 and sum(1 for _ in open(W + "/sheets/audit/Verdicts.csv")) == 40, (c3, o3[-300:]))
c4, o4 = run("run")
ok("S08 the next plain run: the tracker is fine at its new size, audit still held", c4 == 42 and "HOLD tracker" not in o4 and "HOLD audit" in o4, o4[-300:])
c5, o5 = run("run", "--accept", "nosuch")
ok("S09 --accept of a book not in SHEETS= is refused, nothing pulled", c5 == 10 and "no such book" in o5, (c5, o5[-200:]))
c6, o6 = run("list")
ok("S10 list still reads (the _held folder is not a book)", c6 == 0 and "_held" not in o6, o6[-300:])
c7, o7 = run("preflight")
ok("S11 preflight unchanged", c7 == 0, (c7, o7[-200:]))
shutil.rmtree(W, ignore_errors=True)
print("WALK sheets %d/%d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)
