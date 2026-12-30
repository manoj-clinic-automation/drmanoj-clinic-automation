#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""walk_s1730.py -- S1726_DARPAN_EOD_SHEET's walk, with S1728 (the tab) and S1730 (the reception mobile).  Runs on a COPY of finance.db (never the live file), the finance
folder given (the new files, or the old ones for the control, which must go red).

    python3 walk_s1726.py --fin <dir holding darpan_kal.py ...> --db <finance.db copy> [--day 2026-12-25]

Prints one line per check and 'RESULT n/N'.  Exit 0 only when every check passes.  No patient field is read."""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile

ap = argparse.ArgumentParser()
ap.add_argument("--fin", required=True)
ap.add_argument("--db", required=True)
ap.add_argument("--day", default="2026-12-25")
a = ap.parse_args()
FIN = os.path.abspath(a.fin)
SRC_DB = os.path.abspath(a.db)
sys.path.insert(0, FIN)
os.chdir(FIN)
T = a.day
TMP = tempfile.mkdtemp(prefix="walk_s1726_")
DB = os.path.join(TMP, "finance.db")
shutil.copy(SRC_DB, DB)

RES = []


def ck(name, ok, detail=""):
    RES.append(bool(ok))
    print("%s %-62s %s" % ("PASS" if ok else "FAIL", name, ("" if ok else str(detail))[:220]))


def con_():
    c = sqlite3.connect(DB, timeout=30)
    c.row_factory = sqlite3.Row
    return c


# ---------------------------------------------------------------- the copy made like an evening
c = con_()
c.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('bank_sms.standin_on','0')")
days = [r[0] for r in c.execute("SELECT business_date FROM day_entry WHERE unit='medical' AND business_date LIKE '2026-12-%' "
                                "AND business_date<=? ORDER BY business_date DESC LIMIT 10", (T,))]
for d in days:                                                      # the bank not in yet on these days (an evening)
    c.execute("DELETE FROM upi_txn WHERE unit='medical' AND txn_date=?", (d,))
    c.execute("DELETE FROM upi_statement WHERE unit='medical' AND statement_date=?", (d,))
c.commit()
c.close()

# ---------------------------------------------------------------- the app
from flask import Flask, g, jsonify, request   # noqa: E402

app = Flask("walk_s1726")
USERS = {"darpan": {"maker"}, "manoj": {"checker"}, "bhawna": {"viewer"}, "stranger": set()}
UNIT_USERS = {"porders": {"reception": {"maker"}, "shivani": {"maker"}, "darpan": {"maker"}}}   # S1730: the reception mobile


def db():
    if "db" not in g:
        g.db = con_()
    return g.db


@app.teardown_appcontext
def _close(_e):
    x = g.pop("db", None)
    if x is not None:
        x.close()


def require(*roles, unit="medical"):
    name = request.headers.get("X-T-User", "stranger")
    have = USERS.get(name, set()) if unit == "medical" else UNIT_USERS.get(unit, {}).get(name, set())
    if not have.intersection(roles):
        return None, (jsonify(ok=False, error="not_permitted"), 403)
    return dict(user=name, role=sorted(have)[0] if have else "", roles=sorted(have)), None


import bank_standin as BS   # noqa: E402
import darpan_kal as K      # noqa: E402

K.init(app, db, require, unit="medical")
E = sys.modules.get("darpan_eod")
NEW = E is not None and "darpan_eod.page_eod" in app.view_functions
ck("W01 darpan_eod mounted from darpan_kal.init", NEW)
cl = app.test_client()


def get(path, who="darpan"):
    return cl.get(path, headers={"X-T-User": who})


def post(path, body, who="darpan"):
    return cl.post(path, json=body, headers={"X-T-User": who})


def at(d, hhmm="20:00"):
    return dt.datetime.fromisoformat(d + "T" + hhmm + ":00")


try:
    # ---------------------------------------------------------------- W02 the evening cash = compute_day with the POS total standing
    bad = []
    with app.app_context():
        con = db()
        if NEW:
            for d in days:
                BS._now = (lambda d=d: at(d))
                calc0 = K.compute_day(con, d)
                if not calc0["applied"]:
                    continue
                X = 1234500 if calc0["net_sale_p"] > 1300000 else 300000
                cur = con.execute("INSERT INTO bank_standin (unit, business_date, amount_p, typed_by, typed_at, by_owner, status, "
                                  "decided_by, decided_at) VALUES ('medical',?,?,'walk','x',1,'confirmed','walk','x')", (d, X))
                calc = K.compute_day(con, d)
                f = E.evening_figures(con, d, X)
                if calc.get("online_source") != "pos" or calc["expected_p"] != f["cash_p"] or f["sale_p"] != calc["net_sale_p"]:
                    bad.append((d, calc.get("online_source"), calc["expected_p"], f["cash_p"]))
                con.execute("DELETE FROM bank_standin WHERE id=?", (cur.lastrowid,))
            con.commit()
    ck("W02 evening cash = compute_day (POS standing), %d days" % len(days), NEW and not bad and len(days) >= 8, bad[:3])

    # ---------------------------------------------------------------- the evening of day T
    if NEW:
        E._today = lambda: T
    BS._now = lambda: at(T)
    r = get("/finance/darpan/eod")
    ck("W03 the screen 200 as darpan, Devanagari, lang hi", r.status_code == 200 and "दिन का हिसाब" in r.get_data(as_text=True)
       and 'lang="hi"' in r.get_data(as_text=True), r.status_code)
    ck("W04 no returns line on the screen", r.status_code == 200 and not re.search(r"वापसी|Return|returns_p", r.get_data(as_text=True)))
    r = get("/finance/darpan/eod/api/day?d=" + T)
    j = r.get_json(silent=True) or {}
    with app.app_context():
        con = db()
        calc = K.compute_day(con, T)
        sb = con.execute("SELECT COUNT(*), MIN(bill_no), MAX(bill_no) FROM sale_bill WHERE unit='medical' AND business_date=? "
                         "AND is_credit_note=0", (T,)).fetchone()
        cn = con.execute("SELECT COUNT(*) FROM sale_bill WHERE unit='medical' AND business_date=? AND is_credit_note=1", (T,)).fetchone()[0]
        pend = [d["date"] for d in K._pending_days(con, ("staff", None)) if d["kind"] == "unlogged" and d["date"] < T]
    f = j.get("figures") or {}
    ck("W05 the day's sale = compute_day net (net of %d credit notes)" % cn, r.status_code == 200 and f.get("sale_p") == calc["net_sale_p"]
       and cn >= 1, (f.get("sale_p"), calc["net_sale_p"]))
    chk = j.get("check") or {}
    ck("W06 first / last / count = sale_bill's", (chk.get("count"), chk.get("first"), chk.get("last")) == tuple(sb), (chk, tuple(sb)))
    ck("W07 export state: came, stamp read", (j.get("export") or {}).get("came") is True and bool((j.get("export") or {}).get("hhmm")))
    ck("W08 pending lines = _pending_days (unlogged, before the day)", [p["date"] for p in j.get("pending") or []] == pend,
       ([p["date"] for p in j.get("pending") or []][:5], pend[:5]))
    r = post("/finance/darpan/eod/api/print", {"d": T})
    ck("W09 Print refused before the UPI is typed", r.status_code == 409 and (r.get_json() or {}).get("error") == "no_upi", r.status_code)

    with app.app_context():
        n0 = db().execute("SELECT COUNT(*) FROM bank_standin WHERE unit='medical' AND business_date=?", (T,)).fetchone()[0]
    r = post("/finance/darpan/eod/api/upi", {"d": T, "amount_p": 934000})
    j = r.get_json(silent=True) or {}
    f = j.get("figures") or {}
    with app.app_context():
        con = db()
        rows = [dict(x) for x in con.execute("SELECT status, amount_p, typed_by FROM bank_standin WHERE unit='medical' AND business_date=?", (T,))]
    want = None
    if f:
        want = f["sale_p"] - f["home_p"] - f["proc_p"] - 934000 + f["adjust_p"] - f["owner_p"] - f["stock_p"]
    ck("W10 UPI saved: one typed bank_standin row (SMS switch off)", r.status_code == 200 and len(rows) == n0 + 1
       and rows[-1]["status"] == "typed" and rows[-1]["typed_by"] == "darpan", (r.status_code, rows))
    ck("W11 cash recomputed = net - UPI (+adj - owner - stock)", f.get("cash_p") is not None and f.get("cash_p") == want, (f.get("cash_p"), want))
    r = post("/finance/darpan/eod/api/upi", {"d": T, "amount_p": 900000})
    with app.app_context():
        st = [x[0] for x in db().execute("SELECT status FROM bank_standin WHERE unit='medical' AND business_date=? ORDER BY id", (T,))]
    ck("W12 typed again: the earlier typed row superseded", r.status_code == 200 and st.count("typed") == 1 and "superseded" in st, st)
    jj = r.get_json(silent=True) or {}
    with app.app_context():
        shs = [dict(x) for x in db().execute("SELECT seq, final, void_at, upi_typed_p FROM darpan_eod_sheet WHERE business_date=? ORDER BY seq", (T,))]
    ck("W12b Save is the record: sheet 2 FINAL (900000), sheet 1 void -- no Print needed (S1730)", len(shs) == 2 and shs[1]["final"] == 1
       and shs[1]["upi_typed_p"] == 900000 and shs[0]["void_at"] and jj.get("sheet_current") is True, shs)
    hl = [dict(bill=x["bill"], amount_p=x["amount_p"]) for x in K.compute_day(con_(), T)["home_bills"]]
    pl = [dict(bill=x["bill"], amount_p=x["amount_p"]) for x in K.compute_day(con_(), T)["proc_bills"]]
    ck("W12c the screen carries the home / procedure bills with their amounts (S1730)", (jj.get("figures") or {}).get("home_list") == hl
       and (jj.get("figures") or {}).get("proc_list") == pl and len(pl) >= 1, ((jj.get("figures") or {}).get("proc_list"), pl))
    r = post("/finance/darpan/eod/api/print", {"d": T})
    p1 = r.get_json(silent=True) or {}
    ck("W13 Print opens the saved sheet (sheet 2, nothing new written)", r.status_code == 200 and p1.get("seq") == 2 and p1.get("again") is True, p1)
    r = post("/finance/darpan/eod/api/print", {"d": T})
    ck("W14 Print again, nothing changed: the same sheet", (r.get_json(silent=True) or {}).get("id") == p1.get("id")
       and (r.get_json(silent=True) or {}).get("again") is True)
    r = get("/finance/darpan/eod/sheet/%s" % p1.get("id"))
    h = r.get_data(as_text=True)
    with app.app_context():
        con = db()
        calc = K.compute_day(con, T)
        grey_want = set(x["bill"] for x in calc["home_bills"] + calc["proc_bills"])
        grey_want |= {x[0] for x in con.execute("SELECT DISTINCT source_ref FROM sale_item WHERE day_entry_id=? AND service LIKE '%return%'",
                                               (calc["day_entry_id"],))}
    grey = set(re.findall(r'<tr class="gy"><td>([^<]+)</td>', h))
    ck("W15 the A4 sheet 200, FINAL, three signature lines", r.status_code == 200 and "FINAL" in h and "Checked — Dr Manoj" in h)
    ck("W16 grey rows = home / procedure bills + credit notes, nothing else", grey == grey_want and len(grey_want) >= 2, (grey, grey_want))
    ck("W17 no 10-digit number on the sheet or the screen", not re.search(r"(?<!\d)\d{10}(?!\d)", h + json.dumps(j)))

    # a later export of the day: one bill more, a new file
    with app.app_context():
        con = db()
        e = con.execute("SELECT id FROM day_entry WHERE unit='medical' AND business_date=?", (T,)).fetchone()[0]
        last = max(int(x[0][1:]) for x in con.execute("SELECT source_ref FROM sale_item WHERE day_entry_id=? AND source_ref LIKE 'A%'", (e,)))
        NB = "A%06d" % (last + 1)
        con.execute("INSERT INTO sale_item (day_entry_id, unit, service, amount_p, mode, source, source_ref) VALUES (?,?,?,?,?,?,?)",
                    (e, "medical", "pharmacy", 34000, "cash", "manual", NB))
        con.execute("INSERT INTO marg_push_staging (unit, received_at, file_md5, filename_hint, status) VALUES (?,?,?,?,'applied')",
                    ("medical", T + " 21:05:00", "f" * 32, "SALE_BILLWISE_DETAIL__%s__%s-210200__ffffffff.XLS" % (T, T.replace("-", ""))))
        con.commit()
    j = get("/finance/darpan/eod/api/day?d=" + T).get_json(silent=True) or {}
    ck("W18b a newer report: the screen says Save again (S1730)", j.get("sheet_current") is False)
    ck("W18 the later export read: export 21:02, last bill " + NB, (j.get("export") or {}).get("hhmm") == "21:02"
       and (j.get("check") or {}).get("last") == NB, (j.get("export"), (j.get("check") or {}).get("last")))
    r = post("/finance/darpan/eod/api/print", {"d": T})
    p2 = r.get_json(silent=True) or {}
    with app.app_context():
        sh = [dict(x) for x in db().execute("SELECT seq, final, void_at FROM darpan_eod_sheet WHERE business_date=? ORDER BY seq", (T,))]
    ck("W19 sheet 3 FINAL, the earlier ones void", p2.get("seq") == 3 and len(sh) == 3 and all(x["final"] == 0 and x["void_at"] for x in sh[:2])
       and sh[2]["final"] == 1 and not sh[2]["void_at"], sh)
    with app.app_context():
        first_id = db().execute("SELECT id FROM darpan_eod_sheet WHERE business_date=? AND seq=1", (T,)).fetchone()[0]
    h1 = get("/finance/darpan/eod/sheet/%s" % first_id).get_data(as_text=True)
    ck("W20 the void sheet says VOID", "VOID" in h1 and "FINAL" not in h1.split("<table>")[0])

    # the bill-number check: one bill gone from the middle of the day, and one from the end of the day before
    with app.app_context():
        con = db()
        nums = sorted(int(x[0][1:]) for x in con.execute("SELECT source_ref FROM sale_item WHERE day_entry_id=? AND source_ref LIKE 'A%'", (e,)))
        MID = "A%06d" % nums[len(nums) // 2]
        con.execute("DELETE FROM sale_item WHERE day_entry_id=? AND source_ref=?", (e, MID))
        pe = con.execute("SELECT e.id, e.business_date FROM day_entry e WHERE e.unit='medical' AND e.business_date<? AND EXISTS "
                         "(SELECT 1 FROM sale_item s WHERE s.day_entry_id=e.id AND s.service NOT LIKE '%return%') "
                         "ORDER BY e.business_date DESC LIMIT 1", (T,)).fetchone()
        plast = max(int(x[0][1:]) for x in con.execute("SELECT source_ref FROM sale_item WHERE day_entry_id=? AND source_ref LIKE 'A%'", (pe[0],)))
        PL = "A%06d" % plast
        con.execute("DELETE FROM sale_item WHERE day_entry_id=? AND source_ref=?", (pe[0], PL))
        con.commit()
    j = get("/finance/darpan/eod/api/day?d=" + T).get_json(silent=True) or {}
    miss = (j.get("check") or {}).get("missing") or []
    ck("W21 a bill missing inside the day is named", MID in miss, miss)
    ck("W22 a bill missing across the day before is named", PL in miss, (PL, miss))
    r = post("/finance/darpan/eod/api/gap", {"d": T, "number": MID}, who="darpan")
    ck("W23 only the owner marks a number cancelled", r.status_code == 403)
    r = post("/finance/darpan/eod/api/gap", {"d": T, "number": MID}, who="manoj")
    j = get("/finance/darpan/eod/api/day?d=" + T).get_json(silent=True) or {}
    ck("W24 marked cancelled: no longer named", r.status_code == 200 and MID not in ((j.get("check") or {}).get("missing") or [])
       and PL in ((j.get("check") or {}).get("missing") or []))

    # the owner's view: the Hub day line and the cash month
    if NEW:
        E._today = lambda: dt.date.today().isoformat()
    with app.app_context():
        con = db()
        import sanjeevni_day as SD
        v = SD.day_view(con, T, "medical")
        txt = json.dumps(v.get("checks") or [], ensure_ascii=False)
    ck("W25 the Hub day carries 'Evening sheet ... final'", "Evening sheet" in txt and "final" in txt, txt[:200])
    ck("W26a the Hub day: no bill after sheet 2 yet", "After the evening sheet" not in txt)
    with app.app_context():
        con = db()
        NB2 = "A%06d" % (last + 2)
        con.execute("INSERT INTO sale_item (day_entry_id, unit, service, amount_p, mode, source, source_ref) VALUES (?,?,?,?,?,?,?)",
                    (e, "medical", "pharmacy", 21000, "cash", "manual", NB2))
        con.commit()
        v = SD.day_view(con, T, "medical")
        txt2 = json.dumps(v.get("checks") or [], ensure_ascii=False)
    ck("W26b a bill after the final sheet is named on the Hub with its cash", "After the evening sheet" in txt2 and NB2 in txt2
       and "short by Rs 210" in txt2, txt2[-240:])
    r = get("/finance/sanjeevni/api/day/" + T, who="manoj")
    ck("W27 the Hub's door carries it too", r.status_code == 200 and "Evening sheet" in r.get_data(as_text=True))
    r = get("/finance/darpan/kal/api/month?ym=" + T[:7], who="manoj")
    jm = r.get_json(silent=True) or {}
    dd = {d["date"]: d for d in jm.get("days") or []}
    with app.app_context():
        fin_cash = db().execute("SELECT cash_p FROM darpan_eod_sheet WHERE business_date=? AND final=1", (T,)).fetchone()
    ck("W28 the cash month: the day's eod = final, cash on sheet", r.status_code == 200 and fin_cash is not None
       and (dd.get(T, {}).get("eod") or {}).get("state") == "final" and (dd.get(T, {}).get("eod") or {}).get("cash_p") == fin_cash[0],
       dd.get(T, {}).get("eod"))
    r = get("/finance/darpan/kal/month", who="manoj")
    ck("W29 the cash month page carries the two columns' script", r.status_code == 200 and 'id="s1726js"' in r.get_data(as_text=True)
       and "Cash on sheet" in r.get_data(as_text=True))

    # the old answers unchanged where there is no sheet
    with app.app_context():
        con = db()
        same = True
        if NEW:
            for d in days[1:4]:
                if SD.day_view(con, d, "medical") != SD.day_view._s1726_orig(con, d, "medical"):
                    same = False
    ck("W30 the Hub day unchanged on days with no sheet", NEW and same)
    with app.test_request_context("/finance/darpan/kal/api/month?ym=" + T[:7], headers={"X-T-User": "manoj"}):
        if NEW:
            o = app.view_functions["darpan_kal.api_month"]._s1726_orig()
            oj = (o[0] if isinstance(o, tuple) else o).get_json()
            nj = dict(jm)
            nj.pop("eod_kit", None)
            nd = [dict(x) for x in nj.get("days") or []]
            for x in nd:
                x.pop("eod", None)
            nj["days"] = nd
            ck("W31 the cash month answer unchanged but for 'eod'", oj == nj)
        else:
            ck("W31 the cash month answer unchanged but for 'eod'", False)

    # the doors, every login
    for who, path, want_code in (("darpan", "/finance/darpan/eod/api/healthz", 200), ("manoj", "/finance/darpan/eod", 200),
                                 ("manoj", "/finance/darpan/eod/" + T, 200), ("bhawna", "/finance/darpan/eod/api/day", 200),
                                 ("stranger", "/finance/darpan/eod", 403), ("stranger", "/finance/darpan/eod/api/day", 403)):
        ck("W32 %s %s -> %d" % (who, path, want_code), get(path, who).status_code == want_code, get(path, who).status_code)
    r = post("/finance/darpan/eod/api/upi", {"d": T, "amount_p": 100}, who="bhawna")
    ck("W33 a cash recipient cannot type the UPI", r.status_code == 403)
    r = get("/finance/darpan/eod", who="manoj")
    ck("W34 the owner sees the page in English", 'lang="en"' in r.get_data(as_text=True))

    # the SMS switch on (as live): nothing written to bank_standin
    with app.app_context():
        con = db()
        con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('bank_sms.standin_on','1')")
        con.commit()
        n1 = con.execute("SELECT COUNT(*) FROM bank_standin").fetchone()[0]
    if NEW:
        E._today = lambda: T
    r = post("/finance/darpan/eod/api/upi", {"d": T, "amount_p": 910000})
    with app.app_context():
        con = db()
        n2 = con.execute("SELECT COUNT(*) FROM bank_standin").fetchone()[0]
        u = con.execute("SELECT standin_note FROM darpan_eod_upi ORDER BY id DESC LIMIT 1").fetchone()
    ck("W35 SMS stand-in on: the sheet keeps the UPI, bank_standin untouched", r.status_code == 200 and n1 == n2
       and u is not None and u[0] == "bank SMS stands in", (n1, n2, u and u[0]))

    # S1730: a named porders login (the setting) works the sheet; none by default; another porders maker never
    ck("W38b by default no extra login: reception refused (S1730)", get("/finance/darpan/eod/api/day", who="reception").status_code == 403)
    with app.app_context():
        con = db()
        con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('darpan_eod.extra_logins','reception')")
        con.commit()
    r = get("/finance/darpan/eod", who="reception")
    ck("W39 reception: the screen 200, in Devanagari (S1730)", r.status_code == 200 and 'lang="hi"' in r.get_data(as_text=True))
    r = get("/finance/darpan/eod/api/day?d=" + T, who="reception")
    ck("W40 reception: the day reads (S1730)", r.status_code == 200 and (r.get_json() or {}).get("figures", {}).get("applied") is True)
    r = post("/finance/darpan/eod/api/upi", {"d": T, "amount_p": 905000}, who="reception")
    ck("W41 reception: types the UPI (S1730)", r.status_code == 200 and (r.get_json() or {}).get("upi", {}).get("typed_by") == "reception")
    r = post("/finance/darpan/eod/api/print", {"d": T}, who="reception")
    sid = (r.get_json(silent=True) or {}).get("id")
    ck("W42 reception: prints, and opens the A4 sheet (S1730)", r.status_code == 200 and sid is not None
       and get("/finance/darpan/eod/sheet/%s" % sid, who="reception").status_code == 200)
    ck("W43 another porders maker not named: refused (S1730)", get("/finance/darpan/eod/api/day", who="shivani").status_code == 403)
    with app.app_context():
        con = db()
        con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('darpan_eod.extra_logins','')")
        con.commit()
    ck("W44 the setting emptied: reception refused (S1730)", get("/finance/darpan/eod/api/day", who="reception").status_code == 403)
    j = get("/finance/darpan/eod/api/day?d=" + T, who="manoj").get_json(silent=True) or {}
    r = post("/finance/darpan/eod/api/upi", {"d": T, "amount_p": 907000}, who="manoj")
    ck("W44b Dr Manoj types the UPI himself and gets the cash (S1730)", r.status_code == 200 and (r.get_json() or {}).get("figures", {}).get("cash_p") is not None
       and (r.get_json() or {}).get("sheet_current") is True)
    with app.app_context():
        con = db()
        con.execute("DELETE FROM setting WHERE key='darpan_eod.extra_logins'")
        con.commit()

    # S1728: the tab on Kal ka hisaab, for Darpan's view
    r = get("/finance/darpan/kal")
    h = r.get_data(as_text=True)
    ck("W37 Kal ka hisaab carries the tab 'आज का हिसाब' once (S1728)", r.status_code == 200 and h.count('id="tabEod"') == 1
       and 'href="/finance/darpan/eod"' in h)
    with app.test_request_context("/finance/darpan/kal", headers={"X-T-User": "darpan"}):
        o = getattr(app.view_functions["darpan_kal.page_kal"], "_s1728_orig", None)
        old = o().get_data(as_text=True) if o else ""
    ck("W38 Kal ka hisaab otherwise byte-for-byte as before (S1728)", bool(old) and h.replace(E.TAB_HTML, "", 1) == old)

    # the off switch
    off = os.path.join(TMP, "OFF")
    open(off, "w").close()
    if NEW:
        E.OFF_FILE = off
        app2 = Flask("walk_s1726_off")
        ck("W36 the off file: nothing mounted", E.init(app2, db, require, "medical", kal=K) is None
           and "darpan_eod.page_eod" not in app2.view_functions)
    else:
        ck("W36 the off file: nothing mounted", False)

except Exception as _ex:                                            # a crash is a red, never a silent stop
    ck("CRASH %s" % repr(_ex)[:120], False)
print("RESULT %d/%d" % (sum(RES), len(RES)))
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(0 if all(RES) else 1)
