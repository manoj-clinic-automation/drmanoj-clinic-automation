#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1777.py -- S1777_NK_DTH_TREE (NK Pathology, S829, 31-Dec-2026): S1766's walk, then the page to check against paper (W42 on), and that it opens quickly while the lab writes (W61 on), then where every unpaid case stands, on top of the payments page (W64 on), then the system's own confirm and the short list (W75 on). The real pages of $FIN on COPIES of finance.db ($DB) and lab.db ($LABDB), every lab module mounted as on the
server. A made-up statement (made-up names, cases put into the copy) is drawn as a PDF, read by the server's own reader and matched. The files before the kit are the control.
KEEP=<folder>: also writes the pages. Of the real files waiting only numbers are printed, never a name."""
import atexit
import os
import sqlite3
import sys
import time
from urllib.parse import quote

FIN, DB, LABDB, ASSETS, TMP = (os.environ[k] for k in ("FIN", "DB", "LABDB", "ASSETS", "TMP"))
os.makedirs(os.path.join(TMP, "home", "cache", "month"), exist_ok=True)
os.environ.update(FINANCE_DB=DB, FIN_DB=DB, LAB_DB=LABDB, LAB_HOME=os.path.join(TMP, "home"), LAB_ASSETS_DB=ASSETS, ASSETS_DB=ASSETS, FEED_LOCK=os.path.join(TMP, "lock"))
sys.path.insert(0, FIN)
os.chdir(TMP)
R, TOTAL = [], 97


def ok(n, f):
    if os.environ.get("ONLY") and not n.split()[0] in os.environ["ONLY"].split(","):
        return
    try:
        c, why = f()
    except Exception as ex:                                                # noqa: BLE001
        c, why = False, "%s: %s" % (type(ex).__name__, ex)
    R.append(bool(c))
    print(("green " if c else "RED   ") + n + ("" if c else "  " + str(why)[:400]), flush=True)


atexit.register(lambda: print("%d of %d green" % (sum(R), TOTAL)))
from flask import Flask                                                    # noqa: E402

import lab_staff as LS                                                     # noqa: E402

me = {"u": "manoj"}


def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


LS._fin_db = db
LS.user = lambda: me["u"]
import lab_door                                                            # noqa: E402
import lab_dthpay as P                                                     # noqa: E402
import lab_month as LM                                                     # noqa: E402

app = Flask("fin")
lab_door.init(app, db)
cl = app.test_client()
URL = "/finance/lab/dthpay"
try:
    import lab_dthauto as AA
    import lab_dthread as X0
    LATER, X0.LATER = X0.LATER, None                                       # the older checks walk the way by hand, which stays for a statement taken back
except ImportError:
    AA = LATER = None
try:
    import lab_dthtree as TT
except ImportError:
    TT = None
try:
    import lab_dthread as X
except ImportError:
    X = None
e = sqlite3.connect(LABDB, timeout=30)
# this copy only: what the system confirmed on 31-Dec, and the answers and entries since, are put back, so the walk starts where the statements still wait
for q_ in ("UPDATE dthpay_line SET gone_at='walk0' WHERE gone_at IS NULL AND (stmt IS NULL OR stmt IN (SELECT id FROM dthpay_stmt WHERE closed_by='system'))", "UPDATE dthpay_in SET stmt=NULL WHERE stmt IN (SELECT id FROM dthpay_stmt WHERE closed_by='system')",
           "UPDATE dthpay_stmt SET gone_at='walk0' WHERE closed_by='system' AND gone_at IS NULL", "UPDATE dthpay_ask SET gone_at='walk0' WHERE gone_at IS NULL"):
    e.execute(q_)
e.commit()
one = lambda q, *a: e.execute(q, a).fetchone()                             # noqa: E731
act = lambda **k: cl.post(URL + "/in/act", json=k)                         # noqa: E731
MON, NEXT = "2025-02", "2025-03"

# made-up cases: name, admitted, discharged, rupees
CASES = [("ZORAWAR QUILLPEN", "2025-02-03", "2025-02-07", 1850), ("PRAVEENA XYLOPHONE", "2025-02-05", "2025-02-09", 2650), ("OMKAR WAXWING", "2025-02-06", "2025-02-10", 1750),
         ("OMKAR WAXWING", "2025-02-06", "2025-02-10", 1750), ("BHOLA KINGFISHER", "2025-02-08", "2025-02-12", 1400), ("GULAB VORTEX", "2025-02-11", "2025-02-14", 900),
         ("TULSI JACKFRUIT", "2025-02-12", "2025-02-15", 3050), ("TULSI JACKFRUIT", "2024-02-12", "2024-02-15", 3050)]
LINES = [("Zorawar Quillpen", 0, 1850), ("Parveena Xylophone", 1, 2650), ("Omkar Waxwing", 2, 1750), ("Bhola Kingfisher", 4, 900), ("Nobita Umbrella", None, 1300), ("Gulab Vortex", 5, 900), ("Tulsi Jackfruit", 6, 3050)]
dmy = lambda d: "%s.%s.%s" % (d[8:], d[5:7], d[:4])                        # noqa: E731
with app.test_request_context("/"):
    P.ensure(e)
ids = [e.execute("INSERT INTO admissions (fy, scheme, month, name, doa, dod, ipd, amount, source) VALUES (?,?,?,?,?,?,?,?,'excel')", ("2024-25" if a >= "2024-04" else "2023-24", "tpa", b[:7], n, a, b, "Z%d" % (900 + k), v)).lastrowid for k, (n, a, b, v) in enumerate(CASES)]
KEY = ["x%d" % i for i in ids]
# made-up stays for the dates: (name, admitted, discharged, month, rupees, paid in the Excel); then Labmate's admitted list: (IPD, name, first bill, rupees)
MORE = [("FARIDA TRUMPET", "", "", "2024-12", 2200, ""), ("MOHINI LANTERN", "2024-12-20", "2024-12-24", "2024-12", 1750, ""), ("SURAJ PELICAN", "2024-06-10", "2024-06-14", "2024-06", 1600, ""),
        ("SURAJ PELICAN", "2023-12-07", "2023-12-11", "2023-12", 1600, "Feb-24"), ("GITA WALNUT", "", "", "2024-12", 1450, ""), ("HARISH COMPASS", "", "", "2024-12", 700, "")]
MK = ["x%d" % e.execute("INSERT INTO admissions (fy, scheme, month, name, doa, dod, ipd, amount, paid_month, source) VALUES (?,'tpa',?,?,?,?,'',?,?,'excel')", ("2024-25" if m >= "2024-04" else "2023-24", m, n, a, b, v, p)).lastrowid for n, a, b, m, v, p in MORE]
for ipd, n, f, v in (("W881", "FARIDA TRUMPET", "2024-12-05", 2200), ("W882", "GITA WALNUT", "2024-12-12", 1450), ("W883", "HARISH COMPASS", "2024-12-09", 1900)):
    ipd = ipd.replace("W", "9900")
    e.execute("INSERT INTO admissions_labmate (ipd_no, fy, class, companies, first_bill, last_bill, bills, net_total) VALUES (?,'2024-25','tpa','',?,?,1,?)", (ipd, f, f, v))
    e.execute("INSERT INTO bills (source, refno, bill_date, fy, name, ipd_no, cancelled, net) VALUES ('walk',?,?,'2024-25',?,?,0,?)", ("walk" + ipd, f, n, ipd, v))
e.commit()
CS = dict((x["key"], x) for x in P.cases(e))
P.put_line(e, "manoj", CS[KEY[5]], "paid", "2025-01", 900)                 # paid already, elsewhere
e.commit()


def pdf(rows, total, head="TPA PATHOLOGY FEBRUARY 2025"):
    t = [(200, 60, head), (40, 95, "S. No."), (100, 95, "Name of Patient"), (290, 95, "DOA"), (390, 95, "DOD"), (490, 95, "Pathology amt")]
    for k, (n, c, v) in enumerate(rows):
        y, a = 120 + 24 * k, c if isinstance(c, tuple) else CASES[c] if c is not None else ("", "2025-02-20", "2025-02-22", 0)
        t += [(50, y, str(k + 1)), (100, y, n), (290, y, dmy(a[1])), (390, y, dmy(a[2])), (500, y, str(v))]
    y = 120 + 24 * len(rows)
    t += [(390, y, "Total amt"), (500, y, str(total))]
    return draw(t)


def draw(t):
    s = "BT /F1 12 Tf %s ET" % " ".join("1 0 0 1 %d %d Tm (%s) Tj" % (x, 842 - y, w) for x, y, w in t)
    o = ["<</Type/Catalog/Pages 2 0 R>>", "<</Type/Pages/Count 1/Kids[3 0 R]>>", "<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>", "<</Length %d>>stream\n%s\nendstream" % (len(s), s), "<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
    b, at = "%PDF-1.4\n", []
    for i, x in enumerate(o):
        at.append(len(b))
        b += "%d 0 obj\n%s\nendobj\n" % (i + 1, x)
    return (b + "xref\n0 6\n0000000000 65535 f \n%strailer<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % ("".join("%010d 00000 n \n" % x for x in at), len(b))).encode("latin-1")


def add(name, b):
    cl.post(URL + "/in", data=b, headers={"Content-Type": "application/pdf", "X-File-Name": quote(name)})
    return one("SELECT MAX(id) FROM dthpay_in WHERE name=?", name)[0]


def wait():
    for _ in range(120):
        r = act(a="read")
        if r.status_code != 200 or not r.get_json().get("left"):
            return r.status_code
        time.sleep(1.5)
    return 0


see = lambda i: cl.get(URL + "/in/see?id=%d" % i)                          # noqa: E731
state = lambda i: X.stand(e, X.load(e, i))                                 # noqa: E731
money = lambda: (one("SELECT COUNT(*) FROM dthpay_stmt WHERE gone_at IS NULL"), one("SELECT COUNT(*) FROM dthpay_line WHERE gone_at IS NULL"), dict(P.received(e)), len(P.paid(e)), [LM.dth_paid(e, m) for m in ("2026-04", "2026-05", "2026-11", "2026-12")])      # noqa: E731
was = money()
TOT = sum(r[2] for r in LINES)
F, G = 0, 0


def read_it():
    global F, G
    F = add("TPA Feb 2025 walk.pdf", pdf(LINES, TOT))
    G = add("TPA Jan 2025 walk.pdf", pdf(LINES[:3], 9999, "TPA PATHOLOGY JANUARY 2025"))
    w = wait()
    d = X.load(e, F)
    return w == 200 and d["state"] == "ok" and [r["amt"] for r in d["rows"]] == [r[2] for r in LINES] and d["total"] == TOT, (w, d["state"], [r["amt"] for r in d["rows"]], d["total"])


ok("W01 the PDFs are read by this server by themselves: every line's rupees and the printed total", read_it)
ok("W02 the days are read too", lambda: (lambda d: (d["rows"][0]["doa"] == "2025-02-03" and d["rows"][0]["dod"] == "2025-02-07", d["rows"][0]))(X.load(e, F)))
hows = lambda i: [(r["how"], (r["x"] or {}).get("key")) for r in state(i)[0]]          # noqa: E731
ok("W03 name, day and rupees agree: matched by itself, another spelling too, and the right year's stay", lambda: (lambda h: (h[0] == ("sure", KEY[0]) and h[1] == ("sure", KEY[1]) and h[6] == ("sure", KEY[6]), h))(hows(F)))
ok("W04 the same patient and day with other rupees: matched, and marked", lambda: (hows(F)[3] == ("sure", KEY[4]) and "another amount" in see(F).get_data(as_text=True), hows(F)[3]))
ok("W05 two cases alike, no case, a case paid already: never decided by itself", lambda: (lambda h: ([h[2][0], h[4][0], h[5][0]] == ["ask"] * 3, h))(hows(F)))
h0 = see(F).get_data(as_text=True)
ok("W06 the page asks only for those three, the likely cases to tap", lambda: ("Please answer these 3" in h0 and h0.count("This one</button>") >= 2 and "Agrees with the printed total" in h0 and "None of these" in h0, h0[-600:]))
ok("W07 a case paid already is shown so, with nothing to tap", lambda: ("Paid: %s" % P.mn("2025-01") in h0 and "&quot;%s&quot;" % KEY[5] not in h0, ""))
ok("W08 nothing is paid and no figure moves by reading and matching", lambda: (money() == was, ""))
ok("W09 the button does nothing while a line is not answered", lambda: (lambda r: (r.status_code == 400 and money() == was and "disabled" in h0.split("class='b g big'")[1][:20], r.data[:120]))(act(a="sure", id=F, sig=state(F)[4])))
ok("W10 a paid case, or one that does not exist, cannot be tapped in", lambda: (lambda r: (r == [400, 400], r))([act(a="pick", id=F, n=5, key=KEY[5]).status_code, act(a="pick", id=F, n=5, key="x0").status_code]))
old_sig = None


def answers():
    global old_sig
    old_sig = state(F)[4]
    r = [act(a="pick", id=F, n=2, key=KEY[3]), act(a="pick", id=F, n=4, key="none"), act(a="pick", id=F, n=5, key="none")]
    h = hows(F)
    return all(x.status_code == 200 for x in r) and h[2] == ("said", KEY[3]) and h[4][0] == h[5][0] == "not" and state(F)[3] == 0, h


ok("W11 three taps answer the three", answers)


def change():
    a = act(a="pick", id=F, n=0, key="ask").status_code
    h, p = hows(F)[0], see(F).get_data(as_text=True)
    b = act(a="pick", id=F, n=0, key=KEY[0]).status_code
    return a == b == 200 and h[0] == "ask" and "&quot;%s&quot;" % KEY[0] in p and hows(F)[0] == ("said", KEY[0]), (a, b, h)


ok("W12 a match can be changed: it is asked, the case offered again", change)
ok("W13 a list that does not add up to the printed total cannot be confirmed, and says so", lambda: (lambda h, r: ("₹ 9,999" in h and "disabled" in h.split("class='b g big'")[1][:20] and r.status_code == 400, r.data[:90]))(see(G).get_data(as_text=True), act(a="sure", id=G, sig=state(G)[4])))
ok("W14 the total put right by hand, then it adds up", lambda: (lambda r: (r.status_code == 200 and state(G)[2], state(G)[1:4]))(act(a="total", id=G, v=str(sum(r[2] for r in LINES[:3])))))
KEEP = os.environ.get("KEEP")
if KEEP and X:
    open(os.path.join(KEEP, "see.html"), "w", encoding="utf-8").write(h0)
    open(os.path.join(KEEP, "see2.html"), "w", encoding="utf-8").write(see(F).get_data(as_text=True))
    # the list of files, without the real ones: their names say nothing, but a page kept for a look holds made-up data alone
    e.execute("UPDATE dthpay_in SET gone_at='walk' WHERE id NOT IN (?,?) AND gone_at IS NULL", (F, G))
    e.commit()
    open(os.path.join(KEEP, "home.html"), "w", encoding="utf-8").write(cl.get(URL).get_data(as_text=True))
    me["u"] = "shavez"
    open(os.path.join(KEEP, "see_sh.html"), "w", encoding="utf-8").write(see(F).get_data(as_text=True))
    me["u"] = "manoj"
    e.execute("UPDATE dthpay_in SET gone_at=NULL WHERE gone_at='walk'")
    e.commit()


def logins():
    out, sg = [], state(F)[4]
    me["u"] = "shavez"
    h = see(F).get_data(as_text=True)
    out.append("पक्का: 7 मरीज़" in h and "Confirm:" not in h and "Take it back" not in h)
    me["u"] = next(iter(P.W.desk_logins()))
    h = see(F).get_data(as_text=True)
    out.append("Zorawar" in h and "ina({" not in h and act(a="sure", id=F, sig=sg).status_code == 403)
    for u in ("darpan", ""):
        me["u"] = u
        out.append("Zorawar" not in see(F).get_data(as_text=True) and act(a="sure", id=F, sig=sg).status_code == 403 and act(a="read").status_code == 403)
    me["u"] = "manoj"
    return all(out) and money() == was, out


ok("W15 Shavez has it in Hindi; Dr Bhawna sees and changes nothing; anybody else, nothing", logins)
me["u"] = "manoj"
ok("W16 a page opened before something changed cannot confirm", lambda: (lambda r: (r.status_code == 400 and money() == was, r.data[:90]))(act(a="sure", id=F, sig=old_sig)))


def sure():
    r = act(a="sure", id=F, sig=state(F)[4])
    s = one("SELECT stmt FROM dthpay_in WHERE id=?", F)[0]
    st = one("SELECT scheme, paid_on, total, closed_at IS NOT NULL, tds FROM dthpay_stmt WHERE id=?", s)
    ls = e.execute("SELECT key, paid, state, month FROM dthpay_line WHERE stmt=? AND gone_at IS NULL ORDER BY id", (s,)).fetchall()
    pg = cl.get(URL + "/s?id=%d" % s)
    return (r.status_code == 200 and st == ("tpa", NEXT, TOT, 1, None) and [x[1] for x in ls] == [x[2] for x in LINES] and [x[0] for x in ls] == [KEY[0], KEY[1], KEY[3], KEY[4], None, None, KEY[6]] and all(x[2:] == ("paid", NEXT) for x in ls)
            and pg.status_code == 200 and "iframe" in pg.get_data(as_text=True)), (r.data[:120], st, ls)


ok("W17 one tap: the statement, its seven lines and its PDF stand, paid in the month after", sure)
ok("W18 the money received moves by this statement alone, in its month; his own figures of 2026 do not", lambda: (lambda n: (round(n[2][NEXT]["total"] - was[2].get(NEXT, {"total": 0})["total"], 2) == TOT and n[4] == was[4] and n[3] == was[3] + 5 and [k for k in n[2] if n[2][k] != was[2].get(k)] == [NEXT], n[3:]))(money()))


def twice():
    a = act(a="sure", id=F, sig=state(F)[4]).status_code
    K = add("TPA Feb 2025 walk again.pdf", pdf(LINES[:2], 4500))
    wait()
    p = see(K).get_data(as_text=True)
    b = act(a="sure", id=K, sig=state(K)[4]).status_code
    return a == b == 400 and "confirmed already" in p, (a, b)


ok("W19 it cannot be confirmed twice, nor another PDF of the same kind and month", twice)


def undo():
    me["u"] = "shavez"
    a = act(a="undo", id=F).status_code
    me["u"] = "manoj"
    b = act(a="undo", id=F).status_code
    return a == 400 and b == 200 and money() == was and state(F)[3] == 0, (a, b)


ok("W20 he, and he alone, takes it back: every figure as before, the answers kept", undo)
ok("W21 the list of files says where each stands", lambda: (lambda h: ("See it and confirm" in h and "7 patients" in h and "data-reading" not in h.split("<script>")[0], ""))(cl.get(URL).get_data(as_text=True)))
OLD = [("Farida Trumpet", ("", "2024-12-05", "2024-12-09"), 2200), ("Mohini Lantern", ("", "2024-12-03", "2024-12-06"), 1750), ("Suraj Pelican", ("", "2024-12-08", "2024-12-12"), 1600),
       ("Gita Walnut", ("", "2024-12-06", "2024-12-15"), 1450), ("Harish Compass", ("", "2024-12-09", "2024-12-13"), 1900)]
H = 0


def dates():
    global H
    H = add("TPA Dec 2024 walk.pdf", pdf(OLD, sum(r[2] for r in OLD), "TPA PATHOLOGY DECEMBER 2024"))
    wait()
    h = hows(H)
    return h[0] == ("sure", MK[0]), h


ok("W22 a discharge with no IPD and no date, and its own admission, are one stay: the discharge is matched, by the first bill's day", dates)
ok("W23 that stay stands once in the list", lambda: (lambda n: (n == 1, n))(sum(1 for x in X.pool(e) if x["name"] == "FARIDA TRUMPET")))
L = lambda n: [t[4]["key"] for t in state(H)[0][n]["L"]]                    # noqa: E731
ok("W24 a case admitted after the statement's day is not offered at all", lambda: (hows(H)[1][0] == "ask" and MK[1] not in L(1), L(1)))
ok("W25 the same name of another time: never matched by itself; the unpaid one offered, the paid one of the year before only told", lambda: (lambda r: (r["how"] == "ask" and L(2) == [MK[2]] and MK[3] in [t[4]["key"] for t in r["O"]], (r["how"], L(2))))(state(H)[0][2]))
ph = see(H).get_data(as_text=True) if X else ""
ok("W26 both days beside each other, how far apart, and the other stays of the name with paid or not", lambda: ("181 days before the statement" in ph and "Other stays of this name:" in ph and "admitted 7 Dec 2023" not in ph and "7 Dec 2023" in ph, ""))
ok("W27 a first bill six days after the admission: asked, not matched", lambda: (hows(H)[3][0] == "ask" and MK[4] in L(3), (hows(H)[3], L(3))))
ok("W28 the rupees may be the whole bill of the stay, the case paid is the discharge", lambda: (hows(H)[4] == ("sure", MK[5]), hows(H)[4]))


def owed():
    b = set(x["key"] for x in P.left(e))
    for n, k in ((1, "none"), (2, MK[2]), (3, MK[4])):
        act(a="pick", id=H, n=n, key=k)
    r = act(a="sure", id=H, sig=state(H)[4])
    a = set(x["key"] for x in P.left(e))
    u = act(a="undo", id=H)
    return r.status_code == u.status_code == 200 and b - a == {MK[0], MK[2], MK[4], MK[5]} and set(x["key"] for x in P.left(e)) == b, (r.status_code, sorted(b - a))


ok("W29 confirmed, every matched case leaves the list of what DTH owes, and comes back when it is taken back", owed)


def real():
    n, bad = 0, []
    for i in [r[0] for r in e.execute("SELECT id FROM dthpay_in WHERE gone_at IS NULL AND name NOT LIKE '%walk%'").fetchall()]:
        d = X.load(e, i)
        if not (d["scheme"] and d["month"]):
            continue
        ow = set(x["key"] for x in P.left(e))
        for r in X.stand(e, d)[0]:
            if r["how"] == "sure":
                x = r["x"]
                f = x["doa"] if x["doa"] and not x.get("in") else x["first"]
                n += 1
                if (f and abs(X.gap(f, r["doa"])) > 3 and r.get("why") not in ("excel", "home", "sheet", "split", "part")) or not (x["key"] in ow or x["xl"] or x.get("in")):
                    bad.append(r["n"] + 1)
    return not bad, (n, bad)


ok("W30 the real files waiting: no match has a day more than three off, unless the Excel has it paid for that month, the discharge day is the same or DTH's own sheet says so; none pays a copy that is not the one owed", real)
HARD = [("Leela Marigold", "2024-11-02", "850"), ("Imran Saxophone", "2024-11-05", "2950 Refund"), ("Peter Rhubarb", "2024-11-09", "1250"), ("Wahida Clarinet", "2024-11-12", "2100")]
T1 = [(200, 60, "AYUSHMANPATHOLOGYPAYMENTNOVEMBER2024"), (40, 95, "S. No."), (100, 95, "Name of Patient"), (330, 95, "DOA"), (450, 95, "Pathology")]
for k_, (n_, d_, v_) in enumerate(HARD):
    y_ = 125 + 26 * k_
    T1 += [(50, y_, str(k_ + 1)), (100, y_, n_), (330, y_, dmy(d_)), (450, y_, v_)]
T1 += [(330, 245, "TotalAmount"), (450, 245, "4200"), (450, 320, "33780"), (520, 380, "9376"), (330, 400, "1662"), (510, 440, "126624")]
# a page that is not flat: each column runs lower than the one before it, less so further down
BENT = [("Kavita Trombone", 1100), ("Rustam Parasol", 950), ("Bimla Accordion", 3050), ("Jagat Lighthouse", 1350), ("Noor Pineapple", 1500), ("Sohan Umbrella", 200), ("Rekha Windmill", 4250), ("Tara Buttercup", 2850),
        ("Vimal Starfish", 700), ("Zeba Rosewood", 650), ("Mohan Sandpiper", 1800), ("Asha Bluebell", 400)]
T2 = [(180, 60, "TPA PATHOLOGY NOVEMBER 2024"), (40, 88, "S. No."), (100, 92, "Name of Patient"), (330, 106, "DOA"), (450, 112, "Pathology")]
for k_, (n_, v_) in enumerate(BENT):
    y_, q_ = 120 + 22 * k_, 1 - k_ / 24
    T2 += [(50, y_, str(k_ + 1)), (100, y_ + 3 * q_, n_), (330, y_ + 14 * q_, dmy("2024-11-%02d" % (k_ + 1))), (450, y_ + 20 * q_, str(v_))]
T2 += [(330, 396, "Total Amt"), (450, 398, str(sum(v for _, v in BENT)))]
H1 = H2 = 0


def hard():
    global H1, H2
    H1, H2 = add("Ayushman Nov 2024 walk.pdf", draw(T1)), add("TPA Nov 2024 walk.pdf", draw(T2))
    wait()
    d = X.load(e, H1)
    return d["state"] == "ok" and d["total"] == 4200 and [r["amt"] for r in d["rows"]] == [850, 0, 1250, 2100] and state(H1)[2], (d["total"], [r["amt"] for r in d["rows"]])


ok("W31 'TotalAmount' in one word, figures written by hand under it, a refund: the list alone is read, and adds up", hard)
ok("W32 a line marked refund has no rupees: not matched, not asked, and the page says it is not paid", lambda: (state(H1)[0][1]["how"] == "nil" and "not marked paid" in see(H1).get_data(as_text=True) and "The heading inside" not in see(H1).get_data(as_text=True), state(H1)[0][1]["how"]))
ok("W33 a page that is not flat: every name keeps its own day and its own rupees", lambda: (lambda d: ([(r["name"].replace(" ", ""), r["doa"], r["amt"]) for r in d["rows"]] == [(n.replace(" ", ""), "2024-11-%02d" % (k + 1), v) for k, (n, v) in enumerate(BENT)] and d["total"] == sum(v for _, v in BENT), [(r["doa"], r["amt"]) for r in d["rows"]]))(X.load(e, H2)))


def refund():
    for r in state(H1)[0]:
        if r["how"] == "ask":
            act(a="pick", id=H1, n=r["n"], key="none")
    r = act(a="sure", id=H1, sig=state(H1)[4])
    n = one("SELECT COUNT(*), SUM(paid) FROM dthpay_line WHERE gone_at IS NULL AND stmt=(SELECT stmt FROM dthpay_in WHERE id=?)", H1)
    act(a="undo", id=H1)
    return r.status_code == 200 and n == (3, 4200), (r.status_code, n)


ok("W34 confirmed: three lines are written, the refund is not", refund)


def every():
    ids = [r[0] for r in e.execute("SELECT id FROM dthpay_in WHERE gone_at IS NULL AND name NOT LIKE '%walk%'").fetchall()]
    for i in ids:
        if not X.load(e, i)["stmt"] and not X.stand(e, X.load(e, i))[2]:
            act(a="again", id=i)
    wait()
    bad = [i for i in ids if not X.load(e, i)["stmt"] and not X.stand(e, X.load(e, i))[2]]
    ks = [r["x"]["key"] for i in ids if not X.load(e, i)["stmt"] for r in X.stand(e, X.load(e, i))[0] if r["x"] and r.get("why") != "part"]
    return not bad and len(ks) == len(set(ks)), (len(ids), "do not add up", bad, len(ks) - len(set(ks)))


ok("W35 every real file waiting adds up to its printed total, and no case is matched in two of them", every)
def stay(name, doa, amt, paid="", bd=""):
    k = e.execute("INSERT INTO admissions (fy, scheme, sheet, sno, month, name, name_key, doa, amount, paid_month, bill_dates, source, loaded_from, loaded_at) VALUES ('2025-26','ayushman','walk',0,?,?,?,?,?,?,?,'excel','walk','')",
                  ((doa or "2026-02")[:7], name, name.upper(), doa or None, amt, paid or None, bd or None)).lastrowid
    return "x%d" % k


SRC6 = [("Zorina Quillfeather", "2026-02-03", 1111), ("Ubaldo Nightjar", "2026-02-05", 1222), ("Xanthe Woodlark", "2026-02-08", 1333), ("Wolfram Dandelion", "2026-02-10", 1900), ("Yvette Copperpot", "2026-02-12", 700), ("Quentin Larkspur", "2026-02-13", 800)]
S6, H6 = {}, 0


def six():
    """The file, with what the sources have of its six made-up patients."""
    global H6
    for i in (i for (i,) in e.execute("SELECT id FROM dthpay_in WHERE gone_at IS NULL AND name LIKE '%walk%'").fetchall()):
        e.execute("UPDATE dthpay_in SET gone_at='walk' WHERE id=?", (i,))
    S6.update(z=stay("Zorina Quillfeather", "2026-02-10", 1111, "Mar-26"), u=stay("Ubaldo Nightjar", "", 1222, "", "07-02 (1 bill)"), x=stay("Xanthe Woodlark", "2026-02-14", 1333), w=stay("Wolfram Dandelion", "2026-02-12", 2500),
              y=stay("Yvette Copperpot", "2026-02-17", 700, "Jan-26"), q1=stay("Quentin Larkspur", "2026-02-18", 800), q2=stay("Quentin Larkspur", "2026-02-19", 800))
    for k, (d, v) in enumerate((("2026-02-11", 900), ("2026-02-12", 1000), ("2026-02-20", 600))):
        e.execute("INSERT INTO bills (source, refno, bill_date, fy, name, company, net, p_charge, cancelled) VALUES ('walk',?,?,'2025-26','WOLFRAM DANDELION','DTH AYUSHMAN',?,?,0)", ("w%d" % k, d, v, v))
    e.commit()
    H6 = add("Ayushman Mar 2026 walk.pdf", pdf([(n, ("", d, d[:8] + "%02d" % (int(d[8:]) + 3)), v) for n, d, v in SRC6], sum(v for _, _, v in SRC6), "AYUSHMAN PATHOLOGY PAYMENT MARCH 2026"))
    wait()
    M = state(H6)[0]
    return M[0]["how"] == "sure" and M[0]["x"]["key"] == S6["z"] and M[0].get("why") == "excel", [(r["how"], r.get("why"), r["amt"]) for r in M]


ok("W36 the discharge Excel has the case paid for this very month: matched, though the admission is a week apart", six)
ok("W37 no admission day with us, but the Excel has the day of its lab bill: that day is used and shown", lambda: (state(H6)[0][1]["x"]["first"] == "2026-02-07" and "no admission date with us" not in see(H6).get_data(as_text=True), state(H6)[0][1]["how"]))
ok("W38 name and rupees equal but six days apart, and no source to say so: neither matched nor offered", lambda: (hasattr(X, "by_sources") and state(H6)[0][2]["how"] == "ask" and S6["x"] not in [t[4]["key"] for t in state(H6)[0][2]["L"]], state(H6)[0][2]["how"]))
ok("W39 the first two lab bills make the statement's rupees: matched to that stay, and the page shows the bills", lambda: (state(H6)[0][3]["how"] == "sure" and state(H6)[0][3]["x"]["key"] == S6["w"] and "by Labmate's bills" in see(H6).get_data(as_text=True), (state(H6)[0][3]["how"], state(H6)[0][3].get("why"))))
ok("W40 paid by the Excel in another month, or two stays that fit alike: never matched by itself", lambda: (hasattr(X, "by_sources") and [r["how"] for r in state(H6)[0][4:6]] == ["ask", "ask"], [r["how"] for r in state(H6)[0][4:6]]))


def nobody():
    n = one("SELECT COUNT(*) FROM dthpay_line WHERE gone_at IS NULL"), one("SELECT COUNT(*), SUM(COALESCE(paid_month,'')<>'') FROM admissions WHERE sheet<>'walk'")
    ids = [r[0] for r in e.execute("SELECT id FROM dthpay_in WHERE gone_at IS NULL AND name NOT LIKE '%walk%'").fetchall()]
    ask = sum(state(i)[3] for i in ids if not X.load(e, i)["stmt"])
    a = [see(i).status_code for i in ids]
    return set(a) <= {200} and n == (one("SELECT COUNT(*) FROM dthpay_line WHERE gone_at IS NULL"), one("SELECT COUNT(*), SUM(COALESCE(paid_month,'')<>'') FROM admissions WHERE sheet<>'walk'")) and ask <= 22, (len(ids), "files, to answer", ask)


ok("W41 every real file opens; nobody is marked paid by it; the lines to answer are fewer", nobody)
def sline(name, d, amt, scheme="ayushman", sheet="CREDIT"):
    c = [r[1] for r in e.execute("PRAGMA table_info(stmt_lines)").fetchall()]
    v = {"name": name, "name_key": name.upper(), "date": d, "amount": amt, "scheme": scheme, "sheet": sheet, "file": "walk " + d[:7]}
    v = dict((k, w) for k, w in v.items() if k in c)
    for _, k, ty, nn, df, pk in e.execute("PRAGMA table_info(stmt_lines)").fetchall():
        if nn and df is None and not pk and k not in v:
            v[k] = 0 if "INT" in (ty or "").upper() or "REAL" in (ty or "").upper() else ""
    e.execute("INSERT INTO stmt_lines (%s) VALUES (%s)" % (",".join(v), ",".join("?" * len(v))), tuple(v.values()))


look = lambda p="": cl.get(URL + "/look" + p)                                # noqa: E731
txt = lambda p="": look(p).get_data(as_text=True)                          # noqa: E731
say = lambda **k: cl.post(URL + "/look/do", json=k)                        # noqa: E731
try:
    import lab_dthlook as KK
except ImportError:
    KK = None
row = lambda n: next((r for r in KK.rows(e)[0] if r["name"].replace(" ", "") == n.replace(" ", "")), None)                                       # noqa: E731
why = lambda n: next(((r["how"], r.get("why"), [x["ours"] for x in [r["x"]] + list(r.get("also") or ())] if r["x"] else []) for r in state(H7)[0] if r["name"].replace(" ", "").startswith(n)), None)        # noqa: E731
H7, SRC7 = 0, [("Rosalind Kestrel", "2025-08-20", 1400), ("Tobias Merriweather", "2025-08-22", 1550), ("Leopold Ashgrove", "2025-08-13", 900), ("Leopold Ashgrove", "2025-08-24", 650), ("Hortensia Bluebell", "2025-08-15", 2350),
               ("Ignatius Fernsby", "2025-08-16", 1750), ("Octavia Wrenfield", "2025-08-28", 1800)]


def paper():
    """Made-up stays on DTH's sheet, on the register and on a statement."""
    global H7
    me["u"] = "manoj"
    for n, d, v, k, sh in (("Barnaby Thistledown", "2025-08-05", 1200, "ayushman", "CREDIT"), ("Barnaby Thistledown", "2025-08-07", 345, "ayushman", "CREDIT"), ("Cordelia Hawthorne", "2025-08-11", 2100, "tpa", "CREDIT"),
                           ("Evangeline Foxglove", "2025-08-14", 1650, "ayushman", "CREDIT"), ("Montague Periwinkle", "2025-08-15", 1999, None, "PAID"), ("Philippa Snowdrop", "2025-08-16", 150, "ayushman", "CREDIT"),
                           ("Rosalind Kestrel", "2025-08-26", 900, "tpa", "CREDIT"), ("Rosalind Kestrel", "2025-08-27", 500, "tpa", "CREDIT"), ("Leopold Ashgrove", "2025-08-13", 900, "tpa", "CREDIT"),
                           ("Leopold Ashgrove", "2025-08-24", 650, "tpa", "CREDIT"), ("Octavia Wrenfield", "2025-08-28", 1800, "tpa", "CREDIT"), ("Gideon Marshwood", "2025-08-12", 1000, "ayushman", "CREDIT"),
                           ("Wilhelmina Oakhurst", "2025-08-19", 2222, "ayushman", "CREDIT")):
        sline(n, d, v, k, sh)
    e.execute("UPDATE stmt_lines SET date='2025-12-19' WHERE name='Wilhelmina Oakhurst'")                      # its month mistyped, in August's file
    stay("Cordelia Hawthorne", "2025-08-11", 2100)
    stay("Evangelin Foxglov", "2025-08-13", 1650)
    stay("Wilhelmina Oakhurst", "2025-08-18", 2222)
    stay("Gideon Marsh Kumar", "2025-08-12", 1300)
    stay("Rosalind Kestrel", "2025-08-26", 1400)
    e.execute("UPDATE admissions SET scheme='tpa' WHERE id=?", (int(stay("Leopold Ashgrove", "2025-08-13", 1550)[1:]),))
    stay("Hortensia Bluebel", "2025-08-18", 2300)
    for n, v in (("Tobias Merriweather", 650), ("Tobias Meriwethar", 900)):
        e.execute("UPDATE admissions SET ipd='770011' WHERE id=?", (int(stay(n, "2025-08-23", v)[1:]),))
    e.execute("UPDATE admissions SET ipd='770022' WHERE id=?", (int(stay("Ulrich Pemberton", "2025-08-19", 1700)[1:]),))
    e.commit()
    H7 = add("TPA Aug 2025 walk.pdf", pdf([(n, ("", d, d), v) for n, d, v in SRC7], sum(v for _, _, v in SRC7), "TPA PATHOLOGY AUGUST 2025"))
    wait()
    return why("RosalindKestrel") == ("sure", "sheet", [1400.0]), why("RosalindKestrel")


def yes(k, n=0):
    r = row(k)
    return say(a="ans", k=r["k"], v="yes", of=KK.code(r["offers"][n]))


ok("W42 a line six days from our day, but DTH's own sheet has the stay with these rupees and so has the register: matched, with the reason", paper)
ok("W43 one stay in two lines of the register, together the statement's rupees: both matched", lambda: (why("TobiasMerriweather") == ("sure", "split", [650.0, 900.0]) and see(H7).status_code == 200, why("TobiasMerriweather")))
ok("W44 one stay paid in two lines of the statement: both on that stay", lambda: ([(r["how"], r["x"] and r["x"]["ours"]) for r in state(H7)[0] if r["name"].startswith("Leopold")] == [("sure", 1550.0)] * 2, [(r["how"], r.get("why")) for r in state(H7)[0]]))
sec = lambda h, n: h.split("id=%s>" % n, 1)[1].split("</section>", 1)[0]    # noqa: E731


def places():
    h = txt()
    a, b, z = sec(h, "tap"), sec(h, "paper"), sec(h, "settled")
    return ("Hortensia" in a and "Octavia" in a and "Octavia" not in b and "Gideon" in a and "Barnaby Thistledown" in b and "1,545" in b and "Ignatius" in b and all(w in z for w in ("Rosalind", "Tobias", "Leopold"))
            and not any(w in h for w in ("Cordelia", "Evangel", "Montague", "Philippa"))), (["%s %s" % (r["name"][:9], r["state"]) for r in KK.rows(e)[0] if r["a"][:7] == "2025-08"])


ok("W45 near ones are asked with a tap, the others go to paper, what is settled is folded with its reason; those the register has, a cash patient and a small one are not there", places)
ok("W46 a stay whose month DTH mistyped is not sent to paper: it is found in its own month", lambda: (lambda h: ("Wilhelmina" in sec(h, "settled") and "Wilhelmina" not in sec(h, "paper") and "mistyped" in h, ""))(txt()))


def tap_yes():
    b = money(), len(P.left(e))
    r = yes("Hortensia Bluebell")
    x = [q for q in state(H7)[0] if q["name"].startswith("Hortensia")][0]
    h = txt()
    return r.status_code == 200 and x["how"] == "said" and x["x"]["ours"] == 2300 and "Hortensia" in sec(h, "done") and "Hortensia" not in sec(h, "tap") and (money(), len(P.left(e))) == b, (r.data[:90], x["how"])


ok("W47 Yes joins the case to the statement's line, and pays nothing", tap_yes)


def not_sure():
    k = row("Gideon Marshwood")["k"]
    a = say(a="ans", k=k, v="no")
    h = txt()
    s = "Gideon" in sec(h, "paper") and "Gideon" not in sec(h, "tap")
    b = say(a="ans", k=k, v="yes", of="x1")
    c = say(a="back", k=k)
    return a.status_code == c.status_code == 200 and b.status_code == 400 and s and row("Gideon Marshwood")["state"] == "tap", (a.status_code, b.status_code, s)


ok("W48 not sure: it goes to the paper list, and can come back to the questions", not_sure)


def ipd():
    k = row("Ignatius Fernsby")["k"]
    bad = [say(a="ans", k=k, v="ipd", ipd=n).status_code for n in ("", "999999999", "770011")]
    r = say(a="ans", k=k, v="ipd", ipd="770022", note="page 41")
    x = [q for q in state(H7)[0] if q["name"].startswith("Ignatius")][0]
    n = say(a="ans", k=row("Octavia Wrenfield")["k"], v="none")
    y = [q for q in state(H7)[0] if q["name"].startswith("Octavia")][0]
    return bad == [400] * 3 and r.status_code == n.status_code == 200 and x["how"] == "said" and x["x"]["ours"] == 1700 and "page 41" in sec(txt(), "done") and y["how"] == "not", (bad, r.data[:120], x["how"], y["how"])


ok("W49 the IPD found on paper joins the case; no such IPD, or one that is paid by another line, is refused", ipd)


def confirm():
    b = money(), len(P.left(e))
    st = state(H7)
    r = act(a="sure", id=H7, sig=st[4])
    ls = e.execute("SELECT key, paid FROM dthpay_line WHERE stmt=(SELECT stmt FROM dthpay_in WHERE id=?) AND gone_at IS NULL", (H7,)).fetchall()
    sd = P.said(e)
    leo = [k for k, _ in ls if k and sum(1 for q, _ in ls if q == k) == 2]
    left = len(P.left(e))
    u = act(a="undo", id=H7)
    return r.status_code == u.status_code == 200 and len(ls) == 8 and sum(v for _, v in ls) == sum(v for _, _, v in SRC7) and len(leo) == 2 and sd[leo[0]]["paid"] == 1550 and b[1] - left == 6 and (money(), len(P.left(e))) == b, (r.data[:90], ls and len(ls), b[1] - left)


ok("W50 the statement confirmed: the two register lines of one stay are both paid, the stay paid in two lines once, the total is the statement's; taken back, all as before", confirm)


def stays():
    was_ = money(), len(P.left(e)), one("SELECT COUNT(*) FROM admissions")
    k = row("Barnaby Thistledown")["k"]
    a = [say(a="ans", k=k, v="paid").status_code, say(a="ans", k=k, v="paid", month="2031-01").status_code, say(a="ans", k=k, v="same").status_code, say(a="ans", k=k, v="zzz").status_code, say(a="ans", k="s0", v="cash").status_code]
    b = say(a="ans", k=k, v="paid", month="2025-10", note="register p. 12")
    h = sec(txt(), "done")
    return a == [400] * 5 and b.status_code == 200 and "Barnaby" in h and "Oct 2025" in h and "register p. 12" in h and "Dr Manoj" in h and was_ == (money(), len(P.left(e)), one("SELECT COUNT(*) FROM admissions")), (a, b.data[:90])


ok("W51 a stay found paid: its month, note, who and when are kept; the money received, what DTH owes and the register do not move", stays)


def change():
    k = row("Barnaby Thistledown")["k"]
    twice = say(a="ans", k=k, v="cash").status_code
    a = say(a="back", k=k).status_code
    p = row("Barnaby Thistledown")["state"]
    b = say(a="ans", k=k, v="unpaid").status_code
    return (twice, a, p, b) == (400, 200, "paper", 200) and "Still owed by DTH and not in the register: %d stays" % sum(1 for r in KK.rows(e)[0] if r["kind"] == "stay" and r["ans"] and r["ans"]["ans"] == "unpaid") in txt() and "1,545" in sec(txt(), "done") and one("SELECT COUNT(*) FROM dthlook WHERE k=?", k) == (2,), (twice, a, p, b)


ok("W52 an answer can be changed, the old one stays in the book; Not paid is added up", change)


def numbers():
    a = dict((r["k"], r["no"]) for r in KK.rows(e)[0])
    say(a="back", k=row("Barnaby Thistledown")["k"])
    b = dict((r["k"], r["no"]) for r in KK.rows(e)[0])
    return a == b and len(set(a.values())) == len(a), ""


ok("W53 a row keeps its number, on the screen and on the paper, when others are answered", numbers)


def prints():
    h = txt("/print")
    return "Barnaby Thistledown" in h and row("Barnaby Thistledown")["no"] in h and "Hortensia" not in h and "Rosalind" not in h and "पैसा नहीं आया" in h and "table-header-group" in h and "counter(page)" in h, h[:80]


ok("W54 the A4 list has only what is to be seen on paper, in Hindi, with boxes", prints)


def who():
    k, out = row("Barnaby Thistledown")["k"], []
    me["u"] = "shavez"
    h = txt()
    out.append("काग़ज़ में देखें" in h and "data-k=" in h and "Check on paper" not in h)
    out.append(say(a="ans", k=k, v="cash").status_code == 200 and say(a="back", k=k).status_code == 200)
    me["u"] = next(iter(P.W.desk_logins()))
    h = txt()
    out.append("Barnaby" in h and "data-k=" not in h and say(a="ans", k=k, v="cash").status_code == 403)
    for u in ("darpan", ""):
        me["u"] = u
        out.append("Barnaby" not in txt() + txt("/print") and say(a="ans", k=k, v="cash").status_code == 403)
    me["u"] = "manoj"
    return all(out), out


ok("W55 Shavez answers it in Hindi; Dr Bhawna reads; anybody else, nothing", who)


def found():
    k = stay("Barnaby Thistledown", "2025-08-05", 1545)
    e.commit()
    a = "Barnaby Thistledown" not in txt()
    e.execute("UPDATE admissions SET name='-', name_key='-', amount=1 WHERE id=?", (int(k[1:]),))
    e.commit()
    return look().status_code == 200 and a and "Barnaby Thistledown" in txt(), a


ok("W56 once the register has a stay it leaves the page, at once", found)
ok("W57 the first page has the door to it", lambda: ("Check against paper" in cl.get(URL).get_data(as_text=True), ""))


def quick():
    txt()
    t0 = time.time()
    r = look().status_code
    t1 = time.time()
    k = row("Barnaby Thistledown")["k"]
    a = say(a="ans", k=k, v="cash").status_code
    b = look().status_code
    t2 = time.time()
    say(a="back", k=k)
    return r == a == b == 200 and t1 - t0 < 1 and t2 - t1 < 2, (round(t1 - t0, 2), round(t2 - t1, 2))


ok("W58 it opens at once, and after an answer too", quick)
ok("W59 a line answered on the statement's own page is answered here too, and the other way", lambda: (lambda a, b: (a.status_code == 200 and b, (a.data[:80], b)))(act(a="pick", id=H7, n=5, key="ask"), row("Ignatius Fernsby")["state"] != "done"))


def real2():
    n = [z["why"] for z in KK.rows(e)[1] if z.get("i")]
    R_ = KK.rows(e)[0]
    bad = [z for z in KK.rows(e)[1] if z["why"] in ("sheet", "part") and z["x"]["done"]]
    return not bad and all(r["state"] in ("tap", "paper", "done") for r in R_) and nobody()[0], (len(n), len(R_))


ok("W60 the real rows: nothing settled is paid already, and nobody is marked paid by it", real2)


def bill():
    """What the live system does all day: another bill in lab.db."""
    n = one("SELECT COUNT(*) FROM bills")[0]
    e.execute("INSERT INTO bills (source, refno, bill_date, fy, name, company, net, p_charge, cancelled) VALUES ('walk',?,'2026-12-30','2026-27','NOBODY AT ALL','SELF',100,100,0)", ("q%d" % n,))
    e.commit()


def busy():
    txt()
    t_ = []
    k = row("Ignatius Fernsby")
    for f in (lambda: look().status_code, lambda: say(a="ans", k=k["k"], v="none").status_code, lambda: look().status_code, lambda: say(a="back", k=k["k"]).status_code, lambda: look().status_code):
        bill()
        t0 = time.time()
        c_ = f()
        t_.append((c_, round(time.time() - t0, 2)))
    return all(c_ == 200 for c_, _ in t_) and max(q for _, q in t_[::2]) < 1.2 and max(q for _, q in t_[1::2]) < 4 and row("Ignatius Fernsby")["state"] == k["state"], t_


ok("W61 while the lab writes bills: it opens in a second, and after an answer to a statement's line too", busy)


def behind():
    KK._kept["t"] = 0
    bill()
    t0 = time.time()
    a = look().status_code
    q = time.time() - t0
    while KK._kept["t"] == 0 and time.time() - t0 < 90:
        time.sleep(.5)
    d = KK._kept
    f = X.lookup(e)
    same = [(o["i"], o["r"]["n"], o["r"]["how"]) for o in d["d"]["lines"]] == [(o["i"], o["r"]["n"], o["r"]["how"]) for o in f["lines"]] and [KK.key_of(x) for x in d["d"]["stays"]] == [KK.key_of(x) for x in f["stays"]]
    return a == 200 and q < 1.5 and d["t"] > t0 - 1 and same, (a, round(q, 2), d["t"] > 0, same)


ok("W62 new lab bills are taken in behind the page, and the kept rows are what a fresh count gives", behind)


def fixed():
    a = dict((r["k"], r["no"]) for r in KK.rows(e)[0])
    first = next(r for r in KK.rows(e)[0] if r["kind"] == "stay" and r["name"].startswith("Barnaby"))
    k = stay("Barnaby Thistledown", "2025-08-05", 1545)
    e.commit()
    b = dict((r["k"], r["no"]) for r in KK.rows(e)[0])
    e.execute("UPDATE admissions SET name='-', name_key='-', amount=1 WHERE id=?", (int(k[1:]),))
    e.commit()
    return first["k"] not in b and len(b) < len(a) and all(a[q] == n for q, n in b.items()) and KK.rows(e)[0] and dict((r["k"], r["no"]) for r in KK.rows(e)[0]) == a, (len(a), len(b))


ok("W63 a row leaves the page: every other row keeps the number that is on the printed paper", fixed)
# ---- S1773: where every unpaid case stands
try:
    import lab_dthsum as SS
except ImportError:
    SS = None
import re as _re                                                           # noqa: E402

me["u"] = "manoj"
hm = lambda: cl.get(URL).get_data(as_text=True)                            # noqa: E731
oldp = lambda q="": cl.get(URL + "/old" + q).get_data(as_text=True)        # noqa: E731
tapped = lambda **k: cl.post(URL + "/sum/do", json=k)                      # noqa: E731
rowof = lambda h, t: next((tuple(int(_re.sub(r"\D", "", _re.sub("<[^>]*>", "", q)) or 0) for q in _re.findall("<td class=r>(.*?)</td>", r)) for r in h.split("<tr") if t in r), None)          # noqa: E731
Q = {}


def seed():
    SS.ensure(e)
    e.execute("UPDATE dthpay_line SET gone_at='walk' WHERE gone_at IS NULL AND note LIKE 'older statement %'")              # his own confirm of 31-Dec, on this copy only
    Q.update(a=stay("Thaddeus Brambling", "2025-05-04", 1450), b=stay("Winifred Oxlip", "2024-11-06", 2100), n=stay("Lysander Moorhen", "2025-05-09", 900), f=stay("Crispin Teasel", "2026-12-02", 800))
    for k, mo, v, p in ((Q["a"], "2025-06", 1450, 3), (Q["b"], "2025-01", 1800, 9), (Q["n"], "2025-06", 900, 4)):
        e.execute("INSERT INTO dthpay_seen VALUES (?,?,?,?,'walk',NULL)", (k, mo, v, p))
    x = next(x for x in P.cases(e) if x["key"] == Q["n"])
    P.put_line(e, "manoj", x, "unpaid", None, None)
    e.execute("INSERT INTO dthpay_book (name, data, at) VALUES ('walk',?,'walk')", (pdf(LINES[:1], 1850),))
    e.commit()
    h, L, H = hm(), P.left(e), SS.held(e)
    a, b = rowof(h, "waiting for your confirm"), rowof(h, "Truly left")
    parts = [tuple(TT.sums([y])[""]) for y in TT.tree(e)]                  # S1777: the years below the summary, every unpaid case
    return a[0] == len(H) and a[0] + b[0] == len(L) == sum(p[0] for p in parts) and abs(a[1] + b[1] - sum(x["ours"] or 0 for x in L)) <= 2 and abs(sum(p[1] for p in parts) - a[1] - b[1]) <= 9, (a, b, parts, len(L), len(H))


ok("W64 the top of the page: paid by a statement and truly left are together every unpaid case, in number and rupees; the months add up", seed)
ok("W65 matched in a statement in hand, or on an older one: waiting; said by hand to be unpaid, or on none: truly left", lambda: (lambda H: (H.get(Q["a"], {}).get("t") == H.get(Q["b"], {}).get("t") == "o" and Q["n"] not in H and Q["f"] not in H and [k for k, v in H.items() if v["t"] == "s"] != [], len(H)))(SS.held(e)))


def lists():
    a, b = oldp("?alt=&p=0"), oldp("?show=held")
    al = "".join(oldp("?p=%d" % p) for p in range(14))
    n = int(_re.search(r"(\d+) to check", a).group(1))
    L, st, H = P.left(e), P.said(e), SS.held(e)
    c_ = "".join(oldp("?show=held&p=%d" % p) for p in range(8))
    return n == sum(1 for x in L if x["key"] not in H and x["key"] not in st) and "Thaddeus" not in al and "Crispin" in al and "Thaddeus" in c_ and "Winifred" in c_ and "sum/book#page=9" in c_ and "/in/see?id=" in c_ and "Crispin" not in c_ and "Thaddeus" in oldp("?alt=Thaddeus"), (n, len(L))


ok("W66 Old cases asks only for those no statement has; the matched ones are in a list of their own, with the way to the paper; the search still finds them", lists)
ok("W67 the old count of cases to check and the empty list of open statements are gone from the payments page", lambda: (lambda h: ("to go" not in h and "No statement is open" not in h and "Old cases, once" not in h and "are on no statement in hand" not in h and "id=unpaid" in h, ""))(hm()))


def eyes():
    out = []
    me["u"] = "shavez"
    h = hm()
    out.append("DTH पर क्या बाकी है" in h and "सच में बाकी" in h and "paid पक्के करें" in h and "Truly left" not in h)
    me["u"] = next(iter(P.W.desk_logins()))
    h = hm()
    g = SS.olds(e)[1]
    out.append("Truly left" in h and "data-sum=old" not in h and "Thaddeus" in h and tapped(a="old", sig=g).status_code == 403 and cl.get(URL + "/sum/book").status_code == 200)
    for u in ("darpan", ""):
        me["u"] = u
        r = cl.get(URL + "/sum/book")
        out.append("Thaddeus" not in hm() and tapped(a="old", sig=g).status_code == 403 and tapped(a="back").status_code == 403 and b"%PDF" not in r.data)
    me["u"] = "manoj"
    r = cl.get(URL + "/sum/book")
    out.append(r.data[:5] == b"%PDF-" and "no-store" in r.headers["Cache-Control"])
    return all(out), out


ok("W68 Shavez has it in Hindi with the button; Dr Bhawna sees, without it; anybody else, nothing; the older statements' PDF the same", eyes)
me["u"] = "manoj"


def stale():
    g = SS.olds(e)[1]
    b = money()
    e.execute("UPDATE dthpay_seen SET amt=1500 WHERE key=?", (Q["a"],))
    e.commit()
    r = tapped(a="old", sig=g).status_code
    e.execute("UPDATE dthpay_seen SET amt=1450 WHERE key=?", (Q["a"],))
    e.commit()
    return r == 400 and money() == b, r


ok("W69 a page opened before something changed cannot confirm", stale)


def one_tap():
    b, L0 = money(), set(x["key"] for x in P.left(e))
    O, g = SS.olds(e)
    r = tapped(a="old", sig=g)
    a, L1 = money(), set(x["key"] for x in P.left(e))
    ln = dict((k, (s_, mo, v, t)) for k, s_, mo, v, t in e.execute("SELECT key, state, month, paid, stmt FROM dthpay_line WHERE gone_at IS NULL"))
    Q["was"] = (b, L0)
    return r.status_code == 200 and L0 - L1 == set(x["key"] for x in O) and ln[Q["a"]] == ("paid", "2025-07", 1450, None) and ln[Q["b"]] == ("paid", "2025-02", 1800, None) and a[0] == b[0] and a[2] == b[2] and a[4] == b[4] and "data-sum=old" not in hm() and "are confirmed as paid" in hm() and tapped(a="old", sig=g).status_code == 400, (r.status_code, len(L0 - L1), len(O), ln.get(Q["a"]))


ok("W70 one tap: exactly those cases are paid, each with DTH's rupees, in the month after its statement; the money received does not move; a second tap does nothing", one_tap)


def taken_back():
    me["u"] = "shavez"
    a, h = tapped(a="back").status_code, hm()
    me["u"] = "manoj"
    b = tapped(a="back").status_code
    return a == 400 and "data-sum=back" not in h and b == 200 and set(x["key"] for x in P.left(e)) == Q["was"][1] and money() == Q["was"][0] and "data-sum=old" in hm(), (a, b)


ok("W71 he alone takes it back: every case and figure as before", taken_back)


def by_hand():
    x = next(x for x in P.cases(e) if x["key"] == Q["a"])
    i = P.put_line(e, "manoj", x, "paid", "2025-07", 1450, None, "walk")
    e.commit()
    a = Q["a"] not in SS.held(e) and "Thaddeus" not in hm().split("Entered by hand")[0]
    e.execute("UPDATE dthpay_line SET gone_at='walk' WHERE id=?", (i,))
    e.commit()
    return a and Q["a"] in SS.held(e), a


ok("W72 a case marked paid by hand leaves the waiting ones at once", by_hand)


def fast():
    hm()
    oldp()
    t_ = []
    for f in (hm, oldp, hm):
        bill()
        t0 = time.time()
        f()
        t_.append(round(time.time() - t0, 2))
    print("   seconds:", t_, flush=True)
    return max(t_) < 6 and t_[1] < 1.5, t_


ok("W73 while the lab writes bills, Old cases opens in a second and a half and the summary adds no wait of its own", fast)


def broken():
    f, SS.matched = SS.matched, lambda c: 1 / 0
    try:
        a, b = cl.get(URL), cl.get(URL + "/old")
    finally:
        SS.matched = f
    return a.status_code == b.status_code == 200 and "cannot be shown now" in a.get_data(as_text=True) and "id=pdfs" in a.get_data(as_text=True), (a.status_code, b.status_code)


ok("W74 if the summary fails, both pages open without it", broken)
if KEEP and SS:
    e.execute("UPDATE dthpay_in SET gone_at='walkpic' WHERE gone_at IS NULL AND name NOT LIKE '%walk%'")
    e.execute("UPDATE dthpay_seen SET gone_at='walkpic' WHERE at<>'walk' AND gone_at IS NULL")
    e.commit()
    for u in ("manoj", "shavez"):
        me["u"] = u
        open(os.path.join(KEEP, "sum_%s.html" % u), "w", encoding="utf-8").write(hm().replace("<details>", "<details open>", 1))
    e.execute("UPDATE dthpay_in SET gone_at=NULL WHERE gone_at='walkpic'")
    e.execute("UPDATE dthpay_seen SET gone_at=NULL WHERE gone_at='walkpic'")
    e.commit()
    me["u"] = "manoj"
# ---- S1775: the system confirms what agrees; the list has the differences alone
AQ, LQ, AF, AG = {}, [], 0, 0
ansr = lambda **k: cl.post(URL + "/ask/do", json=k)                        # noqa: E731
askd = lambda: dict((a["name"].replace(" ", ""), (a, Z)) for a, Z in AA.asks(e))                       # noqa: E731
lin = lambda k: [(r["state"], r["paid"], r["who"], r["stmt"]) for r in P.lines(e) if r["key"] == k]                # noqa: E731


def swept():
    """Made-up lines: agree, another amount, another name, two alike, none, paid in the Excel already, said before."""
    global AF, AG
    me["u"] = "manoj"
    e.execute("UPDATE dthpay_in SET gone_at='walkauto' WHERE gone_at IS NULL")
    e.commit()
    AQ.update(ok1=stay("Percival Nightingale", "2025-10-03", 1810), ok2=stay("Rowena Applegarth", "2025-10-05", 2210), amt=stay("Cuthbert Larkspur", "2025-10-07", 1330), nm=stay("Ottoline Fairweather", "2025-10-09", 1777),
              tw1=stay("Jemima Puddleton", "2025-10-11", 640), tw2=stay("Jemima Puddleton", "2025-10-11", 640), xl=stay("Horatio Greenfinch", "2025-10-13", 990, "Oct-25"), un=stay("Isolde Merrymount", "2025-10-20", 720))
    e.commit()
    LQ[:] = [("Percival Nightingale", "2025-10-03", 1810), ("Rowena Applegarth", "2025-10-05", 2210), ("Cuthbert Larkspur", "2025-10-07", 1530), ("Ottiline Fayrwethir", "2025-10-09", 1777), ("Jemima Puddleton", "2025-10-11", 640),
             ("Horatio Greenfinch", "2025-10-13", 1190), ("Zebedee Quux", "2025-10-15", 505)]
    AF = add("Ayushman Oct 2025 walk.pdf", pdf([(n, ("", d, d), v) for n, d, v in LQ], sum(v for _, _, v in LQ), "AYUSHMAN PATHOLOGY PAYMENT OCTOBER 2025"))
    AG = add("TPA Oct 2025 walk.pdf", pdf([(LQ[0][0], ("", LQ[0][1], LQ[0][1]), 1810)] * 3, 9999, "TPA PATHOLOGY OCTOBER 2025"))
    wait()
    for r in state(AF)[0]:
        if r["name"].replace(" ", "").startswith("Ott"):
            AQ["like"] = r["x"] and X.alike(X.fold(r["name"]), r["x"]["fold"])
    b, L0 = money(), set(x["key"] for x in P.left(e))
    AQ["b"], AQ["L0"] = b, L0
    e.commit()
    hold = set((AF, r["n"]) for r in state(AF)[0] if r["name"].replace(" ", "").startswith("Ott"))
    e.commit()
    out = AA.sweep(e, hold)
    AQ["st"] = dict(out).get(AF)
    L1 = set(x["key"] for x in P.left(e))
    return [i for i, _ in out] == [AF] and L0 - L1 == {AQ["ok1"], AQ["ok2"]}, (out, sorted(L0 - L1), AQ["ok1"], AQ["ok2"], AQ.get("like"))


ok("W75 a statement that adds up is confirmed by the system: exactly the cases that agree are paid; one that does not add up is left alone", swept)
ok("W76 the record says it was the system: on the statement, on each line and in the log", lambda: (lambda s_: (s_[:2] == ("system", "system") and set(q[2] for q in lin(AQ["ok1"]) + lin(AQ["ok2"])) == {"system"} and one("SELECT who FROM dthpay_log WHERE stmt=? AND what LIKE 'confirmed by the system%'", AQ["st"]) == ("system",)
                                                                                                          and "Confirmed by the system" in see(AF).get_data(as_text=True), s_))(one("SELECT who, closed_by FROM dthpay_stmt WHERE id=?", AQ["st"])))
ok("W77 the statement's money is whole: its lines are the printed total, those asked too, and his own figures of 2026 do not move", lambda: (lambda n: (one("SELECT ROUND(SUM(paid),2) FROM dthpay_line WHERE stmt=? AND gone_at IS NULL", AQ["st"])[0] == sum(v for _, _, v in LQ) and n[4] == AQ["b"][4], n[4]))(money()))


def asked():
    Q_ = askd()
    k = dict((n, a["kind"]) for n, (a, _) in Q_.items())
    h = hm()
    sc = h.split("id=asks>")[1].split("</section>")[0]
    return (k == {"CuthbertLarkspur": "amt", "OttilineFayrwethir": "name", "JemimaPuddleton": "find", "ZebedeeQuux": "find"} and "Only these 4 need an answer" in sc and "Percival" not in sc and "do not add up to the printed total" in sc
            and "1,330" in sc and "1,530" in sc and {AQ["amt"], AQ["nm"]} <= AA.waiting(e) and SS.held(e)[AQ["amt"]]["t"] == "q" and AQ["amt"] in [x["key"] for x in P.left(e)]), (k, sc[:200])


ok("W78 the list has the differences alone: another amount, another name, two cases alike, no case; and the statement that does not add up. Their cases stay unpaid", asked)
ok("W79 a case the Excel has as paid is not asked, whatever the amount", lambda: ("Horatio" not in hm().split("id=asks>")[1].split("</section>")[0] and len(lin(AQ["xl"])) == 1, lin(AQ["xl"])))


def bad_taps():
    b, Q_ = money(), askd()
    i = Q_["CuthbertLarkspur"][0]["id"]
    r = [ansr(a="yes", id=i, key=AQ["un"]).status_code, ansr(a="yes", id=i, key="").status_code, ansr(a="yes", id=10 ** 7, key=AQ["amt"]).status_code, ansr(a="back", id=i).status_code, ansr(a="what", id=i).status_code, cl.post(URL + "/ask/do", data="x").status_code]
    return r == [400] * 5 + [415] and money() == b, r


ok("W80 a tap with a wrong case, a wrong line or nothing to take back changes nothing", bad_taps)


def eyes2():
    out, i = [], askd()["CuthbertLarkspur"][0]["id"]
    me["u"] = "shavez"
    h = hm()
    out.append("ये 4 लाइनें बताएँ" in h and "data-ask=" in h and "Only these" not in h)
    me["u"] = next(iter(P.W.desk_logins()))
    h = hm()
    out.append("Cuthbert" in h and "data-ask=" not in h and ansr(a="yes", id=i, key=AQ["amt"]).status_code == 403)
    for u in ("darpan", ""):
        me["u"] = u
        out.append("Cuthbert" not in hm() and ansr(a="yes", id=i, key=AQ["amt"]).status_code == 403)
    me["u"] = "manoj"
    return all(out), out


ok("W81 Shavez has the list in Hindi; Dr Bhawna sees it, without the buttons; anybody else, nothing", eyes2)
me["u"] = "manoj"


def answer():
    Q_ = askd()
    r = [ansr(a="yes", id=Q_["CuthbertLarkspur"][0]["id"], key=AQ["amt"]).status_code, ansr(a="no", id=Q_["OttilineFayrwethir"][0]["id"]).status_code]
    k = [K_ for K_ in [KK.code(z) for z in Q_["JemimaPuddleton"][1]] if K_ in (AQ["tw1"], AQ["tw2"])]
    r.append(ansr(a="yes", id=Q_["JemimaPuddleton"][0]["id"], key=k[0]).status_code)
    tot = one("SELECT ROUND(SUM(paid),2) FROM dthpay_line WHERE stmt=? AND gone_at IS NULL", AQ["st"])[0]
    lf = set(x["key"] for x in P.left(e))
    df = cl.get(URL + "/diff").get_data(as_text=True)
    return r == [200] * 3 and len(k) == 2 and lin(AQ["amt"]) == [("paid", 1530, "manoj", AQ["st"])] and AQ["amt"] not in lf and AQ["nm"] in lf and len({AQ["tw1"], AQ["tw2"]} & lf) == 1 and tot == sum(v for _, _, v in LQ) and list(askd()) == ["ZebedeeQuux"] and "Only 1 needs an answer" in hm() and one("SELECT decided FROM dthpay_line WHERE key=? AND gone_at IS NULL", AQ["amt"]) == ("ok",) and "Cuthbert" in df, (r, lin(AQ["amt"]), list(askd()))


ok("W82 one tap a line: Yes marks that case paid with DTH's rupees and his name; No keeps it unpaid; it leaves the list, and under Differences it stands as accepted", answer)


def change2():
    A_ = [a for a in AA.all_(e, " AND ans IS NOT NULL") if a["name"].startswith("Cuthbert")][0]
    twice = ansr(a="yes", id=A_["id"], key=AQ["amt"]).status_code
    b = ansr(a="back", id=A_["id"]).status_code
    ok_ = AQ["amt"] in set(x["key"] for x in P.left(e)) and "CuthbertLarkspur" in askd() and lin(AQ["amt"]) == []
    c_ = ansr(a="no", id=A_["id"]).status_code
    return (twice, b, c_) == (400, 200, 200) and ok_ and AQ["amt"] in set(x["key"] for x in P.left(e)), (twice, b, c_)


ok("W83 an answer can be changed", change2)


def by_ipd_():
    e.execute("UPDATE admissions SET ipd='770099' WHERE id=?", (int(AQ["un"][1:]),))
    e.commit()
    i = askd()["ZebedeeQuux"][0]["id"]
    a = [ansr(a="ipd", id=i, ipd=x).status_code for x in ("", "99887766")]
    b = ansr(a="ipd", id=i, ipd="770099").status_code
    return a == [400, 400] and b == 200 and lin(AQ["un"]) == [("paid", 505, "manoj", AQ["st"])] and not askd() and "Nothing needs an answer" in hm(), (a, b)


ok("W84 a line with no case: its IPD typed, that case is paid", by_ipd_)


def taken():
    me["u"] = "shavez"
    a = act(a="undo", id=AF).status_code
    me["u"] = "manoj"
    b = act(a="undo", id=AF).status_code
    same = set(x["key"] for x in P.left(e)) == AQ["L0"] and money() == AQ["b"]
    e.commit()
    c_ = AA.sweep(e)
    how = [r["how"] for r in state(AF)[0]]
    return a == 400 and b == 200 and same and not c_ and not AA.all_(e) and "taken back: it waits" in hm() and how.count("ask") == 0, (a, b, same, c_, how)


ok("W85 he alone takes the whole statement back: every case and figure as before; the system does not confirm it again, and his answers are kept for the confirm by hand", taken)


def by_itself():
    """As it runs on the server: a PDF comes, is read, and is confirmed with nobody's tap; another adds up only after its total is put right."""
    X.LATER = LATER
    try:
        x1, x2 = stay("Barnabus Ravenscroft", "2025-11-04", 1115), stay("Clementine Ashdown", "2025-11-06", 1225)
        e.commit()
        i = add("Ayushman Nov 2025 walk.pdf", pdf([("Barnabus Ravenscroft", ("", "2025-11-04", "2025-11-04"), 1115)] + [("Hepzibah Crumb", ("", "2025-11-08", "2025-11-08"), 415), ("Mortimer Ives", ("", "2025-11-09", "2025-11-09"), 315)], 1845, "AYUSHMAN PATHOLOGY PAYMENT NOVEMBER 2025"))
        n = add("TPA Nov 2025 walk.pdf", pdf([("Clementine Ashdown", ("", "2025-11-06", "2025-11-06"), 1225), ("Lavinia Thrupp", ("", "2025-11-07", "2025-11-07"), 525), ("Septimus Vale", ("", "2025-11-10", "2025-11-10"), 625)], 9000, "TPA PATHOLOGY NOVEMBER 2025"))
        e.execute("UPDATE admissions SET scheme='tpa' WHERE id=?", (int(x2[1:]),))
        e.commit()
        wait()

        def till(k):
            for _ in range(60):
                if lin(k):
                    return True
                time.sleep(.5)
            return False
        a = till(x1)
        b = not lin(x2)
        r = act(a="total", id=n, v="2375").status_code
        c_ = till(x2)
        return a and b and r == 200 and c_ and {q[2] for q in lin(x1) + lin(x2)} == {"system"} and len(askd()) == 4, (a, b, r, c_, list(askd()))
    finally:
        X.LATER = None


ok("W86 as on the server: a PDF comes and what agrees is paid with nobody's tap; one that did not add up, as soon as its total is put right", by_itself)


def paper_same():
    f = X.lookup(e)
    n = [r["name"] for r in f["stays"] if any(w_ in r["name"] for w_ in ("Percival", "Barnabus", "Hepzibah"))]
    for i, k in (("Hepzibah Crumb", "2025-11-08"), ("Barnabus Ravenscroft", "2025-11-04")):
        sline(i, k, 415 if i[0] == "H" else 1115)
    e.commit()
    g = [r["name"] for r in X.lookup(e)["stays"] if any(w_ in r["name"] for w_ in ("Barnabus", "Hepzibah"))]
    return not n and not g, (n, g)


ok("W87 what a confirmed statement has paid is not sent to be looked for on paper", paper_same)


def fails():
    f, AA.asks = AA.asks, lambda c: 1 / 0
    try:
        a = cl.get(URL)
    finally:
        AA.asks = f
    h = a.get_data(as_text=True)
    return a.status_code == 200 and "The lines to answer cannot be shown now" in h and "id=pdfs" in h and "Truly left" in h, a.status_code


ok("W88 if the list fails, the page opens without it", fails)
if KEEP and AA:
    for u in ("manoj", "shavez"):
        me["u"] = u
        open(os.path.join(KEEP, "ask_%s.html" % u), "w", encoding="utf-8").write(hm())
    me["u"] = "manoj"
e.execute("UPDATE dthpay_in SET gone_at=NULL WHERE gone_at='walkauto'")
e.commit()
# ---- S1777: every unpaid case by year, month and patient, with the entry on its row
TQ, tdo = {}, (lambda **k: cl.post(URL + "/tree/do", json=k))              # noqa: E731
tsec = lambda h: h.split("<section id=unpaid>")[1].split("</section>")[0]  # noqa: E731
owes = lambda: set(x["key"] for x in P.left(e))                            # noqa: E731
handl = lambda k: [(r["state"], r["month"], r["paid"], r["note"], r["who"]) for r in P.lines(e, " AND key=?", (k,))]                  # noqa: E731


def tree1():
    me["u"] = "manoj"
    TQ.update(a=stay("Balthazar Finch", "2025-06-03", 1310), b=stay("Cordelia Swift", "2025-06-21", 2420), c=stay("Dorothea Lark", "2025-08-02", 530), d=stay("Erasmus Heron", "2024-05-11", 640), x=stay("Florian Teal", "2025-06-09", 750, "Aug-25"), z=stay("Griselda Rook", "2006-06-24", 860))
    e.execute("UPDATE admissions SET fy='2024-25' WHERE id=?", (int(TQ["d"][1:]),))
    e.execute("UPDATE admissions SET fy='2026-27', month='2026-06', dod='2006-06-26' WHERE id=?", (int(TQ["z"][1:]),))
    e.commit()
    at = dict((x["key"], (fy, mo)) for fy, M in TT.tree(e) for mo, q in M for x in q)
    return [at.get(TQ[k]) for k in "abcdxz"] == [("2025-26", "2025-06"), ("2025-26", "2025-06"), ("2025-26", "2025-08"), ("2024-25", "2024-05"), None, ("2026-27", "2026-06")] and set(at) == owes(), [at.get(TQ[k]) for k in "abcdxz"]


ok("W89 every unpaid case stands once, under its financial year and month; a day written wrong in the register does not make a year of its own; a paid one is not there", tree1)


def tree2():
    h, S = tsec(hm()), TT.sums(TT.tree(e))
    L = P.left(e)
    ys = [y for y in S if y and "|" not in y]
    ms = [k for k in S if "|" in k]
    rows_ = _re.findall(r"class=tp data-g='([^']*)'", h)
    seq = [h.index(n) for n in ("Dorothea Lark", "Cordelia Swift", "Balthazar Finch", "Erasmus Heron")]
    return (S[""] == [len(L), round(sum(x["ours"] or 0 for x in L))] and sum(S[y][0] for y in ys) == sum(S[k][0] for k in ms) == len(L) and abs(sum(S[k][1] for k in ms) - S[""][1]) <= 40 and len(rows_) == len(L) and all(rows_.count(k) == S[k][0] for k in ms)
            and seq == sorted(seq) and h.count("<details class=ty>") == len(ys) and h.count("<details class=tm>") == len(ms) and "<details open" not in h), (S[""], len(rows_), seq)


ok("W90 the sums: patients make the month, months the year, years the total of the receivable; the newest first; closed until tapped", tree2)


def tree3():
    b, n0 = money(), len(owes())
    r = tdo(key=TQ["a"], v="paid", month="2025-08", paid="1,250", note="as per the bank")
    j, L = r.get_json(), P.left(e)
    k = [q for q in e.execute("SELECT stmt FROM dthpay_line WHERE key=? AND gone_at IS NULL", (TQ["a"],))]
    return r.status_code == 200 and len(L) == n0 - 1 and handl(TQ["a"]) == [("paid", "2025-08", 1250, "As per the bank", "manoj")] and k == [(None,)] and j["sums"] == TT.sums(TT.tree(e)) and j["off"] and "Aug 2025" in j["word"] and money()[2] == b[2] and "Balthazar" in tsec(hm()).split("Entered by hand")[1], (r.status_code, len(L), n0, k, j["sums"] == TT.sums(TT.tree(e)), money()[2] == b[2], _re.findall("Entered by hand: .{4}", hm()))


ok("W91 paid by DTH, entered on the row: the month, the rupees and the note are kept with his name, the case leaves the list, the new sums come back; the money received does not move", tree3)


def tree4():
    import lab_discharge as LD
    b, L0 = money(), owes()
    r = [tdo(key=TQ["b"], v="cash", note="receipt seen").status_code, tdo(key=TQ["c"], v="same").status_code, tdo(key=TQ["c"], v="same", note="IPD 77").status_code, tdo(key=TQ["d"], v="other").status_code]
    pd, w = P.paid(e), LD.dth_paid(e)
    o = oldp("?show=all&alt=Cordelia")
    return r == [200, 400, 200, 200] and L0 - owes() == {TQ["b"], TQ["c"], TQ["d"]} and not {TQ["b"], TQ["c"], TQ["d"]} & set(pd) and w.get(TQ["b"]) == "Patient paid cash" and money()[2] == b[2] and "Patient paid cash" in o and "Cordelia" in tsec(hm()).split("Entered by hand")[1], (r, w.get(TQ["b"]))


ok("W92 the patient paid cash, not Ayushman or TPA, part of another stay (its IPD is asked): DTH owes nothing for it, and it is not counted as paid by DTH; the patient list has it as settled", tree4)


def tree5():
    n0 = owes()
    r = tdo(key=TQ["z"], v="unpaid", note="asked twice")
    h = tsec(hm())
    return r.status_code == 200 and not r.get_json()["off"] and owes() == n0 and "Checked: not paid · Asked twice" in h and P.said(e)[TQ["z"]]["state"] == "unpaid", r.status_code


ok("W93 looked for and not paid: it stays on the list, with that and the note on its row", tree5)


def tree6():
    q = stay("Hesper Plover", "2025-09-14", 910)
    e.execute("INSERT INTO dthpay_ask (inn, n, stmt, kind, key, name, amt, lines, at) VALUES (999999,0,999999,'amt',?,'walk',1,'[]','walk')", (q,))
    e.commit()
    b, L0 = money(), owes()
    r = [tdo(key=TQ["z"], v="?").status_code, tdo(key=TQ["z"], v="paid").status_code, tdo(key=TQ["z"], v="paid", month="2031-01", paid=5).status_code, tdo(key=TQ["z"], v="paid", month="2026-07", paid="abc").status_code, tdo(key="x0", v="cash").status_code, tdo(key=TQ["x"], v="cash").status_code, tdo(key=q, v="cash").status_code, tdo(key=TQ["z"], v="gift").status_code, cl.post(URL + "/tree/do", data="x").status_code]
    h = tsec(hm())
    good = r == [400] * 8 + [415] and money() == b and owes() == L0 and "data-key='%s'" % q not in h and "Hesper" in h
    e.execute("DELETE FROM dthpay_ask WHERE at='walk'")
    e.commit()
    return good, r


ok("W94 a wrong entry changes nothing: no choice, no month, a month to come, letters for rupees, another case, one the Excel has as paid, one that waits for its answer above", tree6)


def tree7():
    out = []
    me["u"] = "shavez"
    h = tsec(hm())
    out.append("सब unpaid केस" in h and "data-key=" in h and "मरीज़ ने cash दिया" in h and "All unpaid" not in h)
    me["u"] = next(iter(P.W.desk_logins()))
    h = tsec(hm())
    out.append("Griselda" in h and "data-key=" not in h and "data-undo=" not in h and tdo(key=TQ["z"], v="cash").status_code == 403)
    for u in ("darpan", ""):
        me["u"] = u
        out.append("Griselda" not in hm() and tdo(key=TQ["z"], v="cash").status_code == 403)
    me["u"] = "manoj"
    return all(out), out


ok("W95 Shavez has it in Hindi and enters; Dr Bhawna sees it, without the entries; anybody else, nothing", tree7)
me["u"] = "manoj"


def tree8():
    r = [tdo(key=TQ[k], v="").status_code for k in "abcd"]
    return r == [200] * 4 and {TQ[k] for k in "abcd"} <= owes() and not any(handl(TQ[k]) for k in "abcd"), r


ok("W96 an entry taken back: the case is on the list again, as before", tree8)


def tree9():
    f, TT.tree = TT.tree, lambda c: 1 / 0
    try:
        h = hm()
    finally:
        TT.tree = f
    t = []
    for _ in range(3):
        a = time.time()
        TT.section(e, "manoj", lambda h_, e_: e_)
        t.append(time.time() - a)
    return "cannot be listed now" in h and "id=pdfs" in h and "Truly left" in h and min(t) < .6, [round(q, 2) for q in t]


ok("W97 if the list fails, the page opens without it; the list itself takes no time to notice", tree9)
if KEEP and TT:
    f, names = P.left, ("Balthazar", "Cordelia", "Dorothea", "Erasmus", "Griselda", "Hesper", "Thaddeus", "Winifred", "Lysander", "Crispin")
    P.left = lambda c: [x for x in f(c) if x["name"].startswith(names)]
    for u in ("manoj", "shavez"):
        me["u"] = u
        T_ = (lambda h, e: e) if u == "manoj" else (lambda h, e: h)
        body = ("<section id=sum><h2>What DTH still owes</h2><table><tr><td><b>Truly left</b></td><td class=r><b id=tln>%d</b></td><td class=r><b id=tlv>%s</b></td></tr></table></section>" % (len(P.left(e)), P.inr(sum(x["ours"] for x in P.left(e))))) + TT.section(e, u, T_)
        open(os.path.join(KEEP, "tree_%s.html" % u), "w", encoding="utf-8").write(P.shell(u == "manoj", "DTH payments", "", body, u).get_data(as_text=True))
    P.left = f
    me["u"] = "manoj"
if KEEP and X and KK:
    f = KK.data
    mine = ("Barnaby", "Hortensia", "Octavia", "Gideon", "Ignatius", "Rosalind", "Tobias", "Leopold", "Wilhelmina", "Xanthe", "Yvette", "Quentin")
    g = lambda c: (lambda d: {"stays": [s for s in d["stays"] if s["name"].startswith(mine)], "lines": [q for q in d["lines"] if q["r"]["name"].startswith(mine)], "settled": [q for q in d["settled"] if q["name"].startswith(mine)]})(f(c))         # noqa: E731
    KK.data = g
    for u, n, p in (("manoj", "look.html", ""), ("shavez", "look_sh.html", ""), ("shavez", "print.html", "/print")):
        me["u"] = u
        open(os.path.join(KEEP, n), "w", encoding="utf-8").write(txt(p))
    # the same print with many made-up rows, to see where the pages break
    KK.data = lambda c: (lambda d: {"stays": [dict(s, name="%s %d" % (s["name"], n), a="2025-08-%02d" % (n % 28 + 1), near=None) for n in range(18) for s in d["stays"][:1]], "lines": [dict(q, r=dict(q["r"], n=n), offers=[], listed=False) for n in range(8) for q in d["lines"][-1:]], "settled": []})(g(c))
    open(os.path.join(KEEP, "print_long.html"), "w", encoding="utf-8").write(txt("/print"))
    me["u"] = "manoj"
    open(os.path.join(KEEP, "look_long.html"), "w", encoding="utf-8").write(txt())
    KK.data = f
if X:
    for i in [r[0] for r in e.execute("SELECT id FROM dthpay_in WHERE gone_at IS NULL AND stmt IS NULL AND name NOT LIKE '%walk%'").fetchall()]:
        d = X.load(e, i)
        if d["scheme"] and d["month"]:
            M, s, adds, ask, _ = X.stand(e, d)
            print("      a real file: %s %s, %s, %d lines, adds up: %s, matched %d, to answer %d" % (d["scheme"], d["month"], d["state"], len(M), adds, len(M) - ask, ask))
