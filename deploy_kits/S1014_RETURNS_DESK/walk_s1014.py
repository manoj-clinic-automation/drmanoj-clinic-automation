#!/usr/bin/env python3
"""walk_s1014.py -- kit S1014_RETURNS_DESK: the walk on its OWN copy of finance.db.
    python3 -B walk_s1014.py <app dir: the finance folder's files> <finance.db copy> [--from=<FROM app dir>] [--control]
Prints counts, medicine and dealer names only -- no person, no number. Last line: S1014 walk N/N (or FAILED ...).
--control: run on the FROM files -- must go red at A0 (no purchase_return). Never imports from its own folder (F-1756).
Runs without node (the JS checks are skipped where node is absent, said so; the walk decides)."""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") not in (HERE, os.path.abspath("."))]
args = [a for a in sys.argv[1:] if not a.startswith("--")]
CONTROL = "--control" in sys.argv
FROMAPP = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--from=")), "")
APP, DBSRC = args[0], args[1]
TMP = tempfile.mkdtemp(prefix="s1014walk_")
DB = os.path.join(TMP, "finance.db")
shutil.copy2(DBSRC, DB)
os.environ.update(FINANCE_DB=DB, PYTHONDONTWRITEBYTECODE="1", ORDER_PUSH_STUB=os.path.join(TMP, "push.jsonl"))
sys.path.insert(0, os.path.abspath(APP))
RES = []


def ck(name, ok, info=""):
    RES.append((name, bool(ok)))
    print("%s %-4s %s" % ("PASS" if ok else "FAIL", name, info))


def guard(name, fn, info=""):
    try:
        ck(name, fn(), info)
    except Exception as e:                                     # noqa: BLE001
        ck(name, False, "%s -- %r" % (info, e))


def done():
    n, ok = len(RES), sum(1 for _n, o in RES if o)
    shutil.rmtree(TMP, ignore_errors=True)
    print("S1014 walk %d/%d" % (ok, n) if ok == n else "S1014 walk FAILED %d/%d" % (ok, n))
    sys.exit(0)


try:
    import purchase_return as R                               # noqa: E402
    ck("A0", getattr(R, "KIT", "") == "S1014_RETURNS_DESK", "purchase_return carries S1014")
except Exception as e:                                         # noqa: BLE001
    ck("A0", False, "no purchase_return: %r" % (e,))
    done()

con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
for t in ("preturn", "preturn_line", "preturn_audit"):
    con.execute("DROP TABLE IF EXISTS %s" % t)
con.commit()
R.ensure(con)
# ---- A: the medicines, the batches, the dealer from the batch
h = R.items(con, "TYR")
ck("A1", any(x["item"] == "TYRO BR" for x in h["hits"]) and all(x["batches"] for x in h["hits"]), "items('TYR'): %d hits, TYRO BR among them, each with batches" % len(h["hits"]))
ty = next(x for x in h["hits"] if x["item"] == "TYRO BR")
b0 = ty["batches"][0]
ck("A2", b0["sup"] and b0["rate_p"] > 0 and b0["batch"] and b0["supplier"], "TYRO BR batch %s exp %s dealer %s rate %.2f" % (b0["batch"], b0["expiry"], b0["supplier"], b0["rate_p"] / 100))
ck("A3", R.items(con, "T")["hits"] == [] and R.items(con, "")["hits"] == [], "one letter or none: no hits")
ck("A4", R.pack_of("1*10") == 10 and R.pack_of("200ML") == 1 and R.pack_of("10S") == 10 and R.unit_word("1*10", "hi") == "पत्ते"
   and R.unit_word("200ML", "en") == "pcs", "packs and unit words")
ck("A5", R.rupees(106400) == "1,064" and R.rupees(12345600) == "1,23,456" and R.rs2(14800) == "148.00", "rupee words (Indian grouping)")
# ---- B: set aside, one open return per dealer, refusals
r, c = R.act(con, "sender", "darpan", dict(do="add", item="TYRO BR", batch=b0["batch"], sup=b0["sup"], qty=6, reason="expiry"), "hi")
ck("B1", c == 200 and r["rno"] == "R-0001", "Darpan sets 6 aside: %s %s" % (c, r.get("rno")))
row = con.execute("SELECT * FROM preturn_line WHERE id=?", (r["line"],)).fetchone()
ck("B2", row["value_p"] == 6 * b0["rate_p"] and row["src_bill"] == b0["bill_no"] and row["batch"] == b0["batch"], "value = 6 x the batch's rate; the batch's bill kept")
other = next((x for x in R.items(con, "C2C")["hits"] for bb in x["batches"] if bb["sup"] == b0["sup"]), None)
if other:
    ob = next(bb for bb in other["batches"] if bb["sup"] == b0["sup"])
    r2, c2 = R.act(con, "owner", "manoj", dict(do="add", item=other["item"], batch=ob["batch"], sup=ob["sup"], qty=2, reason="broken"))
    ck("B3", c2 == 200 and r2["rno"] == "R-0001", "a second medicine of the same dealer joins R-0001 (%s)" % other["item"])
else:
    print("N/A  B3: no second medicine of that dealer")
pair = next(((x["item"], bb) for x in R.items(con, "PAN")["hits"] for bb in x["batches"] if bb["sup"] != b0["sup"]), (None, None))
it2, d2 = pair
if d2:
    r3, c3 = R.act(con, "sender", "darpan", dict(do="add", item=it2, batch=d2["batch"], sup=d2["sup"], qty=1, reason="slow"))
    ck("B4", c3 == 200 and r3["rno"] == "R-0002", "another dealer: a new return R-0002 (%s, %s)" % (it2, d2["supplier"]))
for nm, b, code in (("B5", dict(do="add", item="TYRO BR", batch=b0["batch"], sup=b0["sup"], qty=0, reason="expiry"), 400),
                    ("B6", dict(do="add", item="TYRO BR", batch=b0["batch"], sup=b0["sup"], qty=3, reason="nope"), 400),
                    ("B7", dict(do="add", item="TYRO BR", batch="NOSUCH", sup=b0["sup"], qty=3, reason="expiry"), 400),
                    ("B8", dict(do="add", item="TYRO BR", batch=b0["batch"], sup="SOMEONE ELSE", qty=3, reason="expiry"), 400),
                    ("B9", dict(do="add", item="TYRO BR", batch=b0["batch"], sup=b0["sup"], qty=501, reason="expiry"), 400)):
    rr, cc = R.act(con, "sender", "darpan", b, "hi")
    ck(nm, cc == code and not rr.get("ok") and rr.get("message"), "refused %s: %s" % (cc, rr.get("error")))
rr, cc = R.act(con, "viewer", "bhati", dict(do="add", item="TYRO BR", batch=b0["batch"], sup=b0["sup"], qty=1, reason="expiry"))
ck("B10", cc == 403, "a viewer cannot set aside (%s)" % cc)
rr, cc = R.act(con, "sender", "darpan", dict(do="withdraw", rno="R-0001"))
ck("B11", cc == 403 and rr["error"] == "owner_only", "Darpan cannot withdraw a whole return")
n_lines = con.execute("SELECT COUNT(*) FROM preturn_line").fetchone()[0]
ck("B12", n_lines == 1 + (1 if other else 0) + (1 if d2 else 0), "no line written by a refusal (%d lines)" % n_lines)
# ---- C: the state, Hindi and English
s = R.state(con, "sender", "hi")
o1 = next(o for o in s["open"] if o["rno"] == "R-0001")
ck("C1", s["on"] and len(s["open"]) == (2 if d2 else 1) and s["counts"]["set_aside"] == len(s["open"]) and s["counts"]["slip"] == 0, "state: %d open, none printed" % len(s["open"]))
ck("C2", o1["lines"][0]["unit"] == "पत्ते" and o1["lines"][0]["reason_label"] == "एक्सपायरी पास" and o1["lines"][0]["by"] == "दर्पण", "Hindi words on Darpan's tab")
e = R.state(con, "owner", "en")
ck("C3", next(o for o in e["open"] if o["rno"] == "R-0001")["lines"][0]["reason_label"] == "Near expiry" and len(e["reasons"]) == 5, "English words on his page")
# ---- D: the slip (A5); only a print stamps it
hv = R.slip_html(con, "R-0001", "reception")
ck("D0", con.execute("SELECT slip_at, prints FROM preturn WHERE rno='R-0001'").fetchone()[1] == 0, "opening the slip to look stamps nothing")
hs = R.slip_html(con, "R-0001", "reception", auto_print=True)
ck("D1", hs and "size:A5 portrait" in hs and "GOODS RETURN SLIP" in hs and "R-0001" in hs and "TYRO BR" in hs and b0["batch"] in hs, "the slip: A5, its number, the medicine, the batch")
ck("D2", ("%.2f" % ((6 * b0["rate_p"] + (2 * ob["rate_p"] if other else 0)) / 100)) in hs, "the slip's total at the purchase rate")
pr = con.execute("SELECT slip_at, prints, slip_by FROM preturn WHERE rno='R-0001'").fetchone()
ck("D3", pr["slip_at"] and pr["prints"] == 1 and pr["slip_by"] == "reception", "the print stamped the first print")
R.slip_html(con, "R-0001", "darpan", auto_print=True)
pr2 = con.execute("SELECT slip_at, prints, slip_by FROM preturn WHERE rno='R-0001'").fetchone()
ck("D4", pr2["prints"] == 2 and pr2["slip_at"] == pr["slip_at"] and pr2["slip_by"] == "reception", "a reprint counts, the first print stays")
ck("D5", "window.print()" in R.slip_html(con, "R-0001", "x", auto_print=True) and R.slip_html(con, "R-0999") is None, "?print=1 opens the dialog; no such slip -> None")
ck("D6", not re.search(r"\b[6-9]\d{9}\b", hs) and "Rampur Garden" in hs and "history.back()" in hs, "no phone number on the slip; a Back button")
# ---- E: a printed slip is a paper -- it takes no new line and gives none up; the owner withdraws it whole
lid = next(o for o in R.state(con)["open"] if o["rno"] == "R-0001")["lines"][0]["id"]
rr, cc = R.act(con, "sender", "darpan", dict(do="remove", line=lid), "hi")
ck("E1", cc == 409 and rr["error"] == "printed" and con.execute("SELECT removed_at FROM preturn_line WHERE id=?", (lid,)).fetchone()[0] is None, "a line of a printed slip cannot be taken off (409)")
r5, c5 = R.act(con, "sender", "darpan", dict(do="add", item="TYRO BR", batch=b0["batch"], sup=b0["sup"], qty=2, reason="excess"))
rn5 = r5.get("rno")
ck("E2", c5 == 200 and rn5 not in ("R-0001", "R-0002") and con.execute("SELECT COUNT(*) FROM preturn_line l JOIN preturn p ON p.id=l.rid WHERE p.rno='R-0001' AND l.removed_at IS NULL").fetchone()[0] == (2 if other else 1),
   "after the print a new line opens a new return (%s); R-0001 unchanged" % rn5)
l5 = r5["line"]
rr, cc = R.act(con, "sender", "darpan", dict(do="remove", line=l5))
ck("E3", cc == 200 and con.execute("SELECT status FROM preturn WHERE rno=?", (rn5,)).fetchone()[0] == "withdrawn", "an unprinted return's last line off: withdrawn")
rr, cc = R.act(con, "sender", "darpan", dict(do="remove", line=l5))
ck("E4", cc == 409, "the same line again: 409")
rr, cc = R.act(con, "owner", "manoj", dict(do="withdraw", rno="R-0001"))
np0 = con.execute("SELECT prints FROM preturn WHERE rno='R-0001'").fetchone()[0]
ck("E5", cc == 200 and "WITHDRAWN" in R.slip_html(con, "R-0001", "x", auto_print=True) and con.execute("SELECT prints FROM preturn WHERE rno='R-0001'").fetchone()[0] == np0,
   "the owner withdraws the printed R-0001; its slip says so and is not stamped")
if d2:
    rr, cc = R.act(con, "owner", "manoj", dict(do="withdraw", rno="R-0002"))
    ck("E6", cc == 200 and con.execute("SELECT status FROM preturn WHERE rno='R-0002'").fetchone()[0] == "withdrawn", "the owner withdraws R-0002")
s2 = R.state(con, "owner", "en")
ck("E7", s2["open"] == [] and len(s2["past"]) == (3 if d2 else 2), "nothing open; withdrawn listed (%d)" % len(s2["past"]))
try:
    con.execute("INSERT INTO preturn (sup, status, created_at) VALUES ('X','open','t')")
    con.execute("INSERT INTO preturn (sup, status, created_at) VALUES ('X','open','t')")
    ok7 = False
except sqlite3.IntegrityError:
    ok7 = True
con.rollback()
ck("E8", ok7, "the database refuses a second unprinted open return for one dealer")
aud = [x[0] for x in con.execute("SELECT action FROM preturn_audit")]
ck("E9", aud.count("add") >= 3 and "print" in aud and "remove" in aud and "withdraw" in aud, "every change audited (%d rows)" % len(aud))
rf0 = con.row_factory
con.row_factory = None
R.state(con)
ck("E10", con.row_factory is None, "the caller's row_factory is put back")
con.row_factory = rf0
# ---- F: the switch
con.execute("UPDATE setting SET value='0' WHERE key='preturn.on'")
con.commit()
ck("F1", R.state(con)["on"] is False and R.act(con, "owner", "manoj", dict(do="add"))[1] == 409, "preturn.on = 0: nothing drawn, the door 409")
ck("F2", R.reception_html(con) == "", "switched off: reception's fold not drawn")
con.execute("UPDATE setting SET value='1' WHERE key='preturn.on'")
con.commit()
# ---- G: the doors through Flask (a stand-in auth: owner / sender / viewer)
from flask import Flask                                        # noqa: E402
KIND = {"k": "owner", "u": "manoj"}


def fake_auth():
    c = sqlite3.connect(DB)
    return dict(user=KIND["u"]), c, KIND["k"], None


app = Flask("w1014")
app.config["TESTING"] = True
R.init(app, fake_auth)
cl = app.test_client()
g = cl.get(R.P)
ck("G1", g.status_code == 200 and g.get_json()["on"], "GET state 200 (owner)")
KIND.update(k="sender", u="darpan")
g = cl.post(R.P + "/act?lang=hi", json=dict(do="add", item="TYRO BR", batch=b0["batch"], sup=b0["sup"], qty=1, reason="wrong"))
ck("G2", g.status_code == 200 and g.get_json()["ok"], "POST add 200 (Darpan)")
rno = g.get_json()["rno"]
g = cl.get(R.SLIP + "/%s/slip?print=1" % rno)
ck("G3", g.status_code == 200 and b"GOODS RETURN SLIP" in g.data and g.headers.get("Cache-Control") == "no-store", "GET slip 200, not cached")
ck("G4", cl.get(R.SLIP + "/R-12/slip").status_code == 404 and cl.get(R.SLIP + "/x/slip").status_code == 404, "a wrong slip number: 404")
ck("G5", cl.get(R.P + "/items?q=TYR").get_json()["hits"] and cl.get(R.P + "/healthz").get_json()["kit"] == "S1014_RETURNS_DESK", "items + healthz")
sqlite3.connect(DB).execute("UPDATE setting SET value='0' WHERE key='preturn.on'").connection.commit()
ck("G7", cl.get(R.P + "/items?q=TYR").status_code == 409 and cl.get(R.SLIP + "/%s/slip" % rno).status_code == 409, "switched off: the items and slip doors 409 too")
c9 = sqlite3.connect(DB); c9.execute("UPDATE setting SET value='1' WHERE key='preturn.on'"); c9.commit(); c9.close()
KIND.update(k="viewer", u="bhati")
ck("G6", cl.get(R.P).status_code == 403 and cl.get(R.SLIP + "/%s/slip" % rno).status_code == 403 and cl.post(R.P + "/act", json={}).status_code == 403, "a viewer: 403 on every door")
KIND.update(k="owner", u="manoj")
# ---- H: order_flow's block -- his section on the page and reception's fold on the order screen
import order_flow as F                                        # noqa: E402
ck("H0", hasattr(F, "_init_before_s1014"), "order_flow carries the S1014 block")
app2 = Flask("w1014b")
app2.config["TESTING"] = True
REC = '<!doctype html><html lang="hi"><body><div class="wrap"><div class="bar">x</div><div id="msg"></div>REC-BODY</div></body></html>'


@app2.route("/finance/porders/s454/order")
def fake_rec_order():
    return REC, 200, {"Content-Type": "text/html; charset=utf-8"}


F.init(app2, fake_auth)
cl2 = app2.test_client()
fp = cl2.get("/finance/porders/flow")
body = fp.data.decode("utf-8", "replace")
ck("H1", fp.status_code == 200 and body.count('id="s1014"') == 1 and body.count('id="s1005"') == 1 and body.index('id="s1005"') < body.index('id="s1014"'),
   "his page: the Returns section once, under the system order (%s)" % fp.status_code)
fr = cl2.get("/finance/porders/flow?rec=1").data.decode("utf-8", "replace")
ck("H2", 's1014' not in fr, "?rec=1 untouched")
rp = cl2.get("/finance/porders/s454/order").data.decode("utf-8", "replace")
ck("H3", rp.count("s1014rec") == 1 and rp.index("REC-BODY") < rp.index("s1014rec") < rp.index("</body>") and "Parchi print (A5)" in rp and "?print=1" in rp,
   "reception's order screen: the fold once, at its foot, with the A5 print")
KIND.update(k="viewer", u="bhati")
ck("H4", "s1014rec" not in cl2.get("/finance/porders/s454/order").data.decode("utf-8", "replace"), "a viewer's order screen: no fold")
KIND.update(k="owner", u="manoj")
for x in R.state(con)["open"]:
    R.act(con, "owner", "manoj", dict(do="withdraw", rno=x["rno"]))
ck("H5", cl2.get("/finance/porders/s454/order").data.decode("utf-8", "replace") == REC, "nothing open: reception's screen byte-identical")
# ---- I: the bytes -- the TO files are the FROM files plus the blocks only
if FROMAPP:
    for nm, f, mark in (("I1", "order_flow.py", "\n\n# ---- S1014_RETURNS_DESK"), ("I2", "darpan_kal.html", "<script>\n/* ---- S1014_RETURNS_DESK")):
        a = open(os.path.join(FROMAPP, f), encoding="utf-8").read()
        t = open(os.path.join(APP, f), encoding="utf-8").read()
        i = t.find(mark)
        if f.endswith(".html"):
            j = t.find("</script>\n", i) + len("</script>\n")
            ck(nm, i > 0 and t[:i] + t[j:] == a, "%s = FROM + the block only" % f)
        else:
            ck(nm, i > 0 and t[:i] == a, "%s = FROM + the block only" % f)
else:
    print("N/A  I1 I2: no --from given")
# ---- J: the JS parses (node), the owner block and Darpan's block
node = shutil.which("node")
if node:
    for nm, src in (("J1", R.OWNER_HTML), ("J2", open(os.path.join(APP, "darpan_kal.html"), encoding="utf-8").read())):
        js = "\n".join(re.findall(r"<script>(.*?)</script>", src, re.S))
        p = os.path.join(TMP, nm + ".js")
        open(p, "w", encoding="utf-8").write(js)
        res = subprocess.run([node, "--check", p], capture_output=True, text=True)
        ck(nm, res.returncode == 0, "the %s script parses%s" % ("owner" if nm == "J1" else "Darpan page", "" if res.returncode == 0 else ": " + res.stderr[:160]))
else:
    print("N/A  J1 J2: node absent here -- skipped, the walk decides on the rest")
con.close()
done()
