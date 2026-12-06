#!/usr/bin/env python3
# walk_s1108.py -- kit S1108_BOOK_ON_READER. args: FIN_DIR COPY.db SPINE.db [--control]
# Proves on a copy: the reader follows a merged item; a struck pair is no conflict; the book pairs scanned lines only through the reader
# (o136 JAKMAC / o137 VOLITRA "came"); junk lines stay at paper level; paid + free summed; unsure never flags; 'likely' never closes or
# drops; the rest of the book unchanged. --control runs the FROM tree and expects reds.
import datetime as dt, os, shutil, sqlite3, sys, tempfile
FIN, DB, SPINE = [os.path.abspath(x) for x in sys.argv[1:4]]
CONTROL = "--control" in sys.argv
sys.path.insert(0, FIN)
os.environ["SPINE_DB"] = SPINE
import order_book as OB, bill_name as BN, item_name as IN   # noqa: E402
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
res = []
def ok(tag, cond, msg):
    res.append((tag, bool(cond))); print("%s %s  %s" % ("ok  " if cond else "RED ", tag, msg))
work = tempfile.mkdtemp(prefix="w1108_", dir=os.environ.get("TMPDIR") or os.path.expanduser("~"))
db = os.path.join(work, "f.db"); shutil.copy(DB, db)
con = sqlite3.connect(db)
BN.ensure(con); con.commit()
sp = IN.Spine(SPINE)
# W01 the reader follows his 'merged' answer (F-2005, DEEPAM)
k, c = BN.of_bill_line(con, "DEEPAM PHARMA", "THRO C-A-P TAB", sp)
ok("W01", k == IN.key_of("THIO Q AP", sp), "DEEPAM 'THRO C-A-P TAB' -> %s (%s); THIO Q AP TAB merged into THIO Q AP" % (k, c))
# W02 MAP_CONFLICT: the two live shapes -- DEEPAM merged, YUVIKA struck
con.execute("INSERT OR IGNORE INTO s454_item_name_seen (supplier_norm, scan_norm, bill_id, asset_bill_id, marg_item, bill_date, seen_at) VALUES (?,?,?,?,?,?,?)",
            ("DEEPAM PHARMA", "THRO C A P TAB", 900001, 1, "THIO Q AP", "2026-11-01", "w"))
con.execute("INSERT OR IGNORE INTO s454_item_name_seen (supplier_norm, scan_norm, bill_id, asset_bill_id, marg_item, bill_date, seen_at) VALUES (?,?,?,?,?,?,?)",
            ("YUVIKA SURGICALS", "TY ELASTIC WRIST SPLINT RT L", 900002, 2, "TYNOR WRIST SPL RT L ELASTI", "2026-11-20", "w"))
con.execute("INSERT OR IGNORE INTO s454_item_name_seen (supplier_norm, scan_norm, bill_id, asset_bill_id, marg_item, bill_date, seen_at) VALUES (?,?,?,?,?,?,?)",
            ("YUVIKA SURGICALS", "TY ELASTIC WRIST SPLINT RT L", 900003, 3, "TYNOR WRIST SPLINT RT L ELA", "2026-09-01", "w"))   # the live shape: the pre-10-Oct name
con.commit()
import item_check as IC  # noqa: E402
before = BN.conflicts(con, sp)
IC.strike(con, "YUVIKA SURGICALS", "TY ELASTIC WRIST SPLINT RT L", "walk", "TYNOR WRIST SPLINT LF L ELA")
after = BN.conflicts(con, sp)
cur, _al = IN._table(sp)
def _bad(nm):                                                   # a name the rule must keep out of a conflict
    k = IN.key_of(nm, sp)
    if hasattr(BN, "_follow"):
        k = BN._follow(k, BN._merged(con, sp))
    d = cur.get(k) or {}
    return (bool(d.get("gone")) and int(d.get("n_names") or 1) > 1) or nm in ("THIO Q AP TAB", "TYNOR WRIST SPLINT LF L ELA")
wrong = [a for a in after if a[1] == "THRO C A P TAB" or any(_bad(x) for x in [a[2]] + list(a[3]))]
ok("W02", not wrong and (CONTROL or len(after) <= len(before)), "MAP_CONFLICT after his strike: %d -- %s" % (len(after), "; ".join(
    "%s | %s: %s vs %s" % (a[0], a[1], a[2], ", ".join(a[3])) for a in after) or "none"))
# W10 a real conflict is never hidden: the RT spelling paired by a paper with the CURRENT left-hand item
con.execute("INSERT OR IGNORE INTO s454_item_name_seen (supplier_norm, scan_norm, bill_id, asset_bill_id, marg_item, bill_date, seen_at) VALUES (?,?,?,?,?,?,?)",
            ("YUVIKA SURGICALS", "TY ELASTIC WRIST SPLINT RT L", 900004, 4, "TYNOR WRIST SPL LF L ELASTI", "2026-10-16", "w"))
con.commit()
real = [a for a in BN.conflicts(con, sp) if a[0] == "YUVIKA SURGICALS" and a[1] == "TY ELASTIC WRIST SPLINT RT L"]
ok("W10", real and {"TYNOR WRIST SPL RT L ELASTI", "TYNOR WRIST SPL LF L ELASTI"} <= set([real[0][2]] + list(real[0][3])),
   "a planted real conflict (RT spelling vs the current LF item) still reported: %s" % ("; ".join("%s vs %s" % (a[2], ", ".join(a[3])) for a in real) or "NOT REPORTED"))
con.execute("DELETE FROM s454_item_name_seen WHERE bill_id=900004"); con.commit()
# the scene: 01-Dec's two bills not yet in Marg; the papers read
for sn, bno in (("GUNINA PHARMACEUTICALS PVT LTD", "103193"), ("GUNINA PHARMACEUTICALS PVT LTD", "103255"), ("JANTA PHARMACEUTICALS", "29143")):
    con.execute("DELETE FROM purchase_line WHERE supplier_norm=? AND bill_no=?", (sn, bno))
con.execute("DELETE FROM purchase_line WHERE supplier_norm='GUNINA PHARMACEUTICALS PVT LTD' AND bill_no='98889' AND item='MEETRAX 10'")
con.execute("UPDATE purchase_order_line SET arrived_by='', arrived_at=NULL, supplied=NULL, missing=0 WHERE id=295")
con.commit()
G, J = OB.sup_key("GUNINA PHARMACEUTICALS PVT LTD"), OB.sup_key("JANTA PHARMACEUTICALS")
B = OB.sup_key("BASS PHARMA DISTRIBUTORS PVT LTD"); D = OB.sup_key("DEEPAM PHARMA")
def rd(sn, item, qty, sid, stamp, day):
    return dict(src="scan", sn=sn, bill_no="", day=day, at=day + "T12:00:00", item=item, qty=qty, scan_id=sid, stamp=stamp)
read = [rd(G, "JAKMAC 5MG TAB", 25.0, 9001, "B-9001", "2026-12-01"), rd(G, "JAKMAC 5MG TAB", 5.0, 9001, "B-9001", "2026-12-01"),
        rd(J, "VOLITRA APS SPRAY 1'S", 10.0, 9002, "B-9002", "2026-12-01"),
        rd(D, "1.00", 1.0, 9003, "B-9003", "2026-12-01"), rd(D, "33BRC-06", 1.0, 9003, "B-9003", "2026-12-01"),
        rd(B, "Copper Wire 1.5mm", 2.0, 9004, "B-9004", "2026-12-01"),
        rd(G, "MEETRAX 10MG TAB 10X10", 10.0, 9005, "B-9005", "2026-11-21")]
now = dt.datetime(2026, 12, 6, 12, 0, tzinfo=IST)
bk = OB.build(con, now=now, spine_path=SPINE, assets=False, scans=(read, []))
L = {l["line_id"]: l for l in bk["lines"]}
ok("W03", L[340]["state"] == "came" and "B-9001" in L[340]["reason"], "o136 JAKMAC line 340: %s -- %s" % (L[340]["state"], L[340]["reason"]))
ok("W04", L[341]["state"] == "came" and "B-9002" in L[341]["reason"], "o137 VOLITRA line 341: %s -- %s" % (L[341]["state"], L[341]["reason"]))
fl = bk["flags"]
ok("W05", not any(f["item"] in ("1.00", "33BRC-06") for f in fl) and sum(1 for e in bk["events"] if e["kind"] == "paper_line") == 2,
   "junk lines: flagged %d; paper level %d" % (sum(1 for f in fl if f["item"] in ("1.00", "33BRC-06")), sum(1 for e in bk["events"] if e["kind"] == "paper_line")))
jk = [e for e in bk["events"] if e["kind"] == "came_unordered" and e["ref"] == "B-9001"]
ok("W06", abs(L[340]["came_packs"] - 30) < 1e-6 and not jk, "paid 25 + free 5 on one paper: line 340 took %s packs; JAKMAC left unordered %d" % (L[340]["came_packs"], len(jk)))
ok("W07", not any("Copper" in f["item"] for f in fl) and any(e["kind"] == "came_unsure" and "Copper" in e["item"] for e in bk["events"]),
   "unsure 'Copper Wire 1.5mm': flagged %s; noted came_unsure %s" % (any("Copper" in f["item"] for f in fl), any(e["kind"] == "came_unsure" for e in bk["events"])))
lk = BN.of_bill_line(con, G, "MEETRAX 10MG TAB 10X10", sp)
ok("W08", lk[1] == "likely" and L[295]["state"] in ("on_the_way", "still_to_come") and "item likely" in L[295]["reason"],
   "line 295 (o112 MEETRAX 10, only a 'likely' paper line %s, past its window): %s -- %s" % (lk, L[295]["state"], L[295]["reason"]))
# W09 the rest of the book: with no scans the book is the same line for line as the live version's
con2 = sqlite3.connect(DB)
nb = OB.build(con2, now=now, spine_path=SPINE, assets=False, scans=([], []))
sig = lambda b: sorted((l["line_id"], l["state"], l["reason"], round(l["came_packs"], 2)) for l in b["lines"])
import json  # noqa: E402
ref = os.environ.get("W1108_REF") or os.path.join(work, "ref.json")
if CONTROL:
    json.dump(sig(nb), open(ref, "w"))
    ok("W09", True, "no-scan book of the live version written as the reference (%d lines)" % len(nb["lines"]))
else:
    want = [tuple(x) for x in json.load(open(ref))] if os.path.exists(ref) else None
    ok("W09", want is not None and sig(nb) == want, "no-scan book vs the live version's: %s" % (
        "reference missing" if want is None else "%d lines, %d differ" % (len(want), len(set(sig(nb)) ^ set(want)))))
real = os.environ.get("W1108_REAL")                               # the real book on the copy, with the real scans (information)
if real:
    rb = OB.build(con2, now=dt.datetime.now(IST), spine_path=SPINE, assets=True)
    json.dump(dict(lines=sig(rb), flags=sorted((f["sn"], f["item"], f["ref"], f["why"]) for f in rb["flags"]), counts=rb["counts"],
                   scans=rb["scans"]), open(real, "w"), default=str)
con2.close()
n_ok = sum(1 for _t, v in res if v)
print(("CONTROL: %d/%d went red as they must" % (len(res) - n_ok, len(res))) if CONTROL else ("S1108 walk %d/%d" % (n_ok, len(res))))
