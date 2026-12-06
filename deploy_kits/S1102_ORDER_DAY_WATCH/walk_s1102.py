#!/usr/bin/env python3
# walk_s1102.py · kit S1102_ORDER_DAY_WATCH -- the walk on a COPY of the database, never the live one.
#   python3 walk_s1102.py <finance dir> <copy.db> [--control]
# The case: Fri 04-Dec-2026 (K-C 22 due lines, 7 dealers, no Marg sheet, no order -- Darpan ordered by phone only).
# The controls: Tue 01-Dec (orders made, silent), Thu 03-Dec (orders by call 18:10, nothing due), Sun 06-Dec (Sunday).
# --control runs the same checks against the files as they are live (no order_day_watch.py, no S1102 block): they must go red.
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile

FIN, DB = sys.argv[1], sys.argv[2]
CONTROL = "--control" in sys.argv
_KD = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [FIN] + [x for x in sys.path if os.path.abspath(x or ".") not in (_KD, os.path.abspath(FIN))]   # the folder given, never the kit's own copy
os.environ.pop("ORDER_PUSH_STUB", None)
TMP = tempfile.mkdtemp(prefix="w1102_")
RES = []


def ok(name, cond, note=""):
    RES.append((name, bool(cond)))
    print(("ok   " if cond else "RED  ") + name + ((" -- " + str(note)[:160]) if note else ""))


def fresh(tag):
    p = os.path.join(TMP, tag + ".db")
    shutil.copyfile(DB, p)
    return sqlite3.connect(p)


def W():
    import order_day_watch as W_                              # noqa: PLC0415
    return W_


def counts(con):
    out = {}
    for t in ("purchase_order", "purchase_order_line", "order_sheet", "order_kc_line", "order_notice", "order_proposal"):
        try:
            out[t] = con.execute("SELECT COUNT(*), COALESCE(MAX(rowid),0) FROM %s" % t).fetchone()
        except sqlite3.Error:
            out[t] = None
    return out


def tick_at(con, when, stub):
    os.environ["ORDER_DAY_WATCH_NOW"] = when
    os.environ["ORDER_PUSH_STUB"] = stub
    try:
        return W().tick(con)
    finally:
        os.environ.pop("ORDER_DAY_WATCH_NOW", None)
        os.environ.pop("ORDER_PUSH_STUB", None)


def pushes(stub):
    if not os.path.exists(stub):
        return []
    return [json.loads(x) for x in open(stub, encoding="utf-8") if x.strip()]


def step(name, fn):
    try:
        fn()
    except Exception as e:                                    # noqa: BLE001
        ok(name, False, "%s: %s" % (type(e).__name__, e))


# W01-W03 the one reader on the real days
def w01():
    c = fresh("w01"); s = W().state(c, "2026-12-04")
    ok("W01 Fri 04-Dec: an order day, nothing recorded, K-C 22 lines / 7 dealers",
       s["order_day"] and not s["recorded"] and s["kc_due"] == 22 and s["n_dealers"] == 7, s)
def w02():
    c = fresh("w02"); s = W().state(c, "2026-12-03")
    ok("W02 Thu 03-Dec: orders by call recorded (5), nothing due -- not flagged", s["recorded"] and s["orders"] == 5 and not s["order_day"], s)
def w03():
    c = fresh("w03"); s = W().state(c, "2026-12-05"); s6 = W().state(c, "2026-12-06")
    ok("W03 Sat 05-Dec flagged (18 due); Sun 06-Dec never an order day", s["order_day"] and not s["recorded"] and s["kc_due"] == 18
       and not s6["order_day"] and s6["why"] == "Sunday", (s["kc_due"], s6["why"]))


# W04-W08 the 17:00 tick
def w04():
    c = fresh("w04"); st = os.path.join(TMP, "p04.jsonl"); before = counts(c)
    r0 = tick_at(c, "2026-12-04T16:50", st)
    r1 = tick_at(c, "2026-12-04T17:00", st)
    p = pushes(st)
    users = sorted(x["user"] for x in p)
    man = [x for x in p if x["user"] == "manoj"]; dar = [x for x in p if x["user"] == "darpan"]
    ok("W04 16:50 not yet; 17:00 one push each to manoj + darpan", r0.get("why") == "not yet" and r1.get("told") and users == ["darpan", "manoj"], (r0, users))
    ok("W05 his push in English names the day and the count; Darpan's opens his order tab",
       man and man[0]["payload"]["body"].startswith("No medicine order recorded today (Fri 04-Dec). The system's list had 22 medicines due from 7 dealers")
       and man[0]["payload"]["url"] == "/finance/porders" and dar and dar[0]["payload"]["url"] == "/finance/darpan/kal#order"
       and "Aaj ka order record nahi hua" in dar[0]["payload"]["body"], man[0]["payload"]["body"] if man else "")
    r2 = tick_at(c, "2026-12-04T17:30", st)
    ok("W06 a second tick the same day: no second push", r2.get("already") and len(pushes(st)) == 2, r2)
    row = c.execute("SELECT state, kc_due, n_dealers FROM order_day_watch WHERE day='2026-12-04'").fetchone()
    ok("W07 its own row says 'told' 22 / 7", row == ("told", 22, 7), row)
    ok("W08 nothing written but its own table and settings (orders, sheets, K-C, notices, proposals unchanged)", counts(c) == before)
def w09():
    c = fresh("w09"); st = os.path.join(TMP, "p09.jsonl")
    r1 = tick_at(c, "2026-12-01T17:05", st); r3 = tick_at(c, "2026-12-03T17:05", st); r6 = tick_at(c, "2026-12-06T17:05", st)
    ok("W09 Tue 01-Dec (orders made), Thu 03-Dec, Sun 06-Dec: silent rows, no push",
       r1.get("silent") and r3.get("silent") and r6.get("silent") and not pushes(st), (r1.get("why"), r3.get("why"), r6.get("why")))
def w10():
    c = fresh("w10"); st = os.path.join(TMP, "p10.jsonl")
    c.execute("INSERT INTO purchase_order (created_at, created_by, vendor, status, order_src, order_via) VALUES "
              "('2026-12-05T15:40:00','Alisha (Reception)','KEDAR PHARMACEUTICAL','sent','s454','call')"); c.commit()
    r = tick_at(c, "2026-12-05T17:00", st)
    ok("W10 a phone order put on the record (reception's 'Order ho gaya', via call) before 17:00: silent", r.get("silent") and r.get("why") == "recorded" and not pushes(st), r)
def w11():
    c = fresh("w11"); st = os.path.join(TMP, "p11.jsonl")
    c.execute("INSERT INTO purchase_order (created_at, created_by, vendor, status, order_src, order_via) VALUES "
              "('2026-12-05T14:00:00','bill scan B-0999','KEDAR PHARMACEUTICAL','received','s454','scan')"); c.commit()
    r = tick_at(c, "2026-12-05T17:00", st)
    ok("W11 an order made by a bill's scan is not an order placed: still told", r.get("told") and len(pushes(st)) == 2, r)
def w12():
    c = fresh("w12"); st = os.path.join(TMP, "p12.jsonl")
    W().ensure(c); c.execute("UPDATE setting SET value='0' WHERE key='orderwatch.on'"); c.commit()
    r = tick_at(c, "2026-12-04T17:00", st)
    ok("W12 switch orderwatch.on = 0: nothing", r.get("off") and not pushes(st), r)


# W13-W15 the read-only list on Darpan's tab
def w13():
    c = fresh("w13"); W().ensure(c); c.commit()
    os.environ["ORDER_DAY_WATCH_NOW"] = "2026-12-04T12:00"
    try:
        b = W().box(c)
        c.execute("UPDATE setting SET value='1' WHERE key='sysorder.on'"); b1 = W().box(c)
        c.execute("UPDATE setting SET value='0' WHERE key='sysorder.on'"); c.execute("UPDATE setting SET value='0' WHERE key='orderwatch.box'"); b2 = W().box(c)
    finally:
        os.environ.pop("ORDER_DAY_WATCH_NOW", None)
    ok("W13 the box while held: 22 lines, 7 dealers, KEDAR's TYRO BR 50 strip; none when the system order is on or the switch is off",
       b and b["n"] == 22 and b["n_dealers"] == 7 and any(l["item"] == "TYRO BR" and l["qty"] == "50" and l["unit"] == "strip"
                                                         for d in b["dealers"] for l in d["lines"]) and b1 is None and b2 is None,
       (b and b["n"], b1, b2))
def w14():
    c = fresh("w14")
    import darpan_kal as DK                                   # noqa: PLC0415
    os.environ["ORDER_DAY_WATCH_NOW"] = "2026-12-04T12:00"
    try:
        out = DK._s485_payload(c, ("staff", "darpan"))
        os.environ["ORDER_DAY_WATCH_NOW"] = "2026-12-03T12:00"
        out3 = DK._s485_payload(c, ("staff", "darpan"))
    finally:
        os.environ.pop("ORDER_DAY_WATCH_NOW", None)
    ok("W14 Darpan's order answer carries kc_hold on 04-Dec, not on 03-Dec (orders recorded); the rest of the answer as before",
       out.get("kc_hold", {}).get("n") == 22 and "kc_hold" not in out3 and out.get("ok", True) is not False, sorted(out)[:8])
def w15():
    html = open(os.path.join(FIN, "darpan_kal.html"), encoding="utf-8").read()
    ok("W15 the page carries the S1102 block once", html.count("S1102_ORDER_DAY_WATCH") == 1 and html.count("</body>") == 1)
    node = shutil.which("node")
    if not node:
        print("skip W16 (no node here)"); return
    i = html.index("/* ---- S1102_ORDER_DAY_WATCH"); j = html.index("/* ---- S1102 end ---- */")
    js = html[i:j]
    b = dict(n=22, n_dealers=7, when="Fri 04-Dec", dealers=[dict(vendor="KEDAR <X>", lines=[dict(item="TYRO BR", qty="50", unit="strip")])])
    test = ("let OJ=null; const box={html:''}; const order={insertAdjacentHTML:(w,h)=>{box.html=h+box.html;}};"
            "const document={getElementById:id=>id==='order'?order:(id==='s1102box'?(box.html.indexOf('s1102box')>=0?{}:null):null)};"
            "const window={renderOrder:function(){box.html='';}}; globalThis.window=window;" + js +
            "OJ={kc_hold:%s}; window.renderOrder(); const a=box.html; window.renderOrder(); OJ={}; window.renderOrder();"
            "console.log(JSON.stringify({a:a, again:a.split('s1102box').length-1, after:box.html}));" % json.dumps(b))
    p = os.path.join(TMP, "t.js"); open(p, "w").write(test)
    r = subprocess.run([node, p], capture_output=True, text=True, timeout=60)
    try:
        o = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:                                         # noqa: BLE001
        ok("W16 the box draws in node", False, (r.stdout + r.stderr)[-200:]); return
    ok("W16 the box draws once, folded, read only (no button), names escaped; gone when kc_hold is gone",
       "22 dawa (7 dealer)" in o["a"] and "<details" in o["a"] and "<button" not in o["a"] and "KEDAR &lt;X&gt;" in o["a"]
       and "TYRO BR" in o["a"] and o["again"] == 1 and o["after"] == "", o["a"][:120])


for n, f in (("W01", w01), ("W02", w02), ("W03", w03), ("W04", w04), ("W09", w09), ("W10", w10), ("W11", w11), ("W12", w12),
             ("W13", w13), ("W14", w14), ("W15", w15)):
    step(n, f)
shutil.rmtree(TMP, ignore_errors=True)
good = sum(1 for _, v in RES if v)
if CONTROL:
    red = sum(1 for _, v in RES if not v)
    print("CONTROL: %d/%d went red as they must" % (red, len(RES)))
else:
    print("S1102 walk %d/%d" % (good, len(RES)))
