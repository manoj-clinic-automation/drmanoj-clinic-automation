#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""supplier_statement.py -- S1218_SUPPLIER_STATEMENT (the Scan App, S674, 11-Dec-2026).

THE OWNER'S WORD
    10:30 board item (tracker kecc41peboxa0bevroxl): the BL Computers statement B-0432 read correctly; their bills may be joined
    to the statement's lines; warranties tracked; the payment recorded -- cash / cheque (date, cheque no., account).
    18:11 / 18:13 / 18:14: every item goes to a machine -- ONE tap allots a line to a machine, Replaced (the machine's old one of
    the same kind goes out by itself, the same date) or Added (new); the dates come from the statement (or BL's own bill when it
    is scanned and joined -- the bill's date wins). 18:43: the UPS batteries are allotted from the UPS list already on the
    Batteries page. 18:46: the machine list (PCs Medical, Lab; laptops DTH lab, Reception, Chamber (Shavez), manojz; printers
    Epson L455 + HP 1007 in his chamber, one HP laser shared by reception and medical, one HP mono laser each in the Lab and
    the DTH lab). 18:49: the register's 'HP laptop' is manojz. 18:56: mock-up OK (https://claude.ai/artifact/QwtDE9mYjcain5YoNXyru7,
    boards Statement, One tap, Machine, Batteries, Payment, Join, Reach -- FINAL).

WHAT IT IS
    A part of the asset app, mounted from scanapp_home.py's init (one guarded block): if this file is absent or cannot load, the
    app runs exactly as before. It edits no other file. At mount it re-binds, as S1216 itself does:
      scanapp_home.tiles          -- + the 7th tile 'Computers' (PCs . laptops . printers . 'N to allot', amber while any waits)
      sorting_desk._s838_parts    -- Go to: 'Computers' in group 3, 'Supplier statements' in group 4
      asset_machine.paper_line    -- a statement's paper page carries one line: 'Supplier statement -- open as statement'
    Its pages (the /scanapp prefix is added by the app's middleware), the owner and the managers (checker gate); a manager only
    while the switch s1218.on is on (absent = OFF):
      GET  /computers                           the machines (PCs, laptops, printers) with their parts; a waiting statement on top
      GET  /statements                          every supplier statement: lines, to allot, paid
      GET  /statements/<sid>                    one statement, line by line (date, bill no., item, amount, their bill, where, warranty)
      GET|POST /statements/line/<lid>/allot     the one tap: a machine (or a UPS from the Batteries page), then Replaced / Added
      POST /statements/line/<lid>/warranty      the warranty chip: none . 6 . 12 . 24 months
      POST /statements/allot/<aid>/undo         a wrong tap undone (the owner): the old part back in use, nothing deleted
      GET|POST /statements/<sid>/pay            the payment, recorded once (cash / cheque: date, no., account, by)

WHERE IT WRITES
    Its own tables (additive, made at mount): it_machine, stmt_paper, stmt_line, stmt_allot, stmt_pay.
    asset_part rows exactly as asset_machine writes them (fingerprints asset_created_at / bill_created_at), its reminders through
    asset_machine.sync_asset; a battery through batteries.save_fit (the previous battery out on the same date) and fix_fit to undo;
    a new machine as an assets row (S1059's shape). It never writes a paper (D664) and never deletes a row: an undone part is taken
    off its machine as S557's own detach does (asset_id = -asset_id), a battery fit is voided by batteries' own fix_fit.

THE DATA STEP (installer, once, guarded, under one write lock): seed(db) -- the ten machines of his 18:46 list + manojz mapped onto the existing record;
    B-0432 as a statement with its ten lines (the eight bills of Sep-Nov, one invoice of two items, and their Rs 32,900 receipt).
    A second run changes nothing.
"""
# S1219_STATEMENT_PAYMENT_PLACES (the Scan App, S675, 11-Dec-2026; his words 20:48-20:53 11-Dec, D1363; F-2109, F-2110, F-2111):
#   (1) the statement's payment IS the paper's payment: written through the sorting desk's own Save (paid by Dr MK -> the paper
#       filed once under My expense - Dr MK, as a bill, with its 'Paid?'), or the desk's record_payment (paid by the Clinic);
#       stmt_pay keeps only a pointer (paper_payment_id) and the account -- one record of the money (A-D275).
#   (2) his own pages only: each line's place = the machine's place; Replaced = R&M of that place, Added = new equipment of it;
#       the four totals on the statement (the accountants see the paper and its payment only, D1363).
#   (3) '+ another machine' asks the place (Clinic / NK Pathology / Sanjeevni / Home), never defaulted (F-2111).
#   (4) no battery place is made where batteries.auto_places makes one from the machine's name (F-2110).
#   (5) the supplier's ledger: /statements/supplier/<sid> -- every paper of the supplier, each payment, the balance; linked from
#       the statement, Supplier statements, Computers and the supplier's vendor page (re-bound at load, no edit).
#   heal_s1219(db): the data step (installer, once, guarded; a second run changes nothing).
import datetime
import json
import re
import sqlite3
import sys

from flask import abort, g, redirect, render_template_string, request, url_for
from markupsafe import Markup, escape

VERSION = "S1218"
VERSION_S1219 = "S1219"
AR = None
MOUNTED = False
OLD = {}
TODAY = None                                                          # the walk sets a made-up day here
SWITCH = "s1218.on"

DDL = (
    "CREATE TABLE IF NOT EXISTS it_machine(id INTEGER PRIMARY KEY, seed_key TEXT UNIQUE, asset_id INTEGER NOT NULL, "
    "asset_created_at TEXT NOT NULL, short TEXT NOT NULL, grp TEXT NOT NULL, sort INTEGER NOT NULL DEFAULT 0, made_by TEXT, made_at TEXT)",
    "CREATE TABLE IF NOT EXISTS stmt_paper(id INTEGER PRIMARY KEY, bill_id INTEGER NOT NULL, bill_created_at TEXT NOT NULL, "
    "vendor TEXT NOT NULL, vendor_like TEXT NOT NULL DEFAULT '', period TEXT NOT NULL DEFAULT '', opening TEXT NOT NULL DEFAULT '', "
    "pen_note TEXT NOT NULL DEFAULT '', pay_hint TEXT NOT NULL DEFAULT '', made_by TEXT, made_at TEXT, UNIQUE(bill_id, bill_created_at))",
    "CREATE TABLE IF NOT EXISTS stmt_line(id INTEGER PRIMARY KEY, stmt_id INTEGER NOT NULL, n INTEGER NOT NULL, "
    "kind TEXT NOT NULL CHECK(kind IN ('bill','receipt')), day TEXT NOT NULL, vch TEXT NOT NULL DEFAULT '', item TEXT NOT NULL DEFAULT '', "
    "qty REAL, amount REAL NOT NULL, part_kind TEXT NOT NULL DEFAULT '', warranty_months INTEGER, UNIQUE(stmt_id, n))",
    "CREATE TABLE IF NOT EXISTS stmt_allot(id INTEGER PRIMARY KEY, line_id INTEGER NOT NULL, "
    "target TEXT NOT NULL CHECK(target IN ('asset','battery')), target_id INTEGER NOT NULL, target_created_at TEXT NOT NULL DEFAULT '', "
    "mode TEXT NOT NULL CHECK(mode IN ('replaced','added')), day TEXT NOT NULL, new_row INTEGER, old_row INTEGER, "
    "old_made INTEGER NOT NULL DEFAULT 0, place_made INTEGER, by_whom TEXT, at TEXT, undone_at TEXT NOT NULL DEFAULT '', "
    "undone_by TEXT NOT NULL DEFAULT '')",
    "CREATE UNIQUE INDEX IF NOT EXISTS stmt_allot_live ON stmt_allot(line_id) WHERE undone_at=''",
    "CREATE TABLE IF NOT EXISTS stmt_pay(id INTEGER PRIMARY KEY, stmt_id INTEGER NOT NULL, mode TEXT NOT NULL CHECK(mode IN ('cash','cheque')), "
    "day TEXT NOT NULL, cheque_no TEXT NOT NULL DEFAULT '', account TEXT NOT NULL DEFAULT '', amount REAL NOT NULL, "
    "paid_by TEXT NOT NULL DEFAULT '', by_whom TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '')",
    "CREATE UNIQUE INDEX IF NOT EXISTS stmt_pay_live ON stmt_pay(stmt_id) WHERE voided_at=''",
)
TABLES = ("it_machine", "stmt_paper", "stmt_line", "stmt_allot", "stmt_pay")

GROUP_WORD = (("pc", "PCs"), ("laptop", "Laptops"), ("printer", "Printers"), ("other", "Other machines"))
IT_CATEGORY = "IT / Electronics"
CLINIC, NK = "Dr Manoj Clinic", "NK Pathology"
# his 18:46 list (seed_key, short name on the tap, group, entity, the register's name, sort)
MACHINES = (
    ("med_pc", "Medical PC", "pc", CLINIC, "Medical PC", 10),
    ("lab_pc", "Lab PC (NK)", "pc", NK, "Lab PC (NK Pathology)", 20),
    ("dth_laptop", "DTH lab laptop", "laptop", NK, "DTH lab laptop", 30),
    ("rec_laptop", "Reception laptop", "laptop", CLINIC, "Reception laptop", 40),
    ("chamber_laptop", "Chamber laptop (Shavez)", "laptop", CLINIC, "Chamber laptop (Shavez)", 50),
    ("p_epson", "Epson L455 (my chamber)", "printer", CLINIC, "Printer — Epson L455 (Dr Manoj's chamber)", 70),
    ("p_hp1007", "HP 1007 (my chamber)", "printer", CLINIC, "Printer — HP LaserJet 1007 (Dr Manoj's chamber)", 80),
    ("p_shared", "HP laser (reception + medical)", "printer", CLINIC, "Printer — HP laser, shared by reception and medical (model to confirm)", 90),
    ("p_lab", "HP mono laser (Lab)", "printer", NK, "Printer — HP mono laser (Lab)", 100),
    ("p_dth", "HP mono laser (DTH lab)", "printer", NK, "Printer — HP mono laser (DTH lab)", 110),
)
# the existing record his 18:49 word names: 'HP laptop' bought from BL Computers on 12-01-2025 for Rs 84,000 = manojz (matched by
# its name and price; mapped only when exactly one record matches)
MANOJZ = {"seed_key": "manojz", "short": "manojz", "grp": "laptop", "sort": 60, "name_like": "%laptop%", "price": 84000.0}

# B-0432, read line by line from the paper (S674's reading, his OK on the mock-up): BL Computers' ledger account
BL_STATEMENT = {
    "stamp": "B-0432", "vendor_like": "B%L%COMPUTER%", "total": 10350.0, "vendor": "B.L. Computers",
    "period": "01-04-2026 to [the day is unclear on the paper]-12-2026",
    "opening": "Brought forward: Dr 88,340 . Cr 55,440",
    "pen_note": "Pen note on the paper: 'Paid by Dr. M.K. -- cheque ...0799 -- Amt 10350 -- Date 4/12/26' (ticked)",
    "pay_hint": json.dumps({"mode": "cheque", "day": "2026-12-04", "cheque_no": "...0799", "amount": 10350.0, "paid_by": "Dr MK"}),
    "lines": (
        (1, "bill", "2026-09-14", "BLC/26-27/2592", "Lapcare battery", 1, 1800.0),
        (2, "receipt", "2026-09-15", "Receipt", "Received from you", None, 32900.0),
        (3, "bill", "2026-09-16", "BLC/26-27/2641", "Enter Nitro FI 5G router", 1, 1950.0),
        (4, "bill", "2026-09-20", "BLC/26-27/2707", "Mouse", 1, 600.0),
        (5, "bill", "2026-09-21", "BLC/26-27/2734", "VGA cable, 10 m", 1, 550.0),
        (6, "bill", "2026-10-03", "BLC/26-27/2873", "Artis Powersafe 600VA UPS", 1, 2250.0),
        (7, "bill", "2026-10-14", "BLC/26-27/3055", "Zeb UPS battery 12V 7.2Ah", 2, 1600.0),
        (8, "bill", "2026-11-06", "BLC/26-27/3444", "HP USB keyboard", 1, 500.0),
        (9, "bill", "2026-11-13", "BLC/26-27/3565", "ant sports dongle ae300", 1, 450.0),
        (10, "bill", "2026-11-13", "BLC/26-27/3565", "Dell wireless mouse", 1, 650.0),
    ),
}
WARRANTY_CHOICES = (0, 6, 12, 24)
SANJEEVNI = "Sanjeevni Medicos"
PLACES = (("clinic", "Clinic", CLINIC), ("nk", "NK Pathology", NK), ("sanj", "Sanjeevni", SANJEEVNI), ("home", "Home", "Personal"))
PLACE_ENT = {k: e for k, _w, e in PLACES}
ENT_WORD = {e: w for _k, w, e in PLACES}
KIND_RULES = (
    (r"ups\s*batter|batter.*\bups\b|\b12\s*v\b.*\bah\b", "UPS battery"),
    (r"batter", "Battery"),
    (r"\bups\b|power\s*safe", "UPS"),
    (r"router|modem", "Router"),
    (r"mouse", "Mouse"),
    (r"key\s*board", "Keyboard"),
    (r"cable|cord", "Cable"),
    (r"dongle|wi-?fi|adapter", "Wi-Fi dongle"),
    (r"toner|cartridge|\bink\b|drum", "Cartridge"),
    (r"monitor|display|screen", "Monitor"),
    (r"\bssd\b|hard\s*disk|\bhdd\b", "Disk"),
    (r"\bram\b|memory", "Memory"),
)


class Refused(Exception):
    """One plain line for the person; nothing is saved."""


# ---------------------------------------------------------------------------------------------- small helpers
def part_kind(item):
    t = (item or "").lower()
    for rx, k in KIND_RULES:
        if re.search(rx, t):
            return k
    return "Part"


def default_months(kind):
    return 12 if kind == "UPS battery" else None                      # BL Computers' 1-year battery warranty (the Batteries page)


def _today():
    return TODAY or datetime.date.today()


def _now():
    try:
        return AR._now_ist()
    except Exception:                                                # noqa: BLE001
        return (datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d %H:%M")


def _who():
    try:
        return g.user["display_name"] or g.user["username"]
    except Exception:                                                # noqa: BLE001
        return ""


def _role():
    try:
        return AR._s559_role(g.user)
    except Exception:                                                # noqa: BLE001
        return ""


def _owner():
    return _role() == "owner"


def _iso(s):
    """'2026-11-13', '13-11-2026', '13/11/2026', '13-11-26' -> a date, else None."""
    s = (s or "").strip()
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", s[:10])
    try:
        if m:
            return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        m = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{2}|\d{4})", s)
        if m:
            y = int(m.group(3))
            return datetime.date(y + 2000 if y < 100 else y, int(m.group(2)), int(m.group(1)))
    except ValueError:
        return None
    return None


def dmy(s):
    d = s if isinstance(s, datetime.date) else _iso(s)
    return d.strftime("%d-%m-%Y") if d else (s or "")


def add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    y, m = d.year + y, m + 1
    for day in (d.day, 30, 29, 28):
        try:
            return datetime.date(y, m, day)
        except ValueError:
            continue
    return d


def inr(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return ""
    neg, v = v < 0, abs(round(v))
    s = "%d" % v
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head)
        s = head + "," + tail
    return ("-" if neg else "") + s


def _audit(db, action, detail):
    try:
        db.execute("INSERT INTO desk_audit(at, who, action, detail) VALUES(?,?,?,?)",
                   (_now(), _who() or "S1218", action, json.dumps(detail or {}, ensure_ascii=False)[:500]))
    except sqlite3.OperationalError:
        pass


def _setting(db, key):
    try:
        r = db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return r[0] if r else None
    except sqlite3.Error:
        return None


def switch_on(db):
    return (_setting(db, SWITCH) or "").strip().lower() in ("1", "on", "yes", "true")


def may_use(db, role=None):
    role = _role() if role is None else role
    return role == "owner" or (role == "manager" and switch_on(db))


def _am():
    m = sys.modules.get("asset_machine")
    return m if (m is not None and getattr(m, "MOUNTED", False)) else None


def _bt():
    return sys.modules.get("batteries")


# ---------------------------------------------------------------------------------------------- the database's part
def ensure(db):
    """Additive and idempotent. Two gunicorn workers start at once: 'already exists' from the second is normal."""
    for d in DDL:
        try:
            db.execute(d)
        except sqlite3.OperationalError as ex:
            if "already exists" not in str(ex).lower():
                raise
    try:                                                              # S1219: the paper's payment (S560 paper_payment) it points at
        db.execute("ALTER TABLE stmt_pay ADD COLUMN paper_payment_id INTEGER")
    except sqlite3.OperationalError as ex:
        if "duplicate column" not in str(ex).lower():
            raise
    db.commit()


def ensure_path(db_path, timeout=5):
    c = sqlite3.connect(db_path, timeout=timeout)
    try:
        ensure(c)
    finally:
        c.close()


def _paper(db, bid, created):
    if not bid:
        return None
    return db.execute("SELECT * FROM bills WHERE id=? AND COALESCE(created_at,'')=?", (bid, created or "")).fetchone()


def statements(db):
    """[(stmt row, its paper)] -- a statement shows only while its paper still carries the fingerprint stored with it."""
    out = []
    for s in db.execute("SELECT * FROM stmt_paper ORDER BY id DESC").fetchall():
        b = _paper(db, s["bill_id"], s["bill_created_at"])
        if b is not None:
            out.append((s, b))
    return out


def stmt_of_paper(db, bid):
    for s, b in statements(db):
        if b["id"] == bid:
            return s
    return None


def _num_tail(vch):
    m = re.search(r"(\d+)\s*$", vch or "")
    return m.group(1) if m else ""


def joins(db, s):
    """{vch: (paper, state)} -- their own bills scanned later, joined by bill no. (never by guess): a paper of the same supplier,
    not this statement, not set aside, whose bill no. carries the line's number. state 'joined' when its total equals the
    invoice's total (to a rupee), else 'amount' (shown amber, not joined). Read when the page is read; nothing is written."""
    lines = db.execute("SELECT * FROM stmt_line WHERE stmt_id=? AND kind='bill' ORDER BY n", (s["id"],)).fetchall()
    inv = {}
    for l in lines:
        inv[l["vch"]] = inv.get(l["vch"], 0.0) + float(l["amount"] or 0)
    try:
        cands = db.execute("SELECT * FROM bills WHERE upper(COALESCE(vendor,'')) LIKE ? AND id<>? AND COALESCE(status,'')<>'rejected' "
                           "AND COALESCE(bill_no,'')<>'' ORDER BY id", (s["vendor_like"] or "%", s["bill_id"])).fetchall()
    except sqlite3.Error:
        cands = []
    out = {}
    for vch, tot in inv.items():
        n = _num_tail(vch)
        if not n:
            continue
        for b in cands:
            if re.search(r"(?<!\d)%s(?!\d)" % re.escape(n), b["bill_no"] or ""):
                ok = b["total_amount"] is not None and abs(float(b["total_amount"]) - tot) <= 1.0
                out[vch] = (b, "joined" if ok else "amount")
                if ok:
                    break
    return out


def receipt_paper(db, s, l):
    """A receipt line: the supplier's paper of exactly that amount (the cheque it was), else None."""
    try:
        return db.execute("SELECT * FROM bills WHERE upper(COALESCE(vendor,'')) LIKE ? AND id<>? AND COALESCE(status,'')<>'rejected' "
                          "AND abs(COALESCE(total_amount,0)-?)<=1 ORDER BY id LIMIT 1",
                          (s["vendor_like"] or "%", s["bill_id"], float(l["amount"] or 0))).fetchone()
    except sqlite3.Error:
        return None


def eff_day(l, jn):
    """The line's date: its joined bill's own date when that bill is joined (the bill's date wins), else the statement's."""
    j = jn.get(l["vch"])
    if j and j[1] == "joined":
        d = _iso(j[0]["bill_date"])
        if d:
            return d
    return _iso(l["day"])


def live_allot(db, lid):
    return db.execute("SELECT * FROM stmt_allot WHERE line_id=? AND undone_at='' ORDER BY id DESC LIMIT 1", (lid,)).fetchone()


# ---------------------------------------------------------------------------------------------- the machines
def machines(db):
    """[it_machine row + the asset] -- a machine shows only while its record still carries the fingerprint stored with it."""
    out = []
    for m in db.execute("SELECT * FROM it_machine ORDER BY sort, id").fetchall():
        a = db.execute("SELECT * FROM assets WHERE id=? AND COALESCE(created_at,'')=?", (m["asset_id"], m["asset_created_at"])).fetchone()
        if a is not None:
            out.append((m, a))
    return out


def live_parts(db, a):
    try:
        return db.execute("SELECT * FROM asset_part WHERE asset_id=? AND asset_created_at=? AND removed_on IS NULL ORDER BY name, id",
                          (a["id"], a["created_at"])).fetchall()
    except sqlite3.Error:
        return []


def ups_places(db, owner):
    bt = _bt()
    if bt is None:
        return []
    try:
        return [p for p in bt.places(db, owner) if p["grp"] in ("online_ups", "small_ups")]
    except Exception:                                                # noqa: BLE001
        return []


def _loc_for(db, entity):
    try:
        return AR.entity_default_location_id(entity)
    except Exception:                                                # noqa: BLE001
        r = db.execute("SELECT id FROM locations ORDER BY id LIMIT 1").fetchone()
        return r[0] if r else None


def add_machine(db, short, grp, entity, name, sort, key=None, who=None, uid=None):
    """A new machine record (S1059's shape) and its it_machine row. No commit. Returns (it_machine id, asset id)."""
    ent = db.execute("SELECT id FROM entities WHERE name=?", (entity,)).fetchone()
    loc = _loc_for(db, entity)
    if loc is None:
        raise Refused("There is no place (location) in the register to put the machine in.")
    aid = db.execute("INSERT INTO assets(name, location_id, category, status, contract_type, notes, created_by, entity_id, kind) "
                     "VALUES(?,?,?,'Active','None',?,?,?,'Asset')",
                     (name[:120], loc, IT_CATEGORY, "Added by S1218 (computers list) -- details to come from the PC itself", uid,
                      ent[0] if ent else None)).lastrowid
    cr = db.execute("SELECT created_at FROM assets WHERE id=?", (aid,)).fetchone()[0]
    mid = db.execute("INSERT INTO it_machine(seed_key, asset_id, asset_created_at, short, grp, sort, made_by, made_at) VALUES(?,?,?,?,?,?,?,?)",
                     (key, aid, cr, short[:60], grp, sort, who or _who(), _now())).lastrowid
    _audit(db, "s1218_machine_added", {"asset": aid, "name": name, "short": short})
    return mid, aid


# ---------------------------------------------------------------------------------------------- the one tap
def _line(db, lid):
    try:
        l = db.execute("SELECT * FROM stmt_line WHERE id=?", (int(lid),)).fetchone()
    except (TypeError, ValueError):
        l = None
    if l is None:
        raise Refused("There is no such line.")
    s = db.execute("SELECT * FROM stmt_paper WHERE id=?", (l["stmt_id"],)).fetchone()
    if s is None or _paper(db, s["bill_id"], s["bill_created_at"]) is None:
        raise Refused("The statement's paper is no longer there.")
    return l, s


def _months(l):
    return l["warranty_months"] if l["warranty_months"] is not None else default_months(l["part_kind"])


def _till(day, months):
    return add_months(day, int(months)).isoformat() if (day and months) else None


def allot_asset(db, l, s, aid, mode, day, owner):
    a = db.execute("SELECT * FROM assets WHERE id=?", (aid,)).fetchone()
    if a is None or not any(x[1]["id"] == a["id"] for x in machines(db)):
        raise Refused("Pick one of the machines on the list.")
    if mode not in ("replaced", "added"):
        raise Refused("Tap Replaced or Added (new).")
    kind = l["part_kind"] or part_kind(l["item"])
    who, at, afp = _who(), _now(), a["created_at"]
    old_row, old_made = None, 0
    if mode == "replaced":
        old = db.execute("SELECT * FROM asset_part WHERE asset_id=? AND asset_created_at=? AND lower(name)=lower(?) AND removed_on IS NULL "
                         "ORDER BY COALESCE(fitted_on,'') DESC, id DESC LIMIT 1", (a["id"], afp, kind)).fetchone()
        if old is not None:
            if old["fitted_on"] and _iso(old["fitted_on"]) and _iso(old["fitted_on"]) > day:
                raise Refused("The %s's present %s went in on %s -- after this bill's date." % (a["name"], kind.lower(), dmy(old["fitted_on"])))
            db.execute("UPDATE asset_part SET removed_on=?, removed_by=? WHERE id=?", (day.isoformat(), who, old["id"]))
            old_row = old["id"]
        else:                                                         # the old one was never recorded: it is recorded as going out
            old_row = db.execute("INSERT INTO asset_part(asset_id, name, make, fitted_on, removed_on, removed_by, by_whom, at, asset_created_at) "
                                 "VALUES(?,?,?,?,?,?,?,?,?)", (a["id"], kind, "(the old one)", None, day.isoformat(), who, who, at, afp)).lastrowid
            old_made = 1
    months = _months(l)
    new_row = db.execute("INSERT INTO asset_part(asset_id, name, make, model, fitted_on, warranty_till, bill_id, by_whom, at, asset_created_at, "
                         "bill_created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                         (a["id"], kind, (l["item"] or "")[:120], "%s . %s" % (s["vendor"], l["vch"]), day.isoformat(), _till(day, months),
                          s["bill_id"], who, at, afp, s["bill_created_at"])).lastrowid
    place_made = None
    if kind == "UPS" and mode == "added" and not auto_will(db, a):    # a new UPS: its battery place (S1219 F-2110: not where auto_places makes one)
        place_made = _new_ups_place(db, "%s UPS" % _short_of(db, a), "Added from %s's statement %s" % (s["vendor"], _stamp(db, s)))
    am = _am()
    if am is not None:
        am.sync_asset(db, a["id"])
    return db.execute("INSERT INTO stmt_allot(line_id, target, target_id, target_created_at, mode, day, new_row, old_row, old_made, place_made, "
                      "by_whom, at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                      (l["id"], "asset", a["id"], afp, mode, day.isoformat(), new_row, old_row, old_made, place_made, who, at)).lastrowid


def _short_of(db, a):
    r = db.execute("SELECT short FROM it_machine WHERE asset_id=? AND asset_created_at=?", (a["id"], a["created_at"])).fetchone()
    return r[0] if r else (a["name"] or "Machine")


def _stamp(db, s):
    b = _paper(db, s["bill_id"], s["bill_created_at"])
    try:
        return (b["stamp_no"] or "") if b is not None else ""
    except (IndexError, KeyError):
        return ""


def _new_ups_place(db, name, sub):
    bt = _bt()
    if bt is None:
        raise Refused("The Batteries page is not running just now.")
    name = re.sub(r"\s+", " ", name or "").strip()[:80]
    if not name:
        raise Refused("Type the UPS's name.")
    pid = db.execute("INSERT INTO battery_place(grp, name, sub, payer, supplier, warranty_months, life_months, owner_only, set_n, upkeep, "
                     "upkeep_months, sort, auto, made_by, made_at) VALUES('small_ups',?,?,'confirm',?,12,?,0,NULL,'backup',3,900,0,?,?)",
                     (name, sub[:120], bt.BL, bt.LIFE.get("ups", 30), "S1218 (%s)" % (_who() or "statement"), _now())).lastrowid
    _audit(db, "s1218_ups_place", {"place": pid, "name": name})
    return pid


def allot_battery(db, l, s, pid, day, owner):
    bt = _bt()
    if bt is None:
        raise Refused("The Batteries page is not running just now.")
    p = bt.place(db, pid)
    if p is None or not p["active"] or p["grp"] not in ("online_ups", "small_ups"):
        raise Refused("Pick one of the UPS units on the list.")
    if p["owner_only"] and not owner:
        raise Refused("That UPS is Dr Manoj's own.")
    prev = bt.current_fit(db, p["id"])
    m = re.search(r"(\d+(?:\.\d+)?)\s*ah", l["item"] or "", re.I)
    f = {"fitted_on": dmy(day), "supplier": p["supplier"] or bt.BL, "brand": (l["item"] or "")[:80],
         "ah": (m.group(1) + "Ah") if m else "", "set_n": str(int(l["qty"])) if l["qty"] else "",
         "warranty_months": str(_months(l) or ""), "price": str(l["amount"] or "")}
    try:
        fid = bt.save_fit(db, p, f, owner, who=_who())
    except ValueError as ex:
        raise Refused(str(ex))
    db.execute("UPDATE battery_fit SET bill_id=?, bill_created_at=? WHERE id=?", (s["bill_id"], s["bill_created_at"], fid))
    return db.execute("INSERT INTO stmt_allot(line_id, target, target_id, target_created_at, mode, day, new_row, old_row, by_whom, at) "
                      "VALUES(?,?,?,?,?,?,?,?,?,?)", (l["id"], "battery", p["id"], "", "replaced" if prev else "added", day.isoformat(), fid,
                                                     prev["id"] if prev else None, _who(), _now())).lastrowid


def do_allot(db, lid, f, owner):
    """The one tap. f: target 'asset:<id>' | 'battery:<place id>' | 'new_machine' (+ new_name, new_grp) | 'new_ups' (+ new_name);
    mode 'replaced' | 'added'. Under one write lock; commits. Returns (statement, the line's words)."""
    db.commit()
    db.execute("BEGIN IMMEDIATE")
    try:
        l, s = _line(db, lid)
        if l["kind"] != "bill":
            raise Refused("A receipt is not allotted.")
        if live_allot(db, l["id"]) is not None:
            raise Refused("This line is already allotted -- undo it first.")
        day = eff_day(l, joins(db, s))
        if day is None:
            raise Refused("This line has no date.")
        t = (f.get("target") or "").strip()
        mode = (f.get("mode") or "").strip()
        kind = l["part_kind"] or part_kind(l["item"])
        if t == "new_machine":
            grp = f.get("new_grp") if f.get("new_grp") in dict(GROUP_WORD) else "other"
            nm = re.sub(r"\s+", " ", f.get("new_name") or "").strip()
            if not nm:
                raise Refused("Type the new machine's name.")
            uid = g.user["id"] if hasattr(g, "user") and g.user else None
            ent = PLACE_ENT.get((f.get("new_place") or "").strip())          # S1219 F-2111: asked, never defaulted
            if not ent:
                raise Refused("Tap where the new machine is: Clinic, NK Pathology, Sanjeevni or Home.")
            ensure_entity(db, ent)
            _mid, aid = add_machine(db, nm, grp, ent, nm, 500, who=_who(), uid=uid)
            t = "asset:%d" % aid
        if t == "new_ups":
            pid = _new_ups_place(db, f.get("new_name") or "", "Added from %s's statement %s" % (s["vendor"], _stamp(db, s)))
            t = "battery:%d" % pid
        m = re.fullmatch(r"(asset|battery):(\d+)", t)
        if not m:
            raise Refused("Tap the machine it went to.")
        if m.group(1) == "battery":
            if kind != "UPS battery":
                raise Refused("Only a UPS battery goes into a UPS on the Batteries page.")
            allot_battery(db, l, s, int(m.group(2)), day, owner)
        else:
            if kind == "UPS battery":
                raise Refused("A UPS battery goes into a UPS -- tap one from the Batteries page's list.")
            allot_asset(db, l, s, int(m.group(2)), mode, day, owner)
        _audit(db, "s1218_allot", {"line": l["id"], "target": t, "mode": mode, "day": day.isoformat()})
        db.commit()
        return s, l
    except Exception:
        db.rollback()
        raise


def undo_allot(db, aid_, owner):
    if not owner:
        raise Refused("Only Dr Manoj undoes a tap.")
    db.commit()
    db.execute("BEGIN IMMEDIATE")
    try:
        try:
            x = db.execute("SELECT * FROM stmt_allot WHERE id=? AND undone_at=''", (int(aid_),)).fetchone()
        except (TypeError, ValueError):
            x = None
        if x is None:
            raise Refused("There is no such tap to undo.")
        l = db.execute("SELECT * FROM stmt_line WHERE id=?", (x["line_id"],)).fetchone()
        if x["target"] == "asset":
            # the new part: out on its own day (its reminder resolved), then taken off the machine as S557's detach does
            db.execute("UPDATE asset_part SET removed_on=COALESCE(removed_on, fitted_on), removed_by=? WHERE id=?", (_who(), x["new_row"]))
            if x["old_row"]:
                if x["old_made"]:
                    db.execute("UPDATE asset_part SET removed_by=? WHERE id=?", (_who(), x["old_row"]))
                else:
                    db.execute("UPDATE asset_part SET removed_on=NULL, removed_by=NULL WHERE id=?", (x["old_row"],))
            am = _am()
            if am is not None:
                am.sync_asset(db, x["target_id"])
            for rid in ([x["new_row"]] + ([x["old_row"]] if x["old_made"] else [])):
                db.execute("UPDATE asset_part SET asset_id=-asset_id, expiry_id=NULL WHERE id=? AND asset_id>0", (rid,))
            if x["place_made"]:
                db.execute("UPDATE battery_place SET active=0 WHERE id=?", (x["place_made"],))
        else:
            bt = _bt()
            if bt is None:
                raise Refused("The Batteries page is not running just now.")
            try:
                bt.fix_fit(db, x["new_row"], {"do": "void"}, owner)
            except (ValueError, PermissionError) as ex:
                raise Refused(str(ex))
        db.execute("UPDATE stmt_allot SET undone_at=?, undone_by=? WHERE id=?", (_now(), _who(), x["id"]))
        _audit(db, "s1218_undo", {"allot": x["id"], "line": x["line_id"]})
        db.commit()
        return l
    except Exception:
        db.rollback()
        raise


def set_warranty(db, lid, months):
    try:
        months = int(months)
    except (TypeError, ValueError):
        raise Refused("Pick none, 6, 12 or 24 months.")
    if months not in WARRANTY_CHOICES:
        raise Refused("Pick none, 6, 12 or 24 months.")
    db.commit()
    db.execute("BEGIN IMMEDIATE")
    try:
        l, s = _line(db, lid)
        db.execute("UPDATE stmt_line SET warranty_months=? WHERE id=?", (months, l["id"]))
        x = live_allot(db, l["id"])
        if x is not None:
            day = _iso(x["day"])
            if x["target"] == "asset":
                db.execute("UPDATE asset_part SET warranty_till=? WHERE id=?", (_till(day, months), x["new_row"]))
                am = _am()
                if am is not None:
                    am.sync_asset(db, x["target_id"])
            else:
                db.execute("UPDATE battery_fit SET warranty_months=? WHERE id=?", (months or None, x["new_row"]))
        _audit(db, "s1218_warranty", {"line": l["id"], "months": months})
        db.commit()
        return s
    except Exception:
        db.rollback()
        raise


def heal_dates(db):
    """BUILD_NORM s1: a bill of theirs joined AFTER a line was allotted moves that allotment to the bill's own date (the bill's
    date wins) -- the new part's in-date, the old part's out-date, the battery's fitted date. Idempotent; writes only when a date
    differs; under one write lock."""
    todo = []
    for s, _b in statements(db):
        jn = joins(db, s)
        for l in db.execute("SELECT * FROM stmt_line WHERE stmt_id=? AND kind='bill'", (s["id"],)).fetchall():
            x = live_allot(db, l["id"])
            d = eff_day(l, jn)
            if x is not None and d is not None and x["day"] != d.isoformat():
                todo.append((x, d, l))
    if not todo:
        return 0
    db.commit()
    db.execute("BEGIN IMMEDIATE")
    try:
        for x, d, l in todo:
            if x["target"] == "asset":
                db.execute("UPDATE asset_part SET fitted_on=?, warranty_till=? WHERE id=?", (d.isoformat(), _till(d, _months(l)), x["new_row"]))
                if x["old_row"]:
                    db.execute("UPDATE asset_part SET removed_on=? WHERE id=?", (d.isoformat(), x["old_row"]))
                am = _am()
                if am is not None:
                    am.sync_asset(db, x["target_id"])
            else:
                db.execute("UPDATE battery_fit SET fitted_on=? WHERE id=?", (d.isoformat(), x["new_row"]))
                if x["old_row"]:
                    db.execute("UPDATE battery_fit SET removed_on=? WHERE id=?", (d.isoformat(), x["old_row"]))
            db.execute("UPDATE stmt_allot SET day=? WHERE id=?", (d.isoformat(), x["id"]))
            _audit(db, "s1218_date_from_bill", {"allot": x["id"], "day": d.isoformat()})
        db.commit()
    except Exception:
        db.rollback()
        raise
    return len(todo)


def record_pay(db, sid, f):
    mode = (f.get("mode") or "").strip()
    if mode not in ("cash", "cheque"):
        raise Refused("Tap Cash or Cheque.")
    d = _iso(f.get("day"))
    if d is None:
        raise Refused("Type the date (dd-mm-yyyy).")
    if d > _today():
        raise Refused("The date %s is after today." % dmy(d))
    try:
        amt = float(str(f.get("amount") or "").replace(",", "").strip())
    except ValueError:
        raise Refused("Type the amount.")
    if amt <= 0:
        raise Refused("Type the amount.")
    chq = re.sub(r"\s+", " ", f.get("cheque_no") or "").strip()[:30]
    acct = re.sub(r"\s+", " ", f.get("account") or "").strip()[:60]
    if mode == "cheque" and not chq:
        raise Refused("Type the cheque no.")
    by = (f.get("paid_by") or "").strip()
    by = by if by in ("Dr MK", "Clinic") else "Clinic"
    db.commit()
    db.execute("BEGIN IMMEDIATE")
    try:
        s = db.execute("SELECT * FROM stmt_paper WHERE id=?", (sid,)).fetchone()
        if s is None or _paper(db, s["bill_id"], s["bill_created_at"]) is None:
            raise Refused("There is no such statement.")
        p = db.execute("SELECT * FROM stmt_pay WHERE stmt_id=? AND voided_at=''", (sid,)).fetchone()
        if p is not None and _pp_id(p) and _pp(db, _pp_id(p)) is None:    # S1219: its payment was removed on the desk -- the pointer goes
            db.execute("UPDATE stmt_pay SET voided_at=?, voided_by=? WHERE id=?", (_now(), "S1219 (the paper's payment was removed)", p["id"]))
            p = None
        if p is not None:
            raise Refused("Already paid on %s (%s%s) -- recorded once." % (dmy(p["day"]), p["mode"], (" " + p["cheque_no"]) if p["cheque_no"] else ""))
        ppid = paper_pay(db, _paper(db, s["bill_id"], s["bill_created_at"]), mode, d, amt, chq if mode == "cheque" else "", acct, by)
        db.execute("INSERT INTO stmt_pay(stmt_id, mode, day, cheque_no, account, amount, paid_by, by_whom, at, paper_payment_id) VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (sid, mode, d.isoformat(), chq if mode == "cheque" else "", acct, amt, by, _who(), _now(), ppid))
        _audit(db, "s1218_paid", {"stmt": sid, "mode": mode, "day": d.isoformat(), "amount": amt})
        db.commit()
        return s
    except Exception:
        db.rollback()
        raise


def void_pay(db, sid, owner):
    if not owner:
        raise Refused("Only Dr Manoj removes a payment.")
    p = db.execute("SELECT * FROM stmt_pay WHERE stmt_id=? AND voided_at=''", (sid,)).fetchone()
    if p is None:
        raise Refused("No payment is recorded here.")
    db.execute("UPDATE stmt_pay SET voided_at=?, voided_by=? WHERE id=?", (_now(), _who(), p["id"]))
    pp = _pp(db, _pp_id(p))                                           # S1219: the paper's own payment goes with it (voided, kept)
    sd = sys.modules.get("sorting_desk")
    if pp is not None and sd is not None:
        s = db.execute("SELECT * FROM stmt_paper WHERE id=?", (sid,)).fetchone()
        b = _paper(db, s["bill_id"], s["bill_created_at"]) if s is not None else None
        if b is not None:
            sd._s560_void_own(db, pp, b, "removed on the statement page")
            sd._s560_void_allocs(db, pp["id"])
    _audit(db, "s1218_pay_removed", {"stmt": sid, "pay": p["id"]})
    db.commit()


# ---------------------------------------------------------------------------------------------- what the pages show
def where_words(db, x):
    """'Medical PC . replaced' and the line under it, for a live tap."""
    if x["target"] == "asset":
        a = db.execute("SELECT * FROM assets WHERE id=?", (x["target_id"],)).fetchone()
        name = _short_of(db, a) if a is not None else "a machine"
        href = url_for("asset_view", aid=x["target_id"]) if (a is not None and "asset_view" in AR.app.view_functions) else ""
        l = db.execute("SELECT * FROM stmt_line WHERE id=?", (x["line_id"],)).fetchone()
        kind = (l["part_kind"] or part_kind(l["item"])).lower() if l is not None else "part"
        under = ("old %s out %s" % (kind, dmy(x["day"]))) if x["mode"] == "replaced" else "nothing put out"
        place = place_of(db, x)
    else:
        bt = _bt()
        p = bt.place(db, x["target_id"]) if bt is not None else None
        name = ("%s UPS" % p["name"]) if p is not None else "a UPS"
        href = url_for("s571_place", pid=x["target_id"]) if (p is not None and "s571_place" in AR.app.view_functions) else ""
        under = ("the old set out %s" % dmy(x["day"])) if x["mode"] == "replaced" else "the first battery recorded here"
        place = place_of(db, x)
    return {"name": name, "href": href, "mode": "replaced" if x["mode"] == "replaced" else "added (new)", "under": under, "id": x["id"],
            "place": place}


def stmt_view(db, s, b):
    jn = joins(db, s)
    rows, n_bill, n_done, n_join, bill_total = [], 0, 0, 0, 0.0
    vchs = set()
    for l in db.execute("SELECT * FROM stmt_line WHERE stmt_id=? ORDER BY day, n", (s["id"],)).fetchall():
        r = {"id": l["id"], "kind": l["kind"], "day": dmy(eff_day(l, jn) or l["day"]), "vch": l["vch"], "item": l["item"],
             "amount": inr(l["amount"]), "qty": l["qty"]}
        if l["kind"] == "receipt":
            rp = receipt_paper(db, s, l)
            r["paper"] = {"stamp": rp["stamp_no"] if rp is not None else "", "href": _href(rp["id"]) if rp is not None else ""}
        else:
            n_bill += 1
            bill_total += float(l["amount"] or 0)
            vchs.add(l["vch"])
            kind = l["part_kind"] or part_kind(l["item"])
            r["kind_word"] = kind
            r["battery"] = kind == "UPS battery"
            j = jn.get(l["vch"])
            r["join"] = None if j is None else {"stamp": j[0]["stamp_no"] or ("#%d" % j[0]["id"]), "href": _href(j[0]["id"]), "state": j[1],
                                                "date": dmy(j[0]["bill_date"]) if j[0]["bill_date"] else ""}
            x = live_allot(db, l["id"])
            r["where"] = where_words(db, x) if x is not None else None
            if x is not None:
                n_done += 1
            mths = _months(l)
            r["months"] = mths
            r["months_set"] = l["warranty_months"] is not None or default_months(kind) is not None
        rows.append(r)
    n_join = sum(1 for v in vchs if jn.get(v, (None, ""))[1] == "joined")
    pv = pay_view(db, s, b)                                           # S1219: the paper's payment (paper_payment), the statement follows it
    return {"s": s, "stamp": b["stamp_no"] or ("#%d" % b["id"]), "paper_href": _href(b["id"]), "rows": rows, "n_bill": n_bill,
            "n_items": n_bill, "n_inv": len(vchs), "n_done": n_done, "n_left": n_bill - n_done, "n_join": n_join, "total": inr(bill_total),
            "pay": pv, "closing": closing_word(db, b, pv), "places": place_totals(db, s), "filed": filed_word(b),
            "ledger_href": _ledger_href(s), "months_choices": WARRANTY_CHOICES}


def to_allot(db):
    n = 0
    for s, _b in statements(db):
        n += db.execute("SELECT COUNT(*) FROM stmt_line l WHERE l.stmt_id=? AND l.kind='bill' AND NOT EXISTS "
                        "(SELECT 1 FROM stmt_allot x WHERE x.line_id=l.id AND x.undone_at='')", (s["id"],)).fetchone()[0]
    return n


def _href(bid):
    try:
        return url_for("bill_view", bid=bid)
    except Exception:                                                # noqa: BLE001
        return ""


# ---------------------------------------------------------------------------------------------- the pages
STYLE = """<style>
.s1218 a{color:#1F3A68}
.s1218 .box{background:#FFFFFF;border:1px solid #D9DCE1;border-radius:10px;padding:14px 16px;margin:0 0 14px}
.s1218 th{text-align:left;font-weight:600;color:#4A4A45;padding:7px 8px;border-bottom:1px solid #D9DCE1;font-size:13px;white-space:nowrap}
.s1218 td{padding:7px 8px;border-bottom:1px solid #ECEEF1;vertical-align:middle}
.s1218 td.n{text-align:right;white-space:nowrap}
.s1218 .m{color:#5A5A55;font-size:13px}
.s1218 .chip{display:inline-block;border:1px solid #1F3A68;border-radius:14px;padding:3px 10px;font-size:13px;background:#FFFFFF;color:#1E1E1C;cursor:pointer}
.s1218 .chip.off{border-style:dashed;border-color:#9AA0A8;color:#5A5A55}
.s1218 .go{display:inline-block;background:#1F3A68;color:#FFFFFF;border:0;border-radius:8px;padding:8px 16px;font-weight:600;text-decoration:none;cursor:pointer}
.s1218 .tap{min-height:48px;width:100%;background:#FFFFFF;border:1px solid #C9CDD3;border-radius:8px;font-size:15px;color:#1E1E1C;cursor:pointer;padding:6px 8px}
.s1218 .tap.on{background:#1F3A68;border:2px solid #1F3A68;color:#FFFFFF;font-weight:700}
.s1218 .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:8px}
.s1218 .msg{background:#FFF4E5;border:1px solid #E8C48A;border-radius:8px;padding:8px 12px;margin:0 0 12px;color:#6B4A12}
.s1218 .ok{background:#E6F2EE;border:1px solid #B9DCCF;border-radius:8px;padding:8px 12px;margin:0 0 12px;color:#1E5A45}
</style>"""

STMT_TPL = STYLE + """<div class=s1218>
<p class=m style="margin:0 0 4px"><a href="{{url_for('s1218_statements')}}">‹ Supplier statements</a> · <a href="{{v.paper_href}}">the paper {{v.stamp}}</a>{% if v.ledger_href %} · <a href="{{v.ledger_href}}">{{v.s['vendor']}} — every paper and payment ›</a>{% endif %}</p>
<h2 style="margin:0 0 4px">{{v.s['vendor']}} — statement</h2>
<p class=m style="margin:0 0 14px">Paper {{v.stamp}} · {{v.s['period']}}</p>
{% if msg %}<div class="{{'ok' if ok else 'msg'}}">{{msg}}</div>{% endif %}
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:0 0 14px">
<div class=box style="margin:0"><div class=m>Bills on this page</div><div style="font-size:22px;font-weight:700">Rs {{v.total}}</div><div class=m>{{v.n_inv}} bills · {{v.n_items}} items</div></div>
<div class=box style="margin:0"><div class=m>Where it went</div><div style="font-size:22px;font-weight:700">{{v.n_done}} of {{v.n_items}}</div><div class=m style="{{'color:#8a4b00' if v.n_left else ''}}">{{ (v.n_left ~ ' items to allot') if v.n_left else 'every item allotted' }}</div></div>
<div class=box style="margin:0"><div class=m>Their bills joined</div><div style="font-size:22px;font-weight:700">{{v.n_join}} of {{v.n_inv}}</div><div class=m>optional · join by themselves</div></div>
{% if v.pay %}<div class=box style="margin:0;background:#E6F2EE;border-color:#B9DCCF"><div class=m style="color:#1E5A45">Payment</div><div style="font-size:22px;font-weight:700;color:#1E5A45">Paid {{v.pay.day}}</div><div class=m style="color:#1E5A45">{{v.pay.mode}}{% if v.pay.cheque_no %} {{v.pay.cheque_no}}{% endif %}{% if v.pay.account %} · {{v.pay.account}}{% endif %} · Rs {{v.pay.amount}} · {{v.pay.paid_by}} · <a href="{{url_for('s1218_pay', sid=v.s['id'])}}">see</a>{% if v.filed %}<div>{{v.filed}}</div>{% endif %}</div></div>
{% else %}<div class=box style="margin:0;background:#FFF4E5;border-color:#E8C48A"><div class=m style="color:#6B4A12">Payment</div><div style="font-size:22px;font-weight:700;color:#6B4A12">Not recorded</div><div class=m style="color:#6B4A12">{% if v.s['pen_note'] %}a pen note is on the paper · {% endif %}<a href="{{url_for('s1218_pay', sid=v.s['id'])}}">record it</a></div></div>{% endif %}
</div>
<div class=box><div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;font-size:14px">
<tr><th>Date</th><th>Bill no.</th><th>Item</th><th style="text-align:right">Amount (with GST)</th><th>Their bill</th><th>Where it went</th><th>Warranty</th></tr>
{% if v.s['opening'] %}<tr class=m><td colspan=7>{{v.s['opening']}}</td></tr>{% endif %}
{% for r in v.rows %}{% if r.kind == 'receipt' %}<tr style="background:#F7F8FA"><td>{{r.day}}</td><td>Receipt</td><td>{{r.item}}</td><td class=n>Cr {{r.amount}}</td><td colspan=3 class=m style="color:#1E5A45">{% if r.paper.stamp %}= <a href="{{r.paper.href}}">{{r.paper.stamp}}</a> (paid) — matched{% else %}no paper of this amount yet{% endif %}</td></tr>
{% else %}<tr data-line="{{r.id}}"><td>{{r.day}}</td><td>{{r.vch}}</td><td>{{r.item}}{% if r.qty and r.qty > 1 %} × {{r.qty|int}}{% endif %}{% if r.battery %}<div class=m>goes on the Batteries page too</div>{% endif %}</td><td class=n>{{r.amount}}</td>
<td>{% if r.join and r.join.state == 'joined' %}<a href="{{r.join.href}}">{{r.join.stamp}}</a><div class=m>its date {{r.join.date}} wins</div>{% elif r.join %}<a href="{{r.join.href}}" style="color:#8a4b00">{{r.join.stamp}}</a><div class=m style="color:#8a4b00">amount differs — not joined</div>{% else %}<span class=m>—</span>{% endif %}</td>
<td>{% if r.where %}{% if r.where.href %}<a href="{{r.where.href}}" style="color:#1E5A45;font-weight:600">{{r.where.name}}</a>{% else %}<b style="color:#1E5A45">{{r.where.name}}</b>{% endif %} · {{r.where.mode}}{% if is_owner and r.where.place %} · <span class=m>{{r.where.place}}</span>{% endif %}<div class=m>{{r.where.under}}{% if is_owner %} · <form method=post action="{{url_for('s1218_undo', aid_=r.where.id)}}" style="display:inline"><button style="background:none;border:0;padding:0;color:#1F3A68;text-decoration:underline;cursor:pointer;font-size:13px">undo</button></form>{% endif %}</div>
{% else %}<a class=go href="{{url_for('s1218_allot', lid=r.id)}}">Allot</a>{% endif %}</td>
<td><form method=post action="{{url_for('s1218_warranty', lid=r.id)}}" style="margin:0"><select name=months onchange="this.form.submit()" class="chip{{'' if r.months_set else ' off'}}" aria-label="warranty months">
{% for c in v.months_choices %}<option value="{{c}}"{% if (r.months or 0) == c %} selected{% endif %}>{{ (c ~ ' m') if c else ('none' if r.months_set else 'months?') }}</option>{% endfor %}</select><noscript><button>set</button></noscript></form></td></tr>{% endif %}{% endfor %}
{% if v.closing %}<tr style="font-weight:700;color:#1E5A45"><td colspan=3>{{v.closing}}</td><td class=n>Rs {{v.total}}</td><td colspan=3 class=m style="font-weight:400">{{v.n_inv}} bills = Rs {{v.total}}</td></tr>
{% else %}<tr style="font-weight:700"><td colspan=3>Closing balance — due to {{v.s['vendor']}}</td><td class=n>Dr {{v.total}}</td><td colspan=3 class=m style="font-weight:400">{{v.n_inv}} bills = Rs {{v.total}}</td></tr>{% endif %}
</table></div>
<p class=m style="margin:10px 0 0">Dates and bill numbers come from the statement — never typed; a bill of theirs, when scanned, joins its line by bill no. and its date wins. The warranty goes on the Renewals list (a UPS battery: BL Computers' 1 year).</p></div>
{% if is_owner and v.places %}<div class=box id=s1219places><div style="font-weight:700;margin:0 0 6px">Where the money went — your view only</div>
<div style="display:flex;flex-wrap:wrap;gap:8px 18px">{% for p in v.places %}<div><span class=m>{{p.word}}</span> <b>Rs {{p.amount}}</b></div>{% endfor %}</div>
<p class=m style="margin:8px 0 0">Replaced = repair &amp; maintenance of that machine's place · Added = new equipment of that place. The accountants see only the paper and its payment.</p></div>{% endif %}
</div>"""

ALLOT_TPL = STYLE + """<div class=s1218 style="max-width:620px">
<p class=m style="margin:0 0 4px"><a href="{{url_for('s1218_stmt', sid=s['id'])}}">‹ Statement</a></p>
<h2 style="margin:0 0 10px">Where did it go?</h2>
{% if msg %}<div class=msg>{{msg}}</div>{% endif %}
<div class=box style="background:#F4F5F7"><b>{{l['item']}}{% if l['qty'] and l['qty'] > 1 %} × {{l['qty']|int}}{% endif %}</b><div class=m>{{l['vch']}} · {{day}} · Rs {{amount}} · kind: <b>{{kind}}</b></div></div>
{% if battery %}
<form method=post>
<div style="font-weight:600;margin:0 0 8px">Tap the UPS it went into — the old set goes out by itself</div>
<div class=grid>{% for p in ups %}<button class=tap name=target value="battery:{{p['id']}}">{{p['name']}}<div class=m>{{'online UPS' if p['grp'] == 'online_ups' else 'small UPS'}}</div></button>{% endfor %}</div>
<div style="margin:10px 0 0;display:flex;gap:8px;flex-wrap:wrap"><input name=new_name placeholder="a new UPS — its name" style="flex:1 1 220px;height:44px"><button class=go name=target value=new_ups>+ a new UPS</button></div>
</form>
{% else %}
<form method=post>
<div style="font-weight:600;margin:0 0 8px">1 · Tap the machine</div>
{% for title, ms in groups %}<div class=m style="text-transform:uppercase;letter-spacing:.04em;margin:8px 0 6px">{{title}}</div>
<div class=grid>{% for m in ms %}<label style="margin:0"><input type=radio name=target value="asset:{{m.aid}}" style="position:absolute;opacity:0" required><span class=tap style="display:flex;align-items:center;justify-content:center;text-align:center">{{m.short}}</span></label>{% endfor %}</div>{% endfor %}
<div style="margin:10px 0 0;display:flex;gap:8px;flex-wrap:wrap"><label style="margin:0"><input type=radio name=target value=new_machine> + another machine</label><input name=new_name placeholder="its name" style="flex:1 1 180px;height:40px"><select name=new_grp style="height:40px">{% for k, w in group_word %}<option value="{{k}}">{{w}}</option>{% endfor %}</select></div>
<div id=s1219place style="margin:8px 0 0;display:flex;gap:6px 14px;flex-wrap:wrap" class=m>Where is it?{% for k, w, _e in places %} <label style="margin:0"><input type=radio name=new_place value="{{k}}"> {{w}}</label>{% endfor %}</div>
<div style="font-weight:600;margin:16px 0 8px">2 · Replaced or new?</div>
<button class=go name=mode value=replaced style="display:block;width:100%;text-align:left;padding:12px 16px;margin:0 0 8px"><div style="font-size:17px">Replaced</div><div style="font-size:13px;font-weight:400;opacity:.9">That machine's old {{kind|lower}} goes out on {{day}}, by itself</div></button>
<button name=mode value=added style="display:block;width:100%;text-align:left;padding:12px 16px;background:#FFFFFF;color:#1F3A68;border:1px solid #1F3A68;border-radius:10px;cursor:pointer"><div style="font-size:17px;font-weight:700">Added (new)</div><div style="font-size:13px">Nothing goes out</div></button>
</form>
<style>.s1218 input[type=radio]:checked+.tap{background:#1F3A68;border:2px solid #1F3A68;color:#FFFFFF;font-weight:700}</style>
{% endif %}
<p class=m style="margin:12px 0 0">That is all. The date is the bill's; the kind is read from the item. A wrong tap is undone from the statement (Dr Manoj).</p>
</div>"""

LIST_TPL = STYLE + """<div class=s1218>
<h2 style="margin:0 0 10px">Supplier statements</h2>
<div class=box><table style="width:100%;border-collapse:collapse;font-size:14px">
<tr><th>Supplier</th><th>Paper</th><th>Period</th><th style="text-align:right">Bills</th><th>To allot</th><th>Payment</th></tr>
{% for r in rows %}<tr><td><a href="{{url_for('s1218_stmt', sid=r.id)}}">{{r.vendor}}</a><div class=m><a href="{{url_for('s1219_ledger', sid=r.id)}}">every paper and payment ›</a></div></td><td>{{r.stamp}}</td><td class=m>{{r.period}}</td><td class=n>Rs {{r.total}}</td><td style="{{'color:#8a4b00' if r.left else ''}}">{{r.left or '—'}}</td><td>{{r.paid}}</td></tr>{% endfor %}
{% if not rows %}<tr><td colspan=6 class=m>No supplier statement yet.</td></tr>{% endif %}
</table></div></div>"""

COMP_TPL = STYLE + """<div class=s1218>
<h2 style="margin:0 0 10px">Computers — PCs, laptops, printers</h2>
{% for w in waiting %}<div class=msg><a href="{{url_for('s1218_stmt', sid=w.id)}}" style="color:#6B4A12;font-weight:600">{{w.vendor}} statement {{w.stamp}} — {{w.left}} to allot ›</a></div>{% endfor %}
{% for title, ms in groups %}<div class=box><div style="font-weight:700;margin:0 0 8px">{{title}}</div>
<table style="width:100%;border-collapse:collapse;font-size:14px"><tr><th>Machine</th><th>Parts in use</th><th></th></tr>
{% for m in ms %}<tr><td><b>{{m.short}}</b><div class=m>{{m.name}}</div></td><td>{% for p in m.parts %}{{p}}{% if not loop.last %} · {% endif %}{% else %}<span class=m>none recorded</span>{% endfor %}</td><td><a href="{{m.href}}">Open</a></td></tr>{% endfor %}
</table></div>{% endfor %}
{% for w in ledgers %}<p class=m style="margin:0 0 6px"><a href="{{w.href}}">{{w.vendor}} — every paper and payment ›</a></p>{% endfor %}
<p class=m>Each machine's page shows what came in, what went out, when, and from which bill. The details of each PC (model, Windows) come next.</p>
</div>"""

PAY_TPL = STYLE + """<div class=s1218 style="max-width:760px">
<p class=m style="margin:0 0 4px"><a href="{{url_for('s1218_stmt', sid=s['id'])}}">‹ Statement</a></p>
<h2 style="margin:0 0 4px">Payment — {{s['vendor']}}, Rs {{total}}</h2>
{% if msg %}<div class="{{'ok' if ok else 'msg'}}">{{msg}}</div>{% endif %}
{% if pay %}<div class=box style="background:#E6F2EE;border-color:#B9DCCF;color:#1E5A45"><b>Paid {{pay.day}}</b> · {{pay.mode}}{% if pay.cheque_no %} {{pay.cheque_no}}{% endif %}{% if pay.account %} · {{pay.account}}{% endif %} · Rs {{pay.amount}} · paid by {{pay.paid_by}}<div class=m style="color:#1E5A45">Recorded once — a second payment is refused.</div>
{% if is_owner %}<form method=post action="{{url_for('s1218_pay', sid=s['id'])}}" style="margin:8px 0 0"><button name=do value=void class=chip>remove this payment (a mistake)</button></form>{% endif %}</div>
{% else %}{% if s['pen_note'] %}<p class=m style="margin:0 0 12px">{{s['pen_note']}} — filled in below; check and correct.</p>{% endif %}
<form method=post class=box>
<div style="display:flex;gap:16px;margin:0 0 12px"><label style="margin:0"><input type=radio name=mode value=cash{% if hint.mode == 'cash' %} checked{% endif %}> Cash</label><label style="margin:0"><input type=radio name=mode value=cheque{% if hint.mode != 'cash' %} checked{% endif %}> Cheque</label></div>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px">
<label>Date<input name=day value="{{hint.day}}" placeholder="dd-mm-yyyy"></label>
<label>Cheque no.<input name=cheque_no value="{{hint.cheque_no}}"></label>
<label>Account<input name=account list=s1218acct value="" placeholder="which account"></label>
<label>Amount<input name=amount value="{{hint.amount}}"></label>
<label>Paid by<select name=paid_by><option{% if hint.paid_by == 'Dr MK' %} selected{% endif %}>Dr MK</option><option{% if hint.paid_by == 'Clinic' %} selected{% endif %}>Clinic</option></select></label>
</div><datalist id=s1218acct>{% for a in accounts %}<option value="{{a}}">{% endfor %}</datalist>
<button class=go style="margin:14px 0 0;width:100%;height:48px;font-size:16px">Record payment</button></form>{% endif %}
</div>"""


def _gate():
    db = AR.get_db()
    if not may_use(db):
        abort(403)
    return db


def _msg():
    return (request.args.get("msg") or "")[:200], request.args.get("ok") == "1"


def page_statement(sid):
    db = _gate()
    try:
        heal_dates(db)
    except sqlite3.Error as ex:
        print("S1218 heal_dates: %s" % ex, file=sys.stderr)
    s = db.execute("SELECT * FROM stmt_paper WHERE id=?", (sid,)).fetchone()
    b = _paper(db, s["bill_id"], s["bill_created_at"]) if s is not None else None
    if b is None:
        abort(404)
    msg, ok = _msg()
    return AR.page(STMT_TPL, v=stmt_view(db, s, b), msg=msg, ok=ok, flow=AR._flow("%s statement" % s["vendor"], url_for("s1218_statements")))


def page_allot(lid):
    db = _gate()
    owner = _owner()
    if request.method == "POST":
        try:
            s, _l = do_allot(db, lid, request.form, owner)
            return redirect(url_for("s1218_stmt", sid=s["id"]))
        except Refused as ex:
            return redirect(url_for("s1218_allot", lid=lid, msg=str(ex)))
    try:
        l, s = _line(db, lid)
    except Refused:
        abort(404)
    if l["kind"] != "bill" or live_allot(db, l["id"]) is not None:
        return redirect(url_for("s1218_stmt", sid=s["id"]))
    kind = l["part_kind"] or part_kind(l["item"])
    groups = []
    for k, w in GROUP_WORD:
        ms = [{"aid": a["id"], "short": m["short"]} for m, a in machines(db) if m["grp"] == k]
        if ms:
            groups.append((w, ms))
    msg, _ok = _msg()
    return AR.page(ALLOT_TPL, l=l, s=s, kind=kind, battery=(kind == "UPS battery"), ups=ups_places(db, owner), groups=groups,
                   group_word=GROUP_WORD, places=PLACES, day=dmy(eff_day(l, joins(db, s))), amount=inr(l["amount"]), msg=msg,
                   flow=AR._flow("Where did it go?", url_for("s1218_stmt", sid=s["id"])))


def post_warranty(lid):
    db = _gate()
    try:
        s = set_warranty(db, lid, request.form.get("months"))
        return redirect(url_for("s1218_stmt", sid=s["id"]))
    except Refused as ex:
        l = db.execute("SELECT stmt_id FROM stmt_line WHERE id=?", (lid,)).fetchone()
        if l is None:
            abort(404)
        return redirect(url_for("s1218_stmt", sid=l[0], msg=str(ex)))


def post_undo(aid_):
    db = _gate()
    x = db.execute("SELECT l.stmt_id FROM stmt_allot a JOIN stmt_line l ON l.id=a.line_id WHERE a.id=?", (aid_,)).fetchone()
    if x is None:
        abort(404)
    try:
        undo_allot(db, aid_, _owner())
        return redirect(url_for("s1218_stmt", sid=x[0], msg="Undone — the old part is back in use.", ok="1"))
    except Refused as ex:
        return redirect(url_for("s1218_stmt", sid=x[0], msg=str(ex)))


def page_pay(sid):
    db = _gate()
    s = db.execute("SELECT * FROM stmt_paper WHERE id=?", (sid,)).fetchone()
    b = _paper(db, s["bill_id"], s["bill_created_at"]) if s is not None else None
    if b is None:
        abort(404)
    if request.method == "POST":
        try:
            if request.form.get("do") == "void":
                void_pay(db, sid, _owner())
                return redirect(url_for("s1218_pay", sid=sid, msg="Payment removed.", ok="1"))
            record_pay(db, sid, request.form)
            return redirect(url_for("s1218_stmt", sid=sid, msg="Payment recorded.", ok="1"))
        except Refused as ex:
            return redirect(url_for("s1218_pay", sid=sid, msg=str(ex)))
    v = stmt_view(db, s, b)
    try:
        h = json.loads(s["pay_hint"] or "{}")
    except ValueError:
        h = {}
    hint = {"mode": h.get("mode", "cheque"), "day": dmy(h.get("day")) if h.get("day") else "", "cheque_no": h.get("cheque_no", ""),
            "amount": inr(h.get("amount")) if h.get("amount") else v["total"], "paid_by": h.get("paid_by", "Clinic")}
    accounts = [r[0] for r in db.execute("SELECT DISTINCT account FROM stmt_pay WHERE account<>'' ORDER BY account").fetchall()]
    msg, ok = _msg()
    return AR.page(PAY_TPL, s=s, total=v["total"], pay=v["pay"], hint=hint, accounts=accounts, msg=msg, ok=ok,
                   flow=AR._flow("Payment", url_for("s1218_stmt", sid=sid)))


def page_list():
    db = _gate()
    rows = []
    for s, b in statements(db):
        v = stmt_view(db, s, b)
        rows.append({"id": s["id"], "vendor": s["vendor"], "stamp": v["stamp"], "period": s["period"], "total": v["total"], "left": v["n_left"],
                     "paid": ("paid %s" % v["pay"]["day"]) if v["pay"] else "not recorded"})
    return AR.page(LIST_TPL, rows=rows, flow=AR._flow("Supplier statements", url_for("dashboard")))


def page_computers():
    db = _gate()
    groups = []
    for k, w in GROUP_WORD:
        ms = []
        for m, a in machines(db):
            if m["grp"] != k:
                continue
            parts = ["%s (%s)" % (p["name"], dmy(p["fitted_on"])) if p["fitted_on"] else p["name"] for p in live_parts(db, a)]
            href = url_for("asset_view", aid=a["id"]) if "asset_view" in AR.app.view_functions else ""
            ms.append({"short": m["short"], "name": a["name"], "parts": parts, "href": href})
        if ms:
            groups.append((w, ms))
    waiting = []
    for s, b in statements(db):
        v = stmt_view(db, s, b)
        if v["n_left"]:
            waiting.append({"id": s["id"], "vendor": s["vendor"], "stamp": v["stamp"], "left": v["n_left"]})
    ledgers = [{"vendor": s["vendor"], "href": url_for("s1219_ledger", sid=s["id"])} for s, _b in statements(db)]
    return AR.page(COMP_TPL, groups=groups, waiting=waiting, ledgers=ledgers, flow=AR._flow("Computers", url_for("dashboard")))


# ---------------------------------------------------------------------------------------------- S1219 (S675): the paper's payment, the places, the ledger
def _get(r, k):
    try:
        return r[k]
    except (IndexError, KeyError, TypeError):
        return None


def _sd():
    return sys.modules.get("sorting_desk")


def auto_will(db, a):
    """F-2110: True when batteries.auto_places makes (or made) this machine's battery place from its name (UPS / inverter, a machine
    added after batteries.since) -- then no second place is made here."""
    bt = _bt()
    if bt is None or a is None:
        return False
    try:
        if db.execute("SELECT 1 FROM battery_place WHERE asset_id=? AND asset_created_at=?", (a["id"], a["created_at"])).fetchone():
            return True
        if bt.machine_kind(a["name"], a["category"]) is None:
            return False
        since = bt._setting(db, bt.SINCE, "")
        return bool(since) and (a["created_at"] or "") > since
    except (sqlite3.Error, AttributeError):
        return False


def ensure_entity(db, ent):
    """The register's entity row for a place (Sanjeevni is new: his 20:52 word -- a separate entity). No commit."""
    if db.execute("SELECT 1 FROM entities WHERE name=?", (ent,)).fetchone():
        return False
    srt = db.execute("SELECT COALESCE(MAX(sort),0)+1 FROM entities").fetchone()[0]
    db.execute("INSERT INTO entities(name, visibility, sort) VALUES(?,?,?)", (ent, "general", srt))
    _audit(db, "s1219_entity_added", {"name": ent})
    return True


def _ent_word(db, eid):
    r = db.execute("SELECT name FROM entities WHERE id=?", (eid,)).fetchone() if eid else None
    return ENT_WORD.get(r[0], r[0]) if r is not None else "place to confirm"


def place_of(db, x):
    """D1363: a line's place is its machine's place (the register's entity); a UPS battery's, its UPS's."""
    try:
        if x["target"] == "asset":
            a = db.execute("SELECT entity_id FROM assets WHERE id=?", (x["target_id"],)).fetchone()
            return _ent_word(db, a[0]) if a is not None else "place to confirm"
        p = db.execute("SELECT * FROM battery_place WHERE id=?", (x["target_id"],)).fetchone()
        if p is None:
            return "place to confirm"
        if _get(p, "asset_id"):
            a = db.execute("SELECT entity_id FROM assets WHERE id=?", (p["asset_id"],)).fetchone()
            if a is not None:
                return _ent_word(db, a[0])
        return {"clinic": "Clinic", "nk": "NK Pathology", "mk": "Home"}.get(p["payer"] or "", "place to confirm")
    except sqlite3.Error:
        return "place to confirm"


SHORT_PLACE = {"Clinic": "Clinic", "NK Pathology": "NK", "Sanjeevni": "Sanjeevni", "Home": "Home"}


def place_totals(db, s):
    """His view only (D1363): per place, Replaced = R&M, Added = new equipment -- the line amounts of the live taps."""
    tot = {}
    for l in db.execute("SELECT * FROM stmt_line WHERE stmt_id=? AND kind='bill' ORDER BY n", (s["id"],)).fetchall():
        x = live_allot(db, l["id"])
        if x is None:
            continue
        pw = place_of(db, x)
        key = (pw, "R&M" if x["mode"] == "replaced" else "new")
        tot[key] = tot.get(key, 0.0) + float(l["amount"] or 0)
    order = [w for _k, w, _e in PLACES]
    keys = sorted(tot, key=lambda k: (order.index(k[0]) if k[0] in order else 99, k[0], 0 if k[1] == "R&M" else 1))
    return [{"word": "%s %s" % (SHORT_PLACE.get(k[0], k[0]), k[1]), "amount": inr(tot[k]), "rs": tot[k]} for k in keys]


def _pp_id(p):
    return _get(p, "paper_payment_id")


def _pp(db, ppid):
    if not ppid:
        return None
    try:
        return db.execute("SELECT * FROM paper_payment WHERE id=? AND voided_at=''", (ppid,)).fetchone()
    except sqlite3.Error:
        return None


def paper_pay(db, b, mode, d, amt, chq, acct, by):
    """F-2109 (D1363): the statement's payment becomes the PAPER's single payment (S560 paper_payment), written by the desk's own
    code. Paid by Dr MK -> the desk's Save: My expense -- Dr MK, a bill, its 'Paid?' (filed once). Paid by the Clinic -> a bill, and
    the desk's record_payment; the filing stays the desk's. A paper already paid on the desk is pointed at, never paid twice.
    No commit (the caller holds the write lock). Returns the paper_payment id."""
    sd = _sd()
    if sd is None or b is None:
        raise Refused("The sorting desk is not running just now -- nothing saved.")
    live = sd._s560_live_allocs(db, b)
    if live:
        return live[0]["id"]
    ref = " · ".join(x for x in (chq, acct) if x)[:60]
    if by == "Dr MK":
        p = {"dest": "pe", "who": "mk", "kind": "bill",
             "pay": {"paid_on": d.strftime("%d-%m-%Y"), "amount": "%.2f" % amt, "mode": mode, "ref": ref}}
        try:
            sd.save(db, b["id"], p, _today())
        except sd.DeskError as ex:
            raise Refused("The desk did not take it: %s" % ex)
    else:
        sd._doc_kind(db, b, "bill", "")
        sd.record_payment(db, None, [(sd._row(db, b["id"]), amt)], (d.isoformat(), amt, mode, ref), "statement payment (S1219)")
    live = sd._s560_live_allocs(db, sd._row(db, b["id"]))
    if not live:
        raise Refused("The paper's payment was not recorded -- nothing saved.")
    return live[-1]["id"]


def pay_view(db, s, b):
    """The payment shown on the statement: the paper's own (paper_payment); a payment removed on the desk shows as not recorded."""
    p = db.execute("SELECT * FROM stmt_pay WHERE stmt_id=? AND voided_at=''", (s["id"],)).fetchone()
    if p is None:
        return None
    pp = _pp(db, _pp_id(p))
    if _pp_id(p) and pp is None:
        return None
    day, amt, mode = (pp["paid_on"], pp["amount"], pp["mode"]) if pp is not None else (p["day"], p["amount"], p["mode"])
    return {"day": dmy(day), "mode": mode, "cheque_no": p["cheque_no"], "account": p["account"], "amount": inr(amt),
            "paid_by": p["paid_by"], "paper": pp is not None}


def closing_word(db, b, pv):
    sd = _sd()
    if sd is None or pv is None or not pv.get("paper"):
        return ""
    try:
        st = sd.paid_state(db, b)
    except Exception:                                                # noqa: BLE001
        return ""
    return ("Paid %s — nothing due" % pv["day"]) if st.get("state") == "paid" else ""


def filed_word(b):
    lane = _get(b, "lane") or ""
    if lane == "owner_expense":
        return "Filed once: My expense — %s" % ("Dr Bhawna" if (_get(b, "pe_who") or "") == "bhawna" else "Dr MK")
    if lane == "clinic" and (_get(b, "doc_kind") or "bill") == "bill":
        return "A bill on the clinic's papers"
    return ""


def _ledger_href(s):
    try:
        return url_for("s1219_ledger", sid=s["id"])
    except Exception:                                                # noqa: BLE001
        return ""


KIND_WORD = {"bill": "Bill", "": "Bill", "challan": "Challan", "statement": "Statement", "receipt": "Receipt", "estimate": "Estimate",
             "credit_note": "Credit note"}


def ledger_view(db, s):
    """Every paper of the supplier (bills, challans, statements, receipts), each one's payments from the desk, and the balance:
    a bill (or a final challan) counts once -- not when it is one of a statement's own bills joined to its line."""
    sd = _sd()
    joined = set()
    for s2, _b2 in statements(db):
        if (s2["vendor_like"] or "") == (s["vendor_like"] or ""):
            for jb, st in joins(db, s2).values():
                if st == "joined":
                    joined.add(jb["id"])
    try:
        papers = db.execute("SELECT * FROM bills WHERE upper(COALESCE(vendor,'')) LIKE ? AND COALESCE(status,'')<>'rejected' "
                            "AND page_of IS NULL ORDER BY COALESCE(bill_date, substr(created_at,1,10)), id", (s["vendor_like"] or "%",)).fetchall()
    except sqlite3.Error:
        papers = []
    rows, billed, paid_all, due_all = [], 0.0, 0.0, 0.0
    for b in papers:
        dk = _get(b, "doc_kind") or ""
        cs = _get(b, "challan_state") or ""
        st = {}
        if sd is not None:
            try:
                st = sd.paid_state(db, b)
            except Exception:                                        # noqa: BLE001
                st = {}
        counted = (dk in ("", "bill") or (dk == "challan" and cs == "final")) and b["id"] not in joined and b["total_amount"] is not None
        is_stmt = stmt_of_paper(db, b["id"]) is not None
        word = "Statement (stands for its bills)" if is_stmt else KIND_WORD.get(dk, dk.title())
        if dk == "challan" and cs:
            word += " — " + {"awaiting": "bill awaited", "final": "final", "joined": "joined to its bill", "closed": "closed"}.get(cs, cs)
        due = 0.0
        if counted:
            tot = float(b["total_amount"] or 0)
            pd = float(st.get("paid") or 0) + float(st.get("credit") or 0)
            due = max(0.0, tot - pd)
            billed += tot
            paid_all += min(tot, float(st.get("paid") or 0))
            due_all += due
        rows.append({"day": dmy(_get(b, "bill_date")) or "—", "stamp": b["stamp_no"] or ("#%d" % b["id"]), "href": _href(b["id"]),
                     "word": word, "bill_no": _get(b, "bill_no") or "", "amount": inr(b["total_amount"]) if b["total_amount"] is not None else "—",
                     "counted": counted, "due": inr(due) if counted else "", "joined": b["id"] in joined,
                     "pays": [x["text"] for x in (st.get("lines") or [])], "of": st.get("of") or "",
                     "state": st.get("state") or ""})
    return {"s": s, "rows": rows, "billed": inr(billed), "paid": inr(paid_all), "due": inr(due_all), "due_rs": due_all, "n": len(rows)}


LEDGER_TPL = STYLE + """<div class=s1218 id=s1219ledger>
<p class=m style="margin:0 0 4px"><a href="{{url_for('s1218_statements')}}">‹ Supplier statements</a> · <a href="{{url_for('s1218_stmt', sid=v.s['id'])}}">the statement</a></p>
<h2 style="margin:0 0 10px">{{v.s['vendor']}} — every paper and payment</h2>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:0 0 14px">
<div class=box style="margin:0"><div class=m>Papers</div><div style="font-size:22px;font-weight:700">{{v.n}}</div></div>
<div class=box style="margin:0"><div class=m>Billed</div><div style="font-size:22px;font-weight:700">Rs {{v.billed}}</div></div>
<div class=box style="margin:0"><div class=m>Paid</div><div style="font-size:22px;font-weight:700">Rs {{v.paid}}</div></div>
{% if v.due_rs > 0.5 %}<div class=box style="margin:0;background:#FFF4E5;border-color:#E8C48A"><div class=m style="color:#6B4A12">Balance due</div><div style="font-size:22px;font-weight:700;color:#6B4A12">Rs {{v.due}}</div></div>
{% else %}<div class=box style="margin:0;background:#E6F2EE;border-color:#B9DCCF"><div class=m style="color:#1E5A45">Balance</div><div style="font-size:22px;font-weight:700;color:#1E5A45">Nothing due</div></div>{% endif %}
</div>
<div class=box><div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;font-size:14px">
<tr><th>Date</th><th>Paper</th><th>What it is</th><th>Bill no.</th><th style="text-align:right">Amount</th><th>Payment</th><th style="text-align:right">Due</th></tr>
{% for r in v.rows %}<tr><td>{{r.day}}</td><td><a href="{{r.href}}">{{r.stamp}}</a></td><td>{{r.word}}{% if r.joined %}<div class=m>one of the statement's own bills — counted in the statement</div>{% endif %}</td><td>{{r.bill_no}}</td><td class=n>{{r.amount}}</td>
<td>{% for t in r.pays %}<div style="color:#1E5A45">{{t}}</div>{% else %}{% if r.of %}<span class=m>{{r.of}}</span>{% elif r.counted %}<span style="color:#8a4b00">not paid yet</span>{% else %}<span class=m>—</span>{% endif %}{% endfor %}</td>
<td class=n>{{r.due if r.counted else ''}}</td></tr>{% endfor %}
{% if not v.rows %}<tr><td colspan=7 class=m>No paper of this supplier yet.</td></tr>{% endif %}
</table></div>
<p class=m style="margin:10px 0 0">Every payment here is the paper's own, recorded once on the sorting desk or the statement. A statement counts for the bills on it; a bill of theirs scanned later and joined to its line is shown but not counted again.</p></div>
</div>"""


def page_ledger(sid):
    db = _gate()
    s = db.execute("SELECT * FROM stmt_paper WHERE id=?", (sid,)).fetchone()
    if s is None or _paper(db, s["bill_id"], s["bill_created_at"]) is None:
        abort(404)
    return AR.page(LEDGER_TPL, v=ledger_view(db, s), flow=AR._flow("%s — ledger" % s["vendor"], url_for("s1218_statements")))


LINK_TPL = '<p id=s1219vendor style="margin:0 0 10px"><a class="btn small" href="%s">Every paper and payment — %s ›</a></p>'


def vendor_view(vid):
    rv = OLD["vendor_view"](vid)
    try:
        if isinstance(rv, str) and request.method == "GET":
            db = AR.get_db()
            v = db.execute("SELECT name FROM vendors WHERE id=?", (vid,)).fetchone()
            if v is not None and may_use(db):
                for s, _b in statements(db):
                    if db.execute("SELECT upper(?) LIKE ?", (v["name"] or "", s["vendor_like"] or "")).fetchone()[0]:
                        rv = rv.replace("</h2>", "</h2>" + LINK_TPL % (escape(url_for("s1219_ledger", sid=s["id"])), escape(s["vendor"])), 1)
                        break
    except Exception as ex:                                          # noqa: BLE001
        print("S1219 vendor link: %s" % ex, file=sys.stderr)
    return rv


# the data step's moves (his 20:52 word, F-2111): (how matched, value, the place)
MOVES = (("seed", "med_pc", SANJEEVNI), ("short", "LAB UPS SMALL 2026", NK))


def heal_s1219(db, who="S1219 data step"):
    """The data step (installer, once; the caller holds BEGIN IMMEDIATE and an owner's g.user). Idempotent: a second run changes
    nothing. Returns plain lines for the installer's report."""
    out = []
    # (1) the two machines' places (F-2111)
    for how, val, ent in MOVES:
        if how == "seed":
            ms = db.execute("SELECT * FROM it_machine WHERE seed_key=?", (val,)).fetchall()
        else:
            ms = db.execute("SELECT * FROM it_machine WHERE upper(short)=upper(?)", (val,)).fetchall()
        if len(ms) != 1:
            out.append("%s: NOT moved -- %d machines match (expected 1)" % (val, len(ms)))
            continue
        a = db.execute("SELECT * FROM assets WHERE id=? AND COALESCE(created_at,'')=?", (ms[0]["asset_id"], ms[0]["asset_created_at"])).fetchone()
        if a is None:
            out.append("%s: NOT moved -- its record has changed" % val)
            continue
        ensure_entity(db, ent)
        eid = db.execute("SELECT id FROM entities WHERE name=?", (ent,)).fetchone()[0]
        if a["entity_id"] == eid:
            out.append("%s: already %s" % (ms[0]["short"], ENT_WORD.get(ent, ent)))
        else:
            db.execute("UPDATE assets SET entity_id=? WHERE id=?", (eid, a["id"]))
            _audit(db, "s1219_place_moved", {"asset": a["id"], "from": a["entity_id"], "to": eid, "name": ms[0]["short"]})
            out.append("%s: moved to %s" % (ms[0]["short"], ENT_WORD.get(ent, ent)))
        if ent == NK:
            n = db.execute("UPDATE battery_place SET payer='nk' WHERE asset_id=? AND asset_created_at=? AND payer<>'nk'",
                           (a["id"], a["created_at"])).rowcount
            if n:
                out.append("%s: its battery place now NK Pathology's" % ms[0]["short"])
    # (2) F-2110: the extra battery place of a new UPS whose own place auto_places makes
    for x in db.execute("SELECT * FROM stmt_allot WHERE undone_at='' AND target='asset' AND place_made IS NOT NULL").fetchall():
        a = db.execute("SELECT * FROM assets WHERE id=? AND COALESCE(created_at,'')=?", (x["target_id"], x["target_created_at"])).fetchone()
        extra = db.execute("SELECT * FROM battery_place WHERE id=?", (x["place_made"],)).fetchone()
        if a is None or extra is None or not extra["active"] or not auto_will(db, a):
            continue
        own = db.execute("SELECT * FROM battery_place WHERE asset_id=? AND asset_created_at=? AND active=1", (a["id"], a["created_at"])).fetchone()
        bt = _bt()
        fit = bt.current_fit(db, extra["id"]) if bt is not None else None
        if fit is not None:
            if own is None or (bt.current_fit(db, own["id"]) is not None):
                out.append("battery place '%s': KEPT -- a battery set is on it and its machine's own place %s" %
                           (extra["name"], "is not made yet (open the Batteries page once)" if own is None else "has a set too"))
                continue
            db.execute("UPDATE battery_fit SET place_id=? WHERE id=?", (own["id"], fit["id"]))
            db.execute("UPDATE stmt_allot SET target_id=? WHERE target='battery' AND target_id=? AND undone_at=''", (own["id"], extra["id"]))
            out.append("battery place '%s': its battery set moved to '%s'" % (extra["name"], own["name"]))
        db.execute("UPDATE battery_place SET active=0 WHERE id=?", (extra["id"],))
        _audit(db, "s1219_place_retired", {"place": extra["id"], "name": extra["name"], "asset": a["id"]})
        out.append("battery place '%s': retired (kept) -- the machine's own place stays" % extra["name"])
    # (3) F-2109: each statement payment becomes the paper's own (once)
    for p in db.execute("SELECT * FROM stmt_pay WHERE voided_at='' ORDER BY id").fetchall():
        if _pp_id(p) and _pp(db, _pp_id(p)) is not None:
            out.append("statement %d: its payment is already the paper's" % p["stmt_id"])
            continue
        s = db.execute("SELECT * FROM stmt_paper WHERE id=?", (p["stmt_id"],)).fetchone()
        b = _paper(db, s["bill_id"], s["bill_created_at"]) if s is not None else None
        if b is None:
            out.append("statement %d: NOT carried -- its paper has changed" % p["stmt_id"])
            continue
        d = _iso(p["day"])
        try:
            ppid = paper_pay(db, b, p["mode"], d, float(p["amount"]), p["cheque_no"] or "", p["account"] or "", p["paid_by"] or "Clinic")
        except Refused as ex:
            out.append("%s: NOT carried -- %s" % (b["stamp_no"] or ("#%d" % b["id"]), ex))
            continue
        db.execute("UPDATE stmt_pay SET paper_payment_id=? WHERE id=?", (ppid, p["id"]))
        _audit(db, "s1219_pay_carried", {"stmt": p["stmt_id"], "stmt_pay": p["id"], "paper_payment": ppid})
        b2 = _paper(db, s["bill_id"], s["bill_created_at"])
        out.append("%s: paid %s Rs %s is now the paper's own payment%s" % (b["stamp_no"] or ("#%d" % b["id"]), dmy(d), inr(p["amount"]),
                                                                           (" -- " + filed_word(b2)) if filed_word(b2) else ""))
    if not out:
        out.append("nothing to do")
    return out

# ---------------------------------------------------------------------------------------------- the re-bound pieces
def tiles(u):
    out = OLD["tiles"](u)
    try:
        if out and AR._s559_role(u) == "owner":
            n = to_allot(AR.get_db())
            out = list(out) + [{"key": "comp", "title": "Computers", "href": url_for("s1218_computers"), "amber": bool(n),
                                "sub": "PCs · laptops · printers" + (" · %d to allot" % n if n else "")}]
    except Exception as ex:                                          # noqa: BLE001
        print("S1218 tile: %s" % ex, file=sys.stderr)
    return out


def parts(u):
    pin, tail, groups = OLD["parts"](u)
    try:
        if may_use(AR.get_db(), AR._s559_role(u)):
            add = {"3": ("s1218_computers", "Computers", url_for("s1218_computers"), "", ""),
                   "4": ("s1218_statements", "Supplier statements", url_for("s1218_statements"), "", "")}
            out = []
            for title, rs in groups:
                k = title.strip()[:1]
                if k in add:
                    rs = list(rs) + [add.pop(k)]
                out.append((title, rs))
            for k in sorted(add):
                out.append(("Other pages", [add[k]]))
            groups = out
    except Exception as ex:                                          # noqa: BLE001
        print("S1218 Go to: %s" % ex, file=sys.stderr)
    return pin, tail, groups


PAPER_TPL = """<span class="badge green" id=s1218paper>Supplier statement — <a href="{{href}}" style="color:inherit;text-decoration:underline">open as statement ›</a></span><br>"""


def paper_line(b):
    old = OLD["paper_line"](b)
    try:
        db = AR.get_db()
        if may_use(db, AR._s559_role(g.user)):
            s = stmt_of_paper(db, b["id"])
            if s is not None:
                return Markup(render_template_string(PAPER_TPL, href=url_for("s1218_stmt", sid=s["id"]))) + old
    except Exception as ex:                                          # noqa: BLE001
        print("S1218 paper line: %s" % ex, file=sys.stderr)
    return old


# ---------------------------------------------------------------------------------------------- the data step (installer, once)
def seed(db, who="S1218 data step", uid=None):
    """His 18:46 machine list and the BL Computers statement B-0432. Idempotent: a second run changes nothing. No commit (the caller
    commits). Returns plain lines for the installer's report."""
    out = []
    have = {r[0] for r in db.execute("SELECT seed_key FROM it_machine WHERE seed_key IS NOT NULL")}
    made = 0
    for key, short, grp, ent, name, sort in MACHINES:
        if key in have:
            continue
        add_machine(db, short, grp, ent, name, sort, key=key, who=who, uid=uid)
        made += 1
    out.append("machines: %d added (%d were there)" % (made, len(MACHINES) - made))
    if MANOJZ["seed_key"] not in have:
        a = db.execute("SELECT * FROM assets WHERE lower(name) LIKE ? AND abs(COALESCE(price,0)-?)<1 AND COALESCE(hidden,0)=0 "
                       "AND id NOT IN (SELECT asset_id FROM it_machine) ORDER BY id", (MANOJZ["name_like"], MANOJZ["price"])).fetchall()
        if len(a) == 1:
            db.execute("INSERT INTO it_machine(seed_key, asset_id, asset_created_at, short, grp, sort, made_by, made_at) VALUES(?,?,?,?,?,?,?,?)",
                       (MANOJZ["seed_key"], a[0]["id"], a[0]["created_at"], MANOJZ["short"], MANOJZ["grp"], MANOJZ["sort"], who, _now()))
            out.append("manojz: the register's laptop record #%d shown as manojz" % a[0]["id"])
        else:
            out.append("manojz: NOT mapped -- %d laptop records match (expected 1); add it with '+ another machine'" % len(a))
    else:
        out.append("manojz: already mapped")
    st = BL_STATEMENT
    try:
        bs = db.execute("SELECT * FROM bills WHERE upper(COALESCE(stamp_no,''))=? AND upper(COALESCE(vendor,'')) LIKE ? "
                        "AND abs(COALESCE(total_amount,0)-?)<1", (st["stamp"], st["vendor_like"], st["total"])).fetchall()
    except sqlite3.OperationalError:
        bs = []
    if len(bs) != 1:
        out.append("statement %s: NOT made -- %d papers match (expected 1); nothing written for it" % (st["stamp"], len(bs)))
        return out
    b = bs[0]
    s = db.execute("SELECT * FROM stmt_paper WHERE bill_id=? AND bill_created_at=?", (b["id"], b["created_at"])).fetchone()
    if s is not None:
        out.append("statement %s: already there" % st["stamp"])
        return out
    sid = db.execute("INSERT INTO stmt_paper(bill_id, bill_created_at, vendor, vendor_like, period, opening, pen_note, pay_hint, made_by, made_at) "
                     "VALUES(?,?,?,?,?,?,?,?,?,?)", (b["id"], b["created_at"], st["vendor"], st["vendor_like"], st["period"], st["opening"],
                                                     st["pen_note"], st["pay_hint"], who, _now())).lastrowid
    for n, kind, day, vch, item, qty, amount in st["lines"]:
        pk = part_kind(item) if kind == "bill" else ""
        db.execute("INSERT INTO stmt_line(stmt_id, n, kind, day, vch, item, qty, amount, part_kind, warranty_months) VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (sid, n, kind, day, vch, item, qty, amount, pk, default_months(pk)))
    nb = sum(1 for x in st["lines"] if x[1] == "bill")
    tot = sum(x[6] for x in st["lines"] if x[1] == "bill")
    out.append("statement %s: made -- %d items, Rs %s (= the paper's Rs %s)" % (st["stamp"], nb, inr(tot), inr(st["total"])))
    return out


# ---------------------------------------------------------------------------------------------- the mount
def init(ar, home_mod=None):
    """Called from scanapp_home.py's init (S1218): the tables, the pages, then the tile, Go to and the paper's line re-bound."""
    global AR, MOUNTED
    AR = ar
    try:
        ensure_path(ar.DB_PATH if hasattr(ar, "DB_PATH") else ar.app.config.get("DATABASE"))
    except Exception as ex:                                          # noqa: BLE001
        print("S1218 ensure at mount: %s" % ex, file=sys.stderr)
    gate = ar.checker_required
    ar.app.add_url_rule("/computers", "s1218_computers", gate(page_computers))
    ar.app.add_url_rule("/statements", "s1218_statements", gate(page_list))
    ar.app.add_url_rule("/statements/<int:sid>", "s1218_stmt", gate(page_statement))
    ar.app.add_url_rule("/statements/line/<int:lid>/allot", "s1218_allot", gate(page_allot), methods=["GET", "POST"])
    ar.app.add_url_rule("/statements/line/<int:lid>/warranty", "s1218_warranty", gate(post_warranty), methods=["POST"])
    ar.app.add_url_rule("/statements/allot/<int:aid_>/undo", "s1218_undo", gate(post_undo), methods=["POST"])
    ar.app.add_url_rule("/statements/<int:sid>/pay", "s1218_pay", gate(page_pay), methods=["GET", "POST"])
    ar.app.add_url_rule("/statements/supplier/<int:sid>", "s1219_ledger", gate(page_ledger))          # S1219: the supplier's ledger
    vv = ar.app.view_functions.get("vendor_view")
    if vv is not None and "vendor_view" not in OLD:                   # S1219: the vendor page carries the ledger link (re-bound, no edit)
        OLD["vendor_view"] = vv
        ar.app.view_functions["vendor_view"] = vendor_view
    hm = home_mod or sys.modules.get("scanapp_home")
    if hm is not None and callable(getattr(hm, "tiles", None)) and "tiles" not in OLD:
        OLD["tiles"] = hm.tiles
        hm.tiles = tiles
    sd = sys.modules.get("sorting_desk")
    if sd is not None and callable(getattr(sd, "_s838_parts", None)) and "parts" not in OLD:
        OLD["parts"] = sd._s838_parts
        sd._s838_parts = parts
    am = sys.modules.get("asset_machine")
    if am is not None and callable(getattr(am, "paper_line", None)) and "paper_line" not in OLD:
        OLD["paper_line"] = am.paper_line
        am.paper_line = paper_line
    MOUNTED = all(k in OLD for k in ("tiles", "parts", "paper_line"))
    return VERSION
