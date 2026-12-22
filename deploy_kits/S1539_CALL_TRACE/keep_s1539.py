#!/usr/bin/env python3
"""keep_s1539.py -- the one store S1539 writes: /root/portal/phone_rec.db, table kv.  start DAY | wait | keep (runs the trace, keeps its lines as md_note, which his own page's data carries) | undo"""
import os, sqlite3, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
DB = os.environ.get("PHONE_REC_DB", os.environ.get("ROOT", "/root") + "/portal/phone_rec.db")


def con():
    return sqlite3.connect("file:%s?mode=rw" % DB, uri=True, timeout=15, isolation_level=None)


def get(k):
    c = con()
    r = c.execute("SELECT v FROM kv WHERE k=?", (k,)).fetchone()
    c.close()
    return r[0] if r else ""


def put(k, v):
    c = con()
    c.execute("INSERT OR REPLACE INTO kv VALUES (?,?)", (k, v))
    c.close()


def main(a):
    if a[0] == "start":
        old = get("start")
        if not old:
            sys.exit("no start in the store")
        if not get("s1539_start"):
            put("s1539_start", old)
        if old > a[1] + " 00:00:00":
            put("start", a[1] + " 00:00:00")
        print("the phone's recordings are taken from", get("start")[:10])
    elif a[0] == "wait":
        was, t = get("md_list"), time.time()
        while time.time() - t < float(os.environ.get("WAIT_S", "170")):
            if get("md_list") != was:
                print("the phone sent its list")
                return
            time.sleep(float(os.environ.get("NAP", "5")))
        print("the phone sent no list just now")
    elif a[0] == "keep":
        import contextlib, io
        import trace_s1539 as T
        with contextlib.redirect_stdout(io.StringIO()):
            s = T.main()
        put("md_note", s)
        bad = [x for x in s.splitlines() if "cannot be read" in x]
        print("the trace is kept: %d lines, %d part(s) that could not be read" % (len(s.splitlines()), len(bad)))
    elif a[0] == "undo":
        old = get("s1539_start")
        if old:
            put("start", old)
        c = con()
        c.execute("DELETE FROM kv WHERE k='s1539_start'")
        c.execute("UPDATE kv SET v='' WHERE k='md_note'")
        c.close()
        print("the start is", get("start")[:10], "again")


if __name__ == "__main__":
    main(sys.argv[1:])
