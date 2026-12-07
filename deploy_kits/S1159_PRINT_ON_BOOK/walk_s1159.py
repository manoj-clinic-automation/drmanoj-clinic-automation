#!/usr/bin/env python3
# walk_s1159.py NEWDIR OLDDIR COPYDB [--control] -- kit S1159_PRINT_ON_BOOK. Each check on a fresh copy of COPYDB (a copy of the live
# database) in its own python: NEWDIR (the kit laid over) beside OLDDIR (the live files). --control: NEWDIR is the live folder; the kit's
# own checks must go red. W_ONLY=W1,W2 runs those only. Last line "S1159 walk N/M" or "CONTROL: R/M ...". Prints no phone number.
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile
NEW, OLD, DB = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv
TMP = tempfile.mkdtemp(prefix="w1159_")
ONLY = [x for x in os.environ.get("W_ONLY", "").split(",") if x]
PROBE = r'''
import json, os, sys, sqlite3, datetime as dt
sys.path.insert(0, os.getcwd())
import order_sheet_pdf as P, order_sheet as OS
if "addnew" in sys.argv[1:]:
    _lb = P._layout_before_s1159 if hasattr(P, "_layout_before_s1159") else P.layout
    def _ln(con):
        L = _lb(con)
        L["blocks"].append(dict(name="KEDAR PHARMACEUTICAL", call="", wa="", only_old=False, ticks=dict(whatsapp=False, call=False),
                                rows=[dict(item="WALK NEW LINE", pack="1*10", qty="5 patte", kind="new", ticked=False, aaya=False, marg=True, tag="")]))
        return L
    if hasattr(P, "_layout_before_s1159"):
        P._layout_before_s1159 = _ln
if "boom" in sys.argv[1:] and hasattr(P, "s1159_layout"):
    def _b(*a, **k): raise RuntimeError("forced")
    P.s1159_layout = _b
con = sqlite3.connect(os.environ["FINANCE_DB"]); con.row_factory = sqlite3.Row
now = dt.datetime(2026, 12, 7, 8, 15)
lay = P.layout(con)
pdf = P.build(con, lay, now=now)
pdf2 = P.build(con, now=now)
rows = [dict(block=b["name"], only_old=b["only_old"], kind=r["kind"], item=r["item"], qty=r["qty"], tag=r["tag"], ticked=r["ticked"])
        for b in lay["blocks"] for r in b["rows"]]
import hashlib
print("JSON" + json.dumps(dict(kit=getattr(P, "KIT_S1159", None), s1159=bool(lay.get("s1159")), line=lay["line"], pages=len(lay["pages"]),
      rows=rows, text=P.text_of(pdf), md5=hashlib.md5(pdf).hexdigest(), md5b=hashlib.md5(pdf2).hexdigest(), head=pdf[:8].decode("latin-1"),
      raw=pdf.decode("latin-1")), ensure_ascii=False))
'''
n = [0, 0]; red = []
def dbcopy(tag, sql=()):
    p = os.path.join(TMP, tag + ".db")
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); d = sqlite3.connect(p); s.backup(d); s.close()
    for q in sql:
        d.execute(q)
    d.commit(); d.close(); return p
def run(folder, db, extra=()):
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", PROBE] + list(extra), cwd=folder,
                       env=dict(os.environ, FINANCE_DB=db, PYTHONHASHSEED="0"), capture_output=True, text=True, timeout=300)
    j = [x for x in r.stdout.splitlines() if x.startswith("JSON")]
    if not j:
        raise RuntimeError(re.sub(r"\d{10}", "##########", (r.stderr or r.stdout)[-300:]))
    return json.loads(j[-1][4:])
def chk(name, fn):
    if ONLY and name.split()[0] not in ONLY:
        return
    n[1] += 1
    try:
        ok, why = fn()
    except Exception as e:                                    # noqa: BLE001
        ok, why = False, "error %r" % (e,)
    if ok: n[0] += 1
    else: red.append(name)
    print("%s %s%s" % ("ok  " if ok else "FAIL", name, "" if ok else "  -- " + re.sub(r"\d{10}", "##########", str(why))[:300]))
def xref_ok(raw):
    b = raw.encode("latin-1"); m = re.search(rb"startxref\n(\d+)\n", b); x = int(m.group(1))
    if not b[x:].startswith(b"xref"): return False
    offs = [int(o) for o in re.findall(rb"(\d{10}) 00000 n", b[x:])]
    return all(re.match(rb"%d 0 obj" % (i + 1), b[o:o + 12]) for i, o in enumerate(offs))
ON = "UPDATE setting SET value=value||',print' WHERE key='book.pages'"
_NOW = (__import__("datetime").datetime.utcnow() + __import__("datetime").timedelta(hours=5, minutes=30)).strftime("%Y-%m-%dT%H:%M:%S")
FRESH = "UPDATE order_book_run SET at='%s' WHERE id=(SELECT MAX(id) FROM order_book_run)" % _NOW
P_OFF, P_ON = dbcopy("off", (FRESH,)), dbcopy("on", (ON, FRESH))
TODAY = __import__("datetime").datetime.utcnow() + __import__("datetime").timedelta(hours=5, minutes=30)
TD = TODAY.date().isoformat()
def book_open(db):
    c = sqlite3.connect("file:%s?mode=ro" % db, uri=True); c.row_factory = sqlite3.Row
    return [dict(x) for x in c.execute("SELECT * FROM order_book_line WHERE state IN ('on_the_way','still_to_come')")]
def w1():
    a, b = run(NEW, P_OFF), run(OLD, P_OFF)
    return (a["md5"] == b["md5"] and a["rows"] == b["rows"] and a["line"] == b["line"] and not a["s1159"], "differs")
chk("W1 'print' not in book.pages: the sheet byte-identical to the live file", w1)
def w2():
    a = run(NEW, P_ON); bo = book_open(P_ON)
    old = sorted(x["item"] for x in bo if str(x["day"])[:10] != TD); aw = sorted(x["item"] for x in bo if str(x["day"])[:10] == TD)
    ro = sorted(r["item"] for r in a["rows"] if r["kind"] == "old"); ra = sorted(r["item"] for r in a["rows"] if r["kind"] == "awaited")
    return (a["s1159"] and ro == old and ra == aw and all(r["tag"].startswith("Ordered on ") for r in a["rows"] if r["kind"] == "old"), (ro, old, ra, aw))
chk("W2 'print' on: the old pending rows are exactly the book's open lines ordered before today, the ordered rows exactly today's", w2)
def w3():
    a, b = run(NEW, P_ON), run(OLD, P_ON)
    na = [(r["block"], r["item"], r["qty"], r["kind"]) for r in a["rows"] if r["kind"] in ("new", "line")]
    nb = [(r["block"], r["item"], r["qty"], r["kind"]) for r in b["rows"] if r["kind"] in ("new", "line")]
    return (sorted(na) == sorted(nb), (na, nb))
chk("W3 'print' on: the new lines (order karna hai / WhatsApp line mein) exactly as the live sheet's", w3)
def w3b():
    a = run(NEW, P_ON, ["addnew"])
    kd = [r for r in a["rows"] if r["block"].startswith("KEDAR")]
    order = [r["kind"] for r in kd]
    return (order and order[0] == "new" and kd[0]["item"] == "WALK NEW LINE" and "old" in order and not kd[0]["only_old"]
            and order.index("old") > 0 and not a["line"].startswith("Marg ka order: 03-12-2026 13:20 · 0 order"), (order, a["line"][:100]))
chk("W3b a dealer with a new line and an old one (a new line laid under Kedar): the new line first, then the PURANA line, the dealer not 'Sirf purane pending'", w3b)
def w4():
    a = run(NEW, P_ON); t = a["text"]; n_old = sum(1 for r in a["rows"] if r["kind"] == "old")
    i_ch = next((i for i, s in enumerate(t) if s.startswith("chhapa: ")), 99); i_pg = next((i for i, s in enumerate(t) if s.startswith("Page ")), -1)
    return ("NAYA" in t and (n_old == 0 or ("PURANA" in t and any(re.search(r"ke order se \d+ aana baaki", s) for s in t))) and i_ch < i_pg
            and any("Date:" in s for s in t) and not any("Tareekh" in s for s in t) and t.count("PURANA") == n_old + (1 if n_old else 0)
            and all(not s.startswith("Marg ka khula") for s in t), (n_old, t[:8]))
chk("W4 the look: NAYA / PURANA head boxes, 'dd-mm-yyyy ke order se N aana baaki', chhapa on the top line, Date in the foot, a PURANA label per old line", w4)
def w5():
    p = dbcopy("today", (ON, FRESH, "UPDATE order_book_line SET day='%s' WHERE line_id=(SELECT MIN(line_id) FROM order_book_line WHERE state IN ('on_the_way','still_to_come'))" % TD))
    a = run(NEW, p)
    aw = [r for r in a["rows"] if r["kind"] == "awaited"]
    return (len(aw) == 1 and aw[0]["ticked"] and not aw[0]["only_old"] and re.search(r"· 1 order ho gaya", a["line"]), (aw, a["line"][:120]))
chk("W5 a line ordered today and not yet come: under its dealer, Order ticked, the dealer not 'Sirf purane pending', the head counts it", w5)
def w6():
    p = dbcopy("nobook", (ON, FRESH, "DROP TABLE order_book_line"))
    a, b = run(NEW, p), run(OLD, p)
    return (a["md5"] == b["md5"] and not a["s1159"], "differs")
chk("W6 'print' on but no order book table: the sheet byte-identical to the live file (fail-soft)", w6)
def w7():
    a, b = run(NEW, P_ON, ["boom"]), run(OLD, P_ON)
    return (a["md5"] == b["md5"], "differs")
chk("W7 any fault in the book reading: the sheet byte-identical to the live file (fail-soft)", w7)
def w8():
    a = run(NEW, P_ON)
    return (a["head"].startswith("%PDF-1.4") and xref_ok(a["raw"]) and "/Helvetica-BoldOblique" in a["raw"] and a["md5"] == a["md5b"], "pdf")
chk("W8 the PDF is whole (every xref offset lands on its object; the bold-italic font declared); the route's build(con, now) draws the same sheet", w8)
def w9():
    ins = ["INSERT INTO order_book_line (line_id, order_id, sn, vendor, item, item_key, day, at, packs, pack_size, came_packs, state, reason, drop_day) "
           "SELECT 98000+%d, 98000, sn, vendor, 'WALK ITEM %02d', 'WALK ITEM %02d', '2026-12-01', '2026-12-01T10:00:00', 3, 10, 0, 'on_the_way', 'ordered 01-12', '2026-12-05' "
           "FROM order_book_line WHERE line_id=(SELECT MIN(line_id) FROM order_book_line)" % (i, i, i) for i in range(70)]
    p = dbcopy("long", [ON, FRESH] + ins)
    a = run(NEW, p); items = [r["item"] for r in a["rows"] if r["item"].startswith("WALK ITEM")]
    printed = [s for s in a["text"] if s.startswith("WALK ITEM")]
    return (a["pages"] >= 2 and len(items) == 70 and sorted(printed) == sorted(items) and "01-12-2026 ke order se" in a["line"], (a["pages"], len(items), len(printed)))
chk("W9 a long sheet (70 old lines of one dealer): continued over pages, every line printed once, the head names their day", w9)
def w10():
    a = run(NEW, P_ON)
    return (not any(r["kind"] == "dealer_no" for r in a["rows"]) and not any(r["kind"] == "awaited" and r["tag"] == "" and False for r in a["rows"]), "dealer_no")
chk("W10 'dealer ke paas nahi' lines are not printed (closed in the book, as on Darpan's tab)", w10)
def w12():
    p = dbcopy("stale", (ON, "UPDATE order_book_run SET at='2026-12-01T00:12:00'"))
    a, b = run(NEW, p), run(OLD, p)
    return (a["md5"] == b["md5"] and not a["s1159"], "differs")
chk("W12 a book not built in the last 6 hours: the sheet byte-identical to the live file (never a stale pending line)", w12)
def w11():
    return (run(NEW, P_OFF)["kit"] == "S1159_PRINT_ON_BOOK", "kit")
chk("W11 the module loads with the block (order_sheet_pdf.KIT_S1159)", w11)
shutil.rmtree(TMP, ignore_errors=True)
if CONTROL:
    print("CONTROL: %d/%d went red as they must" % (len(red), n[1]))
else:
    print("S1159 walk %d/%d" % (n[0], n[1]))
