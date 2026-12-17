#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1439.py <finance code dir> <finance.db copy> <assets.db copy> <spine.db copy> <assetapp code dir> -- S1439 on copies, with a made-up dealer
and made-up readings (no call leaves the box); the old files go red."""
import contextlib, datetime as dt, importlib.util, io, json, os, re, shutil, sqlite3, sys, tempfile
code, db, assets, spine, app = [os.path.abspath(x) for x in sys.argv[1:6]]
os.environ["SPINE_DB"] = spine
sys.path.insert(0, code)
T = tempfile.mkdtemp(prefix="s1439_")
F, A = os.path.join(T, "f.db"), os.path.join(T, "a.db")
shutil.copyfile(db, F); shutil.copyfile(assets, A)
os.environ["ASSETS_DB"] = A
res, err = [], io.StringIO()


def ck(name, fn):
    try:
        with contextlib.redirect_stderr(err):
            r = fn()
        ok, why = r is True, "" if r is True else " -- %s" % str(r)[:230]
    except Exception as e:                                        # noqa: BLE001
        ok, why = False, " (%s: %s)" % (e.__class__.__name__, str(e)[:130])
    res.append(ok)
    print("%s %s%s" % ("ok " if ok else "RED", name, why), flush=True)


def load(name):
    sp = importlib.util.spec_from_file_location(name, os.path.join(app, name + ".py")); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m


CR = load("claude_reader")
try:
    FP = load("claude_free_pass")
except Exception:                                                 # noqa: BLE001 -- the old code has none
    FP = None
with contextlib.redirect_stderr(err):
    import purchase_app as PA
    import provisional_s781 as P
    import bill_lines as B
# ------------------------------------------------------------------ the reader
R = os.path.join(T, "r.db"); UP = os.path.join(T, "up"); os.mkdir(UP)
rc = sqlite3.connect(R)
rc.executescript("CREATE TABLE settings(key TEXT PRIMARY KEY, value TEXT);CREATE TABLE bills(id INTEGER PRIMARY KEY, kind TEXT, lane TEXT, status TEXT, doc_kind TEXT, source_stored TEXT, submitted_at TEXT, created_at TEXT);")
rc.commit(); rc.close()
for n in "abcdef": open(os.path.join(UP, n + ".pdf"), "wb").write(b"%PDF-1.4 made up")
CR._key = lambda: "x"
ASK, ANS = [], {}


def post(body, key):
    t = next(c["text"] for c in body["messages"][0]["content"] if c.get("type") == "text")
    k = "look" if "Answer ONE question" in t else "read"
    ASK.append((k, t)); a = ANS.get(k)
    return (200, {"stop_reason": "end_turn", "content": [{"type": "text", "text": json.dumps(a)}]}, "") if a is not None else (400, {"error": {"message": "no"}}, "")


CR._post = post
def bill(items, **k): return dict(dict(doc_kind="tax_invoice", is_summary=False, vendor="ZZ WALK", bill_no="1", bill_date="2026-12-11", total_amount=3420, items=items), **k)
def it(name, q, free=None, amount=100.0, **k): return dict(dict(name=name, qty=q, free=free, rate=10, amount=amount, unit="15'"), **k)
def read(first, look, bid=1, f="a"):
    ASK.clear(); ANS.clear(); ANS["read"] = first
    if look is not None: ANS["look"] = look
    d = CR.read_pharmacy(os.path.join(UP, f + ".pdf"), bid=bid, db_path=R)
    c = sqlite3.connect(R); s = c.execute("SELECT data FROM claude_reading WHERE bill_id=?", (bid,)).fetchone(); c.close()
    return d, json.loads(s[0]) if s else None, [k for k, _t in ASK]
def L(*l, **k): return dict(dict(free_column="FREE", total_qty=None, lines=[dict(name=n, qty=q, free=f) for n, q, f in l]), **k)
ck("R1 the bill prompt says where free goods are printed (column, 25+5, a zero line)", lambda: (lambda t: "Sch%/Qty" in t and '"25+5"' in t and "QTY 0" in t)((read(bill([it("ONKET", 25, 5)]), None), [t for k, t in ASK if k == "read"][0])[1]))
ck("R2 free goods read the first time: one call, as before", lambda: read(bill([it("ONKET", 25, 5)]), L(("ONKET", 1, 1)))[2] == ["read"])
def r3():
    d, s, a = read(bill([it("ONKET DT 15'", 25)]), L(("ONKET DT 15'", 25, 5), total_qty=30), bid=3)
    return (a == ["read", "look"] and d["items"][0]["free"] == 5 and d["items"][0]["qty"] == 25 and s["items"][0]["free"] == 5 and s["free_look"]["column"] == "FREE") or (a, d)
ck("R3 Ess Kay 1339's kind: free goods left blank -> a second look fills them, and the reading keeps them", r3)
ck("R4 Gunina 105747's kind: the zero line takes its 1 free", lambda: (lambda d: [(i["qty"], i["free"]) for i in d["items"]] == [(9, 0), (0, 1), (10, 0)] or d)(
    read(bill([it("CHEXID D CAP", 9), it("CHEXID D CAP", 0, amount=0), it("GEN D3 NANO TAB", 10)]), L(("CHEXID D CAP", 9, 0), ("CHEXID D CAP", 0, 1), ("GEN D3 NANO TAB", 10, 0)), bid=4)[0]))
ck("R5 no such column on the bill: stays not read, and is not asked again", lambda: (lambda d: (d["items"][0]["free"] is None and CR.needs_look(d) is False) or d)(read(bill([it("ONKET", 25)]), L(("ONKET", 25, None), free_column=None), bid=5)[0]))
ck("R6 the second look failing leaves the first reading as it was", lambda: (lambda d, s, a: (d["items"][0]["free"] is None and "free_look" not in s and a.count("look") == 1) or (d, a))(*read(bill([it("ONKET", 25)]), None, bid=6)))
ck("R7 a statement, a credit note, a stock voucher: never looked at again", lambda: [read(dict(is_summary=True, dealer="ZZ WALK", lines=[]), L(("A", 1, 1)), bid=7)[2], read(bill([it("A", 1)], doc_kind="credit_note"), L(("A", 1, 1)), bid=8)[2],
                                                                                   read(bill([it("A", 1)], doc_kind="stock_voucher", bill_no="L000045"), L(("A", 1, 1)), bid=9)[2]] == [["read"]] * 3)
def r8():
    m = lambda items, look: (lambda d: (CR.merge_look(d, CR.clean_look(look)), d["items"])[1])(dict(items=items))
    a = m([it("A", 10, 2), it("B", 5)], L(("A", 10, 3), ("B", 5, 0), total_qty=18))[0]           # the printed total: 10+3+5
    b = m([it("A", 10, 2), it("B", 5)], L(("A", 10, 3), ("B", 5, 0), total_qty=None))[0]
    c = m([it("A", 10, 2), it("B", 5, 0)], L(("A", 10, 3), ("B", 5, 0), total_qty=17))[0]
    return (a["free"] == 3 and "free_doubt" not in a and b["free"] == 2 and b["free_doubt"] == 3 and c["free"] == 2 and "free_doubt" not in c) or (a, b, c)
ck("R8 two looks, two answers: the printed total quantity decides; without it the line is marked, not guessed", r8)
ck("R9 a different item's free goods are never laid on a line", lambda: (lambda d: CR.merge_look(d, CR.clean_look(L(("ZINC", 9, 4), ("B", 5, 1)))) == 1 and d["items"][0]["free"] is None and d["items"][1]["free"] == 1)(dict(items=[it("AMOX", 10), it("B", 5)])))
def r10():
    c = sqlite3.connect(R); c.execute("UPDATE settings SET value=value"); c.commit(); c.close()
    n = CR.cap; CR.cap = lambda con: 0 if ASK else 400
    try: d, s, a = read(bill([it("ONKET", 25)]), L(("ONKET", 25, 5)), bid=10)
    finally: CR.cap = n
    return (a == ["read"] and d["items"][0]["free"] is None) or a
ck("R10 the day's limit: the second look waits, the bill is read", r10)
def p1():
    c = sqlite3.connect(R); c.execute("DELETE FROM claude_reading")
    for i, (f, kind, items, k) in enumerate((("a", "Pharmacy", [it("ONKET", 25)], {}), ("b", "Pharmacy", [it("X", 5, 0)], {}), ("c", "Pharmacy credit note", [it("ONKET", 25)], {}), ("d", "Pharmacy", [it("ONKET", 25)], dict(doc_kind="credit_note")),
                                             ("e", "Pharmacy", [it("ONKET", 25)], {}), ("f", "Pharmacy", [it("ONKET", 25)], {}))):
        c.execute("INSERT INTO bills VALUES(?,?,?,?,?,?,?,?)", (100 + i, kind, "pharmacy", "rejected" if f == "e" else "captured", "", f + ".pdf", "2026-10-02T10:00" if f == "f" else "2026-12-11T10:00", ""))
        c.execute("INSERT INTO claude_reading(bill_id, at, model, ok, doc_kind, data) VALUES(?,?,?,1,?,?)", (100 + i, "2026-12-11 10:00:00", "m", k.get("doc_kind", "tax_invoice"), json.dumps(bill(items, **k))))
    c.commit(); before = dict(c.execute("SELECT bill_id, data FROM claude_reading")); c.close()
    ASK.clear(); ANS.clear(); ANS["look"] = L(("ONKET", 25, 5)); out = []
    n = FP.run(R, UP, gap=0, say=out.append); n2 = FP.run(R, UP, gap=0, say=out.append)
    c = sqlite3.connect(R); after = dict(c.execute("SELECT bill_id, data FROM claude_reading")); c.close()
    ch = [k for k in after if after[k] != before[k]]
    return (ch == [100] and json.loads(after[100])["items"][0]["free"] == 5 and n["looked"] == 1 and n2["looked"] == 0 and "25+? -> 25+5" in out[0] and not any("ZZ" in o for o in out)) or (ch, n, n2, out)
ck("P1 the pass over the bills already read: only unread pharmacy bills since the day given, once, only the reading, no name printed", p1)
# ------------------------------------------------------------------ the page
PA._assets_db = A
con = sqlite3.connect(F); con.row_factory = sqlite3.Row
D, today = "ZZ WALK PHARMA", dt.date.today()
M, day = today.strftime("%Y-%m"), today.isoformat()
past = (today - dt.timedelta(days=40)).isoformat()
t = dict(con.execute("SELECT b.* FROM purchase_bill b WHERE " + PA.EFF_BILL + " AND b.bw_md5 IS NOT NULL ORDER BY b.bill_date DESC LIMIT 1").fetchone())
tl = dict(con.execute("SELECT * FROM purchase_line WHERE cur=1 AND direction='PURCHASE' ORDER BY id DESC LIMIT 1").fetchone())
NB, NS = [9100000], [8100000]


def row(tab, d): con.execute("INSERT INTO %s (%s) VALUES (%s)" % (tab, ",".join(d), ",".join("?" * len(d))), list(d.values()))


def marg(no, date, lines, total=None):
    NB[0] += 1; net = 0
    for i, pk, q, f, r, di, tx in lines:
        n = int(round(q * r * 100 * (1 - di / 100.0) * (1 + tx / 100.0))); net += n
        l = dict(tl, supplier_norm=D, bill_no=no, bill_date=date, month=date[:7], item=i, packing=pk, qty=q, free=f, rate_p=int(round(r * 100)), discount_pct=di, tax=tx, net_amount_p=n,
                 amount_p=int(round(q * r * 100)), direction="PURCHASE", cur=1)
        l.pop("id"); row("purchase_line", l)
    row("purchase_bill", dict(t, id=NB[0], supplier=D, supplier_norm=D, bill_no=no, bill_date=date, month=date[:7], amount_p=total or int(round(net / 100.0)) * 100, scan_bill_id=None, verdict=None))
    return NB[0], int(round(net / 100.0))


ac = sqlite3.connect(A)
bc = {r[1] for r in ac.execute("PRAGMA table_info(bills)")}
crc = {r[1] for r in ac.execute("PRAGMA table_info(claude_reading)")}


def scan(no, total, items, link):
    """items: dict(name, unit, qty, rate, amount, free ...): the bill_items rows and the reading beside them, as the scan app keeps them"""
    NS[0] += 1
    d = dict(id=NS[0], kind="Pharmacy", vendor=D, bill_no=no, bill_date=day, total_amount=total, stamp_no="W-%d" % NS[0], submitted_at=day + "T10:00", created_at=day + " 04:30:00", bill_month=M, lane="pharmacy", status="captured")
    d = {k: v for k, v in d.items() if k in bc}
    ac.execute("INSERT INTO bills (%s) VALUES (%s)" % (",".join(d), ",".join("?" * len(d))), list(d.values()))
    for i in items:
        ac.execute("INSERT INTO bill_items (bill_id, item_name, pack_size, quantity, rate, amount) VALUES (?,?,?,?,?,?)", (NS[0], i["name"], i["unit"], i["qty"], i["rate"], i["amount"]))
    c = {k: v for k, v in dict(bill_id=NS[0], at=day + " 10:00:00", model="m", ok=1, doc_kind="tax_invoice", data=json.dumps(dict(items=items))).items() if k in crc}
    ac.execute("INSERT INTO claude_reading (%s) VALUES (%s)" % (",".join(c), ",".join("?" * len(c))), list(c.values()))
    con.execute("INSERT INTO purchase_scan_link (bill_id, asset_bill_id, grade, matched_on, linked_at) VALUES (?,?,'EXACT','walk',?)", (link, NS[0], day))


def pl(name, pk, q, r, free=None, **k): return dict(dict(name=name, unit=pk, qty=q, rate=r, amount=round(q * r, 2), free=free, mrp=1.0), **k)
PASTS = (("WALKONE DT", "1*15", 137.16), ("WALKTWO CAP", "1*10", 88.30), ("WALKFIVE", "1*10", 50.0), ("WALKSIX", "1*10", 60.0), ("ZORBAX GEL", "30GM", 70.0))
for n, (i, pk, r) in enumerate(PASTS): marg("P%d" % n, past, [(i, pk, 10, 0, r, 5, 5)])
def both(no, mlines, slines, dt_=0):
    b, net = marg(no, day, mlines); scan(no, net + dt_, slines, b); return b
both("E2318", [("WALKONE DT", "1*15", 25, 5, 137.16, 5, 0)], [pl("WALKONE DT 15'", "15'", 25, 137.16, 5)], 162)
both("G1207", [("WALKTWO CAP", "1*10", 9, 1, 88.30, 5, 5), ("WALKFIVE", "1*10", 10, 0, 50, 5, 5)], [pl("WALKTWO CAP", "1*10", 9, 88.3, 0), pl("WALKTWO CAP", "1*10", 0, 88.3, 1), pl("WALKFIVE TAB", "1*10", 10, 50, 0)])
both("B1000", [("ZORBAX GEL", "30GM", 10, 0, 70, 5, 5)], [pl("ZORBAX GEL", "30GM", 10, 70, 5)])
both("M7762", [("WALKFIVE", "1*10", 20, 0, 50, 5, 5), ("ZORBAX GEL", "30GM", 10, 0, 70, 5, 5)], [pl("WALKFIVE TAB", "1*10", 8, 50, 0), pl("KETOPRO CREAM", "20GM", 10, 70, 0)])
both("K2050", [("WALKSIX", "1*10", 20, 0, 60, 5, 5)], [pl("WALKSIX", "1*10", 20, 66, 0)])
both("S9001", [("WALKSIX", "1*10", 20, 4, 60, 5, 5)], [pl("WALKSIX", "1*10", 20, 60, 5, free_doubt=4)])
both("S9002", [("WALKSIX", "1*10", 20, 4, 60, 5, 5)], [pl("WALKSIX", "1*10", 20, 60, 0)])
both("S9003", [("WALKSIX", "1*10", 20, 4, 60, 5, 5)], [pl("WALKSIX", "1*10", 24, 60, 0, amount=1200.0)])
both("F4364", [("WALKSIX", "1*10", 20, 4, 60, 5, 5)], [pl("WALKSIX", "1*10", 20, 60, 5)])
both("L7720", [("WALKFIVE", "1*10", 59, 0, 50, 20.83, 5), ("WALKFIVE", "1*10", 1, 0, 50, 20.83, 5)], [pl("WALKFIVE TAB", "1*10", 50, 50, 10)])
both("Q4530", [("WALKFIVE", "1*10", 20, 0, 50, 5, 5)], [pl("WALKFIVE TAB", "1*10", 25, 50, 0)], 249)
ac.commit(); ac.close()
con.execute("INSERT INTO setting (key, value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (PA.REMATCH_SEEN_KEY, PA._scan_fingerprint()))
con.commit()
X, page = {}, ""
try:
    with contextlib.redirect_stderr(err):
        X = {x["bill"]["bill_no"]: x for x in P.differences(con, M) if x["bill"]["supplier"] == D}
        page = P.differs_html(con, M, "/finance/purchase")
except Exception as e:                                            # noqa: BLE001
    print("page: %r" % e)
def W(no): return " // ".join(P.diff_words(X[no]))
def panel(no): return re.sub(r"<[^>]+>", "|", P._panel(con, X[no], "/finance/purchase"))
ck("D1 the bill's side says 25 + 5 free; the fault stays the GST, and the free goods are said to agree", lambda: ("25 + 5 free|" in panel("E2318").split("pack 1*15")[0] and "GST is 0% in Marg" in W("E2318") and "5 free, also on the bill" in W("E2318")) or (W("E2318"), panel("E2318")[:400]))
ck("D2 the zero line's 1 free read: nothing differs", lambda: "G1207" not in X and len(X) > 3)
ck("D3 free goods on the bill, none in Marg: named with the number", lambda: "Free: the bill has 5 free, Marg has none" in W("B1000") or W("B1000"))
ck("D4 the totals agree but the scan's lines do not: 'scan unclear', not Marg's fault", lambda: (P.chip(X["M7762"]) == "Scan unclear: look at the paper" and "Marg has" not in P.chip(X["M7762"]) and {d["kind"] for d in X["M7762"]["diffs"]} == {"doubt"}) or (P.chip(X["M7762"]), W("M7762")))
ck("D5 ... a misread rate too", lambda: P.chip(X["K2050"]) == "Scan unclear: look at the paper" or W("K2050"))
ck("D6 ... in amber, beside Marg's line, and Amir is not told Marg is wrong", lambda: ('class="chip unsure">Scan unclear' in page and '<tr class="unsure">' in page and "Scan saaf nahi padha" in " ".join(P._hi_parts(X["K2050"])) and "Marg mein" not in " ".join(P._hi_parts(X["K2050"]))) or P._hi_parts(X["K2050"]))
ck("D7 two readings of the free goods, one of them Marg's: agrees", lambda: "S9001" not in X and len(X) > 3)
ck("D8 the scan reads no free goods where Marg has some: 'scan unclear'", lambda: P.chip(X["S9002"]) == "Scan unclear: look at the paper" and "Marg has 4 free" in W("S9002"))
ck("D9 free goods counted inside the bill's quantity: nothing differs", lambda: "S9003" not in X and len(X) > 3)
ck("D10 a real difference stays Marg's: 5 free against 4, 25 against 20 with the totals apart", lambda: ("the bill says 5, Marg has 4" in W("F4364") and "the bill says 25, Marg has 20" in W("Q4530") and P.chip(X["Q4530"]).startswith("Marg differs")) or (W("F4364"), W("Q4530")))
ck("D11 on the PC the paper opens full width and full height under the lines; the phone as before", lambda: "full size" in page and "@media (min-width:1000px){#s781diff{" in P.CSS and "height:calc(100vh - 60px)" in P.CSS and "#s781 .pv .s738f iframe{width:100%;height:480px" in P.CSS)
ck("D13 Deepam 772's kind: the free ones entered as bought, the money the same -- nothing differs", lambda: ("L7720" not in X and len(X) > 3) or (W("L7720") if "L7720" in X else len(X)))
def d12():
    n0 = con.total_changes
    P.differences(con, M); return con.total_changes == n0 and not re.search("S1436|S1439", err.getvalue()) and hasattr(B, "paper_qty")
ck("D12 the page writes nothing and swallowed no fault", d12)
shutil.rmtree(T, ignore_errors=True)
print("WALK %d/%d" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)
