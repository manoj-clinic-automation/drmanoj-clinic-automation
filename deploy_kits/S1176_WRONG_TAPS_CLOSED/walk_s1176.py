#!/usr/bin/env python3
# walk_s1176.py NEWDIR OLDDIR COPYDB KITDIR [--control] -- kit S1176_WRONG_TAPS_CLOSED. Each run on a fresh copy of COPYDB in its own python:
# NEWDIR (the kit laid over) beside OLDDIR (the live files, S1175 on). (1) The Hub's arrived panel for EVERY order line, off and on, against
# an ORACLE (the live panel, and Settled where the raw record of a line the book does not hold reads nothing came, or the book reads it
# came from another dealer on a Marg bill). (2) The data step KITDIR/s1176_close.py: --check writes nothing; --apply changes only its seven
# lines, each closed 'never came' with an audit row, and the order book computed after reads them dropped; --undo puts every field back;
# a line not as expected refuses the whole step. Last line "S1176 walk N/M" or "CONTROL: R/M went red as they must". No phone number.
import html, json, os, re, sqlite3, subprocess, sys, tempfile, datetime as dt, shutil
NEW, OLD, DB, KIT = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
CONTROL = "--control" in sys.argv
TMP = tempfile.mkdtemp(prefix="w1176_")
SEVEN = [31, 174, 245, 269, 364, 365, 366]
PROBE = r'''
import json, os, sys, sqlite3, datetime as dt
sys.path.insert(0, os.getcwd())
args = sys.argv[1:]
import hub_panels as H
if "boom" in args:
    import order_due_book as DB
    def _b(*a, **k): raise RuntimeError("forced")
    DB.book_at = _b
con = sqlite3.connect(os.environ["FINANCE_DB"])
c0 = con.total_changes
out = dict(kit=getattr(H, "KIT_S1176", None), p={})
for (i,) in con.execute("SELECT id FROM purchase_order_line ORDER BY id").fetchall():
    out["p"][str(i)] = H._panel_arrived(con, i)
out["changes"] = con.total_changes - c0
if "book" in args:
    import order_book as OB
    B = OB.build(con, now=dt.datetime.now(), assets=False)
    out["book"] = {str(x["line_id"]): [x.get("state"), str(x.get("reason") or "")] for x in B["lines"]}
print("JSON" + json.dumps(out, ensure_ascii=False, default=str))
'''
n = [0, 0]; red = []
NOW = dt.datetime.now().replace(microsecond=0)
def _q(sql, a=(), db=None):
    c = sqlite3.connect("file:%s?mode=ro" % (db or DB), uri=True); r = c.execute(sql, a).fetchall(); c.close(); return r
LIVE = [p.strip() for p in str((_q("SELECT value FROM setting WHERE key='book.pages'") or [[""]])[0][0] or "").split(",") if p.strip()]
OFFP = [p for p in LIVE if p.lower() != "panel"]
ONP = OFFP + ["panel"]
BOOK = {int(r[0]): (str(r[1] or ""), str(r[2] or "")) for r in _q("SELECT line_id, state, reason FROM order_book_line")}
RAW = {int(r[0]): r[1:] for r in _q("SELECT id, supplied, short, missing, arrived_by, arrived_at, billed_bill_no FROM purchase_order_line")}
def setup(pages, run_at, extra=()):
    return ["UPDATE setting SET value='%s' WHERE key='book.pages'" % ",".join(pages),
            "UPDATE order_book_run SET at='%s' WHERE id=(SELECT MAX(id) FROM order_book_run)" % run_at.strftime("%Y-%m-%dT%H:%M:%S")] + list(extra)
FRESH10 = NOW - dt.timedelta(minutes=10)
OFF = setup(OFFP, FRESH10); ON = setup(ONP, FRESH10); STALE = setup(ONP, NOW - dt.timedelta(hours=12))
_k = [0]
def fresh(sql):
    _k[0] += 1
    p = os.path.join(TMP, "c%d.db" % _k[0])
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); d = sqlite3.connect(p); s.backup(d); s.close()
    for q in sql:
        d.execute(q)
    d.commit(); d.close(); return p
def run(folder, sql=None, extra=(), db=None):
    env = dict(os.environ, FINANCE_DB=db or fresh(sql), PYTHONHASHSEED="0")
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", PROBE] + list(extra), cwd=folder, env=env, capture_output=True, text=True, timeout=900)
    j = [x for x in r.stdout.splitlines() if x.startswith("JSON")]
    if not j:
        raise RuntimeError(re.sub(r"\d{10}", "##########", (r.stderr or r.stdout)[-400:]))
    return json.loads(j[-1][4:])
def step(db, mode, folder=None):
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.join(KIT, "s1176_close.py"), db, mode], cwd=folder or NEW, capture_output=True, text=True, timeout=600)
    return r.returncode, (r.stdout + r.stderr)
def lines(db):
    return {int(r[0]): tuple(r[1:]) for r in _q("SELECT id, supplied, short, missing, arrived_by, arrived_at, billed_qty, billed_bill_no FROM purchase_order_line", db=db)}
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
    return sorted((k for k in set(a["p"]) | set(b["p"]) if a["p"].get(k) != b["p"].get(k)), key=int)
R = {}
def get(tag, folder, sql, extra=()):
    if tag not in R:
        R[tag] = run(folder, sql, extra)
    return R[tag]
def dm(s):
    s = str(s or "")[:10]
    return "%s-%s" % (s[8:10], s[5:7]) if len(s) == 10 else s
def expect(lid, live):
    r = RAW.get(lid)
    if r is None or str(r[5] or "").strip():
        return live
    b = BOOK.get(lid)
    if b is None:
        if r[0] is not None and int(r[0] or 0) == 0 and (int(r[1] or 0) or int(r[2] or 0)):
            w = ("you marked it never came on %s" % dm(r[4])) if r[3] == "owner:never_came" else ("nothing came — marked by %s on %s" % (r[3] or "staff", dm(r[4])))
            return '<div class="hp"><div class="ok">Settled: %s</div></div>' % html.escape(w)
        return live
    if b[0] == "came" and b[1].startswith("came from ") and " instead -- bill " in b[1]:
        return '<div class="hp"><div class="ok">Settled: %s</div></div>' % html.escape(b[1])
    return live
chk("W1 'panel' off: every order line's arrived panel exactly as the live file (S1175) draws it",
    lambda: (lambda a, b: (not diff(a, b), "differ: %s" % diff(a, b)[:8]))(get("new_off", NEW, OFF), get("old_off", OLD, OFF)))
def w2():
    a, b = get("new_on", NEW, ON), get("old_on", OLD, ON)
    bad = [k for k in b["p"] if a["p"].get(k) != expect(int(k), b["p"][k])]
    return (not bad, "not as the oracle on lines %s" % bad[:8])
chk("W2 'panel' on: every panel = the oracle (the live panel; Settled where nothing came on a line the book does not hold, or it came from another dealer on a Marg bill)", w2)
def w3():
    a, b = get("new_on", NEW, ON), get("old_on", OLD, ON)
    for k in diff(a, b):
        print("     line %s: %s" % (k, re.sub(r"<[^>]+>", "", a["p"][k])[:150]))
    return (True, "")
chk("W3 side by side, 'panel' on against the live file (each changed panel printed above)", w3)
def w4():
    a, b = get("new_on", NEW, ON), get("old_on", OLD, ON)
    took = [k for k in b["p"] if "Settled:" in b["p"][k] and a["p"][k] != b["p"][k]]
    return (not took, "a settled panel changed on %s" % took[:8])
chk("W4 one way only: every panel the live file draws as settled is drawn exactly as before", w4)
chk("W5 a stale book with 'panel' on: every panel exactly as the live file",
    lambda: (lambda a, b: (not diff(a, b), "differ: %s" % diff(a, b)[:8]))(run(NEW, STALE), run(OLD, STALE)))
chk("W6 the book's freshness reader failing: every panel exactly as the live file's own fallback",
    lambda: (lambda a, b: (not diff(a, b), "differ: %s" % diff(a, b)[:8]))(run(NEW, ON, ("boom",)), run(OLD, ON, ("boom",))))
def w7():
    d = fresh(ON); before = lines(d)
    rc, o = step(d, "--check")
    named = sorted(int(x) for x in re.findall(r"(?:^|\| )(\d+) ", o.split("S1176 lines: ", 1)[-1]))
    return (rc == 0 and named == SEVEN and lines(d) == before, "rc=%s named=%s out=%s" % (rc, named, o[-200:]))
chk("W7 the data step's check names exactly the seven lines of his ruling and writes nothing", w7)
W8 = {}
def w8():
    d = fresh(ON); before = lines(d)
    rc, o = step(d, "--apply"); after = lines(d)
    ch = sorted(k for k in before if before[k] != after[k])
    ok_f = all(after[k][0] == 0 and after[k][1] == 1 and after[k][3] == "owner:never_came" for k in SEVEN)
    aud = _q("SELECT COUNT(*) FROM order_s927_audit WHERE action='s927_never_came'", db=d)[0][0] if _q("SELECT 1 FROM sqlite_master WHERE name='order_s927_audit'", db=d) else None
    W8.update(db=d, before=before)
    return (rc == 0 and ch == SEVEN and ok_f, "rc=%s changed=%s fields_ok=%s audit=%s out=%s" % (rc, ch, ok_f, aud, o[-200:]))
chk("W8 --apply: only the seven lines change, each closed 'never came' (supplied 0, short 1, his word) through the panel's own write", w8)
def w9():
    a = run(NEW, extra=("book",), db=W8["db"])
    bk = {k: a["book"].get(str(k)) for k in SEVEN if str(k) in a["book"]}
    bad = {k: v for k, v in bk.items() if not (v[0] == "dropped" and v[1].startswith("never came"))}
    p31 = re.sub(r"<[^>]+>", "", a["p"]["31"])
    return (not bad and len(bk) == 6 and p31.startswith("Settled: you marked it never came on"), "book %s / line 31 %s" % (bad or bk, p31[:80]))
chk("W9 after --apply the order book reads the six it holds dropped 'never came', and line 31 (before the book) reads Settled", w9)
def w10():
    d = W8["db"]; rc, o = step(d, "--undo")
    return (rc == 0 and lines(d) == W8["before"], "rc=%s out=%s" % (rc, o[-200:]))
chk("W10 --undo puts every field of the seven back exactly", w10)
def w11():
    d = fresh(ON + ["UPDATE purchase_order_line SET billed_bill_no='T1176' WHERE id=174"]); before = lines(d)
    rc, o = step(d, "--apply")
    return (rc == 2 and "REFUSED" in o and "174" in o and lines(d) == before, "rc=%s out=%s" % (rc, o[-200:]))
chk("W11 a line no longer as expected (a Marg bill now on FLACORT 6): the whole step refused, nothing written, the line named", w11)
def w13():
    s = ON + ["UPDATE purchase_order_line SET billed_bill_no='T1176' WHERE id=77"]
    a, b = run(NEW, s), run(OLD, s)
    return (a["p"]["77"] == b["p"]["77"] and "Settled: Marg bill T1176" in a["p"]["77"], re.sub(r"<[^>]+>", "", a["p"]["77"])[:120])
chk("W13 made up: a line Marg's raw match billed (POWERGESIC 100 given a bill) keeps the live panel's own words, never the book's", w13)
def w14():
    s = ON + ["UPDATE order_book_line SET reason='came from GUNINA PHARMACEUTICALS PVT LTD instead -- scan B-0001 21-11' WHERE line_id=298"]
    a, b = run(NEW, s), run(OLD, s)
    return (a["p"]["298"] == b["p"]["298"] and "Settled:" not in a["p"]["298"], re.sub(r"<[^>]+>", "", a["p"]["298"])[:120])
chk("W14 made up: 'came from another dealer' with no Marg bill in the book's words (a scan only) is NOT settled -- the live panel", w14)
chk("W12 the panel writes nothing; this file is S1176's", lambda: (lambda a: (a["changes"] == 0 and a["kit"] == "S1176_WRONG_TAPS_CLOSED", "changes=%s kit=%s" % (a["changes"], a["kit"])))(get("new_on", NEW, ON)))
shutil.rmtree(TMP, ignore_errors=True)
if CONTROL:
    print("CONTROL: %d/%d went red as they must -- %s" % (len(red), n[1], "; ".join(x.split()[0] for x in red)))
else:
    print("S1176 walk %d/%d" % (n[0], n[1]))
