#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  order_short.py  ·  v1.0  ·  kit S1179_SHORT_REORDER  ·  Sanjeevni session 652  ·  07-Dec-2026
#  S651_SHORT_SUPPLY_PLAN kit B, as he settled it 18:29-18:35 IST 07-Dec ("keep this flow as simple as possible ... if needed then a proper
#  order quantity is raised, without waiting for the order days ... manual change of system orders is already built in"):
#    A medicine that came SHORT on a Marg bill (the order book's lines -- never the scan's reading, F-2006) waits for the dealer's window
#    (the book: still to come). When the window is over, the ORDER ENGINE decides (order_rules.plan for that dealer -- stock now, the
#    sale pace, the dealer's usual lot and cover cap): if it lists the medicine, that quantity is raised at once as one order_s778_again row
#    (kind 'short', ref 'order:line', by 'system:short', audited) -- on that dealer's card the same day, whatever its order day, and on
#    Darpan's print as a PURANA row; the staff change or remove it as any card line. If the engine does not list it: not needed, nothing.
#    The dealer has none / is short again: nothing automatic -- left to him and Darpan (Dobara, the move to another dealer).
#  Never re-ordered: a line re-ordered since (any dealer), one already on a card (any again row of it), one under 'Ab nahi milta' / 'Stop
#  it everywhere', one whose arrival is not yet all in Marg, one whose window ended before setting short.since (the install day - 2).
#  Switch: setting book.pages names 'short'. A stale book, off, or any fault: nothing written.
#  Readers: plan(con, today, now) -- every line this kit decides (his page's line, the walk); run(con, now) writes.
#  It writes order_s778_again (and the audit row) ONLY. No phone number, no patient detail is read or printed here.
# =============================================================================
import datetime as dt
import math
import sqlite3
import sys

KIT = "S1179_SHORT_REORDER"
WORD = "short"
WHO = "system:short"
ARRIVALS = ("marg", "scan", "scan_unread", "scan_likely", "other")


def log(where, e):
    try:
        print("order_short %s: %r" % (where, e), file=sys.stderr)
    except Exception:                                             # noqa: BLE001
        pass


def setting(con, key, dflt=""):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
        return str(r[0]) if r and r[0] is not None else dflt
    except sqlite3.Error:
        return dflt


def on(con):
    return WORD in [w.strip().lower() for w in setting(con, "book.pages", "").split(",")]


def _s7():
    import order_s778                                             # noqa: PLC0415 -- beside this file
    return order_s778


def _ddmm(iso):
    s = str(iso or "")[:10]
    return "%s-%s" % (s[8:10], s[5:7]) if len(s) == 10 else s


def plan(con, today=None, now=None):                              # noqa: D401 -- the estate's readers take rows as dicts
    rf = con.row_factory
    con.row_factory = sqlite3.Row
    try:
        return _plan(con, today, now)
    finally:
        con.row_factory = rf


def _plan(con, today=None, now=None):
    """[dict(line_id, order_id, sn, vendor, item, day, drop_day, packs, came, short, action, qty, unit, pack_size, packing, rate_p, ref)]
    action: 'order' (the engine lists it: qty raised) . 'not_needed' (the engine does not) . 'done' (an again row of the line exists --
    this kit's or a person's). Raises on a stale book."""
    import order_book as OB                                       # noqa: PLC0415
    import order_due_book as DB                                   # noqa: PLC0415
    now = now or dt.datetime.now()
    today = today or now.date()
    DB.book_at(con, now)                                          # a stale or missing book raises: nothing decided
    since = setting(con, "short.since", "").strip()[:10]
    if len(since) != 10:
        return []
    L = OB.lines(con)
    cand = [l for l in L if l["state"] == "dropped" and "rest not supplied -- dropped" in str(l["reason"])
            and 0 < float(l["came_packs"] or 0) < float(l["packs"] or 0) and str(l["drop_day"] or "") >= since
            and str(l["drop_day"] or "") < today.isoformat()]
    if not cand:
        return []
    ev = {}
    ids = [int(l["line_id"]) for l in cand]
    for i in range(0, len(ids), 400):
        part = ids[i:i + 400]
        for lid, kind, qty in con.execute("SELECT line_id, kind, qty FROM order_book_event WHERE line_id IN (%s)" % ",".join("?" * len(part)), part):
            ev.setdefault(int(lid), []).append((str(kind), float(qty or 0)))
    S = _s7()
    S.ensure(con)
    again = {str(r[0]) for r in con.execute("SELECT ref FROM order_s778_again")}
    held = S.hidden(con)
    out = []
    for l in sorted(cand, key=lambda x: (x["at"], x["line_id"])):
        arr = [e for e in ev.get(int(l["line_id"]), []) if e[0] in ARRIVALS]
        if not arr or any(k != "marg" for k, _q in arr):
            continue                                              # its arrival is not all in Marg yet: wait
        billed = sum(q for _k, q in arr)
        short = float(l["packs"] or 0) - billed
        if short <= 0:
            continue
        key = str(l["item_key"] or "")
        if any(str(x["item_key"] or "") == key and str(x["at"]) > str(l["at"]) for x in L):
            continue                                              # ordered again since (any dealer)
        if S.forms(con, l["item"], l["sn"]) & held:
            continue                                              # 'Ab nahi milta' / 'Stop it everywhere' holds it
        ref = "%d:%d" % (int(l["order_id"]), int(l["line_id"]))
        d = dict(line_id=int(l["line_id"]), order_id=int(l["order_id"]), sn=l["sn"], vendor=l["vendor"], item=l["item"], item_key=key,
                 day=l["day"], drop_day=l["drop_day"], packs=float(l["packs"] or 0), pack_size=int(l["pack_size"] or 1), came=billed,
                 short=int(math.ceil(short - 1e-9)), ref=ref, qty=0, unit="", packing="", rate_p=0)
        if ref in again:
            d["action"] = "done"
        else:
            e = engine_line(con, l["sn"], l["item"], today)
            if e and int(e.get("qty") or 0) > 0:
                d.update(action="order", qty=int(e["qty"]), unit=str(e.get("unit") or ""), pack_size=int(e.get("pack_size") or d["pack_size"] or 1),
                         packing=str(e.get("packing") or ""), rate_p=int(e.get("rate_p") or 0))
            else:
                d["action"] = "not_needed"
        out.append(d)
    return out


_ENGINE = {}


def engine_line(con, sn, item, today):
    """The order engine's line for this medicine of this dealer today (order_rules.plan -- the same quantity the system's order would
    carry: stock now, pace, the dealer's usual lot and cover cap), or None when the engine does not list it (not needed now)."""
    k = (sn, today.isoformat())
    if k not in _ENGINE:
        import order_rules as OR                                  # noqa: PLC0415 -- beside this file
        P = OR.plan(con, today, suppliers=[sn]) or {}
        _ENGINE[k] = [x for v in (P.get("vendors") or {}).values() for x in (v.get("lines") or [])]
    S = _s7()
    fs = S.forms(con, item, sn)
    for x in _ENGINE[k]:
        if S.norm(x.get("item")) in fs:
            return x
    return None


def run(con, now=None):
    """Writes the again rows plan() decides ('order'), each once. -> the rows written. Off or any fault: nothing."""
    if not on(con):
        return []
    mark = _s1494_mark(con, now)
    if mark is not None and _s1494_same(con, mark):
        return []                                                 # S1494: the engine has already answered for exactly these figures
    try:
        P = plan(con, None, now)
    except Exception as e:                                        # noqa: BLE001
        log("plan", e)
        return []
    S = _s7()
    done = []
    t = S.now_iso()
    for d in P:
        if d["action"] != "order":
            continue
        try:
            if con.execute("SELECT 1 FROM order_s778_again WHERE ref=?", (d["ref"],)).fetchone():
                continue
            cur = con.execute("INSERT INTO order_s778_again (supplier_norm, vendor, item, qty, pack_size, packing, rate_p, kind, ref, src_day, from_sn, at, by) "
                              "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                              (d["sn"], d["vendor"], d["item"], int(d["qty"]), int(d["pack_size"] or 1), d["packing"], int(d["rate_p"] or 0), "short", d["ref"],
                               d["day"], d["sn"], t, WHO))
            import order_sheet as OS                              # noqa: PLC0415
            OS.audit(con, WHO, "s778_again", cur.lastrowid, dict(kind="short", ref=d["ref"], item=d["item"], qty=int(d["qty"]), short=int(d["short"]),
                                                                  came=d["came"], packs=d["packs"], kit=KIT))
            con.commit()
            done.append(dict(d, again_id=cur.lastrowid))
        except Exception as e:                                    # noqa: BLE001
            log("write %s" % d["ref"], e)
            try:
                con.rollback()
            except sqlite3.Error:
                pass
            mark = None
    if mark is not None and not done:                             # a row written: the next pass looks once more
        _s1494_keep(con, mark, now)
    return done


# S1494 (19-Dec-2026, S718): the order engine is the heavy part (its plan for every dealer with a short line). Its answer depends on the day
# and on the tables below; the same figures get the same answer, so it is asked again only when one of them moved, or an hour has turned.
S1494_READS = ("marg_item_rename", "marg_item_rename_event", "med_name", "order_book_event", "order_book_line", "order_carry", "order_holiday",
               "order_item_rule", "order_proposal", "order_s778_again", "order_s778_na", "order_scan_tie", "order_supplier_rule", "preturn",
               "preturn_line", "purchase_bill", "purchase_export", "purchase_line", "purchase_order", "purchase_order_line", "purchase_scan_alias",
               "purchase_scan_link", "purchase_scan_state", "purchase_vendor_alias", "purchase_vendor_contact", "s454_scan_answer", "s736_decision",
               "s849_answer", "s923_scan_word", "setting", "stock_count", "stock_count_item", "stock_count_part", "stock_item_section", "stock_point",
               "stock_shelf_fix", "stock_snapshot", "stock_start_capture", "stock_voucher_entered", "stock_voucher_line", "stock_voucher_void")


def _s1494_mark(con, now=None):
    try:
        import os                                                 # noqa: PLC0415
        import order_due_book as DB                               # noqa: PLC0415
        import order_flow_due as FD                               # noqa: PLC0415
        import work_seen as W                                     # noqa: PLC0415
        now = now or dt.datetime.now()
        DB.book_at(con, now)                                      # a stale book: plan() says so, as before
        ac = sqlite3.connect("file:%s?mode=ro" % FD.s1494_scans_db(), uri=True, timeout=10)
        try:
            scans = W.tables(ac, FD.S1494_SCANS, None, "assets")
        finally:
            ac.close()
        sp = W.spine(os.environ.get("SPINE_DB") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "spine", "spine.db"))
        return "%s|%s|%s|%s" % (now.strftime("%Y-%m-%d %H"), W.finance(con, S1494_READS), scans, sp)
    except Exception as e:                                        # noqa: BLE001 -- not answered: the engine is asked, as before
        log("S1494 mark", e)
        return None


def _s1494_same(con, mark):
    try:
        import work_seen as W                                     # noqa: PLC0415
        return W.load(con, "order_short")[0] == mark
    except Exception as e:                                        # noqa: BLE001
        log("S1494 same", e)
        return False


def _s1494_keep(con, mark, now=None):
    try:
        import work_seen as W                                     # noqa: PLC0415
        W.save(con, "order_short", mark, None, (now or dt.datetime.now()).strftime("%Y-%m-%d %H:%M:%S"))
    except Exception as e:                                        # noqa: BLE001
        log("S1494 keep", e)


def recent(con, lo, hi):
    """The again rows this kit wrote between lo and hi (dates), with the order line they came from."""
    try:
        return [dict(r) for r in _rows(con, "SELECT a.*, l.packs AS o_packs FROM order_s778_again a LEFT JOIN purchase_order_line l "
                                            "ON l.id = CAST(substr(a.ref, instr(a.ref, ':') + 1) AS INTEGER) WHERE a.by=? AND substr(a.at,1,10) BETWEEN ? AND ? "
                                            "ORDER BY a.at, a.id", (WHO, lo, hi))]
    except sqlite3.Error:
        return []


def _rows(con, q, args):
    rf = con.row_factory
    con.row_factory = sqlite3.Row
    try:
        return con.execute(q, args).fetchall()
    finally:
        con.row_factory = rf


def main(argv):
    db = argv[argv.index("--db") + 1] if "--db" in argv else "finance.db"
    con = sqlite3.connect(db, timeout=30)
    try:
        if "plan" in argv:
            for d in plan(con):
                print("%-10s o%s l%s %s %s: %g of %g came, %d short; engine %s" % (d["action"], d["order_id"], d["line_id"], d["sn"][:18], d["item"][:24], d["came"],
                                                                               d["packs"], d["short"], d["qty"]))
        else:
            print("written:", len(run(con)))
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))



# ---- S1559_DELIVERY_SETTLE (23-Dec-2026, Sanjeevni S751; plan V2 kit 9; his "Yes, build" 07:01 IST on the mock-up
#      https://claude.ai/artifact/5mUMZ4vTxdujqrPs6dnTMa, Devanagari v2) --------------------------------------------------------------------
#  When a dealer's window is over and a medicine came short or not at all, the system settles it (F-2364; S752's six medicines):
#   (1) A PLAIN TYPING ERROR closes by itself, no re-order: the line asked look.times (3) times the medicine's usual order or more (the
#       median of its earlier order lines), and what came is at least half its usual purchase (the median of its earlier Marg bills).
#       OLMETIME H 20: 50 asked, usual 10, 6 came, usual bill 2 -> 'typo'.
#   (2) A LINE NOT SUPPLIED AT ALL now joins S1179: the order engine decides, as for a short line -- order again at once on that dealer's
#       card ('order', the same again row, by system:short) or 'not_needed'. Only drops on or after settle.since.
#   (3) THE SAME DEALER MISSED IT TWICE RUNNING (this line and the one before it of the same dealer and medicine, nothing came): no
#       automatic re-order -- Darpan is asked on his order tab, two buttons: फिर मंगाओ (an again row by his login, the engine's quantity,
#       else the line's own) or अभी नहीं (closed). No automatic switch of dealer (his 07-Dec 18:29).
#  Every decision of run() is kept in order_short_settle (one row per order line, ref 'order:line'); the pages read that table, never the
#  engine. Readers: asks(con) (Darpan's box), words_hi(con, line_ids) (the after-OK card's '→' lines), settled(con, days) (his page).
#  Switch: setting settle.on (1). 0 = order_short exactly as S1179 left it. Any fault: S1179's answer.
#  No phone number, no patient detail is read or printed here.
import re                                                     # noqa: E402 -- S1559

KIT_S1559 = "S1559_DELIVERY_SETTLE"
S1559_DDL = (
    "CREATE TABLE IF NOT EXISTS order_short_settle (ref TEXT PRIMARY KEY, line_id INTEGER NOT NULL, order_id INTEGER, sn TEXT, vendor TEXT,"
    " item TEXT, day TEXT, drop_day TEXT, packs REAL, came REAL, pack_size INTEGER, kind TEXT NOT NULL, qty INTEGER, n_miss INTEGER,"
    " miss_since TEXT, usual_order REAL, usual_came REAL, at TEXT NOT NULL, answer TEXT, answer_by TEXT, answer_at TEXT)",
    "CREATE INDEX IF NOT EXISTS ix_order_short_settle_line ON order_short_settle (line_id)",
)
S1559_DEFAULTS = (
    ("settle.on", "1", "S1559: a line come short or not at all is settled by the system (typing error closed, not supplied re-ordered by the "
                       "engine, a second miss asked of Darpan) (1); 0 = as S1179 left it"),
    ("settle.since", "2026-12-01", "S1559: lines not supplied whose window ended on or after this day are settled (S752's six included)"),
)
S1559_FINAL = ("again", "typo", "asked_again", "asked_no")
S1559_HI_DAY = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
S1559_MON = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_S1559_LAST = {"plan": None}


def s1559_ensure(con):
    """The table and the two settings; writes (and commits) only when one is missing -- a reader never holds a write open."""
    try:
        t = con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='order_short_settle'").fetchone()
        n = con.execute("SELECT COUNT(*) FROM setting WHERE key IN ('settle.on','settle.since')").fetchone()[0]
        if t and int(n) == 2:
            return
    except sqlite3.Error:
        pass
    for q in S1559_DDL:
        con.execute(q)
    for k, v, note in S1559_DEFAULTS:
        try:
            con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, note))
        except sqlite3.Error:
            con.execute("INSERT OR IGNORE INTO setting (key, value) VALUES (?,?)", (k, v))
    con.commit()


def s1559_on(con):
    try:
        return on(con) and setting(con, "settle.on", "1").strip() == "1"
    except Exception:                                             # noqa: BLE001
        return False


def day_name(iso):
    """'Fri 13-Nov' from an ISO day (the weekday in English everywhere, his 01-Dec rule)."""
    s = str(iso or "")[:10]
    try:
        d = dt.date(int(s[:4]), int(s[5:7]), int(s[8:10]))
    except (TypeError, ValueError):
        return s
    return "%s %02d-%s" % (S1559_HI_DAY[d.weekday()], d.day, S1559_MON[d.month - 1])


def _s1559_med(v):
    v = sorted(float(x) for x in v)
    if not v:
        return None
    n = len(v)
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2.0


def _s1559_hist(L):
    by = {}
    for x in L:
        by.setdefault((str(x["sn"] or ""), str(x["item_key"] or "")), []).append(x)
    for v in by.values():
        v.sort(key=lambda x: (str(x["at"] or ""), int(x["line_id"])))
    return by


def _s1559_typo(con, H, d, times):
    """(usual_order, usual_came) when line d reads as a typing error, else None."""
    ls = H.get((str(d["sn"] or ""), str(d.get("item_key") or "")), [])
    before = [x for x in ls if (str(x["at"] or ""), int(x["line_id"])) < (str(d.get("at") or ""), int(d["line_id"]))][-6:]
    uo = _s1559_med([float(x["packs"] or 0) for x in before if float(x["packs"] or 0) > 0])
    bills = [float(r[0] or 0) for r in con.execute(
        "SELECT qty FROM order_book_event WHERE kind='marg' AND sn=? AND line_id IN (%s) ORDER BY at" % (",".join("?" * len(before)) or "NULL"),
        [d["sn"]] + [int(x["line_id"]) for x in before]) if float(r[0] or 0) > 0] if before else []
    uc = _s1559_med(bills[-6:])
    if uo is None or uc is None:
        return None
    if float(d["packs"]) >= times * uo and float(d["came"]) >= 0.5 * uc and float(d["came"]) > 0:
        return (uo, uc)
    return None


def _s1559_misses(H, l):
    """(n, since_day): this line and the lines just before it of the same dealer and medicine, in a row, with nothing come."""
    ls = H.get((str(l["sn"] or ""), str(l["item_key"] or "")), [])
    me = (str(l["at"] or ""), int(l["line_id"]))
    prev = [x for x in ls if (str(x["at"] or ""), int(x["line_id"])) <= me]
    n, since = 0, str(l["day"] or "")
    for x in reversed(prev):
        if float(x["came_packs"] or 0) > 0 or str(x["state"]) != "dropped" or str(x["reason"] or "").startswith("order cancelled"):
            break
        n += 1
        since = str(x["day"] or since)
    return n, since


def _s1559_plan(con, base, today=None, now=None):
    import order_book as OB                                       # noqa: PLC0415
    now = now or dt.datetime.now()
    today = today or now.date()
    s1559_ensure(con)
    since = (setting(con, "settle.since", "") or setting(con, "short.since", "")).strip()[:10]
    if len(since) != 10:
        return base
    times = max(2, int(float(setting(con, "look.times", "3") or 3)))
    L = [dict(x) for x in OB.lines(con)]
    H = _s1559_hist(L)
    byline = {int(x["line_id"]): x for x in L}
    out = []
    for d in base:                                                # (1) S1179's short lines: a plain typing error closes
        d = dict(d)
        lx = byline.get(int(d["line_id"]))
        if lx is not None:
            d["at"] = lx["at"]
        if d.get("action") in ("order", "not_needed"):
            t = _s1559_typo(con, H, d, times)
            if t:
                d.update(action="typo", usual_order=t[0], usual_came=t[1])
        out.append(d)
    seen = {int(d["line_id"]) for d in out}
    S = _s7()
    S.ensure(con)
    again = {str(r[0]) for r in con.execute("SELECT ref FROM order_s778_again")}
    held = S.hidden(con)
    ans = {str(r[0]): str(r[1]) for r in con.execute("SELECT ref, answer FROM order_short_settle WHERE answer IS NOT NULL")}
    for l in sorted(L, key=lambda x: (str(x["at"] or ""), int(x["line_id"]))):   # (2) and (3) the lines not supplied at all
        if int(l["line_id"]) in seen or str(l["state"]) != "dropped" or not str(l["reason"] or "").startswith("not supplied -- dropped"):
            continue
        if float(l["came_packs"] or 0) > 0 or not (since <= str(l["drop_day"] or "") < today.isoformat()):
            continue
        key = str(l["item_key"] or "")
        if any(str(x["item_key"] or "") == key and str(x["at"]) > str(l["at"]) for x in L):
            continue                                              # ordered again since (any dealer)
        if S.forms(con, l["item"], l["sn"]) & held:
            continue                                              # 'Ab nahi milta' / 'Stop it everywhere' holds it
        ref = "%d:%d" % (int(l["order_id"]), int(l["line_id"]))
        n, ms = _s1559_misses(H, l)
        d = dict(line_id=int(l["line_id"]), order_id=int(l["order_id"]), sn=l["sn"], vendor=l["vendor"], item=l["item"], item_key=key,
                 day=l["day"], at=l["at"], drop_day=l["drop_day"], packs=float(l["packs"] or 0), pack_size=int(l["pack_size"] or 1), came=0.0,
                 short=int(math.ceil(float(l["packs"] or 0) - 1e-9)), ref=ref, qty=0, unit="", packing="", rate_p=0, n_miss=n, miss_since=ms)
        if ref in again:
            d["action"] = "done"
        elif ref in ans:
            d["action"] = "asked_" + ans[ref]
        elif n >= 2:
            d["action"] = "ask"
        else:
            e = engine_line(con, l["sn"], l["item"], today)
            if e and int(e.get("qty") or 0) > 0:
                d.update(action="order", qty=int(e["qty"]), unit=str(e.get("unit") or ""), pack_size=int(e.get("pack_size") or d["pack_size"] or 1),
                         packing=str(e.get("packing") or ""), rate_p=int(e.get("rate_p") or 0))
            else:
                d["action"] = "not_needed"
        out.append(d)
    return out


_plan_before_s1559 = _plan


def _plan(con, today=None, now=None):                             # noqa: F811 -- S1559
    base = _plan_before_s1559(con, today, now)
    if not s1559_on(con):
        return base
    try:
        out = _s1559_plan(con, base, today, now)
    except Exception as e:                                        # noqa: BLE001 -- S1179's answer
        log("S1559 plan", e)
        return base
    _S1559_LAST["plan"] = out
    return out


def _s1559_record(con, P):
    """Keep every decision of this pass (no row is changed once final: again, typo, an answer)."""
    S = _s7()
    t = S.now_iso()
    again = {str(r[0]): (int(r[1] or 0), str(r[2] or "")) for r in con.execute("SELECT ref, qty, by FROM order_s778_again")}
    have = {str(r[0]): str(r[1]) for r in con.execute("SELECT ref, kind FROM order_short_settle")}
    for d in P:
        a = str(d.get("action") or "")
        kind = {"order": "again", "done": "again", "typo": "typo", "not_needed": "not_needed", "ask": "ask",
                "asked_again": "asked_again", "asked_no": "asked_no"}.get(a)
        if not kind:
            continue
        ref = str(d["ref"])
        if have.get(ref) in S1559_FINAL or have.get(ref) == kind:
            continue
        if kind == "again" and ref not in again:
            continue                                              # the write did not happen: decided again next pass
        qty = again.get(ref, (int(d.get("qty") or 0), ""))[0]
        con.execute("INSERT INTO order_short_settle (ref, line_id, order_id, sn, vendor, item, day, drop_day, packs, came, pack_size, kind, qty,"
                    " n_miss, miss_since, usual_order, usual_came, at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(ref) DO UPDATE SET"
                    " kind=excluded.kind, qty=excluded.qty, n_miss=excluded.n_miss, miss_since=excluded.miss_since, at=excluded.at",
                    (ref, int(d["line_id"]), int(d["order_id"]), d["sn"], d["vendor"], d["item"], d.get("day"), d.get("drop_day"),
                     float(d.get("packs") or 0), float(d.get("came") or 0), int(d.get("pack_size") or 1), kind, qty, d.get("n_miss"),
                     d.get("miss_since"), d.get("usual_order"), d.get("usual_came"), t))
    con.commit()


_run_before_s1559 = run


def run(con, now=None):                                           # noqa: F811 -- S1559
    _S1559_LAST["plan"] = None
    done = _run_before_s1559(con, now)
    P = _S1559_LAST["plan"]
    if P is not None and s1559_on(con):
        try:
            _s1559_record(con, P)
        except Exception as e:                                    # noqa: BLE001
            log("S1559 record", e)
            try:
                con.rollback()
            except sqlite3.Error:
                pass
    return done


def _s1559_qty_hi(q, ps):
    try:
        import darpan_book as DB                                  # noqa: PLC0415
        return DB.packs_text(float(q) * max(1, int(ps or 1)), max(1, int(ps or 1)))
    except Exception:                                             # noqa: BLE001
        return str(int(q))


def answer(con, who, ref, do, now=None):
    """Darpan's answer to an 'ask' row: do 'again' (फिर मंगाओ) or 'no' (अभी नहीं). -> (body, status). Commits."""
    if not s1559_on(con):
        return dict(ok=False, error="off", message="यह अभी बंद है"), 409
    s1559_ensure(con)
    r = con.execute("SELECT ref, line_id, sn, vendor, item, packs, pack_size, kind, answer, day FROM order_short_settle WHERE ref=?", (str(ref),)).fetchone()
    if r and r[8]:
        return dict(ok=True, ref=r[0], answer=r[8], already=True), 200
    if not r or r[7] != "ask":
        return dict(ok=False, error="not_ask", message="यह दवा सवाल वाली सूची में नहीं है"), 409
    if do not in ("again", "no"):
        return dict(ok=False, error="bad_do", message="?"), 400
    S = _s7()
    t = S.now_iso()
    now = now or dt.datetime.now()
    qty, ps = 0, int(r[6] or 1)
    if do == "again":
        try:
            e = engine_line(con, r[2], r[4], now.date())
        except Exception as ex:                                   # noqa: BLE001 -- the line's own quantity
            log("S1559 engine", ex)
            e = None
        if e and int(e.get("qty") or 0) > 0:
            qty, ps = int(e["qty"]), int(e.get("pack_size") or ps)
            packing, rate = str(e.get("packing") or ""), int(e.get("rate_p") or 0)
        else:
            qty, packing, rate = int(math.ceil(float(r[5] or 0) - 1e-9)), "", 0
        if not con.execute("SELECT 1 FROM order_s778_again WHERE ref=?", (r[0],)).fetchone():
            cur = con.execute("INSERT INTO order_s778_again (supplier_norm, vendor, item, qty, pack_size, packing, rate_p, kind, ref, src_day, from_sn, at, by) "
                              "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (r[2], r[3], r[4], qty, ps, packing, rate, "short", r[0], r[9], r[2], t, who))
            import order_sheet as OSH                             # noqa: PLC0415
            OSH.audit(con, who, "s778_again", cur.lastrowid, dict(kind="short", ref=r[0], item=r[4], qty=qty, answer="again", kit=KIT_S1559))
    con.execute("UPDATE order_short_settle SET answer=?, answer_by=?, answer_at=?, kind=?, qty=? WHERE ref=?",
                (do, who, t, "asked_" + do, qty, r[0]))
    con.commit()
    return dict(ok=True, ref=r[0], answer=do, qty=qty, qty_text=_s1559_qty_hi(qty, ps) if qty else ""), 200


def _s1559_rows(con, q, args=()):
    rf = con.row_factory
    con.row_factory = sqlite3.Row
    try:
        return [dict(x) for x in con.execute(q, args)]
    finally:
        con.row_factory = rf


def asks(con, today=None):
    """Darpan's box: the open questions and today's answers. [dict(ref, item, vendor, n_miss, since, stock, answer, text)]"""
    if not s1559_on(con):
        return []
    s1559_ensure(con)
    if today is None:
        import order_sheet as OSH                                 # noqa: PLC0415
        today = OSH.today()
    ti = str(today)[:10]
    rows = _s1559_rows(con, "SELECT * FROM order_short_settle WHERE kind='ask' OR (answer IS NOT NULL AND substr(answer_at,1,10)=?) "
                            "ORDER BY day, line_id", (ti,))
    if not rows:
        return []
    stock = {}
    try:
        import darpan_book as DB                                  # noqa: PLC0415
        F = DB.Facts(con, dt.date.fromisoformat(ti), wait=True)
        for r in rows:
            try:
                stock[r["ref"]] = str((F.of(r["item"], int(r["pack_size"] or 1)) or {}).get("stock") or "")
            except Exception:                                     # noqa: BLE001
                stock[r["ref"]] = ""
    except Exception as e:                                        # noqa: BLE001
        log("S1559 stock", e)
    try:
        import order_d1053 as D                                   # noqa: PLC0415
        short_name = D.short
    except Exception:                                             # noqa: BLE001
        short_name = lambda v: str(v or "").split(" ")[0].title()  # noqa: E731
    out = []
    for r in rows:
        v = short_name(r["vendor"])
        txt = ""
        if r["answer"] == "again":
            txt = "%s के अगले order में · %s" % (v, _s1559_qty_hi(r["qty"] or 0, r["pack_size"]))
        elif r["answer"] == "no":
            txt = "बंद · अब नहीं मंगेगी"
        out.append(dict(ref=r["ref"], item=r["item"], vendor=v, n_miss=int(r["n_miss"] or 0), since=day_name(r["miss_since"]),
                        stock=stock.get(r["ref"], ""), answer=r["answer"] or "", text=txt))
    return out


def words_hi(con, line_ids):
    """{line_id: '→ ...'} for the after-OK card's short and missing lines, in Devanagari (his 07:01 rule)."""
    if not s1559_on(con) or not line_ids:
        return {}
    s1559_ensure(con)
    ids = [int(x) for x in line_ids]
    out = {}
    q = ",".join("?" * len(ids))
    for r in _s1559_rows(con, "SELECT * FROM order_short_settle WHERE line_id IN (%s)" % q, ids):
        k, qt = r["kind"], _s1559_qty_hi(r["qty"] or 0, r["pack_size"])
        w = {"again": "फिर मंगाई: %s" % qt, "asked_again": "फिर मंगाई: %s" % qt, "typo": "इतना ही चाहिए था · बंद",
             "not_needed": "अभी ज़रूरत नहीं · बंद", "ask": "आपका जवाब चाहिए", "asked_no": "बंद · अब नहीं मंगेगी"}.get(k)
        if w:
            if k in ("again", "asked_again"):
                a = con.execute("SELECT at FROM order_s778_again WHERE ref=?", (r["ref"],)).fetchone()
                if a and a[0]:
                    w += " · " + day_name(a[0])
            out[int(r["line_id"])] = "→ " + w
    for r in _s1559_rows(con, "SELECT line_id, reason FROM order_book_line WHERE line_id IN (%s)" % q, ids):
        lid = int(r["line_id"])
        m = re.match(r".*ordered again (\d\d)-(\d\d) \(order (\d+)\)", str(r["reason"] or ""))
        if lid not in out and m:
            o = con.execute("SELECT created_at FROM purchase_order WHERE id=?", (int(m.group(3)),)).fetchone()
            out[lid] = "→ फिर मंगाई · " + (day_name(o[0]) if o and o[0] else "%s-%s" % (m.group(1), m.group(2)))
    return out


def settled(con, days=30, today=None):
    """His page: every line come short or not at all whose window ended in the last `days` days, with what happened, in English."""
    if today is None:
        import order_sheet as OSH                                 # noqa: PLC0415
        today = OSH.today()
    lo = (today - dt.timedelta(days=days)).isoformat()
    s1559_ensure(con)
    since = (setting(con, "settle.since", "") or "").strip()[:10]
    if len(since) == 10 and since > lo:
        lo = since                                                # the list begins where the settling began
    st = {str(r["ref"]): r for r in _s1559_rows(con, "SELECT * FROM order_short_settle")}
    ag = {str(r["ref"]): r for r in _s1559_rows(con, "SELECT ref, qty, pack_size, at, by, done_order_id FROM order_s778_again WHERE kind='short'")}
    L = _s1559_rows(con, "SELECT * FROM order_book_line WHERE state NOT IN ('came','on_the_way','still_to_come') AND came_packs < packs "
                         "AND drop_day >= ? AND drop_day < ? ORDER BY drop_day DESC, vendor, item", (lo, today.isoformat()))
    try:
        import order_d1053 as D                                   # noqa: PLC0415
        short_name = D.short
    except Exception:                                             # noqa: BLE001
        short_name = lambda v: str(v or "").split(" ")[0].title()  # noqa: E731
    out = []
    for l in L:
        ref = "%d:%d" % (int(l["order_id"]), int(l["line_id"]))
        s, a = st.get(ref), ag.get(ref)
        ps = int(l["pack_size"] or 1)
        v = short_name(l["vendor"])
        rs = str(l["reason"] or "")
        tag, words = "", ""
        if s is not None and s["kind"] == "ask":
            tag, words = "With Darpan", "Missed %d orders running (since %s)" % (int(s["n_miss"] or 0), day_name(s["miss_since"]))
        elif s is not None and s["kind"] == "asked_no":
            tag, words = "Closed", "Darpan: not now (%s)" % day_name(s["answer_at"])
        elif a is not None:
            who = "Darpan" if str(a["by"]) != WHO else "the system"
            tag, words = "Ordered again", "By %s: %s on %s's card, %s" % (who, _s1559_qty_hi(a["qty"], a["pack_size"] or ps), v, day_name(a["at"]))
            if a["done_order_id"]:
                words += " (order %s)" % a["done_order_id"]
        elif s is not None and s["kind"] == "typo":
            tag, words = "Closed", "A typing error on the sheet: the usual order is %g, and %g came" % (float(s["usual_order"] or 0), float(l["came_packs"] or 0))
        elif s is not None and s["kind"] == "not_needed":
            tag, words = "Closed", "Not needed now: the stock covers the sale pace"
        elif re.match(r".*ordered again (\d\d)-(\d\d) \(order (\d+)\)", rs):
            m = re.match(r".*ordered again (\d\d)-(\d\d) \(order (\d+)\)", rs)
            o = con.execute("SELECT created_at FROM purchase_order WHERE id=?", (int(m.group(3)),)).fetchone()
            tag, words = "Ordered again", "On order %s, %s" % (m.group(3), day_name(o[0]) if o and o[0] else "%s-%s" % (m.group(1), m.group(2)))
        elif str(l["state"]) == "out_of_stock":
            tag, words = "Dealer has none", re.sub(r"^.*?dealer has none", "The dealer has none", rs)
        elif rs.startswith("order cancelled"):
            continue
        elif rs.startswith("never came"):                         # S1599 (F-2398 a): closed by his own 'never came', never a pass's case
            m = re.search(r"your word (\d\d)-(\d\d)", rs)
            wd = ""
            if m:
                y = int(str(l["day"] or "2026")[:4])
                y += 1 if int(m.group(2)) < int(str(l["day"] or "0000-12")[5:7] or 12) else 0
                wd = " (%s)" % day_name("%04d-%s-%s" % (y, m.group(2), m.group(1)))
            tag, words = "Closed", "Never came: your word" + wd
        else:
            tag, words = "Waiting", "Not decided yet: the dealer's bill is not yet all in Marg"
        out.append(dict(item=l["item"], vendor=v, day=day_name(l["day"]), packs=float(l["packs"] or 0), came=float(l["came_packs"] or 0),
                        tag=tag, words=words))
    return out
# ---- S1559 end ----------------------------------------------------------------------------------------------------------------------------
