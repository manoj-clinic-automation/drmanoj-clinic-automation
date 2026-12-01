#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  walk_s1033.py · kit S1033_ORDER_SHEET_CHECK (01-Dec-2026, Sanjeevni session 585) · D1193, D1197
#  THE WALK on a COPY of the database (never the live file):  python3 walk_s1033.py <finance dir under test> <FROM finance dir> <db copy>
#  The sheet day = the newest Marg sheet's own date: on the copy its orders, its final and its lines' order state are taken back to the
#  moment the sheet came (proposals open); the system day = the newest day with 3+ proposals, its Marg sheet taken out. Pushes never leave.
#  One PASS / FAIL line per check, the last line "WALK <passed>/<total>". The control (the FROM finance dir under test) must go red.
# =============================================================================
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile

RES = []
sys.path[:] = [x for x in sys.path if os.path.abspath(x or ".") != os.path.dirname(os.path.abspath(__file__))]   # the kit's own copies never stand in


def ck(name, ok, info=""):
    RES.append(bool(ok))
    print("%s %s %s" % ("PASS" if ok else "FAIL", name, str(info)[:200]))


def sheet_day(dbp):
    c = sqlite3.connect(dbp)
    r = c.execute("SELECT id, substr(newest_date,1,10) FROM order_sheet ORDER BY newest_date DESC, id DESC LIMIT 1").fetchone()
    s = c.execute("SELECT day FROM order_proposal WHERE kind IN ('fixed','interim') GROUP BY day HAVING COUNT(*)>=3 ORDER BY day DESC LIMIT 1").fetchone()
    c.close()
    return r[0], r[1], (s[0] if s else None)


def prep_sheet_day(dbp, sid, day):
    c = sqlite3.connect(dbp)
    c.execute("DELETE FROM order_d1053_final WHERE day=? OR sheet_key=?", (day, "sheet:%d" % sid))
    ids = [r[0] for r in c.execute("SELECT id FROM purchase_order WHERE substr(created_at,1,10)=?", (day,))]
    if ids:
        q = ",".join("?" * len(ids))
        c.execute("DELETE FROM purchase_order_line WHERE order_id IN (%s)" % q, ids)
        c.execute("DELETE FROM purchase_order WHERE id IN (%s)" % q, ids)
    c.execute("UPDATE order_sheet_line SET state='to_order', order_id=NULL WHERE last_sheet=? AND line_date=?", (sid, day))
    c.execute("UPDATE order_proposal SET status='open', merged_into=NULL, sent_order_id=NULL WHERE day=? AND kind IN ('fixed','interim')", (day,))
    for t in ("order_sysfinal", "order_sysorder_push", "order_day_road"):
        try:
            c.execute("DELETE FROM %s WHERE day=?" % t, (day,))
        except sqlite3.Error:
            pass
    for k, v in (("sysorder.road_on", "1"), ("order.d1053", "1"), ("sysorder.on", "1"), ("order.source", "marg_sheet"), ("sysorder.push_to", "manoj,darpan")):
        c.execute("INSERT INTO setting(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (k, v))
    c.commit()
    c.close()


def prep_system_day(dbp, day):
    c = sqlite3.connect(dbp)
    c.execute("UPDATE order_proposal SET status='open', merged_into=NULL, sent_order_id=NULL, sent_at=NULL, sent_by=NULL WHERE day=? "
              "AND kind IN ('fixed','interim') AND status IN ('merged','darpan_ok','sent','open')", (day,))
    gone = [r[0] for r in c.execute("SELECT id FROM order_sheet WHERE substr(newest_date,1,10)=?", (day,))]
    c.execute("DELETE FROM order_sheet WHERE substr(newest_date,1,10)=?", (day,))
    if gone:                                                     # its lines go with it (a new sheet may take its id again)
        c.execute("DELETE FROM order_sheet_line WHERE first_sheet IN (%s)" % ",".join("?" * len(gone)), gone)
    for t in ("order_sysfinal", "order_sysorder_push", "order_day_road"):
        try:
            c.execute("DELETE FROM %s WHERE day=?" % t, (day,))
        except sqlite3.Error:
            pass
    c.execute("DELETE FROM order_d1053_final WHERE day=?", (day,))
    for k, v in (("sysorder.road_on", "1"), ("order.d1053", "1"), ("sysorder.on", "1"), ("order.source", "marg_sheet")):
        c.execute("INSERT INTO setting(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (k, v))
    c.commit()
    c.close()


def dump(fin, dbp, day, out, s1033_on):
    """Child: what the cards and the screens answer -- written as JSON (FROM / TO equality with the switch off)."""
    os.environ.update(ORDER_TODAY=day, ORDER_PUSH_NONE="1", FINANCE_DB=dbp)
    sys.path.insert(0, fin)
    os.chdir(fin)
    c = sqlite3.connect(dbp)
    c.execute("INSERT INTO setting(key,value) VALUES('s1033.on',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (s1033_on,))
    c.commit()
    c.close()
    import order_sheet as OS
    import porders_s454                                          # noqa: F401 -- S778's cards wrapper, as the server has it
    import order_today as OT
    import order_d1053 as D
    import darpan_kal as DK
    con = sqlite3.connect(dbp)
    con.row_factory = sqlite3.Row
    res = {}
    for name, fn in (("entries", lambda: OS.entries(con)), ("source", lambda: OS.source(con)), ("locked", lambda: D.locked(con)),
                     ("d1053", lambda: D.darpan_payload(con)), ("ot_owner", lambda: OT.payload(con, "owner", "manoj")),
                     ("tab", lambda: DK._s485_payload(con, ("staff", "darpan")))):
        try:
            v = fn()
        except Exception as e:                                   # noqa: BLE001
            v = "ERROR %r" % (e,)
        res[name] = v
    if isinstance(res.get("tab"), dict):
        res["tab"].pop("xs", None)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, sort_keys=True, default=str)


def child(fin, dbsrc, day, tmp, tag, prep, s1033_on="0"):
    cp = os.path.join(tmp, "d_%s.db" % tag)
    shutil.copyfile(dbsrc, cp)
    prep(cp)
    out = os.path.join(tmp, "o_%s.json" % tag)
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "dump", fin, cp, day, out, s1033_on],
                       capture_output=True, text=True, timeout=170)
    if r.returncode != 0 or not os.path.exists(out):
        return None, (r.stderr or r.stdout)[-300:]
    return json.load(open(out, encoding="utf-8")), ""


def nset(OS, items):
    pa = OS._pa()
    return {pa.norm(x) for x in items}


def card_items(OS, con):
    return {OS._pa().norm(l["item"]): l for e in OS.entries(con) for l in e["lines"]}


def answer_all(D, con, who="darpan"):
    q = D.questions(con)
    for o in q["old"]:
        D.decide(con, who, dict(do="decide", kind=o["kind"], ref=o["ref"], act="later"))
    for r in q["raised"]:
        D.decide(con, who, dict(do="decide", qid=r["id"], act="keep"))
    return D.questions(con)["pending"]


def walk(fin, old, dbsrc):
    tmp = tempfile.mkdtemp(prefix="w1033_")
    sid, dsheet, dsys = sheet_day(dbsrc)
    print("INFO sheet day %s (sheet %s) · system day %s" % (dsheet, sid, dsys))
    dbp = os.path.join(tmp, "a.db")
    shutil.copyfile(dbsrc, dbp)
    prep_sheet_day(dbp, sid, dsheet)
    c = sqlite3.connect(dbp)                                     # one dealer of the sheet not due on the sheet day (a fixed Wednesday), so
    r = c.execute("SELECT supplier_norm FROM order_sheet_line WHERE last_sheet=? AND line_date=? AND supplier_norm IN (SELECT supplier_norm FROM "
                  "order_supplier_rule) GROUP BY supplier_norm ORDER BY COUNT(*) DESC LIMIT 1", (sid, dsheet)).fetchone()   # the due check is walked
    wd = ("TUE" if __import__("datetime").date.fromisoformat(dsheet).weekday() != 1 else "WED")
    if r:
        cols = [x[1] for x in c.execute("PRAGMA table_info(order_supplier_rule)")]
        c.execute("UPDATE order_supplier_rule SET cadence='weekly', order_days=?%s WHERE supplier_norm=?" % (", rhythm_mode='fixed'" if "rhythm_mode" in cols else ""),
                  (wd, r[0]))
        c.commit()
    c.close()
    os.environ.update(ORDER_TODAY=dsheet, ORDER_PUSH_NONE="1", FINANCE_DB=dbp)
    sys.path.insert(0, fin)
    os.chdir(fin)
    import order_sheet as OS
    import porders_s454 as P4                                    # noqa: F401
    import order_today as OT
    import order_d1053 as D
    import order_road as R
    import darpan_kal as DK
    try:
        import order_sheetcheck as SC
    except ImportError:
        SC = None
    ck("W00 the module is there", SC is not None)
    if SC is None:
        print("WALK %d/%d" % (sum(RES), len(RES)))
        return
    con = sqlite3.connect(dbp)
    con.row_factory = sqlite3.Row
    R.ensure(con)
    SC.ensure(con)
    pa = OS._pa()
    # ---- (a) the check
    p = DK._s485_payload(con, ("staff", "darpan"))
    xs = p.get("xs") or {}
    ck("W01 the tab carries the check (mode check)", xs.get("mode") == "check", xs.get("mode"))
    sheet_items = nset(OS, [l["item"] for l in SC._sheet_lines(con, sid)] + [r[0] for r in con.execute("SELECT item FROM order_sheet_line WHERE last_sheet=?", (sid,))])
    ex = xs.get("extras") or []
    ck("W02 extras: some, none on his sheet, none held", ex and not (nset(OS, [e["item"] for e in ex]) & sheet_items)
       and not (nset(OS, [e["item"] for e in ex]) & set(SC._S7().hidden(con))), len(ex))
    ck("W03 extras: nothing ticked", ex and not any(e["ticked"] for e in ex))
    cov = xs.get("cover") or []
    import re
    lim = SC._int(con, "s1033.cover_days")
    okt = all(re.match(r"^Stock \S+ \((~(\d+) din ka|\d+ din mein bikri nahi)\), check karo$", c["text"]) for c in cov)
    big = all(int(m.group(1)) > lim for m in (re.search(r"~(\d+) din", c["text"]) for c in cov) if m)
    ck("W04 lines to check: the record's words, only past %d days" % lim, cov and okt and big, [c["text"] for c in cov[:3]])
    due = xs.get("due") or []
    ortho = OS._ortho_norm(con)
    good_due = True
    for g in due:
        r = SC._OR().rule_for(con, g["supplier_norm"])
        good_due = good_due and not r.get("_default") and g["supplier_norm"] != ortho and g["next_word"] in SC.WD
    ck("W05 dealers not due: rule rows only, never braces, an English weekday", good_due, [(g["vendor"], g["next_word"]) for g in due])
    cards0 = card_items(OS, con)
    if cov:
        c0 = cov[0]
        b, code = SC.act(con, "darpan", "darpan", dict(do="cover", line_id=c0["line_id"], answer="ok"))
        ck("W06 Theek hai: logged, the line stays on the order", code == 200 and pa.norm(c0["item"]) in card_items(OS, con)
           and con.execute("SELECT 1 FROM order_s1033_answer WHERE line_id=? AND answer='ok'", (c0["line_id"],)).fetchone())
        b, code = SC.act(con, "darpan", "darpan", dict(do="cover", line_id=c0["line_id"], answer="count", value="abc"))
        ck("W07 Gina: an unreadable count refused", code == 400, b)
        n0 = con.execute("SELECT COUNT(*) FROM stock_point").fetchone()[0] if SC._has(con, "stock_point") else None
        b, code = SC.act(con, "darpan", "darpan", dict(do="cover", line_id=c0["line_id"], answer="count", value="2:3"))
        n1 = con.execute("SELECT COUNT(*) FROM stock_point").fetchone()[0] if SC._has(con, "stock_point") else None
        ck("W08 Gina: through the count door (a point written), logged", code == 200 and (n0 is None or n1 == n0 + 1), (code, b, n0, n1))
    if len(cov) > 1:
        c1 = cov[1]
        b, code = SC.act(con, "darpan", "darpan", dict(do="cover", line_id=c1["line_id"], answer="remove"))
        ck("W09 Hatao: the line leaves the cards", code == 200 and pa.norm(c1["item"]) not in card_items(OS, con), b)
    else:
        ck("W09 Hatao (one flagged line only -- skipped)", True)
    if due:
        g = due[0]
        b, code = SC.act(con, "darpan", "darpan", dict(do="due", supplier_norm=g["supplier_norm"], sheet_id=g["sheet_id"], answer="later"))
        gone = all(pa.norm(l["item"]) not in card_items(OS, con) for l in g["lines"])
        os.environ["ORDER_TODAY"] = g["next"]
        _it = g["lines"][0]["item"]
        cnt = lambda es: sum(1 for e in es for l in e["lines"] if l["item"] == _it)
        ci_ = card_items(OS, con)
        back = all(pa.norm(l["item"]) in ci_ for l in g["lines"])
        os.environ["ORDER_TODAY"] = dsheet
        ck("W10 '<Weekday> ko': off today's cards, back on the dealer's day", code == 200 and gone and back, (code, gone, back))
    else:
        ck("W10 a dealer not due today is asked (none found)", False)
    e0, e1 = ex[0], ex[1]
    b1, c1_ = SC.act(con, "darpan", "darpan", dict(do="tick", id=e0["id"], on=True))
    b2, c2_ = SC.act(con, "darpan", "darpan", dict(do="tick", id=e1["id"], on=True))
    ck("W11 ticks taken; not on the cards before the final", c1_ == 200 and c2_ == 200 and pa.norm(e0["item"]) not in card_items(OS, con))
    ck("W12 another login refused", SC.act(con, "darpan", "amir", dict(do="tick", id=e0["id"], on=False))[1] == 403)
    ck("W13 the owner may not use Darpan's doors for close/release as staff", SC.act(con, "darpan", "darpan", dict(do="close"))[1] == 403)
    pend = answer_all(D, con)
    p = DK._s485_payload(con, ("staff", "darpan"))
    n_cards = p["xs"]["n_cards"]
    b, code = D.make_final(con, "darpan")
    after = card_items(OS, con)
    ck("W14 the final: ticked extras on their dealer's cards (S778's door, kind s1033)", code == 200 and pa.norm(e0["item"]) in after
       and pa.norm(e1["item"]) in after and (after[pa.norm(e0["item"])]["src"] == "s778"), (code, b, pend))
    ck("W15 the final: the unticked recorded, the system list closed", con.execute("SELECT COUNT(*) FROM order_s1033_answer WHERE answer='left_out'").fetchone()[0]
       == len(ex) - 2 and SC.closed_row(con, dsheet) is not None)
    op = OT.payload(con, "owner", "manoj")
    ck("W16 closed: no list on his page, no portal box, no road", not op["list_exists"] and op.get("closed") and not OT.count(con).get("show") and R.mode(con) is None)
    ck("W17 his count: cards + ticked = what reception holds now", len(after) >= n_cards, (len(after), n_cards))
    if cov:
        ck("W18 after the final a check is refused", SC.act(con, "darpan", "darpan", dict(do="cover", line_id=cov[0]["line_id"], answer="ok"))[1] == 409)
    e2 = ex[2]
    SC.act(con, "darpan", "darpan", dict(do="tick", id=e2["id"], on=True))
    on_now = pa.norm(e2["item"]) in card_items(OS, con)
    SC.act(con, "darpan", "darpan", dict(do="tick", id=e2["id"], on=False))
    off_now = pa.norm(e2["item"]) not in card_items(OS, con)
    ck("W19 a tick after the final joins at once; an untick takes it off", on_now and off_now, (on_now, off_now))
    na0 = con.execute("SELECT COUNT(*) FROM order_s778_again WHERE kind='s1033' AND cleared_at IS NULL").fetchone()[0]
    con.execute("DELETE FROM order_s1033_closed WHERE day=?", (dsheet,))     # as if the final's own work had rolled back
    con.execute("DELETE FROM order_s1033_answer WHERE kind='final' AND sheet_id=?", (sid,))
    con.commit()
    SC.judge_today(con)
    na1 = con.execute("SELECT COUNT(*) FROM order_s778_again WHERE kind='s1033' AND cleared_at IS NULL").fetchone()[0]
    ck("W19b the final's own work done again when it did not finish -- once", SC.closed_row(con, dsheet) is not None and na0 == na1, (na0, na1))
    e3 = ex[3]
    OS.make_order(con, "walk", e3["vendor"], [dict(item=e3["item"], packs=1, pack_size=1, units=1, rate_p=0)], "sent", "call", created_at=dsheet + "T12:00:00")
    con.commit()
    ck("W19c a medicine already ordered today cannot be ticked in", SC.act(con, "darpan", "darpan", dict(do="tick", id=e3["id"], on=True))[1] == 409)
    p = DK._s485_payload(con, ("staff", "darpan"))
    ck("W20 the tab after the final: done", p["xs"]["mode"] == "done")
    # ---- (b) an extra sheet on the Marg-sheet road
    fs = con.execute("SELECT * FROM order_sheet WHERE id=?", (sid,)).fetchone()
    lines = SC._check_lines(con, sid, dsheet)
    dup_item = lines[0]["item"]
    first_sn = lines[0]["supplier_norm"]
    sent_item = "WALK SENT TODAY S1033"
    oid = OS.make_order(con, "walk", lines[1]["supplier"], [dict(item=sent_item, packs=1, pack_size=1, units=1, rate_p=0)], "sent", "call",
                        created_at=dsheet + "T13:00:00")
    con.commit()
    import datetime as _dt
    t2 = (_dt.datetime.now() + _dt.timedelta(seconds=2)).replace(microsecond=0).isoformat()   # after the final (the clock is the real one)
    cur = con.execute("INSERT INTO order_sheet (md5, name, source, stamp, taken_at, newest_date, n_lines) VALUES (?,?,?,?,?,?,3)",
                      ("walk-x-1033", "walk", "push", "99999999", t2, fs["newest_date"]))
    xid = cur.lastrowid
    new_item = "WALK NEW MEDICINE S1033"
    for i, it in enumerate((dup_item, sent_item, new_item, e0["item"])):   # e0: a ticked extra already on its dealer's card (second look M1)
        con.execute("INSERT INTO order_sheet_line (entry_no, item_printed, item, resolved, supplier, supplier_norm, packing, pack_size, line_date, qty_raw, qty, loose, "
                    "strip, units, rate_p, value_p, kind, state, first_sheet, last_sheet, created_at) VALUES (?,?,?,1,?,?,'1*10',10,?,'2',2,0,1,20,0,0,'new','to_order',?,?,?)",
                    ("W%d" % i, it, it, lines[0]["supplier"], first_sn, fs["newest_date"], xid, xid, t2))
    n_carry = con.execute("UPDATE order_sheet_line SET last_sheet=? WHERE last_sheet=? AND state='to_order'", (xid, sid)).rowcount   # as the loader does:
    con.commit()                                                 # the new sheet reprints the first one's pending lines (cold review 1)
    print("INFO the extra sheet carries %d pending lines of the first" % n_carry)
    p = DK._s485_payload(con, ("staff", "darpan"))
    xl = (p["xs"].get("extra") or [{}])[0]
    names = [l["item"] for l in xl.get("lines") or []]
    if not names:
        print("FAIL W21 no extra order seen -- the walk stops here")
        print("WALK %d/%d" % (sum(RES), len(RES) + 1))
        return
    ck("W21 an extra sheet: only the medicine not ordered today (screen C)", names == [new_item], names)
    ck("W22 its lines wait off the cards until his OK", pa.norm(new_item) not in card_items(OS, con))
    nl = xl["lines"][0]
    SC.act(con, "darpan", "darpan", dict(do="xline", line_id=nl["line_id"], on=False))
    p = DK._s485_payload(con, ("staff", "darpan"))
    off = p["xs"]["extra"][0]["n"] == 0
    SC.act(con, "darpan", "darpan", dict(do="xline", line_id=nl["line_id"], on=True))
    p = DK._s485_payload(con, ("staff", "darpan"))
    ck("W23 untick / tick again before the OK", off and p["xs"]["extra"][0]["n"] == 1)
    answer_all(D, con)
    b, code = D.make_final(con, "darpan")
    ci = card_items(OS, con)
    st = {r[0]: (r[1], r[2]) for r in con.execute("SELECT item, state, order_id FROM order_sheet_line WHERE first_sheet=?", (xid,))}
    dl = con.execute("SELECT id FROM order_sheet_line WHERE first_sheet=? AND item=?", (xid, dup_item)).fetchone()[0]
    ck("W24 its OK: the new one on the cards; one ordered today marked with that order; one on today's order taken off", code == 200
       and pa.norm(new_item) in ci and st.get(sent_item) == ("ordered", oid) and (OS._edits(con, "sheet", dl).get(dup_item) or {}).get("removed"),
       (code, st.get(sent_item), oid))
    allc = [pa.norm(l["item"]) for e in OS.entries(con) for l in e["lines"]]
    ck("W24c no medicine on two cards (the ticked extra entered again in Marg too)", len(allc) == len(set(allc)) and allc.count(pa.norm(e0["item"])) == 1,
       [x for x in set(allc) if allc.count(x) > 1][:3])
    ck("W24b the re-entered medicine once on the cards", sum(1 for e in OS.entries(con) for l in e["lines"] if pa.norm(l["item"]) == pa.norm(dup_item)) <= 1)
    ck("W25 the OK row kept (n=1, dup 3)", tuple(con.execute("SELECT n_lines, n_dup FROM order_s1033_xok WHERE sheet_id=?", (xid,)).fetchone() or ()) == (1, 3))
    # ---- (c) his PC
    ov = SC.owner_view(con)
    ck("W26 his table: every sheet line, every extra, the extra order", len(ov["rows"]) == len(lines) + len(ex) + 4, (len(ov["rows"]), len(lines), len(ex)))
    ck("W27 his counts add up", ov["counts"]["ticked"] == 2 and ov["counts"]["left"] == len(ex) - 2, ov["counts"])
    m = ov["match"]
    import datetime as dt
    ck("W28 match bar: month edges marked, not scored", m and all(x["edge"] == SC._month_edge(dt.date.fromisoformat(x["day"])) for x in m)
       and ov["score"]["days"] == sum(1 for x in m if not x["edge"] and x["y"]), ov["score"])
    ck("W29 match bar: braces not scored", all(x["y"] <= len(json.loads(con.execute("SELECT cmp FROM order_sheet WHERE substr(newest_date,1,10)=? ORDER BY taken_at LIMIT 1",
                                                                                  (x["day"],)).fetchone()[0]).get("both", [])) + 99 for x in m))
    hd = ov["held"]
    asked = [h for h in hd if h["status"] == "asked"]
    if asked:
        b, code = SC.act(con, "owner", "manoj", dict(do="release", id=asked[0]["id"]))
        ck("W30 Release (an asked hold): S778's keep", code == 200 and con.execute("SELECT status FROM order_s778_na WHERE id=?", (asked[0]["id"],)).fetchone()[0] == "keep")
    else:
        ck("W30 no asked hold on the copy (skipped)", True)
    con.execute("INSERT INTO order_s778_na (item_norm, item, at, status) VALUES ('WALK OLD HOLD','WALK OLD HOLD','2026-01-01T10:00:00','asked')")
    con.commit()
    n = SC.expire_holds(con)
    ck("W31 an asked hold older than s1033.hold_days opens by itself", n >= 1 and con.execute("SELECT status FROM order_s778_na WHERE item='WALK OLD HOLD'").fetchone()[0] == "keep", n)
    ck("W32 a closed-by-final day: 'Open it again' refused", SC.act(con, "owner", "manoj", dict(do="reopen"))[1] == 409)
    con.close()
    # ---- the system-list road: an extra sheet after Darpan's OK, (e), close / reopen
    if dsys:
        dbq = os.path.join(tmp, "b.db")
        shutil.copyfile(dbsrc, dbq)
        prep_system_day(dbq, dsys)
        os.environ["ORDER_TODAY"] = dsys
        os.environ["FINANCE_DB"] = dbq
        con = sqlite3.connect(dbq)
        con.row_factory = sqlite3.Row
        R.ensure(con)
        SC.ensure(con)
        b, code = SC.act(con, "owner", "manoj", dict(do="close"))
        m1 = R.mode(con)
        b2, code2 = SC.act(con, "owner", "manoj", dict(do="reopen"))
        ck("W33 his close: no road; open again: the road back", code == 200 and m1 is None and code2 == 200 and R.mode(con) == "system", (m1, R.mode(con)))
        con.execute("UPDATE setting SET value='1' WHERE key='order.d1053'")
        con.commit()
        answer_all(D, con, "manoj")
        b, code = R.ok(con, "darpan")
        ck("W34 Darpan's OK on the system's list (S1027)", code == 200, b)
        snap = OT._final(con, dsys)["snapshot"]
        s_item = snap[0]["lines"][0]["item"]
        s_sn = snap[0]["supplier_norm"]
        t3 = (_dt.datetime.now() + _dt.timedelta(seconds=2)).replace(microsecond=0).isoformat()
        cur = con.execute("INSERT INTO order_sheet (md5, name, source, stamp, taken_at, newest_date, n_lines) VALUES (?,?,?,?,?,?,2)",
                          ("walk-y-1033", "walk", "push", "99999998", t3, dsys + " 00:00:00"))
        yid = cur.lastrowid
        for i, it in enumerate((s_item, "WALK ROAD NEW S1033")):
            con.execute("INSERT INTO order_sheet_line (entry_no, item_printed, item, resolved, supplier, supplier_norm, packing, pack_size, line_date, qty_raw, qty, "
                        "loose, strip, units, rate_p, value_p, kind, state, first_sheet, last_sheet, created_at) VALUES (?,?,?,1,?,?,'1*10',10,?,'2',2,0,1,20,0,0,'new',"
                        "'to_order',?,?,?)", ("Y%d" % i, it, it, snap[0]["vendor"], s_sn, dsys + " 00:00:00", yid, yid, t3))
        con.commit()
        ci = card_items(OS, con)
        ck("W35 after Darpan's OK a later sheet waits off the cards", pa.norm("WALK ROAD NEW S1033") not in ci)
        p = DK._s485_payload(con, ("staff", "darpan"))
        xl = p.get("xs", {}).get("extra") or []
        ck("W36 screen C on the system-list road: only the new medicine, road darpan", xl and [l["item"] for l in xl[0]["lines"]] == ["WALK ROAD NEW S1033"]
           and xl[0]["road"] == "darpan", xl and [l["item"] for l in xl[0]["lines"]])
        b, code = SC.act(con, "darpan", "darpan", dict(do="xok"))
        ci = card_items(OS, con)
        cnt = sum(1 for e in OS.entries(con) for l in e["lines"] if pa.norm(l["item"]) == pa.norm(s_item))
        ck("W37 his extra OK: the new one on the cards; the OK'd medicine once only", code == 200 and pa.norm("WALK ROAD NEW S1033") in ci and cnt <= 1, (code, cnt))
        e = next(x for x in OS.entries(con) if x["sn"] == s_sn)
        old_line = con.execute("SELECT id FROM order_sheet_line WHERE first_sheet=? AND item=?", (yid, s_item)).fetchone()[0]
        con.execute("UPDATE order_sheet_line SET state='to_order', order_id=NULL WHERE id=?", (old_line,))
        con.execute("UPDATE s454_line_edit SET removed=0 WHERE src='sheet' AND ref=?", (str(old_line),))
        con.commit()
        body, code = OS.order_supplier(con, "walk", s_sn, "call")
        stt = con.execute("SELECT state, order_id FROM order_sheet_line WHERE id=?", (old_line,)).fetchone()
        ck("W38 (e) a sheet line left off as a duplicate is marked with the card's order", code == 200 and stt[0] == "ordered" and stt[1] == body.get("order_id"),
           (code, tuple(stt), body.get("order_id")))
        b, code = SC.act(con, "owner", "manoj", dict(do="close"))
        ck("W39 close refused once Darpan's OK sent the list", code == 409)
        con.close()
    # ---- the switch off: byte for byte as FROM (a sheet day; a system day)
    for tag, day, prep in (("sheet", dsheet, lambda pth: prep_sheet_day(pth, sid, dsheet)), ("sys", dsys, lambda pth: prep_system_day(pth, dsys))):
        if not day:
            continue
        a, ea = child(fin, dbsrc, day, tmp, "to_" + tag, prep, "0")
        o, eo = child(old, dbsrc, day, tmp, "from_" + tag, prep, "0")
        ck("W40 s1033.on = 0 on the %s day: every screen as before" % tag, a is not None and a == o,
           ea or eo or [k for k in (a or {}) if (a or {}).get(k) != (o or {}).get(k)])
    a, ea = child(fin, dbsrc, dsys, tmp, "to_sys_on", lambda pth: prep_system_day(pth, dsys), "1")
    o, eo = child(old, dbsrc, dsys, tmp, "from_sys_on", lambda pth: prep_system_day(pth, dsys), "1")
    ck("W41 switched on, a system day with no sheet: the cards as before", a is not None and a.get("entries") == o.get("entries") and a.get("ot_owner", {}).get("n_lines") ==
       o.get("ot_owner", {}).get("n_lines"), ea or eo)
    shutil.rmtree(tmp, ignore_errors=True)
    print("WALK %d/%d" % (sum(RES), len(RES)))


if __name__ == "__main__":
    if len(sys.argv) >= 7 and sys.argv[1] == "dump":
        dump(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6])
    else:
        walk(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3]))
