#!/usr/bin/env python3
"""walk_s1319.py -- kit S1319_TAX_PAID_GUARD (the parent, S697, 14-Dec-2026). usage: walk_s1319.py <dir> <S1280 kit dir> <door.py>
<dir> holds income_tax.py as it would be after the kit. Part 1: S1280's own walk on a scratch copy (every S1280 behaviour unchanged,
24/24). Part 2: the page on a made-up finance.db with a made-up login gate, the clock pinned to 14-Dec-2026 08:00 IST: the Save
button passes itself; 15-Dec (open) saves on one press; 15-Mar (not open) is refused on the first press with again=true and its
words, and saves only with again=1; every paid cell of the strip carries 'undo'; the undo door still works; the script carries the
Saving / Saved / stripUndo pieces; VERSION S1319. No clinic data, no network. The control: today's income_tax.py (S1294's TO) must
go RED on part 2. Prints PASS/FAIL lines and 'RESULT S1319 k/N'."""
import os, shutil, sqlite3, subprocess, sys, tempfile
RES = []
def check(name, cond, why=""):
    RES.append(bool(cond)); print("%s %s %s" % ("PASS" if cond else "FAIL", name, ("-- " + str(why)[:220]) if not cond else ""))
def main(d, kit1280, door):
    src = os.path.join(d, "income_tax.py")
    scr = tempfile.mkdtemp(prefix="s1319walk_")
    try:
        w = os.path.join(scr, "w1280"); os.makedirs(w)
        shutil.copy(src, os.path.join(w, "income_tax.py"))
        open(os.path.join(w, "finance_app.py"), "w").write("# stand-in\n# S1280_INCOME_TAX begin\nimport income_tax\n# S1280_INCOME_TAX end\n")
        p = subprocess.run([sys.executable, os.path.join(kit1280, "walk_s1280.py"), w, door], capture_output=True, text=True, timeout=170)
        last = [l for l in p.stdout.splitlines() if l.startswith("RESULT S1280")]
        check("G01 S1280's own walk on this income_tax.py: 24/24", last == ["RESULT S1280 24/24"],
              (last, [l for l in p.stdout.splitlines() if l.startswith("FAIL")][:3], p.stderr[-200:]))
        db = os.path.join(scr, "f.db"); con = sqlite3.connect(db)
        con.executescript("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT NOT NULL, note TEXT);"
                          "CREATE TABLE purchase_audit (id INTEGER PRIMARY KEY, at TEXT, who TEXT, action TEXT, ref TEXT, detail TEXT);"
                          "INSERT INTO setting (key, value) VALUES ('tax.since', '2026-12-13');")
        con.commit(); con.close()
        m = os.path.join(scr, "mod"); os.makedirs(m); shutil.copy(src, os.path.join(m, "income_tax.py"))
        if door and os.path.isfile(door): shutil.copy(door, os.path.join(m, "reception_phone_queue.py"))
        os.environ.update({"TAX_NOW": "2026-12-14T08:00:00", "TAX_FILES": os.path.join(scr, "files"), "FINANCE_DB": db})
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
        acc = list(IT.ACCOUNT_NAME)[0]
        r = c.get(B); h = r.get_data(as_text=True)
        check("G02 the page answers 200", r.status_code == 200, r.status_code)
        check("G03 'Save as paid' passes itself (paidSave(key,this)) on every unpaid card", h.count("',this)\">Save as paid</button>") == 3,
              h.count("',this)\">Save as paid"))
        def paid(key, again=False):
            data = {"key": key, "account": acc, "date": "2026-12-14", "amount": "1000"}
            if again: data["again"] = "1"
            return c.post(B + "/api/paid", data=data, content_type="multipart/form-data").get_json() or {}
        def is_paid(key):
            cc = sqlite3.connect(db); r = cc.execute("SELECT paid_date FROM tax_inst WHERE key=?", (key,)).fetchone(); cc.close()
            return bool(r and r[0])
        j = paid("huf:2026:3")
        check("G04 15-Dec (open) saves on one press", j.get("ok") is True and is_paid("huf:2026:3"), j)
        j = paid("huf:2026:4")
        check("G05 15-Mar (not open) is refused on the first press: again=true, names the instalment and its opening, NOT saved",
              j.get("ok") is False and j.get("again") is True and "15-Mar" in str(j.get("message")) and not is_paid("huf:2026:4"), (j, is_paid("huf:2026:4")))
        j = paid("huf:2026:4", again=True)
        check("G06 ... and saves on the second, deliberate press (again=1)", j.get("ok") is True and is_paid("huf:2026:4"), j)
        h = c.get(B).get_data(as_text=True)
        check("G07 each paid cell of the strip carries 'undo' (the two HUF instalments)",
              h.count("return stripUndo(this,'huf:2026:3')") == 1 and h.count("return stripUndo(this,'huf:2026:4')") == 1,
              (h.count("stripUndo(this,'huf:2026:3')"), h.count("stripUndo(this,'huf:2026:4')")))
        j = c.post(B + "/api/paid", json={"key": "huf:2026:4", "undo": "1"}).get_json() or {}
        check("G08 the undo door still works (15-Mar undone, 15-Dec kept)", j.get("ok") is True and not is_paid("huf:2026:4") and is_paid("huf:2026:3"), j)
        js = IT.JS
        check("G09 the script: Saving… / Saved ✓ / a second press remembered / stripUndo with two taps, no confirm()",
              "Saving…" in js and "Saved ✓ — this instalment is marked paid." in js and "f.dataset.again='1'" in js
              and "tap again to undo" in js and "confirm(" not in js, "")
        check("G10 VERSION S1319", getattr(IT, "VERSION", "") == "S1319", getattr(IT, "VERSION", ""))
    finally:
        shutil.rmtree(scr, ignore_errors=True)
if __name__ == "__main__":
    if len(sys.argv) != 4: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], sys.argv[3])
    print("RESULT S1319 %d/%d" % (sum(RES), len(RES)))
