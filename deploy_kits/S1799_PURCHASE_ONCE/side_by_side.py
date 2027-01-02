"""side_pa.py FOLDER ASSETS OUT.json -- every page, door and function of purchase_app.py on a copy of the night's database (FOLDER/finance.db)."""
import sys, os, json, re, sqlite3, time, traceback
R, AS, OUT, PART = sys.argv[1:5]; os.chdir(R); sys.path[:0] = [R, R + "/spine"]; DB = R + "/finance.db"
os.environ.update(SPINE_DB=R + "/spine/spine.db", FINANCE_DB=DB, ASSETS_DB=AS)
import datetime as dt
import socket
def _shut(self, a): raise OSError("the walk speaks to nobody")
socket.socket.connect = _shut; socket.socket.connect_ex = lambda self, a: 111
import purchase_app as PA
from flask import Flask, g
USER = {"u": "manoj"}; ROLE = {"manoj": ["checker"], "shavez": ["maker"], "darpan": ["maker"], "amir": ["viewer"]}
app = Flask("x")
def db():
    if "cx" not in g: g.cx = sqlite3.connect(DB, timeout=30); g.cx.row_factory = sqlite3.Row
    return g.cx
@app.teardown_appcontext
def bye(e):
    c = g.pop("cx", None)
    if c: c.close()
def req(*roles, unit=None):
    r = ROLE[USER["u"]]
    if roles and not set(roles) & set(r): return None, (json.dumps(dict(ok=False, error="role")), 403)
    return dict(user=USER["u"], username=USER["u"], name=USER["u"], roles=r), None
PA.init(app, db, req, unit="medical", assets_db=AS, marg_token="tok")
c = app.test_client(); O = {}; T = {}
DAY = dt.date.today().isoformat()
def n(t):
    t = re.sub(DAY + r"[T ]\d\d:\d\d(:\d\d(\.\d+)?)?(\+05:30)?", "<t>", t); t = re.sub(r"\b\d\d:\d\d IST", "<h> IST", t); return re.sub(r"\b[6-9]\d{9}\b", "<m>", t)
def call(k, u, **kw):
    post = kw.pop("post", 0); t0 = time.time()
    try:
        r = (c.post if post else c.get)(u, **kw)
        b = r.get_data(); b = b.decode("utf-8") if not r.mimetype or "text" in r.mimetype or "json" in r.mimetype else "bytes %s" % (len(b) // 400)
        O[k] = "%d %s %s" % (r.status_code, r.headers.get("Location", ""), n(b))
    except Exception as e: O[k] = "RAISED %r" % e
    T[k] = round(time.time() - t0, 2)
def dump(k):
    x = sqlite3.connect(DB)
    for (t,) in x.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
        if t.startswith(("purchase_", "s1189", "s749", "s750", "s1020", "pharm_alert", "bws", "scan_gayab", "s1253", "setting", "supplier_msg", "s740", "s738", "sj_")):
            O["db:%s:%s" % (k, t)] = [n(repr(tuple(r))) for r in x.execute('SELECT * FROM "%s"' % t)]
    x.close()
def fn(k, f):
    with app.test_request_context("/finance/purchase/"):
        try: r = f(db())
        except Exception as e: r = "RAISED %r" % e
        def clean(o):
            if isinstance(o, sqlite3.Row): return {q: clean(o[q]) for q in o.keys()}
            if isinstance(o, dict): return {str(q): clean(v) for q, v in sorted(o.items(), key=lambda z: str(z[0]))}
            if isinstance(o, (list, tuple)): return [clean(v) for v in o]
            if isinstance(o, set): return sorted(map(str, o))
            return o if isinstance(o, (int, float, str, type(None))) else str(o)
        O["fn:" + k] = n(json.dumps(clean(r), ensure_ascii=False, default=str))
M = ("2026-08", "2026-10", "2026-11", "2026-12", "2027-01"); P = "/finance/purchase"
x = sqlite3.connect(DB)
if PART != "live": x.executemany("INSERT OR IGNORE INTO order_scan_tie (order_id, asset_bill_id, stamp, scan_at, tied_at, how, arrived) VALUES (?,?,?,?,?,?,?)",
    [(100 + i, r[0], "", "", "", "walk", "") for i, r in enumerate(sqlite3.connect(AS).execute("SELECT id FROM bills WHERE id > 535 AND id % 2 = 0").fetchall())])
x.commit(); x.close()
fn("rematch", lambda cx: PA._rematch(cx)); fn("rematch again", lambda cx: PA._rematch(cx, "walk")); dump("rematch")
def all_pages(tag, who=("manoj", "shavez", "darpan", "amir")):
    for u in who:
        USER["u"] = u; t = tag + u + " "
        for p in ("/", "/page/hub", "/page/pay", "/page/cheques", "/page/orders", "/page/staff", "/page/book", "/page/salts", "/page/sarvam", "/page/items", "/page/ledger", "/salts.xlsx", "/salts.pdf",
                  "/page/scans?legacy=1", "/api/healthz", "/api/scan-files/today.zip", "/api/scan-file/500"): call(t + p, P + p)
        for m in M:
            for p in ("/page/pay/%s", "/page/month/%s", "/page/cheques/%s", "/page/scans?month=%s", "/page/check?month=%s", "/page/pay/%s/letter", "/page/pay/%s/pack", "/page/pay/%s/pack?print=1", "/page/pay/%s/advice.xlsx",
                      "/page/items?month=%s", "/page/ledger?month=%s", "/page/sarvam?month=%s"): call(t + p % m, P + p % m)
            call(t + "bill-lines " + m, P + "/api/bill-lines?month=" + m + "&id=780")
        call(t + "ledger", P + "/page/ledger/KEDARPHARMACEUTICAL"); call(t + "bad", P + "/page/scans?month=junk")
if PART == "pages": all_pages("1 ")
if PART == "live": all_pages("1 ", ("manoj", "shavez"))
if PART in ('fns', 'live'):
    fns = {"gate": PA._lock_gate, "rows": PA._pay_rows, "sets": PA._line_sets, "undated": PA._undated_lines, "summary": PA._month_summary, "status": PA._month_status}
    for m in M:
        fn("sets " + m, lambda cx: {str(k): v for k, v in PA._line_sets(cx, m).items()}); fn("undated " + m, lambda cx: PA._undated_lines(cx, m)); fn("rows " + m, lambda cx: PA._pay_rows(cx, m)[1])
        fn("gate " + m, lambda cx: PA._lock_gate(cx, m, PA._month_summary(cx, m))); fn("sarvam " + m, lambda cx: PA._s446_sarvam_text(m, PA.sarvam_summary(cx, m)))
    fn("bank", PA._vendor_bank); fn("lines", PA.sarvam_lines); fn("review", PA.s1189_review); fn("plan", lambda cx: PA.reorder_plan(cx) if PA.reorder_plan.__code__.co_argcount == 1 else None)
    fn("pace", lambda cx: PA._pace(cx, PA._latest_snapshot(cx)[1], dt.date.today()))
    fn("dates", lambda cx: [PA._date_for_line(cx, r[0], r[1], o, a, b) for r in cx.execute("SELECT supplier_norm, bill_no FROM purchase_bill ORDER BY id DESC LIMIT 200").fetchall()
                            for o in (None, "2026-10-05") for a, b in ((None, None), ("2026-12-01", "2026-12-31"), ("2026-08-01", "2026-08-31"))] + [PA._date_for_line(cx, None, "502", None, "2026-08-01", "2026-08-31")])
def redate(cx):
    cx.execute("UPDATE purchase_line SET bill_date=NULL WHERE id % 7 = 0"); cx.execute("UPDATE purchase_line SET supplier_norm=NULL WHERE id % 11 = 0"); cx.execute("UPDATE purchase_line SET bill_date='2026-07-09' WHERE id % 13 = 0")
    PA._redate_lines(cx); cx.commit(); return [list(r) for r in cx.execute("SELECT id, supplier_norm, bill_date, month, cur FROM purchase_line")]
# ---- the doors; then a month opened again and a dealer's credits by rule B, and the pages once more
if PART == 'doors':
    USER["u"] = "manoj"; J = lambda k, p, **b: call(k, P + p, post=1, json=b)
    x = sqlite3.connect(DB); bills = [r[0] for r in x.execute("SELECT id FROM purchase_bill WHERE bill_date LIKE '2026-12%' ORDER BY id LIMIT 6")]
    pair = x.execute("SELECT l.asset_bill_id, l.bill_id FROM purchase_scan_link l JOIN purchase_bill b ON b.id = l.bill_id WHERE b.month = '2026-12' ORDER BY l.bill_id LIMIT 4").fetchall()
    def rows_of(typ, month):
        m = x.execute("SELECT md5, period_from, period_to FROM purchase_export WHERE type=? AND superseded_by IS NULL AND period_from LIKE ? ORDER BY export_stamp DESC LIMIT 1", (typ, month + "%")).fetchone()
        y = sqlite3.connect(DB); y.row_factory = sqlite3.Row
        q = "SELECT * FROM purchase_line WHERE source_md5=? ORDER BY id" if "ITEM" in typ else "SELECT * FROM purchase_bill WHERE ? IN (bw_md5, sw_md5) ORDER BY id"
        return (m, [dict(r) for r in y.execute(q, (m[0],))]) if m else (None, [])
    IT = [t for (t,) in x.execute("SELECT DISTINCT type FROM purchase_export WHERE superseded_by IS NULL AND period_from LIKE '2026-12%' ORDER BY type")]
    PUSH = {typ: rows_of(typ, "2026-12") for typ in IT}; x.close(); O["types"] = str([(k, len(v[1])) for k, v in PUSH.items()])
    J("d finalise dec", "/api/finalise", month="2026-12"); J("d letter dec", "/api/pay-letter", month="2026-12", date_text="1 Jan", cheque_no="115", signatory="X"); J("d reopen nov", "/api/reopen", month="2026-11", reason="walk")
    J("d letter nov shut", "/api/pay-letter", month="2026-11", date_text="1", cheque_no="1", signatory="X"); J("d cheque aug", "/api/cheque", month="2026-08", vendor_norm="KEDAR PHARMACEUTICAL", cheque_no="998877", amount="100", cheque_date="02-09-2026", payee="K", bank="B")
    call("d pay nov open", P + "/page/pay/2026-11"); call("d pack nov open", P + "/page/pay/2026-11/pack?print=1"); call("d letter nov open", P + "/page/pay/2026-11/letter"); call("d advice nov open", P + "/page/pay/2026-11/advice.xlsx")
    J("d payline", "/api/pay-line", month="2026-12", vendor_norm="KEDAR PHARMACEUTICAL", carry_fwd="120", paid="50", note="n"); J("d payline2", "/api/pay-line", month="2026-12", vendor_norm="KEDAR PHARMACEUTICAL", carry_fwd_p=12000, paid_p=100)
    J("d verdict", "/api/verdict", bill_id=bills[0], verdict="WRONG", wrong_amount="100", reason="w"); J("d verdict2", "/api/verdict", bill_id=bills[1], verdict="CORRECT"); J("d payverify", "/api/pay-verify", month="2026-12")
    J("d nopaper", "/api/s454/nopaper", bill=bills[2], accept=1); J("d rematch", "/api/rematch"); J("d decide", "/api/s736/decide", scan=pair[0][0], bill=pair[0][1], decision="reception"); J("d confirm", "/api/s749/confirm", bill=bills[3], decision="confirm")
    J("d unpair", "/api/s749/unpair", scan=pair[1][0], bill=pair[1][1]); call("d pick", P + "/api/s749/pick?scan=%d&bill=%d" % pair[1]); J("d pair", "/api/s749/pair", scan=pair[1][0], bill=pair[2][1]); J("d rematch2", "/api/rematch")
    J("d bws", "/api/bws/act", id=1, do="accept", month="2026-12"); J("d release", "/api/s1020/release", month="2026-12", sup="ESS KAY AGENCIES EXTN"); J("d answer", "/api/s750/answer", month="2026-11", dealer="KEDAR PHARMACEUTICAL", decision="accept", amount_p=100)
    J("d order", "/api/order", action="create", vendor="KEDAR PHARMACEUTICAL", lines=[dict(item="TYCOB FORTE", packs=1, pack_size=10)]); J("d book", "/api/book", action="add", vendor="WALK PHARMA"); J("d correct", "/api/s855/correct", bill=bills[0])
    TK = {"X-Finance-Marg": "tok"}
    call("d vendors", P + "/api/vendors", post=1, json=dict(pairs=[], marg_items=[]), headers=TK); call("d feed", P + "/api/feed", post=1, json=dict(host="w", state="ok"), headers=TK)
    for i, (typ, (m, rs)) in enumerate(PUSH.items()):
        for v in (0, 1):
            out = []
            for a, r in enumerate(rs):
                q = dict(r)
                if "ITEM" in typ: q["supplier"] = "" if (v and a % 5 == 0) else q.get("supplier_norm") or ""; q["bill_date"] = None if (v and a % 3 == 0) else q["bill_date"]
                elif v and a == 3: q["supplier"] = "DEEPAM PHARMA"
                elif v and a == 4: q["bill_date"] = "2026-11-28"
                if not (v and a == 7): out.append(q)
            call("d push %s %d" % (typ, v), P + "/api/push", post=1, headers=TK, json=dict(type=typ, md5="%032x" % (900 + 10 * i + v), period_from=m[1], period_to=m[2], export_stamp="20270102-0%d0%d00" % (3 + i, v), rows=out, file="walk"))
    dump("doors"); all_pages("2 ", ("manoj",)); USER["u"] = "manoj"
if PART == 'rules':
    x = sqlite3.connect(DB); x.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('purchase.return_rule', 'b')"); x.commit(); x.close()
    real = PA._s454_sr().s1017_rule_b; PA._s454_sr().s1017_rule_b = lambda *a, **k: True
    for m in M: call("b pay " + m, P + "/page/pay/" + m); fn("b rows " + m, lambda cx: PA._pay_rows(cx, m)[1])
    PA._s454_sr().s1017_rule_b = lambda *a, **k: False
    PA._s454_sr().s1020_sheet_words = lambda cx, m: {"KEDARPHARMACEUTICAL": ["Rs 5 (made up)"], "ESSKAYAGENCIESEXTN": ["Rs 6", "Rs 7"]}
    for m in M[2:]: call("a pay " + m, P + "/page/pay/" + m); call("a pack " + m, P + "/page/pay/%s/pack" % m)
    PA._s454_sr().s1017_rule_b = real
    fn("redate", redate)
    x = sqlite3.connect(DB); x.execute("DELETE FROM purchase_scan_link"); x.execute("DELETE FROM purchase_scan_state"); x.execute("UPDATE purchase_bill SET scan_bill_id=NULL"); x.execute("DELETE FROM purchase_month WHERE month >= '2026-11'"); x.commit(); x.close()
    fn("rematch from nothing", lambda cx: PA._rematch(cx)); dump("nothing"); USER["u"] = "manoj"
    for m in M: call("n check " + m, P + "/page/check?month=" + m); call("n scans " + m, P + "/page/scans?month=" + m)
    # ---- the pass with a switch off, and with a reading that fails
    x = sqlite3.connect(DB); x.execute("UPDATE setting SET value='0' WHERE key='purchase.second_scan_rule'"); x.execute("DELETE FROM purchase_scan_link WHERE bill_id % 3 = 0"); x.commit(); x.close()
    fn("rematch off", lambda cx: PA._rematch(cx)); dump("rule off")
    bm = PA._s726_bill_months; PA._s726_bill_months = lambda: 1 / 0
    x = sqlite3.connect(DB); x.execute("DELETE FROM purchase_scan_link WHERE bill_id % 2 = 0"); x.commit(); x.close()
    fn("rematch no context", lambda cx: PA._rematch(cx)); dump("no context"); PA._s726_bill_months = bm
json.dump(dict(O=O, T=T), open(OUT, "w"), ensure_ascii=False)
print(len(O), "answers;", sum(v.startswith("200") for k, v in O.items() if isinstance(v, str)), "pages 200; raised", sum(isinstance(v, str) and v.startswith(("RAISED", '"RAISED')) for v in O.values()), "| links", len(O["db:rematch:purchase_scan_link"]), "state", len(O["db:rematch:purchase_scan_state"]))
