#!/usr/bin/env python3
"""walk_s1799.py <folder of the finance files> -- S1799 on made-up data.  The purchase_app.py before it is the control (red)."""
import ast, collections, datetime as dt, os, re, sqlite3, sys, types
R = os.path.abspath(sys.argv[1]); os.chdir(R); sys.path.insert(0, R); sys.dont_write_bytecode = True
bad = n_ = 0
def ck(what, ok):
    global bad, n_
    n_ += 1; bad += (not ok); print("%s  %s" % ("ok  " if ok else "FAIL", what))
src = open("purchase_app.py", encoding="utf-8").read(); body = ast.parse(src).body
n = collections.Counter(x.name for x in body if isinstance(x, ast.FunctionDef))
ck("W01 every function of purchase_app.py is written once", max(n.values()) == 1 and not re.search(r"^_\w*before\w* *= *\w", src, re.M))
ck("W02 its 68 doors are all there", src.count("@bp.route(") == 68)
ck("W03 the main block stands at the end of the file", isinstance(body[-1], ast.If))
import purchase_app as PA
ck("W04 what the other files call is there", not [x for x in ("supplier_key", "norm", "_audit", "EFF_BILL", "_assets_con", "EFF_LINE", "_rematch", "scans_for_amir", "_month_status", "_vendor_match", "_pay_rows",
   "_month_summary", "_lock_gate", "_resolve_wrong", "_latest_snapshot", "stock_text", "_s446_compare_one", "_pace", "_s864_statement", "sarvam_compare", "sarvam_lines", "s1189_review", "_cli_s439", "s1525_needs_you_lines") if not hasattr(PA, x)])
# ---- the match, on a made-up register
D = dt.date
SR = types.SimpleNamespace(billno=lambda a, b: "agree" if a == b else "differ", billno_compat=lambda a, b: "agree" if a and str(b).endswith(str(a)) else "differ", supplier=lambda cx, v, s, c: "agree" if v == s else "not_read",
     agree=lambda cx, s, b: dict(ok=s["bill_no"] == b["bill_no"] and s["amount_p"] == b["amount_p"], supplier="agree", date=""), verified=lambda a: a["ok"],
     _date=lambda x: D.fromisoformat(x) if x else None, scan_month=lambda s, m: "2026-12", LICENCE_RE=None)
PA._s454_sr = lambda: SR; PA._s454_cx = lambda: types.SimpleNamespace(chosen={})
def bill(i, no, p, d="2026-12-10", s="ALPHA"): return dict(id=i, bill_no=no, amount_p=p, bill_date=d, supplier=s, month=d[:7], _skey=s, _date=D.fromisoformat(d), _tails=[no])
def scan(i, no, p, d="2026-12-10", v="ALPHA"): return dict(id=i, bill_no=no, amount_p=p, bill_date=d, vendor=v, _vendor=(v, "exact", 1), _date=D.fromisoformat(d), _md=None, _tails=[no], _no=(), created_at=d + " 09:00:00")
B1, B2 = bill(1, "4501", 10000), bill(2, "9004501", 20000)
def world(*bb): PA._S726_PASS = dict(first="2026-10", bm={}, by_sup={"ALPHA": list(bb)}, byid={b["id"]: b for b in bb})
world(B1)
ck("W05 number and total agree: EXACT", (PA._match_s439(scan(5, "4501", 10000), B1) or [0])[0:2] == (1, "EXACT"))
ck("W06 number, date and dealer agree, the total differs: PROBABLE", (PA._match_s439(scan(5, "4501", 777), B1) or [0])[0:2] == (2, "PROBABLE"))
ck("W07 the same number a year away is no match", PA._match_s439(scan(5, "4501", 777, "2025-12-10"), B1) is None)
world(B1, B2)
ck("W08 two series of the dealer carry the number: a question, not a pair", PA._match_s439(scan(5, "4501", 777), B1) is None)
ck("W09 a bill a person refused is never named again", PA._match_s439(dict(scan(5, "4501", 10000), _no=(1,)), B1) is None)
world(B1); f, s = scan(5, "4501", 10000), scan(6, "4501", 10000, "2026-12-25")
PA._S1189 = dict(links={1: 5}, scans={5: f, 6: s}, bills={1: B1}, cx=types.SimpleNamespace(chosen={}))
ck("W10 a bill that has its paper takes a second one only when the two are one bill", PA._match_s439(s, B1) is None and PA._match_s439(scan(6, "4501", 10000), B1) is not None)
PA._S1189 = None; PA._S1058_TIES = {6: 44}
w = PA._why_s439(dict(scan(6, "4599", 10000)), [B1], {1: 5}, "2026-12-31")
ck("W11 a tied scan like a bill with its own paper waits for its own bill", w[0] == "no_bill_yet" and "order 44" in w[1])
PA._S1058_TIES = None; w = PA._why_s439(dict(scan(6, "4599", 10000)), [B1], {}, "2026-12-31")
ck("W12 untied: the likely bill is named", w[0] == "number_differs" and w[2] == 1)
# ---- the order of the lock's reasons; the sheet's line of credits
PA._month_reports = lambda con, m, s: [dict(state="waiting", key="X", label="bill list", first="2026-12-01", last="2026-12-31")]
PA._s604_period = lambda a, b: "P"; SR.s749_lock_reasons = lambda con, m: ["one open"]
sys.modules["purchase_statement"] = types.SimpleNamespace(gate_reason=lambda con, m: "the staff check")
g = PA._lock_gate(None, "2026-12", dict(reasons=["first"]))
ck("W13 the lock: the staff check first, then the month's reasons, then the open rows", g[0] is False and g[1][0] == "the staff check" and g[1][1] == "first" and g[1][-1] == "the purchase check holds: one open")
def boom(*a): raise ValueError("x")
SR.s749_lock_reasons = boom; sys.modules["purchase_statement"].gate_reason = boom
g = PA._lock_gate(None, "2026-12", dict(reasons=[])); ck("W14 what cannot be read holds the lock", g[0] is False and "could not be read" in g[1][0] and "could not be read" in g[1][-1])
G = dict(norm="ALPHA", name="ALPHA", carry_p=None, paid_p=None, route="NEFT", f1_p=1, f2_p=1, total_p=2, payable_p=2, at="", s1017_aw=["Rs 5"])
h = PA._pay_sheet_table([G], "/p", "2026-12", False); ck("W15 the awaited credit stands under the dealer's row", h.index('id="py_ALPHA"') < h.index("Credit awaited from this dealer: Rs 5") < h.index("TOTAL"))
con = sqlite3.connect(":memory:"); con.execute("CREATE TABLE purchase_bill (supplier_norm, bill_no, bill_date)"); con.execute("INSERT INTO purchase_bill VALUES ('ALPHA','502','2026-11-20')")
d = PA._date_for_line; ck("W16 a line never takes a date far outside its own report", d(con, "ALPHA", "502", None, "2026-08-01", "2026-08-31") is None and d(con, "ALPHA", "502", None, "2026-11-01", "2026-11-30") == "2026-11-20")
print("RESULT %d/%d" % (n_ - bad, n_)); sys.exit(1 if bad else 0)
