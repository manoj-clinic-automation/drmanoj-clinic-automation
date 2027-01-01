#!/usr/bin/env python3
"""
Asset Register — v1.2.0
Single-file Flask + SQLite app. Multi-user (2 roles: owner / manager), 3 seeded users.
Location-class visibility + per-row hide overrides; hide_price extends to invoice files.
Generic expiries + attachments schema (assets now, staff module included, more later).
Session-epoch auth (GutLog v3.1 pattern). WhatsApp-stack integration via /api/due token endpoint.

v1.2.0 adds:
  - Drafts: scan/upload FIRST, fill the asset form after. Drafts never expire.
  - Owner-only document delete and replace (replace re-derives the sensitive flag).
  - document_text column + search over digitised document text (visibility-gated).
  - OCR adapter stub — digitise_document() returns 'skipped' until v1.2.1 wires Sarvam.

Run:   gunicorn -w 2 -b 127.0.0.1:8030 asset_register:app
Env:   ASSETS_DB (default ./assets.db)   ASSETS_UPLOADS (default ./uploads)
       SARVAM_API_KEY (optional; absent = OCR skipped, everything else unaffected)
"""
import os, re, sqlite3, secrets, functools, datetime, mimetypes, subprocess, json, tempfile, shutil
from flask import (Flask, request, session, redirect, url_for, abort, g,
                   render_template_string, send_file, jsonify, flash)
from werkzeug.security import generate_password_hash, check_password_hash
from markupsafe import Markup
from werkzeug.utils import secure_filename

APP_VERSION = "1.14.0"  # S441 (D643, 01-Oct-2026): the staff never wait and never answer -- every photo a page (one Save), the stamp shown at once with the camera ready, uploads that retry by themselves under one client_token, PDF / file kept; after the fact the server joins a forgotten page, sets a sure double scan aside and puts anything unsure on Scan ka kaam (scan_checks_s441 in /root/shared); the shared Reception login names who is working. 1.13.0 -- S440 (D640, 30-Sep-2026): the scan flow for staff -- the BACK bar and the up-arrow on every page of the flow, the intake camera-first, the Save card, a scanning login's own list and bill in staff words, the scan thumbnail, "Galat lane". 1.12.0 -- S409 (D625, 26-Sep-2026): five scan lanes (bills.lane), the duplicate guard at capture (a perceptual dHash through pdftoppm/ImageMagick + the OCR triple), the Hindi stamp slip, re-lane one tap, late bills, per-user default lanes. 1.11.0 -- A-D24: shadow-flatten SCANNER now drives reception intake (doc-mode -> one clean PDF -> one bill -> one stamp; the plain photo/PDF upload is kept as a fallback). CONSUMPTION/SPEND dashboards on /purchases (Indian-format spend total + this-month + spend-by-month + top-vendors bars) plus an owner spend tile on the dashboard. Legacy asset Supplier/Purchased now AUTO-BACKFILLS from the linked approved bill (startup sweep + on approve + on bridge, non-clobber). scanner_widget.js unchanged. Folds in v1.10.3.
DB_PATH = os.environ.get("ASSETS_DB", os.path.join(os.path.dirname(__file__), "assets.db"))
UPLOAD_DIR = os.environ.get("ASSETS_UPLOADS", os.path.join(os.path.dirname(__file__), "uploads"))
SCANNER_JS_PATH = os.path.join(os.path.dirname(__file__), "scanner_widget.js")  # shared scanner widget (Stage 1A)
ALLOWED_EXT = {"pdf", "jpg", "jpeg", "png", "webp", "heic", "doc", "docx"}
THRESHOLD_DEFAULT = 45  # days; per-expiry override supported -- S890 (D1017): 45 for every renewal but a passport (was 60)
SARVAM_API_KEY = os.environ.get("SARVAM_API_KEY", "").strip()
OCR_EXT = {"pdf", "jpg", "jpeg", "png"}   # formats Sarvam Doc AI accepts
# --- screen background palettes (owner picks live in Admin; lower-glare options) ---
PALETTES = {
    "cool": ("Cool blue-grey (default)", "#eaeef3"),
    "sand": ("Warm sand",                "#f1ece3"),
    "sage": ("Soft sage",                "#e9efe8"),
}
DEFAULT_PALETTE = "cool"

# --- Phase E: shared Sarvam Document AI helper (A-D16). Lives at /root/shared so
#     the asset app, the scanner app, and future apps import the SAME file.
import sys as _sys
_SHARED_DIR = os.environ.get("SHARED_LIB_DIR", "/root/shared")
if _SHARED_DIR and _SHARED_DIR not in _sys.path:
    _sys.path.insert(0, _SHARED_DIR)
try:
    import sarvam_ocr as SARVAM
except Exception:
    SARVAM = None   # app runs fine without it; extraction just isn't offered
try:                # S441 (D643): the after-the-fact checks and the shared login's name -- fail-soft, the scan never waits on them
    import scan_checks_s441 as S441
except Exception:
    S441 = None
try:                # S550 (D723): Claude reads the scan first; Sarvam reads when Claude answers nothing -- fail-soft
    _S550_DIR = os.path.dirname(os.path.abspath(__file__))
    if _S550_DIR not in _sys.path:
        _sys.path.append(_S550_DIR)
    import claude_reader as CLAUDE
except Exception:
    CLAUDE = None

# A-D21: app-local extract schema = the shared bill schema + vendor contact
# fields (GST invoice headers usually carry phone/email). The SHARED module is
# deliberately untouched (A-D16); extract() accepts a custom schema.
ASSET_BILL_SCHEMA = None
if SARVAM is not None:
    try:
        import copy as _copy
        ASSET_BILL_SCHEMA = _copy.deepcopy(SARVAM.DEFAULT_BILL_SCHEMA)
        ASSET_BILL_SCHEMA["properties"]["vendor_phone"] = {
            "type": "string", "description": "supplier phone / mobile number from the bill header"}
        ASSET_BILL_SCHEMA["properties"]["vendor_email"] = {
            "type": "string", "description": "supplier email address from the bill header"}
    except Exception:
        ASSET_BILL_SCHEMA = None

app = Flask(__name__)

# ---------------------------------------------------------------- DB helpers
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db

@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL,
  display_name TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN('owner','manager')),
  password_hash TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS locations(
  id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL,
  visibility TEXT NOT NULL DEFAULT 'general' CHECK(visibility IN('general','owner_only')));
CREATE TABLE IF NOT EXISTS entities(
  id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL,
  visibility TEXT NOT NULL DEFAULT 'general' CHECK(visibility IN('general','owner_only')),
  sort INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS zones(
  id INTEGER PRIMARY KEY, entity_id INTEGER NOT NULL REFERENCES entities(id),
  name TEXT NOT NULL, sort INTEGER NOT NULL DEFAULT 0,
  UNIQUE(entity_id, name));
CREATE TABLE IF NOT EXISTS assets(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL,
  location_id INTEGER NOT NULL REFERENCES locations(id),
  category TEXT NOT NULL DEFAULT 'Other',
  purchase_date TEXT, price REAL, vendor TEXT, vendor_phone TEXT,
  serial_no TEXT, status TEXT NOT NULL DEFAULT 'Active',
  contract_type TEXT NOT NULL DEFAULT 'None', provider TEXT, contract_cost REAL,
  notes TEXT, hidden INTEGER NOT NULL DEFAULT 0, hide_price INTEGER NOT NULL DEFAULT 0,
  created_by INTEGER REFERENCES users(id),
  created_at TEXT NOT NULL DEFAULT (datetime('now')));
CREATE TABLE IF NOT EXISTS staff(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, role_title TEXT, phone TEXT,
  joined_date TEXT, status TEXT NOT NULL DEFAULT 'Active', notes TEXT,
  hidden INTEGER NOT NULL DEFAULT 0,
  created_by INTEGER REFERENCES users(id),
  created_at TEXT NOT NULL DEFAULT (datetime('now')));
CREATE TABLE IF NOT EXISTS expiries(
  id INTEGER PRIMARY KEY,
  entity TEXT NOT NULL CHECK(entity IN('asset','staff')),
  entity_id INTEGER NOT NULL, label TEXT NOT NULL, due_date TEXT NOT NULL,
  threshold_days INTEGER NOT NULL DEFAULT 60, resolved INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS attachments(
  id INTEGER PRIMARY KEY,
  entity TEXT NOT NULL CHECK(entity IN('asset','staff','service')),
  entity_id INTEGER NOT NULL, stored_name TEXT NOT NULL, orig_name TEXT NOT NULL,
  sensitive INTEGER NOT NULL DEFAULT 0,
  document_text TEXT,
  ocr_status TEXT NOT NULL DEFAULT 'pending',
  uploaded_by INTEGER REFERENCES users(id),
  uploaded_at TEXT NOT NULL DEFAULT (datetime('now')));
CREATE TABLE IF NOT EXISTS drafts(
  id INTEGER PRIMARY KEY, stored_name TEXT NOT NULL, orig_name TEXT NOT NULL,
  note TEXT,
  created_by INTEGER REFERENCES users(id),
  created_at TEXT NOT NULL DEFAULT (datetime('now')));
CREATE TABLE IF NOT EXISTS service_logs(
  id INTEGER PRIMARY KEY, asset_id INTEGER NOT NULL REFERENCES assets(id),
  log_date TEXT NOT NULL, work TEXT NOT NULL, cost REAL, done_by TEXT,
  next_due TEXT, created_by INTEGER REFERENCES users(id),
  created_at TEXT NOT NULL DEFAULT (datetime('now')));
CREATE TABLE IF NOT EXISTS pick_lists(
  id INTEGER PRIMARY KEY, kind TEXT NOT NULL, value TEXT NOT NULL,
  sort INTEGER NOT NULL DEFAULT 0, active INTEGER NOT NULL DEFAULT 1,
  UNIQUE(kind, value));
CREATE TABLE IF NOT EXISTS bills(
  id INTEGER PRIMARY KEY,
  kind TEXT NOT NULL DEFAULT 'Consumable',
  vendor TEXT, bill_no TEXT, bill_date TEXT, total_amount REAL,
  notes TEXT, source_stored TEXT, source_orig TEXT,
  created_by INTEGER REFERENCES users(id),
  created_at TEXT NOT NULL DEFAULT (datetime('now')));
CREATE TABLE IF NOT EXISTS bill_items(
  id INTEGER PRIMARY KEY,
  bill_id INTEGER NOT NULL REFERENCES bills(id),
  item_name TEXT NOT NULL, pack_size TEXT, quantity REAL, rate REAL, amount REAL,
  make TEXT, model TEXT, serial_no TEXT, batch TEXT, expiry TEXT, hsn TEXT);
CREATE TABLE IF NOT EXISTS vendors(
  id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL,
  phone TEXT, email TEXT, address TEXT, gstin TEXT, notes TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now')));
CREATE TABLE IF NOT EXISTS vendor_contacts(
  id INTEGER PRIMARY KEY, vendor_id INTEGER NOT NULL REFERENCES vendors(id),
  person_name TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'engineer'
    CHECK(role IN('engineer','service manager','sales','accounts','other')),
  phone TEXT, email TEXT, notes TEXT, active INTEGER NOT NULL DEFAULT 1);
"""

CATEGORIES = ["Lab Equipment", "Dr MK Clinic Equipment", "Electrical (Battery/Inverter/Stabilizer)",
              "IT / Electronics", "Appliance", "Furniture", "Vehicle", "Document / Licence", "Other"]
STATUSES = ["Active", "Under Repair", "Retired", "Sold"]
CONTRACT_TYPES = ["None", "Warranty only", "AMC", "CMC"]
# --- Wave A (v1.5.0) entry-form vocabularies ---
KINDS = ["Asset", "Consumable"]              # Consumable is Phase D (form shows it disabled)
PERIODS = [("none", "(none / not set)"), ("6mo", "6 months"), ("1yr", "1 year"),
           ("2yr", "2 years"), ("3yr", "3 years"), ("5yr", "5 years"), ("custom", "Custom date")]
PERIOD_MONTHS = {"6mo": 6, "1yr": 12, "2yr": 24, "3yr": 36, "5yr": 60}
PAY_METHODS = ["", "Cash", "Bank transfer", "Cheque", "UPI", "Credit Card", "Unpaid"]
BANK_SEED = ["ICICI", "YES", "SBI"]
CARD_SEED = ["ICICI", "HDFC"]
MONTHS = [("01", "Jan"), ("02", "Feb"), ("03", "Mar"), ("04", "Apr"), ("05", "May"),
          ("06", "Jun"), ("07", "Jul"), ("08", "Aug"), ("09", "Sep"), ("10", "Oct"),
          ("11", "Nov"), ("12", "Dec")]
MAX_COPIES = 50                              # cap on "add N identical"
_YEAR_RE = re.compile(r"\d{4}")
_MON_RE = re.compile(r"0[1-9]|1[0-2]")

# --- Phase A taxonomy (D-pending): 3 owning entities x per-entity zones ---
ENTITY_SEED = [("Dr Manoj Clinic", "general", 1),
               ("NK Pathology",    "general", 2),
               ("Personal",        "owner_only", 3)]
ZONE_SEED = {
    "Dr Manoj Clinic": ["Unassigned", "Reception", "Consultation", "X-ray/Imaging",
                        "Minor OT/Procedure", "Physiotherapy", "Pharmacy",
                        "Waiting/Common", "Power/Backup", "IT/Network"],
    "NK Pathology":    ["Unassigned", "Sample collection", "Lab bench/Analysers",
                        "Reagent store", "Reception", "Power/Backup", "IT"],
    "Personal":        ["Unassigned", "Dr Manoj", "Dr Bhawna", "Home",
                        "Vehicle", "Devices", "Documents/Licences"],
}
# old location name -> (entity name, zone name); backfill is refused if any live
# location is absent here (fail-loud, D236) so nothing is silently miscategorised.
LOC_TAXONOMY_MAP = {
    "Clinic":               ("Dr Manoj Clinic", "Unassigned"),
    "NK Path":              ("NK Pathology",    "Unassigned"),
    "Personal - Dr Manoj":  ("Personal",        "Dr Manoj"),
    "Personal - Dr Bhawna": ("Personal",        "Dr Bhawna"),
    "Home (Shared)":        ("Personal",        "Home"),
}

S618_LIE_DDL = ("CREATE TABLE IF NOT EXISTS scan_lie(bill_id INTEGER NOT NULL, file TEXT NOT NULL, at TEXT, model TEXT, pages_json TEXT, "   # S618: before
                "whole_bill INTEGER, totals_visible INTEGER, legible INTEGER, note TEXT, blur_kept INTEGER, rotated_to TEXT, PRIMARY KEY(bill_id, file))")   # init_db runs at import


def migrate(db):
    """Additive column migration for databases created before v1.2.0.
    CREATE TABLE IF NOT EXISTS cannot add columns to an existing table."""
    cols = {r[1] for r in db.execute("PRAGMA table_info(attachments)")}
    if "document_text" not in cols:
        db.execute("ALTER TABLE attachments ADD COLUMN document_text TEXT")
    if "ocr_status" not in cols:
        db.execute("ALTER TABLE attachments ADD COLUMN ocr_status TEXT NOT NULL DEFAULT 'pending'")
    acols = {r[1] for r in db.execute("PRAGMA table_info(assets)")}
    if "entity_id" not in acols:
        db.execute("ALTER TABLE assets ADD COLUMN entity_id INTEGER")   # -> entities(id)
    if "zone_id" not in acols:
        db.execute("ALTER TABLE assets ADD COLUMN zone_id INTEGER")     # -> zones(id)
    # --- Wave A (v1.5.0) additive columns ---
    for _col, _ddl in [
        ("kind",            "ALTER TABLE assets ADD COLUMN kind TEXT NOT NULL DEFAULT 'Asset'"),
        ("coverage_start",  "ALTER TABLE assets ADD COLUMN coverage_start TEXT"),
        ("contract_period", "ALTER TABLE assets ADD COLUMN contract_period TEXT"),
        ("payment_method",  "ALTER TABLE assets ADD COLUMN payment_method TEXT"),
        ("pay_account",     "ALTER TABLE assets ADD COLUMN pay_account TEXT"),
        ("emi",             "ALTER TABLE assets ADD COLUMN emi INTEGER NOT NULL DEFAULT 0"),
        ("emi_count",       "ALTER TABLE assets ADD COLUMN emi_count INTEGER"),
        ("emi_amount",      "ALTER TABLE assets ADD COLUMN emi_amount REAL"),
        ("emi_start",       "ALTER TABLE assets ADD COLUMN emi_start TEXT"),
        ("emi_end",         "ALTER TABLE assets ADD COLUMN emi_end TEXT"),
        ("pm_count",        "ALTER TABLE assets ADD COLUMN pm_count INTEGER"),
        ("pay_ref",         "ALTER TABLE assets ADD COLUMN pay_ref TEXT"),
        ("pay_date",        "ALTER TABLE assets ADD COLUMN pay_date TEXT"),
        ("bill_id",         "ALTER TABLE assets ADD COLUMN bill_id INTEGER"),  # A-D20 bill->asset bridge
    ]:
        if _col not in acols:
            db.execute(_ddl)
    scols = {r[1] for r in db.execute("PRAGMA table_info(service_logs)")}
    if "is_pm" not in scols:
        db.execute("ALTER TABLE service_logs ADD COLUMN is_pm INTEGER NOT NULL DEFAULT 0")
    for _sc, _sddl in [
        ("svc_type",       "ALTER TABLE service_logs ADD COLUMN svc_type TEXT"),
        ("part_replaced",  "ALTER TABLE service_logs ADD COLUMN part_replaced TEXT"),
        ("part_warranty",  "ALTER TABLE service_logs ADD COLUMN part_warranty TEXT"),
        ("report_att_id",  "ALTER TABLE service_logs ADD COLUMN report_att_id INTEGER"),
    ]:
        if _sc not in scols:
            db.execute(_sddl)
    # A-D20 bill->asset bridge: back-reference from a bill line item to its asset
    bicols = {r[1] for r in db.execute("PRAGMA table_info(bill_items)")}
    if "asset_id" not in bicols:
        db.execute("ALTER TABLE bill_items ADD COLUMN asset_id INTEGER")
    # A-D21 reception intake + maker-checker: bill workflow/provenance columns.
    # DEFAULT 'approved' deliberately GRANDFATHERS every pre-existing bill
    # (all owner-entered to date); new drafts set status explicitly.
    bcols = {r[1] for r in db.execute("PRAGMA table_info(bills)")}
    for _bc, _bddl in [
        ("stamp_no",      "ALTER TABLE bills ADD COLUMN stamp_no TEXT"),
        ("status",        "ALTER TABLE bills ADD COLUMN status TEXT NOT NULL DEFAULT 'approved'"),
        ("submitted_by",  "ALTER TABLE bills ADD COLUMN submitted_by TEXT"),
        ("submitted_at",  "ALTER TABLE bills ADD COLUMN submitted_at TEXT"),
        ("approved_by",   "ALTER TABLE bills ADD COLUMN approved_by TEXT"),
        ("approved_at",   "ALTER TABLE bills ADD COLUMN approved_at TEXT"),
        ("reject_reason", "ALTER TABLE bills ADD COLUMN reject_reason TEXT"),
        ("vendor_phone",  "ALTER TABLE bills ADD COLUMN vendor_phone TEXT"),
        ("vendor_email",  "ALTER TABLE bills ADD COLUMN vendor_email TEXT"),
        # A-D23: makes the OCR read visible. NULL = not applicable (manual bill /
        # no scan); 'reading' while the extract runs; then 'read' / 'empty' / 'failed'.
        ("ocr_status",    "ALTER TABLE bills ADD COLUMN ocr_status TEXT"),
    ]:
        if _bc not in bcols:
            db.execute(_bddl)
    # S409 (D625): the lane, the fingerprint, the duplicate marks, the late month; the per-user default lane; the audit
    bcols = {r[1] for r in db.execute("PRAGMA table_info(bills)")}
    for _bc, _bddl in [
        ("lane",     "ALTER TABLE bills ADD COLUMN lane TEXT"),
        ("fp",       "ALTER TABLE bills ADD COLUMN fp TEXT"),
        ("fpc",      "ALTER TABLE bills ADD COLUMN fpc TEXT"),
        ("dup_of",   "ALTER TABLE bills ADD COLUMN dup_of INTEGER"),
        ("dup_flag", "ALTER TABLE bills ADD COLUMN dup_flag TEXT"),
        ("dup_cand", "ALTER TABLE bills ADD COLUMN dup_cand INTEGER"),
        ("dup_why",  "ALTER TABLE bills ADD COLUMN dup_why TEXT"),
        ("late_for", "ALTER TABLE bills ADD COLUMN late_for TEXT"),
        ("bill_month", "ALTER TABLE bills ADD COLUMN bill_month TEXT"),     # S435 (F-658): the month the scanning person confirmed
        ("doc_kind",      "ALTER TABLE bills ADD COLUMN doc_kind TEXT"),           # S531: 'challan' -- goods received, bill awaited
        ("challan_state", "ALTER TABLE bills ADD COLUMN challan_state TEXT"),      # S531: awaiting / joined / closed / deleted
        ("challan_of",    "ALTER TABLE bills ADD COLUMN challan_of INTEGER"),      # S531: the bill it was joined to
        ("pe_who",        "ALTER TABLE bills ADD COLUMN pe_who TEXT"),             # S544 (D719): a personal expense's person; NULL = Dr MK
        ("rescan_of",     "ALTER TABLE bills ADD COLUMN rescan_of INTEGER"),       # S618: this scan is the rescan of that bill (its old scan set aside)
    ]:
        if _bc not in bcols:
            db.execute(_bddl)
    db.execute("UPDATE bills SET lane=CASE WHEN kind='Pharmacy' THEN 'pharmacy' WHEN kind='Lab' THEN 'lab_purchase' "
               "WHEN kind='Expense' THEN 'owner_expense' WHEN kind='Document' THEN 'other_doc' ELSE 'clinic' END WHERE lane IS NULL")
    db.execute("UPDATE assets SET category='Dr MK Clinic Equipment' WHERE category='Medical Equipment'")   # S544 (D719): renamed, nothing left behind
    db.execute("CREATE TABLE IF NOT EXISTS user_lane_default(username TEXT PRIMARY KEY, lane TEXT NOT NULL, set_by TEXT, set_at TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS bill_audit(id INTEGER PRIMARY KEY, bill_id INTEGER NOT NULL, at TEXT NOT NULL, "
               "who TEXT, action TEXT NOT NULL, detail TEXT)")
    db.execute(S618_LIE_DDL)                                 # S618: how each page of a pharmacy scan lies (claude_reader.lie_pass)
    if S441 is not None:                                     # S441: scanned_by, client_token, page_of; scan_check_s441; scan_question
        S441.ensure(db)

def seed_taxonomy(db):
    """Idempotent: seed the 3 entities + their zones if not present.
    Runs on every restart; guarded by COUNT so it seeds once, then no-ops.
    Never deletes or renames — only inserts missing rows."""
    if db.execute("SELECT COUNT(*) FROM entities").fetchone()[0] == 0:
        for name, vis, srt in ENTITY_SEED:
            db.execute("INSERT INTO entities(name,visibility,sort) VALUES(?,?,?)", (name, vis, srt))
    ent = {r[1]: r[0] for r in db.execute("SELECT id,name FROM entities")}
    for ename, zones in ZONE_SEED.items():
        eid = ent.get(ename)
        if not eid:
            continue
        for i, zname in enumerate(zones):
            db.execute("INSERT OR IGNORE INTO zones(entity_id,name,sort) VALUES(?,?,?)",
                       (eid, zname, i))

def seed_picklists(db):
    """Idempotent: seed bank/card lists + backfill vendor/provider from existing
    assets. Never deletes; only inserts missing rows (UNIQUE(kind,value))."""
    for v in BANK_SEED:
        db.execute("INSERT OR IGNORE INTO pick_lists(kind,value,sort) VALUES('bank',?,0)", (v,))
    for v in CARD_SEED:
        db.execute("INSERT OR IGNORE INTO pick_lists(kind,value,sort) VALUES('card',?,0)", (v,))
    for _kind, _col in (("vendor", "vendor"), ("provider", "provider")):
        q = "SELECT DISTINCT %s FROM assets WHERE %s IS NOT NULL AND TRIM(%s)<>''" % (_col, _col, _col)
        for r in db.execute(q).fetchall():
            db.execute("INSERT OR IGNORE INTO pick_lists(kind,value,sort) VALUES(?,?,0)",
                       (_kind, (r[0] or "").strip()))

def seed_vendors(db):
    """A-D21: idempotent one-way seed of the vendors directory from the existing
    vendor pick-list (name-only rows; INSERT OR IGNORE, never deletes/renames)."""
    for r in db.execute("SELECT value FROM pick_lists WHERE kind='vendor' AND active=1").fetchall():
        nm = (r[0] or "").strip()
        if nm:
            db.execute("INSERT OR IGNORE INTO vendors(name) VALUES(?)", (nm,))

def upsert_vendor(db, name, phone=None, email=None):
    """A-D21: ensure a vendors row for `name`; fill phone/email only if empty
    (never overwrites checker-entered data). Returns vendor id or None."""
    name = (name or "").strip()
    if not name:
        return None
    db.execute("INSERT OR IGNORE INTO vendors(name) VALUES(?)", (name,))
    row = db.execute("SELECT id, phone, email FROM vendors WHERE name=?", (name,)).fetchone()
    if row is None:
        return None
    vid = row[0]
    if phone and not row[1]:
        db.execute("UPDATE vendors SET phone=? WHERE id=?", (str(phone).strip(), vid))
    if email and not row[2]:
        db.execute("UPDATE vendors SET email=? WHERE id=?", (str(email).strip(), vid))
    return vid

def next_stamp(db):
    """A-D21: monotonic bill stamp number (B-0001, B-0002, ...). Counter lives in
    settings('stamp_seq'); numbers are NEVER reused -- a rejected bill keeps its
    stamp forever (void-pair discipline)."""
    row = db.execute("SELECT value FROM settings WHERE key='stamp_seq'").fetchone()
    n = int(row[0]) + 1 if row else 1
    if row:
        db.execute("UPDATE settings SET value=? WHERE key='stamp_seq'", (str(n),))
    else:
        db.execute("INSERT INTO settings(key,value) VALUES('stamp_seq',?)", (str(n),))
    return "B-%04d" % n

def _now_ist():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

def migrate_taxonomy(apply=False):
    """One-time backfill of assets.entity_id/zone_id from the old location.
    Dry-run by default (prints the plan, changes nothing). --apply commits.
    Idempotent (only touches rows where entity_id IS NULL). Fail-loud: refuses
    to apply if any live location is missing from LOC_TAXONOMY_MAP."""
    init_db()  # guarantees tables + seed
    db = sqlite3.connect(DB_PATH); db.row_factory = sqlite3.Row
    ent = {r["name"]: r["id"] for r in db.execute("SELECT id,name FROM entities")}
    zmap = {(r["entity_id"], r["name"]): r["id"]
            for r in db.execute("SELECT id,entity_id,name FROM zones")}
    rows = db.execute("""SELECT a.id aid, l.name loc FROM assets a
                         JOIN locations l ON l.id=a.location_id
                         WHERE a.entity_id IS NULL""").fetchall()
    plan, unmapped, updates = {}, {}, []
    for r in rows:
        loc = r["loc"]
        if loc not in LOC_TAXONOMY_MAP:
            unmapped[loc] = unmapped.get(loc, 0) + 1
            continue
        en, zn = LOC_TAXONOMY_MAP[loc]
        eid = ent[en]; zid = zmap[(eid, zn)]
        plan[(en, zn)] = plan.get((en, zn), 0) + 1
        updates.append((eid, zid, r["aid"]))
    total_assets = db.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
    already = db.execute("SELECT COUNT(*) FROM assets WHERE entity_id IS NOT NULL").fetchone()[0]
    print("=== TAXONOMY BACKFILL %s ===" % ("APPLY" if apply else "DRY-RUN"))
    print("assets total: %d | already classified: %d | to backfill now: %d"
          % (total_assets, already, len(updates)))
    for (en, zn), n in sorted(plan.items()):
        print("  %-18s / %-16s <- %d" % (en, zn, n))
    if unmapped:
        print("  !! UNMAPPED LOCATIONS (backfill will be REFUSED):")
        for loc, n in unmapped.items():
            print("     %r  x%d" % (loc, n))
    if apply:
        if unmapped:
            print("REFUSED: unmapped locations present. Fix LOC_TAXONOMY_MAP first. Nothing changed.")
        elif updates:
            db.executemany("UPDATE assets SET entity_id=?, zone_id=? WHERE id=?", updates)
            db.commit()
            print("APPLIED: %d rows updated." % len(updates))
        else:
            print("Nothing to do (all rows already classified).")
    else:
        print("(dry-run: nothing changed. Re-run with --apply to commit.)")
    db.close()
    return len(updates), unmapped

# ---------------------------------------------------------------- date normalisation (A-D20)
_MONTHS_ABBR = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}

def _norm_date(s):
    """Tolerantly normalise a human-entered date to ISO YYYY-MM-DD (A-D20 keystone).
      - None / empty            -> None
      - already ISO YYYY-MM-DD  -> unchanged
      - YYYY-MM / YYYY/M        -> first of that month (YYYY-MM-01)
      - DD.MM.YYYY / DD-MM-YYYY / DD/MM/YYYY (2- or 4-digit year) -> ISO, DAY-FIRST
      - 12-Nov-26 / 12 Nov 2026 / 1 Jan 2025                      -> ISO
      - Nov 2026 / Nov-2026                                       -> first of month
    Ambiguous numeric DD/MM is read DAY-FIRST (Indian convention). A non-empty value
    that matches nothing is returned stripped-but-UNCHANGED, so no data is ever lost."""
    if s is None:
        return None
    s = str(s).strip()
    if not s:
        return None
    # already a full ISO date
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return s
    # YYYY-MM  (or YYYY/M) -> first of month
    m = re.fullmatch(r"(\d{4})[-/](\d{1,2})", s)
    if m:
        mo = int(m.group(2))
        if 1 <= mo <= 12:
            return "%04d-%02d-01" % (int(m.group(1)), mo)
        return s
    # numeric D[sep]M[sep]Y  (sep = . - /)
    m = re.fullmatch(r"(\d{1,2})[.\-/](\d{1,2})[.\-/](\d{2,4})", s)
    if m:
        a, b, ys = int(m.group(1)), int(m.group(2)), m.group(3)
        y = int(ys) + (2000 if len(ys) == 2 else 0)
        if a > 12 and b <= 12:          # a must be the day
            day, mon = a, b
        elif b > 12 and a <= 12:        # b must be the day (US-style M/D)
            day, mon = b, a
        elif a <= 12 and b <= 12:       # ambiguous -> day-first
            day, mon = a, b
        else:
            return s                    # both > 12: not a date we understand
        try:
            return datetime.date(y, mon, day).isoformat()
        except ValueError:
            return s
    # textual month: 12-Nov-26 | 12 Nov 2026 | 1 Jan 2025
    m = re.fullmatch(r"(\d{1,2})[ \-/]([A-Za-z]{3,})[ \-/](\d{2,4})", s)
    if m:
        mon = _MONTHS_ABBR.get(m.group(2)[:3].lower())
        ys = m.group(3); y = int(ys) + (2000 if len(ys) == 2 else 0)
        if mon:
            try:
                return datetime.date(y, mon, int(m.group(1))).isoformat()
            except ValueError:
                return s
        return s
    # MMM YYYY -> first of month (Nov 2026 / Nov-2026)
    m = re.fullmatch(r"([A-Za-z]{3,})[ \-/](\d{4})", s)
    if m:
        mon = _MONTHS_ABBR.get(m.group(1)[:3].lower())
        if mon:
            return "%04d-%02d-01" % (int(m.group(2)), mon)
    return s   # unrecognised: preserve exactly, lose nothing

def normalise_dates(db):
    """Idempotent, self-healing: rewrite any non-ISO bills.bill_date /
    bill_items.expiry to ISO. Only UPDATEs rows that actually change, so a clean
    DB does zero writes -- safe to run on every boot (init_db) and re-runnable."""
    n = 0
    for tbl, col in (("bills", "bill_date"), ("bill_items", "expiry")):
        for r in db.execute("SELECT id, %s FROM %s WHERE %s IS NOT NULL AND TRIM(%s)<>''"
                            % (col, tbl, col, col)).fetchall():
            rid, old = r[0], r[1]
            new = _norm_date(old)
            if new and new != old:
                db.execute("UPDATE %s SET %s=? WHERE id=?" % (tbl, col), (new, rid))
                n += 1
    return n

def _backfill_asset_from_bill(db, asset_id, bill_id):
    """A-D24: fill an asset's Supplier (vendor) / Purchased (purchase_date) from its
    linked APPROVED bill, but ONLY where the asset field is still blank -- non-clobber
    and idempotent. Returns how many fields were filled (0/1/2)."""
    if not asset_id or not bill_id:
        return 0
    b = db.execute("SELECT vendor, bill_date, status FROM bills WHERE id=?", (bill_id,)).fetchone()
    if not b or b["status"] != "approved":
        return 0
    a = db.execute("SELECT vendor, purchase_date FROM assets WHERE id=?", (asset_id,)).fetchone()
    if not a:
        return 0
    sets, vals = [], []
    if (not a["vendor"]) and b["vendor"]:
        sets.append("vendor=?"); vals.append(b["vendor"])
    if (not a["purchase_date"]) and b["bill_date"]:
        sets.append("purchase_date=?"); vals.append(_norm_date(b["bill_date"]))
    if sets:
        db.execute("UPDATE assets SET %s WHERE id=?" % ",".join(sets), (*vals, asset_id))
    return len(sets)

def backfill_asset_supplier(db):
    """A-D24 one-shot startup sweep: fill Supplier/Purchased on every bridged asset
    whose value is still blank, from its linked approved bill. Idempotent (touches
    only empties) so it is safe to run on every boot. Returns fields filled."""
    filled = 0
    for r in db.execute(
        "SELECT a.id aid, a.bill_id bid FROM assets a JOIN bills b ON b.id=a.bill_id "
        "WHERE a.bill_id IS NOT NULL AND b.status='approved' AND "
        "((a.vendor IS NULL OR a.vendor='') OR (a.purchase_date IS NULL OR a.purchase_date=''))"
    ).fetchall():
        filled += _backfill_asset_from_bill(db, r["aid"], r["bid"])
    if filled:
        db.commit()
    return filled

def init_db(seed=True):
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.executescript(SCHEMA)
    migrate(db)
    seed_taxonomy(db)
    seed_picklists(db)
    seed_vendors(db)      # A-D21: vendor directory seeded from the vendor pick-list
    normalise_dates(db)   # A-D20: self-heal any non-ISO bill_date / expiry (idempotent)
    backfill_asset_supplier(db)  # A-D24: fill Supplier/Purchased on bridged assets (idempotent)
    cur = db.execute("SELECT COUNT(*) c FROM users")
    if seed and cur.fetchone()[0] == 0:
        for u, d, r, p in [("manoj", "Dr Manoj", "owner", "change-me-manoj"),
                           ("bhawna", "Dr Bhawna", "owner", "change-me-bhawna"),
                           ("manager", "Manager", "manager", "change-me-manager")]:
            db.execute("INSERT INTO users(username,display_name,role,password_hash) VALUES(?,?,?,?)",
                       (u, d, r, generate_password_hash(p)))
        for n, v in [("NK Path", "general"), ("Clinic", "general"),
                     ("Personal - Dr Manoj", "owner_only"),
                     ("Personal - Dr Bhawna", "owner_only"), ("Home (Shared)", "owner_only")]:
            db.execute("INSERT INTO locations(name,visibility) VALUES(?,?)", (n, v))
        db.execute("INSERT INTO settings(key,value) VALUES('auth_epoch','1')")
        db.execute("INSERT INTO settings(key,value) VALUES('api_token',?)", (secrets.token_urlsafe(24),))
        db.execute("INSERT INTO settings(key,value) VALUES('secret_key',?)", (secrets.token_urlsafe(32),))
    db.commit(); db.close()

def setting(key):
    return get_db().execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()["value"]

def setting_or(key, default):
    """Safe read: returns default when the key is absent (no seed needed on an existing DB)."""
    row = get_db().execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row["value"] if row else default

def _load_secret():
    # v1.2.0 FIX: always run init_db(), not only when the file is absent.
    # gunicorn merely imports this module; if schema creation and migrate() are
    # skipped on an existing database, new tables and columns never appear and
    # every route touching them 500s. init_db() is idempotent:
    #   - executescript uses CREATE TABLE IF NOT EXISTS
    #   - migrate() checks PRAGMA table_info before each ALTER
    #   - seeding is guarded by COUNT(*)==0 on users
    init_db()
    db = sqlite3.connect(DB_PATH); db.row_factory = sqlite3.Row
    row = db.execute("SELECT value FROM settings WHERE key='secret_key'").fetchone()
    db.close()
    return row["value"]
app.secret_key = _load_secret()

# ---------------------------------------------------------------- clinic SSO
# Step 4 (Session 158): accept a valid portal `clinic_sso` cookie as login,
# mapping the SSO role to a local asset user (doctor -> owner, manager ->
# manager). The app's own username/password login + auth-epoch stay as the
# permanent fallback. If the portal secret can't be read, the shim is INERT and
# the app behaves exactly as before -- so this cannot break existing access.
import sys as _sys, json as _json
_PORTAL_DIR = os.environ.get("CLINIC_PORTAL_DIR", "/root/portal")
try:
    if _PORTAL_DIR not in _sys.path:
        _sys.path.insert(0, _PORTAL_DIR)
    import clinic_sso as _sso
    import portal_config as _pcfg
    _SSO_SECRET = getattr(_pcfg, "CLINIC_SSO_SECRET", None)
except Exception:
    _sso = None
    _SSO_SECRET = None
_SSO_STORE = os.path.join(_PORTAL_DIR, "clinic_users.json")


def _sso_epoch():
    try:
        with open(_SSO_STORE) as f:
            return int(_json.load(f).get("epoch", 1))
    except Exception:
        return None


def _sso_user():
    """A valid portal clinic_sso cookie -> a local asset user (or None).
    A-D21 explicit, FAIL-CLOSED role map:
        doctor  -> an active local 'owner' row
        manager -> an active local 'manager' row
        staff   -> a synthetic 'reception' user (no local row, no local password;
                   the portal is their only door -- epoch bump cuts them off)
        anything else -> None (no SSO entry; the app's own login is the fallback)
    Prefers a same-username local row when that row's role agrees."""
    if not _sso or not _SSO_SECRET:
        return None
    tok = request.cookies.get(_sso.COOKIE_NAME)
    if not tok:
        return None
    try:
        data = _sso.verify_token(tok, _SSO_SECRET, current_epoch=_sso_epoch())
    except Exception:
        data = None
    if not data:
        return None
    sso_role = (data.get("role") or "").strip().lower()
    uname = (data.get("user") or "").strip().lower()
    if sso_role == "staff":
        if not uname:
            return None
        return {"id": None, "username": uname, "display_name": uname.title(),
                "role": "reception", "active": 1}
    if sso_role == "doctor":
        asset_role = "owner"
    elif sso_role == "manager":
        asset_role = "manager"
    else:
        return None   # fail-closed: unrecognised role gets no SSO access
    db = get_db()
    row = None
    if uname:
        row = db.execute("SELECT * FROM users WHERE lower(username)=? AND active=1",
                         (uname,)).fetchone()
        if row is not None and row["role"] != asset_role:
            row = None
    if row is None:
        row = db.execute("SELECT * FROM users WHERE role=? AND active=1 ORDER BY id LIMIT 1",
                         (asset_role,)).fetchone()
    return row

# ---------------------------------------------------------------- auth
def current_user():
    uid, epoch = session.get("uid"), session.get("epoch")
    if uid:
        if str(epoch) != setting("auth_epoch"):
            session.clear()
        else:
            u = get_db().execute("SELECT * FROM users WHERE id=? AND active=1", (uid,)).fetchone()
            if u:
                return u
    # no valid asset session -> accept a portal clinic_sso cookie (Step 4 SSO)
    return _sso_user()

# A-D21: the ONLY endpoints a reception user may reach. Everything else 403s
# server-side, regardless of what the UI shows. Fail-closed by construction:
# a new route is reception-blocked unless deliberately added here.
RECEPTION_OK = {"intake", "intake_submit", "intake_scan_submit", "intake_slip_last",
                "intake_slip", "scanner_widget_js", "scanner_opencv_js", "scanner_full_js", "login", "logout"}      # S523: + the library; S1734: + the new scanner

def login_required(f):
    @functools.wraps(f)
    def w(*a, **k):
        u = current_user()
        if not u:
            return redirect(url_for("login", next=request.path))
        if u["role"] == "reception" and request.endpoint not in RECEPTION_OK:
            if request.endpoint == "dashboard":
                return redirect(url_for("intake"))   # friendly landing, not a 403
            abort(403)
        g.user = u
        return f(*a, **k)
    return w

def owner_required(f):
    @functools.wraps(f)
    def w(*a, **k):
        u = current_user()
        if not u:
            return redirect(url_for("login", next=request.path))
        if u["role"] != "owner":
            abort(403)
        g.user = u
        return f(*a, **k)
    return w

def checker_required(f):
    """A-D21: bills lane -- owner OR manager (the checkers). Reception and any
    other role are refused server-side."""
    @functools.wraps(f)
    def w(*a, **k):
        u = current_user()
        if not u:
            return redirect(url_for("login", next=request.path))
        if u["role"] not in ("owner", "manager"):
            abort(403)
        g.user = u
        return f(*a, **k)
    return w

def is_owner():
    return g.user["role"] == "owner"

# ---------------------------------------------------------------- visibility
def visible_assets_where():
    """SQL fragment restricting assets for managers."""
    if is_owner():
        return "1=1", []
    return ("a.hidden=0 AND l.visibility='general'", [])

def asset_or_403(aid):
    a = get_db().execute(
        "SELECT a.*, l.name loc_name, l.visibility FROM assets a JOIN locations l ON l.id=a.location_id WHERE a.id=?",
        (aid,)).fetchone()
    if not a:
        abort(404)
    if not is_owner() and (a["hidden"] or a["visibility"] == "owner_only"):
        abort(403)
    return a

def can_see_price(a):
    return is_owner() or not a["hide_price"]

def draft_or_403(did):
    d = get_db().execute("SELECT * FROM drafts WHERE id=?", (did,)).fetchone()
    if not d:
        abort(404)
    # a draft has no location or hide_price yet, so it cannot be classified:
    # creator + owners only, deliberately conservative
    if not is_owner() and d["created_by"] != g.user["id"]:
        abort(403)
    return d

# ---------------------------------------------------------------- OCR adapter
def is_image_name(name):
    """True only for browser-renderable image types (heic/doc/pdf excluded from thumbnails)."""
    return bool(name) and "." in name and name.rsplit(".", 1)[1].lower() in {"jpg", "jpeg", "png", "webp", "gif"}

def digitise_document(path, ext):
    """Return (text, status). v1.2.0 is a deliberate stub: the register must
    never depend on an external API being reachable. v1.2.1 replaces the body
    with the Sarvam Doc AI async job flow (create -> upload -> start -> poll ->
    download). Status is one of: done | failed | skipped."""
    if not SARVAM_API_KEY:
        return None, "skipped"
    if ext not in OCR_EXT:
        return None, "skipped"
    return None, "pending"   # v1.2.1 performs the call here

# ---------------------------------------------------------------- dates
def today():
    return datetime.date.today()

def due_state(due_str, threshold):
    try:
        d = datetime.date.fromisoformat(due_str)
    except Exception:
        return "", None
    delta = (d - today()).days
    if delta < 0:
        return "red", delta
    if delta <= threshold:
        return "amber", delta
    return "", delta

# ---------------------------------------------------------------- A-D24 formatting
def _inr(n):
    """Indian-grouped rupee formatter: 130003 -> '1,30,003'. Returns '' for a
    None/blank value so templates can show a dash instead of a stray number."""
    try:
        n = float(n)
    except (TypeError, ValueError):
        return ""
    neg = n < 0
    whole = int(round(abs(n)))
    s = str(whole)
    if len(s) > 3:
        last3, rest, parts = s[-3:], s[:-3], []
        while len(rest) > 2:
            parts.insert(0, rest[-2:]); rest = rest[:-2]
        if rest:
            parts.insert(0, rest)
        s = ",".join(parts) + "," + last3
    return ("-" if neg else "") + s

def _ym_human(ym):
    """'2026-08' -> 'Aug 2026'; passes anything unparseable straight through."""
    try:
        y, m = str(ym).split("-")[:2]
        return datetime.date(int(y), int(m), 1).strftime("%b %Y")
    except Exception:
        return ym

app.jinja_env.filters["inr"] = _inr

# ---------------------------------------------------------------- S440 (D640, F-662, 30-Sep-2026): the scan flow for staff
# THE OWNER: "Whatever needs to be done should be clearly mentioned in the staff scan app ... a back-to-top float on long
# pages, a prominent BACK button at the top for good navigation, and easy flow. I need this system working properly to
# shift to it." Ownership: PARENT (the asset app); declared in the Sanjeevni brief S440_SCAN_FLOW.
#   * Every page of the scan flow (intake, the stamp slip, the Purchases list, a bill, Scan lanes) carries ONE sticky bar
#     -- "← BACK" on the left (to the page the person came from, ?from=, else the portal's tile hub), the page's name on
#     the right -- and a floating up-arrow once the page has scrolled a screen.
#   * A scanning login (the portal's staff: role 'reception') sees that bar INSTEAD of the register's menu, and may now
#     open, read-only, the list of what it scanned itself and each of those bills -- the rule the intake's "My
#     submissions" and the slip have always kept (A-D21). The IMAGE of a pharmacy scan is open to every scanning login:
#     the Purchase orders screen ("Scan ka kaam") shows it beside the line a person must decide. A scanning login may
#     move a captured pharmacy scan to another lane ("Galat lane") and nothing else. Everything else stays refused.
#   * The status of a scan in staff words comes from finance's read door (/finance/porders/api/scan-status), asked with
#     the person's own portal cookie; when it cannot be asked the list simply says "Scan ho gaya".
S440_HUB_PATH = "/portal"
S440_SITE = "https://followup.dr-manoj.in"
S440_FINANCE = os.environ.get("FINANCE_LOCAL_URL", "http://127.0.0.1:8106")
S440_LIST_PATH = "/finance/porders"
S440_STAFF_LANES = ("clinic", "lab_purchase", "other_doc")     # where "Galat lane" may send a pharmacy scan
S440_PAGE = 25
SCAN_STATUS_FETCH = None      # the walk puts finance's test client here; the service asks finance over the loopback


def _safe_from(v):
    """A way back inside this site: a local path and nothing else (never another host)."""
    v = (v or "").strip()
    if v.startswith("/") and not v.startswith("//") and len(v) <= 300 and not any(c in v for c in "\\\r\n\"'<>"):
        return v
    return None


def _site(path):
    """A path of the followup site: relative when this app is reached under it (/scanapp), absolute from the assets host."""
    return path if (request.script_root or not (request.host or "").startswith("assets.")) else S440_SITE + path


def _flow(name, back=None):
    """The BACK bar of a page: where the person came from (?from=), else `back`, else the portal's tile hub."""
    frm = _safe_from(request.values.get("from"))
    return {"name": name, "back": frm or back or _site(S440_HUB_PATH), "frm": frm}


def _here(full=False):
    """This page's own address inside the site (the /scanapp prefix included): what the next page's BACK returns to."""
    return (request.script_root or "") + (request.full_path.rstrip("?") if full else request.path)


def _scanned_by_s441():
    """S441: who is scanning -- the person the shared Reception login named, else the login's own name."""
    if S441 is not None and S441.is_shared_login(g.user["username"]):
        return S441.who_name(request.cookies) or g.user["display_name"]
    return g.user["display_name"]


def _who_js_s441():
    return Markup(S441.who_script(g.user["username"])) if S441 is not None else Markup("")


def _s1101_pass_before(db, only=None):   # S1729: the first body, under the name the next layer calls
    """The after-the-fact checks (fail-soft; never in the way of a scan)."""
    if S441 is None:
        return None
    try:
        return S441.run_pass(db, only=only, upload_dir=UPLOAD_DIR)
    except Exception:
        return None


def _intake_name_s440(pf):
    """The intake's name on the BACK bar: the bill it was opened for (a "Scan karo" line), else plain "Scan"."""
    v = " ".join(str(pf.get("vendor") or "").split())
    if not v:
        return "Scan"
    out = v[:28]
    if pf.get("bill_no"):
        out += " " + str(pf["bill_no"])[:20]
    if pf.get("amount"):
        out += " · ₹" + str(pf["amount"])[:12]
    return out


def scan_reader(f):
    """The Purchases list, a bill, its scan and the re-lane: the checkers as before AND a scanning login (role
    'reception'); each route then narrows what that login may see or do. Anyone else is refused."""
    @functools.wraps(f)
    def w(*a, **k):
        u = current_user()
        if not u:
            return redirect(url_for("login", next=request.path))
        if u["role"] not in ("owner", "manager", "reception"):
            abort(403)
        g.user = u
        return f(*a, **k)
    return w


def _staff_may_see(b, image=False):
    """A scanning login sees what it scanned itself. The image of a live pharmacy scan is open to every scanning login."""
    if g.user["role"] != "reception":
        return True
    if b["submitted_by"] and b["submitted_by"] == g.user["display_name"]:
        return True
    return bool(image and (b["lane"] or KIND_LANE.get(b["kind"], "clinic")) == "pharmacy" and b["status"] != "rejected")


def _explicit_lane(db, username):
    """The lane a login was GIVEN (the owner's card or the S409 seed); None for everyone who simply opens on clinic."""
    u = (username or "").strip().lower()
    try:
        r = db.execute("SELECT lane FROM user_lane_default WHERE lower(username)=?", (u,)).fetchone()
        if r and r[0] in LANES:
            return r[0]
    except sqlite3.Error:
        pass
    return LANE_DEFAULTS.get(u)


def _scan_words(ids):
    """{scan id: {code, word, first}} from finance's read door, asked as this person. {} when it cannot be asked."""
    ids = [int(i) for i in ids][:400]
    if not ids:
        return {}
    try:
        if SCAN_STATUS_FETCH is not None:
            j = SCAN_STATUS_FETCH(ids, g.user["username"])
        else:
            import urllib.request
            tok = request.cookies.get(_sso.COOKIE_NAME) if _sso else None
            if not tok:
                return {}
            rq = urllib.request.Request(S440_FINANCE + "/finance/porders/api/scan-status?ids=" + ",".join(str(i) for i in ids),
                                        headers={"Cookie": "%s=%s" % (_sso.COOKIE_NAME, tok)})
            with urllib.request.urlopen(rq, timeout=3) as rs:
                j = json.loads(rs.read().decode("utf-8"))
        return {int(k): v for k, v in ((j or {}).get("status") or {}).items()}
    except Exception:
        return {}


def _staff_words(db, rows):
    """{bill id: (the status in staff words, 'you' when the person has something to answer)} for rows of the bills table."""
    words = _scan_words([r["id"] for r in rows if (r["lane"] or KIND_LANE.get(r["kind"], "clinic")) == "pharmacy" and r["status"] != "rejected"])
    need = {r["dup_of"] for r in rows if r["dup_of"]} | {w.get("first") for w in words.values() if w.get("first")} \
        | {r["page_of"] for r in rows if "page_of" in r.keys() and r["page_of"]}
    stamps = {}
    if need:
        for r in db.execute("SELECT id, stamp_no FROM bills WHERE id IN (%s)" % ",".join(str(int(i)) for i in need)):
            stamps[r["id"]] = r["stamp_no"]
    out = {}
    for r in rows:
        lane = r["lane"] or KIND_LANE.get(r["kind"], "clinic")
        w = words.get(r["id"]) or {}
        if "page_of" in r.keys() and r["page_of"]:                       # S441: a forgotten page, joined to its bill
            out[r["id"]] = ("Page — %s ka hissa" % (stamps.get(r["page_of"]) or ("#%d" % r["page_of"])), "")
        elif r["dup_of"]:
            out[r["id"]] = ("Doosri baar scan (%s)" % (stamps.get(r["dup_of"]) or ("#%d" % r["dup_of"])), "")
        elif r["status"] == "rejected":
            out[r["id"]] = ("Reject ho gaya", "")
        elif lane == "pharmacy":
            if w.get("code") == "dup":
                out[r["id"]] = ("Doosri baar scan (%s)" % (stamps.get(w.get("first")) or ("#%s" % w.get("first"))), "")
            else:
                out[r["id"]] = (w.get("word") or "Scan ho gaya", w.get("code") or "")
        elif lane == "clinic":
            out[r["id"]] = ("Approve ho gaya" if r["status"] == "approved" else "Manager ke paas", "")
        else:
            out[r["id"]] = ("File ho gaya", "")
    return out


S440_WORD_TPL = """{% if w[1]=='you' %}<a href="{{list_url}}" style="font-weight:700;color:#b3261e">{{w[0]}}</a>{% else %}{{w[0]}}{% endif %}"""


def _today_html(db):
    """Today's stamped papers (a scanning login: its own), each with its status in staff words -- under the intake and the slip."""
    day = datetime.date.today().isoformat()
    if g.user["role"] == "reception":
        rows = db.execute("SELECT * FROM bills WHERE submitted_by=? AND substr(submitted_at,1,10)=? ORDER BY id DESC LIMIT 60",
                          (g.user["display_name"], day)).fetchall()
    else:
        rows = db.execute("SELECT * FROM bills WHERE stamp_no IS NOT NULL AND substr(submitted_at,1,10)=? ORDER BY id DESC LIMIT 60", (day,)).fetchall()
    if not rows:
        return Markup("")
    return Markup(render_template_string("""<div class=card><h4>Aaj ke scan ({{rows|length}})</h4>
<table><tr><th>Stamp</th><th>Kab</th><th>Supplier</th><th>Status</th>{% if not staff %}<th>By</th>{% endif %}</tr>
{% for b in rows %}<tr><td><b>{% if staff and b['submitted_by']!=me %}{{b['stamp_no'] or '—'}}{% else %}<a href="{{url_for('bill_view',bid=b['id'])}}{{fq}}">{{b['stamp_no'] or '—'}}</a>{% endif %}</b></td>
<td>{{(b['submitted_at'] or '')[11:16]}}</td><td>{{b['vendor'] or '—'}}</td>
<td>{% set w=words[b['id']] %}""" + S440_WORD_TPL + """</td>
{% if not staff %}<td>{{b['scanned_by'] or b['submitted_by'] or '—'}}</td>{% endif %}</tr>{% endfor %}</table></div>""",
                                         rows=rows, words=_staff_words(db, rows), staff=(g.user["role"] == "reception"), me=g.user["display_name"],
                                         list_url=_site(S440_LIST_PATH), fq=("?from=" + _here())))


def _bills_list_staff():
    """The Purchases list of a scanning login: what it scanned itself -- its own lane, this month, 25 rows, 'aur dikhao'
    for more; each row's status in staff words; rejected rows and older drafts folded away. Read-only."""
    db = get_db()
    me = g.user["display_name"]
    this = datetime.date.today().strftime("%Y-%m")
    q = request.args.get("q", "").strip()
    lane = request.args.get("lane")
    month = request.args.get("month")
    if lane is None:
        lane = _explicit_lane(db, g.user["username"]) or ""
    if lane not in LANES:
        lane = ""
    if month is None or (month and not re.match(r"^\d{4}-\d{2}$", month)):
        month = this
    try:
        n = max(S440_PAGE, min(500, int(request.args.get("n") or S440_PAGE)))
    except ValueError:
        n = S440_PAGE
    where, params = "b.submitted_by=?", [me]
    if q:
        where += " AND (b.vendor LIKE ? OR b.bill_no LIKE ? OR b.stamp_no LIKE ?)"
        params += ["%" + q + "%"] * 3
    if lane:
        where += " AND COALESCE(b.lane,'clinic')=?"
        params.append(lane)
    allrows = db.execute("SELECT b.* FROM bills b WHERE " + where + " ORDER BY b.id DESC LIMIT 800", params).fetchall()
    # folded away, whatever the month: a rejected scan, and a draft left over from an earlier month
    old = [b for b in allrows if b["status"] == "rejected" or (b["status"] == "draft" and (b["submitted_at"] or "")[:7] < this)]
    oldids = {b["id"] for b in old}
    live = [b for b in allrows if b["id"] not in oldids and (not month or (b["submitted_at"] or "")[:7] == month)]
    rows = live[:n]
    return page("""<form method=get style="margin-bottom:10px">
<input name=q value="{{q}}" placeholder="supplier / bill no / stamp" style="max-width:210px">
<select name=lane onchange="this.form.submit()" style="width:auto;max-width:170px"><option value="">Sab lane</option>{% for k in lane_order %}<option value="{{k}}" {{'selected' if lane==k}}>{{lanes[k][0].split(' — ')[0]}}</option>{% endfor %}</select>
<select name=month onchange="this.form.submit()" style="width:auto;max-width:170px">{% for ym in months %}<option value="{{ym}}" {{'selected' if month==ym}}>{{month_label(ym)}}</option>{% endfor %}<option value="" {{'selected' if not month}}>Sab mahine</option></select>
<button class="btn small">Dhoondo</button></form>
<p><a class=btn href="{{url_for('intake')}}?from={{here|urlencode}}">📷 Scan karo</a> <span class=muted>{{'Meri lane' if lane else 'Sab lane'}} · {{month_label(month) if month else 'sab mahine'}} · {{live|length}} scan</span></p>
<table><tr><th>Stamp</th><th>Kab</th><th>Supplier</th><th>Bill no</th><th>Amount</th><th>Lane</th><th>Status</th></tr>
{% for b in rows %}<tr class=s440row><td><b><a href="{{url_for('bill_view',bid=b['id'])}}?from={{here|urlencode}}">{{b['stamp_no'] or '—'}}</a></b></td>
<td>{{(b['submitted_at'] or '')[:16]}}</td><td>{{b['vendor'] or '(padha nahi gaya)'}}</td><td>{{b['bill_no'] or '—'}}</td>
<td>{{'₹'~(b['total_amount']|inr) if b['total_amount'] is not none else '—'}}</td><td>{{lanes[b['lane'] or 'clinic'][0].split(' — ')[0]}}</td>
<td>{% set w=words[b['id']] %}""" + S440_WORD_TPL + """</td></tr>{% endfor %}</table>
{% if not rows %}<p class=muted>Is mahine is lane mein aapka koi scan nahi.</p>{% endif %}
{% if live|length > rows|length %}<p><a class="btn small" href="{{url_for('bills_list')}}?lane={{lane}}&month={{month}}&q={{q|urlencode}}&n={{n+25}}">aur dikhao ({{live|length - rows|length}} aur)</a></p>{% endif %}
{% if old %}<details class=card style="margin-top:12px"><summary style="cursor:pointer;color:#3a5a78;font-weight:600">purane drafts ({{old|length}}) ▾</summary>
<table style="margin-top:8px"><tr><th>Stamp</th><th>Kab</th><th>Supplier</th><th>Status</th></tr>
{% for b in old %}<tr><td>{{b['stamp_no'] or '—'}}</td><td>{{(b['submitted_at'] or '')[:16]}}</td><td>{{b['vendor'] or '—'}}</td><td>{% set w=words[b['id']] %}{{w[0]}}</td></tr>{% endfor %}</table></details>{% endif %}""",
                rows=rows, live=live, old=old, words=_staff_words(db, rows + old), q=q, lane=lane, month=month, n=n, lanes=LANES, lane_order=LANE_ORDER,
                months=_month_choices(), month_label=_month_label, list_url=_site(S440_LIST_PATH), here=_here(full=True),
                flow=_flow("Meri scan list"))


def _bill_view_staff(b, items):
    """A bill as a scanning login sees it: what was read, the scan, its status in staff words. No action."""
    db = get_db()
    return page("""<div class=card><div style="font-size:22px;font-weight:800;color:#1f3864">{{b['stamp_no'] or ('#'~b['id'])}}</div>
<p style="margin:6px 0"><b>{% set w=word %}""" + S440_WORD_TPL + """</b></p>
<b>Supplier:</b> {{b['vendor'] or '—'}}<br><b>Bill no:</b> {{b['bill_no'] or '—'}}<br><b>Date:</b> {{b['bill_date'] or '—'}}<br>
<b>Amount:</b> {{'₹'~(b['total_amount']|inr) if b['total_amount'] is not none else '—'}}<br>
<b>Lane:</b> {{lanes[b['lane'] or 'clinic'][0]}}<br>
<span class=muted>{{b['submitted_by'] or '—'}} · {{b['submitted_at'] or ''}}</span>
{% if b['source_stored'] %}<p><a class=btn href="{{url_for('bill_file',bid=b['id'])}}" target=_blank>📄 Scan dekho</a></p>{% endif %}</div>
{% if items %}<div class=card><h4>Items ({{items|length}})</h4><table><tr><th>Item</th><th>Qty</th><th>Amount</th></tr>
{% for it in items %}<tr><td>{{it['item_name']}}</td><td>{{it['quantity'] if it['quantity'] is not none else '—'}}</td>
<td>{{'₹%.2f'|format(it['amount']) if it['amount'] is not none else '—'}}</td></tr>{% endfor %}</table></div>{% endif %}""",
                b=b, items=items, lanes=LANES, word=_staff_words(db, [b])[b["id"]], list_url=_site(S440_LIST_PATH),
                flow=_flow("Bill " + (b["stamp_no"] or ("#%d" % b["id"])), url_for("bills_list")))


@app.route("/bills/<int:bid>/thumb")
@scan_reader
def bill_thumb(bid):
    """A small picture of the scan's first page (pdftoppm for a PDF, ImageMagick for a photo -- the S409 fingerprint's tools)."""
    b = get_db().execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
    if not b or not b["source_stored"]:
        abort(404)
    if not _staff_may_see(b, image=True) or _private_s544(b):   # S544 (F-891)
        abort(403)
    path = os.path.join(UPLOAD_DIR, b["source_stored"])
    if not os.path.exists(path):
        abort(404)
    try:
        if b["source_stored"].rsplit(".", 1)[-1].lower() == "pdf":
            p = subprocess.run(["pdftoppm", "-f", "1", "-l", "1", "-png", "-scale-to", "260", path],
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=25)
        else:
            p = subprocess.run(["convert", path + "[0]", "-auto-orient", "-thumbnail", "260x260", "png:-"],
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=25)
        raw = p.stdout
    except Exception:
        raw = b""
    if not raw or raw[:4] != b"\x89PNG":
        abort(404)
    resp = app.response_class(raw, mimetype="image/png")
    resp.headers["Cache-Control"] = "private, max-age=86400"
    return resp


# ---------------------------------------------------------------- templates
BASE = """<!doctype html><html><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Scan app &amp; assets</title><style>
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;margin:0;background:{{palette_bg}};color:#2d3742;line-height:1.45}
header{background:#3a5a78;color:#fff;padding:12px 18px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;box-shadow:0 1px 4px rgba(20,40,70,.18)}
header a{color:#dbe7f2;text-decoration:none;margin-left:15px}
header a:hover{color:#fff}
main{max-width:1080px;margin:18px auto;padding:0 14px}
h2{color:#2c4258;font-weight:600;margin:.2em 0 .5em}
h4{color:#3a5a78;margin:0 0 10px}
a{color:#3a5a78}
table{border-collapse:collapse;width:100%;background:#fff;border-radius:8px;overflow:hidden}
th,td{border:1px solid #eef1f5;padding:8px 10px;font-size:14px;text-align:left}
th{background:#f2f5f9;color:#3a5a78;font-weight:600}
.card{background:#fff;border:1px solid #e4e9ef;border-radius:10px;padding:16px;margin-bottom:16px;box-shadow:0 1px 3px rgba(20,40,70,.06)}
.amber{background:#fdf3e4}.red{background:#fbecec}
.badge{padding:2px 9px;border-radius:10px;font-size:12px;font-weight:600;white-space:nowrap}
.badge.amber{background:#c47f1a;color:#fff}.badge.red{background:#b23b3b;color:#fff}.badge.green{background:#2e7d5b;color:#fff}
input,select,textarea{padding:8px;margin:3px 0;width:100%;max-width:420px;box-sizing:border-box;border:1px solid #cfd8e3;border-radius:6px;background:#fff;font-size:14px;color:#2d3742}
input:focus,select:focus,textarea:focus{outline:none;border-color:#9db8d4;box-shadow:0 0 0 2px rgba(157,184,212,.5)}
label{font-size:13px;color:#5a6b7b;display:block;margin-top:9px}
button,.btn{background:#3a5a78;color:#fff;border:0;padding:9px 17px;border-radius:6px;cursor:pointer;text-decoration:none;display:inline-block;font-size:14px;transition:background .15s}
button:hover,.btn:hover{background:#31506c}
.btn.small{padding:4px 10px;font-size:12px}
.btn.danger{background:#b23b3b}.btn.danger:hover{background:#9c3131}
.flash{background:#fff8e6;border:1px solid #f2e3b3;color:#6b5a1a;padding:9px 13px;margin-bottom:12px;border-radius:6px}
.muted{color:#8a97a5;font-size:12px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px}
.s440bar{position:sticky;top:0;z-index:60;display:flex;align-items:center;gap:12px;background:#1f3864;color:#fff;padding:6px 10px;box-shadow:0 2px 6px rgba(0,0,0,.25)}
.s440back{display:flex;align-items:center;justify-content:center;min-height:44px;padding:0 22px;background:#fff;color:#1f3864;border-radius:9px;font-size:18px;font-weight:800;text-decoration:none;white-space:nowrap}
.s440name{margin-left:auto;font-weight:600;text-align:right;overflow:hidden;text-overflow:ellipsis}
@media (max-width:640px){.s440back{flex:1 1 auto}.s440name{flex:0 1 44%;font-size:14px}}
#s440up{position:fixed;right:14px;bottom:18px;width:48px;height:48px;border-radius:24px;border:0;background:#1f3864;color:#fff;font-size:24px;padding:0;display:none;z-index:70;box-shadow:0 2px 8px rgba(0,0,0,.35)}
.s440big{display:block;box-sizing:border-box;width:100%;text-align:center;font-size:19px;font-weight:700;padding:15px 10px;margin:10px 0 0;border-radius:10px}
</style></head><body>
{% if flow %}<div class=s440bar><a class=s440back href="{{flow.back}}">← BACK</a><span class=s440name>{{flow.name}}</span></div>{% endif %}
{% if s559bar %}{{s559bar}}{% elif not (flow and user and user['role']=='reception') %}<header><div><b>🗂 Scan app &amp; assets</b> <span class=muted style="color:#9fb3d9">v{{version}}</span></div>
<nav>{% if user %}{% if user['role']=='reception' %}<a href="{{url_for('intake')}}">Scan purchase</a>
<a href="{{url_for('logout')}}">Logout</a>{% else %}<a href="{{url_for('dashboard')}}">Dashboard</a>
<a href="{{url_for('assets_list')}}">Assets</a>
<a href="{{url_for('renewals')}}">Renewals</a>
<a href="{{url_for('drafts_list')}}">Drafts</a>
<a href="{{url_for('staff_list')}}">Staff</a>
{% if user['role'] in ('owner','manager') %}<a href="{{url_for('bills_list')}}">Purchases</a>{% endif %}
{% if user['role'] in ('owner','manager') %}<a href="{{url_for('vendors_list')}}">Vendors</a>{% endif %}
{% if user['role']=='owner' %}<a href="{{url_for('admin')}}">Admin</a>{% endif %}
<a href="{{url_for('account')}}">{{user['display_name']}}</a>
<a href="{{url_for('logout')}}">Logout</a>{% endif %}{% endif %}</nav></header>{% endif %}
<main>{% with m=get_flashed_messages() %}{% for f in m %}<div class=flash>{{f}}</div>{% endfor %}{% endwith %}
{{body}}</main>{% if flow %}<button id=s440up aria-label="back to top" onclick="window.scrollTo({top:0,behavior:'smooth'})">↑</button>
<script>window.addEventListener('scroll',function(){var b=document.getElementById('s440up');if(b){b.style.display=(window.pageYOffset>window.innerHeight)?'block':'none';}});</script>{% endif %}</body></html>"""

def page(body_tpl, **ctx):
    u = current_user()
    flow = ctx.pop("flow", None)                               # S440: a page of the scan flow carries the BACK bar and the up-arrow
    if ctx.get("lanes") is LANES and _s557_short_lanes(u):     # S557 B1: one word per lane (owner / manager pages only)
        ctx["lanes"] = LANES_SHORT_S557
    body = render_template_string(body_tpl, user=u, is_owner=(u and u["role"] == "owner"), **ctx)
    pal = setting_or("palette", DEFAULT_PALETTE)
    if pal not in PALETTES:
        pal = DEFAULT_PALETTE
    return render_template_string(BASE, user=u, body=Markup(body), version=APP_VERSION,
                                  palette_bg=PALETTES[pal][1], flow=flow, s559bar=_s559_bar(u))      # S559 item 1

# ---------------------------------------------------------------- routes: auth
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = get_db().execute("SELECT * FROM users WHERE username=? AND active=1",
                             (request.form.get("username", "").strip().lower(),)).fetchone()
        if u and check_password_hash(u["password_hash"], request.form.get("password", "")):
            session.clear()
            session["uid"] = u["id"]
            session["epoch"] = setting("auth_epoch")
            session.permanent = True
            return redirect(request.args.get("next") or url_for("dashboard"))
        flash("Invalid credentials.")
    return page("""<div class=card style="max-width:380px;margin:40px auto"><h3>Sign in</h3>
<form method=post><label>Username</label><input name=username required>
<label>Password</label><input type=password name=password required>
<br><br><button>Sign in</button></form></div>""")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/account", methods=["GET", "POST"])
@login_required
def account():
    db = get_db()
    if request.method == "POST":
        act = request.form.get("action")
        if act == "password":
            if not check_password_hash(g.user["password_hash"], request.form.get("current", "")):
                flash("Current password incorrect.")
            elif len(request.form.get("new", "")) < 8:
                flash("New password must be at least 8 characters.")
            else:
                db.execute("UPDATE users SET password_hash=? WHERE id=?",
                           (generate_password_hash(request.form["new"]), g.user["id"]))
                db.commit(); flash("Password changed.")
        elif act == "epoch" and is_owner():
            db.execute("UPDATE settings SET value=CAST(value AS INTEGER)+1 WHERE key='auth_epoch'")
            db.commit(); session.clear()
            return redirect(url_for("login"))
        return redirect(url_for("account"))
    return page("""<div class=card><h3>Account — {{user['display_name']}} ({{user['role']}})</h3>
<form method=post><input type=hidden name=action value=password>
<label>Current password</label><input type=password name=current required>
<label>New password (min 8)</label><input type=password name=new required>
<br><br><button>Change password</button></form></div>
{% if is_owner %}<div class=card><h4>Sign out everywhere</h4>
<p class=muted>Invalidates all sessions on all devices for all users (auth-epoch bump).</p>
<form method=post><input type=hidden name=action value=epoch>
<button class="btn danger">Sign out all devices</button></form></div>{% endif %}""")

# ---------------------------------------------------------------- dashboard
@app.route("/")
@login_required
def dashboard():
    db = get_db()
    where, params = visible_assets_where()
    rows = db.execute(f"""
      SELECT e.*, a.name entity_name, 'asset' AS kind FROM expiries e
        JOIN assets a ON e.entity='asset' AND a.id=e.entity_id
        JOIN locations l ON l.id=a.location_id
       WHERE e.resolved=0 AND {where}
      UNION ALL
      SELECT e.*, s.name entity_name, 'staff' AS kind FROM expiries e
        JOIN staff s ON e.entity='staff' AND s.id=e.entity_id
       WHERE e.resolved=0 AND (s.hidden=0 OR :owner=1)
      ORDER BY due_date""", dict(owner=1 if is_owner() else 0) if not params else params).fetchall() \
        if is_owner() else db.execute(f"""
      SELECT e.*, a.name entity_name, 'asset' AS kind FROM expiries e
        JOIN assets a ON e.entity='asset' AND a.id=e.entity_id
        JOIN locations l ON l.id=a.location_id
       WHERE e.resolved=0 AND {where}
      UNION ALL
      SELECT e.*, s.name entity_name, 'staff' AS kind FROM expiries e
        JOIN staff s ON e.entity='staff' AND s.id=e.entity_id
       WHERE e.resolved=0 AND s.hidden=0
      ORDER BY due_date""").fetchall()
    due = []
    for r in rows:
        state, days = due_state(r["due_date"], r["threshold_days"])
        if state:
            due.append((r, state, days))
    counts = db.execute(f"""SELECT COUNT(*) c FROM assets a JOIN locations l ON l.id=a.location_id
                            WHERE {where}""").fetchone()["c"]
    month_spend = 0
    if is_owner():
        _sd566 = _s559_desk_mod()                                    # S566 item 6: The month's own grand total, one source
        try:
            month_spend = _sd566.month_total(db, _sd566._today().strftime("%Y-%m"), True) if (_sd566 is not None and hasattr(_sd566, "month_total")) else None
        except Exception as _ex566:                                  # noqa: BLE001
            print("S566 home total: %s" % _ex566, file=_sys.stderr)
            month_spend = None
        if month_spend is None:                                      # the desk not mounted: as before
            _tym = datetime.date.today().strftime("%Y-%m")
            month_spend = db.execute(
                "SELECT COALESCE(SUM(total_amount),0) FROM bills WHERE status='approved' "
                "AND substr(bill_date,1,7)=?", (_tym,)).fetchone()[0]
    return page("""{{s559home}}{{s737home}}<h2>Dashboard</h2>
<div class=grid><div class=card><b>{{counts}}</b><br>assets visible to you</div>
<div class=card><b>{{due|length}}</b><br>items needing attention</div>
{% if is_owner %}<a class=card style="text-decoration:none;color:inherit" href="{{url_for('s551_month') if s551_on is defined else url_for('purchases')}}">
<div class=muted>💰 Spend this month</div>
<b style="font-size:22px;color:#2c4258">\u20b9{{month_spend|inr}}</b><br>
<span class=muted>{{'tap for the month, section by section' if s551_on is defined else 'tap for consumption & rate history'}}</span></a>{% endif %}</div>
{% if is_owner and s551_switches_card is defined %}{{ s551_switches_card() }}{% endif %}
<div class=card><h3>Renewals & expiries due</h3>
{% if not due %}<p class=muted>Nothing amber or red. All clear.</p>{% else %}
<table><tr><th>Item</th><th>What</th><th>Due</th><th>Status</th></tr>
{% for r,state,days in due %}<tr class={{state}}>
<td>{% if r['kind']=='asset' %}<a href="{{url_for('asset_view',aid=r['entity_id'])}}">{{r['entity_name']}}</a>{% else %}{{r['entity_name']}} (staff){% endif %}</td>
<td>{{r['label']}}</td><td>{{r['due_date']}}</td>
<td><span class="badge {{state}}">{{'overdue' if days<0 else (days|string)+' days'}}</span></td>
</tr>{% endfor %}</table>{% endif %}</div>""", due=due, counts=counts, month_spend=month_spend, s559home=_s559_home(g.user), s737home=_s737_home(g.user))      # S559 item 2

# ---------------------------------------------------------------- assets
@app.route("/assets")
@login_required
def assets_list():
    """Grouped index: by LOCATION (assets always carry a location_id, so every
    asset lands in a real, labelled section). Visibility gate + facets + search
    unchanged; the unclassified bucket sorts last so nothing is ever hidden."""
    where, params = visible_assets_where()
    q = request.args.get("q", "").strip()
    # A.4c: cascading facets (Entity -> Zone -> Category / Kind / Status)
    f_ent = request.args.get("f_ent", type=int)
    f_zone = request.args.get("f_zone", type=int)
    f_cat = request.args.get("f_cat", "").strip()
    f_kind = request.args.get("f_kind", "").strip()
    f_status = request.args.get("f_status", "").strip()
    doc_sub = ("(SELECT COUNT(*) FROM attachments at WHERE at.entity='asset' "
               "AND at.entity_id=a.id AND at.document_text LIKE ?)")
    cols = ("a.*, l.name loc_name, en.name ent_name, en.sort ent_sort, "
            "zn.name zone_name, zn.sort zone_sort")
    joins = ("FROM assets a JOIN locations l ON l.id=a.location_id "
             "LEFT JOIN entities en ON en.id=a.entity_id LEFT JOIN zones zn ON zn.id=a.zone_id")
    db = get_db()
    # facet OPTIONS from the VISIBLE set only (never leak owner-only names; never offer empty filters)
    ent_opts = db.execute(
        f"SELECT DISTINCT en.id id, en.name name {joins} WHERE {where} AND en.id IS NOT NULL "
        "ORDER BY en.sort, en.name", list(params)).fetchall()
    zwhere = where + (" AND a.entity_id=?" if f_ent else "")
    zparams = list(params) + ([f_ent] if f_ent else [])
    zone_opts = db.execute(
        f"SELECT DISTINCT zn.id id, zn.name name {joins} WHERE {zwhere} AND zn.id IS NOT NULL "
        "ORDER BY zn.sort, zn.name", zparams).fetchall()
    def _facet_vals(col):
        return [r["v"] for r in db.execute(
            f"SELECT DISTINCT {col} v {joins} WHERE {where} AND {col} IS NOT NULL AND {col}<>'' "
            "ORDER BY v", list(params))]
    cat_opts = _facet_vals("a.category")
    kind_opts = _facet_vals("a.kind")
    status_opts = _facet_vals("a.status")
    # changing entity resets a now-invalid zone selection
    zone_opts, s559_zids, f_zone = _s559_zone_once(zone_opts, f_zone)      # S559 item 9: one option per name
    # facet WHERE
    fclauses, fparams = [], []
    if f_ent:
        fclauses.append("a.entity_id=?"); fparams.append(f_ent)
    if f_zone:
        fclauses.append("a.zone_id IN (%s)" % ",".join("?" * len(s559_zids))); fparams.extend(s559_zids)      # S559 item 9
    if f_cat:
        fclauses.append("a.category=?"); fparams.append(f_cat)
    if f_kind:
        fclauses.append("a.kind=?"); fparams.append(f_kind)
    if f_status:
        fclauses.append("a.status=?"); fparams.append(f_status)
    facet_sql = "".join(" AND " + c for c in fclauses)
    # S1779 (his 'Yes' 05:13 1-Jan-2027): this page lists machines. The entries that are papers, licences or a consumables purchase stand
    # behind one line at its foot (?papers=1); a search or a filter still finds them. Nothing is deleted; every link to them as before.
    s1779_not = "(COALESCE(a.category,'')='Document / Licence' OR COALESCE(a.kind,'Asset')='Consumable')"
    s1779_papers = request.args.get("papers") == "1"
    s1779_plain = not (q or fclauses)
    s1779_n = db.execute(f"SELECT COUNT(*) {joins} WHERE {where} AND {s1779_not}", list(params)).fetchone()[0] if s1779_plain else 0
    if s1779_plain:
        facet_sql += " AND " + ("" if s1779_papers else "NOT ") + s1779_not
    if q:
        sql = f"SELECT {cols}, {doc_sub} doc_hit {joins} WHERE {where}{facet_sql}"
        mp = [f"%{q}%"] + list(params) + fparams
        sql += (" AND (a.name LIKE ? OR a.vendor LIKE ? OR a.serial_no LIKE ?"
                " OR EXISTS(SELECT 1 FROM attachments at2 WHERE at2.entity='asset'"
                " AND at2.entity_id=a.id AND at2.document_text LIKE ?))")
        mp += [f"%{q}%"] * 4
    else:
        sql = f"SELECT {cols}, 0 doc_hit {joins} WHERE {where}{facet_sql}"
        mp = list(params) + fparams
    sql += " ORDER BY a.name"
    rows = db.execute(sql, mp).fetchall()

    # due-soon state per visible asset (worst of its unresolved expiries)
    due_by_asset = {}
    ids = [a["id"] for a in rows]
    if ids:
        qm = ",".join("?" * len(ids))
        for e in get_db().execute(
                "SELECT entity_id, due_date, threshold_days FROM expiries "
                "WHERE entity='asset' AND resolved=0 AND entity_id IN (%s)" % qm, ids):
            st, days = due_state(e["due_date"], e["threshold_days"])
            if not st:
                continue
            rank = 2 if st == "red" else 1
            cur = due_by_asset.get(e["entity_id"])
            if not cur or rank > cur[0]:
                due_by_asset[e["entity_id"]] = (rank, st, days)

    # group by LOCATION (populated for every asset via location_id); the
    # unclassified "\u2014" bucket, if any, always sorts last.
    groups = {}
    for a in rows:
        ln = a["loc_name"] or "\u2014"
        g = groups.setdefault(ln, {"rows": [], "amber": 0, "red": 0})
        g["rows"].append(a)
        d = due_by_asset.get(a["id"])
        if d:
            g["red" if d[1] == "red" else "amber"] += 1
    ordered = []
    for ln, g in sorted(groups.items(), key=lambda kv: (kv[0] == "\u2014", kv[0].lower())):
        ordered.append((ln, len(g["rows"]), g["amber"], g["red"], g["rows"]))

    return page("""<h2>Assets</h2>
<form method=get style="margin-bottom:10px">
<input name=q value="{{q}}" placeholder="search name / vendor / serial / document text" style="max-width:240px">
<select name=f_ent onchange="this.form.submit()" style="width:auto;max-width:150px"><option value="">Entity: all</option>{% for e in ent_opts %}<option value="{{e['id']}}" {{'selected' if e['id']==f_ent}}>{{e['name']}}</option>{% endfor %}</select>
<select name=f_zone onchange="this.form.submit()" style="width:auto;max-width:140px"><option value="">Zone: all</option>{% for z in zone_opts %}<option value="{{z['id']}}" {{'selected' if z['id']==f_zone}}>{{z['name']}}</option>{% endfor %}</select>
<select name=f_cat onchange="this.form.submit()" style="width:auto;max-width:160px"><option value="">Category: all</option>{% for c in cat_opts %}<option {{'selected' if c==f_cat}}>{{c}}</option>{% endfor %}</select>
<select name=f_kind onchange="this.form.submit()" style="width:auto;max-width:120px"><option value="">Kind: all</option>{% for k in kind_opts %}<option {{'selected' if k==f_kind}}>{{k}}</option>{% endfor %}</select>
<select name=f_status onchange="this.form.submit()" style="width:auto;max-width:130px"><option value="">Status: all</option>{% for s in status_opts %}<option {{'selected' if s==f_status}}>{{s}}</option>{% endfor %}</select>
<button class="btn small">Search</button>{% if q or f_ent or f_zone or f_cat or f_kind or f_status %} <a class="btn small" href="{{url_for('assets_list')}}">clear</a>{% endif %}</form>
<p><a class=btn href="{{url_for('asset_edit')}}">+ Add asset</a>
<a class="btn small" href="{{url_for('drafts_list')}}">\U0001F4F7 Scan first (Drafts)</a></p>
{% for loc_name, cnt, amber, red, rows in ordered %}
<details open><summary style="font-size:16px;font-weight:bold;cursor:pointer;padding:8px 0;color:#1f3864">{{loc_name}} <span class=muted>({{cnt}})</span>{% if red %} <span class="badge red">{{red+amber}} due</span>{% elif amber %} <span class="badge amber">{{amber}} due</span>{% endif %}</summary>
<table style="margin:4px 0 10px"><tr><th>Name</th><th>Category</th><th>Serial</th><th>Supplier</th><th>Purchased</th><th>Status</th><th>Contract</th></tr>
{% for a in rows %}<tr><td><a href="{{url_for('asset_view',aid=a['id'])}}">{{a['name']}}</a>{% if a['hidden'] %} <span class=muted>(hidden)</span>{% endif %}{% if a['doc_hit'] %}<br><span class=muted>\u21b3 matched in attached document</span>{% endif %}</td>
<td>{{a['category']}}</td><td>{{a['serial_no'] or '\u2014'}}</td><td>{{a['vendor'] or '\u2014'}}</td><td>{{a['purchase_date'] or '\u2014'}}</td><td>{{a['status']}}</td>
<td>{{a['contract_type']|s566_contract}}{% set d = due.get(a['id']) %}{% if d %} <span class="badge {{d[1]}}">{{'overdue' if d[2]<0 else (d[2]|string)+'d'}}</span>{% endif %}</td></tr>
{% endfor %}</table>
</details>
{% endfor %}
{% if not ordered %}<p class=muted>No assets{{' match your search' if q else ''}}.</p>{% endif %}{% if s1779_papers and s1779_plain %}<p id=s1779><a href="{{url_for('assets_list')}}">← Back to the machines</a></p>{% elif s1779_n %}<p id=s1779 class=muted>{{s1779_n}} entr{{'y is a paper or licence' if s1779_n == 1 else 'ies are papers or licences'}}, not machines — <a href="{{url_for('assets_list', papers=1)}}">see them</a></p>{% endif %}""",
        ordered=ordered, q=q, due=due_by_asset, s1779_n=s1779_n, s1779_papers=s1779_papers, s1779_plain=s1779_plain,
        ent_opts=ent_opts, zone_opts=zone_opts, cat_opts=cat_opts, kind_opts=kind_opts,
        status_opts=status_opts, f_ent=f_ent, f_zone=f_zone, f_cat=f_cat, f_kind=f_kind, f_status=f_status)

@app.route("/renewals")
@login_required
def renewals():
    db = get_db()
    _s557_heal(db)                                               # S557 A5: the covers' and parts' reminders
    show_all = request.args.get("all")
    where, params = visible_assets_where()
    rows = db.execute(f"""
        SELECT e.label, e.due_date, e.threshold_days, a.id aid, a.name aname, a.contract_type s559_ct,
               en.name ent_name, en.sort ent_sort
          FROM expiries e
          JOIN assets a ON e.entity='asset' AND a.id=e.entity_id
          JOIN locations l ON l.id=a.location_id
          LEFT JOIN entities en ON en.id=a.entity_id
         WHERE e.resolved=0 AND {where}
         ORDER BY COALESCE(en.sort, 9999), en.name, e.due_date""", params).fetchall()
    groups = {}
    for r in rows:
        st, days = due_state(r["due_date"], r["threshold_days"])
        if not show_all and not st:
            continue
        en = r["ent_name"] or "Unclassified"
        es = r["ent_sort"] if r["ent_sort"] is not None else 9999
        groups.setdefault(en, {"sort": es, "items": []})["items"].append((r, st, days))
    ordered = sorted(groups.items(), key=lambda kv: (kv[1]["sort"], kv[0]))
    # A-D20: consumable expiries from the purchase ledger, surfaced here too (owner only)
    consum = []
    if is_owner():
        for r in db.execute(
                "SELECT bi.item_name, bi.batch, bi.expiry, b.vendor, b.id bid "
                "FROM bill_items bi JOIN bills b ON b.id=bi.bill_id "
                "WHERE b.status='approved' AND bi.expiry IS NOT NULL "
                "AND TRIM(bi.expiry)<>'' ORDER BY bi.expiry").fetchall():
            st, days = due_state(r["expiry"], THRESHOLD_DEFAULT)
            if not show_all and not st:
                continue
            consum.append((r, st, days))
    return page("""<h2>Renewals &amp; warranties</h2>
<p class=muted>{{ 'All upcoming' if show_all else 'Due soon (amber / overdue)' }} \u00b7
{% if show_all %}<a href="{{url_for('renewals')}}">due soon only</a>{% else %}<a href="{{url_for('renewals', all=1)}}">show all upcoming</a>{% endif %}</p>
{% set d664w = d664_warranty_card() if d664_warranty_card is defined else '' %}{% set s571b = s571_battery_card(show_all) if s571_battery_card is defined else '' %}{% set s890t = s890_top(show_all) if s890_top is defined else '' %}{% set s890s = s890_staff(show_all) if s890_staff is defined else '' %}{% if not ordered and not consum and not d664w and not s571b and not s890t and not s890s %}<p class=muted>Nothing {{'to show.' if show_all else 'due soon. All clear.'}}</p>{% endif %}
{{ s890t }}
{% for ent_name, g in ordered %}
<div class=card><h3 style="color:#1f3864">{{ent_name}} <span class=muted>({{g['items']|length}})</span></h3>
<table><tr><th>Asset</th><th>Kind</th><th>What</th><th>Due</th><th>Status</th></tr>
{% for r,state,days in g['items'] %}<tr class="{{state}}">
<td><a href="{{url_for('asset_view',aid=r['aid'])}}">{{r['aname']}}</a></td>
<td>{{s559_kind(r['label'], r['s559_ct'])}}</td><td>{{r['label']}}</td><td>{{r['due_date']|s559_dmy}}</td>
<td>{% if state %}<span class="badge {{state}}">{{'overdue' if days<0 else (days|string)+' days'}}</span>{% elif days is not none %}<span class=muted>{{days}} days</span>{% else %}<span class=muted>\u2014</span>{% endif %}</td>
</tr>{% endfor %}</table></div>
{% endfor %}
{{ d664w }}
{{ s890s }}
{{ s571b }}
{% if consum %}<div class=card><h3 style="color:#1f3864">Consumables expiring <span class=muted>({{consum|length}})</span></h3>
<table><tr><th>Item</th><th>Batch</th><th>Expiry</th><th>Status</th><th>Vendor</th></tr>
{% for r,state,days in consum %}<tr class="{{state}}">
<td><a href="{{url_for('bill_view',bid=r['bid'])}}">{{r['item_name']}}</a></td>
<td>{{r['batch'] or '\u2014'}}</td><td>{{r['expiry']|s559_dmy}}</td>
<td>{% if state %}<span class="badge {{state}}">{{'expired' if days<0 else (days|string)+' days'}}</span>{% elif days is not none %}<span class=muted>{{days}} days</span>{% else %}<span class=muted>\u2014</span>{% endif %}</td>
<td>{{r['vendor'] or '\u2014'}}</td></tr>{% endfor %}</table></div>{% endif %}""",
        ordered=ordered, show_all=bool(show_all), consum=consum)


def locations_for_user():
    if is_owner():
        return get_db().execute("SELECT * FROM locations ORDER BY id").fetchall()
    return get_db().execute("SELECT * FROM locations WHERE visibility='general' ORDER BY id").fetchall()

# ---------------------------------------------------------------- Wave A helpers
ENTITY_DEFAULT_LOC = {"Dr Manoj Clinic": "Clinic", "NK Pathology": "NK Path",
                      "Personal": "Personal - Dr Manoj"}

def entities_for_user():
    if is_owner():
        return get_db().execute("SELECT * FROM entities ORDER BY sort, name").fetchall()
    return get_db().execute(
        "SELECT * FROM entities WHERE visibility='general' ORDER BY sort, name").fetchall()

def zones_by_entity():
    m = {}
    for z in get_db().execute("SELECT id, entity_id, name FROM zones ORDER BY sort, name"):
        m.setdefault(z["entity_id"], []).append([z["id"], z["name"]])
    return m

def entity_visible_or_403(eid):
    e = get_db().execute("SELECT * FROM entities WHERE id=?", (eid,)).fetchone()
    if not e or (not is_owner() and e["visibility"] != "general"):
        abort(403)
    return e

def entity_default_location_id(entity_name):
    db = get_db()
    nm = ENTITY_DEFAULT_LOC.get(entity_name)
    if nm:
        r = db.execute("SELECT id FROM locations WHERE name=?", (nm,)).fetchone()
        if r:
            return r["id"]
    r = db.execute("SELECT id FROM locations ORDER BY id LIMIT 1").fetchone()
    return r["id"] if r else None

def pick(kind):
    return [r["value"] for r in get_db().execute(
        "SELECT value FROM pick_lists WHERE kind=? AND active=1 ORDER BY sort, value", (kind,))]

def add_pick(kind, value):
    value = (value or "").strip()
    if value:
        get_db().execute(
            "INSERT OR IGNORE INTO pick_lists(kind,value,sort) VALUES(?,?,0)", (kind, value))

def _s625_keep_day(a, col, ym01):
    """S625 (F-976): the form's month / year dropdowns give YYYY-MM-01; an edit that keeps the same month and year keeps the day the
    record had (a purchase of 28-04-2026 stays 28-04, never 01-04). A new record, or a changed month, takes the dropdowns' value."""
    try:
        old = (a[col] or "") if a is not None else ""
    except (IndexError, KeyError):
        old = ""
    if ym01 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", old) and old[:7] == ym01[:7]:
        return old
    return ym01


def compose_ym(y, m):
    y = (y or "").strip(); m = (m or "").strip()
    if _YEAR_RE.fullmatch(y) and _MON_RE.fullmatch(m):
        return "%s-%s-01" % (y, m)
    return None

def split_ym(date_str):
    if date_str and re.match(r"^\d{4}-\d{2}", date_str):
        return date_str[:4], date_str[5:7]
    return "", ""

def add_months(date_str, n):
    try:
        d = datetime.date.fromisoformat(date_str)
    except Exception:
        return None
    total = d.year * 12 + (d.month - 1) + int(n)
    y, mo = divmod(total, 12)
    return "%04d-%02d-01" % (y, mo + 1)

def year_choices():
    y = today().year
    return [str(x) for x in range(y - 20, y + 8)]

FORM_TEMPLATE = """<h2>{{'Edit' if a else 'New'}} asset</h2>
{% if draft %}<div class=card style="background:#eef5ff">📄 <b>{{draft['orig_name']}}</b>
<a class="btn small" href="{{url_for('draft_preview',did=draft['id'])}}" target=_blank>Open document</a>
<div class=muted>This document attaches to the asset when you save.</div></div>{% endif %}
<div class=card><form method=post>
{% if draft %}<input type=hidden name=draft_id value={{draft['id']}}>{% endif %}
{% if pf.get('bill_item_id') %}<input type=hidden name=bill_item_id value="{{pf['bill_item_id']}}">{% endif %}
<label>Kind</label>
<select name=kind id=kind>{% for k in kinds %}<option value="{{k}}" {{'selected' if (a and a['kind']==k) or (not a and k=='Asset')}} {{'disabled' if k!='Asset'}}>{{k}}{{' (Phase D)' if k!='Asset'}}</option>{% endfor %}</select>
<label>Name*</label><input name=name value="{{a['name'] if a else pf.get('name','')}}" required>
<label>Entity</label>
<select name=entity_id id=entity onchange="fillZones()">{% for e in ents %}<option value="{{e['id']}}" {{'selected' if a and a['entity_id']==e['id']}}>{{e['name']}}{{' 🔒' if e['visibility']=='owner_only'}}</option>{% endfor %}</select>
<label>Zone <span class=muted>(area within the entity, e.g. Reception, OT)</span></label><select name=zone_id id=zone></select>
<label>Category</label><select name=category>{% for c in cats %}<option {{'selected' if a and a['category']==c}}>{{c}}</option>{% endfor %}</select>
<label>Purchase month / year</label>
<div style="display:flex;gap:6px;max-width:420px">
<select name=purchase_month id=pmonth style="flex:1">{% for mv,ml in months %}<option value="{{mv}}" {{'selected' if pm==mv}}>{{ml}}</option>{% endfor %}</select>
<select name=purchase_year id=pyear style="flex:1"><option value="">— year —</option>{% for y in years %}<option {{'selected' if py==y}}>{{y}}</option>{% endfor %}</select></div>
{% if not a or can_price %}<label>Purchase price (₹)</label><input type=number step=0.01 name=price oninput="emiRecalc()" value="{{a['price'] or '' if a else pf.get('price','')}}">{% endif %}
<label>Vendor</label>
<select onchange="if(this.value){document.getElementById('vendor_in').value=this.value}" style="max-width:200px"><option value="">— pick existing —</option>{% for v in vendors %}<option>{{v}}</option>{% endfor %}</select>
<input id=vendor_in name=vendor placeholder="or type a new vendor" value="{{a['vendor'] or '' if a else pf.get('vendor','')}}">
<label>Vendor phone</label><input name=vendor_phone value="{{a['vendor_phone'] or '' if a else ''}}">
<label>Serial / model no.</label><input name=serial_no value="{{a['serial_no'] or '' if a else pf.get('serial_no','')}}">
<label>Status</label><select name=status>{% for s in sts %}<option {{'selected' if a and a['status']==s}}>{{s}}</option>{% endfor %}</select>
<hr><label style="font-weight:bold;color:#1f3864">Contract / warranty</label>
<label>Contract type</label><select name=contract_type id=ctype onchange="ctypeChange()">{% for c in cts %}<option {{'selected' if a and a['contract_type']==c}}>{{c}}</option>{% endfor %}</select>
<div id=contractdetail>
<div id=amconly>
<label>Service provider</label>
<select onchange="if(this.value){document.getElementById('provider_in').value=this.value}" style="max-width:200px"><option value="">— pick existing —</option>{% for p in providers %}<option>{{p}}</option>{% endfor %}</select>
<input id=provider_in name=provider placeholder="or type a new provider" value="{{a['provider'] or '' if a else ''}}">
{% if not a or can_price %}<label>Contract cost (₹/yr)</label><input type=number step=0.01 name=contract_cost value="{{a['contract_cost'] or '' if a else ''}}">{% endif %}
<label>Preventive-maintenance visits included in contract</label><input type=number name=pm_count min=0 placeholder="e.g. 4 per year" value="{{a['pm_count'] or '' if a else ''}}">
</div>
<label id=periodlabel>Contract term</label>
<select name=contract_period id=period onchange="periodChange()">{% for pv,pl in periods %}<option value="{{pv}}" {{'selected' if a and a['contract_period']==pv}}>{{pl}}</option>{% endfor %}</select>
<div id=coverwrap><label>Coverage start month / year <span class=muted>(defaults to purchase)</span></label>
<div style="display:flex;gap:6px;max-width:420px">
<select name=coverage_month style="flex:1">{% for mv,ml in months %}<option value="{{mv}}" {{'selected' if cm==mv}}>{{ml}}</option>{% endfor %}</select>
<select name=coverage_year style="flex:1"><option value="">— year —</option>{% for y in years %}<option {{'selected' if cy==y}}>{{y}}</option>{% endfor %}</select></div></div>
<div id=customwrap><label>Warranty till (exact date)</label><input type=date name=warranty_till value="{{exp['Warranty']['due_date'] if 'Warranty' in exp else ''}}">
<label>Contract renewal date (exact date)</label><input type=date name=renewal_date value="{{exp['Contract renewal']['due_date'] if 'Contract renewal' in exp else ''}}"></div>
</div>
<label>Reminder threshold (days before due; default 60)</label><input type=number name=threshold_days value="{{thr}}">
{% if not a or can_price %}<hr><label style="font-weight:bold;color:#1f3864">Payment (record only)</label>
<label>Paid via</label><select name=payment_method id=paymethod onchange="payChange()">{% for pmx in pay_methods %}<option value="{{pmx}}" {{'selected' if a and a['payment_method']==pmx}}>{{pmx or '—'}}</option>{% endfor %}</select>
<div id=acctwrap><label id=acctlabel>Bank</label>
<select id=payacctsel onchange="if(this.value){document.getElementById('pay_account_in').value=this.value}" style="max-width:200px"></select>
<input id=pay_account_in name=pay_account placeholder="or type a new one" value="{{a['pay_account'] or '' if a else ''}}"></div>
<div id=chequewrap style="display:none"><label>Cheque number</label><input name=cheque_no value="{{a['pay_ref'] or '' if a else ''}}" placeholder="cheque no.">
<label>Cheque date</label><input type=date name=pay_date value="{{a['pay_date'] or '' if a else ''}}"></div>
<div id=upiwrap style="display:none"><label>UPI reference <span class=muted>(optional)</span></label><input name=upi_ref value="{{a['pay_ref'] or '' if a else ''}}" placeholder="UPI txn ref"></div>
<div id=emiopt><label><input type=checkbox name=emi id=emi style="width:auto" {{'checked' if a and a['emi']}} onchange="emiCheck()"> Paid in EMIs</label></div>
<div id=emiwrap><div style="display:flex;gap:6px;max-width:420px">
<input type=number name=emi_count placeholder="no. of instalments" value="{{a['emi_count'] or '' if a else ''}}" oninput="emiRecalc()" style="flex:1">
<input type=number step=0.01 name=emi_amount placeholder="₹ per instalment (auto)" value="{{a['emi_amount'] or '' if a else ''}}" oninput="emiAuto=false" style="flex:1"></div>
<label>EMI start month / year <span class=muted>(defaults to purchase)</span></label><div style="display:flex;gap:6px;max-width:420px">
<select name=emi_month id=emimonth style="flex:1">{% for mv,ml in months %}<option value="{{mv}}" {{'selected' if em==mv}}>{{ml}}</option>{% endfor %}</select>
<select name=emi_year id=emiyear style="flex:1"><option value="">— year —</option>{% for y in years %}<option {{'selected' if ey==y}}>{{y}}</option>{% endfor %}</select></div>
<div class=muted id=emiend></div></div>{% endif %}
{% if not a %}<hr><label>Make identical copies <span class=muted>(one form -> N separate records, for bulk-bought items; max {{max_copies}})</span></label>
<input type=number name=make_copies value=1 min=1 max={{max_copies}} style="max-width:120px">{% endif %}
<label>Notes</label><textarea name=notes rows=3>{{a['notes'] or '' if a else pf.get('notes','')}}</textarea>
{% if is_owner %}<label><input type=checkbox name=hidden style="width:auto" {{'checked' if a and a['hidden']}}> Hide entire asset from manager</label>
<label><input type=checkbox name=hide_price style="width:auto" {{'checked' if a and a['hide_price']}}> Hide price & invoices from manager</label>{% endif %}
<br><button>Save</button></form></div>
<script>
var ZONES = {{zmap_json}};
var CUR_ZONE = {{ a['zone_id'] if a and a['zone_id'] else 'null' }};
var BANKS = {{banks_json}};
var CARDS = {{cards_json}};
var emiAuto = {{ 'false' if a and a['emi_amount'] else 'true' }};
function fillZones(){
  var e=document.getElementById('entity'), z=document.getElementById('zone');
  var list=ZONES[e.value]||[]; z.innerHTML='';
  for(var i=0;i<list.length;i++){var o=document.createElement('option');o.value=list[i][0];o.textContent=list[i][1];if(list[i][0]==CUR_ZONE)o.selected=true;z.appendChild(o);}
}
function ctypeChange(){
  var el=document.getElementById('ctype'); if(!el) return; var t=el.value;
  var det=document.getElementById('contractdetail'), amc=document.getElementById('amconly'), pl=document.getElementById('periodlabel');
  if(t=='None'){ if(det) det.style.display='none'; return; }
  if(det) det.style.display='block';
  if(t=='Warranty only'){ if(amc) amc.style.display='none'; if(pl) pl.textContent='Warranty period'; }
  else { if(amc) amc.style.display='block'; if(pl) pl.textContent='Contract term'; }
  periodChange();
}
function periodChange(){
  var el=document.getElementById('period'); if(!el) return; var p=el.value;
  var cw=document.getElementById('customwrap'), ov=document.getElementById('coverwrap');
  if(cw) cw.style.display=(p=='custom')?'block':'none';
  if(ov) ov.style.display=(p=='custom'||p=='none')?'none':'block';
}
function fillAccts(){
  var mEl=document.getElementById('paymethod'), sel=document.getElementById('payacctsel');
  if(!mEl||!sel) return; var m=mEl.value;
  var list=(m=='Bank transfer'||m=='Cheque')?BANKS:((m=='Credit Card')?CARDS:[]);
  var lbl=document.getElementById('acctlabel'); if(lbl) lbl.textContent=(m=='Credit Card')?'Card':'Bank';
  sel.innerHTML=''; var ph=document.createElement('option'); ph.value=''; ph.textContent='- pick existing -'; sel.appendChild(ph);
  for(var i=0;i<list.length;i++){var o=document.createElement('option');o.textContent=list[i];sel.appendChild(o);}
}
function payChange(){
  var mEl=document.getElementById('paymethod'); if(!mEl) return; var m=mEl.value;
  var acct=(m=='Bank transfer'||m=='Cheque'||m=='Credit Card');
  var aw=document.getElementById('acctwrap'); if(aw) aw.style.display=acct?'block':'none';
  var cq=document.getElementById('chequewrap'); if(cq) cq.style.display=(m=='Cheque')?'block':'none';
  var up=document.getElementById('upiwrap'); if(up) up.style.display=(m=='UPI')?'block':'none';
  var eo=document.getElementById('emiopt'); if(eo) eo.style.display=(m=='Bank transfer'||m=='Credit Card')?'block':'none';
  fillAccts(); emiSync();
}
function emiSync(){ var e=document.getElementById('emi'), ew=document.getElementById('emiwrap'); if(ew) ew.style.display=(e&&e.checked)?'block':'none'; emiRecalc(); }
function emiCheck(){
  var e=document.getElementById('emi');
  if(e&&e.checked){
    var ey=document.getElementById('emiyear'), em=document.getElementById('emimonth');
    var py=document.getElementById('pyear'), pm=document.getElementById('pmonth');
    if(ey&&!ey.value&&py&&py.value){ ey.value=py.value; if(em&&pm) em.value=pm.value; }
  }
  emiSync();
}
function emiRecalc(){
  var cf=document.querySelector('[name=emi_count]'); if(!cf) return; var cnt=parseInt(cf.value||'0');
  var prf=document.querySelector('[name=price]'); var pr=prf?parseFloat(prf.value||'0'):0;
  var amt=document.querySelector('[name=emi_amount]');
  if(emiAuto && amt && cnt>0 && pr>0){ amt.value=Math.round(pr/cnt); }
  var syEl=document.getElementById('emiyear'), smEl=document.getElementById('emimonth');
  var sy=syEl?syEl.value:'', sm=smEl?smEl.value:'';
  var out=document.getElementById('emiend');
  if(out){ if(cnt>0&&sy&&sm){ var idx=(parseInt(sy)*12+(parseInt(sm)-1))+(cnt-1); var yy=Math.floor(idx/12), mm=(idx%12)+1; out.textContent='Last instalment: '+yy+'-'+('0'+mm).slice(-2); } else { out.textContent=''; } }
}
fillZones(); ctypeChange(); payChange();
</script>"""

@app.route("/assets/new", methods=["GET", "POST"])

@app.route("/assets/<int:aid>/edit", methods=["GET", "POST"])
@login_required
def asset_edit(aid=None):
    db = get_db()
    a = asset_or_403(aid) if aid else None
    if request.method == "POST":
        f = request.form
        # --- resolve entity/zone/location + visibility (new cascade path OR legacy) ---
        eid = f.get("entity_id", type=int)
        zid = f.get("zone_id", type=int)
        if eid:
            ent = entity_visible_or_403(eid)
            if zid:
                zrow = db.execute("SELECT id FROM zones WHERE id=? AND entity_id=?",
                                  (zid, eid)).fetchone()
                if not zrow:
                    zid = None
            loc_id = entity_default_location_id(ent["name"])
        else:
            # legacy path (fallback form + smoke tests): location_id drives visibility.
            # entity_id/zone_id are LEFT UNTOUCHED (never wiped) -> taxonomy backfill still applies.
            loc = db.execute("SELECT * FROM locations WHERE id=?",
                             (f.get("location_id"),)).fetchone()
            if not loc or (not is_owner() and loc["visibility"] != "general"):
                abort(403)
            loc_id = loc["id"]
        # --- dates: month/year dropdowns preferred, raw date field as fallback ---
        purchase_date = _s625_keep_day(a, "purchase_date", compose_ym(f.get("purchase_year"), f.get("purchase_month"))) \
            or (f.get("purchase_date") or None)                                              # S625 (F-976)
        coverage_start = _s625_keep_day(a, "coverage_start", compose_ym(f.get("coverage_year"), f.get("coverage_month"))) \
            or purchase_date
        # --- contract / period engine -> effective warranty + renewal dates ---
        period = f.get("contract_period") or "none"
        ctype = f.get("contract_type") if f.get("contract_type") in CONTRACT_TYPES else "None"
        eff_warranty = f.get("warranty_till") or None
        eff_renewal = f.get("renewal_date") or None
        if period in PERIOD_MONTHS and coverage_start:
            computed = add_months(coverage_start, PERIOD_MONTHS[period])
            if ctype == "Warranty only":
                eff_warranty = computed
            elif ctype in ("AMC", "CMC"):
                eff_renewal = computed
        # --- payment / EMI (record-only) ---
        pay_method = f.get("payment_method") if f.get("payment_method") in PAY_METHODS else ""
        pay_account = (f.get("pay_account") or "").strip() or None
        emi = 1 if f.get("emi") else 0
        emi_count = f.get("emi_count", type=int) if f.get("emi_count") else None
        emi_amount = float(f["emi_amount"]) if f.get("emi_amount") else None
        emi_start = _s625_keep_day(a, "emi_start", compose_ym(f.get("emi_year"), f.get("emi_month"))) or (purchase_date if emi else None)   # S625 (F-976)
        emi_end = add_months(emi_start, emi_count - 1) if (emi and emi_start and emi_count) else None
        pay_ref = None
        if pay_method == "Cheque":
            pay_ref = (f.get("cheque_no") or "").strip() or None
        elif pay_method == "UPI":
            pay_ref = (f.get("upi_ref") or "").strip() or None
        pay_date = f.get("pay_date") or None            # cheque date (only method that uses it)
        if pay_method in ("Bank transfer", "Cheque") and pay_account:
            add_pick("bank", pay_account)
        elif pay_method == "Credit Card" and pay_account:
            add_pick("card", pay_account)
        vendor = (f.get("vendor") or "").strip() or None
        provider = (f.get("provider") or "").strip() or None
        if vendor:
            add_pick("vendor", vendor)
        if provider:
            add_pick("provider", provider)
        vals = dict(
            name=f.get("name", "").strip(), location_id=loc_id,
            kind=f.get("kind") if f.get("kind") in KINDS else "Asset",
            category=f.get("category") if f.get("category") in CATEGORIES else "Other",
            purchase_date=purchase_date, coverage_start=coverage_start,
            price=float(f["price"]) if f.get("price") else None,
            vendor=vendor, vendor_phone=f.get("vendor_phone") or None,
            serial_no=f.get("serial_no") or None,
            status=f.get("status") if f.get("status") in STATUSES else "Active",
            contract_type=ctype, contract_period=period, provider=provider,
            contract_cost=float(f["contract_cost"]) if f.get("contract_cost") else None,
            payment_method=pay_method or None, pay_account=pay_account,
            pay_ref=pay_ref, pay_date=pay_date,
            emi=emi, emi_count=emi_count, emi_amount=emi_amount,
            emi_start=emi_start, emi_end=emi_end,
            pm_count=(f.get("pm_count", type=int) if (f.get("pm_count") and ctype in ("AMC", "CMC")) else None),
            notes=f.get("notes") or None)
        # only set the taxonomy axis when the cascade posts it (never wipe on a legacy edit)
        if eid:
            vals["entity_id"] = eid
            vals["zone_id"] = zid
        elif not a:
            vals["entity_id"] = None
            vals["zone_id"] = None
        if is_owner():
            vals["hidden"] = 1 if f.get("hidden") else 0
            vals["hide_price"] = 1 if f.get("hide_price") else 0
        elif a and a["hide_price"]:
            # manager editing a price-hidden asset: never overwrite money fields with NULL
            for k in ("price", "contract_cost", "payment_method", "pay_account",
                      "pay_ref", "pay_date",
                      "emi", "emi_count", "emi_amount", "emi_start", "emi_end"):
                vals[k] = a[k]
        if not vals["name"]:
            flash("Name is required.")
        else:
            copies = 1
            if not a:
                copies = f.get("make_copies", type=int) or 1
                copies = max(1, min(MAX_COPIES, copies))
            first_id = None
            for _rep in range(1 if a else copies):
                if a:
                    sets = ",".join(f"{k}=:{k}" for k in vals)
                    db.execute(f"UPDATE assets SET {sets} WHERE id=:id", {**vals, "id": a["id"]})
                    new_id = a["id"]
                else:
                    row = dict(vals); row["created_by"] = g.user["id"]
                    cols = ",".join(row); ph = ",".join(":" + k for k in row)
                    cur = db.execute(f"INSERT INTO assets({cols}) VALUES({ph})", row)
                    new_id = cur.lastrowid
                if first_id is None:
                    first_id = new_id
                for label, val in [("Warranty", eff_warranty), ("Contract renewal", eff_renewal)]:
                    db.execute("DELETE FROM expiries WHERE entity='asset' AND entity_id=? AND label=? AND resolved=0",
                               (new_id, label))
                    if val:
                        thr = int(f.get("threshold_days") or THRESHOLD_DEFAULT)
                        db.execute("INSERT INTO expiries(entity,entity_id,label,due_date,threshold_days) VALUES('asset',?,?,?,?)",
                                   (new_id, label, val, thr))
            new_id = first_id
            # scan-first: promote the staged draft into a real attachment (first copy only)
            did = f.get("draft_id", type=int)
            if did:
                d = draft_or_403(did)
                ext = d["orig_name"].rsplit(".", 1)[-1].lower() if "." in d["orig_name"] else ""
                sens = 1 if vals.get("hide_price", a["hide_price"] if a else 0) else 0
                _, st = digitise_document(os.path.join(UPLOAD_DIR, d["stored_name"]), ext)
                db.execute("""INSERT INTO attachments(entity,entity_id,stored_name,orig_name,
                              sensitive,ocr_status,uploaded_by) VALUES('asset',?,?,?,?,?,?)""",
                           (new_id, d["stored_name"], d["orig_name"], sens, st, d["created_by"]))
                db.execute("DELETE FROM drafts WHERE id=?", (did,))
            # A-D20 bill->asset bridge: two-way link + seed a renewal from the item expiry
            _bi_id = f.get("bill_item_id", type=int)
            if _bi_id and not a and is_owner():
                bi = db.execute("SELECT bi.bill_id, bi.expiry, b.status bstatus FROM bill_items bi "
                                "JOIN bills b ON b.id=bi.bill_id WHERE bi.id=?", (_bi_id,)).fetchone()
                if bi and bi["bstatus"] == "approved":
                    db.execute("UPDATE assets SET bill_id=? WHERE id=?", (bi["bill_id"], new_id))
                    db.execute("UPDATE bill_items SET asset_id=? WHERE id=?", (new_id, _bi_id))
                    _backfill_asset_from_bill(db, new_id, bi["bill_id"])  # A-D24 non-clobber
                    _exp = _norm_date(bi["expiry"])
                    if _exp:
                        _thr = int(f.get("threshold_days") or THRESHOLD_DEFAULT)
                        db.execute("DELETE FROM expiries WHERE entity='asset' AND entity_id=? "
                                   "AND label='Item expiry' AND resolved=0", (new_id,))
                        db.execute("INSERT INTO expiries(entity,entity_id,label,due_date,threshold_days) "
                                   "VALUES('asset',?,'Item expiry',?,?)", (new_id, _exp, _thr))
            db.commit()
            if not a and copies > 1:
                flash("Created %d identical assets." % copies)
                return redirect(url_for("assets_list"))
            return redirect(url_for("asset_view", aid=new_id))
    # ---- GET: render the cascading form ----
    exp = {}
    if a:
        for e in db.execute("SELECT * FROM expiries WHERE entity='asset' AND entity_id=? AND resolved=0", (a["id"],)):
            exp[e["label"]] = e
    draft = None
    if not a and request.args.get("draft", type=int):
        draft = draft_or_403(request.args.get("draft", type=int))
    # A-D20 bill->asset bridge: pre-fill a NEW asset from a bill line item (owner only).
    # Nothing is created here -- the owner reviews the form and Saves as normal.
    pf = {}
    _bi_date = None
    _bi_id = request.args.get("bill_item", type=int)
    if _bi_id and not a:
        if not is_owner():
            abort(403)
        bi = db.execute("SELECT bi.*, b.vendor bvendor, b.bill_date bdate, b.status bstatus "
                        "FROM bill_items bi JOIN bills b ON b.id=bi.bill_id WHERE bi.id=?",
                        (_bi_id,)).fetchone()
        if bi and bi["bstatus"] != "approved":
            abort(403)   # A-D21: only APPROVED bills feed the bridge
        if bi:
            pf = {"bill_item_id": _bi_id,
                  "name": bi["item_name"] or "",
                  "vendor": bi["bvendor"] or "",
                  "serial_no": bi["serial_no"] or "",
                  "price": (bi["rate"] if bi["rate"] is not None else bi["amount"]) or ""}
            _extra = []
            for _lbl, _k in (("make", "make"), ("model", "model"),
                             ("batch", "batch"), ("HSN", "hsn")):
                if bi[_k]:
                    _extra.append("%s %s" % (_lbl, bi[_k]))
            if _extra:
                pf["notes"] = "From bill: " + ", ".join(_extra)
            _bi_date = _norm_date(bi["bdate"])
    py, pm = split_ym(a["purchase_date"]) if a else (split_ym(_bi_date) if _bi_date else ("", ""))
    cy, cm = split_ym(a["coverage_start"]) if (a and a["coverage_start"]) else (py, pm)
    ey, em = split_ym(a["emi_start"]) if (a and a["emi_start"]) else ("", "")
    return page(FORM_TEMPLATE,
        a=a, ents=entities_for_user(), zmap_json=Markup(_json.dumps(zones_by_entity())),
        cats=CATEGORIES, sts=STATUSES, cts=CONTRACT_TYPES, kinds=KINDS,
        periods=PERIODS, pay_methods=PAY_METHODS, months=MONTHS, years=year_choices(),
        vendors=pick("vendor"), providers=pick("provider"),
        accounts=sorted(set(pick("bank") + pick("card"))),
        banks_json=Markup(_json.dumps(pick("bank"))), cards_json=Markup(_json.dumps(pick("card"))),
        exp=exp, can_price=(a is None or can_see_price(a)), draft=draft, pf=pf,
        py=py, pm=pm, cy=cy, cm=cm, ey=ey, em=em, max_copies=MAX_COPIES,
        thr=(next(iter(exp.values()))["threshold_days"] if exp else THRESHOLD_DEFAULT))

@app.route("/assets/<int:aid>")
@login_required
def asset_view(aid):
    db = get_db()
    a = asset_or_403(aid)
    ent_name = zone_name = None
    if a["entity_id"]:
        _e = db.execute("SELECT name FROM entities WHERE id=?", (a["entity_id"],)).fetchone()
        ent_name = _e["name"] if _e else None
    if a["zone_id"]:
        _z = db.execute("SELECT name FROM zones WHERE id=?", (a["zone_id"],)).fetchone()
        zone_name = _z["name"] if _z else None
    show_price = can_see_price(a)
    exp = db.execute("SELECT * FROM expiries WHERE entity='asset' AND entity_id=? AND resolved=0 ORDER BY due_date",
                     (aid,)).fetchall()
    exp = [(e, *due_state(e["due_date"], e["threshold_days"])) for e in exp]
    logs = db.execute("""SELECT sl.*, u.display_name entered_by FROM service_logs sl
                         LEFT JOIN users u ON u.id=sl.created_by
                         WHERE asset_id=? ORDER BY log_date DESC""", (aid,)).fetchall()
    pm_done = db.execute("SELECT COUNT(*) FROM service_logs WHERE asset_id=? AND is_pm=1", (aid,)).fetchone()[0]
    parts = db.execute("""SELECT log_date, part_replaced, part_warranty, report_att_id
                          FROM service_logs WHERE asset_id=? AND part_replaced IS NOT NULL
                          AND TRIM(part_replaced)<>'' ORDER BY log_date DESC""", (aid,)).fetchall()
    att_sql = "SELECT at.*, u.display_name up_by FROM attachments at LEFT JOIN users u ON u.id=at.uploaded_by WHERE entity='asset' AND entity_id=?"
    if not show_price:
        att_sql += " AND sensitive=0"
    atts = db.execute(att_sql, (aid,)).fetchall()
    # A.4b: which referenced attachments are browser-renderable images (for thumbnails),
    # price-gated the same way the file itself is (sensitive images hidden unless show_price).
    ref_ids = {f["id"] for f in atts}
    for s in logs:
        if s["report_att_id"]:
            ref_ids.add(s["report_att_id"])
    for p in parts:
        if p["report_att_id"]:
            ref_ids.add(p["report_att_id"])
    img_ids = set()
    if ref_ids:
        q = "SELECT id,orig_name,sensitive FROM attachments WHERE id IN (%s)" % ",".join("?" * len(ref_ids))
        for row in db.execute(q, tuple(ref_ids)):
            if row["sensitive"] and not show_price:
                continue
            if is_image_name(row["orig_name"]):
                img_ids.add(row["id"])
    # A-D21: service contacts -- the provider's (preferred: they service it) or
    # the vendor's directory entry, shown inline for the "who do I call" moment.
    vconts, vcname = [], None
    for nm in (a["provider"], a["vendor"]):
        if not nm:
            continue
        vrow = db.execute("SELECT id,name FROM vendors WHERE name=?", (nm,)).fetchone()
        if vrow:
            vconts = db.execute("SELECT * FROM vendor_contacts WHERE vendor_id=? AND active=1 "
                                "ORDER BY role, person_name", (vrow["id"],)).fetchall()
            vcname = vrow["name"]
            if vconts:
                break
    return page("""<p><a class="btn small" href="{{url_for('assets_list')}}">← Assets</a></p>
<h2>{{a['name']}}</h2>
<p><a class="btn small" href="{{url_for('asset_edit',aid=a['id'])}}">Edit</a>
{% if is_owner %}<form method=post action="{{url_for('asset_delete',aid=a['id'])}}" style="display:inline" onsubmit="return confirm('Delete asset and all its logs/files?')"><button class="btn small danger">Delete</button></form>{% endif %}</p>
{{s557[0]}}<div class=grid>
<div class=card>{% if ent_name %}<b>Entity:</b> {{ent_name}}{% if zone_name %} / {{zone_name}}{% endif %}<br>{% endif %}<b>Location:</b> {{a['loc_name']}}<br><b>Category:</b> {{a['category']}}<br>
<b>Status:</b> {{a['status']}}<br><b>Serial:</b> {{a['serial_no'] or '—'}}<br>
<b>Purchased:</b> {{a['purchase_date']|s559_dmy if a['purchase_date'] else '—'}}
{% if show_price %}<br><b>Price:</b> ₹{{'%.0f'|format(a['price']) if a['price'] else '—'}}{% endif %}</div>
<div class=card><b>Vendor:</b> {{a['vendor'] or '—'}} {{a['vendor_phone'] or ''}}<br>
{% if is_owner and a['bill_id'] %}<b>From bill:</b> <a href="{{s559_href(a['bill_id'])}}">#{{a['bill_id']}}</a><br>{% endif %}
<b>Contract:</b> {{a['contract_type']|s566_contract}}{% if a['provider'] %} — {{a['provider']}}{% endif %}
{% if show_price and a['contract_cost'] %}<br><b>Contract cost:</b> ₹{{'%.0f'|format(a['contract_cost'])}}/yr{% endif %}
{% if a['contract_period'] and a['contract_period'] not in ('none','custom') %}<br><b>Coverage:</b> {{a['contract_period']}}{% endif %}
{% if a['pm_count'] %}<br><b>Preventive maint.:</b> {{pm_done}} of {{a['pm_count']}} done{% endif %}
{% if show_price and a['payment_method'] %}<br><b>Paid via:</b> {{a['payment_method']}}{% if a['pay_account'] %} ({{a['pay_account']}}){% endif %}{% if a['payment_method']=='Cheque' and a['pay_ref'] %} · no. {{a['pay_ref']}}{% if a['pay_date'] %} dt {{a['pay_date']}}{% endif %}{% endif %}{% if a['payment_method']=='UPI' and a['pay_ref'] %} · ref {{a['pay_ref']}}{% endif %}{% if a['emi'] %} · EMI {{a['emi_count']}}×{% if a['emi_amount'] %}₹{{'%.0f'|format(a['emi_amount'])}}{% endif %}{% if a['emi_end'] %} → {{a['emi_end'][:7]}}{% endif %}{% endif %}{% endif %}</div></div>
{{s557[1]}}{% if a['notes'] %}<div class=card>{{a['notes']}}</div>{% endif %}
{% if vconts %}<div class=card><h4>Service contacts <span class=muted>({{vcname}})</span></h4>
{% for c in vconts %}<div style="margin-bottom:6px"><b>{{c['person_name']}}</b>
<span class=muted>({{c['role']}})</span> · {{c['phone'] or ''}} {{c['email'] or ''}}
{% if c['notes'] %}<span class=muted>· {{c['notes']}}</span>{% endif %}</div>{% endfor %}
{% if is_owner or user['role']=='manager' %}<a class="btn small" href="{{url_for('vendors_list')}}">vendor directory</a>{% endif %}</div>{% endif %}
<div class=card><h4>Dates to watch</h4>{% if not exp %}<span class=muted>none set</span>{% endif %}
{% for e,state,days in exp %}<div>{{e['label']}}: <b>{{e['due_date']|s559_dmy}}</b>
{% if state %}<span class="badge {{state}}">{{'overdue' if days<0 else (days|string)+'d'}}</span>{% endif %}</div>{% endfor %}</div>
{% if parts %}<div class=card><h4>Parts replaced</h4>
<table><tr><th>Part</th><th>Fitted</th><th>Warranty</th><th></th><th>Report</th></tr>
{% for p in parts %}<tr><td>{{p['part_replaced']}}</td><td>{{p['log_date']|s559_dmy}}</td>
<td>{{p['part_warranty']|s559_dmy if p['part_warranty'] else '\u2014'}}</td>
<td>{% if p['part_warranty'] %}{% if p['part_warranty']>=tstr %}<span class="badge green">in warranty</span>{% else %}<span class="badge red">expired</span>{% endif %}{% endif %}</td>
<td>{% if p['report_att_id'] %}<a href="{{url_for('file_get',fid=p['report_att_id'])}}">\U0001F4C4 report</a>{% if p['report_att_id'] in img_ids %}<br><a href="{{url_for('file_get',fid=p['report_att_id'])}}"><img src="{{url_for('file_get',fid=p['report_att_id'])}}" loading=lazy alt="" style="max-height:44px;max-width:80px;border:1px solid #e4e9ef;border-radius:5px;margin-top:3px"></a>{% endif %}{% endif %}</td></tr>{% endfor %}</table></div>{% endif %}
<div class=card><h4>Files</h4>
<p><a class="btn small" href="{{url_for('scan_page',entity='asset',eid=a['id'])}}">📷 Scan document</a></p>
{% for f in atts %}<div style="margin-bottom:6px">📄 <a href="{{url_for('file_get',fid=f['id'])}}">{{f['orig_name']}}</a>
{% if img_ids is defined and f['id'] in img_ids %}<a href="{{url_for('file_get',fid=f['id'])}}"><img src="{{url_for('file_get',fid=f['id'])}}" loading=lazy alt="" style="display:block;max-height:70px;max-width:130px;border:1px solid #e4e9ef;border-radius:6px;margin:4px 0"></a>{% endif %}
{% if f['sensitive'] %}<span class=muted>(price-sensitive)</span>{% endif %}
<span class=muted>by {{f['up_by']}} {{f['uploaded_at'][:10]|s559_dmy}}
· text: {{f['ocr_status']}}</span>
{% if is_owner %}
<form method=post action="{{url_for('file_delete',fid=f['id'])}}" style="display:inline"
 onsubmit="return confirm('Delete this document permanently?')"><button class="btn small danger">Delete</button></form>
<form method=post enctype=multipart/form-data action="{{url_for('file_replace',fid=f['id'])}}" style="display:inline">
<input type=file name=file required style="max-width:170px;display:inline">
<button class="btn small">Replace</button></form>{% endif %}
</div>{% endfor %}
<form method=post enctype=multipart/form-data action="{{url_for('file_upload')}}">
<input type=hidden name=entity value=asset><input type=hidden name=entity_id value={{a['id']}}>
<input type=file name=file accept="image/*,.pdf,.doc,.docx" required style="max-width:260px">
<label><input type=checkbox name=sensitive style="width:auto" {{'checked' if a['hide_price']}}> price-sensitive (hidden with price)</label>
<button class="btn small">Upload</button></form></div>
<div class=card><h4>Service log</h4>
<table><tr><th>Date</th><th>Work</th>{% if show_price %}<th>Cost</th>{% endif %}<th>By</th><th>Next due</th><th>Entered</th></tr>
{% for s in logs %}<tr><td>{{s['log_date']|s559_dmy}}</td><td>{{s['work']}}{% if s['is_pm'] %} <span class="badge amber">PM</span>{% elif s['svc_type']=='Repair' %} <span class="badge red">Repair</span>{% endif %}{% if s['part_replaced'] %}<br><span class=muted>part: {{s['part_replaced']}}{% if s['part_warranty'] %} · warranty {{s['part_warranty']}}{% endif %}</span>{% endif %}{% if s['report_att_id'] %} <a class=muted href="{{url_for('file_get',fid=s['report_att_id'])}}">\U0001F4C4 report</a>{% if s['report_att_id'] in img_ids %} <a href="{{url_for('file_get',fid=s['report_att_id'])}}"><img src="{{url_for('file_get',fid=s['report_att_id'])}}" loading=lazy alt="" style="max-height:40px;max-width:70px;border:1px solid #e4e9ef;border-radius:5px;vertical-align:middle;margin-left:4px"></a>{% endif %}{% endif %}</td>
{% if show_price %}<td>{{'₹%.0f'|format(s['cost']) if s['cost'] else ''}}</td>{% endif %}
<td>{{s['done_by'] or ''}}</td><td>{{s['next_due']|s559_dmy if s['next_due'] else ''}}</td><td class=muted>{{s['entered_by']}}</td></tr>{% endfor %}</table>
<form method=post enctype=multipart/form-data action="{{url_for('service_add',aid=a['id'])}}" onsubmit="return svcConfirm()">
<label>Date</label><input type=date name=log_date value="{{today}}" required>
<label>Type of visit</label>
<select name=svc_type id=svctype onchange="svcTypeChange()">
<option>Preventive maintenance</option><option>Repair</option><option>Other service</option></select>
{% if s559pm %}<div class=muted id=pmnote>Preventive maintenance is covered under the AMC — no charge.</div>{% endif %}
<label id=worklabel>Work done / observations</label><input name=work id=workinput required placeholder="what was done">
<label>Report / bill (scan or file, optional)</label><input type=file name=report accept="image/*,.pdf,.doc,.docx" style="max-width:260px">
<div id=svccostwrap><label>Cost (₹)</label><input type=number step=0.01 name=cost id=svccost></div>
<label>Part replaced <span class=muted>(optional)</span></label><input name=part_replaced placeholder="e.g. X-ray tube, battery">
<label>Part warranty <span class=muted>(the replaced part’s own warranty)</span></label>
<select name=part_warranty_period><option value=none>(none)</option><option value=6mo>6 months</option><option value=1yr>1 year</option><option value=2yr>2 years</option><option value=3yr>3 years</option><option value=5yr>5 years</option></select>
<label>Done by</label><input name=done_by>
<label>Next service due</label><input type=date name=next_due>
<br><button class="btn small">Add entry</button></form>
<script>
function svcTypeChange(){
  var el=document.getElementById('svctype'); if(!el) return; var v=el.value, pm=(v=='Preventive maintenance');
  var cw=document.getElementById('svccostwrap'), note=document.getElementById('pmnote');
  if(cw) cw.style.display=pm?'none':'block';
  if(note) note.style.display=pm?'block':'none';
  var wl=document.getElementById('worklabel'), wi=document.getElementById('workinput');
  if(wl){ wl.textContent = pm ? 'Work done / observations' : (v=='Repair' ? 'Issue / fault & work done' : 'Work done'); }
  if(wi){ wi.placeholder = pm ? 'e.g. routine check, cleaned, calibrated' : (v=='Repair' ? 'e.g. tube failed - replaced, tested' : 'what was done'); }
}
svcTypeChange();
function svcConfirm(){
  var c=document.getElementById('svccost');
  if(c && c.value && parseFloat(c.value)>0){
    return confirm('Save this service entry with a cost of \u20b9'+c.value+'?');
  }
  return true;
}
</script></div>""",
        a=a, exp=exp, logs=logs, atts=atts, show_price=show_price, pm_done=pm_done, img_ids=img_ids,
        parts=parts, tstr=today().isoformat(), vconts=vconts, vcname=vcname,
        ent_name=ent_name, zone_name=zone_name, today=today().isoformat(), s557=_s557_machine(a), s559pm=_s559_pm(a))      # S557: the machine pages; S559 item 9

@app.route("/assets/<int:aid>/delete", methods=["POST"])
@owner_required
def asset_delete(aid):
    db = get_db()
    asset_or_403(aid)
    for f in db.execute("SELECT stored_name FROM attachments WHERE entity='asset' AND entity_id=?", (aid,)):
        try: os.remove(os.path.join(UPLOAD_DIR, f["stored_name"]))
        except OSError: pass
    db.execute("DELETE FROM attachments WHERE entity='asset' AND entity_id=?", (aid,))
    db.execute("DELETE FROM expiries WHERE entity='asset' AND entity_id=?", (aid,))
    db.execute("DELETE FROM service_logs WHERE asset_id=?", (aid,))
    db.execute("DELETE FROM assets WHERE id=?", (aid,))
    db.commit(); flash("Asset deleted.")
    return redirect(url_for("assets_list"))

@app.route("/assets/<int:aid>/service", methods=["POST"])
@login_required
def service_add(aid):
    a = asset_or_403(aid)
    f = request.form
    db = get_db()
    log_date = f.get("log_date") or today().isoformat()
    svc_type = f.get("svc_type") or ("Preventive maintenance" if f.get("is_pm") else "Repair")
    is_pm = 1 if svc_type == "Preventive maintenance" else 0
    # PM is part of the AMC -> never carries a cost
    cost = None if is_pm else (float(f["cost"]) if f.get("cost") else None)
    part = (f.get("part_replaced") or "").strip() or None
    pwp = f.get("part_warranty_period") or "none"
    part_warranty = add_months(log_date, PERIOD_MONTHS[pwp]) if (part and pwp in PERIOD_MONTHS) else None
    cur = db.execute("""INSERT INTO service_logs(asset_id,log_date,work,cost,done_by,next_due,is_pm,
                  svc_type,part_replaced,part_warranty,created_by)
                  VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
               (aid, log_date, f.get("work", "").strip(), cost,
                f.get("done_by") or None, f.get("next_due") or None, is_pm,
                svc_type, part, part_warranty, g.user["id"]))
    slid = cur.lastrowid
    # a replaced part with its own warranty -> its own reminder on the asset
    if part and part_warranty:
        db.execute("""INSERT INTO expiries(entity,entity_id,label,due_date,threshold_days)
                      VALUES('asset',?,?,?,?)""",
                   (aid, "Part warranty: " + part, part_warranty, THRESHOLD_DEFAULT))
    # optional: attach the report/bill as an asset attachment (reuses the tested path)
    fobj = request.files.get("report")
    if fobj and fobj.filename and "." in fobj.filename:
        ext = fobj.filename.rsplit(".", 1)[1].lower()
        if ext in ALLOWED_EXT:
            stored = "asset%d_%s.%s" % (aid, secrets.token_hex(8), ext)
            fobj.save(os.path.join(UPLOAD_DIR, stored))
            tag = "PM report " if is_pm else "Service report "
            oname = secure_filename(tag + log_date + "." + ext)
            _, st = digitise_document(os.path.join(UPLOAD_DIR, stored), ext)
            acur = db.execute("""INSERT INTO attachments(entity,entity_id,stored_name,orig_name,
                          sensitive,ocr_status,uploaded_by) VALUES('asset',?,?,?,?,?,?)""",
                       (aid, stored, oname, 1 if a["hide_price"] else 0, st, g.user["id"]))
            db.execute("UPDATE service_logs SET report_att_id=? WHERE id=?", (acur.lastrowid, slid))
    db.commit()
    flash("Service entry saved.")
    return redirect(url_for("asset_view", aid=aid))

# ---------------------------------------------------------------- files
@app.route("/files/upload", methods=["POST"])
@login_required
def file_upload():
    entity, eid = request.form.get("entity"), request.form.get("entity_id", type=int)
    if entity == "asset":
        a = asset_or_403(eid)
        sensitive = 1 if (request.form.get("sensitive") or a["hide_price"]) else 0
        back = url_for("asset_view", aid=eid)
    elif entity == "staff":
        staff_or_403(eid); sensitive = 1 if request.form.get("sensitive") else 0
        back = url_for("staff_view", sid=eid)
    elif entity == "draft":
        eid = 0; sensitive = 0
        back = url_for("drafts_list")
    else:
        abort(400)
    fobj = request.files.get("file")
    if not fobj or "." not in fobj.filename:
        flash("No file."); return redirect(back)
    ext = fobj.filename.rsplit(".", 1)[1].lower()
    if ext not in ALLOWED_EXT:
        flash("File type not allowed."); return redirect(back)
    stored = f"{entity}{eid}_{secrets.token_hex(8)}.{ext}"
    fobj.save(os.path.join(UPLOAD_DIR, stored))
    db = get_db()
    if entity == "draft":
        db.execute("INSERT INTO drafts(stored_name,orig_name,note,created_by) VALUES(?,?,?,?)",
                   (stored, secure_filename(fobj.filename),
                    (request.form.get("note") or "").strip() or None, g.user["id"]))
    else:
        _, st = digitise_document(os.path.join(UPLOAD_DIR, stored), ext)
        db.execute("""INSERT INTO attachments(entity,entity_id,stored_name,orig_name,
                      sensitive,ocr_status,uploaded_by) VALUES(?,?,?,?,?,?,?)""",
                   (entity, eid, stored, secure_filename(fobj.filename), sensitive, st, g.user["id"]))
    db.commit()
    return redirect(back)

@app.route("/files/<int:fid>")
@login_required
def file_get(fid):
    f = get_db().execute("SELECT * FROM attachments WHERE id=?", (fid,)).fetchone()
    if not f:
        abort(404)
    if f["entity"] == "asset":
        a = asset_or_403(f["entity_id"])          # visibility gate
        if f["sensitive"] and not can_see_price(a):  # price gate extends to files
            abort(403)
    elif f["entity"] == "staff":
        staff_or_403(f["entity_id"])
        if f["sensitive"] and not is_owner():
            abort(403)
    path = os.path.join(UPLOAD_DIR, f["stored_name"])
    if not os.path.exists(path):
        abort(404)
    return send_file(path, download_name=f["orig_name"],
                     mimetype=mimetypes.guess_type(f["orig_name"])[0] or "application/octet-stream")

def _file_back(f):
    return (url_for("asset_view", aid=f["entity_id"]) if f["entity"] == "asset"
            else url_for("staff_view", sid=f["entity_id"]))

def _drop_file(db, f):
    try: os.remove(os.path.join(UPLOAD_DIR, f["stored_name"]))
    except OSError: pass
    db.execute("DELETE FROM attachments WHERE id=?", (f["id"],))

@app.route("/files/<int:fid>/delete", methods=["POST"])
@owner_required
def file_delete(fid):
    db = get_db()
    f = db.execute("SELECT * FROM attachments WHERE id=?", (fid,)).fetchone()
    if not f:
        abort(404)
    back = _file_back(f)
    _drop_file(db, f); db.commit()
    flash("Document deleted."); return redirect(back)

@app.route("/files/<int:fid>/replace", methods=["POST"])
@owner_required
def file_replace(fid):
    db = get_db()
    old = db.execute("SELECT * FROM attachments WHERE id=?", (fid,)).fetchone()
    if not old:
        abort(404)
    back = _file_back(old)
    fobj = request.files.get("file")
    if not fobj or "." not in fobj.filename:
        flash("No replacement file."); return redirect(back)
    ext = fobj.filename.rsplit(".", 1)[1].lower()
    if ext not in ALLOWED_EXT:
        flash("File type not allowed."); return redirect(back)
    # sensitivity is RE-DERIVED from the record's CURRENT state, never inherited
    if old["entity"] == "asset":
        a = db.execute("SELECT hide_price FROM assets WHERE id=?", (old["entity_id"],)).fetchone()
        sens = 1 if (a and a["hide_price"]) else 0
    else:
        sens = old["sensitive"]
    stored = f"{old['entity']}{old['entity_id']}_{secrets.token_hex(8)}.{ext}"
    fobj.save(os.path.join(UPLOAD_DIR, stored))
    _, st = digitise_document(os.path.join(UPLOAD_DIR, stored), ext)
    _drop_file(db, old)          # old file destroyed — no superseded copy kept
    db.execute("""INSERT INTO attachments(entity,entity_id,stored_name,orig_name,
                  sensitive,ocr_status,uploaded_by) VALUES(?,?,?,?,?,?,?)""",
               (old["entity"], old["entity_id"], stored, secure_filename(fobj.filename),
                sens, st, g.user["id"]))
    db.commit()
    flash("Document replaced."); return redirect(back)

# ---------------------------------------------------------------- drafts (scan-first)
@app.route("/drafts")
@login_required
def drafts_list():
    db = get_db()
    if is_owner():
        rows = db.execute("""SELECT d.*, u.display_name by_name FROM drafts d
                             LEFT JOIN users u ON u.id=d.created_by ORDER BY d.created_at DESC""").fetchall()
    else:
        rows = db.execute("""SELECT d.*, u.display_name by_name FROM drafts d
                             LEFT JOIN users u ON u.id=d.created_by
                             WHERE d.created_by=? ORDER BY d.created_at DESC""", (g.user["id"],)).fetchall()
    return page("""<h2>📷 Drafts — scanned, not yet filed</h2>
<p class=muted>Scan or upload the bill first, then fill in the asset when you have time.
Drafts do not expire. They are visible only to whoever created them, plus the owners.</p>
<div class=card><h4>Add a document</h4>
<p><a class="btn small" href="{{url_for('scan_page',entity='draft',eid=0)}}">📷 Scan with camera</a></p>
<form method=post enctype=multipart/form-data action="{{url_for('file_upload')}}">
<input type=hidden name=entity value=draft><input type=hidden name=entity_id value=0>
<input type=file name=file accept="image/*,.pdf,.doc,.docx" required style="max-width:260px">
<input name=note placeholder="note (optional) e.g. Fuji AMC bill" style="max-width:260px">
<button class="btn small">Upload to drafts</button></form></div>
<table><tr><th>Document</th><th>Note</th><th>Added</th><th>By</th><th></th></tr>
{% for d in rows %}<tr>
<td>📄 <a href="{{url_for('draft_preview',did=d['id'])}}" target=_blank>{{d['orig_name']}}</a></td>
<td>{{d['note'] or ''}}</td><td>{{d['created_at'][:10]}}</td><td class=muted>{{d['by_name']}}</td>
<td><a class="btn small" href="{{url_for('asset_edit')}}?draft={{d['id']}}">Create asset →</a>
<form method=post action="{{url_for('draft_delete',did=d['id'])}}" style="display:inline"
 onsubmit="return confirm('Discard this scanned document?')"><button class="btn small danger">Discard</button></form></td>
</tr>{% endfor %}</table>
{% if not rows %}<p class=muted>No drafts waiting.</p>{% endif %}""", rows=rows)

@app.route("/drafts/<int:did>/preview")
@login_required
def draft_preview(did):
    d = draft_or_403(did)
    path = os.path.join(UPLOAD_DIR, d["stored_name"])
    if not os.path.exists(path):
        abort(404)
    return send_file(path, download_name=d["orig_name"],
                     mimetype=mimetypes.guess_type(d["orig_name"])[0] or "application/octet-stream")

@app.route("/drafts/<int:did>/delete", methods=["POST"])
@login_required
def draft_delete(did):
    d = draft_or_403(did)
    try: os.remove(os.path.join(UPLOAD_DIR, d["stored_name"]))
    except OSError: pass
    get_db().execute("DELETE FROM drafts WHERE id=?", (did,))
    get_db().commit()
    flash("Draft discarded."); return redirect(url_for("drafts_list"))

# ---------------------------------------------------------------- staff module
def staff_or_403(sid):
    s = get_db().execute("SELECT * FROM staff WHERE id=?", (sid,)).fetchone()
    if not s:
        abort(404)
    if not is_owner() and s["hidden"]:
        abort(403)
    return s

@app.route("/staff")
@login_required
def staff_list():
    if is_owner():
        rows = get_db().execute("SELECT * FROM staff ORDER BY name").fetchall()
    else:
        rows = get_db().execute("SELECT * FROM staff WHERE hidden=0 ORDER BY name").fetchall()
    return page("""<h2>Staff records</h2><p><a class=btn href="{{url_for('staff_edit')}}">+ Add staff</a></p>
<table><tr><th>Name</th><th>Role</th><th>Phone</th><th>Joined</th><th>Status</th></tr>
{% for s in rows %}<tr><td><a href="{{url_for('staff_view',sid=s['id'])}}">{{s['name']}}</a></td>
<td>{{s['role_title'] or ''}}</td><td>{{s['phone'] or ''}}</td><td>{{s['joined_date'] or ''}}</td><td>{{s['status']}}</td></tr>{% endfor %}</table>""", rows=rows)

@app.route("/staff/new", methods=["GET", "POST"])
@app.route("/staff/<int:sid>/edit", methods=["GET", "POST"])
@login_required
def staff_edit(sid=None):
    db = get_db()
    s = staff_or_403(sid) if sid else None
    if request.method == "POST":
        f = request.form
        vals = dict(name=f.get("name", "").strip(), role_title=f.get("role_title") or None,
                    phone=f.get("phone") or None, joined_date=f.get("joined_date") or None,
                    status=f.get("status") or "Active", notes=f.get("notes") or None)
        if is_owner():
            vals["hidden"] = 1 if f.get("hidden") else 0
        if not vals["name"]:
            flash("Name required.")
        else:
            if s:
                sets = ",".join(f"{k}=:{k}" for k in vals)
                db.execute(f"UPDATE staff SET {sets} WHERE id=:id", {**vals, "id": s["id"]})
                sid_new = s["id"]
            else:
                vals["created_by"] = g.user["id"]
                cols = ",".join(vals); ph = ",".join(":" + k for k in vals)
                sid_new = db.execute(f"INSERT INTO staff({cols}) VALUES({ph})", vals).lastrowid
            db.execute("DELETE FROM expiries WHERE entity='staff' AND entity_id=? AND resolved=0", (sid_new,))
            if f.get("doc_label") and f.get("doc_due"):
                db.execute("INSERT INTO expiries(entity,entity_id,label,due_date,threshold_days) VALUES('staff',?,?,?,?)",
                           (sid_new, f["doc_label"], f["doc_due"], int(f.get("threshold_days") or THRESHOLD_DEFAULT)))
            db.commit()
            return redirect(url_for("staff_view", sid=sid_new))
    return page("""<h2>{{'Edit' if s else 'New'}} staff record</h2><div class=card><form method=post>
<label>Name*</label><input name=name value="{{s['name'] if s else ''}}" required>
<label>Role / designation</label><input name=role_title value="{{s['role_title'] or '' if s else ''}}">
<label>Phone</label><input name=phone value="{{s['phone'] or '' if s else ''}}">
<label>Joined</label><input type=date name=joined_date value="{{s['joined_date'] or '' if s else ''}}">
<label>Status</label><select name=status><option>Active</option><option {{'selected' if s and s['status']=='Left'}}>Left</option></select>
<label>Notes</label><textarea name=notes rows=3>{{s['notes'] or '' if s else ''}}</textarea>
<label>Tracked expiry — label (e.g. Contract renewal)</label><input name=doc_label>
<label>Tracked expiry — date</label><input type=date name=doc_due>
{% if is_owner %}<label><input type=checkbox name=hidden style="width:auto" {{'checked' if s and s['hidden']}}> Hide from manager</label>{% endif %}
<br><button>Save</button></form></div>""", s=s)

@app.route("/staff/<int:sid>")
@login_required
def staff_view(sid):
    s = staff_or_403(sid)
    db = get_db()
    exp = [(e, *due_state(e["due_date"], e["threshold_days"])) for e in
           db.execute("SELECT * FROM expiries WHERE entity='staff' AND entity_id=? AND resolved=0", (sid,))]
    att_sql = "SELECT at.*,u.display_name up_by FROM attachments at LEFT JOIN users u ON u.id=at.uploaded_by WHERE entity='staff' AND entity_id=?"
    if not is_owner():
        att_sql += " AND sensitive=0"
    atts = db.execute(att_sql, (sid,)).fetchall()
    return page("""<p><a class="btn small" href="{{url_for('staff_list')}}">← Staff</a></p>
<h2>{{s['name']}} <span class=muted>{{s['role_title'] or ''}}</span></h2>
<p><a class="btn small" href="{{url_for('staff_edit',sid=s['id'])}}">Edit</a></p>
<div class=card><b>Phone:</b> {{s['phone'] or '—'}}<br><b>Joined:</b> {{s['joined_date'] or '—'}}<br>
<b>Status:</b> {{s['status']}}{% if s['notes'] %}<br>{{s['notes']}}{% endif %}</div>
<div class=card><h4>Dates to watch</h4>{% if not exp %}<span class=muted>none</span>{% endif %}
{% for e,state,days in exp %}<div>{{e['label']}}: <b>{{e['due_date']}}</b>
{% if state %}<span class="badge {{state}}">{{'overdue' if days<0 else (days|string)+'d'}}</span>{% endif %}</div>{% endfor %}</div>
<div class=card><h4>Documents</h4>
<p><a class="btn small" href="{{url_for('scan_page',entity='staff',eid=s['id'])}}">📷 Scan document</a></p>
{% for f in atts %}<div style="margin-bottom:6px">📄 <a href="{{url_for('file_get',fid=f['id'])}}">{{f['orig_name']}}</a>
{% if img_ids is defined and f['id'] in img_ids %}<a href="{{url_for('file_get',fid=f['id'])}}"><img src="{{url_for('file_get',fid=f['id'])}}" loading=lazy alt="" style="display:block;max-height:70px;max-width:130px;border:1px solid #e4e9ef;border-radius:6px;margin:4px 0"></a>{% endif %}
{% if f['sensitive'] %}<span class=muted>(owner-only)</span>{% endif %}
<span class=muted>text: {{f['ocr_status']}}</span>
{% if is_owner %}
<form method=post action="{{url_for('file_delete',fid=f['id'])}}" style="display:inline"
 onsubmit="return confirm('Delete this document permanently?')"><button class="btn small danger">Delete</button></form>
<form method=post enctype=multipart/form-data action="{{url_for('file_replace',fid=f['id'])}}" style="display:inline">
<input type=file name=file required style="max-width:170px;display:inline">
<button class="btn small">Replace</button></form>{% endif %}
</div>{% endfor %}
<form method=post enctype=multipart/form-data action="{{url_for('file_upload')}}">
<input type=hidden name=entity value=staff><input type=hidden name=entity_id value={{s['id']}}>
<input type=file name=file accept="image/*,.pdf,.doc,.docx" required style="max-width:260px">
{% if is_owner %}<label><input type=checkbox name=sensitive style="width:auto"> owner-only document</label>{% endif %}
<button class="btn small">Upload</button></form></div>""", s=s, exp=exp, atts=atts)

# ---------------------------------------------------------------- Phase D: purchase ledger
def _num(v):
    try:
        return float(v) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None

@app.route("/bills")
@scan_reader
def bills_list():
    if g.user["role"] == "reception":                          # S440: a scanning login's own list, in staff words
        return _bills_list_staff()
    db = get_db()
    q = request.args.get("q", "").strip()
    fk = request.args.get("kind", "").strip()
    fs = request.args.get("status", "").strip()
    where, params = "1=1", []
    if not is_owner():                                            # S544 (F-891): a Personal paper is the owner's alone
        where += " AND COALESCE(b.subgroup,'')<>'personal'"
    if q:
        where += (" AND (b.vendor LIKE ? OR b.bill_no LIKE ? OR b.stamp_no LIKE ? OR EXISTS("
                  "SELECT 1 FROM bill_items bi WHERE bi.bill_id=b.id AND bi.item_name LIKE ?))")
        params += ["%" + q + "%"] * 4
    if fk in ("Asset", "Consumable", "Pharmacy", "Lab", "Expense", "Document"):    # S409: the lanes' kinds
        where += " AND b.kind=?"
        params.append(fk)
    if fs in ("draft", "approved", "rejected", "captured"):
        where += " AND b.status=?"
        params.append(fs)
    npend = db.execute("SELECT COUNT(*) FROM bills WHERE status='draft'").fetchone()[0]
    _s737_cols = _s737_on()                                       # S737: the switch; off = the page as before
    _s737_by_scan = _s737_cols and request.args.get("order", "") != "bill"
    bills = db.execute(
        "SELECT b.*, u.display_name entered_by, datetime(b.created_at,'+330 minutes') s737_ist, "      # S737
        "(SELECT COUNT(*) FROM bill_items bi WHERE bi.bill_id=b.id) nitems "
        "FROM bills b LEFT JOIN users u ON u.id=b.created_by "
        "WHERE " + where + (" ORDER BY b.created_at DESC, b.id DESC LIMIT 300" if _s737_by_scan else      # S737: newest scan first
        " ORDER BY (b.status='draft') DESC, b.bill_date DESC, b.id DESC LIMIT 300"),
        params).fetchall()
    return page("""<h2>All papers{% if s559n is not none %} <a href="{{url_for('s551_desk')}}" id=s559wait class="badge amber" style="text-decoration:none">{{s559n}} waiting on the desk →</a>{% elif npend %} <a href="{{url_for('bills_list',status='draft')}}" class="badge amber" style="text-decoration:none">{{npend}} pending</a>{% endif %}</h2>
<form method=get style="margin-bottom:10px">
<input name=q value="{{q}}" placeholder="vendor / bill no / stamp / item" style="max-width:230px">
<select name=kind onchange="this.form.submit()" style="width:auto;max-width:150px"><option value="">Kind: all</option><option {{'selected' if fk=='Consumable'}}>Consumable</option><option {{'selected' if fk=='Asset'}}>Asset</option><option {{'selected' if fk=='Pharmacy'}}>Pharmacy</option><option {{'selected' if fk=='Lab'}}>Lab</option><option {{'selected' if fk=='Expense'}}>Expense</option><option {{'selected' if fk=='Document'}}>Document</option></select>
<select name=status onchange="this.form.submit()" style="width:auto;max-width:150px"><option value="">Status: all</option><option value=draft {{'selected' if fs=='draft'}}>Not accepted yet (draft)</option><option value=captured {{'selected' if fs=='captured'}}>Filed (captured)</option><option value=approved {{'selected' if fs=='approved'}}>Accepted (approved)</option><option value=rejected {{'selected' if fs=='rejected'}}>Set aside (rejected)</option></select>
{% if s737 and not s737_scan %}<input type=hidden name=order value=bill>{% endif %}<button class="btn small">Search</button>{% if q or fk or fs %} <a class="btn small" href="{{url_for('bills_list')}}">clear</a>{% endif %}</form>{% if s737 %}<div id=s737order style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:-2px 0 10px"><span class=muted>Order</span><a href="{{url_for('bills_list', q=q or None, kind=fk or None, status=fs or None)}}" style="{{s737_btn(s737_scan)}}">Newest scan first</a><a href="{{url_for('bills_list', q=q or None, kind=fk or None, status=fs or None, order='bill')}}" style="{{s737_btn(not s737_scan)}}">Bill date</a><span class=muted style="flex-basis:100%">{% if s737_scan %}Newest scan first (the new default). A wrong printed year or a paper with no date stays where it was scanned.{% else %}By the date printed on the bill — today’s order. A mistyped year jumps to the top and a paper with no date drops to the bottom.{% endif %}</span></div>{% endif %}
<p><a class=btn href="{{url_for('bill_new')}}">+ New bill</a>
<a class="btn small" href="{{url_for('intake')}}">📷 Scan intake</a>
{% if d664_to_sort is defined %}<a class="btn small" href="{{url_for('d664_papers')}}">Clinic papers to sort{% set _d664n = d664_to_sort() %}{% if _d664n %} ({{_d664n}}){% endif %}</a> {% if s551_month_href is defined %}<a class="btn small" href="{{url_for('s551_month')}}">The month</a>{% else %}<a class="btn small" href="{{url_for('d664_month')}}">Clinic consumables by month</a>{% endif %}{% endif %}
{% if is_owner %}{% if s551_on is not defined %}<a class="btn small" href="{{url_for('purchases')}}">\U0001F4C8 Consumption & rate history</a> {% endif %}<a class="btn small" href="{{url_for('lanes_admin')}}">Scan lanes</a>{% endif %}</p>
<table><tr>{% if s737 %}<th>Scanned</th>{% endif %}<th>Stamp</th><th>Status</th><th>{{'Bill date' if s737 else 'Date'}}</th><th>Vendor</th><th>Bill no</th><th>Kind</th><th>Lane</th>{% if s737 %}<th>Where it sits</th>{% endif %}<th>Items</th><th>Total</th></tr>
{% for b in bills %}<tr class="{{'amber' if (b['status']=='draft' or b['dup_flag']=='maybe') else ('red' if b['status']=='rejected' else '')}}">{% if s737 %}<td style="white-space:nowrap">{{s737_scanned(b)}}</td>{% endif %}<td>{{b['stamp_no'] or '\u2014'}}{% if b['dup_of'] %} <span class="badge red" title="duplicate">dup</span>{% endif %}{% if b['late_for'] %} <span class="badge amber" title="belongs to {{b['late_for']}}">late</span>{% endif %}</td>
<td>{{b['status']}}{% if b['ocr_status']=='reading' %} <span class=muted title="reading the bill">📖</span>{% elif b['ocr_status']=='empty' or b['ocr_status']=='failed' %} <span class=muted title="couldn't auto-read">⚠</span>{% endif %}</td><td>{{b['bill_date']|s559_dmy if b['bill_date'] else '\u2014'}}</td>
<td><a href="{{s559_href(b)}}">{{b['vendor'] or '(no vendor)'}}</a></td>
<td>{{b['bill_no'] or '\u2014'}}</td><td>{{b['kind']}}</td>
<td>{% if b['dup_flag']=='maybe' %}<span class="badge amber" title="{{b['dup_why'] or ''}}">second scan of {{dupstamp.get(b['dup_cand']) or ('#'~b['dup_cand'])}}? ({{b['dup_why'] or ''}})</span>
<form method=post action="{{url_for('bill_dup',bid=b['id'])}}" style="display:inline"><input type=hidden name=back value="{{url_for('bills_list')}}"><button class="btn small" name=what value=yes>Duplicate</button> <button class="btn small" name=what value=no>Not duplicate</button></form>
{% elif b['status']=='rejected' %}<span class=muted>{{lane_word(b)}}</span>
{% else %}<a href="{{s559_href(b)}}" title="open the paper">{{lane_word(b)}}</a>{% endif %}</td>
{% if s737 %}<td>{{s737_where(b)}}</td>{% endif %}<td>{{b['nitems']}}</td>
<td>{{'\u20b9%.2f'|format(b['total_amount']) if b['total_amount'] is not none else '\u2014'}}{{s560_mark(b) if s560_mark is defined else ''}}</td></tr>{% endfor %}</table>
{% if not bills %}<p class=muted>No bills{{' match' if q or fk or fs else ' yet'}}. Add one with \u201c+ New bill\u201d.</p>{% endif %}""",
        bills=bills, q=q, fk=fk, fs=fs, npend=npend, lanes=LANES, s737=_s737_cols, s737_scan=_s737_by_scan, s737_scanned=_s737_scan,      # S737
        s737_btn=(lambda on: S737_ON_BTN if on else S737_OFF_BTN), s737_where=_s737_where_pill(db) if _s737_cols else None, lane_order=LANE_ORDER, flow=_flow("All papers", url_for("dashboard")), lane_word=_lane_word_s555, s559n=_s559_desk_n(g.user),      # S559
        dupstamp={r["id"]: r["stamp_no"] for r in db.execute("SELECT id, stamp_no FROM bills WHERE id IN (SELECT dup_cand FROM bills WHERE dup_flag='maybe')")})

BILLFORM_TPL = """<h2>{{'Edit bill' if editing else 'New bill'}}</h2>
<p><a class="btn small" href="{{url_for('bills_list')}}">← All papers</a></p>
<div class=card><h4>Auto-fill from a scanned bill</h4>
<p class=muted>{% if sarvam_on %}Upload a bill image/PDF — the scan is read and the form pre-filled for you to check.{% else %}No reader is on, so this attaches the scan and you fill the form.{% endif %}</p>
<form method=post action="{{url_for('bill_extract')}}" enctype=multipart/form-data>
<input type=file name=bill accept="image/*,.pdf" required style="max-width:260px">
<button class="btn small">Read bill</button></form></div>
<form method=post>
<input type=hidden name=src_stored value="{{src.get('stored','')}}">
<input type=hidden name=src_orig value="{{src.get('orig','')}}">
<input type=hidden name=vendor_phone value="{{hdr.get('vendor_phone','')}}">
<input type=hidden name=vendor_email value="{{hdr.get('vendor_email','')}}">
<div class=card>
{% if editing and hdr.get('kind') in ('Lab','Expense','Document','Pharmacy','Challan','Pharmacy expense','Summary','Pharmacy credit note','Stock voucher','Estimate') %}<label>Kind</label><p style="margin:3px 0"><b>{{hdr.get('kind')}}</b> <span class=muted>kept \u2014 the paper's lane decides it</span></p>{% else %}<label>Kind</label><select name=kind style="width:auto"><option {{'selected' if hdr.get('kind') not in ('Asset','Pharmacy')}}>Consumable</option><option {{'selected' if hdr.get('kind')=='Asset'}}>Asset</option><option {{'selected' if hdr.get('kind')=='Pharmacy'}}>Pharmacy</option></select>{% endif %}
<label>Vendor</label><input name=vendor list=vendorlist value="{{hdr.get('vendor','')}}" placeholder="supplier">
<datalist id=vendorlist>{% for v in vendors %}<option value="{{v}}">{% endfor %}</datalist>
<label>Bill no</label><input name=bill_no value="{{hdr.get('bill_no','')}}">
<label>Bill date</label><input name=bill_date value="{{hdr.get('bill_date') or today}}" placeholder="YYYY-MM-DD">
<label>Bill total (₹)</label><input type=number step=any name=total_amount value="{{hdr.get('total_amount','')}}">
<label>Notes</label><input name=notes value="{{hdr.get('notes','')}}">
{% if src.get('stored') %}<p class=muted>Scan attached: {{src.get('orig','')}}</p>{% endif %}</div>
<div class=card><h4>Items</h4>
<p class=muted>One block per line item; blank blocks are ignored. Consumables use pack / batch / expiry, assets use make / model / serial.</p>
<div id=items>
{% for it in items %}<div class="card litem" style="padding:10px;background:#f7f9fc">
<input name=it_name value="{{it.get('name','')}}" placeholder="item name" style="max-width:220px">
<input name=it_pack value="{{it.get('pack','')}}" placeholder="pack size" style="max-width:130px">
<input name=it_qty type=number step=any value="{{it.get('qty','')}}" placeholder="qty" style="max-width:80px">
<input name=it_rate type=number step=any value="{{it.get('rate','')}}" placeholder="rate" style="max-width:100px">
<input name=it_amount type=number step=any value="{{it.get('amount','')}}" placeholder="amount" style="max-width:110px">
<br><span class=muted>optional —</span>
<input name=it_make value="{{it.get('make','')}}" placeholder="make" style="max-width:110px">
<input name=it_model value="{{it.get('model','')}}" placeholder="model" style="max-width:110px">
<input name=it_serial value="{{it.get('serial','')}}" placeholder="serial" style="max-width:130px">
<input name=it_batch value="{{it.get('batch','')}}" placeholder="batch" style="max-width:110px">
<input name=it_expiry value="{{it.get('expiry','')}}" placeholder="expiry YYYY-MM-DD" style="max-width:150px">
<input name=it_hsn value="{{it.get('hsn','')}}" placeholder="HSN" style="max-width:90px">
</div>{% endfor %}
</div>
<button type=button class="btn small" onclick="addItem()">+ add item</button></div>
<button class="btn">Save bill</button></form>
<script>
function addItem(){
  var box=document.getElementById('items');
  var c=box.querySelector('.litem').cloneNode(true);
  c.querySelectorAll('input').forEach(function(i){i.value='';});
  box.appendChild(c);
}
</script>"""

def _map_bill(data):
    """Tolerantly map a Sarvam extract() result into (hdr, items) for the form.
    Shapes vary, so we probe common key names and never raise."""
    hdr, items = {}, []
    def _cln(v):
        # collapse all whitespace (incl. embedded newlines) to single spaces
        return " ".join(str(v).split()) if v not in (None, "") else ""
    if isinstance(data, list):
        data = data[0] if data else {}
    if not isinstance(data, dict):
        return hdr, items
    for wrap in ("result", "fields", "data", "extraction"):
        if isinstance(data.get(wrap), dict):
            data = data[wrap]
            break
    def g(*keys):
        for k in keys:
            v = data.get(k)
            if v not in (None, ""):
                return v
        return ""
    hdr["vendor"] = _cln(g("vendor", "supplier", "seller", "vendor_name"))
    hdr["vendor_phone"] = _cln(g("vendor_phone", "phone", "contact", "mobile"))
    hdr["vendor_email"] = _cln(g("vendor_email", "email"))
    hdr["bill_no"] = _cln(g("bill_no", "invoice_no", "invoice_number", "bill_number"))
    hdr["bill_date"] = _cln(g("bill_date", "invoice_date", "date"))
    ta = g("total_amount", "total", "grand_total", "amount")
    hdr["total_amount"] = _cln(ta)
    raw = data.get("items") or data.get("line_items") or data.get("lines") or []
    if isinstance(raw, dict):
        raw = [raw]
    for it in (raw if isinstance(raw, list) else []):
        if not isinstance(it, dict):
            continue
        def gi(*keys):
            for k in keys:
                v = it.get(k)
                if v not in (None, ""):
                    return v
            return ""
        items.append({
            "name": _cln(gi("item_name", "name", "description", "item")),
            "pack": _cln(gi("pack_size", "pack", "unit")),
            "qty": _cln(gi("quantity", "qty")),
            "rate": _cln(gi("rate", "unit_rate", "price")),
            "amount": _cln(gi("amount", "total", "value", "line_total")),
            "make": _cln(gi("make", "brand")),
            "model": _cln(gi("model")),
            "serial": _cln(gi("serial_no", "serial")),
            "batch": _cln(gi("batch", "lot")),
            "expiry": _cln(gi("expiry", "expiry_date")),
            "hsn": _cln(gi("hsn", "hsn_sac", "sac")),
        })
    return hdr, items

def _sarvam_on():
    return bool(SARVAM is not None and getattr(SARVAM, "available", lambda: False)() and _sarvam_setting())   # S601 (D747): the owner's setting

def _claude_on():                                                                    # S550 (D723)
    try:
        return bool(CLAUDE is not None and CLAUDE.available(DB_PATH))
    except Exception:
        return False

def _reader_on():                                                                    # S550: a scan can be read by Sarvam OR Claude
    return _sarvam_on() or _claude_on()

def _bill_form_page(hdr=None, items=None, src=None, editing=False):
    items = list(items or [])
    while len(items) < 3:
        items.append({})
    vendors = [r["value"] for r in get_db().execute(
        "SELECT value FROM pick_lists WHERE kind='vendor' AND active=1 ORDER BY value")]
    return page(BILLFORM_TPL, hdr=(hdr or {}), items=items, src=(src or {}),
                vendors=vendors, today=today().isoformat(), sarvam_on=_reader_on(), editing=editing)      # S601: Sarvam OR Claude

def _save_bill_items(db, bid, f):
    cols = ["it_name", "it_pack", "it_qty", "it_rate", "it_amount", "it_make",
            "it_model", "it_serial", "it_batch", "it_expiry", "it_hsn"]
    lists = {c: f.getlist(c) for c in cols}
    def at(c, i):
        v = lists[c]
        return (v[i].strip() if (i < len(v) and v[i] is not None) else "")
    n = 0
    for i in range(len(lists["it_name"])):
        nm = at("it_name", i)
        if not nm:
            continue
        db.execute(
            "INSERT INTO bill_items(bill_id,item_name,pack_size,quantity,rate,amount,"
            "make,model,serial_no,batch,expiry,hsn) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (bid, nm, at("it_pack", i) or None, _num(at("it_qty", i)), _num(at("it_rate", i)),
             _num(at("it_amount", i)), at("it_make", i) or None, at("it_model", i) or None,
             at("it_serial", i) or None, at("it_batch", i) or None,
             _norm_date(at("it_expiry", i)), at("it_hsn", i) or None))
        n += 1
    return n

@app.route("/bills/new", methods=["GET", "POST"])
@checker_required
def bill_new():
    db = get_db()
    if request.method == "POST":
        f = request.form
        kind = f.get("kind") if f.get("kind") in ("Asset", "Consumable") else "Consumable"
        # A-D21 approval lanes: owner-entered bills are self-approved; a manager
        # self-approves Consumables (he IS the checker) but an Asset-kind bill
        # goes to the doctor lane as a draft. Enforced again at /approve.
        if _s566_typed_date(f.get("bill_date")) is False:            # S566 item 5: refused, nothing saved
            flash(S566_DATE_LINE % (f.get("bill_date") or "").strip()[:20])
            return redirect(url_for("bill_new"))
        stamp = next_stamp(db)
        if is_owner() or kind == "Consumable":
            status, app_by, app_at = "approved", g.user["display_name"], _now_ist()
        else:
            status, app_by, app_at = "draft", None, None
        vendor_nm = (f.get("vendor") or "").strip() or None
        cur = db.execute(
            "INSERT INTO bills(kind,vendor,bill_no,bill_date,total_amount,notes,"
            "source_stored,source_orig,created_by,stamp_no,status,"
            "submitted_by,submitted_at,approved_by,approved_at,vendor_phone,vendor_email)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (kind, vendor_nm, (f.get("bill_no") or "").strip() or None,
             _norm_date(f.get("bill_date")), _num(f.get("total_amount")),
             (f.get("notes") or "").strip() or None,
             (f.get("src_stored") or "").strip() or None, (f.get("src_orig") or "").strip() or None,
             g.user["id"], stamp, status,
             g.user["display_name"], _now_ist(), app_by, app_at,
             (f.get("vendor_phone") or "").strip() or None,
             (f.get("vendor_email") or "").strip() or None))
        bid = cur.lastrowid
        n = _save_bill_items(db, bid, f)
        if status == "approved":
            upsert_vendor(db, vendor_nm, f.get("vendor_phone"), f.get("vendor_email"))
        db.commit()
        if status == "draft":
            flash("Bill saved with %d line item(s) — stamp %s — sent for doctor approval (Asset-kind)." % (n, stamp))
        else:
            flash("Bill saved with %d line item(s) — stamp %s." % (n, stamp))
        return redirect(url_for("bill_view", bid=bid))
    return _bill_form_page()

@app.route("/bills/extract", methods=["POST"])
@checker_required
def bill_extract():
    fobj = request.files.get("bill")
    if not (fobj and fobj.filename and "." in fobj.filename):
        flash("No file to read.")
        return redirect(url_for("bill_new"))
    ext = fobj.filename.rsplit(".", 1)[1].lower()
    if ext not in ALLOWED_EXT:
        flash("File type not allowed.")
        return redirect(url_for("bill_new"))
    stored = "bill_%s.%s" % (secrets.token_hex(8), ext)
    fobj.save(os.path.join(UPLOAD_DIR, stored))
    src = {"stored": stored, "orig": secure_filename(fobj.filename)}
    hdr, items = {}, []
    _r = None
    if _claude_on():                                         # S601 (D747): Claude first, as _bg_extract -- bid=None: nothing is recorded
        try:                                                 # in claude_reading, the call is counted (claude_reader.read)
            _r = CLAUDE.read_bill(os.path.join(UPLOAD_DIR, stored), bid=None, db_path=DB_PATH)
        except Exception:
            _r = None
    if _r is not None:
        hdr, items = _r
        flash("Auto-filled from the scan — please review and correct before saving.")
    elif _sarvam_on():                                       # Sarvam, exactly as before
        data, st = SARVAM.extract(os.path.join(UPLOAD_DIR, stored), schema=ASSET_BILL_SCHEMA)
        if st == "done" and data is not None:
            hdr, items = _map_bill(data)
            flash("Auto-filled from the scan — please review and correct before saving.")
        else:
            flash("Couldn't read the bill automatically — enter it manually. The scan is attached.")
    else:
        flash("No reader is on — enter the bill manually. The scan is attached.")       # S601
    return _bill_form_page(hdr, items, src)

@app.route("/bills/<int:bid>/file")
@scan_reader
def bill_file(bid):
    b = get_db().execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
    if not b or not b["source_stored"]:
        abort(404)
    if _private_s544(b):                                         # S544 (F-891)
        abort(403)
    if not _staff_may_see(b, image=True):                        # S440: a scanning login -- its own scans, and any live pharmacy scan
        abort(403)
    path = os.path.join(UPLOAD_DIR, b["source_stored"])
    if not os.path.exists(path):
        abort(404)
    return send_file(path, download_name=b["source_orig"] or "bill",
                     mimetype=mimetypes.guess_type(b["source_orig"] or "")[0] or "application/octet-stream")

@app.route("/bills/<int:bid>")
@scan_reader
def bill_view(bid):
    db = get_db()
    b = db.execute("SELECT b.*, u.display_name entered_by FROM bills b "
                   "LEFT JOIN users u ON u.id=b.created_by WHERE b.id=?", (bid,)).fetchone()
    if not b:
        abort(404)
    if _private_s544(b):                                         # S544 (F-891)
        abort(403)
    items = db.execute("SELECT * FROM bill_items WHERE bill_id=? ORDER BY id", (bid,)).fetchall()
    if g.user["role"] == "reception":                          # S440: read-only, and only what this login scanned itself
        if not _staff_may_see(b):
            abort(403)
        return _bill_view_staff(b, items)
    blank = not (b["vendor"] or b["total_amount"] or items)
    return page("""<h2>Bill <span class=muted>{{b['bill_no'] or ''}}</span>
{% if b['stamp_no'] %}<span class=badge style="background:#3a5a78;color:#fff">{{b['stamp_no']}}</span>{% endif %}
{% if b['status']=='draft' %}<span class="badge amber" id=s559badge>Waiting</span>
{% elif b['status']=='rejected' %}<span class="badge red" id=s559badge>Set aside</span>
{% elif b['status']=='captured' %}<span class=badge id=s559badge style="background:#5b6b7f;color:#fff">Filed</span>
{% elif b['status']=='approved' %}<span class="badge green" id=s559badge>Accepted</span>
{% else %}<span class=badge id=s559badge>{{b['status']}}</span>{% endif %}</h2>
<p><a class="btn small" href="{{url_for('bills_list')}}">← All papers</a>
{% if s559desk %}<a class="btn small" id=s559desk href="{{s559desk}}" style="background:#2b6e4f">Open on the sorting desk</a>{% endif %}
{% if b['ocr_status']=='reading' %}<span class="badge amber">📖 reading the bill…</span>
{% elif b['ocr_status']=='read' %}<span class="badge green">✓ auto-read</span>
{% elif b['ocr_status']=='empty' %}<span class="badge amber">couldn't auto-read — type it in</span>
{% elif b['ocr_status']=='failed' %}<span class="badge red">read failed — type it in</span>{% endif %}
{% if sarvam_on and b['source_stored'] and b['status'] in ('draft','approved') %}<form method=post action="{{url_for('bill_reread',bid=b['id'])}}" style="display:inline"><button class="btn small">🔄 Re-read</button></form>{% endif %}
{% if b['status']=='draft' %}<a class="btn small" href="{{url_for('bill_edit',bid=b['id'])}}">Complete / edit</a>
{% if b['kind']!='Asset' or is_owner %}
<form method=post action="{{url_for('bill_approve',bid=b['id'])}}" style="display:inline"
 onsubmit="return confirm('{{ 'This bill has NO vendor, total or items - approve it EMPTY anyway?' if blank else 'Approve this bill?' }}')">{% if blank %}<input type=hidden name=confirm_blank value="1">{% endif %}<button class="btn small" style="background:#2e7d5b">Approve{{ ' anyway' if blank else '' }}</button></form>
<form method=post action="{{url_for('bill_reject',bid=b['id'])}}" style="display:inline"
 onsubmit="return confirm('Reject this bill? It stays on record.')">
<input name=reason placeholder="reason" style="max-width:140px;display:inline">
<button class="btn small danger">Reject</button></form>
{% else %}<span class="badge amber">Asset-kind — doctor approval needed</span>{% endif %}
{% endif %}
{% if is_owner %}<form method=post action="{{url_for('bill_delete',bid=b['id'])}}" style="display:inline" onsubmit="return confirm('Delete this bill and all its items?')"><button class="btn small danger">Delete</button></form>{% endif %}</p>
{% if b['source_stored'] %}<div class=card id=s559scan style="padding:6px"><iframe src="{{url_for('bill_file',bid=b['id'])}}" title="the scan" style="display:block;width:100%;height:70vh;border:0;border-radius:6px;background:#fbfaf7"></iframe><div style="margin:4px 2px 0"><a href="{{url_for('bill_file',bid=b['id'])}}" target=_blank>Open the file</a></div></div>{% endif %}
<div class=grid>
<div class=card><b>Vendor:</b> {{b['vendor'] or '—'}}<br><b>Bill no:</b> {{b['bill_no'] or '—'}}<br>
<b>Date:</b> {{b['bill_date'] or '—'}}{% if s566_bad_date is defined and s566_bad_date(b['bill_date']) %} <span class="badge amber" id=s566date>date looks misread — check</span>{% endif %}{% if b['late_for'] %} <span class="badge amber">late — belongs to {{b['late_for']}}</span>{% endif %}<br>
{% if s625_counts and b['bill_month'] and s625_counts != b['bill_month'] %}<b>Month:</b> {{month_label(s625_counts)}} <span class=muted id=s625month>(the bill's own date — scanned as {{month_label(b['bill_month'])}}; to count it elsewhere, choose an earlier month below or correct its date)</span>{% else %}<b>Month:</b> {{month_label(b['bill_month']) if b['bill_month'] else ('from the bill date' if b['bill_date'] else 'not set')}}{% endif %}
<form method=post action="{{url_for('bill_month_set',bid=b['id'])}}" style="display:inline"><select name=bill_month style="width:auto;max-width:170px">{% for ym in months %}<option value="{{ym}}" {{'selected' if b['bill_month']==ym}}>{{month_label(ym)}}</option>{% endfor %}</select> <button class="btn small">set</button></form><br>
<b>Kind:</b> {{b['kind']}}<br>
{% if d664_group_label is defined and (b['lane'] or 'clinic')!='pharmacy' and b['status']!='rejected' %}{% if (b['lane'] or 'clinic')=='clinic' %}<b>Group:</b> {{d664_group_label(b) or 'not sorted yet'}} <a class="btn small" href="{{url_for('d664_paper',bid=b['id'],back=(request.script_root or '')~request.path)}}">{{'change' if d664_group_label(b) else 'choose'}}</a> {% endif %}{% if d664_warranty_label is defined and (b['lane'] or 'clinic')=='owner_expense' %}<b>Warranty:</b> {{d664_warranty_label(b) or 'not noted'}} <a class="btn small" href="{{url_for('d664_paper',bid=b['id'],back=(request.script_root or '')~request.path)}}">{{'change' if d664_warranty_label(b) else 'note it'}}</a> {% endif %}{% if d664_can_join is defined %}<a class="btn small" style="margin-left:10px" href="{{url_for('d664_join',bid=b['id'],back=(request.script_root or '')~request.path)}}">join pages</a>{% endif %}<br>{% endif %}
<b>Lane:</b> {{lanes[b['lane'] or 'clinic'][0]}}{% if b['status']!='rejected' %} <form method=post action="{{url_for('bill_lane',bid=b['id'])}}" style="display:inline"><select name=lane style="width:auto;max-width:190px">{% for k in lane_order %}<option value="{{k}}" {{'selected' if (b['lane'] or 'clinic')==k}}>{{lanes[k][0]}}</option>{% endfor %}</select> <button class="btn small">move</button></form>{% endif %}<br>
{{s557_line}}{% if b['dup_of'] %}<span class="badge red">duplicate of {{dupstamp or ('#'~b['dup_of'])}}</span>{% if is_owner and b['status']=='rejected' and (b['lane'] or '')=='pharmacy' and not b['page_of'] %} <form method=post id=s826restore action="{{url_for('bill_restore_s826',bid=b['id'])}}" style="display:inline" onsubmit="return confirm('Restore this scan? It goes back to Filed and is no longer a duplicate.')"><button class="btn small">Restore — not a duplicate</button></form>{% endif %}<br>{% endif %}
{% if b['page_of'] %}<span class="badge amber">a page of <a href="{{url_for('bill_view',bid=b['page_of'])}}">{{pagestamp or ('#'~b['page_of'])}}</a> (joined automatically)</span><br>{% endif %}
{% if pages %}<span class="badge green">pages joined: {% for p in pages %}<a href="{{url_for('bill_view',bid=p['id'])}}">{{p['stamp_no']}}</a> {% endfor %}</span><br>{% endif %}
{% if b['dup_flag']=='maybe' %}<span class="badge amber">second scan of {{candstamp or ('#'~b['dup_cand'])}}? — {{b['dup_why'] or ''}}</span>
<form method=post action="{{url_for('bill_dup',bid=b['id'])}}" style="display:inline"><button class="btn small" name=what value=yes>Duplicate</button> <button class="btn small" name=what value=no>Not duplicate</button></form><br>{% endif %}
<b>Total:</b> {{'₹%.2f'|format(b['total_amount']) if b['total_amount'] is not none else '—'}}{{s560_paid(b) if s560_paid is defined else ''}}</div>
<div class=card>{% if b['notes'] %}{{b['notes']}}<br>{% endif %}
{% if b['submitted_by'] %}<span class=muted>submitted by <b>{{b['submitted_by']}}</b> {{b['submitted_at'] or ''}}</span><br>{% endif %}
{% if b['approved_by'] and b['status'] in ('approved','rejected') %}<span class=muted>{{'rejected' if b['status']=='rejected' else 'approved'}} by <b>{{b['approved_by']}}</b> {{b['approved_at'] or ''}}</span><br>{% endif %}
{% if b['reject_reason'] %}<span class=muted>reason: {{b['reject_reason']}}</span><br>{% endif %}
<span class=muted>entered by {{b['entered_by'] or b['submitted_by'] or '—'}} {{b['created_at'][:10]}}</span>
{% if b['source_stored'] %}<br>📄 <a href="{{url_for('bill_file',bid=b['id'])}}">{{b['source_orig'] or 'scanned bill'}}</a>{% endif %}</div></div>
<div class=card><h4>Items</h4>
<table><tr><th>Item</th><th>Pack</th><th>Qty</th><th>Rate</th><th>Amount</th><th>Details</th><th>Asset</th></tr>
{% for it in items %}<tr><td><a href="{{url_for('purchases')}}?item={{it['item_name']|urlencode}}">{{it['item_name']}}</a></td>
<td>{{it['pack_size'] or '—'}}</td><td>{{it['quantity'] if it['quantity'] is not none else '—'}}</td>
<td>{{'₹%.2f'|format(it['rate']) if it['rate'] is not none else '—'}}</td>
<td>{{'₹%.2f'|format(it['amount']) if it['amount'] is not none else '—'}}</td>
<td class=muted>{% if it['make'] %}{{it['make']}} {% endif %}{% if it['model'] %}{{it['model']}} {% endif %}{% if it['serial_no'] %}· s/n {{it['serial_no']}} {% endif %}{% if it['batch'] %}· batch {{it['batch']}} {% endif %}{% if it['expiry'] %}· exp {{it['expiry']}}{% endif %}{% if it['hsn'] %} · HSN {{it['hsn']}}{% endif %}</td>
<td>{% if it['asset_id'] %}<a href="{{url_for('asset_view',aid=it['asset_id'])}}">✓ #{{it['asset_id']}}</a>{% elif b['status']=='approved' and is_owner %}<a href="{{url_for('asset_edit', bill_item=it['id'])}}">+ asset</a>{% else %}<span class=muted>—</span>{% endif %}</td></tr>{% endfor %}</table>
{% if not items %}<p class=muted>No line items on this bill.</p>{% endif %}</div>""",
        b=b, items=items, sarvam_on=_reader_on(), blank=blank, lanes=LANES, lane_order=LANE_ORDER, s557_line=_s557_paper_line(b), s559desk=_s559_desk_href(b),
        flow=_flow("Bill " + (b["stamp_no"] or ("#%d" % bid)), url_for("bills_list")),
        months=_bill_months_s551(b), month_label=_month_label,                            # S435; S551: + its own month and the 12 before
        s625_counts=_s625_counts(db, bid),                                                  # S625 (F-980): the month it counts in
        dupstamp=(db.execute("SELECT stamp_no FROM bills WHERE id=?", (b["dup_of"],)).fetchone() or [None])[0] if b["dup_of"] else None,
        candstamp=(db.execute("SELECT stamp_no FROM bills WHERE id=?", (b["dup_cand"],)).fetchone() or [None])[0] if b["dup_cand"] else None,
        pagestamp=(db.execute("SELECT stamp_no FROM bills WHERE id=?", (b["page_of"],)).fetchone() or [None])[0] if ("page_of" in b.keys() and b["page_of"]) else None,
        pages=(db.execute("SELECT id, stamp_no FROM bills WHERE page_of=? ORDER BY id", (bid,)).fetchall() if "page_of" in b.keys() else []))


@app.route("/bills/<int:bid>/s441", methods=["POST"])
@scan_reader
def bill_answer_s441(bid):
    """S441: one answer from "Scan ka kaam" (Purchase orders) -- Shavez, reception or the owner. The first answer settles it."""
    if S441 is None:
        return jsonify(ok=False, error="unavailable", message="Abhi nahi ho sakta."), 503
    j = request.get_json(silent=True) or {}
    try:
        qid = int(j.get("q") or request.form.get("q") or 0)
    except (TypeError, ValueError):
        qid = 0
    ans = str(j.get("answer") or request.form.get("answer") or "").strip().lower()
    db = get_db()
    S441.ensure(db)
    q = db.execute("SELECT bill_id FROM scan_question WHERE id=?", (qid,)).fetchone()
    if not q or q[0] != bid:
        return jsonify(ok=False, error="no_such_question", message="Yeh sawaal ab nahi hai."), 404
    who = S441.who_label(g.user["username"], g.user["display_name"], request.cookies)
    if S441.is_shared_login(g.user["username"]) and not S441.who_name(request.cookies):
        return jsonify(ok=False, error="who_needed", message="Pehle apna naam chuniye."), 428
    ok, msg = S441.answer(db, qid, ans, who)
    if not ok:
        return jsonify(ok=False, error=msg, message="Jawab nahi liya gaya (%s)." % msg), 400
    return jsonify(ok=True, q=qid, answer=ans, by=who, already=msg.startswith("already"),
                   message=("Pehle hi jawab ho chuka: %s" % msg[9:]) if msg.startswith("already:") else "Jawab darj — %s." % who)


@app.route("/bills/<int:bid>/delete", methods=["POST"])
@owner_required
def bill_delete(bid):
    db = get_db()
    # S563 (NEW2 + S557-K2-N2): in ONE transaction -- every live payment this paper proves is voided with its allocations (the
    # desk's own helpers, through sys.modules), so the bill a deleted receipt paid reads unpaid again; assets.bill_id is cleared
    # where it pointed here; one 'paper_deleted' audit row. Refused, nothing changed, when the desk module is not loaded.
    b = db.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
    if b is not None:
        _sd = _sys.modules.get("sorting_desk")
        if _sd is None or not hasattr(_sd, "_s560_void_own") or not hasattr(_sd, "_s560_void_allocs"):
            flash("%s was not deleted: the sorting desk is not loaded, and it is what voids a payment the paper proves. "
                  "Nothing was changed." % (b["stamp_no"] or "#%d" % bid))
            return redirect(url_for("bill_view", bid=bid))
        try:
            try:
                pays = db.execute("SELECT * FROM paper_payment WHERE proof_bill_id=? AND proof_created_at=? AND voided_at='' ORDER BY id",
                                  (bid, b["created_at"] or "")).fetchall()
            except sqlite3.OperationalError:
                pays = []
            for _p in pays:
                _sd._s560_void_own(db, _p, b, "paper deleted")
                _sd._s560_void_allocs(db, _p["id"])
            _na = db.execute("UPDATE assets SET bill_id=NULL WHERE bill_id=?", (bid,)).rowcount
            _audit_bill(db, bid, "paper_deleted", {"stamp": b["stamp_no"], "created_at": b["created_at"],
                                                  "payments_voided": [_p["id"] for _p in pays], "assets_cleared": _na})
            db.execute("DELETE FROM bill_items WHERE bill_id=?", (bid,))
            db.execute("DELETE FROM bills WHERE id=?", (bid,))
            db.commit()
        except Exception as _ex:                                      # noqa: BLE001
            db.rollback()
            flash("Not deleted (%s). Nothing was changed." % type(_ex).__name__)
            return redirect(url_for("bill_view", bid=bid))
        flash("Bill deleted." + (" Its payment record is voided (kept on record) — the bill it paid reads unpaid again." if pays else ""))
        return redirect(url_for("bills_list"))
    db.execute("DELETE FROM bill_items WHERE bill_id=?", (bid,))
    db.execute("DELETE FROM bills WHERE id=?", (bid,))
    db.commit()
    flash("Bill deleted.")
    return redirect(url_for("bills_list"))

# ---------------------------------------------------------------- A-D21: reception intake
def _set_ocr_status(bid, s):
    db = sqlite3.connect(DB_PATH)
    try:
        db.execute("UPDATE bills SET ocr_status=? WHERE id=?", (s, bid)); db.commit()
    finally:
        db.close()

def _s550_claude_before_s750(bid, path):   # S1729: the first body, under the name the next layer calls
    """S550 (D723): Claude reads the scan. Returns (hdr, items) to fill, or None -- then Sarvam reads exactly as before.
    Not sent to Claude: the Other-document lane and the Personal and Resumes sections (a person's papers; Sarvam as before),
    and a patient's paper (S555: belt and braces -- it sits on Other document already) -- the one test, see _s601_asked below.
    S601 (D747): a pharmacy paper -- a bill or a challan -- is filled by Claude like the clinic lanes: the one reading fills
    the paper (header and items, only what is empty); Sarvam is the fall-back, and reads nothing while its setting is off."""
    if CLAUDE is None:
        return None
    try:
        if not CLAUDE.available(DB_PATH):
            return None
        if not _s601_asked(bid):                                                                         # S555 item 8; S601
            return None
        return CLAUDE.read_bill(path, bid=bid, db_path=DB_PATH)
    except Exception:
        return None

def _bg_extract_before_s618(bid, path, _reading=None):   # S1729: the first body, under the name the next layer calls
    """Sarvam fill of a bill from its stored scan. OWN db connection (thread-safe).
    Fills ONLY empty header fields and only adds items when none exist yet, so it
    never clobbers checker edits. Records an ocr_status so the read is NEVER silent:
    'read' (bill has data after reading), 'empty' (read OK but nothing found),
    'failed' (extract errored / not done). Runs on drafts AND approved bills --
    non-clobber makes that safe, and it lets a read lost to a restart be recovered."""
    try:
        _cr = _reading if _reading is not None else _s550_claude(bid, path)    # S550 (D723): Claude reads first
        if _cr is not None:
            hdr, items = _cr
        else:                                                # Sarvam, exactly as before
            if not _sarvam_on():
                _set_ocr_status(bid, "failed")
                _s601_retry(bid, path)                       # S601 (D747 item 4): Claude could not read it -- the app tries again by itself
                return "failed"
            data, st = SARVAM.extract(path, schema=ASSET_BILL_SCHEMA)
            if st != "done" or data is None:
                _set_ocr_status(bid, "failed"); return "failed"
            hdr, items = _map_bill(data)
        db = sqlite3.connect(DB_PATH); db.row_factory = sqlite3.Row
        try:
            b = db.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
            if not b:
                return "failed"
            sets, vals = [], []
            for col, key, fn in (("vendor", "vendor", str), ("bill_no", "bill_no", str),
                                 ("bill_date", "bill_date", (_norm_date if _s566_pharm(b) else _s566_full_date)),      # S566 item 5
                                 ("total_amount", "total_amount", _num),
                                 ("vendor_phone", "vendor_phone", str),
                                 ("vendor_email", "vendor_email", str)):
                if not b[col] and hdr.get(key):
                    v = fn(hdr[key])
                    if v not in (None, ""):
                        sets.append("%s=?" % col); vals.append(v)
            if sets:
                db.execute("UPDATE bills SET %s WHERE id=?" % ",".join(sets), (*vals, bid))
            if items and db.execute("SELECT COUNT(*) FROM bill_items WHERE bill_id=?",
                                    (bid,)).fetchone()[0] == 0:
                for it in items:
                    if not it.get("name"):
                        continue
                    db.execute(
                        "INSERT INTO bill_items(bill_id,item_name,pack_size,quantity,rate,amount,"
                        "make,model,serial_no,batch,expiry,hsn) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                        (bid, it["name"], it.get("pack") or None, _num(it.get("qty")),
                         _num(it.get("rate")), _num(it.get("amount")), it.get("make") or None,
                         it.get("model") or None, it.get("serial") or None, it.get("batch") or None,
                         _norm_date(it.get("expiry")), it.get("hsn") or None))
            _audit_bill(db, bid, "filled", {"by": "claude" if _cr is not None else "sarvam", "items": len(items or [])})   # S601 (F-949)
            # terminal status reflects the RESULTING bill state, so a re-read of an
            # already-filled bill stays 'read' and a genuinely blank scan reads 'empty'.
            b2 = db.execute("SELECT vendor, total_amount FROM bills WHERE id=?", (bid,)).fetchone()
            nit = db.execute("SELECT COUNT(*) FROM bill_items WHERE bill_id=?", (bid,)).fetchone()[0]
            status = "read" if (b2["vendor"] or b2["total_amount"] or nit) else "empty"
            db.execute("UPDATE bills SET ocr_status=? WHERE id=?", (status, bid))
            _set_late(db, bid)                               # S409: the OCR's bill_date decides the month it belongs to
            _dup_after_ocr(db, bid)                          # S409: layer (b) -- the triple, or the amber near-miss
            db.commit()
            if S441 is not None:                             # S441: a forgotten page joined, a sure double set aside, a question asked
                try:
                    S441.run_pass(db, only=bid, upload_dir=UPLOAD_DIR)
                except Exception:
                    pass
            _cp = globals().get("_clinic_papers")           # S532: the system sends the scan home from its own history (fail-soft)
            if _cp is not None and hasattr(_cp, "auto_home"):
                try:
                    _cp.auto_home(db, bid)
                except Exception:
                    pass
            return status
        finally:
            db.close()
    except Exception:
        try:
            _set_ocr_status(bid, "failed")
        except Exception:
            pass
        return "failed"

# ---------------------------------------------------------------- S409 (D625, 26-Sep-2026): five lanes, the duplicate guard, late bills
# THE OWNER: "whoever holds the paper scans it at once and writes the number on it; a paper already carrying a B-number is
# never scanned again; each person's drop-down opens on their own head; the server catches duplicates; late bills file by
# their own date." Ownership: PARENT (the asset app). The pharmacy lane keeps its S219 meaning; S403's pre-fill still lands.
LANES = {
    "clinic":        ("Clinic bill \u2014 asset or consumable", "Consumable", "draft"),
    "pharmacy":      ("Pharmacy purchase \u2014 Sanjeevni", "Pharmacy", "captured"),
    "lab_purchase":  ("Lab purchase \u2014 NK Pathology", "Lab", "captured"),
    "owner_expense": ("Personal expense", "Expense", "captured"),           # S544 (D719): was "Dr MK expense"; Dr MK / Dr Bhawna in bills.pe_who
    "other_doc":     ("Other document \u2014 not a bill", "Document", "captured"),
}
LANE_ORDER = ("clinic", "pharmacy", "lab_purchase", "owner_expense", "other_doc")
LANE_DEFAULTS = {"sukhveer": "lab_purchase", "awdhesh": "clinic", "darpan": "pharmacy", "manoj": "owner_expense"}
KIND_LANE = {"Pharmacy": "pharmacy", "Lab": "lab_purchase", "Expense": "owner_expense", "Document": "other_doc"}
# S555 item 6: one short word per lane -- the one place the bills list's Lane column reads (it showed "Clinic" for a rejected
# row and "Clinic bill" for a live one: the label was cut at the first space in one branch and at the dash in the other).
LANE_WORD = {"clinic": "Clinic", "pharmacy": "Pharmacy", "lab_purchase": "NK Pathology", "owner_expense": "Personal expense",
             "other_doc": "Other document"}


def _lane_word_s555(b):
    """S555: the lane of a bills-list row in one word -- a live or a rejected row alike; an old row with no lane by its kind."""
    try:
        ln = b["lane"] or KIND_LANE.get(b["kind"], "clinic")
    except (IndexError, KeyError):
        ln = "clinic"
    return LANE_WORD.get(ln) or LANES.get(ln, (ln or "",))[0].split(" \u2014 ")[0]
RECENT_S737 = "S737"          # S737_RECENT_SCANS (D845 item 2): recent scans by scan date -- the owner's mock-up, 'final' 06-Nov
S737_NOW = None               # a walk sets a made-up 'now' (UTC, SQLite form) here; None = the clock
S737_RANGES = (7, 14, 30)
S737_FILTERS = (("all", "All"), ("need", "Needs someone"), ("clinic", "Clinic"), ("lab_purchase", "NK"), ("owner_expense", "Dr MK"),
                ("pharmacy", "Pharmacy"))
S737_LANE = {"clinic": "Clinic", "pharmacy": "Pharmacy", "lab_purchase": "NK", "owner_expense": "Dr MK", "other_doc": "Other document"}
S737_TONE = {"desk": "background:#fdf0d5;color:#7a4a00", "ok": "background:#e3f1e6;color:#1e5b2c", "page": "background:#e4ecf7;color:#1d4f86",
             "bad": "background:#fbe4e1;color:#8a2116", "off": "background:#eceef1;color:#3e4a57"}
S737_ON_BTN = ("display:inline-flex;align-items:center;min-height:44px;padding:0 14px;border-radius:8px;border:1px solid #20364f;"
               "background:#20364f;color:#ffffff;font-size:14px;text-decoration:none;box-sizing:border-box")
S737_OFF_BTN = ("display:inline-flex;align-items:center;min-height:44px;padding:0 14px;border-radius:8px;border:1px solid #c3cbd5;"
                "background:#ffffff;color:#1f2933;font-size:14px;text-decoration:none;box-sizing:border-box")


def _s737_on():
    """S737: the owner's switch on /admin (settings recent.on), installed OFF."""
    try:
        return (setting_or("recent.on", "off") or "").strip().lower() == "on"
    except Exception:                                             # noqa: BLE001
        return False


def _s737_lane(b):
    ln = b["lane"] or KIND_LANE.get(b["kind"], "clinic")
    if ln == "owner_expense":
        try:
            return (b["pe_who"] or "").strip() or "Dr MK"
        except (IndexError, KeyError):
            return "Dr MK"
    return S737_LANE.get(ln, ln or "Clinic")


def _s737_scan(b):
    """The scan's IST time as dd-mm-yyyy HH:MM (created_at is SQLite UTC; +330 minutes, clinic_papers.MONTH_OF's rule)."""
    try:
        s = b["s737_ist"] or ""
    except (IndexError, KeyError):
        s = ""
    return ("%s-%s-%s %s" % (s[8:10], s[5:7], s[:4], s[11:16])) if len(s) >= 16 else "\u2014"


def _s737_wait(db, owner):
    """The ids on the desk's own list (sorting_desk.waiting: (paper, why) pairs), built once per request."""
    try:
        c = g.get("_s737_wait")
        if c is not None and c[0] == owner:
            return c[1]
    except Exception:                                             # noqa: BLE001
        c = None
    sd = _s559_desk_mod()
    try:
        wait = {(x[0] if isinstance(x, tuple) else x)["id"] for x in sd.waiting(db, owner)} if sd is not None else set()
    except Exception as _ex:                                      # noqa: BLE001
        print("S737 desk list: %s" % _ex, file=_sys.stderr)
        wait = set()
    try:
        g._s737_wait = (owner, wait)
    except Exception:                                             # noqa: BLE001
        pass
    return wait


def _s737_where_fn(db, owner):
    """One request's 'where it sits': (words, tone) for a paper. The desk's own list (sorting_desk.waiting) once per request."""
    sd = _s559_desk_mod()
    wait = _s737_wait(db, owner)
    names = dict(getattr(sd, "DEST_NAME", {}) or {})
    names["patient_paper"] = "Surgical case pack"
    stm = _sys.modules.get("stationery")
    try:
        keys = set(stm.suppliers(db)) if stm is not None else set()      # read once per page, not once per row
    except Exception:                                             # noqa: BLE001
        keys = set()

    def listed(b):
        try:
            return bool(keys) and bool(b["vendor"]) and stm._skey(b["vendor"]) in keys
        except Exception:                                         # noqa: BLE001
            return False

    def where(b):
        st = b["status"] or ""
        ln = b["lane"] or KIND_LANE.get(b["kind"], "clinic")
        sg = b["subgroup"] or ""
        unread = (b["ocr_status"] or "") in ("failed", "empty") and not (b["vendor"] or "").strip()
        if b["id"] in wait:                                       # the desk's own list first: it names what needs a person
            return ("Read failed \u2014 scan again", "bad") if unread else ("On the desk \u2014 waiting", "desk")
        if b["dup_of"]:
            return "Second scan", "off"
        if st == "rejected":
            return "Set aside", "off"
        if unread:
            return "Read failed \u2014 scan again", "bad"
        if ln == "pharmacy":
            return ("Filed (pharmacy)", "ok") if st in ("captured", "approved") else ("Pharmacy \u2014 not filed yet", "desk")
        if listed(b):
            return "Stationery page", "page"
        if sg:
            return names.get(sg, sg.replace("_", " ").capitalize()), ("ok" if st in ("approved", "captured") else "page")
        if st == "approved":
            return "Accepted", "ok"
        if st == "captured":
            return "Filed", "ok"
        return "Not accepted yet", "desk"
    return where


def _s737_esc(s):
    from markupsafe import escape as _e
    return _e(s)


def _s737_pill(w):
    return Markup('<span style="%s;padding:3px 8px;border-radius:999px;font-size:13px;white-space:nowrap">%s</span>'
                  % (S737_TONE.get(w[1], S737_TONE["off"]), _s737_esc(w[0])))


def _s737_where_pill(db):
    """All papers' Where it sits cell: one desk read per page."""
    fn = _s737_where_fn(db, is_owner())
    return lambda b: _s737_pill(fn(b))


def _s737_recent(db, owner, days, filt):
    """The last <days> IST days of scans, newest first, grouped by IST scan day; the counts for the three tiles."""
    ref = S737_NOW or "now"
    have = {r[1] for r in db.execute("PRAGMA table_info(bills)")}
    po = " AND b.page_of IS NULL" if "page_of" in have else ""
    pers = "" if owner else " AND COALESCE(b.subgroup,'')<>'personal'"
    today = db.execute("SELECT date(?,'+330 minutes')", (ref,)).fetchone()[0]
    yday = db.execute("SELECT date(?,'+330 minutes','-1 day')", (ref,)).fetchone()[0]
    rows = db.execute("SELECT b.*, datetime(b.created_at,'+330 minutes') AS s737_ist FROM bills b "
                      "WHERE date(b.created_at,'+330 minutes') >= date(?,'+330 minutes',?) AND date(b.created_at,'+330 minutes') <= ?"
                      + po + pers + " ORDER BY b.created_at DESC, b.id DESC LIMIT 3000", (ref, "-%d days" % (days - 1), today)).fetchall()
    where = _s737_where_fn(db, owner)
    out, groups, today_n, bad_n = [], {}, 0, 0
    for b in rows:
        w = where(b)
        day = (b["s737_ist"] or "")[:10]
        if day == today:
            today_n += 1
        if w[1] == "bad":
            bad_n += 1
        ln = b["lane"] or KIND_LANE.get(b["kind"], "clinic")
        if filt == "need" and w[1] not in ("desk", "bad"):
            continue
        if filt not in ("all", "need") and ln != filt:
            continue
        if day not in groups:
            try:
                d = datetime.date(int(day[:4]), int(day[5:7]), int(day[8:10]))
                lab = d.strftime("%a %d-%b")
            except ValueError:
                lab = day or "\u2014"
            if day == today:
                lab = "Today \u00b7 " + lab
            elif day == yday:
                lab = "Yesterday \u00b7 " + lab
            groups[day] = {"label": lab, "rows": []}
            out.append(groups[day])
        unread = w[1] == "bad"
        groups[day]["rows"].append({"time": (b["s737_ist"] or "")[11:16], "stamp": b["stamp_no"] or ("#%d" % b["id"]),
                                    "supplier": (b["vendor"] or "").strip() or "(not read)",
                                    "kind": "\u2014" if unread else ("Document" if (ln == "other_doc" and not b["doc_kind"]) else (b["doc_kind"] or "bill").replace("_", " ").capitalize()),
                                    "lane": _s737_lane(b), "where": w[0], "wstyle": S737_TONE.get(w[1], S737_TONE["off"]),
                                    "href": _s559_paper_href(b)})
    for g_ in out:
        n = len(g_["rows"])
        g_["count"] = "%d scan%s" % (n, "" if n == 1 else "s")
    return {"days": out, "today_n": today_n, "bad_n": bad_n}


_S737_HOME_TPL = """<div id=s737home style="display:flex;flex-direction:column;gap:14px;margin:0 0 16px">
<div style="display:flex;flex-wrap:wrap;gap:12px">
{% if desk is not none %}<a href="{{url_for('s551_desk')}}" class=card style="flex:1 1 220px;margin:0;text-decoration:none;color:inherit"><div class=muted>On the desk</div><b style="font-size:24px">{{desk}} waiting</b></a>{% endif %}
<div class=card style="flex:1 1 220px;margin:0"><div class=muted>Scanned today</div><b style="font-size:24px">{{r.today_n}} paper{{'' if r.today_n == 1 else 's'}}</b></div>
<div class=card style="flex:1 1 220px;margin:0"><div class=muted>Read failed — scan again</div><b style="font-size:24px">{{r.bad_n}} paper{{'' if r.bad_n == 1 else 's'}}</b></div>
</div>
<div class=card id=s737recent style="margin:0">
<div style="display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center;justify-content:space-between">
<div><h3 style="margin:0">Recent scans</h3><div class=muted>Newest scan first, by the day it was scanned — whatever date is printed on the paper.</div></div>
<div style="display:flex;gap:6px" role=group aria-label="How many days">{% for n in ranges %}<a href="{{n.href}}" style="{{n.style}}">{{n.label}}</a>{% endfor %}</div>
</div>
<div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:10px" role=group aria-label="Show">{% for f in filters %}<a href="{{f.href}}" style="{{f.style}}">{{f.label}}</a>{% endfor %}</div>
{% for d in r.days %}<div style="margin-top:12px"><div style="display:flex;justify-content:space-between;align-items:baseline;padding:8px 2px;border-bottom:2px solid #20364f"><b>{{d.label}}</b><span class=muted>{{d.count}}</span></div>
<div style="overflow-x:auto"><div style="min-width:760px">{% for p in d.rows %}<a href="{{p.href}}" class=s737row style="display:grid;grid-template-columns:64px 84px minmax(0,2fr) 96px 110px minmax(0,1.6fr) 56px;gap:10px;align-items:center;padding:10px 2px;border-bottom:1px solid #e6e9ee;text-decoration:none;color:inherit;min-height:44px;box-sizing:border-box"><span class=muted>{{p.time}}</span><b>{{p.stamp}}</b><span>{{p.supplier}}</span><span>{{p.kind}}</span><span>{{p.lane}}</span><span><span style="{{p.wstyle}};padding:3px 8px;border-radius:999px;font-size:13px">{{p.where}}</span></span><span style="color:#1d4f86;text-align:right">Open</span></a>{% endfor %}</div></div></div>{% endfor %}
{% if not r.days %}<p class=muted>No scans of this kind in these days.</p>{% endif %}
<p class=muted style="margin:10px 0 0">Columns: time scanned · stamp · supplier · kind · lane · where it sits now. Older scans: <a href="{{url_for('bills_list')}}">All papers</a>.</p>
</div></div>"""


def _s737_home(u):
    """S737: the home page's Recent scans for the owner and Shavez; '' when the switch is off or the login is another's."""
    try:
        role = _s559_role(u)
        if not _s737_on() or role not in ("owner", "manager"):
            return Markup("")
        db = get_db()
        try:
            days = int(request.args.get("rs", "14"))
        except (TypeError, ValueError):
            days = 14
        days = days if days in S737_RANGES else 14
        filt = request.args.get("rf", "all")
        filt = filt if filt in dict(S737_FILTERS) else "all"
        r = _s737_recent(db, role == "owner", days, filt)
        ranges = [{"label": "%d days" % n, "style": S737_ON_BTN if n == days else S737_OFF_BTN,
                   "href": url_for("dashboard", rs=n, rf=(filt if filt != "all" else None)) + "#s737recent"} for n in S737_RANGES]
        filters = [{"label": l, "style": S737_ON_BTN if k == filt else S737_OFF_BTN,
                    "href": url_for("dashboard", rs=(days if days != 14 else None), rf=(k if k != "all" else None)) + "#s737recent"}
                   for k, l in S737_FILTERS]
        return Markup(render_template_string(_S737_HOME_TPL, r=r, ranges=ranges, filters=filters, desk=(len(_s737_wait(db, role == "owner")) if _s559_desk_open(u) else None)))
    except Exception as _ex:                                      # noqa: BLE001
        print("S737 home card: %s" % _ex, file=_sys.stderr)
        return Markup("")


FP_GRID = (17, 16)       # the fine dHash grid: 16 rows x 16 differences = 256 bits (64 hex) -- bills.fp
FPC_GRID = (9, 8)        # the coarse dHash grid: 8 rows x 8 differences = 64 bits (16 hex) -- bills.fpc
DUP_EXACT = 8            # fine bits of 256: the same capture again (a double tap, the same file) -> rejected at once
DUP_NEAR = 6             # coarse bits of 64: a straight re-scan / re-crop of the same paper (a PDF of it, a second flatten) -> amber,
#                          the checker's two taps. Measured on the box (26-Sep): a re-crop 2-3, a PDF re-scan 3-5, unrelated papers 9+;
#                          a re-shot with a visible TILT lands at 9-13 -- the image layer does not see it; the OCR triple does.
DUP_WINDOW_DAYS = 90
LANE_SLIP_HI = "Yeh bill pehle se scan hai (%s) \u2014 us kaagaz par wahi number likho"


def _lane_key(lane):
    k = (lane or "").strip().lower()
    return k if k in LANES else "clinic"


def _lane_kind_status(lane_key):
    _label, kind, status = LANES[_lane_key(lane_key)]
    return kind, status


def _lane_for_user(db, username):
    """The lane the select opens on for this login: user_lane_default, else the seed list, else clinic."""
    u = (username or "").strip().lower()
    try:
        r = db.execute("SELECT lane FROM user_lane_default WHERE lower(username)=?", (u,)).fetchone()
        if r and r[0] in LANES:
            return r[0]
    except sqlite3.Error:
        pass
    return LANE_DEFAULTS.get(u, "clinic")


def _audit_bill(db, bid, action, detail=None):
    who = ""
    try:
        who = g.user["display_name"] if getattr(g, "user", None) else ""
    except Exception:
        who = ""
    db.execute("INSERT INTO bill_audit(bill_id, at, who, action, detail) VALUES(?,?,?,?,?)",
               (bid, _now_ist(), who, action, json.dumps(detail or {}, ensure_ascii=False)[:500]))


def _pgm_gray(raw):
    """A binary PGM (P5, maxval 255) -> (width, height, bytes). None when it is not one."""
    try:
        if not raw.startswith(b"P5"):
            return None
        parts, i, fields = [], 2, []
        while len(fields) < 3:
            while i < len(raw) and raw[i:i + 1].isspace():
                i += 1
            if raw[i:i + 1] == b"#":
                while raw[i:i + 1] not in (b"\n", b""):
                    i += 1
                continue
            j = i
            while j < len(raw) and not raw[j:j + 1].isspace():
                j += 1
            fields.append(int(raw[i:j]))
            i = j
        i += 1
        w, h, mx = fields
        px = raw[i:i + w * h]
        if mx != 255 or len(px) < w * h:
            return None
        return w, h, px
    except Exception:
        return None


def _dhash_from_gray(w, h, px, grid=None):
    """Area-average the grey page to the grid (FP_GRID 17x16 -> 256 bits; FPC_GRID 9x8 -> 64 bits), then the difference hash, hex."""
    gw, gh = grid or FP_GRID
    cells = []
    for gy in range(gh):
        y0, y1 = gy * h // gh, max(gy * h // gh + 1, (gy + 1) * h // gh)
        row = []
        for gx in range(gw):
            x0, x1 = gx * w // gw, max(gx * w // gw + 1, (gx + 1) * w // gw)
            s = n = 0
            for y in range(y0, y1):
                base = y * w
                seg = px[base + x0:base + x1]
                s += sum(seg)
                n += len(seg)
            row.append(s / n if n else 0)
        cells.append(row)
    bits = 0
    for gy in range(gh):
        for gx in range(gw - 1):
            bits = (bits << 1) | (1 if cells[gy][gx] < cells[gy][gx + 1] else 0)
    return "%0*x" % ((gw - 1) * gh // 4, bits)


def _fingerprint(path, ext):
    """The perceptual fingerprints (fine, coarse) of the flattened FIRST page: pdftoppm for a PDF, ImageMagick for an image,
    both to a small grey PGM, hashed here in pure Python (the app's python has no Pillow). (None, None) when the tools cannot
    read it -- the OCR triple is then the only guard, and the bill says so (fp NULL)."""
    tmp = None
    try:
        if ext == "pdf":
            tmp = tempfile.mkdtemp(prefix="fp409_")
            root = os.path.join(tmp, "p")
            subprocess.run(["pdftoppm", "-f", "1", "-l", "1", "-gray", "-scale-to", "96", "-singlefile", path, root],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
            with open(root + ".pgm", "rb") as fh:
                raw = fh.read()
        else:
            p = subprocess.run(["convert", path + "[0]", "-colorspace", "Gray", "-resize", "96x96!", "-depth", "8", "pgm:-"],
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30)
            raw = p.stdout
        g_ = _pgm_gray(raw)
        if not g_:
            return None, None
        return _dhash_from_gray(*g_), _dhash_from_gray(*g_, grid=FPC_GRID)
    except Exception:
        return None, None
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


def _hamming(a, b):
    try:
        if len(a) != len(b):
            return 256
        return bin(int(a, 16) ^ int(b, 16)).count("1")
    except (TypeError, ValueError):
        return 256


def _dup_by_fp(db, bid, fp, fpc):
    """(the nearest earlier bill of the last 90 days, not rejected; its fine distance; its coarse distance) -- the nearest by
    the coarse hash among those within DUP_NEAR coarse bits or DUP_EXACT fine bits; (None, None, None) when none."""
    if not fp or not fpc:
        return None, None, None
    since = (datetime.date.today() - datetime.timedelta(days=DUP_WINDOW_DAYS)).isoformat()
    best = None
    for r in db.execute("SELECT id, stamp_no, fp, fpc FROM bills WHERE id<>? AND fp IS NOT NULL AND status<>'rejected' "
                        "AND substr(created_at,1,10)>=? ORDER BY id DESC LIMIT 2000", (bid, since)):
        df = _hamming(fp, r["fp"])
        dc = _hamming(fpc, r["fpc"] or "") if r["fpc"] else 64
        if (df <= DUP_EXACT or dc <= DUP_NEAR) and (best is None or (dc, df) < (best[2], best[1])):
            best = (r, df, dc)
    return best if best else (None, None, None)


def _triple(b):
    v = " ".join((b["vendor"] or "").upper().split())
    n = re.sub(r"[^A-Z0-9]", "", (b["bill_no"] or "").upper())
    t = b["total_amount"]
    return v, n, (round(float(t), 2) if t not in (None, "") else None)


# S1729: the first _dup_by_triple (never called -- S1091's below replaced it before any caller ran) removed


def _mark_dup(db, bid, first, how):
    """The new bill is rejected as a duplicate of `first`; its stamp stays (void-pair). The paper carries the first number.
    S651 (D761): when the new scan has item lines and `first` none, and every condition of scan_checks_s441.clearer holds, `first`
    is the one set aside instead (the paper then carries the new scan's number too). A `first` already set aside onto this scan
    leaves it kept. Returns the id of the scan kept."""
    fr = db.execute("SELECT * FROM bills WHERE id=?", (first["id"],)).fetchone()
    if fr is not None and fr["status"] == "rejected" and fr["dup_of"] == bid:          # S651: never onto a scan already set aside onto it
        return bid
    if S441 is not None and hasattr(S441, "clearer") and fr is not None:
        nb = db.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
        k, d, why = S441.clearer(db, fr, nb) if nb is not None else (None, None, None)
        if why and k is not None and k["id"] == bid:
            db.execute("SAVEPOINT s651")
            try:
                db.execute("UPDATE bills SET status='rejected', dup_of=?, dup_flag='yes', dup_why=?, reject_reason=?, approved_by=?, approved_at=? "
                           "WHERE id=?", (bid, "%s; %s" % (how, why), "duplicate of %s" % (nb["stamp_no"] or ("#%d" % bid)),
                                          "server (duplicate guard, D761)", _now_ist(), fr["id"]))
                _audit_bill(db, fr["id"], "duplicate", {"of": bid, "of_stamp": nb["stamp_no"], "how": how, "d761": why})
                _audit_bill(db, bid, "kept_clearer", {"set_aside": fr["id"], "set_aside_stamp": fr["stamp_no"], "how": how})
                S441._verdict(db, fr["id"], "double", bid, why)
                S441.settle_swap(db, bid, fr["id"])
                db.execute("RELEASE s651")
                return bid
            except Exception as e:                                   # noqa: BLE001
                db.execute("ROLLBACK TO s651")
                db.execute("RELEASE s651")
                print("S651 _mark_dup: the swap was undone (%s); the old rule applies" % type(e).__name__, file=_sys.stderr)
    db.execute("UPDATE bills SET status='rejected', dup_of=?, dup_flag='yes', dup_why=?, reject_reason=?, approved_by=?, approved_at=? WHERE id=?",
               (first["id"], how, "duplicate of %s" % (first["stamp_no"] or ("#%d" % first["id"])), "server (duplicate guard)", _now_ist(), bid))
    _audit_bill(db, bid, "duplicate", {"of": first["id"], "of_stamp": first["stamp_no"], "how": how})
    return first["id"]


def _s1101_mark_maybe_before(db, bid, cand, how):   # S1729: the first body, under the name the next layer calls
    """Amber for the checker: two taps decide. Never overwrites a decision already taken."""
    db.execute("UPDATE bills SET dup_flag='maybe', dup_cand=?, dup_why=? WHERE id=? AND (dup_flag IS NULL OR dup_flag='')", (cand["id"], how, bid))
    _audit_bill(db, bid, "maybe_duplicate", {"cand": cand["id"], "cand_stamp": cand["stamp_no"], "how": how})


def _s1091_dup_after_ocr_before(db, bid):   # S1729: the first body, under the name the next layer calls
    """Layer (b), after the OCR has filled the header: the triple -> rejected; a near-miss -> amber 'maybe' for the checker;
    an image amber whose bill number the OCR now reads as DIFFERENT from its candidate's is cleared by itself (a second bill on
    the same printed form is not a duplicate)."""
    b = db.execute("SELECT id, status, dup_of, dup_flag, dup_cand, dup_why, vendor, bill_no, total_amount FROM bills WHERE id=?", (bid,)).fetchone()
    if not b or b["status"] == "rejected" or b["dup_flag"] in ("yes", "no"):
        return
    exact, near = _dup_by_triple(db, bid)
    if exact:
        _mark_dup(db, bid, exact, "vendor+bill+amount")
        return
    if b["dup_flag"] == "maybe" and (b["dup_why"] or "").startswith("image") and b["dup_cand"]:
        c = db.execute("SELECT id, vendor, bill_no, total_amount FROM bills WHERE id=?", (b["dup_cand"],)).fetchone()
        if c:
            v1, n1, t1 = _triple(b)
            v2, n2, t2 = _triple(c)
            if n1 and n2 and (n1 != n2 or v1 != v2):
                db.execute("UPDATE bills SET dup_flag='no', dup_why=? WHERE id=?", ("ocr: a different bill (%s vs %s)" % (n1, n2), bid))
                _audit_bill(db, bid, "not_duplicate", {"cand": c["id"], "how": "ocr: different bill number"})
                return
    if near and b["dup_flag"] != "maybe":
        _mark_maybe(db, bid, near, "vendor+amount, bill number unread")


def _set_late(db, bid):
    """A bill scanned in a later month than its bill_date carries late_for=<YYYY-MM> (S408 files it under 'Late')."""
    b = db.execute("SELECT bill_date, created_at, bill_month FROM bills WHERE id=?", (bid,)).fetchone()
    if not b:
        return
    bd = _norm_date(b["bill_date"]) if b["bill_date"] else None
    late = None
    made = (b["created_at"] or "")[:7]
    if b["bill_month"]:                                                     # S435: the person's month wins over the OCR's date
        late = b["bill_month"] if b["bill_month"] < made else None
    elif bd and re.match(r"^\d{4}-\d{2}-\d{2}$", bd) and bd[:7] < made:
        late = bd[:7]
    if late is None:                                                        # S627: a paper that counts in an earlier month by S625's
        mo = _s625_counts(db, bid)                                          # rule (clinic_papers.MONTH_OF) is 'late' for that month too
        try:                                                                # -- compared with the scan month in IST, as the rule counts it
            mi = (datetime.datetime.strptime((b["created_at"] or "")[:19], "%Y-%m-%d %H:%M:%S")
                  + datetime.timedelta(minutes=330)).strftime("%Y-%m")
        except ValueError:
            mi = made
        if mo and mo < mi:
            late = mo
    db.execute("UPDATE bills SET late_for=? WHERE id=?", (late, bid))


def _lane_month_line(db):
    """One line for the owner's /purchases page: this month's scans per lane (plus the late ones)."""
    ym = datetime.date.today().strftime("%Y-%m")
    counts = {k: 0 for k in LANE_ORDER}
    late = 0
    for lane, n in db.execute("SELECT COALESCE(lane,'clinic'), COUNT(*) FROM bills WHERE stamp_no IS NOT NULL "
                              "AND substr(created_at,1,7)=? AND status<>'rejected' GROUP BY 1", (ym,)):
        counts[lane if lane in counts else "clinic"] += n
    late = db.execute("SELECT COUNT(*) FROM bills WHERE stamp_no IS NOT NULL AND substr(created_at,1,7)=? AND late_for IS NOT NULL "
                      "AND status<>'rejected'", (ym,)).fetchone()[0]
    dups = db.execute("SELECT COUNT(*) FROM bills WHERE substr(created_at,1,7)=? AND dup_of IS NOT NULL", (ym,)).fetchone()[0]
    return "Scans this month \u2014 clinic %d \u00b7 pharmacy %d \u00b7 lab %d \u00b7 expense %d \u00b7 other %d (late %d, duplicates caught %d)" % (
        counts["clinic"], counts["pharmacy"], counts["lab_purchase"], counts["owner_expense"], counts["other_doc"], late, dups)


INTAKE_PREFILL = ("lane", "vendor", "bill_no", "bill_date", "amount", "bill_month", "rescan_of")    # S435: + the confirmed month; S618: + rescan_of (cleared after the first Save)


def _month_choices(today=None):
    """S435: the months a paper bill can be from, newest first: this month and the three before it."""
    d = today or datetime.date.today()
    out = []
    y, m = d.year, d.month
    for _ in range(4):
        out.append("%04d-%02d" % (y, m))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return out


def _s625_counts(db, bid):
    """S625 (F-980): the month the paper counts in -- clinic_papers.MONTH_OF, the one rule; '' when that part is not mounted."""
    try:
        cp = globals().get("_clinic_papers")
        if cp is None or not getattr(cp, "MONTH_OF", ""):
            return ""
        r = db.execute("SELECT " + cp.MONTH_OF + " FROM bills b WHERE b.id=?", (bid,)).fetchone()
        return (r[0] or "") if r else ""
    except Exception:                                                # noqa: BLE001
        return ""


def _month_label(ym):
    try:
        return datetime.date(int(ym[:4]), int(ym[5:7]), 1).strftime("%B %Y")
    except (TypeError, ValueError):
        return ym or ""


def _bill_months_s551(b, today=None):
    """S551: the Month list on a paper's page -- the four months of the intake, the paper's own month (bill_month, else its
    bill date's) and the 12 months before it, never later than this month; newest first. The intake's list is unchanged."""
    t = (today or datetime.date.today()).strftime("%Y-%m")
    out = set(_month_choices(today))
    own = (b["bill_month"] or "") or (b["bill_date"] or "")[:7]
    if re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", own or ""):
        y, m = int(own[:4]), int(own[5:7])
        for _ in range(13):
            ym = "%04d-%02d" % (y, m)
            if "2015-01" <= ym <= t:
                out.add(ym)
            m -= 1
            if m == 0:
                y, m = y - 1, 12
    return sorted(out, reverse=True)


def _any_bill_month_s551(ym, today=None):
    """S551: the month a person sets on a paper's page -- any YYYY-MM from 2015-01 to this month (the intake keeps _good_bill_month)."""
    if not ym or not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", ym):
        return None
    return ym if "2015-01" <= ym <= (today or datetime.date.today()).strftime("%Y-%m") else None


def _good_bill_month(ym):
    """A YYYY-MM no later than this month and no earlier than a year back."""
    if not ym or len(ym) != 7 or ym[4] != "-":
        return None
    t = datetime.date.today()
    lo = "%04d-%02d" % (t.year - 1, t.month)
    return ym if lo <= ym <= t.strftime("%Y-%m") else None


# S544 (D719): reception captures only -- four lanes and the challan tap; the owner and the managers keep Personal expense.
RECEPTION_LANES_S544 = ("clinic", "pharmacy", "lab_purchase", "other_doc")
LANE_WORDS_S544 = {"clinic": ("Clinic", "clinic ka saamaan, machine, service"),
                   "pharmacy": ("Pharmacy", "Sanjeevni \u2014 dawai ka bill"),
                   "lab_purchase": ("NK Pathology", "lab ka purchase"),
                   "other_doc": ("Other document", "bill nahi \u2014 chitthi, form, resume"),
                   "owner_expense": ("Personal expense", "Dr MK / Dr Bhawna")}


def _lanes5_on():
    """S544: the lane buttons on the intake -- the owner's switch on /admin (settings scan.lanes5), installed OFF."""
    try:
        return (setting_or("scan.lanes5", "off") or "").strip().lower() == "on"
    except Exception:                                                # noqa: BLE001
        return False


def _intake_lanes_s544(role):
    return RECEPTION_LANES_S544 + (("owner_expense",) if role in ("owner", "manager") else ())


def _private_s544(b):
    """S544 (F-891): a paper in the section Personal is the owner's alone -- on the bill doors as on the papers page."""
    try:
        sg = b["subgroup"]
    except (IndexError, KeyError):
        sg = None
    return (sg or "") == "personal" and g.user["role"] != "owner"


def _intake_prefill():
    """S403 (D618): the Purchase orders screen opens the intake with the vendor (and the bill number, date and
    amount when Marg already has the bill) in the link; they ride the scanner's uploadFields and the basic form
    into the bill row, so the Marg match is EXACT the moment the scan lands. Absent = exactly as before."""
    out = {}
    for k in INTAKE_PREFILL:
        v = (request.args.get(k) or "").strip()[:120]
        if v:
            out[k] = v
    if out.get("lane") not in LANES:                          # S409: the five lanes
        out.pop("lane", None)
    return out


def _form_prefill():
    return {k: (request.form.get(k) or "").strip()[:120] for k in INTAKE_PREFILL if (request.form.get(k) or "").strip()}


@app.route("/intake")
@login_required
def intake():
    db = get_db()
    frm = _safe_from(request.args.get("from"))                  # S440: where BACK and the Save card's "BACK to the list" return
    scan_cfg = {
        "title": "\U0001F4F7 Scan the bill",
        "uploadUrl": url_for("intake_scan_submit"),
        "fileField": "bill_scan",
        "uploadFields": _intake_prefill(),   # S403: the link's lane / vendor / bill no / date / amount; the Note is injected live below
        "nameBase": "bill",
        "backUrl": url_for("intake_slip_last", **({"from": frm} if frm else {})),     # S440: the slip keeps the way back
        "allowIdCard": False,        # a purchase bill is a document, not an ID card
        "allowBatch": False,         # one bill -> one clean PDF -> one stamp slip
        # S441 (D643): every photo a page, one Save; the stamp at once and the camera ready; retries by itself; PDF / file
        "autoPage": True, "inlineStamp": True, "retryUpload": True, "directFile": True,
        "slipJsonUrl": url_for("intake_slip", bid=987654321).replace("987654321", "{id}") + "?json=1",
    }
    if _scan_cv_on():                                                                  # S523: the smart outline, the owner's switch on /admin
        scan_cfg["cvScan"] = True
        scan_cfg["cvUrl"] = url_for("scanner_opencv_js") + "?v=" + str(_opencv_version())
    widget_url = url_for("scanner_widget_js") + "?v=" + str(_widget_version())
    _pass_s441(db)                                               # S441: the scans of the last minutes, judged now (cheap; fail-soft)
    _lane_default = _lane_for_user(db, g.user["username"])      # S409: each person's drop-down opens on their own head
    _l5 = _lanes5_on()                                          # S544 (D719): reception captures only -- the lane buttons
    _v3 = _scan_v3_for(g.user) and not (request.args.get("old") == "1" and _v3_set_s1734("scan.v3_old_link", "on"))      # S1734
    _v3_side = _v3 and not _v3_set_s1734("scan.v3_sanj", "off")                                                          # S1740: Sanjeevni stays on today's scanner
    if _v3_side and (request.args.get("lane") == "pharmacy" or not (request.args.get("new") == "1" or (request.args.get("lane") or "") in LANES)):
        _v3 = False                                             # S1740: today's page, today's scanner; a tap on another lane goes to the new one
    if _v3:
        _l5 = True                                              # S1734: a lane tap opens the camera, so the lanes are always buttons
        widget_url = url_for("scanner_full_js") + "?v=" + str(int(os.path.getmtime(SCANNER_FULL_PATH)))
        scan_cfg["v3"] = {"auto": _v3_set_s1734("scan.v3_auto", "on"),
                          "oldUrl": url_for("intake", **dict(request.args.to_dict(), old="1")) if _v3_set_s1734("scan.v3_old_link", "on") else ""}
    _l5_keys = _intake_lanes_s544(g.user["role"]) if _l5 else ()
    if _l5 and (_lane_default not in _l5_keys or _lane_default == "owner_expense"):    # nobody opens on the expense lane
        _lane_default = "clinic"
    if _l5 and scan_cfg["uploadFields"].get("lane") is not None and scan_cfg["uploadFields"]["lane"] not in _l5_keys:
        scan_cfg["uploadFields"].pop("lane", None)
    scan_cfg["uploadFields"].setdefault("lane", _lane_default)
    if scan_cfg["uploadFields"].get("lane") == "pharmacy":                   # S618: the half-A4 prior from the start on a pharmacy link
        scan_cfg["expectAspect"] = 0.7048                                     # (the widget reads CFG at call time: the lane buttons still change it)
        scan_cfg["expectLabel"] = "half-A4 bill"
    if scan_cfg.get("cvScan"):                                                 # S618: the phone stops a badly blurred photo (OpenCV path only)
        scan_cfg["blurMin"] = _s618_blur_min()
    _months = _month_choices()                                                       # S435
    if scan_cfg["uploadFields"].get("bill_month") not in _months:
        scan_cfg["uploadFields"]["bill_month"] = _months[0]
    return page("""<div id=s440intake style="display:flex;flex-direction:column">
{% if v3 %}<div class=card id=v3card style="padding:12px 14px;order:1">
<div style="font-size:17px;font-weight:700;margin:0 0 4px"><span id=lane_line>{{v3_words[lane_default][1]}} · {{month_label(months[0])}}</span>
<a href="#" id=lane_badlo style="font-weight:400;font-size:14px;margin-left:6px" onclick="var x=document.getElementById('lanebox');x.style.display=(x.style.display==='none'?'block':'none');return false">— mahina badlo</a></div>
<p class=muted id=pf_note style="margin:4px 0 0"></p>
<div style="font-size:15px;font-weight:700;margin:10px 0 8px">Yeh kaagaz kiska hai? <span class=muted style="font-weight:400">— dabao, camera khulega</span></div>
<div id=l5grid style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:0 0 10px">{% for k in l5_keys %}{% if k!='owner_expense' %}<button type=button class=l5b data-lane="{{k}}" style="min-height:58px;text-align:left;padding:8px 12px;border-radius:10px;border:2px solid #c9d2dc;background:#fff;color:#1f2a36;font-family:inherit;cursor:pointer"><span style="display:block;font-size:17px;font-weight:700">{{v3_words[k][0]}}</span></button>{% endif %}{% endfor %}</div>
{% if 'owner_expense' in l5_keys %}<button type=button class=l5b data-lane=owner_expense style="display:block;width:100%;min-height:58px;text-align:left;padding:8px 12px;border-radius:10px;border:2px solid #c9d2dc;background:#fff;color:#1f2a36;font-family:inherit;cursor:pointer"><span style="display:block;font-size:17px;font-weight:700">Personal expense</span><span style="display:block;font-size:12px;font-weight:400;color:#4a5866;margin-top:3px">{{'only you and Shavez see this button' if l5_owner else 'sirf Dr MK aur aap ko dikhta hai'}}</span></button>
<div id=l5who style="display:none;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:10px 0 0"><button type=button class=l5w data-who=mk style="min-height:58px;border-radius:10px;border:2px solid #c9d2dc;background:#fff;color:#1f2a36;font-size:16px;font-weight:700;font-family:inherit;cursor:pointer">Dr MK</button><button type=button class=l5w data-who=bhawna style="min-height:58px;border-radius:10px;border:2px solid #c9d2dc;background:#fff;color:#1f2a36;font-size:16px;font-weight:700;font-family:inherit;cursor:pointer">Dr Bhawna</button></div>{% endif %}
<p class=muted style="margin:10px 0 0;font-size:12px">Challan / Summary ab camera par — kaagaz chunne ke baad, aaj ki tarah add-on.</p>{% if v3_side %}<p id=v3wait style="display:none;margin:8px 0 0;font-size:15px;font-weight:700;color:#7a5b00"></p>{% endif %}</div>{% else %}<div class=card style="padding:12px 14px;order:1">
{% if l5 %}<div style="font-size:15px;font-weight:700;margin:0 0 8px">{{'Whose paper is this?' if l5_owner else 'Yeh kaagaz kiska hai?'}}</div>
<div id=l5grid style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:0 0 10px">{% for k in l5_keys %}{% if k!='owner_expense' %}<button type=button class=l5b data-lane="{{k}}" style="min-height:70px;text-align:left;padding:8px 12px;border-radius:10px;border:2px solid #c9d2dc;background:#fff;color:#1f2a36;font-family:inherit;cursor:pointer"><span style="display:block;font-size:17px;font-weight:700">{{l5_words[k][0]}}</span>{% if not l5_owner %}<span style="display:block;font-size:12px;font-weight:400;color:#4a5866;margin-top:3px">{{l5_words[k][1]}}</span>{% endif %}</button>{% endif %}{% endfor %}</div>
{% if 'owner_expense' in l5_keys %}<button type=button class=l5b data-lane=owner_expense style="display:block;width:100%;min-height:58px;text-align:left;padding:8px 12px;border-radius:10px;border:2px solid #c9d2dc;background:#fff;color:#1f2a36;font-family:inherit;cursor:pointer;margin:0 0 10px"><span style="display:block;font-size:17px;font-weight:700">Personal expense</span><span style="display:block;font-size:12px;font-weight:400;color:#4a5866;margin-top:3px">{{'only you and Shavez see this button' if l5_owner else 'sirf Dr MK aur aap ko dikhta hai'}}</span></button>
<div id=l5who style="display:none;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:0 0 6px"><button type=button class=l5w data-who=mk style="min-height:48px;border-radius:10px;border:2px solid #c9d2dc;background:#fff;color:#1f2a36;font-size:16px;font-weight:700;font-family:inherit;cursor:pointer">Dr MK</button><button type=button class=l5w data-who=bhawna style="min-height:48px;border-radius:10px;border:2px solid #c9d2dc;background:#fff;color:#1f2a36;font-size:16px;font-weight:700;font-family:inherit;cursor:pointer">Dr Bhawna</button></div>
<p id=l5whohint class=muted style="display:none;margin:0 0 8px;font-size:12px">{{'Nothing chosen = Dr MK.' if l5_owner else 'Kuch na chuno to Dr MK.'}}</p>{% endif %}{% endif %}
<div style="font-size:17px;font-weight:700"><span id=lane_line>{{lanes[lane_default][0].split(' — ')[0]}} · {{month_label(months[0])}}</span>
<a href="#" id=lane_badlo style="font-weight:400;font-size:14px;margin-left:6px" onclick="var x=document.getElementById('lanebox');x.style.display=(x.style.display==='none'?'block':'none');return false">{% if l5 %}— mahina badlo{% else %}—&nbsp;badlo{% endif %}</a></div>
<p class=muted id=pf_note style="margin:4px 0 0"></p>
<button type=button id=challan_btn style="display:block;width:100%;margin-top:10px;min-height:52px;font-size:17px;font-weight:700;border-radius:10px;border:2px solid #b7c2d4;background:#fff;color:#2d3742">📄 CHALLAN HAI?</button>
<p class=muted id=challan_hint style="margin:6px 0 0;font-size:13px">Sirf tab dabao jab kaagaz challan ho (maal aaya, bill baad mein). Bill ho to kuch mat dabao.</p>
<button type=button id=summary_btn style="display:block;width:100%;margin-top:10px;min-height:52px;font-size:17px;font-weight:700;border-radius:10px;border:2px solid #b7c2d4;background:#fff;color:#2d3742">📋 DEALER KA MAHINE KA HISAAB (SUMMARY) HAI?</button>
<p class=muted id=summary_hint style="margin:6px 0 0;font-size:13px">Sirf tab dabao jab kaagaz dealer ka mahine ka hisaab (summary / statement) ho &mdash; bill nahi. Pharmacy lane par hi.</p></div>{% endif %}
<script>function _laneLine(){var s=document.getElementById('intake_lane'),m=document.getElementById('intake_month'),l=document.getElementById('lane_line');if(!s||!m||!l){return;}
var ch=(window.SCANNER_CONFIG&&window.SCANNER_CONFIG.uploadFields&&window.SCANNER_CONFIG.uploadFields.challan==='1');
var _b5=document.querySelector('.l5b[data-lane="'+s.value+'"] span');l.textContent=(_b5?_b5.textContent:s.options[s.selectedIndex].text.split(' — ')[0])+((s.value==='owner_expense')?(' · '+((((window.SCANNER_CONFIG||{}).uploadFields||{}).pe_who==='bhawna')?'Dr Bhawna':'Dr MK')):'')+' · '+m.options[m.selectedIndex].text.replace(' (this month)','')+(ch?' · CHALLAN':'')+((((window.SCANNER_CONFIG||{}).uploadFields||{}).summary==='1')?' · SUMMARY':'');}
function _challanSet(on){var b=document.getElementById('challan_btn'),h=document.getElementById('challan_basic');if(window.SCANNER_CONFIG){if(on){window.SCANNER_CONFIG.uploadFields.challan='1';}else{delete window.SCANNER_CONFIG.uploadFields.challan;}}
if(h){h.value=on?'1':'';}if(b){b.textContent=on?'✔ CHALLAN — bill baad mein':'📄 CHALLAN HAI?';b.style.background=on?'#fde7b0':'#fff';b.style.borderColor=on?'#c9972b':'#b7c2d4';}
var hh=document.getElementById('challan_hint');if(hh){hh.textContent=on?'Yeh scan challan ban kar jaayega. Galti se dabaya? Dobara dabao. Save ke baad button apne aap normal ho jaata hai.':'Sirf tab dabao jab kaagaz challan ho (maal aaya, bill baad mein). Bill ho to kuch mat dabao.';}_laneLine();}</script>
<script>function _summarySet(on){var b=document.getElementById('summary_btn'),h=document.getElementById('summary_basic');if(window.SCANNER_CONFIG&&window.SCANNER_CONFIG.uploadFields){if(on){window.SCANNER_CONFIG.uploadFields.summary='1';}else{delete window.SCANNER_CONFIG.uploadFields.summary;}}
if(h){h.value=on?'1':'';}if(b){b.textContent=on?'✔ SUMMARY — dealer ka mahine ka hisaab':'📋 DEALER KA MAHINE KA HISAAB (SUMMARY) HAI?';b.style.background=on?'#dfe9f7':'#fff';b.style.borderColor=on?'#1f3864':'#b7c2d4';}
var hh=document.getElementById('summary_hint');if(hh){hh.textContent=on?'Yeh scan dealer ka hisaab (summary) ban kar jaayega — doctor sahab ki list par. Galti se dabaya? Dobara dabao.':'Sirf tab dabao jab kaagaz dealer ka mahine ka hisaab (summary / statement) ho — bill nahi. Pharmacy lane par hi.';}
if(on&&typeof _challanSet==='function'&&window.SCANNER_CONFIG&&window.SCANNER_CONFIG.uploadFields&&window.SCANNER_CONFIG.uploadFields.challan==='1'){_challanSet(false);}if(typeof _laneLine==='function'){_laneLine();}}</script>
<script>window.SCANNER_CONFIG = {{ scan_cfg|tojson }};</script>
<div id=scanroot style="order:3"></div>
<div class=card id=lanebox style="display:none;order:2">
<label for=intake_lane style="margin-top:0{{';display:none' if l5}}">What kind of bill is this?</label>
<select id=intake_lane style="max-width:300px{{';display:none' if l5}}"
 onchange="if(window.SCANNER_CONFIG){window.SCANNER_CONFIG.uploadFields.lane=this.value;
             /* S219: >95% of pharmacy purchase bills are half A4 (owner, measured).
                Telling the scanner the page it is looking for is what stops it
                outlining the PRINTING instead of the paper. Cleared for clinic
                bills, which are any shape at all. */
             if(this.value==='pharmacy'){window.SCANNER_CONFIG.expectAspect=0.7048;
               window.SCANNER_CONFIG.expectLabel='half-A4 bill';}
             else{delete window.SCANNER_CONFIG.expectAspect;
               delete window.SCANNER_CONFIG.expectLabel;}}
           var h=document.getElementById('lane_basic'); if(h){h.value=this.value;} _laneLine();">
{% for k in (l5_keys if l5 else lane_order) %}<option value="{{k}}" {{'selected' if k==lane_default}}>{{lanes[k][0]}}</option>{% endfor %}
</select>
<label for=intake_month>Which month is this bill from? <span class=muted>(bill kis mahine ka hai)</span></label>
<select id=intake_month style="max-width:300px"
 onchange="if(window.SCANNER_CONFIG){window.SCANNER_CONFIG.uploadFields.bill_month=this.value;}
           var h=document.getElementById('month_basic'); if(h){h.value=this.value;} _laneLine();">
{% for ym in months %}<option value="{{ym}}" {{'selected' if ym==months[0]}}>{{month_label(ym)}}{{' (this month)' if loop.first else ''}}</option>{% endfor %}
</select></div></div>
<script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js"></script>
<script src="{{ widget_url }}"></script>
<noscript><div class=card>The scanner needs JavaScript — please use the basic upload below.</div></noscript>
<div class=card><label for=intake_note style="margin-top:0">Note <span class=muted>(optional, e.g. "2 boxes, one bill")</span></label>
<input id=intake_note maxlength=120 style="max-width:300px"
 oninput="if(window.SCANNER_CONFIG){window.SCANNER_CONFIG.uploadFields.note=this.value;}"></div>
<details class=card id=kaise><summary style="cursor:pointer;color:#3a5a78;font-weight:600">Kaise? ▾</summary>
{% if v3 %}<p class=muted>Kaagaz kiska hai dabao — camera khulega. Kaagaz desk par rakho aur phone steady: hara outline aate hi page khud khinch jaata hai
(gol button se bhi). Saare page ho jaayein to <b>Save</b>. Stamp number turant dikhega; kaagaz par likho, camera agle bill ke liye taiyaar hai.
Net dheema ho to scan khud dobara jaata hai — dobara scan mat karo. WhatsApp / e-mail wala PDF: camera par <b>File</b> dabao.</p>
{% else %}<p class=muted>Har photo ek page hai — bill ke saare page kheencho, phir <b>Save</b>. Stamp number turant dikhega;
kaagaz par likho, camera agle bill ke liye taiyaar hai. Net dheema ho to scan khud dobara jaata hai — dobara scan mat karo.
WhatsApp / e-mail wala PDF: <b>PDF / file</b> dabao.</p>
{% endif %}<p class=muted style="margin:4px 0 0">Only a clinic bill goes to the approval list. Pharmacy, lab, expense and other documents are
filed as a scan and a stamp. A paper that already carries a B-number is never scanned again — the server catches a double scan.</p>
<p class=muted style="margin:4px 0 0">Old bills from last month? Choose last month first — the accountants' pack for that month then carries them.</p></details>
<details class=card><summary style="cursor:pointer;color:#3a5a78;font-weight:600">📁 Basic upload (no scanner)</summary>
<form method=post action="{{url_for('intake_submit')}}" enctype=multipart/form-data style="margin-top:12px">
<input type=hidden name=lane id=lane_basic value="{{lane_default}}"><input type=hidden name=bill_month id=month_basic value="{{months[0]}}"><input type=hidden name=from value="{{frm or ''}}"><input type=hidden name=challan id=challan_basic value=""><input type=hidden name=summary id=summary_basic value=""><input type=hidden name=pe_who id=pe_basic value="">
<input type=hidden name=vendor id=pf_vendor><input type=hidden name=bill_no id=pf_bill_no><input type=hidden name=bill_date id=pf_bill_date><input type=hidden name=amount id=pf_amount>
<label class=btn style="cursor:pointer;display:inline-block;position:relative">📷 Take a photo of the bill<input type=file name=bill_cam accept="image/*" capture=environment onchange="_pick(this,'cam_st')" style="position:absolute;width:1px;height:1px;opacity:0;overflow:hidden"></label>
<span id=cam_st class=muted style="margin-left:8px"></span>
<br><br>
<label class="btn small" style="cursor:pointer;display:inline-block;position:relative">📁 Choose a saved photo / PDF<input type=file name=bill_file accept="image/*,.pdf" onchange="_pick(this,'file_st')" style="position:absolute;width:1px;height:1px;opacity:0;overflow:hidden"></label>
<span id=file_st class=muted style="margin-left:8px"></span>
<label>Note <span class=muted>(optional)</span></label>
<input name=note maxlength=120 style="max-width:280px">
<br><button class=btn>Submit bill</button></form>
<script>function _pick(i,s){var e=document.getElementById(s);e.textContent=i.files&&i.files.length?('✓ '+i.files[0].name):'';}</script></details>
<script>(function(){var f=(window.SCANNER_CONFIG||{}).uploadFields||{};var s=document.getElementById('intake_lane');if(f.lane&&s){s.value=f.lane;if(s.onchange)s.onchange();}
var mm=document.getElementById('intake_month');if(mm&&f.bill_month){mm.value=f.bill_month;var hb=document.getElementById('month_basic');if(hb){hb.value=f.bill_month;}}
['vendor','bill_no','bill_date','amount'].forEach(function(k){var e=document.getElementById('pf_'+k);if(e&&f[k]){e.value=f[k];}});
if(f.vendor){var p=document.getElementById('pf_note');if(p){p.textContent='Bill: '+f.vendor+(f.bill_no?' · no. '+f.bill_no:'')+(f.amount?' · ₹'+f.amount:'')+' — filled in from Purchase orders';}}
var cb=document.getElementById('challan_btn');if(cb){cb.addEventListener('click',function(){_challanSet(!(window.SCANNER_CONFIG&&window.SCANNER_CONFIG.uploadFields&&window.SCANNER_CONFIG.uploadFields.challan==='1'));if(window.SCANNER_CONFIG&&window.SCANNER_CONFIG.uploadFields&&window.SCANNER_CONFIG.uploadFields.challan==='1'){_summarySet(false);}});}
var sb=document.getElementById('summary_btn');if(sb){sb.addEventListener('click',function(){_summarySet(!(window.SCANNER_CONFIG&&window.SCANNER_CONFIG.uploadFields&&window.SCANNER_CONFIG.uploadFields.summary==='1'));});}
['camsave','savebtn'].forEach(function(id){var e=document.getElementById(id);if(e){e.addEventListener('click',function(){setTimeout(function(){_challanSet(false);_summarySet(false);if(window.SCANNER_CONFIG&&window.SCANNER_CONFIG.uploadFields){delete window.SCANNER_CONFIG.uploadFields.rescan_of;if(!window.SCANNER_CONFIG.uploadFields.vendor){delete window.SCANNER_CONFIG.uploadFields.bill_no;}}},0);});}});
(function(){var d=document.getElementById('directfile');if(d){d.addEventListener('change',function(){setTimeout(function(){if(window.SCANNER_CONFIG&&window.SCANNER_CONFIG.uploadFields){delete window.SCANNER_CONFIG.uploadFields.rescan_of;if(!window.SCANNER_CONFIG.uploadFields.vendor){delete window.SCANNER_CONFIG.uploadFields.bill_no;}}},0);});}})();   /* S618: rescan_of rides the FIRST Save only (the widget keeps its own copy of the fields), as S531's challan -- the next bill is a plain scan */   /* S531: after the widget has queued the upload (it keeps its own copy of the fields), the button goes back to normal */
_laneLine();if(window._l5Paint){window._l5Paint();}})();</script>
{% if l5 %}<script>(function(){function sty(b,on,col){b.style.border=on?('3px solid '+(col||'#2b5d8a')):'2px solid #c9d2dc';b.style.background=on?(col?'#efe7f6':'#e3edf7'):'#fff';}
window._l5Paint=function(){var s=document.getElementById('intake_lane');var v=s?s.value:'';
document.querySelectorAll('.l5b').forEach(function(b){var pe=b.getAttribute('data-lane')==='owner_expense';sty(b,b.getAttribute('data-lane')===v,pe?'#6b4a8a':null);});
var w=document.getElementById('l5who'),h=document.getElementById('l5whohint');if(w){w.style.display=(v==='owner_expense')?'grid':'none';}if(h){h.style.display=(v==='owner_expense')?'block':'none';}
var who=(((window.SCANNER_CONFIG||{}).uploadFields||{}).pe_who)||'mk';document.querySelectorAll('.l5w').forEach(function(b){sty(b,b.getAttribute('data-who')===who);});};
document.querySelectorAll('.l5b').forEach(function(b){b.addEventListener('click',function(){var s=document.getElementById('intake_lane');if(!s){return;}s.value=b.getAttribute('data-lane');if(s.onchange){s.onchange();}window._l5Paint();});});
document.querySelectorAll('.l5w').forEach(function(b){b.addEventListener('click',function(){var v=b.getAttribute('data-who');if(window.SCANNER_CONFIG){window.SCANNER_CONFIG.uploadFields.pe_who=v;}var hb=document.getElementById('pe_basic');if(hb){hb.value=v;}window._l5Paint();_laneLine();});});
window._l5Paint();})();</script>{% endif %}{% if v3 %}<script>/* S1734: a lane tap opens the full-screen camera; the page's own functions do the rest */
(function(){var W={{v3_labels|tojson}},s=document.getElementById('intake_lane'),m=document.getElementById('intake_month'),l=document.getElementById('lane_line'),F=(window.SCANNER_CONFIG||{}).uploadFields||{};
function lab(){return (W[s.value]||s.value)+(s.value==='owner_expense'?(' · '+(F.pe_who==='bhawna'?'Dr Bhawna':'Dr MK')):'');}
window._laneLine=function(){l.textContent=lab()+' · '+m.options[m.selectedIndex].text.replace(' (this month)','')+(F.challan==='1'?' · CHALLAN':'')+(F.summary==='1'?' · SUMMARY':'');if(window.scannerFull){window.scannerFull.relabel(lab());}};
function go(){if(!window.scannerFull){location.href={{(scan_cfg.v3.oldUrl or '?old=1')|tojson}};return;}{% if v3_side %}if(s.value==='pharmacy'){sanj();return;}{% endif %}_challanSet(false);_summarySet(false);window.scannerFull.open(lab(),s.value==='pharmacy');}
document.querySelectorAll('.l5b').forEach(function(b){if(b.getAttribute('data-lane')!=='owner_expense'){b.addEventListener('click',go);}});
document.querySelectorAll('.l5w').forEach(function(b){b.addEventListener('click',go);});
var d=document.getElementById('directfile');if(d){d.addEventListener('change',function(){setTimeout(function(){_challanSet(false);_summarySet(false);},0);});}
_laneLine();{% if v3_side %}
/* S1740: Sanjeevni on today's page and scanner -- once every paper here has its number */
var P=new URLSearchParams(location.search);
function sanj(){var q=window.scannerFull.state().queue,left=q.filter(function(x){return x!=='ok';}).length,h=document.getElementById('v3wait');
if(left){if(h){h.textContent=q.indexOf('fail')>=0?'Pehle neeche wala kaagaz dobara bhejo':'Ek kaagaz bhej rahe hain — ek second…';h.style.display='block';}setTimeout(function(){if(s.value==='pharmacy'){sanj();}},400);return;}
P.delete('new');P.delete('open');P.delete('who');P.delete('challan');P.set('lane','pharmacy');location.href='?'+P.toString();}
if(P.get('open')==='1'){var w=P.get('who'),c=P.get('challan')==='1',n='';try{n=sessionStorage.getItem('s1740_note')||'';sessionStorage.removeItem('s1740_note');}catch(e){}
P.delete('open');P.delete('challan');try{history.replaceState(history.state,'','?'+P.toString());}catch(e){}
if(w){F.pe_who=w;var hb=document.getElementById('pe_basic');if(hb){hb.value=w;}window._l5Paint();}
if(n){F.note=n;var ni=document.getElementById('intake_note');if(ni){ni.value=n;}}
if(s.value!=='pharmacy'){go();if(c){_challanSet(true);}}}{% endif %}})();</script>{% endif %}{% if v3_side and not v3 %}<script id=s1740side>/* S1740: this is today's page; Sanjeevni stays on it, another lane goes to the new full-screen camera */
(function(){var s=document.getElementById('intake_lane'),m=document.getElementById('intake_month');
function busy(){var b=document.getElementById('stampbox'),k=window.__scannerCV;return (k&&k.pages().length>0)||/Bhej rahe hain|Dobara bhejo/.test(b?b.textContent:'');}
function away(who){if(!s||s.value==='pharmacy'||busy()){return false;}var P=new URLSearchParams(location.search),F=(window.SCANNER_CONFIG||{}).uploadFields||{};
P.set('lane',s.value);P.set('new','1');P.set('open','1');if(m){P.set('bill_month',m.value);}if(who){P.set('who',who);}if(F.challan==='1'){P.set('challan','1');}
try{if(F.note){sessionStorage.setItem('s1740_note',F.note);}}catch(e){}location.href='?'+P.toString();return true;}
document.querySelectorAll('.l5b').forEach(function(b){if(b.getAttribute('data-lane')!=='owner_expense'){b.addEventListener('click',function(){away('');});}});
document.querySelectorAll('.l5w').forEach(function(b){b.addEventListener('click',function(){away(b.getAttribute('data-who'));});});
var o=document.getElementById('opencam');if(o){o.addEventListener('click',function(e){var F=(window.SCANNER_CONFIG||{}).uploadFields||{};if(away(s&&s.value==='owner_expense'?(F.pe_who||'mk'):'')){e.stopImmediatePropagation();e.preventDefault();}},true);}
})();</script>{% endif %}
{{today_html}}{{who_js}}""",
        scan_cfg=scan_cfg, widget_url=widget_url, lanes=LANES, lane_order=LANE_ORDER, lane_default=_lane_default,
        l5=_l5, l5_keys=_l5_keys, l5_owner=(g.user["role"] == "owner"), l5_words=LANE_WORDS_S544,                # S544
        v3=_v3, v3_side=_v3_side, v3_words=V3_WORDS_S1734, v3_labels={k: w[1] for k, w in V3_WORDS_S1734.items()},                          # S1734
        months=_months, month_label=_month_label, frm=frm, today_html=_today_html(db), who_js=_who_js_s441(),
        flow=_flow(_intake_name_s440(scan_cfg["uploadFields"])))       # S440: the camera first; the kind and the month behind "badlo"; the text under "Kaise?"

def _create_intake_bill_before_s973(fobj, note, lane=None, prefill=None, challan=False, kind_over=None, summary=False):      # S568: kind_over; S750: summary
    """A-D24: shared reception-intake bill creation, used by BOTH the plain upload
    form and the shadow-flatten scanner. Saves the scan, mints a stamp, inserts a
    Consumable draft, and kicks the same background OCR. Returns the new bill id, or
    None if the file was missing / an unsupported type. One writer, one code path."""
    if not (fobj and fobj.filename and "." in fobj.filename):
        return None
    ext = fobj.filename.rsplit(".", 1)[1].lower()
    if ext not in ALLOWED_EXT:
        return None
    stored = "bill_%s.%s" % (secrets.token_hex(8), ext)
    path = os.path.join(UPLOAD_DIR, stored)
    fobj.save(path)
    db = get_db()
    stamp = next_stamp(db)
    note = (note or "").strip() or None
    # S219 PP0-lite: the pharmacy lane.  A pharmacy purchase bill is a WITNESS --
    # roughly eighty a month, scanned at arrival so the paper can be filed and
    # later matched to what Marg says.  It is not a clinic asset or consumable
    # awaiting anyone's approval, and D335 says so: kind='pharma_purchase' exists
    # to keep that volume OUT of the asset approval queue.
    #
    # So it lands as kind='Pharmacy' with status='captured', and that single
    # choice is what keeps the rest of the app untouched:
    #   * the pending badge counts status='draft'      -> pharmacy never inflates it
    #   * /purchases filters status='approved' in all
    #     eleven of its queries                        -> the owner's rate-history
    #                                                     page is unchanged, with
    #                                                     no edit to any of them
    #   * bill_approve refuses anything but 'draft'    -> it cannot enter that flow
    # Anything that is not the pharmacy lane behaves EXACTLY as before.
    _lane = _lane_key(lane)                                  # S409 (D625): five lanes; an unknown value is the clinic lane, as before
    if _lanes5_on() and _lane not in _intake_lanes_s544(g.user["role"]):     # S544 (D719): reception captures only
        _lane = "clinic"
    _kind, _status = _lane_kind_status(_lane)
    pf = prefill or {}                                       # S403: the Purchase orders link's vendor / bill no / date / amount
    cur = db.execute(
        "INSERT INTO bills(kind,notes,source_stored,source_orig,stamp_no,status,"
        "submitted_by,submitted_at,vendor,bill_no,bill_date,total_amount,lane) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (_kind, note, stored,
         secure_filename(fobj.filename), stamp,
         _status,
         g.user["display_name"], _now_ist(),
         (pf.get("vendor") or None), (pf.get("bill_no") or None),
         ((_norm_date(pf.get("bill_date")) if _lane == "pharmacy" else _s566_full_date(pf.get("bill_date"))) if pf.get("bill_date") else None),   # S566 item 5
         (_num(pf.get("amount")) if pf.get("amount") else None), _lane))
    bid = cur.lastrowid
    if _lane == "owner_expense" and (request.form.get("pe_who") or "").strip().lower() == "bhawna":   # S544: none = Dr MK
        db.execute("UPDATE bills SET pe_who='bhawna' WHERE id=?", (bid,))
    if challan:                                              # S531 (D689 item 2): a challan -- goods received, bill awaited.
        # On the pharmacy lane it is handed over as kind 'Challan' (not 'Pharmacy'), so the Sanjeevni side's register does
        # not take it for a scan to pair until that side chooses to read challans.
        db.execute("UPDATE bills SET doc_kind='challan', challan_state='awaiting'" + (", kind='Challan'" if _lane == "pharmacy" else "") + " WHERE id=?", (bid,))
        _audit_bill(db, bid, "challan", {"lane": _lane})
    if summary and not challan and _lane == "pharmacy":      # S750: a dealer's month summary -- never a bill scan for the Sanjeevni register
        db.execute("UPDATE bills SET doc_kind='summary', kind='Summary' WHERE id=?", (bid,))
        _audit_bill(db, bid, "summary", {"lane": _lane})
    if kind_over:                                            # S568 item 7: the desk's "Add a paper from a file" preset only --
        # written before this function's first commit, so no reader ever sees the paper as kind 'Pharmacy' (R1 C4)
        db.execute("UPDATE bills SET kind=?, doc_kind='bill' WHERE id=?", (kind_over, bid))
        _audit_bill(db, bid, "kind", {"from": _kind, "to": kind_over, "via": "add_from_file"})
    _s618_rescan(db, bid, stamp, _lane, pf.get("rescan_of"))           # S618: the old scan set aside in THIS transaction, before the fingerprint guard
    if (request.form.get("blur_kept") or "") == "1":                         # S618: the phone kept a blurred photo after two refusals
        _s618_blur_kept(db, bid, stored)
    try:                                                     # S441: who is scanning (the shared login's chosen name)
        db.execute("UPDATE bills SET scanned_by=? WHERE id=?", (_scanned_by_s441(), bid))
    except sqlite3.Error:
        pass
    db.commit()
    # S409: the duplicate guard, layer (a) -- the image fingerprint of the flattened first page, at capture.
    # Within DUP_EXACT bits = the same capture again -> rejected on the spot, the slip names the first stamp.
    # Within DUP_NEAR = a re-shot of the same paper OR a different bill on the same printed form -> amber, the checker's two taps
    # (a genuine second bill must never be thrown away by a layout match); the OCR triple then settles most of these by itself.
    _fp, _fpc = _fingerprint(path, ext)
    if _fp:
        db.execute("UPDATE bills SET fp=?, fpc=? WHERE id=?", (_fp, _fpc, bid))
        _first, _df, _dc = _dup_by_fp(db, bid, _fp, _fpc)
        if _first is not None and _df <= DUP_EXACT:
            _mark_dup(db, bid, _first, "image (the same capture, %d bits)" % _df)
        elif _first is not None:
            _mark_maybe(db, bid, _first, "image (a re-scan of the same paper? %d bits)" % _dc)
    _bm = _good_bill_month(pf.get("bill_month"))                                     # S435 (F-658)
    if _bm:
        db.execute("UPDATE bills SET bill_month=? WHERE id=?", (_bm, bid))
    _set_late(db, bid)
    db.commit()
    if _reader_on():                                                                 # S550: Sarvam OR Claude
        db.execute("UPDATE bills SET ocr_status='reading' WHERE id=?", (bid,)); db.commit()
        import threading
        threading.Thread(target=_bg_extract, args=(bid, path), daemon=True).start()
    return bid

@app.route("/intake/submit", methods=["POST"])
@login_required
def intake_submit():
    # A-D22: camera input OR photo/PDF input; "bill" kept as a legacy field name.
    fobj = None
    for _k in ("bill_cam", "bill_file", "bill"):
        _f = request.files.get(_k)
        if _f and _f.filename and "." in _f.filename:
            fobj = _f
            break
    bid = _create_intake_bill(fobj, request.form.get("note"),
                              request.form.get("lane"), _form_prefill(), challan=(request.form.get("challan") == "1"),
                              summary=(request.form.get("summary") == "1"))     # S403; S531; S750
    if not bid:
        flash("No usable file received — send a photo or a PDF and try again.")
        return redirect(url_for("intake"))
    _frm = _safe_from(request.form.get("from"))                  # S440
    return redirect(url_for("intake_slip", bid=bid, **({"from": _frm} if _frm else {})))

@app.route("/intake/scan_submit", methods=["POST"])
@login_required
def intake_scan_submit():
    """A-D24: the shadow-flatten scanner posts each finished bill here. Creates the
    bill exactly like the plain form, remembers it in the session, and returns a bare
    200 -- the widget only checks r.ok, then navigates to backUrl (/intake/slip/last),
    which shows the stamp for this submission."""
    fobj = request.files.get("bill_scan") or request.files.get("bill_cam")
    # the widget forwards CFG.uploadFields verbatim, which is how the Note has
    # always reached the server -- the lane rides the same road.
    tok = re.sub(r"[^0-9a-f]", "", (request.form.get("client_token") or "").lower())[:40]     # S441: a retry is never a second bill
    db = get_db()
    if tok:
        try:
            old = db.execute("SELECT id FROM bills WHERE client_token=? AND submitted_by=?", (tok, g.user["display_name"])).fetchone()
        except sqlite3.Error:
            old = None
        if old:
            session["last_intake_bid"] = old["id"]
            return _scan_reply_s441(db, old["id"], True)
    bid = _create_intake_bill(fobj, request.form.get("note"),
                              request.form.get("lane"), _form_prefill(), challan=(request.form.get("challan") == "1"),
                              summary=(request.form.get("summary") == "1"))     # S403; S531; S750
    if not bid:
        return ("no usable file", 400)
    if tok:
        try:
            db.execute("UPDATE bills SET client_token=? WHERE id=?", (tok, bid))
            db.commit()
        except sqlite3.Error:
            pass
    session["last_intake_bid"] = bid
    return _scan_reply_s441(db, bid, False)


def _dup_line_s1793(db, b):
    """S1793 (F-2573): which bill the server means when it says 'already scanned' -- dealer, number, amount, when it was scanned. '' when it
    is not a duplicate, or the first paper is not for this login."""
    f = db.execute("SELECT * FROM bills WHERE id=?", (b["dup_of"],)).fetchone() if b["dup_of"] else None
    if f is None or _private_s544(f) or (f["lane"] or "") != (b["lane"] or ""):
        return ""
    at = str(f["submitted_at"] or "")
    try:
        at = datetime.datetime.strptime(at[:16], "%Y-%m-%d %H:%M").strftime("%d-%b %H:%M")
    except ValueError:
        at = ""
    amt = _num(f["total_amount"])
    return " \u00b7 ".join(x for x in ((f["vendor"] or "").strip(), (f["bill_no"] or "").strip(), ("\u20b9" + _inr(amt)) if amt else "", at) if x)


def _scan_reply_s441(db, bid, already):
    """S441: the stamp at once (the widget shows it big and keeps the camera). An old widget only reads r.ok -- unchanged."""
    b = db.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
    first = db.execute("SELECT stamp_no FROM bills WHERE id=?", (b["dup_of"],)).fetchone() if b["dup_of"] else None
    return jsonify(ok=True, id=b["id"], stamp=b["stamp_no"], lane=b["lane"], status=b["status"], already=already, dup_of=b["dup_of"],
                   challan=(b["doc_kind"] == "challan"),                                                  # S531
                   first_stamp=((first["stamp_no"] if first else None) or ("#%d" % b["dup_of"])) if b["dup_of"] else None,
                   first_line=_dup_line_s1793(db, b), by=(b["scanned_by"] or b["submitted_by"] or ""))

@app.route("/intake/slip/last")
@login_required
def intake_slip_last():
    """A-D24: the scanner's fixed backUrl -- redirect to the slip for whatever bill
    this reception session last submitted through the scanner."""
    bid = session.get("last_intake_bid")
    _frm = _safe_from(request.args.get("from"))                  # S440
    if not bid:
        return redirect(url_for("intake", **({"from": _frm} if _frm else {})))
    return redirect(url_for("intake_slip", bid=bid, **({"from": _frm} if _frm else {})))

@app.route("/intake/slip/<int:bid>")
@login_required
def intake_slip(bid):
    b = get_db().execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
    if not b or not b["stamp_no"]:
        abort(404)
    if g.user["role"] == "reception" and b["submitted_by"] != g.user["display_name"]:
        abort(403)
    first = None
    if b["dup_of"]:
        first = get_db().execute("SELECT stamp_no FROM bills WHERE id=?", (b["dup_of"],)).fetchone()
    first_stamp = (first["stamp_no"] if first else None) or ("#%d" % (b["dup_of"] or 0))
    if request.args.get("json"):                            # S409: the slip polls for the OCR's duplicate verdict
        return jsonify(id=b["id"], stamp=b["stamp_no"], status=b["status"], dup_of=b["dup_of"], first_stamp=(first_stamp if b["dup_of"] else None),
                       message=(LANE_SLIP_HI % first_stamp) if b["dup_of"] else None, first_line=_dup_line_s1793(get_db(), b), lane=b["lane"], ocr_status=b["ocr_status"])
    frm = _safe_from(request.args.get("from"))                    # S440: the Save card
    _lane = b["lane"] or KIND_LANE.get(b["kind"], "clinic")
    back_url = frm or (_site(S440_LIST_PATH) if _lane == "pharmacy" else url_for("bills_list"))
    next_url = url_for("intake", lane=_lane, **({"from": frm} if frm else {}))
    return page("""<div class=card style="max-width:520px;margin:18px auto;text-align:center{{'' if b['dup_of'] else ';background:#e4f2e6;border:2px solid #2e7d5b'}}" id=slipcard>
{% if b['dup_of'] %}<p style="font-size:20px;font-weight:700;color:#b23b3b">{{dup_msg}}</p>{% if first_line %}<p style="font-size:17px;font-weight:700;margin:4px 0">{{first_line}}</p>{% endif %}
<div style="font-size:64px;font-weight:800;letter-spacing:3px;color:#1f3864">{{first_stamp}}</div>
<p class=muted>Is scan ka number {{b['stamp_no']}} khaali chhod diya gaya (void). Kaagaz par <b>{{first_stamp}}</b> hi likhein.</p>
<p style="color:#7a5b00">Doosra bill daalna tha? Photo galat chuni gayi &mdash; us bill ki photo dobara daalo.</p>
{% else %}<p style="font-size:22px;font-weight:800;color:#2e6b34;margin:2px 0">Ho gaya — <span id=slipstamp style="display:block;font-size:56px;letter-spacing:2px;color:#1f3864;line-height:1.15">{{b['stamp_no']}}</span> · bill par likh do</p>
<p class=muted id=slipnote><b>{{b['scanned_by'] or b['submitted_by']}}</b> · {{b['submitted_at']}} · {{lanes[b['lane'] or 'clinic'][0].split(' — ')[0]}}</p>
{% if b['doc_kind']=='challan' %}<p style="font-size:18px;font-weight:700;color:#5b3a06;background:#fff4e0;border-radius:8px;padding:8px 10px;margin:6px 0">CHALLAN — bill baad mein aayega. Kaagaz par yeh number likho; bill aaye to yahi number batao.</p>{% endif %}
{% if b['doc_kind']=='summary' %}<p style="font-size:18px;font-weight:700;color:#1f3864;background:#dfe9f7;border-radius:8px;padding:8px 10px;margin:6px 0">SUMMARY — dealer ka mahine ka hisaab liya. Doctor sahab ki list par chala gaya.</p>{% endif %}
<script>(function(){var n=0,t=setInterval(function(){n++;fetch('{{url_for('intake_slip',bid=b['id'])}}?json=1',{cache:'no-store'}).then(function(r){return r.json()}).then(function(j){
 if(j.dup_of){clearInterval(t);var c=document.getElementById('slipcard');if(c){c.style.background='';c.style.border='';c.innerHTML='<p style="font-size:20px;font-weight:700;color:#b23b3b">'+j.message+'</p>'+(j.first_line?'<p style="font-size:17px;font-weight:700;margin:4px 0">'+j.first_line.replace(/[<&]/g,' ')+'</p>':'')+'<div style="font-size:64px;font-weight:800;letter-spacing:3px;color:#1f3864">'+j.first_stamp+'</div><p class=muted>Is scan ka number '+j.stamp+' khaali chhod diya gaya (void). Kaagaz par <b>'+j.first_stamp+'</b> hi likhein.</p><p style="color:#7a5b00">Doosra bill daalna tha? Photo galat chuni gayi &mdash; us bill ki photo dobara daalo.</p><a class="btn s440big" href="{{next_url}}" style="background:#2e7d5b">Agla bill scan karo</a><a class="btn s440big" href="{{back_url}}" style="background:#fff;color:#1f3864;border:2px solid #1f3864">← BACK to the list</a>';}}
 else if(j.ocr_status&&j.ocr_status!=='reading'){clearInterval(t);}
 if(n>=12)clearInterval(t);}).catch(function(){});},2500);})();</script>
{% endif %}<a class="btn s440big" href="{{next_url}}" style="background:#2e7d5b">Agla bill scan karo</a>
<a class="btn s440big" href="{{back_url}}" style="background:#fff;color:#1f3864;border:2px solid #1f3864">← BACK to the list</a></div>
{{today_html}}""", b=b, lanes=LANES, first_stamp=first_stamp, dup_msg=(LANE_SLIP_HI % first_stamp), first_line=_dup_line_s1793(get_db(), b), next_url=next_url, back_url=back_url,
        today_html=_today_html(get_db()), flow=_flow("Scan ho gaya", back_url))

# ---------------------------------------------------------------- A-D21: checker workflow
def _bill_or_404(bid):
    b = get_db().execute("SELECT b.*, u.display_name entered_by FROM bills b "
                         "LEFT JOIN users u ON u.id=b.created_by WHERE b.id=?", (bid,)).fetchone()
    if not b:
        abort(404)
    if _private_s544(b):                                         # S544 (F-891)
        abort(403)
    return b

@app.route("/bills/<int:bid>/edit", methods=["GET", "POST"])
@checker_required
def bill_edit(bid):
    db = get_db()
    b = _bill_or_404(bid)
    # S219: 'captured' joins 'draft' here.  A pharmacy bill never becomes a draft,
    # so without this a mis-read scan -- wrong vendor, wrong total -- could never
    # be corrected by anyone, and a witness nobody can fix is worse than no
    # witness at all.  Everything else about the guard is unchanged.
    if b["status"] not in ("draft", "captured"):
        flash("Only draft bills (and captured pharmacy scans) can be edited.")
        return redirect(url_for("bill_view", bid=bid))
    if request.method == "POST":
        f = request.form
        if ((f.get("bill_date") or "").strip() != (b["bill_date"] or "").strip()
                and _s566_typed_date(f.get("bill_date")) is False):     # S566 item 5: a newly typed partial date refused, nothing saved
            flash(S566_DATE_LINE % (f.get("bill_date") or "").strip()[:20])
            return redirect(url_for("bill_edit", bid=bid))
        # 'Pharmacy' MUST be in this whitelist: it is a fall-through to
        # "Consumable", so without it any edit of a pharmacy bill would silently
        # move it into the clinic lane -- and silently is how it would happen.
        # S409: the lanes' kinds join it; an edit never moves a bill off its lane (re-lane is its own tap).
        kind = b["kind"] if b["kind"] in ("Lab", "Expense", "Document", "Pharmacy", "Challan", "Pharmacy expense", "Summary", "Pharmacy credit note", "Stock voucher", "Estimate") else (f.get("kind") if f.get("kind") in ("Asset", "Consumable", "Pharmacy", "Lab", "Expense", "Document") else "Consumable")   # S551: a lane's own kind is kept; Consumable / Asset stays the clinic lane's choice
        db.execute("UPDATE bills SET kind=?, vendor=?, bill_no=?, bill_date=?, total_amount=?,"
                   " notes=?, vendor_phone=?, vendor_email=? WHERE id=?",
                   (kind, (f.get("vendor") or "").strip() or None,
                    (f.get("bill_no") or "").strip() or None, _norm_date(f.get("bill_date")),
                    _num(f.get("total_amount")), (f.get("notes") or "").strip() or None,
                    (f.get("vendor_phone") or "").strip() or None,
                    (f.get("vendor_email") or "").strip() or None, bid))
        _set_late(db, bid)                                   # S409: the checker's corrected date decides the month
        db.execute("DELETE FROM bill_items WHERE bill_id=?", (bid,))   # draft: no asset links yet
        n = _save_bill_items(db, bid, f)
        db.commit()
        flash("Draft updated (%d item(s))." % n)
        return redirect(url_for("bill_view", bid=bid))
    items = [{"name": it["item_name"] or "", "pack": it["pack_size"] or "",
              "qty": it["quantity"] if it["quantity"] is not None else "",
              "rate": it["rate"] if it["rate"] is not None else "",
              "amount": it["amount"] if it["amount"] is not None else "",
              "make": it["make"] or "", "model": it["model"] or "",
              "serial": it["serial_no"] or "", "batch": it["batch"] or "",
              "expiry": it["expiry"] or "", "hsn": it["hsn"] or ""}
             for it in db.execute("SELECT * FROM bill_items WHERE bill_id=? ORDER BY id", (bid,))]
    hdr = {"kind": b["kind"], "vendor": b["vendor"] or "", "bill_no": b["bill_no"] or "",
           "bill_date": b["bill_date"] or "", "total_amount": b["total_amount"] or "",
           "notes": b["notes"] or "", "vendor_phone": b["vendor_phone"] or "",
           "vendor_email": b["vendor_email"] or ""}
    return _bill_form_page(hdr, items, {"stored": b["source_stored"] or "",
                                        "orig": b["source_orig"] or ""}, editing=True)     # S551: "Edit bill"

@app.route("/bills/<int:bid>/approve", methods=["POST"])
@checker_required
def bill_approve(bid):
    db = get_db()
    b = _bill_or_404(bid)
    if b["status"] != "draft":
        flash("Only draft bills can be approved.")
        return redirect(url_for("bill_view", bid=bid))
    if "doc_kind" in b.keys() and (b["doc_kind"] or "") in ("receipt", "statement"):      # S560 FIX1 C3: never approved as spend
        flash("A receipt or a statement is never approved as a bill — the bill it pays is.")
        return redirect(url_for("bill_view", bid=bid))
    # A-D21 lane guard, enforced SERVER-SIDE independent of the UI:
    # Consumable -> manager or owner; Asset-kind -> owner (doctor) ONLY.
    if b["kind"] == "Asset" and not is_owner():
        abort(403)
    # S409 (D625): a bill whose vendor + bill number + amount are already APPROVED is refused, naming the stamp
    _exact, _near = _dup_by_triple(db, bid, approved_only=True)
    if _exact:
        flash("Not approved: the same vendor, bill number and amount are already approved as %s. Mark this one Duplicate, or correct it."
              % (_exact["stamp_no"] or ("#%d" % _exact["id"])))
        _mark_maybe(db, bid, _exact, "vendor+bill+amount already approved")
        db.commit()
        return redirect(url_for("bill_view", bid=bid))
    # A-D23: don't let a blank bill (no vendor, no total, no items) sail through by
    # accident. The UI carries confirm_blank=1 only after an explicit "approve anyway".
    nit = db.execute("SELECT COUNT(*) FROM bill_items WHERE bill_id=?", (bid,)).fetchone()[0]
    if not (b["vendor"] or b["total_amount"] or nit) and request.form.get("confirm_blank") != "1":
        flash("This bill has no vendor, total, or items yet — open \u201cComplete / edit\u201d to fill it, or use \u201cApprove anyway\u201d.")
        return redirect(url_for("bill_view", bid=bid))
    db.execute("UPDATE bills SET status='approved', approved_by=?, approved_at=? WHERE id=?",
               (g.user["display_name"], _now_ist(), bid))
    upsert_vendor(db, b["vendor"], b["vendor_phone"], b["vendor_email"])
    for _r in db.execute("SELECT id FROM assets WHERE bill_id=?", (bid,)).fetchall():
        _backfill_asset_from_bill(db, _r["id"], bid)  # A-D24: fill now-approved supplier/date
    db.commit()
    flash("Bill %s approved." % (b["stamp_no"] or ("#%d" % bid)))
    return redirect(url_for("bill_view", bid=bid))

@app.route("/bills/<int:bid>/reread", methods=["POST"])
@checker_required
def bill_reread(bid):
    """A-D23: re-run Sarvam on the bill's stored scan. Non-clobber (only fills
    empty fields / items-if-none), so it is safe on draft OR approved bills and
    recovers a read lost to a restart or a race. Launches the same background
    fill and marks the bill 'reading'; the checker refreshes to see the result."""
    db = get_db()
    b = db.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
    if not b:
        abort(404)
    if "subgroup" in b.keys() and (b["subgroup"] or "") == "patient_paper":          # S551: a patient's paper is never read again
        flash("A patient's paper is not read again: it belongs to the surgical case pack.")
        return redirect(url_for("bill_view", bid=bid))
    if not b["source_stored"]:
        flash("No scan is attached to this bill, so there is nothing to read.")
        return redirect(url_for("bill_view", bid=bid))
    if not _reader_on():                                                             # S550: Sarvam OR Claude
        flash("No reader is on — enter the bill manually. The scan is attached.")       # S601
        return redirect(url_for("bill_view", bid=bid))
    path = os.path.join(UPLOAD_DIR, b["source_stored"])
    if not os.path.exists(path):
        flash("The scanned file is missing on disk.")
        return redirect(url_for("bill_view", bid=bid))
    db.execute("UPDATE bills SET ocr_status='reading' WHERE id=?", (bid,)); db.commit()
    import threading
    threading.Thread(target=_bg_extract, args=(bid, path), daemon=True).start()
    flash("Re-reading the bill — refresh this page in a few seconds.")
    return redirect(url_for("bill_view", bid=bid))

@app.route("/bills/<int:bid>/reject", methods=["POST"])
@checker_required
def bill_reject(bid):
    db = get_db()
    b = _bill_or_404(bid)
    if b["status"] != "draft":
        flash("Only draft bills can be rejected.")
        return redirect(url_for("bill_view", bid=bid))
    if b["kind"] == "Asset" and not is_owner():
        abort(403)
    db.execute("UPDATE bills SET status='rejected', approved_by=?, approved_at=?, reject_reason=? "
               "WHERE id=?", (g.user["display_name"], _now_ist(),
                              (request.form.get("reason") or "").strip() or None, bid))
    db.commit()
    flash("Bill %s rejected (kept on record)." % (b["stamp_no"] or ("#%d" % bid)))
    return redirect(url_for("bills_list"))

# ---------------------------------------------------------------- S409: re-lane, the duplicate taps, the owner's lane defaults
@app.route("/bills/<int:bid>/month", methods=["POST"])
@checker_required
def bill_month_set(bid):
    """S435 (F-658): the checker sets the month a bill belongs to (the OCR's date can be wrong). Audited."""
    db = get_db()
    b = _bill_or_404(bid)
    ym = _any_bill_month_s551((request.form.get("bill_month") or "").strip())       # S551: any month from 2015-01 to this month
    if not ym:
        flash("Choose a month from the list.")
        return redirect(request.form.get("back") or url_for("bill_view", bid=bid))
    db.execute("UPDATE bills SET bill_month=? WHERE id=?", (ym, bid))
    _set_late(db, bid)
    _audit_bill(db, bid, "month", {"from": b["bill_month"], "to": ym})
    db.commit()
    flash("%s belongs to %s." % (b["stamp_no"] or ("#%d" % bid), _month_label(ym)))
    return redirect(request.form.get("back") or url_for("bill_view", bid=bid))


@app.route("/bills/<int:bid>/lane", methods=["POST"])
@scan_reader
def bill_lane(bid):
    """Re-lane, one tap (owner / manager). Into clinic = a draft for approval; out of it = captured. An approved bill
    never leaves clinic. Audited (who, when, from -> to)."""
    db = get_db()
    b = _bill_or_404(bid)
    to = _lane_key(request.form.get("lane"))
    frm = b["lane"] or KIND_LANE.get(b["kind"], "clinic")
    if (b["kind"] or "") == "Pharmacy expense" and g.user["role"] != "owner":      # S568 (R1 C5)
        abort(403)
    if g.user["role"] == "reception":                          # S440 "Galat lane": a captured pharmacy scan, out of the pharmacy lane -- nothing else
        if frm != "pharmacy" or b["status"] != "captured" or to not in S440_STAFF_LANES:
            abort(403)
        kind, status = _lane_kind_status(to)
        db.execute("UPDATE bills SET lane=?, kind=?, status=? WHERE id=?", (to, kind, status, bid))
        _audit_bill(db, bid, "relane", {"from": frm, "to": to, "status": status, "via": "Scan ka kaam"})
        db.commit()
        return redirect(_safe_from(request.form.get("back")) or _site(S440_LIST_PATH))
    if to == frm:
        flash("Already on that lane.")
        return redirect(request.form.get("back") or url_for("bill_view", bid=bid))
    if b["status"] == "approved" and to != "clinic":
        flash("%s is approved on the clinic lane; an approved bill cannot leave it." % (b["stamp_no"] or ("#%d" % bid)))
        return redirect(request.form.get("back") or url_for("bill_view", bid=bid))
    if b["status"] == "rejected":
        flash("A rejected bill stays where it is.")
        return redirect(request.form.get("back") or url_for("bill_view", bid=bid))
    kind, status = _lane_kind_status(to)
    if b["status"] == "approved":
        status = "approved"
    db.execute("UPDATE bills SET lane=?, kind=?, status=? WHERE id=?", (to, kind, status, bid))
    _audit_bill(db, bid, "relane", dict({"from": frm, "to": to, "status": status},
                                        **({"kind_from": "Pharmacy expense"} if (b["kind"] or "") == "Pharmacy expense" else {})))      # S568
    db.commit()
    flash("%s moved to %s." % (b["stamp_no"] or ("#%d" % bid), LANE_WORD.get(to) or LANES[to][0]))      # S557 B1
    return redirect(request.form.get("back") or url_for("bill_view", bid=bid))


@app.route("/bills/<int:bid>/dup", methods=["POST"])
@checker_required
def bill_dup(bid):
    """The checker's two taps on an amber near-miss: Duplicate (rejected, dup_of the candidate) / Not duplicate."""
    db = get_db()
    b = _bill_or_404(bid)
    what = (request.form.get("what") or "").strip()
    if b["dup_flag"] != "maybe":
        flash("Nothing to decide on %s." % (b["stamp_no"] or ("#%d" % bid)))
        return redirect(request.form.get("back") or url_for("bill_view", bid=bid))
    if what == "yes":
        first = db.execute("SELECT id, stamp_no FROM bills WHERE id=?", (b["dup_cand"],)).fetchone()
        if not first:
            flash("The other bill is gone; nothing changed.")
            return redirect(request.form.get("back") or url_for("bill_view", bid=bid))
        kept = _mark_dup(db, bid, first, "checker")
        db.commit()
        if kept == bid:                                                  # S651 (D761)
            flash("%s kept; %s is set aside as its second scan." % (b["stamp_no"] or ("#%d" % bid),
                                                                                        first["stamp_no"] or ("#%d" % first["id"])))
        else:
            flash("%s marked a duplicate of %s." % (b["stamp_no"] or ("#%d" % bid), first["stamp_no"] or ("#%d" % first["id"])))
    elif what == "no":
        db.execute("UPDATE bills SET dup_flag='no' WHERE id=?", (bid,))
        _audit_bill(db, bid, "not_duplicate", {"cand": b["dup_cand"]})
        db.commit()
        flash("%s kept — not a duplicate." % (b["stamp_no"] or ("#%d" % bid)))
    else:
        flash("Duplicate or Not duplicate.")
    return redirect(request.form.get("back") or url_for("bill_view", bid=bid))


KIT_S826 = "S826_TWIN_AMOUNT_RESTORE"


@app.route("/bills/<int:bid>/restore_s826", methods=["POST"])
@owner_required
def bill_restore_s826(bid):
    """S826 (F-1378, the owner 14-Nov-2026): a PHARMACY scan set aside as a duplicate is put back -- status captured, dup_of cleared,
    the stamp kept, recorded (who, when, what it was a duplicate of and why). The pharmacy side then reads it as any captured scan.
    The owner's only. A joined page, a scan not set aside as a duplicate, or one off the pharmacy lane: nothing changes."""
    db = get_db()
    b = _bill_or_404(bid)
    name = b["stamp_no"] or ("#%d" % bid)
    back = request.form.get("back") or url_for("bill_view", bid=bid)
    page_of = b["page_of"] if "page_of" in b.keys() else None
    if b["status"] != "rejected" or not b["dup_of"] or page_of or (b["lane"] or "") != "pharmacy":
        flash("%s is not a pharmacy scan set aside as a duplicate; nothing changed." % name)
        return redirect(back)
    first = db.execute("SELECT stamp_no FROM bills WHERE id=?", (b["dup_of"],)).fetchone()
    cur = db.execute("UPDATE bills SET status='captured', dup_of=NULL, dup_flag='no', dup_why=NULL, reject_reason=NULL, approved_by=NULL, "
                     "approved_at=NULL WHERE id=? AND status='rejected' AND dup_of=? AND page_of IS NULL AND lane='pharmacy'", (bid, b["dup_of"]))
    if not cur.rowcount:
        db.commit()
        flash("%s changed meanwhile; nothing changed." % name)
        return redirect(back)
    db.execute("UPDATE bills SET dup_flag='no' WHERE id=? AND (dup_flag IS NULL OR dup_flag IN ('','maybe'))", (b["dup_of"],))
    _audit_bill(db, b["dup_of"], "not_duplicate", {"cand": bid, "how": "S826: %s restored by the owner -- two papers" % name})
    if S441 is not None:                                     # the pair is recorded as two papers: never asked or set aside again
        S441.ensure(db)
        for x, y in ((bid, b["dup_of"]), (b["dup_of"], bid)):
            cur2 = db.execute("UPDATE scan_question SET answer='different', answered_by=?, answered_at=? WHERE bill_id=? AND kind='twin' AND cand_id=?",
                              ("owner (S826 restore)", _now_ist(), x, y))
            if x == bid and not cur2.rowcount:
                db.execute("INSERT OR IGNORE INTO scan_question(bill_id, kind, cand_id, detail, asked_at, answer, answered_by, answered_at) "
                           "VALUES(?,'twin',?,?,?,'different',?,?)", (bid, b["dup_of"], "S826 restore", _now_ist(), "owner (S826 restore)", _now_ist()))
    _audit_bill(db, bid, "restore_s826", {"was_dup_of": b["dup_of"], "was_dup_of_stamp": (first[0] if first else None),
                                          "was_reason": (b["reject_reason"] or "")[:120], "was_why": ((b["dup_why"] if "dup_why" in b.keys() else "") or "")[:120], "was_set_aside_by": b["approved_by"] or "",
                                          "was_set_aside_at": b["approved_at"] or "", "stamp": b["stamp_no"]})
    db.commit()
    flash("%s restored — filed again on the pharmacy lane, no longer a duplicate of %s." % (name, (first[0] if first else ("#%d" % b["dup_of"]))))
    return redirect(back)


@app.route("/lanes", methods=["GET", "POST"])
@owner_required
def lanes_admin():
    """The owner's card: which lane each login's drop-down opens on."""
    db = get_db()
    if request.method == "POST":
        u = (request.form.get("username") or "").strip().lower()
        lane = _lane_key(request.form.get("lane"))
        if u:
            db.execute("INSERT INTO user_lane_default(username, lane, set_by, set_at) VALUES(?,?,?,?) "
                       "ON CONFLICT(username) DO UPDATE SET lane=excluded.lane, set_by=excluded.set_by, set_at=excluded.set_at",
                       (u, lane, g.user["display_name"], _now_ist()))
            db.commit()
            flash("%s opens on %s." % (u, LANE_WORD.get(lane) or LANES[lane][0]))      # S557 B1
        return redirect(url_for("lanes_admin"))
    rows = db.execute("SELECT username, lane, set_by, set_at FROM user_lane_default ORDER BY username").fetchall()
    known = {r["username"] for r in rows}
    seeded = [(u, l) for u, l in LANE_DEFAULTS.items() if u not in known]
    return page("""<h2>Scan lanes \u2014 who opens on what</h2>
<p><a class="btn small" href="{{url_for('bills_list')}}">\u2190 All papers</a></p>
<div class=card><p class=muted>Whoever holds the paper scans it and writes the number on it. Each login's drop-down opens on their own lane; the server catches a paper scanned twice.</p>
<table><tr><th>Login</th><th>Opens on</th><th>Set by</th></tr>
{% for r in rows %}<tr><td>{{r['username']}}</td><td>{{lanes[r['lane']][0]}}</td><td class=muted>{{r['set_by'] or ''}} {{(r['set_at'] or '')[:16]}}</td></tr>{% endfor %}
{% for u,l in seeded %}<tr><td>{{u}}</td><td>{{lanes[l][0]}}</td><td class=muted>seed (S409)</td></tr>{% endfor %}
<tr><td colspan=3 class=muted>everyone else opens on {{lanes['clinic'][0]}}</td></tr></table>
<form method=post style="margin-top:10px"><input name=username placeholder="login (e.g. shavez)" style="max-width:180px">
<select name=lane style="width:auto">{% for k in order %}<option value="{{k}}">{{lanes[k][0]}}</option>{% endfor %}</select>
<button class="btn small">Save</button></form></div>""", rows=rows, seeded=seeded, lanes=LANES, order=LANE_ORDER,
                flow=_flow("Scan lanes", url_for("bills_list")))


# ---------------------------------------------------------------- A-D21: vendor directory
VENDOR_CONTACT_ROLES = ["engineer", "service manager", "sales", "accounts", "other"]

@app.route("/vendors")
@checker_required
def vendors_list():
    rows = get_db().execute(
        "SELECT v.*, (SELECT COUNT(*) FROM vendor_contacts c WHERE c.vendor_id=v.id AND c.active=1) nc,"
        " (SELECT COUNT(*) FROM bills b WHERE b.vendor=v.name AND b.status='approved') nbills"
        " FROM vendors v ORDER BY v.name").fetchall()
    return page("""<h2>Vendors</h2>
<p class=muted>Grows automatically as bills are approved. Open a vendor to add contact people
(engineers, service manager, sales).</p>
<table><tr><th>Vendor</th><th>Phone</th><th>Email</th><th>Contacts</th><th>Bills</th></tr>
{% for v in rows %}<tr><td><a href="{{url_for('vendor_view',vid=v['id'])}}">{{v['name']}}</a></td>
<td>{{v['phone'] or '—'}}</td><td>{{v['email'] or '—'}}</td><td>{{v['nc']}}</td><td>{{v['nbills']}}</td></tr>{% endfor %}</table>
{% if not rows %}<p class=muted>No vendors yet — they appear as bills are approved.</p>{% endif %}""",
        rows=rows)

@app.route("/vendors/<int:vid>", methods=["GET", "POST"])
@checker_required
def vendor_view(vid):
    db = get_db()
    v = db.execute("SELECT * FROM vendors WHERE id=?", (vid,)).fetchone()
    if not v:
        abort(404)
    if request.method == "POST":
        f = request.form
        act = f.get("act")
        if act == "save":
            db.execute("UPDATE vendors SET phone=?, email=?, address=?, gstin=?, notes=? WHERE id=?",
                       ((f.get("phone") or "").strip() or None, (f.get("email") or "").strip() or None,
                        (f.get("address") or "").strip() or None, (f.get("gstin") or "").strip() or None,
                        (f.get("notes") or "").strip() or None, vid))
            db.commit(); flash("Vendor saved.")
        elif act == "addc" and (f.get("person_name") or "").strip():
            role = f.get("crole") if f.get("crole") in VENDOR_CONTACT_ROLES else "other"
            db.execute("INSERT INTO vendor_contacts(vendor_id,person_name,role,phone,email,notes)"
                       " VALUES(?,?,?,?,?,?)",
                       (vid, f.get("person_name").strip(), role,
                        (f.get("cphone") or "").strip() or None,
                        (f.get("cemail") or "").strip() or None,
                        (f.get("cnotes") or "").strip() or None))
            db.commit(); flash("Contact added.")
        elif act == "offc" and f.get("cid", type=int):
            db.execute("UPDATE vendor_contacts SET active=0 WHERE id=? AND vendor_id=?",
                       (f.get("cid", type=int), vid))
            db.commit(); flash("Contact removed (kept on record).")
        return redirect(url_for("vendor_view", vid=vid))
    contacts = db.execute("SELECT * FROM vendor_contacts WHERE vendor_id=? AND active=1 "
                          "ORDER BY role, person_name", (vid,)).fetchall()
    bills = db.execute("SELECT id, stamp_no, bill_date, bill_no, total_amount, kind FROM bills "
                       "WHERE vendor=? AND status='approved'" + ("" if is_owner() else " AND COALESCE(subgroup,'')<>'personal'") +   # S544 (F-891)
                       " ORDER BY bill_date DESC, id DESC LIMIT 40",
                       (v["name"],)).fetchall()
    return page("""<h2>{{v['name']}}</h2>
<p><a class="btn small" href="{{url_for('vendors_list')}}">← Vendors</a></p>
<div class=grid>
<div class=card><h4>Details</h4><form method=post><input type=hidden name=act value=save>
<label>Phone</label><input name=phone value="{{v['phone'] or ''}}">
<label>Email</label><input name=email value="{{v['email'] or ''}}">
<label>Address</label><input name=address value="{{v['address'] or ''}}">
<label>GSTIN</label><input name=gstin value="{{v['gstin'] or ''}}">
<label>Notes</label><input name=notes value="{{v['notes'] or ''}}">
<br><button class="btn small">Save</button></form></div>
<div class=card><h4>Contact people <span class=muted>(service engineers, manager…)</span></h4>
{% for c in contacts %}<div style="margin-bottom:7px"><b>{{c['person_name']}}</b>
<span class=muted>({{c['role']}})</span><br>{{c['phone'] or ''}} {{c['email'] or ''}}
{% if c['notes'] %}<span class=muted>· {{c['notes']}}</span>{% endif %}
<form method=post style="display:inline"><input type=hidden name=act value=offc>
<input type=hidden name=cid value={{c['id']}}><button class="btn small danger">remove</button></form></div>
{% endfor %}{% if not contacts %}<p class=muted>No contacts yet.</p>{% endif %}
<hr><form method=post><input type=hidden name=act value=addc>
<input name=person_name placeholder="name*" required style="max-width:170px">
<select name=crole style="width:auto">{% for r in croles %}<option>{{r}}</option>{% endfor %}</select><br>
<input name=cphone placeholder="phone" style="max-width:150px">
<input name=cemail placeholder="email" style="max-width:190px">
<input name=cnotes placeholder="note" style="max-width:170px">
<button class="btn small">+ add contact</button></form></div></div>
<div class=card><h4>Purchase history <span class=muted>(approved bills)</span></h4>
<table><tr><th>Stamp</th><th>Date</th><th>Bill no</th><th>Kind</th><th>Total</th></tr>
{% for b in bills %}<tr><td>{{b['stamp_no'] or '—'}}</td>
<td><a href="{{url_for('bill_view',bid=b['id'])}}">{{b['bill_date'] or '—'}}</a></td>
<td>{{b['bill_no'] or '—'}}</td><td>{{b['kind']}}</td>
<td>{{'₹%.2f'|format(b['total_amount']) if b['total_amount'] is not none else '—'}}</td></tr>{% endfor %}</table>
{% if not bills %}<p class=muted>No approved bills yet.</p>{% endif %}</div>""",
        v=v, contacts=contacts, bills=bills, croles=VENDOR_CONTACT_ROLES)

@app.route("/purchases")
@owner_required
def purchases():
    db = get_db()
    item = request.args.get("item", "").strip()
    soon = []
    for r in db.execute("SELECT bi.item_name, bi.batch, bi.expiry, b.vendor FROM bill_items bi "
                        "JOIN bills b ON b.id=bi.bill_id WHERE b.status='approved' "
                        "AND bi.expiry IS NOT NULL AND bi.expiry<>'' "
                        "ORDER BY bi.expiry"):
        st, days = due_state(r["expiry"], THRESHOLD_DEFAULT)
        if st:
            soon.append((r, st, days))
    if item:
        rows = db.execute("SELECT bi.*, b.vendor, b.bill_date, b.bill_no FROM bill_items bi "
                          "JOIN bills b ON b.id=bi.bill_id WHERE b.status='approved' AND bi.item_name=? "
                          "ORDER BY b.bill_date, bi.id", (item,)).fetchall()
        rate_series = [r["rate"] for r in rows if r["rate"] is not None]
        drift = None
        if len(rate_series) >= 2 and rate_series[0]:
            first, last = rate_series[0], rate_series[-1]
            drift = (first, last, (last - first) / first * 100.0)
        frm = request.args.get("from", "").strip() or None
        to = request.args.get("to", "").strip() or None
        csql = ("SELECT COALESCE(SUM(bi.quantity),0) qty, COUNT(*) n FROM bill_items bi "
                "JOIN bills b ON b.id=bi.bill_id WHERE b.status='approved' AND bi.item_name=?")
        cp = [item]
        if frm:
            csql += " AND b.bill_date>=?"; cp.append(frm)
        if to:
            csql += " AND b.bill_date<=?"; cp.append(to)
        cons = db.execute(csql, cp).fetchone()
        return page("""<h2>{{item}}</h2>
<p><a class="btn small" href="{{url_for('purchases')}}">\u2190 All items</a></p>
<div class=card><h4>Rate history <span class=muted>(rate drift over time)</span></h4>
<table><tr><th>Date</th><th>Vendor</th><th>Pack</th><th>Qty</th><th>Rate</th><th>Amount</th></tr>
{% for r in rows %}<tr><td>{{r['bill_date'] or '\u2014'}}</td><td>{{r['vendor'] or '\u2014'}}</td>
<td>{{r['pack_size'] or '\u2014'}}</td><td>{{r['quantity'] if r['quantity'] is not none else '\u2014'}}</td>
<td>{{'\u20b9%.2f'|format(r['rate']) if r['rate'] is not none else '\u2014'}}</td>
<td>{{'\u20b9%.2f'|format(r['amount']) if r['amount'] is not none else '\u2014'}}</td></tr>{% endfor %}</table>
{% if drift %}<p class=muted>First recorded \u20b9{{'%.2f'|format(drift[0])}} \u2192 latest \u20b9{{'%.2f'|format(drift[1])}} ({{'%+.1f'|format(drift[2])}}%).</p>{% endif %}</div>
<div class=card><h4>Consumption</h4>
<form method=get style="margin-bottom:8px"><input type=hidden name=item value="{{item}}">
<label style="display:inline">From</label> <input type=date name=from value="{{frm or ''}}" style="width:auto">
<label style="display:inline">To</label> <input type=date name=to value="{{to or ''}}" style="width:auto">
<button class="btn small">Apply</button></form>
<p><b>{{'%g'|format(cons['qty'])}}</b> total quantity across <b>{{cons['n']}}</b> purchase(s){% if frm or to %} in range{% endif %}.</p></div>""",
            item=item, rows=rows, drift=drift, cons=cons, frm=frm, to=to)
    lane_line = _lane_month_line(db)                         # S409: this month's scans per lane, one line
    # A-D24: spend analytics — approved bills only, Indian-format ₹, dependency-free bars
    total_spend = db.execute(
        "SELECT COALESCE(SUM(total_amount),0) FROM bills WHERE status='approved'").fetchone()[0]
    this_ym = datetime.date.today().strftime("%Y-%m")
    month_spend = db.execute(
        "SELECT COALESCE(SUM(total_amount),0) FROM bills WHERE status='approved' "
        "AND substr(bill_date,1,7)=?", (this_ym,)).fetchone()[0]
    _sp = db.execute(
        "SELECT substr(bill_date,1,7) ym, COALESCE(SUM(total_amount),0) amt, COUNT(*) n "
        "FROM bills WHERE status='approved' AND total_amount IS NOT NULL "
        "AND bill_date IS NOT NULL AND bill_date<>'' "
        "GROUP BY substr(bill_date,1,7) ORDER BY ym DESC LIMIT 12").fetchall()
    _smax = max([r["amt"] for r in _sp] + [0]) or 1
    spend = [{"label": _ym_human(r["ym"]), "amt": r["amt"], "n": r["n"],
              "pct": max(4, round(r["amt"] / _smax * 100))} for r in _sp]
    _tv = db.execute(
        "SELECT COALESCE(NULLIF(vendor,''),'(unknown)') v, COALESCE(SUM(total_amount),0) amt, "
        "COUNT(*) n FROM bills WHERE status='approved' AND total_amount IS NOT NULL "
        "GROUP BY COALESCE(NULLIF(vendor,''),'(unknown)') ORDER BY amt DESC LIMIT 8").fetchall()
    _vmax = max([r["amt"] for r in _tv] + [0]) or 1
    vends = [{"v": r["v"], "amt": r["amt"], "n": r["n"],
              "pct": max(4, round(r["amt"] / _vmax * 100))} for r in _tv]
    items = db.execute(
        "SELECT bi.item_name name, COUNT(*) buys, COALESCE(SUM(bi.quantity),0) tot_qty, "
        "(SELECT bi2.rate FROM bill_items bi2 JOIN bills b2 ON b2.id=bi2.bill_id "
        " WHERE b2.status='approved' AND bi2.item_name=bi.item_name "
        " ORDER BY b2.bill_date DESC, bi2.id DESC LIMIT 1) last_rate, "
        "MAX(b.bill_date) last_date FROM bill_items bi JOIN bills b ON b.id=bi.bill_id "
        "WHERE b.status='approved' GROUP BY bi.item_name ORDER BY last_date DESC").fetchall()
    return page("""<h2>💰 Consumption &amp; spend</h2>
{% if s551_on is defined %}<p class=flash>Replaced by The month \u2014 <a href="{{url_for('s551_month')}}">open it</a></p>{% endif %}
<p><a class="btn small" href="{{url_for('bills_list')}}">\u2190 All papers</a></p>
<p class=muted id=lane_line>{{lane_line}}</p>
<div class=grid>
 <div class=card><div class=muted>💰 Total approved spend</div>
  <div style="font-size:26px;font-weight:700;color:#2c4258">\u20b9{{total_spend|inr}}</div></div>
 <div class=card><div class=muted>📅 This month ({{this_month}})</div>
  <div style="font-size:26px;font-weight:700;color:#2c4258">\u20b9{{month_spend|inr}}</div></div>
</div>
{% if spend %}<div class=card><h4>📈 Spend by month</h4>
<table><tr><th>Month</th><th></th><th style="text-align:right">Amount</th></tr>
{% for s in spend %}<tr><td style="white-space:nowrap">{{s.label}}</td>
<td><div style="background:#3a5a78;height:15px;border-radius:4px;width:{{s.pct}}%;min-width:6px"></div></td>
<td style="text-align:right;white-space:nowrap"><b>\u20b9{{s.amt|inr}}</b> <span class=muted>({{s.n}})</span></td></tr>{% endfor %}</table></div>{% endif %}
{% if vends %}<div class=card><h4>🏪 Top vendors <span class=muted>(by approved spend)</span></h4>
<table><tr><th>Vendor</th><th></th><th style="text-align:right">Amount</th></tr>
{% for v in vends %}<tr><td>{{v.v}}</td>
<td><div style="background:#2e7d5b;height:15px;border-radius:4px;width:{{v.pct}}%;min-width:6px"></div></td>
<td style="text-align:right;white-space:nowrap"><b>\u20b9{{v.amt|inr}}</b> <span class=muted>({{v.n}})</span></td></tr>{% endfor %}</table></div>{% endif %}
{% if soon %}<div class=card><h4>Expiring soon</h4>
<table><tr><th>Item</th><th>Batch</th><th>Expiry</th><th></th><th>Vendor</th></tr>
{% for r,st,days in soon %}<tr><td>{{r['item_name']}}</td><td>{{r['batch'] or '\u2014'}}</td>
<td>{{r['expiry']}}</td><td><span class="badge {{st}}">{{'expired' if days<0 else (days|string)+'d'}}</span></td>
<td>{{r['vendor'] or '\u2014'}}</td></tr>{% endfor %}</table></div>{% endif %}
<div class=card><h4>Items purchased</h4>
<table><tr><th>Item</th><th>Buys</th><th>Total qty</th><th>Last rate</th><th>Last bought</th></tr>
{% for it in items %}<tr><td><a href="{{url_for('purchases')}}?item={{it['name']|urlencode}}">{{it['name']}}</a></td>
<td>{{it['buys']}}</td><td>{{'%g'|format(it['tot_qty'])}}</td>
<td>{{'\u20b9%.2f'|format(it['last_rate']) if it['last_rate'] is not none else '\u2014'}}</td>
<td>{{it['last_date'] or '\u2014'}}</td></tr>{% endfor %}</table>
{% if not items %}<p class=muted>No line items yet. Add a bill to start tracking consumption and rate drift.</p>{% endif %}</div>""",
        soon=soon, items=items, total_spend=total_spend, month_spend=month_spend,
        this_month=_ym_human(this_ym), spend=spend, vends=vends, lane_line=lane_line)

# ---------------------------------------------------------------- built-in scanner
SCAN_TPL = """<script>window.SCANNER_CONFIG = {{ config|tojson }};</script>
<div id=scanroot></div>
<script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js"></script>
<script src="{{ widget_url }}"></script>
<noscript><p class=card>This scanner needs JavaScript enabled.</p></noscript>"""

def _widget_version():
    try:
        return int(os.path.getmtime(SCANNER_JS_PATH))
    except OSError:
        return 0

OPENCV_JS_PATH = os.environ.get("SCANNER_OPENCV_JS", os.path.join(os.path.dirname(__file__), "static", "opencv.js"))   # S523

def _scan_cv_on():
    """S523: the smart outline is on only when the owner has switched it on and the library is on disk."""
    try:
        return (setting_or("scan.cv", "off") or "").strip().lower() == "on" and os.path.exists(OPENCV_JS_PATH)
    except Exception:                                                # noqa: BLE001
        return False

def _opencv_version():
    try:
        return int(os.path.getmtime(OPENCV_JS_PATH))
    except OSError:
        return 0

@app.route("/scan/opencv.js")
def scanner_opencv_js():
    """S523: OpenCV.js served by our own app -- the gzip copy when the browser takes it (3.4 MB instead of 10),
    cached for a year under its ?v= stamp, so each phone downloads it once."""
    if not os.path.exists(OPENCV_JS_PATH):
        abort(404)
    gz = OPENCV_JS_PATH + ".gz"
    if "gzip" in (request.headers.get("Accept-Encoding") or "") and os.path.exists(gz):
        resp = send_file(gz, mimetype="application/javascript")
        resp.headers["Content-Encoding"] = "gzip"
        resp.headers["Vary"] = "Accept-Encoding"
    else:
        resp = send_file(OPENCV_JS_PATH, mimetype="application/javascript")
    resp.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    return resp

@app.route("/scan/widget.js")
def scanner_widget_js():
    """Serve the shared scanner widget from disk (edit-and-drop, cache-busted by ?v=mtime)."""
    if not os.path.exists(SCANNER_JS_PATH):
        abort(404)
    resp = send_file(SCANNER_JS_PATH, mimetype="application/javascript")
    resp.headers["Cache-Control"] = "no-cache"
    return resp

# ---- S1734 (30-Dec-2026, session 826; his FINAL 09:03 on the mock-up 3pcMqhZqdyGWAhA677Qa6z): the new phone scanner, full screen --------
#  scanner_full.js beside scanner_widget.js (that file and its seven surfaces untouched), on the bill intake only, behind his switches:
#    scan.v3_me        his own login          (OFF at install)
#    scan.v3_shavez    Shavez's login         (S1740, OFF at install)
#    scan.v3           everyone who scans     (OFF at install)
#    scan.v3_sanj      the Sanjeevni lane too (S1740, OFF: his 13:11, 30-Dec -- "do not disturb the Sanjeevani flow because it is already
#                      optimum": the page opens as today's and Sanjeevni runs on today's scanner; the other lanes go to the new one)
#    scan.v3_auto      a steady page captures itself (ON)
#    scan.v3_old_link  "Purana scanner" on the new camera (ON)
#  All off, or the file not on disk: the intake is byte for byte the page it was.
SCANNER_FULL_PATH = os.path.join(os.path.dirname(__file__), "scanner_full.js")
V3_WORDS_S1734 = {"clinic": ("Clinic", "Clinic bill"), "pharmacy": ("Sanjeevni", "Sanjeevni bill"), "lab_purchase": ("NK Pathology", "NK Pathology bill"),
                  "other_doc": ("Other document", "Other document"), "owner_expense": ("Personal expense", "Personal expense")}

def _v3_set_s1734(key, default):
    try:
        return (setting_or(key, default) or default).strip().lower() == "on"
    except Exception:                                                # noqa: BLE001
        return False

def _is_shavez_s1749(u):
    """S1749: Shavez comes through the portal, and this app has no row of his name -- _sso_user hands him the one shared 'manager' row.
    So his name is read from the portal's own sign-in: a manager here whose portal name is shavez, or who has no portal sign-in at all
    (the shared manager login). Another named manager of the portal is not him."""
    if u["role"] != "manager":
        return False
    try:
        tok = request.cookies.get(_sso.COOKIE_NAME) if (_sso and _SSO_SECRET) else None
        data = _sso.verify_token(tok, _SSO_SECRET, current_epoch=_sso_epoch()) if tok else None
        name = ((data or {}).get("user") or "").strip().lower()
    except Exception:                                                # noqa: BLE001
        name = ""
    return (name or (u["username"] or "").strip().lower()) in ("shavez", "manager")

def _scan_v3_for(u):
    """S1734: does this login get the new scanner on the intake."""
    if not u or not os.path.exists(SCANNER_FULL_PATH):
        return False
    return (_v3_set_s1734("scan.v3", "off") or (u["role"] == "owner" and _v3_set_s1734("scan.v3_me", "off"))
            or (_is_shavez_s1749(u) and _v3_set_s1734("scan.v3_shavez", "off")))      # S1740; S1749

@app.route("/scan/full.js")
def scanner_full_js():
    """S1734: the new scanner, served as scanner_widget_js is."""
    if not os.path.exists(SCANNER_FULL_PATH):
        abort(404)
    resp = send_file(SCANNER_FULL_PATH, mimetype="application/javascript")
    resp.headers["Cache-Control"] = "no-cache"
    return resp
# ---- S1734 end ----------------------------------------------------------------------------------------------------------------------

def _name_stem(s, fallback):
    """ASCII-safe filename stem mirroring secure_filename, so the default shown
    to the user matches what the server will store."""
    out = []
    for ch in (s or "").strip():
        if (ch.isalnum() and ord(ch) < 128) or ch in "._-":
            out.append(ch)
        else:
            out.append("_")
    r = "".join(out).strip("._-")
    while "__" in r:
        r = r.replace("__", "_")
    return r or fallback

def _scan_config(entity, eid, ename, back, sensitive_default, name_base):
    fields = {"entity": entity, "entity_id": str(eid)}
    if sensitive_default:
        fields["sensitive"] = "1"
    return {
        "title": "Scan \u2192 " + ename,
        "uploadUrl": url_for("file_upload"),
        "fileField": "file",
        "uploadFields": fields,
        "nameBase": name_base,
        "backUrl": back,
        "allowIdCard": True,
        "allowBatch": True,
    }

@app.route("/scan/<entity>/<int:eid>")
@login_required
def scan_page(entity, eid):
    widget_url = url_for("scanner_widget_js") + "?v=" + str(_widget_version())
    if entity == "asset":
        a = asset_or_403(eid)
        cfg = _scan_config("asset", eid, a["name"], url_for("asset_view", aid=eid),
                           bool(a["hide_price"]), _name_stem(a["name"], "asset"))
        return page(SCAN_TPL, config=cfg, widget_url=widget_url)
    if entity == "staff":
        s = staff_or_403(eid)
        cfg = _scan_config("staff", eid, s["name"], url_for("staff_view", sid=eid),
                           False, _name_stem(s["name"], "staff"))
        return page(SCAN_TPL, config=cfg, widget_url=widget_url)
    if entity == "draft":
        cfg = _scan_config("draft", 0, "Drafts", url_for("drafts_list"), False, "Draft")
        return page(SCAN_TPL, config=cfg, widget_url=widget_url)
    abort(404)

# ---------------------------------------------------------------- admin (owner)
def _s550_admin():
    """S550 (D723): the Claude card's figures. None when the module is absent (the card is then not shown)."""
    if CLAUDE is None:
        return None
    try:
        db = get_db()
        CLAUDE.ensure(db)
        st = CLAUDE.state(db)
        words = {"on": "ON", "off": "OFF", "no key": "no key on the server yet"}.get(st) or ("STOPPED \u2014 " + st.split(":", 1)[-1])
        ok = db.execute("SELECT COUNT(*) FROM claude_reading WHERE ok=1").fetchone()[0]
        bad = db.execute("SELECT COUNT(*) FROM claude_reading WHERE ok=0").fetchone()[0]
        return {"on": st == "on", "key": CLAUDE.key_present(), "words": words, "today": CLAUDE.readings_today(db),
                "cap": CLAUDE.setting(db, "read.claude_daily_cap", CLAUDE.DAILY_CAP), "ok": ok, "failed": bad,
                "model": CLAUDE.setting(db, "read.claude_model", ""), "progress": CLAUDE.setting(db, "read.reread_progress", "")}
    except Exception:
        return None

@app.route("/admin", methods=["GET", "POST"])
@owner_required
def admin():
    db = get_db()
    if request.method == "POST":
        act = request.form.get("action")
        if act == "add_location" and request.form.get("name", "").strip():
            db.execute("INSERT OR IGNORE INTO locations(name,visibility) VALUES(?,?)",
                       (request.form["name"].strip(),
                        "owner_only" if request.form.get("owner_only") else "general"))
        elif act == "reset_pw":
            uid = request.form.get("uid", type=int)
            urow = db.execute("SELECT username FROM users WHERE id=?", (uid,)).fetchone()
            if request.form.get("gen"):
                new = secrets.token_urlsafe(9)          # strong, readable, ~12 chars
            else:
                new = request.form.get("new", "")
            if urow and len(new) >= 8:
                db.execute("UPDATE users SET password_hash=? WHERE id=?",
                           (generate_password_hash(new), uid))
                # passwords are stored ONE-WAY (hash); we reveal the value ONCE here
                # so you always know what you just set. It cannot be retrieved later.
                flash("Password for %s is now:  %s   \u2014 shown once, copy it now."
                      % (urow["username"], new))
            else:
                flash("Min 8 characters (or tick \u2018generate\u2019).")
        elif act == "rotate_token":
            db.execute("UPDATE settings SET value=? WHERE key='api_token'",
                       (secrets.token_urlsafe(24),))
            flash("API token rotated \u2014 update the WhatsApp cron with the new token.")
        elif act == "add_pick" and request.form.get("value", "").strip():
            _k = request.form.get("pl_kind")
            if _k in ("vendor", "provider", "bank", "card"):
                db.execute("INSERT OR IGNORE INTO pick_lists(kind,value,sort) VALUES(?,?,0)",
                           (_k, request.form["value"].strip()))
        elif act == "del_pick":
            db.execute("UPDATE pick_lists SET active=0 WHERE id=?",
                       (request.form.get("pid", type=int),))
        elif act == "set_scan_cv":                                                     # S523
            db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('scan.cv',?)",
                       ("on" if request.form.get("on") == "1" else "off",))
            flash("Smart outline (OpenCV) is now %s for the bill intake." % ("ON" if request.form.get("on") == "1" else "OFF"))
        elif act == "set_recent_s737":                                                 # S737 (D845 item 2)
            db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('recent.on',?)",
                       ("on" if request.form.get("on") == "1" else "off",))
            flash("Recent scans by scan date is now %s." % ("ON" if request.form.get("on") == "1" else "OFF"))
        elif act == "set_scan_lanes5":                                                 # S544 (D719)
            db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('scan.lanes5',?)",
                       ("on" if request.form.get("on") == "1" else "off",))
            flash("Reception's lane buttons on the bill intake are now %s." % ("ON" if request.form.get("on") == "1" else "OFF"))
        elif act == "set_read_claude":                                                 # S550 (D723)
            db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('read.claude',?)",
                       ("on" if request.form.get("on") == "1" else "off",))
            flash("Claude reading the scans is now %s." % ("ON" if request.form.get("on") == "1" else "OFF"))
        elif act == "set_read_sarvam":                                                 # S601 (D747): the owner's word on Sarvam
            db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('read.sarvam',?)",
                       ("on" if request.form.get("on") == "1" else "off",))
            flash("Sarvam reading the scans is now %s." % ("ON" if request.form.get("on") == "1" else "OFF"))
        elif act == "set_palette":
            _p = request.form.get("palette", "")
            if _p in PALETTES:
                db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('palette',?)", (_p,))
        db.commit()
        return redirect(url_for("admin"))
    users = db.execute("SELECT id,username,display_name,role FROM users").fetchall()
    locs = db.execute("SELECT * FROM locations").fetchall()
    return page("""<h2>Admin</h2>
<div class=card><h4>Screen background</h4>
<p class=muted>A comfortable, low-glare background. Applies to everyone; takes effect on the next page load.</p>
<form method=post><input type=hidden name=action value=set_palette>
{% for k,meta in palettes.items() %}<label style="display:inline-flex;align-items:center;gap:6px;margin-right:16px;margin-top:0">
<input type=radio name=palette value="{{k}}" style="width:auto" {{'checked' if k==cur_palette}}>
<span style="display:inline-block;width:16px;height:16px;border:1px solid #cfd8e3;border-radius:3px;background:{{meta[1]}}"></span> {{meta[0]}}</label>{% endfor %}
<br><button class="btn small">Apply</button></form></div>
<div class=card><h4>Scanner \u2014 smart outline (OpenCV)</h4>
<p class=muted>On the bill intake only. When ON, a phone that can carry it downloads the library once (3.4 MB), shows the paper\u2019s outline live on the camera, keeps the full camera resolution and offers <b>Adjust</b> on every page. A phone that cannot keeps today\u2019s scanner by itself. The other scan screens are untouched.</p>
<p>Now: <b>{{'ON' if scan_cv else 'OFF'}}</b>{% if not opencv_present %} <span class=muted>(library file not on the server \u2014 stays off)</span>{% endif %}</p>
<form method=post><input type=hidden name=action value=set_scan_cv><input type=hidden name=on value="{{'0' if scan_cv else '1'}}">
<button class="btn small">{{'Switch OFF' if scan_cv else 'Switch ON'}}</button></form></div>
<div class=card id=s737switch><h4>Recent scans by scan date</h4>
<p class=muted>When ON, your home page and Shavez\u2019s show <b>Recent scans</b> \u2014 newest scan first, by the day it was scanned \u2014 and All papers lists the newest scan first with a <b>Scanned</b> and a <b>Where it sits</b> column (Bill date order one tap away). Shavez never sees a Personal paper. When OFF, both pages are as before.</p>
<p>Now: <b>{{'ON' if recent737 else 'OFF'}}</b></p>
<form method=post><input type=hidden name=action value=set_recent_s737><input type=hidden name=on value="{{'0' if recent737 else '1'}}">
<button class="btn small">{{'Switch OFF' if recent737 else 'Switch ON'}}</button></form></div>
<div class=card><h4>Bill intake \u2014 reception's lane buttons</h4>
<p class=muted>When ON, reception sees four big buttons (Clinic \u00b7 Pharmacy \u00b7 NK Pathology \u00b7 Other document) and the Challan button; Personal expense is offered to you and Shavez only, with Dr MK / Dr Bhawna. When OFF, the intake is as before.</p>
<p>Now: <b>{{'ON' if lanes5 else 'OFF'}}</b></p>
<form method=post><input type=hidden name=action value=set_scan_lanes5><input type=hidden name=on value="{{'0' if lanes5 else '1'}}">
<button class="btn small">{{'Switch OFF' if lanes5 else 'Switch ON'}}</button></form></div>
{% if claude %}<div class=card id=claude-reads><h4>Reading the scans \u2014 Claude</h4>
<p class=muted>When ON, Claude reads every new scan first — printed bills, handwriting, estimate slips and challans, the pharmacy's papers too — and fills only what is empty. A paper it cannot read is tried again three times over two hours; one still unread is counted here. The key is kept on the server only. It stops by itself if the key is refused or the credit runs out.</p>
<p>Now: <b>{{claude.words}}</b> \u00b7 read today {{claude.today}} (limit {{claude.cap}}) \u00b7 read so far {{claude.ok}}{% if claude.failed %} \u00b7 could not read {{claude.failed}}{% endif %}{% if claude.model %} \u00b7 {{claude.model}}{% endif %}</p>
{% if claude.progress %}<p class=muted>The older scans: {{claude.progress}}</p>{% endif %}
{% if claude.key %}<form method=post><input type=hidden name=action value=set_read_claude><input type=hidden name=on value="{{'0' if claude.on else '1'}}">
<button class="btn small">{{'Switch OFF' if claude.on else 'Switch ON'}}</button></form>{% endif %}</div>{% endif %}
{% if sarvam %}<div class=card id=sarvam-reads><h4>Reading the scans — Sarvam</h4>
<p class=muted>Kept as the fall-back reader, switched by you. When OFF, only Claude reads.</p>
<p>Now: <b>{{sarvam.words}}</b></p>
{% if sarvam.key %}<form method=post><input type=hidden name=action value=set_read_sarvam><input type=hidden name=on value="{{'0' if sarvam.on else '1'}}">
<button class="btn small">{{'Switch OFF' if sarvam.on else 'Switch ON'}}</button></form>{% endif %}</div>{% endif %}
<div class=card><h4>Locations</h4>
{% for l in locs %}<div>{{l['name']}} <span class=muted>{{l['visibility']}}</span></div>{% endfor %}
<form method=post><input type=hidden name=action value=add_location>
<input name=name placeholder="new location" style="max-width:220px">
<label><input type=checkbox name=owner_only style="width:auto"> owner-only</label>
<button class="btn small">Add</button></form></div>
<div class=card><h4>Users</h4>
{% for u in users %}<form method=post style="margin-bottom:6px">
<input type=hidden name=action value=reset_pw><input type=hidden name=uid value={{u['id']}}>
<b>{{u['display_name']}}</b> <span class=muted>{{u['username']}} / {{u['role']}}</span>
<input type=password name=new placeholder="new password" style="max-width:180px">
<label style="display:inline"><input type=checkbox name=gen style="width:auto"> generate strong</label>
<button class="btn small">Set &amp; reveal</button></form>{% endfor %}
<p class=muted>Passwords are stored one-way (hashed) \u2014 they cannot be read back.
The value you set is shown once here, so you always control every login. Forgot one? Set a new one.</p></div>
<div class=card><h4>WhatsApp integration</h4>
<p class=muted>Cron endpoint (JSON of amber/red items). The token is a secret \u2014 kept hidden below so it is not on screen by default.</p>
<details><summary class=muted style="cursor:pointer">Show API token</summary>
<p><code>/api/due?token={{token}}</code></p></details>
<form method=post style="margin-top:6px"><input type=hidden name=action value=rotate_token>
<button class="btn small danger" onclick="return confirm('Rotate the API token? The current WhatsApp cron stops working until you update it with the new token.')">Rotate token</button></form></div>
<div class=card><h4>Document text (OCR)</h4>
<table><tr><th>Status</th><th>Documents</th></tr>
{% for st,n in ocr %}<tr><td>{{st}}</td><td>{{n}}</td></tr>{% endfor %}</table>
<p class=muted>v1.2.0 stores the column and searches it; the Sarvam worker arrives in v1.2.1.
Until then every document reads <code>skipped</code> or <code>pending</code> and nothing else is affected.</p></div>
<div class=card><h4>Managed lists (form dropdowns)</h4>
<p class=muted>Vendors, service providers, banks and cards offered in the asset form. Add here, or type a new one while filling the form and it is remembered.</p>
{% for k,label in [('vendor','Vendors'),('provider','Providers'),('bank','Banks'),('card','Cards')] %}
<div style="margin-bottom:8px"><b>{{label}}:</b>
{% for p in picks[k] %}<span style="display:inline-block;background:#e8edf7;border-radius:9px;padding:1px 4px 1px 8px;margin:2px">{{p['value']}}
<form method=post style="display:inline"><input type=hidden name=action value=del_pick><input type=hidden name=pid value={{p['id']}}><button class="btn small danger" style="padding:0 6px;margin-left:2px" onclick="return confirm('Remove {{p['value']}} from {{label}}?')">×</button></form></span>{% endfor %}
<form method=post style="margin-top:4px"><input type=hidden name=action value=add_pick><input type=hidden name=pl_kind value={{k}}>
<input name=value placeholder="add…" style="max-width:170px"><button class="btn small">Add</button></form></div>{% endfor %}</div>
<div class=card><h4>Drafts</h4><p><b>{{ndrafts}}</b> scanned document(s) waiting to be filed.
<a class="btn small" href="{{url_for('drafts_list')}}">Open drafts</a></p>
<p class=muted>Drafts never expire and are never auto-deleted.</p></div>
<div class=card id=s559staff><h4>Staff</h4><p>Staff records and their documents. <a class="btn small" href="{{url_for('staff_list')}}">Open staff</a></p></div>""",
        users=users, locs=locs, token=setting("api_token"),
        ocr=db.execute("SELECT ocr_status, COUNT(*) FROM attachments GROUP BY ocr_status").fetchall(),
        ndrafts=db.execute("SELECT COUNT(*) FROM drafts").fetchone()[0],
        picks={_k: db.execute("SELECT id,value FROM pick_lists WHERE kind=? AND active=1 ORDER BY sort,value", (_k,)).fetchall() for _k in ('vendor','provider','bank','card')},
        palettes=PALETTES, cur_palette=setting_or("palette", DEFAULT_PALETTE),
        scan_cv=_scan_cv_on(), opencv_present=os.path.exists(OPENCV_JS_PATH), lanes5=_lanes5_on(), recent737=_s737_on(),          # S544                     # S523
        claude=_s550_admin(),                                                                                 # S550 (D723)
        sarvam=_s601_sarvam_card())                                                                           # S601 (D747)

# ---------------------------------------------------------------- API for WhatsApp stack
@app.route("/api/due")
def api_due():
    db_ = sqlite3.connect(DB_PATH); db_.row_factory = sqlite3.Row
    tok = db_.execute("SELECT value FROM settings WHERE key='api_token'").fetchone()["value"]
    if request.args.get("token") != tok:
        db_.close(); abort(403)
    rows = db_.execute("""
      SELECT e.label, e.due_date, e.threshold_days, a.name entity_name, 'asset' kind
        FROM expiries e JOIN assets a ON e.entity='asset' AND a.id=e.entity_id WHERE e.resolved=0
      UNION ALL
      SELECT e.label, e.due_date, e.threshold_days, s.name, 'staff'
        FROM expiries e JOIN staff s ON e.entity='staff' AND s.id=e.entity_id WHERE e.resolved=0
      ORDER BY due_date""").fetchall()
    db_.close()
    out = []
    for r in rows:
        state, days = due_state(r["due_date"], r["threshold_days"])
        if state:
            out.append(dict(item=r["entity_name"], kind=r["kind"], what=r["label"],
                            due=r["due_date"], state=state, days=days))
    return jsonify(out)

# ---------------------------------------------------------------- S222 SCANAPP PREFIX
# The portal PWA has scope "/" on followup.dr-manoj.in, so a tile pointing at
# another host drops the staff member out of the app window. This app's routes
# are flat at the root, so one LiteSpeed context cannot reach them the way
# S200's /register context reached the staff register. The app learns the
# prefix instead.
#
# WITH the prefix   -> strip it, record it in SCRIPT_NAME, and Flask's url_for,
#                      redirects and template links all come back prefixed.
# WITHOUT it        -> untouched. assets.dr-manoj.in keeps working exactly as
#                      it does today; nothing moves and no port changes.
SCANAPP_PREFIX = (os.environ.get("SCANAPP_PREFIX", "/scanapp") or "").rstrip("/")


class _ScanappPrefix(object):
    """Serve the same app at the root AND under a prefix. WSGI-level, so it
    cannot change authorisation: it edits PATH_INFO and SCRIPT_NAME and hands
    the request on. login_required and the A-D21 allow-list are unaffected."""

    def __init__(self, wsgi, prefix):
        self.wsgi = wsgi
        self.prefix = prefix

    def __call__(self, environ, start_response):
        p = environ.get("PATH_INFO", "") or ""
        if self.prefix and (p == self.prefix or p.startswith(self.prefix + "/")):
            environ["SCRIPT_NAME"] = (environ.get("SCRIPT_NAME", "") or "") + self.prefix
            environ["PATH_INFO"] = p[len(self.prefix):] or "/"
        return self.wsgi(environ, start_response)


if SCANAPP_PREFIX:
    app.wsgi_app = _ScanappPrefix(app.wsgi_app, SCANAPP_PREFIX)


@app.route("/healthz")
def healthz_s222():
    """So the vhost installer can refuse to wire a dead backend. Says one word."""
    return "ok", 200, {"Content-Type": "text/plain"}


# --- S464_CLINIC_PAPERS begin -- D664: clinic consumables by group, the papers to sort (owner, 03-Oct-2026) ---
# Guarded: if clinic_papers.py is absent or cannot load, this app runs exactly as before -- its two links on the
# Purchases page and its line on the bill page are behind 'is defined'.
try:
    _d664_here = os.path.dirname(os.path.abspath(__file__))
    if _d664_here not in _sys.path:
        _sys.path.insert(0, _d664_here)
    import clinic_papers as _clinic_papers
    _clinic_papers.init(_sys.modules[__name__])
except Exception as _ex_d664:                                  # noqa: BLE001
    print("clinic_papers NOT mounted: %s" % _ex_d664, file=_sys.stderr)
# --- S464_CLINIC_PAPERS end ---


# --- S551_SORTING_DESK begin -- D722: the sorting desk, Bills awaited by supplier, the implant ledger, The month (14-Oct-2026) ---
# Guarded: if sorting_desk.py is absent or cannot load, this app runs exactly as before -- its links are behind 'is defined'.
try:
    import sorting_desk as _sorting_desk
    _sorting_desk.init(_sys.modules[__name__])
except Exception as _ex_s551:                                  # noqa: BLE001
    print("sorting_desk NOT mounted: %s" % _ex_s551, file=_sys.stderr)
# --- S551_SORTING_DESK end ---


# --- S557_MACHINE_PAGES begin -- D719: the machine pages -- parts, cover history, spends, each with its paper (14-Oct-2026) ---
# Guarded: if asset_machine.py is absent or cannot load, this app runs exactly as before -- the hooks below give nothing.
LANES_SHORT_S557 = {_k: ((LANE_WORD.get(_k) or _v[0]),) + tuple(_v[1:]) for _k, _v in LANES.items()}      # S557 B1
_S557_SHORT_EPS = frozenset(("bill_view", "lanes_admin", "d664_papers", "d664_paper", "d664_challans", "d664_join", "d664_month"))


def _s557_short_lanes(u):
    """S557 B1: the owner's and managers' pages name a lane in one word (S555's LANE_WORD, the one helper); reception's
    pages -- the intake, the slip, its own list and bill view -- never change."""
    try:
        return bool(u) and u["role"] in ("owner", "manager") and request.endpoint in _S557_SHORT_EPS
    except Exception:                                            # noqa: BLE001
        return False


def _s557_mod():
    _m = _sys.modules.get("asset_machine")
    return _m if (_m is not None and getattr(_m, "MOUNTED", False)) else None


def _s557_machine(a):
    """The machine page's hook: (top, folds); nothing when the module is not mounted or the page is not for this person."""
    try:
        _m = _s557_mod()
        return _m.sections(a) if _m else (Markup(""), Markup(""))
    except Exception as _ex:                                     # noqa: BLE001
        print("asset_machine sections: %s" % _ex, file=_sys.stderr)
        return (Markup(""), Markup(""))


def _s557_paper_line(b):
    try:
        _m = _s557_mod()
        return _m.paper_line(b) if _m else Markup("")
    except Exception as _ex:                                     # noqa: BLE001
        print("asset_machine paper line: %s" % _ex, file=_sys.stderr)
        return Markup("")


def _s557_heal(db):
    try:
        _m = _s557_mod()
        if _m:
            _m.heal(db)
    except Exception as _ex:                                     # noqa: BLE001
        try:
            db.rollback()
        except Exception:                                        # noqa: BLE001
            pass
        print("asset_machine heal: %s" % _ex, file=_sys.stderr)


try:
    import asset_machine as _asset_machine
    _asset_machine.init(_sys.modules[__name__])
except Exception as _ex_s557:                                  # noqa: BLE001
    print("asset_machine NOT mounted: %s" % _ex_s557, file=_sys.stderr)
# --- S557_MACHINE_PAGES end ---


# --- S559_ONE_ROAD begin -- D646: one easy road through the scan app -- one menu, the home card, every paper row to the desk (14-Oct-2026) ---
# Plain helpers, no new module. The owner and the managers get ONE bar (the scan app's pages through page(), the desk's four
# pages through the Jinja global s559_bar); reception never calls any of it -- its header, intake and slip stay byte for byte.
ROAD_S559 = "S559"
_S559_BAR_CSS = (".s559h{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:4px 16px;background:#3a5a78;"
                 "color:#fff;padding:10px 18px;box-shadow:0 1px 4px rgba(20,40,70,.18);flex:none;box-sizing:border-box;"
                 "font-family:-apple-system,BlinkMacSystemFont,\"Segoe UI\",Roboto,Helvetica,Arial,sans-serif;font-size:14px;line-height:1.45}"
                 ".s559h a{color:#dbe7f2;text-decoration:none;margin:0}.s559h a:hover{color:#fff}"
                 ".s559h .s559t{color:#fff;font-weight:700;font-size:16px;white-space:nowrap}"
                 ".s559h .s559v{color:#9fb3d9;font-size:12px;font-weight:400}"
                 ".s559h nav{display:flex;flex-wrap:wrap;align-items:center;gap:2px 14px}"
                 ".s559h nav a{white-space:nowrap}.s559h nav a.on{color:#fff;font-weight:700}")
_S559_BAR_TPL = ("<style>{{css}}</style><div class=s559h id=s559bar role=navigation>"
                 "<a class=s559t href=\"{{url_for('dashboard')}}\"><b>\U0001F5C2 Scan app &amp; assets</b> <span class=s559v>v{{version}}</span></a>"
                 "<nav>{% for ep_, label, href in items %}<a href=\"{{href}}\" data-s559=\"{{ep_}}\"{% if ep_==ep %} class=on aria-current=page{% endif %}>{{label}}</a>{% endfor %}</nav></div>")
_S559_HOME_TPL = ("<div class=card id=s559home style=\"display:flex;flex-direction:column;gap:6px;border-color:#9db8d4\">"
                  "{% if n %}<div style=\"font-size:20px;font-weight:700;color:#2c4258\" id=s559n>{{n}} paper{{'' if n==1 else 's'}} waiting</div>"
                  "{% else %}<div style=\"font-size:18px;font-weight:600;color:#2c4258\" id=s559n>No paper waiting.</div>{% endif %}"
                  "<div><a class=btn id=s559open href=\"{{url_for('s551_desk')}}\" style=\"font-size:18px;font-weight:700;padding:13px 26px\">Open the sorting desk</a></div>"
                  "<div style=\"font-size:14px;color:#5a6b7b\"><a href=\"{{url_for('s551_awaited')}}\">Bills awaited {{aw}}</a> · "
                  "<a href=\"{{url_for('s551_implants')}}\">Implant ledger</a> · <a href=\"{{url_for('s551_month')}}\">The month</a></div></div>")


def _s559_desk_mod():
    """The sorting desk's module, when it is mounted (its routes are on the app); else None -- every helper then gives the old page."""
    _m = _sys.modules.get("sorting_desk")
    return _m if (_m is not None and getattr(_m, "AR", None) is not None and "s551_desk" in app.view_functions) else None


def _s559_role(u):
    try:
        return (u["role"] or "") if u else ""
    except (IndexError, KeyError, TypeError):
        return ""


def _s559_desk_open(u):
    """May this person use the desk now? The owner always; a manager while desk.on is on (the desk's own switch)."""
    sd = _s559_desk_mod()
    r = _s559_role(u)
    if sd is None or r not in ("owner", "manager"):
        return False
    if r == "owner":
        return True
    try:
        return bool(sd.desk_on(get_db()))
    except Exception:                                             # noqa: BLE001
        return False


def _s559_desk_n(u):
    """The desk's own count: len() of sorting_desk.waiting -- the very function the desk lists with (never a second count).
    None when the desk is not this person's to open."""
    if not _s559_desk_open(u):
        return None
    try:
        return len(_s559_desk_mod().waiting(get_db(), _s559_role(u) == "owner"))
    except Exception as _ex:                                      # noqa: BLE001
        print("S559 desk count: %s" % _ex, file=_sys.stderr)
        return None


def _s559_awaited_n(u):
    """Bills awaited's count: the challans waiting for their bill that this person may see (sorting_desk.awaiting_challans)."""
    sd = _s559_desk_mod()
    r = _s559_role(u)
    if sd is None or r not in ("owner", "manager"):
        return None
    try:
        return len(sd.awaited_open(get_db(), r == "owner") if hasattr(sd, "awaited_open") else sd.awaiting_challans(get_db(), r == "owner"))   # S566 item 4
    except Exception:                                             # noqa: BLE001
        return None


def _s559_items(u):
    """The bar's items, in the owner's order: Sorting desk (N) . The month . Bills awaited (N) . Implant ledger . Machines .
    Renewals . All papers . Vendors . Admin . account . Logout. Sorting desk only while the desk is his to open; the four desk
    items only while the desk is mounted; Admin for the owner. Drafts and Staff are not in it (Assets and Admin reach them)."""
    r = _s559_role(u)
    if r not in ("owner", "manager"):
        return []
    out = []
    if _s559_desk_mod() is not None:
        n = _s559_desk_n(u)
        if n is not None:
            out.append(("s551_desk", "Sorting desk (%d)" % n, url_for("s551_desk")))
        out.append(("s551_month", "The month", url_for("s551_month")))
        aw = _s559_awaited_n(u)
        out.append(("s551_awaited", "Bills awaited" + ((" (%d)" % aw) if aw is not None else ""), url_for("s551_awaited")))
        out.append(("s551_implants", "Implant ledger", url_for("s551_implants")))
        out += _s568_menu(r)                                           # S568: nothing when stationery.py is not mounted
        out += _s634_menu(r)                                           # S634: nothing when procroom.py is not mounted
    out += [("assets_list", "Machines", url_for("assets_list"))] + _s571_menu(r) + _s1059_menu(r) + [("renewals", "Renewals", url_for("renewals")),      # S571; S1059
            ("bills_list", "All papers", url_for("bills_list")), ("vendors_list", "Vendors", url_for("vendors_list"))]
    if r == "owner":
        out.append(("admin", "Admin", url_for("admin")))
    out.append(("account", u["display_name"] or u["username"], url_for("account")))
    out.append(("logout", "Logout", url_for("logout")))
    return out


def _s559_bar(u=None):
    """THE one helper that builds the bar (S559 item 1) -- for every owner / manager page of the scan app and for the desk's
    pages. Markup('') for anyone else, and on any error (the page then shows its old header: never a broken page)."""
    try:
        u = current_user() if u is None else u
        items = _s559_items(u)
        if not items:
            return Markup("")
        here = request.endpoint
        if here == "dashboard":
            here = ""
        return Markup(render_template_string(_S559_BAR_TPL, items=items, ep=here, version=APP_VERSION, css=Markup(_S559_BAR_CSS)))
    except Exception as _ex:                                      # noqa: BLE001
        print("S559 bar: %s" % _ex, file=_sys.stderr)
        return Markup("")


def _s559_home(u):
    """S559 item 2: the home page's first card -- the desk's waiting count and its door; '' when the desk is not his to open."""
    try:
        n = _s559_desk_n(u)
        if n is None:
            return Markup("")
        aw = _s559_awaited_n(u)
        return Markup(render_template_string(_S559_HOME_TPL, n=n, aw=(aw if aw is not None else "")))
    except Exception as _ex:                                      # noqa: BLE001
        print("S559 home card: %s" % _ex, file=_sys.stderr)
        return Markup("")


def _s559_user():
    try:
        return g.user
    except Exception:                                             # noqa: BLE001
        return current_user()


def _s559_lane_of(row):
    try:
        return row["lane"] or KIND_LANE.get(row["kind"], "clinic")
    except (IndexError, KeyError):
        return "clinic"


def _s559_paper_href(b):
    """S559 item 4: where a paper's row leads. A non-pharmacy paper: the sorting desk opened on it (/desk?open=<id>), when the
    desk is this person's to use. A pharmacy paper (the desk never shows one), or the desk not his: the old bill page.
    b: a bills row, or a paper's id."""
    try:
        if isinstance(b, (int, str)):
            bid = int(b)
            row = get_db().execute("SELECT id, lane, kind FROM bills WHERE id=?", (bid,)).fetchone()
        else:
            row = b
            bid = int(row["id"])
        if row is not None and _s559_lane_of(row) != "pharmacy" and _s559_desk_open(_s559_user()):
            return url_for("s551_desk", open=bid)
        return url_for("bill_view", bid=bid)
    except Exception as _ex:                                      # noqa: BLE001
        print("S559 paper link: %s" % _ex, file=_sys.stderr)
        try:
            return url_for("bill_view", bid=int(b if isinstance(b, (int, str)) else b["id"]))
        except Exception:                                         # noqa: BLE001
            return "#"


def _s559_desk_href(b):
    """S559 item 5: the old bill page's "Open on the sorting desk" -- a non-pharmacy paper, the desk his to use; else ''."""
    try:
        if _s559_lane_of(b) == "pharmacy" or not _s559_desk_open(_s559_user()):
            return ""
        return url_for("s551_desk", open=b["id"])
    except Exception:                                             # noqa: BLE001
        return ""


def _s559_pm(a):
    """S559 item 9: the service form's "Preventive maintenance is covered under the AMC" -- only under a live AMC / CMC: the
    machine's cover history (asset_machine.live_amc) when it holds a cover; with none there, the old record's AMC / CMC."""
    try:
        _m = _s557_mod()
        if _m is not None and hasattr(_m, "live_amc"):
            v = _m.live_amc(get_db(), a)
            if v is not None:
                return bool(v)
    except Exception as _ex:                                      # noqa: BLE001
        print("S559 pm: %s" % _ex, file=_sys.stderr)
    try:
        if (a["contract_type"] or "").strip() not in ("AMC", "CMC"):
            return False
    except (IndexError, KeyError):
        return False
    try:                                                          # S563 (S559-K1-N6(i)): its own renewal date past -> lapsed
        _m = _s557_mod()
        if _m is not None and hasattr(_m, "old_renewal"):
            _rn = _m.old_renewal(get_db(), a)
            if _rn is not None and _rn < _m._today():
                return False
    except Exception as _ex:                                      # noqa: BLE001
        print("S563 pm: %s" % _ex, file=_sys.stderr)
    return True


def _s559_kind(label, contract_type=None):
    """S559 item 9: Renewals' Kind -- the reminder's own kind, read from its label (the one place it is decided):
    Warranty / AMC / CMC / Licence / Insurance / Other. The asset form's "Contract renewal" takes the machine's contract type."""
    l = (label or "").strip().lower()
    ct = (contract_type or "").strip().lower()
    if l.startswith("warranty") or l.startswith("part warranty"):
        return "Warranty"
    if l.startswith("amc"):
        return "AMC"
    if l.startswith("cmc"):
        return "CMC"
    if l.startswith("insurance"):
        return "Insurance"
    if "licence" in l or "license" in l:
        return "Licence"
    if l.startswith("contract renewal"):
        return {"amc": "AMC", "cmc": "CMC", "warranty only": "Warranty"}.get(ct, "Other")
    return "Other"


def _s559_zone_once(opts, f_zone):
    """S559 item 9: the Assets page's Zone filter -- one option per zone name (each entity has its own "Unassigned"); choosing
    it takes every zone of that name among the options. Returns (the options once, the zone ids to filter on, the chosen id)."""
    first, ids, once = {}, {}, []
    for z in opts:
        k = (z["name"] or "").strip().lower()
        ids.setdefault(k, []).append(z["id"])
        if k not in first:
            first[k] = z["id"]
            once.append(z)
    pick = next((z for z in opts if f_zone and z["id"] == f_zone), None)
    if pick is None:
        return once, [], None
    k = (pick["name"] or "").strip().lower()
    return once, ids[k], first[k]


def _s559_dmy(s):
    """dd-mm-yyyy -- the desk's own helper (sorting_desk._dmy) when it is there; the same rule otherwise. Storage unchanged."""
    _m = _sys.modules.get("sorting_desk")
    if _m is not None and hasattr(_m, "_dmy"):
        return _m._dmy(s)
    try:
        return datetime.date.fromisoformat(str(s)[:10]).strftime("%d-%m-%Y")
    except Exception:                                             # noqa: BLE001
        return s or ""


app.jinja_env.filters["s559_dmy"] = _s559_dmy
app.jinja_env.globals.update(s559_bar=_s559_bar, s559_href=_s559_paper_href, s559_kind=_s559_kind)
# --- S559_ONE_ROAD end ---


# --- S560_RECEIPTS_STATEMENTS begin -- D728: a receipt and a statement are papers, never spend; one payment record (14-Oct-2026) ---
# The old bill page's "Paid dd-mm-yyyy . Rs . mode . ref" line (the receipt's scan one tap away) and All papers' small "Paid"
# mark. The rule lives in sorting_desk (paid_state / paid_map); without the desk mounted both show nothing (the old page).
RECEIPTS_S560 = "S560"
TIDY_S563 = "S563"             # S563_SCANAPP_TIDY: the owner's Delete voids the payment a paper proves; an old AMC's renewal date
from markupsafe import escape as _s560_esc


def _s560_sd():
    _m = _sys.modules.get("sorting_desk")
    return _m if (_m is not None and getattr(_m, "AR", None) is not None and hasattr(_m, "paid_state")) else None


def _s560_paid(b):
    """S560 item 5: the old bill page's paid line(s) under Total ('' when unpaid, or on any error)."""
    try:
        if (b["kind"] or "") == "Pharmacy expense":                  # S568 (R1 B1): the preset's words, on its own page
            return _s568_paid_line(b)
        sd = _s560_sd()
        if sd is None or (b["lane"] or "") == "pharmacy":
            return Markup("")
        st = sd.paid_state(get_db(), b)
        out = []
        if st.get("of"):
            out.append(_s560_esc(st["of"]))
        for ln in (st["lines"] if st.get("state") else []):
            t = _s560_esc(ln["text"])
            if ln.get("proof_stamp"):
                t += Markup(" · ") + (Markup('<a href="%s" target=_blank>%s scan</a>') % (ln["file"], ln["proof_stamp"]) if ln.get("file")
                                      else _s560_esc(ln["proof_stamp"]))
            out.append(t)
        if st.get("state") == "part":
            out.insert(0, Markup("<b>%s</b>") % st["word"])
        if not out:
            return Markup("")
        return Markup('<br><span id=s560paid style="color:#2b6e4f">') + Markup("<br>").join(out) + Markup("</span>")
    except Exception as _ex:                                      # noqa: BLE001
        print("S560 paid line: %s" % _ex, file=_sys.stderr)
        return Markup("")


def _s560_mark(b):
    """S560 item 5: All papers' small mark -- 'Paid' / 'Part-paid' (one read of the payments per page, kept on g)."""
    try:
        sd = _s560_sd()
        if sd is None:
            return Markup("")
        pm = getattr(g, "_s560_pm", None)
        if pm is None:
            pm = g._s560_pm = sd.paid_map(get_db())
        s = sd.state_from_map(pm, b)
        if s == "paid":
            return Markup(' <span class="badge green" id=s560mark title="paid">Paid</span>')
        if s == "part":
            return Markup(' <span class="badge amber" id=s560mark title="part-paid">Part-paid</span>')
        return Markup("")
    except Exception as _ex:                                      # noqa: BLE001
        print("S560 paid mark: %s" % _ex, file=_sys.stderr)
        return Markup("")


app.jinja_env.globals.update(s560_paid=_s560_paid, s560_mark=_s560_mark)
# --- S560_RECEIPTS_STATEMENTS end ---


# --- S566_SCANAPP_LAST_FIXES begin -- a date never stored half-read; 'None' never shown as a contract (16-Oct-2026) ---
LAST_S566 = "S566"
S566_DATE_LINE = "The bill date '%s' is not a full date — type it as dd-mm-yyyy (or leave it empty). Nothing was saved."


def _s566_full_date(s):
    """S566 item 5: _norm_date's answer only when it is a real yyyy-mm-dd; else None (the field is left empty)."""
    v = _norm_date(s)
    if not v or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(v)):
        return None
    try:
        datetime.date.fromisoformat(v)
    except ValueError:
        return None
    return v


def _s566_typed_date(s):
    """S566 item 5: a person's typed bill date -- None when empty, the yyyy-mm-dd when it reads in full, False (refuse)."""
    if s is None or not str(s).strip():
        return None
    v = _s566_full_date(s)
    return v if v else False


def _s566_pharm(b):
    """S566 item 5: the pharmacy lane (its fill is the Sanjeevni side's, unchanged byte for byte)."""
    try:
        return (b["lane"] or KIND_LANE.get(b["kind"], "clinic")) == "pharmacy"
    except Exception:                                                # noqa: BLE001
        return False


def _s566_bad_date(s):
    """S566 item 5: a stored bill date that is not yyyy-mm-dd (shown as written, with the misread flag)."""
    s = (s or "").strip() if isinstance(s, str) else s
    if not s:
        return False
    return _s566_full_date(s) != s


def _s566_contract(v):
    """S566 item 7: the stored word 'None' (the column's default and the form's first choice) or an empty value -> blank;
    the same test as asset_machine._old_record. Stored values unchanged."""
    v = (v or "").strip() if isinstance(v, str) else ("" if v is None else str(v))
    return "" if v in ("", "None") else v


app.jinja_env.filters["s566_contract"] = _s566_contract
app.jinja_env.globals.update(s566_bad_date=_s566_bad_date)
# --- S566_SCANAPP_LAST_FIXES end ---


# --- S568_STATIONERY_STOCK begin -- D730: the stationery list and its stock (stationery.py); Add a paper from a file (16-Oct-2026) ---
# Guarded: if stationery.py is absent or cannot load, this app runs exactly as before -- the menu item and the desk's panel give nothing.
STOCK_S568 = "S568"


def _s568_menu(role):
    """The one menu's stationery item (stationery.menu_items): the owner's Stationery; a manager's Stationery diya, switch ON."""
    try:
        _m = _sys.modules.get("stationery")
        if _m is not None and getattr(_m, "MOUNTED", False):
            return list(_m.menu_items(role))
    except Exception as _ex:                                      # noqa: BLE001
        print("S568 menu: %s" % _ex, file=_sys.stderr)
    return []


def _s568_paid_line(b):
    """R1 B1: a Sanjeevni pharmacy expense (the Aumni preset) is paid by Dr MK's card -- said on its own bill page, with the day
    and amount kept on the paper (bills.paid_on / paid_amount). No card number is ever kept."""
    try:
        bits = "paid by Dr MK's card"
        if b["paid_on"]:
            bits = "Paid %s · ₹%s · %s" % (_s559_dmy(b["paid_on"]), _inr(b["paid_amount"]) if b["paid_amount"] is not None else "—", bits)
        return Markup('<br><span id=s568card style="color:#2b6e4f">') + _s560_esc("Sanjeevni pharmacy expense — " + bits) + Markup("</span>")
    except Exception as _ex:                                      # noqa: BLE001
        print("S568 paid line: %s" % _ex, file=_sys.stderr)
        return Markup("")


try:
    import stationery as _stationery
    _stationery.init(_sys.modules[__name__])
except Exception as _ex_s568:                                  # noqa: BLE001
    print("stationery NOT mounted: %s" % _ex_s568, file=_sys.stderr)
# --- S568_STATIONERY_STOCK end ---


# --- S571_BATTERIES begin -- D730 (1): battery places, their history, reminders on Renewals (batteries.py) (16-Oct-2026) ---
# Guarded: if batteries.py is absent or cannot load, this app runs exactly as before -- the menu item, the Renewals card and the desk's
# offer give nothing.
BATTERY_S571 = "S571"


def _s571_menu(role):
    """The one menu's Batteries item (batteries.menu_items): the owner; a manager while batteries.on is ON."""
    try:
        _m = _sys.modules.get("batteries")
        if _m is not None and getattr(_m, "MOUNTED", False):
            return list(_m.menu_items(role))
    except Exception as _ex:                                      # noqa: BLE001
        print("S571 menu: %s" % _ex, file=_sys.stderr)
    return []


try:
    import batteries as _batteries
    _batteries.init(_sys.modules[__name__])
except Exception as _ex_s571:                                  # noqa: BLE001
    print("batteries NOT mounted: %s" % _ex_s571, file=_sys.stderr)
# --- S571_BATTERIES end ---


# --- S601_PHARMACY_BILLS_READ_BY_CLAUDE begin -- D747 (19-Oct-2026): Claude fills the pharmacy bills; Sarvam behind the owner's setting ---
# The owner (15:41 IST 19-Oct): "Start Claude to read the pharmacy bills. Keep Sarvam switched off in settings so that the code is made
# once." Nothing of Sarvam's code is deleted: _sarvam_on() now also asks _sarvam_setting(); the admin page's Sarvam card switches it.
# The pharmacy "beside" read (a second paid reading nothing used) is retired: _s550_claude fills a pharmacy paper like the clinic lanes.
# A paper Claude could not read is tried again by the app itself, three times over two hours (_s601_retry); a paper read as empty, an
# excluded paper, a stopped reader: never. Which reader filled a paper: the `filled` audit row in _bg_extract (one fact, one place).
import threading

_S601_TRIES = {}                 # {bill id: retries timed} -- per gunicorn worker (-w 2); lost on a restart (the paper stays `failed`, counted
#                                  on the owner's card). Incremented only when a retry is timed, never on the first call or the re-read path.
_S601_DELAYS = (10, 30, 90)      # minutes: the three tries over two hours (D747 item 4)


def _s601_asked_before_s731(bid):   # S1729: the first body, under the name the next layer calls
    """S601 (D747): True when this paper is one Claude is asked to read -- every lane but Other document, and never a person's paper
    (the Personal and Resumes sections, a patient's paper: S555 item 8). The ONE test: _s550_claude and the retry both ask it."""
    try:
        _d = sqlite3.connect(DB_PATH); _d.row_factory = sqlite3.Row
        try:
            _r = _d.execute("SELECT lane, kind, subgroup FROM bills WHERE id=?", (bid,)).fetchone()
        finally:
            _d.close()
    except sqlite3.Error:
        return False
    if not _r:
        return False
    _lane = _r["lane"] or KIND_LANE.get(_r["kind"], "clinic")
    return not (_lane == "other_doc" or (_r["subgroup"] or "") in ("personal", "resume", "patient_paper"))


def _sarvam_setting():
    """S601 (D747): the owner's word on Sarvam, from the settings row the admin page's set_read_sarvam writes: 'off' -> False; absent
    or 'on' -> True (today's behaviour); a database error -> True. Its own short connection (called from threads), the _set_ocr_status
    shape. The ONLY reader of that row."""
    try:
        _d = sqlite3.connect(DB_PATH)
        try:
            _r = _d.execute("SELECT value FROM settings WHERE key='read.sarvam'").fetchone()
        finally:
            _d.close()
    except sqlite3.Error:
        return True
    return not (_r and (_r[0] or "").strip().lower() == "off")


def _s601_retry(bid, path):
    """S601 (D747 item 4; R1-B1, R1-B2): called by _bg_extract AFTER _set_ocr_status(bid, 'failed'). When Claude is on, the paper is one
    Claude is asked to read, and no good reading of it exists (a paper read as empty is not tried again), one more _bg_extract is timed
    for 10, then 30, then 90 minutes later -- three in all, never more; each is audited as read_retry {try, in_min} through its own short
    connection with a commit (no db is open at the call site). A reader stopped or off, an excluded paper, a fourth time: nothing.
    Returns True when a retry was timed. The retry's own result overwrites `failed` (ocr_status keeps its existing values)."""
    try:
        if not (_claude_on() and _s601_asked(bid)):
            return False
        n = _S601_TRIES.get(bid, 0)
        if n >= len(_S601_DELAYS):
            return False
        _d = sqlite3.connect(DB_PATH)
        try:
            if _d.execute("SELECT 1 FROM claude_reading WHERE bill_id=? AND ok=1", (bid,)).fetchone():
                return False
            _S601_TRIES[bid] = n + 1
            _audit_bill(_d, bid, "read_retry", {"try": n + 1, "in_min": _S601_DELAYS[n]})
            _d.commit()
        finally:
            _d.close()
        t = threading.Timer(_S601_DELAYS[n] * 60, _bg_extract, args=(bid, path))
        t.daemon = True
        t.start()
        return True
    except Exception:
        return False


def _s601_sarvam_card():
    """S601 (D747): the admin page's Sarvam card -- its own template variable (not inside _s550_admin, which is None without Claude).
    The one place that says whether the Sarvam key is on the server (the admin page's old separate key line is retired into it)."""
    _key = bool(SARVAM_API_KEY)
    _on = _sarvam_on()
    return {"on": _on, "key": _key, "words": ("ON" if _on else "OFF") if _key else "no key on the server"}
# --- S601 end ---


# --- S618 (22-Oct-2026, kit S618_SCAN_QUALITY): every pharmacy scan the right way up; the rescan replaces the old scan ----------------
# Claude, after the reading, says how each page lies (claude_reader.check_scan / lie_pass -> table scan_lie); the server turns a sideways
# page upright into a new file. A rescan link (bills.rescan_of) sets the old scan aside in the SAME transaction as the new scan's INSERT,
# before the fingerprint guard -- so no duplicate rule ever takes the rescan for a second scan of the old paper. The phone's blur refusal
# lives in scanner_widget.js (scan.blur_min, sent in SCANNER_CONFIG.blurMin); a photo kept after two refusals arrives with blur_kept=1.
S618_BLUR_MIN = 650.0            # the walk's calibration (brief 3.3; widget scale): B-0181 489 refused, the lowest readable B-0198 867 kept


def _s618_blur_min():
    """The owner's setting scan.blur_min (assets.db settings; absent = the calibrated default). 0 switches the phone's check off."""
    try:
        v = float(str(setting_or("scan.blur_min", "") or "").strip() or S618_BLUR_MIN)
        return v if v >= 0 else S618_BLUR_MIN
    except (TypeError, ValueError):
        return S618_BLUR_MIN


def _s618_rescan(db, bid, stamp, lane, ro):
    """The new scan is a rescan of bill `ro` (the Purchase orders link's rescan_of): it carries rescan_of, and the old scan is set aside
    'rescanned as B-xxxx' (kept, its file kept) -- in the caller's transaction, before the fingerprint guard. A rescan_of that is not a
    pharmacy-lane scan, is already set aside or is a joined page (or a new scan off the pharmacy lane) is ignored and audited: the new
    scan then stands as a plain scan."""
    if not ro:
        return None
    try:
        oid = int(str(ro).strip())
    except (TypeError, ValueError):
        oid = None
    old = db.execute("SELECT id, stamp_no, lane, status, page_of FROM bills WHERE id=?", (oid,)).fetchone() if oid else None
    why = ("no such scan" if old is None else "the same scan" if oid == bid else "not a pharmacy scan" if (old["lane"] or "") != "pharmacy"
           else "the new scan is not on the pharmacy lane" if lane != "pharmacy" else "already set aside" if (old["status"] or "") == "rejected"
           else "a joined page" if old["page_of"] else "")
    if why:
        _audit_bill(db, bid, "rescan_ignored", {"rescan_of": str(ro)[:20], "why": why})
        return None
    db.execute("UPDATE bills SET rescan_of=? WHERE id=?", (oid, bid))
    db.execute("UPDATE bills SET status='rejected', reject_reason=?, approved_by=?, approved_at=? WHERE id=? AND status<>'rejected'",
               ("rescanned as %s" % stamp, "server (S618 rescan)", _now_ist(), oid))
    _audit_bill(db, bid, "rescan_of", {"old": oid, "old_stamp": old["stamp_no"]})
    _audit_bill(db, oid, "rescanned", {"new": bid, "new_stamp": stamp})
    return oid


def _s618_blur_kept(db, bid, stored):
    """The phone kept this photo after two refusals for blur: scan_lie.blur_kept=1 on the stored file (the check fills the rest later)."""
    try:
        db.execute(S618_LIE_DDL)
        db.execute("INSERT OR IGNORE INTO scan_lie(bill_id, file, at) VALUES(?,?,?)", (bid, stored, datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        db.execute("UPDATE scan_lie SET blur_kept=1 WHERE bill_id=? AND file=?", (bid, stored))
        _audit_bill(db, bid, "blur_kept", {"file": stored})
    except sqlite3.Error:
        pass


def _s618_lie(bid):
    """After the reading (good or failed): Claude says how the pages lie and the server turns them upright (claude_reader.lie_pass, which
    re-reads the lane, the set-aside, the joined page and scan_lie at the moment of the call). A page just joined to its head
    (S441's forgotten page, in this thread) sends its head instead: the head's merged file is new. Only a paper Claude is asked to read."""
    if CLAUDE is None or not hasattr(CLAUDE, "lie_pass"):
        return None
    d = sqlite3.connect(DB_PATH)
    d.row_factory = sqlite3.Row
    try:
        r = d.execute("SELECT id, page_of FROM bills WHERE id=?", (bid,)).fetchone()
    finally:
        d.close()
    if not r:
        return None
    target = r["page_of"] or bid
    if not _s601_asked(target):
        return None
    return CLAUDE.lie_pass(DB_PATH, UPLOAD_DIR, target)




def _bg_extract(bid, path, _reading=None):                                   # noqa: F811 -- S618: the reading, then how the pages lie
    status = _bg_extract_before_s618(bid, path, _reading)
    try:
        _s618_lie(bid)
    except Exception:                                                         # noqa: BLE001
        pass
    return status
# --- S618 end ---


# --- S634_PROCROOM_LIST begin -- D773 Kit 1: the procedure-room product list, each slip line's place, his rates (procroom.py) (23-Oct-2026) ---
# Guarded: if procroom.py is absent or cannot load, this app runs exactly as before -- the menu item and the desk's panel give nothing.
PROCROOM_S634 = "S634"


def _s634_menu(role):
    """The one menu's Procedure room item (procroom.menu_items): the owner only."""
    try:
        _m = _sys.modules.get("procroom")
        if _m is not None and getattr(_m, "MOUNTED", False):
            return list(_m.menu_items(role))
    except Exception as _ex:                                      # noqa: BLE001
        print("S634 menu: %s" % _ex, file=_sys.stderr)
    return []


try:
    import procroom as _procroom
    _procroom.init(_sys.modules[__name__])
except Exception as _ex_s634:                                  # noqa: BLE001
    print("procroom NOT mounted: %s" % _ex_s634, file=_sys.stderr)
# --- S634_PROCROOM_LIST end ---


# --- S731_CHALLAN_READ begin -- F-1136 (06-Nov-2026): a challan is read on any lane; a paper moved into a read lane is read then ---
# B-0250 (a challan scanned with the Challan button on Other document) was never put to Claude: that lane is not read, Sarvam is off.
# Guarded: every function here never raises; if this block failed to load, the app behaves exactly as before.
CHALLAN_READ_S731 = "S731"


def _s601_asked(bid):                                                                   # noqa: F811 -- S731
    """S601's one test, widened by S731 (F-1136): also a CHALLAN on the Other-document lane (reception's 'bill nahi' button takes
    challans too) -- goods received are never a person's paper. The Personal and Resumes sections and a patient's paper stay unread;
    every other paper on Other document stays unread as before. _s550_claude, _s601_retry and _s618_lie read this name when called."""
    if _s601_asked_before_s731(bid):
        return True
    try:
        _d = sqlite3.connect(DB_PATH); _d.row_factory = sqlite3.Row
        try:
            _r = _d.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
        finally:
            _d.close()
    except sqlite3.Error:
        return False
    if not _r or "doc_kind" not in _r.keys():
        return False
    _lane = _r["lane"] or KIND_LANE.get(_r["kind"], "clinic")
    return (_lane == "other_doc" and (_r["doc_kind"] or "") == "challan"
            and (_r["subgroup"] or "") not in ("personal", "resume", "patient_paper"))


def _s731_read_if_never_asked(bid):
    """S731 (F-1136): called AFTER the desk's Save or the lane button has committed. A paper Claude is asked to read (now), with its scan
    on disk, marked 'failed', that was NEVER put to Claude (no claude_reading row, good or failed): read now, once, in the background,
    through the app's own _bg_extract (only what is empty, then the after-checks) -- as a new scan. Audited 'read_after_move'. A paper
    Claude already tried is never re-read here (its row exists). Returns True when the read was started. Never raises."""
    try:
        if not _claude_on() or not _s601_asked(bid):
            return False
        _d = sqlite3.connect(DB_PATH); _d.row_factory = sqlite3.Row
        try:
            _b = _d.execute("SELECT source_stored, ocr_status FROM bills WHERE id=?", (bid,)).fetchone()
            if not _b or not _b["source_stored"] or (_b["ocr_status"] or "") != "failed":
                return False
            if _d.execute("SELECT 1 FROM claude_reading WHERE bill_id=?", (bid,)).fetchone():
                return False
            _path = os.path.join(UPLOAD_DIR, _b["source_stored"])
            if not os.path.exists(_path):
                return False
            _d.execute("UPDATE bills SET ocr_status='reading' WHERE id=?", (bid,))
            _audit_bill(_d, bid, "read_after_move", {"by": "S731"})
            _d.commit()
        finally:
            _d.close()
        import threading as _s731_th
        _s731_th.Thread(target=_bg_extract, args=(bid, _path), daemon=True).start()
        return True
    except Exception:                                                                   # noqa: BLE001
        return False


def _s731_wrap_lane():
    """The lane button (/bills/<id>/lane, bill_lane): after its own commit, a paper never put to Claude is read (above)."""
    _v = app.view_functions.get("bill_lane")
    if _v is None or getattr(_v, "_s731", False):
        return

    @functools.wraps(_v)
    def _s731_bill_lane(bid, *a, **kw):
        _rv = _v(bid, *a, **kw)
        _s731_read_if_never_asked(bid)
        return _rv
    _s731_bill_lane._s731 = True
    app.view_functions["bill_lane"] = _s731_bill_lane


try:
    _s731_wrap_lane()
except Exception as _ex_s731:                                                           # noqa: BLE001
    print("S731 lane button NOT wrapped: %s" % _ex_s731, file=_sys.stderr)
# --- S731_CHALLAN_READ end ---


# ---------------------------------------------------------------- main
if __name__ == "__main__":
    import sys
    if "--migrate-taxonomy" in sys.argv:
        migrate_taxonomy(apply=("--apply" in sys.argv))
    else:
        init_db()
        app.run(debug=True, port=8030)


# ---- S750 (08-Nov-2026, the Sanjeevni chat's session 406, kit S750_MONTH_END; PLANNED on board/_numbers v1066, the Scan App chat told at the close) ----
#  THE DEALER'S MONTH SUMMARY on the pharmacy lane (D849 / F-1175). Beside the challan button on the intake, one more: 'Dealer ka mahine ka
#  hisaab (summary) hai' -- the scan lands as kind='Summary', doc_kind='summary' (the challan's own road: the Sanjeevni register reads
#  kind='Pharmacy' only, so it never takes a summary for a bill scan); the slip says 'SUMMARY -- dealer ka mahine ka hisaab liya'. The reader
#  reads a Summary with the summary prompt (claude_reader.read_summary; claude_reading doc_kind 'summary') and lends the bills row only the
#  dealer's name, the period's last day and the figure -- no items, no bill number; Sarvam never reads a summary. The two kind whitelists of
#  the edit form keep 'Summary' (as they keep 'Challan'). The anchored changes above (the signature, the two call sites, the tick, the slip)
#  are listed in make_s750.py. Nothing here moves a paper off its lane or deletes a row.
KIT_S750 = "S750_MONTH_END"


def _s750_kind(bid):
    try:
        db = sqlite3.connect(DB_PATH)
        try:
            r = db.execute("SELECT kind FROM bills WHERE id=?", (bid,)).fetchone()
        finally:
            db.close()
        return str(r[0] or "") if r else ""
    except Exception:                                                # noqa: BLE001
        return ""


def _s550_claude_before_s754(bid, path):   # S1729 (was _s550_claude, S750): a Summary is read as a summary
    if _s750_kind(bid) != "Summary":
        return _s550_claude_before_s750(bid, path)
    if CLAUDE is None or not hasattr(CLAUDE, "read_summary"):
        return {}, []                                                # nothing filled, never Sarvam: the row reads 'empty', the Sanjeevni side asks for a rescan
    try:
        if not CLAUDE.available(DB_PATH) or not _s601_asked(bid):
            return {}, []
        data = CLAUDE.read_summary(path, bid=bid, db_path=DB_PATH)
        if not data:                                                 # the API was busy or the answer unreadable: S601's own retries, as a bill gets
            try:
                _s601_retry(bid, path)
            except Exception:                                        # noqa: BLE001
                pass
            return {}, []
        if data.get("is_summary") is False:
            return {}, []                                            # the paper is not a summary: the row reads 'empty'; the Sanjeevni side says so
        hdr, items = CLAUDE.summary_to_bill(data)
        return hdr, items
    except Exception:                                                # noqa: BLE001
        return {}, []
# ---- S750 end ---------------------------------------------------------------------------------------------------------------------------


# ---- S754 (08-Nov-2026, the Scan App chat's session 409, kit S754_SUMMARY_RECOGNISE; PLANNED on board/_numbers v1088) ----
#  THE OWNER (17:27 IST 08-Nov, superseding D870's 'staff rescan it'): staff scan a dealer's month summary on the pharmacy lane like any
#  bill -- tick or no tick; the system recognises it. A pharmacy-lane paper scanned WITHOUT a tick (kind 'Pharmacy', doc_kind neither
#  'challan' nor 'summary') is read by claude_reader.read_pharmacy -- the one Claude call it gets anyway, which first decides whether the
#  paper is a dealer's statement. A statement then lands exactly as a ticked summary does (S750): kind 'Summary', doc_kind 'summary',
#  audited 'summary' {"via": "recognised (S754)"}, the bills row lent only the dealer, the period's last day and the figure. A bill stays a
#  bill. The tick still wins (a ticked paper is kind 'Summary' before it is read and goes to S750's read_summary). The clinic lane and
#  every other lane are untouched. The kind changes BEFORE _bg_extract fills the row and runs its after-checks, so S441's page rule, the
#  month and the double guard see a Summary.
#  A paper read as a summary (doc_kind 'summary') that sits on the pharmacy lane is kind 'Summary' -- whichever road put it there (the
#  lane button, the desk's Save, a 'Scan ka kaam' answer, the papers page's history rule): healed after every POST, after every
#  reading and at start, and a reading of such a paper goes to S750's summary road even when it is still marked 'Pharmacy' (the lane
#  button's S731 read can start before the heal). For a paper made a summary by RECOGNITION, a PERSON's later move is respected (the way
#  back from a wrong recognition: move it off the pharmacy lane and back -- it stays 'Pharmacy'); a ticked summary is always healed. Moved OFF the pharmacy lane, a summary takes that lane's kind as before -- but it is
#  never approved as spend (Approve refuses doc_kind 'summary', as S560 refuses a receipt or a statement), and the papers page's history
#  rule (clinic_papers.auto_home) never moves a summary.
#  The way back without a code undo: settings 'read.summary_recognise' = 'off' (absent = on) -- every pharmacy paper is then read as a
#  bill exactly as before S754.
KIT_S754 = "S754_SUMMARY_RECOGNISE"


def _s754_on():
    try:
        _d = sqlite3.connect(DB_PATH)
        try:
            _r = _d.execute("SELECT value FROM settings WHERE key='read.summary_recognise'").fetchone()
        finally:
            _d.close()
    except sqlite3.Error:
        return True
    return not (_r and (_r[0] or "").strip().lower() == "off")


def _s754_row(bid):
    try:
        _d = sqlite3.connect(DB_PATH); _d.row_factory = sqlite3.Row
        try:
            return _d.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
        finally:
            _d.close()
    except sqlite3.Error:
        return None


def _s754_untick_pharmacy(r):
    """A pharmacy-lane paper scanned without a tick: lane pharmacy, kind 'Pharmacy', neither a challan nor a summary, not set aside."""
    if r is None:
        return False
    _k = r.keys()
    _lane = (r["lane"] if "lane" in _k else None) or KIND_LANE.get(r["kind"], "clinic")
    return (_lane == "pharmacy" and (r["kind"] or "") == "Pharmacy" and (r["status"] or "") != "rejected"
            and ((r["doc_kind"] if "doc_kind" in _k else None) or "") not in ("challan", "summary"))


def _s754_audit(db, bid, action, detail, who="server (S754 recognised)"):
    db.execute("INSERT INTO bill_audit(bill_id, at, who, action, detail) VALUES(?,?,?,?,?)",
               (bid, _now_ist(), who, action, json.dumps(detail or {}, ensure_ascii=False)[:500]))


def _s754_make_summary(bid):
    """kind 'Summary', doc_kind 'summary' -- only while the row is still the untick pharmacy paper it was (compare-and-set). A busy
    database is tried three times; then None (the reading is kept; the heal below makes the row a Summary from it later)."""
    import time as _s754_time
    for _try in range(3):
        try:
            _d = sqlite3.connect(DB_PATH, timeout=30)
            try:
                cur = _d.execute("UPDATE bills SET kind='Summary', doc_kind='summary' WHERE id=? AND kind='Pharmacy' "
                                 "AND COALESCE(lane,'pharmacy')='pharmacy' AND COALESCE(status,'')<>'rejected' "
                                 "AND COALESCE(doc_kind,'') NOT IN ('challan','summary')", (bid,))
                if cur.rowcount == 1:
                    _s754_audit(_d, bid, "summary", {"lane": "pharmacy", "via": "recognised (S754)"})
                _d.commit()
                return cur.rowcount == 1
            finally:
                _d.close()
        except sqlite3.Error:
            _s754_time.sleep(2 * (_try + 1))
    return None


def _s550_claude_before_s841(bid, path):   # S1729 (was _s550_claude, S754): a statement recognised by its content
    if CLAUDE is None or not hasattr(CLAUDE, "read_pharmacy") or not _s754_on():
        return _s550_claude_before_s754(bid, path)
    r = _s754_row(bid)
    if _s754_heal_one(r):                                            # read as a summary before, now back on the pharmacy lane: S750's road
        return _s550_claude_before_s754(bid, path)
    if not _s754_untick_pharmacy(r):
        return _s550_claude_before_s754(bid, path)                   # the tick, the clinic lane, every other lane: as before
    try:
        if not CLAUDE.available(DB_PATH):
            return None
        if not _s601_asked(bid):
            return None
        data = CLAUDE.read_pharmacy(path, bid=bid, db_path=DB_PATH)
        if not data:
            return None                                              # as read_bill's None: _bg_extract marks it failed, S601 tries again
        if data.get("doc_kind") == "summary":
            made = _s754_make_summary(bid)
            if made is None:
                return None                                          # the database stayed busy: 'failed'; the heal makes it a Summary from the reading
            if not made:
                return {}, []                                        # a person moved it meanwhile: nothing lent to the row
            return CLAUDE.summary_to_bill(data)
        hdr, items = CLAUDE.to_bill(data)
        if not (hdr.get("vendor") or hdr.get("total_amount") or items):
            return None
        return hdr, items
    except Exception:                                                # noqa: BLE001
        return None


_S754_HEAL_SQL = ("FROM bills WHERE doc_kind='summary' AND lane='pharmacy' AND kind='Pharmacy' AND COALESCE(status,'')<>'rejected'")
# a pharmacy paper whose reading found a statement (no tick) but whose row was never made a Summary (the database was busy)
_S754_HEAL_READ_SQL = ("FROM bills b JOIN claude_reading c ON c.bill_id=b.id WHERE c.ok=1 AND c.doc_kind='summary' AND c.data LIKE '%\"recognised\": true%' "
                       "AND b.lane='pharmacy' AND b.kind='Pharmacy' AND COALESCE(b.doc_kind,'')='' AND COALESCE(b.status,'')<>'rejected'")


def _s754_person_said(_d, bid):
    """True when the paper was made a summary by RECOGNITION (no tick) and a PERSON moved or re-kinded it after that -- the heal then
    leaves it as the person left it (the way back from a wrong recognition: move it off the pharmacy lane and back). A ticked summary,
    or one put right by the owner's line, is always healed."""
    r = _d.execute("SELECT rowid, detail FROM bill_audit WHERE bill_id=? AND action='summary' ORDER BY rowid DESC LIMIT 1", (bid,)).fetchone()
    if not r or "recognised (S754)" not in (r[1] or ""):
        return False
    last_sum = r[0]
    for (w,) in _d.execute("SELECT who FROM bill_audit WHERE bill_id=? AND action IN ('relane','kind') AND rowid>?", (bid, last_sum)):
        w = (w or "").strip()
        if w and not w.lower().startswith("server") and not w.startswith("S7"):
            return True
    return False


def _s754_heal(only=None, who="server (S754 heal)"):
    """Every paper read as a summary that sits on the pharmacy lane as kind 'Pharmacy' -> kind 'Summary', audited 'kind'. Returns how many.
    Its own short connection; never raises."""
    try:
        _d = sqlite3.connect(DB_PATH, timeout=30)
        try:
            q = " AND id=?" if only is not None else ""
            arg = (only,) if only is not None else ()
            ids = [r[0] for r in _d.execute("SELECT id " + _S754_HEAL_SQL + q, arg)]
            try:
                rds = [r[0] for r in _d.execute("SELECT b.id " + _S754_HEAL_READ_SQL + (" AND b.id=?" if only is not None else ""), arg)]
            except sqlite3.Error:
                rds = []
            n = 0
            for i in ids:
                if _s754_person_said(_d, i):
                    continue
                cur = _d.execute("UPDATE bills SET kind='Summary' WHERE id=? AND doc_kind='summary' AND lane='pharmacy' AND kind='Pharmacy' "
                                 "AND COALESCE(status,'')<>'rejected'", (i,))
                if cur.rowcount == 1:
                    _s754_audit(_d, i, "kind", {"from": "Pharmacy", "to": "Summary", "via": "S754: read as a summary, on the pharmacy lane"}, who=who)
                    n += 1
            for i in rds:
                if i in ids or _s754_person_said(_d, i):
                    continue
                cur = _d.execute("UPDATE bills SET kind='Summary', doc_kind='summary' WHERE id=? AND lane='pharmacy' AND kind='Pharmacy' "
                                 "AND COALESCE(doc_kind,'')='' AND COALESCE(status,'')<>'rejected'", (i,))
                if cur.rowcount == 1:
                    _s754_audit(_d, i, "summary", {"lane": "pharmacy", "via": "recognised (S754), from its reading"}, who=who)
                    n += 1
            if n:
                _d.commit()
            return n
        finally:
            _d.close()
    except Exception:                                                # noqa: BLE001
        return 0


def _s754_heal_one(r):
    """For _s550_claude: True when this row is a summary on the pharmacy lane still marked 'Pharmacy' (it is healed here first)."""
    try:
        if r is None or (r["doc_kind"] or "") != "summary" or (r["lane"] or "") != "pharmacy" or (r["kind"] or "") != "Pharmacy" \
                or (r["status"] or "") == "rejected":
            return False
        return _s754_heal(only=r["id"], who="server (S754 read)") == 1
    except Exception:                                                # noqa: BLE001
        return False


def _s754_after_post(resp):
    try:
        if request.method == "POST":
            _s754_heal()
    except Exception:                                                # noqa: BLE001
        pass
    return resp


def _s754_wrap_approve():
    _v = app.view_functions.get("bill_approve")
    if _v is None or getattr(_v, "_s754", False):
        return

    @functools.wraps(_v)
    def _s754_bill_approve(bid, *a, **kw):
        if getattr(g, "user", None) is None:
            return _v(bid, *a, **kw)                                 # no login: the view's own guard answers, as before
        _r = _s754_row(bid)
        if _r is not None and (_r["doc_kind"] or "") == "summary":
            flash("A dealer's month summary is never approved as a bill — it belongs on the Pharmacy lane.")
            return redirect(url_for("bill_view", bid=bid))
        return _v(bid, *a, **kw)
    _s754_bill_approve._s754 = True
    app.view_functions["bill_approve"] = _s754_bill_approve


def _s754_guard_auto_home():
    _cp = globals().get("_clinic_papers")
    if _cp is None or not hasattr(_cp, "auto_home") or getattr(_cp.auto_home, "_s754", False):
        return
    _orig = _cp.auto_home

    @functools.wraps(_orig)
    def _s754_auto_home(db, bid):
        try:
            _b = db.execute("SELECT kind, doc_kind FROM bills WHERE id=?", (bid,)).fetchone()
            if _b is not None and ((_b[0] or "") == "Summary" or (_b[1] or "") == "summary"):
                return []                                            # a dealer's summary is never sent anywhere by history
        except Exception:                                            # noqa: BLE001
            pass
        return _orig(db, bid)
    _s754_auto_home._s754 = True
    _cp.auto_home = _s754_auto_home


_bg_extract_before_s754 = _bg_extract


def _bg_extract_before_s841(bid, path, _reading=None):   # S1729 (was _bg_extract, S754): the heal after every reading
    status = _bg_extract_before_s754(bid, path, _reading)
    _s754_heal(only=bid)
    return status


for _s754_step in (_s754_wrap_approve, _s754_guard_auto_home):
    try:
        _s754_step()
    except Exception as _ex_s754:                                    # noqa: BLE001
        print("S754 %s NOT installed: %s" % (_s754_step.__name__, _ex_s754), file=_sys.stderr)
try:
    app.after_request(_s754_after_post)
except Exception as _ex_s754:                                        # noqa: BLE001
    print("S754 heal after POST NOT installed: %s" % _ex_s754, file=_sys.stderr)
_s754_heal()                                                         # at start: any summary already on the pharmacy lane as 'Pharmacy'
# ---- S754 end ---------------------------------------------------------------------------------------------------------------------------


# ---- S841 (14-Nov-2026, the Scan App chat's session 466, kit S841_PHARMACY_CREDIT_NOTE; F-1419, F-1422) ---------------------------------
#  A dealer's CREDIT NOTE scanned straight on the pharmacy lane, no tick: claude_reader.read_pharmacy (S841) recognises it, and the paper
#  is marked kind 'Pharmacy credit note', doc_kind 'credit_note' BEFORE _bg_extract fills the row -- the kind the sorting desk (S835)
#  gives a credit note handed to Sanjeevni. Every Sanjeevni reader of the scan app reads kind='Pharmacy' only (A-D52), so a credit note
#  is never paired as a bill; it waits for Amir's purchase return in Marg, and opens on the desk (S835's box) to be pointed at its bill.
#  A credit note on the pharmacy lane is never kind 'Pharmacy': healed after every POST, after every reading and at start -- a paper
#  with doc_kind 'credit_note', or one whose reading says credit note while its row was never marked (the database was busy; a clinic
#  credit note a person moved onto the pharmacy lane). A PERSON's answer stands: the desk saving it as a bill (another doc_kind), or a
#  person's re-lane AFTER this kit marked it (off the lane and back: the way back from a wrong recognition, as S754's) -- never healed
#  again. The papers page's history rule never moves a pharmacy credit note (it stays
#  where it was scanned until a person files it). The bill's edit page keeps the kind (F-1422: it fell through to the form's choice).
#  The way back without a code undo: settings 'read.pharmacy_cn' = 'off' (absent = on) -- no paper is marked; the reading still says so.
KIT_S841 = "S841_PHARMACY_CREDIT_NOTE"
S841_KIND = "Pharmacy credit note"
_S841_DOC_SQL = ("SELECT id FROM bills WHERE doc_kind='credit_note' AND lane='pharmacy' AND kind='Pharmacy' "
                 "AND COALESCE(status,'')<>'rejected'")
_S841_READ_SQL = ("SELECT b.id FROM bills b JOIN claude_reading c ON c.bill_id=b.id WHERE c.ok=1 AND c.doc_kind='credit_note' "
                  "AND b.lane='pharmacy' AND b.kind='Pharmacy' AND COALESCE(b.doc_kind,'')='' AND COALESCE(b.status,'')<>'rejected'")


def _s841_on():
    try:
        _d = sqlite3.connect(DB_PATH)
        try:
            _r = _d.execute("SELECT value FROM settings WHERE key='read.pharmacy_cn'").fetchone()
        finally:
            _d.close()
    except sqlite3.Error:
        return True
    return not (_r and (_r[0] or "").strip().lower() == "off")


def _s841_person_said(_d, bid):
    """True when this kit marked the paper and a person re-laned it after that: the person's word stands."""
    r = _d.execute("SELECT MAX(rowid) FROM bill_audit WHERE bill_id=? AND action='kind' AND who LIKE 'server (S841%'", (bid,)).fetchone()
    if not r or r[0] is None:
        return False
    return _d.execute("SELECT 1 FROM bill_audit WHERE bill_id=? AND action='relane' AND rowid>?", (bid, r[0])).fetchone() is not None


def _s841_heal(only=None, who="server (S841 heal)", tries=1):
    """Every credit note on the pharmacy lane still marked 'Pharmacy' -> kind 'Pharmacy credit note', doc_kind 'credit_note', audited
    'kind'. Returns how many (None when the database stayed busy). Its own short connection; never raises."""
    import time as _s841_time
    if not _s841_on():
        return 0
    for _try in range(max(1, tries)):
        try:
            _d = sqlite3.connect(DB_PATH, timeout=30)
            try:
                q, arg = (" AND id=?", (only,)) if only is not None else ("", ())
                ids = [r[0] for r in _d.execute(_S841_DOC_SQL + q, arg)]
                try:
                    rds = [r[0] for r in _d.execute(_S841_READ_SQL + (" AND b.id=?" if only is not None else ""), arg)]
                except sqlite3.OperationalError as _e:
                    if "no such table" not in str(_e):
                        raise
                    rds = []                                         # no reading yet
                n = 0
                for i in ids + [x for x in rds if x not in ids]:
                    if _s841_person_said(_d, i):
                        continue
                    cur = _d.execute("UPDATE bills SET kind=?, doc_kind='credit_note' WHERE id=? AND lane='pharmacy' AND kind='Pharmacy' "
                                     "AND COALESCE(status,'')<>'rejected' AND COALESCE(doc_kind,'') IN ('','credit_note')", (S841_KIND, i))
                    if cur.rowcount == 1:
                        _s754_audit(_d, i, "kind", {"from": "Pharmacy", "to": S841_KIND, "lane": "pharmacy",
                                                    "via": "S841: a credit note on the pharmacy lane"}, who=who)
                        n += 1
                if n:
                    _d.commit()
                return n
            finally:
                _d.close()
        except sqlite3.OperationalError:
            if _try + 1 < max(1, tries):
                _s841_time.sleep(2 * (_try + 1))
        except Exception:                                            # noqa: BLE001
            return 0
    return None


def _s550_claude_before_s973(bid, path):   # S1729 (was _s550_claude, S841): a credit note recognised by its content
    res = _s550_claude_before_s841(bid, path)
    if res:
        try:
            _s841_heal(only=bid, who="server (S841 read)", tries=3)  # marked before _bg_extract fills the row and runs its checks
        except Exception:                                            # noqa: BLE001
            pass
    return res


def _bg_extract_before_s973(bid, path, _reading=None):   # S1729 (was _bg_extract, S841): the heal after every reading
    status = _bg_extract_before_s841(bid, path, _reading)
    _s841_heal(only=bid)
    return status


def _s841_after_post(resp):
    try:
        if request.method == "POST":
            _s841_heal()
    except Exception:                                                # noqa: BLE001
        pass
    return resp


def _s841_guard_auto_home():
    _cp = globals().get("_clinic_papers")
    if _cp is None or not hasattr(_cp, "auto_home") or getattr(_cp.auto_home, "_s841", False):
        return
    _orig = _cp.auto_home

    @functools.wraps(_orig)
    def _s841_auto_home(db, bid):
        try:
            _b = db.execute("SELECT kind, doc_kind, lane FROM bills WHERE id=?", (bid,)).fetchone()
            if _b is not None and (_b[2] or "") == "pharmacy" and ((_b[0] or "") == S841_KIND or (_b[1] or "") == "credit_note"):
                return []                                            # a pharmacy credit note stays where it was scanned
        except Exception:                                            # noqa: BLE001
            pass
        return _orig(db, bid)
    _s841_auto_home._s841 = True
    _cp.auto_home = _s841_auto_home


try:
    _s841_guard_auto_home()
except Exception as _ex_s841:                                        # noqa: BLE001
    print("S841 _s841_guard_auto_home NOT installed: %s" % _ex_s841, file=_sys.stderr)
try:
    app.after_request(_s841_after_post)
except Exception as _ex_s841:                                        # noqa: BLE001
    print("S841 heal after POST NOT installed: %s" % _ex_s841, file=_sys.stderr)
_s841_heal()                                                         # at start: any credit note already on the pharmacy lane as 'Pharmacy'
# ---- S841 end ---------------------------------------------------------------------------------------------------------------------------


# --- S890_RENEWALS_ONE_LIST begin -- D1017 (18-Nov-2026): every renewal on ONE list on the server (renewals_one.py) ---
# Guarded: if renewals_one.py is absent or cannot load, this app runs exactly as before -- the /renewals page draws its old
# sections only (the two s890_* globals stay undefined and the template skips them). Built by the parent chat on a PLANNED line;
# the file and its tables are this project's (the Scan App's). The staff-document rows of `expiries` reach the page through it
# (F-1493); the default lead time above is 45 (his ruling), an asset row with its own threshold keeps it.
try:
    import renewals_one as _renewals_one
    _renewals_one.init(_sys.modules[__name__])
except Exception as _ex_s890:                                        # noqa: BLE001
    print("renewals_one NOT mounted: %s" % _ex_s890, file=_sys.stderr)
# --- S890_RENEWALS_ONE_LIST end ---


# ---- S973 (27-Nov-2026, the Sanjeevni chat's session 540, kit S973_VOUCHER_SCANS; D1091 plan 2.4; PLANNED on board/_numbers v2415) -------
#  A printed Marg STOCK VOUCHER (the pharmacy's own Stock Issue L000045 / Stock Receive AD00045) scanned on the pharmacy lane is marked kind
#  'Stock voucher', doc_kind 'stock_voucher' -- never kind 'Pharmacy', so no Sanjeevni reader of the scan app (kind='Pharmacy' only) takes
#  it for a dealer's bill: Amir's enter list, the scanned-not-in-Marg ask and the bill pairing never see it. Sanjeevni's voucher_scan.py
#  reads it (READ ONLY) to settle Amir's voucher claims and to name the items Marg's report cuts.
#  Two roads, one kind:
#   * THE LINK: Amir's card and reception's line open the intake with lane=pharmacy and the voucher's number (bill_no L000045, no vendor);
#     such a paper is marked at once (compare-and-set, audited 'server (S973 link)') and read by read_pharmacy(); a reading that says it is
#     NOT a stock voucher puts it back to 'Pharmacy' and reads it on the lane's own road.
#   * THE READING: any pharmacy-lane paper read_pharmacy() recognises as a stock voucher is marked BEFORE _bg_extract fills the row (S841's
#     pattern); healed after every POST, every reading and at start. The row is lent only the voucher's number (Marg's form) and date:
#     never a seller, never an amount.
#  A PERSON's answer stands: a person's re-lane AFTER this kit marked it (off the lane and back) is never marked again. The papers page's
#  history rule never moves a stock voucher. The edit page keeps the kind. Switch: settings 'read.stock_voucher' = 'off' (absent = on) --
#  nothing is marked (a voucher scanned then stays 'Pharmacy' as before this kit; the reading still says so).
KIT_S973 = "S973_VOUCHER_SCANS"
S973_KIND = "Stock voucher"
_S973_DOC_SQL = ("SELECT id FROM bills WHERE doc_kind='stock_voucher' AND lane='pharmacy' AND kind='Pharmacy' "
                 "AND COALESCE(status,'')<>'rejected'")
_S973_READ_SQL = ("SELECT b.id FROM bills b JOIN claude_reading c ON c.bill_id=b.id WHERE c.ok=1 AND c.doc_kind='stock_voucher' "
                  "AND b.lane='pharmacy' AND b.kind='Pharmacy' AND COALESCE(b.doc_kind,'')='' AND COALESCE(b.status,'')<>'rejected'")


def _s973_vno(s):
    """A printed voucher number -> Marg's form (L000045 / AD00045); '' when it is not one."""
    import re as _s973_re
    t = _s973_re.sub(r"[\s\-/.]", "", str(s or "").upper())
    m = _s973_re.fullmatch(r"(L|AD)0*(\d{1,6})", t)
    if not m:
        return ""
    return ("L%06d" if m.group(1) == "L" else "AD%05d") % int(m.group(2))


def _s973_on():
    try:
        _d = sqlite3.connect(DB_PATH)
        try:
            _r = _d.execute("SELECT value FROM settings WHERE key='read.stock_voucher'").fetchone()
        finally:
            _d.close()
    except sqlite3.Error:
        return True
    return not (_r and (_r[0] or "").strip().lower() == "off")


def _s973_row(bid):
    try:
        _d = sqlite3.connect(DB_PATH, timeout=30)
        try:
            return _d.execute("SELECT kind, lane, doc_kind, status, vendor, bill_no FROM bills WHERE id=?", (bid,)).fetchone()
        finally:
            _d.close()
    except sqlite3.Error:
        return None


def _s973_person_said(_d, bid):
    """True when this kit marked the paper and a person re-laned it after that: the person's word stands."""
    r = _d.execute("SELECT MAX(rowid) FROM bill_audit WHERE bill_id=? AND action='kind' AND who LIKE 'server (S973%'", (bid,)).fetchone()
    if not r or r[0] is None:
        return False
    return _d.execute("SELECT 1 FROM bill_audit WHERE bill_id=? AND action='relane' AND rowid>?", (bid, r[0])).fetchone() is not None


def _s973_mark(ids, who, via, tries=1, wait=30):
    """Each paper -> kind 'Stock voucher', doc_kind 'stock_voucher' (compare-and-set from 'Pharmacy' on the pharmacy lane), audited 'kind'.
    -> how many (None when the database stayed busy). Its own short connection; never raises."""
    import time as _s973_time
    for _try in range(max(1, tries)):
        try:
            _d = sqlite3.connect(DB_PATH, timeout=wait)
            try:
                n = 0
                for i in ids:
                    if _s973_person_said(_d, i):
                        continue
                    cur = _d.execute("UPDATE bills SET kind=?, doc_kind='stock_voucher' WHERE id=? AND lane='pharmacy' AND kind='Pharmacy' "
                                     "AND COALESCE(status,'')<>'rejected' AND COALESCE(doc_kind,'') IN ('','stock_voucher')", (S973_KIND, i))
                    if cur.rowcount == 1:
                        _s754_audit(_d, i, "kind", {"from": "Pharmacy", "to": S973_KIND, "lane": "pharmacy", "via": via}, who=who)
                        n += 1
                if n:
                    _d.commit()
                return n
            finally:
                _d.close()
        except sqlite3.OperationalError:
            if _try + 1 < max(1, tries):
                _s973_time.sleep(2 * (_try + 1))
        except Exception:                                            # noqa: BLE001
            return 0
    return None


def _s973_heal_before_s1052(only=None, who="server (S973 heal)", tries=1):   # S1729: the first body, under the name the next layer calls
    """Every stock voucher on the pharmacy lane still marked 'Pharmacy' (doc_kind, or a reading that says so) -> 'Stock voucher'."""
    if not _s973_on():
        return 0
    try:
        _d = sqlite3.connect(DB_PATH, timeout=30)
        try:
            q, arg = (" AND id=?", (only,)) if only is not None else ("", ())
            ids = [r[0] for r in _d.execute(_S973_DOC_SQL + q, arg)]
            try:
                rds = []
                for _i, _dat in _d.execute(_S973_READ_SQL.replace("SELECT b.id FROM", "SELECT b.id, c.data FROM") + (" AND b.id=?" if only is not None else ""), arg):
                    try:
                        _no = json.loads(_dat or "{}").get("bill_no")
                    except ValueError:
                        _no = None
                    if _s973_vno(_no):                               # review: only a paper that carries a Marg voucher number
                        rds.append(_i)
            except sqlite3.OperationalError as _e:
                if "no such table" not in str(_e):
                    raise
                rds = []
        finally:
            _d.close()
    except sqlite3.Error:
        return None
    return _s973_mark(ids + [x for x in rds if x not in ids], who, "S973: a stock voucher on the pharmacy lane", tries)


def _s973_unmark(bid):
    """A paper the LINK marked whose reading says it is not a stock voucher -> back to 'Pharmacy' (compare-and-set, audited). -> True/False."""
    try:
        _d = sqlite3.connect(DB_PATH, timeout=30)
        try:
            if not _d.execute("SELECT 1 FROM bill_audit WHERE bill_id=? AND action='kind' AND who='server (S973 link)'", (bid,)).fetchone():
                return False
            cur = _d.execute("UPDATE bills SET kind='Pharmacy', doc_kind=NULL, bill_no=NULL WHERE id=? AND lane='pharmacy' AND kind=? "
                             "AND doc_kind='stock_voucher'", (bid, S973_KIND))   # the link's voucher number is not this paper's number
            if cur.rowcount == 1:
                _s754_audit(_d, bid, "kind", {"from": S973_KIND, "to": "Pharmacy", "lane": "pharmacy",
                                              "via": "S973: the reading says it is not a stock voucher"}, who="server (S973 not a voucher)")
                _d.commit()
                return True
            return False
        finally:
            _d.close()
    except sqlite3.Error:
        return False


def _s973_hdr(hdr):
    """The row is lent the voucher's number (Marg's form) and date only: never a seller, never an amount."""
    h = dict(hdr or {})
    h["bill_no"] = _s973_vno(h.get("bill_no")) or h.get("bill_no")
    for k in ("vendor", "vendor_phone", "vendor_email", "total_amount"):
        h[k] = None
    return h


def _create_intake_bill(fobj, note, lane=None, prefill=None, challan=False, kind_over=None, summary=False):   # noqa: F811 -- S973: the link
    bid = _create_intake_bill_before_s973(fobj, note, lane, prefill, challan, kind_over, summary)
    try:
        pf = prefill or {}
        if bid and not challan and not summary and not kind_over and not str(pf.get("vendor") or "").strip() and _s973_vno(pf.get("bill_no")) \
                and _s973_on() and _s973_link_first(bid, pf.get("bill_no")) is True:
            _s973_mark([bid], "server (S973 link)", "S973: the voucher's scan link (lane pharmacy, its number, no seller)", tries=1, wait=5)
    except Exception:                                                # noqa: BLE001
        pass
    return bid


def _s973_is_link(r):
    """A pharmacy paper still 'Pharmacy' with a Marg voucher number and no seller: the voucher's scan link made it."""
    return (r is not None and r[0] == "Pharmacy" and (r[1] or "") == "pharmacy" and not (r[2] or "") and str(r[3] or "") != "rejected"
            and not str(r[4] or "").strip() and bool(_s973_vno(r[5])))


def _s973_link_first(bid, no):
    """The link's number rides the scanner's fields to EVERY later Save on that page (second look M1): only the FIRST paper carrying it is
    the voucher's. Any later one -> its borrowed number cleared (compare-and-set, audited) and False: its reading decides what it is."""
    try:
        _d = sqlite3.connect(DB_PATH, timeout=10)
        try:
            if not _d.execute("SELECT 1 FROM bills WHERE id<>? AND id<? AND lane='pharmacy' AND bill_no=? AND COALESCE(status,'')<>'rejected'",
                              (bid, bid, no)).fetchone():
                return True
            if _d.execute("UPDATE bills SET bill_no=NULL WHERE id=? AND bill_no=? AND COALESCE(vendor,'')='' AND kind='Pharmacy'", (bid, no)).rowcount == 1:
                _s754_audit(_d, bid, "bill_no", {"cleared": no, "via": "S973: the voucher link's number rode a later Save -- not this paper's"},
                            who="server (S973 link once)")
                _d.commit()
            return False
        finally:
            _d.close()
    except sqlite3.Error:
        return None                                                  # re-look S2: not known -- the caller marks nothing


def _s550_claude_before_s1106(bid, path):   # S1729 (was _s550_claude, S973): a stock voucher recognised by its content
    r = _s973_row(bid)
    lf = _s973_link_first(bid, r[5]) if (_s973_is_link(r) and _s973_on()) else True
    if lf is False:
        r = _s973_row(bid)                                           # a later paper of that page: read on the lane's own road
    if lf is True and _s973_is_link(r) and _s973_on():                              # review M3: the reading thread can start before the link's mark --
        _s973_mark([bid], "server (S973 link)", "S973: the voucher's scan link (lane pharmacy, its number, no seller)", tries=3)
        r = _s973_row(bid)                                           # it marks the paper itself, so it is read as a voucher either way
    if r is not None and r[0] == S973_KIND and (r[1] or "") == "pharmacy" and CLAUDE is not None and hasattr(CLAUDE, "read_pharmacy"):
        try:                                                         # a paper the link (or an earlier reading) marked: the pharmacy reader
            if not CLAUDE.available(DB_PATH) or not _s601_asked(bid):
                return None
            data = CLAUDE.read_pharmacy(path, bid=bid, db_path=DB_PATH)
            if not data:
                return None
            if data.get("doc_kind") != "stock_voucher":
                if _s973_unmark(bid):
                    return _s550_claude_before_s973(bid, path)       # not a voucher after all: the lane's own road reads it
                return None
            hdr, items = CLAUDE.to_bill(data)
            return _s973_hdr(hdr), items
        except Exception:                                            # noqa: BLE001
            return None
    res = _s550_claude_before_s973(bid, path)
    if res:
        try:
            _s973_heal(only=bid, who="server (S973 read)", tries=3)  # marked before _bg_extract fills the row and runs its checks
            r2 = _s973_row(bid)
            if r2 is not None and r2[0] == S973_KIND:
                res = (_s973_hdr(res[0]), res[1])
        except Exception:                                            # noqa: BLE001
            pass
    return res


def _bg_extract_before_s1106(bid, path, _reading=None):   # S1729 (was _bg_extract, S973): the heal after every reading
    status = _bg_extract_before_s973(bid, path, _reading)
    _s973_heal(only=bid)
    return status


def _s973_after_post(resp):
    try:
        if request.method == "POST":
            _s973_heal()
    except Exception:                                                # noqa: BLE001
        pass
    return resp


def _s973_guard_auto_home():
    _cp = globals().get("_clinic_papers")
    if _cp is None or not hasattr(_cp, "auto_home") or getattr(_cp.auto_home, "_s973", False):
        return
    _orig = _cp.auto_home

    @functools.wraps(_orig)
    def _s973_auto_home(db, bid):
        try:
            _b = db.execute("SELECT kind, doc_kind, lane FROM bills WHERE id=?", (bid,)).fetchone()
            if _b is not None and (_b[2] or "") == "pharmacy" and ((_b[0] or "") == S973_KIND or (_b[1] or "") == "stock_voucher"):
                return []                                            # a stock voucher stays where it was scanned
        except Exception:                                            # noqa: BLE001
            pass
        return _orig(db, bid)
    _s973_auto_home._s973 = True
    _cp.auto_home = _s973_auto_home


try:
    _s973_guard_auto_home()
except Exception as _ex_s973:                                        # noqa: BLE001
    print("S973 _s973_guard_auto_home NOT installed: %s" % _ex_s973, file=_sys.stderr)
try:
    app.after_request(_s973_after_post)
except Exception as _ex_s973:                                        # noqa: BLE001
    print("S973 heal after POST NOT installed: %s" % _ex_s973, file=_sys.stderr)
_s973_heal_before_s1052()                                            # S1729: the first body, by its name -- at start: any stock voucher already on the pharmacy lane as 'Pharmacy'
# ---- S973 end ---------------------------------------------------------------------------------------------------------------------------


# ---- S1052 (01-Dec-2026, the Sanjeevni chat's session 589, kit S1052_RETURN_SLIP_FILED; PLANNED on board/_numbers v2958) -----------------
#  The pharmacy's own GOODS RETURN SLIP (R-nnnn, printed by Sanjeevni's returns desk, signed by the dealer's man) scanned on the pharmacy
#  lane is read by read_pharmacy() as a stock voucher of type RETURN (claude_reader's S1017 block) -- but S973's heal marks a reading only
#  when it carries a MARG voucher number (L / AD), so the first real slip (R-0001, 01-Dec) stayed kind 'Pharmacy' and every Sanjeevni
#  reader took it for a dealer's bill: "needs one look -- the supplier is not read", a supplier question to reception.
#  This block: _s973_heal (the name every S973 road calls -- after each reading, after each POST, at start) ALSO files as 'Stock voucher'
#  a pharmacy-lane paper still 'Pharmacy' whose reading is doc_kind 'stock_voucher', voucher_type 'RETURN', with an R-number, and no
#  seller on the row. The same compare-and-set, audit and rules as S973 (_s973_mark): a person's re-lane stands; the switch
#  read.stock_voucher = off stops it. Then once at start: the slips already scanned. Sanjeevni's returns desk reads 'Stock voucher' and
#  'Pharmacy' alike (purchase_return.slip_scans), so a pick-up is unchanged.
FOLDED = "S1729"     # S1729 (c2f): the plain layers bound once; behaviour unchanged but F-2011
KIT_S1052 = "S1052_RETURN_SLIP_FILED"
_S1052_SQL = ("SELECT b.id, c.data FROM bills b JOIN claude_reading c ON c.bill_id=b.id WHERE c.ok=1 AND b.lane='pharmacy' AND b.kind='Pharmacy' "
              "AND COALESCE(b.doc_kind,'') IN ('','stock_voucher') AND COALESCE(b.status,'')<>'rejected' AND COALESCE(b.vendor,'')='' "
              "AND c.data LIKE '%RETURN%'")


def _s1052_rno(s):
    """A printed return-slip number -> 'R-0012'; '' when it is not one."""
    import re as _s1052_re
    m = _s1052_re.fullmatch(r"R-?0*(\d{1,6})", _s1052_re.sub(r"[\s/.]", "", str(s or "").upper()))
    return ("R-%04d" % int(m.group(1))) if (m and int(m.group(1)) > 0) else ""


def _s1052_slips(only=None):
    """[bill id] -- the return slips on the pharmacy lane still 'Pharmacy'. None when the database cannot be read."""
    try:
        _d = sqlite3.connect(DB_PATH, timeout=30)
        try:
            q, arg = (" AND b.id=?", (only,)) if only is not None else ("", ())
            out = []
            for _i, _dat in _d.execute(_S1052_SQL + q, arg):
                try:
                    _x = json.loads(_dat or "{}")
                except ValueError:
                    continue
                if (isinstance(_x, dict) and str(_x.get("doc_kind") or "") == "stock_voucher"
                        and str(_x.get("voucher_type") or "").upper() == "RETURN" and _s1052_rno(_x.get("bill_no"))):
                    out.append(_i)
            return out
        finally:
            _d.close()
    except sqlite3.OperationalError as _e:
        return [] if "no such table" in str(_e) else None
    except sqlite3.Error:
        return None


def _s973_heal(only=None, who="server (S973 heal)", tries=1):          # noqa: F811 -- S1052: a return slip is filed as S973 files a voucher
    n = _s973_heal_before_s1052(only=only, who=who, tries=tries)
    if not _s973_on():
        return n
    try:
        ids = _s1052_slips(only)
        if ids:
            w = (who[:-1] + "; S1052 slip)") if (who.startswith("server (S973") and who.endswith(")")) else "server (S973 heal; S1052 slip)"
            m = _s973_mark(ids, w, "S1052: the pharmacy's own goods return slip (R-number) on the pharmacy lane", tries)   # 'server (S973...'
            #   kept as the prefix: _s973_person_said finds these marks, so a person's re-lane after one stands
            if m:
                n = (n or 0) + m
    except Exception:                                                # noqa: BLE001
        pass
    return n


try:
    _s973_heal(who="server (S973 start)")                           # at start: the return slips already scanned (R-0001 of 01-Dec)
except Exception as _ex_s1052:                                       # noqa: BLE001
    print("S1052 start heal failed: %s" % _ex_s1052, file=_sys.stderr)
# ---- S1052 end --------------------------------------------------------------------------------------------------------------------------


# --- S1059_RM_CORE begin -- D1217, D1219 (02-Dec-2026): the Repair & Maintenance section (rm.py) ---------------------------------------
# Guarded: if rm.py is absent or cannot load, this app runs exactly as before -- the bar's tile and the desk's choice give nothing.
RM_S1059 = "S1059"


def _s1059_menu(role):
    """The bar's 'Repair & maintenance' item (rm.menu_items): the owner; a manager while rm.on is ON."""
    try:
        _m = _sys.modules.get("rm")
        if _m is not None and getattr(_m, "MOUNTED", False):
            return list(_m.menu_items(role))
    except Exception as _ex:                                      # noqa: BLE001
        print("S1059 menu: %s" % _ex, file=_sys.stderr)
    return []


try:
    import rm as _rm
    _rm.init(_sys.modules[__name__])
except Exception as _ex_s1059:                                 # noqa: BLE001
    print("rm NOT mounted: %s" % _ex_s1059, file=_sys.stderr)
# ---- S1059 end ------------------------------------------------------------------------------------------------------------------------


# ---- S1091 (04-Dec-2026, the Scan App chat's session 605, kit S1091_STATEMENT_NOT_BILL; Sanjeevni S612's ask, his word 11:12) -------
#  A statement, a stock voucher and a bill are never one paper (the rule lives in shared/scan_checks_s441.py: s1091_apart).
#  1. _dup_by_triple (S409's vendor + bill no + total, and the near-miss with the number unread): a candidate of another kind of paper,
#     or a statement of another month, is passed over. Every caller reads the module's name (the reading, Approve, the papers page,
#     the sorting desk), so all of them get it.
#  2. _dup_after_ocr: after S409's layer (b), an amber whose two papers are two papers (another kind, another month, two read dealers,
#     two read amounts) is cleared by itself -- this scan's own amber, and any amber that waits on this scan.
#  3. At start: s1091_settle() once -- the questions, ambers and set-asides already made (the 13 November statements of 03-Dec).
#  Guarded: without the S1091 rule in scan_checks_s441 this block does nothing and the app runs as before.
KIT_S1091 = "S1091_STATEMENT_NOT_BILL"


def _s1091_ok():
    return S441 is not None and hasattr(S441, "s1091_apart")


def _s1101_triple_before(db, bid, approved_only=False):   # S1729 (was _dup_by_triple, S1091): S409's triple, papers of two kinds passed over
    """(exact, near) as S409's, a candidate that is another kind of paper (or a statement of another month) passed over."""
    b = db.execute("SELECT id, vendor, bill_no, total_amount FROM bills WHERE id=?", (bid,)).fetchone()
    if not b:
        return None, None
    v, n, t = _triple(b)
    if not v or t is None:
        return None, None
    since = (datetime.date.today() - datetime.timedelta(days=DUP_WINDOW_DAYS)).isoformat()
    exact = near = None
    full = None
    sql = ("SELECT id, stamp_no, vendor, bill_no, total_amount, status FROM bills WHERE id<>? AND status<>'rejected' "
           "AND substr(created_at,1,10)>=? " + ("AND status='approved' " if approved_only else "") + "ORDER BY id ASC LIMIT 2000")   # the oldest = the original
    for r in db.execute(sql, (bid, since)).fetchall():
        v2, n2, t2 = _triple(r)
        if v2 != v or t2 != t:
            continue
        is_exact = bool(n and n2 and n == n2)
        is_near = (not n or not n2)
        if not ((is_exact and exact is None) or (is_near and not is_exact and near is None)):
            continue
        if _s1091_ok():
            try:
                if full is None:
                    full = S441._s1091_row(db, bid)
                cand = S441._s1091_row(db, r["id"])
                if full is not None and cand is not None and S441.s1091_apart(db, full, cand):
                    continue
            except Exception as _ex:                                 # noqa: BLE001
                print("S1091 triple: %s" % type(_ex).__name__, file=_sys.stderr)
        if is_exact:
            exact = exact or r
        elif is_near:
            near = near or r
    return exact, near


def _s1091_clear(db, bid):
    """Clear the amber of `bid` and every amber waiting on `bid` when the two papers are two papers. -> how many."""
    if not _s1091_ok():
        return 0
    n = 0
    rows = db.execute("SELECT id, dup_cand FROM bills WHERE dup_flag='maybe' AND dup_cand IS NOT NULL AND COALESCE(status,'')<>'rejected' "
                      "AND (id=? OR dup_cand=?)", (bid, bid)).fetchall()
    for r in rows:
        why = S441.s1091_apart_ids(db, r["id"], r["dup_cand"], image=True)
        if why and db.execute("UPDATE bills SET dup_flag='no', dup_why=? WHERE id=? AND dup_flag='maybe' AND dup_cand=?",
                              (("S1091: " + why)[:200], r["id"], r["dup_cand"])).rowcount:
            _audit_bill(db, r["id"], "not_duplicate", {"cand": r["dup_cand"], "how": "S1091: " + why})
            n += 1
    return n




def _s1101_dup_after_ocr_before(db, bid):   # S1729 (was _dup_after_ocr, S1091): then the ambers of two papers clear themselves
    _s1091_dup_after_ocr_before(db, bid)
    try:
        _s1091_clear(db, bid)
    except Exception as _ex:                                          # noqa: BLE001
        print("S1091 clear: %s" % type(_ex).__name__, file=_sys.stderr)


def _s1091_start(who="server (S1091 start)"):
    if not _s1091_ok() or not hasattr(S441, "s1091_settle"):
        return None
    _d = sqlite3.connect(DB_PATH, timeout=30)
    try:
        _d.row_factory = sqlite3.Row
        return S441.s1091_settle(_d, who=who)
    finally:
        _d.close()


try:
    _s1091_start()
except Exception as _ex_s1091:                                        # noqa: BLE001
    print("S1091 start settle failed: %s" % _ex_s1091, file=_sys.stderr)
# ---- S1091 end --------------------------------------------------------------------------------------------------------------------------


# ---- S1101 (06-Dec-2026, the Scan App chat's session 619, kit S1101_ONE_DUP_RULE; plan S616 v1.3 K1, F-1985) -----------------------
#  ONE duplicate rule (shared/scan_checks_s441.py: same_paper). Here:
#  1. _dup_by_triple is a reader of the rule: the reading (layer b), Approve's guard, the checker's tap and the desk's hold_first all
#     decide by it. Its scope stays S409's: both dealers and both amounts read and within 2%; 'one' -> exact, 'ask' -> near.
#  2. An image look-alike at capture (within DUP_NEAR coarse bits, not the same capture) is HELD, not shown: dup_cand set and dup_why
#     'held: ...', dup_flag left empty (so the desk's D710 hold and the month sums read it exactly as before). Once the paper is read
#     the rule settles it -- 'two' -> the flag stays empty, dup_why says why; else -> 'maybe' (the amber, the checker's two taps). Held more than 10 minutes with
#     no reading -> 'maybe', as today. The same capture again (DUP_EXACT) is still set aside at once.
#  3. A near-miss amber names the rule's own words.
#  Guarded: without same_paper in scan_checks_s441 this block does nothing and the app runs as before. Never raises into a request.
import time as _s1101_time

KIT_S1101 = "S1101_ONE_DUP_RULE"
S1101_HELD = "held: "
S1101_HOLD_MINUTES = 10
_S1101_WHY = {}
_S1101_SWEPT = [0.0]


def _s1101_ok():
    return S441 is not None and hasattr(S441, "same_paper")




def _dup_by_triple(db, bid, approved_only=False):                    # noqa: F811 -- S1101: a reader of the one rule
    """(exact, near) -- exact = the oldest earlier paper the rule calls ONE; near = the oldest it would ASK about. S409's scope."""
    if not _s1101_ok():
        return _s1101_triple_before(db, bid, approved_only=approved_only)
    b = db.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
    if not b or not S441._s1101_dealer(b) or S441._s1101_amount(b) is None:
        return None, None
    since = (datetime.date.today() - datetime.timedelta(days=DUP_WINDOW_DAYS)).isoformat()
    exact = near = None
    sql = ("SELECT * FROM bills WHERE id<>? AND status<>'rejected' AND substr(created_at,1,10)>=? "
           + ("AND status='approved' " if approved_only else "") + "ORDER BY id ASC LIMIT 2000")   # the oldest = the original
    for r in db.execute(sql, (bid, since)).fetchall():
        if not S441._s1101_dealer(r) or not S441._amount_close(r["total_amount"], b["total_amount"]):
            continue
        if S441._s1091_refused_pair_before(db, bid, r["id"]):
            continue                                                 # a person already said these two are different papers
        v, why = S441.same_paper(db, b, r)
        if v == "one":
            exact = r
            _S1101_WHY[(bid, r["id"])] = why
            break
        if v == "ask" and near is None:
            near = r
            _S1101_WHY[(bid, r["id"])] = why
    if len(_S1101_WHY) > 500:
        _S1101_WHY.clear()
    return exact, near




def _mark_maybe(db, bid, cand, how):                                  # noqa: F811 -- S1101: an image look-alike is held till read
    if _s1101_ok() and str(how or "").startswith("image (a re-scan"):
        cur = db.execute("UPDATE bills SET dup_cand=?, dup_why=? WHERE id=? AND (dup_flag IS NULL OR dup_flag='') "
                         "AND (dup_why IS NULL OR dup_why='')", (cand["id"], (S1101_HELD + how)[:200], bid))
        if cur.rowcount:
            _audit_bill(db, bid, "s1101_held", {"cand": cand["id"], "cand_stamp": cand["stamp_no"], "how": how})
        return None
    if how == "vendor+amount, bill number unread":
        w = _S1101_WHY.pop((bid, cand["id"]), None)
        if w:
            how = ("rule: " + w)[:200]
    return _s1101_mark_maybe_before(db, bid, cand, how)


def _s1101_settle_held(db, bid, force=False):
    """A held look-alike: read -> the rule; not read and older than 10 minutes (or force) -> amber as today. -> 'two' | 'maybe' | None.
    'two' leaves the flag empty and says why in dup_why, so the after-the-fact checks still judge the paper against every other one."""
    b = db.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
    if not b or b["status"] == "rejected" or (b["dup_flag"] or "") != "" or not str(b["dup_why"] or "").startswith(S1101_HELD):
        return None
    how = str(b["dup_why"])[len(S1101_HELD):]
    c = db.execute("SELECT * FROM bills WHERE id=?", (b["dup_cand"],)).fetchone() if b["dup_cand"] else None
    if c is None:
        cur = db.execute("UPDATE bills SET dup_why=? WHERE id=? AND COALESCE(dup_flag,'')='' AND dup_why=?",
                         ("S1101: the other paper is gone", bid, b["dup_why"]))
        return "two" if cur.rowcount else None
    if (b["ocr_status"] or "") in ("read", "empty", "failed"):
        v, why = S441.same_paper(db, b, c, image=True)
        if v == "two":
            cur = db.execute("UPDATE bills SET dup_why=? WHERE id=? AND COALESCE(dup_flag,'')='' AND dup_why=?",
                             (("S1101: " + why)[:200], bid, b["dup_why"]))
            if cur.rowcount:
                _audit_bill(db, bid, "not_duplicate", {"cand": c["id"], "how": "S1101: " + why})
                return "two"
            return None
        new_why = ("%s -- %s" % (how, why))[:200]
    elif force or _s1101_old(b):
        new_why = how
    else:
        return None
    cur = db.execute("UPDATE bills SET dup_flag='maybe', dup_why=? WHERE id=? AND COALESCE(dup_flag,'')='' AND dup_why=?",
                     (new_why, bid, b["dup_why"]))
    if cur.rowcount:
        _audit_bill(db, bid, "maybe_duplicate", {"cand": c["id"], "cand_stamp": c["stamp_no"], "how": new_why})
        return "maybe"
    return None


def _s1101_old(b):
    w = None
    for k, utc in (("submitted_at", False), ("created_at", True)):
        try:
            if b[k]:
                w = datetime.datetime.strptime(str(b[k])[:16].replace("T", " "), "%Y-%m-%d %H:%M")
                if utc:
                    w += datetime.timedelta(hours=5, minutes=30)
                break
        except (ValueError, IndexError, KeyError):
            continue
    return bool(w and datetime.datetime.now() - w > datetime.timedelta(minutes=S1101_HOLD_MINUTES))


def _s1101_sweep(db):
    """Every held look-alike that can be settled now. -> how many. Commits."""
    if not _s1101_ok():
        return 0
    n = 0
    for (i,) in db.execute("SELECT id FROM bills WHERE COALESCE(dup_flag,'')='' AND dup_why LIKE 'held: %' AND COALESCE(status,'')<>'rejected' "
                           "ORDER BY id").fetchall():
        try:
            if _s1101_settle_held(db, i):
                n += 1
        except Exception as _ex:                                     # noqa: BLE001
            print("S1101 held: %s" % type(_ex).__name__, file=_sys.stderr)
    db.commit()
    _S1101_SWEPT[0] = _s1101_time.time()
    return n




def _dup_after_ocr(db, bid):                                          # noqa: F811 -- S1101: then the held look-alike is settled by the rule
    _s1101_dup_after_ocr_before(db, bid)
    try:
        if _s1101_ok():
            _s1101_settle_held(db, bid)
    except Exception as _ex:                                          # noqa: BLE001
        print("S1101 held: %s" % type(_ex).__name__, file=_sys.stderr)




def _pass_s441(db, only=None):                                       # noqa: F811 -- S1101: the held look-alikes swept with the pass
    r = _s1101_pass_before(db, only=only)
    try:
        _s1101_sweep(db)
    except Exception as _ex:                                          # noqa: BLE001
        print("S1101 sweep: %s" % type(_ex).__name__, file=_sys.stderr)
    return r


def _s1101_before_request():
    """At most once a minute, on any page: held look-alikes older than 10 minutes become ambers (fail-soft)."""
    try:
        if _s1101_time.time() - _S1101_SWEPT[0] < 60:
            return None
        _S1101_SWEPT[0] = _s1101_time.time()
        _d = sqlite3.connect(DB_PATH, timeout=5)
        _d.row_factory = sqlite3.Row
        try:
            _s1101_sweep(_d)
        finally:
            _d.close()
    except Exception as _ex:                                          # noqa: BLE001
        print("S1101 sweep: %s" % type(_ex).__name__, file=_sys.stderr)
    return None


try:
    if _s1101_ok():
        app.before_request(_s1101_before_request)
except Exception as _ex_s1101:                                        # noqa: BLE001
    print("S1101 NOT mounted: %s" % _ex_s1101, file=_sys.stderr)
# ---- S1101 end --------------------------------------------------------------------------------------------------------------------------


# ---- S1106 (06-Dec-2026, the Scan App chat's session 619, kit S1106_PAPER_KIND; plan S616 v1.3 K2, mock-up v1.1 FINAL; F-1986) ------
#  1. RULE 4 -- the paper's kind is written once, by the system, from the reading, in every lane: a reading that says estimate or
#     quotation writes doc_kind 'estimate' on the row (only while the row has no kind of its own and no person has decided it); on the
#     pharmacy lane the row's kind 'Pharmacy' becomes 'Estimate' (as S973 made 'Stock voucher') -- so no Sanjeevni reader (they select
#     kind 'Pharmacy') takes it for a bill. Audited 'doc_kind', who 'server (S1106 ...)'. A person's later choice on the desk stands.
#  2. RULE 6 -- a dealer's month summary is recognised off the pharmacy lane: a CLINIC-lane draft the reader may read (S555/S601), read
#     as a bill with NO bill number, whose dealer is one of Marg's suppliers and never an approved clinic supplier, is read once more by
#     claude_reader.read_pharmacy (S754's recogniser); a statement moves BY ITSELF to the Pharmacy lane as kind 'Summary', doc_kind
#     'summary' (S750's road), audited 'relane' + 'summary'. Not a statement: the first reading is put back exactly and the 'no' is
#     recorded ('s1106_not_summary'), so it is never asked again. A person's decision (the desk, the lane, the kind, an S441 'stay')
#     always wins. (The NK Pathology and Personal lanes are left alone: their suppliers are chosen by a person.) Undo: move it back
#     from its page. Way back: settings 'read.summary_every_lane'='off'.
#  3. s1106_heal(check|apply|undo) -- the papers already read: their ids listed before anything changes (Sanjeevni point 3).
#  Never raises into a reading.
KIT_S1106 = "S1106_PAPER_KIND"
S1106_WHO = "server (S1106 reading)"
S1106_HEAL_WHO = "server (S1106 heal)"
_S1106_PERSON_ACTS = ("desk_saved", "doc_kind", "kind", "relane", "subgroup", "s441_answer")


def _s1106_db():
    d = sqlite3.connect(DB_PATH, timeout=30)
    d.row_factory = sqlite3.Row
    return d


def _s1106_audit(d, bid, action, detail, who=S1106_WHO):
    d.execute("INSERT INTO bill_audit(bill_id, at, who, action, detail) VALUES(?,?,?,?,?)",
              (bid, _now_ist(), who, action, json.dumps(detail or {}, ensure_ascii=False)))


def _s1106_person(d, bid, acts=_S1106_PERSON_ACTS):
    """True when a PERSON (not the server, not a kit) has decided the paper's kind, place or lane, or saved it on the desk."""
    for (w,) in d.execute("SELECT who FROM bill_audit WHERE bill_id=? AND action IN (%s)" % ",".join("?" * len(acts)), (bid,) + tuple(acts)):
        w = (w or "").strip()
        if w and not w.lower().startswith("server") and not re.match(r"S\d", w):
            return True
    return False


def _s1106_reading_kind(d, bid):
    try:
        r = d.execute("SELECT doc_kind FROM claude_reading WHERE bill_id=? AND ok=1", (bid,)).fetchone()
    except sqlite3.Error:
        return ""
    return str((r[0] if r else "") or "").lower()


def _s1106_estimate(bid, d=None, who=S1106_WHO, apply=True):
    """The reading says estimate / quotation -> doc_kind 'estimate' (and kind 'Estimate' on the pharmacy lane). -> True when it is (or
    would be) written. Compare-and-set; its own connection unless one is handed in (the heal)."""
    own = d is None
    d = d or _s1106_db()
    try:
        b = d.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
        if b is None or (b["status"] or "") in ("rejected", "approved") or (b["doc_kind"] or "") != "":
            return False
        if _s1106_reading_kind(d, bid) not in ("estimate", "quotation") or _s1106_person(d, bid, ("desk_saved", "doc_kind")):
            return False
        if bid in _s1106_linked():
            return False                                             # a scan Sanjeevni has linked to a Marg bill stays as it is
        lane = b["lane"] or KIND_LANE.get(b["kind"], "clinic")
        new_kind = "Estimate" if (lane == "pharmacy" and (b["kind"] or "") == "Pharmacy") else b["kind"]
        if not apply:
            return True
        cur = d.execute("UPDATE bills SET doc_kind='estimate', kind=? WHERE id=? AND COALESCE(doc_kind,'')='' AND COALESCE(kind,'')=? "
                        "AND COALESCE(status,'') NOT IN ('rejected','approved')", (new_kind, bid, b["kind"] or ""))
        if cur.rowcount == 1:
            _s1106_audit(d, bid, "doc_kind", {"from": "", "to": "estimate", "kind_from": b["kind"], "kind_to": new_kind, "lane": lane,
                                             "via": "S1106: the reading says an estimate"}, who)
            if own:
                d.commit()
            return True
        return False
    finally:
        if own:
            d.close()


def _s1106_on():
    try:
        d = sqlite3.connect(DB_PATH)
        try:
            r = d.execute("SELECT value FROM settings WHERE key='read.summary_every_lane'").fetchone()
        finally:
            d.close()
    except sqlite3.Error:
        return True
    return not (r and (r[0] or "").strip().lower() == "off")


_S1106_SUP = {"at": 0.0, "list": [], "linked": set()}


def _s1106_refresh():
    import time as _t
    if _t.time() - _S1106_SUP["at"] > 600:
        _S1106_SUP["list"], _S1106_SUP["linked"] = S441._finance_facts(None) if S441 is not None else ([], set())
        _S1106_SUP["at"] = _t.time()


def _s1106_linked():
    try:
        _s1106_refresh()
    except Exception:                                                # noqa: BLE001
        return set()
    return _S1106_SUP["linked"]


def _s1106_marg_dealer(vendor):
    """The Marg supplier this dealer name is (vendor_sim >= S441.LANE_SIM), else ''. Marg's list read at most every 10 minutes."""
    if S441 is None or not str(vendor or "").strip():
        return ""
    _s1106_refresh()
    vb = S441.vendor_tokens(vendor)
    if not vb or S441.is_buyer(vb):
        return ""
    top, sc = "", 0.0
    for name, st in _S1106_SUP["list"]:
        s_ = S441.vendor_sim(vb, st)
        if s_ > sc:
            top, sc = name, s_
    return top if sc >= S441.LANE_SIM else ""


def _s1106_candidate(d, b, hdr=None):
    """A paper the summary recogniser may read: not on the pharmacy lane or Other document, not set aside or accepted, no kind of its
    own, no person's decision, no bill number read, its dealer one of Marg's suppliers. -> the Marg name, else ''."""
    if b is None:
        return ""
    lane = b["lane"] or KIND_LANE.get(b["kind"], "clinic")
    if lane != "clinic" or (b["status"] or "") != "draft" or (b["doc_kind"] or "") != "" \
            or (b["kind"] or "") in ("Summary", "Estimate") or b["dup_of"] or b["page_of"] \
            or (b["subgroup"] or "") in ("personal", "resume", "patient_paper"):
        return ""
    hdr = hdr or {}
    if str(hdr.get("bill_no") or b["bill_no"] or "").strip():
        return ""
    if _s1106_person(d, b["id"]) or d.execute("SELECT 1 FROM bill_audit WHERE bill_id=? AND action='s1106_not_summary'", (b["id"],)).fetchone():
        return ""
    vendor = hdr.get("vendor") or b["vendor"]
    marg = _s1106_marg_dealer(vendor)
    if not marg:
        return ""
    vb = S441.vendor_tokens(vendor)
    for (v,) in d.execute("SELECT DISTINCT vendor FROM bills WHERE status='approved' AND COALESCE(lane,'clinic')='clinic' AND vendor IS NOT NULL"):
        if S441.vendor_sim(vb, S441.vendor_tokens(v)) >= S441.LANE_SIM:
            return ""                                                # a supplier the owner already accepts on the clinic lane: a person chooses
    return marg


def _s1106_move(d, b, marg, who=S1106_WHO):
    lane = b["lane"] or KIND_LANE.get(b["kind"], "clinic")
    cur = d.execute("UPDATE bills SET lane='pharmacy', kind='Summary', doc_kind='summary', status='captured', subgroup=NULL WHERE id=? "
                    "AND COALESCE(lane,'')=? AND COALESCE(status,'') NOT IN ('rejected','approved') AND COALESCE(doc_kind,'')='' "
                    "AND dup_of IS NULL AND page_of IS NULL", (b["id"], b["lane"] or ""))
    if cur.rowcount != 1:
        return False
    _s1106_audit(d, b["id"], "relane", {"from": lane, "to": "pharmacy", "status_from": b["status"], "status": "captured",
                                       "kind_from": b["kind"], "subgroup_from": b["subgroup"], "marg": marg,
                                       "head_from": {k: b[k] for k in ("vendor", "bill_no", "bill_date", "total_amount")},
                                       "via": "S1106: a Marg dealer's month summary, recognised"}, who)
    _s1106_audit(d, b["id"], "summary", {"lane": "pharmacy", "via": "recognised (S754) on the %s lane -- S1106" % lane}, who)
    return True




def _s1106_try(bid, path, hdr):
    """Read a candidate once more with the recogniser. -> the summary's (hdr, items) when it moved, else None (its first reading put
    back exactly, unless another reading has landed meanwhile; the 'no' recorded)."""
    d = _s1106_db()
    try:
        b = d.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
        marg = _s1106_candidate(d, b, hdr)
        if not marg:
            return None
        snap = d.execute("SELECT * FROM claude_reading WHERE bill_id=?", (bid,)).fetchone()
    finally:
        d.close()
    data = CLAUDE.read_pharmacy(path, bid=bid, db_path=DB_PATH)
    d = _s1106_db()
    try:
        after = d.execute("SELECT at, data FROM claude_reading WHERE bill_id=?", (bid,)).fetchone()
        if data and data.get("doc_kind") == "summary" and data.get("is_summary") is not False:
            b = d.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
            if b is not None and _s1106_move(d, b, marg):
                d.commit()
                return CLAUDE.summary_to_bill(data)
        if snap is not None and after is not None:
            cols = list(snap.keys())
            cur = d.execute("UPDATE claude_reading SET %s WHERE bill_id=? AND COALESCE(at,'')=? AND COALESCE(data,'')=?"
                            % ", ".join("%s=?" % c for c in cols if c != "bill_id"),
                            tuple(snap[c] for c in cols if c != "bill_id") + (bid, after["at"] or "", after["data"] or ""))
        if data:
            _s1106_audit(d, bid, "s1106_not_summary", {"marg": marg, "read_as": data.get("doc_kind")})
        d.commit()
    finally:
        d.close()
    return None


def _s550_claude_before_s1109(bid, path):   # S1729 (was _s550_claude, S1106): a summary recognised off the pharmacy lane
    res = _s550_claude_before_s1106(bid, path)
    try:
        if not res or CLAUDE is None or not hasattr(CLAUDE, "read_pharmacy") or not _s754_on() or not _s1106_on():
            return res
        if not CLAUDE.available(DB_PATH) or not _s601_asked(bid):
            return res
        hdr = res[0] if (isinstance(res, tuple) and res and isinstance(res[0], dict)) else {}
        moved = _s1106_try(bid, path, hdr)
        if moved is not None:
            return moved
    except Exception as _ex:                                          # noqa: BLE001
        print("S1106 recognise: %s" % type(_ex).__name__, file=_sys.stderr)
    return res




def _bg_extract_before_s1109(bid, path, _reading=None):   # S1729 (was _bg_extract, S1106): the kind from the reading, after every reading
    status = _bg_extract_before_s1106(bid, path, _reading)
    try:
        _s1106_estimate(bid)
    except Exception as _ex:                                          # noqa: BLE001
        print("S1106 estimate: %s" % type(_ex).__name__, file=_sys.stderr)
    return status


def s1106_heal(apply=False, recognise=True, budget=20, days=120):
    """The papers already read. -> dict(estimates=[stamps], summaries=[stamps], moved=[stamps]). apply=False: nothing written.
    apply=True: the estimates marked; each listed summary candidate read once more by the recogniser (at most `budget` Claude calls) --
    it moves only when the recogniser says it is a dealer's month summary; its empty header boxes are then filled from the summary."""
    out = dict(estimates=[], summaries=[], moved=[])
    since = (datetime.date.today() - datetime.timedelta(days=days)).isoformat()
    d = _s1106_db()
    try:
        for b in d.execute("SELECT b.* FROM bills b JOIN claude_reading c ON c.bill_id=b.id WHERE c.ok=1 AND lower(COALESCE(c.doc_kind,'')) "
                           "IN ('estimate','quotation') AND COALESCE(b.doc_kind,'')='' AND COALESCE(b.status,'') NOT IN ('rejected','approved') "
                           "AND substr(b.created_at,1,10)>=? ORDER BY b.id", (since,)).fetchall():
            if _s1106_estimate(b["id"], d=d, who=S1106_HEAL_WHO, apply=apply):
                out["estimates"].append(b["stamp_no"] or "#%d" % b["id"])
        cands = []
        for b in d.execute("SELECT * FROM bills WHERE COALESCE(lane,'clinic')='clinic' AND status='draft' AND COALESCE(doc_kind,'')='' "
                           "AND COALESCE(bill_no,'')='' AND COALESCE(vendor,'')<>'' AND source_stored IS NOT NULL AND substr(created_at,1,10)>=? "
                           "ORDER BY id", (since,)).fetchall():
            if _s1106_candidate(d, b) and _s601_asked(b["id"]):
                out["summaries"].append(b["stamp_no"] or "#%d" % b["id"])
                cands.append((b["id"], b["stamp_no"] or "#%d" % b["id"], b["source_stored"]))
        if apply:
            d.commit()
    finally:
        d.close()
    if not (apply and recognise) or CLAUDE is None or not hasattr(CLAUDE, "read_pharmacy") or not CLAUDE.available(DB_PATH):
        return out
    for bid, st, stored in cands[:max(0, int(budget))]:
        try:
            res = _s1106_try(bid, os.path.join(UPLOAD_DIR, stored), {})
        except Exception as _ex:                                      # noqa: BLE001
            print("S1106 heal read %s: %s" % (st, type(_ex).__name__), file=_sys.stderr)
            continue
        if res is None:
            continue
        hdr = res[0] if isinstance(res, tuple) and res and isinstance(res[0], dict) else {}
        d = _s1106_db()
        try:
            r = d.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
            sets = {k: hdr[k] for k in ("vendor", "bill_date", "total_amount") if hdr.get(k) not in (None, "") and r[k] in (None, "")}
            if sets:
                d.execute("UPDATE bills SET %s WHERE id=?" % ", ".join("%s=?" % k for k in sets), tuple(sets.values()) + (bid,))
            d.commit()
        finally:
            d.close()
        out["moved"].append(st)
    return out


def s1106_undo():
    """Every change S1106 made (its 'doc_kind' and 'relane' audit lines), put back where it still stands as S1106 left it. -> how many."""
    n = 0
    d = _s1106_db()
    try:
        for a in d.execute("SELECT id, bill_id, action, detail FROM bill_audit WHERE who IN (?,?) AND action IN ('doc_kind','relane') "
                           "ORDER BY id DESC", (S1106_WHO, S1106_HEAL_WHO)).fetchall():
            try:
                x = json.loads(a["detail"] or "{}")
            except ValueError:
                continue
            if a["action"] == "doc_kind" and x.get("to") == "estimate":
                c = d.execute("UPDATE bills SET doc_kind=NULL, kind=? WHERE id=? AND doc_kind='estimate' AND COALESCE(kind,'')=?",
                              (x.get("kind_from"), a["bill_id"], x.get("kind_to") or ""))
            elif a["action"] == "relane" and x.get("to") == "pharmacy":
                later = [w for (w,) in d.execute("SELECT who FROM bill_audit WHERE bill_id=? AND id>? AND action IN (%s)"
                                                 % ",".join("?" * len(_S1106_PERSON_ACTS)), (a["bill_id"], a["id"]) + _S1106_PERSON_ACTS)
                         if (w or "").strip() and not (w or "").lower().startswith("server") and not re.match(r"S\d", w or "")]
                if later:
                    continue                                         # a person has acted on it since: theirs
                lane = x.get("from") or "clinic"
                hf = x.get("head_from") or {}
                c = d.execute("UPDATE bills SET lane=?, kind=?, doc_kind=NULL, status=?, subgroup=?, vendor=?, bill_no=?, bill_date=?, total_amount=? "
                              "WHERE id=? AND lane='pharmacy' AND kind='Summary' AND doc_kind='summary'",
                              (lane, x.get("kind_from"), x.get("status_from"), x.get("subgroup_from"), hf.get("vendor"), hf.get("bill_no"),
                               hf.get("bill_date"), hf.get("total_amount"), a["bill_id"]))
            else:
                continue
            if c.rowcount:
                d.execute("UPDATE bill_audit SET action=action || '_s1106_undone' WHERE id=?", (a["id"],))
                n += 1
        d.commit()
    finally:
        d.close()
    return n
# ---- S1106 end --------------------------------------------------------------------------------------------------------------------------


# ---- S1109 ------------------------------------------------------------------------------------------------------------------------------
# Kit S1109_SEP29_READINGS (06-Dec-2026, the Scan App chat's session 623) -- plan S616 v1.3 K3 (F-1999). One appended block.
# (1) THE READER GUARD, after every reading: a line whose name is only a number (digits with . , / - or spaces -- "3096065", "1.00") is never
#     an item. It is taken out of the reader's answer before the fill, and out of bill_items and the stored reading after it (the Sarvam
#     road too); audited 's1109_number_line'. A paper left with no items at all has its reading marked to be read again (claude_reading
#     ok=0 -- claude_reread fills a paper with no items), at most twice for one paper. Only that one shape: a short real name ("MEG QCS",
#     "Q2-7 CAP", "BIO D3 MAX", "D.F.O 4X GEL") is never touched -- 249 compared scans of the 06-Dec copy hold no other number-only line.
# (2) s1109_pass(mode): the 29-Sep batch B-0060..B-0101, read in BOTH bill_items and claude_reading.data. 'check' writes nothing;
#     'apply' (after the list is on the board) / 'undo'. Junk there = a number-only name, or a lone code shaped like "33BRC-06".
#     B-0086: its number lines out, read again by the app's own reader (its lines replaced by the reading, or simply gone when the reader
#     still cannot name them); the supplier's name set to Marg's spelling. B-0100: to the Clinic lane as a draft, its Pharmacy kind gone
#     (the owner's word 00:47 06-Dec: "move to sorting desk") -- on his sorting desk for him to place; nothing else about it is decided.
#     Dates of the batch left as they are (before 10-Oct). Every row changed is kept in s1109_before.json beside the database; undo puts
#     each one back.
import re as _re1109

S1109_WHO = "S1109 (plan K3)"
S1109_DESK_WHY = "S1109 -- the owner's word 00:47 06-Dec: move to sorting desk"
S1109_NUM = _re1109.compile(r"[\d\s.,/\-]+")
S1109_CODE = _re1109.compile(r"\d+[A-Za-z]+-\d+")
S1109_LO, S1109_HI = 60, 101
S1109_GUNINA_STAMP, S1109_GUNINA = "B-0086", "GUNINA PHARMACEUTICALS PVT LTD"
S1109_DESK_STAMP = "B-0100"
S1109_DROPPED = {}


def s1109_number_name(name):
    s = str(name or "").strip()
    return bool(s) and any(c.isdigit() for c in s) and bool(S1109_NUM.fullmatch(s))


S1729_PLACEHOLDER = _re1109.compile(r"(?:(?:item|line|text|name|product|description)?(?:unreadable|illegible|notreadable|notlegible|"
                                      r"unclear|unknown|cannotread|cantread|notclear)(?:item|line|text|name|product|description)?|na|nil|none|null|blank)")


def s1729_placeholder_name(name):
    """F-2011 (S1729): a name the reader gives a line it cannot read -- 'unreadable', '[illegible]', 'Unknown item', 'N/A', '???'."""
    s = str(name or "").strip()
    if not s:
        return False
    if not any(c.isalnum() for c in s):
        return True
    return bool(S1729_PLACEHOLDER.fullmatch(_re1109.sub(r"[^a-z]", "", s.lower())))


def s1729_drop_name(name):
    """S1109's guard, widened by F-2011: a number-only name or a placeholder is never an item's name."""
    return s1109_number_name(name) or s1729_placeholder_name(name)


def s1109_junk_name(name):
    s = str(name or "").strip()
    return s1109_number_name(s) or bool(S1109_CODE.fullmatch(s))


def _s1109_mask(s):
    s = str(s or "")
    dg = _re1109.sub(r"\D", "", s)
    return ("…" + dg[-4:]) if len(dg) >= 10 else s


def _s1109_name(it):
    if not isinstance(it, dict):
        return ""
    for k in ("name", "item_name", "item", "description", "product"):
        v = it.get(k)
        if isinstance(v, str) and v.strip():
            return v
    return ""


def _s1109_filter(items, test=None):
    test = test or s1729_drop_name                                  # S1729 (F-2011): placeholders too
    if not isinstance(items, list):
        return items, 0
    keep = [it for it in items if not test(_s1109_name(it))]
    return keep, len(items) - len(keep)


def _s1109_note(bid, n):
    if n:
        S1109_DROPPED[bid] = S1109_DROPPED.get(bid, 0) + n




def _s550_claude(bid, path):                                         # noqa: F811 -- S1109: a number is never an item's name
    res = _s550_claude_before_s1109(bid, path)
    try:
        if isinstance(res, tuple) and len(res) == 2 and isinstance(res[1], list):
            keep, n = _s1109_filter(res[1])
            if n:
                _s1109_note(bid, n)
                res = (res[0], keep)
    except Exception as _ex:                                          # noqa: BLE001
        print("S1109 guard: %s" % type(_ex).__name__, file=_sys.stderr)
    return res


def _s1109_after(bid):
    """After a fill: number-only lines out of bill_items and the stored reading; audited; a paper left empty is read again."""
    pre = S1109_DROPPED.pop(bid, 0)
    d = _s1106_db()
    try:
        rows = [r for r in d.execute("SELECT id, item_name FROM bill_items WHERE bill_id=?", (bid,)).fetchall()
                if s1729_drop_name(r["item_name"])]                      # S1729 (F-2011): placeholders too
        for r in rows:
            d.execute("DELETE FROM bill_items WHERE id=?", (r["id"],))
        nread, c = 0, None
        if d.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='claude_reading'").fetchone():
            c = d.execute("SELECT data FROM claude_reading WHERE bill_id=? AND ok=1", (bid,)).fetchone()
        if c is not None and c["data"]:
            data = json.loads(c["data"])
            if isinstance(data, dict) and isinstance(data.get("items"), list):
                keep, nread = _s1109_filter(data["items"])
                if nread:
                    data["items"] = keep
                    d.execute("UPDATE claude_reading SET data=? WHERE bill_id=?", (json.dumps(data, ensure_ascii=False), bid))
        if not (pre or rows or nread):
            return 0
        left = d.execute("SELECT COUNT(*) FROM bill_items WHERE bill_id=?", (bid,)).fetchone()[0]
        again = False
        if left == 0:
            asked = d.execute("SELECT COUNT(*) FROM bill_audit WHERE bill_id=? AND action='s1109_read_again'", (bid,)).fetchone()[0]
            if asked < 2 and c is not None:
                d.execute("UPDATE claude_reading SET ok=0, error='S1109: a line read as a number only -- read again' WHERE bill_id=?", (bid,))
                again = True
            b = d.execute("SELECT vendor, total_amount FROM bills WHERE id=?", (bid,)).fetchone()
            if b is not None and not (b["vendor"] or b["total_amount"]):
                d.execute("UPDATE bills SET ocr_status='empty' WHERE id=?", (bid,))
        _s1106_audit(d, bid, "s1109_number_line", {"dropped_before_save": pre, "removed_items": [_s1109_mask(r["item_name"]) for r in rows],
                                                   "removed_from_reading": nread, "items_left": left}, who=S1109_WHO)
        if again:
            _s1106_audit(d, bid, "s1109_read_again", {"why": "no items left after the number-only lines"}, who=S1109_WHO)
        d.commit()
        return pre + len(rows) + nread
    finally:
        d.close()




def _bg_extract(bid, path, _reading=None):                           # noqa: F811 -- S1109: the reader guard, after every reading
    try:
        if isinstance(_reading, tuple) and len(_reading) == 2 and isinstance(_reading[1], list):
            keep, n = _s1109_filter(_reading[1])
            if n:
                _s1109_note(bid, n)
                _reading = (_reading[0], keep)
    except Exception as _ex:                                          # noqa: BLE001
        print("S1109 guard: %s" % type(_ex).__name__, file=_sys.stderr)
    status = _bg_extract_before_s1109(bid, path, _reading)
    try:
        _s1109_after(bid)
    except Exception as _ex:                                          # noqa: BLE001
        print("S1109 guard: %s" % type(_ex).__name__, file=_sys.stderr)
    return status


def _s1109_no(stamp):
    m = _re1109.fullmatch(r"B-0*(\d+)", str(stamp or "").strip())
    return int(m.group(1)) if m else None


def _s1109_batch(d):
    return [b for b in d.execute("SELECT * FROM bills WHERE stamp_no LIKE 'B-%' ORDER BY id").fetchall()
            if _s1109_no(b["stamp_no"]) is not None and S1109_LO <= _s1109_no(b["stamp_no"]) <= S1109_HI]


def _s1109_lane(b):
    return (b["lane"] if "lane" in b.keys() and b["lane"] else KIND_LANE.get(b["kind"] or "", "clinic"))


def _s1109_reading(d, bid):
    r = d.execute("SELECT * FROM claude_reading WHERE bill_id=?", (bid,)).fetchone()
    if r is None or not r["data"]:
        return r, None
    try:
        data = json.loads(r["data"])
    except ValueError:
        return r, None
    return r, data if isinstance(data, dict) else None


def _s1109_finds(d, batch):
    out = []
    for b in batch:
        for r in d.execute("SELECT * FROM bill_items WHERE bill_id=? ORDER BY id", (b["id"],)).fetchall():
            if s1109_junk_name(r["item_name"]):
                out.append(("items", b, dict(r)))
        _r, data = _s1109_reading(d, b["id"])
        for i, it in enumerate((data or {}).get("items") or []):
            if s1109_junk_name(_s1109_name(it)):
                out.append(("reading", b, {"index": i, "item_name": _s1109_name(it), "quantity": (it or {}).get("qty")}))
    return out


def _s1109_line(f):
    where, b, r = f
    return "%s %s '%s'%s" % (b["stamp_no"], "item" if where == "items" else "reading", _s1109_mask(r.get("item_name")),
                            (" qty %s" % r.get("quantity")) if r.get("quantity") not in (None, "") else "")


def _s1109_linked(fin_db, bid):
    if not fin_db or not os.path.exists(fin_db):
        return False
    try:
        f = sqlite3.connect("file:%s?mode=ro" % fin_db, uri=True, timeout=10)
        try:
            return f.execute("SELECT 1 FROM purchase_scan_link WHERE asset_bill_id=?", (bid,)).fetchone() is not None
        finally:
            f.close()
    except sqlite3.Error:
        return True                                                   # unreadable: never moved on a guess


def _s1109_log_path():
    return os.path.join(os.path.dirname(os.path.abspath(DB_PATH)), "s1109_before.json")


def s1109_pass(mode="check", reread=True, fin_db=None):
    """The 29-Sep batch. -> dict(lines=[...], gunina=..., desk=..., reread=..., changed=n). mode 'check' writes nothing."""
    out = dict(lines=[], gunina="-", desk="-", reread="-", changed=0, batch=0)
    d = _s1106_db()
    try:
        _s1109_ensure_reading(d)
        batch = _s1109_batch(d)
        out["batch"] = len(batch)
        finds = _s1109_finds(d, batch)
        out["lines"] = [_s1109_line(f) for f in finds]
        by = {b["stamp_no"]: b for b in batch}
        g = by.get(S1109_GUNINA_STAMP)
        g_set = g is not None and (g["vendor"] or "") != S1109_GUNINA and (not g["vendor"] or "UNINA" in (g["vendor"] or "").upper())
        out["gunina"] = ("supplier '%s' -> '%s'" % (g["vendor"], S1109_GUNINA)) if g_set else ("as it is" if g is not None else "not found")
        k = by.get(S1109_DESK_STAMP)
        k_move = k is not None and _s1109_lane(k) == "pharmacy"
        if k_move and _s1109_linked(fin_db, k["id"]):
            k_move, out["desk"] = False, "not moved: it is paired with a Marg bill"
        elif k is None:
            out["desk"] = "not found"
        elif k_move:
            out["desk"] = "Pharmacy lane -> Clinic lane, draft (on the sorting desk)"
        else:
            out["desk"] = "already off the pharmacy lane (%s)" % _s1109_lane(k)
        if mode != "apply":
            return out
        run = dict(at=_now_ist(), items=[], readings={}, vendor={}, lane={}, new_items=[])
        for where, b, r in finds:
            if where == "items":
                run["items"].append(r)
                d.execute("DELETE FROM bill_items WHERE id=?", (r["id"],))
                _s1106_audit(d, b["id"], "s1109_line_removed", {"store": "items", "name": _s1109_mask(r["item_name"]), "qty": r.get("quantity")},
                             who=S1109_WHO)
        for bid in sorted({b["id"] for where, b, r in finds if where == "reading"}):
            row, data = _s1109_reading(d, bid)
            keep, n = _s1109_filter(data.get("items"), test=s1109_junk_name)
            run["readings"][str(bid)] = dict(row)
            data["items"] = keep
            d.execute("UPDATE claude_reading SET data=? WHERE bill_id=?", (json.dumps(data, ensure_ascii=False), bid))
            _s1106_audit(d, bid, "s1109_line_removed", {"store": "reading", "lines": n}, who=S1109_WHO)
        if g_set:
            run["vendor"][str(g["id"])] = g["vendor"]
            d.execute("UPDATE bills SET vendor=? WHERE id=?", (S1109_GUNINA, g["id"]))
            _s1106_audit(d, g["id"], "desk_fields", {"from": {"vendor": g["vendor"]}, "to": {"vendor": S1109_GUNINA}, "via": "S1109: Marg's spelling"},
                         who=S1109_WHO)
        if k_move:
            kind, status = _lane_kind_status("clinic")
            run["lane"][str(k["id"])] = dict(lane=k["lane"], kind=k["kind"], status=k["status"])
            d.execute("UPDATE bills SET lane='clinic', kind=?, status=? WHERE id=?", (kind, status, k["id"]))
            _s1106_audit(d, k["id"], "relane", {"from": "pharmacy", "to": "clinic", "status_from": k["status"], "status": status, "via": S1109_DESK_WHY},
                         who=S1109_WHO)
        changed = len(run["items"]) + len(run["readings"]) + len(run["vendor"]) + len(run["lane"])
        if changed:
            _s1109_log_add(run)
        d.commit()
        out["changed"] = changed
        if reread and g is not None and any(r["bill_id"] == g["id"] for r in run["items"]):
            out["reread"] = _s1109_reread(g["id"], run)
        return out
    finally:
        d.close()


def _s1109_ensure_reading(d):
    d.execute("CREATE TABLE IF NOT EXISTS claude_reading(bill_id INTEGER PRIMARY KEY, at TEXT NOT NULL, model TEXT, "
              "ok INTEGER NOT NULL DEFAULT 0, doc_kind TEXT, data TEXT, error TEXT)")


def _s1109_log_add(run):
    p = _s1109_log_path()
    log = {"runs": []}
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            log = json.load(fh)
    log["runs"].append(run)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(log, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def _s1109_reread(bid, run):
    """B-0086 read again by the app's own reader when it has no items left. -> words."""
    d = _s1106_db()
    try:
        b = d.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
        n = d.execute("SELECT COUNT(*) FROM bill_items WHERE bill_id=?", (bid,)).fetchone()[0]
        before = {r[0] for r in d.execute("SELECT id FROM bill_items WHERE bill_id=?", (bid,)).fetchall()}
    finally:
        d.close()
    if b is None or n:
        return "not needed (%d item(s) on the paper)" % n
    if not b["source_stored"]:
        return "no stored scan -- the lines stay gone"
    path = os.path.join(UPLOAD_DIR, b["source_stored"])
    res = _s550_claude(bid, path)
    if not (isinstance(res, tuple) and len(res) == 2 and res[1]):
        return "the reader could not name them -- the lines stay gone"
    _bg_extract(bid, path, _reading=res)
    d = _s1106_db()
    try:
        new = [r for r in d.execute("SELECT id, item_name FROM bill_items WHERE bill_id=? ORDER BY id", (bid,)).fetchall() if r["id"] not in before]
        if new:
            if run is not None:
                run["new_items"] = [r["id"] for r in new]
                p = _s1109_log_path()
                with open(p, encoding="utf-8") as fh:
                    log = json.load(fh)
                log["runs"][-1]["new_items"] = run["new_items"]
                with open(p + ".tmp", "w", encoding="utf-8") as fh:
                    json.dump(log, fh, ensure_ascii=False, indent=1)
                os.replace(p + ".tmp", p)
            _s1106_audit(d, bid, "s1109_read_again", {"why": "B-0086 read again (plan K3)", "items": [r["item_name"] for r in new]}, who=S1109_WHO)
            d.commit()
            return "read again: %s" % ", ".join(r["item_name"] for r in new)
        return "the reader could not name them -- the lines stay gone"
    finally:
        d.close()


def s1109_undo():
    """Every row the apply runs changed put back, newest run first. -> number of rows put back."""
    p = _s1109_log_path()
    if not os.path.exists(p):
        return 0
    with open(p, encoding="utf-8") as fh:
        log = json.load(fh)
    d = _s1106_db()
    n = 0
    try:
        for run in reversed(log.get("runs") or []):
            for iid in run.get("new_items") or []:
                n += d.execute("DELETE FROM bill_items WHERE id=?", (iid,)).rowcount
            for r in run.get("items") or []:
                cols = list(r.keys())
                d.execute("INSERT OR REPLACE INTO bill_items(%s) VALUES(%s)" % (",".join(cols), ",".join("?" * len(cols))), [r[c] for c in cols])
                n += 1
            for bid, r in (run.get("readings") or {}).items():
                cols = list(r.keys())
                d.execute("INSERT OR REPLACE INTO claude_reading(%s) VALUES(%s)" % (",".join(cols), ",".join("?" * len(cols))), [r[c] for c in cols])
                n += 1
            for bid, v in (run.get("vendor") or {}).items():
                d.execute("UPDATE bills SET vendor=? WHERE id=?", (v, int(bid)))
                n += 1
            for bid, v in (run.get("lane") or {}).items():
                d.execute("UPDATE bills SET lane=?, kind=?, status=? WHERE id=?", (v["lane"], v["kind"], v["status"], int(bid)))
                n += 1
            for bid in sorted({int(x) for x in list((run.get("readings") or {}).keys()) + list((run.get("vendor") or {}).keys())
                               + list((run.get("lane") or {}).keys())} | {r["bill_id"] for r in run.get("items") or []}):
                _s1106_audit(d, bid, "s1109_undo", {"run": run.get("at")}, who=S1109_WHO)
        d.commit()
    finally:
        d.close()
    os.replace(p, p + ".undone_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
    return n
# ---- S1109 end --------------------------------------------------------------------------------------------------------------------------


# ---- S1562 (23-Dec-2026, the Scan App chat's session 745, kit S1562_OT_DRUMS; mock-up v4 'proceed' 09:54) -----------------------------
#  The OT drums module (ot_drums.py): mounted here, guarded -- absent or failing, this app runs exactly as before. Its menu item
#  joins the one bar (the owner: OT drums, his page; a manager: the team's screen while otd.on is on). Undo: the kit's README line.
KIT_S1562 = "S1562_OT_DRUMS"
try:
    import ot_drums as _ot_drums
    _ot_drums.init(_sys.modules[__name__])
    _s1562_items_was = _s559_items

    def _s559_items(u):                                               # noqa: F811 -- S1562: + OT drums, before Machines
        out = _s1562_items_was(u)
        try:
            extra = list(_ot_drums.menu_items(_s559_role(u))) if out else []
            if extra:
                at = next((i for i, x in enumerate(out) if x[0] == "assets_list"), len(out))
                out = out[:at] + extra + out[at:]
        except Exception as _ex:                                      # noqa: BLE001
            print("S1562 menu: %s" % _ex, file=_sys.stderr)
        return out
except Exception as _ex_s1562:                                        # noqa: BLE001
    print("ot_drums NOT mounted: %s" % _ex_s1562, file=_sys.stderr)
# ---- S1562 end --------------------------------------------------------------------------------------------------------------------------


# ---- S1564 (23-Dec-2026, the Scan App chat's session 745, kit S1564_OT_STORE; mock-up v4 'proceed' 09:54, 'remaining builds' 11:07) -----
#  The OT store and package kits module (ot_store.py): mounted here, guarded -- absent or failing, this app runs exactly as before. Its
#  menu item joins the one bar after OT drums (the owner: OT store, his page; a manager: the team's screen while ots.on is on).
#  Undo: the kit's README line.
KIT_S1564 = "S1564_OT_STORE"
try:
    import ot_store as _ot_store
    _ot_store.init(_sys.modules[__name__])
    _s1564_items_was = _s559_items

    def _s559_items(u):                                               # noqa: F811 -- S1564: + OT store, before Machines
        out = _s1564_items_was(u)
        try:
            extra = list(_ot_store.menu_items(_s559_role(u))) if out else []
            if extra:
                at = next((i for i, x in enumerate(out) if x[0] == "assets_list"), len(out))
                out = out[:at] + extra + out[at:]
        except Exception as _ex:                                      # noqa: BLE001
            print("S1564 menu: %s" % _ex, file=_sys.stderr)
        return out
except Exception as _ex_s1564:                                        # noqa: BLE001
    print("ot_store NOT mounted: %s" % _ex_s1564, file=_sys.stderr)
# ---- S1564 end --------------------------------------------------------------------------------------------------------------------------


# ---- S1571 (23-Dec-2026, the Scan App chat's session 763, kit S1571_OTHERDOC_READ; his 'Proceed' 18:50 IST) -----------------------------
#  A bill scanned on the Other document lane by mistake (B-0470, Jugnu, 23-Dec; B-0234, 27-Oct) was never read: that lane is never put to
#  the reader (D747). otherdoc_read.py (cron, every 10 minutes) looks at each such paper ON OUR OWN SERVER first (local text reading,
#  nothing sent out) and writes its verdict into otherdoc_gate: 'bill' | 'not_bill' | 'private' | 'cannot'. Here, guarded:
#   1. _s601_asked widened a third time: a paper whose verdict is 'bill' is read like any bill (a person's section never is).
#   2. 'where it sits': an Other document paper not read says why ('being checked', 'not a bill', 'kept private') -- never the false
#      'Read failed -- scan again'.
#   3. its switch 'odr.on' on the one Switches card (ON when absent).
#  Absent table or any error: the app behaves exactly as before. Undo: the kit's README line.
KIT_S1571 = "S1571_OTHERDOC_READ"
S1571_PRIVATE = ("personal", "resume", "patient_paper")
S1571_WORDS = {None: ("Other document \u2014 being checked", "desk"),
               "bill": ("Other document \u2014 a bill: being read", "desk"),
               "not_bill": ("Other document \u2014 not a bill, not read", "off"),
               "private": ("Other document \u2014 kept private, not read", "off"),
               "cannot": ("Other document \u2014 not read: look at the paper", "desk")}
try:
    def _s1571_ensure():
        _d = sqlite3.connect(DB_PATH)
        try:
            _d.execute("CREATE TABLE IF NOT EXISTS otherdoc_gate (bill_id INTEGER PRIMARY KEY, verdict TEXT NOT NULL DEFAULT '', "
                       "why TEXT NOT NULL DEFAULT '', engine TEXT NOT NULL DEFAULT '', tries INTEGER NOT NULL DEFAULT 0, "
                       "result TEXT NOT NULL DEFAULT '', moved_to TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '')")
            _d.commit()
        finally:
            _d.close()
    _s1571_ensure()

    def _s1571_verdict(bid):
        """The gate's verdict for one paper, '' when none or on any error. Its own short connection (called from threads)."""
        try:
            _d = sqlite3.connect(DB_PATH)
            try:
                _r = _d.execute("SELECT verdict FROM otherdoc_gate WHERE bill_id=?", (bid,)).fetchone()
            finally:
                _d.close()
            return (_r[0] or "") if _r else ""
        except sqlite3.Error:
            return ""

    _s601_asked_before_s1571 = _s601_asked

    def _s601_asked(bid):                                                                 # noqa: F811 -- S1571
        """S731's test, widened by S1571: also a paper on Other document that our own server's text check found to be a bill
        (otherdoc_gate verdict 'bill'), never one in a person's section. _s550_claude, _s601_retry, _s618_lie read this name."""
        if _s601_asked_before_s1571(bid):
            return True
        try:
            if _s1571_verdict(bid) != "bill":
                return False
            _d = sqlite3.connect(DB_PATH); _d.row_factory = sqlite3.Row
            try:
                _r = _d.execute("SELECT lane, kind, subgroup FROM bills WHERE id=?", (bid,)).fetchone()
            finally:
                _d.close()
            if not _r or (_r["subgroup"] or "") in S1571_PRIVATE:
                return False
            return True
        except Exception:                                                                 # noqa: BLE001
            return False

    _s737_where_fn_before_s1571 = _s737_where_fn

    def _s737_where_fn(db, owner):                                                        # noqa: F811 -- S1571: honest words
        inner = _s737_where_fn_before_s1571(db, owner)
        try:
            gate = {r[0]: (r[1] or "") for r in db.execute("SELECT bill_id, verdict FROM otherdoc_gate")}
        except sqlite3.Error:
            return inner

        def where(b):
            w = inner(b)
            try:
                if (isinstance(w, tuple) and str(w[0]).startswith("Read failed")
                        and (b["lane"] or KIND_LANE.get(b["kind"], "clinic")) == "other_doc"
                        and (b["subgroup"] or "") not in S1571_PRIVATE):
                    return S1571_WORDS.get(gate.get(b["id"]) or None, w)
            except Exception:                                                             # noqa: BLE001
                pass
            return w
        return where

    try:
        _s1571_sw = _sys.modules.get("switches")
        if _s1571_sw is not None and hasattr(_s1571_sw, "register"):
            _s1571_sw.register("odr.on", "Read bills filed under Other document", "Scanning & papers",
                               "A paper on Other document that looks like a bill (checked on our own server, nothing sent) is read; "
                               "an unsorted one from a known supplier goes to that supplier's usual lane. Private papers never.", "on")
    except Exception as _ex:                                                              # noqa: BLE001
        print("S1571 switch: %s" % _ex, file=_sys.stderr)
except Exception as _ex_s1571:                                                            # noqa: BLE001
    print("S1571 NOT mounted: %s" % _ex_s1571, file=_sys.stderr)
# ---- S1571 end --------------------------------------------------------------------------------------------------------------------------


# ---- S1576 (23-Dec-2026, the Scan App chat's session 763, kit S1576_DESK_PHONE; his FINAL 22:25 IST on the mock-up) -------------------
#  The sorting desk on a phone and the Fold (desk_mobile.py): mounted here, guarded -- absent or failing, this app runs exactly as before.
#  The computer screen is not changed. Undo: the kit's README line.
KIT_S1576 = "S1576_DESK_PHONE"
try:
    import desk_mobile as _desk_mobile
    _desk_mobile.init(_sys.modules[__name__])
except Exception as _ex_s1576:                                        # noqa: BLE001
    print("desk_mobile NOT mounted: %s" % _ex_s1576, file=_sys.stderr)
# ---- S1576 end --------------------------------------------------------------------------------------------------------------------------


# ---- S1577 (23-Dec-2026, the Scan App chat's session 763, kit S1577_OT_STORE_LIBRARY; the OT sequence, step 2 and 3) -------------------
#  The OT store linked to the parent's OT master list (ot_library_link.py): mounted here after ot_store, guarded -- absent or failing,
#  this app runs exactly as before. Undo: the kit's README line.
KIT_S1577 = "S1577_OT_STORE_LIBRARY"
try:
    import ot_library_link as _ot_library_link
    _ot_library_link.init(_sys.modules[__name__])
except Exception as _ex_s1577:                                        # noqa: BLE001
    print("ot_library_link NOT mounted: %s" % _ex_s1577, file=_sys.stderr)
# ---- S1577 end --------------------------------------------------------------------------------------------------------------------------


# ---- S1581 (23-Dec-2026, the Scan App chat's session 763, kit S1581_OT_CASES; the OT sequence, step 5) -------------------
#  Round 2 of the OT store: a case on every used and kit given, the DTH pharmacy borrow (ot_cases.py): mounted here after ot_store, guarded -- absent or failing,
#  this app runs exactly as before. Undo: the kit's README line.
KIT_S1581 = "S1581_OT_CASES"
try:
    import ot_cases as _ot_cases
    _ot_cases.init(_sys.modules[__name__])
except Exception as _ex_s1581:                                        # noqa: BLE001
    print("ot_cases NOT mounted: %s" % _ex_s1581, file=_sys.stderr)
# ---- S1581 end --------------------------------------------------------------------------------------------------------------------------


# ---- S1584 (24-Dec-2026, the Scan App chat's session 763, kit S1584_OT_FIRST_COUNT; his 04:04 count page) -------------------
#  The one-time OT store count (ot_count.py): mounted here after ot_store, guarded -- absent or failing,
#  this app runs exactly as before. Undo: the kit's README line.
KIT_S1584 = "S1584_OT_FIRST_COUNT"
try:
    import ot_count as _ot_count
    _ot_count.init(_sys.modules[__name__])
except Exception as _ex_s1584:                                        # noqa: BLE001
    print("ot_count NOT mounted: %s" % _ex_s1584, file=_sys.stderr)
# ---- S1584 end --------------------------------------------------------------------------------------------------------------------------


# ---- S1742 (30-Dec-2026, the Scan App chat's session 826, kit S1742_EXPENSE_DOORS; his "Build" 16:17, D1768) ----------------------
#  Three read-only doors for the parent's expense feed (expense_doors.py): mounted last, guarded -- absent or failing, this app runs
#  exactly as before. Undo: the kit's README line.
KIT_S1742 = "S1742_EXPENSE_DOORS"
try:
    import expense_doors as _expense_doors
    _expense_doors.init(_sys.modules[__name__])
except Exception as _ex_s1742:                                        # noqa: BLE001
    print("expense_doors NOT mounted: %s" % _ex_s1742, file=_sys.stderr)
# ---- S1742 end --------------------------------------------------------------------------------------------------------------------------


# ---- S1772 (31-Dec-2026, the Scan App chat's session 826, kit S1772_OT_STORE_FLOW; his mock-up FINAL 15:46, D1784) ----------------
#  The OT store's new screens (ot_flow.py): laid over ot_store / ot_count / ot_cases, mounted last, guarded -- absent or failing, this
#  app runs exactly as before. The team sees them while ots.flow is ON. Undo: the kit's README line.
KIT_S1772 = "S1772_OT_STORE_FLOW"
try:
    import ot_flow as _ot_flow
    _ot_flow.init(_sys.modules[__name__])
except Exception as _ex_s1772:                                        # noqa: BLE001
    print("ot_flow NOT mounted: %s" % _ex_s1772, file=_sys.stderr)
# ---- S1772 end --------------------------------------------------------------------------------------------------------------------------
