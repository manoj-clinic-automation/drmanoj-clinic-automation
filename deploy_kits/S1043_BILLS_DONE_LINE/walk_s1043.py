#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  walk_s1043.py · kit S1043_BILLS_DONE_LINE (01-Dec-2026, Sanjeevni session 585) · the owner 14:05 IST
#  THE WALK on a COPY:  python3 walk_s1043.py <finance dir> <finance.db copy> <DUTY_MAP.json>
#  The door's lines for reception, Darpan and others through the month's stages and its window; the green marks; the panels; the
#  owner's console line; the page's script. One PASS / FAIL line per check; last line "WALK <passed>/<total>".
# =============================================================================
import datetime as dt
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

RES = []
sys.path[:] = [x for x in sys.path if os.path.abspath(x or ".") != os.path.dirname(os.path.abspath(__file__))]


def ck(n, ok, i=""):
    RES.append(bool(ok))
    print("%s %s %s" % ("PASS" if ok else "FAIL", n, str(i)[:220]))


FIN, DB0, DMAP = [os.path.abspath(a) for a in sys.argv[1:4]]
TMP = tempfile.mkdtemp(prefix="w1043_")
DB = os.path.join(TMP, "finance.db")
shutil.copyfile(DB0, DB)
c = sqlite3.connect(DB)
for t in ("bws_version", "bws_line", "bws_month", "bws_mark"):
    try:
        c.execute("DELETE FROM %s" % t)
    except sqlite3.Error:
        pass
c.commit()
r = c.execute("SELECT MAX(substr(bill_date,1,7)) FROM purchase_bill").fetchone()
c.close()
os.environ.update(FINANCE_DB=DB, DUTY_MAP_JSON=DMAP, AAJ_DUTIES_JSON=os.path.join(FIN, "aaj_duties.json"))
sys.path.insert(0, FIN)
import purchase_statement as ps  # noqa: E402
y, m = map(int, str(r[0] or "2026-11").split("-"))
MON = "%04d-%02d" % (y, m)
first = dt.date(y + (m == 12), (m % 12) + 1, 1)
DAY = {"d": first}
ps.today = lambda: DAY["d"]
HAS = hasattr(ps, "KIT_S1043")


def con():
    x = sqlite3.connect(DB, timeout=30)
    x.row_factory = sqlite3.Row
    return x


def line(login):
    return ps.s1041_line(con(), login)


c = con()
ps.summary(c, MON)                                            # the 1st: the month's list is made
c.commit()
a = line("shivani")
ck("W01 at reception's step: her two lines as before, no green line", a.get("print_open", 0) > 0 and not a.get("status_open") and not a.get("green"), a)
c = con()
c.execute("UPDATE bws_month SET rec_done_at=?, rec_done_by='shivani' WHERE month=?", (first.isoformat() + " 13:09:00", MON))
c.commit()
a = line("shivani")
ck("W02 sent to Darpan: her lines close; one green line saying so", a.get("print_open") == 0 and a.get("status_open") == 1 and a.get("green") == ["status_open"]
   and "Darpan ji ko bheja" in (a.get("status_text") or "") and "13:09" in (a.get("status_text") or ""), a.get("status_text"))
d = line("darpan")
ck("W03 Darpan: his open line (to see reception's milan), not green", d.get("darpan_open") == 1 and not d.get("green") and "reception ka milan dekhiye" in (d.get("darpan_text") or ""), d.get("darpan_text"))
al = line("alisha")
ck("W04 Alisha sees the same green line", al.get("status_open") == 1 and al.get("green") == ["status_open"])
am = line("amir")
ck("W05 a login outside the check: nothing", not am.get("status_open") and not am.get("darpan_open") and not am.get("print_open"))
c = con()
c.execute("UPDATE bws_month SET darpan_ok_at=?, darpan_ok_by='darpan' WHERE month=?", (first.isoformat() + " 16:30:00", MON))
c.commit()
a, d = line("shivani"), line("darpan")
ck("W06 Darpan has seen it: both green, saying so", a.get("green") == ["status_open"] and "dekh liya" in (a.get("status_text") or "") and d.get("green") == ["darpan_open"]
   and "aapne" in (d.get("darpan_text") or ""), (a.get("status_text"), d.get("darpan_text")))
DAY["d"] = first.replace(day=11)
a, d = line("shivani"), line("darpan")
ck("W07 after the 10th: the green lines are gone", not a.get("status_open") and not d.get("darpan_open"), (a.get("status_open"), d.get("darpan_open")))
c = con()
c.execute("UPDATE bws_month SET darpan_ok_at=NULL, darpan_ok_by=NULL WHERE month=?", (MON,))
c.commit()
d = line("darpan")
ck("W08 still waiting for Darpan after the 10th: his open line stays", d.get("darpan_open") == 1 and not d.get("green"))
DAY["d"] = first
o1 = ps.s1043_owner(con()) if HAS else None
c = con()
c.execute("UPDATE bws_month SET rec_done_at=NULL, rec_done_by=NULL WHERE month=?", (MON,))
c.commit()
o0 = ps.s1043_owner(con()) if HAS else None
ck("W09 the owner's line: at reception's step, then sent (amber)", bool(o0 and o0["dot"] == "w" and "reception's step" in o0["text"] and o1 and o1["dot"] == "w" and "Darpan to see" in o1["text"]), (o0, o1))
import aaj_seed as SEED          # noqa: E402
rid = [ln["id"] for p in SEED.PEOPLE if p["key"] == "reception" for ln in p["lines"]]
did = [ln["id"] for p in SEED.PEOPLE if p["key"] == "darpan" for ln in p["lines"]]
ck("W10 the panels: reception's status line under the milan line; Darpan's line after his order review",
   "reception.bws_status" in rid and rid.index("reception.bws_status") == rid.index("reception.bws_mark") + 1
   and "darpan.bws_check" in did and did.index("darpan.bws_check") == did.index("darpan.order_review") + 1, (rid[:6], did[:5]))
try:
    import aaj_kaam as AK        # noqa: E402
    rd = AK.Reader(DB)
    got = {}
    for key in ("reception", "darpan"):
        L_ = AK.person_list(rd, rd.people.get(key))
        got[key] = {ln.get("id"): ln for k in L_["sections"] for ln in L_["sections"][k]}
    ok = (got["reception"].get("reception.bws_status", {}).get("fetch") or {}).get("field") == "status_open" and \
         (got["darpan"].get("darpan.bws_check", {}).get("fetch") or {}).get("field") == "darpan_open"
    ck("W11 Aaj ka kaam reads both lines from the statement's door", ok, [k for k in got["darpan"]][:5])
except Exception as e:                                        # noqa: BLE001
    ck("W11 Aaj ka kaam reads both lines from the statement's door", False, repr(e))
h = open(os.path.join(FIN, "aaj_kaam.html"), encoding="utf-8").read()
ck("W12 the page draws a 'green' field done: no button, not counted", h.count("d.green.indexOf(r.fetch.field)") == 1 and "EXTRA-=1" in h)
js = "\n".join(re.findall(r"<script[^>]*>([\s\S]*?)</script>", h))
jf = os.path.join(TMP, "a.js")
open(jf, "w").write(js)
try:
    p = subprocess.run(["node", "--check", jf], capture_output=True, text=True, timeout=60)
    ck("W13 the page's script parses", p.returncode == 0, p.stderr[:200])
except FileNotFoundError:
    ck("W13 the page's script parses (node absent: skipped)", True)
try:
    import owner_console as OC   # noqa: E402
    keep = getattr(OC, "_sanj_pages_before_s1043", None)
    if keep is None:
        raise RuntimeError("no S1043 wrapper")
    OC._sanj_pages_before_s1043 = lambda con_, cx: ([OC.L("n", "a page")], 0)
    c = con()
    c.execute("UPDATE bws_month SET rec_done_at=?, rec_done_by='shivani' WHERE month=?", (first.isoformat() + " 13:09:00", MON))
    c.commit()
    lines, due = OC._sanj_pages(con(), {})
    OC._sanj_pages_before_s1043 = keep
    ck("W14 the console's Sanjeevni section: the bill check line first, the pages after", lines and "staff paper check" in lines[0]["text"] and lines[0].get("href", "").startswith("/finance/porders/bws")
       and lines[1]["text"] == "a page", [x.get("text") for x in lines][:2])
except Exception as e:                                        # noqa: BLE001
    ck("W14 the console's Sanjeevni section: the bill check line first, the pages after", False, repr(e))
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
