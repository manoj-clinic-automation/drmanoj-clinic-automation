"""walk_s1603.py NEW_DIR CTL_DIR DB -- S1603_ORDER_RULES_CLEAN's walk. NEW_DIR holds the order_rules.py under test, CTL_DIR the live one
(the control: run with NEW_DIR = CTL_DIR and it must go red). DB is a COPY of finance.db (never the live file). SPINE_DB names a copy of the
spine. Prints 'ok  Wn ...' / 'RED Wn ...' and 'WALK pass/total'. WALK_PROBES=0 skips the copies' old-beside-new (the control's fast run).
  S  the file itself: every function once, no '_before_' chain but the K-C shadow's one hook, the K-C names there, the retired settings gone
  U  the family rule on made-up rows (groups, the new pack joined, collapse, the pace summed) and the S994 holds inside a plan
  P  old beside new on the copy, next Monday: families OFF -- every answer equal but the retired settings and the basis-less on-the-way;
     families ON -- only the family lines and what follows them differ; no retired pack on the new list (FAMILY_ORDER 0)"""
import ast
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
RES = []


def check(name, ok, why=""):
    RES.append(bool(ok))
    print("%s %s%s" % ("ok " if ok else "RED", name, (" -- " + str(why)[:300]) if why else ""))


def static(d):
    src = open(os.path.join(d, "order_rules.py"), encoding="utf-8").read()
    t = ast.parse(src)
    names = [n.name for n in t.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))]
    dup = sorted({n for n in names if names.count(n) > 1})
    check("S1 every function defined once", not dup, "defined again: %s" % ", ".join(dup[:8]) if dup else "%d functions" % len(names))
    bound = set(names)
    for n in t.body:
        if isinstance(n, ast.Assign):
            bound |= {x.id for x in n.targets if isinstance(x, ast.Name)}
    chain = sorted(x for x in bound if "_before" in x and x != "_s644_shape_before_s994")
    check("S2 no '_before_' chain left (the K-C hook alone)", not chain, ", ".join(chain[:6]))
    kc = [x for x in ("rules", "rule_for", "cover_days", "model_qty", "_today", "_s644_shape_before_s994") if x not in bound]
    check("S3 the names the K-C shadow swaps are there", not kc, ", ".join(kc))
    called = {n.func.id for n in ast.walk(t) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    check("S4 the levels quantity is called by its hook name", "_s644_shape_before_s994" in called)
    for key in ("order.on_order_days", "order.in_transit_days", "order.engine_source"):
        check("S5 %s retired (no read, not on his card)" % key, ('"%s"' % key) not in src)
    need = ["plan", "interim_plan", "prepare_day", "_snapshot_inputs", "_s470_inputs", "_s470_pace", "_s470_purch", "_s470_snap", "_on_order_units",
            "days_left", "rule_for", "rules", "held_sets", "is_order_day", "next_order_day", "order_days_between", "cover_days", "rule_words",
            "needs_you_lines", "day_summary", "day_state", "_frozen", "_push", "_setting", "_short", "_rules_ok", "_s470_spine", "_s470_master",
            "_s470_days", "_s644_opts", "_s644_on", "_s454_basis", "_s454_source", "_ortho_norm", "_pa", "_k20", "_qw", "_dmy", "_dmy_short",
            "_int_setting", "_today", "ensure", "init", "tick", "item_names", "darpan_list_open", "darpan_list_time", "s997_add", "s997_tick",
            "s997_set_qty", "s997_remove", "s997_optional", "s997_covered_old", "_s997_on", "_s997_ready", "model_big_day", "model_cap_days",
            "model_interim_due", "model_interval", "model_level", "model_lot", "model_qty", "model_rate", "_s470_pack", "_s593_sf", "_s593_sw",
            "_audit", "SETTINGS", "SPINE_DIR", "S470_KEYS", "_S470", "_s470_purch", "_s470_snap", "rhythm"]
    miss = [x for x in need if x not in bound]
    check("S6 every name another file calls is there (%d)" % len(need), not miss, ", ".join(miss))


def units(d):
    """Run in a child: the module of d on made-up rows."""
    out = subprocess.run([sys.executable, "-B", "-W", "ignore", os.path.abspath(__file__), "--units", d], capture_output=True, text=True, timeout=300)
    for ln in (out.stdout or "").splitlines():
        if ln.startswith(("ok ", "RED")):
            check(ln[4:] if ln.startswith("RED") else ln[4:], ln.startswith("ok "))
    if out.returncode != 0 and "Traceback" in (out.stderr or ""):
        check("U0 the made-up rows ran", False, (out.stderr or "").strip().splitlines()[-1])


def units_child(d):
    sys.path.insert(0, d)
    os.chdir(d)
    import order_rules as OR                                          # noqa: E402

    def say(name, ok, why=""):
        print("%s %s%s" % ("ok " if ok else "RED", name, (" -- " + str(why)) if why else ""))

    class PA:
        @staticmethod
        def norm(s):
            return " ".join(str(s or "").upper().split()).rstrip(".").strip()
    pa = PA()
    fams = {}
    fam = dict(members=["ONKET DT", "ONKET DT 15T"], current="ONKET DT 15T", retired=["ONKET DT"])
    fams["ONKET DT"] = fams["ONKET DT 15T"] = fam
    fam2 = dict(members=["LINVIZ 600", "LINVIZ 600 6T"], current="LINVIZ 600", retired=["LINVIZ 600 6T"])
    fams["LINVIZ 600"] = fams["LINVIZ 600 6T"] = fam2
    fam3 = dict(members=["CORCIUM K2", "CORCIUM K2 15T"], current="CORCIUM K2 15T", retired=["CORCIUM K2"])
    fams["CORCIUM K2"] = fams["CORCIUM K2 15T"] = fam3

    def row(item, qty, size, key=None, n=1, **k):
        r = dict(item=item, qty=qty, packing="1*%d" % size, pack_size=size, _s470=dict(key=key or item[:20], family=n, lot=None, free=None, marg=float(qty), by="closing", approx=False))
        r.update(k)
        return r
    try:
        snap = {"ONKET DT": row("ONKET DT", 120, 10, marg_qty=100), "ONKET DT 15T": row("ONKET DT 15T", 45, 15),
                "LINVIZ 600 6T": row("LINVIZ 600 6T", 23, 6), "CORCIUM K2 15T": row("CORCIUM K2 15T", 30, 15), "PARA": row("PARA", 9, 10)}
        master = {"LINVIZ 600": ("LINVIZ 600", "1*10", 10)}
        g = OR._s1603_groups(pa, snap, fams, master)
        say("U1 a family on its current member, the retired pack under it", g.get("ONKET DT 15T") == ["ONKET DT 15T", "ONKET DT"], g)
        say("U2 a new pack Marg's list names but no capture holds joins at 0", g.get("LINVIZ 600") == ["LINVIZ 600", "LINVIZ 600 6T"] and snap["LINVIZ 600"]["qty"] == 0, g)
        say("U3 a family with one pack on the list stays as it was", "CORCIUM K2 15T" not in g and "CORCIUM K2" not in g, g)
        say("U4 no families, no groups", OR._s1603_groups(pa, dict(snap), None, master) == {})

        class SP:
            def __init__(s):
                s.d = {"ONKET DT": [("2026-12-20", 20.0), ("2026-12-21", 10.0)], "ONKET DT 15T": [("2026-12-21", 15.0), ("2026-12-22", 30.0)],
                       "PARA": [("2026-12-21", 4.0)]}

            def sales_daily(s, item, a, b):
                return [dict(date=x, units=u) for x, u in s.d.get(item, []) if a <= x <= b]

            def last_sale(s, item):
                v = s.d.get(item)
                return dict(date=v[-1][0]) if v else None

            def last_sale_day(s):
                return "2026-12-22"
        today = dt.date(2026, 12, 23)
        pf = OR._s470_pace(SP(), snap, today, 28, None, g)
        e = pf.get("ONKET DT 15T") or {}
        say("U5 fixed: the family's sales summed on the current pack (75 units / 28 days)", abs(float(e.get("rate_per_day") or 0) - 75.0 / 28) < 1e-9 and e.get("sell_days") == 3 and "ONKET DT" not in pf, e)
        say("U6 an item of one pack: its own pace, untouched", abs(float((pf.get("PARA") or {}).get("rate_per_day") or 0) - 4.0 / 28) < 1e-9)
        opts = dict(short=7, cap_pct=200, min_sell=3, big=28, new=28, margin=1, s994=True, nth=2)
        pl = OR._s470_pace(SP(), snap, today, 28, opts, g)
        e2 = pl.get("ONKET DT 15T") or {}
        say("U7 levels: summed day by day; the floor the 2nd largest day (S994 nth)", e2.get("big_day") == 25.0 and e2.get("big_day_on") == "2026-12-21" and getattr(OR._S994, "nth", 1) == 1, e2)
        purch = {"ONKET DT": dict(vendor="ESS KAY", suppliers={"ESS KAY"}, lot=250.0, free=0.2, first_buy="2025-01-10", rate_p=500),
                 "ONKET DT 15T": dict(vendor="ESS KAY", suppliers={"ESS KAY", "GUNINA"}, lot=None, free=None, first_buy="2026-12-16", rate_p=900),
                 "LINVIZ 600 6T": dict(vendor="KEDAR", suppliers={"KEDAR"}, lot=48.0, free=None, first_buy="2026-03-01", rate_p=182)}
        transit = {"ONKET DT": dict(units=100, order_id=7, vendor="", on_way=dict(units=100, order_id=7, sent="2026-12-12")),
                   "ONKET DT 15T": dict(units=30, order_id=9, vendor="", on_way=dict(units=30, order_id=9, sent="2026-12-20"))}
        pace = dict(pf)
        OR._s1603_collapse(snap, pace, purch, transit, g)
        c = snap.get("ONKET DT 15T") or {}
        say("U8 the stock summed in units on the current pack, the old pack gone", c.get("qty") == 165 and "ONKET DT" not in snap and c.get("marg_qty") == 145, c)
        p8 = purch.get("ONKET DT 15T") or {}
        say("U9 the lot falls back to the old pack's; the first buy the family's earliest", p8.get("lot") == 250.0 and p8.get("first_buy") == "2025-01-10" and c["_s470"]["lot"] == 250.0, p8)
        say("U10 the suppliers joined", p8.get("suppliers") == {"ESS KAY", "GUNINA"})
        t8 = transit.get("ONKET DT 15T") or {}
        say("U11 the on the way summed, the oldest order named", t8.get("units") == 130 and t8.get("order_id") == 7 and (t8.get("on_way") or {}).get("sent") == "2026-12-12" and "ONKET DT" not in transit, t8)
        say("U12 the retired pack's pace and purchase gone", "ONKET DT" not in pace and "ONKET DT" not in purch)
        f = c.get("_family") or {}
        say("U13 the row says its family", f.get("current") == "ONKET DT 15T" and f.get("units", {}).get("ONKET DT") == 120 and f.get("way", {}).get("ONKET DT") == 100, f)

        class PA2(PA):
            @staticmethod
            def _unit_word(packing, size):
                return "strip"

            @staticmethod
            def _staff_qty(strips, unit):
                return 10 if strips < 10 else int(-(-strips // 10) * 10)
        line = dict(order_strips=12, why=["x"], cover_days=14)
        lo = OR._line_out(PA2(), c, dict(on_hand=c["qty"]), line, 60.0, dict(rate_per_day=6.0, sell_days=3))
        say("U14 the line names the older pack and carries pack_family", lo.get("pack_family") == ["ONKET DT"] and any("older pack ONKET DT" in w and "120 tabs" in w and "100 tabs on the way" in w for w in lo["why"]), lo.get("why"))
        lot_line = dict(order_strips=17, why=[], cover_days=14, lot_based=True, model="levels")
        lo2 = OR._line_out(PA2(), snap["PARA"], dict(on_hand=9), lot_line, 10.0, dict(rate_per_day=1.0, sell_days=1))
        say("U15 a lot-based line keeps its lot (no 10-then-tens); the model word rides", lo2["qty"] == 17 and lo2["model"] == "levels" and "sell_days" not in lo2, lo2)
    except Exception as e:                                             # noqa: BLE001
        import traceback
        traceback.print_exc()
        say("U0 the family functions ran", False, repr(e)[:200])
    # S994 F3: the doctor's holds read inside a plan only
    import sqlite3
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    try:
        OR.ensure(con)
        real = OR._s994_hidden
        OR._s994_hidden = lambda c: {"WALK HELD": "stopped by the doctor"}
        try:
            a = OR.held_sets(con)
            OR._S994.plan = True
            b = OR.held_sets(con)
        finally:
            OR._S994.plan = False
            OR._s994_hidden = real
        say("U16 the doctor's holds inside a plan only (S994 F3)", "WALK HELD" not in a and b.get("WALK HELD") == "stopped by the doctor", (len(a), len(b)))
        say("U17 order.families is a setting (on), the three windows are not", OR._setting(con, "order.families") == "1"
            and not any(k in OR.SETTINGS for k in ("order.on_order_days", "order.in_transit_days", "order.engine_source")))
        say("U18 the owner's card keys without the retired three", not set(OR.S470_KEYS) & {"order.on_order_days", "order.in_transit_days", "order.engine_source"} and "order.pace_days" in OR.S470_KEYS)
    except Exception as e:                                             # noqa: BLE001
        say("U16 the holds ran", False, repr(e)[:200])


def probes(new, ctl, db):
    tmp = tempfile.mkdtemp(prefix="s1603w_", dir=os.environ.get("TMPDIR"))
    try:
        t = dt.date.fromisoformat(os.environ.get("WALK_DAY") or dt.date.today().isoformat())
        day = (t + dt.timedelta(days=(7 - t.weekday()) % 7 or 7)).isoformat()       # the next Monday: most suppliers are due
        fam_file = os.path.join(tmp, "fam.txt")
        r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-c",
                            "import sys,sqlite3; sys.path.insert(0, sys.argv[1]); import med_names; c=sqlite3.connect('file:%s?mode=ro' % sys.argv[2], uri=True); "
                            "f=med_names.families(c); print('\\n'.join(sorted({m for v in f.values() for m in v['members']})))", ctl, db],
                           capture_output=True, text=True, timeout=120)
        open(fam_file, "w").write(r.stdout)
        nfam = len([x for x in r.stdout.splitlines() if x.strip()])
        for fam in [x for x in (os.environ.get("WALK_FAMS") or "0,1").split(",") if x in ("0", "1")]:
            outs = {}
            for tag, d in (("old", ctl), ("new", new)):
                o = os.path.join(tmp, "%s-%s.json" % (tag, fam))
                p = subprocess.run([sys.executable, "-B", "-W", "ignore", os.path.join(HERE, "probe.py"), d, db, day, o, fam],
                                   capture_output=True, text=True, timeout=700)
                outs[tag] = o if os.path.exists(o) else None
                if not outs[tag]:
                    check("P %s families=%s probe ran" % (tag, fam), False, (p.stderr or "").strip().splitlines()[-1:])
            if not (outs["old"] and outs["new"]):
                continue
            c = subprocess.run([sys.executable, os.path.join(HERE, "cmp.py"), outs["old"], outs["new"], "6", fam_file], capture_output=True, text=True)
            head = (c.stdout or "").splitlines()
            import re
            m1 = re.search(r"(\d+) OTHER", head[0]) if head else None
            m2 = re.search(r"(\d+) on family lines", head[0]) if head else None
            other = int(m1.group(1)) if m1 else -1
            nf = int(m2.group(1)) if m2 else -1
            if fam == "0":
                check("P1 %s families OFF: old beside new, every answer equal but the retired settings" % day, other == 0 and nf == 0, " | ".join(head[:4]))
            else:
                check("P2 %s families ON (%d names): only the family lines and their totals differ" % (day, nfam), other == 0, " | ".join(head[:4]))
                R = json.load(open(outs["new"]))
                fo = R.get("family_order")
                check("P3 no retired pack on the new list (FAMILY_ORDER 0)", fo == [], fo)
                ko = R.get("kc_compute") or R.get("kc_exc")
                check("P4 the K-C shadow runs on the new file", isinstance(R.get("kc_compute"), dict) or ko is None, str(ko)[:120])
                check("P5 the new list's engine is the spine", R.get("engine") == "spine", R.get("engine"))
                lines = [l for v in (R.get("plan") or {}).get("vendors", {}).values() for l in v.get("lines") or []]
                fl = [l["item"] for l in lines if l.get("pack_family")]
                names = set(r.stdout.splitlines())
                bad = [l["item"] for l in lines if l.get("pack_family") and not set(l["pack_family"]) <= names]
                check("P6 a family line names only its own family's older packs (%d family lines)" % len(fl), not bad, bad)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--units":
        units_child(sys.argv[2])
        sys.exit(0)
    NEW, CTL, DB = (os.path.abspath(x) for x in sys.argv[1:4])
    static(NEW)
    units(NEW)
    if os.environ.get("WALK_PROBES", "1") != "0":
        probes(NEW, CTL, DB)
    print("WALK %d/%d" % (sum(RES), len(RES)))
