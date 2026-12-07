#!/usr/bin/env python3
# walk_s1163.py NEWDIR OLDDIR COPYDB [--control] -- kit S1163_PRINT_FROM_CARDS. Each check on a fresh copy of COPYDB (a copy of the live
# database) in its own python: NEWDIR (the kit laid over) beside OLDDIR (the live files). --control: NEWDIR is the live folder; the kit's own
# checks must go red. A made-up Marg sheet of today (4 lines, 2 dealers) is laid on the copy for the scene checks. Last line "S1163 walk N/M"
# or "CONTROL: R/M ...". Prints no phone number.
import json, os, re, sqlite3, subprocess, sys, tempfile, datetime as dt, shutil
NEW, OLD, DB = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv
TMP = tempfile.mkdtemp(prefix="w1163_")
PROBE = r'''
import json, os, sys, sqlite3, datetime as dt, hashlib
sys.path.insert(0, os.getcwd())
import order_sheet_pdf as P, order_sheet as OS
if "boom" in sys.argv[1:]:
    def _b(*a, **k): raise RuntimeError("forced")
    if hasattr(P, "_s1163_card_rows"): P._s1163_card_rows = _b
con = sqlite3.connect(os.environ["FINANCE_DB"]); con.row_factory = sqlite3.Row
now = dt.datetime.now().replace(hour=10, minute=45, second=0, microsecond=0)
lay = P.layout(con)
pdf = P.build(con, lay, now=now)
rows = [dict(block=b["name"], only_old=b["only_old"], kind=r["kind"], item=r["item"], qty=r["qty"], tag=r["tag"], ticked=r["ticked"]) for b in lay["blocks"] for r in b["rows"]]
why = P.s1163_why(con) if hasattr(P, "s1163_why") else None
print("JSON" + json.dumps(dict(kit=getattr(P, "KIT_S1163", None), s1163=bool(lay.get("s1163")), s1159=bool(lay.get("s1159")), line=lay["line"],
      line_new=lay.get("line_new"), pages=len(lay["pages"]), first_only=lay.get("first_only"), rows=rows, md5=hashlib.md5(pdf).hexdigest(),
      counts=lay["counts"], marg=lay.get("marg"), why=why, raw=pdf.decode("latin-1")), ensure_ascii=False))
'''
n = [0, 0]; red = []
TODAY = dt.date.today()
TD = TODAY.isoformat(); TM = (TODAY + dt.timedelta(days=1)).isoformat(); OLDD = (TODAY - dt.timedelta(days=20)).isoformat()
_NOW = dt.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
FRESH = "UPDATE order_book_run SET at='%s' WHERE id=(SELECT MAX(id) FROM order_book_run)" % _NOW
ON = "UPDATE setting SET value=value||',print' WHERE key='book.pages'"
OFF = "INSERT OR REPLACE INTO setting (key, value) VALUES ('order.print_from_cards','0')"
L = [(9001, "OP-9001", "TYRO BR", "KEDAR PHARMACEUTICAL", "1*10", 10, 40, 1),
     (9002, "OP-9002", "LINVIZ 600 6T", "KEDAR PHARMACEUTICAL", "1*6", 6, 10, 1),
     (9003, "OP-9003", "GEN D3 NANO", "GUNINA PHARMACEUTICALS PVT LTD", "1*8", 8, 10, 1),
     (9004, "OP-9004", "CHEXID D", "GUNINA PHARMACEUTICALS PVT LTD", "1*10", 10, 20, 1),
     (9006, "OP-9006", "FLEMCORT 6", "KEDAR PHARMACEUTICAL", "1*10", 10, 10, 1),
     (9007, "OP-9007", "DFO MR", "GUNINA PHARMACEUTICALS PVT LTD", "1*10", 10, 20, 1)]
STOPPED = [("KEDAR", "LINVIZ 600 6T"), ("GUNINA", "CHEXID D")]           # live: 'Stop it everywhere' 22-Nov / 25-Nov (order_s778_na)
LIFT = "UPDATE order_s778_na SET cleared_at='%sT09:00:00', cleared_why='walk' WHERE item_norm IN ('LINVIZ 600','CHEXID D') AND cleared_at IS NULL" % TD
def SCENE(old_line=False):
    q = ["INSERT INTO order_sheet (id, md5, name, source, stamp, taken_at, newest_date, n_lines, n_new, n_old, n_known, n_suppliers, as_ordered) "
         "VALUES (18, 'walk1163', 'walk', 'push', '%s-100700', '%sT10:07:00', '%s', 6, 6, 0, 6, 2, 0)" % (TD.replace("-", ""), TD, TD)]
    for (i, en, it, sup, pk, ps, qty, st) in L:
        q.append("INSERT INTO order_sheet_line (id, entry_no, item_printed, item, resolved, supplier, supplier_norm, packing, pack_size, line_date, qty_raw, qty, "
                 "loose, strip, units, rate_p, value_p, kind, state, first_sheet, last_sheet, created_at, marg_recv_raw, marg_pend_raw) VALUES "
                 "(%d, '%s', '%s', '%s', 1, '%s', '%s', '%s', %d, '%s', '%d:0', %d, 0, %d, %d, 1000, %d, 'new', 'to_order', 18, 18, '%sT10:07:00', '-', '%d:0')"
                 % (i, en, it, it, sup, sup, pk, ps, TD, qty, qty, st, qty * ps, qty * ps * 1000, TD, qty))
    if old_line:
        q.append("INSERT INTO order_sheet_line (id, entry_no, item_printed, item, resolved, supplier, supplier_norm, packing, pack_size, line_date, qty_raw, qty, "
                 "loose, strip, units, rate_p, value_p, kind, state, first_sheet, last_sheet, created_at, marg_recv_raw, marg_pend_raw) VALUES "
                 "(9005, 'OP-9005', 'JAKMAC 5', 'JAKMAC 5', 1, 'GUNINA PHARMACEUTICALS PVT LTD', 'GUNINA PHARMACEUTICALS PVT LTD', '1*10', 10, '%s', '10:0', 10, 0, 1, 100, 1000, 100000, 'old', 'old', 18, 18, '%sT10:07:00', '-', '10:0')" % (OLDD, TD))
    return q
DEFER = "INSERT INTO order_s1033_defer (line_id, sheet_id, item, supplier_norm, until_day, by, at) VALUES (9006, 18, 'FLEMCORT 6', 'KEDAR PHARMACEUTICAL', '%s', 'darpan', '%sT10:15:00')" % (TM, TD)
DEFER4 = "INSERT INTO order_s1033_defer (line_id, sheet_id, item, supplier_norm, until_day, by, at) VALUES (9007, 18, 'DFO MR', 'GUNINA PHARMACEUTICALS PVT LTD', '%s', 'darpan', '%sT10:15:00')" % (TM, TD)
REMOVED = "INSERT OR REPLACE INTO s454_line_edit (src, ref, item, qty, removed, by, at, reason) VALUES ('sheet', '9003', 'GEN D3 NANO', NULL, 1, 'darpan', '%sT10:16:00', 'not_now')" % TD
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
        raise RuntimeError(re.sub(r"\d{10}", "##########", (r.stderr or r.stdout)[-400:]))
    return json.loads(j[-1][4:])
def chk(name, fn):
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
def new_items(a): return sorted((r["block"].split()[0], r["item"]) for r in a["rows"] if r["kind"] in ("new", "line"))
def same(a, b): return a["md5"] == b["md5"] and a["rows"] == b["rows"] and a["line"] == b["line"]
D_PLAIN = dbcopy("plain", (FRESH,)); D_PLAIN_ON = dbcopy("plain_on", (FRESH, ON))
D_SC = dbcopy("sc", [FRESH] + SCENE()); D_SC_ON = dbcopy("sc_on", [FRESH, ON] + SCENE())
D_LIFT = dbcopy("lift", [FRESH, LIFT] + SCENE()); D_LIFT_ON = dbcopy("lift_on", [FRESH, ON, LIFT] + SCENE())
SYS = "UPDATE setting SET value='1' WHERE key='sysorder.on'"               # S1033's holds apply only while the system order is on (order_sheetcheck.on)
D_DEF = dbcopy("def", [FRESH, SYS] + SCENE() + [DEFER]); D_DEF_ON = dbcopy("def_on", [FRESH, ON, SYS] + SCENE() + [DEFER])
D_REM = dbcopy("rem", [FRESH] + SCENE() + [REMOVED])
D_OFF = dbcopy("off", [FRESH, OFF] + SCENE())
D_REST = dbcopy("rest", [FRESH, SYS] + SCENE(old_line=True) + [DEFER4, REMOVED])
chk("W1 plain copy (no line to order): the sheet byte-identical to the live file, print off and on", lambda: (same(run(NEW, D_PLAIN), run(OLD, D_PLAIN)) and same(run(NEW, D_PLAIN_ON), run(OLD, D_PLAIN_ON)), "differs"))
def w2():
    a, b = run(NEW, D_LIFT), run(OLD, D_LIFT)
    return (same(a, b) and len(new_items(a)) == 6 and a.get("s1163") is True, "new=%s old=%s items=%s" % (a["md5"][:8], b["md5"][:8], new_items(a)))
chk("W2 scene with nothing held (the two stops lifted): 6 new rows, byte-identical to the live file -- the two readers agree", w2)
chk("W2b the same with page 'print' on: byte-identical", lambda: (same(run(NEW, D_LIFT_ON), run(OLD, D_LIFT_ON)), "differs"))
def w3():
    a, b = run(NEW, D_SC), run(OLD, D_SC)
    ni, oi = new_items(a), new_items(b)
    return (not any(x in ni for x in STOPPED) and len(ni) == 4 and all(x in oi for x in STOPPED) and len(oi) == 6
            and "4 order karna hai" in a["line"] and "6 order karna hai" in b["line"] and a["marg"]["to_order"] == 4,
            "new=%s line=%r old=%s" % (ni, a["line"], oi))
chk("W3 the live case: CHEXID D and LINVIZ 600 under 'Stop it everywhere' -- off the paper as off the cards, head 4 (the live file prints 6)", w3)
def w3b():
    a = run(NEW, D_SC_ON)
    ni = new_items(a)
    return (a.get("s1159") and not any(x in ni for x in STOPPED) and len(ni) == 4 and "2 supplier · 4 dawa order karna hai" in str(a.get("line_new")) and xref_ok(a["raw"]),
            "ni=%s line_new=%r" % (ni, a.get("line_new")))
chk("W3b the same with page 'print' on: the S1159 sheet reads the cards too, its head '2 supplier · 4 dawa order karna hai', the PDF's xref sound", w3b)
def w4():
    a, b = run(NEW, D_DEF), run(OLD, D_DEF)
    ni = new_items(a)
    return (("KEDAR", "FLEMCORT 6") not in ni and len(ni) == 3 and ("KEDAR", "FLEMCORT 6") in new_items(b) and "3 order karna hai" in a["line"], "new=%s old=%s" % (ni, new_items(b)))
chk("W4 FLEMCORT 6 held by S1033 to tomorrow (the system order on, so S1033 is live): off the paper, head 3 (the live file prints it)", w4)
def w5():
    a, b = run(NEW, D_REM), run(OLD, D_REM)
    return (("GUNINA", "GEN D3 NANO") not in new_items(a) and ("GUNINA", "GEN D3 NANO") not in new_items(b) and len(new_items(a)) == 3, "new=%s old=%s" % (new_items(a), new_items(b)))
chk("W5 GEN D3 NANO removed by Darpan: off both sheets (as before)", w5)
chk("W6 switch order.print_from_cards = 0 on the live case: the sheet byte-identical to the live file", lambda: (same(run(NEW, D_OFF), run(OLD, D_OFF)), "differs"))
chk("W7 the cards' reader failing inside the kit: the sheet byte-identical to the live file (the rows as before)", lambda: (same(run(NEW, D_SC, ("boom",)), run(OLD, D_SC)), "differs"))
def w8():
    a = run(NEW, D_DEF); b = run(NEW, D_LIFT)
    w = {x["item"]: x["why"] for x in a["why"]}
    return (set(w) == {"CHEXID D", "LINVIZ 600 6T", "FLEMCORT 6"} and w["CHEXID D"].startswith("stop 25-11 by manoj") and w["LINVIZ 600 6T"].startswith("stop 22-11 by manoj")
            and w["FLEMCORT 6"].startswith("held:") and b["why"] == [], "why=%s / %s" % (a["why"], b["why"]))
chk("W8 why(): names each line off the cards with its reason (stopped by whom and when; held till when); [] when every line is on a card", w8)
def w9():
    a = run(NEW, D_REST)
    gun = [r for r in a["rows"] if r["block"].startswith("GUNINA")]
    return (gun and all(r["only_old"] and r["kind"] in ("old", "dealer_no") for r in gun) and a["first_only"] is not None
            and a["rows"][-1]["block"].startswith("GUNINA") and new_items(a) == [("KEDAR", "FLEMCORT 6"), ("KEDAR", "TYRO BR")],
            "gun=%s first_only=%s new=%s" % ([(r["kind"], r["item"]) for r in gun], a["first_only"], new_items(a)))
chk("W9 a dealer left with only old lines (stopped + removed + held) moves under 'Sirf purane pending' (last, only_old, first_only set)", w9)
chk("W10 the live case's PDF: xref sound", lambda: (xref_ok(run(NEW, D_SC)["raw"]), "bad pdf"))
shutil.rmtree(TMP, ignore_errors=True)
if CONTROL:
    print("CONTROL: %d/%d went red as they must -- %s" % (len(red), n[1], "; ".join(x.split()[0] for x in red)))
else:
    print("S1163 walk %d/%d" % (n[0], n[1]))
