#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1427.py -- S1427_LAB_TEST_FINDER (NK Pathology, session 728, 16-Dec-2026), through the real Flask mount on MADE-UP databases.
python3 -B walk_s1427.py <to/ folder> <the folder with the other live lab files> -> 'WALK n/m'.
  B1 Dr Bhawna's home: an outside test nobody marked as sent is still waiting .
  F1 the search page: every test, its number, sample, days, price, who may open it . F2 the line to it on the four pages, the way back
  F3 the names: a creatinine is no culture . J1 Anti CCP is ours, 1.5 hours . J2 a culture says MDC, ANA Agilus, each with its day . J3 the
  form opens on that lab, Charak in it; two labs: on none . J4 the desk's words . J7 'in our lab', said by a person, stands above the list . J5 a time he agreed stands above the list's . J6 the
  list failing: the journey as before . R1 the card's price in the row, left to decide, not under 'Labmate's rate is right' . R2 the
  outsource list's price, named so . R3 the Estimate's rate stays until he decides; then Estimate and search follow . L1 Labmate untouched"""
import datetime as dt
import hashlib
import html as H
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import time

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
OUT = os.environ.get("W1427_OUT")
TMP = tempfile.mkdtemp(prefix="w1427_")
BEAT = os.path.join(TMP, "beat.json")
os.makedirs(os.path.join(TMP, "dth"))
os.environ.update(LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"), LAB_KEYS=os.path.join(TMP, "none"),
                  FIN_DB=os.path.join(TMP, "finance.db"), LAB_MASTERS_SRC=os.path.join(TMP, "m.json"),
                  LAB_PUSH_STUB=os.path.join(TMP, "p.jsonl"), LAB_BEAT=BEAT, LAB_STAFF_FRESH="0", LAB_CRIT_EVERY="0")
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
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
FIX = dt.datetime(D0.year, D0.month, D0.day, 16, 5, tzinfo=IST)
iso = lambda k: (D0 - dt.timedelta(days=k)).isoformat()                    # noqa: E731
f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [
    ("darpan.owners", "manoj"), ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer"), ("lab.journey.on", "1"),
    ("lab.collect.on", "1"), ("lab.journey.since", iso(3)), ("lab.backlog.cut", iso(3)), ("lab.backlog.until", iso(-5)),
    ("lab.staff.since", iso(25)), ("lab.desk.logins", "bhawna"), ("lab.masters.logins", "bhawna"), ("lab.reception.logins", "shivani,alisha,shavez")])
f.commit()
WHO = {"user": "manoj"}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa
with open(os.environ["LAB_MASTERS_SRC"], "w", encoding="utf-8") as fh:      # the sheet as it stood: Anti CCP at SRL
    json.dump({"sources": {"card": {"rows": [{"key": "t3t4tsh", "name": "T3T4TSH", "labmate_code": "", "rate": 750.0},
                                             {"key": "phosphorous", "name": "Phosphorous", "labmate_code": "49", "rate": 300.0}]}, "website": {"rows": []}, "package_master": {"rows": []},
                           "tat": {"rows": [{"by": "SRL", "key": "ccp antibodies", "name": "CCP ANTIBODIES", "time": "4 days"},
                                            {"by": "SRL", "key": "urine c s", "name": "URINE CULTURE AND SENSITIVITY REPORT", "time": "3 days"}]}}}, fh)
with open(os.path.join(LIVE, "lab_reader.py"), encoding="utf-8") as fh:
    SCHEMA = re.search(r'SCHEMA = """(.*?)"""', fh.read(), re.S).group(1)
L = sqlite3.connect(os.environ["LAB_DB"])
DL = sqlite3.connect(os.path.join(TMP, "dth", "lab.db"))
for x in (L, DL):
    x.executescript(SCHEMA)
    have = [r[1] for r in x.execute("PRAGMA table_info(bills)")]
    for col in ("req_no", "clinic_id"):
        if col not in have:
            x.execute("ALTER TABLE bills ADD COLUMN %s TEXT" % col)
    x.executescript("CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));"
                    "CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT);")
T = (("CBC", "G01S01T01", "300", "1"), ("CCP ANTIBODIES", "G02S02T31", "2150", ""), ("URINE CULTURE AND SENSITIVITY REPORT", "G09S01T01", "600", ""),
     ("ANTINUCLEAR ANTIBODIES (IFA)", "G08S01T34", "850", ""), ("THYROID PROFILE", "G06S02T10", "500", ""), ("VIT B12", "G07S01T01", "1100", ""),
     ("SERUM PHOSPHORUS", "G02S01T35", "350", "49"), ("URINE CREATININE", "G03S05T25", "200", ""), ("SERUM LIPASE", "G02S02T23", "550", ""),
     ("ESR (WGN)", "G01S01T12", "200", ""), ("CYTOLOGY ROLL", "G02S03T77", "90", ""))
CODE = dict((a, b) for a, b, _c, _d in T)
for i, (nm, cd, ch, bk) in enumerate(T):
    L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (i, json.dumps({"Group": cd[:3], "subgroup": cd[3:6], "Tgrpcod": cd[6:], "Desc": nm,
                                                                           "Charge": ch, "Reptday": "0", "booked_code": bk, "TestNotInUse": "False"})))
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", iso(0) + " 05:00:00"), ("copy", "x"), ("loaded_at", iso(0))])
N, B = [0], {}


def bill(key, k, hm, srl, name, tests, printed=False):
    N[0] += 1
    r, d = "2620%04d" % N[0], iso(k)
    L.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, age, sex, refby, company, p_charge, disc, net, receipt, bal, cancelled,"
              " raw, asof) VALUES ('labpc',?,?,'2026-27',?,?,'40 Yr.','M','DR ARORA, M.D.','1 NKP',500,0,500,500,0,0,'{}',?)",
              (r, "%s %s:00" % (d, hm), str(srl), name, iso(0) + " 15:07:00"))
    for t in tests:
        L.execute("INSERT INTO bill_tests VALUES ('labpc',?,?,'',?)", (r, CODE[t], d))
    if printed:
        L.execute("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc',?,'Y',?)", (r, d + " 18:00:00"))
    B[key] = "labpc|" + r


CUL, ANA, CCP = "URINE CULTURE AND SENSITIVITY REPORT", "ANTINUCLEAR ANTIBODIES (IFA)", "CCP ANTIBODIES"
bill("ccp", 0, "15:30", 1, "JOINT PAIN", (CCP,))
bill("cul", 0, "14:00", 2, "ONLY CULTURE", (CUL,))
bill("ana", 0, "14:05", 3, "ONLY ANA", (ANA,))
bill("two", 0, "14:10", 4, "BOTH OUT", (ANA, CUL))
bill("mix", 0, "14:15", 5, "CULTURE AND CBC", ("CBC", CUL))
for n, t in enumerate(("THYROID PROFILE", "VIT B12", "SERUM PHOSPHORUS", "URINE CREATININE", "SERUM LIPASE", "ESR (WGN)", "CYTOLOGY ROLL")):
    bill("o%d" % n, 20, "12:0%d" % n, 20 + n, "OLD BILL", (t,), True)
L.commit()
L.close()
DL.commit()
DL.close()


def lm_md5():
    c = sqlite3.connect(os.environ["LAB_DB"])
    h = hashlib.md5()
    for t in ("bills", "bill_tests", "lm_master", "lm_report"):
        for r in c.execute("SELECT * FROM %s ORDER BY 1, 2" % t):
            h.update(repr(r).encode())
    c.close()
    return h.hexdigest()


with open(BEAT, "w", encoding="utf-8") as fh:
    json.dump({"received_ts": int(time.time()) - 60}, fh)
MD0 = lm_md5()
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_journey_web as W                                               # noqa: E402
import lab_masters_page as P                                              # noqa: E402
import lab_staff as LS                                                    # noqa: E402

J.now = lambda: FIX
LS.now = lambda: FIX
app = Flask("w1427")
lab_door.init(app, lambda: f)
cl = app.test_client()


def get(u, p):
    WHO["user"] = u
    r = cl.get("/finance/lab/" + p)
    h = r.get_data(as_text=True)
    if OUT and r.status_code == 200 and h.startswith("<!doctype"):
        with open(os.path.join(OUT, u + "_" + re.sub(r"[^a-z0-9]+", "_", p) + ".html"), "w", encoding="utf-8") as fh:
            fh.write(h)
    return r.status_code, h


def text(h):
    h = re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", h)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def it(k):
    c = J.con()
    try:
        return J.item_of(c, None, B[k])
    finally:
        c.close()


def card(nm, u="shivani", p="test?old=1"):
    """one test of the search page, as text"""
    h = get(u, p)[1]
    return next((text("<div" + x) for x in h.split("<div class='fr'")[1:] if "<b>%s</b>" % H.escape(nm) in x), "")


def line(nm, u="ranjit", p="pending"):
    h = get(u, p)[1]
    return next((H.unescape("<div class='kr'" + x.split("<section")[0]) for x in h.split("<div class='kr'")[1:] if nm in x), "")


def F1():
    st = dict((u, get(u, "test")[0]) for u in ("shivani", "alisha", "ranjit", "sukhveer", "vikky", "bhawna", "manoj", "darpan", ""))
    h = get("shivani", "test?old=1")[1]
    a, cu, cc, hp, dm = card("ANA IFA"), card("Urine culture"), card("Anti CCP"), card("HPLC (Hb variant)"), card("Dual marker")
    ks = re.findall(r"class='fr' data-k='([^']*)'", h)
    return [st[u] for u in ("shivani", "alisha", "ranjit", "sukhveer", "vikky", "bhawna", "manoj")] == [200] * 7 and st["darpan"] == 403 and st[""] == 403 and \
        len(ks) == 66 and "यह नंबर लिखें 1100" in a and "4 दिन · ₹1,450" in a and "फ्रिज में" in a and "MDC या Charak" in cu and "₹800" in cu and \
        "हमारी lab में" in cc and "1.5 घंटे" in cc and "₹2,200" in cc and "3834" in hp and "History ज़रूरी" in hp and "1268D" in dm and \
        "3540" in card("PSA") and any("3540" in k for k in ks) and not re.search(r"[\s.,()/]", "".join(ks)), (st, len(ks), a, cu, cc, hp)


def F2():
    out = []
    for u, p, b in (("shivani", "r", "r"), ("shivani", "r/estimate", "e"), ("ranjit", "pending", "l"), ("alisha", "c", "c"), ("manoj", "c?as=alisha", "c")):
        h = get(u, p)[1]
        i, j = h.find("class='tabs'"), h.find("/finance/lab/test?b=" + b)
        out.append(0 < i < j and h.count("/finance/lab/test?") == 1 and ".fgo{" in h)
    bk = [re.search(r"class='back' href='([^']*)'", get("shivani", "test" + q)[1]) for q in ("?b=r", "?b=c&as=alisha", "?b=c&as='x", "?b=zz", "")]
    bk = [m and H.unescape(m.group(1)) for m in bk]
    return all(out) and bk == ["/finance/lab/r", "/finance/lab/c?as=alisha", "/finance/lab/c", None, None] and \
        "/finance/lab/test?" not in get("shivani", "r/reports")[1], (out, bk)


def F3():
    import lab_finder as F
    bad = [n for n in ("URINE CREATININE", "URINE COLOUR", "BLOOD CROSS MATCHING", "SPUTUM CYTOLOGY", "ALBUMIN CREATNINE RATIO", "ANTI HCV", "PROSTATIC FRACTION",
                       "TROPONIN-I TEST", "THYROID PROFILE", "SEMEN ANALYSIS REPORT", "BLOOD GROUP (ABO)", "T.L.C", "SERUM CALCIUM", "") if F.row_of(n)]
    good = [(F.row_of(n) or {}).get("n") for n in ("SYNOVIAL FLUID  CULTURE AND SENSITIVITY", "BLOOD CULTURE", "HLA - B - 27 PCR", "PROSTATIC SPECIFIC ANTIGEN",
                                                   "MONTOUX TEST (C)", "SERUM F.S.H", "SERUM L.H")]
    return not bad and good == ["Culture", "Blood culture", "HLA B27 (PCR)", "PSA", "Mantoux", "FSH", "LH"] and \
        not [r["n"] for r in F.ROWS if r["w"] == "Agilus" and not r["c"]], (bad, good)


def J1():
    d = it("ccp")
    return not d["sent_out"] and d["hours"] == 1.5 and d["due"].strftime("%H:%M") == "17:00" and "Agilus" not in text(line("JOINT PAIN")).split("कहाँ है")[0], (
        d["sent_out"], d["hours"], d["due"], text(line("JOINT PAIN")))


def J2():
    cu, an = it("cul"), it("ana")
    a, b = text(line("ONLY CULTURE")), text(line("ONLY ANA"))
    return cu["sent_out"] and cu["hours"] == 72 and an["sent_out"] and an["hours"] == 96 and "MDC · दिन 1" in a and "Agilus · दिन" not in a and "Agilus · दिन 1" in b and \
        J.away_labs(it("two")) == "Agilus, MDC", (cu["hours"], an["hours"], a, b)


def sel(nm):
    h = line(nm)
    o = re.findall(r"<option value='([^']*)'( selected)?>", h)
    d = re.search(r"type='date' id='[^']*' aria-label='[^']*' value='([^']*)'", h)
    return [v for v, _s in o], next((v for v, s in o if s), None), d and d.group(1)


def J3():
    a, b, two, mix = sel("ONLY CULTURE"), sel("ONLY ANA"), sel("BOTH OUT"), sel("CULTURE AND CBC")
    WHO["user"] = "ranjit"
    r = cl.post("/finance/lab/j/api", json={"a": "place", "bk": B["cul"], "lab": "Charak", "due": iso(-3)}).get_json()
    d = it("cul")
    t = sel("ONLY CULTURE")
    return a[0] == ["", "MDC", "Agilus", "Charak", "दूसरी लैब"] and (a[1], a[2]) == ("MDC", iso(-3)) and (b[1], b[2]) == ("Agilus", iso(-4)) and two[1] == "" and mix[1] == "MDC" and \
        r.get("ok") and d["proc"]["lab"] == "Charak" and t[1] == "Charak" and "Charak में" in text(line("ONLY CULTURE")), (a, b, two, mix, r, t)


def J4():
    h = text(get("bhawna", "desk")[1])
    return "goes to Agilus" in h and "goes to Agilus, MDC" in h and "goes to MDC" in h and "sent to Agilus" not in h, h[:1500]


def J7():
    WHO["user"] = "ranjit"
    a = text(line("CULTURE AND CBC"))
    r = cl.post("/finance/lab/j/api", json={"a": "place", "bk": B["mix"], "lab": "", "due": iso(-2), "tests": [CODE[CUL]]}).get_json()
    b, rec, d = text(line("CULTURE AND CBC")), text(line("CULTURE AND CBC", "shivani", "r/reports")), text(line("CULTURE AND CBC", "bhawna", "desk"))
    h = lambda x: x.split("कहाँ है")[0]                                    # noqa: E731
    return "MDC · दिन 1" in h(a) and r.get("ok") and "लैब में · दिन 1" in h(b) and "MDC" not in h(b) and "Agilus" not in h(b) and "लैब में · दिन 1" in h(rec) and \
        "MDC" not in h(rec) and "goes to" not in d.split("Expected day")[0] and sel("CULTURE AND CBC")[1] == "" and W.desk_kind(it("mix")) != "out", (h(a), r, h(b), h(rec), d[:300])


def B1():
    j = json.loads(get("bhawna", "api/bhawna_home")[1])
    r = dict((x["name"], x["step"]) for x in j["pending_all"])
    WHO["user"] = "ranjit"
    cl.post("/finance/lab/j/api", json={"a": "place", "bk": B["ana"], "lab": "Agilus", "due": iso(-4)})
    j2 = json.loads(get("bhawna", "api/bhawna_home")[1])
    r2 = dict((x["name"], x["step"]) for x in j2["pending_all"])
    return r.get("ONLY ANA") == "Goes to Agilus · not marked sent" and r.get("CULTURE AND CBC") == "Goes to MDC · not marked sent" and j["agilus"]["n"] == 0 and \
        j2["agilus"]["n"] == 1 and r2.get("ONLY ANA", "").startswith("At Agilus"), (r, r2, j["agilus"], j2["agilus"])


def ans(kind, key, field, value):
    c = P.con_rw()
    c.execute("INSERT INTO lab_answer (kind, key, field, value, who, at, via) VALUES (?,?,?,?,'manoj',?,'masters')", (kind, key, field, value, iso(0)))
    c.commit()
    c.close()


def J5():
    ans("m_tat", "ccp antibodies", "time", "5 hours")
    return it("ccp")["hours"] == 5, it("ccp")["hours"]


def J6():
    import lab_finder as F
    keep, J._FND["names"] = F.row_of, None
    F.row_of = None
    try:
        d, e = it("ana"), it("cul")
        ok = not d["sent_out"] and e["sent_out"] and get("ranjit", "pending")[0] == 200 and get("shivani", "r/reports")[0] == 200
    finally:
        F.row_of, J._FND["names"] = keep, None
    return ok and it("ana")["sent_out"], (d["sent_out"], e["sent_out"])


def m5():
    c = P.con_ro()
    try:
        return P.model5(c)
    finally:
        c.close()


def row(m, nm):
    return next(r for r in m["rows"] if r["lm_name"] == nm)


def mrow(nm, show="left"):
    h = get("manoj", "masters?tab=rates&show=" + show)[1]
    return next((text("<tr" + x.split("</tr>")[0]) for x in h.split("<tr")[1:] if nm in x.split("</tr>")[0]), "")


def R1():
    m = m5()
    t, b12, es = row(m, "THYROID PROFILE"), row(m, "VIT B12"), row(m, "ESR (WGN)")
    v = [r["lm_name"] for r in m["b3"]]
    h = mrow("THYROID PROFILE")
    return t["card"] == 750 and t["differ"] and t["state"] == "waiting" and b12["state"] == "same" and es["state"] == "waiting" and "THYROID PROFILE" not in v and \
        "VIT B12" not in v and "ESR (WGN)" in v and "₹500 ₹750" in h and "Card 750" in h and mrow("VIT B12") == "" and \
        m["tiles"]["left"] == sum(r["state"] == "waiting" for r in m["rows"] + m["profs"]) and row(m, "SERUM PHOSPHORUS")["card"] == 300, (t["card"], v, h, b12["state"], mrow("VIT B12"), m["tiles"], es["state"])


def R2():
    m, h = m5(), mrow("ANTINUCLEAR")
    return "₹850 ₹1,450 Outsource list" in h and "List 1,450" in h and "Card 1,450" not in h and ANA not in [r["lm_name"] for r in m["b2"]] and \
        "THYROID PROFILE" in [r["lm_name"] for r in m["b2"]], (h, [r["lm_name"] for r in m["b2"]])


def est(nm):
    c = P.con_ro()
    try:
        return [(e["rate"], e["how"]) for e in P.estimate_rates(c) if e["name"] == nm]
    finally:
        c.close()


def R3():
    a = est("THYROID PROFILE")
    s0 = card("Thyroid profile (T3 T4 TSH)")
    WHO["user"] = "manoj"
    n = len(m5()["b3"])
    k = cl.post("/finance/lab/masters/api", json={"a": "bulk", "rule": "b3", "n": n}).get_json()
    b = est("THYROID PROFILE")
    r = cl.post("/finance/lab/masters/api", json={"a": "rate", "key": "lm:G06S02T10", "src": "lm"}).get_json()
    c_, s1 = est("THYROID PROFILE"), card("Thyroid profile (T3 T4 TSH)")
    WHO["user"] = "manoj"
    r2 = cl.post("/finance/lab/masters/api", json={"a": "rate", "key": "lm:G08S01T34", "src": "card"}).get_json()
    return a == [(500.0, "Labmate's, until decided")] and "₹750" in s0 and k.get("ok") and b == a and r.get("ok") and c_ == [(500.0, "decided")] and \
        "₹500" in s1 and "₹750" not in s1 and r2.get("ok") and est(ANA) == [(1450.0, "decided")], (a, s0, k, b, r, c_, s1, r2, est(ANA))


def L1():
    return lm_md5() == MD0 and not [k for k in vars(lab_door) if k.endswith("_FAILED") and vars(lab_door)[k]], "changed or not mounted"


for nm, fn in (("F1", F1), ("F2", F2), ("F3", F3), ("J1", J1), ("J2", J2), ("J4", J4), ("J3", J3), ("B1", B1), ("J7", J7), ("J5", J5), ("J6", J6), ("R1", R1), ("R2", R2), ("R3", R3), ("L1", L1)):
    safe(nm, fn)
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
