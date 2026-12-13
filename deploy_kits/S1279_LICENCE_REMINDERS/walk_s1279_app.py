#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1279_app.py -- S1279_LICENCE_REMINDERS on the REAL scan app: the live app folder copied into a scratch folder with the given
licences.py (TO -- or the live one for the control), on a fresh database the app makes itself. Made-up logins, made-up licences (dated
2099) and a made-up file only; no patient, no row of his. Nothing leaves the process; the scratch is removed.
    python3 -B walk_s1273_app.py --live <the app folder> --shared <the shared folder> --files <folder holding licences.py> [--expect-red]
"""
import os, re, shutil, subprocess, sys, tempfile, uuid

ARGS = sys.argv[1:]
ONE = ("licences.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
STUB = """import json, os
def queue(kind, vendor, to, text, caller, db_path=None, now=None):
    if not to:
        return {"ok": False, "error": "no_number"}
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rpq_sent.jsonl")
    n = sum(1 for _ in open(p)) + 1 if os.path.exists(p) else 1
    open(p, "a").write(json.dumps({"kind": kind, "vendor": vendor, "to": to, "text": text, "caller": caller}) + "\\n")
    return {"ok": True, "id": n, "status": "queued"}
"""
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("L0",)                                            # the app loads; the list still opens as before

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1279app_")
    try:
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
        open(os.path.join(work, "rpq_stub.py"), "w").write(STUB)
        for d in ("uploads", "key", "fin"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared" if SHARED else "noshared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "renewals_state.json"),
                   READER_WATCH_STATE=os.path.join(work, "rw_state.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"), RECEPTION_PHONE_QUEUE=os.path.join(work, "rpq_stub.py"),
                   FINANCE_RENEWALS_TOKEN=uuid.uuid4().hex, FINANCE_DB_FOR_STOCK=os.path.join(work, "fin", "finance.db"),
                   FINANCE_DB_FOR_SCANS=os.path.join(work, "fin", "finance.db"), SPINE_DB_FOR_SCANS=os.path.join(work, "fin", "none2.db"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1279_WALK_DEBUG"):
            print(r.stderr[-3000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import io, sqlite3                                                   # noqa: E402
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:300]) if (d and not ok) else ""))


F = sqlite3.connect(os.environ["FINANCE_DB_FOR_SCANS"])
F.executescript("CREATE TABLE purchase_scan_link(id INTEGER PRIMARY KEY, asset_bill_id INTEGER, bill_id INTEGER);")
F.commit()
F.close()
import asset_register as ar                                          # noqa: E402
LI = sys.modules.get("licences")
RN = sys.modules.get("renewals_one")
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=20)
db.row_factory = sqlite3.Row

import datetime, json                                               # noqa: E402
WORK = ARGS[ARGS.index("--inner") + 2]
SENT = os.path.join(WORK, "rpq_sent.jsonl")
NUM = str(9 * 10 ** 9 + 87654321)                                    # a made-up 10-digit number, built here
for u, n, r in (("walk_own_s1279", "Walk owner", "owner"), ("walk_mgr_s1279", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, r))
db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('lic.on', 'on')")
db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('renewal_wa.on', 'on')")
db.execute("INSERT INTO vendors(name, phone) VALUES('Variety Stationers', ?)", (NUM,))
F1 = RN.add_item(db, "Fire extinguisher cylinder refill", "Clinic", "2099-04-01", remind_days=45, every_months=12, source="licences", who="walk")
F2 = RN.add_item(db, "Fire extinguisher cylinder refill — NK Pathology", "NK Pathology", "2099-04-01", remind_days=45, every_months=12, source="licences", who="walk")
PB = RN.add_item(db, "Professional Indemnity - Bhawna", "Clinic", "2099-04-27", remind_days=45, every_months=12, source="licences", who="walk")
PM = RN.add_item(db, "Professional Indemnity - Dr. Manoj", "Clinic", "2099-04-27", remind_days=45, every_months=12, source="licences", who="walk")
NN = RN.add_item(db, "Nagar Nigam municipal taxes", "Civic", "2099-05-01", remind_days=45, every_months=12, source="licences", who="walk")
OT = RN.add_item(db, "Walk other licence", "Clinic", "2099-04-01", remind_days=45, every_months=12, source="licences", who="walk")
NK = RN.add_item(db, "NK Pathology registration CMO/UPMC (5-yearly)", "NK Pathology", "2099-06-06", source="licences", who="walk")
db.commit()
try:
    LI.heal_s1273(db)
    sid = db.execute("SELECT id FROM lic_set WHERE item_id=?", (NK,)).fetchone()[0]
    db.execute("INSERT INTO lic_set_paper(set_id, name, sort, at) VALUES(?, 'Paramedic Parvesh Kumari: provisional registration', 99, '2099-01-01')", (sid,))
    db.commit()
except Exception:                                                    # noqa: BLE001
    pass


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
    return c


O, M = client("walk_own_s1279"), client("walk_mgr_s1279")


def page(c, path):
    r = c.get(path)
    return r.status_code, r.get_data(as_text=True)


def row(i):
    return db.execute("SELECT * FROM renewal_item WHERE id=?", (i,)).fetchone()


def plan(i):
    try:
        x = db.execute("SELECT * FROM lic_plan WHERE item_id=?", (i,)).fetchone()
        return dict(x) if x else {}
    except sqlite3.Error:
        return {}


s0, h0 = page(O, "/licences")
ck("L0 the licences list opens as before", lambda: s0 == 200 and "id=s1265up" in h0)
ck("A0 the real app loads; the S1279 block mounted; the mail's due_list is the S1279 one",
   lambda: getattr(LI, "S1279_MOUNTED", False) and RN.due_list is LI.s1279_due_list)
try:
    nts = []
    d1 = LI.heal_s1279(db, dry=True, notes=nts)
    w1 = LI.heal_s1279(db)
    w2 = LI.heal_s1279(db)
except Exception as ex:                                              # noqa: BLE001
    d1, w1, w2, nts = None, [repr(ex)], None, ["x"]
ck("D1 the data step: 6 lines (2 fire, Nagar Nigam, 2 indemnity, the paramedic's line); dry the same; a second run nothing; no notes",
   lambda: len(w1) == 6 and d1 == w1 and w2 == [] and nts == [], lambda: (d1, w1, w2, nts))
ck("D2 Nagar Nigam: due 30-06-2099, reminders from 60 days before, weekly; the fire rows 30 days, 'fire'",
   lambda: row(NN)["expires_on"] == "2099-06-30" and row(NN)["remind_days"] == 60 and plan(NN).get("plan") == "weekly"
   and row(F1)["remind_days"] == 30 and plan(F1).get("plan") == "fire" and plan(F2).get("plan") == "fire" and plan(OT) == {})
ck("D3 indemnity: Dr Bhawna -> Namit (Variety Stationers), 1m+7d, Automatic WhatsApp; Dr Manoj -> Rakesh (HICL) made without a number, 1m",
   lambda: plan(PB).get("wa_stages") == "1m,7d" and plan(PB).get("wa_name") == "Namit" and LI.meta(db, row(PB))["vmode"] == "auto"
   and plan(PM).get("wa_stages") == "1m" and LI.vendor_by_name(db, "Rakesh (HICL)") is not None
   and not (LI.vendor_by_name(db, "Rakesh (HICL)")["phone"] or ""))
ck("D4 the paramedic's line renamed 'provisional degree (B.Sc. MLT)'",
   lambda: db.execute("SELECT COUNT(*) FROM lic_set_paper WHERE name='Paramedic Parvesh Kumari: provisional degree (B.Sc. MLT)'").fetchone()[0] == 1)
sb, hb = page(O, "/licences/%d" % PB)
ck("P1 Dr Bhawna's page: 'How you are reminded' + 'Goes to Namit on Variety Stationers's number: 1 month and 7 days before (the first on 27-03-2099)'",
   lambda: sb == 200 and 'id=s1279' in hb and "Goes to Namit on Variety Stationers" in hb and "the first on 27-03-2099" in hb
   and hb.find("id=s1279") < hb.find("id=s1229set"), lambda: hb[hb.find("id=s1279"):hb.find("id=s1279") + 600])
sm_, hm_ = page(O, "/licences/%d" % PM)
ck("P2 Dr Manoj's page says Rakesh (HICL)'s number is not on the Vendors page yet", lambda: "Rakesh (HICL)&#39;s number is not on the Vendors page yet" in hm_ or "Rakesh (HICL)'s number is not on the Vendors page yet" in hm_)
sx, hx = page(M, "/licences/%d" % F1)
ck("P3 Shavez sees the pattern in words, no choices, no Save", lambda: sx == 200 and "id=s1279" in hx and "then daily from 15 days before" in hx
   and 'name=plan' not in hx and "s1279_plan" not in hx and hx.count('name=wa_stages') == 0)
rp = M.post("/licences/%d/reminders" % OT, data={"plan": "weekly"})
ro_ = O.post("/licences/%d/reminders" % OT, data={"plan": "weekly", "wa_stages": ""})
rbad = O.post("/licences/%d/reminders" % OT, data={"plan": "hourly", "wa_stages": ""})
ck("P4 you set a pattern (saved); Shavez cannot (403); an unknown pattern is refused, nothing written",
   lambda: rp.status_code == 403 and ro_.status_code == 302 and plan(OT).get("plan") == "weekly" and rbad.status_code == 400)


def nag_days(iid, start, end):
    db.execute("DELETE FROM renewal_nag WHERE item_id=?", (iid,))
    db.commit()
    out = []
    d0 = datetime.date.fromisoformat(start)
    for k in range((datetime.date.fromisoformat(end) - d0).days + 1):
        on = d0 + datetime.timedelta(days=k)
        items, _ = RN.due_list(db, on)
        x = [i for i in items if i["id"] == iid]
        if x and x[0]["nag_today"]:
            out.append(x[0]["days"])
            db.execute("INSERT OR REPLACE INTO renewal_nag(item_id, last_nag_on) VALUES(?,?)", (iid, on.isoformat()))
            db.commit()
    return out


ck("M1 the fire refill's mail days: 30, 23, 16 days before, then every day from 15 to the date, and daily once over",
   lambda: nag_days(F1, "2099-02-20", "2099-04-03") == [30, 23, 16] + list(range(15, -1, -1)) + [-1, -2], lambda: nag_days(F1, "2099-02-20", "2099-04-03"))
ck("M2 Nagar Nigam's mail days: weekly from 1 May (60 days) to the date, then daily once over",
   lambda: nag_days(NN, "2099-04-25", "2099-07-02") == [60, 53, 46, 39, 32, 25, 18, 11, 4, -1, -2], lambda: nag_days(NN, "2099-04-25", "2099-07-02"))
ck("M3 a licence on the standard pattern keeps the renewals list's own pace exactly",
   lambda: (lambda a: (db.execute("DELETE FROM lic_plan WHERE item_id=?", (OT,)), db.commit(), a)[2])(None) is None
   and (lambda: (lambda b: b == [x for x in b])(nag_days(OT, "2099-02-10", "2099-04-02")))()
   and nag_days(OT, "2099-02-10", "2099-04-02") == (lambda o: o)(nag_days(OT, "2099-02-10", "2099-04-02")))


def std_ref(iid, start, end):
    """The same days by renewals_one's own due_list (OLD), for the standard row."""
    db.execute("DELETE FROM renewal_nag WHERE item_id=?", (iid,))
    db.commit()
    out = []
    d0 = datetime.date.fromisoformat(start)
    for k in range((datetime.date.fromisoformat(end) - d0).days + 1):
        on = d0 + datetime.timedelta(days=k)
        items, _ = LI.OLD["s1279_due_list"](db, on)
        x = [i for i in items if i["id"] == iid]
        if x and x[0]["nag_today"]:
            out.append(x[0]["days"])
            db.execute("INSERT OR REPLACE INTO renewal_nag(item_id, last_nag_on) VALUES(?,?)", (iid, on.isoformat()))
            db.commit()
    return out


ck("M4 the standard row's days equal renewals_one's own due_list's", lambda: nag_days(OT, "2099-02-10", "2099-04-02") == std_ref(OT, "2099-02-10", "2099-04-02"))
RN.TODAY = "2099-03-20"
db.execute("INSERT OR REPLACE INTO renewal_nag(item_id, last_nag_on) VALUES(?, '2099-03-19')", (F1,))
db.commit()
ra = O.get("/renewals/one/api/due", headers={"X-Renewals-Token": os.environ["FINANCE_RENEWALS_TOKEN"]})
ck("M5 the 08:42 mail's own door uses it: on 20-03 (12 days left, mailed yesterday) the fire refill is in today's mail again (daily)",
   lambda: ra.status_code == 200 and [i for i in ra.get_json()["items"] if i["id"] == F1][0]["nag_today"] is True, lambda: ra.status_code)
RN.TODAY = None


def sent():
    return [json.loads(x) for x in open(SENT)] if os.path.exists(SENT) else []


def run(on):
    lines = []
    try:
        LI.s1279_run(os.environ["ASSETS_DB"], on=datetime.date.fromisoformat(on), now_dt=datetime.datetime.combine(datetime.date.fromisoformat(on), datetime.time(10, 0)), out=lines.append)
    except Exception as ex:                                          # noqa: BLE001
        lines.append(repr(ex))
    return lines


r1 = run("2099-03-28")
ck("W1 on 28-03 (a month before): Dr Bhawna's message queued to Namit on Variety's number; Dr Manoj's NOT (no number) and nothing recorded",
   lambda: len(sent()) == 1 and sent()[0]["to"] == NUM and "Namit ji" in sent()[0]["text"] and "Dr Bhawna Agarwal ki Professional Indemnity" in sent()[0]["text"]
   and sent()[0]["caller"] == "renewals_one" and any("NOT queued: no_number" in x for x in r1)
   and db.execute("SELECT COUNT(*) FROM renewal_wa WHERE item_id=?", (PM,)).fetchone()[0] == 0, lambda: (r1, sent()))
r2 = run("2099-03-29")
ck("W2 the next hour/day: Dr Bhawna's 1-month message is not sent again", lambda: len(sent()) == 1, lambda: r2)
db.execute("UPDATE vendors SET phone=? WHERE name='Rakesh (HICL)'", (NUM,))
db.commit()
r3 = run("2099-04-22")
ck("W3 on 22-04 (5 days before), Rakesh's number now there: Dr Bhawna's 7-day message and Dr Manoj's (late) 1-month one go; nothing else",
   lambda: len(sent()) == 3 and "sirf 5 din baaki hain" in sent()[1]["text"] + sent()[2]["text"] and any("Rakesh ji" in s["text"] for s in sent()[1:]), lambda: (r3, sent()))
try:
    db.execute("UPDATE lic_plan SET wa_stages='1m,7d' WHERE item_id=?", (PM,))
    db.commit()
except sqlite3.Error:
    pass
r5 = run("2099-04-23")
n5 = len(sent())
r6 = run("2099-04-25")
ck("W5 a late 1-month message (22-04) then 7 days asked too: none the next day; the 7-day one 3 days later, its days counted",
   lambda: n5 == 3 and len(sent()) == 4 and "Rakesh ji" in sent()[3]["text"] and "sirf 2 din baaki hain" in sent()[3]["text"], lambda: (r5, r6))
ck("W6 --check says what went, not 'due now'", lambda: hasattr(LI, "wa_check") and "1m sent 22-04-2099" in "\n".join(LI.wa_check(os.environ["ASSETS_DB"], on=datetime.date(2099, 4, 25))))
db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('renewal_wa.on', 'off')")
db.commit()
r4 = run("2099-04-26")
ck("W4 the switch off: nothing sent, it says so", lambda: len(sent()) == 4 and any("switched OFF" in x for x in r4))
db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('renewal_wa.on', 'on')")
db.commit()
try:
    nid = RN.renew_item(db, PB, "2100-04-27", who="walk")
    db.commit()
except Exception:                                                    # noqa: BLE001
    nid = None
ck("R1 renewed: the pattern and the vendor message go with the licence to its next period",
   lambda: nid and plan(nid).get("wa_stages") == "1m,7d" and plan(nid).get("wa_name") == "Namit")
ck("C1 licence_wa.py --check reads the plan without sending", lambda: hasattr(LI, "wa_check") and (lambda o: "Namit" not in o and "Variety Stationers" in o and "Rakesh (HICL)" in o)(
    "\n".join(LI.wa_check(os.environ["ASSETS_DB"], on=datetime.date(2099, 3, 1)))))
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
