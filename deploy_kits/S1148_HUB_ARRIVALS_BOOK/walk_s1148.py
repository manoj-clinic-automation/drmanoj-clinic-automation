#!/usr/bin/env python3
# walk_s1148.py NEWDIR OLDDIR COPYDB [--control] -- kit S1148_HUB_ARRIVALS_BOOK. Every check runs on a fresh copy of COPYDB (a copy of the
# live database) in its own python, the finance folder NEWDIR (the kit laid over) beside OLDDIR (the live files). --control: NEWDIR is the
# live folder; the kit's own checks must go red. W_ONLY=W1,W2 runs those checks only (the device shell's 180 s limit). Last line: "S1148 walk N/M" or "CONTROL: R/M went red as they must". Reads only copies.
import json, os, sqlite3, subprocess, sys, tempfile
NEW, OLD, DB = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv
TMP = tempfile.mkdtemp(prefix="w1148_")
PROBE = r'''
import json, os, sys, sqlite3
sys.path.insert(0, os.getcwd())
import stock_watch as SW
con = sqlite3.connect(os.environ["FINANCE_DB"]); con.row_factory = sqlite3.Row
want = sys.argv[1].split(",")
o = {}
def L(ls): return [dict(ref=l.get("ref"), panel=l.get("panel"), since=l.get("since"), text=l.get("text"), cls=l.get("cls"), target=l.get("target")) for l in ls]
if "raw" in want: o["raw"] = L(SW._arrival_needs_you_before_s1075(con))
if "fold" in want: o["fold"] = L(SW.arrival_needs_you(con))
if "old" in want: o["old"] = L(SW.s1075_old_lines(con))
if "on" in want: o["on"] = bool(getattr(SW, "s1148_on", lambda c: None)(con))
if "aopen" in want:
    SF = SW._sf(); sp = SW.Spine(); o["aopen"] = [[a.get("line_id"), a.get("item"), str(a.get("at"))] for a in SF.arrivals_open(con, sp, SF.Ctx(con, sp))]
if "needs" in want: o["needs"] = [[l.get("panel"), l.get("text")] for l in SW.needs_you_lines(con)]
if "panel" in want:
    import hub_panels as H
    o["panel"] = str(H.panel(con, "arrived_old", "old", "manoj"))[:20000]
if "mods" in want:
    import hub_panels, owner_console
    o["mods"] = [getattr(SW, "S1148_KIT", None), callable(getattr(SW, "s1148_lines", None))]
print("JSON" + json.dumps(o, default=str))
'''
n = [0, 0]; red = []
def dbcopy(tag, sql=(), pages=None):
    p = os.path.join(TMP, tag + ".db")
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); d = sqlite3.connect(p); s.backup(d); s.close()
    if pages is not None:
        d.execute("UPDATE setting SET value=? WHERE key='book.pages'", (pages,))
    for q in sql:
        d.execute(q)
    d.commit(); d.close(); return p
def run(folder, db, want, spine=None):
    env = dict(os.environ, FINANCE_DB=db, PYTHONHASHSEED="0")
    if spine is not None:
        env["SPINE_DB"] = spine
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", PROBE, want], cwd=folder, env=env, capture_output=True, text=True, timeout=600)
    j = [x for x in r.stdout.splitlines() if x.startswith("JSON")]
    if not j:
        raise RuntimeError((r.stderr or r.stdout)[-300:])
    return json.loads(j[-1][4:])
ONLY = [x for x in os.environ.get("W_ONLY", "").split(",") if x]
def chk(name, fn, kit=True):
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
BASE = "wa,darpan,reception,owner"
HUB = BASE + ",hub"
P_OFF = dbcopy("off", pages=BASE)
P_ON = dbcopy("on", pages=HUB)

def w1():
    a, b = run(NEW, P_OFF, "raw,fold,old,on"), run(OLD, P_OFF, "raw,fold,old")
    return (a["raw"] == b["raw"] and a["fold"] == b["fold"] and a["old"] == b["old"] and not a["on"] and len(b["raw"]) > 0,
            "off: new %d/%d/%d old %d/%d/%d" % (len(a["raw"]), len(a["fold"]), len(a["old"]), len(b["raw"]), len(b["fold"]), len(b["old"])))
chk("W1 'hub' not in book.pages: raw, folded and old lines identical to the live file (and the live list is not empty)", w1)

def w2():
    a = run(NEW, P_ON, "raw,fold,old,on")
    return (a["on"] and a["raw"] == [] and a["fold"] == [] and a["old"] == [], "on: %d/%d/%d on=%s" % (len(a["raw"]), len(a["fold"]), len(a["old"]), a["on"]))
chk("W2 'hub' on, the 07-Dec data: the 9 old questions gone (book: 7 dropped/re-ordered, 2 in Marg); TRAMATEE 05-12 within its grace -> no line", w2)

def one(day):
    p = dbcopy("d" + day.replace("-", ""), sql=("UPDATE order_book_line SET arrived_day='%s' WHERE line_id=350" % day,), pages=HUB)
    return run(NEW, p, "raw,fold,old")
def w3():
    a = one("2026-11-25"); r = a["raw"]
    ok = len(r) == 1 and r[0]["ref"] == 350 and r[0]["panel"] == "arrived" and r[0]["since"] == "2026-11-25" and r[0]["cls"] == "warn" and r[0]["target"] == "porders"
    ok = ok and "TRAMATEE P TAB 15T: came" in r[0]["text"] and "Marg entry pending (MANNAT PHARMA)" in r[0]["text"] and "up to 05-12" in r[0]["text"]
    return ok and a["fold"] == r and a["old"] == [], r
chk("W3 a book line 'came -- scanned, Marg entry pending' past Marg's reach + 3 days: ONE line, panel arrived, ref = the order line, its words", w3)
chk("W4 the grace edge: arrived 03-12 (+3 = 06-12 > reach 05-12) -> no line", lambda: (one("2026-12-03")["raw"] == [], "03-12"))
chk("W5 the grace edge: arrived 02-12 (+3 = 05-12 = reach) -> the line", lambda: (len(one("2026-12-02")["raw"]) == 1, "02-12"))
def w6():
    a = one("2026-10-20")
    return (len(a["raw"]) == 1 and len(a["fold"]) == 1 and a["fold"][0]["panel"] == "arrived_old" and a["fold"][0]["text"].startswith("1 old arrival ")
            and [x["ref"] for x in a["old"]] == [350], a["fold"])
chk("W6 over 30 days old: S1075 folds it ('1 old arrival') and its old-lines panel lists that order line", w6)
def w7():
    p = dbcopy("nb", sql=("DROP TABLE order_book_line",), pages=HUB)
    a, b = run(NEW, p, "raw,fold,old"), run(OLD, P_OFF, "raw,fold,old")
    return (a == b and len(b["raw"]) > 0, "%d vs %d" % (len(a["raw"]), len(b["raw"])))
chk("W7 'hub' on but no order book table: the lines exactly as before (fail-soft)", w7)
def w8():
    a, b = run(NEW, P_ON, "aopen"), run(OLD, P_ON, "aopen")
    return (a["aopen"] == b["aopen"] and len(a["aopen"]) > 0, "%d vs %d" % (len(a["aopen"]), len(b["aopen"])))
chk("W8 the stock of record untouched: stock_figure.arrivals_open the same with 'hub' on, new vs live", w8)
def w9():
    a, b = run(NEW, P_OFF, "needs"), run(OLD, P_OFF, "needs")
    return (a["needs"] == b["needs"] and len(b["needs"]) > 0, "%d vs %d" % (len(a["needs"]), len(b["needs"])))
chk("W9 the Hub's whole Needs-you list with 'hub' off: identical to the live file", w9)
def w10():
    a, b = run(NEW, P_ON, "needs"), run(OLD, P_ON, "needs")
    arr = ("arrived", "arrived_old")
    keep_a = [x for x in a["needs"] if x[0] not in arr]; keep_b = [x for x in b["needs"] if x[0] not in arr]
    return (keep_a == keep_b and not [x for x in a["needs"] if x[0] in arr] and [x for x in b["needs"] if x[0] in arr],
            "other lines %d vs %d; arrival lines new %d live %d" % (len(keep_a), len(keep_b), len([x for x in a["needs"] if x[0] in arr]), len([x for x in b["needs"] if x[0] in arr])))
chk("W10 the Hub's Needs-you list with 'hub' on: every other line unchanged; only the arrival lines move to the book's (none today)", w10)
def w11():
    p = dbcopy("pan", sql=("UPDATE order_book_line SET arrived_day='2026-10-20' WHERE line_id=350",), pages=HUB)
    a = run(NEW, p, "panel")
    return ("TRAMATEE" in a["panel"] and "ANKLE BINDER" not in a["panel"], a["panel"][:200])
chk("W11 the Hub's 'old arrivals' panel (hub_panels, untouched) opens the book's old line and none of the 9 false ones", w11)
def w12():
    p1 = dbcopy("sp1", pages="wa, Hub ,owner"); p2 = dbcopy("sp2", pages="wa,whub,owner")
    return (run(NEW, p1, "on")["on"] and not run(NEW, p2, "on")["on"], "parse")
chk("W12 book.pages read as the other pages read it: ' Hub ' is on, 'whub' is not", w12)
def w13():
    a = run(NEW, P_ON, "raw,fold", spine="/nonexistent/spine.db"); b = run(OLD, P_ON, "raw,fold", spine="/nonexistent/spine.db")
    return (a == b == {"raw": [], "fold": []}, (a, b))
chk("W13 no spine: no line, as the live file does", w13)
def w14():
    a = run(NEW, P_ON, "mods")
    return (a["mods"] == ["S1148_HUB_ARRIVALS_BOOK", True], a["mods"])
chk("W14 the modules load beside it (stock_watch, hub_panels, owner_console)", w14)
def w15():
    p = dbcopy("job", pages=HUB)
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.join(NEW, "stock_watch.py"), "job", "--db", p], cwd=NEW, capture_output=True, text=True, timeout=900,
                       env=dict(os.environ, FINANCE_DB=p, PYTHONHASHSEED="0"))
    return (r.returncode == 0 and "Traceback" not in r.stderr, (r.returncode, r.stderr[-200:]))
chk("W15 the 06:30 job (stock_watch.py job) runs clean with 'hub' on", w15)

if CONTROL:
    print("CONTROL: %d/%d went red as they must" % (len(red), n[1]))
else:
    print("S1148 walk %d/%d" % (n[0], n[1]))
