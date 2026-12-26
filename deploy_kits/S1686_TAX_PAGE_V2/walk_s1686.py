#!/usr/bin/env python3
"""walk_s1686.py -- kit S1686_TAX_PAGE_V2 (the parent, S800, 26-Dec-2026). usage: walk_s1686.py <dir> [<old income_tax.py for the door-code compare>] [<copy of finance.db>]
<dir> holds income_tax.py as it would be after the kit. On a made-up finance.db, made-up papers and a made-up login gate, the clock
pinned to 26-Dec-2026 21:00 IST: the page as his login (200, the seven sections of mock-up v4, the Related addresses exactly), a staff
login 403; api/state's new fields beside every older one; the three dialogs and the month, returns, contact, paper and zip doors still
save through the same doors and the page shows what they saved; a past year never says 'n of 4 paid' (F-2495); no phone number beyond
its last 4 in the HTML; the daily run's dry shape; every door function's code equal to the S1610 file's. With a copy of the real
finance.db (third argument; it stays in the device VM, D656): the LIVE-SHAPE read -- the page 200, no Traceback, no 10-digit run.
The control: today's income_tax.py (S1610's, b829c4d2) must go RED. Prints PASS/FAIL lines and 'RESULT S1686 k/N'."""
import datetime as dt, importlib.util, io, os, re, shutil, sqlite3, sys, tempfile, zipfile
RES = []


def check(name, cond, why=""):
    RES.append(bool(cond)); print("%s %s %s" % ("PASS" if cond else "FAIL", name, ("-- " + str(why)[:240]) if not cond else ""))


def norm(co):
    """A code object as a tuple without its line numbers (nested code objects too), so a moved function still compares equal."""
    import types
    return (co.co_code, co.co_names, co.co_varnames, co.co_argcount, tuple(norm(k) if isinstance(k, types.CodeType) else k for k in co.co_consts))


def load(path, name):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def main(d, old=None, livedb=None):
    src = os.path.join(d, "income_tax.py")
    scr = tempfile.mkdtemp(prefix="s1686walk_")
    try:
        db = os.path.join(scr, "f.db"); con = sqlite3.connect(db)
        num = "9" + "8" * 9
        con.executescript("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT NOT NULL, note TEXT);"
                          "INSERT INTO setting (key, value) VALUES ('tax.since', '2026-05-01');")
        con.execute("INSERT INTO setting (key, value) VALUES ('tax.ca_wa', ?)", (num,))
        con.execute("CREATE TABLE tax_inst (key TEXT PRIMARY KEY, person TEXT NOT NULL, ty INTEGER NOT NULL, n INTEGER NOT NULL, "
                    "ca_amount_p INTEGER, ca_at TEXT, ca_by TEXT, paid_date TEXT, paid_account TEXT, paid_amount_p INTEGER, paid_at TEXT, paid_by TEXT, note TEXT)")
        for person, amts in (("manoj", (120000, 240000, 240000)), ("huf", (30000, 60000, 60000)), ("bhawna", (45000, 90000, 90000))):   # as the live page stands: three paid
            for n, (amt, day) in enumerate(zip(amts, ("2026-06-14", "2026-09-13", "2026-12-12")), 1):
                con.execute("INSERT INTO tax_inst (key, person, ty, n, ca_amount_p, ca_at, paid_date, paid_account, paid_amount_p, paid_at, paid_by) VALUES (?,?,2026,?,?,?,?,?,?,?,'manoj')",
                            ("%s:2026:%d" % (person, n), person, n, amt * 100, day, day, "yes", amt * 100, day + " 10:00:00"))
        con.commit(); con.close()
        m = os.path.join(scr, "mod"); os.makedirs(m); shutil.copy(src, os.path.join(m, "income_tax.py"))
        files = os.path.join(scr, "files")
        os.environ.update({"TAX_NOW": "2026-12-26T21:00:00", "TAX_FILES": files, "FINANCE_DB": db})
        sys.path.insert(0, m)
        from flask import Flask, g
        import income_tax as IT
        app = Flask("walk")

        def dbg():
            if "db" not in g:
                g.db = sqlite3.connect(db, timeout=30); g.db.row_factory = sqlite3.Row
            return g.db

        @app.teardown_appcontext
        def _c(_e):
            c = g.pop("db", None)
            if c:
                c.close()
        WHO = {"user": "manoj", "role": "doctor", "roles": ["checker"]}

        def require(*roles, unit="packs"):
            return dict(WHO), None
        IT.init(app, dbg, require, None, unit="packs"); app.testing = True
        c = app.test_client(); B = "/finance/packs/tax"

        def q(sql, *a):
            cc = sqlite3.connect(db); cc.row_factory = sqlite3.Row; r = cc.execute(sql, a).fetchall(); cc.close(); return r

        def page():
            r = c.get(B); return r.status_code, r.data.decode("utf-8")

        def state():
            return c.get(B + "/api/state").get_json() or {}
        SECT = ('id="adv"', 'id="acc"', 'id="ret"', 'id="files"', 'id="people"', 'id="how"', 'id="related"')
        check("W01 VERSION S1686", getattr(IT, "VERSION", "") == "S1686", getattr(IT, "VERSION", ""))
        try:
            body(IT, c, B, q, page, state, SECT, WHO, db, old, livedb, scr, require, Flask, g, num)
        except Exception as ex:                                        # noqa: BLE001
            check("W99 the walk stopped: %s" % type(ex).__name__, False, repr(ex)[:200])
    finally:
        shutil.rmtree(scr, ignore_errors=True)
    k = sum(RES); print("RESULT S1686 %d/%d" % (k, len(RES)))
    return 0 if k == len(RES) else 1


def body(IT, c, B, q, page, state, SECT, WHO, db, old, livedb, scr, require, Flask, g, num):
    if True:
        sc, h = page()
        check("W02 the page 200 for his login, the seven sections of mock-up v4 present, Inter asked for", sc == 200 and all(s in h for s in SECT) and "fonts.googleapis.com" in h, (sc, [s for s in SECT if s not in h]))
        WHO["user"] = "shavez"; rs = c.get(B); ra = c.get(B + "/api/state"); WHO["user"] = "manoj"
        check("W03 a staff login: the page 403 (words, no data) and api/state 403", rs.status_code == 403 and ra.status_code == 403 and b"Dr Manoj" in rs.data and 'id="adv"' not in rs.data.decode(), (rs.status_code, ra.status_code))
        want = ['href="/portal"', 'href="/finance/packs"', 'href="/finance/packs#d_shelf"', 'href="/finance/packs/gst"', 'href="/finance/packs/checklist"',
                'href="%s" target="_blank"' % IT.PAY_URL, 'href="#how"', 'href="%s" target="_blank"' % IT.EPAY_URL]
        check("W04 the header: Portal · Pay on the IT site · e-Pay Tax · Related pages with the six real addresses and the two greyed 'later' cards",
              all(w in h for w in want) and h.count('class="soon"') == 2 and "Related pages" in h and "⌂ Portal" in h and "Income-tax Act" not in h.split('<div class="wrap">')[0],
              [w for w in want if w not in h])
        st = state()
        old_keys = {"accounts", "contacts", "epay_url", "files", "fy", "hour", "months", "next", "nudge_words", "ok", "pay_url", "people", "red", "returns", "since", "today", "ty"}
        new_keys = {"needs", "paid_total_p", "docs", "itr", "nudge_log"}
        check("W05 api/state keeps every S1610 key and gains needs · paid_total_p · next.state · docs · itr · nudge_log · files.totals",
              old_keys <= set(st) and new_keys <= set(st) and "state" in st["next"] and "totals" in st["files"] and set(st["files"]["totals"]) == {"manoj", "huf", "bhawna"}
              and all("ca_nudged" in e for p in st["people"] for e in p["strip"]), sorted(set(st)))
        check("W06 ONE advance-tax table: three person rows, columns 15-Jun · 15-Sep · 15-Dec · Next · 15-Mar · 100%, the actions, the foot line",
              h.count('<table class="tbl">') == 1 and h.count('<td class="p">') == 3 and '<th>15-Jun</th><th>15-Sep</th><th>15-Dec</th><th class="nx">Next · 15-Mar · 100%</th>' in h
              and h.count('">CA’s figure</button>') == 3 and h.count('">Mark paid</button>') == 3 and "Needs you now: nothing" in h and "paid so far <b>₹&nbsp;9,75,000</b>" in h and h.count("✓ paid</span>") == 9,
              (h.count('<td class="p">'), "Needs you now" in h))
        # W07 the CA's figure
        r = c.post(B + "/api/ca", json={"key": "manoj:2026:4", "amount": "1,25,000"}).get_json()
        sc, h = page(); st = state()
        check("W07 CA's figure saved through api/ca: the Next cell says 'to pay' with the amount, Needs you now names him, the header's state word",
              r.get("ok") and h.count('<span class="chip warn">to pay</span>') == 1 and "₹&nbsp;1,25,000" in h and "Needs you now: Dr Manoj Agarwal: pay ₹\u00a01,25,000 by 15-Mar" in h
              and st["next"]["state"] == "CA’s figure in — to pay" and st["needs"].startswith("Dr Manoj Agarwal: pay"), (r, st["next"], st["needs"]))
        # W08 mark paid: the not-open instalment twice (S1319), with a challan
        r1 = c.post(B + "/api/paid", data={"key": "manoj:2026:4", "account": "icici", "date": "2026-12-26", "amount": "125000"}).get_json()
        r2 = c.post(B + "/api/paid", data={"key": "manoj:2026:4", "account": "icici", "date": "2026-12-26", "amount": "125000", "again": "1",
                                            "file": (io.BytesIO(b"%PDF-1.4 challan"), "challan.pdf")}, content_type="multipart/form-data").get_json()
        sc, h = page(); st = state()
        cellok = re.search(r'<td class="c nx" onclick="paidCell\(\'manoj:2026:4\',\'manoj\',\'2026-27\',[^>]*>.*?✓ paid.*?26-Dec · <span class="amt">₹&nbsp;1,25,000</span></span> · ICICI</span></td>', h, re.S)
        check("W08 Mark paid through api/paid: the not-yet-open 15-Mar refused once (S1319), saved on the second press with its challan; the cell '✓ paid · date · amount · account'; paid so far; '4 of 4 paid · 1 file' this year; his row's buttons move to next year's 15-Jun; the header 'opens 01-Mar'",
              (not r1.get("ok")) and r1.get("again") and r2.get("ok") and r2.get("file") == "challan.pdf" and cellok and st["paid_total_p"] == 110000000
              and "paid so far <b>₹&nbsp;11,00,000</b>" in h and any(c["kind"] == "advance" and c["paid"] == 4 and c["n"] == 1 for r_ in st["files"]["rows"] if r_["person"] == "manoj" and r_["fy"] == "2026-27" for c in r_["cells"])
              and '<span class="n">1</span> <span class="z">· 4 of 4 paid</span>' in h and "toggle('caf_manoj:2027:1')" in h and st["next"]["state"] == "opens 01-Mar", (r1, r2, bool(cellok), st["paid_total_p"], st["next"]["state"]))
        # W09 undo paid
        r = c.post(B + "/api/paid", json={"key": "manoj:2026:4", "undo": "1"}).get_json()
        sc, h = page()
        check("W09 the paid mark undone through api/paid: the cell back to 'to pay' (the CA's figure kept), the challan still kept",
              r.get("ok") and r.get("undone") and h.count('<span class="chip warn">to pay</span>') == 1 and len(q("SELECT id FROM tax_file WHERE kind='advance'")) == 1, r)
        # W10 months
        r = c.post(B + "/api/month", json={"ym": "2026-11"}).get_json(); sc, h = page()
        t_nov = re.search(r'<button type="button" class="m tap ca" onclick="monthMark\(this,\'2026-11\',1\)"><b>Nov</b>with CA</button>', h)
        t_oct = re.search(r'<button type="button" class="m tap due" onclick="monthMark\(this,\'2026-10\',0\)"><b>Oct</b>asked since 10-Nov</button>', h)
        r2 = c.post(B + "/api/month", json={"ym": "2026-11", "undo": "1"}).get_json(); sc, h2 = page()
        check("W10 the 12-month strip: Nov marked received through api/month shows 'with CA' (a due month), Oct 'asked since 10-Nov', Jan–Mar '—'; undone it is 'asked' again",
              r.get("ok") and t_nov and t_oct and h.count("<b>Jan</b>—") == 1 and h.count("<b>Mar</b>—") == 1 and r2.get("ok") and "<b>Nov</b>asked since 01-Dec" in h2 and len(re.findall(r'class="m[ "]', h)) == 12,
              (bool(t_nov), bool(t_oct), len(re.findall(r'class="m[ "]', h))))
        # W11 returns
        rf = c.post(B + "/api/itr", json={"person": "huf", "fy": "2025-26", "date": "2027-01-01"}).get_json()
        r = c.post(B + "/api/itr", json={"person": "huf", "fy": "2025-26", "date": "2026-08-26"}).get_json(); sc, h = page(); st = state()
        huf = [x for x in st["itr"]["huf"] if x["fy"] == "2025-26"][0]
        row = re.search(r'<tr><td>2025-26</td><td>26-Aug-2026</td><td><span class="z">—</span></td><td><span class="z">—</span></td><td><span class="z">—</span></td><td><a href="#" class="btn sm q" onclick="return itrUndo\(this,\'huf\',\'2025-26\'\)">undo filed</a></td></tr>', h)
        ru = c.post(B + "/api/itr", json={"person": "huf", "fy": "2025-26", "undo": "1"}).get_json(); sc, h2 = page()
        check("W11 Returns filed: a future date refused; marked filed through api/itr the HUF's row shows the date and 'undo filed', its line 'FY 2025-26 filed'; the 2026-27 row 'due 31-Aug-2027'; taken back -> 'Mark filed' again",
              (not rf.get("ok")) and r.get("ok") and huf["how"] == "mark" and row and "FY 2025-26 filed 26-Aug-2026" in h and "due 31-Aug-2027" in h and ru.get("ok")
              and 'itrMark(\'huf\',\'2025-26\')' in h2 and "next FY 2026-27, due 31-Aug-2027" in h2, (rf, r, bool(row), ru))
        # W12 contacts, numbers
        r = c.post(B + "/api/contact", json={"code": "acct1", "name": "Hemant Maurya", "number": "98765" + "43210"}).get_json(); sc, h = page()
        check("W12 People & reminders: the accountant saved through api/contact shows 'Hemant Maurya · ends 3210'; no 10-digit run anywhere in the HTML (the CA's number is in settings)",
              r.get("ok") and "1 · Hemant Maurya · ends 3210" in h and "ends " + num[-4:] in h and not re.search(r"\d{10}", h) and "Edit</button>" in h and h.count("cf_acct") >= 2, (r, re.findall(r"\d{10}", h)[:2]))
        # W13 a past year: counts only (F-2495)
        r = c.post(B + "/api/upload", data={"person": "bhawna", "fy": "2024-25", "kind": "advance", "file": (io.BytesIO(b"%PDF-1.4 adv"), "BHAWNA ADV TAX AY 25-26.pdf")}, content_type="multipart/form-data").get_json()
        sc, h = page(); st = state()
        bh = [x for x in st["files"]["rows"] if x["person"] == "bhawna"]
        adv24 = [c_ for x in bh if x["fy"] == "2024-25" for c_ in x["cells"] if c_["kind"] == "advance"][0]
        adv26 = [c_ for x in bh if x["fy"] == "2026-27" for c_ in x["cells"] if c_["kind"] == "advance"][0]
        check("W13 F-2495: a paper filed for 2024-25 shows as a count ('1'), never '0 of 4 paid'; only 2026-27 says 'n of 4 paid'; the person's line counts papers and years",
              r.get("ok") and adv24["words"] == "✓ 1" and "of 4" not in adv24["words"] and adv26["words"].startswith("3 of 4 paid") and h.count("of 4 paid") == 3 and h.count("of 4 instalments paid") == 3
              and "Dr Bhawna Agarwal <span class=\"s\">· 1 paper · 1 year · 2026-27: 3 of 4 instalments paid" in h and st["files"]["totals"]["bhawna"] == dict(papers=1, years=1, paid_now=3),
              (adv24, adv26["words"], h.count("of 4 paid"), st["files"]["totals"]["bhawna"]))
        # W14 the kept papers: listed, opened, linked from the returns table
        c.post(B + "/api/upload", data={"person": "bhawna", "fy": "2024-25", "kind": "itr", "file": (io.BytesIO(b"%PDF-1.4 ack"), "BHAWNA ITR ACK AY 25-26.pdf")}, content_type="multipart/form-data")
        c.post(B + "/api/upload", data={"person": "bhawna", "fy": "2024-25", "kind": "computation", "file": (io.BytesIO(b"%PDF-1.4 comp"), "BHAWNA COMP AY 25-26.pdf")}, content_type="multipart/form-data")
        fl = c.get(B + "/api/files?person=bhawna&fy=2024-25&kind=itr").get_json() or {}
        fid = fl["files"][0]["id"] if fl.get("files") else 0
        op = c.get(B + "/file/%d" % fid) if fid else None
        sc, h = page(); st = state()
        check("W14 a kept paper is listed by api/files and opens; docs in api/state carries its id; the returns table links the acknowledgement and the computation, 'acknowledgement kept' as filed",
              fid and op.status_code == 200 and op.data.startswith(b"%PDF") and (st["docs"].get("bhawna", {}).get("2024-25", {}).get("itr") or [{}])[0].get("id") == fid
              and ('<a href="%s/file/%d" target="_blank" rel="noopener">ITR-3 ack</a>' % (B, fid)) in h and "computation</a>" in h and "<td>acknowledgement kept</td>" in h, (fid, (st["docs"].get("bhawna") or {}).keys()))
        # W15 the zip
        zb = io.BytesIO()
        with zipfile.ZipFile(zb, "w") as z:
            z.writestr("MANOJ AGARWAL HUF/FY 23-24 MEANS AY 24-25/MANOJ AGARWAL HUF SAT 11000 AY 24-25.pdf", b"%PDF-1.4 a")
            z.writestr("MANOJ AGARWAL HUF/FY 25-26 MEANS AY 26-27/MANOJ AGARWAL HUF COMP AY 26-27.pdf", b"%PDF-1.4 b")
            z.writestr("MANOJ AGARWAL/DR MANOJ AGARWAL/FY 25-26 MEANS AY 26-27/MANOJ AGARWAL ITR ACK AY 26-27.pdf", b"%PDF-1.4 c")
        r = c.post(B + "/api/zip", data={"file": (io.BytesIO(zb.getvalue()), "ca.zip")}, content_type="multipart/form-data").get_json() or {}
        sc, h = page(); st = state()
        check("W15 the CA's zip still files through api/zip (3 papers); 2023-24 gets its rows; the header counts 7 papers, 2023-24 to 2026-27; Dr Manoj's return 'acknowledgement kept'",
              r.get("filed") == 3 and "2023-24" in st["files"]["fys"] and "7 papers kept, 2023-24 to 2026-27" in h and [x for x in st["itr"]["manoj"] if x["fy"] == "2025-26"][0]["how"] == "file"
              and "all three filed" not in h and "FY 2025-26: 1 of 3 filed" in h, (r, st["files"]["fys"]))
        # W16 nudges on the screen
        cc = sqlite3.connect(db)
        cc.execute("INSERT INTO tax_nudge (day, who, ref, how, status, note, at) VALUES ('2026-12-07','ca','','wa:ca','queued','reception phone #12','2026-12-07 10:00:00')")
        cc.execute("INSERT INTO tax_nudge (day, who, ref, how, status, note, at) VALUES ('2026-12-09','ca','','wa:ca','sent','reception phone #13','2026-12-09 10:00:00')")
        cc.execute("INSERT INTO tax_nudge (day, who, ref, how, status, note, at) VALUES ('2026-11-10','acct','2026-10','wa:acct1','skipped','number not set','2026-11-10 10:00:00')")
        cc.execute("DELETE FROM tax_inst WHERE key='huf:2026:3'")
        cc.commit(); cc.close()
        sc, h = page(); st = state()
        huf3 = [e for e in [p for p in st["people"] if p["code"] == "huf"][0]["strip"] if e["n"] == 3][0]
        check("W16 the nudges: the CA's two December messages sit on the 15-Dec cell ('CA asked 07-Dec, 09-Dec', overdue here since nothing was paid), the reminders log lists three lines newest first, 'sent this year: 2'",
              huf3["ca_nudged"] == ["07-Dec", "09-Dec"] and len(st["nudge_log"]) == 3 and st["nudge_log"][0]["day"] == "2026-12-09" and "sent this year: 2" in h
              and "Reminders sent this year — 3 lines" in h and "<td>the CA</td><td>advance tax</td><td>sent</td>" in h and "<td>accountants</td><td>months 2026-10</td><td>skipped</td>" in h
              and 'overdue</span><span class="d">was due 15-Dec · no CA figure yet' in h and st["next"]["state"] == "15-Dec OVERDUE" and "Needs you now: Dr Manoj Agarwal: pay ₹\u00a01,25,000 by 15-Mar; Manoj Kumar Agarwal HUF: 15-Dec instalment overdue" in h,
              (huf3.get("ca_nudged"), [x["day"] for x in st["nudge_log"]], st["next"]["state"], "sent this year: 2" in h, "Reminders sent this year — 3 lines" in h,
               "<td>the CA</td><td>advance tax</td><td>sent</td>" in h, "<td>accountants</td><td>months 2026-10</td><td>skipped</td>" in h,
               'overdue</span><span class="d">was due 15-Dec · no CA figure yet' in h, "Needs you now: Dr Manoj Agarwal: pay ₹\u00a01,25,000 by 15-Mar; Manoj Kumar Agarwal HUF: 15-Dec instalment overdue" in h))
        # W17 last year's carried instalment
        cc = sqlite3.connect(db)
        cc.execute("INSERT INTO tax_inst (key, person, ty, n, ca_amount_p) VALUES ('bhawna:2025:4','bhawna',2025,4,5000000)")
        cc.execute("UPDATE setting SET value='2026-03-01' WHERE key='tax.since'")
        cc.commit(); cc.close()
        sc, h = page(); st = state()
        check("W17 last year's 15-Mar-2026 instalment with a CA figure and no payment stays in view: a red line under Dr Bhawna's name with its figure, the row buttons act on it",
              '<i class="bad">15-Mar (2025-26): overdue · CA’s figure ₹&nbsp;50,000</i>' in h and 'toggle(\'caf_bhawna:2025:4\')' in h and 'id="pdf_bhawna:2025:4"' in h
              and [p for p in st["people"] if p["code"] == "bhawna"][0]["cur"]["key"] == "bhawna:2025:4", ([p for p in st["people"] if p["code"] == "bhawna"][0]["cur"]["key"]))
        # W18 the daily run, dry, unchanged shape
        cc = sqlite3.connect(db); cc.row_factory = sqlite3.Row
        out = IT.daily(con=cc, today=dt.date(2026, 12, 26), dry=True, door=None)
        cc.close()
        check("W18 the 10:00 run (dry) still runs on this database and answers its shape: accountants, the CA, him; no error", out.get("error") is None and set(out) >= {"acct", "ca", "owner"}, out)
        # W19 the doors' code equal to S1610's
        if old:
            O = load(old, "income_tax_old")
            changed = {"files_view", "view", "_s1686_screen", "render", "page", "_shell", "_deny_html"}
            same, diff = [], []
            for name in dir(O):
                fo = getattr(O, name)
                if callable(fo) and getattr(fo, "__module__", "") == "income_tax_old" and hasattr(fo, "__code__") and name not in changed:
                    fn = getattr(IT, name, None)
                    (same if fn is not None and norm(fn.__code__) == norm(fo.__code__) else diff).append(name)
            check("W19 every function of S1610's file but files_view, view and the page's own has the same code in the new file (the doors and the daily run untouched): %d equal" % len(same), len(same) >= 45 and not diff, diff)
        else:
            check("W19 (skipped: no old file given)", True)
        # W20 the two buttons' dialogs read the same doors; no confirm() anywhere (D1374); two taps on undo
        check("W20 the page's script: no confirm()/alert()/prompt(); undo links are two-tap; the three dialogs post to api/ca, api/paid, api/month, api/itr, api/contact, api/upload, api/zip",
              not re.search(r"\b(confirm|alert|prompt)\(", h) and "tap again" in h and all(("'/api/%s'" % x) in h for x in ("ca", "paid", "month", "itr", "contact", "upload", "zip")) and "'/api/files?person='" in h, re.findall(r"\b(confirm|alert|prompt)\(", h))
        # W21 live shape
        if livedb:
            ldb = os.path.join(scr, "live.db"); shutil.copy(livedb, ldb)
            os.environ["FINANCE_DB"] = ldb
            app2 = Flask("live")

            def dbg2():
                if "db" not in g:
                    g.db = sqlite3.connect(ldb, timeout=30); g.db.row_factory = sqlite3.Row
                return g.db

            @app2.teardown_appcontext
            def _c2(_e):
                c_ = g.pop("db", None)
                if c_:
                    c_.close()
            IT.init(app2, dbg2, require, None, unit="packs"); app2.testing = True
            c2 = app2.test_client()
            r = c2.get(B); h2 = r.data.decode("utf-8"); s2 = c2.get(B + "/api/state").get_json() or {}
            check("W21 LIVE-SHAPE on a copy of finance.db: the page 200 with the seven sections, api/state ok, no 10-digit run, no Traceback, the three persons' rows, the months of this tax year",
                  r.status_code == 200 and all(s in h2 for s in SECT) and s2.get("ok") and not re.search(r"\d{10}", h2) and "Traceback" not in h2 and h2.count('<td class="p">') == 3
                  and len(re.findall(r'class="m[ "]', h2)) == 12, (r.status_code, [s for s in SECT if s not in h2], re.findall(r"\d{10}", h2)[:1]))
        else:
            check("W21 (skipped: no database copy given)", True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None, sys.argv[3] if len(sys.argv) > 3 else None))
