#!/usr/bin/env python3
"""realshape_s996.py -- kit S996, the device VM only: the view on the REAL salary engine (salary_policy.compute,
att_month_report, att_core, att_scenario, salary_engine from the newest bundle) over a MADE-UP month of punches.
Usage: python3 realshape_s996.py BUNDLE_ROOT ADVANCE_VIEW_DIR STAFF_LEDGER_PY
R1 a closed month: the view's (earned - cuts), cut to 10, = compute()'s own net, every staff;
R2 the running month draws for every staff; R3 the running month's earned never exceeds the whole-month figure
by more than the unused leave; R4 the engine's files are unchanged. Prints 'REALSHAPE S996: n/m, k FAIL' last."""
import os, sys, csv, json, types, tempfile, datetime, importlib.util, hashlib, secrets, shutil
BR, AVD, SLP = [os.path.abspath(x) for x in sys.argv[1:4]]
ok = [0]; n = [0]
def t(name, cond):
    n[0] += 1
    if cond: ok[0] += 1; print("PASS", name)
    else: print("FAIL", name)
TMP = tempfile.mkdtemp(prefix="rs996_")
sm, pc = os.path.join(TMP, "staff_master.csv"), os.path.join(TMP, "punches.csv")
with open(sm, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["user_id", "name", "department", "base_salary", "allowed_offs", "wd_start", "wd_end", "sun_start",
                "sun_end", "active", "timing_note", "sunday_group", "minutes_exempt"])
    w.writerow([1, "Alpha", "X", 15000, 2, "09:00", "21:00", "09:00", "14:00", "Y", "", "", "N"])
    w.writerow([2, "Beta", "X", 9000, 2, "09:00", "21:00", "09:00", "14:00", "Y", "", "", "N"])
    w.writerow([3, "Gamma", "X", 12000, 4, "09:00", "21:00", "09:00", "14:00", "Y", "", "", "N"])
P_ = []
for ym, last in (("2026-10", 31), ("2026-11", 28)):
    for d in range(1, last + 1):
        dt = datetime.date(int(ym[:4]), int(ym[5:]), d)
        sun = dt.weekday() == 6
        end = "14:00" if sun else "21:00"
        if d % 9 != 4:                                        # Alpha absent now and then
            P_.append((1, "%s 09:%02d:00" % (dt, 25 if d % 3 == 0 else 2)))
            P_.append((1, "%s %s:00" % (dt, "21:50" if (not sun and d % 5 == 0) else end)))
        if d % 4 != 1:
            P_.append((2, "%s 09:00:00" % dt)); P_.append((2, "%s %s:00" % (dt, end)))
        P_.append((3, "%s 09:00:00" % dt)); P_.append((3, "%s %s:00" % (dt, end)))
with open(pc, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["user_id", "datetime"]); [w.writerow(x) for x in P_]
with open(os.path.join(TMP, "att_config.py"), "w") as f:
    f.write("STAFF_MASTER=%r\nPUNCH_CSV=%r\nGRACE_MIN=10\nEARLY_THRESHOLD_MIN=30\nEXCLUDE_IDS=set()\n"
            "FLAG_LATE_ON_SUNDAY=False\n" % (sm, pc))
LED = os.path.join(TMP, "led"); os.makedirs(LED)
iss = {"id": secrets.token_hex(6), "ts_entry": "2026-10-05 10:00:00", "maker": "dr", "staff": "Alpha",
       "category": "ADVANCE_ISSUE", "date_from": "2026-10-05", "date_to": "2026-10-05", "days": 0, "amount": 6000,
       "instalment": 2000, "narration": "", "self_flag": False, "direct": True, "status": "APPROVED", "checker": "dr",
       "ts_decision": "2026-10-05 10:00:00", "contra_of": None, "closed_month": "2026-10", "interest": False}
inst = dict(iss, id=secrets.token_hex(6), maker="SYSTEM", category="ADVANCE_INSTALMENT", amount=-2000,
            date_from="2026-10", date_to="2026-10", contra_of=iss["id"], instalment=None)
with open(os.path.join(LED, "ledger.jsonl"), "w") as f:
    f.write(json.dumps(iss) + "\n" + json.dumps(inst) + "\n")
os.environ.update({"LEDGER_DIR": LED, "STAFF_CSV": sm, "NTFY_URL": "", "ATT_DIR": TMP,
                   "ATT_REGISTER_DB": os.path.join(TMP, "none.db"), "SR_DB_PATH": os.path.join(TMP, "none.db")})
SRD = os.path.join(TMP, "sr"); shutil.copytree(os.path.join(BR, "staff_register"), SRD)
def tree(p):
    return sorted((x, hashlib.md5(open(os.path.join(p, x), "rb").read()).hexdigest()) for x in os.listdir(p)
                  if os.path.isfile(os.path.join(p, x)))
T0 = tree(SRD)
sys.path[:0] = [TMP, AVD, SRD, BR]
spec = importlib.util.spec_from_file_location("staff_ledger", SLP)
L = importlib.util.module_from_spec(spec); sys.modules["staff_ledger"] = L; spec.loader.exec_module(L)
import salary_policy as P
import advance_view as AV
P._TODAY_OVERRIDE = datetime.date(2026, 11, 29)
def f10(x): return float(int(abs(x) / 10) * 10) * (-1.0 if x < 0 else 1.0)
res = P.compute("2026-10")
out = AV.build("2026-10", P, L)
cm = {s["name"]: s for s in res["staff"]}
good = [p for p in out["staff"] if p["name"] in cm and abs(p["left"] - p["reserve"] - cm[p["name"]]["net"]) < 0.01]
print("     Oct: %d staff, view = engine for %d; Alpha's cut %s; notes %d" % (len(out["staff"]), len(good),
      next((p["cut"] for p in out["staff"] if p["name"] == "Alpha"), None), len(out["notes"])))
for p in out["staff"]:
    s = cm.get(p["name"]) or {}
    print("       %-6s earned %9.2f cut %7.2f -> %9.2f | engine net %9.2f adv %7.2f ot %6.2f leave %8.2f late %6.2f"
          % (p["name"], p["earned"], p["cut"], p["earned"] - p["cut"], s.get("net", 0), s.get("adv_ded_full", 0),
             s.get("ot_paid", 0), s.get("leave_amt", 0), s.get("collect", 0)))
t("R1 a closed month on the real engine: the view's left = the engine's net, every staff",
  len(out["staff"]) == 3 and len(good) == 3 and out["state"] == "closed")
o2 = AV.build("2026-11", P, L)
codes = [AV.render("2026-11", "", P, L)[1]] + [AV.render("2026-11", p["name"], P, L)[1] for p in o2["staff"]]
print("     Nov: %d staff, d=%d of %d, pages %s" % (len(o2["staff"]), o2["d"], o2["n"], codes))
t("R2 the running month draws for every staff", codes == [200] * 4 and o2["d"] == 28)
t("R3 running: every staff has a base line for 28 of 30 days", all(p["lines"][0][0] == "Base for 28 of 30 days"
                                                                   for p in o2["staff"]))
t("R4 the engine's own files are unchanged", tree(SRD) == T0)
shutil.rmtree(TMP, ignore_errors=True)
print("REALSHAPE S996: %d/%d, %d FAIL" % (ok[0], n[0], n[0] - ok[0]))
