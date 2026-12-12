#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1240.py <finance dir> <a COPY of finance.db> -- kit S1240_GAADIYAN_PUC_SERVICE's walk (S1239's 22 cases + 7). Made-up rows only, dated 2031 (the clock pinned
by MONTHJOBS_NOW); a made-up assets.db is built in a temp folder (the live assets.db is never opened); the Scan App's renewals_one.py is
read by path (RENEWALS_PY, default /root/assetapp/renewals_one.py). Prints one line per case, then 'WALK n/m' and 'FAILS k'."""
import os, sys, sqlite3, tempfile, json, re
FDIR, DB = sys.argv[1], sys.argv[2]
TMP = tempfile.mkdtemp(prefix="s1239w_")
ADB = os.path.join(TMP, "assets.db")
os.environ["S1156_RENEWALS_PY"] = os.environ.get("RENEWALS_PY", "/root/assetapp/renewals_one.py")
os.environ["ASSETS_DB"] = ADB
os.environ["MONTHJOBS_NOW"] = "2031-01-31T10:00:00"
sys.path.insert(0, FDIR)
RES = []


def case(n, ok, what):
    RES.append(bool(ok))
    print("%s %2d %s" % ("ok  " if ok else "FAIL", n, what))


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
from flask import Flask                                                # noqa: E402
import month_jobs as MJ                                                # noqa: E402

app = Flask("w")
app.secret_key = "w"
ROLES = {"darpan": ["maker"], "manoj": ["checker"], "shavez": ["viewer"]}
_cur = {"u": "darpan"}


def db_get():
    from flask import g
    if "c" not in g:
        g.c = sqlite3.connect(DB, timeout=10)
        g.c.row_factory = sqlite3.Row
    return g.c


def req(*roles, unit="medical"):
    u = _cur["u"]
    r = ROLES.get(u, [])
    if not any(x in r for x in roles):
        return None, ("no", 403)
    return {"user": u, "roles": r}, None


MJ.init(app, db_get, req, None, "medical")
C = app.test_client()


def get(path, who):
    _cur["u"] = who
    r = C.get(path)
    return r.status_code, r.get_data(as_text=True)


def post(path, who, data=None, js=None):
    _cur["u"] = who
    r = C.post(path, data=data, json=js) if js is not None else C.post(path, data=data or {})
    return r.status_code, r.headers.get("Location", ""), r.get_data(as_text=True)


def q(sql, a=()):
    c = sqlite3.connect(DB)
    try:
        return c.execute(sql, a).fetchall()
    finally:
        c.close()


V = {r[1]: r[0] for r in q("SELECT id, name FROM mj_vehicle WHERE active=1")} if q("SELECT name FROM sqlite_master WHERE name='mj_vehicle'") else {}
print("   vehicles on the copy: %s" % ", ".join(sorted(V)))
GV = "/finance/monthjobs/gaadiyan"
try:
    s, b = get(GV, "darpan")
    case(1, s == 200 and "शुरू नहीं" in b and "जाँच भरिए" not in b, "switch OFF: Darpan gets 'not started', no card")
    s, b = get(GV + "/api/line", "darpan")
    case(2, s == 200 and json.loads(b).get("on") is False, "switch OFF: the line door answers on:false")
    s, b = get(GV, "manoj")
    case(3, s == 200 and "Switch on for Darpan" in b and "महीने की जाँच" in b, "the owner sees the preview with the Switch-on button")
    s, loc, _b = post(GV + "/switch", "manoj", {"on": "1"})
    case(4, s == 302 and q("SELECT value FROM mj_setting WHERE key='gaadiyan.on' ORDER BY id DESC LIMIT 1") == [("1",)], "the owner switches it ON")
    s, b = get(GV, "darpan")
    i_puc, i_svc = b.find("PUC (प्रदूषण)"), b.find("सर्विस</div>")
    case(5, s == 200 and "जनवरी 2031 की जाँच बाकी है" in b and "वेंटो" in b[i_puc:i_svc] and "04-02-2031 को खत्म · 4 दिन बाकी" in b
         and "स्कूटी" not in b[i_puc:i_svc], "hub: the January check due; PUC Vento 4 days left; the Scooty PUC not yet")
    case(6, "कार्निवल" in b[i_svc:] and "10-02-2031 को होनी है" in b and "वैगन आर" not in b[i_svc:b.find("मरम्मत</div>")],
         "hub: Carnival's service within 15 days shown; Wagon R's (June) not")
    s, b = get(GV + "/api/line", "darpan")
    j = json.loads(b)
    case(7, j.get("on") and j.get("n") == 3 and j.get("lines") == ["महीने की जाँच — आज भरनी है", "PUC: वेंटो", "सर्विस: कार्निवल"],
         "the line door: 3 jobs, the mock-up's words (%s)" % j.get("lines"))
    s, b = get(GV + "/jaanch", "darpan")
    order = [b.find(n) for n in ("कार्निवल", "वेंटो", "वैगन आर", "स्कूटी", "बाइक")]
    wid, sid = V.get("Wagon R"), V.get("Scooty")
    case(8, s == 200 and all(x > 0 for x in order) and order == sorted(order) and b.count("name='x%d_" % wid) == 13 and b.count("name='x%d_" % sid) == 7 and b.count("name='x%d_" % V["Kia"]) == 13 and "name='x%d_stepney'" % V["Kia"] in b
         and "name='x%d_coolant'" % sid not in b and "Rs" not in b and "₹" not in b,
         "the check: 5 vehicles in the mock-up's order; Wagon R and Carnival 13 items (stepney too), Scooty 7; no rupee")
    n0 = q("SELECT COUNT(*) FROM mj_vehicle_check")[0][0]
    form = {"m": "2031-01"}
    for nm, vid in V.items():
        form["a%d" % vid] = "1"
    form.pop("a%d" % V["Vento"])
    s, loc, _b = post(GV + "/jaanch", "darpan", form)
    case(9, "msg=blank" in loc and q("SELECT COUNT(*) FROM mj_vehicle_check")[0][0] == n0, "a vehicle with no tap: refused, nothing saved")
    form["a%d" % V["Vento"]] = "0"
    s, loc, _b = post(GV + "/jaanch", "darpan", form)
    case(10, "msg=kami" in loc and q("SELECT COUNT(*) FROM mj_vehicle_check")[0][0] == n0, "'कुछ कमी' with nothing tapped or written: refused")
    form["x%d_umbrella" % V["Vento"]] = "1"
    form["a%d" % wid] = "0"
    form["x%d_coolant" % wid] = "1"
    form["r%d" % wid] = "AC  ठंडा नहीं करता"
    form["a%d" % V["Bike"]] = "0"
    form["x%d_tank" % V["Bike"]] = "1"
    form["x%d_umbrella" % V["Kia"]] = "1"                              # ticked under 'सब ठीक' -- must be ignored
    s, loc, _b = post(GV + "/jaanch", "darpan", form)
    cid = int(re.search(r"id=(\d+)", loc).group(1)) if "msg=saved" in loc else 0
    miss = sorted(q("SELECT vehicle, item FROM mj_vehicle_check_line WHERE check_id=? AND present=0", (cid,)))
    case(11, cid and miss == sorted([("VW Vento" if "VW Vento" in V else "Vento", "umbrella"), ("Wagon R", "coolant"), ("Bike", "tank")]),
         "saved: the check row + its lines; missing = %s" % miss)
    iss = sorted(q("SELECT vehicle, kind, item, text FROM mj_gaadi_issue WHERE check_id=? AND fixed_at=''", (cid,)))
    case(12, len(iss) == 4 and ("Wagon R", "repair", "", "AC ठंडा नहीं करता") in iss, "4 open lines: 3 shortfalls + the repair (%s)" % len(iss))
    s, b = get(GV + "/jaanch?m=2031-01&msg=saved&id=%d" % cid, "darpan")
    case(13, "सेव हो गया ✓" in b and "वेंटो: छाता नहीं है" in b and "वैगन आर: कूलेंट कम है" in b and "बाइक: टंकी फुल नहीं" in b
         and "वैगन आर: AC ठंडा नहीं करता" in b, "the saved card: कमी / भरवाई नहीं / मरम्मत as the mock-up")
    st = MJ.vehicle_state(sqlite3.connect(DB), MJ._today()) if False else None
    s, b = get(GV, "darpan")
    case(14, "जनवरी 2031 की जाँच हो गई ✓" in b and b.count("ठीक हो गई</button>") == 4, "hub: the check done; 4 lines with 'ठीक हो गई'")
    s, loc, _b = post(GV + "/jaanch", "darpan", form)
    case(15, q("SELECT COUNT(*) FROM mj_gaadi_issue WHERE fixed_at=''")[0][0] == 4, "saved again: no line raised twice")
    iid = q("SELECT id FROM mj_gaadi_issue WHERE fixed_at='' AND item='umbrella'")[0][0]
    s, loc, _b = post(GV + "/theek", "darpan", {"id": str(iid)})
    s2, loc2, _b2 = post(GV + "/theek", "darpan", {"id": str(iid)})
    case(16, "msg=fixed" in loc and "msg=gone" in loc2 and q("SELECT fixed_by FROM mj_gaadi_issue WHERE id=?", (iid,)) == [("darpan",)],
         "Darpan's 'ठीक हो गई' closes it once; a second tap says gone")
    s, b = get(GV + "/api/owner", "manoj")
    j = json.loads(b)
    whats = [x["what"] for x in j.get("open", [])]
    case(17, j.get("ok") and "Wagon R: coolant low" in whats and "Wagon R: AC ठंडा नहीं करता" in whats and len(whats) == 3
         and any("umbrella missing" in x for x in j.get("closed_week", [])) and j.get("late") is None,
         "his console door: 3 open in English, the umbrella closed this week, no late line")
    iid2 = q("SELECT id FROM mj_gaadi_issue WHERE fixed_at='' AND item='coolant'")[0][0]
    s, loc, b = post(GV + "/theek", "manoj", js={"id": iid2})
    case(18, json.loads(b).get("ok") is True and q("SELECT fixed_by FROM mj_gaadi_issue WHERE id=?", (iid2,)) == [("manoj",)], "his Fixed (JSON) closes a line")
    s, b = get(GV + "/api/owner", "darpan")
    s2, b2 = get(GV, "shavez")
    case(19, s == 403 and s2 == 403, "Darpan cannot read the owner's door; a viewer gets no page")
    os.environ["MONTHJOBS_NOW"] = "2031-03-03T10:00:00"
    s, b = get(GV + "/api/owner", "manoj")
    l3 = json.loads(b).get("late")
    os.environ["MONTHJOBS_NOW"] = "2031-03-04T10:00:00"
    s, b = get(GV + "/api/owner", "manoj")
    l4 = json.loads(b).get("late")
    case(20, l3 is None and l4 == "Darpan's February check not done", "the owner's late line: not on the 3rd, on the 4th")
    os.environ["MONTHJOBS_NOW"] = "2031-01-31T10:00:00"
    s, b = get("/finance/monthjobs/gaadi", "darpan")
    case(21, s == 200 and MJ.item_label("coolant", "hi") == "Coolant" and MJ.item_label("rc", "hi") == "RC", "the old Gaadi ki jaanch page still opens; new keys read in words")
    s, b = get(GV, "darpan")
    case(23, "name='rid' value='9001'" in b and "नया PUC बन गया" in b and "name='iid' value='9003'" in b and "सर्विस हो गई" in b and "name='km'" in b,
         "hub: Vento's PUC has the new-date form; Carnival's service the km form")
    def ad(sql, a=()):
        c = sqlite3.connect(ADB)
        try:
            return c.execute(sql, a).fetchall()
        finally:
            c.close()
    s, loc, _b = post(GV + "/puc", "darpan", {"rid": "9001", "d": "2031-02-01"})
    s2, loc2, _b2 = post(GV + "/puc", "darpan", {"rid": "9003", "d": "2032-02-03"})
    case(24, "msg=date" in loc and "msg=gone" in loc2 and ad("SELECT closed FROM renewal_item WHERE id IN (9001, 9003) ORDER BY id") == [(0,), (0,)],
         "a PUC date not after the old one: refused; a service row sent as a PUC: refused; nothing renewed")
    s, loc, _b = post(GV + "/puc", "darpan", {"rid": "9001", "d": "2032-02-03"})
    nr = ad("SELECT expires_on, source, what FROM renewal_item WHERE closed=0 AND what LIKE 'VW Vento PUC%'")
    case(25, "msg=puc_ok" in loc and ad("SELECT closed, replaced_by IS NOT NULL FROM renewal_item WHERE id=9001") == [(1, 1)]
         and nr == [("2032-02-03", "gaadiyan", "VW Vento PUC certificate")]
         and q("SELECT kind, old_date, new_date, done_by FROM mj_gaadi_done") == [("puc", "2031-02-04", "2032-02-03", "darpan")],
         "'नया PUC बन गया': the old row closed, a new row 03-02-2032 (renewals_one.renew_item), the tap kept")
    s, loc, _b = post(GV + "/puc", "darpan", {"rid": "9001", "d": "2032-02-03"})
    s, b = get(GV, "darpan")
    i_puc, i_svc = b.find("PUC (प्रदूषण)"), b.find("सर्विस</div>")
    case(26, "msg=gone" in loc and len(ad("SELECT 1 FROM renewal_item WHERE what LIKE 'VW Vento PUC%'")) == 2 and "वेंटो" not in b[i_puc:i_svc],
         "a second tap: refused, nothing added; the Vento PUC line gone from the card")
    s, loc, _b = post(GV + "/service", "darpan", {"iid": "9003", "km": "45,210"})
    s2, loc2, _b2 = post(GV + "/service", "darpan", {"iid": "9004", "km": "45210"})
    case(27, "msg=km" in loc and "msg=gone" in loc2 and ad("SELECT closed FROM renewal_item WHERE id IN (9003, 9004) ORDER BY id") == [(0,), (0,)],
         "km not in figures: refused; a service not on the card (June): refused")
    s, loc, _b = post(GV + "/service", "darpan", {"iid": "9003", "km": "45210"})
    s, b = get(GV, "darpan")
    case(28, "msg=svc_ok" in loc and ad("SELECT expires_on, source FROM renewal_item WHERE closed=0 AND what='Kia Carnival service'") == [("2031-07-31", "gaadiyan")]
         and q("SELECT km, new_date FROM mj_gaadi_done WHERE kind='service'") == [(45210, "2031-07-31")] and "कार्निवल" not in b[b.find("सर्विस</div>"):b.find("मरम्मत</div>")],
         "'सर्विस हो गई' + km: next due 31-07-2031 (every 6 months), km kept, the line gone")
    s, b = get(GV + "/api/owner", "manoj")
    cw = json.loads(b).get("closed_week", [])
    case(29, "Vento PUC renewed by Darpan — new date 03-Feb-2032" in cw and "Carnival service done by Darpan, km 45,210 — next due 31-Jul-2031" in cw,
         "his console's Closed this week: the PUC and the service (%d lines)" % len(cw))
    os.environ["ASSETS_DB"] = os.path.join(TMP, "none.db")
    import veh_papers as VP
    VP.ASSETS_DB = os.environ["ASSETS_DB"]
    s, b = get(GV, "darpan")
    case(22, s == 200 and "Renewals list अभी नहीं पढ़ी जा सकी" in b and "अभी कोई PUC खत्म नहीं हो रहा" not in b and "सर्विस की तारीख अभी नहीं पढ़ी जा सकी" in b,
         "Renewals unreadable: said on the card, never 'nothing ending'")
except Exception as ex:                                                # noqa: BLE001
    import traceback
    traceback.print_exc()
    case(99, False, "the walk stopped: %r" % (ex,))
print("WALK %d/%d" % (sum(RES), 29))
print("FAILS %d" % (29 - sum(RES)))
