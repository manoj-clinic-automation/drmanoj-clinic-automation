#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1711.py -- S1711_LAB_IPD_SERIES_JUMP (NK Pathology, session 810). usage: walk_s1711.py <folder: the finance files + the lab_ipdseq.py to judge>
The IPD numbers as lab.db held them on 29-Dec (numbers and days only, read by the owner's line at 15:06; no name, no patient): the
hospital's run 3114 -> 4442, the jump 5041 / 6007 / 6108 ..., 4372 a long stay. Clock 29-Dec-2026 15:00 IST. Prints WALK n/n."""
import datetime as dt
import os
import sqlite3
import sys
import tempfile

S = [("12-17", "dth_ayushman", "4372,4407"), ("12-18", "dth_ayushman", "4407"), ("12-18", "dth_ipd", "4407,5049"), ("12-18", "dth_tpa", "5041"), ("12-19", "dth_ipd", "4372"),
     ("12-21", "dth_ipd", "4372,6007"), ("12-22", "dth_ipd", "4372"), ("12-23", "dth_ipd", "6108"), ("12-24", "dth_ayushman", "6187"), ("12-24", "dth_ipd", "6185,4372"),
     ("12-25", "dth_ayushman", "6187"), ("12-25", "dth_ipd", "6276,6276,6252,4372"), ("12-26", "dth_ayushman", "6187"), ("12-26", "dth_ipd", "6327,6326,6252,6327,6327"),
     ("12-27", "dth_ipd", "6326,6327,4372"), ("12-28", "dth_ayushman", "6435"), ("12-28", "dth_ipd", "6276,6327")]
B = [("11-20", "DTH AYUSH", "3114"), ("11-21", "DTH AYUSH", "2694,3183"), ("11-21", "DTH CASHL", "3182"), ("11-23", "DTH AYUSH", "2694,3145,3259"), ("11-25", "DTH AYUSH", "3380,3381,3383"),
     ("11-26", "DTH AYUSH", "3383,3383,3455"), ("11-28", "DTH AYUSH", "3475,3258"), ("11-28", "DTH IPD", "3557"), ("11-30", "DTH IPD", "3666,3672"), ("12-01", "DTH AYUSH", "3756,3788,3756"),
     ("12-02", "DTH AYUSH", "3675"), ("12-03", "1 NKP", "3899"), ("12-03", "DTH AYUSH", "3899,3900,3901"), ("12-04", "DTH IPD", "3975"), ("12-05", "DTH AYUSH", "3982"), ("12-06", "DTH AYUSH", "3899"),
     ("12-07", "DTH AYUSH", "3951"), ("12-07", "DTH CASHL", "4049"), ("12-08", "DTH AYUSH", "4084,3900"), ("12-09", "DTH AYUSH", "4106"), ("12-09", "DTH IPD", "4003"), ("12-10", "DTH AYUSH", "4090,4136,4137"),
     ("12-11", "DTH AYUSH", "4187,4136"), ("12-11", "DTH IPD", "4186"), ("12-12", "DTH IPD", "4244,4244"), ("12-13", "DTH AYUSH", "4137"), ("12-13", "DTH IPD", "4244,4303"), ("12-14", "DTH AYUSH", "4137,4311,4294"),
     ("12-14", "DTH IPD", "4251"), ("12-15", "DTH AYUSH", "4372,4372"), ("12-15", "DTH IPD", "4372,4303"), ("12-16", "DTH AYUSH", "4407"), ("12-16", "DTH IPD", "4442,4442"), ("12-17", "DTH AYUSH", "4372,4407"),
     ("12-18", "DTH AYUSH", "4407"), ("12-18", "DTH CASHL", "5041,5049"), ("12-18", "DTH IPD", "4407"), ("12-19", "DTH AYUSH", "4372"), ("12-19", "DTH CASHL", "5041"), ("12-19", "DTH IPD", "4372"),
     ("12-20", "DTH IPD", "4372"), ("12-21", "DTH IPD", "4372,6007"), ("12-22", "DTH IPD", "4372,6108"), ("12-23", "DTH AYUSH", "6118"), ("12-23", "DTH IPD", "6108,4372"), ("12-24", "DTH AYUSH", "6187"),
     ("12-24", "DTH IPD", "6185,4372,6185"), ("12-25", "DTH AYUSH", "6187"), ("12-25", "DTH IPD", "6252,4372,6276,6276"), ("12-26", "1 NKP", "6187,6327"), ("12-26", "DTH IPD", "6326,6252,6327,6327"),
     ("12-27", "DTH IPD", "6326,6327"), ("12-28", "DTH AYUSH", "6435"), ("12-28", "DTH IPD", "6276,6436,6327")]


def main(code):
    tmp = tempfile.mkdtemp(prefix="w1711_")
    os.environ["LAB_DB"] = os.path.join(tmp, "lab.db")
    os.environ["LAB_HOME"] = tmp
    fin = os.path.join(tmp, "finance.db")
    f = sqlite3.connect(fin)
    f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT)")
    f.execute("INSERT INTO setting VALUES ('lab.journey.since','2026-12-10')")
    f.commit()
    f.close()
    sys.path.insert(0, code)
    import lab_journey as J
    J.FIN_DB, J.LAB_DB = fin, os.environ["LAB_DB"]
    open(J.LAB_DB, "a").close()
    fixed = dt.datetime(2026, 12, 29, 15, 0, tzinfo=dt.timezone(dt.timedelta(hours=5, minutes=30)))
    J.now = lambda: fixed
    c = J.con()
    c.execute("CREATE TABLE IF NOT EXISTS bills (source TEXT, refno TEXT, bill_date TEXT, fy TEXT, srlno TEXT, name TEXT, company TEXT, refby TEXT, req_no TEXT,"
              " ipd_no TEXT, oth_refno TEXT, cancelled INTEGER, PRIMARY KEY (source, refno))")
    n = [0]
    for md, kind, xs in S:
        for x in xs.split(","):
            n[0] += 1
            c.execute("INSERT INTO lab_sample (machine, day, series, lab_no, kind, ipd_no, at, who) VALUES ('m',?, 'd', ?, ?, ?, ?, 'w')", ("2026-" + md, n[0], kind, x, "2026-%s 10:00:00" % md))
    for md, co, xs in B:
        for x in xs.split(","):
            n[0] += 1
            c.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, ipd_no, cancelled) VALUES ('labpc',?,?,?,?,?,?,0)",
                      ("r%d" % n[0], "2026-%s 10:00:00" % md, str(n[0] % 60 + 1), "P", co.replace("CASHL", "CASHLESS").replace("AYUSH", "AYUSHMAN"), x))
    c.commit()
    import lab_ipdseq as Q
    res = []
    ok = lambda name, cond: res.append((name, bool(cond)))       # noqa: E731
    import inspect
    if "now_top" not in inspect.signature(Q.judge).parameters:
        return [("judge takes today's series (S1711)", False)] + [("the list is empty", Q.items(c) == [])]
    xs = Q.items(c)
    ok("the list on 29-Dec as the data stood is EMPTY (got %s)" % [(x["ipd"], x["day"]) for x in xs], xs == [])
    ok("today's series top is 6435/6436", Q.top_of(c, "2026-12-29") in (6435, 6436))
    ok("6108 of 23-Dec is no longer ahead", Q.judge(c, 6108, "2026-12-23", None, Q.top_of(c, "2026-12-29")) is None)
    ok("on 21-Dec, without today's series, 6007 was ahead (the jump's first number)", (Q.judge(c, 6007, "2026-12-21") or (0, ""))[1] == "ahead")
    ok("4372 of 27-Dec (a long stay) is not behind", Q.judge(c, 4372, "2026-12-27", None, Q.top_of(c, "2026-12-29")) is None)
    c.execute("INSERT INTO lab_sample (machine, day, series, lab_no, kind, ipd_no, at, who) VALUES ('m','2026-12-28','d','40','dth_ipd','4200','2026-12-28 11:00:00','w')")
    c.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, ipd_no, cancelled) VALUES ('labpc','x9','2026-12-28 11:00:00','41','P','DTH IPD','9999',0)")
    c.commit()
    xs = dict((x["ipd"], x) for x in Q.items(c))
    ok("a never-seen 4200 on 28-Dec is listed, behind", 4200 in xs and xs[4200]["why"] == "behind")
    ok("a 9999 on 28-Dec is listed, ahead", 9999 in xs and xs[9999]["why"] == "ahead")
    ok("nothing else is listed", set(xs) == {4200, 9999})
    ok("at entry 6500 is quiet", J.ipd_warning(c, "6500") is None or Q.ipd_warning(c, "6500") is None)
    ok("at entry 7000 warns", bool(Q.ipd_warning(c, "7000")))
    ok("at entry 4371 warns", bool(Q.ipd_warning(c, "4371")))
    ok("at entry 4372 (a long stay) is quiet", Q.ipd_warning(c, "4372") is None)
    return res


if __name__ == "__main__":
    r = main(sys.argv[1])
    for n_, g in r:
        if not g:
            print("RED", n_)
    print("WALK %d/%d" % (sum(g for _, g in r), len(r)))
