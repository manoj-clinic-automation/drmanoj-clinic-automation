#!/usr/bin/env python3
"""walk_s1056.py -- kit S1056_KC_SHADOW's walk. On a COPY of finance.db (never the live file) with the app folder given:
    python3 -B walk_s1056.py APP_DIR DB_COPY [--control]
SPINE_DB must name a spine file (opened read-only). Ends with 'S1056 walk n/m' (or, with --control, 'CONTROL: n/m went red as they must').
--control runs the same checks against APP_DIR WITHOUT order_kc.py (the live folder today): every check must go red."""
import datetime as dt, hashlib, json, os, sqlite3, sys
APP, DBP = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
CONTROL = "--control" in sys.argv
if APP == os.path.dirname(os.path.abspath(__file__)):
    sys.exit("never import from the walk's own folder (F-1756)")
HERE_W = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != HERE_W]   # the kit folder holds order_kc.py: never import it from there (F-1756)
sys.path.insert(0, APP)
os.environ["FINANCE_DB"] = DBP
R = []
def ck(name, fn):
    try:
        ok = bool(fn())
        why = ""
    except Exception as e:                                       # noqa: BLE001
        ok, why = False, " (%s: %s)" % (type(e).__name__, str(e)[:140])
    R.append(ok)
    print(("ok   " if ok else "RED  ") + name + why, flush=True)
try:
    import order_rules as o
    import order_kc as k
except Exception as e:                                           # noqa: BLE001
    o = k = None
    print("NOTE import: %r" % (e,))
con = sqlite3.connect(DBP, timeout=60); con.row_factory = sqlite3.Row
BIG3 = {"KEDAR PHARMACEUTICAL", "SHIVAAZ FORMULATIONS", "GUNINA PHARMACEUTICALS PVT LTD"}
MON, TUE, THU, FRI, MON2 = (dt.date(2026, 12, 7), dt.date(2026, 12, 8), dt.date(2026, 12, 10), dt.date(2026, 12, 11), dt.date(2026, 12, 14))
def tabsum(c):
    out = {}
    for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'order_kc_%' AND name NOT LIKE 'sqlite_%' ORDER BY name"):
        h = hashlib.md5()
        for row in c.execute("SELECT * FROM \"%s\"" % t):
            h.update(repr(tuple(row)).encode())
        out[t] = h.hexdigest()
    return out
def setting_rows(c):
    return {r[0]: r[1] for r in c.execute("SELECT key, value FROM setting")}
before_tabs = tabsum(con); before_set = setting_rows(con); con.close()
res = {}
def seed():
    c = sqlite3.connect(DBP); r1 = k.seed(c); r2 = k.seed(c)
    rows = k.rhythm_rows(c); n_aud = c.execute("SELECT COUNT(*) FROM order_kc_audit").fetchone()[0]
    dealers = {x[0] for x in c.execute("SELECT supplier_norm FROM order_supplier_rule")}
    c.close(); res.update(seed=(r1, r2, rows, n_aud, dealers)); return True
ck("W00 seed runs (twice)", seed)
ck("W01 seed: a row per dealer; big three Mon+Fri; YUVIKA weekly Mon; the rest weekly / fortnightly Mon from 07-Dec; audited",
   lambda: (lambda r1, r2, rows, n, ds: ds <= set(rows) and all(rows[b]["cadence"] == "custom" and rows[b]["order_days"] == "MON,FRI" for b in BIG3)
            and all(v["order_days"] == "MON" for s, v in rows.items() if s not in BIG3)
            and all(v["anchor_date"] == "2026-12-07" for v in rows.values() if v["cadence"] == "fortnightly")
            and any("YUVIKA" in s and v["cadence"] == "weekly" for s, v in rows.items())
            and r1["made"] + r1["kept"] == len(rows) and n >= len(rows) > 20)(*res["seed"]))
ck("W02 seed again: nothing made, nothing changed", lambda: res["seed"][1]["made"] == 0)
def run(day):
    r = k.shadow(DBP, day)
    c = sqlite3.connect(DBP); c.row_factory = sqlite3.Row
    rows = [dict(x) for x in c.execute("SELECT * FROM order_kc_line WHERE day=?", (day.isoformat(),))]
    run_ = c.execute("SELECT * FROM order_kc_run WHERE day=?", (day.isoformat(),)).fetchone()
    c.close()
    due = set((run_["due"] or "").split(",")) - {""} if run_ else None
    res[day] = dict(r=r, rows=rows, due=due)
    return r
def dealers_active():
    c = sqlite3.connect(DBP)
    s = {x[0] for x in c.execute("SELECT supplier_norm FROM order_supplier_rule WHERE COALESCE(paused,0)=0")}
    c.close(); return s
ck("W03 Monday 07-Dec (the first every-second Monday): every dealer due", lambda: run(MON) and res[MON]["due"] == dealers_active())
ck("W04 Friday 11-Dec: the big three only", lambda: run(FRI) and res[FRI]["due"] == BIG3)
ck("W05 Tuesday 08-Dec: no dealer due, no due line", lambda: run(TUE) is not None and res[TUE]["due"] == set()
   and not any(x["due"] and x["kind"] == "fixed" for x in res[TUE]["rows"]))
ck("W06 Thursday 10-Dec: nothing due and no urgent line (Thursdays skipped)", lambda: run(THU) is not None and res[THU]["due"] == set()
   and not any(x["kind"] == "interim" for x in res[THU]["rows"])
   and all("THU" in k.overlay(dict(supplier_norm=s, blocked_days=b), res["seed"][2], 7, "2026-12-07")["blocked_days"].split(",")
           for s in BIG3 for b in ("SUN", "", "SUN,THU")))
ck("W07 Monday 14-Dec: big three + weekly dealers, no fortnightly dealer", lambda: run(MON2) is not None and BIG3 <= res[MON2]["due"]
   and not any(v["cadence"] == "fortnightly" for s, v in res["seed"][2].items() if s in res[MON2]["due"]))
def lead_of():
    c = sqlite3.connect(DBP)
    d = {x[0]: (int(x[1] or 1), int(x[2] or 0)) for x in c.execute("SELECT supplier_norm, lead_days, single_source_extra FROM order_supplier_rule")}
    ex = int((c.execute("SELECT value FROM setting WHERE key='order.single_source_extra_days'").fetchone() or [3])[0])
    c.close(); return d, ex
def cover_ok(day, gap):
    leads, ex = lead_of(); n = 0
    for x in res[day]["rows"]:
        if x["kind"] != "fixed" or not x["due"] or x["supplier_norm"] not in leads or x["cover_days"] is None:
            continue
        ld, sse = leads[x["supplier_norm"]]
        want = {gap(x["supplier_norm"]) + ld + 7}
        if sse:
            want.add(gap(x["supplier_norm"]) + ld + 7 + ex)
        want = {min(w, 45) for w in want}
        if int(x["cover_days"]) not in want:
            print("NOTE cover %s %s %s want %s" % (x["supplier_norm"][:10], x["item"], x["cover_days"], sorted(want)))
            return False
        n += 1
    return n > 0
rows_ = lambda: res["seed"][2]
ck("W08 Monday cover = days to the dealer's next K-C day + lead + 7 (big three to Friday; weekly +7; fortnightly +14)",
   lambda: cover_ok(MON, lambda s: 4 if s in BIG3 else (7 if rows_().get(s, {}).get("cadence") == "weekly" else 14)))
ck("W09 Friday cover = 3 days (to Monday) + lead + 7", lambda: cover_ok(FRI, lambda s: 3))
BAD = ("usual lot", "box of", "cover cap", "cut to the cover", "one lot")
ck("W10 no usual lot, no box, no cover cap in any K-C line; strips by the owner's rule (10, then tens)",
   lambda: all(not any(b in w for b in BAD for w in json.loads(x["why"] or "[]")) for d in (MON, FRI, MON2) for x in res[d]["rows"])
   and all((x["qty"] >= 10 and int(x["qty"]) % 10 == 0) for d in (MON, FRI) for x in res[d]["rows"] if str(x["unit"]).startswith("strip") and x["kind"] == "fixed"))
def _plain(d):
    d = json.loads(json.dumps(d, sort_keys=True, default=str))
    (d.get("inputs") or {}).pop("made_at", None)                 # the clock the engine stamps on its note
    return json.dumps(d, sort_keys=True)
DB2 = DBP + ".w11"
def _second_copy():
    s = sqlite3.connect(DBP); d = sqlite3.connect(DB2); s.backup(d); d.close(); s.close()
def untouched():
    _second_copy()
    c = sqlite3.connect(DB2); c.row_factory = sqlite3.Row
    ids = (o.rules, o.rule_for, o.cover_days, o._s644_shape_before_s994, o.model_qty, o._pa().plan_line, o._today)
    p1 = _plain(o.plan(c, MON))
    k.compute(c, MON)
    p2 = _plain(o.plan(c, MON))
    ids2 = (o.rules, o.rule_for, o.cover_days, o._s644_shape_before_s994, o.model_qty, o._pa().plan_line, o._today)
    c.close(); return p1 == p2 and all(a is b for a, b in zip(ids, ids2)) and os.environ.get("ORDER_TODAY") is None
ck("W11 the live engine in the same process: the same list before and after K-C, every swapped name back", untouched)
def after_fault():
    keep = o.plan
    def boom(*a, **kw):
        raise RuntimeError("made-up fault")
    rules0 = o.rules
    c = sqlite3.connect(DB2); c.row_factory = sqlite3.Row
    o.plan = boom
    try:
        k.compute(c, MON)
    except RuntimeError:
        pass
    finally:
        o.plan = keep
        c.close()
    return o.rules is rules0 and o.cover_days.__name__ == "cover_days"
ck("W12 a fault inside K-C's run: every swapped name still put back", after_fault)
def nothing_else():
    c = sqlite3.connect(DBP)
    t2, s2 = tabsum(c), setting_rows(c); c.close()
    new = {x for x in s2 if x not in before_set}
    moved = sorted(t for t in set(t2) | set(before_tabs) if t != "setting" and t2.get(t) != before_tabs.get(t))
    chg = sorted(x for x in before_set if s2.get(x) != before_set[x])
    if moved or chg or not new <= set(k.SETTINGS):
        print("NOTE moved tables %s; changed settings %s; new settings %s" % (moved[:8], chg[:8], sorted(new - set(k.SETTINGS))[:8]))
    return t2.keys() - {"setting"} == before_tabs.keys() - {"setting"} and all(t2[t] == before_tabs[t] for t in t2 if t != "setting") \
        and new <= set(k.SETTINGS) and set(k.SETTINGS) <= set(s2) and all(s2[x] == before_set[x] for x in before_set)
ck("W13 nothing else written: every other table byte-equal, the settings only gain kc.*", nothing_else)
def rerun():
    n1 = len(res[MON]["rows"])
    c = sqlite3.connect(DBP)
    c.execute("INSERT INTO order_kc_line (day, supplier_norm, kind, item, due) VALUES (?,?,?,?,1)", (MON.isoformat(), "MADE UP", "fixed", "ZZ STALE"))
    c.commit(); c.close()
    run(MON); n2 = len(res[MON]["rows"])
    c = sqlite3.connect(DBP); n3 = c.execute("SELECT COUNT(*) FROM order_kc_run WHERE day=?", (MON.isoformat(),)).fetchone()[0]; c.close()
    return n1 == n2 and n3 == 1 and n1 > 0 and not any(x["item"] == "ZZ STALE" for x in res[MON]["rows"])
try:
    os.remove(DB2)
except OSError:
    pass
ck("W14 the same day run again: replaced whole (a stale line gone), not doubled", rerun)
def off():
    c = sqlite3.connect(DBP); c.execute("UPDATE setting SET value='0' WHERE key='kc.on'"); c.commit()
    r = k.shadow(DBP, dt.date(2026, 12, 12))
    n = c.execute("SELECT COUNT(*) FROM order_kc_line WHERE day='2026-12-12'").fetchone()[0]
    c.execute("UPDATE setting SET value='1' WHERE key='kc.on'"); c.commit(); c.close()
    return r.get("off") is True and n == 0
ck("W15 kc.on = 0: nothing computed, nothing written", off)
def cmp_():
    c = sqlite3.connect(DBP); x = k.compare(c, MON.isoformat()); c.close()
    return x["shared"] == x["kc_higher"] + x["equal"] + x["kc_lower"] and x["kc_due_lines"] > 0
ck("W16 compare(): K-C against the day's real order adds up", cmp_)
n = sum(R)
if CONTROL:
    print("CONTROL: %d/%d went red as they must" % (len(R) - n, len(R)) if n == 0 else "CONTROL: only %d/%d went red" % (len(R) - n, len(R)))
else:
    print("S1056 walk %d/%d" % (n, len(R)))
