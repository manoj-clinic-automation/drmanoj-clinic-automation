#!/usr/bin/env python3
# walk_s1117.py -- kit S1117_LEARN_GATE. args: FIN_DIR COPY.db [--control]
# W01 the gate's word on the four F-2015 pairs; W02 none of the map's other learnt names would be refused (only the four known wrong
# ones may be, while still active on an older copy); W03 learn() on made-up links: a brand-only, a side and a size pair are not kept,
# an ordinary misread still is; W04 the old guards unchanged (names_akin, pairs_of, a struck pair). --control runs the FROM tree
# (S1107) and expects reds.
import os, shutil, sqlite3, sys, tempfile, types
FIN, DB = [os.path.abspath(x) for x in sys.argv[1:3]]
CONTROL = "--control" in sys.argv
sys.path.insert(0, FIN)
import item_check as IC  # noqa: E402
res = []
def ok(tag, cond, msg):
    res.append((tag, bool(cond))); print("%s %s  %s" % ("ok  " if cond else "RED ", tag, msg))
ap = getattr(IC, "names_apart", None)
WRONG = [("TY ELASTIC WRIST SPLINT RT-(L)", "TYNOR WRIST SPLINT LF L ELA", "side"),
         ("TYNOR ANKLE BINDER (L)", "TYNOR WRIST SPL RT L ELASTI", "brand only"),
         ("TYNOR ANKLE BINDER (M)", "TYNOR WRIST SPL RT M ELASTI", "brand only"),
         ("(Unison) Knee Supp Hinged M", "KNEE SUPPORT L HINGED", "size")]
got = [ap(a, b) if ap else None for a, b, _w in WRONG]
ok("W01", got == [w for _a, _b, w in WRONG], "the four F-2015 pairs: %s" % got)
work = tempfile.mkdtemp(prefix="w1117_", dir=os.environ.get("TMPDIR") or os.path.expanduser("~"))
db = os.path.join(work, "f.db"); shutil.copy(DB, db)
con = sqlite3.connect(db); con.row_factory = sqlite3.Row
IC.ensure(con); con.commit()
known = {IC.name_norm(a) for a, _b, _w in WRONG}
rows = [(r[0], r[1], r[2]) for r in con.execute("SELECT supplier_norm, scan_norm, marg_item FROM s454_item_name")]
hits = [(s, n, m, ap(n, m)) for s, n, m in rows if ap and ap(n, m)]
other = [h for h in hits if h[1] not in known]
ok("W02", ap is not None and not other, "learnt names %d . refused by the gate %d (the known wrong ones %d) . any other %d%s"
   % (len(rows), len(hits), len(hits) - len(other), len(other), (": " + "; ".join("%s | %s = %s (%s)" % h for h in other[:6])) if other else ""))
# W03: learn() over made-up links -- the bill and its lines are made up; only the learner's own code decides
SUP = "ZZ S1117 WALK DEALER"
bid = int(con.execute("SELECT COALESCE(MAX(id),0)+1000 FROM purchase_bill").fetchone()[0])
cols = [r[1] for r in con.execute("PRAGMA table_info(purchase_bill)")]
vals = {"id": bid, "supplier": SUP, "supplier_norm": SUP, "bill_no": "W1117", "bill_date": "2026-12-01", "amount_p": 100000}
con.execute("INSERT INTO purchase_bill (%s) VALUES (%s)" % (",".join(k for k in vals if k in cols), ",".join("?" for k in vals if k in cols)),
            [v for k, v in vals.items() if k in cols]); con.commit()
ITEMS = [("TYNOR ANKLE BINDER (S)", 3, 120.0), ("TY ELASTIC WRIST SPLINT RT-(M)", 2, 210.0), ("(Unison) Knee Supp Hinged XL", 1, 504.76),
         ("ZYLOMAX 100 TAB 1*10TAB", 5, 33.5)]
MARG = [("TYNOR WRIST SPL RT S ELASTI", 3, 12000), ("TYNOR WRIST SPL LF M ELASTI", 2, 21000), ("KNEE SUPPORT XXL HINGED UNI", 1, 50476),
        ("ZYLOMAX 100", 5, 3350)]
acon = sqlite3.connect(":memory:")
acon.execute("CREATE TABLE bill_items (id INTEGER PRIMARY KEY, bill_id INTEGER, item_name TEXT, quantity REAL, rate REAL)")
for n, q, r in ITEMS:
    acon.execute("INSERT INTO bill_items (bill_id, item_name, quantity, rate) VALUES (?,?,?,?)", (777001, n, q, r))
class _NoClose:
    def __init__(self, c): self.c = c
    def __getattr__(self, k): return getattr(self.c, k)
    def close(self): pass
fpa = types.SimpleNamespace(_assets_con=lambda: _NoClose(acon))
fsr = types.SimpleNamespace(asset_scans=lambda c: {777001: {"id": 777001}}, Ctx=lambda c: None, links=lambda c: {bid: {"scan": 777001}},
                            agree=lambda cx, s, b: {}, verified=lambda a: True)
IC._pa = lambda: fpa
IC._sr = lambda: fsr
IC.marg_lines = lambda c, b: [dict(item=n, qty=q, rate_p=r) for n, q, r in MARG]
new = IC.learn(con, only_bills={bid})
learnt = {r[0] for r in con.execute("SELECT scan_norm FROM s454_item_name WHERE supplier_norm=?", (SUP,))}
seen = {r[0] for r in con.execute("SELECT scan_norm FROM s454_item_name_seen WHERE supplier_norm=?", (SUP,))}
want = {IC.name_norm("ZYLOMAX 100 TAB 1*10TAB")}
ok("W03", learnt == want and seen == want, "learnt %s . noted as seen %s (want only the ZYLOMAX misread)" % (sorted(learnt), sorted(seen)))
# W04: the old guards
a1 = IC.names_akin("BARBELLY Junction only", "CHYMORAL AP"); a2 = IC.names_akin("JAKMAC 5MG TAB", "JAKMAC 5")
p = IC.pairs_of([{"quantity": 2, "rate": 10}, {"quantity": 2, "rate": 10}], [{"qty": 2, "rate_p": 1000}])
con.execute("INSERT OR REPLACE INTO s454_item_name_struck (supplier_norm, scan_norm, scan_name, marg_item, struck_at, struck_by) VALUES (?,?,?,?,?,?)",
            (SUP, want.copy().pop(), "x", "ZYLOMAX 100", "w", "w"))
con.execute("DELETE FROM s454_item_name WHERE supplier_norm=?", (SUP,)); con.commit()
IC.learn(con, only_bills={bid})
back = con.execute("SELECT COUNT(*) FROM s454_item_name WHERE supplier_norm=? AND scan_norm=?", (SUP, IC.name_norm("ZYLOMAX 100 TAB 1*10TAB"))).fetchone()[0]
ok("W04", (a1, a2, p, back) == (False, True, [], 0), "names_akin %s/%s . a two-way tie pairs %s . a struck pair learnt again %d" % (a1, a2, p, back))
con.close(); shutil.rmtree(work, ignore_errors=True)
n_ok = sum(1 for _t, c in res if c)
if CONTROL:
    red = sum(1 for _t, c in res if not c)
    print("CONTROL: %d/%d went red as they must" % (red, len(res)))
else:
    print("S1117 walk %d/%d" % (n_ok, len(res)))
