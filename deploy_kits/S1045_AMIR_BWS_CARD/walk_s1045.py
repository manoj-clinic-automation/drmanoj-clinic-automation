#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  walk_s1045.py · kit S1045_AMIR_BWS_CARD (01-Dec-2026, Sanjeevni session 585) · the owner 14:36 IST
#  THE WALK on a COPY:  python3 walk_s1045.py <finance dir> <finance.db copy>
#  An 'in the file, not on the list' mark that IS on Marg's list becomes the bill's own (amount / date), audited; one truly missing stays;
#  Amir's card names the month and the period to export. One PASS / FAIL line per check; last line "WALK <passed>/<total>".
# =============================================================================
import datetime as dt
import json
import os
import shutil
import sqlite3
import sys
import tempfile

RES = []
sys.path[:] = [x for x in sys.path if os.path.abspath(x or ".") != os.path.dirname(os.path.abspath(__file__))]


def ck(n, ok, i=""):
    RES.append(bool(ok))
    print("%s %s %s" % ("PASS" if ok else "FAIL", n, str(i)[:220]))


FIN, DB0 = [os.path.abspath(a) for a in sys.argv[1:3]]
TMP = tempfile.mkdtemp(prefix="w1045_")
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
os.environ.update(FINANCE_DB=DB)
sys.path.insert(0, FIN)
import purchase_statement as ps  # noqa: E402
y, m = map(int, str(r[0] or "2026-11").split("-"))
MON = "%04d-%02d" % (y, m)
first = dt.date(y + (m == 12), (m % 12) + 1, 1)
ps.today = lambda: first


def con():
    x = sqlite3.connect(DB, timeout=30)
    x.row_factory = sqlite3.Row
    return x


c = con()
s = ps.summary(c, MON)
rows = s["rows"]
row = next((x for x in rows if x["amount_p"] > 0 and str(x["bill_no"]).strip()), rows[0])
other = next(x for x in rows if x["id"] != row["id"] and x["amount_p"] > 0 and str(x["bill_no"]).strip())


def extra(sup, bn, amt, date=""):
    E = dict(supplier=sup, bill_no=bn, date=date, amount_p=amt, ver=s["ver"], known_ids=[])
    cur = c.execute("INSERT INTO bws_mark (month, bill_id, kind, extra_json, by, at) VALUES (?,?,?,?,?,?)", (MON, None, "extra", json.dumps(E), "shivani", "2026-12-01 13:00:00"))
    c.commit()
    return cur.lastrowid


m1 = extra(row["supplier"], str(row["bill_no"]), int(row["amount_p"]) + 3000)            # on the list, Rs 30 more on paper
m2 = extra(other["supplier"], str(other["bill_no"]), int(other["amount_p"]))              # on the list, same figure
m3 = extra("WALK TRADERS", "9999901", 123400)                                             # not on the list
c = con()
ps.summary(c, MON)
g = {x["id"]: dict(x) for x in c.execute("SELECT id, kind, bill_id, paper FROM bws_mark WHERE month=?", (MON,))}
ck("W01 'in the file, not on the list' for a bill ON the list: becomes that bill's amount difference", g[m1]["kind"] == "amount" and g[m1]["bill_id"] == row["id"]
   and int(g[m1]["paper"]) == int(row["amount_p"]) + 3000, (g[m1], row["bill_no"], row["supplier"]))
ck("W02 the same figure as the list: left as written", g[m2]["kind"] == "extra", g[m2])
ck("W03 a bill not on the list: stays 'not in Marg'", g[m3]["kind"] == "extra", g[m3])
au = c.execute("SELECT who, action FROM bws_audit WHERE action='bws_extra_is_bill' AND ref=?", (str(m1),)).fetchall() if ps._one(c, "SELECT 1 AS x FROM sqlite_master WHERE name='bws_audit'") else []
ck("W04 the change audited 'auto'", [tuple(x) for x in au] == [("auto", "bws_extra_is_bill")], [tuple(x) for x in au])
c = con()
c.execute("UPDATE bws_month SET rec_done_at='2026-12-01 13:09:00', rec_done_by='shivani', darpan_ok_at='2026-12-01 16:30:00', darpan_ok_by='darpan' WHERE month=?", (MON,))
c.commit()
L = ps.amir_lines(con())
h = ps.amir_card(L)
mon = ps.month_en(MON)
per = "01-%s-%s se %s" % (MON[5:7], MON[:4], ps.dmy(ps.last_day(MON)))
ck("W05 Amir's card names the month", ("Bill-wise milaan &mdash; %s" % mon) in h, h[:160])
ck("W06 each line tells him the period to export", h.count(per) >= 1 and "Step 4" in h, per)
ck("W07 the amount line reads Marg vs paper, not 'not in Marg'", ("Marg mein &#8377;%s" % ps.rs(row["amount_p"])) in h and "Rakam alag" in h)
ck("W08 a bill truly not in Marg: 'daaliye'", "Marg mein yeh bill daaliye" in h)
c = con()
m4 = extra(row["supplier"], str(row["bill_no"]), int(row["amount_p"]) + 5000)
ps.summary(con(), MON)
k4 = con().execute("SELECT kind FROM bws_mark WHERE id=?", (m4,)).fetchone()[0]
ck("W09 a second note for a bill already marked: left as written (one open mark per bill)", k4 == "extra", k4)
# W10 the dealer typed short and in small letters ('Yuvika' for YUVIKA SURGICALS)
c = con()
row3 = next((x for x in rows if x["id"] not in (row["id"], other["id"]) and x["amount_p"] > 0 and str(x["bill_no"]).strip()
             and len(ps._strict(x["supplier"]).split()) > 1 and len(ps._strict(x["supplier"]).split()[0]) >= 3), None)
if row3 is not None:
    m5 = extra(ps._strict(row3["supplier"]).split()[0].capitalize(), str(row3["bill_no"]), int(row3["amount_p"]) + 3000)
    ps.summary(con(), MON)
    k5 = con().execute("SELECT kind, bill_id FROM bws_mark WHERE id=?", (m5,)).fetchone()
    ck("W10 the dealer typed short ('%s'): still that bill's amount difference" % ps._strict(row3["supplier"]).split()[0].capitalize(), tuple(k5) == ("amount", row3["id"]), tuple(k5))
else:
    ck("W10 the dealer typed short (no two-word dealer on the copy: skipped)", True)
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
