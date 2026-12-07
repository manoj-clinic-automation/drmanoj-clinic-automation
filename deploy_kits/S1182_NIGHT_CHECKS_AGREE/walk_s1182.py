#!/usr/bin/env python3
# walk_s1182.py NEWDIR OLDDIR COPYDB [--control] -- kit S1182_NIGHT_CHECKS_AGREE. Each probe in its own python on its own copy of the data:
# the nightly check's order-book part (data_doctor.b_book) and O1 (o_false_carry), and order_track.carry_pass, from NEWDIR (the kit laid over)
# beside OLDDIR (the live files). ORACLES from the tables alone: an I-8 order stays named only when the record's waiting units + the book's
# rest pass the units ordered; the carries to close are the open ones whose book line reads came / dropped. Made-up cases: a real double
# count (a waiting entry the size of the whole order on an open line) must still be named, with its units; a carry on a line out of stock
# stays open. Last line "S1182 walk N/M" or "CONTROL: R/M went red as they must". Prints no phone number.
import json, os, re, sqlite3, subprocess, sys, tempfile, shutil, datetime as dt
NEW, OLD, DB = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv
TMP = tempfile.mkdtemp(prefix="w1182_")
PROBE = r'''
import json, os, sys, sqlite3, datetime as dt
sys.path.insert(0, os.getcwd())
a = sys.argv[1:]
c = sqlite3.connect(os.environ["FINANCE_DB"], timeout=60)
if os.environ.get("W_PAGES") is not None:
    c.execute("UPDATE setting SET value=? WHERE key='book.pages'", (os.environ["W_PAGES"],)); c.commit()
at = dt.datetime.fromisoformat(str(c.execute("SELECT at FROM order_book_run ORDER BY id DESC LIMIT 1").fetchone()[0])[:19])
now = at + dt.timedelta(minutes=5)
if "stale" in a:
    now = at + dt.timedelta(hours=12)
import order_track as OT, data_doctor as D
if "boom" in a and hasattr(OT, "s1182_settled"):
    def _b(*x, **k): raise RuntimeError("forced")
    OT.s1182_settled = _b
out = {}
if "direct" in a:                                              # the kit's close alone, on made-up carries the live pass would also touch
    out["n"] = OT.s1182_close(c, now) if hasattr(OT, "s1182_close") else None
    out["carry"] = [list(r) for r in c.execute("SELECT id, from_line_id, done_at IS NOT NULL, dropped_by FROM order_carry ORDER BY id")]
elif "carry" in a:
    r1 = OT.carry_pass(c, now)
    r2 = OT.carry_pass(c, now)
    out["pass"] = [r1, r2]
    out["carry"] = [list(r) for r in c.execute("SELECT id, from_line_id, done_at IS NOT NULL, dropped_by FROM order_carry ORDER BY id")]
    out["audit"] = c.execute("SELECT COUNT(*) FROM purchase_audit WHERE action='s1182_carry_closed'").fetchone()[0] if c.execute("SELECT 1 FROM sqlite_master WHERE name='purchase_audit'").fetchone() else -1
c.row_factory = sqlite3.Row
out["b"] = [list(f) for f in D.b_book(c)]
out["o1"] = [list(f) for f in D.o_false_carry(c)]
print("JSON" + json.dumps(out))
'''
def run(d, db, *args, **env):
    e = dict(os.environ, FINANCE_DB=db, PYTHONHASHSEED="0", TZ="Asia/Kolkata", PYTHONDONTWRITEBYTECODE="1", **env)
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", PROBE] + list(args), cwd=d, env=e, capture_output=True, text=True, timeout=900)
    for ln in p.stdout.splitlines():
        if ln.startswith("JSON"):
            return json.loads(ln[4:])
    return {"ERR": (p.stderr or p.stdout)[-400:]}
def copy(tag, fn=None):
    p = os.path.join(TMP, tag + ".db")
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); t = sqlite3.connect(p); s.backup(t); s.close()
    if fn:
        fn(t); t.commit()
    t.close()
    return p
R = []
def check(n, ok, what):
    R.append(bool(ok)); print(("ok   " if ok else "FAIL ") + n + " " + str(what)[:400])
def i8(fs):
    return sorted((f[2], re.match(r"I-8: order (\d+)", f[3]).group(1)) for f in fs if f[0] == "ORDER_AGREE" and str(f[3]).startswith("I-8: order "))
def units(con, item, oid):
    """oracle from the tables: (record, way, ordered) of the book's lines of order oid named `item`'s words."""
    ls = con.execute("SELECT line_id, packs, pack_size, came_packs, state, item FROM order_book_line WHERE order_id=?", (int(oid),)).fetchall()
    fold = lambda s: re.sub(r"[^A-Z0-9]", "", str(s or "").upper())
    ls = [l for l in ls if fold(l[5]) == fold(item)]
    ids = {int(l[0]) for l in ls}
    ordered = sum(float(l[1] or 0) * max(1, int(l[2] or 1)) for l in ls)
    way = sum(max(0.0, float(l[1] or 0) - float(l[3] or 0)) * max(1, int(l[2] or 1)) for l in ls if l[4] in ("on_the_way", "still_to_come"))
    rec = 0.0
    for (wj,) in con.execute("SELECT waiting_json FROM stock_of_record WHERE waiting_units>0"):
        for w in json.loads(wj or "[]"):
            if int(w.get("line_id") or 0) in ids:
                rec += float(w.get("units") or 0)
    return rec, way, ordered, ids
try:
    c0 = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    base = str(c0.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone()[0] or "")
    words = [w.strip() for w in base.split(",") if w.strip()]
    on = ",".join(words if "carry" in words else words + ["carry"])
    off = ",".join(w for w in words if w != "carry")
    newd = OLD if CONTROL else NEW
    A = run(OLD, copy("a"), W_PAGES=on); B = run(newd, copy("b"), W_PAGES=on)
    # made-up double count: the open line of the newest order with a waiting entry gets a second entry the size of the whole line
    dbl = None
    for (item, wj) in c0.execute("SELECT item, waiting_json FROM stock_of_record WHERE waiting_units>0 ORDER BY item"):
        for w in json.loads(wj or "[]"):
            l = c0.execute("SELECT line_id, order_id, packs, pack_size, state FROM order_book_line WHERE line_id=?", (int(w.get("line_id") or 0),)).fetchone()
            if l and l[4] in ("on_the_way", "still_to_come"):
                dbl = (item, int(l[0]), int(l[1]), float(l[2] or 0) * max(1, int(l[3] or 1)))
    if dbl is None:                                               # no live part delivery: make one on the newest open line
        l = c0.execute("SELECT line_id, order_id, packs, pack_size, item FROM order_book_line WHERE state IN ('on_the_way','still_to_come') ORDER BY at DESC LIMIT 1").fetchone()
        dbl = (l[4], int(l[0]), int(l[1]), float(l[2] or 0) * max(1, int(l[3] or 1)))
    def mk_dbl(t):
        r = t.execute("SELECT waiting_json, waiting_units FROM stock_of_record WHERE item=?", (dbl[0],)).fetchone()
        ws = json.loads((r[0] if r else None) or "[]") + [dict(line_id=dbl[1], kind="scan", units=dbl[3], stamp="B-WALK", state="scan_not_in_marg")]
        if r:
            t.execute("UPDATE stock_of_record SET waiting_json=?, waiting_units=? WHERE item=?", (json.dumps(ws), float(r[1] or 0) + dbl[3], dbl[0]))
        else:
            raise SystemExit("walk: no record row for %s" % dbl[0])
    Dn = run(newd, copy("d", mk_dbl), W_PAGES=on)
    # made-up open carries on lines the book reads open (on the way / still to come / out of stock): the ones the live file's own pass keeps
    # open are the case -- the kit must leave them exactly as the live file does
    cands = c0.execute("SELECT l.line_id, l.order_id, l.vendor, l.sn, l.item, l.state FROM order_book_line l WHERE l.state IN ('out_of_stock','still_to_come','on_the_way') "
                       "AND l.line_id NOT IN (SELECT from_line_id FROM order_carry) ORDER BY l.at DESC LIMIT 40").fetchall()
    def mk_c(rows):
        def f(t):
            for x in rows:
                t.execute("INSERT INTO order_carry (vendor, supplier_norm, item, from_order_id, from_line_id, qty, pack_size, reason, at) VALUES (?,?,?,?,?,?,?,?,?)",
                          (x[2], x[3], x[4], x[1], x[0], 1, 1, "marg_short", "2026-12-07T10:00:00"))
        return f
    stcs = list(cands[:10]); stc = stcs[0]
    mk_stc = mk_c(stcs)
    Dc = run(newd, copy("dc", mk_stc), "direct", W_PAGES=on)
    Ac = run(OLD, copy("ac"), "carry", W_PAGES=on); Bc = run(newd, copy("bc"), "carry", W_PAGES=on)
    Ao = run(OLD, copy("ao"), "carry", W_PAGES=off); Bo = run(newd, copy("bo"), "carry", W_PAGES=off)
    As = run(OLD, copy("as"), "carry", "stale", W_PAGES=on); Bs = run(newd, copy("bs"), "carry", "stale", W_PAGES=on)
    F = run(newd, copy("f"), "carry", "boom", W_PAGES=on)
    for X in (A, B, Dn, Ac, Bc, Ao, Bo, As, Bs, F):
        if "ERR" in X:
            print("     probe:", X["ERR"][-300:])
    # W1 I-8 by units (oracle from the tables)
    exp = []
    for item, oid in i8(A.get("b") or []):
        rec, way, ordered, _ids = units(c0, item, oid)
        if not (ordered > 0 and rec + way <= ordered + 1e-6):
            exp.append((item, oid))
    check("W1", i8(B.get("b") or []) == sorted(exp), "I-8 named: live %d -> %d (expected %d: %s)" % (len(i8(A.get("b") or [])), len(i8(B.get("b") or [])), len(exp), " ".join("%s/o%s" % e for e in exp) or "none"))
    rest = lambda fs: [f for f in fs if not (f[0] == "ORDER_AGREE" and str(f[3]).startswith("I-8: order "))]
    check("W2", rest(A.get("b") or []) == rest(B.get("b") or []) and "b" in A, "every other order-book finding unchanged (%d)" % len(rest(A.get("b") or [])))
    di = [f for f in Dn.get("b") or [] if f[0] == "ORDER_AGREE" and str(f[3]).startswith("I-8: order %d " % dbl[2]) and "> ordered" in f[3]]
    check("W3", len(di) >= 1, "a made-up double count (%s, line %d, +%g units) is still named with its units: %s" % (dbl[0], dbl[1], dbl[3], (di[0][3][-80:] if di else "NOT NAMED")))
    # W4-W6 the carries
    def opn(X): return {r[0]: r for r in X.get("carry") or [] if not r[2] and r[3] is None}
    con_st = {int(r[0]): r[1] for r in c0.execute("SELECT line_id, state FROM order_book_line")}
    shut = sorted(cid for cid, r in opn(Ac).items() if con_st.get(int(r[1] or 0)) in ("came", "dropped"))
    nb = opn(Bc)
    check("W4", shut and all(cid not in nb for cid in shut) and all(dict((r[0], r) for r in Bc.get("carry") or [])[cid][3] == "book_" + con_st[int(dict((r[0], r) for r in Bc.get("carry") or [])[cid][1])] for cid in shut),
          "carries the book reads came/dropped closed: %s -> open after %d (dropped_by book_<state>)" % (" ".join("c%d" % x for x in shut) or "none", len([x for x in shut if x in nb])))
    rd = {r[0]: r for r in Dc.get("carry") or []}
    mine = [r for r in rd.values() if int(r[1] or 0) in {int(x[0]) for x in stcs}]
    bad = [r for r in rd.values() if str(r[3] or "").startswith("book_") and con_st.get(int(r[1] or 0)) not in ("came", "dropped")]
    check("W5", Dc.get("n") == len(shut) and len(mine) == len(stcs) and all(r[3] is None and not r[2] for r in mine) and not bad
          and set(nb) == set(opn(Ac)) - set(shut),
          "the close alone on %d made-up carries of lines the book reads open (first: %s '%s', line %s): closed %s (= the %d settled), the made-up ones left open, %d wrongly closed"
          % (len(stcs), stc[4], stc[5], stc[0], Dc.get("n"), len(shut), len(bad)))
    check("W6", Bc.get("audit") == len(shut) and (Bc.get("pass") or [{}, {}])[1].get("s1182") in (None, 0), "audited once each (%s); the second pass closes nothing more (one way)" % Bc.get("audit"))
    check("W7", Ao.get("carry") == Bo.get("carry") and Ao.get("pass") == Bo.get("pass"), "'carry' off: the carries as the live file's")
    check("W8", As.get("carry") == Bs.get("carry") and "ERR" not in Bs, "a stale book: the carries as the live file's")
    check("W9", F.get("carry") == Ac.get("carry")[:len(F.get("carry") or [])] if False else F.get("carry") == run(OLD, copy("fo"), "carry", W_PAGES=on).get("carry"), "a fault in the close (forced): the carries as the live file's")
    o1 = [f for f in Bc.get("o1") or []]
    check("W10", not [f for f in o1 if f[0] == "FALSE_CARRY"] and len(Ac.get("o1") or []) >= len(shut), "the nightly O1 after the pass: FALSE_CARRY %d -> %d" % (len(Ac.get("o1") or []), len(o1)))
finally:
    shutil.rmtree(TMP, ignore_errors=True)
n = len(R); ok = sum(R)
if CONTROL:
    print("CONTROL: %d/%d went red as they must" % (n - ok, n))
else:
    print("S1182 walk %d/%d" % (ok, n))
