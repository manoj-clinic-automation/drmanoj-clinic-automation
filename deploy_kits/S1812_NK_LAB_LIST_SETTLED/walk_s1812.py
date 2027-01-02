#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1812.py <to> <live> -- S1812. Made-up data (walk_s1643's own): the lines settled once stay closed, every other line and every new blank slip is listed as before. With the old file: red."""
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "walk_s1643.py"), encoding="utf-8").read()
exec(compile(src[:src.index("\ndef u01():")], "walk_s1643_setup", "exec"))  # noqa: S102 -- the made-up lab and the real pages
import lab_correct as X                                                    # noqa: E402


def entry(kind, lab_no, **k):
    c = J.con()
    try:
        return J.save_sample(c, "shivani", iso(0), kind, str(lab_no), confirm=True, **k)
    finally:
        c.close()


def setb(bk, **k):
    c = sqlite3.connect(os.environ["LAB_DB"])
    for a, v in k.items():
        c.execute("UPDATE bills SET %s=? WHERE refno=?" % a, (v, bk.split("|")[1]))
    c.commit()
    c.close()


def lines():
    c = J.con()
    try:
        J.refresh(c, iso(0))
        c.commit()
        return {x["key"]: (x["ours"], x["lab"]) for x in X.fresh(c)}
    finally:
        c.close()


def settle(cut, most="18"):
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.join(HERE, "settle_s1812.py"), LIVE if not os.path.exists(os.path.join(TO, "lab_correct.py")) else TO, cut, most], stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONPATH=LIVE))
    return r.returncode, r.stdout.decode("utf-8", "replace")


A = bill(0, "10:20", 61, "MADE UP BLANKSLIP", (CBC,), "1 NKP", 100)
entry("lab", 61, slip="8501", cash=100)
B_ = bill(0, "10:21", 62, "MADE UP OTHERSLIP", (CBC,), "1 NKP", 100)
setb(B_, req_no="8599")
entry("lab", 62, slip="8502", cash=100)
R_ = bill(0, "10:22", 63, "MADE UP SHORTRC", (CBC,), "DTH OPD", 100)
setb(R_, req_no="7703", oth_refno="R-3060")
entry("dth_opd", 63, slip="7703", receipt="9")
FIRST = lines()


def c01():
    """the made-up lines are there: a blank slip, another slip, a receipt typed short"""
    return FIRST.get(A + "|slip") == ("8501", "Not entered") and FIRST.get(B_ + "|slip") == ("8502", "8599") and FIRST.get(R_ + "|receipt") == ("R-9", "R-3060"), FIRST


def c02():
    """more lines than he was told of, or lines listed after the cut: nothing is closed"""
    a, b = settle("9999", "1"), settle("2000-01-01 00:00:00")
    return a[0] != 0 and "nothing closed" in a[1] and "slips 0" in b[1] and lines() == FIRST, (a, b)


def c03():
    """settled: the blank slip and the short receipt go and stay gone; the other slip stays; our entry has the full receipt, the old one in its events; Labmate untouched"""
    m = lm_md5()
    r = settle("9999")
    lines()
    x = lines()
    return r[0] == 0 and A + "|slip" not in x and R_ + "|receipt" not in x and B_ + "|slip" in x and q("SELECT receipt_no FROM lab_sample WHERE lab_no LIKE '%63'")[0][0] == "3060" \
        and any('"9"' in (d or "") for d, in q("SELECT detail FROM lab_event WHERE kind='corrected'")) and lm_md5() == m, (r, x)


def c04():
    """a blank slip from now on is listed as before"""
    k = bill(0, "10:30", 64, "MADE UP NEWBLANK", (CBC,), "1 NKP", 100)
    entry("lab", 64, slip="8504", cash=100)
    x = lines()
    return x.get(k + "|slip") == ("8504", "Not entered") and A + "|slip" not in x and q("SELECT COUNT(*) FROM lab_fix_settled")[0][0] == 1, x


def c05():
    """a settled line comes back when Labmate gets another number"""
    setb(A, req_no="8555")
    x = lines()
    setb(A, req_no="8501")
    return x.get(A + "|slip") == ("8501", "8555") and A + "|slip" not in lines() and q("SELECT COUNT(*) FROM lab_fix_settled")[0][0] == 1, x


for k_ in sorted(x for x in globals() if re.match(r"c\d\d$", x)):
    safe(k_ + " " + (globals()[k_].__doc__ or "").split("\n")[0][:190], globals()[k_])
print("WALK %d/%d" % (sum(RES), len(RES)))
