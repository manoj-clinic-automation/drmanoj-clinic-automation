#!/usr/bin/env python3
# walk_s1114.py -- kit S1114_READER_UNSURE_RENAME. args: FIN_DIR COPY.db SPINE.db ASSETS.db OUT.json [--control]
# Unit checks on a copy (the reader's word on a pair; the tracker's pairing; the bill check's pairing; the switch), then a DUMP of every
# pairing the two live pairers make on the real data (the last 60 days' pharmacy scans against their dealer's orders; this and last month's
# bill checks) -- compare_s1114.py sets the live version's dump beside this kit's. --control runs the FROM tree (S1112) and expects reds.
import datetime as dt, json, os, shutil, sqlite3, sys, tempfile
FIN, DB, SPINE, ASSETS, OUT = [os.path.abspath(x) for x in sys.argv[1:6]]
CONTROL = "--control" in sys.argv
sys.path.insert(0, FIN)
os.environ["SPINE_DB"] = SPINE
os.environ["ASSETS_DB"] = ASSETS
import purchase_app as PA  # noqa: E402
PA._assets_db = ASSETS
import order_track as OT, provisional_s781 as PV, bill_name as BN, item_name as IN  # noqa: E402
res = []
def ok(tag, cond, msg):
    res.append((tag, bool(cond))); print("%s %s  %s" % ("ok  " if cond else "RED ", tag, msg))
work = tempfile.mkdtemp(prefix="w1114_", dir=os.environ.get("TMPDIR") or os.path.expanduser("~"))
db = os.path.join(work, "f.db"); shutil.copy(DB, db)
con = sqlite3.connect(db); con.row_factory = sqlite3.Row
BN.ensure(con); con.commit()
G = "GUNINA PHARMACEUTICALS PVT LTD"; Y = "YUVIKA SURGICALS"
# the two map rows the checks lean on, as they stand live (written here when a copy predates them)
con.execute("INSERT OR IGNORE INTO s454_item_name (supplier_norm, scan_norm, scan_name, marg_item, learnt_at) VALUES (?,?,?,?,?)",
            (G, "JAKMAC 5MG TAB", "JAKMAC 5MG TAB", "JAKMAC 5", "w"))
con.execute("INSERT OR IGNORE INTO s454_item_name (supplier_norm, scan_norm, scan_name, marg_item, learnt_at) VALUES (?,?,?,?,?)",
            (Y, "TY ELASTIC WRIST SPLINT LF L", "TY ELASTIC WRIST SPLINT LF-(L)", "TYNOR WRIST SPL LF L ELASTI", "w"))
con.commit()
import item_check as IC  # noqa: E402
K = "KEDAR PHARMACEUTICAL"
con.execute("INSERT OR IGNORE INTO s454_item_name (supplier_norm, scan_norm, scan_name, marg_item, learnt_at) VALUES (?,?,?,?,?)",
            (K, IC.name_norm("LINVIZ 600TAB"), "LINVIZ 600TAB", "LINVIZ 600 6T", "w"))
con.execute("INSERT OR IGNORE INTO s454_item_name (supplier_norm, scan_norm, scan_name, marg_item, learnt_at) VALUES (?,?,?,?,?)",
            (Y, IC.name_norm("(Unison) Knee Immobilizer Long-XL"), "(Unison) Knee Immobilizer Long-XL", "KNEE IMMOBILIZER XL UNISON", "w"))
con.commit()
v1 = BN.verdict(con, G, "JAKMAC 5MG TAB", "JAKMAC 5")
v2 = BN.verdict(con, G, "JAKMAC 5MG TAB", "MEETRAX 10")
v3 = BN.verdict(con, G, "ZZQX UNHEARD 7", "JAKMAC 5")
ok("W01", (v1, v2, v3) == ("yes", "no", "maybe"), "S1112's word kept: JAKMAC 5MG TAB vs JAKMAC 5 %s . vs MEETRAX 10 %s . an unknown spelling %s" % (v1, v2, v3))
m = OT.match_lines(con, Y, ["TYNOR WRIST SPL RT L ELASTI"], [("TY ELASTIC WRIST SPLINT LF-(L)", "B-1")])
ok("W02", "TYNOR WRIST SPL RT L ELASTI" not in m, "LF paper line still never pairs the RT order line: %s" % (m or "no pair"))
v = BN.verdict(con, K, "FLEMCORT 6", "FLACORT 6"); m = OT.match_lines(con, K, ["FLACORT 6"], [("FLEMCORT 6", "B-3")])
ok("W03", v == "no" and not m, "a substitute stays another item: FLEMCORT 6 vs FLACORT 6 %s, paired %s" % (v, m or "no"))
v = BN.verdict(con, K, "LINVIZ 600TAB", "LINVIZ 600"); m = OT.match_lines(con, K, ["LINVIZ 600"], [("LINVIZ 600TAB", "B-4")])
ok("W04", v == "maybe" and "LINVIZ 600" in m, "two Marg names of one tablet: LINVIZ 600TAB (= LINVIZ 600 6T) vs LINVIZ 600 %s, paired %s" % (v, m or "no"))
v = BN.verdict(con, Y, "(Unison) Knee Immobilizer Long-XL", "KNEE IMMOBILIZER UNISON XL")
m = OT.match_lines(con, Y, ["KNEE IMMOBILIZER UNISON XL"], [("(Unison) Knee Immobilizer Long-XL", "B-5")])
ok("W05", v in ("maybe", "yes") and "KNEE IMMOBILIZER UNISON XL" in m, "a Marg rename not joined is never 'another item': %s, paired %s" % (v, m or "no"))
kin = getattr(BN, "kin", None)
cur = {k: dict(name=k) for k in ("LINVIZ 600", "LINVIZ 600 6T", "DROTIN DS TAB", "DROTIN TAB", "DFO 4X GEL", "DFO 4X SOLUTION", "CROCAL EXTRA TAB", "CROCAL SACHET", "FOLITRAX 15", "FOLITRAX 15 MG TAB")}
got = [kin(cur, a, b) if kin else None for a, b in (("LINVIZ 600", "LINVIZ 600 6T"), ("FOLITRAX 15", "FOLITRAX 15 MG TAB"), ("DROTIN DS TAB", "DROTIN TAB"),
                                                     ("DFO 4X GEL", "DFO 4X SOLUTION"), ("CROCAL EXTRA TAB", "CROCAL SACHET"))]
ok("W06", got == [True, True, False, False, False], "kin only for a pack / unit / missing form: %s" % got)
con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('order.reader_pair', '0')"); con.commit()
off = OT.match_lines(con, Y, ["TYNOR WRIST SPL RT L ELASTI", "JAKMAC 5"], [("TY ELASTIC WRIST SPLINT LF-(L)", "B-1"), ("JAKMAC 5MG TAB", "B-2")])
ok("W07", "JAKMAC 5" not in off, "the switch order.reader_pair 0 still gives the name score alone: %s" % (off or "none"))
con.execute("DELETE FROM setting WHERE key='order.reader_pair'"); con.commit()
con.close()
# the DUMP on the real data (a clean copy each)
real = sqlite3.connect(DB); real.row_factory = sqlite3.Row
dump = dict(match=[], diff=[])
try:
    import order_sheet as OS  # noqa: E402
    sup = OS._resolver(real)
    acon = sqlite3.connect("file:%s?mode=ro" % ASSETS, uri=True); acon.row_factory = sqlite3.Row
    since = (dt.date.today() - dt.timedelta(days=60)).isoformat()
    rows = [dict(r) for r in acon.execute("SELECT b.id, b.vendor, b.created_at, b.stamp_no, c.data FROM bills b JOIN claude_reading c ON c.bill_id=b.id "
                                          "WHERE b.kind='Pharmacy' AND c.ok=1 AND substr(b.created_at,1,10)>=? ORDER BY b.id, c.at", (since,))]
    acon.close()
    last = {}
    for r in rows:
        last[r["id"]] = r
    for sid, r in sorted(last.items()):
        try:
            names = [str(i.get("name") or "") for i in (json.loads(r["data"] or "{}").get("items") or []) if isinstance(i, dict) and i.get("name")]
        except ValueError:
            names = []
        sn = sup(r)
        if not sn or not names:
            continue
        day = str(r["created_at"])[:10]
        lo = (dt.date.fromisoformat(day) - dt.timedelta(days=45)).isoformat()
        items = sorted({x[0] for x in real.execute("SELECT l.item FROM purchase_order_line l JOIN purchase_order o ON o.id=l.order_id WHERE o.vendor=? "
                                                     "AND substr(o.created_at,1,10) BETWEEN ? AND ?", (sn, lo, day))})
        if not items:
            continue
        reads = [(n, r["stamp_no"] or "#%d" % sid) for n in names]
        for it, (rn, _st) in sorted(OT.match_lines(real, sn, items, reads).items()):
            dump["match"].append([sn, sid, it, rn])
except Exception as e:  # noqa: BLE001
    dump["match_error"] = repr(e)[:200]
try:
    today = dt.date.today().replace(day=1)
    for mth in (today.strftime("%Y-%m"), (today - dt.timedelta(days=1)).strftime("%Y-%m")):
        for x in PV.differences(real, mth) or []:
            b = x.get("bill") or {}
            for a, m2 in x.get("pairs") or []:
                if a and m2:
                    dump["diff"].append([b.get("supplier_norm"), b.get("id"), a.get("name"), m2.get("name")])
except Exception as e:  # noqa: BLE001
    dump["diff_error"] = repr(e)[:200]
real.close()
json.dump(dump, open(OUT, "w"), default=str)
print("      dump: tracker pairs %d%s . bill-check pairs %d%s" % (len(dump["match"]), " (" + dump["match_error"] + ")" if "match_error" in dump else "",
                                                                 len(dump["diff"]), " (" + dump["diff_error"] + ")" if "diff_error" in dump else ""))
n_ok = sum(1 for _t, v in res if v)
print(("CONTROL: %d/%d went red as they must" % (len(res) - n_ok, len(res))) if CONTROL else ("S1114 walk %d/%d" % (n_ok, len(res))))
