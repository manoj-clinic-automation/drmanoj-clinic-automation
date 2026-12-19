#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1494.py <code dir> <old code dir> <copy of finance.db> <copy of spine.db> -- S1494_ORDER_WORK_LIGHTER, on its own copies; sends nothing.
Every part runs in its own process: 'part <name> <code dir> <dir>' prints one JSON line."""
import datetime as dt, hashlib, json, os, shutil, sqlite3, subprocess, sys, tempfile, threading, time
ME = os.path.abspath(__file__)


class C(sqlite3.Connection):                                   # how long each write lock is held
    T = None; LOG = []
    def _see(self, t0):
        if self.in_transaction and self.T is None: self.T = t0
        elif not self.in_transaction and self.T is not None: C.LOG.append(time.time() - self.T); self.T = None
    def execute(self, *a):
        t = time.time()
        try: return super().execute(*a)
        finally: self._see(t)
    def executemany(self, *a):
        t = time.time()
        try: return super().executemany(*a)
        finally: self._see(t)
    def commit(self):
        super().commit(); self._see(0)
    def rollback(self):
        super().rollback(); self._see(0)


def conn(p, **k):
    c = sqlite3.connect(p, timeout=k.pop("timeout", 20), **k); c.row_factory = sqlite3.Row; return c


def rows(c, q): return [list(r) for r in c.execute(q)]


def assets(p, fin):
    a = sqlite3.connect(p)
    a.executescript("CREATE TABLE bills (id INTEGER PRIMARY KEY, stamp_no TEXT, kind TEXT, lane TEXT, status TEXT, vendor TEXT, bill_no TEXT, bill_date TEXT, total_amount TEXT,"
                    " created_at TEXT, bill_month TEXT, rescan_of INTEGER, page_of INTEGER); CREATE TABLE claude_reading (bill_id INTEGER, data TEXT, at TEXT, ok INTEGER);"
                    "CREATE TABLE scan_lie (bill_id INTEGER, at TEXT); CREATE TABLE settings (key TEXT, value TEXT);")
    for i, (sid, v, no, d, t) in enumerate(fin.execute("SELECT k.asset_bill_id, b.supplier, b.bill_no, b.bill_date, b.amount_p FROM purchase_scan_link k JOIN purchase_bill b ON b.id=k.bill_id "
                                                       "ORDER BY k.asset_bill_id DESC LIMIT 60").fetchall()):
        a.execute("INSERT OR IGNORE INTO bills (id, stamp_no, kind, lane, status, vendor, bill_no, bill_date, total_amount, created_at, bill_month) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                  (sid, "B-%04d" % sid, "Pharmacy", "pharmacy", "captured", v, no, d, str((t or 0) / 100.0), str(d) + " 12:00:00", str(d)[:7]))
        a.execute("INSERT INTO claude_reading VALUES (?,?,?,1)", (sid, json.dumps(dict(items=[dict(name="MADE UP %d" % i, qty=1, rate=10)])), str(d) + " 12:01:00"))
    a.commit(); a.close()


def part(name, code, d):
    sys.path.insert(0, code); os.chdir(code); db = os.path.join(d, "w.db")
    import purchase_app
    purchase_app._assets_db = os.environ["ASSETS_DB"]          # the made-up scans, never the live ones
    out = {}
    if name == "tab":                                          # the page itself
        import darpan_book as B
        c = conn(db); t = B.tab(c, "staff"); out["tab"] = hashlib.sha1(json.dumps(t, sort_keys=True, default=str).encode()).hexdigest(); out["n"] = t["n_lines"] + t["n_pending"]
        F = B.Facts(c, B._os().today()); names = [r[0] for r in c.execute("SELECT item FROM stock_of_record ORDER BY item")]
        out["facts"] = hashlib.sha1(json.dumps([F.of(x) for x in names], sort_keys=True, default=str).encode()).hexdigest(); out["items"] = len(names)
        F.close(); out["find"] = hashlib.sha1(json.dumps(B.find(c, "PRE"), sort_keys=True, default=str).encode()).hexdigest()
    if name == "behind":
        import darpan_book as B
        B.BEHIND_AFTER_S = 0.3
        today = B._os().today(); calls = []; real = B.s1374_inputs
        def slow(con, day):
            calls.append(threading.current_thread() is threading.main_thread()); time.sleep(2); return real(con, day)
        B.s1374_inputs = slow; c = conn(db)
        def go(wait=False):
            calls.clear(); t = time.time()
            F = B.Facts(c, today, wait=True) if wait else B.Facts(c, today)
            p = len(F.pace); F.close(); return time.time() - t, p
        def old(s): B._CACHE["at"] = B._CACHE.get("at", 0) - s; B._CACHE["key"] = "aged"      # ages a reading (the old file's key too)
        s0, n0 = go(); out["first_waits"] = [calls[:], n0 > 100]
        s1, n1 = go(); out["young"] = [calls[:], n1 == n0, threading.active_count()]
        old(130); at0 = B._CACHE.get("at"); s2, n2 = go(); out["old_at_once"] = [True not in calls, s2 < 1.6, n2 == n0]
        go(); go(); time.sleep(6); out["made_behind"] = [calls.count(False) if calls else 0, (B._CACHE.get("at") or 0) > (at0 or 0)]
        calls.clear(); t = threading.active_count(); out["threads_gone"] = t == 1
        old(130); s, _n = go(wait=True); out["add_waits"] = calls[:1] == [True]
        old(4000); go(); out["hour_same"] = True not in calls; time.sleep(6)
        old(4000); c.execute("UPDATE stock_snapshot SET qty=qty+1 WHERE rowid=(SELECT MAX(rowid) FROM stock_snapshot)"); c.commit(); go(); out["hour_changed"] = calls[:1] == [True]
        B._CACHE["day"] = "2000-01-01"; B._CACHE["key"] = None; go(); out["new_day"] = calls[:1] == [True]
        def bad(con, day): raise RuntimeError("made-up fault")
        B.s1374_inputs = bad; old(130); go(); time.sleep(1.2); B.s1374_inputs = slow; s, n = go(); out["after_fault"] = [calls[:1] == [True], n > 100]
    if name == "ensure":
        import order_sheet as OS
        c = conn(db, timeout=2); OS.ensure(c); other = conn(db, isolation_level=None); other.execute("BEGIN IMMEDIATE")
        try:
            t = time.time(); OS.newest_sheet(c); out["reads_beside_a_writer"] = time.time() - t < 1.5
        except sqlite3.OperationalError as e:
            out["reads_beside_a_writer"] = str(e)
        other.execute("ROLLBACK")
        c.execute("UPDATE setting SET note=note WHERE key='order.source'"); OS.ensure(c); out["pending_saved"] = not c.in_transaction
        p2 = os.path.join(d, "two.db"); a = sqlite3.connect(p2); sqlite3.connect(db).backup(a); a.execute("DELETE FROM setting WHERE key='order.remind_times'"); a.commit(); a.close()
        c2 = conn(p2); OS.ensure(c2); out["another_db"] = c2.execute("SELECT COUNT(*) FROM setting WHERE key='order.remind_times'").fetchone()[0] == 1
        got = []
        for _i in (1, 2):
            m = sqlite3.connect(":memory:"); sqlite3.connect(db).backup(m); m.execute("DELETE FROM setting WHERE key='order.remind_times'"); m.commit(); OS.ensure(m)
            got.append(m.execute("SELECT COUNT(*) FROM setting WHERE key='order.remind_times'").fetchone()[0])
        out["memory_db"] = got == [1, 1]
    if name == "tick":
        c = conn(db); c.execute("DELETE FROM s577_shelf_gap WHERE end_day=(SELECT MAX(end_day) FROM s577_shelf_gap)"); c.execute("DELETE FROM setting WHERE key='names.last_learn'")
        c.execute("DELETE FROM med_name WHERE id IN (SELECT id FROM med_name WHERE kind='marg' ORDER BY id DESC LIMIT 12)"); c.execute("DELETE FROM med_name_seen"); c.commit(); c.close()
        real = sqlite3.connect
        sqlite3.connect = lambda p, *a, **k: real(p, *a, **dict(dict(factory=C), **k))
        import order_rules as R
        c = conn(db); C.LOG.clear(); t = time.time(); r = R.tick(c); c.commit(); out["took"] = round(time.time() - t, 2); out["longest"] = round(max(C.LOG or [0]), 2)
        out["gaps"] = (r.get("s454") or {}).get("gaps"); out["fault"] = [k for k, v in (r.get("s454") or {}).items() if str(v).startswith("error")]
        out["names"] = rows(c, "SELECT kind, supplier_norm, form_norm, item_norm, state, why FROM med_name ORDER BY 1,2,3,4"); out["seen"] = rows(c, "SELECT asset_bill_id, reading_at, pairs FROM med_name_seen ORDER BY 1")
        out["rows"] = rows(c, "SELECT end_day, item, capture_md5, shelf, marg, gap, marg_move, voucher, base_day, pack, approx, flagged, why FROM s577_shelf_gap ORDER BY 1,2")
        out["lines"] = rows(c, "SELECT id, supplied, missing, billed_qty, billed_bill_no, other_bill_no FROM purchase_order_line ORDER BY id")
    if name == "due":                                          # the five-minute run through a made-up day
        import order_flow_due as FD, order_short as SH
        import order_rules as OR
        plans = []; rp = OR.plan
        def plan(con, today=None, suppliers=None, **k):        # the engine counted; once Marg's stock reads nothing it lists every short medicine (made up)
            plans.append(1); P = rp(con, today, suppliers=suppliers, **k) or {}
            if con.execute("SELECT TOTAL(qty) FROM stock_snapshot WHERE as_on=(SELECT MAX(as_on) FROM stock_snapshot)").fetchone()[0] == 0:
                P.setdefault("vendors", {})["made-up"] = dict(lines=[dict(item=r[0], qty=7, unit="strip", pack_size=10, packing="1*10", rate_p=100)
                                                                     for r in con.execute("SELECT DISTINCT item FROM order_book_line WHERE reason LIKE '%rest not supplied%'")])
            return P
        OR.plan = plan
        c = conn(db); base = dt.datetime.now().replace(hour=9, minute=0, second=0, microsecond=0)
        def book(t): c.execute("UPDATE order_book_run SET at=? WHERE id=(SELECT MAX(id) FROM order_book_run)", (t.isoformat(),)); c.commit()
        def state(): return [rows(c, "SELECT duty, n, since, ids FROM order_flow_due ORDER BY duty"), rows(c, "SELECT supplier_norm, item, qty, kind, ref FROM order_s778_again ORDER BY id")]
        log, at = [], []
        def run(mins, what):
            t = base + dt.timedelta(minutes=mins); book(t)
            if os.environ.get("W_OLD") != "1" or what in ("first", "nothing changed", "an order line moved", "Marg's stock at nothing", "the next day"): SH._ENGINE.clear()      # the old file's own memory inside one process spares the walk time
            plans.clear(); t0 = time.process_time(); r = FD.write(db, t); cpu = time.process_time() - t0
            log.append([what, bool(r.get("same")), len(plans), state()]); at.append([x[0] for x in rows(c, "SELECT DISTINCT at FROM order_flow_due")] == [t.strftime("%Y-%m-%d %H:%M:%S")]); return cpu
        run(0, "first"); run(5, "second"); cpu = run(10, "nothing changed")
        oid = c.execute("SELECT MAX(order_id) FROM order_book_line WHERE state='came'").fetchone()[0]
        c.execute("UPDATE order_book_line SET state='on_the_way', came_packs=0 WHERE order_id=?", (oid,)); c.commit(); run(15, "an order line moved"); run(20, "still after it")
        c.execute("UPDATE setting SET value=? WHERE key='names.last_learn'", (base.isoformat(),)); c.execute("INSERT INTO setting (key, value) VALUES ('purchase.rematch_seen','walk') ON CONFLICT(key) DO UPDATE SET value='walk'"); c.commit(); run(25, "only a stamp moved")
        c.execute("UPDATE order_book_line SET built_at='x'"); c.commit(); run(30, "the book built again, same content")
        a = sqlite3.connect(os.environ["ASSETS_DB"]); a.execute("UPDATE bills SET status='rejected' WHERE id=(SELECT MAX(id) FROM bills)"); a.commit(); a.close(); run(35, "a scan rejected")
        run(40, "still after the scan"); run(45, "a third look"); run(64, "under half an hour"); run(66, "over half an hour")
        day = c.execute("SELECT MAX(as_on) FROM stock_snapshot").fetchone()[0]
        c.execute("UPDATE stock_snapshot SET qty=0 WHERE as_on=?", (day,)); c.commit(); run(71, "Marg's stock at nothing"); run(76, "after it")
        run(60 * 12, "the evening"); run(60 * 24 + 5, "the next day")
        out.update(log=log, at=all(at), cpu=round(cpu, 3))
    print("JSON" + json.dumps(out, default=str))


def main():
    new, old, db0, sp0 = [os.path.abspath(x) for x in sys.argv[1:5]]
    T = tempfile.mkdtemp(prefix="w1494_"); N = [0, 0]
    def ck(k, w, ok, got=""):
        N[1] += 1; N[0] += bool(ok); print("%s %s %s%s" % ("ok " if ok else "RED", k, w, "" if ok else " -- got %s" % str(got)[:230]), flush=True)
    s = sqlite3.connect("file:%s?mode=ro" % db0, uri=True); m = sqlite3.connect(os.path.join(T, "base.db")); s.backup(m); s.close()
    r = m.execute("SELECT MAX(id) FROM order_book_run").fetchone()[0]; m.execute("UPDATE order_book_run SET at=? WHERE id=?", (dt.datetime.now().replace(microsecond=0).isoformat(), r))
    m.execute("DELETE FROM order_notice WHERE day>=date('now','-1 day')") if m.execute("SELECT 1 FROM sqlite_master WHERE name='order_notice'").fetchone() else None
    m.commit(); m.execute("PRAGMA journal_mode=WAL"); m.close()
    only = os.environ.get("W_PARTS", "tab behind ensure tick due").split()
    def run(name, code, tag):
        if name not in only: return {}
        d = os.path.join(T, name + tag); os.makedirs(d); b = sqlite3.connect(os.path.join(T, "base.db")); w = sqlite3.connect(os.path.join(d, "w.db")); b.backup(w); w.execute("PRAGMA journal_mode=WAL"); w.close()
        shutil.copy(sp0, os.path.join(d, "spine.db")); assets(os.path.join(d, "assets.db"), b); b.close()
        e = dict(os.environ, FINANCE_DB=os.path.join(d, "w.db"), SPINE_DB=os.path.join(d, "spine.db"), ASSETS_DB=os.path.join(d, "assets.db"), ORDER_PUSH_STUB=os.path.join(d, "push"), ORDER_PUSH_NONE="1",
                 OWNER_NOTICE_STUB=os.path.join(d, "note"), RING_PORTAL_DIR="/nonexistent", PYTHONHASHSEED="0", TZ="Asia/Kolkata", W_OLD="1" if tag == "_o" else "")
        p = subprocess.run([sys.executable, "-B", "-W", "ignore", ME, "part", name, code, d], capture_output=True, text=True, env=e, timeout=600)
        shutil.rmtree(d, ignore_errors=True); j = [x for x in p.stdout.splitlines() if x.startswith("JSON")]
        if not j: print("   %s%s did not finish: %s" % (name, tag, p.stderr[-400:]))
        else: return json.loads(j[-1][4:])
        return {}
    a, b = run("tab", new, "_n"), run("tab", old, "_o")
    ck("W1", "the order tab: every line the same as before", a.get("tab") and a["tab"] == b.get("tab"), (a, b)); ck("W2", "every medicine's stock, days, coming and last purchase the same (%s)" % a.get("items"), a.get("facts") and a["facts"] == b.get("facts") and a["items"] > 200)
    ck("W3", "the search's answers the same", a.get("find") and a["find"] == b.get("find"))
    h = run("behind", new, "_n"); g = h.get
    ck("W4", "the first visitor of the day waits for the reading", g("first_waits") == [[True], True], g("first_waits")); ck("W5", "under two minutes: the same reading, not made again", g("young") == [[], True, 1], g("young"))
    ck("W6", "over two minutes: shown at once, nobody waits", g("old_at_once") == [True, True, True], g("old_at_once")); ck("W7", "made again behind, once for three visitors, and kept", g("made_behind") == [1, True], g("made_behind"))
    ck("W8", "no thread left over", g("threads_gone"), g("threads_gone")); ck("W9", "the search and the add still use a reading under two minutes old", g("add_waits"), g("add_waits"))
    ck("W10", "over an hour old and nothing changed: at once", g("hour_same"), g("hour_same")); ck("W11", "over an hour old and Marg's stock changed: the true one, waited for", g("hour_changed"), g("hour_changed"))
    ck("W12", "yesterday's reading is never shown", g("new_day"), g("new_day")); ck("W13", "a fault behind: the next visitor gets a fresh one", g("after_fault") == [True, True], g("after_fault"))
    e = run("ensure", new, "_n"); ck("W14", "a page that reads does not wait for a writer", e.get("reads_beside_a_writer") is True, e.get("reads_beside_a_writer")); ck("W15", "what the caller wrote is still saved", e.get("pending_saved"), e)
    ck("W16", "another database is made sure of on its own", e.get("another_db"), e); ck("W17", "a database in memory every time", e.get("memory_db"), e)
    a, b = run("tick", new, "_n"), run("tick", old, "_o")
    ck("W18", "the ten-minute job: no long write lock (longest %s s; the old %s s)" % (a.get("longest"), b.get("longest")), a and a["longest"] <= max(0.15, (b.get("longest") or 0) / 3.0), a.get("longest"))
    ck("W19", "its names, bills read, gaps and order lines the same as before", a and all(a[k] == b.get(k) for k in ("names", "seen", "rows", "lines", "gaps", "fault")), [k for k in ("names", "seen", "rows", "lines", "gaps", "fault") if a.get(k) != b.get(k)])
    ck("W20", "and it had real work: names learnt, bills read, gaps written", a and len(a["names"]) > 50 and len(a["seen"]) > 5 and int(a["gaps"] or 0) > 100, (len(a.get("names", [])), len(a.get("seen", [])), a.get("gaps")))
    a, b = run("due", new, "_n"), run("due", old, "_o"); L, O = a.get("log") or [], b.get("log") or []; S = {x[0]: x for x in L}
    ck("W21", "the five-minute job: the counts and the orders raised the same as before at every step", L and [x[3] for x in L] == [x[3] for x in O] and len(L) == 16, [x[0] for x, y in zip(L, O) if x[3] != y[3]])
    ck("W22", "nothing changed: it stops at once", [S.get(k, [0, 0])[1] for k in ("second", "nothing changed", "still after it", "only a stamp moved", "the book built again, same content", "still after the scan", "under half an hour")] == [True] * 7, [(x[0], x[1]) for x in L])
    ck("W23", "a change, half an hour, a new day: it works", [S.get(k, [0, 1])[1] for k in ("first", "an order line moved", "a scan rejected", "over half an hour", "Marg's stock at nothing", "the evening", "the next day")] == [False] * 7, [(x[0], x[1]) for x in L])
    ck("W24", "the order engine is not asked again for the same figures", S.get("first", [0, 0, 0])[2] > 0 and S.get("nothing changed", [0, 0, 9])[2] == 0, [(x[0], x[2]) for x in L])
    ck("W25", "Marg's stock at nothing raises the short orders, as before", S and len(S["Marg's stock at nothing"][3][1]) > len(S["first"][3][1]), S and (len(S["Marg's stock at nothing"][3][1]), len(S["first"][3][1])))
    ck("W26", "the rows carry the time of the last look", a.get("at"), a.get("at"))
    shutil.rmtree(T, ignore_errors=True); print("WALK %d/%d . the job with nothing to do: %s s of processor (the old %s s)" % (N[0], N[1], a.get("cpu"), b.get("cpu"))); sys.exit(0 if N[0] == N[1] else 1)


if __name__ == "__main__":
    part(*sys.argv[2:5]) if sys.argv[1] == "part" else main()
