#!/usr/bin/env python3
# walk_s1174.py NEWDIR OLDDIR COPYDB [--control] -- kit S1174_JUDGE_ON_BOOK. Each run on a fresh copy of COPYDB in its own python: NEWDIR
# (the kit laid over) beside OLDDIR (the live files). order_flow.groups() -- the one reading behind reception's strip, his page's lower part,
# Darpan's old view, the Hub line and the two order duties -- is taken whole. ORACLE = the live files with regroup() fed orders whose
# in-Marg word and bills are computed here, independently, from order_book_line (an order the book holds whole). The copy's book.pages is
# the live value (with or without 'judge') and its book's newest run 10 minutes before now. Last line "S1174 walk N/M" or
# "CONTROL: R/M went red as they must". Prints no phone number.
import json, os, re, sqlite3, subprocess, sys, tempfile, datetime as dt, shutil
NEW, OLD, DB = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv
TMP = tempfile.mkdtemp(prefix="w1174_")
PROBE = r'''
import json, os, sys, sqlite3, datetime as dt
sys.path.insert(0, os.getcwd())
args = sys.argv[1:]
import order_due_book as DB
if "oracle" in args:
    _rg = DB.regroup
    def _or(con, now, G):
        bills = {}
        for oid, bno in con.execute("SELECT order_id, bill_no FROM order_book_line"):
            if bno is not None and str(bno).strip() != "":
                bills.setdefault(int(oid), set()).add(str(bno).strip())
        H = {}
        for g in ("late", "way", "arr", "gap", "done"):
            L = []
            for r in G.get(g) or []:
                if r.get("id") and not r.get("orderless") and bills.get(int(r["id"])):
                    r = dict(r, in_marg=True, bills=sorted(set(str(x) for x in (r.get("bills") or [])) | bills[int(r["id"])]))
                L.append(r)
            H[g] = L
        G2 = dict(G); G2.update(H)
        return _rg(con, now, G2)
    DB.regroup = _or
if "boom" in args:
    def _b(*a, **k): raise RuntimeError("forced")
    DB.s1174_marg = _b
import order_flow as OF
con = sqlite3.connect(os.environ["FINANCE_DB"])
c0 = con.total_changes
now = dt.datetime.fromisoformat(os.environ["WALK_NOW"])
G = OF.groups(con, now)
out = dict(kit=getattr(DB, "S1174_KIT", None), book=G.get("book"), counts=G.get("counts"))
rows = {}
for g in ("late", "way", "arr", "gap", "done"):
    for r in G.get(g) or []:
        k = "o%s" % r.get("id") if r.get("id") and not r.get("orderless") else "b%s" % json.dumps(r.get("scans") or r.get("vendor"), default=str)[:80]
        rows[k] = dict(g=g, vendor=r.get("vendor"), day=r.get("day"), in_marg=bool(r.get("in_marg")), bills=sorted(map(str, r.get("bills") or [])),
                       late=bool(r.get("late")), missing=len(r.get("missing") or []),
                       lines=[[l.get("id"), l.get("state"), l.get("how"), l.get("came")] for l in r.get("lines") or []])
out["rows"] = rows
out["team"] = json.dumps(G.get("team"), default=str, sort_keys=True)
out["changes"] = con.total_changes - c0
print("JSON" + json.dumps(out, ensure_ascii=False, default=str))
'''
n = [0, 0]; red = []
NOW = dt.datetime.now().replace(microsecond=0)
def _pages():
    c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    r = c.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone(); c.close()
    return [p.strip() for p in str((r[0] if r else "") or "").split(",") if p.strip()]
LIVE = [p for p in _pages() if p.lower() != "judge"]
NOFLOW = [p for p in LIVE if p.lower() != "flow"]
def setup(pages, run_at, extra=()):
    return ["UPDATE setting SET value='%s' WHERE key='book.pages'" % ",".join(pages),
            "UPDATE order_book_run SET at='%s' WHERE id=(SELECT MAX(id) FROM order_book_run)" % run_at.strftime("%Y-%m-%dT%H:%M:%S")] + list(extra)
FRESH10 = NOW - dt.timedelta(minutes=10)
OFF = setup(LIVE, FRESH10); ON = setup(LIVE + ["judge"], FRESH10); STALE = setup(LIVE + ["judge"], NOW - dt.timedelta(hours=12))
_k = [0]
def fresh(sql):
    _k[0] += 1
    p = os.path.join(TMP, "c%d.db" % _k[0])
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); d = sqlite3.connect(p); s.backup(d); s.close()
    for q in sql:
        d.execute(q)
    d.commit(); d.close(); return p
def run(folder, sql, extra=()):
    env = dict(os.environ, FINANCE_DB=fresh(sql), PYTHONHASHSEED="0", WALK_NOW=NOW.isoformat(),
               ORDER_PUSH_STUB=os.path.join(TMP, "push.jsonl"), OWNER_NOTICE_STUB=os.path.join(TMP, "notice.jsonl"))
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", PROBE] + list(extra), cwd=folder, env=env, capture_output=True, text=True, timeout=900)
    j = [x for x in r.stdout.splitlines() if x.startswith("JSON")]
    if not j:
        raise RuntimeError(re.sub(r"\d{10}", "##########", (r.stderr or r.stdout)[-400:]))
    return json.loads(j[-1][4:])
def chk(name, fn):
    n[1] += 1
    try:
        ok, why = fn()
    except Exception as e:                                    # noqa: BLE001
        ok, why = False, "error %r" % (e,)
    if ok: n[0] += 1
    else: red.append(name)
    print("%s %s%s" % ("ok  " if ok else "FAIL", name, "" if ok else "  -- " + re.sub(r"\d{10}", "##########", str(why))[:400]))
def same(a, b):
    d = [k for k in set(a["rows"]) | set(b["rows"]) if a["rows"].get(k) != b["rows"].get(k)]
    if a["counts"] != b["counts"]: d.append("counts")
    if a["team"] != b["team"]: d.append("team")
    return sorted(d)
R = {}
def get(tag, folder, sql, extra=()):
    if tag not in R:
        R[tag] = run(folder, sql, extra)
    return R[tag]
chk("J1 'judge' off (book.pages as live): groups() -- every order, line, group, count and the team list -- exactly as the live files give it",
    lambda: (lambda a, b: (not same(a, b), "differ: %s" % same(a, b)[:8]))(get("new_off", NEW, OFF), get("old_off", OLD, OFF)))
chk("J2 'judge' on: groups() = the live files fed the book's in-Marg word and bills, computed here from order_book_line (one way: the book adds, never takes away)",
    lambda: (lambda a, o: (not same(a, o), "differ: %s" % same(a, o)[:8]))(get("new_on", NEW, ON), get("oracle", OLD, ON, ("oracle",))))
def j3():
    a, b = get("new_on", NEW, ON), get("old_off", OLD, OFF)
    for k in sorted(set(a["rows"]) | set(b["rows"])):
        x, y = b["rows"].get(k), a["rows"].get(k)
        if x != y and x and y and x["g"] != y["g"]:
            print("     moved %s %s %s: %s -> %s (in Marg %s -> %s, bills %s -> %s)" % (k, (x["vendor"] or "")[:22], x["day"], x["g"], y["g"],
                  x["in_marg"], y["in_marg"], ",".join(x["bills"]) or "-", ",".join(y["bills"]) or "-"))
    print("     counts off %s" % json.dumps(b["counts"], sort_keys=True))
    print("     counts on  %s" % json.dumps(a["counts"], sort_keys=True))
    return (True, "")
chk("J3 side by side, 'judge' on against the live files (each order that moves group printed above -- read, not judged here)", j3)
def j4():
    a, b = get("new_on", NEW, ON), get("old_off", OLD, OFF)
    bad = [k for k in set(a["rows"]) | set(b["rows"]) if (a["rows"].get(k) or {}).get("lines") != (b["rows"].get(k) or {}).get("lines")]
    return (not bad, "line states differ on %s" % sorted(bad)[:6])
chk("J4 'judge' on changes no line: every order's lines, states, reasons and came figures as the live files give them", j4)
chk("J5 a stale book (newest run 12 h ago) with 'judge' on: exactly as the live files",
    lambda: (lambda a, b: (not same(a, b), "differ: %s" % same(a, b)[:8]))(run(NEW, STALE), run(OLD, STALE)))
chk("J6 the book's reader failing with 'judge' on: exactly as the live files ('flow' as live), no fault reaches the pages",
    lambda: (lambda a, b: (not same(a, b), "differ: %s" % same(a, b)[:8]))(run(NEW, ON, ("boom",)), get("old_off", OLD, OFF)))
chk("J7 'judge' on with 'flow' off: groups() exactly as the live files with 'flow' off (the raw reading)",
    lambda: (lambda a, b: (not same(a, b), "differ: %s" % same(a, b)[:8]))(run(NEW, setup(NOFLOW + ["judge"], FRESH10)), run(OLD, setup(NOFLOW, FRESH10))))
def j8():
    a, b = get("new_on", NEW, ON), get("old_off", OLD, OFF)
    c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    withbill = {int(r[0]) for r in c.execute("SELECT DISTINCT order_id FROM order_book_line WHERE COALESCE(TRIM(bill_no),'') <> ''")}; c.close()
    bad = [k for k in a["rows"] if k.startswith("o") and int(k[1:]) not in withbill and k in b["rows"]
           and (a["rows"][k]["in_marg"], a["rows"][k]["bills"]) != (b["rows"][k]["in_marg"], b["rows"][k]["bills"])]
    took = [k for k in a["rows"] if k in b["rows"] and b["rows"][k]["in_marg"] and not a["rows"][k]["in_marg"]]
    return (not bad and not took, "changed without a book bill %s; in Marg taken away %s" % (sorted(bad)[:6], sorted(took)[:6]))
chk("J8 one way only: no order loses its in-Marg word, and an order the book reads no Marg bill on keeps order_judge's word and bills", j8)
chk("J9 the reading writes nothing: no row changed on the copy with 'judge' on",
    lambda: (lambda a: (a["changes"] == 0 and a["book"] == "S1160_FLOW_ON_BOOK", "changes=%s book=%s" % (a["changes"], a["book"])))(get("new_on", NEW, ON)))
chk("J10 'judge' on: every order the book reads a Marg bill on stands in Marg (none left in 'arr' on the raw word)",
    lambda: (lambda a, o: (all(a["rows"][k]["in_marg"] == o["rows"][k]["in_marg"] for k in a["rows"] if k in o["rows"]) and a["kit"] == "S1174_JUDGE_ON_BOOK",
                           "kit=%s" % a["kit"]))(get("new_on", NEW, ON), get("oracle", OLD, ON, ("oracle",))))
shutil.rmtree(TMP, ignore_errors=True)
if CONTROL:
    print("CONTROL: %d/%d went red as they must -- %s" % (len(red), n[1], "; ".join(x.split()[0] for x in red)))
else:
    print("S1174 walk %d/%d" % (n[0], n[1]))
