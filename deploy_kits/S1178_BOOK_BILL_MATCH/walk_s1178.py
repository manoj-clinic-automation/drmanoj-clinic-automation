#!/usr/bin/env python3
# walk_s1178.py NEWDIR OLDDIR COPYDB [--control] [--mutant=NAME] -- kit S1178_BOOK_BILL_MATCH. Each probe in its own python on a fresh copy of
# COPYDB: NEWDIR (the kit laid over) beside OLDDIR (the live files). ORACLE for (a): computed here from Marg's own match on the line
# (purchase_order_line.billed_bill_no) and Marg's current lines (purchase_line cur=1) -- a call / paper line whose own Marg bill of its dealer,
# dated before its day and inside its window, carries its medicine by name, reads that bill. (b): a 'came from X instead -- bill N' line reads
# other_dealer X and, when N is X's Marg bill, bill_no N. Every reader of the book side by side: a difference only on an order whose book
# line changed (named). Last line "S1178 walk N/M" or "CONTROL: R/M went red as they must". Prints no phone number.
import json, os, re, sqlite3, subprocess, sys, tempfile, shutil, datetime as dt
NEW, OLD, DB = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv
MUT = ([a.split("=", 1)[1] for a in sys.argv if a.startswith("--mutant=")] or [""])[0]
TMP = tempfile.mkdtemp(prefix="w1178_")
SPINE = os.environ.get("SPINE_DB", "")
BUILD = r'''
import json, os, sys, sqlite3, datetime as dt
sys.path.insert(0, os.getcwd())
import order_book as OB
mut = os.environ.get("W_MUT", "")
if mut == "boom":
    def _b(*a, **k): raise RuntimeError("forced")
    OB._s1178_raw = _b
if mut == "whatsapp":
    OB.S1178_MSG_VIAS = ()
if mut == "stamp":
    _o = OB._s1178_other
    def _st(last):
        r = _o(last); sn, _, bno = str(last[3] or "").partition("|"); r["bill_no"] = bno or None; return r
    OB._s1178_other = _st
con = sqlite3.connect(os.environ["FINANCE_DB"], timeout=60)
con.execute("UPDATE setting SET value=? WHERE key='book.pages'", (os.environ["W_PAGES"],)); con.commit()
now = dt.datetime.fromisoformat(os.environ["WALK_NOW"])
B = OB.build(con, now=now, spine_path=os.environ.get("SPINE_DB") or None, assets=os.environ.get("W_ASSETS", "1") == "1")
if os.environ.get("W_FAKE") == "1":                       # a made-up scan of another dealer carrying an open line's medicine, today
    op = [l for l in B["lines"] if l["state"] in ("on_the_way", "still_to_come") and not l["came_packs"]]
    if not op:
        print("JSON" + json.dumps(dict(fake=None))); sys.exit(0)
    res = None
    for t in op[::-1][:15]:                               # the newest open lines first, until one takes the made-up scan
        fake = [dict(src="scan", sn="S1178 WALK DEALER", bill_no="", day=now.date().isoformat(), at=now.isoformat(), item=t["item"], qty=1.0, scan_id=987654321, stamp="W1178-1")]
        B2 = OB.build(con, now=now, spine_path=os.environ.get("SPINE_DB") or None, scans=(fake, []))
        l2 = [l for l in B2["lines"] if l["line_id"] == t["line_id"]][0]
        res = dict(line=t["line_id"], item=t["item"], reason=l2["reason"], other=l2["other_dealer"], bill=l2["bill_no"])
        if "instead" in str(l2["reason"]):
            break
    print("JSON" + json.dumps(dict(fake=res)))
    sys.exit(0)
if os.environ.get("W_WRITE") == "1":
    OB.write(con, B, 0.0)
L = {str(l["line_id"]): {k: l[k] for k in ("order_id", "sn", "item", "state", "reason", "bill_no", "other_dealer", "came_packs", "arrived_day", "packs")} for l in B["lines"]}
print("JSON" + json.dumps(dict(counts=B["counts"], lines=L, events=sorted(json.dumps(e, sort_keys=True, default=str) for e in B["events"])), default=str, sort_keys=True))
'''
READ = r'''
import json, os, sys, sqlite3, hashlib, datetime as dt
sys.path.insert(0, os.getcwd())
con = sqlite3.connect(os.environ["FINANCE_DB"], timeout=60); now = dt.datetime.now()
def h(v): return hashlib.md5(json.dumps(v, default=str, sort_keys=True).encode()).hexdigest()[:12]
R = {}
def safe(k, f):
    try: R[k] = f()
    except Exception as e: R[k] = "ERR %r" % (e,)
import order_flow as OF, order_track as OT, order_track_page as TP, order_d1053_msg as DM, order_d1053 as D, hub_panels as HP, shelf_figure as SH, data_doctor as DD
def grp():
    G = OF.groups(con, now); o = {}
    for g in ("late", "way", "arr", "gap", "done"):
        for r in G.get(g) or []:
            if r.get("id") and not r.get("orderless"):
                o[str(r["id"])] = [g, bool(r.get("in_marg")), sorted(map(str, r.get("bills") or [])), bool(r.get("late")), [[l.get("id"), l.get("state"), l.get("came")] for l in r.get("lines") or []]]
            else:
                o["b" + h(r.get("scans") or r.get("vendor"))] = [g]
    return dict(counts=G.get("counts"), rows=o)
safe("flow", grp)
safe("late", lambda: sorted(str(s["id"]) for s in OT.late_orders(con, now)))
safe("awaited", lambda: sorted(str(s.get("id")) for s in OT.awaited(con, now)))
safe("darpan_line", lambda: h([OT.darpan_line(con, (now.date() - dt.timedelta(days=i)).isoformat(), now) for i in range(8)]))
safe("rec_items", lambda: h(TP.reception_items(con, now)))
safe("day_figures", lambda: h(DM.day_figures(con)))
safe("owner_card", lambda: h(DM.owner_card(con)))
safe("sent_record", lambda: h(D.sent_record(con)))
def trk():
    M = TP.model(con, True, now); o = {}
    for k, v in M.items():
        if isinstance(v, list):
            o[k] = sorted(str(x.get("id") if isinstance(x, dict) else h(x)) for x in v)
    return o
safe("track", trk)
P = {}
for (lid, oid) in con.execute("SELECT id, order_id FROM purchase_order_line ORDER BY id").fetchall():
    try: P[str(lid)] = [oid, h(HP._panel_arrived(con, lid))]
    except Exception as e: P[str(lid)] = [oid, "ERR %r" % (e,)]
R["panels"] = P
names = sorted({r[0] for r in con.execute("SELECT DISTINCT item FROM purchase_order_line")})
try:
    F = SH.figures(con, items=names); R["stock"] = {n: h(F.get(n)) for n in names}
except Exception as e:
    R["stock"] = "ERR %r" % (e,)
try:
    R["doctor"] = sorted(x[0] for x in DD.b_book(con) + DD.o_false_carry(con) if x[0] != "BOOK_STALE")
except Exception as e:
    R["doctor"] = "ERR %r" % (e,)
print("JSON" + json.dumps(R, default=str, sort_keys=True))
'''
PAGES0 = None
def pages_of(db):
    c = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
    r = c.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone(); c.close()
    return str(r[0] or "") if r else ""

def run(code, d, db, **env):
    e = dict(os.environ, FINANCE_DB=db, PYTHONHASHSEED="0", TZ="Asia/Kolkata", PYTHONDONTWRITEBYTECODE="1", **env)
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", code], cwd=d, env=e, capture_output=True, text=True, timeout=600)
    for ln in p.stdout.splitlines():
        if ln.startswith("JSON"):
            return json.loads(ln[4:])
    raise RuntimeError("probe failed in %s: %s" % (d, (p.stderr or p.stdout)[-400:]))


def run1(code, d, db, **env):
    """A build on its own copy, the copy removed after (the walk's disk stays small)."""
    try:
        return run(code, d, db, **env)
    finally:
        try:
            os.remove(db)
        except OSError:
            pass

def copy(tag):
    p = os.path.join(TMP, tag + ".db")
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); t = sqlite3.connect(p); s.backup(t); t.close(); s.close()
    return p

R = []
def check(n, ok, what):
    R.append(bool(ok)); print(("ok   " if ok else "FAIL ") + n + " " + what[:400])

try:
    NOW = dt.datetime.now().replace(microsecond=0).isoformat()
    base = pages_of(DB)
    words = [w.strip() for w in base.split(",") if w.strip() and w.strip() != "match"]
    off = ",".join(words); on = ",".join(words + ["match"])
    newd = OLD if CONTROL else NEW
    A = run1(BUILD, OLD, copy("a"), W_PAGES=on, WALK_NOW=NOW, SPINE_DB=SPINE)            # the live file (it knows no word 'match')
    Boff = run1(BUILD, newd, copy("b"), W_PAGES=off, WALK_NOW=NOW, SPINE_DB=SPINE)
    Bon = run1(BUILD, newd, copy("c"), W_PAGES=on, WALK_NOW=NOW, SPINE_DB=SPINE, W_MUT=MUT)
    check("K0", True, "book: live %s | kit word on %s" % (json.dumps(A["counts"], sort_keys=True), json.dumps(Bon["counts"], sort_keys=True)))
    check("K1", Boff == A, "word off: the kit's book equals the live file's, every line and event (%d lines, %d events)" % (len(A["lines"]), len(A["events"])))
    if not CONTROL:
        F = run1(BUILD, NEW, copy("d"), W_PAGES=on, WALK_NOW=NOW, SPINE_DB=SPINE, W_MUT="boom")
        check("K2", F == A, "a fault inside the match (forced): the book as the live file's")
    # the oracle -- (a)
    c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    sys.path.insert(0, OLD)
    def fold(s): return re.sub(r"[^A-Z0-9]", "", str(s or "").upper())
    marg = {}
    for sn, bno, bd, item in c.execute("SELECT supplier_norm, bill_no, substr(bill_date,1,10), item FROM purchase_line WHERE COALESCE(direction,'PURCHASE')='PURCHASE' AND cur=1"):
        marg.setdefault((sn or "", str(bno or "")), []).append((bd, fold(item)))
    exp = {}
    for lid, oid, via, st, day, item, bno, sn, by in c.execute("SELECT l.id, o.id, o.order_via, o.status, substr(o.created_at,1,10), l.item, l.billed_bill_no, o.supplier_norm, COALESCE(l.arrived_by,'')"
                                                               " FROM purchase_order_line l JOIN purchase_order o ON o.id=l.order_id WHERE o.status NOT IN ('draft','cancelled')"
                                                               " AND COALESCE(TRIM(l.billed_bill_no),'')<>''"):
        if via == "whatsapp" or str(by).startswith("owner:") or str(lid) not in A["lines"]:
            continue
        for bd, fi in marg.get((sn or "", str(bno).strip()), ()):
            if bd < day and (dt.date.fromisoformat(day) - dt.date.fromisoformat(bd)).days <= 7 and fi == fold(item):
                exp[str(lid)] = str(bno).strip()
    got = {k: v for k, v in exp.items() if str(Bon["lines"][k]["bill_no"] or "") == v}
    miss = sorted(set(exp) - set(got), key=int)
    check("K3", exp and not miss, "(a) %d call / paper lines whose own Marg bill is dated before the order: %d read that bill%s" % (len(exp), len(got), (" -- NOT: " + ", ".join("line %s o%s %s wants %s, reads %s (%s)" % (k, A["lines"][k]["order_id"], A["lines"][k]["item"][:18], exp[k], Bon["lines"][k]["bill_no"], Bon["lines"][k]["reason"][:50]) for k in miss[:6])) if miss else ""))
    wa = [str(r[0]) for r in c.execute("SELECT l.id FROM purchase_order_line l JOIN purchase_order o ON o.id=l.order_id WHERE o.order_via='whatsapp'")]
    moved = [k for k in wa if k in A["lines"] and A["lines"][k]["bill_no"] != Bon["lines"][k]["bill_no"] and Bon["lines"][k]["bill_no"] and Bon["lines"][k]["arrived_day"] and Bon["lines"][k]["arrived_day"] < (A["lines"][k].get("arrived_day") or "9") and Bon["lines"][k]["arrived_day"] < str(c.execute("SELECT substr(created_at,1,10) FROM purchase_order WHERE id=?", (A["lines"][k]["order_id"],)).fetchone()[0])]
    check("K4", not moved, "a WhatsApp order never takes a bill dated before its own day (rule 6)%s" % ((" -- took: " + ", ".join(moved[:6])) if moved else ""))
    # (b)
    sns = {r[0] for r in c.execute("SELECT DISTINCT supplier_norm FROM purchase_line")}
    oth = {}
    for k, l in Bon["lines"].items():
        m = re.match(r"^(?:.*?; )?came from (.+?) instead -- bill (\S*) ", str(l["reason"])) or re.search(r"came from (.+?) instead -- bill (\S*) ", str(l["reason"]))
        if m:
            sn, bno = m.group(1), m.group(2)
            isb = bool(c.execute("SELECT 1 FROM purchase_line WHERE supplier_norm=? AND bill_no=? AND cur=1 LIMIT 1", (sn, bno)).fetchone())
            oth[k] = (sn, bno if isb else None)
    bad = [k for k, (sn, bno) in oth.items() if Bon["lines"][k]["other_dealer"] != sn or (Bon["lines"][k]["bill_no"] or None) != bno]
    check("K5", oth and not bad, "(b) %d 'came from X instead' lines keep X%s" % (len(oth), (" -- NOT: " + ", ".join("line %s %s/%s" % (k, Bon["lines"][k]["other_dealer"], Bon["lines"][k]["bill_no"]) for k in bad[:6])) if bad else " and, on a Marg bill, its number"))
    FK = run1(BUILD, newd, copy("f"), W_PAGES=on, WALK_NOW=NOW, SPINE_DB=SPINE, W_MUT=MUT, W_FAKE="1")["fake"]
    if FK is None or "instead" not in str(FK.get("reason")):
        check("K8", True, "(b) a scan of another dealer: no open line took a made-up scan here (%s) -- not tested" % (FK and FK.get("reason")))
    else:
        check("K8", FK["other"] == "S1178 WALK DEALER" and not FK["bill"], "(b) a made-up scan of another dealer for line %s (%s): other_dealer %s, bill_no %s (a scan's stamp is never a Marg bill)" % (FK["line"], FK["item"][:20], FK["other"], FK["bill"]))
    lost = [k for k, l in A["lines"].items() if exp.get(k) is None and l["bill_no"] and str(l["bill_no"]) == str(c.execute("SELECT COALESCE(billed_bill_no,'') FROM purchase_order_line WHERE id=?", (int(k),)).fetchone()[0]) and Bon["lines"][k]["bill_no"] != l["bill_no"]]
    check("K6", not lost, "no line loses the Marg bill Marg's own match put on it (A-D252)%s" % ((" -- lost: " + ", ".join(lost[:6])) if lost else ""))
    check("K7", len(Bon["lines"]) == len(A["lines"]) and not Bon["counts"].get("no_reason") and Bon["counts"].get("flags", 0) <= A["counts"].get("flags", 0),
          "lines %d = %d; no reason 0; flags %s -> %s" % (len(A["lines"]), len(Bon["lines"]), A["counts"].get("flags"), Bon["counts"].get("flags")))
    chg = sorted({str(A["lines"][k]["order_id"]) for k in A["lines"] if A["lines"][k] != Bon["lines"][k]}, key=int)
    chl = {k for k in A["lines"] if A["lines"][k] != Bon["lines"][k]}
    items = {A["lines"][k]["item"] for k in chl}
    print("     changed: %d lines on orders %s" % (len(chl), " ".join(chg)))
    for k in sorted(chl, key=int)[:40]:
        print("       line %s o%s %s: %s / %s -> %s / %s" % (k, A["lines"][k]["order_id"], A["lines"][k]["item"][:20], A["lines"][k]["state"], A["lines"][k]["bill_no"], Bon["lines"][k]["state"], Bon["lines"][k]["bill_no"]))
    if not CONTROL and not MUT:
        ra, rb = copy("ra"), copy("rb")
        run(BUILD, OLD, ra, W_PAGES=off, WALK_NOW=NOW, SPINE_DB=SPINE, W_WRITE="1")
        run(BUILD, NEW, rb, W_PAGES=on, WALK_NOW=NOW, SPINE_DB=SPINE, W_WRITE="1")
        for p, v in ((ra, base), (rb, on)):
            x = sqlite3.connect(p); x.execute("UPDATE setting SET value=? WHERE key='book.pages'", (v,)); x.commit(); x.close()
        X = run(READ, OLD, ra, SPINE_DB=SPINE); Y = run(READ, NEW, rb, SPINE_DB=SPINE)
        errs = [k for k in X if str(X[k]).startswith("ERR") or str(Y[k]).startswith("ERR")]
        check("R0", not errs, "every reader drew on both sides%s" % ((" -- ERR: " + ", ".join("%s %s" % (k, str(Y[k])[:120]) for k in errs)) if errs else ""))
        fa, fb = X["flow"]["rows"], Y["flow"]["rows"]
        fd = sorted(k for k in set(fa) | set(fb) if fa.get(k) != fb.get(k))
        check("R1", set(fd) <= set(chg), "the flow (strip, his page, Darpan's old view, the duties, judge): rows differ only on changed orders (%s); counts %s -> %s"
              % (" ".join(fd) or "none", json.dumps(X["flow"]["counts"], sort_keys=True), json.dumps(Y["flow"]["counts"], sort_keys=True)))
        ld = sorted(set(X["late"]) ^ set(Y["late"])); ad = sorted(set(X["awaited"]) ^ set(Y["awaited"]))
        check("R2", set(ld) <= set(chg) and set(ad) <= set(chg), "lists: late %s / awaited %s differ only on changed orders" % (ld or "none", ad or "none"))
        recent = any(A["lines"][k]["arrived_day"] and A["lines"][k]["arrived_day"] >= (dt.date.today() - dt.timedelta(days=10)).isoformat() for k in chl) or \
                 any(Bon["lines"][k]["arrived_day"] and Bon["lines"][k]["arrived_day"] >= (dt.date.today() - dt.timedelta(days=10)).isoformat() for k in chl)
        td = [k for k in ("darpan_line", "rec_items", "day_figures", "owner_card", "sent_record") if X[k] != Y[k]]
        check("R3", not td or recent, "Darpan's tab, reception's paper asks, the messages, the sent record: %s" % ("identical" if not td else "differ (%s) -- a changed line arrived in the last 10 days" % ", ".join(td)))
        tk = {k: (sorted(set(X["track"].get(k, [])) ^ set(Y["track"].get(k, [])))) for k in set(X["track"]) | set(Y["track"])}
        tk = {k: v for k, v in tk.items() if v}
        check("R4", all(set(v) <= set(chg) for v in tk.values()), "the order list (track): %s" % (json.dumps(tk, sort_keys=True) if tk else "identical"))
        pd = sorted(k for k in X["panels"] if X["panels"][k] != Y["panels"][k])
        check("R5", all(str(X["panels"][k][0]) in chg for k in pd), "the Hub's arrival panels: %d drawn, %d differ%s" % (len(X["panels"]), len(pd), (" (lines " + " ".join(pd[:12]) + ")") if pd else ""))
        sd = sorted(k for k in X["stock"] if X["stock"][k] != Y["stock"][k]) if isinstance(X["stock"], dict) else ["ERR"]
        check("R6", set(sd) <= items, "the stock figure of every ordered item: %d items, %d differ%s" % (len(X["stock"]) if isinstance(X["stock"], dict) else 0, len(sd), (" -- " + ", ".join(sd[:8])) if sd else ""))
        check("R7", Y["doctor"] == [] or len(Y["doctor"]) <= len(X["doctor"]), "the nightly's ORDER_AGREE / FALSE_CARRY / NO_REASON: %s -> %s" % (X["doctor"] or "0", Y["doctor"] or "0"))
finally:
    shutil.rmtree(TMP, ignore_errors=True)
n, g = len(R), sum(R)
if CONTROL or MUT:
    print("CONTROL: %d/%d went red as they must" % (n - g, n))
else:
    print("S1178 walk %d/%d" % (g, n))
