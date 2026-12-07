#!/usr/bin/env python3
# walk_s1179.py NEWDIR OLDDIR COPYDB [--control] -- kit S1179_SHORT_REORDER. Each probe in its own python on its own copy of COPYDB:
# NEWDIR (the kit laid over) beside OLDDIR (the live files). Today: word off = the live files (his page, Darpan's print rows, the duty rows,
# nothing written). Tomorrow (the book rebuilt for tomorrow 01:00 on a copy): ORACLE from order_book_line / order_book_event /
# order_s778_again by SQL here -- every line short on a Marg bill, window over, not re-ordered since, not held, window ended on/after
# short.since: written once, quantity = ordered - Marg's billed; nothing else written; a second pass writes nothing; his page names each;
# the print marks each PURANA. Made-up: another dealer billed a twice-short medicine -> it moves there; a held medicine -> not written;
# a fault in the reader -> nothing written. Last line "S1179 walk N/M" or "CONTROL: R/M went red as they must". Prints no phone number.
import json, os, re, sqlite3, subprocess, sys, tempfile, shutil, datetime as dt
NEW, OLD, DB = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv
TMP = tempfile.mkdtemp(prefix="w1179_")
SPINE = os.environ.get("SPINE_DB", "")
PROBE = r'''
import json, os, sys, sqlite3, re, datetime as dt
sys.path.insert(0, os.getcwd())
a = sys.argv[1:]
db = os.environ["FINANCE_DB"]; c = sqlite3.connect(db, timeout=60)
now = dt.datetime.fromisoformat(os.environ["WALK_NOW"])
out = {}
def pages(v): c.execute("UPDATE setting SET value=? WHERE key='book.pages'", (v,)); c.commit()
for q in json.loads(os.environ.get("W_SQL0", "[]")):
    c.execute(q[0], q[1]); c.commit()
if "rebuild" in a:
    import order_book as OB
    B = OB.build(c, now=now, spine_path=os.environ.get("SPINE_DB") or None); OB.write(c, B)
    c.execute("UPDATE order_book_run SET at=? WHERE id=(SELECT MAX(id) FROM order_book_run)", ((now - dt.timedelta(minutes=10)).isoformat(timespec="seconds"),)); c.commit()
if os.environ.get("W_PAGES") is not None:
    pages(os.environ["W_PAGES"])
if os.environ.get("W_SINCE"):
    c.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('short.since', ?, 'walk')", (os.environ["W_SINCE"],)); c.commit()
for q in json.loads(os.environ.get("W_SQL", "[]")):
    c.execute(q[0], q[1]); c.commit()
if "pick" in a or "engine" in a:
    import order_rules as OR, order_s778 as S7
    c.row_factory = sqlite3.Row
    P = OR.plan(c, now.date())
    L = [(sn, x) for sn, v in (P.get("vendors") or {}).items() for x in (v.get("lines") or []) if int(x.get("qty") or 0) > 0]
    if "pick" in a:
        lo = (now.date() - dt.timedelta(days=12)).isoformat()
        for sn, x in L:
            if not c.execute("SELECT 1 FROM purchase_order_line l JOIN purchase_order o ON o.id=l.order_id WHERE substr(o.created_at,1,10)>=? AND UPPER(l.item)=UPPER(?)", (lo, x["item"])).fetchone():
                out["pick"] = [sn, x["item"], int(x["qty"]), int(x.get("pack_size") or 1)]
                break
    else:
        want = json.loads(os.environ["W_WANT"])
        E = {}
        for ref, sn, item in want:
            fs = S7.forms(c, item, sn)
            hit = [x for s2, x in L if s2 == sn and S7.norm(x["item"]) in fs]
            E[ref] = int(hit[0]["qty"]) if hit else 0
        out["engine"] = E
    c.row_factory = None
if "boom" in a:
    import order_short as SH
    def _b(*x, **k): raise RuntimeError("forced")
    SH._plan = _b
if "write" in a:
    import order_flow_due as FD
    r = FD.write(db, now)
    out["due_rows"] = sorted([list(x) for x in c.execute("SELECT duty, n, ids FROM order_flow_due")])
    out["short_n"] = r.get("short")
out["again"] = [list(x) for x in c.execute("SELECT ref, supplier_norm, item, qty, kind, by, from_sn FROM order_s778_again WHERE by='system:short' ORDER BY id")]
out["audit"] = c.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='purchase_audit'").fetchone()[0]
if "show" in a:
    import porders_s454                                         # the S778 wrappers, as in the web process
    import owner_book as O, order_sheet_pdf as P
    c.row_factory = sqlite3.Row
    m = O.model(c)
    out["info"] = [[i["kind"], re.sub("<[^>]+>", "", i["html"])] for i in m["info"]]
    try:
        R = P._s1163_card_rows(c)
        out["print"] = sorted([[sn, r["item"], r["qty"], r.get("tag") or "", bool(r.get("purana"))] for sn, (v, rows) in R.items() for r in rows])
    except Exception as e:
        out["print"] = "ERR %r" % (e,)
print("JSON" + json.dumps(out, default=str, sort_keys=True))
'''
def run(d, db, *args, **env):
    e = dict(os.environ, FINANCE_DB=db, PYTHONHASHSEED="0", TZ="Asia/Kolkata", PYTHONDONTWRITEBYTECODE="1", SPINE_DB=SPINE, **env)
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", PROBE] + list(args), cwd=d, env=e, capture_output=True, text=True, timeout=900)
    for ln in p.stdout.splitlines():
        if ln.startswith("JSON"):
            return json.loads(ln[4:])
    return {"ERR": (p.stderr or p.stdout)[-400:]}
def copy(tag, src=None):
    p = os.path.join(TMP, tag + ".db")
    s = sqlite3.connect("file:%s?mode=ro" % (src or DB), uri=True); t = sqlite3.connect(p); s.backup(t); t.close(); s.close()
    return p
R = []
def check(n, ok, what):
    R.append(bool(ok)); print(("ok   " if ok else "FAIL ") + n + " " + str(what)[:420])
try:
    NOW = dt.datetime.now().replace(microsecond=0)
    T = (NOW.date() + dt.timedelta(days=1))
    TOM = dt.datetime.combine(T, dt.time(1, 0))
    c0 = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    base = str(c0.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone()[0] or "")
    words = [w.strip() for w in base.split(",") if w.strip() and w.strip() != "short"]
    off, on = ",".join(words), ",".join(words + ["short"])
    since = (NOW.date() - dt.timedelta(days=2)).isoformat()
    newd = OLD if CONTROL else NEW
    # today, word off: the kit's files = the live files
    A = run(OLD, copy("a"), "write", "show", W_PAGES=off, WALK_NOW=NOW.isoformat())
    B = run(newd, copy("b"), "write", "show", W_PAGES=off, WALK_NOW=NOW.isoformat())
    for k in ("ERR",):
        if k in A or k in B:
            print("     probe:", (A.get("ERR") or B.get("ERR"))[-300:])
    check("Z1", "ERR" not in B and A.get("info") == B.get("info") and A.get("print") == B.get("print") and A.get("due_rows") == B.get("due_rows") and not B.get("again"),
          "word off: his page's lines, Darpan's print rows and the duty rows equal the live files'; nothing written (%s info, %s print rows)" % (len(A.get("info") or []), len(A.get("print") or [])))
    # tomorrow: a made-up short line on a medicine the engine wants tomorrow, the book rebuilt for tomorrow 01:00
    tp = copy("tp")
    PK = run(OLD, tp, "pick", WALK_NOW=TOM.isoformat()).get("pick")
    MU = []
    if PK:
        sn0, it0, q0, ps0 = PK
        d3 = (T - dt.timedelta(days=3)).isoformat()
        MU = [["INSERT INTO purchase_order (created_at, created_by, vendor, status, total_p, supplier_norm, order_src, order_via) VALUES (?,?,?,?,0,?,?,?)",
               [d3 + "T10:00:00", "walk", sn0, "sent", sn0, "s454", "whatsapp"]],
              ["INSERT INTO purchase_order_line (order_id, item, packs, pack_size, units) VALUES ((SELECT MAX(id) FROM purchase_order WHERE created_by='walk' AND created_at=?), ?, ?, ?, ?)",
               [d3 + "T10:00:00", it0, q0 + 5, ps0, (q0 + 5) * ps0]],
              ["INSERT INTO purchase_line (supplier_norm, bill_no, bill_date, item, qty, free, direction, source_md5, cur) VALUES (?,?,?,?,?,0,'PURCHASE','walk',1)",
               [sn0, "W1179", d3, it0, 2]],
              ["UPDATE setting SET value=value || ? WHERE key='book.window_fixed'", [",%s:2" % sn0]]]
    tm = copy("tm")
    X = run(OLD, tm, "rebuild", WALK_NOW=TOM.isoformat(), W_SQL0=json.dumps(MU))           # the live order_book builds tomorrow's book
    tm0 = copy("tm0", tm)                                                       # tomorrow's book, nothing written yet
    c = sqlite3.connect(tm)
    book = {r[0]: r for r in c.execute("SELECT line_id, order_id, sn, item, item_key, at, packs, came_packs, state, reason, drop_day, pack_size FROM order_book_line")}
    ev = {}
    for lid, kind, qty in c.execute("SELECT line_id, kind, qty FROM order_book_event WHERE line_id IS NOT NULL"):
        ev.setdefault(lid, []).append((kind, float(qty or 0)))
    refs = {r[0] for r in c.execute("SELECT ref FROM order_s778_again")} if c.execute("SELECT 1 FROM sqlite_master WHERE name='order_s778_again'").fetchone() else set()
    held = set()
    if c.execute("SELECT 1 FROM sqlite_master WHERE name='order_s778_na'").fetchone():
        held = {str(r[0]) for r in c.execute("SELECT item FROM order_s778_na WHERE cleared_at IS NULL AND status IN ('asked','stop')")}
    mu_ref = None
    if PK:
        r = c.execute("SELECT l.id, l.order_id FROM purchase_order_line l JOIN purchase_order o ON o.id=l.order_id WHERE o.created_by='walk'").fetchone()
        mu_ref = "%d:%d" % (r[1], r[0]) if r else None
    c.close()
    cand = []
    for lid, oid, sn, item, key, at, packs, came, st, why, drop, ps in book.values():
        if st != "dropped" or "rest not supplied -- dropped" not in str(why) or not (0 < float(came or 0) < float(packs or 0)):
            continue
        if not (since <= str(drop) < T.isoformat()):
            continue
        arr = [e for e in ev.get(lid, []) if e[0] in ("marg", "scan", "scan_unread", "scan_likely", "other")]
        if not arr or any(k != "marg" for k, q in arr):
            continue
        if any(b[4] == key and str(b[5]) > str(at) for b in book.values()):
            continue
        ref = "%d:%d" % (oid, lid)
        if ref in refs or str(item) in held:
            continue
        cand.append([ref, sn, item])
    E = run(OLD, copy("te", tm0), "engine", WALK_NOW=TOM.isoformat(), W_WANT=json.dumps(cand)).get("engine") or {}
    exp = {k: v for k, v in E.items() if v > 0}
    print("     tomorrow %s: %d short lines, the engine wants %d (%s); made-up %s %s" % (T, len(cand), len(exp), ", ".join("%s=%d" % kv for kv in sorted(exp.items())),
                                                                             mu_ref, (PK or [""])[1]))
    Y = run(newd, tm, "write", "show", W_PAGES=on, W_SINCE=since, WALK_NOW=TOM.isoformat())
    if "ERR" in Y:
        print("     probe:", Y["ERR"][-300:])
    got = {r[0]: r for r in (Y.get("again") or [])}
    bad = [k for k, r in got.items() if exp.get(k) != r[3] or r[1] != r[6]]
    check("Z2", got and not bad and set(got) == set(exp), "written %d = the lines the engine wants, each with the engine's quantity, to the same dealer%s"
          % (len(got), (" -- NOT: " + ", ".join(bad[:6])) if bad else (" -- missing " + ", ".join(sorted(set(exp) - set(got)))) if set(exp) - set(got) else ""))
    check("Z3", mu_ref in got, "the made-up short line on %s: raised (%s)" % ((PK or [""])[1], got[mu_ref][3] if mu_ref in got else "not written"))
    nn = [k for k in E if E[k] == 0 and k in got]
    check("Z9", not nn, "a short line the engine does not want is never written (%d such tomorrow)" % sum(1 for v in E.values() if v == 0))
    Z = run(newd, tm, "write", W_PAGES=on, W_SINCE=since, WALK_NOW=TOM.isoformat())
    check("Z4", Z.get("again") == Y.get("again"), "a second pass writes nothing")
    names = {r[2] for r in got.values()}
    info_n = [i for i in (Y.get("info") or []) if i[0] == "short_again"]
    pr = [p for p in (Y.get("print") or []) if p[4] and "kam aay" in p[3]] if isinstance(Y.get("print"), list) else []
    check("Z5", got and len(info_n) == len(got) and {p[1] for p in pr} == names, "his page names each (%d) and Darpan's print marks each PURANA (%d): %s"
          % (len(info_n), len(pr), " | ".join(i[1][:90] for i in info_n[:3])))
    check("Z6", Y.get("due_rows") == run(OLD, copy("tm2", tm0), "write", W_PAGES=off, WALK_NOW=TOM.isoformat()).get("due_rows"), "the duty rows equal the live files' with the word on")
    F = run(newd, copy("tf", tm0), "write", "boom", W_PAGES=on, W_SINCE=since, WALK_NOW=TOM.isoformat())
    check("Z7", F.get("again") == [], "a fault in the reader (forced): nothing written")
    if PK:
        H = run(newd, copy("th", tm0), "write", W_PAGES=on, W_SINCE=since, WALK_NOW=TOM.isoformat(),
                W_SQL=json.dumps([["CREATE TABLE IF NOT EXISTS order_s778_na (id INTEGER PRIMARY KEY, item_norm TEXT NOT NULL, item TEXT NOT NULL, supplier_norm TEXT, vendor TEXT, kind TEXT, ref TEXT, qty TEXT, by TEXT, at TEXT NOT NULL, last_bought TEXT, max_line INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'asked', answered_by TEXT, answered_at TEXT, prev_rule TEXT, prev_value INTEGER, prev_note TEXT, cleared_at TEXT, cleared_why TEXT)", []],
                                  ["INSERT INTO order_s778_na (item_norm, item, supplier_norm, vendor, kind, ref, by, at, status) VALUES (?,?,?,?,?,?,?,?,'asked')",
                                   [re.sub(r"\s+", " ", PK[1].upper()).strip(), PK[1], PK[0], PK[0], "walk", "walk", "walk", NOW.isoformat()]]]))
        check("Z8", "ERR" not in H and mu_ref not in {r[0] for r in (H.get("again") or [])}, "a medicine under 'Ab nahi milta' (%s) is not written" % PK[1])
    else:
        check("Z8", True, "no medicine to hold -- not tested")
    early = [k for k in got if str(book[int(k.split(":")[1])][10]) < since]
    check("Z10", not early, "no line whose window ended before short.since (%s) is written" % since)
finally:
    shutil.rmtree(TMP, ignore_errors=True)
n, g = len(R), sum(R)
print(("CONTROL: %d/%d went red as they must" % (n - g, n)) if CONTROL else ("S1179 walk %d/%d" % (g, n)))
