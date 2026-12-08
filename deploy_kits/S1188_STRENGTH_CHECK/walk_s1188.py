#!/usr/bin/env python3
"""walk_s1188.py -- S1188_STRENGTH_CHECK walked on a COPY of finance.db (never the live file).
usage: walk_s1188.py <copy.db> <kit to dir> <finance code dir (the live files)> [mutant]
Prints one line per check and 'WALK n/m'. Exit 0 only when every check is green."""
import datetime as dt, json, sqlite3, sys
db, kd, fin = sys.argv[1:4]
MUT = sys.argv[4] if len(sys.argv) > 4 else ""
sys.path[:0] = [kd, fin]
import pharm_alert as PA, strength_check as SC   # noqa: E402
PA.CLOCK = SC.CLOCK = dt.datetime(2026, 12, 9, 10, 0, 0)
PA.PUSHER = lambda *a: True
con = sqlite3.connect(db)
PA.ensure(con); SC.ensure(con)
con.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('alert.on','1','walk')")
con.execute("UPDATE setting SET value='1' WHERE key='strength.on'"); con.commit()
res = []
def ok(name, cond, info=""):
    res.append(bool(cond)); print("%s %s %s" % ("ok  " if cond else "RED ", name, str(info)[:300]))
q = lambda s, a=(): [tuple(r) for r in con.execute(s, a).fetchall()]
LIVE = " AND key NOT LIKE '%:undone:%'"

DET = {}
for sid, d in con.execute("SELECT asset_bill_id, detail FROM purchase_sarvam_check"):
    try:
        DET[sid] = [i.get("scan_item") or "" for i in json.loads(d or "{}").get("items", [])]
    except ValueError:
        pass
MADE = {990001: ["POWERGESIC 100 POUTH 1'S", "VOLITRA APS SPRAY 1'S"], 990002: ["POWERGESIC 100 POUTH 1'S"],
        990003: ["JARDIANCE 25MG 10'S"], 990004: ["G DRESS 10 GM"], 990006: ["UNISON KNEE SUPP HINGED L", "TYNOR ANKLE BINDER (M)"],
        990007: ["TYNOR WRIST SPLINT LEFT M ELASTIC"]}
def reader(sid):
    if sid in MADE:
        return MADE[sid]
    try:
        import provisional_s781 as P7
        got = P7.scan_lines(int(sid))
        if got:
            return [str(x.get("name") or "") for x in got]
    except Exception:
        pass
    return DET.get(sid, [])
SC.SCAN_READER = reader
if MUT == "packword":
    _os = SC.of_scan
    def _o2(fams, name):
        return _os(fams, " ".join(t.replace("'S", "") for t in str(name).split()))
    SC.of_scan = _o2
if MUT == "autobox":
    _sc = SC.scan
    def _s2(con, dry=False):
        r = _sc(con, dry)
        if not dry:
            con.execute("UPDATE strength_case SET want_return_at=COALESCE(want_return_at, ?) WHERE kind='strength'", (SC.stamp(),)); con.commit()
            for x in PA._rows(con, "SELECT id FROM strength_case WHERE want_return_at IS NOT NULL AND returned_at IS NULL"):
                SC.put_in_box(con, x["id"], None)
        return r
    SC.scan = _s2
if MUT == "checkloose":
    def _ck(con, alert, step):
        d = PA._jl(alert.get("data"), {}); f = SC.families(con)
        got = SC._sets(f, [SC.of_marg(f, l["item"]) for l in SC.marg_lines(con, d.get("bill_id") or 0)])
        return set(d.get("scanned") or []) <= got.get(d.get("fam"), set())
    PA.register(SC.KIND_B, check=_ck)

def ins(table, **v):
    cols = {r[1]: (r[3], r[4], r[5]) for r in con.execute("PRAGMA table_info(%s)" % table)}
    for c, (nn, dflt, pk) in cols.items():
        if nn and dflt is None and not pk and c not in v:
            v[c] = 0
    con.execute("INSERT INTO %s (%s) VALUES (%s)" % (table, ",".join(v), ",".join("?" * len(v))), tuple(v.values()))
def export(md5):
    ins("purchase_export", md5=md5, type="BILLITEMWISE", file=md5, period_from="2026-12-01", period_to="2026-12-31", export_stamp="20261209-100000",
        received_at="2026-12-09T10:00:00")
def mline(bill, item, md5, qty=2, batch="WB1"):
    ins("purchase_line", supplier_norm="JANTA PHARMACEUTICALS", bill_no=bill, bill_date="2026-12-08", month="2026-12", item=item, packing="1*2",
        batch=batch, qty=qty, rate_p=17800, purchase_rate_p=17800, net_rate_p=17800, direction="PURCHASE", source_md5=md5, cur=1)
def mbill(bid, bill):
    ins("purchase_bill", id=bid, supplier_norm="JANTA PHARMACEUTICALS", supplier="JANTA PHARMACEUTICALS BAREILLY", bill_no=bill, bill_date="2026-12-08",
        month="2026-12", amount_p=35600, source_md5="walk_s1188")
def order(oid, sid, item, vendor="JANTA PHARMACEUTICALS"):
    ins("order_book_line", line_id=oid, order_id=oid, sn=vendor, vendor=vendor, item=item, day="2026-12-07", at="2026-12-07T11:00:00", packs=5, pack_size=2,
        state="open", built_at="2026-12-09T10:00:00")
    ins("order_scan_tie", order_id=oid, asset_bill_id=sid, stamp="W", scan_at="2026-12-08T10:00:00", tied_at="2026-12-08T10:00:00", how="walk")

# L1 the live copy, dry, as it stands
r = SC.scan(con, dry=True)
ok("L1 the live copy: the families found; the dry pass runs", len(SC.families(con)) >= 6 and "POWERGESIC # PATCH" in SC.families(con), r)
print("     the live copy's cases (strength.since %s): %s" % (PA.setting(con, "strength.since"), r["cases"] or "none"))
NREAL = len(r["cases"])
ok("L2 the strength words: POWERGESIC 200 POUTH 1'S = 200; JARDIANCE 25MG 10'S = 25 (10'S a pack word)",
   SC.of_scan(SC.families(con), "POWERGESIC 200 POUTH 1'S") == ("POWERGESIC # PATCH", "200")
   and SC.of_scan(SC.families(con), "JARDIANCE 25MG 10'S") == ("JARDIANCE #", "25"))

# A: ordered 200, the scan reads 100
order(990001, 990001, "POWERGESIC 200 PATCH"); order(990003, 990003, "JARDIANCE 25"); con.commit()
r = SC.scan(con)
a = q("SELECT id, head_en, owner_buttons FROM pharm_alert WHERE kind='strength'" + LIVE + " AND key LIKE 'strength:990001:%'")
ok("A1 raised: ordered 200, bill scan reads 100", len(a) == 1 and "POWERGESIC PATCH · Janta · order of 07-12 — ordered 200, bill scan reads 100" in a[0][1], (r, a))
aid = a[0][0] if a else 0
ok("A1b JARDIANCE 25 ordered, scan '25MG 10'S': nothing", not q("SELECT 1 FROM pharm_alert WHERE key LIKE 'strength:990003:%'"))
st = {s["person"]: s for p in ("reception", "darpan") for s in PA.open_for(con, p) if s["alert_id"] == aid}
ok("A2 reception 'Dekh liya'; Darpan 'Box sahi hai' / 'Dealer ko wapsi'; him 'Put in the return box'",
   st.get("reception") and [b[0] for b in st["reception"]["btns"]] == ["seen"] and st.get("darpan") and [b[0] for b in st["darpan"]["btns"]] == ["box_ok", "return"]
   and a and "return_box" in a[0][2] and "Bill par: 100" in st["darpan"]["body_hi"])
ok("A2b his phone queued", bool(q("SELECT 1 FROM owner_notice WHERE key=?", ("pharm_alert:%d" % aid,))))
n0 = q("SELECT COUNT(*) FROM preturn_line")[0][0] if PA._table(con, "preturn_line") else 0
ok("A3 nothing in the return box by itself", (q("SELECT COUNT(*) FROM preturn_line")[0][0] if PA._table(con, "preturn_line") else 0) == n0)
PA.load_kinds(con); PA.HANDLERS.update({})
code, m = PA.tap(con, st["darpan"]["id"] if st.get("darpan") else 0, "return", "darpan", "darpan")
ok("A4 Darpan 'Dealer ko wapsi' before Marg holds the bill: his wish kept, the box not yet",
   code == 200 and q("SELECT want_return_by, returned_at FROM strength_case WHERE alert_id=?", (aid,)) == [("darpan", None)])
mbill(990001, "W1"); export("walk1188a"); mline("W1", "POWERGESIC 100 PATCH", "walk1188a"); mline("W1", "VOLITRA APS SPRAY", "walk1188a")
ins("purchase_scan_link", bill_id=990001, asset_bill_id=990001, grade="CONFIRMED", matched_on="walk", linked_at="2026-12-09T10:00:00"); con.commit()
r = SC.scan(con)
pl = q("SELECT l.item, l.qty, l.reason FROM preturn_line l WHERE l.item='POWERGESIC 100 PATCH' AND l.batch='WB1'")
ok("A5 Amir enters the bill (Marg 100 = the scan): the scan puts it in the return box, reason wrong; no Amir alert",
   r["boxed"] == 1 and pl == [("POWERGESIC 100 PATCH", 2, "wrong")] and not q("SELECT 1 FROM pharm_alert WHERE key LIKE 'strength_marg:990001:%'"), (r, pl))
okk, msg = PA.owner_action(con, aid, "return_box", "manoj")
ok("A6 his button after: 'Already in the return box', never twice", "Already" in str(msg) and len(q("SELECT 1 FROM preturn_line WHERE item='POWERGESIC 100 PATCH' AND batch='WB1'")) == 1, msg)
PA.tap(con, st["reception"]["id"] if st.get("reception") else 0, "seen", "reception", "shivani")
ok("A7 both steps done: settled", q("SELECT settled_how FROM pharm_alert WHERE id=?", (aid,)) == [("all done",)])

# A for the orthotics (his 09:31): ordered KNEE SUPPORT M HINGED, the bill reads L; ANKLE BINDER M TYNOR ordered and read M
f = SC.families(con)
km = next((n for n in f.get(SC.of_scan(f, "KNEE SUPPORT M HINGED")[0], {}).values() if SC.of_marg(f, n)[1] == "M"), None)
am = SC.of_scan(f, "ANKLE BINDER M TYNOR") and f[SC.of_scan(f, "ANKLE BINDER M TYNOR")[0]].get("M")
order(990006, 990006, km); ins("order_book_line", line_id=990016, order_id=990006, sn="YUVIKA SURGICALS", vendor="YUVIKA SURGICALS", item=am, day="2026-12-07",
                                at="2026-12-07T11:00:00", packs=1, pack_size=1, state="open", built_at="2026-12-09T10:00:00")
wl = [n for n in SC.MEMBER if SC.fam_name(SC.MEMBER[n][0]) == "TYNOR WRIST SPLINT RT ELA" and SC.MEMBER[n][1] == "M"]
order(990007, 990007, wl[0] if wl else "none"); con.commit()
r = SC.scan(con)
o = q("SELECT head_en FROM pharm_alert WHERE key LIKE 'strength:990006:%'")
ok("O1 orthotics: ordered M, the bill reads L -- raised, by size; the binder ordered and read M -- nothing", len(o) == 1 and "ordered M, bill scan reads L" in o[0][0]
   and "KNEE SUPPORT" in o[0][0], (km, am, o))
ok("O2 a right-hand splint ordered, the bill reads a LEFT one: never judged as the same medicine", not q("SELECT 1 FROM pharm_alert WHERE key LIKE 'strength:990007:%'"), wl)

# an orthotic Amir entered M where the bill reads L: not raised here (his own screen shows it, his 09:41)
mbill(990006, "W6"); export("walk1188f"); mline("W6", km, "walk1188f", batch="WB6")
ins("purchase_scan_link", bill_id=990006, asset_bill_id=990006, grade="CONFIRMED", matched_on="walk", linked_at="2026-12-09T10:00:00"); con.commit()
SC.scan(con)
o3 = q("SELECT id, head_en FROM pharm_alert WHERE key LIKE 'strength_marg:990006:%'")
o3s = {s_["person"]: s_ for p in ("amir", "darpan") for s_ in PA.open_for(con, p) if o3 and s_["alert_id"] == o3[0][0]}
ok("O3 an orthotic Amir entered M, the bill reads L: raised by itself -- Amir's Marg step, Darpan told the shelf has L",
   len(o3) == 1 and "bill scan reads L, Marg entry M" in o3[0][1] and o3s.get("amir") and o3s["amir"]["need"] == "marg"
   and o3s.get("darpan") and "Shelf par L hai, Marg mein M." in o3s["darpan"]["body_hi"] and [b[0] for b in o3s["darpan"]["btns"]] == ["seen"], (o3, list(o3s)))

# B: Marg says 200, the scan 100
mbill(990002, "W2"); export("walk1188b"); mline("W2", "POWERGESIC 200 PATCH", "walk1188b", batch="WB2")
ins("purchase_scan_link", bill_id=990002, asset_bill_id=990002, grade="CONFIRMED", matched_on="walk", linked_at="2026-12-09T10:00:00")
# a bill whose scan missed a line (Marg 5 + 10, scan 10): never Amir's
mbill(990004, "W4"); export("walk1188d"); mline("W4", "G DRESS 5", "walk1188d", batch="WB4"); mline("W4", "G DRESS 10", "walk1188d", batch="WB5")
ins("purchase_scan_link", bill_id=990004, asset_bill_id=990004, grade="CONFIRMED", matched_on="walk", linked_at="2026-12-09T10:00:00"); con.commit()
r = SC.scan(con)
b = q("SELECT id, head_en FROM pharm_alert WHERE key LIKE 'strength_marg:990002:%'")
ok("B1 Amir's Marg 200 vs the scan's 100: raised", len(b) == 1 and "bill W2 — bill scan reads 100, Marg entry 200" in b[0][1], (r, b))
ok("B1b Marg 5 + 10, the scan reads 10 only: nothing (a line the scan missed)", not q("SELECT 1 FROM pharm_alert WHERE key LIKE 'strength_marg:990004:%'"))
bid = b[0][0] if b else 0
sa = [s for s in PA.open_for(con, "amir") if s["alert_id"] == bid]
sd2 = [s_ for s_ in PA.open_for(con, "darpan") if s_["alert_id"] == bid]
ok("B2b Darpan told: 'Shelf par 100 hai, Marg mein 200' + 'Dekh liya'", len(sd2) == 1 and "Shelf par 100 hai, Marg mein 200." in sd2[0]["body_hi"])
ok("B2 Amir's Marg step, no button, the mock-up's words", len(sa) == 1 and sa[0]["need"] == "marg" and sa[0]["btns"] == []
   and "Bill scan: 100\nMarg entry: 200\nBill dekh kar Marg sahi kijiye." in sa[0]["body_hi"])
t = PA.tick(con)
ok("B3 Marg not right yet: open", t["closed"] == 0 and len([s for s in PA.open_for(con, "amir") if s["alert_id"] == bid]) == 1, t)
export("walk1188c"); con.execute("UPDATE purchase_export SET superseded_by='walk1188c' WHERE md5='walk1188b'")
mline("W2", "POWERGESIC 200 PATCH", "walk1188c", batch="WB2"); mline("W2", "POWERGESIC 100 PATCH", "walk1188c", batch="WB2"); con.commit()
t = PA.tick(con)
ok("B4 Marg adds 100 but keeps 200: still open", t["closed"] == 0, t)
export("walk1188e"); con.execute("UPDATE purchase_export SET superseded_by='walk1188e' WHERE md5='walk1188c'")
mline("W2", "POWERGESIC 100 PATCH", "walk1188e", batch="WB2"); con.commit()
t = PA.tick(con)
ok("B5 Marg reads 100 only: Amir's step closed; open until Darpan's 'Dekh liya'", t["closed"] == 1 and q("SELECT settled_at FROM pharm_alert WHERE id=?", (bid,)) == [(None,)], t)
sd = [s_ for s_ in PA.open_for(con, "darpan") if s_["alert_id"] == bid]
PA.tap(con, sd[0]["id"] if sd else 0, "seen", "darpan", "darpan")
ok("B6 Darpan's 'Dekh liya': settled", q("SELECT settled_how FROM pharm_alert WHERE id=?", (bid,)) == [("all done",)])
# once, switches
r = SC.scan(con)
ok("C1 a second pass raises nothing, boxes nothing", r["raised"] == 0 and r["boxed"] == 0 and len(q("SELECT 1 FROM preturn_line WHERE batch='WB1'")) == 1, r)
order(990005, 990002, "POWERGESIC 200 PATCH"); con.commit()
con.execute("UPDATE setting SET value='0' WHERE key='strength.on'"); con.commit()
r0 = SC.scan(con)
con.execute("UPDATE setting SET value='1' WHERE key='strength.on'"); con.commit()
r1 = SC.scan(con)
ok("C2 off: nothing; on: the new order's case raised", r0["raised"] == 0 and r0["a"] == 0 and r1["raised"] == 1, (r0, r1))
n = sum(res); print("WALK %d/%d%s" % (n, len(res), (" (mutant %s)" % MUT) if MUT else ""))
sys.exit(0 if n == len(res) else 1)
