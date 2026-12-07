#!/usr/bin/env python3
# walk_s1169.py NEWDIR OLDDIR COPYDB [--control] -- kit S1169_STOPLIFT_ON_TICK (F-2057). Each check on a fresh copy of COPYDB (a copy of the
# live database) in its own python: NEWDIR (the kit laid over) beside OLDDIR (the live files). --control: NEWDIR is the live folder; the
# kit's own checks must go red. The scene is S1164's: a made-up Marg sheet of today (free ids) carrying CHEXID D, LINVIZ 600 6T, TYRO BR,
# and the two Nov stops re-made on the copy. Nothing can leave: OWNER_NOTICE_STUB and ORDER_PUSH_STUB catch every message, the off-dir and
# the tick's lock are the walk's own. Last line "S1169 walk N/M" or "CONTROL: R/M went red as they must". Prints no phone number.
import json, os, re, sqlite3, subprocess, sys, tempfile, datetime as dt, shutil
NEW, OLD, DB = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv
TMP = tempfile.mkdtemp(prefix="w1169_")
PROBE = r'''
import json, os, sys, sqlite3
sys.path.insert(0, os.getcwd())
args = sys.argv[1:]
if "brokennotice" in args:
    sys.modules["owner_notice"] = type(sys)("owner_notice")       # an owner_notice that cannot queue: the lift must stand
import order_sheet as OS, porders_s454, order_s778 as S
con = sqlite3.connect(os.environ["FINANCE_DB"]); con.row_factory = sqlite3.Row
A0 = int(con.execute("SELECT COALESCE(MAX(id),0) FROM purchase_audit").fetchone()[0])   # only what THIS run writes counts
STUB = os.environ["OWNER_NOTICE_STUB"]
def stub():
    if not os.path.exists(STUB):
        return []
    return [json.loads(x) for x in open(STUB, encoding="utf-8") if '"stoplift:' in x]
out = dict(kit=getattr(S, "KIT_S1169", None))
if "cards" in args:
    out["cards"] = [(e["sn"].split()[0], sorted(l["item"] for l in e["lines"])) for e in OS.entries(con)]
if "cards2" in args:
    out["cards2"] = [(e["sn"].split()[0], sorted(l["item"] for l in e["lines"])) for e in OS.entries(con)]
if "cron" in args:
    out["cron"] = S.clear_by_bills(con)
if "resend" in args:
    f = getattr(S, "resend_s1169", None)
    out["resend"] = f(con) if f else None
    out["resend2"] = f(con) if f else None
out["stub_after_lift"] = len(stub())
if "tick" in args:
    import owner_notice as N
    out["tick"] = N.tick(con)
    out["tick2"] = N.tick(con)
out["stub"] = [dict(key=r["key"], title=r["title"], body=r["body"]) for r in stub()]
has = con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='owner_notice'").fetchone()
out["rows"] = [dict(key=r[0], kind=r[1], title=r[2], body=r[3], sent=r[4] is not None, how=r[5], tries=r[6])
               for r in con.execute("SELECT key, kind, title, body, sent_at, how, tries FROM owner_notice WHERE key LIKE 'stoplift:%' ORDER BY key")] if has else []
out["na"] = [dict(id=r["id"], item=r["item"], status=r["status"], by=r["answered_by"]) for r in con.execute(
    "SELECT * FROM order_s778_na WHERE item_norm IN ('CHEXID D','LINVIZ 600','TYRO BR') ORDER BY id")]
out["queued"] = [json.loads(r[0] or "{}").get("new") for r in con.execute("SELECT detail FROM purchase_audit WHERE action='s1169_queued' AND id>? ORDER BY id", (A0,))]
print("JSON" + json.dumps(out, ensure_ascii=False, default=str))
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
_SCENE_1164 = SCENE
def SCENE(old_chexid=False):                                   # S1169: the made-up sheet's md5 and entry numbers free too (a copy may already carry one)
    return [q.replace("'walk1164'", "'w1169-%d'" % SID).replace("'OP-", "'W%d-" % SID) for q in _SCENE_1164(old_chexid)]
OFFD = os.path.join(TMP, "off"); os.makedirs(OFFD, exist_ok=True)
def dbcopy(tag, sql=()):
    p = os.path.join(TMP, tag + ".db")
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); d = sqlite3.connect(p); s.backup(d); s.close()
    for q in sql:
        d.execute(q)
    d.commit(); d.close(); return p
_k = [0]
def fresh(sql):                                                # a NEW copy and a NEW stub for every run
    _k[0] += 1; return dbcopy("c%d" % _k[0], sql)
def run(folder, db, extra=()):
    env = dict(os.environ, FINANCE_DB=db, PYTHONHASHSEED="0", OWNER_NOTICE_STUB=db + ".stub", ORDER_PUSH_STUB=db + ".push",
               FINANCE_OFF_DIR=OFFD, OWNER_NOTICE_LOCK=db + ".lock")
    env.pop("ORDER_PUSH_NONE", None)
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
PLAIN = [FRESH]; SC = [FRESH] + STOPS + SCENE(); OFFS = [FRESH, OFF] + STOPS + SCENE()
KEYS = sorted(["stoplift:%d" % (NID + 1), "stoplift:%d" % (NID + 2)])
def st(na, item): return next((r for r in na if r["item"] == item), {})
def mine(a):                                                   # the scene's own rows only (a copy of live may carry earlier stoplift rows)
    a["rows"] = [r for r in a["rows"] if r["key"] in KEYS]; a["stub"] = [m for m in a["stub"] if m["key"] in KEYS]; return a
def x1():
    a, b = mine(run(NEW, fresh(SC), ("cards",))), mine(run(OLD, fresh(SC), ("cards",)))
    rows = a["rows"]
    return (a["cards"] == b["cards"] and [r["key"] for r in rows] == KEYS and all(r["kind"] == "stoplift" and not r["sent"] and r["tries"] == 0 for r in rows)
            and a["stub_after_lift"] == 0 and st(a["na"], "CHEXID D").get("status") == "keep",
            "rows=%s stub=%s cards_same=%s" % ([(r["key"], r["sent"]) for r in rows], a["stub_after_lift"], a["cards"] == b["cards"]))
chk("X1 the scene's two lifts: each QUEUED as an unsent owner_notice row (stoplift:<row>, kind stoplift) -- nothing sent from the lift itself; the cards as the live files give them", x1)
def x2():
    a = mine(run(NEW, fresh(SC), ("cards", "tick")))
    rows, s = a["rows"], a["stub"]
    t = sorted(m["title"] for m in s)
    return (len(s) == 2 and t == ["Stop lifted: CHEXID D", "Stop lifted: LINVIZ 600"] and all(r["sent"] and r["how"] == "stub" and r["tries"] == 1 for r in rows)
            and len(rows) == 2 and a["tick"].get("ok") and a["tick2"].get("ok"),
            "stub=%s rows=%s tick=%s" % (t, [(r["key"], r["sent"], r["how"], r["tries"]) for r in rows], a["tick"]))
chk("X2 the five-minute tick sends each once on the owner road (how recorded, tries 1); a second tick sends nothing more", x2)
def x3():
    a = mine(run(NEW, fresh(SC), ("cards", "cards2")))
    return (len(a["rows"]) == 2 and a["queued"] == [True, True] and a["cards"] == a["cards2"], "rows=%d queued=%s" % (len(a["rows"]), a["queued"]))
chk("X3 two reads of the cards: one row per lift, never two (audit s1169_queued new=True twice, nothing more)", x3)
def x4():
    a = mine(run(NEW, fresh(SC), ("cron",)))
    return (a["cron"] >= 2 and [r["key"] for r in a["rows"]] == KEYS and a["stub_after_lift"] == 0, "cron=%s rows=%s" % (a["cron"], a["rows"]))
chk("X4 the cron pass (clear_by_bills) queues the same way", x4)
def x5():
    a = mine(run(NEW, fresh(OFFS), ("cards",)))
    return (a["rows"] == [] and a["stub_after_lift"] == 0 and st(a["na"], "CHEXID D").get("status") == "stop", "rows=%s" % a["rows"])
chk("X5 setting s778.lift_by_sheet = 0: nothing lifted, nothing queued", x5)
def x6():
    a, b = mine(run(NEW, fresh(SC), ("brokennotice", "cards"))), run(NEW, fresh(SC), ("cards",))
    return (a["cards"] == b["cards"] and st(a["na"], "CHEXID D").get("status") == "keep" and st(a["na"], "LINVIZ 600").get("status") == "keep" and a["rows"] == [],
            "cards_same=%s na=%s rows=%s" % (a["cards"] == b["cards"], a["na"], a["rows"]))
chk("X6 owner_notice cannot queue: the lifts stand, the cards the same, nothing half-written", x6)
def x7():
    db = fresh(SC)
    run(OLD, db, ("cards",))                                    # lifted by the live files (sent straight, no row) -- 07-Dec's state
    a = mine(run(NEW, db, ("resend",)))
    rs = sorted(i for i, _it in (a["resend"] or []) if i in (NID + 1, NID + 2))   # the live copy's own lifts may be queued beside
    body = {r["title"]: r["body"] for r in a["rows"]}
    bc = body.get("Stop lifted: CHEXID D", ""); bl = body.get("Stop lifted: LINVIZ 600", "")
    td = dt.date.today().strftime("%d-%b")
    return (rs == [NID + 1, NID + 2] and a["resend2"] == [] and "You stopped CHEXID D on 25-Nov" in bc and "You stopped LINVIZ 600 on 22-Nov" in bl
            and ("Marg sheet of %s" % td) in bc and "Gunina" in bc and "Kedar" in bl and all(not r["sent"] for r in a["rows"]),
            "resend=%s again=%s bodies=%s" % (a["resend"], a["resend2"], [bc[:120], bl[:120]]))
chk("X7 the re-send: lifts with no owner_notice row (as on 07-Dec) are queued once each, in his words with the stop's own date; a second call queues none", x7)
def x8():
    db = fresh(SC)
    run(NEW, db, ("cards",))
    a = mine(run(NEW, db, ("resend",)))
    rs = [i for i, _it in (a["resend"] or []) if i in (NID + 1, NID + 2)]
    return (a["resend"] is not None and rs == [] and len(a["rows"]) == 2, "resend=%s rows=%d" % (a["resend"], len(a["rows"])))
chk("X8 the re-send skips a lift that already has its row", x8)
def oracle(db):
    c = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
    lo = (dt.date.today() - dt.timedelta(days=1)).isoformat()
    has = {r[0] for r in c.execute("SELECT key FROM owner_notice")}
    out = sorted(int(r[0]) for r in c.execute("SELECT id, answered_at FROM order_s778_na WHERE status='keep' AND answered_by LIKE 'sheet:%'")
                 if str(r[1] or "")[:10] >= lo and ("stoplift:%d" % int(r[0])) not in has)
    c.close(); return out
def x9():
    db = fresh(PLAIN); exp = oracle(db)
    a = run(NEW, db, ("resend",))
    got = sorted(i for i, _it in (a["resend"] or [])) if a["resend"] is not None else None
    return (got == exp and a["resend2"] == [], "got=%s expected=%s" % (got, exp))
chk("X9 the live copy as it is: the re-send queues exactly the lifts of the last day that have no row (oracle from the tables), once", x9)
def x10():
    a = mine(run(NEW, fresh(SC), ("cards", "tick")))
    txt = " ".join(r["title"] + " " + r["body"] for r in a["rows"]) + " ".join(m["body"] for m in a["stub"])
    return (bool(a["rows"]) and not re.search(r"\d{10}", txt) and all(r["title"].startswith("Stop lifted: ") for r in a["rows"]), "rows=%d" % len(a["rows"]))
chk("X10 never a number in a message; the title 'Stop lifted: <item>'", x10)
shutil.rmtree(TMP, ignore_errors=True)
if CONTROL:
    print("CONTROL: %d/%d went red as they must -- %s" % (len(red), n[1], "; ".join(x.split()[0] for x in red)))
else:
    print("S1169 walk %d/%d" % (n[0], n[1]))
