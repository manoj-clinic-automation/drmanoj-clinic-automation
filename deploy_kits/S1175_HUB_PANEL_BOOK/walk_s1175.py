#!/usr/bin/env python3
# walk_s1175.py NEWDIR OLDDIR COPYDB [--control] -- kit S1175_HUB_PANEL_BOOK. Each run on a fresh copy of COPYDB in its own python: NEWDIR
# (the kit laid over) beside OLDDIR (the live files). The Hub's arrived panel (hub_panels._panel_arrived) is drawn for EVERY order line the
# book holds plus every order line it does not, and the folded old-lines panel. ORACLE = the live panel and the book's row, judged here
# independently: raw-billed -> as live; book bill -> "Settled: Marg bill N"; book dropped / out of stock -> "Settled: <reason>"; else the
# live panel with its head reading the book's reason. The copy's book.pages is the live value (with or without 'panel') and its book's
# newest run 10 minutes before now. Last line "S1175 walk N/M" or "CONTROL: R/M went red as they must". Prints no phone number.
import html, json, os, re, sqlite3, subprocess, sys, tempfile, datetime as dt, shutil
NEW, OLD, DB = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv
TMP = tempfile.mkdtemp(prefix="w1175_")
PROBE = r'''
import json, os, sys, sqlite3
sys.path.insert(0, os.getcwd())
args = sys.argv[1:]
import hub_panels as H
if "boom" in args:
    import order_due_book as DB
    def _b(*a, **k): raise RuntimeError("forced")
    DB.book_at = _b
con = sqlite3.connect(os.environ["FINANCE_DB"])
c0 = con.total_changes
ids = [int(r[0]) for r in con.execute("SELECT id FROM purchase_order_line ORDER BY id")]
out = dict(kit=getattr(H, "KIT_S1175", None), p={})
for i in ids:
    out["p"][str(i)] = H._panel_arrived(con, i)
try:
    out["old"] = H.panel(con, "arrived_old", "", "manoj")
except Exception as e:
    out["old"] = "ERR %r" % (e,)
out["changes"] = con.total_changes - c0
print("JSON" + json.dumps(out, ensure_ascii=False, default=str))
'''
n = [0, 0]; red = []
NOW = dt.datetime.now().replace(microsecond=0)
def _q(sql, a=()):
    c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); r = c.execute(sql, a).fetchall(); c.close(); return r
LIVE = [p.strip() for p in str((_q("SELECT value FROM setting WHERE key='book.pages'") or [[""]])[0][0] or "").split(",") if p.strip() and p.strip().lower() != "panel"]
BOOK = {int(r[0]): (str(r[1] or ""), str(r[2] or ""), str(r[3] or "").strip()) for r in _q("SELECT line_id, state, reason, bill_no FROM order_book_line")}
RAWB = {int(r[0]): str(r[1] or "").strip() for r in _q("SELECT id, billed_bill_no FROM purchase_order_line")}
def setup(pages, run_at, extra=()):
    return ["UPDATE setting SET value='%s' WHERE key='book.pages'" % ",".join(pages),
            "UPDATE order_book_run SET at='%s' WHERE id=(SELECT MAX(id) FROM order_book_run)" % run_at.strftime("%Y-%m-%dT%H:%M:%S")] + list(extra)
FRESH10 = NOW - dt.timedelta(minutes=10)
OFF = setup(LIVE, FRESH10); ON = setup(LIVE + ["panel"], FRESH10); STALE = setup(LIVE + ["panel"], NOW - dt.timedelta(hours=12))
_k = [0]
def fresh(sql):
    _k[0] += 1
    p = os.path.join(TMP, "c%d.db" % _k[0])
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); d = sqlite3.connect(p); s.backup(d); s.close()
    for q in sql:
        d.execute(q)
    d.commit(); d.close(); return p
def run(folder, sql, extra=()):
    env = dict(os.environ, FINANCE_DB=fresh(sql), PYTHONHASHSEED="0")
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
def diff(a, b):
    d = sorted((k for k in set(a["p"]) | set(b["p"]) if a["p"].get(k) != b["p"].get(k)), key=int)
    return d + (["old-lines panel"] if a["old"] != b["old"] else [])
R = {}
def get(tag, folder, sql, extra=()):
    if tag not in R:
        R[tag] = run(folder, sql, extra)
    return R[tag]
def expect(lid, live_html):
    b = BOOK.get(lid)
    if b is None or RAWB.get(lid):
        return live_html
    st, why, bno = b
    if bno:
        return '<div class="hp"><div class="ok">Settled: Marg bill %s carries it now.</div></div>' % html.escape(bno)
    if st in ("dropped", "out_of_stock"):
        return '<div class="hp"><div class="ok">Settled: %s</div></div>' % html.escape(why or st.replace("_", " "))
    if not why:
        return live_html
    i = live_html.find("counted as arrived ")
    j = live_html.find(" · Marg stock today", i)
    return live_html if i < 0 or j < 0 else live_html[:i] + "the order book: %s" % html.escape(why) + live_html[j:]
chk("P1 'panel' off (book.pages as live): every order line's arrived panel and the old-lines panel exactly as the live file draws them",
    lambda: (lambda a, b: (not diff(a, b), "differ: %s" % diff(a, b)[:8]))(get("new_off", NEW, OFF), get("old_off", OLD, OFF)))
def p2():
    a, b = get("new_on", NEW, ON), get("old_off", OLD, OFF)
    bad = [k for k in b["p"] if a["p"].get(k) != expect(int(k), b["p"][k])]
    return (not bad, "not as the book says on lines %s" % bad[:8])
chk("P2 'panel' on: every line's panel = the oracle (raw-billed as live; the book's bill / drop / out of stock settles it; else its head from the book)", p2)
def p3():
    a, b = get("new_on", NEW, ON), get("old_off", OLD, OFF)
    import collections
    c = collections.Counter()
    for k in b["p"]:
        x, y = b["p"][k], a["p"][k]
        if x == y:
            continue
        kind = "settled by the book's Marg bill" if "Settled: Marg bill" in y else ("settled by the book's drop / out of stock" if "Settled:" in y else "head from the book")
        c[kind] += 1
    for k, v in sorted(c.items()):
        print("     %-44s %d" % (k, v))
    print("     old-lines panel %s" % ("same" if a["old"] == b["old"] else "differs"))
    return (True, "")
chk("P3 side by side, 'panel' on against the live file (the kinds of change counted above -- read, not judged here)", p3)
def p4():
    a, b = get("new_on", NEW, ON), get("old_off", OLD, OFF)
    took = [k for k in b["p"] if "Settled:" in b["p"][k] and a["p"][k] != b["p"][k]]
    return (not took, "a settled panel changed on %s" % took[:8])
chk("P4 one way only: every panel the live file draws as settled is drawn exactly as before (S1075's 'came instead' undo included)", p4)
def p5():
    a, b = get("new_on", NEW, ON), get("old_off", OLD, OFF)
    bad = [k for k in b["p"] if int(k) not in BOOK and a["p"][k] != b["p"][k]]
    return (not bad, "lines the book does not hold changed: %s" % bad[:8])
chk("P5 a line the book does not hold: its panel exactly as before", p5)
chk("P6 a stale book (newest run 12 h ago) with 'panel' on: every panel exactly as the live file",
    lambda: (lambda a, b: (not diff(a, b), "differ: %s" % diff(a, b)[:8]))(run(NEW, STALE), get("old_off", OLD, OFF)))
chk("P7 the book's freshness reader failing with 'panel' on: every panel exactly as the live file, no fault reaches the Hub",
    lambda: (lambda a, b: (not diff(a, b), "differ: %s" % diff(a, b)[:8]))(run(NEW, ON, ("boom",)), get("old_off", OLD, OFF)))
def p8():
    a, b = get("new_on", NEW, ON), get("old_off", OLD, OFF)
    keep = [k for k in b["p"] if "Ask Amir to enter it" in a["p"][k] and "Ask Amir to enter it" not in b["p"][k]]
    lost = [k for k in a["p"] if "Ask Amir to enter it" in b["p"][k] and "Ask Amir to enter it" not in a["p"][k]
            and not a["p"][k].startswith('<div class="hp"><div class="ok">Settled:')]
    return (not keep and not lost, "buttons appeared %s / lost without settling %s" % (keep[:5], lost[:5]))
chk("P8 the buttons: a panel the book does not settle keeps every button (S1075's four); none appears where it was not", p8)
chk("P9 the panel writes nothing: no row changed on the copy with 'panel' on",
    lambda: (lambda a: (a["changes"] == 0 and a["kit"] == "S1175_HUB_PANEL_BOOK", "changes=%s kit=%s" % (a["changes"], a["kit"])))(get("new_on", NEW, ON)))
def p10():
    a = get("new_on", NEW, ON)
    bills = sorted({b[2] for b in BOOK.values() if b[2]} | {v for v in RAWB.values() if v}, key=len, reverse=True)
    s = json.dumps(a["p"], ensure_ascii=False)
    for x in bills:
        s = s.replace(x, "")
    return (not re.search(r"\d{10}", s), "a ten-digit run outside a Marg bill number")
chk("P10 never a ten-digit number on a panel outside a Marg bill number (a dealer's bill number may be long)", p10)
shutil.rmtree(TMP, ignore_errors=True)
if CONTROL:
    print("CONTROL: %d/%d went red as they must -- %s" % (len(red), n[1], "; ".join(x.split()[0] for x in red)))
else:
    print("S1175 walk %d/%d" % (n[0], n[1]))
