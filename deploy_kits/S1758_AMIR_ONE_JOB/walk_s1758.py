#!/usr/bin/env python3
"""walk_s1758.py -- S1758_AMIR_ONE_JOB on a COPY. usage: --fin <finance folder with the new files> --db <copy of finance.db> --spine <spine.db>
[--day yyyy-mm-dd] [--dump dir].  First the copy's own facts of today, read only; then one made-up visit (made-up bills, batches, closings,
write-offs), tap by tap, through the page's own two routes.  Last line RESULT n/n."""
import datetime as _d, os, re, shutil, sqlite3, sys, html as H
A = dict(zip(sys.argv[1::2], sys.argv[2::2])); FIN, DB, SP = (os.path.abspath(A[k]) for k in ("--fin", "--db", "--spine")); sys.dont_write_bytecode = True
os.environ.update(FINANCE_DB=DB, SPINE_DB=SP); sys.path.insert(0, FIN); sys.path.insert(0, FIN + "/spine")
con = sqlite3.connect(DB, timeout=60); con.row_factory = sqlite3.Row
from flask import Flask
import amir_day as AD
CLK = [_d.datetime.fromisoformat((A.get("--day") or _d.datetime.now(AD.IST).date().isoformat()) + "T09:00:00")]
LIVE = SP; TMP = os.path.dirname(DB)
class DT(_d.datetime):
    @classmethod
    def now(cls, tz=None):
        x = CLK[0]; CLK[0] = x + _d.timedelta(seconds=2); y = cls(x.year, x.month, x.day, x.hour, x.minute, x.second); return y.replace(tzinfo=tz) if tz else y
AD.datetime = DT
try:
    import amir_page as AP, amir_vouchers as AV
    AP.datetime = DT; AV.now = lambda: DT.now().replace(microsecond=0)
except ImportError: AP = AV = None
DAY = CLK[0].date().isoformat(); ME = {"username": "amir", "roles": ["viewer"]}
app = Flask("walk"); AD.init(app, lambda: con, lambda *a, **k: (dict(ME), None)); W = app.test_client()
import purchase_app
def bill(i, sup, d): return dict(id=i, stamp="B-%d" % i, supplier=sup, bill_no="T%d" % i, bill_date=d, created_at=DAY + "T08:00:00", scan_ddmm="", who="", today=False)
ok = n = 0
def T(name, f):
    global ok, n
    n += 1
    try: v, why = f(), ""
    except Exception as e:                                                                        # noqa: BLE001
        import traceback; tb = traceback.extract_tb(e.__traceback__)[-1]; v, why = False, "  [%s: %s @%s:%s]" % (type(e).__name__, str(e)[:140], os.path.basename(tb.filename), tb.lineno)
    ok += bool(v); print(("ok    " if v else "FAIL  ") + name + why)
def page(tag=""):
    r = W.get("/finance/amir", follow_redirects=True); h = r.get_data(as_text=True)
    if tag and A.get("--dump"): os.makedirs(A["--dump"], exist_ok=True); open(os.path.join(A["--dump"], tag + ".html"), "w").write(h)
    return h
def title(h=None): m = re.search(r"<h1[^>]*>(.*?)</h1>", h if h is not None else page()); return re.sub("<[^>]+>", "", m.group(1)) if m else ""
def key(h): m = re.search(r"name=key value='([^']*)'", h); return H.unescape(m.group(1)) if m else ""
def tap(v): h = page(); CLK[0] += _d.timedelta(minutes=1); return W.post("/finance/amir/job", data={"key": key(h), "v": v}).status_code == 303
def q(s, *a): r = con.execute(s, a).fetchone(); return r[0] if r else None
def text(h): return re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", re.sub("<(style|script).*?</\\1>", "", h, flags=re.S)))
def export(kinds=("ITEMWISE", "BILLWISE"), first=None, last=None):
    CLK[0] += _d.timedelta(minutes=2); t = CLK[0]
    for k in kinds:
        cols = [r[1] for r in con.execute("PRAGMA table_info(purchase_export)")]
        row = dict(con.execute("SELECT * FROM purchase_export WHERE type=? ORDER BY received_at DESC LIMIT 1", (k,)).fetchone())
        row.update(md5="%s%s" % (k, t.strftime("%H%M%S")), received_at=t.isoformat(), export_stamp=t.strftime("%Y%m%d-%H%M%S"), period_from=first or DAY[:8] + "01", period_to=last or DAY, superseded_by=None)
        row.pop("id", None); row = {a: b for a, b in row.items() if a in cols}
        con.execute("INSERT INTO purchase_export (%s) VALUES (%s)" % (",".join(row), ",".join("?" * len(row))), list(row.values()))
    con.commit(); CLK[0] += _d.timedelta(minutes=1)
# ---- the copy's own facts, before anything is made up
def real():
    import contextlib, io
    e = io.StringIO()
    with contextlib.redirect_stderr(e), app.test_request_context("/finance/amir"):
        S = AD.state(con, DAY, "amir", light=True); S.ticks.setdefault(1, dict(done_at=DAY + " 08:00:00", note="punched")); AP.ensure(con)
        J, late, R = AP.jobs(con, S, DAY); hs = [AP.screen([j], [], {}, DAY, 1) for j in J]
        AP.preview(con, S, DAY)
    bad = [x for x in e.getvalue().splitlines() if "amir_page" in x or "amir_vouchers" in x]
    if bad: raise ValueError(bad[0])
    return all(h.count("<h1") == 1 for h in hs)
T("today's own facts draw without a miss", real)
def lines():
    """every voucher line of today, against Marg's own batches: the ISSUE batch holds it, a pair's two sides are equal, the batches tie"""
    s = sqlite3.connect("file:%s?mode=ro" % LIVE, uri=True); B, _p = AV.batches(con, s); M = AV.model(con, s, DAY)
    for l in M["issue"]: assert B[l["k20"]]["b"].get(l["batch"], 0) >= l["units"] > 0, "ISSUE " + l["item"]
    for l in M["receive"]:
        import json; assert B[l["k20"]]["ok"] and B[l["k20"]]["b"][l["batch"]] == -l["units"] and sum(u for _b, u in json.loads(l["ref"])) in (0, l["units"]), "RECEIVE " + l["item"]
    return True
T("today's own voucher lines agree with Marg's batches", lines)
# ---- the made-up visit
con.execute("DELETE FROM amir_step_log WHERE day>=?", (DAY,))
for k in ("ITEMWISE", "BILLWISE"):                              # today's own exports out of the way, one kept to copy from
    x = con.execute("SELECT rowid FROM purchase_export WHERE type=? ORDER BY received_at DESC LIMIT 1", (k,)).fetchone()[0]
    con.execute("UPDATE purchase_export SET received_at='2020-01-01T00:00:00', period_from='2020-01-01', period_to='2020-01-02' WHERE type=? AND (rowid=? OR substr(received_at,1,10)>=?)", (k, x, (_d.date.fromisoformat(DAY) - _d.timedelta(days=40)).isoformat()))
con.execute("DELETE FROM mi_file WHERE type='BATCH_STOCK' AND substr(received_at,1,10)>=?", (DAY,))
SC = []; purchase_app.scans_for_amir = lambda c: dict(list=[dict(x) for x in SC], held=[], ok=True)
FIX = [dict(kind="less", bill_id=1, supplier="SHIVAAZ FORMULATIONS", bill_no="4364", date=DAY, month=DAY[:7], scan=None, marg_p=100, paper_p=100, diff_p=0, s1436_why="TRAMAVIN GEL: Free: bill par 5, Marg mein 4. Scan saaf nahi: CROCAL")]
MARKS = []; S0 = AD.state
def made(cx, day, *a, **k):
    S = S0(cx, day, *a, **k)
    S.s738, S.s738_ok, S.s740, S.s740_no, S.s750, S.s1253_gayab, S.s1256_register, S.rates, S.expiry, S.s864 = [dict(x) for x in FIX], True, [], set(), [], [], [], [], [], []
    S.s1007, S.jobs, S.neft_ok = [dict(x) for x in MARKS], dict(S.jobs or {}, jobs=[]), {"2026-11": True}
    S.s1733 = [] if con.execute("SELECT 1 FROM amir_marg_pay WHERE month='2026-11'").fetchone() else [("2026-11", 34868100, "2026-12-17")]
    return S
def facts():
    """made-up batches, closings and write-offs, in the copy's own tables"""
    global SP
    con.execute(AD.S1733_DDL); con.execute("DELETE FROM amir_marg_pay"); con.execute("DELETE FROM stock_desk_action WHERE kind='writeoff'")
    s0 = sqlite3.connect("file:%s?mode=ro" % LIVE, uri=True); SP = os.path.join(TMP, "spine_made.db")
    if os.path.exists(SP): os.remove(SP)
    s = sqlite3.connect(SP)
    for t in ("sp_close", "sp_sale_line", "sp_sale_bill", "sp_alias", "sp_move"): s.execute(s0.execute("SELECT sql FROM sqlite_master WHERE name=?", (t,)).fetchone()[0])
    y = (_d.date.fromisoformat(DAY) - _d.timedelta(days=1)).isoformat(); old = (_d.date.fromisoformat(DAY) - _d.timedelta(days=38)).isoformat()
    con.execute("DELETE FROM stock_batch_now"); run = con.execute("SELECT MAX(id) FROM stock_expiry_run").fetchone()[0]
    con.execute("UPDATE stock_expiry_run SET export_name=? WHERE id=?", ("B__%s__%s-083000__x" % (y, DAY.replace("-", "")), run))
    for it, L in {"CHEXID D": [("AFW08AD8", "2028-05", -4), ("AFNDBADB", "2028-05", 1), ("AFW15ADB", "2028-07", 195)], "NORTIMER TAB": [("24006", "2027-04", 62)],
                  "PANTAVIN 40": [("JT1", "2027-04", 400)], "SOLO MINUS": [("Z1", "2027-04", -4)]}.items():
        for b, x, u in L:
            con.execute("INSERT INTO stock_batch_now (run_id, at, as_on, sales_after, sales_to, k20, item, batch, expiry, units, printed, sold, bought, new, pack, packing) VALUES (?,?,?,?,?,?,?,?,?,?,?,0,0,0,10,'1*10')", (run, DAY + "T08:55:00", y, y, y, it, it, b, x, u, u))
        s.execute("INSERT INTO sp_close VALUES (?,?,?,'made')", (y, it, sum(u for _b, _x, u in L)))
    s.execute("INSERT INTO sp_move VALUES ('PANTAVIN 40', ?, 'SALE', -10, 'made')", (y,)); s.commit(); s.close()
    cols = [r[1] for r in con.execute("PRAGMA table_info(stock_of_record)")]
    for i, (it, marg, shelf, u) in enumerate((("NORTIMER TAB", 62, 2, 60), ("PANTAVIN 40", 400, 380, 20))):
        con.execute("DELETE FROM stock_of_record WHERE item=? OR k20=?", (it, it)); con.execute("DELETE FROM stock_point WHERE upper(item_norm)=?", (it,))
        r = dict(item=it, k20=it, pack=10, marg_units=marg, marg_closing=marg, shelf_units=shelf, waiting_units=0, gap_units=shelf - marg, forms_json="[]")
        con.execute("INSERT INTO stock_of_record (%s) VALUES (%s)" % (",".join(k for k in r if k in cols), ",".join("?" for k in r if k in cols)), [v for k, v in r.items() if k in cols])
        con.execute("INSERT INTO stock_point (item_norm, item, at, qty_units, source, status) VALUES (?,?,?,?,'darpan','settled')", (it, it, old + "T10:00:00", shelf))
        k = "S969:wo:%s:1:MADE-%s" % (old, it.replace(" ", "-")); con.execute("INSERT INTO amir_job (key, kind, subject, created_at) VALUES (?,'tap',?,?)", (k, it, old))
        con.execute("INSERT INTO stock_desk_action (kind, item, item_norm, pack, units, job_key, day, at) VALUES ('writeoff',?,?,10,?,?,?,?)", (it, it, u, k, old, old))
    con.commit(); os.environ["SPINE_DB"] = SP
if AP:
    CASE = dict(asked=[], enter=[]); AP._scan_asks = lambda c: (CASE["asked"], CASE["enter"]); AD.state = made; facts()
SC[:] = [bill(901, "TEST DEALER ONE", DAY), bill(902, "TEST DEALER TWO", DAY)]
HID = []
def hide(): HID[:] = [list(SC), list(FIX)]; SC[:] = []; FIX[:] = []
def show(): SC[:], FIX[:] = HID
T("before the punch only the punch is asked", lambda: title(page("1_punch")) == "Biometric punch कीजिए" and "अभी नहीं" not in page())
T("the punch writes the same row as before", lambda: tap("yes") and q("SELECT note FROM amir_step_log WHERE day=? AND step=1", DAY) == "punched")
T("then the purchase bills, each with its paper", lambda: title(page("2_bills")) == "ये 2 bill Marg में डालिए" and page().count("Bill खोलिए") == 2)
T("one tap: bills entered", lambda: tap("done") and q("SELECT COUNT(*) FROM amir_step_log WHERE day=? AND step=2", DAY) == 1)
T("the correction names only what to change; the unclear line is not there", lambda: (lambda x: "Marg में bill ठीक कीजिए" in x and "Free में 5 डालिए" in x and "TRAMAVIN GEL" in x and "CROCAL" not in x)(text(page("3_fix"))))
T("done: the next job", lambda: tap("done") and "RECEIVE" in title(page("4_receive")))
T("STOCK RECEIVE: CHEXID D, its minus batch, 0:4", lambda: all(w in text(page()) for w in ("CHEXID D", "AFW08AD8", "0:4")) and page().count("<tr>") == 1)
T("tapped: STOCK ISSUE with both batches and the owner's write-off", lambda: tap("done") and title(page("5_issue")) == "STOCK ISSUE voucher बनाइए" and all(w in text(page()) for w in ("AFNDBADB 0:1", "AFW15ADB 0:3", "NORTIMER TAB Batch 24006 6:0")))
T("no other medicine is asked", lambda: page().count("<tr>") == 3)
T("a voucher tapped is not asked again", lambda: tap("done") and "voucher" not in title())
T("the month's payments with the two papers", lambda: title(page("6_pay")) == "November के payment Marg में डालिए" and "₹3,48,681" in page() and "NEFT sheet" in page())
T("tapped: the row the packs page reads", lambda: tap("done") and q("SELECT COUNT(*) FROM amir_marg_pay WHERE month='2026-11'") == 1)
T("last: three reports with their dates", lambda: title(page("7_reports")) == "ये 3 report निकालिए" and "WHOLE" in page() and "FROM 01-%s" % DAY[5:7] in page())
T("said: the waiting screen", lambda: tap("done") and title(page("8_wait")) == "Report आ रही हैं, रुकिए" and "http-equiv=refresh" in page())
T("the pair arrives: two ticks, one to come", lambda: (export(), hide(), page("9_two").count("✓") == 2 and "…" in page(), show())[2])
def batch():
    t = CLK[0]; con.execute("INSERT INTO mi_file (md5, type, verdict, received_at, stamp) VALUES ('w1758','BATCH_STOCK','VERIFIED',?,?)", (t.isoformat(), t.strftime("%Y%m%d-%H%M%S"))); con.commit()
T("a bill not in Marg's report comes back, with 'पहले से है'", lambda: (batch(), title(page("10_back")) == "ये 2 bill Marg में नहीं मिले, डालिए" and page().count("पहले से है") == 2)[1])
def entered(): SC[:] = []; FIX[:] = []; return True
T("a correction still wrong in the new report comes back too", lambda: tap("done") and title() == "Marg में bill ठीक कीजिए")
T("he does both: the pair is asked again, alone", lambda: tap("done") and entered() and title(page("11_again")) == "ये 2 report निकालिए")
T("exported, in: the day is finished", lambda: tap("done") and (export(), title(page("12_done")) == "आज का काम पूरा ✓")[1])
T("the day is closed once, as before", lambda: q("SELECT COUNT(*) FROM amir_step_log WHERE day=? AND step=7 AND note='close'", DAY) == 1 and (page(), q("SELECT COUNT(*) FROM amir_step_log WHERE day=? AND step=7", DAY))[1] == 1)
T("the write-off is not closed on his tap: only on Marg's closing", lambda: q("SELECT done_at FROM amir_job WHERE key LIKE 'S969:wo:%MADE-NORTIMER%'") is None)
# ---- the next day: Marg's closing answers
def nextday(d_nort, d_chex, minus):
    """a made-up closing of DAY with these unexplained changes, and a Batch Stock of the next morning"""
    s2 = SP + ".w"; shutil.copy(SP, s2); s = sqlite3.connect(s2); last = s.execute("SELECT MAX(as_on) FROM sp_close").fetchone()[0]
    for k, u in s.execute("SELECT k20, units FROM sp_close WHERE as_on=?", (last,)).fetchall():
        s.execute("INSERT INTO sp_close (as_on, k20, units, source_md5) VALUES (?,?,?,'w')", (DAY, k, u + {"NORTIMER TAB": d_nort, "CHEXID D": d_chex}.get(k, 0)))
    s.commit(); s.close()
    c2 = sqlite3.connect(":memory:"); con.commit(); con.backup(c2); c2.row_factory = sqlite3.Row
    c2.execute("UPDATE stock_batch_now SET as_on=?, sales_after=?, sales_to=?", (DAY, DAY, DAY))
    c2.execute("UPDATE stock_expiry_run SET export_name=? WHERE id=(SELECT MAX(run_id) FROM stock_batch_now)", ("B__%s__%s-080000__x" % (DAY, (_d.date.fromisoformat(DAY) + _d.timedelta(days=1)).strftime("%Y%m%d")),))
    out_ = d_chex >= 0 and (d_chex > 0 or minus)                 # the ISSUE is not in Marg
    B = {"AFW08AD8": -4 if minus else 0, "AFNDBADB": 1 if out_ else 0, "AFW15ADB": 195 if out_ else 192}
    for b, u in B.items(): c2.execute("UPDATE stock_batch_now SET units=? WHERE k20='CHEXID D' AND batch=?", (u, b))
    c2.execute("UPDATE stock_batch_now SET units=units+? WHERE k20='NORTIMER TAB'", (d_nort,))
    c2.execute("UPDATE stock_of_record SET marg_units=marg_units+?, gap_units=gap_units-? WHERE item='NORTIMER TAB'", (d_nort, d_nort))
    r = sqlite3.connect("file:%s?mode=ro" % s2, uri=True); M = AV.model(c2, r, (_d.date.fromisoformat(DAY) + _d.timedelta(days=1)).isoformat())
    AV.sync(c2, r, log=lambda *a: None, ask=False)
    M["shut"] = c2.execute("SELECT done_how FROM amir_job WHERE key LIKE 'S969:wo:%MADE-NORTIMER%'").fetchone()[0]
    f = lambda L: sorted((l["item"], l["batch"], l["units"]) for l in L)
    return f(M["receive"]), f(M["issue"]), M["shut"]
T("both vouchers in Marg: nothing asked, the write-off closed by Marg", lambda: nextday(-60, 0, False) == ([], [], "marg"))
T("nothing keyed: the same lines are back", lambda: nextday(0, 0, True) == ([("CHEXID D", "AFW08AD8", 4)], [("NORTIMER TAB", "24006", 60)], None))
T("only the RECEIVE keyed: only the ISSUE is asked", lambda: nextday(-60, 4, False)[:2] == ([], [("CHEXID D", "AFNDBADB", 1), ("CHEXID D", "AFW15ADB", 3)]))
T("only the ISSUE keyed: only the RECEIVE is asked, no second ISSUE", lambda: nextday(-60, -4, True)[0] == [("CHEXID D", "AFW08AD8", 4)])
# ---- month end: reception's mark, his correction, the same export and check
def mark():
    b = con.execute("SELECT id, supplier, bill_no, bill_date, amount_p FROM purchase_bill WHERE substr(bill_date,1,7)='2026-11' ORDER BY id LIMIT 1").fetchone()
    con.execute("DELETE FROM amir_job_tap"); SC[:] = []
    FIX[:] = []; MARKS[:] = [dict(id=77, kind="amount", supplier=b["supplier"], bill_no=b["bill_no"], date="05-11-2026", amount="100", paper="120", month="2026-11", amir_said=None, kind_en="Amount differs")]
    con.execute("INSERT OR REPLACE INTO bws_mark (id, month, bill_id, kind, paper, at, state) VALUES (77,'2026-11',?,'amount','120',?,'open')", (b["id"], DAY)); con.commit(); return True
T("a mark of reception is one job: the month, the bill, the right amount", lambda: mark() and title(page("20_mark")) == "November का bill ठीक कीजिए" and "₹120 कीजिए" in text(page()) and "Marg सही है" in page())
T("corrected: the whole month's report is asked with its own dates", lambda: tap("done") and "FROM 01-11-2026" in page("21_month") and "TO 30-11-2026" in page())
T("exported and still wrong: the same job is back", lambda: tap("done") and (export(first="2026-11-01", last="2026-11-30"), export(), title(page()) == "November का bill ठीक कीजिए")[2])
def kinds():
    """every other kind of job, made up: each is one instruction with its own buttons, and a tap is taken"""
    import scan_gayab
    J = [AP._ask_job(dict(scan=5, supplier="TEST", bill_no="9", paper_date=DAY, base=DAY, cands=[dict(best=True, bill=dict(id=3, bill_no="8", bill_date=DAY, amount_p=5000))])),
         AP._ask_job(dict(scan=5, supplier="TEST", bill_no="9", paper_date=DAY, base=DAY, cands=[])),
         AP._return_job(dict(key="own:9", stage="do_own", supplier="TEST", amount_p=9900, slip=dict(rno="R-1", picked=DAY, lines=[dict(item="ITEM A", qty=2, unit="strip")]))),
         AP._return_job(dict(key="b", stage="do_full", supplier="TEST", bill_no="1", date=DAY, amount_p=9900, scan=None, hi="Ab Marg mein bill &#8377;4,450 kijiye (poora bill).")),
         AP._one_time(con, dict(id=9001, key="x", kind="vendor_bill", subject="TEST", bill=("1", DAY))), AP._one_time(con, dict(id=9002, key="cat:A", kind="category", subject="ITEM", label="ORTHOTICS")),
         AP._one_time(con, dict(id=9003, key="S971:inq:1", kind="ask", subject="V", text_hi="L000031: STOCK ISSUE", sub_hi=",".join(list(AD.S814_ANS)[:3]))),
         AP._one_time(con, dict(id=9004, key="S971:rev:ISSUE:L1:20261231:A", kind="tap", subject="ITEM A", text_hi="ITEM A — Marg mein STOCK RECEIVE kijiye: 2 patte"))]
    class Z: s740_no = {1}
    for k, x in (("number", dict(paper_no="77")), ("double", dict(numbers=["1", "01"])), ("less", {}), ("more", dict(items=[dict(name="ITEM B", qty=3)])), ("roundoff", {}), ("more", dict(s1436_why="ITEM B: Quantity: bill par 5, Marg mein 4"))):
        J.append(AP._fix_job(con, Z, dict(dict(kind=k, bill_id=1, supplier="TEST", bill_no="1", date=DAY, marg_p=100, paper_p=200, diff_p=100), **x)))
    H_ = [AP.screen([j], [], {}, DAY, 1) for j in J]
    return all(j is not None and j.en for j in J) and all(h.count("<h1") == 1 and h.count("class='b p'") == 1 for h in H_) and "Quantity 5 कीजिए" in H_[-1] and not any(re.search(r"\b(kijiye|mein|nahi)\b", re.sub("<[^>]+>", " ", h)) for h in H_[:4] + H_[7:])
T("every other kind of job has the same shape, no Roman Hindi left", kinds)
def ask3():
    AD_t = con.execute("DELETE FROM amir_job_tap"); CASE["asked"] = [dict(scan=5, supplier="TEST", bill_no="9", paper_date=DAY, base=DAY, cands=[])]; h = page(); CASE["asked"] = []; return key(h) == "ask:5"
T("a question comes before the corrections", ask3)
T("'अभी नहीं हुआ': the job goes for the day, the end shows it is left", lambda: tap("later") and key(page()) != "mark:77" and any(j[0] == "mark:77" for j in AP.visit_items(con, DAY, AD.state(con, DAY, "amir"))))
# ---- the shape of every page he saw
def clean():
    d = A.get("--dump"); hs = [open(os.path.join(d, f)).read() for f in os.listdir(d)] if d else [page()]
    return all(h.count("<h1") == 1 and h.count("class='b p'") <= 1 and "confirm(" not in h and "alert(" not in h and not re.search(r"\d{10}", h) for h in hs)
T("every page: one instruction, one main button, no dialog, no phone number", clean)
def owner():
    ME.update(username="manoj", roles=["checker"]); n0 = q("SELECT COUNT(*) FROM amir_job_tap") + q("SELECT COUNT(*) FROM amir_step_log")
    a = page("30_owner"); b = W.post("/finance/amir/job", data={"key": "punch", "v": "yes"}).status_code; d = W.get("/finance/amir/day").get_data(as_text=True)
    ME.update(username="amir", roles=["viewer"])
    return "Nothing you tap here is saved" in a and b != 303 and "Stock vouchers not shown to Amir" in d and "PANTAVIN 40" in d and n0 == q("SELECT COUNT(*) FROM amir_job_tap") + q("SELECT COUNT(*) FROM amir_step_log")
T("the owner looks through it, nothing is written; the held vouchers are on his day page", owner)
def visit():
    import amir_visit; L = amir_visit.open_items(con, DAY); return L and all(i["text"] for i in L) and any("November" in i["text"] or "Amount" in i["text"] for i in L)
T("the visit report names the same jobs", visit)
def off():
    os.makedirs(FIN + "/_off", exist_ok=True); p = FIN + "/_off/AMIR_ONE_OFF"; open(p, "w").close()
    try: h = W.get("/finance/amir", follow_redirects=True).get_data(as_text=True); return "Step " in h and "class=steps" in h
    finally: os.remove(p)
T("switched off: the seven steps as before", off)
print("RESULT %d/%d" % (ok, n))
