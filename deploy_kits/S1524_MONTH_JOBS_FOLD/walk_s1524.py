#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1524.py <dir holding month_jobs.py> <finance dir> <finance.db or 'fresh'> <renewals_one.py> <out.json> -- kit S1524_MONTH_JOBS_FOLD's proof.
walk_s1524.py --compare <old month_jobs dir> <new month_jobs dir> <finance dir> <finance.db> <renewals_one.py> <scratch>: both sides, on the
database (read only, copied) and on a fresh one; last line 'RESULT S1524 EQUAL' or 'RESULT S1524 DIFFER ...'.
Device VM only, on COPIES (D656). Loads <finance dir>/month_jobs.py in a bare Flask app (made-up logins darpan / manoj / shavez), a made-up
assets.db (the S1240 walk's rows), the clock pinned by MONTHJOBS_NOW. Every GET page for every login at three clocks and every message word,
then a fixed list of saves; writes each answer (status, where it sends, the page's md5) and every mj_* table's rows after, as JSON.
Run it on the old file and on the new: the two JSON files must be equal. Prints nothing of the rows."""
import hashlib, json, os, sqlite3, subprocess, sys, tempfile, shutil
if sys.argv[1] == "--compare":
    OLD, NEW, FD, DBF, ROP, SC = sys.argv[2:8]
    bad = []
    for src in (DBF, "fresh"):
        outs = []
        for side in (OLD, NEW):
            o = os.path.join(SC, "w1524_%d.json" % len(outs))
            r = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), side, FD, src, ROP, o], capture_output=True, text=True, timeout=600)
            print("   %s %s: %s" % ("fresh" if src == "fresh" else "copy", "old" if side == OLD else "new", (r.stdout.strip().splitlines() or ["(nothing)"])[-1][:120]))
            outs.append(open(o).read() if os.path.exists(o) else "missing:" + r.stderr[-300:])
        if outs[0] != outs[1] or outs[0].startswith("missing"):
            bad.append("fresh" if src == "fresh" else "copy")
    print("RESULT S1524 EQUAL" if not bad else "RESULT S1524 DIFFER " + " ".join(bad))
    sys.exit(0)
MJDIR, FDIR, SRC, RO, OUT = sys.argv[1:6]
TMP = tempfile.mkdtemp(prefix="w1524_")
DB = os.path.join(TMP, "finance.db")
if SRC == "fresh":
    sqlite3.connect(DB).close()
else:
    s, d = sqlite3.connect("file:%s?mode=ro" % SRC, uri=True), sqlite3.connect(DB)
    s.backup(d); d.close(); s.close()
ADB = os.path.join(TMP, "assets.db")
os.environ["S1156_RENEWALS_PY"] = RO
os.environ["ASSETS_DB"] = ADB
os.environ["MONTHJOBS_NOW"] = "2031-01-31T10:00:00"


# the made-up assets.db: S1240's walk's rows, copied whole
def mk_assets(path):
    a = sqlite3.connect(path)
    a.executescript("""
CREATE TABLE renewal_item(id INTEGER PRIMARY KEY, what TEXT NOT NULL, grp TEXT NOT NULL, expires_on TEXT NOT NULL, remind_days INTEGER NOT NULL DEFAULT 45,
 every_months INTEGER NOT NULL DEFAULT 12, note TEXT NOT NULL DEFAULT '', last4 TEXT NOT NULL DEFAULT '', source TEXT NOT NULL DEFAULT 'typed',
 closed INTEGER NOT NULL DEFAULT 0, closed_at TEXT, renewed_on TEXT, replaced_by INTEGER, created_at TEXT NOT NULL DEFAULT '', created_by TEXT NOT NULL DEFAULT '');
CREATE TABLE rm_vehicle(id INTEGER PRIMARY KEY, vkey TEXT NOT NULL UNIQUE, name TEXT NOT NULL, model TEXT NOT NULL DEFAULT '', last4 TEXT NOT NULL DEFAULT '',
 wheels TEXT NOT NULL DEFAULT 'car', km_source TEXT NOT NULL DEFAULT 'odometer', tracker_dev TEXT NOT NULL DEFAULT '', for_whom TEXT NOT NULL DEFAULT 'clinic',
 battery_place_id INTEGER, asset_id INTEGER, asset_created_at TEXT NOT NULL DEFAULT '', words TEXT NOT NULL DEFAULT '', sort INTEGER NOT NULL DEFAULT 0,
 active INTEGER NOT NULL DEFAULT 1, made_by TEXT, made_at TEXT);
CREATE TABLE rm_job(id INTEGER PRIMARY KEY, title TEXT NOT NULL DEFAULT '', asset_id INTEGER, asset_created_at TEXT NOT NULL DEFAULT '', work_date TEXT,
 repeat_months INTEGER, again_of INTEGER, voided_at TEXT NOT NULL DEFAULT '');
CREATE TABLE rm_renewal(id INTEGER PRIMARY KEY, job_id INTEGER NOT NULL, item_id INTEGER NOT NULL, made_at TEXT, voided_at TEXT NOT NULL DEFAULT '');
CREATE TABLE rm_logrenewal(id INTEGER PRIMARY KEY, asset_id INTEGER NOT NULL, log_id INTEGER NOT NULL, item_id INTEGER NOT NULL, made_at TEXT, voided_at TEXT NOT NULL DEFAULT '');
CREATE TABLE renewal_nag(item_id INTEGER); CREATE TABLE renewal_fix(id INTEGER PRIMARY KEY, item_id INTEGER, old_expiry TEXT, new_expiry TEXT, by_whom TEXT, at TEXT);
""")
    for i, (vk, nm, w, aid) in enumerate((("carnival", "Kia Carnival", r"\b(carnival|kia)\b", 9501), ("vento", "VW Vento", r"\bvento\b", 9502),
                                          ("wagonr", "Wagon R", r"\bwagon ?r\b", 9503), ("scooty", "Scooty", r"\bscooty\b", 9504),
                                          ("bike", "Bike", r"\bbike\b", 9505))):
        a.execute("INSERT INTO rm_vehicle(vkey, name, words, asset_id, asset_created_at, sort) VALUES (?,?,?,?,?,?)", (vk, nm, w, aid, "2030-01-01 00:00:00", i))
    a.execute("INSERT INTO renewal_item(id, what, grp, expires_on, remind_days) VALUES (9001,'VW Vento PUC certificate','Vehicle','2031-02-04',7)")   # PUC due
    a.execute("INSERT INTO renewal_item(id, what, grp, expires_on, remind_days) VALUES (9002,'Scooty PUC certificate','Vehicle','2031-05-04',7)")  # not yet
    a.execute("INSERT INTO renewal_item(id, what, grp, expires_on, remind_days, every_months) VALUES (9003,'Kia Carnival service','Machines','2031-02-10',30,6)")  # svc in 15 d
    a.execute("INSERT INTO renewal_item(id, what, grp, expires_on, remind_days) VALUES (9004,'Wagon R service','Machines','2031-06-01',30)")     # svc later
    a.execute("INSERT INTO rm_job(id, title, asset_id, asset_created_at, work_date, repeat_months) VALUES (1,'Kia Carnival service',9501,'2030-01-01 00:00:00','2030-08-10',6)")
    a.execute("INSERT INTO rm_renewal(job_id, item_id) VALUES (1, 9003)")
    a.execute("INSERT INTO rm_logrenewal(asset_id, log_id, item_id) VALUES (9503, 1, 9004)")
    a.commit()
    a.close()


mk_assets(ADB)
sys.path[:0] = [MJDIR, FDIR]
from flask import Flask, g                                              # noqa: E402
import month_jobs as MJ                                                 # noqa: E402
app = Flask("w"); app.secret_key = "w"
ROLES = {"darpan": ["maker"], "manoj": ["checker"], "shavez": ["viewer"]}
cur = {"u": "darpan"}
AUD = []


def db_get():
    if "c" not in g:
        g.c = sqlite3.connect(DB, timeout=10); g.c.row_factory = sqlite3.Row
    return g.c


def req(*roles, unit="medical"):
    r = ROLES.get(cur["u"], [])
    if not any(x in r for x in roles):
        return None, ("no", 403)
    return {"user": cur["u"], "roles": r}, None


def aud(con, table, row_id, action, before=None, after=None, who=None):
    AUD.append([table, row_id, action, str(before)[:200], str(after)[:200], who])


MJ.init(app, db_get, req, aud, "medical")
C = app.test_client()
res = {"routes": sorted("%s %s %s" % (r.rule, r.endpoint, ",".join(sorted(r.methods - {"HEAD", "OPTIONS"}))) for r in app.url_map.iter_rules()),
       "wrapped": sorted(ep for ep, f in app.view_functions.items() if f.__qualname__.endswith("wrapped")), "ans": [], "tables": {}}


def h(t):
    return hashlib.md5(t.encode("utf-8")).hexdigest()


def get(path, who):
    cur["u"] = who
    r = C.get(path)
    res["ans"].append(["GET", path, who, os.environ["MONTHJOBS_NOW"], r.status_code, r.headers.get("Location", ""), h(r.get_data(as_text=True))])


def post(path, who, data=None, js=None):
    cur["u"] = who
    r = C.post(path, json=js) if js is not None else C.post(path, data=data or {})
    res["ans"].append(["POST", path, who, os.environ["MONTHJOBS_NOW"], json.dumps(data or js, sort_keys=True), r.status_code,
                       r.headers.get("Location", ""), h(r.get_data(as_text=True))])


B, GV = MJ.BASE, MJ.GV
GETS = [B, B + "/home", B + "/gaadi", B + "/kaagaz", B + "/expiry", B + "/owner", B + "/kaagaz/api/open", B + "/owner/papers",
        GV, GV + "/jaanch", GV + "/api/line", GV + "/api/owner"]
MSGS = ["blank", "bad", "none", "empty", "closed", "stale", "kami", "gone", "fixed", "switched", "date", "km", "busy", "puc_ok", "svc_ok", "x"]


def sweep():
    for p in GETS:
        for who in ("darpan", "manoj", "shavez"):
            get(p, who)
    for m in MSGS:
        for p in (B + "/home", B + "/gaadi", B + "/expiry", B + "/owner", GV, GV + "/jaanch"):
            for who in ("darpan", "manoj"):
                get(p + "?msg=" + m, who)


for clock in ("2031-01-31T10:00:00", "2031-01-15T10:00:00", "2026-12-21T09:00:00", "2031-02-03T09:00:00"):
    os.environ["MONTHJOBS_NOW"] = clock
    sweep()
os.environ["MONTHJOBS_NOW"] = "2031-01-31T10:00:00"
# the saves: the owner's lists, the switch both ways, the checks (old and new card), a repair and its fix, the PUC and the service
post(B + "/owner/item", "manoj", {"op": "add", "name": "W1524 Tab", "unit": "patta", "need": "4"})
post(B + "/owner/vehicle", "manoj", {"op": "add", "name": "W1524 Car", "has_spare": "1"})
post(B + "/owner/settings", "manoj", {"home_floor": "2026-11", "vehicle_floor": "2026-10", "expiry_floor": "2026-10",
                                      "lead_pollution_n": "7", "lead_pollution_u": "days", "lead_insurance_n": "1", "lead_insurance_u": "months",
                                      "lead_rc_n": "45", "lead_rc_u": "days"})
con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
items = [r["id"] for r in con.execute("SELECT id FROM mj_home_item WHERE active=1")]
vs = [dict(r) for r in con.execute("SELECT id, has_spare FROM mj_vehicle WHERE active=1")]
con.close()
post(B + "/home", "darpan", dict({"month": "2031-02"}, **{"left_%d" % i: "1" for i in items}))
gd = {"month": "2031-01"}
for v in vs:
    for k in ("pollution", "insurance", "rc") + (("stepney", "jack") if v["has_spare"] else ()):
        gd["v%d_%s" % (v["id"], k)] = "0" if k == "rc" else "1"
post(B + "/gaadi", "darpan", gd)
for on in ("0", "1"):
    post(GV + "/switch", "manoj", {"on": on})
    sweep()
jf = {"m": "2031-01"}
for k, v in enumerate(vs):
    jf["a%d" % v["id"]] = "1" if k % 2 else "0"
    if not k % 2:
        jf["x%d_tank" % v["id"]] = "1"; jf["x%d_coolant" % v["id"]] = "1"; jf["x%d_umbrella" % v["id"]] = "1"
        jf["r%d" % v["id"]] = "W1524 made-up repair"
post(GV + "/jaanch", "darpan", jf)
con = sqlite3.connect(DB)
try:
    iss = [r[0] for r in con.execute("SELECT id FROM mj_gaadi_issue ORDER BY id")]
except sqlite3.Error:
    iss = []
con.close()
sweep()
for i in iss[:2]:
    post(GV + "/theek", "darpan", {"id": str(i)})
post(GV + "/puc", "darpan", {"rid": "9001", "d": "2032-02-03"})
post(GV + "/service", "darpan", {"iid": "9003", "km": "45210"})
post(B + "/owner/paper", "manoj", {"vehicle_id": str(vs[0]["id"]) if vs else "1", "paper": "rc", "expiry": "2033-01-01"})
post(B + "/owner/papers", "manoj", {"vkey": "vento", "kind": "pollution", "decision": "keep"})
sweep()
con = sqlite3.connect(DB)
for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'mj_%' ORDER BY name"):
    rows = con.execute("SELECT * FROM %s ORDER BY 1" % t).fetchall()
    res["tables"][t] = [len(rows), h(json.dumps(rows, default=str))]
con.close()
a = sqlite3.connect(ADB)
import re as _re
TODAY = __import__("datetime").date.today().isoformat()
res["tables"]["assets"] = h(json.dumps([[("<real clock>" if isinstance(x, str) and x.startswith(TODAY) and len(x) > 10 else x) for x in r]
                                        for r in a.execute("SELECT * FROM renewal_item ORDER BY id").fetchall()], default=str))   # renewals_one stamps its own clock
a.close()
res["audit"] = h(json.dumps(AUD, default=str))
res["direct"] = [MJ.item_label(k, l) for k in ("pollution", "stepney", "tank", "coolant", "umbrella", "zzz") for l in ("hi", "en")]
json.dump(res, open(OUT, "w"), indent=0, sort_keys=True)
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d answers . %d tables . %d routes . %d wrapped" % (len(res["ans"]), len(res["tables"]), len(res["routes"]), len(res["wrapped"])))
