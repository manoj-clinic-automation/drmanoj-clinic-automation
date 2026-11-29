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

S1000_STOCK_RETURN_NAME (29-Nov-2026, Sanjeevni session 558).  THE NAME FIELD, read apart from the mobile field.
  Marg prints a bill's DESCRIPTION as ONE fixed-width cell: the mobile field in columns 1-10, one space, the NAME from column 12, a
  clinic ID last.  The real 28-Nov report holds CN00313 as "1" + ten spaces + "STOK" (15 characters).  marg_report.split_description
  (marg_report.py:133-145) squeezes every run of spaces to one, peels a TEN-digit mobile and a trailing 2-8 digit clinic ID; any
  other value in the mobile field (a stray "1", a 9-digit slip) stays glued in front of the name, so the review queue stores
  patient_name = guess_name = "1 STOK" (phone_last4 '', clinic_id '', guess_clinic_id NULL).  With `stock.name_field` = 1 (default):
  * THE SPLIT.  Text that still holds Marg's layout -- columns 1-10 carry no letter, column 11 is a space, column 12 is not -- is
    split there: the name is column 12 onward.  No stored row holds that layout today (the squeeze above runs before anything is
    stored), so every stored row takes the FALLBACK:
  * THE FALLBACK (stored text that cannot be split): the leading words that are digits through and through are taken off (any
    mobile value, real or junk: "1", "12345 6789", "+91 ..."), provided a word is left.  Nothing else is stripped: a word holding a letter
    is never touched, nothing is taken off the end (a trailing number sits in Marg's clinic-ID place), so "STOKIST", "RAM STOCK",
    "STOK 1" are never matched.  The ingest's stored rows are read, never changed.
  * the customer text is the text AS TYPED (the review queue's own patient_name, then the guess) -- sanjeevni_day's order.
  * a value in the mobile field never stops a STOCK name; a CLINIC ID on the bill always does: the review row's clinic ID (either
    column), an identity_dispute row (the bill carried an ID), an identity_resolution row found by its clinic ID rung.
  `stock.name_field` = 0 is S982 exactly (the whole text, the guess first, every bill).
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
KIT_S1000 = "S1000_STOCK_RETURN_NAME"
FIELD_KEY = "stock.name_field"
FIELD_DEFAULT = "1"
FIELD_NOTE = ("S1000: 1 = a STOCK bill is decided on Marg's NAME field alone (a value in the mobile field never stops it; a clinic ID "
              "always does); 0 = S982 exactly (the whole customer text)")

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


def field_on(con=None):
    """S1000: True unless the setting stock.name_field says 0 (absent = the default, 1)."""
    v = FIELD_DEFAULT
    if con is not None and _has(con, "setting"):
        try:
            r = con.execute("SELECT value FROM setting WHERE key=?", (FIELD_KEY,)).fetchone()
            if r is not None and str(r[0] or "").strip():
                v = str(r[0]).strip()
        except Exception:                                # noqa: BLE001
            pass
    return v != "0"


MOBILE_WIDTH = 10                                       # S1000: Marg's mobile field, columns 1-10; the name from column 12
_LETTER = re.compile(r"[A-Za-z]")


def name_field(text):
    """S1000: the NAME field of Marg's description, normalised.
    THE SPLIT -- text in Marg's own layout (columns 1-10 no letter, column 11 a space, column 12 not): column 12 onward.
    THE FALLBACK -- any other text (every row stored today: the ingest squeezes the spaces): the leading all-digit words taken
    off while a word is left.  '1 STOK' -> 'STOK'; '12345 6789 STOCK' -> 'STOCK'; 'STOK 1' -> 'STOK 1' (never the end);
    '1 STOKIST' -> 'STOKIST' (then never a STOCK name: the whole name is matched)."""
    raw = str(text or "")
    if (len(raw) > MOBILE_WIDTH + 1 and raw[MOBILE_WIDTH] == " " and raw[MOBILE_WIDTH + 1] != " "
            and raw[:MOBILE_WIDTH].strip() and not _LETTER.search(raw[:MOBILE_WIDTH])):
        return norm(raw[MOBILE_WIDTH + 1:])
    w = norm(raw).split()
    k = 0
    while k < len(w) - 1 and w[k].isdigit():
        k += 1
    return " ".join(w[k:])


def is_stock_field(text, nm=None):
    """S1000: True when the NAME field (the mobile field read apart) IS a STOCK name -- the whole of it."""
    if is_stock_name(text, nm):
        return True
    t = name_field(text)
    return bool(t) and t in (nm if nm is not None else names(None))


def typed_text(guess, raw):
    """S1000: the customer text AS TYPED -- the review row's own patient_name, then the guess, then the description
    (sanjeevni_day.typed_names' order)."""
    raw = raw if isinstance(raw, dict) else {}
    return raw.get("patient_name") or guess or raw.get("description") or ""


def review_is_stock(guess, raw, guess_cid=None, nm=None, field=True):
    """S1000: one review-queue row.  field False = S982 exactly."""
    raw = raw if isinstance(raw, dict) else {}
    if not field:
        return is_stock_name(bill_text(guess, raw), nm)
    if str(guess_cid or "").strip() or str(raw.get("clinic_id") or "").strip():
        return False                                    # a clinic ID on the bill: a patient's, never STOCK
    return is_stock_field(typed_text(guess, raw), nm)


def ident_is_stock(table, rung, bill_name, nm=None, field=True):
    """S1000: one identity_resolution / identity_dispute row.  field False = S982 exactly."""
    if not field:
        return is_stock_name(bill_name, nm)
    if table == "identity_dispute" or str(rung or "").strip().lower() == "clinic id":
        return False                                    # the bill carried a clinic ID
    return is_stock_field(bill_name, nm)


def is_stock_row(head, head_text):
    """A day_noncash_bill row written for a STOCK sale."""
    return str(head or "") == HEAD and norm(head_text) == MARK


def is_stock_adj(reason):
    """A cash_adjustment row written for a STOCK return."""
    return str(reason or "").startswith(ADJ_WORD)


def stock_bills(con, unit=UNIT, date_from=None, date_to=None, field=None):
    """{(bill_date, BILL_NO): 'sale' | 'return'} -- every bill of the period whose customer text is a STOCK name, read where the
    ingest keeps the text of a bill with no clinic ID and no phone (the review queue) and of a laddered / name-checked bill (the two
    identity tables).  date_to defaults to date_from; date_from None = every day.  S1000: field None = the setting
    stock.name_field; True / False forces the name-field rule / S982's rule (the re-sync compares the two)."""
    nm = names(con)
    fo = field_on(con) if field is None else bool(field)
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
            for raw, guess, gcid, amt, bd in con.execute(
                    "SELECT r.raw_text, r.guess_name, r.guess_clinic_id, r.amount_p, e.business_date FROM sale_item_review r "
                    "JOIN day_entry e ON e.id=r.day_entry_id WHERE e.unit=? AND e.business_date BETWEEN ? AND ?", (unit, lo, hi)):
                try:
                    j = json.loads(raw or "{}")
                except ValueError:
                    j = {}
                if not isinstance(j, dict):
                    j = {}
                if review_is_stock(guess, j, gcid, nm, fo):
                    put(str(j.get("bill_date") or bd)[:10], j.get("bill_no"), amt)
        for tbl in ("identity_resolution", "identity_dispute"):
            if _has(con, tbl):
                rung = "rung" if tbl == "identity_resolution" else "NULL"
                for bd, bill, bname, rg in con.execute("SELECT business_date, bill_no, bill_name, %s FROM %s WHERE unit=? "
                                                       "AND business_date BETWEEN ? AND ?" % (rung, tbl), (unit, lo, hi)):
                    if ident_is_stock(tbl, rg, bname, nm, fo):
                        put(bd, bill)
    except Exception:                                    # noqa: BLE001
        return out
    return out


def bill_text(guess, raw):
    """The customer text of a parked bill, read exactly as day_resync reads it: the guess, else the name, else the description."""
    raw = raw if isinstance(raw, dict) else {}
    return guess or raw.get("patient_name") or raw.get("description") or ""


def bill_is_stock(con, unit, day, bill, field=None):
    """S1000: True when the bill of that business day is a STOCK bill (stock_bills' own rule, the bill number alone)."""
    b = str(bill or "").strip().upper()
    return bool(b) and any(k[1] == b for k in stock_bills(con, unit, day, day, field))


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


def selftest_s1000():
    ok = 0
    n2 = set(names(None)) | {"STOK"}                             # S1000: the name field (STOK as a name the setting may hold)
    for t, cid, want in (("1 STOK", None, True), ("1          STOK", None, True), ("12345 6789 STOCK", None, True), ("STOK", None, True),
                         ("STOK.", None, True), (" stok ", None, True), ("1 STOK", "4471", False), ("STOK 1", None, False),
                         ("1 STOKIST", None, False), ("1 RAM STOK", None, False), ("1", None, False), ("1 2", None, False)):
        assert review_is_stock(None, {"patient_name": t, "clinic_id": ""}, cid, n2, True) is want, (t, cid, want)
        ok += 1
    assert review_is_stock(None, {"patient_name": "STOK", "clinic_id": "77"}, None, n2, True) is False
    assert review_is_stock("1 STOK", {"patient_name": "1 STOK"}, None, n2, False) is False       # S982 exactly: the whole name
    assert review_is_stock("STOK", {"patient_name": "STOK"}, None, n2, False) is True
    assert ident_is_stock("identity_dispute", None, "STOK", n2, True) is False and ident_is_stock("identity_dispute", None, "STOK", n2, False)
    assert ident_is_stock("identity_resolution", "mobile", "1 STOK", n2, True) and not ident_is_stock("identity_resolution", "clinic id", "STOK", n2, True)
    assert name_field("1 STOK") == "STOK" and name_field("STOK 1") == "STOK 1" and name_field("12") == "12"
    assert name_field("1" + " " * 10 + "STOK") == "STOK"                 # the real 28-Nov cell, columns kept: THE SPLIT
    assert name_field("123456789" + "  " + "STOK") == "STOK"             # a 9-digit slip, columns kept
    assert name_field("+91 12345 6789 STOK") == "STOK"                  # any mobile value
    assert name_field("RAMESH KUM STOK") == "RAMESH KUM STOK"            # a letter in columns 1-10: never split
    assert name_field("1 2 STOK") == "STOK" and name_field("1") == "1"
    return ok + 15


if __name__ == "__main__":
    print("stock_adj selftest %d ok, S1000 %d ok" % (selftest(), selftest_s1000()))
