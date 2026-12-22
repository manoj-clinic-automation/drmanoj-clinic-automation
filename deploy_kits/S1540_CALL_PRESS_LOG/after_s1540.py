#!/usr/bin/env python3
"""after_s1540.py -- once, after the files are in: the press log begun and the past given back; the phone recordings the AI could not read are tried again; the web server's
presses since 21-Dec kept as phone_rec.db kv md_note (his own page's data carries it, his login alone)."""
import contextlib, io, os, sqlite3, sys
PD = os.environ.get("PD", "/root/portal")
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), PD]
import call_press as CP
CP.init()
if CP.since() == "":
    sys.exit("the press log did not begin")
try:
    print("BACKFILL %d calls without a number, %d given back" % CP.backfill())
except Exception as ex:                              # noqa: BLE001 -- the past alone
    print("BACKFILL not done: %s" % type(ex).__name__)
db = os.environ.get("PHONE_REC_DB", PD + "/phone_rec.db")
if os.path.exists(db):
    import trace_s1540 as T
    with contextlib.redirect_stdout(io.StringIO()):
        s = T.main()
    c = sqlite3.connect(db, timeout=15)
    n = c.execute("UPDATE rec SET st='text', tries=0, err='' WHERE st='fail' AND text<>'' AND ai=''").rowcount
    c.execute("INSERT OR REPLACE INTO kv VALUES ('md_note', ?)", (s,))
    c.commit()
    c.close()
    print("RECORDINGS to be read again: %d; web log lines kept: %d" % (n, len(s.splitlines())))
print("AFTER ok")
