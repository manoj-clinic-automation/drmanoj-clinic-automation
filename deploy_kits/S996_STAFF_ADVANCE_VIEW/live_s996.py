#!/usr/bin/env python3
"""live_s996.py -- kit S996 on the box, READ ONLY, before anything is placed. Counts only: no name, no figure.
Usage: python3 live_s996.py NEW_ADVANCE_VIEW_PY REGISTER_DIR
  L1 THE CONTROL: the newest LOCKED month -- per staff, the view's (earned - cuts), cut to the 10 rupees as the
     sheet does, equals salary_policy.compute()'s own net;  L2 and the locked sheet's frozen net (a staff whose
     figures moved since the lock, as the salary desk itself reports, is counted aside);
  L3 the running month: the list page and every person's page draw;  L4 the stores the view reads are unchanged.
Prints 'LIVE S996: n/m, k FAIL' last."""
import os, sys, hashlib, sqlite3, importlib.util, datetime
AVP, RDIR = [os.path.abspath(x) for x in sys.argv[1:3]]
ok = [0]; n = [0]
def t(name, cond):
    n[0] += 1
    if cond: ok[0] += 1; print("PASS", name)
    else: print("FAIL", name)
def md5(p):
    try: return hashlib.md5(open(p, "rb").read()).hexdigest()
    except OSError: return "ABSENT"
LDIR = os.environ.get("LEDGER_DIR", "/root/staff_ledger")
WATCH = [os.path.join(RDIR, x) for x in ("staff_register.db", "salary_policy_settings.json", "hold_ledger.jsonl",
                                         "loan_pages.json")] + [os.path.join(LDIR, "ledger.jsonl")]
H0 = {p: md5(p) for p in WATCH}
for d in (RDIR, "/root"):
    if d not in sys.path: sys.path.append(d)
os.environ.setdefault("ATT_REGISTER_DB", os.path.join(RDIR, "staff_register.db"))
import salary_policy as P
spec = importlib.util.spec_from_file_location("advance_view", AVP)
AV = importlib.util.module_from_spec(spec); sys.modules["advance_view"] = AV; spec.loader.exec_module(AV)
spec = importlib.util.spec_from_file_location("sr_live", os.path.join(RDIR, "staff_register.py"))
R = importlib.util.module_from_spec(spec); sys.modules["sr_live"] = R; spec.loader.exec_module(R)
con = sqlite3.connect("file:%s?mode=ro" % os.path.join(RDIR, "staff_register.db"), uri=True)
con.row_factory = sqlite3.Row
lr = con.execute("SELECT ym, report_html, total_payout FROM locked_run WHERE status='locked' ORDER BY ym DESC LIMIT 1").fetchone()
con.close()
t("L0 a locked month to check against", lr is not None)
def floor10(x):
    return float(int(abs(x) / 10) * 10) * (-1.0 if x < 0 else 1.0)
def control(lr):
    ym = lr["ym"]
    out = AV.build(ym, P)
    res = P.compute(ym)
    cmp_ = {s["name"]: s for s in res["staff"]}
    eq = dif = 0
    for p in out["staff"]:
        st = cmp_.get(p["name"])
        got = round(p["left"] - p["reserve"], 2)
        if st is not None and abs(got - float(st["net"])) < 0.01:
            eq += 1
        else:
            dif += 1
    print("     control month %s: %d staff . view = salary engine for %d . differ %d . notes %d"
          % (ym, len(out["staff"]), eq, dif, len(out["notes"])))
    t("L1 the view's left-to-give for the locked month = the salary engine's own net, every staff",
      out["staff"] and dif == 0 and out["state"] == "closed")
    snap, err = R.locked_snapshot(lr["report_html"], lr["total_payout"])
    if not snap:
        print("     the locked sheet could not be read: %s" % err)
        t("L2 the locked sheet read", False)
    else:
        moved = {d["name"].strip().lower() for d in R.locked_differences(snap, res["staff"], P.money)}
        byv = {p["name"].strip().lower(): p for p in out["staff"]}
        same = aside = bad = 0
        for r in snap:
            k = r["name"].strip().lower()
            p = byv.get(k)
            if k in moved:
                aside += 1; continue
            got = round(p["left"] - p["reserve"], 2) if p else None
            if got is not None and abs(got - r["vals"]["net"]) < 0.01: same += 1
            else: bad += 1
        print("     the locked %s sheet: %d rows . equal %d . moved since the lock %d (the desk says so) . differ %d"
              % (ym, len(snap), same, aside, bad))
        t("L2 the view equals the locked sheet's net for every staff not moved since the lock", bad == 0 and same > 0)
if lr:
    try:
        control(lr)
    except Exception as e:                                   # noqa: BLE001
        print("     the control could not run: %s" % type(e).__name__)
        t("L1 the control ran", False)
cur = datetime.date.today().strftime("%Y-%m")
try:
    o2 = AV.build(cur, P)
    h, c = AV.render(cur, "", P)
    codes = [c] + [AV.render(cur, p["name"], P)[1] for p in o2["staff"]]
    print("     running month %s: %d staff . %d pages drew . cuts known %s . shortfalls %d . pending %d"
          % (cur, len(o2["staff"]), codes.count(200), "yes" if o2["plan_ok"] else "no",
             sum(1 for p in o2["staff"] if p["left"] < 0), sum(p["pending"] for p in o2["staff"])))
    t("L3 the running month: the list and every person's page draw", codes.count(200) == len(codes) and len(codes) > 1)
except Exception as e:
    print("     running month: %s" % type(e).__name__)
    t("L3 the running month: the list and every person's page draw", False)
H1 = {p: md5(p) for p in WATCH}
print("     stores watched %d . changed %d" % (len(WATCH), sum(1 for p in WATCH if H0[p] != H1[p])))
t("L4 the register db, the settings, the hold ledger and the staff ledger are unchanged", H0 == H1)
print("LIVE S996: %d/%d, %d FAIL" % (ok[0], n[0], n[0] - ok[0]))
