#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1262_app.py -- kit S1262 on the REAL scan app: the live app folder copied into a scratch folder with the given renewals_one.py,
a fresh database the app makes itself, a MADE-UP reception-phone queue (finance.db shape: setting / supplier_msg / purchase_audit) and
the pharmacy chat's real door file. Made-up rows only, no real number. Nothing leaves the process; the scratch is removed.

    python3 -B walk_s1262_app.py --live <app folder> --shared <shared folder> --files <folder holding renewals_one.py> --door <reception_phone_queue.py>
The verdict is the LAST line: 'FAILS <n> WALK <green>/<all>'.
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, DOOR = opt("--live", "/root/assetapp"), os.path.abspath(opt("--files", ".")), os.path.abspath(opt("--door", "/root/finance/reception_phone_queue.py"))
    work = tempfile.mkdtemp(prefix="s1262app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        shutil.copy(os.path.join(FILES, "renewals_one.py"), os.path.join(app, "renewals_one.py"))
        SHARED = opt("--shared")
        if SHARED:
            shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
        for d in ("uploads", "key", "fin"):
            os.makedirs(os.path.join(work, d))
        shutil.copy(DOOR, os.path.join(work, "fin", "reception_phone_queue.py"))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared" if SHARED else "noshared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"), SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1",
                   CLINIC_PORTAL_DIR=os.path.join(work, "noportal"), FINANCE_LOCAL_URL="http://127.0.0.1:9",
                   FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "renewals_state.json"), READER_WATCH_STATE=os.path.join(work, "rw.json"),
                   READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"), READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"),
                   FINANCE_DB_FOR_STOCK=os.path.join(work, "fin", "none0.db"), FINANCE_DB_FOR_SCANS=os.path.join(work, "fin", "none.db"),
                   SPINE_DB_FOR_SCANS=os.path.join(work, "fin", "none2.db"), FINANCE_DB=os.path.join(work, "fin", "finance.db"),
                   RECEPTION_PHONE_QUEUE=os.path.join(work, "fin", "reception_phone_queue.py"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work], env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        if "FAILS " not in r.stdout or os.environ.get("S1262_WALK_DEBUG"):
            print(r.stderr[-3000:])
            print("FAILS 99 WALK 0/0")
        sys.exit(0)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD, WORK = ARGS[ARGS.index("--inner") + 1], ARGS[ARGS.index("--inner") + 2]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import datetime                                                      # noqa: E402
FDB = os.environ["FINANCE_DB"]
F = sqlite3.connect(FDB)
F.executescript("""CREATE TABLE setting(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE supplier_msg(id INTEGER PRIMARY KEY, month TEXT, vendor_norm TEXT, vendor TEXT, kind TEXT, ref INTEGER, to_number TEXT, body TEXT,
  status TEXT, queued_at TEXT, sent_at TEXT, last_error TEXT);
CREATE TABLE purchase_audit(id INTEGER PRIMARY KEY, at TEXT, who TEXT, action TEXT, ref TEXT, detail TEXT);
INSERT INTO setting(key, value) VALUES('supplier_msg.ext_on','1'),('supplier_msg.local_kinds','renewal'),('supplier_msg.local_callers','renewals_one');""")
F.commit(); F.close()
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:300]) if (d and not ok) else ""))


import asset_register as ar                                          # noqa: E402
RO = sys.modules.get("renewals_one")
SW = sys.modules.get("switches")
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('walk_own_s1262','Walk owner','owner','x',1)")
for vk, n, m, l4 in (("scooty", "Scooty", "Honda Aviator", "0001"), ("bike", "Bike", "TVS Star City", "0002"), ("vento", "Vento", "VW Vento", "0003")):
    if not db.execute("SELECT 1 FROM rm_vehicle WHERE vkey=?", (vk,)).fetchone():
        db.execute("INSERT INTO rm_vehicle(vkey, name, model, last4, words, active) VALUES(?,?,?,?,?,1)",
                   (vk, n, m, l4, {"scooty": r"\b(scooty|scooter|aviator)\b", "bike": r"\b(bike|tvs|star city)\b", "vento": r"\bvento\b"}[vk]))
db.execute("INSERT INTO vendors(name, phone) VALUES('Variety Stationers', '0000000000')")      # a made-up number (the door checks the shape only)
db.commit()
D0 = datetime.date(2099, 3, 1)                                       # far in the future
iso = lambda d: d.isoformat()                                        # noqa: E731
RO.TODAY = iso(D0)
sc = RO.add_item(db, "Scooty Insurance", "Vehicle", iso(datetime.date(2099, 4, 1)))           # exactly one month ahead
bk = RO.add_item(db, "Bike Insurance", "Vehicle", iso(D0 + datetime.timedelta(days=5)))      # inside 7 days
vt = RO.add_item(db, "Vento Insurance", "Vehicle", iso(D0 + datetime.timedelta(days=20)))    # a car: never to Namit
db.commit()
NOON = datetime.datetime(2099, 3, 1, 12, 0)


def run(on=None, now=NOON):
    out = []
    if not hasattr(RO, "s1262_run"):
        return ["no --wa in this file"]
    RO.s1262_run(dbp, on=on, now_dt=now, out=out.append)
    return out


def msgs():
    c = sqlite3.connect(FDB)
    try:
        return c.execute("SELECT kind, vendor, to_number, body FROM supplier_msg ORDER BY id").fetchall()
    finally:
        c.close()


card = None
ck("A0 the real app loads; renewals_one carries S1262; its switch described on the Switches card",
   lambda: getattr(RO, "S1262", "") == "S1262" and SW is not None and any(r[0] == "renewal_wa.on" and r[1] == "Insurance WhatsApp to Namit" for r in SW.REGISTRY))
o = run()
ck("W1 switched OFF (as installed): nothing sent", lambda: msgs() == [] and any("OFF" in x for x in o), lambda: o)
db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('renewal_wa.on','on')")
db.commit()
o = run()
m = msgs()
ck("W2 ON: the scooty (one month ahead) and the bike (5 days) queued to Variety Stationers, kind renewal; the car not",
   lambda: len(m) == 2 and all(x[0] == "renewal" and x[1] == "Variety Stationers" and x[2] == "910000000000" for x in m)
   and "Scooty (Honda Aviator), gaadi no. …0001" in m[0][3] and "01-04-2099" in m[0][3] and "1 mahina" in m[0][3]
   and "Bike (TVS Star City)" in m[1][3] and "sirf 5 din" in m[1][3] and not any("Vento" in x[3] for x in m), lambda: (o, m))
o = run()
ck("W3 the next run the same day: nothing sent twice", lambda: len(msgs()) == 2 and any("nothing due" in x for x in o), lambda: o)
RO.TODAY = iso(datetime.date(2099, 3, 25))
o = run(now=datetime.datetime(2099, 3, 25, 9, 23))
m = msgs()
ck("W4 seven days before the scooty's expiry: its 7-day message once; the 1-month one not again; the bike not again",
   lambda: len(m) == 3 and "Scooty" in m[2][3] and "sirf 7 din" in m[2][3], lambda: (o, m[2:]))
RO.TODAY = iso(datetime.date(2099, 4, 2))
o = run(now=datetime.datetime(2099, 4, 2, 10, 0))
ck("W5 after the expiry: nothing (the Renewals list carries it)", lambda: len(msgs()) == 3, lambda: o)
RO.renew_item(db, sc, iso(datetime.date(2100, 4, 1)))
db.commit()
RO.TODAY = iso(datetime.date(2100, 3, 1))
o = run(now=datetime.datetime(2100, 3, 1, 22, 0))
ck("W6 renewed: the new date's first message comes -- but at 22:00 the door says 'hours' and nothing is recorded",
   lambda: len(msgs()) == 3 and any("NOT queued: hours" in x for x in o)
   and db.execute("SELECT COUNT(*) FROM renewal_wa WHERE expires_on='2100-04-01'").fetchone()[0] == 0, lambda: o)
o = run(now=datetime.datetime(2100, 3, 1, 9, 23))
ck("W7 the next run inside the hours queues it", lambda: len(msgs()) == 4 and "01-04-2100" in msgs()[3][3], lambda: o)
db.execute("DELETE FROM vendors WHERE name='Variety Stationers'")
db.commit()
RO.add_item(db, "Bike Insurance renewal", "Vehicle", "2100-03-04")
db.commit()
o = run(now=datetime.datetime(2100, 3, 1, 9, 23))
ck("W8 no number on the Vendors page: the door refuses (no_number), nothing recorded, the run says so",
   lambda: len(msgs()) == 4 and any("no_number" in x for x in o), lambda: o)
chk = RO.s1262_check(dbp) if hasattr(RO, "s1262_check") else []
ck("W9 the read-only check names the switch, the number and each two-wheeler's next message",
   lambda: chk and chk[0].startswith("switch ON") and "MISSING" in chk[0] and any(x.startswith("Scooty insurance till 01-04-2100") for x in chk), lambda: chk)
r = subprocess.run([sys.executable, "-B", os.path.join(APPD, "renewals_one.py"), "--wa-check", dbp], capture_output=True, text=True, timeout=120)
ck("W10 the command line: --wa-check prints the same, the old --state still works",
   lambda: r.stdout.startswith("switch ON") and subprocess.run([sys.executable, "-B", os.path.join(APPD, "renewals_one.py"), "--state", dbp,
                                                                 os.path.join(WORK, "st.json")], capture_output=True, text=True, timeout=120).stdout.startswith("renewals_one"),
   lambda: r.stdout[:200] + r.stderr[-200:])
red = [k for k, ok in RES.items() if not ok]
print("REDS " + (",".join(red) or "-"))
print("FAILS %d WALK %d/%d" % (len(red), len(RES) - len(red), len(RES)))
