#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1495.py -- the salary month-end in six steps, on MADE-UP staff with the REAL salary engine, ledger and lock. Nothing real is read.
  python3 walk_s1495.py <root holding staff_register/ staff_ledger.py att_month_report.py att_core.py att_scenario.py> [--keep DIR]
The control (the live staff_register, no salary_month.py) must go RED. Last line: 'WALK S1495: n of n green'."""
import csv, datetime, importlib.util, json, logging, os, random, re, secrets, shutil, sys, tempfile
BR = os.path.abspath(sys.argv[1])
KEEP = sys.argv[sys.argv.index("--keep") + 1] if "--keep" in sys.argv else ""
TMP = tempfile.mkdtemp(prefix="s1495_")
RES = []


def ck(name, ok, detail=""):
    RES.append(bool(ok))
    print("%s %s%s" % ("GREEN" if ok else "RED  ", name, "  -- %s" % detail if detail != "" and not ok else ""))


STAFF = [("Asha", 11600), ("Ravi", 14000), ("Meena", 13000), ("Kiran", 12000), ("Sunil", 15500), ("Geeta", 14000), ("Darpan", 16000)]
AB = {"Asha": [8, 15, 24], "Ravi": [3, 9, 16, 17, 23], "Meena": [27], "Kiran": [11], "Geeta": [5, 10], "Darpan": [23]}
sm, pc = TMP + "/staff_master.csv", TMP + "/punches.csv"
with open(sm, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow("user_id name department base_salary allowed_offs wd_start wd_end sun_start sun_end active timing_note sunday_group minutes_exempt".split())
    for i, (n, b) in enumerate(STAFF):
        w.writerow([i + 1, n, "X", b, 2, "09:00", "20:00", "09:00", "14:00", "Y", "", "", "N"])
random.seed(4)
with open(pc, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["user_id", "datetime"])
    for ym, last in (("2026-10", 31), ("2026-11", 30), ("2026-12", 31)):
        for d in range(1, last + 1):
            dt = datetime.date(int(ym[:4]), int(ym[5:]), d)
            for i, (n, b) in enumerate(STAFF):
                if ym == "2026-12" and d in AB.get(n, []):
                    continue
                late = 75 if (n == "Ravi" and d == 22 and ym == "2026-12") else random.choice([-6, -2, 0, 3, 8] + ([24, 38] if n == "Asha" else []))
                w.writerow([i + 1, datetime.datetime(dt.year, dt.month, dt.day, 9) + datetime.timedelta(minutes=late)])
                w.writerow([i + 1, datetime.datetime(dt.year, dt.month, dt.day, 14 if dt.weekday() == 6 else 20, 1)])
with open(TMP + "/att_config.py", "w") as f:
    f.write("STAFF_MASTER=%r\nPUNCH_CSV=%r\nGRACE_MIN=10\nEARLY_THRESHOLD_MIN=30\nEXCLUDE_IDS=set()\nFLAG_LATE_ON_SUNDAY=False\n" % (sm, pc))
LED = TMP + "/led"
os.makedirs(LED)
led = []


def adv(s, d, amount, inst, paid=(), interest=False):
    r = {"id": secrets.token_hex(6), "ts_entry": d + " 10:00:00", "maker": "manoj", "staff": s, "category": "ADVANCE_ISSUE", "date_from": d, "date_to": d,
         "days": 0, "amount": amount, "instalment": inst, "narration": "", "self_flag": False, "direct": True, "status": "APPROVED", "checker": "manoj",
         "ts_decision": d + " 10:00:00", "contra_of": "", "closed_month": paid[0] if paid else "", "interest": interest, "against_month": "" if interest else d[:7],
         "special": False, "schedule": []}
    led.append(r)
    for m in paid:
        led.append(dict(r, id=secrets.token_hex(6), maker="SYSTEM", category="ADVANCE_INSTALMENT", amount=-inst, date_from=m, date_to=m, contra_of=r["id"],
                        instalment=None, closed_month=m, against_month=""))


adv("Asha", "2026-12-04", 6000, 6000), adv("Asha", "2026-12-12", 7600, 7600)
adv("Ravi", "2026-12-02", 10000, 10000), adv("Ravi", "2026-12-09", 5000, 5000)
adv("Kiran", "2026-11-12", 6000, 2000, ["2026-11"])
adv("Darpan", "2026-10-01", 60000, 6000, ["2026-10", "2026-11"], True)
with open(LED + "/ledger.jsonl", "w") as f:
    f.writelines(json.dumps(x) + "\n" for x in led)
with open(LED + "/users.json", "w") as f:
    json.dump({"manoj": {"role": "checker", "active": True, "salt": "x", "hash": "x"}}, f)
SRD = TMP + "/staff_register"
shutil.copytree(BR + "/staff_register", SRD, ignore=shutil.ignore_patterns("*.db", "secret_key", "loan_pages.json", "__pycache__"))
DB = TMP + "/sr.db"
os.environ.update(LEDGER_DIR=LED, STAFF_CSV=sm, NTFY_URL="", ATT_DIR=TMP, ATT_BASE=TMP, ATT_REGISTER_DB=DB, SR_DB_PATH=DB, SR_PUNCH_CSV=pc, SR_STAFF_MASTER=sm,
                  SR_ATT_DIR=TMP, SR_VAULT_DIR=TMP + "/vault", STAFF_REGISTER_DB=DB, CLINIC_PORTAL_DIR=TMP + "/noportal")
sys.path[:0] = [TMP, SRD, BR]
spec = importlib.util.spec_from_file_location("staff_register", SRD + "/staff_register.py")
M = importlib.util.module_from_spec(spec)
sys.modules["staff_register"] = M
spec.loader.exec_module(M)
import salary_policy as P                                                  # noqa: E402
import staff_ledger as L                                                   # noqa: E402
ck("0a everything points at the made-up root", M.DB_PATH == DB and L.LEDGER_DIR == LED and P.ATT_DIR == TMP and P.__file__.startswith(TMP), (M.DB_PATH, L.LEDGER_DIR, P.__file__))
M.app.logger.disabled = True
M._s1038_local_ok = lambda lu: True                                        # the made-up logins are this walk's own
logging.getLogger("werkzeug").disabled = True
NOW = ["2027-01-02"]


def clock(d):
    NOW[0] = d
    M._today = lambda: d
    M._now = lambda: d + " 18:30:00"
    L.CLOCK_OVERRIDE = d
    L.now = lambda: d + " 18:30:00"
    P._TODAY_OVERRIDE = datetime.date.fromisoformat(d)


clock("2027-01-02")
M.init_db()
con = M.get_db()
for i, (n, b) in enumerate(STAFF):
    con.execute("INSERT INTO staff(staff_id,name,join_date,base_salary,allowed_offs,minutes_exempt,cover_eligible,outstation_eligible,active) "
                "VALUES(?,?,?,?,?,0,0,0,1)", (i + 1, n, "2026-01-01", b, 2))
for ym, last in (("2026-11", 30), ("2026-12", 31), ("2027-01", 31)):
    for d in range(1, last + 1):
        con.execute("INSERT INTO day_review(reg_date,state,status,maker_user,maker_ts,checker_user,checker_ts) VALUES(?,?,?,?,?,?,?)",
                    ("%s-%02d" % (ym, d), "all_clear", "approved", "shivani", "x", "manoj", "x"))
con.commit()
P.save_settings(dict(P.load_settings(), enforce_from="2026-10", hold_enabled=1), "walk")
import att_correction as AC                                                # noqa: E402
con2 = AC._db()
con2.execute("INSERT INTO attcorr_month(ym,approved_by,approved_ts) VALUES('2026-12','manoj','2027-01-01 10:00:00')")
con2.commit()
con2.close()
AC_REAL = AC.lock_blocker
AC.lock_blocker = lambda ym: ""
C = M.app.test_client()


def login(user, role):
    with C.session_transaction() as s:
        s["sr_user"], s["sr_role"], s["sr_at"] = user, role, int(4.1e9)


login("manoj", "override")
Q = "/register"
YM = "2026-12"


def get(u, n=0):
    r = C.get(Q + u)
    while r.status_code in (301, 302) and n < 4:
        r, n = C.get(r.headers["Location"]), n + 1
    return r.get_data(as_text=True)


def post(u, **d):
    r = C.post(Q + u, data=dict({"ym": YM}, **d))
    loc = r.headers.get("Location", "")
    import urllib.parse as up
    return r.status_code, up.unquote_plus(loc), (get(loc[len(Q):]) if loc.startswith(Q) else r.get_data(as_text=True))


def keep(name, doc):
    if KEEP:
        with open(os.path.join(KEEP, name + ".html"), "w") as f:
            f.write(doc)


def now_step(doc):
    m = re.search(r'aria-current="step"><i>(\d)</i>', doc)
    return int(m.group(1)) if m else 0


def ledger():
    return L.load_ledger()


# ---- before: what the engine says, and the frozen November stays as it is
old11 = P.compute("2026-11")
FROZEN = "<!DOCTYPE html><html><head><title>x</title></head><body><p>NOVEMBER AS FROZEN</p></body></html>"
con.execute("INSERT INTO locked_run(ym,total_payout,report_html,locked_by,locked_ts,status) VALUES('2026-11',1,?, 'manoj','2026-12-05 10:00:00','locked')", (FROZEN,))
con.commit()
d = get("/salary/flow?ym=2026-11")
keep("nov", d)
ck("1a a month locked before this kit opens on its frozen sheets, as frozen", now_step(d) == 6 and "NOVEMBER AS FROZEN" in d)
ck("1b and nothing of it is written", con.execute("SELECT report_html FROM locked_run WHERE ym='2026-11'").fetchone()[0] == FROZEN)
ck("1c the desk's address opens the flow", now_step(get("/salary?ym=2026-12")) == 1)

# ---- step 1
base = {s["name"]: dict(s) for s in P.compute(YM)["staff"]}
d = get("/salary/flow?ym=" + YM)
keep("s1", d)
ck("2a the month opens on step 1, with Sheet 1 inside", now_step(d) == 1 and "SHEET 1 · ATTENDANCE" in d and "SUN</small>" in d and "09:0" in d)
ck("2b the six steps are there", all(x in d for x in ("Attendance", "Did they inform?", "Close advances", "Money sheet", "Settle and lock", "Final sheets")))
ck("2c the sheet inside is the engine's own, whole", P.sheet1_html(dict(P.compute(YM), notes=[]), doors=True, prefix=Q).split("<body>")[1].split("</body>")[0] in d)
pr = get("/salary/flow/sheet1?ym=%s&print=1" % YM)
ck("2d the print copy is the old one", "class=\"sm\"" not in pr and "Remark" in pr)
con.execute("UPDATE day_review SET status='submitted' WHERE reg_date='2026-12-09'")
con.commit()
d = get("/salary/flow?ym=" + YM)
ck("2e an unapproved register day is named, and Approve waits", "1 day of the register not approved: 9 Dec" in d and "<button disabled>Approve attendance" in d)
_c, loc, d = post("/salary/flow/approve", sheet="sheet1")
ck("2f the server refuses it too", "Not approved" in loc and not con.execute("SELECT 1 FROM pack_approval").fetchone())
con.execute("UPDATE day_review SET status='approved'")
con.commit()
_c, loc, d = post("/salary/flow/approve", sheet="sheet1")
keep("s2", d)
ck("2g approved: the page moves to step 2", now_step(d) == 2 and "Attendance approved." in d)

# ---- step 2
ck("3a everyone's absent days and the hour-late arrival are listed", d.count('name="no"') == 14 and "22 Dec late" in d, d.count('name="no"'))
uid = {n: i + 1 for i, (n, _b) in enumerate(STAFF)}
_c, loc, d = post("/salary/month/inform", do="save", no=["%d|2026-12-15|ABSENT" % uid["Asha"]])
fl = P._att_modules()[2].load_review(TMP + "/review_2026-12.csv")
ck("3b saved in the file the engine reads", fl[(uid["Asha"], "2026-12-15", "ABSENT")] is False and fl[(uid["Asha"], "2026-12-08", "ABSENT")] is True and len(fl) == 14)
r = {s["name"]: s for s in P.compute(YM)["staff"]}
ck("3c the engine charges exactly that one", r["Asha"]["fine_uninf"] == 50 and sum(s["fine_uninf"] for s in r.values()) == 50)
ck("3d the attendance approval still holds", bool(M.pack_status(YM, list(r.values())).get("sheet1")) and now_step(d) == 3)

# ---- step 3
keep("s3", d)
ck("4a the cuts are shown before the close", "Asha" in d and "11,600" in d and "Rs 2,000 not taken this month" in d and "Kiran" in d and "2,000" in d and "Cut in December" in d)
L.make_entry(L.load_users() | {"mk": {"role": "maker_full", "staff_link": ""}}, "mk", "Sunil", "NIGHT_DUTY", "2026-12-20", "2026-12-20", 1, None, "")
d = get("/salary/flow?ym=" + YM)
ck("4b an entry not approved is named, with the choice", "Not approved yet" in d and "Close without it" in d)
n0 = len(ledger())
_c, loc, d = post("/salary/month/close")
ck("4c one click closes nothing", "Click the button twice" in loc and len(ledger()) == n0)
_c, loc, d = post("/salary/month/close", sure="1")
ck("4d a waiting entry stops the close", "Not closed" in loc and len(ledger()) == n0, loc)
L.decide(L.load_users(), "manoj", next(x["id"] for x in ledger() if x["status"] == "PENDING"), True)
_c, loc, d = post("/salary/month/close", sure="1")
keep("s4", d)
ck("4e closed: the page moves to the money sheet", now_step(d) == 4 and "December is closed." in d and "SHEET 2 · ADVANCES" in d)
_c, loc, d2 = post("/salary/month/close", sure="1")
ck("4f it cannot be closed twice", "already closed" in loc)
res = P.compute(YM)
r = {s["name"]: s for s in res["staff"]}
ck("4g the attendance approval holds after the close", bool(M.pack_status(YM, res["staff"]).get("sheet1")))
ck("4h the engine's figures: only the cuts and the one fine moved", all(
    abs(r[n]["net_exact"] - (base[n]["net_exact"] - r[n]["adv_ded"] - (50 if n == "Asha" else 0) + (r[n]["night_rs"]))) < 0.011 or n == "Darpan" for n in r))

# ---- step 4
neg = {n: -int(r[n]["net"]) for n in r if r[n]["net"] < 0}
print("     below zero:", neg)
ck("5a the two below zero are named", set(neg) == {"Asha", "Ravi"} and "2 salaries are below zero" in d and "Asha and Ravi" in d)
ck("5b his private page has its own door", "staff=Darpan" in d and "LOAN LEDGER" in get("/salary/flow/sheet2?ym=%s&staff=Darpan" % YM))
_c, loc, d = post("/salary/lock", sure="1")
ck("5c the lock refuses before the settlement", "still to settle" in loc and not M._month_locked(YM), loc)
_c, loc, d = post("/salary/flow/approve", sheet="sheet2")
keep("s5", d)
ck("5d approved: step 5, the lock waits for both", now_step(d) == 5 and "<button disabled>Lock December" in d and "Settle each one" in d)

# ---- step 5
A, R = neg["Asha"], neg["Ravi"]
_c, loc, d = post("/salary/month/settle", do="settle", staff="Asha", short=str(A), perk=str(A + 10))
ck("6a a perk larger than the shortfall is refused", "below zero" in loc and not con.execute("SELECT 1 FROM salary_settle").fetchone())
_c, loc, d = post("/salary/month/settle", do="settle", staff="Asha", short="7", perk="")
ck("6b a page left open over a change is refused", "changed while the page was open" in loc)
_c, loc, d = post("/salary/month/settle", do="settle", staff="Asha", short=str(A), perk="300")
ck("6c part perk, part moved", "300 perk, %s moved to January" % format(A - 300, ",") in d and "1 salary is below zero" in d)
_c, loc, d = post("/salary/month/settle", do="undo", staff="Asha")
ck("6d Undo", "2 salaries are below zero" in d)
post("/salary/month/settle", do="settle", staff="Asha", short=str(A), perk="300")
_c, loc, d = post("/salary/month/settle", do="settle", staff="Ravi", short=str(R), perk="")
keep("s5b", d)
cash = sum(int(s["net"]) for s in res["staff"] if s["net"] > 0)
ck("6e both settled: cash, moved and perks add up", "Ready to lock" in d and "Rs %s" % format(cash, ",") in d and "Rs %s" % format(A - 300 + R, ",") in d and "Rs 300<" in d)
ck("6f nothing is in the ledger yet", not any("below zero" in (x.get("narration") or "") for x in ledger()))
d = get("/salary/flow?ym=%s&step=6" % YM)
keep("s6pre", d)
ck("6g before the lock the final sheets say NOT FINAL", "NOT FINAL — December is not locked yet" in d and "FINAL — computed on the approved pack" not in d)
_c, loc, d = post("/salary/lock")
ck("6h one click locks nothing", "Click the button twice" in loc and not M._month_locked(YM))
login("bhawna", "doctor")
C.post(Q + "/salary/lock", data={"ym": YM, "sure": "1"})
ck("6i only the one who may lock, locks", not M._month_locked(YM))
login("shavez", "manager")
x = C.get(Q + "/salary/flow?ym=" + YM)
ck("6j the manager cannot open it", x.status_code in (302, 403) and "Asha" not in x.get_data(as_text=True))
login("manoj", "override")
_c, loc, d = post("/salary/lock", sure="1")
keep("s6", d)
ck("7a locked, and the final sheets open", M._month_locked(YM) and now_step(d) == 6 and "December is locked" in d, loc)
lr = dict(con.execute("SELECT * FROM locked_run WHERE ym=?", (YM,)).fetchone())
ck("7b the locked total is still the sum of the NETs, and the frozen table reads back",
   lr["total_payout"] == round(sum(s["net"] for s in res["staff"])) and M.locked_snapshot(lr["report_html"], lr["total_payout"])[0] is not None)
fresh = P.sheets34_html(res, approved=True, prefix=Q)
ck("7c Sheet 3 is the engine's own, letter for letter", lr["report_html"].split("SHEET 4 ·")[0] == fresh.split("SHEET 4 ·")[0])
s4 = lr["report_html"].split("SHEET 4 ·")[1].split("</table>")[0]
ck("7d Sheet 4: 0 and a note, and its total is the cash", "<small>300 perk, %s moved to January</small>" % format(A - 300, ",") in s4
   and "<small>%s moved to January</small>" % format(R, ",") in s4 and "TOTAL</td><td class='n'>%s<" % P.inr(cash) in s4 and "'n'>-" not in s4)
rows = {(x["staff"], x["category"]): x for x in ledger() if "below zero" in (x.get("narration") or "")}
ck("7e the ledger: the moved parts are January's advances, the forgiven part a perk",
   len(rows) == 3 and rows[("Asha", "ADVANCE_ISSUE")]["amount"] == A - 300 and rows[("Asha", "PERK")]["amount"] == 300
   and rows[("Ravi", "ADVANCE_ISSUE")]["amount"] == R and all(x["status"] == "APPROVED" for x in rows.values())
   and rows[("Ravi", "ADVANCE_ISSUE")]["against_month"] == "2027-01" == rows[("Ravi", "ADVANCE_ISSUE")]["date_from"][:7])
after = {s["name"]: s["net"] for s in P.compute(YM)["staff"]}
ck("7f December's own figures did not move with it", all(abs(after[s["name"]] - s["net"]) < 0.01 for s in res["staff"]), after)
ck("7g no shortfall is owed to the ledger", "Not in the staff ledger yet" not in d)
_c, loc, d = post("/salary/month/settle", do="undo", staff="Asha")
ck("7h a locked month is not settled again", "is locked" in loc and len(con.execute("SELECT * FROM salary_settle").fetchall()) == 2)
_c, loc, d = post("/salary/month/inform", do="save")
ck("7i nor are its flags changed", "is locked" in loc and P._att_modules()[2].load_review(TMP + "/review_2026-12.csv")[(uid["Asha"], "2026-12-15", "ABSENT")] is False)

# ---- unlock, change, lock again
_c, loc, d = post("/salary/unlock", reason="walk")
ck("8a one click unlocks nothing", M._month_locked(YM))
_c, loc, d = post("/salary/unlock", reason="walk", sure="1")
ck("8b unlocked with a reason", not M._month_locked(YM))
res2 = P.compute(YM)
n2 = {s["name"]: -int(s["net"]) for s in res2["staff"] if s["net"] < 0}
for sh in ("sheet1", "sheet2"):
    post("/salary/flow/approve", sheet=sh)
post("/salary/month/settle", do="undo", staff="Ravi")
post("/salary/month/settle", do="settle", staff="Ravi", short=str(n2["Ravi"]), perk=str(n2["Ravi"]))
if n2["Asha"] != A:
    post("/salary/month/settle", do="settle", staff="Asha", short=str(n2["Asha"]), perk="300")
_c, loc, d = post("/salary/lock", sure="1")
net_r = [x for x in ledger() if x["staff"] == "Ravi" and x["category"] == "ADVANCE_ISSUE" and x["date_from"][:7] == "2027-01"]
asha = [x for x in ledger() if x["staff"] == "Asha" and "below zero" in (x.get("narration") or "")]
ck("8c locked again: Ravi's moved amount is reversed and a perk stands", M._month_locked(YM) and sum(x["amount"] for x in net_r) == 0 and len(net_r) == 2
   and sum(x["amount"] for x in ledger() if x["staff"] == "Ravi" and x["category"] == "PERK") == n2["Ravi"], loc)
ck("8d Asha's rows, unchanged, are not written twice", len(asha) == (2 if n2["Asha"] == A else 6), len(asha))
# ---- January cuts it
clock("2027-02-02")
_o, k = L.close_month(L.load_users(), "manoj", "2027-01")
moved = {x["id"] for x in asha if x["category"] == "ADVANCE_ISSUE" and x["amount"] > 0}
got = [x for x in ledger() if x["category"] == "ADVANCE_INSTALMENT" and x.get("closed_month") == "2027-01" and x["contra_of"] in moved]
ck("9a January's close cuts exactly what was moved", sum(-x["amount"] for x in got) == n2["Asha"] - 300, got)
post("/salary/unlock", reason="walk", sure="1")
for sh in ("sheet1", "sheet2"):
    post("/salary/flow/approve", sheet=sh)
res3 = {s["name"]: -int(s["net"]) for s in P.compute(YM)["staff"] if s["net"] < 0}
post("/salary/month/settle", do="settle", staff="Asha", short=str(res3["Asha"]), perk="0")
_c, loc, d = post("/salary/lock", sure="1")
ck("9b once January has cut it, it cannot be changed from December", "already been cut" in loc and not M._month_locked(YM), loc)

# ---- a private loan's instalment that was not taken is his own money: it meets the shortfall first
import salary_month as S                                                   # noqa: E402
one = lambda net, paid: S.shortfalls({"staff": [{"name": "D", "net": net, "priv": {"paid": paid}}]})[0]
x, y = one(-1000, 6000), one(-8000, 6000)
ck("9c it covers the whole: nothing to settle, the rest is handed to him", (x["cover"], x["short"], x["paid"]) == (1000, 0, 5000))
ck("9d it covers a part: only the rest is settled", (y["cover"], y["short"], y["paid"]) == (6000, 2000, 0))

# ---- the running month, a fault
clock("2026-12-19")
d = get("/salary/flow?ym=2027-01")
ck("10a a month still to come or running cannot be approved", "is still running" in d and "<button disabled>Approve attendance" in d)
S.gather = lambda ym: 1 / 0
d = get("/salary/flow?ym=" + YM)
ck("10b a fault shows the pages underneath", "Month-end flow" in d and "SHEET 1" in d)
AC.lock_blocker = AC_REAL
shutil.rmtree(TMP, ignore_errors=True)
print("WALK S1495: %d of %d green" % (sum(RES), len(RES)))
sys.exit(0 if all(RES) else 1)
