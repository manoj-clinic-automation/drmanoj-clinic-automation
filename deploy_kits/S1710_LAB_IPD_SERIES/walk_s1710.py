#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1710.py -- S1710_LAB_IPD_SERIES (NK Pathology, session 810). usage: walk_s1710.py <folder with the files to judge> <folder of the live files>
Made-up lab.db and finance.db in a temp folder; the clock fixed at 29-Dec-2026 14:00 IST. Prints WALK n/n and CONTROL red|green
(the control: the live folder -- lab_door without the mount, so the old warning and no list)."""
import datetime as dt
import importlib
import os
import sqlite3
import sys
import tempfile


def run(code_dir, label):
    tmp = tempfile.mkdtemp(prefix="w1710_")
    os.environ["LAB_DB"] = os.path.join(tmp, "lab.db")
    os.environ["LAB_HOME"] = tmp
    fin = os.path.join(tmp, "finance.db")
    f = sqlite3.connect(fin)
    f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT)")
    f.execute("INSERT INTO setting VALUES ('lab.journey.since','2026-12-10')")
    f.commit()
    f.close()
    os.environ["FIN_DB"] = fin
    for m in [m for m in list(sys.modules) if m.startswith("lab_") or m in ("bhawna_home", "staff_home", "home_foot")]:
        del sys.modules[m]
    sys.path.insert(0, code_dir)
    import lab_journey as J
    J.FIN_DB = fin
    J.LAB_DB = os.environ["LAB_DB"]
    open(J.LAB_DB, "a").close()
    fixed = dt.datetime(2026, 12, 29, 14, 0, tzinfo=dt.timezone(dt.timedelta(hours=5, minutes=30)))
    J.now = lambda: fixed
    c = J.con()
    c.execute("CREATE TABLE IF NOT EXISTS bills (source TEXT, refno TEXT, bill_date TEXT, fy TEXT, srlno TEXT, name TEXT, company TEXT, refby TEXT, req_no TEXT,"
              " ipd_no TEXT, oth_refno TEXT, cancelled INTEGER, PRIMARY KEY (source, refno))")
    sid = [0]

    def sample(day, ipd, kind="dth_ayushman", lab_no=1):
        c.execute("INSERT INTO lab_sample (machine, day, series, lab_no, kind, ipd_no, at, who) VALUES ('m',?, 'd', ?, ?, ?, ?, 'w')",
                  (day, lab_no, kind, str(ipd), day + " 10:00:00"))
        return c.execute("SELECT last_insert_rowid()").fetchone()[0]
    bn = [0]

    def bill(day, ipd, co="DTH AYUSHMAN", srl="5"):
        bn[0] += 1
        ref = "%s%04d" % (day.replace("-", "")[2:], bn[0])
        c.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, ipd_no, cancelled) VALUES ('labpc',?,?,?,?,?,?,0)",
                  (ref, day + " 10:00:00", srl, "P %d" % bn[0], co, str(ipd)))
        return "labpc|" + ref
    n = 5800
    d = dt.date(2026, 12, 1)
    while d <= dt.date(2026, 12, 28):
        for _i in range(3):
            n += 8
            if _i == 0:
                sample(d.isoformat(), n)
            bill(d.isoformat(), n)
        d += dt.timedelta(days=1)
    top_expect = n
    bill("2026-02-10", 4372)                                     # last financial year's 4372: must not vouch
    sample("2026-12-20", 6100)
    s_b = sample("2026-12-28", 6100, lab_no=3)                   # B: an admitted patient, seen on 20-Dec
    s_a = sample("2026-12-27", 4372, lab_no=11)                  # A: the 27-Dec case
    b_c = bill("2026-12-28", 9999, srl="12")                     # C: Labmate, far ahead
    s_e = sample("2026-12-26", 4100, lab_no=4)                   # E: entry + its own bill, same wrong number
    b_e = bill("2026-12-26", 4100, srl="4")
    J.has(c, "lab_match") and c.execute("INSERT INTO lab_match (sample_id, bkey, state) VALUES (?,?, 'matched')", (s_e, b_e))
    sample("2026-12-15", 4000)
    s_f = sample("2026-12-28", 4000, lab_no=6)                   # F: seen on 15-Dec this year
    bill("2026-12-28", 100, srl="8001")                          # G: bulk sugar
    bill("2026-12-28", 3000, co="DTH OPD", srl="9")              # H: OPD
    c.commit()
    res = []
    ok = lambda name, cond: res.append((name, bool(cond)))       # noqa: E731
    old_warn = J.ipd_warning
    import lab_door                                              # noqa: F401 -- mounts everything on its blueprint, as the box does
    try:
        Q = importlib.import_module("lab_ipdseq")
    except ImportError:
        Q = None
    ok("lab_door mounted lab_ipdseq without a fault", Q is not None and getattr(lab_door, "S1710_FAILED", "x") is None)
    if Q is None:
        return res
    ok("the warning is re-bound", J.ipd_warning is Q.ipd_warning)
    ok("the old warning missed 4371 when last year had it", (c.execute("INSERT INTO bills (source, refno, bill_date, srlno, name, company, ipd_no, cancelled) VALUES ('labpc','old4371','2026-01-05 10:00:00','5','x','DTH AYUSHMAN','4371',0)") and False) or old_warn(c, "4371") is None)
    ok("the series top is %d" % top_expect, Q.top_of(c, "2026-12-29") == top_expect)
    w = J.ipd_warning(c, "4371")
    ok("at entry 4371 (never seen) is warned, the series named", bool(w) and "4371" in w and str(top_expect) in w)
    ok("at entry 4372 again (seen on 27-Dec) is quiet -- the list keeps the 27-Dec one", J.ipd_warning(c, "4372") is None)
    ok("at entry a number in the series is quiet", J.ipd_warning(c, str(top_expect - 3)) is None and J.ipd_warning(c, str(top_expect + 120)) is None)
    ok("at entry a number far ahead is warned", bool(J.ipd_warning(c, str(top_expect + 200))))
    ok("at entry an admitted patient's number is quiet", J.ipd_warning(c, "6100") is None)
    xs = Q.items(c)
    keys = dict((x["ipd"], x) for x in xs)
    ok("A (4372, 27-Dec, reception) is on the list, behind", 4372 in keys and keys[4372]["why"] == "behind" and keys[4372]["where"] == "entry" and str(keys[4372]["lab_no"]) == "11")
    ok("B (6100, seen 20-Dec) is not", 6100 not in keys)
    ok("C (9999, Labmate) is on the list, ahead", 9999 in keys and keys[9999]["why"] == "ahead" and keys[9999]["where"] == "labmate" and keys[9999]["lab_no"] == "12")
    ok("E (entry and its own bill, 4100) is ONE line", sum(1 for x in xs if x["ipd"] == 4100) == 1)
    ok("F (4000, seen 15-Dec) is not", 4000 not in keys)
    ok("G (bulk sugar) and H (OPD) are not", 100 not in keys and 3000 not in keys)
    ok("nothing before the list's 7 days", all(x["day"] >= "2026-12-23" for x in xs))
    Q.ensure(c)
    c.execute("INSERT INTO lab_ipdseq_ok (key, ipd, day, who, at) VALUES (?,?,?,?,?)", (keys[4372]["key"], "4372", "2026-12-27", "w", "x"))
    c.commit()
    ok("said right: the line goes", 4372 not in dict((x["ipd"], 1) for x in Q.items(c)))
    c.execute("UPDATE lab_sample SET ipd_no='6410' WHERE id=?", (s_a,))
    c.execute("DELETE FROM lab_ipdseq_ok")
    c.commit()
    ok("corrected in the entry: the line goes by itself", 4372 not in dict((x["ipd"], 1) for x in Q.items(c)))
    os.makedirs(os.path.dirname(Q.OFF), exist_ok=True)
    open(Q.OFF, "w").close()
    ok("off: the old warning answers", J.ipd_warning(c, "4372") == old_warn(c, "4372"))
    os.remove(Q.OFF)
    # the pages
    import flask
    import lab_staff as LS
    import lab_journey_web as W
    LS.user = lambda: "manoj"
    LS.is_owner = lambda u=None: True
    W.may_rec = W.may_lab = W.may_desk = lambda u: True
    app = flask.Flask("w1710")
    bp = flask.Blueprint("w", "w1710")

    @bp.route("/finance/lab/pending")
    def p1():
        return "<html><div class='bd'>x</div></html>"

    @bp.route("/finance/lab/me")
    def p2():
        return "<html><main>y</main></html>"
    Q.attach(bp)
    app.register_blueprint(bp)
    cl = app.test_client()
    t1 = cl.get("/finance/lab/pending").get_data(as_text=True)
    t2 = cl.get("/finance/lab/me").get_data(as_text=True)
    ok("the lab's page carries the list in Hindi", "IPD नंबर क्रम से बाहर" in t1 and "9999" in t1)
    ok("his page carries it in English", "IPD number out of the series" in t2 and "9999" in t2)
    k = next(x["key"] for x in Q.items(c) if x["ipd"] == 9999)
    r = cl.post(Q.DO, json={"a": "ok", "k": k})
    ok("'It is right' saves, and the line goes", r.status_code == 200 and r.get_json().get("ok") and 9999 not in [x["ipd"] for x in Q.items(c)])
    ok("an unknown key is refused", cl.post(Q.DO, json={"a": "ok", "k": "zz"}).status_code == 400)
    c.close()
    return res


if __name__ == "__main__":
    new, live = sys.argv[1], sys.argv[2]
    r = run(new, "new")
    for n_, g in r:
        if not g:
            print("RED", n_)
    print("WALK %d/%d" % (sum(g for _, g in r), len(r)))
    sys.path = [p for p in sys.path if p != new]
    c = run(live, "live")
    print("CONTROL %s" % ("green" if c and all(g for _, g in c) else "red"))
