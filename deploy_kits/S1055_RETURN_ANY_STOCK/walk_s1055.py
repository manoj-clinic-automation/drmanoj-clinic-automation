#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1055.py -- S1055_RETURN_ANY_STOCK on a COPY of the finance database (made-up return lines only).
    python3 -B walk_s1055.py <finance folder with the files to test> <finance.db copy> [--control] [--from <finance folder at FROM>]"""
import datetime as dt, json, os, re, shutil, sqlite3, subprocess, sys, tempfile

A = sys.argv[1:]
FIN, DBC = os.path.abspath(A[0]), os.path.abspath(A[1])
CONTROL = "--control" in A
FROM = A[A.index("--from") + 1] if "--from" in A else None
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, FIN)
TMP = tempfile.mkdtemp(prefix="s1055w_")
DB = os.path.join(TMP, "w.db")
shutil.copy(DBC, DB)
os.environ["FINANCE_DB"] = DB
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:300]) if (d and not ok) else ""))


def _try(f, d=None):
    try:
        return f()
    except Exception:                                                # noqa: BLE001
        return d


if "--slip" in A:                                                    # the same-check's other half: a priced slip as these files draw it
    import purchase_return as PR
    con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
    h = PR.slip_html(con, A[A.index("--slip") + 1])
    print(json.dumps(re.sub(r"\d\d-\d\d-\d{4} \d\d:\d\d", "", h or "")))
    sys.exit(0)

import purchase_return as PR, expiry_watch as E                      # noqa: E401,E402
con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
PR.ensure(con); PR.ensure_s1017(con)
con.execute("DELETE FROM preturn_line"); con.execute("DELETE FROM preturn"); con.commit()
DAY = (A[A.index("--day") + 1] if "--day" in A else dt.date.today().isoformat())
TODAY = dt.date.fromisoformat(DAY)
run_, sec = E.newest(con)
sec = E.now_view(sec, TODAY)
B = lambda s: re.sub(r"[^A-Z0-9]", "", str(s or "").upper())   # noqa: E731
SH = NB = None                                                       # a near row whose batch is on no bill; an item with no bill at all
for x in sec.get("near", []) + sec.get("dump", []):
    bt = PR.batches(con, x["item"])
    if bt and x.get("batch") and not any(B(b["batch"]) == B(x["batch"]) for b in bt) and SH is None:
        SH = (x, bt[0])
    if not bt and NB is None:
        NB = x
DL = _try(lambda: PR.dealers(con), []) or []
ck("A0 the copy holds both cases (a shelf batch on no bill; an item with no bill) and the dealer list", lambda: SH and NB and len(DL) >= 5,
   lambda: (bool(SH), bool(NB), len(DL)))


def line(rno):
    r = con.execute("SELECT l.* FROM preturn_line l JOIN preturn p ON p.id=l.rid WHERE p.rno=? ORDER BY l.id DESC", (rno,)).fetchone()
    return dict(r) if r else {}


# ---- shelf batch
x, bt = SH
b1, c1 = _try(lambda: PR.act(con, "owner", "manoj", dict(do="add", item=x["item"], qty=2, reason="expiry", sup=bt["sup"], bill_batch=bt["batch"],
                                                         shelf_batch=x["batch"], shelf_expiry="09/27")), ({}, 0))
l1 = line(b1.get("rno"))
ck("S1 a shelf batch on no bill: the line carries the shelf's batch and expiry; the dealer, rate and bill reference from that dealer's bill",
   lambda: c1 == 200 and l1.get("batch") == x["batch"].upper() and l1.get("expiry") == "09/27" and l1.get("rate_p") == bt["rate_p"]
   and l1.get("value_p") == bt["rate_p"] * 2 and l1.get("src_bill") == bt["bill_no"], lambda: (b1, c1, l1))
b2, c2 = _try(lambda: PR.act(con, "owner", "manoj", dict(do="add", item=x["item"], qty=1, reason="expiry", sup=bt["sup"], bill_batch="NOSUCH",
                                                         shelf_batch=x["batch"])), ({}, 0))
ck("S2 ... a bill batch that is not that dealer's bill is refused", lambda: c2 == 400 and b2.get("error") == "no_batch", lambda: (b2, c2))
# ---- no bill
d0 = DL[0] if DL else dict(sup="NONE", supplier="NONE")
b3, c3 = _try(lambda: PR.act(con, "owner", "manoj", dict(do="add", item=NB["item"], qty=3, reason="slow", sup=d0["sup"], nobill=True,
                                                         shelf_batch=NB.get("batch") or "", shelf_expiry="", packing="1*10")), ({}, 0))
l3 = line(b3.get("rno"))
ck("N1 no bill: the dealer he picked, no rate and no value (empty), packing as given",
   lambda: c3 == 200 and l3.get("rate_p") is None and l3.get("value_p") is None and l3.get("packing") == "1*10" and l3.get("unit") == "strips"
   and con.execute("SELECT supplier FROM preturn WHERE rno=?", (b3.get("rno"),)).fetchone()[0] == d0["supplier"], lambda: (b3, c3, l3))
b4, c4 = _try(lambda: PR.act(con, "owner", "manoj", dict(do="add", item=NB["item"], qty=1, reason="slow", sup="NO SUCH DEALER", nobill=True)), ({}, 0))
ck("N2 ... a dealer not on any bill is refused", lambda: c4 == 400 and b4.get("error") == "no_dealer", lambda: (b4, c4))
b5, c5 = _try(lambda: PR.act(con, "sender", "darpan", dict(do="add", item=NB["item"], qty=0, reason="slow", sup=d0["sup"], nobill=True)), ({}, 0))
ck("N3 ... the quantity rule as before (0 refused)", lambda: c5 == 400 and b5.get("error") == "bad_qty", lambda: (b5, c5))
b6, c6 = _try(lambda: PR.act(con, "viewer", "x", dict(do="add", item=NB["item"], qty=1, reason="slow", sup=d0["sup"], nobill=True)), ({}, 0))
ck("N4 ... a viewer is refused", lambda: c6 == 403, lambda: (b6, c6))
# ---- the plain add, unchanged
bp = bt
b7, c7 = PR.act(con, "owner", "manoj", dict(do="add", item=x["item"], qty=1, reason="expiry", sup=bp["sup"], batch=bp["batch"]))
l7 = line(b7.get("rno"))
ck("P1 the plain add (a bill batch) exactly as before", lambda: c7 == 200 and l7.get("batch") == bp["batch"] and l7.get("rate_p") == bp["rate_p"],
   lambda: (b7, c7, l7))
# ---- the lists and the slip
st = PR.state(con, "owner", "en")
r3 = next((o for o in st.get("open") or [] if o["rno"] == b3.get("rno")), {})
ck("L1 a line with no rate reads a dash (rate and value) and its return's value a dash",
   lambda: r3.get("value") == "—" and all(l["rate"] == "—" and l["value"] == "—" for l in r3.get("lines") or []), lambda: r3)
r1 = next((o for o in st.get("open") or [] if o["rno"] == b1.get("rno")), {})
ck("L2 a priced return's value as before", lambda: r1.get("value") not in ("—", "") and "—" not in r1.get("value"), lambda: r1)
s3 = _try(lambda: PR.slip_html(con, b3.get("rno")), "") or ""
ck("L3 the slip of a no-bill return: the dash in rate and value, the total a dash",
   lambda: "<td class=n>—</td><td class=n>—</td>" in s3 and "Total at purchase rate</td><td class=n style='font-weight:bold'>—</td>" in s3
   and "0.00" not in s3.split("Total at purchase rate")[1][:80], lambda: s3[s3.find("<table>"):s3.find("</table>")][:600])
bm, cm = _try(lambda: PR.act(con, "owner", "manoj", dict(do="add", item=NB["item"], qty=1, reason="slow", sup=bp["sup"], nobill=True)), ({}, 0))
sm = _try(lambda: PR.slip_html(con, bm.get("rno")), "") or ""
ck("L4 a slip with priced and unpriced lines: 'lines with a rate' total + a dash",
   lambda: bm.get("rno") == b1["rno"] and "Total at purchase rate (lines with a rate)</td><td class=n style='font-weight:bold'>" in sm and " + —</td>" in sm,
   lambda: (bm, sm[sm.find("Total"):sm.find("Total") + 160]))
bx = PR.box_lines(con)
ck("L5 the return box holds the no-bill line (Stock check and the order list read it)", lambda: any(l["item"] == NB["item"] and l["qty"] == 3 for l in bx),
   lambda: bx)
# ---- the Expiry watch page
h = E.owner_page(con, today=TODAY)
m = re.search(r'<script type="application/json" id="s1053d">(.*?)</script>', h)
d = json.loads(m.group(1)) if m else {}
nx = next((o for o in d.get("near") or [] if o.get("item") == SH[0]["item"]), {}) if SH[0] in sec.get("near", []) else (d.get("near") or [{}])[0]
ck("E1 the page's data: the dealers, each near row's expiry (mm/yy) and packing",
   lambda: len(d.get("dealers") or []) == len(DL) and all("expiry" in o and "packing" in o for o in d.get("near") or [])
   and all(re.fullmatch(r"\d\d/\d\d", o["expiry"]) for o in d.get("near") or []) and h.count("fill(flt.value)") == 1, lambda: (len(d.get("dealers") or []), nx))
open(os.path.join(TMP, "page.html"), "w").write(h)
JS = os.path.join(_me, "js_s1055.js")
NODEP = os.environ.get("S1053_NODE_PATH", "")
if NODEP and os.path.exists(JS) and m:
    r = subprocess.run(["node", JS, os.path.join(TMP, "page.html")], env=dict(os.environ, NODE_PATH=NODEP), capture_output=True, text=True, timeout=120)
    lines = [l for l in r.stdout.splitlines() if l.startswith(("GREEN", "RED"))]
    for l in lines:
        RES[l.split()[1]] = l.startswith("GREEN")
        print(l)
    if not lines:
        RES["J0"] = False
        print("RED   J0 the page script walk did not run -- " + (r.stderr or r.stdout)[-300:])
# ---- the same-check: a priced slip byte-equal to the FROM files' own
if FROM:
    con.execute("DELETE FROM preturn_line"); con.execute("DELETE FROM preturn"); con.commit()
    bq, cq = PR.act(con, "owner", "manoj", dict(do="add", item=x["item"], qty=2, reason="expiry", sup=bp["sup"], batch=bp["batch"]))
    shutil.copy(DB, os.path.join(TMP, "same.db"))
    def slip(fin):
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), fin, os.path.join(TMP, "same.db"), "--slip", bq["rno"]],
                           capture_output=True, text=True, timeout=300, cwd=TMP)
        return json.loads(r.stdout.strip().splitlines()[-1])
    ck("Z1 a priced slip is the FROM files' slip byte for byte", lambda: slip(FROM) == slip(FIN) and len(slip(FIN)) > 1000)
shutil.rmtree(TMP, ignore_errors=True)
red = [k for k, v in RES.items() if not v]
if CONTROL:
    must = [k for k in RES if k not in ("A0", "S2", "N3", "N4", "P1", "L2", "Z1")]
    stayed = [k for k in must if RES[k]]
    print("CONTROL: %d of %d went red as they must%s" % (len(must) - len(stayed), len(must), (" -- STAYED GREEN: " + ", ".join(stayed)) if stayed else ""))
    sys.exit(0 if not stayed else 1)
print("S1055 walk %d/%d%s" % (len(RES) - len(red), len(RES), (" -- RED: " + ", ".join(red)) if red else ""))
sys.exit(0 if not red else 1)
