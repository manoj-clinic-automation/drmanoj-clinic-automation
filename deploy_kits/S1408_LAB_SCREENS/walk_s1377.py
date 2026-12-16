#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1377.py (S1408 edition: the new screens' words) -- S1377_LAB_BUTTON_QUOTES (NK Pathology, session 709, 15-Dec-2026) through the real Flask mount
(lab_door.init) on a MADE-UP lab.db and finance.db (S1376's harness). No server file, no real data.
  B1 /finance/lab/pending (ranjit): OK and Not OK buttons there, and every handler's code compiles . B2 every lab page
  that opens without an argument, for six logins: every handler compiles . B3 the code is the code the page meant
  (bk:"labpc|t2" after the browser's decoding) . B4 the mending itself: lab_collect's give button shape mended, a sound
  handler byte for byte, <script> untouched, twice = once . B5 the OFF switch: the pages exactly as before . B6 JSON
  answers untouched . B7 a fault in the mending -> the page as before, 200 . B8 every earlier mount still up.
  Compiles with node when the machine has it; else a bracket-and-quote check that catches a cut-off handler.
  python3 -B walk_s1377.py <the kit's to/ folder> <the folder with the other live lab_*.py>  -> 'WALK n/m' last."""
import datetime as dt
import json
import os
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time

TO = os.path.abspath(sys.argv[1])
LIVE = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else TO
TMP = tempfile.mkdtemp(prefix="w1377_")
os.environ["LAB_HOME"] = TMP
os.environ["LAB_DB"] = os.path.join(TMP, "lab.db")
os.environ["LAB_KEYS"] = os.path.join(TMP, "none.txt")
os.environ["FIN_DB"] = os.path.join(TMP, "finance.db")
os.environ["LAB_MASTERS_SRC"] = os.path.join(TMP, "masters_sources.json")
os.environ["LAB_PUSH_STUB"] = os.path.join(TMP, "pushes.jsonl")
os.makedirs(os.path.join(TMP, "dth"), exist_ok=True)
os.environ["LAB_DTH_DB"] = os.path.join(TMP, "dth", "lab.db")
os.environ["LAB_BEAT_DTH"] = os.path.join(TMP, "lab_heartbeat_dth.json")
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
RES = []


def check(name, ok, why=""):
    RES.append(bool(ok))
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:300]))


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    check(name, ok, why)


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
NOW = dt.datetime.now(IST)
TODAY = NOW.date().isoformat()

f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [
    ("darpan.owners", "manoj"), ("lab.masters.logins", "bhawna"), ("lab.desk.logins", "bhawna"), ("lab.journey.on", "1"),
    ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer"), ("lab.reception.logins", "shivani,shavez"),
    ("lab.journey.since", (NOW.date() - dt.timedelta(days=5)).isoformat())])
f.commit()
WHO = {"user": ""}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa

L = sqlite3.connect(os.environ["LAB_DB"])
L.executescript("""
CREATE TABLE bills (source TEXT, refno TEXT, bill_date TEXT, fy TEXT, srlno TEXT, name TEXT, age TEXT, sex TEXT,
 company TEXT, refby TEXT, p_charge REAL, disc REAL, net REAL, receipt REAL, bal REAL, oth_refno TEXT, ipd_no TEXT,
 cancelled INTEGER, type TEXT, raw TEXT, asof TEXT, copy TEXT, first_copy TEXT, req_no TEXT, clinic_id TEXT,
 PRIMARY KEY (source, refno));
CREATE TABLE bill_tests (source TEXT, refno TEXT, code TEXT, reported TEXT, asof TEXT, PRIMARY KEY (source, refno, code));
CREATE TABLE lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));
CREATE TABLE lm_master_meta (k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE lm_report (source TEXT, refno TEXT, printed TEXT, first_print TEXT, last_reprint TEXT, reporting TEXT,
 promised TEXT, login TEXT, pc TEXT, asof TEXT, copy TEXT, PRIMARY KEY (source, refno));
""")
for i, (g, s, t, d) in enumerate([("G01", "S01", "T02", "HAEMOGLOBIN"), ("G03", "S01", "T11", "URINE CULTURE")]):
    L.execute("INSERT INTO lm_master VALUES ('TEST', ?, ?)", (i, json.dumps(
        {"Group": g, "subgroup": s, "Tgrpcod": t, "Desc": d, "Charge": "100", "Reptday": "3" if g == "G03" else "0",
         "TestNotInUse": "False"})))
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", TODAY + " 05:00:00"), ("copy", "labpc_made_up.zip")])


def day_ago(n):
    return (NOW.date() - dt.timedelta(days=n)).isoformat()


def bb(ref, day, srl, name, printed=False, code="G01S01T02"):
    L.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, net, receipt, bal, cancelled)"
              " VALUES ('labpc', ?, ?, ?, ?, '1 NKP', 900, 900, 0, 0)", (ref, day + " 08:%02d:00" % (int(srl) % 60),
                                                                           str(srl), name))
    L.execute("INSERT INTO bill_tests (source, refno, code) VALUES ('labpc', ?, ?)", (ref, code))
    if printed:
        L.execute("INSERT INTO lm_report (source, refno, printed, first_print) VALUES ('labpc', ?, 'Y', ?)",
                  (ref, day + " 09:00:00"))
    L.commit()


bb("y1", day_ago(1), 41, "YDAY UNPRINTED")
bb("y2", day_ago(2), 46, "CULTURE WAITING", code="G03S01T11")
bb("t1", TODAY, 42, "TODAY PENDING")
bb("t2", TODAY, 43, "TODAY PRINTED", printed=True)
L.close()

from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402

app = Flask("w1377")
lab_door.init(app, lambda: f)
cl = app.test_client()
import html.parser                                                        # noqa: E402
import shutil                                                             # noqa: E402

import lab_journey as _J                                                  # noqa: E402
_c = _J.con()
_k = list(_J.KINDS)[0]
_J.save_sample(_c, "shivani", day_ago(1), _k, "41", slip="5001", urgent=True, confirm=True)
_J.save_sample(_c, "shivani", TODAY, _k, "42", slip="5002", urgent=True, confirm=True)
_J.save_sample(_c, "shivani", TODAY, _k, "43", slip="5003", confirm=True)                     # printed -> OK / Not OK
_c.commit()
_c.close()
LD = sys.modules["lab_door"]
FX = sys.modules.get("lab_html_fix")


class Handlers(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.got = []

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k.startswith("on") and v is not None:
                self.got.append(v)


def handlers(h):
    p = Handlers()
    p.feed(h)
    p.close()
    return p.got


NODE = shutil.which("node")


def balanced(code):
    st, q, i = [], None, 0
    pairs = {")": "(", "}": "{", "]": "["}
    while i < len(code):
        ch = code[i]
        if q:
            if ch == "\\":
                i += 2
                continue
            if ch == q:
                q = None
        elif ch in "'\"`":
            q = ch
        elif ch in "({[":
            st.append(ch)
        elif ch in ")}]":
            if not st or st.pop() != pairs[ch]:
                return False
        i += 1
    return not st and q is None and not code.rstrip().endswith((":", ",", "("))


def bad_ones(codes):
    codes = list(codes)
    if not codes:
        return []
    if NODE:
        src = ("const a=JSON.parse(require('fs').readFileSync(0,'utf8'));const bad=[];"
               "for(const c of a){try{new Function('event',c)}catch(e){bad.push(c)}}process.stdout.write(JSON.stringify(bad))")
        r = subprocess.run([NODE, "-e", src], input=json.dumps(codes), capture_output=True, text=True, timeout=60)
        return json.loads(r.stdout or "[]") if r.returncode == 0 else ["node failed: " + r.stderr[:200]]
    return [c for c in codes if not balanced(c)]


def page(u, p):
    WHO["user"] = u
    r = cl.get(p)
    m = r.mimetype
    return r.status_code, (r.get_data(as_text=True) if m == "text/html" else ""), m    # a picture or file: not read


def B1():
    s, h, _m = page("ranjit", "/finance/lab/pending")
    hs = handlers(h)
    okb = [x for x in hs if "lab_ok" in x or "lab_notok" in x]
    bad = bad_ones(hs)
    return s == 200 and len(okb) >= 2 and not bad, (s, len(hs), len(okb), bad[:2])


safe("B1", B1)
USERS = ("manoj", "ranjit", "sukhveer", "bhawna", "shivani", "sandeep")
ROUTES = sorted(set(r.rule for r in app.url_map.iter_rules() if "GET" in r.methods and not r.arguments
                    and "/api" not in r.rule and r.rule.startswith(("/finance/lab", "/lab"))))


def B2():
    tot, pages, bad = 0, 0, []
    for u in USERS:
        for p in ROUTES:
            s, h, m = page(u, p)
            if s != 200 or m != "text/html":
                continue
            pages += 1
            hs = handlers(h)
            tot += len(hs)
            bad += ["%s %s: %s" % (u, p, x[:80]) for x in bad_ones(hs)]
    return not bad and pages >= 10 and tot >= 50, (pages, tot, len(bad), bad[:3])


safe("B2", B2)


def B3():
    s, h, _m = page("ranjit", "/finance/lab/pending")
    want = [x for x in handlers(h) if "lab_ok" in x and 'bk:"labpc|' in x]
    return bool(want) and all(balanced(x) for x in want), (len(want), [x[:120] for x in handlers(h) if "lab_ok" in x][:2])


safe("B3", B3)


def B4():
    if FX is None:
        return False, "lab_html_fix not mounted"
    give = "<button class='bt' onclick=\"cpost({a:'gave',sid:3,bk:\"labpc|r 1\",to:'ward'},this)\">दी</button>"
    sound = "<button onclick=\"jpost({a:'tap',k:'x',sid:3},this)\">OK</button>"
    scr = "<script>var b='<a onclick=\"go(\"x\")\">';</script>"
    whole = "<div>" + give + sound + scr + "</div>"
    out, n = FX.fix(whole)
    hs = handlers(out)
    again, n2 = FX.fix(out)
    return (n == 1 and n2 == 0 and again == out and sound in out and scr in out and len(hs) == 2
            and hs[0] == "cpost({a:'gave',sid:3,bk:\"labpc|r 1\",to:'ward'},this)" and not bad_ones(hs)), (n, n2, hs)


safe("B4", B4)


def B5():
    off = os.path.join(TMP, "_off")
    os.makedirs(off, exist_ok=True)
    open(os.path.join(off, "HTML_FIX_OFF"), "w").close()
    try:
        s, h, _m = page("ranjit", "/finance/lab/pending")
        dead = bad_ones(handlers(h))
    finally:
        os.remove(os.path.join(off, "HTML_FIX_OFF"))
    s2, h2, _m = page("ranjit", "/finance/lab/pending")
    return s == 200 and len(dead) == 0 and not bad_ones(handlers(h2)), (s, len(dead), s2)


safe("B5", B5)


def B6():
    WHO["user"] = "ranjit"
    a = cl.get("/finance/lab/api/staff_home")
    return a.status_code == 200 and a.mimetype == "application/json" and '&quot;' not in a.get_data(as_text=True), (
        a.status_code, a.mimetype)


safe("B6", B6)


def B7():
    if FX is None:
        return False, "lab_html_fix not mounted"
    keep = FX.fix

    def boom(_h):
        raise RuntimeError("made-up fault")
    FX.fix = boom
    try:
        s, h, _m = page("ranjit", "/finance/lab/pending")
    finally:
        FX.fix = keep
    return s == 200 and "lab_ok" in h, (s,)


safe("B7", B7)


def B8():
    names = [n for n in dir(LD) if n.startswith("S1") and n.endswith("_FAILED")]
    bad = [n for n in names if getattr(LD, n) is not None]
    return "S1377_FAILED" in names and not bad, (bad, [getattr(LD, n) for n in bad])


safe("B8", B8)
print("node: %s" % ("yes" if NODE else "no -- bracket check"))
print("WALK %d/%d" % (sum(RES), len(RES)))
