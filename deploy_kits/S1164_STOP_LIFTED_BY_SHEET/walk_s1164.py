#!/usr/bin/env python3
# walk_s1164.py NEWDIR OLDDIR COPYDB [--control] -- kit S1164_STOP_LIFTED_BY_SHEET. Each check on a fresh copy of COPYDB (a copy of the live
# database) in its own python: NEWDIR (the kit laid over) beside OLDDIR (the live files). --control: NEWDIR is the live folder; the kit's own
# checks must go red. A made-up Marg sheet of today (free ids) carrying CHEXID D, LINVIZ 600 6T and TYRO BR is laid on the copy; the copy's
# own stops of CHEXID D and LINVIZ 600 (order_s778_na, Nov) are the scene -- re-made when the live database no longer holds them. Last line
# "S1164 walk N/M" or "CONTROL: R/M went red as they must". Prints no phone number.
import json, os, re, sqlite3, subprocess, sys, tempfile, datetime as dt, shutil
NEW, OLD, DB = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv
TMP = tempfile.mkdtemp(prefix="w1164_")
PROBE = r'''
import json, os, sys, sqlite3, datetime as dt
sys.path.insert(0, os.getcwd())
import order_sheet as OS, porders_s454, order_s778 as S, owner_book as OB
if "boom" in sys.argv[1:]:
    def _b(*a, **k): raise RuntimeError("forced")
    S.na_answer = _b
con = sqlite3.connect(os.environ["FINANCE_DB"]); con.row_factory = sqlite3.Row
a0 = int(con.execute("SELECT COALESCE(MAX(id),0) FROM purchase_audit").fetchone()[0])   # only what THIS run writes counts (an earlier lift's rows may be in the copy)
cards = None
if "cron" in sys.argv[1:]:
    cron = S.clear_by_bills(con)
else:
    cron = None
    cards = [(e["sn"].split()[0], sorted(l["item"] for l in e["lines"])) for e in OS.entries(con)]
    cards2 = [(e["sn"].split()[0], sorted(l["item"] for l in e["lines"])) for e in OS.entries(con)]
na = [dict(id=r["id"], item=r["item"], status=r["status"], by=r["answered_by"], at=str(r["answered_at"] or "")[:10], cleared=r["cleared_at"]) for r in con.execute("SELECT * FROM order_s778_na WHERE item_norm IN ('CHEXID D','LINVIZ 600','TYRO BR') ORDER BY id")]
rules = [tuple(r) for r in con.execute("SELECT item_norm, rule, note FROM order_item_rule WHERE item_norm IN ('CHEXID D','LINVIZ 600','TYRO BR') ORDER BY item_norm")]
aud = [tuple(r) for r in con.execute("SELECT action, ref, who FROM purchase_audit WHERE id>? AND (action IN ('s1164_lift','s1164_told') OR (action='s778_na_undo' AND who LIKE 'sheet:%')) ORDER BY id", (a0,))]
day = dt.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[1] == "day" else None
m = OB.model(con, day)
info = [(i["kind"], i["item"], i["html"]) for i in m["info"] if i["kind"] == "stoplift"]
print("JSON" + json.dumps(dict(cards=cards, same=(cards == cards2) if cards is not None else None, na=na, rules=rules, aud=aud, info=info, cron=cron,
      kit=getattr(S, "KIT_S1164", None)), ensure_ascii=False, default=str))
'''
n = [0, 0]; red = []
TODAY = dt.date.today(); TD = TODAY.isoformat(); _NOW = dt.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
FRESH = "UPDATE order_book_run SET at='%s' WHERE id=(SELECT MAX(id) FROM order_book_run)" % _NOW
def _free():
    c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    sid = int(c.execute("SELECT COALESCE(MAX(id),0) FROM order_sheet").fetchone()[0]) + 1000
    lid = int(c.execute("SELECT COALESCE(MAX(id),0) FROM order_sheet_line").fetchone()[0]) + 9000
    nid = int(c.execute("SELECT COALESCE(MAX(id),0) FROM order_s778_na").fetchone()[0]) + 100
    c.close(); return sid, lid, nid
SID, LID, NID = _free()
L = [(LID + 1, "OP-9001", "TYRO BR", "KEDAR PHARMACEUTICAL", "1*10", 10, 40, 1),
     (LID + 2, "OP-9002", "LINVIZ 600 6T", "KEDAR PHARMACEUTICAL", "1*6", 6, 10, 1),
     (LID + 4, "OP-9004", "CHEXID D", "GUNINA PHARMACEUTICALS PVT LTD", "1*10", 10, 20, 1)]
def SCENE(old_chexid=False):
    q = ["INSERT INTO order_sheet (id, md5, name, source, stamp, taken_at, newest_date, n_lines, n_new, n_old, n_known, n_suppliers, as_ordered) "
         "VALUES (%d, 'walk1164', 'walk', 'push', '%s-235900', '%sT23:59:00', '%s', 3, 3, 0, 3, 2, 0)" % (SID, TD.replace("-", ""), TD, TD)]
    for (i, en, it, sup, pk, ps, qty, st) in L:
        cr = ("2026-11-20T10:00:00" if (old_chexid and it == "CHEXID D") else TD + "T23:59:00")
        q.append("INSERT INTO order_sheet_line (id, entry_no, item_printed, item, resolved, supplier, supplier_norm, packing, pack_size, line_date, qty_raw, qty, "
                 "loose, strip, units, rate_p, value_p, kind, state, first_sheet, last_sheet, created_at, marg_recv_raw, marg_pend_raw) VALUES "
                 "(%d, '%s', '%s', '%s', 1, '%s', '%s', '%s', %d, '%s', '%d:0', %d, 0, %d, %d, 1000, %d, 'new', 'to_order', %d, %d, '%s', '-', '%d:0')"
                 % (i, en, it, it, sup, sup, pk, ps, TD, qty, qty, st, qty * ps, qty * ps * 1000, SID, SID, cr, qty))
    return q
# the two Nov stops as the copy holds them; re-made the same way when the live database has lifted them meanwhile
STOPS = ["DELETE FROM order_s778_na WHERE item_norm IN ('CHEXID D','LINVIZ 600','TYRO BR')",
         "INSERT INTO order_s778_na (id, item_norm, item, supplier_norm, vendor, kind, ref, qty, by, at, last_bought, max_line, status, answered_by, answered_at) VALUES "
         "(%d, 'LINVIZ 600', 'LINVIZ 600', 'KEDAR PHARMACEUTICAL', 'KEDAR PHARMACEUTICAL', 'carry', '39', '7 patte', 'manoj', '2026-11-20T11:13:44', '2026-11-02', 5414, 'stop', 'manoj', '2026-11-22T09:24:27')" % (NID + 1),
         "INSERT INTO order_s778_na (id, item_norm, item, supplier_norm, vendor, kind, ref, qty, by, at, last_bought, max_line, status, answered_by, answered_at) VALUES "
         "(%d, 'CHEXID D', 'CHEXID D', 'GUNINA PHARMACEUTICALS PVT LTD', 'GUNINA PHARMACEUTICALS PVT LTD', 'carry', '45', '5 patte', 'darpan', '2026-11-20T12:12:19', '2026-11-13', 5414, 'stop', 'manoj', '2026-11-25T10:36:06')" % (NID + 2),
         "INSERT OR REPLACE INTO order_item_rule (item_norm, item, rule, value, set_by, set_at, note) VALUES ('LINVIZ 600', 'LINVIZ 600', 'never', NULL, 'manoj', '2026-11-22T09:24:27', 'S778 until a bill brings it · since 22-Nov')",
         "INSERT OR REPLACE INTO order_item_rule (item_norm, item, rule, value, set_by, set_at, note) VALUES ('CHEXID D', 'CHEXID D', 'never', NULL, 'manoj', '2026-11-25T10:36:06', 'S778 until a bill brings it · since 25-Nov')",
         "INSERT INTO purchase_audit (at, who, action, ref, detail) VALUES ('2026-11-22T09:24:27', 'manoj', 's778_na_stop', '%d', '{}')" % (NID + 1),
         "INSERT INTO purchase_audit (at, who, action, ref, detail) VALUES ('2026-11-25T10:36:06', 'manoj', 's778_na_stop', '%d', '{}')" % (NID + 2)]
ASKED = ("INSERT INTO order_s778_na (id, item_norm, item, supplier_norm, vendor, kind, ref, qty, by, at, last_bought, max_line, status) VALUES "
         "(%d, 'TYRO BR', 'TYRO BR', 'KEDAR PHARMACEUTICAL', 'KEDAR PHARMACEUTICAL', 'late', '0:0', '40 patte', 'alisha', '%sT09:00:00', '2026-12-03', 0, 'asked')" % (NID + 3, TD))
OFF = "INSERT OR REPLACE INTO setting (key, value) VALUES ('s778.lift_by_sheet','0')"
def dbcopy(tag, sql=()):
    p = os.path.join(TMP, tag + ".db")
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); d = sqlite3.connect(p); s.backup(d); s.close()
    for q in sql:
        d.execute(q)
    d.commit(); d.close(); return p
def run(folder, db, extra=(), stub=None):
    env = dict(os.environ, FINANCE_DB=db, PYTHONHASHSEED="0", ORDER_PUSH_NONE="1")
    if stub:
        env["OWNER_NOTICE_STUB"] = stub; env.pop("ORDER_PUSH_NONE", None)
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", PROBE] + list(extra), cwd=folder, env=env, capture_output=True, text=True, timeout=300)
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
def has(cards, dealer, item): return any(d.startswith(dealer) and item in items for d, items in (cards or []))
def st(na, item): return next((r for r in na if r["item"] == item), None)
_k = [0]
def fresh(sql):                                                # a NEW copy for every run: the kit writes (the lift), so no two runs share one
    _k[0] += 1; return dbcopy("c%d" % _k[0], sql)
PLAIN = [FRESH]; SC = [FRESH] + STOPS + SCENE(); ASK = SC + [ASKED]; OFFS = [FRESH, OFF] + STOPS + SCENE(); OLDL = [FRESH] + STOPS + SCENE(old_chexid=True)
def expected_lifts(db):
    """The copy's own stops whose medicine sits on its newest Marg sheet on a line created after the stop -- what the kit must lift, no more."""
    c = sqlite3.connect("file:%s?mode=ro" % db, uri=True); c.row_factory = sqlite3.Row
    ns = c.execute("SELECT id FROM order_sheet ORDER BY COALESCE(NULLIF(stamp,''),'0') DESC, taken_at DESC, id DESC LIMIT 1").fetchone()
    out = set()
    if ns:
        lines = [(str(r["item"]).strip().upper(), str(r["created_at"] or "")) for r in c.execute("SELECT item, created_at FROM order_sheet_line WHERE last_sheet=?", (ns["id"],))]
        for r in c.execute("SELECT id, item_norm, item, answered_at, at FROM order_s778_na WHERE status='stop' AND cleared_at IS NULL"):
            since = str(r["answered_at"] or r["at"] or "")
            names = {str(r["item_norm"]).upper(), str(r["item"]).upper()}
            if any((it in names or it.startswith(tuple(x + " " for x in names))) and cr > since for it, cr in lines):
                out.add(int(r["id"]))
    c.close(); return out
def w1():
    db1, db2 = fresh(PLAIN), fresh(PLAIN)
    exp = expected_lifts(db1)
    a, b = run(NEW, db1), run(OLD, db2)
    lifted = {int(x[1]) for x in a["aud"] if x[0] == "s1164_lift"}
    if not exp:
        return (a["cards"] == b["cards"] and a["na"] == b["na"] and a["aud"] == [], "cards differ or something lifted: aud=%s" % a["aud"])   # his page may still name an earlier lift
    return (lifted == exp and len(a["info"]) == len(exp) and len([x for x in a["aud"] if x[0] == "s1164_told"]) == len(exp), "lifted=%s expected=%s info=%d" % (lifted, exp, len(a["info"])))
chk("W1 the live copy as it is: nothing lifted and nothing written unless a stop's medicine sits on the newest sheet on a line newer than the stop -- then exactly those, each told once and on his page", w1)
def w2():
    a, b = run(NEW, fresh(SC)), run(OLD, fresh(SC))
    c, l = st(a["na"], "CHEXID D"), st(a["na"], "LINVIZ 600")
    return (has(a["cards"], "GUNINA", "CHEXID D") and has(a["cards"], "KEDAR", "LINVIZ 600 6T") and not has(b["cards"], "GUNINA", "CHEXID D") and not has(b["cards"], "KEDAR", "LINVIZ 600 6T")
            and c and l and c["status"] == "keep" and l["status"] == "keep" and str(c["by"]).startswith("sheet:") and c["at"] == TD and not c["cleared"]
            and a["rules"] == [] and a["same"] is True, "new=%s old=%s na=%s rules=%s" % (a["cards"], b["cards"], a["na"], a["rules"]))
chk("W2 the scene: CHEXID D and LINVIZ 600, stopped in Nov, on Darpan's sheet of today -- both lifted through the Undo door (row 'keep' by sheet:<line>, the 'never' rule gone), both on the cards; the live file keeps them off", w2)
def w3():
    a = run(NEW, fresh(SC))
    lifts = [x for x in a["aud"] if x[0] == "s1164_lift"]; undos = [x for x in a["aud"] if x[0] == "s778_na_undo"]
    return (len(lifts) == 2 and len(undos) == 2 and all(str(x[2]).startswith("sheet:") for x in undos) and a["same"] is True, "aud=%s" % a["aud"])
chk("W3 idempotent: two reads of the cards lift each stop once (audit s1164_lift 2, s778_na_undo 2 by sheet:<line>)", w3)
def w4():
    a = run(NEW, fresh(ASK))
    t = st(a["na"], "TYRO BR")
    return (t and t["status"] == "asked" and not has(a["cards"], "KEDAR", "TYRO BR") and has(a["cards"], "KEDAR", "LINVIZ 600 6T"), "na=%s cards=%s" % (a["na"], a["cards"]))
chk("W4 an 'asked' row (a staff tap he has not answered) is not lifted by the sheet: TYRO BR stays off the cards, his answer stays his", w4)
def w5():
    a, b = run(NEW, fresh(OFFS)), run(OLD, fresh(OFFS))
    return (a["cards"] == b["cards"] and a["na"] == b["na"] and a["aud"] == [], "cards=%s aud=%s" % (a["cards"], a["aud"]))
chk("W5 setting s778.lift_by_sheet = 0: nothing lifted, the cards as the live file gives them", w5)
def w6():
    a, b = run(NEW, fresh(SC)), run(OLD, fresh(SC))
    ok = len(a["info"]) == 2 and b["info"] == [] and all(k == "stoplift" for k, _i, _h in a["info"])
    hc = next((h for k, i, h in a["info"] if i == "CHEXID D"), "")
    ok = ok and "you stopped it 25-11-2026" in hc and "GUNINA" in hc and ("Marg sheet of %s" % TODAY.strftime("%d-%m-%Y")) in hc and "the stop is lifted" in hc
    later = run(NEW, fresh(SC), ("day", (TODAY + dt.timedelta(days=8)).isoformat()))
    return (ok and later["info"] == [], "info=%s later=%s" % (a["info"], later["info"]))
chk("W6 his page: 'For your information' names both lifts in his words (stopped dd-mm-yyyy, the dealer, the sheet's day); gone after 7 days; the live file shows none", w6)
def w7():
    stub = os.path.join(TMP, "push.jsonl")
    run(NEW, fresh(SC), stub=stub)
    rows = [json.loads(x) for x in open(stub, encoding="utf-8")] if os.path.exists(stub) else []
    keys = sorted(r["key"] for r in rows)
    return (len(rows) == 2 and all(k.startswith("stoplift:") for k in keys) and all("Stop lifted:" in r["title"] for r in rows) and all("Darpan ordered it again" in r["body"] for r in rows)
            and not any(re.search(r"\d{10}", r["body"]) for r in rows), "rows=%s" % rows)
chk("W7 one push to him per lift (title 'Stop lifted: <item>', the body in his words), never a number", w7)
def w8():
    a, b = run(NEW, fresh(SC), ("boom",)), run(OLD, fresh(SC))
    return (a["cards"] == b["cards"] and a["aud"] == [] and st(a["na"], "CHEXID D")["status"] == "stop", "cards=%s aud=%s" % (a["cards"], a["aud"]))
chk("W8 the Undo door failing: nothing lifted, nothing written, the cards as the live file gives them", w8)
def w9():
    a = run(NEW, fresh(SC), ("cron",))
    return (a["cron"] >= 2 and st(a["na"], "CHEXID D")["status"] == "keep" and st(a["na"], "LINVIZ 600")["status"] == "keep", "cron=%s na=%s" % (a["cron"], a["na"]))
chk("W9 the cron pass (clear_by_bills) lifts by the sheet too", w9)
def w10():
    a = run(NEW, fresh(OLDL))
    return (st(a["na"], "CHEXID D")["status"] == "stop" and st(a["na"], "LINVIZ 600")["status"] == "keep" and not has(a["cards"], "GUNINA", "CHEXID D"), "na=%s" % a["na"])
chk("W10 a sheet line older than the stop does not lift it (CHEXID D's line of 20-Nov stays held; LINVIZ 600's of today lifts)", w10)
shutil.rmtree(TMP, ignore_errors=True)
if CONTROL:
    print("CONTROL: %d/%d went red as they must -- %s" % (len(red), n[1], "; ".join(x.split()[0] for x in red)))
else:
    print("S1164 walk %d/%d" % (n[0], n[1]))
