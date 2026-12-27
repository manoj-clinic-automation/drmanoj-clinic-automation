#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""stock_app.py — the stock loop, as a blueprint inside the finance app.

    expected (Marg) -> counted (staff) -> difference -> cause -> closed

WHY IT LIVES INSIDE finance_app AND NOT BESIDE IT
    Same Flask process, same finance.db, same unit_role table, same fail-closed
    gate, same backup. A second service would mean a second set of users, a
    second backup nobody takes, and a second thing to notice has died.

WHAT IT IS FOR
    Stock leaves the shop by several doors. It is sold, or returned to a
    vendor -- Marg records those well. It is also issued for clinic use, thrown
    away expired, broken, received and never entered, or sold and never billed.
    Those leave no trace at all until a physical count finds the hole, and by
    then nobody remembers which door it went out of.

    So: capture the difference the day it is found, name the door while the
    memory is fresh, and keep it open until Marg's own numbers agree again.
    Over a few counts that becomes the only honest answer to "where does the
    stock go", by cause, by item, by month, in rupees.

INSTALL: two lines in finance_app.py. See README.md.

Flask and the standard library only, to match the app it joins.

S227 PAD PROOF: every uploaded sheet is KEPT byte for byte in pad_uploads/
beside finance.db (md5-named, read back and verified), and every recorded sheet
has a printable receipt -- GET /api/pad/receipt/<cid>.pdf -- saying exactly what
the server ingested from it. The checker can take the original back
(/api/pad/file/<md5>.xlsx) or the whole folder (/api/pad/archive.zip).

S227 DIFF SHEET: the DIFFERENCES tab of the result workbook is the third fill-in
tab (RECOUNT strips / loose, REASON 1-7, REMARKS); the same table comes down as a
hand-fill PDF (/api/pad/diffs/<root>.pdf) for the counter; a recount joins the
count as a new part, a reason lands on the explanation layer (stock_diff_answer);
and the mismatch is valued at MRP, item-wise and in total (/api/pad/mismatch/<root>).

v2 · S213 (F-245): the SCREENS. GET /page/count serves the S207 counting page
live, its item universe injected from this ledger's own newest stock_snapshot
(no more artifact copies of the data); GET /page/diffs serves the checker's
cause-naming screen over /api/open + /api/diff/<id>/cause. And /api/count no
longer trusts the client's marg_qty: the snapshot on THIS server is the
authority, the client's figure is only compared and reported. Every S208
route is otherwise untouched.
"""
import datetime as dt
import io
import json
import os
import hmac                                            # S258


def _tok_ok(given, expected):
    """S258: constant-time token compare (F-470). False when either side is empty."""
    try:
        return bool(expected) and bool(given) and hmac.compare_digest(str(given), str(expected))
    except Exception:                                  # noqa: BLE001
        return False
import sqlite3
import sys

from flask import Blueprint, jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA = os.path.join(HERE, "stock_schema.sql")
if not os.path.exists(SCHEMA):
    # in-repo (the walk runs from inside the kit folder): the schema lives in
    # the S208 kit; on the VPS it sits beside this file. Relative, never a
    # hard-coded mount (the S212 lesson).
    _alt = os.path.join(os.path.dirname(HERE), "S208_STOCK_LEDGER", "stock_schema.sql")
    if os.path.exists(_alt):
        SCHEMA = _alt
PAGE_COUNT = os.path.join(HERE, "stock_check_live.html")
PAGE_DIFFS = os.path.join(HERE, "stock_diffs.html")

# --- S312_CLAIM_QUEUE begin (D471 / D544) --------------------------------
# Darpan's claim queue lives beside this file.  The import is defensive on
# purpose: the walk runs this module from inside a kit folder, and a stock page
# must never fail to render because a queue could not be imported.  When it is
# not there the hub behaves exactly as it did before S312.
try:
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import claim_queue as _cq                              # noqa: PLC0415
    CLAIM_QUEUE_OK = True
except Exception:                                          # pragma: no cover
    _cq = None
    CLAIM_QUEUE_OK = False
# --- S312_CLAIM_QUEUE end ------------------------------------------------

# --- S313_SECTION_MAP begin (F-528) --------------------------------------
# One stored answer to "which section is this item in".  Four rules in this
# estate answer that question differently today and none of them is stored;
# nothing sectioned can be trusted until one answer exists.  Read-only, and
# read by nothing but its own page -- see section_map.py for why that matters.
PAGE_SECTIONS = os.path.join(HERE, "stock_sections.html")
try:
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import section_map as _sm                              # noqa: PLC0415
    SECTION_MAP_OK = True
except Exception:                                          # pragma: no cover
    _sm = None
    SECTION_MAP_OK = False
# --- S313_SECTION_MAP end ------------------------------------------------

# --- S418_LOSS_DESK_PILES begin (D631) -------------------------------------
# The owner's Loss desk as four piles, the shelf layer and THE five totals live beside this file. Defensive, like
# the two above: without it the report, the hub and every older page behave exactly as before S418.
try:
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import loss_piles as _lp                               # noqa: PLC0415
    LOSS_PILES_OK = True
except Exception:                                          # pragma: no cover
    _lp = None
    LOSS_PILES_OK = False
# --- S418_LOSS_DESK_PILES end ----------------------------------------------

# --- S427_LOSS_DESK_RULINGS begin (D632 / F-642) ---------------------------
# ONE nomenclature for every quantity a person reads: qty_words.py beside this file (strips + tabs, pcs / bottles /
# tubes / vials, Hindi patte / goli / nag). _qw() routes through it; without it the old words stand.
try:
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import qty_words as _qty                               # noqa: PLC0415
    QTY_WORDS_OK = True
except Exception:                                          # pragma: no cover
    _qty = None
    QTY_WORDS_OK = False
# --- S427_LOSS_DESK_RULINGS end --------------------------------------------

# --- S428_STOCK_WATCH begin (D633) -----------------------------------------
# Sunday full counts, spot counts three mornings a week, arrivals as provisional stock, the trace, the leakage budget,
# the watch list -- stock_watch.py beside this file. Defensive: without it every page behaves exactly as before S428.
try:
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import stock_watch as _sw                              # noqa: PLC0415
    STOCK_WATCH_OK = True
except Exception:                                          # pragma: no cover
    _sw = None
    STOCK_WATCH_OK = False
# --- S428_STOCK_WATCH end --------------------------------------------------

# --- S577_STOCK_ON_SPINE begin (rung 4b) -----------------------------------
# THE one stock function (stock_figure.py beside this file): Marg's figure and the shelf figure, each on the closing it stands on, by printed
# name over the spine's own captures; the one capture rule and the one identity live there. A hard dependency: the voucher guard, the stage
# proof's helpers and the stock-now / drift pages read it, and the kit places it in the same move as this file.
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import stock_figure as _sf                                 # noqa: E402
# --- S577_STOCK_ON_SPINE end -----------------------------------------------

# --- S431_COUNT_STATEMENT begin ---------------------------------------------
# The count as ONE statement, section by section, at selling price (stock_statement.py beside this file). Defensive: without
# it every page behaves exactly as before S431.
try:
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import stock_statement as _ss                          # noqa: PLC0415
    STOCK_STATEMENT_OK = True
except Exception:                                          # pragma: no cover
    _ss = None
    STOCK_STATEMENT_OK = False
# --- S431_COUNT_STATEMENT end -----------------------------------------------

bp = Blueprint("stock", __name__)

# The doors stock goes out of. UNEXPLAINED is the default and it is meant to be
# used: a cause guessed to make the list look tidy is worse than an honest
# blank, because it becomes a number in a report later.
CAUSES = ("UNEXPLAINED", "EXPIRY", "BREAKAGE", "ISSUE", "RECEIVE",
          "BILLING", "FOUND", "THEFT",
          "NOT_RETURNED", "DONT_KNOW", "BILLED_NOT_GIVEN")   # S404 (D619): Darpan's chips -- added, nothing existing changed
CAUSE_LABEL = {
    "UNEXPLAINED": "not yet explained",
    "EXPIRY":      "expired, removed",
    "BREAKAGE":    "broken or damaged",
    "ISSUE":       "issued for clinic use",
    "RECEIVE":     "received but not entered",
    "BILLING":     "sold but not billed, or billed as another item",
    "FOUND":       "turned up later",
    "THEFT":       "taken",
    "NOT_RETURNED": "went out, never came back",           # S404: Darpan -- 'Vaapas nahi aaya'
    "DONT_KNOW":    "staff does not know",                 # S404: Darpan -- 'Pata nahi' (a real answer, unlike UNEXPLAINED)
    "BILLED_NOT_GIVEN": "billed, not handed over",         # S404: Darpan on a surplus -- 'Bill bana, diya nahi'
}

# ---- S221 FINDING: the difference as an audit document ----------------------
PAGE_FINDING = os.path.join(HERE, "stock_finding.html")

# What the owner may rule on a line. WRITE_OFF and RECOVER are both his loss;
# they differ only in whether he intends to put it to a person. EXPLAINED is
# the honest third answer -- a counting error or a late arrival is not a loss,
# and forcing it into one of the other two would make the totals lie.
DECISIONS = ("WRITE_OFF", "RECOVER", "EXPLAINED")
DECISION_LABEL = {
    "WRITE_OFF": "written off",
    "RECOVER":   "marked for recovery",
    "EXPLAINED": "explained -- no loss",
}
# The staff's own words, in their own language. "pata nahin" is a real answer
# and is offered deliberately: a forced reason is a false reason.
STAFF_REASONS = {
    "count_error": "\u0917\u093f\u0928\u0924\u0940 \u092e\u0947\u0902 \u0917\u0932\u0924\u0940",
    "not_billed":  "\u092c\u093f\u0932 \u0928\u0939\u0940\u0902 \u092c\u0928\u093e",
    "breakage":    "\u091f\u0942\u091f / \u0916\u0930\u093e\u092c",
    "expiry":      "\u090f\u0915\u094d\u0938\u092a\u093e\u092f\u0930\u0940 \u092e\u0947\u0902 \u0917\u092f\u093e",
    "sample":      "\u0938\u0948\u0902\u092a\u0932 / \u0921\u0949\u0915\u094d\u091f\u0930 \u0915\u094b \u0926\u093f\u092f\u093e",
    "return":      "\u0935\u093e\u092a\u0938\u0940 \u0915\u093e \u092e\u093e\u0932",
    "dont_know":   "\u092a\u0924\u093e \u0928\u0939\u0940\u0902",
}
RECOVERY_BASIS = "MRP"          # the owner's ruling D-a, printed on the document

# ---- S221 TWO PRICES --------------------------------------------------------
PAGE_DRIFT = os.path.join(HERE, "stock_drift.html")
PAGE_NOW = os.path.join(HERE, "stock_now.html")
PAGE_PAD = os.path.join(HERE, "stock_pad.html")
PAGE_REPORT = os.path.join(HERE, "stock_report.html")      # S227 FINDING REPORT
PAGE_DESK = os.path.join(HERE, "stock_desk.html")          # S227 DESK: one card, one question
PAGE_AMIR = os.path.join(HERE, "stock_amir.html")          # S227 STAFF: Amir's board -- Marg's jobs, uploads, Darpan's lists
PAGE_LOSS = os.path.join(HERE, "stock_loss.html")      # S228 LOSS DESK: the owner's own page
PAGE_HUB = os.path.join(HERE, "stock_hub.html")        # S299 HUB: the Stock Check tile -- every step of a count

import re as _re221          # noqa: E402  -- this module does not import re itself

_PACK_RE = _re221.compile(r"(\d+)\s*\*\s*(\d+)")


def _pack_units(pack):
    """'1*10' -> 10 units in a strip; None when it cannot be read. Same rule as
    returns_desk._pack_n, which is the live-proven one."""
    m = _PACK_RE.search(str(pack or ""))
    if m:
        n = int(m.group(2))
        return n if 0 < n <= 1000 else None
    return None


def _sale_key(name):
    """finance_returns.norm_item(), verbatim: the key the sale lines are stored under."""
    s = _re221.sub(r"[^A-Z0-9 ]+", " ", str(name or "").upper())
    return _re221.sub(r"\s+", " ", s).strip()


# ------------------------------------------------------------------ S695: the count's SALE figures read from the spine (plan section 9, step 2)
# Every sale line the count sheet, the voucher proof and the Loss desk read came from sale_line_item (the old store). The spine is the
# estate's one source for what Marg says (D704); its lines are served here IN THE OLD STORE'S SHAPE -- item_key = norm_item of the printed
# name, qty_raw as printed, the count's own unit rule (_sale_units) unchanged -- so every figure stays what it was, only the source moves.
# When the spine cannot be opened the old store answers, and the sheet says nothing different (the counter never stops).
_SPINE_DB_S695 = os.environ.get("SPINE_DB") or os.path.join(HERE, "spine", "spine.db")


def _s695_spine():
    try:
        con = sqlite3.connect("file:%s?mode=ro" % _SPINE_DB_S695, uri=True)
        con.execute("SELECT 1 FROM sp_sale_line LIMIT 1")
        return con
    except Exception:                                          # noqa: BLE001
        return None


_S695_CACHE = {"stamp": None, "rows": [], "by_key": {}}
_S695_STATE = {"behind": None, "checked_at": 0.0}


def _s695_spine_behind(con, C):
    """True when the spine's newest sale day is more than a day behind the old store's -- the spine's gate has refused its builds and
    the previous spine stays in place (S331): then the old store answers, so 'sold since' never freezes. Checked at most every 60 s."""
    import time as _time
    now = _time.time()
    if _S695_STATE["behind"] is not None and now - _S695_STATE["checked_at"] < 60:
        return _S695_STATE["behind"]
    behind = False
    try:
        old = (con.execute("SELECT MAX(business_date) FROM sale_line_item WHERE unit=?", (_unit,)).fetchone() or [None])[0]
        new = max((t[3] or "" for t in C["rows"]), default="")
        if old and new and str(old)[:10] > new:
            import datetime as _dt
            d0 = _dt.date.fromisoformat(new[:10])
            d1 = _dt.date.fromisoformat(str(old)[:10])
            behind = (d1 - d0).days > 1
    except Exception:                                          # noqa: BLE001
        behind = False
    _S695_STATE.update(behind=behind, checked_at=now)
    return behind


def _s695_rows_all():
    """Every sale line of the spine as (bill, is_return, qty_raw, date, pack, key, rate_p), read ONCE per spine build (the file's size and
    mtime) and kept in memory, keyed by the old store's key -- a count page asks for hundreds of items; each ask is then a dictionary look-up,
    not a scan. None when the spine cannot be opened."""
    try:
        st = os.stat(_SPINE_DB_S695)
        stamp = (st.st_mtime_ns, st.st_size)
    except OSError:
        return None
    if _S695_CACHE["stamp"] == stamp:
        return _S695_CACHE
    sp = _s695_spine()
    if sp is None:
        return None
    try:
        rows, by_key = [], {}
        for r in sp.execute("SELECT l.bill, COALESCE(b.credit_note,0), l.qty_raw, l.date, l.pack, l.name20, l.rate_p FROM sp_sale_line l "
                            "LEFT JOIN sp_sale_bill b ON b.date=l.date AND b.bill=l.bill"):
            k = _sale_key(r[5])
            t = (r[0], int(r[1] or 0), r[2], r[3], r[4], k, int(r[6] or 0))
            rows.append(t)
            by_key.setdefault(k, []).append(t)
        _S695_CACHE.update(stamp=stamp, rows=rows, by_key=by_key)
        return _S695_CACHE
    except Exception:                                          # noqa: BLE001
        return None
    finally:
        sp.close()


def _s695_sale_rows(con, since_iso=None, upto_iso=None, keys=None, is_return=None, date_eq=None, strict_since=False):
    """The unit's sale lines as (bill_no, is_return, qty_raw, business_date, pack, item_key, rate_p), from the spine; the old store when
    the spine cannot be opened. keys: old-store item keys (norm_item) to keep; is_return: 0 sales / 1 credit notes / None both."""
    C = _s695_rows_all()
    if C is not None and _s695_spine_behind(con, C):
        C = None                                               # the spine is behind the door: the old store answers (see _r_sale's line)
    if C is not None:
        if keys is not None:
            src = [t for k in dict.fromkeys(keys) for t in C["by_key"].get(k, ())]
        else:
            src = C["rows"]
        out = []
        for t in src:
            d = t[3] or ""
            if since_iso and ((d <= since_iso) if strict_since else (d < since_iso)):
                continue
            if upto_iso and d > upto_iso:
                continue
            if date_eq and d != date_eq:
                continue
            if is_return is not None and t[1] != (1 if is_return else 0):
                continue
            out.append(t)
        return out
    out = []
    w, a = ["unit=?"], [_unit]
    if since_iso:
        w.append("business_date %s ?" % (">" if strict_since else ">=")); a.append(since_iso)
    if upto_iso:
        w.append("business_date <= ?"); a.append(upto_iso)
    if date_eq:
        w.append("business_date = ?"); a.append(date_eq)
    if is_return is not None:
        w.append("is_return = ?"); a.append(1 if is_return else 0)
    if keys is not None:
        w.append("item_key IN (%s)" % ",".join("?" * len(keys))); a.extend(keys)
    for r in con.execute("SELECT bill_no, is_return, qty_raw, business_date, pack, item_key, amount_p FROM sale_line_item WHERE " + " AND ".join(w), a):
        out.append((r[0], int(r[1] or 0), r[2], r[3], r[4], r[5], int(r[6] or 0)))
    return out


# --- S404_ORTHO_STOCK_CLOSE begin (D620): the rename memory, applied where a name is keyed ------------
# Amir renames an item in Marg; every later export carries the NEW name while the count, its differences
# and its vouchers are keyed by the OLD one. item_alias.py (beside this file) holds the memory: a rename
# Amir has TICKED resolves the new name -- exact, or its 20 / 27-character clip, or their keys -- to the
# old one, HERE, at read time, for the count and stock lanes. An unticked rename maps nothing. Every
# helper is fail-soft: with no memory the lanes read exactly as they did before S404.
def _alias_map(con):
    try:
        import item_alias                                      # noqa: PLC0415
        return item_alias.resolve_map(con)
    except Exception:                                          # noqa: BLE001
        return {}


def _alias_names(con, item):
    """[item] + every spelling of its ticked NEW name (exact and clipped) -- for an IN (...) lookup."""
    out = [item]
    try:
        import item_alias                                      # noqa: PLC0415
        for f in item_alias.aliases_of(con, item):
            if f not in out:
                out.append(f)
    except Exception:                                          # noqa: BLE001
        pass
    return out


def _alias_sale_keys(con, item):
    """The sale_line_item.item_key forms of an item and of its ticked new name."""
    out = []
    for n in _alias_names(con, item):
        for k in (n, _sale_key(n)):
            if k and k not in out:
                out.append(k)
    return out


def _alias_fold_items(con, items):
    """{name: qty} read from an export -> keyed by the OLD name wherever a ticked rename applies."""
    m = _alias_map(con)
    if not m:
        return items
    out = {}
    for k, v in items.items():
        t = m.get(k, k)
        out[t] = out.get(t, 0) + v
    return out


def _alias_fold_keys(con, table, keyfn, merge):
    """Fold a lane's {key: row} dict: a row keyed under a ticked NEW name is merged into the OLD name's key."""
    try:
        import item_alias                                      # noqa: PLC0415
        rows = item_alias.done_rows(con)
    except Exception:                                          # noqa: BLE001
        return table
    for r in rows:
        ok = keyfn(r["old_name"])
        for form in item_alias.forms_of(r["new_name"]):
            nk = keyfn(form)
            if nk in table and nk != ok:
                table[ok] = merge(table.get(ok), table.pop(nk))
    return table
# --- S404_ORTHO_STOCK_CLOSE end ---------------------------------------------------------------------


def _mrp_p(con, item):
    """MRP for ONE unit, from the item's own sale lines.

    sale_line_item.amount_p is NOT an amount -- it is the printed rate of a
    full strip, repeated on every line whatever the quantity was. Divide by the
    pack and you have the unit price the shop actually charges. This is exactly
    what returns_desk._per_unit_p() already does; the rule is not new here.

    The MEDIAN across the item's lines, because a rate can change with a batch
    and one revision should not become the price. None when the item has never
    sold -- and none is returned honestly rather than falling back to cost,
    because a cost wearing an MRP label is the fault this whole kit corrects.
    """
    try:
        # S227: sale_line_item.item_key is finance_returns.norm_item() of the
        # printed name -- upper case, every non-alphanumeric a space -- so
        # 'INTACOXIA-60' is keyed 'INTACOXIA 60' and a raw-name lookup priced
        # nothing with a hyphen, a dot or a quote in it. Both spellings asked.
        _ks = _alias_sale_keys(con, item)                     # S404: the ticked new name's keys too
        rows = [(x[6], x[4]) for x in sorted(_s695_sale_rows(con, keys=_ks, is_return=0), key=lambda x: x[3] or "", reverse=True)
                if x[6] > 0][:200]                                 # S695: the spine's lines (rate, pack), newest first
    except Exception:
        return None
    vals = []
    for r in rows:
        amt = r[0] if not hasattr(r, "keys") else r["amount_p"]
        pk = r[1] if not hasattr(r, "keys") else r["pack"]
        n = _pack_units(pk)
        if amt and n:
            vals.append(amt / float(n))
        elif amt and pk in (None, ""):
            vals.append(float(amt))
    if not vals:
        return None
    vals.sort()
    mid = len(vals) // 2
    med = vals[mid] if len(vals) % 2 else (vals[mid - 1] + vals[mid]) / 2.0
    return int(round(med))


def _mrp_value_p(con, item, diff):
    rp = _mrp_p(con, item)
    return None if rp is None else int(round(rp * diff))


# ---- S227 LANES (kit A): the price ladder, no homework for the owner ----------
# (1) the item's own sale price  (2) the last purchase rate / (1 - margin), PROVISIONAL
# (3) a typed or imported MRP in stock_mrp_manual  (4) nothing.  Every figure says which.
_ORTHO_WORDS = ("BELT", "BINDER", "BRACE", "COLLAR", "CAST", "PAD ", "SPLINT", "SUPPORT", "KNEE", "WRIST",
                "GLOVE", "SYRINGE", "COTTON", "BLADE", "CREPE", "BANDAGE", "TYNOR", "UNISON", "HOSPIK",
                "IMMOBIL", "SLING", "SHOE", "WALKER", "FINGER COT", "DRESS", "GAUZE", "ELBOW", "ANKLE",
                "CERVICAL", "LUMBAR", "STICK", "CRUTCH", "BODY AID", "FLAMINGO", "REMEDE", "LEUKO", "NIPRO")


def _is_ortho(item):
    u = " " + (item or "").upper() + " "
    return any(w in u for w in _ORTHO_WORDS)


# S227 STAFF -- the owner, 06-Sep-2026: "blade, gloves, fibre casts are never tracked and
# billed to patients ... we regularly don't make patients buy procedure consumables."
# A consumable's shelf shortfall is CONSUMPTION, never a loss to chase.
_CONSUMABLE_WORDS = ("GLOVE", "SYRINGE", "COTTON", "BLADE", "CREPE", "BANDAGE", "GAUZE", "DRESS", "CAST",
                     "FIBER", "FIBRE", "POP ", "PLASTER", "NEEDLE", "CANNULA", "IV SET", "SPIRIT", "BETADINE",
                     "SUTURE", "DRAPE", "MASK", "CATHETER", "SCALP VEIN", "ADHESIVE", "TAPE", "LEUKO", "NIPRO",
                     "MICROPORE", "SWAB", "ROLL", "GLOVES")
_ORTHOTIC_WORDS = ("BELT", "BINDER", "BRACE", "COLLAR", "SPLINT", "SUPPORT", "KNEE", "WRIST", "IMMOBIL", "SLING",
                   "SHOE", "WALKER", "FINGER COT", "ELBOW", "ANKLE", "CERVICAL", "LUMBAR", "STICK", "CRUTCH",
                   "BODY AID", "TRACTION", "PILLOW", "HEEL", "INSOLE", "ARCH", "CORSET", "TYNOR", "UNISON",
                   "HOSPIK", "FLAMINGO", "REMEDE", "VISSCO", " DYNA ", "BAMBOO")
_BRAND_WORDS = ("TYNOR", "UNISON", "HOSPIK", "FLAMINGO", "REMEDE", "VISSCO", "DYNA", "BAMBOO", "LP", "MEDTRIX",
                "SAMSON", "ORTHOLIFE", "DR", "PLUS", "PREMIUM", "DELUXE", "NEO", "NEOPRENE", "ELAS", "ELASTIC",
                "ADJ", "ADJUSTABLE", "LF", "LIGHT", "SOFT", "HARD", "REGULAR", "SPL", "SPECIAL", "NEW", "OLD")


def _is_consumable(item, st=None):
    u = " " + (item or "").upper() + " "
    extra = tuple(w.strip().upper() for w in str((st or {}).get("consumable_words") or "").split(",") if w.strip())
    return any(w in u for w in _CONSUMABLE_WORDS + extra)


def _is_orthotic(item):
    u = " " + (item or "").upper() + " "
    return (not _is_consumable(item)) and any(w in u for w in _ORTHOTIC_WORDS)


def _ortho_family(item):
    """THE ORTHOTICS FAMILY -- the owner, 06-Sep-2026: 'same items from different
    companies; bought one, sold another'. The item without its brand and filler
    words: KNEE SUPPORT HINGED M (TYNOR) and KNEE SUPPORT HINGED M UNISON are one
    family; sizes stay (an M is not an L)."""
    toks = [t for t in _re221.sub(r"[^A-Z0-9]+", " ", (item or "").upper()).split() if t and t not in _BRAND_WORDS]
    return " ".join(toks)


def _stock_setting(con, key, default):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
        if r and str(r[0]).strip() != "":
            return float(r[0])
    except Exception:                                         # noqa: BLE001
        pass
    return default


def _stock_settings_words(con):
    try:
        r = con.execute("SELECT value FROM setting WHERE key='stock.consumable_words'").fetchone()
        return (r[0] if r else "") or ""
    except Exception:                                         # noqa: BLE001
        return ""


def _stock_settings(con):
    return dict(margin_med=_stock_setting(con, "stock.margin_med", 0.20),
                margin_ortho=_stock_setting(con, "stock.margin_ortho", 0.30),
                allowance_scale=_stock_setting(con, "stock.allowance_scale", 1.0),
                major_p=int(_stock_setting(con, "stock.major_p", 100000)),
                consumable_words=_stock_settings_words(con))


def _price_p(con, item, st=None):
    """(paise per unit, source) -- source: 'sale' | 'manual' | 'provisional' | None."""
    st = st or _stock_settings(con)
    p = _mrp_p(con, item)
    if p is not None:
        return p, "sale"
    try:
        r = con.execute("SELECT mrp_p FROM stock_mrp_manual WHERE item=?", (item,)).fetchone()
        if r and r[0]:
            return int(r[0]), "manual"
    except Exception:                                         # noqa: BLE001
        pass
    c = _rate_p(con, item)
    if c:
        m = st["margin_ortho"] if _is_ortho(item) else st["margin_med"]
        return int(round(c / max(0.05, 1.0 - m))), "provisional"
    return None, None


def _price_value_p(con, item, diff, st=None):
    p, src = _price_p(con, item, st)
    return (None if p is None else int(round(p * diff))), src


FEED_SCHEMA = """
CREATE TABLE IF NOT EXISTS stock_feed (
  id INTEGER PRIMARY KEY,
  as_on TEXT NOT NULL,
  source TEXT NOT NULL,
  item TEXT NOT NULL,
  qty INTEGER NOT NULL,
  received_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_feed_item ON stock_feed(item, as_on);
CREATE INDEX IF NOT EXISTS idx_feed_ason ON stock_feed(as_on);
"""


# ---- S243 SNAPSHOT SOURCE: the computed feed gets its own table ------------
# stock_snapshot is keyed (as_on, item) and last-write-wins, and until S243 BOTH
# senders wrote it: Marg's closing-stock export (push_snapshot) and our own
# computed figure (push_expected, as_on = the last sale date). Whichever landed
# later became "Marg's figure" for the count page, for reconcile() and for every
# pad reader -- silently. stock_feed kept both apart; stock_snapshot did not.
#
# From S243 the computed feed lands HERE, same shape, and stock_snapshot holds
# Marg's figures only. Nothing reads this table yet: every screen that shows the
# computed figure (drift, now, readiness, three-way) already reads stock_feed.
# It exists so the computed push keeps a keyed, latest-wins home of its own and
# so the day this fault is looked for again, the row says where it went.
EXPECTED_SCHEMA = """
CREATE TABLE IF NOT EXISTS stock_expected (
  as_on     TEXT NOT NULL,
  item      TEXT NOT NULL,
  qty       INTEGER NOT NULL,
  packing   TEXT,
  pack_size INTEGER NOT NULL DEFAULT 1,
  loaded_at TEXT NOT NULL,
  source    TEXT,
  PRIMARY KEY (as_on, item)
);
CREATE INDEX IF NOT EXISTS idx_expected_item ON stock_expected(item, as_on);
"""


def _expected_ensure(con):
    con.executescript(EXPECTED_SCHEMA)
# ---- end S243 SNAPSHOT SOURCE table ------------------------------------------



def _feed_latest(con):
    """{(as_on, kind): {"received_at":.., "source":.., "items": {item: qty}}}
    -- THE NEWEST PUSH ONLY, per day and per feed.

    `stock_feed` is append-only and every push writes a whole set of rows, so
    one day can hold three pushes of the same feed. Reading it any other way
    means a re-export changes nothing on the screen -- which is exactly what it
    looked like on the morning of 06-Sep, after LACTOVAX was merged in Marg and
    the merged export was pushed and marked: the page still showed the old gap
    because it had no rule about WHICH of the day's pushes to believe.

    The rule is the owner's own, already written on the wall card: the server
    keeps the NEWER export of a day. An item that the newer push no longer
    carries -- a merged duplicate -- correctly disappears with it.
    """
    _feed_ensure(con)
    best = {}
    for r in con.execute("SELECT as_on, source, MAX(received_at) FROM stock_feed "
                         "GROUP BY as_on, source"):
        k = _feed_kind(r[1])
        if k not in ("marg", "expected"):
            continue
        key = (str(r[0]), k)
        if key not in best or str(r[2]) > best[key]["received_at"]:
            best[key] = dict(received_at=str(r[2]), source=str(r[1]))
    for key, v in best.items():
        v["items"] = _alias_fold_items(con, {str(x[0]): int(x[1]) for x in con.execute(   # S404: a renamed item reads under its old name
            "SELECT item, qty FROM stock_feed WHERE as_on=? AND source=? "
            "AND received_at=?", (key[0], v["source"], v["received_at"]))})
    return best


def _feed_ensure(con):
    con.executescript(FEED_SCHEMA)


# ---- S221 PURCHASE DUE: the punch that asks for the export ------------------
PUNCH_CSV = os.environ.get("SR_PUNCH_CSV", "/root/punches.csv")
_PUR_TO_RE = _re221.compile(r"pur_to\s*=\s*(\d{4}-\d{2}-\d{2}|\d{2}-\d{2}-\d{4})")


def _iso(d):
    """dd-mm-yyyy or yyyy-mm-dd -> yyyy-mm-dd. None when it is neither."""
    s = str(d or "").strip()
    if _re221.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return s
    m = _re221.fullmatch(r"(\d{2})-(\d{2})-(\d{4})", s)
    return "%s-%s-%s" % (m.group(3), m.group(2), m.group(1)) if m else None


def _purchases_known_to(con):
    """The last date purchases are known up to, read out of the feed log.

    push_expected stamps it into the source string it sends; since
    S221_TWO_PRICES every source is kept. Nothing new is sent for this.
    """
    best = None
    try:
        for r in con.execute("SELECT DISTINCT source FROM stock_feed"):
            m = _PUR_TO_RE.search(str(r[0] or ""))
            if m:
                d = _iso(m.group(1))
                if d and (best is None or d > best):
                    best = d
    except Exception:
        return None
    return best


def _last_punch(staff_id):
    """The last date this person punched. None on ANY problem -- a missing or
    unreadable feed must never become 'he did not come'. Read exactly the way
    staff_register reads it; attendance owns the file and we only look."""
    if not staff_id:
        return None
    try:
        import csv as _csv                                    # noqa: PLC0415
        if not os.path.exists(PUNCH_CSV):
            return None
        want = str(staff_id).strip()
        last = None
        with open(PUNCH_CSV, newline="", encoding="utf-8") as fh:
            for row in _csv.DictReader(fh):
                if str(row.get("user_id") or "").strip() != want:
                    continue
                d = str(row.get("datetime") or "")[:10]
                if _re221.fullmatch(r"\d{4}-\d{2}-\d{2}", d) and (last is None or d > last):
                    last = d
    except Exception:
        return None
    return last


def purchase_due(con):
    """Is a purchase export owed, and why? READ-ONLY, and every branch says
    what it knows rather than implying more."""
    try:
        r = con.execute("SELECT value FROM setting WHERE key='purchase.staff_id'").fetchone()
        sid = (r[0] if r else None) or "101"
    except Exception:
        sid = "101"
    pur_to = _purchases_known_to(con)
    visit = _last_punch(sid)
    today = now_iso()[:10]

    def _days(a, b):
        try:
            return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days
        except Exception:
            return None

    out = dict(staff_id=str(sid), purchases_known_to=pur_to, last_visit=visit,
               punch_feed=os.path.exists(PUNCH_CSV), due=False, state="unknown",
               line="")
    if not pur_to:
        out["state"] = "no_purchase_date"
        out["line"] = ("No purchase date has reached the server yet. It arrives "
                       "stamped on the computed stock push, so this fills in "
                       "once that job has run.")
        return out
    out["stale_days"] = _days(pur_to, today)
    if visit and visit > pur_to:
        out["due"] = True
        out["state"] = "came_and_did_not_export"
        out["line"] = ("Purchases are known only to %s, and he was here on %s. "
                       "The export from that visit has not arrived." % (pur_to, visit))
    elif visit:
        out["state"] = "current_as_of_his_last_visit"
        out["line"] = ("Purchases are current as far as his last visit (%s). "
                       "Known to %s." % (visit, pur_to))
    else:
        out["state"] = "no_visit_seen"
        out["line"] = ("Purchases are known to %s. No punch has been seen for "
                       "this person%s." % (pur_to,
                                           "" if out["punch_feed"]
                                           else " -- and the punch feed is not readable "
                                                "from here, so this is not evidence "
                                                "that he did not come"))
    return out
# ---- end S221 PURCHASE DUE --------------------------------------------------


def _feed_kind(source):
    """Which of the two feeds this is. Anything else is kept and labelled, not
    guessed at -- an unrecognised sender must not silently become one of them."""
    s = (source or "").lower()
    if s.startswith("push_expected"):
        return "expected"
    if s.startswith("push_snapshot"):
        return "marg"
    return "other"
# ---- end S221 TWO PRICES helpers --------------------------------------------


# ---- S228 THREE-WAY: the shelf, Marg, and our own system ----------------------
# The owner, 06-Sep-2026: "today's stock check having three columns, one for the
# physical, second for the Marg, and third for our own system. Then we compare our
# system with the Marg export -- we should match -- and then only we should
# populate the screens."
#
# The count has always carried two figures: what was counted, and what
# stock_snapshot says. This adds the third and, more importantly, says WHICH the
# second one actually is.
#
# THE FAULT THIS EXPOSES, and it is the reason the owner asked. stock_snapshot is
# keyed (as_on, item) and LAST WRITE WINS. Two different pushes land on it: the
# Marg closing-stock export (push_snapshot) and our own computed figure
# (push_expected). Whichever arrived later for a given day IS the count's "Marg"
# column -- and until now nothing on any screen said which one that was. A count
# could be measured against our own arithmetic while every page called it Marg.
# stock_feed keeps both, append-only, which is what makes the comparison possible
# at all; this reads it and prints the answer in one line.
#
# Nothing here computes a stock figure. It reads the two feeds already on the
# server and subtracts them. Where our system has not computed a day, the column
# says so rather than showing a number nobody can stand behind.
THREE_WAY_TOP = 6          # how many differing lines the headline names


def _snapshot_source(con, as_on):
    """Which push last wrote the figures this count was measured against.
    ('marg' | 'expected' | 'other' | None, the raw source strings)."""
    raws = [str(r[0] or "") for r in con.execute(
        "SELECT DISTINCT source FROM stock_snapshot WHERE as_on=?", (as_on,)) if (r[0] or "").strip()]
    kinds = {_feed_kind(s) for s in raws}
    if kinds == {"marg"}:
        return "marg", raws
    if kinds == {"expected"}:
        return "expected", raws
    if not kinds:
        return None, raws
    if "marg" in kinds:
        return "mixed", raws           # more than one sender for one day
    return "other", raws


def _three_way(con, as_on, pack_of=None):
    """{item: ours} for this as_on, plus the provenance and the verdict.

    ours  -- the newest push_expected figure for that day, or None when our
             system did not compute it. None is never rendered as a number.
    """
    _feed_ensure(con)
    feeds = _feed_latest(con)
    ours = (feeds.get((str(as_on), "expected")) or {}).get("items") or {}
    marg = (feeds.get((str(as_on), "marg")) or {}).get("items") or {}
    ours_at = (feeds.get((str(as_on), "expected")) or {}).get("received_at")
    marg_at = (feeds.get((str(as_on), "marg")) or {}).get("received_at")
    src, raws = _snapshot_source(con, as_on)
    gaps = []
    both = 0
    for item, q in ours.items():
        if item not in marg:
            continue
        both += 1
        d = int(q) - int(marg[item])
        if d:
            pk = (pack_of or {}).get(item) or 1
            gaps.append(dict(item=item, ours=int(q), marg=int(marg[item]), gap=d,
                             pack=int(pk), gap_text=_qw(abs(d), int(pk))))
    gaps.sort(key=lambda g: (-abs(g["gap"] * 1.0 / max(1, g["pack"])), g["item"]))
    only_ours = sorted(set(ours) - set(marg))
    only_marg = sorted(set(marg) - set(ours))
    have = bool(ours)
    if not have:
        line = ("Our own system has not computed a figure for %s, so there is nothing "
                "to compare against Marg for this count." % _r_dmy(_dmy_to_iso(as_on) or as_on))
    elif not marg:
        line = ("Marg's own export for %s is not on the server -- only our computed "
                "figure is -- so the two cannot be compared." % _r_dmy(_dmy_to_iso(as_on) or as_on))
    elif not gaps:
        line = ("Our system and Marg's export AGREE on all %d items both of them carry."
                % both)
    else:
        top = ", ".join("%s %s" % (g["item"], g["gap_text"]) for g in gaps[:3])
        line = ("Our system and Marg's export differ on %d of the %d items both of them "
                "carry \u2014 largest: %s." % (len(gaps), both, top))
    # the provenance line: what the count's own figures actually are
    if src == "marg":
        prov = "Marg's own closing-stock export."
    elif src == "expected":
        prov = ("OUR OWN COMPUTED FIGURE, not Marg's export \u2014 our push landed last "
                "on this day, so it is what the count was measured against.")
    elif src == "mixed":
        prov = ("more than one sender wrote this day (%s) -- the newest per item wins, "
                "so this count's figures are not from one source." % ", ".join(sorted(raws)))
    elif src == "other":
        prov = "a sender the server does not recognise (%s)." % ", ".join(sorted(raws))
    else:
        prov = "not recorded."
    # THE BANNER. The comparison above is between the two FEEDS and stays true
    # whatever wrote stock_snapshot -- but the count's own column is a different
    # question, and a card that reports "ours vs Marg" above a count measured
    # against ourselves reads as the opposite of the truth. So the state says so
    # in its own line, at the top of the card, and the card is never green.
    bang = ""
    if src == "expected":
        bang = ("This count's own figures came from OUR SYSTEM, not from Marg's export. "
                "What follows compares the two feeds, not the count against Marg.")
    elif src == "mixed":
        bang = ("This count's own figures were written by more than one sender, so they "
                "are not all Marg's. What follows compares the two feeds.")
    elif src in ("other", None):
        bang = ("It is not recorded which sender wrote this count's figures, so they "
                "cannot be called Marg's.")
    return dict(as_on=as_on, ours=ours, marg=marg, have_ours=have, have_marg=bool(marg),
                bang=bang,
                compared=both, differ=len(gaps), agree=both - len(gaps),
                gaps=gaps[:THREE_WAY_TOP], all_gaps=len(gaps),
                only_ours=only_ours[:THREE_WAY_TOP], only_ours_n=len(only_ours),
                only_marg=only_marg[:THREE_WAY_TOP], only_marg_n=len(only_marg),
                ours_at=ours_at, ours_at_text=(_r_stamp(ours_at) if ours_at else ""),
                marg_at=marg_at, marg_at_text=(_r_stamp(marg_at) if marg_at else ""),
                snapshot_source=src, snapshot_sources=sorted(raws),
                measured_against=prov, line=line,
                trustworthy=bool(have and marg and not gaps and src == "marg"))
# ---- end S228 THREE-WAY -------------------------------------------------------

FINDING_SCHEMA = """
CREATE TABLE IF NOT EXISTS stock_finding (
  count_id   INTEGER PRIMARY KEY REFERENCES stock_count(id),
  finding_no TEXT NOT NULL UNIQUE,
  sealed_at  TEXT NOT NULL,
  seal_md5   TEXT NOT NULL,
  basis      TEXT NOT NULL DEFAULT 'MRP',
  lines_n    INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS stock_diff_answer (
  id INTEGER PRIMARY KEY, diff_id INTEGER NOT NULL REFERENCES stock_diff(id),
  reason TEXT NOT NULL, note TEXT,
  answered_by TEXT NOT NULL, answered_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS stock_diff_decision (
  id INTEGER PRIMARY KEY, diff_id INTEGER NOT NULL REFERENCES stock_diff(id),
  decision TEXT NOT NULL, recover_from TEXT, recover_p INTEGER,
  recovery_state TEXT NOT NULL DEFAULT 'none', note TEXT,
  decided_by TEXT NOT NULL, decided_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS stock_voucher (
  id INTEGER PRIMARY KEY, count_id INTEGER NOT NULL REFERENCES stock_count(id),
  voucher_no TEXT NOT NULL, voucher_date TEXT NOT NULL, note TEXT,
  scan_ref TEXT, recorded_by TEXT NOT NULL, recorded_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS stock_check_readiness (
  count_id    INTEGER PRIMARY KEY REFERENCES stock_count(id),
  captured_at TEXT NOT NULL,
  payload     TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sda_diff ON stock_diff_answer(diff_id);
CREATE INDEX IF NOT EXISTS idx_sdd_diff ON stock_diff_decision(diff_id);
"""


def _f_ensure(con):
    con.executescript(FINDING_SCHEMA)


def _f_seal_md5(con, cid):
    """The finding's own fingerprint, over THE QUANTITIES ONLY.

    Deliberately NOT over value_p, and the walk is what settled it. A rate that
    arrives late legitimately fills in a blank value (the owner's D-b), and a
    seal that covered the value would then shout "these rows have changed" at
    every finding that ever waited for a rate -- a warning that fires on
    correct behaviour is a warning nobody reads.

    So the seal covers what a person could be judged by and what must never
    move: the item, what Marg expected, what was actually counted, and the
    difference. A price is an attribute that may be corrected; a count is not.
    """
    import hashlib                                            # noqa: PLC0415
    h = hashlib.md5()
    for r in con.execute(
            "SELECT item, marg_qty, counted_qty, diff "
            "FROM stock_diff WHERE count_id=? ORDER BY item", (cid,)):
        h.update(("%s|%s|%s|%s;" % (r[0], r[1], r[2], r[3])).encode("utf-8"))
    return h.hexdigest()


def _f_seal(con, cid, as_on):
    """Seal a submitted count. Idempotent: a second call never re-seals."""
    _f_ensure(con)
    if con.execute("SELECT 1 FROM stock_finding WHERE count_id=?", (cid,)).fetchone():
        return None
    n = con.execute("SELECT COUNT(*) FROM stock_diff WHERE count_id=?", (cid,)).fetchone()[0]
    no = "SF-%s-%03d" % ((as_on or "")[-4:] or "0000", cid)
    con.execute(
        "INSERT INTO stock_finding (count_id, finding_no, sealed_at, seal_md5, basis, lines_n)"
        " VALUES (?,?,?,?,?,?)",
        (cid, no, now_iso(), _f_seal_md5(con, cid), RECOVERY_BASIS, n))
    # S226: the finding is sealed WITH ITS DATA HORIZON. A result read a
    # month later must show what the books could see on the day -- how far
    # sales, purchases and the stock export ran, and which credit note was
    # the last processed. Guarded: a readiness that fails must never stop a
    # count from being sealed.
    try:
        con.execute(
            "INSERT OR REPLACE INTO stock_check_readiness "
            "(count_id, captured_at, payload) VALUES (?,?,?)",
            (cid, now_iso(), json.dumps(readiness(con), ensure_ascii=False)))
    except Exception:
        pass
    return no



def _f_readiness(con, cid):
    """The data horizon frozen with this finding, or the live one labelled as
    live when the finding predates S226. Never raises."""
    try:
        r = con.execute("SELECT captured_at, payload FROM stock_check_readiness "
                        "WHERE count_id=?", (cid,)).fetchone()
        if r:
            d = json.loads(r[1])
            d["captured_at"] = r[0]
            d["frozen"] = True
            return d
    except Exception:
        pass
    try:
        d = readiness(con)
        d["frozen"] = False
        d["note"] = ("This finding was sealed before the readiness header "
                     "existed, so these lines are today's, not the day's.")
        return d
    except Exception:
        return None


def _f_latest(con, table, diff_ids, cols):
    """The newest row per diff_id. Both layers are append-only -- a change of
    mind is a new row, never an overwrite -- so 'latest' is what is shown and
    the earlier ones stay on the record."""
    out = {}
    if not diff_ids:
        return out
    q = ("SELECT %s FROM %s WHERE diff_id IN (%s) ORDER BY id"
         % (", ".join(("diff_id",) + cols), table, ",".join("?" * len(diff_ids))))
    for r in con.execute(q, tuple(diff_ids)):
        out[r[0]] = dict(zip(cols, tuple(r)[1:]))
    return out


def _f_revalue(con):
    """Give a rupee value to every OPEN difference that had none, now that a
    rate exists. Nothing already valued is touched, so a sealed number never
    moves; only a blank becomes a figure. Returns how many filled in."""
    n = 0
    for r in con.execute("SELECT id, item, diff FROM stock_diff "
                         "WHERE value_p IS NULL AND status='open'").fetchall():
        v = _value_p(con, r[1] if not hasattr(r, "keys") else r["item"],
                     r[2] if not hasattr(r, "keys") else r["diff"])
        if v is not None:
            con.execute("UPDATE stock_diff SET value_p=? WHERE id=?",
                        (v, r[0] if not hasattr(r, "keys") else r["id"]))
            n += 1
    return n
# ---- end S221 FINDING helpers ------------------------------------------------

_db = None            # () -> sqlite3.Connection, injected by init()
_require = None       # (*roles) -> (user, errorresponse), injected by init()
_unit = "medical"
_marg_token = ""    # the pharmacy sender's token, injected by init()


def now_iso():
    return dt.datetime.now().isoformat(timespec="seconds")


def ensure_schema(con):
    """Idempotent. Safe to call on every boot; safe to call twice."""
    with io.open(SCHEMA, "r", encoding="utf-8") as fh:
        con.executescript(fh.read())
    con.commit()


def init(app, db_getter, require_fn, unit="medical",
         url_prefix="/finance/stock", marg_token=""):
    """Mount the blueprint. finance_app calls this once, after its own setup.

    WHY THE PREFIX IS /finance/stock AND NOT /stock
        The web server proxies exactly one context to this app -- /finance --
        and nothing else. Mounted at /stock the pages existed inside the app
        and answered 404 from the outside, because the request never reached
        the app at all. Riding the existing /finance context needs no web
        server change, no new config file, and no second thing to notice has
        died. It also keeps the portal's SSO cookie in scope (F-68).

    marg_token is the pharmacy sender's token (FINANCE_MARG_TOKEN). It is
    injected so that /api/snapshot can be posted by the machine on manojz that
    already holds it. It grants NO identity and NO role -- see _snapshot_auth.
    """
    global _db, _require, _unit, _marg_token
    _db, _require, _unit = db_getter, require_fn, unit
    _marg_token = marg_token or ""
    app.register_blueprint(bp, url_prefix=url_prefix)
    try:                                                           # S1663_SANJ_ONCE_DOORS (D10 item 1): these money doors written ONCE
        import once_save                                           # noqa: PLC0415 -- S1659's cover(); a second send gets the first answer
        once_save.cover("^" + (url_prefix or "") + r"/api/(?:voucher|pad/vouchers/[0-9]+/(?:make|entered)|pad/commit|pad/decide)$", marks=('"/api/voucher"', '"/api/pad/vouchers/"', '"/api/pad/commit"', '"/api/pad/decide"'), owner="sanj")
    except Exception:                                              # noqa: BLE001 -- the doors work exactly as before
        pass
    return bp


def _snapshot_auth():
    """Who may load a Marg snapshot: a signed-in checker/maker, OR the sender.

    WHY THE SECOND DOOR EXISTS
        The whole point of this ledger is that a difference closes ITSELF when
        Marg's own numbers next agree. That needs the newest export pushed in
        by a machine, nightly, with nobody signed in. Requiring a human role
        here is what made push_snapshot.py unusable: it was refused before the
        route ever ran, and the only evidence went to a console nobody reads.

    WHY IT IS NARROW
        The token grants exactly this one path. It returns no identity and no
        role, so it cannot set a cause, cannot submit a count, cannot read the
        losses -- it can only load Marg's own published stock figures, which is
        what it already holds a copy of. Defense in depth: the app's front gate
        checks this token too, and this handler checks it again, exactly as
        /finance/api/marg-push does.

    Returns (user, None) when allowed, (None, error_response) when not.
    """
    if _tok_ok(request.headers.get("X-Finance-Marg"), _marg_token):             # S258
        return {"user": "push_snapshot", "roles": []}, None
    return _require("checker", "maker")


# ------------------------------------------------------------------ helpers
def _rate_p(con, item):
    r = con.execute("SELECT rate_p FROM stock_rate WHERE item=?", (item,)).fetchone()
    return (r[0] if not hasattr(r, "keys") else r["rate_p"]) if r else None


def _value_p(con, item, diff):
    rp = _rate_p(con, item)
    return None if rp is None else int(round(rp * diff))


def reconcile(con, as_on):
    """Close every open difference the newest export now agrees with.

    THE RULE, and it is deliberately strict: a difference closes only when the
    export's quantity equals what the counter actually found. Not "moved in the
    right direction", not "close enough". Anything else is a second, smaller
    difference and it stays open under its own number.

    Nobody has to remember to tick anything off. That is the point -- a manual
    'mark as done' step is the step that stops being done in week three.
    """
    closed = 0
    rows = con.execute(
        "SELECT d.id, d.item, d.counted_qty FROM stock_diff d WHERE d.status='open'"
    ).fetchall()
    for r in rows:
        did = r[0] if not hasattr(r, "keys") else r["id"]
        item = r[1] if not hasattr(r, "keys") else r["item"]
        cq = r[2] if not hasattr(r, "keys") else r["counted_qty"]
        _ns = _alias_names(con, item)                          # S404: the export may carry the ticked new name
        s = con.execute("SELECT qty FROM stock_snapshot WHERE as_on=? AND item IN (%s)" % ",".join("?" * len(_ns)),
                        (as_on,) + tuple(_ns)).fetchone()
        if s is None:
            continue
        qty = s[0] if not hasattr(s, "keys") else s["qty"]
        if int(qty) == int(cq):
            con.execute("UPDATE stock_diff SET status='reconciled', closed_as_on=?, "
                        "closed_at=? WHERE id=?", (as_on, now_iso(), did))
            closed += 1
    con.commit()
    return closed


# ------------------------------------------------------------------- routes
def _newest_snapshot(con):
    """(as_on, rows) for the newest snapshot; Marg writes dd-mm-yyyy, and text
    order lies about that (the push_snapshot F-236 lesson), so the date is
    keyed properly here too."""
    def key(a):
        t = (a or "").strip().replace("/", "-").split("-")
        if len(t) == 3:
            try:
                d, m, y = (int(x) for x in t)
                if y > 1900 and 1 <= m <= 12:
                    return (y, m, d)
            except ValueError:
                pass
        return (0, 0, 0)
    dates = [r[0] for r in con.execute(
        "SELECT DISTINCT as_on FROM stock_snapshot").fetchall()]
    if not dates:
        return None, []
    as_on = max(dates, key=key)
    rows = con.execute(
        "SELECT item, qty, packing, pack_size FROM stock_snapshot "
        "WHERE as_on=? ORDER BY item", (as_on,)).fetchall()
    return as_on, rows


def _snapshot_qty_map(con, as_on):
    return {r[0] if not hasattr(r, "keys") else r["item"]:
            int((r[1] if not hasattr(r, "keys") else r["qty"]) or 0)
            for r in con.execute(
                "SELECT item, qty FROM stock_snapshot WHERE as_on=?", (as_on,))}


@bp.route("/page/count")
def page_count():
    """The staff counting screen, served live. S213 · F-245.

    The page is the S207 stock-check page, proven twice at phone width on a
    real dummy run -- with its item universe injected from THIS ledger's
    newest snapshot instead of a file built on another machine, and its
    Share button sending the finished count to /api/count, the endpoint that
    raises differences. The day this page went live, the three empty tables
    stopped needing a machine to fill them.
    """
    # S221 COUNTER VIEWER -- a named counter holds `viewer`, never `maker`:
    # maker is the day's money entry (medical.entry_role).
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    as_on, rows = _newest_snapshot(con)
    if not rows:
        return ("<h3>No stock snapshot on this server yet.</h3>"
                "<p>Load one via /api/snapshot (push_snapshot.py) first.</p>",
                503, {"Content-Type": "text/html; charset=utf-8"})
    _g = stock_gate(con, as_on)                              # S240 STOCK GATE
    if _g["verdict"] == "red" and not (_may_decide(u) and request.args.get("override") == "1"):
        return (_gate_page(_g, _may_decide(u), request.path + "?override=1"), 409,
                {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store"})
    items = []
    for r in rows:
        g = (lambda k, i: r[i] if not hasattr(r, "keys") else r[k])
        name, qty = g("item", 0), int(g("qty", 1) or 0)
        packing, ps = g("packing", 2) or "1*1", int(g("pack_size", 3) or 1)
        items.append({"n": name, "p": packing, "s": ps, "u": "",
                      "q": qty, "o": 1 if ps == 1 else 0,
                      "b": []})   # batches are not on this server (Phase B)
    data = {"as_on": as_on, "items": items,
            "checker": bool(_may_decide(u)), "user": (u or {}).get("user") or ""}
    try:
        with io.open(PAGE_COUNT, "r", encoding="utf-8") as fh:
            t = _s1699_body(fh.read())          # S1699: a <body> for the page, so Back / Home / Forward reaches it
    except OSError:
        return jsonify(ok=False, error="template_missing",
                       message="stock_check_live.html is not beside stock_app.py"), 503
    if t.count("__STOCK_DATA__") != 1:
        return jsonify(ok=False, error="template_bad",
                       message="the template must carry __STOCK_DATA__ exactly once"), 503
    html = t.replace("__STOCK_DATA__", json.dumps(data, separators=(",", ":")))
    return html, 200, {"Content-Type": "text/html; charset=utf-8",
                       "Cache-Control": "no-store"}


@bp.route("/page/diffs")
def page_diffs():
    """The checker's screen: every open difference, and the door it went out
    of. Renders /api/open; each cause button posts /api/diff/<id>/cause."""
    # S221 COUNTER VIEWER -- he may SEE the difference his count produced.
    # Naming its cause is still checker-only. S224 DIFFS ROLE: the page no
    # longer shows him that button -- /api/open tells it who is looking.
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    try:
        with io.open(PAGE_DIFFS, "r", encoding="utf-8") as fh:
            t = _s1699_body(fh.read())          # S1699: a <body> for the page, so Back / Home / Forward reaches it
    except OSError:
        return jsonify(ok=False, error="template_missing",
                       message="stock_diffs.html is not beside stock_app.py"), 503
    return t, 200, {"Content-Type": "text/html; charset=utf-8",
                    "Cache-Control": "no-store"}


@bp.route("/api/healthz")
def healthz():
    con = _db()
    ensure_schema(con)
    n_open = con.execute("SELECT COUNT(*) FROM stock_diff WHERE status='open'").fetchone()[0]
    n_counts = con.execute("SELECT COUNT(*) FROM stock_count").fetchone()[0]
    return jsonify(ok=True, unit=_unit, counts=n_counts, open_diffs=n_open,
                   causes=list(CAUSES))


@bp.route("/api/snapshot", methods=["POST"])
def api_snapshot():
    """Load one Marg closing-stock export's quantities, then auto-reconcile.

    Body: {"as_on":"27-08-2026","source":"...","items":[{"item":..,"qty":..,
           "packing":..,"pack_size":..,"rate_p":..}, ...]}
    """
    u, err = _snapshot_auth()
    if err:
        return err
    b = request.get_json(silent=True) or {}
    as_on = (b.get("as_on") or "").strip()
    items = b.get("items") or []
    if not as_on or not isinstance(items, list) or not items:
        return jsonify(ok=False, error="bad_request",
                       message="as_on and a non-empty items list are required."), 400
    con = _db()
    ensure_schema(con)
    # S243 SNAPSHOT SOURCE -- which sender is this? The computed feed
    # (push_expected) goes to stock_expected; Marg's export (push_snapshot) and
    # any sender the server does not recognise go to stock_snapshot, as before.
    # The two are told apart by the same rule stock_feed has used since S221.
    _kind = _feed_kind(b.get("source"))
    _table = "stock_expected" if _kind == "expected" else "stock_snapshot"
    if _kind == "expected":
        _expected_ensure(con)
    if _kind != "expected":                                   # S500 (F-799): a SHORT closing is never loaded as the day's closing
        _s500 = None
        try:
            import reports_watch                              # noqa: PLC0415
            _s500 = reports_watch.closing_short(con, as_on, len({(it.get("item") or "").strip() for it in items
                                                                  if isinstance(it, dict) and (it.get("item") or "").strip()}))
        except Exception as _ex_s500:                         # noqa: BLE001 -- the guard never breaks a push
            print("reports_watch.closing_short skipped: %s" % _ex_s500, file=sys.stderr)
        if _s500:
            return jsonify(ok=False, error="short_closing", as_on=as_on, items=_s500["items"], reference=_s500["ref"],
                           reference_day=_s500["ref_day"],
                           message="This closing lists %d items; recent closings list %d (the median of the last seven before it). "
                                   "A short list is not loaded (setting reports.closing_min_share = %d percent). Export the WHOLE stock again."
                                   % (_s500["items"], _s500["ref"], _s500["share"])), 409
    n = 0
    for it in items:
        name = (it.get("item") or "").strip()
        if not name:
            continue
        con.execute(
            "INSERT INTO " + _table + " (as_on,item,qty,packing,pack_size,loaded_at,source) "
            "VALUES (?,?,?,?,?,?,?) ON CONFLICT(as_on,item) DO UPDATE SET "
            "qty=excluded.qty, packing=excluded.packing, pack_size=excluded.pack_size, "
            "loaded_at=excluded.loaded_at, source=excluded.source",
            (as_on, name, int(it.get("qty") or 0), it.get("packing"),
             int(it.get("pack_size") or 1), now_iso(), b.get("source")))
        if it.get("rate_p") is not None:
            con.execute(
                "INSERT INTO stock_rate (item,rate_p,pack_size,as_of,source) VALUES (?,?,?,?,?) "
                "ON CONFLICT(item) DO UPDATE SET rate_p=excluded.rate_p, "
                "as_of=excluded.as_of, source=excluded.source",
                (name, int(it["rate_p"]), int(it.get("pack_size") or 1), as_on, b.get("source")))
        n += 1
    # S221 TWO PRICES -- keep EVERY pushed figure, append-only, with its source.
    # stock_snapshot is keyed (as_on,item) and last-write-wins, so until S243
    # Marg's export and the computed expected figure overwrote each other
    # whenever they shared an as_on (S243 SNAPSHOT SOURCE: the computed feed now
    # lands in stock_expected). This log is what makes them comparable.
    _feed_ensure(con)
    _now = now_iso()
    for it in items:
        _n = (it.get("item") or "").strip()
        if _n:
            con.execute("INSERT INTO stock_feed (as_on, source, item, qty, received_at)"
                        " VALUES (?,?,?,?,?)",
                        (as_on, b.get("source") or "", _n, int(it.get("qty") or 0), _now))
    con.commit()
    # S676: every name this closing prints has its section row by tonight (section_map.on_closing: a new name takes the owner's ruling on
    # its sisters first, the S268 word rule second; his word is never overwritten). Fail-soft: the closing stands whatever this does.
    try:
        if SECTION_MAP_OK and _kind != "expected":
            _sm.on_closing(con, [(it.get("item") or "").strip() for it in items if (it.get("item") or "").strip()],
                           by_user="closing %s" % as_on)
            con.commit()
    except Exception:                                          # noqa: BLE001
        con.rollback()
    # S528 (D709, charter 6): the rename memory is no longer told here. A push carries no capture moment; marg_take._rename_verify
    # (the collector's door, with the export's own stamp and the short-closing gate) is the ONE door for a rename sighting.
    # S221 D-b -- "recalculate at export". Items with no rate should be rare;
    # when a rate finally arrives, every open difference that had no value
    # gets one. A value already recorded is never moved by this.
    _f_ensure(con)
    revalued = _f_revalue(con)
    con.commit()
    # S243: a difference closes when MARG's export agrees with the count -- never
    # when our own computed figure does. The computed feed skips reconcile().
    closed = reconcile(con, as_on) if _kind != "expected" else 0
    return jsonify(ok=True, as_on=as_on, items=n, reconciled=closed,
                   revalued=revalued, stored_in=_table)


@bp.route("/api/count", methods=["POST"])
def api_count():
    """Submit a completed count. Differences are raised here, once.

    Body: {"marg_as_on":..,"bill_no":..,"bill_date":..,"items_total":376,
           "items":[{"item":..,"marg_qty":..,"counted_qty":..,"strips":..,
                     "loose":..,"pack_size":..,"packing":..,"counted_by":..,
                     "entered_by":..,"at":..,"batches":{...}}]}
    """
    u, err = _require("checker", "maker", "viewer")     # S221 COUNTER VIEWER
    if err:
        return err
    b = request.get_json(silent=True) or {}
    for k in ("marg_as_on", "bill_no", "bill_date"):
        if not (b.get(k) or "").strip():
            return jsonify(ok=False, error="bad_request",
                           message="marg_as_on, bill_no and bill_date are required — "
                                   "a count that is not pinned to a bill cannot be "
                                   "reconciled later."), 400
    items = b.get("items") or []
    if not items:
        return jsonify(ok=False, error="bad_request", message="No counted items."), 400
    _g = stock_gate(_db(), b["marg_as_on"].strip())          # S240 STOCK GATE
    if _g["verdict"] == "red" and not _may_decide(u):
        return jsonify(ok=False, error="stock_export_stale", reasons=_g["reasons"],
                       message="Marg ka stock export purana hai -- naya STOCK CLOSING export karwaiye. "
                               "The stock export is older than entries keyed after it; nothing was recorded."), 409

    out = _record_count(b, u)
    return jsonify(**out)


@bp.route("/api/open")
def api_open():
    # S208: this had no role check at all. Behind finance_app's fail-closed
    # gate it was never public, but "protected by something else" is how a
    # route ends up open the day it is mounted somewhere else. The machine
    # token must reach NOTHING but /api/snapshot, and this is what makes that
    # true in this file rather than in another one.
    u, err = _require("checker", "maker", "viewer")     # S221 COUNTER VIEWER
    if err:
        return err
    con = _db()
    ensure_schema(con)
    rows = con.execute(
        "SELECT id,item,found_on,marg_qty,counted_qty,diff,value_p,cause,cause_note,"
        "counted_by FROM stock_diff WHERE status='open' "
        "ORDER BY ABS(diff) DESC, item").fetchall()
    out = [dict(r) if hasattr(r, "keys") else dict(zip(
        ("id", "item", "found_on", "marg_qty", "counted_qty", "diff", "value_p",
         "cause", "cause_note", "counted_by"), r)) for r in rows]
    # S224 DIFFS ROLE -- the page draws only the controls this login may use.
    # `you` is the same shape /api/finding sends; the latest staff answer per
    # line rides along so a maker sees what he recorded. ADDITIVE: every field
    # the S213 page read is still here, unchanged.
    _f_ensure(con)
    _ans = _f_latest(con, "stock_diff_answer", [x["id"] for x in out],
                     ("reason", "note", "answered_by", "answered_at"))
    for x in out:
        _a = _ans.get(x["id"])
        x["answer"] = (dict(_a, label=STAFF_REASONS.get(_a["reason"], _a["reason"]))
                       if _a else None)
        x["cause_label"] = CAUSE_LABEL.get(x["cause"], x["cause"])
    _mc = _may_decide(u)
    return jsonify(ok=True, open=len(out), items=out, causes=list(CAUSES),
                   labels=CAUSE_LABEL, reasons=STAFF_REASONS,
                   you=dict(user=(u or {}).get("user") or "", may_cause=_mc,
                            may_answer=(not _mc) and _has_role(u, "maker")))


@bp.route("/api/diff/<int:did>/cause", methods=["POST"])
def api_cause(did):
    """Name the door it went out of. Checker only -- this is the judgement."""
    u, err = _require("checker")
    if err:
        return err
    b = request.get_json(silent=True) or {}
    cause = (b.get("cause") or "").strip().upper()
    if cause not in CAUSES:
        return jsonify(ok=False, error="bad_cause",
                       message="cause must be one of: %s" % ", ".join(CAUSES)), 400
    con = _db()
    ensure_schema(con)
    r = con.execute("SELECT id FROM stock_diff WHERE id=?", (did,)).fetchone()
    if not r:
        return jsonify(ok=False, error="not_found"), 404
    con.execute("UPDATE stock_diff SET cause=?, cause_note=?, cause_by=?, cause_at=? "
                "WHERE id=?", (cause, b.get("note"), u.get("user") or "",
                               now_iso(), did))
    con.commit()
    return jsonify(ok=True, id=did, cause=cause, label=CAUSE_LABEL[cause])


# ---- S221 FINDING: the document and its layers -------------------------------

@bp.route("/page/finding")
def page_finding():
    """The audit document. One page, three readers: the owner adjudicates, the
    staff answer, and the print button makes the hard copy. Which of those a
    viewer gets is decided by the server on /api/finding, never by the page."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    try:
        with io.open(PAGE_FINDING, "r", encoding="utf-8") as fh:
            t = fh.read()
    except OSError:
        return jsonify(ok=False, error="template_missing",
                       message="stock_finding.html is not beside stock_app.py"), 503
    return t, 200, {"Content-Type": "text/html; charset=utf-8",
                    "Cache-Control": "no-store"}


@bp.route("/api/findings")
def api_findings():
    """Every sealed finding, newest first -- the way in to the document."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    _f_ensure(con)
    out = []
    for r in con.execute(
            "SELECT f.count_id, f.finding_no, f.sealed_at, f.lines_n, "
            " c.marg_as_on, c.submitted_by, c.items_counted "
            "FROM stock_finding f JOIN stock_count c ON c.id=f.count_id "
            "ORDER BY f.count_id DESC LIMIT 50"):
        out.append(dict(count_id=r[0], finding_no=r[1], sealed_at=r[2],
                        lines=r[3], marg_as_on=r[4], submitted_by=r[5],
                        items_counted=r[6]))
    return jsonify(ok=True, findings=out)


@bp.route("/api/finding/<int:cid>")
def api_finding(cid):
    """THE DOCUMENT, composed here and nowhere else (D349). The owner's screen,
    the staff's phone and the printed sheet all render this one payload, so no
    number can differ between them."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    _f_ensure(con)
    f = con.execute("SELECT finding_no, sealed_at, seal_md5, basis, lines_n "
                    "FROM stock_finding WHERE count_id=?", (cid,)).fetchone()
    if not f:
        return jsonify(ok=False, error="not_found",
                       message="No sealed finding for count %d." % cid), 404
    c = con.execute("SELECT marg_as_on, bill_no, bill_date, started_at, submitted_at,"
                    " submitted_by, items_total, items_counted FROM stock_count "
                    "WHERE id=?", (cid,)).fetchone()
    who_c, who_e = [], []
    for r in con.execute("SELECT DISTINCT counted_by, entered_by FROM stock_count_item "
                         "WHERE count_id=?", (cid,)):
        if r[0] and r[0] not in who_c:
            who_c.append(r[0])
        if r[1] and r[1] not in who_e:
            who_e.append(r[1])

    rows = con.execute(
        "SELECT id, item, marg_qty, counted_qty, diff, pack_size, value_p, cause, "
        " cause_note, status, counted_by FROM stock_diff WHERE count_id=? "
        "ORDER BY (value_p IS NULL), ABS(COALESCE(value_p,0)) DESC, item", (cid,)).fetchall()
    ids = [r[0] for r in rows]
    ans = _f_latest(con, "stock_diff_answer", ids,
                    ("reason", "note", "answered_by", "answered_at"))
    dec = _f_latest(con, "stock_diff_decision", ids,
                    ("decision", "recover_from", "recover_p", "recovery_state",
                     "note", "decided_by", "decided_at"))

    valued, unvalued = [], []
    t = dict(written_off_p=0, to_recover_p=0, explained_p=0, undecided_p=0,
             short_p=0, over_p=0, undecided_lines=0, recover_lines=0,
             writeoff_lines=0, explained_lines=0, settled_p=0)
    for r in rows:
        d = dec.get(r[0])
        a = ans.get(r[0])
        if a:
            a = dict(a, label=STAFF_REASONS.get(a["reason"], a["reason"]))
        # S221 TWO PRICES. value_p has always been the LAST PURCHASE RATE times
        # the difference -- the owner's cost -- and until this kit the document
        # called it MRP. It is now named for what it is, and a real MRP figure
        # sits beside it, from the item's own strip rate.
        _mrp = _mrp_value_p(con, r[1], r[4])
        line = dict(id=r[0], item=r[1], marg_qty=r[2], counted_qty=r[3], diff=r[4],
                    pack_size=r[5], value_p=r[6], cause=r[7],
                    cause_label=CAUSE_LABEL.get(r[7], r[7]), cause_note=r[8],
                    status=r[9], counted_by=r[10], answer=a, decision=d,
                    cost_p=r[6],                 # the purchase-rate value
                    mrp_p=_mrp,                  # the selling-rate value
                    priced_by=("both" if (r[6] is not None and _mrp is not None)
                               else "cost only" if r[6] is not None
                               else "mrp only" if _mrp is not None else "neither"),
                    line_state=("closed" if d else "open"))
        if r[6] is None:
            unvalued.append(line)
            if not d:
                t["undecided_lines"] += 1
            continue
        valued.append(line)
        v = int(r[6])
        if v < 0:
            t["short_p"] += -v
        else:
            t["over_p"] += v
        loss = -v if v < 0 else 0
        if not d:
            t["undecided_p"] += loss
            t["undecided_lines"] += 1
        elif d["decision"] == "WRITE_OFF":
            t["written_off_p"] += loss
            t["writeoff_lines"] += 1
        elif d["decision"] == "RECOVER":
            amt = int(d["recover_p"] or loss)
            if (d["recovery_state"] or "open") == "settled":
                t["settled_p"] += amt
            else:
                t["to_recover_p"] += amt
            t["recover_lines"] += 1
        elif d["decision"] == "EXPLAINED":
            t["explained_p"] += loss
            t["explained_lines"] += 1

    recovery = [dict(item=l["item"], person=(l["decision"] or {}).get("recover_from"),
                     amount_p=int((l["decision"] or {}).get("recover_p") or
                                  (-l["value_p"] if l["value_p"] and l["value_p"] < 0 else 0)),
                     state=(l["decision"] or {}).get("recovery_state") or "open")
                for l in valued
                if l["decision"] and l["decision"]["decision"] == "RECOVER"]
    writeoffs = [dict(item=l["item"], value_p=l["value_p"]) for l in valued
                 if l["decision"] and l["decision"]["decision"] == "WRITE_OFF"]

    vouchers = [dict(voucher_no=r[0], voucher_date=_dmy_any(r[1]), note=r[2], scan_ref=r[3],
                     recorded_by=r[4], recorded_at=r[5])
                for r in con.execute(
                    "SELECT voucher_no, voucher_date, note, scan_ref, recorded_by,"
                    " recorded_at FROM stock_voucher WHERE count_id=? ORDER BY id", (cid,))]

    # S221 TWO PRICES -- how many lines could be priced at all, and by which
    # route. A total is only honest beside the count of what it could not reach.
    t["priced_both"] = sum(1 for l in valued if l["priced_by"] == "both")
    t["priced_cost_only"] = sum(1 for l in valued if l["priced_by"] == "cost only")
    t["priced_mrp_only"] = sum(1 for l in valued if l["priced_by"] == "mrp only")
    t["priced_none"] = len(unvalued)
    t["mrp_short_p"] = sum(-int(l["mrp_p"]) for l in valued
                           if l["mrp_p"] is not None and l["mrp_p"] < 0)
    live = _f_seal_md5(con, cid)
    return jsonify(
        ok=True,
        you=dict(user=(u or {}).get("user") or "", may_decide=_may_decide(u)),
        finding=dict(no=f[0], count_id=cid, sealed_at=f[1], seal=f[2],
                     seal_ok=(live == f[2]), seal_now=live, basis=f[3],
                     lines_sealed=f[4], marg_as_on=c[0], bill_no=c[1],
                     bill_date=c[2], started_at=c[3], submitted_at=c[4],
                     submitted_by=c[5], items_total=c[6], items_counted=c[7],
                     counted_by=who_c, entered_by=who_e),
        lines=valued, unvalued=unvalued, totals=t,
        recovery=recovery, writeoffs=writeoffs, vouchers=vouchers,
        reasons=STAFF_REASONS, decisions=list(DECISIONS),
        decision_labels=DECISION_LABEL, readiness=_f_readiness(con, cid))


def _has_role(u, role):
    """S224 DIFFS ROLE. The live login carries the UNIT roles in `roles`
    (finance_app.require: dict(u, roles=sorted(have))) and the broker's
    clinic-wide role ('doctor', 'staff') in `role`. Look in both, so the owner
    is the checker here exactly when the unit_role table says so."""
    u = u or {}
    return role in (u.get("roles") or ()) or u.get("role") == role


def _may_decide(u):
    """Only the checker rules on a line. The server decides this, not the page."""
    return _has_role(u, "checker") or bool((u or {}).get("is_checker"))


@bp.route("/api/diff/<int:did>/answer", methods=["POST"])
def api_diff_answer(did):
    """The staff layer. Evidence, never state: it cannot change a quantity, a
    value, a cause or a decision, and the row it writes is append-only."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    b = request.get_json(silent=True) or {}
    reason = (b.get("reason") or "").strip()
    if reason not in STAFF_REASONS:
        return jsonify(ok=False, error="bad_reason",
                       message="reason must be one of: %s"
                               % ", ".join(sorted(STAFF_REASONS))), 400
    con = _db()
    _f_ensure(con)
    if not con.execute("SELECT 1 FROM stock_diff WHERE id=?", (did,)).fetchone():
        return jsonify(ok=False, error="not_found"), 404
    con.execute("INSERT INTO stock_diff_answer (diff_id, reason, note, answered_by,"
                " answered_at) VALUES (?,?,?,?,?)",
                (did, reason, (b.get("note") or "").strip() or None,
                 (u or {}).get("user") or "", now_iso()))
    con.commit()
    return jsonify(ok=True)


@bp.route("/api/diff/<int:did>/decision", methods=["POST"])
def api_diff_decision(did):
    """The owner's ruling on one line. Append-only; the latest is shown and
    every earlier one stays on the record.

    LOG ONLY (the owner's ruling D-c). A RECOVER writes a name and an amount
    and NOTHING ELSE HAPPENS -- no staff ledger, no advance, no deduction, not
    here and not by anything this calls. Deterrence is the purpose; the money
    is not taken by software.
    """
    u, err = _require("checker")
    if err:
        return err
    b = request.get_json(silent=True) or {}
    d = (b.get("decision") or "").strip().upper()
    if d not in DECISIONS:
        return jsonify(ok=False, error="bad_decision",
                       message="decision must be one of: %s" % ", ".join(DECISIONS)), 400
    con = _db()
    _f_ensure(con)
    row = con.execute("SELECT value_p FROM stock_diff WHERE id=?", (did,)).fetchone()
    if not row:
        return jsonify(ok=False, error="not_found"), 404
    val = row[0]
    rec_from, rec_p, state = None, None, "none"
    if d == "RECOVER":
        rec_from = (b.get("recover_from") or "").strip()
        if not rec_from:
            return jsonify(ok=False, error="bad_request",
                           message="A recovery has to name a person."), 400
        # D-a: A RECOVERY IS VALUED AT MRP. Cost is the fallback ONLY when the
        # item has never sold, and the answer says which was used so the figure
        # on a person's name is never a mystery.
        _item = con.execute("SELECT item, diff FROM stock_diff WHERE id=?",
                            (did,)).fetchone()
        _mrpv = _mrp_value_p(con, _item[0], _item[1]) if _item else None
        _basis = "MRP"
        if _mrpv is None:
            _mrpv, _basis = val, ("cost (this item has never sold)"
                                  if val is not None else None)
        if _mrpv is None and b.get("recover_p") in (None, ""):
            return jsonify(ok=False, error="no_value",
                           message="This line has neither a selling price nor a purchase "
                                   "rate, so there is no amount to recover. Set a rate "
                                   "first, or type the amount."), 400
        if b.get("recover_p") not in (None, ""):
            rec_p, _basis = int(b["recover_p"]), "typed in by hand"
        else:
            rec_p = (-int(_mrpv) if _mrpv < 0 else 0)
        state = "settled" if b.get("settled") else "open"
    con.execute(
        "INSERT INTO stock_diff_decision (diff_id, decision, recover_from, recover_p,"
        " recovery_state, note, decided_by, decided_at) VALUES (?,?,?,?,?,?,?,?)",
        (did, d, rec_from, rec_p, state, (b.get("note") or "").strip() or None,
         (u or {}).get("user") or "", now_iso()))
    # D-d: the LINE closes on a decision; a recovery AMOUNT stays open on its own.
    con.execute("UPDATE stock_diff SET status='closed', closed_at=? WHERE id=?",
                (now_iso(), did))
    con.commit()
    return jsonify(ok=True, decision=d, label=DECISION_LABEL[d],
                   recover_p=rec_p, recovery_state=state,
                   basis=(_basis if d == "RECOVER" else None))


@bp.route("/api/rate", methods=["POST"])
def api_rate():
    """Type in a rate for an item Marg's export did not carry (D-b), then
    re-value every open difference that was waiting on one."""
    u, err = _require("checker")
    if err:
        return err
    b = request.get_json(silent=True) or {}
    item = (b.get("item") or "").strip()
    try:
        rate_p = int(round(float(b.get("rate_p"))))
    except (TypeError, ValueError):
        rate_p = -1
    if not item or rate_p < 0:
        return jsonify(ok=False, error="bad_request",
                       message="item and a rate in paise are required."), 400
    con = _db()
    ensure_schema(con)
    _f_ensure(con)
    con.execute("INSERT INTO stock_rate (item,rate_p,pack_size,as_of,source) "
                "VALUES (?,?,?,?, 'manual') ON CONFLICT(item) DO UPDATE SET "
                "rate_p=excluded.rate_p, as_of=excluded.as_of, source='manual'",
                (item, rate_p, int(b.get("pack_size") or 1), now_iso()[:10]))
    n = _f_revalue(con)
    con.commit()
    return jsonify(ok=True, item=item, rate_p=rate_p, revalued=n)


@bp.route("/api/voucher", methods=["POST"])
def api_voucher():
    """Record the Marg stock-adjustment voucher for this finding, by number and
    date (S207 R6: a write-off is not finished until Marg agrees). `scan_ref`
    holds wherever the scanned copy was kept -- the scan itself is preserved
    outside this table until Marg's own vouchers can be exported."""
    u, err = _require("checker", "maker")
    if err:
        return err
    b = request.get_json(silent=True) or {}
    cid = b.get("count_id")
    no = (b.get("voucher_no") or "").strip()
    date = (b.get("voucher_date") or "").strip()
    if not (cid and no and date):
        return jsonify(ok=False, error="bad_request",
                       message="count_id, voucher_no and voucher_date are required."), 400
    con = _db()
    _f_ensure(con)
    con.execute("INSERT INTO stock_voucher (count_id, voucher_no, voucher_date, note,"
                " scan_ref, recorded_by, recorded_at) VALUES (?,?,?,?,?,?,?)",
                (int(cid), no, date, (b.get("note") or "").strip() or None,
                 (b.get("scan_ref") or "").strip() or None,
                 (u or {}).get("user") or "", now_iso()))
    con.commit()
    return jsonify(ok=True)
# ---- end S221 FINDING --------------------------------------------------------


@bp.route("/page/drift")
def page_drift():
    """Expected vs Marg, run after run. The evidence the spot-count bridge will
    need before it can be armed (the owner, 03-Sep)."""
    u, err = _require("checker", "maker")
    if err:
        return err
    try:
        with io.open(PAGE_DRIFT, "r", encoding="utf-8") as fh:
            t = fh.read()
    except OSError:
        return jsonify(ok=False, error="template_missing",
                       message="stock_drift.html is not beside stock_app.py"), 503
    return t, 200, {"Content-Type": "text/html; charset=utf-8",
                    "Cache-Control": "no-store"}


@bp.route("/api/drift")
def api_drift():
    """For each item and each as-on date that has BOTH feeds: what we computed,
    what Marg says, and the gap.

    A BUG is an item out by the same amount on every run. An EVENT is an item
    that agreed for weeks and then did not. Nothing here decides which; it
    keeps the series so a person can see the difference at a glance -- which a
    printed comparison, thrown away each morning, never could.
    """
    u, err = _require("checker", "maker")
    if err:
        return err
    con = _db()
    _feed_ensure(con)
    # S577 (3.3 F): the figures of record are stock_figure's -- Marg's figure and the shelf figure, each on the capture it stands on. The PC's
    # push_expected series (the old drift) is shown beside them to the DOCTOR role only, headed "PC's old estimate (retiring)".
    doctor = _has_role(u, "doctor")
    rec, cap = _s577_record(con)
    out = []
    pc = {}
    if doctor:
        latest = _feed_latest(con)
        byday = {}
        for (as_on, kind), v in latest.items():
            for item, qty in v["items"].items():
                byday.setdefault((as_on, item), {})[kind] = qty
        for (as_on, item) in sorted(byday, key=lambda k: (_proof_day_key(k[0]), k[1])):   # S488 (F-753): a day sorts as a date
            v = byday[(as_on, item)]
            if "expected" not in v or "marg" not in v:
                continue
            d = int(v["expected"]) - int(v["marg"])
            e = pc.setdefault(item, dict(runs=0, deltas=[], days=[]))
            e["runs"] += 1
            e["deltas"].append(d)
            e["days"].append(as_on)
    for item in sorted(set(rec) | set(pc)):
        r = rec.get(item) or {}
        e = pc.get(item) or dict(runs=0, deltas=[], days=[])
        ds = e["deltas"]
        nz = [x for x in ds if x != 0]
        same = len(set(nz)) == 1 and len(nz) == len(ds) and len(ds) > 1
        if not doctor:
            verdict = "PC's old estimate (retiring) -- shown to the doctor only"
        elif not ds:
            verdict = "no PC estimate for this item"
        elif not nz:
            verdict = "agrees every day"
        elif len(ds) == 1:
            verdict = "first day compared -- too early to say which"   # ONE day is not a series
        elif same:
            verdict = "SAME gap every day -- look at the arithmetic"
        else:
            verdict = "gap on some days -- look at the shelf"
        out.append(dict(item=item, marg=r.get("marg"), shelf=r.get("shelf"), gap_now=r.get("gap"), approx=r.get("approx"), named=r.get("named"),
                        marg_as_on=r.get("marg_as_on"), capture_at=r.get("capture_at"),
                        runs=e["runs"], last=(ds[-1] if ds else None), agreed=len(ds) - len(nz), disagreed=len(nz), verdict=verdict,
                        pc_old_head="PC's old estimate (retiring)",
                        cost_p=_rate_p(con, item), mrp_p=_mrp_p(con, item), days=e["days"][-8:], deltas=ds[-8:]))
    out.sort(key=lambda x: (-x["disagreed"], -abs(x["last"] or 0), -abs(x["gap_now"] or 0), x["item"]))
    feeds = [dict(as_on=r[0], source=r[1], items=r[2], first=r[3], last=r[4])
             for r in con.execute(
                 "SELECT as_on, source, COUNT(*), MIN(received_at), MAX(received_at) "
                 "FROM stock_feed GROUP BY as_on, source ORDER BY substr(as_on,7,4)||substr(as_on,4,2)||substr(as_on,1,2) DESC, source"
                 " LIMIT 40")] if doctor else []
    rdy = _readiness_safe(con)
    return jsonify(ok=True, items=out, feeds=feeds, readiness=rdy,
                   purchase=purchase_due(con),
                   comparable=len([x for x in out if x["runs"]]),
                   record=dict(as_on=(cap or {}).get("as_on"), capture_at=(cap or {}).get("stamp_iso"), end_day=(cap or {}).get("end_day"),
                               ready=bool(cap), source="stock_figure (Marg's figure and the shelf figure, by printed name on the newest usable closing)"),
                   note=("The figures of record are Marg's figure and the shelf figure (stock_figure). The PC's old estimate (retiring) is "
                         "shown beside them to the doctor only; a day of it is comparable only when both feeds arrived."))


@bp.route("/api/losses")
def api_losses():
    """Where the stock actually goes, by cause and by item.

    Shortages only (diff < 0) for the loss totals -- a surplus is a different
    question and is reported separately rather than netted off. Netting them
    would hide two errors behind one small number.

    S208: role-checked here as well as at the app's front gate. This is money
    by cause -- it is not a page for whoever happens to be signed in.
    """
    u, err = _require("checker", "maker")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    frm = request.args.get("from") or "0000-00-00"
    to = request.args.get("to") or "9999-99-99"
    by_cause = con.execute(
        "SELECT cause, COUNT(*) n, SUM(-diff) units, SUM(COALESCE(-value_p,0)) value_p "
        "FROM stock_diff WHERE diff<0 AND substr(found_on,7,4)||'-'||substr(found_on,4,2)||'-'||substr(found_on,1,2) BETWEEN ? AND ? "
        "GROUP BY cause ORDER BY units DESC", (frm, to)).fetchall()
    by_item = con.execute(
        "SELECT item, COUNT(*) times, SUM(-diff) units, SUM(COALESCE(-value_p,0)) value_p "
        "FROM stock_diff WHERE diff<0 AND substr(found_on,7,4)||'-'||substr(found_on,4,2)||'-'||substr(found_on,1,2) BETWEEN ? AND ? "
        "GROUP BY item ORDER BY units DESC LIMIT 40", (frm, to)).fetchall()
    surplus = con.execute(
        "SELECT COUNT(*) n, SUM(diff) units FROM stock_diff "
        "WHERE diff>0 AND substr(found_on,7,4)||'-'||substr(found_on,4,2)||'-'||substr(found_on,1,2) BETWEEN ? AND ?", (frm, to)).fetchone()
    repeat = con.execute(
        "SELECT item, COUNT(*) times FROM stock_diff WHERE substr(found_on,7,4)||'-'||substr(found_on,4,2)||'-'||substr(found_on,1,2) BETWEEN ? AND ? "
        "GROUP BY item HAVING COUNT(*)>1 ORDER BY times DESC LIMIT 20",
        (frm, to)).fetchall()

    def L(rows, keys):
        return [dict(r) if hasattr(r, "keys") else dict(zip(keys, r)) for r in rows]
    return jsonify(
        ok=True, **{"from": frm}, to=to,
        by_cause=L(by_cause, ("cause", "n", "units", "value_p")),
        by_item=L(by_item, ("item", "times", "units", "value_p")),
        repeat_offenders=L(repeat, ("item", "times")),
        surplus=dict(surplus) if hasattr(surplus, "keys")
        else dict(zip(("n", "units"), surplus)),
        labels=CAUSE_LABEL)


# ---- S226 READINESS: read first, know the data ------------------------------
# The owner, 06-Sep-2026: the drift page and the count page must OPEN with
# data-readiness lines, before any result -- "Read first, know the data."
#
# Nothing in this section computes stock, decides anything, or writes to a
# live table. It reports the HORIZON of each feed: how far the books can see.
# A difference read without that horizon is unreadable -- 13 items sat below
# zero on 05-Sep not because the shelf was empty but because purchases were
# known only to 03-Sep, and the page did not say so where a reader would look.
#
# EVERY block is guarded on its own. A readiness header that can take a page
# down is worse than no header at all (S209, four hours).

def _r_rupees(paise):
    """Paise -> 'Rs 3,54,879.00'. Indian grouping, the way every report the
    owner reads prints a figure."""
    try:
        n = int(paise or 0)
    except Exception:
        return "Rs 0.00"
    sign = "-" if n < 0 else ""
    n = abs(n)
    whole, p = divmod(n, 100)
    s = str(whole)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    return "%sRs %s.%02d" % (sign, s, p)


def _r_dmy(iso):
    """yyyy-mm-dd -> dd-mm-yyyy, the way Marg prints a date. Anything that is
    not a plain ISO date is handed back untouched rather than mangled."""
    s = str(iso or "").strip()[:10]
    if _re221.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return "%s-%s-%s" % (s[8:10], s[5:7], s[0:4])
    return str(iso or "")


def _r_stamp(ts):
    """An ISO timestamp -> 'dd-mm-yyyy HH:MM'."""
    s = str(ts or "").strip()
    if len(s) >= 16 and s[10] in ("T", " "):
        return "%s %s" % (_r_dmy(s[:10]), s[11:16])
    return _r_dmy(s)


def _r_days(a, b):
    """Whole days from a to b, or None when either is not a date."""
    try:
        return (dt.date.fromisoformat(str(b)[:10])
                - dt.date.fromisoformat(str(a)[:10])).days
    except Exception:
        return None


def _r_billkey(b):
    """Order bill numbers by their trailing digits, not as text. A003396 and
    A0003396 both sort by 3396; anything without digits sorts first."""
    s = str(b or "")
    m = _re221.search(r"(\d+)\s*$", s)
    return (int(m.group(1)) if m else -1, s)


def _r_sale(con):
    """The sale report's horizon: the last business day the server holds, the
    LAST BILL NUMBER of that day, and how many bills that day carries."""
    out = dict(ok=False, business_date=None, bill_no=None, bills=None,
               days_behind=None, line="Sale report: nothing has reached the server yet.")
    try:
        _all = _s695_sale_rows(con, is_return=0)                 # S695: the spine's sales ...
        d = max((str(x[3] or "") for x in _all), default="") or None
        r = con.execute("SELECT MAX(business_date) FROM sale_line_item WHERE unit=? AND is_return=0", (_unit,)).fetchone()
        d_old = (r[0] if r else None) or None                    # ... and the door's own newest day: the horizon is whichever is newer
        if d_old and (not d or str(d_old)[:10] > d):
            d = str(d_old)[:10]
            _all = [(x[0], 0, x[2], x[3], x[4], x[5], 0) for x in con.execute(
                "SELECT bill_no, is_return, qty_raw, business_date, pack, item_key FROM sale_line_item WHERE unit=? AND is_return=0 AND business_date=?", (_unit, d))]
        if not d:
            return out
        bills = sorted({str(x[0]) for x in _all if x[3] == d and x[0]})
        out["business_date"] = str(d)[:10]
        out["bills"] = len(bills)
        out["bill_no"] = max(bills, key=_r_billkey) if bills else None
        out["days_behind"] = _r_days(out["business_date"], now_iso()[:10])
        out["ok"] = True
        out["line"] = ("Sale report: current to %s, last bill %s (%d bill%s that day)."
                       % (_r_dmy(out["business_date"]), out["bill_no"] or "-",
                          out["bills"], "" if out["bills"] == 1 else "s"))
        if _S695_STATE.get("behind"):                            # S695: the spine's gate has refused its builds; the old store answers
            out["line"] += " The spine is behind the door; the sale figures come from the old store until it builds again."
    except Exception:
        out["line"] = ("Sale report: the server could not be read for this. "
                       "That is not the same as no sale report -- it is unknown.")
    return out


def _r_returns(con):
    """The last credit note processed, and the sentence the owner wants on
    every logged result."""
    out = dict(ok=False, bill_no=None, business_date=None,
               sentence="No sale return has been processed on the server yet.")
    try:
        _all = _s695_sale_rows(con, is_return=1)                 # S695: the spine's credit notes ...
        d = max((str(x[3] or "") for x in _all), default="") or None
        r = con.execute("SELECT MAX(business_date) FROM sale_line_item WHERE unit=? AND is_return=1", (_unit,)).fetchone()
        d_old = (r[0] if r else None) or None                    # ... and the door's: whichever is newer
        if d_old and (not d or str(d_old)[:10] > d):
            d = str(d_old)[:10]
            _all = [(x[0], 1, x[2], x[3], x[4], x[5], 0) for x in con.execute(
                "SELECT bill_no, is_return, qty_raw, business_date, pack, item_key FROM sale_line_item WHERE unit=? AND is_return=1 AND business_date=?", (_unit, d))]
        if not d:
            return out
        cns = sorted({str(x[0]) for x in _all if x[3] == d and x[0]})
        out["business_date"] = str(d)[:10]
        out["bill_no"] = max(cns, key=_r_billkey) if cns else None
        out["ok"] = True
        out["sentence"] = ("All sale returns up to credit-note %s dated %s have "
                           "been processed." % (out["bill_no"] or "-",
                                                _r_dmy(out["business_date"])))
    except Exception:
        out["sentence"] = ("The sale returns could not be read from the server, "
                           "so how far they are processed is unknown.")
    return out


def _r_purchase(con):
    """Purchases: how far they are known, and THE LAST DAY'S BILLS listed the
    way the Bill-wise purchase report shows them -- supplier, bill number,
    date, amount. The owner's words, 06-Sep."""
    out = dict(ok=False, bill_date=None, bills=[], bills_n=0, amount_p=0,
               known_to_feed=None, exports=[], days_behind=None,
               line="Purchases: nothing has reached the server yet.")
    try:
        out["known_to_feed"] = _purchases_known_to(con)
    except Exception:
        pass
    try:
        r = con.execute("SELECT MAX(bill_date) FROM purchase_bill "
                        "WHERE bill_date IS NOT NULL AND bill_date<>''").fetchone()
        d = (r[0] if r else None) or None
        if d:
            out["bill_date"] = str(d)[:10]
            for b in con.execute(
                    "SELECT supplier, bill_no, bill_date, amount_p, cash_p, credit_p "
                    "FROM purchase_bill WHERE bill_date=? ORDER BY supplier, bill_no",
                    (out["bill_date"],)):
                out["bills"].append(dict(
                    supplier=b[0], bill_no=b[1], bill_date=str(b[2] or "")[:10],
                    amount_p=int(b[3] or 0), cash_p=int(b[4] or 0),
                    credit_p=int(b[5] or 0)))
            out["bills_n"] = len(out["bills"])
            out["amount_p"] = sum(x["amount_p"] for x in out["bills"])
            out["days_behind"] = _r_days(out["bill_date"], now_iso()[:10])
            out["ok"] = True
            out["line"] = ("Purchases: current to %s -- %d bill%s that day, %s."
                           % (_r_dmy(out["bill_date"]), out["bills_n"],
                              "" if out["bills_n"] == 1 else "s",
                              _r_rupees(out["amount_p"])))
    except Exception:
        out["line"] = ("Purchases: the purchase books could not be read from the "
                       "server, so how far they are known is unknown.")
    try:
        for e in con.execute(
                "SELECT type, period_from, period_to, export_stamp, received_at, "
                "n_rows FROM purchase_export WHERE superseded_by IS NULL "
                "ORDER BY received_at DESC LIMIT 6"):
            out["exports"].append(dict(
                type=e[0], period_from=str(e[1] or "")[:10],
                period_to=str(e[2] or "")[:10], export_stamp=e[3],
                received_at=e[4], n_rows=int(e[5] or 0)))
    except Exception:
        pass
    return out


def _r_stock(con):
    """S584 (F-931 b): the figures of record the stock-now table stands on -- Marg's closing CAPTURE (stock_figure.capture_at, the one
    _s577_record reads) and the shelf figure's basis (the newest full count, stock_figure.count_family) -- in ONE line. The old pushes (the
    PC's push_expected and Marg's push_snapshot, the feed table) are no longer read here; api_drift's PC series stays as the 4b-2 witness.
    out['marg'] keeps its shape (as_on dd-mm-yyyy, processed_at = the capture's stamp, items) for readiness()'s warning; 'expected' is gone."""
    out = dict(ok=False, marg=None,
               line="Stock export: nothing has reached the server yet.")
    try:
        sp = _s524_spine()
        if not _sf.ready(sp):
            return out
        ctx = _sf.Ctx(con, sp, read_only=True)                # S603 (F-953): a read never judges a start capture
        cap = _sf.capture_at(sp, None, ctx)
        if cap is None:
            return out
        n_items = int((sp.q("SELECT COUNT(*) AS n FROM sp_close_name WHERE md5=?", cap["md5"]) or [{"n": 0}])[0]["n"] or 0)
        out["marg"] = dict(as_on=_r_dmy(cap["as_on"]), source="spine", items=n_items, processed_at=cap["stamp_iso"])
        out["ok"] = True
        si = str(cap["stamp_iso"] or "")
        parts = ["Marg's closing stock: as on %s, taken %s-%s %s (%d items)." % (_r_dmy(cap["as_on"]), si[8:10], si[5:7], si[11:16], n_items)]
        cf = _sf.count_family(con, ctx) or {}
        days = sorted(str(v.get("day") or "")[:10] for v in cf.values() if v.get("day"))
        if days:
            parts.append("The shelf figure: the count of %s carried forward to that closing through Marg's sales, purchases and the filed vouchers."
                         % _r_dmy(days[-1]))
        else:
            parts.append("The shelf figure: no full count yet.")
        out["line"] = " ".join(parts)
    except Exception:
        out["line"] = ("Stock export: the spine's closing table could not be read, so the "
                       "capture's date and time are unknown.")
    return out


# ---- S240 STOCK GATE: "a count refuses when its Marg export is older than the day's last entry" ----
# S228 Phase 1, item 2. The owner's rule: no count is measured against a closing-stock export that
# was taken BEFORE entries it should contain were keyed in Marg -- a residue across an un-keyed day is
# not stock movement (Kedar's bill 160, dated 01-09, keyed after the 05-09 closing: S228).
#
# The server cannot see Marg's keying times. It CAN see the order of Marg's own exports, by their
# capture stamps, and that is enough for the two rules below. Nothing here writes anything.
#
#   R1  BILLS KEYED AFTER THE STOCK -- LISTED, NOT A REFUSAL (rev 2, the owner's correction of
#       11-Sep). An item-wise purchase export taken AFTER the stock export carries a bill, dated inside
#       what the earlier item-wise exports already covered, that none of them carried. The invoice date
#       is not the day the goods arrived: "Ravi bill date is 6 but it arrived late, don't confuse, the
#       physical stock was the actual inventory at that time." So such a bill is either goods that were
#       on the shelf and keyed late (the stock export is short) OR goods that came after (the export is
#       right). The server cannot tell which -- AMBER, with the bills named for a person to look at.
#   R2  PURCHASES EXPORTED TO THE STOCK DAY. The item-wise purchase exports reach at least the day
#       before the stock's as-on date (D463: 1st -> date, every punch day). Otherwise RED.
#   Where R1 has nothing earlier to compare with, it says so (amber) -- never a silent pass.
#
# A red gate stops a STAFF count (the count page refuses, in Hinglish; the submit answers 409).
# The checker sees the same reasons and may open the count anyway (?override=1) -- his decision,
# recorded in the readiness frozen beside the finding. Every figure here is guarded: a gate that can
# take the count page down is worse than no gate (S209).

_GATE_LINE_TYPES = ("ITEMWISE", "BILLITEMWISE")
# The gate can be switched off without a code change: STOCK_GATE=off in the service environment.
# Only for an emergency the owner calls -- it is on by default, and the walks run with it on.
GATE_ON = os.environ.get("STOCK_GATE", "on").strip().lower() != "off"


def _gate_stamp(ts):
    """'2026-09-06T09:01:01' -> '20260906-090101' (the export-stamp shape). None if unreadable."""
    s = str(ts or "")
    if len(s) >= 19 and s[4] == "-" and s[10] in "T ":
        return s[0:4] + s[5:7] + s[8:10] + "-" + s[11:13] + s[14:16] + s[17:19]
    return None


def stock_gate(con, as_on=None):
    """{verdict: green|amber|red, reasons:[...], notes:[...], as_on, stock_at}. Reads only."""
    out = dict(verdict="green", reasons=[], notes=[], late_bills=[], as_on=None, stock_at=None)
    if not GATE_ON:
        out["notes"].append("The count gate is switched off (STOCK_GATE=off).")
        out["verdict"] = "amber"
        return out
    try:
        if not as_on:
            as_on, _rows = _newest_snapshot(con)
        out["as_on"] = as_on
        day = _iso(as_on)
        if not day:
            out["notes"].append("No stock export to judge.")
            out["verdict"] = "amber"
            return out
        dmy = "%s-%s-%s" % (day[8:10], day[5:7], day[0:4])
        r = con.execute("SELECT MIN(received_at) FROM stock_feed WHERE as_on IN (?,?) AND source LIKE "
                        "'push_snapshot%'", (dmy, day)).fetchone()
        t = (r[0] if r else None)
        out["stock_at"] = t
        if not t:
            # R3: the figures for this day came from OUR computation (push_expected), not from a Marg
            # closing-stock export -- a count against them would measure us against ourselves (F-350).
            out["reasons"].append(
                "There is no Marg STOCK CLOSING export as on %s -- the figures for that day are our own "
                "computed ones. Export STOCK CLOSING from Marg before counting." % _r_dmy(day))
        ts = _gate_stamp(t)
        exps = con.execute("SELECT md5, period_from, period_to, export_stamp FROM purchase_export "
                           "WHERE type IN (%s)" % ",".join("?" * len(_GATE_LINE_TYPES)),
                           _GATE_LINE_TYPES).fetchall()
        prev_day = (dt.date.fromisoformat(day) - dt.timedelta(days=1)).isoformat()
        known_to = max([str(e[2] or "")[:10] for e in exps] or [""])
        if not known_to or known_to < prev_day:
            out["reasons"].append(
                "Purchases (item-wise) are exported only up to %s, but this stock is as on %s. "
                "Export PURCHASE BILL ITEM WISE (1st to today) before counting."
                % (_r_dmy(known_to) if known_to else "nothing", _r_dmy(day)))
        if ts:
            before = [e for e in exps if (e[3] or "") < ts]
            after = [e for e in exps if (e[3] or "") >= ts]
            month0 = day[:8] + "01"
            covered = max([str(e[2] or "")[:10] for e in before
                           if str(e[1] or "")[:10] <= month0] or [""])
            if covered and covered < month0:
                covered = ""
            if not covered:
                out["notes"].append("No item-wise purchase export was taken before this stock export "
                                    "this month, so late-keyed bills cannot be checked.")
            elif after:
                def bills(ms):
                    if not ms:
                        return {}
                    # keyed on (bill number, bill date): the two item-wise layouts do not both carry the
                    # supplier, so a supplier in the key would call the same bill "new" (a false red)
                    q = ("SELECT bill_no, bill_date, MAX(supplier_norm) FROM purchase_line WHERE source_md5 IN (%s) "
                         "GROUP BY bill_no, bill_date" % ",".join("?" * len(ms)))
                    return {(str(x[0] or ""), str(x[1] or "")[:10]): (x[2] or "") for x in con.execute(q, ms)}
                b0 = bills([e[0] for e in before])
                b1 = bills([e[0] for e in after])
                late = sorted((k[1], k[0], sup) for k, sup in b1.items()
                              if k not in b0 and k[1] and month0 <= k[1] <= covered and k[1] <= day)
                if late:
                    out["late_bills"] = [dict(supplier=sup, bill_no=bno, bill_date=d) for d, bno, sup in late]
                    out["notes"].append(
                        "%d purchase bill%s dated on or before %s %s keyed into Marg after this stock export was "
                        "taken (e.g. bill %s%s of %s). If those goods were on the shelf before the export, take a "
                        "fresh STOCK CLOSING; if they arrived later, the export is right."
                        % (len(late), "" if len(late) == 1 else "s", _r_dmy(covered),
                           "was" if len(late) == 1 else "were", late[0][1],
                           (" of " + late[0][2]) if late[0][2] else "", _r_dmy(late[0][0])))
        else:
            out["notes"].append("The stock export's arrival time is unknown, so late-keyed bills cannot be checked.")
    except Exception as e:                                          # noqa: BLE001
        out["notes"].append("The gate could not be read (%s) -- judge the data by eye." % e.__class__.__name__)
        out["verdict"] = "amber"
        return out
    out["verdict"] = "red" if out["reasons"] else ("amber" if out["notes"] else "green")
    return out


def _gate_page(g, checker, override_url):
    """The page a red gate serves instead of the count. Hinglish for the counter; English for the owner."""
    rs = "".join("<li>%s</li>" % _html_esc(x) for x in g["reasons"])
    if checker:
        body = ("<h2 style='color:#b00'>This count should not start yet</h2><p>Stock export as on <b>%s</b>, "
                "reached the server %s.</p><ul>%s</ul><p><a href='%s'>Open the count anyway</a> "
                "(your decision; it is recorded with the count).</p>"
                % (_html_esc(g.get("as_on") or "?"), _html_esc(_r_stamp(g.get("stock_at"))), rs, override_url))
    else:
        body = ("<h2 style='color:#b00'>Abhi stock count shuru mat kijiye</h2><p>Marg ka stock export (as on "
                "<b>%s</b>) purana hai. Pehle Amir se naya STOCK CLOSING export karwaiye, phir yeh page dobara "
                "kholiye.</p><details><summary>Kyon?</summary><ul>%s</ul></details>"
                % (_html_esc(g.get("as_on") or "?"), rs))
    return ("<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' "
            "content='width=device-width,initial-scale=1'><title>Stock count</title></head>"
            "<body style='font-family:system-ui,sans-serif;margin:16px;max-width:640px'>%s</body></html>" % body)


def _html_esc(s):
    return (str(s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))
# ---- end S240 STOCK GATE -------------------------------------------------------------------------


def _s603_stamp_dm(stamp):
    """A Marg export stamp (YYYYMMDD-HHMMSS) as 'dd-mm hh:mm' for the owner's sentence; 'none yet' when absent."""
    s = _sf.stamp_iso(stamp)
    return ("%s-%s %s" % (s[8:10], s[5:7], s[11:16])) if s else "none yet"


def _s603_newest_stamps(sp):
    """(bill-wise, item-wise): the newest purchase export stamp of each family, read as purchase_cover's clause (b) reads them
    (stock_figure.purchase_cover_how: sp_export ok=1 per family)."""
    try:
        b = str((sp.q("SELECT MAX(stamp) AS s FROM sp_export WHERE ok=1 AND family='PURCHASE_BILLWISE'") or [{"s": ""}])[0]["s"] or "")
        i = str((sp.q("SELECT MAX(stamp) AS s FROM sp_export WHERE ok=1 AND family IN ('PURCHASE_ITEMWISE','PURCHASE_BILLITEMWISE')") or [{"s": ""}])[0]["s"] or "")
    except Exception:                                          # noqa: BLE001
        b, i = "", ""
    return b, i


def _s603_purchase_wait(con):
    """S603 (F-769 / F-953): readiness()'s stock-ahead sentence by the one rule -- None when the newest usable capture (the one _r_stock names)
    is covered by a purchase export (stock_figure.purchase_cover_how: the reach, the newest exports after it, or Amir's visit cover), when the
    spine is not ready or when there is no capture (fail-soft, as before).  A read-only Ctx: this read never judges a start capture."""
    try:
        sp = _s524_spine()
        if not _sf.ready(sp):
            return None
        ctx = _sf.Ctx(con, sp, read_only=True)
        c = _sf.capture_at(sp, None, ctx)
        if c is None:
            return None
        how = _sf.purchase_cover_how(con, sp, c, _sf.reach(sp), ctx)
        if how is not None:
            return None
        nb, ni = _s603_newest_stamps(sp)
        return ("No purchase export has been taken since the closing stock of %s was captured (%s); the newest purchase exports reach %s "
                "(bill-wise) and %s (item-wise). Amir's next export settles it — count after it, not before."
                % (_r_dmy(c["as_on"]), _s603_stamp_dm(c["stamp"]), _s603_stamp_dm(nb), _s603_stamp_dm(ni)))
    except Exception:                                          # noqa: BLE001
        return None


def readiness(con):
    """The four data-readiness blocks, and the plain lines that print them.

    Returned by /api/readiness, carried on /api/drift so the page needs one
    round trip, and frozen into the record beside every sealed finding."""
    sale = _r_sale(con)
    pur = _r_purchase(con)
    stk = _r_stock(con)
    ret = _r_returns(con)
    lines = [sale["line"], pur["line"], stk["line"], ret["sentence"]]
    warn = []
    if sale.get("days_behind") is not None and sale["days_behind"] > 1:
        warn.append("The sale report is %d days behind today." % sale["days_behind"])
    # S603 (F-769): the purchase "days behind" sentence is gone (a quiet day is not "behind"); the stock-ahead sentence reads the one rule,
    # stock_figure.purchase_cover_how over the newest usable capture (_s603_purchase_wait; a read-only Ctx -- F-953, a read never judges).
    s603 = _s603_purchase_wait(con)
    if s603:
        warn.append(s603)
    gate = stock_gate(con)                                   # S240 STOCK GATE
    for x in gate.get("reasons") or []:
        warn.append("COUNT GATE: " + x)
    if gate.get("late_bills"):
        for x in gate.get("notes") or []:
            if "keyed into Marg after" in x:
                warn.append("COUNT CHECK: " + x)
    return dict(ok=True, headline="Read first -- know the data.",
                as_of=now_iso(), today=now_iso()[:10],
                sale=sale, purchase=pur, stock=stk, returns=ret,
                lines=lines, warnings=warn, gate=gate)


@bp.route("/api/readiness")
def api_readiness():
    """The header's own endpoint, so the count page can ask for it alone."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    try:
        return jsonify(readiness(_db()))
    except Exception as e:                                    # noqa: BLE001
        return jsonify(ok=False, error="readiness_failed", message=str(e)), 200
# ---- end S226 READINESS -----------------------------------------------------


# ---- S226b STOCK NOW: "where do I see the latest stock in our system" -------
# The owner's question, 06-Sep, on the first live look at the readiness header.
# Until now the only stock a person could open was the COUNTING screen, which
# shows Marg's newest snapshot because that is what a counter needs. There was
# no page that simply said: this is the stock, as this system computes it, as
# on the last day it could compute.

@bp.route("/page/now")
def page_now():
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    try:
        with io.open(PAGE_NOW, "r", encoding="utf-8") as fh:
            t = fh.read()
    except OSError:
        return jsonify(ok=False, error="template_missing",
                       message="stock_now.html is not beside stock_app.py"), 503
    return t, 200, {"Content-Type": "text/html; charset=utf-8",
                    "Cache-Control": "no-store"}


@bp.route("/api/now")
def api_now():
    """The stock as this system holds it, for the newest day it has.

    Ours and Marg's side by side, because a figure with nothing to check it
    against is a figure nobody should act on. Below-zero lines are called what
    they are: not an empty shelf, but a purchase bill that has not been
    entered yet."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    # S577 (3.3 F): the figures of record are stock_figure's. ours = the SHELF figure (None for an item no count has reached), marg = Marg's
    # figure on the newest usable closing capture, gap = ours - marg. The PC's push_expected figure is shown beside them to the DOCTOR role
    # only (pc_old, headed "PC's old estimate (retiring)").
    doctor = _has_role(u, "doctor")
    rec, cap = _s577_record(con)
    if not cap:
        return jsonify(ok=True, as_on=None, rows=[], totals={},
                       readiness=_readiness_safe(con),
                       note="The spine's closing table is not ready yet: no stock figure of record.")
    pc, pc_at = {}, None
    if doctor:
        latest = _feed_latest(con)
        ds = sorted({d for (d, k) in latest if k == "expected"}, key=_proof_day_key)
        if ds:
            pc = (latest.get((ds[-1], "expected")) or {}).get("items", {})
            pc_at = (latest.get((ds[-1], "expected")) or {}).get("received_at")
    rows = []
    for item, r in sorted(rec.items()):
        row = dict(item=item, ours=r["shelf"], marg=r["marg"], gap=r["gap"], named=r["named"], approx=r["approx"],
                   marg_as_on=r["marg_as_on"], capture_at=r["capture_at"], cost_p=_rate_p(con, item), mrp_p=_mrp_p(con, item))
        if doctor:
            row["pc_old"], row["pc_old_head"] = pc.get(item), "PC's old estimate (retiring)"
        rows.append(row)
    both = [r for r in rows if r["gap"] is not None]
    totals = dict(
        items=len(rows), compared=len(both),
        agree=sum(1 for r in both if r["gap"] == 0),
        differ=sum(1 for r in both if r["gap"] != 0),
        below_zero=sum(1 for r in rows
                       if (r["ours"] is not None and r["ours"] < 0)
                       or (r["marg"] is not None and r["marg"] < 0)),
        ours_only=sum(1 for r in rows if r["marg"] is None),
        marg_only=sum(1 for r in rows if r["ours"] is None),
        no_count=sum(1 for r in rows if r["named"] == "no_count"))
    rows.sort(key=lambda r: (r["gap"] is None, -abs(r["gap"] or 0), r["item"]))
    return jsonify(ok=True, as_on=_s524_dmy(cap["as_on"]), rows=rows, totals=totals,
                   ours_at=now_iso(), marg_at=cap["stamp_iso"], capture=dict(as_on=cap["as_on"], end_day=cap["end_day"], stamp_iso=cap["stamp_iso"], md5=cap["md5"][:8]),
                   pc_old_at=pc_at, pc_old_head=("PC's old estimate (retiring)" if doctor else None),
                   columns=["Item", "Ours (the shelf figure)", "Marg (the newest usable closing, carried forward)", "Gap"] + (["PC's old estimate (retiring)"] if doctor else []),
                   readiness=_readiness_safe(con))


def _s577_record(con):
    """({item: dict(marg, shelf, gap, named, approx, marg_as_on, capture_at)}, the capture) -- the figures of record for the stock-now and
    drift pages (stock_figure.figures over the newest usable capture's printed names plus the count's), one context. ({}, None) while the
    spine's closing table is not ready."""
    sp = _s524_spine()
    if not _sf.ready(sp):
        return {}, None
    ctx = _sf.Ctx(con, sp)
    cap = _sf.capture_at(sp, None, ctx)
    if cap is None:
        return {}, None
    names = sorted({str(r["name"]) for r in sp.q("SELECT DISTINCT name FROM sp_close_name WHERE md5=?", cap["md5"]) if r["name"]} | set(_sf.count_family(con, ctx)))
    out = {}
    for n in names:
        F = _sf.figures(con, sp, [n], None, ctx)[n]
        M, S = F["marg"], F["shelf"]
        m = (int(round(M["figure"])) if M else None)
        s = (int(S["shelf"]) if (S and S.get("shelf") is not None) else None)
        out[n] = dict(marg=m, shelf=s, gap=((s - m) if (s is not None and m is not None) else None), named=S.get("named") if S else None,
                      approx=bool((S or {}).get("approx") or (M or {}).get("approx")), marg_as_on=(M["closing"]["as_on"] if M else None),
                      capture_at=(M["closing"]["stamp_iso"] if M else None))
    return out, cap


def _readiness_safe(con):
    try:
        return readiness(con)
    except Exception:
        return None
# ---- end S226b STOCK NOW -----------------------------------------------------


def _record_count(b, u):
    """The one place a count becomes a row, a set of differences and a
    sealed finding. Extracted at S226 so the spreadsheet import and the
    counting page cannot drift apart: two ways in, one way through.
    """
    # `items` was a local of api_count, defined above the block that moved in
    # here. The extraction left it behind and only the COMMIT path touched it,
    # so the preview worked perfectly and recording threw. Caught by driving it.
    items = b.get("items") or []
    if not items:
        return dict(ok=False, error="bad_request", message="No counted items.")
    con = _db()
    ensure_schema(con)
    # v2 (S213): the client SAYS what Marg expected; this server KNOWS. The
    # snapshot here is the authority -- a stale page, or a doctored one,
    # cannot move a difference by lying about the expected figure. The
    # client's claim is still compared and the mismatches reported back.
    snap = _snapshot_qty_map(con, b["marg_as_on"].strip())
    _s454_shelf = _s454_shelf_map(con, [(it.get("item") or "").strip() for it in items])   # S454 P3 (9.2): BEFORE this count becomes the base
    marg_claim_mismatch = []
    cur = con.execute(
        "INSERT INTO stock_count (unit,marg_as_on,bill_no,bill_date,started_at,"
        "submitted_at,submitted_by,items_total,items_counted,status) "
        "VALUES (?,?,?,?,?,?,?,?,?,'submitted')",
        (_unit, b["marg_as_on"].strip(), b["bill_no"].strip().upper(),
         b["bill_date"].strip(), b.get("started_at") or now_iso(), now_iso(),
         u.get("user") or "", int(b.get("items_total") or len(items)), len(items)))
    cid = cur.lastrowid

    raised = 0
    for it in items:
        name = (it.get("item") or "").strip()
        if not name:
            continue
        claim = int(it.get("marg_qty") or 0)
        marg = snap.get(name, claim)          # the server's figure wins
        if name in snap and claim != marg:
            marg_claim_mismatch.append(name)
        got = int(it.get("counted_qty") or 0)
        ps = int(it.get("pack_size") or 1)
        bat = it.get("batches")
        con.execute(
            "INSERT OR REPLACE INTO stock_count_item (count_id,item,packing,pack_size,"
            "marg_qty,counted_qty,strips,loose,counted_by,entered_by,at,batches) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (cid, name, it.get("packing"), ps, marg, got, it.get("strips"),
             it.get("loose"), it.get("counted_by"), it.get("entered_by"),
             it.get("at") or now_iso(),
             json.dumps(bat, ensure_ascii=False) if bat else None))
        _s454_store_shelf(con, cid, name, _s454_shelf)        # S454 P3: the shelf figure beside Marg's on the row
        if got != marg:
            d = got - marg
            con.execute(
                "INSERT INTO stock_diff (count_id,item,found_on,marg_qty,counted_qty,"
                "diff,pack_size,value_p,cause,status,counted_by) "
                "VALUES (?,?,?,?,?,?,?,?,'UNEXPLAINED','open',?)",
                (cid, name, b["marg_as_on"].strip(), marg, got, d, ps,
                 _value_p(con, name, d), it.get("counted_by")))
            raised += 1
    # S221 FINDING -- seal it here, in the same transaction that raised the
    # differences. A finding that is sealed later is a finding that could have
    # been edited in between.
    finding_no = _f_seal(con, cid, b["marg_as_on"].strip())
    con.commit()
    return dict(ok=True, count_id=cid, items=len(items), differences=raised,
                   finding_no=finding_no,
                   marg_claim_mismatches=marg_claim_mismatch,
                   snapshot_used=(len(snap) > 0))


# ---- S226 PAD IMPORT: the counted sheet becomes the count --------------------
# The owner, 06-Sep-2026, after a morning in which the counters moved to a
# spreadsheet: "entering then will be a breeze and not more than a few minutes
# job."
#
# Transcribing 373 items into a screen, one card at a time, is not a few
# minutes however fast the screen is. So the sheet they filled IS the entry.
#
# THE RULE THIS IS BUILT TO: a counted figure is never silently dropped. Every
# row the server cannot place -- a name it does not know, a negative, half a
# tablet -- is KEPT against the count and handed back on the result sheet, with
# its row number, for a person to fix. A count that quietly loses eleven lines
# is worse than one that asks again.
#
# S226 ON-PAGE (the owner, the same afternoon): the flow lives on the
# stock-check page. Details first -> the pad comes down PREFILLED -> the filled
# pad is uploaded in ONE step (/api/pad/upload reads, records and answers) ->
# the result sheet is offered -> the loop goes on until nothing is left. The
# bytes of every sheet are remembered with the count they made, so the same
# file twice is the same count, never a second one.

def _pad_raw(fs):
    """(raw bytes, md5, size) of the upload, before anything is read from it.
    Raises ValueError with a sentence a person can act on.

    S227: split out of _pad_read so the BYTES are in hand whatever the reader
    makes of them -- an unreadable upload is kept too, because 'the file I sent
    was fine' is exactly the dispute the archive exists to settle."""
    import hashlib                                            # noqa: PLC0415
    raw = fs.read()
    if not raw:
        raise ValueError("that file is empty.")
    if len(raw) > 8 * 1024 * 1024:
        raise ValueError("that file is larger than 8 MB -- it is not the count pad.")
    return raw, hashlib.md5(raw).hexdigest(), len(raw)


def _pad_parse(raw):
    """The bytes -> the reader's dict. Raises ValueError when the reader is missing."""
    try:
        import padreader                                      # noqa: PLC0415
    except ImportError:
        raise ValueError("the pad reader is not installed beside stock_app.py "
                         "(padreader.py). Nothing was read.")
    return padreader.read_pad(io.BytesIO(raw))


def _pad_read(fs):
    """(parsed, md5, bytes). Kept for the preview/commit pair; the upload
    route takes the two halves so it can keep the bytes first."""
    raw, md5, n = _pad_raw(fs)
    return _pad_parse(raw), md5, n


def _pad_norm(s):
    """The one match key, kept identical to packmap.norm (S206) and
    marg_purchase_rows.norm (S224): case, inner spacing and TRAILING DOTS --
    never content. The trailing dot matters: Marg held LACTOVAX SYP 200ML and
    LACTOVAX SYP 200ML. as two item masters for one product, and that dot cost
    the owner a morning on 06-Sep."""
    import re as _re                                          # noqa: PLC0415
    t = _re.sub(r"\s+", " ", (s or "").upper()).strip()
    return _re.sub(r"[.\s]+$", "", t)


def _pad_match(con, parsed):
    """Line the sheet up against the shop's own newest stock list."""
    as_on, snap_rows = _newest_snapshot(con)
    snap, packs = {}, {}
    for r in snap_rows:
        g = (lambda k, i: r[i] if not hasattr(r, "keys") else r[k])
        snap[g("item", 0)] = int(g("qty", 1) or 0)
        packs[g("item", 0)] = int(g("pack_size", 3) or 1)
    key = {}
    for nm in snap:
        key[_pad_norm(nm)] = nm

    matched, unmatched, blank, counted_names = [], [], [], set()
    for row in parsed["rows"]:
        real = key.get(_pad_norm(row["item"]))
        wrote = (row.get("strips") is not None or row.get("loose") is not None
                 or row["counted"] is not None)
        if real is None:
            if wrote:
                unmatched.append(dict(row=row["row"], item=row["item"],
                                      counted=row["counted"] if row["counted"] is not None
                                      else "%s strips %s loose" % (row.get("strips") or 0,
                                                                   row.get("loose") or 0)))
            continue
        # The result workbook's fill-in tabs carry no PACK SIZE column (the
        # owner's approved layout), so the reader hands strips and loose on and
        # the total is settled HERE from the shop's own pack size.
        if row["counted"] is None and (row.get("strips") is not None or row.get("loose") is not None):
            row["counted"] = (row.get("strips") or 0) * packs.get(real, 1) + (row.get("loose") or 0)
        if row["counted"] is None:
            # S227: a DIFFERENCES-tab row with no recount is NOT an uncounted
            # item -- it was counted already; the tab asks only for a recount
            # or a reason. A blank there means "no change".
            if row.get("kind") != "diff":
                blank.append(dict(row=row["row"], item=real, marg=snap[real]))
            continue
        counted_names.add(real)
        matched.append(dict(row=row["row"], item=real, marg=snap[real], ref=row.get("ref"),
                            counted=row["counted"], diff=row["counted"] - snap[real],
                            strips=row["strips"], loose=row["loose"],
                            pack_size=packs.get(real, 1), how=row["how"],
                            remarks=row["remarks"],
                            value_p=_value_p(con, real, row["counted"] - snap[real]),
                            mrp_p=_mrp_p(con, real)))
    missing = [dict(item=nm, marg=snap[nm]) for nm in sorted(snap)
               if nm not in counted_names
               and not any(b["item"] == nm for b in blank)]
    return as_on, snap, matched, unmatched, blank, missing


def _pad_summary(con, parsed, md5, nbytes):
    as_on, snap, matched, unmatched, blank, missing = _pad_match(con, parsed)
    problems = [dict(row=pr[0], item=pr[1], why=pr[2], sheet=(pr[3] if len(pr) > 3 else ""))
                for pr in parsed["problems"]]
    differ = [m for m in matched if m["diff"] != 0]
    differ.sort(key=lambda m: (-abs(m["value_p"] or 0), -abs(m["diff"])))
    # THE OWNER'S RULE, 06-Sep: "accept the staff-filled excel and not reject
    # it -- rather give a follow-up excel then and there." So nothing here
    # blocks. What can be used is recorded; what cannot -- a name the shop does
    # not know, a negative, half a tablet -- goes into a follow-up sheet handed
    # straight back, together with every item nobody reached. The only thing
    # that stops a recording is a sheet with NOTHING usable in it.
    to_fix = len(problems) + len(unmatched)
    blocked = not matched
    return dict(
        ok=True, as_on=as_on, md5=md5, bytes=nbytes,
        part_of=parsed.get("part_of"),
        rows_in_sheet=len(parsed["rows"]),
        items_in_shop=len(snap),
        counted=len(matched), agreed=len(matched) - len(differ), differed=len(differ),
        not_counted=len(blank) + len(missing),
        differences=differ[:400],
        not_counted_list=([b["item"] for b in blank] + [m["item"] for m in missing])[:400],
        unmatched=unmatched, problems=problems, to_fix=to_fix,
        short_p=sum(-(m["value_p"] or 0) for m in differ if (m["value_p"] or 0) < 0),
        over_p=sum((m["value_p"] or 0) for m in differ if (m["value_p"] or 0) > 0),
        unpriced=sum(1 for m in differ if m["value_p"] is None),
        blocked=blocked,
        blocked_why=("Not one figure in this sheet could be used, so there is "
                     "nothing to record." if blocked else None),
        followup_why=(("%d row(s) could not be used as written and %d item(s) were "
                       "not counted. They will be on a follow-up sheet, handed back "
                       "the moment this is recorded." % (to_fix, len(blank) + len(missing)))
                      if (to_fix or blank or missing) else None))



PAD_SCHEMA = """
CREATE TABLE IF NOT EXISTS stock_count_pad_issue (
  id        INTEGER PRIMARY KEY,
  count_id  INTEGER NOT NULL REFERENCES stock_count(id),
  sheet_row INTEGER,
  written   TEXT NOT NULL,
  figure    INTEGER,
  why       TEXT NOT NULL,
  resolved_by INTEGER
);
CREATE TABLE IF NOT EXISTS stock_count_part (
  count_id    INTEGER PRIMARY KEY REFERENCES stock_count(id),
  part_of     INTEGER NOT NULL REFERENCES stock_count(id),
  recorded_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS stock_count_pad_file (
  md5         TEXT PRIMARY KEY,
  count_id    INTEGER NOT NULL REFERENCES stock_count(id),
  filename    TEXT,
  bytes       INTEGER,
  uploaded_at TEXT NOT NULL,
  uploaded_by TEXT
);
CREATE TABLE IF NOT EXISTS stock_count_close (
  count_id  INTEGER PRIMARY KEY REFERENCES stock_count(id),
  closed_at TEXT NOT NULL,
  closed_by TEXT,
  how       TEXT NOT NULL,          -- 'complete' (server verified nothing left) | 'incomplete' (the checker closed it as it stood)
  left_not_counted INTEGER,
  left_to_fix      INTEGER
);
CREATE INDEX IF NOT EXISTS idx_pad_issue_count ON stock_count_pad_issue(count_id);
CREATE TABLE IF NOT EXISTS stock_count_pad_archive (
  md5         TEXT PRIMARY KEY,          -- the file's fingerprint; also its name in pad_uploads/
  path        TEXT NOT NULL,             -- where the bytes are kept, relative to the archive folder
  filename    TEXT,                      -- as the phone named it
  bytes       INTEGER NOT NULL,
  first_seen  TEXT NOT NULL,
  seen_by     TEXT,
  last_seen   TEXT NOT NULL,
  times       INTEGER NOT NULL DEFAULT 1,
  outcome     TEXT NOT NULL,             -- recorded | repeat | held-need_details | refused-<why>
  count_id    INTEGER,                   -- the count it made, once it made one
  verified    INTEGER NOT NULL DEFAULT 0 -- 1 = read back from disk, md5 matched
);
CREATE TABLE IF NOT EXISTS stock_mrp_manual (
  item    TEXT PRIMARY KEY,               -- S227 LANES: a typed or imported MRP, per unit, paise
  mrp_p   INTEGER NOT NULL,
  source  TEXT,
  set_by  TEXT,
  set_at  TEXT
);
CREATE TABLE IF NOT EXISTS stock_diff_lane (
  id        INTEGER PRIMARY KEY,          -- S227 LANES: the owner's word on a line, append-only
  count_id  INTEGER NOT NULL,             -- the ROOT count
  item      TEXT NOT NULL,
  action    TEXT NOT NULL,                -- WRITE_OFF | RECOVER | EXPLAINED | RECOUNT | PARKED | VERIFY_BILL | MARG_FIX | OPEN
  note      TEXT,
  by_user   TEXT,
  at        TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_diff_lane ON stock_diff_lane(count_id, item);
CREATE TABLE IF NOT EXISTS stock_marg_answer (
  id        INTEGER PRIMARY KEY,
  count_id  INTEGER NOT NULL,
  item      TEXT,
  note      TEXT,
  file      TEXT NOT NULL,           -- name inside pad_uploads/marg_answers/
  orig      TEXT NOT NULL,           -- the file's own name
  md5       TEXT NOT NULL,
  bytes     INTEGER NOT NULL,
  by_user   TEXT,
  at        TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS stock_tranche (
  id        INTEGER PRIMARY KEY,
  count_id  INTEGER NOT NULL,
  no        INTEGER NOT NULL,           -- list 1, 2, 3 ... per count and kind
  kind      TEXT NOT NULL,              -- 'med' | 'ortho'
  items     TEXT NOT NULL,              -- JSON list of item names
  issued_by TEXT,
  issued_at TEXT NOT NULL,
  returned_at TEXT,
  returned_by TEXT
);
"""


def _pad_ensure(con):
    con.executescript(PAD_SCHEMA)
    _section_ensure(con)


# --- S314_SECTION_SCOPE begin (rungs 2 and 3) ----------------------------
def _section_ensure(con):
    """Rung 2: stock_count.section, added HERE and not in stock_schema.sql --
    that file is executed as CREATE TABLE IF NOT EXISTS on every boot, so
    editing it would change nothing on a database that already exists.
    Additive, guarded, and a round that predates it stays NULL, which means
    exactly what it has always meant: the whole shop."""
    try:
        cols = set(r[1] for r in con.execute("PRAGMA table_info(stock_count)"))
        if "section" not in cols:
            con.execute("ALTER TABLE stock_count ADD COLUMN section TEXT")
    except Exception:                                          # pragma: no cover
        pass


def _round_section(con, fam, declared=None):
    """The section this round covers, or "" for the whole shop.

    A DECLARED section (stock_count.section) wins outright.  Otherwise it is
    OBSERVED: if every item counted across the family sits in one section of
    the map, the round covers that section.  One item outside it -- or one item
    the map does not know -- and the round is a whole-shop round again, which is
    the truth rather than a convenience.  Returns (section, declared?)."""
    if declared:
        return str(declared), True
    if not SECTION_MAP_OK:
        return "", False
    try:
        q = ",".join("?" * len(fam))
        rows = [r[0] for r in con.execute(
            "SELECT DISTINCT item FROM stock_count_item WHERE count_id IN (%s)" % q, tuple(fam))]
        if not rows:
            return "", False
        secs = set()
        for it in rows:
            r = con.execute("SELECT section FROM stock_item_section WHERE item_key=?",
                            (_sm.norm_key(it),)).fetchone()
            if not r:
                return "", False                               # an item the map does not know
            secs.add(str(r[0]))
            if len(secs) > 1:
                return "", False
        one = secs.pop() if secs else ""
        # a round that covers every section's worth of one section only is a
        # section round; a round that happens to hold one item is not evidence
        # of anything, so it stays the whole shop until there are at least two.
        return (one, False) if len(rows) >= 2 else ("", False)
    except Exception:                                          # pragma: no cover
        return "", False


def _section_items(con, section, packs):
    """The items of `packs` that belong to `section`. packs is the snapshot, so
    the scope is always a subset of what Marg actually lists today."""
    if not section or not SECTION_MAP_OK:
        return set(packs)
    try:
        want = set()
        for it in packs:
            r = con.execute("SELECT section FROM stock_item_section WHERE item_key=?",
                            (_sm.norm_key(it),)).fetchone()
            if r and str(r[0]) == section:
                want.add(it)
        return want or set(packs)
    except Exception:                                          # pragma: no cover
        return set(packs)


def _newest_root(con):
    """The count the pages open when none is named.

    It PREFERS AN OPEN WHOLE-SHOP ROUND. Before S314 this was the newest root,
    full stop -- so the first sectioned round would have taken the hub, the
    desk, Amir's board, the report and the loss board away from the 06-Sep
    count, which is still open with real work on it.

    The preference reads the EFFECTIVE scope, not just the column: a round that
    covers one section because that is all that was counted must not capture the
    pages either, and the column may well be NULL on it.

    It deliberately does NOT skip a round that has been closed. "Closed" here
    means the COUNTING is finished, not the check: the 06-Sep round was closed
    complete on the day it was counted and is still the round every screen has
    been working through ever since. Preferring an unclosed round would have
    handed the pages to the first sectioned count on the day it was uploaded.

    So: the newest WHOLE-SHOP root, and only if every root is sectioned does the
    newest one win. A sectioned round is opened by ?count=N until there is a
    chooser; a new whole-shop count takes the pages by being the newest of its
    kind, which is what should happen."""
    _section_ensure(con)
    roots = [int(r[0]) for r in con.execute(
        "SELECT id FROM stock_count WHERE unit=? AND id NOT IN "
        "(SELECT count_id FROM stock_count_part) ORDER BY id DESC LIMIT 12", (_unit,))]
    if not roots:
        return 0
    for rid in roots:
        try:
            fam = [rid] + [x[0] for x in con.execute(
                "SELECT count_id FROM stock_count_part WHERE part_of=?", (rid,))]
            dec = con.execute("SELECT section FROM stock_count WHERE id=?", (rid,)).fetchone()
            sec, _d = _round_section(con, fam, (dec[0] if dec else None) or None)
            if not sec:
                return rid                                     # a whole-shop round
        except Exception:                                      # pragma: no cover
            continue
    return roots[0]                                            # every round is sectioned
# --- S314_SECTION_SCOPE end ----------------------------------------------


def _xlsx_response(data, filename):
    from flask import Response                                # noqa: PLC0415
    return Response(data, status=200, headers={
        "Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "Content-Disposition": 'attachment; filename="%s"' % filename,
        "Cache-Control": "no-store"})


def _pad_iso_date(s):
    try:
        import padreader                                      # noqa: PLC0415
        return padreader.iso_date(s)
    except Exception:                                         # noqa: BLE001
        return (s or "").strip()


@bp.route("/pad.xlsx")
def pad_fresh():
    """A blank pad for the shop as it stands today. NO figure from Marg in it.

    S226 ON-PAGE: the four details come as query parameters from the
    stock-check page (cby, eby, bill, bdate) and are WRITTEN INTO the pad's
    top lines, so the sheet that comes back carries its own anchor and the
    person uploading it types nothing."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    try:
        import padwriter                                      # noqa: PLC0415
    except ImportError:
        return jsonify(ok=False, error="missing",
                       message="padwriter.py is not beside stock_app.py"), 503
    con = _db()
    ensure_schema(con)
    as_on, rows = _newest_snapshot(con)
    if not rows:
        return jsonify(ok=False, error="no_snapshot",
                       message="No stock list on this server yet."), 503
    items = []
    for r in rows:
        g = (lambda k, i: r[i] if not hasattr(r, "keys") else r[k])
        items.append((g("item", 0), g("packing", 2) or "", int(g("pack_size", 3) or 1)))
    items.sort(key=lambda t: t[0].upper())
    a = request.args
    meta = dict(counted_by=(a.get("cby") or "").strip()[:60],
                entered_by=(a.get("eby") or "").strip()[:60],
                bill_no=(a.get("bill") or "").strip().upper()[:30],
                bill_date=_pad_iso_date(a.get("bdate") or ""))
    today = dt.date.today().strftime("%d-%m-%Y")
    return _xlsx_response(padwriter.fresh_pad(items, as_on, today, meta=meta),
                          "STOCK_COUNT_%s_SHEET_1.xlsx" % today)


def _pad_family(con, cid):
    """(root_id, family ids, R) -- everything the result workbook needs, read
    for the count AND every part recorded against it. One reader, used by the
    workbook, by the upload's reply and by the recent-counts list, so the three
    can never disagree about what is left to do."""
    _pad_ensure(con)
    _f_ensure(con)
    c = con.execute("SELECT marg_as_on, bill_no, bill_date, submitted_at, submitted_by, "
                    "items_total FROM stock_count WHERE id=?", (cid,)).fetchone()
    if not c:
        return None, [], None
    root = con.execute("SELECT part_of FROM stock_count_part WHERE count_id=?", (cid,)).fetchone()
    root_id = int(root[0]) if root else cid
    if root_id != cid:
        c = con.execute("SELECT marg_as_on, bill_no, bill_date, submitted_at, submitted_by, "
                        "items_total FROM stock_count WHERE id=?", (root_id,)).fetchone() or c
    fam = [root_id] + [r[0] for r in con.execute(
        "SELECT count_id FROM stock_count_part WHERE part_of=? ORDER BY count_id", (root_id,))]
    q = ",".join("?" * len(fam))
    as_on = c[0]
    packs, packing = {}, {}
    for r in con.execute("SELECT item, packing, pack_size FROM stock_snapshot WHERE as_on=?", (as_on,)):
        packs[r[0]] = int(r[2] or 1); packing[r[0]] = r[1] or ""

    items = {}
    for r in con.execute("SELECT item, marg_qty, counted_qty FROM stock_count_item "
                         "WHERE count_id IN (%s) ORDER BY count_id" % q, tuple(fam)):
        items[r[0]] = (int(r[1] or 0), int(r[2] or 0))      # the latest part wins
    diffs, matched = [], []
    for item, (m, cnt) in items.items():
        if cnt != m:
            # S227: (item, packing, pack, marg, counted, value at COST, value at MRP)
            pv, psrc = _price_value_p(con, item, cnt - m)
            diffs.append((item, packing.get(item, ""), packs.get(item, 1), m, cnt,
                          _value_p(con, item, cnt - m), pv, psrc))
        else:
            matched.append((item, packing.get(item, ""), packs.get(item, 1), m))
    matched.sort(key=lambda t: t[0].upper())
    mm = _pad_mismatch_totals(diffs)
    explained = 0
    try:
        ids = [r[0] for r in con.execute("SELECT id FROM stock_diff WHERE count_id IN (%s)" % q, tuple(fam))]
        if ids:
            explained = con.execute(
                "SELECT COUNT(DISTINCT diff_id) FROM stock_diff_answer WHERE diff_id IN (%s)"
                % ",".join("?" * len(ids)), tuple(ids)).fetchone()[0]
    except Exception:
        explained = 0
    fixes = [(r[0], r[1], r[2], r[3]) for r in con.execute(
        "SELECT sheet_row, written, figure, why FROM stock_count_pad_issue "
        "WHERE count_id IN (%s) AND resolved_by IS NULL ORDER BY count_id, sheet_row"
        % q, tuple(fam))]
    # a fix that has since been resolved (its corrected name was counted in a later
    # part) must not be asked for again
    fixes = [f for f in fixes if _pad_norm(f[1]) not in {_pad_norm(k) for k in items}]
    # S314: what this round is RESPONSIBLE for. `packs` stays the whole snapshot
    # so that a pack size or a packing text is never lost for an item counted
    # outside the scope; only the SCOPE decides what is owed.
    _sec_declared = None
    try:
        _sd = con.execute("SELECT section FROM stock_count WHERE id=?", (root_id,)).fetchone()
        _sec_declared = (_sd[0] if _sd else None) or None
    except Exception:
        _sec_declared = None
    section, section_declared = _round_section(con, fam, _sec_declared)
    scope = _section_items(con, section, packs)
    uncounted = [(it, packing[it], packs[it]) for it in sorted(scope, key=str.upper) if it not in items]
    who_c, who_e = [], []
    for r in con.execute("SELECT DISTINCT counted_by, entered_by FROM stock_count_item "
                         "WHERE count_id IN (%s)" % q, tuple(fam)):
        if r[0] and r[0] not in who_c: who_c.append(r[0])
        if r[1] and r[1] not in who_e: who_e.append(r[1])
    f = con.execute("SELECT finding_no FROM stock_finding WHERE count_id=?", (root_id,)).fetchone()
    cl = con.execute("SELECT closed_at, closed_by, how, left_not_counted, left_to_fix "
                     "FROM stock_count_close WHERE count_id=?", (root_id,)).fetchone()
    lines = ["", "", "", ""]; as_on_note = ""
    try:
        rr = con.execute("SELECT payload FROM stock_check_readiness WHERE count_id=?", (root_id,)).fetchone()
        if rr:
            pay = json.loads(rr[0]); lines = (pay.get("lines") or lines)[:4]
            mg = (pay.get("stock") or {}).get("marg") or {}
            if mg.get("processed_at"):
                as_on_note = "processed here " + _r_stamp(mg["processed_at"])
    except Exception:
        pass
    R = dict(count_id=cid, part_of=(root_id if root_id != cid else None),
             finding_no=(f[0] if f else ""),
             when=_r_stamp(c[3]) + " IST", when_iso=c[3],
             counted_by=", ".join(who_c) or "",
             entered_by=", ".join(who_e) or "", recorded_by=c[4] or "",
             as_on=as_on, as_on_note=as_on_note,
             bill="%s dated %s" % (c[1], c[2]), bill_no=c[1], bill_date=c[2],
             readiness_lines=lines,
             items_in_shop=len(scope), items_in_whole_shop=len(packs),
             section=section, section_declared=section_declared,
             scope_text=("the whole shop -- %d items" % len(packs)) if not section
                        else ("%s only -- %d of the shop's %d items%s"
                              % (section, len(scope), len(packs),
                                 "" if section_declared else " (read from what was counted)")),
             counted=len(items), agreed=len(matched),
             differed=len(diffs), sent_back=len(fixes), not_counted=len(uncounted),
             explained=explained, differences=diffs, not_counted_rows=uncounted,
             fixes=fixes, matched=matched, mismatch=mm,
             closed=(dict(at=cl[0], at_text=_r_stamp(cl[0]) + " IST", by=cl[1] or "", how=cl[2],
                          left_not_counted=cl[3] or 0, left_to_fix=cl[4] or 0) if cl else None),
             day=_r_dmy((c[3] or "")[:10]))
    return root_id, fam, R


def _pad_mismatch_totals(diffs):
    """THE VALUE OF THE STOCK MISMATCH, at MRP first (the owner's basis, D-a)
    and at cost beside it -- with the count of lines that could not be priced,
    because a total is only honest next to what it could not reach.
    diffs: (item, packing, pack, marg, counted, cost_p, mrp_p) tuples."""
    t = dict(lines=len(diffs), short_lines=0, over_lines=0, mrp_provisional=0,
             mrp_short_p=0, mrp_over_p=0, mrp_priced=0, mrp_unpriced=0,
             cost_short_p=0, cost_over_p=0, cost_priced=0, cost_unpriced=0,
             unpriced_both=0, unpriced_both_units=0)
    for d in diffs:
        units = d[4] - d[3]
        if units < 0:
            t["short_lines"] += 1
        else:
            t["over_lines"] += 1
        cost, mrp = d[5], (d[6] if len(d) > 6 else None)
        if mrp is None:
            t["mrp_unpriced"] += 1
        else:
            t["mrp_priced"] += 1
            if len(d) > 7 and d[7] == "provisional":
                t["mrp_provisional"] += 1
            if mrp < 0:
                t["mrp_short_p"] += -int(mrp)
            else:
                t["mrp_over_p"] += int(mrp)
        if cost is None:
            t["cost_unpriced"] += 1
        else:
            t["cost_priced"] += 1
            if cost < 0:
                t["cost_short_p"] += -int(cost)
            else:
                t["cost_over_p"] += int(cost)
        if cost is None and mrp is None:
            t["unpriced_both"] += 1
            t["unpriced_both_units"] += abs(units)
    t["mrp_net_p"] = t["mrp_over_p"] - t["mrp_short_p"]
    t["cost_net_p"] = t["cost_over_p"] - t["cost_short_p"]
    return t


def _pad_sheet_name(R, root_id, nparts):
    """Staff-friendly names, the owner's word. The first pad is SHEET 1; each
    remaining-work sheet is the next number; a finished count is the FINAL
    RESULT. The date is the day the count was started."""
    day = R.get("day") or ""
    if R.get("closed"):
        return "STOCK_COUNT_%s_FINAL_RESULT.xlsx" % day
    if R["sent_back"] + R["not_counted"] > 0:
        return "STOCK_COUNT_%s_SHEET_%d_REMAINING.xlsx" % (day, nparts + 1)
    return "STOCK_COUNT_%s_RESULT_TO_CLOSE.xlsx" % day


def _pad_brief(con, cid, root_id, fam, R):
    """The numbers the page shows after an upload and in the recent list."""
    remaining = R["sent_back"] + R["not_counted"]
    return dict(count_id=cid, root_id=root_id, parts=len(fam) - 1, closed=R.get("closed"),
                sheet_name=_pad_sheet_name(R, root_id, len(fam)),
                finding_no=R["finding_no"], when=R["when"], when_iso=R.get("when_iso"),
                bill_no=R["bill_no"], bill_date=R["bill_date"],
                counted_by=R["counted_by"], entered_by=R["entered_by"],
                items_in_shop=R["items_in_shop"], counted=R["counted"],
                agreed=R["agreed"], differed=R["differed"],
                sent_back=R["sent_back"], not_counted=R["not_counted"],
                remaining=remaining, complete=(remaining == 0),
                followup="/finance/stock/api/pad/followup/%d.xlsx" % root_id,
                sheets=_pad_sheets(con, root_id, fam),
                mismatch=R.get("mismatch"),
                explained=R.get("explained", 0),
                diffs_pdf=("/finance/stock/api/pad/diffs/%d.pdf" % root_id) if R["differed"] else None,
                mismatch_json="/finance/stock/api/pad/mismatch/%d" % root_id,
                report="/finance/stock/page/report?count=%d" % root_id,
                desk="/finance/stock/page/desk?count=%d" % root_id,
                amir="/finance/stock/page/amir?count=%d" % root_id)


@bp.route("/api/pad/followup/<int:cid>.xlsx")
def pad_followup(cid):
    """THE RESULT WORKBOOK, to the owner's approved layout (06-Sep-2026):
    SUMMARY · DIFFERENCES · NOT COUNTED (fill in) · SENT BACK TO FIX (fill in)
    · MATCHED. Handed back the moment a count is recorded, and available again
    later from the same address. Reads the whole family -- the count and every
    part recorded against it -- so a second or third round shows the true
    state, not the first one's."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    try:
        import padwriter                                      # noqa: PLC0415
    except ImportError:
        return jsonify(ok=False, error="missing",
                       message="padwriter.py is not beside stock_app.py"), 503
    con = _db()
    ensure_schema(con)
    root_id, fam, R = _pad_family(con, cid)
    if R is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    return _xlsx_response(padwriter.result_workbook(R), _pad_sheet_name(R, root_id, len(fam)))


@bp.route("/page/pad")
def page_pad():
    """S226 ON-PAGE: the Excel flow lives on the stock-check page now. The
    old address still works -- it simply goes there."""
    from flask import redirect, url_for                       # noqa: PLC0415
    return redirect(url_for("stock.page_count"), code=302)


@bp.route("/api/pad/recent")
def api_pad_recent():
    """The last counts, newest first, each with its result sheet a click away
    -- so a result sheet is never lost with a closed tab."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    try:
        roots = [r[0] for r in con.execute(
            "SELECT id FROM stock_count WHERE unit=? AND id NOT IN "
            "(SELECT count_id FROM stock_count_part) ORDER BY id DESC LIMIT 8", (_unit,))]
        out = []
        for rid in roots:
            root_id, fam, R = _pad_family(con, rid)
            if R:
                out.append(_pad_brief(con, rid, root_id, fam, R))
        return jsonify(ok=True, counts=out)
    except Exception as e:                                    # noqa: BLE001
        return jsonify(ok=False, error="server", counts=[],
                       message="the recent counts could not be read (%s)." % e.__class__.__name__), 200


def _pad_meta_from(parsed, form):
    """The four details. The sheet's own top lines first -- they were written
    when the pad came down, pinned to the bill of that moment, and a person
    may have corrected them -- then the page's boxes for whatever the sheet
    does not carry."""
    m = parsed.get("meta") or {}
    out = {}
    for k, fk in (("counted_by", "counted_by"), ("entered_by", "entered_by"),
                  ("bill_no", "bill_no"), ("bill_date", "bill_date")):
        v = (m.get(k) or "").strip() or (form.get(fk) or "").strip()
        out[k] = v[:60]
    out["bill_no"] = out["bill_no"].upper()
    out["bill_date"] = _pad_iso_date(out["bill_date"]) or out["bill_date"]
    return out


# S227 DIFF SHEET: the reason numbers on the hand-fill sheet, in STAFF_REASONS order
REASON_NUMBERS = ("count_error", "not_billed", "breakage", "expiry", "sample", "return", "dont_know")
REASON_ENGLISH = {"count_error": "count error", "not_billed": "not billed", "breakage": "breakage",
                  "expiry": "expiry", "sample": "sample / given to doctor", "return": "return",
                  "dont_know": "don't know"}


def _pad_reason_key(v):
    """'3', 3.0, 'breakage', the Hindi label or the English one -> the key; None when nothing."""
    if v is None:
        return None
    s = str(v).strip()
    if not s:
        return None
    try:
        n = int(float(s))
        return REASON_NUMBERS[n - 1] if 1 <= n <= len(REASON_NUMBERS) else None
    except ValueError:
        pass
    up = s.upper()
    for k in REASON_NUMBERS:
        if up == k.upper() or up == REASON_ENGLISH[k].upper() or s == STAFF_REASONS.get(k):
            return k
    m = _re221.match(r"^\s*(\d)\b", s)
    if m and 1 <= int(m.group(1)) <= len(REASON_NUMBERS):
        return REASON_NUMBERS[int(m.group(1)) - 1]
    return None


def _pad_record_answers(con, parsed, snap, root_id, u):
    """The REASON / REMARKS a person wrote on the DIFFERENCES tab become rows of
    stock_diff_answer -- the explanation layer, append-only (S221), on the
    item's newest difference in this family. Never touches a sealed figure."""
    _pad_ensure(con)
    key = {_pad_norm(nm): nm for nm in snap}
    fam = [root_id] + [r[0] for r in con.execute(
        "SELECT count_id FROM stock_count_part WHERE part_of=?", (root_id,))]
    q = ",".join("?" * len(fam))
    n = 0
    for row in parsed["rows"]:
        if row.get("kind") != "diff":
            continue
        reason = _pad_reason_key(row.get("reason"))
        note = (row.get("remarks") or "").strip()
        if not reason and not note:
            continue
        real = key.get(_pad_norm(row["item"]))
        if real is None:
            continue
        d = con.execute("SELECT id FROM stock_diff WHERE item=? AND count_id IN (%s) "
                        "ORDER BY count_id DESC, id DESC LIMIT 1" % q, (real,) + tuple(fam)).fetchone()
        if not d:
            continue
        con.execute("INSERT INTO stock_diff_answer (diff_id, reason, note, answered_by, answered_at) "
                    "VALUES (?,?,?,?,?)", (int(d[0]), reason or "dont_know",
                                           (note or None) if reason else ("(no reason given) " + note),
                                           (u or {}).get("user") or "", now_iso()))
        n += 1
    return n


def _pad_record(con, parsed, summary, meta, u):
    """The sheet becomes a count. What could not be used is KEPT against it;
    a follow-up joins its family; a corrected row closes its issue by the
    ORIGINAL row number, never by the name. Returns the new count id."""
    as_on, snap, matched, unmatched, blank, missing = _pad_match(con, parsed)
    items = [dict(item=m["item"], marg_qty=m["marg"], counted_qty=m["counted"],
                  strips=m["strips"], loose=m["loose"], pack_size=m["pack_size"],
                  counted_by=meta["counted_by"], entered_by=meta["entered_by"]) for m in matched]
    out = _record_count(dict(marg_as_on=as_on, bill_no=meta["bill_no"], bill_date=meta["bill_date"],
                             items_total=len(snap), items=items), u)
    if not out.get("ok"):
        raise ValueError(out.get("message") or out.get("error") or "could not record")
    cid = out["count_id"]
    for pr in parsed["problems"]:
        con.execute("INSERT INTO stock_count_pad_issue (count_id, sheet_row, written, "
                    "figure, why) VALUES (?,?,?,?,?)",
                    (cid, pr[0], pr[1], None, pr[2]))
    for um in unmatched:
        con.execute("INSERT INTO stock_count_pad_issue (count_id, sheet_row, written, "
                    "figure, why) VALUES (?,?,?,?,?)",
                    (cid, um["row"], um["item"], um["counted"],
                     "this name is not in the shop list -- correct it"))
    part_of = parsed.get("part_of")
    _pad_record_answers(con, parsed, snap, int(part_of) if part_of else cid, u)
    if part_of:
        con.execute("INSERT OR REPLACE INTO stock_count_part (count_id, part_of, "
                    "recorded_at) VALUES (?,?,?)", (cid, int(part_of), now_iso()))
        fam = [int(part_of)] + [r[0] for r in con.execute(
            "SELECT count_id FROM stock_count_part WHERE part_of=?", (int(part_of),))]
        for m in matched:
            if m.get("ref"):
                con.execute("UPDATE stock_count_pad_issue SET resolved_by=? WHERE sheet_row=? "
                            "AND resolved_by IS NULL AND count_id IN (%s)"
                            % ",".join("?" * len(fam)), (cid, int(m["ref"])) + tuple(fam))
    con.commit()
    return cid


# ---- S227 PAD PROOF: the sheet is kept, and a receipt says what was ingested ----
# The owner, 06-Sep-2026: save the uploaded Excel sheets, give the stock checkers
# a PDF printout as proof of what the VPS ingested, and preserve the sheets for
# any dispute during the reconciliation of a stock mismatch.
#
# Until this, the server kept a sheet's md5, name and size -- and threw the
# bytes away. Now:
#   · every upload that reaches the server is written to pad_uploads/ beside
#     finance.db, named by its md5, read back and verified -- whatever became
#     of it (recorded, a repeat, held for details, refused). The same bytes are
#     written once, however many times they arrive.
#   · pad_uploads/INDEX.txt is a plain log a person can read: when, md5,
#     outcome, count, who, the phone's file name, size.
#   · GET /api/pad/receipt/<cid>.pdf is the receipt for one recorded sheet;
#     a copy is also written to pad_uploads/ the moment the sheet is recorded.
#   · GET /api/pad/file/<md5>.xlsx hands the checker the original back;
#     GET /api/pad/archive.zip hands the checker the whole folder.
# Recording never waits on the archive: if the disk refuses, the count is still
# recorded and the reply says kept=false -- a count is worth more than its proof,
# and the md5 is in the ledger either way.

def _pad_archive_dir(con):
    """pad_uploads/ beside the database this connection is on. Relative to the
    live db, never a hard-coded mount (the S212 lesson); beside this file when
    the db has no file (a walk on :memory:)."""
    base = None
    try:
        for r in con.execute("PRAGMA database_list"):
            if r[1] == "main" and r[2]:
                base = os.path.dirname(os.path.abspath(r[2]))
                break
    except Exception:                                         # noqa: BLE001
        base = None
    d = os.path.join(base or HERE, "pad_uploads")
    os.makedirs(d, exist_ok=True)
    return d


def _pad_keep(con, raw, md5, fname, u, outcome, count_id=None):
    """Write the bytes once, verify them, record the event. Returns
    dict(kept=bool, kept_as=name, path=full path). Never raises."""
    import hashlib                                            # noqa: PLC0415
    kept, name, path = False, md5 + ".xlsx", ""
    try:
        d = _pad_archive_dir(con)
        path = os.path.join(d, name)
        if not os.path.exists(path):
            tmp = path + ".part"
            with open(tmp, "wb") as fh:
                fh.write(raw)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp, path)
        with open(path, "rb") as fh:
            kept = hashlib.md5(fh.read()).hexdigest() == md5
        ts = now_iso()
        who = (u or {}).get("user") or ""
        row = con.execute("SELECT times, count_id, outcome FROM stock_count_pad_archive WHERE md5=?",
                          (md5,)).fetchone()
        if row:
            # the row is the FILE's standing, the INDEX line is the event: a
            # sheet once recorded stays 'recorded' however often it comes again
            standing = "recorded" if (row[2] == "recorded" or outcome == "recorded") else outcome
            con.execute("UPDATE stock_count_pad_archive SET last_seen=?, times=?, outcome=?, "
                        "count_id=COALESCE(?, count_id), verified=? WHERE md5=?",
                        (ts, int(row[0] or 0) + 1, standing, count_id, 1 if kept else 0, md5))
        else:
            con.execute("INSERT INTO stock_count_pad_archive (md5, path, filename, bytes, "
                        "first_seen, seen_by, last_seen, times, outcome, count_id, verified) "
                        "VALUES (?,?,?,?,?,?,?,1,?,?,?)",
                        (md5, name, (fname or "")[:120], len(raw), ts, who, ts, outcome,
                         count_id, 1 if kept else 0))
        con.commit()
        try:
            with open(os.path.join(d, "INDEX.txt"), "a", encoding="utf-8") as fh:
                fh.write("%s IST | %s | %-18s | count %s | by %s | %s | %d bytes | %s\n" % (
                    _r_stamp(ts), md5, outcome, count_id if count_id else "-", who or "-",
                    (fname or "-").replace("|", "/"), len(raw),
                    "verified" if kept else "NOT VERIFIED"))
        except Exception:                                     # noqa: BLE001
            pass
    except Exception:                                         # noqa: BLE001
        kept = False
    return dict(kept=kept, kept_as=name, path=path)


def _pad_sheet_no(con, cid):
    """1 for the root, 2.. for each part in the order recorded."""
    root = con.execute("SELECT part_of FROM stock_count_part WHERE count_id=?", (cid,)).fetchone()
    root_id = int(root[0]) if root else cid
    fam = [root_id] + [r[0] for r in con.execute(
        "SELECT count_id FROM stock_count_part WHERE part_of=? ORDER BY count_id", (root_id,))]
    return root_id, fam, (fam.index(cid) + 1 if cid in fam else 1)


def _pad_receipt_data(con, cid):
    """Everything pad_receipt.render() needs for ONE recorded sheet, read from
    the sealed rows -- so the receipt made today and the receipt made in a
    month say the same thing."""
    _pad_ensure(con)
    c = con.execute("SELECT marg_as_on, bill_no, bill_date, submitted_at, submitted_by "
                    "FROM stock_count WHERE id=?", (cid,)).fetchone()
    if not c:
        return None
    root_id, fam, sheet_no = _pad_sheet_no(con, cid)
    packing = {}
    for r in con.execute("SELECT item, packing FROM stock_snapshot WHERE as_on=?", (c[0],)):
        packing[r[0]] = r[1] or ""
    items = []
    for r in con.execute("SELECT item, packing, marg_qty, counted_qty, strips, loose "
                         "FROM stock_count_item WHERE count_id=? ORDER BY id", (cid,)):
        items.append(dict(item=r[0], packing=r[1] or packing.get(r[0], ""), marg=int(r[2] or 0),
                          counted=int(r[3] or 0), strips=r[4], loose=r[5],
                          diff=int(r[3] or 0) - int(r[2] or 0)))
    fixes = [dict(row=r[0], written=r[1], figure=r[2], why=r[3]) for r in con.execute(
        "SELECT sheet_row, written, figure, why FROM stock_count_pad_issue "
        "WHERE count_id=? ORDER BY sheet_row", (cid,))]
    who = con.execute("SELECT counted_by, entered_by FROM stock_count_item WHERE count_id=? "
                      "LIMIT 1", (cid,)).fetchone() or ("", "")
    f = con.execute("SELECT md5, filename, bytes, uploaded_at, uploaded_by FROM "
                    "stock_count_pad_file WHERE count_id=? ORDER BY uploaded_at LIMIT 1",
                    (cid,)).fetchone()
    file = {}
    if f:
        a = con.execute("SELECT path, verified FROM stock_count_pad_archive WHERE md5=?",
                        (f[0],)).fetchone()
        file = dict(md5=f[0], filename=f[1] or "", bytes=f[2] or 0, uploaded_at=f[3],
                    uploaded_by=f[4] or "", kept=bool(a and a[1]), kept_as=(a[0] if a else ""))
    # the whole family, as the page shows it, so the receipt's last lines agree with the box
    _root, _fam, R = _pad_family(con, cid)
    whole = dict(counted=R["counted"], items_in_shop=R["items_in_shop"], differed=R["differed"],
                 not_counted=R["not_counted"], sent_back=R["sent_back"], closed=R.get("closed"))
    diffs = sum(1 for it in items if it["diff"] != 0)
    return dict(count_id=cid, root_id=root_id, sheet_no=sheet_no, recorded_at=c[3],
                recorded_by=c[4] or "", uploaded_by=file.get("uploaded_by") or c[4] or "",
                counted_by=who[0] or R["counted_by"], entered_by=who[1] or R["entered_by"],
                bill_no=c[1], bill_date=c[2], as_on=c[0], as_on_note=R.get("as_on_note", ""),
                file=file,
                this_sheet=dict(rows=len(items) + len(fixes), counted=len(items),
                                agreed=len(items) - diffs, differed=diffs, to_fix=len(fixes)),
                whole=whole, items=items, fixes=fixes)


def _pad_receipt_name(d):
    day = _r_dmy((d.get("recorded_at") or "")[:10])
    return "STOCK_COUNT_%s_SHEET_%d_PROOF.pdf" % (day, d.get("sheet_no") or 1)


def _pad_receipt_pdf(con, cid):
    """(pdf bytes, file name) or (None, why)."""
    try:
        import pad_receipt                                    # noqa: PLC0415
    except ImportError:
        return None, "pad_receipt.py is not beside stock_app.py"
    d = _pad_receipt_data(con, cid)
    if d is None:
        return None, "no such count"
    return pad_receipt.render(d), _pad_receipt_name(d)


def _pad_receipt_store(con, cid, md5):
    """A frozen copy of the receipt beside the sheet, the moment it is recorded.
    Best effort; the route can always make it again from the sealed rows."""
    try:
        pdf, name = _pad_receipt_pdf(con, cid)
        if pdf:
            d = _pad_archive_dir(con)
            with open(os.path.join(d, "%s_count%d_%s" % (md5[:8], cid, name)), "wb") as fh:
                fh.write(pdf)
            return True
    except Exception:                                         # noqa: BLE001
        pass
    return False


def _pad_receipt_url(cid):
    return "/finance/stock/api/pad/receipt/%d.pdf" % int(cid)


def _pad_sheets(con, root_id, fam):
    """One entry per sheet of the family, root first, each with its receipt."""
    out = []
    for n, cid in enumerate(fam, 1):
        f = con.execute("SELECT md5, filename, uploaded_at FROM stock_count_pad_file "
                        "WHERE count_id=? ORDER BY uploaded_at LIMIT 1", (cid,)).fetchone()
        kept = False
        if f:
            a = con.execute("SELECT verified FROM stock_count_pad_archive WHERE md5=?",
                            (f[0],)).fetchone()
            kept = bool(a and a[0])
        c = con.execute("SELECT submitted_at FROM stock_count WHERE id=?", (cid,)).fetchone()
        out.append(dict(count_id=cid, n=n, when=_r_stamp((c[0] if c else "") or "") + " IST",
                        receipt=_pad_receipt_url(cid), md5=(f[0] if f else ""),
                        filename=(f[1] if f else ""), kept=kept,
                        from_sheet=bool(f)))
    return out


@bp.route("/api/pad/receipt/<int:cid>.pdf")
def api_pad_receipt(cid):
    """The receipt for one recorded sheet -- inline, so the phone opens it and
    the person saves or prints it from there."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    from flask import Response                                # noqa: PLC0415
    con = _db()
    ensure_schema(con)
    pdf, name = _pad_receipt_pdf(con, cid)
    if pdf is None:
        code = 404 if name == "no such count" else 503
        return jsonify(ok=False, error="no_receipt", message=name), code
    return Response(pdf, status=200, headers={
        "Content-Type": "application/pdf",
        "Content-Disposition": 'inline; filename="%s"' % name,
        "Cache-Control": "no-store"})


# ---- S227 DIFF SHEET: the differences as a hand-fill sheet, and the mismatch value ----
def _pad_answers_by_item(con, fam):
    """The newest staff reason per ITEM across the family (append-only layer)."""
    q = ",".join("?" * len(fam))
    out = {}
    for r in con.execute(
            "SELECT d.item, a.reason, a.note, a.answered_by, a.answered_at FROM stock_diff_answer a "
            "JOIN stock_diff d ON d.id=a.diff_id WHERE d.count_id IN (%s) ORDER BY a.id" % q, tuple(fam)):
        out[r[0]] = dict(reason=r[1], label=REASON_ENGLISH.get(r[1], r[1]), note=r[2] or "",
                         by=r[3] or "", at=r[4])
    return out


def _pad_diffs_data(con, root_id):
    """Everything pad_receipt.render_diffs() needs: the family's differences,
    newest figure per item, MRP first, with any reason already given."""
    _root, fam, R = _pad_family(con, root_id)
    if R is None:
        return None
    ans = _pad_answers_by_item(con, fam)
    rows = []
    for d_ in R["differences"]:
        item, packing, ps, marg, counted, cost_p, mrp_p = d_[:7]
        rows.append(dict(item=item, packing=packing or "", pack=int(ps or 1), marg=marg,
                         counted=counted, diff=counted - marg, cost_p=cost_p, mrp_p=mrp_p,
                         mrp_source=(d_[7] if len(d_) > 7 else None), answer=ans.get(item)))
    # MRP value first (largest loss or gain), then the unpriced by size of the difference
    rows.sort(key=lambda d: (d["mrp_p"] is None, -abs(d["mrp_p"] or 0),
                             d["cost_p"] is None, -abs(d["cost_p"] or 0), -abs(d["diff"])))
    return dict(count_id=_root, sheets=len(fam), when=R["when"], when_iso=R.get("when_iso"),
                day=R.get("day"), counted_by=R["counted_by"], entered_by=R["entered_by"],
                bill_no=R["bill_no"], bill_date=R["bill_date"], as_on=R["as_on"],
                items_in_shop=R["items_in_shop"], counted=R["counted"], agreed=R["agreed"],
                differed=R["differed"], not_counted=R["not_counted"], sent_back=R["sent_back"],
                closed=R.get("closed"), explained=len(ans), mismatch=R["mismatch"], rows=rows,
                reasons=[(i + 1, REASON_ENGLISH[k], STAFF_REASONS.get(k, ""))
                         for i, k in enumerate(REASON_NUMBERS)])


@bp.route("/api/pad/mismatch/<int:cid>")
def api_pad_mismatch(cid):
    """THE VALUE OF THE STOCK MISMATCH -- the separate output the owner asked
    for, 06-Sep-2026: item-wise, and the totals at MRP (and at cost beside)."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    d = _pad_diffs_data(con, cid)
    if d is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    return jsonify(ok=True, count_id=d["count_id"], sheets=d["sheets"], when=d["when"],
                   closed=d["closed"], basis="MRP", totals=d["mismatch"],
                   explained=d["explained"], items=d["rows"],
                   diffs_pdf="/finance/stock/api/pad/diffs/%d.pdf" % d["count_id"])


@bp.route("/api/pad/diffs/<int:cid>.pdf")
def api_pad_diffs_pdf(cid):
    """THE DIFFERENCES, AS A SHEET TO FILL BY HAND -- for the counter, with
    RECOUNT / REASON / REMARKS boxes; what he writes is typed into the
    DIFFERENCES tab of the result workbook and uploaded at step 3."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    from flask import Response                                # noqa: PLC0415
    try:
        import pad_receipt                                    # noqa: PLC0415
    except ImportError:
        return jsonify(ok=False, error="missing", message="pad_receipt.py is not beside stock_app.py"), 503
    con = _db()
    ensure_schema(con)
    d = _pad_diffs_data(con, cid)
    if d is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    pdf = pad_receipt.render_diffs(d)
    name = "STOCK_COUNT_%s_DIFFERENCES_TO_CHECK.pdf" % (d.get("day") or "")
    return Response(pdf, status=200, headers={
        "Content-Type": "application/pdf",
        "Content-Disposition": 'inline; filename="%s"' % name,
        "Cache-Control": "no-store"})


# ---- S227 FINDING REPORT: the count as a document, and the life of an item ----
# The owner's spec (S226_FINDING_REPORT_SPEC) and his ask of 06-Sep-2026 after the
# first real count: the report on the whole family (a count and its parts); the
# mismatch at MRP; and on every major difference an inline, expandable list of
# the item's purchases this financial year -- vendor, date, bill number, item as
# written, quantity -- with sales and returns beside and Marg's own figures, so
# the Marg operator can reconcile from ONE screen; and the residue no document
# explains, named as such.

def _fy_start(iso):
    """1 April of the financial year that holds the date."""
    s = str(iso or "")[:10]
    try:
        y, m = int(s[:4]), int(s[5:7])
    except ValueError:
        return None
    return "%04d-04-01" % (y if m >= 4 else y - 1)


def _dmy_to_iso(s):
    """Marg's dd-mm-yyyy (or dd/mm/yyyy) -> ISO; an ISO date comes back as is."""
    t = str(s or "").strip().replace("/", "-")
    if len(t) == 10 and t[4] == "-":
        return t
    p = t.split("-")
    if len(p) == 3 and len(p[2]) == 4:
        return "%s-%02d-%02d" % (p[2], int(p[1]), int(p[0]))
    return t


_QW_ITEM = None                                            # S437: the item _lane_of is wording (a whole-unit item reads in its own word)


def _qw(units, ps, name=None):
    """QUANTITY IN THE SHOP'S OWN WORDS -- the owner, 06-Sep-2026: '400 units is a
    confusing remnant; the qty taxonomy has to be globally implemented; 40 strips is
    neat and a quick grasp'. Strips and tabs for a strip item; pcs for a bottle,
    a vial, a belt (pack 1). Unsigned; the caller puts the sign or the verb."""
    n = abs(int(round(units or 0))); ps = max(1, int(ps or 1))
    if QTY_WORDS_OK:
        return _qty.words(n, pack=ps, name=(name or _QW_ITEM))   # S427: the one nomenclature -- '3 strips + 4 tabs', '12 pcs'; S437: a whole-unit item in its word
    if ps <= 1:
        return "%d pc%s" % (n, "" if n == 1 else "s")
    st, tb = divmod(n, ps)
    out = []
    if st:
        out.append("%d strip%s" % (st, "" if st == 1 else "s"))
    if tb:
        out.append("%d tab%s" % (tb, "" if tb == 1 else "s"))
    return " ".join(out) or "0 strips"


def _qws(units, ps):
    """Signed: '+48 strips', '-40 strips', '0 strips'."""
    n = int(round(units or 0))
    return ("+" if n > 0 else ("-" if n < 0 else "")) + _qw(n, ps)


def _qwd(units, ps):
    """With the direction in words: '60 strips OUT', '48 strips IN' -- the owner,
    06-Sep-2026: 'moved in, or out? clarify inline'."""
    n = int(round(units or 0))
    return _qw(n, ps) + (" IN" if n > 0 else (" OUT" if n < 0 else ""))


def _sale_units(qty_raw, ps):
    """'strips:loose' as Marg prints it -> units; a bare number is units."""
    s = str(qty_raw or "").strip()
    if not s:
        return 0
    try:
        if ":" in s:
            a, b = s.split(":", 1)
            return int(float(a or 0)) * int(ps or 1) + int(float(b or 0))
        return int(float(s))
    except ValueError:
        return 0


def _purchase_units(qty, free, loose, ps):
    """Units on a purchase line. The owner, 06-Sep-2026, on BIO D3 MAX '20 + 300
    loose = 600': WRONG -- Marg's 'loose' column is the whole quantity in units
    (20 strips x 15 = 300), not a remainder. So: when the loose figure covers the
    strips, it IS the units (plus the free strips if they are not inside it);
    only a small loose figure is a remainder. Returns (units, basis)."""
    qty, free, loose, ps = float(qty or 0), float(free or 0), float(loose or 0), max(1, int(ps or 1))
    packs = (qty + free) * ps
    if loose and qty and loose >= qty * ps:
        if abs(loose - qty * ps) < 0.5 and free:
            return int(round(loose + free * ps)), "loose column = the whole quantity; free strips added"
        return int(round(loose)), "loose column = the whole quantity"
    return int(round(packs + loose)), "strips x pack + loose remainder"


def _dead_exports(con):
    """md5s of purchase exports a later export replaced. (Only a KNOWN replaced
    export is dropped -- a line whose md5 the export table does not know stays.)"""
    try:
        return {r[0] for r in con.execute("SELECT md5 FROM purchase_export WHERE superseded_by IS NOT NULL")}
    except Exception:                                         # noqa: BLE001
        return set()


def _item_life(con, item, ps, since_iso, upto_iso):
    """Everything on the server that moved ONE item in the window -- the spec's
    'one page per item'. Purchases by bill (vendor, date, bill no, item as the
    bill wrote it, qty, free, loose, units, rate); sales and returns totals by
    the sale lines; Marg's own closing figure day by day; and the residue."""
    ps = int(ps or 1)
    key = _pad_norm(item)
    # purchase lines: matched on the shop's own norm (case, spacing, trailing dots)
    _keys = {_pad_norm(n) for n in _alias_names(con, item)}   # S404: the ticked new name's 27-character form too
    names = [r[0] for r in con.execute("SELECT DISTINCT item FROM purchase_line") if _pad_norm(r[0]) in _keys]
    purchases, in_units, in_lines, dropped = [], 0, 0, 0
    if names:
        q = ",".join("?" * len(names))
        vend = {}
        for r in con.execute("SELECT supplier_norm, supplier FROM purchase_bill"):
            vend.setdefault(r[0], r[1])
        dead = _dead_exports(con)
        seen = set()
        for r in con.execute(
                "SELECT supplier_norm, bill_no, bill_date, item, packing, batch, expiry, qty, free, "
                "loose_qty, rate_p, purchase_rate_p, direction, source_md5 FROM purchase_line WHERE item IN (%s) "
                "AND bill_date IS NOT NULL AND bill_date>=? AND bill_date<=? "
                "ORDER BY bill_date, bill_no, id" % q, tuple(names) + (since_iso, upto_iso)):
            # S227 DATA AUDIT (the owner's BIO D3 MAX paste): the same bill line came in
            # through two overlapping exports. Only a live export counts, and the same
            # line is never counted twice.
            if r[13] in dead:
                dropped += 1
                continue
            key = (r[0], r[1], r[2], _pad_norm(r[3]), r[5], r[7], r[8], r[9], (r[12] or "").upper()[:3])
            if key in seen:
                dropped += 1
                continue
            seen.add(key)
            qty, free, loose = float(r[7] or 0), float(r[8] or 0), float(r[9] or 0)
            line_ps = _pack_units(r[4]) or ps
            units, basis = _purchase_units(qty, free, loose, line_ps)
            back = (r[12] or "").upper().startswith("RET")
            if back:
                units = -units
            in_units += units
            in_lines += 1
            on_bill = ("%g" % qty) + ((" + %g free" % free) if free else "") + ((" + %g loose" % loose) if (loose and "remainder" in basis) else "")
            purchases.append(dict(vendor=vend.get(r[0]) or (r[0] or "").upper() or "-",
                                  bill_date=r[2], bill_date_text=_r_dmy(r[2]), bill_no=r[1] or "-",
                                  item=r[3], packing=r[4] or "", batch=r[5] or "", expiry=r[6] or "",
                                  qty=qty, free=free, loose=loose, units=units, basis=basis,
                                  qty_text=("-" if back else "") + _qw(units, line_ps), on_bill=on_bill,
                                  rate_p=r[10], purchase_rate_p=r[11],
                                  direction=("RETURN" if back else "PURCHASE")))
    # sale lines: keyed the way the ingest keys them
    sk = _sale_key(item)
    _sks = _alias_sale_keys(con, item)                        # S404: the ticked new name's keys too
    _skq = ",".join("?" * len(_sks))
    sold_units, sold_bills, ret_units, ret_cns = 0, set(), 0, set()
    for r in _s695_sale_rows(con, since_iso, upto_iso, keys=_sks):           # S695: the spine's lines
        u = _sale_units(r[2], ps)
        if r[1]:
            ret_units += u; ret_cns.add(r[0])
        else:
            sold_units += u; sold_bills.add(r[0])
    # Marg's own figure, every export day in the window (+ the last one before it)
    snaps = []
    _ns = _alias_names(con, item)                              # S404: Marg's later exports carry the ticked new name
    for r in con.execute("SELECT as_on, SUM(qty) FROM stock_snapshot WHERE item IN (%s) GROUP BY as_on" % ",".join("?" * len(_ns)), tuple(_ns)):
        snaps.append((_dmy_to_iso(r[0]), int(r[1] or 0), r[0]))
    snaps.sort()
    before = [s for s in snaps if s[0] < since_iso]
    inwin = [s for s in snaps if since_iso <= s[0] <= upto_iso]
    marg = ([before[-1]] if before else []) + inwin
    # the residue: what Marg's figure moved by, against what the documents say --
    # EXPORT DAY BY EXPORT DAY, and each residue PINPOINTED (the owner, 06-Sep-2026:
    # "you have all data, find and pinpoint, otherwise ask for a specific lookup").
    det = None
    if len(marg) >= 2:
        def docs(a_iso, b_iso):
            pu = sum(x["units"] for x in purchases if a_iso < (x["bill_date"] or "") <= b_iso)
            su = ru = 0
            for r in _s695_sale_rows(con, a_iso, b_iso, keys=_sks, strict_since=True):   # S404 keys; S695 the spine's lines
                u = _sale_units(r[2], ps)
                if r[1]: ru += u
                else: su += u
            return pu, su, ru
        spans = []
        for a, b in zip(marg, marg[1:]):
            pu, su, ru = docs(a[0], b[0])
            md = b[1] - a[1]; dd = pu - su + ru
            spans.append(dict(from_date=a[0], from_text=_r_dmy(a[0]), from_qty=a[1], to_date=b[0], to_text=_r_dmy(b[0]), to_qty=b[1],
                              marg_delta=md, purchased=pu, sold=su, returned=ru, docs_delta=dd, residue=md - dd, merged=1,
                              explained=None, lookup=None, noise=None))
        # S227 STAFF -- the owner's first live lookup list: 'TYRO BR 74 strips 3 tabs OUT, then 34 strips 3 tabs IN'.
        # An export is taken in the middle of a day and a bill is keyed after it, so neighbouring spans show the
        # same move twice with opposite signs. MERGE such neighbours until none is left; the merged span is where the
        # real move sits. Then a few tabs at a boundary are noise, and only what remains is worth a question.
        changed = True
        while changed and len(spans) > 1:
            changed = False
            for i in range(len(spans) - 1):
                x, y = spans[i], spans[i + 1]
                if x["residue"] and y["residue"] and (x["residue"] > 0) != (y["residue"] > 0):
                    m = dict(from_date=x["from_date"], from_text=x["from_text"], from_qty=x["from_qty"], to_date=y["to_date"], to_text=y["to_text"], to_qty=y["to_qty"],
                             marg_delta=x["marg_delta"] + y["marg_delta"], purchased=x["purchased"] + y["purchased"], sold=x["sold"] + y["sold"],
                             returned=x["returned"] + y["returned"], docs_delta=x["docs_delta"] + y["docs_delta"], residue=x["residue"] + y["residue"],
                             merged=x["merged"] + y["merged"], explained=None, lookup=None, noise=None)
                    spans[i:i + 2] = [m]; changed = True
                    break
        a, b = marg[0], marg[-1]
        p_units, s_units, r_units = docs(a[0], b[0])
        marg_delta = b[1] - a[1]
        docs_delta = p_units - s_units + r_units
        raw = marg_delta - docs_delta
        explained_total = 0
        used = set()
        for span in spans:
            res = span["residue"]
            span["moved_text"] = _qws(span["marg_delta"], ps); span["residue_text"] = _qws(res, ps)
            if not res:
                continue
            if raw == 0 or (res > 0) != (raw > 0):
                span["noise"] = "cancels out across the window -- an export taken mid-day; nothing moved"
                continue
            if abs(res) < (ps if ps > 1 else 1):
                span["noise"] = "%s at an export boundary -- the export is taken mid-day; not worth a question" % _qw(res, ps)
                continue
            if res > 0:
                # a purchase entry keyed in Marg AFTER its bill date -- the bill is dated on or before the span's first
                # day (its units were never in this span's documents, or sat in an earlier span that showed them missing)
                lo = (dt.date.fromisoformat(span["from_date"]) - dt.timedelta(days=45)).isoformat()
                cands = sorted([x for x in purchases if lo <= (x["bill_date"] or "") <= span["from_date"] and x["bill_no"] not in used and x["units"] > 0],
                               key=lambda x: x["bill_date"], reverse=True)
            else:
                cands = sorted([x for x in purchases if (x["bill_date"] or "") <= span["to_date"] and x["bill_no"] not in used and x["units"] < 0],
                               key=lambda x: x["bill_date"], reverse=True)
            hit = [x for x in cands if x["units"] == res]
            pair = None
            if not hit:
                for m_ in range(len(cands)):
                    for n_ in range(m_ + 1, len(cands)):
                        if cands[m_]["units"] + cands[n_]["units"] == res:
                            pair = (cands[m_], cands[n_]); break
                    if pair: break
            found = ([hit[0]] if hit else (list(pair) if pair else []))
            if found:
                for x in found: used.add(x["bill_no"])
                span["explained"] = dict(
                    bills=[dict(bill_no=x["bill_no"], bill_date_text=x["bill_date_text"], vendor=x["vendor"], qty_text=x["qty_text"], direction=x["direction"]) for x in found],
                    sentence="%s is %s -- a purchase entry keyed in Marg after the %s export; the documents agree, nothing to chase."
                             % (span["residue_text"], " and ".join("%s %s of %s (%s%s)" % ("return" if x["direction"] == "RETURN" else "bill", x["bill_no"], x["bill_date_text"], x["qty_text"],
                                                                                          (", %g free on the bill" % x["free"]) if x["free"] else "") for x in found), span["from_text"]))
                explained_total += res
            else:
                span["lookup"] = ("Marg > item ledger > %s > %s to %s: which voucher took %s? No bill, return or sale on the server for it."
                                  % (item, span["from_text"], span["to_text"], _qwd(res, ps)))
        residue = raw - explained_total
        open_spans = [x for x in spans if x["lookup"]]
        expl = [x for x in spans if x["explained"]]
        noise_only = raw != 0 and not open_spans and not expl
        if noise_only:
            residue = 0
        if raw == 0 and not expl:
            kind_, conclusion = "clean", "Marg and the documents agree from %s to %s. Nothing to chase in Marg." % (_r_dmy(a[0]), _r_dmy(b[0]))
        elif noise_only:
            kind_, conclusion = "clean", "Only %s across the whole window -- boundary noise of exports taken mid-day. Nothing to chase in Marg." % _qw(raw, ps)
        elif residue == 0:
            kind_, conclusion = "explained", "Nothing to chase in Marg: %s" % " ".join(x["explained"]["sentence"] for x in expl)
        else:
            kind_ = "lookup"
            conclusion = "%s of Marg with no document on the server -- %s. Amir looks it up in Marg's item ledger." % (
                " and ".join("%s between %s and %s" % (_qwd(x["residue"], ps), x["from_text"], x["to_text"]) for x in open_spans) or _qwd(residue, ps),
                "the one thing to chase" if len(open_spans) == 1 else "the things to chase")
            if expl:
                conclusion += " (Also settled: %s)" % " ".join(x["explained"]["sentence"] for x in expl)
        details = ["Window %s to %s: Marg's figure %s -> %s (%s). Documents on the server: bought %s, sold %s, returned %s (%s). Difference %s%s."
                   % (_r_dmy(a[0]), _r_dmy(b[0]), a[1], b[1], _qws(marg_delta, ps), _qw(p_units, ps), _qw(s_units, ps), _qw(r_units, ps), _qws(docs_delta, ps), _qws(raw, ps),
                      (", of which %s explained" % _qws(explained_total, ps)) if explained_total and raw != explained_total else (" -- explained" if explained_total else ""))]
        for x in spans:
            details.append("%s -> %s%s: Marg %d -> %d (%s); documents %s; residue %s%s" % (
                x["from_text"], x["to_text"], (" (%d export days merged)" % x["merged"]) if x["merged"] > 1 else "", x["from_qty"], x["to_qty"], x["moved_text"], _qws(x["docs_delta"], ps),
                _qwd(x["residue"], ps) if x["residue"] else "none",
                (" -- " + x["explained"]["sentence"]) if x["explained"] else ((" -- " + x["lookup"]) if x["lookup"] else ((" -- " + x["noise"]) if x["noise"] else ""))))
        det = dict(from_date=a[0], from_text=_r_dmy(a[0]), from_qty=a[1], to_date=b[0], to_text=_r_dmy(b[0]),
                   to_qty=b[1], marg_delta=marg_delta, purchased=p_units, sold=s_units, returned=r_units,
                   docs_delta=docs_delta, residue=residue, raw_residue=raw, explained_units=explained_total,
                   spans=spans, lookups=[x["lookup"] for x in open_spans], kind=kind_, conclusion=conclusion, details=details,
                   sentence=conclusion)
    return dict(item=item, pack_size=ps, since=since_iso, since_text=_r_dmy(since_iso), upto=upto_iso,
                upto_text=_r_dmy(upto_iso), purchase_names=names, purchase_lines_dropped=dropped,
                purchases=purchases, purchased_units=in_units, purchase_lines=in_lines,
                sold_units=sold_units, sale_bills=len(sold_bills), returned_units=ret_units, credit_notes=len(ret_cns),
                marg=[dict(as_on=s[0], text=_r_dmy(s[0]), qty=s[1]) for s in marg],
                detector=det, mrp_p=_mrp_p(con, item), cost_p=_rate_p(con, item))


@bp.route("/api/pad/item/<int:cid>/<path:item>")
def api_pad_item(cid, item):
    """The life of one item, in the count's financial year up to its as-on day."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    root_id, fam, R = _pad_family(con, cid)
    if R is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    upto = _dmy_to_iso(R["as_on"]) or (R.get("when_iso") or "")[:10]
    since = (request.args.get("from") or "").strip()[:10] or _fy_start(upto) or upto
    ps = 1
    r = con.execute("SELECT pack_size FROM stock_snapshot WHERE item=? AND as_on=?", (item, R["as_on"])).fetchone()
    if r:
        ps = int(r[0] or 1)
    return jsonify(ok=True, count_id=root_id, **_item_life(con, item, ps, since, upto))


def _pad_major(d, major_p=100000):
    """What counts as MAJOR on the report: Rs 1,000 or more at MRP (at cost when
    no MRP), or, unpriced by both, two strips or twenty units."""
    v = d.get("mrp_p") if d.get("mrp_p") is not None else d.get("cost_p")
    if v is not None:
        return abs(int(v)) >= major_p
    return abs(int(d.get("diff") or 0)) >= max(20, 2 * int(d.get("pack") or 1))


# ---- S227 LANES (kit A): the report reads itself -------------------------------
# The owner, 06-Sep-2026: less time to read; the real losses after months of sales;
# what to write off and what to pursue; the count is also a cleanup -- items not
# sold since April marked separately and explained; his work must not grow.
LANES = (
    ("consume", "Procedure consumables", "used in the clinic, never billed to patients -- the shortfall is consumption; write off as used"),
    ("ortho", "Orthotics", "same article, different brands -- bought one, sold another; the family, not the line, tells the story"),
    ("recount", "Recount first", "the figure cannot be real as written -- count the shelf again"),
    ("bill", "Verify the purchase bill", "a box-sized gap with a purchase of that size in the window -- see the bill"),
    ("marg", "Marg moved without a document", "Marg's own figure moved more than the bills explain -- look in Marg first"),
    ("loss", "Real shelf loss", "Marg agrees with the bills; the shelf is short -- write off or pursue"),
    ("allowance", "Within the allowance", "a small shortage a shop expects after months of cutting strips -- write off"),
    ("over", "Over on the shelf", "more on the shelf than Marg -- never a loss"),
    ("salt", "Identical-salt swap (proposal)", "a shortage and a surplus of two brands with the same Marg salt -- a billing swap?"),
    ("dead", "No movement since April", "nothing sold this financial year -- why is it still in Marg?"),
)
LANE_TITLE = {k: t for k, t, _ in LANES}
DEAD_KIND = {
    "A": "Sitting dead -- shelf = Marg, nothing sold. Not a loss. Amir: expiry / return to vendor.",
    "B": "Adjustment stock -- no purchase bill on the server, Marg's figure moved without a document; shelf short. OWNER CONFIRMS: kept elsewhere / used or given / genuinely missing.",
    "C": "Bought this year, never sold, gone from the shelf -- top of the recheck list, then the bill.",
    "D": "Old stock, short -- bought before April, nothing sold. Write-off candidate; Amir checks expiry first.",
    "E": "Clinic-billed stock (orthotics / consumables) -- no Marg sale is expected; the shelf is the truth. Amir corrects Marg after the owner's nod.",
}
LANE_ACTIONS = ("WRITE_OFF", "RECOVER", "EXPLAINED", "RECOUNT", "PARKED", "VERIFY_BILL", "MARG_FIX", "OPEN")
LANE_ACTION_LABEL = {"WRITE_OFF": "written off", "RECOVER": "to pursue", "EXPLAINED": "explained -- no loss",
                     "RECOUNT": "sent to recount", "PARKED": "parked -- kept elsewhere", "VERIFY_BILL": "verify the bill",
                     "MARG_FIX": "correct in Marg", "OPEN": "reopened"}


def _allowance_units(sold, loose_sold, pack, unit_price_p, st):
    """The expected shrinkage for ONE item, computed, not typed: rises with movement
    (units sold; loose sales that cut strips), falls with value per unit, capped at
    one pack. A Rs 50+ unit gets nothing; an unpriced unit is treated as cheap-ish."""
    base = 0.01 * (sold or 0) + 0.05 * (loose_sold or 0)
    if (loose_sold or 0) > 0:
        base = max(base, 2.0)
    if unit_price_p is None:
        f = 0.5
    elif unit_price_p < 500:
        f = 1.0
    elif unit_price_p < 2000:
        f = 0.5
    elif unit_price_p < 5000:
        f = 0.25
    else:
        f = 0.0
    a = base * f * float(st.get("allowance_scale", 1.0))
    return int(min(a, max(1, int(pack or 1))))


def _sales_since(con, since_iso, upto_iso):
    """{sale key: (units, loose units, last sale date)} for the unit, one pass."""
    out = {}
    for r in [(x[5], x[2], x[3], x[4]) for x in _s695_sale_rows(con, since_iso, upto_iso, is_return=0)]:   # S695: the spine's lines
        ps = _pack_units(r[3]) or 1
        s = str(r[1] or "").strip()
        st = lo = 0
        try:
            if ":" in s:
                a, b = s.split(":", 1); st, lo = int(float(a or 0)), int(float(b or 0))
            elif s:
                lo = int(float(s))
        except ValueError:
            pass
        u = st * ps + lo
        cur = out.get(r[0]) or [0, 0, ""]
        cur[0] += u; cur[1] += lo; cur[2] = max(cur[2], str(r[2] or ""))
        out[r[0]] = cur
    return _alias_fold_keys(con, out, _sale_key,                # S404: sales under the ticked new name count for the old item
                            lambda a, b: ([a[0] + b[0], a[1] + b[1], max(a[2], b[2])] if a else b))


def _purchases_since(con, since_iso, upto_iso):
    """{norm item: (units-ish lines, last bill date, box lines)} -- one pass over purchase_line."""
    out = {}
    dead = _dead_exports(con)
    seen = set()
    for r in con.execute("SELECT item, bill_date, qty, free, loose_qty, direction, source_md5, supplier_norm, bill_no, batch "
                         "FROM purchase_line WHERE bill_date IS NOT NULL AND bill_date>=? AND bill_date<=? ORDER BY id",
                         (since_iso, upto_iso)):
        if r[6] in dead:
            continue
        k = _pad_norm(r[0])
        key = (r[7], r[8], r[1], k, r[9], r[2], r[3], r[4], (r[5] or "").upper()[:3])
        if key in seen:
            continue
        seen.add(key)
        cur = out.get(k) or [0, "", 0.0]
        q = float(r[2] or 0) + float(r[3] or 0)
        cur[0] += 1; cur[1] = max(cur[1], str(r[1] or "")); cur[2] = max(cur[2], q)
        out[k] = cur
    return _alias_fold_keys(con, out, _pad_norm,                # S404: purchases under the ticked new name count for the old item
                            lambda a, b: ([a[0] + b[0], max(a[1], b[1]), max(a[2], b[2])] if a else b))


def _salts(con):
    try:
        return {r[0]: (r[1] or "").strip().upper() for r in con.execute("SELECT item_norm, salt FROM purchase_salt_marg")}
    except Exception:                                         # noqa: BLE001
        return {}


def _lane_of(d, ctx):
    """ONE lane per difference, with the reason in words. d carries item, pack,
    marg, counted, diff, mrp_p, cost_p; ctx carries the item's context."""
    global _QW_ITEM
    _QW_ITEM = d.get("item")                                  # S437: every quantity word of this lane names its item (the whole-unit list)
    pack = max(1, int(d["pack"] or 1)); diff = int(d["diff"]); marg = int(d["marg"]); cnt = int(d["counted"])
    sold, loose, last_sale = ctx["sold"], ctx["loose"], ctx["last_sale"]
    res = ctx.get("residue")
    unit_p = ctx.get("unit_p")
    # 0 -- a procedure consumable: the shelf shortfall is what the clinic used
    if ctx.get("consumable"):
        if diff < 0:
            return "consume", "", "a procedure consumable -- used in the clinic, never billed to patients; %s used since Marg last knew. Write off as consumption; Amir posts one stock-issue voucher." % _qw(-diff, pack)
        if diff > 0:
            return "consume", "", "a procedure consumable with %s MORE on the shelf than Marg -- a purchase not entered or a consumption voucher too large; Amir corrects Marg to the shelf." % _qw(diff, pack)
    # 0b -- an orthotic: read the FAMILY (same article, other brands) before the line
    fam = ctx.get("family")
    if fam and diff != 0:
        net, members = fam["net"], fam["members"]
        if len(members) > 1 and net == 0:
            return "ortho", "", "the family '%s' nets to zero across %d brands (%s) -- one brand was sold and another billed; Amir swaps the figures in Marg, nothing is lost." % (fam["key"], len(members), fam["text"])
        if len(members) > 1 and abs(net) < abs(diff):
            return "ortho", "", "the family '%s' is %s net across %d brands (%s) -- part is a brand swap, the rest %s. Amir swaps the brands in Marg; the remainder is decided on the family." % (
                fam["key"], _qwd(net, 1).replace(" IN", " over").replace(" OUT", " short"), len(members), fam["text"], "is missing" if net < 0 else "is a purchase not entered")
        if diff > 0:
            return "ortho", "", "an orthotic with %s more on the shelf than Marg -- an unentered purchase or a clinic-billed sale not keyed; Amir corrects Marg to the shelf." % _qw(diff, pack)
        return "ortho", "", "an orthotic short %s; no other brand of the same article is over -- fitted in the clinic and not keyed, or missing. Darpan rechecks; then write off or pursue." % _qw(-diff, pack)
    # 8 -- nothing sold this financial year
    if not sold and not last_sale:
        if _is_ortho(d["item"]):
            return "dead", "E", DEAD_KIND["E"]
        if diff == 0:
            return "dead", "A", DEAD_KIND["A"]
        if ctx["bought_fy"]:
            return "dead", "C", DEAD_KIND["C"]
        if res not in (None, 0) or marg < 0:
            return "dead", "B", DEAD_KIND["B"]
        return "dead", "D", DEAD_KIND["D"]
    # 1 -- the figure cannot be real
    if marg < 0:
        return "recount", "", "Marg's own figure is negative (%d) -- a purchase or a wrong-item sale is missing in Marg; count again and check Marg" % marg
    if diff > 0 and diff >= max(2 * pack, 20) and diff >= max(1, abs(marg)) * 0.5:
        return "recount", "", "counted far above Marg (+%s, Marg %s) -- nobody has that much extra; an entry slip is likely" % (_qw(diff, pack), _qw(marg, pack))
    if pack > 1 and marg > 0 and cnt == (marg % pack) * pack + (marg // pack):
        return "recount", "", "strips and loose look swapped (Marg %d = %d strips %d tabs; counted %d)" % (marg, marg // pack, marg % pack, cnt)
    if pack > 1 and abs(diff) == pack:
        return "recount", "", "the gap is exactly one full strip -- a strip miscounted or one entry missed"
    # 2 -- box-sized, with a purchase of that size in the window
    box = 10 * pack
    nb = int(round(abs(diff) / float(box)))
    # 'about a box': within one strip, or 15% of a box, of a whole number of boxes
    # (AXIMAL 200: 28 strips 6 tabs short = 3 boxes less a fistful -- Darpan reports 3 boxes)
    if nb >= 1 and abs(abs(diff) - nb * box) <= max(pack, int(box * 0.15)):
        if ctx["max_purchase_q"] * pack >= abs(diff) - max(pack, int(box * 0.15)):
            return "bill", "", "the gap is about %d box%s of 10 strips and a purchase of that size sits in the window -- see the bill" % (nb, "" if nb == 1 else "es")
        return "recount", "", "the gap is about a whole box (%d strips) but no purchase of that size is on the server -- count again" % (abs(diff) // pack)
    # 3 -- Marg moved without a document
    if res not in (None, 0) and abs(res) >= max(2, pack):
        return "marg", "", "%s of Marg %s with no document on the server -- an adjustment, a correction or a late entry. %s" % (
            _qwd(res, pack), ctx.get("res_where") or ("since " + (ctx.get("res_from") or "the first export day")),
            "Amir looks up that span in Marg's item ledger before the shelf is blamed." if ctx.get("res_where") else "Look in Marg first.")
    # 6 -- over
    if diff > 0:
        return "over", "", "more on the shelf than Marg (+%s) -- a wrong-item sale or an unentered purchase; never a loss" % _qw(diff, pack)
    # 5 -- within the allowance
    allow = ctx["allowance"]
    if -diff <= allow:
        return "allowance", "", "short %s, within the allowance of %s for this item (%s sold, %d loose) -- expected" % (_qw(-diff, pack), _qw(allow, pack), _qw(sold, pack), loose)
    # 4 -- real shelf loss
    return "loss", "", "Marg agrees with the documents%s; the shelf is short %s (allowance %s) -- breakage, unbilled sale or theft" % (
        (" (" + ctx["res_note"] + ")") if ctx.get("res_note") else "", _qw(-diff, pack), _qw(allow, pack))


def _lane_actions(con, root_id):
    """The newest word per item on this family, from the append-only lane table."""
    out = {}
    _pad_ensure(con)
    for r in con.execute("SELECT item, action, note, by_user, at FROM stock_diff_lane WHERE count_id=? ORDER BY id", (root_id,)):
        if r[1] == "OPEN":
            out.pop(r[0], None)          # reopened: the line has no word again (the history stays in the table)
            continue
        out[r[0]] = dict(action=r[1], label=LANE_ACTION_LABEL.get(r[1], r[1]), note=r[2] or "", by=r[3] or "", at=r[4],
                         at_text=_r_stamp(r[4]) + " IST")
    return out


# ---------------------------------------------------------------------------
# S299 TRY TO MATCH -- was the wrong item billed? (S235 T5, the 09-Sep workbook's
# sheet of that name, now a screen.) The engine proposes, the owner answers yes or
# no per pair, and it never applies itself. A YES takes the swapped units off both
# lines -- the short line and the extra line -- so the loss, the desk and Darpan's
# list all read the remainder; the count's own figures are never touched.
# ---------------------------------------------------------------------------
MATCH_SCHEMA = """
CREATE TABLE IF NOT EXISTS stock_match (
  id         INTEGER PRIMARY KEY,         -- S299: the owner's answer on a proposed swap, append-only
  count_id   INTEGER NOT NULL,            -- the ROOT count
  short_item TEXT NOT NULL,
  over_item  TEXT NOT NULL,
  qty        INTEGER NOT NULL,            -- units, as proposed when he answered
  answer     TEXT NOT NULL,               -- YES | NO | OPEN (OPEN clears the answer)
  note       TEXT,
  by_user    TEXT,
  at         TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_stock_match ON stock_match(count_id, short_item, over_item);
"""

MATCH_SIZES = ("XS", "S", "M", "L", "XL", "XXL", "XXXL")
_MATCH_SIZE_ALIAS = {"XXX": "XXXL", "SMALL": "S", "MEDIUM": "M", "LARGE": "L", "UNIVERSAL": "UNI"}
_MATCH_SIDE = ("LF", "RT", "LEFT", "RIGHT", "LT")
_MATCH_CLIPPED = ("UNISO", "ELAST", "ELA", "LYCRA", "CONT", "GRAY", "GREY")


def _match_ensure(con):
    con.executescript(MATCH_SCHEMA)


def _match_type_size(item):
    """(product type, size) of an orthotic: brand, side and filler words out, the size
    kept apart. TYNOR WRIST SPLINT LF M ELAS and ... RT M ELAST are one type, size M."""
    u = " " + _re221.sub(r"[^A-Z0-9]+", " ", (item or "").upper()) + " "
    u = u.replace(" L S ", " LS ")                      # L S BELT is the LS belt, not sizes L and S
    toks = [t for t in u.split() if t]
    size, keep = "", []
    for t in toks:
        t2 = _MATCH_SIZE_ALIAS.get(t, t)
        if t2 in MATCH_SIZES:
            size = size or t2
            continue
        if t in _BRAND_WORDS or t in _MATCH_SIDE or t in _MATCH_CLIPPED or t.isdigit():
            continue
        keep.append(t)
    return " ".join(keep), size


def _match_close(s1, s2):
    """0 same size, 1 one size apart, 2 sizes differ (or unknown)."""
    if s1 == s2:
        return 0
    if s1 in MATCH_SIZES and s2 in MATCH_SIZES and abs(MATCH_SIZES.index(s1) - MATCH_SIZES.index(s2)) == 1:
        return 1
    return 2


MATCH_CLOSE_TEXT = {0: "same size", 1: "one size apart", 2: "sizes differ", 9: "same salt"}


def _match_rate(x):
    """Paise per unit of a line, from the line's own value -- the rate the loss uses."""
    try:
        return int(round(abs(int(x["mrp_p"])) / float(abs(int(x["diff"]))))) if x.get("mrp_p") is not None and x.get("diff") else None
    except (TypeError, ValueError, ZeroDivisionError):
        return None


def _match_proposals(diffs, pairs, words):
    """The pairs to put to the owner, count-day figures only (so they never reshuffle):
    orthotics by product type, then the nearest size; medicines by the identical Marg
    salt (D385). Never a consumable, never a line below zero in Marg, never a line he has
    parked (kept elsewhere is not a swap). Greedy: the closest pair takes its units first."""
    ok = lambda x: ((x.get("marg") or 0) >= 0 and x["lane"] not in ("consume", "dead")      # noqa: E731
                    and not x.get("consumable") and (words.get(x["item"]) or {}).get("action") != "PARKED")
    out = []

    def allocate(kind, group, shorts, overs, rank_of):
        rem = {x["item"]: -int(x["diff"]) for x in shorts}
        rem.update({x["item"]: int(x["diff"]) for x in overs})
        cand = []
        for s in shorts:
            for o in overs:
                rs, ro = _match_rate(s), _match_rate(o)
                cand.append((rank_of(s, o), abs((rs or 0) - (ro or 0)), s["item"], o["item"], s, o, rs, ro))
        cand.sort(key=lambda c: c[:4])
        for rank, _gap, _si, _oi, s, o, rs, ro in cand:
            q = min(rem[s["item"]], rem[o["item"]])
            if q <= 0:
                continue
            rem[s["item"]] -= q; rem[o["item"]] -= q
            out.append(dict(kind=kind, family=group, short=s["item"], over=o["item"], qty=q,
                            short_pack=s["pack"], over_pack=o["pack"], rate_left_p=rs, rate_billed_p=ro,
                            gap_p=(None if rs is None or ro is None else ro - rs), close=rank,
                            close_text=MATCH_CLOSE_TEXT[rank]))

    groups = {}
    for x in diffs:
        if x["diff"] and ok(x) and (x["lane"] == "ortho" or _is_orthotic(x["item"])):
            groups.setdefault(_match_type_size(x["item"])[0], []).append(x)
    for g in sorted(groups):
        xs = groups[g]
        sh = [x for x in xs if x["diff"] < 0]; ov = [x for x in xs if x["diff"] > 0]
        if sh and ov:
            label = " ".join(w if len(w) <= 2 else w.lower() for w in g.split())
            allocate("ortho", label[:1].upper() + label[1:], sh, ov,
                     lambda s, o: _match_close(_match_type_size(s["item"])[1], _match_type_size(o["item"])[1]))
    by = {x["item"]: x for x in diffs}
    for p in sorted(pairs or [], key=lambda p: p["salt"]):
        sh = [by[m["item"]] for m in p.get("short") or [] if m["item"] in by and ok(by[m["item"]]) and not _is_orthotic(m["item"])]
        ov = [by[m["item"]] for m in p.get("over") or [] if m["item"] in by and ok(by[m["item"]]) and not _is_orthotic(m["item"])]
        if sh and ov:
            allocate("med", p["salt"], sh, ov, lambda s, o: 9)
    return out


def _match_answers(con, root_id):
    """(short, over) -> newest answer row; OPEN clears it."""
    _match_ensure(con)
    out = {}
    for r in con.execute("SELECT short_item, over_item, qty, answer, note, by_user, at FROM stock_match "
                         "WHERE count_id=? ORDER BY id", (root_id,)):
        k = (r[0], r[1])
        if r[3] == "OPEN":
            out.pop(k, None)
            continue
        out[k] = dict(answer=r[3], qty=r[2], note=r[4] or "", by=r[5] or "", at=r[6])
    return out


def _match_apply(con, root_id, diffs, pairs, words):
    """Proposals + answers onto the lines. A YES takes its units off both lines (diff and
    value scale with it); a line wholly explained by confirmed swaps and carrying no word
    of the owner's reads 'swap confirmed -- no loss'. Returns the proposals."""
    props = _match_proposals(diffs, pairs, words)
    ans = _match_answers(con, root_id)
    by = {x["item"]: x for x in diffs}
    for p in props:
        a = ans.get((p["short"], p["over"]))
        p["answer"] = (a or {}).get("answer")
        p["answered_by"] = (a or {}).get("by", ""); p["answered_at"] = (a or {}).get("at", "")
        p["note"] = (a or {}).get("note", "")
        p["words"] = bool(words.get(p["short"])) and bool(words.get(p["over"]))
        p["settled"] = bool(p["answer"]) or p["words"]
        if p["answer"] != "YES":
            continue
        for item, sign, other in ((p["short"], 1, p["over"]), (p["over"], -1, p["short"])):
            x = by.get(item)
            if not x:
                continue
            x.setdefault("diff_count_day", x["diff"]); x.setdefault("mrp_p_count_day", x.get("mrp_p")); x.setdefault("cost_p_count_day", x.get("cost_p"))
            x["swapped"] = int(x.get("swapped") or 0) + p["qty"]
            x.setdefault("swap_with", []).append(other)
    for x in diffs:
        if not x.get("swapped"):
            continue
        d0 = int(x["diff_count_day"]); n = min(abs(d0), int(x["swapped"]))
        rem = d0 + n if d0 < 0 else d0 - n
        f = (abs(rem) / float(abs(d0))) if d0 else 0.0
        x["diff"] = rem
        x["mrp_p"] = None if x["mrp_p_count_day"] is None else int(round(x["mrp_p_count_day"] * f))
        x["cost_p"] = None if x["cost_p_count_day"] is None else int(round(x["cost_p_count_day"] * f))
        if rem == 0 and not x.get("word"):
            x["word"] = dict(action="EXPLAINED", label="swap confirmed -- no loss", note="swapped with " + ", ".join(x["swap_with"]),
                             by="", at="", swap=True)
    return props


def _swap_moved(x):
    """S299: units confirmed swaps moved on this line -- never more than the count-day gap."""
    d0 = int(x.get("diff_count_day", x["diff"]) or 0)
    return min(abs(d0), int(x.get("swapped") or 0))


def _marg_after_swap(x):
    """S299: Marg's figure once this line's swap vouchers are keyed -- down on a short line,
    up on an extra one. What is left of the line is corrected from here to the shelf."""
    d0 = int(x.get("diff_count_day", x["diff"]) or 0)
    n = _swap_moved(x)
    return int(x["marg"]) - n if d0 < 0 else int(x["marg"]) + n


def _swap_vouchers(d):
    """S299 -- the owner, 17-Sep-2026: every confirmed swap becomes Marg vouchers straight away.
    STOCK ISSUE on the item that is short (it left the shelf, Marg still holds it), STOCK RECEIVE
    on the item that is extra (it was billed, the shelf still holds it), for the swapped quantity,
    reason 'swap confirmed'. Nothing waits for the rest of the line."""
    by = {x["item"]: x for x in d.get("differences") or []}
    used, out = {}, []
    for p in d.get("matches") or []:
        if p.get("answer") != "YES":
            continue
        for item, kind, other in ((p["short"], "ISSUE", p["over"]), (p["over"], "RECEIVE", p["short"])):
            x = by.get(item)
            if not x:
                continue
            d0 = int(x.get("diff_count_day", x["diff"]) or 0)
            if (d0 < 0) != (kind == "ISSUE"):
                continue
            done = used.get(item, 0)
            q = min(int(p["qty"] or 0), abs(d0) - done)
            if q <= 0:
                continue
            before = int(x["marg"]) - done if kind == "ISSUE" else int(x["marg"]) + done
            used[item] = done + q
            out.append(dict(voucher=kind, voucher_text=("STOCK ISSUE" if kind == "ISSUE" else "STOCK RECEIVE"),
                            item=item, packing=x.get("packing") or "", pack=int(x.get("pack") or 1), kind=p["kind"],
                            qty=q, marg=before, after=(before - q if kind == "ISSUE" else before + q),
                            change=(-q if kind == "ISSUE" else q), with_item=other, reason="swap confirmed",
                            note=(("left the shelf, billed as " if kind == "ISSUE" else "billed in place of ") + other),
                            by=p.get("answered_by") or "", at=p.get("answered_at") or ""))
    return out


def _word_vouchers(d):
    """S299: the lines the owner has decided that still move Marg once the swap lines are keyed
    (written off, pursued, explained, a Marg fix) -- from Marg-after-swap to the shelf. A line a
    swap has wholly settled is not here (its swap lines are), nor a line with nothing left to move."""
    out = []
    for x in d.get("differences") or []:
        w = x.get("word")
        if not w or w.get("swap") or w.get("action") not in ("WRITE_OFF", "EXPLAINED", "MARG_FIX", "RECOVER"):
            continue
        rem = int(x["diff"] or 0)
        if not rem:
            continue
        out.append(dict(x, marg_from=_marg_after_swap(x), change=rem, voucher=("ISSUE" if rem < 0 else "RECEIVE"),
                        voucher_text=("STOCK ISSUE" if rem < 0 else "STOCK RECEIVE")))
    return out


def _cleanup_rows(d):
    """S299: the rows of AMIR'S MARG CLEANUP LIST -- the confirmed swaps first, then every decided
    line. A line with a swap and a remainder has two rows; keyed in order they end at the shelf."""
    rows = []
    for v in _swap_vouchers(d):
        rows.append([v["item"], v["packing"], v["voucher_text"], v["marg"], v["after"], v["change"],
                     "swap confirmed -- " + v["note"],
                     "Stock count #%d of %s: swap confirmed -- %s" % (d["count_id"], d["day"], v["note"]),
                     (_r_stamp(v["at"]) + " IST") if v["at"] else ""])
    for x in _word_vouchers(d):
        w = x["word"]
        rows.append([x["item"], x["packing"], x["voucher_text"], x["marg_from"], x["counted"], x["change"],
                     "%s%s" % (w["label"], (" -- " + w["note"]) if w.get("note") else ""),
                     "Stock count #%d of %s: %s" % (d["count_id"], d["day"], x.get("why") or ""),
                     w.get("at_text") or ""])
    return rows


def _pad_report_data(con, root_id):
    """THE REPORT, composed here and nowhere else (D349): the family's header,
    the frozen readiness lines, each part's seal, the mismatch, every difference
    in its LANE with a reason and the owner's word, the cleanup lane, the
    not-counted with the value sitting unchecked, the matched, the rows sent back."""
    _root, fam, R = _pad_family(con, root_id)
    if R is None:
        return None
    _f_ensure(con)
    _pad_ensure(con)
    st = _stock_settings(con)
    q = ",".join("?" * len(fam))
    ans = _pad_answers_by_item(con, fam)
    cause, dec = {}, {}
    for r in con.execute("SELECT id, item, cause, cause_note, count_id FROM stock_diff WHERE count_id IN (%s) "
                         "ORDER BY count_id, id" % q, tuple(fam)):
        cause[r[1]] = dict(cause=r[2], label=CAUSE_LABEL.get(r[2], r[2]), note=r[3] or "", diff_id=r[0])
    ids = [v["diff_id"] for v in cause.values()]
    for did, d in _f_latest(con, "stock_diff_decision", ids,
                            ("decision", "recover_from", "recover_p", "recovery_state", "note", "decided_by", "decided_at")).items():
        for item, v in cause.items():
            if v["diff_id"] == did:
                dec[item] = dict(d, label=DECISION_LABEL.get(d["decision"], d["decision"]))
    upto = _dmy_to_iso(R["as_on"]) or (R.get("when_iso") or "")[:10]
    since = _fy_start(upto) or upto
    sales = _sales_since(con, since, upto)
    purch = _purchases_since(con, since, upto)
    _whole_units_load(con)                                    # S437: the whole-unit items into qty_words before any quantity is worded
    salts = _salts_less_fixes(con)                            # S436 (3.3): an item whose salt is on the open salt-fix list pairs with nothing
    words = _lane_actions(con, _root)
    packs = {}
    for r in con.execute("SELECT item, pack_size, qty FROM stock_snapshot WHERE as_on=?", (R["as_on"],)):
        packs[r[0]] = (int(r[1] or 1), int(r[2] or 0))
    # S228 THREE-WAY: the shelf, Marg and our own system, and WHICH of the two
    # pushes the count's own figures actually came from.
    _tw = _three_way(con, R["as_on"], {k: v[0] for k, v in packs.items()})
    _ours = _tw["ours"]
    # THE ORTHOTICS FAMILIES -- every orthotic in the shop (differing, matched or uncounted) by family
    families = {}
    _dm = {d_[0]: dict(item=d_[0], marg=d_[3], counted=d_[4], diff=(d_[4] or 0) - (d_[3] or 0)) for d_ in R["differences"]}
    _mt = {m[0]: m for m in R["matched"]}
    for r in con.execute("SELECT item, pack_size, qty FROM stock_snapshot WHERE as_on=?", (R["as_on"],)):
        it = r[0]
        if not _is_orthotic(it):
            continue
        k = _ortho_family(it)
        f = families.setdefault(k, dict(key=k, members=[], net=0, short=0, over=0, counted_n=0))
        if it in _dm:
            dd = _dm[it]; diff = int(dd["diff"]); st_ = "diff"
            marg_, cnt_ = int(dd["marg"]), int(dd["counted"])
        elif it in _mt:
            diff = 0; st_ = "match"; marg_ = cnt_ = int(_mt[it][3])
        else:
            diff = 0; st_ = "uncounted"; marg_ = int(r[2] or 0); cnt_ = None
        f["members"].append(dict(item=it, marg=marg_, counted=cnt_, diff=diff, state=st_))
        f["net"] += diff
        if diff < 0: f["short"] += -diff
        if diff > 0: f["over"] += diff
        if st_ != "uncounted": f["counted_n"] += 1
    for f in families.values():
        f["members"].sort(key=lambda m: (m["diff"], m["item"]))
        f["text"] = ", ".join("%s %s" % (m["item"], ("short %d" % -m["diff"]) if m["diff"] < 0 else (("over %d" % m["diff"]) if m["diff"] > 0 else ("= Marg" if m["state"] == "match" else "not counted"))) for m in f["members"])
        f["verdict"] = ("brand swap -- Amir swaps the figures in Marg, nothing lost" if (len(f["members"]) > 1 and f["net"] == 0 and (f["short"] or f["over"]))
                        else ("part swap, %s short net" % f["net"] if (len(f["members"]) > 1 and f["net"] < 0 and f["over"])
                        else ("part swap, %s over net" % f["net"] if (len(f["members"]) > 1 and f["net"] > 0 and f["short"])
                        else ("short %d -- fitted and not keyed, or missing" % -f["net"] if f["net"] < 0
                        else ("over %d -- unentered purchase or a clinic-billed sale not keyed" % f["net"] if f["net"] > 0
                        else "all agree")))))

    def ctx_for(item, pack, need_residue):
        sk = _sale_key(item)
        s = sales.get(sk) or sales.get(item) or [0, 0, ""]
        p = purch.get(_pad_norm(item)) or [0, "", 0.0]
        up, usrc = _price_p(con, item, st)
        res, res_from, res_where, res_note, lookups = None, None, None, None, []
        if need_residue:
            try:
                life = _item_life(con, item, pack, since, upto)
                dd = life.get("detector")
                if dd:
                    res, res_from = dd["residue"], dd["from_text"]
                    lookups = dd.get("lookups") or []
                    opn = [x for x in dd.get("spans") or [] if x.get("lookup")]
                    if opn:
                        res_where = "between %s and %s" % (opn[0]["from_text"], opn[-1]["to_text"]) if len(opn) == 1 else "in %d spans between %s and %s" % (len(opn), opn[0]["from_text"], opn[-1]["to_text"])
                    ex = [x for x in dd.get("spans") or [] if x.get("explained")]
                    if ex and not res:
                        bills_ = sorted({b_["bill_no"] for x in ex for b_ in x["explained"]["bills"]})
                        if bills_ and dd.get("explained_units"):
                            res_note = "its %s move is %s keyed after an export" % (_qwd(dd["explained_units"], pack), ", ".join("bill %s" % b_ for b_ in bills_))
                        elif bills_:
                            res_note = "%s was keyed after an export day and shows in the next -- same entry, net zero" % ", ".join("bill %s" % b_ for b_ in bills_)
                        else:
                            res_note = "an entry made and reversed in Marg, net zero"
            except Exception:                                 # noqa: BLE001
                res = None
        return dict(sold=s[0], loose=s[1], last_sale=s[2], bought_fy=bool(p[0]), last_purchase=p[1],
                    max_purchase_q=p[2], unit_p=up, price_source=usrc, residue=res, res_from=res_from, res_where=res_where, res_note=res_note, lookups=lookups,
                    consumable=_is_consumable(item, st), family=families.get(_ortho_family(item)) if _is_orthotic(item) else None,
                    allowance=_allowance_units(s[0], s[1], pack, up, st), salt=salts.get(_pad_norm(item), ""))

    diffs = []
    for d_ in R["differences"]:
        item, packing, ps, marg, counted, cost_p, mrp_p = d_[:7]
        d = dict(item=item, packing=packing or "", pack=int(ps or 1), marg=marg, counted=counted,
                 diff=counted - marg, cost_p=cost_p, mrp_p=mrp_p, mrp_source=(d_[7] if len(d_) > 7 else None),
                 answer=ans.get(item), cause=cause.get(item), decision=dec.get(item), word=words.get(item),
                 ours=(_ours.get(item) if item in _ours else None),
                 ours_gap=((int(_ours[item]) - int(marg)) if item in _ours else None),
                 life="/finance/stock/api/pad/item/%d/%s" % (_root, item))
        d["major"] = _pad_major(d, st["major_p"])
        c = ctx_for(item, d["pack"], need_residue=True)
        lane, kind, why = _lane_of(d, c)
        d.update(lane=lane, lane_title=LANE_TITLE[lane], kind=kind, why=why, allowance=c["allowance"],
                 sold_fy=c["sold"], loose_fy=c["loose"], last_sale=c["last_sale"], bought_fy=c["bought_fy"],
                 last_purchase=c["last_purchase"], residue=c["residue"], salt=c["salt"], lookups=c.get("lookups") or [],
                 consumable=bool(c.get("consumable")), family=(c["family"]["key"] if c.get("family") else None),
                 family_verdict=(c["family"]["verdict"] if c.get("family") else None),
                 needs_owner=(lane == "dead" and kind == "B" and not d["word"]))
        diffs.append(d)
    diffs.sort(key=lambda d: (d["mrp_p"] is None, -abs(d["mrp_p"] or 0), d["cost_p"] is None,
                              -abs(d["cost_p"] or 0), -abs(d["diff"])))
    # identical-salt swap PROPOSALS (D385): the same Marg salt entry, character for character;
    # one short, one over; shown, never netted silently
    by_salt = {}
    for d in diffs:
        if d["salt"] and d["lane"] not in ("dead",):
            by_salt.setdefault(d["salt"], []).append(d)
    pairs = []
    for salt, ds in by_salt.items():
        shorts = [d for d in ds if d["diff"] < 0]; overs = [d for d in ds if d["diff"] > 0]
        if shorts and overs:
            pairs.append(dict(salt=salt, short=[dict(item=d["item"], diff=d["diff"], pack=d["pack"]) for d in shorts],
                              over=[dict(item=d["item"], diff=d["diff"], pack=d["pack"]) for d in overs],
                              net=sum(d["diff"] for d in ds)))
            for d in ds:
                d["salt_pair"] = salt
    matches = _match_apply(con, _root, diffs, pairs, words)   # S299 TRY TO MATCH: his Yes takes the units off both lines
    if LOSS_PILES_OK:
        _lp.apply_fixes(con, _root, diffs)                    # S418: the shelf layer -- Accept back (= Marg's figure) and Darpan's recount, at read time
    # the cleanup lane also names the MATCHED items nobody sold (sitting dead)
    dead_matched = []
    for m in R["matched"]:
        item, packing, ps, qty = m[0], m[1] or "", int(m[2] or 1), m[3]
        c = ctx_for(item, ps, need_residue=False)
        if not c["sold"] and not c["last_sale"] and qty != 0:
            up, usrc = c["unit_p"], c["price_source"]
            cp_ = _rate_p(con, item)
            dead_matched.append(dict(item=item, packing=packing, pack=ps, marg=qty, counted=qty, diff=0,
                                     kind=("E" if _is_ortho(item) else "A"), why=DEAD_KIND["E" if _is_ortho(item) else "A"],
                                     mrp_p=(None if up is None else up * qty), mrp_source=usrc, bought_fy=c["bought_fy"],
                                     cost_p=(None if cp_ is None else cp_ * qty),
                                     last_purchase=c["last_purchase"], word=words.get(item)))
    # the owner, 06-Sep-2026: "first candidate for write off, for my eyes after Darpan and Amir confirm" --
    # the ones with stock (value) first; Marg 0 lines are not on this list at all
    dead_matched.sort(key=lambda x: (-(x["cost_p"] or x["mrp_p"] or 0), x["item"]))
    # lane totals
    lanes = []
    for key, title, blurb in LANES:
        ds = [d for d in diffs if d["lane"] == key] if key != "salt" else []
        lanes.append(dict(key=key, title=title, blurb=blurb, lines=len(ds),
                          short_units=sum(-d["diff"] for d in ds if d["diff"] < 0),
                          over_units=sum(d["diff"] for d in ds if d["diff"] > 0),
                          short_p=sum(-int(d["mrp_p"]) for d in ds if d["mrp_p"] is not None and d["mrp_p"] < 0),
                          over_p=sum(int(d["mrp_p"]) for d in ds if d["mrp_p"] is not None and d["mrp_p"] > 0),
                          unpriced=sum(1 for d in ds if d["mrp_p"] is None),
                          decided=sum(1 for d in ds if d["word"]),
                          major=sum(1 for d in ds if d["major"]),
                          pairs=(len(pairs) if key == "salt" else 0),
                          dead_matched=(len(dead_matched) if key == "dead" else 0)))
    # the owner's running totals: written off / to pursue / parked / open (at MRP, shortages)
    tot = dict(written_off_p=0, pursue_p=0, parked_p=0, open_p=0, written_off=0, pursue=0, parked=0, open=0,
               explained=0, recount=0, bill=0, marg_fix=0)
    for d in diffs:
        loss = -int(d["mrp_p"]) if (d["mrp_p"] is not None and d["mrp_p"] < 0) else 0
        w = (d["word"] or {}).get("action")
        if w == "WRITE_OFF":
            tot["written_off_p"] += loss; tot["written_off"] += 1
        elif w == "RECOVER":
            tot["pursue_p"] += loss; tot["pursue"] += 1
        elif w == "PARKED":
            tot["parked_p"] += loss; tot["parked"] += 1
        elif w == "EXPLAINED":
            tot["explained"] += 1
        elif w == "RECOUNT":
            tot["recount"] += 1; tot["open_p"] += loss; tot["open"] += 1
        elif w == "VERIFY_BILL":
            tot["bill"] += 1; tot["open_p"] += loss; tot["open"] += 1
        elif w == "MARG_FIX":
            tot["marg_fix"] += 1
        else:
            tot["open_p"] += loss; tot["open"] += 1
    snapq = {k: v[1] for k, v in packs.items()}
    notc, unchecked_p, unchecked_unpriced = [], 0, 0
    for (item, packing, ps) in R["not_counted_rows"]:
        qn = snapq.get(item, 0)
        v, vs = _price_value_p(con, item, qn, st)
        if v is None:
            unchecked_unpriced += 1
        else:
            unchecked_p += abs(int(v))
        notc.append(dict(item=item, packing=packing or "", pack=int(ps or 1), marg=qn, mrp_p=v, mrp_source=vs))
    notc.sort(key=lambda d: (d["mrp_p"] is None, -abs(d["mrp_p"] or 0), -abs(d["marg"])))
    seals = []
    for c in fam:
        f = con.execute("SELECT finding_no, sealed_at, seal_md5 FROM stock_finding WHERE count_id=?", (c,)).fetchone()
        live = _f_seal_md5(con, c) if f else None
        seals.append(dict(count_id=c, finding_no=(f[0] if f else ""), sealed_at=(f[1] if f else None),
                          sealed_text=(_r_stamp(f[1]) + " IST") if f else "not sealed", seal=(f[2] if f else ""),
                          seal_ok=(bool(f) and live == f[2])))
    who = con.execute("SELECT DISTINCT submitted_by FROM stock_count WHERE id IN (%s)" % q, tuple(fam)).fetchall()
    return dict(count_id=_root, parts=len(fam) - 1, family=fam, when=R["when"], when_iso=R.get("when_iso"),
                day=R.get("day"), counted_by=R["counted_by"], entered_by=R["entered_by"],
                submitted_by=", ".join(sorted(w[0] for w in who if w[0])), bill_no=R["bill_no"],
                bill_date=R["bill_date"], bill_date_text=_r_dmy(R["bill_date"]), as_on=R["as_on"],
                as_on_note=R.get("as_on_note", ""), readiness_lines=R.get("readiness_lines") or [],
                seals=seals, seal_ok=all(s["seal_ok"] for s in seals), closed=R.get("closed"),
                items_in_shop=R["items_in_shop"], counted=R["counted"], agreed=R["agreed"],
                differed=R["differed"], not_counted=R["not_counted"], sent_back=R["sent_back"],
                explained=len(ans), mismatch=R["mismatch"], basis="MRP", settings=st,
                fy_from=since, fy_from_text=_r_dmy(since), upto=upto, upto_text=_r_dmy(upto),
                major=sum(1 for d in diffs if d["major"]), differences=diffs, lanes=lanes, pairs=pairs, matches=matches,
                dead_matched=dead_matched, needs_owner=[d["item"] for d in diffs if d["needs_owner"]],
                ortho_families=sorted(families.values(), key=lambda f: (-(f["short"] + f["over"]), -len(f["members"]), f["key"])),
                marg_answers=_marg_answers(con, _root), marg_answer_url="/finance/stock/api/pad/marg_answer/%d" % _root,
                totals=tot, actions=list(LANE_ACTIONS), action_labels=LANE_ACTION_LABEL, dead_kinds=DEAD_KIND,
                not_counted_rows=notc, unchecked_p=unchecked_p, unchecked_unpriced=unchecked_unpriced,
                matched=[dict(item=m[0], packing=m[1] or "", pack=int(m[2] or 1), qty=m[3],
                             ours=(_ours.get(m[0]) if m[0] in _ours else None),
                             ours_gap=((int(_ours[m[0]]) - int(m[3])) if m[0] in _ours else None))
                         for m in R["matched"]],
                three_way=_tw,
                fixes=[dict(row=f[0], written=f[1], figure=f[2], why=f[3]) for f in R["fixes"]],
                sheets=_pad_sheets(con, _root, fam),
                links=dict(final_sheet="/finance/stock/api/pad/followup/%d.xlsx" % _root,
                           diffs_pdf="/finance/stock/api/pad/diffs/%d.pdf" % _root,
                           mismatch="/finance/stock/api/pad/mismatch/%d" % _root,
                           finding="/finance/stock/page/finding?count=%d" % _root,
                           cleanup="/finance/stock/api/pad/cleanup/%d.xlsx" % _root,
                           amir="/finance/stock/api/pad/amir/%d.xlsx" % _root,
                           audit="/finance/stock/api/pad/audit.xlsx",
                           lookups="/finance/stock/api/pad/lookups/%d.xlsx" % _root,
                           ortho="/finance/stock/api/pad/ortho/%d.xlsx" % _root,
                           amir_page="/finance/stock/page/amir?count=%d" % _root,
                           loss_page="/finance/stock/page/loss?count=%d" % _root,
                           statement="/finance/stock/page/statement?count=%d" % _root,   # S431
                           hub_page="/finance/stock/page/hub?count=%d" % _root))


@bp.route("/api/pad/decide", methods=["POST"])
def api_pad_decide():
    """THE OWNER'S WORD, in bulk or one line: {count_id, items:[...], action, note}.
    WRITE_OFF / RECOVER / EXPLAINED also land on the S221 decision layer of the
    item's newest difference, so the finding page and the report agree. The
    checker only (D-a); append-only, a change of mind is a new row."""
    u, err = _require("checker")
    if err:
        return err
    if not _may_decide(u):
        return jsonify(ok=False, error="forbidden", message="Only the doctor decides a line."), 403
    b = request.get_json(silent=True) or {}
    try:
        cid = int(b.get("count_id") or 0)
    except (TypeError, ValueError):
        cid = 0
    action = str(b.get("action") or "").upper().strip()
    items = [str(x).strip() for x in (b.get("items") or []) if str(x).strip()]
    note = (b.get("note") or "").strip()[:200]
    if not cid or action not in LANE_ACTIONS or not items:
        return jsonify(ok=False, error="bad_request", message="count, action and at least one item are needed."), 400
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    root_id, fam, R = _pad_family(con, cid)
    if R is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    q = ",".join("?" * len(fam))
    ts = now_iso(); who = (u or {}).get("user") or ""
    n = 0
    for item in items[:500]:
        con.execute("INSERT INTO stock_diff_lane (count_id, item, action, note, by_user, at) VALUES (?,?,?,?,?,?)",
                    (root_id, item, action, note or None, who, ts))
        n += 1
        if action in DECISIONS:
            d = con.execute("SELECT id FROM stock_diff WHERE item=? AND count_id IN (%s) ORDER BY count_id DESC, id DESC LIMIT 1"
                            % q, (item,) + tuple(fam)).fetchone()
            if d:
                con.execute("INSERT INTO stock_diff_decision (diff_id, decision, recover_from, recover_p, recovery_state, "
                            "note, decided_by, decided_at) VALUES (?,?,?,?,?,?,?,?)",
                            (int(d[0]), action, None, None, ("open" if action == "RECOVER" else "none"), note or None, who, ts))
    con.commit()
    return jsonify(ok=True, count_id=root_id, action=action, label=LANE_ACTION_LABEL.get(action, action), items=n)


@bp.route("/api/claim/<int:claim_id>/settle", methods=["POST"])
def api_claim_settle(claim_id):
    """S312 (D471).  THE OWNER SETTLES A CLAIM -- and only he does.

    His own rule on the hub: "His answer is evidence; your tap decides."  So
    Darpan's door can carry a claim from open to contacted and no further, and
    this one is the only door that reaches 'settled'.  Body: {outcome, note}.
    """
    u, err = _require("checker")
    if err:
        return err
    if not _may_decide(u):
        return jsonify(ok=False, error="forbidden", message="Only the doctor settles a claim."), 403
    if not CLAIM_QUEUE_OK:
        return jsonify(ok=False, error="unavailable", message="The claim queue is not loaded."), 503
    b = request.get_json(silent=True) or {}
    outcome = str(b.get("outcome") or "").strip()
    note = str(b.get("note") or "").strip()[:300]
    con = _db()
    ensure_schema(con)
    ok, msg = _cq.settle(con, int(claim_id), outcome, note, (u or {}).get("user") or "")
    if not ok:
        return jsonify(ok=False, error="bad_request", message=msg), 400
    con.commit()
    return jsonify(ok=True, id=int(claim_id), outcome=outcome,
                   label=_cq.OUTCOMES.get(outcome, outcome), message="Settled.")


@bp.route("/page/sections")
def page_sections():
    """S313 (F-528).  THE SECTION MAP -- the owner's page, and read-only to the
    estate.  It exists to be looked at and corrected long before anything
    depends on it: a monthly orthotics round is a promise that these lines were
    counted and those were not, and today four different rules in this codebase
    would name four different sets of lines."""
    from flask import Response, redirect                    # noqa: PLC0415
    u, err = _require("checker")
    if err:
        return err
    if not _may_decide(u):
        return redirect("/finance/stock/page/count", code=302)
    if not SECTION_MAP_OK or not os.path.exists(PAGE_SECTIONS):
        return jsonify(ok=False, error="unavailable", message="The section map is not loaded."), 503
    html = open(PAGE_SECTIONS, encoding="utf-8").read()
    return Response(html, mimetype="text/html",
                    headers={"Cache-Control": "no-store"})


@bp.route("/api/sections")
def api_sections():
    """Seed anything not yet classified, then hand back every row with what
    each of the four rules says about it.  Seeding is insert-only and never
    overwrites the owner's word, so this is safe to call on every load."""
    u, err = _require("checker")
    if err:
        return err
    if not _may_decide(u):
        return jsonify(ok=False, error="forbidden", message="This page is the owner's."), 403
    if not SECTION_MAP_OK:
        return jsonify(ok=False, error="unavailable", message="The section map is not loaded."), 503
    con = _db()
    ensure_schema(con)
    added = kept = 0
    try:
        added, kept = _sm.seed(con, None, (u or {}).get("user") or "seed")
        con.commit()
    except Exception:                                      # noqa: BLE001
        pass
    only = str(request.args.get("disputed") or "").strip() in ("1", "yes", "true")
    rows = _sm.rows(con, only_disputed=only)
    return jsonify(ok=True, sections=list(_sm.SECTIONS), rows=rows,
                   summary=_sm.summary(con), added=added, kept=kept,
                   disputed=sum(1 for r in _sm.rows(con, only_disputed=True, limit=10000)),
                   list_version=_sm.LIST_VERSION)


@bp.route("/api/sections/set", methods=["POST"])
def api_sections_set():
    """The owner's tap: {item, section}.  His word becomes source='owner' and a
    later re-seed never touches it; what the seed had said is kept beside it, so
    the disagreement stays visible instead of being tidied away."""
    u, err = _require("checker")
    if err:
        return err
    if not _may_decide(u):
        return jsonify(ok=False, error="forbidden", message="Only the doctor sets a section."), 403
    if not SECTION_MAP_OK:
        return jsonify(ok=False, error="unavailable", message="The section map is not loaded."), 503
    b = request.get_json(silent=True) or {}
    con = _db()
    ensure_schema(con)
    ok, msg = _sm.set_section(con, str(b.get("item") or ""), str(b.get("section") or ""),
                              (u or {}).get("user") or "")
    if not ok:
        return jsonify(ok=False, error="bad_request", message=msg), 400
    con.commit()
    return jsonify(ok=True, message=msg)


def _xlsx_rows(title, note, heads, rows, widths):
    """A one-sheet workbook through padwriter's stdlib writer."""
    import padwriter                                          # noqa: PLC0415
    sh = padwriter.Sheet()
    sh.text(1, 0, title, padwriter.TITLE)
    sh.text(2, 0, note, padwriter.NOTE)
    for i, h in enumerate(heads):
        sh.text(4, i, h, padwriter.HEADER)
    r = 5
    for row in rows:
        for i, v in enumerate(row):
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                sh.num(r, i, v, padwriter.BOX)
            else:
                sh.text(r, i, "" if v is None else str(v), padwriter.BOX)
        r += 1
    sh.widths = widths
    sh.freeze = "A5"
    return padwriter.workbook_bytes(sh, name="LIST")


@bp.route("/api/pad/cleanup/<int:cid>.xlsx")
def api_pad_cleanup(cid):
    """AMIR'S MARG CLEANUP LIST: every line the owner has decided -- item, Marg's
    figure, the new figure, the reason text -- so the vouchers are keyed once."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    d = _pad_report_data(con, cid)
    if d is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    rows = _cleanup_rows(d)                                     # S299: confirmed swaps first, then the decided lines
    return _xlsx_response(_xlsx_rows(
        "MARG CLEANUP LIST -- stock count #%d (%s) -- for Amir" % (d["count_id"], d["day"]),
        "Key ONE voucher per line in Marg, in the order of the rows: STOCK ISSUE brings Marg DOWN, STOCK RECEIVE brings it UP, by CHANGE, from MARG FIGURE to NEW FIGURE, with the reason. A confirmed swap is two lines -- issue on the short item, receive on the extra item. Tick the last column when done. The next Marg export proves it.",
        ["ITEM", "PACKING", "VOUCHER", "MARG FIGURE (tabs or pcs)", "NEW FIGURE (tabs or pcs)", "CHANGE", "OWNER'S DECISION", "REASON FOR THE VOUCHER", "DECIDED AT", "DONE IN MARG (tick)"],
        rows, {0: 32, 1: 10, 2: 15, 3: 14, 4: 14, 5: 9, 6: 34, 7: 60, 8: 18, 9: 14}),
        "STOCK_COUNT_%s_MARG_CLEANUP_FOR_AMIR.xlsx" % (d["day"] or ""))


@bp.route("/api/pad/amir/<int:cid>.xlsx")
def api_pad_amir(cid):
    """AMIR'S CHECK LIST from the cleanup lane: sitting-dead and old-stock items to
    check for expiry / return to vendor, and the clinic-billed stock to correct."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    d = _pad_report_data(con, cid)
    if d is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    rows = []
    for x in d["dead_matched"] + [y for y in d["differences"] if y["lane"] == "dead"]:
        k = x.get("kind") or ""
        job = {"A": "check expiry; return to vendor if possible", "D": "check expiry; confirm the stock is gone; owner may write off",
               "E": "clinic-billed stock: Marg figure to be corrected to the shelf figure after the owner's nod",
               "C": "find the bill; check where the stock went", "B": "WAIT for the owner's word"}.get(k, "")
        rows.append([k, x["item"], x.get("packing", ""), x["marg"], x["counted"], x.get("last_purchase") or "-", job, "", ""])
    rows.sort(key=lambda r: (r[0], r[1]))
    return _xlsx_response(_xlsx_rows(
        "NO MOVEMENT SINCE APRIL -- stock count #%d (%s) -- Amir's check list" % (d["count_id"], d["day"]),
        "Nothing on this list sold this financial year. A = sitting dead (shelf matches), B = owner's word awaited, C = bought this year and gone, D = old stock short, E = clinic-billed. Write what you find in the last two columns.",
        ["KIND", "ITEM", "PACKING", "MARG FIGURE", "SHELF COUNT", "LAST PURCHASE ON SERVER", "WHAT TO DO", "EXPIRY / FOUND (write)", "DONE (tick)"],
        rows, {0: 6, 1: 32, 2: 10, 3: 12, 4: 12, 5: 18, 6: 60, 7: 26, 8: 10}),
        "STOCK_COUNT_%s_NO_MOVEMENT_FOR_AMIR.xlsx" % (d["day"] or ""))


def _purchase_audit(con, since_iso=None):
    """S227 PURCHASE DATA AUDIT -- the owner, 06-Sep-2026: 'our data is wrong ...
    look for all other instances, do a complete data audit'. Sweeps every purchase
    line on the server and reports (1) the same bill line held twice, (2) lines
    where the loose column is the whole quantity in units (the BIO D3 MAX shape --
    '20 + 300 loose' was being read as 600), (3) lines from a superseded export,
    (4) free quantities out of proportion (more than half the paid strips)."""
    since_iso = since_iso or _fy_start(dt.datetime.now().strftime("%Y-%m-%d"))
    gone = _dead_exports(con)
    vend = {}
    try:
        for r in con.execute("SELECT supplier_norm, supplier FROM purchase_bill"):
            vend.setdefault(r[0], r[1])
    except Exception:                                         # noqa: BLE001
        pass
    dup, total_loose, dead, odd_free = [], [], [], []
    seen = {}
    n = 0
    for r in con.execute("SELECT id, supplier_norm, bill_no, bill_date, item, packing, batch, qty, free, "
                         "loose_qty, direction, source_md5 FROM purchase_line WHERE bill_date IS NOT NULL "
                         "AND bill_date>=? ORDER BY bill_date, bill_no, id", (since_iso,)):
        n += 1
        row = dict(id=r[0], vendor=vend.get(r[1]) or (r[1] or "").upper() or "-", bill_no=r[2] or "-",
                   bill_date=r[3], bill_date_text=_r_dmy(r[3]), item=r[4], packing=r[5] or "",
                   batch=r[6] or "", qty=float(r[7] or 0), free=float(r[8] or 0), loose=float(r[9] or 0),
                   direction=(r[10] or "PURCHASE").upper())
        if r[11] in gone:
            dead.append(dict(row, why="its export was replaced by a later one -- not counted"))
            continue
        key = (r[1], r[2], r[3], _pad_norm(r[4]), r[6], r[7], r[8], r[9], row["direction"][:3])
        if key in seen:
            dup.append(dict(row, first_id=seen[key], why="same bill, item, batch and quantity already on the server -- counted once"))
            continue
        seen[key] = r[0]
        ps = _pack_units(r[5]) or 0
        if ps and row["loose"] and row["qty"] and row["loose"] >= row["qty"] * ps:
            u, basis = _purchase_units(row["qty"], row["free"], row["loose"], ps)
            total_loose.append(dict(row, pack=ps, units=u, was=int(round((row["qty"] + row["free"]) * ps + row["loose"])),
                                    why="the loose column (%d) is the whole quantity in tabs (%d strips x %d); read as %d tabs, not %d"
                                    % (row["loose"], row["qty"], ps, u, int(round((row["qty"] + row["free"]) * ps + row["loose"])))))
        if row["free"] and row["qty"] and row["free"] > max(2.0, row["qty"] * 0.5):
            odd_free.append(dict(row, why="free %g against %g paid -- more than half; check the bill"
                                 % (row["free"], row["qty"])))
    # a purchase line whose packing disagrees with the stock item's packing
    conflicts = []
    try:
        days = [r[0] for r in con.execute("SELECT DISTINCT as_on FROM stock_snapshot")]
        latest = max(days, key=lambda d_: _dmy_to_iso(d_) or "") if days else None
        stock_pack = {r[0]: (r[1] or "") for r in con.execute("SELECT item, packing FROM stock_snapshot WHERE as_on=?", (latest,))} if latest else {}
    except Exception:                                         # noqa: BLE001
        stock_pack = {}
    if stock_pack:
        norm_pack = {_pad_norm(k): v for k, v in stock_pack.items()}
        seen_c = set()
        for r in con.execute("SELECT id, supplier_norm, bill_no, bill_date, item, packing, batch, qty, free, loose_qty FROM purchase_line "
                             "WHERE bill_date IS NOT NULL AND bill_date>=? ORDER BY bill_date DESC, id DESC", (since_iso,)):
            sp = norm_pack.get(_pad_norm(r[4]))
            if sp is None or not r[5]:
                continue
            a_, b_ = _pack_units(r[5]) or 0, _pack_units(sp) or 0
            if a_ and b_ and a_ != b_ and _pad_norm(r[4]) not in seen_c:
                seen_c.add(_pad_norm(r[4]))
                conflicts.append(dict(id=r[0], vendor=vend.get(r[1]) or (r[1] or "").upper() or "-", bill_no=r[2] or "-", bill_date=r[3], bill_date_text=_r_dmy(r[3]),
                                      item=r[4], packing=r[5], stock_packing=sp, batch=r[6] or "", qty=float(r[7] or 0), free=float(r[8] or 0), loose=float(r[9] or 0)))
    bills_dup = sorted({(d["bill_no"], d["vendor"]) for d in dup})
    return dict(since=since_iso, since_text=_r_dmy(since_iso), lines=n,
                duplicates=dup, duplicate_bills=len(bills_dup),
                loose_is_total=total_loose, superseded=dead, odd_free=odd_free, packing_conflicts=conflicts,
                needs_amir=len(odd_free) + len(conflicts),
                note="Duplicates and superseded lines are counted once / not at all in the report from this build on; "
                     "the rows stay in the server's tables until Amir removes the double export in Marg's purchase register.")


@bp.route("/api/pad/audit")
def api_pad_audit():
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    return jsonify(ok=True, **_purchase_audit(con))


@bp.route("/api/pad/audit.xlsx")
def api_pad_audit_xlsx():
    """THE PURCHASE DATA AUDIT as one sheet for the owner and Amir."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    a = _purchase_audit(con)
    # the owner, 06-Sep-2026: "show only the ones that need Amir and the exact reason". Double entries, loose-is-
    # total lines and old exports are the SERVER's business and already handled -- they stay in the JSON, not here.
    rows = []
    for x in a["odd_free"]:
        rows.append(["FREE TOO HIGH", x["vendor"], x["bill_no"], x["bill_date_text"], x["item"], x["packing"], x["batch"],
                     x["qty"], x["free"], x["loose"], "open this bill in Marg: is the free quantity really %g on %g paid? Correct the entry if not." % (x["free"], x["qty"]), ""])
    for x in a.get("packing_conflicts") or []:
        rows.append(["PACKING DIFFERS", x["vendor"], x["bill_no"], x["bill_date_text"], x["item"], x["packing"], x["batch"],
                     x["qty"], x["free"], x["loose"], "the purchase says packing %s but the stock item is %s -- one of the two is wrong in Marg; fix the item master or the bill line." % (x["packing"] or "-", x["stock_packing"] or "-"), ""])
    return _xlsx_response(_xlsx_rows(
        "PURCHASE DATA AUDIT -- since %s -- %d purchase lines checked, %d need Amir" % (a["since_text"], a["lines"], len(rows)),
        "Only what needs a hand in Marg is on this sheet; the reason is exact. (Double entries from overlapping exports and Marg's loose-column arithmetic are the server's business and are already handled -- %d double entr%s counted once, %d line%s read as Marg means them.) Tick the last column when done." % (len(a["duplicates"]), "y" if len(a["duplicates"]) == 1 else "ies", len(a["loose_is_total"]), "" if len(a["loose_is_total"]) == 1 else "s"),
        ["WHAT", "VENDOR", "BILL NO", "BILL DATE", "ITEM", "PACKING", "BATCH", "QTY", "FREE", "LOOSE", "WHY IT IS ON THIS LIST", "CHECKED (tick)"],
        rows, {0: 14, 1: 24, 2: 10, 3: 12, 4: 32, 5: 10, 6: 12, 7: 7, 8: 7, 9: 8, 10: 70, 11: 14}),
        "PURCHASE_DATA_AUDIT_%s.xlsx" % dt.datetime.now().strftime("%d-%m-%Y"))


@bp.route("/api/pad/marg_answer/<int:cid>", methods=["POST"])
def api_pad_marg_answer(cid):
    """MARG'S ANSWER, UPLOADED -- the owner, 06-Sep-2026: 'a section for me and Amir to
    generate these from Marg, for you -- better as upload to the VPS than in chat'.
    Any file (a Marg export, a PDF, a photo of the ledger) is kept byte for byte in
    pad_uploads/marg_answers/ with a row that says which count, which item, who, when.
    The next build reads them; nothing else moves. S528 (charter 13, F-853): the checker's door -- the staff board lost its box."""
    u, err = _require("checker")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    f = request.files.get("file")
    if f is None or not f.filename:
        return jsonify(ok=False, error="no_file", message="Choose the file first."), 400
    raw = f.read()
    if not raw:
        return jsonify(ok=False, error="empty", message="That file is empty."), 400
    if len(raw) > 25 * 1024 * 1024:
        return jsonify(ok=False, error="too_big", message="Over 25 MB -- send a smaller export or a photo of the page."), 400
    import hashlib                                            # noqa: PLC0415
    md5 = hashlib.md5(raw).hexdigest()
    orig = os.path.basename(f.filename)[:120]
    safe = _re221.sub(r"[^A-Za-z0-9._-]+", "_", orig).strip("_") or "file"
    d = os.path.join(_pad_archive_dir(con), "marg_answers")
    os.makedirs(d, exist_ok=True)
    now = dt.datetime.now()
    name = "%d_%s_%s_%s" % (cid, now.strftime("%Y%m%d-%H%M%S"), md5[:8], safe)
    with open(os.path.join(d, name), "wb") as fh:
        fh.write(raw)
    item = (request.form.get("item") or "").strip()[:120]
    note = (request.form.get("note") or "").strip()[:400]
    con.execute("INSERT INTO stock_marg_answer (count_id, item, note, file, orig, md5, bytes, by_user, at) VALUES (?,?,?,?,?,?,?,?,?)",
                (cid, item, note, name, orig, md5, len(raw), (u or {}).get("user") or "", now.isoformat(timespec="seconds")))
    con.commit()
    return jsonify(ok=True, file=name, orig=orig, bytes=len(raw), md5=md5,
                   message="Kept on the server: %s (%d KB). It is on the list below." % (orig, len(raw) // 1024 or 1))


def _marg_answers(con, cid):
    _pad_ensure(con)
    return [dict(id=r[0], item=r[1] or "", note=r[2] or "", orig=r[3], bytes=r[4], by=r[5] or "", at=r[6], at_text=_r_stamp(r[6]) + " IST")
            for r in con.execute("SELECT id, item, note, orig, bytes, by_user, at FROM stock_marg_answer WHERE count_id=? ORDER BY id DESC", (cid,))]


# ---------------------------------------------------------------------------
# S227 STAFF -- DARPAN'S LISTS IN TURNS. The owner, 06-Sep-2026: "he gets the highest
# value ones, 5, with 5 routine ones at a time; he submits, he gets another; he gets
# only quantities, no rates, to spare him the fear of the loss being pinned on him.
# Keep orthotics separate."
TRANCHE_TOP, TRANCHE_ROUTINE = 5, 5


def _tranche_decided(d):
    """S294: item -> True when the owner's word stands on it (RECOUNT is not a decision)."""
    return {x["item"]: bool(x.get("word")) and x["word"]["action"] != "RECOUNT" for x in d["differences"]}


def _tranche_held(d):
    """S299: (open medicine swaps, open orthotic swaps) -- a pair on TRY TO MATCH with no Yes
    or No yet, and not settled by the owner's word on both its lines. The swap comes first."""
    open_ = [p for p in (d.get("matches") or []) if not p.get("settled")]
    return [p for p in open_ if p["kind"] == "med"], [p for p in open_ if p["kind"] == "ortho"]


def _tranche_pool(d, kind):
    """The lines Darpan may be asked about -- S294, ONLY AFTER RECONCILIATION. The owner,
    17-Sep-2026: "only after our total reconciliation -- the stock they counted on that
    date and the Marg stock export on that date in adjacent columns, and the difference
    clearly marked." Nothing at all while any same-salt pair or orthotic swap family still
    waits for his word. Then: open lines only; never a consumable; never a line whose Marg
    figure is below zero (a STOCK RECEIVE voucher, D398); medicines only from the real-loss
    and cannot-be-real lanes."""
    open_pairs, open_fams = _tranche_held(d)
    if open_pairs or open_fams:
        return []
    dec = _tranche_decided(d)
    out = []
    for x in d["differences"]:
        if dec.get(x["item"]):
            continue
        if x["lane"] == "consume":
            continue
        if (x.get("marg") or 0) < 0:
            continue
        if int(x["diff"] or 0) >= 0:                           # S299: a surplus, or a line a swap has settled, is never on his list
            continue
        is_o = x["lane"] == "ortho" or _is_orthotic(x["item"])
        if (kind == "ortho") != is_o:
            continue
        if not is_o and x["lane"] not in ("loss", "recount"):
            continue
        out.append(x)
    return out


def _tranche_hold(d, kind):
    """S294: what is holding Darpan's list back, in words; '' when nothing is."""
    open_med, open_ortho = _tranche_held(d)
    parts = []
    if open_ortho:
        parts.append("%d orthotic pair%s" % (len(open_ortho), "" if len(open_ortho) == 1 else "s"))
    if open_med:
        parts.append("%d medicine pair%s" % (len(open_med), "" if len(open_med) == 1 else "s"))
    if not parts:
        return ""
    return "Darpan's list comes after the swaps. Still waiting for your Yes or No on Try to match: " + " and ".join(parts) + "."   # S299


def _tranches(con, cid):
    _pad_ensure(con)
    out = []
    for r in con.execute("SELECT id, no, kind, items, issued_by, issued_at, returned_at, returned_by FROM stock_tranche WHERE count_id=? ORDER BY kind, no", (cid,)):
        out.append(dict(id=r[0], no=r[1], kind=r[2], items=json.loads(r[3] or "[]"), issued_by=r[4] or "", issued_at=r[5],
                        issued_text=_r_stamp(r[5]) + " IST", returned_at=r[6], returned_text=(_r_stamp(r[6]) + " IST") if r[6] else "",
                        returned_by=r[7] or "", pdf="/finance/stock/api/pad/tranche/%d/%d.pdf" % (cid, r[0])))
    return out


def _tranche_next(con, cid, kind, u):
    """Cut the next list: 5 highest-value open lines + 5 routine ones (smallest
    differences, so the list is not all bad news), none already on a list."""
    d = _pad_report_data(con, cid)
    if d is None:
        return None, "No count #%d." % cid
    had = _tranches(con, cid)
    if any(t["kind"] == kind and not t["returned_at"] for t in had):
        return None, "Darpan still has list %d -- mark it returned first." % [t["no"] for t in had if t["kind"] == kind and not t["returned_at"]][0]
    given = {it for t in had for it in t["items"]}
    pool = [x for x in _tranche_pool(d, kind) if x["item"] not in given]
    if not pool:
        return None, (_tranche_hold(d, kind) or "Nothing left for Darpan on the %s side." % ("orthotics" if kind == "ortho" else "medicines"))
    by_value = sorted(pool, key=lambda x: (x["mrp_p"] is None, -abs(x["mrp_p"] or 0), -abs(x["diff"])))
    top = by_value[:TRANCHE_TOP]
    rest = [x for x in by_value if x not in top]
    routine = sorted(rest, key=lambda x: (abs(x["diff"]), x["item"]))[:TRANCHE_ROUTINE]
    items = [x["item"] for x in top + routine]
    no = 1 + max([t["no"] for t in had if t["kind"] == kind] or [0])
    con.execute("INSERT INTO stock_tranche (count_id, no, kind, items, issued_by, issued_at) VALUES (?,?,?,?,?,?)",
                (cid, no, kind, json.dumps(items), (u or {}).get("user") or "", dt.datetime.now().isoformat(timespec="seconds")))
    con.commit()
    return [t for t in _tranches(con, cid) if t["kind"] == kind and t["no"] == no][0], ""


@bp.route("/api/pad/tranche/<int:cid>/next", methods=["POST"])
def api_pad_tranche_next(cid):
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    kind = (request.get_json(silent=True) or {}).get("kind") or "med"
    if kind not in ("med", "ortho"):
        return jsonify(ok=False, error="bad_kind", message="kind must be med or ortho"), 400
    t, msg = _tranche_next(con, cid, kind, u)
    if t is None:
        return jsonify(ok=False, error="none", message=msg), 400
    return jsonify(ok=True, tranche=t, message="List %d cut: %d items. Print it and hand it to Darpan." % (t["no"], len(t["items"])))


@bp.route("/api/pad/tranche/<int:cid>/<int:tid>/returned", methods=["POST"])
def api_pad_tranche_returned(cid, tid):
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    con.execute("UPDATE stock_tranche SET returned_at=?, returned_by=? WHERE id=? AND count_id=? AND returned_at IS NULL",
                (dt.datetime.now().isoformat(timespec="seconds"), (u or {}).get("user") or "", tid, cid))
    con.commit()
    return jsonify(ok=True, tranches=_tranches(con, cid))


@bp.route("/api/pad/tranche/<int:cid>/<int:tid>.pdf")
def api_pad_tranche_pdf(cid, tid):
    """THE PAPER LIST FOR DARPAN: quantities only, no rates, no values."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    t = [x for x in _tranches(con, cid) if x["id"] == tid]
    if not t:
        return jsonify(ok=False, error="not_found", message="No such list."), 404
    t = t[0]
    d = _pad_diffs_data(con, cid)
    if d is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    rows = {r["item"]: r for r in d["rows"]}
    rep = _pad_report_data(con, cid)                          # S299: a confirmed swap shows on the list
    for x in (rep or {}).get("differences") or []:
        if x.get("swapped") and x["item"] in rows:
            rows[x["item"]] = dict(rows[x["item"]], swapped=int(x["swapped"]), swap_with=list(x.get("swap_with") or []))
    d = dict(d, rows=[rows[i] for i in t["items"] if i in rows], tranche=t)
    import pad_receipt                                        # noqa: PLC0415
    from flask import Response                                # noqa: PLC0415
    pdf = pad_receipt.render_tranche(d)
    return Response(pdf, mimetype="application/pdf",
                    headers={"Content-Disposition": 'inline; filename="DARPAN_LIST_%d_%s_count%d.pdf"' % (t["no"], t["kind"], cid)})


@bp.route("/api/pad/answers/<int:cid>", methods=["POST"])
def api_pad_answers(cid):
    """AMIR'S TYPING BOARD: Darpan's paper answers, one line per item -- reason (a
    number from the legend or a key), an optional recount (strips, loose), a note.
    Recounts join the count as a correction row on the S221 answer layer only (the
    count itself never changes); a real recount goes through a sheet as before."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    b = request.get_json(silent=True) or {}
    _root, fam, R = _pad_family(con, cid)
    if R is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    q = ",".join("?" * len(fam))
    n = 0
    for a in b.get("answers") or []:
        item = (a.get("item") or "").strip()
        reason = _pad_reason_key(a.get("reason"))
        note = (a.get("note") or "").strip()[:300]
        if not item or (not reason and not note):
            continue
        d = con.execute("SELECT id FROM stock_diff WHERE item=? AND count_id IN (%s) ORDER BY count_id DESC, id DESC LIMIT 1" % q, (item,) + tuple(fam)).fetchone()
        if not d:
            continue
        con.execute("INSERT INTO stock_diff_answer (diff_id, reason, note, answered_by, answered_at) VALUES (?,?,?,?,?)",
                    (int(d[0]), reason or "dont_know", (note or None) if reason else ("(no reason given) " + note), (u or {}).get("user") or "", now_iso()))
        n += 1
    con.commit()
    return jsonify(ok=True, recorded=n, message="%d answer%s recorded." % (n, "" if n == 1 else "s"))


# ---------------------------------------------------------------------------
# S301 THE MARG VOUCHERS -- S235 T7 and D388, in the 09-Sep workbook's VOUCHER 1 - SHORT /
# VOUCHER 2 - EXCESS layout. Everything on the Marg cleanup list (the confirmed swaps and the
# lines the doctor has decided) becomes STOCK ISSUE and STOCK RECEIVE vouchers of at most six
# lines -- one batch = one voucher in Marg -- and each batch is recorded as entered, with Marg's
# own voucher number, so a round closes on the server and not only on paper.
# A round, once made, is never edited. What changes afterwards (a new word, an answer taken
# back) is only the DIFFERENCE between what the lines now need and what earlier rounds already
# moved -- it goes on the next round, a reversal included. Keyed in order, Marg ends at the shelf.
# ---------------------------------------------------------------------------
# S537 (charter 5, 10): a VOID of a whole batch and a SETTLE of an item, both append-only, never a DELETE. Every reader of
# stock_voucher_line honours the void through _void_sql (one filter) -- the numbering (_voucher_seq) never shifts, a voided
# batch is simply not shown. A settled item is never raised again by the count-day sum (_voucher_lines).
VOUCHER_S537_SCHEMA = """
CREATE TABLE IF NOT EXISTS stock_voucher_void (
  id         INTEGER PRIMARY KEY,         -- S537: one row voids one whole batch (never an entered one)
  count_id   INTEGER NOT NULL, round_no INTEGER NOT NULL, kind TEXT NOT NULL, batch_no INTEGER NOT NULL,
  by_user    TEXT, at TEXT NOT NULL, reason TEXT
);
CREATE TABLE IF NOT EXISTS stock_voucher_settle (
  id         INTEGER PRIMARY KEY,         -- S537: the owner settled this item for this count
  count_id   INTEGER NOT NULL, item TEXT NOT NULL, by_user TEXT, at TEXT NOT NULL, note TEXT
);
"""
VOUCHER_SCHEMA = """
CREATE TABLE IF NOT EXISTS stock_voucher_line (
  id         INTEGER PRIMARY KEY,         -- S301: one line of one Marg voucher, frozen when the round is made
  count_id   INTEGER NOT NULL,            -- the ROOT count
  round_no   INTEGER NOT NULL,
  kind       TEXT NOT NULL,               -- ISSUE (Marg down) | RECEIVE (Marg up)
  batch_no   INTEGER NOT NULL,            -- one batch = one voucher in Marg
  batches_n  INTEGER NOT NULL,
  line_no    INTEGER NOT NULL,
  section    TEXT, family TEXT,
  item       TEXT NOT NULL, packing TEXT, pack INTEGER,
  marg_from  INTEGER NOT NULL,            -- units: the count-day Marg figure plus what earlier rounds moved
  change     INTEGER NOT NULL,            -- units, signed
  marg_to    INTEGER NOT NULL,
  counted    INTEGER,                     -- the shelf on the count day
  rate_p     INTEGER, value_p INTEGER,    -- paise; no value where Marg was below zero
  reason     TEXT NOT NULL,
  made_by    TEXT, made_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_svl_count ON stock_voucher_line(count_id, round_no, kind, batch_no);
CREATE TABLE IF NOT EXISTS stock_voucher_entered (
  id         INTEGER PRIMARY KEY,         -- S301: append-only; the newest row for a batch wins; an empty voucher_no clears it
  count_id   INTEGER NOT NULL, round_no INTEGER NOT NULL, kind TEXT NOT NULL, batch_no INTEGER NOT NULL,
  marg_voucher_no TEXT NOT NULL, entered_on TEXT, by_user TEXT, at TEXT NOT NULL
);
""" + VOUCHER_S537_SCHEMA                        # S537: the void and the settle tables, laid by _voucher_ensure
VOUCHER_KIND_TEXT = {"ISSUE": "STOCK ISSUE", "RECEIVE": "STOCK RECEIVE"}
VOUCHER_SET_TEXT = {"ISSUE": "VOUCHER 1 - SHORT", "RECEIVE": "VOUCHER 2 - EXCESS"}
_SECTION_ORDER = {"Orthotics": 0, "Medicines": 1, "Consumables": 2}


def _voucher_ensure(con):
    con.executescript(VOUCHER_SCHEMA)


def _void_sql(a):
    """S537 (charter 2, 5): THE one void filter -- true for a stock_voucher_line row (alias `a`) whose batch has no stock_voucher_void row."""
    return ("NOT EXISTS (SELECT 1 FROM stock_voucher_void v WHERE v.count_id=%s.count_id AND v.round_no=%s.round_no AND v.kind=%s.kind "
            "AND v.batch_no=%s.batch_no)" % (a, a, a, a))


def _voucher_void(con, root, rno, kind, bno, who, reason):
    """S537: void ONE whole batch (append-only; the tables laid by _voucher_ensure beforehand). Refused for a batch that does not exist
    and for a batch with an entered Marg number (_s446_entered: the newest non-empty row) -- an entered voucher is in Marg, and its
    reverse is a RECEIVE, the owner's decision. A batch already voided is not voided twice. Returns (ok, word). Commits nothing."""
    k = (int(rno), str(kind).upper(), int(bno))
    if not con.execute("SELECT 1 FROM stock_voucher_line WHERE count_id=? AND round_no=? AND kind=? AND batch_no=? LIMIT 1",
                       (int(root),) + k).fetchone():
        return False, "no_such_batch"
    if k in _s446_entered(con, int(root)):
        return False, "entered"
    if con.execute("SELECT 1 FROM stock_voucher_void WHERE count_id=? AND round_no=? AND kind=? AND batch_no=? LIMIT 1",
                   (int(root),) + k).fetchone():
        return True, "already"
    con.execute("INSERT INTO stock_voucher_void (count_id, round_no, kind, batch_no, by_user, at, reason) VALUES (?,?,?,?,?,?,?)",
                (int(root),) + k + (who or "", now_iso(), (reason or "")[:500]))
    return True, "voided"


def _voucher_settled(con, root):
    """S537 (2.2): {item} -- the items the owner settled for this count (stock_voucher_settle); the count-day sum never raises them again."""
    return {r[0] for r in con.execute("SELECT item FROM stock_voucher_settle WHERE count_id=?", (int(root),))}


def _voucher_section(x):
    if x.get("lane") == "consume" or x.get("consumable"):
        return "Consumables", ""
    if x.get("lane") == "ortho" or _is_orthotic(x["item"]):
        g = _match_type_size(x["item"])[0]
        label = " ".join(w if len(w) <= 2 else w.lower() for w in g.split())
        return "Orthotics", label[:1].upper() + label[1:]
    return "Medicines", ""


def _item_section(con, x):
    """S404: the item's SECTION for a section round -- the stored map first (S313, the owner's word), the
    voucher word rule only for a name the map does not know."""
    if SECTION_MAP_OK:
        try:
            r = con.execute("SELECT section FROM stock_item_section WHERE item_key=?", (_sm.norm_key(x["item"]),)).fetchone()
            if r:
                return str(r[0])
        except Exception:                                      # noqa: BLE001
            pass
    return _voucher_section(x)[0]


def _voucher_rate_p(x):
    """Paise per unit at the count day's own rate (the rate the loss uses)."""
    return _match_rate(dict(mrp_p=x.get("mrp_p_count_day", x.get("mrp_p")), diff=x.get("diff_count_day", x.get("diff"))))


def _voucher_frozen(con, root):
    """item -> units already moved by rounds made so far (signed)."""
    _voucher_ensure(con)
    return {r[0]: int(r[1] or 0) for r in con.execute(
        "SELECT item, SUM(change) FROM stock_voucher_line l WHERE count_id=? AND " + _void_sql("l") + " GROUP BY item", (root,))}   # S537: a voided batch moved nothing


def _voucher_lines(con, d, section=None, items=None, ctx=None):
    """(offered, held, unread) -- the count-day sum judged ONCE per item. offered = the lines the next round would carry: per item, what
    the Marg cleanup list now needs minus what earlier rounds already moved. Ordered section, family, item.
    S404: with `section` ('Orthotics'), that section's lines only -- the rest stay for their own round.
    S537 (charter 1b, 5, 12): an item the owner settled for this count is skipped (stock_voucher_settle). A line that LOWERS Marg is HELD
    -- never offered, never frozen, never Amir's -- when Marg's newest USABLE closing of the item by its printed name (stock_figure.closing,
    S577: a renamed item is judged under every form of its name), plus the units of the count's vouchers already made but not yet in that
    closing, plus the line itself, would go below zero (_voucher_guard, why='below_zero').
    S577 (D715 a, the second half): ANY line is held (why='past_shelf') when it would take Marg past the SHELF figure beyond the tolerance
    stock.voucher_shelf_tol_packs x pack -- judged only when the shelf figure is known, neither figure is approximate, no arrival is open and
    no late-keyed bill explains the residual; the rest are counted in `unread` with why='not_shelf' ("not judged against the shelf").
    While stock_figure.ready() is False every lowering line is held (why='not_ready'), never offered (R2-B7). A name the closing does not
    print is offered and listed in `unread` (why='unread'; the guard not applied; the owner's summary line). Writes nothing."""
    by = {x["item"]: x for x in d["differences"]}
    need, why, why_word = {}, {}, {}
    for v in _swap_vouchers(d):
        need[v["item"]] = need.get(v["item"], 0) + int(v["change"])
        why.setdefault(v["item"], []).append("swap confirmed -- " + v["note"])
    for x in _word_vouchers(d):
        need[x["item"]] = need.get(x["item"], 0) + int(x["change"])
        w = x["word"]
        txt = w["label"] + ((" -- " + w["note"]) if w.get("note") else "")
        why.setdefault(x["item"], []).append(txt)
        why_word.setdefault(x["item"], []).append(txt)
    frozen = _voucher_frozen(con, d["count_id"])
    settled = _voucher_settled(con, d["count_id"])             # S537 (2.2)
    G = None                                                   # S537 (2.3): the guard's reading, once, on the first line that lowers Marg
    out, held, unread = [], [], []
    for item in set(need) | set(frozen):
        x = by.get(item)
        if not x:
            continue
        if section and _item_section(con, x) != section:      # S404: a section round carries that section's lines only
            continue
        if items is not None and item not in items:            # S418: the write-off pile's round carries those lines only
            continue
        if item in settled:                                    # S537: settled stays settled
            continue
        ch = need.get(item, 0) - frozen.get(item, 0)
        if not ch:
            continue
        sec, fam = _voucher_section(x)
        m0 = int(x["marg"]) + frozen.get(item, 0)
        rate = _voucher_rate_p(x)
        reason = "; ".join(why.get(item) or [])
        if frozen.get(item) and (not need.get(item) or (ch > 0) != (need.get(item, 0) > 0)):
            reason = "corrects an earlier voucher" + ((" -- now: " + reason) if reason else " -- the answer or decision behind it was taken back")
        elif frozen.get(item):
            reason = "the rest of the line -- " + ("; ".join(why_word.get(item) or []) or reason)
        row = dict(item=item, packing=x.get("packing") or "", pack=int(x.get("pack") or 1), section=sec, family=fam,
                   kind=("ISSUE" if ch < 0 else "RECEIVE"), marg_from=m0, change=ch, marg_to=m0 + ch,
                   counted=x.get("counted"), rate_p=rate,
                   value_p=(None if rate is None or int(x["marg"]) < 0 else ch * rate), reason=reason)
        if G is None:                                          # S577: every line is tested -- below zero (ch < 0) and past the shelf (any ch)
            G = _voucher_guard_base(con, d["count_id"], ctx)
        g = _voucher_guard(G, item, ch, pack=row["pack"])
        if g["held"]:
            held.append(dict(row, why=g["why"], marg_now=g["marg_now"], as_on=g["as_on"], unkeyed=g["unkeyed"], shelf=g["shelf"], after=g["after"], taken=g["taken"]))
            continue
        if g["unread"]:
            unread.append(dict(row, as_on=g["as_on"], why="unread"))
        elif not g["judged_shelf"]:
            unread.append(dict(row, as_on=g["as_on"], why="not_shelf"))
        out.append(row)
    for ls in (out, held, unread):
        ls.sort(key=lambda r: (r["kind"], _SECTION_ORDER.get(r["section"], 9), r["family"], r["item"]))
    return out, held, unread


def _voucher_pending(con, d, section=None, items=None, ctx=None):
    """The lines the next round would carry (S537: settled items skipped, held lines never here) -- _voucher_lines' offered."""
    return _voucher_lines(con, d, section, items, ctx)[0]


def _voucher_guard_base(con, root, ctx=None):
    """S577 (D715 a; F-874): what the guard reads, once per judgment. ready = stock_figure.ready (the spine's closing table); cap = the newest
    USABLE capture (the one capture rule); per item (lazily, through _voucher_guard) stock_figure.closing / marg / shelf by every printed form
    of the name (a renamed item is judged; the day shown is the capture's printed as_on, as the S524 header says); `unkeyed`: the units of the
    count's frozen lines (not voided) whose batch is not in that capture -- not entered, or first entered (_s446_window) after the capture's
    MOMENT (known limit, R2-C18: a voucher typed in Marg before the capture but recorded here after it is counted twice; no grace); tol_packs
    = stock.voucher_shelf_tol_packs (the default is read: no row written). Read only."""
    sp = ctx.sp if (ctx is not None and ctx.sp is not None) else _s524_spine()
    ctx = ctx if ctx is not None else _sf.Ctx(con, sp)
    if ctx.con is None:
        ctx.con = con
    if ctx.sp is None:
        ctx.sp = sp
    ready = _sf.ready(sp)
    cap = _sf.capture_at(sp, None, ctx) if ready else None
    ent, win, unk = _s446_entered(con, int(root)), _s446_window(con, int(root)), {}
    for rno, kind, bno, item, ch in con.execute("SELECT l.round_no, l.kind, l.batch_no, l.item, l.change FROM stock_voucher_line l "
                                                "WHERE l.count_id=? AND " + _void_sql("l"), (int(root),)):
        k = (int(rno), str(kind), int(bno))
        if k in ent and cap and str(win.get(k) or ent[k][1] or "")[:19] <= cap["stamp_iso"]:
            continue                                           # entered at or before the capture's moment: already in it
        unk[item] = unk.get(item, 0) + int(ch or 0)
    try:
        tol = float(_lp.settings(con)["voucher_shelf_tol_packs"]) if LOSS_PILES_OK else 1.0
    except Exception:                                          # noqa: BLE001
        tol = 1.0
    return dict(ready=ready, ctx=ctx, cap=cap, as_on=(cap["as_on"] if cap else None), unkeyed=unk, tol_packs=tol, not_judged=set())


def _voucher_guard(G, item, ch, frozen=False, pack=1):
    """One line's test against _voucher_guard_base -> dict(held, why, unread, marg_now, as_on, taken, unkeyed, shelf, after, judged_shelf).
    not ready -> a lowering line is held (why='not_ready'). Below zero (ch < 0; S537's meaning): m + unk + (0 if frozen else ch) < 0 with
    m = closing().units (why='below_zero'); a closing read by key (a family sum hides one size) counts as unread for it, as does a name the
    capture does not print. Past the shelf (S577, any ch): after = marg.figure + unk + (0 if frozen else ch); held when ch < 0 and
    after < shelf - tol, or ch > 0 and after > shelf + tol (why='past_shelf'); applied only when the shelf is known, neither figure is
    approximate, no arrival is open, no late-keyed bill explains the residual and the capture is not an early-morning one holding a bill
    of its own day -- else the item is 'not judged against the shelf' (judged_shelf False, G['not_judged'])."""
    unk = int((G.get("unkeyed") or {}).get(item, 0))
    out = dict(held=False, why=None, unread=False, marg_now=None, as_on=G.get("as_on"), taken=None, unkeyed=unk, shelf=None, after=None, judged_shelf=False)
    if not G.get("ready"):
        if ch < 0:
            out.update(held=True, why="not_ready")
        return out
    ctx = G["ctx"]
    con, sp = ctx.con, ctx.sp
    e = ctx.c.get(("guard", item))
    if e is None:
        c = _sf.closing(con, sp, item, None, ctx)
        e = dict(closing=c, marg=(_sf.marg(con, sp, item, None, ctx) if c else None), shelf=(_sf.shelf(con, sp, item, None, ctx) if c else None))
        ctx.c[("guard", item)] = e
    c = e["closing"]
    if c is None:
        out["unread"] = ch < 0
        G["not_judged"].add(item)
        return out
    out.update(marg_now=c["units"], as_on=c["as_on"], taken=c["stamp_iso"])
    if ch < 0:
        if c["by"] == "key":
            out["unread"] = True                               # R2-C5: a family sum hides one size -- the below-zero test is not applied
        elif float(c["units"]) + unk + (0 if frozen else ch) < 0:
            out.update(held=True, why="below_zero")
            return out
    M, S = e["marg"], e["shelf"]
    sh = (S or {}).get("shelf")
    if M is None or S is None or sh is None or M.get("approx") or S.get("approx") or float(S.get("arrived") or 0) != 0:
        G["not_judged"].add(item)
        return out
    after = float(M["figure"]) + unk + (0 if frozen else ch)
    tol = float(G.get("tol_packs") or 0) * max(1, int(pack or 1))
    if M.get("approx_reason") == "purchase_on_start" or _sf.late_purchase(con, sp, item, c, after, sh, tol, ctx):   # S587 (R2-B3): the one morning rule is marg()'s
        G["not_judged"].add(item)
        return out
    out.update(shelf=float(sh), after=after, judged_shelf=True)
    if (ch < 0 and after < float(sh) - tol) or (ch > 0 and after > float(sh) + tol):
        out.update(held=True, why="past_shelf")
    return out


def _voucher_held_batches(con, root, keys, batches, G=None, ctx=None):
    """S537 (R2-2) / S577: ({key: [held line]}, {unreadable item}) -- the frozen batches among `keys` with ANY line that fails _voucher_guard
    (frozen=True: the line's own change counted once inside unkeyed; below zero for ISSUE lines, past the shelf for any line). Such a batch is
    never released to Amir: amir_stage's stage-C release and "Aur voucher kholiye" (_s452_release) skip it; the owner's line names it with its
    voucher number. Read only."""
    G = G or _voucher_guard_base(con, root, ctx)
    out, unread = {}, set()
    for k in keys:
        b = batches.get(k) or {}
        bad = []
        for item, ch, _mto in b.get("lines") or []:
            pk = (b.get("pk") or {}).get(item, ("", None))
            g = _voucher_guard(G, item, int(ch), frozen=True, pack=pk[1] or 1)
            if g["unread"] and int(ch) < 0:
                unread.add(item)
            if g["held"]:
                bad.append(dict(item=item, change=int(ch), packing=pk[0] or "", pack=pk[1] or 1, marg_now=g["marg_now"], as_on=g["as_on"],
                                unkeyed=g["unkeyed"], key=k, why=g["why"], shelf=g["shelf"], after=g["after"], taken=g["taken"]))
        if bad:
            out[k] = bad
    return out, unread


def _voucher_batch_size(con):
    try:
        return max(1, min(8, int(_stock_setting(con, "stock.voucher_batch", _stock_setting(con, "stock.voucher_lines", 6)))))   # S418: the desk's setting first
    except (TypeError, ValueError):
        return 6


def _voucher_make(con, d, user, section=None, items=None):
    """Freeze the pending lines as the next round: ISSUE and RECEIVE apart, sections kept
    together, at most `stock.voucher_lines` (6) lines a batch. Returns (round_no, lines) or (None, 0).
    S404: `section` restricts the round to that section's lines (the orthotic round)."""
    _voucher_ensure(con)
    con.execute("BEGIN IMMEDIATE")
    try:
        pend = _voucher_pending(con, d, section, items)
        if not pend:
            con.rollback()
            return None, 0
        root = d["count_id"]
        rno = int((con.execute("SELECT MAX(round_no) FROM stock_voucher_line WHERE count_id=?", (root,)).fetchone() or [0])[0] or 0) + 1
        size, at, n = _voucher_batch_size(con), now_iso(), 0
        for kind in ("ISSUE", "RECEIVE"):
            ls = [p for p in pend if p["kind"] == kind]
            bn = (len(ls) + size - 1) // size
            for i, p in enumerate(ls):
                con.execute("INSERT INTO stock_voucher_line (count_id, round_no, kind, batch_no, batches_n, line_no, section, family, item, packing, pack, "
                            "marg_from, change, marg_to, counted, rate_p, value_p, reason, made_by, made_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                            (root, rno, kind, i // size + 1, bn, i + 1, p["section"], p["family"], p["item"], p["packing"], p["pack"],
                             p["marg_from"], p["change"], p["marg_to"], p["counted"], p["rate_p"], p["value_p"], p["reason"][:500],
                             (user or {}).get("user") or "", at))
                n += 1
        con.commit()
        return rno, n
    except Exception:
        con.rollback()
        raise


def _voucher_state(con, d):
    """What Amir's board and the hub show: the pending lines, and every round made with its batches."""
    _voucher_ensure(con)
    root = d["count_id"]
    pend = _voucher_pending(con, d)
    size = _voucher_batch_size(con)
    entered = {}
    for r in con.execute("SELECT round_no, kind, batch_no, marg_voucher_no, entered_on, by_user, at FROM stock_voucher_entered "
                         "WHERE count_id=? ORDER BY id", (root,)):
        k = (r[0], r[1], r[2])
        if not (r[3] or "").strip():
            entered.pop(k, None)
        else:
            entered[k] = dict(no=r[3], on=_dmy_any(r[4]), by=r[5] or "", at_text=_r_stamp(r[6]) + " IST")   # S528: ISO or dd-mm-yyyy, printed as dd-mm-yyyy
    rounds = {}
    for r in con.execute("SELECT round_no, kind, batch_no, batches_n, line_no, section, family, item, packing, pack, marg_from, change, marg_to, "
                         "counted, rate_p, value_p, reason, made_by, made_at FROM stock_voucher_line l WHERE count_id=? AND " + _void_sql("l") + " "
                         "ORDER BY round_no, kind, batch_no, line_no", (root,)):          # S537: a voided batch is not shown
        rd = rounds.setdefault(r[0], dict(round_no=r[0], made_by=r[17] or "", made_text=_r_stamp(r[18]) + " IST", batches=[]))
        if not rd["batches"] or (rd["batches"][-1]["kind"], rd["batches"][-1]["batch_no"]) != (r[1], r[2]):
            rd["batches"].append(dict(kind=r[1], kind_text=VOUCHER_KIND_TEXT[r[1]], batch_no=r[2], batches_n=r[3], lines=[],
                                      entered=entered.get((r[0], r[1], r[2]))))
        b = rd["batches"][-1]
        b["lines"].append(dict(line_no=r[4], section=r[5] or "", family=r[6] or "", item=r[7], packing=r[8] or "", pack=r[9] or 1,
                               marg_from=r[10], change=r[11], marg_to=r[12], counted=r[13], rate_p=r[14], value_p=r[15], reason=r[16],
                               **_s437_line_words(r[7], r[8] or "", r[9] or 1, r[10], r[11], r[12])))   # S437: the words of the line
    out = []
    for rno in sorted(rounds):
        rd = rounds[rno]
        for b in rd["batches"]:
            b["n"] = len(b["lines"])
            b["value_p"] = sum(l["value_p"] or 0 for l in b["lines"])
            b["sections"] = sorted({l["section"] for l in b["lines"]}, key=lambda s: _SECTION_ORDER.get(s, 9))
        rd["entered"] = sum(1 for b in rd["batches"] if b["entered"])
        rd["total"] = len(rd["batches"])
        rd["closed"] = rd["entered"] == rd["total"]
        rd["xlsx"] = "/finance/stock/api/pad/vouchers/%d/%d.xlsx" % (root, rno)
        out.append(rd)
    n_issue = sum(1 for p in pend if p["kind"] == "ISSUE")
    n_recv = len(pend) - n_issue
    flat = _s437_flat(con, root, out)                         # S437: the vouchers as Amir keys them -- STOCK ISSUE 1..N, then STOCK RECEIVE 1..M (S528: _voucher_seq)
    return dict(vouchers_flat=flat, pending=pend, pending_issue=n_issue, pending_receive=n_recv,
                would_make=((n_issue + size - 1) // size) + ((n_recv + size - 1) // size), batch_size=size,
                rounds=out, batches_total=sum(r["total"] for r in out), batches_entered=sum(r["entered"] for r in out),
                all_entered=bool(out) and all(r["closed"] for r in out))


def _voucher_workbook(con, d, rno):
    """One round as the 09-Sep workbook's two voucher sheets."""
    import padwriter                                          # noqa: PLC0415
    st = _voucher_state(con, d)
    rd = [r for r in st["rounds"] if r["round_no"] == rno]
    if not rd:
        return None
    rd = rd[0]
    rs = lambda p_: None if p_ is None else round(p_ / 100.0, 2)          # noqa: E731
    sheets = []
    for kind in ("ISSUE", "RECEIVE"):
        bs = [b for b in rd["batches"] if b["kind"] == kind]
        if not bs:
            continue
        sh = padwriter.Sheet()
        short = kind == "ISSUE"
        sh.text(1, 0, ("VOUCHER 1 · STOCK SHORT — TO BE REDUCED IN MARG" if short else "VOUCHER 2 · STOCK EXCESS — TO BE ADDED IN MARG"), padwriter.TITLE)
        sh.text(2, 0, "Sanjeevni Medicos, Bareilly · stock count #%d of %s · round %d, made %s by %s · one round is never overwritten; a change goes on the next round."
                % (d["count_id"], d["day"], rno, rd["made_text"], rd["made_by"] or "-"), padwriter.NOTE)
        sh.text(3, 0, ("Every product where the shelf holds LESS than Marg says — including the item that left the shelf in a confirmed swap. Marg must be brought DOWN, by CORRECTION, with a STOCK ISSUE voucher."
                       if short else "Every product where the shelf holds MORE than Marg says — including the item that was billed in a confirmed swap, and Marg balances below zero. Marg must be brought UP, by CORRECTION, with a STOCK RECEIVE voucher. This is not income."), padwriter.NOTE)
        sh.text(4, 0, "MARG PRINTS ONLY SIX TO EIGHT LINES ON ONE VOUCHER. So this correction is broken into %d SEPARATE MARG VOUCHER%s of at most %d items each. Enter one batch as one voucher in Marg, print it, check it against the batch here, then move to the next."
                % (len(bs), "" if len(bs) == 1 else "S", st["batch_size"]), padwriter.NOTE)
        r = 6
        for label, val in (("Voucher set no.", "SC%d-R%d-%s" % (d["count_id"], rno, "OUT" if short else "IN")),
                           ("Voucher type", VOUCHER_KIND_TEXT[kind] + (" — reduce in Marg" if short else " — add in Marg")),
                           ("Marg vouchers in this set", "%d  (at most %d items each)" % (len(bs), st["batch_size"])),
                           ("Entered and corrected in Marg by (Amir)", ""), ("All batches printed and checked by", ""),
                           ("Checked by (Dr Manoj Agarwal)", ""), ("Date closed", "")):
            sh.text(r, 0, label, padwriter.BOLD); sh.text(r, 2, val, padwriter.INPUT if not val else padwriter.BOX); r += 1
        r += 1
        sh.text(r, 0, "BATCH SUMMARY — tick each batch off as it is entered and printed", padwriter.SUBHEAD); r += 1
        for i, h in enumerate(("Batch", "Items", "Value of the batch (Rs)", "Marg voucher no.", "Printed & checked (yes)", "Entered on", "Initials")):
            sh.text(r, i, h, padwriter.HEADER)
        r += 1
        for b in bs:
            e = b["entered"] or {}
            sh.text(r, 0, "Batch %d of %d" % (b["batch_no"], b["batches_n"]), padwriter.BOX); sh.num(r, 1, b["n"], padwriter.BOX)
            sh.num(r, 2, rs(b["value_p"]), padwriter.BOX)
            sh.text(r, 3, e.get("no", ""), padwriter.BOX if e else padwriter.INPUT); sh.text(r, 4, "yes" if e else "", padwriter.BOX if e else padwriter.INPUT)
            sh.text(r, 5, e.get("on", ""), padwriter.BOX if e else padwriter.INPUT); sh.text(r, 6, "", padwriter.INPUT)
            r += 1
        sh.text(r, 0, "TOTAL", padwriter.BOLDBOX); sh.num(r, 1, sum(b["n"] for b in bs), padwriter.BOLDBOX); sh.num(r, 2, rs(sum(b["value_p"] for b in bs)), padwriter.BOLDBOX)
        r += 2
        sh.text(r, 0, "HOW TO USE THIS SHEET", padwriter.SUBHEAD); r += 1
        for t in ("•  Yellow cells are the ones to fill in. Everything else is already worked out — do not retype it.",
                  "•  CORRECTION is what must be %s the Marg quantity. MARG AFTER is what Marg must read once the voucher is entered." % ("taken off" if short else "added to"),
                  "•  ONE BATCH = ONE VOUCHER IN MARG. Never mix two batches into one Marg voucher, and never split a batch across two.",
                  "•  After entering a batch, print that Marg voucher and read it against the batch below, line by line. Then record its Marg voucher number on Amir's board (Stock Check → Amir's board → the vouchers) — that is what closes it on the server.",
                  "•  A confirmed swap is always two lines: STOCK ISSUE on the item that left the shelf (this sheet or VOUCHER 1) and STOCK RECEIVE on the item that was billed (VOUCHER 2)."):
            sh.text(r, 0, t, padwriter.NORMAL); r += 1
        r += 1
        heads = ("Family", "Item", "Qty in Marg", "Counted %s" % (d["day"] or ""), "CORRECTION", "Marg after", "Rate used (Rs)", "Value of the correction (Rs)",
                 "Reason / what happened", "Corrected in Marg on", "Initials")
        for i, h in enumerate(heads):
            sh.text(r, i, h, padwriter.HEADER)
        head_row = r
        r += 1
        for b in bs:
            sh.text(r, 0, "MARG VOUCHER  %d  of  %d   —   enter these %d items as ONE voucher in Marg   ·   %s   ·   %s"
                    % (b["batch_no"], b["batches_n"], b["n"], " + ".join(s.upper() for s in b["sections"]), VOUCHER_KIND_TEXT[kind]), padwriter.GROUPYELLOW)
            r += 1
            for l in b["lines"]:
                sh.text(r, 0, l["family"] or l["section"], padwriter.BOX); sh.text(r, 1, l["item"], padwriter.BOX)
                sh.num(r, 2, l["marg_from"], padwriter.BOX); sh.num(r, 3, l["counted"], padwriter.BOX)
                sh.num(r, 4, l["change"], padwriter.BOLDBOX); sh.num(r, 5, l["marg_to"], padwriter.BOX)
                sh.num(r, 6, rs(l["rate_p"]), padwriter.BOX)
                if l["value_p"] is None:
                    sh.text(r, 7, "no value — Marg was below zero" if l["rate_p"] is not None else "not priced", padwriter.BOX)
                else:
                    sh.num(r, 7, rs(l["value_p"]), padwriter.BOX)
                sh.text(r, 8, l["reason"], padwriter.BOX); sh.text(r, 9, (b["entered"] or {}).get("on", ""), padwriter.BOX if b["entered"] else padwriter.INPUT)
                sh.text(r, 10, "", padwriter.INPUT)
                r += 1
            sh.text(r, 0, "Batch %d — %d items, value" % (b["batch_no"], b["n"]), padwriter.BOLD)
            sh.num(r, 4, sum(l["change"] for l in b["lines"]), padwriter.BOLDBOX); sh.num(r, 7, rs(b["value_p"]), padwriter.BOLDBOX)
            r += 2
        sh.text(r, 0, "SIGN-OFF — only when every batch above is entered, printed and checked", padwriter.SUBHEAD); r += 1
        for t in ("Counted by", "Entered and corrected in Marg by (Amir)", "All batches printed and checked by", "Checked by (Dr Manoj Agarwal)", "Date closed"):
            sh.text(r, 0, t, padwriter.BOLD); sh.text(r, 2, "", padwriter.INPUT); r += 1
        sh.widths = {0: 22, 1: 34, 2: 11, 3: 12, 4: 12, 5: 11, 6: 11, 7: 14, 8: 52, 9: 16, 10: 9}
        sh.print_title_rows = (head_row, head_row)
        sheets.append((VOUCHER_SET_TEXT[kind], sh))
    return padwriter.workbook_bytes_multi(sheets)


@bp.route("/api/pad/vouchers/<int:cid>/make", methods=["POST"])
def api_pad_vouchers_make(cid):
    """S301: freeze what is waiting as the next round of Marg vouchers. Idempotent in effect: a
    second press finds nothing waiting."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    d = _pad_report_data(con, cid)
    if d is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    if con.in_transaction:
        con.commit()
    _sec = str((request.get_json(silent=True) or {}).get("section") or "").strip() or None   # S404: {'section': 'Orthotics'} = that section only
    if _sec and _sec not in _SECTION_ORDER:
        return jsonify(ok=False, error="bad_section", message="section must be one of: %s" % ", ".join(sorted(_SECTION_ORDER))), 400
    rno, n = _voucher_make(con, d, u, _sec)
    if not rno:
        return jsonify(ok=True, round_no=None, lines=0, message="Nothing is waiting to go on a voucher.")
    st = _voucher_state(con, d)
    rd = [r for r in st["rounds"] if r["round_no"] == rno][0]
    return jsonify(ok=True, round_no=rno, lines=n, batches=rd["total"],
                   message="Round %d made: %d line%s on %d Marg voucher%s. Download the Excel, enter each voucher in Marg, then record its number here."
                   % (rno, n, "" if n == 1 else "s", rd["total"], "" if rd["total"] == 1 else "s"))


@bp.route("/api/pad/vouchers/<int:cid>/entered", methods=["POST"])
def api_pad_vouchers_entered(cid):
    """S301: one Marg voucher entered -- Marg's own voucher number (and the date), or clear=true to undo.
    Append-only; the voucher number also lands in stock_voucher (S221), the finding's record."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    b = request.get_json(silent=True) or {}
    try:
        rno, bno = int(b.get("round")), int(b.get("batch"))
    except (TypeError, ValueError):
        return jsonify(ok=False, error="bad_request", message="round and batch are needed."), 400
    kind = str(b.get("kind") or "").upper()
    clear = bool(b.get("clear"))
    no = str(b.get("marg_voucher_no") or "").strip()[:40]
    on = now_iso()[:10]                                       # S528 (R1-C14, R3-25): ISO for a NEW row; the page sends no date; readers print through _dmy_any
    if kind not in VOUCHER_KIND_TEXT or (not clear and not no):
        return jsonify(ok=False, error="bad_request", message="Write Marg's voucher number first."), 400
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    _voucher_ensure(con)
    _root, fam, R = _pad_family(con, cid)
    if R is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    r = con.execute("SELECT batches_n, COUNT(*) FROM stock_voucher_line l WHERE count_id=? AND round_no=? AND kind=? AND batch_no=? AND " + _void_sql("l"),
                    (_root, rno, kind, bno)).fetchone()
    if not r or not r[1]:                                     # S537: a voided batch (or none) -- a stale page is told in Hindi
        return jsonify(ok=False, error="no_such_voucher", message="Yeh voucher ab nahi hai."), 400
    checker = _has_role(u, "checker")
    key = (int(rno), str(kind).upper(), int(bno))
    if clear and not checker:                                 # S528 (F-852, D708, charter 13): a take-back is the checker's alone
        return jsonify(ok=False, error="checker_only", message="Yeh aapke liye nahi hai."), 403
    if not checker:                                           # S524 (F-845): a login that is not the checker may enter only a
        try:                                                  # voucher the stage has released to him -- amir_stage's visible; fail closed
            _st = amir_stage(con, _root)
            _vis = set(tuple(k) for k in ((_st or {}).get("visible") or [])) if _st else set()
        except Exception:                                     # noqa: BLE001
            _vis = set()
        if key not in _vis:
            return jsonify(ok=False, error="not_released", message="Yeh voucher abhi aapke liye khula nahi hai."), 403
        if key in _s446_entered(con, _root):                  # S528 (R2-7, R1-N8): no second entry by him -- a wrong number is the checker's clear, then his fresh entry
            return jsonify(ok=False, error="already", message="Yeh voucher likha ja chuka hai."), 409
    at, who = now_iso(), (u or {}).get("user") or ""
    con.execute("INSERT INTO stock_voucher_entered (count_id, round_no, kind, batch_no, marg_voucher_no, entered_on, by_user, at) VALUES (?,?,?,?,?,?,?,?)",
                (_root, rno, kind, bno, "" if clear else no, None if clear else on, who, at))
    if not clear:
        try:
            _f_ensure(con)
            con.execute("INSERT INTO stock_voucher (count_id, voucher_no, voucher_date, note, scan_ref, recorded_by, recorded_at) VALUES (?,?,?,?,?,?,?)",
                        (_root, no, on, "S301 round %d · %s · Marg voucher %d of %d" % (rno, VOUCHER_KIND_TEXT[kind], bno, r[0]), None, who, at))
        except Exception:                                     # noqa: BLE001 -- the S301 record above is the one that counts
            pass
    con.commit()
    if clear:
        return jsonify(ok=True, message="Wapas le liya.")
    try:
        _sq = _voucher_seq(con, _root).get(key)
        title_hi = "%s \u2014 voucher %d" % (VOUCHER_HI.get(kind, kind), _sq[0] if _sq else bno)
    except Exception:                                         # noqa: BLE001
        title_hi = "%s \u2014 voucher %d" % (VOUCHER_HI.get(kind, kind), bno)
    return jsonify(ok=True, message="Likh liya: %s \u2014 Marg number %s" % (title_hi, no))


@bp.route("/api/pad/vouchers/<int:cid>/<int:rno>.xlsx")
def api_pad_vouchers_xlsx(cid, rno):
    """S301: one round of Marg vouchers, as the 09-Sep workbook's VOUCHER 1 - SHORT and VOUCHER 2 - EXCESS."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    d = _pad_report_data(con, cid)
    if d is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    data = _voucher_workbook(con, d, rno)
    if data is None:
        return jsonify(ok=False, error="not_found", message="No round %d on count #%d." % (rno, cid)), 404
    return _xlsx_response(data, "STOCK_COUNT_%s_MARG_VOUCHERS_ROUND_%d.xlsx" % (d["day"] or "", rno))


@bp.route("/api/pad/amir/<int:cid>")
def api_pad_amir_board(cid):
    """S528 (B3, charter 14): ONE light board for every login -- the stage read once and passed down, the words built once
    (_s521_stage_words); the count resolved to its root through _pad_family as the door does (R3-22)."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    _voucher_ensure(con)
    _root, _fam, R = _pad_family(con, cid)
    if R is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    st = amir_stage(con, int(_root))
    return jsonify(ok=True, **_amir_board_light(con, int(_root), u, st))


def _renames_safe(con):
    """S404: the rename memory for Amir's board; empty, never a fault, when the module is not there."""
    try:
        import item_alias                                      # noqa: PLC0415
        return dict(rows=item_alias.rows(con), summary=item_alias.summary(con))
    except Exception as e:                                     # noqa: BLE001
        return dict(rows=[], summary=None, note=str(e)[:120])


@bp.route("/api/pad/rename/tick", methods=["POST"])
def api_pad_rename_tick():
    """S404 (D620): Amir's 'Marg mein badal diya' on one of the 22 renames -- or clear=true to take it back
    (only until Marg's own export has shown the new name). The memory follows the tick: the section map
    (the new name inherits the section), the item spine's name table (kind 'alias'), the S229 rename task."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    b = request.get_json(silent=True) or {}
    old = str(b.get("old") or "").strip()
    if not old:
        return jsonify(ok=False, error="bad_request", message="Which name?"), 400
    con = _db()
    ensure_schema(con)
    try:
        import item_alias                                      # noqa: PLC0415
    except Exception as e:                                     # noqa: BLE001
        return jsonify(ok=False, error="unavailable", message="the rename memory is not loaded: %s" % str(e)[:80]), 503
    who = (u or {}).get("user") or ""
    if b.get("clear"):
        if not _has_role(u, "checker"):                       # S528 (B24, D708, charter 13): a take-back is the checker's alone
            return jsonify(ok=False, error="checker_only", message="Yeh aapke liye nahi hai."), 403
        ok, msg, row = item_alias.untick(con, old, who)
    else:
        ok, msg, row = item_alias.tick(con, old, who)
    if not ok:
        return jsonify(ok=False, error="refused", message=msg), 400
    con.commit()
    return jsonify(ok=True, already=(msg == "already"), row=row, summary=item_alias.summary(con),
                   message=("Pehle hi ho chuka hai." if msg == "already" else
                            ("Wapas le liya." if b.get("clear") else
                             "Tick ho gaya: %s \u2192 %s." % (row["old_name"], row["new_name"]))))


@bp.route("/api/pad/rename/accept", methods=["POST"])
def api_pad_rename_accept():
    """S528 (D709, 4.4): the owner's one tap on a rename QUESTION -- 'Marg prints X; is it the new name?' -- checker only; audited by
    item_alias.accept. A `both` question (old and new both printed) has no Accept: that row waits for Marg to lose the old item (R3-26)."""
    u, err = _require("checker")
    if err:
        return err
    if not _has_role(u, "checker"):
        return jsonify(ok=False, error="checker_only", message="This tap is the owner's."), 403
    b = request.get_json(silent=True) or {}
    try:
        rid = int(b.get("rename_id"))
    except (TypeError, ValueError):
        return jsonify(ok=False, error="bad_request", message="rename_id is needed."), 400
    seen = str(b.get("seen_name") or "").strip()
    if not seen:
        return jsonify(ok=False, error="bad_request", message="seen_name is needed."), 400
    con = _db()
    ensure_schema(con)
    try:
        import item_alias                                      # noqa: PLC0415
    except Exception as e:                                     # noqa: BLE001
        return jsonify(ok=False, error="unavailable", message="the rename memory is not loaded: %s" % str(e)[:80]), 503
    ok, msg, row = item_alias.accept(con, rid, seen, (u or {}).get("user") or "")
    if not ok:
        return jsonify(ok=False, error="refused", message=msg), 400
    con.commit()
    return jsonify(ok=True, row=row, summary=item_alias.summary(con), message="Accepted: Marg's '%s' is %s." % (seen, row["new_name"]))


@bp.route("/api/pad/ortho/<int:cid>.xlsx")
def api_pad_ortho_xlsx(cid):
    """THE ORTHOTICS CLEANUP -- every family, its members, the net, the verdict."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    d = _pad_report_data(con, cid)
    if d is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    rows = []
    for f in d.get("ortho_families") or []:
        for m in f["members"]:
            rows.append([f["key"], m["item"], m["marg"], ("" if m["counted"] is None else m["counted"]), m["diff"] or "", f["net"], f["verdict"], ""])
    return _xlsx_response(_xlsx_rows(
        "ORTHOTICS CLEANUP -- stock count #%d (%s)" % (d["count_id"], d["day"]),
        "One block per FAMILY (the article without its brand). Read the family's NET and VERDICT, not one line: a family that nets to zero was sold as one brand and billed as another. Key NOTHING in Marg from this sheet: a swap you confirm on Try to match is on the Marg cleanup list as its STOCK ISSUE and STOCK RECEIVE lines (S299).",
        ["FAMILY", "ITEM (brand)", "MARG", "SHELF", "DIFF", "FAMILY NET", "VERDICT", "DONE (tick)"],
        rows, {0: 30, 1: 34, 2: 8, 3: 8, 4: 8, 5: 11, 6: 60, 7: 10}),
        "STOCK_COUNT_%s_ORTHOTICS_CLEANUP.xlsx" % (d["day"] or ""))


@bp.route("/api/pad/lookups/<int:cid>.xlsx")
def api_pad_lookups(cid):
    """THE SPECIFIC LOOKUPS FOR AMIR: every span where Marg's figure moved with no
    document on the server -- item, the two export days, the quantity, the question."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    d = _pad_report_data(con, cid)
    if d is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    rows = []
    for x in d["differences"]:
        qs = x.get("lookups") or []
        if qs:
            rows.append([x["item"], x["packing"], x["marg"], x["counted"], x["diff"], " | ".join(qs), "", ""])
    rows.sort(key=lambda r: r[0])
    return _xlsx_response(_xlsx_rows(
        "MARG LEDGER LOOKUPS -- stock count #%d (%s) -- for Amir" % (d["count_id"], d["day"]),
        "Each line is ONE question for Marg's item ledger: open the item, look at the two dates, and write the voucher that moved the quantity (adjustment / correction / late bill / wrong item). Nothing else to do.",
        ["ITEM", "PACKING", "MARG FIGURE", "SHELF COUNT", "CHANGE", "THE QUESTION FOR MARG'S LEDGER", "WHAT THE LEDGER SAYS (write)", "DONE (tick)"],
        rows, {0: 32, 1: 10, 2: 12, 3: 12, 4: 9, 5: 90, 6: 40, 7: 10}),
        "STOCK_COUNT_%s_MARG_LOOKUPS_FOR_AMIR.xlsx" % (d["day"] or ""))


@bp.route("/api/pad/report/<int:cid>")
def api_pad_report(cid):
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    d = _pad_report_data(con, cid)
    if d is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    d["you"] = dict(user=(u or {}).get("user") or "", checker=_has_role(u, "checker"))
    d["desk"] = _desk_totals_safe(con, d)                      # S418 (F-641): the report reads the same five totals
    return jsonify(ok=True, **d)


@bp.route("/page/desk")
def page_desk():
    """THE DECISION DESK -- the owner, 06-Sep-2026, on the lanes page: "too much
    data in a very confusing manner ... too complex and daunting for a human."
    One card at a time, one question, two or three big buttons, nothing to tick;
    the next card comes by itself. The checker's page; the report stays a
    read-only document."""
    u, err = _require("checker")
    if err:
        return err
    from flask import Response                                # noqa: PLC0415
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    cid = request.args.get("count", "").strip()
    if not cid.isdigit():
        cid = str(_newest_root(con) or 0)          # S314: a whole-shop round first
    try:
        with io.open(PAGE_DESK, "r", encoding="utf-8") as fh:
            html = fh.read()
    except IOError:
        return jsonify(ok=False, error="missing", message="stock_desk.html is not beside stock_app.py"), 503
    boot = json.dumps(dict(count_id=int(cid), user=(u or {}).get("user") or "", checker=_may_decide(u)))
    return Response(html.replace("/*__BOOT__*/", "window.BOOT=" + boot + ";"), mimetype="text/html")


@bp.route("/page/amir")
def page_amir():
    """AMIR'S BOARD -- the owner, 06-Sep-2026: "all uploads and downloads to be placed
    on the staff page who is meant for it". What Marg still owes the server (one
    question per item, the exports), the upload box, the vouchers to post, and
    Darpan's lists in turns with the typing board for his answers."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    from flask import Response                                # noqa: PLC0415
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    cid = request.args.get("count", "").strip()
    if not cid.isdigit():
        cid = str(_s446_root(con) or _newest_root(con) or 0)   # S528 (B22): Amir's path opens the count whose vouchers he works
    try:
        with io.open(PAGE_AMIR, "r", encoding="utf-8") as fh:
            html = fh.read()
    except IOError:
        return jsonify(ok=False, error="missing", message="stock_amir.html is not beside stock_app.py"), 503
    boot = json.dumps(dict(count_id=int(cid), user=(u or {}).get("user") or "", checker=_may_decide(u)))
    _s444_board_opened(con, int(cid), u)                  # S444 (F-672): his visit to the board is remembered (the owner's line d)
    html = _s444_board_html(html, (u or {}).get("user") or "")   # S444: BACK to "Amir ka kaam", and who is signed in
    html = html.replace('<div class="card"><h2><span class="n">4</span>', '<div class="card" id="rest"><h2><span class="n">4</span>', 1)   # S446: the card's doors open here
    return Response(html.replace("/*__BOOT__*/", "window.BOOT=" + boot + ";"), mimetype="text/html")


@bp.route("/page/report")
def page_report():
    """The stock-check report -- the count as a document, on the phone and printed."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    from flask import Response                                # noqa: PLC0415
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    cid = request.args.get("count", "").strip()
    if not cid.isdigit():
        cid = str(_newest_root(con) or 0)          # S314: a whole-shop round first
    roots = [r[0] for r in con.execute(
        "SELECT id FROM stock_count WHERE unit=? AND id NOT IN (SELECT count_id FROM stock_count_part) "
        "ORDER BY id DESC LIMIT 12", (_unit,))]
    try:
        with io.open(PAGE_REPORT, "r", encoding="utf-8") as fh:
            html = fh.read()
    except IOError:
        return jsonify(ok=False, error="missing", message="stock_report.html is not beside stock_app.py"), 503
    boot = json.dumps(dict(count_id=int(cid), roots=roots, user=(u or {}).get("user") or "",
                           checker=_has_role(u, "checker")))
    return Response(html.replace("/*__BOOT__*/", "window.BOOT=" + boot + ";"), mimetype="text/html")
# ---- end S227 FINDING REPORT ---------------------------------------------------


# ---- S228 LOSS DESK -----------------------------------------------------------
# The owner, 06-Sep-2026, at the S227 close: "a real assessment of the loss of
# pharmacy from my side, item and qty wise, for my record -- I do the play here."
# HIS page, nobody else's. He ticks the lines he accepts as a real loss; the page
# carries the loss at MRP and at cost; the high-value and high-volume lines sit on
# top so the play starts where the money is. When he is done he SHARES the ticked
# list with Darpan: an A4 portrait sheet of core data only -- item, shortage, MRP,
# loss at MRP, and a total -- frozen the moment it is made, kept on the server as
# the copy that was shared, and never editable afterwards. Darpan's answers may
# recover some of it; each recovery is logged against that shared list and the
# logs feed the next stock check.
# Darpan's lists in turns move here from Amir's board (the owner: "move from here
# to a place where I own it and get it done from Darpan"); the tranche engine
# itself is untouched -- this page drives the same endpoints.
LOSS_SCHEMA = """
CREATE TABLE IF NOT EXISTS stock_loss_tick (
  count_id INTEGER NOT NULL,
  item     TEXT NOT NULL,
  on_      INTEGER NOT NULL DEFAULT 1,
  by_user  TEXT,
  at       TEXT NOT NULL,
  PRIMARY KEY (count_id, item)
);
CREATE TABLE IF NOT EXISTS stock_loss_share (
  id       INTEGER PRIMARY KEY,
  count_id INTEGER NOT NULL,
  no       INTEGER NOT NULL,
  made_at  TEXT NOT NULL,
  made_by  TEXT,
  to_whom  TEXT NOT NULL DEFAULT 'Darpan',
  lines    TEXT NOT NULL,          -- FROZEN JSON, never rewritten
  total_p  INTEGER NOT NULL,
  unpriced INTEGER NOT NULL DEFAULT 0,
  md5      TEXT NOT NULL,
  pdf      TEXT
);
CREATE TABLE IF NOT EXISTS stock_loss_recovery (
  id       INTEGER PRIMARY KEY,
  share_id INTEGER NOT NULL,
  count_id INTEGER NOT NULL,
  item     TEXT NOT NULL,
  kind     TEXT NOT NULL,          -- FOUND | MONEY | ACCEPTED
  units    INTEGER,
  amount_p INTEGER,
  note     TEXT,
  by_user  TEXT,
  at       TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_loss_rec ON stock_loss_recovery(share_id);
"""

LOSS_HIGH_VOLUME_PACKS = 10        # 10 strips (or 10 pcs on a pack-1 item) short = a high-volume line


def _loss_rs(p_):
    """Money the way this page and its sheet print it: Indian grouping, and the
    paise only when there are paise -- the same words the PDF uses, so a figure
    never changes shape between the screen, the message and the print."""
    s = _r_rupees(p_)
    return s[:-3] if s.endswith(".00") else s


def _loss_ensure(con):
    con.executescript(LOSS_SCHEMA)


def _loss_ticks(con, cid):
    """The items the owner has ticked on THIS count, as a set."""
    return {r[0] for r in con.execute(
        "SELECT item FROM stock_loss_tick WHERE count_id=? AND on_=1", (cid,))}


def _loss_row(con, x, st):
    """One shortage, priced both ways, with the per-unit prices the print needs."""
    short = -int(x["diff"])
    mrp_u, msrc = _price_p(con, x["item"], st)
    cost_u = _rate_p(con, x["item"])
    loss_mrp = (-int(x["mrp_p"]) if (x["mrp_p"] is not None and x["mrp_p"] < 0) else None)
    loss_cost = (-int(x["cost_p"]) if (x["cost_p"] is not None and x["cost_p"] < 0) else None)
    return dict(item=x["item"], packing=x["packing"], pack=x["pack"], marg=x["marg"],
                counted=x["counted"], diff=x["diff"], short_units=short,
                short_text=_qw(short, x["pack"]), mrp_unit_p=mrp_u, mrp_source=msrc,
                cost_unit_p=cost_u, loss_mrp_p=loss_mrp, loss_cost_p=loss_cost,
                lane=x["lane"], lane_title=x["lane_title"], why=x["why"],
                word=(x["word"]["label"] if x.get("word") else ""),
                answer=((x["answer"] or {}).get("label") if x.get("answer") else ""),
                sold_fy=x.get("sold_fy"), last_sale=x.get("last_sale"),
                last_purchase=x.get("last_purchase"), salt=x.get("salt") or "",
                consumable=bool(x.get("consumable")), family=x.get("family"),
                life=x.get("life"))


def _loss_sections(rows, st):
    """HIGH VALUE first (the money), HIGH VOLUME next (the quantity), then the rest
    -- the owner: 'high-cost / high-volume on top'. A line appears once only."""
    major = int(st.get("major_p") or 100000)
    hv = [r for r in rows if r["loss_mrp_p"] is not None and r["loss_mrp_p"] >= major]
    seen = {r["item"] for r in hv}
    vol = [r for r in rows if r["item"] not in seen
           and r["short_units"] >= LOSS_HIGH_VOLUME_PACKS * max(1, int(r["pack"] or 1))]
    seen |= {r["item"] for r in vol}
    rest = [r for r in rows if r["item"] not in seen]
    hv.sort(key=lambda r: (-(r["loss_mrp_p"] or 0), r["item"]))
    vol.sort(key=lambda r: (-(r["short_units"] * 1.0 / max(1, int(r["pack"] or 1))), r["item"]))
    rest.sort(key=lambda r: (r["loss_mrp_p"] is None, -(r["loss_mrp_p"] or 0),
                             -(r["short_units"] * 1.0 / max(1, int(r["pack"] or 1))), r["item"]))
    return [dict(key="value", title="Where the money is",
                 blurb="Every shortage worth %s or more at MRP." % _loss_rs(major), rows=hv),
            dict(key="volume", title="Where the quantity is",
                 blurb="%d or more short, and not already above." % LOSS_HIGH_VOLUME_PACKS, rows=vol),
            dict(key="rest", title="The rest of the shortages",
                 blurb="Smaller lines, largest value first.", rows=rest)]


def _loss_recoveries(con, cid):
    out = {}
    for r in con.execute("SELECT id, share_id, item, kind, units, amount_p, note, by_user, at "
                         "FROM stock_loss_recovery WHERE count_id=? ORDER BY id", (cid,)):
        out.setdefault(int(r[1]), []).append(
            dict(id=r[0], item=r[2], kind=r[3], units=r[4], amount_p=r[5], note=r[6] or "",
                 by=r[7] or "", at=r[8], at_text=_r_stamp(r[8])))
    return out


def _loss_share_value(lines, recs):
    """What a shared list has recovered so far: money logged, plus stock found
    valued at the MRP that was ON the shared sheet -- never a fresh price."""
    unit = {l["item"]: (l.get("mrp_unit_p") or 0) for l in lines}
    money = sum(int(r["amount_p"] or 0) for r in recs if r["kind"] == "MONEY")
    found_u = sum(int(r["units"] or 0) for r in recs if r["kind"] == "FOUND")
    found_p = sum(int(r["units"] or 0) * unit.get(r["item"], 0) for r in recs if r["kind"] == "FOUND")
    return dict(money_p=money, found_units=found_u, found_p=found_p,
                recovered_p=money + found_p,
                answered=len({r["item"] for r in recs}))


def _loss_shares(con, cid):
    recs = _loss_recoveries(con, cid)
    out = []
    for r in con.execute("SELECT id, no, made_at, made_by, to_whom, lines, total_p, unpriced, md5 "
                         "FROM stock_loss_share WHERE count_id=? ORDER BY no", (cid,)):
        lines = json.loads(r[5])
        mine = recs.get(int(r[0]), [])
        out.append(dict(id=r[0], no=r[1], made_at=r[2], made_text=_r_stamp(r[2]), made_by=r[3] or "",
                        to_whom=r[4], lines=lines, items=len(lines), total_p=r[6], unpriced=r[7],
                        md5=r[8], recoveries=mine, got=_loss_share_value(lines, mine),
                        pdf="/finance/stock/api/loss/share/%d.pdf" % r[0]))
    return out


def _loss_board(con, cid):
    d = _pad_report_data(con, cid)
    if d is None:
        return None
    _loss_ensure(con)
    st = d["settings"]
    rows = [_loss_row(con, x, st) for x in d["differences"] if x["diff"] < 0]
    ticks = _loss_ticks(con, cid)
    for r in rows:
        r["ticked"] = r["item"] in ticks
    shares = _loss_shares(con, cid)
    onsheet = {}
    for sh in shares:
        for l in sh["lines"]:
            onsheet.setdefault(l["item"], (sh["no"], l))
    for r in rows:
        r["shared"] = r["item"] in onsheet
        if r["shared"]:
            no, l = onsheet[r["item"]]
            r["sheet_no"] = no
            r.update(short_units=l["short_units"], short_text=l["short_text"],
                     mrp_unit_p=l["mrp_unit_p"], loss_mrp_p=l["loss_mrp_p"],
                     cost_unit_p=l["cost_unit_p"], loss_cost_p=l["loss_cost_p"], frozen=True)
            # what has already come back ON THIS LINE, so a row never reads gross
            # while the top of the page reads net
            back = 0
            for sh in shares:
                for rec in sh["recoveries"]:
                    if rec["item"] != r["item"]:
                        continue
                    if rec["kind"] == "MONEY":
                        back += int(rec["amount_p"] or 0)
                    elif rec["kind"] == "FOUND":
                        back += int(rec["units"] or 0) * (l.get("mrp_unit_p") or 0)
            r["back_p"] = back or None
    # what is still IN HIS HANDS: never a line already handed over
    live = [r for r in rows if not r["shared"]]
    picked = [r for r in live if r["ticked"]]
    tot = dict(lines=len(rows), open_lines=len(live), ticked=len(picked),
               mrp_p=sum(r["loss_mrp_p"] or 0 for r in picked),
               cost_p=sum(r["loss_cost_p"] or 0 for r in picked),
               unpriced=sum(1 for r in picked if r["loss_mrp_p"] is None),
               all_mrp_p=sum(r["loss_mrp_p"] or 0 for r in live),
               all_cost_p=sum(r["loss_cost_p"] or 0 for r in live),
               all_unpriced=sum(1 for r in live if r["loss_mrp_p"] is None),
               whole_mrp_p=sum(r["loss_mrp_p"] or 0 for r in rows),
               recovered_p=sum(sh["got"]["recovered_p"] for sh in shares),
               shared_p=sum(sh["total_p"] for sh in shares))
    tot["standing_p"] = tot["shared_p"] - tot["recovered_p"]
    tr = _tranches(con, cid)
    taken = {i for t in tr for i in t["items"]}
    pool = dict(med=len([x for x in _tranche_pool(d, "med") if x["item"] not in taken]),
                ortho=len([x for x in _tranche_pool(d, "ortho") if x["item"] not in taken]))
    return dict(count_id=d["count_id"], day=d["day"], when=d["when"], as_on=d["as_on"],
                closed=d.get("closed"), sections=_loss_sections(rows, st), totals=tot,
                shares=shares, tranches=tr, pool=pool,
                reasons=[dict(n=i + 1, key=k, en=REASON_ENGLISH[k], hi=STAFF_REASONS.get(k, ""))
                         for i, k in enumerate(REASON_NUMBERS)],
                differences=[dict(item=x["item"], pack=x["pack"], marg=x["marg"], counted=x["counted"],
                                  answer=((x["answer"] or {}).get("label") if x.get("answer") else ""))
                             for x in d["differences"]],
                links=dict(desk="/finance/stock/page/desk?count=%d" % d["count_id"],
                           report="/finance/stock/page/report?count=%d" % d["count_id"],
                           amir=d["links"]["amir_page"]))


# ---------------------------------------------------------------------------
# S299 THE STOCK CHECK HUB -- the owner, 17-Sep-2026: "can this URL be accessed from
# a tile in my portal page? If not, that is the proper place for it, not these
# fragmented and hidden URLs. Make a stock check tile and populate the entire flow
# there." The portal's Stock Check tile opens this page: one count, every step in
# the order it happens, each with where it stands and the one door that does it.
# Nothing here computes anew -- it reads the report, the lists, the words.
# ---------------------------------------------------------------------------
def _hub_rs(p_):
    return "" if p_ is None else _loss_rs(p_).replace(" ", "\u00a0")      # Rs and the figure never part on a narrow column


def _hub_match_rows(props):
    out = []
    for p in props:
        out.append(dict(kind=p["kind"], family=p["family"], short=p["short"], over=p["over"], qty=p["qty"],
                        qty_text=_qw(p["qty"], p["short_pack"]),
                        rate_left=(None if p["rate_left_p"] is None else _hub_rs(p["rate_left_p"] * (p["short_pack"] if p["kind"] == "med" else 1))),
                        rate_billed=(None if p["rate_billed_p"] is None else _hub_rs(p["rate_billed_p"] * (p["over_pack"] if p["kind"] == "med" else 1))),
                        per=("strip" if p["kind"] == "med" and (p["short_pack"] or 1) > 1 else "each"),
                        gap=(None if p["gap_p"] is None else _hub_rs(abs(p["gap_p"]) * (p["short_pack"] if p["kind"] == "med" else 1))),
                        close=p["close_text"], answer=p.get("answer") or "", settled=bool(p.get("settled")),
                        by_words=bool(p.get("words")) and not p.get("answer"),
                        answered_by=p.get("answered_by") or "", answered_text=(_r_stamp(p["answered_at"]) + " IST") if p.get("answered_at") else ""))
    return out


# ---------------------------------------------------------------------------
# S304 THE PROOF -- step 7 of the stock check. S524 (D706): _proof_state, _proof_pur_to and _proof_basis are RETIRED -- the one
# judgment is the stage proof (_s446_proof, read from the spine; hub step 7 reads _s524_hub_proof); only _proof_day_key stays, for its
# three callers. The S304 words, for the record: "the next Marg stock export after the vouchers must
# read shelf plus movement". Movement is not ours to guess, so the test is the one the server can
# make exactly: for each item, DRIFT = Marg's figure minus our computed figure (same basis), taken
# on the last as-on day with both feeds BEFORE the first voucher was entered (R) and on the first
# as-on day with both feeds AFTER the last one (L). Sales, purchases and returns move both figures
# alike, so the drift moves only when Marg was changed without a document -- by a voucher. The item
# is proven when drift(L) - drift(R) equals what its entered voucher lines moved. Nothing here writes;
# the count's sealed figures are never touched. (Step 7 used to read "done" from the COUNTING close
# of 06-Sep, which is a different thing -- corrected here.)
# ---------------------------------------------------------------------------
def _proof_day_key(as_on):
    s = str(as_on or "")
    return s[6:10] + s[3:5] + s[0:2] if len(s) == 10 else ""


# (S524: _proof_pur_to, _proof_basis and the whole-count proof stood here until 11-Oct-2026 -- retired; see the S524 block at the end.)


# ---------------------------------------------------------------------------
# S308 WHAT DARPAN IS ASKED, WITH THE EVIDENCE ALREADY GATHERED -- step 8 of the stock check.
# The owner marks a line "to pursue" and Darpan is asked whether it was sold without a bill. Until now
# the question went to him bare. The server already holds the sale lines and the purchase lines, so for
# each pursued line it says, before he is asked: how much of this item sold in the 30 days before the
# count and on how many bills, when it last sold, whether anything has sold since the count, and when it
# was last bought. An item that never sells is a different question from one that sells every day.
# Reads only -- no table, no decision. His answer is still evidence and the owner's tap still decides.
# ---------------------------------------------------------------------------
PURSUE_WINDOW_DAYS = 30


def _pursue_sales(con, item, ps, a_iso, b_iso):
    """(units, bills, last date) sold in [a, b]; returns are netted off the units."""
    sk = _sale_key(item)
    _sks = _alias_sale_keys(con, item)                        # S404: the ticked new name's keys too
    units = 0
    bills = set()
    last = ""
    for r in _s695_sale_rows(con, a_iso, b_iso, keys=_sks):                  # S695: the spine's lines
        u = _sale_units(r[2], ps)
        if r[1]:
            units -= u
        else:
            units += u
            bills.add(r[0])
            last = max(last, str(r[3] or ""))
    return units, len(bills), last


def _pursue_card(con, d, x):
    """S308: the evidence that rides with one pursued line. Never raises."""
    out = dict(item=x["item"], short_text=_qw(-int(x["diff"] or 0), x.get("pack")), before_units=0, before_bills=0,
               before_text="", since_units=0, since_text="", last_sale="", last_buy="", last_buy_qty="", lines=[])
    try:
        day_iso = _dmy_to_iso(d.get("day")) or ""
        if not day_iso:
            return out
        ps = int(x.get("pack") or 1)
        a = (dt.date(int(day_iso[:4]), int(day_iso[5:7]), int(day_iso[8:10])) - dt.timedelta(days=PURSUE_WINDOW_DAYS)).isoformat()
        bu, bb, bl = _pursue_sales(con, x["item"], ps, a, day_iso)
        today = dt.date.today().isoformat()
        su, _sb, sl = _pursue_sales(con, x["item"], ps, day_iso, today)
        out.update(before_units=bu, before_bills=bb, before_text=_qw(bu, ps), since_units=su,
                   since_text=_qw(su, ps), last_sale=(sl or bl or ""))
        r = con.execute("SELECT bill_date, qty, free, packing FROM purchase_line WHERE item=? AND bill_date<=? "
                        "ORDER BY bill_date DESC LIMIT 1", (x["item"], today)).fetchone()
        if r:
            out["last_buy"] = r[0] or ""
            try:
                out["last_buy_qty"] = _qw(int(float(r[1] or 0)) * ps + int(float(r[2] or 0)) * ps, ps)
            except (TypeError, ValueError):
                out["last_buy_qty"] = ""
        lines = []
        if bb:
            lines.append("sold %s on %d bill%s in the %d days before the count (last %s)"
                         % (out["before_text"], bb, "" if bb == 1 else "s", PURSUE_WINDOW_DAYS, _r_dmy(bl)))
        else:
            lines.append("NOT SOLD ONCE in the %d days before the count -- a shortage here is not a counter sale"
                         % PURSUE_WINDOW_DAYS)
        lines.append(("sold %s since the count (last %s)" % (out["since_text"], _r_dmy(sl))) if su
                     else "nothing sold since the count")
        if out["last_buy"]:
            lines.append("last bought %s%s" % (_r_dmy(out["last_buy"]), (" -- " + out["last_buy_qty"]) if out["last_buy_qty"] else ""))
        for q in (x.get("lookups") or [])[:2]:
            lines.append(q)
        out["lines"] = lines
    except Exception:                                         # noqa: BLE001 -- evidence is never worth a broken page
        return out
    return out


def _pursue_cards(con, d):
    """Every line the owner has marked to pursue, with its evidence, worst first."""
    xs = [x for x in d["differences"] if (x.get("word") or {}).get("action") == "RECOVER"]
    xs.sort(key=lambda x: (-(abs(int(x.get("mrp_p") or 0))), x["item"]))
    return [_pursue_card(con, d, x) for x in xs[:40]]


def _pursue_block(con, d, tot):
    """S312 (D471, D544).  Step 8 of the hub, with its missing half.

    Before S312 this step could show only 'waiting' and 'now': the evidence was
    gathered (S308) and the question was asked, but there was nowhere to record
    an answer, so the hub's last step stayed amber for ever and the count never
    visibly finished.  The claim queue is that door.

    Three things happen here, in this order, and all three are derived -- none
    of them invents anything the owner did not say:

      1. the queue is brought into step with his words.  Every line whose word
         is RECOVER has a live claim; every live claim whose line no longer
         carries that word is withdrawn, not deleted.  Idempotent, so reading
         the page twice changes nothing.
      2. the sweep runs (claim_queue.sweep): a later count that finds the item
         agreeing settles the claim by itself; a credit note is recorded as a
         candidate and closes nothing; the purchase-return rule is written and
         asleep until a return is actually stored on this box.
      3. step 8 gets a state that can reach DONE -- when every pursued line has
         a claim in a terminal state (D544).

    It writes on a read, which is deliberate and narrow: everything written is a
    function of the owner's own decisions, the page is his alone, and a failure
    here must never take the hub down -- hence the single guard around the lot.
    """
    cards = _pursue_cards(con, d)
    out = dict(lines=tot["pursue"], cards=cards,
               state=("wait" if not tot["pursue"] else "now"),
               claims=[], summary=None, queue_ok=bool(CLAIM_QUEUE_OK),
               returns_stored=False,
               note=("" if CLAIM_QUEUE_OK else "The claim queue is not loaded on this box."))
    if not CLAIM_QUEUE_OK:
        return out
    try:
        root = int(d.get("count_id") or 0) or int(d.get("root") or 0)
        if not root:
            return out
        pursued = [dict(item=x["item"],
                        short_qty=(-int(x["diff"]) if (x.get("diff") or 0) < 0 else None),
                        value_p=(-int(x["mrp_p"]) if (x.get("mrp_p") is not None and x["mrp_p"] < 0) else None),
                        word_at=(x.get("word") or {}).get("at"))
                   for x in d["differences"] if (x.get("word") or {}).get("action") == "RECOVER"]
        who = "hub"
        _cq.sync_from_words(con, root, pursued, who)
        _cq.sweep(con)
        con.commit()
        out["claims"] = _cq.lines(con, root)
        out["summary"] = _cq.summary(con, root)
        out["returns_stored"] = bool(_cq._returns_available(con))
        out["state"] = _cq.step8_state(con, root, tot["pursue"])
    except Exception:
        # the hub renders with S308's behaviour and says so, rather than 500
        out["note"] = "The claim queue could not be read; the evidence below is unchanged."
    return out


def _ortho_section_safe(con, d):
    """S404 (D619/D620): the orthotic section for the hub -- stockmatch.section_state; a fault here never
    takes the hub down."""
    try:
        import stockmatch                                      # noqa: PLC0415
        return stockmatch.section_state(con, d, for_owner=True)
    except Exception as e:                                     # noqa: BLE001
        return dict(ok=False, note="The orthotic section could not be read: %s" % str(e)[:160])


def _hub_data(con, cid):
    d = _pad_report_data(con, cid)
    if d is None:
        return None
    root = d["count_id"]
    props = d.get("matches") or []
    diffs = d["differences"]
    tr = _tranches(con, root)
    taken = {i for t in tr for i in t["items"]}
    # 2 -- the swaps, and the bridge the S235 lesson asks for (short at the count, taken out, still short)
    short0 = sum(-int(x.get("mrp_p_count_day", x["mrp_p"])) for x in diffs
                 if int(x.get("diff_count_day", x["diff"])) < 0 and x.get("mrp_p_count_day", x["mrp_p"]) is not None)
    short1 = sum(-int(x["mrp_p"]) for x in diffs if x["diff"] < 0 and x["mrp_p"] is not None)
    unpriced = sum(1 for x in diffs if int(x.get("diff_count_day", x["diff"])) < 0 and x.get("mrp_p_count_day", x["mrp_p"]) is None)
    yes = [p for p in props if p.get("answer") == "YES"]
    m_open = [p for p in props if not p.get("settled")]
    match = dict(total=len(props), answered=sum(1 for p in props if p.get("settled")), open=len(m_open),
                 yes=len(yes), no=sum(1 for p in props if p.get("answer") == "NO"),
                 yes_units=sum(p["qty"] for p in yes), units=sum(p["qty"] for p in props if p["kind"] == "ortho"),
                 rows=_hub_match_rows(props), short_count_day=_hub_rs(short0), taken_out=_hub_rs(short0 - short1),
                 still_short=_hub_rs(short1), unpriced=unpriced,
                 state=("done" if props and not m_open else ("now" if props else "done")))
    # 3 -- Darpan's lists
    pool = dict(med=len([x for x in _tranche_pool(d, "med") if x["item"] not in taken]),
                ortho=len([x for x in _tranche_pool(d, "ortho") if x["item"] not in taken]))
    hold = _tranche_hold(d, "med")
    out_with = [t for t in tr if not t["returned_at"]]
    lists = dict(tranches=tr, pool=pool, hold=hold, with_darpan=len(out_with),
                 state=("wait" if hold else ("done" if tr and not out_with and not pool["med"] and not pool["ortho"] else "now")))
    # 4 -- Amir types the answers
    back = [t for t in tr if t["returned_at"]]
    back_items = {i for t in back for i in t["items"]}
    typed = sum(1 for x in diffs if x["item"] in back_items and x.get("answer"))
    answers = dict(returned=len(back), items=len(back_items), typed=typed,
                   state=("wait" if not back else ("done" if typed >= len(back_items) else "now")))
    # 5 -- the owner's word on each line, and the loss
    tot = d["totals"]
    words = dict(written_off=tot["written_off"], written_off_rs=_hub_rs(tot["written_off_p"]), pursue=tot["pursue"],
                 pursue_rs=_hub_rs(tot["pursue_p"]), parked=tot["parked"], parked_rs=_hub_rs(tot["parked_p"]),
                 explained=tot["explained"], open=tot["open"], open_rs=_hub_rs(tot["open_p"]),
                 state=("wait" if match["state"] != "done" else ("done" if not tot["open"] else "now")))
    # 6 -- what goes back into Marg
    sv, wv = _swap_vouchers(d), _word_vouchers(d)             # S299: a confirmed swap is on the vouchers at once
    vouchers = dict(swap_issue=sum(1 for v in sv if v["voucher"] == "ISSUE"), swap_receive=sum(1 for v in sv if v["voucher"] == "RECEIVE"),
                    swap_units=sum(v["qty"] for v in sv if v["voucher"] == "ISSUE"),
                    issue=sum(1 for x in wv if x["word"]["action"] == "WRITE_OFF"),
                    fix=sum(1 for x in wv if x["word"]["action"] in ("MARG_FIX", "EXPLAINED")),
                    state=("now" if (sv or not tot["open"]) else "wait"))
    vm = _voucher_state(con, d)                               # S301: what is not yet on a voucher, and the vouchers entered
    vouchers.update(pending=len(vm["pending"]), would_make=vm["would_make"], rounds=len(vm["rounds"]),
                    batches_total=vm["batches_total"], batches_entered=vm["batches_entered"],
                    last_xlsx=(vm["rounds"][-1]["xlsx"] if vm["rounds"] else ""))
    if vm["pending"] or vm["batches_entered"] < vm["batches_total"]:
        vouchers["state"] = "now"
    elif vm["rounds"] and not tot["open"]:
        vouchers["state"] = "done"
    # 7 -- the proof, 8 -- the lines to pursue
    return dict(ok=True, count_id=root, day=d["day"], as_on=d["as_on"], bill_no=d["bill_no"], bill_date=d["bill_date_text"],
                counted_by=d["counted_by"], entered_by=d["entered_by"], counted=d["counted"], agreed=d["agreed"],
                differed=d["differed"], not_counted=d["not_counted"], seal_ok=d["seal_ok"], closed=d.get("closed"),
                sealed_text=", ".join(s["sealed_text"] for s in d["seals"] if s.get("finding_no")) or "",
                match=match, lists=lists, answers=answers, words=words, vouchers=vouchers,
                proof=_s524_hub_proof(con, root, d),               # S304 / S524: the stage proof (amir_stage), read from the spine -- one judgment
                pursue=_pursue_block(con, d, tot),   # S308 evidence + S312 the claim queue
                ortho=_ortho_section_safe(con, d),   # S404: the orthotic section -- Darpan's answers, the orthotic round, the verdict
                desk=_desk_totals_safe(con, d),      # S418 (F-641): THE five totals -- the same function the desk and the record print
                links=dict(report="/finance/stock/page/report?count=%d" % root, diffs_pdf=d["links"]["diffs_pdf"],
                           desk="/finance/stock/page/desk?count=%d" % root, loss=d["links"]["loss_page"],
                           **_statement_links_safe(con, root),                # S431: the statement (live) and its latest frozen copy
                           amir=d["links"]["amir_page"], cleanup=d["links"]["cleanup"], ortho=d["links"]["ortho"],
                           drift="/finance/stock/page/drift", count="/finance/stock/page/count",
                           match_xlsx="/finance/stock/api/pad/match/%d.xlsx" % root))


@bp.route("/page/hub")
def page_hub():
    """THE STOCK CHECK TILE OPENS HERE (S299). The owner's page; anyone else who holds
    the tile is taken to the counting screen, exactly where the tile used to go."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    from flask import Response, redirect                      # noqa: PLC0415
    if not _may_decide(u):
        return redirect("/finance/stock/page/count", code=302)
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    cid = request.args.get("count", "").strip()
    if not cid.isdigit():
        cid = str(_newest_root(con) or 0)          # S314: a whole-shop round first
    try:
        with io.open(PAGE_HUB, "r", encoding="utf-8") as fh:
            html = fh.read()
    except IOError:
        return jsonify(ok=False, error="missing", message="stock_hub.html is not beside stock_app.py"), 503
    boot = json.dumps(dict(count_id=int(cid), user=(u or {}).get("user") or ""))
    return Response(html.replace("/*__BOOT__*/", "window.BOOT=" + boot + ";"), mimetype="text/html",
                    headers={"Cache-Control": "no-store"})


@bp.route("/api/pad/hub/<int:cid>")
def api_pad_hub(cid):
    u, err = _require("checker")
    if err:
        return err
    if not _may_decide(u):
        return jsonify(ok=False, error="forbidden", message="This page is the owner's."), 403
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    d = _hub_data(con, cid)
    if d is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    return jsonify(**d)


def match_answer(con, d, short, over, answer, note, who):
    """S404 (D619): THE ONE DOOR for an answer on a proposed pair -- the owner's hub and Darpan's 'Stock
    milaan' both land here. Append-only; only a pair the engine proposes today can be answered.
    Returns (ok, message, error_code)."""
    p = [m for m in d.get("matches") or [] if m["short"] == short and m["over"] == over]
    if not p:
        return False, "That pair is not proposed on this count.", "no_such_pair"
    con.execute("INSERT INTO stock_match (count_id, short_item, over_item, qty, answer, note, by_user, at) VALUES (?,?,?,?,?,?,?,?)",
                (d["count_id"], short, over, int(p[0]["qty"]), answer, note or None, who or "", now_iso()))
    con.commit()
    msg = {"YES": "Swap confirmed: %s billed for %s." % (over, short), "NO": "Not a swap: %s stays short." % short,
           "OPEN": "Answer taken back."}[answer]
    return True, msg, ""


@bp.route("/api/pad/match/<int:cid>", methods=["POST"])
def api_pad_match(cid):
    """The owner's YES or NO on one proposed swap -- or OPEN to take the answer back.
    Append-only; only a pair the engine proposes today can be answered."""
    u, err = _require("checker")
    if err:
        return err
    if not _may_decide(u):
        return jsonify(ok=False, error="forbidden", message="Only the doctor confirms a swap."), 403
    b = request.get_json(silent=True) or {}
    short, over = str(b.get("short") or "").strip(), str(b.get("over") or "").strip()
    answer = str(b.get("answer") or "").upper().strip()
    note = (b.get("note") or "").strip()[:200]
    if answer not in ("YES", "NO", "OPEN") or not short or not over:
        return jsonify(ok=False, error="bad_request", message="short, over and YES / NO / OPEN are needed."), 400
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    d = _pad_report_data(con, cid)
    if d is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    ok, msg, code = match_answer(con, d, short, over, answer, note, (u or {}).get("user") or "")   # S404: the one door
    if not ok:
        return jsonify(ok=False, error=code, message=msg), 400
    return jsonify(ok=True, answer=answer, message=msg)


@bp.route("/api/pad/match/<int:cid>.xlsx")
def api_pad_match_xlsx(cid):
    """TRY TO MATCH, as the 09-Sep workbook's sheet of that name -- with his answers."""
    u, err = _require("checker")
    if err:
        return err
    if not _may_decide(u):
        return jsonify(ok=False, error="forbidden", message="This sheet is the owner's."), 403
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    h = _hub_data(con, cid)
    if h is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    rows = []
    for kind, title in (("ortho", "ORTHOTICS -- by product, then the nearest size"), ("med", "MEDICINES -- the same salt in Marg")):
        rs = [r for r in h["match"]["rows"] if r["kind"] == kind]
        if not rs:
            continue
        rows.append([title, "", "", "", "", "", "", "", ""])
        for r in rs:
            rows.append([r["family"], r["short"], r["over"], r["qty_text"], r["rate_left"] or "not priced",
                         r["rate_billed"] or "not priced", r["gap"] or "", r["close"],
                         {"YES": "yes", "NO": "no"}.get(r["answer"], "decided on the desk" if r["by_words"] else "")])
    rows.append(["Short at the count", h["match"]["short_count_day"], "", "", "", "", "", "", ""])
    rows.append(["Taken out by confirmed swaps", h["match"]["taken_out"], "", "", "", "", "", "", ""])
    rows.append(["Still short", h["match"]["still_short"], "", "", "", "", "", "", ""])
    return _xlsx_response(_xlsx_rows(
        "TRY TO MATCH -- WAS THE WRONG ITEM BILLED? -- stock count #%d (%s)" % (h["count_id"], h["day"] or ""),
        "Where one product is short and its near neighbour is over, the likely story is not theft but a counter error: one item left the shelf and a different one was billed. Pairing them cancels two mistakes instead of writing off both. A pairing is a SUGGESTION until it is confirmed.",
        ["Family", "Item that is SHORT", "Item that is EXTRA", "Qty", "Rate of the item that left", "Rate of the item billed",
         "Difference per piece", "How close", "Confirmed? (yes / no)"],
        rows, {0: 24, 1: 32, 2: 32, 3: 10, 4: 14, 5: 14, 6: 12, 7: 16, 8: 18}),
        "STOCK_COUNT_%s_TRY_TO_MATCH.xlsx" % (h["day"] or ""))


@bp.route("/page/loss")
def page_loss():
    """THE OWNER'S LOSS DESK (D389). His page: he ticks, the totals follow, the
    shared sheet is frozen. The checker only -- no staff eye on this."""
    u, err = _require("checker")
    if err:
        return err
    if not _may_decide(u):
        return jsonify(ok=False, error="forbidden", message="This page is the owner's."), 403
    from flask import Response                                # noqa: PLC0415
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    _loss_ensure(con)
    cid = request.args.get("count", "").strip()
    if not cid.isdigit():
        cid = str(_newest_root(con) or 0)          # S314: a whole-shop round first
    try:
        with io.open(PAGE_LOSS, "r", encoding="utf-8") as fh:
            html = fh.read()
    except IOError:
        return jsonify(ok=False, error="missing", message="stock_loss.html is not beside stock_app.py"), 503
    boot = json.dumps(dict(count_id=int(cid), user=(u or {}).get("user") or "", checker=True))
    return Response(html.replace("/*__BOOT__*/", "window.BOOT=" + boot + ";"), mimetype="text/html")


@bp.route("/api/loss/<int:cid>")
def api_loss_board(cid):
    u, err = _require("checker")
    if err:
        return err
    if not _may_decide(u):
        return jsonify(ok=False, error="forbidden", message="This page is the owner's."), 403
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    d = _loss_board(con, cid)
    if d is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    return jsonify(ok=True, **d)


@bp.route("/api/loss/<int:cid>/tick", methods=["POST"])
def api_loss_tick(cid):
    """{items:[...], on:true|false}. A tick is the owner's, and only his."""
    u, err = _require("checker")
    if err:
        return err
    if not _may_decide(u):
        return jsonify(ok=False, error="forbidden", message="This page is the owner's."), 403
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    _loss_ensure(con)
    b = request.get_json(silent=True) or {}
    on = 1 if b.get("on", True) else 0
    items = [str(i).strip() for i in (b.get("items") or []) if str(i).strip()]
    if not items:
        return jsonify(ok=False, error="empty", message="No item named."), 400
    who, at = (u or {}).get("user") or "", now_iso()
    for it in items:
        con.execute("INSERT INTO stock_loss_tick (count_id, item, on_, by_user, at) VALUES (?,?,?,?,?) "
                    "ON CONFLICT(count_id, item) DO UPDATE SET on_=excluded.on_, by_user=excluded.by_user, at=excluded.at",
                    (cid, it, on, who, at))
    con.commit()
    d = _loss_board(con, cid)
    return jsonify(ok=True, totals=(d or {}).get("totals"),
                   message="%d line%s %s." % (len(items), "" if len(items) == 1 else "s",
                                              "ticked" if on else "un-ticked"))


@bp.route("/api/loss/<int:cid>/share", methods=["POST"])
def api_loss_share(cid):
    """FREEZE the ticked lines into the sheet shared with Darpan: the JSON is
    written once and never rewritten, the PDF is built from it and kept on the
    server, and the md5 of the frozen JSON is the sheet's fingerprint."""
    u, err = _require("checker")
    if err:
        return err
    if not _may_decide(u):
        return jsonify(ok=False, error="forbidden", message="This page is the owner's."), 403
    import hashlib                                            # noqa: PLC0415
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    _loss_ensure(con)
    d = _loss_board(con, cid)
    if d is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    picked = [r for s in d["sections"] for r in s["rows"] if r["ticked"] and not r["shared"]]
    if not picked:
        already = any(r["ticked"] for s in d["sections"] for r in s["rows"])
        return jsonify(ok=False, error="empty",
                       message=("Every line you have marked is already on a sheet with him."
                                if already else
                                "Mark the lines you want on the sheet first.")), 400
    lines = [dict(item=r["item"], packing=r["packing"], pack=r["pack"], marg=r["marg"],
                  counted=r["counted"], short_units=r["short_units"], short_text=r["short_text"],
                  mrp_unit_p=r["mrp_unit_p"], mrp_source=r["mrp_source"],
                  loss_mrp_p=r["loss_mrp_p"], cost_unit_p=r["cost_unit_p"],
                  loss_cost_p=r["loss_cost_p"]) for r in picked]
    frozen = json.dumps(lines, sort_keys=True, separators=(",", ":"))
    md5 = hashlib.md5(frozen.encode("utf-8")).hexdigest()
    total = sum(l["loss_mrp_p"] or 0 for l in lines)
    unpriced = sum(1 for l in lines if l["loss_mrp_p"] is None)
    no = 1 + int(con.execute("SELECT COALESCE(MAX(no),0) FROM stock_loss_share WHERE count_id=?",
                             (cid,)).fetchone()[0])
    to_whom = (request.get_json(silent=True) or {}).get("to") or "Darpan"
    cur = con.execute("INSERT INTO stock_loss_share (count_id, no, made_at, made_by, to_whom, lines, "
                      "total_p, unpriced, md5) VALUES (?,?,?,?,?,?,?,?,?)",
                      (cid, no, now_iso(), (u or {}).get("user") or "", str(to_whom)[:40],
                       frozen, total, unpriced, md5))
    sid = int(cur.lastrowid)
    con.commit()
    kept = _loss_share_write(con, cid, sid)
    return jsonify(ok=True, share_id=sid, no=no, md5=md5[:8], kept=bool(kept),
                   pdf="/finance/stock/api/loss/share/%d.pdf" % sid,
                   message="Sheet %d made and frozen: %d item%s, %s at MRP. Print it for %s."
                           % (no, len(lines), "" if len(lines) == 1 else "s", _loss_rs(total), to_whom))


def _loss_share_row(con, sid):
    r = con.execute("SELECT id, count_id, no, made_at, made_by, to_whom, lines, total_p, unpriced, md5, pdf "
                    "FROM stock_loss_share WHERE id=?", (sid,)).fetchone()
    if not r:
        return None
    return dict(id=r[0], count_id=r[1], no=r[2], made_at=r[3], made_text=_r_stamp(r[3]),
                made_by=r[4] or "", to_whom=r[5], lines=json.loads(r[6]), total_p=r[7],
                unpriced=r[8], md5=r[9], pdf=r[10])


def _loss_share_pdf(con, sid):
    """The bytes of a shared sheet: the kept copy if it is on disk, else built
    from the FROZEN json and kept now. Never from live prices."""
    s = _loss_share_row(con, sid)
    if s is None:
        return None, None
    d = os.path.join(_pad_archive_dir(con), "loss_shares")
    path = os.path.join(d, "%s.pdf" % s["md5"])
    if os.path.exists(path):
        try:
            with io.open(path, "rb") as fh:
                return fh.read(), s
        except IOError:
            pass
    import pad_receipt                                        # noqa: PLC0415
    pdf = pad_receipt.render_loss_share(s)
    try:
        os.makedirs(d, exist_ok=True)
        with io.open(path, "wb") as fh:
            fh.write(pdf)
        con.execute("UPDATE stock_loss_share SET pdf=? WHERE id=? AND pdf IS NULL",
                    ("%s.pdf" % s["md5"], sid))
        con.commit()
    except (IOError, OSError, sqlite3.Error):
        pass
    return pdf, s


def _loss_share_write(con, cid, sid):
    try:
        pdf, _s = _loss_share_pdf(con, sid)
        return bool(pdf)
    except Exception:                                         # noqa: BLE001
        return False


@bp.route("/api/loss/share/<int:sid>.pdf")
def api_loss_share_pdf(sid):
    """The A4 PORTRAIT sheet for Darpan: item, shortage, MRP, loss at MRP, total.
    Core data only -- the owner: 'a page he can hold and answer'."""
    u, err = _require("checker")
    if err:
        return err
    if not _may_decide(u):
        return jsonify(ok=False, error="forbidden", message="This page is the owner's."), 403
    from flask import Response                                # noqa: PLC0415
    con = _db()
    ensure_schema(con)
    _loss_ensure(con)
    pdf, s = _loss_share_pdf(con, sid)
    if pdf is None:
        return jsonify(ok=False, error="not_found", message="No such sheet."), 404
    return Response(pdf, mimetype="application/pdf",
                    headers={"Content-Disposition": 'inline; filename="LOSS_SHEET_%d_count%d.pdf"'
                                                    % (s["no"], s["count_id"])})


@bp.route("/api/loss/<int:cid>/recovery", methods=["POST"])
def api_loss_recovery(cid):
    """{share_id, item, kind: FOUND|MONEY|ACCEPTED, units, amount, note} -- what
    came back after the sheet was shared. Append-only; the sheet never changes."""
    u, err = _require("checker")
    if err:
        return err
    if not _may_decide(u):
        return jsonify(ok=False, error="forbidden", message="This page is the owner's."), 403
    con = _db()
    ensure_schema(con)
    _loss_ensure(con)
    b = request.get_json(silent=True) or {}
    sid = int(b.get("share_id") or 0)
    s = _loss_share_row(con, sid)
    if s is None or int(s["count_id"]) != cid:
        return jsonify(ok=False, error="not_found", message="No such sheet."), 404
    item = (b.get("item") or "").strip()
    kind = (b.get("kind") or "").strip().upper()
    if kind not in ("FOUND", "MONEY", "ACCEPTED"):
        return jsonify(ok=False, error="bad_kind", message="Found, recovered or accepted."), 400
    if item not in {l["item"] for l in s["lines"]}:
        return jsonify(ok=False, error="not_on_sheet", message="That item is not on this sheet."), 400
    units = amount_p = None
    if kind == "FOUND":
        try:
            units = int(round(float(b.get("units") or 0)))
        except (TypeError, ValueError):
            units = 0
        if units <= 0:
            return jsonify(ok=False, error="bad_units", message="How many were found?"), 400
    if kind == "MONEY":
        try:
            amount_p = int(round(float(b.get("amount") or 0) * 100))
        except (TypeError, ValueError):
            amount_p = 0
        if amount_p <= 0:
            return jsonify(ok=False, error="bad_amount", message="How much was recovered?"), 400
    con.execute("INSERT INTO stock_loss_recovery (share_id, count_id, item, kind, units, amount_p, "
                "note, by_user, at) VALUES (?,?,?,?,?,?,?,?,?)",
                (sid, cid, item, kind, units, amount_p, (b.get("note") or "").strip()[:300] or None,
                 (u or {}).get("user") or "", now_iso()))
    con.commit()
    d = _loss_board(con, cid)
    word = {"FOUND": "Found on the shelf", "MONEY": "Recovered", "ACCEPTED": "Accepted as lost"}[kind]
    return jsonify(ok=True, totals=(d or {}).get("totals"),
                   shares=(d or {}).get("shares"), message="%s: %s." % (word, item))
# ---- S418_LOSS_DESK_PILES begin (D631 / F-641) ----------------------------------
# The Loss desk as FOUR PILES (loss_piles.py). The page stays /page/loss (page_loss, above, unchanged); these are
# its doors. The owner's only -- the checker -- except Accept back, which the setting 'stock.accept_back_by' may
# widen to Darpan. Every tap writes the same rows the older doors write (the lane word + the S221 decision), and
# the sheet for Darpan IS the S228 sheet (api_loss_share, unchanged).
def _desk_totals_safe(con, d):
    """THE five totals, for the hub and the report -- loss_piles.totals, the function the desk itself prints."""
    if not LOSS_PILES_OK:
        return dict(ok=False, note="loss_piles.py is not beside stock_app.py")
    try:
        return dict(ok=True, **_lp.totals(con, d))
    except Exception as e:                                     # noqa: BLE001 -- a total is never worth a broken hub
        return dict(ok=False, note="The desk's totals could not be read: %s" % str(e)[:160])


def _desk_gate(roles=("checker",)):
    u, err = _require(*roles)
    if err:
        return None, None, err
    if not LOSS_PILES_OK:
        return None, None, (jsonify(ok=False, error="unavailable", message="loss_piles.py is not beside stock_app.py"), 503)
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    _loss_ensure(con)
    _voucher_ensure(con)
    _lp.ensure(con)
    return u, con, None


def _desk_owner_only(u):
    if not _may_decide(u):
        return jsonify(ok=False, error="forbidden", message="This page is the owner's."), 403
    return None


@bp.route("/api/loss/<int:cid>/piles")
def api_loss_piles(cid):
    u, con, err = _desk_gate()
    if err:
        return err
    err = _desk_owner_only(u)
    if err:
        return err
    # S432 (F-651): the desk from the PILE CACHE -- no report, no sales test, no trace and no watch scoring on the read path.
    # ?lite=1 gives the totals, the piles' headers, the close and the block first; ?pile=<key> gives one pile's lines; ?rebuild=1
    # recomputes everything once. The watch card is the STORED view (the 06:30 job / 'Refresh watch'), with its time.
    root = _desk_root(con, cid)
    if root is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    lite = str(request.args.get("lite") or "").strip() in ("1", "true", "yes")
    pile = str(request.args.get("pile") or "").strip() or None
    force = str(request.args.get("rebuild") or "").strip() in ("1", "true", "yes")
    out = _lp.desk_cached(con, root, (u or {}).get("user") or "", lite=lite, pile=pile, force=force)
    if out is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    if STOCK_WATCH_OK:
        out["watch"] = _sw.stored_owner_view(con, root)
    return jsonify(ok=True, you=dict(user=(u or {}).get("user") or ""), **out)


def _desk_root(con, cid):
    root, _fam, R = _pad_family(con, cid)
    return (root if R is not None else None)


@bp.route("/api/loss/<int:cid>/pile/move", methods=["POST"])
def api_loss_pile_move(cid):
    u, con, err = _desk_gate()
    if err:
        return err
    err = _desk_owner_only(u)
    if err:
        return err
    b = request.get_json(silent=True) or {}
    root = _desk_root(con, cid)
    if root is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    ok, msg, code, patch = _lp.move_patch(con, root, str(b.get("item") or "").strip(), str(b.get("pile") or "").strip(), (u or {}).get("user") or "")   # S432: the patch for the page
    return jsonify(ok=ok, message=msg, patch=patch), code


@bp.route("/api/loss/<int:cid>/pile/accept", methods=["POST"])
def api_loss_pile_accept(cid):
    u, con, err = _desk_gate(("checker", "maker", "viewer"))
    if err:
        return err
    who = (u or {}).get("user") or ""
    if not (_may_decide(u) or (who and who in _lp.settings(con)["accept_back_by"])):
        return jsonify(ok=False, error="forbidden", message="Only the owner accepts a line back (setting: who may tap Accept back)."), 403
    b = request.get_json(silent=True) or {}
    items = [str(i).strip() for i in (b.get("items") or ([b.get("item")] if b.get("item") else [])) if str(i or "").strip()]
    if not items:
        return jsonify(ok=False, error="empty", message="No item named."), 400
    root = _desk_root(con, cid)
    if root is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    ok, msg, code, n, patch = _lp.accept_patch(con, root, items[:200], who)   # S432: the patch for the page
    return jsonify(ok=ok, message=msg, accepted=n, patch=patch), code


@bp.route("/api/loss/<int:cid>/pile/writeoff", methods=["POST"])
def api_loss_pile_writeoff(cid):
    """First tap: {} -> arms for loss_piles.ARM_SECONDS and returns a token. Second tap: {token} -> writes the pile off."""
    u, con, err = _desk_gate()
    if err:
        return err
    err = _desk_owner_only(u)
    if err:
        return err
    b = request.get_json(silent=True) or {}
    root = _desk_root(con, cid)
    if root is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    who = (u or {}).get("user") or ""
    if not b.get("token"):
        ok, msg, code, armed = _lp.arm(con, root, who)
        return jsonify(ok=ok, message=msg, arm=armed), code
    ok, msg, code, done = _lp.writeoff(con, root, b.get("token"), who)
    return jsonify(ok=ok, message=msg, done=done), code


@bp.route("/api/loss/<int:cid>/pile/pursue", methods=["POST"])
def api_loss_pile_pursue(cid):
    """Every Pursue line not yet on a sheet: RECOVER (open) + the tick; then the S228 sheet itself (api_loss_share)."""
    u, con, err = _desk_gate()
    if err:
        return err
    err = _desk_owner_only(u)
    if err:
        return err
    root = _desk_root(con, cid)
    if root is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    n = _lp.pursue_prepare(con, root, (u or {}).get("user") or "")
    if not n:
        return jsonify(ok=False, error="empty", message="Every Pursue line is already on a sheet with Darpan."), 400
    resp = api_loss_share(root)
    try:                                                       # the claim queue follows the words at once (the hub does the same on read)
        d2 = _pad_report_data(con, root)
        if d2 is not None:
            _pursue_block(con, d2, d2["totals"])
    except Exception:                                          # noqa: BLE001 -- the sheet is made; the hub syncs on its next read
        pass
    return resp


@bp.route("/api/loss/<int:cid>/pile/recount", methods=["POST"])
def api_loss_pile_recount(cid):
    u, con, err = _desk_gate()
    if err:
        return err
    err = _desk_owner_only(u)
    if err:
        return err
    root = _desk_root(con, cid)
    if root is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    return jsonify(ok=False, error="gone",                      # S427: there is no Recount pile; recount is Darpan's own option
                   message="Recount is Darpan's own option now -- 'Dobara ginna hai' on his Stock milaan."), 410


@bp.route("/api/loss/<int:cid>/pile/setting", methods=["POST"])
def api_loss_pile_setting(cid):
    u, con, err = _desk_gate()
    if err:
        return err
    err = _desk_owner_only(u)
    if err:
        return err
    b = request.get_json(silent=True) or {}
    root = _desk_root(con, cid) or 0
    key_ = str(b.get("key") or "").strip()
    if STOCK_WATCH_OK and key_.startswith(_sw.PREFIXES):       # S428: the 'Counts & watch' heading's keys
        ok, msg = _sw.set_setting(con, key_, b.get("value"), (u or {}).get("user") or "")
    else:
        ok, msg = _lp.set_setting_req(con, key_, b, (u or {}).get("user") or "", root)   # S427: {value} or {add} / {remove} for the list
    return jsonify(ok=ok, message=msg), (200 if ok else 400)


@bp.route("/api/loss/<int:cid>/record.pdf")
def api_loss_record_pdf(cid):
    """The count's record: the five totals, the rules in force, every written-off group item by item, back in store,
    to pursue, to recount, and every change of a rule."""
    u, con, err = _desk_gate()
    if err:
        return err
    err = _desk_owner_only(u)
    if err:
        return err
    from flask import Response                                # noqa: PLC0415
    d = _pad_report_data(con, cid)
    if d is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    pdf = _lp.record_pdf(con, d)
    return Response(pdf, mimetype="application/pdf",
                    headers={"Content-Disposition": 'inline; filename="LOSS_DESK_RECORD_count%d.pdf"' % d["count_id"],
                             "Cache-Control": "no-store"})
# ---- S418_LOSS_DESK_PILES end ---------------------------------------------------
# ---- S427_LOSS_DESK_RULINGS begin (D632 / F-642) --------------------------------
# The owner's rulings of 27-Sep: piles by turnover, no recount pile, one tap closes the count and freezes the staff
# block (loss_piles v2.0). The S418 doors above stay; /pile/recount answers 410 (recount is Darpan's own option).
@bp.route("/api/loss/<int:cid>/pile/close", methods=["POST"])
def api_loss_pile_close(cid):
    """Close the count. First tap: {} -> arms for loss_piles.ARM_SECONDS and returns a token. Second tap: {token} ->
    every line in Write off, Big losses and Consumption is written off (closed), ONE frozen run with the four groups,
    Amir's voucher round for exactly those lines, and THE STAFF BLOCK frozen for Darpan's Stock milaan."""
    u, con, err = _desk_gate()
    if err:
        return err
    err = _desk_owner_only(u)
    if err:
        return err
    b = request.get_json(silent=True) or {}
    root = _desk_root(con, cid)
    if root is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    who = (u or {}).get("user") or ""
    if not b.get("token"):
        ok, msg, code, armed = _lp.arm_close(con, root, who)
        return jsonify(ok=ok, message=msg, arm=armed), code
    ok, msg, code, done = _lp.close(con, root, b.get("token"), who)
    if ok and STOCK_WATCH_OK and (done or {}).get("run"):     # S428 (3.1): a closed full count writes one point per counted item
        _sw.full_count_points(con, root, None, who)
        _sw.trace_big_losses(con, root, (done or {}).get("big_lines") or [], who)   # S432: a Big-loss trace is opened by the close, once -- not by reading
    return jsonify(ok=ok, message=msg, done=done), code


@bp.route("/api/loss/<int:cid>/items")
def api_loss_items(cid):
    """The owner's search box on the consumption list: item names of the spine (and of this round) carrying the words typed."""
    u, con, err = _desk_gate()
    if err:
        return err
    err = _desk_owner_only(u)
    if err:
        return err
    q = str(request.args.get("q") or "").strip()
    if len(q) < 2:
        return jsonify(ok=True, items=[])
    root = _desk_root(con, cid) or cid
    names = []
    for it in _lp.items_search(con, root, q, 12):
        if it["item"] not in names:
            names.append(it["item"])
    for n_ in _lp.Spine().search(q, 12):
        if n_ not in names:
            names.append(n_)
    return jsonify(ok=True, items=names[:12])
# ---- S427_LOSS_DESK_RULINGS end ---------------------------------------------------
# ---- S428_STOCK_WATCH begin (D633) ----------------------------------------------
def _watch_gate(roles=("checker",)):
    u, err = _require(*roles)
    if err:
        return None, None, err
    if not STOCK_WATCH_OK:
        return None, None, (jsonify(ok=False, error="unavailable", message="stock_watch.py is not beside stock_app.py"), 503)
    con = _db()
    ensure_schema(con)
    _sw.ensure(con)
    return u, con, None


@bp.route("/api/watch")
def api_watch():
    """The owner's watch card: the plan, today's and the next roster, the watch list, the traces, tap vs bill, leakage, settings."""
    u, con, err = _watch_gate()
    if err:
        return err
    err = _desk_owner_only(u)
    if err:
        return err
    return jsonify(**_sw.owner_view(con, _newest_root(con) or 0))


@bp.route("/api/watch/ask", methods=["POST"])
def api_watch_ask():
    """The owner's 'Count this' -> the head of Darpan's next morning list."""
    u, con, err = _watch_gate()
    if err:
        return err
    err = _desk_owner_only(u)
    if err:
        return err
    b = request.get_json(silent=True) or {}
    ok, msg, code = _sw.ask(con, str(b.get("item") or "").strip(), (u or {}).get("user") or "")
    return jsonify(ok=ok, message=msg), code


@bp.route("/api/watch/plan/pick", methods=["POST"])
def api_watch_plan_pick():
    """Amir picks the count's Sunday ('Ginti ka Sunday chunein'); the owner may too."""
    u, con, err = _watch_gate(("checker", "maker", "viewer"))
    if err:
        return err
    who = (u or {}).get("user") or ""
    if not (_may_decide(u) or who == "amir"):
        return jsonify(ok=False, error="forbidden", message="Amir picks the Sunday."), 403
    b = request.get_json(silent=True) or {}
    ok, msg, code = _sw.plan_pick(con, str(b.get("sunday") or "").strip(), who)
    return jsonify(ok=ok, message=msg, plan=_sw.plan_state(con).get("plan")), code


@bp.route("/api/watch/plan/line")
def api_watch_plan_line():
    """One line for Shavez's checklist (and any staff page): the confirmed count Sunday, in Hindi."""
    u, con, err = _watch_gate(("checker", "maker", "viewer"))
    if err:
        return err
    return jsonify(**_sw.plan_line(con))


@bp.route("/api/watch/trace/<int:tid>/seen", methods=["POST"])
def api_watch_trace_seen(tid):
    u, con, err = _watch_gate(("checker", "maker"))
    if err:
        return err
    ok, msg, code = _sw.trace_seen(con, tid, (u or {}).get("user") or "")
    return jsonify(ok=ok, message=msg), code


@bp.route("/api/watch/roster")
def api_watch_roster():
    """The roster of a day (default today), the owner's read."""
    u, con, err = _watch_gate()
    if err:
        return err
    err = _desk_owner_only(u)
    if err:
        return err
    day = str(request.args.get("day") or "").strip()
    try:
        d = dt.date.fromisoformat(day) if day else dt.date.today()
    except ValueError:
        return jsonify(ok=False, error="bad_request", message="day as YYYY-MM-DD"), 400
    return jsonify(ok=True, **_sw.roster_view(con, d))


@bp.route("/api/watch/roster/build", methods=["POST"])
def api_watch_roster_build():
    """The owner asks for today's list now (the 06:30 job does this by itself; a forced build ignores the spot days)."""
    u, con, err = _watch_gate()
    if err:
        return err
    err = _desk_owner_only(u)
    if err:
        return err
    b = request.get_json(silent=True) or {}
    R = _sw.build_roster(con, dt.date.today(), who=(u or {}).get("user") or "", force=bool(b.get("force")))
    return jsonify(ok=True, **R)
# ---- S428_STOCK_WATCH end -----------------------------------------------------------
# ---- S431_COUNT_STATEMENT begin ---------------------------------------------------
# The owner, 27-Sep-2026: "Better it be section-wise ... the complete list of 6th Sept with Marg stock, physical stock and
# shortages, and the excess items removed and matched; the orthotics at selling price. Give me a link." The owner's and the
# doctor's pages (stock_statement.DOCTORS); staff never. Freeze = the S227 discipline: a kept copy, dated, fingerprinted.
def _statement_gate():
    u, err = _require("checker", "viewer")
    if err:
        return None, None, err
    if not STOCK_STATEMENT_OK:
        return None, None, (jsonify(ok=False, error="unavailable", message="stock_statement.py is not beside stock_app.py"), 503)
    if not _ss.may_read(u):
        return None, None, (jsonify(ok=False, error="forbidden", message="This page is the owner's and the doctor's."), 403)
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    _ss.ensure(con)
    return u, con, None


@bp.route("/page/statement")
def page_statement():
    u, con, err = _statement_gate()
    if err:
        return err
    from flask import Response                                # noqa: PLC0415
    cid = request.args.get("count", "").strip()
    if not cid.isdigit():
        cid = str(_newest_root(con) or 0)
    try:
        with io.open(_ss.PAGE, "r", encoding="utf-8") as fh:
            html = fh.read()
    except IOError:
        return jsonify(ok=False, error="missing", message="stock_statement.html is not beside stock_app.py"), 503
    boot = json.dumps(dict(count_id=int(cid), user=(u or {}).get("user") or "", can_freeze=_may_decide(u)))
    return Response(html.replace("/*__BOOT__*/", "window.BOOT=" + boot + ";"), mimetype="text/html")


@bp.route("/api/statement/<int:cid>")
def api_statement(cid):
    u, con, err = _statement_gate()
    if err:
        return err
    d = _pad_report_data(con, cid)
    if d is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    S = _ss.build(con, d)
    return jsonify(ok=True, frozen_list=_ss.frozen_list(con, d["count_id"]), you=dict(user=(u or {}).get("user") or ""), **S)


@bp.route("/api/statement/<int:cid>.pdf")
def api_statement_pdf(cid):
    u, con, err = _statement_gate()
    if err:
        return err
    from flask import Response                                # noqa: PLC0415
    d = _pad_report_data(con, cid)
    if d is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    return Response(_ss.render_pdf(_ss.build(con, d)), mimetype="application/pdf",
                    headers={"Content-Disposition": 'inline; filename="COUNT_STATEMENT_count%d_live.pdf"' % d["count_id"], "Cache-Control": "no-store"})


@bp.route("/api/statement/<int:cid>.xlsx")
def api_statement_xlsx(cid):
    u, con, err = _statement_gate()
    if err:
        return err
    d = _pad_report_data(con, cid)
    if d is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    return _xlsx_response(_ss.render_xlsx(_ss.build(con, d)), "COUNT_STATEMENT_count%d_live.xlsx" % d["count_id"])


@bp.route("/api/statement/<int:cid>/freeze", methods=["POST"])
def api_statement_freeze(cid):
    """One tap (the owner): the statement as it stands -> a frozen row with its PDF and XLSX."""
    u, con, err = _statement_gate()
    if err:
        return err
    if not _may_decide(u):
        return jsonify(ok=False, error="forbidden", message="Only the owner freezes a statement."), 403
    d = _pad_report_data(con, cid)
    if d is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    f = _ss.freeze(con, d, (u or {}).get("user") or "")
    return jsonify(ok=True, message="Frozen as at %s IST (fingerprint %s)." % (f["made_text"], f["md5"][:8]), frozen=f)


@bp.route("/api/statement/frozen/<int:sid>.<kind>")
def api_statement_frozen(sid, kind):
    u, con, err = _statement_gate()
    if err:
        return err
    from flask import Response                                # noqa: PLC0415
    if kind not in ("pdf", "xlsx", "json"):
        return jsonify(ok=False, error="bad_request", message="pdf, xlsx or json"), 400
    if kind == "json":
        f = _ss.frozen_row(con, sid, with_data=True)
        if not f:
            return jsonify(ok=False, error="not_found", message="No such statement."), 404
        return jsonify(ok=True, **f)
    data, f = _ss.frozen_file(con, sid, kind)
    if data is None:
        return jsonify(ok=False, error="not_found", message="No such statement."), 404
    if kind == "pdf":
        return Response(data, mimetype="application/pdf", headers={"Content-Disposition": 'inline; filename="COUNT_STATEMENT_count%d_%s.pdf"' % (f["count_id"], f["md5"][:8])})
    return _xlsx_response(data, "COUNT_STATEMENT_count%d_%s.xlsx" % (f["count_id"], f["md5"][:8]))


def _statement_links_safe(con, root):
    if not STOCK_STATEMENT_OK:
        return dict(statement=None, statement_pdf=None, statement_xlsx=None, statement_frozen=None)
    try:
        return dict(statement="/finance/stock/page/statement?count=%d" % root, statement_pdf="/finance/stock/api/statement/%d.pdf" % root,
                    statement_xlsx="/finance/stock/api/statement/%d.xlsx" % root, statement_frozen=_ss.frozen_latest_links(con, root))
    except Exception:                                          # noqa: BLE001
        return dict(statement="/finance/stock/page/statement?count=%d" % root, statement_pdf=None, statement_xlsx=None, statement_frozen=None)
# ---- S431_COUNT_STATEMENT end -----------------------------------------------------
# ---- S432_DESK_GROUP_FLOW begin (F-651) ------------------------------------------
# The owner, 27-Sep-2026: "I select a group -- a button to tick all -- all ticked; I individually then untick some, and on
# unticking a change-pile menu appears; the other ticked ones disappear on clicking the Clear-pile button." And: "The page
# opens real slow, and each tick takes a lot of time too." The desk read serves the pile cache (above); these are the two doors
# the S432 page adds: Clear this group (armed, the 10-second confirm, exactly the ticked lines, one run per clear; the last clear
# closes the count by itself -- the staff block, the S428 points, the traces) and Refresh watch (the watch scored again, stored).
@bp.route("/api/loss/<int:cid>/pile/clear", methods=["POST"])
def api_loss_pile_clear(cid):
    """First tap: {group, items} -> arms for loss_piles.ARM_SECONDS and returns a token. Second tap: {token} -> the ticked lines
    are written off NOW as that group (WRITE_OFF + closed, one stock_writeoff_run, Amir's vouchers in rounds, audited)."""
    u, con, err = _desk_gate()
    if err:
        return err
    err = _desk_owner_only(u)
    if err:
        return err
    b = request.get_json(silent=True) or {}
    root = _desk_root(con, cid)
    if root is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    who = (u or {}).get("user") or ""
    if not b.get("token"):
        ok, msg, code, armed = _lp.arm_clear(con, root, who, str(b.get("group") or "").strip(), b.get("items") or [])
        return jsonify(ok=ok, message=msg, arm=armed), code
    ok, msg, code, done = _lp.clear(con, root, b.get("token"), who)
    if ok and STOCK_WATCH_OK and (done or {}).get("run"):
        if (done or {}).get("auto_closed"):                    # the last clear closed the count: the S428 points, once
            _sw.full_count_points(con, root, None, who)
        _sw.trace_big_losses(con, root, (done or {}).get("big_lines") or [], who)   # a Big-loss trace is opened by the clear, once
    return jsonify(ok=ok, message=msg, done=done), code


@bp.route("/api/watch/refresh", methods=["POST"])
def api_watch_refresh():
    """The owner's 'Refresh watch': the traces on the cached Big-loss lines and the watch scored again, stored with the time."""
    u, con, err = _watch_gate()
    if err:
        return err
    err = _desk_owner_only(u)
    if err:
        return err
    b = request.get_json(silent=True) or {}
    root = int(b.get("count_id") or 0) or (_newest_root(con) or 0)
    V = _sw.refresh_owner_view(con, root, (u or {}).get("user") or "")
    return jsonify(ok=True, message="Watch refreshed %s (%d ms%s)." % (V.get("stored_text") or "", V.get("refresh_ms") or 0,
                                                                        (", %d trace%s opened" % (V["traces_opened"], "" if V["traces_opened"] == 1 else "s")) if V.get("traces_opened") else ""), watch=V)
# ---- S432_DESK_GROUP_FLOW end --------------------------------------------------
# ---- S436_STAFF_PAGES_CLEAN begin (D638) -----------------------------------------
# The owner, 28-Sep-2026: "PARI CR 12.5, LINVIZ and LACTOVAX have wrong salts in Marg, so the pairs can't be matched"; "Amir does the
# vouchers, uploads the suitable report, gets confirmation, any remaining work and any corrections"; "renames should appear only when
# our flow is ready". The salt-fix list lives in purchase_salt_task (section 'change', source_md5 'S436-owner...', the owner's word);
# a task clears itself when Marg's own salt list (purchase_salt_marg, pushed with every salt export) shows the new salt.
SALT_FIX_SOURCE = "S436-owner"


def _salt_fix_rows(con):
    """The owner's salt fixes with what Marg's list says today: [{id, item, salt_now, salt_new, marg_now, marg_done, done, done_by}]."""
    out = []
    try:
        marg = {str(r[0] or "").strip().upper(): str(r[1] or "").strip() for r in con.execute("SELECT item_norm, salt FROM purchase_salt_marg")}
    except Exception:                                          # noqa: BLE001
        marg = {}
    try:
        rows = con.execute("SELECT id, a, b, c, COALESCE(done,0), done_by, done_at FROM purchase_salt_task WHERE section='change' AND source_md5 LIKE ? ORDER BY seq, id",
                           (SALT_FIX_SOURCE + "%",)).fetchall()
    except Exception:                                          # noqa: BLE001
        return out
    for r in rows:
        item, now_, new = str(r[1] or "").strip(), str(r[2] or "").strip(), str(r[3] or "").strip()
        m = marg.get(item.upper())
        if m is None:
            m = marg.get(_pad_norm(item))
        marg_done = bool(m) and m.strip().upper() == new.upper()
        out.append(dict(id=r[0], item=item, salt_now=now_, salt_new=new, marg_now=(m or ""), marg_done=marg_done,
                        done=bool(r[4]), done_by=r[5] or "", done_at=r[6] or "",
                        state=("done" if marg_done else ("ticked" if r[4] else "open")),
                        hi=("Marg mein ho gaya" if marg_done else ("Tick kiya, Marg ki list mein abhi nahi" if r[4] else "Karna hai"))))
    return out


def _salts_less_fixes(con):
    """S436 (3.3): the count's salt map without the items whose salt is on the open salt-fix list -- a wrong salt pairs nothing."""
    S = _salts(con)
    try:
        fix = {_pad_norm(x["item"]) for x in _salt_fix_rows(con) if not x["marg_done"]}
    except Exception:                                          # noqa: BLE001
        fix = set()
    if not fix:
        return S
    return {k: v for k, v in S.items() if k not in fix}


# ---- S436_STAFF_PAGES_CLEAN end -------------------------------------------------
# ---- S437_COUNT_PAGES_FINAL begin (F-659, 28-Sep-2026): the vouchers as Amir keys them, the words of a line, the whole-unit items ----
VOUCHER_HI = {"ISSUE": "STOCK ISSUE", "RECEIVE": "STOCK RECEIVE"}


def _whole_units_load(con):
    """S437: the desk's whole-unit list (stock.whole_unit_items, 'ITEM = word') into qty_words -- every quantity word after this names
    the item, and a whole-unit item (CCM) reads in its word, never strips / tabs. Fail-soft: no list, no older qty_words -> as before."""
    if not QTY_WORDS_OK or not hasattr(_qty, "set_whole_units"):
        return {}
    try:
        r = con.execute("SELECT value FROM setting WHERE key='stock.whole_unit_items'").fetchone()
        raw = json.loads(r[0]) if r and str(r[0] or "").strip() else []
        return _qty.set_whole_units(raw if isinstance(raw, list) else [])
    except Exception:                                          # noqa: BLE001
        return {}


def _s437_line_words(item, packing, pack, m_from, change, m_to):
    """The words of one voucher line, Hindi and English, through qty_words with the item's name (the whole-unit list applies)."""
    def w(v, lang):
        if QTY_WORDS_OK:
            return _qty.words(v, packing=packing, pack=pack, name=item, lang=lang)
        return _qw(v, pack)
    return dict(from_hi=w(m_from, "hi"), to_hi=w(m_to, "hi"), qty_hi=w(abs(int(change or 0)), "hi"),
                from_text=w(m_from, "en"), to_text=w(m_to, "en"), qty_text=w(abs(int(change or 0)), "en"))


def _s437_flat(con, root, rounds):
    """The vouchers of the count in the order Amir keys them: every STOCK ISSUE voucher numbered 1..N, then every STOCK RECEIVE voucher
    1..M -- the number from _voucher_seq (S528, one numbering). The internal round numbers ride along for the entered door, never for his eyes."""
    seqs = _voucher_seq(con, root)
    out = []
    for kind in ("ISSUE", "RECEIVE"):
        for rd in sorted(rounds, key=lambda r: r["round_no"]):
            for b in sorted([b for b in rd["batches"] if b["kind"] == kind], key=lambda b: b["batch_no"]):
                seq = (seqs.get((int(rd["round_no"]), kind, int(b["batch_no"]))) or (0, kind))[0]
                out.append(dict(kind=kind, seq=seq, title="%s voucher %d" % (VOUCHER_HI[kind], seq), title_hi="%s \u2014 voucher %d" % (VOUCHER_HI[kind], seq),
                                round_no=rd["round_no"], batch_no=b["batch_no"], n=b["n"], value_p=b.get("value_p"), sections=b.get("sections") or [],
                                entered=b.get("entered"), lines=b["lines"]))
        out.sort(key=lambda v: (v["kind"] != "ISSUE", v["seq"]))
    return out


def _voucher_seq(con, root):
    """{(round, kind, batch): (seq, kind)} -- ONE numbering of a count's vouchers, as Amir keys them: STOCK ISSUE 1..N then STOCK RECEIVE 1..M
    over EVERY round of the root (kind='RECEIVE', round_no, batch_no). S528 (3.6): the stage decides which cards are SHOWN, never how they
    are numbered -- _s437_flat, _voucher_numbers, amir_stage's numbers and the light board all read this."""
    _voucher_ensure(con)
    seq, nxt = {}, {"ISSUE": 0, "RECEIVE": 0}
    for rno, kind, bno in con.execute("SELECT round_no, kind, batch_no FROM stock_voucher_line WHERE count_id=? GROUP BY round_no, kind, batch_no "
                                      "ORDER BY kind='RECEIVE', round_no, batch_no", (int(root),)):
        k = (int(rno), str(kind), int(bno))
        if k not in seq:
            nxt[kind] = nxt.get(kind, 0) + 1
            seq[k] = (nxt[kind], str(kind))
    return seq


def _voucher_numbers(con, root):
    """item -> ['STOCK ISSUE voucher 3', 'STOCK RECEIVE voucher 1', ...] -- the same numbering as Amir's board (the statement reads it);
    S528: from _voucher_seq, the one numbering."""
    seqs = _voucher_seq(con, root)
    out = {}
    for rno, kind, bno, item in con.execute("SELECT round_no, kind, batch_no, item FROM stock_voucher_line l WHERE count_id=? AND " + _void_sql("l") +
                                            " ORDER BY kind='RECEIVE', round_no, batch_no, line_no", (int(root),)):   # S537: a voided batch carries no number
        s = seqs.get((int(rno), str(kind), int(bno)))
        if not s:
            continue
        lab = "%s voucher %d" % (VOUCHER_HI.get(kind, kind), s[0])
        if lab not in out.setdefault(item, []):
            out[item].append(lab)
    return out
# ---- S437_COUNT_PAGES_FINAL end -------------------------------------------------
# ---- end S228 LOSS DESK -------------------------------------------------------


@bp.route("/api/pad/file/<md5>.xlsx")
def api_pad_file(md5):
    """The original sheet back, byte for byte. The checker's, for a dispute."""
    u, err = _require("checker")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    md5 = (md5 or "").strip().lower()
    if not _re221.match(r"^[0-9a-f]{32}$", md5):
        return jsonify(ok=False, error="bad_request", message="that is not an md5."), 400
    a = con.execute("SELECT path, filename FROM stock_count_pad_archive WHERE md5=?", (md5,)).fetchone()
    if not a:
        return jsonify(ok=False, error="not_found", message="No kept sheet with that md5."), 404
    path = os.path.join(_pad_archive_dir(con), os.path.basename(a[0]))
    if not os.path.exists(path):
        return jsonify(ok=False, error="gone", message="The sheet's record exists but its file "
                       "is not in pad_uploads/ -- tell the doctor."), 404
    with open(path, "rb") as fh:
        data = fh.read()
    safe = _re221.sub(r"[^A-Za-z0-9._-]+", "_", a[1] or "") or "sheet.xlsx"
    return _xlsx_response(data, "%s_%s" % (md5[:8], safe))


@bp.route("/api/pad/archive")
def api_pad_archive():
    """What the archive holds, newest first. The checker's."""
    u, err = _require("checker")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    d = _pad_archive_dir(con)
    rows = []
    for r in con.execute("SELECT md5, path, filename, bytes, first_seen, seen_by, last_seen, "
                         "times, outcome, count_id, verified FROM stock_count_pad_archive "
                         "ORDER BY first_seen DESC"):
        rows.append(dict(md5=r[0], kept_as=r[1], filename=r[2], bytes=r[3],
                         first_seen=_r_stamp(r[4]) + " IST", seen_by=r[5],
                         last_seen=_r_stamp(r[6]) + " IST", times=r[7], outcome=r[8],
                         count_id=r[9], verified=bool(r[10]),
                         on_disk=os.path.exists(os.path.join(d, os.path.basename(r[1] or ""))),
                         file="/finance/stock/api/pad/file/%s.xlsx" % r[0],
                         receipt=(_pad_receipt_url(r[9]) if r[9] else None)))
    return jsonify(ok=True, folder=d, files=rows, zip="/finance/stock/api/pad/archive.zip")


@bp.route("/api/pad/archive.zip")
def api_pad_archive_zip():
    """The whole pad_uploads/ folder, plus a CSV of the ledger's own rows, as
    one zip -- the off-box copy for F:\\ClinicBackup. The checker's."""
    u, err = _require("checker")
    if err:
        return err
    import csv                                                # noqa: PLC0415
    import zipfile                                            # noqa: PLC0415
    from flask import Response                                # noqa: PLC0415
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    d = _pad_archive_dir(con)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(os.listdir(d)):
            p = os.path.join(d, name)
            if os.path.isfile(p) and not name.endswith(".part"):
                z.write(p, "pad_uploads/" + name)
        s = io.StringIO()
        w = csv.writer(s)
        w.writerow(["md5", "kept_as", "filename", "bytes", "first_seen", "seen_by", "last_seen",
                    "times", "outcome", "count_id", "verified"])
        for r in con.execute("SELECT md5, path, filename, bytes, first_seen, seen_by, last_seen, "
                             "times, outcome, count_id, verified FROM stock_count_pad_archive "
                             "ORDER BY first_seen"):
            w.writerow(list(r))
        z.writestr("pad_uploads/ARCHIVE_LEDGER.csv", s.getvalue())
        s = io.StringIO()
        w = csv.writer(s)
        w.writerow(["md5", "count_id", "filename", "bytes", "uploaded_at", "uploaded_by"])
        for r in con.execute("SELECT md5, count_id, filename, bytes, uploaded_at, uploaded_by "
                             "FROM stock_count_pad_file ORDER BY uploaded_at"):
            w.writerow(list(r))
        z.writestr("pad_uploads/SHEETS_RECORDED.csv", s.getvalue())
    return Response(buf.getvalue(), status=200, headers={
        "Content-Type": "application/zip",
        "Content-Disposition": 'attachment; filename="pad_uploads_%s.zip"'
                               % dt.datetime.now().strftime("%Y%m%d-%H%M"),
        "Cache-Control": "no-store"})
# ---- end S227 PAD PROOF helpers ------------------------------------------------


@bp.route("/api/pad/upload", methods=["POST"])
def api_pad_upload():
    """S226 ON-PAGE -- the owner, 06-Sep-2026: "the upload should be staff
    friendly ... a processing box ... then a prompt to download Excel for the
    remaining work. And this loop should go on so that staff don't have to
    seek me for this work."

    ONE call: read the sheet, record what can be used, keep what cannot, and
    answer with what is left to do and where the result sheet is. The four
    details come from the sheet's own top lines (written in when it was
    downloaded) and the page's boxes fill any gap; if neither has them, the
    page is told exactly which are missing and asks -- nothing is recorded.

    THE SAME FILE TWICE is the same count: a sheet's bytes are remembered
    with the count they made, and uploading it again returns that count's
    result rather than recording a second one.

    S227 PAD PROOF: the bytes are KEPT first -- whatever happens next -- and
    a recorded sheet answers with its receipt (a PDF) and kept=true."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    fs = request.files.get("file")
    if fs is None:
        return jsonify(ok=False, error="no_file",
                       message="No file arrived. Choose the filled pad."), 400
    fname = (getattr(fs, "filename", "") or "")[:120]
    try:
        raw, md5, n = _pad_raw(fs)
    except ValueError as e:                                   # noqa: BLE001
        return jsonify(ok=False, error="unreadable", message=str(e), filename=fname), 200
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    try:
        parsed = _pad_parse(raw)
    except ValueError as e:                                   # noqa: BLE001
        k = _pad_keep(con, raw, md5, fname, u, "refused-no_reader")
        return jsonify(ok=False, error="unreadable", message=str(e), filename=fname,
                       md5=md5, kept=k["kept"]), 200
    except Exception as e:                                    # noqa: BLE001
        k = _pad_keep(con, raw, md5, fname, u, "refused-unreadable")
        return jsonify(ok=False, error="unreadable", filename=fname, md5=md5, kept=k["kept"],
                       message="that file could not be read as a count pad (%s)."
                               % e.__class__.__name__), 200
    try:
        prev = con.execute("SELECT count_id FROM stock_count_pad_file WHERE md5=?", (md5,)).fetchone()
        if prev:
            k = _pad_keep(con, raw, md5, fname, u, "repeat", int(prev[0]))
            root_id, fam, R = _pad_family(con, int(prev[0]))
            b = _pad_brief(con, int(prev[0]), root_id, fam, R)
            b.update(ok=True, repeat=True, filename=fname, md5=md5, kept=k["kept"],
                     receipt=_pad_receipt_url(int(prev[0])),
                     message="This exact file was already recorded as count #%d. Nothing was "
                             "recorded again -- the result sheet below is the current one."
                             % int(prev[0]))
            return jsonify(**b)
        summary = _pad_summary(con, parsed, md5, n)
        if summary["blocked"]:
            k = _pad_keep(con, raw, md5, fname, u, "refused-empty")
            return jsonify(ok=False, error="empty", filename=fname, md5=md5, kept=k["kept"],
                           message=summary["blocked_why"]), 200
        meta = _pad_meta_from(parsed, request.form)
        part_of = parsed.get("part_of")
        if part_of:
            root = con.execute("SELECT bill_no, bill_date FROM stock_count WHERE id=?",
                               (int(part_of),)).fetchone()
            if not root:
                k = _pad_keep(con, raw, md5, fname, u, "refused-no_root")
                return jsonify(ok=False, error="no_root", filename=fname, md5=md5, kept=k["kept"],
                               message="This sheet says it is part of count #%d, but there is "
                                       "no such count on this server." % int(part_of)), 200
            cl = con.execute("SELECT closed_at, how FROM stock_count_close WHERE count_id=?",
                             (int(part_of),)).fetchone()
            if cl:
                k = _pad_keep(con, raw, md5, fname, u, "refused-closed")
                return jsonify(ok=False, error="closed", filename=fname, count_id=int(part_of),
                               md5=md5, kept=k["kept"],
                               message="Count #%d was CLOSED on %s%s. This sheet belongs to it and "
                                       "cannot be added now -- nothing was recorded. For a new "
                                       "count, start again at step 1 and download a fresh pad."
                                       % (int(part_of), _r_stamp(cl[0]),
                                          "" if cl[1] == "complete" else " by the doctor, as it stood")), 200
            meta["bill_no"], meta["bill_date"] = root[0], root[1]
        need = [k for k in ("counted_by", "entered_by", "bill_no", "bill_date") if not meta[k]]
        if need:
            k = _pad_keep(con, raw, md5, fname, u, "held-need_details")
            return jsonify(ok=False, error="need_details", need=need, known=meta,
                           filename=fname, md5=md5, kept=k["kept"],
                           message="The sheet does not say %s. Fill that in above and "
                                   "upload the same file again." % " / ".join(
                                       {"counted_by": "who counted", "entered_by": "who entered",
                                        "bill_no": "the last bill number",
                                        "bill_date": "the bill date"}[k] for k in need)), 200
        cid = _pad_record(con, parsed, summary, meta, u)
        con.execute("INSERT OR REPLACE INTO stock_count_pad_file (md5, count_id, filename, "
                    "bytes, uploaded_at, uploaded_by) VALUES (?,?,?,?,?,?)",
                    (md5, cid, fname, n, now_iso(), u.get("user") or ""))
        con.commit()
        k = _pad_keep(con, raw, md5, fname, u, "recorded", cid)
        _pad_receipt_store(con, cid, md5)
        root_id, fam, R = _pad_family(con, cid)
        b = _pad_brief(con, cid, root_id, fam, R)
        b.update(ok=True, repeat=False, filename=fname, md5=md5, part_of=part_of,
                 kept=k["kept"], receipt=_pad_receipt_url(cid),
                 this_sheet=dict(rows=len(parsed["rows"]), counted=summary["counted"],
                                 agreed=summary["agreed"], differed=summary["differed"],
                                 to_fix=summary["to_fix"]))
        return jsonify(**b)
    except Exception as e:                                    # noqa: BLE001
        k = _pad_keep(con, raw, md5, fname, u, "refused-server")
        return jsonify(ok=False, error="server", filename=fname, md5=md5, kept=k["kept"],
                       message="the sheet was read, but this server could not record it "
                               "(%s). Check the recent counts below before trying again."
                               % e.__class__.__name__), 200


@bp.route("/api/pad/close/<int:cid>", methods=["POST"])
def api_pad_close(cid):
    """CLOSE THE STOCK CHECK. The owner, 06-Sep-2026: "a final close stock check
    button closes the full session with a prompt -- stock check completed, and
    should not entertain any further excel loops; the button appears after the
    VPS verifies the work ... if left incomplete, abandoned, I should have the
    power to close the stock count, so that our analytics and follow-up run."

    So: anyone who can count may close a count THE SERVER SAYS IS COMPLETE
    (nothing not counted, nothing to fix). A count with work left can be closed
    only by the checker, and is marked as closed incomplete, with what was left
    written down. A closed count takes no more sheets."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    root_id, fam, R = _pad_family(con, cid)
    if R is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    if R.get("closed"):
        b = _pad_brief(con, root_id, root_id, fam, R)
        b.update(ok=True, already=True, message="Count #%d is already closed." % root_id)
        return jsonify(**b)
    remaining = R["sent_back"] + R["not_counted"]
    # S314: an OBSERVED section is an inference -- the round covers one section
    # because that is all that was counted, not because anyone said so. The one
    # way that could mislead is a round meant to be the whole shop whose first
    # sheet happened to carry a single section: it would read complete with the
    # rest of the shop never counted. So only the owner closes such a round as
    # complete. A declared round, and a whole-shop round, are untouched.
    if remaining <= 0 and R.get("section") and not R.get("section_declared") and not _may_decide(u):
        return jsonify(ok=False, error="scope_unconfirmed", section=R["section"],
                       message="This round covers %s only (%d items), read from what was counted "
                               "rather than declared. Only the doctor can close a count whose scope "
                               "was not set in advance." % (R["section"], R["items_in_shop"])), 200
    if remaining > 0:
        if not _may_decide(u):
            return jsonify(ok=False, error="incomplete", remaining=remaining,
                           message="Some stock count is still left: %d item(s) not counted, %d row(s) "
                                   "to fix. Download the sheet and complete it. Only the doctor can "
                                   "close a count with work left." % (R["not_counted"], R["sent_back"])), 200
        how = "incomplete"
    else:
        how = "complete"
    con.execute("INSERT OR REPLACE INTO stock_count_close (count_id, closed_at, closed_by, how, "
                "left_not_counted, left_to_fix) VALUES (?,?,?,?,?,?)",
                (root_id, now_iso(), (u or {}).get("user") or "", how, R["not_counted"], R["sent_back"]))
    con.commit()
    root_id, fam, R = _pad_family(con, root_id)
    b = _pad_brief(con, root_id, root_id, fam, R)
    b.update(ok=True, already=False, how=how,
             message=("STOCK CHECK COMPLETED -- count #%d is closed." % root_id) if how == "complete"
             else ("Count #%d closed by the doctor as it stood: %d not counted, %d to fix."
                   % (root_id, R["not_counted"], R["sent_back"])))
    return jsonify(**b)


@bp.route("/api/pad/section/<int:cid>", methods=["POST"])
def api_pad_section(cid):
    """S314. DECLARE what a round covers, or clear it. {section} -- one of the
    map's sections, or empty for the whole shop. The owner's, because it decides
    what a round is answerable for. A declared section overrides what the counted
    items say, and makes the round closeable by staff again."""
    u, err = _require("checker")
    if err:
        return err
    if not _may_decide(u):
        return jsonify(ok=False, error="forbidden", message="Only the doctor sets a round's scope."), 403
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    root_id, fam, R = _pad_family(con, cid)
    if R is None:
        return jsonify(ok=False, error="not_found", message="No count #%d." % cid), 404
    if R.get("closed"):
        return jsonify(ok=False, error="closed", message="Count #%d is closed." % root_id), 409
    sec = str((request.get_json(silent=True) or {}).get("section") or "").strip()
    if sec and (not SECTION_MAP_OK or sec not in _sm.SECTIONS):
        return jsonify(ok=False, error="bad_request",
                       message="That is not one of the sections."), 400
    con.execute("UPDATE stock_count SET section=? WHERE id=?", (sec or None, root_id))
    con.commit()
    root_id, fam, R = _pad_family(con, root_id)
    return jsonify(ok=True, count_id=root_id, section=R["section"], scope_text=R["scope_text"],
                   items_in_shop=R["items_in_shop"], not_counted=R["not_counted"],
                   message="Count #%d now covers %s." % (root_id, R["scope_text"]))


@bp.route("/api/pad/preview", methods=["POST"])
def api_pad_preview():
    """Read the sheet and say exactly what was understood. WRITES NOTHING.
    Kept for the checker's console; the staff flow is /api/pad/upload."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    fs = request.files.get("file")
    if fs is None:
        return jsonify(ok=False, error="no_file",
                       message="No file arrived. Choose the filled count pad."), 400
    try:
        parsed, md5, n = _pad_read(fs)
    except ValueError as e:                                   # noqa: BLE001
        return jsonify(ok=False, error="unreadable", message=str(e)), 200
    except Exception as e:                                    # noqa: BLE001
        return jsonify(ok=False, error="unreadable",
                       message="that file could not be read as a count pad (%s)."
                               % e.__class__.__name__), 200
    con = _db()
    ensure_schema(con)
    try:
        s = _pad_summary(con, parsed, md5, n)
        s["meta"] = parsed.get("meta") or {}
        return jsonify(**s)
    except Exception as e:                                    # noqa: BLE001
        return jsonify(ok=False, error="server",
                       message="the sheet was read, but this server could not line "
                               "it up against the stock list (%s). Nothing was "
                               "recorded." % e.__class__.__name__), 200


@bp.route("/api/pad/commit", methods=["POST"])
def api_pad_commit():
    """Record the sheet as a count -- but only the sheet that was previewed.
    The two-step path; the page uses /api/pad/upload."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    fs = request.files.get("file")
    if fs is None:
        return jsonify(ok=False, error="no_file", message="No file arrived."), 400
    want = (request.form.get("md5") or "").strip()
    try:
        raw, md5, n = _pad_raw(fs)
        parsed = _pad_parse(raw)
    except Exception as e:                                    # noqa: BLE001
        return jsonify(ok=False, error="unreadable", message=str(e)), 200
    if want and want != md5:
        return jsonify(ok=False, error="changed",
                       message="This is not the file that was checked a moment ago. "
                               "Look at it again before recording it."), 200
    con = _db()
    ensure_schema(con)
    _pad_ensure(con)
    prev = con.execute("SELECT count_id FROM stock_count_pad_file WHERE md5=?", (md5,)).fetchone()
    if prev:
        return jsonify(ok=False, error="repeat",
                       message="This exact file was already recorded as count #%d." % int(prev[0])), 200
    summary = _pad_summary(con, parsed, md5, n)
    if summary["blocked"]:
        return jsonify(ok=False, error="empty", message=summary["blocked_why"]), 200
    meta = _pad_meta_from(parsed, request.form)
    if not all(meta.values()):
        return jsonify(ok=False, error="bad_request",
                       message="The bill number, its date, who counted and who "
                               "entered are all required -- a count that is not "
                               "pinned to a bill cannot be reconciled later."), 400
    try:
        cid = _pad_record(con, parsed, summary, meta, u)
    except ValueError as e:
        return jsonify(ok=False, error="bad_request", message=str(e)), 200
    con.execute("INSERT OR REPLACE INTO stock_count_pad_file (md5, count_id, filename, "
                "bytes, uploaded_at, uploaded_by) VALUES (?,?,?,?,?,?)",
                (md5, cid, (getattr(fs, "filename", "") or "")[:120], n, now_iso(), u.get("user") or ""))
    con.commit()
    k = _pad_keep(con, raw, md5, (getattr(fs, "filename", "") or "")[:120], u, "recorded", cid)
    _pad_receipt_store(con, cid, md5)
    root_id, fam, R = _pad_family(con, cid)
    b = _pad_brief(con, cid, root_id, fam, R)
    b.update(ok=True, kept=k["kept"], receipt=_pad_receipt_url(cid),
             from_pad=dict(md5=md5, rows=len(parsed["rows"]),
                                    to_fix=summary["to_fix"], not_counted=summary["not_counted"],
                                    part_of=parsed.get("part_of"),
                                    followup=("/api/pad/followup/%d.xlsx" % cid)
                                    if (summary["to_fix"] or summary["not_counted"]) else None))
    return jsonify(**b)
# ---- end S226 PAD IMPORT -----------------------------------------------------


# ---- S444_STAFF_SAFE begin (01-Oct-2026, F-672 / D647): Amir's one door -- what he owes on the count, read for "Amir ka kaam" ----
# The board-open record and amir_vouchers_open stay: the owner's Needs-you line (d) in amir_day reads them (S533). The board
# carries a BACK bar to /finance/amir and the signed-in name.


def _s444_board_ensure(con):
    con.execute("CREATE TABLE IF NOT EXISTS stock_board_open (id INTEGER PRIMARY KEY, at TEXT NOT NULL, by_user TEXT, "
                "count_id INTEGER, checker INTEGER NOT NULL DEFAULT 0)")


def _s444_board_opened(con, cid, u):
    """One row per opening of Amir's board: who, when, which count (the checker's own look is marked and never counts as his)."""
    try:
        _s444_board_ensure(con)
        con.execute("INSERT INTO stock_board_open (at, by_user, count_id, checker) VALUES (?,?,?,?)",
                    (now_iso(), (u or {}).get("user") or "", int(cid), 1 if _has_role(u, "checker") else 0))
        con.commit()
    except Exception:                                          # noqa: BLE001 -- the board never waits for its own record
        pass


def amir_vouchers_open(con):
    """[{count_id, made, open, ortho, dawa, issue, receive, made_first, last_touch, url}] -- per count, the Marg vouchers MADE and
    not yet marked entered (the newest stock_voucher_entered row of a batch wins; an empty number clears it -- _voucher_state's
    rule). Orthotic = a voucher carrying an Orthotics line. Two cheap queries, no report read."""
    _voucher_ensure(con)
    _s444_board_ensure(con)
    out = []
    batches = {}
    for cid, rno, kind, bno, sec, made in con.execute("SELECT count_id, round_no, kind, batch_no, section, made_at FROM stock_voucher_line l WHERE "
                                                      + _void_sql("l")):   # S537: a voided batch is never open
        b = batches.setdefault((cid, rno, kind, bno), {"secs": set(), "made": made})
        b["secs"].add(sec or "")
        if made and (not b["made"] or made < b["made"]):
            b["made"] = made
    entered, last_ent = {}, {}
    for cid, rno, kind, bno, no, at in con.execute("SELECT count_id, round_no, kind, batch_no, marg_voucher_no, at FROM stock_voucher_entered ORDER BY id"):
        entered[(cid, rno, kind, bno)] = bool((no or "").strip())
        if at and (not last_ent.get(cid) or at > last_ent[cid]):
            last_ent[cid] = at
    opened = {r[0]: r[1] for r in con.execute("SELECT count_id, MAX(at) FROM stock_board_open WHERE checker=0 GROUP BY count_id")}
    for cid in sorted({k[0] for k in batches}):
        mine = [(k, v) for k, v in batches.items() if k[0] == cid]
        op = [(k, v) for k, v in mine if not entered.get(k)]
        ortho = sum(1 for _k, v in op if "Orthotics" in v["secs"])
        touched = [x for x in (last_ent.get(cid), opened.get(cid)) if x]
        out.append(dict(count_id=cid, made=len(mine), open=len(op), ortho=ortho, dawa=len(op) - ortho,
                        issue=sum(1 for k, _v in op if k[2] == "ISSUE"), receive=sum(1 for k, _v in op if k[2] == "RECEIVE"),
                        made_first=min((v["made"] for _k, v in op if v["made"]), default=None),
                        last_touch=max(touched) if touched else None,
                        url="/finance/stock/page/amir?count=%d#vouchers" % cid))
    return out


def _s444_board_html(html, user):
    """The board's BACK bar to "Amir ka kaam" and the signed-in name; the page is reached only through his step 6 (no tile)."""
    bar = ('<div id="s444bar" style="position:sticky;top:0;z-index:60;display:flex;align-items:center;gap:12px;background:#1f3864;color:#fff;'
           'padding:6px 10px;margin:0 0 10px;border-radius:0 0 8px 8px"><a id="s444back" href="/finance/amir" style="display:flex;align-items:center;'
           'justify-content:center;min-height:44px;padding:0 20px;background:#fff;color:#1f3864;border-radius:9px;font-size:18px;font-weight:800;'
           'text-decoration:none">&larr; BACK</a><span style="margin-left:auto;font-size:13px;opacity:.9">Signed in: %s</span></div>'
           % (str(user or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")))
    anchor = '<body><div class="wrap">'
    if html.count(anchor) != 1:
        return html
    return html.replace(anchor, anchor + bar, 1)
# ---- S444_STAFF_SAFE end ------------------------------------------------------------------------------------------------------------------


# ---- S446_AMIR_STAGES_BILLS begin (02-Oct-2026, D649 / F-679): the count as GATED STAGES for Amir -----------------------------------
# The owner, 01-Oct: "Amir first does the orthotic stock issue and receive vouchers; you cross-check and verify the uploaded report;
# after that you give him the orthotic renaming list; then he renames ... When that is complete and verified, we move on to the
# remaining stock vouchers." Nothing of a later stage is shown to Amir before the earlier one is VERIFIED -- by the server's own
# proof (S304's drift test, here over one stage's lines only), never by a tap. The owner and the checkers see everything, as before.
#   A  the orthotic vouchers (every batch carrying an Orthotics line), ISSUE first, numbered 1..N on his board
#   B  the orthotic renames (S404/S437's list) -- verified when Marg's own export shows every new name (item_alias)
#   C  the medicine and consumable vouchers, `amir.vouchers_per_visit` (12) at a time, oldest round first; the next lot is released
#      when the lot is verified on a closing-stock export, or after 2 of his visits; an unverified lot stays listed, its wrong items named
_S446_PROOF_CACHE = {}                                          # S524: (root, every entered (key, at), first_at, last_at, built, SPINE_DB) -> (time, the per-key table)


def _s446_ensure(con):
    con.execute("CREATE TABLE IF NOT EXISTS stock_stage_event (id INTEGER PRIMARY KEY, count_id INTEGER NOT NULL, stage TEXT NOT NULL, "
                "event TEXT NOT NULL, ref TEXT, at TEXT NOT NULL, detail TEXT)")


def _s446_setting(con, key, default):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
        return int(r[0]) if r and str(r[0]).strip() else default
    except Exception:                                          # noqa: BLE001
        return default


def _s446_key(k):
    return "%d|%s|%d" % (int(k[0]), k[1], int(k[2]))


def _s446_unkey(s):
    a, b, c = str(s).split("|")
    return (int(a), b, int(c))


def _s446_batches(con, root):
    """{(round, kind, batch): {secs, lines: [(item, change, marg_to)], made, pk: {item: (packing, pack)}}} for one count.
    S524: pk carries the frozen line's packing and pack size, for the words of a proof row."""
    _voucher_ensure(con)
    out = {}
    for rno, kind, bno, sec, item, ch, mto, made, pk, pn in con.execute(
            "SELECT round_no, kind, batch_no, section, item, change, marg_to, made_at, packing, pack FROM stock_voucher_line l WHERE count_id=? AND "
            + _void_sql("l") + " ORDER BY round_no, kind, batch_no, line_no", (root,)):   # S537: the stage, the board and the proof never see a voided batch
        b = out.setdefault((rno, kind, bno), dict(secs=set(), lines=[], made=made, pk={}))
        b["secs"].add(sec or "")
        b["lines"].append((item, int(ch or 0), int(mto or 0)))
        b["pk"].setdefault(item, (pk or "", int(pn) if pn else None))
    return out


def _s446_entered(con, root):
    """{key: (marg_voucher_no, at, entered_on, by_user)} -- the newest row of a batch wins; an empty number clears it (S301's rule).
    S528 (R3-12): widened to four; every older reader uses [0] / [1] only."""
    ent = {}
    for r in con.execute("SELECT round_no, kind, batch_no, marg_voucher_no, at, entered_on, by_user FROM stock_voucher_entered WHERE count_id=? ORDER BY id", (root,)):
        k = (r[0], r[1], r[2])
        if (r[3] or "").strip():
            ent[k] = (r[3], r[4], r[5] or "", r[6] or "")
        else:
            ent.pop(k, None)
    return ent


def _s446_window(con, root):
    """{key: at_first} -- for every batch of the root that is entered NOW, the moment of its FIRST non-empty entry (S528, R3-1 / R2-7):
    a take-back by the checker (a wrong Marg number) and Amir's fresh entry never move the proof's window past a closing that already
    carries the voucher -- the voucher was in Marg from his first entry; only the number written here changed. The brief's own words:
    "a voucher you take back and he enters again is judged from his first entry"."""
    ent = _s446_entered(con, root)
    out = {}
    for r in con.execute("SELECT round_no, kind, batch_no, marg_voucher_no, at FROM stock_voucher_entered WHERE count_id=? ORDER BY id", (root,)):
        k = (r[0], r[1], r[2])
        if k in ent and (r[3] or "").strip() and k not in out:
            out[k] = str(r[4] or "")
    return out


def _s446_order(keys):
    """ISSUE before RECEIVE, oldest round first, batch by batch -- the order he keys them."""
    return sorted(keys, key=lambda k: (k[1] != "ISSUE", k[0], k[2]))


def _s446_proof(con, root, keys, ent, batches):
    """S524: ONE proof, read from the spine, over THESE batches' lines -- wait (not all entered) | export (no verdict yet: the reason in
    `why`) | done (every key proven) | wrong (rows named, ok=False only). Keys sharing a spine key are judged as one key on their net
    (F-843). The per-key table is cached 5 minutes per (root, every entered (key, at), first_at, last_at, built, SPINE_DB); each call
    filters it for its keys. Returns state, rows, unseen, as_before, as_after, last_at, items, proven_on; on export also since, why,
    closing_day, closing_at."""
    keys = list(keys)
    if not keys or any(k not in ent for k in keys):
        return dict(state="wait", rows=[], text="")
    win = _s446_window(con, root)                              # S528 (R3-1): a batch's moment is its FIRST entry -- a take-back and a fresh entry never move it
    at_of = {k: str(win.get(k) or v[1] or "") for k, v in ent.items()}
    first_at = min(at_of[k] for k in keys)[:19]
    last_at = max(at_of[k] for k in keys)[:19]
    sp = _s524_spine()
    if sp is None:
        return dict(state="export", rows=[], unseen=[], last_at=last_at, since=last_at, why="no_figure", items=0, proven_on={},
                    text="the spine is not readable")
    try:
        built = _s524_built(sp)
        stamp = tuple(sorted((_s446_key(k), at_of[k]) for k in ent))
        ck = (root, stamp, first_at, last_at, built, str(getattr(_sw, "SPINE_DB", "") or ""))
        now = dt.datetime.now().timestamp()
        hit = _S446_PROOF_CACHE.get(ck)
        if hit and now - hit[0] < 300:
            T = hit[1]
        else:
            T = _s524_table(con, sp, root, ent, batches, first_at, last_at, at_of)
            _S446_PROOF_CACHE[ck] = (now, T)
        return _s524_verdict(con, sp, T, keys, batches, last_at)
    finally:
        try:
            sp.con.close()
        except Exception:                                      # noqa: BLE001
            pass


def _s446_event(con, root, stage, event, ref=None):
    r = con.execute("SELECT at FROM stock_stage_event WHERE count_id=? AND stage=? AND event=? AND COALESCE(ref,'')=?",
                    (root, stage, event, ref or "")).fetchone()
    return r[0] if r else None


def _s446_mark(con, root, stage, event, ref=None, detail=None):
    if _s446_event(con, root, stage, event, ref):
        return False
    con.execute("INSERT INTO stock_stage_event (count_id, stage, event, ref, at, detail) VALUES (?,?,?,?,?,?)",
                (root, stage, event, ref or "", now_iso(), detail))
    con.commit()
    return True


def _s446_visits_since(con, at):
    try:
        return [r[0] for r in con.execute("SELECT day FROM amir_day WHERE opened_at IS NOT NULL AND opened_at > ? ORDER BY day",
                                          (str(at or "").replace("T", " ")[:19],)).fetchall()]
    except Exception:                                          # noqa: BLE001
        return []


def _s446_root(con):
    """The count whose vouchers Amir works: the newest root count that has voucher lines."""
    _voucher_ensure(con)
    r = con.execute("SELECT MAX(count_id) FROM stock_voucher_line").fetchone()
    return int(r[0]) if r and r[0] else None


def _s524_stage_b(con, root):
    """Stage B's reading (S446), in one place: the renames' state and the once-only 'B verified' event."""
    B = dict(total=0, verified=0, ticked=0, questions=0, open=[], old=[], verified_at=_s446_event(con, root, "B", "verified"))
    try:
        import item_alias                                      # noqa: PLC0415
        rows = item_alias.rows(con)
        B["total"] = len(rows)
        B["verified"] = sum(1 for r in rows if r.get("state") == "verified")
        B["ticked"] = sum(1 for r in rows if r.get("state") in ("done", "amber", "verified", "question"))
        B["questions"] = sum(1 for r in rows if r.get("state") == "question")     # S528 (D709): a question is ticked, not verified -- the owner's tap
        B["open"] = [r["old_name"] for r in rows if r.get("state") == "planned"]
        B["old"] = [r["old_name"] for r in rows if r.get("state") == "amber"]
        if rows and B["verified"] == len(rows) and not B["verified_at"] and _s446_mark(con, root, "B", "verified"):
            B["verified_at"] = _s446_event(con, root, "B", "verified")
    except Exception:                                          # noqa: BLE001
        pass
    return B


def amir_stage(con, cid=None, d=None, ctx=None):
    """Where the count stands for Amir: {count_id, stage A|B|C|done, A, B, C, visible (keys his board lists), renames_visible,
    numbers {key: n}}. Writes only stock_stage_event (a verification seen, a recheck, a lot released) -- once each.
    S577: one stock_figure context (ctx) for every guard read of this call -- built here when the caller passes none.
    S524 (F-844): stage A is RE-DERIVED from its inputs on every read -- open while a voucher is open, an orthotic line is still owed a
    voucher (A["pending"], from the report's own pending lines), or the proof over the orthotic batches is not done; the stored
    'A verified' event is a record and no longer decides. `d` is the report when the caller holds it (the hub, stockmatch); else the
    cached one (_report_cached). Renames once released stay with him (R2-2): with an 'A verified' event, renames_visible is stage B's
    reading even while A is open again."""
    _s446_ensure(con)
    root = int(cid) if cid else _s446_root(con)
    if not root:
        return None
    batches = _s446_batches(con, root)
    if not batches:
        return None
    ent = _s446_entered(con, root)
    ortho = _s446_order([k for k, b in batches.items() if "Orthotics" in b["secs"]])
    med = sorted([k for k in batches if k not in set(ortho)], key=lambda k: (k[0], k[1] != "ISSUE", k[2]))   # oldest round first
    out = dict(count_id=root, stage="A", visible=[], renames_visible=False, numbers={})
    _sq = _voucher_seq(con, root)                              # S528 (3.6): ONE numbering -- the stage decides what is shown, never how it is numbered
    ctx = ctx if ctx is not None else _sf.Ctx(con, _s524_spine())   # S577: one context for every guard read below
    # ---- A
    a_open = [k for k in ortho if k not in ent]
    A = dict(total=len(ortho), entered=len(ortho) - len(a_open), open=len(a_open), pending=0, proof=None,
             verified_at=_s446_event(con, root, "A", "verified"))
    rep = d if d is not None else _report_cached(con, root)
    A["held"], A["unread"], A["not_shelf"] = [], 0, 0           # S537 (2.3) / S577: the lines the guard holds back -- the owner's, never pending
    if rep is not None:
        try:
            _o, _h, _u = _voucher_lines(con, rep, section="Orthotics", ctx=ctx)
            A["pending"], A["held"] = len(_o), _h
            A["unread"], A["not_shelf"] = len([u for u in _u if u.get("why") != "not_shelf"]), len([u for u in _u if u.get("why") == "not_shelf"])
        except Exception:                                      # noqa: BLE001
            A["pending"] = 0
    if ortho and not a_open:
        A["proof"] = _s446_proof(con, root, ortho, ent, batches)   # cached; a new closing (a new spine build) re-asks
    AP = A["proof"] or {}
    if ortho and AP.get("state") == "done" and not A["verified_at"] and _s446_mark(con, root, "A", "verified", detail=AP.get("as_after")):
        A["verified_at"] = _s446_event(con, root, "A", "verified")
    a_is_open = bool(ortho) and (bool(a_open) or int(A["pending"] or 0) > 0 or AP.get("state") != "done")
    if A["verified_at"] and a_is_open:                         # S524: A open again after its verification -- one recheck event per distinct ref
        ref = (",".join(_s446_key(k) for k in a_open) if a_open else
               ("pending:%d" % int(A["pending"]) if int(A["pending"] or 0) > 0 else str(AP.get("as_after") or AP.get("state") or "")))
        _s446_mark(con, root, "A", "recheck", ref, detail=str(AP.get("state") or ""))
    out["A"] = A
    if a_is_open:
        out["visible"] = ortho                                 # every orthotic batch, entered or not (the page ticks the entered ones)
        out["numbers"] = {_s446_key(k): _sq[k][0] for k in ortho if k in _sq}
        if A["verified_at"]:
            B = _s524_stage_b(con, root)
            out["B"] = B
            out["renames_visible"] = not B["verified_at"]
        return out
    # ---- B
    out["stage"] = "B"
    B = _s524_stage_b(con, root)
    out["B"] = B
    if not B["verified_at"]:
        out["renames_visible"] = True
        return out
    # ---- C
    out["stage"] = "C"
    per = max(1, _s446_setting(con, "amir.vouchers_per_visit", 12))   # S452: 12 a visit (the owner, 02-Oct)
    lots = [dict(at=r[0], keys=[_s446_unkey(x) for x in (r[1] or "").split(",") if x]) for r in con.execute(
        "SELECT at, ref FROM stock_stage_event WHERE count_id=? AND stage='C' AND event='release' ORDER BY id", (root,))]
    released = {k for l in lots for k in l["keys"]}
    # S537 (R2-2): a batch with a line that would take Marg below zero is never released -- skipped into C["held"], the next passing
    # batch takes its place
    G_c = _voucher_guard_base(con, root, ctx)                  # S577: the one guard reading of this call
    held_c, unread_c = _voucher_held_batches(con, root, [k for k in med if k not in released and k not in ent], batches, G=G_c)
    def release_next():
        nxt = [k for k in med if k not in released and k not in ent and k not in held_c][:per]
        if nxt:
            _s446_mark(con, root, "C", "release", ",".join(_s446_key(k) for k in nxt))
            lots.append(dict(at=now_iso(), keys=nxt))
            released.update(nxt)
    if not lots:
        release_next()
    for l in lots:
        ek = [k for k in l["keys"] if k in ent]               # S452: every export checks whatever he has entered so far
        l["proof"] = _s446_proof(con, root, ek, ent, batches) if ek else dict(state="wait", rows=[])
        l["verified"] = len(ek) == len(l["keys"]) and l["proof"]["state"] == "done"
        if l["verified"]:
            _s446_mark(con, root, "C", "verified", ",".join(_s446_key(k) for k in l["keys"]))
    cur = lots[-1] if lots else None
    if cur and (cur["verified"] or len(_s446_visits_since(con, cur["at"])) >= 1):   # S452: the next visit opens the next lot, proved or not
        before = len(lots)
        release_next()
        if len(lots) > before:
            lots[-1]["proof"], lots[-1]["verified"] = dict(state="wait", rows=[]), False
    vis = [k for l in lots if not l["verified"] for k in l["keys"]]
    C = dict(total=len(med), entered=sum(1 for k in med if k in ent), per=per,
             today=[k for k in (lots[-1]["keys"] if lots else []) if k not in ent],
             open=len([k for k in vis if k not in ent]), unreleased=len([k for k in med if k not in released and k not in ent and k not in held_c]),
             waiting_export=[l for l in lots if not l["verified"] and l["proof"]["state"] == "export"],
             wrong=[r for l in lots if not l["verified"] for r in l["proof"].get("rows", [])],
             pending_fix=[pf for l in lots if not l["verified"] for pf in (l["proof"].get("pending_fix") or [])],   # S587 (F-933)
             lot_at=(lots[-1]["at"] if lots else None), lots=len(lots),
             released=len([k for k in med if k in released]), verified=sum(len(l["keys"]) for l in lots if l["verified"]))   # S452
    out["C"] = C
    # S537: C["held"] -- the held batches' lines (with their voucher number) and the rest of the count-day sum's held lines (A's orthotic
    # ones are A["held"]); C["unread"] -- the names the newest closing does not print (the guard not applied)
    C["held"] = [dict(l, seq=(_sq.get(k) or (0,))[0]) for k in _s446_order(held_c) for l in held_c[k]]
    C["unread"], C["not_shelf"] = len(unread_c), len(G_c["not_judged"])
    if rep is not None:
        try:
            _o, _h, _u = _voucher_lines(con, rep, ctx=ctx)
            _a = {h["item"] for h in A.get("held") or []}
            C["held"] += [h for h in _h if h["item"] not in _a]
            C["unread"] = len(unread_c | {u["item"] for u in _u if u.get("why") != "not_shelf"})
            C["not_shelf"] = len(G_c["not_judged"] | {u["item"] for u in _u if u.get("why") == "not_shelf"})
        except Exception:                                      # noqa: BLE001
            pass
    out["visible"] = _s446_order(vis)
    out["numbers"] = {_s446_key(k): _sq[k][0] for k in out["visible"] if k in _sq}
    if not med or (C["entered"] == len(med) and not vis):
        out["stage"] = "done"
    return out


# ---- S446_AMIR_STAGES_BILLS end -------------------------------------------------------------------------------------------------------


# ---- S452_AMIR_PANEL_FIXES begin (02-Oct-2026): Amir's board in Roman Hindi; "Rate daalo" on his card; medicine vouchers 12 a visit ----
# The owner, 02-Oct: "Make it 10, 12 vouchers for each visit so that the work is done quickly and it does not stall ... He can optionally
# add and enter even more vouchers if he has time."
#   * Stage C releases amir.vouchers_per_visit (12) a visit; "Aur voucher kholiye" (POST /api/pad/amir/<count>/more) opens the next lot
#     at once, as often as he taps, until none is left -- each tap audited in stock_stage_event (who, when, how many). D649's order stays:
#     nothing of Stage C before Stage B is verified. The proof no longer holds a lot back: every closing-stock export checks whatever he
#     has entered so far and names any item still wrong, with its voucher; an unverified lot stays listed and the next visit opens 12 more.
#   * amir_rate_due(con): the orthotic short lines of the newest close-by-rule run with no selling rate, less those that now have one --
#     in Marg's own item export (the spine, S331: the newest s_rate or MRP above 0) or in the server's rate table (stock_rate). What the
#     spine says is kept in finance.db (stock_rate_marg, refreshed whenever the list is read) so DUTY_MAP's amir.rate_entry, one SELECT
#     on finance.db, reads the same thing. The card's "N item ka rate Marg mein daalna hai"; the board's (b).
#   * The board's words are Roman Hindi (the reasons, an answer's label); a salt line Marg already shows leaves block (a).
S452_RATE_DDL = ("CREATE TABLE IF NOT EXISTS stock_rate_marg (item TEXT PRIMARY KEY, s_rate TEXT, mrp TEXT, as_on TEXT, seen_at TEXT NOT NULL)")


def _s452_pos(v):
    try:
        return float(v) > 0
    except (TypeError, ValueError):
        return False


def _s452_marg_rates(con, items):
    """{item: (s_rate, mrp, as_on)} -- the newest S.RATE / MRP facts of Marg's item export (the spine, read only), mirrored into
    stock_rate_marg (a row rewritten only when Marg's figure moved)."""
    out = {}
    if not items or not STOCK_STATEMENT_OK:
        return out
    try:
        P = _ss.Prices(dt.date.today().isoformat())
    except Exception:                                          # noqa: BLE001
        return out
    if not P.ok:
        return out
    try:
        for it in items:
            names = P._names.get(P.key(it)) or [it]
            q = ",".join("?" * len(names))
            r = P.con.execute("SELECT MAX(as_on) FROM sp_item_fact WHERE name IN (%s) AND fact IN ('s_rate','mrp')" % q, names).fetchone()
            if not r or not r[0]:
                continue
            f = {k: v for k, v in P.con.execute("SELECT fact, value FROM sp_item_fact WHERE name IN (%s) AND fact IN ('s_rate','mrp') AND as_on=?" % q,
                                                names + [r[0]])}
            out[it] = (f.get("s_rate"), f.get("mrp"), r[0])
    except Exception:                                          # noqa: BLE001
        pass
    finally:
        try:
            P.con.close()
        except Exception:                                      # noqa: BLE001
            pass
    try:
        con.execute(S452_RATE_DDL)
        moved = 0
        for it, (sr, mrp, as_on) in out.items():
            old = con.execute("SELECT s_rate, mrp, as_on FROM stock_rate_marg WHERE item=?", (it,)).fetchone()
            if old is None or (old[0], old[1], old[2]) != (sr, mrp, as_on):
                con.execute("INSERT OR REPLACE INTO stock_rate_marg (item, s_rate, mrp, as_on, seen_at) VALUES (?,?,?,?,?)", (it, sr, mrp, as_on, now_iso()))
                moved += 1
        if moved:
            con.commit()
    except Exception:                                          # noqa: BLE001
        pass
    return out


def _s452_rates_open(con, tasks):
    """The (b) Rate daalo list less every item that now has a rate -- Marg's own (the spine) or the server's (stock_rate) -- sorted."""
    try:
        have = {str(r[0]) for r in con.execute("SELECT item FROM stock_rate WHERE COALESCE(rate_p, 0) > 0")}
    except Exception:                                          # noqa: BLE001
        have = set()
    marg = _s452_marg_rates(con, [t.get("item") for t in tasks if t.get("item") and t.get("item") not in have])
    have |= {it for it, (sr, mrp, _a) in marg.items() if _s452_pos(sr) or _s452_pos(mrp)}
    return sorted([t for t in tasks if t.get("item") not in have], key=lambda r: r["item"])


def amir_rate_due(con):
    """[{item, packing}] -- the newest close-by-rule run's orthotic short lines with no selling rate that Marg still does not carry."""
    try:
        r = con.execute("SELECT groups FROM stock_writeoff_run WHERE kind='ortho_close' ORDER BY id DESC LIMIT 1").fetchone()
        g = json.loads(r[0] or "{}") if r else {}
    except Exception:                                          # noqa: BLE001
        return []
    tasks = [dict(item=x.get("item"), packing=x.get("packing") or "") for x in g.get("ortho_loss", []) if x.get("item") and x.get("mrp_p") is None]
    return _s452_rates_open(con, tasks)


def _s452_release(con, root, who, why):
    """The next lot of Stage C -- amir.vouchers_per_visit, oldest round first -- audited in stock_stage_event (who, when, how many)."""
    batches = _s446_batches(con, root)
    ent = _s446_entered(con, root)
    ortho = {k for k, b in batches.items() if "Orthotics" in b["secs"]}
    med = sorted([k for k in batches if k not in ortho], key=lambda k: (k[0], k[1] != "ISSUE", k[2]))
    released = set()
    for r in con.execute("SELECT ref FROM stock_stage_event WHERE count_id=? AND stage='C' AND event='release'", (root,)):
        released.update(_s446_unkey(x) for x in (r[0] or "").split(",") if x)
    per = max(1, _s446_setting(con, "amir.vouchers_per_visit", 12))
    cand = [k for k in med if k not in released and k not in ent]
    held_c = _voucher_held_batches(con, root, cand, batches)[0]   # S537: the same test as amir_stage's release -- a held batch never goes to Amir
    nxt = [k for k in cand if k not in held_c][:per]
    if not nxt:
        return 0
    _s446_mark(con, root, "C", "release", ",".join(_s446_key(k) for k in nxt), detail=json.dumps(dict(by=who, n=len(nxt), why=why, kit="S452")))
    return len(nxt)


@bp.route("/api/pad/amir/<int:cid>/more", methods=["POST"])
def api_s452_more(cid):
    """'Aur voucher kholiye': the next lot of medicine vouchers at once (Stage C only)."""
    u, err = _require("checker", "maker", "viewer")
    if err:
        return err
    con = _db()
    ensure_schema(con)
    _s446_ensure(con)
    st = amir_stage(con, cid)
    if not st or st.get("stage") != "C":
        return jsonify(ok=False, error="not_stage_c", message="Dawa ke voucher abhi nahi -- pehle orthotic ka kaam poora hoga."), 409
    n = _s452_release(con, st["count_id"], (u or {}).get("user") or "", "more")
    if not n:
        return jsonify(ok=False, error="none_left", message="Aur koi voucher baaki nahi."), 409
    return jsonify(ok=True, released=n, message="%d voucher aur khul gaye." % n)
# ---- S452_AMIR_PANEL_FIXES end ------------------------------------------------------------------------------------------------------------



# ==========================================================================================================================================
# S454_BILL_REGISTER part 3 (03-Oct-2026, S454 9.2, D667): when a count is recorded, the shelf figure of each item (worked out before the count
# becomes the newest base) is stored beside Marg's on its row (stock_count_item.shelf_qty) and shown to the owner on his ordering cards.
# The loss desk goes on judging by Marg's figure in this kit; judging a full count by the shelf figure is the next kit's.
# ==========================================================================================================================================
def _s454_shelf_map(con, names):
    try:
        cols = {r[1] for r in con.execute("PRAGMA table_info(stock_count_item)")}
        if "shelf_qty" not in cols:
            con.execute("ALTER TABLE stock_count_item ADD COLUMN shelf_qty REAL")
        import shelf_figure                                   # noqa: PLC0415
        return shelf_figure.shelf_map(con, names)
    except Exception:                                         # noqa: BLE001 -- a count is never refused for it
        return {}


def _s454_store_shelf(con, cid, name, m):
    try:
        if name in (m or {}):
            con.execute("UPDATE stock_count_item SET shelf_qty=? WHERE count_id=? AND item=?", (m[name], cid, name))
    except Exception:                                         # noqa: BLE001
        pass
# ---- S454 part 3 end -------------------------------------------------------------------------------------------------------------------


# ==========================================================================================================================================
# S488_DATES_AND_WAITS (06-Oct-2026, F-753) -- dates compared as dates; a waiting proof says since when and for what.
#   * Marg's dd-mm-yyyy is compared through a key wherever a day is sorted, maxed or bounded here (api_drift, _r_stock, readiness,
#     api_now, api_losses). readiness's "stock ahead of purchases" warning follows the purchase exports' reach (MAX period_to of the
#     exports in force), not the last bill's date: a Sunday with no bill is not a day the purchases are behind. On a day no purchase
#     export comes, the warning stands -- true by the rule (a day with no purchase looks like a day not exported).
#   * _s446_proof, state "export" only, adds keys and nothing else: since (the last voucher's stamp), why (no_closing | no_figure |
#     pur_behind | no_before | rebased), closing_day (as stored) and closing_at (the EARLIEST Marg push of that day after the vouchers,
#     never the nightly re-push). The verdict, the pairing rule and the cache key do not change.
#   * the board's last proof line said the same reason in Roman Hindi (S528: the stage's words, _s521_stage_words).
# ==========================================================================================================================================
S488_KIT = "S488_DATES_AND_WAITS"


def _s570_push_end(day, at):
    """S570 (F-906): the day whose END a stock_feed push (as_on dd-mm-yyyy, received_at ISO) stands for, by the one capture rule
    (_s524_end_day); None for a mid-day capture -- the spine skips it, and so does every sentence."""
    k = _proof_day_key(day)
    return _s524_end_day("%s-%s-%s" % (k[0:4], k[4:6], k[6:8]), str(at or "")[:19]) if len(k) == 8 else None


def _s570_stamp(at):
    """'YYYY-MM-DDTHH:MM:SS' -> 'YYYYMMDD-HHMMSS' (the shape of an export's stamp); '' when it is not that shape."""
    s = str(at or "")
    return "%s%s%s-%s%s%s" % (s[0:4], s[5:7], s[8:10], s[11:13], s[14:16], s[17:19]) if len(s) >= 19 else ""


def _s488_first_push(con, day, last_at, fallback=None):
    """The EARLIEST received_at after last_at among the day's Marg closing-stock pushes (stock_feed rows whose source is marg) that the
    capture rule places at the end of a day (S570: a mid-day capture is skipped)."""
    best = None
    for src, at in con.execute("SELECT DISTINCT source, received_at FROM stock_feed WHERE as_on=? AND substr(received_at,1,19) > ?",
                               (day, str(last_at or "")[:19])):
        if _feed_kind(src) == "marg" and at and _s570_push_end(day, at) is not None and (best is None or str(at) < best):
            best = str(at)
    return best or fallback


def _s488_why(con, sp, closings, R, after, last_at, unseen=None):
    """{since, why, closing_day, closing_at} for a proof in state export -- the REASON, never the decision; {} when it cannot be had.
    S603 (F-786): `unseen` = the verdict's unseen rows; when a clean closing came, its purchase half is not short and EVERY unseen row is
    absent_at_try (the closing does not print the item under its name) the reason is absent and out['absent'] names the items.
    why: no_before (no clean closing before the first entry) | no_figure (a clean closing came but the spine's reach -- its newest sale
    export -- does not cover it yet; or Marg's closing was pushed (stock_feed) and the spine does not hold it yet, or skipped it as a
    mid-day capture) | pur_behind (the purchase exports do not reach it) | no_closing (nothing after the vouchers, anywhere). S524: the
    stock_feed look here is for the REASON only -- never the verdict (S488's own rule). `rebased` is never produced any more."""
    try:
        out = dict(since=last_at)
        c = None
        if R is None:
            why, c = "no_before", (after[0] if after else None)
        elif after:
            c = after[0]
            _ok, short = _s524_tryable(c, _s524_reach(sp), con, _sf.Ctx(con, sp))   # S587: the purchase half is purchase_cover
            if short == "pur":
                why = "pur_behind"
            elif unseen and all((u or {}).get("why") == "absent_at_try" for u in unseen):   # S603 (F-786): only absent_at_try -- absent_before is R's lack
                why = "absent"
                out["absent"] = [str((u or {}).get("item") or "") for u in unseen]
            else:
                why = "no_figure"
        else:
            lk = str(last_at)[:10].replace("-", "")
            push = None
            for day, src, at in con.execute("SELECT DISTINCT as_on, source, received_at FROM stock_feed WHERE substr(received_at,1,19) > ?",
                                            (str(last_at or "")[:19],)):
                if _feed_kind(src) != "marg" or _proof_day_key(day) < lk or not at or _s570_push_end(day, at) is None:
                    continue                                   # S570 (F-906): a push the capture rule skips (mid-day) is never named
                if push is None or (_proof_day_key(day), str(at)) < (_proof_day_key(push[0]), push[1]):
                    push = (str(day), str(at))
            if push:
                why = "no_figure"
                if sp is not None:                             # S570 (F-906): the words name what the reach is short of
                    _ok, short = _s524_tryable(dict(end_day=_s570_push_end(push[0], push[1]), stamp=_s570_stamp(push[1])), _s524_reach(sp), con, _sf.Ctx(con, sp))   # S587
                    why = "pur_behind" if short == "pur" else "no_figure"
                out["closing_day"] = push[0]
                out["closing_at"] = _s488_first_push(con, push[0], last_at, push[1])
            else:
                why = "no_closing"
        out["why"] = why
        if c is not None:
            out["closing_day"] = _s524_dmy(c["as_on"])
            out["closing_at"] = c.get("stamp_iso") or None   # S570 (F-906): the capture of the closing the proof waits on, never a feed push
        return out
    except Exception:                                          # noqa: BLE001 -- the reason is a help: without it the card says today's words
        return {}


def _s488_stage_proof(st):
    """The proof whose reason Amir is told: stage A's, or stage C's first lot waiting for an export. None otherwise."""
    st = st or {}
    if st.get("stage") == "A":
        return (st.get("A") or {}).get("proof")
    if st.get("stage") == "C":
        wl = (st.get("C") or {}).get("waiting_export") or []
        return (wl[0] or {}).get("proof") if wl else None
    return None


# ---- S488_DATES_AND_WAITS end ---------------------------------------------------------------------------------------------------------


# ==========================================================================================================================================
# S521_AMIR_BOARD_STAGE_PROOF (11-Oct-2026, F-838): the board's proof line and renames gate are the stage's, as on his card.
#   Section 2 of Amir's board ("Marg = shelf?") came from the old whole-count proof (retired by S524) -- the FIRST closing after the vouchers,
#   through the board's extra block -- while his card reads amir_stage / _s446_proof (S520: proven on the first OR the newest closing).  Two
#   judgments of one fact (charter rule 2): after S520 the card said "Orthotic: sab sahi" and the board still named two items to correct
#   that are right in Marg.  Now api_pad_amir_board asks the stage, for EVERY login, so the owner's board says the same as Amir's
#   (S533: _s444_renames retired with amir_day's rebuild).  S524: the old whole-count proof is retired; the owner's hub (step 7)
#   reads the stage proof.  The extra amir_stage call on an owner read is accepted: its writes are the once-only stage events his own card causes.
# ==========================================================================================================================================
S521_KIT = "S521_AMIR_BOARD_STAGE_PROOF"
S521_RENAMES_WAIT_HI = "Naam badalna \u2014 orthotic voucher Marg mein sahi hone ke baad"           # the board's wording while the renames are not yet released
# S528 (D708, 3.3): ONE source of the stage's words. The staff lines say only what to do (no take-back, no "check this", no verdict); the
# verdict is the owner's -- his English sentence and his lines live here too, read by the hub (_s524_hub_proof), the checker's board and
# amir_day's Needs-you. The S521 proof-line helpers and S488's Hindi tail (stock_app's copy) are folded in here.
S528_KIT = "S528_AMIR_PAGE"
S528_RENAMES_DONE_HI = "Naam badal diye \u2713"
S528_PUR_HI = "Purchase report nikaaliye"                   # his ONE do-this line of the proof (R3-11): the wait is his own purchase export


def _s528_qty_en(v, item, packing, pack):
    """A signed quantity in the owner's words (qty_words, English); '%+d' when the words cannot be had."""
    try:
        if v is not None and _qty is not None:
            return _qty.signed(v, packing=(packing or None), pack=pack, name=item, lang="en")
    except Exception:                                          # noqa: BLE001
        pass
    try:
        return "%+d" % int(round(float(v)))
    except (TypeError, ValueError):
        return "?"


def _s537_qty_en(v, item, packing, pack):
    """S537: a quantity (unsigned) in the owner's words (qty_words, English); '%d' when the words cannot be had."""
    try:
        if v is not None and _qty is not None:
            return _qty.words(v, packing=(packing or None), pack=pack, name=item, lang="en")
    except Exception:                                          # noqa: BLE001
        pass
    try:
        return "%d" % int(round(float(v)))
    except (TypeError, ValueError):
        return "?"


def _s528_wrong_rows(rows, seqs):
    """The owner's lines for the proof's ok=False rows (3.4): 'Voucher <seq> (<kind>): <item> -- by Marg's closing of dd-mm-yyyy Marg moved
    <words>, the voucher said <words>' (+ ' (judged with its N sizes together)' for a family). English; never a figure for Amir."""
    out = []
    rows = rows or []
    for r in rows:
        vs = []
        for ks in r.get("keys") or []:
            try:
                s = seqs.get(_s446_unkey(ks))
            except Exception:                                  # noqa: BLE001
                s = None
            if s and ("voucher %d (%s)" % (s[0], VOUCHER_HI.get(s[1], s[1]))) not in vs:
                vs.append("voucher %d (%s)" % (s[0], VOUCHER_HI.get(s[1], s[1])))
        head = ", ".join(vs) or "voucher ?"
        head = head[0].upper() + head[1:]
        if r.get("marg") is None:
            why = "not in Marg's closing of %s" % (r.get("closing_day") or "?")
        else:
            why = "by Marg's closing of %s Marg moved %s, the voucher said %s" % (
                r.get("closing_day") or "?", _s528_qty_en(r.get("moved"), r.get("item"), r.get("packing"), r.get("pack")),
                _s528_qty_en(r.get("need_key"), r.get("item"), r.get("packing"), r.get("pack")))
            if r.get("family"):
                why += " (judged with its %d sizes together)" % sum(1 for x in rows if x.get("key") == r.get("key"))
        out.append(dict(item=r.get("item"), key=r.get("key"), closing_day=r.get("closing_day"), vouchers=vs, why=why,
                        text="%s: %s \u2014 %s" % (head, r.get("item"), why)))
    return out


def _s584_pur_landed(con, sp):
    """S584 (E of D737): the moment Amir's purchase report LANDED after the spine's purchase reach -- the newest VERIFIED mi_file row of a
    purchase type (PURCHASE_BILLWISE / PURCHASE_ITEMWISE / PURCHASE_BILLITEMWISE) whose received_at, folded as amir_day._norm_ts folds it
    ('YYYY-MM-DD HH:MM:SS'; the '+05:30' and the odd space dropped), is later than stamp_iso(reach(sp)['pur_stamp']). None when none has,
    when the spine or its purchase reach is missing (never 'every row is later'), or when there is no mi_file table. The judgment itself
    (tryable / covers / the verdict) still reads the spine: only the do-this line follows this fact."""
    try:
        if sp is None or not getattr(sp, "ok", False):
            return None
        ps = _sf.stamp_iso((_sf.reach(sp) or {}).get("pur_stamp"))
        if not ps:
            return None
        if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='mi_file'").fetchone():
            return None
        r = con.execute("SELECT MAX(substr(replace(received_at,'T',' '),1,19)) FROM mi_file WHERE verdict='VERIFIED' "
                        "AND type IN ('PURCHASE_BILLWISE','PURCHASE_ITEMWISE','PURCHASE_BILLITEMWISE')").fetchone()
        at = str((r[0] if r else "") or "").strip()[:19]
        return at if (len(at) == 19 and at > ps.replace("T", " ")[:19]) else None
    except Exception:                                          # noqa: BLE001
        return None


def _s587_pending_fix(st):
    """S587 (F-933): the proof rows a correction of Amir's (an amir_job 'fix:' row done AFTER the judged capture) holds back from 'wrong' --
    stage A's proof, or every unverified lot of stage C (amir_stage puts them in C['pending_fix']). [dict(item, done_at, closing_day)]."""
    st = st or {}
    if st.get("stage") == "A":
        return list(((st.get("A") or {}).get("proof") or {}).get("pending_fix") or [])
    if st.get("stage") == "C":
        return list((st.get("C") or {}).get("pending_fix") or [])
    return []


def _s587_dm_hm(ts):
    s = str(ts or "").replace("T", " ")
    return ("%s-%s %s" % (s[8:10], s[5:7], s[11:16])) if len(s) >= 16 else s


def _s521_stage_words(con, st):
    """{state, lines: [{hi, anchor}], card_hi, board_hi, owner_en, owner_lines: [dict(cls, target, text)], wrong_rows, questions} for the
    stage `st` (amir_stage's dict; None -> empty words, R3-19). The composition rule (R3-3): lines = the A/C line of the stage + the B line
    iff st['renames_visible'] (gone once B['verified_at'] is set), in that order; card_hi = board_hi = the lines joined with ' \u00b7 ';
    owner_en = the stage's English + the B line's English. Inside a stage the do-this line comes first. The staff words carry no verdict
    (D708) and no promise that is not true (R2-6); kholiye only as the verb of a door."""
    E = dict(state="", lines=[], card_hi="", board_hi="", owner_en="", owner_lines=[], wrong_rows=[], questions=[])
    if not st:
        return E
    try:
        root = int(st.get("count_id") or 0)
        stage = st.get("stage")
        A, B, C = st.get("A") or {}, st.get("B") or {}, st.get("C") or {}
        pr = _s488_stage_proof(st) or {}                       # None in B / done (R1-N3)
        seqs = _voucher_seq(con, root)
        lines, en, state, wrong = [], "", "", []
        landed = _s584_pur_landed(con, _s524_spine()) if (pr or {}).get("why") == "pur_behind" else None   # S584 (E of D737): his fact has landed

        def pur(p):
            return (" \u00b7 " + S528_PUR_HI) if ((p or {}).get("why") == "pur_behind" and not landed) else ""

        def landed_en():
            return "purchase report landed %s \u2014 judged at the spine's next build (within 10 minutes)" % landed[11:16]

        def fix_en(p):                                         # S587 (F-933): the lot waits on HIS corrections, made after the judged closing
            n = len((p or {}).get("pending_fix") or [])
            return "%d item%s Amir marked done after Marg's closing of %s \u2014 judged on the next closing taken after it" % (n, "" if n == 1 else "s", (p or {}).get("closing_day") or "?")

        def nv(rows):
            return len({ks for r in (rows or []) for ks in (r.get("keys") or [])}) or len(rows or [])

        def c_counts():
            return "Stage C: %d of %d entered \u00b7 %d released \u00b7 %d verified" % (int(C.get("entered") or 0), int(C.get("total") or 0),
                                                                                    int(C.get("released") or 0), int(C.get("verified") or 0))
        if stage == "A":
            tot, entd, pend, opn = int(A.get("total") or 0), int(A.get("entered") or 0), int(A.get("pending") or 0), int(A.get("open") or 0)
            ps = pr.get("state")
            if opn > 0:
                state = "wait"
                lines.append(dict(hi="Orthotic ke voucher: %d baaki \u2014 board kholiye" % opn, anchor="vouchers"))
                en = "Stage A: %d of %d entered" % (entd, tot)
            elif ps == "wrong":
                state = "wrong"
                lines.append(dict(hi="Orthotic voucher daal diye \u2713", anchor=None))
                wrong = _s528_wrong_rows(pr.get("rows"), seqs)
                en = "Stage A: all %d entered \u2014 %d voucher(s) do not agree with Marg's closing of %s" % (tot, nv(pr.get("rows")), pr.get("as_after") or "?")
            elif ps == "done":
                state = "done"
                lines.append(dict(hi="Orthotic voucher ho gaye \u2713", anchor=None))
                en = "Stage A: all %d proven on %s" % (tot, pr.get("as_after") or "?")
            else:
                state = "export"
                lines.append(dict(hi="Orthotic voucher daal diye \u2713" + pur(pr), anchor=None))
                en = (("Stage A: all %d entered \u2014 %s" % (tot, landed_en())) if landed else                        # S584
                      ("Stage A: all %d entered \u2014 %s" % (tot, fix_en(pr))) if pr.get("why") == "pending_fix" else   # S587 (F-933)
                      "Stage A: all %d entered \u2014 waiting: %s" % (tot, _s524_english_ending(pr) or "for the closing-stock export that proves them"))
            if pend > 0:
                en += " \u00b7 %d orthotic line(s) not yet on a voucher (make the round on the hub)" % pend
        elif stage == "C":
            lot = int(C.get("lots") or 0)
            if int(C.get("open") or 0) > 0:
                state = "wait"
                lines.append(dict(hi="Dawa ke voucher: %d \u2014 board kholiye" % int(C["open"]), anchor="vouchers"))
                en = c_counts()
            elif C.get("wrong"):
                state = "wrong"
                lines.append(dict(hi="Dawa ke voucher daal diye \u2713", anchor=None))
                wrong = _s528_wrong_rows(C.get("wrong"), seqs)
                en = "Stage C: lot %d \u2014 %d voucher(s) do not agree with Marg's closing of %s" % (lot, nv(C.get("wrong")), ((C.get("wrong") or [{}])[0] or {}).get("closing_day") or "?")
            elif C.get("waiting_export"):
                state = "export"
                lines.append(dict(hi="Dawa ke voucher daal diye \u2713" + pur(pr), anchor=None))
                en = (("Stage C: lot %d entered on %s \u2014 %s" % (lot, _s524_dmy(str(pr.get("last_at") or "")[:10]) or "?", landed_en())) if landed else   # S584
                      ("Stage C: lot %d entered on %s \u2014 %s" % (lot, _s524_dmy(str(pr.get("last_at") or "")[:10]) or "?", fix_en(pr))) if pr.get("why") == "pending_fix" else   # S587 (F-933)
                      "Stage C: lot %d entered on %s \u2014 waiting: %s" % (lot, _s524_dmy(str(pr.get("last_at") or "")[:10]) or "?",
                                                                          _s524_english_ending(pr) or "for the closing-stock export"))
            else:
                state = "done"
                lines.append(dict(hi="Dawa ke voucher ho gaye \u2713", anchor=None))
                en = c_counts()
        elif stage == "done":
            state = "done"
            lines.append(dict(hi="Stock ke voucher poore \u2713", anchor=None))
            en = "all vouchers entered and verified"
        elif stage == "B":
            state = "done"                                     # the orthotic vouchers proven and verified; the B line below is the stage's line
        b_en = ""
        if st.get("B") is not None and st.get("renames_visible") and not B.get("verified_at"):
            v, t_, q, a = int(B.get("verified") or 0), int(B.get("total") or 0), int(B.get("questions") or 0), len(B.get("old") or [])
            if B.get("open"):
                lines.append(dict(hi="Naam badalna: %d baaki \u2014 board kholiye" % len(B["open"]), anchor="renames"))
                b_en = "Stage B: %d of %d seen in Marg; %d to tick" % (v, t_, len(B["open"]))
            else:
                lines.append(dict(hi=S528_RENAMES_DONE_HI, anchor=None))
                b_en = "Stage B: %d of %d seen in Marg" % (v, t_) + ("; %d question(s) on Amir's board" % q if q else "") + \
                       ("; %d old name(s) still in Marg after 2 closings" % a if a else "")
        owner_lines = [dict(cls="warn", target="stock", text=r["text"]) for r in wrong]
        for pf in _s587_pending_fix(st):                       # S587 (F-933): his tap, not a Marg fact -- an info line, never 'wrong' (D737 §3 F)
            owner_lines.append(dict(cls="info", target="stock", text="%s: Amir marked it done %s \u2014 judged on the next closing taken after it"
                                    % (pf.get("item"), _s587_dm_hm(pf.get("done_at")))))
        # S537 (2.3, R1-9a): the guard's lines -- the owner's only; Amir never sees a held line. One line per held item, then one summary
        # line for the names the newest closing does not print (the guard not applied, charter 1b).
        G_ = (A if stage == "A" else C if stage == "C" else {})
        for h in G_.get("held") or []:
            vn = (" (%s voucher %d)" % (VOUCHER_HI.get(h["key"][1], h["key"][1]), int(h["seq"]))) if h.get("key") and h.get("seq") else ""
            why = h.get("why") or "below_zero"
            if why == "not_ready":                             # S577 (R3-C8): the spine's closing table is not ready -- held, never offered
                owner_lines.append(dict(cls="warn", target="stock", text="Count #%d: %s%s \u2014 held: the spine's closing table is not ready yet" % (root, h.get("item"), vn)))
            elif why == "past_shelf":                          # S577 (D715 a): it would take Marg past the shelf figure
                tk = str(h.get("taken") or "")
                owner_lines.append(dict(cls="warn", target="stock", text="Count #%d: %s%s \u2014 the count-day sum asks %s; it would take Marg to %s against the shelf figure %s (closing of %s, taken %s): not given to Amir"
                                        % (root, h.get("item"), vn, _s528_qty_en(h.get("change"), h.get("item"), h.get("packing"), h.get("pack")),
                                           _s537_qty_en(h.get("after"), h.get("item"), h.get("packing"), h.get("pack")), _s537_qty_en(h.get("shelf"), h.get("item"), h.get("packing"), h.get("pack")),
                                           _s524_dmy(h.get("as_on"))[:5], (tk[11:16] if len(tk) >= 16 else "?"))))
            else:
                owner_lines.append(dict(cls="warn", target="stock", text="Count #%d: %s%s \u2014 the count-day sum asks %s; Marg's closing of %s holds %s: not given to Amir"
                                        % (root, h.get("item"), vn, _s528_qty_en(h.get("change"), h.get("item"), h.get("packing"), h.get("pack")),
                                           _s524_dmy(h.get("as_on"))[:5], _s537_qty_en(h.get("marg_now"), h.get("item"), h.get("packing"), h.get("pack")))))
        if int(G_.get("unread") or 0):
            owner_lines.append(dict(cls="info", target="stock", text="Count #%d: closing not readable for %d item(s) \u2014 guard not applied"
                                    % (root, int(G_["unread"]))))
        if int(G_.get("not_shelf") or 0):                      # S577: the items the past-the-shelf test could not judge
            owner_lines.append(dict(cls="info", target="stock", text="Count #%d: not judged against the shelf for %d item(s) (a family figure, no count, goods not yet billed, or a bill keyed after the closing)"
                                    % (root, int(G_["not_shelf"]))))
        questions = []
        try:
            import item_alias                                  # noqa: PLC0415
            questions = item_alias.questions(con)
        except Exception:                                      # noqa: BLE001
            questions = []
        for qn in questions:
            if qn.get("event") == "both":
                owner_lines.append(dict(cls="warn", target="stock", text="Rename: Marg prints both '%s' and '%s' \u2014 a new item was made instead of a rename (no Accept)" % (qn.get("old_name"), qn.get("new_name"))))
            else:
                owner_lines.append(dict(cls="warn", target="stock", text="Rename: Marg prints '%s' \u2014 is it '%s'? (Accept on Amir's board)" % (qn.get("seen_name"), qn.get("new_name"))))
        for old in (B.get("old") or []) if st.get("B") is not None else []:
            owner_lines.append(dict(cls="warn", target="stock", text="Rename: '%s' still printed by Marg after 2 closings" % old))
        by_no = {}                                             # Marg numbers its ISSUE and RECEIVE vouchers in two series: a number repeats only within one kind
        for k, v in _s446_entered(con, root).items():
            by_no.setdefault((k[1], str(v[0] or "").strip()), []).append(k)
        for (kind, no), ks in sorted(by_no.items()):
            if no and len(ks) > 1:
                labs = ["%d (%s)" % (seqs[k][0], VOUCHER_HI.get(seqs[k][1], seqs[k][1])) for k in sorted(ks, key=lambda x: (x[0], x[2])) if k in seqs]
                owner_lines.append(dict(cls="warn", target="stock", text="Marg voucher number %s is written on vouchers %s" % (no, " and ".join(labs))))
        card_hi = " \u00b7 ".join(l["hi"] for l in lines)
        return dict(state=state, lines=lines, card_hi=card_hi, board_hi=card_hi, owner_en=" \u00b7 ".join(x for x in (en, b_en) if x),
                    owner_lines=owner_lines, wrong_rows=wrong, questions=questions)
    except Exception as e:                                     # noqa: BLE001 -- a screen never waits for its words: empty, and the cause on stderr
        print("_s521_stage_words: %s" % str(e)[:160], file=sys.stderr)
        return E


# ---- S521_AMIR_BOARD_STAGE_PROOF end -----------------------------------------------------------------------------------------------------


# ==========================================================================================================================================
# S524_AMIR_ONE_JUDGMENT (11-Oct-2026, D706; F-843 F-844 F-845 F-846 F-847 F-848 F-840): ONE proof of Amir's vouchers, read from the spine.
#   The charter (S303): what Marg says is read from the spine; what people do (the vouchers entered) is read once; what the system concludes
#   (did the voucher reach Marg?) is computed from those two and never stored as truth. The proof here judges a KEY -- the spine's own
#   (aliases and families folded: the belt sizes, the knee supports, the wrist splints are one key each) -- on its NET across EVERY entered
#   batch in the window, against Marg's closings carried by the spine's movements: proven at a try X iff
#        close(X) - close(R) - spine_move(end_day(R), end_day(X)] - vouchers(R.stamp < at <= X.stamp)  is within 0.5
#   (a purchase keyed after R's capture but dated at or before R's day is the spine's own TIMING reading: late_purchase). R is the newest clean
#   closing captured before the first entry; the tries are the first and the newest clean closings captured after the last entry that the
#   spine's reach covers (its newest sale and purchase exports reach the closing's day and were captured after it). A closing is CLEAN by the
#   estate's one capture-hour rule (push_expected._gap_side): captured on a later day than it is printed for, or on its own day at/after
#   22:00 (end_day = the printed day), or on its own day before 09:00 (it stands for the end of the day before); a same-day capture inside
#   shop hours is skipped. Every day SHOWN is the closing's printed as_on, dd-mm-yyyy.
#   Verdicts per key: proven = ok at any try; wrong = not proven and False at every try that gave one; no verdict otherwise (an `unseen`
#   row, printed by nothing). rows carries the ok=False rows ONLY. No row carries a figure for Amir to type (should=None): the words are the
#   row's own (qty_words, Hindi), and amir_day prints them. The stock_feed look is for the REASON only (S488's own rule), never the verdict.
#   Stage A is re-derived from its inputs on every read (F-844): open while a voucher is open, an orthotic line is still owed a voucher
#   (A["pending"]), or the proof is not done; the stored 'A verified' event is a record. The old whole-count proof (_proof_state,
#   _proof_pur_to, _proof_basis) is retired: hub step 7, the board's extra and stockmatch read the stage.
# ==========================================================================================================================================
S524_KIT = "S524_AMIR_ONE_JUDGMENT"
S524_MOVE_KINDS = ("SALE", "SALE_RETURN", "PURCHASE", "PURCHASE_RETURN", "RECONCILIATION")      # never OPENING
_S524_REPORT_CACHE = {}                                         # root -> (time, input stamp, the report)


def _report_cached(con, cid):
    """S524 (2.2): _pad_report_data for ONE root, kept in this process while its inputs stand -- the stamp is (MAX(id) of stock_shelf_fix,
    MAX(round_no) of the root's voucher lines, MAX(received_at) of stock_feed) -- and 600 s at most. Read by amir_stage (when no report is
    passed) (S533: its second reader _s444_renames is gone). NEVER handed to a route (api_pad_report writes into its d) and never written into."""
    try:
        root, _fam, R = _pad_family(con, cid)
    except Exception:                                          # noqa: BLE001
        return None
    if R is None:
        return None

    def one(sql, *a):
        try:
            r = con.execute(sql, a).fetchone()
            return r[0] if r else None
        except Exception:                                      # noqa: BLE001
            return None
    stamp = (one("SELECT MAX(id) FROM stock_shelf_fix"), one("SELECT MAX(round_no) FROM stock_voucher_line WHERE count_id=?", int(root)),
             one("SELECT MAX(received_at) FROM stock_feed"))
    now = dt.datetime.now().timestamp()
    hit = _S524_REPORT_CACHE.get(int(root))
    if hit and hit[1] == stamp and now - hit[0] < 600:
        return hit[2]
    d = _pad_report_data(con, int(root))
    _S524_REPORT_CACHE[int(root)] = (now, stamp, d)
    return d


def _s524_dmy(iso):
    s = str(iso or "")
    return ("%s-%s-%s" % (s[8:10], s[5:7], s[0:4])) if len(s) >= 10 and s[4] == "-" else s


def _s524_spine():
    """The spine through stock_watch's door (path _sw.SPINE_DB, read from the environment once at import); None when it cannot be read."""
    try:
        sp = _sw.Spine() if (STOCK_WATCH_OK and _sw is not None) else None
    except Exception:                                          # noqa: BLE001
        sp = None
    return sp if (sp is not None and getattr(sp, "ok", False)) else None


def _s524_built(sp):
    try:
        return str((sp.q("SELECT value FROM sp_meta WHERE key='built'") or [{"value": ""}])[0]["value"] or "")
    except Exception:                                          # noqa: BLE001
        return ""


def _s524_stamp_iso(stamp):
    """S577: stock_figure.stamp_iso -- the one stamp parser ('YYYYMMDD-HHMMSS' -> ISO; '' when it is not a stamp)."""
    return _sf.stamp_iso(stamp)


def _s524_end_day(as_on, stamp_iso):
    """S577: stock_figure.end_day -- the one capture rule (charter 11), moved verbatim; None for a mid-day capture."""
    return _sf.end_day(as_on, stamp_iso)


# S587: _s524_closings is retired -- the proof reads stock_figure.captures() (every capture by md5, a start capture once accepted: D740),
# never sp_close by printed day.


def _s524_reach(sp):
    """S577: stock_figure.reach -- the spine's sale and purchase reach, moved verbatim."""
    return _sf.reach(sp)


def _s570_covers(day, stamp, c, d):
    """S577: stock_figure.covers (S570, F-905), moved verbatim."""
    return _sf.covers(day, stamp, c, d)


def _s524_tryable(c, reach, con=None, ctx=None):
    """S577: stock_figure.tryable -- (ok, short); record_gaps reads the same rule (charter 1b). S587: the purchase half is purchase_cover
    (the reach, the newest exports after the closing, or Amir's visit cover -- the last needs con / ctx)."""
    return _sf.tryable(c, reach, con, ctx)


def _s524_mixed(sp):
    """The keys the spine's gate lists as printed both as packs:loose and as a plain figure -- skipped (why='mixed')."""
    try:
        import ast                                             # noqa: PLC0415
        r = sp.q("SELECT detail FROM sp_gate WHERE name LIKE 'no item is printed both%'")
        v = ast.literal_eval(str(r[0]["detail"] or "[]")) if r else []
        return set(str(x) for x in v) if isinstance(v, (list, tuple)) else set()
    except Exception:                                          # noqa: BLE001
        return set()


def _s524_key_of(sp, item, cache, ctx=None):
    """S577: stock_figure.key_of -- the one identity (sp_item's k20 for the printed name, spacing and case ignored; the ticked renames;
    else the spine's alias key), never bare K() (R1-B1). `cache` is the table's own dict, as before."""
    if item in cache:
        return cache[item]
    k = _sf.key_of(sp, item, ctx)
    cache[item] = k
    return k


def _s524_table(con, sp, root, ent, batches, first_at, last_at, at_of=None):
    """The per-key judgment table of one root for the window of these entries: R, after, the tries, and for every key of every entered batch
    in the window its verdict at each try (both tries). Cached by _s446_proof per (root, every entered (key, at), first_at, last_at, built,
    SPINE_DB); each call then filters the rows for ITS keys (stage C calls once per lot)."""
    kctx = _sf.Ctx(con, sp)                                    # S577 / S587: ONE context for the table -- identity, the captures, the cover
    closings = _sf.captures(sp, kctx)                          # S587: every capture by md5 (a start capture once accepted, D740); never sp_close by printed day
    clean = [c for c in closings if c["usable"]]
    before = [c for c in clean if c["stamp_iso"] < first_at]
    R = max(before, key=lambda c: (c["as_on"], c["stamp_iso"])) if before else None
    after = sorted([c for c in clean if c["stamp_iso"] > last_at], key=lambda c: (c["stamp_iso"], c["as_on"]))
    T = dict(R=R, after=after, tries=[], keys={}, kof={}, reach=None, mixed=set(), closings=closings, N=None, N_short="", N_ok=False)
    if R is None or not after:
        return T
    reach = _s524_reach(sp)
    T["reach"] = reach
    N = after[-1]                                              # S528 (F-851, charter 1b): the NEWEST capture -- "wrong" only when it, inside BOTH reaches, disagrees
    N_ok, N_short = _s524_tryable(N, reach, con, kctx)
    T["N"], T["N_short"], T["N_ok"] = N, N_short, N_ok
    # S587 (R2-B5): EVERY usable capture after the vouchers that the SALE reach covers is tried for ok=True, whatever its purchase cover -- an
    # agreeing voucher is proven at once; ok=False is read from N alone, and only while N is inside both reaches (purchase_cover, §3.2)
    tries = []
    for c in after:
        ok_c, short_c = _s524_tryable(c, reach, con, kctx)
        if ok_c or short_c == "pur":
            tries.append(c)
    T["tries"] = tries
    if not tries:
        return T
    mixed = _s524_mixed(sp)
    T["mixed"] = mixed
    kof = {}
    for b in batches.values():
        for item, _ch, _m in b["lines"]:
            _s524_key_of(sp, item, kof, kctx)
    T["kof"] = kof

    def close_of(c):                                           # S587: the capture's OWN rows by key (sp_close_name over its md5; the '' key dropped)
        return {k: float(sum(u for (_n, _p, u) in rows)) for k, rows in _sf._cn_rows(sp, c["md5"], kctx)[1].items() if k}
    cR = close_of(R)
    pR = _sf.morning_skip_keys(sp, R, kctx)                    # S587 (R2-B3): keys a morning capture (start / early) cannot judge -- on R, and per try below
    first_seen = {str(r["k20"]): str(r["f"] or "") for r in sp.q("SELECT k20, MIN(first_seen) AS f FROM sp_item GROUP BY k20")}
    late = {}
    try:
        d21 = (dt.date.fromisoformat(R["end_day"]) - dt.timedelta(days=21)).isoformat()
        for r in sp.q("SELECT k20, units FROM sp_move WHERE kind IN ('PURCHASE','PURCHASE_RETURN') AND date >= ? AND date <= ?", d21, R["end_day"]):
            late.setdefault(str(r["k20"]), []).append(float(r["units"] or 0))
    except ValueError:
        pass
    keys = {}
    for X in tries:
        need, vn, items_of = {}, {}, {}
        for kb, b in batches.items():
            if kb not in ent:
                continue
            at = str((at_of or {}).get(kb) or ent[kb][1] or "")[:19]   # S528 (R3-1): the batch's FIRST entry
            if R["stamp_iso"] < at <= X["stamp_iso"]:
                for item, ch, _m in b["lines"]:
                    k = kof[item]
                    need[k] = need.get(k, 0) + int(ch)
                    vn.setdefault(k, []).append(kb)
                    items_of.setdefault(k, set()).add(item)
        cX = close_of(X)
        pX = _sf.morning_skip_keys(sp, X, kctx)
        mv = {}
        for r in sp.q("SELECT k20, units FROM sp_move WHERE date > ? AND date <= ? AND kind IN (%s)" % ",".join("?" * len(S524_MOVE_KINDS)),
                      R["end_day"], X["end_day"], *S524_MOVE_KINDS):
            mv[str(r["k20"])] = mv.get(str(r["k20"]), 0.0) + float(r["units"] or 0)
        for k in need:
            e = keys.setdefault(k, dict(tries=[], items=set()))
            e["items"] |= items_of[k]
            t = dict(X=X, need=need[k], vouchers=list(vn[k]), ok=None, late=None)
            if k in mixed:
                t["why"] = "mixed"
            elif k in pR or k in pX:                           # S587 (R2-B3): a purchase of the printed day inside R or X (or a sale the verification could not place)
                t["why"] = pR.get(k) or pX.get(k)
            elif k not in cX:
                t["why"] = "absent_at_try"
            else:
                if k in cR:
                    r0 = cR[k]
                elif first_seen.get(k, "") > R["as_on"]:
                    r0 = 0.0
                else:
                    r0 = None
                if r0 is None:
                    t["why"] = "absent_before"
                else:
                    marg_move = cX[k] - r0
                    spine_move = mv.get(k, 0.0)
                    res = marg_move - spine_move - need[k]
                    ok, lp = abs(res) < 0.5, None
                    if not ok:
                        lp = _sf.late_match(res, late.get(k, []))     # S577: the one residual match (stock_figure; the voucher guard reads it too)
                        ok = lp is not None
                    t.update(ok=ok, late=lp, marg_move=marg_move, spine_move=spine_move, res=res, marg=cX[k])
            e["tries"].append(t)
    fixes = _s587_fix_done(con)                                # S587 (F-933): {item: done_at} -- Amir's 'fix:' jobs called done
    for k, e in keys.items():
        given = [t for t in e["tries"] if t["ok"] is not None]
        prov = [t for t in given if t["ok"]]
        tN = next((t for t in e["tries"] if t["X"] is N), None) if N_ok else None   # S587: N judges only inside both reaches; the try dicts hold the `after` objects
        e["proven"] = bool(prov)
        e["wrong"] = (not prov) and (tN is not None) and (tN["ok"] is False)              # S528 (F-851): wrong only by the newest capture
        e["pending_reach"] = (not prov) and bool(given) and (tN is None)                   # a False stands, N not judgeable yet (R1-C2)
        e["pending_fix"] = None
        if e["wrong"]:                                         # S587 (F-933): a correction he marked done AFTER the judged capture -- judged on the next capture
            nts = str(N.get("stamp_iso") or "").replace("T", " ")[:19]
            late_fix = [(it, fixes[it]) for it in sorted(e["items"]) if it in fixes and fixes[it] > nts]
            if late_fix:
                e["wrong"], e["pending_fix"] = False, dict(item=late_fix[0][0], done_at=late_fix[0][1])
        e["L"] = prov[0] if prov else (tN if tN else (given[-1] if given else (e["tries"][-1] if e["tries"] else None)))
    T["keys"] = keys
    return T


def _s587_fix_done(con):
    """S587 (F-933): {item: done_at ('YYYY-MM-DD HH:MM:SS')} of every amir_job 'fix:' row called done (his tap, or seen in Marg) -- the
    newest per item."""
    out = {}
    try:
        for subj, at in con.execute("SELECT subject, MAX(replace(done_at,'T',' ')) FROM amir_job WHERE key LIKE 'fix:%' AND done_at IS NOT NULL GROUP BY subject"):
            out[str(subj)] = str(at or "")[:19]
    except Exception:                                          # noqa: BLE001
        pass
    return out


def _s524_verdict(con, sp, T, keys, batches, last_at):
    """The proof for THESE keys from the table: state, rows (ok=False only), unseen (ok=None), as_before, as_after, last_at, items, proven_on."""
    R, tries, after = T["R"], T["tries"], T["after"]
    base = dict(rows=[], unseen=[], last_at=last_at, items=0, proven_on={}, text="", pending_fix=[])   # S587 (F-933): pending_fix beside the rows
    if R is None or not tries:
        res = dict(base, state="export")
        res.update(_s488_why(con, sp, T["closings"], R, after, last_at))
        return res
    L = tries[-1]
    kof = T["kof"]
    _whole_units_load(con)
    items = {}
    for kb in keys:
        b = batches.get(kb) or {}
        for item, ch, _m in b.get("lines") or []:
            e = items.setdefault(item, dict(need=0, pk=(b.get("pk") or {}).get(item, ("", None))))
            e["need"] += int(ch)
    rows, unseen, proven_on, pending_fix = [], [], {}, []

    def wd(fn, v, item, pk):
        if v is None or _qty is None:
            return None
        try:
            return fn(v, packing=(pk[0] or None), pack=pk[1], name=item, lang="hi")
        except Exception:                                      # noqa: BLE001
            return None
    for item in sorted(items):
        k = kof.get(item) or item
        e = T["keys"].get(k)
        t = (e or {}).get("L")
        ok = True if (e and e["proven"]) else (False if (e and e["wrong"]) else None)
        X = (t or {}).get("X") or L
        marg = (t or {}).get("marg")
        moved = ((t["marg_move"] - t["spine_move"]) if (t and "marg_move" in t) else None)
        need_key = (t or {}).get("need")
        pk = items[item]["pk"]
        row = dict(item=item, key=k, family=bool(e and len(e["items"]) > 1), need=items[item]["need"], need_key=need_key, moved=moved, marg=marg,
                   keys=[_s446_key(x) for x in ((t or {}).get("vouchers") or [])], ok=ok, closing_day=_s524_dmy(X["as_on"]),
                   late_purchase=(t or {}).get("late"), packing=pk[0], pack=pk[1], should=None,
                   marg_hi=wd(_qty.words if _qty else None, marg, item, pk), moved_hi=wd(_qty.signed if _qty else None, moved, item, pk),
                   need_hi=wd(_qty.signed if _qty else None, need_key, item, pk))
        if ok is True:
            proven_on[item] = _s524_dmy(X["as_on"])
        elif ok is False:
            rows.append(row)
        else:
            if e and e.get("pending_fix"):                       # S587 (F-933): his correction came after the judged capture -- judged on the next one
                unseen.append(dict(row, why="pending_fix", fix_done_at=e["pending_fix"]["done_at"]))
                pending_fix.append(dict(item=item, key=k, done_at=e["pending_fix"]["done_at"], closing_day=_s524_dmy(X["as_on"])))
            elif e and e.get("pending_reach"):                   # S528 (F-851): judgeable only once the spine reaches the newest closing
                unseen.append(dict(row, why="reach_" + (T.get("N_short") or "sale")))
            else:
                unseen.append(dict(row, why=((t or {}).get("why") or "no_verdict")))
    state = "done" if (not rows and not unseen) else ("wrong" if rows else "export")
    res = dict(base, state=state, rows=rows, unseen=unseen, items=len(items), proven_on=proven_on, as_before=_s524_dmy(R["as_on"]),
               as_after=_s524_dmy(L["as_on"]), pending_fix=pending_fix)
    if state == "export":
        pend = any(((T["keys"].get(kof.get(it) or it) or {}).get("pending_reach")) for it in items)
        res.update(_s488_why(con, sp, T["closings"], R, ([T["N"]] if (pend and T.get("N")) else after), last_at, unseen=unseen))   # S528: the newest capture is what it waits for; S603: the unseen rows
        if pending_fix and all(u.get("why") == "pending_fix" for u in unseen) and T.get("N"):   # S587 (F-933): the wait is his correction, not a report
            res.update(why="pending_fix", closing_day=_s524_dmy(T["N"]["as_on"]), closing_at=T["N"].get("stamp_iso"))
    return res


def _s524_english_ending(pr):
    """The owner's English ending for a waiting proof (amir_day._s488_ending's words); '' when it cannot be had."""
    try:
        import amir_day as _ad                                 # noqa: PLC0415 -- beside this file; it imports stock_app lazily
        return _ad._s488_ending(pr) or ""
    except Exception:                                          # noqa: BLE001
        return ""


def _s524_hub_proof(con, root, d):
    """Hub step 7 (stock_hub.html 174-179) from the stage: state done|now|wait, text (the owner's English from _s521_stage_words -- the same
    sentence as his Needs-you line), rows (the ok=False rows with their why), lines (his verdict lines), moved_without=0, plus stage, A, B, C."""
    try:
        st = amir_stage(con, root, d=d)
    except Exception as e:                                     # noqa: BLE001
        return dict(state="wait", text="The stage could not be read: %s" % str(e)[:120], rows=[], lines=[], moved_without=0, stage=None, A={}, B={}, C={})
    if not st:
        return dict(state="wait", text="Waits for the vouchers: no voucher round has been made yet.", rows=[], lines=[], moved_without=0, stage=None, A={}, B={}, C={})
    stage, A, B, C = st.get("stage"), st.get("A") or {}, st.get("B") or {}, st.get("C") or {}
    AP = A.get("proof") or {}
    sw = _s521_stage_words(con, st)
    if stage == "A":
        if int(A.get("open") or 0) > 0:
            state = "wait"
        elif AP.get("state") == "done":
            state = "done"
        elif AP.get("state") == "wrong":
            state = "now"
        else:
            state = "wait"
    elif stage == "C":
        state = "now" if C.get("wrong") else ("wait" if C.get("waiting_export") else "done")
    else:
        state = "done"
    rows = [dict(item=r["item"], ok=False, why=r["why"], key=r.get("key"), closing_day=r.get("closing_day")) for r in sw.get("wrong_rows") or []]
    return dict(state=state, text=sw.get("owner_en") or "", rows=rows, lines=sw.get("owner_lines") or [], moved_without=0, stage=stage, A=A, B=B, C=C)
# ---- S524_AMIR_ONE_JUDGMENT end -----------------------------------------------------------------------------------------------------------


# ==========================================================================================================================================
# S528_AMIR_PAGE (11-Oct-2026, D706 / D708 / D709; F-851 F-852 F-853 F-854) -- Kit 2 of three on Amir's page: the judgment reaches the screens
#   rightly, and the renames by identity. ONE light board (_amir_board_light) replaces the S227/S436/S446/S452/S521 board builders and
#   filters; ONE numbering (_voucher_seq); ONE source of the stage's words (_s521_stage_words, above); the door refuses a take-back
#   to a non-checker and a second entry; 'wrong' is said only inside both reaches (N = the newest capture); the proof window is a batch's FIRST
#   entry; api_snapshot no longer tells the rename memory (marg_take is the one door). The upload box left the staff board (F-853).
# ==========================================================================================================================================
def _dmy_any(s):
    """'2026-10-11', '2026-10-11T10:04:39', '11-10-2026' or '' -> 'dd-mm-yyyy' (or '' / the text unchanged when it is neither shape).
    S528 (R1-C14): entered_on is ISO for every row written from now on; the older rows are dd-mm-yyyy; every reader prints through this."""
    t = str(s or "").strip()
    if len(t) >= 10 and t[4] == "-" and t[7] == "-":
        return "%s-%s-%s" % (t[8:10], t[5:7], t[0:4])
    return t[:10]


def _amir_board_light(con, root, u, st):
    """Amir's board, light (3.5, charter 14): the fields the page reads and nothing else. A non-checker sees the stage's visible keys; a checker
    every batch of the root. vouchers[] carry the one number (_voucher_seq), the words of each line (_s437_line_words), the entry with its
    dd-mm-yyyy day, and can_clear / clear_hi for the checker only (the page holds no take-back word of its own)."""
    checker = _has_role(u, "checker")
    sw = _s521_stage_words(con, st)
    batches = _s446_batches(con, root)
    ent = _s446_entered(con, root)
    seqs = _voucher_seq(con, root)
    _whole_units_load(con)
    keys = list(batches) if (checker or not st) else [tuple(k) for k in (st.get("visible") or [])]
    keys = sorted([k for k in keys if k in batches], key=lambda k: (k[1] != "ISSUE", (seqs.get(k) or (0,))[0]))
    vouchers = []
    for k in keys:
        b = batches[k]
        seq = (seqs.get(k) or (0, k[1]))[0]
        lines = []
        for item, ch, mto in b["lines"]:
            pk = (b.get("pk") or {}).get(item, ("", None))
            w = _s437_line_words(item, pk[0] or "", pk[1] or 1, int(mto) - int(ch), int(ch), int(mto))
            lines.append(dict(item=item, packing=pk[0] or "", from_hi=w["from_hi"], to_hi=w["to_hi"], change_sign=(-1 if int(ch) < 0 else 1), qty_hi=w["qty_hi"]))
        e = ent.get(k)
        entered = dict(no=e[0], on=_dmy_any(e[2]), by=e[3], at_text=_r_stamp(e[1]) + " IST") if e else None
        v = dict(seq=seq, kind=k[1], n=len(lines), title_hi="%s \u2014 voucher %d" % (VOUCHER_HI.get(k[1], k[1]), seq), round_no=k[0], batch_no=k[2],
                 entered=entered, can_clear=bool(checker and e), lines=lines)
        if checker and e:
            v["clear_hi"] = "Wapas lein"
        vouchers.append(v)
    rn = _renames_safe(con)
    rows, summ = rn.get("rows") or [], rn.get("summary") or {}
    ready = bool(st and (st.get("stage") in ("B", "C", "done") or st.get("renames_visible")))
    any_planned = any(r.get("state") == "planned" for r in rows)
    out_rows = []
    if ready and (checker or any_planned):
        for r in rows:
            x = dict(old_name=r["old_name"], new_name=r["new_name"], state=r["state"], state_hi=(r["state_hi"] if checker else r.get("state_staff_hi") or r["state_hi"]),
                     done_by=r.get("done_by") or "", verified_as_on=_dmy_any(r.get("verified_as_on")))
            if checker and r["state"] in ("done", "amber", "question"):
                x["clear_hi"] = "Wapas"
            out_rows.append(x)
    questions = []
    if checker:
        for q in sw.get("questions") or []:
            questions.append(dict(rename_id=q.get("rename_id"), old_name=q.get("old_name"), new_name=q.get("new_name"), seen_name=q.get("seen_name"),
                                  as_on=_dmy_any(q.get("as_on")), event=q.get("event"), accept=(q.get("event") != "both")))
    total, verified = int(summ.get("total") or len(rows)), int(summ.get("verified") or 0)
    done_hi = S528_RENAMES_DONE_HI if (ready and not checker and rows and not any_planned and verified < total) else ""
    renames = dict(ready=ready, wait_hi=("" if ready else S521_RENAMES_WAIT_HI), verified=verified, total=total, questions=questions, rows=out_rows, done_hi=done_hi)
    salt_fix = [dict(item=s["item"], marg_now=s.get("marg_now") or "", salt_new=s["salt_new"], hi=s["hi"]) for s in _salt_fix_rows(con) if not s.get("marg_done")]
    try:
        rate_tasks = [dict(item=t["item"], packing=t.get("packing") or "", hi="Marg mein selling rate daaliye") for t in amir_rate_due(con)]
    except Exception:                                          # noqa: BLE001
        rate_tasks = []
    # S536 (D712): a reception arrival tap is the owner's Needs-you line (amir_day), never a row of this board -- the board sends
    # the Sunday and the fixes only.
    rest = dict(plan=None, fixes=[])
    try:
        W = _sw.amir_view(con) if STOCK_WATCH_OK else {}
        if W and W.get("ok"):
            rest = dict(plan=W.get("plan"),
                        fixes=[dict(item=x.get("item"), fix=x.get("fix"), at_text=x.get("at_text") or "") for x in (W.get("fixes") or [])])
    except Exception:                                          # noqa: BLE001
        pass
    last_closing = None
    try:
        r = con.execute("SELECT as_on, MAX(received_at) FROM stock_feed WHERE source LIKE 'push_snapshot%' GROUP BY as_on ORDER BY MAX(received_at) DESC LIMIT 1").fetchone()
        if r and r[1]:
            last_closing = dict(as_on=_dmy_any(r[0]), received_at_text=_r_stamp(r[1]), hi="Aakhri closing stock jo server ko mila: %s" % _r_stamp(r[1]))
    except Exception:                                          # noqa: BLE001
        last_closing = None
    try:
        day = con.execute("SELECT marg_as_on FROM stock_count WHERE id=?", (int(root),)).fetchone()
        day = _dmy_any(day[0]) if day else ""
    except Exception:                                          # noqa: BLE001
        day = ""
    C = (st or {}).get("C") or {}
    return dict(count_id=int(root), day=day, you=dict(user=(u or {}).get("user") or ""),
                stage=dict(stage=(st or {}).get("stage"), more=int(C.get("unreleased") or 0), per=int(C.get("per") or 0)),
                vouchers=vouchers, proof=dict(state=sw.get("state") or "", hi=sw.get("board_hi") or ""), renames=renames,
                salt_fix=salt_fix, rate_tasks=rate_tasks, rest=rest, last_closing=last_closing)
# ---- S528_AMIR_PAGE end -------------------------------------------------------------------------------------------------------------------


# ==========================================================================================================================================
# S1266_AMIR_FAST_PAGES (S687, 13-Dec-2026, the owner's word 16:01: "if Amir's issue can be fixed, then go ahead") -- Amir's pages were slow
# (6-11 s on a cold hit, 0.5-0.8 s warm) because _report_cached's report lives inside ONE gunicorn worker (the service runs two), expires at
# 600 s and is rebuilt on every Marg feed, and _pad_family ran before the cache was even asked. This block keeps the SAME report, built by
# the SAME function under the SAME rules (its three-part input stamp and 600 s at most), in one small side file shared by both workers and
# by the 2-minute warmer (report_warm_s1266.py, cron # S1266_AMIR_FAST_PAGES, 08:00-21:58). Nothing in finance.db is written or read
# differently; amir_stage and every page are untouched. Switch: /root/finance/_off/S1266_OFF (or ALL_OFF) -> the old road exactly.
# Any fault in the side file -> the old road. The side file is a cache: deleting it is always safe.
# ==========================================================================================================================================
KIT_S1266 = "S1266_AMIR_FAST_PAGES"
import pickle as _pk1266                                      # noqa: E402 -- S1266
import time as _t1266                                         # noqa: E402 -- S1266
_S1266_DIR = os.environ.get("FINANCE_CACHE_DIR") or os.path.join(HERE, "_cache")
_S1266_FILE = os.path.join(_S1266_DIR, "report_cache_s1266.db")
_S1266_TTL = 600                                              # the same bound as _report_cached's own
_S1266_WARN = [0.0]
_report_cached_before_s1266 = _report_cached


def _s1266_off():
    return os.path.exists(os.path.join(HERE, "_off", "S1266_OFF")) or os.path.exists(os.path.join(HERE, "_off", "ALL_OFF"))


def _s1266_say(msg):
    now = _t1266.time()
    if now - _S1266_WARN[0] > 300:                            # one line in five minutes at most
        _S1266_WARN[0] = now
        print("stock_app S1266: %s" % str(msg)[:200], file=sys.stderr)


def _s1266_cx():
    os.makedirs(_S1266_DIR, exist_ok=True)
    c = sqlite3.connect(_S1266_FILE, timeout=1.0)
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("CREATE TABLE IF NOT EXISTS rc (cid INTEGER PRIMARY KEY, root INTEGER NOT NULL, stamp TEXT NOT NULL, at REAL NOT NULL, "
              "kit TEXT NOT NULL, blob BLOB NOT NULL)")
    return c


def _s1266_stamp(con, root):
    """_report_cached's own input stamp, the same three reads (MAX id of stock_shelf_fix, the root's MAX voucher round, MAX stock_feed
    received_at), as JSON text."""
    def one(sql, *a):
        try:
            r = con.execute(sql, a).fetchone()
            return r[0] if r else None
        except Exception:                                      # noqa: BLE001
            return None
    return json.dumps([one("SELECT MAX(id) FROM stock_shelf_fix"), one("SELECT MAX(round_no) FROM stock_voucher_line WHERE count_id=?", int(root)),
                       one("SELECT MAX(received_at) FROM stock_feed")])


def _s1266_get(cid):
    """-> (root, stamp, at, blob) or None."""
    c = _s1266_cx()
    try:
        return c.execute("SELECT root, stamp, at, blob FROM rc WHERE cid=?", (int(cid),)).fetchone()
    finally:
        c.close()


def _s1266_put(cid, root, stamp, at, d):
    blob = _pk1266.dumps(d, protocol=_pk1266.HIGHEST_PROTOCOL)
    c = _s1266_cx()
    try:
        c.execute("INSERT INTO rc (cid, root, stamp, at, kit, blob) VALUES (?,?,?,?,?,?) ON CONFLICT(cid) DO UPDATE SET root=excluded.root, "
                  "stamp=excluded.stamp, at=excluded.at, kit=excluded.kit, blob=excluded.blob WHERE excluded.at >= rc.at",
                  (int(cid), int(root), stamp, float(at), KIT_S1266, blob))
        c.commit()
    finally:
        c.close()


def _s1266_root_now(con, cid):
    """_pad_family's own two reads for the root: None when the count is gone (the old road then answers None too)."""
    if not con.execute("SELECT 1 FROM stock_count WHERE id=?", (int(cid),)).fetchone():
        return None
    r = con.execute("SELECT part_of FROM stock_count_part WHERE count_id=?", (int(cid),)).fetchone()
    return int(r[0]) if r else int(cid)


def _s1266_fresh(con, row, cid, now=None):
    """The shared report when it still stands by the old rules: the count still resolves to the same root, its stamp equals today's and it
    is under 600 s old."""
    if not row:
        return None
    root, stamp, at, blob = row
    now = _t1266.time() if now is None else now
    if not (0 <= now - float(at) < _S1266_TTL):
        return None
    if _s1266_root_now(con, cid) != int(root):
        return None
    if _s1266_stamp(con, root) != stamp:
        return None
    return _pk1266.loads(blob)


def _s1266_store_from_process(cid, d, row):
    """After the old road built (or found) d in this worker, hand it to the shared file when it is newer than what the file holds."""
    for root, hit in list(_S524_REPORT_CACHE.items()):
        if hit[2] is d:
            at, stamp = float(hit[0]), json.dumps(list(hit[1]))
            if row is None or float(row[2]) < at or row[1] != stamp:
                _s1266_put(cid, root, stamp, at, d)
            return True
    return False


def _report_cached(con, cid):                                 # noqa: F811 -- S1266: the same report, shared by both workers
    if not cid or _s1266_off():
        return _report_cached_before_s1266(con, cid)
    row = None
    try:
        row = _s1266_get(cid)
        d = _s1266_fresh(con, row, cid)
        if d is not None:
            return d
    except Exception as e:                                     # noqa: BLE001 -- the old road below, always
        _s1266_say("the shared report could not be read: %s" % e)
    d = _report_cached_before_s1266(con, cid)
    if d is not None:
        try:
            _s1266_store_from_process(cid, d, row)
        except Exception as e:                                 # noqa: BLE001
            _s1266_say("the shared report could not be kept: %s" % e)
    return d


def s1266_warm(con, cid, refresh_after=420):
    """The warmer's one call: 'fresh' when the shared report stands and is younger than refresh_after seconds; else the old road builds it
    in this process (nothing in it yet, so it builds) and it is kept -> 'built' | 'none' (no report for this count). Reads finance.db only."""
    row = _s1266_get(cid)
    if row is not None and (_t1266.time() - float(row[2])) < refresh_after and _s1266_fresh(con, row, cid) is not None:
        return "fresh"
    _S524_REPORT_CACHE.pop(int(row[0]), None) if row else None
    d = _report_cached_before_s1266(con, cid)
    if d is None:
        return "none"
    return "built" if _s1266_store_from_process(cid, d, None) else "none"
# ---- S1266_AMIR_FAST_PAGES end ------------------------------------------------------------------------------------------------------------


# ==========================================================================================================================================
# S1274_AMIR_PROOF_SHARED (S687, 13-Dec-2026, the owner's word 16:01 -- Amir's pages fast; S1266's second half). With S1266 live his pages
# still took ~4 s once per worker every 5 minutes: _s446_proof's spine table (_s524_table, ~1.8 s here, ~4 s on the server) is cached in
# _S446_PROOF_CACHE inside ONE worker for 300 s. This block keeps the SAME entries (same key -- root, entered keys, window, spine build,
# SPINE_DB -- same (time, table) value, the same 300 s test, made by _s446_proof itself) in the S1266 side file too, shared by both workers,
# and the warmer (report_warm_s1266.py) refreshes them every 2 minutes through a read-only amir_stage. Nothing in finance.db changes.
# Switch: /root/finance/_off/S1274_OFF (or S1266_OFF / ALL_OFF) -> the old per-worker cache exactly. Any fault in the side file -> the old road.
# ==========================================================================================================================================
KIT_S1274 = "S1274_AMIR_PROOF_SHARED"
import hashlib as _h1274                                      # noqa: E402 -- S1274
_S1274_TTL = 300                                              # _s446_proof's own bound
_S1274_REFRESH = [None]                                       # the warmer sets seconds: an entry older than this is built again
_S1274_PUTS = [0]


def _s1274_off():
    return _s1266_off() or os.path.exists(os.path.join(HERE, "_off", "S1274_OFF"))


def _s1274_key(ck):
    return _h1274.md5(repr(ck).encode("utf-8")).hexdigest()


def _s1274_cx():
    c = _s1266_cx()
    c.execute("CREATE TABLE IF NOT EXISTS pc (k TEXT PRIMARY KEY, at REAL NOT NULL, kit TEXT NOT NULL, blob BLOB NOT NULL)")
    return c


class _S1274ProofCache(dict):
    """_S446_PROOF_CACHE, read through to the shared side file on a miss and written through on every new entry."""

    def get(self, k, default=None):
        hit = dict.get(self, k)
        if _s1274_off():
            return hit if hit is not None else default
        lim = _S1274_REFRESH[0] or _S1274_TTL
        now = _t1266.time()
        if hit is not None and 0 <= now - float(hit[0]) < lim:
            return hit
        try:
            c = _s1274_cx()
            try:
                row = c.execute("SELECT at, blob FROM pc WHERE k=?", (_s1274_key(k),)).fetchone()
            finally:
                c.close()
            if row and 0 <= now - float(row[0]) < lim:
                v = _pk1266.loads(row[1])
                dict.__setitem__(self, k, v)
                return v
        except Exception as e:                                 # noqa: BLE001 -- the old road
            _s1266_say("S1274 the shared proof could not be read: %s" % e)
        if _S1274_REFRESH[0]:
            return None                                        # the warmer: build it again
        return hit if hit is not None else default

    def __setitem__(self, k, v):
        dict.__setitem__(self, k, v)
        if _s1274_off():
            return
        try:
            blob = _pk1266.dumps(v, protocol=_pk1266.HIGHEST_PROTOCOL)
            c = _s1274_cx()
            try:
                c.execute("INSERT INTO pc (k, at, kit, blob) VALUES (?,?,?,?) ON CONFLICT(k) DO UPDATE SET at=excluded.at, kit=excluded.kit, "
                          "blob=excluded.blob WHERE excluded.at >= pc.at", (_s1274_key(k), float(v[0]), KIT_S1274, blob))
                c.execute("DELETE FROM pc WHERE at < ?", (_t1266.time() - 3600,))
                c.commit()
            finally:
                c.close()
            _S1274_PUTS[0] += 1
        except Exception as e:                                 # noqa: BLE001
            _s1266_say("S1274 the shared proof could not be kept: %s" % e)


_S446_PROOF_CACHE = _S1274ProofCache(_S446_PROOF_CACHE)       # noqa: F811 -- _s446_proof reads this name at call time


def s1274_warm(con, root, refresh_after=150):
    """The warmer's second call: amir_stage on the warmer's READ-ONLY connection, with entries older than refresh_after seconds built again
    (and so written to the side file). -> (entries kept, '' or the reason amir_stage stopped -- a rare event write refused by the read-only
    connection; what it built before that is kept)."""
    if _s1274_off():
        return 0, "off"
    n0, why = _S1274_PUTS[0], ""
    _S1274_REFRESH[0] = refresh_after
    try:
        amir_stage(con, int(root))
    except Exception as e:                                     # noqa: BLE001
        why = str(e)[:160]
    finally:
        _S1274_REFRESH[0] = None
    return _S1274_PUTS[0] - n0, why
# ---- S1274_AMIR_PROOF_SHARED end ----------------------------------------------------------------------------------------------------------


# ---- S1699_SANJ_BACK_FORTH (Sanjeevni S769, 27-Dec-2026; his 15:21, the parent's S1694) ---------------------------------------------------
#  stock_check_live.html and stock_diffs.html carry no <body> tag, so no after-hook could put the parent's Back / Home / Forward (or a staff
#  bar) on them. One <body> goes in before the first <div class="wrap">; a page that has one is left exactly as it is.
def _s1699_body(t):
    if "<body" in t.lower():
        return t
    return t.replace('<div class="wrap">', '<body>\n<div class="wrap">', 1)
