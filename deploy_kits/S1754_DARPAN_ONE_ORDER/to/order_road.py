#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  order_road.py  ·  v1.0  ·  kit S1027_ORDER_CROSSCHECK  ·  Sanjeevni session 583  ·  01-Dec-2026
#  K-B1 of S581_KB_BUILD_PLAN (D1193, D1194; the owner's mock-up v7 https://claude.ai/artifact/UN4zBVsWb9SajUHLL2isHm, "ok" 06:16 IST).
#
#  THE DAY'S ROAD -- DARPAN WORKS ON THE SYSTEM'S ORDER AND HIS OK SENDS IT.
#    order.source stays the ONE global setting (marg_sheet). This module keeps one row per day in order_day_road(day, road, by, at, note):
#    road = 'darpan' once Darpan (or the doctor) taps "OK karo" on the system's list of a day with NO Marg sheet of that day. From that
#    moment order_sheet.source(con) answers 'darpan' for that day (its own appended S1027 block reads this table) -- reception's cards are
#    the list Darpan OK'd (the S485 'darpan_ok' road, S454's cards, unchanged), and order_d1053 keys the day's decisions to 'day:<today>'.
#  THE MODES (mode(con)):
#    None     -- switched off, the global source is not marg_sheet, a Marg sheet of today is in (that day runs EXACTLY as before), or
#                there is no system list today.
#    'system' -- an order day with the system's list and no Marg sheet of today: Darpan works the list; "Pehle ye faisle" (D1053's
#                old-line questions, reception's raises, the open wrong bills) must be answered first; nothing goes until his OK
#                (reception's WhatsApp-all waits -- order_d1053's S1027 lock; Call stays open, as D1053).
#    'ok'     -- his OK is in: the list went to reception (status darpan_ok), the WhatsApp lock opens.
#  THE OK (ok()): every gate first (on · not frozen · the rules approved · no Marg sheet of today · no final yet · every decision answered ·
#    at least one medicine), then ONE transaction: the shadow final's snapshot (order_sysfinal, source 'darpan') · the day's open
#    proposals (the rows the list shows: fixed / interim, the dealer not paused) -> 'darpan_ok' (S485's own pakka, one order_darpan_edit
#    row per dealer) · order_day_road = darpan · the 'later' answers of the key in force copied to 'day:<today>' · order_d1053_final
#    'day:<today>' · order_sysorder_act 'ok'. The pushes (Darpan, the doctor, reception) are order_today's cron tick (F-767: the web
#    process cannot push).
#  THE UNDO (undo(), the doctor only, from his page): only while nothing has been ordered from the OK'd list; the rows back to open, the
#    road 'undone', the day's final and snapshot removed (kept in order_sysorder_act).
#  Switch: setting sysorder.road_on (1). 0 = mode None everywhere: every screen and door exactly as before this kit.
#  Darpan's "Orthotic kam hai" card (S605) leaves his page on a road day (mode system / ok) by setting sysorder.ortho_card = 0 (F-1875;
#  1 shows it again); a Marg-sheet day keeps it (braces reach that day's order only through it until K-B2).
#  No phone number, no patient detail is read or printed here.
# =============================================================================
import datetime as dt
import json
import sqlite3
import sys

KIT = "S1027_ORDER_CROSSCHECK"
VERSION = "1.1"

DDL = ("CREATE TABLE IF NOT EXISTS order_day_road (day TEXT PRIMARY KEY, road TEXT NOT NULL, by TEXT, at TEXT NOT NULL, note TEXT)",)
DEFAULTS = (
    ("sysorder.road_on", "1", "S1027: on a day with no Marg sheet of that day, Darpan's OK on the system's list sends it to reception (1); "
                              "0 = the system's list is only compared (as before S1027)"),
    ("sysorder.ortho_card", "0", "S1027 (F-1875): Darpan's 'Orthotic kam hai' card on Kal ka hisaab -- 1 shows it; 0 = gone (braces come in "
                                 "the system's order, S1024)"),
)


def log(where, e):
    print("S1027 %s failed: %r" % (where, e), file=sys.stderr)


def _OS():
    import order_sheet                                         # noqa: PLC0415 -- beside this file
    return order_sheet


def _OR():
    import order_rules                                         # noqa: PLC0415
    return order_rules


def _OT():
    import order_today                                         # noqa: PLC0415
    return order_today


def _D():
    import order_d1053                                         # noqa: PLC0415
    return order_d1053


def _one():
    import order_one                                           # noqa: PLC0415 -- S1754: the questions, the moved lines, "no order today"
    return order_one


def now_iso():
    return dt.datetime.now().replace(microsecond=0).isoformat()


def _hm(iso):
    s = str(iso or "")
    return s[11:16] if len(s) >= 16 else ""


def _js(s, d=None):
    try:
        v = json.loads(s) if isinstance(s, str) else s
    except (TypeError, ValueError):
        return d
    return v if v is not None else d


def _has(con, t):
    return bool(con.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table','view') AND name=?", (t,)).fetchone())


def setting(con, key):
    d = dict((k, v) for k, v, _n in DEFAULTS).get(key, "")
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    except sqlite3.Error:
        r = None
    return str(r[0]).strip() if r and r[0] not in (None, "") else d


def ensure(con):
    """The table and the two settings (written, and committed, only when missing)."""
    for d in DDL:
        con.execute(d)
    con.execute("CREATE TABLE IF NOT EXISTS setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
    have = {r[0] for r in con.execute("SELECT key FROM setting WHERE key IN (%s)" % ",".join("?" * len(DEFAULTS)), [k for k, _v, _n in DEFAULTS])}
    if any(k not in have for k, _v, _n in DEFAULTS):
        for k, v, n in DEFAULTS:
            con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, n))
        con.commit()


def today():
    return _OS().today()


def road_on(con):
    return setting(con, "sysorder.road_on") == "1"


def ortho_card_off(con):
    return setting(con, "sysorder.ortho_card") == "0"


def _global_source(con):
    """order.source as the setting says (never the day's road)."""
    v = _OS().setting(con, "order.source")
    return v if v in ("marg_sheet", "system", "darpan") else "marg_sheet"


def road_row(con, day=None):
    day = (day or today()).isoformat() if not isinstance(day, str) else day
    try:
        r = con.execute("SELECT day, road, by, at, note FROM order_day_road WHERE day=?", (day,)).fetchone()
    except sqlite3.Error:
        return None
    return dict(day=r[0], road=r[1], by=r[2], at=r[3], note=_js(r[4], {}) or {}) if r else None


def road_of(con, day=None):
    r = road_row(con, day)
    return r["road"] if r else None


def sheet_today(con, day=None):
    """The newest Marg sheet when it is dated today, else None."""
    day = (day or today()).isoformat() if not isinstance(day, str) else day
    try:
        ns = _OS().newest_sheet(con)
    except Exception as e:                                     # noqa: BLE001
        log("newest_sheet", e)
        return None
    return ns if ns and str(ns.get("newest_date") or "")[:10] == day else None


def _open_rows(con, day):
    """The rows the system's list shows and the OK sends: today's OPEN fixed / interim proposals of a dealer not paused."""
    OR = _OR()
    out = []
    for r in con.execute("SELECT id, supplier_norm, vendor, kind, lines FROM order_proposal WHERE day=? AND status='open' "
                         "AND kind IN ('fixed','interim') ORDER BY vendor, id", (day,)).fetchall():
        try:
            if int(OR.rule_for(con, r[1]).get("paused") or 0):
                continue
        except Exception:                                      # noqa: BLE001
            pass
        ls = [l for l in (_js(r[4], []) or []) if isinstance(l, dict)]
        out.append(dict(id=r[0], supplier_norm=r[1], vendor=r[2], kind=r[3], n=sum(1 for l in ls if not l.get("held"))))
    return out


def mode(con):
    """None | 'system' | 'ok' -- see the head of this file. Never raises."""
    try:
        if not road_on(con) or _global_source(con) != "marg_sheet":
            return None
        OT = _OT()
        if not OT.on(con) or not _D().on(con):
            return None
        d = today().isoformat()
        if road_of(con, d) == "darpan":
            return "ok"
        if sheet_today(con, d):
            return None
        if OT._final(con, d) or not _OR()._rules_ok(con):       # a shadow final made, or the rules wait: no OK possible -- as before
            return None
        return "system" if any(r["n"] for r in _open_rows(con, d)) or _one().has_lines(con, d) else None   # S1754: moved / added lines alone are a list
    except Exception as e:                                     # noqa: BLE001
        log("mode", e)
        return None


def pending(con):
    """(n, questions) -- Darpan's decisions still open: D1053's old lines + reception's raises + the open wrong-bill lines."""
    D = _D()
    q = D.questions(con)
    try:
        w = len(D._s950_wrong(con) or [])
    except Exception:                                          # noqa: BLE001
        w = 0
    return int(q.get("pending") or 0) + w, q


def _sent_since(con, day, at, sns):
    """Something ordered from the OK'd list: a proposal of today sent, or an s454 order made for one of its dealers since the OK."""
    if con.execute("SELECT 1 FROM order_proposal WHERE day=? AND status='sent' LIMIT 1", (day,)).fetchone():
        return True
    if not sns or not _has(con, "purchase_order"):
        return False
    q = ("SELECT 1 FROM purchase_order WHERE order_src='s454' AND created_at>=? AND supplier_norm IN (%s) "
         "AND status IN ('draft','sent','received') LIMIT 1" % ",".join("?" * len(sns)))
    return bool(con.execute(q, [str(at or "")] + list(sns)).fetchone())


def tab_state(con, viewer="darpan", who=""):
    """What the two screens draw (None when the mode is None): mode · the decisions still open · can the OK be tapped · the OK made
    (time, by, counts) · can the doctor undo it · a Marg sheet that came after the OK."""
    m = mode(con)
    if not m:
        return None
    OT = _OT()
    d = today().isoformat()
    out = dict(kit=KIT, mode=m, pending=0, can_ok=False, ok=None, can_undo=False, sheet_after="")
    try:
        n, _q = pending(con)
        out["pending"] = n
    except Exception as e:                                     # noqa: BLE001 -- unreadable decisions keep the OK shut
        log("pending", e)
        out["pending"] = -1
    if m == "system":
        OR = _OR()
        opened = bool(OR.darpan_list_open(con)) if viewer == "darpan" else True
        out["can_ok"] = bool(out["pending"] == 0 and opened and not OR._frozen(con) and OR._rules_ok(con) and not OT._final(con, d))
        return out
    r = road_row(con, d) or {}
    f = OT._final(con, d)
    out["ok"] = dict(at=_hm(r.get("at")), by_label=OT.who_label(con, r.get("by"), viewer), by_kind=OT.who_kind(con, r.get("by")),
                     n_lines=int((f or {}).get("n_lines") or (r.get("note") or {}).get("n_lines") or 0),
                     n_suppliers=int((f or {}).get("n_suppliers") or (r.get("note") or {}).get("n_suppliers") or 0))
    note = r.get("note") or {}
    try:
        out["can_undo"] = bool(viewer == "owner" and not _sent_since(con, d, r.get("at"), note.get("sns") or []))
    except sqlite3.Error:
        out["can_undo"] = False
    ns = sheet_today(con, d)
    if ns and str(ns.get("taken_at") or "") > str(r.get("at") or ""):
        out["sheet_after"] = _hm(ns.get("taken_at"))
    return out


def _err(code, message, status, **k):
    return dict(ok=False, error=code, message=message, **k), status


def ok(con, who):
    """"OK karo -- order aage bhejo": the day's system list goes to reception. -> (body, http status)."""
    OR, OT, OS, D = _OR(), _OT(), _OS(), _D()
    ensure(con)
    D.ensure(con)
    d = today().isoformat()
    m = mode(con)
    if m == "ok":
        return dict(ok=True, already=True), 200
    if m != "system":
        if sheet_today(con, d):
            return _err("sheet_today", "Today's Marg sheet is in -- the list is made final from it.", 409)
        return _err("nothing", "There is no system list today.", 409)
    if OR._frozen(con):
        return _err("frozen", "Medicine ordering is frozen.", 423)
    if not OR._rules_ok(con):
        return _err("rules_pending", "The ordering rules wait for the doctor.", 403)
    if OT._final(con, d):
        return _err("final", "The list is already final.", 409)
    n, _q = pending(con)
    if n:
        return _err("pending", "%d decision%s first." % (n, "" if n == 1 else "s"), 409, pending=n)
    g = _one().gate(con, who)                                  # S1754: Darpan's OK waits for the human's-call answers; the owner's does not
    if g:
        return g
    if con.in_transaction:
        con.commit()
    pre_key = D.sheet_now(con)[0]                              # the key the decisions were answered under (before the road moves)
    p = OT.payload(con, "owner", who, light=True)
    if not p.get("list_exists") or not int(p.get("n_lines") or 0):
        return _err("nothing", "There is no medicine on today's list.", 409)
    snap = [dict(supplier_norm=b["supplier_norm"], vendor=b["vendor"],
                 lines=[dict(item=l["item"], qty=l["qty"], unit=l["unit"], kind=l["kind"]) for l in b["lines"] if not l["held"] and not l["ro"]])
            for b in p["suppliers"] if b["n"]]
    at = now_iso()
    try:
        cur = con.execute("INSERT OR IGNORE INTO order_sysfinal (day, by, at, source, n_lines, n_suppliers, snapshot) VALUES (?,?,?,?,?,?,?)",
                          (d, who, at, "darpan", p["n_lines"], p["n_suppliers"], json.dumps(snap, ensure_ascii=False)))
        if cur.rowcount != 1:
            con.rollback()
            return _err("final", "The list is already final.", 409)
        ids, per = [], {}
        _one().apply(con, d, who)                              # S1754: the list as he saw it is written into the rows that go
        for r in _open_rows(con, d):
            if not r["n"]:
                continue                                       # nothing of this dealer goes: its row stays open
            if con.execute("UPDATE order_proposal SET status='darpan_ok' WHERE id=? AND status='open'", (r["id"],)).rowcount:
                ids.append(r["id"])
                per[r["supplier_norm"]] = per.get(r["supplier_norm"], 0) + r["n"]
        if not ids:
            con.rollback()
            return _err("nothing", "There is no medicine on today's list.", 409)
        if _has(con, "order_darpan_edit"):
            for sn, k in sorted(per.items()):
                con.execute("INSERT INTO order_darpan_edit (day, supplier_norm, item, action, qty, at, by) VALUES (?,?,?,?,?,?,?)",
                            (d, sn, "", "pakka", k, at, who))
        note = dict(kit=KIT, ids=ids, sns=sorted(per), pre_key=pre_key, n_lines=p["n_lines"], n_suppliers=p["n_suppliers"])
        con.execute("INSERT INTO order_day_road (day, road, by, at, note) VALUES (?,?,?,?,?) ON CONFLICT(day) DO UPDATE SET road=excluded.road, "
                    "by=excluded.by, at=excluded.at, note=excluded.note", (d, "darpan", who, at, json.dumps(note)))
        key = "day:" + d
        if pre_key != key:
            con.execute("INSERT OR IGNORE INTO order_d1053_later (kind, ref, sheet_key, by, at) SELECT kind, ref, ?, by, at FROM order_d1053_later "
                        "WHERE sheet_key=?", (key, pre_key))
        counts = {"road": "darpan"}
        for a, c in con.execute("SELECT answer, COUNT(*) FROM order_d1053_q WHERE sheet_key=? AND answer IS NOT NULL GROUP BY answer", (pre_key,)):
            counts[a] = c
        con.execute("INSERT OR IGNORE INTO order_d1053_final (sheet_key, day, at, by, counts) VALUES (?,?,?,?,?)", (key, d, at, who, json.dumps(counts)))
        con.execute("INSERT INTO order_sysorder_act (day, supplier_norm, action, who, at, note) VALUES (?,?,?,?,?,?)",
                    (d, "", "ok", who, at, "S1027: %d proposal(s) to reception as darpan_ok · %d medicines · %d dealers" % (len(ids), p["n_lines"], p["n_suppliers"])))
        OS.audit(con, who, "s1027_ok", d, dict(ids=ids, n_lines=p["n_lines"], n_suppliers=p["n_suppliers"], pre_key=pre_key, kit=KIT))
        con.commit()
    except sqlite3.Error:
        con.rollback()
        raise
    try:
        D.clear_cache()
    except Exception:                                          # noqa: BLE001
        pass
    return dict(ok=True, road="darpan", n_lines=p["n_lines"], n_suppliers=p["n_suppliers"], at=_hm(at)), 200


def undo(con, who):
    """The doctor takes Darpan's OK back -- only while nothing has been ordered from it. -> (body, http status)."""
    OT, OS, D = _OT(), _OS(), _D()
    ensure(con)
    d = today().isoformat()
    r = road_row(con, d)
    if not r or r["road"] != "darpan":
        return _err("no_ok", "There is no OK today to take back.", 409)
    note = r.get("note") or {}
    if con.in_transaction:
        con.commit()
    at = now_iso()
    try:
        con.execute("BEGIN IMMEDIATE")                         # the check and the change in one write lock: no order slips between
        if _sent_since(con, d, r["at"], note.get("sns") or []):
            con.rollback()
            return _err("ordered", "Reception has already ordered from this list -- it cannot be taken back.", 409)
        ids = [int(x) for x in (note.get("ids") or [])]
        n = 0
        for i in ids:
            n += con.execute("UPDATE order_proposal SET status='open' WHERE id=? AND status='darpan_ok' AND day=?", (i, d)).rowcount
        if _has(con, "order_darpan_edit"):
            con.execute("DELETE FROM order_darpan_edit WHERE day=? AND action='pakka' AND at=? AND by=?", (d, r["at"], r["by"]))
        _one().unapply(con, d)                                 # S1754: the questions' lines stand in their rows again
        f = OT._final(con, d)
        con.execute("DELETE FROM order_d1053_final WHERE sheet_key=?", ("day:" + d,))
        con.execute("DELETE FROM order_sysfinal WHERE day=? AND source='darpan'", (d,))
        con.execute("DELETE FROM order_sysorder_push WHERE day=? AND (kind LIKE 'final%' OR kind LIKE 'recv%')", (d,))   # a new OK is told again
        note.update(undone_at=at, undone_by=who)
        con.execute("UPDATE order_day_road SET road='undone', by=?, at=?, note=? WHERE day=?", (who, at, json.dumps(note), d))
        con.execute("INSERT INTO order_sysorder_act (day, supplier_norm, action, who, at, note) VALUES (?,?,?,?,?,?)",
                    (d, "", "undo", who, at, json.dumps(dict(kit=KIT, rows_back=n, ok_at=r["at"], ok_by=r["by"],
                                                              snapshot=(f or {}).get("snapshot")), ensure_ascii=False)))
        OS.audit(con, who, "s1027_undo", d, dict(rows_back=n, ok_at=r["at"], kit=KIT))
        con.commit()
    except sqlite3.Error:
        con.rollback()
        raise
    try:
        D.clear_cache()
    except Exception:                                          # noqa: BLE001
        pass
    return dict(ok=True, undone=n), 200


# ---- S1033_ORDER_SHEET_CHECK (01-Dec-2026, Sanjeevni session 585; K-B2, D1197) ----------------------------------------------------------------
#  A day whose system list is CLOSED (order_sheetcheck: the owner's "Close today's system list", or Darpan's final of his Marg sheet) has no
#  road: no OK, no red line, no push. Any fault: the mode as before.
_s1033_mode_before = mode


def mode(con):                                                 # noqa: F811 -- S1033
    m = _s1033_mode_before(con)
    if m != "system":
        return m
    try:
        import order_sheetcheck as _SC                         # noqa: PLC0415
        if _SC.is_closed(con):
            return None
    except Exception as e:                                     # noqa: BLE001
        log("S1033 closed", e)
    return m
# ---- S1033 end ----------------------------------------------------------------------------------------------------------------------------


# ---- S1083_BILL_FLAG_NO_GATE (02-Dec-2026, Sanjeevni session 602; the owner 15:02 IST) ---------------------------------------------
#  "There is no place to OK it on his mobile ... medicines which arrive without any generated order -- it happens sometimes, so it cannot
#  be labelled galat. It has to be flagged but not as galat." Darpan's OK waited for the open bill lines (S950: came without an order / a
#  quantity differs) as decisions. They stay flagged -- on his tab, the owner's page and the bill page, Keep / Send back as before -- but
#  they no longer gate the OK: only D1053's old lines and reception's raises do. Switch: setting order.bill_lines_gate_ok (1 = as before).
KIT_S1083 = "S1083_BILL_FLAG_NO_GATE"
_s1083_pending_before = pending


def pending(con):                                                # noqa: F811 -- S1083
    """(n, questions) -- Darpan's decisions that gate his OK: D1053's old lines + reception's raises (S1083: the open bill lines are
    flagged, never a gate)."""
    try:
        r = con.execute("SELECT value FROM setting WHERE key='order.bill_lines_gate_ok'").fetchone()
        if r and str(r[0]).strip() == "1":
            return _s1083_pending_before(con)
        q = _D().questions(con)
        return int(q.get("pending") or 0), q
    except Exception as e:                                       # noqa: BLE001 -- the old count
        log("S1083 pending", e)
        return _s1083_pending_before(con)
# ---- S1083 end ------------------------------------------------------------------------------------------------------------------------
