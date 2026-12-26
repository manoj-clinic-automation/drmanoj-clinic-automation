#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""procroom.py -- S634_PROCROOM_LIST (D773 Kit 1; the owner's "okay to start", 08:31 IST 23-Oct-2026, on the S345 mock-ups),
with S635_PROCROOM_ORDERS (D773 Kit 2; the owner's "start", 20:55 IST 24-Oct-2026): his order, order <-> delivery, the month end.

S831_PROCROOM_SIMPLE (D982; the owner's "Final" on the mock-up v4, 14:40 IST 14-Nov-2026; built in the Scan App chat, session 461)
    HIS PAGE SIMPLIFIED (GET /procroom; the owner's only; NO staff screen changes): the tiles (spent, procedure revenue, procedures
    done, Fibrecast in stock today, waiting for you, the morning screen), each a link; Start here in three steps; Expenses and revenue
    -- the financial year month by month, the X-ray page's way: bought, procedures, ILI revenue, other procedures' revenue, revenue
    less bought (NO per-procedure column); each month opens to what was bought (dealer challans) and the procedures done, one row per
    PATIENT SLIP with its fee and its items, editable -- saved through the morning screen's own save (POST /procroom/used, day by day;
    a slip's earlier record voided, kept). Revenue = the fees on those patient slips (fin_span: price less discount, a rejected
    discount not taken off; 'nahi hua' and an approved cancellation left out), from the morning screen's floor. Stock now: his count
    and his reorder level in one Save; GLOVES IN WHOLE PAIRS, never a decimal (a box holds proc.gloves_box pairs). Yuvika's papers are
    "dealer challans" everywhere on this page ("slip" alone means the patient slip). The rest folded; a fixed "Top" button.

S643 (the owner, 06:43 IST 25-Oct-2026): his rate page cannot move a procedure between groups, and "ILI KNEE" sits under "Other" with
    no items -- on the morning screen a procedure that reads as an injection (ILI) and has no items of its own takes the items of his
    injection group (the injection, one of two; the D600 drape). His rate page is untouched.

S637 -- KIT 3 (the S342 plan C 6-9; D774; the S345 mock-up artboard 2; the owner's "start it", 21:45 IST 24-Oct-2026)
    SHAVEZ'S NEXT-MORNING SCREEN "Kal ke procedures" (/procroom/morning; Roman Hinglish; SWITCHED OFF for the staff until the owner
    switches it on -- settings proc.morning = 'on'; he sees it first): yesterday's X-ray / Proc slips with a procedure, read from the
    parent's slip book (finance.db: slip, slip_item -- READ ONLY, as scan_checks_s441 reads it); a slip whose clinic ID has no Docterz
    procedure line that day is "nahi hua" (skipped); before Docterz's report comes, every slip is shown. Each procedure's kit is his
    rate page's (owner_service_item: size x count, a tick, one of two), each line on his product list; pre-filled from the last time
    that procedure was entered (his page stores no usual quantity); the D600 drape a tick on casts and slabs; the gloves by his
    allowance (2 pairs a cast or slab, 1 an ILI) by themselves; "+ Saamaan jodein" for anything else. One Save for the day; a slip's
    earlier record is voided (kept); unchanged slips are not written. The days still to fill since the floor (S648) are offered. No rupee.
    Tables proc_use_slip, proc_use (no patient detail: the slip book's own id and the slip number only), proc_count.
    HIS PAGE: Used and in stock -- used (the morning screen), the stock from his last shelf count (+ bought after it, - used after
    it; gloves used in pairs, bought in boxes of his box size), "Order now" under his reorder level; the month-end match -- casts and
    slabs, ILIs, other procedures done, and each month-end product bought per ten procedures against the year's figure.

S635 -- KIT 2 (the S342 plan C 3-4; the S345 mock-up artboard 4)
    HIS ORDER: on the desk, a Procedure room paper may be marked "Dr Manoj's order" (his signed duplicate-book page) -- its lines
    are kept but COUNT NOTHING (proc_paper.role = 'order'); the slip that comes against it counts. A delivery slip is joined to its
    order on the desk (pre-chosen: the newest order before it, within 14 days, not yet delivered); one tap fills its lines from the
    order (he corrects). His page: an order with no delivery after proc.await_days (default 3) days is AWAITING; a slip with no order
    -- only papers scanned from the install on (procroom.orders_from, written by the installer; older slips are never flagged).
    THE MONTH END (his only): /procroom/month -- Yuvika's WhatsApp photos added (kept as the month's bill, beside the scans, never
    deleted), each read by the scan app's own reader (claude_reader.read, unchanged) in the background, matched to its scan and that
    scan's order; the flags: not scanned · quantities differ · rate up / down against the last · the month's total to pay. His Save
    of one photo puts his rates on the scan's lines (or its lines and rates, replacing them, when he corrected them), or -- not
    scanned -- makes a photo slip. A photo removed is kept (struck), and the slip it made is voided. No rupee on any staff screen.

THE OWNER'S RULINGS (D773, S342, 23-Oct-2026)
    The procedure-room goods have ONE product list, his: add, rename, retire, "rarely used"; a product is named by what it is and
    its size; the brand rides on each purchase line; spellings the reader produces map to it by alias. Every line of a slip has its
    own place: Procedure room · Home use (Dr MK) · Clinic equipment · OT (surgery cases, out of the procedure-room totals) ·
    Sanjeevni (orthotics -- moved there and flagged for him). Rates are HIS ONLY: never on a staff screen. History from April 2026
    (expense only) is entered from his WhatsApp photos.

WHAT THIS FILE IS
    A part of the asset app (asset_register.py), mounted by one guarded hook at its foot: if this file is absent or cannot load,
    the app runs exactly as before (the desk's Procedure room panel and the menu item then show nothing). Its tables come from its
    own ensure(db) (additive, idempotent):
        proc_item   the product list -- name, unit, how it is counted (per patient / month-end match / allowance), state (active /
                    rare / retired), brands, other spellings, reorder level, order on the list
        proc_slip   a slip with no scan on the desk (his WhatsApp photo) -- day, supplier, a note; voided, never deleted
        proc_line   one line of a paper (desk Save, SNAPSHOTS keyed on bill id + created_at, never on bill_items.id) or of a photo
                    slip -- product (or the name only, for a line kept elsewhere), brand, quantity, unit, PLACE, the rate read from
                    the paper (rate_read) and HIS rate (rate); a re-save voids the paper's old lines (kept) and writes the new ones
    Bought is COMPUTED WHEN READ (stationery.py's rule, S568 FIX1, with the group 'procedure'): a paper's line counts only while
    the paper is a live paper in Procedure room (the clinic lane, the group procedure) or a challan / estimate joined into one; a
    bill only when no challan / estimate is joined into it. A photo slip's line counts while the slip is not voided.
    Settings (the owner's, edited on his page): proc.gloves_cast (pairs a cast or slab, default 2), proc.gloves_ili (a pair an ILI,
    default 1), proc.gloves_box (pairs in a box; unset until he says).
    Addresses (the /scanapp prefix is added by the app's middleware), all the OWNER's:
        GET  /procroom              his page: worth a look, by product, by month (the financial year), elsewhere, the slips with
                                    their rates, + a slip from a photo, rarely used and retired, the list and the allowances
        POST /procroom/item         the list: add, edit, rare, retire, bring back (a product with lines is never deleted)
        POST /procroom/slip         a slip from a photo -- or its lines onto a scanned paper (B-xxxx) when the scan is on the desk
        POST /procroom/rates        his rates on one slip's lines
        POST /procroom/void         a photo slip voided (kept, struck through)
        POST /procroom/allow        the allowances
    The desk (sorting_desk.py) calls panel() / save_lines() / void_lines() for a paper in Procedure room. Its panel carries NO rate.
    S635 (Kit 2) adds: GET /procroom/month (the month end) . POST /procroom/month/photos . GET /procroom/month/photo/<id> .
    POST /procroom/month/check . POST /procroom/month/remove . POST /procroom/month/read -- all the OWNER's.
    S637 (Kit 3) adds: GET /procroom/morning, POST /procroom/morning/save (the owner and a manager; a manager only when switched on) .
    POST /procroom/morning/switch . POST /procroom/count (the owner's).
    S648 adds: GET /procroom/morning/api/open -- read only, JSON, for the parent's Aaj ka kaam line (the owner; a manager when switched
    on): {ok: true, open: <days still to fill>, slips: <slips>, text: 'Kal ke procedures: <n> din baaki (<m> parchi)', from: <floor>};
    signed out, refused or switched off: {ok: false, why} and NO open field. Baaki din reaches back to the floor (proc.morning_from,
    01-10-2026), not one week; the door, Baaki din and his page's line are one computation (open_days).
    S656 (the reviews' small points): a column a later kit added (proc_use.lkey) is added to a table made before it; a photo's lines
    are pre-matched for the month end's comparisons by ONE rule -- the products in use or rarely used, and a retired one only where
    that scan already holds it (photo_lines_for: the match, fits(), the quantities, the rates and the rate words); and the month end
    keeps the rates he typed when he changes Its scan.
"""
import datetime
import json
import math
import re
import sqlite3
import sys
import time

import os
import hashlib
import threading

from flask import abort, flash, g, jsonify, redirect, request, send_file, url_for

VERSION = """S1362"""  # S794 fold: the final version once
KIT1 = "S634"
KIT2 = "S635"
ORDERS_FROM_KEY = "procroom.orders_from"   # S635: the install moment (UTC, as bills.created_at); a slip scanned before it is never "no order"
AWAIT_KEY = "proc.await_days"              # S635: an order with no delivery after this many days is "awaiting" (his; default 3)
AWAIT_DAYS = 3
SUGGEST_DAYS = 14                          # a slip is pre-joined only to an order at most this many days before it
PHOTO_EXT = ("jpg", "jpeg", "png", "webp", "pdf")
PHOTO_MAX = 15 * 1024 * 1024
PHOTO_DIR = "procroom_month"               # under the app's uploads folder
MORNING_KEY = "proc.morning"               # S637: 'on' = Shavez's next-morning screen shown to the staff; anything else = off (he previews)
FIN_DB = os.environ.get("FINANCE_DB_FOR_SCANS", "/root/finance/finance.db")   # the parent's -- READ ONLY (as scan_checks_s441 reads it)
CATCHUP_DAYS = 7                           # (S637's week; S648: Baaki din reaches back to the floor below instead)
MORNING_FROM_KEY = "proc.morning_from"     # S648: the first day Baaki din and the door count (his setting; default below)
MORNING_FROM = "2026-10-01"                # S648: the parent's ask parent_S349_1 -- all of October for Shavez's backfill
AR = None                     # the asset app's module, handed in by init()
TODAY = None                  # the walk sets a made-up day here
MOUNTED = False
SEED_KEY = "procroom.seed_s634"
PLACES = (("proc", "Procedure room"), ("home", "Home use (Dr MK)"), ("equip", "Clinic equipment"), ("ot", "OT (surgery cases)"),
          ("sanj", "Sanjeevni (orthotics)"))
PLACE_WORD = dict(PLACES)
HOW = (("patient", "per patient"), ("match", "month-end match"), ("allowance", "allowance"))
HOW_WORD = dict(HOW)
STATES = (("active", "in use"), ("rare", "rarely used"), ("retired", "retired"))
STATE_WORD = dict(STATES)
UNITS = ("roll", "metre", "bottle", "box", "pack", "vial", "piece", "pair")
ORTHO = ("spica", "immobiliser", "immobilizer", "brace", "splint", "collar", "knee cap", "kneecap", "orthosis", "sling", "lumbo sacral",
         "ls belt", "lumbar belt", "abdominal belt", "cervical", "arm pouch", "pouch arm", "wrist binder", "knee binder", "clavicle")
SUPPLIER = "Yuvika Surgicals"
ALLOW = (("proc.gloves_cast", "2"), ("proc.gloves_ili", "1"), ("proc.gloves_box", ""), ("proc.await_days", "3"))
# The S342 table A, the owner's names (23-Oct-2026) -- (name, unit, how, state, brands, other spellings). Primecast is a fibre-cast
# brand, retired: its few left go under Fibrecast of that size (no product of its own).
SEED = (
    ('Fibrecast bandage 5"', "roll", "patient", "active", "Gloster, Duracast, Primecast", "fiber 5, fibre 5, gloster 5, duracast 5, primecast 5, prime 5, glostein 5, fibre cast 5"),
    ('Fibrecast bandage 4"', "roll", "patient", "active", "Gloster, Duracast, Primecast", "fiber 4, fibre 4, gloster 4, duracast 4, primecast 4, prime 4, glostein 4, fibre cast 4"),
    ('Fibrecast bandage 3"', "roll", "patient", "active", "Gloster, Duracast, Primecast", "fiber 3, fibre 3, gloster 3, duracast 3, primecast 3, prime 3, glostein 3, fibre cast 3"),
    ('Fibrecast bandage 2"', "roll", "patient", "active", "Gloster, Duracast, Primecast", "fiber 2, fibre 2, gloster 2, duracast 2, primecast 2, prime 2, glostein 2, fibre cast 2"),
    ('Stockinette 3"', "metre", "match", "active", "", "stockinett 3, stockinette roll 3, stockinette 3"),
    ('Stockinette 2"', "metre", "match", "active", "", "stockinett 2, stockinette roll 2, stockinette 2"),
    ("Histocalamine lotion 60 ml", "bottle", "match", "active", "", "histocalamine, histocal, histocalamine lotion"),
    ("Examination gloves", "box", "allowance", "active", "RMS", "examination gloves, exam gloves"),
    ("Rubber sheet", "piece", "match", "active", "", "rubber sheet, rubber sheets"),
    ('Roller bandage 6"', "roll", "patient", "active", "Dyna", "bandage 6, roller bandage 6, 13 cm 4 m, 13cm 4m, 13cm 4 mt, 13 cm 4 mt, 13cm 4 m"),
    ('Roller bandage 4"', "roll", "patient", "active", "", "bandage 4, roller bandage 4"),
    ('Cast padding 4"', "roll", "patient", "active", "Sofroll", "sofroll 4, soft roll 4, soffroll 4, cast padding 4"),
    ('Cast padding 6"', "roll", "patient", "active", "Sofroll", "sofroll 6, soft roll 6, soffroll 6, cast padding 6"),
    ('Elastoplast 4"', "roll", "match", "active", "", "elastoplast 4, elastoplast"),
    ('Surgical tape roll 2"', "roll", "match", "active", "Steripore", "steripore 2, steripore, tape roll, surgical tape"),
    ("Lox 2% with adrenaline (vial)", "vial", "match", "active", "", "lox adr, lox adrenaline, lox 2 adrenaline, lox with adrenaline"),
    ("Anawin (vial)", "vial", "match", "active", "", "anawin"),
    ("Lox 2% (vial)", "vial", "match", "active", "", "lox 2, lox 2 vial"),
    ("Zig-zag cotton 500 g", "pack", "match", "active", "", "zig zag, zigzag, zig zag cotton"),
    ("Betadine lotion", "bottle", "match", "active", "", "betadine lotion"),
    ("Betadine scrub", "bottle", "match", "active", "", "betadine scrub"),
    ("Savlon", "bottle", "match", "active", "", "savlon"),
    ("Surgical blade No. 23", "piece", "match", "active", "Glassvan, Easy Glide", "blade 23, glassvan 23, glass von 23, glassvan, easy glide"),
    ("POP powder", "pack", "match", "rare", "", "pop powder, plaster powder"),
    ("Surgiwear D600 drape", "piece", "patient", "active", "Surgiwear", "d600, minor drape plain d600, minor drape"),
    ("Plain towel drape D3031", "piece", "match", "active", "", "d3031, d303, plain towel"),
    ("Ethilon 2-0", "piece", "match", "active", "", "ethilon 2 0, ethilon"),
    ('Gypsona 4"', "roll", "patient", "rare", "", "gypsona 4, gipsona 4"),
    ('Gypsona 6"', "roll", "patient", "rare", "", "gypsona 6, gipsona 6"),
    ("Gauze than (9 m)", "piece", "match", "active", "", "gauze than, gauze"),
)

DDL = (
    "CREATE TABLE IF NOT EXISTS proc_item(id INTEGER PRIMARY KEY, name TEXT NOT NULL, unit TEXT NOT NULL DEFAULT 'piece', "
    "how TEXT NOT NULL DEFAULT 'match', state TEXT NOT NULL DEFAULT 'active', brands TEXT NOT NULL DEFAULT '', "
    "aliases TEXT NOT NULL DEFAULT '', reorder REAL, sort INTEGER NOT NULL DEFAULT 0, made_by TEXT, made_at TEXT)",
    "CREATE TABLE IF NOT EXISTS proc_slip(id INTEGER PRIMARY KEY, day TEXT NOT NULL, supplier TEXT NOT NULL DEFAULT '', "
    "note TEXT NOT NULL DEFAULT '', by_whom TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS proc_line(id INTEGER PRIMARY KEY, bill_id INTEGER, bill_created_at TEXT NOT NULL DEFAULT '', "
    "slip_id INTEGER, line_no INTEGER NOT NULL, name TEXT NOT NULL DEFAULT '', brand TEXT NOT NULL DEFAULT '', qty REAL, "
    "unit TEXT NOT NULL DEFAULT '', item_id INTEGER, ask INTEGER NOT NULL DEFAULT 0, place TEXT NOT NULL DEFAULT 'proc', "
    "rate_read REAL, rate REAL, rate_by TEXT NOT NULL DEFAULT '', day TEXT NOT NULL, ts REAL NOT NULL, by_whom TEXT, at TEXT, "
    "voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '')",
    "CREATE INDEX IF NOT EXISTS proc_line_bill ON proc_line(bill_id)",
    "CREATE INDEX IF NOT EXISTS proc_line_slip ON proc_line(slip_id)",
    # S635: a paper's role in Procedure room -- 'order' (his order: counts nothing) or 'slip' (a delivery; joined to its order)
    "CREATE TABLE IF NOT EXISTS proc_paper(id INTEGER PRIMARY KEY, bill_id INTEGER NOT NULL, bill_created_at TEXT NOT NULL DEFAULT '', "
    "role TEXT NOT NULL DEFAULT 'slip', order_bill_id INTEGER, order_created_at TEXT NOT NULL DEFAULT '', book_no TEXT NOT NULL DEFAULT '', "
    "by_whom TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '')",
    "CREATE INDEX IF NOT EXISTS proc_paper_bill ON proc_paper(bill_id)",
    # S635: the month end -- Yuvika's WhatsApp photos, kept as the month's bill; each read, matched, checked by him
    "CREATE TABLE IF NOT EXISTS proc_photo(id INTEGER PRIMARY KEY, ym TEXT NOT NULL, stored TEXT NOT NULL, orig_name TEXT NOT NULL DEFAULT '', "
    "md5 TEXT NOT NULL DEFAULT '', bytes INTEGER, by_whom TEXT, at TEXT, read_state TEXT NOT NULL DEFAULT 'waiting', read_json TEXT, "
    "read_at TEXT, read_error TEXT NOT NULL DEFAULT '', slip_day TEXT NOT NULL DEFAULT '', bill_id INTEGER, bill_created_at TEXT NOT NULL DEFAULT '', "
    "slip_id INTEGER, checked_at TEXT NOT NULL DEFAULT '', checked_by TEXT NOT NULL DEFAULT '', diffs TEXT NOT NULL DEFAULT '', "
    "voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '')",
    # S637: what was used -- one live row per procedure slip saved on the morning screen (its procedure, its group), and its lines
    "CREATE TABLE IF NOT EXISTS proc_use_slip(id INTEGER PRIMARY KEY, slip_ref TEXT NOT NULL, slip_no INTEGER, day TEXT NOT NULL, "
    "procs TEXT NOT NULL DEFAULT '', grp TEXT NOT NULL DEFAULT '', state TEXT NOT NULL DEFAULT 'done', by_whom TEXT, at TEXT, "
    "voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '')",
    "CREATE INDEX IF NOT EXISTS proc_use_slip_day ON proc_use_slip(day)",
    "CREATE TABLE IF NOT EXISTS proc_use(id INTEGER PRIMARY KEY, use_slip_id INTEGER NOT NULL, day TEXT NOT NULL, item_id INTEGER, "
    "name TEXT NOT NULL DEFAULT '', size TEXT NOT NULL DEFAULT '', qty REAL, unit TEXT NOT NULL DEFAULT '', src TEXT NOT NULL DEFAULT 'kit', "
    "kitkey TEXT NOT NULL DEFAULT '', lkey TEXT NOT NULL DEFAULT '', voided_at TEXT NOT NULL DEFAULT '')",
    "CREATE INDEX IF NOT EXISTS proc_use_slip_id ON proc_use(use_slip_id)",
    # S637: a shelf count -- the stock is the last count, plus what was bought after it, less what was used after it
    "CREATE TABLE IF NOT EXISTS proc_count(id INTEGER PRIMARY KEY, day TEXT NOT NULL, item_id INTEGER NOT NULL, qty REAL NOT NULL, "
    "by_whom TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '')",
)
TABLES = ("proc_item", "proc_slip", "proc_line", "proc_paper", "proc_photo", "proc_use_slip", "proc_use", "proc_count")


# ---------------------------------------------------------------------------------------------- the database's part
# S656: a column a later kit added to a table that may have been made before it -- added once, never changed after
ADD_COLS = (("proc_use", "lkey", "TEXT NOT NULL DEFAULT ''"),)


def ensure(db):
    """Additive and idempotent. Two gunicorn workers start at once: 'already exists' / 'duplicate column' from the second is normal."""
    for d in DDL:
        try:
            db.execute(d)
        except sqlite3.OperationalError as ex:
            if "already exists" not in str(ex).lower():
                raise
    for t, c, spec in ADD_COLS:
        have = {r[1] for r in db.execute("PRAGMA table_info(%s)" % t)}
        if have and c not in have:
            try:
                db.execute("ALTER TABLE %s ADD COLUMN %s %s" % (t, c, spec))
            except sqlite3.OperationalError as ex:
                if "duplicate column" not in str(ex).lower():
                    raise
    db.commit()


def ensure_at_mount(db_path, tries=3, wait=1.0, timeout=3):
    """As stationery.ensure_at_mount: 'database is locked' is retried briefly, then left to the installer's data step."""
    for i in range(max(1, tries)):
        db = None
        try:
            db = sqlite3.connect(db_path, timeout=timeout)
            ensure(db)
            return True
        except sqlite3.OperationalError as ex:
            if "locked" not in str(ex).lower():
                raise
            if i + 1 < tries:
                time.sleep(wait)
        finally:
            if db is not None:
                db.close()
    print("procroom: the database stayed locked at mount; its tables are left to the installer's data step", file=sys.stderr)
    return False


def ensure_path(db_path):
    con = sqlite3.connect(db_path, timeout=20)
    try:
        ensure(con)
    finally:
        con.close()
    return TABLES


def seed_step(db_path, out=print):
    """The installer's data step: the owner's list (S342 table A), once. ONE transaction with its done-key, checked first; a product
    already on the list by name (normalised) is left as it is. Returns 0."""
    con = sqlite3.connect(db_path, timeout=30)
    con.row_factory = sqlite3.Row
    con.isolation_level = None
    try:
        ensure(con)
        con.execute("BEGIN IMMEDIATE")
        if _setting(con, SEED_KEY, None) is not None:
            out("seed: already done (%s is set) -- nothing written" % SEED_KEY)
            con.execute("ROLLBACK")
            return 0
        have = {norm(r["name"]) for r in con.execute("SELECT name FROM proc_item")}
        at = _now()
        wrote = 0
        for k, (name, unit, how, state, brands, aliases) in enumerate(SEED, 1):
            if norm(name) in have:
                out("seed: already on the list -- %s" % name)
                continue
            con.execute("INSERT INTO proc_item(name, unit, how, state, brands, aliases, reorder, sort, made_by, made_at) VALUES(?,?,?,?,?,?,NULL,?,?,?)",
                        (name, unit, how, state, brands, aliases, k * 10, "the owner's list (S342)", at))
            wrote += 1
        con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (SEED_KEY, "%d products %s" % (wrote, at)))
        try:
            con.execute("INSERT INTO desk_audit(at, who, action, detail) VALUES(?,?,?,?)",
                        (at, "installer S634", "procroom_seed_s634", json.dumps({"products": wrote})))
        except sqlite3.Error:
            pass
        con.execute("COMMIT")
        out("seed: %d product(s) written; %s set" % (wrote, SEED_KEY))
        return 0
    except Exception:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise
    finally:
        con.close()


# ---------------------------------------------------------------------------------------------- small helpers
def _today():
    return TODAY or datetime.date.today()


def _ym():
    return _today().strftime("%Y-%m")


def _who():
    try:
        return g.user["display_name"] or g.user["username"]
    except Exception:                                                # noqa: BLE001
        return ""


def _role():
    try:
        return g.user["role"] or ""
    except Exception:                                                # noqa: BLE001
        return ""


def _now():
    try:
        return AR._now_ist()
    except Exception:                                                # noqa: BLE001
        return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _setting(db, key, default):
    try:
        r = db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return r[0] if (r and r[0] is not None) else default
    except sqlite3.Error:
        return default


def _num(v):
    if v is None or isinstance(v, bool):
        return None
    s = str(v).replace(",", "").replace("₹", "").replace("Rs.", "").replace("Rs", "").strip()
    if not s:
        return None
    try:
        f = float(s)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _plain(x):
    if x is None:
        return ""
    f = float(x)
    return ("%d" % f) if f == int(f) else ("%g" % round(f, 3))


def _grp(n):
    s = "%d" % n
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head)
    return head + "," + tail


def rs(x):
    """₹ with Indian grouping; paise shown only when there are any."""
    if x is None:
        return "—"
    f = float(x)
    neg = f < 0
    f = abs(f)
    if round(f, 2) == int(round(f, 2)):
        t = _grp(int(round(f)))
    else:
        t = _grp(int(f)) + ("%.2f" % (f - int(f)))[1:]
    return ("-" if neg else "") + "₹" + t


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s or "").lower()).strip()


def _clean(s, n):
    return re.sub(r"\s+", " ", str(s or "")).strip()[:n]


def _audit(db, action, detail):
    """Into the desk's own book (desk_audit, sorting_desk's table); fail-soft when it is absent."""
    try:
        db.execute("INSERT INTO desk_audit(at, who, action, detail) VALUES(?,?,?,?)",
                   (_now(), _who(), action, json.dumps(detail or {}, ensure_ascii=False)[:500]))
    except sqlite3.Error:
        pass


def _dmy(s):
    try:
        return datetime.date.fromisoformat(str(s)[:10]).strftime("%d-%m-%Y")
    except Exception:                                                # noqa: BLE001
        return s or ""


def _iso_day(s):
    """'23-09-2026', '23/09/2026' or '2026-09-23' -> '2026-09-23'; else None."""
    s = str(s or "").strip()
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", s) or None
    try:
        if m:
            return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
        m = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})", s)
        if m:
            return datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
    except ValueError:
        return None
    return None


def fy_of(day):
    """The financial year (April to March) a day falls in, by its starting year."""
    d = day if isinstance(day, datetime.date) else datetime.date.fromisoformat(str(day)[:10])
    return d.year if d.month >= 4 else d.year - 1


def fy_months(fy, upto=None):
    """['2026-04', ... '2027-03'], cut at `upto` (YYYY-MM) when given."""
    out = []
    for k in range(12):
        y, m = fy + (3 + k) // 12, (3 + k) % 12 + 1
        ym = "%04d-%02d" % (y, m)
        if upto and ym > upto:
            break
        out.append(ym)
    return out


def is_orthotic(name):
    k = " " + norm(name) + " "
    return any((" " + w + " ") in k for w in ORTHO)


# ---------------------------------------------------------------------------------------------- the list
def item_rows(db, states=None):
    try:
        rows = db.execute("SELECT * FROM proc_item ORDER BY CASE state WHEN 'active' THEN 0 WHEN 'rare' THEN 1 ELSE 2 END, sort, lower(name), id").fetchall()
    except sqlite3.Error:
        return []
    out = [dict(r) for r in rows]
    return [r for r in out if (states is None or r["state"] in states)]


def item_used(db, iid):
    return db.execute("SELECT 1 FROM proc_line WHERE item_id=? LIMIT 1", (iid,)).fetchone() is not None


def _words(s):
    return [w for w in norm(s).split() if w]


def _split(s):
    return [x.strip() for x in re.split(r"[,;\n]", str(s or "")) if x.strip()]


def prematch(name, items):
    """A pre-match (offered, never saved without a person's Save): the product whose name or one of whose other spellings has
    every word inside the line's words -- the one with the most words wins; a tie = no pre-match. Returns (item, brand)."""
    ws = set(_words(name))
    if not ws:
        return None, ""
    best, score, tie = None, 0, False
    for it in items:
        for a in [it["name"]] + _split(it["aliases"]):
            aw = set(_words(a))
            if not aw or not aw <= ws:
                continue
            n = len(aw)
            if n > score:
                best, score, tie = it, n, False
            elif n == score and best is not None and best["id"] != it["id"]:
                tie = True
    if best is None or tie:
        return None, ""
    brand = ""
    for b in _split(best["brands"]):
        if set(_words(b)) and set(_words(b)) <= ws:
            brand = b
            break
    return best, brand


def add_item(db, name, unit="piece", how="match", state="active", brands="", aliases="", reorder=None, who=None):
    """A new product -- or the one of the same name (normalised), never a second one. Returns (id, made). No commit."""
    name = _clean(name, 120)
    if not name:
        raise ValueError("Type the product's name.")
    for it in item_rows(db):
        if norm(it["name"]) == norm(name):
            return it["id"], False
    unit = _clean(unit, 30) or "piece"
    how = how if how in HOW_WORD else "match"
    state = state if state in STATE_WORD else "active"
    srt = (db.execute("SELECT COALESCE(MAX(sort),0) FROM proc_item").fetchone()[0] or 0) + 10
    cur = db.execute("INSERT INTO proc_item(name, unit, how, state, brands, aliases, reorder, sort, made_by, made_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                     (name, unit, how, state, _clean(brands, 200), _clean(aliases, 400), reorder, srt, who if who is not None else _who(), _now()))
    _audit(db, "proc_item_added", {"id": cur.lastrowid, "name": name, "unit": unit, "how": how, "state": state})
    return cur.lastrowid, True


# ---------------------------------------------------------------------------------------------- a paper's lines (the desk)
def _cols(db):
    return {r[1] for r in db.execute("PRAGMA table_info(bills)")}


def _here_sql(a):
    """The paper is in Procedure room NOW -- the clinic lane and the group procedure."""
    return "COALESCE(%s.lane,'clinic')='clinic' AND COALESCE(%s.subgroup,'')='procedure'" % (a, a)


def _paper_sql(db, a="b", here=True):
    """stationery._paper_sql's rules (S568 R1 B2 with K1 CORRECTION 1), for Procedure room: a paper's lines count only while it is
    a live paper there, or a challan / estimate joined into one; a bill only when no challan / estimate is joined into it."""
    cols = _cols(db)
    has_cs, has_co = "challan_state" in cols, "challan_of" in cols
    cof = (" OR c.challan_of=%s.id" % a) if has_co else ""
    joined = "%s.page_of IS NOT NULL" % a + ((" OR COALESCE(%s.challan_state,'') IN ('joined','deleted')" % a) if has_cs else "")
    head = ("COALESCE(%s.page_of, %s.challan_of)" % (a, a)) if has_co else ("%s.page_of" % a)
    live_head = ("EXISTS (SELECT 1 FROM bills h WHERE h.id=" + head + " AND h.dup_of IS NULL AND h.status<>'rejected' "
                 "AND h.page_of IS NULL AND " + _here_sql("h") + ")")
    own = (" AND " + _here_sql(a)) if here else ""
    return ("(%s.dup_of IS NULL%s AND ("
            "(COALESCE(%s.doc_kind,'') IN ('challan','estimate') AND ("
            "(%s.status<>'rejected' AND NOT (%s)) OR ((%s) AND %s)))"
            " OR (COALESCE(%s.doc_kind,'bill')='bill' AND %s.status<>'rejected' AND %s.page_of IS NULL AND NOT EXISTS ("
            "SELECT 1 FROM bills c WHERE COALESCE(c.doc_kind,'') IN ('challan','estimate') AND (c.page_of=%s.id%s)))))"
            % (a, own, a, a, joined, joined, live_head, a, a, a, a, cof))


def _not_order_sql(a="b"):
    """S635: the paper is not his order (an order's lines count nothing; the slip that comes against it does)."""
    return ("NOT EXISTS (SELECT 1 FROM proc_paper pp WHERE pp.bill_id=%s.id AND pp.bill_created_at=COALESCE(%s.created_at,'') "
            "AND pp.voided_at='' AND pp.role='order')" % (a, a))


def role_of(db, b):
    """S635: the paper's live role row (dict: role 'order' | 'slip', order_bill_id, order_created_at, book_no) or None."""
    try:
        r = db.execute("SELECT * FROM proc_paper WHERE bill_id=? AND bill_created_at=? AND voided_at='' ORDER BY id DESC LIMIT 1",
                       (b["id"], b["created_at"] or "")).fetchone()
    except sqlite3.Error:
        return None
    return dict(r) if r else None


def is_order(db, b):
    r = role_of(db, b)
    return bool(r and r["role"] == "order")


def paper_counts(db, b, here=True):
    """(True, '') when this paper's lines count now; else (False, why) -- the same rule as the page's read (_paper_sql)."""
    if is_order(db, b):
        return False, "it is Dr Manoj's order — an order counts nothing; the slip that comes against it does"
    try:
        if db.execute("SELECT 1 FROM bills b WHERE b.id=? AND " + _paper_sql(db, "b", here), (b["id"],)).fetchone():
            return True, ""
    except sqlite3.Error:
        return False, "the lines could not be read"
    dk = (b["doc_kind"] or "")
    if b["dup_of"]:
        return False, "a second scan adds nothing"
    if dk in ("receipt", "statement"):
        return False, "a receipt or a statement adds nothing"
    if here and not ((b["lane"] or "clinic") == "clinic" and (b["subgroup"] or "") == "procedure"):
        return False, "it is not in Procedure room now, so its lines add nothing"
    if dk in ("challan", "estimate") and (b["page_of"] or (b["challan_state"] if "challan_state" in b.keys() else "") in ("joined", "deleted")):
        return False, "the paper it is joined into is not in Procedure room now, so its lines add nothing"
    if b["status"] == "rejected" or b["page_of"]:
        return False, "a paper set aside, or a page of another paper, adds nothing"
    if dk not in ("challan", "estimate"):
        return False, "this bill joins a challan or estimate slip — the lines came from that; the bill adds nothing more"
    return False, "its lines add nothing"


def saved_lines(db, b):
    try:
        return [dict(r) for r in db.execute("SELECT * FROM proc_line WHERE bill_id=? AND bill_created_at=? AND voided_at='' ORDER BY line_no, id",
                                            (b["id"], b["created_at"] or ""))]
    except sqlite3.Error:
        return []


def read_lines(db, b, rd):
    """The paper's lines -- Claude's reading (name, qty, unit, rate) when there is one, else the paper's own items."""
    out = []
    if rd and rd.get("items"):
        for i in rd["items"]:
            out.append({"name": _clean(i.get("name"), 120), "qty": _num(i.get("qty")), "unit": _clean(i.get("unit"), 30), "rate": _num(i.get("rate"))})
    else:
        try:
            for r in db.execute("SELECT item_name, quantity, pack_size, rate FROM bill_items WHERE bill_id=? ORDER BY id", (b["id"],)):
                out.append({"name": _clean(r[0], 120), "qty": _num(r[1]), "unit": _clean(r[2], 30), "rate": _num(r[3])})
        except sqlite3.Error:
            pass
    return [x for x in out if x["name"]]


# ---------------------------------------------------------------------------------------------- S635: his orders, the slips against them
def _pday(b):
    """A paper's day: its own date, else the day it was scanned (IST)."""
    d = _iso_day(b["bill_date"]) if ("bill_date" in b.keys() and b["bill_date"]) else None
    if d:
        return d
    try:
        return (datetime.datetime.fromisoformat(str(b["created_at"])[:19]) + datetime.timedelta(minutes=330)).date().isoformat()
    except Exception:                                                # noqa: BLE001
        return ""


def _days(a, b):
    """Days from day a to day b (ISO), or None."""
    try:
        return (datetime.date.fromisoformat(str(b)[:10]) - datetime.date.fromisoformat(str(a)[:10])).days
    except Exception:                                                # noqa: BLE001
        return None


def _stamp(b):
    return b["stamp_no"] or ("#%d" % b["id"])


def _await(db):
    v = _num(_setting(db, AWAIT_KEY, None))
    return int(v) if (v is not None and v >= 0) else AWAIT_DAYS


def _yuv_or_unread(v):
    v = (v or "").strip().lower()
    return (not v) or ("yuvika" in v)


def order_rows(db):
    """Every live order: a live paper in Procedure room marked as his order. Newest first, each with its day (pday) and book no."""
    try:
        rows = db.execute("SELECT b.*, pp.book_no AS book_no FROM proc_paper pp JOIN bills b ON b.id=pp.bill_id "
                          "AND COALESCE(b.created_at,'')=pp.bill_created_at WHERE pp.voided_at='' AND pp.role='order' "
                          "AND b.dup_of IS NULL AND b.status<>'rejected' AND b.page_of IS NULL AND " + _here_sql("b")).fetchall()
    except sqlite3.Error:
        return []
    out = [dict(r) for r in rows]
    for o in out:
        o["pday"] = _pday(o)
    out.sort(key=lambda o: (o["pday"], o["id"]), reverse=True)
    return out


def slips_against(db, o):
    """The live slips (papers whose lines count in Procedure room) joined to this order, oldest first."""
    try:
        rows = db.execute("SELECT b.* FROM proc_paper pp JOIN bills b ON b.id=pp.bill_id AND COALESCE(b.created_at,'')=pp.bill_created_at "
                          "WHERE pp.voided_at='' AND pp.role='slip' AND pp.order_bill_id=? AND pp.order_created_at=? AND "
                          + _paper_sql(db, "b") + " AND " + _not_order_sql("b"), (o["id"], o["created_at"] or "")).fetchall()
    except sqlite3.Error:
        return []
    out = [dict(r) for r in rows]
    for s in out:
        s["pday"] = _pday(s)
    return sorted(out, key=lambda s: (s["pday"], s["id"]))


def _qkey(l):
    return ("i%d" % l["item_id"]) if l.get("item_id") else ("n" + norm(l.get("name")))


def _lname(byid, l):
    return (byid.get(l.get("item_id")) or {}).get("name") or l.get("name") or ""


def order_state(db, o, today=None, await_days=None, byid=None):
    """One order: its lines, the slips against it, and its state -- 'ordered' (younger than the await days), 'awaiting' (no slip
    after them), 'part' (a product came short), 'delivered'; with the differences, product by product (all places)."""
    today = today or _today()
    aw = _await(db) if await_days is None else await_days
    byid = byid if byid is not None else {i["id"]: i for i in item_rows(db)}
    ol, sl = saved_lines(db, o), slips_against(db, o)
    want, got, names = {}, {}, {}
    for l in ol:
        k = _qkey(l)
        want[k] = want.get(k, 0) + (l["qty"] or 0)
        names.setdefault(k, _lname(byid, l))
    for s in sl:
        for l in saved_lines(db, s):
            k = _qkey(l)
            got[k] = got.get(k, 0) + (l["qty"] or 0)
            names.setdefault(k, _lname(byid, l))
    diffs = []
    if sl:
        for k in want:
            if round(got.get(k, 0), 3) != round(want[k], 3):
                diffs.append("%s: ordered %s, came %s" % (names[k], _plain(want[k]), _plain(got.get(k, 0))))
        for k in got:
            if k not in want:
                diffs.append("%s: not on the order, came %s" % (names[k], _plain(got[k])))
    age = _days(o["pday"], today.isoformat())
    if not sl:
        state = "awaiting" if (age is not None and age > aw) else "ordered"
    else:
        state = "part" if any(round(got.get(k, 0), 3) < round(want[k], 3) for k in want) else "delivered"
    return {"id": o["id"], "stamp": _stamp(o), "day": o["pday"], "book": o.get("book_no") or "", "age": age, "state": state,
            "lines": [{"name": _lname(byid, l), "qty": l["qty"], "unit": l["unit"]} for l in ol],
            "slips": [{"id": s["id"], "stamp": _stamp(s), "day": s["pday"]} for s in sl], "diffs": diffs}


def desk_orders(db, b, byid=None):
    """For the desk's panel of a slip: the orders it may come against (live orders from 60 days before its day to 3 after, and the
    one it is joined to), newest first, each with its lines for the fill (NO rate) -- and the suggested one: the newest order at most
    SUGGEST_DAYS before it with no slip against it yet. Returns (orders, their lines, suggested id or None)."""
    byid = byid if byid is not None else {i["id"]: i for i in item_rows(db)}
    day = _pday(b)
    cur = role_of(db, b)
    cur_id = cur["order_bill_id"] if (cur and cur["role"] == "slip") else None
    out, olines, sug = [], {}, None
    for o in order_rows(db):
        if o["id"] == b["id"]:
            continue
        d = _days(o["pday"], day) if day else None
        if o["id"] != cur_id and (d is None or d < -3 or d > 60):
            continue
        ol = saved_lines(db, o)
        done = [s for s in slips_against(db, o) if s["id"] != b["id"]]
        out.append({"id": o["id"], "lab": "%s · %s%s · %d line%s%s" % (_stamp(o), _dmy(o["pday"])[:5],
                                                                      (" · book %s" % o["book_no"]) if o.get("book_no") else "",
                                                                      len(ol), "" if len(ol) == 1 else "s", " · delivered" if done else "")})
        olines[str(o["id"])] = [{"name": _lname(byid, l), "qty": _plain(l["qty"]), "unit": l["unit"], "brand": l["brand"], "place": l["place"],
                                 "item": str(l["item_id"]) if l["item_id"] else ("ask" if l["ask"] else "free")} for l in ol]
        if sug is None and not done and d is not None and 0 <= d <= SUGGEST_DAYS:
            sug = o["id"]
        if len(out) >= 12:
            break
    return out, olines, sug


def _save_role(db, b, extra, who):
    """S635: the paper's role from the desk's Save -- his order (with its book page number), or a slip against one of his orders, or
    a slip with no order. A change voids the old row (kept). Returns the words ('' when nothing changed). Refusals raise ValueError."""
    role = "order" if str(extra.get("pr_role") or "") == "order" else "slip"
    oid, ocr, book, o = None, "", "", None
    if role == "order":
        book = _clean(extra.get("pr_book"), 20)
    else:
        sel = str(extra.get("pr_order") or "").strip()
        if sel:
            o = next((x for x in order_rows(db) if sel.isdigit() and x["id"] == int(sel) and x["id"] != b["id"]), None)
            if o is None:
                raise ValueError("Procedure room: that is not one of Dr Manoj's orders in Procedure room now — choose another, or no order.")
            oid, ocr = o["id"], o["created_at"] or ""
    cur = role_of(db, b)
    if cur and cur["role"] == role and (cur["order_bill_id"] or None) == oid and (cur["book_no"] or "") == book:
        return ""
    if cur is None and role == "slip" and oid is None:
        return ""                                                    # a slip with no order and nothing before: nothing to keep
    now = _now()
    if cur:
        db.execute("UPDATE proc_paper SET voided_at=?, voided_by=? WHERE bill_id=? AND bill_created_at=? AND voided_at=''",
                   (now, who, b["id"], b["created_at"] or ""))
    if role == "order" or oid is not None:
        db.execute("INSERT INTO proc_paper(bill_id, bill_created_at, role, order_bill_id, order_created_at, book_no, by_whom, at) VALUES(?,?,?,?,?,?,?,?)",
                   (b["id"], b["created_at"] or "", role, oid, ocr, book, who, now))
    _audit(db, "proc_paper_role", {"bill": b["id"], "role": role, "order": oid, "book": book, "was": (cur or {}).get("role")})
    if role == "order":
        return "Marked as Dr Manoj's order%s." % ((" (book page %s)" % book) if book else "")
    if oid is not None:
        return "Joined to order %s." % _stamp(o)
    return "No order now."


def _item_view(i):
    return {"id": i["id"], "name": i["name"] + (" (retired)" if i["state"] == "retired" else ""), "unit": i["unit"],
            "brands": _split(i["brands"]), "rare": i["state"] == "rare"}


def panel(db, b, rd, owner=False):
    """The desk's Procedure room panel for one paper: its lines (the saved snapshot first, else the read line with a pre-match and
    a place -- an orthotic is pre-placed at Sanjeevni and flagged), the products, whether its lines count. NO RATE in it."""
    items = item_rows(db)
    byid = {i["id"]: i for i in items}
    rl = read_lines(db, b, rd)
    saved = {}
    for s in saved_lines(db, b):
        saved.setdefault(s["line_no"], s)
    held = {s["item_id"] for s in saved.values() if s["item_id"]}
    usable = [i for i in items if i["state"] in ("active", "rare") or i["id"] in held]
    n = max([len(rl)] + list(saved.keys())) if (rl or saved) else 0
    lines = []
    for k in range(1, n + 1):
        s, r = saved.get(k), (rl[k - 1] if k - 1 < len(rl) else None)
        if s is not None:
            it = byid.get(s["item_id"]) if s["item_id"] else None
            sel = str(s["item_id"]) if s["item_id"] else ("ask" if s["ask"] else "free")
            lines.append({"no": k, "name": s["name"], "qty": _plain(s["qty"]), "unit": s["unit"] or (it["unit"] if it else ""),
                          "brand": s["brand"], "place": s["place"], "item": sel, "saved": True, "sug": False, "hand": r is None,
                          "orth": s["place"] == "sanj"})
        elif r is not None:
            it, br = prematch(r["name"], usable)
            orth = is_orthotic(r["name"]) and it is None
            lines.append({"no": k, "name": r["name"], "qty": _plain(r["qty"]), "unit": r["unit"] or (it["unit"] if it else ""),
                          "brand": br, "place": "sanj" if orth else "proc", "item": (str(it["id"]) if it else ("free" if orth else "")),
                          "saved": False, "sug": bool(it) or orth, "hand": False, "orth": orth})
    noread = not rl and not saved
    # S635: his order, or the order this slip comes against (pre-chosen: the newest open one just before it)
    r = role_of(db, b)
    role = r["role"] if r else "slip"
    ords, olines, sug = desk_orders(db, b, byid) if role == "slip" else ([], {}, None)
    if r and role == "slip":
        sel = str(r["order_bill_id"]) if (r["order_bill_id"] and str(r["order_bill_id"]) in olines) else ""
    else:
        sel = str(sug) if (sug and role == "slip") else ""
    filled = False
    if noread and sel and olines.get(sel):                           # nothing read: the system fills the lines from the order -- he corrects
        for k, x in enumerate(olines[sel], 1):
            lines.append(dict(x, no=k, saved=False, sug=True, hand=False, orth=x["place"] == "sanj"))
        filled = True
    elif noread:
        lines.append({"no": 1, "name": "", "qty": "", "unit": "", "brand": "", "place": "proc", "item": "", "saved": False, "sug": False,
                      "hand": True, "orth": False})
    ok, why = paper_counts(db, b, here=False)                       # the panel shows only with Procedure room chosen
    return {"lines": lines, "items": [_item_view(i) for i in usable], "places": [list(p) for p in PLACES], "owner": bool(owner),
            "noread": noread, "counts": ok, "why": why,
            "role": role, "order": sel, "book": (r["book_no"] if (r and role == "order") else ""), "orders": ords, "olines": olines,
            "filled": filled}


def _key_of(t):
    no, name, brand, q, unit, place, iid, ask = t[:8]
    return (no, norm(name), norm(brand), "" if q is None else "%.4f" % q, unit, place, iid or 0, ask)


def save_lines(db, b, lines, who=None, owner=False, extra=None):
    """One desk Save's lines for this paper. An untouched line (no product chosen) is not stored and never blocks the Save. A
    Procedure room line needs a product from the list -- or 'not on the list' (ask: it waits on his page for his list); a line kept
    elsewhere may carry its name only (free). 'new' (the owner only) adds the line's name to the list first. The rate read from
    the paper rides along unseen (rate_read); his own rate on a line that did not change is kept. A re-save REPLACES the paper's
    own lines (the old ones voided and kept). No commit. Returns the Save's words. Refusals raise ValueError (plain words).
    S635: extra = the desk's whole Save; its pr_role ('order' | 'slip'), pr_order (the order's paper id) and pr_book are kept first."""
    who = _who() if who is None else who
    rmsg = _save_role(db, b, extra, who) if (isinstance(extra, dict) and "pr_role" in extra) else ""
    items = {i["id"]: i for i in item_rows(db)}
    new, made, asks, skipped = [], 0, 0, []
    for x in list(lines or [])[:300]:
        if not isinstance(x, dict):
            continue
        try:
            no = int(x.get("no"))
        except (TypeError, ValueError):
            continue
        if no < 1 or no > 500:
            continue
        sel = str(x.get("item") if x.get("item") is not None else "").strip()
        if not sel:
            continue                                                 # untouched: counts nothing, never blocks the Save
        name = _clean(x.get("name"), 120)
        brand = _clean(x.get("brand"), 60)
        unit = _clean(x.get("unit"), 30)
        place = str(x.get("place") or "proc").strip()
        if place not in PLACE_WORD:
            raise ValueError("Procedure room line %d: choose where it goes." % no)
        q = _num(x.get("qty"))
        if q is None or q <= 0:
            if x.get("sug") is True:
                skipped.append(no)
                continue                                             # a suggestion nobody touched, no quantity read: counts nothing
            raise ValueError("Procedure room line %d (%s): type the quantity — or leave the line without a product." % (no, name or "no name"))
        iid, ask = None, 0
        if sel == "free":
            if place == "proc":
                raise ValueError("Procedure room line %d (%s): a Procedure room line needs a product from the list — or “Not on the list”." % (no, name or "no name"))
            if not name:
                raise ValueError("Procedure room line %d: type what it is." % no)
        elif sel == "ask":
            if not name:
                raise ValueError("Procedure room line %d: type what it is, for Dr Manoj's list." % no)
            ask = 1
        elif sel == "new":
            if not owner:
                raise ValueError("Procedure room line %d: only Dr Manoj adds to the list — choose “Not on the list”." % no)
            if not name:
                raise ValueError("Procedure room line %d: type the product's name to add it to the list." % no)
            iid, mk = add_item(db, name, unit or "piece", "match", "active", brand, "", None, who)
            made += 1 if mk else 0
            items = {i["id"]: i for i in item_rows(db)}
        else:
            iid = int(sel) if sel.isdigit() else 0
            if iid not in items:
                raise ValueError("Procedure room line %d: that product is not on the list." % no)
            if items[iid]["state"] == "retired" and not any(l["item_id"] == iid and l["line_no"] == no for l in saved_lines(db, b)):
                raise ValueError("Procedure room line %d: %s is retired — Dr Manoj brings it back on his Procedure room page first." % (no, items[iid]["name"]))
            unit = unit or items[iid]["unit"]
        asks += ask
        new.append((no, name, brand, q, unit, place, iid, ask))
    old = saved_lines(db, b)
    oldk = sorted(_key_of((l["line_no"], l["name"], l["brand"], l["qty"], l["unit"], l["place"], l["item_id"], l["ask"])) for l in old)
    newk = sorted(_key_of(t) for t in new)
    sk = (" Line%s %s left out — no quantity read; type it to count %s." % ("" if len(skipped) == 1 else "s", ", ".join(map(str, skipped)),
                                                                         "it" if len(skipped) == 1 else "them")) if skipped else ""
    if oldk == newk:
        if rmsg:
            return ["Procedure room: " + rmsg + (" Its lines unchanged." if (new or skipped) else "") + sk]
        return ["Procedure room: unchanged." + sk] if (new or skipped) else []
    ok, why = paper_counts(db, b)
    first = db.execute("SELECT MIN(ts), MIN(day) FROM proc_line WHERE bill_id=? AND bill_created_at=?", (b["id"], b["created_at"] or "")).fetchone()
    ts = first[0] if (first and first[0] is not None) else time.time()
    day = first[1] if (first and first[1]) else _today().isoformat()
    now = _now()
    reading = read_lines(db, b, _reading_of(db, b))
    keep = {}                                                        # his rate follows a line by its number and its product -- the newest row
    for l in db.execute("SELECT * FROM proc_line WHERE bill_id=? AND bill_created_at=? ORDER BY id",      # of each, so a rate he cleared stays clear
                        (b["id"], b["created_at"] or "")):
        keep[(l["line_no"], l["item_id"] or 0, norm(l["name"]))] = (l["rate"], l["rate_by"])
    if old:
        db.execute("UPDATE proc_line SET voided_at=?, voided_by=? WHERE bill_id=? AND bill_created_at=? AND voided_at=''",
                   (now, who, b["id"], b["created_at"] or ""))
    for t in sorted(new, key=lambda t: t[0]):
        no, name, brand, q, unit, place, iid, ask = t
        rr = None
        if 0 < no <= len(reading) and norm(reading[no - 1]["name"]) == norm(name):
            rr = reading[no - 1]["rate"]
        rate, rby = keep.get((no, iid or 0, norm(name)), (None, ""))
        db.execute("INSERT INTO proc_line(bill_id, bill_created_at, slip_id, line_no, name, brand, qty, unit, item_id, ask, place, rate_read, rate, rate_by, day, ts, by_whom, at) "
                   "VALUES(?,?,NULL,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                   (b["id"], b["created_at"] or "", no, name, brand, q, unit, iid, ask, place, rr, rate, rby or "", day, ts, who, now))
    elsewhere = [PLACE_WORD[t[5]] for t in new if t[5] != "proc"]
    _audit(db, "proc_lines", {"bill": b["id"], "lines": len(new), "replaced": len(old), "new_items": made, "asks": asks,
                              "places": sorted(set(t[5] for t in new))})
    n_here = len([t for t in new if t[5] == "proc"])
    msg = "Procedure room: %d line%s saved" % (len(new), "" if len(new) == 1 else "s")
    if elsewhere:
        msg += " (%d in the Procedure room; elsewhere: %s)" % (n_here, ", ".join(sorted(set(elsewhere))))
    msg += "." if ok else " — they add nothing yet: %s." % why
    if made:
        msg += " %d new on the list." % made
    if asks:
        msg += " %d not on the list — waiting for Dr Manoj." % asks
    if any(t[5] == "sanj" for t in new):
        msg += " Orthotics go to Sanjeevni — flagged for Dr Manoj."
    if old:
        msg += " Its earlier lines are replaced, never counted twice."
    if rmsg:
        msg += " " + rmsg
    return [msg + sk]


def _reading_of(db, b):
    """Claude's reading of the paper, as the desk reads it (sorting_desk's own helper), when there is one."""
    try:
        sd = sys.modules.get("sorting_desk")
        if sd is not None and hasattr(sd, "reading"):
            return sd.reading(db, b["id"])
    except Exception:                                                # noqa: BLE001
        pass
    return None


def void_lines(db, b, who=None, why=""):
    """The paper's live lines voided (kept) -- a re-save that takes it out of Procedure room. No commit."""
    who = _who() if who is None else who
    n = db.execute("UPDATE proc_line SET voided_at=?, voided_by=? WHERE bill_id=? AND bill_created_at=? AND voided_at=''",
                   (_now(), who, b["id"], b["created_at"] or "")).rowcount
    m = 0
    try:                                                             # S635: its role (order / slip against an order) goes with it
        m = db.execute("UPDATE proc_paper SET voided_at=?, voided_by=? WHERE bill_id=? AND bill_created_at=? AND voided_at=''",
                       (_now(), who, b["id"], b["created_at"] or "")).rowcount
    except sqlite3.Error:
        pass
    if n or m:
        _audit(db, "proc_lines_voided", {"bill": b["id"], "lines": n, "role": m, "why": why})
    return n + m


def has_lines(db, b):
    return bool(saved_lines(db, b)) or role_of(db, b) is not None


# ---------------------------------------------------------------------------------------------- what counts (read, never stored)
def counted_rows(db):
    """Every line that counts now: a paper's (the paper live in Procedure room -- _paper_sql) and a photo slip's (not voided).
    Each with its day (the paper's date, else the day it was scanned; the slip's day), its source, its paper's stamp."""
    out = []
    try:
        cp = sys.modules.get("clinic_papers")
        mo = cp.MONTH_OF if (cp is not None and hasattr(cp, "MONTH_OF")) else "substr(datetime(b.created_at,'+330 minutes'),1,7)"
        for r in db.execute("SELECT l.*, b.stamp_no AS stamp, b.vendor AS vendor, b.doc_kind AS dk, " + mo + " AS mo, "
                            "CASE WHEN b.bill_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' THEN b.bill_date ELSE substr(datetime(b.created_at,'+330 minutes'),1,10) END AS pday "
                            "FROM proc_line l JOIN bills b ON b.id=l.bill_id AND COALESCE(b.created_at,'')=l.bill_created_at "
                            "WHERE l.voided_at='' AND l.slip_id IS NULL AND " + _paper_sql(db, "b") + " AND " + _not_order_sql("b") + " ORDER BY l.ts, l.id"):
            d = dict(r)
            d["when"] = _iso_day(d["pday"]) or d["day"]
            d["mo"] = d["mo"] or (d["when"] or "")[:7]
            d["src"] = "paper"
            out.append(d)
        for r in db.execute("SELECT l.*, s.day AS sday, s.supplier AS vendor, s.note AS snote FROM proc_line l JOIN proc_slip s ON s.id=l.slip_id "
                            "WHERE l.voided_at='' AND s.voided_at='' ORDER BY s.day, l.slip_id, l.line_no, l.id"):
            d = dict(r)
            d["when"] = d["sday"]
            d["mo"] = (d["sday"] or "")[:7]
            d["src"] = "photo"
            d["stamp"] = ""
            out.append(d)
    except sqlite3.Error as ex:
        print("procroom counted_rows: %s" % ex, file=sys.stderr)
    for d in out:
        d["eff"] = d["rate"] if d["rate"] is not None else d["rate_read"]
        d["amt"] = (d["qty"] * d["eff"]) if (d["qty"] is not None and d["eff"] is not None) else None
    out.sort(key=lambda d: (d["when"] or "", d["ts"] or 0, d["id"]))
    return out


def _slip_key(d):
    return ("p%d" % d["bill_id"]) if d["src"] == "paper" else ("s%d" % d["slip_id"])


def owner_view(db, ym=None, fy=None):
    """The owner's page for a month (ym) or a financial year (fy)."""
    today = _today()
    if fy is None and ym is None:
        ym = today.strftime("%Y-%m")
    if ym is not None:
        fy0 = fy_of(datetime.date(int(ym[:4]), int(ym[5:7]), 1))
        inp = lambda d: d == ym                                       # noqa: E731
        label = AR._month_label(ym) if AR is not None else ym
    else:
        fy0 = fy
        months = set(fy_months(fy))
        inp = lambda d: d in months                                   # noqa: E731
        label = "Financial year %d-%02d" % (fy, (fy + 1) % 100)
    items = item_rows(db)
    byid = {i["id"]: i for i in items}
    allrows = counted_rows(db)
    rows = [d for d in allrows if inp(d["mo"])]
    here = [d for d in rows if d["place"] == "proc"]
    prod = []
    for it in items:
        mine = [d for d in here if d["item_id"] == it["id"]]
        hist = [d for d in allrows if d["item_id"] == it["id"] and d["place"] == "proc" and d["eff"] is not None and (d["when"] or "") <= (max([x["when"] for x in rows] or [today.isoformat()]))]
        last = hist[-1] if hist else None
        brands = {}
        for d in hist:
            k = norm(d["brand"]) or "—"
            brands[k] = dict(d, bshow=(brands.get(k) or {}).get("bshow") or d["brand"] or "—")
        if not mine and it["state"] != "active":
            continue
        prod.append({"id": it["id"], "name": it["name"], "unit": it["unit"], "state": it["state"], "how": it["how"],
                     "qty": sum(d["qty"] or 0 for d in mine), "spent": sum(d["amt"] or 0 for d in mine if d["amt"] is not None),
                     "norate": len([d for d in mine if d["eff"] is None]), "n": len(mine),
                     "last": ({"rate": last["eff"], "brand": last["brand"], "when": last["when"]} if last else None),
                     "brands": [{"brand": v["bshow"], "rate": v["eff"], "when": v["when"]} for k, v in sorted(brands.items())]})
    asks = [d for d in here if d["ask"] and not d["item_id"]]
    elsewhere = [d for d in rows if d["place"] != "proc"]
    # by month, the whole financial year of the period
    bym = []
    upto = today.strftime("%Y-%m") if fy_of(today) == fy0 else None
    for m in fy_months(fy0, upto):
        mm = [d for d in allrows if d["mo"] == m]
        slips = {_slip_key(d): d["src"] for d in mm}
        bym.append({"ym": m, "label": (AR._month_label(m) if AR is not None else m), "slips": len(slips),
                    "scanned": len([k for k, v in slips.items() if v == "paper"]), "photo": len([k for k, v in slips.items() if v == "photo"]),
                    "here": sum(d["amt"] or 0 for d in mm if d["place"] == "proc" and d["amt"] is not None),
                    "all": sum(d["amt"] or 0 for d in mm if d["amt"] is not None),
                    "norate": len([d for d in mm if d["eff"] is None])})
    # worth a look
    look = []
    seen = set()
    for d in sorted([x for x in rows if x["place"] == "proc" and x["item_id"] and x["eff"] is not None], key=lambda x: (x["when"] or "", x["id"]), reverse=True):
        k = (d["item_id"], norm(d["brand"]))
        if k in seen:
            continue
        seen.add(k)
        prev = [x for x in allrows if x["item_id"] == d["item_id"] and norm(x["brand"]) == k[1] and x["eff"] is not None and x["place"] == "proc"
                and ((x["when"] or ""), x["id"]) < ((d["when"] or ""), d["id"])]
        if prev and round(prev[-1]["eff"], 2) != round(d["eff"], 2):
            look.append("%s%s on %s — %s, was %s (%s)." % ((byid.get(d["item_id"]) or {}).get("name", d["name"]), (" (%s)" % d["brand"]) if d["brand"] else "",
                                                         _dmy(d["when"]), rs(d["eff"]), rs(prev[-1]["eff"]), _dmy(prev[-1]["when"])))
    sj = [d for d in rows if d["place"] == "sanj"]
    if sj:
        look.append("Orthotics on clinic slips — %d line%s moved to Sanjeevni (%s)." % (len(sj), "" if len(sj) == 1 else "s", ", ".join(sorted({_dmy(d["when"])[:5] for d in sj}))))
    nr = [d for d in rows if d["eff"] is None]
    if nr:
        look.append("%d line%s without a rate yet — add %s under Slips below." % (len(nr), "" if len(nr) == 1 else "s", "it" if len(nr) == 1 else "them"))
    if asks:
        look.append("%d line%s not on your list yet — under “Waiting for your list”." % (len(asks), "" if len(asks) == 1 else "s"))
    # S635: his orders of the period (and any still awaiting), and the slips with no order (scanned from the install on)
    aw = _await(db)
    ords = []
    for o in order_rows(db):
        st = order_state(db, o, today, aw, byid)
        if inp((o["pday"] or "")[:7]) or st["state"] == "awaiting":
            ords.append(st)
    floor = _setting(db, ORDERS_FROM_KEY, None)
    noord, seenb = [], set()
    live_o = {o["id"] for o in order_rows(db)}
    for d in rows:
        if not floor or d["src"] != "paper" or d["bill_id"] in seenb:
            continue
        seenb.add(d["bill_id"])
        b = db.execute("SELECT * FROM bills WHERE id=?", (d["bill_id"],)).fetchone()
        if b is None or (b["created_at"] or "") < floor or not _yuv_or_unread(b["vendor"]):
            continue
        r = role_of(db, b)
        if r and r["role"] == "slip" and r["order_bill_id"] in live_o:
            continue
        noord.append({"id": b["id"], "stamp": _stamp(b), "day": d["when"]})
    twice = []
    try:
        dps = delivery_papers(db)
        tk = taken_scans(db)
        for ph in db.execute("SELECT p.slip_day FROM proc_photo p JOIN proc_slip s ON s.id=p.slip_id WHERE p.voided_at='' AND s.voided_at='' AND p.bill_id IS NULL"):
            sd_ = ph["slip_day"] or ""
            if inp(sd_[:7]) and any(c["pday"] == sd_ and c["id"] not in tk and saved_lines(db, c) for c in dps):
                twice.append(sd_)
    except sqlite3.Error:
        pass
    if twice:
        look.append("%d photo slip%s from the month end ha%s a scan of the same day (%s) — open the month end and choose the scan, so it is counted once."
                    % (len(twice), "" if len(twice) == 1 else "s", "s" if len(twice) == 1 else "ve", ", ".join(_dmy(x)[:5] for x in sorted(twice))))
    # S637: what was used in the period, the stock, the month-end match, the morning screen
    nd = not_done_refs(db)
    uses = use_rows(db, nd)
    puse = [u for u in uses if inp((u["day"] or "")[:7])]
    used = {}
    for it in items:
        mine = [u for u in puse if u["item_id"] == it["id"]]
        if mine:
            vs = [_in_unit(db, it, u["qty"], u["unit"]) for u in mine]
            used[it["id"]] = ("%s %s" % (_plain(sum(vs)), it["unit"])) if all(v is not None for v in vs) else \
                ("%s pairs" % _plain(sum(u["qty"] or 0 for u in mine)))
    stock = stock_view(db, items, allrows, uses)
    done = {"cast": 0, "ili": 0, "other": 0}
    fyset = set(fy_months(fy0))
    fydone = 0
    try:
        for r in db.execute("SELECT grp, day, slip_ref FROM proc_use_slip WHERE voided_at=''"):
            if r["slip_ref"] in nd:
                continue
            gs = (r["grp"] or "").split(",")                         # one per procedure on the slip
            if inp((r["day"] or "")[:7]):
                for g1 in gs:
                    done[g1 if g1 in ("cast", "ili") else "other"] += 1
            if (r["day"] or "")[:7] in fyset:
                fydone += len(gs)
    except sqlite3.Error:
        pass
    nproc = done["cast"] + done["ili"] + done["other"]
    match = []
    for it in items:
        if it["how"] != "match" or it["state"] == "retired":
            continue
        b = sum(d["qty"] or 0 for d in here if d["item_id"] == it["id"])
        bfy = sum(d["qty"] or 0 for d in allrows if d["item_id"] == it["id"] and d["place"] == "proc" and d["mo"] in fyset)
        if not b and not bfy:
            continue
        match.append({"name": it["name"], "unit": it["unit"], "bought": b, "per10": (b * 10.0 / nproc) if nproc else None,
                      "fy10": (bfy * 10.0 / fydone) if fydone else None})
    if nd:
        look.append("%d saved procedure slip%s Docterz later did not have (nahi hua) — left out of what was used." % (len(nd), "" if len(nd) == 1 else "s"))
    low = [s for s in stock if s["order"]]
    if low:
        look.append("Order now — %s under your reorder level: %s." % (len(low), ", ".join(s["name"] for s in low)))
    mon = morning_on(db)
    behind = 0
    if mon:
        try:
            od = open_days(db)                                       # S648: the door's and Baaki din's own computation
        except Exception:                                            # noqa: BLE001  (K1: his page never fails on this line)
            od = None
        behind = sum(x["n"] for x in (od or []))
        if behind:
            look.append("%d procedure slip%s since %s not filled on Shavez's morning screen yet (%d day%s)." % (
                behind, "" if behind == 1 else "s", _dmy(morning_from(db)), len(od), "" if len(od) == 1 else "s"))
    awn = [o for o in ords if o["state"] == "awaiting"]
    if awn:
        look.append("%d order%s with no slip after %d days — under Orders and deliveries." % (len(awn), "" if len(awn) == 1 else "s", aw))
    if noord:
        look.append("%d slip%s with no order of yours — under Orders and deliveries." % (len(noord), "" if len(noord) == 1 else "s"))
    # the slips of the period
    slips = {}
    for d in rows:
        k = _slip_key(d)
        s = slips.setdefault(k, {"key": k, "src": d["src"], "when": d["when"], "vendor": d["vendor"] or "", "stamp": d["stamp"] or "",
                                 "bid": d["bill_id"], "sid": d["slip_id"], "note": d.get("snote") or "", "lines": [], "total": 0.0, "norate": 0})
        s["lines"].append({"id": d["id"], "name": (byid.get(d["item_id"]) or {}).get("name") or d["name"], "read": d["name"], "brand": d["brand"],
                           "qty": d["qty"], "unit": d["unit"], "place": PLACE_WORD.get(d["place"], d["place"]), "pk": d["place"],
                           "rate": d["rate"], "rate_read": d["rate_read"], "eff": d["eff"], "amt": d["amt"], "ask": bool(d["ask"] and not d["item_id"])})
        s["total"] += d["amt"] or 0
        s["norate"] += 1 if d["eff"] is None else 0
    slist = sorted(slips.values(), key=lambda s: (s["when"] or "", s["key"]))
    return {"label": label, "ym": ym, "fy": fy0, "is_fy": ym is None, "prod": prod, "asks": asks, "elsewhere": elsewhere, "bym": bym,
            "look": look, "slips": slist, "here_total": sum(d["amt"] or 0 for d in here if d["amt"] is not None),
            "all_total": sum(d["amt"] or 0 for d in rows if d["amt"] is not None), "n_slips": len(slist),
            "photo_only": len([s for s in slist if s["src"] == "photo"]),
            "rare": [i for i in items if i["state"] in ("rare", "retired")], "products": items,
            "orders": ords, "noorder": noord, "await": aw, "floor": floor,
            "used": used, "stock": stock, "match": match, "done": done, "nproc": nproc, "morning_on": mon, "behind": behind, "allrows": allrows}


# ---------------------------------------------------------------------------------------------- his writes
def _by_stamp(db, no):
    no = _clean(no, 20).upper()
    if not no:
        return None
    m = re.fullmatch(r"(?:B\s*-?\s*)?(\d{1,6})", no)
    if m:
        no = "B-%04d" % int(m.group(1))
    return db.execute("SELECT * FROM bills WHERE upper(stamp_no)=? AND dup_of IS NULL", (no,)).fetchone()


def add_slip(db, day, supplier, note, lines, paper_no="", who=None, out=None):
    """A slip from his photo -- or, with paper_no, its lines (with his rates) onto that scanned paper in Procedure room (replacing
    its desk lines, the old ones voided and kept). Lines: dicts {item, name, brand, qty, unit, place, rate}. No commit.
    S635: out (a dict) receives the new slip's id ('sid') or the paper's ('bid')."""
    who = _who() if who is None else who
    d = _iso_day(day)
    if not d:
        raise ValueError("Type the slip's date (dd-mm-yyyy).")
    items = {i["id"]: i for i in item_rows(db)}
    got = []
    for k, x in enumerate(lines, 1):
        sel = str(x.get("item") or "").strip()
        name = _clean(x.get("name"), 120)
        q = _num(x.get("qty"))
        if not sel and not name and q is None:
            continue
        place = str(x.get("place") or "proc").strip()
        if place not in PLACE_WORD:
            raise ValueError("Line %d: choose where it goes." % k)
        if q is None or q <= 0:
            raise ValueError("Line %d: type the quantity." % k)
        rate = _num(x.get("rate"))
        if rate is not None and rate < 0:
            raise ValueError("Line %d: the rate cannot be below zero." % k)
        iid, ask = None, 0
        if sel.isdigit() and int(sel) in items:
            iid = int(sel)
            name = name or items[iid]["name"]
        elif sel == "ask":                                           # S635: "not on your list yet" -- kept as it was on the desk
            if not name:
                raise ValueError("Line %d: type what it is (it is not on your list yet)." % k)
            ask = 1
        elif place == "proc":
            raise ValueError("Line %d: a Procedure room line needs a product from your list (add it to the list first)." % k)
        elif not name:
            raise ValueError("Line %d: type what it is." % k)
        unit = _clean(x.get("unit"), 30) or (items[iid]["unit"] if iid else "")
        got.append((name, _clean(x.get("brand"), 60), q, unit, iid, place, rate, ask))
    if not got:
        raise ValueError("Type at least one line.")
    now = _now()
    ts = time.time()
    if paper_no:
        b = _by_stamp(db, paper_no)
        if b is None:
            raise ValueError("There is no paper numbered %s." % _clean(paper_no, 20))
        ok, why = paper_counts(db, b)
        if not ok:
            raise ValueError("%s is not counted in Procedure room now (%s) — sort it on the desk first." % (b["stamp_no"] or "#%d" % b["id"], why))
        n = db.execute("UPDATE proc_line SET voided_at=?, voided_by=? WHERE bill_id=? AND bill_created_at=? AND voided_at=''",
                       (now, who, b["id"], b["created_at"] or "")).rowcount
        for no, (name, brand, q, unit, iid, place, rate, ask) in enumerate(got, 1):
            db.execute("INSERT INTO proc_line(bill_id, bill_created_at, slip_id, line_no, name, brand, qty, unit, item_id, ask, place, rate_read, rate, rate_by, day, ts, by_whom, at) "
                       "VALUES(?,?,NULL,?,?,?,?,?,?,?,?,NULL,?,?,?,?,?,?)",
                       (b["id"], b["created_at"] or "", no, name, brand, q, unit, iid, ask, place, rate, (who if rate is not None else ""), d, ts, who, now))
        _audit(db, "proc_paper_lines_by_owner", {"bill": b["id"], "lines": len(got), "replaced": n})
        if out is not None:
            out["bid"] = b["id"]
        return "%s: %d line%s saved from the photo%s." % (b["stamp_no"] or "#%d" % b["id"], len(got), "" if len(got) == 1 else "s",
                                                         " (its earlier lines replaced, kept)" if n else "")
    sid = db.execute("INSERT INTO proc_slip(day, supplier, note, by_whom, at) VALUES(?,?,?,?,?)",
                     (d, _clean(supplier, 80) or SUPPLIER, _clean(note, 200), who, now)).lastrowid
    for no, (name, brand, q, unit, iid, place, rate, ask) in enumerate(got, 1):
        db.execute("INSERT INTO proc_line(bill_id, bill_created_at, slip_id, line_no, name, brand, qty, unit, item_id, ask, place, rate_read, rate, rate_by, day, ts, by_whom, at) "
                   "VALUES(NULL,'',?,?,?,?,?,?,?,?,?,NULL,?,?,?,?,?,?)",
                   (sid, no, name, brand, q, unit, iid, ask, place, rate, (who if rate is not None else ""), d, ts, who, now))
    _audit(db, "proc_slip_added", {"slip": sid, "day": d, "lines": len(got)})
    if out is not None:
        out["sid"] = sid
    return "Slip of %s saved — %d line%s." % (_dmy(d), len(got), "" if len(got) == 1 else "s")


def set_rates(db, rates, who=None):
    """{line id: rate or None} -- his rates; a blank clears. Only a live line. No commit. Returns the number changed."""
    who = _who() if who is None else who
    n = 0
    for lid, v in rates.items():
        r = db.execute("SELECT id, rate FROM proc_line WHERE id=? AND voided_at=''", (lid,)).fetchone()
        if r is None:
            continue
        if (r["rate"] is None and v is None) or (r["rate"] is not None and v is not None and round(r["rate"], 4) == round(v, 4)):
            continue
        db.execute("UPDATE proc_line SET rate=?, rate_by=? WHERE id=?", (v, who if v is not None else "", lid))
        _audit(db, "proc_rate", {"line": lid, "from": r["rate"], "to": v})
        n += 1
    return n


def void_slip(db, sid, who=None):
    who = _who() if who is None else who
    n = db.execute("UPDATE proc_slip SET voided_at=?, voided_by=? WHERE id=? AND voided_at=''", (_now(), who, sid)).rowcount
    if n:
        _audit(db, "proc_slip_voided", {"slip": sid})
    return n


# ---------------------------------------------------------------------------------------------- S635: the month end (his only)
NO_THREAD = False                     # the walk reads inline (the reader is off there: nothing is sent anywhere)


def _upload_dir():
    d = os.path.join(AR.UPLOAD_DIR, PHOTO_DIR)
    os.makedirs(d, exist_ok=True)
    return d


def photo_rows(db, ym=None, live=True):
    q = "SELECT * FROM proc_photo WHERE 1=1" + (" AND ym=?" if ym else "") + (" AND voided_at=''" if live else "") + " ORDER BY id"
    try:
        return [dict(r) for r in db.execute(q, (ym,) if ym else ())]
    except sqlite3.Error:
        return []


def _photo(db, pid):
    try:
        r = db.execute("SELECT * FROM proc_photo WHERE id=?", (pid,)).fetchone()
    except sqlite3.Error:
        return None
    return dict(r) if r else None


def add_photos(db, ym, files, who=None):
    """His photos for the month: each kept in the uploads folder (never deleted), one row each; the same bytes are never added twice.
    No commit. Returns (the new ids, the words for the ones not added)."""
    who = _who() if who is None else who
    ids, words = [], []
    have = {r["md5"]: r for r in photo_rows(db, None, True)}
    for f in files:
        name = _clean(os.path.basename(getattr(f, "filename", "") or ""), 120)
        ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        if not name:
            continue
        if ext not in PHOTO_EXT:
            words.append("%s is not a photo or a PDF (JPG, PNG, WEBP, PDF) — not added." % name)
            continue
        raw = f.read(PHOTO_MAX + 1)
        if not raw:
            words.append("%s is empty — not added." % name)
            continue
        if len(raw) > PHOTO_MAX:
            words.append("%s is over 15 MB — not added." % name)
            continue
        h = hashlib.md5(raw).hexdigest()
        if h in have:
            words.append("%s was added before (%s) — not added again." % (name, _mlabel(have[h]["ym"])))
            continue
        stored = "proc_%s_%s.%s" % (ym, h[:12], ext)
        with open(os.path.join(_upload_dir(), stored), "wb") as fh:
            fh.write(raw)
        cur = db.execute("INSERT INTO proc_photo(ym, stored, orig_name, md5, bytes, by_whom, at, read_state) VALUES(?,?,?,?,?,?,?,'waiting')",
                         (ym, stored, name, h, len(raw), who, _now()))
        ids.append(cur.lastrowid)
        have[h] = {"ym": ym}
    if ids:
        _audit(db, "proc_photos_added", {"ym": ym, "ids": ids})
    return ids, words


def _reader():
    m = sys.modules.get("claude_reader")
    if m is None:
        try:
            import claude_reader as m                                # noqa: PLC0415 -- the scan app's own reader, unchanged
        except Exception:                                            # noqa: BLE001
            return None
    return m


# S794 fold: the first read_photos() was here (42 lines); the one bound below REPLACED it and nothing held it -- removed.


def start_reading(ids):
    if not ids:
        return
    if NO_THREAD:
        read_photos(AR.DB_PATH, _upload_dir(), ids)
    else:
        threading.Thread(target=read_photos, args=(AR.DB_PATH, _upload_dir(), list(ids)), daemon=True).start()


def _mlabel(ym):
    try:
        return AR._month_label(ym)
    except Exception:                                                # noqa: BLE001
        return ym


def _reading(p):
    try:
        d = json.loads(p["read_json"] or "null")
    except (TypeError, ValueError):
        d = None
    return d if isinstance(d, dict) else None


def photo_lines(rd, usable):
    """A photo's lines as read: name, qty, rate, unit, and the product pre-matched from his list (a suggestion)."""
    out = []
    for i in ((rd or {}).get("items") or []):
        name = _clean(i.get("name"), 120)
        if not name:
            continue
        it, br = prematch(name, usable)
        out.append({"name": name, "qty": _num(i.get("qty")), "rate": _num(i.get("rate")), "unit": _clean(i.get("unit"), 30),
                    "item_id": it["id"] if it else None, "brand": br, "place": "sanj" if (is_orthotic(name) and it is None) else "proc"})
    return out


def photo_lines_for(rd, items, slines):
    """S656: a photo's lines pre-matched for a comparison with ONE scan, by the desk's own rule: the products in use or rarely used,
    and a retired one only where that scan already holds it -- so fits(), the quantities, the rates and the match agree."""
    held = {l["item_id"] for l in (slines or []) if l.get("item_id")}
    return photo_lines(rd, [i for i in items if i["state"] in ("active", "rare") or i["id"] in held])


def delivery_papers(db):
    """The live slips in Procedure room that count (not his orders), Yuvika's or with no supplier read, each with its day."""
    try:
        rows = db.execute("SELECT b.* FROM bills b WHERE " + _paper_sql(db, "b") + " AND " + _not_order_sql("b")).fetchall()
    except sqlite3.Error:
        return []
    out = [dict(r) for r in rows if _yuv_or_unread(r["vendor"])]
    for x in out:
        x["pday"] = _pday(x)
    return out


# S794 fold: this was taken_scans(), bound once under the name the step after it calls
def _s1137_taken_scans_before(db):
    """{scan id: photo id} -- the scans a live photo has been checked onto."""
    try:
        return {r[0]: r[1] for r in db.execute("SELECT bill_id, id FROM proc_photo WHERE voided_at='' AND checked_at<>'' AND bill_id IS NOT NULL")}
    except sqlite3.Error:
        return {}


def match_paper(db, p, rd, cands, byid, taken=None):
    """The scan a photo shows: the one he chose; else the slip of the photo's day (by its number, else the most products in common).
    K1 B2/B3: a scan another photo was already checked onto is offered only when this photo FITS inside it -- every product on the
    photo is on the scan, none in a greater quantity (the same slip again, or the second half of a long one); a different slip of
    the same day is never folded into it."""
    if p["bill_id"]:
        return next((c for c in cands if c["id"] == p["bill_id"]), None)
    day = p["slip_day"] or (rd or {}).get("bill_date") or ""
    same = [c for c in cands if day and c["pday"] == day]
    taken = taken_scans(db) if taken is None else taken
    if any(taken.get(c["id"]) not in (None, p.get("id")) for c in same):
        same = [c for c in same if taken.get(c["id"]) in (None, p.get("id"))
                or fits(photo_lines_for(rd, list(byid.values()), saved_lines(db, c)), saved_lines(db, c))]
    if len(same) <= 1:
        return same[0] if same else None
    bn = norm((rd or {}).get("bill_no"))
    for c in same:
        if bn and norm(c.get("bill_no")) == bn:
            return c
    return max(same, key=lambda c: (len({_qkey(l) for l in photo_lines_for(rd, list(byid.values()), saved_lines(db, c))}
                                        & {_qkey(l) for l in saved_lines(db, c)}), -c["id"]))


def fits(plines, slines):
    """Every product on the photo is on the scan, and none in a greater quantity (K1 B3)."""
    a, b = {}, {}
    for l in plines:
        a[_qkey(l)] = a.get(_qkey(l), 0) + (l["qty"] or 0)
    for l in slines:
        b[_qkey(l)] = b.get(_qkey(l), 0) + (l["qty"] or 0)
    return bool(a) and all(k in b and round(a[k], 3) <= round(b[k], 3) for k in a)


def qty_diffs(plines, slines, byid):
    """The photo's quantities against the scan's lines, product by product (all places): the words for each that differs."""
    a, b, names = {}, {}, {}
    for l in plines:
        k = _qkey(l)
        a[k] = a.get(k, 0) + (l["qty"] or 0)
        names.setdefault(k, _lname(byid, l))
    for l in slines:
        k = _qkey(l)
        b[k] = b.get(k, 0) + (l["qty"] or 0)
        names.setdefault(k, _lname(byid, l))
    out = []
    for k in list(a) + [k for k in b if k not in a]:
        if k not in b:
            out.append("%s: photo %s, not on the scan" % (names[k], _plain(a[k])))
        elif k not in a:
            out.append("%s: scan %s, not on the photo" % (names[k], _plain(b[k])))
        elif round(a[k], 3) != round(b[k], 3):
            out.append("%s: photo %s, scan %s" % (names[k], _plain(a[k]), _plain(b[k])))
    return out


def rate_words(allrows, lines, day, skip_key, byid):
    """Each line's rate against the last rate of that product (and brand, when written) before its day, from other slips: the words
    for each that went up or down."""
    out = []
    for l in lines:
        if not l.get("item_id") or l.get("rate") is None or l.get("place", "proc") != "proc":
            continue
        prev = [x for x in allrows if x["item_id"] == l["item_id"] and x["eff"] is not None and x["place"] == "proc" and _slip_key(x) != skip_key
                and (x["when"] or "") <= (day or "9999") and (not l.get("brand") or norm(x["brand"]) == norm(l["brand"]))]
        if not prev:
            continue
        last = prev[-1]["eff"]
        if round(last, 2) != round(l["rate"], 2):
            out.append("%s %s: %s (was %s)" % (_lname(byid, l), "up" if l["rate"] > last else "down", rs(l["rate"]), rs(last)))
    return out


# S794 fold: this was month_view(), bound once under the name the step after it calls
def _s1137_month_view_before(db, ym):
    """The month end for one month: a row per photo (its day, its scan, that scan's order, quantities, rates, amount), the month's
    total to pay, and the scanned slips of the month no photo shows."""
    items = item_rows(db)
    byid = {i["id"]: i for i in items}
    usable = [i for i in items if i["state"] in ("active", "rare")]
    allrows = counted_rows(db)
    cands = delivery_papers(db)
    live_o = {o["id"]: o for o in order_rows(db)}
    floor = _setting(db, ORDERS_FROM_KEY, None)
    try:
        now = datetime.datetime.fromisoformat(str(_now())[:19])      # the same clock the reading times are written with (IST)
    except ValueError:
        now = datetime.datetime.now()
    rows, used, total, reading = [], set(), 0.0, False
    taken = taken_scans(db)
    mine = photo_rows(db, ym)
    progress = any(not _stale(x["read_at"], now) for x in mine if x["read_at"] and x["read_state"] in ("read", "failed", "reading"))
    for p in mine:
        rd = _reading(p)
        c = match_paper(db, p, rd, cands, byid, taken)
        later = None
        if p["slip_id"] and not p["bill_id"]:                        # made a photo slip when not scanned; a scan of that day since?
            later = match_paper(db, dict(p, bill_id=None), rd, cands, byid, taken)
            c = None
        day = p["slip_day"] or (rd or {}).get("bill_date") or (c["pday"] if c else "")
        pl = photo_lines(rd, usable)
        plc = photo_lines_for(rd, items, saved_lines(db, c)) if c else pl     # S656: compared with its scan by the one rule
        r = role_of(db, c) if c else None
        o = live_o.get(r["order_bill_id"]) if (r and r["role"] == "slip") else None
        key = ("p%d" % c["id"]) if c else (("s%d" % p["slip_id"]) if p["slip_id"] else "")
        now_lines = [d for d in allrows if key and _slip_key(d) == key]
        stale = photo_stale(p, now, progress)
        if p["read_state"] in ("waiting", "reading") and not stale:
            reading = True
        if p["checked_at"]:
            try:
                dd = json.loads(p["diffs"] or "{}")
            except ValueError:
                dd = {}
            qw = dd.get("qty") or []
            amt = sum(d["amt"] or 0 for d in now_lines if d["amt"] is not None)
            rw = rate_words(allrows, [{"item_id": d["item_id"], "rate": d["eff"], "brand": d["brand"], "place": d["place"], "name": d["name"]}
                                      for d in now_lines], day, key, byid)
        else:
            qw = qty_diffs(plc, saved_lines(db, c), byid) if (c and rd) else []
            got = [l["qty"] * l["rate"] for l in pl if l["qty"] is not None and l["rate"] is not None]
            amt = sum(got) if got else (_num((rd or {}).get("total_amount")) if rd else None)
            rw = rate_words(allrows, plc, day, key, byid) if rd else []
        if c:
            used.add(c["id"])
        if later:
            used.add(later["id"])
        rows.append({"id": p["id"], "day": day, "name": p["orig_name"], "state": "stale" if stale else p["read_state"], "error": p["read_error"],
                     "scan": ({"id": c["id"], "stamp": _stamp(c)} if c else None), "later": ({"id": later["id"], "stamp": _stamp(later)} if later else None),
                     "order": ({"id": o["id"], "stamp": _stamp(o)} if o else None),
                     "noorder": bool(c and not o and floor and (c.get("created_at") or "") >= floor),
                     "qty": qw, "rates": rw, "amt": amt, "checked": bool(p["checked_at"]), "slip": p["slip_id"], "nlines": len(pl),
                     "count": True, "same_as": "", "fits": bool(c and rd and fits(plc, saved_lines(db, c)))})
    rows.sort(key=lambda x: (x["day"] or "9999", x["id"]))
    # B1 (K1, S635): a scan is counted ONCE in the month's total. Several photos of one scan: once one of them is checked, the scan's
    # own lines are its amount and the other photos add nothing; while none is checked, the photos' read amounts add up (the parts of
    # one long slip) -- and each later photo says it shows the same scan, so a slip sent twice is seen.
    byscan = {}
    for r in rows:
        if r["scan"]:
            byscan.setdefault(r["scan"]["id"], []).append(r)
    for sid_, rs_ in byscan.items():
        if len(rs_) < 2:
            continue
        chk = [r for r in rs_ if r["checked"]]
        first = chk[0] if chk else rs_[0]
        for r in rs_:
            if r is first:
                continue
            r["same_as"] = dmy_short(first["day"]) or "another photo"
            if chk and (r["checked"] or r["fits"]):                  # K1 B3: never drop a photo that does not fit inside the scan
                r["count"] = False
    total = sum((r["amt"] or 0) for r in rows if r["count"])
    desk_only = sorted([{"id": c["id"], "stamp": _stamp(c), "day": c["pday"]} for c in cands
                        if (c["pday"] or "")[:7] == ym and c["id"] not in used], key=lambda x: (x["day"], x["id"]))
    gone = photo_rows(db, ym, live=False)
    return {"ym": ym, "label": _mlabel(ym), "rows": rows, "total": total, "desk_only": desk_only, "reading": reading,
            "removed": [g_ for g_ in gone if g_["voided_at"]], "n": len(rows)}


def photo_stale(p, now=None, progress=False):
    """A reading that will not finish: 'reading' over 20 minutes (two models, three tries each), or 'waiting' over 10 minutes after it
    was added or asked again -- unless another photo of its month was read in the last 10 minutes (a batch still being worked)."""
    if now is None:
        try:
            now = datetime.datetime.fromisoformat(str(_now())[:19])
        except ValueError:
            now = datetime.datetime.now()
    if p["read_state"] == "reading":
        return _stale(p["read_at"], now, 1200)
    if p["read_state"] == "waiting":
        return (not progress) and _stale(max(str(p["at"] or ""), str(p["read_at"] or "")), now)
    return False


def _stale(at, now, secs=600):
    try:
        return (now - datetime.datetime.fromisoformat(str(at)[:19])).total_seconds() > secs
    except Exception:                                                # noqa: BLE001
        return True


def dmy_short(day):
    return _dmy(day)[:5] if day else ""


def photo_editor(db, p, scan_sel=None):
    """One photo opened: its day, the scans near it to choose from, and its lines -- the chosen scan's own lines with the photo's
    rates beside them (the photo's quantity shown where it differs), or, not scanned, the lines as read."""
    items = item_rows(db)
    byid = {i["id"]: i for i in items}
    usable = [i for i in items if i["state"] in ("active", "rare")]
    rd = _reading(p)
    cands = delivery_papers(db)
    pl = photo_lines(rd, usable)
    auto = match_paper(db, p, rd, cands, byid, taken_scans(db)) if not (p["slip_id"] and not p["bill_id"] and p["checked_at"]) else None
    if scan_sel == "none":
        c = None
    elif scan_sel and str(scan_sel).isdigit():
        c = next((x for x in cands if x["id"] == int(scan_sel)), None)
    else:
        c = auto
    day = p["slip_day"] or (rd or {}).get("bill_date") or (c["pday"] if c else "")
    if day:
        near = [x for x in cands if (_days(x["pday"], day) is not None and abs(_days(x["pday"], day)) <= 7) or (x["pday"] or "")[:7] == p["ym"]]
    else:                                                            # no date read: every scan of the photo's month (K1 C1)
        near = [x for x in cands if (x["pday"] or "")[:7] == p["ym"]]
    if c is not None and all(x["id"] != c["id"] for x in near):
        near.append(c)
    near.sort(key=lambda x: (x["pday"], x["id"]))
    lines = []
    if c is not None and saved_lines(db, c):
        prate = {}
        pqty = {}
        pl = photo_lines_for(rd, items, saved_lines(db, c))          # S656: the one rule (a retired product the scan holds is kept)
        for l in pl:
            prate.setdefault(_qkey(l), l["rate"])
            pqty[_qkey(l)] = pqty.get(_qkey(l), 0) + (l["qty"] or 0)
        for l in saved_lines(db, c):
            k = _qkey(l)
            rate = l["rate"] if l["rate"] is not None else prate.get(k, l["rate_read"])
            hint = ("photo %s" % _plain(pqty[k])) if (k in pqty and round(pqty[k], 3) != round(l["qty"] or 0, 3)) else ("not on the photo" if (pl and k not in pqty) else "")
            lines.append({"lid": l["id"], "item": l["item_id"] or ("ask" if l["ask"] else None), "name": l["name"], "brand": l["brand"],
                          "qty": l["qty"], "place": l["place"], "rate": rate, "hint": hint})
        for l in pl:
            if _qkey(l) not in {_qkey(x) for x in saved_lines(db, c)}:
                lines.append({"lid": None, "item": l["item_id"], "name": l["name"], "brand": l["brand"], "qty": l["qty"], "place": l["place"],
                              "rate": l["rate"], "hint": "on the photo, not on the scan"})
    elif p["slip_id"] and c is None:
        for l in db.execute("SELECT * FROM proc_line WHERE slip_id=? AND voided_at='' ORDER BY line_no", (p["slip_id"],)):
            lines.append({"lid": None, "item": l["item_id"] or ("ask" if l["ask"] else None), "name": l["name"], "brand": l["brand"], "qty": l["qty"], "place": l["place"],
                          "rate": l["rate"], "hint": ""})
    else:
        for l in pl:
            lines.append({"lid": None, "item": l["item_id"], "name": l["name"], "brand": l["brand"], "qty": l["qty"], "place": l["place"],
                          "rate": l["rate"], "hint": ""})
    try:
        now = datetime.datetime.fromisoformat(str(_now())[:19])
    except ValueError:
        now = datetime.datetime.now()
    prog = any(not _stale(x["read_at"], now) for x in photo_rows(db, p["ym"]) if x["read_at"] and x["read_state"] in ("read", "failed", "reading"))
    return {"p": p, "rd": rd, "day": day, "scan": c, "near": near, "lines": lines, "auto": auto, "stale": photo_stale(p, now, prog),
            "products": [i for i in items if i["state"] != "retired" or any(l["item"] == i["id"] for l in lines)]}


def check_photo(db, pid, day, scan_sel, lines, who=None):
    """His Save of one photo. A scan chosen: his rates onto its lines -- or, when he changed a line (product, brand, quantity,
    place, a line added or left out), the lines with his rates replace the scan's (the old ones voided, kept); a photo slip it made
    before is voided (it is scanned now). Not scanned: a photo slip with his lines and rates (the earlier one voided). The quantities
    that differed from the scan are kept with the photo. No commit. Returns the words; refusals raise ValueError."""
    who = _who() if who is None else who
    p = _photo(db, pid)
    if p is None or p["voided_at"]:
        raise ValueError("That photo is not on this month's list.")
    d = _iso_day(day)
    if not d:
        raise ValueError("Type the slip's date (dd-mm-yyyy).")
    items = item_rows(db)
    byid = {i["id"]: i for i in items}
    rd = _reading(p)
    now = _now()
    rows = [x for x in lines if str(x.get("item") or "").strip() or _clean(x.get("name"), 120) or _num(x.get("qty")) is not None]
    if scan_sel and scan_sel != "none":
        b = db.execute("SELECT * FROM bills WHERE id=?", (int(scan_sel) if str(scan_sel).isdigit() else 0,)).fetchone()
        if b is None:
            raise ValueError("That scan is not on the desk.")
        ok, why = paper_counts(db, b)
        if not ok:
            raise ValueError("%s is not counted in Procedure room now (%s) — sort it on the desk first, or choose “not scanned”." % (_stamp(b), why))
        if not (b["stamp_no"] or "").strip():
            raise ValueError("That scan has no stamp number — open it on the desk first.")
        old = saved_lines(db, b)
        qd = qty_diffs(photo_lines_for(rd, items, old), old, byid) if rd else []
        om = {l["id"]: l for l in old}
        same = len(rows) == len(old) and all(str(x.get("lid") or "").isdigit() and int(x["lid"]) in om for x in rows)
        if same:
            for x in rows:
                l = om[int(x["lid"])]
                sel = str(x.get("item") or "").strip()
                was = str(l["item_id"]) if l["item_id"] else ("ask" if l["ask"] else "")
                qn = _num(x.get("qty"))
                if sel != was or norm(x.get("brand")) != norm(l["brand"]) or qn is None or l["qty"] is None \
                        or round(qn, 3) != round(l["qty"], 3) or str(x.get("place") or "proc") != l["place"]:
                    same = False
                    break
        if same and len({int(x["lid"]) for x in rows}) == len(old):
            rates = {}
            for x in rows:
                v = _num(x.get("rate"))
                if v is not None and v < 0:
                    raise ValueError("A rate cannot be below zero.")
                rates[int(x["lid"])] = v
            n = set_rates(db, rates, who)
            msg = "%s: %s." % (_stamp(b), ("rates saved on %d line%s" % (n, "" if n == 1 else "s")) if n else "its rates unchanged")
        else:
            msg = add_slip(db, d, SUPPLIER, "", rows, b["stamp_no"] or "", who)
        if p["slip_id"]:
            void_slip(db, p["slip_id"], who)
            msg += " The photo slip made before it was scanned is voided — counted once, on the scan."
        db.execute("UPDATE proc_photo SET slip_day=?, bill_id=?, bill_created_at=?, slip_id=NULL, checked_at=?, checked_by=?, diffs=? WHERE id=?",
                   (d, b["id"], b["created_at"] or "", now, who, json.dumps({"qty": qd}, ensure_ascii=False), pid))
    else:
        if not rows:
            raise ValueError("Type at least one line.")
        if p["slip_id"]:
            void_slip(db, p["slip_id"], who)
        out = {}
        msg = add_slip(db, d, SUPPLIER, "from the WhatsApp photos of %s" % _mlabel(p["ym"]), rows, "", who, out)
        db.execute("UPDATE proc_photo SET slip_day=?, bill_id=NULL, bill_created_at='', slip_id=?, checked_at=?, checked_by=?, diffs=? WHERE id=?",
                   (d, out.get("sid"), now, who, json.dumps({"qty": []}), pid))
    _audit(db, "proc_photo_checked", {"photo": pid, "day": d, "scan": scan_sel or "", "lines": len(rows)})
    return msg


# S794 fold: this was remove_photo(), bound once under the name the step after it calls
def _s1137_remove_photo_before(db, pid, who=None):
    """A photo taken off the month (kept on the server, struck through); the photo slip it made is voided. No commit."""
    who = _who() if who is None else who
    p = _photo(db, pid)
    if p is None or p["voided_at"]:
        return "That photo was not found or is already removed — nothing changed."
    db.execute("UPDATE proc_photo SET voided_at=?, voided_by=? WHERE id=?", (_now(), who, pid))
    extra = ""
    if p["slip_id"] and void_slip(db, p["slip_id"], who):
        extra = " The photo slip it made is voided."
    _audit(db, "proc_photo_removed", {"photo": pid})
    return "Photo taken off the month (kept on the server)." + extra


def not_done_refs(db):
    """K1 C1: the saved slips Docterz's report (come since) does not have -- 'nahi hua' after all; left out of every count."""
    try:
        saved = [dict(r) for r in db.execute("SELECT slip_ref, day FROM proc_use_slip WHERE voided_at=''")]
    except sqlite3.Error:
        return set()
    if not saved:
        return set()
    out = set()
    try:
        con = _fin()
    except sqlite3.Error:
        con = None
    if con is None:
        return out
    try:
        days = {}
        for s in saved:
            days.setdefault(s["day"], []).append(s["slip_ref"])
        for day, refs in days.items():
            if not _fin_rows(con, "SELECT 1 AS x FROM clinic_day_revenue WHERE business_date=?", (day,)):
                continue
            ids = {r["clinic_id"] for r in _fin_rows(con, "SELECT clinic_id FROM clinic_day_line WHERE business_date=? AND section='proc'", (day,))}
            cids = {"xp:%d" % r["id"]: (r["clinic_id"] or "").strip() for r in _fin_rows(con, "SELECT id, clinic_id FROM slip WHERE day=? AND series='xp'", (day,))}
            for ref in refs:
                cid = cids.get(ref, "")
                if cid and cid not in ids:
                    out.add(ref)
    except sqlite3.Error:
        pass
    finally:
        con.close()
    return out


def use_rows(db, skip=None):
    """Every live line of what was used (the morning screen), with its day -- less the slips Docterz says were not done."""
    skip = not_done_refs(db) if skip is None else skip
    try:
        return [dict(r) for r in db.execute("SELECT u.*, s.grp AS grp, s.slip_ref AS slip_ref FROM proc_use u JOIN proc_use_slip s ON s.id=u.use_slip_id "
                                            "WHERE u.voided_at='' AND s.voided_at='' ORDER BY s.day, u.id") if r["slip_ref"] not in skip]
    except sqlite3.Error:
        return []


# S794 fold: this was _in_unit(), bound once under the name the step after it calls
def _s1362_in_unit_was(db, it, qty, unit):
    """A use in the product's own unit: gloves are used in pairs and bought in boxes (his box size); None when it cannot be said."""
    if qty is None:
        return None
    if unit == "pair" and it["unit"] == "box":
        box = _num(_setting(db, "proc.gloves_box", ""))
        return (qty / box) if box else None
    return qty


def last_counts(db):
    out = {}
    try:
        for r in db.execute("SELECT * FROM proc_count WHERE voided_at='' ORDER BY day, id"):
            out[r["item_id"]] = dict(r)
    except sqlite3.Error:
        pass
    return out


def stock_view(db, items, allrows, uses):
    """Per product in use: the last shelf count, what was bought after it (counted lines, Procedure room), what was used after it
    (the morning screen) -- the stock now, and Order now when it is under his reorder level."""
    counts = last_counts(db)
    out = []
    for it in items:
        if it["state"] == "retired":
            continue
        c = counts.get(it["id"])
        row = {"id": it["id"], "name": it["name"], "unit": it["unit"], "reorder": it["reorder"], "count": c, "stock": None, "order": False,
               "why": ""}
        if c:
            bought = sum(d["qty"] or 0 for d in allrows if d["item_id"] == it["id"] and d["place"] == "proc" and (d["when"] or "") > c["day"])
            used, bad = 0.0, False
            for u in uses:
                if u["item_id"] == it["id"] and (u["day"] or "") > c["day"]:
                    v = _in_unit(db, it, u["qty"], u["unit"])
                    if v is None:
                        bad = True
                    else:
                        used += v
            row["bought"], row["used"] = bought, used                  # S831: shown on his Stock now
            if bad:
                row["why"] = "set the gloves box size to count it"
            else:
                row["stock"] = round(c["qty"] + bought - used, 2)
                row["order"] = it["reorder"] is not None and row["stock"] < it["reorder"]
        out.append(row)
    return out


def save_counts(db, day, counts, who=None):
    """His shelf count: {item id: qty}; a blank is no count. A new count of the same day replaces that day's (kept). No commit."""
    who = _who() if who is None else who
    d = _iso_day(day)
    if not d:
        raise ValueError("Type the day of the count (dd-mm-yyyy).")
    ids = {i["id"] for i in item_rows(db)}
    n = 0
    now = _now()
    for iid, q in counts.items():
        if iid not in ids or q is None:
            continue
        if q < 0:
            raise ValueError("A count cannot be below zero.")
        db.execute("UPDATE proc_count SET voided_at=?, voided_by=? WHERE item_id=? AND day=? AND voided_at=''", (now, who, iid, d))
        db.execute("INSERT INTO proc_count(day, item_id, qty, by_whom, at) VALUES(?,?,?,?,?)", (d, iid, q, who, now))
        n += 1
    if n:
        _audit(db, "proc_count", {"day": d, "items": n})
    return n


# ---------------------------------------------------------------------------------------------- S637: Shavez's next-morning screen (D774)
WEEKDAY_HI = ("Somvaar", "Mangalvaar", "Budhvaar", "Guruvaar", "Shukravaar", "Shanivaar", "Ravivaar")


def morning_on(db):
    return (_setting(db, MORNING_KEY, "") or "").strip().lower() == "on"


def _fin():
    """The parent's finance database, READ ONLY; None when it is not there."""
    if not os.path.isfile(FIN_DB):
        return None
    con = sqlite3.connect("file:%s?mode=ro" % FIN_DB, uri=True, timeout=5)
    con.row_factory = sqlite3.Row
    return con


def _fin_rows(con, sql, args=()):
    try:
        return [dict(r) for r in con.execute(sql, args)]
    except sqlite3.Error:
        return []


def _grp_of(name, grp):
    """'cast' (cast / slab), 'ili' (an injection), or '' -- for the gloves allowance and the month-end match."""
    g_, n = norm(grp), " " + norm(name) + " "
    if " clavicle " in n:                                            # his ruling (the rate page's note): the clavicle bandage is neither
        return ""
    if "cast" in g_ or "slab" in g_:
        return "cast"
    if "ili" in g_.split() or "injection" in g_ or " ili " in n:
        return "ili"
    return ""


def kit_lines(kit_rows, usable, extra_d600=False):
    """A procedure's usual kit, as his rate page defines it (owner_service_item), each line with the product it is on his list:
    size_qty -> a size and a count (each size its own product); used_yesno / selectable -> a tick; one_of -> one choice."""
    out = []
    for r in kit_rows:
        ask = r.get("ask") or ""
        item = _clean(r.get("item"), 80)
        sizes = [s.strip() for s in re.split(r"[,/;·]", r.get("sizes") or "") if s.strip()]
        line = {"key": "k%d" % r["id"], "item": item, "ask": ask, "sizes": [], "choices": [], "unit": r.get("unit") or ""}
        if ask == "size_qty" and sizes:
            for s in sizes:
                it, _b = prematch("%s %s" % (item, s), usable)
                line["sizes"].append({"size": s, "item_id": it["id"] if it else None})
        elif ask == "one_of":
            ch = sizes or [x.strip() for x in re.split(r"\bOR\b", item) if x.strip()]
            for c in ch:
                it, _b = prematch(c, usable)
                line["choices"].append({"name": c, "item_id": it["id"] if it else None})
        else:
            it, _b = prematch(item, usable)
            line["item_id"] = it["id"] if it else None
        out.append(line)
    if extra_d600 and not any("d600" in norm(l["item"]) for l in out):
        it, _b = prematch("Surgiwear D600 drape", usable)
        if it:
            out.append({"key": "xd600", "item": "D600 drape", "ask": "selectable", "sizes": [], "choices": [], "unit": "piece", "item_id": it["id"]})
    return out


def ili_kit(con):
    """S643: the items of the first procedure of his injection (ILI) group that has any -- for an injection listed without its own."""
    r = _fin_rows(con, "SELECT s.id FROM owner_service s WHERE s.kind='proc' AND s.active=1 AND (lower(s.grp) LIKE '%ili%' OR "
                       "lower(s.grp) LIKE '%injection%') AND EXISTS (SELECT 1 FROM owner_service_item i WHERE i.service_id=s.id) ORDER BY s.id LIMIT 1")
    if not r:
        return []
    return _fin_rows(con, "SELECT id, item, qty, unit, ask, sizes FROM owner_service_item WHERE service_id=? ORDER BY id", (r[0]["id"],))


# S794 fold: this was fin_day(), bound once under the name the step after it calls
def _s1241_fin_day_was(day, usable):
    """One day's procedure slips from the parent's slip book (series X-ray / Proc, state ok, at least one procedure), each with its
    procedures, its group, the patient's name and the ID's last four, whether Docterz has a procedure line for that ID that day, and
    its kit. Read only. {"ok": bool, "arrived": bool, "slips": [...]}"""
    try:
        con = _fin()
    except sqlite3.Error:
        con = None
    if con is None:
        return {"ok": False, "arrived": False, "slips": []}
    try:
        arrived = bool(_fin_rows(con, "SELECT 1 AS x FROM clinic_day_revenue WHERE business_date=?", (day,)))
        proc_ids = {r["clinic_id"] for r in _fin_rows(con, "SELECT clinic_id FROM clinic_day_line WHERE business_date=? AND section='proc'", (day,))}
        names = {}
        for r in _fin_rows(con, "SELECT clinic_id, patient FROM clinic_day_line WHERE business_date=? AND patient<>''", (day,)):
            names.setdefault(r["clinic_id"], r["patient"])
        slips = _fin_rows(con, "SELECT id, slip_no, clinic_id, no_id_name FROM slip WHERE series='xp' AND day=? AND state='ok' ORDER BY slip_no", (day,))
        out = []
        for s in slips:
            its = _fin_rows(con, "SELECT service_id, name, side FROM slip_item WHERE slip_id=? AND kind='proc' ORDER BY sort, id", (s["id"],))
            if not its:
                continue
            procs, rows, grp, grps = [], [], "", []
            for idx, it in enumerate(its, 1):
                sv = _fin_rows(con, "SELECT id, name, grp FROM owner_service WHERE id=?", (it["service_id"],)) if it.get("service_id") else []
                nm = (it.get("name") or (sv[0]["name"] if sv else "")).strip() or "procedure"
                procs.append(nm + ((" — " + it["side"]) if it.get("side") else ""))
                g1 = _grp_of(nm, sv[0]["grp"] if sv else "")
                grp = grp or g1
                grps.append(g1)
                kr = _fin_rows(con, "SELECT id, item, qty, unit, ask, sizes FROM owner_service_item WHERE service_id=? ORDER BY id", (sv[0]["id"],)) if sv else []
                if not kr and g1 == "ili":                           # S643: an injection listed with no items of its own (ILI KNEE sits under
                    kr = ili_kit(con)                                # "Other" on his rate page) takes the injection group's items
                if sv or kr:
                    rows.append((idx, nm, g1, kr))
            kit = []
            for idx, nm, g1, kr in rows:
                for l in kit_lines(kr, usable, extra_d600=(g1 == "cast")):
                    l["key"] = "p%d_%s" % (idx, l["key"])          # K1 B1: two lines of one procedure (R and L) each their own fields
                    l["proc"] = procs[idx - 1] if len(rows) > 1 else ""
                    l["kitkey"] = "%s|%s" % (norm(nm), norm(l["item"]))
                    kit.append(l)
            cid = (s.get("clinic_id") or "").strip()
            name = names.get(cid) or ""
            if not name and cid:
                pr_ = _fin_rows(con, "SELECT name FROM patient_ref WHERE clinic_id=? ORDER BY id LIMIT 1", (cid,))
                name = pr_[0]["name"] if pr_ else ""
            out.append({"ref": "xp:%d" % s["id"], "no": s["slip_no"], "procs": procs, "grp": grp, "grps": grps, "kit": kit,
                        "name": name or (s.get("no_id_name") or ""), "last4": cid[-4:] if cid else "",
                        "confirmed": (cid in proc_ids) if (arrived and cid) else None})
        return {"ok": True, "arrived": arrived, "slips": out}
    except sqlite3.Error:
        return {"ok": False, "arrived": False, "slips": []}
    finally:
        con.close()


def saved_use(db, ref):
    """The live saved record of one slip: (its proc_use_slip row, its lines) or (None, [])."""
    try:
        s = db.execute("SELECT * FROM proc_use_slip WHERE slip_ref=? AND voided_at='' ORDER BY id DESC LIMIT 1", (ref,)).fetchone()
        if s is None:
            return None, []
        return dict(s), [dict(r) for r in db.execute("SELECT * FROM proc_use WHERE use_slip_id=? AND voided_at='' ORDER BY id", (s["id"],))]
    except sqlite3.Error:
        return None, []


def _usual(db, kitkey):
    """The last saved use of this kit line for this procedure (its size and count) -- the morning screen's pre-fill."""
    try:
        r = db.execute("SELECT u.size, u.qty FROM proc_use u JOIN proc_use_slip s ON s.id=u.use_slip_id WHERE u.kitkey=? AND u.voided_at='' "
                       "AND s.voided_at='' ORDER BY s.day DESC, u.id DESC LIMIT 1", (kitkey,)).fetchone()
    except sqlite3.Error:
        return None
    return dict(r) if r else None


def gloves_pairs(db, grp):
    k = {"cast": "proc.gloves_cast", "ili": "proc.gloves_ili"}.get(grp)
    v = _num(_setting(db, k, dict(ALLOW).get(k, ""))) if k else None
    return v if (v is not None and v > 0) else 0


def morning_from(db):
    """S648: the first day Baaki din and the door count -- his setting proc.morning_from, else 01-10-2026."""
    return _iso_day(_setting(db, MORNING_FROM_KEY, "") or "") or MORNING_FROM


def open_days(db):
    """S648: every day from the floor to yesterday that still has procedure slips to fill on the morning screen -- the same slips
    morning_view lists (X-ray / Proc, state ok, at least one procedure; Docterz's 'nahi hua' left out once his report for that day
    has come; a slip with a live saved record left out). One read of the slip book for the whole span. [{"day", "n"}] oldest first;
    None when the slip book cannot be read (never taken as 'nothing waits')."""
    lo, hi = morning_from(db), (_today() - datetime.timedelta(days=1)).isoformat()
    if lo > hi:
        return []
    try:
        con = _fin()
    except sqlite3.Error:
        con = None
    if con is None:
        return None
    try:
        arrived = {r["business_date"] for r in con.execute(
            "SELECT DISTINCT business_date FROM clinic_day_revenue WHERE business_date BETWEEN ? AND ?", (lo, hi))}
        proc = {}
        for r in con.execute("SELECT business_date, clinic_id FROM clinic_day_line WHERE section='proc' AND business_date BETWEEN ? AND ?", (lo, hi)):
            proc.setdefault(r["business_date"], set()).add(r["clinic_id"])
        slips = [dict(r) for r in con.execute(
            "SELECT s.id, s.day, s.clinic_id FROM slip s WHERE s.series='xp' AND s.state='ok' AND s.day BETWEEN ? AND ? AND "
            "EXISTS (SELECT 1 FROM slip_item i WHERE i.slip_id=s.id AND i.kind='proc') ORDER BY s.day, s.slip_no", (lo, hi))]
    except sqlite3.Error:
        return None
    finally:
        con.close()
    try:
        saved = {r[0] for r in db.execute("SELECT slip_ref FROM proc_use_slip WHERE voided_at=''")}
    except sqlite3.Error:
        return None
    out = {}
    for s in slips:
        cid = (s["clinic_id"] or "").strip()
        if s["day"] in arrived and cid and cid not in proc.get(s["day"], ()):
            continue                                                 # Docterz's report has come and has no procedure for it: nahi hua
        if "xp:%d" % s["id"] in saved:
            continue
        out[s["day"]] = out.get(s["day"], 0) + 1
    return [{"day": d, "n": n} for d, n in sorted(out.items())]


# S794 fold: this was morning_view(), bound once under the name the step after it calls
def _s1362_morning_view_was(db, day):
    """The morning screen for one day: each slip Docterz confirms (or every slip, when Docterz's report has not come), its kit
    pre-filled -- from what was saved for it, else from the last time this procedure was entered; the slips Docterz does not
    have ('nahi hua'); and the days since the floor (S648: 01-10-2026) still to fill."""
    items = item_rows(db)
    usable = [i for i in items if i["state"] in ("active", "rare")]
    fd = fin_day(day, usable)
    todo, skipped = [], []
    for s in fd["slips"]:
        if s["confirmed"] is False:
            skipped.append(s)
            continue
        us, ul = saved_use(db, s["ref"])
        by = {}
        for u in ul:
            if u["lkey"]:
                by[u["lkey"]] = u                                    # K1 R2 B1: each kit line by its own place on the slip (R and L apart)
        for l in s["kit"]:
            prev = by.get(l["key"]) if us else _usual(db, l["kitkey"])
            l["size"] = (prev or {}).get("size") or ""
            l["qty"] = _plain((prev or {}).get("qty")) if (prev and prev.get("qty") is not None) else ""
            l["on"] = bool(prev and (prev.get("qty") or 0) > 0)
            l["choice"] = (prev or {}).get("size") or ""
        s["added"] = [u for u in sorted(ul, key=lambda u: u["lkey"]) if u["src"] == "added"]
        s["saved"] = us
        s["gloves"] = sum(gloves_pairs(db, g1) for g1 in s["grps"])
        todo.append(s)
    # S648: the days from the floor (01-10-2026) with slips not yet saved -- the door's own computation
    try:
        d0 = datetime.date.fromisoformat(day)
    except ValueError:
        d0 = _today() - datetime.timedelta(days=1)
    behind = [x for x in (open_days(db) or []) if x["day"] != day]
    wd = WEEKDAY_HI[d0.weekday()]
    return {"day": day, "wd": wd, "ok": fd["ok"], "arrived": fd["arrived"], "todo": todo, "skipped": skipped, "behind": behind,
            "products": [i for i in usable], "on": morning_on(db)}


# S794 fold: this was save_morning(), bound once under the name the step after it calls
def _s1362_save_morning_was(db, day, form, who=None):
    """One Save for the day: for every slip still to be counted that day (Docterz confirms it, or Docterz's report has not come),
    its lines as on the screen -- a size and a count, a tick, a choice, anything added -- and the gloves by his allowance; a slip's
    earlier record is voided (kept). Built from the slip book again on the server, never from the browser's idea of the kit."""
    who = _who() if who is None else who
    items = item_rows(db)
    byid = {i["id"]: i for i in items}
    usable = [i for i in items if i["state"] in ("active", "rare")]
    fd = fin_day(day, usable)
    if not fd["ok"]:
        raise ValueError("Slip book abhi padh nahi paaye — thodi der baad Save karein.")
    gl, _b = prematch("Examination gloves", usable)
    now = _now()
    n_slips, n_lines = 0, 0
    shown = set(x for x in (form.getlist("refs") if hasattr(form, "getlist") else (form.get("refs") or [])) if x)
    newer = []
    for s in fd["slips"]:
        if s["confirmed"] is False:
            continue
        if s["ref"] not in shown:                                    # K1 B2: never written from a page that did not show it
            if saved_use(db, s["ref"])[0] is None:
                newer.append(s["no"])
            continue
        pre = "u%s_" % s["ref"].split(":")[1]
        lines = []
        for l in s["kit"]:
            f = pre + l["key"]
            if l["ask"] == "size_qty" and l["sizes"]:
                size = (form.get(f + "_s") or "").strip()
                q = _num(form.get(f + "_q"))
                if q is not None and q < 0:
                    raise ValueError("Slip %d: %s — ginti sahi likhein." % (s["no"], l["item"]))
                if q and size:
                    sz = next((x for x in l["sizes"] if x["size"] == size), None)
                    if sz is None:
                        raise ValueError("Slip %d: %s — yeh size list mein nahi." % (s["no"], l["item"]))
                    lines.append((sz["item_id"], l["item"], size, q, (byid.get(sz["item_id"]) or {}).get("unit", ""), "kit", l["kitkey"], l["key"]))
                elif q and not size:
                    raise ValueError("Slip %d: %s — size chunein." % (s["no"], l["item"]))
            elif l["ask"] == "one_of":
                ch = (form.get(f + "_o") or "").strip()
                if ch:
                    c = next((x for x in l["choices"] if x["name"] == ch), None)
                    if c is None:
                        raise ValueError("Slip %d: %s — yeh list mein nahi." % (s["no"], l["item"]))
                    lines.append((c["item_id"], ch, ch, 1, (byid.get(c["item_id"]) or {}).get("unit", ""), "kit", l["kitkey"], l["key"]))
            else:
                if form.get(f + "_c"):
                    lines.append((l.get("item_id"), l["item"], "", 1, (byid.get(l.get("item_id")) or {}).get("unit", "piece"), "kit", l["kitkey"], l["key"]))
        for k in range(1, 4):
            sel = (form.get("%sa%d_i" % (pre, k)) or "").strip()
            q = _num(form.get("%sa%d_q" % (pre, k)))
            if not sel and q is None:
                continue
            if not sel.isdigit() or int(sel) not in byid:
                raise ValueError("Slip %d: jode gaye saamaan ke liye list se cheez chunein." % s["no"])
            if q is None or q <= 0:
                raise ValueError("Slip %d: %s — kitna, likhein." % (s["no"], byid[int(sel)]["name"]))
            lines.append((int(sel), byid[int(sel)]["name"], "", q, byid[int(sel)]["unit"], "added", "", "a%d" % k))
        pairs = sum(gloves_pairs(db, g1) for g1 in s["grps"])
        if pairs and gl is not None:
            lines.append((gl["id"], gl["name"], "", pairs, "pair", "gloves", "", "gloves"))
        old, oldl = saved_use(db, s["ref"])
        ok_ = lambda x: (x[0] or 0, norm(x[1]), x[2], "%.4f" % float(x[3]), x[5], x[7])    # noqa: E731
        if old is not None and sorted(ok_((u["item_id"], u["name"], u["size"], u["qty"], u["unit"], u["src"], u["kitkey"], u["lkey"])) for u in oldl) == sorted(ok_(x) for x in lines):
            continue                                                 # unchanged: nothing written
        if old is not None:
            db.execute("UPDATE proc_use_slip SET voided_at=?, voided_by=? WHERE id=?", (now, who, old["id"]))
            db.execute("UPDATE proc_use SET voided_at=? WHERE use_slip_id=?", (now, old["id"]))
        sid = db.execute("INSERT INTO proc_use_slip(slip_ref, slip_no, day, procs, grp, by_whom, at) VALUES(?,?,?,?,?,?,?)",
                         (s["ref"], s["no"], day, " + ".join(s["procs"])[:200], ",".join(s["grps"]), who, now)).lastrowid
        for (iid, name, size, q, unit, src, kk, lk) in lines:
            db.execute("INSERT INTO proc_use(use_slip_id, day, item_id, name, size, qty, unit, src, kitkey, lkey) VALUES(?,?,?,?,?,?,?,?,?,?)",
                       (sid, day, iid, _clean(name, 120), size, q, unit, src, kk, lk))
        n_slips += 1
        n_lines += len(lines)
    _audit(db, "proc_use_saved", {"day": day, "slips": n_slips, "lines": n_lines})
    tail = (" Naya slip %s aaya hai — page dobara kholein." % ", ".join(str(x) for x in newer)) if newer else ""
    if not n_slips:
        return "Sab waisa hi hai — kuch nahi badla." + tail
    return "Save ho gaya — %d slip, %d cheezein." % (n_slips, n_lines) + tail


# ---------------------------------------------------------------------------------------------- S831: his simplified page (D982)
def _is_gloves(it):
    return (it.get("unit") == "box") and ("glove" in norm(it.get("name")))


def _box(db):
    """Pairs in a box of gloves (his setting proc.gloves_box: a box of 100 gloves = 50 pairs); None until he sets it."""
    v = _num(_setting(db, "proc.gloves_box", ""))
    return v if (v is not None and v > 0) else None


def pairs_word(pairs):
    """Gloves in whole pairs, never a decimal: '8 pairs', '1 pair'."""
    n = int(round(pairs or 0))
    return "%d pair%s" % (n, "" if abs(n) == 1 else "s")


def gloves_word(boxes, box):
    """A gloves quantity kept in boxes, said in boxes and whole pairs: '2 boxes + 14 pairs'. '' when the box size is not set."""
    if boxes is None or not box:
        return ""
    p = int(round(boxes * box))
    neg, p = p < 0, abs(p)
    b, r = divmod(p, max(1, int(round(box))))
    parts = (["%d box%s" % (b, "" if b == 1 else "es")] if b else []) + ([pairs_word(r)] if (r or not b) else [])
    return ("-" if neg else "") + " + ".join(parts)


def _month_end(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    nxt = datetime.date(y + (m == 12), m % 12 + 1, 1)
    return (nxt - datetime.timedelta(days=1)).isoformat()


def fin_span(lo, hi):
    """S831: the patient slips with a procedure from day lo to day hi -- the parent's slip book, READ ONLY, as fin_day reads it
    (series X-ray / Proc, state ok, at least one procedure line) -- each with its procedures, each procedure's group ('cast',
    'ili' or '' = other) and FEE in rupees: slip_item.price_p less its discount_p, a discount he or Shavez REJECTED not taken off
    (the parent's day check's own rule). Left out: a slip Docterz's report (come for that day) does not have -- 'nahi hua', as the
    morning screen leaves it out -- and a slip whose cancellation was approved. [] for an empty span; None when the slip book
    cannot be read (never taken as 'no procedures')."""
    if not lo or not hi or lo > hi:
        return []
    try:
        con = _fin()
    except sqlite3.Error:
        con = None
    if con is None:
        return None
    try:
        icols = {r[1] for r in con.execute("PRAGMA table_info(slip_item)")}
        tabs = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        arrived = {r[0] for r in con.execute("SELECT DISTINCT business_date FROM clinic_day_revenue WHERE business_date BETWEEN ? AND ?", (lo, hi))}
        proc = {}
        for r in con.execute("SELECT business_date, clinic_id FROM clinic_day_line WHERE section='proc' AND business_date BETWEEN ? AND ?", (lo, hi)):
            proc.setdefault(r[0], set()).add(r[1])
        grp = {r[0]: (r[1] or "") for r in con.execute("SELECT id, grp FROM owner_service")}
        rejected, cancelled = set(), set()
        if "slip_adjust" in tabs:
            last = {}
            for r in con.execute("SELECT item_id, state FROM slip_adjust WHERE kind IN ('discount','free') AND item_id IS NOT NULL "
                                 "AND state<>'replaced' ORDER BY id"):
                last[r[0]] = r[1]
            rejected = {k for k, v in last.items() if v == "rejected"}
            cancelled = {r[0] for r in con.execute("SELECT slip_id FROM slip_adjust WHERE kind='cancel' AND state='approved'")}
        disc = "i.discount_p" if "discount_p" in icols else "0"
        rows = con.execute("SELECT s.id AS sid, s.slip_no AS no, s.day AS day, s.clinic_id AS cid, i.id AS iid, i.service_id AS svc, "
                           "i.name AS name, i.price_p AS price, " + disc + " AS disc FROM slip s JOIN slip_item i ON i.slip_id=s.id "
                           "WHERE s.series='xp' AND s.state='ok' AND s.day BETWEEN ? AND ? AND i.kind='proc' "
                           "ORDER BY s.day, s.slip_no, i.sort, i.id", (lo, hi)).fetchall()
    except sqlite3.Error:
        return None
    finally:
        con.close()
    out, by = [], {}
    for r in rows:
        if r["sid"] in cancelled:
            continue
        cid = (r["cid"] or "").strip()
        if r["day"] in arrived and cid and cid not in proc.get(r["day"], ()):
            continue                                                 # Docterz's report has come and has no procedure for it: nahi hua
        s = by.get(r["sid"])
        if s is None:
            s = by[r["sid"]] = {"ref": "xp:%d" % r["sid"], "id": r["sid"], "no": r["no"], "day": r["day"], "items": [], "fee": 0.0}
            out.append(s)
        d = 0 if r["iid"] in rejected else int(r["disc"] or 0)
        fee = max(0, int(r["price"] or 0) - d) / 100.0
        s["items"].append({"name": r["name"] or "", "grp": _grp_of(r["name"] or "", grp.get(r["svc"], "")), "fee": fee})
        s["fee"] += fee
    return out


# S794 fold: this was waiting_papers(), bound once under the name the step after it calls
def _s1406_waiting_was(db):
    """S831: the dealer challans on the desk in Procedure room that count but have no lines saved yet (never his orders), oldest first."""
    try:
        rows = db.execute("SELECT b.* FROM bills b WHERE " + _paper_sql(db, "b") + " AND " + _not_order_sql("b")).fetchall()
    except sqlite3.Error:
        return []
    out = []
    for r in rows:
        b = dict(r)
        if saved_lines(db, b):
            continue
        out.append({"id": b["id"], "stamp": _stamp(b), "day": _pday(b), "vendor": b.get("vendor") or ""})
    return sorted(out, key=lambda x: (x["day"] or "", x["id"]))


def _fill(db, s):
    """One patient slip's items as the morning screen pre-fills them: what was saved for it, else the last time that procedure was
    entered; its added items; whether it is saved; its gloves by his allowance."""
    us, ul = saved_use(db, s["ref"])
    by = {}
    for u in ul:
        if u["lkey"]:
            by[u["lkey"]] = u
    for l in s["kit"]:
        prev = by.get(l["key"]) if us else _usual(db, l["kitkey"])
        l["size"] = (prev or {}).get("size") or ""
        l["qty"] = _plain((prev or {}).get("qty")) if (prev and prev.get("qty") is not None) else ""
        l["on"] = bool(prev and (prev.get("qty") or 0) > 0)
        l["choice"] = (prev or {}).get("size") or ""
    s["added"] = [u for u in sorted(ul, key=lambda u: u["lkey"]) if u["src"] == "added"]
    s["saved"] = us
    s["gloves"] = sum(gloves_pairs(db, g1) for g1 in s["grps"])
    return s


def _n(x):
    """Rupees without the sign, Indian grouping; '—' for none."""
    return "—" if x is None else rs(x).replace("₹", "")


def page_model(db, ym):
    """S831: his page for a month -- the tiles, the Start-here strip, the financial year month by month (bought, procedures,
    ILI revenue, other procedures' revenue, revenue less bought; each month: what was bought, and the procedures done one row
    per patient slip), the stock now, and the owner_view of the month for the folded sections."""
    today = _today()
    this = today.strftime("%Y-%m")
    if ym > this:
        ym = this
    fy0 = fy_of(datetime.date(int(ym[:4]), int(ym[5:7]), 1))
    months = fy_months(fy0, this if fy_of(today) == fy0 else None)
    v = owner_view(db, ym=ym)
    items = v["products"]
    byid = {i["id"]: i for i in items}
    usable = [i for i in items if i["state"] in ("active", "rare")]
    allrows = v["allrows"]
    floor = morning_from(db)
    box = _box(db)
    wp = _s1133_panels(db, waiting_papers(db))          # S1133: each waiting slip with its lines, to fill in place
    wph = [p for p in photo_rows(db, None) if not p["checked_at"] or _s1137_unsaved(db, p)]      # S1137: read slip by slip, not saved
    lo = max(floor, months[0] + "-01")
    hi = min(today.isoformat(), _month_end(months[-1]))
    fs = fin_span(lo, hi)
    book_ok = fs is not None
    fsm = {}
    for s in (fs or []):
        fsm.setdefault(s["day"][:7], []).append(s)
    rows = []
    for mo in months:
        mine = [d for d in allrows if d["mo"] == mo]
        here = [d for d in mine if d["place"] == "proc"]
        oth = [d for d in mine if d["place"] != "proc"]
        bought = sum(d["amt"] or 0 for d in here if d["amt"] is not None)
        nch = len({_slip_key(d) for d in here})
        wpm = [p for p in wp if (p["day"] or "")[:7] == mo]
        whm = [p for p in wph if p["ym"] == mo]
        before = mo < floor[:7]
        x = {"ym": mo, "label": _mlabel(mo), "short": _mlabel(mo).split(" ")[0], "bought": bought, "nch": nch, "before": before,
             "lines": [{"id": d["id"], "bid": d["bill_id"] if d["src"] == "paper" else None, "stamp": d["stamp"] or "", "vendor": d["vendor"] or "",
                        "when": d["when"], "name": (byid.get(d["item_id"]) or {}).get("name") or d["name"], "brand": d["brand"],
                        "qty": d["qty"], "unit": d["unit"], "eff": d["eff"], "amt": d["amt"]} for d in here],
             "waiting": wpm, "else_n": len(oth), "else_amt": sum(d["amt"] or 0 for d in oth if d["amt"] is not None),
             "procs": None, "ili": None, "other": None, "less": None, "cast_n": 0, "ili_n": 0, "other_n": 0, "slips": [], "nahi": 0}
        wparts = (["photo" if len(whm) == 1 else "%d photos" % len(whm)] if whm else []) + \
                 (["%d challan%s" % (len(wpm), "" if len(wpm) == 1 else "s")] if wpm else [])
        x["wait"] = (" + ".join(wparts) + " waiting") if wparts else ""
        x["bwords"] = ("%d counted" % nch if nch else "none counted yet") + \
                      ("".join(" · %s waiting on the desk" % p["stamp"] for p in wpm[:3]) + (" · …" if len(wpm) > 3 else ""))
        if not before and book_ok:
            ps = fsm.get(mo, [])
            its = [i for s in ps for i in s["items"]]
            x["procs"] = len(its)
            x["cast_n"] = len([i for i in its if i["grp"] == "cast"])
            x["ili_n"] = len([i for i in its if i["grp"] == "ili"])
            x["other_n"] = len(its) - x["cast_n"] - x["ili_n"]
            x["ili"] = sum(i["fee"] for i in its if i["grp"] == "ili")
            x["other"] = sum(i["fee"] for i in its if i["grp"] != "ili")
            x["less"] = x["ili"] + x["other"] - bought
            fee = {s["ref"]: s for s in ps}
            for day in sorted({s["day"] for s in ps}, reverse=True):
                fd = fin_day(day, usable)
                for s in fd["slips"]:
                    if s["confirmed"] is False:
                        x["nahi"] += 1
                        continue
                    if s["ref"] not in fee:
                        continue
                    s = _fill(db, s)
                    s["day"], s["id"], s["fee"] = day, fee[s["ref"]]["id"], fee[s["ref"]]["fee"]
                    for a in s["added"]:
                        a["iname"] = (byid.get(a["item_id"]) or {}).get("name") or a["name"]
                    x["slips"].append(s)
                x["slips"].sort(key=lambda s: (s["day"], s["no"]), reverse=True)
        rows.append(x)
    known = [x for x in rows if x["procs"] is not None]
    year = {"bought": sum(x["bought"] for x in rows), "procs": sum(x["procs"] for x in known) if known else None,
            "ili": sum(x["ili"] for x in known) if known else None, "other": sum(x["other"] for x in known) if known else None,
            "less": sum(x["less"] for x in known) if known else None}
    cur = next((x for x in rows if x["ym"] == ym), rows[-1])
    # the stock now (his count + bought since - used since), gloves in boxes and whole pairs
    st = []
    for s in v["stock"]:
        it = byid.get(s["id"]) or {}
        gl = _is_gloves(it)
        c = s["count"]
        if gl:
            ph = "pairs"
            last = (pairs_word(c["qty"] * box) if box else _plain(c["qty"]) + " " + it["unit"]) if c else ""
            bought = gloves_word(s.get("bought"), box) if c else "—"
            used = pairs_word((s.get("used") or 0) * box) if (c and box and s.get("used") is not None) else "—"
            stock = gloves_word(s["stock"], box) if s["stock"] is not None else ""
            reo = str(int(round(it["reorder"] * box))) if (it.get("reorder") is not None and box) else ""
        else:
            ph = it.get("unit") or ""
            last = (_plain(c["qty"]) + " " + ph) if c else ""
            bought = (_plain(s.get("bought")) + " " + ph) if (c and s.get("bought") is not None) else "—"
            used = (_plain(s.get("used")) + " " + ph) if (c and s.get("used") is not None) else "—"
            stock = (_plain(s["stock"]) + " " + ph) if s["stock"] is not None else ""
            reo = _plain(it.get("reorder")) if it.get("reorder") is not None else ""
        st.append({"id": s["id"], "name": s["name"], "gloves": gl, "ph": ph, "last": last, "day": _dmy(c["day"]) if c else "no count yet",
                   "bought": bought, "used": used, "stock": stock or (s["why"] or ("after the count" if not c else "—")),
                   "red": bool(s["order"]), "reorder": reo})
    fib = []
    for s in v["stock"]:
        nm = byid.get(s["id"], {}).get("name") or ""
        if norm(nm).startswith("fibrecast") and byid.get(s["id"], {}).get("state") == "active":
            fib.append({"size": re.sub(r"(?i)^\s*fibre\s*cast(\s+bandage)?\s*", "", nm).strip() or nm, "counted": s["count"] is not None, "red": bool(s["order"]),
                        "word": ("%s roll%s" % (_plain(s["stock"]), "" if s["stock"] == 1 else "s")) if s["stock"] is not None else "—"})
    counts = last_counts(db)
    missing = [i for i in items if i["state"] == "active" and i["id"] not in counts]
    od = open_days(db)
    mon = morning_on(db)
    if od is None:
        mo_n, mo_w = None, "the slip book could not be read"
    else:
        mo_n = sum(x["n"] for x in od)
        mo_w = ("nothing to fill" if not mo_n else
                ("patient slips of %s to fill" % _dmy(od[0]["day"])[:5]) if len(od) == 1 else ("patient slips of %d days to fill" % len(od)))
    if not mon:
        mo_w += " · off for the staff"
    gc = _setting(db, "proc.gloves_cast", dict(ALLOW)["proc.gloves_cast"]) or "0"
    gi = _setting(db, "proc.gloves_ili", dict(ALLOW)["proc.gloves_ili"]) or "0"
    wn = len(wp) + len(wph)
    wwords = " · ".join((["%d dealer challan%s" % (len(wp), "" if len(wp) == 1 else "s")] if wp else []) +
                        (["%d photo%s" % (len(wph), "" if len(wph) == 1 else "s")] if wph else [])) or "nothing waiting"
    photos = [{"id": p["id"], "ym": p["ym"], "mlabel": _mlabel(p["ym"]),
               "state": {"read": "read, waiting for your rates", "failed": "could not be read — type its lines"}.get(p["read_state"], "being read")}
              for p in wph]
    return {"v": v, "ym": ym, "label": _mlabel(ym), "fy": fy0, "months": rows, "year": year, "cur": cur, "book_ok": book_ok, "floor": floor,
            "usable": usable, "stock": st, "fib": fib, "fib_counted": any(f["counted"] for f in fib),
            "wait_n": wn, "wait_words": wwords, "mo": {"n": mo_n, "words": mo_w},
            "s1": {"done": bool(counts), "missing": len(missing)}, "s2": {"papers": wp, "photos": photos, "n": wn},
            "s3": {"on": mon, "behind": mo_n or 0},
            "gl": {"cast": gc, "ili": gi, "box": box, "box_word": ("%d gloves (%s)" % (int(round(box * 2)), pairs_word(box))) if box else "not set yet"},
            "items_json": json.dumps([[i["id"], i["name"]] for i in usable], ensure_ascii=True).replace("<", "\\u003c")}


class _DayForm(object):
    """One day's part of his month Save, in the shape save_morning reads: the form's fields, and only that day's patient slips."""

    def __init__(self, form, refs):
        self.form, self.refs = form, list(refs)

    def get(self, k, d=None):
        return self.form.get(k, d)

    def getlist(self, k):
        return list(self.refs) if k == "refs" else (self.form.getlist(k) if hasattr(self.form, "getlist") else [])


SAVE_WORDS = (("Slip book abhi padh nahi paaye", "the slip book could not be read just now"), ("size chunein", "choose a size"),
              ("ginti sahi likhein", "type a correct number"), ("yeh size list mein nahi", "that size is not on the list"),
              ("yeh list mein nahi", "that is not on the list"), ("list se cheez chunein", "choose the added item from your list"),
              ("kitna, likhein", "type how many"))


def save_month(db, ym, form, who=None):
    """S831: his one Save of a month's procedures on his page -- THROUGH THE MORNING SCREEN'S OWN SAVE (save_morning), day by day,
    for the patient slips his page showed saved, and the not-filled ones he chose to fill: a slip's earlier record is voided (kept),
    an unchanged one is not written. No commit. Returns the words (English); refusals raise ValueError (English)."""
    who = _who() if who is None else who
    posted = [x for x in (form.getlist("refs") if hasattr(form, "getlist") else (form.get("refs") or [])) if x]
    if not posted:
        return "Nothing to save — no patient slip was changed or chosen."
    lo, hi = max(morning_from(db), ym + "-01"), min(_today().isoformat(), _month_end(ym))
    fs = fin_span(lo, hi)
    if fs is None:
        raise ValueError("The slip book could not be read just now.")
    day_of = {s["ref"]: s["day"] for s in fs}
    byday = {}
    for r in posted:
        if r in day_of:
            byday.setdefault(day_of[r], []).append(r)
    before = {r: (saved_use(db, r)[0] or {}).get("id") for r in posted}
    for day in sorted(byday):
        try:
            save_morning(db, day, _DayForm(form, byday[day]), who)
        except ValueError as e:
            t = str(e)
            m = re.search(r"Slip (\d+)", t)
            what = next((en for hi_, en in SAVE_WORDS if hi_ in t), "an item could not be read")
            raise ValueError(("Patient slip %s: %s." % (m.group(1), what)) if m else (what[0].upper() + what[1:] + "."))
    n = len([r for r in posted if (saved_use(db, r)[0] or {}).get("id") != before.get(r)])
    if not n:
        return "Nothing changed."
    return "Saved — %d patient slip%s changed; the earlier entr%s stay%s in the record." % (n, "" if n == 1 else "s", "y" if n == 1 else "ies",
                                                                                          "s" if n == 1 else "")


# ---------------------------------------------------------------------------------------------- the owner's page
# S794 fold: PAGE_TPL's final text written once (its later edits folded in).
PAGE_TPL = """<style>
#s831{max-width:1180px;margin:0 auto;display:flex;flex-direction:column;gap:18px}
#s831 h2.t{margin:0;font-size:26px}
#s831 .tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}
#s831 a.tile{display:flex;flex-direction:column;gap:4px;padding:14px 16px;border-radius:12px;text-decoration:none;color:#1f2733;border:1px solid #e3e6ea;background:#fff;min-height:44px}
#s831 a.tile:hover{border-color:#1d5fa8}
#s831 .tl{font-size:13px;font-weight:600;color:#4a5361;text-transform:uppercase}#s831 .tb{font-size:26px;font-weight:700}#s831 .ts{font-size:13px;color:#4a5361}
#s831 .red{color:#b42318;font-weight:700}#s831 .amb{color:#92400e}#s831 .muted{color:#4a5361}
#s831 section.box{background:#fff;border:1px solid #e3e6ea;border-radius:12px;padding:18px;display:flex;flex-direction:column;gap:12px}
#s831 section.box h3{margin:0;font-size:19px}
#s831 .steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:14px}
#s831 .step{border:2px solid #c9ced6;border-radius:10px;padding:14px;display:flex;flex-direction:column;gap:8px}
#s831 .step.no{border-color:#c2410c;background:#fff7f2}#s831 .step.wait{border-color:#b45309;background:#fffbeb}#s831 .step.ok{border-color:#15803d;background:#f0fdf4}
#s831 .sl{font-size:13px;font-weight:700}#s831 .sh{font-size:17px;font-weight:600}
#s831 table{border-collapse:collapse;width:100%}#s831 td,#s831 th{text-align:left;padding:7px 9px;border-bottom:1px solid #e3e6ea;vertical-align:top}
#s831 th{font-size:13px;color:#4a5361;background:#f7f8fa}#s831 .r{text-align:right}
#s831 details{background:#fff;border:1px solid #e3e6ea;border-radius:10px}
#s831 details>summary{cursor:pointer;font-weight:600;font-size:16px;padding:12px 14px}
#s831 .in{padding:0 14px 14px;display:flex;flex-direction:column;gap:10px}
#s831 .fy{display:grid;grid-template-columns:1.3fr repeat(5,1fr);gap:8px}
#s831 summary .fy{display:inline-grid;width:calc(100% - 24px);vertical-align:top}
#s831 .fyh{padding:0 14px;font-size:13px;font-weight:600;color:#4a5361}#s831 .fyt{padding:10px 14px;border-top:2px solid #c9ced6;font-weight:700}
#s831 input.qty{width:68px;text-align:right}
#s831 .kit{display:flex;flex-wrap:wrap;gap:6px 16px;align-items:center;font-size:14px}
#s831 .kit label{display:inline-flex;gap:6px;align-items:center;margin:0;font-weight:normal}#s831 .kit input[type=checkbox]{width:auto;margin:0}
#s831 tr.nf td{background:#fffbeb}#s831 details.sub{border-color:#dbe3ec}#s831 details.sub>summary{font-size:15px}
#s831 details.plain{border:0;background:transparent}#s831 details.plain>summary{font-size:13px;font-weight:400;padding:4px 0}
#s831 input.rt{max-width:90px;min-width:72px}#s831 .s634v{opacity:.55}#s831 .okw{color:#0e5a45}
#s831 details.s1133w{border-color:#f1d6a8;background:#fffaf2;margin-top:10px}#s831 details.s1133w>summary{font-size:15px}
a.s831top{position:fixed;right:22px;bottom:22px;background:#1d5fa8;color:#fff;text-decoration:none;font-weight:600;font-size:15px;padding:12px 16px;border-radius:24px;box-shadow:0 2px 8px rgba(0,0,0,.2);z-index:50}
</style>
{% macro kit(s, pre) %}<div class=kit>{% for l in s.kit %}{% set f = pre ~ l.key %}
{% if l.proc and (loop.first or s.kit[loop.index0 - 1].proc != l.proc) %}<span style="flex-basis:100%;font-weight:600;font-size:13px">{{l.proc}}</span>{% endif %}
{% if l.ask == 'size_qty' and l.sizes %}<label>{{l.item}} <select name="{{f}}_s" aria-label="Size of {{l.item}}"><option value="">—</option>{% for z in l.sizes %}<option value="{{z.size}}"{{' selected' if z.size == l.size}}>{{z.size}}</option>{% endfor %}</select> × <input class=qty name="{{f}}_q" value="{{l.qty}}" inputmode=decimal aria-label="How many {{l.item}}"></label>
{% elif l.ask == 'one_of' %}<label>{{l.item}} <select name="{{f}}_o" aria-label="{{l.item}}"><option value="">—</option>{% for c in l.choices %}<option value="{{c.name}}"{{' selected' if c.name == l.choice}}>{{c.name}}</option>{% endfor %}</select></label>
{% else %}<label><input type=checkbox name="{{f}}_c" value=1{{' checked' if l.on}}> {{l.item}}</label>{% endif %}{% endfor %}
{% if s.gloves %}<span class=muted>Gloves {{pairs(s.gloves)}} (your allowance)</span>{% endif %}{% if not s.kit %}<span class=muted>No set items for this procedure.</span>{% endif %}</div>
<details class=plain><summary>+ Add an item</summary><div class=kit>{% for k in range(1, 4) %}{% set a = s.added[k-1] if s.added|length >= k else none %}<label><select class=s831add name="{{pre}}a{{k}}_i" data-sel="{{a.item_id if a else ''}}" aria-label="Item to add">{% if a %}<option value="{{a.item_id}}" selected>{{a.iname}}</option>{% else %}<option value="">—</option>{% endif %}</select> × <input class=qty name="{{pre}}a{{k}}_q" value="{{plain(a.qty) if a else ''}}" inputmode=decimal aria-label="How many"></label>{% endfor %}</div></details>{% endmacro %}
<div id=s831>
<div style="display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:12px">
<h2 class=t>Procedure room</h2>
<form method=get action="{{url_for('s634_page')}}" style="display:flex;gap:6px;align-items:center;margin:0"><label for=s831mo style="margin:0">Month</label><input id=s831mo type=month name=ym value="{{m.ym}}" max="{{this_ym}}" style="max-width:170px"><button class=btn>Show</button></form>
</div>
<nav class=tiles aria-label="At a glance" id=s831tiles>
<a class=tile href="#m{{m.ym}}" data-t=spent style="background:#eef4fb;border-color:#c8d9ee"><span class=tl>Spent {{'this month' if m.ym == this_ym else 'in ' ~ m.label}}</span><span class=tb>{{rs(m.cur.bought)}}</span><span class=ts>{{m.cur.nch}} dealer challan{{'' if m.cur.nch == 1 else 's'}} counted</span></a>
<a class=tile href="#m{{m.ym}}" data-t=rev style="background:#eefaf2;border-color:#c5e8d0"><span class=tl>Procedure revenue</span>{% if m.cur.procs is not none %}<span class=tb>{{rs(m.cur.ili + m.cur.other)}}</span><span class=ts>ILI {{rs(m.cur.ili)}} · others {{rs(m.cur.other)}}</span>{% else %}<span class=tb>—</span><span class=ts>{{'the slip book could not be read' if not m.book_ok else 'counted from ' ~ dmy(m.floor)}}</span>{% endif %}</a>
<a class=tile href="#m{{m.ym}}" data-t=done><span class=tl>Procedures done</span><span class=tb>{{m.cur.procs if m.cur.procs is not none else '—'}}</span><span class=ts>{{m.cur.cast_n}} casts / slabs · {{m.cur.ili_n}} ILI · {{m.cur.other_n}} other</span></a>
<a class=tile href="#s637stock" data-t=fib style="background:#fff7f2;border-color:#f5cdb5"><span class=tl style="color:#9a3412">Fibrecast in stock today</span>
<span style="display:grid;grid-template-columns:auto auto;gap:2px 12px;font-size:16px;align-items:baseline">{% for f in m.fib %}<span>{{f.size}}</span><span style="text-align:right;font-weight:700" class="{{'red' if f.red}}" data-fib="{{f.size}}">{{f.word}}</span>{% endfor %}</span>
<span class=ts style="color:#9a3412">{% if not m.fib_counted %}after your first count · {% endif %}a size under its reorder level turns red</span></a>
<a class=tile href="#s831start" data-t=wait style="background:#fffbeb;border-color:#f3e0a6"><span class=tl style="color:#92400e">Waiting for you</span><span class=tb>{{m.wait_n}}</span><span class=ts style="color:#92400e">{{m.wait_words}}</span></a>
<a class=tile href="#s831start" data-t=morning><span class=tl>Morning screen</span><span class=tb>{{m.mo.n if m.mo.n is not none else '—'}}</span><span class=ts>{{m.mo.words}}</span></a>
</nav>
{{ s1236_fillnow() if s1236_fillnow is defined else '' }}{{ s1238_order() if s1238_order is defined else '' }}<section class=box id=s831start aria-labelledby=s831sh><h3 id=s831sh>Start here — three steps keep the stock correct</h3><div class=steps>
<div class="step {{'ok' if m.s1.done else 'no'}}" data-step=1><div class=sl>STEP 1 · {{'DONE' if m.s1.done else 'NOT DONE'}}</div><div class=sh>Opening count — once</div>
<div>{% if m.s1.done %}Counted.{% if m.s1.missing %} {{m.s1.missing}} product{{'' if m.s1.missing == 1 else 's'}} in use without a count yet.{% else %} Every product in use has a count.{% endif %}{% else %}Count what is on the shelf and type it. From then on the page keeps the stock by itself.{% endif %}</div>
<a class=btn href="#s637stock" style="align-self:flex-start">{{'Count the shelf now' if not m.s1.done else 'Stock now'}}</a></div>
<div class="step {{'wait' if m.s2.n else 'ok'}}" data-step=2><div class=sl>STEP 2 · {{(m.s2.n ~ ' WAITING') if m.s2.n else 'NOTHING WAITING'}}</div><div class=sh>Purchases — Yuvika's dealer challans</div>
<ul style="margin:0;padding-left:18px">{% for p in m.s2.papers %}<li data-wait="{{p.id}}"><a href="{{href(p.id)}}">{{p.stamp}}</a> dealer challan {{dmy(p.day)[:5]}} — on the desk, lines not saved · <a href="#w{{p.id}}">fill it here</a></li>{% endfor %}{% for p in m.s2.photos %}<li data-wphoto="{{p.id}}"><a href="{{url_for('s635_month', ym=p.ym, photo=p.id)}}#s635edit">Yuvika's {{p.mlabel}} photo</a> — {{p.state}}</li>{% endfor %}{% if not m.s2.n %}<li>Every dealer challan on the desk has its lines saved.</li>{% endif %}</ul>
<div style="display:flex;gap:8px;flex-wrap:wrap"><a class=btn href="{{desk}}">Open on the desk</a><a class=btn href="{{url_for('s635_month', ym=m.ym)}}">Yuvika's month photo</a></div></div>
<div class="step {{'ok' if m.s3.on else 'wait'}}" id=s637card data-step=3><div class=sl>STEP 3 · {{'RUNNING' if m.s3.on else 'OFF FOR THE STAFF'}}</div><div class=sh>Used — Shavez's morning screen</div>
<div>{{'On.' if m.s3.on else 'Off for the staff — you see it first.'}} Each patient's procedure items are noted the next morning; you can correct them below, under each month.{% if m.s3.behind %} {{m.s3.behind}} patient slip{{'' if m.s3.behind == 1 else 's'}} still to fill.{% endif %}</div>
<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center"><a class=btn href="{{url_for('s637_morning')}}">Open Kal ke procedures</a><form method=post action="{{url_for('s637_switch')}}" style="margin:0"><input type=hidden name=back value="{{back}}"><input type=hidden name=to value="{{'off' if m.s3.on else 'on'}}"><button class="btn small">{{'Switch off' if m.s3.on else 'Switch on for Shavez'}}</button></form></div></div>
</div></section>
<section class=box id=s831fy aria-labelledby=s831fh><h3 id=s831fh>Expenses and revenue — financial year {{m.fy}}-{{'%02d' % ((m.fy + 1) % 100)}}</h3>
<div class=muted style="font-size:14px">Bought = Yuvika's dealer challans and bills of the month at your rates, each rupee once (home use, clinic equipment, OT and orthotics apart). Revenue = the patient slips of the month with a procedure, ILI apart from the other procedures. Open a month to see what was bought and each procedure done.</div>
{% if not m.book_ok %}<div class=red>The slip book could not be read just now — procedures and revenue show “—”.</div>{% endif %}
<div class="fy fyh"><span>Month</span><span class=r>Bought ₹</span><span class=r>Procedures</span><span class=r>ILI revenue ₹</span><span class=r>Other procedures ₹</span><span class=r>Revenue less bought ₹</span></div>
{% for x in m.months|reverse %}<details id="m{{x.ym}}" data-ym="{{x.ym}}"{{' open' if (x.ym == m.ym or x.waiting)}}><summary><span class=fy><span>{{x.short}}{% if x.wait %} <span style="font-weight:400;font-size:13px;color:#b45309">{{x.wait}}</span>{% endif %}</span><span class=r>{{n(x.bought)}}</span><span class=r>{{x.procs if x.procs is not none else '—'}}</span><span class=r>{{n(x.ili)}}</span><span class=r>{{n(x.other)}}</span><span class=r>{{n(x.less)}}</span></span></summary>
<div class=in>
<details class=sub open><summary>What was bought — dealer challans and bills <span class=muted style="font-weight:400">({{x.bwords}})</span></summary><div class=in style="overflow-x:auto">
{% if x.lines %}<form method=post action="{{url_for('s1133_rates')}}" class=s1133r><input type=hidden name=back value="ym={{x.ym}}"><table><tr><th>Dealer challan</th><th>Date</th><th>Item</th><th class=r>Qty</th><th class=r>Rate ₹</th><th class=r>Amount ₹</th></tr>
{% for l in x.lines %}<tr data-line="{{l.id}}"><td>{% if l.bid %}<a href="{{href(l.bid)}}">{{l.stamp}}</a>{% else %}from a photo{% endif %} {{l.vendor}}</td><td>{{dmy(l.when)[:5]}}</td><td>{{l.name}}{% if l.brand %} · {{l.brand}}{% endif %}</td><td class=r>{{q(l.qty)}} {{l.unit}}</td><td class=r><input class=rt name="r{{l.id}}" value="{{plain(l.eff)}}" inputmode=decimal placeholder="type rate" aria-label="Rate for {{l.name}}"></td><td class=r>{{n(l.amt)}}</td></tr>{% endfor %}</table>
<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:8px"><button class="btn small">Save the rates</button><span class=muted style="font-size:13px">A blank rate goes back to the one read from the paper.</span></div></form>{% endif %}
{% for p in x.waiting %}<details class=s1133w id="w{{p.id}}" data-waiting="{{p.id}}" open><summary><a href="{{href(p.id)}}">{{p.stamp}}</a> {{p.vendor}} · {{dmy(p.day)[:5]}} — <span class=amb>{% if p.panel and p.panel.nread %}{{p.panel.nread}} line{{'' if p.panel.nread == 1 else 's'}} read, not saved yet{% else %}nothing read yet, not saved{% endif %}</span></summary><div class=in style="overflow-x:auto">
{% if p.panel %}<form method=post action="{{url_for('s1133_paper')}}"><input type=hidden name=back value="ym={{x.ym}}"><input type=hidden name=bid value="{{p.id}}">
<table><tr><th>Product (your list)</th><th>Brand</th><th class=r>Qty</th><th>Unit</th><th class=r>Rate ₹</th><th>Goes to</th></tr>
{% for l in p.panel.lines %}<tr data-s1133line="{{l.no}}"><td>{% if l.hand %}<input name="l{{l.no}}_name" value="{{l.name}}" placeholder="what it is" aria-label="Line {{l.no}}: what it is" style="width:100%;margin-bottom:4px">{% else %}<input type=hidden name="l{{l.no}}_name" value="{{l.name}}">{% endif %}<select name="l{{l.no}}_item" aria-label="Product for line {{l.no}}"><option value="">— leave this line out —</option>{% for i in p.panel['items'] %}<option value="{{i.id}}"{{' selected' if l.item == i.id|string}}>{{i.name}}</option>{% endfor %}<option value="ask"{{' selected' if l.item == 'ask'}}>Not on my list — keep it waiting</option><option value="new">Add it to my list by this name</option><option value="free"{{' selected' if l.item == 'free'}}>Kept elsewhere (name only)</option></select>{% if l.name and not l.hand %}<div class=muted style="font-size:12px">read as “{{l.name}}”</div>{% endif %}</td><td><input name="l{{l.no}}_brand" value="{{l.brand}}" aria-label="Brand for line {{l.no}}" style="width:100px"></td><td class=r><input class=qty name="l{{l.no}}_qty" value="{{l.qty}}" inputmode=decimal aria-label="Quantity for line {{l.no}}"></td><td><input name="l{{l.no}}_unit" value="{{l.unit}}" aria-label="Unit for line {{l.no}}" style="width:70px"></td><td class=r><input class=rt name="l{{l.no}}_rate" value="{{l.rate}}" inputmode=decimal placeholder="type rate" aria-label="Rate for line {{l.no}}"></td><td><select name="l{{l.no}}_place" aria-label="Where line {{l.no}} goes">{% for k, w in places_list %}<option value="{{k}}"{{' selected' if l.place == k}}>{{w}}</option>{% endfor %}</select></td></tr>{% endfor %}
{% for no in p.panel.extra %}<tr class=s1133x data-s1133line="{{no}}"><td><input name="l{{no}}_name" placeholder="a line the reader missed — what it is" aria-label="Line {{no}}: what it is" style="width:100%;margin-bottom:4px"><select name="l{{no}}_item" aria-label="Product for line {{no}}"><option value="">— no line —</option>{% for i in p.panel['items'] %}<option value="{{i.id}}">{{i.name}}</option>{% endfor %}<option value="ask">Not on my list — keep it waiting</option><option value="new">Add it to my list by this name</option><option value="free">Kept elsewhere (name only)</option></select></td><td><input name="l{{no}}_brand" aria-label="Brand for line {{no}}" style="width:100px"></td><td class=r><input class=qty name="l{{no}}_qty" inputmode=decimal aria-label="Quantity for line {{no}}"></td><td><input name="l{{no}}_unit" aria-label="Unit for line {{no}}" style="width:70px"></td><td class=r><input class=rt name="l{{no}}_rate" inputmode=decimal placeholder="type rate" aria-label="Rate for line {{no}}"></td><td><select name="l{{no}}_place" aria-label="Where line {{no}} goes">{% for k, w in places_list %}<option value="{{k}}">{{w}}</option>{% endfor %}</select></td></tr>{% endfor %}
</table>
<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:8px"><button class=btn>Save this slip</button><span class=muted style="font-size:13px">Type the rate now if you know it — or leave it blank and the month bill fills it in.</span></div></form>
{% else %}<p class=red style="margin:0">This slip's lines could not be read just now — <a href="{{href(p.id)}}">open it on the desk</a>.</p>{% endif %}</div></details>{% endfor %}
{% if not (x.lines or x.waiting) %}<p class=muted style="margin:0">Nothing bought for the procedure room in {{x.label}}.</p>{% endif %}
{% if x.else_n %}<p class=muted style="margin:0">Kept elsewhere on these dealer challans: {{x.else_n}} line{{'' if x.else_n == 1 else 's'}}, {{rs(x.else_amt)}} (home use, clinic equipment, OT, orthotics) — not in Bought.</p>{% endif %}
</div></details>
{% if x.before %}<p class=muted style="margin:0">Procedures are counted from {{dmy(m.floor)}}, when the morning screen began; before that only what was bought is known.</p>
{% elif x.procs is none %}<p class=red style="margin:0">The slip book could not be read just now.</p>
{% else %}<details class=sub open><summary>Procedures done — {{x.procs}} <span class=muted style="font-weight:400">(each patient's items: correct or add, then save)</span></summary>
<form method=post action="{{url_for('s831_used')}}" class=in data-month="{{x.ym}}"><input type=hidden name=ym value="{{x.ym}}"><div style="overflow-x:auto"><table><tr><th>Date</th><th>Patient slip</th><th>Patient</th><th>Procedure</th><th class=r>Fee ₹</th><th>Items used</th></tr>
{% for s in x.slips %}{% set pre = 'u' ~ s.id ~ '_' %}<tr data-pslip="{{s.no}}" class="{{'' if s.saved else 'nf'}}"><td>{{dmy(s.day)[:5]}}</td><td>{{s.no}}</td><td>{{s.name}}{% if s.last4 %} <span class=muted>…{{s.last4}}</span>{% endif %}</td><td>{{s.procs|join(' + ')}}</td><td class=r>{{n(s.fee)}}</td><td>
{% if s.saved %}<div class=chg><input type=checkbox name=refs value="{{s.ref}}" class=fillref hidden aria-hidden=true tabindex=-1>{{ kit(s, pre) }}</div>{% else %}<details class="plain fill"><summary class=amb>not filled yet — fill here or leave for Shavez</summary><label style="font-size:13px;margin:4px 0;display:inline-flex;gap:6px;align-items:center"><input type=checkbox name=refs value="{{s.ref}}" class=fillref style="width:auto;margin:0"> save these items for this patient slip</label>{{ kit(s, pre) }}</details>{% endif %}
</td></tr>{% endfor %}
{% if not x.slips %}<tr><td colspan=6 class=muted>No patient slip with a procedure in {{x.label}}.</td></tr>{% endif %}</table></div>
{% if x.slips %}<button class=btn style="align-self:flex-start">Save the changes</button>{% endif %}
<div class=muted style="font-size:13px">Only the patient slips you change are saved; your change replaces Shavez's entry for that slip, and his stays in the record. Totals: ILI {{x.ili_n}} · {{rs(x.ili)}} · other procedures {{x.cast_n + x.other_n}} · {{rs(x.other)}}.{% if x.nahi %} {{x.nahi}} patient slip{{'' if x.nahi == 1 else 's'}} Docterz did not have (not done) left out.{% endif %}</div>
</form></details>{% endif %}
</div></details>{% endfor %}
<div class="fy fyt" id=s831year><span>Year so far</span><span class=r>{{n(m.year.bought)}}</span><span class=r>{{m.year.procs if m.year.procs is not none else '—'}}</span><span class=r>{{n(m.year.ili)}}</span><span class=r>{{n(m.year.other)}}</span><span class=r>{{n(m.year.less)}}</span></div>
<div class=muted style="font-size:13px">Procedures and revenue are counted from {{dmy(m.floor)}}, when the morning screen began; before that only what was bought is known.</div>
</section>
<section class=box id=s637stock aria-labelledby=s831stk><div style="display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px;align-items:baseline"><h3 id=s831stk>Stock now</h3><div class=muted style="font-size:14px">Stock = your count + bought since − used since</div></div>
<form method=post action="{{url_for('s637_count')}}" style="display:flex;flex-direction:column;gap:10px;margin:0"><input type=hidden name=back value="{{back}}">
<div style="overflow-x:auto"><table><tr><th>Product</th><th class=r>Your count</th><th class=r>+ Bought since</th><th class=r>− Used since</th><th class=r>Stock now</th><th class=r>Order when below</th><th>Day of the count</th></tr>
{% for s in m.stock %}<tr data-stock="{{s.id}}"><td>{{s.name}}{% if s.gloves %} <span class=muted style="font-size:13px">(box of {{m.gl.box_word}})</span>{% endif %}</td>
<td class=r><input class=qty name="c{{s.id}}" inputmode="{{'numeric' if s.gloves else 'decimal'}}" placeholder="{{s.ph}}" aria-label="Count of {{s.name}}"></td>
<td class=r>{{s.bought}}</td><td class=r>{{s.used}}</td><td class="r{{' red' if s.red}}">{{s.stock}}</td>
<td class=r><input type=hidden name="w{{s.id}}" value="{{s.reorder}}"><input class=qty name="o{{s.id}}" value="{{s.reorder}}" inputmode="{{'numeric' if s.gloves else 'decimal'}}" placeholder="set" aria-label="Order {{s.name}} when below"></td><td class=muted>{{s.day}}{% if s.last %} · {{s.last}}{% endif %}</td></tr>{% endfor %}</table></div>
<div style="display:flex;flex-wrap:wrap;gap:12px;align-items:center"><label style="margin:0">Day of the count <input name=day value="{{dmy(today_iso)}}" style="max-width:130px"></label><button class=btn>Save the counts</button></div></form>
<div class=muted style="font-size:14px;border-top:1px solid #e3e6ea;padding-top:10px" id=s831gloves>Gloves: <b>{{m.gl.cast}} pair{{'' if m.gl.cast == '1' else 's'}}</b> a cast or slab · <b>{{m.gl.ili}}</b> an ILI · box of <b>{{m.gl.box_word}}</b> <a href="#s634list" onclick="var d=document.getElementById('s634list');if(d){d.open=true;}">change</a></div></section>
<div style="display:flex;flex-direction:column;gap:10px"><div class=muted style="font-size:14px;padding-left:4px">More — folded until you need them</div>
<details id=s637match><summary>Month-end match — what was bought per 10 procedures</summary><div class=in>
<p style="margin:0">{{v.label}}: casts and slabs <b>{{v.done.cast}}</b> · injections (ILI) <b>{{v.done.ili}}</b> · other procedures <b>{{v.done.other}}</b> <span class=muted>(from Shavez's morning screen)</span></p>
{% if v.match %}<div style="overflow:auto"><table><tr><th>Product (counted at month end)</th><th class=r>Bought</th><th class=r>Per 10 procedures</th><th class=r>This financial year, per 10</th></tr>
{% for x in v.match %}<tr><td>{{x.name}}</td><td class=r>{{q(x.bought)}} {{x.unit}}</td><td class=r>{{'%.1f' % x.per10 if x.per10 is not none else '—'}}</td><td class=r>{{'%.1f' % x.fy10 if x.fy10 is not none else '—'}}</td></tr>{% endfor %}</table></div>
<p class=muted style="margin:0">A rough match: what was bought for every ten procedures done. A month far from the year's figure is worth a look.</p>{% else %}<p class=muted style="margin:0">Nothing counted at month end was bought in {{v.label}}.</p>{% endif %}</div></details>
<details id=s634slips><summary>Dealer challans and their rates — {{v.label}} ({{v.slips|length}})</summary><div class=in>
<p class=muted style="margin:0">Type or correct the rate on any line, then Save that dealer challan. A blank rate is “no rate yet”. The rate read from a printed bill shows in grey until you type your own.</p>
{% for s in v.slips %}<form method=post action="{{url_for('s634_rates')}}" class=s634slip data-slip="{{s.key}}" style="border:1px solid #dde3ea;border-radius:10px;padding:8px 12px;margin:0">
<input type=hidden name=back value="{{back}}"><div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px"><b>{{dmy(s.when)}} · {{s.vendor or 'supplier not read'}} · {% if s.src == 'paper' %}<a href="{{href(s.bid)}}">{{s.stamp}}</a>{% else %}from a photo only{% if s.note %} — {{s.note}}{% endif %}{% endif %}</b><span>{{rs(s.total)}}{% if s.norate %} <span class="badge amber">{{s.norate}} without a rate</span>{% endif %}</span></div>
<div style="overflow:auto"><table><tr><th>Product</th><th>Brand</th><th class=r>Qty</th><th>Place</th><th>Rate ₹</th><th class=r>Amount</th></tr>
{% for l in s.lines %}<tr><td>{{l.name}}{% if l.ask %} <span class="badge amber">not on your list</span>{% endif %}</td><td>{{l.brand}}</td><td class=r>{{q(l.qty)}} {{l.unit}}</td><td>{{l.place}}</td>
<td><input class=rt name="r{{l.id}}" value="{{plain(l.rate)}}" inputmode=decimal placeholder="{{plain(l.rate_read) if l.rate_read is not none else ''}}" aria-label="Rate of {{l.name}}"></td><td class=r>{{rs(l.amt) if l.amt is not none else '—'}}</td></tr>{% endfor %}</table></div>
<div style="display:flex;gap:8px;align-items:center;margin-top:6px"><button class=btn>Save the rates</button></div></form>
{% if s.src == 'photo' %}<form method=post action="{{url_for('s634_void')}}" style="margin:-4px 0 4px" onsubmit="return confirm('Void this dealer challan from a photo? It stays in the record, struck through, and counts nothing.')"><input type=hidden name=slip value="{{s.sid}}"><input type=hidden name=back value="{{back}}"><button class="btn small danger">Void this dealer challan from a photo</button></form>{% endif %}
{% endfor %}{% if not v.slips %}<p class=muted style="margin:0">None for {{v.label}}.</p>{% endif %}</div></details>
<details id=s635orders{{' open' if v.orders|selectattr('state', 'equalto', 'awaiting')|list}}><summary>Your orders and deliveries — {{v.label}}</summary><div class=in>
{% if v.orders or v.noorder %}<div style="overflow:auto"><table><tr><th>Your order</th><th>Day</th><th>What</th><th>Dealer challans against it</th><th>State</th></tr>
{% for o in v.orders %}<tr data-order="{{o.id}}"><td><a href="{{href(o.id)}}">{{o.stamp}}</a>{% if o.book %} <span class=muted>book {{o.book}}</span>{% endif %}</td><td>{{dmy(o.day)}}</td>
<td class=muted>{% for l in o.lines %}{{l.name}} {{q(l.qty)}}{{', ' if not loop.last}}{% else %}no lines yet{% endfor %}</td>
<td>{% for s in o.slips %}<a href="{{href(s.id)}}">{{s.stamp}}</a> <span class=muted>{{dmy(s.day)[:5]}}</span>{{' · ' if not loop.last}}{% else %}—{% endfor %}</td>
<td>{% if o.state == 'awaiting' %}<span class="badge amber">awaiting — {{o.age}} days</span>{% elif o.state == 'ordered' %}ordered{% if o.age is not none %} {{o.age}} day{{'' if o.age == 1 else 's'}} ago{% endif %}{% elif o.state == 'part' %}<span class="badge amber">part came</span>{% else %}delivered{% endif %}{% for x in o.diffs %}<div class=muted>{{x}}</div>{% endfor %}</td></tr>{% endfor %}
{% for s in v.noorder %}<tr data-noorder="{{s.id}}"><td><span class="badge amber">no order</span></td><td>{{dmy(s.day)}}</td><td colspan=3><a href="{{href(s.id)}}">{{s.stamp}}</a> — no order of yours is joined to this dealer challan. Join it on the desk, or leave it.</td></tr>{% endfor %}
</table></div>{% else %}<p class=muted style="margin:0">No order of yours for {{v.label}}. When your signed order page is sorted on the desk into Procedure room, choose “Dr Manoj's order”; the dealer challan that comes against it is joined to it there.</p>{% endif %}
<p class=muted style="margin:0">An order with no dealer challan after {{v.await}} days shows “awaiting” (change the days under Your product list and allowances).{% if v.floor %} Dealer challans scanned before {{dmy(v.floor[:10])}} are never called “no order”.{% endif %}</p></div></details>
<details id=s634add><summary>+ Add a dealer challan from a photo by hand</summary>
<form method=post action="{{url_for('s634_slip')}}" class=in><input type=hidden name=back value="{{back}}">
<div style="display:flex;flex-wrap:wrap;gap:8px;align-items:flex-end"><label style="margin:0">Date<input name=day placeholder="dd-mm-yyyy" style="max-width:130px" required></label>
<label style="margin:0">Supplier<input name=supplier value="{{supplier}}" style="max-width:200px"></label><label style="margin:0">Note<input name=note style="max-width:220px" placeholder="e.g. from the WhatsApp of 30-09"></label>
<label style="margin:0">Scanned as (if on the desk)<input name=paper placeholder="B-0007" style="max-width:110px"></label></div>
<div style="overflow:auto"><table><tr><th>Product</th><th>or what it is</th><th>Brand</th><th>Qty</th><th>Place</th><th>Rate ₹</th></tr>
{% for k in range(1, 9) %}<tr><td><select name="i{{k}}" style="max-width:220px"><option value="">—</option>{% for i in v.products if i.state != 'retired' %}<option value="{{i.id}}">{{i.name}}</option>{% endfor %}</select></td>
<td><input name="n{{k}}" style="max-width:170px"></td><td><input name="b{{k}}" style="max-width:110px"></td><td><input name="q{{k}}" inputmode=decimal style="max-width:70px"></td>
<td><select name="p{{k}}">{% for pk, pw in places_list %}<option value="{{pk}}">{{pw}}</option>{% endfor %}</select></td><td><input name="r{{k}}" inputmode=decimal style="max-width:90px"></td></tr>{% endfor %}</table></div>
<p class=muted style="margin:0">A Procedure room line takes a product from your list; a line kept elsewhere (home use, clinic equipment, OT, Sanjeevni) may be typed by its name. With “Scanned as”, the lines go onto that dealer challan instead (it must be in Procedure room on the desk).</p>
<button class="btn small" style="align-self:flex-start">Save the dealer challan</button></form></details>
<details id=s634list><summary>Your product list and allowances</summary><div class=in>
<form method=post action="{{url_for('s634_allow')}}" style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:0" id=s634allow><input type=hidden name=back value="{{back}}">
<b>Examination gloves:</b> <input name=cast value="{{allow['proc.gloves_cast']}}" inputmode=decimal style="max-width:50px" aria-label="Pairs a cast or slab"> pairs a cast or slab ·
<input name=ili value="{{allow['proc.gloves_ili']}}" inputmode=decimal style="max-width:50px" aria-label="Pairs an ILI"> pairs an ILI · a box holds <input name=box value="{{allow['proc.gloves_box']}}" inputmode=decimal style="max-width:60px" placeholder="50" aria-label="Pairs in a box"> pairs ·
<b>An order is late after</b> <input name=await value="{{allow['proc.await_days']}}" inputmode=decimal style="max-width:50px" aria-label="Days before an order is awaiting"> days
<button class="btn small">Save</button></form>
{% if v.asks %}<div id=s634asks><b>Waiting for your list</b> <span class=muted>— lines the desk marked “not on the list”. Add the product below; then sort the dealer challan again on the desk.</span>
<ul style="margin:4px 0 0">{% for d in v.asks %}<li>{{d.name}} · {{q(d.qty)}} {{d.unit}} · {% if d.stamp %}<a href="{{href(d.bill_id)}}">{{d.stamp}}</a>{% else %}from a photo {{dmy(d.when)}}{% endif %}</li>{% endfor %}</ul></div>{% endif %}
<form method=post action="{{url_for('s634_item')}}" style="display:flex;flex-wrap:wrap;gap:6px;align-items:flex-end;margin:0"><input type=hidden name=do value=add><input type=hidden name=back value="{{back}}">
<label style="margin:0">Product (what and size)<input name=name required style="max-width:220px"></label><label style="margin:0">Unit<input name=unit list=s634units value=piece style="max-width:90px"></label>
<label style="margin:0">Counted<select name=how>{% for k, w in hows %}<option value="{{k}}"{{' selected' if k == 'match'}}>{{w}}</option>{% endfor %}</select></label>
<label style="margin:0">Brands<input name=brands style="max-width:150px" placeholder="Gloster, Duracast"></label><label style="margin:0">Other spellings<input name=aliases style="max-width:200px"></label>
<label style="margin:0">Reorder below<input name=reorder inputmode=decimal style="max-width:70px"></label><button class="btn small">+ Add</button></form>
<datalist id=s634units>{% for u in units %}<option value="{{u}}">{% endfor %}</datalist>
{% for i in v.products %}<form method=post action="{{url_for('s634_item')}}" style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:0" class="{{'s634v' if i.state == 'retired'}}"><input type=hidden name=id value="{{i.id}}"><input type=hidden name=back value="{{back}}">
<input name=name value="{{i.name}}" style="max-width:220px" aria-label="Name"><input name=unit value="{{i.unit}}" list=s634units style="max-width:80px" aria-label="Unit">
<select name=how aria-label="Counted">{% for k, w in hows %}<option value="{{k}}"{{' selected' if k == i.how}}>{{w}}</option>{% endfor %}</select>
<input name=brands value="{{i.brands}}" style="max-width:150px" placeholder="brands" aria-label="Brands"><input name=aliases value="{{i.aliases}}" style="max-width:200px" placeholder="other spellings" aria-label="Other spellings">
<input name=reorder value="{{plain(i.reorder)}}" inputmode=decimal style="max-width:70px" placeholder="reorder" aria-label="Reorder below">
<button class="btn small" name=do value=edit>Save</button>
{% if i.state == 'active' %}<button class="btn small" name=do value=rare>Rarely used</button>{% endif %}{% if i.state != 'active' %}<button class="btn small" name=do value=restore>In use</button>{% endif %}
{% if i.state != 'retired' %}<button class="btn small" name=do value=retire>Retire</button>{% endif %}<span class=muted>{{states[i.state]}}</span></form>{% endfor %}
<p class=muted style="margin:0">A product with lines is never deleted — retire it. Other spellings help the desk pre-choose a product from what the reader made of the handwriting. The gloves' reorder level here is in boxes; in Stock now it is in pairs.</p></div></details>
</div>
</div>
<a href="#s831" class=s831top aria-label="Back to top">↑ Top</a>
<script>(function(){var IT={{m.items_json|safe}};
function fill(sel){if(sel.getAttribute('data-filled')){return;}var cur=sel.getAttribute('data-sel')||'';sel.innerHTML='';var o=document.createElement('option');o.value='';o.textContent='—';sel.appendChild(o);
IT.forEach(function(x){var p=document.createElement('option');p.value=String(x[0]);p.textContent=x[1];if(String(x[0])===cur){p.selected=true;}sel.appendChild(p);});sel.setAttribute('data-filled','1');}
document.querySelectorAll('#s831 details.plain').forEach(function(d){d.addEventListener('toggle',function(){if(d.open){d.querySelectorAll('select.s831add').forEach(fill);}});});
document.querySelectorAll('#s831 details.fill, #s831 div.chg').forEach(function(d){var cb=d.querySelector('input.fillref');d.addEventListener('change',function(e){if(cb&&e.target!==cb){cb.checked=true;}});});
})();</script>"""

MONTH_TPL = """<style>
#s635 details.card>summary{cursor:pointer;font-size:16px;font-weight:600}
#s635 table{border-collapse:collapse;width:100%}#s635 td,#s635 th{padding:6px;text-align:left;vertical-align:top}
#s635 tr+tr td{border-top:1px solid #eef1f4}#s635 .r{text-align:right}#s635 .warn{color:#8a4f00;font-weight:600}#s635 .okw{color:#0e5a45}
#s635 tr.flag td{background:#fff6e5}#s635 input.rt{max-width:90px;min-width:70px}#s635 .tot td{border-top:2px solid #1c1c1a;font-weight:600}
</style>
<div id=s635>
<h2 style="margin-bottom:4px">Month end — Yuvika, {{v.label}}</h2>
<p class=muted style="margin-top:0">Add the photos from Yuvika's WhatsApp. Each is read, matched to its scan and your order. Open a slip, correct anything, then Save — the rates go onto the lines. Staff never see this page.</p>
<div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:6px 0 10px"><a href="{{url_for('s634_page', ym=v.ym)}}">← Procedure room, {{v.label}}</a>
<form method=get action="{{url_for('s635_month')}}" style="display:inline-flex;gap:4px;align-items:center;margin:0"><input type=month name=ym value="{{v.ym}}" style="max-width:160px" aria-label="Month"><button class=btn>Show</button></form></div>
<form method=post action="{{url_for('s635_photos')}}" enctype="multipart/form-data" id=s635add style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 6px">
<input type=hidden name=ym value="{{v.ym}}"><label style="margin:0">Photos of {{v.label}} <input type=file name=photos multiple accept="image/jpeg,image/png,image/webp,application/pdf" required></label><button class=btn>Add photos</button></form>
<div class=muted id=s635count>{{v.n}} photo{{'' if v.n == 1 else 's'}} added · kept as this month's bill{% if v.reading %} · reading — this page refreshes by itself{% endif %}</div>
{% if v.tocheck %}<div id=s1138check style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:8px 0">{% for t in v.tocheck %}{% if t.saved %}<span data-s1138saved="{{t.id}}"><a href="{{url_for('s635_month', ym=v.ym, photo=t.id)}}#s635edit">Open the month bill{% if v.tocheck|length > 1 %} ({{t.name}}){% endif %}</a> <span class=okw>saved ✓</span></span>{% else %}<a class=btn href="{{url_for('s635_month', ym=v.ym, photo=t.id)}}#s635edit" data-s1138="{{t.id}}">Check and save this month's bill{% if v.tocheck|length > 1 %} ({{t.name}}){% endif %}</a>{% endif %}{% endfor %}</div>{% endif %}
<div style="overflow:auto;margin-top:8px"><table id=s635tab><tr><th>Slip</th><th>Scan</th><th>Your order</th><th>Quantities</th><th>Rates</th><th class=r>Amount</th></tr>
{% for r in v.rows %}<tr data-photo="{{r.id}}" class="{{'flag' if (not r.scan or r.qty or r.rates or r.later or r.noorder or r.same_as) and r.state=='read' or r.state in ('failed','stale')}}">
<td><a href="{{url_for('s635_month', ym=v.ym, photo=r.id)}}#s635edit">{{dmy(r.day)[:5] if r.day else 'date not read'}}</a> <a class=muted href="{{url_for('s635_photo', pid=r.id)}}" target=_blank rel=noopener>photo</a>{% if r.checked %} <span class=okw>checked</span>{% endif %}</td>
<td>{% if r.scan %}<a href="{{href(r.scan.id)}}">{{r.scan.stamp}}</a>{% elif r.later %}<span class=warn>scanned later as <a href="{{href(r.later.id)}}">{{r.later.stamp}}</a> — open and choose it</span>{% else %}<span class=warn>not scanned</span>{% endif %}{% if r.same_as %}<div class=warn>same scan as the photo of {{r.same_as}}{% if not r.count %} — counted once{% else %} — if it is the same slip sent twice, take one off{% endif %}</div>{% endif %}</td>
<td>{% if r.order %}<a href="{{href(r.order.id)}}">{{r.order.stamp}}</a>{% elif r.noorder %}<span class=warn>no order</span>{% else %}—{% endif %}</td>
<td>{% if r.state in ('waiting','reading') %}<span class=muted>reading…</span>{% elif r.state=='stale' %}<span class=warn>the reading stopped — open it and Read again</span>{% elif r.state=='failed' and not r.checked %}<span class=warn>{{r.error}}</span>{% elif r.qty %}{% for x in r.qty %}<div class=warn>{{x}}</div>{% endfor %}{% if r.checked %}<div class=muted>(as it was before your check)</div>{% endif %}{% elif r.scan %}<span class=okw>same</span>{% else %}<span class=muted>from the photo only</span>{% endif %}</td>
<td>{% if r.rates %}{% for x in r.rates %}<div class=warn>{{x}}</div>{% endfor %}{% elif r.state=='read' or r.checked %}<span class=okw>as before</span>{% else %}—{% endif %}</td>
<td class=r>{% if not r.count %}<span class=muted>counted above</span>{% else %}{{rs(r.amt) if r.amt is not none else '—'}}{% endif %}</td></tr>{% endfor %}
{% if not v.rows %}<tr><td colspan=6 class=muted>No photos for {{v.label}} yet.</td></tr>{% endif %}
<tr class=tot id=s635total><td colspan=5>To pay Yuvika for {{v.label}}</td><td class=r>{{rs(v.total)}}</td></tr></table></div>
{% if v.desk_only %}<p id=s635deskonly style="margin:8px 0"><b>On the desk, not in these photos:</b> {% for s in v.desk_only %}<a href="{{href(s.id)}}">{{s.stamp}}</a> <span class=muted>{{dmy(s.day)[:5]}}</span>{{' · ' if not loop.last}}{% endfor %}</p>{% endif %}
{% if e %}<details class=card open id=s635edit style="margin-top:12px"><summary>{{dmy(e.day) if e.day else 'Date not read'}} — the lines{% if e.rd %} as read{% endif %}</summary>
<p class=muted style="margin:6px 0"><a href="{{url_for('s635_photo', pid=e.p.id)}}" target=_blank rel=noopener>Open the photo</a> · {{e.p.orig_name}}{% if e.p.read_state=='failed' %} · <span class=warn>{{e.p.read_error}}</span>{% endif %}</p>
<form method=post action="{{url_for('s635_check')}}"><input type=hidden name=ym value="{{v.ym}}"><input type=hidden name=photo value="{{e.p.id}}">
<label style="margin:0 0 6px;display:block">Its scan <select name=scan id=s635scan data-base="{{url_for('s635_month', ym=v.ym, photo=e.p.id)}}">{% for c in e.near %}<option value="{{c.id}}"{{' selected' if e.scan and e.scan.id==c.id}}>{{c.stamp_no or c.id}} · {{dmy(c.pday)[:5]}}</option>{% endfor %}<option value=none{{' selected' if not e.scan}}>not scanned — keep it as a photo slip</option></select></label>
<label style="margin:0">Date <input name=day value="{{dmy(e.day) if e.day else ''}}" placeholder="dd-mm-yyyy" style="max-width:130px" required></label>
<div style="overflow:auto;margin-top:6px"><table><tr><th>Product</th><th>or what it is</th><th>Brand</th><th>Qty</th><th>Rate ₹</th><th>Place</th></tr>
{% for l in e.lines + [none, none, none] %}{% set k = loop.index %}<tr><td><input type=hidden name="l{{k}}" value="{{l.lid if l and l.lid else ''}}"><select name="i{{k}}" style="max-width:220px"><option value="">—</option>{% for i in e.products %}<option value="{{i.id}}"{{' selected' if l and l.item==i.id}}>{{i.name}}</option>{% endfor %}<option value=ask{{' selected' if l and l.item=='ask'}}>Not on your list yet</option></select></td>
<td><input name="n{{k}}" value="{{l.name if l else ''}}" style="max-width:170px"></td><td><input name="b{{k}}" value="{{l.brand if l else ''}}" style="max-width:100px"></td>
<td><input name="q{{k}}" value="{{plain(l.qty) if l and l.qty is not none else ''}}" inputmode=decimal style="max-width:64px">{% if l and l.hint %}<div class=warn style="font-size:12px">{{l.hint}}</div>{% endif %}</td>
<td><input class=rt name="r{{k}}" value="{{plain(l.rate) if l and l.rate is not none else ''}}" inputmode=decimal aria-label="Rate"></td>
<td><select name="p{{k}}">{% for pk, pw in places_list %}<option value="{{pk}}"{{' selected' if l and l.place==pk}}>{{pw}}</option>{% endfor %}</select></td></tr>{% endfor %}</table></div>
<p class=muted style="margin:4px 0">With a scan chosen, Save puts your rates on its lines; if you change a product, quantity, brand or place, or add or leave out a line, your lines replace the scan's (the old ones kept). Not scanned: Save keeps it as a photo slip.</p>
<button class=btn>Save</button></form>
<div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px">{% if e.p.read_state == 'failed' or e.stale %}<form method=post action="{{url_for('s635_read')}}" style="margin:0"><input type=hidden name=ym value="{{v.ym}}"><input type=hidden name=photo value="{{e.p.id}}"><button class="btn small">Read again</button></form>{% endif %}
<form method=post action="{{url_for('s635_remove')}}" style="margin:0" onsubmit="return confirm('Take this photo off the month? It stays on the server, struck through.')"><input type=hidden name=ym value="{{v.ym}}"><input type=hidden name=photo value="{{e.p.id}}"><button class="btn small danger">Take this photo off the month</button></form></div>
</details>{% endif %}
{% if v.removed %}<details class=card id=s635gone style="margin-top:10px"><summary>Taken off the month ({{v.removed|length}})</summary><div style="margin-top:6px">{% for g in v.removed %}<s>{{g.orig_name}}</s> <a class=muted href="{{url_for('s635_photo', pid=g.id)}}" target=_blank rel=noopener>photo</a>{{' · ' if not loop.last}}{% endfor %}</div></details>{% endif %}
</div>
{% if v.reading and not e %}<script>setTimeout(function(){location.reload();},15000);</script>{% endif %}
{% if e %}<script>(function(){var s=document.getElementById('s635scan');if(!s){return;}var K='s656rates{{e.p.id}}';
function q(n){return document.querySelector('[name="'+n+'"]');}
function key(k){var i=q('i'+k),n=q('n'+k),iv=i?i.value:'';if(iv&&iv!=='ask'){return 'i'+iv;}var t=n?n.value.trim().toLowerCase():'';return t?'n'+t:'';}
var cur='';try{cur=new URLSearchParams(location.search).get('scan')||'';}catch(x){cur='';}
var m=null;try{m=JSON.parse(sessionStorage.getItem(K)||'null');sessionStorage.removeItem(K);}catch(x){m=null;}
if(m&&m.t&&(Date.now()-m.t)<120000&&m.r&&m.s===cur){var c=0;document.querySelectorAll('#s635edit input.rt').forEach(function(r){var kk=key(r.name.slice(1));
var a=(kk&&Object.prototype.hasOwnProperty.call(m.r,kk))?m.r[kk]:null;if(a&&a.length){r.value=a.shift();c++;}});
if(c){var p=document.createElement('p');p.className='muted';p.id='s656kept';p.style.margin='4px 0';p.textContent='Your typed rates are kept on the lines of the same product ('+c+').';s.parentNode.parentNode.insertBefore(p,s.parentNode.nextSibling);}}
s.addEventListener('change',function(){var r={},n=0;document.querySelectorAll('#s635edit input.rt').forEach(function(x){if(x.value!==x.defaultValue&&x.value.trim()!==''){var kk=key(x.name.slice(1));if(kk){(r[kk]=r[kk]||[]).push(x.value.trim());n++;}}});
if(n){try{sessionStorage.setItem(K,JSON.stringify({t:Date.now(),s:s.value,r:r}));}catch(x){}}
location.href=s.getAttribute('data-base')+'&scan='+encodeURIComponent(s.value)+'#s635edit';});})();</script>{% endif %}"""


# S794 fold: MORNING_TPL's final text written once (its later edits folded in).
MORNING_TPL = """{% if v.s1362 %}<style>
#s637 .sc{background:#fff;border:1px solid #dedede;border-radius:10px;padding:12px 16px;margin:0 0 10px}
#s637 .sc h3{margin:0;font-size:17px}#s637 .ln{display:flex;flex-wrap:wrap;gap:10px 22px;align-items:center;font-size:15px;margin-top:8px}
#s637 .ln label{display:inline-flex;gap:6px;align-items:center;margin:0;font-weight:normal}#s637 .ln input[type=checkbox]{width:auto;margin:0}
#s637 .ln input.q{width:58px;min-height:40px;text-align:center;font-weight:600}#s637 .ln select{min-height:40px}
#s637 .skip{background:#ececE6;border:1px dashed #bdbdb5;border-radius:10px;padding:10px 16px;margin:0 0 10px;color:#4a4a45}
#s637 .ok{color:#0e5a45}#s637 .muted{color:#4a4a45}#s637 .dl{background:#F6F6F3;border-radius:8px;padding:4px 10px}
</style>
<div id=s637>
{% if v.only %}<h2 style="margin-bottom:4px">Items used — slip {{v.only}}</h2><p style="margin:0 0 8px"><a href="{{v.back or url_for('s637_morning', day=v.day)}}">‹ Back</a></p>
{% else %}<h2 style="margin-bottom:4px">Procedures of {{dmy(v.day)}}</h2>{% endif %}
{% if not v.ok %}<p class=muted>The slip book could not be read just now. Open it again in a little while.</p>
{% else %}
<p class=muted style="margin-top:0">{% if not v.only %}{% if v.arrived %}Slips also in Docterz: <b>{{v.todo|length}}</b> · not in Docterz (not done): <b>{{v.skipped|length}}</b>. {% else %}Docterz's report has not come yet — every procedure slip is shown. {% endif %}{% endif %}
Each slip is filled in from Dr Manoj's default for its procedure (or, where none is set, from the last time). Change only what was different for this patient.</p>
{% if v.behind and not v.only %}<p style="margin:0 0 10px">Earlier days: {% for b in v.behind %}<a href="{{url_for('s637_morning', day=b.day)}}">{{dmy(b.day)[:5]}} ({{b.n}})</a>{{' · ' if not loop.last}}{% endfor %}</p>{% endif %}
<form method=post action="{{url_for('s637_save')}}"><input type=hidden name=day value="{{v.day}}">
{% if v.only %}<input type=hidden name=only value="{{v.only}}"><input type=hidden name=back value="{{v.back}}">{% endif %}
{% for s in v.todo %}{% set pre = 'u' ~ s.ref.split(':')[1] ~ '_' %}<input type=hidden name=refs value="{{s.ref}}"><div class=sc data-slip="{{s.no}}">
<div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px;align-items:baseline"><h3>Slip {{s.no}} · {{s.procs|join(' + ')}}</h3><span class=muted style="font-size:13px">{{s.name}}{% if s.last4 %} · ID …{{s.last4}}{% endif %}</span></div>
{% if s.saved %}<div class=ok style="font-size:13px">Saved — {{s.saved.by_whom}}, {{s.saved.at[11:16]}}</div>{% elif s.dset %}<div class=muted style="font-size:13px">Filled in from the default.</div>{% endif %}
{% if s.kit or s.dlines %}<div class=ln>{% for l in s.kit %}{% set f = pre ~ l.key %}
{% if l.proc and (loop.first or s.kit[loop.index0 - 1].proc != l.proc) %}<span style="flex-basis:100%;font-weight:600;font-size:13px">{{l.proc}}</span>{% endif %}
{% if l.ask == 'size_qty' and l.sizes %}<label>{{l.item}}<select name="{{f}}_s" aria-label="Size"><option value="">—</option>{% for z in l.sizes %}<option value="{{z.size}}"{{' selected' if z.size == l.size}}>{{z.size}}</option>{% endfor %}</select>×<input class=q name="{{f}}_q" value="{{l.qty}}" inputmode=decimal aria-label="How many"></label>
{% elif l.ask == 'one_of' %}<label>{{l.item}}<select name="{{f}}_o"><option value="">—</option>{% for c in l.choices %}<option value="{{c.name}}"{{' selected' if c.name == l.choice}}>{{c.name}}</option>{% endfor %}</select></label>
{% elif l.du %}<label>{{l.item}}<input class=q name="{{f}}_a" value="{{l.dq}}" inputmode=decimal aria-label="How much"> {{l.du}}</label>
{% else %}<label><input type=checkbox name="{{f}}_c" value=1{{' checked' if l.on}}> {{l.item}}</label>{% endif %}
{% endfor %}
{% for d in s.dlines %}{% if d.proc and (loop.first or s.dlines[loop.index0 - 1].proc != d.proc) %}<span style="flex-basis:100%;font-weight:600;font-size:13px">{{d.proc}}</span>{% endif %}<label class=dl>{{d.name}}<input class=q name="{{pre}}{{d.key}}_q" value="{{d.qty}}" inputmode=decimal aria-label="How much" placeholder="{{'0' if d.only else ''}}"> {{d.unit}}{% if d.only %} <span class=muted style="font-size:12px">(only when used)</span>{% endif %}</label>{% endfor %}
</div>{% else %}<div class=muted style="font-size:14px;margin-top:6px">No set items for this procedure.</div>{% endif %}
<details style="margin-top:6px"><summary style="font-size:14px;cursor:pointer">+ Add an item</summary><div class=ln>{% for k in range(1, 4) %}{% set a = s.added[k-1] if s.added|length >= k else none %}
<label><select name="{{pre}}a{{k}}_i"><option value="">—</option>{% for i in v.products %}<option value="{{i.id}}"{{' selected' if a and a.item_id == i.id}}>{{i.name}}</option>{% endfor %}</select>×<input class=q name="{{pre}}a{{k}}_q" value="{{plain(a.qty) if a else ''}}" inputmode=decimal aria-label="How many"></label>{% endfor %}</div></details>
{% if s.gloves %}<div class=muted style="font-size:13px;margin-top:6px">Gloves: {{plain(s.gloves)}} pair{{'' if s.gloves == 1 else 's'}} added by themselves (Dr Manoj's rule)</div>{% endif %}
</div>{% endfor %}
{% for s in v.skipped %}<div class=skip>Slip {{s.no}} · {{s.procs|join(' + ')}} — not in Docterz, so taken as not done. Nothing to do.</div>{% endfor %}
{% if not v.todo and not v.skipped %}<p class=muted>No procedure slip on this day.</p>{% endif %}
{% if v.todo %}<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px"><span class=muted style="font-size:13px">What you did not change is saved as it is. One Save.</span><button class=btn style="padding:12px 28px;font-size:16px">Save</button></div>{% endif %}
</form>{% endif %}
</div>{% else %}<style>
#s637 .sc{background:#fff;border:1px solid #dedede;border-radius:10px;padding:12px 16px;margin:0 0 10px}
#s637 .sc h3{margin:0;font-size:16px}#s637 .ln{display:flex;flex-wrap:wrap;gap:10px 22px;align-items:center;font-size:14px;margin-top:8px}
#s637 .ln label{display:inline-flex;gap:6px;align-items:center;margin:0;font-weight:normal}#s637 .ln input[type=checkbox]{width:auto;margin:0}
#s637 .ln input.q{width:52px}#s637 .skip{background:#ececE6;border:1px dashed #bdbdb5;border-radius:10px;padding:10px 16px;margin:0 0 10px;color:#4a4a45}
#s637 .ok{color:#0e5a45}#s637 .muted{color:#4a4a45}
</style>
<div id=s637>
{% if owner and not v.on %}<div class=look style="margin-bottom:10px;background:#fff6e5;border:1px solid #ebd3a6;border-radius:10px;padding:8px 14px">Off for the staff — you are seeing it first. Switch it on from your Procedure room page.</div>{% endif %}
<h2 style="margin-bottom:4px">{% if v.only %}Saamaan — slip {{v.only}}{% else %}Kal ke procedures{% endif %} — {{dmy(v.day)}}, {{v.wd}}</h2>{% if v.only %}<p style="margin:0 0 8px"><a href="{{v.back or url_for('s637_morning', day=v.day)}}">‹ Wapas</a></p>{% endif %}
{% if not v.ok %}<p class=muted>Slip book abhi padh nahi paaye. Thodi der baad khol kar dekhein.</p>
{% else %}
<p class=muted style="margin-top:0">{% if v.arrived %}Slips jo Docterz mein bhi hain: <b>{{v.todo|length}}</b> · Slip jo Docterz mein nahi (nahi hua): <b>{{v.skipped|length}}</b>.{% else %}Docterz ki report abhi nahi aayi — saare procedure slips dikh rahe hain.{% endif %}
Har procedure ka saamaan pichhli baar jaisa bhara hai — Awdhesh ki copy se milaa kar jahan alag ho wahan badlein.</p>
{% if v.behind %}<p style="margin:0 0 10px">Baaki din: {% for b in v.behind %}<a href="{{url_for('s637_morning', day=b.day)}}">{{dmy(b.day)[:5]}} ({{b.n}})</a>{{' · ' if not loop.last}}{% endfor %}</p>{% endif %}
<form method=post action="{{url_for('s637_save')}}"><input type=hidden name=day value="{{v.day}}">{% if v.only %}<input type=hidden name=only value="{{v.only}}"><input type=hidden name=back value="{{v.back}}">{% endif %}
{% for s in v.todo %}{% set pre = 'u' ~ s.ref.split(':')[1] ~ '_' %}<input type=hidden name=refs value="{{s.ref}}"><div class=sc data-slip="{{s.no}}">
<div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px;align-items:baseline"><h3>Slip {{s.no}} · {{s.procs|join(' + ')}}</h3><span class=muted style="font-size:13px">{{s.name}}{% if s.last4 %} · ID …{{s.last4}}{% endif %}</span></div>
{% if s.saved %}<div class=ok style="font-size:13px">Save ho chuka — {{s.saved.by_whom}}, {{s.saved.at[11:16]}}</div>{% endif %}
{% if s.kit %}<div class=ln>{% for l in s.kit %}{% set f = pre ~ l.key %}
{% if l.proc and (loop.first or s.kit[loop.index0 - 1].proc != l.proc) %}<span style="flex-basis:100%;font-weight:600;font-size:13px">{{l.proc}}</span>{% endif %}
{% if l.ask == 'size_qty' and l.sizes %}<label>{{l.item}}<select name="{{f}}_s" aria-label="Size"><option value="">—</option>{% for z in l.sizes %}<option value="{{z.size}}"{{' selected' if z.size == l.size}}>{{z.size}}</option>{% endfor %}</select>×<input class=q name="{{f}}_q" value="{{l.qty}}" inputmode=decimal aria-label="Kitne"></label>
{% elif l.ask == 'one_of' %}<label>{{l.item}}<select name="{{f}}_o"><option value="">—</option>{% for c in l.choices %}<option value="{{c.name}}"{{' selected' if c.name == l.choice}}>{{c.name}}</option>{% endfor %}</select></label>
{% else %}<label><input type=checkbox name="{{f}}_c" value=1{{' checked' if l.on}}> {{l.item}}</label>{% endif %}
{% endfor %}</div>{% else %}<div class=muted style="font-size:14px;margin-top:6px">Is procedure ka koi tay saamaan nahi.</div>{% endif %}
<details style="margin-top:6px"><summary style="font-size:13px;cursor:pointer">+ Saamaan jodein</summary><div class=ln>{% for k in range(1, 4) %}{% set a = s.added[k-1] if s.added|length >= k else none %}
<label><select name="{{pre}}a{{k}}_i"><option value="">—</option>{% for i in v.products %}<option value="{{i.id}}"{{' selected' if a and a.item_id == i.id}}>{{i.name}}</option>{% endfor %}</select>×<input class=q name="{{pre}}a{{k}}_q" value="{{plain(a.qty) if a else ''}}" inputmode=decimal aria-label="Kitne"></label>{% endfor %}</div></details>
{% if s.gloves %}<div class=muted style="font-size:13px;margin-top:6px">Gloves: {{plain(s.gloves)}} joda — apne aap (Sir ka niyam)</div>{% endif %}
</div>{% endfor %}
{% for s in v.skipped %}<div class=skip>Slip {{s.no}} · {{s.procs|join(' + ')}} — Docterz mein nahi hai, isliye nahi hua maana. Kuch karna nahi.</div>{% endfor %}
{% if not v.todo and not v.skipped %}<p class=muted>Is din koi procedure slip nahi.</p>{% endif %}
{% if v.todo %}<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px"><span class=muted style="font-size:13px">Jo badla nahi, woh waisa hi save hoga. Ek baar Save — bas.</span><button class=btn style="padding:12px 28px;font-size:16px">Save</button></div>{% endif %}
</form>{% endif %}
</div>{% endif %}"""


def _href(bid):
    try:
        return AR._s559_paper_href(bid)
    except Exception:                                                # noqa: BLE001
        return url_for("bill_view", bid=bid)


def _back():
    b = request.values.get("back") or ""
    return b if re.fullmatch(r"(ym=\d{4}-\d{2}|fy=\d{4})?", b) else ""


def _go(back, anchor=""):
    u = url_for("s634_page")
    if back.startswith("ym="):
        u = url_for("s634_page", ym=back[3:])
    elif back.startswith("fy="):
        u = url_for("s634_page", fy=int(back[3:]))
    return redirect(u + anchor)


def page_view():
    """S831: his simplified page (D982) -- the month picker, the tiles, Start here, the financial year (X-ray page style), Stock now
    and the rest folded. ?fy=YYYY (an older link) opens that financial year at its last month."""
    db = AR.get_db()
    ym, fy = request.args.get("ym") or None, request.args.get("fy") or None
    if ym and not (re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", ym)):
        ym = None
    if not ym and fy and str(fy).isdigit() and 2020 <= int(fy) <= _today().year:
        ym = min(fy_months(int(fy))[-1], _ym())
    back = ("ym=%s" % ym) if ym else ""
    m = page_model(db, ym or _ym())
    allow = {k: (_setting(db, k, d) or "") for k, d in ALLOW}
    desk = url_for("s551_desk") if "s551_desk" in AR.app.view_functions else url_for("bills_list")
    return AR.page(PAGE_TPL, m=m, v=m["v"], this_ym=_ym(), today_iso=_today().isoformat(), rs=rs, n=_n, pairs=pairs_word,
                   q=lambda x: _plain(x) if x is not None else "—", plain=_plain, dmy=_dmy, href=_href, desk=desk,
                   places=PLACE_WORD, places_list=PLACES, hows=HOW, states=STATE_WORD, units=UNITS, allow=allow, back=back, supplier=SUPPLIER,
                   flow=AR._flow("Procedure room", url_for("s551_month") if "s551_month" in AR.app.view_functions else url_for("bills_list")))

def item_post():
    db = AR.get_db()
    f = request.form
    do = (f.get("do") or "").strip()
    back = _back()
    try:
        if do == "add":
            iid, made = add_item(db, f.get("name"), f.get("unit"), f.get("how"), "active", f.get("brands"), f.get("aliases"), _num(f.get("reorder")))
            db.commit()
            flash(("Added to the list: %s." if made else "%s is already on the list.") % _clean(f.get("name"), 120))
            return _go(back, "#s634list")
        iid = int(f.get("id") or 0)
        it = next((i for i in item_rows(db) if i["id"] == iid), None)
        if it is None:
            flash("That product is not on the list.")
            return _go(back, "#s634list")
        if do == "edit":
            name = _clean(f.get("name"), 120)
            if not name:
                raise ValueError("Type the product's name.")
            if any(norm(i["name"]) == norm(name) and i["id"] != iid for i in item_rows(db)):
                raise ValueError("%s is already on the list." % name)
            new = {"name": name, "unit": _clean(f.get("unit"), 30) or "piece", "how": f.get("how") if f.get("how") in HOW_WORD else it["how"],
                   "brands": _clean(f.get("brands"), 200), "aliases": _clean(f.get("aliases"), 400), "reorder": _num(f.get("reorder"))}
            ch = {k: v for k, v in new.items() if v != it[k]}
            if ch:
                db.execute("UPDATE proc_item SET %s WHERE id=?" % ",".join("%s=?" % k for k in ch), tuple(ch.values()) + (iid,))
                _audit(db, "proc_item_changed", {"id": iid, "from": {k: it[k] for k in ch}, "to": ch})
            msg = ("Saved: %s." % name) if ch else ("Unchanged: %s." % name)
        elif do in ("rare", "retire", "restore"):
            st = {"rare": "rare", "retire": "retired", "restore": "active"}[do]
            db.execute("UPDATE proc_item SET state=? WHERE id=?", (st, iid))
            _audit(db, "proc_item_state", {"id": iid, "from": it["state"], "to": st})
            msg = {"rare": "%s: marked rarely used.", "retired": "%s: retired (its lines stay).", "active": "%s: in use again."}[st] % it["name"]
        else:
            abort(400)
        db.commit()
    except ValueError as e:
        db.rollback()
        msg = str(e)
    flash(msg)
    return _go(back, "#s634list")


def slip_post():
    db = AR.get_db()
    f = request.form
    back = _back()
    lines = [{"item": f.get("i%d" % k), "name": f.get("n%d" % k), "brand": f.get("b%d" % k), "qty": f.get("q%d" % k),
              "place": f.get("p%d" % k), "rate": f.get("r%d" % k)} for k in range(1, 21)]
    try:
        msg = add_slip(db, f.get("day"), f.get("supplier"), f.get("note"), lines, f.get("paper") or "")
        msg = msg.replace("Slip of ", "Dealer challan of ", 1)                  # S831: Yuvika's papers are dealer challans on his page
        db.commit()
    except ValueError as e:
        db.rollback()
        msg = str(e) + " Nothing was saved."
    flash(msg)
    return _go(back, "#s634slips")


def rates_post():
    db = AR.get_db()
    back = _back()
    got, bad = {}, []
    for k, v in request.form.items():
        if k.startswith("r") and k[1:].isdigit():
            s = str(v).strip()
            n = _num(s) if s else None
            if s and (n is None or n < 0):
                bad.append(s)
            else:
                got[int(k[1:])] = n
    if bad:
        flash("The rate “%s” is not a number. Nothing was saved." % bad[0][:20])
        return _go(back, "#s634slips")
    n = set_rates(db, got)
    db.commit()
    flash(("Rates saved (%d line%s)." % (n, "" if n == 1 else "s")) if n else "No rate changed.")
    return _go(back, "#s634slips")


def void_post():
    db = AR.get_db()
    back = _back()
    try:
        sid = int(request.form.get("slip") or 0)
    except ValueError:
        sid = 0
    n = void_slip(db, sid)
    db.commit()
    flash("Dealer challan from a photo voided — kept in the record, it counts nothing." if n else "That dealer challan was not found or is already voided — nothing changed.")
    return _go(back, "#s634slips")


def allow_post():
    db = AR.get_db()
    back = _back()
    vals = {"proc.gloves_cast": request.form.get("cast"), "proc.gloves_ili": request.form.get("ili"), "proc.gloves_box": request.form.get("box")}
    if "await" in request.form:                                       # S635
        vals[AWAIT_KEY] = request.form.get("await")
    for k, v in vals.items():
        s = str(v or "").strip()
        if s and (_num(s) is None or _num(s) < 0):
            flash("“%s” is not a number. Nothing was saved." % s[:20])
            return _go(back, "#s634list")
    ch = {}
    for k, v in vals.items():
        s = _plain(_num(v)) if str(v or "").strip() else ""
        old = _setting(db, k, None)
        if (old or "") != s:
            db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (k, s))
            ch[k] = {"from": old, "to": s}
    if ch:
        _audit(db, "proc_allowances", ch)
    db.commit()
    flash("Allowances saved." if ch else "Allowances unchanged.")
    return _go(back, "#s634list")


# ---------------------------------------------------------------------------------------------- S635: the month end's doors (his only)
def _ym_arg(v):
    return v if (v and re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", v)) else _ym()


def _to_month(ym, pid=None, scan=None, anchor=""):
    kw = {"ym": ym}
    if pid:
        kw["photo"] = pid
    if scan:
        kw["scan"] = scan
    return redirect(url_for("s635_month", **kw) + anchor)


# S794 fold: this was month_page(), bound once under the name the step after it calls
def _s1137_month_page_before():
    db = AR.get_db()
    ym = _ym_arg(request.args.get("ym"))
    v = month_view(db, ym)
    e = None
    pid = request.args.get("photo") or ""
    if pid.isdigit():
        p = _photo(db, int(pid))
        if p and not p["voided_at"] and p["ym"] == ym:
            e = photo_editor(db, p, request.args.get("scan"))
    return AR.page(MONTH_TPL, v=v, e=e, rs=rs, plain=_plain, dmy=_dmy, href=_href, places_list=PLACES,
                   flow=AR._flow("Month end", url_for("s634_page")))


def photos_post():
    db = AR.get_db()
    ym = _ym_arg(request.form.get("ym"))
    try:
        ids, words = add_photos(db, ym, request.files.getlist("photos"))
        db.commit()
    except OSError as ex:
        db.rollback()
        flash("The photos could not be kept (%s). Nothing was added." % type(ex).__name__)
        return _to_month(ym)
    start_reading(ids)
    flash(" ".join((["%d photo%s added — reading now." % (len(ids), "" if len(ids) == 1 else "s")] if ids else []) + words) or "No photo chosen.")
    return _to_month(ym)


def photo_file(pid):
    db = AR.get_db()
    p = _photo(db, pid)
    if p is None or not re.fullmatch(r"proc_\d{4}-\d{2}_[0-9a-f]{12}\.(jpg|jpeg|png|webp|pdf)", p["stored"] or ""):
        abort(404)
    path = os.path.join(_upload_dir(), p["stored"])
    if not os.path.isfile(path):
        abort(404)
    ext = p["stored"].rsplit(".", 1)[-1]
    mt = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp", "pdf": "application/pdf"}[ext]
    return send_file(path, mimetype=mt, download_name=p["orig_name"] or p["stored"])


def check_post():
    db = AR.get_db()
    f = request.form
    ym = _ym_arg(f.get("ym"))
    try:
        pid = int(f.get("photo") or 0)
    except ValueError:
        pid = 0
    scan = (f.get("scan") or "none").strip()
    lines = [{"lid": f.get("l%d" % k), "item": f.get("i%d" % k), "name": f.get("n%d" % k), "brand": f.get("b%d" % k), "qty": f.get("q%d" % k),
              "rate": f.get("r%d" % k), "place": f.get("p%d" % k)} for k in range(1, 61)]
    try:
        msg = check_photo(db, pid, f.get("day"), scan, lines)
        db.commit()
    except ValueError as e:
        db.rollback()
        flash(str(e) + " Nothing was saved.")
        return _to_month(ym, pid, scan, "#s635edit")
    flash(msg)
    return _to_month(ym, anchor="#s635tab")


def remove_post():
    db = AR.get_db()
    ym = _ym_arg(request.form.get("ym"))
    try:
        pid = int(request.form.get("photo") or 0)
    except ValueError:
        pid = 0
    msg = remove_photo(db, pid)
    db.commit()
    flash(msg)
    return _to_month(ym)


def read_post():
    db = AR.get_db()
    ym = _ym_arg(request.form.get("ym"))
    try:
        pid = int(request.form.get("photo") or 0)
    except ValueError:
        pid = 0
    n = db.execute("UPDATE proc_photo SET read_state='waiting', read_error='', read_at=? WHERE id=? AND voided_at=''", (_now(), pid)).rowcount
    db.commit()
    if n:
        start_reading([pid])
    flash("Reading it again." if n else "That photo was not found — nothing changed.")
    return _to_month(ym, pid if n else None, anchor="#s635edit")


def floor_step(db_path, out=print):
    """The installer's data step: the moment from which a slip with no order is called "no order" (UTC, as bills.created_at),
    once; a second run writes nothing. Returns 0."""
    con = sqlite3.connect(db_path, timeout=30)
    try:
        ensure(con)
        have = _setting(con, ORDERS_FROM_KEY, None)
        if have:
            out("floor: already set (%s = %s) -- nothing written" % (ORDERS_FROM_KEY, have))
            return 0
        at = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (ORDERS_FROM_KEY, at))
        try:
            con.execute("INSERT INTO desk_audit(at, who, action, detail) VALUES(?,?,?,?)",
                        (at, "installer S635", "procroom_orders_from_s635", json.dumps({"from_utc": at})))
        except sqlite3.Error:
            pass
        con.commit()
        out("floor: %s set to %s (UTC) -- slips scanned from now on are checked for an order" % (ORDERS_FROM_KEY, at))
        return 0
    finally:
        con.close()


# ---------------------------------------------------------------------------------------------- S637: the morning screen's doors
# S794 fold: this was _day_arg(), bound once under the name the step after it calls
def _s1236_day_arg_was(v):
    d = _iso_day(v) if v else None
    if d:
        dd = datetime.date.fromisoformat(d)
        if ((_today() - dd).days > 60 and d < morning_from(AR.get_db())) or dd > _today():   # S648: back to the floor too
            d = None
    return d or (_today() - datetime.timedelta(days=1)).isoformat()


def _staff_gate():
    """The owner always (he sees it first); the staff only when he has switched it on."""
    if _role() == "owner":
        return None
    if not morning_on(AR.get_db()):
        return AR.page("<h2>Kal ke procedures</h2><p class=muted>Yeh screen abhi band hai — Sir chaalu karenge.</p>",
                       flow=AR._flow("Kal ke procedures", url_for("s551_desk") if "s551_desk" in AR.app.view_functions else url_for("bills_list")))
    return None


# S794 fold: this was morning_page(), bound once under the name the step after it calls
def _s1236_page_was():
    gate = _staff_gate()
    if gate is not None:
        return gate
    db = AR.get_db()
    v = morning_view(db, _day_arg(request.args.get("day") or _s913_first_open(db)))   # S913: the oldest waiting day
    return AR.page(MORNING_TPL, v=v, owner=_role() == "owner", dmy=_dmy, plain=_plain,
                   flow=AR._flow("Kal ke procedures", url_for("s551_desk") if "s551_desk" in AR.app.view_functions else url_for("bills_list")))


# S794 fold: this was morning_save(), bound once under the name the step after it calls
def _s1236_save_was():
    gate = _staff_gate()
    if gate is not None:
        return gate
    db = AR.get_db()
    day = _day_arg(request.form.get("day"))
    go = day
    try:
        msg = save_morning(db, day, request.form)
        db.commit()
        go, tail = _s913_next(db, day)                    # S913: a finished day goes on to the next one still waiting
        msg += tail
    except ValueError as e:
        db.rollback()
        msg = str(e) + " Kuch save nahi hua."
    flash(msg)
    return redirect(url_for("s637_morning", day=go))


def _s913_first_open(db):
    """S913: the oldest day Kal ke procedures still waits on, or None (then the screen opens yesterday, as before)."""
    try:
        od = open_days(db)
    except Exception:                                            # noqa: BLE001
        od = None
    return od[0]["day"] if od else None


def _s913_next(db, day):
    """S913: after a Save -- (the day to show, the words to add). The same day while it still has slips waiting; else the
    oldest other day waiting; else the same day with 'Sab din poore'. An unreadable list keeps the same day and adds nothing."""
    try:
        od = open_days(db)
    except Exception:                                            # noqa: BLE001
        od = None
    if od is None:
        return day, ""
    if any(o["day"] == day for o in od):
        return day, ""
    if od:
        n = sum(o["n"] for o in od)
        return od[0]["day"], " Yeh din poora. Ab %s ke procedures bharein (%d baaki)." % (_dmy(od[0]["day"])[:5], n)
    return day, " Yeh din poora -- sab din poore ho gaye."


def _open_json(body, code=200):
    r = jsonify(body)
    r.status_code = code
    r.headers["Cache-Control"] = "no-store"
    return r


def open_door():
    """S648: GET /procroom/morning/api/open -- read only. The signed-in login's count of what waits on Kal ke procedures, for the
    parent's Aaj ka kaam line: the owner always; a manager (Shavez) only while the screen is switched on for the staff. A signed-out
    call, a refused login, the screen switched off for the staff, or the slip book unreadable answer WITHOUT an open field."""
    try:
        u = AR.current_user()
    except Exception:                                                # noqa: BLE001
        u = None
    if not u:
        return _open_json({"ok": False, "why": "signed out"}, 401)
    role = u["role"] or ""
    if role not in ("owner", "manager"):
        return _open_json({"ok": False, "why": "refused"}, 403)
    db = AR.get_db()
    if role != "owner" and not morning_on(db):
        return _open_json({"ok": False, "why": "off for the staff"})
    od = open_days(db)
    if od is None:
        return _open_json({"ok": False, "why": "slip book not read"}, 503)
    n, m = len(od), sum(x["n"] for x in od)
    text = ("Kal ke procedures: %d din baaki (%d parchi)" % (n, m)) if n else "Kal ke procedures: koi din baaki nahi"
    return _open_json({"ok": True, "open": n, "slips": m, "text": text, "from": morning_from(db)})


def switch_post():
    db = AR.get_db()
    to = "on" if request.form.get("to") == "on" else "off"
    old = _setting(db, MORNING_KEY, "")
    if (old or "") != to:
        db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (MORNING_KEY, to))
        _audit(db, "proc_morning_switch", {"from": old, "to": to})
        db.commit()
    flash("Shavez's morning screen is %s." % ("on — it is in his menu as “Kal ke procedures”" if to == "on" else "off for the staff"))
    return _go(_back(), "#s637card")


def count_post():
    """His shelf counts and his reorder levels, from Stock now, in one Save. Gloves are typed in WHOLE PAIRS (never a decimal) and
    kept in boxes of his box size (proc.gloves_box pairs); every other product in its own unit. A blank count is no count; a blank
    reorder level clears it."""
    db = AR.get_db()
    items = {i["id"]: i for i in item_rows(db)}
    box = _box(db)
    counts, reos, bad = {}, {}, []
    for k, v in request.form.items():
        if not (k[:1] in ("c", "o") and k[1:].isdigit() and int(k[1:]) in items):
            continue
        s = str(v).strip()
        if k[0] == "c" and not s:
            continue
        it = items[int(k[1:])]
        if k[0] == "o" and _is_gloves(it) and not box:
            continue                                                 # shown blank without a box size: never cleared by that blank
        if k[0] == "o" and s == str(request.form.get("w" + k[1:], "\x00")).strip():
            continue                                                 # the level as shown, untouched: never rewritten by its rounding
        n = _num(s) if s else None
        if s and (n is None or n < 0):
            bad.append("“%s” is not a number." % s[:20])
            continue
        if n is not None and _is_gloves(it):
            if n != int(n):
                bad.append("Gloves are counted in whole pairs — “%s” is not a whole number." % s[:20])
                continue
            if not box:
                bad.append("Set how many pairs a box of gloves holds first (Your product list and allowances).")
                continue
            n = n / box
        (counts if k[0] == "c" else reos)[it["id"]] = n
    if bad:
        flash(bad[0] + " Nothing was saved.")
        return _go(_back(), "#s637stock")
    try:
        n = save_counts(db, request.form.get("day"), counts) if counts else 0
        r = 0
        for iid, val in reos.items():
            old = items[iid]["reorder"]
            if (old is None and val is None) or (old is not None and val is not None and round(old, 6) == round(val, 6)):
                continue
            db.execute("UPDATE proc_item SET reorder=? WHERE id=?", (val, iid))
            _audit(db, "proc_reorder", {"id": iid, "from": old, "to": val})
            r += 1
        db.commit()
        words = []
        if n:
            words.append("Counts saved (%d product%s)." % (n, "" if n == 1 else "s"))
        if r:
            words.append("Reorder levels saved (%d)." % r)
        flash(" ".join(words) or "No count typed and no reorder level changed.")
    except ValueError as e:
        db.rollback()
        flash(str(e) + " Nothing was saved.")
    return _go(_back(), "#s637stock")


def used_post():
    """S831: his one Save of a month's procedures (his page's Expenses and revenue, inside a month) -- through the morning screen's
    own save, day by day (save_month)."""
    db = AR.get_db()
    ym = request.form.get("ym") or ""
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", ym):
        ym = _ym()
    try:
        msg = save_month(db, ym, request.form)
        db.commit()
    except ValueError as e:
        db.rollback()
        msg = str(e) + " Nothing was saved."
    flash(msg)
    return redirect(url_for("s634_page", ym=ym) + "#m" + ym)

# S794 fold: this was menu_items(), bound once under the name the step after it calls
def _s1362_menu_was(role):
    """For the scan app's one menu (asset_register._s559_items): the owner's Procedure room page; S637: "Kal ke procedures" for the
    owner always and for a manager (Shavez) once the owner has switched it on."""
    out = []
    try:
        if role == "owner":
            out.append(("s634_page", "Procedure room", url_for("s634_page")))
            out.append(("s637_morning", "Kal ke procedures", url_for("s637_morning")))
        elif role == "manager" and morning_on(AR.get_db()):
            out.append(("s637_morning", "Kal ke procedures", url_for("s637_morning")))
    except Exception:                                                # noqa: BLE001
        pass
    return out


# ============================================================================================== S1133_PROC_SLIP_INPLACE
# S1133 (the owner's "final", 14:15 IST 06-Dec-2026, on mock-up v2 https://claude.ai/artifact/NJhiayKGWox6Q3VQiD1f6i; built in the Scan App
# chat, session 633). HIS PAGE ONLY -- no staff screen, no desk screen changes:
#   * a dealer slip waiting (on the desk in Procedure room, no lines saved) opens IN PLACE under its month: the lines as the desk reads them
#     (panel(), the owner's), the product from his list, brand, quantity, unit, place -- and a RATE box on every line; two spare lines for
#     what the reader missed. "Save this slip" = the desk's own save_lines() (owner) + his typed rates (set_rates); a blank rate is left
#     for the month bill.
#   * every counted line of a month carries its rate in a box ("type rate"); "Save the rates" = set_rates (a blank goes back to the rate
#     read from the paper). The old rates form (folded, by month) stays as it was.
#   * the data step (--s1133-data, once, guarded by proc.s1133_rolls): Stockinette is bought in 10 m ROLLS -- the product says so, its unit
#     becomes "roll", its lines kept in metres become rolls (a per-metre rate under Rs 100 is x10, its quantity /10; a roll's rate keeps
#     its quantity), its shelf counts and used quantities /10, its reorder level /10 (10 or more); the reader's spellings "glostar" /
#     "glaster" are added to each Fibrecast size. Everything it changes is printed; nothing is deleted.
K_S1133 = "S1133"
S1133_DONE_KEY = "proc.s1133_rolls"
S1133_METRE = ("metre", "metres", "meter", "meters", "m", "mt", "mtr", "mtrs", "")


def _s1133_panels(db, wp):
    """S1133: each waiting dealer slip with its lines as the desk reads them (the owner's panel) and the rate the reader saw on each."""
    out = []
    for p in wp:
        p = dict(p)
        p["panel"] = None
        try:
            b = db.execute("SELECT * FROM bills WHERE id=?", (p["id"],)).fetchone()
            if b is not None:
                rd = _reading_of(db, b)
                pn = panel(db, b, rd, owner=True)
                rl = read_lines(db, b, rd)
                for l in pn["lines"]:
                    k = l["no"]
                    r = rl[k - 1] if (not l.get("hand") and 0 < k <= len(rl)) else None
                    l["rate"] = _plain(r["rate"]) if (r and r.get("rate") is not None) else ""
                top = max([l["no"] for l in pn["lines"]] + [0])
                pn["extra"] = [top + 1, top + 2]
                pn["nread"] = len([l for l in pn["lines"] if l["name"] and not l.get("hand")])
                p["panel"] = pn
        except Exception as ex:                                      # noqa: BLE001
            print("procroom S1133 panel %s: %s" % (p.get("id"), ex), file=sys.stderr)
        out.append(p)
    return out


def _s1133_anchor(back):
    return ("#m" + back[3:]) if back.startswith("ym=") else "#s831fy"


def _s1133_paper_post():
    """His Save of one waiting dealer slip, on his page: the desk's save_lines (owner) and his typed rates, one transaction."""
    db = AR.get_db()
    back = _back()
    at = _s1133_anchor(back)
    f = request.form
    bid = str(f.get("bid") or "").strip()
    b = db.execute("SELECT * FROM bills WHERE id=?", (int(bid) if bid.isdigit() else 0,)).fetchone()
    if b is None:
        flash("That dealer slip is not on the desk. Nothing was saved.")
        return _go(back, at)
    ok, why = paper_counts(db, b)
    if not ok:
        flash("%s: nothing was saved — %s." % (_stamp(b), why))
        return _go(back, at)
    lines, rates = [], {}
    for no in range(1, 201):
        pre = "l%d_" % no
        if pre + "item" not in f:
            continue
        sel = str(f.get(pre + "item") or "").strip()
        rt = str(f.get(pre + "rate") or "").strip()
        if rt:
            rn = _num(rt)
            if rn is None or rn < 0:
                flash("%s line %d: the rate “%s” is not a number. Nothing was saved." % (_stamp(b), no, rt[:20]))
                return _go(back, "#w%d" % b["id"])
            if sel:
                rates[no] = rn
        lines.append({"no": no, "item": sel, "name": f.get(pre + "name") or "", "brand": f.get(pre + "brand") or "",
                      "qty": f.get(pre + "qty"), "unit": f.get(pre + "unit") or "", "place": f.get(pre + "place") or "proc"})
    if not any(l["item"] for l in lines):
        flash("%s: choose a product on at least one line. Nothing was saved." % _stamp(b))
        return _go(back, "#w%d" % b["id"])
    try:
        words = save_lines(db, b, lines, owner=True)
        got = {l["id"]: rates[l["line_no"]] for l in saved_lines(db, b) if l["line_no"] in rates}
        n = set_rates(db, got) if got else 0
        _audit(db, "proc_s1133_paper", {"bill": b["id"], "lines": len([l for l in lines if l["item"]]), "rates": n})
        db.commit()
    except ValueError as e:
        db.rollback()
        flash("%s: %s Nothing was saved." % (_stamp(b), e))
        return _go(back, "#w%d" % b["id"])
    msg = " ".join(words) or ("%s: unchanged." % _stamp(b))
    if n:
        msg += " Your rate%s saved on %d line%s." % ("" if n == 1 else "s", n, "" if n == 1 else "s")
    flash(msg)
    return _go(back, at)


def _s1133_rates_post():
    """His rates on a month's counted lines. A box left as the paper's own rate changes nothing; a blank goes back to the paper's rate."""
    db = AR.get_db()
    back = _back()
    at = _s1133_anchor(back)
    got, bad = {}, []
    for k, v in request.form.items():
        if not (k.startswith("r") and k[1:].isdigit()):
            continue
        s = str(v).strip()
        x = _num(s) if s else None
        if s and (x is None or x < 0):
            bad.append(s)
            continue
        r = db.execute("SELECT rate, rate_read FROM proc_line WHERE id=? AND voided_at=''", (int(k[1:]),)).fetchone()
        if r is None:
            continue
        if r["rate"] is None and x is not None and r["rate_read"] is not None and round(x, 4) == round(r["rate_read"], 4):
            continue                                                 # the paper's own rate shown in the box, untouched
        got[int(k[1:])] = x
    if bad:
        flash("The rate “%s” is not a number. Nothing was saved." % bad[0][:20])
        return _go(back, at)
    n = set_rates(db, got)
    db.commit()
    flash(("Rates saved (%d line%s)." % (n, "" if n == 1 else "s")) if n else "No rate changed.")
    return _go(back, at)


def s1133_rolls(db_path, out=print):
    """The installer's data step, ONCE (proc.s1133_rolls): Stockinette in 10 m rolls; the reader's Gloster spellings. One transaction."""
    con = sqlite3.connect(db_path, timeout=30)
    con.row_factory = sqlite3.Row
    con.isolation_level = None
    try:
        ensure(con)
        con.execute("BEGIN IMMEDIATE")
        if _setting(con, S1133_DONE_KEY, None) is not None:
            out("S1133 data: already done (%s is set) -- nothing written" % S1133_DONE_KEY)
            con.execute("ROLLBACK")
            return 0
        n = {"spellings": 0, "products": 0, "lines": 0, "counts": 0, "used": 0}
        for it in con.execute("SELECT * FROM proc_item WHERE lower(name) LIKE 'fibrecast%' ORDER BY id").fetchall():
            m = re.search(r'(\d+)\s*"', it["name"])
            if not m:
                continue
            al = _split(it["aliases"])
            have = {norm(a) for a in al}
            add = [a for a in ("glostar %s" % m.group(1), "glaster %s" % m.group(1)) if norm(a) not in have]
            if add:
                con.execute("UPDATE proc_item SET aliases=? WHERE id=?", (", ".join(al + add), it["id"]))
                n["spellings"] += len(add)
                out("S1133 data: %s -- other spellings + %s" % (it["name"], ", ".join(add)))
        for it in con.execute("SELECT * FROM proc_item WHERE lower(name) LIKE 'stockinet%' ORDER BY id").fetchall():
            if (it["unit"] or "").strip().lower() not in S1133_METRE:
                out("S1133 data: %s is already counted in %s -- left as it is" % (it["name"], it["unit"]))
                continue
            name = it["name"] if "10 m" in it["name"].lower() else (it["name"] + " (10 m roll)")
            reo = it["reorder"]
            reo2 = (reo / 10.0) if (reo is not None and reo >= 10) else reo
            con.execute("UPDATE proc_item SET name=?, unit='roll', reorder=? WHERE id=?", (name, reo2, it["id"]))
            n["products"] += 1
            out("S1133 data: product %s -> %s, unit %s -> roll%s" % (it["name"], name, it["unit"] or "-",
                                                                     (", reorder %s -> %s" % (_plain(reo), _plain(reo2))) if reo != reo2 else ""))
            for l in con.execute("SELECT * FROM proc_line WHERE item_id=? AND voided_at='' ORDER BY id", (it["id"],)).fetchall():
                if (l["unit"] or "").strip().lower() not in S1133_METRE:
                    continue
                eff = l["rate"] if l["rate"] is not None else l["rate_read"]
                q, r, rr = l["qty"], l["rate"], l["rate_read"]
                if eff is not None and eff < 100 and q:                          # a rate per metre: the line was in metres
                    q, r, rr = q / 10.0, (r * 10 if r is not None else None), (rr * 10 if rr is not None else None)
                elif eff is None and q and q >= 10 and q % 10 == 0:              # no rate, a whole number of 10 m: metres
                    q = q / 10.0
                con.execute("UPDATE proc_line SET qty=?, rate=?, rate_read=?, unit='roll' WHERE id=?", (q, r, rr, l["id"]))
                n["lines"] += 1
                out("S1133 data: line %d (paper %s, slip %s): %s %s at %s -> %s roll at %s" % (
                    l["id"], l["bill_id"] or "-", l["slip_id"] or "-", _plain(l["qty"]), l["unit"] or "-", _plain(eff) or "no rate",
                    _plain(q), _plain(r if r is not None else rr) or "no rate"))
            for c in con.execute("SELECT * FROM proc_count WHERE item_id=? AND voided_at='' ORDER BY id", (it["id"],)).fetchall():
                con.execute("UPDATE proc_count SET qty=? WHERE id=?", (c["qty"] / 10.0, c["id"]))
                n["counts"] += 1
                out("S1133 data: shelf count %s of %s: %s metre -> %s roll" % (c["day"], name, _plain(c["qty"]), _plain(c["qty"] / 10.0)))
            for u in con.execute("SELECT * FROM proc_use WHERE item_id=? AND voided_at='' ORDER BY id", (it["id"],)).fetchall():
                if (u["unit"] or "").strip().lower() not in S1133_METRE or u["qty"] is None:
                    continue
                con.execute("UPDATE proc_use SET qty=?, unit='roll' WHERE id=?", (u["qty"] / 10.0, u["id"]))
                n["used"] += 1
        con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (S1133_DONE_KEY, json.dumps(n) + " " + _now()))
        try:
            con.execute("INSERT INTO desk_audit(at, who, action, detail) VALUES(?,?,?,?)",
                        (_now(), "installer S1133", "procroom_s1133_rolls", json.dumps(n)))
        except sqlite3.Error:
            pass
        con.execute("COMMIT")
        out("S1133 data: done -- spellings +%(spellings)d . products %(products)d . lines %(lines)d . shelf counts %(counts)d . used %(used)d" % n)
        return 0
    except Exception:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise
    finally:
        con.close()


def _s1133_mount(app, ar):
    app.add_url_rule("/procroom/s1133/paper", "s1133_paper", ar.owner_required(_s1133_paper_post), methods=["POST"])
    app.add_url_rule("/procroom/s1133/rates", "s1133_rates", ar.owner_required(_s1133_rates_post), methods=["POST"])


# ============================================================================================== S1137_MONTH_SLIPS
# S1137 (F-2029; the owner's "final", 14:15 IST 06-Dec-2026, on mock-up v2 https://claude.ai/artifact/NJhiayKGWox6Q3VQiD1f6i, "The month
# bill"; built in the Scan App chat, session 635). HIS MONTH END ONLY (/procroom/month) -- no staff screen, no desk screen changes:
#   * Yuvika's month photo is read SLIP BY SLIP: a photo shows two or three handwritten estimate slips, each with its own date and lines.
#     read_slips() uses the scan app's own reader pieces (claude_reader: the key, its on/off state, the day's cap, the models, the
#     retries -- read_summary's pattern; claude_reader.py itself is not edited) with a prompt for one or more slips. The reading keeps
#     "slips" AND the old flat keys (items = every slip's lines, bill_date = the first slip's, total_amount = the sum), so every old
#     reader of a photo still works. read_photos is re-bound to it; a photo read before this kit keeps its old one-slip screen.
#   * a PART per slip (proc_photo_part): each slip joined to its scan by its date (the same day first, then a day either side) and its
#     lines -- never one scan to two slips of a photo. One row per slip on the month table; "On the desk, not in these photos" only for
#     scans no slip took; the month's total = the slips.
#   * the check screen: one block per slip (date, its scan or "not scanned", the lines with quantity and rate) and ONE Save for the
#     photo -- per slip, his rates onto its scan's lines (the same lines), or its lines replace the scan's (he changed them; the old
#     kept), or a photo slip of that date (not scanned). The photo's earlier one-slip result is voided at that Save (kept), never before.
#     "Read the photo again" and "+ a slip the reader missed".
#   * the data step (--s1137-reread, guarded per photo): each live photo read before this kit is read again slip by slip (a paid call
#     each, printed); nothing is saved for him -- he presses Save once per month. The old reading is kept (proc_photo_reread).
K_S1137 = "S1137"
S1137_MAX_SLIPS = 12
S1137_MAX_LINES = 30
S1137_DDL = (
    "CREATE TABLE IF NOT EXISTS proc_photo_part(id INTEGER PRIMARY KEY, photo_id INTEGER NOT NULL, n INTEGER NOT NULL, day TEXT NOT NULL DEFAULT '', "
    "bill_id INTEGER, bill_created_at TEXT NOT NULL DEFAULT '', slip_id INTEGER, diffs TEXT NOT NULL DEFAULT '', checked_at TEXT NOT NULL DEFAULT '', "
    "checked_by TEXT NOT NULL DEFAULT '', voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '')",
    "CREATE INDEX IF NOT EXISTS proc_photo_part_photo ON proc_photo_part(photo_id)",
    "CREATE TABLE IF NOT EXISTS proc_photo_reread(id INTEGER PRIMARY KEY, photo_id INTEGER NOT NULL, at TEXT, by_whom TEXT NOT NULL DEFAULT '', old_json TEXT)",
)
S1137_PROMPT = """You are reading ONE photo sent on WhatsApp by a surgical supplier to a small orthopaedic clinic in Bareilly, India: the
supplier's bill for the month. The photo shows ONE OR MORE handwritten ESTIMATE SLIPS -- often two or three side by side, or one below
another -- each with its OWN date and its own numbered lines ("1) item -- amount"). Read EACH SLIP SEPARATELY, including handwriting.
Return ONLY one JSON object, no prose, exactly these keys:

{"vendor": the supplier's business name if printed or written on the photo (string or null),
 "slips": [{"date": the slip's own date as YYYY-MM-DD (Indian slips write day first: 06/10 is 6 October; when the year is not written,
            take it from the other dates on the photo; null if unreadable),
            "items": [{"name": string, "qty": number or null, "unit": string or null, "rate": number or null, "amount": number or null}],
            "total": the slip's own total in rupees as a number, or null}]}

Rules: one entry in "slips" for each slip, in the order they appear (left to right, then top to bottom). NEVER merge two slips into one,
even when they list the same item or the same date; NEVER split one slip into two. Never guess -- use null for anything you cannot read.
Numbers without commas or currency signs. One item per numbered line; do not invent items. Where only the quantity and the amount are
written, give them and leave the rate null. NEVER write any person's name anywhere in the answer."""


def _s1137_ensure(con):
    for q in S1137_DDL:
        con.execute(q)
    con.commit()


def _s1137_day(v, ym=""):
    """A slip's day: the reader's YYYY-MM-DD; else a day-first date with or without its year (the year then from the photo's month)."""
    s = str(v or "").strip()
    d = _iso_day(s)
    if d:
        return d
    m = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})(?:[-/.](\d{2,4}))?", s)
    if not m:
        return None
    y = m.group(3)
    try:
        y = int(y) + (2000 if len(y) == 2 else 0) if y else int((ym or _ym())[:4])
        return datetime.date(y, int(m.group(2)), int(m.group(1))).isoformat()
    except ValueError:
        return None


def s1137_clean(data, ym=""):
    """The reader's answer -> the photo's reading: "slips" (each: day, its lines as the reader's clean() gives them, a rate worked out
    from amount / quantity where only those were written, total) and the old flat keys. None when no slip with a line was read."""
    cr = _reader()
    if not isinstance(data, dict) or cr is None:
        return None
    slips = []
    for s in (data.get("slips") if isinstance(data.get("slips"), list) else [])[:S1137_MAX_SLIPS]:
        if not isinstance(s, dict):
            continue
        c = cr.clean({"doc_kind": "estimate", "items": s.get("items") if isinstance(s.get("items"), list) else []}) or {"items": []}
        items = []
        for it in (c.get("items") or [])[:S1137_MAX_LINES]:
            it = {"name": it.get("name"), "qty": it.get("qty"), "unit": it.get("unit"), "rate": it.get("rate"), "amount": it.get("amount")}
            if it["rate"] is None and it["qty"] and it["amount"] is not None:
                it["rate"] = round(it["amount"] / it["qty"], 2)
            if it["amount"] is None and it["qty"] is not None and it["rate"] is not None:
                it["amount"] = round(it["qty"] * it["rate"], 2)
            items.append(it)
        if not items:
            continue
        tot = cr._num(s.get("total"))
        slips.append({"day": _s1137_day(s.get("date"), ym), "date_as_read": cr._txt(s.get("date"), 20), "items": items,
                      "total": tot if tot is not None else (sum(i["amount"] for i in items if i["amount"] is not None) or None)})
    if not slips:
        return None
    tots = [s["total"] for s in slips if s["total"] is not None]
    return {"doc_kind": "estimate", "vendor": cr._txt(data.get("vendor")), "vendor_phone": None, "vendor_email": None, "bill_no": None,
            "bill_date": slips[0]["day"], "date_as_read": slips[0]["date_as_read"], "total_amount": sum(tots) if tots else None,
            "made_out_to": None, "handwritten": True, "items": [dict(i) for s in slips for i in s["items"]], "slips": slips, "s1137": 1}


def read_slips(path, db_path, ym=""):
    """One photo read slip by slip, by the scan app's reader's own pieces (read_summary's pattern: its key, state, cap, models, retries;
    no paper's reading touched). Returns (reading, None) or (None, the words why). Never raises."""
    cr = _reader()
    if cr is None:
        return None, "the reader is not on this server"
    try:
        con = cr._db(db_path)
    except Exception:                                                # noqa: BLE001
        return None, "the database could not be opened"
    try:
        cr.ensure(con)
        st = cr.state(con)
        if st != "on":
            return None, ("the reader has no key on this server" if st == "no key" else
                          "the reader is " + ("off" if st == "off" else st.replace("stopped:", "stopped — ")))
        blk, why = cr._block(path)
        if blk is None:
            return None, why or "the photo could not be sent"
        key = cr._key()
        first = cr.setting(con, "read.claude_model")
        models = ([first] if first in cr.MODELS else []) + [m for m in cr.MODELS if m != first]
        last_err, unavailable = "", 0
        for i, model in enumerate(models):
            body = {"model": model, "max_tokens": 8000, "messages": [{"role": "user", "content": [blk, {"type": "text", "text": S1137_PROMPT}]}]}
            for attempt in range(3):
                if cr.calls_today(con) >= cr.cap(con):
                    return None, "the day's limit of readings is reached"
                cr._count_call(con)
                code, js, text = cr._post(body, key)
                if code == 200 and js:
                    if js.get("stop_reason") == "max_tokens":
                        return None, "the photo is too long to read in one answer"
                    out = "".join(c.get("text", "") for c in (js.get("content") or []) if isinstance(c, dict))
                    data = s1137_clean(cr._json_from(out), ym)
                    if data is None:
                        last_err = "no slip could be read"
                        break                                        # the next model
                    if unavailable == i and first != model:
                        cr.set_setting(con, "read.claude_model", model)
                    return data, None
                err = js.get("error") if isinstance(js, dict) and isinstance(js.get("error"), dict) else {}
                low = ((err.get("message") or "") + " " + (err.get("type") or "")).lower()
                if code in (401, 403) or "authentication" in low or "permission" in low:
                    cr.set_setting(con, "read.claude", "stopped:" + cr._refused_words(low))
                    return None, "the reader's key was refused"
                if code == 402 or "credit" in low or "billing" in low or "balance" in low or "usage limit" in low:
                    cr.set_setting(con, "read.claude", "stopped:the credit has run out")
                    return None, "the reader's credit has run out"
                if code == 404 or (code == 400 and "model" in low):
                    last_err = "model %s not available" % model
                    unavailable += 1
                    break
                if code in (429, 500, 502, 503, 529, 0):
                    last_err = "busy (%s)" % (code or text or "no answer")
                    time.sleep(3 * (attempt + 1))
                    continue
                return None, "the photo was refused (HTTP %s)" % code
        return None, last_err or "no answer"
    except Exception as e:                                           # noqa: BLE001
        return None, type(e).__name__
    finally:
        con.close()


def _s1137_keep_old(con, pid, old_json, who):
    """The reading a photo had before it is read again, kept (never lost); once per distinct reading."""
    if not old_json:
        return
    if con.execute("SELECT 1 FROM proc_photo_reread WHERE photo_id=? AND old_json=?", (pid, old_json)).fetchone():
        return
    con.execute("INSERT INTO proc_photo_reread(photo_id, at, by_whom, old_json) VALUES(?,?,?,?)", (pid, _now(), who or "", old_json))


def _s1137_read_photos(db_path, upload_dir, ids):
    """read_photos, slip by slip (re-bound below; start_reading and Read again call it). The reading, or the words why not, onto its
    row; a checked photo's earlier reading is kept and its checked result stands until his Save. In the background. Never raises."""
    for pid in ids:
        con = None
        try:
            con = sqlite3.connect(db_path, timeout=30)
            con.row_factory = sqlite3.Row
            _s1137_ensure(con)
            r = con.execute("SELECT * FROM proc_photo WHERE id=?", (pid,)).fetchone()
            if r is None or r["voided_at"]:
                continue
            con.execute("UPDATE proc_photo SET read_state='reading', read_at=? WHERE id=?", (_now(), pid))
            con.commit()
            data, why = read_slips(os.path.join(upload_dir, r["stored"]), db_path, r["ym"])
            if data:
                _s1137_keep_old(con, pid, r["read_json"], "")
                con.execute("UPDATE proc_photo SET read_state='read', read_json=?, read_error='', read_at=? WHERE id=?",
                            (json.dumps(data, ensure_ascii=False), _now(), pid))
            else:
                con.execute("UPDATE proc_photo SET read_state='failed', read_error=?, read_at=? WHERE id=?",
                            ((why or "it could not be read") + " — type its lines", _now(), pid))
            con.commit()
        except Exception as ex:                                      # noqa: BLE001
            print("procroom S1137 read_photos: %s" % ex, file=sys.stderr)
        finally:
            if con is not None:
                con.close()


def _s1137_slips(p):
    """A photo's slips as read slip by slip, or None (a photo read before S1137, or not read)."""
    rd = _reading(p) if p else None
    s = (rd or {}).get("slips")
    return s if (isinstance(s, list) and s) else None


def _s1137_md5(p):
    return hashlib.md5((p["read_json"] or "").encode("utf-8")).hexdigest()


def s1137_parts(db, pid):
    try:
        return [dict(r) for r in db.execute("SELECT * FROM proc_photo_part WHERE photo_id=? AND voided_at='' ORDER BY n", (pid,))]
    except sqlite3.Error:
        return []


def _s1137_saved(db, p):
    """His Save stands for THIS reading: parts saved, and the photo not read again since."""
    if not p or not p["checked_at"]:
        return False
    try:
        d = json.loads(p["diffs"] or "{}")
    except ValueError:
        d = {}
    return bool(isinstance(d, dict) and d.get("s1137") and d.get("read_md5") == _s1137_md5(p) and s1137_parts(db, p["id"]))


def _s1137_unsaved(db, p):
    """Read slip by slip and not yet saved by him for this reading -- 'waiting for your rates' on his page."""
    return bool(p and p["read_state"] == "read" and _s1137_slips(p) and not _s1137_saved(db, p))


def _s1137_taken_scans(db):
    """{scan id: photo id} -- the scans a live photo was checked onto, the old way or slip by slip."""
    out = _s1137_taken_scans_before(db)
    try:
        for r in db.execute("SELECT t.bill_id, t.photo_id FROM proc_photo_part t JOIN proc_photo p ON p.id=t.photo_id "
                            "WHERE t.voided_at='' AND p.voided_at='' AND t.bill_id IS NOT NULL"):
            out.setdefault(r[0], r[1])
    except sqlite3.Error:
        pass
    return out


def _s1137_rd(s):
    return {"items": s.get("items") or [], "bill_date": s.get("day")}


def s1137_match(db, p, slips, cands, byid, taken=None, sel=None):
    """The scan each slip shows: his choice where he made one; else the same day first, then a day either side -- the most products in
    common, a scan with lines needing at least one in common off its day; never one scan to two slips; a scan another photo was
    checked onto only when the slip fits inside it. A list, one scan (or None) per slip."""
    items = list(byid.values())
    taken = _s1137_taken_scans(db) if taken is None else taken
    sel = sel or {}
    byc = {c["id"]: c for c in cands}
    out, used = [None] * len(slips), set()
    fixed = set()
    for k in range(len(slips)):
        v = str(sel.get(k + 1) or "")
        if v == "none":
            fixed.add(k)
        elif v.isdigit() and int(v) in byc and int(v) not in used:
            out[k] = byc[int(v)]
            used.add(int(v))
            fixed.add(k)
    sl_cache = {}

    def sl(c):
        if c["id"] not in sl_cache:
            sl_cache[c["id"]] = saved_lines(db, c)
        return sl_cache[c["id"]]

    def common(rdk, c):
        return len({_qkey(l) for l in photo_lines_for(rdk, items, sl(c))} & {_qkey(l) for l in sl(c)})

    for off in (0, 1):
        for k, s in enumerate(slips):
            if k in fixed or out[k] is not None or not s.get("day"):
                continue
            rdk = _s1137_rd(s)
            pool = [c for c in cands if c["id"] not in used and _days(c["pday"], s["day"]) is not None and abs(_days(c["pday"], s["day"])) == off]
            pool = [c for c in pool if taken.get(c["id"]) in (None, p["id"]) or fits(photo_lines_for(rdk, items, sl(c)), sl(c))]
            if off:
                pool = [c for c in pool if not sl(c) or common(rdk, c) > 0]
            if pool:
                best = max(pool, key=lambda c: (common(rdk, c), -c["id"]))
                out[k] = best
                used.add(best["id"])
    return out


def _s1137_part_lines(db, t):
    """A saved part's live lines (its scan's, or its photo slip's), as the editor shows them."""
    if t.get("bill_id"):
        q, a = "SELECT * FROM proc_line WHERE bill_id=? AND bill_created_at=? AND voided_at='' ORDER BY line_no", (t["bill_id"], t["bill_created_at"] or "")
    elif t.get("slip_id"):
        q, a = "SELECT l.* FROM proc_line l JOIN proc_slip s ON s.id=l.slip_id WHERE l.slip_id=? AND l.voided_at='' AND s.voided_at='' ORDER BY l.line_no", (t["slip_id"],)
    else:
        return []
    return [{"item": l["item_id"] or ("ask" if l["ask"] else None), "name": l["name"], "brand": l["brand"], "qty": l["qty"], "unit": l["unit"],
             "place": l["place"], "rate": l["rate"] if l["rate"] is not None else l["rate_read"], "hint": ""} for l in db.execute(q, a)]


def _s1137_slip_rows(db, p, old, items, byid, usable, allrows, cands, live_o, floor, taken):
    """The month table's rows for one photo read slip by slip: one row per slip -- his saved parts, or the slips as read joined to their
    scans (not yet saved)."""
    rows = []
    saved = _s1137_saved(db, p)
    state = old["state"] if old else p["read_state"]
    if saved:
        for t in s1137_parts(db, p["id"]):
            c = None
            if t["bill_id"]:
                b = db.execute("SELECT * FROM bills WHERE id=?", (t["bill_id"],)).fetchone()
                c = dict(b, pday=_pday(b)) if b is not None else None
            key = ("p%d" % c["id"]) if c else (("s%d" % t["slip_id"]) if t["slip_id"] else "")
            now_lines = [d for d in allrows if key and _slip_key(d) == key]
            later = None
            if not c and t["day"]:
                near = [x for x in cands if _days(x["pday"], t["day"]) is not None and abs(_days(x["pday"], t["day"])) <= 1
                        and taken.get(x["id"]) is None]
                later = near[0] if near else None
            try:
                qw = (json.loads(t["diffs"] or "{}") or {}).get("qty") or []
            except ValueError:
                qw = []
            r = role_of(db, c) if c else None
            o = live_o.get(r["order_bill_id"]) if (r and r["role"] == "slip") else None
            rows.append({"id": p["id"], "day": t["day"], "name": p["orig_name"], "state": state, "error": p["read_error"], "part": t["n"],
                         "scan": ({"id": c["id"], "stamp": _stamp(c)} if c else None),
                         "later": ({"id": later["id"], "stamp": _stamp(later)} if later else None),
                         "order": ({"id": o["id"], "stamp": _stamp(o)} if o else None),
                         "noorder": bool(c and not o and floor and (c.get("created_at") or "") >= floor),
                         "qty": qw, "rates": rate_words(allrows, [{"item_id": d["item_id"], "rate": d["eff"], "brand": d["brand"], "place": d["place"],
                                                                  "name": d["name"]} for d in now_lines], t["day"], key, byid),
                         "amt": sum(d["amt"] or 0 for d in now_lines if d["amt"] is not None), "checked": True, "slip": t["slip_id"],
                         "nlines": len(now_lines), "count": True, "same_as": "", "fits": True})
        return rows
    slips = _s1137_slips(p)
    match = s1137_match(db, p, slips, cands, byid, taken)
    for k, s in enumerate(slips):
        c = match[k]
        rdk = _s1137_rd(s)
        pl = photo_lines(rdk, usable)
        sl_ = saved_lines(db, c) if c else []
        plc = photo_lines_for(rdk, items, sl_) if c else pl
        r = role_of(db, c) if c else None
        o = live_o.get(r["order_bill_id"]) if (r and r["role"] == "slip") else None
        key = ("p%d" % c["id"]) if c else ""
        got = [l["qty"] * l["rate"] for l in pl if l["qty"] is not None and l["rate"] is not None]
        rows.append({"id": p["id"], "day": s.get("day") or "", "name": p["orig_name"], "state": state, "error": p["read_error"], "part": k + 1,
                     "scan": ({"id": c["id"], "stamp": _stamp(c)} if c else None), "later": None,
                     "order": ({"id": o["id"], "stamp": _stamp(o)} if o else None),
                     "noorder": bool(c and not o and floor and (c.get("created_at") or "") >= floor),
                     "qty": qty_diffs(plc, sl_, byid) if c else [], "rates": rate_words(allrows, plc, s.get("day"), key, byid),
                     "amt": sum(got) if got else s.get("total"), "checked": False, "slip": None, "nlines": len(pl), "count": True,
                     "same_as": "", "fits": bool(c and fits(plc, sl_))})
    return rows


# S794 fold: this was _s1137_month_view(), bound once under the name the step after it calls
def _s1138_month_view_before(db, ym):
    """month_view, with every photo read slip by slip shown as one row per slip; the total and 'on the desk, not in these photos' from
    the slips (B1 kept: a scan counted once across photos)."""
    v = _s1137_month_view_before(db, ym)
    mine = [p for p in photo_rows(db, ym) if _s1137_slips(p)]
    if not mine:
        return v
    items = item_rows(db)
    byid = {i["id"]: i for i in items}
    usable = [i for i in items if i["state"] in ("active", "rare")]
    allrows = counted_rows(db)
    cands = delivery_papers(db)
    live_o = {o["id"]: o for o in order_rows(db)}
    floor = _setting(db, ORDERS_FROM_KEY, None)
    taken = _s1137_taken_scans(db)
    oldrow = {r["id"]: r for r in v["rows"]}
    ids = {p["id"] for p in mine}
    rows = [r for r in v["rows"] if r["id"] not in ids]
    for p in mine:
        rows += _s1137_slip_rows(db, p, oldrow.get(p["id"]), items, byid, usable, allrows, cands, live_o, floor, taken)
    rows.sort(key=lambda x: (x["day"] or "9999", x["id"], x.get("part") or 0))
    for r in rows:
        r["count"], r["same_as"] = True, ""
    byscan = {}
    for r in rows:
        if r["scan"]:
            byscan.setdefault(r["scan"]["id"], []).append(r)
    for rs_ in byscan.values():
        if len(rs_) < 2:
            continue
        chk = [r for r in rs_ if r["checked"]]
        first = chk[0] if chk else rs_[0]
        for r in rs_:
            if r is first:
                continue
            r["same_as"] = dmy_short(first["day"]) or "another photo"
            if chk and (r["checked"] or r["fits"]):
                r["count"] = False
    used = {r["scan"]["id"] for r in rows if r["scan"]} | {r["later"]["id"] for r in rows if r["later"]}
    desk_only = sorted([{"id": c["id"], "stamp": _stamp(c), "day": c["pday"]} for c in cands
                        if (c["pday"] or "")[:7] == ym and c["id"] not in used], key=lambda x: (x["day"], x["id"]))
    return dict(v, rows=rows, total=sum((r["amt"] or 0) for r in rows if r["count"]), desk_only=desk_only, n=len(photo_rows(db, ym)))


def s1137_editor(db, p, sel=None):
    """One photo read slip by slip, opened: a block per slip -- its date, the scans near it to choose from, its lines (his saved lines;
    or, not yet saved, the chosen scan's own lines with the slip's rates beside them and the slip's own lines it lacks, or the lines
    as read) -- and one spare block for a slip the reader missed."""
    items = item_rows(db)
    byid = {i["id"]: i for i in items}
    usable = [i for i in items if i["state"] in ("active", "rare")]
    cands = delivery_papers(db)
    rd = _reading(p) or {}
    saved = _s1137_saved(db, p)
    parts = s1137_parts(db, p["id"])
    blocks = []
    if saved:
        for t in parts:
            c = None
            if t["bill_id"]:
                b = db.execute("SELECT * FROM bills WHERE id=?", (t["bill_id"],)).fetchone()
                c = dict(b, pday=_pday(b)) if b is not None else None
            if sel and str(sel.get(t["n"]) or "") and str(sel.get(t["n"])) != str(c["id"] if c else "none"):
                v_ = str(sel.get(t["n"]))
                c = next((x for x in cands if str(x["id"]) == v_), None) if v_ != "none" else None
            blocks.append({"day": t["day"], "scan": c, "lines": _s1137_part_lines(db, t), "total": None, "status": "saved"})
    else:
        slips = _s1137_slips(p) or []
        match = s1137_match(db, p, slips, cands, byid, None, sel)
        for k, s in enumerate(slips):
            c = match[k]
            rdk = _s1137_rd(s)
            lines = []
            sl_ = saved_lines(db, c) if c else []
            if c is not None and sl_:
                pl = photo_lines_for(rdk, items, sl_)
                prate, pqty = {}, {}
                for l in pl:
                    prate.setdefault(_qkey(l), l["rate"])
                    pqty[_qkey(l)] = pqty.get(_qkey(l), 0) + (l["qty"] or 0)
                for l in sl_:
                    kq = _qkey(l)
                    rate = l["rate"] if l["rate"] is not None else prate.get(kq, l["rate_read"])
                    hint = ("bill %s" % _plain(pqty[kq])) if (kq in pqty and round(pqty[kq], 3) != round(l["qty"] or 0, 3)) else ("not on the bill" if (pl and kq not in pqty) else "")
                    lines.append({"item": l["item_id"] or ("ask" if l["ask"] else None), "name": l["name"], "brand": l["brand"], "qty": l["qty"],
                                  "unit": l["unit"], "place": l["place"], "rate": rate, "hint": hint})
                have = {_qkey(x) for x in sl_}
                for l in pl:
                    if _qkey(l) not in have:
                        lines.append({"item": l["item_id"], "name": l["name"], "brand": l["brand"], "qty": l["qty"], "unit": l["unit"],
                                      "place": l["place"], "rate": l["rate"], "hint": "on the bill, not on the scan"})
                qd = qty_diffs(pl, sl_, byid)
                status = "lines match the scan" if not qd else "differs from the scan"
            else:
                for l in photo_lines(rdk, usable):
                    lines.append({"item": l["item_id"], "name": l["name"], "brand": l["brand"], "qty": l["qty"], "unit": l["unit"],
                                  "place": l["place"], "rate": l["rate"], "hint": ""})
                status = "scan has no lines yet — these become its lines" if c is not None else "not scanned — counts from the bill"
            blocks.append({"day": s.get("day") or "", "scan": c, "lines": lines, "total": s.get("total"), "status": status})
    for k, b in enumerate(blocks, 1):
        b["k"] = k
        day = b["day"]
        near = [x for x in cands if (day and _days(x["pday"], day) is not None and abs(_days(x["pday"], day)) <= 7) or (x["pday"] or "")[:7] == p["ym"]]
        if b["scan"] is not None and all(x["id"] != b["scan"]["id"] for x in near):
            near.append(b["scan"])
        b["near"] = sorted(near, key=lambda x: (x["pday"], x["id"]))
        b["amt"] = sum((l["qty"] or 0) * l["rate"] for l in b["lines"] if l["rate"] is not None and l["qty"] is not None)
        b["spare"] = list(range(len(b["lines"]) + 1, min(len(b["lines"]) + 2, S1137_MAX_LINES) + 1))
    spare = {"k": len(blocks) + 1, "day": "", "scan": None, "lines": [], "near": sorted([x for x in cands if (x["pday"] or "")[:7] == p["ym"]],
             key=lambda x: (x["pday"], x["id"])), "spare": [1, 2, 3], "status": "", "total": None, "amt": 0}
    note = ""
    if not saved and p["checked_at"]:
        note = ("Read again since your Save" if parts else "Checked before as one slip") + \
               " — what you saved then stands until you press Save the month bill."
    shown = {l["item"] for b in blocks for l in b["lines"]}
    return {"p": p, "blocks": blocks, "spare": spare, "saved": saved, "note": note, "photo_total": rd.get("total_amount"),
            "lines_total": sum(b["amt"] for b in blocks), "nk": len(blocks) + 1, "md5": _s1137_md5(p),
            "products": [i for i in items if i["state"] != "retired" or i["id"] in shown]}


def _s1137_key(x):
    sel = str(x.get("item") or "").strip()
    iid = ("i%s" % sel) if sel.isdigit() else ("ask:" + norm(x.get("name")))
    q = _num(x.get("qty"))
    return (iid, norm(x.get("brand")), round(q, 3) if q is not None else None, str(x.get("place") or "proc"))


def _s1137_line_key(l):
    iid = ("i%d" % l["item_id"]) if l["item_id"] else ("ask:" + norm(l["name"]))
    return (iid, norm(l["brand"]), round(l["qty"], 3) if l["qty"] is not None else None, l["place"] or "proc")


def s1137_save(db, pid, slips, who=None, read_md5=None):
    """His ONE Save of a photo read slip by slip. Per slip with lines: a scan chosen -- his rates onto its lines when his lines are its
    lines, else his lines replace the scan's (the old voided, kept); not scanned -- a photo slip of that date. One scan for one slip.
    The photo's earlier result (its one-slip photo slip, his earlier parts' photo slips) is voided now. No commit. Returns the words;
    a refusal raises ValueError (nothing is saved)."""
    who = _who() if who is None else who
    p = _photo(db, pid)
    if p is None or p["voided_at"]:
        raise ValueError("That photo is not on this month's list.")
    if not _s1137_slips(p):
        raise ValueError("That photo was not read slip by slip — open it again.")
    if read_md5 is not None and read_md5 != _s1137_md5(p):
        raise ValueError("The photo was read again while you had it open — open it again and check its slips.")
    items = item_rows(db)
    byid = {i["id"]: i for i in items}
    now = _now()
    made, words, seen = [], [], {}
    taken = _s1137_taken_scans(db)
    for s in slips:
        rows = [x for x in s["lines"] if str(x.get("item") or "").strip() or _clean(x.get("name"), 120) or _num(x.get("qty")) is not None]
        if not rows:
            continue
        k = s["k"]
        d = _iso_day(s.get("day"))
        if not d:
            raise ValueError("Slip %d: type its date (dd-mm-yyyy)." % k)
        sc = str(s.get("scan") or "none").strip()
        if sc != "none":
            b = db.execute("SELECT * FROM bills WHERE id=?", (int(sc) if sc.isdigit() else 0,)).fetchone()
            if b is None:
                raise ValueError("Slip %d: that scan is not on the desk." % k)
            if b["id"] in seen:
                raise ValueError("Slip %d: %s is already slip %d's scan — one scan, one slip." % (k, _stamp(b), seen[b["id"]]))
            ok, why = paper_counts(db, b)
            if not ok:
                raise ValueError("Slip %d: %s is not counted in Procedure room now (%s) — sort it on the desk first, or choose “not scanned”." % (k, _stamp(b), why))
            if not (b["stamp_no"] or "").strip():
                raise ValueError("Slip %d: that scan has no stamp number — open it on the desk first." % k)
            seen[b["id"]] = k
            old = saved_lines(db, b)
            plines = [{"item_id": int(str(x.get("item")).strip()) if str(x.get("item") or "").strip().isdigit() else None,
                       "qty": _num(x.get("qty")), "name": _clean(x.get("name"), 120)} for x in rows]
            if taken.get(b["id"]) not in (None, pid) and not fits(plines, old):
                o = _photo(db, taken[b["id"]]) or {}
                raise ValueError("Slip %d: %s is already on the photo %s, and this slip's lines are not on it — choose another scan or “not scanned”."
                                 % (k, _stamp(b), o.get("orig_name") or ""))
            qd = qty_diffs(plines, old, byid) if old else []
            pool = {}
            for l in old:
                pool.setdefault(_s1137_line_key(l), []).append(l)
            same = bool(old) and len(rows) == len(old) and sorted(_s1137_key(x) for x in rows) == sorted(_s1137_line_key(l) for l in old)
            if same:
                rates = {}
                for x in rows:
                    v = _num(x.get("rate"))
                    if v is not None and v < 0:
                        raise ValueError("Slip %d: a rate cannot be below zero." % k)
                    rates[pool[_s1137_key(x)].pop(0)["id"]] = v
                n = set_rates(db, rates, who)
                words.append("%s: %s" % (_stamp(b), ("rates on %d line%s" % (n, "" if n == 1 else "s")) if n else "rates unchanged"))
            else:
                add_slip(db, d, SUPPLIER, "", rows, b["stamp_no"] or "", who)
                words.append("%s: %d line%s saved" % (_stamp(b), len(rows), "" if len(rows) == 1 else "s"))
            made.append((k, d, b["id"], b["created_at"] or "", None, qd))
        else:
            out = {}
            add_slip(db, d, SUPPLIER, "from the WhatsApp photos of %s" % _mlabel(p["ym"]), rows, "", who, out)
            words.append("%s: a slip from the bill" % _dmy(d)[:5])
            made.append((k, d, None, "", out.get("sid"), []))
    if not made:
        raise ValueError("Type at least one slip's lines.")
    for t in s1137_parts(db, pid):                                  # his earlier Save of this photo, voided now (kept)
        if t["slip_id"]:
            void_slip(db, t["slip_id"], who)
    db.execute("UPDATE proc_photo_part SET voided_at=?, voided_by=? WHERE photo_id=? AND voided_at=''", (now, who, pid))
    extra = ""
    if p["slip_id"]:                                                 # the one photo slip of its earlier check
        if void_slip(db, p["slip_id"], who):
            extra = " The earlier one-slip result is voided (kept)."
    for n_, (k, d, bid, bca, sid, qd) in enumerate(made, 1):
        db.execute("INSERT INTO proc_photo_part(photo_id, n, day, bill_id, bill_created_at, slip_id, diffs, checked_at, checked_by) VALUES(?,?,?,?,?,?,?,?,?)",
                   (pid, n_, d, bid, bca, sid, json.dumps({"qty": qd}, ensure_ascii=False), now, who))
    db.execute("UPDATE proc_photo SET slip_day=?, bill_id=NULL, bill_created_at='', slip_id=NULL, checked_at=?, checked_by=?, diffs=? WHERE id=?",
               (made[0][1], now, who, json.dumps({"s1137": len(made), "read_md5": _s1137_md5(p), "qty": []}), pid))
    _audit(db, "proc_photo_slips_saved", {"photo": pid, "slips": len(made)})
    return "The month bill saved — %d slip%s: %s.%s" % (len(made), "" if len(made) == 1 else "s", " · ".join(words), extra)


def _s1137_count(v, cap=200):
    try:
        return min(max(int(v or 0), 0), cap)
    except ValueError:
        return 0


def _s1137_form_slips(f):
    try:
        nk = min(max(int(f.get("nk") or 0), 0), 4 * S1137_MAX_SLIPS)
    except ValueError:
        nk = 0
    out = []
    for k in range(1, nk + 1):
        out.append({"k": k, "day": f.get("d%d" % k), "scan": f.get("s%d" % k),
                    "lines": [{"item": f.get("s%di%d" % (k, j)), "name": f.get("s%dn%d" % (k, j)), "brand": f.get("s%db%d" % (k, j)),
                               "qty": f.get("s%dq%d" % (k, j)), "unit": f.get("s%du%d" % (k, j)), "rate": f.get("s%dr%d" % (k, j)),
                               "place": f.get("s%dp%d" % (k, j))} for j in range(1, _s1137_count(f.get("c%d" % k)) + 1)]})
    return out


def _s1137_save_post():
    db = AR.get_db()
    f = request.form
    ym = _ym_arg(f.get("ym"))
    try:
        pid = int(f.get("photo") or 0)
    except ValueError:
        pid = 0
    try:
        msg = s1137_save(db, pid, _s1137_form_slips(f), read_md5=f.get("md5") or "")
        db.commit()
    except ValueError as e:
        db.rollback()
        flash(str(e) + " Nothing was saved.")
        return _to_month(ym, pid, None, "#s635edit")
    flash(msg)
    return _to_month(ym, anchor="#s635tab")


def _s1137_remove_photo(db, pid, who=None):
    """remove_photo, and the photo slips his slip-by-slip Save made voided with it (kept)."""
    msg = _s1137_remove_photo_before(db, pid, who)
    who = _who() if who is None else who
    n = 0
    for t in s1137_parts(db, pid):
        if t["slip_id"] and void_slip(db, t["slip_id"], who):
            n += 1
    try:
        db.execute("UPDATE proc_photo_part SET voided_at=?, voided_by=? WHERE photo_id=? AND voided_at=''", (_now(), who, pid))
    except sqlite3.Error:
        pass
    return msg + ((" Its %d slip%s from the bill voided." % (n, "" if n == 1 else "s")) if n else "")


def _s1137_month_page():
    """The month end: a photo read slip by slip opens as one block per slip (S1137); any other photo as before."""
    db = AR.get_db()
    ym = _ym_arg(request.args.get("ym"))
    pid = request.args.get("photo") or ""
    p = _photo(db, int(pid)) if pid.isdigit() else None
    if not (p and not p["voided_at"] and p["ym"] == ym and _s1137_slips(p)):
        return _s1137_month_page_before()
    sel = {k: request.args.get("s%d" % k) for k in range(1, S1137_MAX_SLIPS + 1) if request.args.get("s%d" % k)}
    v = dict(month_view(db, ym), reading=False)
    es = s1137_editor(db, p, sel)
    return AR.page(MONTH_TPL + S1137_TPL, v=v, e=None, es=es, rs=rs, plain=_plain, dmy=_dmy, href=_href, places_list=PLACES,
                   flow=AR._flow("Month end", url_for("s634_page")))


S1137_TPL = """<style>#s1137 .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:12px}
#s1137 .slip{border:1px solid #e3e6ea;border-radius:8px;padding:10px}#s1137 .slip input,#s1137 .slip select{font-size:14px}
#s1137 .okw{color:#0e5a45}#s1137 .warn{color:#8a4f00;font-weight:600}#s1137 table{border-collapse:collapse;width:100%}
#s1137 td,#s1137 th{padding:4px;text-align:left;vertical-align:top}#s1137 input.rt{max-width:84px}</style>
<div id=s1137 data-base="{{url_for('s635_month', ym=v.ym, photo=es.p.id)}}"><details class=card open id=s635edit style="margin-top:12px"><summary>The month bill — {{v.label}} · {{es.p.orig_name}} · read slip by slip</summary>
<p class=muted style="margin:6px 0"><a href="{{url_for('s635_photo', pid=es.p.id)}}" target=_blank rel=noopener>Open the photo</a> · The photo is read slip by slip. Each slip is joined to its scan by its date and lines. One Save puts the rates on every scan. A slip with no scan counts from the bill.{% if es.saved %} <span class=okw>Saved ✓</span>{% endif %}</p>
{% if es.note %}<p class=warn style="margin:4px 0" id=s1137note>{{es.note}}</p>{% endif %}
<form method=post action="{{url_for('s1137_save')}}" id=s1137form><input type=hidden name=ym value="{{v.ym}}"><input type=hidden name=photo value="{{es.p.id}}"><input type=hidden name=nk value="{{es.nk}}"><input type=hidden name=md5 value="{{es.md5}}">
<div class=grid>{% for b in es.blocks + [es.spare] %}{% set k = b.k %}{% set is_spare = (k == es.nk) %}
{% if is_spare %}<details class=slip id=s1137spare><summary>+ a slip the reader missed</summary>{% else %}<div class=slip data-s1137slip="{{k}}">{% endif %}
<p style="margin:0 0 6px;font-weight:600">{% if not is_spare %}Slip {{k}} · {% endif %}<input name="d{{k}}" value="{{dmy(b.day) if b.day else ''}}" placeholder="dd-mm-yyyy" aria-label="Slip {{k}} date" style="max-width:120px">
<select name="s{{k}}" class=s1137scan data-k="{{k}}" aria-label="Slip {{k}} scan">{% for c in b.near %}<option value="{{c.id}}"{{' selected' if b.scan and b.scan.id==c.id}}>{{c.stamp_no or c.id}} · {{dmy(c.pday)[:5]}}</option>{% endfor %}<option value=none{{' selected' if not b.scan}}>not scanned</option></select>
{% if b.scan %} <a href="{{href(b.scan.id)}}" style="font-weight:400">see the scan</a>{% endif %}
{% if b.status %} <span style="font-weight:400" class="{{'okw' if b.status in ('lines match the scan', 'saved') else 'warn'}}">· {{b.status}}</span>{% endif %}</p>
<input type=hidden name="c{{k}}" value="{{b.lines|length + b.spare|length}}"><table><tr><th>Product</th><th>or what it is</th><th>Brand</th><th>Qty</th><th>Rate ₹</th><th>Place</th></tr>
{% for l in b.lines %}{% set j = loop.index %}<tr data-s1137line="{{k}}-{{j}}"><td><select name="s{{k}}i{{j}}" style="max-width:190px"><option value="">—</option>{% for i in es.products %}<option value="{{i.id}}"{{' selected' if l.item==i.id}}>{{i.name}}</option>{% endfor %}<option value=ask{{' selected' if l.item=='ask'}}>Not on your list yet</option></select></td>
<td><input name="s{{k}}n{{j}}" value="{{l.name or ''}}" style="max-width:150px"><input type=hidden name="s{{k}}u{{j}}" value="{{l.unit or ''}}"></td><td><input name="s{{k}}b{{j}}" value="{{l.brand or ''}}" style="max-width:90px"></td>
<td><input name="s{{k}}q{{j}}" value="{{plain(l.qty) if l.qty is not none else ''}}" inputmode=decimal style="max-width:60px">{% if l.hint %}<div class=warn style="font-size:12px">{{l.hint}}</div>{% endif %}</td>
<td><input class=rt name="s{{k}}r{{j}}" value="{{plain(l.rate) if l.rate is not none else ''}}" inputmode=decimal aria-label="Rate"></td>
<td><select name="s{{k}}p{{j}}">{% for pk, pw in places_list %}<option value="{{pk}}"{{' selected' if l.place==pk}}>{{pw}}</option>{% endfor %}</select></td></tr>{% endfor %}
{% for j in b.spare %}<tr data-s1137line="{{k}}-{{j}}"><td><select name="s{{k}}i{{j}}" style="max-width:190px"><option value="">—</option>{% for i in es.products %}<option value="{{i.id}}">{{i.name}}</option>{% endfor %}<option value=ask>Not on your list yet</option></select></td>
<td><input name="s{{k}}n{{j}}" placeholder="a line the reader missed" style="max-width:150px"></td><td><input name="s{{k}}b{{j}}" style="max-width:90px"></td><td><input name="s{{k}}q{{j}}" inputmode=decimal style="max-width:60px"></td>
<td><input class=rt name="s{{k}}r{{j}}" inputmode=decimal aria-label="Rate"></td><td><select name="s{{k}}p{{j}}">{% for pk, pw in places_list %}<option value="{{pk}}">{{pw}}</option>{% endfor %}</select></td></tr>{% endfor %}
</table>{% if not is_spare %}<p class=muted style="margin:4px 0 0;font-size:13px">Lines ₹{{rs(b.amt).replace('₹','')}}{% if b.total is not none %} · the slip's own total ₹{{rs(b.total).replace('₹','')}}{% endif %}</p>{% endif %}
{% if is_spare %}</details>{% else %}</div>{% endif %}{% endfor %}</div>
<div style="display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-top:10px"><button class=btn>Save the month bill</button>
<span class=muted id=s1137tot>{% if es.saved %}Saved total {{rs(es.lines_total)}} ✓{% else %}{% if es.photo_total is not none %}Read from the photo {{rs(es.photo_total)}} · {% endif %}slips total {{rs(es.lines_total)}}{% if es.photo_total is not none %}{{' ✓' if (es.photo_total - es.lines_total)|abs < 0.5 else ' — check the lines'}}{% endif %}{% endif %}</span></div>
<p class=muted style="margin:6px 0 0;font-size:13px">Choose each slip's scan first — the page opens again with that scan's lines. A slip whose lines are its scan's gets your rates; changed lines replace the scan's (the old kept). A slip left empty is not saved.</p></form>
<div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px"><form method=post action="{{url_for('s635_read')}}" style="margin:0"><input type=hidden name=ym value="{{v.ym}}"><input type=hidden name=photo value="{{es.p.id}}"><button class="btn small">Read the photo again</button></form>
<form method=post action="{{url_for('s635_remove')}}" style="margin:0" onsubmit="return confirm('Take this photo off the month? It stays on the server, struck through.')"><input type=hidden name=ym value="{{v.ym}}"><input type=hidden name=photo value="{{es.p.id}}"><button class="btn small danger">Take this photo off the month</button></form></div>
</details></div>
<script>(function(){var w=document.getElementById('s1137');if(!w){return;}var base=w.getAttribute('data-base');document.querySelectorAll('#s1137 select.s1137scan').forEach(function(s){s.addEventListener('change',function(){
var u=base;document.querySelectorAll('#s1137 select.s1137scan').forEach(function(x){if(x.getAttribute('data-k')!=='{{es.nk}}'){u+='&s'+x.getAttribute('data-k')+'='+encodeURIComponent(x.value);}});location.href=u+'#s635edit';});});})();</script>"""


def s1137_reread(db_path, upload_dir, out=print, dry=False):
    """The installer's data step: each live photo read before S1137 (no slips in its reading) read again slip by slip -- a paid call each,
    printed; the old reading kept; nothing saved for him (his earlier check stands until his Save). Guarded per photo: a photo already
    read slip by slip is never read again by this step."""
    con = sqlite3.connect(db_path, timeout=30)
    con.row_factory = sqlite3.Row
    try:
        _s1137_ensure(con)
        todo = [dict(r) for r in con.execute("SELECT * FROM proc_photo WHERE voided_at='' ORDER BY id") if not _s1137_slips(dict(r))]
        if not todo:
            out("S1137 data: already done -- every live photo is read slip by slip; nothing read, nothing changed.")
            return 0
        cr = _reader()
        st = "absent" if cr is None else cr.state(con)
        sw = {"on": "on", "off": "switched off", "no key": "without its key here", "absent": "not on this server"}.get(st, st.replace("stopped:", "stopped — "))
        out("S1137 data: %d photo%s to read slip by slip; the reader is %s%s." % (len(todo), "" if len(todo) == 1 else "s", sw,
                                                                            " (a dry run: nothing is read)" if dry else ""))
        if st != "on" or dry:
            for p in todo:
                out("  photo %d (%s, %s) -- %s" % (p["id"], p["ym"], p["orig_name"], "would be read" if dry else "NOT read (the reader is %s)" % sw))
            if not dry:
                out("S1137 data: nothing read -- Read the photo again on his month end, once the reader is on.")
            return 0
        n_ok = 0
        for p in todo:
            if not os.path.isfile(os.path.join(upload_dir, p["stored"])):
                out("  photo %d (%s, %s) -- not read: its file is not in %s (nothing changed)" % (p["id"], p["ym"], p["orig_name"], upload_dir))
                continue
            data, why = read_slips(os.path.join(upload_dir, p["stored"]), db_path, p["ym"])
            if not data:
                out("  photo %d (%s, %s) -- not read: %s (its old reading kept, nothing changed)" % (p["id"], p["ym"], p["orig_name"], why))
                continue
            _s1137_keep_old(con, p["id"], p["read_json"], "installer S1137")
            con.execute("UPDATE proc_photo SET read_state='read', read_json=?, read_error='', read_at=? WHERE id=?",
                        (json.dumps(data, ensure_ascii=False), _now(), p["id"]))
            con.commit()
            n_ok += 1
            out("  photo %d (%s, %s) -- %d slip%s:" % (p["id"], p["ym"], p["orig_name"], len(data["slips"]), "" if len(data["slips"]) == 1 else "s"))
            for k, s in enumerate(data["slips"], 1):
                amt = sum(i["amount"] or 0 for i in s["items"] if i["amount"] is not None)
                out("     slip %d · %s · %d line%s · Rs %s" % (k, _dmy(s["day"]) if s["day"] else "date not read", len(s["items"]),
                                                            "" if len(s["items"]) == 1 else "s", _plain(round(amt, 2))))
        out("S1137 data: done -- %d of %d read slip by slip; nothing saved for him (he presses Save the month bill once per month)." % (n_ok, len(todo)))
        return 0
    finally:
        con.close()


def _s1137_mount(app, ar):
    try:
        con = sqlite3.connect(ar.DB_PATH, timeout=10)
        try:
            _s1137_ensure(con)
        finally:
            con.close()
    except sqlite3.Error as ex:
        print("procroom S1137: tables not made at mount (%s)" % ex, file=sys.stderr)
    app.add_url_rule("/procroom/month/s1137/save", "s1137_save", ar.owner_required(_s1137_save_post), methods=["POST"])


read_photos = _s1137_read_photos
taken_scans = _s1137_taken_scans
remove_photo = _s1137_remove_photo
month_page = _s1137_month_page


# ============================================================================================== S1138_MONTH_BILL_BUTTON
# S1138 (his 15:40-15:42 IST 06-Dec-2026, after S1137: "can't find where to see ... your month bill, and save it"; "fix with the kit";
# built in the Scan App chat, session 635). HIS MONTH END ONLY: at the top of the month page, for each photo of the month a clear
# "Check and save this month's bill" button while it is not saved (read slip by slip and not saved for this reading; or, read the old
# way, not checked), and "Open the month bill · saved ✓" once saved. On the photo's own screen the totals line follows his Save
# ("Saved total ... ✓"); before it, "Read from the photo ... · slips total ...". Nothing else changes.
K_S1138 = "S1138"


def _s1138_month_view(db, ym):
    """month_view, with v['tocheck']: each read photo of the month -- its id, name, and whether he has saved it."""
    v = _s1138_month_view_before(db, ym)
    out = []
    for p in photo_rows(db, ym):
        if p["read_state"] not in ("read", "failed"):
            continue
        saved = _s1137_saved(db, p) if _s1137_slips(p) else bool(p["checked_at"])
        out.append({"id": p["id"], "name": p["orig_name"], "saved": saved})
    return dict(v, tocheck=out)


month_view = _s1138_month_view


# ---------------------------------------------------------------------------------------------- the mount


# ====================================================================================================== S1236_PROC_SAAMAAN_DESK
# The owner, 17:51-17:59 IST 12-Dec-2026 ('Proc plan final, proceed'): a procedure's saamaan is filled the SAME DAY, by Shavez and by
# him -- from the slips desk (the parent's /finance/slips/desk), where the slip is made: each X-ray/Proc slip with a procedure gets a
# 'Saamaan' tap that opens Kal ke procedures on THAT slip alone (the same panel, the same Save, the same rules), and the desk's strip
# says 'Saamaan baaki N'. Kal ke procedures stays the next morning's catch-up; his Procedure room page gets 'Fill now'.
#   _day_arg          today is now a day the screen opens on (never a day after today)
#   morning_page      ?slip=<slip id> shows that slip alone (its ref the only one the Save writes); ?back=<a path on this site>
#   morning_save      a Save from one slip goes back to where it was opened (the desk), its words flashed as before
#   GET /procroom/morning/api/day?day=   {ok, slips: {slip id: 'todo' | 'filled'}, todo_n} -- read only; the owner, a manager while
#                     the screen is on for the staff (the same gate as /api/open)
#   GET /procroom/desk.js                 the desk's script (the parent's page includes it): the tap and the strip; nothing else
#   his page          'Fill now' above Start here: today's slips still to fill and the earlier days, each a link
# One block, appended; nothing above it is changed. Absent, everything is as before.
K_S1236 = "S1236"


def _s1236_back(v):
    """A path on this site only (the desk, this app) -- never another site."""
    v = str(v or "")
    if v.startswith("/") and not v.startswith("//") and "\\" not in v and len(v) < 300 and not re.search(r"[\s<>\"']", v):
        return v
    return ""


def _day_arg(v):                                                     # noqa: F811 -- S1236: today too
    d = _iso_day(v) if v else None
    if d and d == _today().isoformat():
        return d
    return _s1236_day_arg_was(v)


def _s1236_only(day, sid):
    """The morning view of one day with one slip alone (None when that slip is not on the day)."""
    db = AR.get_db()
    v = morning_view(db, day)
    one = [s for s in v["todo"] if s["ref"] == "xp:%d" % sid]
    if not one:
        return None
    v = dict(v)
    v["todo"], v["skipped"], v["behind"] = one, [], []
    v["only"] = one[0]["no"]
    return v


# S794 fold: this was morning_page(), bound once under the name the step after it calls
def _s1362_morning_page_was():                                                  # noqa: F811 -- S1236: ?slip= one slip alone
    sid = request.args.get("slip") or ""
    if not sid.isdigit():
        return _s1236_page_was()
    gate = _staff_gate()
    if gate is not None:
        return gate
    day = _day_arg(request.args.get("day"))
    v = _s1236_only(day, int(sid))
    back = _s1236_back(request.args.get("back"))
    if v is None:
        return AR.page("<h2>Saamaan</h2><p class=muted>Yeh slip is din ke procedure slips mein nahi mili (ya Docterz mein nahi hai).</p>"
                       "{% if back %}<p><a href=\"{{back}}\">‹ Wapas</a></p>{% endif %}", back=back,
                       flow=AR._flow("Saamaan", back or url_for("s637_morning")))
    v["back"] = back
    return AR.page(MORNING_TPL, v=v, owner=_role() == "owner", dmy=_dmy, plain=_plain,
                   flow=AR._flow("Saamaan — slip %s" % v["only"], back or url_for("s637_morning", day=day)))


# S794 fold: this was morning_save(), bound once under the name the step after it calls
def _s1362_morning_save_was():                                                  # noqa: F811 -- S1236: back to where one slip was opened
    only = request.form.get("only") or ""
    if not only:
        return _s1236_save_was()
    gate = _staff_gate()
    if gate is not None:
        return gate
    db = AR.get_db()
    day = _day_arg(request.form.get("day"))
    back = _s1236_back(request.form.get("back"))
    try:
        msg = save_morning(db, day, request.form)
        db.commit()
        ok = True
    except ValueError as e:
        db.rollback()
        msg, ok = str(e) + " Kuch save nahi hua.", False
    flash(msg)
    if ok and back:
        return redirect(back)
    sid = "".join(x for x in (request.form.getlist("refs") or [""])[0].split(":")[-1:] if x.isdigit())
    return redirect(url_for("s637_morning", day=day, slip=sid or None, back=back or None))


def day_door():
    """GET /procroom/morning/api/day?day= -- read only: each procedure slip of the day, 'todo' or 'filled' ('nahi hua' left out)."""
    try:
        u = AR.current_user()
    except Exception:                                                # noqa: BLE001
        u = None
    if not u:
        return _open_json({"ok": False, "why": "signed out"}, 401)
    role = u["role"] or ""
    if role not in ("owner", "manager"):
        return _open_json({"ok": False, "why": "refused"}, 403)
    db = AR.get_db()
    if role != "owner" and not morning_on(db):
        return _open_json({"ok": False, "why": "off for the staff"})
    d = _iso_day(request.args.get("day") or "") or _today().isoformat()
    if d > _today().isoformat():
        return _open_json({"ok": True, "day": d, "slips": {}, "todo_n": 0})
    v = morning_view(db, d)
    if not v["ok"]:
        return _open_json({"ok": False, "why": "slip book not read"}, 503)
    slips = {s["ref"].split(":")[1]: ("filled" if s["saved"] else "todo") for s in v["todo"]}
    return _open_json({"ok": True, "day": d, "slips": slips, "todo_n": sum(1 for x in slips.values() if x == "todo")})


DESK_JS = r"""(function(){var lx=document.getElementById('lx');if(!lx)return;var ds=document.getElementById('day');
var strip=document.createElement('div');strip.id='s1236strip';strip.style.cssText='margin:6px 0;font-weight:700;color:#8a4b00';
var miss=document.getElementById('missing');if(miss&&miss.parentNode){miss.parentNode.insertBefore(strip,miss.nextSibling);}
var st={},dayNow='',tmr=null;function dv(){return (ds&&ds.value)||'';}
function paint(){Array.prototype.forEach.call(lx.querySelectorAll('.lr[data-sid]'),function(r){var sid=r.getAttribute('data-sid'),s=st[sid],a=r.querySelector('a.s1236');
if(!s){if(a){a.parentNode.removeChild(a);}return;}
if(!a){a=document.createElement('a');a.className='s1236';a.style.cssText='display:inline-block;margin:4px 0 0 0;padding:6px 12px;border-radius:8px;font-weight:700;text-decoration:none;font-size:14px';var t=r.querySelector('.t')||r;t.appendChild(document.createElement('br'));t.appendChild(a);}
a.href='/scanapp/procroom/morning?day='+encodeURIComponent(dayNow)+'&slip='+encodeURIComponent(sid)+'&back='+encodeURIComponent('/finance/slips/desk?day='+dayNow);
if(s==='filled'){a.textContent='Saamaan ✓';a.style.background='#e7f4ea';a.style.color='#1e6b3a';}else{a.textContent='Saamaan';a.style.background='#fff4e5';a.style.color='#8a4b00';}});}
function load(){var d=dv();fetch('/scanapp/procroom/morning/api/day'+(d?'?day='+encodeURIComponent(d):''),{credentials:'same-origin'}).then(function(r){return r.json();}).then(function(j){
if(!j||!j.ok){st={};strip.textContent='';paint();return;}st=j.slips||{};dayNow=j.day||d;strip.textContent=j.todo_n?('Saamaan baaki '+j.todo_n):'';paint();}).catch(function(){});}
function soon(){clearTimeout(tmr);tmr=setTimeout(load,1200);}
try{new MutationObserver(function(){paint();soon();}).observe(lx,{childList:true});}catch(e){}
if(ds){ds.addEventListener('change',soon);}
document.addEventListener('visibilitychange',function(){if(!document.hidden){load();}});
load();setInterval(load,60000);})();"""


def desk_js():
    from flask import Response
    r = Response(DESK_JS, mimetype="application/javascript")
    r.headers["Cache-Control"] = "no-cache"
    return r


def _s1236_fillnow():
    """His page: today's procedure slips still to fill, and the earlier days -- each a link to the same screen. '' when nothing waits."""
    from markupsafe import Markup, escape
    try:
        db = AR.get_db()
        d = _today().isoformat()
        v = morning_view(db, d)
        rows = [s for s in v["todo"] if not s["saved"]] if v["ok"] else []
        od = open_days(db) or []
    except Exception as ex:                                          # noqa: BLE001
        print("S1236 fill now: %s" % ex, file=sys.stderr)
        return Markup("")
    if not rows and not od:
        return Markup("")
    back = url_for("s634_page") if "s634_page" in AR.app.view_functions else ""
    h = ['<section class=box id=s1236fill aria-labelledby=s1236h><h3 id=s1236h>Fill now — the saamaan of the procedures</h3>']
    if rows:
        h.append('<div style="font-size:14px;margin:0 0 6px">Today:</div><div style="display:flex;flex-wrap:wrap;gap:8px">')
        for s in rows:
            h.append('<a class="btn small" href="%s">Slip %s · %s</a>' % (escape(url_for("s637_morning", day=d, slip=s["ref"].split(":")[1], back=back or None)),
                                                                        escape(s["no"]), escape(" + ".join(s["procs"]))))
        h.append('</div>')
    if od:
        h.append('<div style="font-size:14px;margin:8px 0 0">Earlier days: %s</div>' % " · ".join(
            '<a href="%s">%s (%d)</a>' % (escape(url_for("s637_morning", day=x["day"])), escape(_dmy(x["day"])[:5]), x["n"]) for x in od))
    h.append('<div class=muted style="font-size:13px;margin-top:6px">The same panel Shavez fills on the slips desk (Saamaan) and on Kal ke procedures.</div></section>')
    return Markup("".join(h))


# ====================================================================================================== S1238_PROC_ORDER_YUVIKA
# The owner, 17:57 IST 12-Dec-2026 (plan final 17:59; Sanjeevni's door opened for kind 'procroom' 18:19): when anything of the
# procedure room falls under his reorder level, his Procedure room page shows 'Order from Yuvika' -- the order message ready (items and
# quantities, NO rate), editable; 'Send from the reception phone' (Sanjeevni's door /finance/api/supplier-msg/queue, kind 'procroom',
# from his browser, on his tap -- never by itself) or 'Copy'. The order is kept first (proc_wa_order), listed under the card.
#   suggested quantity: twice the reorder level less the stock now, at least 1, whole units -- he edits the message as he likes.
#   Yuvika's number: the Vendors page (the first supplier named Yuvika... with a phone), read only; none -> the button stays off.
#   POST /procroom/order/keep   the owner: the order kept (the same text the same day is kept once; how copied / sent).
# One block, appended after S1236's; nothing above it is changed. Absent, the page is as before.
K_S1238 = "S1238"
S1238_VENDOR = "Yuvika Surgicals"
S1238_DDL = ("CREATE TABLE IF NOT EXISTS proc_wa_order(id INTEGER PRIMARY KEY, day TEXT NOT NULL, text TEXT NOT NULL, how TEXT NOT NULL "
             "DEFAULT '', by_whom TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '')")


def _s1238_phone(db):
    """Yuvika's WhatsApp number from the Vendors page (read only): 91 + ten digits, or ''."""
    try:
        for r in db.execute("SELECT name, phone FROM vendors WHERE LOWER(name) LIKE 'yuvika%' AND COALESCE(phone,'')<>'' ORDER BY id"):
            d = re.sub(r"\D", "", r["phone"] or "")
            if len(d) == 10:
                d = "91" + d
            if 11 <= len(d) <= 15:
                return d
    except sqlite3.Error:
        pass
    return ""


def _s1238_lines(db):
    """[(name, qty, unit)] -- each product under its reorder level: twice the level less the stock now, at least 1, whole units."""
    v = owner_view(db, ym=_ym())
    out = []
    for s in v["stock"]:
        if s.get("order") and s.get("stock") is not None and s.get("reorder") is not None:
            need = max(1, int(math.ceil(2 * float(s["reorder"]) - float(s["stock"]))))
            out.append((s["name"], need, s.get("unit") or ""))
    return out


def s1238_message(db):
    lines = _s1238_lines(db)
    if not lines:
        return ""
    body = "\n".join("%d. %s — %d %s" % (i, n, q, u) for i, (n, q, u) in enumerate(lines, 1))
    return "Dr Manoj Agarwal Clinic — procedure room order\nDate - %s\n\n%s" % (_today().strftime("%d-%m-%Y"), body)


def _s1238_kept(db, n=5):
    try:
        db.execute(S1238_DDL)
        return [dict(r) for r in db.execute("SELECT * FROM proc_wa_order ORDER BY id DESC LIMIT ?", (n,))]
    except sqlite3.Error:
        return []


S1238_JS = r"""<script>(function(){var ta=document.getElementById('s1238text'),sb=document.getElementById('s1238send'),cp=document.getElementById('s1238copy'),said=document.getElementById('s1238said');
if(!ta)return;var VEND=%(vend)s,TO=%(to)s,KEEP=%(keep)s;function say(s){if(said)said.textContent=s;}
function keep(how,then){var fd=new FormData();fd.append('text',ta.value);fd.append('how',how);fetch(KEEP,{method:'POST',body:fd,credentials:'same-origin',headers:{'X-Requested-With':'fetch'}})
.then(function(r){return r.json();}).then(function(j){then(j);}).catch(function(){then({ok:false});});}
function poll(id,k){if(k>40)return;setTimeout(function(){fetch('/finance/api/supplier-msg/status?id='+id,{credentials:'same-origin'}).then(function(r){return r.json();}).then(function(j){
if(j.status==='sent'){say('Sent from the reception phone ✓');}else if(j.status==='failed'){say('The reception phone could not send it ('+(j.error||'?')+') — it tries again; or Copy and send it.');poll(id,k+1);}else{poll(id,k+1);}}).catch(function(){poll(id,k+1);});},15000);}
if(cp){cp.addEventListener('click',function(){var s=ta.value;if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(s);}keep('copied',function(j){say(j.ok?'Copied — the order is kept.':'Copied (not kept: '+(j.error||'?')+').');});});}
if(sb){sb.addEventListener('click',function(){if(sb.disabled)return;if(!ta.value.trim()){say('The message is empty.');return;}sb.disabled=true;say('Sending…');
keep('sent',function(){fetch('/finance/api/supplier-msg/queue',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-Requested-With':'fetch'},
body:JSON.stringify({kind:'procroom',vendor:VEND,to:TO,text:ta.value})}).then(function(r){return r.json().catch(function(){return {ok:false,message:'the finance app did not answer ('+r.status+') — sign in to it once'};});})
.then(function(j){if(j.ok){say((j.already?'Already queued a moment ago':'Queued')+' for the reception phone — it goes out within a few minutes.');poll(j.id,0);}
else{say('Not sent: '+(j.message||j.error||'?')+' — Copy and send it.');sb.disabled=false;}}).catch(function(){say('Not sent (no answer) — Copy and send it.');sb.disabled=false;});});});}
})();</script>"""


def _s1238_order():
    """His page: 'Order from Yuvika' when anything is under its reorder level. '' otherwise."""
    from markupsafe import Markup, escape
    try:
        db = AR.get_db()
        msg = s1238_message(db)
        if not msg:
            return Markup("")
        to = _s1238_phone(db)
        kept = _s1238_kept(db)
    except Exception as ex:                                          # noqa: BLE001
        print("S1238 order card: %s" % ex, file=sys.stderr)
        return Markup("")
    h = ['<section class=box id=s1238order aria-labelledby=s1238h><h3 id=s1238h>Order from Yuvika — under your reorder level</h3>',
         '<textarea id=s1238text rows=%d style="width:100%%;font:inherit;font-size:14px;padding:8px;border:1px solid #c9d2dc;border-radius:8px">%s</textarea>'
         % (min(14, msg.count("\n") + 2), escape(msg)),
         '<div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:8px">']
    if to:
        h.append('<button type=button class=btn id=s1238send>Send from the reception phone</button>')
    else:
        h.append('<button type=button class=btn disabled>Send from the reception phone</button>')
    h.append('<button type=button class="btn small" id=s1238copy>Copy the message</button></div>')
    h.append('<div class=muted style="font-size:13px;margin-top:6px" id=s1238said>%s</div>' % (
        "Goes on WhatsApp from the reception phone to Yuvika on your tap; the order is kept first. No rates in it." if to
        else "No WhatsApp number for Yuvika on the Vendors page — add it there, or Copy and send it."))
    if kept:
        h.append('<div style="font-size:13px;margin-top:8px"><b>Orders kept:</b> %s</div>' % " · ".join(
            "%s (%s)" % (escape(_dmy(k["day"])[:5]), escape(k["how"] or "kept")) for k in kept))
    h.append(S1238_JS % {"vend": json.dumps(S1238_VENDOR), "to": json.dumps(to), "keep": json.dumps(url_for("s1238_keep"))})
    h.append("</section>")
    return Markup("".join(h))


def s1238_keep_post():
    db = AR.get_db()
    text = (request.form.get("text") or "").replace("\r\n", "\n").strip()[:2000]
    how = (request.form.get("how") or "")[:20]
    if not text:
        return jsonify(ok=False, error="empty")
    db.execute(S1238_DDL)
    day = _today().isoformat()
    same = db.execute("SELECT id FROM proc_wa_order WHERE day=? AND text=?", (day, text)).fetchone()
    if same:
        db.execute("UPDATE proc_wa_order SET how=? WHERE id=?", (how, same["id"]))
        oid = same["id"]
    else:
        oid = db.execute("INSERT INTO proc_wa_order(day, text, how, by_whom, at) VALUES(?,?,?,?,?)", (day, text, how, _who(), _now())).lastrowid
    db.commit()
    return jsonify(ok=True, id=oid)


# ================================================================ S1241_PROC_SAAMAAN_TODAY (the Scan App's S679, 12-Dec-2026, his report 20:45: slip 1719, a B/E fibre
# slab done today, had no 'Saamaan' on the slips desk). The cause, read live: Docterz's report of the day had come in, it had no procedure
# line for that patient's ID, so fin_day marked the slip confirmed=False -- 'nahi hua' -- and Kal ke procedures, the desk's door and Fill now
# all left it out. Docterz's word is the NEXT morning's judge, not the same day's: a slip of TODAY is never judged by it (S1236's own
# promise: 'available as soon as he makes the slip'); and a slip whose saamaan is already saved is never hidden, whatever Docterz says.
# Earlier days keep the S637 rule (Docterz confirms) for slips not saved. One wrapper on fin_day; morning_view, save_morning, the day door
# and Fill now read through it. Read only; no table, no data step.
K_S1241 = "S1241"


def fin_day(day, usable):                                            # noqa: F811 -- S1241: today never 'nahi hua'; a saved slip never hidden
    fd = _s1241_fin_day_was(day, usable)
    try:
        if not fd.get("ok"):
            return fd
        today = _today().isoformat()
        db = None
        for s in fd.get("slips") or []:
            if s.get("confirmed") is not False:
                continue
            if str(day) >= today:
                s["confirmed"], s["s1241"] = None, "today"
                continue
            if db is None:
                db = AR.get_db()
            if saved_use(db, s["ref"])[0] is not None:
                s["confirmed"], s["s1241"] = None, "saved"
    except Exception as ex:                                          # noqa: BLE001 -- the old judgement stands
        print("procroom S1241: %s" % ex, file=sys.stderr)
    return fd


# ====================================================================================================== S1362_PROCROOM_ORDER_DEFAULTS
# S1362 (Scan App S711, 15-Dec-2026). The owner's FINAL 11:15 IST on mock-up v6 (canvas GdvJuByneS8KAXPteykjVG: Main . Order .
# Check . Consumption . Slip + the console note), his words 10:0x-11:15: "the same flow as the stationery page" for the procedure room
# -- Yuvika's challans are handwritten; consumption per procedure, set by him ONCE (pack size + what one procedure uses), then changed
# for a patient on the slip by him or Shavez; "make all pages in simple English only". Behind ONE switch, procroom.new_on (absent =
# OFF; his Switches card). One block, appended; nothing above it is changed. Absent or OFF, every screen is as before.
#  1 THE STOCK PAGE /procroom/stock (the owner always; Shavez while ON; /procroom shows it to the owner while ON, ?view=old the old
#    page): one table -- Item . Stock . Used a month . Lasts (in days under a month) . Reorder below . Order (- n +); the order list
#    (items running low already in it) -> "Make the order"; "Received without a challan"; the open orders; the links to the items to
#    fill and the challans to check.
#  2 THE ORDER PAGE /procroom/order/<id>: Item . Order . Came . Still to come; the message (no rates); the steps -- 1 send it (the
#    reception phone through Sanjeevni's door, kind 'procroom', or Copy / Print), 2 the challan came: check it, 3 it closes by itself
#    when the checked challans bring everything (a close for a refusal).
#  3 THE CHECK /procroom/check/<paper>?order=<id>: the scanned challan's photo and its lines -- filled in from the order (handwritten,
#    so nothing to read), each with where it goes; one Save (the desk's own save_lines) -> the order updated.
#  4 DEFAULTS PER PROCEDURE /procroom/defaults (the owner): every procedure on his rate list, its own items: the rate list's kit lines
#    (size x rolls, a choice, a tick) and any item he adds; the pack size once per item (a bottle of 100 ml); "filled in" or "only
#    when used"; "copy from another procedure".
#  5 THE SLIP'S ITEMS PANEL (Kal ke procedures / the desk's tap / Fill now, while ON): in simple English; a slip not yet saved starts
#    from his default for its procedure (instead of the last saved amounts); the items he added to a procedure are lines of their own;
#    a use in ml / g / m is taken off the stock through the pack size.
#  6 HIS COMMAND CONSOLE: GET /procroom/api/console -- an order made not sent, sent and waiting, SHORT, received in full today,
#    challans to check, stock nil / below reorder, items still to fill (the parent places the lines on his console).
K_S1362 = "S1362"
SWITCH_S1362 = "procroom.new_on"                                      # absent = OFF
DONE_HOW_S1362 = ("sent", "copied", "printed")
NONE_UNITS_S1362 = ("ml", "g", "m", "cm")                             # a use in these needs the item's pack size, else it cannot be said
PACK_UNITS_S1362 = ("ml", "g", "m", "cm", "piece", "tablet", "sheet")
RECV_SUPPLIER_S1362 = "Received without a challan"
S1362_DDL = (
    "CREATE TABLE IF NOT EXISTS proc_order(id INTEGER PRIMARY KEY, day TEXT NOT NULL, supplier TEXT NOT NULL DEFAULT '', "
    "by_whom TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '', how TEXT NOT NULL DEFAULT 'made', text TEXT NOT NULL DEFAULT '', "
    "closed_at TEXT NOT NULL DEFAULT '', closed_by TEXT NOT NULL DEFAULT '', closed_why TEXT NOT NULL DEFAULT '', voided_at TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS proc_order_line(id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL, item_id INTEGER, "
    "name TEXT NOT NULL DEFAULT '', qty REAL NOT NULL, unit TEXT NOT NULL DEFAULT '')",
    "CREATE INDEX IF NOT EXISTS proc_order_line_o ON proc_order_line(order_id)",
    "CREATE TABLE IF NOT EXISTS proc_order_paper(id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL, bill_id INTEGER NOT NULL, "
    "bill_created_at TEXT NOT NULL DEFAULT '', by_whom TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '', voided_at TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS proc_default(id INTEGER PRIMARY KEY, pkey TEXT NOT NULL, lkey TEXT NOT NULL, item_id INTEGER, "
    "name TEXT NOT NULL DEFAULT '', size TEXT NOT NULL DEFAULT '', qty REAL, unit TEXT NOT NULL DEFAULT '', how TEXT NOT NULL DEFAULT 'fill', "
    "by_whom TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '', voided_at TEXT NOT NULL DEFAULT '')",
    "CREATE INDEX IF NOT EXISTS proc_default_p ON proc_default(pkey)",
    "CREATE TABLE IF NOT EXISTS proc_pack(item_id INTEGER PRIMARY KEY, qty REAL NOT NULL, unit TEXT NOT NULL DEFAULT '', "
    "by_whom TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '')",
)


def s1362_ensure(db):
    for s in S1362_DDL:
        db.execute(s)
    db.commit()


def s1362_ensure_path(db_path):
    con = sqlite3.connect(db_path, timeout=3)
    try:
        s1362_ensure(con)
    finally:
        con.close()
    return "proc_order, proc_order_line, proc_order_paper, proc_default, proc_pack"


def s1362_on(db):
    return (_setting(db, SWITCH_S1362, "off") or "").strip().lower() == "on"


def s1362_ok(db, role=None):
    role = _role() if role is None else role
    return role == "owner" or (role == "manager" and s1362_on(db))


def _s1362_rows(db, sql, args=()):
    try:
        return [dict(r) for r in db.execute(sql, args)]
    except sqlite3.Error:
        return []


def _s1362_n(x):
    return "—" if x is None else _plain(round(float(x), 2))


# ---------------------------------------------------------------- pack sizes: a use in ml / g / m taken off the stock in packs
def s1362_packs(db):
    return {r["item_id"]: r for r in _s1362_rows(db, "SELECT * FROM proc_pack")}


def _s1362_pack(db, iid):
    try:
        c = g.get("_s1362_packs")
        if c is None:
            c = s1362_packs(db)
            g._s1362_packs = c
    except Exception:                                                # noqa: BLE001 -- outside a request
        c = s1362_packs(db)
    return c.get(iid)


def _in_unit(db, it, qty, unit):                                     # noqa: F811 -- S1362: a use in a pack's own unit
    try:
        if qty is not None and unit and unit != it.get("unit") and not (unit == "pair" and it.get("unit") == "box"):
            pk = _s1362_pack(db, it.get("id"))
            if pk and pk["qty"] and (pk["unit"] or "") == unit:
                return qty / pk["qty"]
            if unit in NONE_UNITS_S1362:
                return None
    except Exception as ex:                                          # noqa: BLE001
        print("procroom S1362 unit: %s" % ex, file=sys.stderr)
    return _s1362_in_unit_was(db, it, qty, unit)


# ---------------------------------------------------------------- 1 the stock page
GROUPS_S1362 = (("cast", "Casting"), ("dress", "Dressing & disposables"), ("inj", "Injections & lotions"))


def _s1362_grp(name):
    n = " " + norm(name) + " "
    if any(w in n for w in (" fibrecast ", " cast padding ", " roller ", " stockinet", " gypsona ", " pop ", " plaster ")):
        return "cast"
    if any(w in n for w in (" lox ", " anawin ", " betadine ", " savlon ", " histocal", " inj ", " vial ", " lotion ", " scrub ")):
        return "inj"
    return "dress"


def s1362_open_orders(db):
    return _s1362_rows(db, "SELECT * FROM proc_order WHERE closed_at='' AND voided_at='' ORDER BY id DESC")


def _s1362_papers(db, oid):
    out = []
    for p in _s1362_rows(db, "SELECT * FROM proc_order_paper WHERE order_id=? AND voided_at='' ORDER BY id", (oid,)):
        b = db.execute("SELECT * FROM bills WHERE id=?", (p["bill_id"],)).fetchone()
        if b is not None and (b["created_at"] or "") == (p["bill_created_at"] or ""):
            out.append(b)
    return out


def s1362_order_lines(db, o):
    """One order, line by line: ordered, came (the lines saved on the challans checked against it), still to come."""
    got = {}
    for b in _s1362_papers(db, o["id"]):
        for l in saved_lines(db, b):
            if l["item_id"]:
                got[l["item_id"]] = got.get(l["item_id"], 0) + (l["qty"] or 0)
    out = []
    for l in _s1362_rows(db, "SELECT * FROM proc_order_line WHERE order_id=? ORDER BY id", (o["id"],)):
        c = got.get(l["item_id"], 0) if l["item_id"] else 0
        out.append({"item_id": l["item_id"], "name": l["name"], "unit": l["unit"], "want": l["qty"], "came": c,
                    "left": max(0.0, round((l["qty"] or 0) - c, 3))})
    return out


def s1362_settle(db):
    """An open order whose checked challans brought every line closes by itself."""
    n = 0
    for o in s1362_open_orders(db):
        ls = s1362_order_lines(db, o)
        if ls and _s1362_papers(db, o["id"]) and all(l["left"] <= 0 for l in ls):
            db.execute("UPDATE proc_order SET closed_at=?, closed_by='auto', closed_why='everything came' WHERE id=? AND closed_at=''",
                       (_now(), o["id"]))
            _audit(db, "proc_order_closed", {"id": o["id"], "by": "auto"})
            n += 1
    if n:
        db.commit()
    return n


def s1362_fill_count(db):
    """Patient slips whose items are not saved yet: today's and the earlier days' (the same lists Fill now reads)."""
    n = 0
    try:
        v = morning_view(db, _today().isoformat())
        if v.get("ok"):
            n += len([s for s in v["todo"] if not s.get("saved")])
        n += sum(x["n"] for x in (open_days(db) or []))
    except Exception as ex:                                          # noqa: BLE001
        print("procroom S1362 fill count: %s" % ex, file=sys.stderr)
    return n


def s1362_stock(db):
    """The stock page's rows, grouped: stock now, used in the last 30 days, how long it lasts, the flag, the suggested order."""
    items = item_rows(db)
    byid = {i["id"]: i for i in items}
    uses = use_rows(db)
    st = stock_view(db, items, counted_rows(db), uses)
    since = (_today() - datetime.timedelta(days=30)).isoformat()
    used30 = {}
    for u in uses:
        it = byid.get(u["item_id"])
        if it is None or (u["day"] or "") < since:
            continue
        v = _in_unit(db, it, u["qty"], u["unit"])
        if v is not None:
            used30[it["id"]] = used30.get(it["id"], 0) + v
    on_order = {}
    for o in s1362_open_orders(db):
        for l in s1362_order_lines(db, o):
            if l["item_id"] and l["left"] > 0:
                on_order[l["item_id"]] = on_order.get(l["item_id"], 0) + l["left"]
    box = _box(db)
    rows = []
    for r in st:
        it = byid[r["id"]]
        s, u30 = r["stock"], used30.get(r["id"], 0)
        pk = _s1362_pack(db, r["id"])
        glv = _is_gloves(it) and box
        if s is None:
            sw = "not counted yet" if not r.get("count") else ("set the gloves box size" if _is_gloves(it) else "set its pack size (Defaults)")
        elif s <= 0:
            sw = "nil"
        elif glv:
            sw = gloves_word(s, box)
        else:
            sw = "%s %s" % (_s1362_n(s), it["unit"]) + ((" (%s %s)" % (_s1362_n(s * pk["qty"]), pk["unit"])) if (pk and pk["qty"]) else "")
        uw = "—"
        if u30:
            uw = pairs_word(u30 * box) if glv else ("%s %s" % (_s1362_n(u30), it["unit"]))
        lasts, days = "—", None
        if s is not None and s > 0 and u30 > 0:
            days = s / (u30 / 30.0)
            lasts = ("%d day%s" % (int(days), "" if int(days) == 1 else "s")) if days < 30 else ("%.1f months" % (days / 30.0))
        flag, sub = 0, ""
        if s is not None and s <= 0:
            flag, sub = 2, "stock nil"
        elif r.get("order"):
            flag, sub = 1, "below your reorder level"
        elif days is not None and days < 30:
            flag, sub = 1, "runs out within a month"
        sug = 0
        if flag and r["id"] not in on_order:
            if it["reorder"] is not None and s is not None:
                sug = max(1, int(math.ceil(2 * float(it["reorder"]) - max(0.0, s))))
            elif u30:
                sug = max(1, int(math.ceil(u30 - max(0.0, s or 0))))
            else:
                sug = 1
        rows.append({"id": r["id"], "name": it["name"], "unit": it["unit"], "grp": _s1362_grp(it["name"]), "stock": sw, "used": uw,
                     "lasts": lasts, "low": _s1362_n(it["reorder"]) if it["reorder"] is not None else "—", "flag": flag, "sub": sub,
                     "sug": sug, "on_order": _s1362_n(on_order[r["id"]]) if r["id"] in on_order else ""})
    groups = []
    for k, lab in GROUPS_S1362:
        gr = [x for x in rows if x["grp"] == k]
        gr.sort(key=lambda x: (-x["flag"], x["name"].lower()))
        if gr:
            groups.append({"name": lab, "rows": gr})
    return groups


S1362_CSS = """<style>
.s1362{font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#1C1C1A;max-width:1200px}
.s1362 h2{margin:0;font-size:26px}.s1362 .lead{font-size:14px;color:#5C5C57;margin:2px 0 12px}
.s1362 .wrap{display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start}
.s1362 .l{flex:999 1 620px;min-width:0;display:flex;flex-direction:column;gap:12px}
.s1362 .r{flex:1 1 340px;display:flex;flex-direction:column;gap:12px}
.s1362 .card2{background:#FFFFFF;border:1px solid #E2E2DC;border-radius:14px;padding:14px;display:flex;flex-direction:column;gap:8px}
.s1362 table{width:100%;border-collapse:collapse;font-size:15px}
.s1362 th{text-align:left;font-size:15px;font-weight:700;color:#2A2A27;padding:8px;background:none;border-bottom:1px solid #ECECE6}
.s1362 td{padding:9px 8px;border-top:1px solid #F0F0EA;vertical-align:middle}.s1362 .n{text-align:right;white-space:nowrap}
.s1362 .gh td{background:#F6F6F3;font-weight:700;font-size:14px;color:#5C5C57;text-transform:uppercase;letter-spacing:.04em}
.s1362 .sub{font-size:12px;color:#A14A06}.s1362 .s{font-size:13px;color:#5C5C57}
.s1362 .qb{width:36px;height:36px;border-radius:8px;border:1px solid #CFCFC8;background:#FFFFFF;font-size:18px;font-weight:700;cursor:pointer}
.s1362 .qv{display:inline-block;min-width:28px;text-align:center;font-weight:700}
.s1362 .b1{min-height:46px;border:0;border-radius:12px;background:#0F5F5F;color:#FFFFFF;font-size:15px;font-weight:600;cursor:pointer;padding:0 18px}
.s1362 .b1:disabled{background:#B5B9B9}.s1362 .bo{background:#C8792E}
.s1362 .b2{min-height:42px;border-radius:10px;border:1px solid #0F5F5F;background:#FFFFFF;color:#0F5F5F;font-size:14px;font-weight:600;cursor:pointer;padding:0 14px}
.s1362 .chip{display:inline-flex;align-items:center;min-height:40px;padding:0 14px;border-radius:10px;background:#FFF4E5;color:#8A4B0B;font-weight:700;text-decoration:none;font-size:14px}
.s1362 .chip.ok{background:#E8F4EC;color:#1E6B3A}.s1362 .lk{font-size:14px}
.s1362 input,.s1362 select{font:inherit;font-size:15px;min-height:40px;border:1px solid #CFCFC8;border-radius:8px;padding:0 8px;box-sizing:border-box}
.s1362 .msg{background:#E6F2EE;border-radius:14px;padding:12px 14px;font-size:14px;white-space:pre-line}
.s1362 .done{background:#E8F4EC;border:1px solid #A9D3B5;border-radius:14px;padding:14px 16px;display:flex;flex-direction:column;gap:6px;margin-bottom:14px}
.s1362 .done b{font-size:17px;color:#1E6B3A}.s1362 .st{font-size:14px;font-weight:700}
.s1362 .b3{display:flex;align-items:center;justify-content:center;min-height:42px;border-radius:10px;background:#C8792E;color:#FFFFFF;font-size:14px;font-weight:700;text-decoration:none}
@media print{body *{visibility:hidden}#s1362msg,#s1362msg *{visibility:visible}#s1362msg{position:absolute;left:0;top:0;width:100%}}
</style>"""

# S794 fold: S1362_STOCK_TPL's final text written once (its later edits folded in).
S1362_STOCK_TPL = '<style>\n.s1362{font-family:system-ui,-apple-system,\'Segoe UI\',Roboto,sans-serif;color:#1C1C1A;max-width:1200px}\n.s1362 h2{margin:0;font-size:26px}.s1362 .lead{font-size:14px;color:#5C5C57;margin:2px 0 12px}\n.s1362 .wrap{display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start}\n.s1362 .l{flex:999 1 620px;min-width:0;display:flex;flex-direction:column;gap:12px}\n.s1362 .r{flex:1 1 340px;display:flex;flex-direction:column;gap:12px}\n.s1362 .card2{background:#FFFFFF;border:1px solid #E2E2DC;border-radius:14px;padding:14px;display:flex;flex-direction:column;gap:8px}\n.s1362 table{width:100%;border-collapse:collapse;font-size:15px}\n.s1362 th{text-align:left;font-size:15px;font-weight:700;color:#2A2A27;padding:8px;background:none;border-bottom:1px solid #ECECE6}\n.s1362 td{padding:9px 8px;border-top:1px solid #F0F0EA;vertical-align:middle}.s1362 .n{text-align:right;white-space:nowrap}\n.s1362 .gh td{background:#F6F6F3;font-weight:700;font-size:14px;color:#5C5C57;text-transform:uppercase;letter-spacing:.04em}\n.s1362 .sub{font-size:12px;color:#A14A06}.s1362 .s{font-size:13px;color:#5C5C57}\n.s1362 .qb{width:36px;height:36px;border-radius:8px;border:1px solid #CFCFC8;background:#FFFFFF;font-size:18px;font-weight:700;cursor:pointer}\n.s1362 .qv{display:inline-block;min-width:28px;text-align:center;font-weight:700}\n.s1362 .b1{min-height:46px;border:0;border-radius:12px;background:#0F5F5F;color:#FFFFFF;font-size:15px;font-weight:600;cursor:pointer;padding:0 18px}\n.s1362 .b1:disabled{background:#B5B9B9}.s1362 .bo{background:#C8792E}\n.s1362 .b2{min-height:42px;border-radius:10px;border:1px solid #0F5F5F;background:#FFFFFF;color:#0F5F5F;font-size:14px;font-weight:600;cursor:pointer;padding:0 14px}\n.s1362 .chip{display:inline-flex;align-items:center;min-height:40px;padding:0 14px;border-radius:10px;background:#FFF4E5;color:#8A4B0B;font-weight:700;text-decoration:none;font-size:14px}\n.s1362 .chip.ok{background:#E8F4EC;color:#1E6B3A}.s1362 .lk{font-size:14px}\n.s1362 input,.s1362 select{font:inherit;font-size:15px;min-height:40px;border:1px solid #CFCFC8;border-radius:8px;padding:0 8px;box-sizing:border-box}\n.s1362 .msg{background:#E6F2EE;border-radius:14px;padding:12px 14px;font-size:14px;white-space:pre-line}\n.s1362 .done{background:#E8F4EC;border:1px solid #A9D3B5;border-radius:14px;padding:14px 16px;display:flex;flex-direction:column;gap:6px;margin-bottom:14px}\n.s1362 .done b{font-size:17px;color:#1E6B3A}.s1362 .st{font-size:14px;font-weight:700}\n.s1362 .b3{display:flex;align-items:center;justify-content:center;min-height:42px;border-radius:10px;background:#C8792E;color:#FFFFFF;font-size:14px;font-weight:700;text-decoration:none}\n@media print{body *{visibility:hidden}#s1362msg,#s1362msg *{visibility:visible}#s1362msg{position:absolute;left:0;top:0;width:100%}}\n</style><div class=s1362 id=s1362stock>\n<h2>Procedure room — stock</h2>\n<p class=lead>Stock = the last count + what came − what the procedures used. {% if owner and not on %}<b style="color:#8A4B0B">Off for Shavez — you are seeing it first (Switches card).</b>{% endif %}</p>\n{% set m = s1410_tiles() if s1410_tiles is defined else none %}{% if m %}\n<style>\n#s1410t{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:0 0 14px}\n#s1410t a{display:flex;flex-direction:column;gap:4px;padding:14px 16px;border-radius:12px;text-decoration:none;color:#1f2733;border:1px solid #e3e6ea;background:#fff;min-height:44px}\n#s1410t a:hover{border-color:#1d5fa8}#s1410t .tl{font-size:13px;font-weight:600;color:#4a5361;text-transform:uppercase}\n#s1410t .tb{font-size:26px;font-weight:700}#s1410t .ts{font-size:13px;color:#4a5361}#s1410t .red{color:#b42318}\n#s1410y{background:#fff;border:1px solid #E2E2DC;border-radius:14px;margin-top:12px}#s1410y>summary{cursor:pointer;font-size:17px;font-weight:700;padding:14px}\n#s1410y .in{padding:0 14px 14px;overflow-x:auto}#s1410y table{min-width:640px}#s1410y tr.yr td{font-weight:700;border-top:2px solid #c9ced6}\n</style>\n{% set mlink = url_for(\'s634_page\', view=\'old\', ym=m.ym) ~ \'#m\' ~ m.ym %}\n<nav id=s1410t aria-label="At a glance">\n<a href="{{mlink}}" data-t=spent style="background:#eef4fb;border-color:#c8d9ee"><span class=tl>Spent this month</span><span class=tb>{{s1410_rs(m.cur.bought)}}</span><span class=ts>{{m.cur.nch}} dealer challan{{\'\' if m.cur.nch == 1 else \'s\'}} counted{% if m.cur.norate %} · rates still to come on {{m.cur.norate}}{% endif %}</span></a>\n<a href="{{mlink}}" data-t=rev style="background:#eefaf2;border-color:#c5e8d0"><span class=tl>Procedure revenue</span>{% if m.cur.procs is not none %}<span class=tb>{{s1410_rs(m.cur.ili + m.cur.other)}}</span><span class=ts>ILI {{s1410_rs(m.cur.ili)}} · others {{s1410_rs(m.cur.other)}}</span>{% else %}<span class=tb>—</span><span class=ts>{{\'the slip book could not be read\' if not m.book_ok else \'not counted yet\'}}</span>{% endif %}</a>\n<a href="{{mlink}}" data-t=done><span class=tl>Procedures done</span><span class=tb>{{m.cur.procs if m.cur.procs is not none else \'—\'}}</span><span class=ts>{{m.cur.cast_n}} casts / slabs · {{m.cur.ili_n}} ILI · {{m.cur.other_n}} other</span></a>\n<a href="#s1362form" data-t=fib style="background:#fff7f2;border-color:#f5cdb5"><span class=tl style="color:#9a3412">Fibrecast in stock today</span>\n<span style="display:grid;grid-template-columns:auto auto;gap:2px 12px;font-size:16px;align-items:baseline">{% for f in m.fib %}<span>{{f.size}}</span><span style="text-align:right;font-weight:700" class="{{\'red\' if f.red}}" data-fib="{{f.size}}">{{f.word}}</span>{% endfor %}</span>\n<span class=ts style="color:#9a3412">{% if not m.fib_counted %}after your first count · {% endif %}a size under its reorder level turns red</span></a>\n<a href="{{url_for(\'s1362_check\', bid=waiting[0].id, order=guess or None) if waiting else url_for(\'s634_page\', view=\'old\') ~ \'#s831start\'}}" data-t=wait style="background:#fffbeb;border-color:#f3e0a6"><span class=tl style="color:#92400e">Waiting for you</span><span class=tb>{{m.wait_n}}</span><span class=ts style="color:#92400e">{{m.wait_words}}</span></a>\n<a href="{{url_for(\'s637_morning\')}}" data-t=morning><span class=tl>Morning screen</span><span class=tb>{{m.mo.n if m.mo.n is not none else \'—\'}}</span><span class=ts>{{m.mo.words}}</span></a>\n</nav>{% endif %}\n<div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px">\n{% if fill_n %}<a class=chip href="{{url_for(\'s637_morning\')}}">Items to fill — {{fill_n}} slip{{\'\' if fill_n == 1 else \'s\'}} ›</a>{% else %}<span class="chip ok">Items of every slip filled ✓</span>{% endif %}\n{% if waiting %}<a class=chip href="{{url_for(\'s1362_check\', bid=waiting[0].id, order=guess or None)}}">Yuvika challan to check — {{waiting|length}} ›</a>{% endif %}\n{% if owner %}<a class=lk style="align-self:center" href="{{url_for(\'s1362_defaults\')}}">Defaults per procedure ›</a>\n<a class=lk style="align-self:center" href="{{url_for(\'s634_page\', view=\'old\')}}">Counts, settings and the month\'s bills (the old page) ›</a>{% endif %}\n</div>\n<form method=post action="{{url_for(\'s1362_make\')}}" id=s1362form>\n<div class=wrap><div class=l><div class=card2 style="padding:4px 6px;overflow-x:auto">\n<table style="min-width:640px"><tr><th>Item</th><th>Stock</th><th class=n>Used a month</th><th class=n>Lasts</th><th class=n>Reorder below</th><th style="text-align:center">Order</th></tr>\n{% for g in groups %}<tr class=gh><td colspan=6>{{g.name}}</td></tr>\n{% for r in g.rows %}<tr data-id="{{r.id}}" data-name="{{r.name}}" data-unit="{{r.unit}}"{% if r.sug %} style="background:#FFFBF5"{% endif %}>\n<td><div style="font-weight:500">{{r.name}}</div>{% if r.sub %}<div class=sub>{{r.sub}}</div>{% endif %}{% if r.on_order %}<div class=s>on order: {{r.on_order}} still to come</div>{% endif %}</td>\n<td style="{{\'color:#A14A06;font-weight:600\' if r.flag else \'\'}}">{{r.stock}}</td><td class=n>{{r.used}}</td><td class=n>{{r.lasts}}</td><td class=n>{{r.low}}</td>\n<td style="text-align:center;white-space:nowrap"><button type=button class=qb data-d="-1" aria-label="Less">−</button> <span class=qv>{{r.sug or 0}}</span> <button type=button class=qb data-d="1" aria-label="More">+</button><input type=hidden name="q{{r.id}}" value="{{r.sug or \'\'}}"></td></tr>{% endfor %}{% endfor %}\n</table></div></div>\n<div class=r>\n<div class=card2><span style="font-size:17px;font-weight:700">Order list — {{supplier}}</span>\n<div id=s1362list class=s style="white-space:pre-line;font-size:14px;color:#1C1C1A"></div>\n<button class="b1 bo" id=s1362make>Make the order</button>\n<span class=s>Items running low are already in the list — change them with − and +. No rates are shown.</span></div>\n</div></div></form>\n{% if m %}<details id=s1410y><summary>Expenses and revenue — financial year {{m.fy}}-{{\'%02d\' % ((m.fy + 1) % 100)}}</summary><div class=in>\n<table><tr><th>Month</th><th class=n>Bought ₹</th><th class=n>Procedures</th><th class=n>ILI revenue ₹</th><th class=n>Other procedures ₹</th><th class=n>Revenue less bought ₹</th></tr>\n{% for x in m.months|reverse %}<tr data-ym="{{x.ym}}"><td><a class=lk href="{{url_for(\'s634_page\', view=\'old\', ym=x.ym)}}#m{{x.ym}}">{{x.short}} ›</a>{% if x.norate %}<div class=sub>rates still to come on {{x.norate}} challan{{\'\' if x.norate == 1 else \'s\'}}</div>{% endif %}</td><td class=n>{{s1410_n(x.bought)}}</td><td class=n>{{x.procs if x.procs is not none else \'—\'}}</td><td class=n>{{s1410_n(x.ili)}}</td><td class=n>{{s1410_n(x.other)}}</td><td class=n>{{s1410_n(x.less)}}</td></tr>{% endfor %}\n<tr class=yr id=s1410yr><td>Year so far</td><td class=n>{{s1410_n(m.year.bought)}}</td><td class=n>{{m.year.procs if m.year.procs is not none else \'—\'}}</td><td class=n>{{s1410_n(m.year.ili)}}</td><td class=n>{{s1410_n(m.year.other)}}</td><td class=n>{{s1410_n(m.year.less)}}</td></tr></table>\n<p class=s style="margin:8px 0 0">Procedures and revenue are counted from {{s1410_dmy(m.floor)}}, when the morning screen began. Open a month to see what was bought and each procedure done.</p></div></details>{% endif %}\n<div class=wrap style="margin-top:12px"><div class=l>\n{% if orders %}<div class=card2><span style="font-size:17px;font-weight:700">Open orders</span>\n{% for o in orders %}<a class=lk href="{{url_for(\'s1362_order\', oid=o.id)}}">{{o.day}} · {{o.n}} item{{\'\' if o.n == 1 else \'s\'}} · {{o.state}} ›</a>{% endfor %}</div>{% endif %}\n</div><div class=r>\n<form method=post action="{{url_for(\'s1362_received\')}}" class=card2><span style="font-size:17px;font-weight:700">Received without a challan</span>\n<span class=s>Something came without an order or a challan (from Sanjeevni or anyone) — enter it here and it is added to the stock. Dr Manoj sees it.</span>\n{% for k in range(1, 4) %}<div style="display:flex;gap:6px;flex-wrap:wrap"><select name="i{{k}}" aria-label="Item" style="flex:1 1 200px"><option value="">— item —</option>{% for i in items %}<option value="{{i.id}}">{{i.name}}</option>{% endfor %}</select>\n<input name="q{{k}}" inputmode=decimal placeholder="Qty" aria-label="Quantity" style="width:80px"></div>{% endfor %}\n<input name=note placeholder="From whom (Sanjeevni, …)" aria-label="From whom">\n<button class=b1>Save — add to stock</button></form>\n</div></div>\n</div>\n<script>(function(){var F=document.getElementById(\'s1362form\');if(!F)return;var L=document.getElementById(\'s1362list\'),B=document.getElementById(\'s1362make\');\nfunction paint(){var out=[],n=0;Array.prototype.forEach.call(F.querySelectorAll(\'tr[data-id]\'),function(tr){var q=parseInt(tr.querySelector(\'input\').value||\'0\',10)||0;\ntr.querySelector(\'.qv\').textContent=q;tr.style.background=q?\'#FFFBF5\':\'\';if(q){n++;out.push(tr.getAttribute(\'data-name\')+\' — \'+q+\' \'+tr.getAttribute(\'data-unit\'));}});\nL.textContent=out.length?out.join(\'\\n\'):\'Nothing yet — press + on an item.\';B.disabled=!n;B.textContent=n?(\'Make the order — \'+n+\' item\'+(n==1?\'\':\'s\')+\' ›\'):\'Make the order\';}\nF.addEventListener(\'click\',function(e){var b=e.target.closest?e.target.closest(\'.qb\'):null;if(!b)return;var tr=b.closest(\'tr\'),i=tr.querySelector(\'input\');\nvar q=Math.max(0,(parseInt(i.value||\'0\',10)||0)+parseInt(b.getAttribute(\'data-d\'),10));i.value=q?String(q):\'\';paint();});\nF.addEventListener(\'submit\',function(){B.disabled=true;B.textContent=\'Making the order…\';});paint();})();</script>'


def _s1362_gate():
    db = AR.get_db()
    if not s1362_ok(db):
        abort(403)
    s1362_ensure(db)
    return db


def _s1362_flow(name, back=None):
    return AR._flow(name, back or url_for("s1362_stock"))


def s1362_order_word(db, o):
    ls = s1362_order_lines(db, o)
    came = any(l["came"] for l in ls)
    left = len([l for l in ls if l["left"] > 0])
    if (o["how"] or "made") not in DONE_HOW_S1362:
        st = "made, not sent yet"
    elif came:
        st = "sent · %d still to come" % left
    else:
        st = "sent · waiting"
    return ls, st


def s1362_stock_page():
    db = _s1362_gate()
    s1362_settle(db)
    orders = []
    for o in s1362_open_orders(db):
        ls, st = s1362_order_word(db, o)
        orders.append({"id": o["id"], "day": _dmy(o["day"])[:5], "n": len(ls), "state": st})
    sent = [o for o in s1362_open_orders(db) if (o["how"] or "made") in DONE_HOW_S1362]
    owner = _role() == "owner"
    return AR.page(S1362_STOCK_TPL, groups=s1362_stock(db), orders=orders, waiting=waiting_papers(db), guess=(sent[0]["id"] if sent else None),
                   fill_n=s1362_fill_count(db), items=[i for i in item_rows(db, ("active", "rare"))], supplier=SUPPLIER, owner=owner,
                   on=s1362_on(db), flow=AR._flow("Procedure room", url_for("s551_desk") if "s551_desk" in AR.app.view_functions else None))


def s1362_message(lines, day):
    body = "\n".join("%d. %s — %s %s" % (k, l["name"], _plain(l["qty"]), l["unit"]) for k, l in enumerate(lines, 1))
    return "Dr Manoj Agarwal Clinic — procedure room order\nDate - %s\n\n%s" % (_dmy(day), body)


def s1362_make_post():
    db = _s1362_gate()
    byid = {i["id"]: i for i in item_rows(db) if i["state"] != "retired"}
    lines = []
    for k, v in request.form.items():
        m = re.fullmatch(r"q(\d+)", k)
        q = _num(v)
        if m and q and q > 0 and int(m.group(1)) in byid:
            it = byid[int(m.group(1))]
            lines.append({"item_id": it["id"], "name": it["name"], "qty": q, "unit": it["unit"]})
    if not lines:
        flash("Nothing in the order — press + on an item first.")
        return redirect(url_for("s1362_stock"))
    lines.sort(key=lambda l: l["name"].lower())
    day = _today().isoformat()
    text = s1362_message(lines, day)
    same = db.execute("SELECT id FROM proc_order WHERE day=? AND text=? AND closed_at='' AND voided_at=''", (day, text)).fetchone()
    if same:
        return redirect(url_for("s1362_order", oid=same["id"]))
    oid = db.execute("INSERT INTO proc_order(day, supplier, by_whom, at, how, text) VALUES(?,?,?,?,'made',?)",
                     (day, SUPPLIER, _who(), _now(), text)).lastrowid
    for l in lines:
        db.execute("INSERT INTO proc_order_line(order_id, item_id, name, qty, unit) VALUES(?,?,?,?,?)", (oid, l["item_id"], l["name"], l["qty"], l["unit"]))
    _audit(db, "proc_order_made", {"id": oid, "lines": len(lines)})
    db.commit()
    return redirect(url_for("s1362_order", oid=oid))


def s1362_received_post():
    db = _s1362_gate()
    lines = []
    for k in range(1, 4):
        i, q = (request.form.get("i%d" % k) or "").strip(), _num(request.form.get("q%d" % k))
        if i or q is not None:
            lines.append({"item": i, "qty": q, "place": "proc"})
    try:
        if not lines:
            raise ValueError("Choose an item and type the quantity.")
        note = _clean(request.form.get("note"), 120)
        msg = add_slip(db, _today().isoformat(), RECV_SUPPLIER_S1362, ("from %s · " % note if note else "") + "entered by %s" % _who(), lines)
        db.commit()
        flash("Added to the stock — " + msg)
    except ValueError as e:
        db.rollback()
        flash(str(e) + " Nothing saved.")
    return redirect(url_for("s1362_stock"))


# ---------------------------------------------------------------- 2 the order page
S1362_ORDER_TPL = S1362_CSS + """<div class=s1362 id=s1362v data-order="{{o.id}}">
{% if checked %}<div class=done><b>Order updated ✓</b><span>{% for l in lines %}{{l.name}} — {{n(l.came)}} of {{n(l.want)}} came{% if l.left %}, <b style="color:#8A4B0B;font-size:14px">{{n(l.left)}} still to come</b>{% endif %}{{' · ' if not loop.last}}{% endfor %}</span>
<span class=s>The stock went up.{% if closed %} Everything came — the order closed by itself.{% else %} The order stays open until the rest comes.{% endif %}</span></div>{% endif %}
<h2>{% if closed %}Order closed{% elif o.how in done_how %}Order sent — waiting for it{% else %}Order made ✓{% endif %}</h2>
<p class=lead>{{o.supplier}} · {{day}} · {{o.by_whom}}{% if o.how == 'sent' %} · sent from the reception phone{% elif o.how in done_how %} · {{o.how}}{% endif %}{% if closed %} · {{o.closed_why or 'closed'}}{% endif %}</p>
<div class=wrap><div class=l>
<div class=card2 style="padding:4px 6px"><table><tr><th>Item</th><th class=n>Order</th><th class=n>Came</th><th class=n>Still to come</th></tr>
{% for l in lines %}<tr><td style="font-weight:500">{{l.name}}</td><td class=n>{{n(l.want)}} {{l.unit}}</td><td class=n>{{n(l.came)}}</td><td class=n{% if l.left %} style="color:#8A4B0B;font-weight:600"{% endif %}>{{n(l.left) if l.left else '0 ✓'}}</td></tr>{% endfor %}</table></div>
<div class=msg id=s1362msg>{{o.text}}</div>
{% if papers %}<div class=card2><span class=st>Challans checked against this order</span>{% for p in papers %}<a class=lk href="{{url_for('s1362_check', bid=p.id, order=o.id)}}">{{p.stamp}} · {{p.day}} — open the check again ›</a>{% endfor %}</div>{% endif %}
</div>
<div class=r>{% if not closed %}
<span style="font-size:16px;font-weight:700">What to do now</span>
<div class=card2><span class=st>1 · Send the order</span>
{% if send_to %}<button type=button class=b1 id=s1362send>Send from the reception phone</button>{% else %}<button type=button class=b1 disabled>Send from the reception phone</button><span class=s>No WhatsApp number for Yuvika on the Vendors page — Copy and send it.</span>{% endif %}
<div style="display:flex;gap:8px"><button type=button class=b2 id=s1362copy style="flex:1">Copy</button><button type=button class=b2 id=s1362print style="flex:1">Print</button></div>
<span class=s id=s1362said>WhatsApp goes from the reception phone to {{o.supplier}}. Rates are never sent.</span></div>
<div class=card2><span class=st>2 · The order came — scan Yuvika's challan</span><span class=s>Reception scans it. The challan is handwritten, so its lines come filled in from this order — check them against the photo, correct, then Save. The order updates.</span>
{% for p in waiting %}<a class=b3 href="{{url_for('s1362_check', bid=p.id, order=o.id)}}">Challan came — check it ({{p.stamp}} · {{p.day}}) ›</a>{% else %}<span class=s style="color:#8A8A85">No scanned challan waiting yet.</span>{% endfor %}</div>
<div class=card2><span class=st>3 · The order closes by itself</span><span class=s>When the checked challans bring every item, the order closes by itself. Anything short stays under 'Still to come'. The month's bill (WhatsApp photo) with rates stays on Dr Manoj's page.</span>
<form method=post action="{{url_for('s1362_close')}}" style="margin:4px 0 0"><input type=hidden name=id value="{{o.id}}">
<button style="background:none;border:0;padding:0;color:#5C5C57;font-size:12px;text-decoration:underline;cursor:pointer">Supplier refused? Close the order without the goods</button></form></div>
{% else %}<div class=card2><span class=s>Closed — kept in the history.</span></div>{% endif %}
<a class=lk href="{{url_for('s1362_stock')}}">‹ Procedure room — stock</a></div></div>
</div>
<script>(function(){var R=document.getElementById('s1362v');if(!R)return;var ID=R.getAttribute('data-order'),TXT={{o.text|tojson}},VEND={{o.supplier|tojson}},TO={{send_to|tojson}};
var said=document.getElementById('s1362said');function say(s){if(said)said.textContent=s;}
function mark(how){var fd=new FormData();fd.append('id',ID);fd.append('how',how);return fetch({{url_for('s1362_mark')|tojson}},{method:'POST',body:fd,credentials:'same-origin',headers:{'X-Requested-With':'fetch'}}).catch(function(){});}
var c=document.getElementById('s1362copy');if(c)c.addEventListener('click',function(){if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(TXT);}else{var t=document.createElement('textarea');t.value=TXT;document.body.appendChild(t);t.select();document.execCommand('copy');document.body.removeChild(t);}mark('copied');say('Copied — paste it in WhatsApp.');});
var p=document.getElementById('s1362print');if(p)p.addEventListener('click',function(){mark('printed');window.print();});
function poll(id,k){if(k>40)return;setTimeout(function(){fetch('/finance/api/supplier-msg/status?id='+id,{credentials:'same-origin'}).then(function(r){return r.json();}).then(function(j){
if(j.status==='sent'){say('Sent from the reception phone ✓');}else if(j.status==='failed'){say('The reception phone could not send it yet — it tries again; or Copy and send it.');poll(id,k+1);}else{poll(id,k+1);}}).catch(function(){poll(id,k+1);});},15000);}
var sb=document.getElementById('s1362send');if(sb)sb.addEventListener('click',function(){if(sb.disabled)return;sb.disabled=true;say('Sending…');
fetch('/finance/api/supplier-msg/queue',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-Requested-With':'fetch'},body:JSON.stringify({kind:'procroom',vendor:VEND,to:TO,text:TXT})})
.then(function(r){return r.json().catch(function(){return {ok:false,message:'('+r.status+')'};});}).then(function(j){if(j.ok){mark('sent');say('Queued for the reception phone — it goes out within a few minutes.');poll(j.id,0);}else{say('Not sent — Copy and send it. '+(j.message||j.error||''));sb.disabled=false;}})
.catch(function(){say('Not sent — Copy and send it.');sb.disabled=false;});});})();</script>"""


def _s1362_order_row(db, oid):
    o = db.execute("SELECT * FROM proc_order WHERE id=? AND voided_at=''", (oid,)).fetchone()
    if o is None:
        abort(404)
    return dict(o)


def s1362_order_view(oid):
    db = _s1362_gate()
    s1362_settle(db)
    o = _s1362_order_row(db, oid)
    closed = bool(o["closed_at"])
    papers = [{"id": b["id"], "stamp": _stamp(b), "day": _dmy(_pday(b))[:5]} for b in _s1362_papers(db, oid)]
    waiting = [] if closed else [dict(p, day=_dmy(p["day"])[:5]) for p in waiting_papers(db)]
    return AR.page(S1362_ORDER_TPL, o=o, lines=s1362_order_lines(db, o), closed=closed, day=_dmy(o["day"]), done_how=DONE_HOW_S1362,
                   send_to=_s1238_phone(db), papers=papers, waiting=waiting, checked=request.args.get("checked"),
                   n=_s1362_n, flow=_s1362_flow("Order"))


def s1362_mark_post():
    db = _s1362_gate()
    how = (request.form.get("how") or "").strip()
    oid = int(request.form.get("id") or 0) if str(request.form.get("id") or "").isdigit() else 0
    if how in DONE_HOW_S1362:
        rank = {"made": 0, "printed": 1, "copied": 2, "sent": 3}
        o = db.execute("SELECT how FROM proc_order WHERE id=?", (oid,)).fetchone()
        if o is not None and rank.get(how, 0) >= rank.get(o["how"] or "made", 0):
            db.execute("UPDATE proc_order SET how=? WHERE id=?", (how, oid))
            _audit(db, "proc_order_" + how, {"id": oid})
            db.commit()
    return jsonify(ok=True)


def s1362_close_post():
    db = _s1362_gate()
    oid = int(request.form.get("id") or 0) if str(request.form.get("id") or "").isdigit() else 0
    n = db.execute("UPDATE proc_order SET closed_at=?, closed_by=?, closed_why='closed without the goods' WHERE id=? AND closed_at=''",
                   (_now(), _who(), oid)).rowcount
    if n:
        _audit(db, "proc_order_closed", {"id": oid, "by": _who(), "why": "refused"})
        db.commit()
        flash("Order closed without the goods — kept in the history.")
    return redirect(url_for("s1362_order", oid=oid) if oid else url_for("s1362_stock"))


# ---------------------------------------------------------------- 3 the check of a scanned challan
# S794 fold: S1362_CHECK_TPL's final text written once (its later edits folded in).
S1362_CHECK_TPL = """<style>
.s1362{font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#1C1C1A;max-width:1200px}
.s1362 h2{margin:0;font-size:26px}.s1362 .lead{font-size:14px;color:#5C5C57;margin:2px 0 12px}
.s1362 .wrap{display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start}
.s1362 .l{flex:999 1 620px;min-width:0;display:flex;flex-direction:column;gap:12px}
.s1362 .r{flex:1 1 340px;display:flex;flex-direction:column;gap:12px}
.s1362 .card2{background:#FFFFFF;border:1px solid #E2E2DC;border-radius:14px;padding:14px;display:flex;flex-direction:column;gap:8px}
.s1362 table{width:100%;border-collapse:collapse;font-size:15px}
.s1362 th{text-align:left;font-size:15px;font-weight:700;color:#2A2A27;padding:8px;background:none;border-bottom:1px solid #ECECE6}
.s1362 td{padding:9px 8px;border-top:1px solid #F0F0EA;vertical-align:middle}.s1362 .n{text-align:right;white-space:nowrap}
.s1362 .gh td{background:#F6F6F3;font-weight:700;font-size:14px;color:#5C5C57;text-transform:uppercase;letter-spacing:.04em}
.s1362 .sub{font-size:12px;color:#A14A06}.s1362 .s{font-size:13px;color:#5C5C57}
.s1362 .qb{width:36px;height:36px;border-radius:8px;border:1px solid #CFCFC8;background:#FFFFFF;font-size:18px;font-weight:700;cursor:pointer}
.s1362 .qv{display:inline-block;min-width:28px;text-align:center;font-weight:700}
.s1362 .b1{min-height:46px;border:0;border-radius:12px;background:#0F5F5F;color:#FFFFFF;font-size:15px;font-weight:600;cursor:pointer;padding:0 18px}
.s1362 .b1:disabled{background:#B5B9B9}.s1362 .bo{background:#C8792E}
.s1362 .b2{min-height:42px;border-radius:10px;border:1px solid #0F5F5F;background:#FFFFFF;color:#0F5F5F;font-size:14px;font-weight:600;cursor:pointer;padding:0 14px}
.s1362 .chip{display:inline-flex;align-items:center;min-height:40px;padding:0 14px;border-radius:10px;background:#FFF4E5;color:#8A4B0B;font-weight:700;text-decoration:none;font-size:14px}
.s1362 .chip.ok{background:#E8F4EC;color:#1E6B3A}.s1362 .lk{font-size:14px}
.s1362 input,.s1362 select{font:inherit;font-size:15px;min-height:40px;border:1px solid #CFCFC8;border-radius:8px;padding:0 8px;box-sizing:border-box}
.s1362 .msg{background:#E6F2EE;border-radius:14px;padding:12px 14px;font-size:14px;white-space:pre-line}
.s1362 .done{background:#E8F4EC;border:1px solid #A9D3B5;border-radius:14px;padding:14px 16px;display:flex;flex-direction:column;gap:6px;margin-bottom:14px}
.s1362 .done b{font-size:17px;color:#1E6B3A}.s1362 .st{font-size:14px;font-weight:700}
.s1362 .b3{display:flex;align-items:center;justify-content:center;min-height:42px;border-radius:10px;background:#C8792E;color:#FFFFFF;font-size:14px;font-weight:700;text-decoration:none}
@media print{body *{visibility:hidden}#s1362msg,#s1362msg *{visibility:visible}#s1362msg{position:absolute;left:0;top:0;width:100%}}
</style><div class=s1362 id=s1362chk>
<a class=lk href="{{back_url}}">‹ {{back_word}}</a>
<h2 style="margin-top:6px">The order came — check {{supplier}}'s challan</h2>
<p class=lead>{{b.stamp}} · scanned {{b.day}}{% if o %} · order of {{o_day}}{% endif %}. {% if filled %}The challan is handwritten, so its lines are filled in from the order —{% else %}Its lines are below —{% endif %} look at the photo and correct the quantities, then Save. Rates are set on the month's bill.</p>
{% if not counts %}<div class=card2 style="background:#FFF4E5;border-color:#EBD3A6"><span>{{why}}</span></div>{% endif %}
<form method=post action="{{url_for('s1362_check_save')}}" id=s1362cf><input type=hidden name=bid value="{{b.id}}"><input type=hidden name=order value="{{o.id if o else ''}}">
<div class=wrap><div class=l><div class=card2 style="padding:4px 6px;overflow-x:auto"><table style="min-width:600px"><tr><th>Item (our list)</th><th class=n>Qty</th><th>Goes to</th><th>Ordered</th></tr>
{% for l in lines %}<tr{% if l.blank %} class=s1362add style="display:none"{% endif %}><td><select name="r{{loop.index}}_item" aria-label="Item" style="width:100%"><option value="">— not on this challan —</option>
{% for i in items %}<option value="{{i.id}}"{{' selected' if l.item == i.id|string}}>{{i.name}}</option>{% endfor %}<option value="ask"{{' selected' if l.item == 'ask'}}>Not on the list (type the name)</option>{% if owner %}<option value="new">Add a new item to the list (type the name)</option>{% endif %}</select>
{% if l.name and not l.item and not l.blank %}<div class=s data-read=1 style="margin-top:3px">read as “{{l.name}}” — choose the item</div>{% endif %}
<input name="r{{loop.index}}_name" value="{{l.name if l.item in ('ask', 'new') else ''}}" placeholder="Name, when not on the list" aria-label="Name" style="width:100%;margin-top:4px;{{'' if l.item in ('ask', 'new') else 'display:none'}}" class=s1362nm></td>
<td class=n><input name="r{{loop.index}}_qty" value="{{l.qty}}" inputmode=decimal aria-label="Quantity" style="width:76px;text-align:center;font-weight:600"></td>
<td><select name="r{{loop.index}}_place" aria-label="Goes to">{% for k, w in places %}<option value="{{k}}"{{' selected' if l.place == k}}>{{w}}</option>{% endfor %}</select></td>
<td class=s>{{l.ord}}</td></tr>{% endfor %}</table>
<button type=button class=b2 id=s1362addl style="margin:8px">+ Add a line</button></div></div>
<div class=r><div class=card2><span class=st>Photo of the challan</span>
{% if img %}<a href="{{file}}" target=_blank rel=noopener><img src="{{file}}" alt="The scanned challan" style="width:100%;border-radius:10px;border:1px solid #E2E2DC"></a>{% elif file %}<iframe src="{{file}}" title="The scanned challan" style="width:100%;height:420px;border:1px solid #E2E2DC;border-radius:10px"></iframe><a class=lk href="{{file}}" target=_blank rel=noopener>Open the scan ›</a>{% else %}<span class=s>No photo stored with this paper.</span>{% endif %}
<a class=lk href="{{paper}}">The paper on the desk ›</a>
{% if s1406_can_back is defined and s1406_can_back(b.id) %}<button class=b2 id=s1406back formaction="{{url_for('s1406_back')}}" formnovalidate>Not the procedure room's — send it to Pharmacy</button>{% endif %}</div>
<button class=b1 id=s1362save>Correct — Save</button>
<span class=s>These lines go into the stock and the order. A line left on "not on this challan" or with no quantity counts nothing.</span></div></div></form>
</div>
<script>(function(){var F=document.getElementById('s1362cf');if(!F)return;
F.addEventListener('change',function(e){var s=e.target;if(!s.name||!/_item$/.test(s.name))return;var nm=s.parentNode.querySelector('.s1362nm');if(nm)nm.style.display=(s.value==='ask'||s.value==='new')?'':'none';});
var a=document.getElementById('s1362addl');if(a)a.addEventListener('click',function(){var r=F.querySelector('tr.s1362add');if(r){r.classList.remove('s1362add');r.style.display='';}if(!F.querySelector('tr.s1362add'))a.style.display='none';});
F.addEventListener('submit',function(){var b=document.getElementById('s1362save');if(b){b.disabled=true;b.textContent='Saving…';}});})();</script>"""


def s1362_check(bid):
    db = _s1362_gate()
    b = db.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
    if b is None:
        abort(404)
    oid = request.args.get("order") or ""
    o = None
    if str(oid).isdigit():
        r = db.execute("SELECT * FROM proc_order WHERE id=? AND voided_at=''", (int(oid),)).fetchone()
        o = dict(r) if r else None
    items = [i for i in item_rows(db) if i["state"] in ("active", "rare")]
    saved = saved_lines(db, b)
    ol = {l["item_id"]: l for l in s1362_order_lines(db, o)} if o else {}
    lines, filled = [], False
    if saved:
        for l in saved:
            lines.append({"item": str(l["item_id"]) if l["item_id"] else ("ask" if l["ask"] else ""), "name": l["name"], "qty": _plain(l["qty"]),
                          "place": l["place"], "iid": l["item_id"]})
    elif o:
        filled = True
        for l in s1362_order_lines(db, o):
            if l["left"] > 0:
                lines.append({"item": str(l["item_id"] or ""), "name": l["name"], "qty": _plain(l["left"]), "place": "proc", "iid": l["item_id"]})
    else:
        try:
            p = panel(db, b, _reading_of(db, b))
            for l in p["lines"]:
                if l.get("item") or l.get("name"):
                    lines.append({"item": l["item"] if l["item"] not in ("free",) else "", "name": l["name"], "qty": l["qty"], "place": l["place"],
                                  "iid": int(l["item"]) if str(l["item"]).isdigit() else None})
        except Exception as ex:                                      # noqa: BLE001
            print("procroom S1362 check panel: %s" % ex, file=sys.stderr)
    for l in lines:
        x = ol.get(l["iid"])
        l["ord"] = ("%s ordered" % _s1362_n(x["want"]) + (" · %s still to come" % _s1362_n(x["left"]) if x["left"] else " ✓")) if x else ("not in the order" if o else "")
        l["blank"] = False
    for _k in range(6):
        lines.append({"item": "", "name": "", "qty": "", "place": "proc", "ord": "", "blank": True})
    ok, why = paper_counts(db, b)
    orig = (b["source_orig"] or "") if "source_orig" in b.keys() else ""
    has_file = bool(b["source_stored"]) if "source_stored" in b.keys() else False
    back_url = url_for("s1362_order", oid=o["id"]) if o else url_for("s1362_stock")
    return AR.page(S1362_CHECK_TPL, b={"id": b["id"], "stamp": _stamp(b), "day": _dmy(_pday(b))}, o=o, o_day=_dmy(o["day"]) if o else "",
                   lines=lines, filled=filled, items=items, places=PLACES, owner=_role() == "owner", counts=ok,
                   why=("This paper does not count in the Procedure room now: %s. Sort it on the desk first." % why) if not ok else "",
                   file=url_for("bill_file", bid=b["id"]) if has_file else "", img=orig.lower().rsplit(".", 1)[-1] in ("jpg", "jpeg", "png", "webp"),
                   paper=_href(b["id"]), supplier=SUPPLIER, back_url=back_url, back_word=("Order %s" % _dmy(o["day"])[:5]) if o else "Procedure room — stock",
                   flow=_s1362_flow("Check the challan", back_url))


def s1362_check_save():
    db = _s1362_gate()
    bid = int(request.form.get("bid") or 0) if str(request.form.get("bid") or "").isdigit() else 0
    b = db.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
    if b is None:
        abort(404)
    oid = request.form.get("order") or ""
    o = None
    if str(oid).isdigit():
        r = db.execute("SELECT * FROM proc_order WHERE id=? AND voided_at=''", (int(oid),)).fetchone()
        o = dict(r) if r else None
    lines, no = [], 0
    for k in range(1, 80):
        sel = (request.form.get("r%d_item" % k) or "").strip()
        if not sel:
            continue
        q = _num(request.form.get("r%d_qty" % k))
        if q is None or q <= 0:
            continue                                                 # not came: counts nothing
        no += 1
        lines.append({"no": no, "item": sel, "name": _clean(request.form.get("r%d_name" % k), 120), "qty": q,
                      "place": (request.form.get("r%d_place" % k) or "proc").strip(), "unit": "", "brand": ""})
    back = url_for("s1362_check", bid=bid, order=o["id"] if o else None)
    try:
        if not lines and not saved_lines(db, b):
            raise ValueError("Type the quantity of at least one line.")
        msgs = save_lines(db, b, lines, who=_who(), owner=_role() == "owner")
        if o is not None and not db.execute("SELECT 1 FROM proc_order_paper WHERE order_id=? AND bill_id=? AND voided_at=''", (o["id"], bid)).fetchone():
            db.execute("UPDATE proc_order_paper SET voided_at=? WHERE bill_id=? AND voided_at=''", (_now(), bid))     # one order per challan
            db.execute("INSERT INTO proc_order_paper(order_id, bill_id, bill_created_at, by_whom, at) VALUES(?,?,?,?,?)",
                       (o["id"], bid, b["created_at"] or "", _who(), _now()))
            _audit(db, "proc_order_paper", {"order": o["id"], "bill": bid})
        db.commit()
    except ValueError as e:
        db.rollback()
        flash(str(e) + " Nothing saved.")
        return redirect(back)
    s1362_settle(db)
    flash(" ".join(msgs) if msgs else "Saved.")
    if o is not None:
        return redirect(url_for("s1362_order", oid=o["id"], checked=bid))
    return redirect(url_for("s1362_stock"))


# ---------------------------------------------------------------- 4 defaults per procedure (the owner)
def s1362_services():
    """His procedures from the rate list (finance.db owner_service, READ ONLY): [{id, name, grp, pkey}] -- [] when unreadable."""
    con = _fin()
    if con is None:
        return []
    try:
        rows = _fin_rows(con, "SELECT id, name, grp FROM owner_service WHERE kind='proc' AND active=1 ORDER BY grp, name")
    finally:
        con.close()
    for r in rows:
        r["pkey"] = norm(r["name"])
        r["grp"] = (r["grp"] or "").strip() or "Other"
    return rows


def s1362_kit(sv, usable):
    """The rate list's kit lines of one procedure -- exactly as the slip's panel builds them (fin_day)."""
    con = _fin()
    if con is None:
        return []
    try:
        kr = _fin_rows(con, "SELECT id, item, qty, unit, ask, sizes FROM owner_service_item WHERE service_id=? ORDER BY id", (sv["id"],))
        g1 = _grp_of(sv["name"], sv["grp"])
        if not kr and g1 == "ili":
            kr = ili_kit(con)
        return kit_lines(kr, usable, extra_d600=(g1 == "cast"))
    finally:
        con.close()


def s1362_defaults(db, pkey=None):
    """{pkey: {lkey: row}} -- his live defaults (one procedure when pkey is given)."""
    out = {}
    sql, args = "SELECT * FROM proc_default WHERE voided_at=''", ()
    if pkey is not None:
        sql, args = sql + " AND pkey=?", (pkey,)
    for r in _s1362_rows(db, sql + " ORDER BY id", args):
        out.setdefault(r["pkey"], {})[r["lkey"]] = r
    return out


def _s1362_kind(l):
    if l["ask"] == "size_qty" and l["sizes"]:
        return "size"
    if l["ask"] == "one_of":
        return "choice"
    return "tick"


def _s1362_unit(db, iid, byid):
    """The unit a default is kept in: the pack's (ml, g, m) when the item has one, else the item's own (gloves: pairs)."""
    it = byid.get(iid) or {}
    if _is_gloves(it):
        return "pair"
    pk = _s1362_pack(db, iid) if iid else None
    return (pk["unit"] if (pk and pk["qty"] and pk["unit"]) else it.get("unit") or "piece")


def _s1362_pack_word(db, iid, byid):
    it = byid.get(iid)
    if not it:
        return None
    if _is_gloves(it):
        return {"of": it["unit"], "qty": _plain(_box(db)) if _box(db) else "", "unit": "pairs", "gloves": True}
    pk = _s1362_pack(db, iid)
    return {"of": it["unit"], "qty": _plain(pk["qty"]) if pk else "", "unit": (pk["unit"] if pk else ""), "gloves": False}


S1362_DEF_TPL = S1362_CSS + """<div class=s1362 id=s1362def>
<a class=lk href="{{url_for('s1362_stock')}}">‹ Procedure room — stock</a>
<h2 style="margin-top:6px">Defaults per procedure</h2>
<p class=lead>You set each procedure once. Every patient slip with that procedure starts with these items. You or Shavez change them for that patient on the slip — the stock follows what was saved.</p>
{% if not svs %}<div class=card2><span>Your rate list could not be read just now — open this page again in a little while.</span></div>{% else %}
<div class=wrap><div class=r style="flex:1 1 280px;max-width:340px"><div class=card2 style="padding:8px;gap:2px">
<span class=s style="padding:4px 8px">{{svs|length}} procedures from your rate list · {{n_set}} set</span>
{% for g in groups %}<div style="font-size:13px;font-weight:700;color:#5C5C57;padding:10px 8px 4px;text-transform:uppercase;letter-spacing:.04em">{{g.name}}</div>
{% for p in g.procs %}<a href="{{url_for('s1362_defaults', p=p.id)}}" style="display:flex;justify-content:space-between;gap:8px;align-items:center;min-height:44px;padding:0 12px;border-radius:10px;text-decoration:none;{{'background:#0F5F5F;color:#FFFFFF' if p.id == cur.id else 'color:#1C1C1A'}}"><span>{{p.name}}</span><span style="font-size:12px;font-weight:600;color:{{'#FFFFFF' if p.id == cur.id else ('#1E6B3A' if p.set else '#8A4B0B')}}">{{'Set' if p.set else 'Not set'}}</span></a>{% endfor %}{% endfor %}
</div></div>
<div class=l style="flex:999 1 640px">
<form method=post action="{{url_for('s1362_defaults_copy')}}" class=card2 style="flex-direction:row;flex-wrap:wrap;justify-content:space-between;align-items:center">
<div><div style="font-size:19px;font-weight:700">{{cur.name}}</div><div class=s>{{cur.note}}</div></div><input type=hidden name=p value="{{cur.id}}">
<div style="display:flex;gap:6px"><select name=from aria-label="Copy from"><option value="">Copy from another procedure…</option>{% for p in svs %}{% if p.id != cur.id %}<option value="{{p.id}}">{{p.name}}{{' (set)' if p.set else ''}}</option>{% endif %}{% endfor %}</select><button class=b2>Copy</button></div></form>
<form method=post action="{{url_for('s1362_defaults_save')}}" class=card2 style="padding:4px 6px;overflow-x:auto"><input type=hidden name=p value="{{cur.id}}">
<table style="min-width:680px"><tr><th>Item</th><th>Default for this procedure</th><th>Pack size</th><th>On the slip</th><th>Remove</th></tr>
{% for r in rows %}<tr><td><div style="font-weight:500">{{r.name}}</div>{% if r.hint %}<div class=sub>{{r.hint}}</div>{% endif %}<input type=hidden name="r{{loop.index}}_lkey" value="{{r.lkey}}">
{% if r.pick %}<select name="r{{loop.index}}_iid" aria-label="Which product" style="margin-top:4px;max-width:260px"><option value="">— choose the product —</option>{% for i in r.pick %}<option value="{{i.id}}"{{' selected' if i.id == r.iid}}>{{i.name}}</option>{% endfor %}</select>{% endif %}</td>
<td style="white-space:nowrap">{% if r.kind == 'size' %}<select name="r{{loop.index}}_size" aria-label="Size"><option value="">—</option>{% for z in r.sizes %}<option{{' selected' if z == r.size}}>{{z}}</option>{% endfor %}</select> × {% elif r.kind == 'choice' %}<select name="r{{loop.index}}_size" aria-label="Which one"><option value="">—</option>{% for z in r.sizes %}<option{{' selected' if z == r.size}}>{{z}}</option>{% endfor %}</select>{% endif %}
{% if r.kind != 'choice' %}<input name="r{{loop.index}}_qty" value="{{r.qty}}" placeholder="—" inputmode=decimal aria-label="Default amount" style="width:70px;text-align:center;font-weight:600"> <span class=s>{{r.unit}}</span>{% endif %}</td>
<td style="white-space:nowrap">{% if r.pack %}<span class=s>{{r.pack.of}} of</span> <input name="pk{{r.iid}}_q" value="{{r.pack.qty}}" placeholder="—" inputmode=decimal aria-label="Pack size" style="width:64px;text-align:center">
{% if r.pack.gloves %}<span class=s>pairs</span>{% else %}<select name="pk{{r.iid}}_u" aria-label="Pack unit"><option value="">—</option>{% for u in pack_units %}<option{{' selected' if u == r.pack.unit}}>{{u}}</option>{% endfor %}</select>{% endif %}{% else %}<span class=s>—</span>{% endif %}</td>
<td><select name="r{{loop.index}}_how" aria-label="On the slip"><option value=fill>Filled in — can be changed</option><option value=only{{' selected' if r.how == 'only'}}>Only when used — added on the slip</option></select></td>
<td style="text-align:center">{% if r.extra %}<input type=checkbox name="r{{loop.index}}_rm" value=1 aria-label="Remove" style="width:22px;height:22px;min-height:0">{% else %}<span class=s title="From your rate list — leave it blank to fill nothing">—</span>{% endif %}</td></tr>{% endfor %}
</table>
<details style="padding:8px"><summary style="cursor:pointer;color:#0F5F5F;font-weight:600">+ Add an item</summary>
{% for k in range(1, 4) %}<div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px"><select name="a{{k}}_item" aria-label="Item" style="flex:1 1 240px"><option value="">— item —</option>{% for i in addable %}<option value="{{i.id}}">{{i.name}}</option>{% endfor %}</select>
<input name="a{{k}}_qty" placeholder="Amount" inputmode=decimal aria-label="Amount" style="width:90px"><select name="a{{k}}_how" aria-label="On the slip"><option value=fill>Filled in</option><option value=only>Only when used</option></select></div>{% endfor %}
<div class=s style="margin-top:6px">The amount is in the item's pack unit when it has one (ml, g, m), else in its own unit. Set the pack size after adding, and Save again.</div></details>
<div style="display:flex;justify-content:flex-end;padding:8px"><button class=b1>Save {{cur.name}}</button></div></form>
<div class=card2 style="font-size:14px;color:#3A3A36"><b style="font-size:15px">How it works</b><span>Pack size is kept once per item and shared by every procedure (Betadine lotion: a bottle of 100 ml). The list of procedures is your rate list — a new procedure there shows here as "Not set". Until a procedure is set, its slip starts as it does today (the last saved amounts). Once it is set, its gloves come from its own list too (add Examination gloves in pairs). Stock used = what is saved on each patient slip.</span></div>
</div></div>{% endif %}
</div>"""


def s1362_def_model(db, sid=None):
    svs = s1362_services()
    dflt = s1362_defaults(db)
    for s in svs:
        s["set"] = s["pkey"] in dflt
    if not svs:
        return {"svs": []}
    cur = next((s for s in svs if sid is not None and s["id"] == sid), svs[0])
    items = item_rows(db)
    byid = {i["id"]: i for i in items}
    usable = [i for i in items if i["state"] in ("active", "rare")]
    d = dflt.get(cur["pkey"], {})
    rows, seen = [], set()
    for l in s1362_kit(cur, usable):
        lk = "kit:" + norm(l["item"])
        if lk in seen:
            continue
        seen.add(lk)
        kind, r = _s1362_kind(l), d.get(lk) or {}
        iid = (l.get("item_id") or r.get("item_id")) if kind == "tick" else None
        row = {"lkey": lk, "name": l["item"], "kind": kind, "extra": False, "how": r.get("how") or "fill", "size": r.get("size") or "",
               "qty": _plain(r.get("qty")) if r.get("qty") is not None else "", "hint": "", "iid": iid, "pick": []}
        if kind == "size":
            row["sizes"] = [z["size"] for z in l["sizes"]]
            it = byid.get(next((z["item_id"] for z in l["sizes"] if z["item_id"]), None)) or {}
            row["unit"], row["pack"] = (it.get("unit") or "roll"), None
        elif kind == "choice":
            row["sizes"] = [c["name"] for c in l["choices"]]
            row["unit"], row["pack"], row["hint"] = "", None, "One of these"
        else:
            row["sizes"] = []
            row["unit"] = _s1362_unit(db, iid, byid) if iid else (l.get("unit") or "piece")
            row["pack"] = _s1362_pack_word(db, iid, byid) if iid else None
            if not l.get("item_id"):                                 # the rate list's name fits no one product (Stockinette: 2" or 3"):
                w0 = (_words(l["item"]) or [""])[0]                  # he picks which product of his list it is
                row["pick"] = sorted(usable, key=lambda i: (w0 not in _words(i["name"]), i["name"].lower()))
                row["hint"] = "Which product on your stock list?" if not iid else ""
        rows.append(row)
    for lk, r in d.items():
        if not lk.startswith("item:") or not str(r["item_id"] or "").isdigit():
            continue
        it = byid.get(r["item_id"])
        if it is None:
            continue
        rows.append({"lkey": lk, "name": it["name"], "kind": "extra", "extra": True, "how": r["how"], "size": "",
                     "qty": _plain(r["qty"]) if r["qty"] is not None else "", "hint": "", "iid": it["id"], "sizes": [],
                     "unit": _s1362_unit(db, it["id"], byid), "pack": _s1362_pack_word(db, it["id"], byid)})
    taken = {r["iid"] for r in rows if r["extra"]}
    groups = []
    for s in svs:
        if not groups or groups[-1]["name"] != s["grp"]:
            groups.append({"name": s["grp"], "procs": []})
        groups[-1]["procs"].append(s)
    note = "Set once — changed on the slip when a patient needs different"
    g1 = _grp_of(cur["name"], cur["grp"])
    return {"svs": svs, "cur": dict(cur, note=note, g1=g1), "rows": rows, "groups": groups, "n_set": len([s for s in svs if s["set"]]),
            "addable": [i for i in usable if i["id"] not in taken]}


def s1362_defaults_page():
    db = AR.get_db()
    s1362_ensure(db)
    p = request.args.get("p") or ""
    m = s1362_def_model(db, int(p) if p.isdigit() else None)
    return AR.page(S1362_DEF_TPL, pack_units=PACK_UNITS_S1362, flow=_s1362_flow("Defaults per procedure"), **m)


def s1362_defaults_write(db, cur, form, who):
    """One Save of one procedure's defaults: the packs first, then the rows (the old ones voided, kept). Returns the count kept."""
    items = item_rows(db)
    byid = {i["id"]: i for i in items}
    usable = [i for i in items if i["state"] in ("active", "rare")]
    kit = {("kit:" + norm(l["item"])): l for l in s1362_kit(cur, usable)}
    now = _now()
    for k in list(form.keys()):
        m = re.fullmatch(r"pk(\d+)_q", k)
        if not m or int(m.group(1)) not in byid:
            continue
        iid, q = int(m.group(1)), _num(form.get(k))
        if q is not None and q <= 0:
            raise ValueError("%s: a pack size is above zero." % byid[iid]["name"])
        if _is_gloves(byid[iid]):
            if q is not None:
                db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('proc.gloves_box', ?)", (_plain(q),))
            continue
        u = (form.get("pk%d_u" % iid) or "").strip()
        if q is None:
            db.execute("DELETE FROM proc_pack WHERE item_id=?", (iid,))
            continue
        if u not in PACK_UNITS_S1362:
            raise ValueError("%s: choose the pack's unit (ml, g, m …)." % byid[iid]["name"])
        db.execute("INSERT OR REPLACE INTO proc_pack(item_id, qty, unit, by_whom, at) VALUES(?,?,?,?,?)", (iid, q, u, who, now))
    try:
        g._s1362_packs = None
    except Exception:                                                # noqa: BLE001
        pass
    keep = []
    for k in range(1, 300):
        lk = (form.get("r%d_lkey" % k) or "").strip()
        if not lk:
            continue
        if form.get("r%d_rm" % k):
            continue
        how = "only" if (form.get("r%d_how" % k) or "") == "only" else "fill"
        size = _clean(form.get("r%d_size" % k), 60)
        q = _num(form.get("r%d_qty" % k))
        if q is not None and q < 0:
            raise ValueError("An amount cannot be below zero.")
        if lk in kit:
            l = kit[lk]
            kind = _s1362_kind(l)
            if kind == "size":
                if size and size not in [z["size"] for z in l["sizes"]]:
                    raise ValueError("%s: that size is not on the list." % l["item"])
                if q and not size:
                    raise ValueError("%s: choose the size." % l["item"])
                z = next((z for z in l["sizes"] if z["size"] == size), None)
                iid = z["item_id"] if z else None
                unit = (byid.get(iid) or {}).get("unit", "")
                if not (q or how == "only"):
                    continue
                keep.append((lk, iid, l["item"], size, q, unit, how))
            elif kind == "choice":
                if size and size not in [c["name"] for c in l["choices"]]:
                    raise ValueError("%s: that one is not on the list." % l["item"])
                c = next((c for c in l["choices"] if c["name"] == size), None)
                if not (size or how == "only"):
                    continue
                keep.append((lk, c["item_id"] if c else None, l["item"], size, 1 if size else None, (byid.get(c["item_id"]) or {}).get("unit", "") if c else "", how))
            else:
                iid = l.get("item_id")
                pick = (form.get("r%d_iid" % k) or "").strip()
                if not iid and pick.isdigit() and int(pick) in byid:
                    iid = int(pick)
                if not (q or how == "only"):
                    continue
                keep.append((lk, iid, l["item"], "", q, _s1362_unit(db, iid, byid) if iid else "piece", how))
        elif lk.startswith("item:") and lk[5:].isdigit() and int(lk[5:]) in byid:
            iid = int(lk[5:])
            keep.append((lk, iid, byid[iid]["name"], "", q, _s1362_unit(db, iid, byid), how))
    for k in range(1, 4):
        sel = (form.get("a%d_item" % k) or "").strip()
        if not sel:
            continue
        if not sel.isdigit() or int(sel) not in byid:
            raise ValueError("Choose the item to add from the list.")
        iid, q = int(sel), _num(form.get("a%d_qty" % k))
        how = "only" if (form.get("a%d_how" % k) or "") == "only" else "fill"
        if q is not None and q < 0:
            raise ValueError("An amount cannot be below zero.")
        lk = "item:%d" % iid
        keep = [x for x in keep if x[0] != lk]
        keep.append((lk, iid, byid[iid]["name"], "", q, _s1362_unit(db, iid, byid), how))
    db.execute("UPDATE proc_default SET voided_at=? WHERE pkey=? AND voided_at=''", (now, cur["pkey"]))
    for (lk, iid, name, size, q, unit, how) in keep:
        db.execute("INSERT INTO proc_default(pkey, lkey, item_id, name, size, qty, unit, how, by_whom, at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (cur["pkey"], lk, iid, _clean(name, 120), size, q, unit, how, who, now))
    _audit(db, "proc_default_saved", {"proc": cur["name"][:60], "rows": len(keep)})
    return len(keep)


def s1362_defaults_save():
    db = AR.get_db()
    s1362_ensure(db)
    p = request.form.get("p") or ""
    cur = next((s for s in s1362_services() if p.isdigit() and s["id"] == int(p)), None)
    if cur is None:
        flash("That procedure is not on your rate list now.")
        return redirect(url_for("s1362_defaults"))
    try:
        n = s1362_defaults_write(db, cur, request.form, _who())
        db.commit()
        flash("Saved — %s: %d item%s." % (cur["name"], n, "" if n == 1 else "s") if n else
              "Saved — %s has no defaults now; its slip starts as before (the last saved amounts)." % cur["name"])
    except ValueError as e:
        db.rollback()
        flash(str(e) + " Nothing saved.")
    return redirect(url_for("s1362_defaults", p=cur["id"]))


def s1362_defaults_copy():
    db = AR.get_db()
    s1362_ensure(db)
    svs = s1362_services()
    p, f = request.form.get("p") or "", request.form.get("from") or ""
    cur = next((s for s in svs if p.isdigit() and s["id"] == int(p)), None)
    src = next((s for s in svs if f.isdigit() and s["id"] == int(f)), None)
    if cur is None:
        return redirect(url_for("s1362_defaults"))
    if src is None:
        flash("Choose the procedure to copy from.")
        return redirect(url_for("s1362_defaults", p=cur["id"]))
    rows = list(s1362_defaults(db, src["pkey"]).get(src["pkey"], {}).values())
    if not rows:
        flash("%s has no defaults yet — nothing to copy." % src["name"])
        return redirect(url_for("s1362_defaults", p=cur["id"]))
    usable = [i for i in item_rows(db) if i["state"] in ("active", "rare")]
    kit = {("kit:" + norm(l["item"])) for l in s1362_kit(cur, usable)}
    now = _now()
    db.execute("UPDATE proc_default SET voided_at=? WHERE pkey=? AND voided_at=''", (now, cur["pkey"]))
    n = 0
    for r in rows:
        if r["lkey"].startswith("kit:") and r["lkey"] not in kit:
            continue
        db.execute("INSERT INTO proc_default(pkey, lkey, item_id, name, size, qty, unit, how, by_whom, at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (cur["pkey"], r["lkey"], r["item_id"], r["name"], r["size"], r["qty"], r["unit"], r["how"], _who(), now))
        n += 1
    _audit(db, "proc_default_copied", {"to": cur["name"][:60], "from": src["name"][:60], "rows": n})
    db.commit()
    flash("Copied %d item%s from %s — check them and Save." % (n, "" if n == 1 else "s", src["name"]))
    return redirect(url_for("s1362_defaults", p=cur["id"]))


# ---------------------------------------------------------------- 5 the slip's items panel: his defaults, simple English
def _s1362_pk(proc):
    return norm(str(proc or "").split(" — ")[0])


def morning_view(db, day):                                           # noqa: F811 -- S1362: the defaults, while ON
    v = _s1362_morning_view_was(db, day)
    try:
        if not s1362_on(db):
            return v
        s1362_ensure(db)
        dflt = s1362_defaults(db)
        byid = {i["id"]: i for i in item_rows(db)}
        for s in v.get("todo") or []:
            pks = [_s1362_pk(p) for p in s["procs"]]
            us, ul = saved_use(db, s["ref"])
            s["dlines"], s["dset"] = [], [p for p, k in zip(s["procs"], pks) if k in dflt]
            for l in s["kit"]:
                pk = l["kitkey"].split("|")[0]
                r = (dflt.get(pk) or {}).get("kit:" + l["kitkey"].split("|", 1)[-1]) if pk in dflt else None
                l["dq"], l["du"] = "", ""
                eff = l.get("item_id") or (r["item_id"] if r is not None else None)
                if r is not None and r["unit"] and r["unit"] not in ("", (byid.get(eff) or {}).get("unit")) and _s1362_kind(l) == "tick":
                    l["du"] = r["unit"]                              # a tick kept in ml / m: an amount on the slip
                    l["dq"] = _plain(r["qty"]) if (r["how"] == "fill" and r["qty"] is not None) else ""
                if us is None and pk in dflt:
                    if r is None or r["how"] == "only":
                        l["size"], l["qty"], l["on"], l["choice"] = "", "", False, ""
                    else:
                        l["size"] = r["size"] or ""
                        l["qty"] = _plain(r["qty"]) if r["qty"] is not None else ""
                        l["on"] = bool(r["qty"])
                        l["choice"] = r["size"] or ""
                elif us is not None and l["du"]:
                    u = next((u for u in ul if u["lkey"] == l["key"]), None)
                    l["dq"] = _plain(u["qty"]) if u else ""
            saved_d = {u["lkey"]: u for u in ul if u["src"] == "default"}
            for idx, pk in enumerate(pks, 1):
                for lk, r in (dflt.get(pk) or {}).items():
                    if not lk.startswith("item:") or r["item_id"] not in byid:
                        continue
                    key = "p%d_d%s" % (idx, lk[5:])
                    if us is not None:
                        u = saved_d.get(key)
                        q = _plain(u["qty"]) if u else ""
                    else:
                        q = _plain(r["qty"]) if (r["how"] == "fill" and r["qty"] is not None) else ""
                    s["dlines"].append({"key": key, "name": byid[r["item_id"]]["name"], "qty": q, "unit": r["unit"] or byid[r["item_id"]]["unit"],
                                        "proc": s["procs"][idx - 1] if len(pks) > 1 else "", "only": r["how"] == "only"})
            s["gloves"] = sum(gloves_pairs(db, g1) for g1, k in zip(s["grps"], pks) if k not in dflt)
        v["s1362"] = True
    except Exception as ex:                                          # noqa: BLE001 -- the old screen stands
        print("procroom S1362 morning: %s" % ex, file=sys.stderr)
        v.pop("s1362", None)
    return v


def save_morning(db, day, form, who=None):                           # noqa: F811 -- S1362: the defaults' lines, while ON
    if not s1362_on(db):
        return _s1362_save_morning_was(db, day, form, who)
    s1362_ensure(db)
    who = _who() if who is None else who
    items = item_rows(db)
    byid = {i["id"]: i for i in items}
    usable = [i for i in items if i["state"] in ("active", "rare")]
    fd = fin_day(day, usable)
    if not fd["ok"]:
        raise ValueError("The slip book could not be read just now — Save again in a little while.")
    dflt = s1362_defaults(db)
    gl, _b = prematch("Examination gloves", usable)
    now = _now()
    n_slips, n_lines = 0, 0
    shown = set(x for x in (form.getlist("refs") if hasattr(form, "getlist") else (form.get("refs") or [])) if x)
    newer = []
    for s in fd["slips"]:
        if s["confirmed"] is False:
            continue
        if s["ref"] not in shown:
            if saved_use(db, s["ref"])[0] is None:
                newer.append(s["no"])
            continue
        pre = "u%s_" % s["ref"].split(":")[1]
        pks = [_s1362_pk(p) for p in s["procs"]]
        lines = []
        for l in s["kit"]:
            f = pre + l["key"]
            pk = l["kitkey"].split("|")[0]
            r = (dflt.get(pk) or {}).get("kit:" + l["kitkey"].split("|", 1)[-1])
            if l["ask"] == "size_qty" and l["sizes"]:
                size = (form.get(f + "_s") or "").strip()
                q = _num(form.get(f + "_q"))
                if q is not None and q < 0:
                    raise ValueError("Slip %d: %s — type a right number." % (s["no"], l["item"]))
                if q and size:
                    sz = next((x for x in l["sizes"] if x["size"] == size), None)
                    if sz is None:
                        raise ValueError("Slip %d: %s — that size is not on the list." % (s["no"], l["item"]))
                    lines.append((sz["item_id"], l["item"], size, q, (byid.get(sz["item_id"]) or {}).get("unit", ""), "kit", l["kitkey"], l["key"]))
                elif q and not size:
                    raise ValueError("Slip %d: %s — choose the size." % (s["no"], l["item"]))
            elif l["ask"] == "one_of":
                ch = (form.get(f + "_o") or "").strip()
                if ch:
                    c = next((x for x in l["choices"] if x["name"] == ch), None)
                    if c is None:
                        raise ValueError("Slip %d: %s — that one is not on the list." % (s["no"], l["item"]))
                    lines.append((c["item_id"], ch, ch, 1, (byid.get(c["item_id"]) or {}).get("unit", ""), "kit", l["kitkey"], l["key"]))
            elif (f + "_a") in form:                                 # a tick kept as an amount (ml / m) by his default
                q = _num(form.get(f + "_a"))
                if q is not None and q < 0:
                    raise ValueError("Slip %d: %s — type a right number." % (s["no"], l["item"]))
                iid = l.get("item_id") or (r["item_id"] if r is not None else None)
                unit = (r["unit"] if r is not None else "") or (byid.get(iid) or {}).get("unit", "piece")
                if q:
                    lines.append((iid, l["item"], "", q, unit, "kit", l["kitkey"], l["key"]))
            else:
                if form.get(f + "_c"):
                    iid = l.get("item_id") or (r["item_id"] if r is not None else None)
                    q, unit = 1, (byid.get(iid) or {}).get("unit", "piece")
                    if r is not None and r["qty"] and r["unit"] == unit:
                        q = r["qty"]
                    lines.append((iid, l["item"], "", q, unit, "kit", l["kitkey"], l["key"]))
        for idx, pk in enumerate(pks, 1):
            for lk, r in (dflt.get(pk) or {}).items():
                if not lk.startswith("item:") or r["item_id"] not in byid:
                    continue
                key = "p%d_d%s" % (idx, lk[5:])
                q = _num(form.get(pre + key + "_q"))
                if q is not None and q < 0:
                    raise ValueError("Slip %d: %s — type a right number." % (s["no"], byid[r["item_id"]]["name"]))
                if q:
                    lines.append((r["item_id"], byid[r["item_id"]]["name"], "", q, r["unit"] or byid[r["item_id"]]["unit"], "default", pk + "|" + lk, key))
        for k in range(1, 4):
            sel = (form.get("%sa%d_i" % (pre, k)) or "").strip()
            q = _num(form.get("%sa%d_q" % (pre, k)))
            if not sel and q is None:
                continue
            if not sel.isdigit() or int(sel) not in byid:
                raise ValueError("Slip %d: choose the added item from the list." % s["no"])
            if q is None or q <= 0:
                raise ValueError("Slip %d: %s — type how many." % (s["no"], byid[int(sel)]["name"]))
            lines.append((int(sel), byid[int(sel)]["name"], "", q, byid[int(sel)]["unit"], "added", "", "a%d" % k))
        pairs = sum(gloves_pairs(db, g1) for g1, k in zip(s["grps"], pks) if k not in dflt)
        if pairs and gl is not None:
            lines.append((gl["id"], gl["name"], "", pairs, "pair", "gloves", "", "gloves"))
        old, oldl = saved_use(db, s["ref"])
        ok_ = lambda x: (x[0] or 0, norm(x[1]), x[2], "%.4f" % float(x[3]), x[5], x[7])    # noqa: E731
        if old is not None and sorted(ok_((u["item_id"], u["name"], u["size"], u["qty"], u["unit"], u["src"], u["kitkey"], u["lkey"])) for u in oldl) == sorted(ok_(x) for x in lines):
            continue
        if old is not None:
            db.execute("UPDATE proc_use_slip SET voided_at=?, voided_by=? WHERE id=?", (now, who, old["id"]))
            db.execute("UPDATE proc_use SET voided_at=? WHERE use_slip_id=?", (now, old["id"]))
        sid = db.execute("INSERT INTO proc_use_slip(slip_ref, slip_no, day, procs, grp, by_whom, at) VALUES(?,?,?,?,?,?,?)",
                         (s["ref"], s["no"], day, " + ".join(s["procs"])[:200], ",".join(s["grps"]), who, now)).lastrowid
        for (iid, name, size, q, unit, src, kk, lk) in lines:
            db.execute("INSERT INTO proc_use(use_slip_id, day, item_id, name, size, qty, unit, src, kitkey, lkey) VALUES(?,?,?,?,?,?,?,?,?,?)",
                       (sid, day, iid, _clean(name, 120), size, q, unit, src, kk, lk))
        n_slips += 1
        n_lines += len(lines)
    _audit(db, "proc_use_saved", {"day": day, "slips": n_slips, "lines": n_lines, "s1362": True})
    tail = (" A new slip %s has come — open the page again." % ", ".join(str(x) for x in newer)) if newer else ""
    if not n_slips:
        return "Nothing changed." + tail
    return "Saved — %d slip%s, %d item%s." % (n_slips, "" if n_slips == 1 else "s", n_lines, "" if n_lines == 1 else "s") + tail


S1362_PAGE_WORDS = (("Saamaan — slip", "Items used — slip"), ("<h2>Saamaan</h2>", "<h2>Items used</h2>"),
                    ("Yeh slip is din ke procedure slips mein nahi mili (ya Docterz mein nahi hai).", "This slip is not among the day's procedure slips (or it is not in Docterz)."),
                    ("‹ Wapas", "‹ Back"), ("Kal ke procedures", "Procedures"))


def morning_page():                                                  # noqa: F811 -- S1362: the page's own words in English while ON
    resp = _s1362_morning_page_was()
    try:
        if isinstance(resp, str) and s1362_on(AR.get_db()):
            for a, b in S1362_PAGE_WORDS:
                resp = resp.replace(a, b)
    except Exception:                                                # noqa: BLE001
        pass
    return resp


def morning_save():                                                  # noqa: F811 -- S1362: S637's and S1236's Save in English while ON
    db = AR.get_db()
    if not s1362_on(db):
        return _s1362_morning_save_was()
    gate = _staff_gate()
    if gate is not None:
        return gate
    only = request.form.get("only") or ""
    day = _day_arg(request.form.get("day"))
    back = _s1236_back(request.form.get("back"))
    try:
        msg = save_morning(db, day, request.form)
        db.commit()
        ok = True
    except ValueError as e:
        db.rollback()
        msg, ok = str(e) + " Nothing was saved.", False
    if only:
        flash(msg)
        if ok and back:
            return redirect(back)
        sid = "".join(x for x in (request.form.getlist("refs") or [""])[0].split(":")[-1:] if x.isdigit())
        return redirect(url_for("s637_morning", day=day, slip=sid or None, back=back or None))
    go = day
    if ok:
        try:
            od = open_days(db)
        except Exception:                                            # noqa: BLE001
            od = None
        if od and not any(x["day"] == day for x in od):
            go = od[0]["day"]
            msg += " This day is done. Now fill the procedures of %s (%d left)." % (_dmy(go)[:5], sum(x["n"] for x in od))
        elif od == []:
            msg += " This day is done — every day is filled."
    flash(msg)
    return redirect(url_for("s637_morning", day=go))


def s1362_desk_js():
    """S1236's desk script, its words in English while ON."""
    from flask import Response
    js = DESK_JS
    try:
        if s1362_on(AR.get_db()):
            js = js.replace("'Saamaan ✓'", "'Items ✓'").replace("a.textContent='Saamaan'", "a.textContent='Items'").replace("'Saamaan baaki '", "'Items to fill: '")
    except Exception:                                                # noqa: BLE001
        pass
    r = Response(js, mimetype="application/javascript")
    r.headers["Cache-Control"] = "no-cache"
    return r


# ---------------------------------------------------------------- 6 his command console
def s1362_console_lines(db):
    s1362_ensure(db)
    s1362_settle(db)
    out = []
    today = _today().isoformat()
    for o in s1362_open_orders(db):
        ls = s1362_order_lines(db, o)
        url = url_for("s1362_order", oid=o["id"])
        d = _dmy(o["day"])[:5]
        came, short = [l for l in ls if l["came"]], [l for l in ls if l["left"] > 0]
        if came and short:
            out.append({"level": "flag", "url": url, "text": "Procedure room SHORT — %s (order %s)" % (
                "; ".join("%s: %s of %s came" % (l["name"], _s1362_n(l["came"]), _s1362_n(l["want"])) for l in short[:3]), d)})
        elif (o["how"] or "made") not in DONE_HOW_S1362:
            out.append({"level": "flag", "url": url, "text": "Procedure room order %s made, not sent yet — %d item%s" % (d, len(ls), "" if len(ls) == 1 else "s")})
        else:
            out.append({"level": "info", "url": url, "text": "Procedure room order sent %s — %s, %d item%s, waiting" % (d, o["supplier"], len(ls), "" if len(ls) == 1 else "s")})
    for o in _s1362_rows(db, "SELECT * FROM proc_order WHERE closed_at LIKE ? AND closed_by='auto'", (today + "%",)):
        out.append({"level": "info", "url": url_for("s1362_order", oid=o["id"]), "text": "Procedure room order %s received in full" % _dmy(o["day"])[:5]})
    ws = waiting_papers(db)
    if ws:
        out.append({"level": "flag", "url": url_for("s1362_check", bid=ws[0]["id"]), "text": "Procedure room: %d scanned challan%s to check" % (len(ws), "" if len(ws) == 1 else "s")})
    nil, low = [], []
    for gr in s1362_stock(db):
        for r in gr["rows"]:
            if r["flag"] == 2:
                nil.append(r["name"])
            elif r["sub"] == "below your reorder level":
                low.append(r["name"])
    if nil:
        out.append({"level": "flag", "url": url_for("s1362_stock"), "text": "Procedure room stock nil — %s" % ", ".join(nil[:4]) + (" +%d" % (len(nil) - 4) if len(nil) > 4 else "")})
    if low:
        out.append({"level": "info", "url": url_for("s1362_stock"), "text": "Procedure room below reorder — %s" % ", ".join(low[:4]) + (" +%d" % (len(low) - 4) if len(low) > 4 else "")})
    fn = s1362_fill_count(db)
    if fn:
        out.append({"level": "flag", "url": url_for("s637_morning"), "text": "Procedure room: items still to fill on %d patient slip%s" % (fn, "" if fn == 1 else "s")})
    since = (_today() - datetime.timedelta(days=1)).isoformat()
    for s in _s1362_rows(db, "SELECT * FROM proc_slip WHERE supplier=? AND voided_at='' AND day>=? ORDER BY id", (RECV_SUPPLIER_S1362, since)):
        n = len(_s1362_rows(db, "SELECT id FROM proc_line WHERE slip_id=? AND voided_at=''", (s["id"],)))
        out.append({"level": "info", "url": url_for("s1362_stock"), "text": "Procedure room: received without a challan %s — %d item%s (%s)" % (
            _dmy(s["day"])[:5], n, "" if n == 1 else "s", s["note"][:60])})
    return out


def s1362_console():
    db = AR.get_db()
    if _role() != "owner":
        abort(403)
    try:
        return jsonify(ok=True, lines=s1362_console_lines(db))
    except Exception as ex:                                          # noqa: BLE001
        return jsonify(ok=False, error=repr(ex)[:200], lines=[])


# ---------------------------------------------------------------- the mount


def menu_items(role):                                                # noqa: F811 -- S1362: Shavez reaches the stock page while ON
    out = _s1362_menu_was(role)
    try:
        if s1362_on(AR.get_db()):
            out = [(k, "Procedures — items used" if lab == "Kal ke procedures" else lab, u) for (k, lab, u) in out]
        if role == "manager" and s1362_on(AR.get_db()):
            out.append(("s1362_stock", "Procedure room stock", url_for("s1362_stock")))
    except Exception:                                                # noqa: BLE001
        pass
    return out


def _s1362_reg():
    try:
        sw = sys.modules.get("switches")
        if sw is not None and hasattr(sw, "register"):
            sw.register(SWITCH_S1362, "New procedure room pages", "Stock & procedure room",
                        "The stock page with orders to Yuvika, the challan check, your defaults per procedure on every slip, all in English; Shavez too.", "off")
    except Exception:                                                # noqa: BLE001
        pass


# ============================================================================================== S1406_YUVIKA_CHALLAN_HOME
# S1406 (Scan App S713, 16-Dec-2026). The owner's report 12:27 IST: "Yuvika's latest handwritten challan is in the pharmacy lane, and it
# did not land in the procedures page". Cause: Yuvika supplies two places -- the pharmacy on printed, numbered bills, the procedure room
# on handwritten slips with no number (his words, 11-Dec) -- and the Procedure room reads the clinic lane only, so a slip scanned with
# Pharmacy chosen was seen by nobody here (B-0402 on 04-12 the same, moved by hand). One block, appended; nothing above it is edited.
#  1 s1406_home: a live Yuvika paper on the pharmacy lane, read, with NO bill number, that is a challan / estimate (or a paper read as
#    handwritten), goes to the clinic lane, Procedure room, filed as her earlier slips are (an estimate, accepted: no bill follows it).
#    It then waits on "Yuvika challan to check" and on his console. Never: a numbered (printed) bill, a month summary, a credit note, a
#    stock voucher, a paper whose every line is an orthotic, one Sanjeevni has linked to a Marg bill, one a PERSON placed or moved.
#  2 When: after every reading of a scan, and when the Procedure room page, its console door or a check page is opened.
#  3 The check page: "Not the procedure room's -- send it to Pharmacy" (its way back; it is then left there for good), and the words the
#    reader saw on a line that matched no item.
#  4 His Switches card: procroom.challan_home (absent = ON).
K_S1406 = "S1406"
SWITCH_S1406 = "procroom.challan_home"                                # absent = ON
SINCE_S1406 = "2026-12-01"                                            # scanned on or after: the older papers are settled
WHO_S1406 = "system — Yuvika's handwritten challan (S1406)"
_S1406_PERSON = ("relane", "desk_saved", "doc_kind", "kind", "subgroup")


def s1406_on(db):
    return str(_setting(db, SWITCH_S1406, "on") or "on").strip().lower() in ("on", "1", "yes", "true")


def _s1406_person(db, bid):
    """A person (not the system, the server or a kit) has placed this paper."""
    for (w,) in db.execute("SELECT who FROM bill_audit WHERE bill_id=? AND action IN (%s)" % ",".join("?" * len(_S1406_PERSON)), (bid,) + _S1406_PERSON):
        w = (w or "").strip().lower()
        if w and not w.startswith(("server", "system")) and not re.match(r"s\d", w):
            return True
    return False


def _s1406_handwritten(db, bid):
    try:
        r = db.execute("SELECT data FROM claude_reading WHERE bill_id=? AND ok=1", (bid,)).fetchone()
        return (json.loads(r[0] or "{}") or {}).get("handwritten") is True if r else False
    except (sqlite3.Error, TypeError, ValueError, AttributeError):
        return False


def _s1406_is_slip(db, b):
    """Her handwritten slip for the procedure room, by what is on the paper."""
    k, dk = (b["kind"] or ""), (b["doc_kind"] or "")
    if k not in ("Pharmacy", "Challan", "Estimate") or dk not in ("", "bill", "challan", "estimate"):
        return False
    if (b["bill_no"] or "").strip() or (b["challan_state"] or "") not in ("", "awaiting"):
        return False
    hand = _s1406_handwritten(db, b["id"])
    if dk in ("challan", "estimate"):
        if b["total_amount"] and not hand:
            return False                                             # rates and a total, not handwritten: a printed paper
    elif not hand:
        return False
    names = [r[0] for r in db.execute("SELECT item_name FROM bill_items WHERE bill_id=?", (b["id"],)) if (r[0] or "").strip()]
    return not (names and all(is_orthotic(n) for n in names))        # braces only: the pharmacy's


def s1406_home(db, only=None):
    """Send her waiting handwritten slips home. Commits. -> the ids moved."""
    out = []
    if not s1406_on(db):
        return out
    rows = db.execute("SELECT * FROM bills WHERE lane='pharmacy' AND status='captured' AND dup_of IS NULL AND page_of IS NULL AND challan_of IS NULL "
                      "AND lower(COALESCE(vendor,'')) LIKE '%yuvika%' AND COALESCE(bill_no,'')='' AND COALESCE(ocr_status,'')<>'reading' "
                      "AND substr(COALESCE(created_at,''),1,10)>=?" + (" AND id=?" if only is not None else "") + " ORDER BY id",
                      (SINCE_S1406,) + ((only,) if only is not None else ())).fetchall()
    rows = [b for b in rows if _s1406_is_slip(db, b) and not _s1406_person(db, b["id"])]
    if not rows:
        return out
    linked = set()
    try:
        linked = AR._s1106_linked() or set()
    except Exception:                                                # noqa: BLE001
        pass
    cp = sys.modules.get("clinic_papers")
    n = db.execute("SELECT COUNT(*) FROM bills WHERE COALESCE(lane,'clinic')='clinic' AND subgroup='procedure' AND status<>'rejected' "
                   "AND dup_of IS NULL AND lower(COALESCE(vendor,'')) LIKE '%yuvika%'").fetchone()[0]
    for b in rows:
        if b["id"] in linked:
            continue
        kind, status = AR._lane_kind_status("clinic")
        cur = db.execute("UPDATE bills SET lane='clinic', kind=?, status=?, subgroup='procedure', doc_kind='estimate', challan_state=NULL "
                         "WHERE id=? AND lane='pharmacy' AND status='captured' AND COALESCE(bill_no,'')=''", (kind, status, b["id"]))
        if cur.rowcount != 1:
            continue
        db.execute("INSERT INTO bill_audit(bill_id, at, who, action, detail) VALUES(?,?,?,?,?)",
                   (b["id"], _now(), WHO_S1406, "auto_lane", json.dumps(
                       {"from": "pharmacy", "to": "clinic", "group": "procedure", "evidence": n, "kind_from": b["kind"], "doc_kind_from": b["doc_kind"],
                        "challan_state_from": b["challan_state"], "via": "S1406: Yuvika, no bill number, a handwritten slip"}, ensure_ascii=False)))
        if cp is not None and hasattr(cp, "_accept"):
            cp._accept(db, b["id"], WHO_S1406)                       # as her earlier slips: no bill follows it, it never sits on Bills awaited
        out.append(b["id"])
    db.commit()
    return out


def _s1406_try(db, only=None):
    try:
        return s1406_home(db, only)
    except Exception as ex:                                          # noqa: BLE001 -- the page or the reading goes on as before
        print("procroom S1406 home: %s" % ex, file=sys.stderr)
        try:
            db.rollback()
        except Exception:                                            # noqa: BLE001
            pass
        return []


def waiting_papers(db):                                              # noqa: F811 -- S1406: her slips come home first
    _s1406_try(db)
    return _s1406_waiting_was(db)


def s1406_can_back(bid):
    """The check page: this paper came by itself, no person has placed it since, and no line of it is saved."""
    try:
        db = AR.get_db()
        b = db.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
        return bool(b is not None and (b["lane"] or "") == "clinic" and not saved_lines(db, b) and not _s1406_person(db, bid) and
                    db.execute("SELECT 1 FROM bill_audit WHERE bill_id=? AND action='auto_lane' AND who=?", (bid, WHO_S1406)).fetchone())
    except Exception:                                                # noqa: BLE001
        return False


def s1406_back_post():
    db = _s1362_gate()
    v = request.form.get("bid") or ""
    bid = int(v) if str(v).isdigit() else 0
    if not s1406_can_back(bid):
        flash("This paper stays here: its lines are saved, or someone has placed it.")
        return redirect(url_for("s1362_stock"))
    b = db.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
    db.execute("UPDATE bills SET lane='pharmacy', kind='Challan', status='captured', subgroup=NULL, doc_kind='challan', challan_state='awaiting', "
               "approved_by=NULL, approved_at=NULL WHERE id=?", (bid,))
    AR._audit_bill(db, bid, "relane", {"from": "clinic", "to": "pharmacy", "status_from": b["status"], "status": "captured",
                                       "via": "Procedure room: not ours (S1406)"})
    db.commit()
    flash("%s is sent to Pharmacy. It will not come back here by itself." % _stamp(b))
    return redirect(url_for("s1362_stock"))


# ============================================================================================== S1410_PROCROOM_TILES_BACK
# S1410 (Scan App S713, 16-Dec-2026). The owner, 14:06 IST: the procedure room's top section "was showing me in a good way in tiles useful
# information, which it is not showing now"; his "build" 14:10. Cause: S1362 put ONE page for him and Shavez in the old page's place, and
# the tiles (money) were left out for both. One block, appended; nothing above it is edited.
#  1 His page (his login only): the same six tiles on top -- spent, revenue, procedures done, Fibrecast in stock, waiting, morning
#    screen -- and, under the stock, the financial year month by month, folded. Shavez's page: nothing added, no rupee on it.
#  2 The figures are page_model's own rules without the per-patient rows (the walk holds the two equal). Any fault: the page without tiles.
#  3 A challan whose rates have not come yet is said on the tile and in the month (it counts Rs 0 until Yuvika's month photo).
#  4 The old page's own month links and its Show button (?ym= / ?fy=) open the old page again, not this one.
K_S1410 = "S1410"


def s1410_model(db):
    """The tiles and the year, for this month. No per-patient row is read into it."""
    today = _today()
    this = today.strftime("%Y-%m")
    fy0 = fy_of(today)
    months = fy_months(fy0, this)
    items = item_rows(db)
    allrows = counted_rows(db)
    floor = morning_from(db)
    wp = _s1406_waiting_was(db)
    wph = [p for p in photo_rows(db, None) if not p["checked_at"] or _s1137_unsaved(db, p)]
    fs = fin_span(max(floor, months[0] + "-01"), min(today.isoformat(), _month_end(months[-1])))
    fsm = {}
    for s in (fs or []):
        fsm.setdefault(s["day"][:7], []).append(s)
    rows = []
    for mo in months:
        here = [d for d in allrows if d["mo"] == mo and d["place"] == "proc"]
        bought = sum(d["amt"] or 0 for d in here if d["amt"] is not None)
        x = {"ym": mo, "label": _mlabel(mo), "short": _mlabel(mo).split(" ")[0], "bought": bought, "nch": len({_slip_key(d) for d in here}),
             "norate": len({_slip_key(d) for d in here if d["amt"] is None}), "procs": None, "ili": None, "other": None, "less": None,
             "cast_n": 0, "ili_n": 0, "other_n": 0}
        if mo >= floor[:7] and fs is not None:
            its = [i for s in fsm.get(mo, []) for i in s["items"]]
            x["procs"] = len(its)
            x["cast_n"] = len([i for i in its if i["grp"] == "cast"])
            x["ili_n"] = len([i for i in its if i["grp"] == "ili"])
            x["other_n"] = len(its) - x["cast_n"] - x["ili_n"]
            x["ili"] = sum(i["fee"] for i in its if i["grp"] == "ili")
            x["other"] = sum(i["fee"] for i in its if i["grp"] != "ili")
            x["less"] = x["ili"] + x["other"] - bought
        rows.append(x)
    known = [x for x in rows if x["procs"] is not None]
    year = {"bought": sum(x["bought"] for x in rows)}
    for k in ("procs", "ili", "other", "less"):
        year[k] = sum(x[k] for x in known) if known else None
    byid = {i["id"]: i for i in items}
    fib = []
    for s in stock_view(db, items, allrows, use_rows(db)):
        it = byid.get(s["id"]) or {}
        nm = it.get("name") or ""
        if norm(nm).startswith("fibrecast") and it.get("state") == "active":
            fib.append({"size": re.sub(r"(?i)^\s*fibre\s*cast(\s+bandage)?\s*", "", nm).strip() or nm, "red": bool(s["order"]), "counted": s["count"] is not None,
                        "word": ("%s roll%s" % (_plain(s["stock"]), "" if s["stock"] == 1 else "s")) if s["stock"] is not None else "—"})
    od = open_days(db)
    if od is None:
        mo_n, mo_w = None, "the slip book could not be read"
    else:
        mo_n = sum(x["n"] for x in od)
        mo_w = "nothing to fill" if not mo_n else (("patient slips of %s to fill" % _dmy(od[0]["day"])[:5]) if len(od) == 1 else
                                                   ("patient slips of %d days to fill" % len(od)))
    if not morning_on(db):
        mo_w += " · off for the staff"
    ww = " · ".join((["%d dealer challan%s" % (len(wp), "" if len(wp) == 1 else "s")] if wp else []) +
                    (["%d photo%s" % (len(wph), "" if len(wph) == 1 else "s")] if wph else [])) or "nothing waiting"
    return {"ym": this, "fy": fy0, "months": rows, "year": year, "cur": rows[-1], "book_ok": fs is not None, "floor": floor, "fib": fib,
            "fib_counted": any(f["counted"] for f in fib), "wait_n": len(wp) + len(wph), "wait_words": ww, "mo": {"n": mo_n, "words": mo_w}}


def s1410_tiles():
    """For the page: the model for the owner, None for anyone else or on any fault."""
    try:
        return s1410_model(AR.get_db()) if _role() == "owner" else None
    except Exception as ex:                                          # noqa: BLE001 -- the page opens without its tiles
        print("procroom S1410 tiles: %s" % ex, file=sys.stderr)
        return None


def init(ar):
    """Called once, at the foot of asset_register.py, after sorting_desk is mounted.
    S794 fold: every layer of it written once below, in the order they ran."""
    global AR, MOUNTED
    AR = ar
    ensure_at_mount(ar.DB_PATH)
    app = ar.app
    app.add_url_rule("/procroom", "s634_page", ar.owner_required(page_view))
    app.add_url_rule("/procroom/item", "s634_item", ar.owner_required(item_post), methods=["POST"])
    app.add_url_rule("/procroom/slip", "s634_slip", ar.owner_required(slip_post), methods=["POST"])
    app.add_url_rule("/procroom/rates", "s634_rates", ar.owner_required(rates_post), methods=["POST"])
    app.add_url_rule("/procroom/void", "s634_void", ar.owner_required(void_post), methods=["POST"])
    app.add_url_rule("/procroom/allow", "s634_allow", ar.owner_required(allow_post), methods=["POST"])
    app.add_url_rule("/procroom/month", "s635_month", ar.owner_required(month_page))                       # S635: the month end
    app.add_url_rule("/procroom/month/photos", "s635_photos", ar.owner_required(photos_post), methods=["POST"])
    app.add_url_rule("/procroom/month/photo/<int:pid>", "s635_photo", ar.owner_required(photo_file))
    app.add_url_rule("/procroom/month/check", "s635_check", ar.owner_required(check_post), methods=["POST"])
    app.add_url_rule("/procroom/month/remove", "s635_remove", ar.owner_required(remove_post), methods=["POST"])
    app.add_url_rule("/procroom/month/read", "s635_read", ar.owner_required(read_post), methods=["POST"])
    app.add_url_rule("/procroom/morning", "s637_morning", ar.checker_required(morning_page))                 # S637: the morning screen
    app.add_url_rule("/procroom/morning/save", "s637_save", ar.checker_required(morning_save), methods=["POST"])
    app.add_url_rule("/procroom/morning/switch", "s637_switch", ar.owner_required(switch_post), methods=["POST"])
    app.add_url_rule("/procroom/morning/api/open", "s648_open", open_door)                                  # S648: the count door (JSON)
    app.add_url_rule("/procroom/count", "s637_count", ar.owner_required(count_post), methods=["POST"])
    app.add_url_rule("/procroom/used", "s831_used", ar.owner_required(used_post), methods=["POST"])                 # S831: his month Save
    _s1133_mount(app, ar)                                                                          # S1133
    _s1137_mount(app, ar)                                                                          # S1137
    MOUNTED = True
    # was the layer over the init before it: S1236: the doors, the desk's script, Fill now
    ar.app.add_url_rule("/procroom/morning/api/day", "s1236_day", day_door)
    ar.app.add_url_rule("/procroom/desk.js", "s1236_js", desk_js)
    ar.app.jinja_env.globals["s1236_fillnow"] = _s1236_fillnow
    # was the layer over the init before it: S1238: the keep door, the order card
    ar.app.add_url_rule("/procroom/order/keep", "s1238_keep", ar.owner_required(s1238_keep_post), methods=["POST"])
    ar.app.jinja_env.globals["s1238_order"] = _s1238_order
    # was the layer over the init before it: S1362: the new doors; /procroom while ON
    app, vf = ar.app, ar.app.view_functions
    try:
        s1362_ensure_path(ar.DB_PATH) if hasattr(ar, "DB_PATH") else None
    except Exception as ex:                                          # noqa: BLE001
        print("procroom S1362 tables: %s" % ex, file=sys.stderr)
    if "s634_page" in vf and "s637_morning" in vf:
        old_page = vf["s634_page"]

        def s1362_page(*a, **k):
            try:
                if request.args.get("view") != "old" and s1362_on(ar.get_db()):
                    return s1362_stock_page()
            except Exception as ex:                                  # noqa: BLE001 -- any fault: the old page
                print("procroom S1362 page: %s" % ex, file=sys.stderr)
            return old_page(*a, **k)
        vf["s634_page"] = ar.owner_required(s1362_page)
        app.add_url_rule("/procroom/stock", "s1362_stock", ar.checker_required(s1362_stock_page))
        app.add_url_rule("/procroom/order/make", "s1362_make", ar.checker_required(s1362_make_post), methods=["POST"])
        app.add_url_rule("/procroom/order/<int:oid>", "s1362_order", ar.checker_required(s1362_order_view))
        app.add_url_rule("/procroom/order/mark", "s1362_mark", ar.checker_required(s1362_mark_post), methods=["POST"])
        app.add_url_rule("/procroom/order/close", "s1362_close", ar.checker_required(s1362_close_post), methods=["POST"])
        app.add_url_rule("/procroom/check/<int:bid>", "s1362_check", ar.checker_required(s1362_check))
        app.add_url_rule("/procroom/check/save", "s1362_check_save", ar.checker_required(s1362_check_save), methods=["POST"])
        app.add_url_rule("/procroom/received", "s1362_received", ar.checker_required(s1362_received_post), methods=["POST"])
        app.add_url_rule("/procroom/defaults", "s1362_defaults", ar.owner_required(s1362_defaults_page))
        app.add_url_rule("/procroom/defaults/save", "s1362_defaults_save", ar.owner_required(s1362_defaults_save), methods=["POST"])
        app.add_url_rule("/procroom/defaults/copy", "s1362_defaults_copy", ar.owner_required(s1362_defaults_copy), methods=["POST"])
        app.add_url_rule("/procroom/api/console", "s1362_console", ar.checker_required(s1362_console))
        if "s1236_js" in vf:
            vf["s1236_js"] = s1362_desk_js
    else:
        print("procroom S1362: the procedure room is not mounted -- left as before", file=sys.stderr)
    _s1362_reg()
    # was the layer over the init before it: S1406: after every reading; the way back; the switch
    try:
        if not getattr(ar, "_s1406_bg", False) and callable(getattr(ar, "_bg_extract", None)):
            was = ar._bg_extract

            def _bg_extract(bid, path, _reading=None):               # S1406: the reading as before, then her slip goes home
                res = was(bid, path, _reading=_reading)
                try:
                    d = sqlite3.connect(ar.DB_PATH, timeout=30)
                    d.row_factory = sqlite3.Row
                    try:
                        _s1406_try(d, bid)
                    finally:
                        d.close()
                except Exception as ex:                              # noqa: BLE001 -- never raises into a reading
                    print("procroom S1406 after the reading: %s" % ex, file=sys.stderr)
                return res
            ar._bg_extract, ar._s1406_bg = _bg_extract, True
        ar.app.jinja_env.globals["s1406_can_back"] = s1406_can_back
        ar.app.add_url_rule("/procroom/check/back", "s1406_back", ar.checker_required(s1406_back_post), methods=["POST"])
        sw = sys.modules.get("switches")
        if sw is not None and hasattr(sw, "register"):
            sw.register(SWITCH_S1406, "Yuvika's handwritten challans go to the Procedure room", "Stock & procedure room",
                        "Scanned under Pharmacy by mistake, they still come to your Procedure room page to be checked. Printed, numbered bills stay with Pharmacy.", "on")
    except Exception as ex:                                          # noqa: BLE001
        print("procroom S1406: not mounted -- %s" % ex, file=sys.stderr)
    # was the layer over the init before it: S1410: the tiles' words; ?ym= / ?fy= = the old page
    try:
        ar.app.jinja_env.globals.update(s1410_tiles=s1410_tiles, s1410_rs=rs, s1410_n=_n, s1410_dmy=_dmy)
        vf = ar.app.view_functions
        if "s1362_stock" in vf and "s634_page" in vf and not getattr(ar, "_s1410_page", False):
            was_l6, old = vf["s634_page"], ar.owner_required(page_view)

            def s1410_page(*a, **k):
                if request.args.get("ym") or request.args.get("fy"):
                    return old(*a, **k)                              # the old page's own links: a month, a financial year
                return was_l6(*a, **k)
            vf["s634_page"], ar._s1410_page = s1410_page, True
    except Exception as ex:                                          # noqa: BLE001
        print("procroom S1410: not mounted -- %s" % ex, file=sys.stderr)
    return VERSION


if __name__ == "__main__":
    # the installer's data steps:  python3 procroom.py --ensure <assets.db>  |  --seed <assets.db>  |  --floor <assets.db> (S635)
    if len(sys.argv) >= 3 and sys.argv[1] == "--ensure":
        print("procroom %s: tables ready (%s)" % (VERSION, ", ".join(ensure_path(sys.argv[2]))))
    elif len(sys.argv) >= 3 and sys.argv[1] == "--s1362-ensure":           # S1362: the order / defaults tables
        print("procroom %s: tables ready (%s)" % (VERSION, s1362_ensure_path(sys.argv[2])))
    elif len(sys.argv) >= 3 and sys.argv[1] == "--seed":
        sys.exit(seed_step(sys.argv[2]))
    elif len(sys.argv) >= 3 and sys.argv[1] == "--floor":                   # S635
        sys.exit(floor_step(sys.argv[2]))
    elif len(sys.argv) >= 3 and sys.argv[1] == "--s1133-data":              # S1133: Stockinette in 10 m rolls; the Gloster spellings
        sys.exit(s1133_rolls(sys.argv[2]))
    elif len(sys.argv) >= 3 and sys.argv[1] == "--s1137-reread":            # S1137: the month photos read slip by slip
        _up = sys.argv[3] if (len(sys.argv) >= 4 and not sys.argv[3].startswith("--")) else os.environ.get(
            "ASSETS_UPLOADS", os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads"))
        sys.exit(s1137_reread(sys.argv[2], os.path.join(_up, PHOTO_DIR), dry="--dry" in sys.argv))
    else:
        print(__doc__)
