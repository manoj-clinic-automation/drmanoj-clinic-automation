#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1141_app.py -- S1141_RENEWAL_MAIL_TABLE on the REAL scan app: the app folder and the shared folder copied into a scratch folder,
with the given renewals_one.py (TO -- or the live files for the control), on a fresh database the app makes itself.
Made-up rows only (dated 2031, made-up suppliers and renewals). The scratch is removed.

    python3 -B walk_s1141_app.py --live <the app folder> --shared <the shared folder> --files <folder holding the files to test> [--expect-red]
"""
import datetime, json, os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES, SHARED = opt("--live", "/root/assetapp"), opt("--files"), opt("--shared", "/root/shared")
EXPECT_RED = "--expect-red" in ARGS
APP_FILES = ("renewals_one.py",)
PARTS = ("renewals_one", "rm")
GREEN_BOTH = ("A0", "N1", "N2")      # green on the live file too: the app, the token door, the text and subject unchanged

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1141app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in APP_FILES:
            p = os.path.join(FILES, f)
            if os.path.isfile(p):
                shutil.copy(p, os.path.join(app, f))
        shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__", "*.bak_*"))
        for d in ("uploads", "key"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        fin, spn = os.path.join(work, "finance.db"), os.path.join(work, "spine.db")
        for p_ in (fin, spn):
            sqlite3.connect(p_).close()
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_DB_FOR_SCANS=fin, SPINE_DB_FOR_SCANS=spn,
                   FINANCE_RENEWALS_STATE=os.path.join(work, "renewals_state.json"),
                   READER_WATCH_STATE=os.path.join(work, "rw_state.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        env["FINANCE_RENEWALS_TOKEN"] = "made-up-walk-token"
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        for l in r.stderr.splitlines():
            if "S1141" in l or "NOT mounted" in l or "Traceback" in l:
                print("  stderr: " + l[:200])
        if r.returncode not in (0, 1) or os.environ.get("S1141_WALK_DEBUG"):
            print(r.stderr[-3000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)
# ------------------------------------------------------------------------------------------------ inside the scratch process
APPD = ARGS[ARGS.index("--inner") + 1]
WORK = ARGS[ARGS.index("--inner") + 2]
NODE_MODS = opt("--node")
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]   # never the kit's own copies
sys.path.insert(0, APPD)
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:300]) if (d and not ok) else ""))


def safe(fn, *a, **k):
    try:
        return fn(*a, **k) if fn else None
    except Exception as e:                                           # noqa: BLE001
        print("  (call failed: %r)" % e)
        return None


import asset_register as ar                                          # noqa: E402
from flask import g                                                  # noqa: E402

RO = sys.modules.get("renewals_one")
RM = sys.modules.get("rm")
ck("A0 the real app loads with the renewals list and R&M mounted", lambda: RO is not None and getattr(RO, "MOUNTED", False) and RM is not None)
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
RO.ensure(db)
RM.ensure(db)
for k, n, w, s in (("bike", "Bike", r"\b(bike|tvs|star city)\b", 2), ("vento", "VW Vento", r"\bvento\b", 4)):
    db.execute("INSERT OR IGNORE INTO rm_vehicle(vkey, name, words, sort) VALUES(?,?,?,?)", (k, n, w, s))
db.commit()
T = RO.today()


def ren(what, days, grp="Clinic", last4="", remind=None):
    return RO.add_item(db, what, grp, (T + datetime.timedelta(days=days)).isoformat(), remind_days=remind, number=last4)


R1 = ren("WALK TVS Star City insurance", -1, "Vehicle", "UP25AB0997")
R2 = ren("WALK fire NOC <renewal>", 20)
R3 = ren("WALK Vento PUC", 5, "Vehicle")
R4 = ren("WALK far licence", 200)
db.commit()
C = ar.app.test_client()
H = {"X-Finance-Renewals": "made-up-walk-token"}
r = C.get("/renewals/one/api/due", headers=H)
J = r.get_json() or {}
html = J.get("html") or ""
items = J.get("items") or []
ids = [x["id"] for x in items]
ck("N1 the token door still refuses a call without the token", lambda: C.get("/renewals/one/api/due").status_code in (401, 403, 503))
ck("N2 the subject, the text and the list are as before (the walk's three due rows, worst first; the far one not in it)",
   lambda: r.status_code == 200 and ids == [R1, R3, R2] and J["subject"].startswith("OVERDUE RENEWAL: WALK TVS Star City insurance")
   and (J["subject"], J["text"]) == RO.mail_text(items) and "Renewals page" in J["text"], lambda: (r.status_code, ids, J.get("subject")))
ck("M01 api/due also answers html: one table, the five headings, one row per item in the list's order",
   lambda: html.count("<table") == 1 and all(h in html for h in (">Status<", ">What<", ">Expires<", ">Open<", ">Done?<"))
   and html.count("<tr style=") == 3 and html.index("WALK TVS Star City") < html.index("WALK Vento PUC") < html.index("WALK fire NOC"), lambda: html[:400])
row = lambda i: html.split("#s1130x%d" % i)[0].rsplit("<tr ", 1)[-1]
ck("M02 the overdue row red with '1 day over'; a row inside its lead time amber with its days",
   lambda: "#fdecec" in row(R1) and "1 day over" in row(R1) and "#fff4e5" in row(R2) and "20 days" in row(R2), lambda: (row(R1), row(R2)))
ck("M03 Open: a vehicle's row opens its own page (the bike, the Vento); any other row the Renewals list -- full addresses",
   lambda: '<a href="https://followup.dr-manoj.in/scanapp/rm/vehicles/bike">Bike</a>' in row(R1)
   and '<a href="https://followup.dr-manoj.in/scanapp/rm/vehicles/vento">VW Vento</a>' in row(R3)
   and '<a href="https://followup.dr-manoj.in/scanapp/renewals">Renewals</a>' in row(R2), lambda: (row(R1), row(R2), row(R3)))
ck("M04 Done ✓ on every row opens that row's Done box: https://followup.dr-manoj.in/scanapp/renewals?all=1#s1130x<id>",
   lambda: all(('<a href="https://followup.dr-manoj.in/scanapp/renewals?all=1#s1130x%d">Done ✓</a>' % i) in html for i in ids), lambda: html[-600:])
ck("M05 below the table the two addresses, and no other words (no nag line); the last 4 shown, a long number never",
   lambda: "All renewals: <a href=\"https://followup.dr-manoj.in/scanapp/renewals\">" in html and "Vehicles: <a href=\"https://followup.dr-manoj.in/scanapp/rm/vehicles\">" in html
   and "nag" not in html.lower() and "…0997" in html and "UP25" not in html, lambda: html[-400:])
ck("M06 a row's words are escaped (<renewal> shows as text, never as a tag)", lambda: "&lt;renewal&gt;" in html and "<renewal>" not in html)
ck("M07 nothing due: no html at all (the Janitor sends nothing, as before)", lambda: RO.mail_html(db, []) == "")

reds = [k for k, v in RES.items() if not v]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    red_must = [k for k in must if not RES[k]]
    both_bad = [k for k in GREEN_BOTH if k in RES and not RES[k]]
    if len(red_must) == len(must) and must and not both_bad:
        print("CONTROL: %d went red as they must" % len(red_must))
        sys.exit(0)
    print("CONTROL FAILED: red %s of %s, green-both red %s" % (red_must, must, both_bad))
    sys.exit(1)
print("WALK: %d green, %d red" % (len(RES) - len(reds), len(reds)))
sys.exit(0 if not reds else 1)
