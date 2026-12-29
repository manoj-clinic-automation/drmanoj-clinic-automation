#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1727.py <to> <live> [--one] -- S1727_LAB_NOTES_MARKS_SLIPS (NK Pathology, session 818, 29-Dec-2026). Made-up data only (no patient of the lab), the real
lab_door.py mounting every module, every page asked through Flask's own client. M = the high/low marks of the letters in the old and the new words; J = a slip joined to
reception's entry only when it is certain; N = the report notes: the page, the files, the sheet, who may, the OK, the data step.
Without --one: the walk on <to>, the CONTROL (the live files alone, must go red), the MUTANTS (each must go red), then 'WALK n/m' last."""
import base64
import datetime as dt
import io
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import zipfile

KDIR = os.path.dirname(os.path.abspath(__file__))
MUT = (
    ("lab_typed.py", "(x.get(\"lt\") and not m.group(1))", "False"),
    ("lab_typed.py", "Sufficient\\s*:", "Sufficiently\\s*:"),
    ("lab_collect.py", "    if len(xs) != 1:\n        return None\n    sid, kind", "    if not xs:\n        return None\n    sid, kind"),
    ("lab_collect.py", "        if x == sid or J.norm_num(s) == slip:", "        if False:"),
    ("lab_collect.py", "kind == \"dth_opd\" or book == \"DTH OPD\"", "True"),
    ("lab_collect.py", "WHERE cancelled_at IS NULL AND day>=? AND day<=?", "WHERE day>=? AND day<=?"),
    ("lab_notes.py", "    if not (x[\"ok\"] or LT.may_set(u)):", "    if False:"),
    ("lab_notes.py", "\"\\r\\n\".join(", "\"\\n\".join("),
    ("lab_notes.py", "xs = [x for x in items(c) if x[\"ok\"] or LT.may_set(u)]", "xs = items(c)"),
)


def runs():
    new, live = [os.path.abspath(x) for x in sys.argv[1:3]]
    top = tempfile.mkdtemp(prefix="w1727m_")
    say = lambda d: subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), d, live, "--one"], stdout=subprocess.PIPE,      # noqa: E731
                                   stderr=subprocess.STDOUT).stdout.decode("utf-8", "replace")
    last = lambda t: ([z for z in t.splitlines() if z.startswith("ONE ")] or ["ONE none"])[-1][4:]      # noqa: E731
    red = lambda z: "/" in z and z.split("/")[0] != z.split("/")[1]      # noqa: E731
    r = say(new)
    print(r)
    d = os.path.join(top, "old")
    os.makedirs(d)
    c = last(say(d))
    n = 0
    for i, (fn, a, b) in enumerate(MUT):
        d = os.path.join(top, "m%d" % i)
        shutil.copytree(new, d)
        s = open(os.path.join(d, fn), encoding="utf-8").read()
        if s.count(a) != 1:
            print("MUTANT %d not found (%d)" % (i, s.count(a)))
            continue
        open(os.path.join(d, fn), "w", encoding="utf-8").write(s.replace(a, b))
        z = last(say(d))
        if red(z):
            n += 1
        else:
            print("MUTANT %d is %s: %s" % (i, z, a[:80]))
    shutil.rmtree(top, ignore_errors=True)
    print("CONTROL %s" % ("red" if red(c) else "GREEN (proves nothing) %s" % c))
    print("MUTANTS %d/%d red" % (n, len(MUT)))
    print("WALK %s" % last(r))


if "--one" not in sys.argv:
    runs()
    raise SystemExit(0)

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
TMP = tempfile.mkdtemp(prefix="w1727_")
os.makedirs(os.path.join(TMP, "dth"))
os.makedirs(os.path.join(TMP, "_off"))
os.environ.update(CONSOLE_ATT_DIR=TMP, S1321_OFF=os.path.join(TMP, "no1321"), LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"),
                  LAB_DTH_DB=os.path.join(TMP, "dth", "lab.db"), LAB_KEYS=os.path.join(TMP, "none"), FIN_DB=os.path.join(TMP, "finance.db"),
                  LAB_PUSH_STUB=os.path.join(TMP, "p.jsonl"), LAB_BEAT=os.path.join(TMP, "beat.json"), TILE_GRANTS_FILE=os.path.join(TMP, "grants.json"),
                  LAB_STAFF_FRESH="0", LAB_CRIT_EVERY="0", LAB_RPY=sys.executable)
CODE = os.path.join(TMP, "code")                                          # the live files with the judged ones laid over them, as on the box
shutil.copytree(LIVE, CODE, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
for x_ in os.listdir(TO):
    if x_.endswith(".py"):
        shutil.copy(os.path.join(TO, x_), CODE)
sys.path.insert(0, CODE)
RES = []


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    RES.append(bool(ok))
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:700]))


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
D0 = dt.datetime.now(IST).date()
FIX = dt.datetime(D0.year, D0.month, D0.day, 20, 45, tzinfo=IST)
iso = lambda k: (D0 - dt.timedelta(days=k)).isoformat()                    # noqa: E731
T = iso(0)
f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [
    ("darpan.owners", "manoj"), ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer"), ("lab.journey.on", "1"), ("lab.collect.on", "1"),
    ("lab.journey.since", iso(25)), ("lab.journey.lead", "labmate"), ("lab.backlog.cut", iso(25)), ("lab.backlog.until", iso(-5)),
    ("lab.staff.since", iso(12)), ("lab.desk.logins", "bhawna"), ("lab.reception.logins", "shivani,alisha,shavez"),
    ("lab.dth.logins", "sandeep,surendra"), ("lab.urine.since", iso(20)), ("lab.report.logins", "shavez")])
f.commit()
WHO = {"user": "manoj"}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa
with open(os.path.join(LIVE, "lab_reader.py"), encoding="utf-8") as fh:
    SCHEMA = re.search(r'SCHEMA = """(.*?)"""', fh.read(), re.S).group(1)
for p in (os.environ["LAB_DB"], os.environ["LAB_DTH_DB"]):
    x = sqlite3.connect(p)
    x.executescript(SCHEMA)
    have = [r[1] for r in x.execute("PRAGMA table_info(bills)")]
    for col in ("req_no", "clinic_id"):
        if col not in have:
            x.execute("ALTER TABLE bills ADD COLUMN %s TEXT" % col)
    x.executescript("CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));"
                    "CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT);")
    x.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", T + " 05:00:00"), ("copy", "x"), ("loaded_at", T)])
    x.commit()
    x.close()
with open(os.environ["LAB_BEAT"], "w", encoding="utf-8") as fh:
    json.dump({"received_ts": 0}, fh)
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_staff as LS                                                    # noqa: E402

J.now = lambda: FIX
LS.now = lambda: FIX
app = Flask("w1727")
lab_door.init(app, lambda: f)
cl = app.test_client()


def q(sql, *a):
    c = sqlite3.connect(os.environ["LAB_DB"])
    try:
        return c.execute(sql, a).fetchall()
    finally:
        c.close()



def ins(t, **k):
    c = sqlite3.connect(os.environ["LAB_DB"])
    try:
        i = c.execute("INSERT INTO %s (%s) VALUES (%s)" % (t, ",".join(k), ",".join("?" * len(k))), list(k.values())).lastrowid
        c.commit()
        return i
    finally:
        c.close()


def as_(u):
    WHO["user"] = u


def get(u, p):
    as_(u)
    r = cl.get(p)
    return r.status_code, r.get_data()


def post(u, p, body):
    as_(u)
    r = cl.post(p, data=json.dumps(body), content_type="application/json")
    return r.status_code, (r.get_json(silent=True) or {})


def ok(name, v, why=""):
    safe(name, lambda: (v() if callable(v) else v, why))


import lab_collect as LC                                                   # noqa: E402
import lab_typed as T                                                      # noqa: E402

NOTES = json.load(open(os.path.join(KDIR, "notes_s1727.json"), encoding="utf-8"))
BY = dict((x["n"], x) for x in NOTES)
get("shivani", "/finance/lab/r"), get("sandeep", "/finance/lab/dth"), get("manoj", "/finance/lab/tests")                                         # the tables of the lab's own pages

# ---- M: the marks
mark = lambda code, t, sex="F": [T.way(x, code) for x in T.read(code, t, sex)]      # noqa: E731
fill = lambda n, v: re.sub(r"= {6,}", "= %s " % v, BY[n]["text"], count=1)      # noqa: E731
CRP, VD, HB = "G08S03T02", "G06S01T35", "G01S03T18"
for nm, code, n, xs in (("CRP", CRP, 14, (("4.2", "in"), ("9.9", "in"), ("10", "high"), ("48", "high"), (">200", "high"), ("<5", "in"))),
                        ("Vitamin D", VD, 15, (("12.4", "low"), ("30", "in"), ("64", "in"), ("131", "high"))),
                        ("HbA1c", HB, 12, (("5.2", "in"), ("5.6", "in"), ("5.7", "high"), ("9.1", "high"))),
                        ("HbA1c Comment 3", HB, 2, (("5.6", "in"), ("7.4", "high")))):
    for v, w_ in xs:
        ok("M new words, %s %s: %s" % (nm, v, w_), lambda: mark(code, fill(n, v)) == [w_], str(mark(code, fill(n, v))))
    ok("M new words, %s: the form nobody filled is blank" % nm, T.state(code, BY[n]["text"]) == "blank", T.state(code, BY[n]["text"]))
OLD = ((CRP, "Patient's Value = %s mg/L\nIn healthy people CRP does do not exceed 6 mg/L", (("5", "in"), ("6", "in"), ("7", "high"))),
       (VD, "25 Hydroxy Vitamin D = %s ng/ml\nNormal value 30-100 ng/ml", (("12", "low"), ("30", "in"), ("120", "high"))),
       (HB, "Patient's Value = %s %%\nNormal - 4.5 - 6.0 %%", (("4.1", "low"), ("6.0", "in"), ("6.1", "high"))))
for code, t, xs in OLD:
    ok("M old words %s: as before" % code, all(mark(code, t % v) == [w_] for v, w_ in xs), str([mark(code, t % v) for v, _w in xs]))
odd = BY[12]["text"].replace("Patient's Value =", "PATIENT'S VALUE % HbAIC =")
ok("M the line 'PATIENT'S VALUE % HbAIC = 9.06 %' is read, high", mark(HB, re.sub(r"= {6,}", "= 9.06 ", odd, count=1)) == ["high"])
ok("M ... and its empty form is blank", T.state(HB, odd) == "blank")
ok("M two different values in one letter: not read", T.read(HB, fill(12, "7.1") + "\nPatient's Value = 8.1 %", "F") == [])
for i in range(12):
    ins("lm_letter", source=J.MACHINE, id="L%d" % i, refno="R%d" % i, code=CRP, text=fill(14, str(3 + 4 * i)), digest="d", asof=iso(0))
c0 = sqlite3.connect(os.environ["LAB_DB"])
ok("M a result stored days ago has its mark when it is shown (nothing is re-entered)", lambda: [T.way(T.values(c0, J.MACHINE, "R%d" % i, CRP)[0], CRP) for i in (0, 11)] == ["in", "high"])
c0.close()

# ---- J: the slips
D = iso(1)
sm = lambda slip, **k: ins("lab_sample", **dict(dict(machine=J.MACHINE, day=D, series="d", lab_no=str(40 + len(RES)), kind="lab", slip_no=slip, book="DTH OPD", who="shivani", at=D + " 11:00:00"), **k))      # noqa: E731
co = lambda slip, **k: ins("lab_collect", **dict(dict(kind="dth_opd", staff="sandeep", place="DTH OPD", day=D, slip_no=slip, state="sent", who="sandeep", at=D + " 10:30:00"), **k))      # noqa: E731
A = {}
A["yes"] = (co("6101"), sm("6101"))
A["centre"] = (co("6102", kind="centre", place="Dr Mehta"), sm("06102", kind="centre", book="Dr Mehta"))
A["no such slip"] = (co("6103"), None)
A["two entries"] = (co("6104"), sm("6104"), sm("6104"))
A["cancelled entry"] = (co("6105"), sm("6105", cancelled_at=D + " 12:00:00"))
A["another book"] = (co("6106"), sm("6106", book="Dr Mehta"))
A["the day before"] = (co("6107"), sm("6107", day=iso(2)))
A["two photos of one slip"] = (co("6108"), sm("6108"))
co("6108")
A["no slip number"] = (co(None, kind="dth_ipd", place="DTH IPD", ipd_no="7101"), sm(None, ipd_no="7102", book="DTH IPD"))
held = sm("6109")
co("6100", sample_id=held, state="arrived")
A["held by another"] = (co("6109"), held)
c0 = sqlite3.connect(os.environ["LAB_DB"])
LC.bill_links(c0)
c0.close()
at = lambda k: q("SELECT state, sample_id FROM lab_collect WHERE id=?", A[k][0])[0]      # noqa: E731
ok("J the same slip entered as a walk-in in the DTH OPD book: joined", at("yes") == ("arrived", A["yes"][1]), str(at("yes")))
ok("J a centre's slip, written 06102: joined", at("centre") == ("arrived", A["centre"][1]), str(at("centre")))
for k in A:
    if k not in ("yes", "centre"):
        ok("J %s: left alone" % k, at(k) == ("sent", None), str(at(k)))
ev = q("SELECT COUNT(*) FROM lab_event WHERE kind='pre_entry' AND who='slip'")[0][0]
ok("J one line in the history for each join, and none again", lambda: ev == 2 and (lambda c: (LC.bill_links(c), c.close()))(sqlite3.connect(os.environ["LAB_DB"])) and q("SELECT COUNT(*) FROM lab_event WHERE kind='pre_entry' AND who='slip'")[0][0] == 2, str(ev))

# ---- N: the notes
import lab_report_check as RC                                              # noqa: E402
c0 = sqlite3.connect(os.environ["LAB_DB"])
c0.executescript("CREATE TABLE IF NOT EXISTS lm_code (code TEXT PRIMARY KEY, grp TEXT, sub TEXT, name TEXT, short TEXT, unit TEXT, rate REAL, off INTEGER, kind TEXT, nkey TEXT, asof TEXT);"
                 "CREATE TABLE IF NOT EXISTS lm_pack (pack TEXT NOT NULL, pos INTEGER NOT NULL, member TEXT, PRIMARY KEY (pack, pos));")
c0.execute(RC.SCHEMA)
for i, x in enumerate(NOTES):
    row = {"ID": x["cid"], "gcode": x["code"][:3], "subgroup": x["code"][3:6], "testcode": x["code"][6:], "commentname": x["note"], "commenttype": "", "printyn": "0", "commentdetails": "OLD WORDS %d\nPatient's Value = " % i}
    c0.execute("INSERT INTO lm_master VALUES ('TestComment',?,?)", (i, json.dumps(row)))
for i, code in enumerate(sorted(set(x["code"] for x in NOTES))):
    c0.execute("INSERT OR REPLACE INTO lm_code (code, name, kind, off) VALUES (?,?,'',0)", (code, "TEST " + code))
    for pk in ("G00S02T13", "G00S06T11"):
        c0.execute("INSERT INTO lm_pack VALUES (?,?,?)", (pk, i, code))
now = dict(((n["code"], n["cid"]), n) for n in RC.notes(c0))
def old_words(x):
    """the wording of 24-Dec as saved: this kit's own without the line for the result; the data step knows it by its md5"""
    return "\n".join(ln for ln in x["text"].split("\n") if "=     " not in ln) + "\nOLD"
for x in NOTES:
    c0.execute("INSERT INTO lab_note_fix (code, cid, cname, now_md5, proposed, by_whom, at, ok_by, ok_at, state) VALUES (?,?,?,?,?,'manoj',?,'manoj',?,'approved')",
               (x["code"], x["cid"], x["note"], RC.md5(now[(x["code"], x["cid"])]["text"]), old_words(x) if x["n"] != 11 else "CHANGED BY HAND SINCE", D, D))
c0.commit()
c0.close()
src = os.path.join(TMP, "notes.json")
json.dump([dict(x, was=RC.md5(old_words(x))) for x in NOTES], open(src, "w", encoding="utf-8"))
run = lambda *a: subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.join(KDIR, "apply_s1727.py"), CODE, os.environ["LAB_DB"], src] + list(a), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=dict(os.environ)).stdout.decode("utf-8", "replace")      # noqa: E731
cnt = lambda: q("SELECT state, COUNT(*) FROM lab_note_fix GROUP BY state ORDER BY state")      # noqa: E731
r0 = run()
ok("N the data step without --write says 16 and writes nothing", "NOTES 16 replaced, 0 as wanted already, 1 left alone" in r0 and cnt() == [("approved", 17)], r0[-600:])
r1 = run("--write")
ok("N ... with --write: 16 replaced as proposals, the one changed by hand left alone", "NOTES 16 replaced" in r1 and cnt() == [("approved", 1), ("proposed", 16), ("replaced", 16)], r1[-600:] + str(cnt()))
r2 = run("--write")
ok("N ... again: nothing more", "NOTES 0 replaced, 16 as wanted already" in r2 and cnt() == [("approved", 1), ("proposed", 16), ("replaced", 16)], r2[-300:])
run("--undo", "--write")
ok("N ... and back: the wordings before stand again", cnt() == [("approved", 17), ("dropped", 16)], str(cnt()))
run("--write")
P_ = "/finance/lab/tools/notes"
s, h = get("manoj", P_)
h = h.decode()
ok("N his page: 17 notes, 11 to paste apart from 6 there already, 16 drafts", s == 200 and "To paste into Labmate \u00b7 11" in h and "only to tidy the layout \u00b7 6" in h and "16 of 17 are drafts" in h, str(s))
ok("N ... Notepad and not the page, in the staff's Hindi; the words cannot be picked off the page", "Notepad से ही paste करें, इस पेज से नहीं" in h and "user-select:none" in h)
ok("N ... a note in Labmate without its result line is warned of, HbA1c Comment 3's kind", "रिज़ल्ट लिखने की लाइन नहीं" not in h)
tools = lambda u: [x["id"] for x in json.loads(get(u, "/finance/lab/api/tools")[1] or b"{}").get("tools", [])]      # noqa: E731
ok("N staff eye: the button stands on the home of ranjit and sukhveer, not of sandeep or shivani", lambda: ["notes" in tools(u) for u in ("ranjit", "sukhveer", "sandeep", "shivani")] == [True, True, False, False])
s2, h2 = get("ranjit", P_)
h2 = h2.decode()
ok("N staff eye: ranjit sees all 17, can download only the one OK'd, and has no OK button, sheet or Report fixes", s2 == 200 and h2.count("class='cd nt'") == 17 and h2.count("/file?n=") == 1 and "ntOk(this)" not in h2 and "/sheet" not in h2 and "labmate/report" not in h2, str((s2, h2.count("/file?n="))))
ok("N others are refused: the page, a file, all, the sheet", [get(u, P_ + x)[0] for u in ("sandeep", "shivani") for x in ("", "/file?n=9", "/all", "/sheet")] == [403] * 8)
ok("N a draft's file is refused to the staff, the sheet too", get("ranjit", P_ + "/file?n=9")[0] == 403 and get("ranjit", P_ + "/sheet")[0] == 403)
as_("manoj")
rf = cl.get(P_ + "/file?n=9")
b9 = rf.get_data()
ok("N his file 09: a DRAFT by name, the very words, Windows line ends, plain text", rf.status_code == 200 and "attachment; filename=DRAFT_09_Free-T4_" in rf.headers.get("Content-Disposition", "") and rf.headers.get("Content-Disposition", "").endswith(".txt")
   and b9.isascii() and b9.count(b"\r\n") == b9.count(b"\n") and b9.decode().replace("\r\n", "\n") == BY[9]["text"] + "\n", rf.headers.get("Content-Disposition"))
for n in range(1, 18):
    if n != 11:
        ok("N file %02d is the note's own words" % n, get("manoj", P_ + "/file?n=%d" % n)[1].decode().replace("\r\n", "\n").rstrip("\n") == BY[n]["text"])
ok("N a number that is not there: 404", get("manoj", P_ + "/file?n=99")[0] == 404 and get("manoj", P_ + "/file?n=x")[0] == 404)
names = lambda u: sorted(zipfile.ZipFile(io.BytesIO(get(u, P_ + "/all")[1])).namelist())      # noqa: E731
ok("N all in one zip: his 17 in two folders, ranjit's the one OK'd", lambda: len(names("manoj")) == 17 and sum(x.startswith("1_TO_PASTE/") for x in names("manoj")) == 11 and len(names("ranjit")) == 1 and "DRAFT" not in names("ranjit")[0])
s3, h3 = get("bhawna", P_ + "/sheet")
h3 = h3.decode()
ok("N Dr Bhawna's sheet: every note, each wording once, what to look at, a line to sign", s3 == 200 and all("File %02d:" % n in h3 for n in range(1, 18)) and h3.count("class='b'") == len(set([x["text"] for x in NOTES if x["n"] != 11] + ["CHANGED BY HAND SINCE"])) and "Please look:" in h3 and "Signature" in h3, str((s3, h3.count("class='b'"))))
s4, _j = post("ranjit", RC.DO, {"act": "approve", "code": BY[9]["code"], "cid": BY[9]["cid"], "text": ""})
s5, j5 = post("bhawna", RC.DO, {"act": "approve", "code": BY[9]["code"], "cid": BY[9]["cid"], "text": ""})
ok("N the OK button's own request: refused to ranjit, taken from Dr Bhawna", s4 == 403 and s5 == 200 and j5.get("ok"), str((s4, s5, j5)))
as_("ranjit")
rf = cl.get(P_ + "/file?n=9")
ok("N ... then ranjit downloads 09, no longer a DRAFT, the page says who OK'd", rf.status_code == 200 and "filename=09_Free-T4_" in rf.headers.get("Content-Disposition", "") and "Bhawna" in get("ranjit", P_)[1].decode())
post("bhawna", RC.DO, {"act": "propose", "code": BY[9]["code"], "cid": BY[9]["cid"], "text": BY[9]["text"] + "\nOne more line."})
ok("N a wording changed on Report fixes is in the file at once, and waits again", get("manoj", P_ + "/file?n=9")[1].decode().endswith("One more line.\r\n") and get("ranjit", P_ + "/file?n=9")[0] == 403)
s6, h6 = get("manoj", "/finance/lab/tools/labmate")
h6 = h6.decode()
ok("N the For Labmate page: a button to the notes, no wording to copy", s6 == 200 and "href='%s'" % P_ in h6 and "CHANGED BY HAND SINCE" not in h6, str(s6))
c0 = sqlite3.connect(os.environ["LAB_DB"])
row = {"ID": "327", "gcode": "G01", "subgroup": "S03", "testcode": "T18", "commentname": "Comment 3", "commentdetails": "HbA1c reflects the average blood glucose."}
c0.execute("UPDATE lm_master SET row=? WHERE tbl='TestComment' AND i=1", (json.dumps(row),))
c0.commit()
c0.close()
h7 = get("ranjit", P_)[1].decode()
ok("N HbA1c Comment 3 as Labmate has it now, without the result line: one warning, on its card", h7.count("रिज़ल्ट लिखने की लाइन नहीं") == 1, str(h7.count("रिज़ल्ट लिखने की लाइन नहीं")))
if os.environ.get("W1727_DUMP"):
    for nm, u, p in (("his.html", "manoj", P_), ("staff.html", "ranjit", P_), ("sheet.html", "bhawna", P_ + "/sheet"), ("labmate.html", "manoj", "/finance/lab/tools/labmate")):
        open(os.path.join(os.environ["W1727_DUMP"], nm), "wb").write(get(u, p)[1])
print("ONE %d/%d" % (sum(RES), len(RES)))
shutil.rmtree(TMP, ignore_errors=True)
