#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  walk_s1027.py · kit S1027_ORDER_CROSSCHECK (01-Dec-2026, Sanjeevni session 583) · D1193, D1194
#  THE WALK on a COPY of the database (never the live file), date-free:
#    python3 walk_s1027.py <finance dir under test> <FROM finance dir> <db copy>
#  The system day = the newest day with 3+ fixed/interim proposals (their rows made open on the copy, any Marg sheet of that day taken
#  out of the copy); the sheet day = the newest Marg sheet's own date (an untouched copy). Pushes go to a stub file, never a phone.
#  W21-W22 run the FROM and the TO modules in two fresh processes on two fresh copies and compare what they answer, byte for byte.
#  Prints one PASS / FAIL line per check and the last line "WALK <passed>/<total>". The control (the FROM finance dir as the one under
#  test) must go red.
# =============================================================================
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile

RES = []


def ck(name, ok, info=""):
    RES.append(bool(ok))
    print("%s %s %s" % ("PASS" if ok else "FAIL", name, str(info)[:220]))


def days_of(dbp):
    c = sqlite3.connect(dbp)
    try:
        r = c.execute("SELECT day FROM order_proposal WHERE kind IN ('fixed','interim') GROUP BY day HAVING COUNT(*)>=3 ORDER BY day DESC LIMIT 1").fetchone()
        s = c.execute("SELECT newest_date FROM order_sheet ORDER BY newest_date DESC, id DESC LIMIT 1").fetchone()
        return (r[0] if r else None), (str(s[0])[:10] if s else None)
    finally:
        c.close()


def prep_system_day(dbp, day):
    """The copy: the day's rows open (nothing sent, nothing merged), no Marg sheet of that day, settings as the installer leaves them,
    one open wrong-bill line (so the decisions gate is always walked)."""
    c = sqlite3.connect(dbp)
    c.execute("UPDATE order_proposal SET status='open', merged_into=NULL, sent_order_id=NULL, sent_at=NULL, sent_by=NULL WHERE day=? "
              "AND kind IN ('fixed','interim') AND status IN ('merged','darpan_ok','sent','open')", (day,))
    c.execute("DELETE FROM order_sheet WHERE substr(newest_date,1,10)=?", (day,))
    for t in ("order_sysfinal", "order_sysorder_push", "order_day_road"):
        try:
            c.execute("DELETE FROM %s WHERE day=?" % t, (day,))
        except sqlite3.Error:
            pass
    c.execute("DELETE FROM order_d1053_final WHERE day=?", (day,))
    for k, v in (("sysorder.push_to", "manoj,darpan"), ("sysorder.ready_at", "09:30"), ("sysorder.remind_at", "13:00"), ("sysorder.on", "1"),
                 ("sysorder.push", "1"), ("order.d1053", "1"), ("order.source", "marg_sheet")):
        c.execute("INSERT INTO setting (key, value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (k, v))
    c.execute("INSERT OR IGNORE INTO order_d1053_billq (scan, order_id, stamp, vendor, item, kind, read_qty, ordered, unit, status, made_at) "
              "VALUES (999001, NULL, 'B-W', 'WALK DEALER', 'WALK EXTRA LINE', 'extra', '1', '', '', 'open', ?)", (day + "T08:00:00",))
    c.commit()
    c.close()


def dump(fin, dbp, day, out, clock):
    """Child: what every screen and door of the order flow answers on `day` -- run on a fresh copy, written as JSON."""
    os.environ.update(ORDER_TODAY=day, ORDER_CLOCK=clock, ORDER_PUSH_NONE="1")
    sys.path.insert(0, fin)
    os.chdir(fin)
    import order_sheet as OS
    import order_today as OT
    import order_d1053 as D
    import darpan_kal as DK
    con = sqlite3.connect(dbp)
    con.row_factory = sqlite3.Row
    res = {}
    for name, fn in (("entries", lambda: OS.entries(con)),
                     ("source", lambda: OS.source(con)),
                     ("live", lambda: D.live(con)), ("locked", lambda: D.locked(con)), ("sheet_now", lambda: D.sheet_now(con)[0]),
                     ("banner_en", lambda: D.banner_html(con, True)), ("banner_hi", lambda: D.banner_html(con, False)),
                     ("questions", lambda: D.questions(con)),
                     ("d1053_payload", lambda: D.darpan_payload(con)),
                     ("ot_owner", lambda: OT.payload(con, "owner", "manoj")), ("ot_darpan", lambda: OT.payload(con, "darpan", "darpan")),
                     ("tab", lambda: DK._s485_payload(con, ("staff", "darpan"))),
                     ("sheet_en", lambda: OT.sheet_html(con, "owner", "manoj")), ("sheet_hi", lambda: OT.sheet_html(con, "darpan", ""))):
        try:
            v = fn()
        except Exception as e:                                   # noqa: BLE001
            v = "ERROR %r" % (e,)
        res[name] = v
    for k in ("sheet_en", "sheet_hi"):                           # the printed-at minute is the only clock on the sheet
        if isinstance(res.get(k), str):
            import re
            res[k] = re.sub(r"\d{2}-\d{2}-\d{4} \d{2}:\d{2}", "<t>", res[k])
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, sort_keys=True, default=str)
    con.close()


def child(fin, dbsrc, day, clock, tmp, tag, prep=False):
    cp = os.path.join(tmp, "d_%s.db" % tag)
    shutil.copyfile(dbsrc, cp)
    if prep:
        prep_system_day(cp, day)
    out = os.path.join(tmp, "o_%s.json" % tag)
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "dump", fin, cp, day, out, clock],
                       capture_output=True, text=True, timeout=600)
    if r.returncode != 0 or not os.path.exists(out):
        return None, (r.stderr or r.stdout)[-300:]
    return json.load(open(out, encoding="utf-8")), ""


def walk(fin, old, dbsrc):
    tmp = tempfile.mkdtemp(prefix="w1027_")
    dsys, dsheet = days_of(dbsrc)
    if not dsys:
        print("FAIL W0 no day with 3 or more proposals in the copy")
        print("WALK 0/1")
        return
    print("INFO system day %s · sheet day %s" % (dsys, dsheet))
    dbp = os.path.join(tmp, "a.db")
    shutil.copyfile(dbsrc, dbp)
    prep_system_day(dbp, dsys)
    stub = os.path.join(tmp, "push.jsonl")
    os.environ.update(ORDER_TODAY=dsys, ORDER_CLOCK="10:00", ORDER_PUSH_STUB=stub)
    os.environ.pop("ORDER_PUSH_NONE", None)
    sys.path.insert(0, fin)
    os.chdir(fin)
    import datetime as dt
    import order_sheet as OS
    import order_today as OT
    import order_d1053 as D
    import order_rules as OR
    import darpan_kal as DK
    try:
        import order_road as R
    except ImportError:
        R = None
    con = sqlite3.connect(dbp)
    con.row_factory = sqlite3.Row
    con.execute("UPDATE setting SET value='1' WHERE key='sysorder.road_on'")
    con.commit()
    if R:
        R.ensure(con)
    open_ids = [r[0] for r in con.execute("SELECT id, supplier_norm FROM order_proposal WHERE day=? AND status='open' AND kind IN ('fixed','interim')", (dsys,))
                if not int(OR.rule_for(con, r[1]).get("paused") or 0)]
    m = R.mode(con) if R else None
    ck("W1 a day with the system's list and no Marg sheet is 'system'", m == "system", m)
    tab = DK._s485_payload(con, ("staff", "darpan"))
    rd = tab.get("road") or {}
    ck("W2 Darpan's tab carries the road: system, decisions open, OK shut", rd.get("mode") == "system" and int(rd.get("pending") or 0) >= 1
       and rd.get("can_ok") is False and bool(tab.get("d1053")) and bool(tab.get("sysorder")), {k: rd.get(k) for k in ("mode", "pending", "can_ok")})
    ck("W3 before the OK reception's WhatsApp-all waits, its banner says whose OK", D.locked(con) is True and "Darpan ke OK ka intezaar" in D.banner_html(con, False)
       and "Waiting for Darpan" in D.banner_html(con, True), D.locked(con))
    pre = OT.payload(con, "owner", "manoj")
    pre_lines = sorted((b["supplier_norm"], l["item"], int(l["qty"])) for b in pre["suppliers"] if b["n"] for l in b["lines"] if not l["held"] and not l["ro"])
    body, code = OT.act(con, "darpan", "darpan", {"do": "final"})
    st_after = con.execute("SELECT COUNT(*) FROM order_proposal WHERE day=? AND status='open'", (dsys,)).fetchone()[0]
    ck("W4 the OK with decisions open is refused, nothing moves", code == 409 and body.get("error") == "pending" and st_after == len(open_ids)
       and not con.execute("SELECT 1 FROM order_sysfinal WHERE day=?", (dsys,)).fetchone(), (code, body.get("error"), body.get("message")))
    # Darpan answers every decision (Abhi nahi chahiye / Rehne do; the wrong bill kept on its own page)
    n0, q = R.pending(con) if R else (0, D.questions(con))
    import order_s778 as S7
    madd = None                                                  # an old line of Marg's open order put back on the order (cold review M1)
    for o in q["old"]:
        c_ = S7.find_line(con, o["kind"], o["ref"])
        if o["kind"] == "old" and c_ and c_.get("marg_line"):
            bd, cd = D.decide(con, "darpan", {"kind": o["kind"], "ref": o["ref"], "act": "add"})
            if cd == 200:
                madd = (c_["sn"], c_["item"])
            break
    q = D.questions(con)
    for _round in range(6):                                      # a medicine answered may uncover its twin (one per dealer + medicine)
        for o in q["old"]:
            D.decide(con, "darpan", {"kind": o["kind"], "ref": o["ref"], "act": "later"})
        for r_ in q["raised"]:
            D.decide(con, "darpan", {"qid": r_["id"], "act": "keep"})
        q = D.questions(con)
        if not q["old"] and not q["raised"]:
            break
    con.execute("UPDATE order_d1053_billq SET status='kept', done_by='darpan', done_at=? WHERE status='open'", (dt.datetime.now().isoformat(),))
    con.commit()
    n1 = R.pending(con)[0] if R else -1
    rd = (DK._s485_payload(con, ("staff", "darpan")).get("road") or {})
    ck("W5 every decision answered: none open, the OK opens", n1 == 0 and rd.get("can_ok") is True, (n0, n1, rd.get("can_ok")))
    sh = OT.sheet_html(con, "darpan", "")
    ck("W6 the printed sheet names the OK", "OK karo" in sh and "सिस्टम सूची पक्की करो" not in sh, "")
    if madd is None:                                             # no such line in the copy: put one of Marg's own lines back, as that add does
        ns_ = OS.newest_sheet(con)
        r_ = con.execute("SELECT id FROM order_sheet_line WHERE last_sheet=? AND state IN ('ordered','in_line') ORDER BY id LIMIT 1",
                         (ns_["id"],)).fetchone() if ns_ else None
        if r_:
            con.execute("UPDATE order_sheet_line SET state='to_order', reorder_day=?, marg_date=NULL, marg_bill=NULL, marg_seen_at=NULL WHERE id=?",
                        (dsys, r_[0]))
            con.commit()
    pre_left = [(l["supplier_norm"], l["item"]) for l in OS.open_order(con)["groups"]["to_order"]]
    os.environ["ORDER_CLOCK"] = "09:00"
    body, code = OT.act(con, "darpan", "darpan", {"do": "final"})
    os.environ["ORDER_CLOCK"] = "10:00"
    ck("W7 before the list opens (09:30) Darpan's OK is refused", code == 409 and body.get("error") == "not_open", (code, body.get("error")))
    # pushes before the OK: 09:35 ready (doctor + Darpan, each to his own page); 13:05 not OK'd (both)
    OT.tick(con, dt.datetime.combine(dt.date.fromisoformat(dsys), dt.time(9, 35)))
    OT.tick(con, dt.datetime.combine(dt.date.fromisoformat(dsys), dt.time(13, 5)))
    pu = [json.loads(x) for x in open(stub, encoding="utf-8")] if os.path.exists(stub) else []
    want = {("manoj", "s1005_ready", "/finance/porders#today"), ("darpan", "s1027_ready", "/finance/darpan/kal#order"),
            ("manoj", "s1005_remind", "/finance/porders#today"), ("darpan", "s1027_remind", "/finance/darpan/kal#order")}
    got = {(x["user"], x["payload"]["tag"], x["payload"]["url"]) for x in pu}
    ck("W8 before the OK: ready + not-OK'd pushes to the doctor and Darpan, each to his own page", got == want, sorted(got))
    open(stub, "w").close()
    body, code = OT.act(con, "darpan", "darpan", {"do": "final"})
    ck("W9 Darpan's OK karo sends the list (200)", code == 200 and body.get("ok") is True, (code, body.get("error"), body.get("message")))
    rr = R.road_row(con, dsys) if R else None
    oks = sorted(r[0] for r in con.execute("SELECT id FROM order_proposal WHERE day=? AND status='darpan_ok'", (dsys,)))
    ck("W10 the day's road is darpan, the source follows, the OK'd rows are the list's rows", bool(rr) and rr["road"] == "darpan"
       and OS.source(con) == "darpan" and R.mode(con) == "ok" and oks == sorted(open_ids), (rr and rr["road"], OS.source(con), len(oks), len(open_ids)))
    cards = OS.entries(con)
    card_lines = sorted((c["sn"], l["item"], int(l["qty"])) for c in cards for l in c["lines"] if l["src"] == "proposal")
    ck("W11 reception's cards are exactly the list Darpan OK'd", card_lines == pre_lines and len(pre_lines) > 0, (len(card_lines), len(pre_lines)))
    on_cards = {(c["sn"], l["item"]) for c in cards for l in c["lines"]}
    ck("W26 nothing of the Marg road is lost at the OK: every sheet line still to order rides on reception's cards (the old line Darpan added too)",
       len(pre_left) > 0 and all(x in on_cards for x in pre_left) and (madd is None or madd in on_cards), (len(pre_left), madd is not None))
    fr = D.final_row(con)
    ck("W12 the lock opens with the OK: the day's final, the day's key, live", D.locked(con) is False and bool(fr) and D.sheet_now(con)[0] == "day:" + dsys
       and D.live(con) is True and "OK kiya" in D.banner_html(con, False), (D.locked(con), D.sheet_now(con)[0]))
    ck("W13 no decision comes back after the OK (the answers moved to the day)", R.pending(con)[0] == 0, R.pending(con)[0])
    po = OT.payload(con, "owner", "manoj")
    f = po.get("final") or {}
    ck("W14 his page: the final is the OK (darpan), the same count, undo offered", po.get("list_exists") and f.get("source") == "darpan"
       and int(f.get("n_lines") or 0) == len(pre_lines) and (po.get("road") or {}).get("mode") == "ok" and (po.get("road") or {}).get("can_undo") is True,
       (f.get("source"), f.get("n_lines"), len(pre_lines)))
    sn0, it0 = pre_lines[0][0], pre_lines[0][1]
    b2, c2 = OT.act(con, "owner", "manoj", {"do": "qty", "supplier_norm": sn0, "item": it0, "dir": 1})
    b3, c3 = OT.act(con, "darpan", "darpan", {"do": "final"})
    ck("W15 after the OK no edit is taken; a second OK changes nothing", c2 == 409 and c3 in (200, 409)
       and con.execute("SELECT COUNT(*) FROM order_sysfinal WHERE day=?", (dsys,)).fetchone()[0] == 1, (c2, b2.get("error"), c3, b3.get("error")))
    tb = DK._s485_payload(con, ("staff", "darpan"))
    ck("W16 Darpan's tab after the OK: the green line's figures", (tb.get("road") or {}).get("mode") == "ok"
       and int(((tb.get("road") or {}).get("ok") or {}).get("n_lines") or 0) == len(pre_lines), (tb.get("road") or {}).get("ok"))
    OT.tick(con, dt.datetime.combine(dt.date.fromisoformat(dsys), dt.time(13, 10)))
    pu = [json.loads(x) for x in open(stub, encoding="utf-8")] if os.path.exists(stub) else []
    users = {x["user"] for x in pu if x["payload"]["tag"] == "porders"}
    fin_ = [x for x in pu if x["payload"]["tag"] == "s1005_final"]
    rec_want = {u for u in [x.strip().lower() for x in str(OR._setting(con, "order.notice_to") or "").split(",") if x.strip()]
                if OT.who_kind(con, u) not in ("owner", "darpan")}
    ck("W17 after the OK: the doctor told (OK'd by Darpan), reception told its list came, Darpan not pushed again",
       len(fin_) == 1 and fin_[0]["user"] == "manoj" and "sent to reception" in fin_[0]["payload"]["body"] and users == rec_want and bool(rec_want)
       and not any(x["user"] == "darpan" for x in pu), (len(fin_), sorted(users)))
    b4, c4 = OT.act(con, "darpan", "darpan", {"do": "undo"})
    b5, c5 = OT.act(con, "owner", "manoj", {"do": "undo"})
    back = sorted(r[0] for r in con.execute("SELECT id FROM order_proposal WHERE day=? AND status='open'", (dsys,)))
    ck("W18 the undo: Darpan refused; the doctor's puts the road, the rows and the lock back", c4 == 403 and c5 == 200 and back == sorted(open_ids)
       and OS.source(con) == "marg_sheet" and R.mode(con) == "system" and D.locked(con) is True
       and not con.execute("SELECT 1 FROM order_sysfinal WHERE day=?", (dsys,)).fetchone()
       and not con.execute("SELECT 1 FROM order_d1053_final WHERE sheet_key=?", ("day:" + dsys,)).fetchone(), (c4, c5, len(back), OS.source(con)))
    b6, c6 = OT.act(con, "owner", "manoj", {"do": "final"})
    snx = sorted({x[0] for x in pre_lines})[0]
    con.execute("INSERT INTO purchase_order (created_at, created_by, vendor, status, supplier_norm, order_src, order_via) VALUES (?,?,?,?,?,?,?)",
                ((dt.datetime.now() + dt.timedelta(seconds=2)).replace(microsecond=0).isoformat(), "walk", "WALK", "draft",
                 snx, "s454", "whatsapp"))
    con.commit()
    b7, c7 = OT.act(con, "owner", "manoj", {"do": "undo"})
    ck("W19 the doctor's OK works too; once reception has ordered, the OK cannot be taken back", c6 == 200 and c7 == 409 and b7.get("error") == "ordered"
       and OS.source(con) == "darpan", (c6, c7, b7.get("error")))
    ns = OS.newest_sheet(con)
    if ns:
        con.execute("INSERT INTO order_sheet (md5, name, source, stamp, taken_at, newest_date, n_lines) VALUES (?,?,?,?,?,?,?)",
                    ("walk-md5-s1027", "walk", "push", "99999999-999999", (dt.datetime.now() + dt.timedelta(minutes=1)).replace(microsecond=0).isoformat(), dsys, 0))
        con.commit()
    st = R.tab_state(con, "owner") or {}
    ck("W20 a Marg sheet after the OK: the road stays, his page names it", bool(ns) and st.get("mode") == "ok" and bool(st.get("sheet_after"))
       and OS.source(con) == "darpan", (st.get("mode"), st.get("sheet_after")))
    con.execute("INSERT INTO setting (key, value) VALUES ('sysorder.ortho_card','0') ON CONFLICT(key) DO UPDATE SET value='0'")
    con.commit()
    o0 = DK._ortho_short_safe(con)
    con.execute("UPDATE setting SET value='1' WHERE key='sysorder.ortho_card'")
    con.commit()
    o1 = DK._ortho_short_safe(con)
    ck("W21 Darpan's Orthotic card: gone at 0, as before at 1; his page patched", o0.get("off") == "S1027" and o1.get("off") is None
       and getattr(OT, "S1027_OWNER_PATCHED", False) is True and "OK — send to reception" in OT.OWNER_HTML, (o0.get("off"), o1.get("off")))
    nyl = OR.needs_you_lines(con)
    raw = OR._s1027_needs_you_before(con) if hasattr(OR, "_s1027_needs_you_before") else None
    ck("W24 his Hub on the road day: no 'Order not sent' line for the Marg road's merged lists", raw is not None
       and not any(str(x.get("text") or "").startswith("Order not sent:") for x in nyl), (len(raw or []), len(nyl)))
    src_rules = open(os.path.join(fin, "order_rules.py"), encoding="utf-8").read()
    g, pb = src_rules.rfind('if __name__ == "__main__":'), src_rules.find("_plan_before_s1024 = plan")
    ck("W25 the cron's run of order_rules sees every block (the main guard last, after S1024's plan)", g > 0 and (pb < 0 or g > pb)
       and src_rules.count('if __name__ == "__main__":') == 1, (g, pb))
    con.close()
    # W22 / W23: FROM and TO side by side, each in its own process on its own fresh copy
    if dsheet:
        a, ea = child(old, dbsrc, dsheet, "10:00", tmp, "sf")
        b, eb = child(fin, dbsrc, dsheet, "10:00", tmp, "st")
        same = a is not None and b is not None and a == b and not any(str(v).startswith("ERROR") for v in a.values())
        diff = sorted(k for k in (a or {}) if (b or {}).get(k) != a.get(k)) if a and b else (ea or eb)
        ck("W22 a day with a Marg sheet: every screen and door answers byte for byte as before (%d readers)" % len(a or {}), same, diff)
    else:
        ck("W22 a day with a Marg sheet (none in the copy)", False, "no sheet")
    a, ea = child(old, dbsrc, dsys, "10:00", tmp, "nf", prep=True)
    b, eb = child(fin, dbsrc, dsys, "10:00", tmp, "nt", prep=True)
    ok_ = a is not None and b is not None and a.get("entries") == b.get("entries") and a.get("source") == b.get("source") == "marg_sheet" \
        and a.get("questions") == b.get("questions") and a.get("sheet_now") == b.get("sheet_now")
    ck("W23 the system day before the OK: reception's cards, the source, the decisions and their key exactly as before", ok_,
       (ea or eb) or [k for k in ("entries", "source", "questions", "sheet_now") if (a or {}).get(k) != (b or {}).get(k)])
    shutil.rmtree(tmp, ignore_errors=True)
    print("WALK %d/%d" % (sum(RES), len(RES)))


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "dump":
        dump(*sys.argv[2:7])
        sys.exit(0)
    if len(sys.argv) != 4:
        print("usage: walk_s1027.py <finance dir under test> <FROM finance dir> <db copy>")
        sys.exit(2)
    walk(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3]))
