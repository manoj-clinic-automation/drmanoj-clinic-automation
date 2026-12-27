#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1696.py <to> <live> [--one] -- S1696_LAB_DTH_BOOK (NK Pathology, session 801, 27-Dec-2026). Made-up data only (no patient of the lab):
a lab.db in Labmate's own shape (lab_reader.py's SCHEMA from <live>), the real lab pages mounted by the real lab_door.py from <to> then <live>,
every tap through the real route. The DTH lab's book 2501-2600 for NK's own patients: the DTH page's tab, on its way, reception, the statement,
Dr Bhawna's money. D01-D20. Without --one: the walk on <to>, the CONTROL (was/lab_door.py: no mount, must go red), the MUTANTS (each must go red), 'WALK n/m' last."""
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

KDIR = os.path.dirname(os.path.abspath(__file__))
MUT = (
    ("lab_dthbook.py", "    return n if n <= z else None", "    return n"),
    ("lab_dthbook.py", "    nums += [J.norm_num(r[0]) for r in c.execute(\"SELECT slip_no FROM lab_slip_cancel\")]\n", ""),
    ("lab_dthbook.py", "    if not in_book(slip, c):\n        a, z, _s", "    if False:\n        a, z, _s"),
    ("lab_dthbook.py", "    w = LC.slip_taken(c, slip, t)\n    if w:", "    w = None\n    if w:"),
    ("lab_dthbook.py", "AND state='here' AND kind='centre'\"", "AND state='here' AND kind='x'\""),
    ("lab_dthbook.py", "            if off() or not is_ours(r) or r.get(\"state\") != \"sent\":", "            if True:"),
    ("lab_dthbook.py", "                if sl:\n                    r[\"dthlab\"] = sl", "                if False:\n                    r[\"dthlab\"] = sl"),
    ("lab_dthbook.py", "                    h = h[:m.end()] + \" <span", "                    h = h[:m.start()] + \" <span"),
    ("lab_dthbook.py", "    return os.path.exists(OFF)", "    return False"),
    ("lab_dthbook.py", "    if r[\"state\"] == \"here\":\n        right = (\"<label", "    if False:\n        right = (\"<label"),
    ("lab_dthbook.py", "                    if not is_ours(r):\n", "                    if r is None:\n"),
    ("lab_dthbook.py", "    if not show:\n        return h\n", "    if not show or True:\n        return h\n"),
)


def runs():
    new, live = [os.path.abspath(x) for x in sys.argv[1:3]]
    top = tempfile.mkdtemp(prefix="w1696m_")
    say = lambda d: subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), d, live, "--one"], stdout=subprocess.PIPE,      # noqa: E731
                                   stderr=subprocess.STDOUT).stdout.decode("utf-8", "replace")
    last = lambda t: ([z for z in t.splitlines() if z.startswith("ONE ")] or ["ONE none"])[-1][4:]      # noqa: E731
    red = lambda z: "/" in z and z.split("/")[0] != z.split("/")[1]      # noqa: E731
    r = say(new)
    print(r)
    d = os.path.join(top, "old")
    os.makedirs(d)
    shutil.copy(os.path.join(KDIR, "was", "lab_door.py"), d)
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
TMP = tempfile.mkdtemp(prefix="w1696_")
os.makedirs(os.path.join(TMP, "dth"))
os.makedirs(os.path.join(TMP, "_off"))
os.environ.update(CONSOLE_ATT_DIR=TMP, S1321_OFF=os.path.join(TMP, "no1321"), LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"),
                  LAB_DTH_DB=os.path.join(TMP, "dth", "lab.db"), LAB_KEYS=os.path.join(TMP, "none"), FIN_DB=os.path.join(TMP, "finance.db"),
                  LAB_PUSH_STUB=os.path.join(TMP, "p.jsonl"), LAB_BEAT=os.path.join(TMP, "beat.json"), TILE_GRANTS_FILE=os.path.join(TMP, "grants.json"),
                  LAB_STAFF_FRESH="0", LAB_CRIT_EVERY="0", LAB_RPY=sys.executable)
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
FIX = dt.datetime(D0.year, D0.month, D0.day, 16, 0, tzinfo=IST)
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
app = Flask("w1696")
lab_door.init(app, lambda: f)
cl = app.test_client()
OFF = os.path.join(TMP, "_off", "DTHBOOK_OFF")


def q(sql, *a):
    c = sqlite3.connect(os.environ["LAB_DB"])
    try:
        out = c.execute(sql, a).fetchall()
        c.commit()
        return out
    finally:
        c.close()


def lm_md5():
    return hashlib.md5("".join(repr(q("SELECT * FROM %s ORDER BY 1, 2" % t)) for t in ("bills", "bill_tests", "lm_master")).encode()).hexdigest()


def get(u, p):
    WHO["user"] = u
    r = cl.get(p)
    return r.status_code, r.get_data(as_text=True)


def post(u, p, body):
    WHO["user"] = u
    r = cl.post(p, data=json.dumps(body), content_type="application/json")
    return r.status_code, (r.get_json(silent=True) or {})


def box(h):
    m = re.search(r"<input class='in' id='slip'[^>]*>", h)
    return m.group(0) if m else ""


def val(h):
    m = re.search(r"value='(\d+)'", box(h))
    return m.group(1) if m else None



def card_ids(h):
    return re.findall(r"data-s1696='(\d+)'", h)


def lc(where, *a):
    return q("SELECT id, kind, staff, place, slip_no, cash, upi, balance, state, sent_with, sample_id FROM lab_collect WHERE " + where, *a)


get("shivani", "/finance/lab/r")
get("sandeep", "/finance/lab/dth")
LM0 = lm_md5()
ST = {}


def d01():                                                                 # the Slip books page knows the book
    s, h = get("shivani", "/finance/lab/r/books")
    return s == 200 and "DTH lab · 2501–2600" in h, re.findall(r"DTH[^<]{0,40}", h)[:6]


def d02():                                                                 # the DTH page: the tile; on it the form with 2501 and the three money boxes
    s, h = get("sandeep", "/finance/lab/dth")
    s2, h2 = get("sandeep", "/finance/lab/dth?t=nk")
    ok = ("href='/finance/lab/dth?t=nk'" in h and "NK मरीज़" in h and "a:'dthbook_save'" not in h and
          "a:'dthbook_save'" in h2 and "id='ds' inputmode='numeric' style='width:100%' value='2501'" in h2 and "id='nc'" in h2 and "id='nb'" in h2
          and "id='dr'" not in h2 and "DTH लैब की बुक 2501–2600 · अगली स्लिप" in h2 and "<a class='on' href='/finance/lab/dth?t=nk'" in h2
          and "<a class='on' href='/finance/lab/dth?t=opd'" not in h2)
    return ok, (s, s2, re.findall(r"<input class='in' id='ds'[^>]*>", h2))


def d03():                                                                 # the Save: an on-its-way entry of this book
    s, j = post("sandeep", "/finance/lab/c/api", {"a": "dthbook_save", "slip": "2501", "cash": "500", "upi": "", "bal": "200", "urgent": 1})
    r = lc("slip_no='2501'")
    ST["id1"] = r[0][0] if r else None
    return (j.get("ok") and j.get("go") == "/finance/lab/dth?t=nk" and len(r) == 1 and r[0][1:5] == ("centre", "sandeep", "DTH lab", "2501")
            and r[0][5] == 500 and r[0][7] == 200 and r[0][8] == "here"), (j, r)


def d04():                                                                 # next 2502; the card in the list with its tick; 'भेजना है · 1'
    s, h = get("sandeep", "/finance/lab/dth?t=nk")
    s2, h2 = get("sandeep", "/finance/lab/dth")
    return ("value='2502'" in h and card_ids(h) == [str(ST["id1"])] and "class='snd' value='%d' checked" % ST["id1"] in h and "<b>भेजना है · 1</b>" in h
            and card_ids(h2) == [str(ST["id1"])] and "Slip 2501" in h2 and "URGENT" in h2), (re.findall(r"value='25\d\d'", h)[:3], card_ids(h), re.findall("भेजना है · \\d+", h))


def d05():                                                                 # refused: another book's slip, the same slip again, no slip
    a = post("sandeep", "/finance/lab/c/api", {"a": "dthbook_save", "slip": "7701", "cash": "100"})[1]
    b = post("sandeep", "/finance/lab/c/api", {"a": "dthbook_save", "slip": "2501", "cash": "100"})[1]
    c = post("sandeep", "/finance/lab/c/api", {"a": "dthbook_save", "slip": "", "cash": "100"})[1]
    return (not a.get("ok") and "2501–2600" in a.get("error", "") and not b.get("ok") and "2501" in b.get("error", "") and not c.get("ok")
            and len(lc("state<>'cancelled'")) == 1), (a, b, c)


def d06():                                                                 # a DTH OPD sample beside it: one 'भेजना है · 2', both sent with Surendra
    j = post("sandeep", "/finance/lab/c/api", {"a": "dth_save", "kind": "dth_opd", "slip": "7701", "receipt": "55"})[1]
    s, h = get("sandeep", "/finance/lab/dth")
    ids = [int(x) for x in re.findall(r"class='snd' value='(\d+)'", h)]
    k = post("sandeep", "/finance/lab/c/api", {"a": "dth_send", "ids": ids, "to": "Surendra"})[1]
    r = lc("state='sent'")
    s2, h2 = get("sandeep", "/finance/lab/dth")
    return (j.get("ok") and "<b>भेजना है · 2</b>" in h and len(ids) == 2 and k.get("ok") and k.get("n") == 2 and len(r) == 2
            and all(x[9] == "Surendra" for x in r) and "आज · 2 सैंपल NK को भेजे" in h2 and "Surendra ले जा रहा" in h2), (j, ids, k, r)


def d07():                                                                 # reception: 'रास्ते में' with who took it, who brings it, the money
    s, h = get("shivani", "/finance/lab/r")
    m = re.search(r"<div class='cd bk'><div class='ln'><b class='f1'>Slip 2501 · DTH lab · [^<]*</b>.*?</div><div class='sm2 mu'>([^<]*)</div>", h, re.S)
    return (m is not None and "भेजा" in m.group(1) and "Surendra ला रहा" in m.group(1) and "Cash ₹500" in m.group(1) and "Balance ₹200" in m.group(1)
            and "?pe=%d" % ST["id1"] in h), (m.group(0)[:300] if m else re.findall(r"रास्ते में[^<]*", h))


def d08():                                                                 # 'आ गए -> Lab No.': the form filled; its Save links the entry
    s, h = get("shivani", "/finance/lab/r?pe=%d" % ST["id1"])
    filled = ("id='slip' inputmode='numeric' value='2501'" in h and "id='cash' inputmode='numeric' value='500'" in h and "{a:'save',pe:%d," % ST["id1"] in h)
    j = post("shivani", "/finance/lab/j/api", {"a": "save", "pe": ST["id1"], "kind": "lab", "day": T, "lab": "7", "slip": "2501", "cash": "500",
                                                "bal": "200", "confirm": 1})[1]
    r = lc("id=?", ST["id1"])
    sm = q("SELECT lab_no, slip_no, cash FROM lab_sample WHERE slip_no='2501'")
    return filled and j.get("ok") and r[0][8] == "arrived" and r[0][10] and sm and sm[0][0] == "7", (filled, j, r, sm)


def d09():                                                                 # a 25xx slip typed on the plain form: linked to its entry by itself; not held
    post("surendra", "/finance/lab/c/api", {"a": "dthbook_save", "slip": "2502", "cash": "300"})
    j = post("shivani", "/finance/lab/j/api", {"a": "save", "kind": "lab", "day": T, "lab": "8", "slip": "2502", "cash": "300", "confirm": 1})[1]
    r = lc("slip_no='2502'")
    return j.get("ok") and not j.get("held") and r and r[0][8] == "arrived" and r[0][2] == "surendra", (j, r)


def d10():                                                                 # हटाएँ by the DTH staff while it is still there; not once sent
    post("sandeep", "/finance/lab/c/api", {"a": "dthbook_save", "slip": "2503", "cash": "100"})
    rid = lc("slip_no='2503'")[0][0]
    a = post("surendra", "/finance/lab/c/api", {"a": "cancel", "id": rid})[1]
    b = post("sandeep", "/finance/lab/c/api", {"a": "cancel", "id": ST["id1"]})[1]
    return a.get("ok") and lc("id=?", rid)[0][8] == "cancelled" and not b.get("ok"), (a, b)


def d21():                                                                 # a slip written cancelled counts as used; a collector's own entry is not the DTH staff's to remove
    q("INSERT INTO lab_slip_cancel (slip_no, who, at) VALUES ('2509','shivani',?)", T + " 15:20:00")
    s, h = get("sandeep", "/finance/lab/dth?t=nk")
    j = post("ranjit", "/finance/lab/c/api", {"a": "centre_save", "slip": "7501", "cash": "100"})[1]
    rid = (lc("slip_no='7501'") or [[0]])[0][0]
    k = post("sandeep", "/finance/lab/c/api", {"a": "cancel", "id": rid})[1]
    return ("value='2510'" in h and j.get("ok") and rid and not k.get("ok") and lc("id=?", rid)[0][8] == "here"), (re.findall(r"value='25\d\d'", h)[:2], j, k)


def d11():                                                                 # reception's form: 25xx named as this book
    s, h = get("shivani", "/finance/lab/r")
    return '[2501, 2600, "DTH lab"]' in h, re.findall(r"var BK=[^;]*;", h)[:1]


def d12():                                                                 # the day statement: 'DTH LAB · Slip N', from reception's entry and from Labmate's Req. No.
    q("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, cancelled, raw, asof, req_no) VALUES ('labpc','16969001',?,'2026-27','9','MADE UP B',0,'{}',?,'2504')",
      T + " 15:00:00", T + " 15:00:00")
    s, h = get("manoj", "/finance/lab/statement")
    return (s == 200 and "<span class='tag'>DTH LAB</span> Slip 2501" in h and "<span class='tag'>DTH LAB</span> Slip 2504" in h
            and "<span class='tag'>DTH LAB</span> Slip 2502" in h and h.count("Slip 2501") == 2), (s, re.findall(r"DTH LAB</span>[^<]{0,30}", h))


def d13():                                                                 # Dr Bhawna's money (her page, his login): the patient line names the book and the slip
    s, h = get("manoj", "/finance/lab/b/money")
    m = re.search(r"<tr><th scope='row'>(?:<a href='[^']*'>)?7\. [^<]*<span class='s1696'>· DTH lab · Slip 2501</span>", h)
    return s == 200 and m is not None and "· DTH lab · Slip 2502" in h, (s, re.findall(r".{0,80}s1696'>[^<]*", h))


def d14():                                                                 # a collector who is not DTH staff cannot save on this book
    j = post("ranjit", "/finance/lab/c/api", {"a": "dthbook_save", "slip": "2505", "cash": "100"})[1]
    return not j.get("ok") and not lc("slip_no='2505'"), j


def d15():                                                                 # the switch: the DTH page and the tap exactly as before
    open(OFF, "w").close()
    try:
        s, h = get("sandeep", "/finance/lab/dth")
        j = post("sandeep", "/finance/lab/c/api", {"a": "dthbook_save", "slip": "2506", "cash": "100"})[1]
        s3, h3 = get("manoj", "/finance/lab/b/money")
    finally:
        os.remove(OFF)
    return "?t=nk" not in h and "data-s1696" not in h and not j.get("ok") and "s1696" not in h3, (j, s3)


def d16():                                                                 # the reports tab and the other tabs answer; no page shows a Traceback
    out = {}
    for u, p in (("sandeep", "/finance/lab/dth?v=r"), ("sandeep", "/finance/lab/dth?t=ipd"), ("shivani", "/finance/lab/r?k=dth"), ("manoj", "/finance/lab/r/books"),
                 ("manoj", "/finance/lab/b/money?d=%s" % iso(1)), ("manoj", "/finance/lab/statement?d=%s" % iso(1))):
        s, h = get(u, p)
        out[p] = (s, "Traceback" in h)
    return all(v == (200, False) for v in out.values()), out


def d17():                                                                 # a book full: nothing filled, the line says so
    q("INSERT INTO lab_book (first_no, last_no, family, since, who, at) VALUES (2601, 2602, 'DTH lab', ?, 'shivani', ?)", T, T + " 16:00:00")
    s, h = get("sandeep", "/finance/lab/dth?t=nk")
    a = "value='2601'" in h
    post("sandeep", "/finance/lab/c/api", {"a": "dthbook_save", "slip": "2601"})
    post("sandeep", "/finance/lab/c/api", {"a": "dthbook_save", "slip": "2602"})
    s, h2 = get("sandeep", "/finance/lab/dth?t=nk")
    return a and "DTH लैब की बुक 2601–2602 पूरी" in h2 and not re.search(r"id='ds' inputmode='numeric' style='width:100%' value=", h2), re.findall(r"<input class='in' id='ds'[^>]*>", h2)


def d18():                                                                 # the book in 'नई बुक आई?' choices
    import lab_journey_web as W
    return "DTH lab" in W.BOOK_PICK, W.BOOK_PICK


def d19():                                                                 # Labmate's tables never written
    a = lm_md5()
    get("sandeep", "/finance/lab/dth?t=nk")
    post("sandeep", "/finance/lab/c/api", {"a": "dthbook_save", "slip": "2507", "cash": "100"})
    get("manoj", "/finance/lab/statement")
    get("manoj", "/finance/lab/b/money")
    return lm_md5() == a, "Labmate's tables changed"


def d20():                                                                 # the urine line of S1643 and the DTH OPD save untouched
    import lab_collect as LC
    s, h = get("sandeep", "/finance/lab/dth?t=opd")
    return "a:'dth_save',kind:'dth_opd'," in h and "id='dr'" in h and LC.DTH == "/finance/lab/dth", "opd form"


for nm, fn in (("D01", d01), ("D02", d02), ("D03", d03), ("D04", d04), ("D05", d05), ("D06", d06), ("D07", d07), ("D08", d08), ("D09", d09),
               ("D10", d10), ("D11", d11), ("D21", d21), ("D12", d12), ("D13", d13), ("D14", d14), ("D15", d15), ("D16", d16), ("D17", d17), ("D18", d18),
               ("D19", d19), ("D20", d20)):
    safe(nm, fn)
print("ONE %d/%d" % (sum(RES), len(RES)))
