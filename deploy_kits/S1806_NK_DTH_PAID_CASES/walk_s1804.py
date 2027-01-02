#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1804.py <to> <live> -- S1804. Made-up data (walk_s1643's own), the real DTH page: balance and discount of a cash patient, the balance received later. With the old file: red."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "walk_s1643.py"), encoding="utf-8").read()
exec(compile(src[:src.index("\ndef u01():")], "walk_s1643_setup", "exec"))  # noqa: S102 -- the made-up lab and the real pages
D = "/finance/lab/dth"
sett("lab.dth.logins", "sandeep,surendra,ranjit,vikky")


def api(u="sandeep", **k):
    WHO["user"] = u
    r = cl.post("/finance/lab/c/api", json=k)
    return r.status_code, r.get_json(silent=True) or {}


def sv(u="sandeep", **k):
    return api(u, a="dth_save", **k)[1]


def eid(col, v):
    return q("SELECT id, amt, dbal, ddisc FROM lab_collect WHERE %s=? ORDER BY id DESC LIMIT 1" % col, v)[0]


def pg(t="opd", u="sandeep"):
    return raw(u, D + "?t=" + t)[1]


def keep(n, h):
    if os.environ.get("KEEP_HTML"):
        open(os.path.join(os.environ["KEEP_HTML"], n + ".html"), "w", encoding="utf-8").write(h)


def b01():
    """OPD and IPD paid have the balance and discount boxes, for all four DTH logins; Ayushman, TPA and NK's own patients do not"""
    o = {(u, t): (lambda h: h.count("id='db'") + h.count("id='dx'"))(pg(t, u)) for u in ("sandeep", "surendra", "ranjit", "vikky") for t in ("opd", "ipd", "ayushman", "tpa", "nk")}
    return all(v == (2 if t in ("opd", "ipd") else 0) for (_u, t), v in o.items()), o


def b02():
    """amount, balance and discount saved at once, no question; the list shows all three"""
    r = sv(kind="dth_opd", slip="7721", receipt="2401", amt="1000", bal="500", disc="1,00")
    h = text(pg())
    return r.get("ok") and eid("slip_no", "7721")[1:] == (1000, 500, 100) and "R-2401 · ₹1,000 · Balance ₹500 · Discount ₹100" in h and "बाकी पैसा · 1 · ₹500" in h, (r, h[-500:])


def b03():
    """everything still due, or all let off: no receipt is asked for; nothing at all written still asks"""
    a, b, d = sv(kind="dth_opd", slip="7722", bal="700"), sv(kind="dth_opd", slip="7723", disc="300"), sv(kind="dth_opd", slip="7724")
    return a.get("ok") and b.get("ok") and "Balance में लिखें" in d.get("warn", ""), (a, b, d)


def b04():
    """the balance taken in two parts, the last with a discount: what is left goes down and the line closes"""
    i = eid("slip_no", "7721")[0]
    x = [api(a="dth_rcv", id=i, receipt="2402", amt="200")[1], text(pg()), api("surendra", a="dth_rcv", id=i, receipt="2403", amt="250", disc="50")[1], text(pg())]
    return x[0].get("ok") and "बाकी ₹300" in x[1] and x[2].get("ok") and "बाकी पूरा" in x[3] and "Balance मिला" in x[3], x


def b05():
    """more than what is due, nothing, a word, or a finished one: refused"""
    i, j = eid("slip_no", "7722")[0], eid("slip_no", "7721")[0]
    n = q("SELECT COUNT(*) FROM lab_dth_rcv")
    x = [api(a="dth_rcv", id=i, receipt="2410", amt="701"), api(a="dth_rcv", id=i, receipt="2410"), api(a="dth_rcv", id=i, receipt="2410", amt="abc"), api(a="dth_rcv", id=i, receipt="2410", amt="600", disc="101"),
         api(a="dth_rcv", id=j, receipt="2410", amt="1"), api(a="dth_rcv", id=99999, amt="1")]
    y = sv(kind="dth_opd", slip="7725", receipt="2411", amt="10", bal="x", confirm=1)
    return all(k[0] == 400 for k in x) and y.get("error") and n == q("SELECT COUNT(*) FROM lab_dth_rcv"), (x, y)


def b06():
    """a receipt already used is asked about, at the entry and at the balance; one left empty too"""
    i = eid("slip_no", "7722")[0]
    a, b, d = api(a="dth_rcv", id=i, receipt="2401", amt="100")[1], api(a="dth_rcv", id=i, amt="100")[1], sv(kind="dth_opd", slip="7726", receipt="2402", amt="100")
    return "रसीद 2401 पहले से" in a.get("warn", "") and "रसीद नं. नहीं" in b.get("warn", "") and "रसीद 2402 पहले से" in d.get("warn", ""), (a, b, d)


def b07():
    """taken by mistake: undone by the one who entered it, the same day; not by another, not by reception"""
    i = eid("slip_no", "7722")[0]
    api(a="dth_rcv", id=i, receipt="2420", amt="700")
    k = q("SELECT MAX(id) FROM lab_dth_rcv")[0][0]
    no = [api(u, a="dth_rcv_x", id=k)[0] for u in ("surendra", "shivani", "sukhveer", "")]
    no2 = api("shivani", a="dth_rcv", id=i, amt="1")[0]
    y = api(a="dth_rcv_x", id=k)[1]
    return no == [400, 403, 403, 403] and no2 == 403 and y.get("ok") and "बाकी ₹700" in text(pg()), (no, no2, y)


def b08():
    """IPD paid too; an entry taken back takes its balance along"""
    sv(kind="dth_ipd", ipd="6102", receipt="2430", amt="600", bal="250", confirm=1)
    h = pg("ipd")
    keep("bal_ipd", h)
    i = eid("ipd_no", "6102")[0]
    a = "बाकी ₹250" in text(h)
    api(a="cancel", id=i)
    return a and "बाकी ₹250" not in text(pg("ipd")), text(h)[-500:]


def b09():
    """Ayushman and TPA: a balance or discount sent is not kept, and the section is not there"""
    r = sv(kind="dth_ayushman", ipd="6101", bal="500", disc="5", confirm=1)
    return r.get("ok") and eid("ipd_no", "6101")[1:] == (None, None, None) and "बाकी पैसा" not in pg("ayushman"), r


for k_ in sorted(x for x in globals() if re.match(r"b\d\d$", x)):
    safe(k_ + " " + (globals()[k_].__doc__ or "").split("\n")[0][:150], globals()[k_])
print("WALK %d/%d" % (sum(RES), len(RES)))
