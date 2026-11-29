#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1000.py -- S1000_STOCK_RETURN_NAME: the walk.  python3 walk_s1000.py FINDIR SRC_DB [KITDIR]
FINDIR holds the files judged (with their neighbours; finance_approvals.html beside them or in finance_ui/).  SRC_DB is a COPY of the
live database (the real schema; never written -- the walk works on its own copy and adds MADE-UP days in 2099 only).  KITDIR holds
resync_s1000.py (default: beside this file).  On the FROM files (S982) the checks go red BY BEHAVIOUR: the 28-Nov shape (a STOCK sale
'STOK', its return typed '1' in the mobile field) still lands as a counter return there.  Last line: WALK passed/total."""
import importlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile

FIN = os.path.abspath(sys.argv[1])
SRC = os.path.abspath(sys.argv[2])
_ME = os.path.dirname(os.path.abspath(__file__))
KDIR = os.path.abspath(sys.argv[3]) if len(sys.argv) > 3 else _ME
sys.path[:] = [FIN] + [p for p in sys.path if os.path.abspath(p or ".") not in (_ME, FIN, KDIR)]
TMP = tempfile.mkdtemp(prefix="walk_s1000_")
DB = os.path.join(TMP, "w.db")
os.environ["FINANCE_DB"] = DB
os.environ["ORDER_PUSH_STUB"] = os.path.join(TMP, "push.jsonl")
P, F = [], []
X = 59900                                   # the 28-Nov pair: Rs 599 each way
NAMES = "STOCK, STK, STOCK ADJ, STK ADJ, STOCK ADJUSTMENT, STOCK SWAP, STK SWAP, BATCH SWAP, STOK"


def check(name, cond, detail=""):
    (P if cond else F).append(name)
    print(("PASS  " if cond else "FAIL  ") + name + (("  -- " + str(detail)[:240]) if (detail and not cond) else ""))


def safe(name, fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception as ex:                                    # noqa: BLE001
        check(name + " (ran)", False, "%s: %s" % (type(ex).__name__, ex))
        return None


s = sqlite3.connect("file:%s?mode=ro" % SRC, uri=True)
d = sqlite3.connect(DB)
s.backup(d)
s.close()
d.close()
con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('noncash.stock_names', ?)", (NAMES,))   # live holds STOK (A005078)


def day(iso, cash_p, status="submitted"):
    con.execute("INSERT INTO day_entry (unit, business_date, status, source, entered_by, entered_at) "
                "VALUES ('medical', ?, ?, 'app', 'walk', ?)", (iso, status, iso + "T09:00:00"))
    eid = con.execute("SELECT id FROM day_entry WHERE unit='medical' AND business_date=?", (iso,)).fetchone()[0]
    con.execute("INSERT INTO day_line (day_entry_id, service, mode, amount_p) VALUES (?, 'pharmacy_sale', 'cash', ?)", (eid, cash_p))
    return eid


def parked(eid, iso, bill, name, amount_p, cid="", l4="", guess=None, gcid=None):
    """A bill in the review queue, in the stored shape of 28-Nov's CN00313 (fields as finance_ingest keeps them)."""
    raw = dict(amount="%.2f" % (amount_p / 100.0), bill_date=iso, bill_no=bill, clinic_id=cid, description="", disc="", gross="",
               mode="cash", patient_name=name, phone_last4=l4)
    con.execute("INSERT INTO sale_item_review (day_entry_id, raw_text, guess_clinic_id, guess_name, amount_p, confidence, status, reason) "
                "VALUES (?,?,?,?,?,0.5,'open','low confidence')", (eid, json.dumps(raw), gcid, name if guess is None else guess, amount_p))


def lines(eid, iso, bill, ret, batches):
    for i, (it, b) in enumerate(zip(("OXFLIN-OZ", "HISTOCALAMIN LOTION", "TRUECEPROL OD"), batches), 1):
        con.execute("INSERT INTO sale_line_item (day_entry_id, unit, business_date, bill_no, is_return, seq, item_name, item_key, pack, "
                    "qty_raw, amount_p, expiry_ym, batch) VALUES (?, 'medical', ?, ?, ?, ?, ?, ?, '10', '1:0', 19900, '2027-10', ?)",
                    (eid, iso, bill, 1 if ret else 0, i, it, it, b))


BASE = 2000000
# 2099-05: the 28-Nov shape and its cases; 2099-06: the twin with no STOCK bill; 2099-07-05: the same pair on an APPROVED day
e5 = day("2099-05-05", BASE)
parked(e5, "2099-05-05", "A990501", "STOK", X)
parked(e5, "2099-05-05", "CN99051", "1 STOK", -X)                          # "1" typed in the MOBILE field
lines(e5, "2099-05-05", "A990501", False, ("T2501106A", "8247", "25S2GTA266"))
lines(e5, "2099-05-05", "CN99051", True, ("T2501108A", "6506", "25S2GTC166"))
e6 = day("2099-06-05", BASE)
e7 = day("2099-07-05", BASE, "approved")
parked(e7, "2099-07-05", "A990701", "STOK", X)
parked(e7, "2099-07-05", "CN99071", "1 STOK", -X)
e8 = day("2099-05-08", BASE)                                                  # the cases that must NOT be STOCK, and two that must
parked(e8, "2099-05-08", "CN99081", "1 STOKIST", -5000)                      # a word that merely holds STOK
parked(e8, "2099-05-08", "CN99082", "STOK", -6000, cid="4471")               # a clinic ID on the bill
parked(e8, "2099-05-08", "CN99083", "STOK 1", -7000)                         # a number in the clinic-ID place
parked(e8, "2099-05-08", "CN99084", "RAM KUMAR", -8000, guess="STOK")        # typed text first: the typed name is a customer's
parked(e8, "2099-05-08", "CN99085", "STOK", -9000, l4="1234")                # a real mobile never stops it
parked(e8, "2099-05-08", "CN99086", "12345 6789 STOK", -9500)               # a mobile typed with a space, glued in front
parked(e8, "2099-05-08", "CN99089", "123456789 STOK", -9700)                 # a 9-digit slip in the mobile field
parked(e8, "2099-05-08", "CN99090", "1 HOME MEDI", -4000)                    # home medicine behind a stray mobile: as before
con.execute("INSERT INTO identity_dispute (unit, business_date, bill_no, clinic_id, bill_name, master_name, kind, status, noted_at) "
            "VALUES ('medical', '2099-05-08', 'CN99087', '4471', 'STOK', 'X', 'return', 'open', '2099-05-08T10:00:00')")
con.execute("INSERT INTO identity_resolution (unit, business_date, bill_no, rung, clinic_id, bill_name, master_name, noted_at) "
            "VALUES ('medical', '2099-05-08', 'CN99088', 'mobile', '4472', '1 STOK', 'X', '2099-05-08T10:00:00')")
con.execute("INSERT INTO sale_item (day_entry_id, unit, service, amount_p, mode, source, source_ref, confidence) "
            "VALUES (?, 'medical', 'pharmacy_return', 9800, 'cash', 'ocr', 'CN99088', 0.9)", (e8,))   # a laddered bill is accepted
con.commit()

# ------------------------------------------------------------------ A: the rule
sa = importlib.import_module("stock_adj")
st = sa.stock_bills(con, "medical", "2099-05-05", "2099-05-08")
check("A1 the 28-Nov return ('1' in the mobile field, then STOK) is STOCK", st.get(("2099-05-05", "CN99051")) == "return", st)
check("A1b its sale 'STOK' is STOCK (as before)", st.get(("2099-05-05", "A990501")) == "sale", st)
check("A2 '1 STOKIST' is a customer", ("2099-05-08", "CN99081") not in st)
check("A3 a clinic ID on the bill: never STOCK", ("2099-05-08", "CN99082") not in st and ("2099-05-08", "CN99087") not in st, st)
check("A4 'STOK 1' (a number in the clinic-ID place) is not STOCK", ("2099-05-08", "CN99083") not in st)
check("A5 the text AS TYPED decides (a guess of STOK on a customer's typed name is not STOCK)", ("2099-05-08", "CN99084") not in st)
check("A6 a mobile never stops STOCK (last four kept; ten digits typed with a space; a ladder by mobile)",
      all(("2099-05-08", b) in st for b in ("CN99085", "CN99086", "CN99088")), st)
check("A8 a 9-digit slip in the mobile field never stops STOCK", ("2099-05-08", "CN99089") in st, st)
check("A9 a home-medicine bill is never STOCK", ("2099-05-08", "CN99090") not in st)
check("A7 stock_adj's own tests", hasattr(sa, "selftest_s1000") and safe("A7", sa.selftest_s1000) == 27)

# ------------------------------------------------------------------ B: the books (day_resync, the existing path)
dr = importlib.import_module("day_resync")
hw, pw = dr.words(con, "noncash.home_words", dr.HOME_DEFAULT), dr.words(con, "noncash.proc_words", dr.PROC_DEFAULT)
for eid in (e5, e6, e8):
    e = con.execute("SELECT id, business_date, status FROM day_entry WHERE id=?", (eid,)).fetchone()
    safe("B day_resync", dr.noncash_day, con, e, hw, pw, True)
adj = [tuple(r) for r in con.execute("SELECT amount_p, reason FROM cash_adjustment WHERE day_entry_id=?", (e5,))]
check("B1 the return is ONE +Rs 599 'STOCK credit note' adjustment (as S982 writes a well-named one)",
      len(adj) == 1 and adj[0][0] == X and adj[0][1].startswith("STOCK credit note CN99051:"), adj)
nc = [tuple(r) for r in con.execute("SELECT bill_no, head, head_text, amount_p FROM day_noncash_bill WHERE day_entry_id=?", (e5,))]
check("B2 the sale is ONE row, head other, STOCK ADJUSTMENT", nc == [("A990501", "other", "STOCK ADJUSTMENT", X)], nc)
a8 = [r[0] for r in con.execute("SELECT reason FROM cash_adjustment WHERE day_entry_id=?", (e8,))]
check("B3 on the cases day only the four STOCK returns are adjusted", sorted(x.split(":")[0] for x in a8 if x.startswith("STOCK")) ==
      ["STOCK credit note CN99085", "STOCK credit note CN99086", "STOCK credit note CN99088", "STOCK credit note CN99089"],
      [x.split(":")[0] for x in a8])
check("B3b the home-medicine return behind a stray mobile is booked as S982 books it", any(x.startswith("home medicine credit note CN99090:") for x in a8), a8)
check("B4 the setting stock.name_field is seeded with the others", any(k == "stock.name_field" for k, *_ in dr.WORD_SETTINGS))
con.commit()

# ------------------------------------------------------------------ C: every page that showed Rs 599 low
sd = importlib.import_module("sanjeevni_day")
v5, v6 = safe("C", sd.day_view, con, "2099-05-05"), safe("C", sd.day_view, con, "2099-06-05")
if v5 and v6:
    check("C1 the Hub's Cash received is the twin's (never Rs 599 low)", v5["cash_received_p"] == v6["cash_received_p"],
          (v5["cash_received_p"], v6["cash_received_p"]))
    stv = v5.get("stock") or {}
    check("C2 the STOCK line: sale 599, return 599, net 0", (stv.get("sale"), stv.get("back"), stv.get("net_p")) == ("599", "599", 0), stv)
    li = stv.get("list") or []
    check("C3 the STOCK line's bills carry their item lines (3 + 3, the batches)",
          len(li) == 2 and all(len(x.get("items") or []) == 3 for x in li) and
          {i["batch"] for x in li for i in x["items"]} >= {"T2501108A", "25S2GTC166"}, [(x.get("bill"), len(x.get("items") or [])) for x in li])
dk = importlib.import_module("darpan_kal")
c5, c6 = safe("C4", dk.compute_day, con, "2099-05-05"), safe("C4", dk.compute_day, con, "2099-06-05")
if c5 and c6:
    check("C4 Darpan's expected cash is the twin's", c5["expected_p"] == c6["expected_p"], (c5["expected_p"], c6["expected_p"]))
rk = importlib.import_module("returns_kinds")
k1 = safe("C5", rk.classify, con, "medical", "2099-05-05", "CN99051")
check("C5 the returns check: the return is STOCK, not a counter return", bool(k1) and k1[1] == rk.S982_WHY, k1)
k2 = safe("C6", rk.classify, con, "medical", "2099-05-08", "CN99081")
check("C6 the returns check: '1 STOKIST' stays a customer's", bool(k2) and k2[1] != rk.S982_WHY, k2)
bm = importlib.import_module("bank_match")
kept = bm._s982_drop(con, "medical", "2099-05-05", [dict(bill="CN99051", amount_p=-X), dict(bill="A990777", amount_p=100)])
check("C7 the bank match never looks for it", [b["bill"] for b in kept] == ["A990777"], kept)
sc = importlib.import_module("sale_check")
p5, p6 = safe("C8", sc.day_payload, con, "2099-05-05", "bhati"), safe("C8", sc.day_payload, con, "2099-06-05", "bhati")
if p5 and p6:
    check("C8 Bhati's sale check: Cash mila is the twin's", p5["cash_received_p"] == p6["cash_received_p"], (p5["cash_received_p"], p6["cash_received_p"]))

# ------------------------------------------------------------------ D: the switch (0 = S982 exactly: the control inside the new files)
con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('stock.name_field', '0')")
st0 = sa.stock_bills(con, "medical", "2099-05-05", "2099-05-08")
check("D1 stock.name_field=0: '1 STOK' is not STOCK, a whole 'STOK' with an ID is (S982 exactly)",
      ("2099-05-05", "CN99051") not in st0 and ("2099-05-08", "CN99087") in st0 and ("2099-05-08", "CN99082") in st0, st0)
k0 = safe("D2", rk.classify, con, "medical", "2099-05-05", "CN99051")
check("D2 stock.name_field=0: the returns check as S982", bool(k0) and k0[1] != getattr(rk, "S982_WHY", ""), k0)
con.execute("DELETE FROM setting WHERE key='stock.name_field'")
con.commit()

# ------------------------------------------------------------------ E: the Hub page -- the STOCK line opens like Without cash
html = None
for p in (os.path.join(FIN, "finance_ui", "finance_approvals.html"), os.path.join(FIN, "finance_approvals.html")):
    if os.path.exists(p):
        html = open(p, encoding="utf-8").read()
        break
node = shutil.which("node") or shutil.which("nodejs")
if html and node and v5:
    a = html.index("function dayDetail(d, elId){")
    b = html.index("\nfunction ", a + 10)
    js = ("var OUT='';var EL={set innerHTML(x){OUT=x},get innerHTML(){return OUT}};function $(i){return EL}"
          "function esc(s){return String(s==null?'':s)}function s876Who(w){return w}function s874Mob(){return ''}function s876Chip(){return ''}"
          "var RH={};function rhFind(){return null}function rhEsc(s){return s}function dayDetailOld(){}"
          "var V=JSON.parse(require('fs').readFileSync(process.argv[2],'utf8'));"
          "function P_(x){return {then:function(f){return P_(f(x))},catch:function(){return P_(x)}}}"
          "function fetch(){return P_({json:function(){return V}})}\n"
          + html[a:b] + "\nfor(var _t=0;_t<40;_t++){try{dayDetail('2099-05-05','x');break}catch(e){var m=/^(\\w+) is not defined/.exec(e.message);"
          "if(!(e instanceof ReferenceError)||!m)throw e;globalThis[m[1]]=function(){return ''}}}process.stdout.write(OUT);")
    jp, vp = os.path.join(TMP, "dd.js"), os.path.join(TMP, "v.json")
    open(jp, "w").write(js)
    json.dump(v5, open(vp, "w"), default=str)
    r = subprocess.run([node, jp, vp], capture_output=True, text=True, timeout=60)
    if os.environ.get("WALK_DEBUG"):
        print(r.stderr[:1500])
    out = r.stdout
    i = out.find("STOCK bills (the batch swap, no cash)")
    seg = out[i:out.find("Cash received", i)] if i >= 0 else ""
    check("E1 the STOCK line opens to its bills and each bill to its medicines (itemTable)",
          i >= 0 and "CN99051" in seg and "T2501108A" in seg and "<table>" in seg and "tog" in seg, (r.stderr[-200:], seg[:200]))
    check("E2 nothing else on the day page moved (the Without cash and Cash received lines as before)",
          "Cash received" in out and out.count("STOCK bills (the batch swap, no cash)") == 1, r.stderr[-200:])
elif html and v5:
    # no node on this machine (the server has none -- F-1755): the same two checks read statically --
    # the page's STOCK line hands each bill's items to itemTable, and the day's payload carries those items
    a = html.find('"STOCK bills (the batch swap, no cash)"'); seg = html[a:a + 1500] if a >= 0 else ""
    its = [it for x in ((v5.get("stock") or {}).get("list") or []) for it in (x.get("items") or [])]
    check("E1 the STOCK line opens to its bills and each bill to its medicines (itemTable)",
          a >= 0 and "itemTable(x.items)" in seg and any("T2501108A" in json.dumps(it, default=str) for it in its)
          and any(x.get("bill") == "CN99051" for x in ((v5.get("stock") or {}).get("list") or [])), seg[:120])
    check("E2 nothing else on the day page moved (the Without cash and Cash received lines as before)",
          html.count('"STOCK bills (the batch swap, no cash)"') == 1 and '"Cash received"' in html, "")
else:
    check("E1 the Hub page could be rendered", False, "html=%s node=%s" % (bool(html), node))

# ------------------------------------------------------------------ F: the one-time re-sync, on an unapproved and an approved day
rp = os.path.join(KDIR, "resync_s1000.py")
fdb = os.path.join(TMP, "f.db")
con.execute("DELETE FROM cash_adjustment WHERE day_entry_id IN (?,?)", (e5, e8))   # as on the live box today: the return unbooked
con.commit()
con.close()
shutil.copy(DB, fdb)


def rs(mode):
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", rp, mode, FIN, fdb], capture_output=True, text=True, timeout=600,
                       env=dict(os.environ, FINANCE_DB=fdb, PYTHONDONTWRITEBYTECODE="1", S1000_SINCE="2099-01-01"))
    return r.stdout + r.stderr


def q(sql, *a):
    c = sqlite3.connect(fdb)
    try:
        return c.execute(sql, a).fetchall()
    finally:
        c.close()


A0 = q("SELECT COALESCE(MAX(id),0) FROM audit_log")[0][0]          # a database that already holds S1000 rows (a re-install) is fine
o = rs("plan")
check("F1 the plan names 2099-05-05 (unapproved) WOULD and 2099-07-05 APPROVED, writing nothing",
      "WOULD     2099-05-05" in o and "APPROVED  2099-07-05" in o and not q("SELECT 1 FROM audit_log WHERE action='s1000_resync' AND id>?", A0),
      o[-400:])
before7 = q("SELECT COUNT(*) FROM cash_adjustment WHERE day_entry_id=?", e7)
o = rs("apply")
a5 = q("SELECT amount_p, reason FROM cash_adjustment WHERE day_entry_id=?", e5)
check("F2 apply: the STOCK credit note is written on the unapproved day", len(a5) == 1 and a5[0][0] == X and a5[0][1].startswith("STOCK credit note CN99051:"), (a5, o[-300:]))
check("F3 apply: the APPROVED day is listed, never touched", q("SELECT COUNT(*) FROM cash_adjustment WHERE day_entry_id=?", e7) == before7
      and "APPROVED  2099-07-05" in o, o[-300:])
au = q("SELECT after_json FROM audit_log WHERE action='s1000_resync' AND id>?", A0)
check("F4 one audit row per changed day", len(au) == 2 and all(json.loads(x[0])["kit"] == "S1000_STOCK_RETURN_NAME" for x in au), len(au))
o2 = rs("apply")
check("F5 a second apply adds nothing", len(q("SELECT 1 FROM audit_log WHERE action='s1000_resync' AND id>?", A0)) == 2 and
      len(q("SELECT 1 FROM cash_adjustment WHERE day_entry_id=?", e5)) == 1, o2[-300:])
o3 = rs("undo")
check("F6 undo returns it: the rows out, an undo audit row each", not q("SELECT 1 FROM cash_adjustment WHERE day_entry_id IN (?,?)", e5, e8)
      and len(q("SELECT 1 FROM audit_log WHERE action='s1000_resync_undo' AND id>? AND after_json LIKE ?", A0, '%"date": "2099-%')) == 2,
      o3[-300:])
o4 = rs("undo")
check("F7 undo a second time does nothing", "undone=0" in o4, o4[-200:])

# S1 (cold review): the half-hourly day_resync books the newly matched bills between the files being placed and the one-time re-sync
c2 = sqlite3.connect(fdb)
c2.row_factory = sqlite3.Row
c2.execute("INSERT INTO darpan_kal_day (unit, business_date, handed_p, handed_to, state, created_by, created_at, updated_at) "
           "VALUES ('medical', '2099-05-05', ?, 'dr_manoj', 'open', 'darpan', '2099-05-05T21:00:00', '2099-05-05T21:00:00')", (BASE,))
c2.commit()
_c5 = dk.compute_day(c2, "2099-05-05")
dk._decide(c2, "2099-05-05", _c5, dk._row(c2, "2099-05-05"), "darpan")         # Darpan's day stored on the S982 figure (Rs 599 low)
c2.commit()
_e5 = c2.execute("SELECT id, business_date, status FROM day_entry WHERE id=?", (e5,)).fetchone()
dr.noncash_day(c2, _e5, hw, pw, True)                                            # the cron, on the NEW files
stored0 = c2.execute("SELECT expected_p FROM darpan_kal_day WHERE business_date='2099-05-05'").fetchone()[0]
c2.close()
o5 = rs("apply")
k5 = q("SELECT expected_p, diff_p FROM darpan_kal_day WHERE business_date='2099-05-05'")[0]
a5j = [json.loads(x[0]) for x in q("SELECT after_json FROM audit_log WHERE action='s1000_resync' AND id>? AND after_json LIKE ?", A0, '%2099-05-05%')]
check("F8 a day the half-hourly re-sync booked first: Darpan's stored day re-decided (+Rs 599) and the rows claimed in one audit row",
      k5[0] - stored0 == X and len(a5j) == 2 and "CN99051" in (a5j[-1].get("booked_before") or []) and a5j[-1].get("kal"), (stored0, k5, o5[-300:]))
o6 = rs("apply")
check("F9 a second apply then adds nothing", len(q("SELECT 1 FROM audit_log WHERE action='s1000_resync' AND id>? AND after_json LIKE ?",
                                                    A0, '%2099-05-05%')) == 2, o6[-200:])
o7 = rs("undo")
check("F10 undo returns that day to S982's books: the cron's row out, Darpan's stored day as it was",
      not q("SELECT 1 FROM cash_adjustment WHERE day_entry_id=? AND reason LIKE 'STOCK credit note%'", e5) and
      q("SELECT expected_p FROM darpan_kal_day WHERE business_date='2099-05-05'")[0][0] == stored0, o7[-300:])

shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (len(P), len(P) + len(F)))
