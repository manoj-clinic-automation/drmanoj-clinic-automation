# S1206 walk: run against a root (live copy or new). Prints PASS/FAIL per case. Made-up data only.
import sys, os, datetime as dt, importlib, sqlite3, tempfile
root = sys.argv[1]; sys.path.insert(0, root); os.chdir(root)
os.environ["FINANCE_DB"] = os.path.join(tempfile.mkdtemp(), "walk.db"); sqlite3.connect(os.environ["FINANCE_DB"]).close()
fails = 0
def ck(name, cond):
    global fails
    print(("PASS " if cond else "FAIL ") + name); fails += (not cond)
pa = importlib.import_module("purchase_app")
sk = pa.supplier_key("MADEUP PHARMA")
def paper(no, day, vend=sk):
    return {"id": hash(no) % 1000 + 1, "bill_no": no, "_vendor": (vend,), "_date": day, "_md": None, "bill_date": str(day)}
b = {"id": 1, "bill_no": "15496", "supplier": "MADEUP PHARMA", "bill_date": "2026-09-10"}
d1, d2 = dt.date(2026, 9, 10), dt.date(2026, 10, 25)
same = lambda s, f: pa.s1189_same_bill(None, s, f, b)[0]
ck("A  new paper reads Marg's number, first paper misread -> one bill", same(paper("15496", d1), paper("7615486", d1)))
ck("B  new paper reads another number -> two bills", not same(paper("15497", d1), paper("7615486", d1)))
ck("C  both read Marg's number -> one bill", same(paper("15496", d1), paper("15496", d1)))
ck("D  dealer not read -> two bills", not same(paper("15496", d1, "OTHER"), paper("7615486", d1, "OTHER")))
ck("E  Marg's number but the dates differ -> two bills", not same(paper("15496", d1), paper("7615486", d2)))
ck("F  same numbers read, dates differ -> two bills", not same(paper("15496", d1), paper("15496", d2)))
sr = importlib.import_module("scan_register")
def dealer(state, n=None):
    d = {"state": state, "key": "mannat", "name": "MANNAT PHARMA", "net_p": 2570400, "diff_p": 0, "bills": [{"amount_p": 352800, "bill_no": "M1", "bill_date": "2026-11-05", "id": 1, "scan": None, "day": "2026-11-05"}],
         "summary": {"day": "2026-12-02", "id": 395}, "answer": {}}
    if n is not None:
        d["s1200"] = {"misread": n, "lines_p": 2568000, "figure_p": 2570400}
    return d
w = sr._s750_words(dealer("agrees", 3))
ck("G  row 7 words of an S1200 dealer say '3 lines misread'", "3 lines misread by the reader" in w)
ck("H  one line misread -> 'line', singular", "(1 line misread" in sr._s750_words(dealer("agrees", 1)))
ck("I  a dealer S1200 did not judge -> no note", "misread" not in sr._s750_words(dealer("agrees")))
ck("J  a differing dealer never gets the note", "misread" not in sr._s750_words(dealer("differs", 2)))
try:
    dk = dealer("agrees", 3); dk["summary"] = {"day": "2026-12-02"}
    h = sr._s750_line(None, dk, "2026-11", "/finance")
    h = h if isinstance(h, str) else " ".join(map(str, h))
    ck("K  row 7's line itself carries the note", "3 lines misread" in h)
except Exception as e:
    ck("K  row 7's line itself carries the note (%r)" % (e,), False)
if hasattr(sr, "_s750_dealers_build_before_s1206"):
    dd = dealer("agrees", 2); dd["words"] = "x · by the paper's own total (2 lines misread by the reader) · by the paper's own total (2 lines misread by the reader)"
    sr._s750_dealers_build_before_s1206 = lambda *a, **k: [dd, dealer("agrees")]
    out = sr._s750_dealers_build(None, "2026-11")
    ck("L  d['words'] says it once", out[0]["words"].count("misread") == 1 and "words" not in out[1])
else:
    ck("L  d['words'] says it once (no S1206 block)", False)
print("FAILS", fails)
