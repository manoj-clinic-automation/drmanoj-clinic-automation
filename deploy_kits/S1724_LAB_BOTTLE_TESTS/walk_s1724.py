#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1724.py -- S1724_LAB_BOTTLE_TESTS (NK Pathology, session 818; S1723's walk + the lab staff's page of tests per bottle). usage: walk_s1724.py <folder with the files to judge> <folder of the live files>
A made-up lab.db (and the DTH laptop's dth/lab.db and a finance.db) in a temp folder, no patient of the clinic; the clock fixed at 29-Dec-2026 14:00 IST.
The judged files are laid over a copy of the live folder, lab_door mounts every module as the box does, and the pages are asked through Flask's own client.
Prints WALK n/n and the failed lines. The CONTROL is the same walk on the live folder alone (no staff page, nothing for him to accept): it must go red."""
import datetime as dt
import importlib
import io
import json
import re
import os
import shutil
import sqlite3
import sys
import tempfile
import types

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
FIXED = dt.datetime(2026, 12, 29, 14, 0, tzinfo=IST)
# the made-up codes the walk gives the rates rows that have no Labmate code in an empty lab.db (as model5's code5 does on the box)
CODE5 = {"hb": "G01S01T81", "urea": "G02S01T81", "creatinine": "G02S01T83", "sodium": "G02S01T84", "potassium": "G02S01T85",
         "tlc": "G01S01T03", "platelet count": "G01S01T24", "esr": "G01S01T13", "cholesterol": "G02S02T07", "triglycerides": "G02S02T06"}
CBC = ["G01S01T81"] + ["G01S01T%02d" % i for i in range(40, 47)] + ["G01S05T%02d" % i for i in range(1, 13)]      # 20 lines; Hb's own code inside
KFT = ["G02S01T81", "G02S01T83", "G02S01T84", "G02S01T85", "G02S01T76"]
URINE = ["G03S01T%02d" % i for i in range(1, 19)]                         # 18 lines under lm:G03
NAMES = ("Ramkali Devi", "Shyam Lal", "Fatima Bano", "Kishan Pal")


def run(judge, live, label):
    tmp = tempfile.mkdtemp(prefix="w1724_")
    code = os.path.join(tmp, "code")
    shutil.copytree(live, code, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    if judge:
        for f in os.listdir(judge):
            if f.endswith(".py"):
                shutil.copy(os.path.join(judge, f), os.path.join(code, f))
    os.environ["LAB_DB"] = os.path.join(tmp, "lab.db")
    os.environ["LAB_HOME"] = tmp
    os.environ["ASSETS_DB"] = adb = os.path.join(tmp, "assets.db")
    a = sqlite3.connect(adb)
    a.execute("CREATE TABLE bills (id INTEGER PRIMARY KEY, vendor TEXT, bill_no TEXT, bill_date TEXT, total_amount REAL, status TEXT, lane TEXT, dup_of INTEGER)")
    a.execute("CREATE TABLE bill_items (id INTEGER PRIMARY KEY, bill_id INTEGER, item_name TEXT, quantity REAL, rate REAL, amount REAL)")
    a.executemany("INSERT INTO bills VALUES (?,?,?,?,?,?,?,?)", [
        (1, "Made Up Vidas", "11", "2026-08-01", 2992.5, "captured", "lab_purchase", None), (2, "Made Up Vidas", "12", "2026-09-01", 10, "rejected", "lab_purchase", None),
        (3, "Made Up Traders", "13", "2026-10-01", 50000, "captured", "lab_purchase", None), (4, "A Pharmacy", "14", "2026-11-01", 50, "captured", "pharmacy", None),
        (5, "Made Up Traders", "15", "2026-06-01", 1125, "captured", "lab_purchase", None)])
    a.executemany("INSERT INTO bill_items (bill_id, item_name, quantity, rate, amount) VALUES (?,?,?,?,?)", [
        (1, "VIDAS TSH-30400", 1, 2850, 2850), (2, "VIDAS TSH-30400", 1, 10, 10), (3, "B HCG 25TEST FINOVA", 1, 4646, 4646), (3, "AMYLASE 2X10ML CORAL", 1, 1265, 1265),
        (3, "ALP 2DX1ML ARKRAY", 2, 295, 590), (3, "LYSE M52 DIFF 500ML", 1, 4640, 4640), (4, "HIV CARD TULIP", 50, 1, 50), (5, "HIV CARD TULIP", 50, 22.5, 1125)])
    a.commit()
    a.close()
    os.makedirs(os.path.join(tmp, "dth"))
    os.makedirs(os.path.join(tmp, "_off"))
    fin = os.path.join(tmp, "finance.db")
    f = sqlite3.connect(fin, check_same_thread=False)
    f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT)")
    f.executemany("INSERT INTO setting VALUES (?,?)", [("darpan.owners", "manoj"), ("lab.masters.logins", "bhawna"), ("lab.journey.since", "2026-04-01")])
    f.commit()
    os.environ["FIN_DB"] = fin
    for m in [m for m in list(sys.modules) if m.startswith("lab_") or m in ("bhawna_home", "staff_home", "home_foot", "finance_app")]:
        del sys.modules[m]
    while code in sys.path:
        sys.path.remove(code)
    sys.path.insert(0, code)
    who = ["manoj"]
    fa = types.ModuleType("finance_app")
    fa.current_user = lambda: {"user": who[0]}
    sys.modules["finance_app"] = fa
    import lab_journey as J
    J.FIN_DB = fin
    J.LAB_DB = os.environ["LAB_DB"]
    open(J.LAB_DB, "a").close()
    J.now = lambda: FIXED
    c = J.con()
    c.execute("CREATE TABLE IF NOT EXISTS bills (source TEXT, refno TEXT, bill_date TEXT, fy TEXT, srlno TEXT, name TEXT, age TEXT, sex TEXT, company TEXT,"
              " refby TEXT, p_charge REAL, disc REAL, net REAL, receipt REAL, bal REAL, oth_refno TEXT, ipd_no TEXT, cancelled INTEGER, type TEXT, raw TEXT,"
              " asof TEXT, copy TEXT, first_copy TEXT, req_no TEXT, PRIMARY KEY (source, refno))")
    c.execute("CREATE TABLE IF NOT EXISTS lm_results (source TEXT, refno TEXT, rid TEXT, code TEXT, value TEXT, unit TEXT, nfrom TEXT, nto TEXT, reported TEXT,"
              " rep_note TEXT, login TEXT, printed TEXT, booked TEXT, asof TEXT, PRIMARY KEY (source, refno, rid))")
    c.execute("CREATE TABLE IF NOT EXISTS bill_tests (source TEXT, refno TEXT, code TEXT, reported TEXT, asof TEXT, PRIMARY KEY (source, refno, code))")
    d = sqlite3.connect(os.path.join(tmp, "dth", "lab.db"))
    d.execute("CREATE TABLE bills (source TEXT, refno TEXT, bill_date TEXT, srlno TEXT, name TEXT, age TEXT, sex TEXT, ipd_no TEXT, oth_refno TEXT, refby TEXT,"
              " company TEXT, cancelled INTEGER, PRIMARY KEY (source, refno))")
    exp = {}                                                               # the walk's own count: {ym: {"lines", "src": [w d c s], "t": {id: [lines, tests]}}}
    bn, rid = [0], [0]

    def e(ym):
        return exp.setdefault(ym, {"lines": 0, "src": [0, 0, 0, 0], "t": {}, "bills": [0, 0, 0, 0]})

    def bill(day, lines, booked, co="", refby="Self", srl=None, cancelled=0, src=0, test=None, db=None):
        bn[0] += 1
        ref = "R%05d" % bn[0]
        (db or c).execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, refby, cancelled) VALUES (?,?,?,?,?,?,?,?)",
                          ("dthpc" if db else "labpc", ref, day + " 10:%02d:00" % (bn[0] % 60), str(srl or (bn[0] % 90 + 1)), NAMES[bn[0] % 4], co, refby, cancelled))
        lines = [x if isinstance(x, tuple) else (x, "1") for x in lines]
        for x, val in lines:
            rid[0] += 1
            c.execute("INSERT INTO lm_results (source, refno, rid, code, value, booked) VALUES ('labpc',?,?,?,?,?)", (ref, str(rid[0]), x, val, booked))
        if cancelled or (srl and srl >= 7000) or db:
            return ref
        ym = day[:7]
        counted = [x for x, val in lines if val and "T" in x and not x.startswith(("G99", "G00")) and x not in ("G02S02T14", "G02S02T05")]
        if counted:
            e(ym)["bills"][src] += 1
        for x in counted:
            e(ym)["lines"] += 1
            e(ym)["src"][src] += 1
            t = test(x) if callable(test) else test
            v = e(ym)["t"].setdefault(t, [0, 0, set()])
            v[0] += 1
            v[2].add(ref)
        return ref

    def kft_test(x):
        return {"G02S01T81": "urea", "G02S01T83": "creatinine", "G02S01T84": "sodium", "G02S01T85": "potassium", "G02S01T76": "lm:G02S01T76"}[x]

    sugar = {}
    for m in [dt.date(2026, mo, dd) for mo in range(4, 13) for dd in (1, 10, 19, 28)]:
        day = m.isoformat()
        k = (m.month - 3)
        for _i in range(k):                                                # more each month
            bill(day, ["G00S01T09", "G01S05", ("G01S05T15", "")] + CBC, "G00S01T09", test="lm:G00S01T09")             # S1721: its own heading, the DLC heading, an empty line; walk-in CBC: 20 lines, one test, Hb's line inside it
        bill(day, ["G02"] + KFT + ["G99S01T01"], "G00S06T11", co="DTH IPD", src=1, test=kft_test)      # S1716: the heading line G02 is no parameter      # DTH: KFT members on their own, the comment left out
        bill(day, URINE, "G03S01T01", refby="Dr Anju Gupta", src=2, test="lm:G03")             # a centre's urine R/M
        bill(day, ["G01", "G01S01T81"], "G01S01T81", test="hb")
        bill(day, ["G02", "G02S02T09", "G02S02T12", "G02S02T14"], "G00S02T08", test=lambda x: "lm:G00S02T08")   # S1716: lipids' calculated lines under the package                 # Hb booked alone: Hb
        bill(day, ["G00S02T08", "G02S02T07", "G02S02T06", ("G02S02T05", ""), "G02S02T08", "G02S02T10", "G02S02T09", "G02S02T12", "G02S02T13", "G02S02T14"], "G00S02T08",
             test=lambda x: {"G02S02T07": "cholesterol", "G02S02T06": "triglycerides", "G02S02T08": "lm:G02S02T08", "G02S02T10": "lm:G02S02T10"}.get(x, "lm:G00S02T08"))
        bill(day, ["G02S02T07"], "", test="cholesterol")                 # cholesterol alone
        bill(day, ["G01S01T81", "G01S01T03", "G01S05T01", "G01S05T02", "G01S01T24"], "", test="lm:G00S01T09")      # Hb, TLC, DLC, platelets one by one: one CBC
        bill(day, ["G00S01T08", "G01S01T81", "G01S01T03", "G01S05T01", "G01S01T13"], "G00S01T08", test=lambda x: "esr" if x == "G01S01T13" else "lm:G00S01T09")
        bill(day, ["G00S05T15", "G02S01T81", "G01S01T03", "G01S03T14", "G02S02T09", "G02S02T08"], "G00S05T15",
             test=lambda x: {"G02S01T81": "urea", "G02S02T09": "lm:G00S02T08", "G02S02T08": "lm:G02S02T08"}.get(x, "lm:G00S01T09"))          # a Screen
        bill(day, ["G01S03T18", "G02S01T02", "G02S01T41"], "", test=lambda x: "lm:" + x)     # HbA1c, sugar fasting, GGT
        bill(day, ["G05S01T77"], "G05S01T77", test="?:G05S01T77")        # a code the master does not know
        bill(day, CBC, "G00S01T09", cancelled=1)                          # cancelled: nothing
        bill(day, ["G02S01T06"], "G02S01T06", srl=8001 + m.month)         # the lab PC's sugar slip (its line is not a parameter here)
        bill(day, [], "", srl=8100 + m.month, db=d)                      # the DTH laptop's sugar slip
        bill(day, [], "", srl=12, db=d)                                  # the laptop's ordinary bill: not a sugar slip
        blank = bill(day, [("G06S01T10", "")], "")                       # prolactin: its report is a text
        e(day[:7])["bills"][0] += 1
        e(day[:7])["lines"] += 1
        e(day[:7])["src"][0] += 1
        v = e(day[:7])["t"].setdefault("lm:G06S01T10", [0, 0, set()])
        v[0] += 1
        v[2].add(blank)
        sugar[day[:7]] = sugar.get(day[:7], 0) + 2
        e(day[:7])["bills"][3] += 2
    for ym, n in sugar.items():
        v = e(ym)["t"].setdefault("lm:G02S01T06", [0, 0, set()])
        v[0] += n
        e(ym)["lines"] += n
        e(ym)["src"][3] += n
    for ym in exp:
        for v in exp[ym]["t"].values():
            v[1] = len(v[2]) if v[2] else v[0]
    c.commit()
    d.commit()
    d.close()
    res = []
    ok = lambda name, cond: res.append((name, bool(cond)))                 # noqa: E731
    import lab_master as LMA
    real_master = LMA.master

    def master(cc, m5=None):
        L = real_master(cc, m5)
        for k2, v2 in CODE5.items():
            L["m5"]["by_key"].setdefault(k2, {})["code5"] = v2
        return L
    LMA.master = master
    import lab_door
    from flask import Flask
    app = Flask("w1724")
    app.testing = True
    lab_door.init(app, lambda: f)
    try:
        V = importlib.import_module("lab_volumes") if os.path.isfile(os.path.join(code, "lab_volumes.py")) else None
    except Exception:                                                      # noqa: BLE001
        V = None
    ok("lab_door mounted lab_volumes without a fault", V is not None and getattr(lab_door, "S1714_FAILED", "x") is None)
    if V is None:
        return res
    V.now_ist = lambda: FIXED
    cl = app.test_client()

    def get(path, u="manoj"):
        who[0] = u
        return cl.get(path)

    r = get("/finance/lab/volumes")
    ok("the page answers him 200, five views", r.status_code == 200 and all(x in r.get_data(as_text=True) for x in ("This month", "The year", "One test", "By source", "EM200 proposal", "Semi-automatic (in use)", "EM200 (proposed)")))
    ok("the page answers Dr Bhawna 200", get("/finance/lab/volumes", "bhawna").status_code == 200)
    ok("reception gets 403 on the page, the state and the Excel", all(get(p, "reception").status_code == 403 for p in ("/finance/lab/volumes", V.STATE, V.XLSX)))
    r = get(V.STATE)
    S = r.get_json() if r.status_code == 200 else None
    ok("the state answers 200", S is not None)
    if S is None:
        return res
    if os.environ.get("W1724_DUMP") and label == "judged":              # for the page-script walk (node + jsdom, on the PC only)
        with open(os.path.join(os.environ["W1724_DUMP"], "page.html"), "w", encoding="utf-8") as fh:
            fh.write(get("/finance/lab/volumes").get_data(as_text=True))
        with open(os.path.join(os.environ["W1724_DUMP"], "state.json"), "w", encoding="utf-8") as fh:
            json.dump(S, fh)
    ok("a GET writes nothing: no lab_vol_month table before the nightly", not c.execute("SELECT 1 FROM sqlite_master WHERE name='lab_vol_month'").fetchone())
    ok("months Apr-2026 .. Dec-2026, Dec live", S["months"] == ["2026-%02d" % i for i in range(4, 13)] and S["live"] == "2026-12" and "2026-12" not in S["closed"])
    by = dict((t["id"], t) for t in S["tests"])

    def tot(ym):
        return sum(sum(v[:4]) for v in S["vol"][ym].values())
    good = True
    for ym in S["months"]:
        q = c.execute("SELECT COUNT(*) FROM lm_results r JOIN bills b ON b.source=r.source AND b.refno=r.refno WHERE b.source='labpc' AND b.bill_date>=? AND"
                      " b.bill_date<? AND COALESCE(b.cancelled,0)=0 AND CAST(b.srlno AS INTEGER)<7000 AND r.code NOT LIKE 'G99%' AND r.code NOT LIKE 'G00%' AND r.code GLOB 'G*T*' AND r.code<>'G02S02T14'"
                      " AND (r.value<>'' OR r.code='G06S01T10')",
                      (ym + "-01", V.nxt(ym) + "-01")).fetchone()[0] + sugar.get(ym, 0)
        good = good and tot(ym) == q == exp[ym]["lines"]
    ok("every month's parameters = a direct SQL count = the walk's own count", good)
    dec = S["vol"]["2026-12"]
    nd = exp["2026-12"]["t"]
    ok("CBCs: the lines with a result, one test each; TLC / DLC / platelets one by one, a small set and a Screen's are CBCs too", dec.get("lm:G00S01T09", [0] * 8)[0] == nd["lm:G00S01T09"][0]
       and sum(dec["lm:G00S01T09"][4:8]) == nd["lm:G00S01T09"][1] == 4 * 9 + 12)
    ok("no TLC, DLC, platelet or small-set row is left", not any(i in dec for i in ("tlc", "lm:G01S05", "platelet count", "lm:G00S01T08")))
    ok("the small set's ESR stays an ESR", sum(dec.get("esr", [0] * 12)[4:8]) == 4)
    ok("no profile's name stands as a test (KFT, LFT, Screen 4)", not any(k.startswith(("lm:G00S06", "?:G00", "lm:G00S05")) for k in dec))
    ok("a report without a typed value counts one", sum(dec.get("lm:G06S01T10", [0] * 12)[:4]) == 4 == sum(dec["lm:G06S01T10"][4:8]))
    lip = [sum(dec.get(i, [0] * 12)[8:]) for i in ("lm:G00S02T08", "cholesterol", "triglycerides", "lm:G02S02T08", "lm:G02S02T10")]
    ok("a lipid profile is charged once: its parts carry no cost, a cholesterol alone does", lip == [12, 4, 0, 0, 0] and sum(dec["cholesterol"][4:8]) == 8)
    ok("no heading line (G01, G02) counts anywhere", not any(k in ("?:G01", "?:G02") for k in dec))
    ok("the lipid profile's VLDL and ratio lines count under the profile; its interpretation does not", sum(dec.get("lm:G00S02T08", [0] * 8)[:4]) == nd["lm:G00S02T08"][0] == 24)
    ok("Hb booked alone counts under Hb; the CBC's Hb line does not", sum(dec.get("hb", [0] * 8)[:4]) == nd["hb"][0])
    ok("a KFT's lines count under its own tests (urea, creatinine, sodium, potassium, ionic calcium)",
       all(sum(dec.get(i, [0] * 8)[:4]) == nd[i][0] for i in ("urea", "creatinine", "sodium", "potassium", "lm:G02S01T76")))
    ok("the urine R/M's 18 lines under lm:G03 (a group key)", dec.get("lm:G03", [0] * 8)[2] == nd["lm:G03"][0] == 18 * nd["lm:G03"][1])
    ok("a code the master does not know stands under 'Not in the master'", dec.get("?:G05S01T77", [0] * 8)[0] == nd["?:G05S01T77"][0] and
       by.get("?:G05S01T77", {}).get("group") == "Not in the master")
    ok("sugar slips of both PCs as random blood sugar, source 'sugar'", dec.get("lm:G02S01T06", [0] * 8)[3] == sugar["2026-12"] and dec["lm:G02S01T06"][0] == 0)
    er = dict((x["label"], x) for x in V.erba_rows(S)[0])
    nmon = float(len(S["closed"]))
    ok("the EM200's glucose = every blood sugar, the slips too", er["Glucose"]["real"] == 12)
    ok("HbA1c on the EM200 at the lab's own volume (4 a month)", by["lm:G01S03T18"]["em"] == round(99.81 + 20800 / 4.0, 2))
    ok("GGT and ionic calcium: no figure of the semi-automatic machine, no cost", by["lm:G02S01T41"]["now"] is None and by["lm:G02S01T76"]["now"] is None)
    ok("costs of his 2022 list: triglycerides 30, HDL 30; thyroid profile T4 + TSH 123.5", by["triglycerides"]["now"] == 30 and by["lm:G02S02T08"]["now"] == 30
       and LMA.master(c)["by"]["lm:G06S02T10"]["cost"]["now"] == 123.5)
    ok("sources: walk-in, DTH, centre, sugar as built", all([sum(v[k] for v in dec.values()) for k in range(4)] == exp["2026-12"]["src"] for _ in [0]))
    ok("bills by source as built", S["bills"]["2026-12"] == exp["2026-12"]["bills"])
    tL = LMA.master(J.con_ro() if hasattr(J, "con_ro") else sqlite3.connect("file:%s?mode=ro" % J.LAB_DB, uri=True))
    import lab_master as MM
    k_ids = ["urea", "creatinine", "sodium", "potassium"]
    for mode in ("now", "em"):
        one = sum((V.cost(S, by[i], "2026-12", mode) or 0) for i in k_ids)
        ok("a KFT's reagents (%s) = lab_master.cost() of its tests" % mode, abs(one - MM.cost(k_ids, tL["by"], mode)[0]) < 1e-6)
    ok("the CBC's reagents = its cost x CBCs done (not x 20)", abs(V.reag(S, by["lm:G00S01T09"], ["2026-12"], "now")[0] - tL["by"]["lm:G00S01T09"]["cost"]["now"] * nd["lm:G00S01T09"][1]) < 1e-6)
    blob = json.dumps(S)
    ok("no patient name or Lab No. in the state", not any(x in blob for x in NAMES) and "R0000" not in blob)
    ok("the 19 ERBA parameters are carried", len(S["erba"]) == 19)
    # the Excel
    r = get(V.XLSX + "?m=2026-12")
    import openpyxl
    try:
        wb = openpyxl.load_workbook(io.BytesIO(r.data))
    except Exception:                                                      # noqa: BLE001
        wb = None
    ok("the Excel answers 200 and opens", r.status_code == 200 and wb is not None)
    if wb is not None:
        ok("its sheets: This month, The year, By source, EM200 proposal", wb.sheetnames == ["This month", "The year", "By source", "EM200 proposal"])
        sm = sum(row[2] for row in wb["This month"].iter_rows(min_row=3, values_only=True) if isinstance(row[2], int))
        sy = sum(row[2 + len(S["months"])] for row in wb["The year"].iter_rows(min_row=2, values_only=True) if isinstance(row[2 + len(S["months"])], int))
        ok("This month's total = the page's (%d)" % tot("2026-12"), sm == tot("2026-12"))
        ok("The year's total = the page's", sy == sum(tot(x) for x in S["months"]))
        txt = " ".join(str(v) for ws in wb.worksheets for row in ws.iter_rows(values_only=True) for v in row if v is not None)
        ok("no patient name in the Excel", not any(x in txt for x in NAMES))
    r = get(V.XLSX + "?m=FY")
    ok("the Excel of the year so far answers 200", r.status_code == 200)
    # the freeze
    cw = sqlite3.connect(J.LAB_DB)
    cw.execute("CREATE TABLE lab_vol_month (ym TEXT NOT NULL, test_id TEXT NOT NULL, src TEXT NOT NULL, n_lines INTEGER NOT NULL, n_bills INTEGER NOT NULL,"
               " cost_now REAL, cost_em REAL, frozen_at TEXT NOT NULL, PRIMARY KEY (ym, test_id, src))")          # the table as S1714 made it, one old row in it
    cw.execute("INSERT INTO lab_vol_month VALUES ('2026-04','urea','w',5,5,5,6,'2026-12-29 18:02')")
    cw.commit()
    V._LIVE.clear()
    s0 = get(V.STATE)
    ok("a month frozen before this kit still reads (the table without the new column)", s0.status_code == 200 and s0.get_json()["vol"]["2026-04"]["urea"] == [5, 0, 0, 0] * 3)
    V.freeze("2026-04", "walk", "again", cw)
    ok("frozen again: the column is there and April reads as it did live", "n_cost" in [x[1] for x in cw.execute("PRAGMA table_info(lab_vol_month)")] and
       get(V.STATE).get_json()["vol"]["2026-04"] == S["vol"]["2026-04"])
    got = V.freeze_due(FIXED, cw)
    ok("the nightly freezes May..Nov (April stands), not Dec", [x[0] for x in got] == ["2026-%02d" % i for i in range(5, 12)])
    ok("a second run freezes nothing", V.freeze_due(FIXED, cw) == [])
    ok("1-Dec 01:59 IST: November not yet closed; 02:00: closed", not V.closed("2026-11", dt.datetime(2026, 12, 1, 1, 59, tzinfo=IST)) and
       V.closed("2026-11", dt.datetime(2026, 12, 1, 2, 0, tzinfo=IST)))
    S2 = get(V.STATE).get_json()
    ok("frozen months read the same as they were read live", all(S2["vol"][ym] == S["vol"][ym] and S2["bills"][ym] == S["bills"][ym] for ym in S["months"][:-1]))
    ok("frozen months say so, Dec does not", set(S2["frozen"]) == set(S["months"][:-1]))
    b2, u = dict((t["id"], t) for t in S2["tests"]), tL["by"]["urea"]["cost"]
    ok("a frozen month keeps its costs: November's urea = cost x tests done", S2["cost"]["2026-11"].get("urea") == [u["now"], u["em"]] and
       abs(V.reag(S2, b2["urea"], ["2026-11"], "now")[0] - u["now"] * exp["2026-11"]["t"]["urea"][1]) < 1e-6)
    bill("2026-11-20", CBC, "G00S01T09", test="lm:G00S01T09")
    bill("2026-12-28", CBC, "G00S01T09", test="lm:G00S01T09")
    c.commit()
    V._LIVE.clear()
    S3 = get(V.STATE).get_json()
    ok("a bill added to a closed month does not change it", S3["vol"]["2026-11"] == S2["vol"]["2026-11"])
    ok("a bill added to the current month does (+20)", sum(S3["vol"]["2026-12"]["lm:G00S01T09"][:4]) == sum(S2["vol"]["2026-12"]["lm:G00S01T09"][:4]) + 20)
    who[0] = "bhawna"
    r = cl.post(V.AGAIN, json={"ym": "2026-11"})
    ok("'Read this month again' re-freezes November with the new bill", r.status_code == 200 and
       sum(get(V.STATE).get_json()["vol"]["2026-11"]["lm:G00S01T09"][:4]) == sum(S2["vol"]["2026-11"]["lm:G00S01T09"][:4]) + 20)
    ok("... and writes its note", cw.execute("SELECT COUNT(*) FROM lab_vol_note WHERE ym='2026-11' AND who='bhawna'").fetchone()[0] == 1)
    who[0] = "bhawna"
    ok("the current month cannot be 'read again' (400)", cl.post(V.AGAIN, json={"ym": "2026-12"}).status_code == 400)
    who[0] = "reception"
    ok("reception cannot read a month again (403)", cl.post(V.AGAIN, json={"ym": "2026-11"}).status_code == 403)
    # S1722: the cost list
    md = lambda: __import__("hashlib").md5(open(adb, "rb").read()).hexdigest()                             # noqa: E731
    m0, na = md(), lambda: cw.execute("SELECT COUNT(*) FROM lab_answer").fetchone()[0] if cw.execute("SELECT 1 FROM sqlite_master WHERE name='lab_answer'").fetchone() else 0
    n0, URL = na(), V.COSTS
    row = lambda h, i: (re.search(r"<tr data-id='%s'.*?</tr>" % re.escape(i), h, re.S) or [""])[0]         # noqa: E731
    r = get(URL)
    h = r.get_data(as_text=True)
    ok("costs: the page answers him and Dr Bhawna", r.status_code == 200 and "No cost yet" in h and get(URL, "bhawna").status_code == 200)
    ok("costs: reception 403, looking and saving", get(URL, "reception").status_code == 403 and cl.post(URL, json={"ver": 0, "costs": {"urea": "1"}}).status_code == 403)
    who[0] = "manoj"
    top = h.split("not done since April")[0]
    ok("costs: ionic calcium, GGT and prolactin stand on top without a cost", all("class='no'" in row(top, i) for i in ("lm:G02S01T76", "lm:G02S01T41", "lm:G06S01T10")))
    ok("costs: urine albumin, urine sugar, urine culture, TLC and DLC are not asked for", h and "No cost yet" in h and not any(row(h, i) for i in ("albumin", "lm:G03S02T03", "tlc", "lm:G01S05")))
    ok("costs: every test stands once", "No cost yet" in h and len(re.findall(r"<tr data-id='([^']+)'", h)) == len(set(re.findall(r"<tr data-id='([^']+)'", h))) > 100)
    ok("bill: GST added and 60 in a VIDAS box: TSH 49.88; the rejected bill is not used", "49.88" in row(h, "lm:G06S02T03"))
    ok("bill: 25 in the name: beta HCG 185.84; 2 x 10 ml = 20 tests: amylase 63.25", "185.84" in row(h, "lm:G06S01T54") and "63.25" in row(h, "amylase"))
    ok("bill: another lane's bill is not read: HIV card 22.50", "22.50" in row(h, "hiv aids"))
    ok("bill: the bill scanned in part is named, the lyse stands apart", "bill 13" in h.split("Bills scanned in part")[-1] and "LYSE M52" in h)
    ok("costs: looking writes nothing", na() == n0 and md() == m0 and "No cost yet" in h)
    ver = lambda: LMA.master(cw)["ver"]                                    # noqa: E731
    post = lambda **k: cl.post(URL, json=dict({"ver": ver()}, **k)).status_code                            # noqa: E731
    cst = lambda i: [LMA.master(cw)["by"][i]["cost"][x] for x in ("now", "em")]                            # noqa: E731
    ok("save: ionic calcium's cost, the EM200's own stays", post(costs={"lm:G02S01T76": "12"}) == 200 and cst("lm:G02S01T76") == [12, 5.92])
    ok("save: a test of no biochemistry machine has one cost", post(costs={"lm:G06S01T54": "185.84"}) == 200 and cst("lm:G06S01T54") == [185.84, 185.84])
    S4 = get(V.STATE).get_json()
    b4 = dict((t["id"], t) for t in S4["tests"])
    ok("volumes: a closed month without a cost takes the one typed since", V.cost(S4, b4["lm:G02S01T76"], "2026-11", "now") == 12 and V.reag(S4, b4["lm:G02S01T76"], S4["months"], "now")[1] is False)
    u0 = cst("urea")[0]
    ok("volumes: a cost a closed month was frozen with stays", post(costs={"urea": "3"}) == 200 and cst("urea")[0] == 3 and
       (lambda s5: V.cost(s5, dict((t["id"], t) for t in s5["tests"])["urea"], "2026-11", "now") == u0 and V.cost(s5, dict((t["id"], t) for t in s5["tests"])["urea"], "2026-12", "now") == 3)(get(V.STATE).get_json()))
    ok("price: saved here, it is the price of Tests and packages, the volumes page and this page", post(rates={"urea": "210"}) == 200 and
       dict((t[0], t[4]) for t in get("/finance/lab/tests?feed=1").get_json()["tests"])["urea"] == 210 and dict((t["id"], t["price"]) for t in get(V.STATE).get_json()["tests"])["urea"] == 210
       and "data-v='210'" in row(get(URL).get_data(as_text=True), "urea"))
    ok("price: one store: only m_rate, m_cost and the packages' MRP were written", set(x[0] for x in cw.execute("SELECT kind FROM lab_answer WHERE id>?", (n0,))) <= {"m_rate", "m_cost", "m_pkg"} and na() > n0)
    ok("pack: 40 tests from the amylase pack: 31.62 a test, kept", post(packs={"amylase2x10mlcoral": "40"}) == 200 and "31.62" in row(get(URL).get_data(as_text=True), "amylase"))
    ok("save: words for a cost, an unknown test, nothing: refused", [post(costs={"urea": "abc"}), post(costs={"nosuch": "1"}), post()] == [400, 400, 400])
    ok("save: an old page cannot overwrite a newer save (409)", cl.post(URL, json={"ver": 0, "costs": {"urea": "9"}}).status_code == 409 and cst("urea")[0] == 3)
    ok("the packages' costs are there as before", all(x.status_code == 200 and "Share of fixed costs" in x.get_data(as_text=True) for x in (get(URL + "?v=packs"), get(URL + "?m=em"))) and "Each test" in get(URL + "?v=packs").get_data(as_text=True))
    ok("the Scan App's file is untouched", md() == m0 and "No cost yet" in h)
    if os.environ.get("W1724_DUMP") and label == "judged":
        with open(os.path.join(os.environ["W1724_DUMP"], "costs.html"), "w", encoding="utf-8") as fh:
            fh.write(get(URL).get_data(as_text=True))
    os.environ["ASSETS_DB"] = os.path.join(tmp, "none.db")
    r = get(URL)
    ok("without the bills the page still stands and says so", r.status_code == 200 and "could not be read" in r.get_data(as_text=True))
    os.environ["ASSETS_DB"] = adb
    # S1723: the costs of the bills in force
    ok("bill: a zero read as D: ALP 20 x 1 ml = 14.75 a test", "14.75" in row(get(URL).get_data(as_text=True), "alkaline phosphatase"))
    # S1724: the staff's page
    BOT, AK = "/finance/lab/tools/bottles", "amylase2x10mlcoral"
    f.executemany("INSERT INTO setting VALUES (?,?)", [("lab.staff.logins", "ranjit,sukhveer,sandeep"), ("lab.staff.on", "1"), ("lab.journey.on", "1")])
    f.commit()
    tools = lambda u: [x["id"] for x in (get("/finance/lab/api/tools", u).get_json() or {}).get("tools", [])]              # noqa: E731
    save = lambda u, **k: (who.__setitem__(0, u), cl.post(BOT, json=k))[1]                                              # noqa: E731
    n2 = na()
    ok("staff eye: the button stands on the home of ranjit and sukhveer, not of sandeep or shivani", ["bottles" in tools(u) for u in ("ranjit", "sukhveer", "sandeep", "shivani")] == [True, True, False, False])
    g1, g2 = get(BOT, "ranjit"), get(BOT, "sukhveer")
    hb = g2.get_data(as_text=True)
    ok("staff eye: the page opens for both, in Hindi, with a box for the amylase and the ALP", g1.status_code == g2.status_code == 200 and all(x in hb for x in ("पूरे डिब्बे से कितने टेस्ट?", "AMYLASE 2X10ML CORAL", "ALP 20X1ML ARKRAY")))
    ok("only what comes in bottles is asked: no VIDAS box, no card, no kit with its tests in the name", BOT and "ALP 20X1ML" in hb and not any(x in hb for x in ("VIDAS", "HIV CARD", "B HCG")))
    ok("no cost, price, vendor or bill on the staff's page", "ALP 20X1ML" in hb and not any(x in hb for x in ("1265", "63.25", "31.62", "14.75", "295", "Made Up", "Costs us", "bill 13", "/tests/costs")))
    ok("others are refused, looking and saving; nothing is written by looking", get(BOT, "shivani").status_code == 403 and get(BOT, "sandeep").status_code == 403 and save("shivani", key=AK, n="50").status_code == 403 and na() == n2)
    ok("the staff cannot open the Costs page or save a cost", get(URL, "sukhveer").status_code == 403 and save("sukhveer", key=AK).status_code == 400 and cl.post(URL, json={"ver": ver(), "costs": {"amylase": "1"}}).status_code == 403)
    ok("words, zero, too many, an unknown reagent: refused, nothing written", [save("sukhveer", key=AK, n=x).status_code for x in ("abc", "0", "-5", "501", "2.5")] == [400] * 5 and save("sukhveer", key="nosuch", n="5").status_code == 400 and na() == n2)
    before = cst("amylase")
    r = save("sukhveer", key=AK, n="50")
    ok("sukhveer types 50: saved with the name and the day", r.status_code == 200 and "Sukhveer" in (r.get_json() or {}).get("said", "") and "25" not in str(r.get_json().get("cost", "")) and set(r.get_json()) == {"ok", "n", "said"})
    ok("... one row, who and when; no cost changed", na() == n2 + 1 and cst("amylase") == before and cw.execute("SELECT kind, value, who, via FROM lab_answer ORDER BY id DESC LIMIT 1").fetchone() == ("m_bottle", "50", "sukhveer", "bottles"))
    ok("the same number again writes nothing", save("ranjit", key=AK, n="50").status_code == 200 and na() == n2 + 1)
    hc = get(URL).get_data(as_text=True)
    ok("his Costs page: first, to accept: 25.30 a test, typed by Sukhveer; the later number wins over his older 40", "for you to accept · 1" in hc and hc.index("for you to accept") < hc.index("No cost yet") and "25.3" in row(hc, "amylase") and "typed by Sukhveer" in row(hc, "amylase"))
    ok("... and the test still stands once", "for you to accept" in hc and len(re.findall(r"<tr data-id='amylase'", hc)) == 1)
    who[0] = "manoj"
    ok("he takes it: the cost is in force and it leaves the list", post(costs={"amylase": "25.3"}) == 200 and cst("amylase")[0] == 25.3 and "for you to accept" not in get(URL).get_data(as_text=True) and "25.3" in row(get(URL).get_data(as_text=True), "amylase"))
    ok("his own number typed later wins, and the staff see it", post(packs={AK: "44"}) == 200 and "28.75" in row(get(URL).get_data(as_text=True), "amylase") and "Dr Manoj" in get(BOT, "ranjit").get_data(as_text=True))
    f.execute("INSERT INTO setting VALUES ('lab.tool.bottles.logins','sukhveer,shivani')")
    f.commit()
    ok("he gives and takes it on Who has what: shivani has it, ranjit has not", ["bottles" in tools(u) for u in ("shivani", "ranjit")] == [True, False] and get(BOT, "shivani").status_code == 200 and get(BOT, "ranjit").status_code == 403)
    ok("it stands on Who has what", BOT in get("/finance/lab/tools").get_data(as_text=True))
    os.environ["ASSETS_DB"] = os.path.join(tmp, "none.db")
    ok("without the bills the staff's page stands and says so", get(BOT, "sukhveer").status_code == 200 and "अभी नहीं मिली" in get(BOT, "sukhveer").get_data(as_text=True) and save("sukhveer", key=AK, n="60").status_code == 400)
    os.environ["ASSETS_DB"] = adb
    if os.environ.get("W1724_DUMP") and label == "judged":
        for nm, u, x in (("staff.html", "sukhveer", BOT), ("costs.html", "manoj", URL)):
            with open(os.path.join(os.environ["W1724_DUMP"], nm), "w", encoding="utf-8") as fh:
                fh.write(get(x, u).get_data(as_text=True))
    # the links
    r = get(V.COSTS)
    ok("the Costs page carries the link for him", r.status_code == 200 and V.PAGE in r.get_data(as_text=True))
    open(V.OFF, "w").close()
    r = get(V.COSTS)
    ok("VOLUMES_OFF: the link is gone, the nightly freezes nothing", r.status_code == 200 and V.PAGE not in r.get_data(as_text=True) and V.off())
    os.remove(V.OFF)
    cw.close()
    c.close()
    LMA.master = real_master
    shutil.rmtree(tmp, ignore_errors=True)
    return res


def safe(judge, live, label):
    """a crash is a red line, never a walk that says nothing (F-2513)"""
    try:
        return run(judge, live, label)
    except Exception as ex:                                                # noqa: BLE001
        return [("the walk ran to its end -- it crashed: %s" % repr(ex)[:160], False)]


def main():
    judge, live = sys.argv[1], sys.argv[2]
    res = safe(judge, live, "judged")
    bad = [n for n, o in res if not o]
    print("WALK %d/%d" % (len(res) - len(bad), len(res)))
    for n in bad:
        print("  RED: " + n)
    ctl = safe(None, live, "control")
    cb = [n for n, o in ctl if not o]
    print("CONTROL %s (%d of %d red on the live files alone)" % ("red" if cb else "GREEN -- the walk proves nothing", len(cb), len(ctl)))
    sys.exit(0 if not bad and cb else 1)


if __name__ == "__main__":
    main()
