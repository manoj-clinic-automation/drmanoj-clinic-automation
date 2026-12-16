#!/usr/bin/env python3
"""walk_s1412.py <old dir> <new dir> <live finance dir> <finance.db to copy> -- old / new hold records.py and check_screens.py (new also xray_name_guard.py); every other file
the live one, copied. The clinic's own store is read once into a private copy that is deleted at the end; nothing is written to it; counts only are printed, no name and no ID.
Made-up names for the likeness. 'RESULT S1412 n/10'."""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile
sys.dont_write_bytecode = True
SAME = [("kamla wati", "Kamlawati Devi"), ("inder jeet", "Indrajeet"), ("dr  arjun mohan", "A M VERMA"), ("sunitta", "Suneeta Rani"), ("MOHD RAFI", "Mohammad Rafi"), ("ravi 2", "Ravi Shankar"), ("geeta rani", "Gita Rani"),
        ("shanti", "Smt Shanti Devi"), ("PREM LATA", "Premlata"), ("baby of meena", "Rakesh Kumar"), ("", "Rakesh"), ("7", "Rakesh")]
OTHER = [("shobha rani", "Imran Khan"), ("vijay kumar", "Nasreen"), ("KAVITA", "Om Prakash"), ("farhan ali", "Pushpa Devi"), ("deepak mathur", "Zubaida Begum")]

CHILD = r'''
import datetime as dt, json, os, sqlite3, sys
sys.path.insert(0, sys.argv[1]); import records as R, check_screens as C
con = sqlite3.connect(sys.argv[2]); con.row_factory = sqlite3.Row; R._db = lambda: con; R.drive_list = lambda f: ([], "")
what, out = sys.argv[3], sys.argv[4]; o = {}
if what == "plan":
    fs = []
    for r in con.execute("SELECT src_id, orig_name, file_time FROM xray_filing WHERE file_time<>'' AND orig_name<>''"):
        u = dt.datetime.fromisoformat(r["file_time"]) - dt.timedelta(hours=5, minutes=30)
        fs.append(dict(id=r["src_id"], name=r["orig_name"], mimeType="image/jpeg", modifiedTime=u.strftime("%Y-%m-%dT%H:%M:%S.000Z")))
    o = {r["id"]: [r["kind"], r["cid"], r["proposed"], r["verdict"]] for r in R.xray_plan(con, fs)}
    try:
        import xray_name_guard as G
        os.environ["S1412_OFF"] = "/none"; G.OFF = "/none"
        o = dict(plan=o, strange=[r["id"] for r in fs if G.stranger(R, con, r["name"], o[r["id"]][1])])
    except ImportError:
        o = dict(plan=o, strange=[])
elif what == "like":
    import xray_name_guard as G
    P = json.loads(sys.argv[5]); R._s772_names = lambda c, i: [i]; o = [G.stranger(R, con, a + ".jpg", b) for a, b in P]
elif what == "state":
    m = R.s1025_match(con); o = [m.state(d, c) for d, c in json.loads(sys.argv[5])]
json.dump(o, open(out, "w"))
'''
def child(code, db, what, T, *a, **env):
    out = T + "/o.json"; e = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", TZ="Asia/Kolkata", S1412_OFF="/none", FINANCE_DB=db); e.update(env)
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", CHILD, code, db, what, out] + list(a), env=e, cwd=T, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if p.returncode: raise RuntimeError(re.sub(r"\d{3,}", "#", p.stdout.decode()[-300:]))
    return json.load(open(out))
def tool(code, db, *a):
    e = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", TZ="Asia/Kolkata", S1412_OFF="/none", FINANCE_DB=db)
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", code + "/xray_name_guard.py"] + list(a), env=e, cwd="/", stdout=subprocess.PIPE, stderr=subprocess.STDOUT); t = p.stdout.decode()
    m = re.search(r"GUARD (\d+) under .* certain (\d+) \. moved (\d+)", t)
    return [int(x) for x in m.groups()] if m else t[-200:]
def files(db): return sqlite3.connect(db).execute("SELECT id, clinic_id, day, file_name, state FROM record_file ORDER BY id").fetchall()

def walk(old, new, fin, live):
    R = []; T = tempfile.mkdtemp(prefix="s1412w_"); os.chmod(T, 0o700)
    def ok(n, c, why=""):
        R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:200]))
    try:
        db = T + "/f.db"; s = sqlite3.connect("file:%s?mode=ro" % live, uri=True, timeout=30); d = sqlite3.connect(db); s.backup(d); d.close(); s.close()
        for n, src in (("co", old), ("cn", new), ("cm", new)):
            os.makedirs(T + "/" + n)
            for f in os.listdir(fin):
                if f.endswith(".py"): shutil.copy(fin + "/" + f, T + "/" + n)
            for f in ("records.py", "check_screens.py") + (("xray_name_guard.py",) if n == "cn" else ()): shutil.copy(src + "/" + f, T + "/" + n)
        if os.path.exists(T + "/co/xray_name_guard.py"): os.remove(T + "/co/xray_name_guard.py")
        if os.path.exists(T + "/cm/xray_name_guard.py"): os.remove(T + "/cm/xray_name_guard.py")
        co, cn, cm = T + "/co", T + "/cn", T + "/cm"
        L = child(cn, db, "like", T, json.dumps(SAME + OTHER))
        ok("01 made-up names: %d likenesses let through, %d strangers caught" % (len(SAME), len(OTHER)), L == [False] * len(SAME) + [True] * len(OTHER), L)
        a, b = child(co, db, "plan", T)["plan"], child(cn, db, "plan", T); st, b = set(b["strange"]), b["plan"]
        held = [k for k in a if a[k][0] in ("ok", "differ") and b[k][0] == "check"]; ch = [k for k in a if a[k] != b[k]]
        ok("02 every photo ever filed, planned again: %d photos, %d now held, each with a stranger's name" % (len(a), len(held)), len(a) > 100 and all(k in st for k in held) and len(a) == len(b), len(held))
        ok("03 nobody's photo goes to a new ID by the plan: the others keep theirs (%d better named)" % (len(ch) - len(held)), all(a[k][1] == b[k][1] for k in a) and not [k for k in ch if k not in held and b[k][0] == "check"])
        ok("04 control: the files before file those same photos under the ID typed", len(held) >= 3 and all(a[k][2] for k in held), len(held))
        ok("05 the guard's file missing, or its switch off: the plan as it was", child(cm, db, "plan", T)["plan"] == a and child(cn, db, "plan", T, S1412_OFF=db)["plan"] == a)
        au0 = sqlite3.connect(db).execute("SELECT COUNT(*) FROM audit_log WHERE action='s1412_xray_shown'").fetchone()[0]
        was = files(db); l0 = tool(cn, db, "--list")
        ok("06 the list changes nothing: %s filed under a stranger, %s certain" % tuple(l0[:2]), files(db) == was and l0[2] == 0 and l0[0] >= l0[1], l0)
        m = tool(cn, db, "--move", "--from", "2026-12-14", "--to", "2026-12-15"); now = files(db); df = [(x, y) for x, y in zip(was, now) if x != y]
        ok("07 the photos of 14 and 15-Dec: %s certain, %s moved; no other photo touched, none lost" % (m[1], m[2]), m[1] == m[2] == len(df) and len(was) == len(now) and all(x[0] == y[0] and x[4] == y[4] == "ok" and x[1] != y[1] for x, y in df), m)
        z = child(cn, db, "state", T, json.dumps([[y[2], y[1]] for _x, y in df])) if df else []
        ok("08 the X-ray days they belong to read 'filed'; nothing left to move there", all(x == "filed" for x in z) and tool(cn, db, "--list", "--from", "2026-12-14", "--to", "2026-12-15")[1] == 0, z)
        au = sqlite3.connect(db).execute("SELECT COUNT(*) FROM audit_log WHERE action='s1412_xray_shown'").fetchone()[0] - au0
        tool(cn, db, "--back")
        ok("09 every move is in the audit log, and --back puts all of them back as they were", au == m[2] and files(db) == was, au)
        src = open(new + "/xray_name_guard.py", encoding="utf-8").read() + open(K_ + "/README.md", encoding="utf-8").read() if os.path.exists(K_ + "/README.md") else ""
        ok("10 no clinic ID and no phone number in the kit's own words", not re.search(r"(?<![\w.-])[78]\d{3}(?![\w-])|\b[6-9]\d{9}\b", src))
    except Exception as ex:                                         # noqa: BLE001
        ok("the walk ran", False, repr(ex))
    finally:
        shutil.rmtree(T, ignore_errors=True)
    print("RESULT S1412 %d/10" % sum(R))
K_ = os.path.dirname(os.path.abspath(__file__))
if __name__ == "__main__":
    walk(*[os.path.abspath(x) for x in sys.argv[1:5]])
