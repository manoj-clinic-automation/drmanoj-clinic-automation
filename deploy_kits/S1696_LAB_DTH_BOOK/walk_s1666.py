#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1666.py <to> <live> -- S1666_LAB_MISSED_ENTRY_TAP (NK Pathology, session 790, 26-Dec-2026). Made-up data only (no patient of the
lab): a lab.db in Labmate's own shape (lab_reader.py's SCHEMA from <live>), the real lab pages mounted by the real lab_door.py from <to> then
<live>, every Save through the real route. The live shape of 25-Dec: yesterday's Lab Nos. 1 (DTH OPD slip), 2 (DTH IPD with Sandeep's open
entry), 3 (DTH IPD, no entry) never entered; + a Lab counter bill with cash, + one entered (not missed), + a TEST patient (never on the list).
M01-M24. Prints 'WALK n/m'. Run with <to> = the live files: the control (red)."""
import datetime as dt
import hashlib
import html as H
import json
import os
import re
import sqlite3
import sys
import tempfile
from urllib.parse import parse_qs, urlparse

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
TMP = tempfile.mkdtemp(prefix="w1666_")
os.makedirs(os.path.join(TMP, "dth"))
os.makedirs(os.path.join(TMP, "_off"))
ENV = dict(CONSOLE_ATT_DIR=TMP, S1321_OFF=os.path.join(TMP, "no1321"), LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"),
           LAB_DTH_DB=os.path.join(TMP, "dth", "lab.db"), LAB_KEYS=os.path.join(TMP, "none"), FIN_DB=os.path.join(TMP, "finance.db"),
           LAB_PUSH_STUB=os.path.join(TMP, "p.jsonl"), LAB_BEAT=os.path.join(TMP, "beat.json"), TILE_GRANTS_FILE=os.path.join(TMP, "grants.json"),
           LAB_STAFF_FRESH="0", LAB_CRIT_EVERY="0", LAB_RPY=sys.executable)
os.environ.update(ENV)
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
FIX = dt.datetime(D0.year, D0.month, D0.day, 14, 30, tzinfo=IST)
iso = lambda k: (D0 - dt.timedelta(days=k)).isoformat()                    # noqa: E731
fy = lambda d: "%d-%02d" % ((int(d[:4]), int(d[2:4]) + 1) if int(d[5:7]) >= 4 else (int(d[:4]) - 1, int(d[2:4])))      # noqa: E731
Y = iso(1)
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
L = sqlite3.connect(os.environ["LAB_DB"])
DL = sqlite3.connect(os.environ["LAB_DTH_DB"])
for x in (L, DL):
    x.executescript(SCHEMA)
    have = [r[1] for r in x.execute("PRAGMA table_info(bills)")]
    for col in ("req_no", "clinic_id"):
        if col not in have:
            x.execute("ALTER TABLE bills ADD COLUMN %s TEXT" % col)
    x.executescript("CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));"
                    "CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT);")
CBC = "G00S01T09"
L.execute("INSERT INTO lm_master VALUES ('TEST', 0, ?)", (json.dumps({"Group": "G00", "subgroup": "S01", "Tgrpcod": "T09",
                                                                       "Desc": "COMPLETE HAEMOGRAM", "Charge": "300", "Reptday": "0"}),))
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", iso(0) + " 05:00:00"), ("copy", "x"), ("loaded_at", iso(0))])
L.commit()
N = [0]


def bill(day, hm, srl, name, co, net=0, ipd=None, req=None, refby="DR X"):
    N[0] += 1
    r = "1666%04d" % N[0]
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, age, sex, refby, company, p_charge, disc, net, receipt, bal, oth_refno,"
              " ipd_no, cancelled, raw, asof, req_no) VALUES ('labpc',?,?,?,?,?,'40 Yr.','M',?,?,?,0,?,?,0,?,?,0,'{}',?,?)",
              (r, "%s %s:00" % (day, hm), fy(day), str(srl), name, refby, co, net, net, net, ("IPD-%s" % ipd) if ipd else None, ipd,
               iso(0) + " 14:07:00", req))
    c.execute("INSERT INTO bill_tests VALUES ('labpc',?,?,'',?)", (r, CBC, day))
    c.commit()
    c.close()
    return "labpc|" + r


def q(sql, *a):
    c = sqlite3.connect(os.environ["LAB_DB"])
    try:
        return c.execute(sql, a).fetchall()
    finally:
        c.close()


def lm_md5():
    return hashlib.md5("".join(repr(q("SELECT * FROM %s ORDER BY 1, 2, 3" % t)) for t in ("bills", "bill_tests", "lm_results", "lm_master"))
                       .encode()).hexdigest()


B = {}
B[1] = bill(Y, "12:14", 1, "MADE UP JITU", "DTH OPD", 450, None, "7786")
B[2] = bill(Y, "12:15", 2, "MADE UP JEFF", "DTH", 0, "6252")
B[3] = bill(Y, "12:15", 3, "MADE UP POORAN <b>x</b>", "DTH", 0, "4372")
B[4] = bill(Y, "13:08", 4, "MADE UP AMAR", "NK", 700, None, "8405")
B[5] = bill(Y, "13:30", 5, "MADE UP ENTERED", "NK", 300, None, "8406")
B[6] = bill(Y, "13:40", 6, "TEST PATIENT", "NK", 0, None, None, "DR TEST")
B[7] = bill(Y, "14:00", 7, "MADE UP AYU", "DTH AYUSHMAN", 0, "6187")
with open(os.environ["LAB_BEAT"], "w", encoding="utf-8") as fh:
    json.dump({"received_ts": 0}, fh)
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_staff as LS                                                    # noqa: E402

J.now = lambda: FIX
LS.now = lambda: FIX
app = Flask("w1666")
lab_door.init(app, lambda: f)
cl = app.test_client()
LM0 = lm_md5()


def raw(u, p, method="get", **kw):
    WHO["user"] = u
    r = getattr(cl, method)(p, **kw)
    return r.status_code, r.get_data(as_text=True)


def save(u, **j):
    WHO["user"] = u
    j.setdefault("a", "save")
    r = cl.post("/finance/lab/j/api", json=j)
    return r.status_code, (r.get_json(silent=True) or {})


def text(h):
    h = re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", h)
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


# Lab No. 5 entered at reception yesterday (not missed); Sandeep's open entry for IPD 6252 (DTH, sent)
raw("shivani", "/finance/lab/r")                                          # the pages make their own tables
raw("sandeep", "/finance/lab/dth")
c0 = J.con()
J.save_sample(c0, "shivani", Y, "lab", "5", slip="8406", cash=300)
c0.close()
lc = sqlite3.connect(os.environ["LAB_DB"])
lc.execute("INSERT INTO lab_collect (kind, staff, day, ipd_no, urgent, state, who, at, taken_at, sent_at, sent_with, bkey, bill_day) VALUES"
           " ('dth_ipd','sandeep',?,'6252',0,'sent','sandeep',?,?,?,'Vikki',?,?)", (Y, Y + " 11:14:00", Y + " 11:14:00", Y + " 13:00:00", B[2], Y))
PE = lc.execute("SELECT last_insert_rowid()").fetchone()[0]
lc.commit()
lc.close()


def links(h):
    return [H.unescape(x) for x in re.findall(r"href='([^']*pl=[^']*)'", h)]


def by_lab(h):
    out = {}
    for u in links(h):
        p = parse_qs(urlparse(u).query)
        if "pl" in p and "pk" in p:
            out.setdefault(p["pl"][0], (u, p))
    return out


def m01():
    s, h = raw("shivani", "/finance/lab/r?din=kal")
    t = text(h)
    bl = by_lab(h)
    return (s == 200 and "कल की छूटी एंट्री · 5" in t and t.count("एंट्री करें") >= 5 and set(bl) == {"1", "2", "3", "4", "7"}), (s, sorted(bl), t[:400])


def m02():
    bl = by_lab(raw("shivani", "/finance/lab/r?din=kal")[1])
    u, p = bl["3"]
    return (p.get("din") == ["kal"] and p.get("k") == ["dth"] and p.get("t") == ["ipd"] and p.get("pi") == ["4372"] and p.get("pk") == [B[3]]
            and p.get("pg") == ["1"] and "pe" not in p), u


def m03():                                                                 # Sandeep's entry, joined to its bill: his name, the IPD tab
    h = raw("shivani", "/finance/lab/r?din=kal")[1]
    u, p = by_lab(h)["2"]
    return (p.get("t") == ["ipd"] and p.get("pi") == ["6252"] and "pg" not in p and "Sandeep ने सैंपल लिया 11:14" in text(h)), u


def m04():
    u, p = by_lab(raw("shivani", "/finance/lab/r?din=kal")[1])["1"]
    return (p.get("t") == ["opd"] and p.get("ps") == ["7786"] and "pi" not in p), u


def m05():
    u, p = by_lab(raw("shivani", "/finance/lab/r?din=kal")[1])["7"]
    return (p.get("t") == ["ayushman"] and p.get("pi") == ["6187"] and "pg" not in p), u


def m06():                                                                 # the form opened for Lab No. 3: the right tab, filled
    u, _ = by_lab(raw("shivani", "/finance/lab/r?din=kal")[1])["3"]
    s, h = raw("shivani", u)
    ok = (s == 200 and "id='lab' inputmode='numeric' value='3'" in h and "id='ipd' inputmode='numeric' value='4372'" in h
          and "id='s1666'" in h and "Ayushman या TPA" in h and "kind:'dth_ipd'" in h and "day:'%s'" % Y in h)
    return ok, (s, re.findall(r"id='(?:lab|ipd)'[^>]*", h))


def m07():                                                                 # the tabs inside the form keep the fill
    u, _ = by_lab(raw("shivani", "/finance/lab/r?din=kal")[1])["3"]
    h = raw("shivani", u)[1]
    tabs = [H.unescape(x) for x in re.findall(r"href='(/finance/lab/r\?k=dth&(?:amp;)?t=ayushman[^']*)'", h)]
    return bool(tabs) and "pl=3" in tabs[0] and "pi=4372" in tabs[0], tabs


def m08():                                                                 # Lab counter: slip and cash filled, Lab / Centre tab
    u, p = by_lab(raw("shivani", "/finance/lab/r")[1]).get("4", ("", {}))
    s, h = raw("shivani", u) if u else (0, "")
    return (p.get("ps") == ["8405"] and p.get("pc") == ["700"] and "k" not in p and "id='slip' inputmode='numeric' value='8405'" in h
            and "id='cash' inputmode='numeric' value='700'" in h and "id='lab' inputmode='numeric' value='4'" in h), (u, p)


def m09():                                                                 # today's page: reception's box has one button a patient
    s, h = raw("alisha", "/finance/lab/r")
    t = text(h)
    return s == 200 and "कल की छूटी एंट्री · 5" in t and len(by_lab(h)) == 5, t[:300]


def m10():                                                                 # Lab No. 2: filled once, no stale pe
    u, _ = by_lab(raw("shivani", "/finance/lab/r?din=kal")[1])["2"]
    h = raw("shivani", u)[1]
    return ("pe:" not in h.split("{a:'save',", 1)[1][:20] and "id='ipd' inputmode='numeric' value='6252'" in h
            and "id='lab' inputmode='numeric' value='2'" in h and h.count("value='6252'") == 1), re.findall(r"id='(?:lab|ipd)'[^>]*", h)


def m11():                                                                 # Save Lab No. 3 as the filled form sends it
    s, j = save("shivani", kind="dth_ipd", day=Y, lab="3", ipd="4372", confirm=1)
    return s == 200 and j.get("ok"), (s, j)


def m12():                                                                 # the same link now says it is done; the box has 3
    u = "/finance/lab/r?din=kal&k=dth&t=ipd&pl=3&pk=%s&pi=4372" % B[3].replace("|", "%7C")
    h = raw("shivani", u)[1]
    t = text(h)
    i = t.find("✓")
    return ("✓ कल का Lab No. 3" in t and "हो चुकी है" in t and "id='lab' inputmode='numeric' value='3'" not in h
            and "कल की छूटी एंट्री · 4" in t), (t[i - 100:i + 200] if i >= 0 else t[:1500])


def m13():                                                                 # a second Save of Lab No. 3 is refused as ever
    s, j = save("shivani", kind="dth_ipd", day=Y, lab="3", ipd="4372", confirm=1)
    return not j.get("ok"), (s, j)


def m14():                                                                 # Save Lab No. 2 as filled: off the list, Sandeep's entry kept
    s, j = save("shivani", kind="dth_ipd", day=Y, lab="2", ipd="6252", confirm=1)
    st = q("SELECT kind, staff, bkey FROM lab_collect WHERE id=?", PE)
    bl = by_lab(raw("shivani", "/finance/lab/r?din=kal")[1])
    return j.get("ok") and st and st[0] == ("dth_ipd", "sandeep", B[2]) and "2" not in bl, (j, st, sorted(bl))


def m15():                                                                 # the report: one Enter button a patient left
    s, h = raw("manoj", "/finance/lab/check/report")
    t = text(h)
    return (s == 200 and "Enter Lab 1 · Slip 7786" in t and "Enter Lab 7 · IPD 6187" in t and "Enter Lab 4 · Slip 8405" in t
            and "Enter Lab 3" not in t and "Enter Lab 2" not in t), t[t.find("Not entered"):t.find("Not entered") + 500]


def m16():                                                                 # the report of another day: no buttons
    h = raw("manoj", "/finance/lab/check/report?d=%s" % iso(3))[1]
    return "Enter Lab" not in text(h), ""


def m17():                                                                 # Shavez (report login and reception) sees them
    s, h = raw("shavez", "/finance/lab/check/report")
    return s == 200 and "Enter Lab 1" in text(h), (s, text(h)[:200])


def m18():                                                                 # a lab login: no box, no fill; Dr Bhawna's report: no buttons
    s, h = raw("ranjit", "/finance/lab/r?din=kal&pl=1&pk=x")
    s2, h2 = raw("bhawna", "/finance/lab/check/report")
    return ("id='s1666'" not in h and "छूटी एंट्री" not in text(h) and s2 == 200 and "Not entered at reception" in text(h2)
            and "Enter Lab" not in text(h2)), (s, s2)


def m19():                                                                 # escaping: odd values never break out
    u = "/finance/lab/r?din=kal&k=dth&t=ipd&pl=1&pk=%s&pi=%s" % (B[1].replace("|", "%7C"), "1%27%3E%3Cscript%3Ex")
    h = raw("shivani", u)[1]
    bad = raw("shivani", "/finance/lab/r?din=kal&pl=3%3Cscript%3E&pk=x")[1]
    return "<script>x" not in h and "'><script" not in h and "id='s1666'" not in bad and "3<script>" not in bad, ""


def m20():                                                                 # the TEST patient and the entered one are never listed
    bl = by_lab(raw("shivani", "/finance/lab/r?din=kal")[1])
    return "6" not in bl and "5" not in bl, sorted(bl)


def m21():                                                                 # the switch: the pages exactly as before
    p = os.path.join(TMP, "_off", "MISSED_TAP_OFF")
    open(p, "w").close()
    try:
        h = raw("shivani", "/finance/lab/r?din=kal")[1]
        h2 = raw("manoj", "/finance/lab/check/report")[1]
        u = "/finance/lab/r?din=kal&pl=1&pk=%s&ps=7786" % B[1].replace("|", "%7C")
        h3 = raw("shivani", u)[1]
        return ("छूटी एंट्री" not in text(h) and "Enter Lab" not in text(h2) and "id='s1666'" not in h3), ""
    finally:
        os.remove(p)


def m22():                                                                 # the rest saved: the report says all entered
    for kw in (dict(kind="dth_opd", lab="1", slip="7786"), dict(kind="lab", lab="4", slip="8405", cash="700"),
               dict(kind="dth_ayushman", lab="7", ipd="6187")):
        s, j = save("shivani", day=Y, confirm=1, **kw)
        if not j.get("ok"):
            return False, (kw, j)
    t = text(raw("manoj", "/finance/lab/check/report")[1])
    t2 = text(raw("shivani", "/finance/lab/r?din=kal")[1])
    return "All entered now" in t and "छूटी एंट्री" not in t2, t[t.find("Not entered"):t.find("Not entered") + 300]


def m23():                                                                 # Labmate's data unchanged
    return lm_md5() == LM0, ""


def m24():                                                                 # mounted, and nothing failed to mount
    fails = dict((k, v) for k, v in vars(lab_door).items() if k.endswith("_FAILED") and v)
    return getattr(lab_door, "S1666_FAILED", "absent") is None and not fails, fails


for nm in sorted(k for k in dict(globals()) if re.fullmatch(r"m\d\d", k)):
    safe(nm.upper(), globals()[nm])
print("WALK %d/%d" % (sum(RES), len(RES)))
sys.exit(0 if all(RES) else 1)
