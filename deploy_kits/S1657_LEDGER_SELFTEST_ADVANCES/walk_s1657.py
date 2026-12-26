"""walk_s1657.py -- S1657_LEDGER_SELFTEST_ADVANCES's proof: the staff ledger's own selftest on the nightly's fixed clock (15-Nov-2026,
doctor_probe.py's shim), run twice in throwaway folders -- (A) with ledger_advances.py importable beside it (as on the box), (B) without.
  python3 walk_s1657.py <staff_ledger.py> <ledger_advances.py>      prints PASS/FAIL per run and 'RESULT walk_s1657 n/2'.
A run is green only when the selftest passes AND S1335's page never fell back (a fault printed 'S1335 advances page failed').
On today's file (A) fails at check 85 (F-2436) -- the CONTROL."""
import os, shutil, subprocess, sys, tempfile
LED, ADV = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
SHIM = r'''
import sys, datetime as _dt, importlib.util, types
DAY = _dt.date.fromisoformat(sys.argv[2])
class FD(_dt.date):
    @classmethod
    def today(cls): return cls(DAY.year, DAY.month, DAY.day)
class FT(_dt.datetime):
    @classmethod
    def now(cls, tz=None):
        r = _dt.datetime.now(tz)
        return cls(DAY.year, DAY.month, DAY.day, r.hour, r.minute, r.second, tzinfo=r.tzinfo)
    @classmethod
    def today(cls): return cls.now()
shim = types.ModuleType("datetime"); shim.__dict__.update(_dt.__dict__); shim.date = FD; shim.datetime = FT
spec = importlib.util.spec_from_file_location("staff_ledger", sys.argv[1]); m = importlib.util.module_from_spec(spec)
sys.modules["staff_ledger"] = m
spec.loader.exec_module(m)
m.datetime = shim
m.selftest()
'''
ok_n = 0
for name, with_adv in (("A with ledger_advances.py beside it", True), ("B without it", False)):
    t = tempfile.mkdtemp(prefix="s1657_")
    try:
        code, sh = os.path.join(t, "code"), os.path.join(t, "shim")
        for d in (code, sh, os.path.join(t, "ledger"), os.path.join(t, "att")):
            os.makedirs(d)
        shutil.copy(LED, os.path.join(code, "staff_ledger.py"))
        if with_adv:
            shutil.copy(ADV, os.path.join(code, "ledger_advances.py"))
        open(os.path.join(sh, "fixed_clock.py"), "w").write(SHIM)
        env = dict(os.environ, LEDGER_DIR=os.path.join(t, "ledger"), ATT_BASE=os.path.join(t, "att"), TMPDIR=t,
                   STAFF_REGISTER_DB=os.path.join(t, "register_absent.db"), LEDGER_POLICY_SETTINGS=os.path.join(t, "policy_absent.json"),
                   PYTHONDONTWRITEBYTECODE="1", TZ="Asia/Kolkata", PYTHONPATH=code)
        p = subprocess.run([sys.executable, "-B", os.path.join(sh, "fixed_clock.py"), os.path.join(code, "staff_ledger.py"), "2026-11-15"],
                           capture_output=True, text=True, env=env, cwd=t, timeout=600)
        out = (p.stdout or "") + (p.stderr or "")
        bad = [ln for ln in out.splitlines() if "S1335 advances page failed" in ln and "No module named" not in ln]
        last = [ln for ln in out.splitlines() if "SELFTEST PASSED" in ln or "selftest check" in ln][-1:] or ["exit %d" % p.returncode]
        if bad:
            last = [bad[0] + " (the S1335 page fell back to the old one)"]
        good = p.returncode == 0 and "SELFTEST PASSED" in out and not bad
        ok_n += good
        print("%s %s: %s" % ("PASS" if good else "FAIL", name, last[0].strip()[:160]))
    finally:
        shutil.rmtree(t, ignore_errors=True)
UNIT = r'''
import importlib.util, sys
spec = importlib.util.spec_from_file_location("staff_ledger", sys.argv[1]); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m.advance_recovered = lambda i, rows=None: 0
m.advance_capitalised = lambda i, rows=None: 0
m.advance_lane = lambda a: "plain"
m.schedule_state = lambda r, month, rows: {"next_month": None, "next_amount": 0, "schedule": [], "months_left": 0, "defers": 0}
m.is_deferred = lambda i, month, rows: False
m.application_on_file = lambda i: True
m.month_plan = lambda month: {"rows": [], "closed": False}
m.hold_whole = lambda r: False
def row(i, who, amt, contra=None):
    return {"id": i, "staff": who, "category": "ADVANCE_ISSUE", "status": "APPROVED", "amount": amt, "contra_of": contra, "date_from": "2026-12-01"}
rows = [row("a1", "Alpha", 1000), row("a2", "Alpha", 500), row("a2c", "Alpha", -500, "a2"),
        row("b1", "Beta", 1000), row("b2", "Beta", 300), row("b2c", "Beta", -300, "b2")]
v = {d["staff"]: d["reversed"] for d in m.loans_view(rows, "2026-12")["staff"]}
e = m.loans_view([], "2026-12")["staff"]
print("UNIT", v, e)
print("UNITOK" if v == {"Alpha": 1, "Beta": 1} and e == [] else "UNITBAD")
'''
t = tempfile.mkdtemp(prefix="s1657u_")
try:
    open(os.path.join(t, "u.py"), "w").write(UNIT)
    env = dict(os.environ, LEDGER_DIR=os.path.join(t, "ledger"), ATT_BASE=os.path.join(t, "att"), TMPDIR=t, PYTHONDONTWRITEBYTECODE="1")
    os.makedirs(env["LEDGER_DIR"]); os.makedirs(env["ATT_BASE"])
    p = subprocess.run([sys.executable, "-B", os.path.join(t, "u.py"), LED], capture_output=True, text=True, env=env, cwd=t, timeout=120)
    out = (p.stdout or "") + (p.stderr or "")
    good = "UNITOK" in out
    ok_n += good
    print("%s C every person's corrected-entries count, and no tranche at all: %s" % ("PASS" if good else "FAIL",
          ([ln for ln in out.splitlines() if ln.startswith("UNIT ")] or [out.strip().splitlines()[-1] if out.strip() else "no output"])[0][:160]))
finally:
    shutil.rmtree(t, ignore_errors=True)
print("RESULT walk_s1657 %d/3" % ok_n)
