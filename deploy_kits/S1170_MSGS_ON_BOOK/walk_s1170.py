#!/usr/bin/env python3
# walk_s1170.py NEWDIR OLDDIR COPYDB [--control] -- kit S1170_MSGS_ON_BOOK. Each run on a fresh copy of COPYDB in its own python: NEWDIR
# (the kit laid over) beside OLDDIR (the live files). The four readers' outputs are taken with the message queue caught (nothing written,
# nothing sent): D 'maal aaya' bodies, E 'maal late' bodies, day_figures (G), his order card's html. ORACLE = the live file with
# order_track.light_all re-read through order_track_book.rows -- what 'msgs' on must give. The copy's book.pages is set to the live value
# (with or without 'msgs') and its book's newest run 10 minutes before now. Last line "S1170 walk N/M" or "CONTROL: R/M went red as they
# must". Prints no phone number.
import json, os, re, sqlite3, subprocess, sys, tempfile, datetime as dt, shutil
NEW, OLD, DB = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv
TMP = tempfile.mkdtemp(prefix="w1170_")
PROBE = r'''
import json, os, sys, sqlite3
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
import order_d1053_msg as M
Q = []
M._queue = lambda con, kind, ref, users, title, body, url: (Q.append([kind, str(ref), list(users or []), title, body, url]) or 1)
M._done = lambda con, kind, ref: False
M._since = lambda con: "2000-01-01T00:00:00"
M._int_setting = lambda con, key, default: 0
M._hhmm_setting = lambda con, key, default: (0, 0)
con = sqlite3.connect(os.environ["FINANCE_DB"])
c0 = con.total_changes
out = dict(kit=getattr(M, "KIT_S1170", None))
out["d_n"] = M._make_d(con); out["D"] = [q for q in Q if q[0] == "D"]
out["e_n"] = M._make_e(con); out["E"] = [q for q in Q if q[0] == "E"]
out["G"] = list(M.day_figures(con))
out["g_n"] = M._make_g(con); out["Gq"] = [q for q in Q if q[0] == "G"]
out["card"] = M.owner_card(con)
t = M._ot()
out["proxy"] = type(t).__name__
out["deleg"] = (t.match_lines is OTM.match_lines) and (t.size_clash is OTM.size_clash) and callable(t.light_all)
out["changes"] = con.total_changes - c0
print("JSON" + json.dumps(out, ensure_ascii=False, default=str))
'''
n = [0, 0]; red = []
NOW = dt.datetime.now()
def _pages():
    c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    r = c.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone(); c.close()
    return [p.strip() for p in str((r[0] if r else "") or "").split(",") if p.strip()]
LIVE = [p for p in _pages() if p.lower() != "msgs"]
def setup(pages, run_at):
    return ["UPDATE setting SET value='%s' WHERE key='book.pages'" % ",".join(pages),
            "UPDATE order_book_run SET at='%s' WHERE id=(SELECT MAX(id) FROM order_book_run)" % run_at.strftime("%Y-%m-%dT%H:%M:%S")]
FRESH10 = NOW - dt.timedelta(minutes=10)
OFF = setup(LIVE, FRESH10); ON = setup(LIVE + ["msgs"], FRESH10); STALE = setup(LIVE + ["msgs"], NOW - dt.timedelta(hours=12))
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
F = ("D", "E", "G", "Gq", "card")
def same(a, b): return [k for k in F if a[k] != b[k]]
R = {}
def get(tag, folder, sql, extra=()):
    if tag not in R:
        R[tag] = run(folder, sql, extra)
    return R[tag]
chk("Y1 'msgs' off (book.pages as live): every message body, the day's figures and his order card exactly as the live file gives them",
    lambda: (lambda a, b: (not same(a, b), "differ: %s" % same(a, b)))(get("new_off", NEW, OFF), get("old_off", OLD, OFF)))
chk("Y2 'msgs' on: every message, the figures and the card = the live file fed the order book's rows (the order list's own reader)",
    lambda: (lambda a, o: (not same(a, o), "differ: %s" % same(a, o)))(get("new_on", NEW, ON), get("oracle", OLD, ON, ("oracle",))))
def y3():
    a, b = get("new_on", NEW, ON), get("old_off", OLD, OFF)
    for k in F[:4]:
        x = {json.dumps(q, ensure_ascii=False) for q in (a[k] if isinstance(a[k][0] if a[k] else [], list) else [a[k]])}
        y = {json.dumps(q, ensure_ascii=False) for q in (b[k] if isinstance(b[k][0] if b[k] else [], list) else [b[k]])}
        for q in sorted(y - x): print("     off only %s: %s" % (k, re.sub(r"\d{10}", "##########", q)[:230]))
        for q in sorted(x - y): print("     on  only %s: %s" % (k, re.sub(r"\d{10}", "##########", q)[:230]))
    print("     card %s" % ("same" if a["card"] == b["card"] else "differs"))
    return (True, "")
chk("Y3 side by side, 'msgs' on against the live file (each difference printed above -- read, not judged here)", y3)
chk("Y4 a stale book (newest run 12 h ago) with 'msgs' on: exactly as the live file",
    lambda: (lambda a, b: (not same(a, b), "differ: %s" % same(a, b)))(run(NEW, STALE), get("old_off", OLD, OFF)))
chk("Y5 the book's reader failing with 'msgs' on: exactly as the live file, no fault reaches the messages",
    lambda: (lambda a, b: (not same(a, b), "differ: %s" % same(a, b)))(run(NEW, ON, ("boom",)), get("old_off", OLD, OFF)))
chk("Y6 this file's order_track: light_all the book's reader, every other name the module's own (match_lines, size_clash)",
    lambda: (lambda a: (a["proxy"] == "_S1170Track" and a["deleg"] is True, "proxy=%s deleg=%s" % (a["proxy"], a["deleg"])))(get("new_on", NEW, ON)))
chk("Y7 the readers write nothing: no row changed on the copy with 'msgs' on (the queue caught)",
    lambda: (lambda a: (a["changes"] == 0, "changes=%s" % a["changes"]))(get("new_on", NEW, ON)))
chk("Y8 never a number in a message", lambda: (lambda a: (not re.search(r"\d{10}", json.dumps(a["D"] + a["E"] + a["Gq"], ensure_ascii=False)), ""))(get("new_on", NEW, ON)))
shutil.rmtree(TMP, ignore_errors=True)
if CONTROL:
    print("CONTROL: %d/%d went red as they must -- %s" % (len(red), n[1], "; ".join(x.split()[0] for x in red)))
else:
    print("S1170 walk %d/%d" % (n[0], n[1]))
