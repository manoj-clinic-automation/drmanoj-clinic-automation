#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1497.py -- the New advance page and the staff's request, on MADE-UP staff with the REAL salary engine and ledger. Nothing real is read.
  python3 walk_s1497.py <root holding staff_register/ staff_ledger.py att_month_report.py att_core.py att_scenario.py> [--keep DIR]
The control (the live staff_register, no advance_new.py) must go RED. Last line: 'WALK S1497: n of n green'."""
import csv, datetime, importlib.util, json, logging, os, re, secrets, shutil, sys, tempfile
BR = os.path.abspath(sys.argv[1])
KEEP = sys.argv[sys.argv.index("--keep") + 1] if "--keep" in sys.argv else ""
TMP = tempfile.mkdtemp(prefix="s1497_")
RES = []


def ck(name, ok, detail=""):
    RES.append(bool(ok))
    print("%s %s%s" % ("GREEN" if ok else "RED  ", name, "  -- %s" % (detail,) if detail != "" and not ok else ""))


STAFF = [("Asha", 12200), ("Ravi", 14000), ("Meena", 13000), ("Kiran", 12000), ("Sunil", 15500), ("Geeta", 14000), ("Mohan", 16000), ("Pooja", 22000)]
AB = {"Asha": [8, 15], "Ravi": [3, 9, 16, 17], "Meena": [7], "Kiran": [11], "Geeta": [5, 10]}
sm, pc = TMP + "/staff_master.csv", TMP + "/punches.csv"
with open(sm, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow("user_id name department base_salary allowed_offs wd_start wd_end sun_start sun_end active timing_note sunday_group minutes_exempt".split())
    for i, (n, b) in enumerate(STAFF):
        w.writerow([i + 1, n, "X", b, 2, "09:00", "20:00", "09:00", "14:00", "Y", "", "", "N"])
with open(pc, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["user_id", "datetime"])
    for ym, last in (("2026-10", 31), ("2026-11", 30), ("2026-12", 31), ("2027-01", 5)):
        for d in range(1, last + 1):
            dt = datetime.date(int(ym[:4]), int(ym[5:]), d)
            for i, (n, b) in enumerate(STAFF):
                if ym == "2026-12" and d in AB.get(n, []):
                    continue
                late = 28 if (n == "Asha" and d in (4, 11, 14)) else 3
                w.writerow([i + 1, datetime.datetime(dt.year, dt.month, dt.day, 9) + datetime.timedelta(minutes=late)])
                w.writerow([i + 1, datetime.datetime(dt.year, dt.month, dt.day, 14 if dt.weekday() == 6 else 20, 1)])
with open(TMP + "/att_config.py", "w") as f:
    f.write("STAFF_MASTER=%r\nPUNCH_CSV=%r\nGRACE_MIN=10\nEARLY_THRESHOLD_MIN=30\nEXCLUDE_IDS=set()\nFLAG_LATE_ON_SUNDAY=False\n" % (sm, pc))
LED = TMP + "/led"
os.makedirs(LED)
led = []


def adv(s, d, amount, inst, paid=(), interest=False, against="", sched=(), status="APPROVED"):
    r = {"id": secrets.token_hex(6), "ts_entry": d + " 10:00:00", "maker": "manoj", "staff": s, "category": "ADVANCE_ISSUE", "date_from": d, "date_to": d,
         "days": 0, "amount": amount, "instalment": inst, "narration": "", "self_flag": False, "direct": True, "status": status, "checker": "manoj",
         "ts_decision": d + " 10:00:00", "contra_of": "", "closed_month": paid[0] if paid else "", "interest": interest, "against_month": against,
         "special": False, "schedule": list(sched)}
    led.append(r)
    for m in paid:
        led.append(dict(r, id=secrets.token_hex(6), maker="SYSTEM", category="ADVANCE_INSTALMENT", amount=-inst, date_from=m, date_to=m, contra_of=r["id"],
                        instalment=None, closed_month=m, against_month="", schedule=[]))


adv("Asha", "2026-12-04", 2000, 2000, against="2026-12")
adv("Asha", "2026-11-12", 6000, 6000, ["2026-11"][:0], sched=[{"month": "2026-12", "amount": 1500}, {"month": "2027-01", "amount": 2500}, {"month": "2027-02", "amount": 2000}], against="2026-11")
adv("Ravi", "2026-12-02", 9000, 9000, against="2026-12")
adv("Kiran", "2026-11-12", 6000, 2000, ["2026-11"])
adv("Mohan", "2026-10-01", 60000, 6000, ["2026-10", "2026-11"], True)
adv("Sunil", "2026-12-10", 1000, 1000, against="2026-12", status="PENDING")
with open(LED + "/ledger.jsonl", "w") as f:
    f.writelines(json.dumps(x) + "\n" for x in led)
with open(LED + "/users.json", "w") as f:
    json.dump({"manoj": {"role": "checker", "active": True, "salt": "x", "hash": "x"}, "shavez": {"role": "maker_full", "active": True, "salt": "x", "hash": "x"}}, f)
SRD = TMP + "/staff_register"
shutil.copytree(BR + "/staff_register", SRD, ignore=shutil.ignore_patterns("*.db", "secret_key", "loan_pages.json", "__pycache__"))
DB = TMP + "/sr.db"
os.environ.update(LEDGER_DIR=LED, STAFF_CSV=sm, NTFY_URL="", ATT_DIR=TMP, ATT_BASE=TMP, ATT_REGISTER_DB=DB, SR_DB_PATH=DB, SR_PUNCH_CSV=pc, SR_STAFF_MASTER=sm,
                  SR_ATT_DIR=TMP, SR_VAULT_DIR=TMP + "/vault", STAFF_REGISTER_DB=DB, CLINIC_PORTAL_DIR=TMP + "/noportal")
sys.path[:0] = [TMP, SRD, BR]
REAL_DATE = datetime.date
NOW = ["2026-12-19"]


class _D(REAL_DATE):                                                       # the ledger reads today's date itself
    @classmethod
    def today(cls):
        return REAL_DATE.fromisoformat(NOW[0])


datetime.date = _D
spec = importlib.util.spec_from_file_location("staff_register", SRD + "/staff_register.py")
M = importlib.util.module_from_spec(spec)
sys.modules["staff_register"] = M
spec.loader.exec_module(M)
import salary_policy as P                                                  # noqa: E402
import staff_ledger as L                                                   # noqa: E402
ck("0 everything points at the made-up root", M.DB_PATH == DB and L.LEDGER_DIR == LED and P.ATT_DIR == TMP and P.__file__.startswith(TMP))
M.app.logger.disabled = True
M._s1038_local_ok = lambda lu: True                                        # the made-up logins are this walk's own
logging.getLogger("werkzeug").disabled = True


def clock(d):
    NOW[0] = d
    M._today = lambda: d
    M._now = lambda: d + " 18:30:00"
    L.CLOCK_OVERRIDE = d
    L.now = lambda: d + " 18:30:00"
    P._TODAY_OVERRIDE = REAL_DATE.fromisoformat(d)


clock("2026-12-19")
TOLD = []
L.ntfy = TOLD.append
M.init_db()
con = M.get_db()
for i, (n, b) in enumerate(STAFF):
    con.execute("INSERT INTO staff(staff_id,name,join_date,base_salary,allowed_offs,minutes_exempt,cover_eligible,outstation_eligible,active) "
                "VALUES(?,?,?,?,?,0,0,0,1)", (i + 1, n, "2026-01-01", b, 2))
for ym, last in (("2026-11", 30), ("2026-12", 18)):
    for d in range(1, last + 1):
        con.execute("INSERT INTO day_review(reg_date,state,status,maker_user,maker_ts,checker_user,checker_ts) VALUES(?,?,?,?,?,?,?)",
                    ("%s-%02d" % (ym, d), "all_clear", "approved", "shivani", "x", "manoj", "x"))
con.execute("INSERT INTO daily_register(reg_date,staff_id,absence_type,leave_kind,leave_approved_by) VALUES('2026-12-08',1,'leave_sanctioned','discretionary','manoj')")
con.execute("INSERT INTO locked_run(ym,total_payout,report_html,locked_by,locked_ts,status) VALUES('2026-11',1,'x','manoj','x','locked')")
con.commit()
P.save_settings(dict(P.load_settings(), enforce_from="2026-10", hold_enabled=1), "walk")
C = M.app.test_client()
ROLE = {"asha": "self", "kiran": "self", "shavez": "checker", "manoj": "override", "ravi": "self"}


def go(who, path, body=None):
    with C.session_transaction() as s:
        s.clear()
        if who:
            s["sr_user"], s["sr_role"], s["sr_at"] = who, ROLE[who], int(4.1e9)
    return C.get("/register" + path) if body is None else C.post("/register" + path, json=body)


def js(*a):
    return go(*a).get_json(silent=True) or {}


def page(q="", keep=""):
    t = go("manoj", "/salary/advances" + q).get_data(as_text=True)
    if KEEP and keep:
        with open(os.path.join(KEEP, keep + ".html"), "w") as f:
            f.write(t)
    m = re.search(r"<script type='application/json' id='d'>(.*?)</script>", t, re.S)
    return json.loads(m.group(1)) if m else {"staff": [], "t": t}


def one(d, n):
    return next((x for x in d["staff"] if x["name"] == n), {})


def give(**k):
    return js("manoj", "/advance/api/give", dict({"staff": "Asha", "amount": 1000, "how": "this"}, **k))


def rows():
    return L.load_ledger()


n_ = lambda s: int(str(s).replace(",", "") or 0)
d = page(keep="adv")
a = one(d, "Asha")
if KEEP:
    print(json.dumps(a, indent=1)[:1500])
V = sys.modules.get("advance_view")
old = {p["name"]: p for p in V.build("2026-12", P, L)["staff"]} if V else {}
ck("1a the page opens on December, 1 to 18, with every staff member", d.get("say") == "1 to 18 December" and [x["name"] for x in d["staff"]] == [p["name"] for p in old.values()], d.get("say"))
ck("1b left to give is the salary engine's and the ledger close's own figure", a and all(x["left"] == int(old[x["name"]]["left"]) for x in d["staff"]), [(x["name"], x["left"]) for x in d["staff"]])
ck("1c late minutes, leave and absence stand with their rupees", a and a["cuts"][0][0].startswith("Late ") and n_(a["cuts"][0][1]) > 0 and a["cuts"][1][0] == "Leave 1, absent 1", a.get("cuts"))
ck("1d earned less the total to cut is what is left (to the last ten)", a and all(abs(n_(x["earn"]) - n_(x["total"]) - x["left"]) <= 11 for x in d["staff"]), [(x["name"], x["earn"], x["total"], x["left"]) for x in d["staff"]])
ck("1e each running advance: what is cut in December, what stays", a and sorted(a["subs"]) == sorted(["4 Dec: 2,000, all in December", "12 Nov: 6,000, 1,500 in December, 4,500 left"]) and a["adv"] == "3,500", a.get("subs"))
ck("1f a loan with interest, and one half paid", "with interest" in " ".join(one(d, "Mohan").get("subs", [])) and one(d, "Kiran").get("subs") == ["12 Nov: 6,000, 2,000 in December, 2,000 left"], (one(d, "Mohan").get("subs"), one(d, "Kiran").get("subs")))
ck("1g what the next months already carry", a and a["room"][1] == 12200 - 2500 and a["room"][2] == 12200 - 2000 and a["room"][3] == 12200 and one(d, "Mohan")["room"][1] == 10000, a.get("room"))
ck("1h one waiting in the ledger is said, and not counted", one(d, "Sunil").get("wait") == 1 and one(d, "Sunil").get("adv") == "0")
ck("1i November is paid and locked: no line about it", a and a["owed"] == "")
ck("2a another login gets nothing: staff, Shavez, nobody", go("asha", "/salary/advances").status_code == 403 and go("shavez", "/salary/advances").status_code == 403 and not js("shavez", "/advance/api/give", {"staff": "Asha", "amount": 1, "how": "this"}).get("ok") and not js("asha", "/advance/api/give", {"staff": "Asha", "amount": 1, "how": "this"}).get("ok") and go(None, "/advance/api/give", {}).status_code == 403 and len(rows()) == len(led))
ck("2b another month is the page as it was", "Staff advances" in go("manoj", "/salary/advances?ym=2026-11").get_data(as_text=True) and "Staff advances" in go("manoj", "/salary/advances?view=old").get_data(as_text=True))
r = give(amount="1,000")
x = rows()[-1]
ck("3a an advance from this month: an approved, ordinary row", r.get("ok") and (x["staff"], x["amount"], x["status"], x["against_month"], x["schedule"], x["date_from"], x["special"]) == ("Asha", 1000, "APPROVED", "2026-12", [], "2026-12-19", False), (r, x))
b = one(page(), "Asha")
ck("3b the next look has it: 1,000 less to give", b and b["left"] == a["left"] - 1000 and "19 Dec: 1,000, all in December" in b["subs"], b.get("left"))
r = give(amount="1,000")
ck("3c the same one again is stopped, and saved only when said so", r.get("dup") and len(rows()) == len(led) + 1 and give(amount=1000, again=True).get("ok") and len(rows()) == len(led) + 2, r)
r = give(undo=rows()[-1]["id"])
ck("3d undone: a reversing entry, what is left comes back", r.get("ok") and rows()[-1]["amount"] == -1000 and one(page(), "Asha").get("left") == b.get("left"), r)
r = give(staff="Meena", amount=2000, how="next")
x = rows()[-1]
m = one(page(), "Meena")
ck("4a from next month: December is not touched, January carries it", r.get("ok") and x["against_month"] == "2027-01" and x["status"] == "APPROVED" and m["left"] == one(d, "Meena")["left"] and m["room"][1] == 11000 and m["subs"] == ["19 Dec: 2,000, from January"], (r, m.get("left"), m.get("room"), m.get("subs")))
S3 = [{"month": "2027-01", "amount": 2500}, {"month": "2027-02", "amount": "2,000"}, {"month": "2027-03", "amount": 1500}]
r = give(staff="Geeta", amount=6000, how="inst", steps=S3)
x = rows()[-1]
ck("4b instalments with his own amounts: the ledger's own schedule", r.get("ok") and [y["amount"] for y in x["schedule"]] == [2500, 2000, 1500] and x["schedule"][0]["month"] == "2027-01", (r, x.get("schedule")))
ck("4c the ledger's own page reads it the same", any(t["lane"] == "schedule" and t["next_month"] == "2027-01" and t["next_amount"] == 2500 for s in L.loans_view(rows(), "2026-12")["staff"] if s["staff"] == "Geeta" for t in s["tranches"]))
n0 = len(rows())
bad = [give(amount=0), give(amount="12.5"), give(amount=-5), give(how="x"), give(staff="Nobody"), give(amount=5000, how="inst", steps=S3), give(amount=6000, how="inst", steps=S3[1:] + S3[:1]), give(amount=6000, how="inst", steps=[]), give(amount=2500, how="inst", steps=[{"month": "2027-01", "amount": 2500}, {"month": "2027-02", "amount": 0}])]
ck("4d a wrong amount, month, name or sum is refused, nothing written", not any(y.get("ok") for y in bad) and all(y.get("error") for y in bad) and len(rows()) == n0, bad)
r = give(staff="Pooja", amount=15000)
x = rows()[-1]
ck("5 above half the base: saved, approved, the reason written, his phone not rung", r.get("ok") and x["status"] == "APPROVED" and x["special"] and "half" in x["narration"] and not x.get("application_owed") and TOLD == [], (r, x, TOLD))
me = go("asha", "/me").get_data(as_text=True)
if KEEP:
    open(KEEP + "/me.html", "w").write(me), open(KEEP + "/advance.js", "w").write(go("asha", "/advance.js").get_data(as_text=True))
ck("6a Meri attendance carries the card, once, and its script answers", me.count('id="advme"') == 1 and me.count("/register/advance.js") == 1 and me.index('id="npme"') < me.index('id="advme"') and go("asha", "/advance.js").status_code == 200)
ck("6b nothing asked: an empty card", js("asha", "/advance/api/mine") == {"ok": True, "open": None, "last": None})
ck("6c a wrong amount is refused in her words", all("rupaye" in js("asha", "/advance/api/ask", {"amount": y}).get("error", "") for y in ("", "0", "abc", "99999999")))
r = js("asha", "/advance/api/ask", {"amount": "3,000"})
ck("6d she asks: it waits with the doctor", r.get("ok") and r["open"] == {"asked": 3000, "on": "19 Dec", "s": "open", "given": 0} and rows()[-1]["staff"] == "Pooja", r)
ck("6e one at a time", "Sir ke paas" in js("asha", "/advance/api/ask", {"amount": 500}).get("error", "") and js("kiran", "/advance/api/mine").get("open") is None)
r = js("manoj", "/advance/api/console")
ck("7a it stands on his console with its page", r.get("lines") == [{"level": "flag", "b": "Asha", "text": "asks Rs 3,000 advance", "link": "open", "url": "/register/salary/advances?staff=Asha"}], r)
ck("7b on no one else's", go("shavez", "/advance/api/console").status_code == 403 and go("asha", "/advance/api/console").status_code == 403)
q = one(page("?staff=Asha", "ask"), "Asha").get("ask") or {}
ck("7c the page opens on the request", q.get("amount") == 3000)
ck("7d more than the months add up to: refused, and it still waits", not give(ask=q.get("id"), amount=2000, how="inst", steps=S3).get("ok") and js("asha", "/advance/api/mine")["open"]["s"] == "open")
r = give(ask=q.get("id"), staff="Ravi", amount=2000, how="this")
x = rows()[-1]
ck("7e he gives 2,000 of it: hers, whatever name was sent", r.get("ok") and (x["staff"], x["amount"], x["status"]) == ("Asha", 2000, "APPROVED") and "Asked Rs 3,000 on 19 Dec" in x["narration"], (r, x))
ck("7f she sees 3,000 asked, 2,000 given, and may ask again", js("asha", "/advance/api/mine") == {"ok": True, "open": None, "last": {"asked": 3000, "on": "19 Dec", "s": "given", "given": 2000}})
ck("7g answered once only", not give(ask=q.get("id"), amount=2000).get("ok") and not give(refuse=q.get("id")).get("ok") and rows()[-1]["id"] == x["id"] and js("manoj", "/advance/api/console")["lines"] == [])
r = give(undo=x["id"])
ck("7h undone: the request waits again", r.get("ok") and js("asha", "/advance/api/mine")["open"]["asked"] == 3000)
ck("7i refused: nothing in the ledger, she sees it", give(refuse=q.get("id")).get("ok") and js("asha", "/advance/api/mine")["last"]["s"] == "no" and rows()[-1]["amount"] == -2000)
js("kiran", "/advance/api/ask", {"amount": 700})
con.execute("UPDATE advance_request SET status='saving', decide_ts='2026-12-19 10:00:00' WHERE staff='Kiran'")
con.commit()
ck("8a a save cut off half-way waits again, not lost", js("manoj", "/advance/api/console")["lines"][0]["b"] == "Kiran" and js("kiran", "/advance/api/mine")["open"]["s"] == "open")
keep_me = L.make_entry


def boom(*a_, **k_):
    raise RuntimeError("disk full")


L.make_entry = boom
kid = con.execute("SELECT id FROM advance_request WHERE staff='Kiran'").fetchone()[0]
r = give(ask=kid, amount=700)
L.make_entry = keep_me
ck("8b a fault while saving says so, and the request still waits", r.get("ok") is False and "disk full" in r.get("error", "") and js("kiran", "/advance/api/mine")["open"]["s"] == "open" and L.ntfy == TOLD.append, r)
if "advance_new" in sys.modules:
    AN = sys.modules["advance_new"]
    fig, AN.figures = AN.figures, boom
    ck("8c a fault in the new page shows the page underneath", "Staff advances" in go("manoj", "/salary/advances").get_data(as_text=True))
    AN.figures = fig
else:
    ck("8c a fault in the new page shows the page underneath", False)
clock("2027-01-01")
t = page(keep="jan1")
a1 = one(t, "Asha")
ck("9a on 1 January, December not closed: December's advances are not January's cuts", t.get("say") == "January has just begun" and a1.get("adv") == "2,500" and one(t, "Ravi").get("adv") == "0" and one(t, "Meena").get("adv") == "2,000", (t.get("say"), a1.get("adv"), a1.get("subs"), one(t, "Ravi").get("adv")))
ck("9b and December's pay still to be handed over is said", n_(a1.get("owed") or 0) > 0, a1.get("owed"))
L.close_month(L.load_users(), "manoj", "2026-12")
t2 = page()
ck("9c after the December close January's cuts are the same", [(x["name"], x["adv"]) for x in t2["staff"]] == [(x["name"], x["adv"]) for x in t["staff"]], [(x["name"], x["adv"], y["adv"], x["subs"], y["subs"]) for x, y in zip(t["staff"], t2["staff"]) if x["adv"] != y["adv"]])
ck("9d nothing went to a phone", TOLD == [], TOLD)
print("WALK S1497: %d of %d green" % (sum(RES), len(RES)))
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(0 if all(RES) else 1)
