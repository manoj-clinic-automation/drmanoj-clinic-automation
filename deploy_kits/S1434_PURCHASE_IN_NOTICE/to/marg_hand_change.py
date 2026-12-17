#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
marg_hand_change.py -- S706_HAND_CHANGE_WATCH (05-Nov-2026, Sanjeevni session 386; D828).

THE OWNER, 05-Nov-2026 10:05-10:36 IST: the stock differences "point to some unauthorized and unwanted activity ... changing the stocks
without my knowledge"; "make it tell me the next morning, naming the item and the day and the quantities shifted"; "this table ... goes to my
stock expiry page as a section on top, collapsed, with an alert so I open when needed".

WHAT IT FINDS: a change of Marg's stock that nothing in the system explains -- no sale, no sale return, no purchase, no purchase return, no
filed voucher of Amir's.  Per item, over Marg's daily closings (spine.db sp_close), E = Marg - the spine's own balance - Amir's filed vouchers
to that day.  A step in E between two closings is a shift.  NOT a hand change:
  * a purchase bill the system holds that Marg's closing did not have yet (the step equals minus one, two or three purchase lines of the
    last week) -- remembered as OWED, and Marg's later catch-up (a rise) pays it off first;
  * a step undone by the opposite step within the next three closings (a voucher filed a day late, a late keying);
  * two items moving the same quantity in opposite directions on the same closing whose names hold the same letters -- a RENAME in Marg
    (kept as kind 'rename': no stock moved, not announced).
A FALL is judged as soon as the closing's sales are in (the next morning).  A RISE is judged only once the purchase reports cover that day
(a delivery keyed before its bill reached the server must never be called a hand change).  Nothing before hand.from_day is judged.
Everything is recomputed from the spine at every refresh; a row that is no longer found (a late voucher, a late purchase return) is marked
'explained'; a row whose E has come back to its value before the shift is 'put right'.

WRITES ONLY its own table marg_hand_change and its setting rows.  Reads spine.db and finance.db's filed vouchers READ-ONLY (spine_build's own
reader).  Called by owner_notice's five-minute tick (refresh, only when the spine was rebuilt); the owner's Expiry watch page reads the table.

    /root/wa/venv/bin/python3 -B marg_hand_change.py show            (the rows)
    /root/wa/venv/bin/python3 -B marg_hand_change.py dry             (what it finds now; writes nothing)
    /root/wa/venv/bin/python3 -B marg_hand_change.py refresh         (recompute and store)
OFF: /root/finance/_off/ALL_OFF, /root/finance/spine/OFF, or the setting hand.on = off.
"""
import bisect
import collections
import datetime as dt
import itertools
import json
import os
import re
import sqlite3
import sys

KIT = "S706_HAND_CHANGE_WATCH"
KIT2 = "S812_MARG_WATCH_STOCK"                   # S812 (13-Nov-2026): the records behind a move, the late bill, the rupees, the floor
HERE = os.path.dirname(os.path.abspath(__file__))
SPINE_DIR = os.path.join(HERE, "spine")
LIVE_DB = "/root/finance/finance.db"
SPINE_DB = os.environ.get("SPINE_DB") or os.path.join(SPINE_DIR, "spine.db")
RULES = os.path.join(SPINE_DIR, "spine_rules.json")
OFF_FLAGS = (os.path.join(HERE, "_off", "ALL_OFF"), os.path.join(SPINE_DIR, "OFF"))
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
PAGE = "/finance/sanjeevni/expiry"
TOL = 0.5

SETTINGS = (
    ("hand.on", "on", "S706: Marg stock changed with no bill, sale or voucher -- found, kept for the Expiry watch, told next morning (on / off)"),
    ("hand.from_day", "2026-10-16", "S706: no shift before this day is judged (count #1's vouchers were keyed 4-15 Oct; Marg and the app disagree by days before it)"),
    ("hand.new_days", "3", "S706: a row found within this many days counts as NEW on the page's red badge"),
    ("hand.built_seen", "", "S706: the spine build last read (set by the refresh)"),
    ("hand.since", "", "S706: set by the first fill -- rows found then are the history: on the page, never announced"),
    ("hand.floor_rs", "0", "S812 (D943): a counted move worth less than this many rupees is listed on the Marg watch, never told; 0 = none"),
    ("hand.s812_since", "", "S812: set by its first run -- a move it finds then that was never stored is history: on the page, never told"),
    ("hand.last_run", "", "S812: the last refresh -- what it read"),
)

SCHEMA = ("CREATE TABLE IF NOT EXISTS marg_hand_change (id INTEGER PRIMARY KEY, k20 TEXT NOT NULL, item TEXT NOT NULL, kind TEXT NOT NULL, "
          "day_from TEXT NOT NULL, day_to TEXT NOT NULL, marg_from REAL, marg_to REAL, system_moved REAL, shift REAL NOT NULL, pair_item TEXT, "
          "found_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open', status_at TEXT, hist INTEGER NOT NULL DEFAULT 0, UNIQUE (k20, day_to, kind))")
EXTRA_COLS = (("rec_kind", "TEXT"), ("rec_ref", "TEXT"), ("rec_note", "TEXT"), ("owed_paid", "REAL"), ("rate_p", "INTEGER"), ("value_p", "INTEGER"))   # S812, additive

# The owner's table of 05-Nov (S386, from S705's read of the live spine): why and the remedy, in his words-level English, by Marg's 20-letter key.
NOTES = {
    "ANKLE BINDER TYNOR X": ("Renamed in Marg around 10 Oct (TYNOR XL to XL TYNOR); the system sees two items.", "Mine: join the two names. Nets to zero; no Marg change."),
    "ANKLE BINDER XL TYNO": ("Renamed in Marg around 10 Oct (TYNOR XL to XL TYNOR); the system sees two items.", "Mine: join the two names. Nets to zero; no Marg change."),
    "VFER 500": ("Renamed in Marg 27-28 Oct (VFER 500 to V FER 500).", "Mine: join the names. The -14 left is Amir's earlier voucher, already explained."),
    "V FER 500": ("Renamed in Marg 27-28 Oct (VFER 500 to V FER 500).", "Mine: join the names. The -14 left is Amir's earlier voucher, already explained."),
    "CARTILOX SACHET": ("Changed by hand in Marg, 3 to 0 (24-25 Oct); no bill, sale or voucher.", ""),
    "CAST SHOE L TYNOR": ("Changed by hand in Marg, 1 to 0 (24-25 Oct); Amir's voucher was filed on size M.", ""),
    "EXLAIN A": ("Changed by hand in Marg, 12 to 0 (24-25 Oct).", ""),
    "RUNVACE TP": ("Changed by hand in Marg, 2 to 0 (24-25 Oct).", ""),
    "KNEE SUPPORT L HINGE": ("Changed by hand in Marg, 4 to 2 (24-25 Oct).", ""),
    "KNEE SUPPORT M HINGE": ("Changed by hand in Marg, 3 to 2 (24-25 Oct).", ""),
    "KNEE IMMOBILIZER L U": ("Changed by hand in Marg, 0 to 1 (24-25 Oct).", ""),
    "KNEE IMMOBILIZER M T": ("The sale of 24 Oct did not reduce Marg's stock.", ""),
    "CCM": ("Amir's voucher says -3; Marg moved -2.", ""),
    "ENZOMAC OINTMENT": ("Amir's voucher was filed on ENZOMAC PLUS, not the ointment.", ""),
    "GLI-ME SR1": ("Marg was below zero (-27: sold more than ever bought), then reset to 0 by hand.", "Shelf count decides. The purchase was never entered under this name."),
    "NORTIMER TAB": ("Marg was below zero (-9), then reset to 81 by hand.", "Shelf count decides. The purchase was never entered under this name."),
    "POWERGESIC 200 PATCH": ("Marg was below zero (-1), then reset by hand.", "Shelf count decides. The purchase was never entered under this name."),
}
NOTES_DAY = {"ANKLE BINDER TYNOR X": "2026-10-10", "ANKLE BINDER XL TYNO": "2026-10-10", "VFER 500": "2026-10-28", "V FER 500": "2026-10-28",
             "CARTILOX SACHET": "2026-10-25", "CAST SHOE L TYNOR": "2026-10-25", "EXLAIN A": "2026-10-25", "RUNVACE TP": "2026-10-25",
             "KNEE SUPPORT L HINGE": "2026-10-25", "KNEE SUPPORT M HINGE": "2026-10-25", "KNEE IMMOBILIZER L U": "2026-10-25",
             "KNEE IMMOBILIZER M T": "2026-10-25", "ENZOMAC OINTMENT": "2026-10-25", "GLI-ME SR1": "2026-10-25", "NORTIMER TAB": "2026-10-25",
             "POWERGESIC 200 PATCH": "2026-10-07"}   # S812 (F-1270): the closing each note was written for; CCM's note fitted none of its rows
NOTES_TO = "2026-11-04"          # the cold review's S5: the owner's table explains the shifts up to S705's read, not a later one
REMEDY = ("Count the shelf. Shelf = Marg: Marg is right, I record it in the system (nothing in Marg). Shelf = the system: Amir puts it back "
          "with one Marg voucher. Neither: it goes to your Loss desk.")
REMEDY_RENAME = "Mine: join the two names. No stock moved; no Marg change."


def now_ist():
    return dt.datetime.now(IST).replace(microsecond=0)


def stamp(t):
    return t.strftime("%Y-%m-%d %H:%M:%S")


def K(n):
    return re.sub(r"\s+", " ", (n or "").strip())[:20].strip()


def dmon(iso):
    try:
        d = dt.date.fromisoformat(str(iso)[:10])
        return "%d-%s" % (d.day, d.strftime("%b"))
    except ValueError:
        return str(iso or "")


def num(x):
    x = round(float(x or 0), 3)
    return ("%d" % x) if x == int(x) else ("%g" % x)


def snum(x):
    x = round(float(x or 0), 3)
    return ("+" if x > 0 else "") + num(x)


def setting(con, key):
    default = next((d for k, d, _n in SETTINGS if k == key), "")
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    except sqlite3.Error:
        return default
    return default if r is None or r[0] is None else str(r[0])


def ensure(con):
    con.execute(SCHEMA)
    have = {r[1] for r in con.execute("PRAGMA table_info(marg_hand_change)")}
    for c, t in EXTRA_COLS:                                    # S812: added columns; kind, status and the key keep their meaning
        if c not in have:
            con.execute("ALTER TABLE marg_hand_change ADD COLUMN %s %s" % (c, t))
    for k, v, note in SETTINGS:
        con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, note))
    con.commit()


def off(con=None):
    for p in OFF_FLAGS:
        if os.path.exists(p):
            return os.path.basename(p)
    if con is not None and setting(con, "hand.on").strip().lower() != "on":
        return "hand.on"
    return ""


def _anagram(a, b):
    sa, sb = sorted(re.sub(r"[^A-Z0-9]", "", (a or "").upper())), sorted(re.sub(r"[^A-Z0-9]", "", (b or "").upper()))
    return bool(sa) and sa == sb


def _vouchers(finance_db):
    """Amir's filed vouchers {name: [(iso day, units)]} through the spine's own reader (S704; read-only, fail-soft -> {})."""
    if not finance_db:
        return {}
    path = list(sys.path)
    try:
        if SPINE_DIR not in sys.path:
            sys.path.insert(0, SPINE_DIR)
        import spine_build                                        # noqa: PLC0415
        return dict(spine_build.filed_vouchers(finance_db))
    except Exception:                                             # noqa: BLE001
        return {}
    finally:
        sys.path[:] = path


def _days(a, b):
    """ISO days a..b inclusive ('' or a bad date -> [])."""
    try:
        x, y = dt.date.fromisoformat(str(a)[:10]), dt.date.fromisoformat(str(b)[:10])
    except ValueError:
        return []
    return [(x + dt.timedelta(days=j)).isoformat() for j in range(0, (y - x).days + 1)] if y >= x else []


def _amir_days(finance_db):
    """Amir's punched days (amir_day) -- only he keys purchases and returns in Marg.  None when unreadable: then every day counts as his."""
    if not finance_db:
        return None
    try:
        con = sqlite3.connect("file:%s?mode=ro" % finance_db, uri=True, timeout=30)
        try:
            if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='amir_day'").fetchone():
                return None
            return {str(r[0])[:10] for r in con.execute("SELECT day FROM amir_day")}
        finally:
            con.close()
    except sqlite3.Error:
        return None


def _filed_count(finance_db):
    """How many voucher batches the spine's reader should return (B3; R2's N4: the reader's own rule -- the newest row of each batch carries
    a number, the batch is not voided, it has lines).  -1 when unreadable."""
    try:
        con = sqlite3.connect("file:%s?mode=ro" % finance_db, uri=True, timeout=30)
        try:
            have = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"stock_voucher_entered", "stock_voucher_line"} <= have:
                return 0 if "stock_voucher_entered" not in have else (
                    1 if con.execute("SELECT 1 FROM stock_voucher_entered WHERE TRIM(COALESCE(marg_voucher_no,'')) <> '' LIMIT 1").fetchone() else 0)
            state = {}
            for cid, rno, kind, bno, vno in con.execute("SELECT count_id, round_no, kind, batch_no, marg_voucher_no FROM stock_voucher_entered ORDER BY id"):
                state[(cid, rno, kind, bno)] = vno
            void = set()
            if "stock_voucher_void" in have:
                void = {tuple(r) for r in con.execute("SELECT count_id, round_no, kind, batch_no FROM stock_voucher_void")}
            lines = {tuple(r) for r in con.execute("SELECT DISTINCT count_id, round_no, kind, batch_no FROM stock_voucher_line WHERE item <> ''")}
            return sum(1 for k, v in state.items() if str(v or "").strip() and k not in void and k in lines)
        finally:
            con.close()
    except sqlite3.Error:
        return -1


def _factor_map(sp):
    """Units per Marg quantity, per item, from the spine's own purchase lines (units / (qty + free)); else the packing '1*N' of a LOOSE item; else 1."""
    seen = collections.defaultdict(collections.Counter)
    for k, q, f, u in sp.execute("SELECT k20, qty, free, units FROM sp_purchase_line"):
        qf = float(q or 0) + float(f or 0)
        if qf > 0 and u:
            seen[k][round(float(u) / qf, 3)] += 1
    out = {k: c.most_common(1)[0][0] for k, c in seen.items()}
    for k, pk, uk in sp.execute("SELECT k20, packing, unit_kind FROM sp_item"):
        if k in out:
            continue
        m = re.search(r"\*\s*(\d+)", str(pk or ""))
        out[k] = float(m.group(1)) if (str(uk or "").upper() == "LOOSE" and m) else 1.0
    return out


def _rate_map(sp):
    """S812: the item's newest purchase net rate per unit, in paise (sp_purchase_line); an item never bought has none -- shown 'no rate', never Rs 0."""
    out = {}
    for k, d, u, n in sp.execute("SELECT k20, date, units, net_amount_p FROM sp_purchase_line WHERE COALESCE(direction,'PURCHASE')='PURCHASE' "
                                 "AND units > 0 AND net_amount_p > 0 ORDER BY date"):
        out[k] = int(round(float(n) / float(u)))
    return out


def _tk(stamp):
    try:
        return dt.datetime.strptime(str(stamp or "")[:15], "%Y%m%d-%H%M%S")
    except ValueError:
        return None


def _b_records(finance_db, sp, Z, factor):
    """S812 matcher 1 -- the bills changed after their day, from the Marg watch's own compare (marg_billwatch, no paper), as stock per item:
    [dict(k, delta, side, kind, ref, note, bill_day, was_day, now_day)].  delta = what the change did to Marg's stock, in the spine's units.
    A removed sale bill: the units the spine still holds for it (it gives them back).  A changed or removed purchase bill: now - was, per item,
    (quantity + free) x the item's units.  -> (records, None) or ([], why) -- fail-soft: without them matcher 1 simply finds nothing."""
    if not finance_db:
        return [], "no finance database"
    path = list(sys.path)
    try:
        if HERE not in sys.path:
            sys.path.insert(0, HERE)
        import marg_billwatch as BW                               # noqa: PLC0415
        con = sqlite3.connect("file:%s?mode=ro" % finance_db, uri=True, timeout=30)
        try:
            pur, _p = BW.compare(BW.purchase_exports(con), "purchase", BW.stock_names(con))
            sal, _s = BW.compare(BW.sale_exports(con), "sale", None, part_rule=False, record_kinds=BW.RECORD_KINDS + ("amount",))
            try:
                acts = BW.acts(con)
            except Exception:                                     # noqa: BLE001 -- his decisions are words on the row, never a gate
                acts = {}
        finally:
            con.close()
    except Exception as e:                                        # noqa: BLE001
        return [], ("%s: %s" % (e.__class__.__name__, e))[:120]
    finally:
        sys.path[:] = path

    def day(x):
        t = _tk(x)
        return t.date() if t else None
    out = []
    for f in sal:
        if f.get("kind") != "gone":
            continue
        per = collections.defaultdict(float)
        for k, u in sp.execute("SELECT k20, units FROM sp_move WHERE kind='SALE' AND ref=? AND date=?", (f["no"], f["date"])):
            per[k] += float(u or 0)
        a = acts.get(BW.fkey(f)) or {}
        said = {"stands": " You decided: the sale stands (the bill goes back into Marg).",
                "cancelled": " You decided: the sale was cancelled (the goods came back)."}.get(a.get("decision") if a.get("action") == "close" else "", "")
        for k, u in per.items():
            if abs(u) >= TOL:
                out.append(dict(k=k, delta=round(-u, 3), side="sale", kind="gone", ref="sale bill %s" % f["no"],
                                note="Sale bill %s (%s) was removed in Marg after its day; its %s came back into Marg's stock.%s"
                                % (f["no"], dmon(f["date"]), num(-u), said),
                                bill_day=f["date"], was_day=day(f.get("was_stamp")), now_day=day(f.get("now_stamp"))))
    for f in pur:
        if f.get("kind") not in ("changed", "gone"):
            continue
        per = collections.defaultdict(float)
        for side, sign in (("was", -1), ("now", 1)):
            b = f.get(side) or {}
            for l in b.get("lines") or []:
                k = Z(l["item"])
                per[k] += sign * (float(l["qty"] or 0) + float(l["free"] or 0)) * factor.get(k, 1.0)
        who = " ".join(str(f["sup"]).split()).title()
        for k, u in per.items():
            if abs(u) >= TOL:
                out.append(dict(k=k, delta=round(u, 3), side="purchase", kind=f["kind"], ref="%s bill %s" % (who, f["no"]),
                                note="%s bill %s (%s) was %s in Marg after its day: %s %s on this item." % (
                                    who, f["no"], dmon(f["date"]), "removed" if f["kind"] == "gone" else "changed", snum(u),
                                    "units" if abs(u) != 1 else "unit"),
                                bill_day=f["date"], was_day=day(f.get("was_stamp")), now_day=day(f.get("now_stamp"))))
    return out, None


SIBLING_NOTES = {"CAST SHOE L TYNOR", "ENZOMAC OINTMENT"}   # the owner's 05-Nov notes that name a voucher filed on a sibling (3c)
VOUCHER_BACK_DAYS = 14   # S812: a filed voucher carries the day it was filed; Amir may key it into Marg up to two weeks later


def _stem(name):
    w = re.findall(r"[A-Z0-9]+", str(name or "").upper())
    if not w:
        return ""
    return w[0] if len(w[0]) >= 4 else " ".join(w[:2])


def _newer_bill(lst, d0, d1, fall, paid_now):
    """S1433 -- two purchase bills crossing on one closing: Marg takes in bills it still owed AND lacks a bill of this very window, so the
    step is (owed bills taken in) - (the newer bill) and equals no single bill.  fall > 0 is the step's size; paid_now is what Marg still owed.
    -> the newer bill's units, when one to three purchase lines dated inside the window (d0, d1] equal the fall + ALL that was owed; else 0.
    Only the whole owed amount is tried: a part of it could be made to fit a real hand change."""
    pl = [u for pd, u in lst if d0 < pd <= d1]
    want = fall + paid_now
    if not pl or len(pl) > 12:
        return 0.0
    for r in (1, 2, 3):
        for c in itertools.combinations(pl, r):
            if abs(want - sum(c)) < TOL:
                return float(sum(c))
    return 0.0


def compute(spine_path=SPINE_DB, finance_db=LIVE_DB, from_day="2026-10-16", rules_path=RULES):
    """-> (rows, info).  Reads only.  rows: dicts k20, item, kind ('hand' | 'rename'), day_from, day_to, marg_from, marg_to, system_moved,
    shift, pair_item, settled -- and (S812) rec_kind, rec_ref, rec_note (the record behind the move, when there is one: such a row is
    'explained after all', D914 -- listed, never counted, never told), owed_paid, rate_p, value_p.
    info['explain'] = {(k20, day): (rec_kind, rec_ref, rec_note)} for steps a record absorbed whole, so a stored row that vanishes is named.
    Raises RuntimeError when Amir's filed vouchers cannot be read (nothing may be judged without them).
    A closing step is JUDGED only when: the sale exports cover every day of its window (an accepted SALE_BILLWISE range -- Sundays too);
    for a RISE, and for a FALL whose window holds an Amir day (only he keys purchases and returns), the purchase exports (bill-wise AND
    item-wise) cover the window and the week before it -- and (S812, F-1278) for a RISE an item-wise purchase export TAKEN AFTER that
    closing was printed exists.  A closing printed with under 90% of its neighbours' items is skipped (a partial print).  Unjudged steps
    still pair renames, so a rename's falling half is never told alone; and (S812, F-1279) still note a purchase Marg has not taken in yet,
    so Marg's later catch-up is paid from it."""
    sp = sqlite3.connect("file:%s?mode=ro" % spine_path, uri=True, timeout=30)
    try:
        meta = {r[0]: r[1] for r in sp.execute("SELECT key, value FROM sp_meta")}
        names = {}
        for k, n in sp.execute("SELECT k20, name FROM sp_item ORDER BY last_seen"):
            names[k] = n or k
        alias = {a: t for a, t, kind in sp.execute("SELECT alias, k20, kind FROM sp_alias") if kind != "rename_family"}
        try:
            fam = json.load(open(rules_path)).get("families", {}) or {}
        except (OSError, ValueError):
            fam = {}

        def Z(n):
            k = K(n)
            k = alias.get(k, k)
            t = fam.get(k, k)
            return t if isinstance(t, str) else k
        op = sp.execute("SELECT MIN(date) FROM sp_move WHERE kind='OPENING'").fetchone()[0] or "0000"
        cnt = {d: n for d, n in sp.execute("SELECT as_on, COUNT(*) FROM sp_close WHERE as_on > ? GROUP BY as_on", (op,))}
        allc = sorted(cnt)
        closings = []
        for i, d in enumerate(allc):                               # the cold review's S4: a partial print is not a closing
            nb = sorted(cnt[x] for x in allc[max(0, i - 3):i] + allc[i + 1:i + 4])
            med = nb[len(nb) // 2] if nb else 0
            if med and cnt[d] < 0.9 * med:
                continue
            closings.append(d)
        M = collections.defaultdict(dict)
        keep = set(closings)
        cmd5 = {}
        for d, k, u, sm in sp.execute("SELECT as_on, k20, units, source_md5 FROM sp_close WHERE as_on > ?", (op,)):
            if d in keep:
                M[k][d] = float(u or 0)
                cmd5.setdefault(d, sm)
        stamps = {m: s for m, s in sp.execute("SELECT md5, stamp FROM sp_export")}
        ctaken = {d: _tk(stamps.get(m)) for d, m in cmd5.items()}    # when each closing was printed (S812, F-1278): the print the spine used
        moves = collections.defaultdict(list)
        purch = collections.defaultdict(list)
        rets = collections.defaultdict(list)
        sales = collections.defaultdict(list)
        for k, d, kind, u, ref in sp.execute("SELECT k20, date, kind, units, ref FROM sp_move"):
            moves[k].append((d, float(u or 0)))
            if kind == "PURCHASE" and (u or 0) > 0:
                purch[k].append((d, float(u)))
            elif kind == "PURCHASE_RETURN" and (u or 0) < 0:
                rets[k].append((d, -float(u)))
            elif kind == "SALE" and (u or 0) < 0:
                sales[k].append((d, float(u), ref))

        def cover(fams):
            out = set()
            for a, b in sp.execute("SELECT date_from, date_to FROM sp_export WHERE ok=1 AND family IN (%s)" % ",".join("?" * len(fams)), fams):
                out.update(_days(a, b))
            return out
        sale_cov = cover(("SALE_BILLWISE",))
        pur_cov = cover(("PURCHASE_BILLWISE",)) & cover(("PURCHASE_ITEMWISE", "PURCHASE_BILLITEMWISE"))
        pur_taken = [t for t in (_tk(s) for s, in sp.execute(
            "SELECT stamp FROM sp_export WHERE ok=1 AND family IN ('PURCHASE_ITEMWISE','PURCHASE_BILLITEMWISE')")) if t]
        last_pur_taken = max(pur_taken) if pur_taken else None
        factor = _factor_map(sp)
        rate = _rate_map(sp)
        frees = collections.defaultdict(list)
        for k, d, fr, b in sp.execute("SELECT k20, date, free, bill FROM sp_purchase_line WHERE COALESCE(direction,'PURCHASE')='PURCHASE' AND free > 0"):
            frees[k].append((d, float(fr) * factor.get(k, 1.0), b))
        brecs, b_why = _b_records(finance_db, sp, Z, factor)
        for nm, val, ason in sp.execute("SELECT name, value, as_on FROM sp_item_fact WHERE fact='p_rate' ORDER BY as_on"):
            k = Z(nm)                                              # else Marg's own purchase rate per pack (its newest Item list), per unit
            if k in rate:
                continue
            try:
                v = float(val)
            except (TypeError, ValueError):
                continue
            if v > 0:
                rate["~" + k] = int(round(v * 100 / max(factor.get(k, 1.0), 1.0)))
    finally:
        sp.close()
    B = collections.defaultdict(list)
    for r in brecs:
        B[r["k"]].append(r)
    filed = _filed_count(finance_db) if finance_db else 0
    vraw = _vouchers(finance_db)
    if filed < 0 or (filed > 0 and not vraw):
        raise RuntimeError("Amir's filed vouchers could not be read (%s batches on file) -- nothing judged" % filed)
    V = collections.defaultdict(list)
    for vname, rows in vraw.items():
        for vd, vu in rows:
            if vd and vd > op:
                V[Z(vname)].append((vd, float(vu or 0)))
    amir = _amir_days(finance_db)
    n = len(closings)
    win = [[]] + [_days((dt.date.fromisoformat(closings[i - 1]) + dt.timedelta(days=1)).isoformat(), closings[i]) for i in range(1, n)]
    sales_ok = [False] + [bool(win[i]) and all(x in sale_cov for x in win[i]) for i in range(1, n)]
    pur_ok = [False] + [all(x in pur_cov for x in _days((dt.date.fromisoformat(closings[i - 1]) - dt.timedelta(days=7)).isoformat(), closings[i]))
                        for i in range(1, n)]
    pur_after = [False] + [bool(last_pur_taken) and (ctaken.get(closings[i]) is None or last_pur_taken > ctaken[closings[i]])
                           for i in range(1, n)]
    amir_in = [True] + [amir is None or any(x in amir for x in win[i]) for i in range(1, n)]
    explain = {}

    def _iso(d, plus=0):
        return (d + dt.timedelta(days=plus)).isoformat() if d else ""

    def brec_for(k, i, dlt, used, exact_only=False):
        """matcher 1: (record, exact?) for the step i of item k -- the same units, in the edit's window; or, for a purchase bill, the
        opposite units at the bill's own entry; or (a part) a record inside a larger move, in the edit's window."""
        lo, hi = closings[i - 1], closings[i]
        part = None
        for x, r in enumerate(B.get(k, [])):
            try:
                bd = dt.date.fromisoformat(str(r["bill_day"])[:10])
            except ValueError:
                continue                                           # a bill with no readable date explains nothing (never raises)
            wd = r["was_day"] or bd
            nd = r["now_day"] or wd
            edit_ok = hi >= _iso(wd, -1) and lo <= _iso(nd)
            orig_ok = r["side"] == "purchase" and hi >= _iso(bd, -1) and lo <= _iso(wd)
            if edit_ok and (x, "e") not in used and abs(dlt - r["delta"]) < TOL:
                used.add((x, "e"))
                return r, True
            if orig_ok and not exact_only and (x, "o") not in used and abs(dlt + r["delta"]) < TOL:
                used.add((x, "o"))
                return dict(r, note=r["note"] + " The move here is its first entry, before the change."), True
            if part is None and edit_ok and (x, "e") not in used and abs(r["delta"]) < abs(dlt) - TOL and abs(r["delta"]) <= max(2.0, 0.2 * abs(dlt)):
                part = (x, r)
        if part is not None and not exact_only:
            used.add((part[0], "e"))
            return part[1], False
        return None, False
    cand = []
    for k in set(M) | {k for k in moves if any(d > op for d, _u in moves[k])}:
        mv = sorted(moves.get(k, []))
        vv = sorted(V.get(k, []))
        mvd, mvc = [d for d, _u in mv], list(itertools.accumulate(u for _d, u in mv))
        vvd, vvc = [d for d, _u in vv], list(itertools.accumulate(u for _d, u in vv))
        E, m_, s_ = [], [], []
        for d in closings:
            i_m, i_v = bisect.bisect_right(mvd, d), bisect.bisect_right(vvd, d)
            s = mvc[i_m - 1] if i_m else 0.0
            v = vvc[i_v - 1] if i_v else 0.0
            m = M.get(k, {}).get(d, 0.0)
            E.append(m - s - v)
            m_.append(m)
            s_.append(s + v)
        steps = [(i, round(E[i] - E[i - 1], 3)) for i in range(1, n) if abs(E[i] - E[i - 1]) >= TOL]
        skip = set()
        for x, (i, dlt) in enumerate(steps):                      # a step undone within the next three closings
            if i in skip:
                continue
            for j, dj in steps[x + 1:]:
                if j > i + 3:
                    break
                if j not in skip and abs(dlt + dj) < TOL:
                    skip.update((i, j))
                    explain[(k, closings[i])] = explain[(k, closings[j])] = (
                        "undone", "", "Undone by %s: %s, then %s (a voucher or a bill keyed a day late)." % (
                            dmon(closings[j]), snum(dlt), snum(dj)))
                    break
        owed = owed_r = 0.0
        res = []                                                   # the residual of each step once purchase / return timing is paid
        used = set()
        for i, dlt in steps:
            if i in skip:
                continue
            d1 = closings[i]
            lo = (dt.date.fromisoformat(closings[i - 1]) - dt.timedelta(days=7)).isoformat()

            def hit(lst):
                pl = [u for pd, u in lst if lo < pd <= d1]
                return len(pl) <= 12 and any(abs(abs(dlt) - sum(c)) < TOL for r in (1, 2, 3) for c in itertools.combinations(pl, r))
            rec, exact = brec_for(k, i, dlt, used, exact_only=True)   # S812 matcher 1 FIRST, the edit itself: its units never pay a late bill
            if rec is not None:
                res.append(dict(i=i, dlt=dlt, adj=dlt, judged=True, paid=0.0, rec=("bill", rec["ref"], rec["note"]), part=[]))
                continue
            if not sales_ok[i]:                                    # S812 (F-1279): not judged, but a bill Marg has not taken in yet is
                if dlt < 0 and hit(purch.get(k, [])):              # still noted, so Marg's catch-up is paid from it
                    owed += -dlt
                continue
            paid = 0.0
            if dlt < 0:
                pay = min(owed_r, -dlt)                            # Marg takes a return in later than its bill date
                owed_r -= pay
                paid = -pay
                dlt = round(dlt + pay, 3)
                if dlt > -TOL:
                    explain[(k, d1)] = ("timing", "", "A purchase return Marg took in later than its date (%s)." % snum(-pay))
                    continue
                if hit(purch.get(k, [])):                          # a bill the system holds that Marg's closing did not have yet
                    owed += -dlt
                    explain[(k, d1)] = ("timing", "", "A purchase bill the system holds that Marg had not taken in yet (%s)." % num(-dlt))
                    continue
                new = owed >= TOL and _newer_bill(purch.get(k, []), closings[i - 1], d1, -dlt, paid_now=owed)
                if new:                                            # S1433: an owed bill taken in here, and a newer one not yet (TYRO BR, 12-Dec)
                    explain[(k, d1)] = ("timing", "", "Marg took in an earlier purchase bill (%s) here and did not have a newer one yet (%s)."
                                        % (num(new + dlt), num(new)))
                    owed = new                                     # all that was owed came in; the newer bill is owed now
                    continue
                judged = pur_ok[i] or not amir_in[i]
            else:
                pay = min(owed, dlt)
                owed -= pay
                paid = pay
                dlt = round(dlt - pay, 3)
                if dlt < TOL:
                    explain[(k, d1)] = ("timing", "", "Marg took in a purchase bill late: %s paid from a bill the system already held." % num(pay))
                    continue
                if hit(rets.get(k, [])):                           # a return the system holds that Marg has not taken yet
                    owed_r += dlt
                    continue
                judged = pur_ok[i] and pur_after[i]
            res.append(dict(i=i, dlt=dlt, adj=dlt, judged=judged, paid=paid, rec=None, part=[]))
        for r in res:                                              # S812 matcher 1, the parts: a changed bill inside a larger move
            if r["rec"]:
                continue
            rec, exact = brec_for(k, r["i"], r["dlt"], used)
            if rec is None:
                continue
            if exact:
                r["rec"] = ("bill", rec["ref"], rec["note"])
            else:
                r["part"].append(rec)
                r["adj"] = round(r["dlt"] - rec["delta"], 3)
        gone = set()                                               # S706 R3: residuals that undo each other within three closings
        for x, r in enumerate(res):
            if r["i"] in gone or r["rec"]:
                continue
            for r2 in res[x + 1:]:
                if r2["i"] > r["i"] + 3:
                    break
                if r2["i"] not in gone and not r2["rec"] and abs(r["adj"] + r2["adj"]) < TOL:
                    gone.update((r["i"], r2["i"]))
                    note = "A bill Marg took in at another closing: %s here, %s on %s." % (snum(r["adj"]), snum(r2["adj"]), dmon(closings[r2["i"]]))
                    for z in (r, r2):
                        z["rec"] = ("timing", "", note + "".join(" " + p["note"] for p in z["part"]))
                        z["keep"] = bool(z["part"]) or bool(r["part"]) or bool(r2["part"])
                    break
        for r in res:
            i, dlt = r["i"], r["dlt"]
            d1 = closings[i]
            if d1 < from_day and not (K(names.get(k, k)) in NOTES and d1 <= NOTES_TO):   # the owner's table stays whole
                continue
            if r["i"] in gone and not r.get("keep"):
                explain[(k, d1)] = r["rec"]
                continue
            rk = r["rec"]
            if rk is None and r["part"]:                           # a record inside a larger move: the move is still counted, its sum said
                rk = (None, "", "Inside it: " + " ".join(p["note"] for p in r["part"]))
            cand.append(dict(k20=k, item=names.get(k, k), day_from=closings[i - 1], day_to=d1, marg_from=m_[i - 1], marg_to=m_[i],
                             system_moved=round(s_[i] - s_[i - 1], 3), shift=dlt, e_before=E[i - 1], e_now=E[-1] if E else 0.0,
                             kind="hand" if (r["judged"] or (rk and rk[0])) else "wait", pair_item="", owed_paid=round(r["paid"], 3),
                             rec_kind=(rk or (None,))[0], rec_ref=(rk or (None, ""))[1] if rk else "", rec_note=(rk[2] if rk else ""), _i=i))
    by_day = collections.defaultdict(list)
    for c in cand:
        by_day[c["day_to"]].append(c)
    for d, cs in by_day.items():
        if len(cs) > 400:
            continue
        for a, b in itertools.combinations(cs, 2):
            if a["kind"] != "rename" and b["kind"] != "rename" and abs(a["shift"] + b["shift"]) < TOL and _anagram(a["item"], b["item"]):
                a["kind"] = b["kind"] = "rename"
                a["pair_item"], b["pair_item"] = b["item"], a["item"]
                a["rec_kind"] = b["rec_kind"] = None
    cand = [c for c in cand if c["kind"] != "wait"]
    stems = collections.defaultdict(set)                           # S812 matchers 3 - 6, in the plan's order, on what is still counted
    for k in set(names) | set(V):
        stems[_stem(names.get(k, k))].add(k)
    left = {}                                                      # each filed voucher explains at most its own units (the review's MUST 1, 3)
    for k, vs in V.items():
        for x, (vd, vu) in enumerate(vs):
            left[(k, x)] = vu

    def take(k, x, units):
        left[(k, x)] = round(left[(k, x)] - units, 3)

    def free_c(c):
        return c["kind"] == "hand" and not c["rec_kind"]
    for c in cand:
        if not free_c(c):
            continue
        k, i, s = c["k20"], c["_i"], c["shift"]
        wlo, whi = closings[max(0, i - 4)], closings[min(n - 1, i + 3)]
        early = (dt.date.fromisoformat(c["day_to"]) - dt.timedelta(days=VOUCHER_BACK_DAYS)).isoformat()
        pre = c["day_to"] < from_day                               # a move from before the page's first day (the owner's table of 05-Nov)

        def inw(vd):
            """A voucher in the move's window: three closings either side; or filed up to VOUCHER_BACK_DAYS before it (count #1's vouchers
            carry 15-Oct and were keyed into Marg days later); or, for a move from before from_day, any voucher up to from_day (count #1
            reconciled that period)."""
            return (wlo < vd <= whi) or (early < vd <= c["day_to"]) or (pre and c["day_from"] < vd <= from_day)
        st = _stem(c["item"])
        sib = [y for y in stems.get(st, ()) if y != k] if st else []
        hit3 = None
        # 3 a voucher filed on the wrong size or form: the SIBLING shows the opposite move on the same closing, unexplained, and one filed
        #   voucher of these units -- on the sibling (= this move) or on this item (= minus this move) -- is used up by the pair.
        for o in cand:
            if o is c or not free_c(o) or o["k20"] not in sib or o["day_to"] != c["day_to"] or abs(o["shift"] + s) >= TOL:
                continue
            vx = next((("o", x) for x, (vd, vu) in enumerate(V.get(o["k20"], [])) if inw(vd) and abs(left[(o["k20"], x)] - s) < TOL), None) or \
                next((("c", x) for x, (vd, vu) in enumerate(V.get(k, [])) if inw(vd) and abs(left[(k, x)] + s) < TOL), None)
            if vx is None:
                continue
            on, x = (o["k20"], vx[1]) if vx[0] == "o" else (k, vx[1])
            vd, vu = V[on][x]
            take(on, x, vu)
            note = ("Amir's voucher of %s (%s) was filed on %s; in Marg the stock moved on %s (%s) and %s (%s)."
                    % (snum(vu), dmon(vd), names.get(on, on), c["item"], snum(s), o["item"], snum(o["shift"])))
            for z, other in ((c, o), (o, c)):
                z["rec_kind"], z["rec_ref"], z["rec_note"] = "sibling", other["item"], note
            hit3 = True
            break
        if hit3:
            continue
        if K(c["item"]) in SIBLING_NOTES and (pre or c["day_to"] == NOTES_DAY.get(K(c["item"]))):
            for y in sib:                                          # 3c only where the owner's table itself names the sibling's voucher
                sv = [(vd, vu) for vd, vu in V.get(y, []) if inw(vd)]
                if sv:
                    c["rec_kind"], c["rec_ref"] = "sibling", names.get(y, y)
                    c["rec_note"] = ("Amir's voucher of %s (%s) was filed on %s, not on this item (your table of 5-Nov); Marg moved %s here."
                                     % (", ".join(snum(vu) for _d, vu in sv), ", ".join(dmon(vd) for vd, _u in sv), names.get(y, y), snum(s)))
                    hit3 = True
                    break
        if hit3:
            continue
        # 4 a voucher of another quantity on the same item: the same direction, within three closings (or count #1's for a move before
        #   from_day), and only as far as the voucher's units are not used up
        own = [(x, vd, vu) for x, (vd, vu) in enumerate(V.get(k, [])) if ((wlo < vd <= whi) or (pre and c["day_from"] < vd <= from_day))
               and vu * s > 0 and abs(s) <= abs(left[(k, x)]) + TOL]
        if own:
            x, vd, vu = own[0]
            take(k, x, s)
            c["rec_kind"], c["rec_ref"] = "voucher_qty", ""
            c["rec_note"] = "Amir's voucher here says %s (%s); Marg moved %s — part of it, the same way." % (snum(vu), dmon(vd), snum(s))
            continue
        lo_d = c["day_from"]
        if s > 0:                                                  # 5 a sale Marg did not take off: the window's ONE sale, or all of them
            ws = [(d, u, ref) for d, u, ref in sales.get(k, []) if lo_d < d <= c["day_to"]]
            one = ws[0] if (len(ws) == 1 and abs(ws[0][1] + s) < TOL) else None
            if one or (len(ws) > 1 and abs(sum(u for _d, u, _r in ws) + s) < TOL):
                c["rec_kind"], c["rec_ref"] = "sale_not_off", (str(one[2] or "") if one else "%d sales" % len(ws))
                c["rec_note"] = ("The sale %s (%s) of %s did not come off Marg's stock." % (one[2], dmon(one[0]), num(-one[1])) if one else
                                 "The window's %d sales (%s) did not come off Marg's stock." % (len(ws), num(s)))
                continue
            lo7 = (dt.date.fromisoformat(lo_d) - dt.timedelta(days=7)).isoformat()
            frs = [(d, u, b) for d, u, b in frees.get(k, []) if lo7 < d <= c["day_to"]]
            if len(frs) == 1 and abs(frs[0][1] - s) < TOL:        # 6 free goods counted in Marg: the window's ONE free line, of these units
                d, u, b = frs[0]
                c["rec_kind"], c["rec_ref"] = "free", "bill %s" % b
                c["rec_note"] = "Equal to the free goods on bill %s (%s): Marg counted %s free." % (b, dmon(d), num(u))
                continue
    for c in cand:
        c["settled"] = abs(c.pop("e_now") - c.pop("e_before")) < TOL
        c.pop("_i", None)
        rp = rate.get(c["k20"], rate.get("~" + c["k20"]))
        c["rate_p"] = rp
        c["value_p"] = int(round(c["shift"] * rp)) if rp is not None else None
    cand.sort(key=lambda c: (c["day_to"], c["item"]))
    judged_to = max([closings[i] for i in range(1, n) if sales_ok[i]] or [""])
    return cand, dict(built=meta.get("built", ""), closings=len(closings), skipped=len(allc) - len(closings), judged_to=judged_to,
                      last_pur=max(pur_cov) if pur_cov else "", op=op, amir_days=("unreadable: every day counts as his" if amir is None
                                                                                   else len(amir)), vouchers=filed, explain=explain,
                      bills=len(brecs), bills_why=b_why or "",
                      pur_after_to=max([closings[i] for i in range(1, n) if pur_after[i]] or [""]),
                      last_pur_taken=last_pur_taken.strftime("%Y-%m-%d %H:%M") if last_pur_taken else "")


def refresh(con, spine_path=SPINE_DB, finance_db=None, now=None, force=False):
    """Recompute and store; only when the spine was rebuilt since the last read (or force).  Never raises -> dict.
    S812: the record behind a move is stored with it (rec_kind, rec_ref, rec_note), and so are the bill Marg took in late (owed_paid) and
    the rupees (rate_p, value_p).  A stored row that is no longer found takes the record that absorbed it, when one did."""
    try:
        ensure(con)
        o = off(con)
        if o:
            return {"ok": True, "off": o}
        if not os.path.exists(spine_path):
            return {"ok": True, "skip": "no spine"}
        sp = sqlite3.connect("file:%s?mode=ro" % spine_path, uri=True, timeout=30)
        try:
            built = (sp.execute("SELECT value FROM sp_meta WHERE key='built'").fetchone() or [""])[0]
        finally:
            sp.close()
        ver = KIT2 + ":" + built
        if not force and built and setting(con, "hand.built_seen") in (built, ver) and setting(con, "hand.built_seen") == ver:
            return {"ok": True, "same": built}
        if finance_db is None:
            finance_db = _main_path(con)
        first = not con.execute("SELECT 1 FROM marg_hand_change LIMIT 1").fetchone() and not setting(con, "hand.since")
        first812 = not setting(con, "hand.s812_since")            # S812's first run: what it finds that was never stored is history too
        rows, info = compute(spine_path, finance_db, setting(con, "hand.from_day") or "2026-10-16")
        now = now or now_ist()
        t = stamp(now)
        if info.get("bills_why"):                                 # the review's MUST 5: matcher 1 could not read the bills -- store NOTHING
            con.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES (?,?,?)",   # (a row it explains would read as counted and be told)
                        ("hand.last_run", json.dumps(dict(at=t, built=built, held=True, bills_why=info["bills_why"]), ensure_ascii=False),
                         "S812: the last refresh -- what it read"))
            con.commit()
            return {"ok": False, "held": True, "error": "the bills changed after their day could not be read: %s -- nothing stored" % info["bills_why"]}
        found = set()
        new = 0
        for r in rows:
            found.add((r["k20"], r["day_to"], r["kind"]))
            st = "put right" if r["settled"] else "open"
            extra = (r.get("rec_kind") or None, r.get("rec_ref") or None, r.get("rec_note") or None, r.get("owed_paid"), r.get("rate_p"),
                     r.get("value_p"))
            cur = con.execute("INSERT OR IGNORE INTO marg_hand_change (k20, item, kind, day_from, day_to, marg_from, marg_to, system_moved, "
                              "shift, pair_item, found_at, status, status_at, hist, rec_kind, rec_ref, rec_note, owed_paid, rate_p, value_p) "
                              "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                              (r["k20"], r["item"], r["kind"], r["day_from"], r["day_to"], r["marg_from"], r["marg_to"], r["system_moved"],
                               r["shift"], r["pair_item"], t, st, t, 1 if (first or first812) else 0) + extra)
            new += cur.rowcount or 0
            if not cur.rowcount:
                con.execute("UPDATE marg_hand_change SET item=?, day_from=?, marg_from=?, marg_to=?, system_moved=?, shift=?, pair_item=?, "
                            "status=CASE WHEN status=? THEN status ELSE ? END, status_at=CASE WHEN status=? THEN status_at ELSE ? END, "
                            "rec_kind=?, rec_ref=?, rec_note=?, owed_paid=?, rate_p=?, value_p=? "
                            "WHERE k20=? AND day_to=? AND kind=?",
                            (r["item"], r["day_from"], r["marg_from"], r["marg_to"], r["system_moved"], r["shift"], r["pair_item"],
                             st, st, st, t) + extra + (r["k20"], r["day_to"], r["kind"]))
        gone = 0
        edge = min(info["judged_to"] or "", info["last_pur"] or "", info.get("pur_after_to") or "")   # F-1278 in the sweep too
        ex = info.get("explain") or {}
        for rid, k, d, kind, st in con.execute("SELECT id, k20, day_to, kind, status FROM marg_hand_change").fetchall():
            if (k, d, kind) not in found and st != "explained" and d <= edge:     # the cold review's S6: only inside what is judged now
                rk = ex.get((k, d))
                con.execute("UPDATE marg_hand_change SET status='explained', status_at=?, rec_kind=?, rec_ref=?, rec_note=? WHERE id=?",
                            (t, rk[0] if rk else None, (rk[1] or None) if rk else None, rk[2] if rk else None, rid))
                gone += 1
        con.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES (?,?,?)",
                    ("hand.built_seen", ver, next(n for k, _d, n in SETTINGS if k == "hand.built_seen")))
        if first:                                                 # the first fill is the history: shown on the page, never announced, never 'new'
            con.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES (?,?,?)",
                        ("hand.since", t, next(n for k, _d, n in SETTINGS if k == "hand.since")))
        if first812:
            con.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES (?,?,?)",
                        ("hand.s812_since", t, next(n for k, _d, n in SETTINGS if k == "hand.s812_since")))
        con.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES (?,?,?)",
                    ("hand.last_run", json.dumps(dict(at=t, built=built, rows=len(rows), counted=sum(1 for r in rows if r["kind"] == "hand" and not r.get("rec_kind")),
                                                      bills=info.get("bills"), bills_why=info.get("bills_why"), judged_to=info["judged_to"],
                                                      last_pur=info["last_pur"], last_pur_taken=info.get("last_pur_taken")), ensure_ascii=False),
                     "S812: the last refresh -- what it read (the Marg watch's section A shows it)"))
        con.commit()
        return {"ok": True, "built": built, "rows": len(rows), "new": new, "explained": gone, "judged_to": info["judged_to"],
                "last_pur": info["last_pur"], "bills": info.get("bills"), "bills_why": info.get("bills_why")}
    except Exception as e:                                        # noqa: BLE001
        try:
            con.rollback()
        except sqlite3.Error:
            pass
        return {"ok": False, "error": ("%s: %s" % (e.__class__.__name__, e))[:200]}


def _main_path(con):
    try:
        for r in con.execute("PRAGMA database_list").fetchall():
            if str(r[1]) == "main":
                return str(r[2] or "")
    except sqlite3.Error:
        pass
    return ""


# ------------------------------------------------------------------ what the owner sees
COLS = ("id", "k20", "item", "kind", "day_from", "day_to", "marg_from", "marg_to", "system_moved", "shift", "pair_item", "found_at", "status",
        "status_at", "hist", "rec_kind", "rec_ref", "rec_note", "owed_paid", "rate_p", "value_p")
REC_WORDS = {"bill": "A bill changed after its day", "timing": "A bill Marg took in at another closing", "undone": "Undone a closing or two later",
             "sibling": "A voucher on another size or form of the item", "voucher_qty": "A voucher of a different quantity",
             "sale_not_off": "A sale Marg did not take off", "free": "Free goods counted in Marg"}


def rows_for_page(con, all_rows=False):
    """The rows. By default (the Expiry watch's section, S706) only what is COUNTED -- a row with a record behind it (S812) is left out;
    all_rows=True gives every row, with the record (the Marg watch's section A)."""
    if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='marg_hand_change'").fetchone():
        return []
    have = {r[1] for r in con.execute("PRAGMA table_info(marg_hand_change)")}
    sel = ", ".join(c if c in have else "NULL" for c in COLS)
    shut = set() if all_rows else _closed_ids(con)             # a move he closed on the Marg watch leaves the Expiry watch's list too
    out = []
    for r in con.execute("SELECT %s FROM marg_hand_change ORDER BY day_to DESC, item" % sel).fetchall():
        d = dict(zip(COLS, tuple(r)))
        if all_rows or not (d.get("rec_kind") or d["id"] in shut):
            out.append(d)
    return out


def _closed_ids(con):
    """The moves he closed on the Marg watch (billwatch_act 'hand:<id>', the newest act a close)."""
    shut = set()
    if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='billwatch_act'").fetchone():
        for fk, act in con.execute("SELECT fkey, action FROM billwatch_act WHERE fkey LIKE 'hand:%' ORDER BY id"):
            try:
                rid = int(fk[5:])
            except ValueError:
                continue
            (shut.add if act == "close" else shut.discard)(rid)
    return shut


def counted(r):
    """D914: a move is counted only when nothing stands behind it -- kind 'hand', no record."""
    return r.get("kind") == "hand" and not r.get("rec_kind")


def is_new(con, r, today, days=None):
    """Found after the first fill and within hand.new_days days -> the page's red badge."""
    hs = setting(con, "hand.since")
    try:
        days = int(days if days is not None else (setting(con, "hand.new_days") or 3))
    except ValueError:
        days = 3
    return bool(hs) and not r.get("hist") and r["found_at"][:10] >= (today - dt.timedelta(days=days)).isoformat()


def _note(r):
    if str(r.get("day_to") or "") > NOTES_TO:
        return None
    k = r["k20"] if r.get("k20") in NOTES else K(r["item"])
    note = NOTES.get(k)
    day = NOTES_DAY.get(k)
    if note is None or not day or str(r.get("day_to") or "") != day:  # S812 (F-1270): a note is the owner's word on ONE move, not on every move of the item
        return None
    return note


def rs(p):
    """Paise -> his rupees, signed."""
    if p is None:
        return "no rate"
    v = int(p) / 100.0
    return ("+" if v > 0 else "−" if v < 0 else "") + "₹" + format(abs(int(round(v))), ",")


def why_of(r):
    if r.get("rec_kind") and r.get("rec_note"):
        return r["rec_note"]
    note = _note(r)
    if note and note[0]:
        return note[0]
    if r["kind"] == "rename":
        return "Renamed in Marg (%s): the same quantity left one name and arrived on the other." % (r.get("pair_item") or "")
    moved = float(r.get("system_moved") or 0)
    paid = float(r.get("owed_paid") or 0)                      # S812 (F-1270): the whole sum -- Marg's move = the system's + a late bill + the shift
    mm = float(r.get("marg_to") or 0) - float(r.get("marg_from") or 0)
    s = ("Marg went %s to %s (%s) between %s and %s. The system moved %s (sales, bills and vouchers)"
         % (num(r["marg_from"]), num(r["marg_to"]), snum(mm), dmon(r["day_from"]), dmon(r["day_to"]), snum(moved) if moved else "nothing"))
    if abs(paid) >= TOL:
        s += "; %s is a bill Marg took in late" % snum(paid)
    s += " — %s with no record." % snum(r["shift"])
    if r.get("rec_note"):
        s += " " + r["rec_note"]
    return s


def remedy_of(r):
    note = _note(r)
    if note and note[1]:
        return note[1]
    return REMEDY_RENAME if r["kind"] == "rename" else REMEDY


def floor_p(con):
    """D943: the floor, in paise -- a counted move worth less is listed, never told. 0 = none."""
    try:
        return max(0, int(round(float(setting(con, "hand.floor_rs") or 0) * 100)))
    except ValueError:
        return 0


def message_groups(con, since, now, hours=36):
    """{found_at: [rows]} of kind 'hand', found after `since`, not the first fill (the history), within `hours` -- for owner_notice.
    S812: only what is COUNTED (no record behind it), and not below his floor (a move with no rate is told)."""
    if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='marg_hand_change'").fetchone():
        return {}
    hs = setting(con, "hand.since")
    if not hs:
        return {}
    have = {r[1] for r in con.execute("PRAGMA table_info(marg_hand_change)")}
    if not {"rec_kind", "value_p"} <= have:
        return {}                                                # S812 not yet filled: say nothing rather than tell explained rows
    since = str(since or "~")
    floor = stamp(now - dt.timedelta(hours=hours))
    fp = floor_p(con)
    shut = _closed_ids(con)                                      # a move he closed on the Marg watch is never pushed
    g = collections.OrderedDict()
    recent = (now.date() - dt.timedelta(days=10)).isoformat()     # S2 / R2's N2: a shift older than ten days found late is on the page, not told
    for r in con.execute("SELECT item, day_from, day_to, marg_from, marg_to, shift, found_at, value_p, id FROM marg_hand_change WHERE kind='hand' "
                         "AND status='open' AND hist=0 AND COALESCE(rec_kind,'')='' AND found_at > ? AND found_at >= ? AND day_to >= ? "
                         "ORDER BY found_at, day_to, item", (since or "~", floor, recent)).fetchall():
        if (fp and r[7] is not None and abs(int(r[7])) < fp) or r[8] in shut:
            continue
        g.setdefault(r[6], []).append(dict(item=r[0], day_from=r[1], day_to=r[2], marg_from=r[3], marg_to=r[4], shift=r[5]))
    return g


def message_line(r):
    return "%s: %s → %s (%s), between %s and %s" % (r["item"], num(r["marg_from"]), num(r["marg_to"]), snum(r["shift"]),
                                                     dmon(r["day_from"]), dmon(r["day_to"]))


def _connect(db, ro=False):
    return sqlite3.connect("file:%s?mode=ro" % db, uri=True, timeout=30) if ro else sqlite3.connect(db, timeout=30)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv[0] if argv else ""
    db = os.environ.get("FINANCE_DB", LIVE_DB)
    if "--db" in argv:
        db = argv[argv.index("--db") + 1]
    spine = SPINE_DB
    if "--spine" in argv:
        spine = argv[argv.index("--spine") + 1]
    if cmd == "dry":
        con = _connect(db, ro=True)
        rows, info = compute(spine, db, setting(con, "hand.from_day") or "2026-10-16")
        print("S706 dry -- spine built %s; judged to %s; purchases covered to %s; %d closings (%d partial skipped); Amir days read %s; "
              "voucher batches %s" % (info["built"][:16], info["judged_to"], info["last_pur"], info["closings"], info["skipped"],
                                      info["amir_days"], info["vouchers"]))
        for r in rows:
            print("  %-6s %-30s %s -> %s  Marg %s -> %s  system %s  shift %s%s%s" % (
                r["kind"], r["item"][:30], r["day_from"], r["day_to"], num(r["marg_from"]), num(r["marg_to"]), snum(r["system_moved"]),
                snum(r["shift"]), ("  pair " + r["pair_item"]) if r["pair_item"] else "", "  (put right)" if r["settled"] else ""))
            if r.get("rec_kind") or r.get("rec_note"):
                print("         record %s: %s" % (r.get("rec_kind") or "-", r.get("rec_note")))
        print("S812 bills read for matcher 1: %s %s; purchase export last taken %s" % (info.get("bills"), info.get("bills_why") or "", info.get("last_pur_taken")))
        print("S706 dry END -- %d row(s); nothing written" % len(rows))
        return 0
    if cmd == "refresh":
        con = _connect(db)
        print(json.dumps(refresh(con, spine, force=True), ensure_ascii=False))
        return 0
    if cmd == "show":
        con = _connect(db)
        ensure(con)
        for r in rows_for_page(con):
            print("%-10s %-6s %-30s %s->%s  %s  found %s" % (r["status"], r["kind"], r["item"][:30], r["day_from"], r["day_to"],
                                                           snum(r["shift"]), r["found_at"]))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
