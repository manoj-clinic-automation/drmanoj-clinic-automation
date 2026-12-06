#!/usr/bin/env python3
# walk_s1119.py -- kit S1119_COUNT_ON_READER. args: FIN_DIR COPY.db SPINE.db ASSETS.db OUT.json [--control]
# W01 the card's pair_lines takes a pair the reader knows ('yes') first; W02 one_bill hands it the reader's word for its bill (proven
# with a word that says 'yes' to one cross pair of a real bill); W03 the reader's 'no' never stops a pair here (the card names the
# difference); W04 the switch order.reader_pair = 0 gives the card's own rule back. Then a DUMP of every pair the card makes on the
# real data (each orthotics dealer's bills since the card's first month) -- compare_s1119.py sets the live version's beside this kit's.
import json, os, shutil, sqlite3, sys, tempfile
FIN, DB, SPINE, ASSETS, OUT = [os.path.abspath(x) for x in sys.argv[1:6]]
CONTROL = "--control" in sys.argv
sys.path.insert(0, FIN)
os.environ["SPINE_DB"] = SPINE
os.environ["ASSETS_DB"] = ASSETS
import purchase_app as PA  # noqa: E402
PA._assets_db = ASSETS
import provisional_s781 as PV, section_count as SC  # noqa: E402
SC.ASSETS_DB = ASSETS
res = []
def ok(tag, cond, msg):
    res.append((tag, bool(cond))); print("%s %s  %s" % ("ok  " if cond else "RED ", tag, msg))
work = tempfile.mkdtemp(prefix="w1119_", dir=os.environ.get("TMPDIR") or os.path.expanduser("~"))
db = os.path.join(work, "f.db"); shutil.copy(DB, db)
con = sqlite3.connect(db); con.row_factory = sqlite3.Row
def L(name, qty=1, rate=100.0):
    return dict(name=name, qty=qty, rate=rate, amount=qty * rate, amount_net=qty * rate, unit_net=rate, p=SC.parse_name(name))
scan = [L("(Unison) Knee Supp.Hinged-V"), L("(Unison) L.s Belt Cont. G-XL")]
marg = [L("KNEE SUPPORT M HINGED"), L("L S BELT XL CONT GRAY UNISON")]
def names(ps):
    return [((a or {}).get("name"), (m or {}).get("name")) for a, m in ps]
try:
    p1 = SC.pair_lines(scan, marg, lambda s, m: "yes" if (s, m) == ("(Unison) Knee Supp.Hinged-V", "KNEE SUPPORT M HINGED") else "maybe")
except TypeError:
    p1 = None
ok("W01", p1 is not None and ("(Unison) Knee Supp.Hinged-V", "KNEE SUPPORT M HINGED") in names(p1),
   "a misread size the reader knows pairs first: %s" % (names(p1) if p1 else "pair_lines takes no word"))
try:
    p3a = SC.pair_lines(scan, marg, lambda s, m: "no"); p3b = SC.pair_lines(scan, marg)
except TypeError:
    p3a = p3b = None
ok("W03", p3a is not None and names(p3a) == names(p3b), "the reader's 'no' never stops a pair on this card: %s" % (names(p3a) if p3a else "-"))
sec_dealers = set()
for sec in SC.COUNT_SECTIONS:
    sec_dealers |= set(SC.section_dealers(con, sec))
acon = SC._acon()
bills = [dict(r) for r in con.execute("SELECT * FROM purchase_bill WHERE supplier_norm IN (%s) AND bill_date >= ? ORDER BY bill_date, id"
                                      % ",".join("?" * len(sec_dealers)), sorted(sec_dealers) + [SC.BILLS_SINCE])] if sec_dealers else []
def lines_of(x):
    return [(l["scan"], l["marg"], l["kind"]) for l in x["lines"] if l["scan"] and l["marg"]]
# W02: one cross pair of a real bill said 'yes' by a stand-in word -> one_bill must pair it
target = None
for b in bills:
    x = SC.one_bill(con, acon, b)
    ps = lines_of(x)
    if len(ps) >= 2:
        target = (b, ps); break
if target:
    b, ps = target
    want = (ps[0][0], ps[1][1])
    _orig = PV._s1112_same
    PV._s1112_same = lambda con_, b_: (lambda s, m: "yes" if (s, m) == want else "maybe")
    got = [(a, m) for a, m, _k in lines_of(SC.one_bill(con, acon, b))]
    PV._s1112_same = _orig
    ok("W02", want in got, "one_bill hands the reader's word on: bill %s pairs %s = %s" % (b["bill_no"], want[0], want[1]))
else:
    ok("W02", False, "no real orthotics bill with two paired lines to test on")
# W04 the switch
con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('order.reader_pair', '0')"); con.commit()
same_off = all(PV._s1112_same(con, dict(b)) is None for b in bills[:5])
ok("W04", same_off, "the switch order.reader_pair 0: the reader's word is off, the card's own rule alone")
con.execute("DELETE FROM setting WHERE key='order.reader_pair'"); con.commit()
dump = {"pairs": [], "kinds": [], "err": []}
for b in bills:
    try:
        x = SC.one_bill(con, acon, b)
    except Exception as e:                                            # noqa: BLE001
        dump["err"].append([b["bill_no"], repr(e)[:80]]); continue
    for s, m, k in lines_of(x):
        dump["pairs"].append([b["supplier_norm"], str(b["id"]), s, m])
        dump["kinds"].append([b["supplier_norm"], str(b["id"]), s, m, k])
json.dump(dump, open(OUT, "w"))
print("dump: %d bills of %d dealers . pairs %d . lines with a difference %d . errors %d"
      % (len(bills), len(sec_dealers), len(dump["pairs"]), sum(1 for x in dump["kinds"] if x[4]), len(dump["err"])))
if acon is not None:
    acon.close()
con.close(); shutil.rmtree(work, ignore_errors=True)
if CONTROL:
    print("CONTROL: %d/%d went red as they must" % (sum(1 for _t, c in res if not c), len(res)))
else:
    print("S1119 walk %d/%d" % (sum(1 for _t, c in res if c), len(res)))
