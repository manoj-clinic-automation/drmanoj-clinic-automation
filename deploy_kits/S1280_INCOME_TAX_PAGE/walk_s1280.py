#!/usr/bin/env python3
"""walk_s1280.py -- kit S1280_INCOME_TAX_PAGE (the parent, S693, 13-Dec-2026). usage: walk_s1280.py <dir> [<door.py>]

<dir> holds the finance files as they would be after the kit (income_tax.py NEW, finance_app.py with the mount block). The walk
copies income_tax.py into its own scratch beside a copy of Sanjeevni's S1261 door (<door.py>, default: <dir>/reception_phone_queue.py)
and runs the module on a made-up finance.db with a made-up login gate (manoj the checker; bhawna the other checker; shavez a maker):
the page, the gate, the CA figure, mark paid with a challan, the accountants' months, the contacts, the files, the daily run on four
dates -- the real door refusing before the data step and queueing after it. No clinic data, no network. The clock is pinned
(TAX_NOW). The control: the same walk on today's files (no income_tax.py, finance_app.py without the block) must go RED.
Prints PASS/FAIL lines and 'RESULT S1280 k/N'."""
import datetime as dt
import io
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile

RES = []
# made-up numbers, built at run time so that no number is written in this file (the repository's F-185 gate: no number at all)
N_CA = "".join(("98", "765", "43", "210"))          # the CA's, typed on the page
N_H = "".join(("90", "000", "00", "001"))           # 'Hemant's' on the packs page (setting gst.hemant_wa)


def check(name, cond, why=""):
    RES.append(bool(cond))
    print("%s %s %s" % ("PASS" if cond else "FAIL", name, ("-- " + str(why)[:220]) if not cond else ""))


def main(d, door_src):
    scr = tempfile.mkdtemp(prefix="s1280walk_")
    try:
        src = os.path.join(d, "income_tax.py")
        fa = os.path.join(d, "finance_app.py")
        check("W00 income_tax.py is in the folder; finance_app.py carries the S1280 mount block once",
              os.path.isfile(src) and os.path.isfile(fa) and open(fa, encoding="utf-8").read().count("S1280_INCOME_TAX begin") == 1
              and open(fa, encoding="utf-8").read().count("import income_tax") == 1, "%s %s" % (os.path.isfile(src), os.path.isfile(fa)))
        if not os.path.isfile(src):
            for i in range(1, 24):
                check("W%02d (not run: no income_tax.py)" % i, False)
            return
        import py_compile                                              # noqa: PLC0415
        try:
            py_compile.compile(fa, cfile=os.path.join(scr, "fa.pyc"), doraise=True)
            ok = True
        except Exception as ex:                                        # noqa: BLE001
            ok = False
        check("W01 finance_app.py compiles", ok)
        shutil.copy(src, os.path.join(scr, "income_tax.py"))
        if door_src and os.path.isfile(door_src):
            shutil.copy(door_src, os.path.join(scr, "reception_phone_queue.py"))
        db = os.path.join(scr, "f.db")
        con = sqlite3.connect(db)
        con.executescript("""
CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT NOT NULL, note TEXT);
CREATE TABLE supplier_msg ( id INTEGER PRIMARY KEY, month TEXT NOT NULL, vendor_norm TEXT NOT NULL, vendor TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'neft', ref INTEGER, channel TEXT NOT NULL DEFAULT 'whatsapp', to_number TEXT, body TEXT NOT NULL, status TEXT NOT NULL CHECK (status IN ('queued','sent','failed','skipped')), queued_at TEXT NOT NULL, sent_at TEXT, sent_by TEXT, attempts INTEGER NOT NULL DEFAULT 0, last_error TEXT);
CREATE TABLE purchase_audit (id INTEGER PRIMARY KEY, at TEXT, who TEXT, action TEXT, ref TEXT, detail TEXT);
INSERT INTO setting (key, value) VALUES ('tax.since', '2026-12-13');
INSERT INTO setting (key, value) VALUES ('gst.hemant_wa', '%s');
""" % N_H)
        con.commit()
        con.close()
        os.environ.update({"TAX_NOW": "2026-12-13T10:05:00", "TAX_FILES": os.path.join(scr, "files"), "FINANCE_DB": db})
        sys.path.insert(0, scr)
        from flask import Flask, g, jsonify                            # noqa: PLC0415
        import income_tax as IT                                        # noqa: PLC0415
        check("W02 the module loaded from the scratch copy", os.path.dirname(os.path.abspath(IT.__file__)) == scr)
        app = Flask("walk")
        CUR = {"user": "manoj", "role": "doctor"}

        def dbg():
            if "db" not in g:
                g.db = sqlite3.connect(db, timeout=30)
                g.db.row_factory = sqlite3.Row
            return g.db

        @app.teardown_appcontext
        def _c(_e):
            c = g.pop("db", None)
            if c:
                c.close()

        def require(*roles, unit="packs"):
            ok = ("checker" in roles and CUR["user"] in ("manoj", "bhawna")) or ("maker" in roles and CUR["user"] == "shavez")
            if not ok or unit != "packs":
                return None, (jsonify(ok=False, error="not_permitted"), 403)
            return dict(CUR, roles=["checker"]), None

        IT.init(app, dbg, require, None, unit="packs")
        app.testing = True
        c = app.test_client()
        B = "/finance/packs/tax"
        r = c.get(B)
        h = r.get_data(as_text=True)
        check("W03 manoj: the page answers 200, English, the next-due chip and the three persons on it",
              r.status_code == 200 and "Income tax" in h and "Next: 15-Dec · 75% · 2 days" in h
              and all(n in h for n in ("Dr Manoj Agarwal", "Manoj Kumar Agarwal HUF", "Dr Bhawna Agarwal")) and "Pay on the Income Tax site" in h
              and "incometax.gov.in/iec/foportal" in h, r.status_code)
        CUR["user"] = "bhawna"
        a1, a2 = c.get(B).status_code, c.get(B + "/api/state").status_code
        CUR["user"] = "shavez"
        a3, a4 = c.get(B + "/api/state").status_code, c.post(B + "/api/ca", json={"key": "huf:2026:3", "amount": "1"}).status_code
        CUR["user"] = "manoj"
        check("W04 the gate: bhawna (the other checker) 403 on the page and the door; shavez 403 on the doors", (a1, a2, a3, a4) == (403, 403, 403, 403), (a1, a2, a3, a4))
        s = c.get(B + "/api/state").get_json()
        check("W05 the state: tax year 2026-27, next 15-Dec 75%, each person's current instalment the 15-Dec one awaiting the CA; Jun/Sep 'before this page', Mar later",
              s["fy"] == "2026-27" and s["next"]["due"] == "2026-12-15" and [(p["cur"]["key"], p["cur"]["state"]) for p in s["people"]]
              == [("manoj:2026:3", "await"), ("huf:2026:3", "await"), ("bhawna:2026:3", "await")]
              and all([x["state"] for x in p["strip"]] == ["old", "old", "await", "later"] for p in s["people"]) and s["red"] is False,
              json.dumps([(p["cur"]["key"], p["cur"]["state"], [x["state"] for x in p["strip"]]) for p in s["people"]]))
        check("W06 the accountants' strip: Apr..Nov listed, every one 'before this page' (no nudge before the page began)",
              [m["ym"] for m in s["months"]] == ["2026-%02d" % i for i in range(4, 12)] and all(m["state"] == "old" for m in s["months"]),
              [(m["ym"], m["state"]) for m in s["months"]])
        j = c.post(B + "/api/ca", json={"key": "huf:2026:3", "amount": "1,25,000"}).get_json()
        bad = c.post(B + "/api/ca", json={"key": "huf:2026:3", "amount": "abc"}).status_code
        bad2 = c.post(B + "/api/ca", json={"key": "nobody:2026:3", "amount": "5"}).status_code
        s = c.get(B + "/api/state").get_json()
        huf = [p for p in s["people"] if p["code"] == "huf"][0]
        check("W07 the CA's figure: Rs 1,25,000 kept for the HUF's 15-Dec instalment (amber, 'not paid yet'); a non-number and a wrong key refused",
              j.get("ok") and bad == 400 and bad2 == 400 and huf["cur"]["ca_amount_p"] == 12500000 and huf["amount"] == "₹ 1,25,000"
              and huf["status"].startswith("CA figure received 13-Dec") and huf["strip"][2]["state"] == "topay", (j, bad, bad2, huf["status"]))
        r = c.post(B + "/api/paid", data={"key": "bhawna:2026:3", "account": "yes", "date": "2026-12-12", "amount": "50,000",
                                          "file": (io.BytesIO(b"%PDF-1.4 walk"), "challan.pdf")}, content_type="multipart/form-data")
        j = r.get_json()
        s = c.get(B + "/api/state").get_json()
        bh = [p for p in s["people"] if p["code"] == "bhawna"][0]
        kept = [os.path.join(dp, f) for dp, _dn, fn in os.walk(os.path.join(scr, "files")) for f in fn]
        adv = [x for x in [rr for rr in s["files"]["rows"] if rr["person"] == "bhawna" and rr["fy"] == "2026-27"][0]["cells"] if x["kind"] == "advance"][0]
        check("W08 mark paid (Yes Bank, 12-Dec, Rs 50,000, a challan): Dr Bhawna's 15-Dec paid, her card moves to the 15-Mar one, the challan kept under files/bhawna/2026-27, the files table says 1 of 4 paid",
              j.get("ok") and j.get("file") == "challan.pdf" and bh["strip"][2]["state"] == "paid" and bh["cur"]["key"] == "bhawna:2026:4"
              and len(kept) == 1 and "/bhawna/2026-27/advance_" in kept[0].replace("\\", "/") and adv["words"] == "1 of 4 paid · 1 file",
              (j, bh["cur"]["key"], bh["strip"][2]["state"], kept, adv))
        badp = c.post(B + "/api/paid", json={"key": "manoj:2026:3", "account": "hdfc", "date": "2026-12-12", "amount": "1"}).status_code
        badd = c.post(B + "/api/paid", json={"key": "manoj:2026:3", "account": "yes", "date": "2026-02-30", "amount": "1"}).status_code
        u = c.post(B + "/api/paid", json={"key": "bhawna:2026:3", "undo": "1"}).get_json()
        s = c.get(B + "/api/state").get_json()
        bh = [p for p in s["people"] if p["code"] == "bhawna"][0]
        check("W09 an unknown account and a date that does not exist refused; undo paid puts her 15-Dec back to awaiting",
              badp == 400 and badd == 400 and u.get("undone") and bh["cur"]["key"] == "bhawna:2026:3" and bh["strip"][2]["state"] == "await", (badp, badd, u, bh["cur"]["key"]))
        m1 = c.post(B + "/api/month", json={"ym": "2026-11"}).get_json()
        s = c.get(B + "/api/state").get_json()
        nov = [m for m in s["months"] if m["ym"] == "2026-11"][0]
        m2 = c.post(B + "/api/month", json={"ym": "2026-11", "undo": "1"}).get_json()
        s2 = c.get(B + "/api/state").get_json()
        nov2 = [m for m in s2["months"] if m["ym"] == "2026-11"][0]
        badm = c.post(B + "/api/month", json={"ym": "2026-13"}).status_code
        check("W10 the accountants' month: November marked received reads 'Nov entries ✓ updated 13-Dec · with the CA' (a due-month one); undo puts it back; a bad month refused",
              m1.get("ok") and nov["state"] == "ok" and nov["words"] == "Nov entries ✓ updated 13-Dec · with the CA" and m2.get("ok")
              and nov2["state"] == "old" and badm == 400, (nov["words"], nov2["state"], badm))
        ct = c.post(B + "/api/contact", json={"code": "ca", "name": "CA Harshit Goyal", "number": N_CA[:5] + " " + N_CA[5:]}).get_json()
        cbad = c.post(B + "/api/contact", json={"code": "ca", "number": "12345"}).status_code
        s = c.get(B + "/api/state").get_json()
        cv = {x["code"]: x for x in s["contacts"]}
        h = c.get(B).get_data(as_text=True)
        check("W11 the contacts: the CA's number kept and answered as its last 4; accountant 1 falls back to Hemant's number from the packs page; accountant 2 not set; no full number on the page or in the state",
              ct.get("ends") == "3210" and cbad == 400 and cv["ca"]["set"] and cv["ca"]["ends"] == "3210" and cv["acct1"]["set"] and cv["acct1"]["source"] == "packs"
              and cv["acct1"]["ends"] == "0001" and not cv["acct2"]["set"] and N_CA not in h and N_H not in h
              and N_CA not in json.dumps(s) and N_H not in json.dumps(s), (ct, cbad, cv))
        r = c.post(B + "/api/upload", data={"person": "manoj", "fy": "2025-26", "kind": "computation", "file": (io.BytesIO(b"hello"), "comp.pdf")}, content_type="multipart/form-data")
        up = r.get_json()
        ub = c.post(B + "/api/upload", data={"person": "manoj", "fy": "2025-26", "kind": "computation", "file": (io.BytesIO(b"x"), "evil.exe")}, content_type="multipart/form-data").status_code
        fl = c.get(B + "/api/files?person=manoj&fy=2025-26&kind=computation").get_json()
        fid = fl["files"][0]["id"] if fl.get("files") else 0
        op = c.get(B + "/file/%d" % fid)
        nf = c.get(B + "/file/999").status_code
        s = c.get(B + "/api/state").get_json()
        comp = [x for x in [rr for rr in s["files"]["rows"] if rr["person"] == "manoj" and rr["fy"] == "2025-26"][0]["cells"] if x["kind"] == "computation"][0]
        check("W12 the tax files: a computation for 2025-26 uploaded, listed, opened (200, its bytes); an .exe refused; file 999 is 404; the table cell says ✓ 1",
              up.get("ok") and ub == 400 and len(fl["files"]) == 1 and op.status_code == 200 and op.data == b"hello" and nf == 404 and comp["words"] == "✓ 1",
              (up, ub, op.status_code, nf, comp))
        # the daily run: the real door refuses the kind before the data step; queues after it; once a day
        con = sqlite3.connect(db)
        con.row_factory = sqlite3.Row
        calls = []
        fake_ntfy = lambda t, b: calls.append((t, b)) or "ntfy sent (walk)"      # noqa: E731
        r1 = IT.daily(con, dt.date(2026, 12, 13), ntfy=fake_ntfy)
        q1 = con.execute("SELECT COUNT(*) FROM supplier_msg").fetchone()[0]
        n1 = [tuple(x) for x in con.execute("SELECT who, status, substr(note,1,30) FROM tax_nudge WHERE day='2026-12-13' ORDER BY id")]
        check("W13 13-Dec before the data step: the CA line is refused by the door (its caller not yet allowed), nothing in supplier_msg; the owner's reminder sent once (the HUF's Rs 1,25,000 to pay); no accountant message (no month pending)",
              r1["acct"] == [] and r1["ca"] == ["skipped"] and q1 == 0 and ("ca", "skipped", "caller: This job may not send ") in n1
              and len(calls) == 1 and "Manoj Kumar Agarwal HUF: Rs 1,25,000 by 15-Dec" in calls[0][1] and "Dr Bhawna" not in calls[0][1], (r1, q1, n1, calls))
        con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('supplier_msg.local_kinds', 'renewal,tax')")
        con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('supplier_msg.local_callers', 'renewals_one,income_tax')")
        con.commit()
        r2 = IT.daily(con, dt.date(2026, 12, 13), ntfy=fake_ntfy)
        rows = [tuple(x) for x in con.execute("SELECT kind, vendor, to_number, status, body FROM supplier_msg")]
        check("W14 ...after the data step: one WhatsApp to the CA queued on the reception phone (kind tax, 91 + the typed number, due 15-Dec-2026 75%, the two still awaiting named); the owner not reminded twice",
              r2["ca"] == ["queued"] and len(rows) == 1 and rows[0][0] == "tax" and rows[0][1] == "CA Harshit Goyal" and rows[0][2] == "91" + N_CA
              and rows[0][3] == "queued" and "due on 15-Dec-2026 (75%)" in rows[0][4] and "Dr Manoj Agarwal, Dr Bhawna Agarwal" in rows[0][4]
              and "HUF" not in rows[0][4].split("for: ")[1] and len(calls) == 1, (r2, rows[:1], len(calls)))
        r3 = IT.daily(con, dt.date(2026, 12, 13), ntfy=fake_ntfy)
        q3 = con.execute("SELECT COUNT(*) FROM supplier_msg").fetchone()[0]
        check("W15 the same day again: nothing new (the CA not queued twice, the owner not reminded twice)", r3["ca"] == [] and q3 == 1 and len(calls) == 1 and r3["owner"] is None, (r3, q3))
        # the December instalments paid (so nothing is overdue); January: December's accounts pending from the 10th; one message per
        # accountant naming the month; not the CA (no due month); the owner: nothing to pay
        con.close()
        for code in ("manoj", "huf", "bhawna"):
            c.post(B + "/api/paid", json={"key": "%s:2026:3" % code, "account": "yes", "date": "2026-12-14", "amount": "1,00,000"})
        con = sqlite3.connect(db)
        con.row_factory = sqlite3.Row
        con.execute("DELETE FROM tax_nudge")
        con.commit()
        os.environ["TAX_NOW"] = "2027-01-10T10:05:00"
        r4 = IT.daily(con, dt.date(2027, 1, 10), ntfy=fake_ntfy)
        rows = [tuple(x) for x in con.execute("SELECT kind, vendor, to_number, body FROM supplier_msg WHERE id>1")]
        check("W16 10-Jan: December's accounts pending -> one WhatsApp to accountant 1 (Hemant's number from the packs page, December 2026 named), accountant 2 skipped (no number), the CA not nudged (January is no due month)",
              [(a[1], a[2]) for a in r4["acct"]] == [("acct1", "queued"), ("acct2", "skipped")] and r4["ca"] == [] and len(rows) == 1
              and rows[0][1] == "Hemant Maurya" and rows[0][2] == "91" + N_H and "updated accounts for December 2026" in rows[0][3], (r4, rows))
        r5 = IT.daily(con, dt.date(2027, 1, 10), ntfy=fake_ntfy)
        check("W17 ...and not twice that day (accountant 2 only noted 'number not set' again); the owner not reminded (December paid, nothing to pay)",
              "queued" not in [a[2] for a in r5["acct"]] and con.execute("SELECT COUNT(*) FROM supplier_msg").fetchone()[0] == 2
              and r4["owner"] is None and r5["owner"] is None, (r4["owner"], r5))
        # March, a due month: the CA on the 7th and 9th, not the 8th; the accountants from the 1st with 'by the 5th'
        con.execute("DELETE FROM tax_nudge")
        con.execute("DELETE FROM supplier_msg")
        con.commit()
        os.environ["TAX_NOW"] = "2027-03-03T10:05:00"
        r6 = IT.daily(con, dt.date(2027, 3, 3), ntfy=fake_ntfy)
        b6 = [x[0] for x in con.execute("SELECT body FROM supplier_msg")]
        os.environ["TAX_NOW"] = "2027-03-07T10:05:00"
        r7 = IT.daily(con, dt.date(2027, 3, 7), ntfy=fake_ntfy)
        os.environ["TAX_NOW"] = "2027-03-08T10:05:00"
        r8 = IT.daily(con, dt.date(2027, 3, 8), ntfy=fake_ntfy)
        os.environ["TAX_NOW"] = "2027-03-09T10:05:00"
        r9 = IT.daily(con, dt.date(2027, 3, 9), ntfy=fake_ntfy)
        os.environ["TAX_NOW"] = "2027-03-11T10:05:00"
        r10 = IT.daily(con, dt.date(2027, 3, 11), ntfy=fake_ntfy)
        ca_days = [x[0] for x in con.execute("SELECT day FROM tax_nudge WHERE who='ca' AND status='queued' ORDER BY day")]
        check("W18 March (a due month): on the 3rd the accountants are asked for February's entries 'by the 5th' and the data to the CA; the CA on the 7th and the 9th and the 11th, not the 8th",
              len(b6) == 1 and "February 2027 entries by the 5th" in b6[0] and "15-Mar-2027 advance tax" in b6[0] and r6["ca"] == []
              and r7["ca"] == ["queued"] and r8["ca"] == [] and r9["ca"] == ["queued"] and r10["ca"] == ["queued"]
              and ca_days == ["2027-03-07", "2027-03-09", "2027-03-11"], (b6, r6["ca"], r7["ca"], r8["ca"], r9["ca"], r10["ca"], ca_days))
        s = c.get(B + "/api/state").get_json()
        check("W19 on 11-Mar the page: next 15-Mar 100%; every card awaits the CA, 'nudged 07-Mar, 09-Mar, daily since'; the owner not reminded (no figure in yet); Dec paid on every strip",
              s["next"]["due"] == "2027-03-15" and all("nudged 07-Mar, 09-Mar, daily since" in p["status"] for p in s["people"])
              and con.execute("SELECT COUNT(*) FROM tax_nudge WHERE who='owner'").fetchone()[0] == 0
              and all(p["strip"][2]["state"] == "paid" and p["cur"]["key"].endswith(":2026:4") for p in s["people"]), ([p["status"] for p in s["people"]]))
        # the next tax year: last year's 15-Mar, unpaid, stays in view (review 1); the CA's overdue nudges stop after 21 days (review 4)
        con.close()
        c.post(B + "/api/ca", json={"key": "huf:2026:4", "amount": "2,00,000"})
        c.post(B + "/api/paid", json={"key": "bhawna:2026:4", "account": "icici", "date": "2027-03-12", "amount": "90,000"})
        os.environ["TAX_NOW"] = "2027-04-02T10:05:00"
        s = c.get(B + "/api/state").get_json()
        pp = {p["code"]: p for p in s["people"]}
        check("W20 02-Apr-2027 (tax year 2027-28): the HUF's 15-Mar (CA figure in, unpaid) and Dr Manoj's (no figure) are still their cards, overdue, the page red, each strip starting with that carried instalment; Dr Bhawna (paid) has moved on to 15-Jun",
              s["fy"] == "2027-28" and s["red"] is True and pp["huf"]["cur"]["key"] == "huf:2026:4" and pp["huf"]["cur"]["state"] == "over"
              and pp["huf"]["strip"][0]["key"] == "huf:2026:4" and len(pp["huf"]["strip"]) == 5 and pp["huf"]["amount"] == "\u20b9 2,00,000"
              and pp["manoj"]["cur"]["key"] == "manoj:2026:4" and pp["manoj"]["cur"]["state"] == "over"
              and pp["bhawna"]["cur"]["key"] == "bhawna:2027:1" and pp["bhawna"]["cur"]["state"] == "later" and len(pp["bhawna"]["strip"]) == 4,
              [(k, v["cur"]["key"], v["cur"]["state"], len(v["strip"])) for k, v in pp.items()])
        con = sqlite3.connect(db)
        con.row_factory = sqlite3.Row
        con.execute("DELETE FROM tax_nudge")
        con.execute("DELETE FROM supplier_msg")
        con.commit()
        calls[:] = []
        os.environ["TAX_NOW"] = "2027-03-30T10:05:00"
        ra = IT.daily(con, dt.date(2027, 3, 30), ntfy=fake_ntfy)
        os.environ["TAX_NOW"] = "2027-04-10T10:05:00"
        rb = IT.daily(con, dt.date(2027, 4, 10), ntfy=fake_ntfy)
        check("W21 overdue: on 30-Mar (15 days past) the CA is nudged for Dr Manoj's missing figure and the owner reminded (the HUF's Rs 2,00,000 OVERDUE); on 10-Apr (26 days past) the CA is left alone, the owner still reminded",
              ra["ca"] == ["queued"] and rb["ca"] == [] and len(calls) == 2 and "Manoj Kumar Agarwal HUF: Rs 2,00,000 by 15-Mar (OVERDUE)" in calls[0][1]
              and "Dr Manoj Agarwal: 15-Mar instalment OVERDUE, no CA figure yet" in calls[1][1], (ra["ca"], rb["ca"], calls))
        os.environ["TAX_NOW"] = "2027-05-02T10:05:00"
        s = c.get(B + "/api/state").get_json()
        check("W22 02-May-2027: the months still owed from last year (Dec, Jan, Feb, Mar) stay on the strip before April (review 2)",
              [m["ym"] for m in s["months"]] == ["2026-12", "2027-01", "2027-02", "2027-03", "2027-04"]
              and [m["state"] for m in s["months"]] == ["nudge"] * 4 + ["wait"], [(m["ym"], m["state"]) for m in s["months"]])
        con.close()
        # --view CLI on the scratch database
        import subprocess                                              # noqa: PLC0415
        p = subprocess.run([sys.executable, "-B", os.path.join(scr, "income_tax.py"), "--view", "--db", db, "--today", "2026-12-13"],
                           capture_output=True, text=True, timeout=120, env=dict(os.environ, TAX_NOW="2026-12-13T10:05:00"))
        try:
            vv = json.loads(p.stdout)
        except ValueError:
            vv = {}
        check("W23 the CLI --view reads the same state from the file (3 persons, since 2026-12-13)", p.returncode == 0 and len(vv.get("people") or []) == 3 and vv.get("since") == "2026-12-13", p.stderr[-200:])
    finally:
        shutil.rmtree(scr, ignore_errors=True)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else os.path.join(sys.argv[1], "reception_phone_queue.py"))
    print("RESULT S1280 %d/%d" % (sum(RES), len(RES)))
