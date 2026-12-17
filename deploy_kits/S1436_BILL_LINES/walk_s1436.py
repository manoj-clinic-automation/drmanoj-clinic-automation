#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1436.py <code dir> <finance.db copy> <assets.db copy> [spine.db copy] -- S1436 on copies, with a made-up dealer's bills; the old files go red."""
import datetime as dt, io, contextlib, os, shutil, sqlite3, sys, tempfile
code, db, assets = [os.path.abspath(x) for x in sys.argv[1:4]]
if len(sys.argv) > 4:
    os.environ["SPINE_DB"] = os.path.abspath(sys.argv[4])
sys.path.insert(0, code)
T = tempfile.mkdtemp(prefix="s1436_")
F, A = os.path.join(T, "f.db"), os.path.join(T, "a.db")
shutil.copyfile(db, F); shutil.copyfile(assets, A)
os.environ["ASSETS_DB"] = A
res = []


def ck(name, fn):
    try:
        ok, why = bool(fn()), ""
    except Exception as e:                                        # noqa: BLE001
        ok, why = False, " (%s: %s)" % (e.__class__.__name__, str(e)[:110])
    res.append(ok)
    print("%s %s%s" % ("ok " if ok else "RED", name, why), flush=True)


err = io.StringIO()
with contextlib.redirect_stderr(err):
    import purchase_app as PA
    import provisional_s781 as P
    import amir_day as AD
    import amir_visit as AV
try:
    import bill_lines as B
except ImportError:
    B = None
PA._assets_db = A
con = sqlite3.connect(F); con.row_factory = sqlite3.Row
D = "ZZ WALK PHARMA"
today = dt.date.today()
M = today.strftime("%Y-%m")
day = today.isoformat()
past = (today - dt.timedelta(days=40)).isoformat()
t = dict(con.execute("SELECT b.* FROM purchase_bill b WHERE " + PA.EFF_BILL + " AND b.bw_md5 IS NOT NULL ORDER BY b.bill_date DESC LIMIT 1").fetchone())
tl = dict(con.execute("SELECT * FROM purchase_line WHERE cur=1 AND direction='PURCHASE' ORDER BY id DESC LIMIT 1").fetchone())
NB = [9000000]


def row(tab, d):
    con.execute("INSERT INTO %s (%s) VALUES (%s)" % (tab, ",".join(d), ",".join("?" * len(d))), list(d.values()))


def marg(no, date, lines, total=None):
    """lines: (item, packing, qty, free, rate, disc, tax)"""
    NB[0] += 1
    net = 0
    for it, pk, q, f, r, di, tx in lines:
        n = int(round(q * r * 100 * (1 - di / 100.0) * (1 + tx / 100.0)))
        net += n
        l = dict(tl, supplier_norm=D, bill_no=no, bill_date=date, month=date[:7], item=it, packing=pk, qty=q, free=f, rate_p=int(round(r * 100)),
                 discount_pct=di, tax=tx, net_amount_p=n, amount_p=int(round(q * r * 100)), direction="PURCHASE", cur=1)
        l.pop("id")
        row("purchase_line", l)
    b = dict(t, id=NB[0], supplier=D, supplier_norm=D, bill_no=no, bill_date=date, month=date[:7], amount_p=total or int(round(net / 100.0)) * 100, scan_bill_id=None, verdict=None)
    row("purchase_bill", b)
    return NB[0]


ac = sqlite3.connect(A)
bc = {r[1] for r in ac.execute("PRAGMA table_info(bills)")}
NS = [8000000]


def scan(no, total, items, link=None):
    """items: (name, pack, qty, rate, amount)"""
    NS[0] += 1
    d = dict(id=NS[0], kind="Pharmacy", vendor=D, bill_no=no, bill_date=day, total_amount=total, stamp_no="W-%d" % NS[0], submitted_at=day + "T10:00", created_at=day + " 04:30:00",
             bill_month=M, lane="pharmacy", status="captured")
    d = {k: v for k, v in d.items() if k in bc}
    ac.execute("INSERT INTO bills (%s) VALUES (%s)" % (",".join(d), ",".join("?" * len(d))), list(d.values()))
    for n, pk, q, r, a in items:
        ac.execute("INSERT INTO bill_items (bill_id, item_name, pack_size, quantity, rate, amount) VALUES (?,?,?,?,?,?)", (NS[0], n, pk, q, r, a))
    if link:
        con.execute("INSERT INTO purchase_scan_link (bill_id, asset_bill_id, grade, matched_on, linked_at) VALUES (?,?,'EXACT','walk',?)", (link, NS[0], day))
    return NS[0]


# the dealer's past: GST 5% on everything
for i, (it, pk, r) in enumerate((("WALKONE DT", "1*10", 82.14), ("WALKTWO CAP", "1*10", 88.30), ("WALKTHREE SPRAY", "1*1", 267.86), ("WALKFOUR 200 PATCH", "1*2", 178.29),
                                 ("WALKFIVE", "1*10", 50.0), ("WALKSIX", "1*10", 60.0))):
    marg("P%d" % i, past, [(it, pk, 10, 0, r, 5, 5)])
g_ = marg("G1207", day, [("WALKTWO CAP", "1*10", 9, 1, 88.30, 5, 5), ("WALKFIVE", "1*10", 10, 0, 50, 5, 5)])
s_g = scan("G1207", 1254.0 and round((9 * 88.3 + 500) * .95 * 1.05), [("WALKTWO CAP", None, 9, 88.3, 794.7), ("WALKTWO CAP", None, 0, 88.3, 0), ("WALKFIVE TAB", "1*10", 10, 50, 500)], g_)
e_ = marg("E2318", day, [("WALKONE DT", "1*15", 25, 5, 137.16, 5, 0)])
s_e = scan("E2318", 3420.0, [("WALKONE DT 15'", "15'", 25, 137.16, 3429)], e_)
w_ = marg("W3429", day, [("WALKONE DT", "1*10", 25, 0, 137.16, 5, 5)])
s_w = scan("W3429", 3420.0, [("WALKONE DT 15'", "15'", 25, 137.16, 3429)], w_)
q_ = marg("Q4530", day, [("WALKFIVE", "1*10", 20, 0, 50, 5, 5), ("WALKSIX", "1*10", 10, 0, 60, 5, 5)], total=187000)
s_q = scan("Q4530", 1870.0, [("WALKFIVE TAB", "1*10", 25, 50, 1250), ("WALKSIX", "1*10", 10, 60, 600)], q_)
l_ = marg("L5641", day, [("WALKFOUR 200 PATCH", "1*2", 3, 0, 178.29, 5, 5), ("WALKFIVE", "1*10", 59, 0, 50, 5, 5), ("WALKFIVE", "1*10", 1, 0, 50, 5, 5)], total=300000)
s_l = scan("L5641", 3000.0, [("WALKFOUR 200 POUCH 1'S", None, 3, 178.29, 534.87), ("WALKFIVE TAB", "1*10", 50, 50, 2500)], l_)
con.execute("DELETE FROM purchase_line WHERE bill_no='L5641' AND item='WALKFOUR 200 PATCH'")
l2 = dict(tl, supplier_norm=D, bill_no="L5641", bill_date=day, month=M, item="WALKFOUR 200 PATCH", packing="1*2", qty=3, free=0, rate_p=17829, discount_pct=5, tax=5, net_amount_p=53353, amount_p=53487,
          direction="PURCHASE", cur=1)
l2.pop("id"); row("purchase_line", l2)
s_n = scan("N8451", 6000.0, [("WALKSIX 15'S", None, 25, 99.0, 2475), ("WALKTHREE SPRAY 1'S", None, 10, 292.57, 2925.7), ("WALKFIVE TAB", "1*10", 12, 50, 600)])
s_o = scan("O6327", 600.0, [("WALKFIVE TAB", "1*10", 12, 50, 600)])
ac.commit(); ac.close()
for sid in (s_n, s_o):
    con.execute("INSERT OR REPLACE INTO purchase_scan_state (asset_bill_id, why, detail, checked_at) VALUES (?,?,?,?)", (sid, "no_bill_yet", "walk", day))
con.execute("INSERT INTO setting (key, value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (PA.REMATCH_SEEN_KEY, PA._scan_fingerprint()))
con.commit()


def quiet(fn, *a, **k):
    with contextlib.redirect_stderr(err):
        return fn(*a, **k)


X = {}
try:
    X = {x["bill"]["bill_no"]: x for x in quiet(P.differences, con, M) if x["bill"]["supplier"] == D}
except Exception as e:                                            # noqa: BLE001
    print("differences: %r" % e)
page = ""
try:
    page = quiet(P.summary_html_s923, con, M, "/finance/purchase", True)
except Exception as e:                                            # noqa: BLE001
    print("page: %r" % e)

ck("W1 Gunina's kind: the free-goods line of the paper is Marg's free -- no difference any more", lambda: "G1207" not in X)
ck("W2 Ess Kay's kind: the reason is named (GST missing)", lambda: "GST missing" in P.chip(X["E2318"]) and any("GST is 0% in Marg" in w for w in P.diff_words(X["E2318"])))
ck("W3 Marg entered at the old pack: flagged", lambda: any("the bill says 15, Marg has 10" in w for w in P.diff_words(X["W3429"])))
ck("W4 a wrong quantity: flagged with both figures", lambda: any("the bill says 25, Marg has 20" in w for w in P.diff_words(X["Q4530"])))
ck("W5 a pack label at the usual price, and two batches with the free ones inside: nothing flagged", lambda: "L5641" not in X and B is not None)
ck("W6 every line beside Marg's, with a check, as on Yuvika's bills", lambda: page.count("items s771 s1436") >= 3 and "WALKONE DT" in page and "25 + 5 free" in page and "GST 0%" in page)
ck("W7 an agreeing line says so", lambda: "Agrees" in page[page.find("items s771 s1436"):])
ck("W8 before Marg: the new pack, the changed price, the old GST; nothing on an ordinary bill",
   lambda: (lambda n: {f["kind"] for f in n[s_n]} == {"pack", "rate"} and s_o not in n)(quiet(P.new_on_scans, con, [s_n, s_o])))
ck("W9 ... on his page as provisional", lambda: "New on scanned bills, before Marg" in page and "15 in a strip, last time 10" in page and "provisional" in page)
ck("W10 ... the bill still reads right or not as before (the note never holds it back)", lambda: [x["why"] for x in quiet(P.provisional, con, M) if x["id"] == s_o] == [[]] and
   [bool(x["new"]) for x in quiet(P.provisional, con, M) if x["id"] == s_n] == [True])


def w11():
    S = quiet(AD.state, con, day, "amir", 2)
    b = next(x for x in S.scans if int(x["id"]) == s_n)
    h = AD._scan_line(b)
    o = AD._scan_line(next(x for x in S.scans if int(x["id"]) == s_o))
    return "NAYA PACK: 15 ki strip (pehle 10 ki thi)" in h and "RATE BADLA" in h and "class=s1436" not in o


ck("W11 Amir sees it beside the bill, before he enters it", w11)


def w12():
    import scan_register as SR                                    # his list made of this one bill: reception's own answer is not what is walked here
    fix = dict(kind="more", supplier=D, bill_no="E2318", date=day, marg_p=325800, paper_p=342000, diff_p=16200, scan=s_e, bill_id=e_, month=M, stamp="", items=[], numbers=[])
    was, SR.s738_fixes = SR.s738_fixes, lambda con, fast=False: [dict(fix)]
    try:
        S = quiet(AD.state, con, day, "amir", 6)
    finally:
        SR.s738_fixes = was
    h = AD._s738_card(S.s738)
    return "GST 5% lagaiye" in h and "chhooti line" not in h and "₹162" in h.replace("&#8377;", "₹")


ck("W12 his correction card names the line's fault, not 'milaiye'", w12)
ck("W13 a card with no reason reads as before", lambda: "Marg mein bill" in AD._s738_card([dict(kind="less", supplier="X", bill_no="1", date=day, marg_p=20000, paper_p=10000, diff_p=-10000, scan=None, bill_id=1,
                                                                                               stamp="", items=[], numbers=[])]) and B is not None)
ck("W14 the WhatsApp of a new bill carries it; an ordinary bill's is as before",
   lambda: "NAYA PACK" in AV.s1257_body(dict(id=1, supplier=D, bill_no="N8451", s1436=quiet(P.new_on_scans, con, [s_n])[s_n])) and "⚠" not in AV.s1257_body(dict(id=2, supplier=D, bill_no="O6327")))
ck("W15 packs read: 10X15, 1*15, 15', 10S, 30'S; a volume is no pack; a label at the old price is no news",
   lambda: [B.pack_n(*x) for x in (("10X15", ""), ("1*15", ""), ("15'", ""), ("10S", ""), (None, "SYSFOL TAB 30'S"), ("30GM", "GEL"), ("1X2ML", ""), ("EACH", ""), (None, "UPRISE D3 6L INJ"))]
   == [15, 15, 15, 10, 30, None, None, None, None] and not [f for f in B.before(B.Past(con), D, dict(name="WALKFOUR 200 PATCH 1'S", rate=178.29), day) if f["kind"] == "pack"])
ck("W16 strengths stay apart", lambda: B.words("PRETOL-4") != B.words("PRETOL-8") and B.words("ONKET DT 15'") == B.words("ONKET DT TAB") and B.words("D.F.O-MR TAB 10X10") == "DFOMR")


def w17():
    n0 = con.total_changes
    quiet(P.new_on_scans, con, [s_n]); quiet(P.why_hi, con, e_); B.Past(con)
    return con.total_changes == n0


ck("W17 it writes nothing", w17)
ck("W18 no fault was swallowed", lambda: B is not None and "S1436" not in err.getvalue())


def w19():
    m = B.merge_free([dict(name="WALKTWO CAP", qty=9, amount=794.7), dict(name="WALKTWO CAP", qty=1, amount=0), dict(name="WALKSIX", qty=0, amount=0)])
    c = B.check(B.Past(con), dict(supplier_norm=D, bill_date=day, bill_no="X"), m[0], dict(name="WALKTWO CAP", packing="1*10", qty=9, paid=9, free=0, rate=88.3, amount=794.7, tax=5.0))
    return len(m) == 2 and m[0]["free_read"] == 1 and c["state"] == "bad" and "Marg has none" in c["en"]


ck("W20 a bill already on Amir's correction list is not given to him twice", lambda: "already on Amir" in P._amir_busy(con, dict(X["E2318"], s738=dict(first_seen=day))) and "E2318" in X and B is not None)
ck("W19 the bill has free goods and Marg has none: flagged", w19)
shutil.rmtree(T, ignore_errors=True)
print("WALK %d/%d" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)
