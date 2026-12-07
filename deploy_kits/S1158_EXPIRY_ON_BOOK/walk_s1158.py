#!/usr/bin/env python3
# walk_s1158.py NEWDIR OLDDIR COPYDB [--control] -- kit S1158_EXPIRY_ON_BOOK. Each check on a fresh copy of COPYDB (a copy of the live
# database) in its own python: NEWDIR (the kit laid over) beside OLDDIR (the live files); SPINE_DB and EXPIRY_ARCHIVE (the Marg archive)
# from the environment. --control: NEWDIR is the live folder; the kit's own checks must go red. W_ONLY=W1,W2 runs those only.
# Last line "S1158 walk N/M" or "CONTROL: R/M ...". Removes its own temp folder.
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile
NEW, OLD, DB = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv
TMP = tempfile.mkdtemp(prefix="w1158_")
ONLY = [x for x in os.environ.get("W_ONLY", "").split(",") if x]
PROBE = r'''
import json, os, re, sys, sqlite3, datetime as dt
sys.path.insert(0, os.getcwd())
import expiry_watch as E
mode = sys.argv[1]
if "boom" in sys.argv[2:] and hasattr(E, "s1158_out_of_stock"):
    def _b(*a, **k): raise RuntimeError("forced")
    E.s1158_out_of_stock = _b
db = os.environ["FINANCE_DB"]; spp = os.environ["SPINE_DB"]; arc = os.environ.get("EXPIRY_ARCHIVE") or E.ARCHIVE_DEFAULT
today = E.now_ist().date()
o = dict(kit=getattr(E, "KIT_S1158", None))
if mode == "oos":
    con = sqlite3.connect(db); sp, alias = E._spine(spp)
    o["oos"] = E.out_of_stock(con, sp, alias, today)
elif mode == "compute":
    con = sqlite3.connect(db); sp, alias = E._spine(spp)
    r, lines = E.compute(con, sp, alias, arc, today)
    import hashlib
    r.pop("at", None); o["run"] = {str(k): repr(v) for k, v in r.items()}
    secs = {}
    for l in lines:
        secs.setdefault(l["section"], []).append(repr(sorted((str(k), repr(v)) for k, v in l.items() if k != "seq")))
    o["lines"] = {k: hashlib.md5("\n".join(v).encode()).hexdigest() + ":%d" % len(v) for k, v in secs.items()}
elif mode == "run":
    o["rc"] = E.run(db=db, spine_path=spp, archive=arc, log=lambda *a: None)
    con = sqlite3.connect(db)
    o["oos"] = [json.loads(x[0] or "{}") for x in con.execute("SELECT info FROM stock_expiry_line WHERE section='oos' AND run_id=(SELECT MAX(id) FROM stock_expiry_run WHERE ok=1)")]
    o["page"] = E.owner_page(con, today=today)
elif mode == "page":
    con = sqlite3.connect(db)
    o["page"] = E.owner_page(con, today=today)
print("JSON" + json.dumps(o, ensure_ascii=False, default=str))
'''
SEC6 = re.compile(r'<details open><summary><h3>6 &middot; Out of stock.*?</details>', re.S)
WAITS = ("out_of_stock", "on_the_way", "still_to_come")
n = [0, 0]; red = []
def dbcopy(tag, sql=()):
    p = os.path.join(TMP, tag + ".db")
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); d = sqlite3.connect(p); s.backup(d); s.close()
    for q in sql:
        d.execute(q)
    d.commit(); d.close(); return p
def run(folder, db, mode, extra=()):
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", PROBE, mode] + list(extra), cwd=folder,
                       env=dict(os.environ, FINANCE_DB=db, PYTHONHASHSEED="0"), capture_output=True, text=True, timeout=600)
    j = [x for x in r.stdout.splitlines() if x.startswith("JSON")]
    if not j:
        raise RuntimeError((r.stderr or r.stdout)[-300:])
    return json.loads(j[-1][4:])
def chk(name, fn):
    if ONLY and name.split()[0] not in ONLY:
        return
    n[1] += 1
    try:
        ok, why = fn()
    except Exception as e:                                    # noqa: BLE001
        ok, why = False, "error %r" % (e,)
    if ok: n[0] += 1
    else: red.append(name)
    print("%s %s%s" % ("ok  " if ok else "FAIL", name, "" if ok else "  -- " + str(why)[:300]))
ON = "UPDATE setting SET value=value||',expiry' WHERE key='book.pages'"
P_OFF, P_ON = dbcopy("off"), dbcopy("on", (ON,))
def names(rows, part):
    return sorted(r["k20"] for r in rows if r["part"] == part)
def book_newest(db):
    c = sqlite3.connect("file:%s?mode=ro" % db, uri=True); c.row_factory = sqlite3.Row
    by = {}
    for x in c.execute("SELECT * FROM order_book_line ORDER BY day, line_id"):
        by[x["item_key"]] = dict(x)
    return by
def w1():
    a, b = run(NEW, P_OFF, "compute"), run(OLD, P_OFF, "compute")
    pa, pb = run(NEW, P_OFF, "page"), run(OLD, P_OFF, "page")
    return (a["lines"] == b["lines"] and a["run"] == b["run"] and pa["page"] == pb["page"], "differs")
chk("W1 'expiry' not in book.pages: the night's list and his page identical to the live file", w1)
def w2():
    a = run(NEW, P_ON, "compute"); b = run(OLD, P_ON, "compute")
    x = {k: v for k, v in a["lines"].items() if k != "oos"}; y = {k: v for k, v in b["lines"].items() if k != "oos"}
    return (x == y and len(x) >= 4 and a["run"]["note"] == b["run"]["note"], ("another section differs", x, y))
chk("W2 'expiry' on: sections 1-5 of the night's list identical to the live file", w2)
def w3():
    o = run(NEW, P_ON, "oos")["oos"]; nb = book_newest(P_ON)
    bad = [r["k20"] for r in o if r["part"] == "waiting" and not (r["info"].get("book") == 1 and (
        nb.get(r["k20"], {}).get("state") in WAITS or str(nb.get(r["k20"], {}).get("reason") or "").startswith("not supplied")))]
    return (o and not bad and all(r["info"].get("where") for r in o), ("not the book's newest waiting line", bad, len(o)))
chk("W3 'expiry' on: every Waiting line is an item whose newest book line is out of stock / not supplied / open, with the book's words", w3)
def w4():
    o = run(NEW, P_ON, "oos")["oos"]; L = {r["k20"]: r for r in o}
    li = L.get("LINVIZ 600")
    return (li and li["part"] == "waiting" and "by you; you said stop" in li["info"]["where"] and "FINGER COT M" not in L
            and "SOFT COLLAR NEOLIFE" not in L, (li, sorted(L)))
chk("W4 the 07-Dec copy: LINVIZ 600 waiting 'dealer has none ... by you; you said stop'; the two September lines (before the book) gone", w4)
def w5():
    day = __import__("datetime").date.today().isoformat()
    p = dbcopy("came", (ON, "INSERT INTO order_book_line (line_id, order_id, sn, vendor, item, item_key, day, at, packs, pack_size, came_packs, state, reason, arrived_day, bill_no) "
                           "SELECT 99001, 99001, sn, vendor, item, item_key, '%s', '%sT10:00:00', 5, 1, 5, 'came', 'came on bill 999 %s', '%s', '999' FROM order_book_line WHERE line_id=264" % (day, day, day[8:10] + "-" + day[5:7], day)))
    o = run(NEW, p, "oos")["oos"]; L = {r["k20"]: r for r in o}
    li = L.get("LINVIZ 600")
    return (li and li["part"] == "arrived" and li["units"] == 5 and li["last_buy"] == day, li)
chk("W5 the book says it came (bill not yet in Marg): LINVIZ 600 moves to Arrived again with the book's quantity and day", w5)
def w6():
    p = dbcopy("bought", (ON, "UPDATE order_book_line SET day='2026-11-01' WHERE line_id=264"))
    o = run(NEW, p, "oos")["oos"]
    return ("LINVIZ 600" not in [r["k20"] for r in o], [r["k20"] for r in o])
chk("W6 a Marg purchase since the waiting line's day (another dealer): not Waiting", w6)
def w7():
    p = dbcopy("nobook", (ON, "DROP TABLE order_book_line"))
    a, b = run(NEW, p, "oos"), run(OLD, p, "oos")
    return (a["oos"] == b["oos"], "differs")
chk("W7 'expiry' on but no order book table: the old reader (fail-soft)", w7)
def w8():
    a, b = run(NEW, P_ON, "oos", ["boom"]), run(OLD, P_ON, "oos")
    return (a["oos"] == b["oos"], "differs")
chk("W8 any fault in the book reading: the old reader (fail-soft)", w8)
def w9():
    p = dbcopy("runon", (ON,)); q = dbcopy("runold", (ON,))
    a = run(NEW, p, "run"); b = run(OLD, q, "run")
    s6 = SEC6.search(a["page"]); t6 = SEC6.search(b["page"])
    rest = lambda h, m: re.sub(r"Made [0-9-]+ [0-9:]+ IST", "Made X", h[:m.start()] + h[m.end():])
    ok = (a["rc"] == 0 and a["oos"] and all(i.get("book") == 1 for i in a["oos"]) and s6 and "Where it stands" in s6.group(0)
          and t6 and "Where it stands" not in t6.group(0) and rest(a["page"], s6) == rest(b["page"], t6))
    return (ok, (a["rc"], len(a["oos"]), bool(s6), bool(t6)))
chk("W9 the nightly run end to end with 'expiry' on: lines carry book=1, his page draws 'Where it stands'; the rest of the page as the live file draws it", w9)
def w10():
    p = run(NEW, P_OFF, "page")["page"]; q = run(OLD, P_OFF, "page")["page"]
    return (p == q and "Where it stands" not in p, "an old run drawn differently")
chk("W10 a run made before the switch (no book=1): section 6 drawn exactly as today", w10)
def w12():
    o = run(NEW, P_ON, "oos")["oos"]
    return (o and "TYRO BR" not in [r["k20"] for r in o], [r["k20"] for r in o])
chk("W12 an ordinary order that came in part (TYRO BR, 30 of 40 on bill 265) is not 'Arrived again': only a dealer's stock-out comes back", w12)
def w11():
    return (run(NEW, P_OFF, "oos")["kit"] == "S1158_EXPIRY_ON_BOOK", "kit")
chk("W11 the module loads with the block (expiry_watch.KIT_S1158)", w11)
shutil.rmtree(TMP, ignore_errors=True)
if CONTROL:
    print("CONTROL: %d/%d went red as they must" % (len(red), n[1]))
else:
    print("S1158 walk %d/%d" % (n[0], n[1]))
