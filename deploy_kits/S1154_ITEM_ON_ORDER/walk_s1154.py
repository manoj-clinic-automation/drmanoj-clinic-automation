#!/usr/bin/env python3
# walk_s1154.py NEWDIR OLDDIR COPYDB [--control] -- kit S1154_ITEM_ON_ORDER. Each check on a fresh copy of COPYDB (a copy of the live
# database) in its own python: NEWDIR (the kit laid over) beside OLDDIR (the live files); SPINE_DB from the environment. --control: NEWDIR
# is the live folder; the kit's own checks must go red. W_ONLY=W1,W2 runs those only. Last line "S1154 walk N/M" or "CONTROL: R/M ...".
import json, os, re, sqlite3, subprocess, sys, tempfile
NEW, OLD, DB = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv
TMP = tempfile.mkdtemp(prefix="w1154_")
ONLY = [x for x in os.environ.get("W_ONLY", "").split(",") if x]
ITEMS = "TYRO BR|DFO 4X GEL|PATOPAN DSR"
PROBE = r'''
import json, os, re, sys, sqlite3
sys.path.insert(0, os.getcwd())
import item_ledger as L
if "boom" in sys.argv[2:] and hasattr(L, "s1154_lines"):
    def _b(*a, **k): raise RuntimeError("forced")
    L.s1154_lines = _b
con = sqlite3.connect(os.environ["FINANCE_DB"]); con.row_factory = sqlite3.Row
o = {}
for k in sys.argv[1].split("|"):
    o[k] = L.page_html(con, {"k": k})
o["_kit"] = getattr(L, "KIT_S1154", None)
print("JSON" + json.dumps(o, ensure_ascii=False))
'''
BOX = re.compile(r'<div class="fig s1154">.*?</div></div>')
n = [0, 0]; red = []
def dbcopy(tag, sql=()):
    p = os.path.join(TMP, tag + ".db")
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); d = sqlite3.connect(p); s.backup(d); s.close()
    for q in sql:
        d.execute(q)
    d.commit(); d.close(); return p
def run(folder, db, extra=()):
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", PROBE, ITEMS] + list(extra), cwd=folder,
                       env=dict(os.environ, FINANCE_DB=db, PYTHONHASHSEED="0"), capture_output=True, text=True, timeout=300)
    j = [x for x in r.stdout.splitlines() if x.startswith("JSON")]
    if not j:
        raise RuntimeError((r.stderr or r.stdout)[-300:])
    return json.loads(j[-1][4:])
def box(h):
    m = BOX.search(h)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group(0))).strip() if m else None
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
    print("%s %s%s" % ("ok  " if ok else "FAIL", name, "" if ok else "  -- " + str(why)[:300]))
ON = "UPDATE setting SET value=value||',item' WHERE key='book.pages'"
P_OFF, P_ON = dbcopy("off"), dbcopy("on", (ON,))
K = ITEMS.split("|")
def w1():
    a, b = run(NEW, P_OFF), run(OLD, P_OFF)
    return (all(a[k] == b[k] for k in K) and "fig s1154" not in "".join(a[k] for k in K), "differs")
chk("W1 'item' not in book.pages: the three item pages byte-identical to the live file", w1)
def w2():
    a = run(NEW, P_ON); t, d, p = box(a["TYRO BR"]), box(a["DFO 4X GEL"]), box(a["PATOPAN DSR"])
    return (t == "On order 10:0 KEDAR · ordered 03-12-2026 · 30 of 40 came on bill 265 · rest due by 07-12-2026"
            and d == "On order 12 tubes GUNINA · ordered 03-12-2026 · due by 07-12-2026" and p == "On order — nothing on order", (t, d, p))
chk("W2 'item' on, the 07-Dec copy: TYRO BR 10:0 (30 of 40 came, bill 265) . DFO 4X GEL 12 tubes . PATOPAN DSR nothing on order", w2)
def w3():
    a, b = run(NEW, P_ON), run(OLD, P_ON)
    return (all(BOX.sub("", a[k], 1) == b[k] for k in K), "rest differs")
chk("W3 with the box taken out, each page is byte-identical to the live file (Expected stock and every other line unchanged)", w3)
def w4():
    p = dbcopy("two", (ON, "INSERT INTO order_book_line (line_id, order_id, sn, vendor, item, item_key, day, at, packs, pack_size, came_packs, state, reason, drop_day) "
                           "SELECT 99001, 99001, 'SHIVAAZ FORMULATIONS', 'SHIVAAZ FORMULATIONS', item, item_key, '2026-12-05', '2026-12-05T12:00:00', 20, pack_size, 0, 'on_the_way', 'ordered 05-12', '2026-12-10' FROM order_book_line WHERE line_id=371"))
    t = box(run(NEW, p)["TYRO BR"]) or ""
    return (t.startswith("On order 30:0 KEDAR") and "SHIVAAZ · ordered 05-12-2026 · due by 10-12-2026" in t, t)
chk("W4 two dealers for one item: the total (10 + 20 strips = 30:0) and one line each", w4)
def w5():
    p = dbcopy("drop", (ON, "UPDATE order_book_line SET state='dropped' WHERE line_id=370", "UPDATE order_book_line SET state='out_of_stock' WHERE line_id=371"))
    a = run(NEW, p)
    return (box(a["DFO 4X GEL"]) == "On order — nothing on order" and box(a["TYRO BR"]) == "On order — nothing on order", (box(a["DFO 4X GEL"]), box(a["TYRO BR"])))
chk("W5 a dropped or out-of-stock line is not on order: both items read 'nothing on order'", w5)
def w6():
    p = dbcopy("nobook", (ON, "DROP TABLE order_book_line"))
    a, b = run(NEW, p), run(OLD, p)
    return (all(a[k] == b[k] for k in K), "differs")
chk("W6 'item' on but no order book table: the pages exactly as before (fail-soft)", w6)
def w7():
    a, b = run(NEW, P_ON, ["boom"]), run(OLD, P_ON)
    return (all(a[k] == b[k] for k in K), "differs")
chk("W7 any fault in the new reading: the pages exactly as before (fail-soft)", w7)
def w8():
    return (run(NEW, P_OFF)["_kit"] == "S1154_ITEM_ON_ORDER", "kit")
chk("W8 the module loads with the block (item_ledger.KIT_S1154)", w8)
if CONTROL:
    print("CONTROL: %d/%d went red as they must" % (len(red), n[1]))
else:
    print("S1154 walk %d/%d" % (n[0], n[1]))
