#!/usr/bin/env python3
# walk_s1075.py · kit S1075_ARRIVAL_CLOSE · the walk on a COPY of the database through the app's own routes (a test Flask app mounting
# hub_panels as the service does), then the data step on the copy and its undo. Usage:
#   walk_s1075.py FINANCE_DIR COPY_DB --from OLD_FINANCE_DIR [--control]      (--control: FINANCE_DIR is the live/old one; checks must go red)
import datetime as dt
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile

a = sys.argv[1:]
FIN, DB = a[0], a[1]
CONTROL = "--control" in a
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, FIN)
res = []


def ck(name, ok, info=""):
    res.append((name, bool(ok)))
    print("%s %s %s" % ("ok " if ok else "RED", name, info))


work = tempfile.mkdtemp(prefix="s1075walk_")
db = os.path.join(work, "w.db")
s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); d = sqlite3.connect(db); s.backup(d); d.close(); s.close()
try:
    from flask import Flask
    import hub_panels as H
    import stock_watch as SW
    app = Flask("s1075walk")
    H.init(app, lambda: _con(), lambda role: ({"user": "manoj", "role": "checker"}, None))
    c = app.test_client()
except Exception as e:                                            # noqa: BLE001
    print("RED setup %r" % (e,)); print("S1075 walk 0/12"); sys.exit(1)


def _con():
    x = sqlite3.connect(db, timeout=30)
    x.row_factory = sqlite3.Row
    return x


def line(lid):
    x = _con(); r = x.execute("SELECT * FROM purchase_order_line WHERE id=?", (lid,)).fetchone(); x.close(); return dict(r) if r else None


def q(sql, args=()):
    x = _con(); r = x.execute(sql, args).fetchall(); x.close(); return r


def panel(kind, ref):
    return c.get("/finance/sanjeevni/api/needs-you/panel?kind=%s&ref=%s" % (kind, ref)).get_data(as_text=True)


def act(body):
    r = c.post("/finance/sanjeevni/api/needs-you/act", json=body); return r.status_code, (r.get_json() or {})


def pl_of(lid, item, bill):
    x = _con()
    o = x.execute("SELECT o.supplier_norm, o.vendor FROM purchase_order_line l JOIN purchase_order o ON o.id=l.order_id WHERE l.id=?", (lid,)).fetchone()
    sn = o[0] or H._norm(o[1])
    r = [t[0] for t in x.execute("SELECT l.id, l.item FROM purchase_line l WHERE l.supplier_norm=? AND l.bill_no=? AND " + H._pa().EFF_LINE + " ORDER BY l.id", (sn, bill)) if H._norm(t[1]) == H._norm(item)]
    x.close(); return r[0] if r else 0


before67 = line(67)
mn0 = len(q("SELECT id FROM med_name"))
h = panel("arrived", 67)
ck("W01 the panel of FLACORT 6 carries 'Another item came instead'", "Another item came instead" in h and "It is this Marg line — same item" in h)
pl = pl_of(67, "FLEMCORT 6", "A000211")
st, j = act(dict(lid=67, do="sub_line", pl=pl))
l = line(67)
ck("W02 sub_line closes the line on FLEMCORT 6's Marg line", st == 200 and j.get("ok") and l["billed_bill_no"] == "A000211" and int(l["supplied"] or 0) == 20, "%s %s" % (st, j.get("said") or j.get("message")))
ck("W03 no name learnt (FLACORT 6 and FLEMCORT 6 stay two items)", len(q("SELECT id FROM med_name")) == mn0)
ask = q("SELECT id FROM stock_watch_ask WHERE item LIKE 'FLEMCORT 6%' AND done_at IS NULL") if not CONTROL or True else []
ck("W04 FLEMCORT 6 on Darpan's next list; the close kept with the fields before", len(ask) >= 1 and len(q("SELECT id FROM s1075_close WHERE line_id=67 AND undone_at IS NULL")) == 1 if hasattr(H, "s1075_ensure") else False)
ck("W05 the settled panel shows 'came instead' and Undo", "came instead" in panel("arrived", 67) and "Undo" in panel("arrived", 67))
st6, j6 = act(dict(lid=48, do="sub_line", pl=pl))
ck("W06 another dealer's Marg line is refused", st6 == 409 and j6.get("error") == "other_dealer", "%s %s" % (st6, j6.get("error")))
st7, j7 = act(dict(lid=67, do="undo_s1075"))
l7 = line(67)
same = all(l7[k] == before67[k] for k in ("billed_qty", "billed_bill_no", "billed_date", "detected_at", "billed_units", "supplied", "short"))
ck("W07 Undo puts the line back as it was and withdraws the count", st7 == 200 and same and not q("SELECT id FROM stock_watch_ask WHERE item LIKE 'FLEMCORT 6%' AND done_at IS NULL"), "%s %s" % (st7, j7.get("said") or j7.get("message")))
# the fold (stand-in lines: the seven of 02-Dec, by their arrival days)
SINCE = ["2026-10-07", "2026-11-20", "2026-09-29", "2026-10-13", "2026-10-07", "2026-10-07", "2026-09-29"]
REFS = [48, 310, 5, 67, 49, 50, 12]
stand = [dict(cls="warn", target="porders", text="ITEM%d: counted as arrived when the X bill was scanned 01-01 -- not in Marg" % r, panel="arrived", ref=r, since=s) for r, s in zip(REFS, SINCE)]
ok8 = False
try:
    f = SW.s1075_fold(stand, 30, dt.date(2026, 12, 2))
    ok8 = len(f) == 2 and f[0]["ref"] == 310 and f[1]["panel"] == "arrived_old" and f[1]["text"].startswith("6 old arrivals (the oldest 29-09)") and SW.s1075_fold(stand, 0) == stand
except Exception as e:                                            # noqa: BLE001
    print("   fold: %r" % (e,))
ck("W08 lines over 30 days fold into one line; 0 days = no fold", ok8)
ok9 = False
try:
    keep = SW._arrival_needs_you_before_s1075
    SW._arrival_needs_you_before_s1075 = lambda con, sp=None: stand
    got = SW.arrival_needs_you(None)
    ok9 = len(got) == 2 and got[1]["ref"] == "old"
    SW._arrival_needs_you_before_s1075 = keep
except Exception as e:                                            # noqa: BLE001
    print("   needs-you: %r" % (e,))
ck("W09 the Needs-you reader folds the old ones (the Hub and the console read it)", ok9)
ok10 = False
try:
    keep = SW.s1075_old_lines
    SW.s1075_old_lines = lambda con, sp=None, today=None: [x for x in stand if x["ref"] != 310]
    hp = panel("arrived_old", "old")
    ok10 = hp.count("sub_line") == 6 and "more than 30 days ago" in hp
    print("   old panel: sub_line x%d" % hp.count("sub_line"))
    SW.s1075_old_lines = keep
except Exception as e:                                            # noqa: BLE001
    print("   old panel: %r" % (e,))
ck("W10 the folded line opens each old line's own panel", ok10)
# the data step on the copy, then its undo
befores = {lid: line(lid) for lid in (67, 48, 50, 49, 5, 12, 310)}
mn1, aj1 = len(q("SELECT id FROM med_name")), len(q("SELECT id FROM amir_job"))
env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.join(HERE, "s1075_answers.py"), "--db", db, "--finance", FIN, "--apply"], capture_output=True, text=True, env=env, cwd=work)
tail = (p.stdout.strip().splitlines() or [""])[-1]
after = {lid: line(lid) for lid in befores}
okA = tail == "S1075 answers: 7 done, 0 skipped, 0 red" and after[67]["billed_bill_no"] == "A000211" and after[48]["billed_bill_no"] == "YS0706202627" \
    and after[49]["billed_bill_no"] == "YS0706202627" and int(after[5]["short"] or 0) == 1 and int(after[12]["short"] or 0) == 1 \
    and len(q("SELECT id FROM amir_job WHERE key='S927:arr:310'")) == 1 and len(q("SELECT id FROM med_name")) == mn1 + 1
ck("W11 the data step answers the seven through the panel's own doors", okA, tail)
p2 = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.join(HERE, "s1075_answers.py"), "--db", db, "--finance", FIN, "--undo"], capture_output=True, text=True, env=env, cwd=work)
back = {lid: line(lid) for lid in befores}
okB = all(back[k] == befores[k] for k in befores) and len(q("SELECT id FROM med_name")) == mn1 and len(q("SELECT id FROM amir_job")) == aj1
ck("W12 its undo puts all seven back (lines, the name, Amir's job)", okB, ((p2.stdout.strip().splitlines() or [""])[-1]))
shutil.rmtree(work, ignore_errors=True)
n, g = len(res), sum(1 for _n, o in res if o)
if CONTROL:
    print("CONTROL: %d of %d went red as they must" % (n - g, n) if n - g >= 8 else "CONTROL: only %d of %d red -- the walk does not tell old from new" % (n - g, n))
else:
    print("S1075 walk %d/%d" % (g, n))
