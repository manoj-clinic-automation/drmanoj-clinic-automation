#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1809.py <to> <live> -- S1809. Made-up data (walk_s1643's own) in the real pages: the month's DTH Excel, for the owner alone. With the old files: red."""
import io
import os

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "walk_s1643.py"), encoding="utf-8").read()
exec(compile(src[:src.index("\ndef u01():")], "walk_s1643_setup", "exec"))  # noqa: S102 -- the made-up lab and the real pages
from openpyxl import load_workbook                                         # noqa: E402

P = "/finance/lab/dthpay"
NOW = J.today
NEXT = (dt.date(D0.year, D0.month, 28) + dt.timedelta(days=7)).replace(day=3).isoformat()
M = iso(0)[:7]
URL = P + "/excel?m=" + M


def sett(k, v):
    f.execute("INSERT OR REPLACE INTO setting (key, value) VALUES (?,?)", (k, v))
    f.commit()


sett("lab.staff.logins", "ranjit,sukhveer,sandeep,surendra")


LS.con_rw().close()                                                        # the staff's tables, as on the server


def api(**k):
    WHO["user"] = "sandeep"
    return cl.post("/finance/lab/c/api", json=dict(k, a="dth_save", confirm=1)).get_json(silent=True) or {}


def get(u, url=None):
    WHO["user"] = u
    J.today = lambda: NEXT                                                 # the month is over
    try:
        return cl.get(url or URL)
    finally:
        J.today = NOW


def page(u):
    return get(u, P).get_data(as_text=True)


def book():
    r = get("manoj")
    return {s.title: [x for x in s.iter_rows(min_row=2, values_only=True) if any(v is not None for v in x)] for s in load_workbook(io.BytesIO(r.data))}


def setb(bk, **k):
    c = sqlite3.connect(os.environ["LAB_DB"])
    for a, v in k.items():
        c.execute("UPDATE bills SET %s=? WHERE refno=?" % a, (v, bk.split("|")[1]))
    c.commit()
    c.close()


api(kind="dth_ipd", ipd="6401", receipt="3101", amt="600")
bill(0, "10:20", 41, "MADE UP ENTRYPAID", (CBC,), "DTH IPD", 600, "6401")
api(kind="dth_ayushman", ipd="6402")
bill(0, "10:21", 42, "MADE UP ENTRYCREDIT", (CBC,), "1 NKP", 700, "6402")
setb(bill(0, "10:22", 43, "=1+1", (CBC,), "DTH OPD", 800), oth_refno="R-3103")
bill(0, "10:23", 44, "MADE UP NORECEIPT", (CBC,), "DTH OPD", 900)
bill(0, "10:24", 45, "MADE UP NKOWN", (CBC,), "1 NKP", 950)
setb(bill(0, "10:25", 46, "MADE UP TWICE", (CBC,), "DTH OPD", 100), oth_refno="R-3103")


def c01():
    """the owner's page has the button for the finished month; it gives an Excel file named SYSTEM"""
    h, r = page("manoj"), get("manoj")
    if os.environ.get("KEEP_HTML"):
        open(os.path.join(os.environ["KEEP_HTML"], "excel_btn.html"), "w", encoding="utf-8").write(h)
    return "/excel?m=" + M in h and r.status_code == 200 and r.data[:2] == b"PK" and "SYSTEM.xlsx" in r.headers["Content-Disposition"] and "no-store" in r.headers["Cache-Control"], (r.status_code, dict(r.headers))


def c02():
    """no other login sees the button or gets the file"""
    t = {u: (get(u).status_code, "/excel?m=" in page(u)) for u in ("shavez", "bhawna", "sandeep", "sukhveer", "shivani", "vikky", "")}
    o = [get(u, P).status_code for u in ("shavez", "bhawna")]                 # these two have the page itself
    return get("manoj").status_code == 200 and o == [200, 200] and all(a in (302, 401, 403) and not b for a, b in t.values()), (t, o)


def c03():
    """the DTH staff's entry first: an Ayushman sample billed as the lab's own is under CREDIT, and listed to check; the lab's own patient is nowhere"""
    b = book()
    cr = [x for x in b["CREDIT"] if x[4] == "6402"]
    return cr and cr[0][3] == 700 and cr[0][6] == "DTH entry" and any("ENTRYCREDIT" in str(x[1]) and "not DTH" in x[5] for x in b["TO CHECK"]) and "NKOWN" not in str(b), b


def c04():
    """the receipt from the entry, else from Labmate; the FROM column says which; no receipt and a number on two patients are listed"""
    b = book()
    p = {str(x[3]): x for x in b["PAID"]}
    k = [x[5] for x in b["TO CHECK"]]
    return p["MADE UP ENTRYPAID"][2] == "3101" and p["MADE UP ENTRYPAID"][6] == "DTH entry" and p["=1+1"][2] == "3103" and p["=1+1"][6] == "Labmate only" and "No receipt number" in k and "Receipt number on 2 patients" in k, (p, k)


def c05():
    """the totals are the rows' own, and a name like a formula stays a name"""
    r = get("manoj")
    w_ = load_workbook(io.BytesIO(r.data))
    b = book()
    rows = [x for x in b["PAID"] if x[0] != "TOTAL"]
    tot = [x for x in b["PAID"] if x[0] == "TOTAL"][0][1]
    return tot == sum(x[1] for x in rows) >= 2400 and not any(x.data_type == "f" for s in w_ for q_ in s.iter_rows() for x in q_), (tot, rows)


def c06():
    """the running month, a month before December 2026 and a wrong word are refused; nothing is written"""
    k = lambda: hashlib.md5("".join(repr(q("SELECT * FROM %s" % t)) for t in ("lab_collect", "lab_sample", "lab_answer", "lab_event", "bills")).encode()).hexdigest()  # noqa: E731
    a = k()
    s = [get("manoj", P + "/excel?m=" + x).status_code for x in (NEXT[:7], "2026-11", "x", "")]
    return s == [404] * 4 and get("manoj").status_code == 200 and k() == a, s


def c07():
    """a fault in the Excel leaves the page standing"""
    import lab_dthxl as Z
    o, Z.months = Z.months, None
    try:
        r = get("manoj", P)
    finally:
        Z.months = o
    return r.status_code == 200 and "dthxl" not in r.get_data(as_text=True), r.status_code


for k_ in sorted(x for x in globals() if re.match(r"c\d\d$", x)):
    safe(k_ + " " + (globals()[k_].__doc__ or "").split("\n")[0][:190], globals()[k_])
print("WALK %d/%d" % (sum(RES), len(RES)))
