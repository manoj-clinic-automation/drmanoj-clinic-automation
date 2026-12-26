#!/usr/bin/env python3
"""walk_s1667.py -- S1667_RENEWALS_MAIL_NO_WORDS on a made-up root (the real app, a fresh assets.db the app makes itself).
    python3 -B walk_s1667.py --live <the app folder> --files <folder holding renewals_one.py> [--data <data_s1667.py>]
A mail with renewal words is offered; one with none is kept as 'no_words' and never offered (the owner's page, the count, apply refused);
the same mail twice is stored once; the data step sets an old open zero-word mail aside, leaves a worded one and an answered one, is
idempotent, and its undo puts back exactly what it set aside. No live data. Prints 'FAILS <n> of <m>' and 'RESULT GREEN|RED'.
The control (the live renewals_one.py) must go red."""
import os, re, shutil, sqlite3, subprocess, sys, tempfile
A0 = sys.argv[1:]
def opt(k, d=None): return A0[A0.index(k) + 1] if k in A0 else d
LIVE, FILES, DATA = opt("--live", "/root/assetapp"), opt("--files"), opt("--data")
work = tempfile.mkdtemp(prefix="walk_s1667_")
try:
    app = os.path.join(work, "app"); os.makedirs(app)
    for f in os.listdir(LIVE):
        p = os.path.join(LIVE, f)
        if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
            shutil.copy(p, os.path.join(app, f))
    if FILES:
        shutil.copy(os.path.join(FILES, "renewals_one.py"), os.path.join(app, "renewals_one.py"))
    for d in ("uploads", "key", "fin", "shared"):
        os.makedirs(os.path.join(work, d))
    open(os.path.join(work, "key", "k"), "w").write("made-up\n")
    db = os.path.join(work, "assets.db")
    env = dict(os.environ, ASSETS_DB=db, ASSETS_UPLOADS=os.path.join(work, "uploads"), SHARED_LIB_DIR=os.path.join(work, "shared"),
               SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "k"), SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1",
               CLINIC_PORTAL_DIR=os.path.join(work, "no"), FINANCE_LOCAL_URL="http://127.0.0.1:9",
               FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "s.json"), READER_WATCH_STATE=os.path.join(work, "r.json"),
               READER_WATCH_STUB=os.path.join(work, "r.l"), READER_WATCH_ALL_OFF=os.path.join(work, "off"),
               FINANCE_DB_FOR_STOCK=os.path.join(work, "fin", "f.db"), OTHERDOC_ALL_OFF=os.path.join(work, "ALL_OFF"))
    inner = r'''
import os, sys, sqlite3
sys.path[:] = [os.environ["S1667_APP"]] + [p for p in sys.path if p and os.path.abspath(p) != os.path.abspath(".")]
import asset_register as A
from flask import g
R = []
def ok(n, c, x=""):
    R.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ((" -- " + str(x)[:200]) if (x and not c) else ""))
U = {"id": 1, "username": "manoj", "display_name": "Dr Manoj", "role": "owner", "active": 1}
A.current_user = lambda: U
RO = sys.modules.get("renewals_one")
ok("M0 renewals_one mounted", RO is not None)
with A.app.test_request_context():
    g.user = U; d = A.get_db()
    a = RO.intake_mail(d, {"mail_key": "walk-a", "subject": "Your policy renewal is due", "excerpt": "valid till next year", "sender": "walk insurer"})
    b = RO.intake_mail(d, {"mail_key": "walk-b", "subject": "CME weekly digest", "excerpt": "new articles this week", "sender": "walk newsletter"})
    b2 = RO.intake_mail(d, {"mail_key": "walk-b", "subject": "CME weekly digest", "excerpt": "new articles this week", "sender": "walk newsletter"})
    d.commit()
    st = {r["mail_key"]: r["status"] for r in d.execute("SELECT mail_key, status FROM renewal_mail")}
    ok("M1 the mail with renewal words is offered (open)", st.get("walk-a") == "open", st)
    ok("M2 the mail with none is kept as no_words", st.get("walk-b") == "no_words", st)
    ok("M3 the same mail twice is stored once", b2 is None and len(st) == 2, (b2, st))
    try:
        RO.decide_mail(d, b, "ignore", who="walk"); ok("M4 a no_words mail cannot be answered as if offered", False, "accepted")
    except ValueError:
        ok("M4 a no_words mail cannot be answered as if offered", True)
c = A.app.test_client()
html = c.get("/renewals").get_data(as_text=True)
ok("P1 the page offers the worded mail", "Your policy renewal is due" in html, html[:200])
ok("P2 the page does not offer the mail with no renewal words", "CME weekly digest" not in html)
m = __import__("re").search(r"Found in your mail <span class=muted>\((\d+) to look at\)", html)
ok("P3 the card counts 1 to look at", m is not None and m.group(1) == "1", m and m.group(0))
print("FAILS %d of %d" % (R.count(False), len(R)))
'''
    r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-c", inner], env=dict(env, S1667_APP=app), cwd=work, capture_output=True, text=True, timeout=300)
    out = r.stdout
    n_fail = int(re.search(r"FAILS (\d+) of (\d+)", out).group(1)) if "FAILS" in out else 99
    print("\n".join(l for l in out.splitlines() if not l.startswith("FAILS")))
    if r.returncode or "FAILS" not in out:
        print(r.stderr[-1500:])
    R2 = []
    if DATA:
        def okd(n, c, x=""):
            R2.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ((" -- " + str(x)[:200]) if (x and not c) else ""))
        con = sqlite3.connect(db)
        con.execute("INSERT INTO renewal_mail(mail_key, words, status) VALUES('old-none', '', 'open')")
        con.execute("INSERT INTO renewal_mail(mail_key, words, status) VALUES('old-word', 'renew', 'open')")
        con.execute("INSERT INTO renewal_mail(mail_key, words, status, decided_by) VALUES('old-done', '', 'ignored', 'manoj')")
        con.commit()
        def st(): return {r[0]: r[1] for r in con.execute("SELECT mail_key, status FROM renewal_mail")}
        dry = subprocess.run([sys.executable, "-B", DATA, db, "--dry"], capture_output=True, text=True).stdout
        okd("D0 the dry run writes nothing", st()["old-none"] == "open" and "dry" in dry, dry)
        o1 = subprocess.run([sys.executable, "-B", DATA, db], capture_output=True, text=True).stdout
        s = st()
        okd("D1 the old open zero-word mail set aside; the worded one and the answered one untouched",
            s["old-none"] == "no_words" and s["old-word"] == "open" and s["old-done"] == "ignored" and "1 open mail" in o1, (o1, s))
        o2 = subprocess.run([sys.executable, "-B", DATA, db], capture_output=True, text=True).stdout
        okd("D2 again: nothing more", "0 open mail" in o2, o2)
        o3 = subprocess.run([sys.executable, "-B", DATA, db, "--undo"], capture_output=True, text=True).stdout
        s = st()
        okd("D3 the undo puts back exactly what it set aside (not the intake's own no_words)", s["old-none"] == "open" and s.get("walk-b") == "no_words"
            and "1 mail" in o3, (o3, s))
        con.close()
    nf = n_fail + R2.count(False)
    print("FAILS %d of %d" % (nf, len([l for l in out.splitlines() if l.startswith(("PASS", "FAIL")) and not l.startswith("FAILS")]) + len(R2)))
    print("RESULT " + ("GREEN" if nf == 0 else "RED"))
finally:
    shutil.rmtree(work, ignore_errors=True)
