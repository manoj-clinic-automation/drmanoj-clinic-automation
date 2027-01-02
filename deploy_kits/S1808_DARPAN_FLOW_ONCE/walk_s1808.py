#!/usr/bin/env python3
"""walk_s1808.py <folder of the finance files> -- S1808 on made-up data.  The darpan_kal.py and order_flow.py before it are the control (red)."""
import ast, collections, datetime as dt, os, sqlite3, sys, types
R = os.path.abspath(sys.argv[1]); os.chdir(R); sys.path.insert(0, R); sys.dont_write_bytecode = True
bad = n_ = 0
def ck(what, f):
    global bad, n_
    try: ok = bool(f())
    except Exception as e: ok = False; what += "  (%r)" % (e,)
    n_ += 1; bad += (not ok); print("%s  %s" % ("ok  " if ok else "FAIL", what))
def once(name):
    n = collections.Counter(x.name for x in ast.parse(open(name, encoding="utf-8").read()).body if isinstance(x, (ast.FunctionDef, ast.ClassDef)))
    return max(n.values()) == 1
ck("W01 every function of darpan_kal.py is written once", lambda: once("darpan_kal.py"))
ck("W02 every function of order_flow.py is written once", lambda: once("order_flow.py"))
import darpan_kal as K, order_flow as F, order_sheet as OS, order_rules as OR, order_road as RD, order_sheetcheck as SC, order_d1053 as D53, order_today as OT, order_day_watch as DW, darpan_book as BK, look_first as LF, order_due_book as DUE, order_track as TR
from flask import Flask, Response, send_file, request
app = Flask("w"); con = sqlite3.connect(":memory:", check_same_thread=False); con.row_factory = sqlite3.Row; con.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT)")
ck("W03 Darpan's 42 doors are all there", lambda: (app.register_blueprint(K.bp), sum(1 for r in app.url_map.iter_rules() if r.rule.startswith("/finance/darpan/kal")) == 42)[1])
ck("W04 what the other files call is there", lambda: not [x for x in "_pending_days _int_setting _s485_known _s485_usual _row _db _require _audit _decide compute_day _who _recipients init".split() if not hasattr(K, x)] +
   [x for x in "groups _rbtn rec_body owner_body act GROUPS team_table_s926 rec_act dar_view _rrow_acts _rline_btns _norm init identity hub_lines_install dead_norms _marg_stock needs_you_line shortages JS CSS".split() if not hasattr(F, x)])
# ---- Darpan's order tab from its parts
boom = lambda *a, **k: 1 / 0; TAB = dict(ok=True, suppliers=[1], n_suppliers=1, editable=True); STAFF = ("staff", None); base = "_s485_tab" if hasattr(K, "_s485_tab") else "_s485_payload"
if base == "_s485_tab": K._s485_tab = lambda c, w: dict(TAB)
else: K._s485_sheet_payload = boom
def on():
    D53.live = lambda c: True; D53.darpan_payload = lambda c: "ONE"; OT.on = lambda c: True; OT.payload = lambda c, *a: "SYS"; RD.tab_state = lambda c, *a: "ROAD"; SC.tab = lambda c: "XS"; DW.box = lambda c: "HOLD"
    BK.on = lambda c: True; BK.tab = lambda c, w: dict(on=True, who=w); LF.on = lambda c: True; LF.card = lambda c, w: dict(look="LOOK", after="AFTER")
def full():
    on(); o = K._s485_payload(con, STAFF)
    return [o.get(k) for k in ("d1053", "suppliers", "editable", "sysorder", "road", "xs", "kc_hold", "look", "look_after")] == ["ONE", [], False, "SYS", "ROAD", "XS", "HOLD", "LOOK", "AFTER"] and o["book"]["who"] == "staff"
ck("W05 the tab carries the one list and its seven parts", full)
def one_out():
    for mod, at, gone in ((OT, "payload", ["sysorder"]), (RD, "tab_state", ["road"]), (SC, "tab", ["xs"]), (DW, "box", ["kc_hold"]), (BK, "tab", ["book", "look", "look_after"]), (LF, "card", ["look", "look_after"])):
        on(); setattr(mod, at, boom); o = K._s485_payload(con, STAFF)
        if {"d1053", "sysorder", "road", "xs", "kc_hold", "book", "look", "look_after"} - set(o) != set(gone): return False
    return True
ck("W06 a part that fails leaves out itself alone", one_out)
ck("W07 without the one list only the reminder is added; the tab keeps its own suppliers", lambda: (on(), setattr(D53, "live", lambda c: False), (lambda o: o["suppliers"] == [1] and "kc_hold" in o and not {"sysorder", "road", "xs", "book", "look"} & set(o))(K._s485_payload(con, STAFF)))[2])
# ---- the card's two lines
T = dt.date.today().isoformat()
def line(unsent, day, src="marg_sheet", order=False):
    OR.day_summary = lambda c: dict(ok=True, n=5, sent=5 - unsent, unsent=unsent); OS.newest_sheet = lambda c: dict(taken_at=day + " 10:30"); con.execute("DELETE FROM setting"); con.execute("INSERT INTO setting VALUES ('order.source',?)", (src,))
    con.execute("DROP TABLE IF EXISTS purchase_order"); con.execute("CREATE TABLE purchase_order (created_at TEXT, status TEXT, order_via TEXT)")
    if order: con.execute("INSERT INTO purchase_order VALUES (?, 'sent', '')", (T + "T11:00:00",))
    o = K._orders_today_safe(con); return o["n"], o.get("sheet_day")
ck("W08 Aaj ke order: an older sheet with nothing left is no line, with something left it names its day", lambda: [line(0, "2026-12-01"), line(2, "2026-12-01"), line(2, T), line(2, "2026-12-01", "system"), line(2, "2026-12-01", order=True)] == [(0, "2026-12-01"), (5, "2026-12-01"), (5, None), (5, None), (5, None)])
def ortho():
    OS.darpan_ortho = lambda c: dict(ok=True, n=3); RD.ensure = lambda c: None; RD.ortho_card_off = lambda c: True; SC.on = lambda c: True; SC.sheets_today_any = lambda c: False; RD.mode = lambda c: "none"; a = K._ortho_short_safe(con)["n"]
    RD.mode = lambda c: "system"; b = K._ortho_short_safe(con)["n"]; RD.mode = boom; SC.sheets_today_any = lambda c: True; c_ = K._ortho_short_safe(con)["n"]; SC.sheets_today_any = boom; d = K._ortho_short_safe(con)["n"]
    return [a, b, c_, d] == [3, 0, 0, 3]
ck("W09 Orthotic kam hai leaves on the system's day and on a checked Marg day; a fault leaves it", ortho)
# ---- a doctor's count
def count():
    got = []; row = dict(handed_p=500000, handed_to="dr_bhawna", received_at=None, owner_decision=None, created_by="darpan"); K._row = lambda c, i: dict(row); K._audit = lambda *a: None
    name = "_log_day" if hasattr(K, "_log_day") else "_s1327_log_one_before"; setattr(K, name, lambda c, u, w, i, a, p: (got.append((w, a)), dict(date=i, ok=True))[1]); U = dict(user="bhawna"); B = ("recipient", "dr_bhawna")
    a = K._log_one(con, U, B, "2026-12-20", 490000, "dr_bhawna"); b = K._log_one(con, U, B, "2026-12-20", 500000, "dr_bhawna"); c_ = K._log_one(con, U, B, "2026-12-20", -1, "dr_bhawna"); row["owner_decision"] = "accept"; d = K._log_one(con, U, B, "2026-12-20", 490000, "dr_bhawna")
    return got == [(("owner", "dr_bhawna"), 490000), (B, 500000)] and a["counted"] and a["typed_p"] == 500000 and "counted" not in b and c_["error"] == "bad_amount" and d["error"] == "owner_decided" and con.execute("SELECT typed_p, counted_p FROM darpan_kal_s1327").fetchall()[0][:] == (500000, 490000)
ck("W10 Dr Bhawna's count becomes the day's figure and Darpan's is kept; after his decision it is refused", count)
# ---- the purchase pages' bar, on a file answer and on a page
PG = Flask("p"); hub = os.path.join(R, "_w1808_hub.html"); open(hub, "w").write("<html><body>HUB</body></html>")
PG.add_url_rule("/finance/approvals", "a", lambda: send_file(hub)); PG.add_url_rule("/finance/stockcheck/", "s", lambda: "<body>ROWS"); PG.add_url_rule("/finance/purchase/page/hub", "h", lambda: "<body><h1>Marg Purchases</h1>"); PG.add_url_rule("/finance/porders/flow", "f", lambda: "<body>FLOW"); PG.add_url_rule("/finance/else", "e", lambda: "<body>ELSE")
F.s1060_mount(PG); F.s1060_mount(PG); c = PG.test_client(); import stock_list_page as SL, purchase_month_line as ML, purchase_orders_page as OP
F._auth = lambda: (dict(user="manoj"), con, "owner", None); ML.html = lambda c_: "<i>MONTH</i>"; SL.dress = lambda h: h + "DRESSED"; OP.dress = boom
def file_():
    with PG.test_request_context("/"): tag = send_file(hub).headers["ETag"]
    r = c.get("/finance/approvals", headers={"If-None-Match": tag}); return r.status_code == 200 and r.get_data(as_text=True).count('id="s1060nav"') == 1 and "ETag" not in r.headers and "Last-Modified" not in r.headers
ck("W11 the Hub's file answer always comes whole, with the bar once and no old tag", file_); os.path.exists(hub) and os.remove(hub)
g = lambda p: c.get(p).get_data(as_text=True)
ck("W12 each page gets its own dress; one that fails leaves the bar; other pages are left alone", lambda: g("/finance/stockcheck/").endswith("DRESSED") and 'id="s1060nav"' in g("/finance/porders/flow") and g("/finance/porders/flow").endswith("FLOW") and "s1060nav" not in g("/finance/porders/flow?rec=1") and g("/finance/else") == "<body>ELSE")
ck("W13 the Purchase hub carries its name and the month line under the bar", lambda: (lambda h: "<h1>Purchase hub</h1>" in h and h.index("</nav>") < h.index("MONTH") < h.index("<h1>"))(g("/finance/purchase/page/hub")))
# ---- the one reading of the flow, the dealer, the arrival
def read():
    name = "_groups_tracker" if hasattr(F, "_groups_tracker") else "_s1160_groups_before"; setattr(F, name, lambda *a, **k: "TRACKER"); DUE.on = lambda c_: True; DUE.regroup = lambda c_, n, G: "BOOK of " + G; a = F.groups(con, None); DUE.regroup = boom; b = F.groups(con, None); DUE.on = lambda c_: False
    return [a, b, F.groups(con, None)] == ["BOOK of TRACKER", "TRACKER", "TRACKER"]
ck("W14 the flow is read from the order book; off or failing, as the tracker made it", read)
def dealer():
    con.execute("CREATE TABLE purchase_line (id INTEGER PRIMARY KEY, item TEXT, supplier_norm TEXT, direction TEXT, bill_date TEXT)"); con.executemany("INSERT INTO purchase_line (item, supplier_norm, direction, bill_date) VALUES (?,?,?,?)", [("WALK TAB", "ALPHA", "PURCHASE", "2026-12-20"), ("WALK TAB", "BETA", "PURCHASE", "2026-12-10"), ("WALK TAB", "GAMMA", "PURCHASE", "2026-12-12"), ("WALK TAB", "DELTA", "RETURN", "2026-12-15")])
    F._forms = lambda c_, i, s: {F._norm(i)}; return F._other_dealer(con, "WALK TAB", "ALPHA") == ("GAMMA", "GAMMA") and F._other_dealer(con, "WALK TAB", "BETA") == ("ALPHA", "ALPHA") and F._other_dealer(con, "NONE", "") is None
ck("W15 the other dealer is the last one who billed it, never the one it was ordered from, never a return", dealer)
import porders_s454 as S
def arrive():
    S.intake = lambda v, back=None, **k: "/intake?v=%s&from=%s" % (v, back); fn = [f for n, f in vars(F).items() if n in ("_rintake", "_s1177_intake")]
    return fn and fn[0]("ALPHA") == "/intake?v=ALPHA&from=/finance/porders"
ck("W16 Bill scan kijiye opens the dealer's own scan and comes back to reception's home", arrive)
print("RESULT %d/%d" % (n_ - bad, n_)); sys.exit(1 if bad else 0)
