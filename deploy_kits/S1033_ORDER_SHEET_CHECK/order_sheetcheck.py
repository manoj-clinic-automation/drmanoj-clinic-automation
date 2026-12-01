#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  order_sheetcheck.py  ·  v1.3  ·  kit S1033_ORDER_SHEET_CHECK  ·  Sanjeevni session 585  ·  01-Dec-2026
#  K-B2 of S581_KB_BUILD_PLAN (§3 items 4 and 6; D1193, D1197; the owner's mock-up v7 https://claude.ai/artifact/UN4zBVsWb9SajUHLL2isHm,
#  "ok" 06:16 IST; his rulings 30-Nov 20:21-22:12 and 01-Dec 05:58-06:13).
#
#  DARPAN'S MARG SHEET, CHECKED AGAINST THE RECORD -- AND THE EXTRA ORDER AFTER AN OK -- AND THE OWNER'S PC TABLE.
#  The day's two roads stay as S1027 left them (order_road.py): no Marg sheet of today -> Darpan works the system's list and his OK sends it;
#  a Marg sheet of today -> the Marg-sheet road (D1053: reception orders the sheet's cards, WhatsApp-all waits for Darpan's final). This
#  module adds, on the Marg-sheet road and after any OK:
#   (a) THE CHECK of a FIRST sheet of the day (taken before the day's first OK), on Darpan's tab before his final (screen B):
#       * a line of his the stock of record says is well covered (expected stock / the engine's own rate > s1033.cover_days, or stock and
#         no sale in the rate window) -- "Stock 3:0 (~60 din ka), check karo": Theek hai (an answer, logged, never a count) · Gina (his
#         shelf count through the count door, stock_watch.darpan_point -- the record follows) · Hatao (the line leaves the order: the S454
#         edit store's removal, as reception's "Abhi nahi chahiye");
#       * a dealer not due today (only a dealer with its own order_supplier_rule row; never the braces dealer; a line whose stock would not
#         last to the dealer's next day + lead is never asked -- it goes today): "<Weekday> ko" holds the dealer's lines off today's cards
#         until that day (they come back by themselves while Marg still holds them pending) · "Aaj hi bhejo" (logged; goes today);
#       * THE SYSTEM'S EXTRAS: today's needed system lines (open fixed / interim proposals, not held, not optional, dealer not paused) NOT on
#         his sheet, nothing ticked. A ticked line joins the day's order AT HIS FINAL through S778's add-in door (an order_s778_again row,
#         kind 's1033'); a tick after the final joins at once. An unticked line is recorded at the final (the learning record).
#       Unanswered checks never hold his final: his sheet goes as he made it (his quantity, his dealer).
#       At his final the day's system list CLOSES itself (order_s1033_closed; the proposals' rows are not touched).
#   (b) THE EXTRA ORDER: a Marg sheet of today taken AFTER the day's first OK (Darpan's OK on the system list, or the final of a first
#       sheet). Its lines wait (off reception's cards) until Darpan's "OK -- ye N dawa bhi bhejo" (screen C); a line whose medicine was
#       already ordered today, or is on today's order, never goes twice -- it is marked ordered with that order (e).
#   (c) THE OWNER'S PC: the came-by table, the match bar (Darpan's sheet against the system's list, day by day; month-edge days marked and
#       not scored; braces not scored), the held items (S778's "Out of stock" holds) with Release -- an asked hold opens by itself after
#       s1033.hold_days -- and "Close today's system list" (a day nobody uses it; "Open it again" while nothing went from it).
#   (e) S1027's carry: on the system-list road a Marg-sheet line left off because the medicine rides another card is marked ordered with
#       that card's order when it is made (it never comes back as a card of its own).
#  Switch: setting s1033.on (1). 0 = every screen and door exactly as before this kit.
#  Tables (its own): order_s1033_sheet · order_s1033_judge · order_s1033_answer (never updated, never deleted) · order_s1033_extra ·
#  order_s1033_defer · order_s1033_xok · order_s1033_closed.
#  No phone number, no patient detail is read or printed here.
# =============================================================================
import datetime as dt
import json
import re
import sqlite3
import sys

KIT = "S1033_ORDER_SHEET_CHECK"
VERSION = "1.3"

DDL = (
    "CREATE TABLE IF NOT EXISTS order_s1033_sheet (sheet_id INTEGER PRIMARY KEY, day TEXT NOT NULL, role TEXT NOT NULL, judged_at TEXT NOT NULL,"
    " n_lines INTEGER, n_cover INTEGER, n_due INTEGER, n_extra INTEGER, note TEXT)",
    "CREATE TABLE IF NOT EXISTS order_s1033_judge (sheet_id INTEGER NOT NULL, line_id INTEGER NOT NULL, item TEXT NOT NULL, supplier_norm TEXT,"
    " vendor TEXT, qty_text TEXT, expected REAL, pack INTEGER, per_day REAL, cover_days REAL, flag_cover INTEGER NOT NULL DEFAULT 0,"
    " cover_text TEXT, due_next TEXT, days_left REAL, flag_due INTEGER NOT NULL DEFAULT 0, in_system TEXT, PRIMARY KEY (sheet_id, line_id))",
    "CREATE TABLE IF NOT EXISTS order_s1033_answer (id INTEGER PRIMARY KEY, sheet_id INTEGER, line_id INTEGER, item TEXT, supplier_norm TEXT,"
    " kind TEXT NOT NULL, answer TEXT NOT NULL, value TEXT, by TEXT, at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS order_s1033_extra (id INTEGER PRIMARY KEY, day TEXT NOT NULL, sheet_id INTEGER NOT NULL, supplier_norm TEXT NOT NULL,"
    " vendor TEXT, item TEXT NOT NULL, qty INTEGER NOT NULL, unit TEXT, pack_size INTEGER, packing TEXT, rate_p INTEGER, proposal_id INTEGER,"
    " per_day REAL, on_hand REAL, ticked INTEGER NOT NULL DEFAULT 0, tick_by TEXT, tick_at TEXT, again_id INTEGER, UNIQUE (sheet_id, item))",
    "CREATE TABLE IF NOT EXISTS order_s1033_defer (line_id INTEGER PRIMARY KEY, sheet_id INTEGER, item TEXT, supplier_norm TEXT, until_day TEXT NOT NULL,"
    " by TEXT, at TEXT NOT NULL, lifted_at TEXT, lifted_by TEXT)",
    "CREATE TABLE IF NOT EXISTS order_s1033_xok (sheet_id INTEGER PRIMARY KEY, day TEXT NOT NULL, at TEXT NOT NULL, by TEXT, n_lines INTEGER, n_dup INTEGER)",
    "CREATE TABLE IF NOT EXISTS order_s1033_closed (day TEXT PRIMARY KEY, by TEXT, at TEXT NOT NULL, why TEXT)",
)
DEFAULTS = (
    ("s1033.on", "1", "S1033: Darpan's Marg sheet checked against the record, the extra order after an OK, the owner's came-by table (1); "
                      "0 = every screen and door as before"),
    ("s1033.cover_days", "45", "S1033: a Marg-sheet line whose stock on the record lasts more than this many days is shown to Darpan to check"),
    ("s1033.hold_days", "30", "S1033: an 'Out of stock' hold still waiting for the doctor opens by itself after this many days"),
    ("s1033.match_days", "14", "S1033: the match bar on the owner's page shows this many sheet days"),
)
REMOVE_REASON = "not_now"                                      # the S454 / S619 word for "Abhi nahi chahiye"
WD = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def log(where, e):
    print("S1033 %s failed: %r" % (where, e), file=sys.stderr)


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


def _R():
    import order_road                                          # noqa: PLC0415
    return order_road


def _S7():
    import order_s778                                          # noqa: PLC0415
    return order_s778


def now_iso():
    return _OS().now_iso()


def today():
    return _OS().today()


def _hm(iso):
    s = str(iso or "")
    return s[11:16] if len(s) >= 16 else ""


def _ddmm(iso):
    s = str(iso or "")
    return "%s-%s" % (s[8:10], s[5:7]) if len(s) >= 10 else ""


def _js(s, d=None):
    try:
        v = json.loads(s) if isinstance(s, str) else s
    except (TypeError, ValueError):
        return d
    return v if v is not None else d


def _has(con, t):
    return bool(con.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table','view') AND name=?", (t,)).fetchone())


def norm(s):
    return _OS()._pa().norm(s)


def setting(con, key):
    d = dict((k, v) for k, v, _n in DEFAULTS).get(key, "")
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    except sqlite3.Error:
        r = None
    return str(r[0]).strip() if r and r[0] not in (None, "") else d


def _int(con, key):
    try:
        return int(float(setting(con, key)))
    except (TypeError, ValueError):
        return int(float(dict((k, v) for k, v, _n in DEFAULTS)[key]))


def ensure(con):
    for d in DDL:
        con.execute(d)
    con.execute("CREATE TABLE IF NOT EXISTS setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
    have = {r[0] for r in con.execute("SELECT key FROM setting WHERE key IN (%s)" % ",".join("?" * len(DEFAULTS)), [k for k, _v, _n in DEFAULTS])}
    if any(k not in have for k, _v, _n in DEFAULTS):
        for k, v, n in DEFAULTS:
            con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, n))
        con.commit()


def on(con):
    """Switched on, the global source is Marg's sheet, the flow (D1053) on, the system order on."""
    try:
        if setting(con, "s1033.on") != "1":
            return False
        R = _R()
        if not R.road_on(con) or R._global_source(con) != "marg_sheet":
            return False
        return bool(_D().on(con) and _OT().on(con))
    except Exception as e:                                     # noqa: BLE001
        log("on", e)
        return False


# ------------------------------------------------------------------ the day: its sheets, its first OK, the closed list
def sheets_of(con, day):
    """The Marg sheets whose own date is `day`, oldest taken first."""
    return [dict(r) for r in con.execute("SELECT * FROM order_sheet WHERE substr(newest_date,1,10)=? ORDER BY taken_at, id", (day,))]


def sheets_today_any(con):
    """A Marg sheet whose own date is today is in."""
    return bool(con.execute("SELECT 1 FROM order_sheet WHERE substr(newest_date,1,10)=? LIMIT 1", (today().isoformat(),)).fetchone())


def first_ok_at(con, day, sheets=None):
    """The day's first OK: Darpan's OK on the system list (order_day_road), or the earliest D1053 final of a sheet of that day."""
    ts = []
    try:
        r = _R().road_row(con, day)
        if r and r.get("road") == "darpan":
            ts.append(str(r["at"]))
    except Exception:                                          # noqa: BLE001
        pass
    sheets = sheets_of(con, day) if sheets is None else sheets
    keys = ["sheet:%d" % int(s["id"]) for s in sheets]
    if keys and _has(con, "order_d1053_final"):
        r = con.execute("SELECT MIN(at) FROM order_d1053_final WHERE sheet_key IN (%s)" % ",".join("?" * len(keys)), keys).fetchone()
        if r and r[0]:
            ts.append(str(r[0]))
    return min(ts) if ts else ""


def role_of(con, sheet, day=None):
    """'first' (taken before the day's first OK, or no OK yet) | 'extra' (taken after it) | '' (not a sheet of today)."""
    day = day or today().isoformat()
    if not sheet or str(sheet.get("newest_date") or "")[:10] != day:
        return ""
    ok = first_ok_at(con, day)
    return "extra" if ok and str(sheet.get("taken_at") or "") > ok else "first"


def closed_row(con, day=None):
    day = day or today().isoformat()
    try:
        r = con.execute("SELECT day, by, at, why FROM order_s1033_closed WHERE day=?", (day,)).fetchone()
    except sqlite3.Error:
        return None
    return dict(day=r[0], by=r[1], at=r[2], why=r[3]) if r else None


def is_closed(con, day=None):
    try:
        return setting(con, "s1033.on") == "1" and closed_row(con, day) is not None
    except Exception:                                          # noqa: BLE001
        return False


def _close(con, day, who, why):
    con.execute("INSERT OR IGNORE INTO order_s1033_closed (day, by, at, why) VALUES (?,?,?,?)", (day, who, now_iso(), why))


# ------------------------------------------------------------------ the record and the rate
def _record(con):
    """{norm(name or printed form): row} of the stock of record, read as it stands (never rebuilt here)."""
    out = {}
    if not _has(con, "stock_of_record"):
        return out
    cols = [d[1] for d in con.execute("PRAGMA table_info(stock_of_record)")]
    for r in con.execute("SELECT * FROM stock_of_record"):
        d = dict(zip(cols, r))
        out.setdefault(norm(d["item"]), d)
        for f in (_js(d.get("forms_json"), []) or []):
            out.setdefault(norm(f), d)
    return out


def _expected(rec):
    """The record's expected stock: Marg's figure (its late bills and moves) + what waits for Marg (the item ledger's head figure)."""
    if not rec or rec.get("marg_units") is None:
        return None
    return float(rec.get("marg_units") or 0) + float(rec.get("waiting_units") or 0)


def _pace(con, items, day):
    """{norm(item): rate dict} by the engine's own rate (order_rules._s470_pace on the spine, family-aware). {} when the spine is out."""
    if not items:
        return {}
    OR = _OR()
    pa = OR._pa()
    sw = sp = None
    try:
        sw = OR._s593_sw().Spine()
        sp = OR._s470_spine()
        fam = {}
        for item, _pk, _sz in OR._s470_master(con, pa):
            fam.setdefault(sw.key(item), []).append(item)
        snap = {}
        for it in items:
            k = sw.key(it)
            snap[pa.norm(it)] = dict(item=it, _s470=dict(key=k, family=max(1, len(fam.get(k) or [1]))))
        return OR._s470_pace(sp, snap, day, OR._s470_days(con, "order.pace_days"), OR._s644_opts(con))
    finally:
        for h in (sp, sw):
            try:
                if h is not None:
                    h.con.close()
            except Exception:                                  # noqa: BLE001
                pass


def _st(units, pack):
    try:
        import stock_record                                    # noqa: PLC0415 -- the one strips:tabs writer
        return stock_record.st(units, pack)
    except Exception:                                          # noqa: BLE001
        return str(int(round(float(units or 0))))


# ------------------------------------------------------------------ (a) the judgment of a sheet -- once, kept
def _sheet_lines(con, sid):
    """The lines a sheet BROUGHT (first_sheet = it) -- never the older sheets' pending lines it reprints (the loader moves their last_sheet,
    S1033 cold review 1)."""
    return [dict(r) for r in con.execute("SELECT * FROM order_sheet_line WHERE first_sheet=? ORDER BY supplier_norm, id", (int(sid),))]


def _first_ids(con, day, upto=None):
    """The ids of today's FIRST sheets (taken before the day's first OK), oldest first; upto: only those taken at or before that sheet."""
    ss = sheets_of(con, day)
    ok = first_ok_at(con, day, ss)
    out = []
    for s in ss:
        if ok and str(s.get("taken_at") or "") > ok:
            continue
        out.append(int(s["id"]))
        if upto is not None and int(s["id"]) == int(upto):
            break
    return out


def _check_lines(con, sid, day):
    """What screen B checks for a first sheet: the lines dated today brought by today's first sheets up to it (a second sheet before his OK
    carries the first one's lines: they are checked once, on the newest)."""
    ids = _first_ids(con, day, sid) or [int(sid)]
    return [dict(r) for r in con.execute("SELECT * FROM order_sheet_line WHERE first_sheet IN (%s) AND substr(line_date,1,10)=? AND state<>'lapsed' "
                                         "ORDER BY supplier_norm, id" % ",".join("?" * len(ids)), ids + [day])]


def _proposal_lines(con, day):
    """Today's needed system lines: open fixed / interim proposals of a dealer not paused, lines not held (an optional line is not here --
    S997 keeps those apart)."""
    OR = _OR()
    out = []
    for r in con.execute("SELECT id, supplier_norm, vendor, kind, lines FROM order_proposal WHERE day=? AND status='open' AND kind IN ('fixed','interim') "
                         "ORDER BY vendor, id", (day,)):
        try:
            if int(OR.rule_for(con, r[1]).get("paused") or 0):
                continue
        except Exception:                                      # noqa: BLE001
            pass
        for l in (_js(r[4], []) or []):
            if isinstance(l, dict) and not l.get("held") and not l.get("optional") and int(l.get("qty") or 0) > 0:
                out.append(dict(l, proposal_id=r[0], supplier_norm=r[1], vendor=r[2]))
    return out


def judge(con, sheet, day=None, pace_fn=None, record=None, force=False):
    """The check of one sheet, written once (order_s1033_sheet / _judge / _extra). Returns the role. pace_fn / record: the past-data proof
    hands in the day's own figures; live they are the engine's rate and the stock of record."""
    ensure(con)
    sid = int(sheet["id"])
    day = day or today().isoformat()
    if not force and con.execute("SELECT 1 FROM order_s1033_sheet WHERE sheet_id=?", (sid,)).fetchone():
        r = con.execute("SELECT role FROM order_s1033_sheet WHERE sheet_id=?", (sid,)).fetchone()
        return r[0]
    role = role_of(con, sheet, day) or "other"
    lines = _check_lines(con, sid, day) if role == "first" else _sheet_lines(con, sid)
    OS, OR = _OS(), _OR()
    d = dt.date.fromisoformat(day)
    ortho = OS._ortho_norm(con)
    n_cover = n_due = n_extra = 0
    rows = []
    if role == "first":
        rec = _record(con) if record is None else record
        try:
            pace = (pace_fn or (lambda its: _pace(con, its, d)))([l["item"] for l in lines])
        except Exception as e:                                 # noqa: BLE001 -- no rate: no cover check, nothing else changes
            log("pace", e)
            pace = {}
        cov_lim = _int(con, "s1033.cover_days")
        sysl = {norm(l["item"]): l for l in _proposal_lines(con, day)}
        rules = {}
        for l in lines:
            sn = l["supplier_norm"]
            k = norm(l["item"])
            rr = rec.get(k) if isinstance(rec, dict) else None
            exp = _expected(rr) if rr is not None and not isinstance(rr, (int, float)) else (float(rr) if isinstance(rr, (int, float)) else None)
            pack = int((rr or {}).get("pack") or l.get("pack_size") or 1) if isinstance(rr, dict) else int(l.get("pack_size") or 1)
            consumable = bool(isinstance(rr, dict) and int(rr.get("consumable") or 0))
            p = pace.get(k) if isinstance(pace, dict) else None
            per_day = float(p["rate_per_day"]) if p else None
            cover = (exp / per_day) if (exp is not None and per_day and per_day > 0) else None
            flag_c, ctext = 0, ""
            if sn != ortho and not consumable and exp is not None and exp >= max(1, pack):
                if cover is not None and cover > cov_lim:
                    flag_c, ctext = 1, "Stock %s (~%d din ka), check karo" % (_st(exp, pack), int(round(cover)))
                elif per_day is not None and per_day <= 0:          # sold before, nothing in the rate window
                    flag_c, ctext = 1, "Stock %s (%d din mein bikri nahi), check karo" % (_st(exp, pack), OR._s470_days(con, "order.pace_days"))
            due_next, flag_d, days_left = "", 0, None
            if sn != ortho:
                r = rules.get(sn)
                if r is None:
                    try:
                        r = OR.rule_for(con, sn)
                    except Exception:                          # noqa: BLE001
                        r = {}
                    rules[sn] = r
                if r and not r.get("_default") and not int(r.get("paused") or 0):
                    try:
                        if not OR.is_order_day(con, r, d):
                            nx = OR.next_order_day(con, r, d)
                            lead = int(r.get("lead_days") or 1) + int(r.get("safety_days") or 2)   # it must last to the delivery, with margin
                            if exp is not None and exp > 0:
                                if per_day and per_day > 0:
                                    days_left = exp / per_day
                                    if days_left >= (nx - d).days + lead:
                                        flag_d = 1
                                elif per_day is not None:
                                    flag_d = 1
                            due_next = nx.isoformat()
                    except Exception as e:                     # noqa: BLE001
                        log("due", e)
            s = sysl.get(k)
            in_sys = ""
            if s:
                in_sys = ("%d:0" % int(s["qty"])) if str(s.get("unit") or "").startswith("strip") else "%d" % int(s["qty"])
            n_cover += flag_c
            n_due += flag_d
            rows.append((sid, int(l["id"]), l["item"], sn, l["supplier"], OS.qty_of(l, False, con=con), exp, pack, per_day, cover, flag_c, ctext,
                         due_next if flag_d else "", days_left, flag_d, in_sys))
        ids = _first_ids(con, day, sid) or [sid]
        have = {norm(r[0]) for r in con.execute("SELECT item FROM order_sheet_line WHERE last_sheet=? OR first_sheet IN (%s)" % ",".join("?" * len(ids)),
                                                 [sid] + ids)} | set(_ordered_today(con, day)) | _open_again(con)   # anything on his sheet, old lines too
        try:
            for e in OS.entries(con):                           # a medicine already on today's cards is not an extra
                for x in e["lines"]:
                    have.add(norm(x["item"]))
        except Exception as e:                                 # noqa: BLE001
            log("cards", e)
        hid = set()
        try:
            hid = set(_S7().hidden(con))
        except Exception:                                      # noqa: BLE001
            pass
        con.execute("DELETE FROM order_s1033_extra WHERE sheet_id=? AND ticked=0 AND again_id IS NULL", (sid,))   # a re-check: the list as it is now
        for l in _proposal_lines(con, day):
            k = norm(l["item"])
            if k in have or k in hid:
                continue
            have.add(k)
            con.execute("INSERT OR IGNORE INTO order_s1033_extra (day, sheet_id, supplier_norm, vendor, item, qty, unit, pack_size, packing, rate_p, "
                        "proposal_id, per_day, on_hand) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (day, sid, l["supplier_norm"], l["vendor"], l["item"], int(l["qty"]), str(l.get("unit") or ""), int(l.get("pack_size") or 1),
                         str(l.get("packing") or ""), int(l.get("rate_p") or 0), l["proposal_id"], l.get("per_day"), l.get("on_hand")))
            n_extra += 1
        con.execute("UPDATE order_s1033_extra SET ticked=1, tick_by=(SELECT x.tick_by FROM order_s1033_extra x WHERE x.day=? AND x.sheet_id<>? AND x.item="
                    "order_s1033_extra.item AND x.ticked=1 LIMIT 1), tick_at=? WHERE sheet_id=? AND ticked=0 AND item IN (SELECT item FROM order_s1033_extra "
                    "WHERE day=? AND sheet_id<>? AND ticked=1)", (day, sid, now_iso(), sid, day, sid))   # his ticks on an earlier sheet of the day stand
    con.executemany("INSERT OR REPLACE INTO order_s1033_judge (sheet_id, line_id, item, supplier_norm, vendor, qty_text, expected, pack, per_day, cover_days, "
                    "flag_cover, cover_text, due_next, days_left, flag_due, in_system) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
    con.execute("INSERT OR REPLACE INTO order_s1033_sheet (sheet_id, day, role, judged_at, n_lines, n_cover, n_due, n_extra, note) VALUES (?,?,?,?,?,?,?,?,?)",
                (sid, day, role, now_iso(), len(lines), n_cover, n_due, n_extra, json.dumps(dict(kit=KIT, rate=bool(rows and any(r[8] is not None for r in rows))))))
    con.commit()
    return role


def judge_today(con):
    """Every sheet of today judged (the cron's tick, and the tab's read when the tick has not come yet)."""
    if not on(con):
        return 0
    ensure(con)
    d = today().isoformat()
    n = 0
    for s in sheets_of(con, d):
        r = con.execute("SELECT role, judged_at FROM order_s1033_sheet WHERE sheet_id=?", (int(s["id"]),)).fetchone()
        live = role_of(con, s, d)
        fin = _final_of(con, s["id"])
        if not r:
            judge(con, s, d)
            n += 1
        elif (r[0] != live and not fin) or (r[0] == "first" and not fin and con.execute(
                "SELECT 1 FROM order_proposal WHERE day=? AND status='open' AND kind IN ('fixed','interim') AND prepared_at>? LIMIT 1", (d, r[1])).fetchone()):
            judge(con, s, d, force=True)                       # the role moved (an OK taken back) or the list was made again: checked again
            n += 1
        if fin and live in ("first", "extra") and not con.execute(
                "SELECT 1 FROM order_s1033_answer WHERE sheet_id=? AND kind='final' AND answer='done'", (int(s["id"]),)).fetchone():
            try:
                on_final(con, "auto", s, live, d)              # the final's own work did not finish: done again, once (cold review 3, S3)
            except Exception as e:                             # noqa: BLE001 -- one stuck sheet never stops the rest (third look)
                log("final again", e)
                try:
                    con.rollback()
                except sqlite3.Error:
                    pass
    try:
        if _R().road_of(con, d) == "darpan":                   # the system road: an extra sheet with nothing new on it is settled by itself
            for x in extra_sheets(con, d):
                if not x["xok"] and not x["final"] and not [l for l in xlines(con, int(x["sheet"]["id"]), d) if not l["dup"] and l["state"] == "to_order"]:
                    sid = int(x["sheet"]["id"])
                    nd = _mark_dups(con, sid, d, "auto")
                    con.execute("INSERT OR IGNORE INTO order_s1033_xok (sheet_id, day, at, by, n_lines, n_dup) VALUES (?,?,?,?,0,?)", (sid, d, now_iso(), "auto", nd))
                    con.commit()
    except Exception as e:                                     # noqa: BLE001
        log("auto extra", e)
    return n


# ------------------------------------------------------------------ the answers (each one row, never changed)
def _answer(con, sid, lid, item, sn, kind, answer, value, who):
    con.execute("INSERT INTO order_s1033_answer (sheet_id, line_id, item, supplier_norm, kind, answer, value, by, at) VALUES (?,?,?,?,?,?,?,?,?)",
                (sid, lid, item, sn, kind, answer, value, who, now_iso()))


def _last_answers(con, sid, kind):
    """The newest answer per line (per dealer for 'due') given on ANY sheet of the same day (a second sheet keeps the first one's answers)."""
    out = {}
    r0 = con.execute("SELECT substr(newest_date,1,10) FROM order_sheet WHERE id=?", (int(sid),)).fetchone()
    ids = [int(s["id"]) for s in sheets_of(con, r0[0])] if r0 else [int(sid)]
    for r in con.execute("SELECT line_id, supplier_norm, answer, value, by, at FROM order_s1033_answer WHERE sheet_id IN (%s) AND kind=? ORDER BY id"
                         % ",".join("?" * len(ids)), ids + [kind]):
        out[r[0] if kind != "due" else r[1]] = dict(answer=r[2], value=r[3], by=r[4], at=r[5])
    return out


def _remove_line(con, lid, item, who):
    con.execute("INSERT INTO s454_line_edit (src, ref, item, qty, removed, by, at, reason) VALUES ('sheet',?,?,NULL,1,?,?,?) ON CONFLICT(src, ref, item) DO UPDATE SET "
                "removed=1, by=excluded.by, at=excluded.at, reason=excluded.reason", (str(lid), item, who, now_iso(), REMOVE_REASON))


def _unremove_line(con, lid, item):
    con.execute("UPDATE s454_line_edit SET removed=0 WHERE src='sheet' AND ref=? AND item=? AND removed=1 AND reason=?", (str(lid), item, REMOVE_REASON))


def _line_ordered(con, lid):
    r = con.execute("SELECT state, order_id FROM order_sheet_line WHERE id=?", (int(lid),)).fetchone()
    return bool(r and (r[0] in ("in_line", "ordered") or r[1]))


def _parse_count(txt, pack):
    """'3:4' -> 3 strips + 4 tabs; '3' -> 3 strips (pack > 1) or 3 pieces; None when unreadable."""
    s = str(txt or "").strip().replace(" ", "")
    m = re.match(r"^(\d{1,5})(?::(\d{1,4}))?$", s)
    if not m:
        return None
    a, b = int(m.group(1)), int(m.group(2) or 0)
    p = max(1, int(pack or 1))
    return a * p + b if p > 1 else a + b


def _final_of(con, sid):
    try:
        return _D().final_row(con, "sheet:%d" % int(sid))
    except Exception:                                          # noqa: BLE001
        return None


def _ok_logins(con):
    try:
        OT = _OT()
        return {x.strip().lower() for x in (OT.setting(con, "sysorder.darpan_logins") + "," + OT.setting(con, "sysorder.owner_logins")).split(",") if x.strip()}
    except Exception:                                          # noqa: BLE001
        return {"darpan", "manoj"}


def _err(code, message, status, **k):
    return dict(ok=False, error=code, message=message, **k), status


def act(con, viewer, who, b):
    """POST {do: cover | due | tick | xline | xok | release | close | reopen, ...} -> (body, status)."""
    ensure(con)
    if not on(con):
        return _err("off", "Yeh abhi band hai.", 409)
    if _OR()._frozen(con):
        return _err("frozen", "Dawa ka order abhi band hai.", 423)
    who = str(who or "").strip().lower()
    do = str((b or {}).get("do") or "")
    owner = viewer == "owner"
    if do in ("release", "close", "reopen") and not owner:
        return _err("owner_only", "Only the owner.", 403)
    if not owner and who not in _ok_logins(con):
        return _err("not_permitted", "Is login se nahi.", 403)
    d = today().isoformat()
    if do == "cover":
        return _act_cover(con, who, b, d)
    if do == "due":
        return _act_due(con, who, b, d)
    if do == "tick":
        return _act_tick(con, who, b, d)
    if do == "xline":
        return _act_xline(con, who, b, d)
    if do == "xok":
        return _act_xok(con, who, b, d)
    if do == "release":
        return _act_release(con, who, b)
    if do in ("close", "reopen"):
        return _act_close(con, who, do, d)
    return _err("bad_do", "?", 400)


def _jrow(con, lid):
    r = con.execute("SELECT j.*, s.day, s.role FROM order_s1033_judge j JOIN order_s1033_sheet s ON s.sheet_id=j.sheet_id WHERE j.line_id=? "
                    "ORDER BY j.sheet_id DESC LIMIT 1", (int(lid),)).fetchone()
    if not r:
        return None
    cols = [c[0] for c in con.execute("SELECT j.*, s.day, s.role FROM order_s1033_judge j JOIN order_s1033_sheet s ON s.sheet_id=j.sheet_id LIMIT 0").description]
    return dict(zip(cols, r))


def _act_cover(con, who, b, d):
    try:
        lid = int(b.get("line_id"))
    except (TypeError, ValueError):
        return _err("bad_line", "?", 400)
    j = _jrow(con, lid)
    if not j or j["day"] != d or not j["flag_cover"]:
        return _err("gone", "Yeh line ab check mein nahi hai.", 409)
    if _final_of(con, j["sheet_id"]):
        return _err("final", "Order OK ho chuka hai.", 409)
    a = str(b.get("answer") or "")
    if a == "ok":
        _answer(con, j["sheet_id"], lid, j["item"], j["supplier_norm"], "cover", "ok", None, who)
        _OS().audit(con, who, "s1033_cover_ok", lid, dict(item=j["item"], kit=KIT))
        con.commit()
        return dict(ok=True, answer="ok"), 200
    if a == "remove":
        if _line_ordered(con, lid):
            return _err("ordered", "Is line ka order ho chuka hai.", 409)
        _remove_line(con, lid, j["item"], who)
        _answer(con, j["sheet_id"], lid, j["item"], j["supplier_norm"], "cover", "remove", None, who)
        _OS().audit(con, who, "s1033_cover_remove", lid, dict(item=j["item"], kit=KIT))
        con.commit()
        return dict(ok=True, answer="remove"), 200
    if a == "count":
        units = _parse_count(b.get("value"), j["pack"])
        if units is None or units > 100000:
            return _err("bad_count", "Ginti aise likhiye: 3:4 (patte:goli) ya 3.", 400)
        try:
            import stock_watch                                 # noqa: PLC0415 -- the count door (Darpan's Stock batao)
            okc, msg, code, _p = stock_watch.darpan_point(con, j["item"], units, who)
        except Exception as e:                                 # noqa: BLE001
            log("count door", e)
            return _err("unavailable", "Ginti abhi nahi likhi gayi — thodi der mein phir.", 503)
        if not okc:
            return _err("refused", msg or "Ginti nahi likhi gayi.", code or 409)
        _answer(con, j["sheet_id"], lid, j["item"], j["supplier_norm"], "cover", "count", _st(units, j["pack"]), who)
        _OS().audit(con, who, "s1033_cover_count", lid, dict(item=j["item"], units=units, kit=KIT))
        con.commit()
        return dict(ok=True, answer="count", message=msg), 200
    return _err("bad_answer", "?", 400)


def _act_due(con, who, b, d):
    sn = str(b.get("supplier_norm") or "")
    try:
        sid = int(b.get("sheet_id"))
    except (TypeError, ValueError):
        return _err("bad_line", "?", 400)
    rows = [dict(r) for r in con.execute("SELECT j.line_id, j.item, j.due_next FROM order_s1033_judge j JOIN order_s1033_sheet s ON s.sheet_id=j.sheet_id "
                                         "WHERE j.sheet_id=? AND j.supplier_norm=? AND j.flag_due=1 AND s.day=?", (sid, sn, d))]
    if not rows:
        return _err("gone", "Yeh dealer ab check mein nahi hai.", 409)
    if _final_of(con, sid):
        return _err("final", "Order OK ho chuka hai.", 409)
    a = str(b.get("answer") or "")
    t = now_iso()
    if a == "today":
        con.execute("UPDATE order_s1033_defer SET lifted_at=?, lifted_by=? WHERE line_id IN (%s) AND lifted_at IS NULL" % ",".join("?" * len(rows)),
                    [t, who] + [r["line_id"] for r in rows])
        _answer(con, sid, None, None, sn, "due", "today", None, who)
    elif a == "later":
        if any(_line_ordered(con, r["line_id"]) for r in rows):
            return _err("ordered", "Is dealer ka order ho chuka hai.", 409)
        for r in rows:
            con.execute("INSERT INTO order_s1033_defer (line_id, sheet_id, item, supplier_norm, until_day, by, at) VALUES (?,?,?,?,?,?,?) "
                        "ON CONFLICT(line_id) DO UPDATE SET until_day=excluded.until_day, by=excluded.by, at=excluded.at, lifted_at=NULL, lifted_by=NULL",
                        (r["line_id"], sid, r["item"], sn, r["due_next"], who, t))
        _answer(con, sid, None, None, sn, "due", "later", rows[0]["due_next"], who)
    else:
        return _err("bad_answer", "?", 400)
    _OS().audit(con, who, "s1033_due_" + a, sn, dict(lines=len(rows), kit=KIT))
    con.commit()
    return dict(ok=True, answer=a), 200


def _put_again(con, x, who):
    """A ticked extra onto its dealer's card: S778's add-in door (kind 's1033', ref = the extra's id) -- once."""
    if x.get("again_id"):
        return int(x["again_id"])                              # made once: a removal by reception stands (second look S2); only an untick clears it
    _S7().ensure(con)
    r = con.execute("SELECT id FROM order_s778_again WHERE kind='s1033' AND ref=? AND cleared_at IS NULL", (str(x["id"]),)).fetchone()
    if r:                                                      # two requests at once: one row (N1)
        con.execute("UPDATE order_s1033_extra SET again_id=? WHERE id=?", (int(r[0]), int(x["id"])))
        return int(r[0])
    cur = con.execute("INSERT INTO order_s778_again (supplier_norm, vendor, item, qty, pack_size, packing, rate_p, kind, ref, src_day, from_sn, at, by) "
                      "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (x["supplier_norm"], x["vendor"], x["item"], max(1, int(x["qty"])),
                       int(x["pack_size"] or 1) if str(x.get("unit") or "").startswith("strip") else 1, x.get("packing") or "", int(x.get("rate_p") or 0),
                       "s1033", str(x["id"]), x["day"], x["supplier_norm"], now_iso(), who))
    con.execute("UPDATE order_s1033_extra SET again_id=? WHERE id=?", (cur.lastrowid, int(x["id"])))
    return cur.lastrowid


def _act_tick(con, who, b, d):
    try:
        xid = int(b.get("id"))
    except (TypeError, ValueError):
        return _err("bad_line", "?", 400)
    r = con.execute("SELECT * FROM order_s1033_extra WHERE id=? AND day=?", (xid, d)).fetchone()
    if not r:
        return _err("gone", "Yeh dawa ab list mein nahi hai.", 409)
    cols = [c[0] for c in con.execute("SELECT * FROM order_s1033_extra LIMIT 0").description]
    x = dict(zip(cols, r))
    want = bool(b.get("on"))
    fin = _final_of(con, x["sheet_id"])
    t = now_iso()
    if want and not x.get("again_id") and (norm(x["item"]) in _ordered_today(con, d) or norm(x["item"]) in _open_again(con)):
        return _err("ordered", "Yeh dawa aaj order ho chuki hai.", 409)
    if want:
        con.execute("UPDATE order_s1033_extra SET ticked=1, tick_by=?, tick_at=? WHERE id=?", (who, t, xid))
        if fin:
            _put_again(con, dict(x, ticked=1), who)
    else:
        if x.get("again_id"):
            g = con.execute("SELECT done_at FROM order_s778_again WHERE id=?", (int(x["again_id"]),)).fetchone()
            if g and g[0]:
                return _err("ordered", "Is dawa ka order ho chuka hai.", 409)
            drafts = _OS()._drafts(con)
            if x["supplier_norm"] in drafts:
                return _err("ordered", "Is dealer ka order ban chuka hai.", 409)
            con.execute("UPDATE order_s778_again SET cleared_at=?, cleared_by=? WHERE id=? AND done_at IS NULL AND cleared_at IS NULL", (t, "s1033_untick", int(x["again_id"])))
            con.execute("UPDATE order_s1033_extra SET again_id=NULL WHERE id=?", (xid,))
        con.execute("UPDATE order_s1033_extra SET ticked=0, tick_by=?, tick_at=? WHERE id=?", (who, t, xid))
    _answer(con, x["sheet_id"], None, x["item"], x["supplier_norm"], "extra", "tick" if want else "untick", None, who)
    _OS().audit(con, who, "s1033_tick" if want else "s1033_untick", xid, dict(item=x["item"], final=bool(fin), kit=KIT))
    con.commit()
    return dict(ok=True, ticked=want), 200


# ------------------------------------------------------------------ (b) the extra order
def _open_again(con):
    """{norm(item)} of S778 add-in rows still waiting for an order (any kind)."""
    if not _has(con, "order_s778_again"):
        return set()
    out = set()
    for rid, item in con.execute("SELECT id, item FROM order_s778_again WHERE done_at IS NULL AND cleared_at IS NULL").fetchall():
        if _has(con, "s454_line_edit") and con.execute("SELECT 1 FROM s454_line_edit WHERE src='s778' AND ref=? AND removed=1", (str(rid),)).fetchone():
            continue                                           # reception took it off its card (third look note)
        out.add(norm(item))
    return out


def _ordered_today(con, day):
    """{norm(item): order_id} -- a medicine on an order made today (draft, sent or received)."""
    out = {}
    if not _has(con, "purchase_order_line"):
        return out
    for oid, item in con.execute("SELECT o.id, l.item FROM purchase_order o JOIN purchase_order_line l ON l.order_id=o.id WHERE substr(o.created_at,1,10)=? "
                                 "AND o.status IN ('draft','sent','received') ORDER BY o.id", (day,)):
        out.setdefault(norm(item), int(oid))
    return out


def extra_sheets(con, day=None):
    """The sheets of today taken after the day's first OK, each with: xok (Darpan's OK of the extra), final (its D1053 final)."""
    day = day or today().isoformat()
    ss = sheets_of(con, day)
    ok = first_ok_at(con, day, ss)
    if not ok:
        return []
    out = []
    for s in ss:
        if str(s.get("taken_at") or "") <= ok:
            continue
        x = con.execute("SELECT at, by, n_lines, n_dup FROM order_s1033_xok WHERE sheet_id=?", (int(s["id"]),)).fetchone()
        out.append(dict(sheet=s, xok=(dict(at=x[0], by=x[1], n_lines=x[2], n_dup=x[3]) if x else None), final=_final_of(con, s["id"])))
    return out


def _first_lines(con, day, before=None):
    """{norm(item)} on today's order: the lines of today's FIRST sheets (not removed, not held to a later day), every line still to be ordered
    that today's sheets carry (an older sheet's pending line riding today's cards; an OK'd extra sheet's), the S778 add-ins waiting, and today's
    OK'd system snapshot. before: an extra sheet being judged -- it, the sheets taken after it and the extra sheets not OK'd yet are left out
    (an earlier sheet's medicine wins; third look)."""
    out = set()
    ss = sheets_of(con, day)
    ok = first_ok_at(con, day, ss)
    excl = set()
    for x in extra_sheets(con, day):
        if not (x["xok"] or x["final"]):
            excl.add(int(x["sheet"]["id"]))
    if before is not None:
        b = next((x for x in ss if int(x["id"]) == int(before)), None)
        excl.add(int(before))
        if b is not None:
            bk = (str(b.get("taken_at") or ""), int(b["id"]))
            excl |= {int(x["id"]) for x in ss if (str(x.get("taken_at") or ""), int(x["id"])) >= bk}
    held = {r[0] for r in con.execute("SELECT line_id FROM order_s1033_defer WHERE lifted_at IS NULL AND until_day>?", (day,))} \
        if _has(con, "order_s1033_defer") else set()
    ids = [int(x["id"]) for x in ss if not (ok and str(x.get("taken_at") or "") > ok) and int(x["id"]) not in excl]
    rows = []
    if ids:
        rows += con.execute("SELECT id, item FROM order_sheet_line WHERE first_sheet IN (%s) AND state<>'lapsed'" % ",".join("?" * len(ids)), ids).fetchall()
    tids = [int(x["id"]) for x in ss]
    if tids:                                                   # what today's sheets carry still to be ordered (second look M1)
        q = ("SELECT id, item FROM order_sheet_line WHERE state='to_order' AND last_sheet IN (%s)" % ",".join("?" * len(tids))
             + ((" AND first_sheet NOT IN (%s)" % ",".join("?" * len(excl))) if excl else ""))
        rows += con.execute(q, tids + sorted(excl)).fetchall()
    for lid, item in rows:
        if lid in held:
            continue                                           # held to its dealer's day: not on today's order (cold review 5)
        if not (_OS()._edits(con, "sheet", lid).get(item) or {}).get("removed"):
            out.add(norm(item))
    out |= _open_again(con)                                    # a ticked extra / a Dobara line on its dealer's card, not yet ordered (M1)
    try:
        f = _OT()._final(con, day)
        for b in ((f or {}).get("snapshot") or []):
            for l in b.get("lines") or []:
                out.add(norm(l.get("item")))
    except Exception:                                          # noqa: BLE001
        pass
    return out


def xlines(con, sid, day=None):
    """The lines of an extra sheet as screen C draws them: each with on (not unticked), dup (already ordered / on today's order)."""
    day = day or today().isoformat()
    sent = _ordered_today(con, day)
    first = _first_lines(con, day, before=sid)
    out = []
    for l in _sheet_lines(con, sid):
        k = norm(l["item"])
        e = _OS()._edits(con, "sheet", l["id"]).get(l["item"]) or {}
        out.append(dict(line_id=int(l["id"]), item=l["item"], vendor=_OR()._short(l["supplier"]), supplier_norm=l["supplier_norm"],
                        qty=_OS().qty_of(l, False, con=con), on=not e.get("removed"), dup=bool(k in sent or k in first),
                        dup_order=sent.get(k), state=l["state"]))
    return out


def _act_xline(con, who, b, d):
    try:
        lid = int(b.get("line_id"))
    except (TypeError, ValueError):
        return _err("bad_line", "?", 400)
    xs = {int(x["sheet"]["id"]): x for x in extra_sheets(con, d)}
    r = con.execute("SELECT id, item, first_sheet, state, order_id FROM order_sheet_line WHERE id=?", (lid,)).fetchone()
    if not r or int(r[2]) not in xs:
        return _err("gone", "Yeh line extra order mein nahi hai.", 409)
    x = xs[int(r[2])]
    if x["xok"] or x["final"]:
        return _err("final", "Extra order OK ho chuka hai.", 409)
    if r[3] in ("in_line", "ordered") or r[4]:
        return _err("ordered", "Is line ka order ho chuka hai.", 409)
    if b.get("on"):
        _unremove_line(con, lid, r[1])
    else:
        _remove_line(con, lid, r[1], who)
    _answer(con, int(r[2]), lid, r[1], None, "xline", "on" if b.get("on") else "off", None, who)
    con.commit()
    return dict(ok=True), 200


def _mark_dups(con, sid, day, who):
    """(e) The extra sheet's lines whose medicine was already ordered today: marked ordered with that order (never a card again)."""
    sent = _ordered_today(con, day)
    first = _first_lines(con, day, before=sid)
    n = 0
    t = now_iso()
    for l in _sheet_lines(con, sid):
        k = norm(l["item"])
        if l["state"] != "to_order":
            continue
        if k in sent:
            con.execute("UPDATE order_sheet_line SET state='ordered', order_id=?, updated_at=? WHERE id=? AND state='to_order'", (sent[k], t, int(l["id"])))
            n += 1
        elif k in first:
            _remove_line(con, int(l["id"]), l["item"], who)
            n += 1
    return n


def _act_xok(con, who, b, d):
    """'OK -- ye N dawa bhi bhejo' on the system-list road (after Darpan's OK). On the Marg-sheet road the extra sheet is made final by
    D1053's own door (make_final, wrapped below), which does the same."""
    xs = [x for x in extra_sheets(con, d) if not x["xok"] and not x["final"]]
    if not xs:
        return _err("nothing", "Koi extra order baaki nahi.", 409)
    try:
        if _R().road_of(con, d) != "darpan":
            return _err("use_final", "Marg sheet ka OK upar wale button se.", 409)
    except Exception:                                          # noqa: BLE001
        return _err("unavailable", "Abhi nahi hua.", 503)
    n_all = 0
    for x in xs:
        sid = int(x["sheet"]["id"])
        n_dup = _mark_dups(con, sid, d, who)
        n = sum(1 for l in xlines(con, sid, d) if l["on"] and not l["dup"] and l["state"] == "to_order")
        con.execute("INSERT OR IGNORE INTO order_s1033_xok (sheet_id, day, at, by, n_lines, n_dup) VALUES (?,?,?,?,?,?)", (sid, d, now_iso(), who, n, n_dup))
        _OS().audit(con, who, "s1033_xok", sid, dict(n=n, dup=n_dup, kit=KIT))
        n_all += n
    con.commit()
    return dict(ok=True, n=n_all), 200


# ------------------------------------------------------------------ the final: extras join, the system list closes; an extra sheet's dups
def on_final(con, who, sheet, role, day):
    """After D1053's final of a sheet of today: first -> the ticked extras onto the cards, the unticked recorded, today's system list closed;
    extra -> its duplicates marked, its OK row."""
    sid = int(sheet["id"])
    if role == "first":
        for r in con.execute("SELECT * FROM order_s1033_extra WHERE sheet_id=?", (sid,)).fetchall():
            cols = [c[0] for c in con.execute("SELECT * FROM order_s1033_extra LIMIT 0").description]
            x = dict(zip(cols, r))
            if x["ticked"]:
                if x.get("again_id") or not (norm(x["item"]) in _ordered_today(con, day) or norm(x["item"]) in _open_again(con)):
                    _put_again(con, x, who)
            elif not con.execute("SELECT 1 FROM order_s1033_answer WHERE sheet_id=? AND item=? AND kind='extra' AND answer='left_out'", (sid, x["item"])).fetchone():
                _answer(con, sid, None, x["item"], x["supplier_norm"], "extra", "left_out", None, who)
        con.execute("INSERT OR REPLACE INTO order_s1033_closed (day, by, at, why) VALUES (?,?,?,?)",
                    (day, "auto", now_iso(), "Darpan's Marg sheet made final (S1033)"))   # an earlier close of his becomes the final's (S2)
    elif role == "extra":
        n_dup = _mark_dups(con, sid, day, who)
        n = sum(1 for l in xlines(con, sid, day) if l["on"] and not l["dup"] and l["state"] == "to_order")
        con.execute("INSERT OR IGNORE INTO order_s1033_xok (sheet_id, day, at, by, n_lines, n_dup) VALUES (?,?,?,?,?,?)", (sid, day, now_iso(), who, n, n_dup))
    _answer(con, sid, None, None, None, "final", "done", role, who)   # the marker the tick reads (second look S3)
    _OS().audit(con, who, "s1033_final", sid, dict(role=role, kit=KIT))
    con.commit()


# ------------------------------------------------------------------ the cards: held to the dealer's day, an extra sheet waits for its OK
def adjust_cards(con, out, t=None):
    """order_sheet.entries' cards after S1027: a sheet line held to its dealer's day is off until that day; a line of an extra sheet of
    today waits for Darpan's OK of it and never goes twice (a medicine already ordered today or on today's order). Any fault: as given."""
    if not on(con):
        return out
    day = (t or today()).isoformat()
    ids = [int(l["ref"]) for e in out for l in e["lines"] if l.get("src") == "sheet" and str(l.get("ref") or "").isdigit()]
    if not ids:
        return out
    defer = {}
    if _has(con, "order_s1033_defer"):
        for lid, until in con.execute("SELECT line_id, until_day FROM order_s1033_defer WHERE lifted_at IS NULL AND line_id IN (%s)" % ",".join("?" * len(ids)), ids):
            if str(until) > day:
                defer[int(lid)] = until
    xs = extra_sheets(con, day)
    wait, ok_x = set(), set()
    for x in xs:
        (ok_x if (x["xok"] or x["final"]) else wait).add(int(x["sheet"]["id"]))
    first_of = {}
    if wait or ok_x:
        for lid, fs in con.execute("SELECT id, first_sheet FROM order_sheet_line WHERE id IN (%s)" % ",".join("?" * len(ids)), ids):
            first_of[int(lid)] = int(fs)
    dup = {}
    if ok_x:
        sent = set(_ordered_today(con, day))
        for fs in ok_x:                                        # per sheet: what came before it (an earlier sheet's medicine wins)
            dup[fs] = sent | _first_lines(con, day, before=fs)
    if not defer and not wait and not dup:
        return out
    res = []
    for e in out:
        if e.get("draft"):
            res.append(e)
            continue
        keep = []
        for l in e["lines"]:
            if l.get("src") == "sheet" and str(l.get("ref") or "").isdigit():
                lid = int(l["ref"])
                if lid in defer:
                    continue
                fs = first_of.get(lid)
                if fs in wait:
                    continue
                if fs in ok_x and norm(l["item"]) in dup.get(fs, ()):
                    continue
            keep.append(l)
        if keep:
            res.append(dict(e, lines=keep))
    return res


def mark_left_dups(con, e, oid):
    """(e) On the system-list road: a Marg-sheet line S1027's entries left off because the medicine rides this card is marked ordered with
    this card's order -- once the card is gone it never comes back as a card of its own."""
    try:
        if not on(con) or _R().road_of(con, today().isoformat()) != "darpan":
            return 0
        on_card = {norm(l["item"]) for l in e.get("lines") or []}
        own = {int(l["ref"]) for l in e.get("lines") or [] if l.get("src") == "sheet" and str(l.get("ref") or "").isdigit()}
        n = 0
        t = now_iso()
        OS = _OS()
        ns = con.execute("SELECT id FROM order_sheet ORDER BY " + OS.RANK + " LIMIT 1").fetchone()   # a plain read: no ensure(), no commit (cold review 2)
        if not ns:
            return 0
        for lid, item in con.execute("SELECT id, item FROM order_sheet_line WHERE last_sheet=? AND state='to_order'", (int(ns[0]),)).fetchall():
            if int(lid) in own or norm(item) not in on_card:
                continue
            if (OS._edits(con, "sheet", lid).get(item) or {}).get("removed"):
                continue
            n += con.execute("UPDATE order_sheet_line SET state='ordered', order_id=?, updated_at=? WHERE id=? AND state='to_order'", (int(oid), t, int(lid))).rowcount
        return n
    except Exception as ex:                                    # noqa: BLE001
        log("left dups", ex)
        return 0


# ------------------------------------------------------------------ Darpan's tab: what screens B and C draw
def tab(con, who=""):
    """None when off; else {mode: check | done | none, sheet, cover, due, extras, n_cards, n_ticked, extra: [...] }."""
    if not on(con):
        return None
    ensure(con)
    d = today().isoformat()
    OS = _OS()
    judge_today(con)
    out = dict(kit=KIT, mode="none", extra=[], ok_at=_hm(first_ok_at(con, d)))
    ns = OS.newest_sheet(con)
    role = ""
    if ns and str(ns.get("newest_date") or "")[:10] == d:
        role = role_of(con, ns, d)                             # worked out now (an OK taken back moves it -- cold review 8)
    try:
        road = _R().road_of(con, d)
    except Exception:                                          # noqa: BLE001
        road = None
    if role == "first" and road != "darpan":
        sid = int(ns["id"])
        fin = _final_of(con, sid)
        out["mode"] = "done" if fin else "check"
        out["sheet"] = dict(id=sid, at=_hm(ns.get("taken_at")))
        ca = _last_answers(con, sid, "cover")
        da = _last_answers(con, sid, "due")
        cov, due = [], {}
        try:
            cards = OS.entries(con)
            on_cards = {int(l["ref"]) for e in cards for l in e["lines"] if l.get("src") == "sheet" and str(l.get("ref") or "").isdigit()}
            n_cards = sum(len(e["lines"]) for e in cards)
        except Exception as e:                                 # noqa: BLE001
            log("tab cards", e)
            on_cards, n_cards = None, None
        held_ids = {r[0] for r in con.execute("SELECT line_id FROM order_s1033_defer WHERE sheet_id=? AND lifted_at IS NULL", (sid,))}
        for r in con.execute("SELECT * FROM order_s1033_judge WHERE sheet_id=? ORDER BY vendor, item", (sid,)).fetchall():
            cols = [c[0] for c in con.execute("SELECT * FROM order_s1033_judge LIMIT 0").description]
            j = dict(zip(cols, r))
            e = OS._edits(con, "sheet", j["line_id"]).get(j["item"]) or {}
            going = on_cards is None or j["line_id"] in on_cards or j["line_id"] in held_ids
            if j["flag_cover"]:
                a = ca.get(j["line_id"])
                if (e.get("removed") or not going) and not a:
                    continue                                   # not on today's order (removed, held, ordered): nothing to check
                cov.append(dict(line_id=j["line_id"], item=j["item"], vendor=_OR()._short(j["vendor"] or ""), qty=j["qty_text"], text=j["cover_text"],
                                pack=j["pack"], answer=(a or {}).get("answer"), value=(a or {}).get("value")))
            if j["flag_due"] and not e.get("removed") and going:
                g = due.setdefault(j["supplier_norm"], dict(supplier_norm=j["supplier_norm"], vendor=_OR()._short(j["vendor"] or ""), lines=[],
                                                            next=j["due_next"], next_word=WD[dt.date.fromisoformat(j["due_next"]).weekday()] if j["due_next"] else ""))
                g["lines"].append(dict(item=j["item"], qty=j["qty_text"], days=(int(j["days_left"]) if j["days_left"] is not None else None)))
        for sn, g in due.items():
            a = da.get(sn)
            g["answer"] = (a or {}).get("answer")
            g["sheet_id"] = sid
        out["cover"] = cov
        out["due"] = sorted(due.values(), key=lambda g: g["vendor"])
        xs = []
        for r in con.execute("SELECT id, item, vendor, qty, unit, ticked, again_id FROM order_s1033_extra WHERE sheet_id=? ORDER BY vendor, item", (sid,)):
            xs.append(dict(id=r[0], item=r[1], vendor=_OR()._short(r[2] or ""), qty=(("%d:0" % r[3]) if str(r[4] or "").startswith("strip") else "%d" % r[3]),
                           ticked=bool(r[5]), joined=bool(r[6])))
        out["extras"] = xs
        out["n_ticked"] = sum(1 for x in xs if x["ticked"])
        out["n_cards"] = n_cards
        if fin:
            out["final"] = dict(at=_hm(fin.get("at")))
    for x in extra_sheets(con, d):
        if x["xok"] or x["final"]:
            continue
        sid = int(x["sheet"]["id"])
        ls = [l for l in xlines(con, sid, d) if not l["dup"] and l["state"] == "to_order"]
        if ls:
            out["extra"].append(dict(sheet_id=sid, at=_hm(x["sheet"].get("taken_at")), lines=ls, n=sum(1 for l in ls if l["on"]),
                                     road=("darpan" if road == "darpan" else "marg")))
    return out


# ------------------------------------------------------------------ (c) the owner's PC
def _status_of(con, day):
    """{(supplier_norm, norm(item)): (word, hh:mm)} and {norm(item): (word, hh:mm)} of today's orders."""
    by, by_item = {}, {}
    if not _has(con, "purchase_order_line"):
        return by, by_item
    for sn, item, st, at, via in con.execute("SELECT o.supplier_norm, l.item, o.status, o.created_at, o.order_via FROM purchase_order o "
                                             "JOIN purchase_order_line l ON l.order_id=o.id WHERE substr(o.created_at,1,10)=? ORDER BY o.id", (day,)):
        w = ("WhatsApp in line" if st == "draft" else "Sent") if st in ("draft", "sent", "received") else st
        v = (w, _hm(at))
        by[(sn, norm(item))] = v
        by_item.setdefault(norm(item), v)
    return by, by_item


def _month_edge(d):
    nx = d + dt.timedelta(days=2)
    return d.day <= 3 or nx.month != d.month


def match_days(con, n=None):
    """[{day, x, y, pct, edge}] -- each sheet day's first sheet: its lines the system's list also held, braces not scored."""
    n = n or _int(con, "s1033.match_days")
    ortho = _OS()._ortho_norm(con)
    pa = _OS()._pa()
    seen, out = set(), []
    for sid, nd, cmpj in con.execute("SELECT id, newest_date, cmp FROM order_sheet WHERE cmp IS NOT NULL ORDER BY newest_date DESC, taken_at ASC"):
        day = str(nd)[:10]
        if day in seen:
            continue
        c = _js(cmpj, {}) or {}
        if "both" not in c:
            continue
        seen.add(day)
        def med(rows):
            return [r for r in rows if pa.supplier_key(r.get("supplier") or "") != ortho]
        x = len(med(c.get("both") or []))
        y = x + len(med(c.get("only_sheet") or []))
        try:
            edge = _month_edge(dt.date.fromisoformat(day))
        except ValueError:
            edge = False
        out.append(dict(day=day, ddmm=_ddmm(day), x=x, y=y, pct=(int(round(100.0 * x / y)) if y else None), edge=edge))
        if len(out) >= n:
            break
    return out


def owner_view(con):
    """The owner's section: today's came-by table, counts, the match bar, held items, the close button's state."""
    ensure(con)
    d = today().isoformat()
    out = dict(ok=True, kit=KIT, on=on(con), day=d, ddmm=_ddmm(d), rows=[], counts={}, match=[], held=[], closed=None, can_close=False, can_reopen=False)
    if not out["on"]:
        return out
    OS, OR = _OS(), _OR()
    judge_today(con)
    by, by_item = _status_of(con, d)
    sysl = {norm(l["item"]): l for l in _proposal_lines(con, d)}
    rows = []
    road = None
    try:
        road = _R().road_of(con, d)
    except Exception:                                          # noqa: BLE001
        pass
    if road == "darpan":
        f = _OT()._final(con, d) or {}
        for b in f.get("snapshot") or []:
            for l in b.get("lines") or []:
                st = by.get((b["supplier_norm"], norm(l["item"]))) or by_item.get(norm(l["item"]))
                rows.append(dict(item=l["item"], vendor=OR._short(b.get("vendor") or ""), qty=("%d:0" % l["qty"]) if str(l.get("unit") or "").startswith("strip") else str(l["qty"]),
                                 came=[["sky", "System list, OK'd"]], status=("%s %s" % st) if st else "Waiting"))
        out["note"] = "Darpan OK'd the system's list" + ((" at " + _hm(f.get("at"))) if f.get("at") else "")
    fids = _first_ids(con, d)
    for s in sheets_of(con, d):
        sid = int(s["id"])
        judge(con, s, d)
        role = role_of(con, s, d)
        if role == "first" and fids and sid != fids[-1]:
            continue                                           # an earlier first sheet: its lines are on the newest first sheet's check
        if role == "first" and road != "darpan":
            ca = _last_answers(con, sid, "cover")
            for r in con.execute("SELECT line_id, item, supplier_norm, vendor, qty_text, flag_cover, cover_text, in_system FROM order_s1033_judge WHERE sheet_id=? ORDER BY vendor, item", (sid,)):
                came = [["amber", "Darpan"]]
                if r[7]:
                    came.append(["sky", "System " + r[7]])
                else:
                    came[0] = ["amber", "Darpan only"]
                a = ca.get(r[0])
                if r[5]:
                    came.append(["grey", "record said %s — Darpan: %s" % (re.sub(r"^Stock (\S+).*$", r"\1", r[6] or ""),
                                                                           {"ok": "Theek hai", "count": "counted " + str((a or {}).get("value") or ""), "remove": "removed"}.get((a or {}).get("answer"), "no answer"))])
                e = OS._edits(con, "sheet", r[0]).get(r[1]) or {}
                df = con.execute("SELECT until_day FROM order_s1033_defer WHERE line_id=? AND lifted_at IS NULL", (r[0],)).fetchone()
                st = by.get((r[2], norm(r[1]))) or by_item.get(norm(r[1]))
                status = ("Removed" if e.get("removed") else ("Waits for %s" % WD[dt.date.fromisoformat(df[0]).weekday()] if df and df[0] > d else
                          (("%s %s" % st) if st else "Waiting")))
                rows.append(dict(item=r[1], vendor=OR._short(r[3] or ""), qty=r[4], came=came, status=status))
            for x in con.execute("SELECT id, item, vendor, supplier_norm, qty, unit, ticked FROM order_s1033_extra WHERE sheet_id=? ORDER BY vendor, item", (sid,)):
                st = by.get((x[3], norm(x[1]))) or by_item.get(norm(x[1]))
                rows.append(dict(item=x[1], vendor=OR._short(x[2] or ""), qty=("%d:0" % x[4]) if str(x[5] or "").startswith("strip") else str(x[4]),
                                 came=[["sky", "System, ticked"]] if x[6] else [["grey", "System, left out"]],
                                 status=(("%s %s" % st) if st else ("Joins at the OK" if x[6] else "Not ordered · re-judged tomorrow")), xid=x[0], ticked=bool(x[6])))
            fin = _final_of(con, sid)
            out["note"] = ("OK'd by %s at %s after the match" % (_OT().who_label(con, fin.get("by"), "owner"), _hm(fin.get("at")))) if fin else \
                "Darpan's Marg sheet of %s is in — not OK'd yet" % _hm(s.get("taken_at"))
        elif role == "extra":
            for l in xlines(con, sid, d):
                st = by.get((l["supplier_norm"], norm(l["item"])))
                rows.append(dict(item=l["item"], vendor=l["vendor"], qty=l["qty"],
                                 came=[["green", "Extra order %s" % _hm(s.get("taken_at"))]] + ([["grey", "already ordered today"]] if l["dup"] else []),
                                 status=(("%s %s" % st) if st else ("Not sent (twice)" if l["dup"] else ("Removed" if not l["on"] else "Waiting")))))
    out["rows"] = rows
    c = dict(ordered=sum(1 for r in rows if r["status"].startswith(("Sent", "WhatsApp"))),
             both=sum(1 for r in rows if any(x[1].startswith("System ") and x[0] == "sky" for x in r["came"]) and any(x[1] == "Darpan" for x in r["came"])),
             darpan_only=sum(1 for r in rows if any(x[1] == "Darpan only" for x in r["came"])),
             ticked=sum(1 for r in rows if any(x[1] == "System, ticked" for x in r["came"])),
             left=sum(1 for r in rows if any(x[1] == "System, left out" for x in r["came"])))
    out["counts"] = c
    out["match"] = match_days(con)
    sc = [m for m in out["match"] if not m["edge"] and m["y"]]
    out["score"] = dict(x=sum(m["x"] for m in sc), y=sum(m["y"] for m in sc), days=len(sc))
    out["held"] = held(con)
    cr = closed_row(con, d)
    out["closed"] = dict(at=_hm(cr["at"]), by=cr["by"], why=cr["why"]) if cr else None
    try:
        lst = bool(con.execute("SELECT 1 FROM order_proposal WHERE day=? AND status='open' AND kind IN ('fixed','interim') LIMIT 1", (d,)).fetchone())
    except sqlite3.Error:
        lst = False
    out["can_close"] = bool(lst and not cr and road != "darpan")
    out["can_reopen"] = bool(cr and cr["by"] != "auto" and road != "darpan" and not any(_final_of(con, i) for i in _first_ids(con, d)))
    return out


def held(con):
    """S778's 'Out of stock' holds: since, Darpan ordered it since (his Marg sheet lines), the day an asked hold opens by itself."""
    out = []
    try:
        rows = _S7().na_rows(con)
    except Exception as e:                                     # noqa: BLE001
        log("held", e)
        return out
    hd = _int(con, "s1033.hold_days")
    for r in rows:
        k = norm(r["item"])
        n = sum(1 for it, ip in con.execute("SELECT item, item_printed FROM order_sheet_line WHERE created_at>?", (r["at"],)) if k in (norm(it), norm(ip)))
        try:
            opens = (dt.date.fromisoformat(str(r["at"])[:10]) + dt.timedelta(days=hd)).isoformat() if r["status"] == "asked" else ""
        except ValueError:
            opens = ""
        out.append(dict(id=r["id"], item=r["item"], vendor=_OR()._short(r.get("vendor") or ""), since=_ddmm(r["at"]), status=r["status"], n_since=int(n or 0),
                        opens=_ddmm(opens) if opens else ""))
    return out


def _act_release(con, who, b):
    try:
        nid = int(b.get("id"))
    except (TypeError, ValueError):
        return _err("bad_line", "?", 400)
    r = con.execute("SELECT status FROM order_s778_na WHERE id=? AND cleared_at IS NULL", (nid,)).fetchone()
    if not r:
        return _err("gone", "Not held any more.", 409)
    body, code = _S7().na_answer(con, who, nid, "keep" if r[0] == "asked" else "undo")
    if code == 200:
        _answer(con, None, None, body.get("item"), None, "hold", "release", str(nid), who)
        con.commit()
    return body, code


def expire_holds(con):
    """An asked hold older than s1033.hold_days opens by itself (S778's 'keep', by 's1033-auto'). Returns the number opened."""
    if not on(con):
        return 0
    hd = _int(con, "s1033.hold_days")
    lim = (today() - dt.timedelta(days=hd)).isoformat()
    n = 0
    for r in con.execute("SELECT id FROM order_s778_na WHERE status='asked' AND cleared_at IS NULL AND substr(at,1,10)<=?", (lim,)).fetchall():
        body, code = _S7().na_answer(con, "s1033-auto", int(r[0]), "keep")
        if code == 200:
            _answer(con, None, None, body.get("item"), None, "hold", "expired", str(r[0]), "s1033-auto")
            n += 1
    if n:
        con.commit()
    return n


def _act_close(con, who, do, d):
    try:
        road = _R().road_of(con, d)
    except Exception:                                          # noqa: BLE001
        road = None
    if road == "darpan":
        return _err("ok_in", "Darpan's OK has sent today's list — take the OK back first.", 409)
    if do == "close":
        _close(con, d, who, "closed by the owner")
        _OS().audit(con, who, "s1033_close", d, dict(kit=KIT))
    else:
        cr = closed_row(con, d)
        if not cr:
            return dict(ok=True, already=True), 200
        if cr["by"] == "auto" or any(_final_of(con, i) for i in _first_ids(con, d)):
            return _err("auto", "Closed by Darpan's final — it stays closed.", 409)
        con.execute("DELETE FROM order_s1033_closed WHERE day=? AND by<>'auto'", (d,))
        _OS().audit(con, who, "s1033_reopen", d, dict(kit=KIT, closed_at=cr["at"]))
    con.commit()
    return dict(ok=True), 200


# ------------------------------------------------------------------ every door reads rows by name, whatever the caller's connection does
def _rowed(fn):
    def w(con, *a, **k):
        rf = con.row_factory
        con.row_factory = sqlite3.Row
        try:
            return fn(con, *a, **k)
        finally:
            con.row_factory = rf
    w.__name__ = fn.__name__
    w.__doc__ = fn.__doc__
    return w


for _n in ("on", "sheets_of", "sheets_today_any", "first_ok_at", "role_of", "closed_row", "is_closed", "judge", "judge_today", "act", "extra_sheets",
           "xlines", "on_final", "adjust_cards", "mark_left_dups", "tab", "owner_view", "held", "expire_holds", "match_days"):
    globals()[_n] = _rowed(globals()[_n])
del _n
