#!/usr/bin/env python3
"""S1374_ORDER_PAGES_FAST walk. python walk_s1374.py <finance dir under test> <the old finance dir> <finance.db copy> [<spine.db>]
Every scene is run twice on its own fresh COPY of the database, the clock stopped at one moment: once on the old files, once on the files
under test. Every table of the database afterwards and every page byte must be the same; and the work (database reads) must be far less.
Never the live file. Prints names of checks and counts only."""
import hashlib, json, os, re, shutil, sqlite3, subprocess, sys, tempfile

SCENES = tuple(os.environ.get("SCENES", "asis unbilled twins off").split())


def child(fin, db, scene, now, out):
    import datetime as real
    class DT(real.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls.fromisoformat(now) if tz is None else real.datetime.fromtimestamp(real.datetime.fromisoformat(now).timestamp(), tz)
        @classmethod
        def today(cls):
            return cls.fromisoformat(now)
    class D(real.date):
        @classmethod
        def today(cls):
            return cls.fromisoformat(now[:10])
    real.datetime, real.date = DT, D
    import socket
    def _no(*a, **k):
        raise OSError("the walk has no network")
    socket.socket.connect = socket.create_connection = _no
    sys.path.insert(0, fin)
    con = sqlite3.connect(db, timeout=30)
    con.execute("PRAGMA journal_mode=WAL")
    if scene in ("unbilled", "off"):                          # the newest 120 billed lines as they stood before Marg's bills: the pass must bill them again
        con.execute("UPDATE purchase_order_line SET billed_qty=NULL, billed_bill_no=NULL, billed_date=NULL, billed_units=NULL, detected_at=NULL, "
                    "supplied=CASE WHEN arrived_by='marg' THEN NULL ELSE supplied END, arrived_at=CASE WHEN arrived_by='marg' THEN NULL ELSE arrived_at END, "
                    "arrived_by=CASE WHEN arrived_by='marg' THEN NULL ELSE arrived_by END WHERE id IN (SELECT id FROM purchase_order_line "
                    "WHERE billed_bill_no<>'' AND missing=0 ORDER BY id DESC LIMIT 120)")
        con.execute("UPDATE purchase_order_line SET other_supplier=NULL, other_bill_no=NULL, other_date=NULL, other_qty=NULL")
        con.execute("DELETE FROM setting WHERE key='arrival.s952_repair_fp'")
    if scene == "twins":                                      # 12 billed orders each with a twin order of the same medicines, all unbilled: one bill, one line
        cols = [r[1] for r in con.execute("PRAGMA table_info(purchase_order)") if r[1] not in ("id", "sheet_id", "ext_ref")]
        lcols = [r[1] for r in con.execute("PRAGMA table_info(purchase_order_line)") if r[1] not in ("id", "order_id")]
        oids = [r[0] for r in con.execute("SELECT order_id FROM purchase_order_line l WHERE billed_bill_no<>'' AND arrived_by='marg' AND NOT EXISTS "
                                          "(SELECT 1 FROM order_scan_tie t WHERE t.order_id=l.order_id) GROUP BY order_id ORDER BY order_id DESC LIMIT 12")]
        clear = ("billed_qty=NULL, billed_bill_no=NULL, billed_date=NULL, billed_units=NULL, detected_at=NULL, supplied=NULL, short=0, arrived_at=NULL, "
                 "arrived_by=NULL, other_supplier=NULL, other_bill_no=NULL, other_date=NULL, other_qty=NULL")
        for o in oids:
            con.execute("UPDATE purchase_order SET status='sent' WHERE id=?", (o,))
            con.execute("UPDATE purchase_order_line SET %s WHERE order_id=?" % clear, (o,))
            c = con.execute("INSERT INTO purchase_order (%s) SELECT %s FROM purchase_order WHERE id=?" % (", ".join(cols), ", ".join(cols)), (o,))
            con.execute("INSERT INTO purchase_order_line (order_id, %s) SELECT ?, %s FROM purchase_order_line WHERE order_id=?" % (", ".join(lcols), ", ".join(lcols)), (c.lastrowid, o))
    con.commit(); con.close()
    Q = [0]

    def opened():
        c = sqlite3.connect(db, timeout=30); c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")
        c.set_trace_callback(lambda s: Q.__setitem__(0, Q[0] + 1))
        return c
    import flask
    import darpan_kal as K, porders as P, stock_figure as SF, shelf_figure as SH, stock_watch as SW, record_judges as RJ, darpan_book as B
    made = [0]
    _ctx0 = SF._ctx
    def _ctx1(con, sp, ctx):
        made[0] += 1 if ctx is None else 0
        return _ctx0(con, sp, ctx)
    R = {"pages": {}, "sql": {}}
    c = opened(); Q[0] = 0
    SF._ctx = _ctx1; R["n"] = int(P.detect_supplies(c) or 0); SF._ctx = _ctx0
    R["sql"]["pass1"] = Q[0]; R["ctx"] = made[0]
    Q[0] = 0; R["n2"] = int(P.detect_supplies(c) or 0); R["sql"]["pass2"] = Q[0]
    R["lines"] = c.execute("SELECT COUNT(*) FROM purchase_order_line l JOIN purchase_order o ON o.id=l.order_id WHERE o.status='sent' AND l.billed_qty IS NULL").fetchone()[0]
    tied = {}
    for item, bno, v, d in c.execute("SELECT l.item, l.billed_bill_no, o.vendor, l.billed_date FROM purchase_order_line l JOIN purchase_order o ON o.id=l.order_id WHERE l.billed_bill_no<>''"):
        tied[(item, bno, v, d)] = tied.get((item, bno, v, d), 0) + 1
    R["twice"] = sum(1 for n in tied.values() if n > 1)
    U = {"u": None}

    def g():
        if "d" not in flask.g:
            flask.g.d = opened()
        return flask.g.d
    app = flask.Flask("w1374")

    @app.teardown_appcontext
    def _td(e):
        x = flask.g.pop("d", None)
        if x is not None:
            x.close()
    K.init(app, g, lambda *r, **k: (U["u"], None), "medical"); P.init(app, g, lambda *r, **k: (U["u"], None)); cl = app.test_client()
    for who, urls in (({"user": "darpan", "roles": ["maker"]}, ("/finance/darpan/kal/api/order", "/finance/porders", "/finance/porders/s454/late",
                                                                "/finance/porders/s454/maal", "/finance/porders/s454/scan")),
                      ({"user": "alisha", "roles": ["maker"]}, ("/finance/porders", "/finance/porders/s454/billkaam", "/finance/porders/s454/order",
                                                                 "/finance/porders/s454/q")),
                      ({"user": "manoj", "roles": ["checker"]}, ("/finance/porders/s454/late", "/finance/porders/api/day"))):
        U["u"] = who
        for u in urls:
            Q[0] = 0; r = cl.get(u); k = who["user"] + " " + u
            body = r.data
            if u.endswith("/api/day"):                        # 'inputs' names the process's last plan's reading moment, not a figure of the day
                j = r.get_json() or {}; j.pop("inputs", None); body = json.dumps(j, sort_keys=True, default=str).encode()
            R["pages"][k] = [r.status_code, len(body), hashlib.sha256(body).hexdigest()]; R["sql"][k] = Q[0]
    sp = SW.Spine()
    F = SH.figures(c, sp)
    R["figures"] = [len(F), hashlib.sha256(json.dumps(F, sort_keys=True, default=str).encode()).hexdigest()]
    P0 = RJ.plan_repair(c, sp)
    R["repair"] = [len(P0["actions"]), len(P0["listed"]), hashlib.sha256(json.dumps(P0, sort_keys=True, default=str).encode()).hexdigest()]
    import datetime as dt
    t = dt.date.today()
    a = B._or()._s470_inputs(c, t)
    Fa = B.Facts(c, t)
    R["pace"] = [len(a[2]), len(a[3]), Fa.pace == a[2] and len(a[2]) > 0, Fa.purch == a[3] and len(a[3]) > 0]
    Fa.close()
    odd = [1, 1.0, True, None, 0, "", " a  b ", "0007", "7", 7, "  Dolo  650.. ", "dolo 650"]
    R["names"] = [[repr(f(x)) if not (f is SW.pad_norm and not isinstance(x, (str, type(None)))) else "-" for x in odd + odd] for f in (SF.norm, SF._bill, SF._clip20, SW.pad_norm, SW.supkey)]
    every = sorted({str(r[0]) for q in ("SELECT DISTINCT item FROM purchase_order_line", "SELECT DISTINCT item FROM stock_snapshot", "SELECT DISTINCT item FROM purchase_line",
                                        "SELECT DISTINCT supplier_norm FROM purchase_line", "SELECT DISTINCT vendor FROM purchase_order",
                                        "SELECT DISTINCT bill_no FROM purchase_line") for r in c.execute(q) if r[0] is not None})
    R["every"] = [len(every), hashlib.sha256(repr([[f(x) for x in every + every] for f in (SF.norm, SF._bill, SF._clip20, SW.pad_norm, SW.supkey)]).encode()).hexdigest()]
    ln = c.execute("SELECT l.id, l.item, o.vendor, o.created_at, l.billed_bill_no, l.billed_date FROM purchase_order_line l JOIN purchase_order o ON o.id=l.order_id "
                   "WHERE l.billed_bill_no<>'' AND l.billed_date<>'' ORDER BY l.id DESC").fetchall()
    R["asked_again"] = 0
    if "ctx" in RJ._hit_on_bill.__code__.co_varnames[:RJ._hit_on_bill.__code__.co_argcount]:
        for x in ln[:200]:
            L = dict(id=x[0], item=x[1], vendor=x[2], order_at=x[3])
            h = RJ._hit_on_bill(c, sp, L, x[4], x[5])
            if h is None:
                continue
            ctx = SF.Ctx(c, sp)
            SF.carried(c, sp, dict(line_id=x[0], item=x[1], vendor=x[2], order_at=x[3], billed_bill_no=x[4], billed_date=x[5]), ctx)
            for k in [k for k in ctx.c if isinstance(k, tuple) and k[0] == "carried"]:
                ctx.c[k] = None                               # an answer kept from another question
            R["asked_again"] = 1 if RJ._hit_on_bill(c, sp, L, x[4], x[5], ctx=ctx) == h else -1
            break
    c.commit()
    T = {}
    for (n,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name").fetchall():
        h = hashlib.sha256()
        for r in sorted(repr(tuple(r)) for r in c.execute('SELECT * FROM "%s"' % n)):
            h.update(r.encode())
        T[n] = h.hexdigest()
    R["tables"] = T
    json.dump(R, open(out, "w"))


def main():
    fin, old, dbf = sys.argv[1:4]
    if len(sys.argv) > 4:
        os.environ["SPINE_DB"] = sys.argv[4]
    tmp = tempfile.mkdtemp(prefix="w1374_"); good = []

    def check(name, ok, detail=""):
        good.append(bool(ok)); print("%-4s %s %s" % ("OK" if ok else "RED", name, detail), flush=True)
    s = sqlite3.connect(dbf); now = s.execute("SELECT MAX(at) FROM order_book_run").fetchone()[0][:16] + ":59"; s.close()
    RES = {}
    for scene in SCENES:
        for tag, d in (("old", old), ("new", fin)):
            db = os.path.join(tmp, "f.db"); out = os.path.join(tmp, "o.json")
            keep = os.path.join(os.environ["WALK_KEEP"], "old_%s.json" % scene) if tag == "old" and os.environ.get("WALK_KEEP") else None
            if keep and os.path.exists(keep):                 # the old files' answer on this same copy, worked out once for the walk, the control and the mutants
                RES[(scene, tag)] = json.load(open(keep)); continue
            for x in (db, db + "-wal", db + "-shm", out):
                if os.path.exists(x):
                    os.remove(x)
            shutil.copyfile(dbf, db)
            if scene == "off" and tag == "new":
                os.makedirs(os.path.join(d, "_off"), exist_ok=True); open(os.path.join(d, "_off", "S1374_OFF"), "w").close()
            try:
                p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "--child", d, db, scene, now, out], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            finally:
                if scene == "off" and tag == "new":
                    os.remove(os.path.join(d, "_off", "S1374_OFF"))
            if not os.path.exists(out):
                print(p.stdout.decode(errors="replace")[-1500:]); check("%s: the %s files run" % (scene, tag), False); RES[(scene, tag)] = None
            else:
                RES[(scene, tag)] = json.load(open(out))
                RES[(scene, tag)]["s1374"] = p.stdout.decode(errors="replace").count("S1374 ")
                if keep:
                    json.dump(RES[(scene, tag)], open(keep, "w"))
    for scene in SCENES:
        O, N = RES[(scene, "old")], RES[(scene, "new")]
        if not O or not N:
            continue
        check(scene + ": the same lines billed", (O["n"], O["n2"]) == (N["n"], N["n2"]), "old %d, new %d" % (O["n"], N["n"]))
        df = [t for t in sorted(set(O["tables"]) | set(N["tables"])) if O["tables"].get(t) != N["tables"].get(t)]
        check(scene + ": every table the same afterwards", not df, "%d tables %s" % (len(O["tables"]), ",".join(df)[:120]))
        dp = [k for k in O["pages"] if O["pages"][k] != N["pages"].get(k)]
        check(scene + ": every page the same, byte for byte", not dp and all(v[0] == 200 and v[1] > 300 for v in O["pages"].values()), "%d pages %s" % (len(O["pages"]), ",".join(dp or ["%s:%s/%s" % (k, v[0], v[1]) for k, v in O["pages"].items() if v[0] != 200 or v[1] <= 300])[:200]))
        check(scene + ": every medicine's shelf and Marg figure the same", O["figures"] == N["figures"] and O["figures"][0] > 100, str(O["figures"][0]))
        check(scene + ": the scan repair's plan the same", O["repair"] == N["repair"], "%d actions, %d listed" % tuple(O["repair"][:2]))
        check(scene + ": the order tab's pace and purchases are the engine's", N["pace"][2] and N["pace"][3], "%d, %d" % tuple(N["pace"][:2]))
        check(scene + ": no fault named by S1374", N["s1374"] == 0)
    if RES.get(("asis", "old")) and RES.get(("asis", "new")):
        A, AN = RES[("asis", "old")], RES[("asis", "new")]
        check("names, bill numbers and dealers read the same, numbers and blanks too", A["names"] == AN["names"])
        check("every name, dealer and bill number on record folds the same", A["every"] == AN["every"] and A["every"][0] > 500, str(A["every"][0]))
        check("the scan repair asks again, never a kept answer", AN["asked_again"] == 1, str(AN["asked_again"]))
        check("the pass reads under half of what it read", AN["sql"]["pass2"] * 2 < A["sql"]["pass2"], "%d -> %d" % (A["sql"]["pass2"], AN["sql"]["pass2"]))
        check("the pass opens far fewer reading contexts", AN["ctx"] * 2 < A["ctx"], "%d -> %d" % (A["ctx"], AN["ctx"]))
        k = "darpan /finance/darpan/kal/api/order"
        check("the order tab's first opening reads under two thirds", AN["sql"][k] * 3 < A["sql"][k] * 2, "%d -> %d" % (A["sql"][k], AN["sql"][k]))
    if all(RES.values()) and len(SCENES) == 4:
        check("the scenes bite: lines billed afresh", RES[("unbilled", "old")]["n"] >= 40 and RES[("twins", "old")]["n"] >= 8, "%d and %d" % (RES[("unbilled", "old")]["n"], RES[("twins", "old")]["n"]))
        check("twins: no bill line on two orders more than before", RES[("twins", "new")]["twice"] == RES[("twins", "old")]["twice"], "%d" % RES[("twins", "old")]["twice"])
        check("off: a context for every line, as before", RES[("off", "new")]["ctx"] == RES[("off", "old")]["ctx"] > 100, "%d" % RES[("off", "new")]["ctx"])
        check("off: the order tab reads as before", RES[("off", "new")]["sql"][k] > RES[("asis", "new")]["sql"][k] * 1.4)
    shutil.rmtree(tmp, ignore_errors=True)
    print("WALK %d/%d" % (sum(good), len(good)))


if __name__ == "__main__":
    if sys.argv[1] == "--child":
        child(*sys.argv[2:7])
    else:
        main()
