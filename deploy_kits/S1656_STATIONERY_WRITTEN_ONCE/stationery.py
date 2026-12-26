#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""stationery.py -- S568_STATIONERY_STOCK (D730; the owner's "Go", 09:24 IST 16-Oct-2026).

THE OWNER'S RULING (D730 item 2)
    General stationery (A4 packs, notebooks, registers, files) is a clinic expense in the group "Stationery & packaging",
    tracked internally BY QUANTITY against an item list with rates. The list can grow at any time. The owner keeps an
    inventory: received, issued and in stock.

WHAT THIS FILE IS
    A part of the asset app (asset_register.py), mounted by one guarded hook at its foot, after sorting_desk.init: if this
    file is absent or cannot load, the app runs exactly as before (the desk's stationery panel and the menu item then
    show nothing). Its tables come from its own ensure(db) (additive, idempotent):
        stationery_item   the item list -- name, unit, agreed rate, low-stock level, active / retired
        stationery_line   a desk Save's matched lines, per paper, as SNAPSHOTS (never keyed on bill_items.id); a re-save
                          voids the paper's old lines (kept) and writes the new ones -- never a second set
        stationery_move   the issues (stock goes down): item, quantity, to Lab / Reception / Sanjeevni / Clinic
        stationery_count  the counts: the first count of an item is its opening stock; a later one records the difference
                          as "not accounted for" and sets the stock to the count
    Received is COMPUTED WHEN READ from the saved lines (S568_BRIEF_R1 B2, with S568 FIX1 = K1 CORRECTION 1), by these rules only:
        a line counts only while a paper with the same id AND the same created_at exists and dup_of IS NULL;
        S568 FIX1: and only while that paper is still a live paper in Stationery & packaging (the clinic lane, the group
        stationery) -- or is a challan / estimate joined into one;
        a challan (doc_kind 'challan') and an estimate slip count while live (not set aside, not a page) or while joined (a
        joined one is status 'rejected' with page_of set, or challan_state joined / deleted) into a live Stationery paper;
        a bill (COALESCE(doc_kind,'bill')='bill') counts only when not rejected, page_of IS NULL, and no challan / estimate
        has page_of or challan_of = its id;
        any other paper counts nothing.
    So a join, an undo of a join, a Delete after a join, a hard delete -- and (FIX1) a re-sort on the papers page, a re-lane,
    Blank -- discard, or a rejection -- need no hook: the next read is right, and past figures correct themselves.
    Addresses (the /scanapp prefix is added by the app's middleware):
        GET  /stationery            the owner's page: the inventory, this month's issues, the papers that fed the stock,
                                    the counts, the item list (+ Add item, edited in place, retired -- never deleted once used)
        POST /stationery/item       the item list (owner)
        GET  /stationery/diya       "Stationery diya" -- the staff screen (Roman Hinglish): item, quantity, to whom, Save
        POST /stationery/diya       one issue, no confirmation tap (the server checks behind it)
        POST /stationery/count      a count (the owner; a manager with the switch ON, from Stationery diya)
    Who: the owner always. A manager only while the switch stationery.issue_on is ON (absent = OFF; a row on the owner's
    Switches card). The reception login never (the app's checker gate refuses it).

S585_STATIONERY_ISSUE_MANY (D738; the owner, 14:41-15:10 IST 18-Oct-2026: "develop a system where multiple items can be issued on one
screen"; Shavez's sheet STATIONARY.xlsx "so you can populate that also, and we can edit it later on if needed")
    Stationery diya with the switch stationery.many ON: one screen -- "1 · Kisko diya?" (Lab · Reception · Sanjeevni · Clinic · X-ray),
    "2 · Kya aur kitna diya?" (every active item: shelf stock, -, the number, +) and ONE "Save karo (N)": one issue per item with a
    number, through issue(), in ONE transaction (all or none) -- POST /stationery/diya/many, refused while the switch is OFF.
    The switch OFF (absent = OFF): exactly S568's one-item screen, byte for byte; ON, that screen stays at /stationery/diya?one=1.
    The switch is a card at the top of the owner's Stationery page (POST /stationery/many) -- not on the Switches card, which lives
    in sorting_desk.py and is not touched (R1 C1).
    X-ray is a place (issue(), the many-items screen, the owner's tables); the one-item screen keeps its four (ONE_PLACES, R1 B1).
    Void (the owner only, POST /stationery/void): a line is kept, struck through, and leaves the stock (stock_book ignores voided
    moves); voiding a line made before the latest count changes nothing -- the count stands. Audited in desk_audit.
    Shavez's sheet: seven lines written once by the installer (python3 stationery.py --history <db>; the key stationery.history_s585),
    each 1 s before its item's opening count, so the opening stock stands exactly; never in "this month"; listed in their own fold.
"""
import datetime
import json
import math
import re
import sqlite3
import sys
import time

from flask import abort, flash, g, redirect, render_template_string, request, url_for
from markupsafe import Markup

VERSION = "S1371"               # S674_VARIETY_FLOW (D797): the Variety flow on this page -- S568/S585 whole, plus the block below  (S789 fold: the last of its five settings)
FIX = "S568_FIX1"             # K1 CORRECTIONS 1-2: the stock follows where the paper is now; the staff screen as the owner's mock-up
MANY = "S585"                 # S585_STATIONERY_ISSUE_MANY (D738): many items on one screen, X-ray as a place, Void, Shavez's sheet
MANY_SWITCH = "stationery.many"                  # absent = OFF: the staff page is exactly S568's one-item screen
HISTORY_KEY = "stationery.history_s585"          # set by the installer's data step when the sheet's lines are written
HISTORY_BY = "history (Shavez sheet)"            # the sheet's lines are known by this by_whom
AR = None                     # the asset app's module, handed in by init()
TODAY = None                  # the walk sets a made-up day here
MOUNTED = False
SWITCH = "stationery.issue_on"
PLACES = (('lab', 'Lab'), ('reception', 'Reception'), ('sanjeevni', 'Sanjeevni'), ('clinic', 'Clinic'), ('xray', 'X-ray'), ('dth', 'DTH lab'))    # S568 + S1215's DTH lab (S789 fold: the final value once)
ONE_PLACES = PLACES[:4]       # S585 (R1 B1): the one-item screen's own frozen four -- its bytes stay S568's
PLACE_WORD = dict(PLACES)
UNITS = ("piece", "pack", "ream", "box", "packet", "register", "book", "file", "roll", "bundle", "set", "dozen")
# S585 s3.4: Shavez's sheet STATIONARY.xlsx by the owner's mapping (15:10 IST 18-Oct-2026) -- (the item's EXACT name, quantity, place, what)
HISTORY = (("Register 72 pages", 6, "reception", "the OPD register"),
           ("Register 104 pages", 6, "reception", "the lab register kept at reception"),
           ("Register 192 pages", 3, "lab", "the lab register"),
           ("Register 104 pages", 6, "lab", "the A/C register"),
           ("Small notebook (copy)", 2, "lab", "the expense copy"),
           ("Notebook (copy) 72 pages", 6, "sanjeevni", "Medical's daily detail"),
           ("Small notebook (copy)", 2, "xray", "X-ray"))

DDL = (
    "CREATE TABLE IF NOT EXISTS stationery_item(id INTEGER PRIMARY KEY, name TEXT NOT NULL, unit TEXT NOT NULL DEFAULT 'piece', "
    "rate REAL, low_level REAL, active INTEGER NOT NULL DEFAULT 1, made_by TEXT, made_at TEXT, from_bill_id INTEGER, "
    "from_bill_created_at TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS stationery_line(id INTEGER PRIMARY KEY, bill_id INTEGER NOT NULL, bill_created_at TEXT NOT NULL DEFAULT '', "
    "line_no INTEGER NOT NULL, name TEXT NOT NULL DEFAULT '', qty REAL, unit TEXT NOT NULL DEFAULT '', rate REAL, item_id INTEGER, "
    "not_stock INTEGER NOT NULL DEFAULT 0, day TEXT NOT NULL, ts REAL NOT NULL, by_whom TEXT, at TEXT, "
    "voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS stationery_move(id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, qty REAL NOT NULL, place TEXT NOT NULL, "
    "day TEXT NOT NULL, ts REAL NOT NULL, stock_before REAL, by_whom TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', "
    "voided_by TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS stationery_count(id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, counted REAL NOT NULL, stock_before REAL, "
    "diff REAL, opening INTEGER NOT NULL DEFAULT 0, day TEXT NOT NULL, ts REAL NOT NULL, by_whom TEXT, at TEXT)",
    "CREATE INDEX IF NOT EXISTS stationery_line_bill ON stationery_line(bill_id)",
)
TABLES = ("stationery_item", "stationery_line", "stationery_move", "stationery_count")


# ---------------------------------------------------------------------------------------------- the database's part


def ensure_at_mount(db_path, tries=3, wait=1.0, timeout=3):
    """As sorting_desk.ensure_at_mount: 'database is locked' is retried briefly, then left to the installer's data step."""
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
    print("stationery: the database stayed locked at mount; its tables are left to the installer's data step", file=sys.stderr)
    return False


def ensure_path(db_path):
    con = sqlite3.connect(db_path, timeout=20)
    try:
        ensure(con)
    finally:
        con.close()
    return TABLES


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


def issue_on(db):
    return (_setting(db, SWITCH, "off") or "").strip().lower() == "on"


def many_on(db):
    """S585: the many-items screen -- absent = OFF."""
    return (_setting(db, MANY_SWITCH, "off") or "").strip().lower() == "on"


def may_issue(db, role=None):
    """The owner always; a manager only while stationery.issue_on is ON; the reception login never."""
    role = _role() if role is None else role
    return role == "owner" or (role == "manager" and issue_on(db))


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


def qty_text(q, unit):
    if q is None:
        return "—"
    return "%s %s" % (_plain(q), unit or "")


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s or "").lower()).strip()


_UNIT_SAME = {"pcs": "piece", "pc": "piece", "pieces": "piece", "nos": "piece", "no": "piece", "nag": "piece", "pkt": "packet",
              "pkts": "packet", "packets": "packet", "packs": "pack", "pk": "pack", "reams": "ream", "boxes": "box", "rolls": "roll",
              "sets": "set", "books": "book", "registers": "register", "files": "file", "dozens": "dozen", "doz": "dozen",
              "bundles": "bundle"}


def unit_key(u):
    u = re.sub(r"[^a-z]", "", str(u or "").lower())
    return _UNIT_SAME.get(u, u)


def pack_of(unit):
    """S624 (F-979): N when a unit names a count ('packet of 100', 'box of 50'), else None."""
    m = re.search(r"\bof\s+(\d+)\b", str(unit or "").lower())
    n = int(m.group(1)) if m else 0
    return n if n > 1 else None


def pack_check(qty, line_unit, item):
    """S624 (F-979): '' -- or a plain line when an item is counted in packets of N and the line's quantity is N or a whole multiple
    of N while the line does not itself say packets: the paper may mean single pieces (B-0013: 'Token 100' = 1 packet of 100)."""
    q = _num(qty)
    if item is None or q is None:
        return ""
    n = pack_of(item["unit"])
    if not n or q < n or abs(q / n - round(q / n)) > 1e-9 or unit_key(line_unit) not in ("", "piece"):
        return ""                                                    # only a line in pieces (or with no unit) is questioned
    return ("%s: %s saved, and the list counts it in '%s' — if the paper means %s single pieces, type %s instead and Save again."
            % (item["name"], _plain(q), item["unit"], _plain(q), _plain(q / n)))


def rate_flag(line_rate, line_unit, item):
    """S568 item 3 (R1 note 19): '' -- or 'rate ₹x — list ₹y' when both rates are there and differ after rounding to paise, in
    the item's unit; a line in another unit says 'unit differs' instead (never compared as a rate)."""
    if item is None:
        return ""
    lu, iu = unit_key(line_unit), unit_key(item["unit"])
    if lu and iu and lu != iu:
        return "unit differs — on the paper: %s, on the list: %s" % (line_unit, item["unit"])
    if line_rate is None or item["rate"] is None:
        return ""
    if round(float(line_rate), 2) != round(float(item["rate"]), 2):
        return "rate %s — list %s" % (rs(line_rate), rs(item["rate"]))
    return ""


# ---------------------------------------------------------------------------------------------- the item list
def item_rows(db, active_only=False):
    try:
        rows = db.execute("SELECT * FROM stationery_item" + (" WHERE active=1" if active_only else "") +
                          " ORDER BY active DESC, lower(name), id").fetchall()
    except sqlite3.Error:
        return []
    return [dict(r) for r in rows]


def item_used(db, iid):
    for sql in ("SELECT 1 FROM stationery_line WHERE item_id=? LIMIT 1", "SELECT 1 FROM stationery_move WHERE item_id=? LIMIT 1",
                "SELECT 1 FROM stationery_count WHERE item_id=? LIMIT 1"):
        if db.execute(sql, (iid,)).fetchone():
            return True
    return False


def _audit(db, action, detail):
    """Into the desk's own book (desk_audit, sorting_desk's table); fail-soft when it is absent."""
    try:
        db.execute("INSERT INTO desk_audit(at, who, action, detail) VALUES(?,?,?,?)",
                   (_now(), _who(), action, json.dumps(detail or {}, ensure_ascii=False)[:500]))
    except sqlite3.Error:
        pass


# S789 fold: the first add_item(), bound once under the name the layer after it calls
def _s1371_add_item_old(db, name, unit, rate, low, who=None, paper=None):
    """A new item -- or the active item of the same name (normalised), never a second one. Returns (id, made). No commit."""
    name = re.sub(r"\s+", " ", str(name or "")).strip()[:120]
    if not name:
        raise ValueError("Type the item's name.")
    k = norm(name)
    for it in item_rows(db, active_only=True):
        if norm(it["name"]) == k:
            return it["id"], False
    unit = re.sub(r"\s+", " ", str(unit or "")).strip()[:30] or "piece"
    cur = db.execute("INSERT INTO stationery_item(name, unit, rate, low_level, active, made_by, made_at, from_bill_id, from_bill_created_at) "
                     "VALUES(?,?,?,?,1,?,?,?,?)", (name, unit, rate, low, who if who is not None else _who(), _now(),
                                                    paper["id"] if paper is not None else None,
                                                    (paper["created_at"] or "") if paper is not None else ""))
    _audit(db, "stationery_item_added", {"id": cur.lastrowid, "name": name, "unit": unit, "rate": rate, "low": low,
                                         "from_bill": paper["id"] if paper is not None else None})
    return cur.lastrowid, True


def prematch(name, items):
    """A pre-match by name (offered, never saved without a person's Save): the active item whose name equals the line's, else
    the one item whose every word stands in the line's name (the longest such name; a tie = no pre-match)."""
    k = norm(name)
    if not k:
        return None
    for it in items:
        if norm(it["name"]) == k:
            return it
    words = set(k.split())
    cands = [it for it in items if norm(it["name"]) and set(norm(it["name"]).split()) <= words]
    if not cands:
        return None
    cands.sort(key=lambda it: -len(norm(it["name"])))
    if len(cands) > 1 and len(norm(cands[0]["name"])) == len(norm(cands[1]["name"])):
        return None
    return cands[0]


# ---------------------------------------------------------------------------------------------- a paper's lines
def _cols(db):
    return {r[1] for r in db.execute("PRAGMA table_info(bills)")}


def _here_sql(a):
    """S568 FIX1 (K1 CORRECTION 1): the paper is in Stationery & packaging NOW -- the clinic lane and the group stationery."""
    return "COALESCE(%s.lane,'clinic')='clinic' AND COALESCE(%s.subgroup,'')='stationery'" % (a, a)


def _paper_sql(db, a="b", here=True):
    """R1 B2's rules with K1 CORRECTION 1 (S568 FIX1), as one condition on the paper `a`: its lines count only while it is still
    a live paper in Stationery & packaging, or a challan / estimate joined into one.
        live:   not a second scan; on the clinic lane in the group stationery (here=False leaves this test out -- the desk's
                panel asks it of a paper about to be saved there);
        a challan / estimate: not set aside and not a page (status<>'rejected', page_of IS NULL, not joined) -- or JOINED
                (page_of set, or challan_state joined / deleted) into a paper that is itself live in Stationery & packaging;
                so one re-sorted elsewhere, moved to another lane, discarded as blank or rejected counts nothing;
        a bill: not set aside, not a page, and no challan / estimate joined into it;
        anything else: nothing.
    Stock is computed when read, so a paper moved out by any door (the desk, the papers page's chooser, the re-lane route, Blank)
    stops counting at the next read, and one moved back counts again -- no hook and no data step."""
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


def _counted_sql(db):
    """R1 B2's rules with K1 CORRECTION 1, as one WHERE over stationery_line l JOIN bills b."""
    return "l.voided_at='' AND l.item_id IS NOT NULL AND l.not_stock=0 AND l.qty IS NOT NULL AND COALESCE(l.side,'clinic')='clinic' AND " + _paper_sql(db, "b")      # S674


_JOIN = "FROM stationery_line l JOIN bills b ON b.id=l.bill_id AND COALESCE(b.created_at,'')=l.bill_created_at"


def paper_counts(db, b, here=True):
    """(True, '') when this paper's matched lines go into the stock now; else (False, why). The same rule as the stock's read
    (_paper_sql). here=False: as if it were saved in Stationery & packaging now (the desk's panel, before its Save)."""
    try:
        if db.execute("SELECT 1 FROM bills b WHERE b.id=? AND " + _paper_sql(db, "b", here), (b["id"],)).fetchone():
            return True, ""
    except sqlite3.Error:
        return False, "the stock could not be read"
    dk = (b["doc_kind"] or "")
    if b["dup_of"]:
        return False, "a second scan adds nothing to the stock"
    if dk in ("receipt", "statement"):
        return False, "a receipt or a statement adds nothing to the stock"
    if here and not ((b["lane"] or "clinic") == "clinic" and (b["subgroup"] or "") == "stationery"):
        return False, "it is not in Stationery & packaging now, so its lines add nothing to the stock"
    if dk in ("challan", "estimate"):
        if b["page_of"] or (b["challan_state"] if "challan_state" in b.keys() else "") in ("joined", "deleted"):
            return False, "the paper it is joined into is not in Stationery & packaging now, so its lines add nothing to the stock"
        return False, "a paper set aside adds nothing to the stock"
    if b["status"] == "rejected" or b["page_of"]:
        return False, "a paper set aside, or a page of another paper, adds nothing to the stock"
    cols = _cols(db)
    q = "SELECT COUNT(*) FROM bills c WHERE COALESCE(c.doc_kind,'') IN ('challan','estimate') AND (c.page_of=?" + (" OR c.challan_of=?" if "challan_of" in cols else "") + ")"
    n = db.execute(q, (b["id"], b["id"]) if "challan_of" in cols else (b["id"],)).fetchone()[0]
    if n:
        return False, "this bill joins %d challan%s — the stock came from %s; the bill adds nothing more" % (n, "" if n == 1 else "s", "it" if n == 1 else "them")
    return False, "its lines add nothing to the stock"


def saved_lines(db, b):
    try:
        return [dict(r) for r in db.execute("SELECT * FROM stationery_line WHERE bill_id=? AND bill_created_at=? AND voided_at='' ORDER BY line_no, id",
                                            (b["id"], b["created_at"] or ""))]
    except sqlite3.Error:
        return []


def read_lines(db, b, rd):
    """The paper's lines -- Claude's reading (name, qty, unit, rate) when there is one, else the paper's own items."""
    out = []
    if rd and rd.get("items"):
        for i in rd["items"]:
            out.append({"name": re.sub(r"\s+", " ", str(i.get("name") or "")).strip(), "qty": _num(i.get("qty")),
                        "unit": str(i.get("unit") or "").strip(), "rate": _num(i.get("rate"))})
    else:
        for r in db.execute("SELECT item_name, quantity, pack_size, rate FROM bill_items WHERE bill_id=? ORDER BY id", (b["id"],)):
            out.append({"name": re.sub(r"\s+", " ", str(r[0] or "")).strip(), "qty": _num(r[1]), "unit": (r[2] or "").strip(), "rate": _num(r[3])})
    return [x for x in out if x["name"]]


def panel(db, b, rd):
    """The desk's Stationery & packaging panel for one paper: its lines (saved snapshot first, else the read line with a
    pre-match by name), the active items, and whether its lines go into the stock now."""
    items = item_rows(db)
    byid = {i["id"]: i for i in items}
    act = [i for i in items if i["active"]]
    rl = read_lines(db, b, rd)
    saved = {}
    for s in saved_lines(db, b):
        saved.setdefault(s["line_no"], s)
    n = max([len(rl)] + list(saved.keys())) if (rl or saved) else 0
    lines = []
    for k in range(1, n + 1):
        s, r = saved.get(k), (rl[k - 1] if k - 1 < len(rl) else None)
        if s is not None:
            it = byid.get(s["item_id"]) if s["item_id"] else None
            lines.append({"no": k, "name": s["name"], "qty": _plain(s["qty"]), "unit": s["unit"], "rate": s["rate"],
                          "item": ("ns" if s["not_stock"] else (s["item_id"] or "")), "saved": True, "sug": False, "hand": r is None,
                          "flag": rate_flag(s["rate"], s["unit"], it) if it else ""})
        elif r is not None:
            sg = prematch(r["name"], act)
            lines.append({"no": k, "name": r["name"], "qty": _plain(r["qty"]), "unit": r["unit"], "rate": r["rate"],
                          "item": (sg["id"] if sg else ""), "saved": False, "sug": bool(sg), "hand": False,
                          "flag": rate_flag(r["rate"], r["unit"], sg) if sg else ""})
    noread = not rl and not saved
    if noread:
        lines.append({"no": 1, "name": "", "qty": "", "unit": "", "rate": None, "item": "", "saved": False, "sug": False, "hand": True, "flag": ""})
    ok, why = paper_counts(db, b, here=False)                       # the panel shows only with Stationery & packaging chosen
    return {"lines": lines, "items": [{"id": i["id"], "name": i["name"], "unit": i["unit"], "rate": i["rate"]} for i in act],
            "noread": noread, "counts": ok, "why": why}


def _key_of(t):
    no, name, q, unit, rate, iid, ns = t[:7]
    side = t[7] if len(t) > 7 else "clinic"                          # S674
    return (no, name, "" if q is None else "%.4f" % q, unit, "" if rate is None else "%.4f" % rate, iid or 0, ns, side)


def save_lines(db, b, lines, who=None):
    """One desk Save's lines for this paper. An untouched line (nothing chosen) is not stored and never blocks the Save. A line
    matched to an item needs its quantity; 'new' adds the line to the list first (its name, unit and rate); 'ns' = not a stock
    item. A re-save REPLACES the paper's own lines (the old ones voided and kept) -- never adds them again; their day and order
    are the paper's first stationery save. No commit. Returns the Save's words. Refusals raise ValueError (plain words)."""
    who = _who() if who is None else who
    items = {i["id"]: i for i in item_rows(db)}
    new, made = [], 0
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
        name = re.sub(r"\s+", " ", str(x.get("name") or "")).strip()[:120]
        unit = re.sub(r"\s+", " ", str(x.get("unit") or "")).strip()[:30]
        rate = _num(x.get("rate"))
        q = _num(x.get("qty"))
        side = "nk" if str(x.get("side") or "").strip() == "nk" else "clinic"            # S674: the desk sends none -> clinic
        if sel == "ns":
            new.append((no, name, q, unit, rate, None, 1, side))
            continue
        if q is None or q <= 0:
            raise ValueError("Stationery line %d (%s): type the quantity received — or leave the line unmatched." % (no, name or "no name"))
        if sel == "new":
            if not name:
                raise ValueError("Stationery line %d: type the item's name to add it to the list." % no)
            iid, mk = add_item(db, name, unit or "piece", rate, None, who, b)
            made += 1 if mk else 0
            items = {i["id"]: i for i in item_rows(db)}
        else:
            iid = int(sel) if sel.isdigit() else 0
            if iid not in items:
                raise ValueError("Stationery line %d: that item is not on the list." % no)
            if not items[iid]["active"] and not any(l["item_id"] == iid and l["line_no"] == no for l in saved_lines(db, b)):
                raise ValueError("Stationery line %d: %s is retired — bring it back on the Stationery page first." % (no, items[iid]["name"]))
        new.append((no, name, q, unit, rate, iid, 0, side))
    old = saved_lines(db, b)
    if any((l["stmt_id"] if "stmt_id" in l.keys() else None) for l in old):                 # S674: on a statement -- never counted twice
        raise ValueError("%s is on a statement — its lines are changed from the statement, not here." % ((b["stamp_no"] or "").strip() or ("#%d" % b["id"])))
    oldk = sorted(_key_of((l["line_no"], l["name"], l["qty"], l["unit"], l["rate"], l["item_id"], l["not_stock"], (l["side"] if "side" in l.keys() else "clinic"))) for l in old)
    newk = sorted(_key_of(t) for t in new)
    ok, why = paper_counts(db, b)
    nm = len([t for t in new if t[5] and t[7] == "clinic"])           # S674: the stock's lines are the clinic's
    nk = len([t for t in new if t[5] and t[7] == "nk"])
    if oldk == newk:
        return ["Stationery: unchanged."] if new else []
    first = db.execute("SELECT MIN(ts), MIN(day) FROM stationery_line WHERE bill_id=? AND bill_created_at=?", (b["id"], b["created_at"] or "")).fetchone()
    ts = first[0] if (first and first[0] is not None) else time.time()
    day = first[1] if (first and first[1]) else _today().isoformat()
    now = _now()
    if old:
        db.execute("UPDATE stationery_line SET voided_at=?, voided_by=? WHERE bill_id=? AND bill_created_at=? AND voided_at=''",
                   (now, who, b["id"], b["created_at"] or ""))
    for no, name, q, unit, rate, iid, ns, side in sorted(new):
        db.execute("INSERT INTO stationery_line(bill_id, bill_created_at, line_no, name, qty, unit, rate, item_id, not_stock, day, ts, by_whom, at, side) "
                   "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (b["id"], b["created_at"] or "", no, name, q, unit, rate, iid, ns, day, ts, who, now, side))
    _audit(db, "stationery_lines", {"bill": b["id"], "lines": len(new), "matched": nm, "replaced": len(old), "new_items": made})
    msg = ("Stationery: %d line%s matched" % (nm, "" if nm == 1 else "s")) + (" (%d new on the list)" % made if made else "")
    if nm:
        msg += " — into the stock." if ok else " — not added to the stock: %s." % why
    else:
        msg += "."
    if nk:
        msg += " %d line%s to NK Pathology's ledger (not the clinic's stock)." % (nk, "" if nk == 1 else "s")       # S674
    if old:
        msg += " Its earlier lines are replaced, never counted twice."
    chk = [pack_check(t[2], t[3], items.get(t[5])) for t in new if t[5] and not t[6]]          # S624 (F-979)
    chk = [c for c in chk if c]
    if chk:
        msg += " Check: " + " ".join(chk)
    return [msg]


def void_lines(db, b, who=None, why=""):
    """The paper's live lines voided (kept) -- a re-save that takes it out of Stationery & packaging. No commit.
    S674: a line on a statement is never voided from here (it would be billed again) -- refused with the words."""
    try:
        if db.execute("SELECT 1 FROM stationery_line WHERE bill_id=? AND bill_created_at=? AND voided_at='' AND stmt_id IS NOT NULL LIMIT 1",
                      (b["id"], b["created_at"] or "")).fetchone():
            raise ValueError("%s is on a supplier statement — its lines stay; withdraw the statement first (Stationery, section 5)." % ((b["stamp_no"] or "").strip() or ("#%d" % b["id"])))
    except sqlite3.OperationalError:
        pass                                                         # no stmt_id column yet (before the first mount): nothing is on a statement
    n = db.execute("UPDATE stationery_line SET voided_at=?, voided_by=? WHERE bill_id=? AND bill_created_at=? AND voided_at=''",
                   (_now(), _who() if who is None else who, b["id"], b["created_at"] or "")).rowcount
    if n:
        _audit(db, "stationery_lines_voided", {"bill": b["id"], "lines": n, "why": why})
    return n


def has_lines(db, b):
    return bool(saved_lines(db, b))


# ---------------------------------------------------------------------------------------------- the stock
def received_rows(db):
    """Every line counted into the stock now (R1 B2's rules), with its paper."""
    try:
        return [dict(r) for r in db.execute("SELECT l.*, b.stamp_no AS stamp, b.vendor AS vendor, b.doc_kind AS dk " + _JOIN +
                                            " WHERE " + _counted_sql(db) + " ORDER BY l.ts, l.id")]
    except sqlite3.Error:
        return []


# S789 fold: the first stock_book(), bound once under the name the layer after it calls
def _s1214_stock_book_old(db):
    """{item id: dict(stock, counted, recv, iss)} -- stock = the last count + received after it - issued after it (no count
    yet: received - issued). The order is each record's own moment (ts; a paper's lines: its first stationery save)."""
    out = {}
    try:
        counts = [dict(r) for r in db.execute("SELECT * FROM stationery_count ORDER BY ts, id")]
        issues = [dict(r) for r in db.execute("SELECT * FROM stationery_move WHERE voided_at='' ORDER BY ts, id")]
    except sqlite3.Error:
        counts, issues = [], []
    last = {}
    for c in counts:
        last[c["item_id"]] = c
    recv = received_rows(db)
    for it in item_rows(db):
        i = it["id"]
        lc = last.get(i)
        since = lc["ts"] if lc else None
        r = sum(x["qty"] for x in recv if x["item_id"] == i and (since is None or x["ts"] > since))
        s = sum(x["qty"] for x in issues if x["item_id"] == i and (since is None or x["ts"] > since))
        out[i] = {"stock": (lc["counted"] if lc else 0.0) + r - s, "counted": bool(lc)}
    return out


def stock_of(db, iid):
    return stock_book(db).get(iid, {"stock": 0.0})["stock"]


# S789 fold: the first issue(), bound once under the name the layer after it calls
def _s1371_issue_old(db, iid, qty, place, who=None):
    """One issue: stock goes down. A quantity above the stock is still saved (flagged on the owner's page). No commit."""
    it = next((i for i in item_rows(db, active_only=True) if i["id"] == iid), None)
    if it is None:
        raise ValueError("Pick the item from the list.")
    q = _num(qty)
    if q is None or q <= 0:
        raise ValueError("Type how many were given.")
    if place not in PLACE_WORD:
        raise ValueError("Pick who it was given to: Lab, Reception, Sanjeevni, Clinic, X-ray or DTH lab.")
    before = stock_of(db, iid)
    cur = db.execute("INSERT INTO stationery_move(item_id, qty, place, day, ts, stock_before, by_whom, at) VALUES(?,?,?,?,?,?,?,?)",
                     (iid, q, place, _today().isoformat(), time.time(), before, _who() if who is None else who, _now()))
    _audit(db, "stationery_issue", {"id": cur.lastrowid, "item": iid, "qty": q, "place": place, "stock_before": before})
    return it, q, before


def count(db, got, who=None):
    """{item id: counted}. The first count of an item is its opening stock; a later one records the difference as 'not
    accounted for' and sets the stock to the count. No commit. Returns [(item, counted, before, diff, opening)]."""
    out = []
    items = {i["id"]: i for i in item_rows(db, active_only=True)}
    book = stock_book(db)
    for iid, n in sorted(got.items()):
        if iid not in items:
            continue
        had = db.execute("SELECT 1 FROM stationery_count WHERE item_id=? LIMIT 1", (iid,)).fetchone() is not None
        before = book.get(iid, {"stock": 0.0})["stock"]
        diff = n - before
        db.execute("INSERT INTO stationery_count(item_id, counted, stock_before, diff, opening, day, ts, by_whom, at) VALUES(?,?,?,?,?,?,?,?,?)",
                   (iid, n, before, diff, 0 if had else 1, _today().isoformat(), time.time(), _who() if who is None else who, _now()))
        _audit(db, "stationery_count", {"item": iid, "counted": n, "before": before, "opening": not had})
        out.append((items[iid], n, before, diff, not had))
    return out


def mixed_n(db, ym, key=None):
    """S568 item 6: the papers ticked 'mixed: clinic + lab items' this month (a joined challan still counts); one supplier's when
    `key` (clinic_papers._supplier_key) is given."""
    cp = sys.modules.get("clinic_papers")
    if cp is None or "mixed" not in _cols(db):
        return 0
    n = 0
    for r in db.execute("SELECT b.vendor FROM bills b WHERE COALESCE(b.mixed,0)=1 AND b.dup_of IS NULL AND (b.status<>'rejected' OR b.page_of IS NOT NULL) "
                        "AND " + cp.MONTH_OF + "=?", (ym,)):
        if key is None or cp._supplier_key(r[0]) == key:
            n += 1
    return n


def _issue_view(x, byid, lastc):
    """S585: one issue line for the owner's page -- voided (kept, struck through), made before the item's latest count (voiding it
    changes nothing), or one of Shavez's sheet."""
    it = byid.get(x["item_id"]) or {}
    lc = lastc.get(x["item_id"])
    voided = bool(x["voided_at"])
    return {"id": x["id"], "day": x["day"], "item": it.get("name", "?"), "unit": it.get("unit", ""), "qty": x["qty"],
            "place": PLACE_WORD.get(x["place"], x["place"]), "who": x["by_whom"] or "",
            "over": (not voided and x["stock_before"] is not None and x["qty"] > x["stock_before"] + 1e-9), "before": x["stock_before"],
            "voided": voided, "vby": x["voided_by"] or "", "vat": (x["voided_at"] or "")[:16],
            "pre": (lc is not None and x["ts"] <= lc), "hist": (x["by_whom"] or "") == HISTORY_BY}


# S789 fold: the first inventory(), bound once under the name the layer after it calls
def _s1215_inventory_old(db, ym):
    """The owner's page: one row per item, this month's issues, counts and the papers that fed the stock."""
    items = item_rows(db)
    book = stock_book(db)
    recv = received_rows(db)
    try:
        allines = [dict(r) for r in db.execute("SELECT l.*, b.stamp_no AS stamp " + _JOIN + " WHERE l.voided_at='' AND l.item_id IS NOT NULL "
                                               "AND l.rate IS NOT NULL AND b.dup_of IS NULL ORDER BY l.ts, l.id")]
        issues = [dict(r) for r in db.execute("SELECT * FROM stationery_move WHERE voided_at='' AND substr(day,1,7)=? AND COALESCE(by_whom,'')<>? "
                                              "ORDER BY ts, id", (ym, HISTORY_BY))]                  # S585 C3: the sheet is never "this month"
        shown = [dict(r) for r in db.execute("SELECT * FROM stationery_move WHERE COALESCE(by_whom,'')<>? ORDER BY ts, id", (HISTORY_BY,))]
        hist = [dict(r) for r in db.execute("SELECT * FROM stationery_move WHERE COALESCE(by_whom,'')=? ORDER BY ts, id", (HISTORY_BY,))]
        lastc = {r[0]: r[1] for r in db.execute("SELECT item_id, MAX(ts) FROM stationery_count GROUP BY item_id")}
        counts = [dict(r) for r in db.execute("SELECT * FROM stationery_count WHERE substr(day,1,7)=? ORDER BY ts, id", (ym,))]
    except sqlite3.Error:
        allines, issues, counts = [], [], []
        shown, hist, lastc = [], [], {}
    byid = {i["id"]: i for i in items}
    rows = []
    for it in items:
        i = it["id"]
        st = book.get(i, {"stock": 0.0})["stock"]
        rm = sum(x["qty"] for x in recv if x["item_id"] == i and (x["day"] or "")[:7] == ym)
        bp = {k: sum(x["qty"] for x in issues if x["item_id"] == i and x["place"] == k) for k, _w in PLACES}
        lr = [x for x in allines if x["item_id"] == i]
        rows.append({"id": i, "name": it["name"], "unit": it["unit"], "rate": it["rate"], "low": it["low_level"], "active": it["active"],
                     "stock": st, "recv": rm, "by_place": bp, "last_rate": lr[-1]["rate"] if lr else None,
                     "last_stamp": lr[-1]["stamp"] if lr else "", "is_low": (it["low_level"] is not None and st <= it["low_level"]),
                     "over": any(x["item_id"] == i and x["stock_before"] is not None and x["qty"] > x["stock_before"] + 1e-9 for x in issues),
                     "used": item_used(db, i),
                     "pack": sorted({x["stamp"] or ("#%d" % x["bill_id"]) for x in recv if x["item_id"] == i and (x["day"] or "")[:7] == ym
                                     and pack_check(x["qty"], x["unit"], it)})})                                   # S624 (F-979): this month's
    iss = [_issue_view(x, byid, lastc) for x in shown if (x["day"] or "")[:7] == ym]                     # S585: voided lines shown, struck
    older = [_issue_view(x, byid, lastc) for x in reversed(shown) if (x["day"] or "")[:7] != ym]         # S585: the "Show all issues" fold
    hst = [_issue_view(x, byid, lastc) for x in hist]                                                     # S585: Shavez's sheet
    cts = [{"day": x["day"], "item": (byid.get(x["item_id"]) or {}).get("name", "?"), "unit": (byid.get(x["item_id"]) or {}).get("unit", ""),
            "counted": x["counted"], "before": x["stock_before"], "diff": x["diff"], "opening": bool(x["opening"]), "who": x["by_whom"] or ""}
           for x in counts]
    fed = {}
    for x in recv:
        if (x["day"] or "")[:7] != ym:
            continue
        f = fed.setdefault(x["bill_id"], {"bid": x["bill_id"], "stamp": x["stamp"] or ("#%d" % x["bill_id"]), "vendor": x["vendor"] or "",
                                          "kind": {"challan": "Challan", "estimate": "Estimate slip"}.get(x["dk"] or "", "Bill"), "n": 0})
        f["n"] += 1
    return {"rows": rows, "issues": iss, "counts": cts, "fed": sorted(fed.values(), key=lambda f: f["bid"]), "mixed": mixed_n(db, ym),
            "older": older, "history": hst}


# ---------------------------------------------------------------------------------------------- the pages
OFF_LINE = "This page is off for now — Dr Manoj will switch it on."

STOCK_TPL = """<h2 style="margin-bottom:4px">Stationery &amp; packaging — the stock</h2>
<p class=muted style="margin-top:0">{{label}} · general stationery tracked by quantity. Received comes from the challans, bills and estimate slips matched on the sorting desk (each paper once); issued from <a href="{{url_for('s568_issue')}}">Stationery diya</a>.</p>
<div class=card id=s585switch><form method=post action="{{url_for('s585_many')}}" style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:0"><input type=hidden name=on value="{{'0' if many else '1'}}">
<b style="font-size:14px">Many items on one screen</b> <span class=muted>— Stationery diya for the staff: every item on one screen, one Save. OFF = the one-item screen.</span>
<button style="padding:4px 10px;border-radius:12px;font-size:12px;background:{{'#2b6e4f' if many else '#8a97a5'}}" title="tap to switch {{'off' if many else 'on'}}">{{'ON' if many else 'OFF'}}</button></form></div>
{{flow_top}}
<div class="card s674" id=s674stockhead><b>3 · Clinic stock — the stock book</b> <span class=muted>— received · issued · in stock · counts · the item list, as before.</span></div>
<div class=card id=s568mixed><b>Mixed challans this month: {{inv.mixed}}</b> <span class=muted>— clinic and lab items on one paper; raise it with the supplier.</span></div>
<div class=card style="overflow:auto"><table id=s568inv><tr><th>Item</th><th>In stock</th><th>Received this month</th><th>Issued this month ({% for k, w in places %}{{w}}{{' · ' if not loop.last}}{% endfor %})</th><th>Last rate paid</th><th>Agreed rate</th><th>Low at</th></tr>
{% for r in inv.rows if r.active %}<tr data-item="{{r.id}}"><td><b>{{r.name}}</b> <span class=muted>({{r.unit}})</span>{% if r.is_low %} <span class="badge amber" id=s568low{{r.id}}>low stock</span>{% endif %}{% if r.over %} <span class="badge amber">issued above stock</span>{% endif %}{% if r.pack %} <span class="badge amber" id=s624pack{{r.id}} title="a line of {{r.pack|join(', ')}} may be in single pieces, not {{r.unit}}">check the quantity ({{r.pack|join(', ')}})</span>{% endif %}</td>
<td class=s568stock>{{q(r.stock)}}</td><td>{{q(r.recv)}}</td><td>{% for k, w in places %}{{q(r.by_place[k])}}{{' · ' if not loop.last}}{% endfor %}</td>
<td>{{rs(r.last_rate) if r.last_rate is not none else '—'}}{% if r.last_stamp %} <span class=muted>({{r.last_stamp}})</span>{% endif %}</td><td>{{rs(r.rate) if r.rate is not none else '—'}}</td><td>{{q(r.low) if r.low is not none else '—'}}</td></tr>{% endfor %}
{% if not active_n %}<tr><td colspan=7 class=muted>No item on the list yet — add one below, or “Add to the list” from a challan line on the sorting desk.</td></tr>{% endif %}</table></div>
<div class=card><b>Count</b> <span class=muted>— type what is on the shelf for any items (leave the rest empty). The first count of an item is its opening stock; a later count records any difference as “not accounted for” and sets the stock to the count.</span>
<form method=post action="{{url_for('s568_count')}}" style="margin-top:8px"><input type=hidden name=back value=stock>
<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:6px 14px">{% for r in inv.rows if r.active %}<label style="margin:0">{{r.name}} <span class=muted>({{r.unit}})</span><input name="c{{r.id}}" inputmode=decimal style="max-width:120px"></label>{% endfor %}</div>
<button class="btn small" style="margin-top:8px">Save the count</button></form></div>
{% macro s585row(x) %}<tr data-move="{{x.id}}"{% if x.voided %} class=s585v{% endif %}><td class=s>{{'no date' if x.hist else dmy(x.day)}}</td><td class=s>{{x.item}}</td><td class=s>{{q(x.qty)}} {{x.unit}}</td><td class=s>{{x.place}}</td><td class="s muted">{{x.who}}</td>
<td>{% if x.over %}<span class="badge amber">above stock ({{q(x.before)}} then)</span> {% endif %}{% if x.hist %}<span class=muted>from Shavez's sheet</span> {% endif %}{% if x.pre and not x.voided and not x.hist %}<span class=muted>before the latest count</span>{% endif %}</td>
<td>{% if x.voided %}<span class=muted>voided{{' by ' ~ x.vby if x.vby}} {{x.vat}}</span>{% else %}<form method=post action="{{url_for('s585_void')}}" style="margin:0" onsubmit="return confirm('Void this issue? It stays on the page, struck through.')"><input type=hidden name=id value="{{x.id}}"><button class="btn small danger">Void</button></form>{% endif %}</td></tr>{% endmacro %}
<style>.s585v td.s{text-decoration:line-through;color:#8a97a5}</style>
<div class=card id=s585issues><b>This month's issues</b> <span class=muted>— Void corrects a wrong line: it stays here, struck through, and leaves the stock. Voiding an issue made before the latest count does not change the stock — the count stands.</span>
{% if inv.issues %}<div style="overflow:auto"><table><tr><th>Day</th><th>Item</th><th>Quantity</th><th>To</th><th>By</th><th></th><th></th></tr>
{% for x in inv.issues %}{{s585row(x)}}{% endfor %}</table></div>{% else %}<p class=muted>None yet.</p>{% endif %}</div>
<details class=card id=s585older><summary><b>Show all issues</b> <span class=muted>— the earlier months ({{inv.older|length}})</span></summary>
{% if inv.older %}<div style="overflow:auto"><table><tr><th>Day</th><th>Item</th><th>Quantity</th><th>To</th><th>By</th><th></th><th></th></tr>
{% for x in inv.older %}{{s585row(x)}}{% endfor %}</table></div>{% else %}<p class=muted>None.</p>{% endif %}</details>
{% if inv.history %}<details class=card id=s585hist><summary><b>Earlier issues — from Shavez's sheet (no date)</b> <span class=muted>({{inv.history|length}}) — issued before the opening count: not in this month's figures, and they do not change the stock</span></summary>
<div style="overflow:auto"><table><tr><th>Day</th><th>Item</th><th>Quantity</th><th>To</th><th>By</th><th></th><th></th></tr>
{% for x in inv.history %}{{s585row(x)}}{% endfor %}</table></div></details>{% endif %}
<div class=card><b>Counts this month</b>{% if inv.counts %}<table><tr><th>Day</th><th>Item</th><th>Counted</th><th></th><th>By</th></tr>
{% for x in inv.counts %}<tr><td>{{dmy(x.day)}}</td><td>{{x.item}}</td><td>{{q(x.counted)}} {{x.unit}}</td><td>{% if x.opening %}opening stock{% elif x.diff and (x.diff|abs) > 0.0001 %}not accounted for: {{q(x.diff)}} {{x.unit}}{% else %}matches the stock{% endif %}</td><td class=muted>{{x.who}}</td></tr>{% endfor %}</table>{% else %}<p class=muted>None this month.</p>{% endif %}</div>
<div class=card><b>The papers that fed the stock this month</b>{% if inv.fed %}<ul style="margin:6px 0 0">{% for f in inv.fed %}<li><a href="{{href(f.bid)}}">{{f.stamp}}</a> · {{f.vendor or 'supplier not read'}} · {{f.kind}} · {{f.n}} line{{'' if f.n==1 else 's'}}</li>{% endfor %}</ul>{% else %}<p class=muted>None this month.</p>{% endif %}</div>
{{flow_bottom}}
<div class=card id=s568items><b>The item list</b> <span class=muted>— edited in place; an item with moves is retired, never deleted.</span>
<form method=post action="{{url_for('s568_item')}}" style="display:flex;flex-wrap:wrap;gap:6px;align-items:flex-end;margin:8px 0"><input type=hidden name=do value=add>
<label style="margin:0">Name<input name=name required style="max-width:220px"></label><label style="margin:0">Unit<input name=unit list=s568units value=pack style="max-width:100px"></label>
<label style="margin:0">Agreed rate ₹<input name=rate inputmode=decimal style="max-width:100px"></label><label style="margin:0">Low at<input name=low inputmode=decimal style="max-width:80px"></label><button class="btn small">+ Add item</button></form>
<datalist id=s568units>{% for u in units %}<option value="{{u}}">{% endfor %}</datalist>
{% for r in inv.rows %}<form method=post action="{{url_for('s568_item')}}" style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:4px 0;{{'opacity:.6' if not r.active}}"><input type=hidden name=id value="{{r.id}}">
<input name=name value="{{r.name}}" style="max-width:220px"><input name=unit value="{{r.unit}}" list=s568units style="max-width:100px"><input name=rate value="{{plain(r.rate)}}" inputmode=decimal style="max-width:100px" placeholder="rate"><input name=low value="{{plain(r.low)}}" inputmode=decimal style="max-width:80px" placeholder="low at">
<button class="btn small" name=do value=edit>Save</button>{% if r.active %}{% if r.used %}<button class="btn small" name=do value=retire>Retire</button>{% else %}<button class="btn small" name=do value=delete>Delete</button>{% endif %}{% else %}<span class=muted>retired</span> <button class="btn small" name=do value=restore>Bring back</button>{% endif %}</form>{% endfor %}</div>"""

# S568 FIX1 (K1 CORRECTION 2): the owner's mock-up, artboard Issue.dc.html (390 x 844, a phone), line by line -- the title
# "Stationery diya"; "Kya diya" (the item list), "Kitne" (quantity), "Kisko"; four large place buttons in a 2 x 2 grid (one tap
# picks; at least 52 px tall); one Save; after Save the flash "Ho gaya — <item> <qty> <unit>, <place> ko. Stock mein ab <N>."
# Phone width first: the form is one column up to 420 px wide. The Ginti card (R1 C9) stays as the one addition.
DIYA_TPL = """<style>
#s568diya{max-width:420px}
#s568diya label.s568lb{font-size:16px;font-weight:600;color:#2c4258;margin:14px 0 6px}
#s568diya select,#s568diya input[name=qty]{font-size:17px;min-height:48px;max-width:none;width:100%}
#s568diya .s568grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:0 0 6px}
#s568diya .s568place{position:relative;display:block;margin:0}
#s568diya .s568place input{position:absolute;opacity:0;width:1px;height:1px;margin:0;padding:0}
#s568diya .s568place span{display:flex;align-items:center;justify-content:center;min-height:56px;box-sizing:border-box;border:1px solid #c9d2dc;border-radius:12px;background:#fff;font-size:18px;font-weight:600;color:#2c4258;cursor:pointer;user-select:none}
#s568diya .s568place input:checked+span{border:2px solid #2b5d8a;background:#e3edf7;color:#1f3864}
#s568diya .s568place input:focus-visible+span{outline:2px solid #9db8d4;outline-offset:2px}
#s568diya .s568save{display:block;width:100%;min-height:52px;margin-top:16px;font-size:18px;font-weight:700;border-radius:12px}
</style>
<h2 style="margin-bottom:4px">Stationery diya</h2>
{% if not ok %}<div class=card><p style="font-size:17px">{{off}}</p></div>{% else %}
<div class=card id=s568diya><form method=post action="{{url_for('s568_issue')}}">
<label class=s568lb for=s568item style="margin-top:0">What was given</label><select name=item id=s568item><option value="">— pick —</option>{% for i in items %}<option value="{{i.id}}">{{i.name}} ({{i.unit}})</option>{% endfor %}</select>
<label class=s568lb for=s568qty>How many</label><input name=qty id=s568qty inputmode=decimal autocomplete=off>
<label class=s568lb>Given to</label><div class=s568grid role=radiogroup aria-label="Given to">{% for k, w in places %}<label class=s568place><input type=radio name=place value="{{k}}"><span>{{w}}</span></label>{% endfor %}</div>
{% if one %}<input type=hidden name=one value=1>{% endif %}<button class="btn s568save">Save</button></form></div>
<div class=card><b>Count</b> <span class=muted>— type how many are on the shelf (leave the rest empty).</span>
<form method=post action="{{url_for('s568_count')}}" style="margin-top:8px"><input type=hidden name=back value=diya>
<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:6px 14px">{% for i in items %}<label style="margin:0">{{i.name}} <span class=muted>({{i.unit}})</span><input name="c{{i.id}}" inputmode=decimal style="max-width:110px"></label>{% endfor %}</div>
<button class="btn small" style="margin-top:8px">Save the count</button></form></div>{% endif %}"""


# S585: the many-items screen, built to the owner's mock-up (claude_code_briefs/S585_MOCKUP_Main.dc.html, 390 px wide): the title, the
# line "Ek baar mein kai cheezein — sirf jo diya, uska number likho"; "1 · Kisko diya?" -- five buttons in a three-column grid, at least
# 48 px tall; "2 · Kya aur kitna diya?" -- one row per active item: its name, "shelf pe <stock> <unit>", a 44 px "−", the number (a box
# that can be typed in), a 44 px "+"; a row with a number is green; the line of what will be saved; ONE "Save karo (N)" -- grey until a
# place and a number are chosen, and disabled on the first tap (R1 C7). The Ginti card below is DIYA_TPL's own, cut from it.
GINTI_TPL = DIYA_TPL[DIYA_TPL.index("<div class=card><b>Count</b>"):DIYA_TPL.rindex("{% endif %}")]
MANY_JS = r"""<script>(function(){var f=document.getElementById('s585form');if(!f)return;
var sv=document.getElementById('s585save'),sm=document.getElementById('s585sum');
function val(i){var s=String(i.value||'').replace(/,/g,'').trim();if(!s)return 0;var v=Number(s);return (isFinite(v)&&v>=0)?v:NaN;}
function upd(){var pl=f.querySelector('input[name=place]:checked'),ch=[],bad=[];
Array.prototype.forEach.call(f.querySelectorAll('.s585row'),function(r){var i=r.querySelector('input'),v=val(i);
if(isNaN(v)){bad.push(i.value);r.classList.remove('on');return;}r.classList.toggle('on',v>0);if(v>0)ch.push(r.getAttribute('data-name')+' '+v);});
var pw=pl?pl.nextElementSibling.textContent:'';
if(bad.length){sm.textContent='“'+bad[0]+'” is not a number — fix it.';}
else if(!ch.length){sm.textContent=pw?('Nothing picked yet → '+pw):'Nothing picked yet.';}
else{sm.textContent=ch.length+(ch.length==1?' item':' items')+' · '+ch.join(', ')+(pw?' → '+pw:' — pick who it is for');}
var ready=!!pl&&ch.length>0&&!bad.length;sv.disabled=!ready;sv.textContent=ready?('Save ('+ch.length+')'):'Save';}
f.addEventListener('click',function(e){var b=e.target.closest?e.target.closest('button'):null;if(!b||b.type!=='button')return;
var i=b.parentNode.querySelector('input'),v=val(i);if(isNaN(v))v=0;v=v+(b.classList.contains('s585plus')?1:-1);i.value=v>0?String(v):'';upd();});
f.addEventListener('input',upd);f.addEventListener('change',upd);
f.addEventListener('submit',function(e){if(sv.disabled||f.getAttribute('data-sent')){e.preventDefault();return;}
f.setAttribute('data-sent','1');sv.disabled=true;sv.textContent='Saving…';});
window.addEventListener('pageshow',function(){f.removeAttribute('data-sent');upd();});upd();})();</script>"""
MANY_TPL = """<style>
#s585many{max-width:560px;box-sizing:border-box}
#s585many .s585h{font-size:16px;font-weight:700;color:#2c4258;margin:14px 0 8px}
#s585many .s585grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
#s585many .s585place{position:relative;display:block;margin:0}
#s585many .s585place input{position:absolute;opacity:0;width:1px;height:1px;margin:0;padding:0}
#s585many .s585place span{display:flex;align-items:center;justify-content:center;min-height:48px;box-sizing:border-box;padding:0 4px;border:2px solid #c3ced9;border-radius:12px;background:#fff;font-size:16px;font-weight:600;color:#1d2733;text-align:center;cursor:pointer;user-select:none}
#s585many .s585place input:checked+span{border-color:#1f4e79;background:#1f4e79;color:#fff}
#s585many .s585place input:focus-visible+span{outline:2px solid #9db8d4;outline-offset:2px}
#s585many .s585row{display:flex;align-items:center;gap:10px;padding:10px 12px;margin:0 0 8px;border-radius:12px;background:#fff;border:1px solid #d5dde5}
#s585many .s585row.on{background:#eaf4ec;border-color:#7fb38e}
#s585many .s585nm{flex:1 1 auto;min-width:0}
#s585many .s585nm b{display:block;font-size:15px;font-weight:600;color:#1d2733;overflow-wrap:anywhere}
#s585many .s585nm span{display:block;font-size:13px;color:#4a5866}
#s585many .s585ctl{display:flex;align-items:center;gap:6px;flex:0 0 auto}
#s585many .s585ctl button{width:44px;height:44px;min-height:44px;padding:0;border-radius:10px;font-size:22px;line-height:1}
#s585many .s585minus{background:#fff;color:#1d2733;border:1px solid #b7c3cf}
#s585many .s585plus{background:#e8f0f8;color:#1f4e79;border:1px solid #1f4e79}
#s585many .s585ctl input{width:52px;max-width:52px;min-height:44px;margin:0;padding:4px;text-align:center;font-size:18px;font-weight:700}
#s585many .s585foot{position:sticky;bottom:0;background:#fff;border-top:1px solid #d5dde5;padding:12px 0 4px;margin-top:6px}
#s585many .s585sum{font-size:14px;color:#33414f;margin:0 0 8px}
#s585many .s585save{display:block;width:100%;min-height:52px;font-size:17px;font-weight:700;border-radius:12px;background:#1e6b35}
#s585many .s585save:disabled{background:#9aa6b2;cursor:default}
</style>
<h2 style="margin-bottom:4px">Stationery diya</h2>
{% if not ok %}<div class=card><p style="font-size:17px">{{off}}</p></div>{% else %}
<p class=muted style="margin-top:0;font-size:14px">Many items at once — type a number only for what was given.</p>
<div class=card id=s585many><form method=post action="{{url_for('s585_issue_many')}}" id=s585form>
<div class=s585h style="margin-top:0">1 · Given to?</div>
<div class=s585grid role=radiogroup aria-label="Given to">{% for k, w in places %}<label class=s585place><input type=radio name=place value="{{k}}"><span>{{w}}</span></label>{% endfor %}</div>
<div class=s585h>2 · What, and how many?</div>
{% for i in rows %}<div class=s585row data-item="{{i.id}}" data-name="{{i.name}}"><div class=s585nm><b>{{i.name}}</b><span>on the shelf {{q(i.stock)}} {{i.unit}}</span></div><div class=s585ctl><button type=button class=s585minus aria-label="One less">−</button><input name="q{{i.id}}" inputmode=decimal autocomplete=off placeholder=0 aria-label="{{i.name}}: how many"><button type=button class=s585plus aria-label="One more">+</button></div></div>
{% endfor %}{% if not rows %}<p class=muted>No item on the list yet.</p>{% endif %}
<div class=s585foot><p class=s585sum id=s585sum>Nothing picked yet.</p><button class="btn s585save" id=s585save disabled>Save</button></div></form>
<p class=muted style="margin:10px 0 0">To give one item at a time: <a href="{{url_for('s568_issue', one=1)}}">the old screen</a></p></div>
""" + MANY_JS + "\n" + GINTI_TPL + "{% endif %}"


def _href(bid):
    try:
        return AR._s559_paper_href(bid)
    except Exception:                                                # noqa: BLE001
        return url_for("bill_view", bid=bid)


def _dmy(s):
    try:
        return datetime.date.fromisoformat(str(s)[:10]).strftime("%d-%m-%Y")
    except Exception:                                                # noqa: BLE001
        return s or ""


# S789 fold: the first stock_page(), bound once under the name the layer after it calls
def _s1214_stock_page_old():
    db = AR.get_db()
    ym = _ym()
    inv = inventory(db, ym)
    ctx = flow_ctx(db, ym)                                           # S674
    return AR.page(STOCK_TPL, inv=inv, label=AR._month_label(ym), places=PLACES, units=UNITS, q=lambda x: _plain(x) if x is not None else "—",
                   rs=rs, plain=_plain, href=_href, dmy=_dmy, active_n=len([r for r in inv["rows"] if r["active"]]), many=many_on(db),
                   flow_top=flow_top(db, ym, ctx), flow_bottom=flow_bottom(db, ym, ctx),
                   flow=AR._flow("Stationery", url_for("s551_desk") if "s551_desk" in AR.app.view_functions else url_for("bills_list")))


# S789 fold: the first item_post(), bound once under the name the layer after it calls
def _s1214_item_post_old():
    db = AR.get_db()
    f = request.form
    do = (f.get("do") or "").strip()
    try:
        if do == "add":
            iid, made = add_item(db, f.get("name"), f.get("unit"), _num(f.get("rate")), _num(f.get("low")))
            db.commit()
            flash(("Added to the list: %s." if made else "%s is already on the list.") % re.sub(r"\s+", " ", f.get("name") or "").strip()[:120])
            return redirect(url_for("s568_stock") + "#s568items")
        iid = int(f.get("id") or 0)
        it = next((i for i in item_rows(db) if i["id"] == iid), None)
        if it is None:
            flash("That item is not on the list.")
            return redirect(url_for("s568_stock") + "#s568items")
        if do == "edit":
            name = re.sub(r"\s+", " ", f.get("name") or "").strip()[:120]
            if not name:
                raise ValueError("Type the item's name.")
            if any(norm(i["name"]) == norm(name) and i["id"] != iid and i["active"] for i in item_rows(db)):
                raise ValueError("%s is already on the list." % name)
            new = {"name": name, "unit": re.sub(r"\s+", " ", f.get("unit") or "").strip()[:30] or "piece",
                   "rate": _num(f.get("rate")), "low_level": _num(f.get("low"))}
            ch = {k: v for k, v in new.items() if v != it[k]}
            if ch:
                db.execute("UPDATE stationery_item SET %s WHERE id=?" % ",".join("%s=?" % k for k in ch), tuple(ch.values()) + (iid,))
                _audit(db, "stationery_item_changed", {"id": iid, "from": {k: it[k] for k in ch}, "to": ch})
            msg = "Saved: %s." % name if ch else "Unchanged: %s." % name
        elif do == "retire":
            db.execute("UPDATE stationery_item SET active=0 WHERE id=?", (iid,))
            _audit(db, "stationery_item_retired", {"id": iid})
            msg = "Retired: %s (its moves stay)." % it["name"]
        elif do == "restore":
            db.execute("UPDATE stationery_item SET active=1 WHERE id=?", (iid,))
            _audit(db, "stationery_item_restored", {"id": iid})
            msg = "Back on the list: %s." % it["name"]
        elif do == "delete":
            if item_used(db, iid):
                raise ValueError("%s has moves — it is retired, never deleted." % it["name"])
            db.execute("DELETE FROM stationery_item WHERE id=?", (iid,))
            _audit(db, "stationery_item_deleted", {"id": iid, "name": it["name"]})
            msg = "Deleted: %s (it had no moves)." % it["name"]
        else:
            abort(400)
        db.commit()
    except ValueError as e:
        db.rollback()
        msg = str(e)
    flash(msg)
    return redirect(url_for("s568_stock") + "#s568items")


def done_line(it, q, place, after):
    """S568 FIX1 (the mock-up's line): 'Ho gaya — A4 sheets 2 pack, Lab ko. Stock mein ab 10.'"""
    return "Done — %s %s %s to %s. In stock now: %s." % (it["name"], _plain(q), it["unit"] or "", PLACE_WORD.get(place, place), _plain(after))


def issue_page():
    db = AR.get_db()
    ok = may_issue(db)
    if request.method == "POST":
        if not ok:
            return OFF_LINE, 403
        try:
            iid = int(request.form.get("item") or 0)
        except ValueError:
            iid = 0
        try:
            it, q, before = issue(db, iid, request.form.get("qty"), (request.form.get("place") or "").strip())
            db.commit()
            flash(done_line(it, q, (request.form.get("place") or "").strip(), stock_of(db, it["id"])))      # S568 FIX1
        except ValueError as e:
            db.rollback()
            flash(str(e) + " Nothing was saved.")
        return redirect(url_for("s568_issue", one=1) if (request.form.get("one") == "1" and many_on(db)) else url_for("s568_issue"))
    many = many_on(db)                                               # S585: absent = OFF
    one = many and request.args.get("one") == "1"
    flow = AR._flow("Stationery diya", url_for("s568_stock") if _role() == "owner" else url_for("dashboard"))
    if many and not one:
        return many_page(db, ok, flow)
    return AR.page(DIYA_TPL, ok=ok, off=OFF_LINE, items=item_rows(db, active_only=True), places=ONE_PLACES, one=one, flow=flow)


# S789 fold: the first many_page(), bound once under the name the layer after it calls
def _s1356_many_page_old(db, ok, flow):
    """S585: the many-items screen -- every active item with its shelf stock (one stock_book read)."""
    items = item_rows(db, active_only=True)
    book = stock_book(db) if ok else {}
    rows = [{"id": i["id"], "name": i["name"], "unit": i["unit"], "stock": book.get(i["id"], {"stock": 0.0})["stock"]} for i in items]
    return AR.page(MANY_TPL, ok=ok, off=OFF_LINE, rows=rows, items=items, places=PLACES, q=lambda x: _plain(x) if x is not None else "—",
                   flow=flow)


def count_post():
    db = AR.get_db()
    back = "s568_issue" if (request.form.get("back") == "diya" or _role() != "owner") else "s568_stock"
    if not may_issue(db):
        return OFF_LINE, 403
    got = {}
    bad = []
    for k, v in request.form.items():
        if k.startswith("c") and k[1:].isdigit() and str(v).strip():
            n = _num(v)
            if n is None or n < 0:
                bad.append(v)
            else:
                got[int(k[1:])] = n
    if bad:
        flash(("The count “%s” is not a number. Nothing was saved." if back == "s568_stock" else "The count “%s” is not a number. Nothing was saved.") % str(bad[0])[:20])
        return redirect(url_for(back))
    res = count(db, got)
    db.commit()
    if back == "s568_stock":
        flash("Count saved for %d item%s." % (len(res), "" if len(res) == 1 else "s") if res else "Nothing typed — nothing saved.")
    else:
        flash("Count saved for %d item%s." % (len(res), "" if len(res) == 1 else "s") if res else "Nothing typed — nothing saved.")
    return redirect(url_for(back))


def done_many(done, place):
    """S585: 'Save ho gaya ✓ — Register 192 pages 2 piece, Small notebook (copy) 1 piece → Lab'."""
    return "Saved ✓ — %s → %s" % (", ".join("%s %s %s" % (it["name"], _plain(q), it["unit"] or "") for it, q in done).replace("  ", " "),
                                        PLACE_WORD.get(place, place))


def many_post():
    """S585 (R1 C7): the many-items screen's ONE Save -- one issue per item with a number, through issue(), then ONE commit (all or
    none). Refused while stationery.many is OFF; a place and at least one number are needed (the server checks, not the grey button)."""
    db = AR.get_db()
    if not may_issue(db):
        return OFF_LINE, 403
    back = url_for("s568_issue")
    if not many_on(db):
        flash("This screen is off for now. Nothing was saved.")
        return redirect(back)
    place = (request.form.get("place") or "").strip()
    act = item_rows(db, active_only=True)
    got, bad = {}, []
    for k, v in request.form.items():
        if k.startswith("q") and k[1:].isdigit() and str(v).strip():
            n = _num(v)
            if n is None or n < 0:
                bad.append(v)
            elif n > 0:
                got[int(k[1:])] = n
    if bad:
        flash("“%s” is not a number. Nothing was saved." % str(bad[0])[:20])
        return redirect(back)
    if place not in PLACE_WORD:
        flash("Pick who it was given to. Nothing was saved.")
        return redirect(back)
    if not got:
        flash("Nothing picked — nothing saved.")
        return redirect(back)
    order = [i["id"] for i in act] + sorted(k for k in got if k not in {i["id"] for i in act})
    done = []
    try:
        for iid in order:
            if iid in got:
                it, q, _before = issue(db, iid, got[iid], place)
                done.append((it, q))
        db.commit()
    except (ValueError, sqlite3.Error) as e:
        db.rollback()
        flash("%s Nothing was saved." % (str(e) if isinstance(e, ValueError) else "The database refused."))
        return redirect(back)
    flash(done_many(done, place))
    return redirect(back)


def many_switch():
    """S585 (R1 C1): the owner's ON / OFF for the many-items screen -- the shape of sorting_desk.switch()."""
    on = request.form.get("on") or ""
    if on not in ("0", "1"):
        abort(400)
    db = AR.get_db()
    old = _setting(db, MANY_SWITCH, "off")
    db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (MANY_SWITCH, "on" if on == "1" else "off"))
    _audit(db, "stationery_many_switch", {"from": old, "to": "on" if on == "1" else "off"})
    db.commit()
    flash("Many items on one screen: %s. Stationery diya now shows %s." % (("ON", "every item on one screen") if on == "1" else ("OFF", "the one-item screen")))
    return redirect(url_for("s568_stock"))


def void_post():
    """S585 s3.3: the owner voids one issue line -- kept (voided_at / voided_by), struck through, out of the stock. A line made before
    the item's latest count changes nothing: the count stands."""
    db = AR.get_db()
    back = url_for("s568_stock") + "#s585issues"
    try:
        mid = int(request.form.get("id") or 0)
    except ValueError:
        mid = 0
    r = db.execute("SELECT * FROM stationery_move WHERE id=?", (mid,)).fetchone()
    if r is None:
        flash("That issue is not on the list — nothing changed.")
        return redirect(back)
    if r["voided_at"]:
        flash("That issue was already voided — nothing changed.")
        return redirect(back)
    it = next((i for i in item_rows(db) if i["id"] == r["item_id"]), None) or {"name": "?", "unit": ""}
    lc = db.execute("SELECT MAX(ts) FROM stationery_count WHERE item_id=?", (r["item_id"],)).fetchone()[0]
    pre = lc is not None and r["ts"] <= lc
    db.execute("UPDATE stationery_move SET voided_at=?, voided_by=? WHERE id=? AND voided_at=''", (_now(), _who(), mid))
    _audit(db, "stationery_issue_voided", {"id": mid, "item": r["item_id"], "qty": r["qty"], "place": r["place"], "day": r["day"],
                                           "before_count": pre, "sheet": (r["by_whom"] or "") == HISTORY_BY})
    db.commit()
    msg = "Voided: %s %s %s to %s." % (it["name"], _plain(r["qty"]), it["unit"] or "", PLACE_WORD.get(r["place"], r["place"]))
    if pre:
        msg += " It was made before the latest count, so the stock does not change — the count stands."
    else:
        msg += " In stock now: %s %s." % (_plain(stock_of(db, r["item_id"])), it["unit"] or "")
    flash(msg.replace("  ", " "))
    return redirect(back)


def history_step(db_path, plan=None, who=HISTORY_BY, key=HISTORY_KEY, shift=-1.0, out=print):
    """S585 s3.4 (R1 C4): the installer's data step -- Shavez's sheet, once. ONE transaction (BEGIN IMMEDIATE) with its done-key,
    checked first; items by their EXACT names among the ACTIVE items; each line 1 s before its item's OPENING count (day = that count's
    day), stock_before NULL, by_whom 'history (Shavez sheet)'; an absent item, or one with no opening count, is skipped with one line;
    the stock figures are read before and after inside the transaction -- any difference rolls everything back. Returns 0 / 1."""
    plan = HISTORY if plan is None else plan
    con = sqlite3.connect(db_path, timeout=30)
    con.row_factory = sqlite3.Row
    con.isolation_level = None
    try:
        con.execute("BEGIN IMMEDIATE")
        if _setting(con, key, None) is not None:
            out("history: already done (%s is set) -- nothing written" % key)
            con.execute("ROLLBACK")
            return 0
        items = item_rows(con, active_only=True)
        allit = {i["id"]: i for i in item_rows(con)}
        before = stock_book(con)
        at = _now()
        wrote = 0
        for name, qty, place, what in plan:
            it = next((i for i in items if i["name"] == name), None)
            if it is None:
                out("history: skipped -- no active item named '%s' (%s to %s, %s)" % (name, _plain(qty), PLACE_WORD.get(place, place), what))
                continue
            oc = con.execute("SELECT * FROM stationery_count WHERE item_id=? AND opening=1 ORDER BY ts, id LIMIT 1", (it["id"],)).fetchone()
            if oc is None:
                out("history: skipped -- '%s' has no opening count yet (%s to %s, %s)" % (name, _plain(qty), PLACE_WORD.get(place, place), what))
                continue
            if con.execute("SELECT 1 FROM stationery_move WHERE item_id=? AND place=? AND qty=? AND by_whom=? LIMIT 1",
                           (it["id"], place, float(qty), who)).fetchone():
                out("history: already there -- %s %s to %s" % (name, _plain(qty), PLACE_WORD.get(place, place)))
                continue
            con.execute("INSERT INTO stationery_move(item_id, qty, place, day, ts, stock_before, by_whom, at) VALUES(?,?,?,?,?,NULL,?,?)",
                        (it["id"], float(qty), place, oc["day"], float(oc["ts"]) + shift, who, at))
            wrote += 1
            out("history: wrote %s %s %s -> %s (%s); day %s, 1 s before its opening count" % (name, _plain(qty), it["unit"] or "",
                                                                                         PLACE_WORD.get(place, place), what, oc["day"]))
        after = stock_book(con)
        moved = sorted(i for i in set(before) | set(after)
                       if abs(before.get(i, {"stock": 0.0})["stock"] - after.get(i, {"stock": 0.0})["stock"]) > 1e-9)
        for i in sorted(before, key=lambda k: (allit.get(k) or {}).get("name", "").lower()):
            if before[i].get("counted"):
                out("stock: %s -- before %s, after %s" % ((allit.get(i) or {}).get("name", "?"), _plain(before[i]["stock"]),
                                                          _plain(after.get(i, {"stock": 0.0})["stock"])))
        if moved:
            con.execute("ROLLBACK")
            out("history: REFUSED -- a stock figure changed (%s); rolled back, nothing written" % ", ".join((allit.get(i) or {}).get("name", "?") for i in moved))
            return 1
        con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (key, "%d rows %s" % (wrote, at)))
        try:
            con.execute("INSERT INTO desk_audit(at, who, action, detail) VALUES(?,?,?,?)",
                        (at, who, "stationery_history_s585", json.dumps({"rows": wrote}, ensure_ascii=False)))
        except sqlite3.Error:
            pass
        con.execute("COMMIT")
        out("history: %d row(s) written; %s set; the stock figures before = after (%d counted items)" % (wrote, key, len([i for i in before if before[i].get("counted")])))
        return 0
    except Exception:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise
    finally:
        con.close()


def history_void(db_path, who="undo S585", out=print):
    """S585: the data step's undo -- Shavez's lines VOIDED (marked, never deleted); the key stays, so a re-install writes nothing."""
    con = sqlite3.connect(db_path, timeout=30)
    try:
        n = con.execute("UPDATE stationery_move SET voided_at=?, voided_by=? WHERE by_whom=? AND voided_at=''", (_now(), who, HISTORY_BY)).rowcount
        try:
            con.execute("INSERT INTO desk_audit(at, who, action, detail) VALUES(?,?,?,?)", (_now(), who, "stationery_history_voided", json.dumps({"rows": n})))
        except sqlite3.Error:
            pass
        con.commit()
    finally:
        con.close()
    out("history: %d line(s) of Shavez's sheet voided (kept, struck through)" % n)
    return 0


def menu_items(role):
    """For the scan app's one menu (asset_register._s559_items): the owner's Stationery page; a manager's Stationery diya
    while the switch is ON. Nothing for anyone else."""
    try:
        if role == "owner":
            return [("s568_stock", "Stationery", url_for("s568_stock"))]
        if role == "manager":
            out = menu_items_s674(role, AR.get_db())                     # S674
            if issue_on(AR.get_db()):
                out.append(("s568_issue", "Stationery diya", url_for("s568_issue")))
            return out
    except Exception:                                                # noqa: BLE001
        pass
    return []


# ---------------------------------------------------------------------------------------------- S674: the Variety flow (D797)
# The owner, 28-Oct-2026, on the mock-up S355_STATIONERY_FLOW_MOCKUP (his 'build', 09:31 IST): Variety supplies stationery to
# the clinic AND NK Pathology on jumbled challans, billed about once a year. So:
#   1  every challan of a listed supplier lands on his Stationery page (the desk is skipped), and is sorted there LINE BY LINE:
#      the product typed, picked from the list, or added in the same box; each line FOR the clinic or FOR NK;
#   2  a clinic line feeds the clinic stock book as before; an NK line goes to the NK ledger on the same page -- never the
#      clinic's stock (stationery_line.side);
#   3  the Variety account: every line, with its state -- unbilled / on statement / billed / paid; a line is paid once, ever;
#   4  a monthly statement made by one tap, challan-wise in the supplier's own challan numbers, each 'bill to: Clinic' or
#      'bill to: NK Pathology', a mixed challan naming which products go where; copied, sent on WhatsApp or printed; the
#      supplier bills against it; their bill or estimate is scanned, joined to the statement, the rates typed on; then paid.
# Shavez (a manager) sorts on /stationery/sort while the desk switch (desk.on) is ON -- Roman Hinglish, no rate. The rest is
# the owner's. NOT here: the NK share into NK's accounts (the finance app), a lab stock book (the NK Pathology project).
S674 = "S674"
SUPPLIERS_KEY = "stationery.suppliers"        # the supplier keys (clinic_papers._supplier_key) whose every paper lands here; '|' apart
STMT_LAST = "S735"                     # S735_STMT_LAST_MONTH: the page offers the month just ended first
PICK_S741 = "S741"                     # S741_STATIONERY_PRODUCT_PICK (F-1160): the product and unit boxes a searchable list
PICK_S743 = "S743"                     # S743_STATIONERY_PICK_ALL: a name not on the list still lists every product to pick
STMT_S746 = "S746"                     # S746_STMT_TWO_BILLS (D845 (4)): a statement holds two bills, Clinic and NK, each paid on its own
FLOOR_KEY = "stationery.suppliers_from"       # the day the first supplier was listed: papers scanned from that day sort here, older ones stay as they are
SIDES = (("clinic", "Clinic"), ("nk", "NK Pathology"))
SIDE_WORD = dict(SIDES)
DDL_S674 = (
    "CREATE TABLE IF NOT EXISTS stationery_stmt(id INTEGER PRIMARY KEY, supplier TEXT NOT NULL DEFAULT '', ym TEXT NOT NULL, "
    "made_at TEXT NOT NULL, made_by TEXT, sent_at TEXT NOT NULL DEFAULT '', bill_id INTEGER, bill_created_at TEXT NOT NULL DEFAULT '', "
    "billed_at TEXT NOT NULL DEFAULT '', paid_at TEXT NOT NULL DEFAULT '', paid_ref TEXT NOT NULL DEFAULT '', text TEXT NOT NULL DEFAULT '', "
    "voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '')",
)
ADD_COLS_S674 = (("stationery_line", "side", "TEXT NOT NULL DEFAULT 'clinic'"), ("stationery_line", "stmt_id", "INTEGER"),
                 ("stationery_stmt", "nk_bill_id", "INTEGER"), ("stationery_stmt", "nk_bill_created_at", "TEXT NOT NULL DEFAULT ''"),      # S746
                 ("stationery_stmt", "nk_billed_at", "TEXT NOT NULL DEFAULT ''"), ("stationery_stmt", "nk_paid_at", "TEXT NOT NULL DEFAULT ''"),
                 ("stationery_stmt", "nk_paid_ref", "TEXT NOT NULL DEFAULT ''"))


def ensure_s674(db):
    """Additive and idempotent, after S568's ensure: the statement table; two columns on a stationery_line made before them."""
    for d in DDL_S674:
        try:
            db.execute(d)
        except sqlite3.OperationalError as ex:
            if "already exists" not in str(ex).lower():
                raise
    for t, c, spec in ADD_COLS_S674:
        have = {r[1] for r in db.execute("PRAGMA table_info(%s)" % t)}
        if have and c not in have:
            try:
                db.execute("ALTER TABLE %s ADD COLUMN %s %s" % (t, c, spec))
            except sqlite3.OperationalError as ex:
                if "duplicate column" not in str(ex).lower():
                    raise


def _skey(v):
    try:
        return _desk_mod()._key(v)
    except Exception:                                                # noqa: BLE001
        w = [x for x in re.sub(r"[^a-z0-9 ]", " ", (v or "").lower().replace("-", "").replace(".", "")).split()
             if x not in ("the", "ms", "m", "s", "pvt", "ltd", "p", "co", "and", "&")]
        return " ".join(w[:2])


def suppliers(db):
    """The listed suppliers' keys, in the order the owner added them."""
    return [k for k in (_setting(db, SUPPLIERS_KEY, "") or "").split("|") if k.strip()]


def is_listed(db, vendor):
    return bool(vendor) and _skey(vendor) in suppliers(db)


def _desk_mod():
    try:
        return AR._s559_desk_mod()
    except Exception:                                                # noqa: BLE001
        return None


def _reading_of(db, bid):
    sd = _desk_mod()
    if sd is None:
        return None
    try:
        return sd.reading(db, bid)
    except Exception:                                                # noqa: BLE001
        return None


def floor_day(db):
    return (_setting(db, FLOOR_KEY, "") or "").strip()[:10]


def listed_papers(db, keys=None, goods=False, since=None):
    """Every live paper of the listed suppliers: not a second scan, not set aside, not a page, never the pharmacy lane. goods=True:
    challans only (and a paper with no kind read) -- their bills and estimates are JOINED to a statement, never sorted. since: only
    papers scanned on or after that day. Newest first."""
    keys = suppliers(db) if keys is None else keys
    if not keys:
        return []
    out = []
    kinds = "('', 'challan')" if goods else "('', 'challan', 'estimate', 'bill')"
    try:
        rows = db.execute("SELECT * FROM bills b WHERE b.vendor IS NOT NULL AND b.vendor<>'' AND b.dup_of IS NULL AND b.status<>'rejected' "
                          "AND b.page_of IS NULL AND COALESCE(b.lane,'clinic')<>'pharmacy' AND COALESCE(b.doc_kind,'') IN " + kinds +
                          (" AND substr(COALESCE(b.created_at,''),1,10)>=?" if since else "") + " ORDER BY b.id DESC LIMIT 2000",
                          ((since,) if since else ())).fetchall()
    except sqlite3.Error:
        return []
    for b in rows:
        if _skey(b["vendor"]) in keys:
            out.append(b)
    return out


def is_goods(b):
    return (b["doc_kind"] or "") in ("", "challan")


LEFT_KEY = "stationery.left"                   # the papers the owner left as they are (ids, '|' apart): never offered to sort again


def left_ids(db):
    return {int(x) for x in (_setting(db, LEFT_KEY, "") or "").split("|") if x.strip().isdigit()}


def _live_lines(db, b):
    return saved_lines(db, b)


def to_sort(db):
    """The listed suppliers' papers with no sorted line yet, each with its read lines (name, qty, unit, rate) and a pre-match."""
    items = item_rows(db, active_only=True)
    out = []
    left = left_ids(db)
    if not floor_day(db):
        return []                                                    # no start day set: nothing is offered (never the whole history)
    for b in listed_papers(db, goods=True, since=floor_day(db)):
        if _live_lines(db, b) or b["id"] in left:
            continue
        if (b["subgroup"] or "") and (b["lane"] or "clinic") == "clinic" and (b["subgroup"] or "") != "stationery":
            continue                                                 # a person sorted it into another group on the desk: left as it is
        rd = _reading_of(db, b["id"])
        rl = read_lines(db, b, rd)
        lines = []
        for k, r in enumerate(rl, 1):
            sg = prematch(r["name"], items)
            lines.append({"no": k, "read": r["name"], "name": (sg["name"] if sg else r["name"]), "qty": _plain(r["qty"]) if r["qty"] is not None else "",
                          "unit": (sg["unit"] if sg else (r["unit"] or "")), "rate": r["rate"], "sug": bool(sg), "side": ""})
        if not lines:
            lines.append({"no": 1, "read": "", "name": "", "qty": "", "unit": "", "rate": None, "sug": False, "side": ""})
        out.append({"b": b, "stamp": _stamp_of(b), "lines": lines, "noread": not rl, "leave": True,
                    "lane_note": ("lane read as %s — check" % AR.LANE_WORD.get(b["lane"] or "clinic", b["lane"])) if (b["lane"] or "clinic") not in ("clinic",) else ""})
    return out


def _stamp_of(b):
    return (b["stamp_no"] or "").strip() or ("#%d" % b["id"])


def sorted_paper(db, b):
    """A sorted paper's lines for the editor (Change): its live lines with their side; refused for change when any is on a statement."""
    ls = _live_lines(db, b)
    lines = [{"no": l["line_no"], "read": "", "name": l["name"], "qty": _plain(l["qty"]) if l["qty"] is not None else "", "unit": l["unit"],
              "rate": l["rate"], "sug": False, "side": (l["side"] if "side" in l.keys() else "clinic"), "ns": bool(l["not_stock"])} for l in ls]
    return {"b": b, "stamp": _stamp_of(b), "lines": lines, "noread": False, "lane_note": "",
            "locked": any((l["stmt_id"] if "stmt_id" in l.keys() else None) for l in ls)}


# S789 fold: the first resolve_product(), bound once under the name the layer after it calls
def _s1371_resolve_old(db, name, unit, who, paper):
    """The product box: the typed text is an item on the list (by name, normalised) -- else a new item, added now. Returns (id, made)."""
    name = re.sub(r"\s+", " ", str(name or "")).strip()[:120]
    if not name:
        return None, False
    k = norm(name)
    for it in item_rows(db):
        if norm(it["name"]) == k:
            if not it["active"]:
                db.execute("UPDATE stationery_item SET active=1 WHERE id=?", (it["id"],))
                _audit(db, "stationery_item_restored", {"id": it["id"], "via": "sort"})
                try:
                    flash("%s was retired — back on the list." % it["name"])
                except Exception:                                    # noqa: BLE001
                    pass
            return it["id"], False
    return add_item(db, name, unit or "piece", None, None, who, paper)


def sort_save(db, b, form, who=None, owner=True):
    """One Save of a listed paper's lines from the Stationery page (the owner) or Shavez's sort screen. Each line k: n<k> the product
    (typed, picked or new), q<k>, u<k>, f<k> = clinic / nk / '' (waits), r<k> the rate (the owner's screen only), ns<k> = not goods.
    Then the paper is PLACED by its lines: any clinic line -> the clinic lane, Stationery & packaging (mixed when NK lines too);
    only NK lines -> the NK Pathology lane. Audited as the desk audits (relane / subgroup / desk_saved), so the desk's list and
    the supplier-history rule see a person's sorting. No commit; refusals raise ValueError."""
    who = _who() if who is None else who
    W = (lambda en, hi: en)                                          # S1649 (F-2453): English for every login
    if not is_goods(b):
        raise ValueError(W("%s is their %s — it is joined to a statement, never sorted." % (_stamp_of(b), b["doc_kind"]),
                           "%s unka %s hai — yeh sort nahi hota." % (_stamp_of(b), b["doc_kind"])))
    lines, k, made, newn = [], 0, 0, []
    for k in range(1, 61):
        if ("n%d" % k) not in form and ("f%d" % k) not in form:
            continue
        side = (form.get("f%d" % k) or "").strip()
        name = re.sub(r"\s+", " ", form.get("n%d" % k) or "").strip()[:120]
        if side not in ("clinic", "nk"):
            continue                                                 # a line left alone waits; never blocks the Save
        if form.get("ns%d" % k):
            lines.append({"no": k, "name": name, "qty": _num(form.get("q%d" % k)), "unit": (form.get("u%d" % k) or "").strip()[:30],
                          "rate": _num(form.get("r%d" % k)) if owner else None, "item": "ns", "side": side})
            continue
        if not name:
            raise ValueError(W("Line %d: type or pick the product." % k, "Line %d: saamaan likhein ya chunein." % k))
        q = _num(form.get("q%d" % k))
        if q is None or q <= 0:
            raise ValueError(W("Line %d (%s): type the quantity." % (k, name), "Line %d (%s): kitna, likhein." % (k, name)))
        unit = (form.get("u%d" % k) or "").strip()[:30]
        iid, mk = resolve_product(db, name, unit, who, b)
        made += 1 if mk else 0
        if mk:
            newn.append(name)                                        # S1649 (A7): named in the answer
        lines.append({"no": k, "name": name, "qty": q, "unit": unit, "rate": (_num(form.get("r%d" % k)) if owner else None), "item": str(iid), "side": side})
    if not lines:
        raise ValueError(W("Nothing chosen — pick Clinic or NK on at least one line.", "Kuch nahi chuna — kam se kam ek line par Clinic ya NK chunein."))
    sides = {l["side"] for l in lines if l["item"] != "ns"}
    _place(db, b, sides, who)                                        # the paper goes where its lines go, BEFORE the lines are counted
    b = db.execute("SELECT * FROM bills WHERE id=?", (b["id"],)).fetchone()
    msgs = save_lines(db, b, lines, who)
    pd = (b["bill_date"] or "").strip()[:10]
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", pd):                     # the line's day is the paper's own date when it has one (the account,
        db.execute("UPDATE stationery_line SET day=? WHERE bill_id=? AND bill_created_at=? AND voided_at=''", (pd, b["id"], b["created_at"] or ""))    # the statement's month)
    return msgs + (["%d new product%s on the list: %s — check %s." % (made, "" if made == 1 else "s", ", ".join("“%s”" % x for x in newn), "it" if made == 1 else "them")] if made else [])


def _place(db, b, sides, who):
    """The paper goes where its lines went. Clinic lines: the clinic lane, Stationery & packaging; mixed marked when NK lines too.
    Only NK lines: the NK Pathology lane. Audited like the desk; desk_saved so the desk's list lets it go."""
    bid = b["id"]
    status0 = b["status"]
    to_lane = "clinic" if "clinic" in sides else ("lab_purchase" if "nk" in sides else None)
    if to_lane is None:
        return
    frm = b["lane"] or "clinic"
    if to_lane != frm:
        kind, status = AR._lane_kind_status(to_lane)
        if to_lane != "clinic" and (b["doc_kind"] or "") == "challan":
            kind = "Challan"
        db.execute("UPDATE bills SET lane=?, kind=?, status=? WHERE id=?", (to_lane, kind, status, bid))
        AR._audit_bill(db, bid, "relane", {"from": frm, "to": to_lane, "status_from": status0, "via": "stationery"})
    if to_lane == "clinic":
        sg = b["subgroup"] or ""
        if sg and sg != "stationery" and frm == "clinic":
            raise ValueError("%s was sorted into another group on the desk (%s) — move it there first, or leave it." % (_stamp_of(b), sg))
        if sg != "stationery":
            db.execute("UPDATE bills SET subgroup='stationery' WHERE id=?", (bid,))
            AR._audit_bill(db, bid, "subgroup", {"from": sg, "to": "stationery", "status_from": status0, "via": "stationery"})
        if "mixed" in _cols(db):
            want = 1 if "nk" in sides else 0
            if int(b["mixed"] or 0) != want:
                db.execute("UPDATE bills SET mixed=? WHERE id=?", (want, bid))
                AR._audit_bill(db, bid, "mixed", {"from": int(b["mixed"] or 0), "to": want, "via": "stationery"})
    AR._audit_bill(db, bid, "desk_saved", {"via": "stationery", "sides": sorted(sides)})


# ---- the ledgers and the account
def _ym_of_line(l):
    return (l["day"] or "")[:7]


def account_rows(db, keys=None):
    """Every live line of the listed suppliers' papers (both sides), with its paper and its state."""
    keys = suppliers(db) if keys is None else keys
    if not keys:
        return []
    try:
        rows = [dict(r) for r in db.execute("SELECT l.*, b.stamp_no AS stamp, b.vendor AS vendor, b.doc_kind AS dk, b.bill_no AS bill_no, "
                                            "b.bill_date AS bill_date, b.lane AS lane, b.id AS bid " + _JOIN +
                                            " WHERE l.voided_at='' AND l.not_stock=0 AND b.dup_of IS NULL AND b.status<>'rejected' ORDER BY l.day, l.bill_id, l.line_no, l.id")]
    except sqlite3.Error:
        return []
    stmts = {s["id"]: s for s in stmt_rows(db)}
    out = []
    for l in rows:
        if _skey(l["vendor"]) not in keys:
            continue
        s = stmts.get(l.get("stmt_id"))
        if s is None or s["voided_at"]:
            st = "unbilled"
        elif (s.get("nk_paid_at") if (l.get("side") or "clinic") == "nk" else s["paid_at"]):      # S746: each line by its own side's bill
            st = "paid"
        elif (s.get("nk_bill_id") if (l.get("side") or "clinic") == "nk" else s["bill_id"]):
            st = "billed"
        else:
            st = "on statement"
        l["state"] = st
        l["stmt"] = s
        _nk = (l.get("side") or "clinic") == "nk"                   # S746: a line reads its own side's bill and payment
        l["s_bill_stamp"] = ((s.get("nk_bill_stamp") if _nk else s.get("bill_stamp")) or "") if s else ""
        l["s_bill_dk"] = ((s.get("nk_bill_dk") if _nk else s.get("bill_dk")) or "") if s else ""
        l["s_paid_at"] = ((s.get("nk_paid_at") if _nk else s.get("paid_at")) or "") if s else ""
        l["amount"] = (l["qty"] or 0) * l["rate"] if (l["rate"] is not None and l["qty"] is not None) else None
        l["side"] = l.get("side") or "clinic"
        l["stamp"] = (l["stamp"] or "").strip() or ("#%d" % l["bill_id"])
        out.append(l)
    return out


def nk_rows(db):
    return [l for l in account_rows(db) if l["side"] == "nk"]


def account_view(db, ym=None, product=None, state=None):
    rows = account_rows(db)
    unpaid = [l for l in rows if l["state"] in ("unbilled", "on statement", "billed")]
    yr = datetime.date.today().strftime("%Y")                         # paid_at is written by the real clock
    paid = [l for l in rows if l["state"] == "paid" and (l.get("s_paid_at") or "")[:4] == yr]      # S746: its own side's payment

    def tot(ls):
        a = sum(l["amount"] for l in ls if l["amount"] is not None)
        n = len([l for l in ls if l["amount"] is None])
        return a, n
    box = {"unpaid_clinic": tot([l for l in unpaid if l["side"] == "clinic"]), "unpaid_nk": tot([l for l in unpaid if l["side"] == "nk"]),
           "oldest": min((l["day"] for l in unpaid), default=""),
           "paid_est": tot([l for l in paid if (l.get("s_bill_dk") or "") == "estimate"])[0],
           "paid_bill": tot([l for l in paid if (l.get("s_bill_dk") or "") != "estimate"])[0],
           "paid_clinic": tot([l for l in paid if l["side"] == "clinic"])[0], "paid_nk": tot([l for l in paid if l["side"] == "nk"])[0]}
    if box["oldest"]:
        box["oldest_days"] = max(0, (_today() - datetime.date.fromisoformat(box["oldest"])).days)
    shown = [l for l in rows if (not ym or _ym_of_line(l) == ym) and (not product or str(l["item_id"]) == str(product)) and (not state or l["state"] == state)]
    months = sorted({_ym_of_line(l) for l in rows}, reverse=True)
    prods = sorted({(l["item_id"], l["name"]) for l in rows if l["item_id"]}, key=lambda x: x[1].lower())
    return {"rows": list(reversed(shown)), "box": box, "months": months, "prods": prods, "n": len(rows)}


# ---- the statements
def stmt_rows(db, live=True):
    try:
        rows = [dict(r) for r in db.execute("SELECT * FROM stationery_stmt ORDER BY id")]
    except sqlite3.Error:
        return []
    out = []
    for s in rows:
        if live and s["voided_at"]:
            continue
        s["bill_dk"], s["bill_stamp"] = "", ""
        if s["bill_id"]:
            try:
                b = db.execute("SELECT stamp_no, doc_kind FROM bills WHERE id=?", (s["bill_id"],)).fetchone()
                if b:
                    s["bill_dk"], s["bill_stamp"] = (b["doc_kind"] or ""), ((b["stamp_no"] or "").strip() or ("#%d" % s["bill_id"]))
            except sqlite3.Error:
                pass
        for k in ("nk_bill_created_at", "nk_billed_at", "nk_paid_at", "nk_paid_ref"):      # S746: a database the columns have not reached
            s.setdefault(k, "")
        s.setdefault("nk_bill_id", None)
        s["nk_bill_dk"], s["nk_bill_stamp"] = "", ""
        if s["nk_bill_id"]:
            try:
                b = db.execute("SELECT stamp_no, doc_kind FROM bills WHERE id=?", (s["nk_bill_id"],)).fetchone()
                if b:
                    s["nk_bill_dk"], s["nk_bill_stamp"] = (b["doc_kind"] or ""), ((b["stamp_no"] or "").strip() or ("#%d" % s["nk_bill_id"]))
            except sqlite3.Error:
                pass
        try:                                                         # S746: which sides the statement holds
            s["sides"] = sorted({(r[0] or "clinic") for r in db.execute(
                "SELECT DISTINCT side FROM stationery_line WHERE stmt_id=? AND voided_at=''", (s["id"],))})
        except sqlite3.Error:
            s["sides"] = ["clinic"]
        s["clinic_state"] = "paid" if s["paid_at"] else ("billed" if s["bill_id"] else "on statement")
        s["nk_state"] = "paid" if s["nk_paid_at"] else ("billed" if s["nk_bill_id"] else "on statement")
        parts = [s[x + "_state"] for x in ("clinic", "nk") if x in s["sides"]]
        if parts and all(p == "paid" for p in parts):
            s["state"] = "paid"
        elif parts and all(p in ("billed", "paid") for p in parts):
            s["state"] = "billed"
        elif any(p in ("billed", "paid") for p in parts):
            s["state"] = "part billed"
        else:
            s["state"] = "sent" if s["sent_at"] else "made"
        out.append(s)
    return out


def _prev_ym(ym):                                                    # S735: the month just ended
    y, m = int(ym[:4]), int(ym[5:7])
    return "%04d-%02d" % ((y, m - 1) if m > 1 else (y - 1, 12))


def _end_of(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    return (datetime.date(y + (m // 12), (m % 12) + 1, 1) - datetime.timedelta(days=1)).isoformat()


def stmt_lines_for(db, ym, key):
    """The lines a statement for this month would carry: every unbilled line of that supplier up to the month's end (an older
    unbilled line comes too, named older), grouped by paper in date order."""
    end = _end_of(ym)
    return [l for l in account_rows(db, [key]) if l["state"] == "unbilled" and (l["day"] or "")[:10] <= end]


def _group_by_paper(lines):
    papers = {}
    for l in lines:
        p = papers.setdefault(l["bill_id"], {"bid": l["bill_id"], "stamp": l["stamp"], "no": (l.get("bill_no") or "").strip(), "date": l.get("bill_date") or "",
                                             "day": l["day"], "dk": l.get("dk") or "", "lines": []})
        p["lines"].append(l)
    out = sorted(papers.values(), key=lambda p: (p["day"], p["bid"]))
    for p in out:
        sides = {l["side"] for l in p["lines"]}
        p["mixed"] = len(sides) > 1
        p["side"] = next(iter(sides)) if len(sides) == 1 else ""
    return out


def stmt_text(db, s, lines):
    """The statement as plain text -- challan-wise, in the supplier's own challan numbers; 'bill to' per challan, or per product
    on a mixed one; the quantity and a blank rate on every product."""
    sup = s["supplier"]
    vend = next((l["vendor"] for l in lines if l.get("vendor")), sup)
    out = ["Statement of stationery received — %s" % AR._month_label(s["ym"]),
           "Dr Manoj Agarwal Clinic and NK Pathology, Bareilly · from %s · challan-wise" % vend, ""]
    nc = nn = 0
    for p in _group_by_paper(lines):
        no = ("challan %s" % p["no"]) if p["no"] else p["stamp"]
        dt = _dmy(p["date"]) if p["date"] else _dmy(p["day"])
        older = " (earlier, not billed yet)" if (p["day"] or "")[:7] < s["ym"] else ""
        if p["mixed"]:
            out.append("%s · %s · MIXED — bill as marked%s" % (no, dt, older))
        else:
            out.append("%s · %s · bill to: %s%s" % (no, dt, SIDE_WORD[p["side"]], older))
        for l in p["lines"]:
            tag = (" — %s" % SIDE_WORD[l["side"]]) if p["mixed"] else ""
            out.append("    %s%s: %s %s · rate ____" % (l["name"], tag, _plain(l["qty"]), l["unit"] or ""))
            if l["side"] == "clinic":
                nc += 1
            else:
                nn += 1
    out.append("")
    out.append("%d challan%s · %d line%s · Clinic %d · NK Pathology %d" % (len(_group_by_paper(lines)), "" if len(_group_by_paper(lines)) == 1 else "s",
                                                                           nc + nn, "" if nc + nn == 1 else "s", nc, nn))
    out.append("Please bill the clinic and NK Pathology separately, as marked, against this statement.")
    return "\n".join(out)


def stmt_make(db, ym, key, who=None):
    """One tap: the statement for this month and supplier from its unbilled lines; refused when one already stands for that
    month and supplier, or when there is nothing to put on it. No commit."""
    who = _who() if who is None else who
    if any(s["ym"] == ym and s["supplier"] == key for s in stmt_rows(db)):
        raise ValueError("A statement for %s already stands — void it first to make it again." % AR._month_label(ym))
    lines = stmt_lines_for(db, ym, key)
    if not lines:
        raise ValueError("Nothing to put on a statement for %s — every sorted line is already on one." % AR._month_label(ym))
    cur = db.execute("INSERT INTO stationery_stmt(supplier, ym, made_at, made_by) VALUES(?,?,?,?)", (key, ym, _now(), who))
    sid = cur.lastrowid
    db.execute("UPDATE stationery_line SET stmt_id=? WHERE id IN (%s)" % ",".join("?" * len(lines)), [sid] + [l["id"] for l in lines])
    s = {"id": sid, "supplier": key, "ym": ym}
    txt = stmt_text(db, s, lines)
    db.execute("UPDATE stationery_stmt SET text=? WHERE id=?", (txt, sid))
    _audit(db, "stationery_stmt_made", {"id": sid, "ym": ym, "lines": len(lines)})
    return sid, len(lines)


def stmt_void(db, sid, who=None):
    """The statement withdrawn: its lines go back to unbilled; a billed or paid one is never voided."""
    s = next((x for x in stmt_rows(db) if x["id"] == sid), None)
    if s is None:
        raise ValueError("That statement is not there.")
    if s["bill_id"] or s["paid_at"] or s.get("nk_bill_id") or s.get("nk_paid_at"):      # S746: either bill
        raise ValueError("A billed or paid statement is kept — it is never voided.")
    db.execute("UPDATE stationery_stmt SET voided_at=?, voided_by=? WHERE id=?", (_now(), _who() if who is None else who, sid))
    db.execute("UPDATE stationery_line SET stmt_id=NULL WHERE stmt_id=?", (sid,))
    _audit(db, "stationery_stmt_voided", {"id": sid})


def stmt_join(db, sid, bill_id, rates, who=None, side="clinic"):
    """The supplier's bill or estimate (a scanned paper, theirs, not a challan) joined to the statement; the rates typed onto its
    lines; the lines go to billed. A paper already joined to a statement is refused.
    S746 (D845 (4); the owner 07:40 IST 07-Nov-2026: two bills, NK pays its own): side 'clinic' or 'nk' -- each side's own bill, its
    rates typed onto THAT side's lines only. NK's paper sits on the NK Pathology lane (this join moves it there, audited), so it goes
    into NK's accountants' pack by itself; the Clinic's bill is never one on the NK lane."""
    side = "nk" if side == "nk" else "clinic"
    pre = "nk_" if side == "nk" else ""
    s = next((x for x in stmt_rows(db) if x["id"] == sid), None)
    if s is None:
        raise ValueError("That statement is not there.")
    if s[pre + "paid_at"]:
        raise ValueError("%s's bill is paid — kept as it is." % SIDE_WORD[side])
    if s[pre + "bill_id"]:
        raise ValueError("%s's bill is already joined." % SIDE_WORD[side])
    if side not in s["sides"]:
        raise ValueError("This statement has no %s lines." % SIDE_WORD[side])
    b = db.execute("SELECT * FROM bills WHERE id=?", (bill_id,)).fetchone()
    if b is None or b["dup_of"] or b["status"] == "rejected":
        raise ValueError("Choose the supplier's scanned bill or estimate.")
    if (b["doc_kind"] or "bill") not in ("bill", "estimate"):
        raise ValueError("%s is a %s — join their bill or estimate, not a challan." % (_stamp_of(b), b["doc_kind"]))
    if _skey(b["vendor"]) != s["supplier"]:
        raise ValueError("%s is not this supplier's paper." % _stamp_of(b))
    if any(bill_id in (x["bill_id"], x.get("nk_bill_id")) for x in stmt_rows(db)):
        raise ValueError("%s is already joined to a statement." % _stamp_of(b))
    lane = b["lane"] or "clinic"
    if side == "clinic" and lane == "lab_purchase":
        raise ValueError("%s is on the NK Pathology lane — join it as NK Pathology's bill." % _stamp_of(b))
    if side == "nk" and lane != "lab_purchase":
        if b["status"] == "approved":
            raise ValueError("%s is accepted on the clinic lane — it cannot be NK Pathology's bill. Choose NK's own bill." % _stamp_of(b))
        kind, status = AR._lane_kind_status("lab_purchase")
        db.execute("UPDATE bills SET lane=?, kind=?, status=? WHERE id=?", ("lab_purchase", kind, status, bill_id))
        AR._audit_bill(db, bill_id, "relane", {"from": lane, "to": "lab_purchase", "status": status, "via": "Stationery: NK Pathology's bill (S746)"})
    n = 0
    for lid, rate in rates.items():
        if rate is None:
            continue
        cur = db.execute("UPDATE stationery_line SET rate=? WHERE id=? AND stmt_id=? AND COALESCE(side,'clinic')=?", (rate, lid, sid, side))
        n += cur.rowcount or 0
    db.execute("UPDATE stationery_stmt SET %sbill_id=?, %sbill_created_at=?, %sbilled_at=? WHERE id=?" % (pre, pre, pre),
               (bill_id, b["created_at"] or "", _now(), sid))
    _audit(db, "stationery_stmt_billed", {"id": sid, "bill": bill_id, "rates": n, "side": side})
    return n


def stmt_paid(db, sid, ref, who=None, side="clinic"):
    """S746: each side's bill is paid on its own (NK's by NK)."""
    side = "nk" if side == "nk" else "clinic"
    pre = "nk_" if side == "nk" else ""
    s = next((x for x in stmt_rows(db) if x["id"] == sid), None)
    if s is None:
        raise ValueError("That statement is not there.")
    if not s[pre + "bill_id"]:
        raise ValueError("Join %s's bill or estimate first — a payment is recorded against their paper." % SIDE_WORD[side])
    if s[pre + "paid_at"]:
        raise ValueError("Already marked paid.")
    db.execute("UPDATE stationery_stmt SET %spaid_at=?, %spaid_ref=? WHERE id=?" % (pre, pre), (_now(), re.sub(r"\s+", " ", ref or "").strip()[:120], sid))
    _audit(db, "stationery_stmt_paid", {"id": sid, "ref": (ref or "")[:120], "side": side})


def stmt_sent(db, sid):
    db.execute("UPDATE stationery_stmt SET sent_at=? WHERE id=? AND sent_at=''", (_now(), sid))
    _audit(db, "stationery_stmt_sent", {"id": sid})


def supplier_phone(db, key):
    """The supplier's phone from the vendors table (read only) as digits for a WhatsApp link; '' when none."""
    try:
        for r in db.execute("SELECT name, phone FROM vendors WHERE phone IS NOT NULL AND phone<>''"):
            if _skey(r["name"]) == key:
                d = re.sub(r"\D", "", r["phone"] or "")
                if len(d) == 10:
                    d = "91" + d
                return d if 11 <= len(d) <= 15 else ""
    except sqlite3.Error:
        pass
    return ""


def their_papers(db, key):
    """The supplier's bills and estimates not joined to a statement yet -- what 'Join their bill' offers."""
    used = {x for s in stmt_rows(db) for x in (s["bill_id"], s.get("nk_bill_id")) if x}      # S746: either side
    return [b for b in listed_papers(db, [key]) if (b["doc_kind"] or "bill") in ("bill", "estimate") and b["id"] not in used]


def flow_view(db, ym):
    """Everything the owner's Stationery page shows for the flow: the suppliers, to-sort, sorted this month, the NK ledger, the
    account and the statements."""
    keys = suppliers(db)
    ts = to_sort(db)
    acc = account_view(db, ym=request.args.get("aym") or "", product=request.args.get("aprod") or "", state=request.args.get("astate") or "")
    stmts = list(reversed(stmt_rows(db)))
    cur = next((s for s in stmts if s["supplier"] == (keys[0] if keys else "")), None)        # the newest statement, whatever its month
    cur_month = any(s["ym"] == ym and s["supplier"] == (keys[0] if keys else "") for s in stmts)
    pending = stmt_lines_for(db, ym, keys[0]) if keys else []
    prev = _prev_ym(ym)                                              # S735: last month first, while none stands for it
    prev_stands = any(s["ym"] == prev and s["supplier"] == (keys[0] if keys else "") for s in stmts)
    prev_pending = stmt_lines_for(db, prev, keys[0]) if (keys and not cur_month and not prev_stands) else []
    sorted_m = []
    for b in listed_papers(db):
        ls = _live_lines(db, b)
        if ls and (ls[0]["day"] or "")[:7] == ym:
            sorted_m.append({"b": b, "stamp": _stamp_of(b), "n": len(ls), "sides": sorted({(l["side"] if "side" in l.keys() else "clinic") for l in ls}),
                             "locked": any((l["stmt_id"] if "stmt_id" in l.keys() else None) for l in ls)})
    names = {}
    for b in listed_papers(db):
        names.setdefault(_skey(b["vendor"]), b["vendor"])
    return {"sups": keys, "names": names, "floor": floor_day(db), "to_sort": ts, "sorted": sorted_m, "nk": list(reversed(nk_rows(db))), "acc": acc, "stmts": stmts,
            "cur": cur, "cur_month": cur_month, "pending": pending, "prev": prev, "prev_first": bool(prev_pending), "prev_pending": prev_pending, "prev_pending_papers": _group_by_paper(prev_pending), "pending_papers": _group_by_paper(pending), "unsorted_n": sum(len([l for l in p["lines"]]) for p in ts),
            "phone": supplier_phone(db, keys[0]) if keys else "", "theirs": their_papers(db, keys[0]) if keys else [],
            "products": item_rows(db, active_only=True)}


# ---- the pages
SORT_CSS = """<style>
.s674 .ln{display:grid;grid-template-columns:minmax(200px,2fr) 70px 110px 150px 90px;gap:6px;align-items:start;padding:6px 0;border-bottom:1px solid #eee}
.s674 .ln.h{font-size:12px;color:#5e6a63;text-transform:uppercase;letter-spacing:.05em}
.s674 .read{font-size:12px;color:#5e6a63}
.s674 .seg{display:inline-flex;border:1px solid #ccc;border-radius:4px;overflow:hidden}
.s674 .seg label{margin:0;padding:3px 9px;font-size:13px;cursor:pointer}.s674 .seg input{display:none}
.s674 .seg input:checked+span{background:#8a4b12;color:#fff}.s674 .seg label.nk input:checked+span{background:#2b5c8a;color:#fff}
.s674 .seg span{display:block;padding:3px 9px;margin:-3px -9px}
.s674 .chal{background:#f7f5f0;padding:6px 8px;border-radius:4px;margin-top:10px;font-weight:600}
.s674 .pill{display:inline-block;font-size:12px;padding:1px 8px;border-radius:10px;white-space:nowrap}
.s674 .p-cl{background:#fbf1e6;color:#8a4b12}.s674 .p-nk{background:#e9f0f7;color:#2b5c8a}.s674 .p-ok{background:#e4f1ea;color:#1d6b45}.s674 .p-wn{background:#fff5d6;color:#9a6a00}.s674 .p-mu{background:#f1f1ee;color:#5e6a63;border:1px solid #ddd}
.s674 input,.s674 select{font-size:13px;padding:3px 6px}
.s674 pre{white-space:pre-wrap;font:13px/1.4 ui-monospace,Menlo,Consolas,monospace;background:#f7f5f0;border:1px dashed #ccc;padding:10px;border-radius:6px;max-width:560px}
@media(max-width:600px){.s674 .ln{grid-template-columns:1fr 1fr}.s674 .ln.h{display:none}}
.s746two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin-top:8px}.s746box{border:1px solid #d5dce3;border-radius:8px;padding:10px;display:flex;flex-direction:column;gap:4px;min-width:0}.s746box.nk{border-color:#9dbad6;background:#f5f9fd}@media(max-width:700px){.s746two{grid-template-columns:1fr}}
.pk741{position:relative;display:block;max-width:300px}.pk741.u{max-width:100px}.pk741 input{width:100%;box-sizing:border-box}
.dd741{position:absolute;left:0;right:0;top:100%;z-index:30;background:#fff;border:1px solid #b9c3cd;border-radius:6px;box-shadow:0 6px 18px rgba(20,30,40,.15);max-height:260px;overflow-y:auto;min-width:180px}
.o741{display:block;width:100%;text-align:left;font:inherit;font-size:14px;padding:9px 10px;border:0;border-bottom:1px solid #edf0f3;background:#fff;color:#1f2a36;cursor:pointer;min-height:40px}.o741:hover{background:#eaf2fa}.o741.nw{color:#5e6a63;cursor:default;font-size:13px}
</style>
<script>/* S741 (F-1160): the product and unit boxes -- a searchable list in place of the datalist */
(function(){var STAFF=location.pathname.indexOf("/stationery/sort")>=0;
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});}
function go(){var L={};Array.prototype.forEach.call(document.querySelectorAll("datalist#s674items,datalist#s568units"),function(d){
  L[d.id]=Array.prototype.map.call(d.options,function(o){return o.value;}).filter(function(v){return v;});});
 Array.prototype.forEach.call(document.querySelectorAll("form.s674 input[list=s674items],form.s674 input[list=s568units]"),function(inp){
  var id=inp.getAttribute("list"),opts=L[id]||[],prod=(id=="s674items");inp.removeAttribute("list");inp.setAttribute("autocomplete","off");inp.setAttribute("data-s741",id);
  var w=document.createElement("span");w.className="pk741"+(prod?"":" u");inp.parentNode.insertBefore(w,inp);w.appendChild(inp);
  var dd=document.createElement("div");dd.className="dd741";dd.style.display="none";w.appendChild(dd);
  function draw(){var v=inp.value.trim(),q=v.toLowerCase(),h="",n=0,exact=false;
   var M=opts.filter(function(o){var l=o.toLowerCase();if(l==q){exact=true;}return !q||l.indexOf(q)>=0;});
   M.sort(function(a,b){return (a.toLowerCase().indexOf(q)==0?0:1)-(b.toLowerCase().indexOf(q)==0?0:1)||a.localeCompare(b);});
   var near=!M.length&&!!q;if(near){var W=q.split(/[^a-z0-9]+/).filter(function(x){return x.length>1;}),sc=function(o){var l=o.toLowerCase(),k=0;W.forEach(function(w){if(l.indexOf(w)>=0){k++;}});return k;};M=opts.slice().sort(function(a,b){return sc(b)-sc(a)||a.localeCompare(b);});}
   if(prod&&q&&!exact){h+="<div class='o741 nw'>"+(STAFF?"New product \u201c"+esc(v)+"\u201d \u2014 added to the list on Save":"\u201c"+esc(v)+"\u201d is not on the list \u2014 it is added on Save")+(near?(STAFF?" \u2014 or pick one below":" \u2014 or pick one below"):"")+"</div>";n++;}
   M.slice(0,15).forEach(function(o){h+="<button type=button class=o741 data-v='"+esc(o)+"'>"+esc(o)+"</button>";n++;});
   dd.innerHTML=h;dd.style.display=n?"block":"none";}
  inp.addEventListener("focus",draw);inp.addEventListener("input",draw);
  inp.addEventListener("blur",function(){setTimeout(function(){dd.style.display="none";},200);});
  dd.addEventListener("mousedown",function(e){var t=e.target.closest?e.target.closest("[data-v]"):null;e.preventDefault();if(!t){return;}
   inp.value=t.getAttribute("data-v");dd.style.display="none";inp.dispatchEvent(new Event("change",{bubbles:true}));});});}
if(document.readyState=="loading"){document.addEventListener("DOMContentLoaded",go);}else{go();}})();</script>"""

PAPER_FORM = """{% macro paperform(p, action, owner, words, items, back) %}
<form method=post action="{{action}}" class=s674 data-paper="{{p.b.id}}"><input type=hidden name=paper value="{{p.b.id}}"><input type=hidden name=back value="{{back}}">
<div class=chal>{{p.stamp}}{% if p.b.bill_no %} · {{words.challan}} {{p.b.bill_no}}{% endif %}{% if p.b.bill_date %} · {{dmy(p.b.bill_date)}}{% endif %} · {{words.scanned}} {{dmy((p.b.created_at or '')[:10])}}{% if p.b.submitted_by %} {{words.by}} {{p.b.submitted_by}}{% endif %}
{% if p.lane_note %} <span class="pill p-wn">{{p.lane_note}}</span>{% endif %}{% if p.locked %} <span class="pill p-mu">{{words.locked}}</span>{% endif %}</div>
{% if p.noread %}<div class=read>{{words.noread}}</div>{% endif %}
<div class="ln h"><span>{{words.product}}</span><span>{{words.qty}}</span><span>{{words.unit}}</span><span>{{words.forw}}</span><span>{% if owner %}{{words.rate}}{% endif %}</span></div>
{% for l in p.lines %}<div class=ln>
<div>{% if l.read %}<div class=read>{{words.read}}: {{l.read}}</div>{% endif %}<input name="n{{loop.index}}" list=s674items value="{{l.name}}" placeholder="{{words.type}}" style="width:100%;max-width:300px" autocomplete=off>{% if l.sug %}<div class=read>{{words.sug}}</div>{% endif %}</div>
<div><input name="q{{loop.index}}" value="{{l.qty}}" inputmode=decimal style="width:64px"></div>
<div><input name="u{{loop.index}}" list=s568units value="{{l.unit}}" style="width:100px"></div>
<div><span class=seg><label><input type=radio name="f{{loop.index}}" value=clinic{{' checked' if l.side=='clinic'}}><span>{{words.clinic}}</span></label><label class=nk><input type=radio name="f{{loop.index}}" value=nk{{' checked' if l.side=='nk'}}><span>NK</span></label></span>{% if l.ns %}<input type=hidden name="ns{{loop.index}}" value=1>{% endif %}</div>
<div>{% if owner %}<input name="r{{loop.index}}" value="{{plain(l.rate) if l.rate is not none else ''}}" inputmode=decimal style="width:80px" placeholder="{{words.pending}}">{% endif %}</div>
</div>{% endfor %}
{% for k in range(p.lines|length + 1, p.lines|length + 3) %}<div class=ln>
<div><input name="n{{k}}" list=s674items placeholder="{{words.more}}" style="width:100%;max-width:300px" autocomplete=off></div><div><input name="q{{k}}" inputmode=decimal style="width:64px"></div><div><input name="u{{k}}" list=s568units style="width:100px"></div>
<div><span class=seg><label><input type=radio name="f{{k}}" value=clinic><span>{{words.clinic}}</span></label><label class=nk><input type=radio name="f{{k}}" value=nk><span>NK</span></label></span></div><div>{% if owner %}<input name="r{{k}}" inputmode=decimal style="width:80px">{% endif %}</div>
</div>{% endfor %}
<div style="display:flex;gap:10px;align-items:center;margin-top:8px;flex-wrap:wrap">{% if not p.locked %}<button class=btn>{{words.save}} {{p.stamp}}</button>{% endif %}<span class=muted>{{words.hint}}</span></div>
</form>{% if owner and p.leave %}<form method=post action="{{url_for('s674_leave')}}" style="margin:-4px 0 6px"><input type=hidden name=paper value="{{p.b.id}}"><button class="btn small">Leave {{p.stamp}} as it is</button> <span class=muted>— not goods for the stock, or already dealt with: it is not offered again.</span></form>{% endif %}{% endmacro %}"""

OWNER_WORDS = {"challan": "challan", "scanned": "scanned", "by": "by", "locked": "on a statement — change it from the statement, not here", "noread": "No items read — type the lines by hand.",
               "product": "Product — type, pick, or add", "qty": "Qty", "unit": "Unit", "forw": "For", "rate": "Rate ₹", "read": "read", "type": "type the product…",
               "sug": "matched by the system — change it if wrong", "pending": "pending", "more": "another line…", "clinic": "Clinic", "save": "Save",
               "hint": "A name not on the list is added on Save (its unit as typed). A line with neither Clinic nor NK waits. Nothing is guessed."}
STAFF_WORDS = {"challan": "challan", "scanned": "scanned", "by": "—", "locked": "on a statement — Dr Manoj changes it", "noread": "Nothing was read — type the lines by hand.",
               "product": "Product — type or pick", "qty": "Qty", "unit": "Unit", "forw": "For", "rate": "", "read": "read", "type": "type the product…",
               "sug": "matched by the system — change it if wrong", "pending": "", "more": "another line…", "clinic": "Clinic", "save": "Save",
               "hint": "A name not on the list is added on Save. A line with neither Clinic nor NK waits."}

FLOW_TOP_TPL = SORT_CSS + PAPER_FORM + """
<datalist id=s674items>{% for i in f.products %}<option value="{{i.name}}">{% endfor %}</datalist>
<div class="card s674" id=s674sup><b>Suppliers whose every challan lands here</b> <span class=muted>— the sorting desk is skipped for them; the paper is placed by its lines.</span>
<form method=post action="{{url_for('s674_supplier')}}" style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:6px">
{% for k in f.sups %}<span class="pill p-cl">{{f.names.get(k, k)}} <button name=remove value="{{k}}" class=muted style="border:0;background:none;padding:0 2px" title="take off">×</button></span>{% endfor %}
<input name=add placeholder="a supplier's name, as on their paper" style="max-width:260px"><button class="btn small" name=do value=add>+ Add</button></form></div>
<div class="card s674" id=s674sort><b>1 · To sort — {{f.to_sort|length}} paper{{'' if f.to_sort|length == 1 else 's'}}</b> <span class=muted>— each line: the product, the quantity, and Clinic or NK. One Save per paper.{% if f.floor %} Challans scanned from {{dmy(f.floor)}}; their bills and estimates are joined to a statement (section 5), never sorted.{% else %} <b>No start day set</b> — nothing is offered until a supplier is added above.{% endif %}</span>
{% for p in f.to_sort %}{{paperform(p, url_for('s674_sort_save'), True, words, f.products, 'stock')}}{% else %}<p class=muted style="margin:6px 0 0">Nothing waiting.</p>{% endfor %}
{% if f.sorted %}<details style="margin-top:8px"><summary class=muted>Sorted this month ({{f.sorted|length}})</summary><ul style="margin:6px 0 0">{% for s in f.sorted %}<li><a href="{{href(s.b.id)}}">{{s.stamp}}</a> · {{s.n}} line{{'' if s.n == 1 else 's'}} · {% for sd in s.sides %}<span class="pill {{'p-nk' if sd=='nk' else 'p-cl'}}">{{'NK' if sd=='nk' else 'Clinic'}}</span> {% endfor %}{% if s.locked %}<span class="pill p-mu">on a statement</span>{% else %}<a href="{{url_for('s568_stock')}}?change={{s.b.id}}#s674change">change</a>{% endif %}</li>{% endfor %}</ul></details>{% endif %}
{% if change %}<div id=s674change style="margin-top:10px"><b>Change {{change.stamp}}</b>{{paperform(change, url_for('s674_sort_save'), True, words, f.products, 'stock')}}</div>{% endif %}</div>
<div class="card s674" id=s674nk><b>2 · NK Pathology — stationery from the listed suppliers, kept apart</b> <span class=muted>— never added to the clinic's stock or received.</span>
{% if f.nk %}<div style="overflow:auto"><table><tr><th>Day</th><th>Paper</th><th>Product</th><th>Qty</th><th>Rate</th><th>Amount</th><th>State</th></tr>
{% for l in f.nk %}<tr><td>{{dmy(l.day)}}</td><td><a href="{{href(l.bill_id)}}">{{l.stamp}}</a></td><td>{{l.name}}</td><td>{{plain(l.qty)}} {{l.unit}}</td><td>{{rs(l.rate) if l.rate is not none else '—'}}</td><td>{{rs(l.amount) if l.amount is not none else '—'}}</td><td>{{statepill(l.state)}}</td></tr>{% endfor %}</table></div>{% else %}<p class=muted style="margin:6px 0 0">None yet.</p>{% endif %}</div>
"""

FLOW_BOTTOM_TPL = """
<div class="card s674" id=s674acc><b>4 · The supplier account — every line supplied</b>
<form method=get action="{{url_for('s568_stock')}}#s674acc" style="display:inline-flex;gap:6px;flex-wrap:wrap;margin-left:10px"><select name=aym onchange="this.form.submit()"><option value="">All months</option>{% for m in f.acc.months %}<option value="{{m}}"{{' selected' if request.args.get('aym')==m}}>{{m}}</option>{% endfor %}</select>
<select name=aprod onchange="this.form.submit()"><option value="">All products</option>{% for pid, pn in f.acc.prods %}<option value="{{pid}}"{{' selected' if request.args.get('aprod')==(pid|string)}}>{{pn}}</option>{% endfor %}</select>
<select name=astate onchange="this.form.submit()"><option value="">All states</option>{% for st in ('unbilled','on statement','billed','paid') %}<option value="{{st}}"{{' selected' if request.args.get('astate')==st}}>{{st}}</option>{% endfor %}</select></form>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px;margin:8px 0">
<div style="border:1px solid #ddd;border-radius:6px;padding:8px 12px"><b>Unpaid</b><div>Clinic: {{rs(f.acc.box.unpaid_clinic[0])}}{% if f.acc.box.unpaid_clinic[1] %} + {{f.acc.box.unpaid_clinic[1]}} line{{'' if f.acc.box.unpaid_clinic[1]==1 else 's'}} without a rate{% endif %}</div><div>NK: {{rs(f.acc.box.unpaid_nk[0])}}{% if f.acc.box.unpaid_nk[1] %} + {{f.acc.box.unpaid_nk[1]}} line{{'' if f.acc.box.unpaid_nk[1]==1 else 's'}} without a rate{% endif %}</div>{% if f.acc.box.oldest %}<div>Oldest unpaid: {{dmy(f.acc.box.oldest)}} ({{f.acc.box.oldest_days}} days)</div>{% endif %}</div>
<div style="border:1px solid #ddd;border-radius:6px;padding:8px 12px"><b>Paid this year</b><div>On estimates: {{rs(f.acc.box.paid_est)}}</div><div>On bills: {{rs(f.acc.box.paid_bill)}}</div><div>Clinic / NK: {{rs(f.acc.box.paid_clinic)}} / {{rs(f.acc.box.paid_nk)}}</div></div></div>
{% if f.acc.rows %}<div style="overflow:auto"><table><tr><th>Day</th><th>Paper</th><th>Product</th><th>Qty</th><th>For</th><th>Rate</th><th>Amount</th><th>State</th><th>Their paper</th></tr>
{% for l in f.acc.rows %}<tr><td>{{dmy(l.day)}}</td><td><a href="{{href(l.bill_id)}}">{{l.stamp}}</a>{% if l.bill_no %} <span class=muted>{{l.bill_no}}</span>{% endif %}</td><td>{{l.name}}</td><td>{{plain(l.qty)}} {{l.unit}}</td><td><span class="pill {{'p-nk' if l.side=='nk' else 'p-cl'}}">{{'NK' if l.side=='nk' else 'Clinic'}}</span></td><td>{{rs(l.rate) if l.rate is not none else '—'}}</td><td>{{rs(l.amount) if l.amount is not none else '—'}}</td><td>{{statepill(l.state)}}</td><td>{% if l.s_bill_stamp %}{{l.s_bill_stamp}}{% if l.s_paid_at %} · paid {{dmy(l.s_paid_at[:10])}}{% endif %}{% else %}—{% endif %}</td></tr>{% endfor %}</table></div>{% else %}<p class=muted style="margin:6px 0 0">No line yet{% if f.acc.n %} for this filter{% endif %}.</p>{% endif %}
<p class=muted style="margin:6px 0 0"><span class="pill p-mu">unbilled</span> on no statement yet · <span class="pill p-wn">on statement</span> sent, bill awaited · <span class="pill p-ok">billed / paid</span> paid once, ever</p></div>
<div class="card s674" id=s674stmt><b>5 · Monthly statement{% if f.cur %} — {{mlabel(f.cur.ym)}}{% elif f.prev_first %} — {{mlabel(f.prev)}}{% else %} — {{label}}{% endif %}</b>
{% if f.cur %}<span class=muted>made {{f.cur.made_at[:16]}}{% if f.cur.sent_at %} · sent {{f.cur.sent_at[:16]}}{% endif %}</span> {{statepill(f.cur.state)}}{% endif %}
<p class=muted style="margin:6px 0">One tap makes it from the sorted lines not yet on a statement (older ones come too, named): challan by challan, in the supplier's own challan numbers; a mixed challan names which products go where, rates blank for the supplier to fill. A line sorted after it is sent rolls into the next month.</p>
{% if f.prev_first %}<form method=post action="{{url_for('s674_stmt_make')}}" id=s735prev style="display:flex;gap:8px;flex-wrap:wrap;align-items:center"><input type=hidden name=ym value="{{f.prev}}"><button class=btn>Make {{mlabel(f.prev)}}'s statement</button>
<span class=muted>{{f.prev_pending|length}} line{{'' if f.prev_pending|length == 1 else 's'}} on {{f.prev_pending_papers|length}} paper{{'' if f.prev_pending_papers|length == 1 else 's'}} up to its end ready · {{label}}'s comes after it.</span></form>
{% elif not f.cur_month %}<form method=post action="{{url_for('s674_stmt_make')}}" style="display:flex;gap:8px;flex-wrap:wrap;align-items:center"><input type=hidden name=ym value="{{ym}}"><button class=btn{{' disabled' if not f.pending}}>Make {{label}}'s statement</button>
<span class=muted>{{f.pending|length}} line{{'' if f.pending|length == 1 else 's'}} on {{f.pending_papers|length}} paper{{'' if f.pending_papers|length == 1 else 's'}} ready{% if f.unsorted_n %} · {{f.unsorted_n}} line{{'' if f.unsorted_n == 1 else 's'}} not yet sorted (section 1){% endif %}</span></form>{% endif %}
{% if f.cur %}<pre id=s674text>{{f.cur.text}}</pre>
<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
<button class="btn small" type=button onclick="(function(){var t=document.getElementById('s674text').textContent;if(navigator.clipboard){navigator.clipboard.writeText(t).then(function(){alert('Copied.')});}})()">Copy the text</button>
{% if f.phone %}<a class="btn small" href="https://wa.me/{{f.phone}}?text={{f.cur.text|urlencode}}" target=_blank rel=noopener>Send on WhatsApp</a>{% else %}<span class=muted>(no phone on the Vendors page — copy the text)</span>{% endif %}
<button class="btn small" type=button onclick="window.print()">Print</button>
{% if not f.cur.sent_at %}<form method=post action="{{url_for('s674_stmt_sent')}}" style="margin:0"><input type=hidden name=id value="{{f.cur.id}}"><button class="btn small">Mark sent</button></form>{% endif %}
{% if not f.cur.bill_id and not f.cur.nk_bill_id %}<form method=post action="{{url_for('s674_stmt_void')}}" style="margin:0" onsubmit="return confirm('Withdraw this statement? Its lines go back to unbilled.')"><input type=hidden name=id value="{{f.cur.id}}"><button class="btn small danger">Withdraw</button></form>{% endif %}</div>
<div class=s746two>{% for sd in ('clinic', 'nk') if sd in f.cur.sides %}{% set pre = 'nk_' if sd == 'nk' else '' %}{% set sl = stmt_lines|selectattr('side', 'equalto', sd)|list %}
<div class="s746box{{' nk' if sd == 'nk' else ''}}" id="s746{{sd}}"><div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap"><b>{{'NK Pathology' if sd == 'nk' else 'Clinic'}}'s bill</b> {{statepill(f.cur[sd ~ '_state'])}}</div>
<span class=muted>{{sl|length}} line{{'' if sl|length == 1 else 's'}}{% if sd == 'nk' %} · paid by NK{% endif %}</span>
{% if not f.cur[pre ~ 'bill_id'] %}<form method=post action="{{url_for('s674_stmt_join')}}" style="margin-top:6px"><input type=hidden name=id value="{{f.cur.id}}"><input type=hidden name=side value="{{sd}}">
<label style="margin:0">Their {{'bill for NK Pathology' if sd == 'nk' else 'bill for the Clinic'}} <select name=bill required><option value="">— choose the scanned paper —</option>{% for b in f.theirs %}<option value="{{b.id}}">{{b.stamp_no or ('#' ~ b.id)}} · {{b.doc_kind or 'bill'}}{% if b.bill_no %} {{b.bill_no}}{% endif %}{% if b.total_amount %} · {{rs(b.total_amount)}}{% endif %} · {{'NK lane' if b.lane == 'lab_purchase' else 'Clinic lane'}}</option>{% endfor %}</select></label>
{% if sd == 'nk' %}<div class=muted style="font-size:12px">A paper scanned on another lane is moved to the NK Pathology lane by this join, so it goes into NK's accounts pack (8.1).</div>{% endif %}
<div style="overflow:auto;margin-top:6px"><table><tr><th>Paper</th><th>Product</th><th>Qty</th><th>Rate ₹</th></tr>{% for l in sl %}<tr><td>{{l.stamp}}</td><td>{{l.name}}</td><td>{{plain(l.qty)}} {{l.unit}}</td><td><input name="r{{l.id}}" value="{{plain(l.rate) if l.rate is not none else ''}}" inputmode=decimal style="width:80px"></td></tr>{% endfor %}</table></div>
<button class="btn small" style="margin-top:6px">Join and save the rates</button></form>
{% elif not f.cur[pre ~ 'paid_at'] %}<div style="margin-top:8px">Billed: <b>{{f.cur[pre ~ 'bill_stamp']}}</b> ({{f.cur[pre ~ 'bill_dk'] or 'bill'}}) on {{dmy(f.cur[pre ~ 'billed_at'][:10])}}{% if sd == 'nk' %} · on the NK Pathology lane{% endif %}.</div>
<form method=post action="{{url_for('s674_stmt_paid')}}" style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin:6px 0 0"><input type=hidden name=id value="{{f.cur.id}}"><input type=hidden name=side value="{{sd}}"><input name=ref placeholder="how {{'NK' if sd == 'nk' else 'it'}} was paid (UPI / cheque no.)" style="max-width:220px"><button class="btn small">Mark paid{{' by NK' if sd == 'nk' else ''}}</button></form>
{% else %}<div style="margin-top:8px">Billed {{f.cur[pre ~ 'bill_stamp']}} · paid {{dmy(f.cur[pre ~ 'paid_at'][:10])}}{% if f.cur[pre ~ 'paid_ref'] %} ({{f.cur[pre ~ 'paid_ref']}}){% endif %}{% if sd == 'nk' %} by NK Pathology{% endif %}.</div>{% endif %}</div>{% endfor %}</div>
<p class=muted style="margin:6px 0 0;font-size:12px">The statement reads paid once every bill on it is paid. An estimate given instead of a bill is joined and paid the same way; it does not go to an accountants' pack (only bills go).</p>{% endif %}
{% set older = f.stmts|rejectattr('id', 'equalto', f.cur.id if f.cur else 0)|list %}{% if older %}<details style="margin-top:8px"><summary class=muted>Earlier statements ({{older|length}})</summary><ul style="margin:6px 0 0">{% for s in older %}<li>{{s.ym}} · {{statepill(s.state)}}{% if s.bill_stamp %} · {{s.bill_stamp}}{% endif %}{% if s.nk_bill_stamp %} · NK {{s.nk_bill_stamp}}{% endif %}{% if s.paid_at %} · Clinic paid {{dmy(s.paid_at[:10])}}{% endif %}{% if s.nk_paid_at %} · NK paid {{dmy(s.nk_paid_at[:10])}}{% endif %} · <a href="{{url_for('s674_stmt_view', sid=s.id)}}">open</a></li>{% endfor %}</ul></details>{% endif %}</div>
"""

STMT_VIEW_TPL = SORT_CSS + """<h2 style="margin-bottom:4px">Statement — {{label}}</h2><div class=s674>{{statepill(s.state)}} <span class=muted>made {{s.made_at[:16]}} by {{s.made_by}}{% if s.sent_at %} · sent {{s.sent_at[:16]}}{% endif %}{% if s.bill_stamp %} · billed {{s.bill_stamp}}{% endif %}{% if s.paid_at %} · paid {{dmy(s.paid_at[:10])}} {{s.paid_ref}}{% endif %}{% if s.nk_bill_stamp %} · NK billed {{s.nk_bill_stamp}}{% endif %}{% if s.nk_paid_at %} · NK paid {{dmy(s.nk_paid_at[:10])}} {{s.nk_paid_ref}}{% endif %}</span>
<pre>{{s.text}}</pre><p><a href="{{url_for('s568_stock')}}#s674stmt">← Stationery</a></p></div>"""

STAFF_SORT_TPL = SORT_CSS + PAPER_FORM + """<h2 style="margin-bottom:4px">Stationery sort</h2>
<p class=muted style="margin-top:0">{{f.to_sort|length}} paper(s) to sort. Each line: product, quantity, and Clinic or NK. One paper, one Save.</p>
<datalist id=s674items>{% for i in f.products %}<option value="{{i.name}}">{% endfor %}</datalist><datalist id=s568units>{% for u in units %}<option value="{{u}}">{% endfor %}</datalist>
{% for p in f.to_sort %}<div class=card>{{paperform(p, url_for('s674_sort_save'), False, words, f.products, 'sort')}}</div>{% else %}<div class=card><p class=muted>Nothing waiting.</p></div>{% endfor %}"""


def _statepill(st):
    cls = {"unbilled": "p-mu", "on statement": "p-wn", "sent": "p-wn", "made": "p-mu", "billed": "p-ok", "paid": "p-ok", "part billed": "p-wn"}.get(st, "p-mu")
    return Markup('<span class="pill %s">%s</span>' % (cls, st))


def flow_ctx(db, ym):
    f = flow_view(db, ym)
    change = None
    cid = request.args.get("change")
    if cid and str(cid).isdigit():
        b = db.execute("SELECT * FROM bills WHERE id=?", (int(cid),)).fetchone()
        if b is not None and is_listed(db, b["vendor"]):
            change = sorted_paper(db, b)
    stmt_lines = [l for l in account_rows(db) if f["cur"] and l.get("stmt_id") == f["cur"]["id"]] if f["cur"] else []
    return {"f": f, "change": change, "stmt_lines": stmt_lines, "words": OWNER_WORDS, "statepill": _statepill, "ym": ym}


def flow_top(db, ym, ctx):
    return Markup(render_template_string(FLOW_TOP_TPL, href=_href, dmy=_dmy, plain=_plain, rs=rs, **ctx))


def flow_bottom(db, ym, ctx):
    return Markup(render_template_string(FLOW_BOTTOM_TPL, href=_href, dmy=_dmy, plain=_plain, rs=rs, label=AR._month_label(ym), mlabel=AR._month_label, request=request, **ctx))


# S789 fold: the first may_sort(), bound once under the name the layer after it calls
def _s1357_may_sort_old(db, role=None):
    """The owner always; a manager while the desk switch (desk.on) is ON -- his desk, his sorting."""
    role = _role() if role is None else role
    if role == "owner":
        return True
    sd = _desk_mod()
    try:
        return role == "manager" and sd is not None and bool(sd.desk_on(db))
    except Exception:                                                # noqa: BLE001
        return False


# S789 fold: the first _back(), bound once under the name the layer after it calls
def _s1357_back_old(form):
    return url_for("s568_stock") + "#s674sort" if (form.get("back") or "stock") == "stock" else url_for("s674_sort")


def sort_save_post():
    db = AR.get_db()
    f = request.form
    owner = _role() == "owner"
    if not may_sort(db):
        abort(403)
    try:
        b = db.execute("SELECT * FROM bills WHERE id=?", (int(f.get("paper") or 0),)).fetchone()
        if b is None or not is_listed(db, b["vendor"]):
            raise ValueError("That paper is not a listed supplier's.")
        if any((l["stmt_id"] if "stmt_id" in l.keys() else None) for l in _live_lines(db, b)):
            raise ValueError("%s is on a statement — change it from the statement, not here." % _stamp_of(b))
        msgs = sort_save(db, b, f, owner=owner)
        db.commit()
        flash(" ".join(msgs) or ("Saved — %s." % _stamp_of(b)))          # S1649 (A12): the full answer for every login
    except ValueError as e:
        db.rollback()
        flash(str(e))
    return redirect(_back(f))


def supplier_post():
    db = AR.get_db()
    f = request.form
    keys = suppliers(db)
    if f.get("remove"):
        keys = [k for k in keys if k != f.get("remove")]
        msg = "Taken off the list."
    else:
        k = _skey(f.get("add"))
        if not k:
            flash("Type the supplier's name as it reads on their paper.")
            return redirect(url_for("s568_stock") + "#s674sup")
        if k not in keys:
            keys.append(k)
        msg = "Added: every challan of %s scanned from today lands here." % (f.get("add") or "").strip()
        if not floor_day(db):
            db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (FLOOR_KEY, _today().isoformat()))
    db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (SUPPLIERS_KEY, "|".join(keys)))
    _audit(db, "stationery_suppliers", {"keys": keys})
    db.commit()
    flash(msg)
    return redirect(url_for("s568_stock") + "#s674sup")


def leave_post():
    """The owner leaves a paper as it is: off To sort, never offered again (the setting stationery.left); its lane and group untouched."""
    db = AR.get_db()
    bid = int(request.form.get("paper") or 0)
    ids = left_ids(db)
    ids.add(bid)
    db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (LEFT_KEY, "|".join(str(x) for x in sorted(ids))))
    _audit(db, "stationery_left", {"bill": bid})
    db.commit()
    flash("Left as it is — it will not be offered again.")
    return redirect(url_for("s568_stock") + "#s674sort")


def stmt_make_post():
    db = AR.get_db()
    ym = (request.form.get("ym") or _ym())[:7]
    keys = suppliers(db)
    try:
        if not keys:
            raise ValueError("Add a supplier first.")
        sid, n = stmt_make(db, ym, keys[0])
        db.commit()
        flash("Statement for %s made — %d line%s. Copy it, send it, then Mark sent." % (AR._month_label(ym), n, "" if n == 1 else "s"))
    except ValueError as e:
        db.rollback()
        flash(str(e))
    return redirect(url_for("s568_stock") + "#s674stmt")


def stmt_sent_post():
    db = AR.get_db()
    stmt_sent(db, int(request.form.get("id") or 0))
    db.commit()
    flash("Marked sent.")
    return redirect(url_for("s568_stock") + "#s674stmt")


def stmt_void_post():
    db = AR.get_db()
    try:
        stmt_void(db, int(request.form.get("id") or 0))
        db.commit()
        flash("Statement withdrawn — its lines are unbilled again.")
    except ValueError as e:
        db.rollback()
        flash(str(e))
    return redirect(url_for("s568_stock") + "#s674stmt")


def stmt_join_post():
    db = AR.get_db()
    f = request.form
    try:
        sid = int(f.get("id") or 0)
        rates = {}
        for k, v in f.items():
            if k.startswith("r") and k[1:].isdigit():
                rates[int(k[1:])] = _num(v)
        sd = "nk" if f.get("side") == "nk" else "clinic"                              # S746
        n = stmt_join(db, sid, int(f.get("bill") or 0), rates, side=sd)
        db.commit()
        flash("%s's bill joined — %d rate%s saved; its lines are billed." % (SIDE_WORD[sd], n, "" if n == 1 else "s"))
    except ValueError as e:
        db.rollback()
        flash(str(e))
    return redirect(url_for("s568_stock") + "#s674stmt")


def stmt_paid_post():
    db = AR.get_db()
    try:
        sd = "nk" if request.form.get("side") == "nk" else "clinic"                   # S746
        stmt_paid(db, int(request.form.get("id") or 0), request.form.get("ref"), side=sd)
        db.commit()
        flash("Marked paid by NK Pathology." if sd == "nk" else "Marked paid.")
    except ValueError as e:
        db.rollback()
        flash(str(e))
    return redirect(url_for("s568_stock") + "#s674stmt")


def stmt_view(sid):
    db = AR.get_db()
    s = next((x for x in stmt_rows(db, live=False) if x["id"] == sid), None)
    if s is None:
        abort(404)
    return AR.page(STMT_VIEW_TPL, s=s, label=AR._month_label(s["ym"]), statepill=_statepill, dmy=_dmy,
                   flow=AR._flow("Statement", url_for("s568_stock")))


def staff_sort_page():
    db = AR.get_db()
    if not may_sort(db):
        return AR.page("<h2>Stationery sort</h2><p class=muted>" + OFF_LINE + "</p>", flow=AR._flow("Stationery sort"))
    f = flow_view(db, _ym())
    return AR.page(STAFF_SORT_TPL, f=f, words=STAFF_WORDS, units=UNITS, dmy=_dmy, plain=_plain, rs=rs, href=_href, statepill=_statepill,
                   flow=AR._flow("Stationery sort"))


def menu_items_s674(role, db):
    try:
        if role == "manager" and may_sort(db, role):
            n = len(to_sort(db))
            return [("s674_sort", "Stationery sort (%d)" % n, url_for("s674_sort"))]
    except Exception:                                                # noqa: BLE001
        pass
    return []


def seed_suppliers_step(db_path, names=("Variety Stationers",), out=print):
    """The installer's data step: the first listed supplier, once (the setting empty); a second run changes nothing."""
    ensure_path(db_path)                                             # the table and columns, whether or not the mount got them (a locked db)
    out("tables and columns: present")
    con = sqlite3.connect(db_path, timeout=30)
    try:
        con.execute("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT)")
        cur = (con.execute("SELECT value FROM settings WHERE key=?", (SUPPLIERS_KEY,)).fetchone() or [""])[0] or ""
        if cur.strip():
            out("suppliers: already set (%s) -- unchanged" % cur)
            return 0
        keys = [_skey(n) for n in names if _skey(n)]
        con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (SUPPLIERS_KEY, "|".join(keys)))
        day = (datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)).date().isoformat()   # IST, as created_at is written
        con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (FLOOR_KEY, day))
        con.commit()
        out("suppliers: set to %s; papers scanned from %s (IST) sort on the page (older ones stay as they are)" % ("|".join(keys), day))
        return 0
    finally:
        con.close()


# ---------------------------------------------------------------------------------------------- the mount


# ============================================================================================== S1214_STATIONERY_STOCK (K1)
# S1214_STATIONERY_STOCK -- K1 of the stationery build (S673, 11-Dec-2026). The owner's OK 15:30 IST 11-Dec on the mock-up
# https://claude.ai/artifact/XA5FWDLgtbYxWQ7YHMdMJK, board Main (FINAL: the specification, line by line), and his word 16:15 IST
# ("items can come without orders also; ad hoc issue ... shd allow it").
# What it adds -- every item on the list gets a KIND and a WHERE (table stk_meta; an item without a row is Regular, Clinic):
#   1  Numbered (slips, receipt books): each print entered once with its number range (stk_print); 'In use now' read READ ONLY
#      from the slip book in finance.db (OPD 'opd', X-ray / procedure 'xp'); the lab's booking slip and NK receipt book wait for
#      the lab's reader (NK's data); Remaining = printed up to - in use; used a month = slips of the last 30 days.
#   2  Printed, counted monthly (pads, envelopes, bags, cards): the counts (stationery_count, as before) by day; used last month
#      = the previous count + what came in between - the last count (a count that goes up is a new print, not use); the X-ray
#      envelopes 'Expected' from the X-ray records (finance.db READ ONLY: one envelope per X-ray study, by its film size).
#   3  Regular -- the main stock (the stock book as before); the owner's opening stock on a date (a count at that day's end).
#   4  The Lab's own shelf (stk_shelf, stk_shelf_count): regular items issued to the Lab, counted with the printed items.
#   +  Received without an order or a challan (stk_recv): dated, with a note; it adds to the stock exactly as a paper's line
#      does; a paper that comes later for the same goods: the owner voids this line (kept, struck through), never counted twice.
# Nothing of S568 / S585 / S674 is edited in place: stock_book, stock_page, item_post, ensure and init are RE-BOUND below at load
# (the S1213 shape). If the new page cannot be built, the old page is served exactly as before.
S1214 = "S1214"
import os as _os1214                                                  # noqa: E402
FIN_DB_S1214 = _os1214.environ.get("FINANCE_DB_FOR_STOCK", "/root/finance/finance.db")
KINDS_S1214 = (("numbered", "Numbered"), ("counted", "Counted monthly"), ("regular", "Regular"))
KIND_WORD_S1214 = dict(KINDS_S1214)
WHERES_S1214 = (("clinic", "Clinic"), ("xray", "X-ray"), ("lab", "Lab"))
WHERE_WORD_S1214 = dict(WHERES_S1214)
SLIP_SRC_S1214 = {"opd": "opd", "xp": "xp"}                       # the slip book's own series (finance.db slip.series)
LAB_SRC_S1214 = ("lab_booking", "nk_receipt")                      # NK's data: waits for the lab's reader
ENV_SRC_S1214 = {"env_large": ("11x14", "large"), "env_small": ("8x10", "small")}
SEED_KEY_S1214 = "stationery.s1214_seed"
SEED_BY_S1214 = "history (staff sheet S1214)"
_IST_S1214 = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
DDL_S1214 = (
    "CREATE TABLE IF NOT EXISTS stk_meta(item_id INTEGER PRIMARY KEY, kind TEXT NOT NULL DEFAULT 'regular', "
    "place TEXT NOT NULL DEFAULT 'clinic', src TEXT NOT NULL DEFAULT '', seq INTEGER NOT NULL DEFAULT 0, set_by TEXT, set_at TEXT)",
    "CREATE TABLE IF NOT EXISTS stk_print(id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, from_no INTEGER NOT NULL, "
    "to_no INTEGER NOT NULL, day TEXT NOT NULL, note TEXT NOT NULL DEFAULT '', by_whom TEXT, at TEXT, "
    "voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS stk_recv(id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, qty REAL NOT NULL, day TEXT NOT NULL, "
    "ts REAL NOT NULL, note TEXT NOT NULL DEFAULT '', by_whom TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', "
    "voided_by TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS stk_shelf(item_id INTEGER NOT NULL, place TEXT NOT NULL DEFAULT 'lab', label TEXT NOT NULL DEFAULT '', "
    "from_day TEXT NOT NULL DEFAULT '', by_whom TEXT, at TEXT, PRIMARY KEY(item_id, place))",
    "CREATE TABLE IF NOT EXISTS stk_shelf_count(id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, place TEXT NOT NULL DEFAULT 'lab', "
    "counted REAL NOT NULL, day TEXT NOT NULL, ts REAL NOT NULL, by_whom TEXT, at TEXT)",
    "CREATE TABLE IF NOT EXISTS stk_hist(id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, day TEXT NOT NULL, text TEXT NOT NULL, "
    "why TEXT NOT NULL DEFAULT '')",
)


def _s1214_tables(db):
    for d in DDL_S1214:
        try:
            db.execute(d)
        except sqlite3.OperationalError as ex:
            if "already exists" not in str(ex).lower():
                raise


def _s1214_ts(day, hh=12, mm=0, ss=0):
    """The moment of a day in IST, as time.time() would give it then (a count at noon; the opening stock at the day's end)."""
    d = datetime.date.fromisoformat(str(day)[:10])
    return datetime.datetime(d.year, d.month, d.day, hh, mm, ss, tzinfo=_IST_S1214).timestamp()


def _s1214_day(v):
    try:
        return datetime.date.fromisoformat(str(v or "").strip()[:10]).isoformat()
    except ValueError:
        return None


def _s1214_rows(db, sql, args=()):
    try:
        return [dict(r) for r in db.execute(sql, args)]
    except sqlite3.Error:
        return []


def _s1214_extra(db):
    """Received without a paper: (item id, qty, ts, day) of every live stk_recv line."""
    return [(r["item_id"], r["qty"], r["ts"], r["day"]) for r in _s1214_rows(db, "SELECT * FROM stk_recv WHERE voided_at='' ORDER BY ts, id")]


def stock_book(db):                                                   # (S1214: re-bound -- the old book + stk_recv)
    out = _s1214_stock_book_old(db)
    extra = _s1214_extra(db)
    if not extra:
        return out
    last = {r["item_id"]: r["t"] for r in _s1214_rows(db, "SELECT item_id, MAX(ts) AS t FROM stationery_count GROUP BY item_id")}
    for i, q, t, _d in extra:
        if i in out and (last.get(i) is None or t > last[i]):
            out[i]["stock"] += q
    return out


def s1214_meta(db):
    return {r["item_id"]: r for r in _s1214_rows(db, "SELECT * FROM stk_meta")}


def _s1214_kind(meta, iid):
    m = meta.get(iid) or {}
    return (m.get("kind") or "regular", m.get("place") or "clinic", m.get("src") or "", m.get("seq") or 0)


def _s1214_set_meta(db, iid, kind, place, src=None, seq=None, who=None):
    """One item's kind and where (src and seq kept unless given). Audited when it changes. No commit."""
    if kind not in KIND_WORD_S1214 or place not in WHERE_WORD_S1214:
        return False
    old = s1214_meta(db).get(iid)
    if old and old["kind"] == kind and old["place"] == place and (src is None or old["src"] == src) and (seq is None or old["seq"] == seq):
        return False
    src = (old or {}).get("src", "") if src is None else src
    seq = (old or {}).get("seq", 0) if seq is None else seq
    db.execute("INSERT OR REPLACE INTO stk_meta(item_id, kind, place, src, seq, set_by, set_at) VALUES(?,?,?,?,?,?,?)",
               (iid, kind, place, src or "", seq or 0, _who() if who is None else who, _now()))
    _audit(db, "stationery_kind", {"id": iid, "from": [old["kind"], old["place"]] if old else None, "to": [kind, place]})
    return True


# ---------------------------------------------------------------- the readers (finance.db, READ ONLY)
def _s1214_fin():
    if not _os1214.path.exists(FIN_DB_S1214):
        return None
    try:
        c = sqlite3.connect("file:%s?mode=ro" % FIN_DB_S1214, uri=True, timeout=2)
        c.execute("SELECT 1 FROM slip LIMIT 1")
        return c
    except sqlite3.Error:
        return None


# S789 fold: the first s1214_slips(), bound once under the name the layer after it calls
def _s1357_slips_old(today):
    """{series: (the highest slip number used, the slips of the last 30 days)} -- the parent's slip book, read only."""
    out = {}
    c = _s1214_fin()
    if c is None:
        return out
    try:
        since = (today - datetime.timedelta(days=30)).isoformat()
        for s in SLIP_SRC_S1214.values():
            n = c.execute("SELECT MAX(slip_no) FROM slip WHERE series=?", (s,)).fetchone()[0]
            m = c.execute("SELECT COUNT(DISTINCT slip_no) FROM slip WHERE series=? AND day>?", (s, since)).fetchone()[0]
            if n is not None:
                out[s] = (int(n), int(m or 0))
    except sqlite3.Error:
        pass
    finally:
        c.close()
    return out


# S789 fold: the first s1214_xrays() was here; S1364's below REPLACED it (it never called it) -- removed.


# ---------------------------------------------------------------- the page's model
def _s1214_n(x):
    return None if x is None else (_plain(x) if abs(x - round(x)) > 1e-9 else _grp(int(round(x))) if x >= 0 else "-" + _grp(int(round(-x))))


# S789 fold: the first s1214_model(), bound once under the name the layer after it calls
def _s1215_model_old(db):
    today = _today()
    ym = today.strftime("%Y-%m")
    items = [i for i in item_rows(db, active_only=True)]
    meta = s1214_meta(db)
    book = stock_book(db)
    counts = _s1214_rows(db, "SELECT * FROM stationery_count ORDER BY ts, id")
    extra = _s1214_rows(db, "SELECT * FROM stk_recv ORDER BY ts, id")
    paper = received_rows(db)
    moves = _s1214_rows(db, "SELECT * FROM stationery_move WHERE voided_at='' AND COALESCE(by_whom,'')<>? ORDER BY ts, id", (HISTORY_BY,))
    prints = _s1214_rows(db, "SELECT * FROM stk_print ORDER BY day, from_no, id")
    hist = _s1214_rows(db, "SELECT * FROM stk_hist ORDER BY day, id")
    byi = {}
    for c in counts:
        byi.setdefault(c["item_id"], []).append(c)
    live_x = [x for x in extra if not x["voided_at"]]

    def came(i, t0, t1):                                             # what came in (papers + no-paper) with t0 < ts <= t1
        a = sum(x["qty"] or 0 for x in paper if x["item_id"] == i and (t0 is None or x["ts"] > t0) and x["ts"] <= t1)
        return a + sum(x["qty"] or 0 for x in live_x if x["item_id"] == i and (t0 is None or x["ts"] > t0) and x["ts"] <= t1)

    def touched(i):
        return bool(byi.get(i)) or any(x["item_id"] == i for x in paper) or any(x["item_id"] == i for x in live_x) or \
            any(x["item_id"] == i for x in moves)

    kinds = {i["id"]: _s1214_kind(meta, i["id"]) for i in items}
    order = sorted(items, key=lambda i: ({"clinic": 0, "xray": 1, "lab": 2}.get(kinds[i["id"]][1], 3), kinds[i["id"]][3] or 9999, i["name"].lower()))
    # 1 -- numbered
    slips = s1214_slips(today)
    num = []
    for it in order:
        k, w, src, _s = kinds[it["id"]]
        if k != "numbered":
            continue
        pr = [p for p in prints if p["item_id"] == it["id"] and not p["voided_at"]]
        up = max([p["to_no"] for p in pr]) if pr else None
        now, used, note = None, None, ""
        if src in SLIP_SRC_S1214 and SLIP_SRC_S1214[src] in slips:
            now, used = slips[SLIP_SRC_S1214[src]]
        elif src in SLIP_SRC_S1214:
            note = "the slip book could not be read"
        elif src in LAB_SRC_S1214:
            note = "waits for the lab's reader"
        else:
            note = "no reader yet"
        rem = (up - now) if (up is not None and now is not None) else None
        lasts = (rem / used) if (rem is not None and used) else None
        num.append({"id": it["id"], "name": it["name"], "where": WHERE_WORD_S1214.get(w, w), "lab": w == "lab", "up": up, "now": now,
                    "rem": rem, "used": used, "lasts": lasts, "note": note, "low": it["low_level"],
                    "is_low": (it["low_level"] is not None and rem is not None and rem <= it["low_level"]), "next": (up + 1) if up is not None else ""})
    # 2 -- printed, counted monthly
    cnt_ids = [it["id"] for it in order if kinds[it["id"]][0] == "counted"]
    days = sorted({c["day"] for i in cnt_ids for c in byi.get(i, [])})[-6:]
    cnt = []
    for it in order:
        k, w, src, _s = kinds[it["id"]]
        if k != "counted":
            continue
        cs = byi.get(it["id"], [])
        cells = []
        for d in days:
            on = [c for c in cs if c["day"] == d]
            h = [x for x in hist if x["item_id"] == it["id"] and x["day"] == d]
            cells.append(_s1214_n(on[-1]["counted"]) if on else (h[-1]["text"] if h else "—"))
        last = cs[-1] if cs else None
        prev = cs[-2] if len(cs) > 1 else None
        used = None
        if last and prev:
            u = prev["counted"] + came(it["id"], prev["ts"], last["ts"]) - last["counted"]
            used = u if u >= 0 else None
        stock = book.get(it["id"], {"stock": 0.0})["stock"] if touched(it["id"]) else None
        rx = [x for x in live_x if x["item_id"] == it["id"] and (last is None or x["ts"] > last["ts"])]
        exp = None
        if src in ENV_SRC_S1214 and last:
            size, word = ENV_SRC_S1214[src]
            xs = s1214_xrays(last["day"], None, last["ts"])
            if xs is not None:
                n_since = xs[size]
                exp = {"n": n_since, "word": word, "since": _dmy(last["day"])[:5], "val": stock - n_since if stock is not None else None,
                       "off": None}
                if prev:
                    xb = s1214_xrays(prev["day"], last["day"], prev["ts"], last["ts"])
                    if xb is not None:
                        want = prev["counted"] + came(it["id"], prev["ts"], last["ts"]) - xb[size]
                        exp["off"] = last["counted"] - want
        cnt.append({"id": it["id"], "name": it["name"], "where": WHERE_WORD_S1214.get(w, w), "lab": w == "lab", "unit": it["unit"],
                    "cells": cells, "never": not cs, "used": used, "now": stock, "exp": exp, "low": it["low_level"],
                    "recv_only": [{"qty": x["qty"], "day": _dmy(x["day"]), "note": x["note"]} for x in rx] if not cs else [],
                    "is_low": (it["low_level"] is not None and stock is not None and stock <= it["low_level"])})
    # 3 -- regular, the main stock
    reg = []
    for it in order:
        k, w, src, _s = kinds[it["id"]]
        if k != "regular":
            continue
        rm = sum(x["qty"] or 0 for x in paper if x["item_id"] == it["id"] and (x["day"] or "")[:7] == ym)
        rm += sum(x["qty"] or 0 for x in live_x if x["item_id"] == it["id"] and (x["day"] or "")[:7] == ym)
        im = sum(x["qty"] or 0 for x in moves if x["item_id"] == it["id"] and (x["day"] or "")[:7] == ym)
        stock = book.get(it["id"], {"stock": 0.0})["stock"] if touched(it["id"]) else None
        reg.append({"id": it["id"], "name": it["name"], "unit": it["unit"], "stock": stock, "recv": rm, "iss": im, "low": it["low_level"],
                    "is_low": (it["low_level"] is not None and stock is not None and stock <= it["low_level"])})
    reg_days = sorted({c["day"] for r in reg for c in byi.get(r["id"], [])})
    # 4 -- the Lab's shelf
    shelf = []
    sc = _s1214_rows(db, "SELECT * FROM stk_shelf_count WHERE place='lab' ORDER BY ts, id")
    sdays = sorted({c["day"] for c in sc})
    byid = {i["id"]: i for i in item_rows(db)}
    for s in _s1214_rows(db, "SELECT * FROM stk_shelf WHERE place='lab' ORDER BY rowid"):
        it = byid.get(s["item_id"])
        if it is None:
            continue
        cs = [c for c in sc if c["item_id"] == s["item_id"]]
        last = cs[-1] if cs else None
        prev = cs[-2] if len(cs) > 1 else None
        u = (prev["counted"] - last["counted"]) if (last and prev) else None
        shelf.append({"id": it["id"], "name": s["label"] or it["name"], "unit": it["unit"],
                      "count": last["counted"] if (last and sdays and last["day"] == sdays[-1]) else None, "used": u if (u is not None and u >= 0) else None})
    cday = sorted({c["day"] for i in cnt_ids for c in byi.get(i, [])} | set(sdays))
    nxt = (today.replace(day=1) + datetime.timedelta(days=32)).replace(day=1)
    low_n = len([r for r in num + cnt + reg if r["is_low"]])
    return {"num": num, "cnt": cnt, "days": [_dmy(d)[:5] for d in days], "reg": reg,
            "opening_day": _dmy(reg_days[-1]) if reg_days else "", "shelf": shelf, "shelf_day": _dmy(sdays[-1])[:5] if sdays else "",
            "last_count": _dmy(cday[-1]) if cday else "", "next_count": "1–5 " + nxt.strftime("%b"), "low_n": low_n,
            "today": today.isoformat(),
            "numbered": [{"id": r["id"], "name": r["name"], "next": r["next"]} for r in num],
            "nonnum": [{"id": it["id"], "name": it["name"], "unit": it["unit"]} for it in order if kinds[it["id"]][0] != "numbered"],
            "regular": [{"id": r["id"], "name": r["name"]} for r in reg],
            "recvs": [{"id": x["id"], "day": _dmy(x["day"]), "item": (byid.get(x["item_id"]) or {}).get("name", "?"),
                       "unit": (byid.get(x["item_id"]) or {}).get("unit", ""), "qty": _s1214_n(x["qty"]), "note": x["note"], "who": x["by_whom"] or "",
                       "voided": bool(x["voided_at"]), "vby": x["voided_by"] or ""} for x in reversed(extra)][:30],
            "prints": [{"id": p["id"], "day": _dmy(p["day"]), "item": (byid.get(p["item_id"]) or {}).get("name", "?"), "from": p["from_no"],
                        "to": p["to_no"], "who": p["by_whom"] or "", "voided": bool(p["voided_at"])} for p in reversed(prints)][:30],
            "order_url": (url_for("stationery_order") if "stationery_order" in AR.app.view_functions else "")}


# ---------------------------------------------------------------- the page: the owner's mock-up, board Main, line by line
# S1214 + S1260 (S789 fold): the top card with S1260's Remaining words, the books line and the print's state -- written once.
S1214_TOP_TPL = """<style>
#s1214{font-size:15px;color:#1E1E1C}
#s1214 h1{margin:0 0 4px;font-size:26px}
#s1214 .lead{margin:0 0 16px;color:#5A5A55;font-size:14px}
#s1214 th{text-align:left;font-weight:600;color:#4A4A45;padding:6px 8px;border-bottom:1px solid #D9DCE1;white-space:nowrap;background:none}
#s1214 td{padding:6px 8px;border-bottom:1px solid #ECEEF1;vertical-align:top}
#s1214 td.n{text-align:right;font-variant-numeric:tabular-nums}
#s1214 .vl{position:relative;display:inline-flex;align-items:center;height:44px;padding:0 16px;border:1px solid #1F3A68;color:#1F3A68;background:#FFFFFF;font-weight:600;cursor:pointer;margin:0}
#s1214 .vl:has(input:checked){background:#1F3A68;color:#FFFFFF}
#s1214 .vl:has(input:focus-visible){outline:2px solid #1F3A68;outline-offset:2px}
#s1214 .vt{position:absolute;opacity:0;width:1px;height:1px;margin:0}
#s1214:has(#s1214vlab:checked) .nl{display:none}
#s1214 section{background:#FFFFFF;border:1px solid #D9DCE1;border-radius:10px;padding:14px 16px;margin-bottom:16px}
#s1214 section.first{border:2px solid #1F3A68}
#s1214 section h2{margin:0 0 4px;font-size:19px;color:#1F3A68}
#s1214 .sub{margin:0 0 10px;font-size:13px;color:#5A5A55}
#s1214 .note{margin:8px 0 0;font-size:13px;color:#5A5A55}
#s1214 .amb{color:#8a4b00}
#s1214 .grey{color:#8A8A85}
#s1214 details.add{margin:6px 0 0;font-size:13px}
#s1214 details.add summary{cursor:pointer;color:#1F3A68;display:inline}
#s1214 details.add form{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:flex-end;margin:8px 0;padding:8px 10px;background:#F7F8FA;border-radius:8px}
#s1214 details.add label{margin:0;font-size:13px}
#s1214 details.add input,#s1214 details.add select{max-width:200px}
#s1214 .ob{display:none}
#s1214 form.open:has(details[open]) .ob{display:table-cell}
#s1214 .strike td{text-decoration:line-through;color:#8a97a5}
</style>
<div id=s1214>
<h1>Stationery</h1>
<p class=lead>Numbered slips and books are tracked by their numbers · printed pads, envelopes and bags by the monthly count · regular stationery is one main stock, issued by you or Shavez.</p>
<div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-bottom:14px;font-size:14px"><span style="color:#5A5A55">Show</span><span style="display:inline-flex"><label class=vl style="border-radius:6px 0 0 6px"><input class=vt type=radio name=s1214view id=s1214vall checked>Whole stock</label><label class=vl style="border-radius:0 6px 6px 0;border-left:0"><input class=vt type=radio name=s1214view id=s1214vlab>Lab (NK) only</label></span></div>
<div style="background:#FFFFFF;border:1px solid #D9DCE1;border-radius:8px;padding:10px 14px;margin-bottom:16px;display:flex;flex-wrap:wrap;gap:8px 24px;font-size:14px;align-items:center">
<div><b>Monthly count</b> · last {{m.last_count or 'not yet'}} · next: Sukhveer, {{m.next_count}}</div>
<div class=amb id=s1214low><b>To order</b> · {{m.low_n}} item{{'' if m.low_n == 1 else 's'}} at or below their level</div>
{% if m.order_url %}<a href="{{m.order_url}}" style="background:#1F3A68;color:#FFFFFF;text-decoration:none;padding:8px 14px;border-radius:6px;font-weight:600">Make a demand order ›</a>{% endif %}
</div>

<section class=first id=s1214num>
<h2>1 · Tracked by number — slips and receipt books</h2>
<p class=sub>Each new print is entered once with its number range. Remaining = the numbers still unused in the books entered: the book in use (from today's number), the books above it, and a spare book numbered below it (its used numbers read from the slip book). A finished book entered for the record does not count. No counting.</p>
<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;font-size:14px">
<tr><th>Item</th><th>Where</th><th>Printed up to</th><th>In use now</th><th>Remaining</th><th>Used a month</th><th>Lasts about</th><th>Order at</th></tr>
{% for r in m.num %}<tr{% if not r.lab %} class=nl{% endif %} data-item="{{r.id}}"><td>{{r.name}}{% if r.books %}<div class=grey style="font-size:12px" data-books>{{r.books}}</div>{% endif %}</td><td>{{r.where}}</td><td class=n>{{n(r.up) if r.up is not none else '—'}}</td><td class=n>{% if r.now is not none %}{{r.now}}{% else %}—<div class=grey style="font-size:12px">{{r.note}}</div>{% endif %}</td><td class=n{% if r.is_low %} style="color:#8a4b00"{% endif %}><b>{{n(r.rem) if r.rem is not none else '—'}}</b></td><td class=n>{{n(r.used) if r.used is not none else '—'}}</td><td>{{('%.1f'|format(r.lasts)).replace('.0', '') ~ ' months' if r.lasts is not none else '—'}}</td><td class=n>{{n(r.low) if r.low is not none else '—'}}</td></tr>
{% endfor %}{% if not m.num %}<tr><td colspan=8 class=grey>No numbered item yet.</td></tr>{% endif %}
</table></div>
<div style="margin:8px 0 0;font-size:13px"><details class=add id=s1214printf><summary>+ A new print came</summary> <span style="color:#5A5A55">— item · from no. (suggested: printed up to + 1, editable) · to no. · date</span>
<form method=post action="{{url_for('s1214_print')}}"><label>Item<select name=item id=s1214pitem required><option value="">— pick —</option>{% for r in m.numbered %}<option value="{{r.id}}" data-next="{{r.next}}">{{r.name}}</option>{% endfor %}</select></label>
<label>From no.<input name=from_no id=s1214pfrom inputmode=numeric required style="max-width:110px"></label><label>To no.<input name=to_no inputmode=numeric required style="max-width:110px"></label>
<label>Date<input type=date name=day value="{{m.today}}" required></label><label>This book<select name=state><option value="">new (or found by its number)</option><option value="spare">a spare, numbered below the one in use</option><option value="used">already finished (for the record)</option></select></label><button class="btn small">Save the print</button></form></details>
 · <details class=add><summary>+ Add a numbered item</summary><form method=post action="{{url_for('s1214_add')}}"><input type=hidden name=kind value=numbered>
<label>Name<input name=name required></label><label>Where<select name=place>{% for k, w in wheres %}<option value="{{k}}">{{w}}</option>{% endfor %}</select></label><button class="btn small">Add</button></form></details></div>
</section>

<section id=s1214cnt>
<h2>2 · Printed — counted every month</h2>
<p class=sub>Pads, envelopes, bags and cards: Sukhveer's count each month. At or below 'Order at' it goes on the demand order. A count that goes up = a new print came, not use.</p>
<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;font-size:14px">
<tr><th>Item</th><th>Where</th><th>Unit</th>{% for d in m.days %}<th>{{d}}</th>{% endfor %}<th>Used last month</th><th>Now</th><th>Expected</th><th>Order at</th></tr>
{% for r in m.cnt %}<tr{% if not r.lab %} class=nl{% endif %} data-item="{{r.id}}"><td>{{r.name}}</td><td>{{r.where}}</td><td>{{r.unit}}</td>
{% if r.never %}<td colspan="{{m.days|length or 1}}"{% if not r.recv_only %} class=amb{% endif %}>{% if r.recv_only %}{% for x in r.recv_only %}received <b>{{n(x.qty)}} on {{x.day}}</b>{% if x.note %} ({{x.note}}){% endif %}{{'; ' if not loop.last}}{% endfor %}{% else %}not counted yet — the first count is the opening stock{% endif %}</td>
{% else %}{% for c in r.cells %}<td class=n>{{c}}</td>{% endfor %}{% endif %}
<td class=n>{{n(r.used) if r.used is not none else '—'}}</td><td class=n{% if r.exp and r.exp.off %} style="color:#8a4b00"{% endif %}>{% if r.now is not none %}<b>{{n(r.now)}}</b>{% else %}—{% endif %}</td>
{% if r.exp %}<td class=n{% if r.exp.off %} style="background:#FFF4E5;color:#8a4b00"{% endif %}><b>{{n(r.exp.val) if r.exp.val is not none else '—'}}</b><div style="font-size:12px{% if not r.exp.off %};color:#5A5A55{% endif %}">from the X-ray records: {{r.exp.n}} {{r.exp.word}} X-ray{{'' if r.exp.n == 1 else 's'}} since {{r.exp.since}}{% if r.exp.off is not none %} · {{'off by ' ~ n(r.exp.off) if r.exp.off else 'matches'}}{% endif %}</div></td>{% else %}<td class="n grey">—</td>{% endif %}
<td class=n>{{n(r.low) if r.low is not none else '—'}}</td></tr>
{% endfor %}{% if not m.cnt %}<tr><td colspan=7 class=grey>No printed item yet.</td></tr>{% endif %}
</table></div>
<p class=note>X-ray envelopes: use is tracked from the X-ray records (one envelope per X-ray, by film size); 'Expected' = the last count less that use, and a count that differs is flagged amber. 'Order at' and the reorder cycle are yours to decide (shown as [n]). Lab items stay out of the clinic's stock and spend.</p>
<div style="margin:6px 0 0;font-size:13px"><details class=add><summary>+ Add a printed item</summary> <span style="color:#5A5A55">— name · where · unit · counted monthly</span>
<form method=post action="{{url_for('s1214_add')}}"><input type=hidden name=kind value=counted><label>Name<input name=name required></label>
<label>Where<select name=place>{% for k, w in wheres %}<option value="{{k}}">{{w}}</option>{% endfor %}</select></label><label>Unit<input name=unit list=s568units value=piece style="max-width:100px"></label><button class="btn small">Add</button></form></details></div>
</section>

<section class=nl id=s1214reg>
<h2>3 · Regular stationery — the main stock</h2>
<p class=sub>Bought by you or Shavez; issued from here to every section. Every size its own item.</p>
<form method=post action="{{url_for('s1214_open')}}" class=open>
<details style="margin:0 0 10px;background:#F7F8FA;border-radius:8px;padding:8px 12px;font-size:14px"><summary style="cursor:pointer"><b>Opening stock</b> — {{('as counted ' ~ m.opening_day) if m.opening_day else 'not typed yet'}} · <span style="color:#1F3A68">change it (yours only)</span></summary>
<p style="margin:8px 0;font-size:13px;color:#5A5A55">Type the actual stock on a date; everything received and issued after that date is counted on top. The old figures are kept as history, and the change is recorded with your name.</p>
<div style="display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center"><label style="margin:0">As on <input type=date name=day value="{{m.today}}" style="height:36px"></label><span style="color:#5A5A55">then a box beside each item in the table below</span><button style="height:38px;padding:0 14px;background:#1F3A68;color:#FFFFFF;border:0;border-radius:6px;font-weight:600">Save the opening stock</button></div>
</details>
<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;font-size:14px">
<tr><th>Item</th><th>Unit</th><th>In stock</th><th>Received this month</th><th>Issued this month</th><th>Order at</th><th class=ob>Opening stock</th></tr>
{% for r in m.reg %}<tr data-item="{{r.id}}"><td>{{r.name}}</td><td>{{r.unit}}</td><td class=n{% if r.is_low %} style="color:#8a4b00"{% endif %}>{{n(r.stock) if r.stock is not none else '—'}}</td><td class=n>{{n(r.recv)}}</td><td class=n>{{n(r.iss)}}</td><td class=n>{{n(r.low) if r.low is not none else '—'}}</td><td class=ob><input name="o{{r.id}}" inputmode=decimal style="max-width:90px"></td></tr>
{% endfor %}{% if not m.reg %}<tr><td colspan=6 class=grey>No regular item yet.</td></tr>{% endif %}
</table></div></form>
<div style="margin:8px 0 0;font-size:13px"><details class=add><summary>+ Add a regular item</summary> <span style="color:#5A5A55">— each size its own item · unit</span>
<form method=post action="{{url_for('s1214_add')}}"><input type=hidden name=kind value=regular><input type=hidden name=place value=clinic><label>Name<input name=name required></label>
<label>Unit<input name=unit list=s568units value=piece style="max-width:100px"></label><button class="btn small">Add</button></form></details></div>
<p style="margin:8px 0 0;font-size:14px">{% if sets_url %}<a href="{{sets_url}}">The monthly sets — Reception · Medical · X-ray room · DTH lab ›</a>{% else %}The monthly sets — Reception · Medical · X-ray room · DTH lab{% endif %} <span style="color:#5A5A55;font-size:13px">· the Lab counts its own regular stationery each month (Sukhveer)</span></p>
</section>

<section id=s1214shelf>
<h2>4 · The Lab's own shelf — regular stationery</h2>
<p class=sub>Issued to the Lab from the main stock; Sukhveer counts this shelf with the printed items each month.</p>
<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;font-size:14px">
<tr><th>Item</th><th>Unit</th><th>Count{{' ' ~ m.shelf_day if m.shelf_day}}</th><th>Used last month</th></tr>
{% for r in m.shelf %}<tr data-item="{{r.id}}"><td>{{r.name}}</td><td>{{r.unit}}</td><td class=n><b>{{n(r.count) if r.count is not none else '—'}}</b></td><td class=n>{{n(r.used) if r.used is not none else '—'}}</td></tr>
{% endfor %}{% if not m.shelf %}<tr><td colspan=4 class=grey>No item on the Lab's shelf yet.</td></tr>{% endif %}
</table></div>
<div style="margin:8px 0 0;font-size:13px"><details class=add><summary>+ Add an item to the Lab shelf</summary> <span style="color:#5A5A55">— pick any item from the main stock list; it joins Sukhveer's count from the next month</span>
<form method=post action="{{url_for('s1214_shelf')}}"><label>Item<select name=item required><option value="">— pick —</option>{% for r in m.regular %}<option value="{{r.id}}">{{r.name}}</option>{% endfor %}</select></label>
<label>Name on the shelf (if different)<input name=label></label><button class="btn small">Add</button></form></details></div>
</section>

<section id=s1214recv>
<h2 style="font-size:17px">Received without an order or a challan</h2>
<p class=sub>Items can come without an order. Type what came: it adds to the stock now. If a challan or bill for the same goods comes later, Void this line so it is not counted twice. A new print of a numbered item is entered above, by its numbers.</p>
<details class=add id=s1214recvf><summary>+ Received (no order / no challan)</summary>
<form method=post action="{{url_for('s1214_recv')}}"><label>Item<select name=item required><option value="">— pick —</option>{% for r in m.nonnum %}<option value="{{r.id}}">{{r.name}} ({{r.unit}})</option>{% endfor %}</select></label>
<label>Quantity<input name=qty inputmode=decimal required style="max-width:100px"></label><label>Date<input type=date name=day value="{{m.today}}" required></label>
<label>Note<input name=note placeholder="from whom, why"></label><button class="btn small">Save</button></form></details>
{% if m.recvs or m.prints %}<details style="margin-top:8px;font-size:13px"><summary style="cursor:pointer">Lines entered here — received {{m.recvs|length}} · prints {{m.prints|length}}</summary>
<table style="font-size:13px;margin-top:6px">{% for x in m.recvs %}<tr{% if x.voided %} class=strike{% endif %}><td>{{x.day}}</td><td>{{x.item}}</td><td class=n>{{x.qty}} {{x.unit}}</td><td>{{x.note}}</td><td class=grey>{{x.who}}</td>
<td>{% if x.voided %}<span class=grey>voided{{' by ' ~ x.vby if x.vby}}</span>{% else %}<form method=post action="{{url_for('s1214_void')}}" style="margin:0"><input type=hidden name=what value=recv><input type=hidden name=id value="{{x.id}}"><button class="btn small danger">Void</button></form>{% endif %}</td></tr>{% endfor %}
{% for x in m.prints %}<tr{% if x.voided %} class=strike{% endif %}><td>{{x.day}}</td><td>{{x.item}}</td><td class=n>{{x['from']}}–{{x.to}}</td><td>print</td><td class=grey>{{x.who}}</td>
<td>{% if x.voided %}<span class=grey>voided</span>{% else %}<form method=post action="{{url_for('s1214_void')}}" style="margin:0"><input type=hidden name=what value=print><input type=hidden name=id value="{{x.id}}"><button class="btn small danger">Void</button></form>{% endif %}</td></tr>{% endfor %}</table></details>{% endif %}
</section>

<div style="background:#FFFFFF;border:1px solid #D9DCE1;border-radius:8px;padding:12px 14px;opacity:0.6;font-size:14px;margin-bottom:16px">
<b>Below, unchanged:</b> suppliers · to sort · Variety's account and monthly statement · the issues · the item list (with a 'Kind': numbered · counted · regular, and 'Where').
</div>
</div>
<script>(function(){var s=document.getElementById('s1214pitem'),f=document.getElementById('s1214pfrom');if(!s||!f)return;
s.addEventListener('change',function(){var o=s.options[s.selectedIndex];var v=o?o.getAttribute('data-next'):'';if(v)f.value=v;});})();</script>"""

S1214_KINDSEL_TPL = """<select name=kind title="Kind" style="max-width:150px">{% for k, w in kinds %}<option value="{{k}}"{% if k == kind %} selected{% endif %}>{{w}}</option>{% endfor %}</select><select name=place title="Where" style="max-width:100px">{% for k, w in wheres %}<option value="{{k}}"{% if k == place %} selected{% endif %}>{{w}}</option>{% endfor %}</select>"""


def s1214_top(db):
    m = s1214_model(db)
    return Markup(render_template_string(S1214_TOP_TPL, m=m, n=lambda x: _s1214_n(x) if x is not None else "—", wheres=WHERES_S1214,
                                         sets_url=(url_for("stationery_sets") if "stationery_sets" in AR.app.view_functions else "")))


def _s1214_kindsel(meta):
    def f(iid):
        k, w, _src, _seq = _s1214_kind(meta, iid) if iid else ("regular", "clinic", "", 0)
        return Markup(render_template_string(S1214_KINDSEL_TPL, kinds=KINDS_S1214, wheres=WHERES_S1214, kind=k, place=w))
    return f


# S1214 + S1215 (S789 fold): STOCK_TPL with the K1 page on top, Kind and Where in the item list, and the counts card's
# 'used since' / 'up by' lines -- the cut text written once.
S1214_STOCK_TPL = """{% if k1 %}{{k1}}{% else %}<h2 style="margin-bottom:4px">Stationery &amp; packaging — the stock</h2>
<p class=muted style="margin-top:0">{{label}} · general stationery tracked by quantity. Received comes from the challans, bills and estimate slips matched on the sorting desk (each paper once); issued from <a href="{{url_for('s568_issue')}}">Stationery diya</a>.</p>{% endif %}
<div class=card id=s585switch><form method=post action="{{url_for('s585_many')}}" style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:0"><input type=hidden name=on value="{{'0' if many else '1'}}">
<b style="font-size:14px">Many items on one screen</b> <span class=muted>— Stationery diya for the staff: every item on one screen, one Save. OFF = the one-item screen.</span>
<button style="padding:4px 10px;border-radius:12px;font-size:12px;background:{{'#2b6e4f' if many else '#8a97a5'}}" title="tap to switch {{'off' if many else 'on'}}">{{'ON' if many else 'OFF'}}</button></form></div>
{{flow_top}}
<div class="card s674" id=s674stockhead><b>3 · Clinic stock — the stock book</b> <span class=muted>— received · issued · in stock · counts · the item list, as before.</span></div>
<div class=card id=s568mixed><b>Mixed challans this month: {{inv.mixed}}</b> <span class=muted>— clinic and lab items on one paper; raise it with the supplier.</span></div>
{% if not k1 %}<div class=card style="overflow:auto"><table id=s568inv><tr><th>Item</th><th>In stock</th><th>Received this month</th><th>Issued this month ({% for k, w in places %}{{w}}{{' · ' if not loop.last}}{% endfor %})</th><th>Last rate paid</th><th>Agreed rate</th><th>Low at</th></tr>
{% for r in inv.rows if r.active %}<tr data-item="{{r.id}}"><td><b>{{r.name}}</b> <span class=muted>({{r.unit}})</span>{% if r.is_low %} <span class="badge amber" id=s568low{{r.id}}>low stock</span>{% endif %}{% if r.over %} <span class="badge amber">issued above stock</span>{% endif %}{% if r.pack %} <span class="badge amber" id=s624pack{{r.id}} title="a line of {{r.pack|join(', ')}} may be in single pieces, not {{r.unit}}">check the quantity ({{r.pack|join(', ')}})</span>{% endif %}</td>
<td class=s568stock>{{q(r.stock)}}</td><td>{{q(r.recv)}}</td><td>{% for k, w in places %}{{q(r.by_place[k])}}{{' · ' if not loop.last}}{% endfor %}</td>
<td>{{rs(r.last_rate) if r.last_rate is not none else '—'}}{% if r.last_stamp %} <span class=muted>({{r.last_stamp}})</span>{% endif %}</td><td>{{rs(r.rate) if r.rate is not none else '—'}}</td><td>{{q(r.low) if r.low is not none else '—'}}</td></tr>{% endfor %}
{% if not active_n %}<tr><td colspan=7 class=muted>No item on the list yet — add one below, or “Add to the list” from a challan line on the sorting desk.</td></tr>{% endif %}</table></div>{% endif %}
<div class=card><b>Count</b> <span class=muted>— type what is on the shelf for any items (leave the rest empty). The first count of an item is its opening stock; a later count records any difference as “not accounted for” and sets the stock to the count.</span>
<form method=post action="{{url_for('s568_count')}}" style="margin-top:8px"><input type=hidden name=back value=stock>
<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:6px 14px">{% for r in inv.rows if r.active %}<label style="margin:0">{{r.name}} <span class=muted>({{r.unit}})</span><input name="c{{r.id}}" inputmode=decimal style="max-width:120px"></label>{% endfor %}</div>
<button class="btn small" style="margin-top:8px">Save the count</button></form></div>
{% macro s585row(x) %}<tr data-move="{{x.id}}"{% if x.voided %} class=s585v{% endif %}><td class=s>{{'no date' if x.hist else dmy(x.day)}}</td><td class=s>{{x.item}}</td><td class=s>{{q(x.qty)}} {{x.unit}}</td><td class=s>{{x.place}}</td><td class="s muted">{{x.who}}</td>
<td>{% if x.over %}<span class="badge amber">above stock ({{q(x.before)}} then)</span> {% endif %}{% if x.hist %}<span class=muted>from Shavez's sheet</span> {% endif %}{% if x.pre and not x.voided and not x.hist %}<span class=muted>before the latest count</span>{% endif %}</td>
<td>{% if x.voided %}<span class=muted>voided{{' by ' ~ x.vby if x.vby}} {{x.vat}}</span>{% else %}<form method=post action="{{url_for('s585_void')}}" style="margin:0" onsubmit="return confirm('Void this issue? It stays on the page, struck through.')"><input type=hidden name=id value="{{x.id}}"><button class="btn small danger">Void</button></form>{% endif %}</td></tr>{% endmacro %}
<style>.s585v td.s{text-decoration:line-through;color:#8a97a5}</style>
<div class=card id=s585issues><b>This month's issues</b> <span class=muted>— Void corrects a wrong line: it stays here, struck through, and leaves the stock. Voiding an issue made before the latest count does not change the stock — the count stands.</span>
{% if inv.issues %}<div style="overflow:auto"><table><tr><th>Day</th><th>Item</th><th>Quantity</th><th>To</th><th>By</th><th></th><th></th></tr>
{% for x in inv.issues %}{{s585row(x)}}{% endfor %}</table></div>{% else %}<p class=muted>None yet.</p>{% endif %}</div>
<details class=card id=s585older><summary><b>Show all issues</b> <span class=muted>— the earlier months ({{inv.older|length}})</span></summary>
{% if inv.older %}<div style="overflow:auto"><table><tr><th>Day</th><th>Item</th><th>Quantity</th><th>To</th><th>By</th><th></th><th></th></tr>
{% for x in inv.older %}{{s585row(x)}}{% endfor %}</table></div>{% else %}<p class=muted>None.</p>{% endif %}</details>
{% if inv.history %}<details class=card id=s585hist><summary><b>Earlier issues — from Shavez's sheet (no date)</b> <span class=muted>({{inv.history|length}}) — issued before the opening count: not in this month's figures, and they do not change the stock</span></summary>
<div style="overflow:auto"><table><tr><th>Day</th><th>Item</th><th>Quantity</th><th>To</th><th>By</th><th></th><th></th></tr>
{% for x in inv.history %}{{s585row(x)}}{% endfor %}</table></div></details>{% endif %}
<div class=card><b>Counts this month</b>{% if inv.counts %}<table><tr><th>Day</th><th>Item</th><th>Counted</th><th></th><th>By</th></tr>
{% for x in inv.counts %}<tr><td>{{dmy(x.day)}}</td><td>{{x.item}}</td><td>{{q(x.counted)}} {{x.unit}}</td><td>{% if x.opening %}opening stock{% elif x.printed and x.diff and x.diff < 0 %}used since the count before: {{q(-x.diff)}} {{x.unit}}{% elif x.printed and x.diff and x.diff > 0 %}up by {{q(x.diff)}} {{x.unit}} — a new print came{% elif x.diff and (x.diff|abs) > 0.0001 %}not accounted for: {{q(x.diff)}} {{x.unit}}{% else %}matches the stock{% endif %}</td><td class=muted>{{x.who}}</td></tr>{% endfor %}</table>{% else %}<p class=muted>None this month.</p>{% endif %}</div>
<div class=card><b>The papers that fed the stock this month</b>{% if inv.fed %}<ul style="margin:6px 0 0">{% for f in inv.fed %}<li><a href="{{href(f.bid)}}">{{f.stamp}}</a> · {{f.vendor or 'supplier not read'}} · {{f.kind}} · {{f.n}} line{{'' if f.n==1 else 's'}}</li>{% endfor %}</ul>{% else %}<p class=muted>None this month.</p>{% endif %}</div>
{{flow_bottom}}
<div class=card id=s568items><b>The item list</b> <span class=muted>— edited in place; an item with moves is retired, never deleted.</span>
<form method=post action="{{url_for('s568_item')}}" style="display:flex;flex-wrap:wrap;gap:6px;align-items:flex-end;margin:8px 0"><input type=hidden name=do value=add>
<label style="margin:0">Name<input name=name required style="max-width:220px"></label><label style="margin:0">Unit<input name=unit list=s568units value=pack style="max-width:100px"></label>
<label style="margin:0">Agreed rate ₹<input name=rate inputmode=decimal style="max-width:100px"></label><label style="margin:0">Low at<input name=low inputmode=decimal style="max-width:80px"></label>{% if kindsel %}{{kindsel(0)}}{% endif %}<button class="btn small">+ Add item</button></form>
<datalist id=s568units>{% for u in units %}<option value="{{u}}">{% endfor %}</datalist>
{% for r in inv.rows %}<form method=post action="{{url_for('s568_item')}}" style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:4px 0;{{'opacity:.6' if not r.active}}"><input type=hidden name=id value="{{r.id}}">
<input name=name value="{{r.name}}" style="max-width:220px"><input name=unit value="{{r.unit}}" list=s568units style="max-width:100px"><input name=rate value="{{plain(r.rate)}}" inputmode=decimal style="max-width:100px" placeholder="rate"><input name=low value="{{plain(r.low)}}" inputmode=decimal style="max-width:80px" placeholder="low at">
{% if kindsel %}{{kindsel(r.id)}}{% endif %}<button class="btn small" name=do value=edit>Save</button>{% if r.active %}{% if r.used %}<button class="btn small" name=do value=retire>Retire</button>{% else %}<button class="btn small" name=do value=delete>Delete</button>{% endif %}{% else %}<span class=muted>retired</span> <button class="btn small" name=do value=restore>Bring back</button>{% endif %}</form>{% endfor %}</div>"""


# S789 fold: step 2 of stock_page(), bound once under the name the layer after it calls
def _s1356_stock_page_old():                                                     # (S1214: re-bound -- the K1 page on top)
    if S1214_STOCK_TPL is None:
        return _s1214_stock_page_old()
    db = AR.get_db()
    try:
        k1 = s1214_top(db)
        ks = _s1214_kindsel(s1214_meta(db))
    except Exception as ex:                                          # noqa: BLE001
        print("stationery S1214: the K1 page failed (%r) -- the old page is served" % ex, file=sys.stderr)
        return _s1214_stock_page_old()
    ym = _ym()
    inv = inventory(db, ym)
    ctx = flow_ctx(db, ym)
    return AR.page(S1214_STOCK_TPL, inv=inv, label=AR._month_label(ym), places=PLACES, units=UNITS, q=lambda x: _plain(x) if x is not None else "—",
                   rs=rs, plain=_plain, href=_href, dmy=_dmy, active_n=len([r for r in inv["rows"] if r["active"]]), many=many_on(db),
                   flow_top=flow_top(db, ym, ctx), flow_bottom=flow_bottom(db, ym, ctx), k1=k1, kindsel=ks,
                   flow=AR._flow("Stationery", url_for("s551_desk") if "s551_desk" in AR.app.view_functions else url_for("bills_list")))


def item_post():                                                      # (S1214: re-bound -- the old Save, then Kind and Where)
    resp = _s1214_item_post_old()
    f = request.form
    k, w = (f.get("kind") or "").strip(), (f.get("place") or "").strip()
    if k not in KIND_WORD_S1214 or w not in WHERE_WORD_S1214:
        return resp
    db = AR.get_db()
    try:
        do = (f.get("do") or "").strip()
        iid = 0
        if do == "edit":
            iid = int(f.get("id") or 0)
        elif do == "add":
            nm = norm(re.sub(r"\s+", " ", f.get("name") or "").strip()[:120])
            iid = next((i["id"] for i in item_rows(db, active_only=True) if norm(i["name"]) == nm), 0)
        if iid and _s1214_set_meta(db, iid, k, w):
            db.commit()
    except (ValueError, sqlite3.Error):
        db.rollback()
    return resp


# ---------------------------------------------------------------- the K1 posts (the owner)
def _s1214_back(anchor):
    return redirect(url_for("s568_stock") + "#" + anchor)


def _s1214_int(v):
    try:
        s = str(v or "").replace(",", "").strip()
        return int(s) if re.fullmatch(r"\d{1,9}", s) else None
    except ValueError:
        return None


# S789 fold: the first s1214_print_post(), bound once under the name the layer after it calls
def _s1260_print_old():
    db = AR.get_db()
    f = request.form
    try:
        iid = int(f.get("item") or 0)
    except ValueError:
        iid = 0
    it = next((i for i in item_rows(db, active_only=True) if i["id"] == iid), None)
    a, b, day = _s1214_int(f.get("from_no")), _s1214_int(f.get("to_no")), _s1214_day(f.get("day"))
    if it is None or _s1214_kind(s1214_meta(db), iid)[0] != "numbered":
        flash("Pick a numbered item. Nothing was saved.")
    elif a is None or b is None or b < a:
        flash("Type the first and the last number of the print (the last not below the first). Nothing was saved.")
    elif day is None:
        flash("Type the date the print came. Nothing was saved.")
    else:
        clash = db.execute("SELECT from_no, to_no FROM stk_print WHERE item_id=? AND voided_at='' AND NOT (to_no<? OR from_no>?) LIMIT 1",
                           (iid, a, b)).fetchone()
        if clash:
            flash("%s %d–%d is already entered (%d–%d). Nothing was saved." % (it["name"], a, b, clash[0], clash[1]))
        else:
            cur = db.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, by_whom, at) VALUES(?,?,?,?,?,?)", (iid, a, b, day, _who(), _now()))
            _audit(db, "stationery_print", {"id": cur.lastrowid, "item": iid, "from": a, "to": b, "day": day})
            db.commit()
            flash("Saved: %s %d–%d (%s slips), came %s." % (it["name"], a, b, _grp(b - a + 1), _dmy(day)))
    return _s1214_back("s1214num")


def s1214_add_post():
    db = AR.get_db()
    f = request.form
    k, w = (f.get("kind") or "").strip(), (f.get("place") or "clinic").strip()
    if k not in KIND_WORD_S1214 or w not in WHERE_WORD_S1214:
        abort(400)
    unit = re.sub(r"\s+", " ", f.get("unit") or "").strip()[:30] or ("book" if k == "numbered" else "piece")
    try:
        iid, made = add_item(db, f.get("name"), unit, None, None)
        _s1214_set_meta(db, iid, k, w)
        db.commit()
        nm = re.sub(r"\s+", " ", f.get("name") or "").strip()[:120]
        flash(("Added: %s — %s, %s." if made else "%s is already on the list — now %s, %s.") % (nm, KIND_WORD_S1214[k].lower(), WHERE_WORD_S1214[w]))
    except ValueError as e:
        db.rollback()
        flash(str(e))
    return _s1214_back({"numbered": "s1214num", "counted": "s1214cnt"}.get(k, "s1214reg"))


def s1214_shelf_post():
    db = AR.get_db()
    try:
        iid = int(request.form.get("item") or 0)
    except ValueError:
        iid = 0
    it = next((i for i in item_rows(db, active_only=True) if i["id"] == iid), None)
    if it is None:
        flash("Pick an item from the main stock. Nothing was saved.")
        return _s1214_back("s1214shelf")
    label = re.sub(r"\s+", " ", request.form.get("label") or "").strip()[:120]
    if db.execute("SELECT 1 FROM stk_shelf WHERE item_id=? AND place='lab'", (iid,)).fetchone():
        flash("%s is already on the Lab's shelf." % it["name"])
        return _s1214_back("s1214shelf")
    db.execute("INSERT INTO stk_shelf(item_id, place, label, from_day, by_whom, at) VALUES(?,?,?,?,?,?)",
               (iid, "lab", label, _today().isoformat(), _who(), _now()))
    _audit(db, "stationery_shelf", {"item": iid, "label": label})
    db.commit()
    flash("On the Lab's shelf: %s — Sukhveer counts it from the next month." % (label or it["name"]))
    return _s1214_back("s1214shelf")


def s1214_open_post():
    """The owner's opening stock on a date: one count per typed box, at that day's end (23:59:59 IST) -- what came in and went out
    after that day is counted on top (the stock book's own rule). The old counts stay as history; audited with his name."""
    db = AR.get_db()
    f = request.form
    day = _s1214_day(f.get("day"))
    if day is None or day > _today().isoformat():
        flash("Type the date of the opening stock (not a future day). Nothing was saved.")
        return _s1214_back("s1214reg")
    got, bad = {}, []
    regs = {i["id"] for i in item_rows(db, active_only=True) if _s1214_kind(s1214_meta(db), i["id"])[0] == "regular"}
    for k, v in f.items():
        if k.startswith("o") and k[1:].isdigit() and str(v).strip():
            n = _num(v)
            if n is None or n < 0:
                bad.append(v)
            elif int(k[1:]) in regs:
                got[int(k[1:])] = n
    if bad:
        flash("“%s” is not a number. Nothing was saved." % str(bad[0])[:20])
        return _s1214_back("s1214reg")
    if not got:
        flash("Nothing typed — nothing saved.")
        return _s1214_back("s1214reg")
    ts = _s1214_ts(day, 23, 59, 59)
    book = stock_book(db)
    for iid, n in sorted(got.items()):
        had = db.execute("SELECT 1 FROM stationery_count WHERE item_id=? LIMIT 1", (iid,)).fetchone() is not None
        before = book.get(iid, {"stock": 0.0})["stock"]
        db.execute("INSERT INTO stationery_count(item_id, counted, stock_before, diff, opening, day, ts, by_whom, at) VALUES(?,?,?,?,?,?,?,?,?)",
                   (iid, n, before, n - before, 0 if had else 1, day, ts, _who(), _now()))
        _audit(db, "stationery_opening", {"item": iid, "counted": n, "before": before, "day": day})
    db.commit()
    flash("Opening stock saved as on %s for %d item%s." % (_dmy(day), len(got), "" if len(got) == 1 else "s"))
    return _s1214_back("s1214reg")


def s1214_recv_post():
    """His word 16:15 IST 11-Dec: items can come without an order -- one line, dated, added to the stock as a paper's line is."""
    db = AR.get_db()
    f = request.form
    try:
        iid = int(f.get("item") or 0)
    except ValueError:
        iid = 0
    it = next((i for i in item_rows(db, active_only=True) if i["id"] == iid), None)
    q, day = _num(f.get("qty")), _s1214_day(f.get("day"))
    if it is None:
        flash("Pick the item that came. Nothing was saved.")
    elif _s1214_kind(s1214_meta(db), iid)[0] == "numbered":
        flash("%s is numbered — enter the print by its numbers (A new print came). Nothing was saved." % it["name"])
    elif q is None or q <= 0:
        flash("Type how many came. Nothing was saved.")
    elif day is None or day > _today().isoformat():
        flash("Type the day it came (not a future day). Nothing was saved.")
    else:
        ts = time.time() if day == _today().isoformat() else _s1214_ts(day)
        note = re.sub(r"\s+", " ", f.get("note") or "").strip()[:160]
        cur = db.execute("INSERT INTO stk_recv(item_id, qty, day, ts, note, by_whom, at) VALUES(?,?,?,?,?,?,?)", (iid, q, day, ts, note, _who(), _now()))
        _audit(db, "stationery_recv_nopaper", {"id": cur.lastrowid, "item": iid, "qty": q, "day": day})
        db.commit()
        flash("Saved: %s %s %s received %s (no order / no challan). In stock now: %s." % (it["name"], _plain(q), it["unit"] or "", _dmy(day),
                                                                                       _plain(stock_of(db, iid))))
    return _s1214_back("s1214recv")


def s1214_void_post():
    db = AR.get_db()
    what = request.form.get("what") or ""
    t = {"recv": "stk_recv", "print": "stk_print"}.get(what)
    try:
        lid = int(request.form.get("id") or 0)
    except ValueError:
        lid = 0
    if t is None:
        abort(400)
    n = db.execute("UPDATE %s SET voided_at=?, voided_by=? WHERE id=? AND voided_at=''" % t, (_now(), _who(), lid)).rowcount
    if n:
        _audit(db, "stationery_%s_voided" % what, {"id": lid})
        db.commit()
        flash("Voided — the line stays, struck through, and no longer counts.")
    else:
        flash("That line is not there or was already voided — nothing changed.")
    return _s1214_back("s1214recv")


# ---------------------------------------------------------------- the installer's data step: the staff sheet, once
# (old exact name, new name or None, kind, where, src, seq) -- the items already on the list
S1214_EXISTING = (("OPD slip book", "OPD slip", "numbered", "clinic", "opd", 1),
                  ("xray slip book", "X-ray / procedure slip", "numbered", "clinic", "xp", 3),
                  ("X-ray envelope 8.5 x 10.5", "X-ray envelope small (8x10)", "counted", "xray", "env_small", 26),
                  ("NK AYUSHMAN PAD", "NK Ayushman pad", "counted", "lab", "", 29),
                  ("A4 paper (75 gsm)", None, "regular", "clinic", "", 41), ("Register 192 pages", None, "regular", "clinic", "", 42),
                  ("Register 104 pages", None, "regular", "clinic", "", 43), ("Register 72 pages", None, "regular", "clinic", "", 44),
                  ("Copy — Classmate 72 pages (24 x 18 cm)", None, "regular", "clinic", "", 46),
                  ("Small copy — Anmol 96 pages (24 x 18 cm)", None, "regular", "clinic", "", 47),
                  ("File folder DC-217", None, "regular", "clinic", "", 48), ("Ring file RBU-400", None, "regular", "clinic", "", 49),
                  ("Clear bag (premium)", None, "regular", "clinic", "", 50), ("Clear bag (economy)", None, "regular", "clinic", "", 51),
                  ("Cheque book folder (small clear bag)", None, "regular", "clinic", "", 52), ("Token, plain", None, "regular", "clinic", "", 53))
# (name, unit, kind, where, src, seq) -- the new items of the mock-up
S1214_NEW = (("Receipt book — Clinic", "book", "numbered", "clinic", "", 2), ("Booking slip", "book", "numbered", "lab", "lab_booking", 4),
             ("Receipt book — NK", "book", "numbered", "lab", "nk_receipt", 5), ("Carry bags", "bundle", "counted", "clinic", "", 21),
             ("Address card (Hindi) — Dr. MK", "piece", "counted", "clinic", "", 22), ("Visiting card — Dr. MK", "piece", "counted", "clinic", "", 23),
             ("Visiting card — Dr Bhawna", "piece", "counted", "clinic", "", 24),
             ("X-ray envelope large (11x14)", "piece", "counted", "xray", "env_large", 25),
             ("NK report pad", "sheet", "counted", "lab", "", 27), ("NK report envelope", "piece", "counted", "lab", "", 28),
             ("Expense copy", "piece", "regular", "clinic", "", 45))
S1214_DAYS = ("2026-06-30", "2026-07-30", "2026-08-30", "2026-10-01", "2026-11-01", "2026-12-06")
# the staff sheet MONTHLY_STATIONARY_RECORD (Dr. Bhawna's and Dr. M K's pages), column by column; a text is kept as written
S1214_COUNTS = (("X-ray envelope large (11x14)", (400, 250, 200, 30, 350, 100)),          # INV X-RAY 11X14
                ("X-ray envelope small (8x10)", (350, 300, 250, 230, 180, 160)),           # INV X-RAY 8X10
                ("NK report pad", (3600, 2800, 1500, 500, 3800, 2500)),                    # REPORT PED SUGAR VALE
                ("NK report envelope", (200, 1000, 800, 500, 300, 200)),                    # ENV
                ("Carry bags", (None, None, None, "30 kg", 3, 2)))                          # BEG ('3 BANDAL', '2 BANDAL')
S1214_SHELF = (("Register 104 pages", "Register 104 page (CA register)", (None, None, None, 7, 5, 4)),     # CA REGISTER
               ("Expense copy", "", (None, None, None, 2, 1, 1)))                                         # EX COPY ('2 COPY')
S1214_RECV = (("NK Ayushman pad", 1000, "2026-12-07", "no challan yet"),)                                 # the mock-up, his word S671


def s1214_seed(db_path, out=print):
    """ONE transaction (BEGIN IMMEDIATE), once (SEED_KEY_S1214): kinds and where, the renames, the new items, the staff sheet's
    counts (only for an item with no count yet), the Lab shelf, the NK Ayushman pad's 1000. The stock of every item the plan does not
    name is read before and after -- any difference rolls everything back. Returns 0 / 1."""
    con = sqlite3.connect(db_path, timeout=30)
    con.row_factory = sqlite3.Row
    con.isolation_level = None
    try:
        ensure(con)
        con.execute("BEGIN IMMEDIATE")
        if _setting(con, SEED_KEY_S1214, None) is not None:
            out("seed: already done (%s is set) -- nothing written" % SEED_KEY_S1214)
            con.execute("ROLLBACK")
            return 0
        at = _now()
        named = set()
        before = stock_book(con)
        act = {i["name"]: i for i in item_rows(con, active_only=True)}
        w = {"meta": 0, "renamed": 0, "new": 0, "counts": 0, "texts": 0, "shelf": 0, "shelfc": 0, "recv": 0}
        for old, new, k, pl, src, seq in S1214_EXISTING:
            it = act.get(old) or (act.get(new) if new else None)
            if it is None:
                out("seed: skipped -- no active item named '%s'" % old)
                continue
            if new and it["name"] == old:
                if new in act:
                    out("seed: '%s' not renamed -- '%s' is already on the list" % (old, new))
                else:
                    con.execute("UPDATE stationery_item SET name=? WHERE id=?", (new, it["id"]))
                    con.execute("INSERT INTO desk_audit(at, who, action, detail) VALUES(?,?,?,?)",
                                (at, SEED_BY_S1214, "stationery_item_changed", json.dumps({"id": it["id"], "from": {"name": old}, "to": {"name": new}}, ensure_ascii=False)))
                    act[new] = dict(it, name=new)
                    w["renamed"] += 1
            if _s1214_set_meta(con, it["id"], k, pl, src, seq, who=SEED_BY_S1214):
                w["meta"] += 1
        for name, unit, k, pl, src, seq in S1214_NEW:
            it = act.get(name)
            if it is None:
                cur = con.execute("INSERT INTO stationery_item(name, unit, active, made_by, made_at) VALUES(?,?,1,?,?)", (name, unit, SEED_BY_S1214, at))
                it = {"id": cur.lastrowid, "name": name, "unit": unit}
                act[name] = it
                w["new"] += 1
            named.add(it["id"])
            if _s1214_set_meta(con, it["id"], k, pl, src, seq, who=SEED_BY_S1214):
                w["meta"] += 1
        for name, vals in S1214_COUNTS:
            it = act.get(name)
            if it is None:
                out("seed: counts skipped -- no item '%s'" % name)
                continue
            if con.execute("SELECT 1 FROM stationery_count WHERE item_id=? LIMIT 1", (it["id"],)).fetchone():
                out("seed: counts skipped -- '%s' is counted already (its counts stand)" % name)
                continue
            named.add(it["id"])
            prev = None
            for d, v in zip(S1214_DAYS, vals):
                if v is None:
                    continue
                if isinstance(v, str):
                    con.execute("INSERT INTO stk_hist(item_id, day, text, why) VALUES(?,?,?,?)", (it["id"], d, v, "the staff sheet"))
                    w["texts"] += 1
                    continue
                con.execute("INSERT INTO stationery_count(item_id, counted, stock_before, diff, opening, day, ts, by_whom, at) VALUES(?,?,?,?,?,?,?,?,?)",
                            (it["id"], float(v), prev, (float(v) - prev) if prev is not None else None, 1 if prev is None else 0, d, _s1214_ts(d),
                             SEED_BY_S1214, at))
                prev = float(v)
                w["counts"] += 1
        for name, label, vals in S1214_SHELF:
            it = act.get(name)
            if it is None:
                out("seed: shelf skipped -- no item '%s'" % name)
                continue
            if not con.execute("SELECT 1 FROM stk_shelf WHERE item_id=? AND place='lab'", (it["id"],)).fetchone():
                con.execute("INSERT INTO stk_shelf(item_id, place, label, from_day, by_whom, at) VALUES(?,?,?,?,?,?)",
                            (it["id"], "lab", label, S1214_DAYS[3], SEED_BY_S1214, at))
                w["shelf"] += 1
            if con.execute("SELECT 1 FROM stk_shelf_count WHERE item_id=? AND place='lab' LIMIT 1", (it["id"],)).fetchone():
                continue
            for d, v in zip(S1214_DAYS, vals):
                if v is not None:
                    con.execute("INSERT INTO stk_shelf_count(item_id, place, counted, day, ts, by_whom, at) VALUES(?,?,?,?,?,?,?)",
                                (it["id"], "lab", float(v), d, _s1214_ts(d), SEED_BY_S1214, at))
                    w["shelfc"] += 1
        for name, q, d, note in S1214_RECV:
            it = act.get(name)
            if it is None:
                out("seed: received skipped -- no item '%s'" % name)
                continue
            named.add(it["id"])
            if not con.execute("SELECT 1 FROM stk_recv WHERE item_id=? AND day=? AND qty=?", (it["id"], d, float(q))).fetchone():
                con.execute("INSERT INTO stk_recv(item_id, qty, day, ts, note, by_whom, at) VALUES(?,?,?,?,?,?,?)",
                            (it["id"], float(q), d, _s1214_ts(d), note, SEED_BY_S1214, at))
                w["recv"] += 1
        after = stock_book(con)
        moved = sorted(i for i in before if i not in named and abs(before[i]["stock"] - after.get(i, {"stock": 0.0})["stock"]) > 1e-9)
        if moved:
            con.execute("ROLLBACK")
            out("seed: REFUSED -- the stock of an item the plan does not name changed (%s); rolled back, nothing written" % moved)
            return 1
        con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (SEED_KEY_S1214, json.dumps(w) + " " + at))
        con.execute("INSERT INTO desk_audit(at, who, action, detail) VALUES(?,?,?,?)", (at, SEED_BY_S1214, "stationery_s1214_seed", json.dumps(w)))
        con.execute("COMMIT")
        out("seed: kinds %(meta)d . renamed %(renamed)d . new items %(new)d . counts %(counts)d (+%(texts)d as written) . "
            "Lab shelf %(shelf)d items, %(shelfc)d counts . received without a paper %(recv)d" % w)
        out("seed: the stock of every other item before = after (%d items)" % len([i for i in before if i not in named]))
        return 0
    except Exception:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise
    finally:
        con.close()


def s1214_unseed(db_path, out=print):
    """The undo's data step: the renames put back (from the seed's own audit lines); the items it made retired (kept, never deleted).
    The counts, the shelf and the received line stay as history (the old page reads the counts as before)."""
    con = sqlite3.connect(db_path, timeout=30)
    try:
        n = 0
        for (d,) in con.execute("SELECT detail FROM desk_audit WHERE who=? AND action='stationery_item_changed'", (SEED_BY_S1214,)).fetchall():
            x = json.loads(d)
            n += con.execute("UPDATE stationery_item SET name=? WHERE id=? AND name=?", (x["from"]["name"], x["id"], x["to"]["name"])).rowcount
        r = con.execute("UPDATE stationery_item SET active=0 WHERE made_by=? AND active=1", (SEED_BY_S1214,)).rowcount
        con.commit()
    finally:
        con.close()
    out("unseed: %d name(s) put back . %d item(s) the seed made retired (kept)" % (n, r))
    return 0


S1214_ON = S1214_STOCK_TPL is not None


# ============================================================================================== S1215_STATIONERY_SETS_ORDER (K2)
# S1215_STATIONERY_SETS_ORDER -- K2 of the stationery build (S673, 11-Dec-2026). The owner's OK 15:30 IST 11-Dec on the mock-up
# https://claude.ai/artifact/XA5FWDLgtbYxWQ7YHMdMJK, boards Sets and Order (FINAL), his order of 16:08 (K1 -> K2 -> K4 -> K3) and his
# word 16:15 ("items can come without orders also; ad hoc issue of items might be needed, so system shd allow it").
#   /stationery/sets   the monthly sets: Reception, Sanjeevni (medical), X-ray room, DTH lab -- one 'Issue <month>'s set' tap issues
#                      exactly the listed items from the main stock (through issue(), one transaction); the DTH lab's set takes extra
#                      quantities that month; 'Ad hoc issue' (Stationery diya) for anything occasional; the Lab (NK, main) has no set:
#                      its issues this month, and its shelf counted monthly (used = last count + issued - this count). DTH lab is a place.
#   /stationery/order  the demand order: every item at or below its 'Order at' ticked with a suggested quantity (two months' use less
#                      what is there; blank when the use is not known); a numbered item gets its next numbers (printed up to + 1);
#                      '+ Add any item'; the message as the mock-up; Copy and Print keep the order first. 'Send from the reception phone'
#                      is the reception phone's queue -- the Sanjeevni chat's (asked; not touched): shown, switched off, until it joins.
#                      Kept orders: what is still to come, matched by item against what came after the order's day.
#   Also: the old 'Counts this month' card says 'used since the count before' for a printed item (not 'not accounted for'); the Lab
#   shelf's 'used last month' counts the issues to the Lab between the two counts (the Sets board's rule).
S1215 = "S1215"
S1215_ON = False
SETS_S1215 = (('reception', 'Reception'), ('sanjeevni', 'Sanjeevni (medical)'), ('xray', 'X-ray room'), ('dth', 'DTH lab'), ('lab', 'Lab (NK)'))    # S1215 + S1260's Lab (NK) (S789 fold: the final value once)
SET_WORD_S1215 = dict(SETS_S1215)
ORDER_HEAD_S1215 = "Dr Manoj Agarwal Clinic order"
DDL_S1215 = (
    "CREATE TABLE IF NOT EXISTS stk_set(id INTEGER PRIMARY KEY, place TEXT NOT NULL, item_id INTEGER NOT NULL, qty REAL NOT NULL, "
    "by_whom TEXT, at TEXT, removed_at TEXT NOT NULL DEFAULT '', removed_by TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS stk_set_issue(id INTEGER PRIMARY KEY, place TEXT NOT NULL, ym TEXT NOT NULL, day TEXT NOT NULL, "
    "moves TEXT NOT NULL DEFAULT '[]', by_whom TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS stk_order(id INTEGER PRIMARY KEY, day TEXT NOT NULL, supplier TEXT NOT NULL DEFAULT 'Variety Stationers', "
    "lines TEXT NOT NULL DEFAULT '[]', text TEXT NOT NULL DEFAULT '', how TEXT NOT NULL DEFAULT '', by_whom TEXT, at TEXT, "
    "closed_at TEXT NOT NULL DEFAULT '', closed_by TEXT NOT NULL DEFAULT '')",
)


def _s1215_ts_of(day):
    return _s1214_ts(day, 0, 0, 0)


def _s1215_issued_lab(db, t0, t1):
    """{item id: qty} issued to the Lab with t0 < ts <= t1 (voided and Shavez's undated sheet lines left out)."""
    out = {}
    for r in _s1214_rows(db, "SELECT item_id, qty, ts FROM stationery_move WHERE place='lab' AND voided_at='' AND COALESCE(by_whom,'')<>?", (HISTORY_BY,)):
        if (t0 is None or r["ts"] > t0) and (t1 is None or r["ts"] <= t1):
            out[r["item_id"]] = out.get(r["item_id"], 0) + (r["qty"] or 0)
    return out


def s1215_lab_shelf(db):
    """The Sets board's Lab table: the shelf counts (the last three days), issued since the last count, used last month
    (= the count before + issued between - the last count)."""
    sc = _s1214_rows(db, "SELECT * FROM stk_shelf_count WHERE place='lab' ORDER BY ts, id")
    days = sorted({c["day"] for c in sc})[-3:]
    byid = {i["id"]: i for i in item_rows(db)}
    rows = []
    for s in _s1214_rows(db, "SELECT * FROM stk_shelf WHERE place='lab' ORDER BY rowid"):
        it = byid.get(s["item_id"])
        if it is None:
            continue
        cs = [c for c in sc if c["item_id"] == s["item_id"]]
        last = cs[-1] if cs else None
        prev = cs[-2] if len(cs) > 1 else None
        since = _s1215_issued_lab(db, last["ts"] if last else None, None).get(s["item_id"], 0)
        used = None
        if last and prev:
            u = prev["counted"] + _s1215_issued_lab(db, prev["ts"], last["ts"]).get(s["item_id"], 0) - last["counted"]
            used = u if u >= 0 else None
        cells = []
        for d in days:
            on = [c for c in cs if c["day"] == d]
            cells.append(on[-1]["counted"] if on else None)
        rows.append({"id": it["id"], "name": s["label"] or it["name"], "cells": cells, "since": since, "used": used,
                     "count": last["counted"] if last else None})
    return {"days": [_dmy(d)[:5] for d in days], "rows": rows}


# S789 fold: step 2 of s1214_model(), bound once under the name the layer after it calls
def _s1260_model_old(db):                                                  # (S1215: re-bound -- the shelf's 'used' counts the issues)
    m = _s1215_model_old(db)
    ls = {r["id"]: r for r in s1215_lab_shelf(db)["rows"]}
    for r in m["shelf"]:
        if r["id"] in ls:
            r["used"] = ls[r["id"]]["used"]
    return m


# ---------------------------------------------------------------- the old counts card: a printed item's drop is use


def inventory(db, ym):                                                # (S1215: re-bound -- each count knows its item's kind)
    inv = _s1215_inventory_old(db, ym)
    meta = s1214_meta(db)
    kinds = {i["name"]: _s1214_kind(meta, i["id"])[0] for i in item_rows(db)}
    for x in inv["counts"]:
        x["printed"] = kinds.get(x["item"]) in ("counted", "numbered")
    return inv


# ---------------------------------------------------------------- the sets
# S789 fold: the first s1215_sets(), bound once under the name the layer after it calls
def _s1260_sets_old(db, ym=None):
    ym = ym or _ym()
    byid = {i["id"]: i for i in item_rows(db)}
    lines = _s1214_rows(db, "SELECT * FROM stk_set WHERE removed_at='' ORDER BY id")
    done = {r["place"]: r for r in _s1214_rows(db, "SELECT * FROM stk_set_issue WHERE ym=? AND voided_at='' ORDER BY id", (ym,))}
    book = stock_book(db)
    out = []
    for k, w in SETS_S1215:
        ls = []
        for l in lines:
            it = byid.get(l["item_id"])
            if l["place"] != k or it is None:
                continue
            ls.append({"id": l["id"], "item_id": it["id"], "name": it["name"], "unit": it["unit"], "qty": l["qty"], "active": bool(it["active"]),
                       "stock": book.get(it["id"], {"stock": 0.0})["stock"]})
        d = done.get(k)
        out.append({"key": k, "word": w, "lines": ls, "issued": _dmy(d["day"]) if d else "", "issue_id": d["id"] if d else 0,
                    "short": [l["name"] for l in ls if l["active"] and l["qty"] > l["stock"] + 1e-9]})
    lab = [{"name": (byid.get(r["item_id"]) or {}).get("name", "?"), "unit": (byid.get(r["item_id"]) or {}).get("unit", ""), "qty": r["q"]}
           for r in _s1214_rows(db, "SELECT item_id, SUM(qty) AS q FROM stationery_move WHERE place='lab' AND voided_at='' AND substr(day,1,7)=? "
                                    "AND COALESCE(by_whom,'')<>? GROUP BY item_id", (ym, HISTORY_BY))]
    return {"sets": out, "lab": lab, "month": datetime.date(int(ym[:4]), int(ym[5:7]), 1).strftime("%B"), "ym": ym,
            "regular": [{"id": i["id"], "name": i["name"], "unit": i["unit"]} for i in item_rows(db, active_only=True)
                        if _s1214_kind(s1214_meta(db), i["id"])[0] != "numbered"],
            "shelf": s1215_lab_shelf(db)}


# S1215 + S1260 (S789 fold): the sets page with the Lab (NK)'s set and months ahead -- written once.
SETS_TPL_S1215 = """<style>
#s1215{font-size:15px;color:#1E1E1C}
#s1215 h1{margin:0 0 4px;font-size:26px}
#s1215 th{text-align:left;font-weight:600;color:#4A4A45;padding:5px 8px;border-bottom:1px solid #D9DCE1;background:none}
#s1215 td{padding:5px 8px;border-bottom:1px solid #ECEEF1}
#s1215 td.n{text-align:right}
#s1215 .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:14px}
#s1215 .box{background:#FFFFFF;border:1px solid #D9DCE1;border-radius:10px;padding:12px 14px}
#s1215 .go{height:40px;padding:0 14px;background:#1F3A68;color:#FFFFFF;border:0;border-radius:6px;font-weight:600}
#s1215 .go:disabled{background:#9aa6b2}
#s1215 details.add{font-size:14px}
#s1215 details.add summary{cursor:pointer;color:#1F3A68;display:inline}
#s1215 details.add form{display:flex;flex-wrap:wrap;gap:6px;align-items:flex-end;margin:6px 0;padding:6px 8px;background:#F7F8FA;border-radius:8px}
#s1215 details.add label{margin:0;font-size:13px}
#s1215 .x{border:0;background:none;color:#8a97a5;padding:0 4px;cursor:pointer;font-size:15px;min-height:0}
</style>
<div id=s1215>
<p style="margin:0 0 4px"><a href="{{url_for('s568_stock')}}">‹ Stationery</a></p>
<h1>The monthly sets</h1>
<p style="margin:0 0 16px;color:#5A5A55;font-size:14px">Reception, Sanjeevni, the X-ray room and the Lab (NK) get a fixed set every month: one Issue tap issues exactly the listed items from the main stock. Anything occasional is issued ad hoc. The DTH lab's set can take extra quantities that month. A set can be issued for several months at once: each month is kept apart and can be voided on its own. The Lab's shelf is still counted monthly.</p>
<div class=grid>
{% for s in v.sets %}<div class=box id="s1215set_{{s.key}}">
<div style="display:flex;justify-content:space-between;align-items:baseline"><b style="font-size:17px;color:#1F3A68">{{s.word}}</b><span style="font-size:13px;color:{{'#2b6e4f' if s.issued else '#8a4b00'}}">{{v.month}} · {{('issued ' ~ s.issued) if s.issued else 'not issued'}}{% if s.ahead %} · ahead to {{s.ahead[-1].word}}{% endif %}</span></div>
<form method=post action="{{url_for('s1215_issue')}}"><input type=hidden name=place value="{{s.key}}">
<table style="width:100%;border-collapse:collapse;font-size:14px;margin:8px 0"><tr><th>Item</th><th>Qty</th>{% if s.key == 'dth' %}<th>This month +</th>{% endif %}{% if owner %}<th></th>{% endif %}</tr>
{% for l in s.lines %}<tr data-line="{{l.id}}"><td>{{l.name}}{% if not l.active %} <span style="color:#8a4b00;font-size:12px">(retired)</span>{% elif l.qty > l.stock + 0.000001 %} <span style="color:#8a4b00;font-size:12px">(shelf has {{q(l.stock)}})</span>{% endif %}</td><td class=n>{{q(l.qty)}}</td>
{% if s.key == 'dth' %}<td class=n><input name="x{{l.item_id}}" inputmode=numeric aria-label="extra" style="width:52px;height:32px;text-align:center"{% if s.issued %} disabled{% endif %}></td>{% endif %}
{% if owner %}<td class=n><button class=x formaction="{{url_for('s1215_remove')}}" name=id value="{{l.id}}" title="take off the set">×</button></td>{% endif %}</tr>
{% endfor %}{% if not s.lines %}<tr><td colspan=3 style="color:#8A8A85">No item in the set yet.</td></tr>{% endif %}</table>
{% if s.key == 'dth' %}<div style="font-size:13px;color:#5A5A55;margin-bottom:8px">Add quantities this month when the DTH lab needs more; the set itself stays.</div>{% endif %}
{% if s.ahead %}<div class=s1260ahead style="font-size:13px;color:#2b6e4f;margin:0 0 6px">Issued ahead: {% for a in s.ahead %}{{a.word}} ({{a.day}}){% if owner %}<button class=x formaction="{{url_for('s1215_unissue')}}" name=sid value="{{a.id}}" title="void this month's issue">×</button>{% endif %}{{', ' if not loop.last}}{% endfor %}</div>{% endif %}<div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center">{% if s.issued %}<button class=go disabled>Issued {{s.issued}}</button>{% if owner %}<button class=x formaction="{{url_for('s1215_unissue')}}" name=sid value="{{s.issue_id}}" style="font-size:13px;color:#1F3A68">Void this month's issue</button>{% endif %}{% endif %}{% if s.next_ym %}<label style="margin:0;font-size:13px">for <select name=months style="height:36px">{% for k in v.months %}<option value="{{k}}">{{k}} month{{'s' if k > 1}}</option>{% endfor %}</select></label><input type=hidden name=start value="{{s.next_ym}}"><button class=go{% if not s.lines %} disabled{% endif %}>Issue {{s.next_word}}'s set{% if s.issued %} (ahead){% endif %}</button>{% endif %}</div>
</form>
<div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:8px">{% if owner %}<details class=add><summary>+ Add item to the set</summary><form method=post action="{{url_for('s1215_add')}}"><input type=hidden name=place value="{{s.key}}"><label>Item<select name=item required><option value="">— pick —</option>{% for r in v.regular %}<option value="{{r.id}}">{{r.name}} ({{r.unit}})</option>{% endfor %}</select></label><label>Qty<input name=qty inputmode=decimal required style="max-width:70px"></label><button class="btn small">Add</button></form></details>{% endif %}
<a href="{{url_for('s568_issue')}}" style="font-size:14px">Ad hoc issue ›</a></div></div>
{% endfor %}

</div>
<section class=box style="margin-top:16px;padding:14px 16px" id=s1215shelf>
<h2 style="margin:0 0 4px;font-size:18px;color:#1F3A68">Lab — regular stationery, counted every month (Sukhveer)</h2>
<p style="margin:0 0 10px;font-size:13px;color:#5A5A55">Issued to the Lab from the main stock as needed (ad hoc); the Lab's own shelf is counted with the printed items. Used = last count + issued − this count.</p>
<table style="width:100%;border-collapse:collapse;font-size:14px"><tr><th>Item</th>{% for d in v.shelf.days %}<th>{{d}}</th>{% endfor %}<th>Issued since</th><th>Used last month</th></tr>
{% for r in v.shelf.rows %}<tr data-item="{{r.id}}"><td>{{r.name}}</td>{% for c in r.cells %}<td class=n>{{q(c) if c is not none else '—'}}</td>{% endfor %}<td class=n>{{q(r.since)}}</td><td class=n>{{q(r.used) if r.used is not none else '—'}}</td></tr>
{% endfor %}{% if not v.shelf.rows %}<tr><td colspan=4 style="color:#8A8A85">No item on the Lab's shelf yet.</td></tr>{% endif %}</table>
</section>
</div>"""


def _s1215_may_issue():
    return may_issue(AR.get_db())


def s1215_sets_page():
    db = AR.get_db()
    if not may_issue(db):
        return AR.page("<h2>The monthly sets</h2><p class=muted>" + OFF_LINE + "</p>", flow=AR._flow("Stationery sets"))
    return AR.page(SETS_TPL_S1215, v=s1215_sets(db), owner=_role() == "owner", q=lambda x: _s1214_n(x) if x is not None else "—",
                   flow=AR._flow("Stationery sets", url_for("s568_stock") if _role() == "owner" else url_for("dashboard")))


def _s1215_back():
    return redirect(url_for("stationery_sets"))


def s1215_add_post():
    db = AR.get_db()
    place = (request.form.get("place") or "").strip()
    try:
        iid = int(request.form.get("item") or 0)
    except ValueError:
        iid = 0
    q = _num(request.form.get("qty"))
    it = next((i for i in item_rows(db, active_only=True) if i["id"] == iid), None)
    if place not in SET_WORD_S1215 or it is None or q is None or q <= 0:
        flash("Pick the section, the item and a quantity above 0. Nothing was saved.")
        return _s1215_back()
    old = db.execute("SELECT id, qty FROM stk_set WHERE place=? AND item_id=? AND removed_at=''", (place, iid)).fetchone()
    if old:
        db.execute("UPDATE stk_set SET qty=?, by_whom=?, at=? WHERE id=?", (q, _who(), _now(), old["id"]))
    else:
        db.execute("INSERT INTO stk_set(place, item_id, qty, by_whom, at) VALUES(?,?,?,?,?)", (place, iid, q, _who(), _now()))
    _audit(db, "stationery_set_line", {"place": place, "item": iid, "qty": q, "was": old["qty"] if old else None})
    db.commit()
    flash("%s's set: %s %s %s." % (SET_WORD_S1215[place], it["name"], _plain(q), it["unit"] or ""))
    return _s1215_back()


def s1215_remove_post():
    db = AR.get_db()
    try:
        lid = int(request.form.get("id") or 0)
    except ValueError:
        lid = 0
    n = db.execute("UPDATE stk_set SET removed_at=?, removed_by=? WHERE id=? AND removed_at=''", (_now(), _who(), lid)).rowcount
    if n:
        _audit(db, "stationery_set_line_removed", {"id": lid})
        db.commit()
        flash("Taken off the set (kept in the history).")
    return _s1215_back()


def s1215_issue_post():
    """One tap: the section's set issued this month -- one issue per line (+ the DTH lab's extras), ONE transaction, all or none.
    A second tap in the same month is refused (the owner can void the month's issue first)."""
    db = AR.get_db()
    if not may_issue(db):
        return OFF_LINE, 403
    place = (request.form.get("place") or "").strip()
    ym = _ym()
    if place not in SET_WORD_S1215:
        abort(400)
    d = db.execute("SELECT day FROM stk_set_issue WHERE place=? AND ym=? AND voided_at=''", (place, ym)).fetchone()
    if d:
        flash("%s's set was already issued on %s. Nothing was issued again." % (SET_WORD_S1215[place], _dmy(d["day"])))
        return _s1215_back()
    lines = [l for l in s1215_sets(db, ym)["sets"] if l["key"] == place][0]["lines"]
    extra, bad = {}, []
    for k, v in request.form.items():
        if k.startswith("x") and k[1:].isdigit() and str(v).strip():
            n = _num(v)
            if n is None or n < 0:
                bad.append(v)
            else:
                extra[int(k[1:])] = n
    if bad or (extra and place != "dth"):
        flash("“%s” is not a number. Nothing was issued." % str((bad or ["?"])[0])[:20])
        return _s1215_back()
    live = [l for l in lines if l["active"]]
    if not live:
        flash("%s's set has no item to issue." % SET_WORD_S1215[place])
        return _s1215_back()
    done, ids = [], []
    try:
        for l in live:
            q = l["qty"] + extra.get(l["item_id"], 0)
            if q <= 0:
                continue
            it, qq, _b = issue(db, l["item_id"], q, place)
            ids.append(db.execute("SELECT MAX(id) FROM stationery_move").fetchone()[0])     # the issue just made (one writer, this transaction)
            done.append((it, qq))
        db.execute("INSERT INTO stk_set_issue(place, ym, day, moves, by_whom, at) VALUES(?,?,?,?,?,?)",
                   (place, ym, _today().isoformat(), json.dumps(ids), _who(), _now()))
        _audit(db, "stationery_set_issued", {"place": place, "ym": ym, "moves": ids})
        db.commit()
    except (ValueError, sqlite3.Error) as e:
        db.rollback()
        flash("%s Nothing was issued." % (str(e) if isinstance(e, ValueError) else "The database refused."))
        return _s1215_back()
    flash("Issued — %s's set for %s: %s." % (SET_WORD_S1215[place], _ym_word(ym), ", ".join("%s %s %s" % (it["name"], _plain(q), it["unit"] or "") for it, q in done)))
    return _s1215_back()


def _ym_word(ym):
    return datetime.date(int(ym[:4]), int(ym[5:7]), 1).strftime("%B")


def s1215_unissue_post():
    """The owner voids a month's set issue: every issue line of it voided (kept, struck through on the Stationery page)."""
    db = AR.get_db()
    try:
        sid = int(request.form.get("sid") or 0)
    except ValueError:
        sid = 0
    r = db.execute("SELECT * FROM stk_set_issue WHERE id=? AND voided_at=''", (sid,)).fetchone()
    if r is None:
        flash("That issue is not there or was already voided.")
        return _s1215_back()
    ids = json.loads(r["moves"] or "[]")
    for m in ids:
        db.execute("UPDATE stationery_move SET voided_at=?, voided_by=? WHERE id=? AND voided_at=''", (_now(), _who(), m))
    db.execute("UPDATE stk_set_issue SET voided_at=?, voided_by=? WHERE id=?", (_now(), _who(), sid))
    _audit(db, "stationery_set_issue_voided", {"id": sid, "moves": ids})
    db.commit()
    flash("Voided — %s's set for %s (%d line%s back on the shelf)." % (SET_WORD_S1215.get(r["place"], r["place"]), _ym_word(r["ym"]), len(ids), "" if len(ids) == 1 else "s"))
    return _s1215_back()


# ---------------------------------------------------------------- the demand order
def _s1215_use30(db, iid):
    since = (_today() - datetime.timedelta(days=30)).isoformat()
    return sum(r["qty"] or 0 for r in _s1214_rows(db, "SELECT qty FROM stationery_move WHERE item_id=? AND voided_at='' AND day>? AND COALESCE(by_whom,'')<>?",
                                                    (iid, since, HISTORY_BY)))


# S789 fold: the first s1215_order_rows(), bound once under the name the layer after it calls
def _s1364_order_rows_old(db):
    m = s1214_model(db)
    prints = _s1214_rows(db, "SELECT * FROM stk_print WHERE voided_at='' ORDER BY day, id")
    rows = []
    for r in m["num"]:
        last = [p for p in prints if p["item_id"] == r["id"]]
        size = (last[-1]["to_no"] - last[-1]["from_no"] + 1) if last else None
        nx = (r["up"] + 1) if r["up"] is not None else None
        sug = ("%d–%d" % (nx, nx + size - 1)) if (nx and size) else (("%d–" % nx) if nx else "")
        rows.append({"id": r["id"], "name": r["name"], "where": r["where"], "lab": r["lab"], "num": True,
                     "now": ("%s left" % _s1214_n(r["rem"])) if r["rem"] is not None else "—", "low": r["low"], "is_low": r["is_low"], "sug": sug})
    for r in m["cnt"]:
        use = r["used"]
        sug = max(0, 2 * use - (r["now"] or 0)) if use else None
        rows.append({"id": r["id"], "name": r["name"], "where": r["where"], "lab": r["lab"], "num": False,
                     "now": _s1214_n(r["now"]) if r["now"] is not None else "—", "low": r["low"], "is_low": r["is_low"],
                     "sug": _s1214_n(math.ceil(sug)) if sug else ""})
    for r in m["reg"]:
        use = _s1215_use30(db, r["id"])
        sug = max(0, 2 * use - (r["stock"] or 0)) if use else None
        rows.append({"id": r["id"], "name": r["name"], "where": "Main stock", "lab": False, "num": False,
                     "now": _s1214_n(r["stock"]) if r["stock"] is not None else "—", "low": r["low"], "is_low": r["is_low"],
                     "sug": _s1214_n(math.ceil(sug)) if sug else ""})
    return rows


def s1215_kept(db):
    """The kept orders not closed: each line's ordered quantity, what came for that item after the order's day (papers' lines,
    received without a paper, a numbered item's prints by count of numbers), and what is still to come."""
    out = []
    paper = received_rows(db)
    extra = _s1214_rows(db, "SELECT * FROM stk_recv WHERE voided_at=''")
    prints = _s1214_rows(db, "SELECT * FROM stk_print WHERE voided_at=''")
    for o in _s1214_rows(db, "SELECT * FROM stk_order WHERE closed_at='' ORDER BY id DESC LIMIT 20"):
        t0 = _s1215_ts_of(o["day"])
        ls = []
        for l in json.loads(o["lines"] or "[]"):
            i = l.get("item_id")
            if l.get("num"):
                came = sum(p["to_no"] - p["from_no"] + 1 for p in prints if p["item_id"] == i and p["day"] >= o["day"])
                want = l.get("count")
            else:
                came = sum(x["qty"] or 0 for x in paper if x["item_id"] == i and x["ts"] >= t0) + \
                    sum(x["qty"] or 0 for x in extra if x["item_id"] == i and x["ts"] >= t0)
                want = l.get("qty")
            ls.append({"name": l.get("name", "?"), "want": l.get("text") or (_s1214_n(want) if want is not None else ""), "came": came,
                       "left": (want - came) if (want is not None and want - came > 0) else (None if want is None else 0)})
        out.append({"id": o["id"], "day": _dmy(o["day"]), "how": o["how"], "who": o["by_whom"] or "", "lines": ls,
                    "open": any(l["left"] for l in ls)})
    return out


ORDER_TPL_S1215 = """<style>
#s1215o{font-size:15px;color:#1E1E1C}
#s1215o h1{margin:0 0 4px;font-size:26px}
#s1215o th{text-align:left;font-weight:600;color:#4A4A45;padding:6px 8px;border-bottom:1px solid #D9DCE1;background:none}
#s1215o td{padding:6px 8px;border-bottom:1px solid #ECEEF1;vertical-align:middle}
#s1215o td.n{text-align:right}
#s1215o section{background:#FFFFFF;border:1px solid #D9DCE1;border-radius:10px;padding:14px 16px}
#s1215o .b1{height:46px;background:#1F3A68;color:#FFFFFF;border:0;border-radius:8px;font-weight:700;font-size:15px}
#s1215o .b1:disabled{background:#9aa6b2}
#s1215o .b2{height:40px;background:#FFFFFF;color:#1F3A68;border:1px solid #1F3A68;border-radius:8px;font-weight:600}
@media print{body *{visibility:hidden}#s1215msgbox,#s1215msgbox *{visibility:visible}#s1215msgbox{position:absolute;left:0;top:0;width:100%}}
</style>
<div id=s1215o>
<p style="margin:0 0 4px"><a href="{{url_for('s568_stock')}}">‹ Stationery</a></p>
<h1>Demand order — Variety Stationers</h1>
<p style="margin:0 0 16px;color:#5A5A55;font-size:14px">Made from today's stock: every item at or below its 'Order at' is ticked with a suggested quantity; a numbered book gets its next numbers (printed up to + 1), editable. Add, untick or change anything, then send.</p>
<form id=s1215form method=post action="{{url_for('s1215_keep')}}">
<div style="display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start">
<section style="flex:999 1 560px;min-width:0">
<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;font-size:14px" id=s1215rows>
<tr><th></th><th>Item</th><th>Where</th><th>Now</th><th>Order at</th><th>Order qty / numbers</th></tr>
{% for r in rows if r.is_low %}{{row(r, True)}}{% endfor %}
{% if not low_n %}<tr><td colspan=6 style="color:#8A8A85">Nothing is at or below its 'Order at' today.</td></tr>{% endif %}
</table></div>
<details style="margin:10px 0 0;font-size:14px" id=s1215more><summary style="cursor:pointer;color:#1F3A68">+ Add any item</summary>
<table style="width:100%;border-collapse:collapse;font-size:14px;margin-top:6px">{% for r in rows if not r.is_low %}{{row(r, False)}}{% endfor %}</table></details>
</section>
<section style="flex:1 1 330px" id=s1215side>
<div style="font-weight:700;color:#1F3A68;margin-bottom:8px">WhatsApp from the reception phone</div>
<div id=s1215msgbox style="background:#E6F2EE;border-radius:10px;padding:10px 12px;font-size:14px;white-space:pre-line"></div>
<textarea name=text id=s1215text hidden></textarea><input type=hidden name=how id=s1215how value="">
<div style="display:flex;flex-direction:column;gap:8px;margin-top:12px">
{% if send_to %}<button type=button class=b1 id=s1235send>Send from the reception phone</button>
<div style="font-size:12px;color:#5A5A55;margin-top:-4px" id=s1235said>Goes on WhatsApp from the reception phone to {{send_vendor}}; the order is kept first.</div>
{% else %}<button type=button class=b1 disabled>Send from the reception phone</button>
<div style="font-size:12px;color:#5A5A55;margin-top:-4px">No WhatsApp number for {{send_vendor}} on the Vendors page — add it there, or Copy and send it.</div>{% endif %}
<button type=button class=b2 id=s1215copy>Copy the message</button>
<button type=button class=b2 id=s1215print>Print / save as PDF</button>
</div>
<p style="font-size:13px;color:#5A5A55;margin:10px 0 0" id=s1215kept>The order is kept; when Variety's challan is scanned, its lines are matched to this order and anything still to come shows here.</p>
</section>
</div></form>
{% if kept %}<section style="margin-top:16px" id=s1215orders><b>Orders kept</b>
{% for o in kept %}<div style="margin-top:8px;font-size:14px" data-order="{{o.id}}"><b>{{o.day}}</b> <span style="color:#5A5A55">· {{o.how or 'kept'}} · {{o.who}}</span>{% if not o.open %} <span style="color:#2b6e4f">· everything came</span>{% endif %}
<table style="font-size:13px;margin-top:4px"><tr><th>Item</th><th>Ordered</th><th>Came since</th><th>Still to come</th></tr>{% for l in o.lines %}<tr><td>{{l.name}}</td><td class=n>{{l.want}}</td><td class=n>{{n(l.came)}}</td><td class=n{% if l.left %} style="color:#8a4b00"{% endif %}>{{n(l.left) if l.left is not none else '—'}}</td></tr>{% endfor %}</table>
<form method=post action="{{url_for('s1215_close')}}" style="margin:4px 0 0"><input type=hidden name=id value="{{o.id}}"><button class="btn small">Close this order</button></form></div>{% endfor %}</section>{% endif %}
<p style="font-size:13px;color:#5A5A55;margin-top:14px">Reorder cycle: not set yet — yours to decide (for example, a demand order on the 6th, after the monthly count).</p>
</div>
<script>(function(){var f=document.getElementById('s1215form');if(!f)return;var box=document.getElementById('s1215msgbox'),ta=document.getElementById('s1215text');
var HEAD={{head|tojson}},DAY={{day|tojson}};
function msg(){var out=[],n=0;Array.prototype.forEach.call(f.querySelectorAll('tr[data-item]'),function(r){var t=r.querySelector('input[type=checkbox]'),q=r.querySelector('input[type=text]');
if(!t||!t.checked)return;var v=(q.value||'').trim();n++;var nm=r.getAttribute('data-name')+(r.getAttribute('data-lab')==='1'?' (Lab)':'');
if(r.getAttribute('data-num')==='1'){var p=v.split(/[–-]/);out.push(n+'. '+nm+' — numbers '+(p[0]||'').trim()+' to '+(p[1]||'').trim());}else{out.push(n+'. '+nm+' — '+v);}});
var s=HEAD+'\\nDate - '+DAY+'\\n\\n'+out.join('\\n');box.textContent=s;ta.value=s;return n;}
f.addEventListener('input',msg);f.addEventListener('change',msg);msg();
function keep(how,then){if(!msg()){alert('Tick at least one item.');return;}document.getElementById('s1215how').value=how;
var fd=new FormData(f);fetch(f.action,{method:'POST',body:fd,credentials:'same-origin',headers:{'X-Requested-With':'fetch'}}).then(function(r){return r.json();}).then(function(j){
document.getElementById('s1215kept').textContent=j.ok?('Kept — order of '+DAY+' ('+j.lines+' line'+(j.lines==1?'':'s')+'). '+j.word):('Not kept: '+(j.error||'?'));then();}).catch(function(){then();});}
document.getElementById('s1215copy').addEventListener('click',function(){var s=ta.value;if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(s);}
else{var t=document.createElement('textarea');t.value=s;document.body.appendChild(t);t.select();document.execCommand('copy');document.body.removeChild(t);}keep('copied',function(){});});
document.getElementById('s1215print').addEventListener('click',function(){keep('printed',function(){window.print();});});
/* S1235: Send from the reception phone -- the order kept first, then Sanjeevni's door (S1233) from this browser */
var sb=document.getElementById('s1235send'),said=document.getElementById('s1235said'),VEND={{send_vendor|tojson}},TO={{send_to|tojson}};
function say(s){if(said)said.textContent=s;}
function poll(id,k){if(k>40)return;setTimeout(function(){fetch('/finance/api/supplier-msg/status?id='+id,{credentials:'same-origin'}).then(function(r){return r.json();}).then(function(j){
if(j.status==='sent'){say('Sent from the reception phone \u2713');}else if(j.status==='failed'){say('The reception phone could not send it ('+(j.error||'?')+') \u2014 it tries again; or Copy and send it.');poll(id,k+1);}else{poll(id,k+1);}}).catch(function(){poll(id,k+1);});},15000);}
if(sb){sb.addEventListener('click',function(){if(sb.disabled)return;if(!msg()){alert('Tick at least one item.');return;}sb.disabled=true;say('Sending\u2026');
keep('sent',function(){fetch('/finance/api/supplier-msg/queue',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-Requested-With':'fetch'},
body:JSON.stringify({kind:'stationery',vendor:VEND,to:TO,text:ta.value})}).then(function(r){return r.json().catch(function(){return {ok:false,message:'the finance app did not answer ('+r.status+') \u2014 sign in to it once'};});})
.then(function(j){if(j.ok){say((j.already?'Already queued a moment ago':'Queued')+' for the reception phone \u2014 it goes out within a few minutes.');poll(j.id,0);}
else{say('Not sent: '+(j.message||j.error||'?')+' \u2014 Copy and send it.');sb.disabled=false;}}).catch(function(){say('Not sent (no answer) \u2014 Copy and send it.');sb.disabled=false;});});});}
})();</script>"""

ORDER_ROW_S1215 = """{% macro row(r, on) %}<tr data-item="{{r.id}}" data-name="{{r.name}}" data-lab="{{'1' if r.lab else '0'}}" data-num="{{'1' if r.num else '0'}}"><td><input type=checkbox name="t{{r.id}}" value=1 aria-label="order"{% if on %} checked{% endif %}></td><td>{{r.name}}{% if r.num %} (numbered){% endif %}</td><td>{{r.where}}</td>
<td class=n{% if r.is_low %} style="color:#8a4b00"{% endif %}>{{r.now}}</td><td class=n>{{n(r.low) if r.low is not none else '—'}}</td>
<td><input type=text name="q{{r.id}}" value="{{r.sug}}" style="width:120px;height:34px;text-align:center" aria-label="{{'numbers' if r.num else 'qty'}}">{% if r.num %}<div style="font-size:12px;color:#5A5A55">suggested: printed up to + 1 · editable</div>{% endif %}</td></tr>{% endmacro %}"""


S1235 = "S1235_STATIONERY_ORDER_SEND"                                # S1235: the reception phone (Sanjeevni's door S1233)
S1235_VENDOR = "Variety Stationers"


def s1215_order_page():
    db = AR.get_db()
    rows = s1215_order_rows(db)
    return AR.page(ORDER_ROW_S1215 + ORDER_TPL_S1215, rows=rows, low_n=len([r for r in rows if r["is_low"]]), kept=s1215_kept(db),
                   send_vendor=S1235_VENDOR, send_to=supplier_phone(db, _skey(S1235_VENDOR)),
                   head=ORDER_HEAD_S1215, day=_today().strftime("%d-%m-%Y"), n=lambda x: _s1214_n(x) if x is not None else "—",
                   flow=AR._flow("Demand order", url_for("s568_stock")))


def s1215_keep_post():
    """Copy / Print keep the order first (one row in stk_order; the same order twice in a day is kept once)."""
    db = AR.get_db()
    f = request.form
    byid = {r["id"]: r for r in s1215_order_rows(db)}
    lines = []
    for k, v in f.items():
        if k.startswith("t") and k[1:].isdigit() and int(k[1:]) in byid:
            r = byid[int(k[1:])]
            t = re.sub(r"\s+", " ", f.get("q%d" % r["id"]) or "").strip()[:40]
            if r["num"]:
                mm = re.fullmatch(r"(\d{1,9})\s*[–-]\s*(\d{1,9})", t)
                lines.append({"item_id": r["id"], "name": r["name"], "num": True, "text": t,
                              "count": (int(mm.group(2)) - int(mm.group(1)) + 1) if (mm and int(mm.group(2)) >= int(mm.group(1))) else None})
            else:
                lines.append({"item_id": r["id"], "name": r["name"], "num": False, "text": t, "qty": _num(t)})
    if not lines:
        return {"ok": False, "error": "no item ticked"}
    text = (f.get("text") or "")[:4000]
    how = (f.get("how") or "")[:20]
    day = _today().isoformat()
    same = db.execute("SELECT id FROM stk_order WHERE day=? AND lines=? AND closed_at=''", (day, json.dumps(lines, ensure_ascii=False))).fetchone()
    if same:
        db.execute("UPDATE stk_order SET how=? WHERE id=?", (how, same["id"]))
        oid = same["id"]
    else:
        oid = db.execute("INSERT INTO stk_order(day, lines, text, how, by_whom, at) VALUES(?,?,?,?,?,?)",
                         (day, json.dumps(lines, ensure_ascii=False), text, how, _who(), _now())).lastrowid
        _audit(db, "stationery_order_kept", {"id": oid, "lines": len(lines), "how": how})
    db.commit()
    return {"ok": True, "id": oid, "lines": len(lines), "word": "Copied." if how == "copied" else ("Printing." if how == "printed" else "")}


def s1215_close_post():
    db = AR.get_db()
    try:
        oid = int(request.form.get("id") or 0)
    except ValueError:
        oid = 0
    if db.execute("UPDATE stk_order SET closed_at=?, closed_by=? WHERE id=? AND closed_at=''", (_now(), _who(), oid)).rowcount:
        _audit(db, "stationery_order_closed", {"id": oid})
        db.commit()
        flash("Order closed (kept in the history).")
    return redirect(url_for("stationery_order") + "#s1215orders")


# ============================================================================================== S1216_SCANAPP_HOME (K4) -- the mount
# S1216 (S673, 11-Dec-2026): scanapp_home.py (the scan-app home's tiles, Go to's five groups, the Sanjeevni scans page) is mounted
# here, after everything of this file is mounted. Guarded: if scanapp_home.py is absent or cannot load, the app runs exactly as before.
S1216 = "S1216"


# ============================================================================================== S1260_STATIONERY_NUMBERS_LAB_SET_MONTHS
# S1260 (Scan App S684, 13-Dec-2026, the owner's word 12:35 IST). Three things, re-bound here as every block above:
#  1 NUMBERED: Remaining = the numbers still unused in the books entered -- the book in use from today's number, the books above it,
#    and a SPARE book numbered below the one in use (stk_print.state 'spare'; its used numbers read from the slip book). A book marked
#    'used' (finished, entered for the record) never counts. A books line under each item. A print entered below the number in use
#    is a spare by itself; the form can also say so.
#  2 the Lab (NK) has a monthly set like the others (the old 'no fixed set' box goes; its shelf is still counted monthly).
#  3 a set can be issued for several months at once (1-6): each month its own issue lines and its own row, voided one month at a time.
S1260 = "S1260"
S1260_ON = False
MONTHS_S1260 = (1, 2, 3, 4, 6)
PRINT_STATES_S1260 = ("", "spare", "used")


def _s1260_has_state(db):
    try:
        return "state" in [r[1] for r in db.execute("PRAGMA table_info(stk_print)").fetchall()]
    except sqlite3.Error:
        return False


def s1260_used_in(series, a, b):
    """How many slip numbers of [a, b] the slip book has used (the parent's finance.db, read only); None when it cannot be read."""
    c = _s1214_fin()
    if c is None:
        return None
    try:
        return int(c.execute("SELECT COUNT(DISTINCT slip_no) FROM slip WHERE series=? AND slip_no BETWEEN ? AND ?", (series, a, b)).fetchone()[0] or 0)
    except sqlite3.Error:
        return None
    finally:
        c.close()


def s1260_books(db, num):
    """Each numbered row gets 'books' (the books still holding unused numbers) and, where today's number is known, a true Remaining."""
    has = _s1260_has_state(db)
    prints = _s1214_rows(db, "SELECT * FROM stk_print WHERE voided_at='' ORDER BY from_no, id")
    meta = s1214_meta(db)
    for r in num:
        pr = [p for p in prints if p["item_id"] == r["id"]]
        if not pr:
            continue
        series = SLIP_SRC_S1214.get(_s1214_kind(meta, r["id"])[2])
        now, rem, ok, parts = r.get("now"), 0, r.get("now") is not None, []
        for p in pr:
            st = ((p["state"] if has else "") or "")
            a, b = int(p["from_no"]), int(p["to_no"])
            size = b - a + 1
            if st == "used":
                continue
            left, word = None, ""
            if st == "spare":
                word = "spare, below the one in use"
                if now is not None:
                    u = s1260_used_in(series, a, b) if series else None
                    if u is None:
                        ok = False
                    else:
                        left = max(0, size - u)
            elif now is not None:
                if b <= now:
                    continue
                if a <= now:
                    left, word = b - now, "in use"
                else:
                    left = size
            if left is not None:
                rem += left
            tail = [x for x in (word, ("%s left" % _grp(left)) if (left is not None and word) else "") if x]
            parts.append(({"in use": 0, "": 1}.get(word, 2), a, "%d–%d" % (a, b) + ((" (" + ", ".join(tail) + ")") if tail else "")))
        r["books"] = " · ".join(x[2] for x in sorted(parts))                # the book in use, the stock above it, then a spare
        if ok:
            r["rem"] = rem
            r["lasts"] = (rem / r["used"]) if r.get("used") else None
            r["is_low"] = r.get("low") is not None and rem <= r["low"]
    return num


# S789 fold: step 3 of s1214_model(), bound once under the name the layer after it calls
def _s1364_model_old(db):                                                  # (S1260: re-bound -- the books and the true Remaining)
    m = _s1260_model_old(db)
    try:
        s1260_books(db, m.get("num") or [])
    except Exception as ex:                                          # noqa: BLE001
        print("stationery S1260: the books line failed (%r) -- the old Remaining is shown" % ex, file=sys.stderr)
    return m


S1260_TPL_OK = True                                                   # S789 fold: the templates above carry S1260's text


def _ym_add_s1260(ym, k):
    y, m = int(ym[:4]), int(ym[5:7]) - 1 + k
    return "%04d-%02d" % (y + m // 12, m % 12 + 1)


def s1215_sets(db, ym=None):                                         # (S1260: re-bound -- months ahead, the next month to issue)
    ym = ym or _ym()
    v = _s1260_sets_old(db, ym)
    rows = _s1214_rows(db, "SELECT * FROM stk_set_issue WHERE ym>? AND voided_at='' ORDER BY ym, id", (ym,))
    for s in v["sets"]:
        done = {r["ym"]: r for r in rows if r["place"] == s["key"]}
        s["ahead"] = [{"id": done[k]["id"], "ym": k, "word": _ym_word(k), "day": _dmy(done[k]["day"])} for k in sorted(done)]
        nxt = ym if not s["issued"] else ""
        if not nxt:
            for i in range(1, 13):
                k = _ym_add_s1260(ym, i)
                if k not in done:
                    nxt = k
                    break
        s["next_ym"], s["next_word"] = nxt, (_ym_word(nxt) if nxt else "")
    v["months"] = MONTHS_S1260
    return v


def s1260_issue_post():
    """One tap: the section's set for 1-6 months from the first month not yet issued -- each month its own issue lines and its own
    stk_set_issue row, ONE transaction, all or none. A month already issued in the range refuses the whole tap."""
    db = AR.get_db()
    if not may_issue(db):
        return OFF_LINE, 403
    place = (request.form.get("place") or "").strip()
    if place not in SET_WORD_S1215:
        abort(400)
    try:
        n = int(request.form.get("months") or 1)
    except ValueError:
        n = 1
    n = n if n in MONTHS_S1260 else 1
    s = [x for x in s1215_sets(db)["sets"] if x["key"] == place][0]
    if not s["next_ym"]:
        flash("%s's set is issued for the next twelve months already. Nothing was issued." % SET_WORD_S1215[place])
        return _s1215_back()
    want = (request.form.get("start") or "").strip() or _ym()          # no month on the tap (an older page): this month only, as before
    if want and want != s["next_ym"]:                              # a second tap on a page that showed an earlier month
        flash("%s's set was already issued for %s. Nothing was issued again." % (SET_WORD_S1215[place], _ym_word(want) if re.fullmatch(r"\d{4}-\d{2}", want) else want[:10]))
        return _s1215_back()
    yms = [_ym_add_s1260(s["next_ym"], i) for i in range(n)]
    taken = [k for k in yms if db.execute("SELECT 1 FROM stk_set_issue WHERE place=? AND ym=? AND voided_at=''", (place, k)).fetchone()]
    if taken:
        flash("%s's set is already issued for %s. Nothing was issued." % (SET_WORD_S1215[place], ", ".join(_ym_word(k) for k in taken)))
        return _s1215_back()
    extra, bad = {}, []
    for k, val in request.form.items():
        if k.startswith("x") and k[1:].isdigit() and str(val).strip():
            q = _num(val)
            if q is None or q < 0:
                bad.append(val)
            else:
                extra[int(k[1:])] = q
    if bad or (extra and place != "dth"):
        flash("“%s” is not a number. Nothing was issued." % str((bad or ["?"])[0])[:20])
        return _s1215_back()
    live = [l for l in s["lines"] if l["active"]]
    if not live:
        flash("%s's set has no item to issue." % SET_WORD_S1215[place])
        return _s1215_back()
    first = []
    try:
        for j, k in enumerate(yms):
            ids = []
            for l in live:
                q = l["qty"] + (extra.get(l["item_id"], 0) if j == 0 else 0)
                if q <= 0:
                    continue
                it, qq, _b = issue(db, l["item_id"], q, place)
                ids.append(db.execute("SELECT MAX(id) FROM stationery_move").fetchone()[0])
                if j == 0:
                    first.append((it, qq))
            db.execute("INSERT INTO stk_set_issue(place, ym, day, moves, by_whom, at) VALUES(?,?,?,?,?,?)",
                       (place, k, _today().isoformat(), json.dumps(ids), _who(), _now()))
            _audit(db, "stationery_set_issued", {"place": place, "ym": k, "moves": ids, "s1260_months": n})
        db.commit()
    except (ValueError, sqlite3.Error) as e:
        db.rollback()
        flash("%s Nothing was issued." % (str(e) if isinstance(e, ValueError) else "The database refused."))
        return _s1215_back()
    words = ", ".join(_ym_word(k) for k in yms)
    flash("Issued — %s's set for %s: %s%s." % (SET_WORD_S1215[place], words, ", ".join("%s %s %s" % (it["name"], _plain(q), it["unit"] or "") for it, q in first),
                                              " (each month)" if n > 1 else ""))
    return _s1215_back()


def s1214_print_post():                                               # (S1260: re-bound -- the old Save, then the book's state)
    db = AR.get_db()
    top = db.execute("SELECT COALESCE(MAX(id), 0) FROM stk_print").fetchone()[0]
    out = _s1260_print_old()
    try:
        row = db.execute("SELECT * FROM stk_print WHERE id>? ORDER BY id DESC LIMIT 1", (top,)).fetchone()
        if row is not None and _s1260_has_state(db):
            st = (request.form.get("state") or "").strip()
            st = st if st in PRINT_STATES_S1260 else ""
            if not st:
                ser = SLIP_SRC_S1214.get(_s1214_kind(s1214_meta(db), row["item_id"])[2])
                now = s1214_slips(_today()).get(ser, (None, None))[0] if ser else None
                if now is not None and row["to_no"] < now:
                    st = "spare"
            if st:
                db.execute("UPDATE stk_print SET state=? WHERE id=?", (st, row["id"]))
                db.commit()
    except sqlite3.Error as ex:
        print("stationery S1260: the book's state was not kept (%r)" % ex, file=sys.stderr)
    return out


# ============================================================================================== S1356_STATIONERY_PAGE
# S1356 (Scan App S711, 15-Dec-2026, the owner's 'build' 07:19 IST on mock-up v3 -- canvas WqiLTYFAqp3btu5QHHM8Xg; his issue:
# "stationary page is too long and issue links are hidden, adhoc issue is cumbersome, page needs a revamp"). Behind ONE switch,
# stationery.page_on (absent = OFF: the page and the screen exactly as before). Nothing is written by this block; every save goes
# through the posts above, unchanged.
#  1 THE OWNER'S PAGE /stationery: four buttons (Issue something . Monthly sets . Received . Demand order), four boxes (to order,
#    the monthly count, Variety unpaid, the statement), ONE stock list with tabs (All . Numbered . Printed . Regular . Lab stock .
#    Needs a look) and an Issue button on each row that has stock, then four folds, shut: This month (the count, the issues with
#    Void, the counts, the papers) . Variety Stationers (suppliers, to sort, NK, the account, the statement) . Received and new
#    prints . Settings (the many-items switch, the item list). Each fold is the old page's own part, its template cut from the
#    old template (each cut found exactly once, else the old page is served). /stationery?view=old is the old page, always.
#  2 THE ISSUE SCREEN (while stationery.many is ON too): "Stationery issue" -- Kisko issue kiya?, a search box, only the items in
#    stock (the ones that place got most in 180 days first), a tap adds one, − and + in the basket, ONE Save to S585's post (its
#    checks unchanged). ?item=<id> starts the basket with that item. "Purana screen" (?one=1) as before.
S1356 = "S1356"
PAGE_SWITCH_S1356 = "stationery.page_on"                              # absent = OFF


def _s1356_on(db):
    return (_setting(db, PAGE_SWITCH_S1356, "off") or "").strip().lower() == "on"


def _s1356_cut(t, a, b, with_b=True):
    if not t or t.count(a) != 1:
        raise ValueError("S1356 cut %r found %d times" % (a[:40], (t or "").count(a)))
    i = t.index(a)
    j = t.find(b, i + len(a))
    if j < 0:
        raise ValueError("S1356 cut end %r not found" % b[:40])
    return t[i:j + (len(b) if with_b else 0)]


def _s1356_parts():
    p = {}
    p["month"] = _s1356_cut(STOCK_TPL, "<div class=card><b>Count</b>", "{{flow_bottom}}", with_b=False)
    p["switch"] = _s1356_cut(STOCK_TPL, "<div class=card id=s585switch>", "</form></div>")
    src = S1214_STOCK_TPL or STOCK_TPL
    p["items"] = src[src.index("<div class=card id=s568items>"):] if src.count("<div class=card id=s568items>") == 1 else None
    if p["items"] is None:
        raise ValueError("S1356 cut: the item list")
    p["style"] = _s1356_cut(S1214_TOP_TPL, "<style>", "</style>")
    p["recv"] = _s1356_cut(S1214_TOP_TPL, "<section id=s1214recv>", "</section>")
    p["print"] = _s1356_cut(S1214_TOP_TPL, "<details class=add id=s1214printf>", "</details>")
    p["print_js"] = _s1356_cut(S1214_TOP_TPL, "<script>(function(){var s=document.getElementById('s1214pitem')", "</script>")
    return p


try:
    PARTS_S1356 = _s1356_parts()
except (ValueError, NameError, AttributeError) as _ex1356:
    PARTS_S1356 = None
    print("stationery S1356: the old page could not be cut (%s) -- the old page is served" % _ex1356, file=sys.stderr)


def _s1356_reg():
    try:
        sw = sys.modules.get("switches")
        if sw is not None and hasattr(sw, "register"):
            sw.register(PAGE_SWITCH_S1356, "New stationery page", "Stock & procedure room",
                        "Your short Stationery page and the new issue screen (the issue screen needs 'many items' ON too).", "off")
    except Exception:                                                # noqa: BLE001
        pass


def _s1356_used30(db):
    since = (_today() - datetime.timedelta(days=30)).isoformat()
    out = {}
    for r in db.execute("SELECT item_id, SUM(qty) FROM stationery_move WHERE voided_at='' AND COALESCE(by_whom,'')<>? AND day>=? "
                        "GROUP BY item_id", (HISTORY_BY, since)).fetchall():
        out[r[0]] = r[1] or 0
    return out


def _s1356_lasts(stock, used):
    if stock is None or not used or used <= 0 or stock <= 0:
        return "—"
    return "%.1f mo" % (stock / used)


# S789 fold: the first s1356_rows(), bound once under the name the layer after it calls
def _s1357_rows_old(db, m):
    """One list from the model's four parts: kind (num . prn . reg . lab), name, where, stock, used a month, lasts, order at, the
    line under the name, flag (needs a look), and the item id when an Issue button belongs on the row."""
    n = _s1214_n
    q = lambda x: n(x) if x is not None else "—"                     # noqa: E731
    used30 = _s1356_used30(db)
    rows = []
    for r in m.get("num") or []:
        sub = r.get("books") or ""
        if not sub:
            sub = ("No. %s in use" % r["now"]) if r.get("now") is not None else (r.get("note") or "")
        rows.append({"kind": "num", "name": r["name"], "where": r["where"], "stock": q(r.get("rem")), "used": q(r.get("used")),
                     "lasts": ("%.1f mo" % r["lasts"]) if r.get("lasts") else "—", "low": q(r.get("low")), "sub": sub,
                     "flag": bool(r.get("is_low")), "iid": None})
    for r in m.get("cnt") or []:
        now, unit = r.get("now"), r.get("unit") or ""
        sub, flag = "", bool(r.get("is_low"))
        if r.get("never"):
            sub = "; ".join("received %s on %s" % (n(x["qty"]), x["day"]) for x in r.get("recv_only") or []) or "not counted yet"
        elif r.get("exp"):
            e = r["exp"]
            sub = "expected %s from the X-ray records" % (q(e.get("val")))
            if e.get("off"):
                sub += " · off by %s" % n(e["off"])
                flag = True
        rows.append({"kind": "prn", "name": r["name"], "where": r["where"], "stock": ("%s %s" % (q(now), unit)).strip() if now is not None else "—",
                     "used": q(r.get("used")), "lasts": _s1356_lasts(now, r.get("used")), "low": q(r.get("low")), "sub": sub, "flag": flag,
                     "iid": r["id"] if (now or 0) > 0 else None})
    for r in m.get("reg") or []:
        st, unit = r.get("stock"), r.get("unit") or ""
        u = used30.get(r["id"])
        out = st is not None and st <= 0
        rows.append({"kind": "reg", "name": r["name"], "where": "Main stock", "stock": ("%s %s" % (q(st), unit)).strip() if st is not None else "—",
                     "used": q(u) if u else "—", "lasts": _s1356_lasts(st, u), "low": q(r.get("low")), "sub": "stock nil" if out else "",
                     "flag": bool(r.get("is_low")) or out, "iid": r["id"] if (st or 0) > 0 else None})
    for r in m.get("shelf") or []:
        rows.append({"kind": "lab", "name": r["name"], "where": "Lab stock", "stock": ("%s %s" % (q(r.get("count")), r.get("unit") or "")).strip()
                     if r.get("count") is not None else "—", "used": q(r.get("used")), "lasts": "—", "low": "—",
                     "sub": "Sukhveer counts it each month", "flag": False, "iid": None})
    return rows


S1356_PAGE_TPL = """<style>
#s1356{font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#1C1C1A;max-width:1180px}
#s1356 h1{margin:0 0 12px;font-size:26px}
#s1356 .btns{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 14px}
#s1356 .btns a{display:inline-flex;align-items:center;min-height:44px;padding:0 16px;border-radius:10px;border:1px solid #CFCFC8;background:#FFFFFF;color:#1C1C1A;font-weight:500;font-size:15px;text-decoration:none}
#s1356 .btns a.pri{background:#0F5F5F;border-color:#0F5F5F;color:#FFFFFF;font-weight:600}
#s1356 .boxes{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;margin:0 0 14px}
#s1356 .box{background:#FFFFFF;border:1px solid #E2E2DC;border-radius:12px;padding:10px 14px;display:flex;flex-direction:column;gap:2px}
#s1356 .box.amb{background:#FFF7ED;border-color:#F2D3AE}
#s1356 .box .k{font-size:12px;color:#5C5C57}#s1356 .box .v{font-size:18px;font-weight:600}#s1356 .box .s{font-size:12px;color:#5C5C57}
#s1356 .stock{background:#FFFFFF;border:1px solid #E2E2DC;border-radius:14px;margin:0 0 14px}
#s1356 .sh{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;padding:12px 14px;border-bottom:1px solid #ECECE6}
#s1356 .sh h2{margin:0;font-size:18px}
#s1356 .tabs{display:flex;flex-wrap:wrap;gap:6px}
#s1356 .tabs button{min-height:36px;padding:0 12px;border-radius:999px;border:1px solid #CFCFC8;background:#FFFFFF;color:#1C1C1A;font-size:13px;font-weight:500;cursor:pointer}
#s1356 .tabs button.on{background:#0F5F5F;border-color:#0F5F5F;color:#FFFFFF}
#s1356 table.st{width:100%;border-collapse:collapse;font-size:14px;min-width:720px}
#s1356 table.st th{text-align:left;color:#5C5C57;font-size:12px;font-weight:500;padding:8px;background:none;border-bottom:1px solid #ECECE6}
#s1356 table.st td{padding:8px;border-top:1px solid #F0F0EA;vertical-align:top}
#s1356 table.st .r{text-align:right;font-variant-numeric:tabular-nums}
#s1356 table.st .sub{font-size:12px;color:#5C5C57}#s1356 table.st .sub.f{color:#A14A06}
#s1356 a.iss{display:inline-flex;align-items:center;min-height:34px;padding:0 12px;border-radius:8px;border:1px solid #0F5F5F;color:#0F5F5F;font-size:13px;font-weight:600;text-decoration:none}
#s1356 details.fold{background:#FFFFFF;border:1px solid #E2E2DC;border-radius:12px;margin:0 0 10px}
#s1356 details.fold>summary{cursor:pointer;padding:14px 16px;font-size:15px;list-style:none}
#s1356 details.fold>summary::-webkit-details-marker{display:none}
#s1356 details.fold>summary b{margin-right:8px}#s1356 details.fold>summary span{color:#5C5C57;font-size:14px}
#s1356 details.fold>summary:before{content:'\\203A';display:inline-block;margin-right:10px;transition:transform .15s}
#s1356 details.fold[open]>summary:before{transform:rotate(90deg)}
#s1356 details.fold>.in{padding:0 12px 12px}
</style>
<div id=s1356>
<h1>Stationery</h1>
<div class=btns><a class=pri href="{{u.issue}}">Issue something</a>{% if u.sets %}<a href="{{u.sets}}">Monthly sets</a>{% endif %}<a href="#s1356recv" data-open=s1356recv>Received</a>{% if u.order %}<a href="{{u.order}}">Demand order</a>{% endif %}</div>
<div class=boxes>
<div class=box><span class=k>To order</span><span class=v>{{m.low_n}} item{{'' if m.low_n == 1 else 's'}}</span><span class=s>at or below their level</span></div>
<div class=box><span class=k>Monthly count</span><span class=v>{{m.next_count}}</span><span class=s>Sukhveer · last {{m.last_count or 'not yet'}}</span></div>
<div class="box{{' amb' if b.late}}"><span class=k>Variety Stationers — unpaid</span><span class=v>{{b.unpaid}}</span><span class=s>{{b.unpaid_sub}}</span></div>
<div class=box><span class=k>{{b.st_k}}</span><span class=v>{{b.st_v}}</span><a class=s href="#s1356acct" data-open=s1356acct>{{b.st_s}}</a></div>
</div>
<div class=stock id=s1356stock>
<div class=sh><h2>Stock</h2><div class=tabs role=group aria-label="Show">{% for k, w in tabs %}<button type=button data-k="{{k}}"{% if loop.first %} class=on{% endif %}>{{w}}</button>{% endfor %}</div></div>
<div style="overflow-x:auto"><table class=st>
<tr><th>Item</th><th>Where</th><th class=r>In stock</th><th class=r>Used a month</th><th class=r>Lasts</th><th class=r>Order at</th><th></th></tr>
{% for r in rows %}<tr data-kind="{{r.kind}}" data-flag="{{1 if r.flag else 0}}"><td><div style="font-weight:500">{{r.name}}</div>{% if r.sub %}<div class="sub{{' f' if r.flag}}">{{r.sub}}</div>{% endif %}</td>
<td style="color:#5C5C57">{{r.where}}</td><td class=r><b>{{r.stock}}</b></td><td class=r>{{r.used}}</td><td class=r>{{r.lasts}}</td><td class=r style="color:#5C5C57">{{r.low}}</td>
<td class=r>{% if r.iid %}<a class=iss href="{{u.issue}}?item={{r.iid}}">Issue</a>{% endif %}</td></tr>
{% endfor %}{% if not rows %}<tr><td colspan=7 style="color:#5C5C57">No item on the list yet — Settings below.</td></tr>{% endif %}
<tr id=s1356none style="display:none"><td colspan=7 style="color:#5C5C57">Nothing here.</td></tr>
</table></div></div>
<details class=fold id=s1356month><summary><b>This month</b><span>{{inv.issues|length}} issued · {{inv.counts|length}} count{{'' if inv.counts|length == 1 else 's'}} · count the main stock · Void</span></summary><div class=in>{{p_month}}</div></details>
<details class=fold id=s1356acct><summary><b>Variety Stationers — account and statement</b><span>{{b.acct_s}}</span></summary><div class=in>{{flow_top}}{{flow_bottom}}</div></details>
<details class=fold id=s1356recv><summary><b>Received and new prints</b><span>received {{m.recvs|length}} · prints {{m.prints|length}}</span></summary><div class=in>{{p_recv}}</div></details>
<details class=fold id=s1356set><summary><b>Settings</b><span>the item list · many items on one screen · the old full page</span></summary><div class=in>{{p_set}}
<p style="margin:10px 4px 0;font-size:14px">Opening stock, adding an item of each kind, the Lab shelf: <a href="{{u.old}}">the old full page ›</a></p></div></details>
</div>
<script>(function(){var w=document.getElementById('s1356');if(!w)return;
var tb=w.querySelectorAll('.tabs button'),tr=w.querySelectorAll('table.st tr[data-kind]'),no=document.getElementById('s1356none');
function show(k){var n=0;Array.prototype.forEach.call(tr,function(r){var ok=k==='all'||(k==='flag'?r.getAttribute('data-flag')==='1':r.getAttribute('data-kind')===k);r.style.display=ok?'':'none';if(ok)n++;});
if(no)no.style.display=n?'none':'';Array.prototype.forEach.call(tb,function(b){b.classList.toggle('on',b.getAttribute('data-k')===k);});}
Array.prototype.forEach.call(tb,function(b){b.addEventListener('click',function(){show(b.getAttribute('data-k'));});});
function openTo(id){var e=id&&document.getElementById(id);if(!e)return;var d=e.closest?e.closest('details'):null;while(d){d.open=true;d=d.parentElement&&d.parentElement.closest?d.parentElement.closest('details'):null;}
if(e.tagName==='DETAILS')e.open=true;setTimeout(function(){e.scrollIntoView({block:'start'});},0);}
Array.prototype.forEach.call(w.querySelectorAll('a[data-open]'),function(a){a.addEventListener('click',function(ev){ev.preventDefault();openTo(a.getAttribute('data-open'));history.replaceState(null,'','#'+a.getAttribute('data-open'));});});
if(location.hash.length>1){try{openTo(decodeURIComponent(location.hash.slice(1)));}catch(e){}}})();</script>"""

TABS_S1356 = (("all", "All"), ("num", "Numbered"), ("prn", "Printed"), ("reg", "Regular"), ("lab", "Lab stock"), ("flag", "Needs a look"))


def _s1356_boxes(ctx):
    f = ctx["f"]
    box = (f.get("acc") or {}).get("box") or {}
    amt, nr = box.get("unpaid_clinic") or (0, 0)
    od = box.get("oldest_days")
    b = {"unpaid": rs(amt) + ((" + %d line%s" % (nr, "" if nr == 1 else "s")) if nr else ""), "late": bool(od and od > 60)}
    if not amt and not nr:
        b["unpaid"], b["unpaid_sub"] = "Nothing unpaid", ""
    else:
        b["unpaid_sub"] = ("without a rate · " if nr else "") + ("oldest %d days" % od if od is not None else "")
    if f.get("prev_first") and f.get("prev_pending"):
        b["st_k"], b["st_v"] = "%s statement" % AR._month_label(f["prev"]), "Ready to make"
        b["st_s"] = "%d lines on %d papers ›" % (len(f["prev_pending"]), len(f.get("prev_pending_papers") or []))
    elif f.get("pending"):
        b["st_k"], b["st_v"] = "This month's statement", "Lines waiting"
        b["st_s"] = "%d lines on %d papers ›" % (len(f["pending"]), len(f.get("pending_papers") or []))
    else:
        b["st_k"], b["st_v"], b["st_s"] = "Monthly statement", "Nothing waiting", "the account ›"
    b["acct_s"] = "%s unpaid · %d to sort" % (b["unpaid"], len(f.get("to_sort") or []))
    return b


# S789 fold: step 3 of stock_page(), bound once under the name the layer after it calls
def _s1371_stock_page_old():                                                     # (S1356: re-bound -- the new page behind its switch)
    _s1356_reg()
    db = AR.get_db()
    if PARTS_S1356 is None or request.args.get("view") == "old" or not _s1356_on(db):
        return _s1356_stock_page_old()
    try:
        ym = _ym()
        m = s1214_model(db)
        inv = inventory(db, ym)
        ctx = flow_ctx(db, ym)
        n = lambda x: _s1214_n(x) if x is not None else "—"          # noqa: E731
        qf = lambda x: _plain(x) if x is not None else "—"            # noqa: E731
        p = PARTS_S1356
        p_month = Markup(render_template_string(p["month"], inv=inv, q=qf, dmy=_dmy, href=_href))
        p_recv = Markup(render_template_string(p["style"] + "<div id=s1214>" + p["recv"] + "<section><h2 style=\"font-size:17px\">A new print of a numbered item</h2>"
                                               + p["print"] + "</section></div>" + p["print_js"], m=m, n=n, wheres=WHERES_S1214))
        p_set = Markup(render_template_string(p["switch"] + p["items"], many=many_on(db), inv=inv, units=UNITS, plain=_plain,
                                              kindsel=_s1214_kindsel(s1214_meta(db))))
        u = {"issue": url_for("s568_issue"), "sets": url_for("stationery_sets") if "stationery_sets" in AR.app.view_functions else "",
             "order": m.get("order_url") or "", "old": url_for("s568_stock", view="old")}
        return AR.page(S1356_PAGE_TPL, m=m, inv=inv, rows=s1356_rows(db, m), tabs=TABS_S1356, b=_s1356_boxes(ctx), u=u,
                       p_month=p_month, p_recv=p_recv, p_set=p_set, flow_top=flow_top(db, ym, ctx), flow_bottom=flow_bottom(db, ym, ctx),
                       flow=AR._flow("Stationery", url_for("s551_desk") if "s551_desk" in AR.app.view_functions else url_for("bills_list")))
    except Exception as ex:                                          # noqa: BLE001
        print("stationery S1356: the new page failed (%r) -- the old page is served" % ex, file=sys.stderr)
        return _s1356_stock_page_old()


S1356_ISSUE_TPL = """<style>
#s1356i{max-width:560px;box-sizing:border-box;font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#1C1C1A}
#s1356i h2{margin:0 0 10px;font-size:22px}
#s1356i .h{font-size:14px;font-weight:600;color:#3A3A36;margin:12px 0 8px}
#s1356i .pl{display:flex;flex-wrap:wrap;gap:6px}
#s1356i .pl label{position:relative;margin:0}
#s1356i .pl input{position:absolute;opacity:0;width:1px;height:1px;margin:0}
#s1356i .pl span{display:inline-flex;align-items:center;min-height:42px;padding:0 14px;border-radius:999px;border:1px solid #CFCFC8;background:#FFFFFF;font-size:15px;font-weight:500;cursor:pointer;user-select:none}
#s1356i .pl input:checked+span{background:#0F5F5F;border-color:#0F5F5F;color:#FFFFFF}
#s1356i .pl input:focus-visible+span{outline:2px solid #0F5F5F;outline-offset:2px}
#s1356i .srch{display:block;width:100%;box-sizing:border-box;min-height:46px;font-size:16px;padding:0 12px;border:1px solid #CFCFC8;border-radius:10px;max-width:none}
#s1356i .hint{font-size:12px;color:#5C5C57;margin:6px 2px 8px}
#s1356i .it{display:flex;width:100%;align-items:center;justify-content:space-between;gap:8px;min-height:50px;padding:0 12px;margin:0 0 6px;border-radius:10px;border:1px solid #E2E2DC;background:#FFFFFF;font-size:15px;color:#1C1C1A;text-align:left;cursor:pointer}
#s1356i .it.on{border-color:#0F5F5F;background:#E6F2F2}
#s1356i .it b{font-weight:500}#s1356i .it span{font-size:12px;color:#5C5C57;white-space:nowrap}
#s1356i .nil{font-size:12px;color:#5C5C57;margin:4px 2px 10px}
#s1356i .foot{position:sticky;bottom:0;background:#FFFFFF;border-top:1px solid #E2E2DC;padding:10px 0 6px;margin-top:6px}
#s1356i .bk{display:flex;align-items:center;gap:8px;margin:0 0 8px}
#s1356i .bk b{flex:1;font-size:14px;font-weight:500;min-width:0;overflow-wrap:anywhere}
#s1356i .bk button{width:44px;height:44px;min-height:44px;padding:0;border-radius:8px;border:1px solid #CFCFC8;background:#FFFFFF;color:#1C1C1A;font-size:20px;font-weight:600}
#s1356i .bk input{width:52px;max-width:52px;min-height:44px;margin:0;padding:2px;text-align:center;font-size:17px;font-weight:600}
#s1356i .none{font-size:14px;color:#5C5C57;margin:0 0 8px}
#s1356i .save{display:block;width:100%;min-height:52px;border:0;border-radius:12px;background:#0F5F5F;color:#FFFFFF;font-size:16px;font-weight:600}
#s1356i .save:disabled{background:#9AA5A5}
</style>
<div id=s1356i>
<h2>Stationery issue</h2>
{% if not ok %}<div class=card><p style="font-size:17px">{{off}}</p></div>{% else %}
<form method=post action="{{url_for('s585_issue_many')}}" id=s1356f autocomplete=off>
<div class=h style="margin-top:0">1 · Issued to?</div>
<div class=pl role=radiogroup aria-label="Issued to">{% for k, w in places %}<label><input type=radio name=place value="{{k}}"><span>{{w}}</span></label>{% endfor %}</div>
<div class=h>2 · What was issued? — tap an item</div>
<input type=search class=srch id=s1356q placeholder="Find an item — register, copy, A4…" aria-label="Find an item">
<div class=hint id=s1356hint>Only what is in stock is shown</div>
<div id=s1356list>{% for i in rows %}<button type=button class=it data-id="{{i.id}}" data-name="{{i.name}}" data-often='{{i.often}}'><b>{{i.name}}</b><span>stock {{q(i.stock)}} {{i.unit}}</span></button>
{% endfor %}</div>
{% if nil %}<div class=nil>Stock nil ({{nil}}) — not shown here</div>{% endif %}{% if not rows %}<p class=none>Nothing in stock yet.</p>{% endif %}
<div class=foot><div id=s1356bk></div><p class=none id=s1356none>Nothing picked yet — tap an item above.</p>
<button class=save id=s1356save disabled>First pick who it is issued to</button></div>
</form>
<p style="margin:10px 2px 0;font-size:13px;color:#5C5C57">To give one item at a time: <a href="{{url_for('s568_issue', one=1)}}">the old screen</a></p>
<script>(function(){var f=document.getElementById('s1356f');if(!f)return;
var L=document.getElementById('s1356list'),B=document.getElementById('s1356bk'),N=document.getElementById('s1356none'),S=document.getElementById('s1356save'),Q=document.getElementById('s1356q'),H=document.getElementById('s1356hint');
var items=Array.prototype.slice.call(L.querySelectorAll('.it'));
function val(i){var s=String(i.value||'').replace(/,/g,'').trim();if(!s)return 0;var v=Number(s);return (isFinite(v)&&v>=0)?v:NaN;}
function place(){var p=f.querySelector('input[name=place]:checked');return p?{k:p.value,w:p.nextElementSibling.textContent}:null;}
function row(id){return B.querySelector('.bk[data-id="'+id+'"]');}
function upd(){var p=place(),rs=Array.prototype.slice.call(B.querySelectorAll('.bk')),n=0,bad=false;
rs.forEach(function(r){var v=val(r.querySelector('input'));if(isNaN(v))bad=true;else if(v>0)n++;});
items.forEach(function(b){b.classList.toggle('on',!!row(b.getAttribute('data-id')));});
N.style.display=rs.length?'none':'';var ok=!!p&&n>0&&!bad;S.disabled=!ok;
S.textContent=bad?'Fix the number':(!p?'First pick who it is issued to':(n?('Save — '+n+' item, '+p.w):'Save'));}
function add(id,name,q){var r=row(id);if(r){var i=r.querySelector('input'),v=val(i);i.value=String((isNaN(v)?0:v)+(q||1));upd();return;}
r=document.createElement('div');r.className='bk';r.setAttribute('data-id',id);
var b=document.createElement('b');b.textContent=name;var m=document.createElement('button');m.type='button';m.textContent='\\u2212';m.setAttribute('aria-label','One less');
var i=document.createElement('input');i.name='q'+id;i.inputMode='decimal';i.value=String(q||1);i.setAttribute('aria-label',name+': how many');
var pl=document.createElement('button');pl.type='button';pl.textContent='+';pl.setAttribute('aria-label','One more');
m.addEventListener('click',function(){var v=val(i);v=(isNaN(v)?0:v)-1;if(v<=0){r.parentNode.removeChild(r);}else{i.value=String(v);}upd();});
pl.addEventListener('click',function(){var v=val(i);i.value=String((isNaN(v)?0:v)+1);upd();});
i.addEventListener('input',upd);r.appendChild(b);r.appendChild(m);r.appendChild(i);r.appendChild(pl);B.appendChild(r);upd();}
items.forEach(function(b){b.addEventListener('click',function(){add(b.getAttribute('data-id'),b.getAttribute('data-name'),1);});});
function order(){var p=place(),q=String(Q.value||'').trim().toLowerCase(),k=p?p.k:'';var sc=items.map(function(b,ix){var o={};try{o=JSON.parse(b.getAttribute('data-often')||'{}');}catch(e){}return {b:b,ix:ix,s:(!q&&k&&o[k])?o[k]:0};});
sc.sort(function(a,c){return (c.s-a.s)||(a.ix-c.ix);});var fav=0;sc.forEach(function(x){L.appendChild(x.b);var nm=x.b.getAttribute('data-name').toLowerCase();x.b.style.display=(!q||nm.indexOf(q)>=0)?'':'none';if(x.s>0)fav++;});
H.textContent=(fav&&p)?('What usually goes to '+p.w+' — on top'):'Only what is in stock is shown';}
f.addEventListener('change',function(e){if(e.target&&e.target.name==='place'){order();upd();}});Q.addEventListener('input',order);
f.addEventListener('submit',function(e){if(S.disabled||f.getAttribute('data-sent')){e.preventDefault();return;}f.setAttribute('data-sent','1');S.disabled=true;S.textContent='Saving…';});
window.addEventListener('pageshow',function(){f.removeAttribute('data-sent');upd();});
var pre=new URLSearchParams(location.search).get('item');if(pre){var b=items.filter(function(x){return x.getAttribute('data-id')===pre;})[0];if(b)add(pre,b.getAttribute('data-name'),1);}
order();upd();})();</script>{% endif %}
</div>"""


def _s1356_often(db):
    since = (_today() - datetime.timedelta(days=180)).isoformat()
    out = {}
    for r in db.execute("SELECT item_id, place, COUNT(*) FROM stationery_move WHERE voided_at='' AND COALESCE(by_whom,'')<>? AND day>=? "
                        "GROUP BY item_id, place", (HISTORY_BY, since)).fetchall():
        out.setdefault(r[0], {})[r[1]] = r[2]
    return out


# S789 fold: step 2 of many_page(), bound once under the name the layer after it calls
def _s1357_many_page_old(db, ok, flow):                                          # (S1356: re-bound -- the new screen behind its switch)
    if not _s1356_on(db):
        return _s1356_many_page_old(db, ok, flow)
    try:
        items = item_rows(db, active_only=True)
        book = stock_book(db) if ok else {}
        often = _s1356_often(db) if ok else {}
        rows, nil = [], 0
        for i in items:
            st = book.get(i["id"], {"stock": 0.0})["stock"]
            if st is None or st <= 0:
                nil += 1
                continue
            rows.append({"id": i["id"], "name": i["name"], "unit": i["unit"], "stock": st, "often": json.dumps(often.get(i["id"], {}))})
        if isinstance(flow, dict):
            flow = dict(flow, name="Stationery issue")
        return AR.page(S1356_ISSUE_TPL, ok=ok, off=OFF_LINE, rows=rows, nil=nil, places=PLACES, q=lambda x: _plain(x) if x is not None else "—",
                       flow=flow)
    except Exception as ex:                                          # noqa: BLE001
        print("stationery S1356: the new issue screen failed (%r) -- the old screen is served" % ex, file=sys.stderr)
        return _s1356_many_page_old(db, ok, flow)


# ============================================================================================== S1357_STATIONERY_SHAVEZ_ORDER
# S1357 (Scan App S711, 15-Dec-2026). The owner's words 08:16-09:16 IST and his FINAL 09:16 on mock-up v8 (canvas
# WqiLTYFAqp3btu5QHHM8Xg: IssueLaptop . OrderLaptop . VerifyLaptop + the console note). Re-bound here as every block above:
#  1 THE ISSUE SCREEN (while stationery.page_on is ON; laptop first, a phone still works): one table -- Regular stationery (Issue
#    − n + and Order) and Printed & numbered (Order only, tracked by use; numbered items in books left: 400 a slip book, 100 a
#    booking / receipt book; the Lab's booking slip and receipt book are issued in the NK Pathology system). Stock-nil items
#    listed too (Order only). The right side: Issue (who, the line, ONE Save -- S585's own post) and the Order list
#    (Order banao -> the order made and shown).
#  2 THE ORDER PAGE /stationery/order/<id>: the order (Order . Came . Still to come) and its message; the steps -- 1 send it
#    (the reception phone through Sanjeevni's door, or Copy / Print), 2 the order came: the challan / bill reception scanned
#    waits here to be checked, 3 the order closes itself when the scanned papers bring everything (a manual close for a refusal).
#  3 THE CHECK /stationery/check/<paper>: the scanned paper's lines (S674's own form: correct the item or quantity, a new item
#    right there, Clinic / NK), one Save (S674's own post) -> back to the order with "Order updated".
#  4 THE ORDER for Shavez: the demand order page, Keep and Close, and 1-3 above, while stationery.order_on is ON (the owner always).
#  5 PHYSIO SLIPS read from Bhati's physiotherapy register (finance.db physio_session, READ ONLY); the data step enters the running
#    book 3801-4200 and points the Physio slip at the register.
#  6 HIS COMMAND CONSOLE: GET /stationery/api/console -- order made not sent, sent, came short, received in full today, scans to
#    check, stock nil -- each with its page (the parent places the lines on his console).
#  The owner sees every new screen in English; Shavez in Roman Hinglish.
S1357 = "S1357"
ORDER_SWITCH_S1357 = "stationery.order_on"                            # absent = OFF
BOOK_S1357 = {"opd": 400, "xp": 400, "physio": 400, "lab_booking": 100, "nk_receipt": 100}
SLIP_SRC_S1214["physio"] = "physio"                                   # Bhati's register (read below, not the slip book)
DONE_HOW_S1357 = ("sent", "copied", "printed")


def _W(en, hi):
    return en                                                        # S1649 (F-2453): English for every login


def s1357_order_ok(db=None, role=None):
    role = _role() if role is None else role
    if role == "owner":
        return True
    if role != "manager":
        return False
    db = db if db is not None else AR.get_db()
    return (_setting(db, ORDER_SWITCH_S1357, "off") or "").strip().lower() == "on"


# ---------------------------------------------------------------- 5 the physio register (read only)


def s1214_slips(today):                                               # (S1357: re-bound -- the slip book, then Bhati's register)
    out = _s1357_slips_old(today)
    c = _s1214_fin()
    if c is None:
        return out
    try:
        last = [r[0] for r in c.execute("SELECT slip_no FROM physio_session WHERE voided_at='' AND slip_no IS NOT NULL "
                                        "ORDER BY day DESC, id DESC LIMIT 11").fetchall()]
        if last:
            mid = sorted(last)[len(last) // 2]
            near = [n for n in last if abs(n - mid) <= 400]
            since = (today - datetime.timedelta(days=30)).isoformat()
            used = c.execute("SELECT COUNT(DISTINCT slip_no) FROM physio_session WHERE voided_at='' AND slip_no BETWEEN ? AND ? AND day>?",
                             (mid - 2000, mid + 2000, since)).fetchone()[0]
            out["physio"] = (int(max(near)), int(used or 0))
    except sqlite3.Error:
        pass
    finally:
        c.close()
    return out


def _s1357_book(src, name):
    if src in BOOK_S1357:
        return BOOK_S1357[src]
    return 100 if ("receipt" in (name or "").lower() or "booking" in (name or "").lower()) else 400


def _s1357_books_text(rem, size):
    if rem is None:
        return "—"
    if rem <= 0:
        return "nil"
    b = rem / float(size)
    return "< 1 book" if b < 1 else ("≈ %d book%s" % (round(b), "" if round(b) == 1 else "s"))


# ---------------------------------------------------------------- the owner's page: books left; Issue only on regular rows


def s1356_rows(db, m):                                                # (S1357: re-bound)
    rows = _s1357_rows_old(db, m)
    meta = s1214_meta(db)
    num = m.get("num") or []
    for r, n in zip(rows[:len(num)], num):
        src = _s1214_kind(meta, n["id"])[2]
        size = _s1357_book(src, n["name"])
        r["stock"] = _s1357_books_text(n.get("rem"), size)
        r["sub"] = ("%s slips left · %d a book" % (_s1214_n(n["rem"]), size) if n.get("rem") is not None else "") + \
                   ((" · " + r["sub"]) if r.get("sub") else "")
    for r in rows:
        if r["kind"] != "reg":
            r["iid"] = None
    return rows


# ---------------------------------------------------------------- orders: one order's state, the auto-close
def _s1357_order_state(db, o, paper=None, extra=None, prints=None):
    paper = received_rows(db) if paper is None else paper
    extra = _s1214_rows(db, "SELECT * FROM stk_recv WHERE voided_at=''") if extra is None else extra
    prints = _s1214_rows(db, "SELECT * FROM stk_print WHERE voided_at=''") if prints is None else prints
    t0 = _s1215_ts_of(o["day"])
    ls = []
    for l in json.loads(o["lines"] or "[]"):
        i = l.get("item_id")
        if l.get("num"):
            came = sum(p["to_no"] - p["from_no"] + 1 for p in prints if p["item_id"] == i and p["day"] >= o["day"])
            want = l.get("count")
        else:
            came = sum(x["qty"] or 0 for x in paper if x["item_id"] == i and x["ts"] >= t0) + \
                sum(x["qty"] or 0 for x in extra if x["item_id"] == i and x["ts"] >= t0)
            want = l.get("qty")
        left = (want - came) if (want is not None and want - came > 0) else (None if want is None else 0)
        ls.append({"item_id": i, "name": l.get("name", "?"), "want": l.get("text") or (_s1214_n(want) if want is not None else ""),
                   "wantn": want, "came": came, "left": left})
    return ls


def s1357_settle(db):
    """Every open order whose lines have all come (by the scanned papers) closes itself. Returns the ids closed now."""
    shut = []
    paper = received_rows(db)
    extra = _s1214_rows(db, "SELECT * FROM stk_recv WHERE voided_at=''")
    prints = _s1214_rows(db, "SELECT * FROM stk_print WHERE voided_at=''")
    for o in _s1214_rows(db, "SELECT * FROM stk_order WHERE closed_at='' ORDER BY id"):
        ls = _s1357_order_state(db, o, paper, extra, prints)
        if ls and all(l["wantn"] is not None and l["left"] == 0 for l in ls):
            if db.execute("UPDATE stk_order SET closed_at=?, closed_by=? WHERE id=? AND closed_at=''",
                          (_now(), "auto (everything came)", o["id"])).rowcount:
                _audit(db, "stationery_order_auto_closed", {"id": o["id"]})
                shut.append(o["id"])
    if shut:
        db.commit()
    return shut


def _s1357_msg(lines, day):
    out = []
    for k, l in enumerate(lines, 1):
        out.append("%d. %s — %s" % (k, l["name"], ("numbers " + l["text"].replace("–", " to ")) if l.get("num") else l["text"]))
    return "%s\nDate - %s\n\n%s" % (ORDER_HEAD_S1215, day, "\n".join(out))


# ---------------------------------------------------------------- 1 the issue screen
def s1357_issue_rows(db, ok):
    items = item_rows(db, active_only=True)
    meta = s1214_meta(db)
    book = stock_book(db) if ok else {}
    often = _s1356_often(db) if ok else {}
    m = s1214_model(db)
    num = {r["id"]: r for r in m.get("num") or []}
    cnt = {r["id"]: r for r in m.get("cnt") or []}
    reg, prn = [], []
    for i in items:
        k, w, src, _s = _s1214_kind(meta, i["id"])
        if k == "regular":
            st = book.get(i["id"], {"stock": 0.0})["stock"]
            reg.append({"id": i["id"], "name": i["name"], "unit": i["unit"], "stock": st, "nil": st is None or st <= 0,
                        "stock_text": ("nil" if (st is None or st <= 0) else "%s %s" % (_plain(st), i["unit"] or "")).strip(),
                        "often": json.dumps(often.get(i["id"], {})), "sub": ""})
        elif k == "numbered":
            n = num.get(i["id"], {})
            size = _s1357_book(src, i["name"])
            lab = src in LAB_SRC_S1214 or w == "lab"
            sub = ("%s slips left · " % _s1214_n(n["rem"]) if n.get("rem") is not None else "") + \
                  ("No. %s in use · " % n["now"] if n.get("now") is not None else "") + "%d a book" % size + \
                  (" · %s a month" % _s1214_n(n["used"]) if n.get("used") else "")
            prn.append({"id": i["id"], "name": i["name"], "stock_text": _s1357_books_text(n.get("rem"), size), "sub": sub,
                        "why": _W("NK system", "NK system") if lab else _W("tracked by use", "use se track")})
        else:
            c = cnt.get(i["id"], {})
            now = c.get("now")
            prn.append({"id": i["id"], "name": i["name"], "stock_text": ("%s %s" % (_s1214_n(now), i["unit"] or "")).strip() if now is not None else "—",
                        "sub": _W("monthly count", "monthly count"), "why": _W("tracked by use", "use se track")})
    return reg, prn


S1357_ISSUE_TPL = """<style>
#s1357{font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#1C1C1A;max-width:1200px}
#s1357 h2{margin:0 0 12px;font-size:26px}
#s1357 .wrap{display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start}
#s1357 .tbl{flex:999 1 640px;min-width:0;background:#FFFFFF;border:1px solid #E2E2DC;border-radius:14px}
#s1357 .side{flex:1 1 320px;display:flex;flex-direction:column;gap:12px;position:sticky;top:70px}
#s1357 .bar{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;padding:12px 14px;border-bottom:1px solid #ECECE6}
#s1357 .bar input{min-height:42px;font-size:16px;padding:0 12px;border:1px solid #CFCFC8;border-radius:10px;flex:1 1 280px;max-width:420px;margin:0}
#s1357 .bar span{font-size:13px;color:#5C5C57}
#s1357 table{width:100%;border-collapse:collapse;font-size:15px;min-width:620px}
#s1357 th{text-align:left;color:#2A2A27;font-size:15px;font-weight:700;padding:10px 8px;background:none;border-bottom:1px solid #ECECE6}
#s1357 th:first-child,#s1357 td:first-child{padding-left:14px}
#s1357 td{padding:8px;border-top:1px solid #F0F0EA;vertical-align:middle}
#s1357 tr.g td{background:#F4F4F1;font-size:14px;font-weight:700;color:#3A3A36;padding-top:10px;padding-bottom:10px}
#s1357 tr.g span{font-weight:400;color:#5C5C57}
#s1357 td.r{text-align:right}#s1357 td.c{text-align:center}
#s1357 .sub{font-size:12px;color:#5C5C57}
#s1357 tr.nil td.nm{color:#6B6B66}#s1357 tr.nil .st{color:#8A8A85}
#s1357 .sp{display:inline-flex;align-items:center;gap:6px}
#s1357 .sp button{width:36px;height:36px;min-height:36px;padding:0;border-radius:8px;border:1px solid #CFCFC8;background:#FFFFFF;color:#1C1C1A;font-size:18px;font-weight:600;cursor:pointer}
#s1357 .sp input{width:48px;max-width:48px;min-height:36px;margin:0;padding:2px;text-align:center;font-size:15px;font-weight:600;border:1px solid #E2E2DC;border-radius:8px}
#s1357 .sp.i button.p{border-color:#0F5F5F;background:#E6F2F2;color:#0F5F5F}
#s1357 .sp.o button.p{border-color:#C8792E;background:#FFF7ED;color:#8A4B0B}
#s1357 .sp.o input{color:#8A4B0B}
#s1357 tr.oi td{background:#FFFBF5}#s1357 tr.ii td{background:#F2F8F8}
#s1357 .no{font-size:12px;color:#8A8A85}
#s1357 .box{background:#FFFFFF;border:1px solid #E2E2DC;border-radius:14px;padding:14px;display:flex;flex-direction:column;gap:10px}
#s1357 .box.o{background:#FFF7ED;border-color:#F2D3AE}
#s1357 .box b.h{font-size:16px}#s1357 .box.o b.h{color:#8A4B0B}
#s1357 .pl{display:flex;flex-wrap:wrap;gap:6px}
#s1357 .pl label{position:relative;margin:0}
#s1357 .pl input{position:absolute;opacity:0;width:1px;height:1px;margin:0}
#s1357 .pl span{display:inline-flex;align-items:center;min-height:40px;padding:0 14px;border-radius:999px;border:1px solid #CFCFC8;background:#FFFFFF;font-size:15px;font-weight:500;cursor:pointer}
#s1357 .pl input:checked+span{background:#0F5F5F;border-color:#0F5F5F;color:#FFFFFF}
#s1357 .pl input:focus-visible+span{outline:2px solid #0F5F5F;outline-offset:2px}
#s1357 .line{font-size:14px;color:#3A3A36;white-space:pre-line}
#s1357 .go{display:block;width:100%;min-height:48px;border:0;border-radius:12px;color:#FFFFFF;font-size:16px;font-weight:700;cursor:pointer}
#s1357 .go.i{background:#0F5F5F}#s1357 .go.o{background:#C8792E}#s1357 .go:disabled{background:#B5B9B9}
</style>
<div id=s1357>
<h2>{{w.title}}</h2>
{% if not ok %}<div class=card><p style="font-size:17px">{{off}}</p></div>{% else %}
<form method=post action="{{url_for('s585_issue_many')}}" id=s1357iss autocomplete=off></form>
{% if order_ok %}<form method=post action="{{url_for('s1357_make')}}" id=s1357ord autocomplete=off></form>{% endif %}
<div class=wrap>
<div class=tbl>
<div class=bar><input type=search id=s1357q placeholder="{{w.search}}" aria-label="{{w.search}}"><span>{{w.rule}}</span></div>
<div style="overflow-x:auto"><table>
<tr><th>{{w.item}}</th><th style="text-align:right">{{w.stock}}</th><th style="text-align:center">{{w.issue}}</th>{% if order_ok %}<th style="text-align:center;color:#8A4B0B">{{w.order}}</th>{% endif %}</tr>
<tr class=g><td colspan=4>{{w.g_reg}} <span>{{w.g_reg2}}</span></td></tr>
{% for i in reg %}<tr class="it{{' nil' if i.nil}}" data-id="{{i.id}}" data-name="{{i.name}}" data-often='{{i.often}}'>
<td class=nm><b style="font-weight:500">{{i.name}}</b></td><td class="r st">{{i.stock_text}}</td>
<td class=c>{% if not i.nil %}<span class="sp i"><button type=button class=m aria-label="{{w.less}}">−</button><input name="q{{i.id}}" form=s1357iss inputmode=decimal placeholder=0 aria-label="{{i.name}}: {{w.issue}}" data-max="{{i.stock}}"><button type=button class=p aria-label="{{w.more}}">+</button></span>{% else %}<span class=no>{{w.nil}}</span>{% endif %}</td>
{% if order_ok %}<td class=c><span class="sp o"><button type=button class=m aria-label="{{w.less}}">−</button><input name="o{{i.id}}" form=s1357ord inputmode=decimal placeholder=0 aria-label="{{i.name}}: {{w.order}}"><button type=button class=p aria-label="{{w.more}}">+</button></span></td>{% endif %}</tr>
{% endfor %}
<tr class=g><td colspan=4>{{w.g_prn}} <span>{{w.g_prn2}}</span></td></tr>
{% for i in prn %}<tr class=it data-id="{{i.id}}" data-name="{{i.name}}">
<td class=nm><b style="font-weight:500">{{i.name}}</b>{% if i.sub %}<div class=sub>{{i.sub}}</div>{% endif %}</td><td class="r st">{{i.stock_text}}</td>
<td class=c><span class=no>{{i.why}}</span></td>
{% if order_ok %}<td class=c><span class="sp o"><button type=button class=m aria-label="{{w.less}}">−</button><input name="o{{i.id}}" form=s1357ord inputmode=decimal placeholder=0 aria-label="{{i.name}}: {{w.order}}"><button type=button class=p aria-label="{{w.more}}">+</button></span></td>{% endif %}</tr>
{% endfor %}
<tr id=s1357none style="display:none"><td colspan=4 class=no>{{w.none}}</td></tr>
</table></div></div>
<div class=side>
<div class=box><b class=h>{{w.issue}}</b><span style="font-size:14px;font-weight:600;color:#3A3A36">{{w.who}}</span>
<div class=pl role=radiogroup aria-label="{{w.who}}">{% for k, v in places %}<label><input type=radio name=place value="{{k}}" form=s1357iss><span>{{v}}</span></label>{% endfor %}</div>
<span class=line id=s1357il>{{w.inone}}</span><button class="go i" id=s1357is form=s1357iss disabled>{{w.isave}}</button></div>
{% if order_ok %}<div class="box o"><b class=h>{{w.olist}} — {{vendor}}</b><span class=line id=s1357ol>{{w.onone}}</span>
<button class="go o" id=s1357os form=s1357ord disabled>{{w.omake}}</button>
{% if open_n %}<a href="{{url_for('stationery_order')}}" style="font-size:13px">{{w.open}} ({{open_n}}) ›</a>{% endif %}</div>{% endif %}
</div></div>
<p style="margin:12px 2px 0;font-size:13px;color:#5C5C57">{{w.oldscr}} <a href="{{url_for('s568_issue', one=1)}}">{{w.old}}</a></p>
<script>(function(){var R=document.getElementById('s1357');if(!R)return;var W={{wjs|tojson}};
var FI=document.getElementById('s1357iss'),FO=document.getElementById('s1357ord'),IL=document.getElementById('s1357il'),IS=document.getElementById('s1357is'),
OL=document.getElementById('s1357ol'),OS=document.getElementById('s1357os'),Q=document.getElementById('s1357q'),NO=document.getElementById('s1357none');
var rows=Array.prototype.slice.call(R.querySelectorAll('tr.it'));
function val(i){var s=String(i.value||'').replace(/,/g,'').trim();if(!s)return 0;var v=Number(s);return (isFinite(v)&&v>=0)?v:NaN;}
function place(){var p=R.querySelector('input[name=place]:checked');return p?p.nextElementSibling.textContent:'';}
function upd(){var iss=[],ord=[],bad=false;rows.forEach(function(r){var nm=r.getAttribute('data-name'),qi=r.querySelector('.sp.i input'),qo=r.querySelector('.sp.o input');
var a=qi?val(qi):0,b=qo?val(qo):0;if(isNaN(a)||isNaN(b)){bad=true;return;}r.classList.toggle('ii',a>0);r.classList.toggle('oi',b>0);if(a>0)iss.push(nm+' '+a);if(b>0)ord.push(nm+' — '+b);});
var p=place();IL.textContent=bad?W.bad:(iss.length?(iss.join(', ')+(p?' → '+p:'')):W.inone);
IS.disabled=bad||!iss.length||!p||!!FI.getAttribute('data-sent');IS.textContent=FI.getAttribute('data-sent')?W.saving:(!iss.length?W.isave:(!p?W.pickwho:W.isave+' — '+iss.length+' '+W.items+', '+p));
if(OL){OL.textContent=ord.length?ord.join('\\n'):W.onone;OS.disabled=bad||!ord.length||!!(FO&&FO.getAttribute('data-sent'));OS.textContent=(FO&&FO.getAttribute('data-sent'))?W.making:(ord.length?W.omake+' — '+ord.length+' '+W.items+' ›':W.omake);}}
R.addEventListener('click',function(e){var b=e.target.closest?e.target.closest('.sp button'):null;if(!b)return;var i=b.parentNode.querySelector('input'),v=val(i);if(isNaN(v))v=0;
v=v+(b.classList.contains('p')?1:-1);var mx=Number(i.getAttribute('data-max'));if(i.getAttribute('data-max')&&isFinite(mx)&&v>mx)v=mx;i.value=v>0?String(v):'';upd();});
R.addEventListener('input',upd);R.addEventListener('change',upd);
Q.addEventListener('input',function(){var q=String(Q.value||'').trim().toLowerCase(),n=0;rows.forEach(function(r){var ok=!q||r.getAttribute('data-name').toLowerCase().indexOf(q)>=0;r.style.display=ok?'':'none';if(ok)n++;});NO.style.display=n?'none':'';});
[FI,FO].forEach(function(f){if(!f)return;f.addEventListener('submit',function(e){var bt=f===FI?IS:OS;if(bt.disabled||f.getAttribute('data-sent')){e.preventDefault();return;}f.setAttribute('data-sent','1');upd();});});
window.addEventListener('pageshow',function(){if(FI)FI.removeAttribute('data-sent');if(FO)FO.removeAttribute('data-sent');upd();});
var pre=new URLSearchParams(location.search).get('item');if(pre){var r=rows.filter(function(x){return x.getAttribute('data-id')===pre;})[0];if(r){var i=r.querySelector('.sp.i input');if(i){i.value='1';}r.scrollIntoView&&r.scrollIntoView({block:'center'});}}
upd();})();</script>{% endif %}
</div>"""

WORDS_S1357 = {
    "title": ("Stationery issue", "Stationery issue"), "search": ("Find an item — register, copy, A4…", "Item dhoondo — register, copy, A4…"),
    "rule": ("Issue only regular stationery · printed and numbered: order only", "Issue sirf regular stationery ka · printed aur numbered ka sirf Order"),
    "item": ("Item", "Item"), "stock": ("Stock", "Stock"), "issue": ("Issue", "Issue"), "order": ("Order", "Order"),
    "g_reg": ("Regular stationery", "Regular stationery"), "g_reg2": ("— issue and order", "— issue aur order"),
    "g_prn": ("Printed & numbered", "Printed & numbered"), "g_prn2": ("— no issue, order only · tracked by use", "— issue nahi hota, sirf order · use se track"),
    "nil": ("stock nil", "stock nil"), "less": ("One less", "Ek kam"), "more": ("One more", "Ek zyada"), "none": ("Nothing matches.", "Kuch nahi mila."),
    "who": ("Issued to?", "Kisko issue kiya?"), "inone": ("Nothing chosen to issue", "Issue ke liye kuch nahi chuna"),
    "isave": ("Save the issue", "Issue save karo"), "olist": ("Order list", "Order list"),
    "onone": ("Nothing yet — press + in the Order column", "Abhi kuch nahi — Order column mein + dabao"),
    "omake": ("Make the order", "Order banao"), "open": ("Orders open", "Khule order"),
    "oldscr": ("One item at a time:", "Ek-ek item dena ho to:"), "old": ("the old screen", "purana screen"),
}
WJS_S1357 = {"bad": ("Fix a number", "Number theek karo"), "saving": ("Saving…", "Save ho raha hai…"), "pickwho": ("Choose who first", "Pehle chuno: kisko"),
             "items": ("item(s)", "item"), "making": ("Making the order…", "Order ban raha hai…")}


def _s1357_words(d):
    i = 0                                                            # S1649 (F-2453): English for every login
    return {k: v[i] for k, v in d.items()}


# S789 fold: step 3 of many_page(), bound once under the name the layer after it calls
def _s1371_many_page_old(db, ok, flow):                                          # (S1357: re-bound -- the laptop issue screen with Order)
    if not _s1356_on(db):
        return _s1357_many_page_old(db, ok, flow)
    try:
        reg, prn = s1357_issue_rows(db, ok)
        w = _s1357_words(WORDS_S1357)
        wjs = dict(_s1357_words(WJS_S1357), inone=w["inone"], onone=w["onone"], isave=w["isave"], omake=w["omake"])
        if isinstance(flow, dict):
            flow = dict(flow, name="Stationery issue")
        oo = s1357_order_ok(db)
        open_n = db.execute("SELECT COUNT(*) FROM stk_order WHERE closed_at=''").fetchone()[0] if oo else 0
        return AR.page(S1357_ISSUE_TPL, ok=ok, off=OFF_LINE, reg=reg, prn=prn, places=PLACES, w=w, wjs=wjs, order_ok=oo,
                       vendor=S1235_VENDOR, open_n=open_n, flow=flow)
    except Exception as ex:                                          # noqa: BLE001
        print("stationery S1357: the issue screen failed (%r) -- S1356's screen is served" % ex, file=sys.stderr)
        return _s1357_many_page_old(db, ok, flow)


# ---------------------------------------------------------------- 2 the order: made from the issue screen, shown with its steps
def s1357_make_post():
    db = AR.get_db()
    if not s1357_order_ok(db):
        abort(403)
    meta = s1214_meta(db)
    m = s1214_model(db)
    num = {r["id"]: r for r in m.get("num") or []}
    act = {i["id"]: i for i in item_rows(db, active_only=True)}
    lines, bad = [], []
    for k, v in request.form.items():
        if not (k.startswith("o") and k[1:].isdigit()) or not str(v).strip():
            continue
        n = _num(v)
        iid = int(k[1:])
        if n is None or n < 0:
            bad.append(v)
            continue
        if n <= 0 or iid not in act:
            continue
        it = act[iid]
        kind, _w, src, _s = _s1214_kind(meta, iid)
        if kind == "numbered":
            size = _s1357_book(src, it["name"]) * int(math.ceil(n))
            nx = (num.get(iid) or {}).get("next") or ""
            text = ("%d–%d" % (int(nx), int(nx) + size - 1)) if nx else "%d book%s" % (int(math.ceil(n)), "" if n == 1 else "s")
            lines.append({"item_id": iid, "name": it["name"], "num": True, "text": text, "count": size, "books": int(math.ceil(n))})
        else:
            lines.append({"item_id": iid, "name": it["name"], "num": False, "text": "%s%s" % (_plain(n), (" " + it["unit"]) if it["unit"] else ""), "qty": n})
    if bad or not lines:
        flash(_W("Nothing ordered — " + ("“%s” is not a number." % bad[0] if bad else "press + in the Order column first."),
                 "Order nahi bana — " + ("“%s” number nahi hai." % bad[0] if bad else "pehle Order column mein + dabao.")))
        return redirect(url_for("s568_issue"))
    order_key = sorted(request.form.items())
    day = _today().isoformat()
    lj = json.dumps(lines, ensure_ascii=False)
    same = db.execute("SELECT id FROM stk_order WHERE day=? AND lines=? AND closed_at=''", (day, lj)).fetchone()
    if same:
        oid = same["id"]
    else:
        oid = db.execute("INSERT INTO stk_order(day, lines, text, how, by_whom, at) VALUES(?,?,?,?,?,?)",
                         (day, lj, _s1357_msg(lines, _today().strftime("%d-%m-%Y")), "made", _who(), _now())).lastrowid
        _audit(db, "stationery_order_made", {"id": oid, "lines": len(lines), "from": "issue screen", "n": len(order_key)})
        db.commit()
    return redirect(url_for("s1357_order_view", oid=oid))


S1357_ORDER_TPL = """<style>
#s1357v{font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#1C1C1A;max-width:1200px}
#s1357v h2{margin:0;font-size:26px}#s1357v .who{font-size:14px;color:#5C5C57;margin:2px 0 14px}
#s1357v .wrap{display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start}
#s1357v .l{flex:999 1 560px;min-width:0;display:flex;flex-direction:column;gap:12px}
#s1357v .r{flex:1 1 360px;display:flex;flex-direction:column;gap:12px}
#s1357v .card2{background:#FFFFFF;border:1px solid #E2E2DC;border-radius:14px;padding:14px;display:flex;flex-direction:column;gap:8px}
#s1357v table{width:100%;border-collapse:collapse;font-size:15px}
#s1357v th{text-align:left;font-size:15px;font-weight:700;color:#2A2A27;padding:8px;background:none;border-bottom:1px solid #ECECE6}
#s1357v td{padding:9px 8px;border-top:1px solid #F0F0EA}#s1357v .n{text-align:right}
#s1357v .msg{background:#E6F2EE;border-radius:14px;padding:12px 14px;font-size:14px;white-space:pre-line}
#s1357v .done{background:#E8F4EC;border:1px solid #A9D3B5;border-radius:14px;padding:14px 16px;display:flex;flex-direction:column;gap:6px;margin-bottom:14px}
#s1357v .done b{font-size:17px;color:#1E6B3A}
#s1357v .b1{min-height:46px;border:0;border-radius:12px;background:#0F5F5F;color:#FFFFFF;font-size:15px;font-weight:600;cursor:pointer}
#s1357v .b1:disabled{background:#B5B9B9}
#s1357v .b2{flex:1;min-height:42px;border-radius:10px;border:1px solid #0F5F5F;background:#FFFFFF;color:#0F5F5F;font-size:14px;font-weight:600;cursor:pointer}
#s1357v .b3{display:flex;align-items:center;justify-content:center;min-height:42px;border-radius:10px;background:#C8792E;color:#FFFFFF;font-size:14px;font-weight:700;text-decoration:none}
#s1357v .st{font-size:14px;font-weight:700}#s1357v .s{font-size:13px;color:#5C5C57}
@media print{body *{visibility:hidden}#s1357msg,#s1357msg *{visibility:visible}#s1357msg{position:absolute;left:0;top:0;width:100%}}
</style>
<div id=s1357v data-order="{{o.id}}">
{% if checked %}<div class=done><b>{{w.updated}} ✓</b><span>{% for l in lines %}{{l.name}} — {{n(l.came)}} {{w.of}} {{l.want}} {{w.came}}{% if l.left %}, <b style="color:#8A4B0B;font-size:14px">{{n(l.left)}} {{w.left}}</b>{% endif %}{{' · ' if not loop.last}}{% endfor %}</span>
<span class=s>{{w.stockup}}{% if closed %} {{w.allcame}}{% endif %}</span></div>{% endif %}
<h2>{% if closed %}{{w.closed}}{% elif o.how in done_how %}{{w.sent_t}}{% else %}{{w.made}} ✓{% endif %}</h2>
<p class=who>{{vendor}} · {{day}} · {{o.by_whom}}{% if o.how in done_how %} · {{w['how_' ~ o.how]}}{% endif %}{% if closed %} · {{o.closed_by}}{% endif %}</p>
<div class=wrap><div class=l>
<div class=card2 style="padding:4px 6px"><table><tr><th>{{w.item}}</th><th class=n>{{w.order}}</th><th class=n>{{w.came_h}}</th><th class=n>{{w.left_h}}</th></tr>
{% for l in lines %}<tr><td style="font-weight:500">{{l.name}}</td><td class=n>{{l.want}}</td><td class=n>{{n(l.came)}}</td><td class=n{% if l.left %} style="color:#8A4B0B;font-weight:600"{% endif %}>{{n(l.left) if l.left is not none else '—'}}</td></tr>{% endfor %}</table></div>
<div class=msg id=s1357msg>{{o.text}}</div>
</div>
<div class=r>{% if not closed %}
<span style="font-size:16px;font-weight:700">{{w.next}}</span>
<div class=card2><span class=st>1 · {{w.s1}}</span>
{% if send_to %}<button type=button class=b1 id=s1357send>{{w.send}}</button>{% else %}<button type=button class=b1 disabled>{{w.send}}</button><span class=s>{{w.nophone}}</span>{% endif %}
<div style="display:flex;gap:8px"><button type=button class=b2 id=s1357copy>{{w.copy}}</button><button type=button class=b2 id=s1357print>{{w.print}}</button></div>
<span class=s id=s1357said>{{w.s1note}}</span></div>
<div class=card2><span class=st>2 · {{w.s2}}</span><span class=s>{{w.s2note}}</span>
{% for p in waiting %}<a class=b3 href="{{url_for('s1357_check', bid=p.b.id, order=o.id)}}">{{w.check}} — {{p.stamp}}{% if p.b.bill_no %} · {{p.b.bill_no}}{% endif %} ›</a>{% else %}<span class=s style="color:#8A8A85">{{w.nowait}}</span>{% endfor %}</div>
<div class=card2><span class=st>3 · {{w.s3}}</span><span class=s>{{w.s3note}}</span>
<form method=post action="{{url_for('s1215_close')}}" style="margin:4px 0 0"><input type=hidden name=id value="{{o.id}}"><input type=hidden name=back value=view>
<button style="background:none;border:0;padding:0;color:#5C5C57;font-size:12px;text-decoration:underline;cursor:pointer">{{w.refused}}</button></form></div>
{% else %}<div class=card2><span class=s>{{w.closed_note}}</span></div>{% endif %}
<a href="{{url_for('s568_issue')}}" style="font-size:14px">‹ {{w.back}}</a></div></div>
</div>
<script>(function(){var R=document.getElementById('s1357v');if(!R)return;var ID=R.getAttribute('data-order'),TXT={{o.text|tojson}},VEND={{vendor|tojson}},TO={{send_to|tojson}},W={{wjs|tojson}};
var said=document.getElementById('s1357said');function say(s){if(said)said.textContent=s;}
function mark(how){var fd=new FormData();fd.append('id',ID);fd.append('how',how);return fetch({{url_for('s1357_mark')|tojson}},{method:'POST',body:fd,credentials:'same-origin',headers:{'X-Requested-With':'fetch'}}).catch(function(){});}
var c=document.getElementById('s1357copy');if(c)c.addEventListener('click',function(){if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(TXT);}else{var t=document.createElement('textarea');t.value=TXT;document.body.appendChild(t);t.select();document.execCommand('copy');document.body.removeChild(t);}mark('copied');say(W.copied);});
var p=document.getElementById('s1357print');if(p)p.addEventListener('click',function(){mark('printed');window.print();});
function poll(id,k){if(k>40)return;setTimeout(function(){fetch('/finance/api/supplier-msg/status?id='+id,{credentials:'same-origin'}).then(function(r){return r.json();}).then(function(j){
if(j.status==='sent'){say(W.sent);}else if(j.status==='failed'){say(W.failed);poll(id,k+1);}else{poll(id,k+1);}}).catch(function(){poll(id,k+1);});},15000);}
var sb=document.getElementById('s1357send');if(sb)sb.addEventListener('click',function(){if(sb.disabled)return;sb.disabled=true;say(W.sending);
fetch('/finance/api/supplier-msg/queue',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-Requested-With':'fetch'},body:JSON.stringify({kind:'stationery',vendor:VEND,to:TO,text:TXT})})
.then(function(r){return r.json().catch(function(){return {ok:false,message:'('+r.status+')'};});}).then(function(j){if(j.ok){mark('sent');say(W.queued);poll(j.id,0);}else{say(W.notsent+' '+(j.message||j.error||''));sb.disabled=false;}})
.catch(function(){say(W.notsent);sb.disabled=false;});});})();</script>"""

WORDS_V_S1357 = {
    "made": ("Order made", "Order ban gaya"), "sent_t": ("Order sent — waiting for it", "Order bhej diya — aane ka intezaar"),
    "closed": ("Order closed", "Order band"), "how_sent": ("sent from the reception phone", "reception phone se bheja"),
    "how_copied": ("copied", "copy kiya"), "how_printed": ("printed", "print kiya"),
    "item": ("Item", "Item"), "order": ("Order", "Order"), "came_h": ("Came", "Aaya"), "left_h": ("Still to come", "Baaki"),
    "next": ("What to do now", "Ab kya karna hai"), "s1": ("Send the order", "Order bhejo"), "send": ("Send from the reception phone", "Reception phone se bhejo"),
    "nophone": ("No WhatsApp number for the supplier on the Vendors page — Copy and send it.", "Vendors page par supplier ka WhatsApp number nahi — Copy karke bhejo."),
    "copy": ("Copy", "Copy karo"), "print": ("Print", "Print"), "s1note": ("WhatsApp goes from the reception phone to the supplier.", "WhatsApp reception phone se supplier ko jaata hai."),
    "s2": ("The order came — check the scanned challan or bill", "Order aaya — scan hua challan ya bill check karo"),
    "s2note": ("Reception scans it; its lines wait here to be checked: correct them, add a new item, Save — the order updates.",
               "Reception scan karti hai; uski lines yahan check ke liye aati hain: theek karo, naya item jodo, Save — order update ho jata hai."),
    "check": ("Check the lines", "Lines check karo"), "nowait": ("No scanned paper waiting yet.", "Abhi koi scan check ke liye nahi."),
    "s3": ("The order closes itself", "Order apne aap band hoga"),
    "s3note": ("When the scanned challans / bills bring every item, the order closes by itself. Anything short stays under 'Still to come'.",
               "Jab scan hue challan / bill se sab item aa jayenge, order khud band ho jayega. Kuch kam aaya to 'Baaki' mein dikhta rahega."),
    "refused": ("The supplier refused? Close the order without the goods", "Supplier ne mana kar diya? Order bina maal ke band karo"),
    "closed_note": ("Closed — kept in the history.", "Band — history mein rakha hai."), "back": ("Stationery issue", "Stationery issue"),
    "updated": ("Order updated", "Order update ho gaya"), "of": ("of", "of"), "came": ("came", "aaya"), "left": ("still to come", "baaki"),
    "stockup": ("The stock went up.", "Stock badh gaya."), "allcame": ("Everything came — the order closed itself.", "Sab aa gaya — order apne aap band ho gaya."),
}
WJS_V_S1357 = {"copied": ("Copied — paste it in WhatsApp.", "Copy ho gaya — WhatsApp mein paste karo."), "sending": ("Sending…", "Bhej rahe hain…"),
               "queued": ("Queued for the reception phone — it goes out within a few minutes.", "Reception phone ki line mein — kuch minute mein chala jayega."),
               "sent": ("Sent from the reception phone ✓", "Reception phone se chala gaya ✓"),
               "failed": ("The reception phone could not send it yet — it tries again; or Copy and send it.", "Reception phone abhi nahi bhej paaya — phir koshish karega; ya Copy karke bhejo."),
               "notsent": ("Not sent — Copy and send it.", "Nahi gaya — Copy karke bhejo.")}


def _s1357_waiting(db):
    try:
        return to_sort(db)
    except Exception:                                                # noqa: BLE001
        return []


def s1357_order_view(oid):
    db = AR.get_db()
    if not s1357_order_ok(db):
        abort(403)
    s1357_settle(db)
    o = db.execute("SELECT * FROM stk_order WHERE id=?", (oid,)).fetchone()
    if o is None:
        abort(404)
    lines = _s1357_order_state(db, o)
    closed = bool(o["closed_at"])
    w = _s1357_words(WORDS_V_S1357)
    return AR.page(S1357_ORDER_TPL, o=o, lines=lines, closed=closed, w=w, wjs=_s1357_words(WJS_V_S1357), vendor=S1235_VENDOR,
                   send_to=supplier_phone(db, _skey(S1235_VENDOR)), day=_dmy(o["day"]), done_how=DONE_HOW_S1357,
                   waiting=[] if closed else _s1357_waiting(db), checked=request.args.get("checked"),
                   n=lambda x: _s1214_n(x) if x is not None else "—", flow=AR._flow("Order", url_for("s568_issue")))


def s1357_mark_post():
    db = AR.get_db()
    if not s1357_order_ok(db):
        abort(403)
    how = (request.form.get("how") or "").strip()
    try:
        oid = int(request.form.get("id") or 0)
    except ValueError:
        oid = 0
    if how in DONE_HOW_S1357:
        rank = {"made": 0, "printed": 1, "copied": 2, "sent": 3}
        o = db.execute("SELECT how FROM stk_order WHERE id=?", (oid,)).fetchone()
        if o is not None and rank.get(how, 0) >= rank.get(o["how"] or "made", 0):
            db.execute("UPDATE stk_order SET how=? WHERE id=?", (how, oid))
            _audit(db, "stationery_order_" + how, {"id": oid})
            db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- 3 the check of a scanned paper (S674's own form and post)
S1357_CHECK_TPL = SORT_CSS + PAPER_FORM + """<h2 style="margin-bottom:4px">{{w.title}}</h2>
<p class=muted style="margin-top:0">{{w.lead}} <a href="{{paper_url}}">{{w.see}} ›</a></p>
<datalist id=s674items>{% for i in f.products %}<option value="{{i.name}}">{% endfor %}</datalist><datalist id=s568units>{% for u in units %}<option value="{{u}}">{% endfor %}</datalist>
{% if p %}<div class=card>{{paperform(p, url_for('s674_sort_save'), owner, words, f.products, back)}}</div>{% else %}<div class=card><p class=muted>{{w.gone}}</p></div>{% endif %}
<p style="font-size:14px"><a href="{{back_url}}">‹ {{w.back}}</a></p>"""
WORDS_C_S1357 = {"title": ("The order came — check the scanned lines", "Order aaya — scan ki lines check karo"),
                 "lead": ("Each line: the item (pick ours, or type a new one), the quantity, Clinic or NK. One Save.",
                          "Har line: item (hamari list se chuno, ya naya likho), kitna, Clinic ya NK. Ek Save."),
                 "see": ("See the paper", "Paper dekho"), "gone": ("This paper is already checked — nothing waits.", "Yeh paper check ho chuka — kuch baaki nahi."),
                 "back": ("The order", "Order")}


def s1357_check(bid):
    db = AR.get_db()
    if not s1357_order_ok(db) or not may_sort(db):
        abort(403)
    oid = request.args.get("order") or ""
    f = flow_view(db, _ym())
    p = next((x for x in f.get("to_sort") or [] if x["b"]["id"] == bid), None)
    owner = _role() == "owner"
    back = ("order:%s:%d" % (oid, bid)) if str(oid).isdigit() else "sort"
    back_url = url_for("s1357_order_view", oid=int(oid)) if str(oid).isdigit() else url_for("s568_issue")
    return AR.page(S1357_CHECK_TPL, f=f, p=p, owner=owner, words=OWNER_WORDS if owner else STAFF_WORDS, units=UNITS, dmy=_dmy, plain=_plain,
                   rs=rs, href=_href, statepill=_statepill, back=back, back_url=back_url, paper_url=_href(bid), w=_s1357_words(WORDS_C_S1357),
                   flow=AR._flow("Check", back_url))


def _back(form):                                                      # (S1357: re-bound -- back to the order after a check)
    v = form.get("back") or ""
    mm = re.fullmatch(r"order:(\d+):(\d+)", v)
    if mm:
        return url_for("s1357_order_view", oid=int(mm.group(1)), checked=mm.group(2))
    if v == "view":
        try:
            return url_for("s1357_order_view", oid=int(form.get("id") or 0))
        except Exception:                                            # noqa: BLE001
            pass
    return _s1357_back_old(form)


def may_sort(db, role=None):                                          # (S1357: re-bound -- Shavez checks his orders' papers)
    role = _role() if role is None else role
    return _s1357_may_sort_old(db, role) or (role == "manager" and s1357_order_ok(db, role))


def s1357_order_page():
    """S1215's demand order page with its back link by role (the owner: the Stationery page; Shavez: the issue screen)."""
    db = AR.get_db()
    if not s1357_order_ok(db):
        abort(403)
    s1357_settle(db)
    if S1357_DEMAND_TPL is None:
        return s1215_order_page()
    back = url_for("s568_stock") if _role() == "owner" else url_for("s568_issue")
    rows = s1215_order_rows(db)
    return AR.page(ORDER_ROW_S1215 + S1357_DEMAND_TPL, rows=rows, low_n=len([r for r in rows if r["is_low"]]), kept=s1215_kept(db),
                   send_vendor=S1235_VENDOR, send_to=supplier_phone(db, _skey(S1235_VENDOR)),
                   head=ORDER_HEAD_S1215, day=_today().strftime("%d-%m-%Y"), n=lambda x: _s1214_n(x) if x is not None else "—",
                   back_url=back, flow=AR._flow("Demand order", back))


def _s1357_demand_tpl():
    o = ORDER_TPL_S1215
    a = "<p style=\"margin:0 0 4px\"><a href=\"{{url_for('s568_stock')}}\">‹ Stationery</a></p>"
    if o.count(a) != 1:
        raise ValueError("S1357 cut: the order page's back link")
    return o.replace(a, "<p style=\"margin:0 0 4px\"><a href=\"{{back_url}}\">‹ Stationery</a></p>", 1)


try:
    S1357_DEMAND_TPL = _s1357_demand_tpl()
except ValueError as _ex1357:
    S1357_DEMAND_TPL = None
    print("stationery S1357: %s -- the owner's order page is served as it is" % _ex1357, file=sys.stderr)


def s1357_keep_post():
    if not s1357_order_ok():
        abort(403)
    return s1215_keep_post()


def s1357_close_post():
    if not s1357_order_ok():
        abort(403)
    if (request.form.get("back") or "") == "view":
        db = AR.get_db()
        try:
            oid = int(request.form.get("id") or 0)
        except ValueError:
            oid = 0
        if db.execute("UPDATE stk_order SET closed_at=?, closed_by=? WHERE id=? AND closed_at=''", (_now(), _who() + " (without the goods)", oid)).rowcount:
            _audit(db, "stationery_order_closed", {"id": oid, "why": "refused"})
            db.commit()
        return redirect(url_for("s1357_order_view", oid=oid))
    return s1215_close_post()


# ---------------------------------------------------------------- 6 his command console
# S789 fold: the first s1357_console_lines(), bound once under the name the layer after it calls
def _s1364_console_old(db):
    s1357_settle(db)
    out = []
    today = _today().isoformat()
    paper = received_rows(db)
    extra = _s1214_rows(db, "SELECT * FROM stk_recv WHERE voided_at=''")
    prints = _s1214_rows(db, "SELECT * FROM stk_print WHERE voided_at=''")
    for o in _s1214_rows(db, "SELECT * FROM stk_order WHERE closed_at='' ORDER BY id"):
        ls = _s1357_order_state(db, o, paper, extra, prints)
        url = url_for("s1357_order_view", oid=o["id"])
        came = [l for l in ls if l["came"]]
        short = [l for l in ls if l["left"]]
        d = _dmy(o["day"])[:5]
        if came and short:
            out.append({"level": "flag", "url": url, "text": "Stationery SHORT — %s (order %s)" % (
                "; ".join("%s: %s of %s came" % (l["name"], _s1214_n(l["came"]), l["want"]) for l in short[:3]), d)})
        elif (o["how"] or "made") not in DONE_HOW_S1357:
            out.append({"level": "flag", "url": url, "text": "Stationery order %s made, not sent yet — %d item%s" % (d, len(ls), "" if len(ls) == 1 else "s")})
        else:
            out.append({"level": "info", "url": url, "text": "Stationery order sent %s — %s, %d item%s, waiting" % (d, S1235_VENDOR, len(ls), "" if len(ls) == 1 else "s")})
    for o in _s1214_rows(db, "SELECT * FROM stk_order WHERE closed_at LIKE ? AND closed_by LIKE 'auto%'", (today + "%",)):
        out.append({"level": "info", "url": url_for("s1357_order_view", oid=o["id"]), "text": "Stationery order %s received in full" % _dmy(o["day"])[:5]})
    ws = _s1357_waiting(db)
    if ws:
        out.append({"level": "flag", "url": url_for("s674_sort") if "s674_sort" in AR.app.view_functions else url_for("s568_stock"),
                    "text": "Stationery: %d scanned challan%s to check" % (len(ws), "" if len(ws) == 1 else "s")})
    reg, _prn = s1357_issue_rows(db, True)
    nil = [r["name"] for r in reg if r["nil"]]
    if nil:
        out.append({"level": "flag", "url": url_for("s568_issue"), "text": "Stationery stock nil — %s" % ", ".join(nil[:4]) + (" +%d" % (len(nil) - 4) if len(nil) > 4 else "")})
    return out


def s1357_console():
    db = AR.get_db()
    if _role() != "owner":
        abort(403)
    try:
        return {"ok": True, "lines": s1357_console_lines(db)}
    except Exception as ex:                                          # noqa: BLE001
        return {"ok": False, "error": repr(ex)[:200], "lines": []}


def _s1357_reg():
    try:
        sw = sys.modules.get("switches")
        if sw is not None and hasattr(sw, "register"):
            sw.register(ORDER_SWITCH_S1357, "Stationery orders for Shavez", "Stock & procedure room",
                        "Shavez makes, sends and checks stationery orders (you always can).", "off")
    except Exception:                                                # noqa: BLE001
        pass


# ============================================================================================== S1364_STATIONERY_ENVELOPES
# S1364 (Scan App S711, 15-Dec-2026). The owner's words 11:50-12:00 IST and his 'Build' 12:07 on the X-ray mock-up v5
# (canvas GdvJuByneS8KAXPteykjVG): "small x-rays are done more"; "one envelope per patient, all films go in one envelope, if both
# size films used for a patient then 1 large is used"; "envelopes get printed 250 at a time". Re-bound here as every block above:
#  1 THE X-RAY RECORDS' USE: one envelope per X-ray slip (one patient's visit) -- LARGE when any of its studies takes an 11x14
#    film, else SMALL when every study is 8x10, else '' (a study whose size is not set). (Was: one per study.)
#  2 THE TWO X-RAY ENVELOPES are used by the X-ray records, not by the drop between two shelf counts: 'Used a month' = the last
#    30 days of X-ray slips; the stock now = the last count + prints - the X-rays since it; under a month left = low.
#  3 THE ORDER: a low X-ray envelope is ticked on the demand order with 250 (printed 250 at a time).
#  4 READ-ONLY DOOR /stationery/api/envelopes (owner, manager): each size's left, used in 30 days, days left, low -- for the X-ray
#    page's film cards (the finance app reads it in his browser). His console door adds a line when a size is low.
#  5 THE SWITCH of S1365 (automatic X-ray film orders, made in the finance app) on his Switches card: xray.auto_order, OFF.
S1364 = "S1364"
ENV_PRINT_S1364 = 500                                                 # a lot is 500 (S1396, his word 15-Dec; was 250)
ENV_DAYS_S1364 = 30                                                   # under a month left = low


def s1214_xrays(after, upto=None, cut=None, cut_to=None):            # noqa: F811  (S1364: re-bound -- one envelope per patient)
    """{'11x14': n, '8x10': n, '': n} -- X-ray SLIPS in use (state ok) after the day `after` (up to `upto`, inclusive): one envelope
    per slip -- large when any of its studies takes an 11x14 film, else small when every study is 8x10, else '' (size not set)."""
    out = {"11x14": 0, "8x10": 0, "": 0}
    c = _s1214_fin()
    if c is None:
        return None
    try:
        sizes = {}
        for sid, sz in c.execute("SELECT service_id, size FROM xf_study"):
            sizes.setdefault(sid, set()).add((sz or "").strip())
        q = ("SELECT i.slip_id, i.service_id FROM slip_item i JOIN slip s ON s.id=i.slip_id WHERE i.kind='xray' AND s.state='ok' AND s.day>?" +
             (" AND s.day<=?" if upto else ""))
        per = {}
        for slip_id, sid in c.execute(q, (after, upto) if upto else (after,)):
            per.setdefault(slip_id, []).append(sizes.get(sid, set()))
        for zs in per.values():
            if any("11x14" in z for z in zs):
                out["11x14"] += 1
            elif zs and all("8x10" in z for z in zs):
                out["8x10"] += 1
            else:
                out[""] += 1
    except sqlite3.Error:
        return None
    finally:
        c.close()
    return out


def _s1364_src(db):
    return {r["item_id"]: r["src"] for r in _s1214_rows(db, "SELECT item_id, src FROM stk_meta") if r["src"] in ENV_SRC_S1214}


def s1214_model(db):                                                  # (S1364: re-bound -- the X-ray envelopes by the X-ray records)
    m = _s1364_model_old(db)
    try:
        src = _s1364_src(db)
        if not src:
            return m
        since = (_today() - datetime.timedelta(days=ENV_DAYS_S1364)).isoformat()
        x30 = s1214_xrays(since)
        for r in m.get("cnt") or []:
            s = src.get(r["id"])
            if not s:
                continue
            size, word = ENV_SRC_S1214[s]
            left = r["exp"]["val"] if (r.get("exp") and r["exp"].get("val") is not None) else r.get("now")
            per30 = x30[size] if x30 is not None else None
            r["s1364"] = {"size": size, "word": word, "left": left, "per30": per30,
                          "days": (left / (per30 / float(ENV_DAYS_S1364))) if (left is not None and per30) else None}
            if per30 is not None:
                r["used"] = per30                                    # 'used a month' = the X-ray records' last 30 days
            if left is not None:
                r["now"] = left
                r["is_low"] = bool((r["s1364"]["days"] is not None and r["s1364"]["days"] < ENV_DAYS_S1364) or left <= 0
                                   or (r.get("low") is not None and left <= r["low"]))
    except Exception as ex:                                          # noqa: BLE001 -- the page as before
        print("stationery S1364 envelopes: %s" % ex, file=sys.stderr)
    return m


def s1215_order_rows(db):                                             # (S1364: re-bound -- envelopes 250 at a time)
    rows = _s1364_order_rows_old(db)
    try:
        src = _s1364_src(db)
        for r in rows:
            if r["id"] in src:
                r["sug"] = str(ENV_PRINT_S1364) if r["is_low"] else ""
    except Exception as ex:                                          # noqa: BLE001
        print("stationery S1364 order: %s" % ex, file=sys.stderr)
    return rows


def s1364_envelopes(db):
    """{'small': {...}, 'large': {...}} -- each X-ray envelope's left, used in 30 days, days left, low, name."""
    out = {}
    m = s1214_model(db)
    for r in m.get("cnt") or []:
        e = r.get("s1364")
        if not e:
            continue
        out[e["word"]] = {"name": r["name"], "left": e["left"], "per30": e["per30"], "days": (int(e["days"]) if e["days"] is not None else None),
                          "low": bool(r.get("is_low")), "print": ENV_PRINT_S1364}
    return out


def s1364_envelopes_door():
    from flask import jsonify as _j
    db = AR.get_db()
    if _role() not in ("owner", "manager"):
        abort(403)
    try:
        return _j(ok=True, envelopes=s1364_envelopes(db), url=url_for("s568_stock"))
    except Exception as ex:                                          # noqa: BLE001
        return _j(ok=False, error=repr(ex)[:160])


def s1357_console_lines(db):                                          # (S1364: re-bound -- a low X-ray envelope)
    out = _s1364_console_old(db)
    try:
        for word, e in sorted(s1364_envelopes(db).items()):
            if e["low"]:
                out.append({"level": "flag", "url": url_for("stationery_order") if "stationery_order" in AR.app.view_functions else url_for("s568_stock"),
                            "text": "X-ray envelopes %s: %s left%s — %d to print on the stationery order" % (
                                word, _s1214_n(e["left"]) if e["left"] is not None else "?",
                                (", about %d days" % e["days"]) if e["days"] is not None else "", ENV_PRINT_S1364)})
    except Exception as ex:                                          # noqa: BLE001
        print("stationery S1364 console: %s" % ex, file=sys.stderr)
    return out


def _s1364_reg():
    """S1365's switch lives here, on his one Switches card (the X-ray film orders are made in the finance app, which reads it)."""
    try:
        sw = sys.modules.get("switches")
        if sw is not None and hasattr(sw, "register"):
            sw.register("xray.auto_order", "Automatic X-ray film orders", "Stock & procedure room",
                        "Film orders made and sent by themselves (1 box per size, when under 10 days are left), Awdhesh told, reminders to you and Shavez.", "off")
    except Exception:                                                # noqa: BLE001
        pass


# ============================================================================================== S1371_STATIONERY_ONE_PAGE
# S1371 (Scan App S713, 15-Dec-2026). The owner's words 15:58, 16:34, 16:42 and his 'build' 16:53 IST on mock-up v10 (canvas
# WqiLTYFAqp3btu5QHHM8Xg). Re-bound here as every block above; nothing above is edited.
#  1 ONE PAGE /stationery: four buttons on top, the Issue / Order side panel beside the list, every section folded. Regular stationery
#    (issue and order) . Printed and numbered (order) . This month's issues . Orders . Who uses what . Count . Variety . Received .
#    Settings. Each old part is the old page's own (S1356's cuts). /stationery?view=old as before.
#  2 ISSUES, two views: BY ISSUE (one place on one day = one issue, its lines under it) and BY ITEM (the item, its dates and places).
#    Void = a second tap on the same button (no dialog); voided lines in their own fold.
#  3 WHO USES WHAT (table stk_use: place . their name . our item): the place's own names come first on the issue list, the search
#    finds them, the issue keeps the name (stationery_move.use_word). A name a place uses is never added as a second item.
#    /stationery/uses -- the owner and Shavez add or remove a name (kept, never deleted).
#  4 The data step (once, undoable): his names; 'Expense copy' merged into the Anmol copy (it is the Lab's name for it).
#  5 The order page's words and the check page (the paper's photo, 'Against the order') as screens 6 and 7.
#  Switches: stationery.one_page (his page, the data step turns it ON) . stationery.one_page_staff (Shavez's, absent = OFF).
S1371 = "S1371"
ONE_SWITCH_S1371 = "stationery.one_page"
STAFF_SWITCH_S1371 = "stationery.one_page_staff"
SEED_KEY_S1371 = "stationery.s1371_seed"
SEED_BY_S1371 = "S1371 (his list of 15-12-2026)"
PLACE_ORDER_S1371 = ("reception", "sanjeevni", "lab", "xray", "dth", "clinic")
USES_S1371 = (("lab", "CA register", "Register 104 pages"), ("lab", "Expense copy", "Small copy Anmol 96 pages"),
              ("lab", "Lab register", "Register 192 pages"), ("reception", "OPD register", "Register 72 pages"),
              ("reception", "Lab reception register", "Register 104 pages"), ("sanjeevni", "Daily detail", "Copy Classmate 72 pages"))
MERGE_S1371 = ("Expense copy", "Small copy Anmol 96 pages")
DDL_S1371 = ("CREATE TABLE IF NOT EXISTS stk_use(id INTEGER PRIMARY KEY, place TEXT NOT NULL, item_id INTEGER NOT NULL, word TEXT NOT NULL, "
             "by_whom TEXT, at TEXT, removed_at TEXT NOT NULL DEFAULT '', removed_by TEXT NOT NULL DEFAULT '')",)


def ensure(db):
    """Additive and idempotent. Two gunicorn workers start at once: 'already exists' from the second is normal.
    S789 fold: every layer of it written once below, in the order they ran."""
    for d in DDL:
        try:
            db.execute(d)
        except sqlite3.OperationalError as ex:
            if "already exists" not in str(ex).lower():
                raise
    ensure_s674(db)                                                  # S674: the statement table; side and stmt_id on stationery_line
    db.commit()
    # was S1214: S568's ensure, then the new tables
    _s1214_tables(db)
    db.commit()
    # was S1215: S1214's ensure, then the K2 tables
    for d in DDL_S1215:
        try:
            db.execute(d)
        except sqlite3.OperationalError as ex:
            if "already exists" not in str(ex).lower():
                raise
    db.commit()
    # was S1260: the old ensure, then stk_print.state
    try:
        cols = [r[1] for r in db.execute("PRAGMA table_info(stk_print)").fetchall()]
        if cols and "state" not in cols:
            db.execute("ALTER TABLE stk_print ADD COLUMN state TEXT NOT NULL DEFAULT ''")
            db.commit()
    except sqlite3.OperationalError as ex:
        if "duplicate column" not in str(ex).lower():
            raise
    # was S1371: the old ensure, then stk_use and use_word
    for d in DDL_S1371:
        try:
            db.execute(d)
        except sqlite3.OperationalError as ex:
            if "already exists" not in str(ex).lower():
                raise
    try:
        if "use_word" not in [r[1] for r in db.execute("PRAGMA table_info(stationery_move)").fetchall()]:
            db.execute("ALTER TABLE stationery_move ADD COLUMN use_word TEXT NOT NULL DEFAULT ''")
    except sqlite3.OperationalError as ex:
        if "duplicate column" not in str(ex).lower():
            raise
    db.commit()


def s1371_on(db, role=None):
    role = _role() if role is None else role
    key = ONE_SWITCH_S1371 if role == "owner" else STAFF_SWITCH_S1371
    return role in ("owner", "manager") and (_setting(db, key, "off") or "").strip().lower() == "on"


# ---------------------------------------------------------------- the names: who calls our item what
def s1371_uses(db):
    """The live names whose item is on the list: [{id, place, item_id, word}], in the places' order."""
    act = {i["id"] for i in item_rows(db, active_only=True)}
    rk = {k: n for n, k in enumerate(PLACE_ORDER_S1371)}
    out = [r for r in _s1214_rows(db, "SELECT * FROM stk_use WHERE removed_at='' ORDER BY id") if r["item_id"] in act and r["place"] in PLACE_WORD]
    return sorted(out, key=lambda r: (rk.get(r["place"], 9), r["word"].lower()))


def _s1371_single(uses):
    """{(place, item id): word} where the place has exactly ONE name for the item."""
    n = {}
    for u in uses:
        n.setdefault((u["place"], u["item_id"]), []).append(u["word"])
    return {k: v[0] for k, v in n.items() if len(v) == 1}


def _s1371_named(db, name):
    """The one active item that some place calls `name` (normalised) -- never when an active item itself has that name."""
    k = norm(name)
    if not k or any(norm(i["name"]) == k for i in item_rows(db, active_only=True)):
        return None
    hit = {u["item_id"] for u in s1371_uses(db) if norm(u["word"]) == k}
    return hit.pop() if len(hit) == 1 else None


def add_item(db, name, unit, rate, low, who=None, paper=None):        # (S1371: re-bound -- a place's name is never a second item)
    iid = _s1371_named(db, name)
    return (iid, False) if iid else _s1371_add_item_old(db, name, unit, rate, low, who, paper)


def resolve_product(db, name, unit, who, paper):                      # (S1371: re-bound -- the same, for a challan's line)
    iid = _s1371_named(db, name)
    return (iid, False) if iid else _s1371_resolve_old(db, name, unit, who, paper)


def issue(db, iid, qty, place, who=None, use=None):                   # (S1371: re-bound -- the issue keeps the place's name)
    it, q, before = _s1371_issue_old(db, iid, qty, place, who)
    word = use if use is not None else _s1371_single(s1371_uses(db)).get((place, iid), "")
    if word:
        db.execute("UPDATE stationery_move SET use_word=? WHERE id=(SELECT MAX(id) FROM stationery_move)", (word,))
    return it, q, before


# ---------------------------------------------------------------- the issues, two views
def _s1371_groups(rows, by, full=False):
    """Lines clubbed: by 'issue' = one place on one day; by 'item' = the item, its dates. Newest first."""
    W = lambda en, hi: _W(en, hi)                                     # noqa: E731
    day = lambda v: W("no date", "date nahi") if v["hist"] else (_dmy(v["day"]) if full else _dmy(v["day"])[:5])  # noqa: E731
    gs, order = {}, []
    for v in rows:
        k = ((v["day"] if not v["hist"] else ""), v["pk"]) if by == "issue" else (v["iid"],)
        if k not in gs:
            gs[k] = []
            order.append(k)
        gs[k].append(v)
    if by == "item":
        order.sort(key=lambda k: gs[k][0]["item"].lower())
    out = []
    for k in order:
        ls = sorted(gs[k], key=lambda v: v["id"]) if by == "issue" else gs[k]     # one issue reads in the order it was entered
        live = [v for v in ls if not v["voided"]]
        if by == "issue":
            n = len({(v["iid"], v["word"]) for v in live})
            who = []
            for v in ls:
                if v["who"] and v["who"] not in who:
                    who.append(v["who"])
            out.append({"a": "%s · %s" % (day(ls[0]), ls[0]["place"]), "b": "%d item%s" % (n, "" if n == 1 else "s"),
                        "c": ("%s %s" % (W("by", "—"), ", ".join(who))) if who and not ls[0]["hist"] else "",
                        "lines": [dict(v, l1=v["word"] or v["item"], l2=v["item"] if v["word"] else "") for v in ls]})
        else:
            n = len({v["day"] for v in live})
            t = sum(v["qty"] for v in live)
            out.append({"a": ls[0]["item"], "b": ("%s %s" % (_plain(t), ls[0]["unit"])).strip() + ("" if full else W(" this month", " is mahine")),
                        "c": W("issued on %d date%s" % (n, "" if n == 1 else "s"), "%d din issue hua" % n),
                        "lines": [dict(v, l1="%s · %s" % (day(v), v["place"]), l2=(W("as ", "") + v["word"]) if v["word"] else "") for v in ls]})
    return out


def s1371_issued(db):
    """This month's live lines, its voided ones, the earlier months and Shavez's undated sheet -- each line with the place's name."""
    ym = _ym()
    byid = {i["id"]: i for i in item_rows(db)}
    lastc = {r["item_id"]: r["t"] for r in _s1214_rows(db, "SELECT item_id, MAX(ts) AS t FROM stationery_count GROUP BY item_id")}
    single = _s1371_single(s1371_uses(db))
    now, void, old, sheet = [], [], [], []
    for x in _s1214_rows(db, "SELECT * FROM stationery_move ORDER BY day DESC, ts DESC, id DESC"):
        v = _issue_view(x, byid, lastc)
        v.update(iid=x["item_id"], pk=x["place"], word=(x.get("use_word") or "") or ("" if v["hist"] else single.get((x["place"], x["item_id"]), "")))
        (sheet if v["hist"] else old if (x["day"] or "")[:7] != ym else void if v["voided"] else now).append(v)
    return {"now": now, "void": void, "old": old, "sheet": sheet,
            "by_issue": _s1371_groups(now, "issue"), "by_item": _s1371_groups(now, "item"),
            "old_issue": _s1371_groups(old, "issue", True), "old_item": _s1371_groups(old, "item", True), "sheet_g": _s1371_groups(sheet, "issue", True)}


# ---------------------------------------------------------------- the page
WORDS_S1371 = {
    "title": ("Stationery", "Stationery"), "b_issue": ("Issue something", "Issue karo"), "b_order": ("Order", "Order"),
    "b_sets": ("Monthly sets", "Mahine ke set"), "b_recv": ("Received", "Aaya hua"),
    "reg": ("Regular stationery", "Regular stationery"), "reg_s": ("issue and order", "issue aur order"),
    "num": ("Printed and numbered", "Printed aur numbered"), "num_s": ("order only", "sirf order"),
    "iss": ("This month's issues", "Is mahine ke issue"), "ord": ("Orders", "Order"), "map": ("Who uses what", "Kaun kya maangta hai"),
    "map_s": ("each place's own names for our items", "har jagah ka apna naam"), "cnt": ("Count the main stock", "Ginti"),
    "cnt_s": ("last count", "pichhli ginti"), "vs": ("Variety Stationers", "Variety Stationers"),
    "rec": ("Received and new prints", "Aaya hua aur naye print"), "set": ("Settings", "Settings"),
    "set_s": ("the item list · the old page", ""), "by_issue": ("By issue", "Issue ke hisaab se"), "by_item": ("By item", "Item ke hisaab se"),
    "none": ("None yet.", "Abhi kuch nahi."), "void": ("Void", "Void"), "voided": ("The voided lines", "Void ki hui lines"),
    "voided_s": ("wrong lines, struck through, already out of the stock", "galat lines, kaati hui"),
    "earlier": ("Earlier months", "Pichhle mahine"), "sheet": ("Before the opening count", "Pehli ginti se pehle"),
    "sheet_s": ("Shavez's sheet, no dates; not in the stock", "Shavez ki sheet, bina date"),
    "over": ("above the stock then", "stock se zyada"), "pre": ("before the latest count", "pichhli ginti se pehle"),
    "issue": ("Issue", "Issue"), "who": ("Issued to", "Kisko issue kiya?"), "olist": ("Order list", "Order list"),
    "open_order": ("Open the order", "Order dekho"), "check": ("Check the challan", "Challan check karo"), "no_order": ("No order open.", "Koi order khula nahi."),
    "sugg": ("What is low — the suggested order", "Kya kam hai — order ka sujhav"), "see_map": ("Open the list", "List kholo"),
    "says": ("says", "kehta hai"), "we": ("we issue", "hum dete hain"), "map_l": ("Add or change a name here.", "Naam yahan jodo ya badlo."),
    "find": ("Find an item — CA register, expense copy, A4…", "Item dhoondo — CA register, expense copy, A4…"),
}
WJS_S1371 = {
    "item": ("Item", "Item"), "stock": ("In stock", "Stock"), "issue": ("Issue", "Issue"), "order": ("Order", "Order"), "nil": ("stock nil", "stock nil"),
    "less": ("less", "kam"), "more": ("more", "zyada"), "same": ("same item as above", "upar wala hi item"), "addord": ("+ Order", "+ Order"),
    "all": ("All items", "Sab item"), "all_h": ("— pick who it is for, and their own names come first", "— pehle chuno kisko dena hai, phir unke naam upar aayenge"),
    "asks": ("What {p} asks for", "{p} kya maangta hai"), "asks_h": ("— their name on top, our item under it", "— unka naam upar, hamara item neeche"),
    "other": ("Other items", "Baaki item"), "low": ("low", "kam hai"), "nomatch": ("Nothing matches.", "Kuch nahi mila."),
    "inone": ("Nothing picked yet. Tap “Issue something” and press + on an item.", "Abhi kuch nahi chuna — item ke aage + dabao."),
    "isave": ("Save the issue", "Issue save karo"), "pick": ("Choose who it is issued to", "Pehle chuno: kisko"),
    "save": ("Save — {n} to {p}", "Save karo — {n}, {p}"), "saving": ("Saving…", "Save ho raha hai…"), "bad": ("Fix the number in red", "Laal number theek karo"),
    "onone": ("Nothing yet. Press + Order on an item.", "Abhi kuch nahi — + Order dabao."), "omake": ("Make the order", "Order banao"),
    "making": ("Making the order…", "Order ban raha hai…"), "i1": ("item", "item"), "in": ("items", "item"), "books": ("books", "book"), "book1": ("book", "book"),
    "again": ("Tap again to void", "Phir se dabao — void"),
}


def _s1371_parts():
    if PARTS_S1356 is None:
        raise ValueError("S1356's parts")
    src = S1214_STOCK_TPL or STOCK_TPL
    return {"count": _s1356_cut(src, "<div class=card><b>Count</b>", "{% macro s585row", with_b=False),
            "counts": _s1356_cut(src, "<div class=card><b>Counts this month</b>", "{{flow_bottom}}", with_b=False)}


try:
    PARTS_S1371 = _s1371_parts()
except (ValueError, NameError, AttributeError, TypeError) as _ex1371:
    PARTS_S1371 = None
    print("stationery S1371: the old page could not be cut (%s) -- the page before it is served" % _ex1371, file=sys.stderr)

S1371_CSS = """<style>
main{max-width:1240px}
#s1371{font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#1C1C1A}
#s1371 .top{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin:0 0 16px}
#s1371 .top h1{margin:0 14px 0 0;font-size:26px;font-weight:700}
#s1371 .top .tb{display:inline-flex;align-items:center;min-height:46px;padding:0 16px;border-radius:10px;border:1px solid #CFCFC8;background:#FFFFFF;color:#1C1C1A;font-size:15px;font-weight:500;text-decoration:none;cursor:pointer}
#s1371 .top .tb.pri{padding:0 22px;border-color:#0F5F5F;background:#0F5F5F;color:#FFFFFF;font-size:16px;font-weight:700}
#s1371 .wrap{display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start}
#s1371 .main{flex:999 1 620px;min-width:0;display:flex;flex-direction:column;gap:10px}
#s1371 .side{flex:1 1 320px;display:flex;flex-direction:column;gap:12px}
@media(min-width:1000px){ #s1371 .side{position:sticky;top:70px;max-width:380px}}
#s1371 details.fold{background:#FFFFFF;border:1px solid #E2E2DC;border-radius:12px;scroll-margin-top:70px}
#s1371 details.fold>summary{display:flex;flex-wrap:wrap;align-items:center;gap:4px 10px;min-height:52px;box-sizing:border-box;padding:8px 16px;font-size:14px;color:#5C5C57;cursor:pointer;list-style:none}
#s1371 details.fold>summary::-webkit-details-marker{display:none}
#s1371 details.fold>summary:before{content:'';width:8px;height:8px;margin-right:4px;border-right:2px solid #5C5C57;border-bottom:2px solid #5C5C57;transform:rotate(-45deg)}
#s1371 details.fold[open]>summary:before{transform:rotate(45deg)}
#s1371 details.fold>summary b{font-size:16px;font-weight:600;color:#1C1C1A}
#s1371 details.fold>.in{padding:0 14px 14px}
#s1371 details.fold>.in>p{margin:0;padding:0 8px;font-size:14px;color:#3A3A36}
#s1371 input.find{display:block;width:100%;max-width:none;box-sizing:border-box;min-height:44px;margin:2px 0 8px;padding:0 12px;border:1px solid #CFCFC8;border-radius:10px;font-size:16px}
#s1371 .gh{padding:10px 8px;margin-top:4px;border-radius:8px;background:#F4F4F1;font-size:14px;color:#4A4A46}#s1371 .gh.m{background:#E6F2F2}#s1371 .gh b{color:#1C1C1A}
#s1371 button,#s1371 input{font-family:inherit}
#s1371 table.t{table-layout:fixed;width:100%;min-width:540px;border-collapse:collapse;background:none;border-radius:0}
#s1371 table.t th{padding:8px;font-size:13px;font-weight:600;color:#5C5C57;background:none;border:0;border-bottom:1px solid #E2E2DC;text-align:left}
#s1371 table.t td{padding:8px;font-size:14px;border:0;border-bottom:1px solid #F0F0EA;vertical-align:middle}
#s1371 table.t .r{text-align:right}#s1371 table.t .c{text-align:center}#s1371 table.t th.i{color:#0F5F5F}#s1371 table.t th.o{color:#8A4B0B}
#s1371 .nm{font-weight:600}#s1371 .sub{font-size:13px;color:#5C5C57}#s1371 .low{font-size:12px;font-weight:600;color:#A14A06}#s1371 .no{font-size:13px;color:#6B6B66}
#s1371 .sp{display:inline-flex;align-items:center;gap:6px}
#s1371 .sp button{width:36px;height:36px;min-height:36px;padding:0;border-radius:8px;border:1px solid #CFCFC8;background:#FFFFFF;color:#1C1C1A;font-size:18px;font-weight:600;cursor:pointer}
#s1371 .sp input{width:50px;max-width:50px;min-height:36px;margin:0;padding:2px;text-align:center;font-size:15px;font-weight:700;border:1px solid transparent;border-radius:8px;background:none}
#s1371 .sp input:focus{border-color:#9DB8D4;background:#FFFFFF}#s1371 .sp input.bad{border-color:#B23A2C;background:#FDECEA}
#s1371 .sp.i .p{border-color:#0F5F5F;background:#E6F2F2;color:#0F5F5F}#s1371 .sp.i input{color:#0F5F5F}
#s1371 .sp.o .p{border-color:#C8792E;background:#FFF7ED;color:#8A4B0B}#s1371 .sp.o input{color:#8A4B0B}
#s1371 .ao{min-height:36px;padding:0 12px;border-radius:8px;border:1px solid #C8792E;background:#FFFFFF;color:#8A4B0B;font-size:13px;font-weight:600;cursor:pointer}
#s1371 .box{background:#FFFFFF;border:1px solid #E2E2DC;border-radius:14px;padding:14px;display:flex;flex-direction:column;gap:10px}
#s1371 .box.o{background:#FFF7ED;border-color:#F2D3AE}#s1371 .box h2{margin:0;font-size:16px;font-weight:700;color:#1C1C1A}#s1371 .box.o h2{color:#8A4B0B}
#s1371 .pl{display:flex;flex-wrap:wrap;gap:6px}#s1371 .pl label{position:relative;margin:0}
#s1371 .pl input{position:absolute;opacity:0;width:1px;height:1px;margin:0;padding:0}
#s1371 .pl span{display:inline-flex;align-items:center;min-height:40px;box-sizing:border-box;padding:0 13px;border-radius:999px;border:1px solid #CFCFC8;background:#FFFFFF;color:#1C1C1A;font-size:14px;font-weight:500;cursor:pointer}
#s1371 .pl input:checked+span{background:#0F5F5F;border-color:#0F5F5F;color:#FFFFFF}#s1371 .pl input:focus-visible+span{outline:2px solid #0F5F5F;outline-offset:2px}
#s1371 .ln{font-size:14px;color:#3A3A36;white-space:pre-line;overflow-wrap:anywhere}#s1371 .ln.ok{font-weight:600;color:#1E6B3A}
#s1371 .go{display:block;width:100%;min-height:46px;border:0;border-radius:12px;color:#FFFFFF;font-size:15px;font-weight:600;cursor:pointer;background:#0F5F5F}
#s1371 .go.o{background:#A85F1C}#s1371 .go:disabled{background:#5F6B6B;cursor:default}#s1371 .go.o:disabled{background:#6F655A}
#s1371 .vt{position:absolute;opacity:0;width:1px;height:1px;margin:0;padding:0}
#s1371 .seg{display:inline-flex;align-items:center;min-height:40px;margin:2px 4px 12px 0;padding:0 18px;border:1px solid #0F5F5F;border-radius:10px;background:#FFFFFF;color:#0F5F5F;font-size:14px;font-weight:600;cursor:pointer}
#s1371 #s1371vi:checked~label[for=s1371vi],#s1371 #s1371vt:checked~label[for=s1371vt]{background:#0F5F5F;color:#FFFFFF}
#s1371 .vt:focus-visible~label{outline-offset:2px}
#s1371 #s1371vi:checked~.vw.t,#s1371 #s1371vt:checked~.vw.i{display:none}
#s1371 .g{border:1px solid #E2E2DC;border-radius:10px;margin:0 0 10px}
#s1371 .g .h{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px;padding:10px 12px;background:#F4F4F1;border-radius:10px 10px 0 0;font-size:13px;color:#4A4A46}
#s1371 .g .h b{font-size:15px;color:#1C1C1A}#s1371 .g .h i{font-style:normal;font-size:15px;font-weight:600;color:#0F5F5F}
#s1371 .g .l{display:flex;align-items:center;gap:12px;padding:6px 12px;border-top:1px solid #F0F0EA;font-size:14px;min-height:36px}
#s1371 .g .l .w{flex:1 1 auto;min-width:0}#s1371 .g .l .w b{font-weight:600}#s1371 .g .l .w span{color:#5C5C57}
#s1371 .g .l .q{flex:none;min-width:64px;text-align:right;font-weight:600}#s1371 .g .l form{margin:0;flex:none}
#s1371 .g .l.x .w,#s1371 .g .l.x .q{text-decoration:line-through;color:#6B6B66}
#s1371 .tag{display:inline-block;padding:1px 8px;border-radius:10px;background:#FFF3E0;color:#8A4B0B;font-size:12px;text-decoration:none}
#s1371 .vb{min-height:34px;padding:0 10px;border-radius:8px;border:1px solid #B9483A;background:#FFFFFF;color:#9B2F22;font-size:13px;font-weight:600;cursor:pointer}#s1371 .vb.arm{background:#B23A2C;color:#FFFFFF}
#s1371 details.sm{margin:4px 0 0}#s1371 details.sm>summary{min-height:40px;display:flex;align-items:center;gap:6px;padding:0 8px;cursor:pointer;color:#0F5F5F;font-size:14px;font-weight:600}#s1371 details.sm>summary span{font-weight:400;color:#5C5C57}
#s1371 .or{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;padding:6px 8px;font-size:14px}
#s1371 a.ob{display:inline-flex;align-items:center;min-height:40px;padding:0 14px;border-radius:8px;border:1px solid #CFCFC8;background:#FFFFFF;color:#0F5F5F;font-size:14px;font-weight:600;text-decoration:none}#s1371 a.ob.f{border-color:#A85F1C;background:#A85F1C;color:#FFFFFF}
@media(max-width:640px){
#s1371 .side{display:contents}#s1371 .main,#s1371 .box{flex:1 1 100%;box-sizing:border-box}#s1371 .side .box:first-child{order:-1}#s1371 .side .box.o{order:1}
#s1371 table.t,#s1371 table.t tbody{display:block;min-width:0}#s1371 table.t tr{display:grid;grid-template-columns:1fr auto;gap:2px 10px;align-items:center;padding:8px 4px;border-bottom:1px solid #F0F0EA}
#s1371 table.t tr:first-child{display:none}#s1371 table.t td{display:block;padding:2px;border:0}#s1371 table.t td.c{text-align:left}#s1371 table.t td.c:last-child:not(:nth-child(3)){text-align:right}
#s1371 #s1371is:not(:disabled){position:fixed;left:10px;right:76px;bottom:12px;width:auto;z-index:65;box-shadow:0 4px 14px rgba(0,0,0,.35)}}
</style>"""

S1371_PAGE_TPL = S1371_CSS + """{% macro groups(gs, kind, can) %}{% for g in gs %}<div class=g><div class=h><b>{{g.a}}</b><i>{{g.b}}</i><span>{{g.c}}</span></div>
{% for x in g.lines %}<div class="l{{' x' if x.voided}}"><span class=w><b>{{x.l1}}</b>{% if x.l2 %} <span>{{x.l2}}</span>{% endif %}{% if x.over %} <span class=tag>{{w.over}}</span>{% endif %}{% if x.pre and not x.voided and not x.hist %} <span class=tag>{{w.pre}}</span>{% endif %}</span><span class=q>{{q(x.qty)}} {{x.unit}}</span>
{% if can and not x.voided %}<form method=post action="{{url_for('s585_void')}}"><input type=hidden name=id value="{{x.id}}"><button class=vb>{{w.void}}</button></form>{% endif %}</div>{% endfor %}</div>{% else %}<p style="margin:0 0 8px;padding:0 8px">{{w.none}}</p>{% endfor %}{% endmacro %}
<div id=s1371>
<div class=top><h1>{{w.title}}</h1><button type=button class="tb pri" data-go=reg>{{w.b_issue}}</button>{% if order_ok %}<button type=button class=tb data-go="reg num">{{w.b_order}}</button>{% endif %}
{% if u.sets %}<a class=tb href="{{u.sets}}">{{w.b_sets}}</a>{% endif %}{% if own %}<button type=button class=tb data-go=rec>{{w.b_recv}}</button>{% endif %}</div>
<form method=post action="{{url_for('s1371_save')}}" id=s1371fi autocomplete=off></form>{% if order_ok %}<form method=post action="{{url_for('s1357_make')}}" id=s1371fo autocomplete=off></form>{% endif %}
<div class=wrap><div class=main>
<details class=fold id=s1371reg{{' open' if open == 'reg'}}><summary><b>{{w.reg}}</b><span>{{w.reg_s if order_ok else w.issue}} · {{n_reg}} items{% if nil_reg %} · {{nil_reg}} nil{% endif %}</span></summary><div class=in>
<input type=search class=find id=s1371q placeholder="{{w.find}}" aria-label="{{w.find}}"><div id=s1371regb></div></div></details>
<details class=fold id=s1371num><summary><b>{{w.num}}</b><span>{{w.num_s}} · {{n_num}} items{% if low_num %} · {{low_num}} {{wjs.low}}{% endif %}</span></summary><div class=in><div id=s1371numb></div></div></details>
<details class=fold id=s1371iss><summary><b>{{w.iss}}</b><span>{{iss.by_issue|length}} issue{{'' if iss.by_issue|length == 1 else 's'}} · {{iss.now|length}} item{{'' if iss.now|length == 1 else 's'}}{% if iss.void %} · {{iss.void|length}} voided{% endif %}</span></summary><div class=in id=s585issues>
<input type=radio class=vt name=s1371v id=s1371vi checked><input type=radio class=vt name=s1371v id=s1371vt><label class=seg for=s1371vi>{{w.by_issue}}</label><label class=seg for=s1371vt>{{w.by_item}}</label>
<div class="vw i">{{groups(iss.by_issue, 'issue', own)}}</div><div class="vw t">{{groups(iss.by_item, 'item', own)}}</div>
{% if iss.void %}<details class=sm id=s1371void><summary>{{w.voided}} ({{iss.void|length}}) <span>— {{w.voided_s}}</span></summary><div class=g>{% for x in iss.void %}<div class="l x"><span class=w><b>{{dmy(x.day)[:5]}} · {{x.place}} · {{x.word or x.item}}</b>{% if x.word %} <span>{{x.item}}</span>{% endif %}</span><span class=q>{{q(x.qty)}} {{x.unit}}</span><span class=no>{{x.vby}} {{dmy(x.vat)[:5]}}</span></div>{% endfor %}</div></details>{% endif %}
{% if iss.old %}<details class=sm id=s585older><summary>{{w.earlier}} ({{iss.old_issue|length}})</summary><div>{{groups(iss.old_issue, 'issue', own)}}</div></details>
<details class=sm><summary>{{w.earlier}} · {{w.by_item}}</summary><div>{{groups(iss.old_item, 'item', own)}}</div></details>{% endif %}
{% if iss.sheet %}<details class=sm id=s585hist><summary>{{w.sheet}} ({{iss.sheet|length}}) <span>— {{w.sheet_s}}</span></summary><div>{{groups(iss.sheet_g, 'issue', own)}}</div></details>{% endif %}
</div></details>
{% if order_ok %}<details class=fold id=s1371ord><summary><b>{{w.ord}}</b><span>{{ord_s}}</span></summary><div class=in>
{% for o in orders %}<div class=or><span><b>{{o.t}}</b> · {{vendor}} · {{o.n}} · {{o.s}}</span><a class=ob href="{{o.url}}">{{w.open_order}}</a></div>{% else %}<p>{{w.no_order}}</p>{% endfor %}
{% for p in waiting %}<div class=or><span><b>{{p.stamp}}</b>{% if p.no %} · challan {{p.no}}{% endif %}{% if p.day %} · {{p.day}}{% endif %}</span><a class="ob f" href="{{p.url}}">{{w.check}} ›</a></div>{% endfor %}
{% if u.order %}<p style="margin-top:8px"><a href="{{u.order}}">{{w.sugg}} ({{low_n}}) ›</a></p>{% endif %}</div></details>{% endif %}
<details class=fold id=s1371map><summary><b>{{w.map}}</b><span>{{w.map_s}} · {{uses|length}}</span></summary><div class=in><div class=or><span>{% if uses %}{{uses[0].place_w}} {{w.says}} <b>{{uses[0].word}}</b>, {{w.we}} <b>{{uses[0].item}}</b>. {% endif %}{{w.map_l}}</span><a class=ob href="{{url_for('s1371_uses')}}">{{w.see_map}} ›</a></div></div></details>
<details class=fold id=s1371cnt><summary><b>{{w.cnt}}</b><span>{% if last_count %}{{w.cnt_s}} {{last_count}}{% endif %}</span></summary><div class=in>{{p_count}}</div></details>
{% if own %}<details class=fold id=s1371vs><summary><b>{{w.vs}}</b><span>{{b.acct_s|replace('Nothing unpaid unpaid', 'nothing unpaid')}}{% if b.st_v != 'Nothing waiting' %} · {{b.st_k}}: {{b.st_v|lower}}{% endif %}</span></summary><div class=in>{{flow_top}}{{flow_bottom}}</div></details>
<details class=fold id=s1371rec><summary><b>{{w.rec}}</b><span>{{m.recvs|length}} received · {{m.prints|length}} print{{'' if m.prints|length == 1 else 's'}}</span></summary><div class=in>{{p_recv}}</div></details>
<details class=fold id=s1371set><summary><b>{{w.set}}</b><span>{{w.set_s}}</span></summary><div class=in>{{p_set}}<p style="margin-top:10px">Opening stock, adding an item of each kind, the Lab shelf: <a href="{{u.old}}">the old full page ›</a></p></div></details>{% endif %}
</div>
<div class=side><div class=box><h2>{{w.issue}}</h2><span style="font-size:13px;font-weight:600;color:#3A3A36">{{w.who}}</span>
<div class=pl role=radiogroup aria-label="{{w.who}}">{% for k, v in places %}<label><input type=radio name=place value="{{k}}" form=s1371fi><span>{{v}}</span></label>{% endfor %}</div>
<span class="ln{{' ok' if saved}}" id=s1371il aria-live=polite>{{saved or wjs.inone}}</span><button class=go id=s1371is form=s1371fi disabled>{{wjs.isave}}</button></div>
{% if order_ok %}<div class="box o"><h2>{{w.olist}} — {{vendor}}</h2><span class=ln id=s1371ol>{{wjs.onone}}</span><button class="go o" id=s1371os form=s1371fo disabled>{{wjs.omake}}</button></div>{% endif %}</div>
</div></div>
<script>(function(){var R=document.getElementById('s1371');if(!R)return;var D={{data|tojson}},W={{wjs|tojson}};
var el=function(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined&&x!==null)e.textContent=x;return e;},$=function(i){return document.getElementById(i);};
var S={place:'',iss:{},ord:{},bad:{},q:'',saved:!!D.saved},IT={},US={},IN={},OC={},FI=$('s1371fi'),FO=$('s1371fo');
D.reg.concat(D.num).forEach(function(r){IT[r.id]=r;});D.uses.forEach(function(x){US['u'+x.id]=x;});
function itemOf(k){return k.charAt(0)==='u'?US[k].item_id:Number(k.slice(1));}
function parse(s){s=String(s||'').replace(/,/g,'').trim();if(!s)return 0;var v=Number(s);return (isFinite(v)&&v>=0)?v:NaN;}
function sumItem(id){return Object.keys(S.iss).reduce(function(t,k){return t+(itemOf(k)===id?S.iss[k]:0);},0);}
function put(m,k,v){if(v>0)m[k]=v;else delete m[k];S.saved=false;}
function pw(){var p=D.places.filter(function(x){return x[0]===S.place;})[0];return p?p[1]:'';}
function cnt(n){return n+' '+(n===1?W.i1:W['in']);}
function fill(t,o){return t.replace('{n}',o.n||'').replace('{p}',o.p||'');}
function say(k){return k.charAt(0)==='u'?US[k].word+' ('+IT[US[k].item_id].name+')':IT[itemOf(k)].name;}
function stepper(kind,key,id){var s=el('span','sp '+kind),m=el('button','m','\\u2212'),i=el('input'),p=el('button','p','+'),M=kind==='i'?S.iss:S.ord,st=kind==='o'?(IT[id].step||1):1,nm=(kind==='i'?say(key):IT[id].name)+': '+(kind==='i'?W.issue:W.order);
m.type=p.type='button';m.setAttribute('aria-label',nm+' '+W.less);p.setAttribute('aria-label',nm+' '+W.more);i.setAttribute('aria-label',nm);i.inputMode='decimal';i.value=String(M[key]||0);
m.addEventListener('click',function(){delete S.bad[kind+key];put(M,key,(M[key]||0)-st);if(kind==='o'&&!M[key]){ordCell(id);}i.value=String(M[key]||0);i.classList.remove('bad');upd();});
p.addEventListener('click',function(){delete S.bad[kind+key];if(kind==='o'||sumItem(id)+1<=IT[id].stock+1e-9)put(M,key,(M[key]||0)+st);i.value=String(M[key]||0);i.classList.remove('bad');upd();});
i.addEventListener('focus',function(){i.select();});
i.addEventListener('input',function(){var v=parse(i.value);if(isNaN(v)){S.bad[kind+key]=1;delete M[key];}else{delete S.bad[kind+key];put(M,key,v);}i.classList.toggle('bad',isNaN(v));upd();});
s.appendChild(m);s.appendChild(i);s.appendChild(p);return s;}
function ordCell(id){var c=OC[id];if(!c)return;c.textContent='';if(S.ord[id]){c.appendChild(stepper('o',id,id));return;}
var b=el('button','ao',W.addord);b.type='button';b.setAttribute('aria-label',IT[id].name+': '+W.order);b.addEventListener('click',function(){put(S.ord,id,IT[id].step||1);ordCell(id);upd();});c.appendChild(b);}
function row(r,key,name,sub,issue,seen){var tr=el('tr'),a=el('td'),b=el('td','r'),c,d;tr.setAttribute('data-key',key);tr.setAttribute('data-item',r.id);a.appendChild(el('div','nm',name));if(sub)a.appendChild(el('div','sub',sub));b.appendChild(el('div','',r.stock_text));if(r.low&&!r.nil)b.appendChild(el('div','low',W.low));tr.appendChild(a);tr.appendChild(b);
if(issue){c=el('td','c');if(r.nil)c.appendChild(el('span','no',W.nil));else c.appendChild(stepper('i',key,r.id));tr.appendChild(c);}
if(D.order){d=el('td','c');if(seen)d.appendChild(el('span','no',W.same));else{OC[r.id]=d;ordCell(r.id);}tr.appendChild(d);}return tr;}
function table(rows,issue){var b=el('div'),t=el('table','t'),h=el('tr');b.style.overflowX='auto';[['',W.item,issue?44:58],['r',W.stock,issue?14:18],['c i',W.issue,issue?21:0],['c o',W.order,D.order?(issue?21:24):0]].forEach(function(x){if(!x[2])return;var c=el('th',x[0],x[1]);c.style.width=x[2]+'%';h.appendChild(c);});t.appendChild(h);rows.forEach(function(x){t.appendChild(x);});b.appendChild(t);return b;}
function head(t,h,m){var g=el('div','gh'+(m?' m':''));g.appendChild(el('b','',t));g.appendChild(document.createTextNode(' '+h));return g;}
function hit(){var s=Array.prototype.join.call(arguments,' ').toLowerCase();return !S.q||s.indexOf(S.q)>=0;}
function drawReg(){var B=$('s1371regb'),mine=[],rest=[],seen={},any=false;B.textContent='';D.reg.forEach(function(r){delete OC[r.id];});
if(S.place)D.uses.forEach(function(x){if(x.place!==S.place||!IT[x.item_id])return;var r=IT[x.item_id],dup=seen[r.id];seen[r.id]=seen[r.id]||0;if(hit(x.word,r.name)){mine.push(row(r,'u'+x.id,x.word,r.name,true,dup));seen[r.id]=1;}});
D.reg.forEach(function(r){if(S.place&&r.id in seen)return;var us=D.uses.filter(function(x){return x.item_id===r.id;}).map(function(x){return x.place_w+': '+x.word;}).join(' \\u00b7 ');if(hit(r.name,us))rest.push(row(r,'i'+r.id,r.name,S.place?'':us,true,false));});
if(mine.length){B.appendChild(head(fill(W.asks,{p:pw()}),W.asks_h,true));B.appendChild(table(mine,true));any=true;}
if(rest.length){B.appendChild(S.place?head(W.other,'',false):head(W.all,W.all_h,false));B.appendChild(table(rest,true));any=true;}
if(!any)B.appendChild(el('p','no',W.nomatch));}
function drawNum(){var B=$('s1371numb');B.textContent='';B.appendChild(table(D.num.map(function(r){return row(r,'n'+r.id,r.name,r.sub,false,false);}),false));}
function setPlace(p){var o={};Object.keys(S.iss).forEach(function(k){var id=itemOf(k),us=D.uses.filter(function(x){return x.place===p&&x.item_id===id;}),w=k.charAt(0)==='u'?US[k].word:'',u=us.filter(function(x){return x.word===w;})[0]||us[0],nk=u?'u'+u.id:'i'+id;o[nk]=(o[nk]||0)+S.iss[k];});S.place=p;S.iss=o;S.bad={};S.saved=false;drawReg();upd();}
function upd(){var ik=Object.keys(S.iss),ok=Object.keys(S.ord),bad=Object.keys(S.bad).length>0,L=$('s1371il'),B=$('s1371is'),s1=FI.getAttribute('data-sent');
if(!S.saved){L.className='ln';L.textContent=bad?W.bad:(ik.length?ik.map(function(k){return say(k)+' \\u2014 '+S.iss[k]+' '+(IT[itemOf(k)].unit||'');}).join('\\n'):W.inone);}
B.disabled=bad||!ik.length||!S.place||!!s1;B.textContent=s1?W.saving:(!ik.length?W.isave:(!S.place?W.pick:fill(W.save,{n:cnt(ik.length),p:pw()})));
if(FO){var s2=FO.getAttribute('data-sent'),O=$('s1371os');$('s1371ol').textContent=ok.length?ok.map(function(k){return IT[k].name+' \\u2014 '+S.ord[k]+(IT[k].book?' '+(S.ord[k]===1?W.book1:W.books):'');}).join('\\n'):W.onone;O.disabled=bad||!ok.length||!!s2;O.textContent=s2?W.making:(ok.length?W.omake+' \\u2014 '+cnt(ok.length)+' \\u203a':W.omake);}}
[[FI,'s1371is',function(){return S.iss;},function(k){return k;}],[FO,'s1371os',function(){return S.ord;},function(k){return 'o'+k;}]].forEach(function(a){var f=a[0];if(!f)return;f.addEventListener('submit',function(e){if($(a[1]).disabled||f.getAttribute('data-sent')){e.preventDefault();return;}
f.textContent='';var m=a[2]();Object.keys(m).forEach(function(k){var i=el('input');i.type='hidden';i.name=a[3](k);i.value=String(m[k]);f.appendChild(i);});f.setAttribute('data-sent','1');upd();});});
window.addEventListener('pageshow',function(e){if(e.persisted){S.iss={};S.ord={};}[FI,FO].forEach(function(f){if(f)f.removeAttribute('data-sent');});if(e.persisted){drawReg();drawNum();}upd();});
Array.prototype.forEach.call(R.querySelectorAll('input[name=place]'),function(i){i.addEventListener('change',function(){if(i.checked)setPlace(i.value);});});
$('s1371q').addEventListener('input',function(){S.q=String(this.value||'').trim().toLowerCase();drawReg();upd();});
var AL={s1214num:'s1371rec',s1214cnt:'s1371num',s1214reg:'s1371reg',s1214shelf:'s1371set',s1356month:'s1371iss',s1356acct:'s1371vs',s1356recv:'s1371rec',s1356set:'s1371set'};
function openTo(id){var e=$(AL[id]||id);if(!e||!R.contains(e))return;var d=e;while(d&&d!==R){if(d.tagName==='DETAILS')d.open=true;d=d.parentElement;}setTimeout(function(){if(e.scrollIntoView)e.scrollIntoView({block:'start'});},0);}
Array.prototype.forEach.call(R.querySelectorAll('[data-go]'),function(b){b.addEventListener('click',function(){var w=b.getAttribute('data-go').split(' ');Array.prototype.forEach.call(R.querySelectorAll('details.fold'),function(d){d.open=w.indexOf(d.id.slice(5))>=0;});var f=$('s1371'+w[0]);if(f&&f.scrollIntoView)f.scrollIntoView({block:'nearest'});});});
R.addEventListener('click',function(e){var b=e.target.closest?e.target.closest('.vb'):null;Array.prototype.forEach.call(R.querySelectorAll('.vb.arm'),function(x){if(x!==b){x.classList.remove('arm');x.textContent=x.getAttribute('data-t');}});if(!b)return;
if(!b.classList.contains('arm')){e.preventDefault();b.setAttribute('data-t',b.textContent);b.classList.add('arm');b.textContent=W.again;}else if(b.getAttribute('data-x')){e.preventDefault();}else{b.setAttribute('data-x','1');}});
var VK='s1371view';try{if(sessionStorage.getItem(VK)==='t')$('s1371vt').checked=true;}catch(e){}
['s1371vi','s1371vt'].forEach(function(i){$(i).addEventListener('change',function(){try{sessionStorage.setItem(VK,i.slice(-1));}catch(e){}});});
var P=new URLSearchParams(location.search),pre=Number(P.get('item')||0);if(pre&&IT[pre]&&!IT[pre].nil&&D.reg.indexOf(IT[pre])>=0)S.iss['i'+pre]=1;
drawReg();drawNum();upd();if(location.hash.length>1){try{openTo(decodeURIComponent(location.hash.slice(1)));}catch(e){}}
if(P.get('saved')&&history.replaceState)history.replaceState(null,'',location.pathname+location.hash);})();</script>"""


def _s1371_words(d):
    i = 0                                                            # S1649 (F-2453): English for every login
    return {k: v[i] for k, v in d.items()}


def _s1371_places():
    return [(k, PLACE_WORD[k]) for k in PLACE_ORDER_S1371 if k in PLACE_WORD] + [(k, v) for k, v in PLACES if k not in PLACE_ORDER_S1371]


def _s1371_saved(db, v):
    """The line under 'Issue' after a Save: 'Saved ✓ CA register 2, Expense copy 1 → Lab' -- read back from the saved lines."""
    mm = re.fullmatch(r"(\d{1,9})-(\d{1,9})", v or "")
    if not mm or int(mm.group(2)) - int(mm.group(1)) > 200:
        return ""
    byid = {i["id"]: i for i in item_rows(db)}
    ls = _s1214_rows(db, "SELECT * FROM stationery_move WHERE id BETWEEN ? AND ? AND voided_at='' ORDER BY id", (int(mm.group(1)), int(mm.group(2))))
    if not ls or len({x["place"] for x in ls}) != 1:
        return ""
    return "%s ✓ %s → %s" % (_W("Saved", "Save ho gaya"), ", ".join("%s %s" % (x["use_word"] or (byid.get(x["item_id"]) or {}).get("name", "?"), _plain(x["qty"]))
                                                                     for x in ls), PLACE_WORD.get(ls[0]["place"], ls[0]["place"]))


def s1371_page(db, open_="", flow=None):
    own = _role() == "owner"
    oo = s1357_order_ok(db)
    if oo:
        s1357_settle(db)
    w, wjs = _s1371_words(WORDS_S1371), _s1371_words(WJS_S1371)
    m = s1214_model(db)
    reg, prn = s1357_issue_rows(db, True)
    meta = s1214_meta(db)
    lows = {r["id"] for r in m["num"] + m["cnt"] + m["reg"] if r.get("is_low")}
    cnt = {r["id"]: r for r in m["cnt"]}
    byid = {i["id"]: i for i in item_rows(db, active_only=True)}
    for r in reg:
        r["stock"] = r["stock"] or 0
        r["low"] = r["id"] in lows
        r.pop("often", None)
    for r in prn:
        kind, _p, src, _s = _s1214_kind(meta, r["id"])
        r.update(low=r["id"] in lows, nil=False, book=kind == "numbered", step=ENV_PRINT_S1364 if src in ENV_SRC_S1214 else 1, unit="")
        if r["id"] in cnt:
            c = cnt[r["id"]]
            r["sub"] = " · ".join(x for x in (_W("%s a month", "%s mahine mein") % _s1214_n(c["used"]) if c.get("used") else "",
                                              _W("printed %d at a time", "ek baar mein %d chhapte hain") % ENV_PRINT_S1364 if src in ENV_SRC_S1214 else "") if x) or r["sub"]
    uses = [{"id": x["id"], "place": x["place"], "place_w": PLACE_WORD[x["place"]], "word": x["word"], "item_id": x["item_id"], "item": byid[x["item_id"]]["name"]}
            for x in s1371_uses(db)]
    orders, waiting = [], []
    if oo:
        paper = received_rows(db)
        extra = _s1214_rows(db, "SELECT * FROM stk_recv WHERE voided_at=''")
        prints = _s1214_rows(db, "SELECT * FROM stk_print WHERE voided_at=''")
        for o in _s1214_rows(db, "SELECT * FROM stk_order WHERE closed_at='' ORDER BY id DESC"):
            ls = _s1357_order_state(db, o, paper, extra, prints)
            came = any(l["came"] for l in ls)
            s = _W("part came, the rest still to come", "thoda aaya, baaki hai") if came else \
                (_W("sent, waiting", "bhej diya, intezaar") if (o["how"] or "made") in DONE_HOW_S1357 else _W("made, not sent yet", "bana hai, bheja nahi"))
            orders.append({"id": o["id"], "t": "Order %s" % _dmy(o["day"])[:5], "n": "%d item%s" % (len(ls), "" if len(ls) == 1 else "s"), "s": s,
                           "url": url_for("s1357_order_view", oid=o["id"])})
        if may_sort(db):
            for p in _s1357_waiting(db):
                arg = {"order": orders[0]["id"]} if orders else {}
                waiting.append({"stamp": p["stamp"], "no": p["b"]["bill_no"] or "", "day": _dmy((p["b"]["bill_date"] or p["b"]["created_at"] or "")[:10]),
                                "url": url_for("s1357_check", bid=p["b"]["id"], **arg)})
    ord_s = _W("%d open" % len(orders), "%d khula" % len(orders)) + ((" · " + _W("%d challan%s to check" % (len(waiting), "" if len(waiting) == 1 else "s"),
                                                                                 "%d challan check karna hai" % len(waiting))) if waiting else "") + \
        ((" · " + _W("%d low" % m["low_n"], "%d kam hai" % m["low_n"])) if m["low_n"] else "")
    vf = AR.app.view_functions
    q = lambda x: _plain(x) if x is not None else "—"                # noqa: E731
    u = {"sets": url_for("stationery_sets") if "stationery_sets" in vf else "", "order": (m.get("order_url") or "") if oo else "", "old": url_for("s568_stock", view="old")}
    ctx = dict(w=w, wjs=wjs, own=own, order_ok=oo, u=u, open=open_, iss=s1371_issued(db), orders=orders, waiting=waiting, ord_s=ord_s, low_n=m["low_n"], uses=uses,
               n_reg=len(reg), nil_reg=len([r for r in reg if r["nil"]]), n_num=len(prn), low_num=len([r for r in prn if r["low"]]), vendor=S1235_VENDOR,
               places=_s1371_places(), saved=_s1371_saved(db, request.args.get("saved")), last_count=m["last_count"], q=q, dmy=_dmy, m=m,
               data={"reg": reg, "num": prn, "uses": uses, "places": _s1371_places(), "order": bool(oo), "saved": bool(request.args.get("saved"))})
    if own:
        ym = _ym()
        inv = inventory(db, ym)
        fx = flow_ctx(db, ym)
        p = PARTS_S1356
        n = lambda x: _s1214_n(x) if x is not None else "—"          # noqa: E731
        ctx.update(b=_s1356_boxes(fx), flow_top=flow_top(db, ym, fx), flow_bottom=flow_bottom(db, ym, fx),
                   p_count=Markup(render_template_string(PARTS_S1371["count"] + PARTS_S1371["counts"], inv=inv, q=q, dmy=_dmy, href=_href)),
                   p_recv=Markup(render_template_string(p["style"] + "<div id=s1214>" + p["recv"] + "<section><h2 style=\"font-size:17px\">A new print of a numbered item</h2>"
                                                        + p["print"] + "</section></div>" + p["print_js"], m=m, n=n, wheres=WHERES_S1214)),
                   p_set=Markup(render_template_string(p["items"], inv=inv, units=UNITS, plain=_plain, kindsel=_s1214_kindsel(meta))))
    else:
        ctx["p_count"] = Markup(render_template_string(GINTI_TPL, items=list(byid.values())))
    return AR.page(S1371_PAGE_TPL, flow=flow or AR._flow("Stationery", url_for("s551_desk") if "s551_desk" in vf else url_for("bills_list")), **ctx)


def stock_page():                                                     # (S1371: re-bound -- the one page behind its switch)
    _s1371_reg()
    db = AR.get_db()
    if PARTS_S1371 is None or request.args.get("view") == "old" or not s1371_on(db):
        return _s1371_stock_page_old()
    try:
        return s1371_page(db, (request.args.get("open") or "")[:8])
    except Exception as ex:                                          # noqa: BLE001
        print("stationery S1371: the one page failed (%r) -- the page before it is served" % ex, file=sys.stderr)
        return _s1371_stock_page_old()


def many_page(db, ok, flow):                                          # (S1371: re-bound -- 'Stationery issue' is the one page, its list open)
    if not ok or PARTS_S1371 is None or not s1371_on(db):
        return _s1371_many_page_old(db, ok, flow)
    try:
        return s1371_page(db, "reg", dict(flow, name="Stationery") if isinstance(flow, dict) else None)
    except Exception as ex:                                          # noqa: BLE001
        print("stationery S1371: the issue screen failed (%r) -- the screen before it is served" % ex, file=sys.stderr)
        return _s1371_many_page_old(db, ok, flow)


def s1371_save_post():
    """The one Save: u<use id> / i<item id> = quantity, one place, one transaction. The same Save again within 20 seconds (a double
    tap, a resend) is answered with the first one's lines, never issued twice."""
    db = AR.get_db()
    if not may_issue(db):
        return OFF_LINE, 403
    home = "s568_stock" if _role() == "owner" else "s568_issue"
    back = lambda **a: redirect(url_for(home, **(dict(a, open="reg") if home == "s568_stock" else a)))  # noqa: E731
    place = (request.form.get("place") or "").strip()
    uses = {x["id"]: x for x in s1371_uses(db)}
    act = {i["id"] for i in item_rows(db, active_only=True)}
    got, bad = [], ""
    for k, v in request.form.items():
        mm = re.fullmatch(r"([iu])(\d{1,9})", k)
        if not mm or not str(v).strip():
            continue
        n = _num(v)
        x = uses.get(int(mm.group(2))) if mm.group(1) == "u" else None
        iid = x["item_id"] if x else (int(mm.group(2)) if mm.group(1) == "i" else 0)
        if n is None or n < 0 or iid not in act or (x and x["place"] != place):
            bad = bad or str(v)[:20]
        elif n > 0:
            got.append((iid, float(n), x["word"] if x else None))
    if bad or place not in PLACE_WORD or not got:
        flash(_W("Nothing was saved — " + ("“%s” could not be taken; pick again." % bad if bad else "choose who it is for and at least one item."),
                 "Kuch save nahi hua — " + ("“%s” theek nahi; phir se chuno." % bad if bad else "kisko aur kya, dono chuno.")))
        return back()
    single = _s1371_single(list(uses.values()))
    want = sorted((i, q, w if w is not None else single.get((place, i), "")) for i, q, w in got)
    last = _s1214_rows(db, "SELECT * FROM stationery_move WHERE place=? AND COALESCE(by_whom,'')=? AND ts>? AND voided_at='' ORDER BY id", (place, _who(), time.time() - 20))
    if last and sorted((x["item_id"], float(x["qty"]), x["use_word"]) for x in last[-len(want):]) == want:
        return back(saved="%d-%d" % (last[-len(want)]["id"], last[-1]["id"]))
    try:
        ids = []
        for iid, n, word in got:
            issue(db, iid, n, place, use=word)
            ids.append(db.execute("SELECT MAX(id) FROM stationery_move").fetchone()[0])
        db.commit()
    except (ValueError, sqlite3.Error) as e:
        db.rollback()
        flash("%s %s" % (str(e) if isinstance(e, ValueError) else _W("The database refused.", "Database ne mana kiya."), _W("Nothing was saved.", "Kuch save nahi hua.")))
        return back()
    return back(saved="%d-%d" % (ids[0], ids[-1]))


# ---------------------------------------------------------------- Who uses what
WORDS_U_S1371 = {
    "title": ("Who uses what", "Kaun kya maangta hai"), "item": ("Our item", "Hamara item"), "calls": ("What each place calls it", "Har jagah ka naam"),
    "sup": ("Supplier writes", "Supplier likhta hai"),
    "lead": ("The same item has a different name at each place. These names show on the issue screen, and the search finds them.",
             "Ek hi item ka har jagah alag naam hai. Yahi naam issue screen par dikhte hain, aur dhoondne par milte hain."),
    "same": ("the same name everywhere", "sab jagah yahi naam"), "add": ("+ Add a name", "+ Naam jodo"), "save": ("Save", "Save karo"),
    "ph": ("what they call it", "wo kya kehte hain"), "place": ("Place", "Jagah"), "rm": ("Remove", "Hatao"), "back": ("Stationery", "Stationery"),
}
S1371_USES_TPL = """<style>
main{max-width:1240px}
#s1371u{font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#1C1C1A}
#s1371u h1{margin:4px 0;font-size:26px}#s1371u .lead{margin:0 0 14px;font-size:14px;color:#4A4A46}
#s1371u .b{background:#FFFFFF;border:1px solid #E2E2DC;border-radius:14px;overflow-x:auto}
#s1371u table{width:100%;min-width:760px;border-radius:0;background:none}#s1371u th,#s1371u td{border:0;border-bottom:1px solid #F0F0EA;padding:10px 14px;font-size:14px;background:none;color:#1C1C1A;vertical-align:middle}
#s1371u .c{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
#s1371u .chip{display:inline-flex;align-items:center;gap:6px;min-height:40px;margin:0;padding:0 4px 0 12px;border-radius:999px;background:#E6F2F2;color:#3A3A36}#s1371u .chip b{color:#0A4545}
#s1371u .chip button{width:32px;height:32px;padding:0;border-radius:999px;background:transparent;color:#3A3A36;font-size:16px;font-weight:600}
#s1371u summary{display:inline-flex;align-items:center;min-height:38px;padding:0 14px;border-radius:8px;border:1px dashed #0F5F5F;color:#0F5F5F;font-weight:600;cursor:pointer;list-style:none}#s1371u summary::-webkit-details-marker{display:none}
#s1371u form.n{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0 0}#s1371u form.n select,#s1371u form.n input{width:auto;min-height:40px;margin:0}#s1371u form.n button{min-height:40px;border-radius:8px;background:#0F5F5F;font-weight:600}
</style><div id=s1371u><a href="{{back}}" style="font-size:14px">← {{w.back}}</a><h1>{{w.title}}</h1><p class=lead>{{w.lead}}</p>
<div class=b><table><tr><th style="width:25%">{{w.item}}</th><th>{{w.calls}}</th><th style="width:19%">{{w.sup}}</th></tr>
{% for r in rows %}<tr id="u{{r.id}}"><td style="font-weight:600">{{r.name}}</td><td><div class=c>
{% for c in r.chips %}<form class=chip method=post action="{{url_for('s1371_use_remove')}}"><input type=hidden name=id value="{{c.id}}"><span>{{c.place}}:</span><b>{{c.word}}</b><button aria-label="{{w.rm}}: {{c.place}} {{c.word}}" title="{{w.rm}}">×</button></form>{% endfor %}
{% if not r.chips %}<span style="color:#5C5C57">{{w.same}}</span>{% endif %}
<details><summary>{{w.add}}</summary><form class=n method=post action="{{url_for('s1371_use_add')}}"><input type=hidden name=item value="{{r.id}}"><select name=place aria-label="{{w.place}}">{% for k, v in places %}<option value="{{k}}">{{v}}</option>{% endfor %}</select><input name=word required maxlength=60 placeholder="{{w.ph}}" aria-label="{{w.ph}}"><button>{{w.save}}</button></form></details>
</div></td><td style="color:#5C5C57">{{r.sup or '—'}}</td></tr>{% endfor %}</table></div></div>"""


def s1371_uses_page():
    db = AR.get_db()
    if not may_issue(db):
        abort(403)
    uses, meta, sup = s1371_uses(db), s1214_meta(db), {}
    for r in _s1214_rows(db, "SELECT item_id, name, COUNT(*) AS n, MAX(ts) AS t FROM stationery_line WHERE voided_at='' AND item_id IS NOT NULL AND name<>'' "
                             "GROUP BY item_id, name ORDER BY n DESC, t DESC"):
        sup.setdefault(r["item_id"], []).append(r["name"])
    rows = []
    for i in item_rows(db, active_only=True):
        if _s1214_kind(meta, i["id"])[0] != "regular":
            continue
        rows.append({"id": i["id"], "name": i["name"], "chips": [{"id": x["id"], "place": PLACE_WORD[x["place"]], "word": x["word"]} for x in uses if x["item_id"] == i["id"]],
                     "sup": ", ".join([s for s in sup.get(i["id"], []) if norm(s) != norm(i["name"])][:2])})
    rows.sort(key=lambda r: (not r["chips"], r["name"].lower()))
    back = url_for("s568_stock") if _role() == "owner" else url_for("s568_issue")
    return AR.page(S1371_USES_TPL, rows=rows, places=_s1371_places(), w=_s1371_words(WORDS_U_S1371), back=back, flow=AR._flow("Stationery", back))


def s1371_use_add_post():
    db = AR.get_db()
    if not may_issue(db):
        abort(403)
    f = request.form
    place, word = (f.get("place") or "").strip(), re.sub(r"\s+", " ", f.get("word") or "").strip()[:60]
    iid = int(f.get("item")) if re.fullmatch(r"\d{1,9}", f.get("item") or "") else 0
    it = next((i for i in item_rows(db, active_only=True) if i["id"] == iid), None)
    here = {i["id"]: i["name"] for i in item_rows(db, active_only=True)}
    clash = next((x for x in s1371_uses(db) if x["place"] == place and norm(x["word"]) == norm(word)), None)
    own = next((i for i in item_rows(db, active_only=True) if norm(i["name"]) == norm(word) and i["id"] != iid), None)
    if it is None or place not in PLACE_WORD or not norm(word):
        flash(_W("Pick the place and type what they call it. Nothing was saved.", "Jagah chuno aur naam likho. Kuch save nahi hua."))
    elif clash:
        flash(_W("%s already says “%s” for %s. Remove that one first.", "%s mein “%s” pehle se %s ke liye hai. Pehle use hatao.") % (PLACE_WORD[place], clash["word"], here.get(clash["item_id"], "?")))
    elif own:
        flash(_W("“%s” is another item on our own list. Nothing was saved.", "“%s” hamari list ka doosra item hai. Kuch save nahi hua.") % own["name"])
    else:
        cur = db.execute("INSERT INTO stk_use(place, item_id, word, by_whom, at) VALUES(?,?,?,?,?)", (place, iid, word, _who(), _now()))
        _audit(db, "stationery_use_added", {"id": cur.lastrowid, "place": place, "item": iid, "word": word})
        db.commit()
        flash(_W("Saved: %s says “%s” for %s.", "Save ho gaya: %s mein “%s” = %s.") % (PLACE_WORD[place], word, it["name"]))
    return redirect(url_for("s1371_uses") + ("#u%d" % iid if iid else ""))


def s1371_use_remove_post():
    db = AR.get_db()
    if not may_issue(db):
        abort(403)
    uid = int(request.form.get("id")) if re.fullmatch(r"\d{1,9}", request.form.get("id") or "") else 0
    r = db.execute("SELECT * FROM stk_use WHERE id=? AND removed_at=''", (uid,)).fetchone()
    if r is not None:
        db.execute("UPDATE stk_use SET removed_at=?, removed_by=? WHERE id=?", (_now(), _who(), uid))
        _audit(db, "stationery_use_removed", {"id": uid, "place": r["place"], "item": r["item_id"], "word": r["word"]})
        db.commit()
        flash(_W("Removed: %s “%s”. Old issues keep the name.", "Hata diya: %s “%s”.") % (PLACE_WORD.get(r["place"], r["place"]), r["word"]))
    return redirect(url_for("s1371_uses") + ("#u%d" % r["item_id"] if r is not None else ""))


# ---------------------------------------------------------------- the order page's words (screen 6) and the check page (screen 7)
for _k1371, _v1371 in (("made", "Order ready"), ("order", "Ordered"), ("s2", "The goods came"), ("s2note", "Reception scans the challan or bill, and it waits here to be checked."),
                       ("check", "Check the scanned challan"), ("s3", "The order closes by itself"),
                       ("s3note", "When everything has come. Anything short stays under “Still to come”."), ("back", "Stationery")):
    WORDS_V_S1357[_k1371] = (_v1371, WORDS_V_S1357[_k1371][1])
WORDS_C_S1357["title"] = ("Order came — check the challan", WORDS_C_S1357["title"][1])

WORDS_A_S1371 = {"ok": ("All correct — save", "Sahi hai — save karo"), "col": ("Against the order", "Order se"), "not": ("not in the order", "order mein nahi tha"),
                 "ord": ("ordered", "mangaya tha"), "sh": ("short", "kam"), "side": ("Choose Clinic or NK for:", "Clinic ya NK chuno:")}
# S1357 + S1371 (S789 fold): the check page with 'against the order' and Clinic/NK -- written once.
S1371_CHECK_TPL = """<style>
.s674 .ln{display:grid;grid-template-columns:minmax(200px,2fr) 70px 110px 150px 90px;gap:6px;align-items:start;padding:6px 0;border-bottom:1px solid #eee}
.s674 .ln.h{font-size:12px;color:#5e6a63;text-transform:uppercase;letter-spacing:.05em}
.s674 .read{font-size:12px;color:#5e6a63}
.s674 .seg{display:inline-flex;border:1px solid #ccc;border-radius:4px;overflow:hidden}
.s674 .seg label{margin:0;padding:3px 9px;font-size:13px;cursor:pointer}.s674 .seg input{display:none}
.s674 .seg input:checked+span{background:#8a4b12;color:#fff}.s674 .seg label.nk input:checked+span{background:#2b5c8a;color:#fff}
.s674 .seg span{display:block;padding:3px 9px;margin:-3px -9px}
.s674 .chal{background:#f7f5f0;padding:6px 8px;border-radius:4px;margin-top:10px;font-weight:600}
.s674 .pill{display:inline-block;font-size:12px;padding:1px 8px;border-radius:10px;white-space:nowrap}
.s674 .p-cl{background:#fbf1e6;color:#8a4b12}.s674 .p-nk{background:#e9f0f7;color:#2b5c8a}.s674 .p-ok{background:#e4f1ea;color:#1d6b45}.s674 .p-wn{background:#fff5d6;color:#9a6a00}.s674 .p-mu{background:#f1f1ee;color:#5e6a63;border:1px solid #ddd}
.s674 input,.s674 select{font-size:13px;padding:3px 6px}
.s674 pre{white-space:pre-wrap;font:13px/1.4 ui-monospace,Menlo,Consolas,monospace;background:#f7f5f0;border:1px dashed #ccc;padding:10px;border-radius:6px;max-width:560px}
@media(max-width:600px){.s674 .ln{grid-template-columns:1fr 1fr}.s674 .ln.h{display:none}}
.s746two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin-top:8px}.s746box{border:1px solid #d5dce3;border-radius:8px;padding:10px;display:flex;flex-direction:column;gap:4px;min-width:0}.s746box.nk{border-color:#9dbad6;background:#f5f9fd}@media(max-width:700px){.s746two{grid-template-columns:1fr}}
.pk741{position:relative;display:block;max-width:300px}.pk741.u{max-width:100px}.pk741 input{width:100%;box-sizing:border-box}
.dd741{position:absolute;left:0;right:0;top:100%;z-index:30;background:#fff;border:1px solid #b9c3cd;border-radius:6px;box-shadow:0 6px 18px rgba(20,30,40,.15);max-height:260px;overflow-y:auto;min-width:180px}
.o741{display:block;width:100%;text-align:left;font:inherit;font-size:14px;padding:9px 10px;border:0;border-bottom:1px solid #edf0f3;background:#fff;color:#1f2a36;cursor:pointer;min-height:40px}.o741:hover{background:#eaf2fa}.o741.nw{color:#5e6a63;cursor:default;font-size:13px}
</style>
<script>/* S741 (F-1160): the product and unit boxes -- a searchable list in place of the datalist */
(function(){var STAFF=location.pathname.indexOf("/stationery/sort")>=0;
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});}
function go(){var L={};Array.prototype.forEach.call(document.querySelectorAll("datalist#s674items,datalist#s568units"),function(d){
  L[d.id]=Array.prototype.map.call(d.options,function(o){return o.value;}).filter(function(v){return v;});});
 Array.prototype.forEach.call(document.querySelectorAll("form.s674 input[list=s674items],form.s674 input[list=s568units]"),function(inp){
  var id=inp.getAttribute("list"),opts=L[id]||[],prod=(id=="s674items");inp.removeAttribute("list");inp.setAttribute("autocomplete","off");inp.setAttribute("data-s741",id);
  var w=document.createElement("span");w.className="pk741"+(prod?"":" u");inp.parentNode.insertBefore(w,inp);w.appendChild(inp);
  var dd=document.createElement("div");dd.className="dd741";dd.style.display="none";w.appendChild(dd);
  function draw(){var v=inp.value.trim(),q=v.toLowerCase(),h="",n=0,exact=false;
   var M=opts.filter(function(o){var l=o.toLowerCase();if(l==q){exact=true;}return !q||l.indexOf(q)>=0;});
   M.sort(function(a,b){return (a.toLowerCase().indexOf(q)==0?0:1)-(b.toLowerCase().indexOf(q)==0?0:1)||a.localeCompare(b);});
   var near=!M.length&&!!q;if(near){var W=q.split(/[^a-z0-9]+/).filter(function(x){return x.length>1;}),sc=function(o){var l=o.toLowerCase(),k=0;W.forEach(function(w){if(l.indexOf(w)>=0){k++;}});return k;};M=opts.slice().sort(function(a,b){return sc(b)-sc(a)||a.localeCompare(b);});}
   if(prod&&q&&!exact){h+="<div class='o741 nw'>"+(STAFF?"New product “"+esc(v)+"” — added to the list on Save":"“"+esc(v)+"” is not on the list — it is added on Save")+(near?(STAFF?" — or pick one below":" — or pick one below"):"")+"</div>";n++;}
   M.slice(0,15).forEach(function(o){h+="<button type=button class=o741 data-v='"+esc(o)+"'>"+esc(o)+"</button>";n++;});
   dd.innerHTML=h;dd.style.display=n?"block":"none";}
  inp.addEventListener("focus",draw);inp.addEventListener("input",draw);
  inp.addEventListener("blur",function(){setTimeout(function(){dd.style.display="none";},200);});
  dd.addEventListener("mousedown",function(e){var t=e.target.closest?e.target.closest("[data-v]"):null;e.preventDefault();if(!t){return;}
   inp.value=t.getAttribute("data-v");dd.style.display="none";inp.dispatchEvent(new Event("change",{bubbles:true}));});});}
if(document.readyState=="loading"){document.addEventListener("DOMContentLoaded",go);}else{go();}})();</script>{% macro paperform(p, action, owner, words, items, back) %}
<form method=post action="{{action}}" class=s674 data-paper="{{p.b.id}}"><input type=hidden name=paper value="{{p.b.id}}"><input type=hidden name=back value="{{back}}">
<div class=chal>{{p.stamp}}{% if p.b.bill_no %} · {{words.challan}} {{p.b.bill_no}}{% endif %}{% if p.b.bill_date %} · {{dmy(p.b.bill_date)}}{% endif %} · {{words.scanned}} {{dmy((p.b.created_at or '')[:10])}}{% if p.b.submitted_by %} {{words.by}} {{p.b.submitted_by}}{% endif %}
{% if p.lane_note %} <span class="pill p-wn">{{p.lane_note}}</span>{% endif %}{% if p.locked %} <span class="pill p-mu">{{words.locked}}</span>{% endif %}</div>
{% if p.noread %}<div class=read>{{words.noread}}</div>{% endif %}
<div class="ln h"><span>{{words.product}}</span><span>{{words.qty}}</span><span>{{words.unit}}</span><span>{{words.forw}}</span><span>{% if owner %}{{words.rate}}{% endif %}</span></div>
{% for l in p.lines %}<div class=ln>
<div>{% if l.read %}<div class=read>{{words.read}}: {{l.read}}</div>{% endif %}<input name="n{{loop.index}}" list=s674items value="{{l.name}}" placeholder="{{words.type}}" style="width:100%;max-width:300px" autocomplete=off>{% if l.sug %}<div class=read>{{words.sug}}</div>{% endif %}</div>
<div><input name="q{{loop.index}}" value="{{l.qty}}" inputmode=decimal style="width:64px"></div>
<div><input name="u{{loop.index}}" list=s568units value="{{l.unit}}" style="width:100px"></div>
<div><span class=seg><label><input type=radio name="f{{loop.index}}" value=clinic{{' checked' if l.side=='clinic'}}><span>{{words.clinic}}</span></label><label class=nk><input type=radio name="f{{loop.index}}" value=nk{{' checked' if l.side=='nk'}}><span>NK</span></label></span>{% if l.ns %}<input type=hidden name="ns{{loop.index}}" value=1>{% endif %}</div>
<div>{% if owner %}<input name="r{{loop.index}}" value="{{plain(l.rate) if l.rate is not none else ''}}" inputmode=decimal style="width:80px" placeholder="{{words.pending}}">{% endif %}</div>
</div>{% endfor %}
{% for k in range(p.lines|length + 1, p.lines|length + 3) %}<div class=ln>
<div><input name="n{{k}}" list=s674items placeholder="{{words.more}}" style="width:100%;max-width:300px" autocomplete=off></div><div><input name="q{{k}}" inputmode=decimal style="width:64px"></div><div><input name="u{{k}}" list=s568units style="width:100px"></div>
<div><span class=seg><label><input type=radio name="f{{k}}" value=clinic><span>{{words.clinic}}</span></label><label class=nk><input type=radio name="f{{k}}" value=nk><span>NK</span></label></span></div><div>{% if owner %}<input name="r{{k}}" inputmode=decimal style="width:80px">{% endif %}</div>
</div>{% endfor %}
<div style="display:flex;gap:10px;align-items:center;margin-top:8px;flex-wrap:wrap">{% if not p.locked %}<button class=btn>{{words.save}} {{p.stamp}}</button>{% endif %}<span class=muted>{{words.hint}}</span></div>
</form>{% if owner and p.leave %}<form method=post action="{{url_for('s674_leave')}}" style="margin:-4px 0 6px"><input type=hidden name=paper value="{{p.b.id}}"><button class="btn small">Leave {{p.stamp}} as it is</button> <span class=muted>— not goods for the stock, or already dealt with: it is not offered again.</span></form>{% endif %}{% endmacro %}<h2 style="margin-bottom:4px">{{w.title}}</h2>
<p class=muted style="margin-top:0">{{w.lead}} <a href="{{paper_url}}">{{w.see}} ›</a></p>
<datalist id=s674items>{% for i in f.products %}<option value="{{i.name}}">{% endfor %}</datalist><datalist id=s568units>{% for u in units %}<option value="{{u}}">{% endfor %}</datalist>
<style>
main{max-width:1240px}#s1371c{display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start}#s1371c .l{flex:999 1 640px;min-width:0}#s1371c .r{flex:1 1 300px;background:#FFFFFF;border:1px solid #E2E2DC;border-radius:14px;padding:14px;display:flex;flex-direction:column;gap:12px;box-sizing:border-box}
#s1371c img{width:100%;border-radius:10px;display:block}#s1371c .go{min-height:48px;border:0;border-radius:12px;background:#0F5F5F;color:#FFFFFF;font-size:15px;font-weight:700}
@media(min-width:900px){ #s1371c .r{position:sticky;top:70px}}@media(min-width:601px){ #s1371c .s674 .ln{grid-template-columns:minmax(180px,2fr) 70px 100px 140px 84px minmax(110px,1fr)}}
#s1371c .ag{font-size:13px;color:#5C5C57;padding-top:6px}#s1371c .ag.ok{color:#1E6B3A}#s1371c .ag.sh{color:#8A4B0B;font-weight:600}</style>
<div id=s1371c><div class=l>{% if p %}<div class=card>{{paperform(p, url_for('s674_sort_save'), owner, words, f.products, back)}}</div>{% else %}<div class=card><p class=muted>{{w.gone}}</p></div>{% endif %}</div><div class=r>{% if photo %}<a href="{{paper_url}}"><img src="{{photo}}" alt="{{w.see}}"></a>{% else %}<a href="{{paper_url}}">{{w.see}} ›</a>{% endif %}<button type=button class=go id=s1371ok>{{aw.ok}}</button><span id=s1371say aria-live=polite style="font-size:13px;font-weight:600;color:#A14A06"></span></div></div>
<script>(function(){var R=document.getElementById('s1371c');if(!R)return;var O={{against|tojson}},A={{aw|tojson}},f=R.querySelector('form[data-paper]'),b=document.getElementById('s1371ok');
if(!f||!f.querySelector('button.btn')){b.style.display='none';return;}var say0=document.getElementById('s1371say');b.addEventListener('click',function(){if(b.disabled)return;var miss=[];Array.prototype.forEach.call(f.querySelectorAll('.ln:not(.h)'),function(r){var n=r.querySelector('input[name^=n]');if(n&&n.value.trim()&&!r.querySelector('input[type=radio]:checked'))miss.push(n.value.trim());});say0.textContent=miss.length?A.side+' '+miss.join(', '):'';if(miss.length)return;if(f.requestSubmit){f.requestSubmit();}else{f.querySelector('button.btn').click();}});
f.addEventListener('submit',function(){setTimeout(function(){b.disabled=true;},0);});window.addEventListener('pageshow',function(){b.disabled=false;});
if(!O)return;var L=Array.prototype.slice.call(f.querySelectorAll('.ln')),key=function(s){return String(s||'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();};
L.forEach(function(r){var c=document.createElement('div');if(r.classList.contains('h')){c.textContent=A.col;r.appendChild(c);return;}c.className='ag';r.appendChild(c);var n=r.querySelector('input[name^=n]'),q=r.querySelector('input[name^=q]');
function say(){var k=key(n&&n.value),o=O[k],v=Number(String(q&&q.value||'').replace(/,/g,''));c.className='ag';if(!k){c.textContent='';return;}if(!o){c.textContent=A.not;return;}
var w=o.left===null?o.want:o.left,s=(isFinite(w)&&isFinite(v))?w-v:0;if(s>0){c.className='ag sh';c.textContent=o.text+' '+A.ord+' \\u00b7 '+s+' '+A.sh;}else{c.className='ag ok';c.textContent='\\u2713 '+o.text+' '+A.ord;}}
var k0=O[key(n&&n.value)],cl=r.querySelector('input[type=radio][value=clinic]');if(k0&&cl&&!r.querySelector('input[type=radio]:checked'))cl.checked=true;say();f.addEventListener('input',say);f.addEventListener('change',say);});})();</script>
<p style="font-size:14px"><a href="{{back_url}}">‹ {{w.back}}</a></p>"""
_s1371_check_old = s1357_check


def s1371_check(bid):
    """Screen 7: S1357's check (S674's own form and post) beside the paper's photo, each line set against the order."""
    db = AR.get_db()
    if S1371_CHECK_TPL is None or not s1371_on(db) or not s1357_order_ok(db) or not may_sort(db):
        return _s1371_check_old(bid)
    oid = request.args.get("order") or ""
    f = flow_view(db, _ym())
    p = next((x for x in f.get("to_sort") or [] if x["b"]["id"] == bid), None)
    owner = _role() == "owner"
    has = str(oid).isdigit()
    against = None
    if has:
        o = db.execute("SELECT * FROM stk_order WHERE id=?", (int(oid),)).fetchone()
        if o is not None:
            now = {i["id"]: i["name"] for i in item_rows(db)}
            against = {norm(now.get(l["item_id"], l["name"])): {"want": l["wantn"], "left": l["left"], "text": _plain(l["wantn"]) if l["wantn"] is not None else l["want"]} for l in _s1357_order_state(db, o)}
    nm = (p["b"]["source_orig"] or p["b"]["source_stored"] or "").lower() if p else ""
    back_url = url_for("s1357_order_view", oid=int(oid)) if has else (url_for("s568_stock") if owner else url_for("s568_issue"))
    return AR.page(S1371_CHECK_TPL, f=f, p=p, owner=owner, words=OWNER_WORDS if owner else STAFF_WORDS, units=UNITS, dmy=_dmy, plain=_plain, rs=rs, href=_href,
                   statepill=_statepill, back=("order:%s:%d" % (oid, bid)) if has else "sort", back_url=back_url, paper_url=_href(bid), w=_s1357_words(WORDS_C_S1357),
                   photo=url_for("bill_file", bid=bid) if re.search(r"\.(jpe?g|png|webp|gif)$", nm) else "", against=against, aw=_s1371_words(WORDS_A_S1371),
                   flow=AR._flow("Check", back_url))


# ---------------------------------------------------------------- the data step, once: his names; 'Expense copy' is the Anmol copy
def _s1371_find(items, name):
    k = norm(name)
    hit = [i for i in items if norm(i["name"]) == k] or [i for i in items if norm(i["name"]).startswith(k + " ")]
    return hit[0] if len(hit) == 1 else None


def s1371_merge(con, src, dst, word, at, out=print):
    """The item `src` was only a place's name for `dst`: its challan lines, issues and received lines become dst's, its set lines,
    the Lab shelf and open orders too; src is retired. src's shelf counts stay with it (they were never dst's). What src still had
    by the book is carried over. Returns what moved, for the undo."""
    a0, b0 = stock_book(con)[src["id"]]["stock"], stock_book(con)[dst["id"]]["stock"]
    s, d = src["id"], dst["id"]
    ids = lambda sql, *a: [r[0] for r in con.execute(sql, a).fetchall()]  # noqa: E731
    z = {"src": s, "dst": d, "lines": ids("SELECT id FROM stationery_line WHERE item_id=?", s), "moves": ids("SELECT id FROM stationery_move WHERE item_id=?", s),
         "worded": ids("SELECT id FROM stationery_move WHERE item_id=? AND use_word=''", s), "recv": ids("SELECT id FROM stk_recv WHERE item_id=?", s),
         "sets": ids("SELECT id FROM stk_set WHERE item_id=? AND removed_at=''", s), "orders": [], "carry": 0, "shelf": [], "shelf_counts": [], "low": dst["low_level"]}
    for t, k in (("stationery_line", "lines"), ("stationery_move", "moves"), ("stk_recv", "recv"), ("stk_set", "sets")):
        for i in z[k]:
            con.execute("UPDATE %s SET item_id=? WHERE id=?" % t, (d, i))
    for i in z["worded"]:
        con.execute("UPDATE stationery_move SET use_word=? WHERE id=?", (word, i))
    for p in ids("SELECT place FROM stk_shelf WHERE item_id=?", s):
        if not con.execute("SELECT 1 FROM stk_shelf WHERE item_id=? AND place=?", (d, p)).fetchone():
            z["shelf"].append([p, con.execute("SELECT label FROM stk_shelf WHERE item_id=? AND place=?", (s, p)).fetchone()[0]])
            con.execute("UPDATE stk_shelf SET item_id=?, label=CASE WHEN label='' THEN ? ELSE label END WHERE item_id=? AND place=?", (d, word, s, p))
            z["shelf_counts"] += ids("SELECT id FROM stk_shelf_count WHERE item_id=? AND place=?", s, p)
    for i in z["shelf_counts"]:
        con.execute("UPDATE stk_shelf_count SET item_id=? WHERE id=?", (d, i))
    for r in con.execute("SELECT id, lines FROM stk_order WHERE closed_at=''").fetchall():
        ls = json.loads(r[1] or "[]")
        if any(l.get("item_id") == s for l in ls):
            z["orders"].append([r[0], r[1]])
            con.execute("UPDATE stk_order SET lines=? WHERE id=?", (json.dumps([dict(l, item_id=d) if l.get("item_id") == s else l for l in ls], ensure_ascii=False), r[0]))
    if dst["low_level"] is None and src["low_level"] is not None:
        con.execute("UPDATE stationery_item SET low_level=? WHERE id=?", (src["low_level"], d))
    con.execute("UPDATE stationery_item SET active=0 WHERE id=?", (s,))
    c = stock_book(con)[d]["stock"]
    if a0 > 1e-9 and c < a0 + b0 - 1e-9:
        z["carry"] = con.execute("INSERT INTO stk_recv(item_id, qty, day, ts, note, by_whom, at) VALUES(?,?,?,?,?,?,?)",
                                 (d, a0 + b0 - c, _today().isoformat(), time.time(), "was counted as “%s”" % src["name"], SEED_BY_S1371, at)).lastrowid
    c = stock_book(con)[d]["stock"]
    out("merged: '%s' into '%s' -- %d challan line(s), %d issue(s), %d received, %d set line(s), %d open order(s); in stock %s + %s -> %s"
        % (src["name"], dst["name"], len(z["lines"]), len(z["moves"]), len(z["recv"]), len(z["sets"]), len(z["orders"]), _plain(a0), _plain(b0), _plain(c)))
    return z


def s1371_seed(db_path, out=print):
    """ONE transaction, once: the names, the merge, his page ON. The stock of every other item is unchanged or it all rolls back."""
    con = sqlite3.connect(db_path, timeout=30)
    con.row_factory = sqlite3.Row
    con.isolation_level = None
    try:
        ensure(con)
        con.execute("BEGIN IMMEDIATE")
        if _setting(con, SEED_KEY_S1371, None):
            con.execute("ROLLBACK")
            out("ALREADY: the data step is done")
            return 0
        at = _now()
        before = {k: v["stock"] for k, v in stock_book(con).items()}
        z = {"uses": [], "merge": None, "was_on": _setting(con, ONE_SWITCH_S1371, None)}
        src = next((i for i in item_rows(con, active_only=True) if norm(i["name"]) == norm(MERGE_S1371[0])), None)
        dst = _s1371_find(item_rows(con, active_only=True), MERGE_S1371[1])
        if src is not None and dst is not None:
            z["merge"] = s1371_merge(con, src, dst, MERGE_S1371[0], at, out)
        else:
            out("merge: skipped -- %s" % ("no separate 'Expense copy' on the list" if src is None else "the Anmol copy was not found"))
        for place, word, name in USES_S1371:
            it = _s1371_find(item_rows(con, active_only=True), name)
            if it is None:
                out("name: skipped -- no item '%s' (%s: %s)" % (name, PLACE_WORD[place], word))
                continue
            if not con.execute("SELECT 1 FROM stk_use WHERE place=? AND lower(word)=lower(?) AND removed_at=''", (place, word)).fetchone():
                z["uses"].append(con.execute("INSERT INTO stk_use(place, item_id, word, by_whom, at) VALUES(?,?,?,?,?)", (place, it["id"], word, SEED_BY_S1371, at)).lastrowid)
        skip = {z["merge"]["src"], z["merge"]["dst"]} if z["merge"] else set()
        moved = [k for k, v in stock_book(con).items() if k not in skip and abs(v["stock"] - before.get(k, 0)) > 1e-9]
        if moved:
            con.execute("ROLLBACK")
            out("REFUSED: the stock of another item changed (%s); rolled back, nothing written" % moved)
            return 1
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (ONE_SWITCH_S1371, "on"))
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (SEED_KEY_S1371, json.dumps(z, ensure_ascii=False)))
        con.execute("INSERT INTO desk_audit(at, who, action, detail) VALUES(?,?,?,?)", (at, SEED_BY_S1371, "stationery_s1371_seed", json.dumps(z, ensure_ascii=False)[:500]))
        con.execute("COMMIT")
        out("APPLIED: %d name(s); his page ON" % len(z["uses"]))
        return 0
    except Exception:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise
    finally:
        con.close()


def s1371_unseed(db_path, out=print):
    """The undo: the merge's own rows put back (from the step's own record), the seeded names removed (kept), the switch as it was."""
    con = sqlite3.connect(db_path, timeout=30)
    con.row_factory = sqlite3.Row
    con.isolation_level = None
    try:
        con.execute("BEGIN IMMEDIATE")
        raw = _setting(con, SEED_KEY_S1371, None)
        if not raw:
            con.execute("ROLLBACK")
            out("NOTHING: the data step was not done")
            return 0
        z, at = json.loads(raw), _now()
        for i in z["uses"]:
            con.execute("UPDATE stk_use SET removed_at=?, removed_by='undo S1371' WHERE id=? AND removed_at=''", (at, i))
        g = z.get("merge")
        if g:
            for t, k in (("stationery_line", "lines"), ("stationery_move", "moves"), ("stk_recv", "recv"), ("stk_set", "sets"), ("stk_shelf_count", "shelf_counts")):
                for i in g[k]:
                    con.execute("UPDATE %s SET item_id=? WHERE id=?" % t, (g["src"], i))
            for i in g["worded"]:
                con.execute("UPDATE stationery_move SET use_word='' WHERE id=?", (i,))
            for p, label in g["shelf"]:
                con.execute("UPDATE stk_shelf SET item_id=?, label=? WHERE item_id=? AND place=?", (g["src"], label, g["dst"], p))
            for i, ls in g["orders"]:
                con.execute("UPDATE stk_order SET lines=? WHERE id=?", (ls, i))
            if g["carry"]:
                con.execute("UPDATE stk_recv SET voided_at=?, voided_by='undo S1371' WHERE id=?", (at, g["carry"]))
            con.execute("UPDATE stationery_item SET low_level=? WHERE id=?", (g["low"], g["dst"]))
            con.execute("UPDATE stationery_item SET active=1 WHERE id=?", (g["src"],))
        if z.get("was_on") is None:
            con.execute("DELETE FROM settings WHERE key=?", (ONE_SWITCH_S1371,))
        else:
            con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (ONE_SWITCH_S1371, z["was_on"]))
        con.execute("DELETE FROM settings WHERE key=?", (SEED_KEY_S1371,))
        con.execute("COMMIT")
        out("PUT BACK: %d name(s) off; %s" % (len(z["uses"]), "'Expense copy' its own item again" if g else "no merge to undo"))
        return 0
    except Exception:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise
    finally:
        con.close()


def _s1371_reg():
    try:
        sw = sys.modules.get("switches")
        if sw is not None and hasattr(sw, "register"):
            sw.register(ONE_SWITCH_S1371, "Stationery on one page (yours)", "Stock & procedure room",
                        "Your Stationery page: Issue and Order beside the list, every section folded. OFF = the page before it.", "off")
            sw.register(STAFF_SWITCH_S1371, "Stationery on one page (Shavez)", "Stock & procedure room",
                        "The same page for Shavez, in Hinglish, with only his sections. OFF = his issue screen as before.", "off")
    except Exception:                                                # noqa: BLE001
        pass


# ============================================================================================== S1396_ENVELOPE_LOT_500
# S1396 (Scan App S713, 15-Dec-2026). The owner's word 20:46 IST: "a lot is 500 envelopes" (was 250, his word 12:00). The one number
# every reader of S1364 and S1371 takes when it is called: the order's quantity, the + step, 'printed N at a time', the console line,
# the envelopes door (the X-ray page's film cards).
S1396 = "S1396"


# ============================================================================================== S1625_STATIONERY_NUMBERS
# S1625 (Scan App S768, 25-Dec-2026). His words 19:56 IST: a stationery challan came with receipt books and booking slips, and it
# never asked for their numbers; the stationery did not show them. A numbered item's stock is its number ranges (stk_print), so the
# new file stk_numbers.py asks for the range of every numbered line on a sorted paper and makes it the print. Mounted LAST, after
# the whole chain; if it cannot load, everything here runs exactly as before.


# ============================================================================================== S1642_STATIONERY_COUNTS_RIGHT
# S1642 (Scan App S782, 26-Dec-2026). S780's review, kit 1: the stock counts right -- an NK lab challan's lines counted, a line's
# clock is its paper's day, a counted or numbered item never issued, a listed supplier's bill never counted twice, an order counts
# what came after it, a same-day count replaces the first. All of it in the new file stk_counts.py, mounted LAST (after
# stk_numbers); if it cannot load, everything here runs exactly as before.


# ============================================================================================== S1649_STATIONERY_WORDS
# S1649 (Scan App S784, 26-Dec-2026). S780's review, kit 3 second half. F-2453: every stationery surface in simple English for every
# login (his rule of 15-Dec: scan-app pages in simple English only, Shavez's too) -- the selectors above serve their English half
# and the Hinglish-only words are English. A12: the sort page's answer is the full answer for every login. A7: new products made
# from an unmatched name are named in the answer. A8 (below): a listed supplier's challan with stationery lines on it is never
# joined into another paper (the papers page's Join and the desk's): its goods are the stock's and the statement's.
VERSION_S1649 = "S1649"


def _s1649_page_ok(orig):
    def ok(db, pg, head):
        try:
            if (pg["doc_kind"] or "") == "challan" and is_listed(db, pg["vendor"] if "vendor" in pg.keys() else "") and \
                    db.execute("SELECT 1 FROM stationery_line WHERE bill_id=? AND bill_created_at=? AND voided_at='' LIMIT 1",
                               (pg["id"], pg["created_at"] or "")).fetchone():
                return False
        except Exception as ex:                                      # noqa: BLE001
            print("stationery S1649: the listed-challan join check left out (%r)" % ex, file=sys.stderr)
        return orig(db, pg, head)
    ok._s1649 = True
    return ok


def init(ar):
    """Called once, at the foot of asset_register.py, after sorting_desk is mounted.
    S789 fold: every layer of it written once below, in the order they ran."""
    global AR, MOUNTED, S1214_ON, S1215_ON, S1260_ON
    AR = ar
    ensure_at_mount(ar.DB_PATH)
    app = ar.app
    app.add_url_rule("/stationery", "s568_stock", ar.owner_required(stock_page))
    app.add_url_rule("/stationery/item", "s568_item", ar.owner_required(item_post), methods=["POST"])
    app.add_url_rule("/stationery/diya", "s568_issue", ar.checker_required(issue_page), methods=["GET", "POST"])
    app.add_url_rule("/stationery/count", "s568_count", ar.checker_required(count_post), methods=["POST"])
    app.add_url_rule("/stationery/diya/many", "s585_issue_many", ar.checker_required(many_post), methods=["POST"])    # S585
    app.add_url_rule("/stationery/many", "s585_many", ar.owner_required(many_switch), methods=["POST"])              # S585
    app.add_url_rule("/stationery/void", "s585_void", ar.owner_required(void_post), methods=["POST"])                # S585
    app.add_url_rule("/stationery/sort", "s674_sort", ar.checker_required(staff_sort_page))                            # S674
    app.add_url_rule("/stationery/sort/save", "s674_sort_save", ar.checker_required(sort_save_post), methods=["POST"])
    app.add_url_rule("/stationery/supplier", "s674_supplier", ar.owner_required(supplier_post), methods=["POST"])
    app.add_url_rule("/stationery/statement/make", "s674_stmt_make", ar.owner_required(stmt_make_post), methods=["POST"])
    app.add_url_rule("/stationery/statement/sent", "s674_stmt_sent", ar.owner_required(stmt_sent_post), methods=["POST"])
    app.add_url_rule("/stationery/statement/void", "s674_stmt_void", ar.owner_required(stmt_void_post), methods=["POST"])
    app.add_url_rule("/stationery/statement/join", "s674_stmt_join", ar.owner_required(stmt_join_post), methods=["POST"])
    app.add_url_rule("/stationery/statement/paid", "s674_stmt_paid", ar.owner_required(stmt_paid_post), methods=["POST"])
    app.add_url_rule("/stationery/statement/<int:sid>", "s674_stmt_view", ar.owner_required(stmt_view))
    app.add_url_rule("/stationery/leave", "s674_leave", ar.owner_required(leave_post), methods=["POST"])
    MOUNTED = True
    v = VERSION
    # was S1214: S568's mount, then the K1 posts
    app = ar.app
    for rule, ep, fn in (("/stationery/print", "s1214_print", s1214_print_post), ("/stationery/kind-add", "s1214_add", s1214_add_post),
                         ("/stationery/shelf", "s1214_shelf", s1214_shelf_post), ("/stationery/opening", "s1214_open", s1214_open_post),
                         ("/stationery/received", "s1214_recv", s1214_recv_post), ("/stationery/k1-void", "s1214_void", s1214_void_post)):
        app.add_url_rule(rule, ep, ar.owner_required(fn), methods=["POST"])
    S1214_ON = S1214_STOCK_TPL is not None
    # was S1215: S1214's mount, then the K2 pages
    app = ar.app
    app.add_url_rule("/stationery/sets", "stationery_sets", ar.checker_required(s1215_sets_page))
    app.add_url_rule("/stationery/sets/issue", "s1215_issue", ar.checker_required(s1215_issue_post), methods=["POST"])
    for rule, ep, fn in (("/stationery/sets/add", "s1215_add", s1215_add_post), ("/stationery/sets/remove", "s1215_remove", s1215_remove_post),
                         ("/stationery/sets/void", "s1215_unissue", s1215_unissue_post), ("/stationery/order/keep", "s1215_keep", s1215_keep_post),
                         ("/stationery/order/close", "s1215_close", s1215_close_post)):
        app.add_url_rule(rule, ep, ar.owner_required(fn), methods=["POST"])
    app.add_url_rule("/stationery/order", "stationery_order", ar.owner_required(s1215_order_page))
    S1215_ON = True
    # was S1216: the stationery mount, then scanapp_home
    try:
        import scanapp_home as _sh1216
        _sh1216.init(ar)
    except Exception as ex:                                          # noqa: BLE001
        print("scanapp_home NOT mounted: %s" % ex, file=sys.stderr)
    # was S1260: the whole mount, then two posts re-pointed
    vf = ar.app.view_functions
    if "s1215_issue" in vf and "s1214_print" in vf:
        vf["s1215_issue"] = ar.checker_required(s1260_issue_post)
        vf["s1214_print"] = ar.owner_required(s1214_print_post)
        S1260_ON = True
    else:
        print("stationery S1260: the sets or print route is not mounted -- left as before", file=sys.stderr)
    # was S1356: the whole mount, then the switch's words
    _s1356_reg()
    # was S1357: the whole mount, then the order doors
    app, vf = ar.app, ar.app.view_functions
    if all(k in vf for k in ("stationery_order", "s1215_keep", "s1215_close", "s674_sort_save")):
        vf["stationery_order"] = ar.checker_required(s1357_order_page)
        vf["s1215_keep"] = ar.checker_required(s1357_keep_post)
        vf["s1215_close"] = ar.checker_required(s1357_close_post)
        app.add_url_rule("/stationery/order/make", "s1357_make", ar.checker_required(s1357_make_post), methods=["POST"])
        app.add_url_rule("/stationery/order/<int:oid>", "s1357_order_view", ar.checker_required(s1357_order_view))
        app.add_url_rule("/stationery/order/mark", "s1357_mark", ar.checker_required(s1357_mark_post), methods=["POST"])
        app.add_url_rule("/stationery/check/<int:bid>", "s1357_check", ar.checker_required(s1357_check))
        app.add_url_rule("/stationery/api/console", "s1357_console", ar.checker_required(s1357_console))
    else:
        print("stationery S1357: the order routes are not mounted -- left as before", file=sys.stderr)
    _s1357_reg()
    # was S1364: the whole mount, then the envelopes door
    try:
        ar.app.add_url_rule("/stationery/api/envelopes", "s1364_envelopes", ar.checker_required(s1364_envelopes_door))
    except Exception as ex:                                          # noqa: BLE001
        print("stationery S1364: the envelopes door is not mounted -- %s" % ex, file=sys.stderr)
    _s1364_reg()
    # was S1371: the whole mount, then the new doors
    app, vf = ar.app, ar.app.view_functions
    app.add_url_rule("/stationery/issue/save", "s1371_save", ar.checker_required(s1371_save_post), methods=["POST"])
    app.add_url_rule("/stationery/uses", "s1371_uses", ar.checker_required(s1371_uses_page))
    app.add_url_rule("/stationery/uses/add", "s1371_use_add", ar.checker_required(s1371_use_add_post), methods=["POST"])
    app.add_url_rule("/stationery/uses/remove", "s1371_use_remove", ar.checker_required(s1371_use_remove_post), methods=["POST"])
    if "s1357_check" in vf:
        vf["s1357_check"] = ar.checker_required(s1371_check)
    _s1371_reg()
    # was S1625: the whole mount, then stk_numbers
    try:
        import stk_numbers as _stk_numbers_s1625
        _stk_numbers_s1625.mount(sys.modules[__name__], ar)
    except Exception as _ex_s1625:                                   # noqa: BLE001
        print("stationery S1625: stk_numbers NOT mounted (%r)" % _ex_s1625, file=sys.stderr)
    # was S1642: the whole mount, then stk_counts
    try:
        import stk_counts as _stk_counts_s1642
        _stk_counts_s1642.mount(sys.modules[__name__], ar)
    except Exception as _ex_s1642:                                   # noqa: BLE001
        print("stationery S1642: stk_counts NOT mounted (%r)" % _ex_s1642, file=sys.stderr)
    # was S1649: the whole mount, then the join guard
    try:
        cp = sys.modules.get("clinic_papers")
        if cp is None:
            import clinic_papers as cp                               # noqa: F811
        if hasattr(cp, "_page_ok") and not getattr(cp._page_ok, "_s1649", False):
            cp._page_ok = _s1649_page_ok(cp._page_ok)
    except Exception as _ex_s1649:                                   # noqa: BLE001
        print("stationery S1649: the join guard NOT mounted (%r)" % _ex_s1649, file=sys.stderr)
    return v


if __name__ == "__main__":
    # the installer's data step:  python3 stationery.py --ensure <assets.db>
    if len(sys.argv) >= 3 and sys.argv[1] == "--ensure":
        print("stationery %s: tables ready (%s)" % (VERSION, ", ".join(ensure_path(sys.argv[2]))))
    elif len(sys.argv) >= 3 and sys.argv[1] == "--history":          # S585: the installer's data step (Shavez's sheet, once)
        sys.exit(history_step(sys.argv[2]))
    elif len(sys.argv) >= 3 and sys.argv[1] == "--history-void":     # S585: its undo -- voids those lines, never deletes
        sys.exit(history_void(sys.argv[2]))
    else:
        print(__doc__)
