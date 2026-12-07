#!/usr/bin/env python3
# walk_s1173.py NEWDIR OLDDIR COPYDB [--control] -- kit S1173_SENT_RECORD_DROPPED (on S1172). Each run on a fresh copy of COPYDB in its own python: NEWDIR
# (the kit laid over) beside OLDDIR (the live files). Taken: Darpan's line for each of the last 8 days (darpan_line), every recent order's
# arrived/ordered word (yesterday_state), the sent record, his questions (order_d1053.questions), and the lines reception's 'none of this
# order came' button would mark for every recent order (order_flow.act caught -- nothing marked). ORACLE = the live files with
# order_track.light_all re-read through order_track_book.rows -- what 'dtab' on must give. The copy's book.pages is the live value (with or
# without 'dtab'), its book's newest run 10 minutes before now. Last line "S1172 walk N/M" or "CONTROL: R/M went red as they must".
import json, os, re, sqlite3, subprocess, sys, tempfile, datetime as dt, shutil
NEW, OLD, DB = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv
TMP = tempfile.mkdtemp(prefix="w1173_")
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
_rows = OTM._s1172_rows(con, now, oids=oids) if hasattr(OTM, "_s1172_rows") else []
out["dropped"] = sorted(s["id"] for s in _rows if s.get("key") == "dropped" and s.get("book"))
out["kit3"] = getattr(D, "KIT_S1173", None)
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
chk("A1 'dtab' off: the sent record and everything else exactly as the live files give them",
    lambda: (lambda a, b: (not same(a, b), "differ: %s" % same(a, b)))(get("new_off", NEW, OFF), get("old_off", OLD, OFF)))
def a2():
    a, b = get("new_on", NEW, ON), get("old_on", OLD, ON)
    want = [s for s in b["sr"] if s["id"] not in set(b["dropped"])]
    others = [k for k in F if k != "sr" and a[k] != b[k]]
    gone = sorted({s["id"] for s in b["sr"]} - {s["id"] for s in a["sr"]})
    print("     left out of the sent record: %s (the book's dropped: %s)" % (gone or "none", b["dropped"]))
    return (a["sr"] == want and not others and a["kit3"] == "S1173_SENT_RECORD_DROPPED", "sr_same=%s others=%s" % (a["sr"] == want, others))
chk("A2 'dtab' on: the sent record = S1172's with every order the book reads dropped left out; Darpan's line, the words, his questions and the button unchanged", a2)
chk("A3 a stale book with 'dtab' on: exactly as S1172 on the same stale book",
    lambda: (lambda a, b: (not same(a, b), "differ: %s" % same(a, b)))(run(NEW, STALE), run(OLD, STALE)))
chk("A4 the book's reader failing with 'dtab' on: exactly as S1172 with the same failure",
    lambda: (lambda a, b: (not same(a, b), "differ: %s" % same(a, b)))(run(NEW, ON, ("boom",)), run(OLD, ON, ("boom",))))
chk("A5 a dropped order is left out only when 'dtab' is on (S1172's own sent record kept with it off)",
    lambda: (lambda a, b: (a["sr"] == b["sr"], ""))(get("new_off", NEW, OFF), get("old_off", OLD, OFF)))
shutil.rmtree(TMP, ignore_errors=True)
if CONTROL:
    print("CONTROL: %d/%d went red as they must -- %s" % (len(red), n[1], "; ".join(x.split()[0] for x in red)))
else:
    print("S1173 walk %d/%d" % (n[0], n[1]))
