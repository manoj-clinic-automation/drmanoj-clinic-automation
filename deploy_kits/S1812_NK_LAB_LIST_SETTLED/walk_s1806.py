#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1806.py <to> <live> -- S1806. Made-up data (walk_s1643's own), the real pages and taps as each login: a DTH cash patient's money against Labmate, the lab's word and the DTH staff's answer,
the hospital's bill, paid to Ayushman / TPA, the morning list's receipt. With the old files: red."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "walk_s1643.py"), encoding="utf-8").read()
exec(compile(src[:src.index("\ndef u01():")], "walk_s1643_setup", "exec"))  # noqa: S102 -- the made-up lab and the real pages
import lab_correct as X                                                    # noqa: E402

sett("lab.staff.logins", "ranjit,sukhveer,sandeep,surendra")
sett("lab.dth.logins", "sandeep,surendra,ranjit,vikky")
D = "/finance/lab/dth"


def api(u="sandeep", **k):
    WHO["user"] = u
    r = cl.post("/finance/lab/c/api", json=k)
    return r.status_code, r.get_json(silent=True) or {}


def sv(**k):
    return api(a="dth_save", confirm=1, **k)[1]


def fx(u, **j):
    WHO["user"] = u
    r = cl.post(X.DO, json=j)
    return r.status_code, r.get_json(silent=True) or {}


def lines(*kinds):
    c = J.con()
    try:
        return {x["key"]: x for x in X.fresh(c) if x["kind"] in (kinds or ("amt", "rno"))}
    finally:
        c.close()


def ent(ipd):
    return q("SELECT id, kind, receipt_no, amt, dbal, ddisc FROM lab_collect WHERE ipd_no=? ORDER BY id DESC LIMIT 1", ipd)[0]


def setb(bk, **k):
    c = sqlite3.connect(os.environ["LAB_DB"])
    for a, v in k.items():
        c.execute("UPDATE bills SET %s=? WHERE refno=?" % a, (v, bk.split("|")[1]))
    c.commit()
    c.close()


def pg(t="ipd", more=""):
    return raw("sandeep", D + "?t=" + t + more)[1]


def keep(n, h):
    if os.environ.get("KEEP_HTML"):
        open(os.path.join(os.environ["KEEP_HTML"], n + ".html"), "w", encoding="utf-8").write(h)


def c01():
    """the same money: no line, also with a balance, a discount, or one receipt over two samples"""
    sv(kind="dth_ipd", ipd="6201", receipt="3001", amt="600")
    bill(0, "10:20", 41, "MADE UP SAME", (CBC,), "DTH IPD", 600, "6201")
    sv(kind="dth_ipd", ipd="6202", receipt="3002", amt="500", bal="200", disc="100")
    setb(bill(0, "10:21", 42, "MADE UP THREE", (CBC,), "DTH IPD", 700, "6202", gross=800), disc=100)
    sv(kind="dth_ipd", ipd="6203", receipt="3003", amt="900")
    a = bill(0, "10:22", 43, "MADE UP TWICE", (CBC,), "DTH IPD", 500, "6203")
    lines()
    sv(kind="dth_ipd", ipd="6203", receipt="3003", amt="900")
    b = bill(0, "10:23", 44, "MADE UP TWICE", (CRE,), "DTH IPD", 400, "6203")
    return not lines() and a != b and q("SELECT COUNT(*) FROM lab_collect")[0][0] == 4, lines()


def c02():
    """another amount, and a discount Labmate does not have: on the lab's list with both figures; gone when Labmate is put right"""
    sv(kind="dth_ipd", ipd="6301", receipt="3010", amt="1000", bal="250", disc="100")
    k = bill(0, "10:30", 45, "MADE UP AMOUNT", (CBC,), "DTH IPD", 1350, "6301", gross=1350)
    a = lines().get(k + "|amt")
    h = text(raw("sukhveer", X.LAB)[1])
    setb(k, net=1250, disc=100)
    return a and a["ours"] == "₹1,000 + Balance ₹250 · Discount ₹100" and a["lab"] == "₹1,350" and "DTH entry ₹1,000 + Balance ₹250" in h and "Labmate is right" in h and k + "|amt" not in lines(), (a, h[:400])


def c03():
    """'Labmate is right' goes to the DTH page, not to reception; the DTH staff correct their entry and the line closes"""
    sv(kind="dth_ipd", ipd="6302", receipt="3011", amt="700")
    k = bill(0, "10:31", 46, "MADE UP WRONGTYPED", (CBC,), "DTH IPD", 900, "6302") + "|amt"
    lines()
    r = fx("sukhveer", a="right", k=k)
    h = pg()
    keep("paid_ask", h)
    rec = text(raw("shivani", X.REC)[1])
    no = [fx("shivani", a=z, k=k)[0] for z in ("ours", "keep")] + [api(u, a="dth_fix", id=ent("6302")[0], amt="900")[0] for u in ("shivani", "sukhveer", "")]
    y = api(a="dth_fix", id=ent("6302")[0], receipt="3011", amt="900", bal="", disc="")
    return r[1].get("ok") and "लैब पूछ रही है · 1" in text(h) and "WRONGTYPED" in h and "says Labmate is right" not in rec and no == [403] * 5 and y[1].get("ok") and ent("6302")[3] == 900 and k not in lines() and "लैब पूछ रही है" not in pg(), (r, no, y, ent("6302"), k in lines(), rec[:200], text(h)[:500])


def c04():
    """'हमारा सही है': back on the lab's list, saying who checked"""
    sv(kind="dth_ipd", ipd="6303", receipt="3012", amt="800")
    k = bill(0, "10:32", 47, "MADE UP STANDS", (CBC,), "DTH IPD", 850, "6303") + "|amt"
    lines()
    fx("sukhveer", a="right", k=k)
    y = api("surendra", a="dth_stands", id=ent("6303")[0])
    h = text(raw("sukhveer", X.LAB)[1])
    return y[1].get("ok") and "Checked by Surendra: the DTH entry is right" in h and "लैब पूछ रही है" not in pg(), (y, h[:400])


def c05():
    """an OPD receipt number that is another in Labmate is asked; the same one is not"""
    sv(kind="dth_opd", slip="7731", receipt="3020", amt="300")
    k = bill(0, "10:33", 48, "MADE UP OPDONE", (CBC,), "DTH OPD", 300)
    setb(k, req_no="7731", oth_refno="R-3021")
    a = lines()
    setb(k, oth_refno="R-3020")
    return a.get(k + "|rno", {}).get("lab") == "R-3021" and k + "|rno" not in lines(), a


def c06():
    """a balance paid with the hospital's bill: no receipt asked, shown so; a receipt with it is refused"""
    sv(kind="dth_ipd", ipd="6304", bal="1200")
    k = bill(0, "10:34", 49, "MADE UP HOSPITAL", (CBC,), "DTH IPD", 1200, "6304")
    i = ent("6304")[0]
    a = api(a="dth_rcv", id=i, amt="1200", receipt="3030", hosp=1)
    b = api(a="dth_rcv", id=i, amt="1200", hosp=1)
    h = text(pg())
    return a[0] == 400 and b[1].get("ok") and "आज मिला · hospital बिल · ₹1,200" in h and q("SELECT via FROM lab_dth_rcv")[-1][0] == "hospital" and k + "|amt" not in lines(), (a, b, h[-600:])


def c07():
    """paid to Ayushman: the patient's paid money is asked about first; then the entry is Ayushman without money, the old figures kept in the events, and the lab is asked to change Labmate"""
    sv(kind="dth_ipd", ipd="6305", receipt="3040", amt="400")
    k = bill(0, "10:35", 50, "MADE UP CONVERT", (CBC,), "DTH IPD", 400, "6305")
    lines()
    h = pg(more="&conv=6305")
    keep("paid_conv", h)
    i = ent("6305")[0]
    no = [api(u, a="dth_conv", id=i, to="dth_tpa", confirm=1)[0] for u in ("shivani", "sukhveer", "")] + [api(a="dth_conv", id=i, to="lab", confirm=1)[0]]
    a = api(a="dth_conv", id=i, to="dth_ayushman")[1]
    b = api(a="dth_conv", id=i, to="dth_ayushman", confirm=1)[1]
    x = lines("co").get(k + "|co")
    return "Ayushman करें" in text(h) and no == [403, 403, 403, 400] and "₹400 मरीज़ दे चुका" in a.get("warn", "") and b.get("ok") and ent("6305")[1:] == ("dth_ayushman", None, None, None, None) and x and x["ours"].startswith("Ayushman") \
        and "3040" in q("SELECT detail FROM lab_event WHERE kind='dth_conv'")[0][0], (no, a, b, x, ent("6305"))


def c08():
    """all still due: converted at once, and the balance leaves the list"""
    sv(kind="dth_ipd", ipd="6306", bal="900")
    a = "IPD 6306" in text(pg())
    b = api(a="dth_conv", id=ent("6306")[0], to="dth_tpa")[1]
    return a and b.get("ok") and ent("6306")[1] == "dth_tpa" and "बाकी ₹900" not in text(pg()), (a, b)


def c09():
    """the morning list does not ask the receipt the DTH staff wrote, nor of a balance; a paid entry without its number is still asked; the staff's own answer is not overwritten"""
    sv(kind="dth_ipd", ipd="6307", amt="100")
    n = bill(0, "10:36", 51, "MADE UP NONUMBER", (CBC,), "DTH IPD", 100, "6307")
    own = bill(0, "10:37", 52, "MADE UP OWNANSWER", (CBC,), "DTH IPD", 100, "6308")
    c = LS.con_rw()
    LS.answer(c, "bill", own, "receipt", "77", "ranjit", "staff")
    c.commit()
    c.close()
    sv(kind="dth_ipd", ipd="6308", receipt="3051", amt="100")
    lines()
    A = dict((r[0], r[1:]) for r in q("SELECT b.ipd_no, a.value, a.via FROM lab_answer a JOIN bills b ON a.key=b.source||'|'||b.refno WHERE a.field='receipt' ORDER BY a.id"))
    k = len(q("SELECT 1 FROM lab_answer"))
    lines()
    return A.get("6201") == ("3001", "dth") and "6307" not in A and A["6308"] == ("77", "staff") and len(q("SELECT 1 FROM lab_answer")) == k and n, A


def c10():
    """a correction cannot take the balance below what was already received; a word is refused"""
    sv(kind="dth_ipd", ipd="6309", receipt="3060", amt="100", bal="500")
    k = bill(0, "10:38", 53, "MADE UP PARTLY", (CBC,), "DTH IPD", 650, "6309") + "|amt"
    i = ent("6309")[0]
    api(a="dth_rcv", id=i, receipt="3061", amt="300")
    lines()
    fx("sukhveer", a="right", k=k)
    a, b = api(a="dth_fix", id=i, receipt="3060", amt="100", bal="200"), api(a="dth_fix", id=i, receipt="3060", amt="x", bal="550")
    d = api(a="dth_fix", id=i, receipt="3060", amt="100", bal="550")
    return a[0] == 400 and b[0] == 400 and d[1].get("ok") and k not in lines() and "बाकी ₹250" in text(pg()), (a, b, d)


def c11():
    """a fault in the comparison leaves every page standing"""
    import lab_dthfix as F
    o, F.money = F.money, None
    try:
        p = [raw(u, x)[0] for u, x in (("sukhveer", X.LAB), ("sukhveer", X.SUBAH), ("shivani", X.REC), ("sandeep", D), ("vikky", D + "?t=ipd"), ("manoj", D + "?t=ipd"))]
    finally:
        F.money = o
    return p == [200] * 6 and X.ERR["last"] is None and lines(), (p, X.ERR)


for k_ in sorted(x for x in globals() if re.match(r"c\d\d$", x)):
    safe(k_ + " " + (globals()[k_].__doc__ or "").split("\n")[0][:190], globals()[k_])
print("WALK %d/%d" % (sum(RES), len(RES)))
