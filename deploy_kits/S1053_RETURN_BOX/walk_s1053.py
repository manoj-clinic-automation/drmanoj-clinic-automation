#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1053.py -- S1053_RETURN_BOX on a COPY of the finance database (made-up return lines only; nothing leaves the copy).
    python3 -B walk_s1053.py <finance folder with the files to test> <finance.db copy> [--control] [--from <finance folder at FROM>]
--control: run on the FROM files; every S1053 check must go red (the walk prints CONTROL ...). --from: the same-checks compare the page
and the desk with an empty return box against the FROM files' own (byte-equal, the timestamps aside)."""
import datetime as dt, json, os, re, shutil, sqlite3, subprocess, sys, tempfile

A = sys.argv[1:]
FIN, DBC = os.path.abspath(A[0]), os.path.abspath(A[1])
CONTROL = "--control" in A
FROM = A[A.index("--from") + 1] if "--from" in A else None
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, FIN)
TMP = tempfile.mkdtemp(prefix="s1053w_")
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


if "--dump" in A:                                                    # the same-check's other half: page + desk with an empty box
    import expiry_watch as E, stock_check as S                       # noqa: E401
    con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
    h = E.owner_page(con)
    v = S.desk(con, A[A.index("--day") + 1] if "--day" in A else dt.date.today().isoformat())
    v.pop("at", None)
    print(json.dumps(dict(page=re.sub(r"\d\d:\d\d(:\d\d)?", "", h), desk=json.loads(json.dumps(v, default=str))), sort_keys=True))
    sys.exit(0)

import purchase_return as PR, stock_check as S, expiry_watch as E, order_rules as OR   # noqa: E401,E402
con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
PR.ensure(con); PR.ensure_s1017(con); con.commit()
T0 = "2026-11-25T09:00:00"
DAY = (A[A.index("--day") + 1] if "--day" in A else dt.date.today().isoformat())
TODAY = dt.date.fromisoformat(DAY)


def put(item, packing, qty, at=T0, status="open", sup="WALKSUP", supplier="WALK DEALER", marg_ref=None, removed=False, batch="WB1"):
    cur = con.execute("INSERT INTO preturn (sup, supplier, status, created_by, created_at, marg_ref) VALUES (?,?,?,?,?,?)",
                      (sup + str(con.execute("SELECT COUNT(*) FROM preturn").fetchone()[0]), supplier, status, "walk", at, marg_ref))
    rid = cur.lastrowid
    con.execute("UPDATE preturn SET rno=? WHERE id=?", ("R-%04d" % (9000 + rid), rid))
    con.execute("INSERT INTO preturn_line (rid, item, packing, batch, expiry, qty, unit, rate_p, value_p, reason, by, at, removed_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (rid, item, packing, batch, "1/27", qty, "strips", 100, 100 * qty, "expiry", "walk", at,
                                                        T0 if removed else None))
    con.commit()
    return rid


def clear():
    con.execute("DELETE FROM preturn_line"); con.execute("DELETE FROM preturn"); con.commit()


# ---- B · the return box
clear()
ck("B1 an empty box reads []", lambda: PR.box_lines(con) == [])
put("WALKMED A", "1*10", 3)
put("WALKMED A", "1*10", 1, status="picked")
put("WALKMED A", "1*10", 5, marg_ref="PR-1")
put("WALKMED A", "1*10", 7, status="withdrawn")
put("WALKMED A", "1*10", 9, status="closed")
put("WALKMED A", "1*10", 11, removed=True)
def _try(f, d=None):
    try:
        return f()
    except Exception:                                               # noqa: BLE001 -- the control: the FROM files lack it
        return d


bl = _try(lambda: PR.box_lines(con), [])
ck("B2 the box = open + picked lines not in Marg (a Marg return, withdrawn, closed and removed lines out)",
   lambda: sorted(x["qty"] for x in bl) == [1, 3], lambda: bl)
ck("B3 units = strips x the record's pack (else the line's packing)",
   lambda: PR.box_units(bl[0], 15) == 45 and PR.box_units(bl[0]) == 30 and PR.box_units(dict(qty=2, packing="200ML")) == 2)
con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('preturn.box','0')"); con.commit()
ck("B4 preturn.box = 0: the box reads empty", lambda: PR.box_lines(con) == [])
con.execute("DELETE FROM setting WHERE key='preturn.box'"); con.commit()

# ---- S · Stock check (on the copy's own rows: the first two short rows with a count moment, whatever the day holds)
clear()
v0 = S.desk(con, DAY)
cand = [r for r in (v0.get("box1") or []) + (v0.get("allow") or []) if int(r.get("short") or 0) > 0 and r.get("pat")]
ck("S0 the copy's desk builds (short rows to walk on: %d)" % len(cand), lambda: v0.get("ok") is True, lambda: v0.get("reason"))
if cand:
    X = cand[0]
    pkx = int(X.get("pack") or 1) or 1
    patx = str(X["pat"]).replace(" ", "T")[:19]
    put(X["item"], "1*%d" % pkx, -(-int(X["short"]) // pkx), at=(dt.datetime.fromisoformat(patx) - dt.timedelta(hours=1)).isoformat())
    Y = cand[1] if len(cand) > 1 and cand[1]["item"] != X["item"] else None
    if Y:
        pky = int(Y.get("pack") or 1) or 1
        put(Y["item"], "1*%d" % pky, 1, at=(dt.datetime.fromisoformat(str(Y["pat"]).replace(" ", "T")[:19]) + dt.timedelta(minutes=5)).isoformat())
    v1 = S.desk(con, DAY)
    rows1 = {r["item"]: r for r in (v1.get("box1") or []) + (v1.get("allow") or [])}
    x1 = rows1.get(X["item"]) or {}
    ck("S1 %s: a short all in the box (set aside before its count) -- no Write off, no Pursue, a green tag, the path names the return" % X["item"],
       lambda: x1.get("acts") == [] and x1.get("wo_ok") in (None, False) and x1["tags"][0][0] == "grn" and "not a loss" in x1["tags"][0][1]
       and any("R-9" in p[1] and "Not a loss" in p[1] for p in x1["path"]) and X["item"] not in (v1.get("allow_items") or []), lambda: x1)
    if Y:
        y1 = rows1.get(Y["item"]) or {}
        ck("S2 %s: a line set aside AFTER its count explains nothing" % Y["item"],
           lambda: y1.get("short") == Y["short"] and y1.get("acts") == Y.get("acts") and not y1.get("s1053"), lambda: y1)
    bands = [r for r in (v1.get("band2") or []) + (v1.get("earlier") or []) + (v1.get("week") or []) if r.get("item") == X["item"]]
    ck("S3 the rows S975 draws for it carry no Write off", lambda: all(not (r.get("acts") or []) for r in bands), lambda: bands)
else:
    print("NOTE  S1-S3 not walked: this copy holds no short row with a count moment (S4-S6 walk the same function on made-up rows)")
# box 1 -- the same function on made-up rows (the copy holds none): all / part / after the count / totals
fake = dict(ok=True, totals=dict(short=3), allow=[], box1=[
    dict(item="WALKMED A", short=30, pack=10, pat="2026-11-28T10:00:00", acts=["wo", "pu"], tags=[["red", "x"]], path=[["ok", "count"]]),
    dict(item="WALKMED B", short=30, pack=10, pat="2026-11-28T10:00:00", acts=["wo", "pu"], tags=[], path=[]),
    dict(item="WALKMED C", short=30, pack=10, pat="2026-11-20T10:00:00", acts=["wo", "pu"], tags=[], path=[])])
clear()
put("WALKMED A", "1*10", 3); put("WALKMED B", "1*10", 1); put("WALKMED C", "1*10", 3)
nfull = S._s1053_apply(con, fake) if hasattr(S, "_s1053_apply") else None
fa, fb, fc = fake["box1"]
ck("S4 box 1 all in the box: no Write off, no Pursue, the red tag gone; the header count less one",
   lambda: nfull == 1 and fa["acts"] == [] and fa["tags"][0][0] == "grn" and not any(t[0] == "red" for t in fa["tags"]) and fake["totals"]["short"] == 2,
   lambda: (nfull, fa, fake["totals"]))
ck("S5 box 1 part in the box: the short is the rest (the Write off writes only that), the box named",
   lambda: fb["short"] == 20 and fb["short_t"] == "2:0" and fb["acts"] == ["wo", "pu"] and fb["tags"][0] == ["grn", "1:0 in the return box"]
   and any("still short" in p[1] for p in fb["path"]), lambda: fb)
ck("S6 box 1 set aside after the count: untouched", lambda: fc["short"] == 30 and fc["acts"] == ["wo", "pu"] and not fc.get("s1053"), lambda: fc)

# ---- O · the order list (the wrappers on made-up snapshots; the engine's own spine is not in the copy)
clear()
rec = con.execute("SELECT item, pack, base_at FROM stock_of_record WHERE base_at IS NOT NULL AND pack>1 AND item IN (SELECT item FROM stock_of_record) LIMIT 1").fetchone()
IT, PK, BASE = rec[0], int(rec[1]), str(rec[2]).replace(" ", "T")[:19]


class PA:
    @staticmethod
    def norm(s):
        return re.sub(r"\s+", " ", str(s or "")).strip().upper()


before = (BASE[:10] + "T00:00:00") if BASE[11:] > "00:00:01" else "2020-01-01T00:00:00"
put(IT, "1*%d" % PK, 2, at=before)
put(IT, "1*%d" % PK, 1, at="2099-01-01T00:00:00")
put("WALKONLY", "1*10", 4)
inner = OR._s470_snap_before_s1053 if hasattr(OR, "_s470_snap_before_s1053") else None
snap0 = {PA.norm(IT): dict(item=IT, qty=1000, packing="", pack_size=PK), "WALKONLY": dict(item="WALKONLY", qty=30, packing="1*10", pack_size=10),
         "OTHER": dict(item="OTHER", qty=50, packing="", pack_size=10)}
if inner:
    OR._s470_snap_before_s1053 = lambda con_, pa, sw, ctx, today: ("x", json.loads(json.dumps(snap0)), [])
s1 = _try(lambda: OR._s470_snap(con, PA, None, None, dt.date(2026, 12, 1))[1], {})
ck("O1 Marg's figure loses every box unit (never below 0); an item with no box line is as before",
   lambda: s1[PA.norm(IT)]["qty"] == 1000 - 3 * PK and s1["WALKONLY"]["qty"] == 0 and s1["OTHER"] == snap0["OTHER"]
   and s1[PA.norm(IT)]["_s1053"]["units"] == 3 * PK, lambda: s1)
if inner:
    OR._s454_shelf_snap_before_s1053 = lambda con_, snap, ctx=None: {k: (dict(d, marg_qty=1000, qty=200) if k == PA.norm(IT) else dict(d))
                                                                     for k, d in snap.items()}
s2 = _try(lambda: OR._s454_shelf_snap(con, s1, None), {})
ck("O2 on the shelf figure (a count) only the units set aside AFTER that count leave it",
   lambda: s2[PA.norm(IT)]["qty"] == 200 - 1 * PK and s2[PA.norm(IT)]["_s1053"]["after_count"] == PK and s2["WALKONLY"]["qty"] == 0, lambda: s2)
clear()
s3 = _try(lambda: OR._s470_snap(con, PA, None, None, dt.date(2026, 12, 1))[1], {})
ck("O3 an empty box: the snapshot exactly as before", lambda: s3 == snap0, lambda: s3)
src = open(os.path.join(FIN, "order_rules.py")).read()
ck("O4 the engine calls the wrapped names, and the block sits before the cron's main guard",
   lambda: getattr(OR, "KIT_S1053", "") == "S1053_RETURN_BOX" and OR._s470_snap.__module__ == "order_rules"
   and src.index("KIT_S1053") < src.rindex('if __name__ == "__main__":') and "as_on, snap, missing = _s470_snap(con, pa, sw, ctx, today)" in src)

# ---- E · the Expiry watch
clear()
con.execute("DELETE FROM setting WHERE key='preturn.on'"); con.commit()
h1 = E.owner_page(con, today=TODAY)
m = re.search(r'<script type="application/json" id="s1053d">(.*?)</script>', h1)
d1 = json.loads(m.group(1)) if m else {}
run_, sec = E.newest(con)
sec = E.now_view(sec, TODAY)
ck("E1 the page carries the rows of Near expiry and Dump, the five reasons and an empty box; the script once, before </body>",
   lambda: len(d1.get("near") or []) == len(sec.get("near")) and len(d1.get("dump") or []) == len(sec.get("dump")) and len(d1.get("reasons")) == 5
   and d1.get("box") == [] and h1.count("wire(2,D.near") == 1 and h1.index("s1053d") < h1.rindex("</body>"), lambda: (len(d1.get("near") or []), d1.get("box")))
EX = None
for x_ in sec.get("near", []) + sec.get("dump", []):
    bt_ = _try(lambda: PR.batches(con, x_["item"]), []) or []
    m_ = [y for y in bt_ if not x_.get("batch") or y["batch"].upper() == str(x_["batch"]).upper()]
    if m_:
        EX = (x_["item"], m_[0]["batch"], m_[0]["sup"], "strips" if PR.pack_of(m_[0]["packing"]) > 1 else "pcs")
        break
ok_, code = _try(lambda: PR.act(con, "owner", "manoj", dict(do="add", item=EX[0], batch=EX[1], sup=EX[2], qty=1, reason="expiry")), ({}, 0))
h2 = E.owner_page(con, today=TODAY)
d2 = _try(lambda: json.loads(re.search(r'id="s1053d">(.*?)</script>', h2).group(1)), {})
ck("E2 the returns desk's own add (the door the button posts to) puts it in the box; the page shows its chip data",
   lambda: code == 200 and ok_.get("ok") and EX and [(x["item"], x["batch"], x["qty"], x["unit"]) for x in d2["box"]] == [(EX[0], EX[1], 1, EX[3])],
   lambda: (ok_, code, d2.get("box")))
con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('preturn.on','0')"); con.commit()
h3 = E.owner_page(con, today=TODAY)
ck("E3 the returns desk off: no button data, no script", lambda: "s1053d" not in h3)
con.execute("DELETE FROM setting WHERE key='preturn.on'"); con.commit()
open(os.path.join(TMP, "page.html"), "w").write(h2)
JS = os.path.join(_me, "js_s1053.js")
NODEP = os.environ.get("S1053_NODE_PATH", "")
if NODEP and os.path.exists(JS) and "s1053d" in h2:
    r = subprocess.run(["node", JS, os.path.join(TMP, "page.html")], env=dict(os.environ, NODE_PATH=NODEP), capture_output=True, text=True, timeout=120)
    lines = [l for l in r.stdout.splitlines() if l.startswith(("GREEN", "RED"))]
    for l in lines:
        RES[l.split()[1]] = l.startswith("GREEN")
        print(l)
    if not lines:
        RES["J0"] = False
        print("RED   J0 the page script walk did not run -- " + (r.stderr or r.stdout)[-300:])

# ---- Z · the same-checks: with an empty box the page (the island aside) and the desk equal the FROM files' own
if FROM:
    clear()
    shutil.copy(DB, os.path.join(TMP, "same.db"))
    def dump(fin):
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), fin, os.path.join(TMP, "same.db"), "--dump", "--day", DAY],
                           capture_output=True, text=True, timeout=600, cwd=TMP)
        return json.loads(r.stdout.strip().splitlines()[-1])
    a, b = dump(FROM), dump(FIN)
    pa_ = re.sub(r'<script type="application/json" id="s1053d">.*?</script><script>\(function\(\)\{.*?\}\)\(\);</script>', "", b["page"], flags=re.S)
    ck("Z1 with an empty box the Expiry watch page is the FROM page byte for byte, the added island and script aside", lambda: pa_ == a["page"],
       lambda: (len(pa_), len(a["page"])))
    ck("Z2 with an empty box the desk (boxes and bands) equals the FROM desk", lambda: a["desk"] == b["desk"])

shutil.rmtree(TMP, ignore_errors=True)
red = [k for k, v in RES.items() if not v]
if CONTROL:
    must = [k for k in RES if k not in ("S0", "S2", "S3", "S6", "E3", "Z1", "Z2")]
    stayed = [k for k in must if RES[k]]
    print("CONTROL: %d of %d went red as they must%s" % (len(must) - len(stayed), len(must), (" -- STAYED GREEN: " + ", ".join(stayed)) if stayed else ""))
    sys.exit(0 if not stayed else 1)
print("S1053 walk %d/%d%s" % (len(RES) - len(red), len(RES), (" -- RED: " + ", ".join(red)) if red else ""))
sys.exit(0 if not red else 1)
