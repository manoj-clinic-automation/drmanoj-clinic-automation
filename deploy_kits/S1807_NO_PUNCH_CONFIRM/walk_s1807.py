#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1807.py -- the staff's own word on his no-punch days, on a MADE-UP register with the real Flask routes, salary engine and flow page.
  python3 walk_s1807.py <root holding staff_register/ and att_month_report.py ...> [<dir for the drawn page>]     last line 'WALK S1807: n of n green'"""
import csv, datetime, importlib.util, json, logging, os, re, shutil, sys, tempfile
BR = os.path.abspath(sys.argv[1])
TMP = tempfile.mkdtemp(prefix="s1807_")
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
    for ym, last in (("2026-11", 30), ("2026-12", 31), ("2027-01", 2)):
        for d in range(1, last + 1):
            for n, i in STAFF:
                if ym == "2026-12" and d in GAPS[i] or (ym == "2026-11" and i == 1 and d == 5):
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
T = ["2027-01-02"]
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

import salary_policy as P                                                  # noqa: E402
P._TODAY_OVERRIDE = datetime.date(2027, 1, 2)


def pay():
    """Every figure of the month: days, minutes, rupees."""
    return json.dumps(P.compute("2026-12")["staff"], sort_keys=True, default=str)


def opn(who):
    return sorted(x["d"] for x in api(who, "api/mine")["days"] if x["s"] == "open")


def word(who):
    return api(who, "api/mine").get("word")


def page(step=1):
    with C.session_transaction() as s:
        s.clear()
        s["sr_user"], s["sr_role"], s["sr_at"] = "manoj", "override", int(4.1e9)
    r = C.get("/register/salary/flow?ym=2026-12&step=%d" % step)
    return r.get_data(as_text=True) if r.status_code == 200 else "CODE %d" % r.status_code


def box():
    t = page()
    return re.sub(r"<[^>]+>", "|", t[t.index("Staff's own answer"):t.index("</table>", t.index("Staff's own answer"))]) if "Staff's own answer" in t else ""


def line(name):
    """The owner's row: name, no punch, says worked, other days, confirmed."""
    t = page()
    m = re.search(r"<tr><td>%s</td>(.*?)</tr>" % name, t)
    return re.sub(r"<[^>]+>", "", m.group(1).replace("</td>", "|")) if m else ""


P0 = pay()
DEC = ["2026-12-%02d" % d for d in (3, 9, 16, 18, 19)]
ck("1a her five days, no word yet", opn("alisha") == DEC and api("alisha", "api/mine").get("word", 0) is None, api("alisha", "api/mine"))
ck("1b the owner's table: two not yet, nobody without a day is asked", "2 of 2 not yet: Alisha, Shavez." in box() and line("Alisha").startswith("5|&ndash;|3, 9, 16, 18, 19|Not yet") and not line("Shivani") and not line("Vikky"), (line("Alisha"), box()[:200]))
ck("1c a word on a list that is not today's is refused", not api("alisha", "api/confirm", {"days": DEC[:3]}).get("ok") and not api("alisha", "api/confirm", {"days": []}).get("ok") and word("alisha") is None)
ck("1d not signed in, no days of his own: refused", api(None, "api/confirm", {"days": DEC}).get("ok") is not True and not api("vikky", "api/confirm", {"days": []}).get("ok") and not api("vikky", "api/confirm", {"days": DEC}).get("ok"))
api("alisha", "api/ask", {"d": "2026-12-09"})
LEFT = [d for d in DEC if d[8:] != "09"]
T_ASK = pay()
ck("2a a request for the day worked, the word on the rest", api("alisha", "api/confirm", {"days": LEFT}).get("ok") and (word("alisha") or {}).get("back") is True, word("alisha"))
n = lambda q: con.execute(q).fetchone()[0]                                 # noqa: E731
try:
    r = dict(con.execute("SELECT * FROM no_punch_confirm").fetchone())
except Exception:                                                          # noqa: BLE001
    r = {}
ck("2b on record: who, when, which days", (r.get("ym"), r.get("staff_id"), r.get("by_user"), r.get("at"), json.loads(r.get("days") or "[]"), r.get("undone_at")) == ("2026-12", 1, "alisha", "2027-01-02 11:00:00", LEFT, ""), r)
ck("2c pressed twice: one record", api("alisha", "api/confirm", {"days": LEFT}).get("ok") and n("SELECT COUNT(*) FROM no_punch_confirm") == 1 if r else False)
ck("2d no day, no minute, no rupee changed by the word", pay() == T_ASK == P0 and not con.execute("SELECT 1 FROM daily_register WHERE reg_date LIKE '2026-12-%' AND reg_date<>'2026-12-14'").fetchone())
ck("2e the owner's row: 9 asked, 4 absent, when", line("Alisha") == "5|9|3, 16, 18, 19|Yes, 4 absent 2 Jan, 11:00|" and "1 of 2 not yet: Shavez." in box(), line("Alisha"))
ck("2f while the word stands no other day can be asked", not api("alisha", "api/ask", {"d": "2026-12-03"}).get("ok") and n("SELECT COUNT(*) FROM present_request") == 1)
ck("3a badalna hai: the word is taken back, the record kept", api("alisha", "api/confirm", {"back": True}).get("ok") and word("alisha") is None and r and con.execute("SELECT undone_at FROM no_punch_confirm").fetchone()[0] != "")
ck("3b then a day can be asked and the rest confirmed again", api("alisha", "api/ask", {"d": "2026-12-03"}).get("ok") and api("alisha", "api/confirm", {"days": LEFT[1:]}).get("ok") and line("Alisha").startswith("5|3, 9|16, 18, 19|Yes, 3 absent"), line("Alisha"))
if len(sys.argv) > 2:
    open(os.path.join(sys.argv[2], "step1.html"), "w", encoding="utf-8").write(page())
ids = {x["day"]: x["id"] for x in api("shavez", "api/waiting")["rows"]}
api("shavez", "api/answer", {"id": ids.get("9 Dec"), "act": "no"})
ck("3c a refused request is named; the word stands", "refused: 9" in line("Alisha") and "Yes, 3 absent" in line("Alisha"), line("Alisha"))
con.execute("DELETE FROM present_request WHERE staff_id=1 AND reg_date='2026-12-03'")
con.commit()
ck("3d a day the word does not know: asked again", word("alisha") is None and opn("alisha") == [d for d in LEFT] and "Not yet" in line("Alisha"), line("Alisha"))
api("alisha", "api/confirm", {"days": LEFT})
con.execute("INSERT INTO daily_register(reg_date,staff_id,absence_type,leave_kind,leave_approved_by) VALUES('2026-12-18',1,'leave_sanctioned','discretionary','manoj')")
con.commit()
ck("3e a day settled by the owner meanwhile: the word still stands for the rest", (word("alisha") or {}).get("at") and "Yes, 3 absent" in line("Alisha"), line("Alisha"))
api("shavez", "api/ask", {"d": "2026-12-07"})
ck("4a everything asked, nothing left: answered", "all 1 asked" in line("Shavez") and "Everyone has answered." in box(), line("Shavez"))
ck("4b in the step the notices are the requests only; the word never stands in the way", "not yet" not in " ".join(x[0] for x in sys.modules["salary_month"].waiting(sys.modules["salary_month"].gather("2026-12"))).lower())
con.execute("DELETE FROM present_request WHERE staff_id=2")
M._pack_table(con)
con.execute("INSERT INTO pack_approval(ym,sheet,approved_by,approved_ts,fig_hash) VALUES('2026-12','sheet1','manoj','2027-01-02 12:00:00','x')")
con.commit()
ck("5a attendance approved: the word can no longer be taken back", (word("alisha") or {}).get("back") is False and not api("alisha", "api/confirm", {"back": True}).get("ok") and word("alisha"))
ck("5b one who had not answered still can", api("shavez", "api/confirm", {"days": ["2026-12-07"]}).get("ok") and "Yes, 1 absent" in line("Shavez"), line("Shavez"))
con.execute("INSERT INTO locked_run(ym,total_payout,report_html,locked_by,locked_ts,status) VALUES('2026-12',1,'x','manoj','x','locked')")
con.commit()
ck("5c the month locked: the door is shut", not api("alisha", "api/confirm", {"back": True}).get("ok") and not api("alisha", "api/confirm", {"days": LEFT}).get("ok"))
con.execute("DELETE FROM locked_run")
con.commit()
ck("5d the audit trail has every step", n("SELECT COUNT(*) FROM audit_log WHERE action LIKE 'no_punch_word%'") == 5, n("SELECT COUNT(*) FROM audit_log WHERE action LIKE 'no_punch_word%'"))
with C.session_transaction() as s:
    s.clear()
js = C.get("/register/nopunch.js").get_data(as_text=True)
ck("6a the script carries the line, the green button and the way back", all(x in js for x in ("सिर्फ वही तारीख दबाइए", "मैंने काम नहीं किया", "पक्का? फिर से दबाइए", "बदलना है", "आपका जवाब दर्ज हो गया")))
real = M.absent_worklist
M.absent_worklist = lambda c, ym: ([], False)
ck("6b the machine's data unreadable: nothing is claimed, the step stands", not api("alisha", "api/confirm", {"days": LEFT}).get("ok") and "Staff's own answer" not in page() and "Approve attendance" in page() or "Approved by" in page())
M.absent_worklist = real
shutil.rmtree(TMP, ignore_errors=True)
print("WALK S1807: %d of %d green" % (sum(RES), len(RES)))
sys.exit(0 if all(RES) else 1)
