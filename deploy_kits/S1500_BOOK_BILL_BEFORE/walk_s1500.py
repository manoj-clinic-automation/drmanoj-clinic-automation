#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1500.py <new code dir> <old code dir> <copy of finance.db> <copy of spine.db> -- S1500_BOOK_BILL_BEFORE, on its own copies; sends nothing.
The order book is built by each code on its own copy of the database; the two books and the nightly check are compared. Prints RED/ok lines
and 'WALK n/m'. Every build runs in its own process (the code dir is its working folder)."""
import datetime as dt, json, os, shutil, sqlite3, subprocess, sys

NEW, OLD, DB, SP = [os.path.abspath(x) for x in sys.argv[1:5]]
W = os.path.join(os.path.dirname(DB), "s1500_walk"); shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
RES = []


def ok(code, name, good, why=""):
    RES.append(bool(good)); print("%s %s %s%s" % ("ok " if good else "RED", code, name, "" if good else "  -- " + str(why)[:300]))


def copy(tag, settings=None):
    p = os.path.join(W, tag + ".db"); s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); d = sqlite3.connect(p); s.backup(d); s.close()
    for k, v in (settings or {}).items():
        if v is None:
            d.execute("DELETE FROM setting WHERE key=?", (k,))
        else:
            d.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES (?,?,'walk_s1500')", (k, v))
    d.commit(); d.close(); return p


def run(code, db, *args):
    env = dict(os.environ, FINANCE_DB=db, SPINE_DB=SP, PYTHONPATH=":".join([code, os.environ.get("PYTHONPATH", "")]), PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, "-B", "-W", "ignore"] + list(args) + ["--db", db] + (["--spine", SP] if args[0] == "order_book.py" else []),
                       cwd=code, env=env, capture_output=True, text=True, timeout=900)
    return r.returncode, (r.stdout + r.stderr)[-600:]


def book(db):
    c = sqlite3.connect(db)
    out = {r[0]: dict(item=r[1], day=r[2], state=r[3], reason=r[4], came=r[5], bill=r[6], od=r[7], sn=r[8], key=r[9], drop=r[10], arrived=r[11])
           for r in c.execute("SELECT line_id, item, day, state, reason, came_packs, bill_no, other_dealer, sn, item_key, drop_day, arrived_day FROM order_book_line")}
    ev = [dict(kind=r[0], at=r[1], ref=r[2], line=r[3], note=r[4], sn=r[5], item=r[6]) for r in c.execute("SELECT kind, at, ref, line_id, note, sn, item FROM order_book_event")]
    c.close(); return out, ev


def setting(db, k, d=""):
    c = sqlite3.connect(db); r = c.execute("SELECT value FROM setting WHERE key=?", (k,)).fetchone(); c.close(); return str(r[0]) if r else d


def d(s):
    return dt.date.fromisoformat(str(s)[:10])


# ---- the two books on the same data
dbo, dbn, dbx = copy("old"), copy("new"), copy("off", {"book.bill_before": "0"})
for tag, code, db in (("old", OLD, dbo), ("new", NEW, dbn), ("off", NEW, dbx)):
    rc, tail = run(code, db, "order_book.py", "build")
    ok("W1", "the book builds (%s)" % tag, rc == 0 and "book:" in tail, tail)
BO, EO = book(dbo); BN, EN = book(dbn); BX, _ = book(dbx)
back = max(0, min(15, int(setting(dbn, "arrival.back_days", "2") or 2)))
ok("W1", "the same %d lines in both books; no line without a reason" % len(BO), set(BO) == set(BN) and all(l["reason"].strip() for l in BN.values()))

# ---- W2 rule c, every order kind: a Marg bill dated before the line's day is its own dealer's, of its medicine, within back_days
mbill = {}
c = sqlite3.connect(dbn)
for sn, bno, bd in c.execute("SELECT supplier_norm, bill_no, MIN(bill_date) FROM purchase_line WHERE COALESCE(direction,'PURCHASE')='PURCHASE' GROUP BY 1, 2"):
    mbill[(sn, str(bno))] = str(bd)[:10]
before = {lid: l for lid, l in BN.items() if l["bill"] and not l["od"] and (l["sn"], l["bill"]) in mbill and mbill[(l["sn"], l["bill"])] < l["day"]}
far = [(lid, l["item"], l["bill"], mbill[(l["sn"], l["bill"])], l["day"]) for lid, l in before.items() if (d(l["day"]) - d(mbill[(l["sn"], l["bill"])])).days > back]
ok("W2", "every bill dated before its order is within %d days (%d such lines)" % (back, len(before)), not far, far[:4])

# ---- W3 every other line as before: a line changes only by rule c (it gains, or its bill went to a newer line of the medicine) or his pick
picks = {}
try:
    for ref, det in c.execute("SELECT ref, detail FROM purchase_audit WHERE action='s927_marg_line'"):
        picks[int(ref)] = json.loads(det or "{}").get("bill")
except sqlite3.Error:
    pass
try:
    for lid, how, bno, undone in c.execute("SELECT line_id, how, bill_no, undone_at FROM s1075_close"):
        if how in ("sub_line", "data:marg_line") and not undone and bno:
            picks[int(lid)] = bno
except sqlite3.Error:
    pass
c.close()
odd = []
for lid in sorted(BO):
    o, n = BO[lid], BN[lid]
    if (o["state"], o["reason"], o["came"], o["bill"], o["od"]) == (n["state"], n["reason"], n["came"], n["bill"], n["od"]):
        continue
    if lid in picks and n["bill"] == picks[lid]:
        continue                                                  # his pick on the Hub
    if lid in before:
        continue                                                  # rule c: it took a bill dated before its day
    took = [x for x, m in BN.items() if x in before and m["sn"] == o["sn"] and m["bill"] == o["bill"] and m["key"] == o["key"] and m["day"] > o["day"]]
    if o["bill"] and took:
        continue                                                  # its bill went to the newer order of the medicine (rule c)
    odd.append((lid, o["item"], o["state"], o["reason"][:60], "->", n["state"], n["reason"][:60]))
ok("W3", "every other line of the book exactly as before (%d lines changed by rule c or his pick)" % sum(1 for x in BO if BO[x] != BN[x]), not odd, odd[:3])

# ---- W4 a call / paper order keeps the bill S1178 gave it from Marg's own match
s1178 = {e["line"]: e["ref"] for e in EO if "before the order" in (e["note"] or "") and e["kind"] == "marg"}
lost = [(lid, BO[lid]["item"], b, BN[lid]["bill"]) for lid, b in s1178.items() if BN.get(lid, {}).get("bill") != b]
ok("W4", "the %d call / paper lines S1178 matched keep their bill" % len(s1178), not lost, lost[:3])

# ---- W5 the newer order's own bill on or after its day comes first; W6 a bill dated before is held to the end of the window
held = [(lid, l["item"]) for lid, l in BN.items() if lid in before and lid not in s1178
        and any(m["sn"] == l["sn"] and m["key"] == l["key"] and m["bill"] and m["bill"] != l["bill"] and l["day"] <= mbill.get((m["sn"], m["bill"]), "") <= l["drop"]
                and not m["od"] for x, m in BO.items() if x == lid)]
ok("W5", "no WhatsApp line takes a bill dated before it while it had its own in its window", not held, held[:3])

# ---- W7 the December lines that read 'dropped' while Marg had their bill (the reason for this kit), where the copy still holds them
want = {393: "NARCOGEN FORTE", 417: "FLUXIC P", 418: "MEG QCS"}
have = {k: v for k, v in want.items() if k in BN and BN[k]["item"] == v}
ok("W7", "NARCOGEN FORTE 393, FLUXIC P 417, MEG QCS 418 read 'came' on their Marg bill (%d of 3 on the copy)" % len(have),
   have and all(BN[k]["state"] == "came" and BN[k]["bill"] for k in have), [(k, BN[k]["state"], BN[k]["reason"]) for k in have])
if 343 in BN and BN[343]["item"] == "MEG QCS":
    ok("W8", "MEG QCS 343 (30-11) gives bill 274 to its newer order 418: 'ordered again'", BN[343]["state"] == "dropped" and "ordered again" in BN[343]["reason"],
       BN[343]["reason"])
if 67 in BN and 67 in picks:
    ok("W9", "his Hub pick (line 67 FLACORT 6 -> FLEMCORT 6, bill %s) is that line's arrival" % picks[67], BN[67]["state"] == "came" and BN[67]["bill"] == picks[67],
       BN[67]["reason"])

# ---- W10 the switch: book.bill_before 0 = the book exactly as before
ok("W10", "book.bill_before 0: the book equals the old code's", BX == BO, [x for x in BO if BO[x] != BX.get(x)][:5])

# ---- W11 the nightly check: no new ORDER_AGREE / FALSE_CARRY / NO_REASON; MATCH_AGREE counts from book.match_from only
def doctor(code, db):
    rc, tail = run(code, db, "data_doctor.py", "run")
    c = sqlite3.connect(db); rid = c.execute("SELECT MAX(id) FROM doctor_run").fetchone()[0]
    f = [r for r in c.execute("SELECT code, sev, item, detail FROM doctor_finding WHERE run_id=?", (rid,))]; c.close(); return rc, tail, f
rco, to_, fo = doctor(OLD, dbo); rcn, tn, fn = doctor(NEW, dbn)
cnt = lambda f, k: sum(1 for x in f if x[0] == k)
ok("W11", "the nightly check runs on both", rco == 0 and rcn == 0 and not [x for x in fn if x[0] == "CHECK_FAILED" and "MATCH" in x[2]], (to_, tn))
ok("W11", "ORDER_AGREE %d -> %d, FALSE_CARRY %d -> %d, NO_REASON %d -> %d: none new" % (cnt(fo, "ORDER_AGREE"), cnt(fn, "ORDER_AGREE"), cnt(fo, "FALSE_CARRY"),
   cnt(fn, "FALSE_CARRY"), cnt(fo, "NO_REASON"), cnt(fn, "NO_REASON")),
   all(cnt(fn, k) <= cnt(fo, k) for k in ("ORDER_AGREE", "FALSE_CARRY", "NO_REASON")), [x for x in fn if x[0] in ("ORDER_AGREE", "FALSE_CARRY")][:3])
dbm = copy("match", {"book.match_from": "2026-12-01"})
run(NEW, dbm, "order_book.py", "build"); _r, _t, fm = doctor(NEW, dbm)
reds = [x for x in fm if x[0] == "MATCH_AGREE" and x[1] == "red"]
ok("W12", "MATCH_AGREE from 01-12: %d red (the known ONKET DT pack change, F-2132), %d amber" % (len(reds), cnt(fm, "MATCH_AGREE") - len(reds)),
   cnt(fm, "MATCH_AGREE") > 0 and all("ONKET" in x[2] for x in reds), reds[:3])
dbt = copy("today", {"book.match_from": dt.date.today().isoformat()})
run(NEW, dbt, "order_book.py", "build"); _r, _t, ft = doctor(NEW, dbt)
ok("W12", "MATCH_AGREE from today: nothing older is counted", all(x[0] != "MATCH_AGREE" or "line " in x[3] for x in ft) and
   not [x for x in ft if x[0] == "MATCH_AGREE" and x[1] == "red"], [x for x in ft if x[0] == "MATCH_AGREE"][:3])

# ---- W13 the same book twice (no state carried between builds)
run(NEW, dbn, "order_book.py", "build"); BN2, _ = book(dbn)
ok("W13", "built again, the same book", BN2 == BN, [x for x in BN if BN[x] != BN2.get(x)][:3])
shutil.rmtree(W, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
