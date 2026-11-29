#!/usr/bin/env python3
"""walk_s995.py -- kit S995_ADVANCE_REPAY. A made-up ledger shaped like 29-Nov-2026 (an older
instalment advance and a later one waiting behind it), every check counted, nothing real touched.
Usage: python3 walk_s995.py STAFF_LEDGER_PY        (prints 'WALK S995: n/m, k FAIL' last)
On the FROM file the S995 checks must go RED (the control)."""
import os, sys, json, csv, secrets, tempfile, importlib.util, traceback

PY = os.path.abspath(sys.argv[1])
TMP = tempfile.mkdtemp(prefix="w995_")
os.environ["LEDGER_DIR"] = TMP
os.environ["STAFF_CSV"] = os.path.join(TMP, "staff.csv")
os.environ["NTFY_URL"] = ""
with open(os.environ["STAFF_CSV"], "w", newline="") as f:
    w = csv.writer(f); w.writerow(["user_id", "name", "active", "base_salary"])
    w.writerow([1, "Alpha", "Y", 40000]); w.writerow([2, "Beta", "Y", 100000])
spec = importlib.util.spec_from_file_location("sl_w995", PY)
L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)
L.LEDGER_DIR = TMP; L.STAFF_CSV = os.environ["STAFF_CSV"]

ok = [0]; n = [0]


def t(name, fn):
    n[0] += 1
    try:
        r = fn()
    except Exception as e:                                        # noqa: BLE001
        r = False; name += "  [%s: %s]" % (type(e).__name__, str(e)[:90])
    if r:
        ok[0] += 1; print("PASS", name)
    else:
        print("FAIL", name)


for name, role, link in (("doc", "checker", ""), ("doc2", "checker", ""), ("mfull", "maker_full", "Beta")):
    salt = secrets.token_hex(16)
    u = L.load_users(); u[name] = {"pw": L.hash_pw("pw", salt), "salt": salt, "role": role,
                                   "staff_link": link, "active": True}
    L.save_users(u)
users = L.load_users()


def put(row):
    base = {"id": secrets.token_hex(6), "ts_entry": "2026-11-01 10:00:00", "maker": "doc", "staff": "Alpha",
            "category": "ADVANCE_ISSUE", "date_from": "2026-08-17", "date_to": "2026-08-17", "days": 0,
            "amount": 0, "instalment": None, "narration": "", "self_flag": False, "direct": True,
            "status": "APPROVED", "checker": "doc", "ts_decision": "2026-11-01 10:00:00", "contra_of": "",
            "closed_month": "", "interest": False, "against_month": "", "special": False, "schedule": []}
    base.update(row); L.append_ledger(base); return base


# October closed (a Rs 0 marker); an older instalment advance (waterfall); the new 29-Nov one waiting behind it
put({"category": "SALARY_PAID", "amount": 0, "date_from": "2026-10", "date_to": "2026-10", "maker": "SYSTEM",
     "closed_month": "2026-10", "contra_of": ""})
old = put({"amount": 15000, "instalment": 3000, "against_month": "2026-08", "narration": "older advance"})
new = put({"amount": 9000, "instalment": 3000, "date_from": "2026-11-29", "date_to": "2026-11-29",
           "against_month": "2026-11", "special": True, "narration": "ok", "ts_entry": "2026-11-29 14:40:00"})
spare = put({"staff": "Beta", "amount": 4000, "instalment": 4000, "date_from": "2026-11-10", "date_to": "2026-11-10",
             "against_month": "2026-11", "narration": "beta's own"})


def take(month, iid):
    rows = L.close_month({}, "preview", month, dry=True) or []
    return sum(-int(r["amount"]) for r in rows if r.get("category") == "ADVANCE_INSTALMENT" and r.get("contra_of") == iid)


t("C0 the shape: the next close is 2026-11, and the 29-Nov advance takes NOTHING there (waits behind the older)",
  lambda: L.next_close_month() == "2026-11" and take("2026-11", new["id"]) == 0 and take("2026-11", old["id"]) == 3000)
t("A1 equal instalments: 9,000 in 3 from Nov = 3,000 x 3",
  lambda: L.s995_equal_schedule(9000, 3, "2026-11") == [{"month": "2026-11", "amount": 3000},
                                                         {"month": "2026-12", "amount": 3000},
                                                         {"month": "2027-01", "amount": 3000}])
t("A2 odd rupees go on the first: 10,000 in 3 = 3,334 . 3,333 . 3,333 (Dec-Jan-Feb across the year)",
  lambda: [e["amount"] for e in L.s995_equal_schedule(10000, 3, "2026-12")] == [3334, 3333, 3333]
  and L.s995_equal_schedule(10000, 3, "2026-12")[2]["month"] == "2027-02")
t("A3 untouched approved interest-free advance may be changed",
  lambda: L.s995_can_change(new)[0] is True)


def refused(fn, word):
    try:
        fn(); return False
    except (ValueError, PermissionError) as e:
        return word in str(e)


t("A4 a maker may not change it", lambda: refused(
    lambda: L.s995_set_repayment(users, "mfull", new["id"], "2026-11:9000"), "only a doctor"))
t("A5 instalments not adding up are refused", lambda: refused(
    lambda: L.s995_set_repayment(users, "doc", new["id"], [{"month": "2026-11", "amount": 3000},
                                                           {"month": "2026-12", "amount": 2000}]), "must match"))
t("A6 a first cut in a closed month (Oct) is refused", lambda: refused(
    lambda: L.s995_set_repayment(users, "doc", new["id"], [{"month": "2026-10", "amount": 9000}]), "cannot be before 2026-11"))
t("A7 a month twice is refused", lambda: refused(
    lambda: L.s995_set_repayment(users, "doc", new["id"], [{"month": "2026-11", "amount": 4500},
                                                           {"month": "2026-11", "amount": 4500}]), "twice"))
SCH = [{"month": "2026-11", "amount": 3000}, {"month": "2026-12", "amount": 2000},
       {"month": "2027-01", "amount": 2000}, {"month": "2027-02", "amount": 2000}]
t("A8 HIS ASK: Nov 3,000 then Dec/Jan/Feb 2,000 saved on the advance",
  lambda: L.s995_set_repayment(users, "doc", new["id"], SCH, "as agreed") == SCH)
row_now = lambda iid: next(r for r in L.load_ledger() if r["id"] == iid)
t("A9 the row keeps amount/person/date; schedule set; instalment = amount; the change kept with who",
  lambda: (lambda r: r["amount"] == 9000 and r["staff"] == "Alpha" and r["date_from"] == "2026-11-29"
           and r["schedule"] == SCH and r["instalment"] == 9000 and r["repay_changes"][-1]["by"] == "doc"
           and r["repay_changes"][-1]["from_instalment"] == 3000 and r["repay_changes"][-1]["why"] == "as agreed")(row_now(new["id"])))
t("A10 THE PROOF: the Nov close now takes 3,000 from it, the older advance still its 3,000",
  lambda: take("2026-11", new["id"]) == 3000 and take("2026-11", old["id"]) == 3000)
t("A11 the lane is the schedule (both the ledger and the salary sheet's reading)",
  lambda: L.advance_lane({"issue": row_now(new["id"]), "interest": False, "instalment": 9000}) == "schedule")
t("A12 an interest-bearing loan cannot be changed", lambda: not L.s995_can_change(
    dict(row_now(new["id"]), interest=True))[0])
q1 = put({"staff": "Beta", "amount": 1200, "instalment": 400, "date_from": "2026-11-12", "date_to": "2026-11-12",
          "against_month": "2026-11", "narration": "quota case"})
try:
    L.s995_set_repayment(users, "doc", q1["id"], [{"month": "2026-11", "amount": 1200}])
except Exception:                                                 # noqa: BLE001  (the FROM has no such door)
    pass
t("A14 'all from its own month' becomes the ordinary in-full advance (quota lane, no one-step schedule)",
  lambda: row_now(q1["id"])["schedule"] == [] and row_now(q1["id"])["instalment"] == 1200
  and L.advance_lane({"issue": row_now(q1["id"]), "interest": False, "instalment": 1200}) == "quota")
t("A15 make_entry itself refuses instalments starting in a closed month (Oct) -- the close would take two at once",
  lambda: refused(lambda: L.make_entry(users, "doc", "Beta", "ADVANCE_ISSUE", "2026-11-29", "2026-11-29", 0, "600", "x",
                                       schedule="2026-10:300,2026-11:300", dup_check=False), "cannot be before 2026-11"))
t("A16 ... and instalments starting before the advance's own month (entered against Dec, first cut Nov)",
  lambda: refused(lambda: L.make_entry(users, "doc", "Beta", "ADVANCE_ISSUE", "2026-11-29", "2026-11-29", 0, "600", "x",
                                       against_month="2026-12", schedule="2026-11:300,2026-12:300", dup_check=False),
                  "cannot be before 2026-12"))
cut = put({"category": "ADVANCE_INSTALMENT", "amount": -1000, "contra_of": spare["id"], "staff": "Beta",
           "maker": "SYSTEM", "closed_month": "2026-10", "date_from": "2026-10", "date_to": "2026-10"})
t("A13 after a cut nothing may change", lambda: L.s995_can_change(spare)[0] is False and refused(
    lambda: L.s995_set_repayment(users, "doc", spare["id"], "2026-12:4000"), "already recorded"))

pd = L.make_entry(users, "doc", "Alpha", "ADVANCE_ISSUE", "2026-11-29", "2026-11-29", 0, "30000", "pending one",
                  special=True, schedule="2026-11:10000,2026-12:10000,2027-01:10000", dup_check=False)
mk = put({"category": "SALARY_PAID", "amount": 0, "date_from": "2026-11", "date_to": "2026-11", "maker": "SYSTEM",
          "closed_month": "2026-11", "contra_of": "", "staff": "Gamma"})       # November closes with it pending
t("A17 approving it after the close is refused, pointing to Change repayment",
  lambda: refused(lambda: L.decide(users, "doc2", pd["id"], True), "/repay/" + pd["id"])
  and row_now(pd["id"])["status"] == "PENDING")
t("A18 the pending advance's repayment can be set again from December, then it approves",
  lambda: L.s995_set_repayment(users, "doc", pd["id"], "2026-12:10000,2027-01:10000,2027-02:10000")
  and (L.decide(users, "doc2", pd["id"], True) or True) and row_now(pd["id"])["status"] == "APPROVED")
L.update_row(pd["id"], {"status": "REJECTED"})                                # out of the rest of the walk
L.update_row(mk["id"], {"closed_month": "2026-10", "date_from": "2026-10", "date_to": "2026-10"})   # back to Oct closed
# ---- the web pages
app = L.create_app(); app.config["TESTING"] = True
cd = app.test_client(); cd.post(L.URL_PREFIX + "/login", data={"u": "doc", "p": "pw"})
cm = app.test_client(); cm.post(L.URL_PREFIX + "/login", data={"u": "mfull", "p": "pw"})
P = L.URL_PREFIX
pg = cd.get(P + "/").data.decode()
t("B1 the entry form asks how it is recovered: full / instalments, how many, same or own; no schedule textarea",
  lambda: "How is it recovered?" in pg and 'name="rmode"' in pg and 'id="rp_n"' in pg and 'value="own"' in pg
  and "<textarea name=\"schedule\"" not in pg and "s995Repay" in pg)
t("B2 the SPECIAL tick says the narration is enough", lambda: "that is its record" in pg and "Needs the signed" not in pg)
r = cd.post(P + "/", data={"staff": "Beta", "category": "ADVANCE_ISSUE", "date_from": "2026-11-29", "amount": "6000",
                          "narration": "walk inst", "rmode": "inst", "against_month": "2026-11",
                          "schedule": "2026-11:2000,2026-12:2000,2027-01:2000", "special": "1", "dup_ok": "1"}).data.decode()
b_rows = [x for x in L.load_ledger() if x.get("narration") == "walk inst"]
t("B3 an advance saved with instalments carries them as its schedule",
  lambda: len(b_rows) == 1 and b_rows[0]["schedule"] == [{"month": "2026-11", "amount": 2000},
                                                          {"month": "2026-12", "amount": 2000},
                                                          {"month": "2027-01", "amount": 2000}]
  and "Recovered by instalments" in r)
r2 = cd.post(P + "/", data={"staff": "Beta", "category": "ADVANCE_ISSUE", "date_from": "2026-11-29", "amount": "500",
                           "narration": "walk empty", "rmode": "inst", "against_month": "2026-11", "schedule": "",
                           "dup_ok": "1"}).data.decode()
t("B4 'In instalments' with none laid down is NOT saved",
  lambda: "NOT saved" in r2 and not [x for x in L.load_ledger() if x.get("narration") == "walk empty"])
r2b = cd.post(P + "/", data={"staff": "Beta", "category": "ADVANCE_ISSUE", "date_from": "2026-11-29", "amount": "600",
                            "narration": "walk early", "rmode": "inst", "against_month": "2026-11",
                            "schedule": "2026-10:300,2026-11:300", "dup_ok": "1"}).data.decode()
t("B4b instalments starting before the advance's month (a closed month) are NOT saved",
  lambda: "NOT saved" in r2b and "cannot be before 2026-11" in r2b
  and not [x for x in L.load_ledger() if x.get("narration") == "walk early"])
r3 = cd.post(P + "/", data={"staff": "Beta", "category": "ADVANCE_ISSUE", "date_from": "2026-11-29", "amount": "500",
                           "narration": "walk full", "rmode": "full", "against_month": "2026-11",
                           "instalment": "100", "schedule": "2026-11:500", "dup_ok": "1"}).data.decode()
f_rows = [x for x in L.load_ledger() if x.get("narration") == "walk full"] or [{"id": "none", "schedule": [1]}]
t("B5 'All from one month' ignores any stray instalment/schedule: recovered in full that month",
  lambda: len(f_rows) == 1 and not f_rows[0]["schedule"] and f_rows[0]["instalment"] == 500
  and L.advance_lane({"issue": f_rows[0], "interest": False, "instalment": 500}) == "quota")
t("B6 the change page: 200 for the doctor, 403 for a maker",
  lambda: cd.get(P + "/repay/" + f_rows[0]["id"]).status_code == 200
  and cm.get(P + "/repay/" + f_rows[0]["id"]).status_code == 403)
rp = cd.post(P + "/repay/" + f_rows[0]["id"], data={"rmode": "full", "full_month": "2026-12",
                                                    "back": P + "/advances"})
t("B7 the change page saves 'all from December' and goes back where he was",
  lambda: rp.status_code == 302 and rp.headers["Location"].endswith(P + "/advances")
  and row_now(f_rows[0]["id"])["schedule"] == [{"month": "2026-12", "amount": 500}])
rp2 = cd.post(P + "/repay/" + f_rows[0]["id"], data={"rmode": "full", "full_month": "2026-12",
                                                     "back": "https://elsewhere.example/x"})
t("B8 an outside back address is never followed",
  lambda: rp2.status_code == 302 and "elsewhere" not in rp2.headers["Location"])
st = cd.get(P + "/statement?staff=Alpha").data.decode()
t("B9 the statement card offers Change repayment + Cancel for the untouched advance",
  lambda: "Change repayment" in st and "Cancel &mdash; wrong entry" in st and ("/repay/" + new["id"]) in st)
stb = cd.get(P + "/statement?staff=Beta").data.decode()
t("B10 no buttons on the advance that has a cut", lambda: ("/repay/" + spare["id"]) not in stb)
adv = cd.get(P + "/advances").data.decode()
t("B11 the Advances page offers them too, and no 'application owed' for a SPECIAL with its narration",
  lambda: ("/repay/" + new["id"]) in adv and "application owed" not in adv)
cf = cd.post(P + "/contra", data={"id": f_rows[0]["id"], "narration": "wrong entry", "back": P + "/advances"}).data.decode()
t("B12 Cancel opens the confirm page carrying the way back", lambda: "Confirm the reversal" in cf
  and ('value="%s/advances"' % P) in cf)
c2 = cd.post(P + "/contra2", data={"id": f_rows[0]["id"], "narration": "wrong entry", "back": P + "/advances"})
t("B13 the confirmed cancel reverses it and returns to the Advances page",
  lambda: c2.status_code == 302 and c2.headers["Location"].endswith(P + "/advances")
  and any(x.get("contra_of") == f_rows[0]["id"] and x["amount"] == -500 for x in L.load_ledger()))
t("B14 a cancelled advance offers no more buttons", lambda: not L.s995_can_change(row_now(f_rows[0]["id"]))[0])

# ---- the 'Every advance' words for an advance REALLY waiting behind an older one
wait = put({"amount": 2000, "instalment": 1000, "date_from": "2026-11-20", "date_to": "2026-11-20",
            "against_month": "2026-11", "narration": "waits", "ts_entry": "2026-11-20 10:00:00"})
st2 = L.statement_months_html("Alpha")
t("B15 'Every advance' tells a waiting advance it waits (not 'to be cut in Nov')",
  lambda: "waits for the older advance" in st2)
d = L.make_entry(users, "doc", "Alpha", "ADVANCE_ISSUE", "2026-11-29", "2026-11-29", 0, "30000", "big one",
                 special=True, dup_check=False)
L.decide(users, "doc2", d["id"], True)
t("B16 a SPECIAL with a narration approves and owes no application",
  lambda: row_now(d["id"])["status"] == "APPROVED" and not row_now(d["id"]).get("application_owed"))
t("B17 the version says S995", lambda: "S995" in L.APP_VERSION)
print("WALK S995: %d/%d, %d FAIL" % (ok[0], n[0], n[0] - ok[0]))
