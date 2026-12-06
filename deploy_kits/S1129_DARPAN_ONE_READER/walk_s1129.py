#!/usr/bin/env python3
"""S1129_DARPAN_ONE_READER walk (S1127's walk + three checks): python walk_s1129.py FIN_DIR OLD_FIN_DIR FINANCE_DB_COPY [--control] -> each check, then 'S1127 walk n/m'
(with --control: 'CONTROL: r/m went red as they must'). Works on COPIES made in a temp folder: the copy is set back to Thu 03-12-2026 13:30,
Darpan's Marg sheet 17 not yet ordered (that day's five orders and their book lines taken out OF THE COPY), and a few made-up book lines laid.
Through a test Flask app with the page's own doors. Never on a live path; nothing outside the temp folder is written."""
import datetime as dt, json, os, shutil, sqlite3, subprocess, sys, tempfile

fin, old, src = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv[4:]
HERE = os.path.dirname(os.path.abspath(__file__))
tmp = tempfile.mkdtemp(prefix="s1129w_")
NOW = dt.datetime(2026, 12, 3, 13, 30)
DAY = "2026-12-03"
PSN = "SHIVAAZ FORMULATIONS"   # a dealer on sheet 17 with a real older order line (o142 l353 CROCAL, 30-11)


def scene(db):
    """The copy as Darpan's tab stood at 13:30 on 03-12 (sheet 17 in, nothing ordered) + made-up book lines."""
    con = sqlite3.connect(db)
    ids = [r[0] for r in con.execute("SELECT id FROM purchase_order WHERE created_at>=?", (DAY + "T13:20",))]   # that day's orders and every later one
    con.execute("DELETE FROM order_sheet_line WHERE first_sheet>17")                                         # a later Marg sheet: out of the copy
    con.execute("UPDATE order_sheet_line SET last_sheet=17 WHERE last_sheet>17")
    con.execute("DELETE FROM order_sheet WHERE id>17")
    q = ",".join("?" * len(ids))
    if ids:
        con.execute("UPDATE order_sheet_line SET state='to_order', order_id=NULL WHERE order_id IN (%s)" % q, ids)
        con.execute("DELETE FROM purchase_order_line WHERE order_id IN (%s)" % q, ids)
        con.execute("DELETE FROM purchase_order WHERE id IN (%s)" % q, ids)
        con.execute("DELETE FROM order_book_line WHERE order_id IN (%s)" % q, ids)
    con.execute("DELETE FROM order_d1053_final WHERE sheet_key='sheet:17' OR day=?", (DAY,))
    con.execute("DELETE FROM order_day_road WHERE day=?", (DAY,))   # a Marg-sheet day only (that day's system road taken out of the copy)
    sn = (PSN, PSN)
    V = "WALK OTHER DEALER S1127"
    con.execute("DELETE FROM order_book_line WHERE line_id=353")
    for lid, s, v, item, day, packs, came, st in (
            (353, sn[0], sn[1], "CROCAL", "2026-11-30", 5, 2, "still_to_come"),
            (990102, sn[0], sn[1], "WALKMED PEND B", DAY, 3, 0, "on_the_way"),
            (990103, sn[0], sn[1], "WALKMED PEND C", "2026-11-30", 2, 0, "came"),
            (990104, V, V, "WALKMED PEND D", "2026-12-01", 4, 0, "on_the_way")):
        con.execute("INSERT INTO order_book_line (line_id, order_id, sn, vendor, item, item_key, day, at, packs, pack_size, came_packs, state, reason) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (lid, 142 if lid == 353 else 99000 + lid % 100, s, v, item, item, day, day + "T12:00:00", packs, 10, came, st, "walk"))
    con.commit()
    con.close()
    return sn


CHILD = r'''
import datetime as dt, json, os, sys
fin, db, mode = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, fin)
os.environ["ORDER_TODAY"] = "2026-12-03"
import sqlite3, flask
import order_sheet as OS
NOW = dt.datetime(2026, 12, 3, 13, 30)
OS.now = lambda: NOW
OS.today = lambda: NOW.date()
import darpan_kal as K
import porders_s454   # the live service imports it: S778's add-ins ride the cards (OS.entries wrapped at import)
app = flask.Flask("w")
ROLE = {"r": "maker"}
def dbg():
    c = sqlite3.connect(db); c.row_factory = sqlite3.Row; return c
def req(*roles):
    return dict(user=("darpan" if ROLE["r"] == "maker" else "manoj"), roles=[ROLE["r"]]), None
K.init(app, dbg, req)
cl = app.test_client()
def setp(v):
    c = dbg(); c.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('book.pages', ?)", (v,)); c.commit(); c.close()
out = {}
def get(u):
    r = cl.get(u); return r.status_code, (r.get_json() or {})
def post(u, b):
    r = cl.post(u, json=b); return r.status_code, (r.get_json() or {})
if mode == "off":
    setp(""); out["off"] = get("/finance/darpan/kal/api/order")
    setp("darpan"); out["on"] = get("/finance/darpan/kal/api/order")
else:
    import importlib
    try:
        import darpan_book as B
    except Exception:
        B = None
    setp("darpan")
    st, j = get("/finance/darpan/kal/api/order"); out["on"] = (st, j)
    bk = j.get("book") or {}
    d0 = (bk.get("dealers") or [{}])[0]
    l0 = (d0.get("lines") or [{}])[0]
    k = dict(sn=d0.get("sn"), src=l0.get("src"), ref=l0.get("ref"), item=l0.get("item"))
    out["qty"] = post("/finance/darpan/kal/api/order/book", dict(k, do="qty", delta=1))
    out["cards_after_qty"] = [[(l["item"], l["qty"]) for l in e["lines"]] for e in OS.entries(dbg())]
    out["find"] = get("/finance/darpan/kal/api/order/book/find?q=TYR")
    hits = (out["find"][1] or {}).get("hits") or []
    on_cards = {l["item"] for e in OS.entries(dbg()) for l in e["lines"]}
    h_dealer = next((h for h in hits if h["sn"] and h["item"] not in on_cards), None)
    out["h_dealer"] = h_dealer
    out["add"] = post("/finance/darpan/kal/api/order/book", dict(do="add", item=h_dealer["item"])) if h_dealer else (0, {})
    out["add_again"] = post("/finance/darpan/kal/api/order/book", dict(do="add", item=h_dealer["item"])) if h_dealer else (0, {})
    out["cards_after_add"] = [(e["sn"], [(l["item"], l["qty"], l["src"]) for l in e["lines"]]) for e in OS.entries(dbg())]
    on_item = l0.get("item")
    out["add_dup"] = post("/finance/darpan/kal/api/order/book", dict(do="add", item=on_item)) if on_item else (0, {})
    c = dbg()
    snap_names = [r[0] for r in c.execute("SELECT item FROM order_sheet_line WHERE 0")]
    out["add_nodealer"] = None
    if B is not None:
        import order_rules as OR
        F = B.Facts(c, NOW.date())
        cand = None
        for h in OR.item_names(c, "GEL", limit=400):
            if not F.dealer(h["item"])[0] and h["item"] not in on_cards:
                cand = h["item"]; break
        F.close()
        if cand:
            r1 = post("/finance/darpan/kal/api/order/book", dict(do="add", item=cand))
            chip = d0.get("sn")
            r2 = post("/finance/darpan/kal/api/order/book", dict(do="add", item=cand, sn=chip))
            out["add_nodealer"] = (cand, r1, r2, [l["item"] for e in OS.entries(dbg()) if e["sn"] == chip for l in e["lines"]])
    l1 = (d0.get("lines") or [{}, {}])[-1]
    k1 = dict(sn=d0.get("sn"), src=l1.get("src"), ref=l1.get("ref"), item=l1.get("item"))
    out["remove"] = post("/finance/darpan/kal/api/order/book", dict(k1, do="remove"))
    out["cards_after_remove"] = [l["item"] for e in OS.entries(dbg()) if e["sn"] == d0.get("sn") for l in e["lines"]]
    dp = next((d for d in bk.get("dealers") or [] if d["sn"] == "SHIVAAZ FORMULATIONS"), {})
    pend = dp.get("pending") or [{}]
    out["oos"] = post("/finance/darpan/kal/api/order/book", dict(do="oos", oid=pend[0].get("oid"), lid=pend[0].get("lid")))
    out["oos_row"] = [tuple(r) for r in dbg().execute("SELECT item, kind, ref FROM order_s778_na WHERE item=?", (pend[0].get("item"),))]
    ROLE["r"] = "checker"
    out["owner_post"] = post("/finance/darpan/kal/api/order/book", dict(k, do="qty", delta=1))
    out["owner_get"] = get("/finance/darpan/kal/api/order")
    ROLE["r"] = "maker"
    out["final"] = post("/finance/darpan/kal/api/order/d1053", dict(do="final"))
    out["final_err"] = out["final"][1] if out["final"][0] != 200 else None
    out["after_final"] = post("/finance/darpan/kal/api/order/book", dict(k, do="qty", delta=1))
    if B is not None:
        real = B.tab
        B.tab = lambda *a, **kw: (_ for _ in ()).throw(RuntimeError("walk fault"))
        out["fault"] = get("/finance/darpan/kal/api/order")
        B.tab = real
    setp(""); out["off_post"] = post("/finance/darpan/kal/api/order/book", dict(k, do="qty", delta=1))
print("JSON:" + json.dumps(out, default=str))
'''


def child(findir, db, mode):
    p = os.path.join(tmp, "child.py")
    with open(p, "w") as f:
        f.write(CHILD)
    env = dict(os.environ, PYTHONHASHSEED="0", PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, "-B", p, findir, db, mode], capture_output=True, text=True, env=env, timeout=170)
    line = next((x for x in r.stdout.splitlines() if x.startswith("JSON:")), None)
    if line is None:
        print(r.stdout[-1500:], r.stderr[-2500:])
        return {}
    return json.loads(line[5:])


res = []


def ok(name, cond, why=""):
    res.append(bool(cond))
    print("%s %s %s" % ("PASS" if cond else "FAIL", name, str(why)[:400]))


def strip_vol(j):
    j = dict(j)
    for k in ("book",):
        j.pop(k, None)
    return json.dumps(j, sort_keys=True)


dbs = {}
for name in ("old", "new_off", "new"):
    dbs[name] = os.path.join(tmp, name + ".db")
    shutil.copy(src, dbs[name])
    sn = scene(dbs[name])
O = child(old, dbs["old"], "off")
N = child(fin, dbs["new_off"], "off")
ok("W01 book.pages empty: the tab's answer byte-equal to the page before this kit (side by side on the 03-12 sheet)",
   O and N and N["off"][0] == 200 and strip_vol(N["off"][1]) == strip_vol(O["off"][1]) and "book" not in N["off"][1],
   (N.get("off") or [0])[0])
ok("W02 'darpan' on: the answer is the old one + `book` only", N and strip_vol(N["on"][1]) == strip_vol(O["on"][1]) and bool((N["on"][1].get("book") or {}).get("on")),
   sorted((N.get("on") or [0, {}])[1].keys()) if N else "")
A = child(fin, dbs["new"], "walk")
j = (A.get("on") or [0, {}])[1]
bk = j.get("book") or {}
d53 = j.get("d1053") or {}
same = [(c["vendor"], [l["item"] for l in c["lines"]], [l["qty"] for l in c["lines"]]) for c in d53.get("cards") or []]
mine = [(d["short"], [l["item"] for l in d["lines"]], [l["qty_text"] for l in d["lines"]]) for d in bk.get("dealers") or []]
ok("W03 the dealers and lines are exactly the cards reception orders from (same order, same quantity words)", same and same == mine, (same[:2], mine[:2]))
ls = [l for d in bk.get("dealers") or [] for l in d["lines"]]
ok("W04 every line carries the stock of record; days / no-sale and the last purchase where the spine knows them",
   ls and all(l["stock"] != "" for l in ls) and any(l["days"] is not None or l["no_sale"] for l in ls) and any(l["last"] for l in ls),
   [(l["item"], l["stock"], l["days"], l["no_sale"], l["coming"], l["last"], l["last_day"]) for l in ls[:4]])
ok("W05 weekday in English, the year in every date", bk.get("day_text") == "Thu 03-12-2026" and all(len(l["last_day"]) in (0, 10) for l in ls), bk.get("day_text"))
d0 = (bk.get("dealers") or [{}])[0]
dps = next((d for d in bk.get("dealers") or [] if d["sn"] == PSN), {})
pn = [(p["item"], p["qty"], p["day"]) for p in dps.get("pending") or []]
ok("W06 rule 3: the dealer's line still open from 30-11 under it, what has not come (5 - 2 = 3 strip); today's and a came line not shown",
   ("CROCAL", "3 strip", "30-11-2026") in pn and not any(x[0] in ("WALKMED PEND B", "WALKMED PEND C") for x in pn), pn)
oth = [(d["vendor"], [p["item"] for p in d["pending"]]) for d in bk.get("others") or []]
ok("W07 a dealer with an open line and no order today: under 'Pending — other dealers'", any("WALKMED PEND D" in x[1] for x in oth), oth[:3])
l0 = (d0.get("lines") or [{}])[0]
qa = A.get("qty") or [0, {}]
after = (A.get("cards_after_qty") or [[]])[0]
ok("W08 + moves the line on the card reception orders from (one step), the answer is the tab again", qa[0] == 200 and after and after[0][0] == l0.get("item")
   and after[0][1] > l0.get("qty", 0) and bool((qa[1].get("book") or {}).get("on")), (l0.get("item"), l0.get("qty"), after[:1], qa[0]))
hd = A.get("h_dealer") or {}
ad, ag = A.get("add") or [0, {}], A.get("add_again") or [0, {}]
on_card = [x for x in A.get("cards_after_add") or [] if x[0] == hd.get("sn")]
ok("W09 + दवा जोड़ो: the hit carries stock and the dealer that last supplied it; one tap puts it on that dealer's card; a second tap refused",
   hd and hd.get("stock") != "" and ad[0] == 200 and on_card and any(l[0] == hd.get("item") and l[2] == "s778" for l in on_card[0][1])
   and ag[0] == 409 and ag[1].get("error") == "already", (hd.get("item"), hd.get("dealer"), ad[0], ag[0]))
dp = A.get("add_dup") or [0, {}]
ok("W10 a medicine already on a card keeps its one line (add refused)", dp[0] == 409 and dp[1].get("error") == "already", dp)
nd = A.get("add_nodealer")
ok("W11 a medicine nobody supplied: 'dealer chuniye', then the tapped dealer's card", nd and nd[1][0] == 409 and nd[1][1].get("error") == "need_dealer"
   and nd[2][0] == 200 and nd[0] in nd[3], nd and (nd[0], nd[1][0], nd[2][0]))
rm = A.get("remove") or [0, {}]
l1 = (d0.get("lines") or [{}])[-1]
ok("W12 ✕ takes the line off the card reception orders from", rm[0] == 200 and l1.get("item") not in (A.get("cards_after_remove") or []), (l1.get("item"), rm[0]))
oo = A.get("oos") or [0, {}]
ok("W13 Out of stock on a pending line: order_flow's own door, one out-of-stock row for the dealer to the doctor", oo[0] == 200 and A.get("oos_row"), (oo, A.get("oos_row")))
op, og = A.get("owner_post") or [0, {}], A.get("owner_get") or [0, {}]
ok("W14 the owner reads the same list (can = false) and his tap is refused", op[0] == 403 and og[0] == 200 and (og[1].get("book") or {}).get("can") is False, (op[0], og[0]))
fi, af = A.get("final") or [0, {}], A.get("after_final") or [0, {}]
ok("W15 one OK (order_d1053's final) locks the list: the tab says OK, a later tap refused",
   fi[0] == 200 and (fi[1].get("book") or {}).get("locked") is True and af[0] == 409 and af[1].get("error") == "locked", (fi[0], fi[1].get("error"), fi[1].get("message"), fi[1].get("pending"), af))
fa = A.get("fault") or [0, {}]
ok("W16 a fault in the book: the tab as before (no `book`, 200)", fa[0] == 200 and "book" not in fa[1] and fa[1].get("d1053"), fa[0])
of = A.get("off_post") or [0, {}]
ok("W17 switched off: the door refuses, nothing written", of[0] == 409 and of[1].get("error") == "off", of)
newh = open(os.path.join(fin, "darpan_kal.html"), encoding="utf-8").read()
oldh = open(os.path.join(old, "darpan_kal.html"), encoding="utf-8").read()
i0, i1 = newh.find("<script>\n/* ---- S1127_DARPAN_TAB_BOOK"), newh.find("/* ---- S1127 end ---- */\n</script>\n")
E27 = "/* ---- S1127 end ---- */\n</script>\n"
j0, j1 = oldh.find("<script>\n/* ---- S1127_DARPAN_TAB_BOOK"), oldh.find(E27)
oldc = oldh[:j0] + oldh[j1 + len(E27):] if j0 > 0 and j1 > j0 else oldh      # S1129: the live page already carries S1127's block
ok("W18 the page: one block before S1102's, the rest byte-equal", i0 > 0 and i1 > i0 and newh[:i0] + newh[i1 + len(E27):] == oldc
   and newh.count("S1127_DARPAN_TAB_BOOK") == 1, (i0, i1))
if shutil.which("node"):
    import re
    js = os.path.join(tmp, "b.js")
    open(js, "w").write(newh[i0 + len("<script>"):i1 + len("/* ---- S1127 end ---- */")])
    r = subprocess.run(["node", "--check", js], capture_output=True, text=True)
    ok("W19 the block parses (node --check)", r.returncode == 0, r.stderr[:300])
sent = [(d["short"], [p["item"] for p in d["lines"]]) for d in bk.get("sent") or []]
ok("W20 today's sent lines come from the book (WALKMED PEND B, ordered today, under its dealer); earlier lines not among them",
   any("WALKMED PEND B" in x[1] for x in sent) and not any("CROCAL" in x[1] for x in sent), sent[:3])
blk = newh[i0:i1]
ok("W21 the book view draws no flow fold and no tracker's sent fold (one reader)", "oflowHtml" not in blk and "d53sent" not in blk and "b29sent" in blk, "")
ok("W22 darpan_book says its version 1.1", "1.1" in open(os.path.join(fin, "darpan_book.py"), encoding="utf-8").read().split("VERSION = ", 1)[-1][:6] if os.path.exists(os.path.join(fin, "darpan_book.py")) else False)
n = sum(res)
if CONTROL:
    print("CONTROL: %d/%d went red as they must" % (len(res) - n, len(res)))
else:
    print("S1129 walk %d/%d" % (n, len(res)))
shutil.rmtree(tmp, ignore_errors=True)
