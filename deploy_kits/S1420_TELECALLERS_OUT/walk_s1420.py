#!/usr/bin/env python3
"""walk_s1420.py <old calls_console> <new calls_console> <old callback_clock> <new callback_clock> <telecaller.py> <live portal dir> <wa dir> -- made-up calls,
a frozen clock, no live store. 'RESULT S1420 n/8'."""
import datetime as dt, importlib.util, os, re, shutil, sqlite3, sys, tempfile
sys.dont_write_bytecode = True
K = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, K)
import walk_s1405 as W
TELE = ("1206000001", "1207000002", "1400000003", "1600000004"); KEEP = ("5810000005", "1110000006", "1206000009")   # Bareilly, Delhi, and a 120 number that IS a patient's

def build(T):
    W.build(T); c = sqlite3.connect(T + "/console.db")
    c.execute("INSERT INTO patients SELECT '1206000009','Patient On 120',diagnosis,age,gender,last_visit,'', '88888' FROM patients LIMIT 1")
    for d, h in (("2026-12-16", "10:%02d"), ("2026-12-15", "19:%02d")):
        for i, p in enumerate(TELE + KEEP):
            c.execute("INSERT INTO calls (client_ref_id,ref_id,session_id,category,status,direction,answered,total_duration,customer_talk_duration,customer_ring_duration,recording_filename,ended_at_ist,phone10,join_key) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      ("IN-t%s%s" % (p, d), "t%s%s" % (p, d), "st%s%s" % (p, d), "incoming", "missed", "In", 0, "12", "0", "12", "", "%sT%s:00+05:30" % (d, h % (10 + i)), p, ""))
    c.commit(); c.close()

def folder(por, T, name, cc, extra=None):
    d = T + "/" + name; os.makedirs(d)
    for f in os.listdir(por):
        if f.endswith(".py") and f != "telecaller.py": shutil.copy(por + "/" + f, d)
    shutil.copy(cc, d + "/calls_console.py")
    if extra: shutil.copy(extra, d + "/telecaller.py")
    return d

def clock(path, d):
    sys.path.insert(0, d); os.environ["RING_PORTAL_DIR"] = d; sys.modules.pop("telecaller", None)
    s = importlib.util.spec_from_file_location("cbc_" + os.path.basename(d), path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); m.PORTAL_DIR = d; sys.path.remove(d); return m

def walk(co, cn, ko, kn, te, por, wa):
    R = []; os.environ["S1400_WA_DIR"] = wa; T = tempfile.mkdtemp(prefix="s1420w_"); U = ("shivani", "alisha", "shavez", "reception")
    def ok(n, c, why=""):
        R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:400]))
    try:
        build(T); A, B = folder(por, T, "a", co), folder(por, T, "b", cn, te); X = folder(por, T, "x", cn); open(X + "/telecaller.py", "w").write("raise ImportError('not there')\n"); st = por + "/calls_staff.py"
        a, b, x = W.run(A, st, T, wa), W.run(B, st, T, wa), W.run(X, st, T, wa)
        ph = lambda r, u: {z["phone"] for k in W.FOUR for z in r["api " + u][1]["tabs"][k]}
        ok("01 the fault is there in the old file: every telecaller on every staff list", all(set(TELE) <= ph(a, u) for u in U))
        ok("02 now none of them, for four logins", not any(set(TELE) & ph(b, u) for u in U), [set(TELE) & ph(b, u) for u in U])
        ok("03 a landline of another town and a 120 number in the patient list still show", all(set(KEEP) <= ph(b, u) for u in U), [set(KEEP) - ph(b, u) for u in U])
        ok("04 nobody else moved: the same rows, the same order, the telecallers apart", all([z for z in a["api " + u][1]["tabs"][k] if z["phone"] not in TELE] == b["api " + u][1]["tabs"][k] for u in U for k in b["api " + u][1]["tabs"]))
        ok("05 the number is nowhere on the drawn page", not any(re.search(p[:5] + r"\s?" + p[5:], b["page " + u][2]) for u in U for p in TELE))
        ok("06 without telecaller.py the page is as before, never an error", all(x["page " + u][0] == 200 and ph(x, u) == ph(a, u) for u in U))
        m, o = clock(kn, B), clock(ko, A); t = dt.datetime(2026, 12, 16, 10, 0); by = {p: [(t, "In", False)] for p in TELE + KEEP + ("5000008001",)}; pats = {"1206000009": ("Patient On 120", "88888")}
        f = lambda z: {c["phone"] for c in z.open_callers(by, pats, {"5000008001"}, t - dt.timedelta(hours=1))}
        ok("07 the call-back alarms: no telecaller, the patient and the landlines kept; the old one rang for them", f(m) == set(KEEP) and f(o) == set(KEEP) | set(TELE), (f(m), f(o)))
        s = importlib.util.spec_from_file_location("tc", te); tc = importlib.util.module_from_spec(s); s.loader.exec_module(tc)
        ok("08 the rule itself: ten digits only, mobiles never; the setting changes it, 'off' ends it", tc.hit("1206000001") and not tc.hit("120600") and not tc.hit("91206" + "00000") and not tc.hit("80120" + "60000") and tc.hit("0000000000", lambda k, d: "000") and not tc.hit("1206000001", lambda k, d: "off") and not tc.hit(None))
    except Exception as ex:                                         # noqa: BLE001
        ok("the walk ran", False, repr(ex))
    finally:
        shutil.rmtree(T, ignore_errors=True)
    print("RESULT S1420 %d/8" % sum(R))

if __name__ == "__main__":
    walk(*[os.path.abspath(z) for z in sys.argv[1:8]])
