#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_np.py -- the days without a punch, walked on a MADE-UP register with the real Flask routes.
  python3 walk_np.py <root holding staff_register/ and att_month_report.py ...>     last line 'WALK NP: n of n green'"""
import csv, datetime, importlib.util, json, logging, os, shutil, sys, tempfile
BR = os.path.abspath(sys.argv[1])
TMP = tempfile.mkdtemp(prefix="s1495np_")
RES = []


def ck(name, ok, detail=""):
    RES.append(bool(ok))
    print("%s %s%s" % ("GREEN" if ok else "RED  ", name, "  -- %s" % (detail,) if detail != "" and not ok else ""))


STAFF = [("Alisha", 1), ("Shavez", 2), ("Shivani", 3), ("Vikky", 4)]
GAPS = {1: [3, 9, 10, 14, 16, 18, 19], 2: [7], 3: [13], 4: []}              # Dec; 13 Dec is a Sunday
sm, pc = TMP + "/staff_master.csv", TMP + "/punches.csv"
with open(sm, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow("user_id name department base_salary allowed_offs wd_start wd_end sun_start sun_end active timing_note sunday_group minutes_exempt".split())
    for n, i in STAFF:
        w.writerow([i, n, "X", 10000, 2, "09:30" if i == 1 else "09:00", "20:00", "" if i == 3 else "09:00", "" if i == 3 else "14:00", "Y", "", "", "N"])
with open(pc, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["user_id", "datetime"])
    for ym, last in (("2026-11", 30), ("2026-12", 31), ("2027-01", 1)):
        for d in range(1, last + 1):
            for n, i in STAFF:
                if ym == "2026-12" and d in GAPS[i] or (ym == "2026-11" and i == 1 and d == 5) or (ym == "2027-01" and i == 1):
                    continue
                w.writerow([i, "%s-%02d 08:57:00" % (ym, d)])
                w.writerow([i, "%s-%02d 20:01:00" % (ym, d)])
with open(TMP + "/att_config.py", "w") as f:
    f.write("STAFF_MASTER=%r\nPUNCH_CSV=%r\nGRACE_MIN=10\nEARLY_THRESHOLD_MIN=30\nEXCLUDE_IDS=set()\nFLAG_LATE_ON_SUNDAY=False\n" % (sm, pc))
SRD = TMP + "/staff_register"
shutil.copytree(BR + "/staff_register", SRD, ignore=shutil.ignore_patterns("*.db", "secret_key", "loan_pages.json", "__pycache__"))
DB = TMP + "/sr.db"
os.environ.update(LEDGER_DIR=TMP + "/led", STAFF_CSV=sm, NTFY_URL="", ATT_DIR=TMP, ATT_BASE=TMP, ATT_REGISTER_DB=DB, SR_DB_PATH=DB, SR_PUNCH_CSV=pc, SR_STAFF_MASTER=sm,
                  SR_ATT_DIR=TMP, SR_VAULT_DIR=TMP + "/vault", CLINIC_PORTAL_DIR=TMP + "/noportal")
sys.path[:0] = [TMP, SRD, BR]
spec = importlib.util.spec_from_file_location("staff_register", SRD + "/staff_register.py")
M = importlib.util.module_from_spec(spec)
sys.modules["staff_register"] = M
spec.loader.exec_module(M)
M.app.logger.disabled = True
M._s1038_local_ok = lambda lu: True                                        # the made-up logins are this walk's own
logging.getLogger("werkzeug").disabled = True
T = ["2026-12-31"]
M._today = lambda: T[0]
M._now = lambda: T[0] + " 11:00:00"
M.init_db()
con = M.get_db()
for n, i in STAFF:
    con.execute("INSERT INTO staff(staff_id,name,join_date,base_salary,allowed_offs,minutes_exempt,cover_eligible,outstation_eligible,active) VALUES(?,?,?,?,2,0,0,0,1)",
                (i, n, "2026-01-01", 10000))
M.is_holiday = (lambda real: lambda c, d: d == "2026-12-10" or real(c, d))(M.is_holiday)
con.execute("INSERT INTO daily_register(reg_date,staff_id,absence_type,leave_kind,leave_approved_by) VALUES('2026-12-14',1,'leave_sanctioned','discretionary','manoj')")
con.commit()
C = M.app.test_client()
ROLE = {"alisha": "maker", "shavez": "checker", "shivani": "maker", "vikky": "self", "manoj": "override"}


def api(who, path, body=None):
    with C.session_transaction() as s:
        s.clear()
        if who:
            s["sr_user"], s["sr_role"], s["sr_at"] = who, ROLE[who], int(4.1e9)
    r = C.get("/register/nopunch/" + path) if body is None else C.post("/register/nopunch/" + path, json=body)
    return r.get_json(silent=True) or {"code": r.status_code}


def days(who):
    return {x["d"][5:]: x["s"] for x in api(who, "api/mine")["days"]}


ck("1a while December runs, to its last day, nothing is shown and nothing is taken", days("alisha") == {} and not api("alisha", "api/ask", {"d": "2026-12-16"}).get("ok"), days("alisha"))
T[0] = "2027-01-01"
ck("1b on the 1st December's days come: not the holiday, not her leave, not November, not January", days("alisha") == {k: "open" for k in ("12-03", "12-09", "12-16", "12-18", "12-19")}, days("alisha"))
ck("1c a rostered off Sunday is not listed; a full month shows nothing", days("shivani") == {} and days("vikky") == {}, (days("shivani"), days("vikky")))
ck("1d not signed in: nothing", api(None, "api/mine").get("ok") is False)
ck("2a a tap sends the request", api("alisha", "api/ask", {"d": "2026-12-16"}) == {"ok": True, "s": "sent"} and days("alisha")["12-16"] == "sent")
r = con.execute("SELECT * FROM present_request").fetchone()
ck("2b it is an ordinary request, in at her duty start", (r["status"], r["req_ts"], r["staff_id"]) == ("pending", "2026-12-16 09:30:00", 1), dict(r))
ck("2c a second tap takes it back", api("alisha", "api/ask", {"d": "2026-12-16", "back": True})["s"] == "open" and not con.execute("SELECT 1 FROM present_request").fetchone())
for bad in ("2027-01-01", "2026-12-14", "2026-12-10", "2026-12-11", "2026-11-05", "", "x"):
    if api("alisha", "api/ask", {"d": bad}).get("ok"):
        ck("2d refused: " + bad, False)
ck("2d a January day, leave, holiday, a punched day and November are refused", not con.execute("SELECT 1 FROM present_request").fetchone())
for d in ("03", "09", "16"):
    api("alisha", "api/ask", {"d": "2026-12-" + d})
api("shavez", "api/ask", {"d": "2026-12-07"})
w = api("shavez", "api/waiting")
ck("3a Shavez sees her three, not his own", [x["day"] for x in w["rows"]] == ["3 Dec", "9 Dec", "16 Dec"] and all(x["name"] == "Alisha" for x in w["rows"]), w)
ck("3b she sees nobody's", api("alisha", "api/waiting")["n"] == 0)
o = api("manoj", "api/console")
ck("3c the owner's console has only Shavez's own day so far", [x["b"] for x in o["lines"]] == ["Shavez · 7 Dec"] and o["lines"][0]["act"]["url"] == "/register/nopunch/api/answer", o)
ids = {x["day"]: x["id"] for x in w["rows"]}
own = o["lines"][0]["act"]["id"]
ck("3d Shavez cannot answer his own, she cannot answer hers", not api("shavez", "api/answer", {"id": own, "act": "ok"})["ok"] and not api("alisha", "api/answer", {"id": ids["3 Dec"], "act": "ok"})["ok"])
ck("3e he approves one and refuses one", api("shavez", "api/answer", {"id": ids["3 Dec"], "act": "ok"})["ok"] and api("shavez", "api/answer", {"id": ids["9 Dec"], "act": "no"})["ok"])
ck("3f on her card: blue and fixed, grey, blue", days("alisha") == {"12-03": "seen", "12-09": "no", "12-16": "sent", "12-18": "open", "12-19": "open"}, days("alisha"))
ck("3g what he approved cannot be taken back; what he refused cannot be asked again",
   not api("alisha", "api/ask", {"d": "2026-12-03", "back": True})["ok"] and not api("alisha", "api/ask", {"d": "2026-12-09"})["ok"])
o = api("manoj", "api/console")
ck("4a it is lifted to the owner's console", [x["b"] for x in o["lines"]] == ["Alisha · 3 Dec", "Shavez · 7 Dec"] and o["lines"][0]["text"] == "no punch. Shavez approved.", o)
ck("4b the staff cannot open the owner's door", api("shavez", "api/console").get("ok") is False)
ck("4c he approves both", all(api("manoj", "api/answer", {"id": x["act"]["id"], "act": "ok"}) == {"ok": True, "note": "Approved."} for x in o["lines"]))
ck("4d the approved day disappears from her card", "12-03" not in days("alisha") and days("shavez") == {}, days("alisha"))
ck("4e answered twice: refused", not api("manoj", "api/answer", {"id": ids["3 Dec"], "act": "no"})["ok"])
import salary_policy as P                                                  # noqa: E402
P._TODAY_OVERRIDE = datetime.date(2027, 1, 1)
st = {s["name"]: s for s in P.compute("2026-12")["staff"]}["Alisha"]
g = st["grid"][3]
ck("4f the salary reads the day as present, at her duty start, not late", g.get("st") == "OK" and g.get("in") == "09:30" and not g.get("late") and g.get("req"), g)
con.execute("INSERT INTO locked_run(ym,total_payout,report_html,locked_by,locked_ts,status) VALUES('2026-12',1,'x','manoj','x','locked')")
con.commit()
ck("5a a locked month shows and takes nothing", days("alisha") == {} and not api("alisha", "api/ask", {"d": "2026-12-18"})["ok"])
con.execute("DELETE FROM locked_run")
con.commit()
T[0] = "2027-01-20"
ck("5b through January, December's days stay until its salary is locked; January's wait for 1 February", set(days("alisha")) == {"12-09", "12-16", "12-18", "12-19"}, days("alisha"))
with C.session_transaction() as s:
    s.clear()
    s["sr_user"], s["sr_role"], s["sr_at"] = "alisha", "maker", int(4.1e9)
T[0] = "2026-12-18"
pg = C.get("/register/me").get_data(as_text=True)
T[0] = "2026-12-17"
pg2 = C.get("/register/me").get_data(as_text=True)
ck("6a Meri attendance carries the card; with no punch today its old card stands", 'id="npme"' in pg and "Mujhe present lagao" in pg and "nopunch.js" in pg)
ck("6b with a punch: one line, 8:57 am", "8:57 am" in pg2 and "17 Dec" in pg2 and "Mujhe present lagao" not in pg2)
T[0] = "2027-01-05"
os.rename(pc, pc + ".x")
ck("6c the machine's data unreadable: nothing is claimed", api("alisha", "api/mine").get("ok") is False)
shutil.rmtree(TMP, ignore_errors=True)
print("WALK NP: %d of %d green" % (sum(RES), len(RES)))
sys.exit(0 if all(RES) else 1)
