#!/usr/bin/env python3
"""walk_s1294.py -- kit S1294_TAX_EPAY_LINK (the parent, S695, 13-Dec-2026). usage: walk_s1294.py <dir> <S1280 kit dir> <door.py>
<dir> holds income_tax.py as it would be after the kit. Part 1: S1280's own walk (walk_s1280.py) on a scratch copy of it, with a
stand-in finance_app.py carrying the S1280 mount block (finance_app.py is not touched by this kit) -- every S1280 behaviour unchanged,
24/24. Part 2: the page on a made-up finance.db with a made-up login gate: the header carries both buttons, each of the three
cards carries 'Pay' and 'e-Pay Tax', the state door carries epay_url, the old link everywhere it was. No clinic data, no network.
The control: today's income_tax.py (S1280's TO) must go RED on part 2. Prints PASS/FAIL lines and 'RESULT S1294 k/N'."""
import os, re, shutil, sqlite3, subprocess, sys, tempfile
EPAY = "https://eportal.incometax.gov.in/iec/foservices/#/tin/pre-login/e-pay-tax-prelogin/user-details"
OLD = "https://www.incometax.gov.in/iec/foportal/"
RES = []
def check(name, cond, why=""):
    RES.append(bool(cond)); print("%s %s %s" % ("PASS" if cond else "FAIL", name, ("-- " + str(why)[:220]) if not cond else ""))
def main(d, kit1280, door):
    src = os.path.join(d, "income_tax.py")
    scr = tempfile.mkdtemp(prefix="s1294walk_")
    try:
        w = os.path.join(scr, "w1280"); os.makedirs(w)
        shutil.copy(src, os.path.join(w, "income_tax.py"))
        open(os.path.join(w, "finance_app.py"), "w").write("# stand-in\n# S1280_INCOME_TAX begin\nimport income_tax\n# S1280_INCOME_TAX end\n")
        p = subprocess.run([sys.executable, os.path.join(kit1280, "walk_s1280.py"), w, door], capture_output=True, text=True, timeout=170)
        last = [l for l in p.stdout.splitlines() if l.startswith("RESULT S1280")]
        check("V01 S1280's own walk on this income_tax.py: 24/24 (every S1280 behaviour unchanged)", last == ["RESULT S1280 24/24"],
              (last, [l for l in p.stdout.splitlines() if l.startswith("FAIL")][:3], p.stderr[-200:]))
        db = os.path.join(scr, "f.db"); con = sqlite3.connect(db)
        con.executescript("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT NOT NULL, note TEXT);"
                          "CREATE TABLE purchase_audit (id INTEGER PRIMARY KEY, at TEXT, who TEXT, action TEXT, ref TEXT, detail TEXT);"
                          "INSERT INTO setting (key, value) VALUES ('tax.since', '2026-12-13');")
        con.commit(); con.close()
        m = os.path.join(scr, "mod"); os.makedirs(m); shutil.copy(src, os.path.join(m, "income_tax.py"))
        if door and os.path.isfile(door): shutil.copy(door, os.path.join(m, "reception_phone_queue.py"))
        os.environ.update({"TAX_NOW": "2026-12-13T10:05:00", "TAX_FILES": os.path.join(scr, "files"), "FINANCE_DB": db})
        sys.path.insert(0, m)
        from flask import Flask, g, jsonify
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
        r = c.get(B); h = r.get_data(as_text=True)
        head = h[h.find('<header class="top">'):h.find("</header>")]
        check("V02 the page answers 200", r.status_code == 200, r.status_code)
        check("V03 the header: 'Pay on the Income Tax site' (the old link) AND 'e-Pay Tax (without login)' (his link), each opening a new tab",
              ('href="%s" target="_blank" rel="noopener">Pay on the Income Tax site' % OLD) in head
              and ('href="%s" target="_blank" rel="noopener">e-Pay Tax (without login) ↗' % EPAY) in head, head[-400:])
        check("V04 each of the three persons' cards: 'Pay ↗' and 'e-Pay Tax ↗' (three each)",
              h.count('rel="noopener">Pay ↗</a>') == 3 and h.count('rel="noopener">e-Pay Tax ↗</a>') == 3,
              (h.count('rel="noopener">Pay ↗</a>'), h.count('rel="noopener">e-Pay Tax ↗</a>')))
        check("V05 his link appears exactly 4 times, the old one still 4 times (nothing taken away)",
              h.count('href="%s"' % EPAY) == 4 and h.count('href="%s"' % OLD) == 4, (h.count(EPAY), h.count(OLD)))
        s = c.get(B + "/api/state").get_json() or {}
        check("V06 the state door: epay_url = his link, pay_url unchanged", s.get("epay_url") == EPAY and s.get("pay_url") == OLD,
              (s.get("epay_url"), s.get("pay_url")))
        check("V07 VERSION S1294", getattr(IT, "VERSION", "") == "S1294", getattr(IT, "VERSION", ""))
    finally:
        shutil.rmtree(scr, ignore_errors=True)
if __name__ == "__main__":
    if len(sys.argv) != 4: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], sys.argv[3])
    print("RESULT S1294 %d/%d" % (sum(RES), len(RES)))
