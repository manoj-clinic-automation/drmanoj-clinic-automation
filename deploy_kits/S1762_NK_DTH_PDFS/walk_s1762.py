#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1762.py -- S1762_NK_DTH_PDFS (NK Pathology, S829, 31-Dec-2026). The real pages of $FIN on COPIES of finance.db ($DB) and lab.db ($LABDB), every lab module mounted as on the
server. The PDFs are made up here. The files before the kit are the control. KEEP=<folder>: also writes the pages. Finds its own rows by the names it gave them."""
import atexit
import os
import re
import sqlite3
import sys
import time

FIN, DB, LABDB, ASSETS, TMP = (os.environ[k] for k in ("FIN", "DB", "LABDB", "ASSETS", "TMP"))
os.makedirs(os.path.join(TMP, "home", "cache", "month"), exist_ok=True)
os.environ.update(FINANCE_DB=DB, FIN_DB=DB, LAB_DB=LABDB, LAB_HOME=os.path.join(TMP, "home"), LAB_ASSETS_DB=ASSETS, ASSETS_DB=ASSETS, FEED_LOCK=os.path.join(TMP, "lock"))
sys.path.insert(0, FIN)
os.chdir(TMP)
R, TOTAL = [], 20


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
import lab_journey as J                                                    # noqa: E402
import lab_month as LM                                                     # noqa: E402

app = Flask("fin")
lab_door.init(app, db)
cl = app.test_client()
URL = "/finance/lab/dthpay"
try:
    import lab_dthpdf as X
except ImportError:
    X = None
e = sqlite3.connect(LABDB)
one = lambda q, *a: e.execute(q, a).fetchone()                             # noqa: E731
page = lambda: cl.get(URL).get_data(as_text=True)                          # noqa: E731
now = J.today()[:7]
TAG = "zz%d" % (time.time() % 100000)


def pdf(word, n=1):
    """A small real PDF of n pages, its text made up."""
    o, kids = ["<</Type/Catalog/Pages 2 0 R>>", "", "<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"], []
    for i in range(n):
        s = "BT /F1 12 Tf 50 700 Td (%s page %d) Tj ET" % (word, i + 1)
        o += ["<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Contents %d 0 R/Resources<</Font<</F1 3 0 R>>>>>>" % (len(o) + 2), "<</Length %d>>stream\n%s\nendstream" % (len(s), s)]
        kids.append("%d 0 R" % (len(o) - 1))
    o[1] = "<</Type/Pages/Count %d/Kids[%s]>>" % (n, " ".join(kids))
    b, at = "%PDF-1.4\n", []
    for i, x in enumerate(o):
        at.append(len(b))
        b += "%d 0 obj\n%s\nendobj\n" % (i + 1, x)
    return (b + "xref\n0 %d\n0000000000 65535 f \n%strailer<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % (len(o) + 1, "".join("%010d 00000 n \n" % x for x in at), len(o) + 1, len(b))).encode("latin-1")


def add(name, b, **h):
    from urllib.parse import quote
    return cl.post(URL + "/in", data=b, headers=dict({"Content-Type": "application/pdf", "X-File-Name": quote(name)}, **h))


row = lambda name: one("SELECT id, scheme, month, pages, text, gone_at, who FROM dthpay_in WHERE name=? ORDER BY id DESC", name)      # noqa: E731
money = lambda: (one("SELECT COUNT(*), COALESCE(SUM(total),0) FROM dthpay_stmt"), one("SELECT COUNT(*) FROM dthpay_line"), dict(P.received(e)), len(P.paid(e)), [LM.dth_paid(e, m) for m in ("2026-04", "2026-05", "2026-11", "2026-12")])      # noqa: E731
with app.test_request_context("/"):
    P.ensure(e)
    e.commit()
    was = money()

N = [("Ayushman Nov 2026.pdf", "ayushman", "2026-11"), ("TPA November 2026.pdf", "tpa", "2026-11"), ("ayushman_oct-26.PDF", "ayushman", "2026-10"), ("TPA_Sept26 (1).pdf", "tpa", "2026-09"),
     ("Aayushman August.pdf", "ayushman", "2026-08"), ("AyushmanJuly2026.pdf", "ayushman", "2026-07"), ("NK TPA 05-2026.pdf", "tpa", "2026-05"), ("tpa 2026-06.pdf", "tpa", "2026-06"),
     ("Ayushman Novmber 2025.pdf", "ayushman", "2025-11"), ("Ayushman Jan 2025-26.pdf", "ayushman", "2026-01"), ("ayushman TPA nov.pdf", "both", "2026-11"), ("tpajun26.pdf", "tpa", "2026-06"),
     ("AYUSHMAN DECEMBER.pdf", "ayushman", "2026-12"), ("DTH TPA Apr'26.pdf", "tpa", "2026-04"), ("ayushman may 26 final.pdf", "ayushman", "2026-05"), ("PMJAY march 2026.pdf", "ayushman", "2026-03")]
ok("W01 the kind and the month by the file's name, %d ways of writing it" % len(N), lambda: (lambda bad: (not bad, bad))([(n, X.guess(n, "2026-12")) for n, k, m in N if X.guess(n, "2026-12") != (k, m)]))
Q = [("statement.pdf", None, None), ("Ayushman.pdf", "ayushman", None), ("Nov 2026.pdf", None, "2026-11"), ("TPA Oct Nov 2026.pdf", "tpa", None), ("IMG-20261231-WA0001.pdf", None, None),
     ("TPA 30-11-2026.pdf", "tpa", None), ("Ayushman Nov 2027.pdf", "ayushman", None), ("tpa 2019-05.pdf", "tpa", None), ("scan 12.pdf", None, None)]
ok("W02 a name that does not say it is never guessed", lambda: (lambda bad: (not bad, bad))([(n, X.guess(n, "2026-12")) for n, k, m in Q if X.guess(n, "2026-12") != (k, m)]))
ok("W03 paid the month after, over the year's end too", lambda: ((X.after("2026-11"), X.after("2026-12")) == ("2026-12", "2027-01"), ""))
ok("W04 the page has one button for all the PDFs, above the form by hand", lambda: (lambda h: ("id=pdfin type=file" in h and " multiple" in h and 0 < h.index("id=pdfs") < h.index("id=byhand"), ""))(page()))
A, B, C, D = "Ayushman Nov 2025 %s.pdf" % TAG, "TPA Oct 2025 %s.pdf" % TAG, "%s kuch.pdf" % TAG, "TPA <img src=x onerror=alert(1)> Sep 2025 %s.pdf" % TAG
a = pdf("Alpha" + TAG, 3)
ok("W05 four PDFs go in, one after another", lambda: (lambda r: (all(x.status_code == 200 and x.get_json()["ok"] for x in r), [x.data[:80] for x in r]))([add(A, a), add(B, pdf("Beta" + TAG)), add(C, pdf("Gamma" + TAG)), add(D, pdf("Delta" + TAG))]))
ok("W06 kept with the kind, the month, the pages and the text read here", lambda: (lambda r: (r[1:4] == ("ayushman", "2025-11", 3) and "Alpha" + TAG in r[4] and r[6] == "manoj", r[:4]))(row(A)))
h0 = page()
ok("W07 the page says what each is and when it was paid", lambda: ("<b>Ayushman</b> · %s" % P.mn("2025-11") in h0 and "paid in %s" % P.mn("2025-12") in h0 and "3 pages" in h0, re.findall("<section id=pdfs>.{600}", h0, re.S)))
ok("W08 only the unclear one is asked about, on top of the others", lambda: (lambda s: ("Which kind, and which month?" in s and s.index(C) < s.index(A) and s.count("<details>") >= 3, ""))(h0.split("<section id=pdfs>")[1].split("id=byhand")[0]))
ok("W09 the same PDF again is not kept twice, whatever its name", lambda: (lambda r: (r.get_json().get("had") == 1 and one("SELECT COUNT(*) FROM dthpay_in WHERE name LIKE ?", "%" + TAG + "%")[0] == 4, r.data[:80]))(add("other %s.pdf" % TAG, a)))
ok("W10 what is not a PDF, or too big, is refused with a word", lambda: (lambda r: ([x.status_code for x in r] == [400, 413] and "not a PDF" in r[0].get_json()["error"], [x.status_code for x in r]))([add("x.pdf", b"hello" * 300), add("y.pdf", b"%PDF" + b"0" * 20000001)]))
ok("W11 he answers for the unclear one", lambda: (lambda r: (r.status_code == 200 and row(C)[1:3] == ("tpa", "2025-08") and "Which kind, and which month?" not in page().split("id=byhand")[0].split(C)[0][-900:], r.data[:90]))(cl.post(URL + "/in/do", json={"a": "set", "id": row(C)[0], "kind": "tpa", "month": "2025-08"})))
ok("W12 a wrong answer is not saved", lambda: (lambda r: (r == [400] * 4 and row(C)[1:3] == ("tpa", "2025-08"), r))([cl.post(URL + "/in/do", json=dict({"a": "set", "id": row(C)[0]}, **k)).status_code for k in ({"kind": "", "month": "2025-08"}, {"kind": "tpa", "month": ""}, {"kind": "tpa", "month": "2031-01"}, {"kind": "x", "month": "2025-08"})]))
ok("W13 the PDF opens as it was", lambda: (lambda r: (r.status_code == 200 and r.data == a and r.mimetype == "application/pdf" and "no-store" in r.headers["Cache-Control"], r.status_code))(cl.get(URL + "/in/file?id=%d" % row(A)[0])))
ok("W14 a file's name can do nothing on the page", lambda: ("<img src=x" not in h0 and "&lt;img src=x" in h0 and TAG in h0, ""))


def others():
    i, out = row(B)[0], []
    me["u"] = "shavez"
    h = page()
    out.append("सब PDF चुनें" in h and "id=pdfin" in h and "Choose all" not in h and add("TPA Jul 2025 %s.pdf" % TAG, pdf("Eps" + TAG)).status_code == 200)
    KEEP and open(os.path.join(KEEP, "shavez.html"), "w", encoding="utf-8").write(h)
    me["u"] = next(iter(P.W.desk_logins()))
    h = page()
    out.append(TAG in h and "id=pdfin" not in h.split("id=byhand")[0] and "data-in" not in h.split("<script>")[0] and add("q.pdf", pdf("q" + TAG)).status_code == 403 and cl.post(URL + "/in/do", json={"a": "gone", "id": i}).status_code == 403)
    for u in ("darpan", ""):
        me["u"] = u
        out.append(add("q.pdf", pdf("q" + TAG)).status_code == 403 and cl.post(URL + "/in/do", json={"a": "gone", "id": i}).status_code == 403 and cl.get(URL + "/in/file?id=%d" % i).data[:4] != b"%PDF")
    me["u"] = "manoj"
    return all(out) and row(B)[5] is None, out


KEEP = os.environ.get("KEEP")
ok("W15 Shavez adds, in Hindi; Dr Bhawna sees and changes nothing; anybody else, nothing", others)
me["u"] = "manoj"
ok("W16 a post without the page's own header is refused", lambda: (lambda r: (r == 415, r))(cl.post(URL + "/in", data=a, content_type="application/pdf").status_code))
ok("W17 a file taken off leaves the page, and is kept with a mark", lambda: (lambda r: (r.status_code == 200 and row(B)[5] and B not in page() and cl.get(URL + "/in/file?id=%d" % row(B)[0]).status_code == 404, r.data[:80]))(cl.post(URL + "/in/do", json={"a": "gone", "id": row(B)[0]})))
ok("W18 nothing is paid and no figure of DTH's money moves by the PDFs", lambda: (one("SELECT COUNT(*) FROM dthpay_in WHERE name LIKE ?", "%" + TAG + "%")[0] == 5 and money() == was, ""))


def hand():
    r = cl.post(URL + "/do", json={"a": "new", "kind": "tpa", "month": "2026-04", "total": "4321.5"})
    i = int(r.get_json()["go"].split("=")[1])
    x = cl.get(URL + "/s?id=%d" % i)
    d = cl.post(URL + "/do", json={"a": "drop", "id": i})
    return "Type a statement by hand" in page() and x.status_code == 200 and d.get_json()["ok"], (r.data[:80], x.status_code)


ok("W19 the way by hand works as before, folded below", hand)


def broken():
    s, X.section = X.section, lambda *k: 1 / 0
    try:
        h = cl.get(URL)
    finally:
        X.section = s
    return h.status_code == 200 and "can still be typed below" in h.get_data(as_text=True) and "<details open" not in "", h.status_code


ok("W20 if the PDFs' part fails, the page and the way by hand still open", broken)
if KEEP:
    open(os.path.join(KEEP, "manoj.html"), "w", encoding="utf-8").write(h0)
