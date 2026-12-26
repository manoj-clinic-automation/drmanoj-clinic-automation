#!/usr/bin/env python3
"""walk_s1687.py -- kit S1687_WALK_GUARD_TABLES (the parent, S800, 26-Dec-2026). usage: walk_s1687.py <login_walk.py>
The guard's new part on made-up databases (no network, no clinic data): a mark carries every table's highest rowid beside the
version; a row added names its table; an update in place names none; a WITHOUT ROWID table is left out and the rest still judged;
a database nobody touched is not named; confirm_write (its page opener stubbed) blames a page only when the second open moves the
database again, and carries the tables of that second open; a busy database that moves by itself is not blamed; rows_words;
the installer's learned-list step (three rows out, the rest kept). The control: S1674's 2c0d5555 must go RED (it has no tables()).
Prints PASS/FAIL lines and 'RESULT S1687 k/N'."""
import importlib.util, json, os, shutil, sqlite3, sys, tempfile
RES = []


def check(name, cond, why=""):
    RES.append(bool(cond)); print("%s %s %s" % ("PASS" if cond else "FAIL", name, ("-- " + str(why)[:240]) if not cond else ""))


def main(path):
    scr = tempfile.mkdtemp(prefix="s1687walk_")
    try:
        f = os.path.join(scr, "f.db"); l = os.path.join(scr, "lab.db"); q = os.path.join(scr, "quiet.db")
        for p in (f, l, q):
            c = sqlite3.connect(p); c.executescript("PRAGMA journal_mode=WAL; CREATE TABLE t1 (id INTEGER PRIMARY KEY, v TEXT); CREATE TABLE t2 (id INTEGER PRIMARY KEY, v TEXT); "
                                                    "CREATE TABLE nr (k TEXT PRIMARY KEY, v TEXT) WITHOUT ROWID; CREATE TABLE z9 (id INTEGER PRIMARY KEY, v TEXT); "
                                                    "INSERT INTO t1 (v) VALUES ('a'); INSERT INTO t2 (v) VALUES ('b'); INSERT INTO nr VALUES ('k','v'); INSERT INTO z9 (v) VALUES ('z');"); c.commit(); c.close()
        os.environ.update({"WALK_DBS": "%s:%s:%s" % (f, l, q), "WALK_PORTAL_DIR": scr, "WALK_FIN_DIR": scr, "WALK_CONTROL_S": "0.05",
                           "WALK_CONFIG": os.path.join(scr, "cfg.json"), "WALK_LEARNED": os.path.join(scr, "learned.json"), "WALK_OUT": os.path.join(scr, "out.json")})
        s = importlib.util.spec_from_file_location("login_walk_s1687", path); LW = importlib.util.module_from_spec(s); s.loader.exec_module(LW)
        g = LW.Guard()
        m0 = g.mark()
        check("G01 the guard opens the three databases read-only and a mark carries (version, {table: highest rowid}) with t1, t2, z9 and not the WITHOUT ROWID table",
              len(g.cons) == 3 and all(isinstance(m0[p], tuple) and set(m0[p][1]) == {"t1", "t2", "z9"} and m0[p][1]["t1"] == 1 for p in (f, l, q)), {p: m0.get(p) for p in m0})
        c = sqlite3.connect(f); c.execute("INSERT INTO t1 (v) VALUES ('c')"); c.commit(); c.close()
        m1 = g.mark()
        check("G02 a row added to t1 of f.db: moved ['f.db'] and tables {'f.db': ['t1']}; lab.db and quiet.db not named",
              g.moved(m0, m1) == ["f.db"] and g.tables(m0, m1) == {"f.db": ["t1"]}, (g.moved(m0, m1), g.tables(m0, m1)))
        c = sqlite3.connect(f); c.execute("UPDATE t2 SET v='bb'"); c.commit(); c.close()
        m2 = g.mark()
        check("G03 an update in place in f.db: moved ['f.db'], no table named; rows_words says so",
              g.moved(m1, m2) == ["f.db"] and g.tables(m1, m2) == {"f.db": []} and "no row added or removed" in LW.rows_words(["f.db"], g.tables(m1, m2)), (g.tables(m1, m2)))
        c = sqlite3.connect(l); c.execute("INSERT INTO nr VALUES ('k2','v')"); c.execute("INSERT INTO z9 (v) VALUES ('zz')"); c.commit(); c.close()
        m3 = g.mark()
        check("G04 lab.db: a row into the WITHOUT ROWID table and one into z9 (after it alphabetically): z9 named, the mark not stopped by nr",
              g.moved(m2, m3) == ["lab.db"] and g.tables(m2, m3) == {"lab.db": ["z9"]}, (g.moved(m2, m3), g.tables(m2, m3)))
        check("G05 rows_words: 'f.db: rows moved in t1, t2 . lab.db: no row added or removed (...)'",
              LW.rows_words(["f.db", "lab.db"], {"f.db": ["t1", "t2"], "lab.db": []}).startswith("f.db: rows moved in t1, t2 . lab.db: no row added or removed"), LW.rows_words(["f.db", "lab.db"], {"f.db": ["t1", "t2"]}))
        # confirm_write with the page opener stubbed: the second open writes a row into t2 of f.db
        calls = []

        def fake_open(p, cookie, guard):
            calls.append(p)
            before = guard.mark()
            c = sqlite3.connect(f); c.execute("INSERT INTO t2 (v) VALUES ('w')"); c.commit(); c.close()
            after = guard.mark()
            return dict(code=200, final=p, verdict="ok", why="", title="x", moved=guard.moved(before, after), tables=guard.tables(before, after), body="")
        real_open = LW.open_as; LW.open_as = fake_open
        got = LW.confirm_write("/x", "ck", g, ["f.db"], {"f.db": ["t1"]})
        check("G06 confirm_write: the database moves again on the second open -> (['f.db'], {'f.db': ['t2']}) -- the SECOND open's table, not the first's",
              got == (["f.db"], {"f.db": ["t2"]}) and calls == ["/x"], got)
        got2 = LW.confirm_write("/y", "ck", g, ["quiet.db"], {})
        check("G07 confirm_write: a database the second open does not move is not blamed -> ([], {})", got2 == ([], {}), got2)
        # a busy database: moves by itself during the still second -> not blamed, no second open
        import threading, time

        def writer():
            for _ in range(6):
                c = sqlite3.connect(l); c.execute("INSERT INTO t1 (v) VALUES ('busy')"); c.commit(); c.close(); time.sleep(0.01)
        calls.clear(); th = threading.Thread(target=writer); th.start()
        got3 = LW.confirm_write("/z", "ck", g, ["lab.db"], {"lab.db": ["t1"]}); th.join()
        check("G08 a database written by its own jobs during the still moment is not blamed and the page is not opened again", got3 == ([], {}) and calls == [], (got3, calls))
        LW.open_as = real_open
        g.close()
        # the installer's learned-list step
        lp = os.path.join(scr, "learned.json")
        json.dump({"/finance/lab/statement": {"first": "x"}, "/finance/lab/b/changes": {"first": "x"}, "/finance/lab/pending": {"first": "x"}, "/other/page": {"first": "y"}}, open(lp, "w"))
        step = ("import json,sys; p=sys.argv[1]; d=json.load(open(p,encoding='utf-8')); n=0\n"
                "for k in ('/finance/lab/statement','/finance/lab/b/changes','/finance/lab/pending'):\n"
                "    n+=1 if d.pop(k,None) is not None else 0\n"
                "json.dump(d,open(p,'w',encoding='utf-8'),indent=1,sort_keys=True); print('LEARNED cleared %d, kept %d' % (n,len(d)))")
        import subprocess
        r = subprocess.run([sys.executable, "-c", step, lp], capture_output=True, text=True)
        d2 = json.load(open(lp))
        check("G09 the installer's learned step: the three lab rows out, the other kept, 'LEARNED cleared 3, kept 1'", r.stdout.strip() == "LEARNED cleared 3, kept 1" and list(d2) == ["/other/page"], (r.stdout, r.stderr[-120:], d2))
        r2 = subprocess.run([sys.executable, "-c", step, lp], capture_output=True, text=True)
        check("G10 run again: nothing more to clear, nothing lost", r2.stdout.strip() == "LEARNED cleared 0, kept 1", r2.stdout)
        check("G11 the file says S1687 in its header", "S1687_WALK_GUARD_TABLES" in open(path, encoding="utf-8").read(8000))
    except Exception as ex:                                                # noqa: BLE001
        check("G99 the walk stopped: %s" % type(ex).__name__, False, repr(ex)[:200])
    finally:
        shutil.rmtree(scr, ignore_errors=True)
    k = sum(RES); print("RESULT S1687 %d/%d" % (k, len(RES)))
    return 0 if k == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
