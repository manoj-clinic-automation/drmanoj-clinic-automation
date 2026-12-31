#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1768.py -- S1768_NK_DTH_LOOKUP (NK Pathology, S829, 31-Dec-2026): S1766's walk, then the list to look up on paper (W42 on). The real pages of $FIN on COPIES of finance.db ($DB) and lab.db ($LABDB), every lab module mounted as on the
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
R, TOTAL = [], 50


def ok(n, f):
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
    import lab_dthread as X
except ImportError:
    X = None
e = sqlite3.connect(LABDB, timeout=30)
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
                if (f and abs(X.gap(f, r["doa"])) > 3 and r.get("why") not in ("excel", "home")) or not (x["key"] in ow or x["xl"] or x.get("in")):
                    bad.append(r["n"] + 1)
    return not bad, (n, bad)


ok("W30 the real files waiting: no match has a day more than three off, unless the Excel has it paid for that month or the discharge day is the same; none pays a copy that is not the one owed", real)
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
    ks = [r["x"]["key"] for i in ids if not X.load(e, i)["stmt"] for r in X.stand(e, X.load(e, i))[0] if r["x"]]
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
    return set(a) <= {200} and n == (one("SELECT COUNT(*) FROM dthpay_line WHERE gone_at IS NULL"), one("SELECT COUNT(*), SUM(COALESCE(paid_month,'')<>'') FROM admissions WHERE sheet<>'walk'")) and ask <= 35, (len(ids), "files, to answer", ask)


ok("W41 every real file opens; nobody is marked paid by it; the lines to answer are fewer", nobody)
def sline(name, d, amt, scheme="ayushman", sheet="CREDIT"):
    c = [r[1] for r in e.execute("PRAGMA table_info(stmt_lines)").fetchall()]
    v = {"name": name, "name_key": name.upper(), "date": d, "amount": amt, "scheme": scheme, "sheet": sheet, "file": "walk " + d[:7]}
    v = dict((k, w) for k, w in v.items() if k in c)
    for _, k, ty, nn, df, pk in e.execute("PRAGMA table_info(stmt_lines)").fetchall():
        if nn and df is None and not pk and k not in v:
            v[k] = 0 if "INT" in (ty or "").upper() or "REAL" in (ty or "").upper() else ""
    e.execute("INSERT INTO stmt_lines (%s) VALUES (%s)" % (",".join(v), ",".join("?" * len(v))), tuple(v.values()))


look = lambda: cl.get(URL + "/look")                                       # noqa: E731
txt = lambda: look().get_data(as_text=True)                                # noqa: E731


def paper():
    """Made-up stays on DTH's sheet: one we have not, one we have, one we have under another spelling, a cash one, a small one."""
    me["u"] = "manoj"
    for n, d, v, k, sh in (("Barnaby Thistledown", "2025-08-05", 1200, "ayushman", "CREDIT"), ("Barnaby Thistledown", "2025-08-07", 345, "ayushman", "CREDIT"), ("Cordelia Hawthorne", "2025-08-11", 2100, "tpa", "CREDIT"),
                           ("Evangeline Foxglove", "2025-08-14", 1650, "ayushman", "CREDIT"), ("Montague Periwinkle", "2025-08-15", 1999, None, "PAID"), ("Philippa Snowdrop", "2025-08-16", 150, "ayushman", "CREDIT"),
                           ("Xanthe Woodlark", "2026-02-08", 1333, "ayushman", "CREDIT")):
        sline(n, d, v, k, sh)
    stay("Cordelia Hawthorne", "2025-08-11", 2100)
    stay("Evangelin Foxglov", "2025-08-13", 1650)
    e.commit()
    h = txt()
    return look().status_code == 200 and h.count("Barnaby Thistledown") == 1 and "1,545" in h, h[-300:]


ok("W42 a stay on DTH's monthly sheet with no line in our register is on the list, once, its lines added up", paper)
ok("W43 a stay the register has, under another spelling too, is not", lambda: (lambda h: ("id=lookup" in h and "Cordelia Hawthorne" not in h and "Evangeline Foxglove" not in h, ""))(txt()))
ok("W44 a cash patient and a stay of Rs 200 or less are not", lambda: (lambda h: ("id=lookup" in h and "Montague" not in h and "Philippa Snowdrop" not in h, ""))(txt()))
ok("W45 a statement line still open stands with what DTH's own sheet has, same rupees", lambda: (lambda h: ("Xanthe Woodlark" in h.split("id=openlines")[1] and "same rupees" in h.split("id=openlines")[1], ""))(txt()))


def found():
    k = stay("Barnaby Thistledown", "2025-08-05", 1545)
    e.commit()
    a = "Barnaby Thistledown" not in txt()
    e.execute("UPDATE admissions SET name='-', name_key='-', amount=1 WHERE id=?", (int(k[1:]),))
    e.commit()
    return look().status_code == 200 and a and "Barnaby Thistledown" in txt(), a


ok("W46 once the register has it, it leaves the list", found)


def who():
    me["u"] = "shavez"
    a = txt()
    me["u"] = next(iter(P.W.desk_logins()))
    b = txt()
    me["u"] = "darpan"
    c = txt()
    me["u"] = ""
    d = txt()
    me["u"] = "manoj"
    return "Barnaby" in a and "प्रिंट" in a and "Barnaby" in b and "Barnaby" not in c + d, [len(x) for x in (a, b, c, d)]


ok("W47 Shavez has it in Hindi, Dr Bhawna can read it; anybody else, nothing", who)
ok("W48 the first page has the door to it", lambda: (URL + "/look" in cl.get(URL).get_data(as_text=True), ""))


def reads():
    e.commit()
    q = lambda: [e.execute("SELECT COUNT(*) FROM " + t).fetchone()[0] for t in ("admissions", "stmt_lines", "bills", "dthpay_line", "dthpay_stmt", "dthpay_in", "admissions_labmate")] + [len(P.left(e)), len(P.paid(e))]      # noqa: E731
    a, n = q(), e.execute("PRAGMA data_version").fetchone()
    r = look().status_code
    return r == 200 and a == q() and n == e.execute("PRAGMA data_version").fetchone(), (r, a)


ok("W49 it only reads: no row written, nobody marked paid", reads)


def quick():
    t0 = time.time()
    r = look().status_code
    return r == 200 and time.time() - t0 < 15, round(time.time() - t0, 1)


ok("W50 it opens in good time", quick)
if KEEP and X and hasattr(X, "look"):
    f = X.lookup
    X.lookup = lambda c: (lambda m, o: ([s for s in m if s["name"] in ("Barnaby Thistledown",)], [q for q in o if q["r"]["name"].replace(" ", "") in ("XantheWoodlark", "YvetteCopperpot")]))(*f(c))
    for u, n in (("manoj", "look.html"), ("shavez", "look_sh.html")):
        me["u"] = u
        open(os.path.join(KEEP, n), "w", encoding="utf-8").write(txt())
    me["u"], X.lookup = "manoj", f
if X:
    for i in [r[0] for r in e.execute("SELECT id FROM dthpay_in WHERE gone_at IS NULL AND stmt IS NULL AND name NOT LIKE '%walk%'").fetchall()]:
        d = X.load(e, i)
        if d["scheme"] and d["month"]:
            M, s, adds, ask, _ = X.stand(e, d)
            print("      a real file: %s %s, %s, %d lines, adds up: %s, matched %d, to answer %d" % (d["scheme"], d["month"], d["state"], len(M), adds, len(M) - ask, ask))
