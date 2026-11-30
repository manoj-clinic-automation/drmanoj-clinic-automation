#!/usr/bin/env python3
"""walk_s1017.py -- kit S1017_RETURNS_PICKED: the walk on its OWN copy of finance.db and a MADE-UP assets.db (no real scan is read).
    python3 -B walk_s1017.py <app dir: the finance folder's files> <finance.db copy> <reader dir: the Scan App's claude_reader.py> [--control]
Prints counts, medicine and dealer names only -- no person, no number. Last line: S1017 walk N/N (or FAILED ...).
--control: run on the FROM files -- must go red at A0. Never imports from its own folder (F-1756)."""
import datetime as dt, json, os, re, shutil, sqlite3, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") not in (HERE, os.path.abspath("."))]
args = [a for a in sys.argv[1:] if not a.startswith("--")]
APP, DBSRC, RDIR = args[0], args[1], args[2]
TMP = tempfile.mkdtemp(prefix="s1017walk_")
DB = os.path.join(TMP, "finance.db")
shutil.copy2(DBSRC, DB)
ADB = os.path.join(TMP, "assets.db")
os.environ.update(FINANCE_DB=DB, ASSETS_DB=ADB, PYTHONDONTWRITEBYTECODE="1", ORDER_PUSH_STUB=os.path.join(TMP, "push.jsonl"))
sys.path.insert(0, os.path.abspath(APP))
RES = []


def ck(name, ok, info=""):
    RES.append((name, bool(ok)))
    print("%s %-4s %s" % ("PASS" if ok else "FAIL", name, info))


def done():
    n, ok = len(RES), sum(1 for _n, o in RES if o)
    shutil.rmtree(TMP, ignore_errors=True)
    print("S1017 walk %d/%d" % (ok, n) if ok == n else "S1017 walk FAILED %d/%d" % (ok, n))
    sys.exit(0)


# ---------------------------------------------------------------- A: every file carries S1017
try:
    import purchase_return as R
    import scan_register as SR
    import amir_day as AD
    import purchase_app as PA
    import voucher_scan as VS
    PA._assets_db = ADB
    ok = (getattr(R, "KIT_S1017", "") == "S1017_RETURNS_PICKED" and R.VERSION == "1.1" and getattr(SR, "S1017_READY", False)
          and getattr(AD, "KIT_S1017", "") and getattr(PA, "KIT_S1017", ""))
    ck("A0", ok, "purchase_return 1.1, scan_register (the two hold counts found), amir_day, purchase_app carry S1017")
    if not ok:
        done()
except Exception as e:                                         # noqa: BLE001
    ck("A0", False, "import: %r" % (e,))
    done()

# the made-up assets.db: the Scan App's tables as read here
a = sqlite3.connect(ADB)
a.execute("CREATE TABLE bills (id INTEGER PRIMARY KEY, kind TEXT, stamp_no TEXT, bill_no TEXT, bill_date TEXT, submitted_at TEXT, created_at TEXT, "
          "status TEXT, dup_of INTEGER, lane TEXT, vendor TEXT, total_amount REAL, source_stored TEXT, bill_month TEXT)")
a.execute("CREATE TABLE claude_reading (bill_id INTEGER PRIMARY KEY, ok INTEGER, data TEXT, doc_kind TEXT)")
a.execute("CREATE TABLE bill_items (id INTEGER PRIMARY KEY, bill_id INTEGER, item_name TEXT, quantity REAL, batch TEXT)")
a.commit()


def scan(kind, data, status="captured", at=None):
    cur = a.execute("INSERT INTO bills (kind, stamp_no, bill_no, bill_date, submitted_at, status, lane) VALUES (?,?,?,?,?,?,'pharmacy')",
                    (kind, "", "", dt.date.today().isoformat(), at or dt.datetime.now().strftime("%Y-%m-%d %H:%M"), status))   # the Scan App's own form: no seconds
    i = cur.lastrowid
    a.execute("UPDATE bills SET stamp_no=? WHERE id=?", ("B-%04d" % i, i))
    a.execute("INSERT INTO claude_reading (bill_id, ok, data, doc_kind) VALUES (?,1,?,?)", (i, json.dumps(data), data.get("doc_kind")))
    a.commit()
    return i


con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
for t in ("preturn", "preturn_line", "preturn_audit"):
    con.execute("DROP TABLE IF EXISTS %s" % t)
con.execute("DELETE FROM setting WHERE key LIKE 'preturn.%'")
con.commit()
R.ensure(con)
R.ensure_s1017(con)
cols = {r[1] for r in con.execute("PRAGMA table_info(preturn)")}
ck("A1", all(c in cols for c, _t in R.S1017_COLS) and R._setting(con, "preturn.month_rule", "") == "B" and R.credit_days(con) == 30,
   "part 2's columns added; month rule B, credit days 30")
R.ensure(con)
ck("A2b", R._scan_time("2026-11-30 16:05") == "2026-11-30T16:05:00" and R._scan_time("2026-11-30 16:05:07") == "2026-11-30T16:05:07"
   and R._scan_time("junk") == "", "the Scan App's time 'YYYY-MM-DD HH:MM' read (with or without seconds)")
ck("A2", R.rno_of("R-0012") == "R-0012" and R.rno_of("r 12") == "R-0012" and R.rno_of("R-0") == "" and R.rno_of("L000045") == "",
   "slip numbers read: R-0012, 'r 12' -> R-0012; R-0 and L000045 are none")

# ---------------------------------------------------------------- B: two returns set aside; one printed; the add/print race (F-1843 a)
hits = [h for h in R.items(con, "TYR")["hits"] if h["batches"]] + [h for h in R.items(con, "PAN")["hits"] if h["batches"]]
it1 = hits[0]
b1 = it1["batches"][0]
body, code = R.act(con, "sender", "darpan", dict(do="add", item=it1["item"], batch=b1["batch"], sup=b1["sup"], qty=2, reason="expiry"))
rno1 = body.get("rno")
it2 = next((h for h in hits[1:] for b in h["batches"] if b["sup"] == b1["sup"] and h["item"] != it1["item"]), None)
if it2 is not None:
    b2 = next(b for b in it2["batches"] if b["sup"] == b1["sup"])
    R.act(con, "sender", "darpan", dict(do="add", item=it2["item"], batch=b2["batch"], sup=b1["sup"], qty=1, reason="slow"))
R.slip_html(con, rno1, "reception", auto_print=True)
r1 = con.execute("SELECT * FROM preturn WHERE rno=?", (rno1,)).fetchone()
n1 = len(R._lines(con, r1["id"]))
ck("B1", code == 200 and r1["slip_at"] and n1 >= 1, "%s: %d line(s) (%s%s), dealer %s, printed" % (rno1, n1, it1["item"], (", " + it2["item"]) if it2 else "", b1["supplier"]))
real_open = R._open_for
calls = []


def stale_open(c, sup):                                        # the look happens BEFORE the print: it names the return about to be printed
    calls.append(1)
    return r1["id"] if len(calls) == 1 else real_open(c, sup)


R._open_for = stale_open
body, code = R.act(con, "sender", "darpan", dict(do="add", item=it1["item"], batch=b1["batch"], sup=b1["sup"], qty=1, reason="excess"))
R._open_for = real_open
ck("B2", code == 200 and body.get("rno") != rno1 and len(R._lines(con, r1["id"])) == n1,
   "F-1843 a: a line looked up before a print lands on a NEW return (%s), the printed %s keeps %d line(s)" % (body.get("rno"), rno1, n1))
rno_b = body.get("rno")
R.act(con, "owner", "manoj", dict(do="withdraw", rno=rno_b))

# a second dealer's return, printed: it will be picked and its loss accepted before Marg
it3 = next((h for h in hits for b in h["batches"] if b["sup"] != b1["sup"]), None)
b3 = next(b for b in it3["batches"] if b["sup"] != b1["sup"])
body3, _c = R.act(con, "owner", "manoj", dict(do="add", item=it3["item"], batch=b3["batch"], sup=b3["sup"], qty=1, reason="broken"))
rno3 = body3["rno"]
R.slip_html(con, rno3, "manoj", auto_print=True)
# a third, printed 4 days ago and never scanned
it4 = next((h for h in hits for b in h["batches"] if b["sup"] not in (b1["sup"], b3["sup"])), None)
rno4 = None
if it4 is not None:
    b4 = next(b for b in it4["batches"] if b["sup"] not in (b1["sup"], b3["sup"]))
    rno4 = R.act(con, "owner", "manoj", dict(do="add", item=it4["item"], batch=b4["batch"], sup=b4["sup"], qty=1, reason="slow"))[0]["rno"]
    R.slip_html(con, rno4, "manoj", auto_print=True)
    con.execute("UPDATE preturn SET slip_at=? WHERE rno=?", ((dt.datetime.now() - dt.timedelta(days=4)).replace(microsecond=0).isoformat(), rno4))
    con.commit()

# ---------------------------------------------------------------- C: the scans
s1 = scan("Stock voucher", dict(doc_kind="stock_voucher", voucher_type="RETURN", bill_no=rno1, items=[dict(name=it1["item"], qty=2)]))
s_l = scan("Stock voucher", dict(doc_kind="stock_voucher", voucher_type="ISSUE", bill_no="L000045", items=[dict(name=it1["item"], qty=1)]))
s_x = scan("Stock voucher", dict(doc_kind="stock_voucher", voucher_type="RETURN", bill_no="R-9999", items=[]))
s_rej = scan("Stock voucher", dict(doc_kind="stock_voucher", voucher_type="RETURN", bill_no=rno3, items=[dict(name=it3["item"])]), status="rejected")
s_wd = scan("Stock voucher", dict(doc_kind="stock_voucher", voucher_type="RETURN", bill_no=rno_b, items=[dict(name=it1["item"])]))
got = R.slip_scans(ADB)
ck("C1", sorted(x["rno"] for x in got) == sorted([rno1, "R-9999", rno_b]) and all(x["at"] for x in got),
   "slip_scans: %d slip(s) read (the ISSUE voucher and the rejected scan left out), each with its time" % len(got))
vs = VS.scans(ADB) or []
ck("C2", [x["id"] for x in vs] == [s_l], "voucher_scan.scans: only the Marg voucher L000045 -- every RETURN slip skipped (%d)" % len(vs))
# guards (cold review M1): a return never printed, a scan older than the print, a scan whose medicines are not the return's
itg = next((h for h in hits for b in h["batches"] if b["sup"] not in (b1["sup"], b3["sup"]) and h is not it4 and (not it4 or b["sup"] != b4["sup"])), None)
rno_u = rno_o = None
if itg is not None:
    bg = next(b for b in itg["batches"] if b["sup"] not in (b1["sup"], b3["sup"]) and (not it4 or b["sup"] != b4["sup"]))
    rno_u = R.act(con, "owner", "manoj", dict(do="add", item=itg["item"], batch=bg["batch"], sup=bg["sup"], qty=1, reason="slow"))[0]["rno"]
    su = scan("Stock voucher", dict(doc_kind="stock_voucher", voucher_type="RETURN", bill_no=rno_u, items=[dict(name=itg["item"])]))
gw = [None]
if rno4:
    gw[0] = scan("Stock voucher", dict(doc_kind="stock_voucher", voucher_type="RETURN", bill_no=rno4, items=[dict(name="SOMETHING ELSE ENTIRELY")]))
    so = scan("Stock voucher", dict(doc_kind="stock_voucher", voucher_type="RETURN", bill_no=rno4, items=[dict(name=it4["item"])]),
              at=(dt.datetime.now() - dt.timedelta(days=30)).strftime("%Y-%m-%d %H:%M"))
n_own0 = con.execute("SELECT COUNT(*) FROM s740_own").fetchone()[0] if R._has(con, "s740_own") else 0
R.sweep(con)
r1 = con.execute("SELECT * FROM preturn WHERE rno=?", (rno1,)).fetchone()
own = con.execute("SELECT * FROM s740_own WHERE id=?", (r1["own_id"],)).fetchone() if r1["own_id"] else None
lines1 = R._lines(con, r1["id"])
top = max(lines1, key=lambda l: (int(l["value_p"] or 0), -int(l["id"])))
ck("C3", r1["status"] == "picked" and r1["scan_id"] == s1 and own is not None and own["source"] == "slip" and own["item"] == top["item"]
   and int(own["est_p"]) == sum(int(l["value_p"]) for l in lines1) and own["at"] == r1["slip_at"],
   "%s picked by its scan B-%04d; ONE S740 row (source slip, item %s, the slip's value, dated at the print)" % (rno1, s1, own["item"] if own else "-"))
R.sweep(con)
n_own1 = con.execute("SELECT COUNT(*) FROM s740_own").fetchone()[0]
ck("C4", n_own1 == n_own0 + 1, "a second sweep writes nothing new (S740 rows %d -> %d)" % (n_own0, n_own1))
stt = {r["rno"]: r["status"] for r in con.execute("SELECT rno, status FROM preturn")}
nts = R.state(con, "owner", "en")["notes"]
ck("C7", (not rno_u or (stt[rno_u] == "open" and any(rno_u in t and "older than" in t for t in nts)))
   and (not rno4 or (stt[rno4] == "open" and any(rno4 in t and "medicines are not" in t for t in nts) and any(rno4 in t and "older than" in t for t in nts))),
   "never picked: a return never printed, a scan older than the print, a scan with other medicines -- each a note for him (%d notes)" % len(nts))
rb = con.execute("SELECT * FROM preturn WHERE rno=?", (rno_b,)).fetchone()
st = R.state(con, "owner", "en")
ck("C5", rb["status"] == "withdrawn" and rb["scan_id"] == s_wd and any(rno_b in t for t in st["notes"]),
   "a withdrawn return's slip scanned: kept withdrawn, told to him (%d note)" % len(st["notes"]))
ck("C6", any(o["rno"] == rno4 and o["stale"] for o in st["open"]) and st["counts"]["stale"] == 1 if rno4 else True,
   "a slip printed 4 days ago, not scanned: red on his section" if rno4 else "no third dealer in the copy: skipped")
tk = R.state(con, "owner", "en").get("takes") or []
b_s, c_s = R.act(con, "sender", "reception", dict(do="take", rno=rno4, scan=gw[0])) if rno4 else ({}, 403)
con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES ('preturn.on','1','x')")   # as porders' sign-in does on every request
b_o, c_o = R.act(con, "owner", "manoj", dict(do="take", rno=rno4, scan=gw[0])) if rno4 else ({}, 200)
st4 = con.execute("SELECT status, scan_id FROM preturn WHERE rno=?", (rno4,)).fetchone() if rno4 else None
ck("C8", (not rno4) or (any(x["rno"] == rno4 and x["scan"] == gw[0] for x in tk) and c_s == 403 and c_o == 200 and st4[0] == "picked"
   and st4[1] == gw[0] and not con.in_transaction),
   "a scan whose medicines were misread: he (only he) takes it as the pickup, with the sign-in's empty transaction open")

# ---------------------------------------------------------------- D: S740 carries the slip -- Amir's card, his row 6
m = SR.s740_model(con)
x = next((r for r in m["returns"] if r["key"] == "own:%d" % r1["own_id"]), None)
ck("D1", x is not None and x.get("slip", {}).get("rno") == rno1 and x["stage"] == "do_own" and rno1 in (x.get("hi") or "") and "Picked up" in (x.get("en") or ""),
   "S740: %s, stage %s, words name the slip" % (x["key"] if x else "-", x["stage"] if x else "-"))
card = AD._s740_card([x]) if x else ""
ck("D2", ("Wapsi parchi %s" % rno1) in card and "kaagaz nahi" not in card and it1["item"] in card, "Amir's card: the slip, its lines, not 'kaagaz nahi'")
line = SR._s740_line(con, x, SR.s740_tracked(con), True, "/finance/purchase") if x else ""
ck("D3", ("return slip %s" % rno1) in line and "withdraw" not in line.lower(), "his row 6: the slip's own words, its buttons on the returns desk")
ck("D4", x is not None and x in SR.s740_pending(con) and not SR.s1017_awaited(x), "pending, Amir's to enter: it HOLDS the month under rule B too")

# ---------------------------------------------------------------- E: Marg holds the purchase return -> credit awaited
md5 = con.execute("SELECT md5 FROM purchase_export WHERE superseded_by IS NULL ORDER BY rowid DESC LIMIT 1").fetchone()[0]
today = dt.date.today().isoformat()
size = int(own["est_p"])
cur = con.execute("INSERT INTO purchase_bill (supplier_norm, supplier, bill_no, bill_date, month, amount_p, bw_md5, source_md5, first_seen_day) "
                  "VALUES (?,?,?,?,?,?,?,?,?)", (r1["sup"], own["supplier"], "PRWALK1", today, today[:7], -size, md5, md5, today))
mb_id = cur.lastrowid
con.execute("INSERT INTO purchase_line (supplier_norm, bill_no, bill_date, month, item, qty, amount_p, source_md5, cur, direction) VALUES (?,?,?,?,?,?,?,?,1,'PURCHASE')",
            (r1["sup"], "PRWALK1", today, today[:7], own["item"], -float(own["qty"]), -size, md5))
con.commit()
R.sweep(con)
m = SR.s740_model(con)
x = next((r for r in m["returns"] if r["key"] == "own:%d" % r1["own_id"]), None)
r1 = con.execute("SELECT * FROM preturn WHERE rno=?", (rno1,)).fetchone()
ck("E1", x is not None and (x.get("mb") or {}).get("bill_no") == "PRWALK1" and r1["marg_ref"] == "PRWALK1",
   "Marg's purchase return claimed by the slip's row; the desk records it (stage %s)" % (x["stage"] if x else "-"))
aw = x is not None and SR.s1017_awaited(x)
ck("E2", aw, "stage '%s' = a credit awaited from the dealer" % (x["stage"] if x else "-"))
month = (x or {}).get("month") or today[:7]
n_b = SR.s749_month_open(con, month)
keys_b = [r["key"] for r in SR.s740_pending(con)]
con.execute("UPDATE setting SET value='A' WHERE key='preturn.month_rule'")
con.commit()
n_a = SR.s749_month_open(con, month)
con.execute("UPDATE setting SET value='B' WHERE key='preturn.month_rule'")
con.commit()
ck("E3", int(n_a["returns"]) == int(n_b["returns"]) + len([1 for k in SR.s1017_awaited_list(con, month)]) and "credit" in n_b["words"] and x["key"] in keys_b,
   "rule B: the month's hold counts %d return(s) (A: %d), its words name the awaited credit; every other reader still sees it" % (n_b["returns"], n_a["returns"]))
con.execute("UPDATE setting SET value=? WHERE key='preturn.month_rule_from'", (month,))
con.commit()
prev = (dt.date(int(month[:4]), int(month[5:7]), 1) - dt.timedelta(days=1)).isoformat()[:7]
n_pb = SR.s749_month_open(con, prev)
con.execute("UPDATE setting SET value='A' WHERE key='preturn.month_rule'")
con.commit()
n_pa = SR.s749_month_open(con, prev)
con.execute("UPDATE setting SET value='B' WHERE key='preturn.month_rule'")
con.execute("UPDATE setting SET value='2026-11' WHERE key='preturn.month_rule_from'")
con.commit()
ck("E3c", int(n_pb["returns"]) == int(n_pa["returns"]) and "not holding" not in n_pb["words"] and R._setting(con, "preturn.month_rule_from", "") == "2026-11",
   "a month before rule B's first month (%s) holds as before (%d return(s)); B runs from 2026-11" % (prev, n_pb["returns"]))
codes = set(SR._S1017_HOLD_CODES)
SR._S1017_HOLD_CODES.clear()
n_x = SR.s749_month_open(con, month)
SR._S1017_HOLD_CODES.update(codes)
ck("E3b", int(n_x["returns"]) == int(n_a["returns"]) and "credit" not in n_x["words"],
   "if the hold counts are ever not where they were: the month holds as before and no 'not holding' words are shown")
s, groups = PA._pay_rows(con, month)
g = next((g for g in groups if g["norm"] == r1["sup"]), None)
html = PA._pay_sheet_table(groups, "/finance/purchase", month, True)
ck("E4", (g is None) or (g.get("s1017_aw") and "Credit awaited from this dealer" in html and rno1 in html),
   "the payment sheet: the credit awaited on the dealer's line" if g else "the dealer has no bill this month: no line (it rides the next)")
st = R.state(con, "owner", "en")
p1 = next(p for p in st["picked"] if p["rno"] == rno1)
ck("E5", p1["in_marg"] and "PRWALK1" in p1["words"] and not p1["overdue"] and p1["scan_url"] and st["counts"]["in_marg"] == 1,
   "his section: '%s'" % p1["words"])
ss = R.state(con, "sender", "ro")
ck("E6", all(not p["scan_url"] for p in ss["picked"]), "reception/Darpan: no scan link (the owner's only)")

# ---------------------------------------------------------------- G: the credit late -- ask, asked, wait
back = (dt.datetime.now() - dt.timedelta(days=31)).replace(microsecond=0).isoformat()
con.execute("UPDATE preturn SET picked_at=? WHERE rno=?", (back, rno1))
con.commit()
p1 = next(p for p in R.state(con, "owner", "en")["picked"] if p["rno"] == rno1)
b_s, c_s = R.act(con, "sender", "reception", dict(do="ask", rno=rno1))
b_o, c_o = R.act(con, "owner", "manoj", dict(do="ask", rno=rno1))
rec = R.reception_html(con)
ck("G1", p1["overdue"] and c_s == 403 and c_o == 200 and "Credit note maangiye" in rec and rno1 in rec,
   "31 days: red; only he asks; reception's fold carries 'Credit note maangiye'")
R.act(con, "sender", "reception", dict(do="asked", rno=rno1))
rec2 = R.reception_html(con)
p1 = next(p for p in R.state(con, "owner", "en")["picked"] if p["rno"] == rno1)
ck("G2", "Credit note maangiye" not in rec2 and p1["asked"], "'Poochh liya': the line leaves reception, his row says asked")
R.act(con, "owner", "manoj", dict(do="wait", rno=rno1))
p1 = next(p for p in R.state(con, "owner", "en")["picked"] if p["rno"] == rno1)
ck("G3", not p1["overdue"] and p1["wait"], "Wait 15 days: not red till %s" % p1["wait"])

# ---------------------------------------------------------------- H: no loss road -- the dealer sends credit against every return
b_l, c_l = R.act(con, "owner", "manoj", dict(do="loss", rno=rno1))
r1 = con.execute("SELECT * FROM preturn WHERE rno=?", (rno1,)).fetchone()
ck("H1", c_l == 409 and b_l.get("error") == "no_loss" and r1["status"] == "picked" and not r1["loss_at"],
   "'accept the loss' refused (his word 18:03): %s stays open, waiting for its credit" % rno1)
s3 = scan("Stock voucher", dict(doc_kind="stock_voucher", voucher_type="RETURN", bill_no=rno3, items=[dict(name=it3["item"] + " TAB")]))
con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES ('preturn.on','1','x')")   # the sweep runs inside porders' empty transaction
R.sweep(con)
r3 = con.execute("SELECT * FROM preturn WHERE rno=?", (rno3,)).fetchone()
o3 = con.execute("SELECT * FROM s740_own WHERE id=?", (r3["own_id"],)).fetchone()
con.execute("INSERT INTO purchase_bill (supplier_norm, supplier, bill_no, bill_date, month, amount_p, bw_md5, source_md5, first_seen_day) VALUES (?,?,?,?,?,?,?,?,?)",
            (r3["sup"], o3["supplier"], "PRWALK3", today, today[:7], -int(o3["est_p"]), md5, md5, today))
con.execute("INSERT INTO purchase_line (supplier_norm, bill_no, bill_date, month, item, qty, amount_p, source_md5, cur, direction) VALUES (?,?,?,?,?,?,?,?,1,'PURCHASE')",
            (r3["sup"], "PRWALK3", today, today[:7], o3["item"], -float(o3["qty"]), -int(o3["est_p"]), md5))
con.commit()
R.sweep(con)
r3 = con.execute("SELECT * FROM preturn WHERE rno=?", (rno3,)).fetchone()
p3 = next((p for p in R.state(con, "owner", "en")["picked"] if p["rno"] == rno3), None)
ck("H2", r3["status"] == "picked" and r3["marg_ref"] == "PRWALK3" and p3 and p3["in_marg"] and "credit note" in p3["words"],
   "picked with the scan's longer name, Amir entered PRWALK3: open, waiting for the dealer's credit note (%s)" % rno3)

# ---------------------------------------------------------------- I: resolved by S740 -> closed with its road
if rno4:
    s4 = scan("Stock voucher", dict(doc_kind="stock_voucher", voucher_type="RETURN", bill_no=rno4, items=[dict(name=it4["item"])]))
    R.sweep(con)
    r4 = con.execute("SELECT * FROM preturn WHERE rno=?", (rno4,)).fetchone()
    real = R._model_by_key
    R._model_by_key = lambda c: {"own:%d" % r4["own_id"]: dict(key="own:%d" % r4["own_id"], resolved=True, road="credit", ref="CNWALK", mb=dict(bill_no="PRW4"))}
    R.sweep(con)
    R._model_by_key = real
    r4 = con.execute("SELECT * FROM preturn WHERE rno=?", (rno4,)).fetchone()
    past = R.state(con, "owner", "en")["past"]
    ck("I1", r4["status"] == "closed" and r4["close_road"] == "credit" and r4["credit_ref"] == "CNWALK" and any(p["rno"] == rno4 and "credit note" in p["ended"] for p in past),
       "S740 resolved it: closed, road credit note, in his 'closed' fold")
    R._model_by_key = lambda c: None
    n0 = con.total_changes
    R.sweep(con)
    R._model_by_key = real
    ck("I2", con.total_changes == n0, "the scans unreadable (model None): nothing closed, nothing written")
else:
    ck("I1", True, "no third dealer: skipped")

# ---------------------------------------------------------------- J: words, slip, door, reader
sl = R.slip_html(con, rno3)
ck("J1", "document.referrer" in sl and "/finance/porders" in sl, "F-1843 c: the slip's Back goes to Purchase orders when opened directly")
ck("J2", "stage_hold" not in R.OWNER_HTML and "Picked up — until the dealer" in R.OWNER_HTML and "Accept the loss" not in R.OWNER_HTML and "Wait 15 days" in R.OWNER_HTML, "his section draws the picked returns; a late credit: Ask the dealer, Wait 15 days (no loss road)")
try:
    sys.path.insert(0, os.path.abspath(RDIR))
    import claude_reader as CR
    ret = CR.clean(dict(doc_kind="stock_voucher", voucher_type="RETURN", bill_no="R- 12", vendor="SOME DEALER", total_amount=500,
                        items=[dict(name="TYRO BR", qty=2)]))
    iss = CR.clean(dict(doc_kind="stock_voucher", voucher_type="ISSUE", bill_no="L000045", items=[dict(name="TYRO BR", qty=1)]))
    bad = CR.clean(dict(doc_kind="stock_voucher", voucher_type="RETURN", bill_no="no number", items=[dict(name="TYRO BR", qty=1)]))
    ck("K1", ret and ret.get("doc_kind") == "stock_voucher" and ret.get("voucher_type") == "RETURN" and ret.get("bill_no") == "R-0012"
       and ret.get("vendor") is None and ret.get("total_amount") is None, "reader: a return slip -> stock_voucher RETURN R-0012, no seller, no amount")
    lret = CR.clean(dict(doc_kind="stock_voucher", voucher_type="RETURN", bill_no="AD00045", items=[dict(name="TYRO BR", qty=1)]))
    ck("K2", iss and iss.get("voucher_type") == "ISSUE" and iss.get("doc_kind") == "stock_voucher" and bad and bad.get("doc_kind") is None
       and lret and lret.get("doc_kind") == "stock_voucher" and lret.get("bill_no") != "R-0045",
       "reader: S973's Marg voucher unchanged, even one the reader calls RETURN (AD00045 stays a stock voucher); no number at all is no voucher")
    ck("K3", getattr(CR, "S1017_READY", False) and CR.PHARMACY_PROMPT.count("GOODS RETURN SLIP") >= 1 and CR.PHARMACY_PROMPT.count(CR.S1017_RS_RULE) == 1
       and CR._S783_PROMPT_BEFORE.count(CR.S1017_RS_RULE) == 1, "reader: the rule once in both prompts")
except Exception as e:                                         # noqa: BLE001
    ck("K1", False, "reader: %r" % (e,))
done()
