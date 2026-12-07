#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1160.py -- kit S1160_FLOW_ON_BOOK, proven on a COPY of finance.db (never the live one). Run under PYTHONHASHSEED=0.
usage: python3 walk_s1160.py NEW_DIR OLD_DIR COPY.db [--control] [--now 'YYYY-MM-DD HH:MM']
  NEW_DIR holds the kit's order_flow.py + order_due_book.py beside the live files; OLD_DIR the live files. --control runs the same checks
  on OLD_DIR and prints how many went red. The copy is copied again per check (the book's newest run set 10 minutes before 'now');
  the oracle reads order_book_line by its own SQL, never through the kit. Prints 'S1160 walk n/m' or 'CONTROL: k/m went red as they must'."""
import datetime as dt, json, os, shutil, sqlite3, sys, tempfile

args = [x for x in sys.argv[1:] if not x.startswith("--")]
CONTROL = "--control" in sys.argv
NOW = dt.datetime.now().replace(second=0, microsecond=0)
if "--now" in sys.argv:
    NOW = dt.datetime.strptime(sys.argv[sys.argv.index("--now") + 1], "%Y-%m-%d %H:%M")
    args = [x for x in args if x != sys.argv[sys.argv.index("--now") + 1]]
NEW, OLD, DB = args[0], args[1], args[2]
sys.path.insert(0, OLD if CONTROL else NEW)
TMP = tempfile.mkdtemp(prefix="w1160_")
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
    return c


def ids(G, g):
    return sorted(int(r["id"]) for r in G[g] if r.get("id"))


def sig(G):
    return json.dumps({g: [(r.get("id"), r.get("group"), [(l.get("id"), l.get("state")) for l in r.get("lines") or []]) for r in G[g]]
                       for g in ("late", "way", "arr", "gap", "done")}, sort_keys=True, default=str) + json.dumps(G["counts"], sort_keys=True)


import order_flow as OF                                           # noqa: E402
import order_track as OT                                          # noqa: E402
import order_flow_due as OFD                                      # noqa: E402
base = getattr(OF, "_groups_before_s1160", OF.groups)
c0 = sqlite3.connect(DB)
PAGES0 = ",".join(p.strip() for p in str((c0.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone() or [""])[0] or "").split(",")
                  if p.strip() and p.strip().lower() != "flow")
DAY07 = bool(c0.execute("SELECT 1 FROM order_book_run WHERE at='2026-12-07T00:12:02'").fetchone()) and \
    not c0.execute("SELECT 1 FROM order_book_run WHERE at>'2026-12-07T00:12:02'").fetchone()
c0.close()
ON = PAGES0 + ",flow"

ca = copy(PAGES0)
G0 = base(ca, NOW, with_bills=False)
scope = {int(r["id"]): r for g in ("late", "way", "arr", "gap", "done") for r in G0[g] if r.get("id")}
# ---- the oracle: the book's own table, by its own SQL
co = copy(ON)
floor = OFD.staff_floor(co)
B = {}
for lid, oid, st, cp in co.execute("SELECT line_id, order_id, state, came_packs FROM order_book_line"):
    B.setdefault(int(oid), []).append((int(lid), str(st), float(cp or 0)))
O_LATE, O_FOLLOW, O_OPEN_LINES = [], [], {}
for oid, ls in B.items():
    r = scope.get(oid)
    if r is None or str(r["day"]) < floor:
        continue
    d = OT.due_at(co, r["created_at"])
    past = isinstance(d, dt.datetime) and NOW > d
    opn = [x for x in ls if x[1] in ("on_the_way", "still_to_come")]
    came = any(x[2] > 0 or x[1] == "came" for x in ls)
    if opn and past:
        O_OPEN_LINES[oid] = {x[0] for x in opn}
        if not came:
            O_LATE.append(oid)
        O_FOLLOW.append(oid)
O_LATE.sort(); O_FOLLOW.sort()
BOOKST = {lid: st for ls in B.values() for lid, st, _ in ls}

c1 = copy(PAGES0)
ok("W1 'flow' not named -> groups() identical to the old reading", sig(OF.groups(c1, NOW, with_bills=False)) == sig(G0))
c2 = copy(ON)
G2 = OF.groups(c2, NOW, with_bills=False)
d = OFD.calc(copy(ON), NOW)
ok("W2 the call duty = the book's late orders", d["reception.order_arrival"]["ids"] == O_LATE, "%s vs oracle %s" % (d["reception.order_arrival"]["ids"], O_LATE))
ok("W3 the follow-up duty = the book's late + short orders", d["shavez.order_followup"]["ids"] == O_FOLLOW,
   "%s vs oracle %s" % (d["shavez.order_followup"]["ids"], O_FOLLOW))
bad = [(r["id"], l["item"], BOOKST.get(int(l["id"]))) for g in ("late", "arr", "gap") for r in G2[g] if r.get("id") for l in r.get("missing") or []
       if BOOKST.get(int(l["id"])) in ("came", "dropped")]
ok("W4 no missing line the book reads came or dropped", not bad, bad[:6])
inm = {(int(r["id"]), int(l["id"])) for g in ("late", "arr", "gap") for r in G2[g] if r.get("id") for l in r.get("missing") or []}
lost = [(o, l) for o, s in O_OPEN_LINES.items() for l in s if (o, l) not in inm]
ok("W5 every line the book reads open past its due time is on a list", not lost, lost[:6])
nl = OF.needs_you_line(copy(ON), NOW)
want = ("%d late" % len(O_LATE)) if O_LATE else None
ok("W6 the console line's late count = the book's", (want is None and (nl is None or " late" not in nl["text"])) or (nl and want in nl["text"]),
   nl and nl["text"])
h = OF.rec_body(copy(ON), NOW)
late_part = h.split("Late — Order ka maal nahi aaya")[-1].split("Raste mein — maal aaye")[0] if "Late — Order ka maal nahi aaya" in h else ""
ok("W7 reception's strip draws; its Late rows = the late orders", (h == "" and not G2["late"]) or
   (late_part.count('<details class="row">') == len(G2["late"]) and all(r["vendor"].split()[0] in late_part for r in G2["late"])), len(h))
try:
    hb = OF.owner_body(copy(ON), NOW)
    ok("W8 his page's lower part draws", isinstance(hb, str) and len(hb) > 200, len(hb))
except Exception as e:                                            # noqa: BLE001
    ok("W8 his page's lower part draws", False, repr(e))
try:
    hv = OF.dar_view(copy(ON), NOW)
    lv = sorted(r.get("day") + r.get("vendor") for r in hv.get("rows") or [] if r.get("status") == "late")
    ok("W9 Darpan's old view: its late rows = the late orders", hv.get("ok") and len(lv) == len(G2["late"]), lv)
except Exception as e:                                            # noqa: BLE001
    ok("W9 Darpan's old view draws", False, repr(e))
ok("W10 a book older than 9 h -> the old reading exactly",
   sig(OF.groups(copy(ON, book_at=(NOW - dt.timedelta(hours=9, minutes=5)).isoformat()), NOW, with_bills=False)) == sig(G0))
ok("W11 no book -> the old reading exactly", sig(OF.groups(copy(ON, drop_book=True), NOW, with_bills=False)) == sig(G0))
Gb = OF.groups(copy(ON), NOW, with_bills=True)
ok("W12 with the bills (his page): the same late and gap", ids(Gb, "late") == ids(G2, "late") and ids(Gb, "gap") == ids(G2, "gap"))
ok("W13 the team list (his word) unchanged", json.dumps(G2["team"], sort_keys=True, default=str) == json.dumps(G0["team"], sort_keys=True, default=str))
ok("W14 no order lost or doubled", sorted(ids(G2, "late") + ids(G2, "way") + ids(G2, "arr") + ids(G2, "gap") + ids(G2, "done")) ==
   sorted(ids(G0, "late") + ids(G0, "way") + ids(G0, "arr") + ids(G0, "gap") + ids(G0, "done")))
OLDST = {int(l["id"]): l["state"] for g in ("late", "way", "arr", "gap", "done") for r in G0[g] if r.get("id") for l in r.get("lines") or []}
woke = [(r["id"], l["item"]) for g in ("late", "way", "arr", "gap", "done") for r in G2[g] if r.get("id") for l in r.get("lines") or []
        if l["state"] == "oos" and OLDST.get(int(l["id"])) not in ("oos", "sub")]
ok("W16 a line his word settled never comes back as out of stock", not woke, woke[:6])
if DAY07:
    ok("W15 (07-Dec copy) late [152 GUNINA], gap [153 TYRO BR]; 141 RAVI, 136 DFO MR, 154 CALFLIP off", ids(G2, "late") == [152] and ids(G2, "gap") == [153],
       (ids(G2, "late"), ids(G2, "gap")))
shutil.rmtree(TMP, ignore_errors=True)
n = sum(1 for _, x in res if x)
if CONTROL:
    print("CONTROL: %d/%d went red as they must" % (len(res) - n, len(res)))
else:
    print("S1160 walk %d/%d" % (n, len(res)))
sys.exit(0)
