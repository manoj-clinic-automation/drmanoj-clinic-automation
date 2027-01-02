#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1802.py <to> <live> -- S1802. Made-up data (walk_s1643's own), the real DTH page and its save: the receipt number and the amount of a cash patient. With the old file: red."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "walk_s1643.py"), encoding="utf-8").read()
exec(compile(src[:src.index("\ndef u01():")], "walk_s1643_setup", "exec"))  # noqa: S102 -- the made-up lab and the real pages
D = "/finance/lab/dth"


def sv(u="sandeep", **k):
    WHO["user"] = u
    r = cl.post("/finance/lab/c/api", json=dict({"a": "dth_save"}, **k))
    return r.status_code, r.get_json(silent=True) or {}


def last():
    c = [r[1] for r in q("PRAGMA table_info(lab_collect)")]
    return q("SELECT kind, slip_no, ipd_no, receipt_no, %s, state FROM lab_collect ORDER BY id DESC LIMIT 1" % ("amt" if "amt" in c else "'-'"))[0]


def count():
    return q("SELECT COUNT(*) FROM lab_collect")[0][0]


def r01():
    """OPD and IPD paid have the receipt and the amount, each once; Ayushman, TPA and NK's own patients do not have them"""
    o = {t: raw("sandeep", D + "?t=" + t)[1] for t in ("opd", "ipd", "ayushman", "tpa", "nk")}
    o["-"] = raw("sandeep", D)[1]
    n = {k: (h.count("id='da'"), h.count("id='dr'"), h.count("id='di'"), h.count("id='ds'")) for k, h in o.items()}
    if os.environ.get("KEEP_HTML"):
        for k in ("opd", "ipd"):
            open(os.path.join(os.environ["KEEP_HTML"], "amt_%s.html" % k), "w", encoding="utf-8").write(o[k])
    return n == {"opd": (1, 1, 0, 1), "ipd": (1, 1, 1, 0), "ayushman": (0, 0, 1, 0), "tpa": (0, 0, 1, 0), "nk": (0, 0, 0, 1), "-": (1, 1, 0, 1)}, n


def r02():
    """a full OPD entry is saved at once, with its amount; the list shows both"""
    r = sv(kind="dth_opd", slip="7711", receipt="2101", amt="1,250")
    return r[1].get("ok") and last() == ("dth_opd", "7711", None, "2101", 1250, "here") and "R-2101 · ₹1,250" in text(raw("sandeep", D)[1]), (r, last(), text(raw("sandeep", D)[1])[-400:])


def r03():
    """IPD paid: the receipt and the amount saved"""
    r = sv(kind="dth_ipd", ipd="6102", receipt="2102", amt="600")
    if not r[1].get("ok"):
        r = sv(kind="dth_ipd", ipd="6102", receipt="2102", amt="600", confirm=1)
    return r[1].get("ok") and last()[2:5] == ("6102", "2102", 600) and "R-2102 · ₹600" in text(raw("sandeep", D + "?t=ipd")[1]), (r, last())


def r04():
    """without them it asks once, in one line, and the second Save keeps it"""
    n = count()
    a = sv(kind="dth_opd", slip="7712")
    m = count()
    b = sv(kind="dth_opd", slip="7712", confirm=1)
    return "रसीद नं. और रकम नहीं लिखी" in a[1].get("warn", "") and m == n and b[1].get("ok") and last()[3:5] == (None, None), (a, b, last())


def r05():
    """a receipt number already on another patient is asked about; the same IPD's second sample is not"""
    a = sv(kind="dth_opd", slip="7713", receipt="2102", amt="100")
    b = sv(kind="dth_ipd", ipd="6102", receipt="2102", amt="600")
    return "रसीद 2102 पहले से IPD 6102" in a[1].get("warn", "") and "रसीद 2102 पहले से" not in b[1].get("warn", ""), (a, b)


def r06():
    """an amount that is no number is refused, also on the second Save"""
    n = count()
    x = [sv(kind="dth_opd", slip="7714", receipt="2103", amt=v, confirm=1) for v in ("12a", "-5", "0", "1.5")]
    return all(y[0] == 400 and "रकम" in y[1].get("error", "") for y in x) and count() == n, x


def r07():
    """Ayushman and TPA: saved as before, asked for neither, and an amount sent is not kept"""
    a = sv(kind="dth_ayushman", ipd="6101", confirm=1, amt="500", receipt="9")
    return a[1].get("ok") and last()[0] == "dth_ayushman" and last()[3:5] == (None, None), (a, last())


for k_ in sorted(x for x in globals() if re.match(r"r\d\d$", x)):
    safe(k_ + " " + (globals()[k_].__doc__ or "").split("\n")[0][:150], globals()[k_])
print("WALK %d/%d" % (sum(RES), len(RES)))
