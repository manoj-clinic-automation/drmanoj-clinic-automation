#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  order_judge.py  ·  v1.0  ·  kit S1057_TRACKER_JUDGE  ·  Session 596 (Sanjeevni)  ·  02-Dec-2026
#  K1a of S594_PURCHASE_PAGES_FINAL_PLAN (D1214, D1218; F-1919, F-1923): THE ORDER TRACKER'S OWN JUDGEMENT.
#
#  order_flow.groups() -- the one reading every purchase page shares (his Purchase orders, reception's strip, Darpan's tab, the Hub's
#  Needs-you line) -- passes order_track.light_all's rows through judge() before it groups them. judge() READS ONLY: it never writes,
#  and it never touches stock_figure.carried(), porders.detect_supplies or the stock of record (the line's Marg answer stays where it is;
#  this layer only decides what the flow SAYS about a line).
#
#  The seven rules (the plan's words; rule 3 his 'yes', D1218):
#   (1)+(2) a dealer's bill dated on or after the order day that carries the medicine closes the open line -- "came later, on bill N · dd-mm"
#           (the newest open line and every earlier one of that medicine from that dealer; a missing tap never freezes it -- rule 4).
#   (3)     ANOTHER dealer's bill closes it only within order.judge_other_days (7) of the order day -- "came from X instead, bill N · dd-mm".
#   (5)     an order whose own scan is tied but not yet linked to a Marg bill WAITS -- "arrived — Marg will confirm" -- and takes no bill
#           dated before its own day.
#   (6)     an order with no arrival (no tap, no tied scan) is never "in Marg" by a bill dated before its own day.
#   (7)     a line still short / out of stock whose stock lasts past the dealer's cover days reads "not needed now — S on the shelf,
#           about D days" (stock = the stock of record's expected figure, pace = the morning engine's own rate -- order_sheetcheck's
#           readers, no second reader). The flag rides the line; order_flow applies it after its own settling.
#  Fail-soft everywhere: any fault returns the rows untouched (the page then reads as before).
# =============================================================================
import datetime as dt
import sqlite3
import sys

VERSION = "1.1"
KIT = "S1057_TRACKER_JUDGE"
KIT_S1058 = "S1058_SCAN_TIES"
OTHER_DAYS = 7
MSG_VIAS = ("whatsapp",)                                         # rule 6: the dealer was asked on the order day by a message


def log(where, e):
    try:
        print("order_judge %s: %r" % (where, e), file=sys.stderr)
    except Exception:                                             # noqa: BLE001
        pass


def _s7():
    import order_s778                                             # noqa: PLC0415
    return order_s778


def _ot():
    import order_track                                            # noqa: PLC0415
    return order_track


def ddmm(iso):
    s = str(iso or "")[:10]
    return "%s-%s" % (s[8:10], s[5:7]) if len(s) == 10 else s


def _int_setting(con, key, dflt):
    try:
        r = con.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return int(r[0]) if r and str(r[0]).strip() else dflt
    except (sqlite3.Error, ValueError, TypeError):
        return dflt


def _bills(con):
    """{norm(item): [(date, bill_no, supplier_norm, supplier)]} of Marg's purchase lines, one row per bill and item (exports repeat rows)."""
    S7 = _s7()
    out, seen = {}, set()
    for sn, bno, bd, item in con.execute("SELECT supplier_norm, bill_no, bill_date, item FROM purchase_line "
                                              "WHERE COALESCE(direction,'PURCHASE')='PURCHASE' AND COALESCE(bill_date,'')<>''"):
        k = S7.norm(item)
        key = (k, sn, str(bno))
        if key in seen:
            continue
        seen.add(key)
        out.setdefault(k, []).append((str(bd)[:10], str(bno), sn or "", sn or ""))
    for v in out.values():
        v.sort()
    return out


def _sup_names(con):
    try:
        return {r[0]: (r[1] or r[0]) for r in con.execute("SELECT supplier_norm, MAX(supplier) FROM purchase_bill GROUP BY supplier_norm")}
    except sqlite3.Error:
        return {}


def _linked(con):
    try:
        return {int(r[0]) for r in con.execute("SELECT asset_bill_id FROM purchase_scan_link")}
    except sqlite3.Error:
        return set()


def _own_tie(s):
    for x in s.get("scans") or []:
        if x.get("via") == "tie":
            return x
    return None


def _tapped(x, raw):
    return (raw.get("supplied") is not None or int(raw.get("missing") or 0) == 1) and str(raw.get("arrived_by") or "") != "marg"


def _uncredit(con, s, raw_lines, why):
    """Rules 5 / 6: the lines Marg credited from a bill dated BEFORE the order's day lose that credit; each re-judged as the light half
    judges an order with no bill (the tap, else awaiting / open)."""
    day = s["day"]
    raw = {int(l["id"]): l for l in raw_lines}
    back = set()
    for x in s["lines"]:
        r = raw.get(int(x["id"])) or {}
        bd = str(r.get("billed_date") or "")[:10]
        if x.get("how") == "marg" and x.get("bill") and bd and bd < day:
            back.add(int(x["id"]))
    if not back:
        return False
    own_left = [x for x in s["lines"] if x.get("how") == "marg" and x.get("bill") and int(x["id"]) not in back]
    if own_left:
        return False                                              # a bill of its own day or later answers it: Marg's word stands
    any_tap = any(_tapped(x, raw.get(int(x["id"])) or {}) for x in s["lines"])
    person = _ot().is_person(s.get("received_by"))
    if why == "none" and (any_tap or person or str(s.get("via") or "") not in MSG_VIAS):
        return False                                              # rule 6: a MESSAGE order with NO arrival only -- a call / paper order is
                                                                  # often written after the goods came (rule (c) is right for it)
    arrived = bool(any_tap or person or (why == "tie"))
    for x in s["lines"]:
        if x.get("how") != "marg" or x.get("state") == "settled":
            continue
        r = raw.get(int(x["id"])) or {}
        x.update(came=0, short=0, bill="", how="", reason="", short_text="")
        x["notes"] = [n for n in (x.get("notes") or []) if n and n[0] not in ("two_orders", "units")]
        if _tapped(x, r):
            x["how"] = "tap"
            packs = int(x.get("packs") or 0)
            if int(r.get("missing") or 0):
                x.update(state="short", short=packs, reason="tapped_missing")
            elif int(r.get("supplied") or 0) >= packs:
                x.update(state="came", came=int(r["supplied"]))
            else:
                x.update(state="part", came=int(r.get("supplied") or 0), short=packs - int(r.get("supplied") or 0))
        else:
            x["state"] = "open" if (any_tap or not arrived) else "awaiting"
            if x["state"] == "awaiting":
                x["judge"] = "arrived — Marg will confirm"
        if x.get("short"):
            try:
                x["short_text"] = _ot()._qw(con, x["short"], x.get("pack_size") or 1, x["item"])
            except Exception:                                     # noqa: BLE001
                x["short_text"] = str(x["short"])
    removed = {r.get("billed_bill_no") for i, r in raw.items() if i in back}
    s["scans"] = [sc for sc in (s.get("scans") or []) if not (sc.get("via") == "bill" and sc.get("bill") in removed)]
    s["bills"] = sorted({x["bill"] for x in s["lines"] if x.get("bill")})
    s["in_marg"] = any(x.get("how") in ("marg", "other") for x in s["lines"])
    s["arrived"] = arrived or bool(s["scans"]) or s["in_marg"]
    if not s["arrived"]:
        s["arrived_at"], s["arrived_how"] = None, ""
    elif s.get("arrived_how") == "marg":
        s["arrived_how"] = "scan" if s["scans"] else ("tap" if s.get("tap_at") else "")
    s["judged"] = "rule5" if why == "tie" else "rule6"
    return True


def _close_by_bill(s, x, bills, names, sup_names, other_days):
    """Rules 1-4: a short / part line closes when a bill carries the medicine -- its own dealer's dated on or after the order day, or
    another dealer's within other_days of it; never the bill that already answered the line (its part). Writes x['came_later'] (the words);
    order_flow applies them only to a line its own settling left short / part / out of stock. -> True when found."""
    day = s["day"]
    try:
        last_other = (dt.date.fromisoformat(day) + dt.timedelta(days=other_days)).isoformat()
    except ValueError:
        return False
    own, other = None, None
    for k in names:
        for bd, bno, sn, sup in bills.get(k, ()):
            if bd < day or (sn == s["sn"] and bno == str(x.get("bill") or "")):
                continue
            if sn == s["sn"]:
                if own is None or (bd, bno) < own[:2]:
                    own = (bd, bno, sn, sup)
            elif bd <= last_other and (other is None or (bd, bno) < other[:2]):
                other = (bd, bno, sn, sup)
    if own is not None:
        x["came_later"] = "came later, on bill %s · %s" % (own[1], ddmm(own[0]))
        return True
    if other is not None:
        nm = sup_names.get(other[2]) or other[3] or other[2]
        x["came_later"] = "came from %s instead, bill %s · %s" % (_ot().short_name(nm), other[1], ddmm(other[0]))
        return True
    return False


def _strips(units, pack):
    try:
        u, p = int(round(float(units))), int(pack or 1)
    except (TypeError, ValueError):
        return str(units)
    if p <= 1:
        return "%d pc%s" % (u, "" if u == 1 else "s")
    a, b = divmod(u, p)
    return ("%d:%d strips" % (a, b)) if b else ("%d strip%s" % (a, "" if a == 1 else "s"))


def _not_needed(con, cands, now, pace_fn=None, record=None):
    """Rule 7. cands: [(s, x)] still short / part. Sets x['not_needed'] where the stock lasts past the dealer's cover days."""
    if not cands:
        return
    try:
        import order_sheetcheck as SC                             # noqa: PLC0415 -- the S1033 readers: the record and the engine's rate
        import order_rules as OR                                  # noqa: PLC0415
    except Exception as e:                                        # noqa: BLE001
        log("import", e)
        return
    rec = SC._record(con) if record is None else record
    items = sorted({x["item"] for _s, x in cands})
    try:
        pace = (pace_fn or (lambda its: SC._pace(con, its, now.date())))(items)
    except Exception as e:                                        # noqa: BLE001
        log("pace", e)
        return
    rules = {}
    for s, x in cands:
        k = SC.norm(x["item"])
        rr = rec.get(k) if isinstance(rec, dict) else None
        exp = SC._expected(rr) if isinstance(rr, dict) else None
        p = pace.get(k) if isinstance(pace, dict) else None
        per_day = float(p["rate_per_day"]) if p and p.get("rate_per_day") is not None else None
        if exp is None or per_day is None or per_day <= 0:
            continue
        r = rules.get(s["sn"])
        if r is None:
            try:
                r = OR.rule_for(con, s["sn"]) or {}
            except Exception:                                     # noqa: BLE001
                r = {}
            rules[s["sn"]] = r
        if not r or r.get("_default") or int(r.get("paused") or 0):
            continue
        try:
            cov = int(OR.cover_days(con, r, single_source=False))
        except Exception as e:                                    # noqa: BLE001
            log("cover", e)
            continue
        dl = OR.days_left(exp, per_day)
        if dl is not None and dl > cov:
            pack = int(rr.get("pack") or x.get("pack_size") or 1)
            x["not_needed"] = "not needed now — %s on the shelf, about %d days" % (_strips(exp, pack), dl)


def judge(con, rows, now, pace_fn=None, record=None, assets=None):
    """The rows of order_track.light_all, judged (rules 1-7). Returns the same list (the dicts changed in place). Fail-soft."""
    if not rows:
        return rows
    try:
        con.row_factory = sqlite3.Row
        ids = [int(s["id"]) for s in rows]
        raw = {}
        for i in range(0, len(ids), 400):
            part = ids[i:i + 400]
            for l in con.execute("SELECT * FROM purchase_order_line WHERE order_id IN (%s)" % ",".join("?" * len(part)), part):
                raw.setdefault(int(l["order_id"]), []).append(dict(l))
        linked = _linked(con)
        bills = _bills(con)
        sup_names = _sup_names(con)
        other_days = _int_setting(con, "order.judge_other_days", OTHER_DAYS)
        S7 = _s7()
        cands = []
        for s in rows:
            try:
                rl = raw.get(int(s["id"]), [])
                tie = _own_tie(s)
                if tie is not None and int(tie.get("scan") or 0) not in linked:
                    _uncredit(con, s, rl, "tie")                  # rule 5
                elif tie is None:
                    _uncredit(con, s, rl, "none")                 # rule 6 (an order with a tap keeps its arrival; only the old bill goes)
                if not s.get("arrived"):
                    continue                                      # not arrived: on the way / late -- the bills never answer it here
                for x in s["lines"]:
                    if x.get("state") not in ("short", "part"):
                        continue
                    names = set(S7.forms(con, x["item"], s["sn"])) | {S7.norm(x["item"])}
                    if not _close_by_bill(s, x, bills, names, sup_names, other_days) and s.get("in_marg"):
                        cands.append((s, x))                      # rule 7 on a line Marg's bill left short (the still-missing family)
            except Exception as e:                                # noqa: BLE001 -- one order's fault never stops the rest
                log("order %s" % s.get("id"), e)
            _rekey(s, now)
        _not_needed(con, cands, now, pace_fn, record)
    except Exception as e:                                        # noqa: BLE001
        log("judge", e)
    try:
        scan_ties(con, rows, assets=assets)                       # S1058 (K1b)
    except Exception as e:                                        # noqa: BLE001
        log("scan_ties", e)
    return rows


def _rekey(s, now):
    """Only for an order rules 5 / 6 re-judged: late by order_track's own formula (past due with a line open or part)."""
    if not s.get("judged"):
        return
    L = s.get("lines") or []
    open_ = [x for x in L if x.get("state") in ("open", "part")]
    s["late"] = bool(s.get("due_at") and now > s["due_at"] and open_)
    s["open"], s["short"], s["came"] = len(open_), len([x for x in L if x.get("state") == "short"]), len([x for x in L if x.get("state") == "came"])
    s["part"] = bool(open_) and bool(s.get("arrived"))


# ------------------------------------------------------------------ S1058 (K1b, 02-Dec-2026): scan ties -- read only
#  (a) ONE DELIVERY, ONE BILL: an arrived order with no scan of its own takes the tied scan of another order of the SAME dealer that
#      arrived the SAME day (Janta 30-Nov o137 + 01-Dec o147: two orders, 23 seconds apart, one bill B-0373) -- via "same delivery".
#  (b) AN UNREADABLE SCAN IS A SCAN: a scan the reader got nothing from (purchase_scan_state 'no_digits') with an open rescan ask, untied
#      and unlinked, belongs to the one order of its day still without a scan -- only when it is ONE order and ONE such scan that day
#      (never a guess between two); the row then reads "bill scanned -- unreadable, rescan asked", never "no bill scanned".
#  The scan's day comes from the scan app (scan_register.asset_scans, READ ONLY); without it (b) is silent.
def _day(t):
    try:
        return t.date().isoformat() if hasattr(t, "date") else str(t or "")[:10]
    except Exception:                                             # noqa: BLE001
        return ""


def _unreadable(con, assets=None):
    """{day: [(scan id, stamp)]} of unreadable scans with an open rescan ask, no tie and no link."""
    try:
        rows = con.execute("SELECT s.asset_bill_id, a.stamp FROM purchase_scan_state s JOIN scan_rescan_ask a ON a.asset_bill_id=s.asset_bill_id "
                           "WHERE s.why='no_digits' AND a.done_bill_id IS NULL AND a.withdrawn_at IS NULL "
                           "AND NOT EXISTS (SELECT 1 FROM order_scan_tie t WHERE t.asset_bill_id=s.asset_bill_id) "
                           "AND NOT EXISTS (SELECT 1 FROM purchase_scan_link k WHERE k.asset_bill_id=s.asset_bill_id)").fetchall()
    except sqlite3.Error:
        return {}
    if not rows:
        return {}
    if assets is None:
        try:
            import scan_register as SR                            # noqa: PLC0415
            assets = SR.asset_scans(con)
        except Exception as e:                                    # noqa: BLE001
            log("asset_scans", e)
            assets = None
    if not assets:
        return {}
    out = {}
    for sid, stamp in rows:
        a = assets.get(int(sid))
        if a and a.get("day"):
            out.setdefault(str(a["day"])[:10], []).append((int(sid), stamp or a.get("stamp_no") or ("#%d" % int(sid))))
    return out


def scan_ties(con, rows, assets=None):
    bare = [s for s in rows if s.get("arrived") and not s.get("in_marg") and not (s.get("scans") or [])]
    if not bare:
        return
    tied = {}
    for s in rows:
        t = _own_tie(s)
        if t is not None and s.get("arrived_at"):
            tied.setdefault((s["sn"], _day(s["arrived_at"])), []).append((s, t))
    left = []
    for s in bare:
        hit = tied.get((s["sn"], _day(s.get("arrived_at"))))
        if hit:
            o, t = hit[0]
            s["scans"] = [dict(scan=int(t["scan"]), stamp=t.get("stamp") or "", scan_at=t.get("scan_at") or "", via="same delivery", of=o["id"])]
            s["scan_note"] = "the same delivery as order %s — one bill" % o["id"]
        else:
            left.append(s)
    if not left:
        return
    un = _unreadable(con, assets)
    by_day = {}
    for s in left:
        by_day.setdefault(_day(s.get("arrived_at")), []).append(s)
    for d, ss in by_day.items():
        u = un.get(d) or []
        if len(ss) == 1 and len(u) == 1:
            sid, stamp = u[0]
            ss[0]["scans"] = [dict(scan=sid, stamp=stamp, via="unreadable")]
            ss[0]["scan_note"] = "bill scanned — unreadable, rescan asked"
