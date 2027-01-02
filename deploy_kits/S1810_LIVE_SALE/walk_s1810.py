#!/usr/bin/env python3
"""walk_s1810.py -- S1810_LIVE_SALE on a COPY. usage: --fin <finance folder> --ingest <marg_ingest folder> --db <copy of finance.db> [--dump dir]
Made-up printed bills, through the PC's own door, a stand-in reader, and the owner's page.  Last line RESULT n/n."""
import base64, datetime as D, json, os, re, sqlite3, stat, struct, sys, zlib
A = dict(zip(sys.argv[1::2], sys.argv[2::2])); sys.dont_write_bytecode = True; DB = os.path.abspath(A["--db"]); SEEN = DB + ".seen"; EYE = DB + ".reader"
open(EYE, "w").write("#!/bin/sh\ntail -c +9 \"$3\"\n"); os.chmod(EYE, 0o700)                   # the stand-in reader: a made-up band carries its own answer
os.environ.update(FINANCE_MARG_TOKEN="walk", S722_SEEN_FILE=SEEN, FINANCE_DB=DB, LIVE_SALE_OCR_PY=EYE, LIVE_SALE_LOCK=DB + ".lk")
sys.path[:0] = [os.path.abspath(A["--fin"]), os.path.abspath(A["--ingest"])]
from flask import Flask, jsonify
import marg_door as MD
import marg_ingest as MI, marg_take as MT; MI.DB_DEFAULT = DB; took = []
MT.take = lambda raw, name='', source='': (took.append(name), dict(status='REFUSED', md5='', type='', variant='', verdict='REFUSED', lines=0, kept=0, stamp='', date_from='', date_to='', reason='walk'))[1]   # no real file is written
con = sqlite3.connect(DB, timeout=60); con.row_factory = sqlite3.Row; OWNER = [True]
def req(*roles, unit="medical"): return ({"user": "manoj", "username": "manoj", "roles": ["checker"]}, None) if OWNER[0] else (None, (jsonify(ok=False), 403))
app = Flask("walk"); MD.init(app, lambda: con, req); W = app.test_client()
try: import live_sale as L, live_sale_read as LR
except ImportError: L = LR = None
ok = n = 0
def T(name, f):
    global ok, n
    n += 1
    try: v, w = f(), ""
    except Exception as e: v, w = False, "  [%s: %s]" % (type(e).__name__, str(e)[:140])          # noqa: BLE001
    ok += bool(v); print(("ok    " if v else "FAIL  ") + name + w)
T0 = (D.datetime.utcnow() + D.timedelta(hours=5, minutes=30)).date(); d0, y = T0.isoformat(), (T0 - D.timedelta(days=1)).isoformat(); H = {"X-Finance-Marg": "walk"}
if L: L.now = lambda: D.datetime.combine(T0, D.time(18, 30)); L.later = L.read_all; L.heard = lambda cx: d0 + " 18:28:00"
q = lambda s, *a: (lambda r: r[0] if r else None)(con.execute(s, a).fetchone())
F = [("VOUCHER", 9), ("DATE", 8), ("USERDETAIL", 25), ("ITEMNAM", 45), ("PACK", 12), ("RATE", 14), ("RATEACT", 12), ("GTOTAL", 14)]
def tab(v, day, kind, rows):
    """rows: (medicine, pack, rate, amount, after the discount)"""
    w = 1 + sum(z for _n, z in F); h = 32 + 32 * len(F) + 1; b = struct.pack("<BBBBIHH20x", 0x30, 27, 1, 1, len(rows), h, w)
    for k, z in F: b += k.encode().ljust(11, b"\0") + b"C" + b"\0" * 4 + bytes([z]) + b"\0" * 15
    b += b"\r"
    for m, pk, r, a, g in rows:
        x = dict(VOUCHER=str(v), DATE=day.replace("-", ""), USERDETAIL="WALK" + kind, ITEMNAM=m, PACK="%.4f" % pk if pk else "", RATE="%.4f" % r, RATEACT="%.2f" % a, GTOTAL="%.2f" % g)
        b += b" " + b"".join(x[k].encode().ljust(z) for k, z in F)
    return b
PNG = b"\x89PNG\r\n\x1a\n"
def post(v, at, rows, kind="S", day=d0, no="", who="", job=None, band=True, h=None, raw=None, **more):
    b = dict(k="%s-%s-%d" % (at[:10].replace("-", ""), at[11:].replace(":", ""), job or v % 1000), at=at, table=base64.b64encode(zlib.compress(raw or tab(v, day, kind, rows))).decode(), **more)
    if band: b["band"] = base64.b64encode(PNG + json.dumps(dict(bill_no=no, who=who)).encode()).decode()
    return W.post("/finance/api/marg-file", json=b, headers=dict(H, **{"X-Marg-Note": "printed"}, **(h or {})))
day_ = lambda: W.get("/finance/live-sale/api/day").get_json()
con.execute("DROP TABLE IF EXISTS live_sale_print")
for t in ("sale_bill", "sale_line_item"): con.execute("DELETE FROM %s WHERE business_date>=?" % t, (y,))
con.execute("DELETE FROM sale_line_item WHERE bill_no='A005091'")
con.execute("DELETE FROM sale_bill WHERE bill_no>='A005000' AND bill_no LIKE 'A%'"); con.execute("DELETE FROM day_noncash_bill WHERE bill_date=?", (y,))
cols = [r[1] for r in con.execute("PRAGMA table_info(sale_bill)")]
def marg(no, p, day=y, cn=0):
    x = dict(unit="medical", business_date=day, bill_no=no, gross_p=p, disc_p=0, tax_p=0, drcr_p=0, net_p=p, cash_p=p, noncash_p=0, is_credit_note=cn, round_p=0, source_name="w", source_stamp="w", source_md5="w", written_at="w")
    con.execute("INSERT INTO sale_bill (%s) VALUES (%s)" % (",".join(cols), ",".join("?" * len(cols))), [x.get(c) for c in cols])
con.commit(); mi0 = q("SELECT COUNT(*) FROM mi_file"); TAB = lambda m="WALK TAB 1*10", a=100.0, g=None, r=100.0, pk=10: (m, pk, r, a, a if g is None else g)
T("W01 the door says it takes printed bills", lambda: W.get("/finance/api/marg-file", headers=H).get_json()["printed"] is True)
T("W02 a wrong key is refused", lambda: post(1000001, d0 + " 10:10:00", [TAB()], h={"X-Finance-Marg": "x"}).status_code == 401)
T("W03 a bill is taken, its number and name are read, the picture is thrown away", lambda: post(1000001, d0 + " 10:10:00", [TAB(a=255.4), TAB("WALK SYP 15ML", 209.53, r=209.53, pk=0)], no="A005101", who="SAMPLE A 1234").get_json()["new"] == 1
  and tuple(con.execute("SELECT bill_no, who, band, gross_p, net_p, day FROM live_sale_print").fetchone()) == ("A005101", "SAMPLE A 1234", None, 46493, 46500, d0))
T("W04 the same print sent twice is one", lambda: post(1000001, d0 + " 10:10:00", [TAB()], no="A005101").get_json()["new"] == 0 and q("SELECT COUNT(*) FROM live_sale_print") == 1)
T("W05 nothing of it becomes a Marg report", lambda: not took and q("SELECT COUNT(*) FROM mi_file") == mi0)
T("W06 medicines with their quantity: loose ones by the pack, a bottle as one", lambda: [x[:2] for x in day_()["bills"][0]["lines"]] == [["WALK TAB", "25.54"], ["WALK SYP 15ML", "1"]])
def bad():
    z = [post(1, d0 + " 10:00:00", [], raw=b"junk" * 50).status_code, post(5, "today", [TAB()]).status_code, W.post("/finance/api/marg-file", json=[1], headers=dict(H, **{"X-Marg-Note": "printed"})).status_code]
    return z == [400, 400, 400] and q("SELECT COUNT(*) FROM live_sale_print") == 1
T("W07 what is no bill is refused and not kept", bad)
def more():
    post(1000002, d0 + " 11:20:00", [TAB(a=500, g=450)], no="A005102", who="SAMPLE B"); post(1000004, d0 + " 12:05:00", [TAB(a=300)], no="A005104"); post(1000005, d0 + " 12:30:00", [TAB(a=100)], kind="R", no="CN00901", who="SAMPLE A"); j = day_()
    return (j["sum"], j["n"], j["r"], j["rsum"], j["last"]) == ("₹1,115", 3, 1, "₹100", "12:30") and j["bills"][0]["ret"] and j["bills"][0]["net"] == "−₹100" and j["bills"][2]["disc"] == "₹50" and dict((h, p) for h, p, _w in j["hours"])[11] == 45000
T("W08 the day's sum, its bills and its return, the discount, the hours", more)
T("W09 a number that was not printed is said", lambda: [x[0] for x in day_()["look"]] == ["Bill A005103 was not printed"])
def blind():
    post(1000003, d0 + " 11:50:00", [TAB(a=70)], no="", who=""); j = day_()
    return not [x for x in j["look"] if "not printed" in x[0]] and [b for b in j["bills"] if b["at"] == "11:50"][0]["no"] == "" and j["n"] == 4 and q("SELECT tries FROM live_sale_print WHERE voucher='1000003'") >= 1
T("W10 a bill whose number could not be read counts, and may be the missing one", blind)
def again():
    for _i in range(4): L.on_beat(lambda: sqlite3.connect(DB))
    return q("SELECT COUNT(*) FROM live_sale_print WHERE band IS NOT NULL") == 0 and q("SELECT tries FROM live_sale_print WHERE voucher='1000003'") == 3
T("W11 it is tried three times at the PC's beats, then the picture goes", again)
def twice():
    post(1000002, d0 + " 11:20:20", [TAB(a=500, g=450)], kind="", no="A005102", job=77); a = [x[0] for x in day_()["look"]]; post(1000002, d0 + " 13:00:00", [TAB(a=500, g=450)], kind="", no="A005102", job=78); j = day_(); post(1000004, d0 + " 13:10:00", [TAB(a=200)], no="A005104", job=79); k = day_()
    return not [x for x in a if "again" in x] and ["Bill A005102 was printed again", "11:20, 13:00"] in j["look"] and j["sum"] == "₹1,185" and ["Bill A005104 was changed after printing", "₹300 at 12:05, then ₹200 at 13:10"] in k["look"] and k["sum"] == "₹1,085" and k["n"] == 4
T("W12 printed again: counted once, said after a minute; a changed bill counts as changed, and is said", twice)
T("W13 two bills never share a number: the doubtful reading is none", lambda: post(1000009, d0 + " 14:00:00", [TAB(a=10)], no="A005101").status_code == 200 and q("SELECT bill_no FROM live_sale_print WHERE voucher='1000009'") == "")
T("W14 yesterday before Marg's report: only said", lambda: (post(900001, y + " 10:00:00", [TAB(a=100)], day=y, no="A005090"), day_()["prev"])[1]["marg"] is None and day_()["prev"]["printed"] == 1)
def checked():
    for v, a, no, t in ((900002, 200, "A005091", "10:30"), (900003, 300, "", "11:00"), (900004, 400, "A005093", "11:30"), (900005, 55, "", "12:00")): post(v, "%s %s:00" % (y, t), [TAB("WALK TAB 1*10", a)], day=y, no=no)
    post(900006, y + " 12:30:00", [TAB(a=36)], day=y, kind="R", no="CN00900")
    for no, p in (("A005090", 10000), ("A005091", 15000), ("A005092", 30000), ("A005094", 40000)): marg(no, p)
    marg("CN00900", -3600, cn=1); con.execute("INSERT INTO day_noncash_bill (%s) VALUES (%s)" % (",".join(NC), ",".join("?" * len(NC))), [NX.get(c, 0) for c in NC])
    con.execute("INSERT INTO sale_line_item (day_entry_id, ingest_batch_id, unit, business_date, bill_no, is_return, seq, item_name, item_key, pack, qty_raw, amount_p) VALUES (?,1,'medical',?,'A005091',0,1,'WALK TAB','WALK TAB','1*10','1:5',10000)", (NX["day_entry_id"], y)); con.commit(); p = day_()["prev"]
    return p["ok"] == 3 and p["marg"]["n"] == 4 and p["marg"]["net"] == "₹914" and p["diff"] == [["A005091", "10:30", "WALK TAB 20 on the bill, 15 in Marg", "₹200", "Marg ₹150"], ["A005093", "11:30", "The bill is not in Marg's report", "₹400", "not in Marg"], ["Number not read", "12:00", "No bill of this amount is left in Marg's report", "₹55", "not found"]] \
        and p["never"] == [["A005094", "Home medicine", "₹400"]]
NC = [r[1] for r in con.execute("PRAGMA table_info(day_noncash_bill)") if r[1] != "id"]; NX = dict(unit="medical", bill_date=y, head="home_medicine", bill_no="A005094", amount_p=40000, status="open", entered_by="walk", entered_at=y, day_entry_id=q("SELECT MAX(id) FROM day_entry"), noncash_uid="walk1", head_text="", patient_ref_id=None, settled_ref=None, settled_at=None, note=None)
T("W15 yesterday against Marg's report: agree, different with the medicine, not in Marg, never printed", checked)
T("W16 the first number of the day follows the last one in Marg", lambda: (con.execute("DELETE FROM live_sale_print WHERE voucher IN ('1000003','1000009')"), con.commit(), "Bill A005095, A005096, A005097, A005098, A005099 and 2 more were not printed" in [x[0] for x in day_()["look"]])[2])
def html():
    h = W.get("/finance/live-sale"); t = h.get_data(as_text=True); post(1000011, d0 + " 15:00:00", [TAB("</script><b>x", 5)], no="A005105", who="<b>x"); u = W.get("/finance/live-sale").get_data(as_text=True)
    if A.get("--dump"): open(os.path.join(A["--dump"], "live.html"), "w").write(t)
    return h.status_code == 200 and "__DATA__" not in t and "Sanjeevni live sale" in t and u.count("</script>") == t.count("</script>") and "no-store" in h.headers["Cache-Control"]
T("W17 the page opens; a strange name cannot break it", html)
def others():
    OWNER[0] = False
    try: return [W.get(p).status_code for p in ("/finance/live-sale", "/finance/live-sale/api/day", "/finance/live-sale/api/healthz")] == [403] * 3
    finally: OWNER[0] = True
T("W18 his page alone", others)
def offed():
    L.off = lambda: True
    try: return W.get("/finance/api/marg-file", headers=H).get_json()["printed"] is False and post(1000020, d0 + " 16:00:00", [TAB()]).status_code == 503 and W.get("/finance/live-sale/api/day").status_code == 503
    finally: L.off = lambda: False
T("W19 switched off: the door says so and the PC keeps its bills", offed)
T("W20 the medical PC silent for long is said", lambda: (setattr(L, "heard", lambda cx: d0 + " 17:00:00"), day_()["quiet"])[1] == "17:00")
T("W21 the reader picks the number beside 'Bill' and the name on the patient's line, never a phone number", lambda: LR.pick([(375, 67, "Bi11: A0O5724"), (12, 91, "Patient F2:"), (146, 94, "9" * 10 + " Name:"), (351, 93, "SAMPLE ONE 8687"), (900, 93, "ITEM"), (8, 190, "Last Bill : A005723:1.00")]) == ("A005724", "SAMPLE ONE 8687")
  and LR.pick([(0, 60, "No. CN00362")])[0] == "CN00362" and LR.pick([(0, 60, "A005001"), (0, 70, "A005002")])[0] == "")
print("RESULT %d/%d" % (ok, n)); sys.exit(0 if ok == n else 1)
