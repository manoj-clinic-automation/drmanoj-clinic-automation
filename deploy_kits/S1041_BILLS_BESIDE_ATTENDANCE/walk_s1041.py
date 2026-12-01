#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  walk_s1041.py · kit S1041_BILLS_BESIDE_ATTENDANCE (01-Dec-2026, Sanjeevni session 585) · the owner's 'mockups ok' 12:42 IST
#  THE WALK on a COPY of the database:  python3 walk_s1041.py <finance dir> <staff_register dir> <finance.db copy> <DUTY_MAP.json>
#  Reception's Aaj ka kaam on the 1st: the bill list's print line right under the attendance sheet's, the milan line right under the
#  ticks line, both read from the statement's own door; the door's answer by login and stage; the page's way back to the attendance
#  screen; the bill card on the attendance correction screen. One PASS / FAIL line per check; last line "WALK <passed>/<total>".
# =============================================================================
import datetime as dt
import json
import os
import shutil
import sqlite3
import sys
import tempfile

RES = []
sys.path[:] = [x for x in sys.path if os.path.abspath(x or ".") != os.path.dirname(os.path.abspath(__file__))]


def ck(n, ok, i=""):
    RES.append(bool(ok))
    print("%s %s %s" % ("PASS" if ok else "FAIL", n, str(i)[:200]))


FIN, SRD, DB0, DMAP = [os.path.abspath(a) for a in sys.argv[1:5]]
TMP = tempfile.mkdtemp(prefix="w1041_")
DB = os.path.join(TMP, "finance.db")
shutil.copyfile(DB0, DB)
c = sqlite3.connect(DB)
for t in ("bws_version", "bws_line", "bws_month", "bws_mark"):
    try:
        c.execute("DELETE FROM %s" % t)
    except sqlite3.Error:
        pass
c.commit()
c.close()
os.environ.update(FINANCE_DB=DB, DUTY_MAP_JSON=DMAP, AAJ_DUTIES_JSON=os.path.join(FIN, "aaj_duties.json"))
sys.path.insert(0, FIN)

# W01-W03 the seed and the list (aaj_kaam's own reader)
import aaj_seed as SEED          # noqa: E402
rec = next(p for p in SEED.PEOPLE if p["key"] == "reception")
ids = [ln["id"] for ln in rec["lines"]]
i0 = ids.index("reception.attcorr_print") if "reception.attcorr_print" in ids else -9
ck("W01 reception's panel: the bill print under the sheet print, the milan under the ticks",
   ids[i0:i0 + 4] == ["reception.attcorr_print", "reception.bws_print", "reception.attcorr_enter", "reception.bws_mark"], ids[max(0, i0):i0 + 4])
X = json.load(open(os.path.join(FIN, "aaj_duties.json"), encoding="utf-8"))
ex = {d["id"]: d for d in X["extra"]}
ok = all(k in ex and ex[k]["kind"] == "fetch" and ex[k]["fetch"]["url"] == "/finance/porders/bws/api/line" and ex[k]["person"] == "alisha"
         for k in ("reception.bws_print", "reception.bws_mark"))
ck("W02 the two duties: fetched from the statement's own door, reception's", ok and ex["reception.bws_print"]["fetch"]["field"] == "print_open"
   and ex["reception.bws_mark"]["fetch"]["field"] == "mark_open", [ex.get(k, {}).get("door") for k in ("reception.bws_print", "reception.bws_mark")])
try:
    import aaj_kaam as AK        # noqa: E402
    rd = AK.Reader(DB)
    doc = rd.people.get("reception") or rec
    L = AK.person_list(rd, doc)
    flat = [ln for k in L["sections"] for ln in L["sections"][k]]
    got = [ln.get("id") for ln in flat]
    j = got.index("reception.attcorr_print") if "reception.attcorr_print" in got else -9
    bp = next((ln for ln in flat if ln.get("id") == "reception.bws_print"), {})
    ck("W03 Aaj ka kaam reads them: in order, each a fetch line with its door", got[j:j + 4] == ["reception.attcorr_print", "reception.bws_print", "reception.attcorr_enter", "reception.bws_mark"]
       and (bp.get("fetch") or {}).get("url") == "/finance/porders/bws/api/line", (got[max(0, j):j + 4], bp.get("door"), bp.get("err")))
except Exception as e:                                        # noqa: BLE001
    ck("W03 Aaj ka kaam reads them: in order, each a fetch line with its door", False, repr(e))

# W04-W08 the door
import purchase_statement as ps  # noqa: E402
from flask import Flask          # noqa: E402
c = sqlite3.connect(DB)
r = c.execute("SELECT MAX(substr(bill_date,1,7)) FROM purchase_bill").fetchone()
c.close()
y, m = map(int, str(r[0] or "2026-11").split("-"))
first = dt.date(y + (m == 12), (m % 12) + 1, 1)
ps.today = lambda: first
app = Flask("w1041")
app.add_url_rule("/finance/porders", "porders.page", lambda: "<html><body><h1>Purchase orders</h1></body></html>")
who = {"login": "shivani"}


def auth():
    con = sqlite3.connect(DB, timeout=30)
    con.row_factory = sqlite3.Row
    return dict(login=who["login"], user=who["login"]), con, "staff", None


ps.init(app, auth)
cl = app.test_client()
cl.get("/finance/porders")                                    # the 1st: the month's list is made (S1037's banner)
j1 = cl.get("/finance/porders/bws/api/line").get_json() or {}
ck("W04 shivani on the 1st: the print and the milan lines open, with the month and the count", j1.get("print_open", 0) > 0 and j1.get("mark_open", 0) > 0
   and "ke bill ki list print kijiye" in (j1.get("print_text") or "") and "Bill milan" in (j1.get("mark_text") or ""), j1)
for lg in ("darpan", "amir"):
    who["login"] = lg
    jj = cl.get("/finance/porders/bws/api/line").get_json() or {}
    ck("W05 %s: no line" % lg, jj.get("print_open") == 0 and jj.get("mark_open") == 0, jj)
who["login"] = "shivani"
h1 = cl.get("/finance/porders/bws?from=attcorr").get_data(as_text=True)
h0 = cl.get("/finance/porders/bws").get_data(as_text=True)
ck("W06 opened from the attendance screen: the way back; opened otherwise: none", "/register/attcorr/enter" in h1 and "/register/attcorr/enter" not in h0, (len(h1), len(h0)))
mon = j1.get("month") or ""
c = sqlite3.connect(DB)
c.execute("UPDATE bws_month SET rec_done_at=?, rec_done_by='walk' WHERE month=?", (dt.datetime.now().isoformat(timespec="seconds"), mon))
c.commit()
done = c.execute("SELECT rec_done_at FROM bws_month WHERE month=?", (mon,)).fetchone()
c.close()
j2 = cl.get("/finance/porders/bws/api/line").get_json() or {}
ck("W07 sent to Darpan: both lines close", bool(done and done[0]) and j2.get("print_open") == 0 and j2.get("mark_open") == 0, (done, j2))
ck("W08 the health door still answers", (cl.get("/finance/porders/bws/api/healthz").get_json() or {}).get("ok") is True)

# W09-W10 the attendance correction screen
sys.path.insert(0, SRD)
import att_correction as AC      # noqa: E402
ck("W09 the attendance screen's template carries the bill card at both places", AC.FORM_HTML.count("<!-- S1041 -->") == 2 if hasattr(AC, "S1041_CARD") else False)
try:
    from jinja2 import Template                               # noqa: PLC0415
    t = Template(getattr(AC, "S1041_CARD", ""))
    a = t.render(mode="enter", ym="2026-11", month="November 2026")
    b = t.render(mode="enter", ym="2026-10", month="October 2026")
    cc = t.render(mode="check", ym="2026-11", month="November 2026")
    ck("W10 the card: reception's screen from November on, with the print and the milan links; never on Shavez's or before November",
       "/finance/porders/bws/print?month=2026-11" in a and "from=attcorr" in a and not b.strip() and not cc.strip(), (len(a), len(b), len(cc)))
except Exception as e:                                        # noqa: BLE001
    ck("W10 the card", False, repr(e))
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
