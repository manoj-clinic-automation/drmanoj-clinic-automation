#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""stock_adj.py -- S982_STOCK_SECTION (Sanjeevni session 547, 28-Nov-2026; D1113 section 2.5; kit B of S543_BATCH_SWAP_DESIGN).

STOCK AS ITS OWN SECTION.  For a batch swap Darpan makes two Marg bills whose customer name is STOCK: ONE sale (the old batches) and
ONE sale return (the newer batches, the same rate).  Neither is a customer, neither moves cash.  This module is the one place that
says what a STOCK bill is; every reader asks it.

  * THE NAME.  A bill is a STOCK bill when its customer text, normalised (capitals, every mark a space, single spaces), EQUALS one of
    the names in the setting `noncash.stock_names` (comma-separated, default "STOCK").  Never a substring: "STOCKIST", "STOCK ROOM
    MEDICINE" or a patient whose name holds the word are customers.
  * THE BOOKS.  day_resync writes a STOCK sale as ONE day_noncash_bill row with head 'other' and head_text MARK (the table's CHECK
    allows three heads only; no table is rebuilt), and a STOCK return as ONE cash_adjustment row whose reason starts ADJ_WORD -- the same
    road a home / procedure bill and its credit note take.  So the drawer never counts a STOCK bill: v_day_cash subtracts the row and
    adds the adjustment back, exactly as for home / procedure medicine.
  * THE PAGES show it as "Stock adjustment" -- never inside home / procedure, never inside "other without cash", never a counter
    return, never looked for in the bank.

Read only.  Fail-soft: every function answers "not a STOCK bill" / empty when a table is absent.
"""
import json
import re

KIT = "S982_STOCK_SECTION"
VERSION = "1.0"
NAME_KEY = "noncash.stock_names"
NAME_DEFAULT = "STOCK, STK, STOCK ADJ, STK ADJ, STOCK ADJUSTMENT, STOCK SWAP, STK SWAP, BATCH SWAP"
NAME_NOTE = ("S982: the WHOLE customer name(s) of Darpan's batch-swap bills (comma-separated, any case; matched as the whole name, "
             "never a part of one)")
HEAD = "other"
MARK = "STOCK ADJUSTMENT"
ADJ_WORD = "STOCK credit note "
LABEL = "Stock adjustment"
LABEL_HI = "STOCK bill (batch badla)"
UNIT = "medical"

_MARKS = re.compile(r"[^A-Z0-9]+")


def norm(text):
    """Capitals, every mark a space, single spaces, trimmed."""
    return " ".join(_MARKS.sub(" ", str(text or "").upper()).split())


def _has(con, table):
    try:
        return con.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table','view') AND name=?", (table,)).fetchone() is not None
    except Exception:                                    # noqa: BLE001
        return False


def names(con=None):
    """The set of normalised STOCK names (the setting, else the default)."""
    v = NAME_DEFAULT
    if con is not None and _has(con, "setting"):
        try:
            r = con.execute("SELECT value FROM setting WHERE key=?", (NAME_KEY,)).fetchone()
            if r is not None and str(r[0] or "").strip():
                v = str(r[0])
        except Exception:                                # noqa: BLE001
            pass
    out = {norm(w) for w in v.split(",") if norm(w)}
    return out or {norm(w) for w in NAME_DEFAULT.split(",")}


def is_stock_name(text, nm=None):
    """True when the customer text IS a STOCK name (the whole of it)."""
    t = norm(text)
    return bool(t) and t in (nm if nm is not None else names(None))


def is_stock_row(head, head_text):
    """A day_noncash_bill row written for a STOCK sale."""
    return str(head or "") == HEAD and norm(head_text) == MARK


def is_stock_adj(reason):
    """A cash_adjustment row written for a STOCK return."""
    return str(reason or "").startswith(ADJ_WORD)


def stock_bills(con, unit=UNIT, date_from=None, date_to=None):
    """{(bill_date, BILL_NO): 'sale' | 'return'} -- every bill of the period whose customer text is a STOCK name, read where the
    ingest keeps the text of a bill with no clinic ID and no phone (the review queue) and of a laddered / name-checked bill (the two
    identity tables).  date_to defaults to date_from; date_from None = every day."""
    nm = names(con)
    out = {}
    lo = date_from or "0000-00-00"
    hi = date_to or date_from or "9999-99-99"

    def put(day, bill, amount=None):
        b = str(bill or "").strip().upper()
        if not b or not day:
            return
        ret = b.startswith("CN") or (amount is not None and int(amount or 0) < 0)
        out[(str(day)[:10], b)] = "return" if ret else "sale"
    try:
        if _has(con, "sale_item_review") and _has(con, "day_entry"):
            for raw, guess, amt, bd in con.execute(
                    "SELECT r.raw_text, r.guess_name, r.amount_p, e.business_date FROM sale_item_review r "
                    "JOIN day_entry e ON e.id=r.day_entry_id WHERE e.unit=? AND e.business_date BETWEEN ? AND ?", (unit, lo, hi)):
                try:
                    j = json.loads(raw or "{}")
                except ValueError:
                    j = {}
                if not isinstance(j, dict):
                    j = {}
                if is_stock_name(bill_text(guess, j), nm):
                    put(str(j.get("bill_date") or bd)[:10], j.get("bill_no"), amt)
        for tbl in ("identity_resolution", "identity_dispute"):
            if _has(con, tbl):
                for bd, bill, bname in con.execute("SELECT business_date, bill_no, bill_name FROM %s WHERE unit=? "
                                                   "AND business_date BETWEEN ? AND ?" % tbl, (unit, lo, hi)):
                    if is_stock_name(bname, nm):
                        put(bd, bill)
    except Exception:                                    # noqa: BLE001
        return out
    return out


def bill_text(guess, raw):
    """The customer text of a parked bill, read exactly as day_resync reads it: the guess, else the name, else the description."""
    raw = raw if isinstance(raw, dict) else {}
    return guess or raw.get("patient_name") or raw.get("description") or ""


def text_bills(con, unit=UNIT, date_from=None, date_to=None):
    """{(bill_date, BILL_NO)} -- every bill of the period whose customer text the ingest kept somewhere (the review queue, the two
    identity tables).  A bill here that is not in stock_bills is known to be a customer's."""
    out = set()
    lo = date_from or "0000-00-00"
    hi = date_to or date_from or "9999-99-99"
    try:
        if _has(con, "sale_item_review") and _has(con, "day_entry"):
            for raw, bd in con.execute("SELECT r.raw_text, e.business_date FROM sale_item_review r JOIN day_entry e ON e.id=r.day_entry_id "
                                       "WHERE e.unit=? AND e.business_date BETWEEN ? AND ?", (unit, lo, hi)):
                try:
                    j = json.loads(raw or "{}")
                except ValueError:
                    j = {}
                if isinstance(j, dict) and str(j.get("bill_no") or "").strip():
                    out.add((str(j.get("bill_date") or bd)[:10], str(j.get("bill_no")).strip().upper()))
        for tbl in ("identity_resolution", "identity_dispute"):
            if _has(con, tbl):
                for bd, bill in con.execute("SELECT business_date, bill_no FROM %s WHERE unit=? AND business_date BETWEEN ? AND ?" % tbl,
                                            (unit, lo, hi)):
                    if str(bill or "").strip():
                        out.add((str(bd)[:10], str(bill).strip().upper()))
    except Exception:                                    # noqa: BLE001
        return out
    return out


def names_known(con, day, unit=UNIT):
    """True when the day's sale report has been applied (a day_entry), so every no-ID bill of the day sits in the review queue
    with its customer text -- a bill of that day that is NOT in stock_bills is a customer's."""
    try:
        return bool(_has(con, "day_entry") and con.execute(
            "SELECT 1 FROM day_entry WHERE unit=? AND business_date=?", (unit, str(day)[:10])).fetchone())
    except Exception:                                    # noqa: BLE001
        return False


def day_stock(con, day_entry_id):
    """dict(sale_p, back_p, net_p, sales=[{bill, amount_p}], backs=[{bill, amount_p}]) of one day's books."""
    out = dict(sale_p=0, back_p=0, net_p=0, sales=[], backs=[])
    try:
        if _has(con, "day_noncash_bill"):
            for bill, head, text, amt in con.execute("SELECT bill_no, head, head_text, amount_p FROM day_noncash_bill "
                                                     "WHERE day_entry_id=? ORDER BY bill_no", (day_entry_id,)):
                if is_stock_row(head, text):
                    out["sales"].append(dict(bill=bill, amount_p=int(amt or 0)))
                    out["sale_p"] += int(amt or 0)
        if _has(con, "cash_adjustment"):
            for reason, amt in con.execute("SELECT reason, amount_p FROM cash_adjustment WHERE day_entry_id=? ORDER BY id",
                                           (day_entry_id,)):
                if is_stock_adj(reason):
                    b = str(reason)[len(ADJ_WORD):].split(":")[0].strip()
                    out["backs"].append(dict(bill=b, amount_p=int(amt or 0)))
                    out["back_p"] += int(amt or 0)
    except Exception:                                    # noqa: BLE001
        pass
    out["net_p"] = out["sale_p"] - out["back_p"]
    return out


def selftest():
    ok = 0
    nm = names(None)
    for t, want in (("STOCK", True), ("stock", True), (" Stock. ", True), ("stk swap", True), ("STOCKIST", False),
                    ("RAM STOCK", False), ("", False), (None, False), ("S-T-O-C-K", False)):
        assert is_stock_name(t, nm) is want, (t, want)
        ok += 1
    assert "STOCK" in names(None) and "STK SWAP" in names(None) and "STOCKIST" not in names(None)
    assert is_stock_row("other", "STOCK ADJUSTMENT") and not is_stock_row("home_medicine", "STOCK ADJUSTMENT")
    assert not is_stock_row("other", "Pawan Fibre cast")
    assert is_stock_adj(ADJ_WORD + "CN00310: x") and not is_stock_adj("home medicine credit note CN00208: x")
    return ok + 4


if __name__ == "__main__":
    print("stock_adj selftest %d ok" % selftest())
