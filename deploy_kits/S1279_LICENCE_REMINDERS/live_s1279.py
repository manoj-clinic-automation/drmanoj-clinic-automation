#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1279.py -- S1279_LICENCE_REMINDERS on the LIVE SHAPE: the live app folder with the kit's licences.py, on a COPY of the live
assets.db (removed after). Prints what the data step would do, runs it on the COPY, draws the five licences' pages, works out
today's 08:42 mail and who gets a vendor WhatsApp and when (a stub queue: nothing is ever sent).
No patient detail. The last line starts 'LIVE: ' (or 'LIVE FAILED: ').
    python3 -B live_s1265.py --live <app> --shared <shared> --files <the kit's licences.py folder> --db <assets.db> [--fin <finance.db>] [--any]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
ONE = ("licences.py", "licence_wa.py")


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SRC = opt("--live", "/root/assetapp"), opt("--files"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1279live_")
    try:
        os.chmod(work, 0o700)
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in ONE:
            shutil.copy(os.path.join(FILES, f), os.path.join(app, f))
        SHARED = opt("--shared")
        if SHARED:
            shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
        open(os.path.join(work, "rpq_never.py"), "w").write("def queue(*a, **k):\n    raise SystemExit('LIVE FAILED: the live shape tried to send')\n")
        for d in ("uploads", "key", "fin"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        s = sqlite3.connect("file:%s?mode=ro" % SRC, uri=True, timeout=30)
        d = sqlite3.connect(os.path.join(work, "assets.db"))
        s.backup(d)
        d.close()
        s.close()
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared" if SHARED else "noshared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "renewals_state.json"),
                   READER_WATCH_STATE=os.path.join(work, "rw_state.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"), RECEPTION_PHONE_QUEUE=os.path.join(work, "rpq_never.py"),
                   FINANCE_DB_FOR_STOCK=opt("--fin", "/root/finance/finance.db"), FINANCE_DB_FOR_SCANS=opt("--fin", "/root/finance/finance.db"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        if r.returncode != 0 and "LIVE FAILED" not in r.stdout:
            print("LIVE FAILED: " + (r.stderr.strip().splitlines() or ["(no message)"])[-1][:200])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
ANY = "--any" in ARGS
import asset_register as ar                                          # noqa: E402
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=30)
db.row_factory = sqlite3.Row


def fail(m):
    print("LIVE FAILED: " + m)
    sys.exit(1)


import datetime                                                      # noqa: E402
LI = sys.modules.get("licences")
if not (LI and LI.MOUNTED and getattr(LI, "S1273_MOUNTED", False) and getattr(LI, "S1279_MOUNTED", False)):
    fail("licences / the S1273 or S1279 block not mounted on the live shape")
RN = LI.RN
if RN.due_list is not LI.s1279_due_list:
    fail("the 08:42 mail's due_list is not the S1279 one")
notes = []
dry = LI.heal_s1279(db, dry=True, notes=notes)
for ln in dry + notes:
    print("  data (on the copy) " + ln)
if (notes or len(dry) != 6) and not ANY:
    fail("the data step on the live database: %d lines, notes: %s" % (len(dry), "; ".join(notes) or "none"))
done = LI.heal_s1279(db)
if done != dry or LI.heal_s1279(db) != []:
    fail("the data step on the copy: did %d lines, said %d; a second run not empty" % (len(done), len(dry)))
today = RN.today()
items, _ = RN.due_list(db, today)
old, _ = LI.OLD["s1279_due_list"](db, today)
if [(i["id"], i["days"]) for i in items] != [(i["id"], i["days"]) for i in old]:
    fail("today's mail rows differ from the renewals list's own")
print("  mail today: %d rows due, %d in today's mail (the renewals list's own: %d)" % (len(items), sum(1 for i in items if i["nag_today"]), sum(1 for i in old if i["nag_today"])))
wd = LI.wa_due(db, today)
print("  vendor WhatsApp due today: %d" % len(wd))
for ln in LI.wa_check(os.environ["ASSETS_DB"], on=today):
    print("  wa " + ln)
o = db.execute("SELECT * FROM users WHERE role='owner' AND active=1 ORDER BY id LIMIT 1").fetchone()
if o is None:
    if ANY:
        print("LIVE: no owner login on this made-up copy (rehearsal); the data step %d lines" % len(done))
        sys.exit(0)
    fail("no owner login on the copy")
c = ar.app.test_client()
with c.session_transaction() as ss:
    ss["uid"] = o["id"]
    ss["epoch"] = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
ids = [r[0] for r in db.execute("SELECT item_id FROM lic_plan ORDER BY item_id")]
drawn = 0
for i in ids:
    r = c.get("/licences/%d" % i)
    h = r.get_data(as_text=True)
    if r.status_code != 200 or "id=s1279" not in h:
        fail("licence %d's page: status %s, the reminders box %s" % (i, r.status_code, "drawn" if "id=s1279" in h else "NOT drawn"))
    drawn += 1
r = c.get("/licences")
if r.status_code != 200 or "id=s1265up" not in r.get_data(as_text=True):
    fail("his licences list no longer opens with its box")
print("LIVE: %d licences' pages draw the reminders box; the list opens; today's mail the same rows; the data step %d lines on the copy" % (drawn, len(done)))
