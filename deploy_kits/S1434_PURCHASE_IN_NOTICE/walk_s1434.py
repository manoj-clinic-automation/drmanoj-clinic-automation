#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1434.py <code dir> <finance.db copy> <spine.db copy> -- S1434 on copies with made-up rows; the old files must go red."""
import datetime as dt, json, os, shutil, sqlite3, sys, tempfile
code, db, spine = [os.path.abspath(x) for x in sys.argv[1:4]]
sys.path.insert(0, code)
import owner_notice as O                                          # noqa: E402
import marg_hand_change as H                                      # noqa: E402
T = tempfile.mkdtemp(prefix="s1434_")
res = []


def ck(name, fn):
    try:
        ok = bool(fn())
        why = ""
    except Exception as e:                                        # noqa: BLE001
        ok, why = False, " (%s: %s)" % (e.__class__.__name__, str(e)[:90])
    res.append(ok)
    print("%s %s%s" % ("ok " if ok else "RED", name, why))


# ---------------------------------------------------------------- A. the purchase-report message
f = os.path.join(T, "f.db")
shutil.copyfile(db, f)
con = sqlite3.connect(f)
cols = [r[1] for r in con.execute("PRAGMA table_info(purchase_export)")]
need = {r[1]: (r[2] or "").upper() for r in con.execute("PRAGMA table_info(purchase_export)") if r[3] and r[4] is None}
mcols = {r[1]: (r[2] or "").upper() for r in con.execute("PRAGMA table_info(mi_file)") if r[3] and r[4] is None and not r[5]}
SINCE = "2026-11-03 11:08:20"
N = [0]


def clear():
    con.execute("DELETE FROM purchase_export")
    con.execute("DELETE FROM mi_file")
    con.execute("DELETE FROM amir_day")
    con.execute("INSERT INTO amir_day (day, opened_at) VALUES ('2031-05-16','2031-05-16 18:59:00')")


def exp(typ, pf, pt, got, n=48, g=20594100):
    N[0] += 1
    row = {k: (0 if "INT" in t or "REAL" in t else "x") for k, t in need.items()}
    row.update(md5="m%d" % N[0], type=typ, period_from=pf, period_to=pt, export_stamp=got.replace("-", "").replace(":", "").replace(" ", "-"),
               received_at=got.replace(" ", "T"), n_rows=n, grand_amount_p=g)
    row = {k: v for k, v in row.items() if k in cols}
    con.execute("INSERT INTO purchase_export (%s) VALUES (%s)" % (",".join(row), ",".join("?" * len(row))), list(row.values()))


def ref(got):
    N[0] += 1
    row = {k: (0 if "INT" in t or "REAL" in t else "x%d" % N[0]) for k, t in mcols.items()}
    row.update(md5="r%d" % N[0], verdict="REFUSED", reason="the medical PC refused it: PURCHASE text -- the reader refused it (line 153)",
               received_at=got.replace(" ", "T") + "+05:30")
    have = [r[1] for r in con.execute("PRAGMA table_info(mi_file)")]
    row = {k: v for k, v in row.items() if k in have}
    con.execute("INSERT INTO mi_file (%s) VALUES (%s)" % (",".join(row), ",".join("?" * len(row))), list(row.values()))


def say(at, since=SINCE):
    return O._part_purchase_in(con, dt.datetime.strptime(at, "%Y-%m-%d %H:%M").replace(tzinfo=O.IST), since)


def a_pair():
    clear(); exp("BILLWISE", "2031-05-01", "2031-05-16", "2031-05-17 08:54:10"); exp("ITEMWISE", "2031-05-01", "2031-05-16", "2031-05-17 09:02:00", 103)


def one(m, kind, *words):
    return len(m) == 1 and m[0]["kind"] == kind and all(w in m[0]["title"] + "\n" + m[0]["body"] for w in words)


a_pair()
ck("A1 exported the day after Amir's visit: one message, the period, the bills, the total, the time",
   lambda: one(say("2031-05-17 09:05"), "purchase_in", "received ✓", "1 to 16 May", "48 bills", "₹2,05,941", "09:02") and "stop at" not in say("2031-05-17 09:05")[0]["body"])
ck("A2 the key is the same at the next tick (sent once)", lambda: say("2031-05-17 09:05")[0]["key"] == say("2031-05-17 15:00")[0]["key"])
ck("A3 nothing a day later", lambda: say("2031-05-18 10:00") == [])
ck("A4 nothing from before the messages were switched on", lambda: say("2031-05-17 09:05", "2031-05-17 12:00:00") == [])


def _half(at):
    clear(); exp("BILLWISE", "2031-05-01", "2031-05-16", "2031-05-17 08:54:00")
    return say(at)


ck("A5 only one of the two: quiet for 45 minutes", lambda: _half("2031-05-17 09:30") == [])
ck("A6 ... then it names the missing one", lambda: one(_half("2031-05-17 09:45"), "purchase_half", "one missing", "item-wise has not come", "export the item-wise"))


def _half2():
    clear(); exp("ITEMWISE", "2031-05-01", "2031-05-16", "2031-05-17 08:54:00")
    return say("2031-05-17 09:45")


ck("A7 ... the other way round too", lambda: one(_half2(), "purchase_half", "bill-wise has not come"))


def _half3():
    a_pair(); exp("BILLWISE", "2031-05-01", "2031-05-16", "2031-05-18 10:00:00")
    return [m for m in say("2031-05-18 12:00") if m["kind"] == "purchase_half"]


ck("A8 one of them exported again the next day: nothing is called missing", lambda: _half3() == [] and hasattr(O, "_inr"))


def _month():
    clear(); exp("SUPPLIERWISE", "2031-04-01", "2031-04-30", "2031-05-13 10:53:00")
    return say("2031-05-13 12:00")


ck("A9 the month-end supplier statement alone: nothing is called missing", lambda: _month() == [])


def _month2():
    clear(); exp("BILLWISE", "2031-04-01", "2031-04-30", "2031-05-13 10:53:00")
    return say("2031-05-13 12:00")


ck("A16 last month's bill-wise report taken again alone: nothing is called missing", lambda: _month2() == [])


def _short():
    clear(); exp("BILLWISE", "2031-05-01", "2031-05-13", "2031-05-17 08:54:00"); exp("ITEMWISE", "2031-05-01", "2031-05-13", "2031-05-17 08:55:00")
    return say("2031-05-17 09:05")


ck("A10 dates that stop before Amir's last visit are said", lambda: one(_short(), "purchase_in", "They stop at 13-05", "last visit was 16-05"))


def _refused(with_copy, at):
    clear(); ref("2031-05-17 08:57:00")
    if with_copy:
        exp("BILLWISE", "2031-05-01", "2031-05-16", "2031-05-17 09:02:00"); exp("ITEMWISE", "2031-05-01", "2031-05-16", "2031-05-17 09:02:30")
    return say(at)


ck("A11 a refused text copy beside a readable one: only the ✓", lambda: [m["kind"] for m in _refused(True, "2031-05-17 10:00")] == ["purchase_in"])
ck("A12 a refused report and no other: quiet 45 minutes, then said", lambda: _refused(False, "2031-05-17 09:30") == [] and
   one(_refused(False, "2031-05-17 09:45"), "purchase_refused", "08:57", "export it again"))


def _collect():
    a_pair(); con.commit()
    con.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('owner_notice.since', ?, '')", (SINCE,)); con.commit()
    m, err = O.collect(con, dt.datetime(2031, 5, 17, 9, 5, tzinfo=O.IST))
    return [x["kind"] for x in m].count("purchase_in") == 1 and not [e for e in err if e.startswith("purchase_in")]


ck("A13 the five-minute pass says it", _collect)
ck("A14 a tap opens the Marg watch; the other messages open what they did", lambda: O._payload("purchase_in:x", "t", "b")["url"] == "/finance/sanjeevni/marg-watch"
   and O._payload("hand:x", "t", "b")["url"] == "/finance/sanjeevni/expiry" and O._payload("amir:x", "t", "b")["url"] == "/finance/console")
ck("A15 rupees in Indian grouping", lambda: O._inr(123456700) == "₹12,34,567" and O._inr(94100) == "₹941" and O._inr(-100000) == "-₹1,000")
con.close()

# ---------------------------------------------------------------- B. two bills crossing on one closing
D = ["2026-12-09", "2026-12-10", "2026-12-11", "2026-12-12", "2026-12-13"]
ITEM = "ZZWALK TAB S1434"


def run(margs, bills):
    """margs: Marg's stock of the made-up item at each of D; bills: [(date, units)] -> its rows."""
    p = os.path.join(T, "s.db")
    shutil.copyfile(spine, p)
    s = sqlite3.connect(p)
    ci = {r[1]: r for r in s.execute("PRAGMA table_info(sp_item)")}
    row = dict(k20=ITEM, name=ITEM, first_seen="2026-12-01", last_seen="2026-12-13")
    for c, r in ci.items():
        if r[3] and r[4] is None and c not in row:
            row[c] = 0 if "INT" in (r[2] or "").upper() else ""
    row = {k: v for k, v in row.items() if k in ci}
    s.execute("INSERT INTO sp_item (%s) VALUES (%s)" % (",".join(row), ",".join("?" * len(row))), list(row.values()))

    def ins(tab, **kw):
        info = {r[1]: r for r in s.execute("PRAGMA table_info(%s)" % tab)}
        for c, r in info.items():
            if r[3] and r[4] is None and c not in kw and not r[5]:
                kw[c] = 0 if "INT" in (r[2] or "").upper() or "REAL" in (r[2] or "").upper() else ""
        s.execute("INSERT INTO %s (%s) VALUES (%s)" % (tab, ",".join(kw), ",".join("?" * len(kw))), list(kw.values()))
    for (d,) in s.execute("SELECT DISTINCT as_on FROM sp_close").fetchall():
        md = s.execute("SELECT source_md5 FROM sp_close WHERE as_on=? LIMIT 1", (d,)).fetchone()[0]
        ins("sp_close", as_on=d, k20=ITEM, units=float(margs[D.index(d)] if d in D else (margs[-1] if d > D[-1] else 0)), source_md5=md)
    for j, (d, u) in enumerate(bills):
        ins("sp_move", k20=ITEM, date=d, kind="PURCHASE", units=float(u), ref="WALK/%d" % j)
    s.commit(); s.close()
    rows, _i = H.compute(p, db, rules_path=os.path.join(code, "spine", "spine_rules.json"))
    return [(r["day_to"], r["shift"]) for r in rows if r["k20"] == ITEM and r["kind"] == "hand" and not r["rec_kind"]]


CROSS = [("2026-12-10", 300), ("2026-12-12", 500)]
ck("B1 an older bill taken in while a newer one is not yet entered: no alarm, then or later",
   lambda: run([0, 0, 0, 300, 800], CROSS) == [])
ck("B2 the same, the newer bill still not entered: no alarm", lambda: run([0, 0, 0, 300, 300], CROSS) == [])
ck("B3 a real fall of 200 while a bill is owed, no newer bill: still told", lambda: run([0, 0, 0, -200, -200], CROSS[:1]) == [("2026-12-12", -200.0)] and hasattr(H, "_newer_bill"))
ck("B4 a real loss of 40 hidden beside the two bills: still told", lambda: [x[1] for x in run([0, 0, 0, 260, 760], CROSS)][:1] == [-240.0] and hasattr(H, "_newer_bill"))
ck("B5 stock taken out with no bill owed: still told", lambda: run([100, 100, 100, 60, 60], [("2026-12-09", 100)]) == [("2026-12-12", -40.0)] and hasattr(H, "_newer_bill"))
ck("B6 a newer bill alone, not yet entered: no alarm, as before", lambda: run([0, 0, 0, 0, 500], CROSS[1:]) == [] and hasattr(H, "_newer_bill"))


def real():
    rows, _i = H.compute(spine, db, rules_path=os.path.join(code, "spine", "spine_rules.json"))
    return not [r for r in rows if r["item"].startswith("TYRO BR") and r["day_to"] == "2026-12-12"] and len(rows) > 10


ck("B7 the real data: TYRO BR of 12-Dec is no longer told; the other rows are there", real)
shutil.rmtree(T, ignore_errors=True)
print("WALK %d/%d" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)
