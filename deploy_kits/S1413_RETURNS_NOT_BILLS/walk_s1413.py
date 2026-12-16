#!/usr/bin/env python3
"""S1413_RETURNS_NOT_BILLS walk.  python walk_s1413.py <finance dir under test> <finance.db copy> <assets.db copy> <DUTY_MAP.json under test>
Three parts, each a fresh process on its own copies (never a live file): bills (what is asked and counted), credit (the credit notes' own page),
strength (one bill against every open order of the dealer). The sign-in is stubbed. Prints one line per check and 'WALK n/m'."""
import json, os, shutil, subprocess, sys, tempfile

HEAD = r'''
import datetime as dt, json, os, re, sqlite3, sys
FIN, DB, AS, MAP = sys.argv[1:5]
os.environ["ASSETS_DB"] = AS; os.environ["FINANCE_DB"] = DB
sys.path.insert(0, FIN); os.chdir(FIN)
con = sqlite3.connect(DB, timeout=30); con.row_factory = sqlite3.Row
def ok(name, cond, info=""):
    print("%s %s %s" % ("OK  " if cond else "RED ", name, "" if cond else "-- " + str(info)[:260]))
def guard(name, fn):
    try:
        r = fn(); c, i = r if isinstance(r, tuple) else (r, "")
    except Exception as e:
        c, i = False, repr(e)
    ok(name, c, i)
q = lambda s, a=(): [tuple(r) for r in con.execute(s, a).fetchall()]
def ins(table, **v):
    for r in con.execute("PRAGMA table_info(%s)" % table).fetchall():
        if r[3] and r[4] is None and not r[5] and r[1] not in v:
            v[r[1]] = 0
    con.execute("INSERT INTO %s (%s) VALUES (%s)" % (table, ",".join(v), ",".join("?" * len(v))), tuple(v.values()))
'''

PAGES = HEAD + r'''
import flask, purchase_app as PA_, porders, order_sheet as OS, scan_register as SR, order_flow_due as FD, order_due_book as ODB
import porders_s454 as S
PA_._assets_db = AS
TODAY = dt.date.today(); D = lambda n: (TODAY - dt.timedelta(days=n)).isoformat(); M = lambda d: d[:7]
app = flask.Flask("w"); app.secret_key = "w"
KIND = ["sender"]
porders._auth = lambda: (dict(user="shivani", login="shivani", roles=[]), con, KIND[0], None)
porders._db = lambda: con
try:
    S._po()._db = lambda: con
except Exception:
    pass
def page(fn, path="/finance/porders"):
    with app.test_request_context(path):
        r = fn(); r = r[0] if isinstance(r, tuple) else r
        return r if isinstance(r, str) else r.get_data(as_text=True)
def text(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", "", h)))
ins("purchase_export", md5="walk1413", type="BILLWISE", file="walk", period_from=D(60), period_to=D(0), export_stamp="20990101-000000", received_at="2099-01-01T00:00:00")
def bill(i, sup, no, day, p, md5="walk1413"):
    ins("purchase_bill", id=i, supplier_norm=sup, supplier=sup, bill_no=no, bill_date=day, month=M(day), amount_p=p, credit_p=p, cash_p=0, source_md5=md5,
        bw_md5=md5, bw_amount_p=p, date_src="BILLWISE", first_seen_day=day)
SUP = "WALKER PHARMA"
bill(990001, SUP, "W-1", D(1), -50000)                       # a return Marg holds without a slip
bill(990002, SUP, "W-2", D(1), 70000)                        # a real bill: still asked for
bill(990003, SUP, "W-3", "2026-09-10", -90000)               # an old return, of a parked month
bill(990004, SUP, "W-4", D(1), 0)                            # a bill of nothing: as before
con.commit()
NEG = {int(r[0]) for r in con.execute("SELECT id FROM purchase_bill WHERE amount_p<0")}
'''

BILLS = PAGES + r'''
def lines():
    with app.test_request_context("/finance/porders"):
        return S.scan_lines(con), S.scan_lines(con, "parked", "2026-09"), porders.unscanned_bills(con), porders.scan_work(con)
try:
    L, LP, U, W = lines()
except Exception as e:
    L = LP = U = []; W = dict(scan=[], counts={}); ok("A0 the lists read", False, repr(e))
ids = [x.get("bill_id") for x in L]
ok("A1 'Bill scan karna hai': no purchase return, with a slip or without", ids and not (set(ids) & NEG), ids)
ok("A2 a real bill with no scan is still asked for (and one of nothing, as before)", 990002 in ids and 990004 in ids, ids)
ok("A3 the older returns too: a parked month's list and the month-end check hold none", not ({x.get("bill_id") for x in LP} & NEG) and U and not ({x["bill_id"] for x in U} & NEG))
ok("A4 the count of 'Scan ka kaam' is the list without returns", not ({x["bill_id"] for x in W["scan"]} & NEG) and W["counts"].get("scan", 0) >= 2)
h = page(S.scan_page, "/finance/porders/s454/scan?n=40"); t = text(h)
ok("A5 her screen draws no minus amount and no return", "W-2" in t and "W-1" not in t and "−₹" not in t and "-₹" not in t, t[:200])
def duty():
    x = FD.s1162_bills(DB)
    return x["n"] == len([z for z in L if z.get("kind") == "marg"]) and not (set(x["ids"]) & NEG), x
guard("A6 the duty count (her home, his Needs you) is the same list", duty)
def dm():
    m = json.load(open(MAP)); s = next(d for d in m["duties"] if d["id"] == "reception.bill_scan")["due_sql"]
    con.execute("DELETE FROM order_flow_due WHERE duty LIKE 'reception.bill_scan%'")
    a = con.execute(s).fetchone(); n0 = int(a["n"])
    con.execute("DELETE FROM purchase_bill WHERE amount_p<0"); b = con.execute(s).fetchone(); n1 = int(b["n"]); con.rollback()
    return n0 == n1 and n0 >= 1 and a["since"] == b["since"], (n0, n1)
con.commit(); guard("A7 the duty map's own count, when that row is missing: returns not in it either", dm)
def hub():
    s = PA_._scan_state(con); linked = {r[0] for r in q("SELECT bill_id FROM purchase_scan_link")}
    want = [r[0] for r in q("SELECT b.id FROM purchase_bill b WHERE " + PA_.EFF_BILL) if r[0] not in linked and r[0] not in NEG]
    return s is not None and s["unscanned_bills"] == len(want), (s and s["unscanned_bills"], len(want))
guard("A8 the purchase hub's 'bills with no scan' counts no return", hub)
def reg():
    r = SR.register(con, M(D(1))); x = {z["id"]: z for z in r["rows"]}
    return SR.s749_word(x[990001]) == "Return pending" and SR.s749_word(x[990002]) == "No scan" and "credit note" in SR._s749_next(x[990001]), SR.s749_word(x[990001])
guard("A9 his register: a return reads 'Return pending', never 'No scan'; a bill as before", reg)
def asks():
    ins("purchase_order", id=990010, created_at=D(2) + "T10:00:00", created_by="walk", vendor="WALK2 PHARMA", supplier_norm="WALK2 PHARMA", status="received", received_at=D(1) + "T10:00:00")
    ins("purchase_order_line", id=990010, order_id=990010, item="PRETOL 8", packs=1, arrived_by="reception", arrived_at=D(1) + "T10:00:00", supplied=1)
    bill(990011, "WALK2 PHARMA", "R-9", D(1), -1000); con.commit()
    o = dict(con.execute("SELECT * FROM purchase_order WHERE id=990010").fetchone())
    a = OS._asking(con, o, TODAY, {}); b = 990010 in [int(r[0]) for r in con.execute(ODB.S1161_SQL, (TODAY.isoformat(), "2026-10-01"))]
    bill(990012, "WALK2 PHARMA", "B-9", D(1), 1000); con.commit()
    a2 = OS._asking(con, o, TODAY, {}); b2 = 990010 in [int(r[0]) for r in con.execute(ODB.S1161_SQL, (TODAY.isoformat(), "2026-10-01"))]
    return (a, b, a2, b2) == (True, True, False, False), (a, b, a2, b2)
guard("A10 goods that came with no bill still ask for their paper when the dealer's only Marg entry is a return (not when it is a bill)", asks)
def twice():
    eff = q("SELECT b.bill_no FROM purchase_bill b WHERE b.supplier_norm='L.K. DRUG HOUSE' AND b.bill_date='2026-11-25' AND b.amount_p=-11600 AND " + PA_.EFF_BILL)
    return len(eff) <= 1, eff
guard("A11 L.K. Drug House 25-11: the return stands once in the live purchases", twice)
'''

CREDIT = PAGES + r'''
def cl():
    with app.test_request_context("/finance/porders"):
        return S.credit_lines(con)
def prep():                                                     # two returns with slips, made here so the walk never leans on today's data
    SR.s740_ensure(con)
    out = []
    for k, (rid, no, p) in enumerate(((990021, "77", 30000), (990022, "78", 40000))):
        sup = "WALK%d AGENCIES" % (k + 3)
        ins("s740_own", id=rid, sup=sup, supplier=sup, item="PRETOL 8", qty=2.0, unit="strip", est_p=p, source="slip", by="walk", at=D(3) + "T10:00:00")
        ins("preturn", id=rid, rno="R-99%02d" % (21 + k), sup=sup, supplier=sup, status="picked", created_at=D(3) + "T10:00:00", slip_at=D(3) + "T10:00:00",
            picked_at=D(3) + "T12:00:00", own_id=rid, prints=1)
        bill(rid, sup, no, D(1), -p)
    con.commit()
try:
    prep(); C = cl()
except Exception as e:
    C = []; ok("C0 the credit notes read", False, repr(e))
by = {x["marg_no"]: x for x in C}
ok("C1 each return Marg holds whose credit note is not in is listed, with its own return number", by.get("77", {}).get("rno") == "R-9921" and by.get("78", {}).get("rno") == "R-9922", sorted(by))
ok("C2 a return Marg holds without a slip is listed by Marg's number; an old month's is not", "W-1" in by and by["W-1"]["rno"] is None and "W-3" not in by, sorted(by))
ok("C3 no bill is ever among them", C and not [x for x in C if x["marg_no"] in ("W-2", "W-4")] and all(x["amount_p"] > 0 for x in C))
guard("C4 its own page, by that name: number, dealer, amount, 'Credit note scan karo'; no minus figure",
      lambda: (lambda t: ("Dealer ka credit note" in t and "R-9921" in t and "Marg wapsi 77" in t and "Credit note scan karo" in t and "₹300" in t and "−" not in t and "Bill nahi mil raha" not in t, t[:300]))(text(page(S.credit_page, "/finance/porders/s454/credit"))))
def home():
    h = page(S.home); n = re.search(r'id="row_credit" href="/finance/porders/s454/credit"><span class="n">(\d+)<', h)
    return n and int(n.group(1)) == len(C), n and n.group(0)
guard("C5 her orders home carries it as its own row", home)
def card():
    with app.test_request_context("/finance/porders/api/reception_card"):
        j = S.api_reception_card_s1349().get_json()
        L = S.scan_lines(con)
    return j["scan"] == len(L) and j["credit"] == len(C) and not ({x.get("bill_id") for x in L} & NEG), (j.get("scan"), j.get("credit"), len(L), len(C))
guard("C6 the card's counts: 'scan' without returns, 'credit' beside it", card)
guard("C7 'Aaj ka bill kaam' asks for no credit note and counts none", lambda: (lambda t: ("Wapsi ka kaagaz" not in t and "R-9921" not in t and "W-2" in t, t[:300]))(text(page(S.billkaam_page, "/finance/porders/s454/billkaam?all=scan"))))
def came():
    a = sqlite3.connect(AS); c = {r[1] for r in a.execute("PRAGMA table_info(bills)")}
    for sid, sup, no, amt, bid in ((990031, "WALK3 AGENCIES", "77", 300, 990021), (990032, "WALK4 AGENCIES", "78", 450, 990022)):
        v = dict(id=sid, kind="Pharmacy", vendor=sup, bill_no=no, bill_date=D(1), total_amount=amt, created_at=D(0) + "T09:00:00", stamp_no="B-W%d" % (sid % 100), status="captured",
                 submitted_at=D(0) + "T09:00:00", ocr_status="done", lane="pharmacy"); v = {k: x for k, x in v.items() if k in c}
        a.execute("INSERT INTO bills (%s) VALUES (%s)" % (",".join(v), ",".join("?" * len(v))), tuple(v.values()))
        ins("purchase_scan_link", bill_id=bid, asset_bill_id=sid, grade="EXACT", matched_on="walk", linked_at=D(0) + "T09:05:00")
    a.commit(); a.close(); con.commit()
    n = {x["marg_no"] for x in cl()}
    return "77" not in n and "W-1" in n, n
guard("C8 the credit note scanned: that return leaves the list by itself, the others stay", came)
guard("C10 a credit note scanned with another amount is Amir's to settle, never asked for again", lambda: (lambda n: ("78" not in n and "W-1" in n, n))({x["marg_no"] for x in cl()}))
def off():
    PA_._assets_db = AS + ".none"
    con.execute("UPDATE setting SET value=value WHERE key='alert.on'"); con.commit()
    return cl() == [], "asked while the scans could not be read"
guard("C9 the scans unreadable: no credit note is asked for", off)
'''

STRENGTH = HEAD + r'''
import pharm_alert as PA, strength_check as SC
PA.CLOCK = SC.CLOCK = dt.datetime(2026, 12, 20, 10, 0, 0); PA.PUSHER = lambda *a: True
PA.ensure(con); SC.ensure(con)
con.execute("UPDATE setting SET value='1' WHERE key IN ('alert.on','strength.on')"); con.execute("UPDATE setting SET value='2026-12-01' WHERE key='strength.since'"); con.commit()
REAL = dict(q("SELECT id, settled_at FROM pharm_alert WHERE kind='strength'"))
K8, K4 = "PRETOL 8", "PRETOL-4"
BOTH, EIGHT = ["PRETOL-4", "PRETOL-8", "TYCOB-FORT"], ["PRETOL-8"]
MADE = {443: ["PRETOL-4", "PRETOL-8", "TYCOB-FORT", "ASTOFEN-SP", "FLEMCORT 6", "TYRO-BR"]}; SAY = set()
def reader(sid):
    if sid in SAY:
        return []
    if sid in MADE:
        return MADE[sid]
    import provisional_s781 as P7
    return [str(x.get("name") or "") for x in P7.scan_lines(int(sid))]
SC.SCAN_READER = reader
N = [990100]
def line(sn, item, day, state="still_to_come", reason="", oid=None, **k):
    N[0] += 1; oid = oid or N[0]
    ins("order_book_line", line_id=N[0], order_id=oid, sn=sn, vendor=sn, item=item, item_key=item, day=day, at=day + "T11:00:00", packs=10, pack_size=10, state=state, reason=reason,
        built_at="2026-12-20T00:00:00", **k)
    return oid
def case(sn, older, names=BOTH, day="2026-12-12", scan="2026-12-15"):
    """The dealer's order of PRETOL-4 on 12-12 and a paper scanned on 15-12; `older` = the dealer's other lines."""
    for o in older:
        line(sn, **o)
    oid = line(sn, K4, day); sid = 990000 + oid % 1000 + 5000
    MADE[sid] = names
    ins("order_scan_tie", order_id=oid, asset_bill_id=sid, stamp="W", scan_at=scan + "T12:46:00", tied_at=scan + "T12:50:00", how="walk", arrived=1)
    return oid, sid
old8 = lambda **k: dict(dict(item=K8, day="2026-12-07"), **k)
T = {}
T["two"] = case("W TWO", [old8()])
T["none"] = case("W NONE", [])
T["came"] = case("W CAME", [old8(state="came", reason="came on bill 1 08-12", arrived_day="2026-12-08", scan_id=980001)])
T["again"] = case("W AGAIN", [old8(state="dropped", reason="ordered again 10-12 (order 1)", drop_day="2026-12-11")])
T["late"] = case("W LATE", [old8(state="dropped", reason="not supplied -- dropped 11-12", drop_day="2026-12-11")])
T["long"] = case("W LONG", [dict(item=K8, day="2026-11-20", state="dropped", reason="not supplied -- dropped 25-11", drop_day="2026-11-25")])
T["after"] = case("W AFTER", [dict(item=K8, day="2026-12-16")])
T["other"] = case("W OTHER", []); line("W OTHER DEALER", K8, "2026-12-07")
T["marg"] = case("W MARG", [old8(state="came", reason="came on bill M1 12-12", arrived_day="2026-12-12", bill_no="M1")])
T["paired"] = case("W PAIRED", [old8(state="came", reason="came on bill M2 12-12", arrived_day="2026-12-12", bill_no="M2")])
ins("purchase_bill", id=990902, supplier_norm="W PAIRED", supplier="W PAIRED", bill_no="M2", bill_date="2026-12-12", month="2026-12", amount_p=100, source_md5="w")
ins("purchase_scan_link", bill_id=990902, asset_bill_id=980002, grade="EXACT", matched_on="walk", linked_at="2026-12-13T10:00:00")
con.commit()
R = SC.scan(con)
def raised(k):
    return len(q("SELECT 1 FROM pharm_alert WHERE key LIKE ?", ("strength:%d:%d:%%" % (T[k][1], T[k][0]),)))
ok("B1 one bill, two open orders (PRETOL 8 of 07-12, PRETOL-4 of 12-12): no alert", raised("two") == 0)
ok("B2 PRETOL 8 on no order at all: the alert is raised", raised("none") == 1, R)
ok("B3 the older order's PRETOL 8 had already come on another paper: raised", raised("came") == 1)
ok("B4 the older line was ordered again (its need is on the newer order): raised", raised("again") == 1)
ok("B5 dropped as not supplied four days before, then sent: no alert", raised("late") == 0)
ok("B6 dropped twenty days before: raised", raised("long") == 1)
ok("B7 an order placed after the paper was scanned explains nothing: raised", raised("after") == 1)
ok("B8 another dealer's open order explains nothing: raised", raised("other") == 1)
ok("B9 Marg already holds this bill, its scan not paired yet: no alert", raised("marg") == 0)
ok("B10 that Marg bill belongs to another paper: raised", raised("paired") == 1)
def words():
    a = q("SELECT id FROM pharm_alert WHERE key LIKE ?", ("strength:%d:%%" % T["none"][1],))[0][0]
    s = {r[0]: (r[1], r[2], r[3]) for r in q("SELECT person, title_hi, body_hi, buttons FROM pharm_alert_step WHERE alert_id=?", (a,))}
    ln = PA.line(con, "shivani")
    return s["reception"][0] == "PRETOL: box Darpan ko dikhaiye" and "Dikha diya" in s["reception"][2] and s["darpan"][0] == "PRETOL: box check kijiye" and "Order: 4 · Bill par: 4 / 8" in s["reception"][1] \
        and "Dealer ko wapsi" in s["darpan"][2] and "box Darpan ko dikhaiye" in ln["mine_text"], (s, ln)
guard("B11 a real alert's line says what to do: 'PRETOL: box Darpan ko dikhaiye', Darpan 'PRETOL: box check kijiye'", words)
ok("B12 no new line says only 'Dhyan dijiye'", not q("SELECT 1 FROM pharm_alert_step s JOIN pharm_alert a ON a.id=s.alert_id WHERE a.kind LIKE 'strength%' AND s.title_hi LIKE 'Dhyan%' AND a.made_at LIKE '2026-12-20%'"))
def old_alert(sn, k, **c):
    oid, sid = T[k] if k in T else case(sn, [old8()])
    T.setdefault(k, (oid, sid)); con.commit()
    key = "strength:%d:%d:PRETOL #" % (sid, oid)
    aid, _n = PA.raise_alert(con, "strength", key, "h", "b", item="PRETOL", dealer=sn, steps=[dict(person="reception", need="tap", title_hi="Dhyan dijiye: PRETOL", buttons=[["seen", "Dekh liya", "main"]]),
                             dict(person="darpan", need="tap", title_hi="Box", buttons=[["box_ok", "ok", "main"]])])
    ins("strength_case", kind="strength", key=key, fam="PRETOL #", sid=sid, order_id=oid, dealer=sn, ordered="4", scanned="4 / 8", alert_id=aid, found_at="2026-12-15T13:00:03", **c); con.commit()
    return aid, sid
def recheck():
    f, _ = old_alert("W TWO", "two"); u, us = old_alert("W UNREAD", "unread"); w, _ = old_alert("W WISH", "wish", want_return_by="darpan", want_return_at="2026-12-15T14:00:00")
    SAY.add(us)
    d = [s["id"] for s in PA.open_for(con, "darpan") if s["alert_id"] == f][0]; PA.tap(con, d, "box_ok", "darpan", "darpan")
    n0 = len(q("SELECT 1 FROM pharm_alert WHERE kind='strength' AND settled_at IS NULL"))
    r = SC.scan(con); g = lambda i: q("SELECT settled_at, settled_how FROM pharm_alert WHERE id=?", (i,))[0]
    st = dict(q("SELECT person, done_how FROM pharm_alert_step WHERE alert_id=?", (f,)))
    real = q("SELECT settled_at FROM pharm_alert WHERE key LIKE ?", ("strength:%d:%%" % T["none"][1],))[0][0]
    T["f"] = f
    return g(f)[0] and "07-12" in g(f)[1] and st == {"reception": "withdrawn", "darpan": "box_ok"} and g(u)[0] is None and g(w)[0] is None and real is None, (g(f), st, g(u), g(w), real)
guard("B13 an open alert that is false closes by itself with the reason; Darpan's own tap kept; a real one, one whose paper is not read, one sent for return: all stay", recheck)
guard("B14 the closed one is gone from his places and hers", lambda: (T["f"] not in [a["id"] for a in PA.owner_open(con)] and T["f"] not in [s["alert_id"] for s in PA.open_for(con, "reception")]))
def live():
    r = q("SELECT settled_at, settled_how FROM pharm_alert WHERE key='strength:443:175:PRETOL #'")
    return not r or bool(r[0][0]), r
guard("B15 the live alert of B-0443 (PRETOL, Kedar) is closed by this pass", live)
guard("B16 a second pass raises nothing and closes nothing", lambda: (lambda r: (r["raised"] == 0 and r["withdrawn"] == 0, r))(SC.scan(con)))
'''


def part(name, code, fin, db, asd, dmap):
    d = tempfile.mkdtemp(prefix="w1413_")
    try:
        shutil.copy(db, d + "/finance.db"); shutil.copy(asd, d + "/assets.db")
        env = dict(os.environ, ORDER_PUSH_STUB=d + "/stub.jsonl", OWNER_NOTICE_STUB=d + "/n.txt", TZ="Asia/Kolkata")
        p = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", code, fin, d + "/finance.db", d + "/assets.db", dmap], capture_output=True, text=True, timeout=600, env=env)
        got = [l for l in p.stdout.splitlines() if l.startswith(("OK  ", "RED "))]
        if p.returncode or not got:
            got.append("RED  %s stopped -- %s" % (name, (p.stderr or p.stdout).strip()[-400:].replace("\n", " | ")))
        return got
    finally:
        shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    a = [os.path.abspath(x) for x in sys.argv[1:5]]
    res = []
    for nm, code in (("bills", BILLS), ("credit", CREDIT), ("strength", STRENGTH)):
        res += part(nm, code, *a)
    print("\n".join(res))
    n = sum(1 for r in res if r.startswith("OK  "))
    print("WALK %d/%d" % (n, len(res)))
    sys.exit(0 if n == len(res) else 1)
