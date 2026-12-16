#!/usr/bin/env python3
"""walk_s1422.py <old slip_log.py> <new slip_log.py> <old duty map or -> <new duty map> <live finance dir> -- made-up X-ray slips (IDs W1.., nobody's) in a
store of its own, a pinned clock, no live store opened. 'RESULT S1422 n/8'."""
import importlib.util, json, os, shutil, sqlite3, subprocess, sys, tempfile
sys.dont_write_bytecode = True
C = {  # id: (day, typed at, Docterz's shift or '')
 "W1": ("2026-12-15", "19:10", ""), "W2": ("2026-12-15", "11:00", "Evening"), "W3": ("2026-12-16", "11:30", "Morning"), "W4": ("2026-12-16", "12:10", ""), "W5": ("2026-12-16", "18:40", ""), "W6": ("2026-12-14", "18:40", "Evening")}
T = ("2026-12-16 07:59:00", "2026-12-16 08:00:00", "2026-12-16 09:15:00", "2026-12-16 14:59:00", "2026-12-16 15:00:00", "2026-12-16 17:05:00", "2026-12-16 22:00:00", "2026-12-17 09:00:00")
EV = {"W1", "W2"}

def make(p):
    c = sqlite3.connect(p)
    c.executescript("""CREATE TABLE slip(id INTEGER PRIMARY KEY, series, slip_no, day, clinic_id, state, logged_at, name_seen DEFAULT 'Made up');
      CREATE TABLE slip_item(id INTEGER PRIMARY KEY, slip_id, kind, code DEFAULT '', name DEFAULT 'view', qty DEFAULT 1, side DEFAULT '', price_p DEFAULT 0, sort DEFAULT 0);
      CREATE TABLE clinic_day_line(business_date, section, sn, patient, clinic_id, shift);
      CREATE TABLE xray_day_state(day, clinic_id, state, photo_id, at); CREATE TABLE xray_filing(src_id, clinic_id, day, state, action, planned_at, orig_name, name, file_id, done_at, verdict);
      CREATE TABLE record_file(id INTEGER PRIMARY KEY, clinic_id, kind, day, state, source, source_ref); CREATE TABLE record_check(key, kind, clinic_id, answer, note, answered_by, answered_at);
      CREATE TABLE pend_mark(key TEXT PRIMARY KEY, kind, clinic_id, day, act, at, by);""")
    for i, (k, (d, h, sh)) in enumerate(sorted(C.items()), 1):
        c.execute("INSERT INTO slip(id,series,slip_no,day,clinic_id,state,logged_at) VALUES(?,'xp',?,?,?,'ok',?)", (i, i, d, k, "%s %s:00" % (d, h))); c.execute("INSERT INTO slip_item(slip_id,kind) VALUES(?,'xray')", (i,))
        if sh: c.execute("INSERT INTO clinic_day_line VALUES(?,'xray',?,'Made up',?,?)", (d, i, k, sh))
    c.commit(); c.close()

def dump(code, db, out):
    sys.path.insert(0, code); import slip_log as S; r = {}
    for t in T:
        os.environ["SLIP_NOW"] = t.replace(" ", "T"); c = sqlite3.connect(db); c.row_factory = sqlite3.Row
        r[t] = sorted([x["clinic_id"], x["st"]] for x in S.xray_pending(c)); c.close()
    json.dump(r, open(out, "w"))

def run(sl, fin, db, tmp):
    d = tempfile.mkdtemp(dir=tmp)
    for f in os.listdir(fin):
        if f.endswith(".py") and ".bak" not in f: shutil.copy(fin + "/" + f, d)
    shutil.copy(sl, d + "/slip_log.py"); out = d + "/o.json"
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "dump", d, db, out], env=dict(os.environ, FINANCE_DB=db, TZ="Asia/Kolkata", PYTHONDONTWRITEBYTECODE="1"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if p.returncode or not os.path.exists(out): raise RuntimeError(p.stdout.decode()[-400:])
    return json.load(open(out))

def walk(so, sn, mo, mn, fin):
    R = []; tmp = tempfile.mkdtemp(prefix="s1422w_")
    def ok(n, c, why=""):
        R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:400]))
    try:
        db = tmp + "/f.db"; make(db); o, n = run(so, fin, db, tmp), run(sn, fin, db, tmp); ids = lambda r, t: {x[0] for x in r[t]}
        ok("01 the fault in the old file: at 9:15 last evening's X-rays are not on the list", not EV & ids(o, T[2]), o[T[2]])
        ok("02 now they are, from 8 in the morning, not before", EV <= ids(n, T[1]) and EV <= ids(n, T[2]) and not EV & ids(n, T[0]), (n[T[0]], n[T[1]]))
        ok("03 the same day's morning X-rays still from 3 pm, its evening ones not before the next morning", not {"W3", "W4"} & ids(n, T[3]) and {"W3", "W4"} <= ids(n, T[4]) and "W5" not in ids(n, T[6]) and "W5" in ids(n, T[7]), n)
        ok("04 from 3 pm the list is what it was, at 15:00, 17:05 and 22:00", all(ids(o, t) == ids(n, t) for t in T[4:7]), (o[T[5]], n[T[5]]))
        ok("05 'der ho gayi' a day after it fell due", dict(map(tuple, n[T[2]])).get("W6") == "late" and dict(map(tuple, n[T[5]])).get("W1") == "wait", n[T[2]])
        M = json.load(open(mn, encoding="utf-8")); sql = [d for d in M["duties"] if d["id"] == "alisha.xray_photo"][0]["due_sql"]; c = sqlite3.connect(db)
        def duty(t, q): return c.execute(q.replace("date('now','localtime','-7 day')", "date('%s','-7 day')" % t[:10]).replace("datetime('now','localtime'", "datetime('%s'" % t).replace("date('now','localtime'", "date('%s'" % t[:10])).fetchone()[0]
        ok("06 the duty on Subah ki entries counts the same as Report baaki, hour by hour", [duty(t, sql) for t in T] == [len(n[t]) for t in T], ([duty(t, sql) for t in T], [len(n[t]) for t in T]))
        if mo != "-":
            A = {d["id"]: d for d in json.load(open(mo, encoding="utf-8"))["duties"]}; B = {d["id"]: d for d in M["duties"]}; ch = [k for k in B if A.get(k) != B[k]]
        else: ch = ["alisha.xray_photo"]
        sys.path.insert(0, fin); import aaj_seed as SD; Q = {d["id"]: d.get("due_sql") or "" for d in M["duties"]}
        ok("07 no other duty changed; every floor piece of aaj_seed still fits once (F-1024)", ch == ["alisha.xray_photo"] and "alisha.xray_photo" not in SD.REWRITE and all(Q.get(k, "").count(v[0]) == 1 for k, v in SD.REWRITE.items()), ch)
        src = open(sn, encoding="utf-8").read(); m = tmp + "/m.py"; open(m, "w", encoding="utf-8").write(src.replace("'+1 day') || ' 08:00:00' END", "'+1 day') || ' 15:00:00' END")); z = run(m, fin, db, tmp)
        ok("08 control: the old hour back -> seen", z != n and z == o)
    except Exception as ex:                                         # noqa: BLE001
        ok("the walk ran", False, repr(ex))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("RESULT S1422 %d/8" % sum(R))

if __name__ == "__main__":
    if sys.argv[1] == "dump": dump(*sys.argv[2:5])
    else: walk(*[x if x == "-" else os.path.abspath(x) for x in sys.argv[1:6]])
