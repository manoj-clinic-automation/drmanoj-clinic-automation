#!/usr/bin/env python3
# walk_s1112.py -- kit S1112_TRACK_ON_READER. args: FIN_DIR COPY.db SPINE.db ASSETS.db OUT.json [--control]
# Unit checks on a copy (the reader's word on a pair; the tracker's pairing; the bill check's pairing; the switch), then a DUMP of every
# pairing the two live pairers make on the real data (the last 60 days' pharmacy scans against their dealer's orders; this and last month's
# bill checks) -- compare_s1112.py sets the live version's dump beside this kit's. --control runs the FROM tree and expects reds.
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
work = tempfile.mkdtemp(prefix="w1112_", dir=os.environ.get("TMPDIR") or os.path.expanduser("~"))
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
has_v = hasattr(BN, "verdict")
v1 = BN.verdict(con, G, "JAKMAC 5MG TAB", "JAKMAC 5") if has_v else "-"
v2 = BN.verdict(con, G, "JAKMAC 5MG TAB", "MEETRAX 10") if has_v else "-"
v3 = BN.verdict(con, G, "ZZQX UNHEARD 7", "JAKMAC 5") if has_v else "-"
ok("W01", (v1, v2, v3) == ("yes", "no", "maybe"), "the reader's word: JAKMAC 5MG TAB vs JAKMAC 5 %s . vs MEETRAX 10 %s . an unknown spelling %s" % (v1, v2, v3))
m = OT.match_lines(con, Y, ["TYNOR WRIST SPL RT L ELASTI"], [("TY ELASTIC WRIST SPLINT LF-(L)", "B-1")])
ok("W02", "TYNOR WRIST SPL RT L ELASTI" not in m, "tracker: the LF paper line never pairs the RT order line: %s" % (m or "no pair"))
m = OT.match_lines(con, G, ["JAKMAC 5", "MEETRAX 10"], [("MEETRAX 10MG TAB", "B-2"), ("JAKMAC 5MG TAB", "B-2")])
ok("W03", m.get("JAKMAC 5", ("",))[0] == "JAKMAC 5MG TAB", "tracker: JAKMAC 5 pairs its learnt spelling: %s" % m)
sl = [dict(name="JAKMAC 5MG TAB"), dict(name="TY ELASTIC WRIST SPLINT LF-(L)")]
ml = [dict(name="TYNOR WRIST SPL RT L ELASTI"), dict(name="JAKMAC 5")]
same = (lambda d: (lambda a, b: BN.verdict(con, d, a, b)))
try:
    pr = PV.pair_lines(sl, ml, None, same(Y))
except TypeError:
    pr = PV.pair_lines(sl, ml, None)
bad = [(a and a["name"], b and b["name"]) for a, b in pr if a and b and "LF" in a["name"] and "RT" in b["name"]]
ok("W04", not bad, "bill check: the LF paper line never pairs Marg's RT line: %s" % (bad or "kept apart"))
con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('order.reader_pair', '0')"); con.commit()
reads = [("TY ELASTIC WRIST SPLINT LF-(L)", "B-1"), ("JAKMAC 5MG TAB", "B-2"), ("VOLITRA APS SPRAY 1'S", "B-3")]
items = ["TYNOR WRIST SPL RT L ELASTI", "JAKMAC 5", "VOLITRA APS SPRAY"]
off = OT.match_lines(con, Y, items, reads)
ok("W05", off == {}, "the switch order.reader_pair 0: the live version's pairing on these lines (none): %s" % (off or "none"))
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
print(("CONTROL: %d/%d went red as they must" % (len(res) - n_ok, len(res))) if CONTROL else ("S1112 walk %d/%d" % (n_ok, len(res))))
