#!/usr/bin/env python3
"""walk_s996.py -- kit S996 (the parent, S559, 29-Nov-2026): the staff-advance view on MADE-UP data only.
Usage: python3 walk_s996.py DIR     (DIR holds staff_register/staff_register.py [+ advance_view.py] and staff_ledger.py)
On the kit's TO folder every check passes; on the live files (no advance_view, no route, no prefill) it goes RED.
Nothing outside a temp folder is read or written: the salary engine is a made-up stand-in (its numbers worked the way
salary_policy.compute works them), the ledger is the real staff_ledger.py on a made-up ledger.jsonl.
Prints 'WALK S996: n/m, k FAIL' last."""
import os, sys, json, types, shutil, tempfile, datetime, calendar, importlib.util, hashlib, re, secrets

D = os.path.abspath(sys.argv[1])
ok = [0]; n = [0]
def t(name, cond):
    n[0] += 1
    if cond: ok[0] += 1; print("PASS", name)
    else: print("FAIL", name)
def done():
    print("WALK S996: %d/%d, %d FAIL" % (ok[0], n[0], n[0] - ok[0])); sys.exit(0)

TMP = tempfile.mkdtemp(prefix="w996_")
LED = os.path.join(TMP, "ledger"); os.makedirs(LED)
CSV = os.path.join(TMP, "staff_master.csv")
NAMES = ["Rakesh", "Kavita", "Pooja", "Vinod", "<b>Odd</b>"]
with open(CSV, "w", encoding="utf-8") as f:
    f.write("name,active\n" + "".join("%s,Y\n" % x for x in NAMES))
os.environ.update({"LEDGER_DIR": LED, "STAFF_CSV": CSV, "NTFY_URL": ""})
TODAY = datetime.date.today()
CUR = TODAY.strftime("%Y-%m")
def ymadd(ym, k):
    y, m = int(ym[:4]), int(ym[5:7]) + k
    while m < 1: y, m = y - 1, m + 12
    while m > 12: y, m = y + 1, m - 12
    return "%04d-%02d" % (y, m)
PREV, NEXT = ymadd(CUR, -1), ymadd(CUR, 1)

def row(staff, cat, amount, date, **kw):
    r = {"id": secrets.token_hex(6), "ts_entry": date + " 10:00:00", "maker": "dr", "staff": staff, "category": cat,
         "date_from": date, "date_to": date, "days": 0, "amount": amount, "instalment": None, "narration": "",
         "self_flag": False, "direct": True, "status": "APPROVED", "checker": "dr", "ts_decision": date + " 10:00:00",
         "contra_of": None, "closed_month": "", "interest": False}
    r.update(kw); return r
old = row("Vinod", "ADVANCE_ISSUE", 1000, PREV + "-03", instalment=1000, against_month=PREV)
rows = [old, row("Vinod", "ADVANCE_INSTALMENT", -1000, PREV, contra_of=old["id"], maker="SYSTEM", closed_month=PREV)]
old["closed_month"] = PREV
a9 = row("Rakesh", "ADVANCE_ISSUE", 9000, CUR + "-01", instalment=9000,
         schedule=[{"month": CUR, "amount": 3000}, {"month": NEXT, "amount": 6000}])
a2 = row("Rakesh", "ADVANCE_ISSUE", 2000, CUR + "-01", instalment=2000, against_month=CUR)
ap = row("Pooja", "ADVANCE_ISSUE", 12000, CUR + "-01", instalment=12000, against_month=CUR)
pend = row("Kavita", "ADVANCE_ISSUE", 1500, CUR + "-01", instalment=1500, against_month=CUR, status="PENDING", direct=False)
rows += [a9, a2, ap, pend]
with open(os.path.join(LED, "ledger.jsonl"), "w", encoding="utf-8") as f:
    for r in rows: f.write(json.dumps(r) + "\n")
with open(os.path.join(LED, "users.json"), "w", encoding="utf-8") as f:
    json.dump({}, f)
def tree_md5(p):
    h = hashlib.md5()
    for root, _d, fs in sorted(os.walk(p)):
        for x in sorted(fs):
            h.update(x.encode()); h.update(open(os.path.join(root, x), "rb").read())
    return h.hexdigest()
LED0 = tree_md5(LED)

# ---- the made-up salary engine: compute()'s own arithmetic, on fixed inputs
S = {"day_divisor": 30.5, "ot_pay": 1}
def mk(name, base, leaves_w, offs, collect=0, late_min=0, marks=0, held=0, prior=0, fu=0, fe=0, dress=0, dd=0,
       icard=0, idays=0, ot_min=0, rate=None, extra=0, ed=0, outst=0, od=0, night=0, manual=0, adv_ded=0,
       advm=None, present=20, ot_pay=1, zero_leave=False, priv=None):
    day = base / S["day_divisor"]
    leave = 0.0 if zero_leave else round((leaves_w - offs) * day, 2)
    rate = rate if rate is not None else base / (30.0 * 720)
    ot_rs = round(ot_min * rate * 2, 2) if ot_min else 0.0
    ot_paid = ot_rs if ot_pay else 0.0
    duty = round(night + extra + outst, 2)
    ded = round(collect + leave + fu + fe + dress + icard + prior, 2)
    net_exact = round(base - ded - (adv_ded + manual) + duty + ot_paid, 2)
    net = float(int(abs(net_exact) / 10) * 10) * (-1.0 if net_exact < 0 else 1.0)
    return {"uid": name, "name": name, "base": base, "base_full": base, "exempt": False, "offs": offs,
            "leave_amt": leave, "leaves_weighted": leaves_w, "leaves_total": leaves_w, "collect": collect,
            "late_min": late_min, "marks": marks, "held": held, "prior_collect": prior, "fine_uninf": fu,
            "fine_exc": fe, "dress_rs": dress, "dress_days": dd, "icard_rs": icard, "icard_days": idays,
            "ot_min": ot_min, "ot_rs": ot_rs, "ot_paid": ot_paid, "night_rs": night, "extra_rs": extra,
            "extra_days": ed, "outst_rs": outst, "outst_days": od, "duty_credits": duty, "manual_adv": manual,
            "adv_ded": adv_ded + manual, "adv_ded_full": adv_ded + manual, "advances_month": advm or [],
            "present": present, "priv": priv, "net": net, "net_exact": net_exact}
P = types.ModuleType("salary_policy")
P._TODAY_OVERRIDE = TODAY
P.load_settings = lambda: dict(S)
P.dates_only_names = lambda s: {"vinod"}
P.CALLS = []
def _compute(ym, with_prev=True):
    P.CALLS.append(ym)
    st = [mk("Rakesh", 15000, 3, 2, collect=150, late_min=146, marks=3, held=450, dress=30, dd=2, ot_min=85,
             extra=200, ed=1, advm=[a9, a2]),
          mk("Kavita", 12000, 1, 2, ot_min=40, ot_pay=0),
          mk("Pooja", 9000, 6, 2, fu=50, fe=60, outst=250, od=1, manual=500, advm=[ap]),
          mk("Vinod", 8000, 0, 2, zero_leave=True, night=300),
          mk("<b>Odd</b>", 0, 0, 2, fu=50, night=200), mk("Q</script>x", 6000, 2, 2)]
    return {"ym": ym, "settings": dict(S), "staff": st, "notes": [], "ledger_closed": False}
P.compute = _compute
P._ledger = lambda: (L, "")

# ---- the files under test
for p in ("staff_register", D): 
    pass
sys.path.insert(0, os.path.join(D, "staff_register")); sys.path.insert(0, D)
spec = importlib.util.spec_from_file_location("staff_ledger", os.path.join(D, "staff_ledger.py"))
L = importlib.util.module_from_spec(spec); sys.modules["staff_ledger"] = L; spec.loader.exec_module(L)
L.LEDGER_DIR = LED; L.STAFF_CSV = CSV; L.NTFY_URL = ""
AVP = os.path.join(D, "staff_register", "advance_view.py")
t("V0 the view module is there", os.path.exists(AVP))
AV = None
if os.path.exists(AVP):
    spec = importlib.util.spec_from_file_location("advance_view", AVP)
    AV = importlib.util.module_from_spec(spec); sys.modules["advance_view"] = AV; spec.loader.exec_module(AV)

if AV is not None:
    # A -- days counted: compute()'s own cut-off (yesterday)
    dd = datetime.date
    t("A1 the running month counts to yesterday", AV.days_counted("2026-11", dd(2026, 11, 29)) == (28, 30, "running"))
    t("A2 the 1st of a month counts 0 days", AV.days_counted("2026-12", dd(2026, 12, 1)) == (0, 31, "running"))
    t("A3 a month whose last day has passed is closed", AV.days_counted("2026-10", dd(2026, 11, 1)) == (31, 31, "closed")
      and AV.days_counted("2026-11", dd(2026, 12, 1)) == (30, 30, "closed"))
    t("A4 a month not begun is the future", AV.days_counted("2027-01", dd(2026, 11, 29))[2] == "future")
    t("A5 a bad month is refused", AV.render("2026-13", "", P, L)[1] == 400 and AV.render("x", "", P, L)[1] == 400)

    # B -- the money lines are compute()'s own: a closed month is the whole month, to the rupee
    st_all = _compute(CUR)["staff"]
    okB = True
    for st in st_all:
        if not st["base"]:
            continue
        lines, earned, est = AV.money_lines(st, 30, 30, S, part_time=st["name"] == "Vinod")
        if abs(earned - (st["net_exact"] + st["adv_ded_full"])) > 0.01 or abs(est - earned) > 0.01 \
                or AV.floor10(earned - st["adv_ded_full"]) != st["net"]:
            okB = False; print("   B1", st["name"], earned, st["net_exact"] + st["adv_ded_full"])
    t("B1 closed month: earned = the salary sheet's net + its cuts, and left (cut to 10 rupees) = its net, every staff", okB)
    r = st_all[0]
    lines, earned, est = AV.money_lines(r, 15, 30, S)
    day = 15000 / 30.5
    want = 15000 * 0.5 - 150 - round((3 - 2 * 0.5) * day, 2) - 30 + r["ot_paid"] + 200
    t("B2 running month: base and the leave allowance taken for 15 of 30 days, the rest as computed",
      abs(earned - round(want, 2)) < 0.01 and lines[0] == ("Base for 15 of 30 days", 7500.0, "base"))
    t("B3 overtime is PAID and shown (85 min)", any(l[0] == "Overtime 85 min" and l[1] == r["ot_paid"] > 0 for l in lines))
    k = st_all[1]; kl, ke, _ = AV.money_lines(k, 30, 30, S)
    t("B4 overtime when the setting is off: shown, Rs 0, not in earned", any("not paid" in l[0] and l[1] == 0 for l in kl)
      and abs(ke - (k["net_exact"] + k["adv_ded_full"])) < 0.01)
    v = st_all[3]; vl, ve, _ = AV.money_lines(v, 10, 30, S, part_time=True)
    t("B5 part-time staff: no leave line in a running month either", abs(ve - (8000 / 3 + 300)) < 0.01)
    pt2 = dict(v, leaves_weighted=2, offs=2, leave_amt=0.0)
    t("B9 part-time with absences equal to the allowance: still no charge (the review's case)",
      abs(AV.money_lines(pt2, 10, 30, S, part_time=True)[1] - (8000 / 3 + 300)) < 0.01)
    nb = AV.money_lines(st_all[4], 10, 30, S)
    t("B10 no base salary: nothing worked out (earned 0, fines and duty not added)", nb[1] == 0 and len(nb[0]) == 1)
    t("B6 the late hold is said, not deducted", any("more held" in l[0] and l[1] == -150 for l in lines))
    pl = AV.money_lines(st_all[2], 30, 30, S)[0]
    t("B7 every fine and allowance has its own line", sum(1 for l in pl if l[0].startswith("Fine")) == 2
      and any(l[0].startswith("Allowance · outstation") for l in pl))

    # C -- the cuts: the ledger's own close dry run (+ the owner-record advance compute deducts)
    out = AV.build(CUR, P, L)
    by = {p["name"]: p for p in out["staff"]}
    plan = L.month_plan(CUR)
    t("C0 the ledger's dry run is for this month", not plan.get("error") and plan["month"] == CUR)
    t("C1 Rakesh's cuts = the close's own (3,000 instalment + 2,000 this month)", abs(by["Rakesh"]["cut"] - 5000) < 0.01
      and abs(by["Rakesh"]["cut"] - L.plan_for_staff("Rakesh", plan)["take"]) < 0.01)
    t("C2 left to give now = earned so far - cuts (cut to 10; 0 with no base)", all(p["left"] == (0 if p["no_base"] else AV.floor10(p["earned"] - p["cut"])) for p in out["staff"]))
    t("C3 Pooja: the owner-record advance is cut too (12,000 + 500)", abs(by["Pooja"]["cut"] - 12500) < 0.01)
    t("C4 Pooja's cuts exceed what she has earned: left below 0", by["Pooja"]["left"] < 0)
    t("C5 running advances: open ones only (Vinod's cleared advance not listed)", len(by["Rakesh"]["tranches"]) == 2
      and len(by["Vinod"]["tranches"]) == 0)
    t("C6 Kavita's PENDING advance is counted aside, not cut", by["Kavita"]["pending"] == 1 and by["Kavita"]["cut"] == 0)
    t("C7 the month's advances given: 23,000 by 2 staff", abs(out["given"] - 23000) < 0.01 and out["given_staff"] == 2)
    op = {x["name"]: x for x in AV.build(PREV, P, L)["staff"]}
    t("C8 a closed ledger month: the salary sheet's own cut is used, a difference named as its own line (and only there)",
      "close rows add to Rs 1,000" in op["Vinod"]["check"] and op["Vinod"]["cut"] == 0
      and any("other recoveries" in w for w, _r in op["Vinod"]["cuts"]) and op["Rakesh"]["check"] == "")
    t("C9 left to give is cut to the 10 rupees towards zero, like the sheet", all(p["left"] % 10 == 0 for p in out["staff"]))

    # D -- the pages
    h, c = AV.render(CUR, "", P, L)
    t("D1 the list page: 200, every staff, left to give now", c == 200 and all(("left to give now" in h)
      and AV._esc(x) in h for x in NAMES))
    t("D2 a shortfall is red and said", "Cuts due (Rs 12,500) are more than earned so far" in h and "class='card red'" in h)
    t("D3 no 50 % limit on this page", "ceiling" not in h.lower() and "50%" not in h.replace("No 50% limit", ""))
    t("D4 a name is escaped, never raw markup", "<b>Odd</b>" not in h and "&lt;b&gt;Odd&lt;/b&gt;" in h)
    hp, cp = AV.render(CUR, "Rakesh", P, L)
    t("D5 one person: left, the line-by-line, running advances, Full statement", cp == 200 and "LEFT TO GIVE NOW" in hp
      and "Earned so far — line by line" in hp and "Running advances" in hp and "/ledger/statement?staff=Rakesh" in hp)
    t("D6 'Give now' opens the ledger's New entry filled", "/ledger/?staff=Rakesh&amp;category=ADVANCE_ISSUE" in hp
      and "'&amount='+g+'&category=ADVANCE_ISSUE'" in hp)
    hc, _ = AV.render(PREV, "Rakesh", P, L)
    t("D7 a closed month has no 'If I give now'", "If I give now" not in hc and "the whole month" in hc)
    t("D8 an unknown name is answered, not a crash", "No such staff" in AV.render(CUR, "Nobody", P, L)[0])
    t("D9 the engine was asked for the month shown", P.CALLS and P.CALLS[-1] == CUR)
    hq, _ = AV.render(CUR, "Q</script>x", P, L)
    t("D10 a name inside the page's script cannot close it", "If I give now" in hq and "</script>x" not in hq)
    _nx = L.next_close_month; L.next_close_month = lambda rows=None: PREV
    hd, _ = AV.render("", "", P, L); L.next_close_month = _nx
    t("D11 until last month's ledger close has run, the page opens on that month",
      AV._MONTHS[int(PREV[5:7])] in hd.split("</h1>")[1][:200])
    ho, _ = AV.render(CUR, "<b>Odd</b>", P, L)
    t("D12 no base: Rs 0 in red, no 'If I give now'", "class='left red'" in ho and "If I give now" not in ho)
    t("D13 an ended month whose ledger close has not run says its figure is pay still due",
      AV.build(PREV, P, L)["unpaid_month"] is False and "pay still due" not in hc)

# E -- the Staff Register route: owner only
os.environ.update({"SR_DB_PATH": os.path.join(TMP, "sr.db"), "SR_VAULT_DIR": os.path.join(TMP, "vault"),
                   "SR_SALARY_USERS": "manoj,bhawna"})
sys.modules["salary_policy"] = P
SRW = os.path.join(TMP, "srw"); os.makedirs(SRW)          # imported from a temp copy: its secret_key lands there
shutil.copy(os.path.join(D, "staff_register", "staff_register.py"), SRW)
spec = importlib.util.spec_from_file_location("sr_walk", os.path.join(SRW, "staff_register.py"))
R = importlib.util.module_from_spec(spec)
try:
    spec.loader.exec_module(R); rok = True
except Exception as e:
    print("   E0", type(e).__name__, e); rok = False
t("E0 the Staff Register loads", rok)
if rok:
    R.app.secret_key = b"walk-s996"
    c = R.app.test_client()
    with c.session_transaction() as s_:
        s_["sr_user"] = "manoj"; s_["sr_role"] = "override"
    r1 = c.get(R.APP_PREFIX + "/salary/advances")
    t("E1 the owner gets the page (200)", r1.status_code == 200 and b"Staff advances" in r1.data)
    r2 = c.get(R.APP_PREFIX + "/salary/advances?staff=Rakesh")
    t("E2 the owner gets one person (200)", r2.status_code == 200 and b"If I give now" in r2.data)
    c2 = R.app.test_client()
    with c2.session_transaction() as s_:
        s_["sr_user"] = "shavez"; s_["sr_role"] = "checker"
    t("E3 staff (no salary right) are refused (403)", c2.get(R.APP_PREFIX + "/salary/advances").status_code == 403)
    t("E4 not signed in: to the login page", R.app.test_client().get(R.APP_PREFIX + "/salary/advances").status_code in (301, 302))
    src = open(os.path.join(D, "staff_register", "staff_register.py"), encoding="utf-8").read()
    t("E5 the salary desk carries the Staff advances button", "/salary/advances\" title=" in src)

# F -- the ledger's New entry: filled from the link, never saved by it
try:
    js = L.s996_prefill_js({"staff": "Rakesh", "amount": "3000", "category": "ADVANCE_ISSUE"},
                           ["ADVANCE_ISSUE"], L.staff_names())
    fok = True
except AttributeError:
    js, fok = "", False
t("F1 the prefill fills staff, amount and category", fok and '"staff": "Rakesh"' in js and '"amount": 3000' in js
  and '"category": "ADVANCE_ISSUE"' in js)
t("F2 bad fields are ignored; a name not on the list fills nothing at all (never the first staff)", fok and
  L.s996_prefill_js({"staff": "Nobody", "amount": "3e3", "category": "BONUS"}, ["ADVANCE_ISSUE"], L.staff_names()) == ""
  and L.s996_prefill_js({"staff": "Nobody", "amount": "3000", "category": "ADVANCE_ISSUE"}, ["ADVANCE_ISSUE"],
                        L.staff_names()) == "")
t("F3 markup in a name cannot break out of the script", fok and "</script><" not in
  L.s996_prefill_js({"staff": "<b>Odd</b>"}, ["ADVANCE_ISSUE"], ["<b>Odd</b>", "x</script><i>"]) and
  "<\\/script>" in L.s996_prefill_js({"staff": "x</script><i>"}, [], ["x</script><i>"]))
if fok:
    salt = secrets.token_hex(8); L.save_users({"dr": {"pw": L.hash_pw("pw", salt), "salt": salt, "role": "checker",
                                                     "staff_link": "", "active": True}})
    app = L.create_app(); cl = app.test_client(); cl.post(L.URL_PREFIX + "/login", data={"u": "dr", "p": "pw"})
    before = open(os.path.join(LED, "ledger.jsonl"), "rb").read()
    g = cl.get(L.URL_PREFIX + "/?staff=Rakesh&amount=3000&category=ADVANCE_ISSUE")
    gd = g.data.decode()
    t("F4 New entry answers 200 with the fill", g.status_code == 200 and '"amount": 3000' in gd)
    t("F5 the ledger's nav links to the Advances view", "/register/salary/advances" in gd)
    t("F6 opening the filled form wrote nothing", open(os.path.join(LED, "ledger.jsonl"), "rb").read() == before)
    t("F7 New entry with no fill is as before (no fill script)", "s996" not in cl.get(L.URL_PREFIX + "/").data.decode()
      and "F.staff" not in cl.get(L.URL_PREFIX + "/").data.decode())
else:
    for x in ("F4", "F5", "F6", "F7"):
        t(x + " (the prefill is missing)", False)
# Z -- nothing written by the view
t("Z1 the made-up ledger is unchanged by the view (only the walk's own login file added)",
  open(os.path.join(LED, "ledger.jsonl"), encoding="utf-8").read().count("\n") == len(rows))
shutil.rmtree(TMP, ignore_errors=True)
done()
