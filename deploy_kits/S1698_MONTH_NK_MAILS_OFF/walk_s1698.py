#!/usr/bin/env python3
"""walk_s1698.py -- S1698 (the parent, S804): the month view's NK Pathology head on a made-up NK reader; doctor_probe's mails; the legs file.
    walk_s1698.py <month_read.py> <doctor_probe.py> <freshness legs file>        Last line: RESULT walk_s1698 n/m"""
import importlib.util, json, os, sqlite3, sys, tempfile, types
MR, DP, LG = sys.argv[1:4]
res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  -- " + str(w)[:200]))
W = tempfile.mkdtemp(prefix="w1698_"); db = os.path.join(W, "lab.db"); sqlite3.connect(db).close()
fake = types.ModuleType("lab_month"); fake.J = types.SimpleNamespace(LAB_DB=db); CALLS = {}
def days(c, want):
    CALLS["ro"] = True
    try:
        c.execute("CREATE TABLE x (a)")
        CALLS["ro"] = False
    except sqlite3.OperationalError:
        pass
    return {d: {} for d in want}, FAKE_LEFT[0]
FAKE_LEFT = [0]
fake.days = days
fake.span = lambda m: [m + "-01", m + "-02"]
fake.whole = lambda c, D, m: {"m": m, "days": sorted(D), "lab": {"bills": 120, "du": 1500.0, "net": 50000.0}, "lab_net": 52000.0, "lab_after": 49000.0,
                              "cash": 30000.0, "upi": 18000.0, "dth_bills": 40000.0, "dth_net": 16000.0, "share": 0.4, "sugar": [30, 20], "sugar_net": 500.0, "net": 65500.0}
sys.modules["lab_month"] = fake
s = importlib.util.spec_from_file_location("mr1698", MR); M = importlib.util.module_from_spec(s)
try:
    s.loader.exec_module(M); ok("month_read loads", True)
except Exception as e:
    ok("month_read loads (%s)" % e, False); print("RESULT walk_s1698 0/1"); sys.exit(1)
ok("the NK head is there", hasattr(M, "_nk_head") and getattr(M, "NK_FROM", "") == "2026-12")
if hasattr(M, "_nk_head"):
    base = dict(heads=[dict(key="clinic", sub=dict(label="x", cash=100000, upi=50000, card=0, two=0, total=150000))],
                total=dict(label="December so far, grand total", cash=100000, upi=50000, card=0, two=0, total=150000), cash_p=100000, bank_p=50000, cash_pct=67, notes=[])
    M._revenue_before_s1698 = lambda *a: json.loads(json.dumps(base))
    un = []
    rv = M.revenue(None, {}, "2026-12", None, "running", un, None)
    h = rv["heads"][-1]
    ok("December: an NK Pathology head", h.get("key") == "nk" and h.get("title") == "NK Pathology")
    ok("lab.db opened read-only", CALLS.get("ro") is True)
    ok("its three lines: lab net, DTH share, sugar", [r["label"].split(" --")[0] for r in h["rows"]] == ["Lab", "DTH", "Sugar tests"])
    ok("lab after charges, in paise", h["rows"][0]["total"] == 4900000 and h["rows"][0]["cash"] == 3000000 and h["rows"][0]["upi"] == 1800000)
    ok("DTH 40% and sugar", h["rows"][1]["total"] == 1600000 and "40%" in h["rows"][1]["label"] and h["rows"][2]["total"] == 50000)
    ok("subtotal = 65,500", h["sub"]["total"] == 6550000)
    ok("the grand total takes it", rv["total"]["total"] == 150000 + 6550000 and rv["total"]["cash"] == 100000 + 3000000)
    ok("cash share recomputed", rv["cash_pct"] == int(round(100.0 * 3100000 / (3100000 + 1850000))))
    ok("the head opens NK's month page for that month", h["href"] == "/finance/lab/month?m=2026-12")
    ok("links to work, patients, due, year", [l["t"] for l in h["links"]] == ["month", "work", "patients", "due", "year"])
    ok("still due named", "still due" in h["rows"][0]["note"])
    rv = M.revenue(None, {}, "2026-11", None, "ended", [], None)
    ok("November: no NK head", all(x.get("key") != "nk" for x in rv["heads"]))
    FAKE_LEFT[0] = 3
    rv = M.revenue(None, {}, "2026-12", None, "running", [], None)
    ok("days still being read: said", "3 day(s)" in rv["heads"][-1].get("empty", ""))
    fake.whole = lambda c, D, m: (_ for _ in ()).throw(RuntimeError("boom"))
    un = []
    rv = M.revenue(None, {}, "2026-12", None, "running", un, None)
    ok("a fault: 'NK Pathology: not read', the total untouched", rv["heads"][-1]["title"] == "NK Pathology: not read" and rv["total"]["total"] == 150000 and un)
t = open(DP, encoding="utf-8").read()
ok("the doctor no longer expects the three report mails", "\nMAILS = ()" in t)
L = json.load(open(LG, encoding="utf-8"))["legs"]
names = [l["name"] for l in L]
ok("the two mail-only legs out, the rest kept", "daily call digest" not in names and "attendance mailer" not in names and len(L) >= 50 and "VPS health report" in names)
print("RESULT walk_s1698 %d/%d" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)
