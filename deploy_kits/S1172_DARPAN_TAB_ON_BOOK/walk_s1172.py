#!/usr/bin/env python3
# walk_s1172.py NEWDIR OLDDIR COPYDB [--control] -- kit S1172_DARPAN_TAB_ON_BOOK. Each run on a fresh copy of COPYDB in its own python: NEWDIR
# (the kit laid over) beside OLDDIR (the live files). Taken: Darpan's line for each of the last 8 days (darpan_line), every recent order's
# arrived/ordered word (yesterday_state), the sent record, his questions (order_d1053.questions), and the lines reception's 'none of this
# order came' button would mark for every recent order (order_flow.act caught -- nothing marked). ORACLE = the live files with
# order_track.light_all re-read through order_track_book.rows -- what 'dtab' on must give. The copy's book.pages is the live value (with or
# without 'dtab'), its book's newest run 10 minutes before now. Last line "S1172 walk N/M" or "CONTROL: R/M went red as they must".
import json, os, re, sqlite3, subprocess, sys, tempfile, datetime as dt, shutil
NEW, OLD, DB = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv
TMP = tempfile.mkdtemp(prefix="w1172_")
PROBE = r'''
import json, os, sys, sqlite3, datetime as dt
sys.path.insert(0, os.getcwd())
args = sys.argv[1:]
import order_track as OTM, order_track_book as TB
if "oracle" in args:
    _raw = OTM.light_all
    def _lb(con, now, oids=None, since_d=None):
        return TB.rows(con, now, _raw(con, now, oids=oids, since_d=since_d))
    OTM.light_all = _lb
if "boom" in args:
    def _b(*a, **k): raise RuntimeError("forced")
    TB.rows = _b
import order_d1053 as D, order_flow as OF
con = sqlite3.connect(os.environ["FINANCE_DB"]); con.row_factory = sqlite3.Row
now = dt.datetime.now()
out = dict(kit=getattr(OTM, "KIT_S1172", None))
out["dl"] = [OTM.darpan_line(con, (now.date() - dt.timedelta(days=k)).isoformat(), now) for k in range(8)]
t0 = (now.date() - dt.timedelta(days=10)).isoformat()
oids = [r[0] for r in con.execute("SELECT id FROM purchase_order WHERE order_src='s454' AND status IN ('sent','received') AND created_at>=? ORDER BY id", (t0,))]
out["ys"] = {str(o): OTM.yesterday_state(con, o, now) for o in oids}
out["sr"] = D.sent_record(con)
out["q"] = D.questions(con)
calls = []
def _act(con_, who, b):
    calls.append([int(b.get("oid") or 0), int(b.get("lid") or 0), b.get("do")]); return dict(ok=True), 200
OF.act = _act
oos = {}
for o in oids:
    calls[:] = []
    r, st = OF.rec_act(con, "walk", dict(do="oosrow", oid=o))
    oos[str(o)] = [st, r.get("error") or "", sorted(c[1] for c in calls)]
out["oos"] = oos
out["bad"] = list(OF.rec_act(con, "walk", dict(do="nonesuch", oid=oids[0] if oids else 0)))
t = D._ot()
out["proxy"] = type(t).__name__
out["deleg"] = (t.awaited is OTM.awaited) and (t.short_name is OTM.short_name)
print("JSON" + json.dumps(out, ensure_ascii=False, default=str))
'''
n = [0, 0]; red = []
NOW = dt.datetime.now()
def _pages():
    c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    r = c.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone(); c.close()
    return [p.strip() for p in str((r[0] if r else "") or "").split(",") if p.strip()]
LIVE = [p for p in _pages() if p.lower() != "dtab"]
def setup(pages, run_at):
    return ["UPDATE setting SET value='%s' WHERE key='book.pages'" % ",".join(pages),
            "UPDATE order_book_run SET at='%s' WHERE id=(SELECT MAX(id) FROM order_book_run)" % run_at.strftime("%Y-%m-%dT%H:%M:%S")]
FRESH10 = NOW - dt.timedelta(minutes=10)
OFF = setup(LIVE, FRESH10); ON = setup(LIVE + ["dtab"], FRESH10); STALE = setup(LIVE + ["dtab"], NOW - dt.timedelta(hours=12)); STALE_OFF = setup(LIVE, NOW - dt.timedelta(hours=12))
_k = [0]
def fresh(sql):
    _k[0] += 1
    p = os.path.join(TMP, "c%d.db" % _k[0])
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); d = sqlite3.connect(p); s.backup(d); s.close()
    for q in sql:
        d.execute(q)
    d.commit(); d.close(); return p
def run(folder, sql, extra=()):
    env = dict(os.environ, FINANCE_DB=fresh(sql), PYTHONHASHSEED="0", ORDER_PUSH_STUB=os.path.join(TMP, "push.jsonl"), OWNER_NOTICE_STUB=os.path.join(TMP, "notice.jsonl"))
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", PROBE] + list(extra), cwd=folder, env=env, capture_output=True, text=True, timeout=600)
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
F = ("dl", "ys", "sr", "q", "oos")
def same(a, b): return [k for k in F if a[k] != b[k]]
R = {}
def get(tag, folder, sql, extra=()):
    if tag not in R:
        R[tag] = run(folder, sql, extra)
    return R[tag]
chk("Z1 'dtab' off (book.pages as live): Darpan's line, each order's word, the sent record, his questions and the button's lines exactly as the live files give them",
    lambda: (lambda a, b: (not same(a, b), "differ: %s" % same(a, b)))(get("new_off", NEW, OFF), get("old_off", OLD, OFF)))
chk("Z2 'dtab' on: all five = the live files fed the order book's rows (the order list's own reader)",
    lambda: (lambda a, o: (not same(a, o), "differ: %s" % same(a, o)))(get("new_on", NEW, ON), get("oracle", OLD, ON, ("oracle",))))
def z3():
    a, b = get("new_on", NEW, ON), get("old_off", OLD, OFF)
    for i, (x, y) in enumerate(zip(b["dl"], a["dl"])):
        if x != y: print("     line day-%d off: %s\n     line day-%d on : %s" % (i, x.get("text"), i, y.get("text")))
    for o in sorted(set(a["ys"]) | set(b["ys"]), key=int):
        if a["ys"].get(o) != b["ys"].get(o): print("     order %s word: %s -> %s" % (o, b["ys"].get(o), a["ys"].get(o)))
    sx = {s["id"]: s.get("items") for s in b["sr"]}; sy = {s["id"]: s.get("items") for s in a["sr"]}
    for o in sorted(set(sx) | set(sy)):
        if sx.get(o) != sy.get(o): print("     sent record %s: %s -> %s" % (o, sx.get(o), sy.get(o)))
    for o in sorted(set(a["oos"]) | set(b["oos"]), key=int):
        if a["oos"].get(o) != b["oos"].get(o): print("     button order %s: %s -> %s" % (o, b["oos"].get(o), a["oos"].get(o)))
    print("     questions %s" % ("same" if a["q"] == b["q"] else "differ"))
    return (True, "")
chk("Z3 side by side, 'dtab' on against the live files (each difference printed above -- read, not judged here)", z3)
chk("Z4 a stale book (newest run 12 h ago) with 'dtab' on: exactly as the live files on the same stale book",
    lambda: (lambda a, b: (not same(a, b), "differ: %s" % same(a, b)))(run(NEW, STALE), run(OLD, STALE_OFF)))
chk("Z5 the book's reader failing with 'dtab' on: exactly as the live files with the same failure, no fault reaches a screen",
    lambda: (lambda a, b: (not same(a, b), "differ: %s" % same(a, b)))(run(NEW, ON, ("boom",)), run(OLD, OFF, ("boom",))))
chk("Z6 order_d1053's order_track: light_all the book's reader, every other name the module's own (awaited, short_name)",
    lambda: (lambda a: (a["proxy"] == "_S1172Track" and a["deleg"] is True, "proxy=%s deleg=%s" % (a["proxy"], a["deleg"])))(get("new_on", NEW, ON)))
chk("Z7 reception's other buttons untouched with 'dtab' on (an unknown button: the live answer)",
    lambda: (lambda a, b: (a["bad"] == b["bad"], "%s vs %s" % (a["bad"], b["bad"])))(get("new_on", NEW, ON), get("old_off", OLD, OFF)))
chk("Z8 never a number in Darpan's line or the sent record", lambda: (lambda a: (not re.search(r"\d{10}", json.dumps([a["dl"], a["sr"]], ensure_ascii=False, default=str)), ""))(get("new_on", NEW, ON)))
shutil.rmtree(TMP, ignore_errors=True)
if CONTROL:
    print("CONTROL: %d/%d went red as they must -- %s" % (len(red), n[1], "; ".join(x.split()[0] for x in red)))
else:
    print("S1172 walk %d/%d" % (n[0], n[1]))
