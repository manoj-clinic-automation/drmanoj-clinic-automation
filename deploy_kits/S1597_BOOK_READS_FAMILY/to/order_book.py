#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  order_book.py  ·  v1.1  ·  kit S1108_BOOK_ON_READER (06-Dec-2026, Sanjeevni session 621; S617_BUILD_SEQUENCE SJ-3, first half)
#  v1.0 S1090_ORDER_BOOK_SHADOW (S612, 04-Dec-2026).
#  v1.1 (A-D218, S613 Part B v2 B4-B7): a scanned bill line reaches its item ONLY through the one reader item_name.of_bill_line (the learnt
#       map, then Marg's own name, then one folded match as 'likely'). near() and the book's call of order_track.match_lines are RETIRED.
#       B4 a 'likely' line reads "came (item likely)" and never closes or drops an order line by itself; an unsure line is noted, never a
#       flag. B6 a paper line that is not an item ('1.00', '33BRC-06') is counted at paper level only. B7 the lines of one item on one
#       paper (paid + free) are summed before they are matched or flagged. The flag's no-sale lookup reads the item by its key (its
#       current Marg name), never the paper's spelling.
#  S1597_BOOK_READS_FAMILY (24-Dec-2026, Sanjeevni session 762; S760_RESTART_PLAN kit B): a Marg bill line of one pack of a medicine is the
#       arrival of the dealer's order line of another pack of it (med_names.families), counted in tablets -- see its block at the end.
#  S1178_BOOK_BILL_MATCH (07-Dec-2026, Sanjeevni session 652; S651_SHORT_SUPPLY_PLAN kit A, F-2061) -- behind the book.pages word 'match':
#       (a) a call / paper order (not a WhatsApp message order -- order_judge rule 6) written after its goods came reads the Marg bill
#       Marg's own match put on the line (purchase_order_line.billed_bill_no), dated before the order's day and inside its window
#       (order_judge rule (c)); (b) 'came from X instead' keeps X in other_dealer and, when that arrival is a Marg bill, its number
#       in bill_no. Word off or any fault: the book as before. Two counted edits (_build, _state) + one block before __main__.
#  Plan v2 STEP 4, K4a (S611_STEP4_PLAN_v2, his OK 09:41 IST 04-Dec, D1245/D1246, A-D216): THE ORDER BOOK, IN SHADOW.
#
#  EVENTS IN, STATE OUT. The book reads what happened -- never the state columns any module writes on purchase_order_line -- and derives
#  each order line's state and its reason in words. In K4a nothing reads the book but the nightly check (data_doctor ORDER_AGREE /
#  FALSE_CARRY / NO_REASON): every page reads what it read before. K4b-1 switches the pages to it one by one (setting book.pages).
#    The events:  the order as placed (purchase_order / _line: who, when, what, how much -- the plan's input, never its state)
#                 . Darpan's OK (order_d1053_final) . a Marg purchase line (purchase_line, the current export only) . a scanned bill's read
#                 lines that wait for Marg (provisional_s781.provisional -- the Purchase bills page's own list) . a scanned bill not read
#                 (order_scan_tie: the scan, its dealer, its moment) . reception's taps (arrived_by/at with supplied/missing -- what she
#                 SAID came) . his 'never came' . the dealer's 'out of stock' (order_s778_na) . a newer order to the same dealer.
#    The five states (rule 2): on_the_way . still_to_come . came . dropped . out_of_stock -- each with its reason.
#    Rule 3  the window = the dealer's learned lead + 3 days, never more than 7 (book.window_fixed: Yuvika 7). Past it, a line with nothing
#            come drops: "not supplied -- dropped dd-mm". Kedar's note is never read.
#    Rule 4  a newer order to the same dealer that carries the medicine closes the older line: "ordered again dd-mm"; one that does not
#            carry it leaves it pending on that order ("rides order N of dd-mm") until the window drops it.
#    Rule 5  an arrival belongs to a dealer and a day, never to one order: each arriving line is matched against that dealer's lines placed
#            on or before its day (30-day look-back), the ones a newer order superseded by then left out, OLDEST FIRST, through the one item
#            list (item_name.key_of) and med_names (same_items, the dealer's scan spellings). A scan not read counts for the dealer's
#            newest order placed before it that has no arrival of its own. An arrival no line of that dealer takes: "came without an
#            order" -- a flag for him only when nobody ordered it in 30 days and it covers more than twice the dealer's cap, or the item
#            sold nothing in 28 days (information, asks nobody).
#    Rule 6  arrived = done: a line that came reads 'came' whether or not Amir has entered the bill in Marg (the reason says which).
#    Rule 7  the scan is the arrival; reception's tap is read as what she said came (K4c replaces the general tap).
#    Rule 11 an out-of-stock line names the other dealer that last supplied the medicine.
#    D1214   a short / out-of-stock line whose shelf lasts past the dealer's cover days: "dropped -- not needed now" (order_judge's own test).
#  Tables (its own, rebuilt whole at every build): order_book_line . order_book_event . order_book_run. It writes NOTHING else.
#  usage:  python order_book.py build [--db PATH] [--spine PATH] [--dry] [--no-scans]     (cron # S1090_ORDER_BOOK, every 10 min 08-22 + 00:12)
#          python order_book.py show  [--db PATH]          python order_book.py line ID [--db PATH]
#  Switches: /root/finance/_off/ALL_OFF stops the build; setting book.on (1) -- 0 = nothing built (the tables stay as they were).
#  Readers for K4b (read the table only): lines(con) . line(con, lid) . open_units(con) . counts(con).
#  No phone number, no patient detail is read or printed here.
# =============================================================================
import collections
import datetime as dt
import json
import os
import re
import sqlite3
import sys
import time

KIT = "S1108_BOOK_ON_READER"
VERSION = "1.1"
HERE = os.path.dirname(os.path.abspath(__file__))
DB_DEFAULT = os.environ.get("FINANCE_DB") or os.path.join(HERE, "finance.db")
SPINE_DEFAULT = os.environ.get("SPINE_DB") or os.path.join(HERE, "spine", "spine.db")
OFF = os.path.join(HERE, "_off", "ALL_OFF")
STATES = ("on_the_way", "still_to_come", "came", "dropped", "out_of_stock")
OPEN = ("on_the_way", "still_to_come")
WORD = dict(on_the_way="on the way", still_to_come="still to come", came="came", dropped="dropped", out_of_stock="out of stock")
LOOK_BACK = 30                       # rule 10: the bill look-back
WIN_ADD, WIN_MAX = 3, 7              # rule 3: lead + 3, never more than 7
FLAG_SALE_DAYS = 28
SETTINGS = (("book.on", "1", "S1090 (plan v2 step 4 K4a): the order book is built every 10 minutes (1) / not built (0) -- nothing reads it but the nightly check"),
            ("book.window_fixed", "YUVIKA SURGICALS:7", "S1090 rule 3: a dealer whose pending/drop window is fixed, not lead+3 (SN:days, comma separated)"),
            ("book.pages", "", "S1090: the pages that read the order book (K4b-1 fills it, one page at a time); empty = every page as before"))
DDL = (
    "CREATE TABLE IF NOT EXISTS order_book_line (line_id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL, sn TEXT, vendor TEXT, item TEXT,"
    " item_key TEXT, day TEXT, at TEXT, packs INTEGER, pack_size INTEGER, came_packs REAL, state TEXT NOT NULL, reason TEXT NOT NULL,"
    " drop_day TEXT, arrived_day TEXT, bill_no TEXT, scan_id INTEGER, pending_order INTEGER, other_dealer TEXT, flag TEXT, built_at TEXT)",
    "CREATE TABLE IF NOT EXISTS order_book_event (id INTEGER PRIMARY KEY, kind TEXT NOT NULL, at TEXT, sn TEXT, item TEXT, qty REAL,"
    " ref TEXT, line_id INTEGER, note TEXT)",
    "CREATE TABLE IF NOT EXISTS order_book_run (id INTEGER PRIMARY KEY, at TEXT NOT NULL, version TEXT, took_s REAL, n_lines INTEGER,"
    " n_events INTEGER, counts TEXT, scans TEXT)",
    "CREATE INDEX IF NOT EXISTS ix_order_book_line_state ON order_book_line (state)",
    "CREATE INDEX IF NOT EXISTS ix_order_book_event_line ON order_book_event (line_id)",
)


def log(where, e):
    try:
        print("order_book %s: %r" % (where, e), file=sys.stderr)
    except Exception:                                             # noqa: BLE001
        pass


def now_ist():
    return dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)


def ddmm(iso):
    s = str(iso or "")[:10]
    return "%s-%s" % (s[8:10], s[5:7]) if len(s) == 10 else s


def _d(s):
    try:
        return dt.date.fromisoformat(str(s or "")[:10])
    except ValueError:
        return None


def _has(con, t):
    return bool(con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone())


def _cols(con, t):
    return {r[1] for r in con.execute("PRAGMA table_info(%s)" % t)}


def setting(con, key, dflt=""):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
        return str(r[0]) if r and r[0] is not None else dflt
    except sqlite3.Error:
        return dflt


def ensure(con):
    for s in DDL:
        con.execute(s)
    if _has(con, "setting"):
        for k, v, n in SETTINGS:
            con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, n))
    con.commit()


def norm(s):
    return re.sub(r"\s+", " ", str(s or "").upper()).strip()


# ------------------------------------------------------------------ the estate's own readers (read only)
def _pa():
    import purchase_app                                          # noqa: PLC0415 -- the one supplier key and item norm
    return purchase_app


def sup_key(v):
    try:
        return _pa().supplier_key(v)
    except Exception:                                             # noqa: BLE001
        return norm(v)


def inorm(v):
    try:
        return _pa().norm(v)
    except Exception:                                             # noqa: BLE001
        return norm(v)


class Keys(object):
    """The one item list (item_name.key_of on the evidence spine) + med_names (same medicine). Falls back to the spine's own 20-letter fold."""

    def __init__(self, con, spine_path=None):
        self.con, self.sp, self.cache, self.sets, self.bills = con, None, {}, {}, {}
        try:
            import item_name as IN                               # noqa: PLC0415
            self.IN = IN
            sp = IN.Spine(spine_path or SPINE_DEFAULT)
            self.sp = sp if sp.ok else None
        except Exception as e:                                    # noqa: BLE001
            log("spine", e)
            self.IN = None
        try:
            import med_names as MN                               # noqa: PLC0415
            self.MN = MN
        except Exception:                                         # noqa: BLE001
            self.MN = None

    def key(self, text):
        t = str(text or "")
        if t not in self.cache:
            k = ""
            try:
                if self.sp is not None:
                    k = self.IN.key_of(t, self.sp)
                else:
                    import item_alias as IA                     # noqa: PLC0415
                    k = IA._Kf(t)
            except Exception:                                     # noqa: BLE001
                k = ""
            self.cache[t] = k or norm(t)[:20].strip()
        return self.cache[t]

    def keyset(self, item):
        if item not in self.sets:
            ks = {self.key(item)}
            if self.MN is not None:
                try:
                    ks |= {self.key(x) for x in self.MN.same_items(self.con, item)}
                except Exception:                                 # noqa: BLE001
                    pass
            self.sets[item] = ks
        return self.sets[item]

    def bill(self, dealer, printed):
        """S1108: (item key, 'known' | 'likely' | 'unsure') of a paper's line -- item_name.of_bill_line, THE reader (A-D218); ('', 'unsure')
        when the spine cannot be read (no line is ever paired by a guess)."""
        t = (str(dealer or ""), str(printed or ""))
        if t not in self.bills:
            r = ("", "unsure")
            try:
                if self.sp is not None and self.IN is not None:
                    r = self.IN.of_bill_line(self.con, t[0], t[1], self.sp)
            except Exception as e:                                # noqa: BLE001
                log("reader", e)
            self.bills[t] = (r[0] or "", r[1] or "unsure") if r[0] else ("", "unsure")
        return self.bills[t]

    def name(self, key):
        try:
            if self.sp is not None:
                return self.IN.current_name(key, self.sp) or ""
        except Exception:                                         # noqa: BLE001
            pass
        return ""

    def close(self):
        try:
            if self.sp is not None:
                self.sp.close()
        except Exception:                                         # noqa: BLE001
            pass


def windows(con):
    """{sn: (lead, window days)} by rule 3; '' = the default row."""
    fixed = {}
    for part in setting(con, "book.window_fixed", "YUVIKA SURGICALS:7").split(","):
        if ":" in part:
            a, b = part.rsplit(":", 1)
            try:
                fixed[norm(a)] = max(1, int(b))
            except ValueError:
                pass
    try:
        base = int(setting(con, "order.lead_days", "1") or 1)
    except ValueError:
        base = 1
    out = {"": (base, min(WIN_MAX, base + WIN_ADD))}
    if _has(con, "order_supplier_rule"):
        for sn, ld, ll in con.execute("SELECT supplier_norm, lead_days, lead_learned FROM order_supplier_rule"):
            lead = int(ll) if ll not in (None, "") and int(ll) > 0 else int(ld or base)
            out[sn] = (lead, fixed.get(norm(sn), min(WIN_MAX, lead + WIN_ADD)))
    for sn, w in fixed.items():
        if sn not in out:
            out[sn] = (base, w)
    return out


# ------------------------------------------------------------------ the events
def ev_orders(con, since):
    rows = con.execute("SELECT o.id, o.created_at, o.vendor, o.supplier_norm, o.status, o.order_via, l.id, l.item, l.packs, l.pack_size, l.units,"
                       " l.supplied, l.missing, l.arrived_by, l.arrived_at FROM purchase_order o JOIN purchase_order_line l ON l.order_id=o.id"
                       " WHERE substr(o.created_at,1,10)>=? AND o.status<>'draft' ORDER BY o.created_at, o.id, l.id", (since,)).fetchall()
    out = []
    for oid, at, vendor, osn, status, via, lid, item, packs, size, units, sup, miss, aby, aat in rows:
        sn = osn or sup_key(vendor)
        p = int(packs or 0) or (int(units or 0) // max(1, int(size or 1)))
        out.append(dict(order_id=int(oid), at=str(at), day=str(at)[:10], vendor=str(vendor or ""), sn=sn, status=str(status or ""), via=str(via or ""),
                        line_id=int(lid), item=str(item or ""), packs=max(0, p), pack_size=int(size or 1), supplied=sup, missing=int(miss or 0),
                        arrived_by=str(aby or ""), arrived_at=str(aat or "")))
    return out


def ev_marg(con, since):
    """Marg's purchase lines (the current export only), one per dealer . bill . date . item: (packs incl. free)."""
    cols = _cols(con, "purchase_line")
    cur = " AND cur=1" if "cur" in cols else ""
    agg = collections.OrderedDict()
    for sn, bno, bd, item, qty, free in con.execute(
            "SELECT supplier_norm, bill_no, bill_date, item, qty, free FROM purchase_line WHERE COALESCE(direction,'PURCHASE')='PURCHASE'"
            " AND COALESCE(bill_date,'')>=?" + cur + " ORDER BY bill_date, bill_no, id", (since,)):
        k = (sn or "", str(bno or ""), str(bd)[:10], str(item or ""))
        agg[k] = agg.get(k, 0.0) + float(qty or 0) + float(free or 0)
    return [dict(src="marg", sn=k[0], bill_no=k[1], day=k[2], at=k[2] + "T23:59:00", item=k[3], qty=v, scan_id=None) for k, v in agg.items()]


def ev_scans(con, since, assets=True):
    """(read lines, unread scans): the pharmacy scans waiting for Marg, read by the Purchase bills page's own list; the tied scans whose
    paper has no read lines (or no reach of assets.db) -- their dealer and moment from the tie."""
    read, seen = [], set()
    if assets:
        try:
            import provisional_s781 as PV                        # noqa: PLC0415
            S = PV.SR()
            scans = S.asset_scans(con)
            if scans is not None:
                cx = S.Ctx(con)
                m = dt.date.fromisoformat(since).replace(day=1)
                end = now_ist().date()
                while m <= end:
                    for x in PV.provisional(con, m.strftime("%Y-%m"), scans=scans, cx=cx) or []:
                        if not x.get("known") or not x.get("dealer"):
                            continue
                        if any(str(w).startswith("probably already in Marg") for w in (x.get("why") or [])):
                            continue
                        lines = [(str(l.get("name") or ""), _qf(l)) for l in (x.get("lines") or []) if str(l.get("name") or "").strip()]
                        if not lines:
                            continue
                        sid = int(x["id"])
                        seen.add(sid)
                        s = scans.get(sid) or {}
                        at = str(s.get("submitted_at") or s.get("created_at") or x.get("day") or "")[:19]
                        for nm, q in lines:
                            try:
                                qv = float(q) if q not in (None, "") else None
                            except (TypeError, ValueError):
                                qv = None
                            read.append(dict(src="scan", sn=sup_key(x["dealer"]), bill_no=str(x.get("bill_no") or ""), day=str(x.get("day") or at)[:10],
                                             at=at or str(x.get("day") or ""), item=nm, qty=qv, scan_id=sid, stamp=str(x.get("stamp") or "")))
                    m = (m.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
        except Exception as e:                                    # noqa: BLE001 -- fail-soft: no read scans, the ties still count
            log("scans", e)
            read, seen = [], set()
    unread = []
    if _has(con, "order_scan_tie"):
        linked = set()
        if _has(con, "purchase_scan_link"):
            linked = {int(r[0]) for r in con.execute("SELECT asset_bill_id FROM purchase_scan_link")}
        for oid, sid, stamp, sat, tat in con.execute("SELECT t.order_id, t.asset_bill_id, t.stamp, t.scan_at, t.tied_at FROM order_scan_tie t"):
            if int(sid) in seen or int(sid) in linked:
                continue
            unread.append(dict(order_id=int(oid), scan_id=int(sid), stamp=str(stamp or ""), at=str(sat or tat or "")[:19]))
    return read, unread


def _qf(l):
    """A read line's packs: the quantity plus the free goods (the bill's two columns; Marg's lines are counted the same way)."""
    try:
        q = float(l.get("qty")) if l.get("qty") not in (None, "") else None
    except (TypeError, ValueError):
        return None
    try:
        f = float(l.get("free") or 0)
    except (TypeError, ValueError):
        f = 0.0
    return None if q is None else q + max(0.0, f)


def ev_oos(con):
    """{line_id: (at, status, by)} and {(sn, item norm): [(at, status, by)]} -- the dealer's 'out of stock' (order_s778_na)."""
    by_line, by_item = {}, {}
    if not _has(con, "order_s778_na"):
        return by_line, by_item
    carry = {}
    if _has(con, "order_carry"):
        carry = {str(r[0]): int(r[1]) for r in con.execute("SELECT id, from_line_id FROM order_carry")}
    for item_n, sn, kind, ref, by, at, st, cl in con.execute("SELECT item_norm, supplier_norm, kind, ref, by, at, status, cleared_at FROM order_s778_na"):
        if st == "came" or cl:
            continue
        v = (str(at), str(st or ""), str(by or ""))
        ref = str(ref or "")
        lid = None
        if ":" in ref:
            try:
                lid = int(ref.split(":")[1])
            except ValueError:
                lid = None
        elif kind == "carry" and ref in carry:
            lid = carry[ref]
        if lid:
            by_line[lid] = v
        by_item.setdefault((sn or "", inorm(item_n)), []).append(v)
    return by_line, by_item


# ------------------------------------------------------------------ the book
def build(con, now=None, spine_path=None, assets=True, scans=None):
    """The book, computed (nothing written): dict(lines=[...], events=[...], counts, scans). scans: (read, unread) for a walk."""
    now = now or now_ist()
    today = now.date()
    since = setting(con, "order.track_since", "2026-10-12") or "2026-10-12"
    K = Keys(con, spine_path)
    rf = con.row_factory
    con.row_factory = sqlite3.Row                                  # the estate's readers (rule_for) take rows as dicts
    try:
        return _build(con, now, today, since, K, assets, scans)
    finally:
        con.row_factory = rf
        K.close()


def _build(con, now, today, since, K, assets, scans):
    W = windows(con)
    L = ev_orders(con, since)
    look = (dt.date.fromisoformat(since) - dt.timedelta(days=LOOK_BACK)).isoformat()
    marg = ev_marg(con, since)
    read, unread = scans if scans is not None else ev_scans(con, look, assets)
    oos_line, oos_item = ev_oos(con)
    events = []
    by_sn = collections.defaultdict(list)
    for x in L:
        x["keys"] = K.keyset(x["item"])
        x["came"] = 0.0
        x["arr"] = []                                              # (day, at, src, bill/stamp, qty)
        x["sup_by"] = None
        lead, win = W.get(x["sn"], W[""])
        x["win"] = win
        x["drop"] = (dt.date.fromisoformat(x["day"]) + dt.timedelta(days=win)).isoformat()
        by_sn[x["sn"]].append(x)
        events.append(dict(kind="order", at=x["at"], sn=x["sn"], item=x["item"], qty=x["packs"], ref="order %d" % x["order_id"], line_id=x["line_id"],
                           note="%s . %s" % (x["via"], x["status"])))
    # rule 4: superseded -- a newer order of the dealer carrying the medicine
    for sn, xs in by_sn.items():
        for x in xs:
            nxt = [y for y in xs if y["at"] > x["at"] and y["order_id"] != x["order_id"] and (y["keys"] & x["keys"]) and y["status"] != "cancelled"]
            x["sup_by"] = min(nxt, key=lambda y: y["at"]) if nxt else None
            later = [y for y in xs if y["at"] > x["at"] and y["order_id"] != x["order_id"] and y["status"] != "cancelled"]
            x["next_order"] = min(later, key=lambda y: y["at"]) if later else None

    def cands(sn, day, at, keys=None):
        out = []
        for x in by_sn.get(sn, []):
            if x["status"] == "cancelled" or x["day"] > day:
                continue
            if (_d(day) - _d(x["day"])).days > LOOK_BACK:
                continue
            s = x["sup_by"]
            if s is not None and s["day"] <= day:
                continue                                          # rule 4: by this arrival a newer order had taken the medicine over
            if keys is not None and not (x["keys"] & keys):
                continue
            out.append(x)
        out.sort(key=lambda y: (y["at"], y["line_id"]))
        return out

    def room(x, day):
        """What a line can still take from an arrival of `day`: a delivery reception tapped is that day's (and the next's) bill; a later
        bill takes only what her tap said did not come."""
        t = x.get("tap")
        if t is None or day <= (_d(t[0]) + dt.timedelta(days=1)).isoformat():
            return x["packs"] - x["came"]
        q = t[1] if t[1] is not None else x["packs"]
        return max(0.0, x["packs"] - max(q, 0.0) - x.get("came_late", 0.0))

    def give(arr, xs, why):
        left = arr["qty"]
        for x in xs:
            need = room(x, arr["day"])
            if need <= 0:
                continue
            take = need if left is None else min(need, left)
            if take <= 0 and left is not None:
                continue
            x["came"] += take if take > 0 else 0
            t = x.get("tap")
            if t is not None and arr["day"] > (_d(t[0]) + dt.timedelta(days=1)).isoformat():
                x["came_late"] = x.get("came_late", 0.0) + max(take, 0.0)
            ref = (arr.get("stamp") or arr.get("bill_no") or "") if arr["src"] == "scan" else (arr.get("bill_no") or "")
            x["arr"].append((arr["day"], arr["at"], arr["src"], ref, take, arr.get("scan_id")))
            events.append(dict(kind=arr["src"], at=arr["at"], sn=arr["sn"], item=arr["item"], qty=take, ref=ref,
                               line_id=x["line_id"], note=why))
            if left is not None:
                left -= take
                if left <= 0:
                    return 0.0
            else:
                return None
        return left

    # reception's taps and his word
    for x in L:
        if not x["arrived_by"] or x["arrived_by"] == "marg":
            continue
        at = x["arrived_at"] or x["at"]
        if x["arrived_by"].startswith("owner:"):
            events.append(dict(kind="never_came", at=at, sn=x["sn"], item=x["item"], qty=0, ref=x["arrived_by"], line_id=x["line_id"], note="his word"))
            continue
        if x["missing"]:
            events.append(dict(kind="tap_missing", at=at, sn=x["sn"], item=x["item"], qty=0, ref=x["arrived_by"], line_id=x["line_id"], note="did not come"))
            x["tap_missing"] = at
            continue
        try:
            q = float(x["supplied"]) if x["supplied"] is not None else None
        except (TypeError, ValueError):
            q = None
        events.append(dict(kind="tap_came", at=at, sn=x["sn"], item=x["item"], qty=q, ref=x["arrived_by"], line_id=x["line_id"], note="Maal aaya"))
        x["tap"] = (at, q)
    s1500 = _s1500_on(con)                                        # S1500 (kit 6a): rule c for every order; S1178's raw read retired; his picks
    (_s1500_claim if s1500 else _s1178_claim)(con, L, marg, give, K, events)
    loose = []                                                    # arrivals no line of their dealer took
    back = _s1500_back(con) if s1500 else 0                       # S1500: a bill only newer orders can take waits to the end of their window
    held = []                                                     # [(the time it is shared, seq, arrival)]

    def share(a, cs):
        left = give(a, cs, "Marg bill %s %s" % (a["bill_no"], ddmm(a["day"])))
        if left and left > 0:
            loose.append(dict(a, qty=left))

    def release(upto):
        while held and (upto is None or held[0][0] < upto):
            a = held.pop(0)[2]                                    # S1500: the newer orders inside the window, then the dropped lines
            share(a, _s1500_ahead(by_sn, a, K, back, room) + [x for x in cands(a["sn"], a["day"], a["at"], K.keyset(a["item"])) if x["drop"] < a["day"]])

    for a in sorted(marg, key=lambda r: (r["at"], r["bill_no"])):
        release(a["at"])
        cs = cands(a["sn"], a["day"], a["at"], K.keyset(a["item"]))
        ah = _s1500_ahead(by_sn, a, K, back, room) if back and not any(x["drop"] >= a["day"] and room(x, a["day"]) > 0 for x in cs) else []
        call = [x for x in ah if x["via"] not in S1178_MSG_VIAS]  # a call / paper order written after its goods came: its bill at once
        if call:
            share(a, call + [x for x in cs if x["drop"] < a["day"]])
            continue
        if ah:
            held.append((max(x["drop"] for x in ah) + "T23:59:59", len(held), a))
            held.sort(key=lambda h: (h[0], h[1]))
            continue
        share(a, cs)
    release(None)
    # scans (S1108): one scan's read lines against the dealer's open lines, each line's item ONLY through the one reader (A-D218)
    for sid in sorted({r["scan_id"] for r in read}):
        rl = [r for r in read if r["scan_id"] == sid]
        sn, day, at = rl[0]["sn"], rl[0]["day"], rl[0]["at"]
        xs = [x for x in cands(sn, day, at) if room(x, day) > 0]
        ref = rl[0].get("stamp") or sid
        groups = collections.OrderedDict()
        for r in rl:
            if not _looks_item(r["item"]):                        # B6: not an item -- counted at paper level, never a medicine
                events.append(dict(kind="paper_line", at=at, sn=sn, item=r["item"], qty=r["qty"], ref=str(ref), line_id=None,
                                   note="not an item -- paper level only"))
                continue
            k, cert = K.bill(sn, r["item"])
            if not k:                                             # A-D218: an unsure line never closes, drops or flags anything
                events.append(dict(kind="came_unsure", at=at, sn=sn, item=r["item"], qty=r["qty"], ref=str(ref), line_id=None,
                                   note="came, item unsure"))
                continue
            g = groups.get(k)
            if g is None:                                         # B7: the item's lines on this paper (paid + free) summed first
                groups[k] = dict(r, key=k, cert=cert)
            else:
                g["qty"] = None if (g["qty"] is None or r["qty"] is None) else g["qty"] + r["qty"]
                if cert == "known":
                    g["cert"] = "known"
        for k, g in groups.items():
            hit = [x for x in xs if k in x["keys"] and room(x, day) > 0]          # oldest first (cands)
            why = "scan %s %s" % (ref, ddmm(day))
            if g["cert"] != "known":                              # B4: 'likely' marks the line, never fills it
                for x in hit[:1]:
                    x.setdefault("likely", (day, str(ref)))
                    events.append(dict(kind="scan_likely", at=at, sn=sn, item=g["item"], qty=g["qty"], ref=str(ref), line_id=x["line_id"],
                                       note=why + " -- item likely"))
                if not hit:
                    loose.append(dict(g))
                continue
            left = give(g, hit, why) if hit else g["qty"]
            if not hit or (left and left > 0):
                loose.append(dict(g, qty=left))                   # only a scan's line can flag: the flag clears when the bill is in Marg
    # unread scans: a scan belongs to a dealer and a day -- it answers every order of that dealer placed before it inside the dealer's
    # window that has no bill or read scan of its own (its lines not superseded by then); reception's taps say what did not come
    o_of = {x["order_id"]: x for x in L}
    for u in sorted(unread, key=lambda r: r["at"]):
        t = o_of.get(u["order_id"])
        if t is None or not u["at"]:
            continue
        sn, uday = t["sn"], u["at"][:10]
        own = {x["order_id"] for x in by_sn.get(sn, []) if any(a[2] in ("marg", "scan") for a in x["arr"])}
        fresh = any(x["at"] <= u["at"] and (_d(uday) - _d(x["day"])).days <= x["win"] and x["status"] != "cancelled" for x in by_sn.get(sn, []))
        for x in cands(sn, uday, u["at"]):
            late = (_d(uday) - _d(x["day"])).days > x["win"]
            if x["at"] > u["at"] or x["order_id"] in own or (late and (x["order_id"] != u["order_id"] or fresh)):
                continue                                          # past its window only the tied order itself, and only when no order of
            if oos_line.get(x["line_id"]) or any(v[0] >= x["at"] for v in oos_item.get((sn, inorm(x["item"])), [])):
                continue                                          # the dealer is fresher; never a line the dealer said he has none of
            if x["came"] >= x["packs"] or x["missing"] or x["arrived_by"].startswith("owner:"):
                continue
            q = (x.get("tap") or (None, None))[1]
            q = None if q is None or q >= x["packs"] else max(0.0, float(q))
            if q is not None:
                x["came"] = q
            x["arr"].append((uday, u["at"], "scan_unread", u["stamp"], q, u["scan_id"]))
            events.append(dict(kind="scan_unread", at=u["at"], sn=sn, item=x["item"], qty=q, ref=u["stamp"], line_id=x["line_id"],
                               note="tied to order %d" % u["order_id"]))
    # order_judge's rule 3 kept: another dealer's arrival that no line of its own dealer took, inside this line's window -> came instead
    for x in L:
        if x["arr"] or x.get("tap") or x["status"] == "cancelled" or x["missing"]:
            continue
        for a in loose:
            if a["sn"] != x["sn"] and a.get("cert", "known") == "known" and (a.get("qty") or 0) > 0 and x["day"] <= a["day"] <= x["drop"] \
                    and _akeys(K, a) & x["keys"]:
                take = min(x["packs"], a["qty"])
                a["qty"] -= take
                x["came"] += take
                x["arr"].append((a["day"], a["at"], "other", "%s|%s" % (a["sn"], a.get("bill_no") or a.get("stamp") or ""), take, a.get("scan_id")))
                events.append(dict(kind="other_dealer", at=a["at"], sn=a["sn"], item=a["item"], qty=take, ref=a.get("bill_no") or "", line_id=x["line_id"],
                                   note="came from %s instead" % a["sn"]))
                break
    loose = [a for a in loose if a.get("qty") is None or a["qty"] > 0]
    first = {}
    for x in L:                                                   # a delivery came for the order: its first arrival after the order
        for a in x["arr"]:
            if a[0] >= x["day"]:
                first[x["order_id"]] = min(first.get(x["order_id"], a[1]), a[1])
        if x.get("tap"):
            first[x["order_id"]] = min(first.get(x["order_id"], x["tap"][0]), x["tap"][0])
    for x in L:
        if not x["arr"] and x["order_id"] in first:
            x["delivered_at"] = first[x["order_id"]]
    for k, v in sorted(_oks(con, since)):
        events.append(dict(kind="ok", at=v[0], sn="", item="", qty=None, ref=k, line_id=None, note=v[1]))
    # the states
    rec, flags = _record(con), []
    lines = []
    for x in L:
        st, why, extra = _state(con, x, today, oos_line, oos_item, K)
        lines.append(dict(line_id=x["line_id"], order_id=x["order_id"], sn=x["sn"], vendor=x["vendor"], item=x["item"], item_key=K.key(x["item"]),
                          day=x["day"], at=x["at"], packs=x["packs"], pack_size=x["pack_size"], came_packs=round(x["came"], 2), state=st, reason=why,
                          drop_day=x["drop"], arrived_day=extra.get("arrived_day"), bill_no=extra.get("bill_no"), scan_id=extra.get("scan_id"),
                          pending_order=extra.get("pending_order"), other_dealer=extra.get("other_dealer"), flag=None))
    _not_needed(con, lines, now)
    # rule 5's flags: an arrival no line took, ordered from nobody in 30 days, that over-covers or does not sell (information only)
    for a in loose:
        f = _flag(con, a, L, K, rec, today) if a["src"] == "scan" and a.get("cert", "known") == "known" else ""
        events.append(dict(kind="came_unordered", at=a["at"], sn=a["sn"], item=a["item"], qty=a["qty"], ref=a.get("bill_no") or a.get("stamp") or "",
                           line_id=None, note=f or ("item likely -- no flag" if a.get("cert") == "likely" else "ordered earlier / covered -- no flag")))
        if f:
            flags.append(dict(sn=a["sn"], item=a["item"], day=a["day"], ref=a.get("bill_no") or a.get("stamp") or "", why=f))
    counts = dict(collections.Counter(l["state"] for l in lines))
    counts["flags"] = len(flags)
    counts["no_reason"] = sum(1 for l in lines if not str(l["reason"]).strip())
    return dict(lines=lines, events=events, counts=counts, flags=flags,
                scans=dict(read=len({r["scan_id"] for r in read}), unread=len(unread), assets=bool(assets) and scans is None))


def _oks(con, since):
    out = {}
    if _has(con, "order_d1053_final"):
        for k, day, at, by in con.execute("SELECT sheet_key, day, at, by FROM order_d1053_final WHERE COALESCE(day,'')>=?", (since,)):
            out[str(k)] = (str(at), "Darpan's OK by %s" % (by or "-"))
    return out.items()


def _looks_item(text):
    """B6 (bill_name.looks_like_item): a paper line is an item only when it carries 3 letters or more and a word that starts with a letter."""
    try:
        import bill_name as BN                                   # noqa: PLC0415 -- beside this file
        return BN.looks_like_item(text)
    except Exception:                                             # noqa: BLE001
        return len(re.findall(r"[A-Za-z]", str(text or ""))) >= 3


def _akeys(K, a):
    """An arrival's item keys: a scan's line by the reader's key, a Marg line by its own name."""
    return {a["key"]} if a.get("key") else K.keyset(a["item"])


def _last_arrival(x):
    a = sorted(x["arr"], key=lambda r: r[1])
    return a[-1] if a else None


def _src_words(a, x):
    day, at, src, ref, q, sid = a
    if src == "marg":
        return "came on bill %s %s" % (ref, ddmm(day))
    if src == "other":
        sn, _, bno = str(ref).partition("|")
        return "came from %s instead -- bill %s %s" % (sn, bno, ddmm(day))
    if src == "scan":
        return "came -- bill %s scanned %s, Marg entry pending" % (ref or "#%s" % sid, ddmm(day))
    return "came -- bill %s scanned %s (lines not read), Marg entry pending" % (ref or "#%s" % sid, ddmm(day))


def _state(con, x, today, oos_line, oos_item, K):
    ex = {}
    if x["status"] == "cancelled":
        return "dropped", "order cancelled", ex
    last = _last_arrival(x)
    if last is not None:
        ex.update(arrived_day=last[0], bill_no=(last[3] if last[2] == "marg" else None), scan_id=last[5])
        if x.get("s1178") and last[2] == "other":              # S1178 (b): another dealer's Marg bill kept (never a scan's stamp)
            ex.update(_s1178_other(last))
    if x["arrived_by"].startswith("owner:"):
        return "dropped", "never came -- your word %s" % ddmm(x["arrived_at"]), ex
    tap = x.get("tap")
    if tap is not None and tap[1] is not None and x["came"] - x.get("came_late", 0.0) <= 0 and x.get("came_late", 0.0) > 0:
        x["came"] = min(float(x["packs"]), max(0.0, tap[1]) + x["came_late"])      # her tap's part + what a later bill brought
    full = x["came"] >= x["packs"] - 1e-6 or (last is not None and last[4] is None and x["came"] <= 0)
    if last is not None and full:
        w = _src_words(last, x)
        if last[0] > x["drop"]:
            w = "came after the drop of %s -- %s" % (ddmm(x["drop"]), re.sub(r"^came( --)? ", "", w))
        return "came", w, ex
    if last is None and tap is not None:
        q = tap[1]
        if q is None or q >= x["packs"]:
            ex.update(arrived_day=tap[0][:10])
            return "came", "came -- reception's 'Maal aaya' %s, no bill scanned yet" % ddmm(tap[0]), ex
        if q > 0:
            x["came"] = q
    sup = x["sup_by"]
    na = oos_line.get(x["line_id"])
    if na is None:
        for v in oos_item.get((x["sn"], inorm(x["item"])), []):
            if v[0] >= x["at"]:
                na = v
                break
    part = ""
    if x["came"] > 0:
        src = (_src_words(last, x)[5:] if last is not None else "reception's 'Maal aaya' %s" % ddmm(tap[0]))
        part = "%s of %s came (%s); " % (_n(x["came"]), _n(x["packs"]), src.lstrip("- ").strip())
    if sup is not None and (last is None or sup["at"] > last[1]):
        return "dropped", part + "ordered again %s (order %d)" % (ddmm(sup["day"]), sup["order_id"]), ex
    if na is not None:
        other = _other_dealer(con, x, K)
        if other:
            ex["other_dealer"] = other
        w = part + "dealer has none -- said %s%s" % (ddmm(na[0]), (" by %s" % na[2]) if na[2] else "")
        if na[1] == "stop":
            w += "; you said stop"
        if other:
            w += "; last supplied by %s" % other
        return "out_of_stock", w, ex
    lk = x.get("likely")
    if lk is not None:                                            # B4 (S1108): 'likely' never closes or drops a line by itself
        st = "still_to_come" if (x["came"] > 0 or x.get("tap_missing") or _delivered(x)) else "on_the_way"
        return st, part + "came (item likely) -- scan %s %s; the item to be confirmed" % (lk[1], ddmm(lk[0])), ex
    if today.isoformat() > x["drop"]:
        if x["came"] > 0:
            return "dropped", part + "rest not supplied -- dropped %s" % ddmm(x["drop"]), ex
        return "dropped", "not supplied -- dropped %s" % ddmm(x["drop"]), ex
    nxt = x.get("next_order")
    if nxt is not None and nxt["order_id"] != x["order_id"]:
        ex["pending_order"] = nxt["order_id"]
    ride = (" -- rides order %d of %s" % (nxt["order_id"], ddmm(nxt["day"]))) if ex.get("pending_order") else ""
    if x["came"] > 0:
        return "still_to_come", part + "rest due by %s%s" % (ddmm(x["drop"]), ride), ex
    if x.get("tap_missing") or _delivered(x):
        return "still_to_come", "did not come with the delivery of %s -- due by %s%s" % (ddmm(x.get("tap_missing") or _delivered(x)), ddmm(x["drop"]), ride), ex
    return "on_the_way", "ordered %s -- due by %s%s" % (ddmm(x["day"]), ddmm(x["drop"]), ride), ex


def _delivered(x):
    return x.get("delivered_at") or ""


def _n(v):
    try:
        f = float(v)
        return str(int(f)) if f == int(f) else ("%.1f" % f)
    except (TypeError, ValueError):
        return str(v)


def _other_dealer(con, x, K):
    """Rule 11: the other dealer that last supplied the medicine (Marg's purchase lines; the dealer move his staff made first)."""
    try:
        if _has(con, "order_s778_wd"):
            r = con.execute("SELECT other_vendor, other_sn FROM order_s778_wd WHERE supplier_norm=? AND item_norm=? AND outcome='moved'",
                            (x["sn"], inorm(x["item"]))).fetchone()
            if r and (r[0] or r[1]):
                return str(r[0] or r[1])
        best = None
        for sn, bd, item in con.execute("SELECT supplier_norm, MAX(bill_date), item FROM purchase_line WHERE COALESCE(direction,'PURCHASE')='PURCHASE'"
                                        " AND supplier_norm<>? GROUP BY supplier_norm, item", (x["sn"],)):
            if K.keyset(item) & x["keys"] and (best is None or str(bd) > best[1]):
                best = (sn, str(bd))
        return best[0] if best else ""
    except sqlite3.Error:
        return ""


def _record(con):
    try:
        import order_sheetcheck as SC                             # noqa: PLC0415 -- the record as the order check reads it
        return SC._record(con)
    except Exception as e:                                        # noqa: BLE001
        log("record", e)
        return {}


def _not_needed(con, lines, now):
    """D1214 through order_judge's own test (the record's figure, the engine's pace, the dealer's cover): a short or out-of-stock line
    whose shelf lasts past the cover reads 'dropped -- not needed now'."""
    c = [l for l in lines if l["state"] in ("still_to_come", "out_of_stock") and "(item likely)" not in str(l["reason"])]   # B4 (S1108)
    if not c:
        return
    try:
        import order_judge as J                                   # noqa: PLC0415
        cands = [(dict(sn=l["sn"]), dict(item=l["item"], pack_size=l["pack_size"])) for l in c]
        J._not_needed(con, cands, now)
        for l, (_s, x) in zip(c, cands):
            if x.get("not_needed"):
                l["state"], l["reason"] = "dropped", x["not_needed"]
    except Exception as e:                                        # noqa: BLE001
        log("not needed", e)


def _flag(con, a, L, K, rec, today):
    """Rule 5's flag, information only. '' = no flag."""
    ks = _akeys(K, a)
    day = _d(a["day"]) or today
    for x in L:
        if x["keys"] & ks and 0 <= (day - _d(x["day"])).days <= LOOK_BACK:
            return ""                                             # somebody ordered it in 30 days
    try:
        import order_sheetcheck as SC                             # noqa: PLC0415
        import order_rules as OR                                  # noqa: PLC0415
        nm = (K.name(a["key"]) if a.get("key") else "") or a["item"]           # S1108: the item by its key -- its current Marg name
        k = SC.norm(nm)
        rr = rec.get(k) if isinstance(rec, dict) else None
        exp = SC._expected(rr) if isinstance(rr, dict) else None
        pace = SC._pace(con, [nm], today).get(k) or {}
        per = float(pace.get("rate_per_day") or 0)
        pack = int((rr or {}).get("pack") or 1)
        units = float(a["qty"] or 0) * pack
        if per <= 0:
            return "came without an order -- no sale in %d days" % FLAG_SALE_DAYS
        r = OR.rule_for(con, a["sn"]) or {}
        cap = int(r.get("cover_cap_days") or 14) or 14
        days = ((exp or 0) + units) / per
        if days > 2 * cap:
            return "came without an order -- about %d days of stock with this bill (cap %d)" % (days, cap)
    except Exception as e:                                        # noqa: BLE001
        log("flag", e)
    return ""


# ------------------------------------------------------------------ the write (its own tables only, whole, one transaction)
def write(con, B, took=0.0):
    ensure(con)
    at = now_ist().replace(microsecond=0).isoformat()
    cur = con.cursor()
    cur.execute("BEGIN IMMEDIATE")
    try:
        cur.execute("DELETE FROM order_book_line")
        cur.execute("DELETE FROM order_book_event")
        cur.executemany("INSERT INTO order_book_line (line_id, order_id, sn, vendor, item, item_key, day, at, packs, pack_size, came_packs, state, reason,"
                        " drop_day, arrived_day, bill_no, scan_id, pending_order, other_dealer, flag, built_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        [(l["line_id"], l["order_id"], l["sn"], l["vendor"], l["item"], l["item_key"], l["day"], l["at"], l["packs"], l["pack_size"], l["came_packs"],
                          l["state"], l["reason"], l["drop_day"], l["arrived_day"], l["bill_no"], l["scan_id"], l["pending_order"], l["other_dealer"], l["flag"], at)
                         for l in B["lines"]])
        cur.executemany("INSERT INTO order_book_event (kind, at, sn, item, qty, ref, line_id, note) VALUES (?,?,?,?,?,?,?,?)",
                        [(e["kind"], e["at"], e["sn"], e["item"], e["qty"], e["ref"], e["line_id"], e["note"]) for e in B["events"]])
        for f in B.get("flags") or []:
            cur.execute("INSERT INTO order_book_event (kind, at, sn, item, qty, ref, line_id, note) VALUES ('flag',?,?,?,NULL,?,NULL,?)",
                        (f["day"], f["sn"], f["item"], f["ref"], f["why"]))
        cur.execute("INSERT INTO order_book_run (at, version, took_s, n_lines, n_events, counts, scans) VALUES (?,?,?,?,?,?,?)",
                    (at, VERSION, round(took, 2), len(B["lines"]), len(B["events"]), json.dumps(B["counts"], sort_keys=True), json.dumps(B["scans"], sort_keys=True)))
        old = [r[0] for r in cur.execute("SELECT id FROM order_book_run ORDER BY id DESC LIMIT -1 OFFSET 500")]
        for i in old:
            cur.execute("DELETE FROM order_book_run WHERE id=?", (i,))
        cur.execute("COMMIT")
    except Exception:
        cur.execute("ROLLBACK")
        raise
    return at


# ------------------------------------------------------------------ readers (K4b reads these; read the table only)
def lines(con, states=None):
    if not _has(con, "order_book_line"):
        return []
    q = "SELECT * FROM order_book_line" + ((" WHERE state IN (%s)" % ",".join("?" * len(states))) if states else "") + " ORDER BY at, line_id"
    rf = con.row_factory
    con.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in con.execute(q, tuple(states or ()))]
    finally:
        con.row_factory = rf


def line(con, lid):
    r = [l for l in lines(con) if int(l["line_id"]) == int(lid)]
    return r[0] if r else None


def open_units(con):
    """{item norm: dict(units, order_id, sent)} of the lines on the way / still to come -- the shape order_rules' on-the-way returns."""
    out = {}
    for l in lines(con, OPEN):
        e = out.setdefault(inorm(l["item"]), dict(units=0, order_id=l["order_id"], sent=l["day"]))
        e["units"] += max(0, int(round((float(l["packs"] or 0) - float(l["came_packs"] or 0)) * int(l["pack_size"] or 1))))
    return out


def counts(con):
    if not _has(con, "order_book_run"):
        return {}
    r = con.execute("SELECT at, counts FROM order_book_run ORDER BY id DESC LIMIT 1").fetchone()
    return dict(json.loads(r[1]), at=r[0]) if r else {}


def show(con):
    c = counts(con)
    if not c:
        return "no book yet"
    out = ["ORDER BOOK (shadow) built %s IST -- %s" % (c.pop("at"), " . ".join("%s %s" % (WORD.get(k, k), v) for k, v in sorted(c.items())))]
    for l in lines(con, OPEN + ("out_of_stock",)):
        out.append("  %-13s o%-4s %-28s %s -- %s" % (WORD[l["state"]], l["order_id"], str(l["item"])[:28], l["sn"][:18], l["reason"]))
    return "\n".join(out)


def main(argv):
    a = argv[1:]
    db = a[a.index("--db") + 1] if "--db" in a else DB_DEFAULT
    sp = a[a.index("--spine") + 1] if "--spine" in a else None
    if not a or a[0] not in ("build", "show", "line"):
        print("usage: order_book.py build|show|line ID [--db PATH] [--spine PATH] [--dry] [--no-scans]")
        return 2
    con = sqlite3.connect(db, timeout=60)
    try:
        if a[0] == "build":
            if os.path.exists(OFF) and "--dry" not in a:
                print("order_book: ALL_OFF -- nothing built")
                return 0
            if setting(con, "book.on", "1") != "1" and "--dry" not in a:
                print("order_book: book.on 0 -- nothing built")
                return 0
            t0 = time.monotonic()
            B = build(con, spine_path=sp, assets="--no-scans" not in a)
            took = time.monotonic() - t0
            if "--dry" in a:
                print(json.dumps(dict(B["counts"], scans=B["scans"]), sort_keys=True))
                return 0
            at = write(con, B, took)
            print("%s S1090 book: %d lines . %s . scans %s . %.1fs" % (at.replace("T", " ")[:16], len(B["lines"]), json.dumps(B["counts"], sort_keys=True),
                                                                      json.dumps(B["scans"], sort_keys=True), took))
        elif a[0] == "show":
            print(show(con))
        else:
            print(json.dumps(line(con, int(a[1])), default=str, indent=1))
    finally:
        con.close()
    return 0



# ------------------------------------------------------------------ S1178_BOOK_BILL_MATCH (kit A of S651_SHORT_SUPPLY_PLAN, F-2061)
S1178_WORD = "match"
S1178_MSG_VIAS = ("whatsapp",)                                    # order_judge.MSG_VIAS: a message order never takes a bill dated before its day


def _s1178_on(con):
    try:
        return S1178_WORD in [w.strip() for w in setting(con, "book.pages", "").split(",")]
    except Exception:                                             # noqa: BLE001
        return False


def _s1178_raw(con, ids):
    """{line_id: Marg's own bill number on the line} -- purchase_order_line.billed_bill_no, read only."""
    out = {}
    for i in range(0, len(ids), 400):
        part = ids[i:i + 400]
        for lid, bno in con.execute("SELECT id, billed_bill_no FROM purchase_order_line WHERE id IN (%s)" % ",".join("?" * len(part)), part):
            if bno is not None and str(bno).strip():
                out[int(lid)] = str(bno).strip()
    return out


def _s1178_claim(con, L, marg, give, K, events):
    """(a) Before the arrivals are shared out: a call / paper order line takes, from the Marg bill Marg's own match put on it, the lines of
    its medicine dated BEFORE the order's day (never more than the line's window back) -- oldest order first, never more than it ordered.
    The rest of that bill is shared out as before. Word off or any fault: nothing taken, the lines not marked."""
    try:
        if not _s1178_on(con):
            return 0
        cand = [x for x in L if x["via"] not in S1178_MSG_VIAS and x["status"] != "cancelled" and not x["arrived_by"].startswith("owner:")]
        raw = _s1178_raw(con, [x["line_id"] for x in cand]) if cand else {}
        by_bill = collections.defaultdict(list)
        for a in marg:
            by_bill[(a["sn"], a["bill_no"])].append(a)
        plan = []                                                 # worked out whole first; nothing is given until it is
        for x in sorted(cand, key=lambda y: (y["at"], y["line_id"])):
            bno = raw.get(x["line_id"])
            if not bno:
                continue
            for a in by_bill.get((x["sn"], bno), ()):
                if a["day"] < x["day"] and (_d(x["day"]) - _d(a["day"])).days <= x["win"] and K.keyset(a["item"]) & x["keys"]:
                    plan.append((x, a))
    except Exception as e:                                        # noqa: BLE001 -- fail-soft: nothing taken, nothing marked -- the book as before
        log("s1178", e)
        return 0
    for x in L:
        x["s1178"] = True
    n = 0
    for x, a in plan:
        if (a["qty"] or 0) > 0:
            left = give(a, [x], "Marg bill %s %s -- before the order: Marg's own match (rule c)" % (a["bill_no"], ddmm(a["day"])))
            a["qty"] = 0.0 if left is None else max(0.0, left)
            n += 1
    return n


def _s1178_other(last):
    """(b) {other_dealer, bill_no} of a 'came from X instead' arrival: the dealer always; the bill only when it is a Marg bill (no scan id)."""
    sn, _, bno = str(last[3] or "").partition("|")
    out = dict(other_dealer=(sn or None))
    if last[5] is None and bno.strip():
        out["bill_no"] = bno.strip()
    return out


# ---- S1500 (kit S1500_BOOK_BILL_BEFORE · Sanjeevni S742 · 20-Dec-2026 · S742_KIT6_PLAN_v2 kit 6a, his 'Ok' 05:13 IST) -------------------
#  (1) RULE c FOR EVERY ORDER. A dealer's Marg bill of the medicine dated up to arrival.back_days (default 2, the stock figure's own rule c)
#      BEFORE an order's day is that order's arrival, whatever the order's kind -- the WhatsApp order of 12-12 written after the goods came
#      on the bill of 11-12 (NARCOGEN FORTE, ONKET DT, FLUXIC P). Only a bill no open line could take waits: every bill is first shared
#      out as before; a bill that only lines dropped before its day (or nobody) could take, while a newer order of the medicine lies inside
#      the window, is held to the end of that newer order's own window -- so the newer order's own bill on or after its day comes first
#      (TYRO BR 278, not 274), but a bill after its drop does not (LOFTYPRED 80 INJ 135 keeps 226, not 244) -- and is then offered to those
#      newer orders (oldest first), then to the dropped lines as before ("came after the drop").
#      A call or paper order (written down after its goods came -- S1178's case) takes such a bill at once, as S1178 gave it from Marg's
#      own match (22 lines, every one within 2 days: JAKMAC 5 322 keeps 99145). So a newer order takes its bill before a line dropped
#      earlier (MEG QCS 418, not 343); a bill that served an older order never runs ahead (LINVIZ 600's spare 3 of bill 234). With no
#      newer order inside the window, every bill is shared exactly as before.
#  (2) S1178's raw read retired: the book no longer reads purchase_order_line.billed_bill_no (it will be written BY the book, kit 6b). Its
#      part (b) -- another dealer's Marg bill kept on a 'came from X instead' line -- stays, under the same 'match' word.
#  (3) HIS PICKS ARE EVENTS. His Hub "It is this Marg line" (s927_marg_line) and "Another item came instead" (s1075_sub_line, not undone):
#      the Marg bill line he picked is that order line's arrival, given to it before any other line shares the bill.
#  Switch: setting book.bill_before ('1' default, absent = 1); '0' = the book exactly as before S1500. Any fault in (3): no pick given.
S1500_KIT = "S1500_BOOK_BILL_BEFORE"


def _s1500_on(con):
    return setting(con, "book.bill_before", "1").strip() != "0"


def _s1500_back(con):
    try:
        return max(0, min(15, int(setting(con, "arrival.back_days", "2") or 2)))
    except ValueError:
        return 2


def _s1500_ahead(by_sn, a, K, back, room):
    """The lines a Marg bill may still answer as rule c: its dealer's orders of the medicine placed 1 to `back` days AFTER the bill's day,
    not cancelled, not overtaken by then, with room -- oldest first. [] when none."""
    d0 = _d(a["day"])
    ks = K.keyset(a["item"])
    out = []
    for x in by_sn.get(a["sn"], []):
        d1 = _d(x["day"])
        if x["status"] == "cancelled" or d0 is None or d1 is None or not (0 < (d1 - d0).days <= back) or not (x["keys"] & ks):
            continue
        s = x["sup_by"]
        if s is not None and s["day"] <= x["day"]:
            continue
        if room(x, x["day"]) > 0:
            out.append(x)
    out.sort(key=lambda y: (y["at"], y["line_id"]))
    return out


def _s1500_picks(con):
    """{line_id: (bill_no, the Marg item he picked)} -- his Hub picks (S927 marg_line, S1075 sub_line, never undone); read only."""
    out = {}
    if _has(con, "purchase_audit"):
        for ref, det in con.execute("SELECT ref, detail FROM purchase_audit WHERE action='s927_marg_line' ORDER BY id"):
            try:
                d = json.loads(det or "{}")
                out[int(ref)] = (str(d.get("bill") or ""), str(d.get("marg_item") or ""))
            except (ValueError, TypeError):
                continue
    if _has(con, "s1075_close"):
        for lid, how, bno, item, undone in con.execute("SELECT line_id, how, bill_no, marg_item, undone_at FROM s1075_close ORDER BY id"):
            if how in ("sub_line", "data:marg_line"):
                if undone:
                    out.pop(int(lid), None)
                elif bno:
                    out[int(lid)] = (str(bno), str(item or ""))
    return out


def _s1500_claim(con, L, marg, give, K, events):
    """S1178 (b) kept; (a) retired. His picks given first: the Marg bill line he picked, to that order line."""
    if _s1178_on(con):
        for x in L:
            x["s1178"] = True
    try:
        picks = _s1500_picks(con)
        if not picks:
            return 0
        byl = {x["line_id"]: x for x in L}
        n = 0
        for lid, (bno, item) in sorted(picks.items()):
            x = byl.get(lid)
            if x is None or x["status"] == "cancelled" or x["arrived_by"].startswith("owner:") or x["missing"]:
                continue
            hit = [a for a in marg if a["sn"] == x["sn"] and a["bill_no"] == bno and (a["qty"] or 0) > 0 and norm(a["item"]) == norm(item)]
            for a in hit[:1]:
                left = give(a, [x], "Marg bill %s %s -- your pick on the Hub" % (a["bill_no"], ddmm(a["day"])))
                a["qty"] = 0.0 if left is None else max(0.0, left)
                n += 1
        return n
    except Exception as e:                                        # noqa: BLE001 -- fail-soft: no pick given, the book as the rules make it
        log("s1500 picks", e)
        return 0
# ---- S1500 end -------------------------------------------------------------------------------------------------------------------------


# ---- S1501 (kit S1501_BOOK_WRITES · Sanjeevni S742 · 20-Dec-2026 · S742_KIT6_PLAN_v2 kit 6b, his 'Ok' 05:13 and 05:44 IST) ------------
#  ONE HAND WRITES THE ORDER LINE'S STATE. While setting book.writers_off is '1' (OFF at install; switch_s1501.sh on sets it with
#  book.write_from = that day), porders.detect_supplies no longer derives anything itself: it calls project() here, which writes THE BOOK'S
#  OWN ANSWER into the columns the old writers filled, so every page that still reads them (order_track.light_all, porders._on_order,
#  order_sheet._s619_may_ask, stock_watch, order_rules, order_sheet_pdf -- step 5 moves them to the book) reads the book.
#    For each book line with a Marg bill and goods come (came_packs > 0), ordered on/after book.write_from less WRITE_BACK_DAYS (14: an
#    order placed shortly before the switch whose bill Amir enters after it is still written; older history is left as it stands):
#      own dealer -- billed_qty / billed_units by that bill's own matched line (stock_figure.carried, rule a; porders._s628_packs: the bill's
#        whole packs, by tablets when the packings differ -- exactly what detect_supplies wrote), billed_bill_no, billed_date, detected_at;
#        and when nobody answered the line: supplied = billed_qty, short, arrived_by 'marg', arrived_at -- detect_supplies' own words;
#      another dealer ('came from X instead') -- other_supplier, other_bill_no, other_date, other_qty;
#    then porders._close_complete_orders(con, 'marg'): a sent order whose every line is answered becomes received, by S225's own door.
#    NEVER over a value already there (billed_bill_no / other_bill_no filled), never on a line reception marked missing or he marked never
#    came, never a scan's stamp as a bill. Every write keeps its before and after in order_book_write (undo_writes_s1501). Idempotent.
#  The book is built again first when its newest build is over BOOK_FRESH_MIN minutes old (an evening bill is written the same evening);
#  the cron's lock is shared, a held lock means the newest book is used as it stands. Any fault: nothing written, one stderr line.
S1501_KIT = "S1501_BOOK_WRITES"
BOOK_FRESH_MIN = 12
WRITE_BACK_DAYS = 14
S1501_DDL = ("CREATE TABLE IF NOT EXISTS order_book_write (id INTEGER PRIMARY KEY, line_id INTEGER NOT NULL, at TEXT NOT NULL, book_at TEXT,"
             " what TEXT NOT NULL, before_json TEXT NOT NULL, after_json TEXT NOT NULL, undone_at TEXT)")
S1501_COLS = ("billed_qty", "billed_bill_no", "billed_date", "billed_units", "detected_at", "supplied", "short", "arrived_by", "arrived_at",
              "other_supplier", "other_bill_no", "other_date", "other_qty")


def s1501_on(con):
    return setting(con, "book.writers_off", "0").strip() == "1" and bool(setting(con, "book.write_from", "").strip())


def _s1501_fresh(con):
    """Build the book again when its newest build is older than BOOK_FRESH_MIN minutes -- under the cron's own lock, never waiting for it."""
    r = con.execute("SELECT MAX(at) FROM order_book_run").fetchone() if _has(con, "order_book_run") else None
    try:
        if r and r[0] and (now_ist() - dt.datetime.fromisoformat(str(r[0])[:19])).total_seconds() < BOOK_FRESH_MIN * 60:
            return False
    except ValueError:
        pass
    if os.path.exists(OFF) or setting(con, "book.on", "1") != "1":
        return False
    import fcntl                                                  # noqa: PLC0415
    fh = open(os.environ.get("ORDER_BOOK_LOCK") or "/tmp/order_book.lock", "a")
    try:
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return False                                          # the cron is building it now: its book is used as it stands
        t0 = time.monotonic()
        B = build(con)
        write(con, B, time.monotonic() - t0)
        return True
    finally:
        fh.close()


def _s1501_row(con, lid):
    r = con.execute("SELECT %s FROM purchase_order_line WHERE id=?" % ", ".join(S1501_COLS), (lid,)).fetchone()
    return dict(zip(S1501_COLS, r)) if r else None


def project(con, who="book"):
    """Kit 6b: the book's answer written into the old columns (see the block's head). Returns the count of lines written."""
    if not s1501_on(con):
        return 0
    try:
        ensure(con)
        con.execute(S1501_DDL)
        _s1501_fresh(con)
        frm = setting(con, "book.write_from", "").strip()[:10]
        frm = (dt.date.fromisoformat(frm) - dt.timedelta(days=WRITE_BACK_DAYS)).isoformat()
        book_at = (con.execute("SELECT MAX(at) FROM order_book_run").fetchone() or [None])[0]
        rows = con.execute("SELECT b.line_id, b.item, b.sn, b.vendor, b.packs, b.pack_size, b.came_packs, b.bill_no, b.other_dealer, b.day, b.arrived_day,"
                           " o.created_at, l.supplied, l.missing, l.arrived_by, l.billed_bill_no, l.other_bill_no FROM order_book_line b"
                           " JOIN purchase_order_line l ON l.id=b.line_id JOIN purchase_order o ON o.id=b.order_id"
                           " WHERE b.came_packs > 0 AND COALESCE(b.bill_no,'')<>'' AND b.day >= ?"
                           " AND o.status<>'cancelled' ORDER BY b.line_id", (frm,)).fetchall()
        todo = [r for r in rows if not int(r[13] or 0) and not str(r[14] or "").startswith("owner:")
                and not (str(r[8] or "") and str(r[16] or "").strip()) and not (not str(r[8] or "") and str(r[15] or "").strip())]
        if not todo:
            _s1501_close(con)
            return 0
        import porders as PO                                      # noqa: PLC0415
        import stock_figure as SF                                 # noqa: PLC0415
        import stock_watch as SW                                  # noqa: PLC0415
        sw = SW.Spine()
        if not getattr(sw, "ok", False):
            log("s1501", "the spine could not be read -- nothing written")
            return 0
        n, t = 0, now_ist().replace(microsecond=0).isoformat()
        try:
            ctx = SF._ctx(con, sw, None)
            for lid, item, sn, vendor, packs, ps, came, bno, od, day, aday, created, sup, miss, aby, rb, rob in todo:
                bd = con.execute("SELECT MIN(bill_date) FROM purchase_line WHERE supplier_norm=? AND bill_no=? AND COALESCE(direction,'PURCHASE')='PURCHASE'",
                                 (od or sn, bno)).fetchone()[0]
                bd = str(bd or aday or "")[:10]
                before = _s1501_row(con, lid)
                if od:
                    con.execute("UPDATE purchase_order_line SET other_supplier=?, other_bill_no=?, other_date=?, other_qty=? WHERE id=? AND COALESCE(other_bill_no,'')=''",
                                (od, bno, bd, int(round(float(came or 0))), lid))
                    what = "other"
                else:
                    hit = SF.carried(con, sw, dict(line_id=lid, item=item, vendor=vendor, order_at=created, billed_bill_no=bno, billed_date=bd), ctx)
                    if hit and hit.get("how") == "a" and hit.get("qty") is not None:
                        q, units = PO._s628_packs(hit, ps)
                        bd = str(hit.get("date") or bd)[:10]
                    else:
                        q, units = int(round(float(came or 0))), None
                    if q <= 0 and not units:
                        continue
                    con.execute("UPDATE purchase_order_line SET billed_qty=?, billed_bill_no=?, billed_date=?, detected_at=?, billed_units=? WHERE id=?"
                                " AND COALESCE(billed_bill_no,'')=''", (q, str(bno), bd, t, units, lid))
                    if sup is None:
                        con.execute("UPDATE purchase_order_line SET supplied=?, short=?, arrived_by='marg', arrived_at=? WHERE id=? AND supplied IS NULL",
                                    (q, 1 if q < int(packs or 0) else 0, t, lid))
                    what = "billed"
                after = _s1501_row(con, lid)
                if after != before:
                    con.execute("INSERT INTO order_book_write (line_id, at, book_at, what, before_json, after_json) VALUES (?,?,?,?,?,?)",
                                (lid, t, book_at, what, json.dumps(before, default=str), json.dumps(after, default=str)))
                    try:
                        PO._audit(con, "marg", "line_book_written", lid, dict(item=item, bill=str(bno), what=what, kit=S1501_KIT))
                    except Exception:                             # noqa: BLE001
                        pass
                    n += 1
            con.commit()
        finally:
            try:
                sw.con.close()
            except Exception:                                     # noqa: BLE001
                pass
        _s1501_close(con)
        return n
    except Exception as e:                                        # noqa: BLE001 -- nothing half-written: what was not committed is rolled back
        try:
            con.rollback()
        except Exception:                                         # noqa: BLE001
            pass
        log("s1501 project", e)
        return 0


def _s1501_close(con):
    try:
        import porders as PO                                      # noqa: PLC0415
        PO._close_complete_orders(con, "marg")
    except Exception as e:                                        # noqa: BLE001
        log("s1501 close", e)


def undo_writes_s1501(con):
    """Every line project() wrote put back as it was (newest first) -- skipped where the line changed since. Returns (done, skipped)."""
    con.execute(S1501_DDL)
    done, skip = 0, []
    for wid, lid, before, after in con.execute("SELECT id, line_id, before_json, after_json FROM order_book_write WHERE undone_at IS NULL ORDER BY id DESC").fetchall():
        b, a, now = json.loads(before), json.loads(after), _s1501_row(con, lid)
        if now is None or any(str(now.get(k)) != str(a.get(k)) for k in S1501_COLS):
            skip.append(lid)
        else:
            con.execute("UPDATE purchase_order_line SET %s WHERE id=?" % ", ".join("%s=?" % k for k in S1501_COLS), tuple(b.get(k) for k in S1501_COLS) + (lid,))
            done += 1
        con.execute("UPDATE order_book_write SET undone_at=? WHERE id=?", (now_ist().replace(microsecond=0).isoformat(), wid))
    con.commit()
    return done, skip
# ---- S1501 end -------------------------------------------------------------------------------------------------------------------------


# ---- S1597 (kit S1597_BOOK_READS_FAMILY · Sanjeevni S762 · 24-Dec-2026 · S760_RESTART_PLAN kit B, plan v2.1 step 2g; F-2132's book half) -----
#  ONE MEDICINE UNDER SEVERAL MARG PACKS (med_names.families, S1594). A dealer's Marg bill line of one pack of a family is the arrival of
#  that dealer's order line of ANOTHER pack of the same family -- ONKET DT ordered 12-12, ONKET DT 15T billed 11-12: "came as ONKET DT 15T
#  (new pack) on bill 1339 11-12", never "not supplied".
#    Its own pack first: a bill line is offered to the other pack's lines ONLY when no open line of its own pack at that dealer could take
#    it (the rules exactly as before); then to the other pack's lines -- the same dealer, ordered up to arrival.back_days after the bill
#    (rule c) and at most LOOK_BACK days before it, not overtaken by a newer order by the bill's day; open lines oldest first, then the
#    dropped ones ("came after the drop").
#    Counted in tablets: a bill of 30 strips of 15 is 45 strips of 10 to an order in strips of 10 (never more than the line ordered); what
#    no line takes goes back to the bill, in its own strips, and is shared out as before.
#  Done before the bills are shared out (the claim hook S1500 put in _build -- _build itself is not edited); the reason's words by
#  _src_words. Switch: setting book.families ('1' default, absent = 1); '0' = the book exactly as before S1597. Any fault: nothing given.
S1597_KIT = "S1597_BOOK_READS_FAMILY"


def _s1597_on(con):
    return setting(con, "book.families", "1").strip() != "0"


def _s1597_open(x, a, back):
    """x may take bill line a by the book's own rules (cands + rule c): the same dealer, not cancelled, not his 'never came', not marked
    missing, ordered at most `back` days after the bill and LOOK_BACK before it, not overtaken by the bill's day."""
    if x["sn"] != a["sn"] or x["status"] == "cancelled" or x["arrived_by"].startswith("owner:") or x["missing"]:
        return False
    d0, d1 = _d(a["day"]), _d(x["day"])
    if d0 is None or d1 is None or (d1 - d0).days > back or (d0 - d1).days > LOOK_BACK:
        return False
    s = x["sup_by"]
    return not (s is not None and s["day"] <= max(a["day"], x["day"]))


def _s1597_family(con, L, marg, give, K, events):
    if not _s1597_on(con):
        return 0
    import med_names as MN                                        # noqa: PLC0415 -- the one place a family is known
    fams = MN.families(con)
    if not fams:
        return 0
    back = _s1500_back(con)
    n = 0
    for a in sorted(marg, key=lambda r: (r["at"], r["bill_no"])):
        if (a["qty"] or 0) <= 0:
            continue
        f = fams.get(MN.nm(a["item"]))
        if not f:
            continue
        packs = {MN.nm(k): v for k, v in (f.get("packs") or {}).items()}
        own, mem = MN.nm(a["item"]), set(packs)
        pa = packs.get(own)
        if not pa:
            continue
        xs = [x for x in L if _s1597_open(x, a, back) and MN.nm(x["item"]) in mem]
        if any(MN.nm(x["item"]) == own and x["packs"] - x["came"] > 0 for x in xs):
            continue                                              # its own pack has an open line: shared out as before
        other = [x for x in xs if MN.nm(x["item"]) != own and x["packs"] - x["came"] > 0]
        other.sort(key=lambda y: (1 if y["drop"] < a["day"] else 0, y["at"], y["line_id"]))
        word = "new pack" if own == MN.nm(f["current"]) else "older pack"
        for x in other:
            px = int(x["pack_size"] or 0) or int(packs.get(MN.nm(x["item"])) or 0)
            if px <= 0:
                continue
            q = float(a["qty"]) * float(pa) / float(px)
            left = give(dict(a, qty=q), [x], "Marg bill %s %s -- as %s (%s): %s strips of %s = %s of %s"
                        % (a["bill_no"], ddmm(a["day"]), a["item"], word, _n(a["qty"]), pa, _n(round(q, 2)), px))
            used = q - (0.0 if left is None else max(0.0, left))
            if used <= 0:
                continue
            x.setdefault("s1597", {})[str(a["bill_no"])] = (str(a["item"]), word)
            a["qty"] = max(0.0, float(a["qty"]) - used * float(px) / float(pa))
            n += 1
            if a["qty"] <= 1e-6:
                a["qty"] = 0.0
                break
    return n


_s1500_claim_before_s1597 = _s1500_claim


def _s1500_claim(con, L, marg, give, K, events):                 # noqa: F811 -- S1597: his picks first, then the pack families
    n = _s1500_claim_before_s1597(con, L, marg, give, K, events)
    try:
        n += _s1597_family(con, L, marg, give, K, events)
    except Exception as e:                                        # noqa: BLE001 -- fail-soft: nothing more given
        log("s1597 family", e)
    return n


_src_words_before_s1597 = _src_words


def _src_words(a, x):                                             # noqa: F811 -- S1597: "came as ONKET DT 15T (new pack) on bill ..."
    w = _src_words_before_s1597(a, x)
    fm = (x.get("s1597") or {}).get(str(a[3])) if a[2] == "marg" else None
    if fm and w.startswith("came on bill "):
        return "came as %s (%s) on bill %s" % (fm[0], fm[1], w[len("came on bill "):])
    return w
# ---- S1597 end -------------------------------------------------------------------------------------------------------------------------


if __name__ == "__main__":
    sys.exit(main(sys.argv))
