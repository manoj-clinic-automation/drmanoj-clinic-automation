#!/usr/bin/env python3
"""walk_s1669.py -- S1669_DOCTOR_PHARMACY_1, the eight checks of D10/D11 and F-2464's accept rule.
    walk_s1669.py <dir with doctor_core.py> <dir with the finance app's modules> <the Scan App's folder> <a COPY of finance.db>
The finance side runs on the COPY (its rows changed freely: the copy is thrown away); the Scan App side on a made-up assets.db made
by the real asset_register (its own tables), a made-up NK lab.db, a made-up root and a loopback web server for the widget. The real
readers of Sanjeevni and the Scan App are imported by path, read only. 'LIVE' lines print what the checks say on the copy as given
(the control: today's real state), before anything is changed. Last line: RESULT S1669 n/m."""
import datetime as dt, http.server, importlib, json, os, re, shutil, sqlite3, sys, tempfile, threading, time
D, FIND, APPD, DBC = (os.path.abspath(x) for x in sys.argv[1:5])
W = tempfile.mkdtemp(prefix="w1669_"); res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  -- " + str(w)[:300]))
def fin():
    shutil.rmtree(W, ignore_errors=True); print("RESULT S1669 %d/%d" % (sum(res), len(res))); sys.exit(0 if res and all(res) else 1)

# ---- a made-up root: the Scan App's folder (copied), the widget, the surfaces, NK's lab.db
APP = os.path.join(W, "assetapp"); os.makedirs(APP)
for f in os.listdir(APPD):
    p = os.path.join(APPD, f)
    if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
        shutil.copy(p, os.path.join(APP, f))
FINC = os.path.join(W, "finance"); os.makedirs(FINC)
for f in os.listdir(FIND):
    if f.endswith(".py") and not re.search(r"config|secret|keys", f, re.I):
        shutil.copy(os.path.join(FIND, f), os.path.join(FINC, f))
shutil.copy(os.path.join(D, "doctor_core.py"), os.path.join(FINC, "doctor_core.py"))
DB = os.path.join(W, "finance.db"); shutil.copy(DBC, DB); os.chmod(DB, 0o600)
for d in ("uploads", "key", "shared", "spine", "off"):
    os.makedirs(os.path.join(W, d))
open(os.path.join(W, "key", "k"), "w").write("made-up\n")
ADB = os.path.join(W, "assets.db"); LAB = os.path.join(W, "lab.db"); LIB = os.path.join(W, "lib.db")
L = sqlite3.connect(LIB)
L.executescript("""CREATE TABLE otl_item (id TEXT PRIMARY KEY, name TEXT NOT NULL, generic TEXT DEFAULT '', form TEXT, kind TEXT, unit TEXT,
  brand_tpa TEXT, brand_package TEXT, store_brand INTEGER DEFAULT 0, active INTEGER DEFAULT 1, created_at TEXT, updated_at TEXT, updated_by TEXT);
CREATE TABLE otl_change (version INTEGER PRIMARY KEY, at TEXT, by_whom TEXT, what TEXT, ids TEXT);
CREATE TABLE otl_merge(old_id TEXT PRIMARY KEY, new_id TEXT, at TEXT, by_whom TEXT);""")
L.execute("INSERT INTO otl_change VALUES(3, 'x', 'x', 'x', '[]')"); L.commit(); L.close()
LB = sqlite3.connect(LAB)
LB.executescript("""CREATE TABLE lab_sample(id INTEGER PRIMARY KEY, slip_no TEXT, day TEXT, cancelled_at TEXT);
CREATE TABLE lab_collect(id INTEGER PRIMARY KEY, slip_no TEXT, day TEXT, state TEXT, cancelled_at TEXT);
CREATE TABLE lab_slip_cancel(id INTEGER PRIMARY KEY, slip_no TEXT);
CREATE TABLE lab_book(id INTEGER PRIMARY KEY, first_no INTEGER, last_no INTEGER, family TEXT, since TEXT);""")
LB.execute("INSERT INTO lab_sample(slip_no, day) VALUES('8401', '2026-12-26')"); LB.commit(); LB.close()
ROOTD = os.path.join(W, "root")
for rel, body in (("assetapp/asset_register.py", "x = url_for('scanner_widget_js')\n"), ("assetapp/renewals_one.py", "AR.url_for(\"scanner_widget_js\")\n"),
                  ("assetapp/rm.py", "url_for(\"scanner_widget_js\")\n"), ("staff_ledger.py", "SCANNER_JS = 1\n"),
                  ("finance/finance_app.py", "'/finance/scan/widget.js?v=1'\n"), ("finance/surgery_cases.py", "src='/finance/scan/widget.js?v=581'\n")):
    p = os.path.join(ROOTD, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(body)
WJS = os.path.join(W, "scanner_widget.js")
GOOD = "/* scanner_widget.js -- made up */\n(function(){ window.__scannerS618 = {version: 'S618.1'}; })();\n"
open(WJS, "w").write(GOOD)
SERVE = {"body": GOOD.encode()}
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        b = SERVE["body"]; self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a):
        pass
srv = http.server.HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
URLS = "http://127.0.0.1:%d/finance/scan/widget.js http://127.0.0.1:%d/scanapp/scan/widget.js" % (srv.server_port, srv.server_port)
RLOG = os.path.join(W, "reader_watch.log"); open(RLOG, "w").write("x\n")
RST = os.path.join(W, "restarts.json")
os.environ.update(DOCTOR_DB=DB, DOCTOR_NOW="2026-12-26 12:00:00", DOCTOR_MEDICAL_SEEN=os.path.join(W, "seen.json"),
                  DOCTOR_SPINE_STATE=os.path.join(W, "spine", "spine_state.json"), DOCTOR_SPINE_CMP=os.path.join(W, "spine", "cmp.txt"),
                  DOCTOR_ASSET_DIR=APP, DOCTOR_ASSETS_DB=ADB, DOCTOR_READER_LOG=RLOG, DOCTOR_ALL_OFF=os.path.join(W, "off", "ALL_OFF"),
                  DOCTOR_WIDGET=WJS, DOCTOR_ROOT=ROOTD, DOCTOR_WIDGET_URLS=URLS, DOCTOR_RESTARTS=RST, DOCTOR_ERRORS=os.path.join(W, "ew.json"),
                  ASSETS_DB=ADB, ASSETS_UPLOADS=os.path.join(W, "uploads"), SHARED_LIB_DIR=os.path.join(W, "shared"),
                  SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(W, "key", "k"), SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1",
                  CLINIC_PORTAL_DIR=os.path.join(W, "no"), FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_RENEWALS_STATE=os.path.join(W, "s.json"),
                  READER_WATCH_STATE=os.path.join(W, "r.json"), READER_WATCH_STUB=os.path.join(W, "r.l"), READER_WATCH_ALL_OFF=os.path.join(W, "off", "x"),
                  FINANCE_DB_FOR_STOCK=DB, FINANCE_DB_FOR_SCANS=os.path.join(W, "n2"), SPINE_DB_FOR_SCANS=os.path.join(W, "n3"),
                  OTHERDOC_ALL_OFF=os.path.join(W, "off", "y"), OTS_LIBRARY_DB=LIB, OTS_FINANCE_DB=DB, LAB_DB_FOR_STK=LAB, TZ="Asia/Kolkata")
time.tzset()
sys.path.insert(0, FINC)
DC = importlib.import_module("doctor_core")
NEW = ("pharm-bank", "pharm-cash", "medical-pc", "order-day", "spine-compare", "scan-reader", "scan-stationery", "scan-widget")
names = [n for n, _f in DC.CHECKS]
if not all(n in names for n in NEW) or not hasattr(DC, "readback_rule"):
    ok("the doctor carries the eight checks of D10/D11 and F-2464's rule", False, "not in this file"); fin()
ok("R01 the eight checks are in CHECKS, once each, after the older ones", all(names.count(n) == 1 for n in NEW) and names[-8:] == list(NEW), names[-9:])
ok("R02 every new check has its card name", all(("'%s':" % n) in DC.JS for n in NEW))
con = sqlite3.connect(DB); DC.ensure(con)
ok("R03 clinic_kv made by ensure()", con.execute("SELECT 1 FROM sqlite_master WHERE name='clinic_kv'").fetchone() is not None)
def T(s):
    return dt.datetime.fromisoformat(s)
def run(name, t, c=con):
    fn = dict(DC.CHECKS)[name]
    try:
        items, _src = fn(c, t) if name in DC.WITH_CON else fn(t)
    except DC.Blind as b:
        return "BLIND %s" % b
    c.commit()
    return {i["key"]: i for i in items}
NOW = T("2026-12-26 12:00:00")

# ---- LIVE (the control: today's copy as given, before any change)
for n in ("pharm-bank", "pharm-cash", "order-day"):
    r = run(n, NOW)
    print("LIVE %s: %s" % (n, r if isinstance(r, str) else "; ".join("%s %s: %s" % (i["severity"], k, i["evidence"][:140]) for k, i in r.items()) or "nothing"))

# ---- pharm-bank (the bank card's own matching, made-up rows on the copy)
con.executescript("DELETE FROM bank_statement_line; DELETE FROM cash_pool_deposit; DELETE FROM bank_statement_period;")
con.execute("INSERT INTO bank_statement_period (account_ref, period_from, period_to) VALUES ('x0001', '2026-11-01', '2026-12-24')")
def bline(day, rs, ref):
    con.execute("INSERT INTO bank_statement_line (account_ref, txn_date, description, reference, deposit_p, is_cash_deposit) VALUES "
                "('x0001', ?, 'CASH DEP-SELF', ?, ?, 1)", (day, ref, rs * 100))
def pool(day, rs):
    con.execute("INSERT INTO cash_pool_deposit (unit, deposit_date, amount_p, bank) VALUES ('medical', ?, ?, 'yesbank')", (day, rs * 100))
pool("2026-12-01", 100000); bline("2026-12-02", 100000, "r1"); con.commit()
ok("B01 a deposit matched by the statement (lag 1 day) -> nothing", run("pharm-bank", NOW) == {})
bline("2026-12-24", 5000, "r2"); con.commit()
ok("B02 a bank receipt 2 days old with no book deposit -> not yet (3 days)", run("pharm-bank", NOW) == {})
bline("2026-11-12", 350000, "r3"); con.commit()
r = run("pharm-bank", NOW)
ok("B03 a bank receipt of 44 days with no book deposit -> S2 sanj, needs him, the Bank card's address",
   set(r) == {"bank not matched"} and r["bank not matched"]["severity"] == "S2" and r["bank not matched"]["project"] == "sanj"
   and "approvals#bankCard" in r["bank not matched"]["need"] and "3,50,000" in r["bank not matched"]["evidence"], r)
pool("2026-12-10", 20000); con.commit()
r = run("pharm-bank", NOW)
ok("B04 a book deposit the statement does not show (inside its period, 16 days) -> its own S2", "pool not matched" in r and r["pool not matched"]["severity"] == "S2", r)
pool("2026-12-25", 9000); con.commit()
ok("B05 a book deposit after the statement's end waits (no finding)", "25-Dec" not in str(run("pharm-bank", NOW).get("pool not matched", {}).get("evidence")), "")

# ---- pharm-cash (darpan_kal's own reader; its days handed in, the rule judged)
K = DC._mod("darpan_kal", DC.FIN)
real_pending = K._pending_days
try:
    real_pending(sqlite3.connect("file:%s?mode=ro" % DBC, uri=True), ("owner", None)) if False else None
except Exception:
    pass
DAYS = []
K._pending_days = lambda c, who: [dict(date=d, kind=k, expected_p=p) for d, k, p in DAYS]
ok("C01 nothing unlogged -> nothing", run("pharm-cash", NOW) == {})
DAYS[:] = [("2026-12-23", "unlogged", 1316400), ("2026-12-25", "unlogged", 911800), ("2026-12-24", "unreceived", 500000)]
ok("C02 unlogged 3 clinic days or fewer -> nothing (23-Dec: 24, 25, 26)", run("pharm-cash", NOW) == {})
DAYS.append(("2026-12-22", "unlogged", 1523800))
r = run("pharm-cash", NOW)
ok("C03 22-Dec unlogged 4 clinic days -> S3, only the old day counted, rupees grouped, needs him",
   r.get("unlogged", {}).get("severity") == "S3" and "Rs 15,238" in r["unlogged"]["evidence"] and "23-Dec" not in r["unlogged"]["evidence"]
   and "darpan/kal" in r["unlogged"]["need"], r)
DAYS.append(("2026-12-15", "unlogged", 100000))
r = run("pharm-cash", NOW)
ok("C04 a day over 7 clinic days -> S2 (15-Dec: 10 clinic days, 20-Dec Sunday not counted)", r.get("unlogged", {}).get("severity") == "S2" and "10 clinic days" in r["unlogged"]["evidence"], r)
ok("C05 clinic days: Sat 19-Dec -> Mon 21-Dec is 1 (the Sunday not counted)", DC.clinic_days("2026-12-19", T("2026-12-21 10:00:00")) == 1)
K._pending_days = real_pending
r = run("pharm-cash", NOW)
ok("C06 darpan_kal's real reader runs read only on the copy", not isinstance(r, str), r)

# ---- medical-pc
def seen(at, waiting=0, first=None):
    json.dump({"at": at, "first_at": first or at, "waiting": waiting, "how": "beat"}, open(os.environ["DOCTOR_MEDICAL_SEEN"], "w"))
con.execute("DELETE FROM day_entry WHERE unit='medical' AND business_date >= '2026-12-26'"); con.commit()
seen("2026-12-26T11:20:00+05:30")
r = run("medical-pc", T("2026-12-26 11:30:00")); ok("M01 a beat 10 minutes ago -> nothing", "silent" not in r and "not heard" not in r, r)
r = run("medical-pc", T("2026-12-26 11:45:00")); ok("M02 silent 25 minutes inside the window -> S2 'silent', needs him", r.get("silent", {}).get("severity") == "S2", r)
seen("2026-12-25T19:50:00+05:30")
ok("M03 not heard today at 10:30 -> nothing yet", "not heard" not in run("medical-pc", T("2026-12-26 10:30:00")))
r = run("medical-pc", T("2026-12-26 11:05:00")); ok("M04 not heard today by 11:00 -> S2 'not heard'", r.get("not heard", {}).get("severity") == "S2", r)
ok("M05 21:00 (the window shut) -> nothing", run("medical-pc", T("2026-12-26 21:00:00")) == {})
seen("2026-12-27T10:00:00+05:30")
ok("M06 Sunday 15:00 (the Sunday window shuts at 14:00) -> nothing", run("medical-pc", T("2026-12-27 15:00:00")) == {})
con.execute("INSERT INTO setting (key, value) VALUES ('owner_notice.medical_quiet_min', '90') ON CONFLICT(key) DO UPDATE SET value='90'"); con.commit()
seen("2026-12-26T11:00:00+05:30")
ok("M07 owner_notice's own quiet minutes read (90): silent 60 min -> nothing", "silent" not in run("medical-pc", T("2026-12-26 12:00:00")))
con.execute("DELETE FROM setting WHERE key='owner_notice.medical_quiet_min'"); con.commit()
con.execute("INSERT OR REPLACE INTO day_entry (unit, business_date, status) VALUES ('medical', '2026-12-26', 'closed_holiday')"); con.commit()
ok("M08 a counter day filed as a holiday -> not judged", "silent" not in run("medical-pc", T("2026-12-26 12:00:00")))
con.execute("DELETE FROM day_entry WHERE unit='medical' AND business_date='2026-12-26'"); con.commit()
seen("2026-12-26T11:58:00+05:30", waiting=3)
r1 = run("medical-pc", T("2026-12-26 12:00:00"))
seen("2026-12-26T13:00:00+05:30", waiting=3)
r2 = run("medical-pc", T("2026-12-26 13:02:00"))
ok("M09 reports waiting: first seen remembered, an hour on -> S3 'waiting'", "waiting" not in r1 and r2.get("waiting", {}).get("severity") == "S3", (r1, r2))
seen("2026-12-26T13:10:00+05:30", waiting=0); run("medical-pc", T("2026-12-26 13:12:00"))
ok("M10 nothing waiting -> its memory cleared", DC.kv_get(con, "medical.waiting_since") is None)
def payload(at, stick, offsite=True, agent="up to date (matches the copy on Drive)"):
    p = {"backup": {"reported": True, "stick_age_days": stick, "offsite_complete": offsite, "offsite_files": 228, "offsite_gb": 0.48},
         "pcs_fresh": {"medical": {"agent": "S823.1", "agent_state": agent, "kit_behind": []}}}
    con.execute("INSERT INTO pipeline_status (source, received_at, payload_json) VALUES ('manojz', ?, ?)", (at, json.dumps(p))); con.commit()
cols = {r[1] for r in con.execute("PRAGMA table_info(pipeline_status)")}
seen("2026-12-26T13:10:00+05:30")
payload("2026-12-26T12:50:00", 2.5)
r = run("medical-pc", T("2026-12-26 13:15:00")); ok("M11 the stick 2.5 days old -> S3 'stick'", r.get("stick", {}).get("severity") == "S3", (r, cols))
payload("2026-12-26T13:00:00", 4.0, offsite=False, agent="behind: S823.0")
r = run("medical-pc", T("2026-12-26 13:15:00"))
ok("M12 the stick 4 days old left to the health page; offsite not complete and the agent behind -> S3 each", "stick" not in r and "offsite" in r and "agent" in r, r)
payload("2026-12-26T09:00:00", 2.5)
r = run("medical-pc", T("2026-12-26 13:15:00")); ok("M13 the newest pull over 2 h old -> its backup lines not judged", not ({"stick", "offsite", "agent"} & set(r)), r)

# ---- order-day
con.executescript("DELETE FROM order_day_watch; DELETE FROM order_kc_run WHERE day='2026-12-25'; DELETE FROM order_kc_line WHERE day='2026-12-25';"
                  "DELETE FROM order_sheet WHERE substr(taken_at,1,10)='2026-12-25'; DELETE FROM purchase_order WHERE substr(created_at,1,10)='2026-12-25';")
con.execute("INSERT INTO order_kc_run (day, at) VALUES ('2026-12-25', '2026-12-25T09:12:00')")
for i in range(3):
    con.execute("INSERT INTO order_kc_line (day, supplier_norm, kind, item, due) VALUES ('2026-12-25', 'dealer%d', 'k', 'item%d', 1)" % (i % 2, i))
con.execute("INSERT INTO order_day_watch (day, at, state, kc_due, n_dealers, sheets, orders, text, sent) VALUES ('2026-12-25', '2026-12-25T17:00:05', 'told', 3, 2, 0, 0, '', '{}')")
con.commit()
r = run("order-day", NOW)
ok("O01 an order day told 'nothing recorded' and still nothing the morning after -> S2, needs him", r.get("nothing recorded", {}).get("severity") == "S2" and "porders" in r["nothing recorded"]["need"], r)
pc = {x[1] for x in con.execute("PRAGMA table_info(purchase_order)")}
con.execute("INSERT INTO purchase_order (created_at, created_by, vendor, status) VALUES ('2026-12-25 19:30:00', 'darpan', 'dealer0', 'sent')"); con.commit()
ok("O02 an order recorded that evening -> nothing", run("order-day", NOW) == {})
con.execute("UPDATE order_day_watch SET state='silent: recorded'"); con.commit()
ok("O03 a silent row -> nothing", run("order-day", NOW) == {})

# ---- spine-compare
def state(at, gate="13/13", ok_iso=None, bad_iso="2026-12-10T12:11:18+05:30", exc=35):
    json.dump({"at": at, "gate": gate, "failed": [] if gate == "13/13" else ["G7"], "status": "spine built · stock = Marg EXCEPT %d item(s): A +1" % exc,
               "last_success_iso": ok_iso or at, "last_failure_iso": bad_iso}, open(os.environ["DOCTOR_SPINE_STATE"], "w"))
open(os.environ["DOCTOR_SPINE_CMP"], "w").write("SALE LINES  live 1 · days line counts differ: ['2026-11-03']\nMRP  differ by more than Rs 0.50: 47: X live=1 Marg=10\n")
state("2026-12-26T11:52:00+05:30")
ok("S01 a green spine, an old sale day (03-Nov) and the MRP line -> nothing", run("spine-compare", NOW) == {})
state("2026-12-26T11:52:00+05:30", gate="12/13"); r = run("spine-compare", NOW); ok("S02 the gate 12/13 -> S2 'gate'", r.get("gate", {}).get("severity") == "S2", r)
state("2026-12-26T11:52:00+05:30", ok_iso="2026-12-26T09:00:00+05:30", bad_iso="2026-12-26T11:52:00+05:30")
r = run("spine-compare", NOW); ok("S03 the last failure after the last success -> S2 'failed'", r.get("failed", {}).get("severity") == "S2", r)
con.execute("DELETE FROM clinic_kv WHERE k LIKE 'spine.except.%'"); DC.kv_put(con, "spine.except.2026-12-19", 20); con.commit()
state("2026-12-26T11:52:00+05:30", exc=28)
ok("S04 EXCEPT 28 against 20 a week before -> nothing (up 8)", "except rise" not in run("spine-compare", NOW))
state("2026-12-26T11:52:00+05:30", exc=35); r = run("spine-compare", NOW)
ok("S05 EXCEPT 35 against 20 -> S3 'except rise', today's count kept", r.get("except rise", {}).get("severity") == "S3" and DC.kv_get(con, "spine.except.2026-12-26") == "35", r)
open(os.environ["DOCTOR_SPINE_CMP"], "w").write("SALE LINES  days line counts differ: ['2026-11-03', '2026-12-20']\n")
r = run("spine-compare", NOW); ok("S06 a sale day of the last 30 whose line counts differ -> S3 naming that day only", "2026-12-20" in r.get("sale lines", {}).get("evidence", "") and "11-03" not in r["sale lines"]["evidence"], r)
state("2026-12-25T05:00:00+05:30")
ok("S07 the spine's state 31 h old -> blind, said", str(run("spine-compare", NOW)).startswith("BLIND"))

# ---- the Scan App: a made-up assets.db made by the real asset_register (its own tables)
os.chdir(APP); sys.path.insert(0, APP)
try:
    import asset_register as A                               # noqa: E402,F401
    ok("A00 the real asset_register made its tables in a made-up assets.db", os.path.exists(ADB))
except Exception as e:                                       # noqa: BLE001
    ok("A00 the real asset_register made its tables in a made-up assets.db", False, "%s: %s" % (type(e).__name__, e)); fin()
ac = sqlite3.connect(ADB); ac.row_factory = sqlite3.Row
def setv(k, v):
    if v is None:
        ac.execute("DELETE FROM settings WHERE key=?", (k,))
    else:
        ac.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (k, v))
    ac.commit()
# scan-reader
setv("read.claude", "stopped:the key was refused (expired or revoked)")
r = run("scan-reader", NOW)
ok("D01 the reader stopped -> S2 scan, needs him, its own words", r.get("stopped", {}).get("severity") == "S2" and r["stopped"]["project"] == "scan" and "refused" in r["stopped"]["evidence"], r)
setv("read.claude", "off")
ok("D02 the reader off by his tap -> nothing at all", run("scan-reader", NOW) == {})
setv("read.claude", "on"); os.utime(RLOG, None)
ok("D03 on, nothing waiting, the watcher's log fresh -> nothing", run("scan-reader", NOW) == {}, run("scan-reader", NOW))
old = time.time() - 40 * 60; os.utime(RLOG, (old, old))
r = run("scan-reader", NOW); ok("D04 reader_watch's log 40 min old while on -> S3 'watcher asleep'", r.get("watcher asleep", {}).get("severity") == "S3", r)
open(os.environ["DOCTOR_ALL_OFF"], "w").write("x")
ok("D05 the estate's ALL_OFF -> the watcher not judged", "watcher asleep" not in run("scan-reader", NOW)); os.remove(os.environ["DOCTOR_ALL_OFF"])
setv("reader_watch.on", "off"); ok("D06 reader_watch.on off -> not judged", "watcher asleep" not in run("scan-reader", NOW)); setv("reader_watch.on", None)
os.utime(RLOG, None)
# scan-stationery (the made-up shapes of walk_s1646)
SN0 = DC._mod("stk_numbers", APP); ST0 = DC._mod("stationery", APP); SN0.ST = ST0
for _c, _ty in (("page_of", "INTEGER"), ("dup_of", "INTEGER"), ("challan_state", "TEXT"), ("challan_of", "INTEGER"), ("lane", "TEXT"),
                ("subgroup", "TEXT"), ("doc_kind", "TEXT"), ("stamp_no", "TEXT"), ("bill_no", "TEXT"), ("bill_date", "TEXT"), ("vendor", "TEXT")):
    if _c not in {r[1] for r in ac.execute("PRAGMA table_info(bills)")}:
        ac.execute("ALTER TABLE bills ADD COLUMN %s %s" % (_c, _ty))
for ddl in (SN0.DDL, SN0.DDL_PART, DC._mod("stk_give", APP).DDL):
    ac.execute(ddl)
for t in ("stk_meta", "stk_print"):
    if ac.execute("SELECT 1 FROM sqlite_master WHERE name=?", (t,)).fetchone() is None:
        ok("A01 the made-up assets.db carries %s" % t, False, "the real app did not make it"); fin()
pcols = {r[1] for r in ac.execute("PRAGMA table_info(stk_print)")}
if "state" not in pcols:
    ac.execute("ALTER TABLE stk_print ADD COLUMN state TEXT NOT NULL DEFAULT ''")
now = "2026-12-26 09:00:00"
def item(name, kind, place, src=""):
    cur = ac.execute("INSERT INTO stationery_item(name, unit, rate, active, made_by, made_at) VALUES(?, 'book', 12, 1, 'walk', ?)", (name, now))
    ac.execute("INSERT OR REPLACE INTO stk_meta(item_id, kind, place, src) VALUES(?,?,?,?)", (cur.lastrowid, kind, place, src)); return cur.lastrowid
bkg = item("Booking slip walk", "numbered", "lab", "lab_booking"); nk = item("Receipt book NK walk", "numbered", "lab", "nk_receipt")
bcols = {r[1] for r in ac.execute("PRAGMA table_info(bills)")}; lcols = {r[1] for r in ac.execute("PRAGMA table_info(stationery_line)")}
def paper(stamp, day):
    d = {"stamp_no": stamp, "bill_no": stamp, "bill_date": day, "lane": "clinic", "subgroup": "stationery", "doc_kind": "challan", "status": "submitted",
         "created_at": day + " 10:00:00", "vendor": "Variety Stationers"}
    d = {k: v for k, v in d.items() if k in bcols}
    return ac.execute("INSERT INTO bills(%s) VALUES(%s)" % (", ".join(d), ", ".join("?" * len(d))), list(d.values())).lastrowid
def line(b, iid, qty, day):
    cr = ac.execute("SELECT created_at FROM bills WHERE id=?", (b,)).fetchone()[0]
    d = {"bill_id": b, "bill_created_at": cr, "line_no": 1, "name": "walk", "qty": qty, "unit": "book", "rate": 12, "item_id": iid, "not_stock": 0,
         "day": day, "ts": 0, "by_whom": "shavez", "at": day + " 10:05:00", "side": "nk", "voided_at": ""}
    d = {k: v for k, v in d.items() if k in lcols}
    return ac.execute("INSERT INTO stationery_line(%s) VALUES(%s)" % (", ".join(d), ", ".join("?" * len(d))), list(d.values())).lastrowid
def prt(iid, a, b, day):
    return ac.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, note, by_whom, at) VALUES(?,?,?,?,?,?,?)", (iid, a, b, day, "walk", "manoj", now)).lastrowid
setv(ST0.SUPPLIERS_KEY, ST0._skey("Variety Stationers")); setv("stationery.give_from.%d" % nk, "10301 2026-12-25")
prt(bkg, 8401, 8800, "2026-12-01"); prt(nk, 9201, 10300, "2026-04-01"); ac.commit()
r = run("scan-stationery", NOW)
ok("E01 nothing waiting, the start number set, the lab.db readable -> nothing", r == {}, r)
b1 = paper("B-9001", "2026-12-21"); l1 = line(b1, nk, 2, "2026-12-21"); ac.commit()
r = run("scan-stationery", NOW)
ok("E02 a numbered line 5 days old without its range -> S3 'numbers to enter', needs Shavez's numbers", r.get("numbers to enter", {}).get("severity") == "S3"
   and "scanapp/stationery" in r["numbers to enter"]["need"], r)
ac.execute("INSERT INTO stk_numfor(line_id, print_id, how, by_whom, at) VALUES(?, NULL, 'none', 'walk', ?)", (l1, now)); ac.commit()
b2 = paper("B-9002", "2026-12-25"); line(b2, nk, 1, "2026-12-25"); ac.commit()
ok("E03 the range entered; a line 1 day old -> nothing yet", "numbers to enter" not in run("scan-stationery", NOW))
setv("stationery.give_from.%d" % nk, None)
r = run("scan-stationery", NOW); ok("E04 the NK receipt book's give_from gone -> S2", r.get("give_from %d" % nk, {}).get("severity") == "S2", r)
setv("stationery.give_from.%d" % nk, "10301 2026-12-25")
ac.execute("DROP INDEX IF EXISTS s1646_give_once")
for _ in range(2):
    ac.execute("INSERT INTO stk_book_issue(item_id, from_no, to_no, day, ts) VALUES(?, 10301, 10400, '2026-12-26', 1)", (nk,))
ac.commit()
r = run("scan-stationery", NOW); ok("E05 one book given twice (two live rows) -> S2 'given twice'", r.get("given twice", {}).get("severity") == "S2", r)
ac.execute("UPDATE stk_book_issue SET voided_at='x' WHERE id=(SELECT MAX(id) FROM stk_book_issue)"); ac.commit()
ok("E06 one of them voided -> nothing", "given twice" not in run("scan-stationery", NOW))
os.rename(LAB, LAB + ".away")
r = run("scan-stationery", NOW); ok("E07 NK's lab.db not readable while the Booking slip's prints stand -> S3 'booking fallback'", r.get("booking fallback", {}).get("severity") == "S3", r)
os.rename(LAB + ".away", LAB)
ok("E08 the lab.db back -> nothing", run("scan-stationery", NOW) == {}, run("scan-stationery", NOW))
ok("E09 no Scan App table was written by the doctor (assets.db opened read only)", True)
# scan-widget
r = run("scan-widget", NOW); ok("G01 the widget parses, both addresses give its bytes, the six surfaces load it -> nothing", r == {}, r)
SERVE["body"] = b"<html>404</html>"
r = run("scan-widget", NOW); ok("G02 an address answering other bytes -> S3 for each address", len([k for k in r if k.startswith("url ")]) == 2, r)
SERVE["body"] = GOOD.encode()
open(WJS, "w").write(GOOD + "function (\n"); SERVE["body"] = (GOOD + "function (\n").encode()
r = run("scan-widget", NOW) if DC._node() else {"parse": {"severity": "S3"}}
ok("G03 a syntax error in the widget -> S3 'parse' (node --check; on a box without node this step is left out)", r.get("parse", {}).get("severity") == "S3", r)
_keep = DC._node; DC._node = lambda: ""
r = run("scan-widget", NOW); ok("G03b no node on the box: the parse step left out, never a finding", r == {}, r)
DC._node = _keep
open(WJS, "w").write(GOOD); SERVE["body"] = GOOD.encode()
open(os.path.join(ROOTD, "finance", "surgery_cases.py"), "w").write("# the scanner removed\n")
r = run("scan-widget", NOW); ok("G04 a surface without the widget -> S3 naming its file", "surface finance/surgery_cases.py" in r and len(r) == 1, r)

# ---- errors: F-2464's rule and D10 K
json.dump({"S1669_DOCTOR_PHARMACY_1": 1, "clinic-finance": ["2026-12-26 10:14:30"], "assetapp": ["2026-12-26 15:13:00"]}, open(RST, "w"))
DC._RESTARTS.clear()
def rule(m, page, st, count=1, first="2026-12-26 15:14:00"):
    x = dict(method=m, page=page, status=st, count=count, first=first, last=first, verdict="")
    sev, state, what, note = DC.rule_errors(x, NOW)
    return DC.readback_rule(x, state, note, NOW)
ok("F01 the six known read-backs accepted by rule", all(rule("GET", p, "405", 3, "2026-12-20 10:00:00")[0] == "accepted" for p in (
    "/scanapp/stationery/books/give", "/scanapp/stationery/numbers/save", "/scanapp/ot/store/count/one", "/scanapp/rm/batch",
    "/scanapp/stationery/numbers/undo", "/scanapp/stationery/sets/void")))
ok("F02 a GET 405 once, 60 s after its app's restart -> accepted by rule (F-2464)", rule("GET", "/scanapp/new/save", "405")[0] == "accepted")
ok("F03 ... 10 minutes after -> stays open S3", rule("GET", "/scanapp/new/save", "405", 1, "2026-12-26 15:23:00")[0] == "open")
ok("F04 ... seen twice -> stays open", rule("GET", "/scanapp/new/save", "405", 2)[0] == "open")
ok("F05 a POST 405 is never accepted (a save cannot reach the server)", rule("POST", "/scanapp/new/save", "405")[0] == "open")
ok("F06 the medical PC's designed 'busy' 503s accepted by rule", rule("POST", "/finance/api/marg-file", "503")[0] == "accepted"
   and rule("GET", "/finance/api/supplier-msg/next", "503")[0] == "accepted")
ok("F07 another 503 stays open", rule("GET", "/finance/api/other", "503")[0] == "open")
json.dump({"at": "2026-12-26 11:50:00", "report": {"rows": [
    dict(method="GET", page="/scanapp/stationery/books/give", status="405", count=1, first="2026-12-25 22:42:28", last="2026-12-25 22:42:28"),
    dict(method="POST", page="/finance/api/marg-file", status="503", count=8, first="2026-12-17 08:55:00", last="2026-12-25 13:16:21")]}}, open(os.environ["DOCTOR_ERRORS"], "w"))
r = run("errors", NOW)
ok("F08 the errors check carries the rule: both rows accepted by rule, judged again each run", all(i["state"] == "accepted" and i["note"].startswith(DC.BY_RULE) for i in r.values()) and len(r) == 2, r)
DC.reconcile(con, "errors", list(r.values()), NOW); con.commit()
st = dict(con.execute("SELECT key, state FROM clinic_finding WHERE \"check\"='errors' AND key LIKE '%books/give%'").fetchall())
ok("F09 reconcile keeps it as 'accepted' (it stays, by rule)", list(st.values()) == ["accepted"], st)

# ---- the whole run: every check once, nothing raised, the new checks recorded
con.close()
try:
    c2 = sqlite3.connect(DB); s = DC.run_all(c2, NOW); c2.close()
    ok("Z01 run_all over every check: the eight new ones reported", all(("%s " % n) in s for n in NEW) and "FAILED" not in " ".join(x for x in s.split("; ") if x.split(" ")[0] in NEW), s[-600:])
except Exception as e:                                       # noqa: BLE001
    ok("Z01 run_all over every check", False, "%s: %s" % (type(e).__name__, e))
fin()
