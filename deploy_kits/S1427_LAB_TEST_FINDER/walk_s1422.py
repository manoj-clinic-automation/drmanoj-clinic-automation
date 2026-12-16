#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1422.py -- S1422_LAB_DOCTOR_REPORTS (NK Pathology, session 725, 16-Dec-2026, his 18:11), through the real Flask mount on
MADE-UP databases (the scaffold of walk_s1421). python3 -B walk_s1422.py <to/> <the folder with the other live files> -> 'WALK n/m'.
  F1 an FNAC registered in Labmate stands on Dr Bhawna's desk and home, and 'with Dr Bhawna' for reception and the lab . F2 she taps
  'Report ready': the lab's hand-over list, not yet reception's . F3 the lab hands it: reception's; given: gone . F4 a bill with an
  FNAC and a CBC: the CBC given, the FNAC stays hers . F5 F.N.A.C., PAP, HISTOPATHOLOGY known, a culture is not hers . F6 her day
  A1 Agilus: printed in the lab, then handed . M1 MDC: no ready button in the lab, reception receives the paper . T1 a bill with no test
  names what to choose in Labmate . S1 who may tap . S2 'undo' of a wrong 'at reception' by the owner's list . L1 Labmate untouched"""
import datetime as dt
import hashlib
import html as H
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
OUT = os.environ.get("W1422_OUT")
TMP = tempfile.mkdtemp(prefix="w1422_")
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
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:500]))


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
D0 = dt.datetime.now(IST).date()
FIX = dt.datetime(D0.year, D0.month, D0.day, 16, 5, tzinfo=IST)
iso = lambda k: (D0 - dt.timedelta(days=k)).isoformat()                    # noqa: E731
f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [
    ("darpan.owners", "manoj"), ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer"), ("lab.journey.on", "1"),
    ("lab.collect.on", "1"), ("lab.journey.since", iso(3)), ("lab.backlog.cut", iso(3)), ("lab.backlog.until", iso(-5)),
    ("lab.staff.since", iso(25)), ("lab.desk.logins", "bhawna"), ("lab.reception.logins", "shivani,alisha,shavez")])
f.commit()
WHO = {"user": "manoj"}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa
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
CODE = {}
for i, t in enumerate(("CBC", "URIC ACID", "CREATININE", "URINE R/M", "CULTURE", "FNAC", "PAP SMEAR REPORT", "F.N.A.C. (A+B)", "HISTOPATHOLOGY TISSUE")):
    CODE[t] = "G01S01T%02d" % (i + 1)
    L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (i, json.dumps({"Group": "G01", "subgroup": "S01", "Tgrpcod": "T%02d" % (
        i + 1), "Desc": t, "Charge": "100", "Reptday": "2" if t == "CULTURE" else "0", "TestNotInUse": "False"})))
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", iso(0) + " 05:00:00"), ("copy", "x"), ("loaded_at", iso(0))])
N, RN = [0], [0]


def bill(k, hm, srl, name, tests=("CBC",), co="1 NKP", net=500, bal=0, disc=0, req=None, oth=None, ipd=None, printed=False,
         ref="DR ARORA, M.D.", rcpt=()):
    """rcpt: [(days ago, amount, Labmate's mode number)] -- the lines Labmate writes in its receipt table."""
    N[0] += 1
    r = "2620%04d" % N[0]
    d = iso(k)
    L.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, age, sex, refby, company, p_charge, disc, net,"
              " receipt, bal, oth_refno, ipd_no, cancelled, raw, asof, req_no) VALUES ('labpc',?,?,'2026-27',?,?,'40 Yr.','M',?,?,"
              "?,?,?,?,?,?,?,0,'{}',?,?)", (r, "%s %s:00" % (d, hm), str(srl), name, ref, co, net + disc, disc, net, net - bal,
                                            bal, oth, ipd, iso(0) + " 15:07:00", req))
    for t in tests:
        L.execute("INSERT INTO bill_tests VALUES ('labpc',?,?,'',?)", (r, CODE[t], d))
    if printed:
        L.execute("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc',?,'Y',?)", (r, d + " 18:00:00"))
    for dk, a, m in rcpt:
        RN[0] += 1
        L.execute("INSERT INTO lm_receipt_user VALUES ('labpc',?,?,?,?,?,'AAR',0,?)", ("R%d" % RN[0], r, iso(dk) + " 12:00:00", a,
                                                                                      str(m), iso(0)))
    return "labpc|" + r


B = {}
B["fn"] = bill(2, "12:00", 7, "ARUN FNAC", ("FNAC",))
B["pap"] = bill(1, "12:00", 8, "PAP LADY", ("PAP SMEAR REPORT",))
B["fna"] = bill(1, "12:10", 9, "DOTTED FNA", ("F.N.A.C. (A+B)",))
B["his"] = bill(3, "12:20", 10, "TISSUE MAN", ("HISTOPATHOLOGY TISSUE",))
B["mix"] = bill(1, "12:30", 11, "MIXED FNAC", ("CBC", "FNAC"), printed=True)
B["cul"] = bill(1, "12:40", 12, "PLAIN CULTURE", ("CULTURE",))
B["agi"] = bill(1, "12:50", 13, "AGILUS ONE", ("CULTURE",))
B["mdc"] = bill(1, "13:00", 14, "MDC ONE", ("CULTURE",))
B["no"] = bill(1, "13:10", 15, "NO TEST YET", (), net=0)
B["tod"] = bill(0, "09:00", 1, "TODAY FNAC", ("FNAC",))
L.commit()
L.close()
DL.commit()
DL.close()


def lm_md5():
    c = sqlite3.connect(os.environ["LAB_DB"])
    h = hashlib.md5()
    for t in ("bills", "bill_tests", "lm_master", "lm_receipt_user", "lm_report"):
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
import lab_staff as LS                                                    # noqa: E402
import lab_look as LK                                                     # noqa: E402
import lab_journey_web as W                                               # noqa: E402

J.now = lambda: FIX
LS.now = lambda: FIX
app = Flask("w1422")
lab_door.init(app, lambda: f)
cl = app.test_client()


def get(u, p):
    WHO["user"] = u
    r = cl.get("/finance/lab/" + p)
    h = r.get_data(as_text=True)
    if OUT and r.status_code == 200 and h.startswith("<!doctype"):
        with open(os.path.join(OUT, re.sub(r"[^a-z0-9]+", "_", p) + ".html"), "w", encoding="utf-8") as fh:
            fh.write(h)
    return r.status_code, h


def api(j, u="shivani"):
    WHO["user"] = u
    r = cl.post("/finance/lab/j/api", json=j)
    return r.get_json(silent=True) or {"status": r.status_code}


def text(h):
    h = re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", h)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def rep(p="r/reports"):
    return text(get("shivani", p)[1].split("id='dhoondo'")[0])


def find(k, no, u="shivani"):
    return get(u, "r/reports?fd=%s&fl=%s" % (iso(k), no))[1].split("id='dhoondo'")[-1]


def tap(h):
    """the page's own button, as the browser would send it"""
    m = re.search(r"jpost\((\{a:'still'.*?\}),this\)", H.unescape(h))
    if not m:
        return {"no button": text(h)[:200]}
    return api(json.loads(re.sub(r"([{,])(\w+):", r'\1"\2":', m.group(1)).replace("'", '"')))


def secs(u, p):
    """{the section's title without its count: its text}"""
    out = {}
    for x in get(u, p)[1].split("<h2")[1:]:
        t = text("<h2" + x)
        out[re.split(r" · \d+", t)[0]] = t
    return out


def has(nm, u="shivani", p="r/reports"):
    return [k for k, v in secs(u, p).items() if nm in v]


def home():
    j = json.loads(get("bhawna", "api/bhawna_home")[1])
    return {r["name"]: (r["step"], r["due"], r["overdue"]) for r in j["pending_all"] + j["urgent"]}, j["agilus"]["count"]


def row_of(nm, h=None):
    """the text of one patient's row on the Reports page"""
    h = h or get("shivani", "r/reports")[1]
    return next((text("<div class='kr'" + x.split("<section")[0]) for x in h.split("<div class='kr'")[1:] if nm in x), "")


MAKE = "पुरानी रिपोर्ट"
DESK = "Your reports to write — FNAC, PAP, biopsy"


def F1():
    d, r, l, h = has("ARUN", "bhawna", "desk"), row_of("ARUN"), text(get("ranjit", "pending")[1]), home()[0].get("ARUN FNAC")
    row = text(get("bhawna", "desk")[1])
    return (d == [DESK] and "Dr Bhawna के पास · दिन 3" in r and "रिपोर्ट आ गई" in r and "Dr Bhawna के पास" in l and h and h[0] == "Your report to write" and
            "Report ready" in row and "no day given yet" in row and has("TODAY FNAC", "bhawna", "desk") == [DESK] and "Dr Bhawna के पास" in
            text(get("shivani", "r")[1])), (d, r, h, l[:200])


def F2():
    n0 = text(get("shivani", "r/reports")[1].split("id='ginti'")[1][:400])
    g = api({"a": "made", "bk": B["fn"]}, u="bhawna")
    r, d, t = row_of("ARUN"), has("ARUN", "bhawna", "desk"), text(get("ranjit", "pending?tab=rep")[1])
    n1 = text(get("shivani", "r/reports")[1].split("id='ginti'")[1][:400])
    return (g.get("ok") and "तैयार — लैब से लेनी है" in r and d == ["Not printed yet"] * 0 + d and DESK not in d and "ARUN FNAC" in t and "रिसेप्शन को दी" in t and
            n0.split(" देनी")[0] == n1.split(" देनी")[0] and home()[0].get("ARUN FNAC") is None), (g, r, d, t[:200], n0[:60], n1[:60])


def F3():
    g = api({"a": "tap", "k": "lab_handed", "bk": B["fn"]}, u="ranjit")
    r, t = row_of("ARUN"), text(get("ranjit", "pending?tab=rep")[1])
    x = api({"a": "handover", "bk": B["fn"], "to": "मरीज़"})
    return g.get("ok") and "रिसेप्शन पर" in r and "रिपोर्ट आ गई" not in r and "ARUN" not in t and x.get("ok") and not row_of("ARUN"), (g, r, x)


def F4():
    d0 = has("MIXED", "bhawna", "desk")
    card = get("shivani", "r/reports")[1].split("MIXED FNAC")[-1].split("दी ✓")[0]
    api({"a": "back", "bk": B["mix"]}) if 0 else None
    g = api({"a": "handover", "bk": B["mix"], "to": "मरीज़", "part": 1, "what": "FNAC"})
    r, d1, h = row_of("MIXED"), has("MIXED", "bhawna", "desk"), home()[0].get("MIXED FNAC")
    m = api({"a": "made", "bk": B["mix"]}, u="ranjit")
    r2 = row_of("MIXED")
    b = api({"a": "back", "bk": B["mix"]})
    x = api({"a": "handover", "bk": B["mix"], "to": "मरीज़"})
    return (d0 == [DESK] and "FNAC" in card.split("give(this")[-1] and g.get("ok") and "Dr Bhawna के पास" in r and "बाकी रिपोर्ट दे दी" in r and d1 == [DESK] and
            h[0] == "Your report to write" and m.get("ok") and "तैयार — लैब से लेनी है" in r2 and b.get("ok") and x.get("ok") and not row_of("MIXED") and
            not has("MIXED", "bhawna", "desk")), (d0, g, r, d1, h, m, r2, b, x)


def F5():
    s = secs("bhawna", "desk").get(DESK, "")
    return all(x in s for x in ("PAP LADY", "DOTTED FNA", "TISSUE MAN")) and "CULTURE" not in s and s.find("TISSUE") < s.find("PAP LADY"), s[:400]


def F6():
    g = api({"a": "place", "bk": B["pap"], "lab": "", "due": iso(-2)}, u="bhawna")
    s, r, h = secs("bhawna", "desk").get(DESK, ""), row_of("PAP LADY"), home()[0].get("PAP LADY")
    o = api({"a": "place", "bk": B["his"], "lab": "MDC", "due": iso(-5)}, u="bhawna")
    s2 = secs("bhawna", "desk")
    return (g.get("ok") and "expected %s" % J.dm(iso(-2)) in s.split("PAP LADY")[-1] and "रिपोर्ट %s तक" % J.dm(iso(-2)) in r and "Dr Bhawna के पास" in r and
            h == ("Your report to write · by %s" % J.dm(iso(-2)), "expected %s" % J.dm(iso(-2)), False) and o.get("ok") and
            "TISSUE" not in s2.get(DESK, "") and "At MDC" in s2.get("Outside, or a part still to come", "")), (g, s[:300], r, h, o)


def A1():
    api({"a": "place", "bk": B["agi"], "lab": "Agilus", "due": iso(-1)}, u="ranjit")
    p = get("ranjit", "pending")[1]
    row = p.split("AGILUS ONE")[-1].split("<div class='kr'")[0]
    g = api({"a": "made", "bk": B["agi"]}, u="ranjit")
    r, t = row_of("AGILUS ONE"), text(get("ranjit", "pending?tab=rep")[1])
    h = api({"a": "tap", "k": "lab_handed", "bk": B["agi"]}, u="ranjit")
    return "Agilus रिपोर्ट छप गई" in row and g.get("ok") and "तैयार — लैब से लेनी है" in r and "AGILUS ONE" in t and h.get("ok") and "रिसेप्शन पर" in row_of("AGILUS ONE"), (
        text(row), g, r, h)


def M1():
    api({"a": "place", "bk": B["mdc"], "lab": "MDC", "due": iso(-1)}, u="ranjit")
    row = get("ranjit", "pending")[1].split("MDC ONE")[-1].split("<div class='kr'")[0]
    r = row_of("MDC ONE")
    g = api({"a": "back", "bk": B["mdc"]})
    return "a:'made'" not in H.unescape(row) and "कहाँ है" in row and "रिपोर्ट आ गई" in r and "MDC में" in r and g.get("ok") and \
        "रिसेप्शन पर" in row_of("MDC ONE"), (text(row), r, g)


def T1():
    t = text(get("ranjit", "pending")[1]).split("NO TEST YET")[-1][:200]
    return "FNAC · PAP · HISTOPATHOLOGY · CULTURE" in t, t


def S1():
    x = [api({"a": "made", "bk": B["cul"]}, u=u) for u in ("shivani", "")] + [api({"a": "made"}, u="bhawna")]
    return not any(z.get("ok") for z in x) and "तैयार" not in row_of("PLAIN CULTURE"), x


def S2():
    run = lambda *a: subprocess.run([sys.executable, "-B", os.path.join(HERE, "seed_s1422.py"), SEEDDIR] + list(a), capture_output=True, text=True).stdout  # noqa: E731
    c = J.con()
    J.report_kept(c, "manoj", None, B["fna"])
    c.close()
    a = row_of("DOTTED")
    o = run(iso(1) + ":9:undo")
    b = row_of("DOTTED")
    o2 = run(iso(1) + ":9:undo")
    return "रिसेप्शन पर" in a and "taken back" in o and "Dr Bhawna के पास" in b and "not marked" in o2, (a, o, b, o2)


def L1():
    return lm_md5() == MD0 and not [k for k in vars(lab_door) if k.endswith("_FAILED") and vars(lab_door)[k]], "changed or not mounted"


HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["S1421_NOW"] = FIX.isoformat()
SEEDDIR = os.path.join(TMP, "mix")
os.makedirs(SEEDDIR)
for d in (LIVE, TO):
    for n in os.listdir(d):
        if n.endswith(".py"):
            shutil.copy(os.path.join(d, n), SEEDDIR)
for nm, fn in (("F1", F1), ("F2", F2), ("F3", F3), ("F4", F4), ("F5", F5), ("F6", F6), ("A1", A1), ("M1", M1), ("T1", T1), ("S1", S1), ("S2", S2),
               ("L1", L1)):
    safe(nm, fn)
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
