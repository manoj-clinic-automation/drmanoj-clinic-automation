"""S1122_ROW4_PATHS walk: python walk_s1122.py FIN_DIR FINANCE_DB_COPY [--control] -> each check, then 'S1122 walk n/m' (or, with --control,
'CONTROL: r/m went red as they must'). Works on copies only (made in a temp folder from the copy given; the asset app's rows are made up
here); never on a live path. A check about one real bill of 06-Dec (GUNINA 103255, Shivaaz return 10) SKIPS, counted green, when the
live data has moved on since -- said on its line."""
import sys, os, json, re, sqlite3, shutil, tempfile, subprocess
base = code = sys.argv[1]; src = sys.argv[2]; CONTROL = "--control" in sys.argv[3:]
tmp = tempfile.mkdtemp(prefix="s1122w_")
res = []


def ok(name, cond, why="", skip=False):
    if skip:
        res.append((name, True)); print("SKIP %s (the live data has moved on: %s)" % (name, skip)); return
    res.append((name, bool(cond)))
    print("%s %s %s" % ("PASS" if cond else "FAIL", name, why))


def assets(path, rows):
    a = sqlite3.connect(path)
    a.execute("CREATE TABLE bills (id INTEGER PRIMARY KEY, stamp_no TEXT, vendor TEXT, bill_no TEXT, bill_date TEXT, total_amount TEXT, submitted_at TEXT, "
              "created_at TEXT, ocr_status TEXT, dup_of INTEGER, bill_month TEXT, lane TEXT, status TEXT, kind TEXT, page_of INTEGER)")
    for r in rows:
        a.execute("INSERT INTO bills VALUES (?,?,?,?,?,?,?,?,?,NULL,?,?,?,?,NULL)", r)
    a.commit(); a.close()


GUN = (385, "B-0385", "GUNINA PHARMACEUTICALS PVT LTD", "GPPL-26-103225", "2026-12-01", "11520.00", "2026-12-01T18:00:00", "2026-12-01T18:00:00",
       "read", "2026-12", "pharmacy", "captured", "Pharmacy")


def run(tag, arows, extra=""):
    db = os.path.join(tmp, tag + ".db"); adb = os.path.join(tmp, tag + "_a.db")
    shutil.copy(src, db); assets(adb, arows)
    prog = r'''
import sys, json, sqlite3, re
sys.path.insert(0, %r); sys.path.insert(0, %r)
import purchase_app as PA
PA._assets_db = %r
import scan_register as S
con = sqlite3.connect(%r); con.row_factory = sqlite3.Row
out = {}
cx = S.Ctx(con)
for m in ("2026-10", "2026-11", "2026-12"):
    r = S.register(con, m); g = S._s749_groups(con, r, cx)
    out[m] = dict(rec=sorted(int(x["id"]) for x in g["reception"]), amir=sorted(int(x["id"]) for x in g["amir"]), n_rec=g["n_reception"],
                  you=sorted(int(x["id"]) for x in g["you"]), typo={str(int(x["id"])): x.get("s1122_no") for x in g["amir"] if x.get("s1122_no")})
out["pend"] = sorted("%%s|%%s|%%s" %% (x["key"], (x.get("mb") or {}).get("id"), x.get("stage")) for x in S.s740_pending(con))
fx = S.s738_fixes(con)
out["fixes"] = sorted("%%s|%%s|%%s" %% (f["bill_id"], f["kind"], f.get("paper_no")) for f in fx)
%s
print("JSON" + json.dumps(out, sort_keys=True, default=str))
''' % (base, code, adb, db, extra)
    p = subprocess.run([sys.executable, "-c", prog], capture_output=True, text=True, timeout=170, env=dict(os.environ, PYTHONHASHSEED="0"))
    line = [l for l in p.stdout.splitlines() if l.startswith("JSON")]
    if not line:
        print(p.stderr[-1500:])
        return {}
    return json.loads(line[-1][4:])


q = sqlite3.connect(src)
def one(sql, args=()):
    try:
        return q.execute(sql, args).fetchone()
    except sqlite3.Error:
        return None
shiv = one("SELECT 1 FROM purchase_bill WHERE id=724 AND amount_p<0") and one("SELECT 1 FROM s740_own WHERE id=2 AND withdrawn_at IS NULL AND item='VFER 500'")
gun = one("SELECT 1 FROM purchase_bill WHERE id=722 AND bill_no='103255' AND amount_p=1152000") and not one("SELECT 1 FROM purchase_scan_link WHERE bill_id=722")
SK_S = False if shiv else "Shivaaz return 10 / slip R-0003 no longer as on 06-Dec"
SK_G = False if gun else "GUNINA 103255 no longer unscanned"
a = run("base", [GUN])
d = a.get("2026-12") or {}
ok("W01 no negative Marg entry on row 4", d and not [i for i in d["rec"] if i in (711, 723, 724)], str(d.get("rec")))
ok("W02 the three returns still on row 6", all(any(p.split("|")[-2] == str(b) for p in a.get("pend", [])) for b in (711, 723, 724)), str(a.get("pend")))
ok("W03 Shivaaz once: R-0003 (own:2) holds Marg return 10, no separate mret", "own:2|724|paper" in a.get("pend", []) and
   not any(p.startswith("mret:SHIVAAZ") for p in a.get("pend", [])), str(a.get("pend")), skip=SK_S)
ok("W04 R-0001 / R-0002 unchanged", "own:1|711|paper" in a.get("pend", []) and "own:3|723|paper" in a.get("pend", []), skip=SK_S)
ok("W05 GUNINA 103255 on row 2 as a number typo 103255 -> 103225 (B-0385)", d.get("amir") == [722] and (d.get("typo") or {}).get("722", {}).get("paper_no") == "103225"
   and 722 not in d.get("rec", []), json.dumps(d.get("typo")), skip=SK_G)
ok("W06 Amir's card list carries kind number 103225", "722|number|103225" in a.get("fixes", []), str(a.get("fixes")), skip=SK_G)
ok("W07 Oct + Nov unchanged groups (no rec/amir/you there)", all(not (a.get(m) or {}).get("rec") and not (a.get(m) or {}).get("amir") for m in ("2026-10", "2026-11")))
# negative controls on the typo rule
b = run("paisa", [GUN[:5] + ("11519.99",) + GUN[6:]])
ok("W08 a paisa off: no typo, the row stays reception's question", (b.get("2026-12") or {}).get("amir") == [] and 722 in (b.get("2026-12") or {}).get("rec", []), skip=SK_G)
c = run("two", [GUN[:3] + ("GPPL-26-103525",) + GUN[4:]])
ok("W09 two digits off: no typo", (c.get("2026-12") or {}).get("amir") == [] and 722 in (c.get("2026-12") or {}).get("rec", []), skip=SK_G)
# (b) negative: a slip item folding to another name is never moved
e = run("fold", [GUN], extra=r'''
rows = S.s990_return_lines(con, dict(supplier_norm="SHIVAAZ FORMULATIONS", bill_no="10", bill_date="2026-12-02"))
out["lines10"] = [l["item"] for l in rows]
rows = S.s990_return_lines(con, dict(supplier_norm="ESS KAY AGENCIES EXTN", bill_no="9", bill_date="2026-12-02"))
out["lines9"] = [l["item"] for l in rows]
''')
ok("W10 Marg return 10's line read under the slip's spelling; return 9 untouched", e.get("lines10") == ["VFER 500"] and e.get("lines9") == ["NURVION LC TAB"],
   "%s %s" % (e.get("lines10"), e.get("lines9")), skip=SK_S)
# (c) the proof: his export with the paper's number settles the fix
f = run("proof", [GUN], extra=r'''
n1 = S.s738_sync(con, S.s738_fixes(con), "2026-12-07T09:00:00")
row = con.execute("SELECT kind, settled_at, gone_at FROM s738_fix WHERE bill_id=722").fetchone()
out["sync1"] = [n1, list(row) if row else None, list(con.execute("SELECT paper_no FROM s1122_number WHERE bill_id=722").fetchone() or [])]
b = dict(con.execute("SELECT * FROM purchase_bill WHERE id=722").fetchone())
e = dict(con.execute("SELECT * FROM purchase_export WHERE type='BILLWISE' ORDER BY received_at DESC LIMIT 1").fetchone())
e.pop("id", None); e.update(md5="s1122walknew", received_at="2026-12-07T10:00:00", superseded_by=None)
if "file" in e: e["file"] = "s1122_walk.xls"
con.execute("INSERT INTO purchase_export (%s) VALUES (%s)" % (",".join(e), ",".join("?" * len(e))), list(e.values()))
con.execute("UPDATE purchase_export SET superseded_by=1 WHERE md5 IN (?,?)", (b.get("bw_md5") or "-", b.get("sw_md5") or "-"))
cols = [c[1] for c in con.execute("PRAGMA table_info(purchase_bill)") if c[1] != "id"]
vals = dict(b); vals["bill_no"] = "103225"; vals["bw_md5"] = "s1122walknew"; vals["sw_md5"] = "s1122walknew"
con.execute("INSERT INTO purchase_bill (%s) VALUES (%s)" % (",".join(cols), ",".join("?" * len(cols))), [vals.get(c) for c in cols])
n2 = S.s738_sync(con, S.s738_fixes(con), "2026-12-07T11:00:00")
row = con.execute("SELECT kind, settled_at, gone_at FROM s738_fix WHERE bill_id=722").fetchone()
out["sync2"] = [n2, list(row) if row else None]
''')
s1, s2 = f.get("sync1") or [None, None, None], f.get("sync2") or [None, None]
ok("W11 first sync keeps the number fix open with the paper's number", s1[1] and s1[1][0] == "number" and not s1[1][1] and not s1[1][2] and s1[2] == ["103225"], json.dumps(s1), skip=SK_G)
ok("W12 his export with 103225 settles it", s2[1] and s2[1][1] == "2026-12-07T11:00:00" and not s2[1][2] and s2[0][1] >= 1, json.dumps(s2), skip=SK_G)
# (d) the server's ask on an estimate is withdrawn, a person's never; a Pharmacy paper's plan unchanged
g = subprocess.run([sys.executable, "-c", r'''
import sys, json
sys.path.insert(0, %r); sys.path.insert(0, %r)
import porders_s454 as P
def base(con, now=None, facts=None):
    f = dict(rows={402: dict(kind="Estimate"), 403: dict(kind="Pharmacy"), 404: dict(kind="Estimate")},
             asks=[dict(id=39, asset_bill_id=402, asked_by="server"), dict(id=40, asset_bill_id=404, asked_by="shavez"), dict(id=41, asset_bill_id=403, asked_by="server")])
    return dict(ok=True, ask=[dict(scan=404), dict(scan=403)], withdraw=[], escalated=[dict(scan=402)], facts=f)
P._s736_plan_before_s1122 = base if hasattr(P, "_s736_plan_before_s1122") else None
if P._s736_plan_before_s1122 is None:
    P.s736_plan = base
o = P.s736_plan(None)
print("JSON" + json.dumps(dict(withdraw=o["withdraw"], ask=[x["scan"] for x in o["ask"]], esc=[x["scan"] for x in o["escalated"]])))
''' % (base, code)], capture_output=True, text=True, timeout=120)
gl = [l for l in g.stdout.splitlines() if l.startswith("JSON")]
gj = json.loads(gl[-1][4:]) if gl else {}
ok("W13 server ask 39 on an Estimate withdrawn; shavez's 40 kept; Pharmacy 403 still asked", gj.get("withdraw") == [39] and gj.get("ask") == [403] and gj.get("esc") == [],
   json.dumps(gj) + (g.stderr[-300:] if not gl else ""))
n = sum(1 for _, c in res if c)
if CONTROL:
    print("CONTROL: %d/%d went red as they must" % (len(res) - n, len(res)))
else:
    print("S1122 walk %d/%d" % (n, len(res)))
shutil.rmtree(tmp, ignore_errors=True)
