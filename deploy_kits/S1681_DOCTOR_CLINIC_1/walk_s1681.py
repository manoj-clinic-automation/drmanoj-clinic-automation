#!/usr/bin/env python3
"""walk_s1681.py -- S1681_DOCTOR_CLINIC_1's walk (the parent, S799, 26-Dec-2026; D12 §4). READ-ONLY on everything but its own temp folder.

    python3 walk_s1681.py <folder holding the doctor_core.py to test + the finance modules> <a COPY of finance.db>

The five checks (bank-sms, staff-push, money-flags, statements, day-check) on a copy of the copy, at fixed clocks, with made-up portal
files (push_subs.json, clinic_users.json), a made-up presence and a made-up refused.log; every function the file had before the kit is
the same code; no evidence carries a day-check key, an SMS key or a long number. The live file (no five checks) must go red.
Prints PASS / FAIL lines and 'RESULT walk_s1681 <passed>/<all>'."""
import datetime as dt
import importlib.util
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile

FDIR, DBC = sys.argv[1], sys.argv[2]
TMP = tempfile.mkdtemp(prefix="walk_s1681_")
OK, ALL = [0], [0]
FIVE = ("bank-sms", "staff-push", "money-flags", "statements", "day-check")


def ck(name, cond, info=""):
    ALL[0] += 1
    if cond:
        OK[0] += 1
    print("%s %s%s" % ("PASS" if cond else "FAIL", name, (" -- " + str(info)[:240]) if not cond and info != "" else ""))


def jw(p, d):
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(d, fh)


def sub(i):
    return {"endpoint": "https://push.example/%d" % i, "keys": {"p256dh": "k", "auth": "a"}}


SUBS, USERS, PRES, REF = (os.path.join(TMP, x) for x in ("push_subs.json", "clinic_users.json", "presence.json", "refused.log"))
jw(SUBS, {"users": {"reception": [sub(1)], "shivani": [], "shavez": [sub(2), sub(3)], "manoj": [sub(4)]}})
jw(USERS, {"epoch": 1, "users": {u: {"active": u != "olduser"} for u in ("reception", "shivani", "alisha", "shavez", "manoj", "bhati", "olduser")}})
jw(PRES, {"ok": True, "people": {"shivani": {"in": "2026-12-26 09:02:00"}, "alisha": {"in": None}, "shavez": {"in": "2026-12-26 09:10:00"},
                                 "bhati": {"in": "2026-12-26 10:00:00"}, "olduser": {"in": "2026-12-26 09:00:00"}}})
with open(REF, "w") as fh:
    fh.write("refused 2026-12-26 08:01:02 finance POST /finance/api/bank-sms?key=SECRETKEY77 401 bad_key\n"
             "refused 2026-12-24 08:01:02 finance POST /finance/api/bank-sms 401 bad_key\n"
             "refused 2026-12-26 09:00:00 finance GET /finance/elsewhere 404 -\n")
os.environ.update(DOCTOR_PUSH_SUBS=SUBS, DOCTOR_USERS=USERS, DOCTOR_PRESENCE=PRES, DOCTOR_REFUSED=REF, DOCTOR_OFF=os.path.join(TMP, "off"),
                  DOCTOR_RING_OFF=os.path.join(TMP, "ringoff"))
WDB = os.path.join(TMP, "finance.db")
s = sqlite3.connect("file:%s?mode=ro" % DBC, uri=True)
d = sqlite3.connect(WDB)
s.backup(d)
d.close()
s.close()
os.environ["DOCTOR_DB"] = WDB
sys.path.insert(0, FDIR)
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("doctor_core", os.path.join(FDIR, "doctor_core.py"))
D = importlib.util.module_from_spec(spec)
sys.modules["doctor_core"] = D
spec.loader.exec_module(D)
con = sqlite3.connect(WDB)
D.ensure(con)


def at(s_):
    os.environ["DOCTOR_NOW"] = s_
    return D.now()


def run(s_, only=FIVE):
    t = at(s_)
    return D.run_all(con, t, only=only)


def live(check):
    return {r["key"]: r for r in D.rows(con, "\"check\"=? AND state IN ('open','treated','accepted')", (check,))}


def reset():
    con.execute("DELETE FROM clinic_finding")
    con.execute("DELETE FROM clinic_kv")
    con.execute("DELETE FROM clinic_check")
    con.commit()


has_five = all(hasattr(D, f) for f in ("check_bank_sms", "check_staff_push", "check_money_flags", "check_statements", "check_day_check"))
ck("W01 the five checks are in CHECKS", [n for n, _f in D.CHECKS][-5:] == list(FIVE), [n for n, _f in D.CHECKS][-5:])
said = run("2026-12-26T12:00:00") if has_five else ""
ck("W02 the five run on the copy, none blind or failed", has_five and all("%s " % n in said and "BLIND" not in said and "FAILED" not in said for n in FIVE), said)
oks = dict(con.execute("SELECT \"check\", ok FROM clinic_check").fetchall())
ck("W03 clinic_check marks the five ok", all(oks.get(n) == 1 for n in FIVE), oks)

b = live("bank-sms")
ck("W04 bank-sms: the door refused once in 24 h -> S2 with a need", b.get("door refused", {}).get("severity") == "S2" and "1 time(s)" in b.get("door refused", {}).get("evidence", "")
   and b.get("door refused", {}).get("need"), b)
ck("W05 bank-sms: no 'no sms' on 26-Dec (the phone's SMS are coming)", "no sms" not in b, list(b))
ck("W06 bank-sms: nothing carries the door's key or an SMS text", not any("SECRETKEY" in (r["evidence"] + r["need"]) or "bad_key" in r["evidence"] for r in b.values()))

m = live("money-flags")
ck("W07 money-flags: bank_extra S2 needs a person (5-Dec Rs 3,200; the 24-Dec one under 3 days)", m.get("bank_extra", {}).get("severity") == "S2"
   and "Rs 3,200" in m.get("bank_extra", {}).get("evidence", "") and "1 credit" in m.get("bank_extra", {}).get("evidence", ""), m.get("bank_extra"))
ck("W08 money-flags: old flags S3 (17 over 14 clinic days)", m.get("old flags", {}).get("severity") == "S3" and m["old flags"]["evidence"].startswith("17 open"),
   m.get("old flags"))
ck("W09 money-flags: lanes return_flagged + clinic_holiday open S3; docterz_vs_upi accepted by rule",
   m.get("lane return_flagged", {}).get("state") == "open" and m.get("lane clinic_holiday", {}).get("state") == "open"
   and m.get("lane docterz_vs_upi", {}).get("state") == "accepted" and m["lane docterz_vs_upi"]["note"].startswith(D.BY_RULE), {k: v["state"] for k, v in m.items()})

st = live("statements")
ck("W10 statements: HDFC Regalia card late S3 with a need; locked S3 with a need; unplaced S3; no monthly before the 10th",
   st.get("card card_hdfc_regalia", {}).get("need") and st.get("locked", {}).get("need") and "unplaced" in st
   and not any(k.startswith("monthly ") for k in st) and "card card_icici_amazon" not in st, list(st))

p = live("staff-push")
ck("W11 staff-push: shivani S2 (at the clinic, 0 devices), bhati S3; alisha (no punch), olduser (inactive), reception/shavez (devices) not",
   p.get("no device: shivani", {}).get("severity") == "S2" and p.get("no device: bhati", {}).get("severity") == "S3"
   and not any(k in p for k in ("no device: alisha", "no device: olduser", "no device: reception", "no device: shavez", "no device: manoj")), list(p))

dc = live("day-check")
ck("W12 day-check: pmiss S2 with a need; open lines S3", dc.get("pmiss", {}).get("severity") == "S2" and dc["pmiss"].get("need")
   and dc.get("open lines", {}).get("severity") == "S3", {k: v["evidence"] for k, v in dc.items()})
ck("W13 day-check: the 14-Dec and 19-Dec 'don't know' lines wait for his word (S3, a need)", dc.get("dunno", {}).get("need")
   and "14-Dec" in dc["dunno"]["evidence"] and "19-Dec" in dc["dunno"]["evidence"], dc.get("dunno"))

BAD = re.compile(r"\b(pmiss|nf|noid|less|add|rwap):|\d{6,}|SECRET|key=")
leak = [(r["check"], r["key"], r["evidence"]) for r in D.rows(con, "\"check\" IN (%s)" % ",".join("?" * 5), FIVE)
        if BAD.search(r["evidence"] + " " + r["need"] + " " + r["what"] + " " + r["key"])]
ck("W14 no evidence carries a day-check key, an SMS key or a long number", not leak, leak[:2])

# the hour's memory of day-check
real = D._mod
D._mod = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("must not be read again within the hour"))
run("2026-12-26T12:10:00", only=("day-check",))
same = live("day-check")
ck("W15 day-check: read again within the hour = the same findings, the day check not read", set(same) == set(dc) and
   dict(con.execute("SELECT \"check\", ok FROM clinic_check").fetchall()).get("day-check") == 1, list(same))
D._mod = real
run("2026-12-26T13:05:00", only=("day-check",))
ck("W16 day-check: after the hour it is read again (same findings, fresh time)", set(live("day-check")) == set(dc)
   and D.kv_get(con, "day-check.at", "").startswith("2026-12-26 13:05"), D.kv_get(con, "day-check.at", ""))

# bank-sms over the days: the walk's copy is given its own settlement SMS -- every second day from 1-Oct to 20-Dec at 07:10 (its longest
# gap 2 days), so the clocks below judge the same on any day's copy (F: the first walk read the 26-Dec copy's own dates)
cols = [r[1] for r in con.execute("PRAGMA table_info(bank_sms_settlement)")]
con.execute("DELETE FROM bank_sms_settlement")
d0 = dt.date(2026, 10, 1)
while d0 <= dt.date(2026, 12, 20):
    row = {"unit": "clinic", "credit_date": d0.isoformat(), "business_date": (d0 - dt.timedelta(days=1)).isoformat(), "amount_p": 100000,
           "balance_p": 0, "acct_tail": "0000", "ref": "WALK", "sms_text": "walk", "phone_sender": "WALK", "received_at": d0.isoformat() + " 07:10:00",
           "seen": 0, "parse_grade": "strict"}
    ks = [k for k in row if k in cols]
    con.execute("INSERT INTO bank_sms_settlement (%s) VALUES (%s)" % (", ".join(ks), ",".join("?" * len(ks))), [row[k] for k in ks])
    d0 += dt.timedelta(days=2)
con.commit()
run("2026-12-22T12:00:00", only=("bank-sms",))
ck("W17 bank-sms 22-Dec 12:00: 2 days since the last settlement SMS = its longest gap -> no settlement finding", "settlement sms" not in live("bank-sms"),
   list(live("bank-sms")))
run("2026-12-23T12:00:00", only=("bank-sms",))
b = live("bank-sms")
ck("W18 bank-sms 23-Dec 12:00: 3 days -> S3, no need", b.get("settlement sms", {}).get("severity") == "S3" and not b["settlement sms"]["need"]
   and "never more than 2 days apart" in b["settlement sms"]["evidence"], b.get("settlement sms"))
run("2026-12-23T10:30:00", only=("bank-sms",))
ck("W19 bank-sms 23-Dec 10:30 (before 11:00): today not judged yet -> no settlement finding", "settlement sms" not in live("bank-sms"))
run("2026-12-25T12:00:00", only=("bank-sms",))
b = live("bank-sms")
ck("W20 bank-sms 25-Dec: 5 days (2 past its gap + 1) -> S2 with a need", b.get("settlement sms", {}).get("severity") == "S2" and b["settlement sms"]["need"], b.get("settlement sms"))
run("2027-01-05T12:00:00", only=("bank-sms",))
b = live("bank-sms")
ck("W20b bank-sms 5-Jan: no SMS of any kind for days -> 'no sms' S3 with a need", b.get("no sms", {}).get("severity") == "S3" and b["no sms"]["need"], list(b))

# money-flags later
run("2026-12-28T12:00:00", only=("money-flags",))
ck("W21 money-flags 28-Dec: the 24-Dec Rs 5,000 joins bank_extra (2 credits)", live("money-flags").get("bank_extra", {}).get("evidence", "").startswith("2 credit"),
   live("money-flags").get("bank_extra"))

# statements in January
run("2027-01-11T12:00:00", only=("statements",))
st = live("statements")
ck("W22 statements 11-Jan: regular monthly slots without December -> S3 with a need (yes_cur_sanj); a slot with one file never (sbi_sav_manoj)",
   st.get("monthly yes_cur_sanj", {}).get("need") and "monthly sbi_sav_manoj" not in st and "monthly zerodha_acct_manoj" not in st, sorted(st)[:12])

# staff-push: a phone dropped, then a day later
reset()
run("2026-12-26T12:00:00", only=("staff-push",))
jw(SUBS, {"users": {"reception": [sub(1)], "shivani": [], "shavez": [sub(2)], "manoj": [sub(4)]}})
run("2026-12-26T12:15:00", only=("staff-push",))
p = live("staff-push")
ck("W23 staff-push: shavez 2 -> 1 device -> 'dropped: shavez' S3 with a need", p.get("dropped: shavez", {}).get("severity") == "S3"
   and p["dropped: shavez"]["need"] and "fell from 2 to 1" in p["dropped: shavez"]["evidence"], list(p))
run("2026-12-27T12:20:00", only=("staff-push",))
ck("W24 staff-push: a day later the drop is closed (fixed)", "dropped: shavez" not in live("staff-push")
   and (con.execute("SELECT state FROM clinic_finding WHERE \"check\"='staff-push' AND key='dropped: shavez'").fetchone() or [""])[0] == "fixed")
jw(PRES, {"ok": False, "people": {}})
jw(SUBS, {"users": {"reception": [], "shivani": [], "manoj": [sub(4)]}})
run("2026-12-27T12:30:00", only=("staff-push",))
p = live("staff-push")
ck("W25 staff-push: duty not known -> only the reception mobile judged (S2); shivani not guessed", p.get("no device: reception", {}).get("severity") == "S2"
   and "no device: shivani" not in p, list(p))
os.environ["DOCTOR_PUSH_SUBS"] = os.path.join(TMP, "nowhere.json")
D.SRC["push_subs"] = os.environ["DOCTOR_PUSH_SUBS"]
said = run("2026-12-27T12:45:00", only=("staff-push",))
ck("W26 staff-push: the devices file missing -> BLIND (said), its findings unchanged", "staff-push BLIND" in said and "no device: reception" in live("staff-push"), said)

# every function the file had before the kit is the same code
OLD = os.environ.get("WALK_OLD") or ""
if OLD and os.path.isfile(OLD):
    sp = importlib.util.spec_from_file_location("doctor_core_old", OLD)
    O = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(O)
    import types

    def norm(c):                                                     # the code without its line numbers (the docstring grew)
        return (c.co_code, c.co_names, c.co_varnames, tuple(norm(x) if isinstance(x, types.CodeType) else x for x in c.co_consts))
    diff = [n for n, f in vars(O).items() if isinstance(f, types.FunctionType) and f.__module__ == "doctor_core_old"
            and (n not in vars(D) or norm(f.__code__) != norm(vars(D)[n].__code__))]
    ck("W27 every function of the file before the kit is the same code in the new one", not diff and len([1 for f in vars(O).values() if isinstance(f, types.FunctionType)]) > 60, diff)
    ck("W28 the older checks keep their order and names", [n for n, _f in D.CHECKS][:len(O.CHECKS)] == [n for n, _f in O.CHECKS] and
       set(O.WITH_CON) <= set(D.WITH_CON) and D.JS.replace(D.JS[D.JS.index("var CN="):D.JS.index("};", D.JS.index("var CN=")) + 2], "") ==
       O.JS.replace(O.JS[O.JS.index("var CN="):O.JS.index("};", O.JS.index("var CN=")) + 2], ""))
else:
    ck("W27 the file before the kit to compare with (WALK_OLD)", False, "WALK_OLD not given")
con.close()
shutil.rmtree(TMP, ignore_errors=True)
print("RESULT walk_s1681 %d/%d" % (OK[0], ALL[0]))
