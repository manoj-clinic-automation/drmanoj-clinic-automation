#!/usr/bin/env python3
"""walk_s1475.py <code dir> <a copy of finance.db> -- S1475_DARPAN_LIST_HIDDEN. Works only on its own copy of the copy; sends nothing (push stub)."""
import datetime as dt, json, os, shutil, sqlite3, sys, tempfile
CODE, SRC = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
T = tempfile.mkdtemp(prefix="w1475_"); STUB = os.path.join(T, "push.jsonl")
os.environ.update(ORDER_PUSH_STUB=STUB, ORDER_DAY_WATCH_NOW="2026-12-14T17:05", FINANCE_DB=os.path.join(T, "w.db"))
sys.path.insert(0, CODE); os.chdir(CODE)
s = sqlite3.connect("file:%s?mode=ro" % SRC, uri=True); d = sqlite3.connect(os.environ["FINANCE_DB"]); s.backup(d); d.close(); s.close()
N = [0, 0]
def ck(code, what, ok, got=""):
    N[1] += 1; N[0] += bool(ok); print("%s %s %s%s" % ("ok " if ok else "RED", code, what, "" if ok else " -- got %s" % str(got)[:200]))
def put(c, k, v):
    c.execute("INSERT INTO setting (key,value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (k, v)); c.commit()
con = sqlite3.connect(os.environ["FINANCE_DB"]); con.row_factory = sqlite3.Row
try:
    import darpan_book as B, order_d1053 as D, order_sheet as OS, order_day_watch as W
    today = OS.today(); key, ns = D.sheet_now(con)
    if D.final_row(con, key) is None:
        con.execute("INSERT INTO order_d1053_final (sheet_key,day,at,by,counts) VALUES (?,?,?,?,?)", (key, today.isoformat(), today.isoformat() + "T10:00:00", "darpan", "{}"))
    def at(iso): con.execute("UPDATE order_d1053_final SET at=?, day=? WHERE sheet_key=?", (iso, iso[:10], key)); con.commit()
    old = today - dt.timedelta(days=2)
    at(old.isoformat() + "T14:47:26"); t = B.tab(con, "staff")
    ck("W1", "an OK two days old still locks the list", t["locked"] is True and t["can"] is False, t["locked"])
    ck("W2", "it carries its own day", t.get("ok_day") == B.day_text(old), t.get("ok_day"))
    ck("W3", "it is not called today's", t.get("ok_today") is False, t.get("ok_today"))
    ck("W4", "the time and the name stay; the page's day is today", (t["ok_at"], t["ok_by"], t["day_text"]) == ("14:47", D.who_name(D.final_row(con, key)["by"]), B.day_text(today)), (t["ok_at"], t["day_text"]))
    at(today.isoformat() + "T10:23:00"); t = B.tab(con, "staff")
    ck("W5", "today's OK is today's", t.get("ok_today") is True and t.get("ok_day") == B.day_text(today) and t["locked"], (t.get("ok_today"), t.get("ok_day")))
    con.execute("DELETE FROM order_d1053_final WHERE sheet_key=?", (key,)); con.commit(); t = B.tab(con, "staff")
    ck("W6", "no OK: open, no day, not today's", t["locked"] is False and t["can"] is True and t.get("ok_day") == "" and t.get("ok_today") is False, (t["locked"], t.get("ok_day")))
    ck("W7", "a spoilt time never breaks the tab", hasattr(B, "_ok_day") and B._ok_day({"at": "x"}) == "" and B._ok_day(None) == "")
    W.ensure(con); put(con, "sysorder.on", "0"); put(con, "orderwatch.on", "1")
    con.execute("DELETE FROM order_day_watch WHERE day='2026-12-14'"); con.commit()
    put(con, "orderwatch.box", "1"); b1 = W.box(con); put(con, "orderwatch.box", "0"); b0 = W.box(con)
    ck("W8", "the switch: 1 = the system's list comes, 0 = it does not", bool(b1 and b1["n"]) and b0 is None, (bool(b1), b0))
    r = W.tick(con); rows = [json.loads(x) for x in open(STUB, encoding="utf-8")] if os.path.exists(STUB) else []
    ck("W9", "with the list hidden the 17:00 push still goes to both", r.get("told") is True and sorted(x["user"] for x in rows) == ["darpan", "manoj"], (r, len(rows)))
    h = open(os.path.join(CODE, "darpan_kal.html"), encoding="utf-8").read()
    ck("W10", "the page: the OK line takes the OK's own day", "e27(B.ok_day||B.day_text)+' '+e27(B.ok_at)" in h and "'✓ OK — '+e27(B.day_text)" not in h)
    ck("W11", "the page: an older OK is the last order's, and the next list is awaited", "पिछला ऑर्डर OK" in h and "नई Marg सूची अभी नहीं आई" in h)
    ck("W12", "the page: 'Aaj ... OK hua' never for an older OK", "B.locked&&B.ok_today!==false&&!B.n_lines" in h)
except Exception as e:                                          # noqa: BLE001
    import traceback; traceback.print_exc(); ck("WX", "the walk ran to its end", False, repr(e))
finally:
    con.close(); shutil.rmtree(T, ignore_errors=True)
print("WALK %d/%d" % (N[0], 12 if N[1] < 12 else N[1]))
sys.exit(0 if N[0] == N[1] else 1)
