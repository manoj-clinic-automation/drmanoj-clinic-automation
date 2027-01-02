#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1803.py <to> <live> -- S1803. Made-up data (walk_s1643's own), the real pages and taps as each login: a DTH entry against Labmate (company, no bill), the question at the entry, the
open admissions on the discharge tab. With the old files: red."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "walk_s1643.py"), encoding="utf-8").read()
exec(compile(src[:src.index("\ndef u01():")], "walk_s1643_setup", "exec"))  # noqa: S102 -- the made-up lab and the real pages
import lab_correct as X                                                    # noqa: E402

sett("lab.staff.logins", "ranjit,sukhveer,sandeep,surendra")
sett("lab.dth.logins", "sandeep,surendra,ranjit,vikky")
sett("lab.dthdis.on", "1")
FIX0 = FIX
PEND, FIXDO, DIS = X.LAB, X.DO, "/finance/lab/dth/discharge"


def at(h, mi=0):
    global FIX
    FIX = FIX0.replace(hour=h, minute=mi)


def sv(u="sandeep", **k):
    WHO["user"] = u
    return cl.post("/finance/lab/c/api", json=dict({"a": "dth_save"}, **k)).get_json(silent=True) or {}


def fx(u, **j):
    WHO["user"] = u
    r = cl.post(FIXDO, json=j)
    return r.status_code, r.get_json(silent=True) or {}


def lines():
    c = J.con()
    try:
        return {x["key"]: x for x in X.fresh(c) if x["kind"] in ("co", "nobill")}
    finally:
        c.close()


def ent(ipd):
    return q("SELECT id, kind, state, ipd_no, bkey FROM lab_collect WHERE ipd_no=? ORDER BY id DESC LIMIT 1", ipd)[0]


def setco(bk, co):
    c = sqlite3.connect(os.environ["LAB_DB"])
    c.execute("UPDATE bills SET company=? WHERE refno=?", (co, bk.split("|")[1]))
    c.commit()
    c.close()


def keep(n, h):
    if os.environ.get("KEEP_HTML"):
        open(os.path.join(os.environ["KEEP_HTML"], n + ".html"), "w", encoding="utf-8").write(h)


def s01():
    """entered Ayushman, billed under NK's own company: on the lab's list, for sukhveer; gone by itself once Labmate is put right"""
    at(10)
    r = sv(kind="dth_ayushman", ipd="6201", confirm=1)
    B["co"] = bill(0, "10:20", 41, "MADE UP COMPANY", (CBC,), "1 NKP", 600, "6201")
    a = lines()
    h = text(raw("sukhveer", PEND)[1])
    no = "Labmate is right" not in h
    setco(B["co"], "DTH AYUSHMAN")
    b = lines()
    k = B["co"] + "|co"
    return r.get("ok") and k in a and a[k]["ours"] == "Ayushman · IPD 6201" and a[k]["lab"] == "1 NKP" and "DTH entry Ayushman · IPD 6201 Labmate 1 NKP" in h and no and k not in b, (r, a, b, h[:300])


def s02():
    """the right company, or a bill of Rs 0: no line"""
    at(10)
    sv(kind="dth_tpa", ipd="6202", confirm=1)
    bill(0, "10:25", 42, "MADE UP RIGHT", (CBC,), "DTH CASHLESS", 700, "6202")
    sv(kind="dth_ipd", ipd="6203", confirm=1)
    bill(0, "10:26", 43, "MADE UP FREE", (CBC,), "1 NKP", 0, "6203")
    a = lines()
    return not [x for x in a.values() if "6202" in x["ours"] or "6203" in x["ours"]], a


def s03():
    """no bill: nothing before three hours, then a line; gone when the bill comes"""
    at(10)
    sv(kind="dth_ayushman", ipd="6301", confirm=1)
    at(12, 50)
    a = lines()
    at(13, 5)
    b = lines()
    k = "entry|%d|nobill" % ent("6301")[0]
    h = text(raw("sukhveer", PEND)[1])
    bill(0, "13:06", 44, "MADE UP LATE", (CBC,), "DTH AYUSHMAN", 800, "6301")
    d = lines()
    return k not in a and k in b and b[k]["lab"] == "No bill" and "dth sample without a bill" in h.lower() and k not in d, (a, b, d, h[:300])


def s04():
    """an IPD one digit off: the patient is named, one tap by the lab joins them and corrects the number; not by the DTH-only or reception's login"""
    at(10)
    sv(kind="dth_ayushman", ipd="6404", confirm=1)
    bk = bill(0, "10:30", 45, "MADE UP ONEDIGIT", (CBC,), "DTH AYUSHMAN", 900, "6405")
    at(13, 30)
    a = lines()
    e = ent("6404")
    k = "entry|%d|nobill" % e[0]
    p = raw("sukhveer", PEND)[1]
    keep("fix_lab", p)
    h = text(p)
    no = [fx(u, a="same", k=k)[0] for u in ("shivani", "vikky", "")]
    y = fx("sukhveer", a="same", k=k)
    z = ent("6405")
    return a[k]["lab"] == "IPD 6405?" and "Made up onedigit".lower() in h.lower() and "Yes, it is IPD 6405" in h and no == [403] * 3 and y[1].get("ok") and z[0] == e[0] and z[2] == "arrived" and z[4] == bk and k not in lines(), (a.get(k), no, y, z, h[:300])


def s05():
    """'No such sample came': the entry is taken back, with who; nothing else on the list changes"""
    at(10)
    sv(kind="dth_tpa", ipd="6510", confirm=1)
    at(14)
    k = "entry|%d|nobill" % ent("6510")[0]
    a = lines()
    y = fx("sukhveer", a="drop", k=k)
    b = lines()
    return k in a and y[1].get("ok") and ent("6510")[2] == "cancelled" and set(a) - set(b) == {k} and q("SELECT who FROM lab_event WHERE kind='dth_no_sample'")[0][0] == "sukhveer", (a, y, b)


def s06():
    """paid at the entry, TPA in Labmate, and the lab says Labmate is right: reception's one tap makes our entry TPA"""
    at(10)
    sv(kind="dth_ipd", ipd="6601", receipt="2201", amt="1500", confirm=1)
    bk = bill(0, "10:40", 46, "MADE UP CHANGED", (CBC,), "DTH CASHLESS", 1500, "6601")
    k = bk + "|co"
    a = lines().get(k)
    r1 = fx("sukhveer", a="right", k=k)
    h = text(raw("shivani", X.REC)[1])
    r2 = fx("shivani", a="ours", k=k)
    return a and a["lab"] == "TPA" and r1[1].get("ok") and "IPD cash · IPD 6601" in h and r2[1].get("ok") and ent("6601")[1] == "dth_tpa" and k not in lines(), (a, r1, r2, ent("6601"), h[:300])


def s07():
    """the entry asks once when an IPD's kind changes, both ways; not for the same kind, not for a new IPD"""
    at(11)
    a = sv(kind="dth_ipd", ipd="6201", receipt="2301", amt="100")
    b = sv(kind="dth_ayushman", ipd="6601")
    d = sv(kind="dth_ayushman", ipd="6201")
    n = sv(kind="dth_tpa", ipd="6203", confirm=1)
    return "अब तक Ayushman में था, अभी IPD paid" in a.get("warn", "") and "अब तक TPA में था, अभी Ayushman" in b.get("warn", "") and "अब तक" not in d.get("warn", "") and n.get("ok"), (a, b, d, n)


def s08():
    """the discharge tab lists the open Ayushman / TPA admissions, each with one tap; a saved one leaves it; a cash patient is not there"""
    at(16, 5)
    bill(3, "10:00", 47, "MADE UP CASHMAN", (CBC,), "DTH IPD", 300, "6130")
    h = raw("sandeep", DIS)[1]
    keep("dis_open", h)
    i = re.findall(r"dopen\('(\d+)'\)", h)
    WHO["user"] = "sandeep"
    r = cl.post(DIS + "/do", json={"a": "save", "ipd": "6105", "dod": iso(0), "slip": "7901", "sure": 1}).get_json()
    i2 = re.findall(r"dopen\('(\d+)'\)", raw("sandeep", DIS)[1])
    return {"6101", "6104", "6105", "6301"} <= set(i) and "6130" not in i and len(i) == len(set(i)) and r.get("ok") and set(i) - set(i2) == {"6105"}, (i, r, i2)


def s09():
    """a fault in the new file leaves the lab's list, the entry and the pages as they were"""
    import lab_dthfix as F
    o, F.look = F.look, None
    try:
        p = [raw(u, x)[0] for u, x in (("sukhveer", PEND), ("sukhveer", X.SUBAH), ("shivani", X.REC), ("sandeep", "/finance/lab/dth"), ("manoj", DIS))]
    finally:
        F.look = o
    return p == [200] * 5 and X.ERR["last"] is None, (p, X.ERR)


def s10():
    """Labmate's own tables are not touched by any of it"""
    a = lm_md5()
    lines(), raw("sukhveer", PEND), raw("sandeep", DIS)
    return a == lm_md5(), a


for k_ in sorted(x for x in globals() if re.match(r"s\d\d$", x)):
    safe(k_ + " " + (globals()[k_].__doc__ or "").split("\n")[0][:170], globals()[k_])
print("WALK %d/%d" % (sum(RES), len(RES)))
