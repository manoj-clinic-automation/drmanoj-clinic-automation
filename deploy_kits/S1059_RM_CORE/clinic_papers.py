#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""clinic_papers.py -- the clinic's papers: S464-S466 (D664, the owner 03-Oct-2026), S530 (D710), S531, S532, S544, S551,
S559, S560 and S563 (consolidated: the header below is current; every rule of the earlier kits stands).

THE OWNER'S RULING
    Papers scanned at reception that are not pharmacy purchases need their own home. CLINIC CONSUMABLES is the main
    group, with three sub-groups: Procedure room, X-ray films (two sizes) and Others (stationery and the rest). The
    sub-group is OPTIONAL at scanning; Shavez or he sets it later, and it must be easy: the system suggests it from
    the supplier AND the items, one tap to confirm or skip. The supplier alone never decides -- Yuvika sells orthotics
    to the pharmacy on printed bills and procedure-room goods on handwritten slips. Goods like the inverter battery
    belong to the "Dr MK expense" lane.

WHAT THIS FILE IS
    A part of the asset app (asset_register.py), mounted by one guarded import at its foot: if this file cannot load,
    the asset app runs exactly as before. It adds ONE column, bills.subgroup, and four addresses:
        GET  /papers               the papers to sort, each with a suggestion: Yes / Change / Skip
        GET  /papers/<id>          one paper and its group
        POST /bills/<id>/subgroup  set or clear the group (audited)
        GET  /papers/month         clinic consumables for a month, by group
    S465 -- ONE PURCHASE = ONE PDF (his ruling: the bill and its warranty cards together). For papers that were
    scanned separately:
        GET  /papers/<id>/join     the papers scanned beside this one; the blank ones after it come ticked
        POST /papers/<id>/join     joins the ticked papers into this one: one PDF under THIS number
        POST /papers/<id>/unjoin   undoes the last join of this paper
    A joined paper keeps its number and reads "a page of B-xxxx" -- the shape the app's own forgotten-page check
    (S441) already uses: status 'rejected' + page_of, both original files kept on disk, the merged PDF a new file.
    The merge itself is S441's (one PDF writer in the estate); what was joined is kept in d664_join so it can be undone.
    S466 -- A DR MK EXPENSE KEEPS ITS WARRANTY (his ruling: the inverter battery is a Dr MK expense, and the renewals
    list must remind him of the warranty date):
        POST /papers/<id>/warranty  what it is, warranty till, remind 30 days / 7 days before / never; or remove it
    The card is on the paper's own page, on the Dr MK expense lane only. What is saved lives in d664_warranty and
    shows, to the OWNER only, on the asset app's own "Renewals & warranties" page (one hook there, behind
    'is defined'): inside its reminder window by default, every warranty under "show all upcoming". A warranty that
    has ended is never "overdue" -- nothing is owed -- and drops off 60 days after its date. /api/due is NOT touched,
    so nothing about a warranty goes out on WhatsApp. The date is typed from the card: no scan reads it today.
    Owner and manager only (the asset app's own checker_required). Staff are asked nothing new and see nothing new.
    S530 -- EVERY SCAN FINDS ITS HOME (D710, D689 item 1; the owner's rulings of 11-Oct-2026):
        FOUR SECTIONS beside the clinic consumables: Construction work, Resumes, Miscellaneous documents, Personal.
        A section lives in the same column, bills.subgroup, as the three consumable groups. The papers-to-sort list
        now also shows the "Other document" lane (a resume reaches it); a paper on the Clinic, Other-document or Dr MK
        expense lane can take a section; the consumable groups stay the clinic lane's own. Construction work is
        counted on its own, outside Clinic consumables, and is never called a clinic or an MK expense by the system
        (D664 stands). Personal is the OWNER's: set, seen and counted by him only.
        SORTED = ACCEPTED: a clinic paper that gets its group is accepted there and then, by the app's own approve
        rules (the same-vendor-number-amount duplicate check, the vendor book, the asset back-fill) -- no separate
        approve tap. The backlog is healed at every start, idempotently: a clinic draft that already has a group is
        accepted the same way. The approve / reject doors stay for a paper to refuse.
        WHERE EACH PAPER STANDS: one collapsed fold at the top of the papers page, the owner only -- this month's
        scans by lane: handed on, sorted, waiting (with the oldest age).
    S531 -- CHALLANS (D689 item 2): a challan is never counted as a purchase -- the bill is. GET /papers/challans (Bills
        awaited), POST /papers/challans/<id>/close and /delete; a bill's page offers the join of its supplier's challans.
    S532 -- THE SYSTEM SENDS A SCAN HOME: from the supplier's earlier papers that a person placed (auto_home, heal_auto);
        a section is never guessed (D664).
    S544 -- PERSONAL EXPENSES (D719): Dr MK / Dr Bhawna on a personal expense (POST /papers/<id>/pe_who); a Personal paper
        is the owner's alone (F-891).
    S551 -- THE SORTING DESK (sorting_desk.py) shares this file's join (join_pages), its sections and its suggestion; the
        desk's own sections (implant stock, clinic equipment, a patient's paper) are kept apart from the consumables.
    S559 -- ONE ROAD: every paper row leads to the desk; this file's pages stay reachable by address with their banners.
    S560 -- RECEIPTS AND STATEMENTS are never a purchase and never accepted (_live, _live_sections, _accept, heal).
    S563 -- Bills awaited filters as the desk does (never a patient's paper; Personal for the owner only); the three
        'live' filters share one tail (_tail).

WHAT IT DELIBERATELY DOES NOT DO
    It adds no lane, changes no lane's meaning and never touches a scan that is ON the pharmacy lane (it is neither
    grouped nor joined): a move between lanes goes through the asset app's own /bills/<id>/lane, with its rules and
    its audit line. A suggestion is worked out when the page
    is shown and stored nowhere; nothing is sorted until a person taps. Standard library and Flask only.
"""
import datetime
import os
import re
import secrets
import sqlite3
import sys

from flask import abort, flash, g, redirect, render_template_string, request, url_for
from markupsafe import Markup

VERSION = "S551"
RECEIPTS = "S560"            # S560: a receipt / statement is never a purchase, never accepted
TIDY = "S563"                # S563: Bills awaited filters a patient's / Personal challan as the desk does; consolidated
LAST = "S566"                # S566: the old challan doors check on the server; a half-read bill date takes no month
STOCK = "S568"               # S568: the group Stationery & packaging; a Sanjeevni pharmacy expense is never moved by the system
DASH = chr(0x2014)
REMIND = ((30, "30 days before"), (7, "7 days before"), (0, "No reminder"))
ENDED_KEEP_DAYS = 60          # an ended warranty stays under "show all upcoming" this long, then drops off
AR = None                     # the asset app's module, handed in by init()

SUB = {                       # what bills.subgroup may hold, and its words on a page
    "procedure":  "Procedure room",
    "xray":       "X-ray films",
    "xray_small": "X-ray films · small film",
    "xray_11x14": "X-ray films · 11 x 14",
    "others":     "Others",
    "stationery": "Stationery & packaging",                         # S568 item 1 (D730)
    # S530: the four sections (D689 item 1). Same column, kept apart from the consumables everywhere they are counted.
    "construction": "Construction work",
    "resume":       "Resumes",
    "misc":         "Miscellaneous documents",
    "personal":     "Personal",
    # S551 (D722): set by the sorting desk only -- kept apart from the consumables everywhere they are counted.
    "implant_stock":    "Implant stock",
    "clinic_equipment": "Clinic equipment",
    "patient_paper":    "A patient's paper",
    "rm":               "Repair & maintenance",                # S1059 (D1217): the sorting desk only, the clinic lane only -- kept apart
}
GROUP_OF = {"procedure": "procedure", "xray": "xray", "xray_small": "xray", "xray_11x14": "xray", "others": "others",
            "stationery": "stationery"}                                                                  # S568
CONSUMABLE = ("procedure", "xray", "xray_small", "xray_11x14", "others", "stationery")               # S568
SECTIONS = (("construction", "Construction work", "cement, paint, wiring, plumbing, labour \u2014 bills, estimates, slips"),
            ("resume", "Resumes", "CVs and job applications"),
            ("misc", "Miscellaneous documents", "letters, notices, forms \u2014 not a bill, fits nowhere else"),
            ("personal", "Personal", "your own papers \u2014 shown to you only"))
SECTION_KEYS = tuple(k for k, _n, _h in SECTIONS)
APART_KEYS = SECTION_KEYS + ("implant_stock", "clinic_equipment", "patient_paper", "rm")     # S551: never a consumable; S1059: R&M
SORT_LANES = ("clinic", "other_doc", "owner_expense")      # a paper on these lanes can take a section; groups: clinic only
GROUPS = (("procedure", "Procedure room", "fibre cast, roller bandage, cotton, tape, betadine"),
          ("xray", "X-ray films", "small film or 11 x 14"),
          ("others", "Others", "the rest"),                                                          # S568
          ("stationery", "Stationery & packaging", "printed stationery, A4, registers, carry bags"))

# The words a suggestion is made from. Each list can be lengthened from the app's settings table without a new kit:
# key d664.words.<name>, a comma-separated list (added to these, never replacing them).
WORDS = {
    "expense":   ["battery", "batteries", "inverter", "invertor", "ups", "exide", "luminous", "amaron", "okaya",
                  "microtek", "warranty card", "warranty"],
    "orthotic":  ["brace", "belt", "knee cap", "kneecap", "cervical collar", "collar", "splint", "support", "sling",
                  "walker", "crutch", "crutches", "heel cup", "insole", "corset", "immobilizer", "immobiliser",
                  "wrist binder", "ankle binder", "abdominal binder"],
    "xray":      ["x-ray", "x ray", "xray", "film", "films", "fuji", "konica", "agfa", "carestream", "developer",
                  "fixer", "dhl", "di-hl", "dihl", "dry film"],      # S465: the clinic's film is billed as "DHL 8*10 150 SH"
    "xray_11x14": ["11x14", "11 x 14", "11*14", "11 by 14", "14x11", "14 x 11"],
    "xray_small": ["8x10", "8 x 10", "8*10", "10x12", "10 x 12", "10*12", "small film"],
    "procedure": ["fibre cast", "fiber cast", "fibrecast", "fibercast", "cast", "plaster of paris", "plaster", "pop",
                  "roller bandage", "bandage", "bandages", "cotton", "zigzag", "zig zag", "gauze", "gamjee",
                  "tape", "micropore", "leukoplast", "betadine", "povidone", "scrub", "lignocaine", "xylocaine",
                  "lox", "syringe", "syringes", "needle", "needles", "gloves", "glove", "spirit", "savlon",
                  "dressing", "crepe", "soft roll", "softroll", "stockinette", "stockinet"],
    "stationery": ["stationery", "stationary", "a4", "paper", "pen", "pens", "register", "file", "files", "folder",
                   "stapler", "staples", "toner", "cartridge", "ink", "envelope", "envelopes", "stamp pad",
                   "letterhead", "letter head", "prescription pad", "visiting card", "printing"],
    "procedure_supplier": ["agarwal surg", "agrawal surg", "aggarwal surg", "yuvika"],
    # S465: medicine bills were found on the clinic lane (four of the first 29 real papers)
    "medicine":  ["tab", "tabs", "tablet", "tablets", "cap", "caps", "capsule", "capsules", "syp", "syrup", "susp",
                  "suspension", "ointment", "oint", "sachet", "sachets"],
    "medicine_supplier": ["pharma", "pharmaceutical", "pharmaceuticals", "drug house", "drugs", "medical agencies",
                          "medical agency", "medicine", "medicines"],
    # S530: the sections' words
    "resume":    ["resume", "curriculum vitae", "cv", "bio-data", "biodata", "bio data", "qualification", "qualifications",
                  "experience", "applied for", "application for the post", "post of", "career objective", "objective",
                  "b.sc", "bsc", "gnm", "anm", "dnb", "mbbs", "bpt", "mpt", "d.pharm", "b.pharm", "hobbies", "declaration",
                  "father's name", "fathers name", "marital status"],
    "construction": ["cement", "sand", "bajri", "gitti", "brick", "bricks", "eent", "tiles", "tile", "marble", "granite", "paint",
                     "paints", "putty", "primer", "wiring", "wire", "wires", "switch", "switches", "mcb", "electrician", "plumber",
                     "plumbing", "pipe", "pipes", "cpvc", "upvc", "tap", "taps", "labour", "labor", "mazdoor", "mistri", "mason",
                     "contractor", "estimate", "quotation", "steel", "saria", "tmt", "ply", "plywood", "sunmica", "laminate",
                     "hinges", "hardware", "fitting", "fittings", "door", "window", "glass", "false ceiling", "pop sheet"],
    "construction_supplier": ["hardware", "paints", "paint", "electricals", "electric", "sanitary", "sanitaryware", "tiles",
                              "timber", "plywood", "glass", "builders", "construction", "steel", "cement"],
    "own_name":  ["manoj", "agarwal clinic", "agrawal clinic", "aggarwal clinic", "advanced orthop", "ortho surgery centre",
                  "orthopaedic surgery centre"],
}
PAGE_N = 30


# ---------------------------------------------------------------------------------------------- the database's part
def ensure(db):
    """ONE additive column, idempotent. Two workers start at once, so 'duplicate column' from the second is normal."""
    cols = {r[1] for r in db.execute("PRAGMA table_info(bills)")}
    if "subgroup" not in cols:
        try:
            db.execute("ALTER TABLE bills ADD COLUMN subgroup TEXT")
        except sqlite3.OperationalError as ex:
            if "duplicate column" not in str(ex).lower():
                raise
    # S466: a Dr MK expense's warranty. One row per paper.
    db.execute("CREATE TABLE IF NOT EXISTS d664_warranty(bill_id INTEGER PRIMARY KEY, what TEXT NOT NULL, "
               "till TEXT NOT NULL, remind_days INTEGER NOT NULL DEFAULT 30, set_by TEXT, set_at TEXT)")
    # S465: what was joined, so it can be undone. One row per page; the rows of one tap share a batch.
    db.execute("CREATE TABLE IF NOT EXISTS d664_join(id INTEGER PRIMARY KEY, batch TEXT NOT NULL, head_id INTEGER NOT NULL, "
               "page_id INTEGER NOT NULL, at TEXT NOT NULL, who TEXT, head_before TEXT, head_after TEXT, "
               "merged INTEGER NOT NULL DEFAULT 0, head_total_before REAL, total_copied INTEGER NOT NULL DEFAULT 0, "
               "page_status TEXT, page_reject_reason TEXT, page_approved_by TEXT, page_approved_at TEXT, "
               "undone_at TEXT, undone_by TEXT)")
    db.commit()


def _cols(db):
    return {r[1] for r in db.execute("PRAGMA table_info(bills)")}


def _tail(db, alias, kinds):
    """S563: the shared tail of _live, _live_sort and _live_sections -- the paper kinds that are never a purchase (S531
    challan; S560 receipt / statement; _live_sort passes the challan alone) and never a page joined into another. The bills
    columns are read once."""
    cols = _cols(db)
    w = ""
    if "doc_kind" in cols:
        if len(kinds) == 1:
            w += " AND COALESCE(%s.doc_kind,'bill')<>'%s'" % (alias, kinds[0])
        else:
            w += " AND COALESCE(%s.doc_kind,'bill') NOT IN (%s)" % (alias, ",".join("'%s'" % k for k in kinds))
    if "page_of" in cols:
        w += " AND %s.page_of IS NULL" % alias
    return w


def _live(db, alias="b"):
    """The papers that count: on the clinic lane, not rejected, not a duplicate, not a page joined into another."""
    w = ("COALESCE(%s.lane,'clinic')='clinic' AND %s.status IN ('draft','approved') AND %s.dup_of IS NULL"
         % (alias, alias, alias))
    return w + _tail(db, alias, ("challan", "receipt", "statement", "credit_note"))      # S531; S560: nor a receipt / statement; S835 nor a credit note


def _live_sort(db, alias="b"):
    """S530: the papers to SORT -- the clinic lane's live bills and the Other-document lane's captured papers;
    never a rejected paper, a duplicate or a page joined into another."""
    w = ("((COALESCE(%s.lane,'clinic')='clinic' AND %s.status IN ('draft','approved')) OR (%s.lane='other_doc' AND %s.status='captured'))"
         " AND %s.dup_of IS NULL" % (alias, alias, alias, alias, alias))
    return w + _tail(db, alias, ("challan",))                      # S531: a challan is not a purchase (only the challan here)


def _live_sections(db, alias="b"):
    """S530: the papers that can carry a section (clinic, other document, Dr MK expense), live."""
    w = ("COALESCE(%s.lane,'clinic') IN ('clinic','other_doc','owner_expense') AND %s.status IN ('draft','approved','captured')"
         " AND %s.dup_of IS NULL" % (alias, alias, alias))
    return w + _tail(db, alias, ("challan", "receipt", "statement", "credit_note"))      # S531; S560: nor a receipt / statement; S835 nor a credit note


def _words(db, name):
    out = list(WORDS[name])
    try:
        r = db.execute("SELECT value FROM settings WHERE key=?", ("d664.words." + name,)).fetchone()
        if r and r[0]:
            out += [w.strip().lower() for w in str(r[0]).split(",") if w.strip()]
    except sqlite3.Error:
        pass
    return out


def _hits(text, words, whole=True):
    """The words of the list that stand in the text as whole words (so 'cast' never matches 'broadcast').
    whole=False is for a SUPPLIER's name, where the list holds the start of a word: 'agarwal surg' must find
    'Agarwal Surgicals' (S465 -- as whole words it never did), 'pharma' must find 'Pharmaceuticals'."""
    got = []
    for w in words:
        if re.search(r"(?<![a-z0-9])" + re.escape(w) + (r"(?![a-z0-9])" if whole else ""), text) and w not in got:
            got.append(w)
    return [w for w in got if not any(w != x and w in x for x in got)]      # 'cast' is not said beside 'fibre cast'


# ---------------------------------------------------------------------------------------------- the suggestion
def suggest(db, vendor, items, has_bill_no, has_total):
    """What this paper looks like, from the supplier AND the words read on it.
    -> dict(kind='sub', value=<subgroup>, label, why)   a clinic sub-group, one tap to confirm
       dict(kind='lane', value='owner_expense', label, why)   not a clinic consumable at all
       dict(kind='note', why)                           something worth saying, nothing to tap
       None                                             nothing to suggest -- the person chooses"""
    v = re.sub(r"\s+", " ", (vendor or "").lower()).strip()
    t = re.sub(r"\s+", " ", (items or "").lower()).strip()
    both = (v + " " + t).strip()
    ex = _hits(both, _words(db, "expense"))
    if ex:
        return dict(kind="lane", value="owner_expense", label="Personal expense",
                    why="the words read on it: " + ", ".join(ex[:3]))
    orth = _hits(t, _words(db, "orthotic"))
    xr = _hits(t, _words(db, "xray"))
    pr = _hits(t, _words(db, "procedure"))
    st = _hits(t, _words(db, "stationery"))
    med = _hits(t, _words(db, "medicine"))
    medsup = _hits(v, _words(db, "medicine_supplier"), whole=False)
    if not xr and not pr and ((med and medsup) or len(med) >= 2 or (medsup and t and not st and not orth)):
        # S465: medicines are a pharmacy purchase scanned on the wrong lane -- the move is the app's own door
        return dict(kind="lane", value="pharmacy", label="Pharmacy purchase",
                    why=("the words read on it: " + ", ".join(med[:3])) if med else "the supplier's name (" + ", ".join(medsup[:2]) + ")")
    # S530: a resume, a construction paper, a paper addressed to the owner
    rs = _hits(t, _words(db, "resume"))
    if len(rs) >= 2 and not has_bill_no and not has_total and not xr and not pr:
        return dict(kind="sub", value="resume", label=SUB["resume"], why="the words read on it: " + ", ".join(rs[:3]))
    cons = _hits(t, _words(db, "construction"))
    consup = _hits(v, _words(db, "construction_supplier"), whole=False)
    if (len(cons) >= 2 or (cons and consup) or (consup and not pr and not xr and not st)) and len(cons) >= len(pr):
        return dict(kind="sub", value="construction", label=SUB["construction"],
                    why=("the words read on it: " + ", ".join(cons[:3])) if cons else "the supplier's name (" + ", ".join(consup[:2]) + ")")
    if _hits(v, _words(db, "own_name"), whole=False) and not xr and not pr and not st and not orth:
        return dict(kind="note", why="it is addressed to you, not a supplier's bill \u2014 Personal or Miscellaneous documents, your call")
    if xr and len(xr) >= len(pr):
        size = ("xray_11x14" if _hits(t, _words(db, "xray_11x14")) else
                "xray_small" if _hits(t, _words(db, "xray_small")) else "xray")
        return dict(kind="sub", value=size, label=SUB[size], why="the words read on it: " + ", ".join(xr[:3]))
    if pr and len(pr) >= len(orth):
        return dict(kind="sub", value="procedure", label=SUB["procedure"],
                    why="the words read on it: " + ", ".join(pr[:3]))
    if orth:
        return dict(kind="note", why="the words read on it (%s) look like orthotics — a pharmacy purchase; "
                                     "open it to move it, if so" % ", ".join(orth[:3]))
    if st:
        return dict(kind="sub", value="stationery", label=SUB["stationery"], why="the words read on it: " + ", ".join(st[:3]))   # S568
    sup = _hits(v, _words(db, "procedure_supplier"), whole=False)
    if sup:
        if not has_bill_no and not has_total:
            # S465: a handwritten slip is known by what is NOT on it -- no bill number, no amount. Its items often
            # read as garble ("Bandye" for bandage), so the rule no longer waits for the items to be empty.
            return dict(kind="sub", value="procedure", label=SUB["procedure"],
                        why="the supplier, and no bill number or amount on it — this supplier's handwritten "
                            "slips are procedure-room goods")
        return dict(kind="sub", value="procedure", label=SUB["procedure"],
                    why="the supplier (no item on it names a group — look at the paper before saying yes)")
    return None


def _items_text(db, bid):
    return " ; ".join(r[0] for r in db.execute(
        "SELECT item_name FROM bill_items WHERE bill_id=? ORDER BY id", (bid,)) if r[0])


def _paper(db, b):
    """One row for a page: the bill, what was read, and the suggestion."""
    items = _items_text(db, b["id"])
    read_nothing = not (b["bill_no"] or b["total_amount"] is not None or items)
    reading = (b["ocr_status"] or "") == "reading"
    s = None if reading else suggest(db, b["vendor"], items, bool(b["bill_no"]), b["total_amount"] is not None)
    if s and s["kind"] == "lane" and b["status"] == "approved":
        s = dict(kind="note", why="it looks like %s (%s), but it is already approved on the clinic lane, "
                                  "so it stays there — give it a group" % (s["label"], s["why"]))
    blank = _is_blank(b, items)
    after, head = [], None
    if _can_join(db) and not reading and _head_ok(b):
        if blank:
            head = _head_of_blank(db, b)
        else:
            after = _blanks_after(db, b)
    return dict(b=b, words=items, read_nothing=read_nothing, reading=reading, s=s,      # never a key named "items": a page would get the dict's own method
                stamp=b["stamp_no"] or ("#%d" % b["id"]), group=(b["subgroup"] or ""),
                blank=blank, after=after, after_text=_and([_stamp(x) for x in after]), head=head,
                njoined=(len(_joined(db, b["id"])) if _can_join(db) else 0),
                head_stamp=(_stamp(head) if head else ""), challans=challan_for_bill(db, b))             # S531


# ---------------------------------------------------------------------------------------------- S465: one purchase, one PDF
NEAR = 6            # how far, in scans, a page may sit from its bill


def _stamp(b):
    return b["stamp_no"] or ("#%d" % b["id"])


def _and(xs):
    xs = list(xs)
    return xs[0] if len(xs) == 1 else (", ".join(xs[:-1]) + " and " + xs[-1]) if xs else ""


def _can_join(db):
    return "page_of" in _cols(db)


def _is_blank(b, items=None):
    """Nothing was read on it: no supplier, no number, no amount, no item -- a warranty card, or one more page."""
    return not ((b["vendor"] or "").strip() or (b["bill_no"] or "").strip() or b["total_amount"] is not None or items)


def _head_ok(b):
    """May other papers be joined INTO this one? Never a pharmacy scan, a rejected paper, a duplicate or a page."""
    return (b["status"] in ("draft", "approved", "captured") and (b["lane"] or "clinic") != "pharmacy"
            and not b["dup_of"] and not b["page_of"])


def _page_ok(db, b, head):
    """May this paper become a page of that one?"""
    if b["id"] == head["id"] or b["status"] not in ("draft", "captured") or (b["lane"] or "clinic") == "pharmacy":
        return False
    if b["dup_of"] or b["page_of"]:
        return False
    return db.execute("SELECT 1 FROM bills WHERE page_of=? LIMIT 1", (b["id"],)).fetchone() is None


def _blanks_after(db, head):
    """The unbroken run of blank scans right after this paper -- B-0106 and B-0107 after B-0105's bill."""
    out = []
    for b in db.execute("SELECT b.* FROM bills b WHERE b.id>? AND b.id<=? AND b.status<>'rejected' ORDER BY b.id",
                        (head["id"], head["id"] + NEAR)):
        if not (_page_ok(db, b, head) and _is_blank(b, _items_text(db, b["id"])) and (b["ocr_status"] or "") != "reading"):
            break
        out.append(b)
    return out


def _head_of_blank(db, blank):
    """For a blank scan: the paper it was scanned right after, when only blank scans lie between them."""
    for b in db.execute("SELECT b.* FROM bills b WHERE b.id<? AND b.id>=? AND b.status<>'rejected' ORDER BY b.id DESC",
                        (blank["id"], blank["id"] - NEAR)):
        if _is_blank(b, _items_text(db, b["id"])):
            continue
        return b if (_head_ok(b) and _page_ok(db, blank, b)) else None
    return None


def _joined(db, head_id):
    return db.execute("SELECT id, stamp_no FROM bills WHERE page_of=? ORDER BY id", (head_id,)).fetchall()


def _last_batch(db, head_id):
    r = db.execute("SELECT batch FROM d664_join WHERE head_id=? AND undone_at IS NULL ORDER BY id DESC LIMIT 1",
                   (head_id,)).fetchone()
    return db.execute("SELECT * FROM d664_join WHERE batch=? ORDER BY id", (r[0],)).fetchall() if r else []


def _undo_text(db, head_id):
    """What 'Undo the last join' would take back: the papers of the last tap, by number."""
    rows = _last_batch(db, head_id)
    if not rows:
        return ""
    st = []
    for r in rows:
        b = db.execute("SELECT id, stamp_no FROM bills WHERE id=?", (r["page_id"],)).fetchone()
        if b:
            st.append(_stamp(b))
    return _and(st)


def _who():
    try:
        return g.user["display_name"] or g.user["username"]
    except Exception:                                                # noqa: BLE001
        return ""


def join_pages(db, head, pages, who):
    """S551: the join itself -- shared by the papers page's Join (join_page) and the sorting desk. Exactly the loop join_page
    ran: each page that may become a page (_page_ok: never an approved paper) is merged into the head's PDF by S441 (a NEW
    file; the originals stay), recorded in d664_join, marked a page and audited; a challan becomes 'joined'. No commit and
    no flash: the caller commits once. Returns (the pages joined, the stamps left out of the one PDF)."""
    pages = [pg for pg in pages if _page_ok(db, pg, head)]
    if not pages:
        return [], []
    bid = head["id"]
    batch, now = secrets.token_hex(6), AR._now_ist()
    cur, total_before, copied, loose = head["source_stored"], head["total_amount"], False, []
    for pg in pages:
        merged = None
        if AR.S441 is not None and cur and pg["source_stored"]:
            try:
                merged = AR.S441._merge_pdf(AR.UPLOAD_DIR, {"source_stored": cur}, {"source_stored": pg["source_stored"]})
            except Exception:                                    # noqa: BLE001
                merged = None
        copy = (not copied and total_before is None and pg["total_amount"] is not None)
        db.execute("INSERT INTO d664_join(batch, head_id, page_id, at, who, head_before, head_after, merged, "
                   "head_total_before, total_copied, page_status, page_reject_reason, page_approved_by, page_approved_at) "
                   "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                   (batch, bid, pg["id"], now, who, cur, merged or cur, 1 if merged else 0, total_before,
                    1 if copy else 0, pg["status"], pg["reject_reason"], pg["approved_by"], pg["approved_at"]))
        if merged:
            db.execute("UPDATE bills SET source_stored=? WHERE id=?", (merged, bid))
            cur = merged
        else:
            loose.append(_stamp(pg))
        if copy:                                                 # the total often sits on the last page
            db.execute("UPDATE bills SET total_amount=? WHERE id=?", (pg["total_amount"], bid))
            copied = True
        db.execute("UPDATE bills SET status='rejected', page_of=?, reject_reason=?, approved_by=?, approved_at=? WHERE id=?",
                   (bid, "joined into %s" % _stamp(head), who, now, pg["id"]))
        AR._audit_bill(db, pg["id"], "d664_joined_into", {"to": bid, "to_stamp": head["stamp_no"], "merged": bool(merged)})
        _challan_mark_joined(db, pg, head)                                                          # S531
    AR._audit_bill(db, bid, "d664_join", {"pages": [_stamp(x) for x in pages], "after": cur, "batch": batch})
    return pages, loose


def join_page(bid):
    db = AR.get_db()
    head = db.execute("SELECT b.* FROM bills b WHERE b.id=?", (bid,)).fetchone()
    if not head:
        abort(404)
    back = _back("d664_papers")
    here = url_for("d664_paper", bid=bid, back=back)
    if not _can_join(db) or not _head_ok(head):
        flash("%s cannot take pages: it is a pharmacy scan, a rejected paper, a duplicate or itself a page." % _stamp(head))
        return redirect(here)
    if request.method == "POST":
        ids = []
        for x in request.form.getlist("page"):
            if str(x).isdigit() and int(x) not in ids:
                ids.append(int(x))
        also = re.sub(r"\s+", "", request.form.get("also") or "").upper()
        if also:
            if also.isdigit():
                also = "B-%04d" % int(also)
            r = db.execute("SELECT id FROM bills WHERE upper(stamp_no)=?", (also,)).fetchone()
            if not r:
                flash("There is no paper numbered %s." % also)
                return redirect(url_for("d664_join", bid=bid, back=back))
            if r[0] not in ids:
                ids.append(r[0])
        err = _s566_door(db, [bid] + ids)                            # S566 item 2: the head, every page and the 'also' paper
        if err:
            flash(err)
            return redirect(url_for("d664_join", bid=bid, back=back))
        pages, refused = [], []
        for i in sorted(ids):
            b = db.execute("SELECT b.* FROM bills b WHERE b.id=?", (i,)).fetchone()
            if b and _page_ok(db, b, head):
                pages.append(b)
            elif b:
                refused.append(_stamp(b))
        if refused:
            flash("%s cannot be joined (a pharmacy scan, an approved or rejected paper, a duplicate, or already joined)."
                  % _and(refused))
        if not pages:
            if not refused:
                flash("Tick at least one paper, or type its number, then press Join.")
            return redirect(url_for("d664_join", bid=bid, back=back))
        _joined_now, loose = join_pages(db, head, pages, _who())                                   # S551: the shared join
        db.commit()
        msg = "%s %s joined into %s." % (_and([_stamp(x) for x in pages]), "is" if len(pages) == 1 else "are", _stamp(head))
        if loose and len(loose) == len(pages):
            msg += " %s linked to it, but could not be put into one PDF (a photo, not a PDF, or the PDF tool did not answer)." % (
                "It is" if len(pages) == 1 else "They are")
        elif loose:
            msg += " One PDF now — except %s, linked to it but not in the file (a photo, not a PDF)." % _and(loose)
        else:
            msg += " One PDF now."
        flash(msg)
        return redirect(here)
    tick = {int(x) for x in request.args.getlist("tick") if str(x).isdigit()}
    tick |= {b["id"] for b in _blanks_after(db, head)}
    cands = []
    for b in db.execute("SELECT b.* FROM bills b WHERE b.id BETWEEN ? AND ? AND b.status<>'rejected' ORDER BY b.id",
                        (bid - NEAR, bid + NEAR)):
        if _page_ok(db, b, head):
            it = _items_text(db, b["id"])
            blank = _is_blank(b, it)
            of = _head_of_blank(db, b) if blank else None
            # "mine": ticked, or a blank scan that follows THIS paper. Everything else waits behind a fold, so a
            # neighbour's own bill is never one stray tap away from being swallowed.
            mine = (b["id"] in tick) or (blank and of is not None and of["id"] == bid)
            cands.append(dict(b=b, stamp=_stamp(b), blank=blank, words=it, ticked=(b["id"] in tick), mine=mine,
                              of=(_stamp(of) if (of is not None and of["id"] != bid) else "")))
    nmine = len([c for c in cands if c["mine"]])
    return AR.page(JOIN_TPL, head=head, hstamp=_stamp(head), cands=cands, nmine=nmine, nother=len(cands) - nmine,
                   joined=_joined(db, bid),
                   can_undo=bool(_last_batch(db, bid)), inr=_inr, back=back, here=here,
                   flow=AR._flow("Join into " + _stamp(head), here))


def unjoin(bid):
    db = AR.get_db()
    head = db.execute("SELECT b.* FROM bills b WHERE b.id=?", (bid,)).fetchone()
    if not head:
        abort(404)
    back = _back("d664_papers")
    here = url_for("d664_paper", bid=bid, back=back)
    err = _s566_door(db, [bid])                                      # S566 item 2: the head
    if err:
        flash(err)
        return redirect(here)
    rows = _last_batch(db, bid)
    if not rows:
        flash("There is no join of %s to undo." % _stamp(head))
        return redirect(here)
    if (head["source_stored"] or "") != (rows[-1]["head_after"] or ""):
        flash("%s's file has changed since that join, so it cannot be undone from here." % _stamp(head))
        return redirect(here)
    who, now = _who(), AR._now_ist()
    db.execute("UPDATE bills SET source_stored=? WHERE id=?", (rows[0]["head_before"], bid))
    if any(r["total_copied"] for r in rows):
        db.execute("UPDATE bills SET total_amount=? WHERE id=?", (rows[0]["head_total_before"], bid))
    back_stamps = []
    for r in rows:
        pg = db.execute("SELECT b.* FROM bills b WHERE b.id=?", (r["page_id"],)).fetchone()
        if pg and pg["page_of"] == bid and pg["status"] == "rejected":
            db.execute("UPDATE bills SET status=?, page_of=NULL, reject_reason=?, approved_by=?, approved_at=? WHERE id=?",
                       (r["page_status"], r["page_reject_reason"], r["page_approved_by"], r["page_approved_at"], pg["id"]))
            AR._audit_bill(db, pg["id"], "d664_unjoined", {"from": bid, "from_stamp": head["stamp_no"]})
            _challan_mark_unjoined(db, pg["id"])                                                        # S531
            back_stamps.append(_stamp(pg))
        db.execute("UPDATE d664_join SET undone_at=?, undone_by=? WHERE id=?", (now, who, r["id"]))
    AR._audit_bill(db, bid, "d664_unjoin", {"pages": back_stamps, "file": rows[0]["head_before"], "batch": rows[0]["batch"]})
    db.commit()
    flash("Undone: %s %s on %s own again, and %s has its own file back."
          % (_and(back_stamps) or "the pages", "is" if len(back_stamps) == 1 else "are",
             "its" if len(back_stamps) == 1 else "their", _stamp(head)))
    return redirect(here)


def _inr(x):
    """12,34,567.00 -- the Indian grouping, as the owner reads money."""
    if x is None:
        return "—"
    neg = x < 0
    whole, frac = ("%.2f" % abs(x)).split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        whole = ",".join(parts + [tail])
    return ("-" if neg else "") + "₹" + whole + "." + frac


# ---------------------------------------------------------------------------------------------- for the app's own pages
def group_label(b):
    """For the bill page: the group's words, or '' when none is set. Never raises."""
    try:
        return SUB.get((b["subgroup"] or "") if "subgroup" in b.keys() else "", "")
    except Exception:                                                # noqa: BLE001
        return ""


def to_sort_count():
    """For the Purchases page: how many clinic papers have no group yet. Never raises."""
    try:
        db = AR.get_db()
        return db.execute("SELECT COUNT(*) FROM bills b WHERE " + _live_sort(db) + " AND COALESCE(b.subgroup,'')=''"
                          ).fetchone()[0]
    except Exception:                                                # noqa: BLE001
        return 0


# ---------------------------------------------------------------------------------------------- the pages
CSS = """<style>
.d6{max-width:640px;margin:0 auto}
.d6 .lead{color:#5a6b7b;font-size:14px;margin:0 0 12px}
.d6 .muted{color:#5a6b7b}
.d6card{background:#fff;border:1px solid #d5dce8;border-radius:12px;padding:14px;margin:0 0 14px;box-shadow:0 1px 3px rgba(20,40,70,.06)}
.d6top{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.d6top b{font-size:16px}
.d6row{display:flex;gap:12px;align-items:flex-start}
.d6row img{width:64px;height:84px;object-fit:cover;border-radius:6px;background:#dfe6f1;flex:none}
.d6say{background:#eef4ff;border-radius:8px;padding:10px;font-size:14px;margin:10px 0}
.d6say.other{background:#fff4e0;color:#5b3a06}
.d6say.none{background:#f2f5f9;color:#5a6b7b}
.d6btns{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.d6btns form{display:inline;margin:0}
.d6b{min-height:44px;padding:0 14px;border-radius:8px;font-size:15px;font-weight:600;font-family:inherit;display:inline-flex;align-items:center;text-decoration:none;cursor:pointer;box-sizing:border-box}
.d6b.yes{background:#3a5a78;color:#fff;border:0}
.d6b.alt{background:#fff;color:#1f3864;border:1px solid #1f3864}
.d6b.skip{background:#fff;color:#5a6b7b;border:1px solid #b7c2d4}
.d6opt{display:block;width:100%;max-width:none;text-align:left;min-height:52px;padding:8px 14px;margin:0 0 8px;border:1px solid #b7c2d4;border-radius:10px;background:#fff;color:#2d3742;font-size:15px;font-weight:600;font-family:inherit;cursor:pointer;box-sizing:border-box}
.d6opt.on{border:2px solid #3a5a78;background:#eef4ff}
.d6opt small{display:block;font-weight:400;color:#5a6b7b;font-size:13px}
.d6x summary{list-style:none}.d6x summary::-webkit-details-marker{display:none}
.d6x[open] summary{margin-bottom:6px}
.d6x .in{padding:0 0 4px 16px;display:flex;gap:8px;flex-wrap:wrap}
.d6t{border-radius:0}.d6t td,.d6t th{font-size:14px;border-left:0;border-right:0}.d6t tr:first-child td{border-top:0}.d6t tr:last-child td{border-bottom:0}
.d6line{display:flex;gap:10px;align-items:flex-start;padding:10px 0;border-top:1px solid #eef1f5}
.d6mini{display:inline-flex;align-items:center;min-height:36px;padding:0 10px;margin-top:4px;border:1px solid #b7c2d4;border-radius:8px;font-size:14px;text-decoration:none}
.nw{white-space:nowrap}
.d6pick{display:flex;gap:12px;align-items:center;min-height:72px;border-top:1px solid #e3e8f0;padding:10px 0 0;margin:10px 0 0;font-size:inherit;color:inherit}
.d6pick input{width:28px;height:28px;flex:none;margin:0}
.d6radio{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 14px;margin:0;border:1px solid #b7c2d4;border-radius:8px;background:#fff;font-size:15px;font-weight:600;color:#2d3742;cursor:pointer}
.d6radio input{width:20px;height:20px;margin:0;flex:none}
.d6x>summary.d6opt{position:relative;padding-right:40px}
.d6x>summary.d6opt::after{content:"▾";position:absolute;right:16px;top:50%;transform:translateY(-50%);color:#5b6b7f;font-size:18px}
.d6x[open]>summary.d6opt::after{content:"▴"}
.d6pick img{width:56px;height:72px;object-fit:cover;border-radius:6px;background:#dfe6f1;flex:none}
.d6t td.r,.d6t th.r{text-align:right;white-space:nowrap}
.d6t tr.sub td{color:#5a6b7b;padding-left:26px}
.d6nav{display:flex;justify-content:space-between;align-items:center;gap:8px;margin:0 0 10px}
</style>"""

PAPERS_TPL = CSS + """<div class=d6><h2>Papers to sort{% if total %} <span class="badge amber">{{total}} paper{{'' if total==1 else 's'}}</span>{% endif %}</h2>
<p class=lead>For you or Shavez. Staff are asked nothing new when they scan. One tap sorts a paper and accepts it.
{% if s551_month_href is not defined %} &nbsp;<a href="{{url_for('d664_month')}}">This month by group →</a> &nbsp;<a href="{{url_for('d664_challans')}}">Bills awaited{% if nch %} ({{nch}}){% endif %} →</a>{% endif %}</p>
{% if s551_month_href is defined %}<p class=lead><a href="{{url_for('s551_desk')}}"><b>Sorting desk →</b></a> &nbsp;<a href="{{url_for('s551_month')}}">The month →</a> &nbsp;<a href="{{url_for('s551_awaited')}}">Bills awaited by supplier →</a> &nbsp;<a href="{{url_for('s551_implants')}}">Implant stock ledger →</a></p>{% endif %}
{% if stand %}<details class="d6x d6card" style="padding:10px 14px"><summary class=d6opt style="margin:0;border:0;padding:4px 36px 4px 0">Where each paper stands — {{stand.label}}<small>{{stand.total}} scan{{'' if stand.total==1 else 's'}} this month · {{stand.waiting}} waiting</small></summary>
<table class=d6t style="margin-top:8px">{% for r in stand.rows %}<tr><td>{% if r.href %}<a href="{{r.href}}" style="text-decoration:none"><b>{{r.name}}</b></a>{% else %}<b>{{r.name}}</b>{% endif %}<br><span class=muted style="font-size:13px">{{r.text}}</span></td><td class=r>{{r.n}}</td></tr>{% endfor %}</table>
<p class=muted style="font-size:13px;margin:8px 0 2px">Pharmacy scans are handed to the Sanjeevni side, which pairs each with its Marg bill; lab scans and personal expenses go into the accountants' pack. A paper counts in the month set on its bill, else its bill date, else the month it was scanned; from 22-Oct-2026 a bill dated in an earlier month than its scan counts in its own month.</p></details>{% endif %}
{% if pe %}<details class="d6x d6card" style="padding:10px 14px"><summary class=d6opt style="margin:0;border:0;padding:4px 36px 4px 0">Personal expenses<small>Dr MK {{pe.mk_n}} · Dr Bhawna {{pe.bh_n}} — you and Shavez only</small></summary>
{% for lab, rows in (('Dr MK', pe.mk), ('Dr Bhawna', pe.bh)) %}<div style="margin:10px 0 4px;font-weight:700;color:#3a5a78">{{lab}}</div>
{% if rows %}<table class=d6t>{% for r in rows %}<tr><td><a href="{{url_for('d664_paper',bid=r.id)}}" style="text-decoration:none"><b>{{r.stamp}}</b></a> · {{r.vendor or 'supplier not read'}}<br><span class=muted style="font-size:13px">{{r.warr}}</span></td><td class=r>{{inr(r.amt) if r.amt is not none else ''}}</td></tr>{% endfor %}</table>{% else %}<p class=muted style="margin:0">None yet.</p>{% endif %}{% endfor %}
<p class=muted style="font-size:13px;margin:8px 0 2px">A paper with no name chosen counts under Dr MK. Open a paper to set whose it is, its warranty, or to move it.</p></details>{% endif %}
{% for p in papers %}<div class=d6card>
<div class=d6row><a href="{{s559_href(p.b) if s559_href is defined else url_for('bill_view',bid=p.b['id'])}}">{% if p.b['source_stored'] %}<img loading=lazy alt="the scanned paper" src="{{url_for('bill_thumb',bid=p.b['id'])}}">{% endif %}</a>
<div style="flex:1;min-width:0"><div class=d6top><b><a href="{{s559_href(p.b) if s559_href is defined else url_for('bill_view',bid=p.b['id'])}}" style="text-decoration:none">{{p.stamp}}</a> · {{p.b['vendor'] or ('a document — not a bill' if p.b['lane']=='other_doc' else 'supplier not read')}}</b>
<span>{% if p.b['total_amount'] is not none %}<b>{{inr(p.b['total_amount'])}}</b>{% else %}<span class=muted>amount not read</span>{% endif %}</span></div>
<div class=muted style="font-size:13px">{% if p.reading %}still being read — a suggestion follows in a minute{% elif p.read_nothing %}No bill number, amount or item could be read.{% else %}{% if p.b['bill_date'] %}Bill dated {{p.b['bill_date']}}{% else %}no date read{% endif %}{% if p.b['bill_no'] %} · no. {{p.b['bill_no']}}{% endif %}{% if p.words %} · {{p.words[:90]}}{% endif %}{% endif %}{% if p.njoined %} · <b class=nw>{{p.njoined}} page{{'' if p.njoined==1 else 's'}} joined</b>{% endif %}</div></div></div>
{% if p.s and p.s.kind=='sub' %}<div class=d6say>Looks like <b>{{'Clinic consumables · ' if p.s.value in cons else ''}}{{p.s.label}}</b> — from {{p.s.why}}.{% if p.s.value=='xray' %} Which film?{% endif %}</div>
{% elif p.s and p.s.kind=='lane' %}<div class="d6say other">Looks like <b>{{p.s.label}}</b>, not a clinic consumable — from {{p.s.why}}.</div>
{% elif p.s %}<div class="d6say other">{{p.s.why[0]|upper}}{{p.s.why[1:]}}.</div>
{% elif p.head %}<div class="d6say other">It comes after <b>{{p.head_stamp}}</b>{% if p.head['vendor'] %} ({{p.head['vendor']}}){% endif %} in the scans — it looks like a page or a warranty card of that purchase.</div>
{% elif not p.reading %}<div class="d6say none">No suggestion — nothing on it names a group.</div>{% endif %}
{% if p.challans %}<div class="d6say other">This may be the bill for challan <b>{{p.challans[0].stamp}}</b> — {{p.challans[0].age}} day{{'' if p.challans[0].age==1 else 's'}} ago{% if p.challans|length>1 %} (and {{p.challans|length-1}} more){% endif %}. <a href="{{url_for('d664_paper',bid=p.b['id'],back=url_for('d664_papers'))}}">Open it to join.</a></div>{% endif %}
{% if p.after %}<div class="d6say other">The next {{'scan' if p.after|length==1 else (p.after|length)|string ~ ' scans'}}, <b>{{p.after_text}}</b>, {{'has' if p.after|length==1 else 'have'}} nothing read on {{'it' if p.after|length==1 else 'them'}} — {{'it looks like one more page' if p.after|length==1 else 'they look like more pages'}} of this purchase.</div>{% endif %}
<div class=d6btns>
{% if p.head %}<a class="d6b yes" href="{{url_for('d664_join',bid=p.head['id'],tick=p.b['id'],back=url_for('d664_papers'))}}">Join into {{p.head_stamp}}</a>{% endif %}
{% if p.s and p.s.kind=='sub' and p.s.value!='xray' %}<form method=post action="{{url_for('d664_set',bid=p.b['id'])}}"><input type=hidden name=back value="{{url_for('d664_papers')}}"><button class="d6b yes" name=subgroup value="{{p.s.value}}">Yes, {{p.s.label}}</button></form>
{% elif p.s and p.s.kind=='sub' %}<form method=post action="{{url_for('d664_set',bid=p.b['id'])}}"><input type=hidden name=back value="{{url_for('d664_papers')}}"><button class="d6b yes" name=subgroup value="xray_small">X-ray · small film</button> <button class="d6b yes" name=subgroup value="xray_11x14">X-ray · 11 x 14</button></form>
{% elif p.s and p.s.kind=='lane' %}<form method=post action="{{url_for('bill_lane',bid=p.b['id'])}}"><input type=hidden name=back value="{{url_for('d664_paper',bid=p.b['id'],back=url_for('d664_papers')) if p.s.value=='owner_expense' else url_for('d664_papers')}}"><button class="d6b yes" name=lane value="{{p.s.value}}">Move to {{p.s.label}}</button></form>{% endif %}
{% if p.after %}<a class="d6b alt" href="{{url_for('d664_join',bid=p.b['id'],back=url_for('d664_papers'))}}">Join {{p.after_text if p.after|length==1 else 'them'}} into this one</a>{% endif %}
<a class="d6b alt" href="{{s559_href(p.b) if (s559_href is defined and '/desk' in s559_href(p.b)) else url_for('d664_paper',bid=p.b['id'])}}">{{'Change' if (p.s and p.s.kind!='note') else 'Open it'}}</a>
<button type=button class="d6b skip" onclick="this.closest('.d6card').style.display='none'">Skip</button></div></div>
{% endfor %}
{% if not papers %}<div class=d6card><b>Nothing to sort.</b><br><span class=muted>Every clinic paper has its group.</span></div>{% endif %}
{% if more %}<p class=muted>Showing the newest {{papers|length}} of {{total}}. Sort these and the older ones follow.</p>{% endif %}
<p class=muted>Skip leaves the paper here for later. Nothing is lost by not sorting: an unsorted clinic paper still counts under Clinic consumables, not sorted.</p></div>"""

PAPER_TPL = CSS + """<div class=d6><h2>{{p.stamp}} <span class=muted>{{p.b['vendor'] or 'supplier not read'}}</span></h2>
<p class=lead>Lane: {{lanes[p.b['lane'] or 'clinic'][0]}}{% if p.b['total_amount'] is not none %} · {{inr(p.b['total_amount'])}}{% endif %}{% if p.b['bill_date'] %} · {{p.b['bill_date']}}{% endif %}
 · <a href="{{url_for('bill_view',bid=p.b['id'])}}" class=nw>{{'open the scan' if p.blank else 'open the bill'}}</a></p>
{% if p.b['source_stored'] %}<a href="{{url_for('bill_file',bid=p.b['id'])}}"><img alt="the scanned paper" src="{{url_for('bill_thumb',bid=p.b['id'])}}" style="display:block;max-width:100%;max-height:260px;margin:0 auto 14px;border-radius:10px;background:#dfe6f1"></a>{% endif %}
{% if p.head and not p.b['page_of'] %}<div class=d6card><b style="font-size:16px">A page of another purchase?</b>
<p style="margin:6px 0 10px">It comes after <b>{{p.head_stamp}}</b>{% if p.head['vendor'] %} ({{p.head['vendor']}}){% endif %} in the scans, and nothing could be read on it — it looks like a page or a warranty card of that purchase.</p>
<div class=d6btns><a class="d6b yes" href="{{url_for('d664_join',bid=p.head['id'],tick=p.b['id'],back=back)}}">Join into {{p.head_stamp}}</a></div></div>{% endif %}
{% if on_sort %}<div class=d6card>
{% if auto_note %}<div class=d6say>{{auto_note}}</div>{% endif %}
{% if p.s and p.s.kind!='sub' %}<div class="d6say other">{% if p.s.kind=='lane' %}Looks like <b>{{p.s.label}}</b>, not a clinic consumable — from {{p.s.why}}.{% else %}{{p.s.why[0]|upper}}{{p.s.why[1:]}}.{% endif %}</div>{% endif %}
{% if p.s and p.s.kind=='lane' %}<form method=post action="{{url_for('bill_lane',bid=p.b['id'])}}" class=d6btns style="display:flex;margin:0 0 12px"><input type=hidden name=back value="{{url_for('d664_paper',bid=p.b['id'],back=back) if p.s.value=='owner_expense' else back}}"><button class="d6b yes" name=lane value="{{p.s.value}}">Move to {{p.s.label}}</button></form>{% endif %}
<b style="font-size:16px">{{'If it is ours after all, which section?' if (p.s and p.s.kind=='lane') else 'Which section?'}}</b>
<p class=muted style="font-size:13px;margin:4px 0 10px">One tap saves it{% if accepts %} and accepts the paper{% endif %}. Optional — leave it and the paper waits here{% if on_clinic %} under Clinic consumables, not sorted{% endif %}.</p>
<form method=post action="{{url_for('d664_set',bid=p.b['id'])}}"><input type=hidden name=back value="{{back}}">
{% if on_clinic %}<details class=d6x {{'open' if (cur in cons or sug in cons or (not cur and sug not in secs))}}><summary class="d6opt {{'on' if cur in cons}}">Clinic consumables{% if sug in cons %} <span style="font-weight:400">— suggested</span>{% endif %}<small>then one tap: Procedure room · X-ray films · Others · Stationery &amp; packaging</small></summary>
<div class=in style="display:block;padding-left:12px">
<button class="d6opt {{'on' if cur=='procedure'}}" name=subgroup value=procedure>Procedure room{% if sug=='procedure' %} <span style="font-weight:400">— suggested</span>{% endif %}<small>fibre cast, roller bandage, cotton, tape, betadine</small></button>
<details class=d6x {{'open' if (cur.startswith('xray') or sug.startswith('xray'))}}><summary class="d6opt {{'on' if cur.startswith('xray')}}">X-ray films{% if sug.startswith('xray') %} <span style="font-weight:400">— suggested</span>{% endif %}<small>then one more tap: small film or 11 x 14</small></summary>
<div class=in><button class="d6b {{'yes' if cur=='xray_small' else 'alt'}}" name=subgroup value=xray_small>Small film</button>
<button class="d6b {{'yes' if cur=='xray_11x14' else 'alt'}}" name=subgroup value=xray_11x14>11 x 14</button>
<button class="d6b {{'yes' if cur=='xray' else 'skip'}}" name=subgroup value=xray>size not known</button></div></details>
<button class="d6opt {{'on' if cur=='others'}}" name=subgroup value=others>Others{% if sug=='others' %} <span style="font-weight:400">— suggested</span>{% endif %}<small>the rest</small></button>
<button class="d6opt {{'on' if cur=='stationery'}}" name=subgroup value=stationery>Stationery &amp; packaging{% if sug=='stationery' %} <span style="font-weight:400">— suggested</span>{% endif %}<small>printed stationery, A4, registers, carry bags</small></button>
</div></details>{% endif %}
{% for k, nm, hint in sections %}{% if k!='personal' or owner %}<button class="d6opt {{'on' if cur==k}}" name=subgroup value="{{k}}">{{nm}}{% if sug==k %} <span style="font-weight:400">— suggested</span>{% endif %}<small>{{hint}}</small></button>{% endif %}{% endfor %}
{% if cur %}<button class="d6b skip" name=subgroup value="">Clear it</button>{% endif %}
<a class="d6b skip" href="{{back}}">{{'Done' if cur else 'Skip for now'}}</a></form>
{% if cur=='construction' %}<p class=muted style="font-size:13px;margin:10px 0 0">Construction work is counted on its own. Whether it is a clinic expense or an MK expense is not decided by the system.</p>{% endif %}</div>
{% elif p.b['page_of'] %}<div class=d6card><b>This paper is a page of another paper.</b><br>It was joined into <a href="{{url_for('d664_paper',bid=p.b['page_of'])}}"><b>{{of_stamp or 'its bill'}}</b></a>. To make it a paper of its own again, open {{of_stamp or 'that bill'}} and press “Undo the last join” (joins are undone latest first).</div>
{% else %}<div class=d6card><b>This paper takes no section.</b><br><span class=muted>Sections belong to papers on the Clinic, Other-document and Personal expense lanes; a pharmacy or lab scan is kept by its own side.</span></div>{% endif %}
{% if on_expense %}<div class=d6card><b style="font-size:16px">Personal expense — whose?</b>
<form method=post action="{{url_for('d664_pe_who',bid=p.b['id'])}}" class=d6btns style="display:flex;margin-top:10px"><input type=hidden name=back value="{{back}}">
<button class="d6b {{'yes' if pe_who!='bhawna' else 'alt'}}" name=who value=mk>Dr MK</button>
<button class="d6b {{'yes' if pe_who=='bhawna' else 'alt'}}" name=who value=bhawna>Dr Bhawna</button></form>
<p class=muted style="font-size:13px;margin:8px 0 0">Nothing chosen counts as Dr MK.</p></div>{% endif %}
{% if on_expense %}<div class=d6card><b style="font-size:16px">Keep the warranty</b>
<p class=muted style="font-size:13px;margin:4px 0 10px">Optional. Type the date from the warranty card.</p>
{% if w %}<div class=d6say><b>{{w['what']}}</b> — warranty till <b class=nw>{{dmy(w['till'])}}</b>. {{wtext.replace('-', nbh)}}</div>{% endif %}
<form method=post action="{{url_for('d664_warranty',bid=p.b['id'])}}"><input type=hidden name=back value="{{back}}">
<label for=w_what>What it is</label>
<input id=w_what name=what maxlength=80 value="{{w['what'] if w else guess}}" placeholder="for example Inverter battery" autocomplete=off>
<label for=w_till style="margin-top:10px">Warranty till</label>
<input id=w_till name=till type=date value="{{w['till'] if w else ''}}" style="max-width:220px">
<div style="margin:12px 0 6px;font-size:14px;font-weight:600;color:#3a5a78">Remind me</div>
<div class=d6btns>{% for d, l in remind %}<label class=d6radio><input type=radio name=remind value="{{d}}" {{'checked' if rd==d}}> {{l}}</label>{% endfor %}</div>
<div class=d6btns style="margin-top:14px"><button class="d6b yes">{{'Save the change' if w else 'Save'}}</button>
{% if w %}<button class="d6b alt" name=remove value=1>Remove the warranty</button>{% endif %}</div></form>
<p class=muted style="font-size:13px;margin:12px 0 0">The reminder shows on <a href="{{url_for('renewals')}}">Renewals &amp; warranties</a>, to you only. A personal expense is shown to you and Shavez only: it is kept apart from the clinic's consumables and from the pharmacy, and nothing about it is sent on WhatsApp.</p></div>{% endif %}
{{challan_html}}
{% if can_join and (joined or not p.head) %}<div class=d6card><b style="font-size:16px">One purchase, one PDF</b>
{% if joined %}<p style="margin:6px 0">Joined into this paper: {% for j in joined %}<a href="{{url_for('bill_view',bid=j['id'])}}">{{j['stamp_no'] or ('#'~j['id'])}}</a>{{', ' if not loop.last}}{% endfor %}.</p>{% endif %}
<p class=muted style="font-size:13px;margin:4px 0 10px">A warranty card or another page that was scanned separately can be joined into this paper.</p>
<div class=d6btns><a class="d6b alt" href="{{url_for('d664_join',bid=p.b['id'],back=back)}}">{{'Join more pages' if joined else (('Join ' ~ p.after_text ~ ' into this paper') if p.after else 'Join pages into this paper')}}</a>
{% if can_undo %}<form method=post action="{{url_for('d664_unjoin',bid=p.b['id'])}}"><input type=hidden name=back value="{{back}}"><button class="d6b alt">Undo the last join{% if undo_text %} ({{undo_text}}){% endif %}</button></form>{% endif %}</div></div>{% endif %}
{% if p.b['status']!='rejected' %}<div class=d6card><b>{{'Not a clinic consumable?' if on_clinic else 'On the wrong lane?'}}</b>
<p class=muted style="font-size:13px;margin:4px 0 10px">Move it to its own lane{% if p.b['status']=='approved' %} — but this bill is approved, and an approved bill stays on the clinic lane{% endif %}.</p>
<form method=post action="{{url_for('bill_lane',bid=p.b['id'])}}" class=d6btns style="display:flex"><input type=hidden name=back value="{{back}}">
{% for k in lane_order %}{% if k!=(p.b['lane'] or 'clinic') %}<button class="d6b alt" name=lane value="{{k}}">{{lanes[k][0].split(' — ')[0]}}</button>{% endif %}{% endfor %}</form></div>{% endif %}
{% if on_sort %}<p class=muted>The suggestion comes from the supplier and the words read on the paper. The supplier alone never decides: Yuvika sells orthotics to the pharmacy too.</p>{% endif %}</div>"""

JOIN_TPL = CSS + """<div class=d6><h2>Join into one purchase</h2>
<p class=lead>For papers that were scanned separately. One purchase, one PDF.</p>
<form method=post action="{{url_for('d664_join',bid=head['id'])}}"><input type=hidden name=back value="{{back}}">
<div class=d6card>
<div class=d6row>{% if head['source_stored'] %}<img loading=lazy alt="the bill" src="{{url_for('bill_thumb',bid=head['id'])}}">{% endif %}
<div style="flex:1;min-width:0"><b style="font-size:16px">{{hstamp}} — the bill</b><br>
<span class=muted style="font-size:14px">{{head['vendor'] or 'supplier not read'}}{% if head['bill_date'] %} · {{head['bill_date']}}{% endif %}{% if head['total_amount'] is not none %} · {{inr(head['total_amount'])}}{% endif %}</span><br>
<b style="font-size:13px;color:#1f3864">This number stays for the whole purchase</b>{% if joined %}<br><span class=muted style="font-size:13px">already joined: {% for j in joined %}{{j['stamp_no'] or ('#'~j['id'])}}{{', ' if not loop.last}}{% endfor %}</span>{% endif %}</div></div>
{% for c in cands if c.mine %}<label class=d6pick><input type=checkbox name=page value="{{c.b['id']}}" {{'checked' if c.ticked}}>
{% if c.b['source_stored'] %}<img loading=lazy alt="scan {{c.stamp}}" src="{{url_for('bill_thumb',bid=c.b['id'])}}">{% endif %}
<span style="flex:1;min-width:0"><b style="font-size:16px">{{c.stamp}}</b><br>
<span class=muted style="font-size:14px">{% if c.blank %}no supplier, no amount — looks like a warranty card or one more page{% else %}{{c.b['vendor'] or 'supplier not read'}}{% if c.b['total_amount'] is not none %} · {{inr(c.b['total_amount'])}}{% endif %}{% if c.words %} · {{c.words[:60]}}{% endif %}{% endif %}</span></span></label>{% endfor %}
{% if not nmine %}<p class=muted style="margin:12px 0 0">No scan beside this paper looks like one of its pages.</p>{% endif %}
{% if nother %}<details class=d6x style="margin-top:12px"><summary class=d6opt>Other papers scanned near it ({{nother}})<small>open this only if a page of this purchase was read as a bill of its own</small></summary>
<div class=in style="display:block"><p style="font-size:14px;margin:0">A paper with its own supplier and amount is usually a purchase of its own. Tick one only if it is truly a page of {{hstamp}} — its amount is then no longer counted separately. A scan marked “comes after B-…” most likely belongs to that other paper.</p>
{% for c in cands if not c.mine %}<label class=d6pick><input type=checkbox name=page value="{{c.b['id']}}">
{% if c.b['source_stored'] %}<img loading=lazy alt="scan {{c.stamp}}" src="{{url_for('bill_thumb',bid=c.b['id'])}}">{% endif %}
<span style="flex:1;min-width:0"><b style="font-size:16px">{{c.stamp}}</b><br>
<span class=muted style="font-size:14px">{% if c.blank %}no supplier, no amount{% if c.of %} — comes after {{c.of}}{% endif %}{% else %}{{c.b['vendor'] or 'supplier not read'}}{% if c.b['total_amount'] is not none %} · {{inr(c.b['total_amount'])}}{% endif %}{% if c.words %} · {{c.words[:60]}}{% endif %}{% endif %}</span></span></label>{% endfor %}</div></details>{% endif %}
<label for=also style="margin-top:12px">Another paper, by its number</label>
<input id=also name=also placeholder="a number, like B-0123" autocomplete=off style="max-width:220px">
</div>
<button class="d6b yes" style="width:100%;justify-content:center;min-height:52px;font-size:16px">Join the ticked papers into {{hstamp}}</button></form>
<div class=d6card style="margin-top:14px;font-size:14px"><b style="font-size:15px">What joining does</b>
<p style="margin:6px 0">The scans become one PDF: the bill first, then the pages in the order they were scanned.</p>
<p style="margin:6px 0">The joined papers are not deleted. Each joined paper keeps its own number and shows as “a page of {{hstamp}}”, so a number written on a paper still finds the purchase.</p>
<p style="margin:6px 0">It can be undone: open {{hstamp}} and press “Undo the last join”.</p></div>
<p class=muted>This is only for papers already scanned apart. At the scanner, staff add every page of a purchase before pressing Save — the scan screen already works that way.</p>
<p><a class="d6b skip" href="{{here}}">Back without joining</a></p></div>"""

MONTH_TPL = CSS + """<div class=d6><div class=d6nav><a class="d6b alt" href="{{url_for('d664_month',ym=prev)}}">← {{label(prev)}}</a>
{% if nxt %}<a class="d6b alt" href="{{url_for('d664_month',ym=nxt)}}">{{label(nxt)}} →</a>{% else %}<span></span>{% endif %}</div>
<h2>Clinic consumables</h2>
{% if s551_month_href is defined and s551_month_href()!=url_for('d664_month') %}<p class="d6say other">Replaced by <a href="{{url_for('s551_month', ym=ym)}}">The month</a> \u2014 section by section, with Implant stock, Construction work and Clinic equipment.</p>{% endif %}
<p class=lead>What the clinic bought in <b>{{label(ym)}}</b>, by group.</p>
{% if g %}<p><a class="d6b alt" href="{{url_for('d664_month',ym=ym)}}">← All groups</a></p>
<div class=d6card><b style="font-size:16px">{{gname}}</b>
{% for b in rows %}<div class=d6line><div style="flex:1;min-width:0"><a href="{{url_for('bill_view',bid=b['id'])}}"><b>{{b['stamp_no'] or ('#'~b['id'])}}</b></a> · {{b['vendor'] or 'supplier not read'}}
<br><span class=muted style="font-size:13px"><span class=nw>{{b['bill_date'] or 'no date read'}}</span>{% if b['subgroup'] in ('xray_small','xray_11x14') %} · <span class=nw>{{sub[b['subgroup']].split(' · ')[1]}}</span>{% endif %}{% if b['status']=='draft' %} · <span class=nw>pending approval</span>{% endif %}</span></div>
<div style="text-align:right;flex:none"><b class=nw>{{inr(b['total_amount']) if b['total_amount'] is not none else 'amount not read'}}</b><br>
<a href="{{url_for('d664_paper',bid=b['id'],back=here)}}" class=d6mini>{{'sort it' if not b['subgroup'] else 'change group'}}</a></div></div>{% endfor %}
{% if not rows %}<p class=muted>No paper in this group this month.</p>{% endif %}</div>
{% else %}<div class=d6card style="padding:2px 14px"><table class=d6t>
{% for r in table %}<tr class="{{'sub' if r.sub else ''}}"><td>{% if r.key %}<a href="{{url_for('d664_month',ym=ym,g=r.key)}}" style="text-decoration:none">{% endif %}{% if not r.sub %}<b>{{r.name}}</b>{% else %}{{r.name}}{% endif %}{% if r.key %}</a>{% endif %}
{% if not r.sub %}<br><span class=muted style="font-size:13px">{{r.n}} paper{{'' if r.n==1 else 's'}}{% if r.vendors %} · {{r.vendors}}{% endif %}{% if r.noamt %} · {{r.noamt}} with no amount read{% endif %}</span>{% endif %}</td>
<td class=r>{% if not r.sub %}<b>{{inr(r.total)}}</b>{% else %}{{inr(r.total)}}{% endif %}</td></tr>{% endfor %}
<tr><td><b>All clinic consumables</b><br><span class=muted>{{alln}} paper{{'' if alln==1 else 's'}}{% if pending %} · {{pending}} still pending approval{% endif %}</span></td><td class=r><b>{{inr(alltotal)}}</b></td></tr></table></div>
{% if secs %}<div class=d6card style="padding:2px 14px"><table class=d6t>
<tr><td colspan=2 style="border-top:0"><b style="font-size:16px">Other sections</b><br><span class=muted style="font-size:13px">kept apart from Clinic consumables</span></td></tr>
{% for r in secs %}<tr><td><a href="{{url_for('d664_month',ym=ym,g=r.key)}}" style="text-decoration:none"><b>{{r.name}}</b></a><br><span class=muted style="font-size:13px">{{r.n}} paper{{'' if r.n==1 else 's'}}{% if r.vendors %} · {{r.vendors}}{% endif %}{% if r.key=='construction' %} · clinic / MK not decided{% endif %}{% if r.key=='personal' %} · you only{% endif %}</span></td>
<td class=r>{% if r.money %}<b>{{inr(r.total)}}</b>{% else %}<span class=muted>—</span>{% endif %}</td></tr>{% endfor %}</table></div>{% endif %}
{% if unsorted %}<p><a class=btn href="{{url_for('d664_papers')}}">Sort the {{unsorted}} unsorted paper{{'' if unsorted==1 else 's'}}</a></p>{% endif %}
<div class=d6card style="font-size:14px"><b style="font-size:15px">Kept apart, each in its own lane</b>
{% for k, nm, n in apart %}<div class=d6line style="padding:6px 0"><div style="flex:1">{{nm}}</div><div class=nw>{{n}} paper{{'' if n==1 else 's'}}</div></div>{% endfor %}</div>
<p class=muted>Tap a group to see its papers. A paper with no amount read counts as a paper and adds nothing to the total until its amount is typed on the bill.
 A paper counts in the month set on its bill; if none was set, the month of its bill date; if no date was read, the month it was scanned. From 22-Oct-2026 a bill dated in an earlier month than its scan counts in its own month (a person's earlier month still wins).</p>{% endif %}</div>"""


def _back(default_endpoint="d664_papers"):
    return AR._safe_from(request.values.get("back")) or url_for(default_endpoint)


def papers():
    db = AR.get_db()
    where = _live_sort(db) + " AND COALESCE(b.subgroup,'')=''"
    total = db.execute("SELECT COUNT(*) FROM bills b WHERE " + where).fetchone()[0]
    rows = db.execute("SELECT b.* FROM bills b WHERE " + where + " ORDER BY b.id DESC LIMIT ?", (PAGE_N,)).fetchall()
    return AR.page(PAPERS_TPL, papers=[_paper(db, b) for b in rows], total=total, more=(total > len(rows)),
                   inr=_inr, cons=CONSUMABLE, stand=(stand(db) if AR.is_owner() else None), nch=challans_count(db), pe=personal_expenses(db),                                       # S544
                   flow=AR._flow("Papers to sort", url_for("bills_list")))


def stand(db, today=None):
    """S530: where each paper stands this month -- the owner's one fold. Never raises (the page must not fail for it)."""
    try:
        today = today or datetime.date.today()
        ym = today.strftime("%Y-%m")
        extra = " AND b.page_of IS NULL" if "page_of" in _cols(db) else ""
        base = "FROM bills b WHERE b.status<>'rejected' AND b.dup_of IS NULL" + extra + " AND " + MONTH_OF + "=?"
        def n(sql, *a):
            return db.execute(sql, (ym,) + a).fetchone()[0]
        rows = []
        ph = n("SELECT COUNT(*) " + base + " AND b.lane='pharmacy' AND COALESCE(b.kind,'')<>'Pharmacy expense'")      # S568
        rows.append(dict(name="Pharmacy purchases \u2014 Sanjeevni", n=ph, text="handed to the Sanjeevni side; its register pairs each with its Marg bill", href=url_for("bills_list")))
        cl = n("SELECT COUNT(*) " + base + " AND COALESCE(b.lane,'clinic')='clinic'")
        cs = n("SELECT COUNT(*) " + base + " AND COALESCE(b.lane,'clinic')='clinic' AND b.subgroup IN ('procedure','xray','xray_small','xray_11x14','others','stationery')")   # S568
        cx = n("SELECT COUNT(*) " + base + " AND COALESCE(b.lane,'clinic')='clinic' AND b.subgroup IN (" + ",".join("'%s'" % k for k in APART_KEYS) + ")")
        cw = n("SELECT COUNT(*) " + base + " AND COALESCE(b.lane,'clinic')='clinic' AND COALESCE(b.subgroup,'')=''")
        oldest = db.execute("SELECT MIN(b.created_at) FROM bills b WHERE " + _live_sort(db) + " AND COALESCE(b.subgroup,'')=''").fetchone()[0]
        age = ""
        if oldest:
            try:
                age = " \u00b7 the oldest %d days" % (today - datetime.date.fromisoformat(str(oldest)[:10])).days
            except Exception:                                        # noqa: BLE001
                age = ""
        rows.append(dict(name="Clinic papers", n=cl, text="%d sorted as consumables, %d in a section, %d waiting%s" % (cs, cx, cw, age if cw else ""), href=None))
        od = n("SELECT COUNT(*) " + base + " AND b.lane='other_doc'")
        ow = n("SELECT COUNT(*) " + base + " AND b.lane='other_doc' AND COALESCE(b.subgroup,'')=''")
        rows.append(dict(name="Other documents", n=od, text="%d in a section, %d waiting" % (od - ow, ow), href=None))
        lb = n("SELECT COUNT(*) " + base + " AND b.lane='lab_purchase'")
        rows.append(dict(name="Lab purchases \u2014 NK Pathology", n=lb, text="to the accountants' pack (8.1)" if lb else "none this month \u2014 Sukhveer's duty", href=None))
        me = n("SELECT COUNT(*) " + base + " AND b.lane='owner_expense'")
        mw = 0
        try:
            mw = db.execute("SELECT COUNT(*) FROM d664_warranty w JOIN bills b ON b.id=w.bill_id WHERE " + MONTH_OF + "=?", (ym,)).fetchone()[0]
        except sqlite3.Error:
            mw = 0
        mb = n("SELECT COUNT(*) " + base + " AND b.lane='owner_expense' AND COALESCE(b.pe_who,'')='bhawna'") if "pe_who" in _cols(db) else 0
        rows.append(dict(name="Personal expenses", n=me, text="Dr MK %d \u00b7 Dr Bhawna %d; to the accountants' pack (8.2); %d with a warranty noted" % (me - mb, mb, mw), href=None))   # S544
        ch = challans_count(db)
        if ch or _has_challans(db):
            rows.append(dict(name="Challans \u2014 bills awaited", n=ch, text="goods received, bill not yet scanned" if ch else "none waiting",
                             href=url_for("s551_awaited" if "s551_awaited" in AR.app.view_functions else "d664_challans")))      # S559 item 7
        total = n("SELECT COUNT(*) " + base)
        waiting = db.execute("SELECT COUNT(*) FROM bills b WHERE " + _live_sort(db) + " AND COALESCE(b.subgroup,'')=''").fetchone()[0]
        return dict(label=AR._month_label(ym), rows=rows, total=total, waiting=waiting)
    except Exception:                                                # noqa: BLE001
        return None


def paper(bid):
    db = AR.get_db()
    b = db.execute("SELECT b.* FROM bills b WHERE b.id=?", (bid,)).fetchone()
    if not b:
        abort(404)
    p = _paper(db, b)
    w = _warranty(db, bid) if _on_expense(b) else None
    of = None
    if _can_join(db) and b["page_of"]:
        of = db.execute("SELECT id, stamp_no FROM bills WHERE id=?", (b["page_of"],)).fetchone()
    if (b["subgroup"] or "") == "personal" and not AR.is_owner():
        abort(403)                                                   # S530: a Personal paper is the owner's alone
    return AR.page(PAPER_TPL, p=p, of_stamp=(_stamp(of) if of else ""), cur=p["group"], sug=(p["s"]["value"] if (p["s"] and p["s"]["kind"] == "sub") else ""),
                   on_clinic=((b["lane"] or "clinic") == "clinic" and b["status"] != "rejected"),
                   on_sort=((b["lane"] or "clinic") in SORT_LANES and b["status"] != "rejected"),           # S530
                   sections=SECTIONS, secs=SECTION_KEYS, cons=CONSUMABLE, owner=AR.is_owner(),
                   accepts=((b["lane"] or "clinic") == "clinic" and b["status"] == "draft"),
                   challan_html=challan_card(db, b, _back()),                                           # S531
                   auto_note=auto_note(db, bid),                                                            # S532
                   on_expense=_on_expense(b), pe_who=_pe_who(b), w=w, wtext=(_remind_text(w, AR.today()) if w else ""), dmy=_dmy,
                   nbh=chr(0x2011),                                  # a date in a sentence must not break at its hyphens
                   remind=REMIND, rd=(w["remind_days"] if w else 30),
                   guess=((p["words"].split(" ; ")[0][:80]) if p["words"] else ""),
                   can_join=(_can_join(db) and _head_ok(b)), joined=_joined(db, bid) if _can_join(db) else [],
                   can_undo=bool(_last_batch(db, bid)), undo_text=_undo_text(db, bid),
                   lanes=AR.LANES, lane_order=AR.LANE_ORDER, inr=_inr, back=_back(),
                   flow=AR._flow("Clinic paper " + p["stamp"], _back()))


def set_group(bid):
    db = AR.get_db()
    b = db.execute("SELECT b.* FROM bills b WHERE b.id=?", (bid,)).fetchone()
    if not b:
        abort(404)
    to = (request.form.get("subgroup") or "").strip().lower()
    back = _back()
    stamp = b["stamp_no"] or ("#%d" % bid)
    if to and to not in SUB:
        abort(400)
    lane = b["lane"] or "clinic"
    if lane not in SORT_LANES or b["status"] == "rejected":
        flash("%s is not a live paper on the Clinic, Other-document or Dr MK expense lane \u2014 it takes no section." % stamp)
        return redirect(back)
    if (to in CONSUMABLE or to == "rm") and lane != "clinic":      # S1059: R&M is a clinic-lane group too
        flash("%s is not on the clinic lane \u2014 the consumable groups belong to clinic bills; move it there first." % stamp)
        return redirect(back)
    if (to == "personal" or (b["subgroup"] or "") == "personal") and not AR.is_owner():
        flash("Personal papers are the owner's alone.")
        return redirect(back)
    frm = b["subgroup"] or ""
    accepted = False
    if to != frm:
        db.execute("UPDATE bills SET subgroup=? WHERE id=?", (to or None, bid))
        AR._audit_bill(db, bid, "subgroup", {"from": frm, "to": to})
        if to and lane == "clinic" and b["status"] == "draft":
            accepted = _accept(db, bid, _who())                      # S530: sorted = accepted
        db.commit()
    if to:
        flash("%s is under %s.%s" % (stamp, SUB[to], " Accepted." if accepted else ""))
    else:
        flash("%s has no section now." % stamp)
    return redirect(back)


def _accept(db, bid, who):
    """S530 (D710): sorted = accepted, by the app's own approve rules -- the same-vendor-number-amount duplicate check
    (refused and said, as the approve door says it), the vendor book, the asset back-fill. Returns True when accepted."""
    b = db.execute("SELECT b.* FROM bills b WHERE b.id=?", (bid,)).fetchone()
    if not b or (b["lane"] or "clinic") != "clinic" or b["status"] != "draft":
        return False
    if "doc_kind" in b.keys() and (b["doc_kind"] or "bill") == "challan" and (b["challan_state"] or "") != "final":
        return False                                                 # S551: a challan waits for its bill; it can still be joined
    if "doc_kind" in b.keys() and (b["doc_kind"] or "") in ("receipt", "statement", "credit_note"):      # S835: nor a credit note
        return False                                                 # S560: a receipt / statement is never accepted as a bill
    try:
        exact, _near = AR._dup_by_triple(db, bid, approved_only=True)
    except Exception:                                                # noqa: BLE001
        exact = None
    if exact:
        AR._audit_bill(db, bid, "d710_not_accepted", {"same_as": exact["stamp_no"] or ("#%d" % exact["id"])})
        try:
            flash("%s is sorted but NOT accepted: the same vendor, bill number and amount are already accepted as %s. Mark it Duplicate, or correct it."
                  % (b["stamp_no"] or ("#%d" % bid), exact["stamp_no"] or ("#%d" % exact["id"])))
        except Exception:                                            # noqa: BLE001 -- outside a request (the heal at start)
            pass
        return False
    db.execute("UPDATE bills SET status='approved', approved_by=?, approved_at=? WHERE id=?", (who, AR._now_ist(), bid))
    try:
        AR.upsert_vendor(db, b["vendor"], b["vendor_phone"], b["vendor_email"])
        for r in db.execute("SELECT id FROM assets WHERE bill_id=?", (bid,)).fetchall():
            AR._backfill_asset_from_bill(db, r["id"], bid)
    except Exception:                                                # noqa: BLE001
        pass
    AR._audit_bill(db, bid, "d710_accepted", {"by": who, "group": b["subgroup"]})
    return True


def heal(db):
    """S530 (BUILD_NORM s1): the code heals the data it governs, at every start, idempotently -- a clinic draft that
    already has its group is accepted the way a tap would accept it now. Returns (accepted, held)."""
    acc = held = 0
    try:
        rows = db.execute("SELECT b.id FROM bills b WHERE COALESCE(b.lane,'clinic')='clinic' AND b.status='draft' AND b.dup_of IS NULL "
                          "AND COALESCE(b.subgroup,'')<>'' AND COALESCE(b.subgroup,'')<>'clinic_equipment' "        # S551
                          "AND (COALESCE(b.doc_kind,'bill')<>'challan' OR b.challan_state='final') "
                          "AND COALESCE(b.doc_kind,'bill') NOT IN ('receipt','statement','credit_note') ORDER BY b.id").fetchall()      # S560; S835
        for r in rows:
            if _accept(db, r[0], "system \u2014 sorted = accepted (D710)"):
                acc += 1
            else:
                held += 1
        db.commit()
    except Exception:                                                # noqa: BLE001
        pass
    return acc, held


def _ym_ok(ym):
    return bool(re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", ym or ""))


def _ym_shift(ym, k):
    y, m = int(ym[:4]), int(ym[5:7]) + k
    while m < 1:
        y, m = y - 1, m + 12
    while m > 12:
        y, m = y + 1, m - 12
    return "%04d-%02d" % (y, m)


S625_KEY = "papers.month_from_bill_date"     # S625 (F-980): the switch -- the moment the rule began (bills.created_at's form); absent / 'off' = the old rule
# S625 (F-980, the owner's ruling 22-Oct-2026: "Bill's own month"): a paper scanned from the switch-on counts in its bill's own month
# when the bill is dated in an earlier month than its scan (not more than 12 months before it) and the month on it is the scan month
# -- the intake's default; a person's earlier month still wins; papers scanned before the switch-on keep the months they had.
MONTH_OF = ("COALESCE(CASE WHEN COALESCE(b.created_at,'') >= COALESCE((SELECT s625.value FROM settings s625 WHERE s625.key='" + S625_KEY + "' "
            "AND s625.value GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]*'),'9999') "
            "AND COALESCE(b.bill_month,'') IN ('', substr(datetime(b.created_at,'+330 minutes'),1,7)) "
            "AND b.bill_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' "
            "AND substr(b.bill_date,1,7) < substr(datetime(b.created_at,'+330 minutes'),1,7) "
            "AND b.bill_date >= date(b.created_at,'+330 minutes','start of month','-12 months') THEN substr(b.bill_date,1,7) END, "
            "NULLIF(b.bill_month,''), CASE WHEN b.bill_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' THEN substr(b.bill_date,1,7) END, "
            "substr(datetime(b.created_at,'+330 minutes'),1,7), substr(b.created_at,1,7))")


def month():
    db = AR.get_db()
    today = datetime.date.today().strftime("%Y-%m")
    ym = request.args.get("ym", "")
    if not _ym_ok(ym):
        ym = today
    g_ = request.args.get("g", "")
    live = _live(db)
    rows = db.execute("SELECT b.* FROM bills b WHERE " + live + " AND " + MONTH_OF + "=? ORDER BY b.bill_date, b.id",
                      (ym,)).fetchall()
    srows = db.execute("SELECT b.* FROM bills b WHERE " + _live_sections(db) + " AND b.subgroup IN ('construction','resume','misc','personal') AND "
                       + MONTH_OF + "=? ORDER BY b.bill_date, b.id", (ym,)).fetchall()        # S530: the sections, any of their lanes
    rows = [b for b in rows if (b["subgroup"] or "") not in APART_KEYS]                        # a sectioned paper is not a consumable
    if not AR.is_owner():
        srows = [b for b in srows if (b["subgroup"] or "") != "personal"]

    def agg(pred):
        sel = [b for b in rows if pred(b["subgroup"] or "")]
        ven = []
        for b in sel:
            v = (b["vendor"] or "").strip()
            if v and v not in ven:
                ven.append(v)
        return dict(n=len(sel), total=sum(b["total_amount"] or 0 for b in sel),
                    noamt=sum(1 for b in sel if b["total_amount"] is None),
                    vendors=", ".join(ven[:3]) + (" and %d more" % (len(ven) - 3) if len(ven) > 3 else ""), rows=sel)

    if g_ in SECTION_KEYS and not (g_ == "personal" and not AR.is_owner()):                   # S530: one section's papers
        sel = [b for b in srows if (b["subgroup"] or "") == g_]
        return AR.page(MONTH_TPL, ym=ym, prev=_ym_shift(ym, -1), nxt=(_ym_shift(ym, 1) if ym < today else None),
                       label=AR._month_label, inr=_inr, g=g_, rows=sel, sub=SUB, gname=SUB[g_],
                       here=AR._here(full=True), flow=AR._flow("Papers \u2014 " + SUB[g_], url_for("bills_list")))
    if g_ in ("procedure", "xray", "others", "stationery", "unsorted"):          # S568
        a = agg((lambda s: s == "") if g_ == "unsorted" else (lambda s: GROUP_OF.get(s) == g_))
        return AR.page(MONTH_TPL, ym=ym, prev=_ym_shift(ym, -1), nxt=(_ym_shift(ym, 1) if ym < today else None),
                       label=AR._month_label, inr=_inr, g=g_, rows=a["rows"], sub=SUB,
                       gname=("Not sorted yet" if g_ == "unsorted" else dict((k, n) for k, n, _h in GROUPS)[g_]),
                       here=AR._here(full=True), flow=AR._flow("Clinic consumables", url_for("bills_list")))
    table = []
    for key, name, _hint in GROUPS:
        a = agg(lambda s, key=key: GROUP_OF.get(s) == key)
        table.append(dict(key=key, name=name, sub=False, **{k: a[k] for k in ("n", "total", "noamt", "vendors")}))
        if key == "xray":
            for sk, sn in (("xray_small", "Small film"), ("xray_11x14", "11 x 14 film"), ("xray", "size not known")):
                s2 = agg(lambda s, sk=sk: s == sk)
                if s2["n"]:
                    table.append(dict(key=None, name=sn, sub=True, n=s2["n"], total=s2["total"], noamt=0, vendors=""))
    u = agg(lambda s: s == "")
    table.append(dict(key="unsorted", name="Not sorted yet", sub=False, n=u["n"], total=u["total"], noamt=u["noamt"],
                      vendors=u["vendors"]))
    apart = []
    names = {"pharmacy": "Pharmacy purchases — Sanjeevni", "lab_purchase": "Lab purchases — NK Pathology",
             "owner_expense": "Personal expenses", "other_doc": "Other documents — not bills"}
    extra = " AND b.page_of IS NULL" if "page_of" in _cols(db) else ""
    for k in ("pharmacy", "lab_purchase", "owner_expense", "other_doc"):
        n = db.execute("SELECT COUNT(*) FROM bills b WHERE b.lane=? AND b.status<>'rejected' AND b.dup_of IS NULL"
                       + extra + " AND " + MONTH_OF + "=?", (k, ym)).fetchone()[0]
        apart.append((k, names[k], n))
    secs = []
    for k, nm, _h in SECTIONS:
        if k == "personal" and not AR.is_owner():
            continue
        sel = [b for b in srows if (b["subgroup"] or "") == k]
        if not sel:
            continue
        ven = []
        for b in sel:
            vv = (b["vendor"] or "").strip()
            if vv and vv not in ven:
                ven.append(vv)
        secs.append(dict(key=k, name=nm, n=len(sel), total=sum(b["total_amount"] or 0 for b in sel), money=(k in ("construction", "personal")),
                         vendors=", ".join(ven[:3]) + (" and %d more" % (len(ven) - 3) if len(ven) > 3 else "")))
    return AR.page(MONTH_TPL, ym=ym, prev=_ym_shift(ym, -1), nxt=(_ym_shift(ym, 1) if ym < today else None),
                   label=AR._month_label, inr=_inr, g="", table=table, alln=len(rows), secs=secs,
                   alltotal=sum(b["total_amount"] or 0 for b in rows),
                   pending=sum(1 for b in rows if b["status"] == "draft"), unsorted=u["n"], apart=apart,
                   flow=AR._flow("Clinic consumables", url_for("bills_list")))


# ---------------------------------------------------------------------------------------------- the mount
# ---------------------------------------------------------------------------------------------- S466: the warranty
def _dmy(iso):
    try:
        return datetime.date.fromisoformat(str(iso)[:10]).strftime("%d-%b-%Y")
    except Exception:                                                # noqa: BLE001
        return str(iso or "")


def _on_expense(b):
    return (b["lane"] or "clinic") == "owner_expense" and b["status"] != "rejected"


def _warranty(db, bid):
    try:
        return db.execute("SELECT * FROM d664_warranty WHERE bill_id=?", (bid,)).fetchone()
    except sqlite3.OperationalError:
        return None


def _remind_text(w, today):
    """What will happen, in the owner's words."""
    try:
        days = (datetime.date.fromisoformat(w["till"]) - today).days
    except Exception:                                                # noqa: BLE001
        return ""
    if days < 0:
        return "That date has passed, so there is nothing to remind."
    if not w["remind_days"]:
        return "No reminder; it is listed under “show all upcoming” on Renewals & warranties."
    if days <= w["remind_days"]:
        return "It is on Renewals & warranties now (%s)." % ("ends today" if days == 0 else "%d day%s left" % (days, "" if days == 1 else "s"))
    return "It will show on Renewals & warranties from %s, %d days before it ends." % (
        _dmy((datetime.date.fromisoformat(w["till"]) - datetime.timedelta(days=w["remind_days"])).isoformat()), w["remind_days"])


def warranty_label(b):
    """For the asset app's own bill page: 'Inverter battery -- till 01-Oct-2028', or '' when none is noted."""
    try:
        w = _warranty(AR.get_db(), b["id"])
        return (Markup('%s %s till <span style="white-space:nowrap">%s</span>') % (w["what"], DASH, _dmy(w["till"]))) if w else ""
    except Exception:                                                # noqa: BLE001
        return ""


def warranty_rows(db, show_all, today):
    """The Dr MK expense warranties for the Renewals page. Default: only those inside their own reminder window.
    show_all: every warranty still running, and those ended in the last ENDED_KEEP_DAYS days (marked ended)."""
    out = []
    for r in db.execute("SELECT w.*, b.vendor, b.stamp_no FROM d664_warranty w JOIN bills b ON b.id=w.bill_id "
                        "WHERE COALESCE(b.lane,'clinic')='owner_expense' AND b.status<>'rejected' ORDER BY w.till, w.bill_id"):
        try:
            days = (datetime.date.fromisoformat(r["till"]) - today).days
        except Exception:                                            # noqa: BLE001
            continue
        due = bool(r["remind_days"]) and 0 <= days <= r["remind_days"]
        if not (due or (show_all and days >= -ENDED_KEEP_DAYS)):
            continue
        out.append(dict(bid=r["bill_id"], what=r["what"], till=_dmy(r["till"]), days=days, due=due, vendor=r["vendor"] or "",
                        stamp=r["stamp_no"] or ("#%d" % r["bill_id"]), njoined=len(_joined(db, r["bill_id"])) if _can_join(db) else 0))
    return out


WARRANTY_CARD_TPL = """<div class=card><h3 style="color:#1f3864">Personal expenses — warranties <span class=muted>({{rows|length}})</span></h3>
<table><tr><th>What</th><th>Warranty till</th><th>Status</th></tr>
{% for r in rows %}<tr class="{{'amber' if r.due else ''}}">
<td><a href="{{url_for('d664_paper',bid=r.bid)}}">{{r.what}}</a><br><span class=muted>{% if r.vendor %}{{r.vendor}} · {% endif %}</span><a href="{{url_for('bill_file',bid=r.bid)}}" style="white-space:nowrap">{{r.stamp}}</a>{% if r.njoined %} <span class=muted>+ {{r.njoined}} page{{'' if r.njoined==1 else 's'}} joined</span>{% endif %}</td>
<td style="white-space:nowrap">{{r.till}}</td>
<td>{% if r.due %}<span class="badge amber" style="white-space:nowrap">{{'ends today' if r.days==0 else (r.days|string)+(' day left' if r.days==1 else ' days left')}}</span>{% elif r.days<0 %}<span class=muted>ended</span>{% else %}<span class=muted>{{r.days}} days left</span>{% endif %}</td></tr>{% endfor %}</table></div>"""


def warranty_card():
    """For the asset app's 'Renewals & warranties' page (one hook there). The OWNER only; '' when there is nothing to
    show, and '' on any error -- that page must never fail because of this card."""
    try:
        if not AR.is_owner():
            return ""
        rows = warranty_rows(AR.get_db(), bool(request.args.get("all")), AR.today())
        return Markup(render_template_string(WARRANTY_CARD_TPL, rows=rows)) if rows else ""
    except Exception:                                                # noqa: BLE001
        return ""


def set_warranty(bid):
    db = AR.get_db()
    b = db.execute("SELECT b.* FROM bills b WHERE b.id=?", (bid,)).fetchone()
    if not b:
        abort(404)
    back = _back()
    here = url_for("d664_paper", bid=bid, back=back)
    stamp = _stamp(b)
    err = _s566_door(db, [bid])                                      # S566 (R1 note 18): a Personal paper, the owner only
    if err:
        flash(err)
        return redirect(here)
    if not _on_expense(b):
        flash("%s is not a personal expense, so no warranty is kept for it. Move it there first." % stamp)
        return redirect(here)
    old = _warranty(db, bid)
    if request.form.get("remove"):
        if old:
            db.execute("DELETE FROM d664_warranty WHERE bill_id=?", (bid,))
            AR._audit_bill(db, bid, "d664_warranty_removed", {"what": old["what"], "till": old["till"], "remind_days": old["remind_days"]})
            db.commit()
            flash("The warranty of %s is removed." % stamp)
        return redirect(here)
    what = re.sub(r"\s+", " ", request.form.get("what") or "").strip()[:80]
    till = (request.form.get("till") or "").strip()
    remind = (request.form.get("remind") or "").strip()
    try:
        d = datetime.date.fromisoformat(till)
        if not (2000 <= d.year <= 2100) or len(till) != 10:
            raise ValueError
    except ValueError:
        flash("Pick the date the warranty runs till. Nothing was saved." + (" To drop the warranty, press Remove the warranty." if old else ""))
        return redirect(here)
    if not what:
        flash("Say what it is %s for example Inverter battery. Nothing was saved." % DASH)
        return redirect(here)
    if remind not in [str(k) for k, _l in REMIND]:
        flash("Choose when to be reminded. Nothing was saved.")
        return redirect(here)
    db.execute("INSERT INTO d664_warranty(bill_id, what, till, remind_days, set_by, set_at) VALUES(?,?,?,?,?,?) "
               "ON CONFLICT(bill_id) DO UPDATE SET what=excluded.what, till=excluded.till, remind_days=excluded.remind_days, "
               "set_by=excluded.set_by, set_at=excluded.set_at", (bid, what, till, int(remind), _who(), AR._now_ist()))
    AR._audit_bill(db, bid, "d664_warranty", {"what": what, "till": till, "remind_days": int(remind),
                                              "was": ({"what": old["what"], "till": old["till"], "remind_days": old["remind_days"]} if old else None)})
    db.commit()
    w = _warranty(db, bid)
    flash("Saved: %s %s warranty till %s. %s" % (what, DASH, _dmy(till), _remind_text(w, AR.today())))
    return redirect(here)


# ---------------------------------------------------------------------------------------------- S531: the challan flow (D689 item 2)
CHALLAN_AMBER_DEFAULT = 15          # days before an awaiting challan turns amber (the owner's edit on the mock-up); setting d710.challan_amber_days
CHALLAN_MATCH_DAYS = 60             # a bill is offered a challan of the same supplier within this many days
DELETED_DIR = "_deleted_challans"   # a deleted challan's own file is MOVED here, never removed (BUILD_NORM s1: mark, never delete)


def _has_challans(db):
    return "doc_kind" in _cols(db)


def _amber_days(db):
    try:
        r = db.execute("SELECT value FROM settings WHERE key='d710.challan_amber_days'").fetchone()
        return max(1, int(r[0])) if r and str(r[0]).strip().isdigit() else CHALLAN_AMBER_DEFAULT
    except sqlite3.Error:
        return CHALLAN_AMBER_DEFAULT


def _supplier_key(v):
    """A supplier's name reduced to its first two real words, lower-case, hyphens and dots joined, the rest of the
    punctuation dropped -- 'YUVIKA SURGICALS', 'Yuvika Surgicals Bareilly' and 'yuvika surgical' meet; 'M/S' and 'Pvt Ltd'
    never count as words."""
    w = [x for x in re.sub(r"[^a-z0-9 ]", " ", (v or "").lower().replace("-", "").replace(".", "")).split()
         if x not in ("the", "ms", "m", "s", "pvt", "ltd", "p", "co", "and", "&")]
    return " ".join(w[:2])


def _age_days(b, today):
    for k in ("bill_date", "created_at"):
        try:
            return (today - datetime.date.fromisoformat(str(b[k])[:10])).days
        except Exception:                                            # noqa: BLE001
            continue
    return 0


def _s563_who_sees(owner=None, alias="b"):
    """S563 (NEW1): the two filters sorting_desk.awaiting_challans has had since S551 (C2 / C4), as an SQL tail -- never a
    patient's paper, for anyone; never a Personal paper, for anyone but the owner. owner None -> the person signed in (outside a
    request: not the owner)."""
    if owner is None:
        try:
            owner = bool(AR.is_owner())
        except Exception:                                            # noqa: BLE001
            owner = False
    w = " AND COALESCE(%s.subgroup,'')<>'patient_paper'" % alias
    if not owner:
        w += " AND COALESCE(%s.subgroup,'')<>'personal'" % alias
    return w


def challans_awaiting(db, owner=None):
    """The challans waiting for their bill, newest first; pharmacy challans stay listed (the page hands them on). S563 (NEW1):
    filtered in place by _s563_who_sees -- this page is the door when the desk is off, so the desk's helper is not called."""
    if not _has_challans(db):
        return []
    return db.execute("SELECT b.* FROM bills b WHERE b.doc_kind='challan' AND COALESCE(b.challan_state,'awaiting')='awaiting' "
                      "AND b.status<>'rejected' AND b.dup_of IS NULL" + _s563_who_sees(owner) + " ORDER BY b.id DESC").fetchall()


def challan_for_bill(db, b, today=None):
    """The awaiting challans this bill may be the bill for: the same supplier, within CHALLAN_MATCH_DAYS, never the pharmacy
    lane (that side keeps its own), the amount within a tenth when both are read. A list, newest first; the person decides."""
    if not _has_challans(db) or (b["lane"] or "clinic") == "pharmacy" or (b["doc_kind"] or "") in ("challan", "receipt", "statement", "credit_note"):      # S560; S835
        return []
    key = _supplier_key(b["vendor"])
    if not key:
        return []
    today = today or datetime.date.today()
    out = []
    for c in challans_awaiting(db):
        if (c["lane"] or "clinic") == "pharmacy" or _supplier_key(c["vendor"]) != key:
            continue
        if abs(_age_days(c, today) - _age_days(b, today)) > CHALLAN_MATCH_DAYS:
            continue
        if b["total_amount"] is not None and c["total_amount"] is not None and c["total_amount"] and \
                abs(float(b["total_amount"]) - float(c["total_amount"])) > 0.10 * float(c["total_amount"]):
            continue
        out.append(dict(c=c, stamp=_stamp(c), age=_age_days(c, today), amount=c["total_amount"]))
    return out


CHALLANS_TPL = CSS + """<div class=d6><h2>Bills awaited <span class=muted>({{rows|length}})</span></h2>
{% if s551_month_href is defined and s551_month_href()!=url_for('d664_month') %}<p class="d6say other">Now by supplier: <a href="{{url_for('s551_awaited')}}">Bills awaited \u2014 challans by supplier</a>, each supplier set once to how it bills.</p>{% endif %}
<p class=lead>Every challan whose bill has not come. After {{amber}} days a line turns amber: ask the supplier for the bill.
 When the bill is scanned, its own page offers the join; a challan of the same supplier shows up there by itself.</p>
{% for r in rows %}<div class=d6card {% if r.amber %}style="background:#fff4e0"{% endif %}>
<div class=d6row><a href="{{url_for('bill_view',bid=r.b['id'])}}">{% if r.b['source_stored'] %}<img loading=lazy alt="the challan" src="{{url_for('bill_thumb',bid=r.b['id'])}}">{% endif %}</a>
<div style="flex:1;min-width:0"><div class=d6top><b><a href="{{url_for('bill_view',bid=r.b['id'])}}" style="text-decoration:none">{{r.stamp}}</a> · {{r.b['vendor'] or 'supplier not read'}}</b>
<span>{% if r.b['total_amount'] is not none %}<b>{{inr(r.b['total_amount'])}}</b>{% else %}<span class=muted>amount not read</span>{% endif %}</span></div>
<div class=muted style="font-size:13px">challan {{r.b['bill_date'] or r.b['created_at'][:10]}} · <b class=nw>{{r.age}} day{{'' if r.age==1 else 's'}}</b> · {{lanes[r.b['lane'] or 'clinic'][0].split(' — ')[0]}}{% if r.b['scanned_by'] %} · {{r.b['scanned_by']}}{% endif %}</div></div></div>
{% if (r.b['lane'] or 'clinic')=='pharmacy' %}<div class="d6say other">A pharmacy challan: handed to the Sanjeevni side; its bill is paired there.</div>
{% elif r.cands %}<div class=d6say>Scanned since, same supplier: {% for c in r.cands %}<a href="{{url_for('d664_paper',bid=c['id'],back=url_for('d664_challans'))}}"><b>{{c['stamp_no'] or ('#'~c['id'])}}</b></a>{% if c['total_amount'] is not none %} ({{inr(c['total_amount'])}}){% endif %}{{', ' if not loop.last}}{% endfor %} — open one and press Join there.</div>
{% else %}<div class="d6say none">No bill of this supplier scanned since. When it comes, scan it as a bill; its page will offer this challan.</div>{% endif %}
<div class=d6btns>
<form method=post action="{{url_for('d664_challan_close',bid=r.b['id'])}}" onsubmit="return confirm('Close {{r.stamp}} as a challan that will never get a bill?')"><input type=hidden name=back value="{{url_for('d664_challans')}}"><button class="d6b skip">Bill nahi aayega — close it</button></form>
</div></div>{% endfor %}
{% if not rows %}<div class=d6card><b>No challan is waiting for its bill.</b></div>{% endif %}
{% if closed %}<details class=d6x style="margin-top:14px"><summary class=d6opt>Closed and deleted challans ({{closed|length}})<small>kept as a record; their numbers stay</small></summary>
<div class=in style="display:block">{% for c in closed %}<div class=d6line><div style="flex:1"><a href="{{url_for('bill_view',bid=c['id'])}}"><b>{{c['stamp_no'] or ('#'~c['id'])}}</b></a> · {{c['vendor'] or 'supplier not read'}}<br><span class=muted style="font-size:13px">{{c['challan_state']}}{% if c['challan_of'] %} · joined into <a href="{{url_for('d664_paper',bid=c['challan_of'])}}">the bill</a>{% endif %}</span></div></div>{% endfor %}</div></details>{% endif %}
<p class=muted>A challan is scanned by reception with one tap, CHALLAN HAI?, before Save. It is never counted as a purchase: the bill is.</p></div>"""


def challans_page():
    db = AR.get_db()
    today = datetime.date.today()
    amber = _amber_days(db)
    sees = _s563_who_sees()                                          # S563 (NEW1)
    rows = []
    for c in challans_awaiting(db):
        cands = []
        key = _supplier_key(c["vendor"])
        if key and (c["lane"] or "clinic") != "pharmacy":
            for b in db.execute("SELECT b.* FROM bills b WHERE b.id>? AND b.status<>'rejected' AND b.dup_of IS NULL AND COALESCE(b.doc_kind,'bill')<>'challan' "
                                "AND COALESCE(b.lane,'clinic')<>'pharmacy'" + sees + " ORDER BY b.id DESC LIMIT 400", (c["id"],)):
                if _supplier_key(b["vendor"]) == key:
                    cands.append(b)
        age = _age_days(c, today)
        rows.append(dict(b=c, stamp=_stamp(c), age=age, amber=(age >= amber), cands=cands[:4]))
    closed = db.execute("SELECT b.* FROM bills b WHERE b.doc_kind='challan' AND b.challan_state IN ('closed','deleted','joined')" + sees + " ORDER BY b.id DESC LIMIT 40").fetchall() if _has_challans(db) else []
    return AR.page(CHALLANS_TPL, rows=rows, closed=closed, amber=amber, inr=_inr, lanes=AR.LANES,
                   flow=AR._flow("Bills awaited", url_for("d664_papers")))


def _s566_door(db, ids):
    """S566 item 2 (S563-K1-N6): '' when this person may act on every paper in `ids` from the old pages' POST doors; else one
    plain line (nothing is written by the caller). Refused: a challan with subgroup 'patient_paper', for anyone; any paper
    with subgroup 'personal', for anyone but the owner -- the filters S563 put on the page's lists."""
    try:
        owner = bool(AR.is_owner())
    except Exception:                                                # noqa: BLE001
        owner = False
    for i in ids:
        b = db.execute("SELECT id, stamp_no, doc_kind, subgroup FROM bills WHERE id=?", (i,)).fetchone()
        if not b:
            continue
        sg = b["subgroup"] or ""
        if sg == "patient_paper" and (b["doc_kind"] or "") == "challan":
            return "%s is a patient's challan — it is kept apart for the case pack. Nothing was changed." % _stamp(b)
        if sg == "personal" and not owner:
            return "Personal papers are the owner's alone. Nothing was changed."
    return ""


def challan_close(bid):
    db = AR.get_db()
    b = db.execute("SELECT b.* FROM bills b WHERE b.id=?", (bid,)).fetchone()
    if not b:
        abort(404)
    back = _back("d664_challans")
    err = _s566_door(db, [bid])                                      # S566 item 2
    if err:
        flash(err)
        return redirect(back)
    if not _has_challans(db) or (b["doc_kind"] or "") != "challan" or (b["challan_state"] or "awaiting") != "awaiting":
        flash("%s is not a challan waiting for its bill." % _stamp(b))
        return redirect(back)
    db.execute("UPDATE bills SET challan_state='closed' WHERE id=?", (bid,))
    AR._audit_bill(db, bid, "challan_closed", {"by": _who()})
    db.commit()
    flash("%s is closed: no bill will come for it. It stays as a record under Bills awaited." % _stamp(b))
    return redirect(back)


def challan_delete(bid):
    """After the join only: the challan row is marked deleted and its own file is MOVED to uploads/%s (its picture is
    inside the bill's PDF when the join merged it). The stamp number stays reserved; nothing is removed.""" % DELETED_DIR
    db = AR.get_db()
    c = db.execute("SELECT b.* FROM bills b WHERE b.id=?", (bid,)).fetchone()
    if not c:
        abort(404)
    back = _back("d664_challans")
    err = _s566_door(db, [bid])                                      # S566 item 2
    if err:
        flash(err)
        return redirect(back)
    if not _has_challans(db) or (c["doc_kind"] or "") != "challan" or (c["challan_state"] or "") != "joined" or not c["challan_of"]:
        flash("%s can be deleted only after it is joined to its bill." % _stamp(c))
        return redirect(back)
    head = db.execute("SELECT id, stamp_no FROM bills WHERE id=?", (c["challan_of"],)).fetchone()
    moved = ""
    if c["source_stored"]:
        try:
            src = os.path.join(AR.UPLOAD_DIR, c["source_stored"])
            dst_dir = os.path.join(AR.UPLOAD_DIR, DELETED_DIR)
            os.makedirs(dst_dir, exist_ok=True)
            if os.path.exists(src):
                os.replace(src, os.path.join(dst_dir, c["source_stored"]))
                moved = c["source_stored"]
        except OSError:
            moved = ""
    db.execute("UPDATE bills SET challan_state='deleted', reject_reason=? WHERE id=?",
               ("challan — bill came: %s (deleted)" % (_stamp(head) if head else "the bill"), bid))
    AR._audit_bill(db, bid, "challan_deleted", {"bill": (head["stamp_no"] if head else None), "file_moved": moved, "by": _who()})
    db.commit()
    flash("Challan %s is deleted. Its number stays reserved and its picture is inside %s." % (_stamp(c), _stamp(head) if head else "the bill"))
    return redirect(back)


def _challan_mark_joined(db, page, head):
    """Called by the join for every page it takes: a challan becomes 'joined' and remembers its bill."""
    try:
        if _has_challans(db) and (page["doc_kind"] or "") == "challan":
            db.execute("UPDATE bills SET challan_state='joined', challan_of=? WHERE id=?", (head["id"], page["id"]))
    except sqlite3.Error:
        pass


def _challan_mark_unjoined(db, page_id):
    try:
        if _has_challans(db):
            db.execute("UPDATE bills SET challan_state='awaiting', challan_of=NULL WHERE id=? AND doc_kind='challan' AND challan_state='joined'", (page_id,))
    except sqlite3.Error:
        pass


def challan_card(db, b, back):
    """For the paper page and the to-sort card: the challans this bill may close, with one Join button each; and, on a
    challan that is joined, the Delete button. '' when nothing applies."""
    try:
        if not _has_challans(db):
            return ""
        if (b["doc_kind"] or "") == "challan":
            st = b["challan_state"] or "awaiting"
            head = db.execute("SELECT id, stamp_no FROM bills WHERE id=?", (b["challan_of"],)).fetchone() if b["challan_of"] else None
            return Markup(render_template_string(CHALLAN_SELF_TPL, b=b, stamp=_stamp(b), st=st, head=head, hstamp=(_stamp(head) if head else ""), back=back))
        cands = challan_for_bill(db, b)
        if not cands:
            return ""
        return Markup(render_template_string(CHALLAN_JOIN_TPL, b=b, stamp=_stamp(b), cands=cands, inr=_inr, back=back))
    except Exception:                                                # noqa: BLE001
        return ""


CHALLAN_JOIN_TPL = """<div class=d6card style="background:#fff4e0"><b style="font-size:16px">The bill for a challan?</b>
{% for r in cands %}<p style="margin:6px 0">This may be the bill for challan <b>{{r.stamp}}</b> — {{r.c['vendor']}}, {{r.age}} day{{'' if r.age==1 else 's'}} ago{% if r.amount is not none %}, {{inr(r.amount)}} on the challan{% endif %}.</p>
<form method=post action="{{url_for('d664_join',bid=b['id'])}}" class=d6btns style="display:flex;margin:0 0 8px"><input type=hidden name=back value="{{back}}"><input type=hidden name=page value="{{r.c['id']}}"><button class="d6b yes">Yes — join {{r.stamp}} into this bill</button></form>{% endfor %}
<p class=muted style="font-size:13px;margin:4px 0 0">The join makes one PDF: the bill first, the challan after. The challan then leaves Bills awaited and can be deleted from this page.</p></div>"""

CHALLAN_SELF_TPL = """<div class=d6card style="background:#fff4e0"><b style="font-size:16px">This paper is a challan</b>
{% if st=='awaiting' %}<p style="margin:6px 0">Goods received, bill awaited. It is on <a href="{{url_for('s551_awaited') if s551_on is defined else url_for('d664_challans')}}">Bills awaited</a>; when the bill is scanned, the bill's page offers the join.</p>
{% elif st=='joined' %}<p style="margin:6px 0">Joined into <a href="{{url_for('d664_paper',bid=head['id'])}}"><b>{{hstamp}}</b></a> — one PDF now. It can be deleted: its number stays reserved and its picture is inside {{hstamp}}.</p>
<form method=post action="{{url_for('d664_challan_delete',bid=b['id'])}}" class=d6btns style="display:flex" onsubmit="return confirm('Delete challan {{stamp}}? Its picture stays inside {{hstamp}}.')"><input type=hidden name=back value="{{url_for('d664_paper',bid=head['id'],back=back)}}"><button class="d6b alt">Delete the challan {{stamp}}</button></form>
{% elif st=='closed' %}<p style="margin:6px 0">Closed: no bill will come for it.</p>
{% else %}<p style="margin:6px 0">Deleted after its bill came{% if head %} ({{hstamp}}){% endif %}; the number stays as a record.</p>{% endif %}</div>"""


def challans_count(db):
    try:
        return len(challans_awaiting(db))
    except Exception:                                                # noqa: BLE001
        return 0


# ---------------------------------------------------------------------------------------------- S532: the system sends a scan home
AUTO_MIN = 2                      # earlier clinic papers of the supplier, all sorted into one group by a person, before the system decides the group
AUTO_MIN_LANE = 3                 # earlier papers of the supplier, all on the pharmacy lane, before the system sends one there
AUTO_WHO = "system \u2014 from %d earlier paper%s of this supplier"


def _audit_marks(db, bid):
    """What the record says about a paper: did the system decide it (auto_lane / auto_group), did a person move or sort it after."""
    m = dict(auto_lane=None, auto_group=None, person_lane=None, person_group=None)
    try:
        for r in db.execute("SELECT id, who, action FROM bill_audit WHERE bill_id=? ORDER BY id", (bid,)):
            a, who = r["action"], (r["who"] or "")
            if a == "auto_lane":
                m["auto_lane"] = r["id"]
            elif a == "auto_group":
                m["auto_group"] = r["id"]
            elif a == "relane" and who:
                m["person_lane"] = r["id"]
            elif a == "subgroup" and who and not who.startswith("system"):
                m["person_group"] = r["id"]
    except sqlite3.Error:
        pass
    return m


def supplier_history(db, key, exclude_id):
    """The supplier's earlier papers that a PERSON placed: by lane, and on the clinic lane by consumable group. A paper the
    system placed counts only once a person has moved or sorted it afterwards (so the system never feeds itself)."""
    lanes, groups = {}, {}
    if not key:
        return lanes, groups
    for r in db.execute("SELECT b.id, b.vendor, b.lane, b.status, b.subgroup, b.doc_kind FROM bills b WHERE b.id<>? AND b.status<>'rejected' "
                        "AND COALESCE(b.kind,'')<>'Pharmacy expense' "                                  # S568 (R1 C5)
                        "AND b.dup_of IS NULL AND b.vendor IS NOT NULL AND b.vendor<>''", (exclude_id,)):
        if _supplier_key(r["vendor"]) != key or (r["doc_kind"] or "") == "challan":
            continue
        m = _audit_marks(db, r["id"])
        lane = r["lane"] or "clinic"
        if not (m["auto_lane"] and not (m["person_lane"] and m["person_lane"] > m["auto_lane"])):
            lanes[lane] = lanes.get(lane, 0) + 1
        g = r["subgroup"] or ""
        if lane == "clinic" and (g in CONSUMABLE or g == "rm") and not (m["auto_group"] and not (m["person_group"] and m["person_group"] > m["auto_group"])):
            groups[g] = groups.get(g, 0) + 1
    return lanes, groups


def auto_home(db, bid):
    """Called once, after a scan is read (asset_register._bg_extract), and by the heal at start for papers still waiting.
    Rule 1 -- the lane: this paper live (draft or captured), not a challan, not moved by a person; the supplier's earlier
    papers ALL on the pharmacy lane (three or more) -> it goes there; ALL on the clinic lane and sorted by a person into
    one group (two or more) -> it goes there and Rule 2 sorts it. Never out of, or into, the lab and Dr MK expense lanes.
    Rule 2 -- the group: on the clinic lane, a draft with no group, the supplier's earlier clinic papers, two or more, ALL
    in one consumable group -> that group, and accepted (D710). A supplier seen on two lanes or in two groups decides
    nothing; a section (construction, resume, misc, personal) is never guessed (D664). Returns what it did."""
    did = []
    b = db.execute("SELECT b.* FROM bills b WHERE b.id=?", (bid,)).fetchone()
    if not b or b["status"] not in ("draft", "captured") or b["dup_of"] or (b["doc_kind"] if "doc_kind" in b.keys() else None) == "challan":
        return did
    if "page_of" in b.keys() and b["page_of"]:
        return did
    if (b["kind"] or "") == "Summary" or ((b["doc_kind"] if "doc_kind" in b.keys() else "") or "") == "summary":
        return did                                                   # F-1194 (S833): a dealer's summary is never moved by history, at start too
    if (b["kind"] or "") == "Pharmacy expense":                      # S568 (R1 C5): a Sanjeevni pharmacy expense stays put
        return did
    key = _supplier_key(b["vendor"])
    if not key:
        return did
    marks = _audit_marks(db, bid)
    lanes, groups = supplier_history(db, key, bid)
    lane = b["lane"] or "clinic"
    # Rule 1 moves a paper INTO the pharmacy lane (three or more earlier papers, all there) or INTO the clinic lane (all
    # there, and sorted by a person into one group, two or more); never out of the lab or Dr MK expense lanes (the
    # owner's and NK Pathology's own), never into them, never into Other document -- a scanner's default lane is weak
    # evidence, a person's sorting is strong.
    if not marks["person_lane"] and not marks["auto_lane"] and len(lanes) == 1 and lane not in ("lab_purchase", "owner_expense"):
        to, n = next(iter(lanes.items()))
        strong = (to == "pharmacy" and n >= AUTO_MIN_LANE) or (to == "clinic" and len(groups) == 1 and next(iter(groups.values())) >= AUTO_MIN)
        if strong and to != lane and to in AR.LANES:
            kind, status = AR._lane_kind_status(to)
            db.execute("UPDATE bills SET lane=?, kind=?, status=? WHERE id=?", (to, kind, status, bid))
            AR._audit_bill(db, bid, "auto_lane", {"from": lane, "to": to, "evidence": n, "status": status})
            db.commit()
            did.append("lane:%s" % to)
            lane = to
            b = db.execute("SELECT b.* FROM bills b WHERE b.id=?", (bid,)).fetchone()
    if len(lanes) > 1:                                               # a supplier of two lanes (Yuvika): the supplier alone never decides
        return did
    if lane == "clinic" and b["status"] == "draft" and not (b["subgroup"] or "") and not marks["auto_group"] and not marks["person_group"] and len(groups) == 1:
        g, n = next(iter(groups.items()))
        if n >= AUTO_MIN and g in CONSUMABLE:
            db.execute("UPDATE bills SET subgroup=? WHERE id=?", (g, bid))
            AR._audit_bill(db, bid, "auto_group", {"to": g, "evidence": n})
            who = AUTO_WHO % (n, "" if n == 1 else "s")
            acc = _accept(db, bid, who)
            db.commit()
            did.append("group:%s%s" % (g, ",accepted" if acc else ""))
    return did


def auto_note(db, bid):
    """For the paper page: 'Sorted by the system from N earlier papers -- change if wrong', or ''."""
    try:
        r = db.execute("SELECT detail FROM bill_audit WHERE bill_id=? AND action IN ('auto_group','auto_lane') ORDER BY id DESC LIMIT 1", (bid,)).fetchone()
        if not r:
            return ""
        import json as _json
        d = _json.loads(r["detail"] or "{}")
        return "Placed by the system from %d earlier paper%s of this supplier \u2014 change it here if wrong." % (int(d.get("evidence", 0)), "" if int(d.get("evidence", 0)) == 1 else "s")
    except Exception:                                                # noqa: BLE001
        return ""


def heal_auto(db):
    """At start, idempotently: every live paper still waiting (read by the OCR, no group) gets the same one look."""
    n = 0
    try:
        ids = [r[0] for r in db.execute("SELECT b.id FROM bills b WHERE b.status IN ('draft','captured') AND b.dup_of IS NULL "
                                        "AND COALESCE(b.ocr_status,'')='read' AND COALESCE(b.subgroup,'')='' AND COALESCE(b.doc_kind,'bill')<>'challan' ORDER BY b.id").fetchall()]
        for i in ids:
            if auto_home(db, i):
                n += 1
    except Exception:                                                # noqa: BLE001
        pass
    return n


# ---------------------------------------------------------------------------------------------- S544: Personal expenses
def _pe_who(b):
    try:
        return (b["pe_who"] or "")
    except (IndexError, KeyError):
        return ""


def personal_expenses(db):
    """S544 (D719): the live personal expenses, Dr MK's and Dr Bhawna's, newest first (50 each). None when there are none."""
    try:
        has = "pe_who" in _cols(db)
        w = ("COALESCE(b.lane,'clinic')='owner_expense' AND b.status<>'rejected' AND b.dup_of IS NULL"
             + (" AND b.page_of IS NULL" if "page_of" in _cols(db) else ""))
        if not AR.is_owner():                                        # F-891: a Personal paper is the owner's alone
            w += " AND COALESCE(b.subgroup,'')<>'personal'"
        out = {"mk": [], "bh": []}
        nt = db.execute("SELECT COUNT(*) FROM bills b WHERE " + w).fetchone()[0]
        nb = db.execute("SELECT COUNT(*) FROM bills b WHERE " + w + " AND COALESCE(b.pe_who,'')='bhawna'").fetchone()[0] if has else 0
        out["mk_n"], out["bh_n"] = nt - nb, nb
        for b in db.execute("SELECT b.* FROM bills b WHERE " + w + " ORDER BY b.id DESC LIMIT 200"):
            k = "bh" if (has and (b["pe_who"] or "") == "bhawna") else "mk"
            if len(out[k]) >= 50:
                continue
            wl = warranty_label(b) if _on_expense(b) else ""
            out[k].append(dict(id=b["id"], stamp=_stamp(b), vendor=b["vendor"], amt=b["total_amount"],
                               warr=(wl or "no warranty noted")))
        return out if nt else None
    except Exception:                                                # noqa: BLE001
        return None


def set_pe_who(bid):
    """S544: Dr MK or Dr Bhawna, on a personal expense. The owner and the managers (the papers page's own door)."""
    db = AR.get_db()
    b = db.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
    if not b:
        abort(404)
    if (b["subgroup"] or "") == "personal" and not AR.is_owner():
        abort(403)                                                   # F-891: a Personal paper is the owner's alone
    err = _s566_door(db, [bid])                                      # S566 (R1 note 18): the same helper as the challan doors
    if err:
        flash(err)
        return redirect(_back())
    if not _on_expense(b):
        flash("%s is not a personal expense." % _stamp(b))
        return redirect(_back())
    who = (request.form.get("who") or "").strip().lower()
    val = "bhawna" if who == "bhawna" else None
    db.execute("UPDATE bills SET pe_who=? WHERE id=?", (val, bid))
    AR._audit_bill(db, bid, "pe_who", {"to": val or "mk"})
    db.commit()
    flash("%s: Dr %s's expense." % (_stamp(b), "Bhawna" if val else "MK"))
    return redirect(_back())


def init(ar):
    """Called once, at the foot of asset_register.py. Adds the column, the four addresses and two helpers the asset
    app's own pages may call (each guarded there by 'is defined', so the pages do not need this file)."""
    global AR
    AR = ar
    db = sqlite3.connect(ar.DB_PATH, timeout=20)
    db.row_factory = sqlite3.Row
    try:
        ensure(db)
        acc, held = heal(db)                                         # S530: sorted = accepted, the backlog, idempotent
        if acc or held:
            print("clinic_papers S530 heal: %d accepted, %d held (a same-vendor-number-amount double)" % (acc, held), file=sys.stderr)
        na = heal_auto(db)                                           # S532: the waiting papers get the system's one look
        if na:
            print("clinic_papers S532 auto-home: %d paper(s) placed from the supplier's history" % na, file=sys.stderr)
    finally:
        db.close()
    app = ar.app
    app.add_url_rule("/papers", "d664_papers", ar.checker_required(papers))
    app.add_url_rule("/papers/month", "d664_month", ar.checker_required(month))
    app.add_url_rule("/papers/<int:bid>", "d664_paper", ar.checker_required(paper))
    app.add_url_rule("/bills/<int:bid>/subgroup", "d664_set", ar.checker_required(set_group), methods=["POST"])
    app.add_url_rule("/papers/<int:bid>/join", "d664_join", ar.checker_required(join_page), methods=["GET", "POST"])
    app.add_url_rule("/papers/<int:bid>/unjoin", "d664_unjoin", ar.checker_required(unjoin), methods=["POST"])
    app.add_url_rule("/papers/<int:bid>/warranty", "d664_warranty", ar.checker_required(set_warranty), methods=["POST"])
    app.add_url_rule("/papers/<int:bid>/pe_who", "d664_pe_who", ar.checker_required(set_pe_who), methods=["POST"])            # S544
    app.add_url_rule("/papers/challans", "d664_challans", ar.checker_required(challans_page))                              # S531
    app.add_url_rule("/papers/challans/<int:bid>/close", "d664_challan_close", ar.checker_required(challan_close), methods=["POST"])
    app.add_url_rule("/papers/challans/<int:bid>/delete", "d664_challan_delete", ar.checker_required(challan_delete), methods=["POST"])
    app.jinja_env.globals.update(d664_group_label=group_label, d664_to_sort=to_sort_count, d664_can_join=True,
                                 d664_warranty_label=warranty_label, d664_warranty_card=warranty_card)
    return VERSION
