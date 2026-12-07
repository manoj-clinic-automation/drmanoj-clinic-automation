#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1168.py -- kit S1168_LATE_LISTS_BOOK, proven on a COPY of finance.db (never the live one). Run under PYTHONHASHSEED=0.
usage: python3 walk_s1168.py NEW_DIR OLD_DIR COPY.db [--control]
  NEW_DIR holds the kit's order_track.py + porders_s454.py beside the live files; OLD_DIR the live files. --control runs the same checks
  on OLD_DIR and prints how many went red. Every check takes its own copy (book.pages = the copy's words + 'lists'; the book's newest
  run set 10 minutes before now). The oracle reads order_book_line by its own SQL and light_all's own due times.
  Prints 'S1168 walk n/m' or 'CONTROL: k/m went red as they must'."""
import datetime as dt, json, os, re, shutil, sqlite3, sys, tempfile

args = [x for x in sys.argv[1:] if not x.startswith("--")]
CONTROL = "--control" in sys.argv
NEW, OLD, DB = args[0], args[1], args[2]
sys.path.insert(0, OLD if CONTROL else NEW)
NOW = dt.datetime.now().replace(second=0, microsecond=0)
TMP = tempfile.mkdtemp(prefix="w1168_")
REF = os.environ.get("S1168_REF") or ""
res = []


def ok(name, cond, info=""):
    res.append((name, bool(cond)))
    print("%s %s %s" % ("PASS" if cond else "FAIL", name, str(info)[:300]))


def copy(pages, book_at=None, drop_book=False):
    p = os.path.join(TMP, "c%d.db" % len(os.listdir(TMP)))
    shutil.copy(DB, p)
    c = sqlite3.connect(p)
    c.execute("UPDATE setting SET value=? WHERE key='book.pages'", (pages,))
    if drop_book:
        c.execute("DROP TABLE IF EXISTS order_book_line")
    else:
        c.execute("UPDATE order_book_run SET at=? WHERE id=(SELECT MAX(id) FROM order_book_run)",
                  (book_at or (NOW - dt.timedelta(minutes=10)).isoformat(),))
    c.commit()
    c.row_factory = sqlite3.Row
    return c


def free(c):
    try:
        c.close()
    except Exception:                                             # noqa: BLE001
        pass


import order_track as OT                                          # noqa: E402
import order_track_page as OTP                                    # noqa: E402
import porders_s454 as P4                                         # noqa: E402
from flask import Flask                                           # noqa: E402
APP = Flask("w1168")
APP.register_blueprint(P4.bp)

c0 = sqlite3.connect(DB)
PAGES0 = ",".join(p.strip() for p in str((c0.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone() or [""])[0] or "").split(",")
                  if p.strip() and p.strip().lower() != "lists")
free(c0)
ON = PAGES0 + ",lists"


def late_page(c, en):
    login = "manoj" if en else "reception"
    P4._auth_page = lambda: ({"name": login, "login": login, "_en": en}, c, "owner" if en else "sender", login, None)
    with APP.test_request_context("/finance/porders/s454/late"):
        h = P4.late_page()
    h = h[0] if isinstance(h, tuple) else h
    return h if isinstance(h, str) else h.get_data(as_text=True)


def reading(c):
    late = sorted(s["id"] for s in OT.late_orders(c, NOW))
    aw = sorted(s["id"] for s in OT.awaited(c, NOW))
    ol = OT.owner_line(c, NOW)
    rows = P4._s619_rows(c)
    return dict(late=late, awaited=aw, late_count=OT.late_count(c, NOW), owner=(ol or {}).get("text"),
                s619=sorted((s["id"], s["key"], bool(s["late"])) for s in rows), late_n=P4._s619_late_n(c),
                maal=sorted(int(o["id"]) for o in P4.maal_orders(c)))


ca = copy(PAGES0)
R0 = reading(ca)
H0 = len(re.findall(r"/api/s454/call'", late_page(ca, False)))
free(ca)
OLD0 = json.dumps(R0, sort_keys=True, default=str) + "|%d" % H0
REFSIG = None
if REF and CONTROL:
    open(REF, "w").write(OLD0)
elif REF and os.path.exists(REF):
    REFSIG = open(REF).read()
ok("W1 'lists' not named -> every list identical to the live files' reading (the control's)",
   CONTROL or (REFSIG is not None and OLD0 == REFSIG), "this run is the reference" if CONTROL else ("no reference" if REFSIG is None else ""))

# ---- the oracle: the book's own table by its own SQL + light_all's own due times
co = copy(ON)
RAW = OT.light_all(co, NOW)
BK = {}
for lid, oid, st, cp in co.execute("SELECT line_id, order_id, state, came_packs FROM order_book_line"):
    BK[int(lid)] = (int(oid), str(st), float(cp or 0))
want_late, want_aw = [], []
for s in RAW:
    booked = [BK[int(x["id"])] for x in s["lines"] if int(x["id"]) in BK]
    if not booked:
        if s["late"]:
            want_late.append(s["id"])
        elif not s["arrived"] and s.get("key") != "dropped":
            want_aw.append(s["id"])
        continue
    open_ = [b for b in booked if b[1] in ("on_the_way", "still_to_come")] + \
            [x for x in s["lines"] if int(x["id"]) not in BK and x["state"] in ("open", "part")]
    came = any(b[2] > 0 or b[1] == "came" for b in booked) or (len(booked) < len(s["lines"]) and s["arrived"])
    late = bool(s.get("due_at") and NOW > s["due_at"] and open_)
    if late:
        want_late.append(s["id"])
    elif not came and open_:
        want_aw.append(s["id"])
R1 = reading(co)
print("late: live %s -> book %s . awaited: live %s -> book %s" % (R0["late"], R1["late"], R0["awaited"], R1["awaited"]))
ok("W2 'lists' on: the late orders = the orders the book holds open past their own due time (oracle)", R1["late"] == sorted(want_late),
   (R1["late"], sorted(want_late)))
ok("W3 'lists' on: Maal aaya's awaited orders = nothing came yet by the book, not late, not let go (oracle)", R1["awaited"] == sorted(want_aw),
   (R1["awaited"], sorted(want_aw)))
dropped_late = [s["id"] for s in OT.late_orders(co, NOW) if all(BK.get(int(x["id"]), (0, "x"))[1] in ("dropped", "out_of_stock", "came")
                                                                 for x in s["lines"] if int(x["id"]) in BK) and any(int(x["id"]) in BK for x in s["lines"])]
ok("W4 no order is late whose every booked line the book reads dropped, out of stock or came", not dropped_late, dropped_late)
ok("W5 late_count, his Needs-you line and reception's home count say the same number",
   R1["late_count"] == len(R1["late"]) == R1["late_n"] and (R1["owner"] is None if not R1["late"] else ("%d late" % len(R1["late"])) in R1["owner"]),
   (R1["late_count"], R1["late_n"], R1["owner"]))
ok("W6 the S619 rows = the order list's rows (order_track_book.rows over light_all)",
   R1["s619"] == sorted((s["id"], s["key"], bool(s["late"])) for s in OTP._s1165_rows(co, NOW, OT.light_all(co, NOW))) if "track" in ON.split(",")
   else R1["s619"] == sorted((s["id"], s["key"], bool(s["late"])) for s in __import__("order_track_book").rows(co, NOW, OT.light_all(co, NOW))))
ok("W7 the Maal aaya list = the awaited orders", R1["maal"] == R1["awaited"], (R1["maal"], R1["awaited"]))
try:
    hs = [late_page(co, en) for en in (False, True)]
    n = [len(re.findall(r"/api/s454/call'", h)) for h in hs]
    ok("W8 reception's and his 'call karo' page draw one card per late order", n == [len(R1["late"])] * 2, (n, R1["late"]))
except Exception as e:                                            # noqa: BLE001
    ok("W8 the 'call karo' page draws", False, repr(e))
try:
    import order_flow_due as FD
    duty = FD.calc(co, NOW)["reception.order_arrival"]["ids"]
    ok("W9 every order her duty counts (order_flow.groups, S1160) is on her 'call karo' page", set(duty) <= set(R1["late"]), (duty, R1["late"]))
except Exception as e:                                            # noqa: BLE001
    ok("W9 the duty's late orders", False, repr(e))
sig_m = lambda c: json.dumps([(s["id"], s["key"], s["late"]) for s in OTP.model(c, True, NOW)["rows"]], default=str)   # noqa: E731
cm = copy(PAGES0)
m0 = sig_m(cm)
free(cm)
ok("W10 the order list itself (S1165) unchanged by 'lists'", sig_m(co) == m0)
free(co)
c3 = copy(ON, book_at=(NOW - dt.timedelta(hours=9, minutes=5)).isoformat())
ok("W11 a book older than 9 h -> every list as the live files' reading", json.dumps(reading(c3), sort_keys=True, default=str) == json.dumps(R0, sort_keys=True, default=str))
free(c3)
c4 = copy(ON, drop_book=True)
ok("W12 no book -> every list as the live files' reading", json.dumps(reading(c4), sort_keys=True, default=str) == json.dumps(R0, sort_keys=True, default=str))
free(c4)
c5 = copy(ON)
a = [s["id"] for s in OT.late_orders(c5, NOW, rows=OT.light_all(c5, NOW))]
ok("W13 a caller that passes its own rows keeps them", sorted(a) == sorted(s["id"] for s in OT.light_all(c5, NOW) if s["late"]))
free(c5)
shutil.rmtree(TMP, ignore_errors=True)
n = sum(1 for _, x in res if x)
if CONTROL:
    print("CONTROL: %d/%d went red as they must" % (len(res) - n, len(res)))
else:
    print("S1168 walk %d/%d" % (n, len(res)))
sys.exit(0)
