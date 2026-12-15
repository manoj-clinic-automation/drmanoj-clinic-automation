#!/usr/bin/env python3
"""walk_s1361.py <dir holding the finance modules> <DUTY_MAP.json> <a copy of finance.db> -- on its own copy; prints counts and words, no patient.
'RESULT S1361 n/14'. CONTROL: today's files and map go red."""
import datetime as dt, json, os, re, shutil, sqlite3, subprocess, sys, tempfile
D, MAP, SRC = (os.path.abspath(x) for x in sys.argv[1:4]); HERE = os.path.dirname(os.path.abspath(__file__))
T = tempfile.mkdtemp(prefix="w1361_"); DB = os.path.join(T, "finance.db")
s = sqlite3.connect("file:%s?mode=ro" % SRC, uri=True); c = sqlite3.connect(DB); s.backup(c); s.close(); c.row_factory = sqlite3.Row
os.environ.update(FINANCE_DB=DB, DUTY_MAP_JSON=MAP, AAJ_DUTIES_JSON=os.path.join(D, "aaj_duties.json"), TZ="Asia/Kolkata")
sys.path = [D] + [x for x in sys.path if os.path.abspath(x or ".") != HERE]; sys.dont_write_bytecode = True
RES = []
def t(n, f):
    try:
        r = f(); k, w = (r if isinstance(r, tuple) else (r, ""))
    except Exception as ex:                              # noqa: BLE001
        k, w = False, "%s: %s" % (type(ex).__name__, ex)
    RES.append(bool(k)); print(("PASS " if k else "FAIL ") + n + ("" if k else " -- " + re.sub(r"\s+", " ", str(w))[:240]))
from flask import Flask, g, jsonify
import aaj_kaam as AK
U = {"u": "manoj"}
def db():
    if getattr(g, "_c", None) is None:
        g._c = sqlite3.connect(DB, timeout=20); g._c.row_factory = sqlite3.Row
    return g._c
def require(*r, unit=None):
    return ({"user": "manoj"}, None) if U["u"] == "manoj" else (None, (jsonify(ok=False), 403))
app = Flask("w1361"); AK.init(app, db, require, lambda: {"user": U["u"]}); cl = app.test_client()
def lst(as_):
    U["u"] = "manoj"; return cl.get("/finance/aaj/api/list?as=" + as_).get_json()
ids = lambda j: {r["id"]: r for x in j["sections"] for r in x["rows"]}
NEWM = dt.date.today().replace(day=1)
c.execute("DELETE FROM mi_file WHERE type IN ('STOCK_VALUATION','STOCK_EXPIRY') AND substr(received_at,1,10) >= ?", (NEWM.isoformat(),)); c.commit()
t("L1 Shavez's list is read whole", lambda: (lst("shavez")["ok"] and not lst("shavez")["partial"], lst("shavez").get("error")))
t("L2 the weekly purchase-order and slip-audit ticks are gone; match check, Docterz reminder and Check karein are off it",
  lambda: (not {"shavez.week_purchase_orders", "shavez.week_slip_audit", "shavez.check_karein", "shavez.match_check", "shavez.docterz_watch"} & set(ids(lst("shavez"))), sorted(ids(lst("shavez")))))
t("L3 the rest stays: register approval, day check, attendance correction, checklist", lambda: ({"shavez.staff_register_approve", "shavez.day_check", "shavez.attcorr_check", "shavez.mahine_ka_kaam"} <= set(ids(lst("shavez"))), sorted(ids(lst("shavez")))))
def chq():
    c.execute("DELETE FROM duty_tick WHERE duty_id='shavez.week_cheque_register'"); c.commit()
    r = ids(lst("shavez")).get("shavez.week_cheque_register") or {}; return r.get("door") == "/finance/purchase/page/pay", r
t("L4 the cheque register opens a page", chq)
def mon():
    r = ids(lst("shavez")).get("shavez.month_reports"); return bool(r) and "expiry" not in r["text"].lower() and "valuation" in r["text"].lower(), r
t("M1 no valuation this month: the line asks for the valuation only", mon)
def mon2():
    cols = [r for r in c.execute("PRAGMA table_info(mi_file)")]; kw = dict(type="STOCK_VALUATION", verdict="VERIFIED", received_at=NEWM.isoformat() + "T09:00:00+05:30", date_from=(NEWM - dt.timedelta(days=1)).isoformat(), date_to=(NEWM - dt.timedelta(days=1)).isoformat())
    for r in cols:
        if r[3] and r[4] is None and not r[5] and r[1] not in kw:
            kw[r[1]] = 0 if "INT" in (r[2] or "").upper() else "w1361"
    c.execute("INSERT INTO mi_file (%s) VALUES (%s)" % (",".join(kw), ",".join("?" * len(kw))), list(kw.values())); c.commit()
    return "shavez.month_reports" not in ids(lst("shavez")), "still there"
t("M2 the valuation in: the line is gone (no expiry needed)", mon2)
def others():
    out = {p: lst(p) for p in ("bhati", "sukhveer", "darpan", "amir", "shivani")}; return all(j["ok"] and not j["partial"] for j in out.values()), {p: j.get("partial") for p, j in out.items()}
t("L5 every other person's list is read whole", others)
def duties():
    j = json.load(open(os.path.join(D, "aaj_duties.json"), encoding="utf-8")); e = {x["id"] for x in j["extra"]}
    return "shavez.week_cheque_register" in e and not {"shavez.week_slip_audit", "shavez.week_purchase_orders"} & e, len(e)
t("L6 the duties file: two lines out, the cheque line stays", duties)
import morning_entry as ME
TD = dt.date.today(); d = lambda n: (TD - dt.timedelta(days=n)).isoformat()
c.execute("DELETE FROM morning_answer"); c.execute("DELETE FROM morning_mark"); c.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('morning.from', ?, 'walk')", (d(6),))
A, B = [n for n in (5, 4, 3, 2) if (TD - dt.timedelta(days=n)).weekday() != 6][:2]      # two earlier mornings, never a Sunday (no card)
for day, ln, at in ((d(A), "genset", d(1) + " 16:11:33"), (d(B), "repair", d(1) + " 16:12:10"), (d(1), "genset", d(1) + " 16:12:48"), (d(0), "scooty", d(0) + " 10:40:00")):
    c.execute("INSERT INTO morning_answer (day, line, answer, by_whom, at) VALUES (?,?,'nahi','shavez',?)", (day, ln, at)); c.execute("INSERT INTO morning_mark (day, line, done_at, how) VALUES (?,?,?,'nahi')", (day, ln, at))
c.commit()
t("F1 answers for earlier mornings are counted by name; the same day's are not", lambda: (ME.filled_late(c, TD.isoformat()) == [("Shavez", 2, d(A), d(B), d(1), "16:11", "16:12")], ME.filled_late(c, TD.isoformat())))
t("F2 the 7-morning strip says +4d and +3d, and a same-day late stays 'late'", lambda: (lambda h: ("+%dd" % (A - 1) in h and "+%dd" % (B - 1) in h and ">late<" in h, re.findall(r">(\+\dd|late)<", h)))(ME.render_strip(ME.Morning(DB, c))))
t("F3 the day's page says 'filled late' with the day it was filled", lambda: ("filled late — %s" % ME.dmw(d(1)) in ME.render_day(ME.Morning(DB, c), d(A)), ""))
def con():
    import owner_console as OC
    was = OC._sec_work_before_s1361; OC._sec_work_before_s1361 = lambda con_, cx: dict(ok=True, name="x", lines=[])
    try:
        l = OC.sec_work(c, dict(today=TD.isoformat()))["lines"]
    finally:
        OC._sec_work_before_s1361 = was
    return len(l) == 1 and "Shavez answered 2 old lines" in l[0]["text"] and dict(OC.ORDER)["work"] is OC.sec_work, l
t("F4 his console says it, by name", con)
t("W1 the month page no longer says the slip lines are questions for Shavez", lambda: "each a question for Shavez" not in open(os.path.join(D, "month_read.py"), encoding="utf-8").read())
def data():
    p = os.path.join(HERE, "data_s1361.py"); run = lambda a: subprocess.run([sys.executable, "-B", p, DB, a], capture_output=True, text=True).stdout
    c.execute("INSERT OR REPLACE INTO record_setting (key, value) VALUES ('xray_chase_from','2026-10-01')"); c.commit()
    a, b, u = run("do"), run("do"), run("undo"); import records as R
    return "S1361" in open(os.path.join(D, "aaj_seed.py"), encoding="utf-8").read() and "from 2026-11-01 (1 changed)" in a and "(0 changed)" in b and "from 2026-10-01 (1 changed)" in u, (a, b, u)
t("D1 the data step: once, safe twice, undone", data)
print("RESULT S1361 %d/%d" % (sum(RES), len(RES))); shutil.rmtree(T, ignore_errors=True)
