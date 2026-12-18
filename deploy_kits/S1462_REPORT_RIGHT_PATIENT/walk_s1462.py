"""walk_s1462.py <finance dir with the files to test> <finance.db> -- on a COPY, with made-up patients (IDs 9999xxxx) added to the copy only."""
import datetime as dt
import json
import os
import shutil
import sqlite3
import sys
import tempfile

SRC, DB0 = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
T = tempfile.mkdtemp(prefix="w1462.")
DB = os.path.join(T, "f.db")
a = sqlite3.connect("file:%s?mode=ro" % DB0, uri=True)
b = sqlite3.connect(DB)
a.backup(b)
a.close()
b.close()
NOW = dt.datetime.now().replace(hour=14, minute=0, second=0, microsecond=0)
os.environ["SLIP_NOW"] = NOW.isoformat()
os.environ["FINANCE_DB"] = DB
sys.path.insert(0, SRC)
D = lambda n: (NOW.date() - dt.timedelta(days=n)).isoformat()      # noqa: E731
P = F = 0


def chk(name, ok, why=""):
    global P, F
    P, F = P + bool(ok), F + (not ok)
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  -- %s" % str(why)[:200]))


def end():
    if os.environ.get("BOX_TO"):                             # for a look: the made-up rows alone
        con.execute("DELETE FROM lab_hold WHERE msg_id NOT LIKE 'w%'")
        u = {"user": "reception", "roles": ["maker"]}
        SL._s1462_undo(con, con.execute("SELECT * FROM lab_hold WHERE msg_id='wa1'").fetchone(), "x")
        with app.test_request_context("/"):
            page = SL._shell("Report baaki", SL._s1462_box(con, u) + SL._PEND_CSS, "hi")
        open(os.environ["BOX_TO"], "w", encoding="utf-8").write(page)
    print("RESULT S1462 %d/%d" % (P, P + F))
    shutil.rmtree(T, ignore_errors=True)
    sys.exit(0 if not F else 1)


def hook(_t, v, tb):
    import traceback
    chk("the walk ran to its end", False, "%r %s" % (v, traceback.format_tb(tb)[-1]))
    end()


sys.excepthook = hook
from flask import Flask, g, request                         # noqa: E402
import slip_log as SL                                       # noqa: E402
import records as R                                         # noqa: E402

con = sqlite3.connect(DB, check_same_thread=False)
con.row_factory = sqlite3.Row
ROLE = {"who": "reception", "roles": ["maker"]}
app = Flask("w")


def req(*roles, unit=None):
    u = {"user": ROLE["who"], "roles": list(ROLE["roles"])}
    if set(ROLE["roles"]) & set(roles):
        return u, None
    return None, ("denied", 403)


SL._db, SL._require, SL._audit = (lambda: con), req, None
app.register_blueprint(SL.bp)
app.add_url_rule("/finance/records/api/lab-file", "lf", lambda: "{}", methods=["POST"])
C = app.test_client()
SL.ensure(con)
SL.pend_ensure(con)
SL.noid_ensure(con)
R.ensure(con)
try:
    SL.s1462_settle_certain(con)                            # the real rows first, so that the made-up ones are counted alone
except AttributeError:
    pass
con.execute("UPDATE lab_noid SET how='gone' WHERE clinic_id='' AND how=''")


def pat(cid, name):
    con.execute("INSERT INTO patient_ref(clinic_id, name, phone_last4) VALUES (?,?,'0000')", (cid, name))


def order(day, cid, name):
    con.execute("INSERT INTO blood_order(day, clinic_id, name_seen, logged_by, logged_at) VALUES (?,?,?,?,?)", (day, cid, name, "walk", day + " 10:00:00"))


def mail(mid, cid, day, name):
    con.execute("INSERT INTO lab_report(msg_id, clinic_id, received_at) VALUES (?,?,?)", (mid, cid, day + " 11:00:00"))
    con.execute("INSERT INTO record_file(clinic_id, kind, day, drive_id, file_name, source, source_ref) VALUES (?,?,?,?,?,?,?)",
                (cid, "blood", day, "drv" + mid, "%s \u00b7 %s \u00b7 %s \u00b7 Blood report.pdf" % (day, cid, name), "lab_mail", mid + "#drv"))
    con.commit()


def pend():
    return {o["clinic_id"] for o in SL.blood_pending(con)[0]}


def onrec(cid):
    return con.execute("SELECT COUNT(*) FROM record_file WHERE clinic_id=? AND state='ok' AND kind='blood'", (cid,)).fetchone()[0]


def html(who="reception", roles=("maker",)):
    ROLE.update(who=who, roles=list(roles))
    r = C.get("/finance/slips/pending")
    return r.get_data(as_text=True)


def tap(**f):
    ROLE.update(who="reception", roles=["maker"])
    return C.post("/finance/slips/pending/hold", data=f).status_code


for c, n in (("99990001", "Zubaida Walkwala"), ("99990002", "Omprakash Testwal"), ("99990003", "Pallavi Ghoshwala"), ("99990004", "Asheesh"),
             ("99990005", "Siyaram"), ("99990006", "Tulsidas Namoona"), ("9999007", "Ganga Bracketwal")):
    pat(c, n)

# A a report of one patient with another's ID
order(D(5), "99990001", "Zubaida Walkwala")
order(D(4), "99990002", "Omprakash Testwal")
mail("wa1", "99990002", D(3), "MRS. ZUBEDA WALKWALA")
p = pend()
chk("A1 the wrong patient's own test is NOT closed by it", "99990002" in p, p & {"99990001", "99990002"})
chk("A2 it is on nobody's record until told", onrec("99990002") == 0 and onrec("99990001") == 0)
chk("A3 no lab_report row stands for it", con.execute("SELECT COUNT(*) FROM lab_report WHERE msg_id='wa1'").fetchone()[0] == 0)
h = html()
i, j = h.find("Yeh report Zubaida Walkwala (99990001) ki hai?"), h.find("Blood report baaki")
chk("A4 the page asks by name and ID, above the list", 0 <= i < j, (i, j))
chk("A5 Haan and Nahi are both there; the old 'naam alag' box is not", "<b>Haan</b>" in h and "<summary>Nahi</summary>" in h and 'id="bm"' not in h)
chk("A6 a doctor sees it without the buttons", "ZUBEDA" in html("manoj", ("checker",)) and "Yeh report Zubaida" not in html("manoj", ("checker",)))
chk("A7 the count of names that differ", (SL.pending_counts(con) or {}).get("name_mismatch") == len(SL.name_mismatches(con)) >= 1)
tap(msg="wa1", to="99990001")
chk("A8 Haan: the report is on her record, her test closed, his still open", onrec("99990001") == 1 and "99990001" not in pend() and "99990002" in pend())
chk("A9 Check karein's own settle keeps it so", R.s1023_settle(con) == 0 and con.execute("SELECT clinic_id FROM lab_report WHERE msg_id='wa1'").fetchone()[0] == "99990001")
chk("A10 'Wapas' stands on the page", "Sahi mareez par daali gayi" in html() and 'value="undo"' in html())
tap(msg="wa1", to="undo")
chk("A11 Wapas: held again, her test open again, off her record", "99990001" in pend() and onrec("99990001") == 0 and len([x for x in SL.s1462_held(con) if x["msg_id"] == "wa1"]) == 1)
n0 = con.execute("SELECT note FROM record_file WHERE source_ref='wa1#drv'").fetchone()[0]
chk("A12 and the move's note is gone with it", n0 == "", n0)
mail("wa2", "99990002", D(2), "MRS. ZUBEDA WALKWALA")        # the lab mails a copy
pend()
tap(msg="wa1", to="99990001")
chk("A13 the copy is offered to the same patient first", "isi report ki doosri copy" in html() and SL._s1462_cands(con, [x for x in SL.s1462_held(con) if x["msg_id"] == "wa2"][0])[0]["cid"] == "99990001")
tap(msg="wa2", to="typed", typed="77770000")
chk("A14 a typed ID nobody has is refused", any(x["msg_id"] == "wa2" for x in SL.s1462_held(con)))
tap(msg="wa2", to="typed", typed="99990001")
chk("A15 a typed ID files it", not any(x["msg_id"] == "wa2" for x in SL.s1462_held(con)) and onrec("99990001") == 2)

# B 'the ID is right after all'
order(D(6), "99990003", "Pallavi Ghoshwala")
mail("wb1", "99990003", D(5), "MS. KIRTIDA OTHERNAME")
chk("B1 held", "99990003" in pend() and onrec("99990003") == 0)
chk("B2 no likely patient: the page says so and takes an ID", "Naam se koi mareez nahi mila" in html())
tap(msg="wb1", to="same")
chk("B3 'ki hi hai': on that record, the test closed, never asked again", onrec("99990003") == 1 and "99990003" not in pend() and not any(x["msg_id"] == "wb1" for x in SL.s1462_held(con)))

# C the same patient spelt otherwise is never held
for k, (cid, nm) in enumerate((("99990004", "MR. ASHISH KUMAR"), ("99990005", "MR. SIYA RAM"), ("99990006", "TULSI DAS"))):
    mail("wc%d" % k, cid, D(1), nm)
SL.blood_pending(con)
chk("C1 Asheesh / Ashish, Siyaram / Siya Ram, Tulsidas / Tulsi Das", all(onrec(c) == 1 for c in ("99990004", "99990005", "99990006")))

# D the bracket
def noid(mid, name, day):
    con.execute("INSERT INTO lab_noid(msg_id, name, received_at) VALUES (?,?,?)", (mid, name, day + " 12:00:00"))
    con.commit()


order(D(2), "9999007", "Ganga Bracketwal")
noid("wd1", "MRS. GANGA BRACKETWAL ( 9999007", D(1))
noid("wd2", "MR. NAMELESS ELSEWHERE ( 9999007", D(1))
noid("wd3", "MRS. GANGA BRACKETWAL ( 99990077", D(1))
con.execute("UPDATE blood_order SET outcome='not_tested' WHERE clinic_id='9999007'")   # by the ID alone, not by the open test
con.commit()
SL.blood_pending(con)
g1 = {r["msg_id"]: r["clinic_id"] for r in con.execute("SELECT msg_id, clinic_id FROM lab_noid WHERE msg_id LIKE 'wd%'")}
chk("D1 an unclosed bracket still gives its ID", g1["wd1"] == "9999007", g1)
chk("D2 but not when the name is another's", g1["wd2"] == "", g1)
con.execute("DELETE FROM lab_noid WHERE msg_id='wd1'")
con.commit()
c3 = SL.noid_candidates(con, "MRS. GANGA BRACKETWAL ( 99990077", D(1) + " 12:00:00")
chk("D3 one digit too many: the right one is offered first, with the reason", bool(c3) and c3[0]["cid"] == "9999007" and "ank zyada" in c3[0]["why"], c3[:1])

# E thirty days for both
order(D(28), "99990006", "Tulsidas Namoona")
con.execute("DELETE FROM lab_report WHERE clinic_id='99990006'")
con.commit()
chk("E1 an old line is on the list", "99990006" in pend())
con.execute("INSERT INTO lab_report(msg_id, clinic_id, received_at) VALUES ('we1','99990006',?)", (D(0) + " 09:00:00",))
con.commit()
chk("E2 a report 28 days later clears it", "99990006" not in pend())
chk("E3 Check karein agrees: the same 30 days", SL.LAB_WINDOW_DAYS == R.S1023_AFTER == 30 and not any(x.get("clinic_id") == "99990006" and x.get("kind") == "blood" for x in R.check_items(con)))
MAP = os.environ.get("DUTY_MAP_JSON", "/root/deploy/repo/claude_code_briefs/DUTY_MAP.json")
m = {d["id"]: d for d in json.load(open(MAP, encoding="utf-8"))["duties"]}
chk("E4 the duty map's two blood lines say 30 days and run", all("'+30 days'" in m[k]["due_sql"] and con.execute(m[k]["due_sql"]).fetchone() is not None for k in ("alisha.check_blood", "sukhveer.blood_mail")))

# F the door and the safety
mail("wf1", "99990002", D(0), "MRS. ZUBEDA WALKWALA")
app2_ok = C.post("/finance/records/api/lab-file").status_code
chk("F1 held the moment the mailbox hands it over", app2_ok == 200 and onrec("99990002") == 0)
con.execute("INSERT INTO lab_report(msg_id, clinic_id, received_at) VALUES ('wf1','99990002',?)", (D(0) + " 09:00:00",))
con.commit()
chk("F2 the mailbox telling it again does not close the wrong test", "99990002" in pend())
ROLE.update(who="x", roles=["other"])
chk("F3 another login cannot tap", C.post("/finance/slips/pending/hold", data=dict(msg="wf1", to="99990001")).status_code == 403)
left, filed = SL.s1462_settle_certain(con)
chk("F4 the install's step files a certain copy by itself", filed >= 1 and not any(x["msg_id"] == "wf1" for x in SL.s1462_held(con)), (left, filed))
mail("wf2", "99990003", D(0), "MR. ASHISH WALKAR")
SL.s1462_settle_certain(con)
chk("F5 and never one with no test waiting", any(x["msg_id"] == "wf2" for x in SL.s1462_held(con)))
chk("F6 no transaction left open", not con.in_transaction)
end()
