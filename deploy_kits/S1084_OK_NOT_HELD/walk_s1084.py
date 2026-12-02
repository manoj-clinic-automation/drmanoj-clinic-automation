#!/usr/bin/env python3
"""walk_s1084.py -- S1084_OK_NOT_HELD on a COPY of the database (never the live one). Counts and medicine names only.
usage: python walk_s1084.py <code dir> <db copy> [--control]   (the copy is copied again inside; the given file is never written)
--control: run on the live (FROM) files -- the checks that must go red are counted."""
import os, shutil, sqlite3, sys, tempfile, json

code, src_db = sys.argv[1], sys.argv[2]
sys.path.insert(0, code)
os.chdir(code)
tmp = tempfile.mkdtemp(prefix="w1084_")
db = os.path.join(tmp, "f.db")
shutil.copy(src_db, db)
res = []


def chk(n, ok, msg):
    res.append((n, bool(ok)))
    print("%s %s  %s" % (n, "PASS" if ok else "FAIL", msg))


import order_sheet as OS, order_d1053 as D, order_today as T   # noqa: E402
con = sqlite3.connect(db)
con.row_factory = sqlite3.Row
has = hasattr(D, "KIT_S1084")
q = D.questions(con)
chk("W01", q["pending"] == 0, "questions pending=%s old=%d raised=%d hidden=%s" % (q["pending"], len(q["old"]), len(q["raised"]), q.get("hidden_n")))
ok2, why = has, []
if has:
    m = D._s1084_flow(con)
    base = D._s1084_questions_before(con)
    kept = {(o["kind"], o["ref"]) for o in q["old"]}
    for o in base["old"]:
        lid = D._s1084_line_id(con, o)
        st = m.get(lid) if lid is not None else None
        want = D.s1084_asked(st)
        got = (o["kind"], o["ref"]) in kept
        why.append("%s %s %s -> %s" % (o["kind"], o["item"], st, "asked" if got else "hidden"))
        if want != got:
            ok2 = False
chk("W02", ok2, "each old line follows the flow's reading: " + " | ".join(why))
key, ns = D.sheet_now(con)
con.execute("DELETE FROM order_d1053_final WHERE sheet_key=?", (key,))
con.commit()
body, code_ = D.make_final(con, "walk")
chk("W03", code_ == 200 and D.final_row(con, key) is not None, "make_final on the copy's newest sheet %s -> %s %s" % (key, code_, json.dumps(body)[:80]))
# W04: the owner's page on a Marg-sheet day
con.execute("DELETE FROM order_d1053_final WHERE sheet_key=?", (key,))
today = OS.today().isoformat()
if ns:
    con.execute("UPDATE order_sheet SET newest_date=? WHERE id=?", (today + str(ns.get("newest_date") or "")[10:], int(ns["id"])))
try:
    con.execute("DELETE FROM order_day_road WHERE day=?", (today,))
except sqlite3.Error:
    pass
con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('order.source','marg_sheet')")
con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('order.d1053','1')")
con.commit()
p = T.payload(con, "owner", "manoj")
pd = T.payload(con, "darpan", "darpan")
chk("W04", bool(p.get("s1084")) and not pd.get("s1084"), "owner payload s1084=%s · Darpan's payload has none=%s" % (p.get("s1084"), not pd.get("s1084")))
owner = next(iter(T._owners(con)), "manoj")
r, c = T.act(con, "owner", owner, {"do": "final"})
chk("W05", c == 200 and (r or {}).get("d1053") and D.final_row(con, key) is not None,
    "his OK on a Marg-sheet day = Darpan's final: %s %s, final by %s" % (c, json.dumps(r)[:90], (D.final_row(con, key) or {}).get("by")))
p2 = T.payload(con, "owner", owner)
chk("W06", not p2.get("s1084"), "after the OK the button is gone (s1084=%s)" % p2.get("s1084"))
con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('s1084.on','0')")
con.commit()
q0 = D.questions(con)
b0 = D._s1084_questions_before(con) if has else q0
chk("W07", q0["pending"] == b0["pending"] and len(q0["old"]) == len(b0["old"]), "s1084.on=0: questions exactly as before (pending %s)" % q0["pending"])
chk("W08", getattr(T, "S1084_OWNER_PATCHED", False) and T.OWNER_HTML.count("OK — Darpan") == 1, "his page carries the one new button")
con.close()
shutil.rmtree(tmp, ignore_errors=True)
n = sum(1 for _, ok in res if ok)
if "--control" in sys.argv:
    print("CONTROL: %d/%d went red as they must" % (len(res) - n, len(res)))
    sys.exit(0)
print("S1084 walk %d/%d" % (n, len(res)))
sys.exit(0 if n == len(res) else 1)
