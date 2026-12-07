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
    return done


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
