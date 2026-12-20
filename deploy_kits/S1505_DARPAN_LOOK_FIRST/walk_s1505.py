#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1505.py <code dir> <old code dir> <copy of finance.db> <copy of spine.db> -- S1505_DARPAN_LOOK_FIRST, on its own copy; sends nothing.
A new Marg sheet is made on the copy from the fullest of the last sheets (dated today, newest), four of its dealers are given an open
"out of stock" for one of its lines each (so at least four lines need a look), and Darpan's and the owner's doors are walked through the
app's own test client in a child process on <code dir>. The old files (the control) must fail."""
import datetime as dt, json, os, shutil, sqlite3, subprocess, sys

CHILD = r'''
import os, sys, json, sqlite3, datetime as dt
DB = os.environ["FINANCE_DB"]
RES = []
def ok(code, name, good, why=""):
    RES.append(bool(good)); print("%s %s %s%s" % ("ok " if good else "RED", code, name, "" if good else "  -- " + str(why)[:300])); sys.stdout.flush()
def fin():
    print("WALK %d/%d" % (sum(RES), 16)); sys.exit(0)
c = sqlite3.connect(DB, timeout=60); c.row_factory = sqlite3.Row
import order_book as OB
# ---- the made-up sheet: the fullest of the last six sheets, again, dated today and newest
src = c.execute("SELECT first_sheet, COUNT(*) n FROM order_sheet_line WHERE first_sheet IN (SELECT id FROM order_sheet ORDER BY id DESC LIMIT 6) "
                "AND state<>'lapsed' GROUP BY first_sheet ORDER BY n DESC, first_sheet DESC LIMIT 1").fetchone()
sid = int(c.execute("SELECT MAX(id) FROM order_sheet").fetchone()[0]) + 1
T = dt.date.today().isoformat(); NOW = dt.datetime.now().replace(microsecond=0).isoformat()
c.execute("INSERT INTO order_sheet (id, md5, name, source, stamp, taken_at, newest_date, n_lines) VALUES (?,?,?,?,?,?,?,?)",
          (sid, "walk_s1505", "walk_s1505.xls", "push", T.replace("-", "") + "-235959", NOW, T, src["n"]))
cols = [r[1] for r in c.execute("PRAGMA table_info(order_sheet_line)") if r[1] != "id"]
for r in c.execute("SELECT %s FROM order_sheet_line WHERE first_sheet=? AND state<>'lapsed' ORDER BY id" % ",".join(cols), (src["first_sheet"],)).fetchall():
    d = dict(zip(cols, r)); d.update(entry_no="W" + str(d["entry_no"]), state="to_order", order_id=None, reorder_day=None, marg_date=None, marg_bill=None,
                                     marg_seen_at=None, first_sheet=sid, last_sheet=sid, line_date=T, created_at=NOW, updated_at=None)
    c.execute("INSERT INTO order_sheet_line (%s) VALUES (%s)" % (",".join(cols), ",".join("?" * len(cols))), [d[k] for k in cols])
seed, seen = [], set()
for r in c.execute("SELECT id, item, supplier, supplier_norm FROM order_sheet_line WHERE first_sheet=? ORDER BY id", (sid,)).fetchall():
    if r["supplier_norm"] in seen or len(seed) >= 4:
        continue
    seen.add(r["supplier_norm"]); seed.append(int(r["id"]))
    c.execute("INSERT INTO order_s778_na (item_norm, item, supplier_norm, vendor, at, status) VALUES (?,?,?,?,?, 'keep')",
              (OB.inorm(r["item"]), r["item"], r["supplier_norm"], r["supplier"], "2000-01-01T00:00:00"))
c.execute("DELETE FROM setting WHERE key='look.on'")
c.commit()
import finance_app as FA
app = FA.app; app.testing = True
U = {"u": None}
FA.current_user = lambda *a, **k: U["u"]
try:
    import purchase_app; purchase_app._assets_db = os.environ.get("ASSETS_DB") or purchase_app._assets_db
except Exception:
    pass
cl = app.test_client()
import order_today as OT
OWNER = sorted(OT._owners(c))[0] if OT._owners(c) else "manoj"
def as_(who, role): U["u"] = {"user": who, "role": role, "roles": [role], "name": who}
def get(p):
    r = cl.get(p); return r.status_code, (r.get_json(silent=True) or {})
def post(p, b):
    r = cl.post(p, json=b); return r.status_code, (r.get_json(silent=True) or {})
def ln(j, i):
    return ([l for l in ((j.get("look") or {}).get("lines") or []) if l["line_id"] == i] or [{}])[0]
BU = "/finance/darpan/kal/api/order"
as_("darpan", "maker")
s, j = get(BU)
L = j.get("look") or {}
have = {l["line_id"] for l in L.get("lines") or []}
ok("W1", "a new sheet: the tab carries the look list, the four seeded lines in it, none answered (%s lines)" % L.get("n"),
   s == 200 and set(seed) <= have and L.get("left") == L.get("n") and L.get("can") is True, (s, L.get("n"), L.get("left"), sorted(have), seed))
n = L.get("n") or 0
s, j = post(BU + "/d1053", {"do": "final"})
ok("W2", "Darpan's OK refused while the list waits (409 look, the count left)", s == 409 and j.get("error") == "look" and j.get("look_left") == n, (s, j))
A, B, C, D = (seed + [0, 0, 0, 0])[:4]
s, j = post(BU + "/look", {"do": "keep", "line_id": A})
ok("W3", "Rakho is recorded with his name", s == 200 and ln(j, A).get("answer") == "keep" and ln(j, A).get("by") == "darpan" and j["look"]["left"] == n - 1, (s, j.get("message"), ln(j, A)))
s, j0 = get(BU); q0 = ln(j0, B).get("qty")
s, j = post(BU + "/look", {"do": "qty", "delta": 1, "line_id": B})
ok("W4", "+ raises the card line's quantity and answers the line", s == 200 and ln(j, B).get("answer") == "qty" and (ln(j, B).get("qty") or 0) > (q0 or 0), (s, q0, ln(j, B)))
s, j = post(BU + "/look", {"do": "remove", "line_id": C})
ok("W5", "Hatao takes the line off the order and answers it", s == 200 and ln(j, C).get("answer") == "remove" and ln(j, C).get("on_card") is False, (s, j.get("message"), ln(j, C)))
s, j = post(BU + "/look", {"do": "undo", "line_id": C})
ok("W6", "Badlo after Hatao puts the line back on the order, to be answered again", s == 200 and ln(j, C).get("answer") is None and ln(j, C).get("on_card") is True, (s, j.get("message"), ln(j, C)))
x = ln(j, D)
s, j = post(BU + "/book", {"do": "remove", "sn": x.get("sn"), "src": "sheet", "ref": str(D), "item": x.get("item")})
ok("W7", "a ✕ in the order list below answers the look line too", s == 200 and ln(j, D).get("answer") == "remove", (s, j.get("message"), ln(j, D)))
as_(OWNER, "checker")
s, j = post(BU + "/look", {"do": "keep", "line_id": C})
ok("W8", "the owner cannot answer Darpan's list (403)", s == 403, (s, j))
s, j = get(BU + "/look")
ok("W9", "the read-only door, for the owner: the list and the count left, no taps", s == 200 and j.get("on") and (j.get("look") or {}).get("left") == n - 3
   and (j.get("look") or {}).get("can") is False and "after" in j, (s, j.get("look", {}).get("left")))
try:
    import look_first as LF
    c2 = sqlite3.connect(DB, timeout=60); c2.row_factory = sqlite3.Row
    ok("W10", "the owner's own OK is not held (gate answers nothing for %s)" % OWNER, LF.gate(c2, OWNER) is None and LF.gate(c2, "darpan") is not None)
    c2.execute("UPDATE setting SET value='0' WHERE key='look.on'"); c2.commit()
    as_("darpan", "maker"); s, j = get(BU)
    off_ok = s == 200 and "look" not in j and LF.gate(c2, "darpan") is None
    c2.execute("UPDATE setting SET value='1' WHERE key='look.on'"); c2.commit(); c2.close()
    ok("W11", "look.on 0: no list on the tab and the OK not held", off_ok, (s, "look" in j))
except Exception as e:
    ok("W10", "the owner's own OK is not held", False, repr(e)); ok("W11", "look.on 0", False, repr(e))
as_("darpan", "maker")
s, j = get(BU)
for l in (j.get("look") or {}).get("lines") or []:
    if not l.get("answer") and l.get("on_card"):
        post(BU + "/look", {"do": "keep", "line_id": l["line_id"]})
s, j = get(BU)
left = (j.get("look") or {}).get("left")
s, j = post(BU + "/d1053", {"do": "final"})
ok("W12", "every line answered: Darpan's OK goes", left == 0 and s == 200, (left, s, j.get("message")))
s, j = post(BU + "/look", {"do": "undo", "line_id": A})
ok("W13", "after the OK the list does not change (409 locked)", s == 409 and j.get("error") == "locked", (s, j))
s, j = get(BU)
AF = j.get("look_after") or {}
ok("W14", "after the OK the tab reads the order dealer by dealer (%d dealers)" % len(AF.get("dealers") or []),
   s == 200 and AF.get("dealers") and all(d.get("word") for d in AF["dealers"]) and (j.get("look") or {}).get("final") is True, (s, AF))
r = c.execute("SELECT COUNT(*), SUM(CASE WHEN by='darpan' AND at IS NOT NULL THEN 1 ELSE 0 END) FROM order_look_act").fetchone() if \
    c.execute("SELECT 1 FROM sqlite_master WHERE name='order_look_act'").fetchone() else (0, 0)
ok("W15", "each tap kept with name and time (%s rows)" % r[0], r[0] and r[0] >= 6 and r[0] == r[1], tuple(r))
fr = c.execute("SELECT by FROM order_d1053_final WHERE sheet_key=?", ("sheet:%d" % sid,)).fetchone()
ok("W16", "the OK recorded as Darpan's, for the new sheet", fr and fr[0] == "darpan", fr)
fin()
'''


def main():
    code, old, db, sp = [os.path.abspath(x) for x in sys.argv[1:5]]
    w = os.path.join(os.path.dirname(db), "s1505_walk_%d" % os.getpid())
    shutil.rmtree(w, ignore_errors=True); os.makedirs(w)
    try:
        p = os.path.join(w, "w.db")
        s = sqlite3.connect("file:%s?mode=ro" % db, uri=True); d = sqlite3.connect(p); s.backup(d); s.close(); d.close()
        env = dict(os.environ, FINANCE_DB=p, SPINE_DB=sp, PYTHONDONTWRITEBYTECODE="1", ORDER_BOOK_LOCK=os.path.join(w, "book.lock"),
                   PYTHONPATH=":".join([code, os.environ.get("PYTHONPATH", "")]), ORDER_PUSH_STUB=os.path.join(w, "push.txt"),
                   OWNER_NOTICE_STUB=os.path.join(w, "note.txt"))
        env.pop("ORDER_TODAY", None)
        r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-c", CHILD], cwd=code, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True, timeout=900)
        lines = [l for l in r.stdout.splitlines() if l[:3] in ("ok ", "RED") or l.startswith("WALK ") or "Traceback" in l or "Error" in l[:40]]
        n_ok = sum(1 for l in lines if l.startswith("ok "))
        for l in lines:
            if not l.startswith("WALK "):
                print(l)
        print("WALK %d/16" % n_ok)
    finally:
        shutil.rmtree(w, ignore_errors=True)


if __name__ == "__main__":
    main()
