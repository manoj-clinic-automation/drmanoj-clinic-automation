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
