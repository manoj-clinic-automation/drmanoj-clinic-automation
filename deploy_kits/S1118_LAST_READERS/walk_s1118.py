#!/usr/bin/env python3
# walk_s1118.py -- kit S1118_LAST_READERS. args: FIN_DIR COPY.db SPINE.db ASSETS.db OUT.json [--control]
# W01-W03: each reader (the item ledger's bill panel, the Marg bill watch's paper panel, the staff scan question's candidates) hands
# pair_lines the one reader's word -- proven with a word that says 'no' to every pair: then nothing may pair. W04: the switch
# order.reader_pair = 0 gives the old name rule back. Then a DUMP of every pair the three readers make on the real data (every scan
# paired with a Marg bill in the last 90 days) -- compare_s1118.py sets the live version's dump beside this kit's.
# --control runs the FROM tree and expects W01-W03 red.
import datetime as dt, json, os, re, shutil, sqlite3, sys, tempfile
FIN, DB, SPINE, ASSETS, OUT = [os.path.abspath(x) for x in sys.argv[1:6]]
CONTROL = "--control" in sys.argv
sys.path.insert(0, FIN)
os.environ["SPINE_DB"] = SPINE
os.environ["ASSETS_DB"] = ASSETS
import purchase_app as PA  # noqa: E402
PA._assets_db = ASSETS
import provisional_s781 as PV, item_ledger as IL, marg_billwatch as MB, scan_ask as SA  # noqa: E402
res = []
def ok(tag, cond, msg):
    res.append((tag, bool(cond))); print("%s %s  %s" % ("ok  " if cond else "RED ", tag, msg))
work = tempfile.mkdtemp(prefix="w1118_", dir=os.environ.get("TMPDIR") or os.path.expanduser("~"))
db = os.path.join(work, "f.db"); shutil.copy(DB, db)
con = sqlite3.connect(db); con.row_factory = sqlite3.Row
CALLS = []
_orig_pair = PV.pair_lines
def spy(scan, marg, hints=None, same=None):
    out = _orig_pair(scan, marg, hints, same)
    CALLS.append(out)
    return out
PV.pair_lines = spy
since = (dt.date.today() - dt.timedelta(days=90)).isoformat()
linked = [dict(r) for r in con.execute(
    "SELECT b.*, l.asset_bill_id AS sid FROM purchase_scan_link l JOIN purchase_bill b ON b.id=l.bill_id WHERE b.bill_date>=? ORDER BY b.bill_date, b.id",
    (since,))]
A = PV.Assets([r["sid"] for r in linked])
linked = [r for r in linked if A.lines.get(int(r["sid"]))]
pa = PA
def run_il(b):
    sk = re.sub(r"[^A-Z]", "", str(b["supplier"] or "").upper())[:8]
    IL._bill_panel(con, sk, b["bill_no"], str(b["bill_date"])[:10])
def run_mb(b):
    MB._agree_panel(con, PV, dict(bill=b, sid=int(b["sid"]), stamp="w", paper_p=0, marg_p=0))
def run_sa(b):
    d = SA._date(b["bill_date"])
    return SA._candidates(con, pa.supplier_key(b["supplier"]), d, None, A.lines.get(int(b["sid"]), []), b["bill_no"], {})
def paired(calls):
    return sum(1 for out in calls for a, m in out if a is not None and m is not None)
# W01-W03 with a word that says 'no' to everything
_orig_same = PV._s1112_same
PV._s1112_same = lambda con_, b_: (lambda s, m: "no")
for tag, fn, name in (("W01", run_il, "item ledger bill panel"), ("W02", run_mb, "Marg bill watch paper panel"), ("W03", run_sa, "staff scan question candidates")):
    CALLS[:] = []
    for b in linked[:40]:
        try:
            fn(b)
        except Exception as e:                                        # noqa: BLE001
            print("      %s %s: %r" % (name, b["bill_no"], e))
    ok(tag, len(CALLS) > 0 and paired(CALLS) == 0, "%s takes the reader's word: %d pairings asked, %d lines paired under a word that says 'no' to all" % (name, len(CALLS), paired(CALLS)))
PV._s1112_same = _orig_same
# W04 the switch
con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('order.reader_pair', '0')"); con.commit()
CALLS[:] = []
for b in linked[:40]:
    run_il(b)
off = [[(a and a["name"], m and m["name"]) for a, m in out] for out in CALLS]
CALLS[:] = []
PV.pair_lines = _orig_pair
CALLS2 = [[(a and a["name"], m and m["name"]) for a, m in _orig_pair(A.lines.get(int(b["sid"]), []), PV.marg_lines(con, b))] for b in linked[:40]]
ok("W04", off == CALLS2, "the switch order.reader_pair 0 gives the old name rule on the item ledger (%d bills)" % len(off))
con.execute("DELETE FROM setting WHERE key='order.reader_pair'"); con.commit()
PV.pair_lines = spy
# the DUMP on the real data
dump = {"il": [], "mb": [], "sa": [], "sa_best": [], "err": []}
for b in linked:
    dealer = b["supplier_norm"]
    for key, fn in (("il", run_il), ("mb", run_mb)):
        CALLS[:] = []
        try:
            fn(b)
        except Exception as e:                                        # noqa: BLE001
            dump["err"].append([key, b["bill_no"], repr(e)[:80]]); continue
        for out in CALLS:
            for a, m in out:
                if a is not None and m is not None:
                    dump[key].append([dealer, "%s/%s" % (b["id"], b["sid"]), a["name"], m["name"]])
    CALLS[:] = []
    try:
        cands = run_sa(b)
    except Exception as e:                                            # noqa: BLE001
        dump["err"].append(["sa", b["bill_no"], repr(e)[:80]]); continue
    for c in cands:
        for a, m, _mk in c["cmp"]:
            if a is not None and m is not None:
                dump["sa"].append([c["bill"]["supplier_norm"], "%s/%s" % (c["bill"]["id"], b["sid"]), a["name"], m["name"]])
    best = [c["bill"]["id"] for c in cands if c.get("best")]
    dump["sa_best"].append([dealer, str(b["sid"]), best[0] if best else None])
json.dump(dump, open(OUT, "w"))
print("dump: %d scans . item ledger pairs %d . bill watch pairs %d . scan question pairs %d . best picks %d . errors %d"
      % (len(linked), len(dump["il"]), len(dump["mb"]), len(dump["sa"]), sum(1 for x in dump["sa_best"] if x[2]), len(dump["err"])))
con.close(); shutil.rmtree(work, ignore_errors=True)
if CONTROL:
    red = sum(1 for _t, c in res if not c)
    print("CONTROL: %d/%d went red as they must" % (red, len(res)))
else:
    print("S1118 walk %d/%d" % (sum(1 for _t, c in res if c), len(res)))
