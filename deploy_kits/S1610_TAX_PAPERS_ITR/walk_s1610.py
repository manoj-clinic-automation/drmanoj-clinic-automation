#!/usr/bin/env python3
"""walk_s1610.py -- kit S1610_TAX_PAPERS_ITR (the parent, S767, 25-Dec-2026). usage: walk_s1610.py <dir> <S1280 kit dir> <S1319 kit dir> <door.py>
<dir> holds income_tax.py as it would be after the kit. Part 1: S1319's own walk (which runs S1280's 24) on a scratch copy -- every
earlier behaviour kept; only its version check differs (9/10, G10 the version name). Part 2, on a made-up finance.db, made-up papers
and a made-up login gate, the clock pinned: the CA's zip filed by person / year / kind exactly as the real zips' folder and file
names say (the names copied, the bytes made up); sent again it files nothing; a bad zip, a non-zip, a stray file, a path with ../
are handled; older years get rows; the returns card (the acknowledgement kept = filed; Mark filed; take back; a future date
refused); the ITR nudges by the calendar (CA 1-Jul, 1-Aug, 15-Aug, daily from 25-Aug and after the due to 31-Dec; him daily from
25-Aug; nothing before FY 2026-27, nothing once filed) beside the advance-tax nudges of the same day. No clinic data, no network.
The control: today's income_tax.py (S1319's) must go RED on part 2. Prints PASS/FAIL lines and 'RESULT S1610 k/N'."""
import datetime as dt, io, os, shutil, sqlite3, subprocess, sys, tempfile, zipfile
RES = []
def check(name, cond, why=""):
    RES.append(bool(cond)); print("%s %s %s" % ("PASS" if cond else "FAIL", name, ("-- " + str(why)[:240]) if not cond else ""))

NAMES = """BHAWNA AGARWAL/FY 23-24 MEANS AY 24-25/BHAWNA AGARWAL 26AS AY 24-25.pdf
BHAWNA AGARWAL/FY 23-24 MEANS AY 24-25/BHAWNA AGARWAL ADV TAX 100000 AY 24-25.pdf
BHAWNA AGARWAL/FY 23-24 MEANS AY 24-25/BHAWNA AGARWAL ADV TAX 50000 AY 24-25 1.pdf
BHAWNA AGARWAL/FY 23-24 MEANS AY 24-25/BHAWNA AGARWAL AIS AY 24-25.pdf
BHAWNA AGARWAL/FY 23-24 MEANS AY 24-25/BHAWNA AGARWAL ITR ACK AY 24-25.pdf
BHAWNA AGARWAL/FY 24-25 MEANS AY 25-26/BHAWNA AGARWAL COMP AY 25-26.pdf
BHAWNA AGARWAL/FY 24-25 MEANS AY 25-26/BHAWNA AGARWAL ITR FULL PDF AY 25-26.pdf
BHAWNA AGARWAL/FY 25-26 MEANS AY 26-27/BHAWNA AGARWAK ITR ACK AY 26-27.pdf
BHAWNA AGARWAL/FY 26-27 MEANS TY 26-27/BHAWNA AGARWAL ADV TAX 150000 FY 26-27.pdf
MANOJ AGARWAL HUF/FY 23-24 MEANS AY 24-25/MANOJ AGARWAL HUF SAT 11000 AY 24-25.pdf
MANOJ AGARWAL HUF/FY 25-26 MEANS AY 26-27/MANOJ AGARWAL HUF COMP AY 26-27.pdf
MANOJ AGARWAL HUF/FY 25-26 MEANS AY 26-27/MANOJ AGARWAL HUF ITR ACK AY 26-27.pdf
MANOJ AGARWAL HUF/FY 26-27 MEANS TY 26-27/MANOJ AGARWAL HUF ADV TAX 120000 TY 26-27.pdf
MANOJ AGARWAL/DR MANOJ AGARWAL/FY 23-24 MEANS AY 25-26/MANOJ AGARWAL SAT AY 24-25.pdf
MANOJ AGARWAL/DR MANOJ AGARWAL/FY 24-25 MENAS AY 25-26/MANOJ AGARWAL COMPUTATION AY 25-26.pdf
MANOJ AGARWAL/DR MANOJ AGARWAL/FY 24-25 MENAS AY 25-26/MANOJ AGARWAL ITR full PDF AY 25-26.pdf
MANOJ AGARWAL/DR MANOJ AGARWAL/FY 25-26 MEANS AY 26-27/MANOJ AGARWAL ITR ACK AY 26-27.pdf
MANOJ AGARWAL/DR MANOJ AGARWAL/FY 26-27 MEANS TY 26-27/MANOJ AGARWAL ADV TAX 250000 FY 2026-27.pdf""".splitlines()
WANT = [("bhawna", "2023-24", "26as"), ("bhawna", "2023-24", "advance"), ("bhawna", "2023-24", "advance"), ("bhawna", "2023-24", "26as"),
        ("bhawna", "2023-24", "itr"), ("bhawna", "2024-25", "computation"), ("bhawna", "2024-25", "itr"), ("bhawna", "2025-26", "itr"),
        ("bhawna", "2026-27", "advance"), ("huf", "2023-24", "selfassess"), ("huf", "2025-26", "computation"), ("huf", "2025-26", "itr"),
        ("huf", "2026-27", "advance"), ("manoj", "2023-24", "selfassess"), ("manoj", "2024-25", "computation"), ("manoj", "2024-25", "itr"),
        ("manoj", "2025-26", "itr"), ("manoj", "2026-27", "advance")]

def mkzip(names, extra=()):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        dirs = []
        for n in names:
            dd = n.rsplit("/", 1)[0] + "/"
            if dd not in dirs:
                dirs.append(dd); z.writestr(dd, b"")
            z.writestr(n, b"%PDF-1.4 made up " + n.encode())
        for n, data in extra:
            z.writestr(n, data)
    return b.getvalue()

def main(d, k1280, k1319, door):
    src = os.path.join(d, "income_tax.py")
    scr = tempfile.mkdtemp(prefix="s1610walk_")
    try:
        p = subprocess.run([sys.executable, os.path.join(k1319, "walk_s1319.py"), d, k1280, door], capture_output=True, text=True, timeout=175)
        last = [l for l in p.stdout.splitlines() if l.startswith("RESULT S1319")]
        fails = [l for l in p.stdout.splitlines() if l.startswith("FAIL")]
        check("A01 S1319's own walk (S1280's 24 inside it) on this file: 9/10, the one red its version name",
              last == ["RESULT S1319 9/10"] and len(fails) == 1 and fails[0].startswith("FAIL G10 VERSION S1319"), (last, fails, p.stderr[-200:]))
        db = os.path.join(scr, "f.db"); con = sqlite3.connect(db)
        num = "9" + "8" * 9
        con.executescript("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT NOT NULL, note TEXT);"
                          "CREATE TABLE purchase_audit (id INTEGER PRIMARY KEY, at TEXT, who TEXT, action TEXT, ref TEXT, detail TEXT);"
                          "INSERT INTO setting (key, value) VALUES ('tax.since', '2026-12-13');")
        con.execute("INSERT INTO setting (key, value) VALUES ('tax.ca_wa', ?)", (num,))
        con.commit(); con.close()
        m = os.path.join(scr, "mod"); os.makedirs(m); shutil.copy(src, os.path.join(m, "income_tax.py"))
        files = os.path.join(scr, "files")
        os.environ.update({"TAX_NOW": "2026-12-25T09:00:00", "TAX_FILES": files, "FINANCE_DB": db})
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
            if c: c.close()
        def require(*roles, unit="packs"):
            return dict(user="manoj", role="doctor", roles=["checker"]), None
        IT.init(app, dbg, require, None, unit="packs"); app.testing = True
        c = app.test_client(); B = "/finance/packs/tax"
        def q(sql, *a):
            cc = sqlite3.connect(db); cc.row_factory = sqlite3.Row; r = cc.execute(sql, a).fetchall(); cc.close(); return r
        check("A02 VERSION S1610", getattr(IT, "VERSION", "") == "S1610", getattr(IT, "VERSION", ""))
        # the zip
        zb = mkzip(NAMES, extra=[("MANOJ AGARWAL/notes.txt", b"x"), ("MANOJ AGARWAL/FY 25-26/../../../escape ITR ACK AY 26-27.pdf", b"%PDF x"),
                                 ("__MACOSX/._a.pdf", b"x"), ("BHAWNA AGARWAL/FY 25-26 MEANS AY 26-27/setup.exe", b"MZ")])
        r = c.post(B + "/api/zip", data={"file": (io.BytesIO(zb), "BHAWNA AGARWAL.zip")}, content_type="multipart/form-data")
        j = r.get_json() or {}
        got = sorted((x["person"], x["fy"], x["kind"]) for x in q("SELECT person, fy, kind FROM tax_file"))
        want = sorted(WANT + [("manoj", "2025-26", "itr")])
        check("A03 the zip answers ok: 19 filed (the real names' 18 + the ../ one), 3 not filed with why", r.status_code == 200 and j.get("filed") == 19
              and len(j.get("skipped", [])) == 3 and all(s.get("why") for s in j["skipped"]), j)
        check("A04 each paper in its person / year / kind (FY from the folder; 'MEANS AY 25-26' and 'MENAS' typos; TY; FY 2026-27; AGARWAK)",
              got == want, [x for x in got if x not in want][:4] + ["missing"] + [x for x in want if x not in got][:4])
        paths = [x["path"] for x in q("SELECT path FROM tax_file")]
        check("A05 every file inside the tax files folder (the ../ name kept inside), each readable", all(os.path.abspath(pp).startswith(os.path.abspath(files) + os.sep)
              and os.path.isfile(pp) for pp in paths), [pp for pp in paths if not os.path.abspath(pp).startswith(os.path.abspath(files))][:2])
        r2 = c.post(B + "/api/zip", data={"file": (io.BytesIO(zb), "again.zip")}, content_type="multipart/form-data").get_json() or {}
        check("A06 the same zip again files nothing: 19 already kept", r2.get("ok") and r2.get("filed") == 0 and r2.get("already") == 19 and len(q("SELECT id FROM tax_file")) == 19, r2)
        rb = c.post(B + "/api/zip", data={"file": (io.BytesIO(b"not a zip"), "x.zip")}, content_type="multipart/form-data")
        rn = c.post(B + "/api/zip", data={"file": (io.BytesIO(zb), "x.pdf")}, content_type="multipart/form-data")
        r0 = c.post(B + "/api/zip", data={}, content_type="multipart/form-data")
        check("A07 a broken zip, a non-zip name and no file are refused, with words", rb.status_code == 400 and (rb.get_json() or {}).get("error") == "bad_zip"
              and rn.status_code == 400 and r0.status_code == 400, (rb.status_code, rn.status_code, r0.status_code))
        fl = c.get(B + "/api/files?person=manoj&fy=2024-25&kind=itr").get_json() or {}
        op = c.get(B + "/file/%d" % fl["files"][0]["id"]) if fl.get("files") else None
        check("A08 a filed paper is listed in its cell and opens", fl.get("ok") and len(fl["files"]) == 1 and op is not None and op.status_code == 200 and op.data.startswith(b"%PDF"), fl)
        st = c.get(B + "/api/state").get_json()
        fys = st["files"]["fys"]
        check("A09 the table carries the older years that hold papers (2023-24, 2024-25) after the two current ones", fys[:2] == ["2026-27", "2025-26"] and set(fys[2:]) == {"2024-25", "2023-24"}, fys)
        # the returns
        rv = st["returns"]
        byp = {p["code"]: p for p in rv["people"]}
        check("A10 the returns card: FY 2025-26, ITR-3, due 31-Aug-2026; all three filed by the acknowledgement kept", rv["fy"] == "2025-26" and rv["form"] == "ITR-3"
              and rv["due"] == "2026-08-31" and all(byp[k]["filed"] and byp[k]["how"] == "file" for k in byp) and rv["nudged"] is False, rv)
        h = c.get(B).get_data(as_text=True)
        check("A11 the page: the zip form, the returns card, the nudges' words; 'due 31 July' gone",
              'id="zip_form"' in h and "Add the CA’s zip" in h and "Returns — FY 2025-26" in h and "ITR-3, no audit: due 31 August" in h
              and "ITR due 31 July" not in h and "Filed: the acknowledgement is kept" in h, "")
        js = IT.JS
        check("A12 the script: zipUp, itrMark, itrUndo with two taps, no confirm()", "function zipUp(" in js and "function itrMark(" in js
              and "tap again to take back" in js and "confirm(" not in js, "")
        # mark filed / take back, on a year with no acknowledgement
        os.environ["TAX_NOW"] = "2027-09-02T09:00:00"
        rf = c.post(B + "/api/itr", json={"person": "huf", "fy": "2026-27", "date": "2027-09-05"}).get_json() or {}
        ro = c.post(B + "/api/itr", json={"person": "huf", "fy": "2026-27", "date": "2027-08-28"}).get_json() or {}
        st2 = c.get(B + "/api/state").get_json()["returns"]
        b2 = {p["code"]: p for p in st2["people"]}
        check("A13 in Sep-2027 the card is FY 2026-27: a future date refused; Mark filed saves; the others read NOT FILED (was due 31-Aug-2027)",
              rf.get("error") == "future" and ro.get("ok") and st2["fy"] == "2026-27" and b2["huf"]["filed"] and b2["huf"]["how"] == "mark"
              and not b2["manoj"]["filed"] and "NOT FILED" in b2["manoj"]["words"] and b2["manoj"]["tone"] == "red", (rf, ro, st2))
        ru = c.post(B + "/api/itr", json={"person": "huf", "fy": "2026-27", "undo": "1"}).get_json() or {}
        check("A14 the mark taken back", ru.get("ok") and not q("SELECT key FROM tax_itr WHERE key='huf:2026-27'"), ru)
        bad = c.post(B + "/api/itr", json={"person": "x", "fy": "2026-27", "date": "2027-08-01"})
        check("A15 a bad person is refused", bad.status_code == 400, bad.status_code)
        # the nudges
        con = sqlite3.connect(db); con.row_factory = sqlite3.Row
        sent = []
        class Door:
            def queue(self, **kw):
                sent.append((kw.get("now"), kw.get("text"))); return dict(ok=True, id=len(sent))
        calls = []
        nt = lambda t, b: calls.append((t, b)) or "ntfy sent (walk)"      # noqa: E731
        def run(day):
            n0, c0 = len(sent), len(calls)
            IT.daily(con, dt.date.fromisoformat(day), door=Door(), ntfy=nt)
            itr_ca = [t for _n, t in sent[n0:] if "returns for FY" in t]
            itr_me = [t for t, _b in calls[c0:] if t.startswith("Income tax returns")]
            return len(itr_ca), len(itr_me), sent[n0:], calls[c0:]
        con.execute("DELETE FROM tax_nudge"); con.commit()
        a = run("2026-08-25")
        check("A16 nothing for FY 2025-26 (before the first nudged year), even on 25-Aug-2026", a[0] == 0 and a[1] == 0, a[:2])
        res = {d_: run(d_)[:2] for d_ in ("2027-06-30", "2027-07-01", "2027-07-02", "2027-08-01", "2027-08-10", "2027-08-15", "2027-08-24",
                                          "2027-08-25", "2027-08-31", "2027-09-05", "2027-12-31", "2028-01-01")}
        want_r = {"2027-06-30": (0, 0), "2027-07-01": (1, 0), "2027-07-02": (0, 0), "2027-08-01": (1, 0), "2027-08-10": (0, 0), "2027-08-15": (1, 0),
                  "2027-08-24": (0, 0), "2027-08-25": (1, 1), "2027-08-31": (1, 1), "2027-09-05": (1, 1), "2027-12-31": (1, 1), "2028-01-01": (0, 0)}
        check("A17 the calendar for FY 2026-27: CA 1-Jul, 1-Aug, 15-Aug, daily from 25-Aug and after the due to 31-Dec; him from 25-Aug", res == want_r,
              {k: (res[k], want_r[k]) for k in res if res[k] != want_r[k]})
        again = run("2027-08-31")
        check("A18 once a day: a second run the same day sends nothing more", again[:2] == (0, 0), again[:2])
        late_txt = [t for _n, t in run("2027-09-06")[2] if "returns for FY" in t]
        check("A19 the CA's words: the year, ITR-3, 'were due on 31-Aug-2027' when late, the three names", late_txt and "FY 2026-27 (ITR-3) were due on 31-Aug-2027" in late_txt[0]
              and all(n in late_txt[0] for n in ("Dr Manoj Agarwal", "Manoj Kumar Agarwal HUF", "Dr Bhawna Agarwal")), late_txt)
        for code in ("manoj", "bhawna"):
            con.execute("INSERT INTO tax_itr (key, person, fy, filed_date) VALUES (?,?,?,?)", ("%s:2026-27" % code, code, "2026-27", "2027-08-20"))
        con.commit()
        one = [t for _n, t in run("2027-09-07")[2] if "returns for FY" in t]
        check("A20 two filed: the next message names only the HUF", one and "Manoj Kumar Agarwal HUF" in one[0] and "Dr Bhawna Agarwal" not in one[0], one)
        con.execute("INSERT INTO tax_itr (key, person, fy, filed_date) VALUES ('huf:2026-27','huf','2026-27','2027-09-07')"); con.commit()
        z = run("2027-09-08")
        check("A21 all three filed: the returns' nudges stop", z[:2] == (0, 0), z[:2])
        # beside the advance tax of the same day: 7-Sep-2027 is a due-month day for the CA and an ITR day
        con.execute("DELETE FROM tax_itr WHERE fy='2026-27'"); con.execute("DELETE FROM tax_nudge"); con.commit()
        _a, _b, s7, _c7 = run("2027-09-07")
        adv = [t for _n, t in s7 if "advance tax is due" in t]; itr = [t for _n, t in s7 if "returns for FY" in t]
        check("A22 the same day the CA gets both: the advance-tax message (Sep instalment) and the returns' message", len(adv) == 1 and len(itr) == 1, [t[:60] for _n, t in s7])
        con.close()
    finally:
        shutil.rmtree(scr, ignore_errors=True)

if __name__ == "__main__":
    if len(sys.argv) != 5: sys.exit(__doc__)
    try:
        main(*sys.argv[1:])
    except Exception as ex:                                            # noqa: BLE001
        import traceback; traceback.print_exc(limit=3)
        check("A99 the walk ran to its end", False, type(ex).__name__)
    print("RESULT S1610 %d/%d" % (sum(RES), len(RES)))
