#!/usr/bin/env python3
"""live_s1198.py -- [5/6] of kit S1198_LAB_STAFF_APP, on the server. The INSTALLED lab_staff.py, on a COPY of the live
lab.db made in the install's own scratch (mode 700, removed at the end): the column shapes it relies on are proven from
the data (F-2076), every page is drawn as the owner and as a staff login, and one discharge is stamped and cancelled ON
THE COPY. Prints counts, company names and the SHAPES of 'other ref no.' only -- never a patient name or number.
  python3 live_s1198.py <finance dir> <lab.db> <finance.db> <scratch dir>        exit 0 = every gate green
"""
import collections
import json
import os
import re
import sqlite3
import sys
import types

FIN, DB, FDB, SCR = sys.argv[1:5]
COPY = os.path.join(SCR, "lab_copy.db")
src = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=30)
dst = sqlite3.connect(COPY)
src.backup(dst)
dst.close()
src.close()
os.chmod(COPY, 0o600)
os.environ["LAB_DB"] = COPY
sys.path.insert(0, FIN)
WHO = {"user": "manoj"}
fa = types.ModuleType("finance_app")
fa.current_user = lambda: {"user": WHO["user"], "role": "x"}
sys.modules["finance_app"] = fa
from flask import Blueprint, Flask                                     # noqa: E402
import lab_staff as LS                                                 # noqa: E402

LS.LAB_DB = COPY
SET = {}


class FinStub:
    """The live finance settings, read-only, with this check's own overrides on top (nothing written)."""
    def __init__(self):
        self.c = sqlite3.connect("file:%s?mode=ro" % FDB, uri=True, timeout=30)

    def execute(self, sql, args=()):
        if sql.startswith("SELECT value FROM setting WHERE key=?") and args and args[0] in SET:
            return self.c.execute("SELECT ?", (SET[args[0]],))
        return self.c.execute(sql, args)


app = Flask("live1198")
bp = Blueprint("live1198", __name__)
LS.attach(bp, FinStub)
app.register_blueprint(bp)
cl = app.test_client()
bad = []


def gate(what, ok, detail=""):
    print("   %-74s %s%s" % (what, "ok" if ok else "RED", ("  " + detail) if detail else ""))
    if not ok:
        bad.append(what)


c = sqlite3.connect(COPY)
# 1. the shapes the pages rely on, from the data
comp = c.execute("SELECT company, COUNT(*) FROM bills WHERE cancelled=0 AND bill_date>='2026-04-01' GROUP BY company"
                 " ORDER BY 2 DESC").fetchall()
print("   companies billed since 01-Apr-2026: " + " . ".join("%s %d -> %s" % (k or "(blank)", n, LS.klass(k))
                                                             for k, n in comp))
cls = set(LS.klass(k) for k, _n in comp)
gate("[a] Labmate's companies read as Ayushman, TPA and DTH PAID", {"ayushman", "tpa", "dth_paid"} <= cls,
     ",".join(sorted(cls)))
n_all, n_iso = c.execute("SELECT COUNT(*), SUM(bill_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]') FROM bills"
                         " WHERE cancelled=0").fetchone()
gate("[b] bill dates are ISO days", n_all and n_iso / float(n_all) >= 0.99, "%s of %s" % (n_iso, n_all))
paid = [(o, d) for (k, o, d) in c.execute("SELECT company, oth_refno, bill_date FROM bills WHERE cancelled=0 AND"
                                          " bill_date>='2026-11-01'") if LS.klass(k) == "dth_paid"]
by_pat = sum(1 for o, _d in paid if o and LS.RCPT_RE.search(o))
bare = sum(1 for o, _d in paid if LS.receipt_of(o) and not LS.RCPT_RE.search(o))
none = [o for o, _d in paid if not LS.receipt_of(o)]


def shape(o):
    s = ("%s" % (o or "")).strip().upper()
    if not s:
        return "(blank)"
    s = re.sub(r"\d+", "9", s)
    return s[:20]


print("   DTH PAID bills since 01-Nov-2026: %d -- receipt by pattern %d . bare number %d . none %d" % (
    len(paid), by_pat, bare, len(none)))
print("   shapes with no receipt read: " + " . ".join("%s %d" % x for x in collections.Counter(
    shape(o) for o in none).most_common(10)))
gate("[c] the receipt reading finds receipts on the DTH PAID bills", len(paid) == 0 or (by_pat + bare) > 0,
     "%d of %d" % (by_pat + bare, len(paid)))
ad = c.execute("SELECT COUNT(*) FROM admissions_labmate WHERE class IN ('ayushman','tpa')").fetchone()[0]
gate("[d] admissions_labmate holds Ayushman/TPA IPDs", ad > 0, str(ad))
# 2. what the staff list would ask on the first morning (counts)
SET.update({"lab.staff.on": "1"})
it = LS.items(c)
print("   first morning: " + " . ".join("%s %d" % (k, len(it[k])) for k in (
    "receipt", "receipt_old", "ipd", "ipd_old", "uhid", "open7", "register", "company")) +
    " . uhid waiting %d" % it.get("uhid_waiting", 0))
gate("[e] the list is not a flood (new lines today <= 60)", sum(len(it[k]) for k in ("receipt", "ipd", "uhid", "open7",
                                                                                      "register", "company")) <= 60)
# 3. every page drawn, the owner and a staff login
pages = ["/finance/lab/subah", "/finance/lab/subah?batch=receipt", "/finance/lab/subah?batch=ipd",
         "/finance/lab/subah/discharge", "/finance/lab/fix"]
opn = LS.open_ipds(c)
print("   open Ayushman/TPA IPDs for discharge: %d" % len(opn))
if opn:
    pages.append("/finance/lab/subah/discharge/ipd?ipd=%s&fy=%s" % (opn[0]["ipd"], opn[0]["fy"]))
for p in pages:
    r = cl.get(p)
    gate("[f] owner: %s" % p.split("?")[0][-34:] + ("?" + p.split("?")[1][:16] if "?" in p else ""),
         r.status_code == 200, str(r.status_code))
WHO["user"] = "sukhveer"
gate("[g] Sukhveer admitted while on; the owner's page refused him", cl.get("/finance/lab/subah").status_code == 200
     and cl.get("/finance/lab/fix").status_code == 403)
SET["lab.staff.on"] = "0"
gate("[h] with the switch off (as installed) the staff are refused", cl.get("/finance/lab/subah").status_code == 403)
SET["lab.staff.on"] = "1"
# 4. one discharge stamped and cancelled -- ON THE COPY
if opn:
    r = cl.post("/finance/lab/subah/api", json={"a": "discharge", "ipd": opn[0]["ipd"], "fy": opn[0]["fy"],
                                                 "dod": LS.today()})
    row = c.execute("SELECT id, stamp_fy, stamp_no FROM lab_discharge ORDER BY id DESC LIMIT 1").fetchone()
    r2 = cl.post("/finance/lab/subah/api", json={"a": "cancel", "id": row[0] if row else 0})
    gate("[i] a discharge stamped on the copy (%s no. %s) and cancelled" % (row[1] if row else "-", row[2] if row else
                                                                           "-"), r.status_code == 200 and
         r2.status_code == 200 and row is not None)
else:
    print("   [i] no open IPD on the copy -- the stamp is proven by the walk only")
c.close()
# 5. the logins (names only)
try:
    us = json.load(open("/root/portal/clinic_users.json")).get("users", {})
    for u in sorted(LS.staff_logins()):
        print("   login %-10s %s" % (u, "exists" if u in us else "NOT FOUND -- the owner adds it on the users page"))
except Exception as ex:                                                # noqa: BLE001
    print("   logins: the store could not be read (%s)" % type(ex).__name__)
os.remove(COPY)
for x in ("-wal", "-shm"):
    if os.path.exists(COPY + x):
        os.remove(COPY + x)
if bad:
    print("LIVE RED: " + "; ".join(bad))
    sys.exit(1)
print("LIVE GREEN")
