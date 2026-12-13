#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""licences.py -- S1229_LICENCES_ONE_LIST (the Scan App, S677, 12-Dec-2026).

THE OWNER'S WORD
    09:19 (after S676's close): Envirad (biomedical waste agreement) sat in the asset register with no reminder -- every agreement,
    licence and certificate listed properly with its renewal date, reminders and the renewal flow. 09:38: alerts to him and Shavez,
    to the vendors by WhatsApp and/or e-mail, the renewal logged when done, a new document uploaded. 10:43: mock-up
    https://claude.ai/artifact/HERDuX2LXX9BLbjJCxiFW4 FINAL (boards 1-4); Nagar Nigam valid till 31-03-2027; Envirad two rows
    (NK Pathology 31-12-2026, Clinic 31-03-2027); Marg ERP licence valid till 03-12-2027 under Sanjeevni; AERB, fire NOC and the
    pollution board not needed; GST and the drug licence -- he will add their papers.

WHAT IT IS
    A part of the asset app, mounted from scanapp_home.py's init (one guarded block, after S1218's): if this file is absent or cannot
    load, the app runs exactly as before. It edits no other file. ONE date per licence: the renewals list's own row (renewal_item,
    renewals_one.py) -- this page is a view of those rows with what a licence needs beside them. At mount it re-binds, as S1216 does:
      renewals_one.GROUPS        + 'Sanjeevni' (the medical store's licences)
      renewals_one.renew_item    the licence's settings follow it to the next period (a Done on /renewals too)
      the /renewals page's top   + one link 'Licences & agreements ›'
      sorting_desk._s838_parts   Go to: 'Licences & agreements' in group 4 (Machines & renewals)
    Its pages (the /scanapp prefix is added by the app's middleware): the owner always; a manager (Shavez) only while the switch
    lic.on is ON (absent = OFF; the owner's button at the foot of the list); a manager never sees Personal or Vehicle rows.
      GET  /licences                       the list (board 1): by place, collapsible; papers still to add; Shavez's switch
      GET  /licences/<id>                  one licence (board 2): the date, the issuer, the paper, who is reminded, the vendor message,
                                           Renewed ✓ (renewed on, new valid till, paid, paid from, paper now / to come), history
      POST /licences/<id>/settings         who is reminded, remind before, the issuer, the vendor message (off / on my tap / automatic)
      POST /licences/<id>/ask              ask the vendor now: WhatsApp (the tapping phone's own wa.me) or e-mail (mailto) -- logged
      POST /licences/<id>/renewed          renewals_one.done_item + the day it was renewed + the account; then the new period's page
      GET|POST /licences/add               add a licence / agreement (board 3) -- the paper (file / scan / a scanned paper), dates, who
      POST /licences/switch                the owner: Shavez's switch
WHERE IT WRITES
    renewal_item / renewal_done / renewal_paper only through renewals_one's own functions (add_item, done_item, fix_expiry, add_paper,
    keep_paper); its own tables (additive, made at mount): lic_meta (one row per open licence: issuer, asset, vendor, who is
    reminded, the vendor message), lic_event (its history: added, settings, asked, renewed), lic_pending (a licence still without a
    date or a paper), lic_done_acct (the account a renewal was paid from). Never deletes a row.
NOT YET (the next kits of plan S677): the push to his phone and Shavez's (the parent's), the line on Shavez's morning list, the
    automatic vendor message from the reception phone (Sanjeevni's queue). Until then: the 08:42 renewals mail and 'Ask now'.
THE DATA STEP (installer, once, guarded): heal_s1229(db) -- his 10:43 answers applied; a second run changes nothing.
"""
import datetime
import re
import sqlite3
import sys
import urllib.parse

from flask import abort, g, redirect, render_template_string, request, url_for

VERSION = "S1229"
SWITCH = "lic.on"
AR = None
RN = None
MOUNTED = False
TODAY = None
OLD = {}
WHO_STEP = "S1229 (his word 10:43 12-Dec)"
PLACES = (("Clinic", "Dr Manoj Clinic"), ("NK Pathology", "NK Pathology"), ("Civic", "Civic (Nagar Nigam)"), ("Sanjeevni", "Sanjeevni"))
ADD_PLACES = ("Clinic", "NK Pathology", "Sanjeevni", "Civic", "Personal")
SUBS = re.compile(r"docterz|myoperator|hostinger|webuzo|godaddy|domain|\bvps\b|subscription|\bserver\b|claude|\bemr\b", re.I)
SKIP = re.compile(r"\bservice\b", re.I)
REMIND = (30, 45, 60, 90)
ACCOUNTS = ("Clinic account", "NK account", "Sanjeevni account", "Dr MK", "Cash")
VMODES = (("off", "Off"), ("tap", "On my tap"), ("auto", "Automatic"))
CLINIC = "Dr Manoj Agarwal Clinic, Bareilly"
DDL = (
    """CREATE TABLE IF NOT EXISTS lic_meta(
         item_id INTEGER PRIMARY KEY, kind TEXT NOT NULL DEFAULT 'licence', asset_id INTEGER, vendor_id INTEGER,
         issuer TEXT NOT NULL DEFAULT '', remind_mk INTEGER NOT NULL DEFAULT 1, remind_sh INTEGER NOT NULL DEFAULT 1,
         vmode TEXT NOT NULL DEFAULT 'off', v_wa INTEGER NOT NULL DEFAULT 1, v_em INTEGER NOT NULL DEFAULT 1,
         updated_at TEXT NOT NULL DEFAULT '', updated_by TEXT NOT NULL DEFAULT '')""",
    """CREATE TABLE IF NOT EXISTS lic_event(
         id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, at TEXT NOT NULL, what TEXT NOT NULL, channel TEXT NOT NULL DEFAULT '',
         by_whom TEXT NOT NULL DEFAULT '', text TEXT NOT NULL DEFAULT '')""",
    "CREATE INDEX IF NOT EXISTS lic_event_item ON lic_event(item_id, id)",
    """CREATE TABLE IF NOT EXISTS lic_pending(
         id INTEGER PRIMARY KEY, what TEXT NOT NULL UNIQUE, grp TEXT NOT NULL DEFAULT '', asset_id INTEGER, issuer TEXT NOT NULL DEFAULT '',
         note TEXT NOT NULL DEFAULT '', item_id INTEGER, created_at TEXT NOT NULL, closed_at TEXT)""",
    """CREATE TABLE IF NOT EXISTS lic_done_acct(done_id INTEGER PRIMARY KEY, account TEXT NOT NULL)""",
)
TABLES = ("lic_meta", "lic_event", "lic_pending", "lic_done_acct")


# ------------------------------------------------------------------------------------------------------------- small helpers
def today():
    if TODAY:
        return datetime.date.fromisoformat(TODAY)
    return RN.today() if RN is not None else datetime.date.today()


def now_s():
    return RN.now_s() if RN is not None else datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def esc(s):
    return (str(s if s is not None else "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


def dmy(iso):
    try:
        return datetime.date.fromisoformat(str(iso)[:10]).strftime("%d-%m-%Y")
    except (TypeError, ValueError):
        return str(iso or "")


def to_iso(s):
    """'2027-03-31' or '31-03-2027' / '31/03/2027' -> '2027-03-31'; '' when not a date."""
    s = str(s or "").strip()
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", s)
    if not m:
        m2 = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})", s)
        if not m2:
            return ""
        s = "%s-%02d-%02d" % (m2.group(3), int(m2.group(2)), int(m2.group(1)))
    try:
        return datetime.date.fromisoformat(s).isoformat()
    except ValueError:
        return ""


def add_months(iso, n):
    d = datetime.date.fromisoformat(iso)
    y, m = divmod(d.month - 1 + int(n or 0), 12)
    for day in (d.day, 30, 29, 28):
        try:
            return datetime.date(d.year + y, m + 1, day).isoformat()
        except ValueError:
            continue
    return iso


def days_word(d):
    if d < 0:
        return "%d day%s over" % (-d, "" if d == -1 else "s")
    if d == 0:
        return "today"
    if d > 400:
        return "%d years" % round(d / 365.0) if d > 700 else "%d days" % d
    return "%d day%s" % (d, "" if d == 1 else "s")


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


def _setting(db, key):
    try:
        r = db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return r[0] if r else None
    except sqlite3.Error:
        return None


def switch_on(db):
    return (_setting(db, SWITCH) or "").strip().lower() in ("1", "on", "yes", "true")


def may_use(db, role):
    return role == "owner" or (role == "manager" and switch_on(db))


def ensure(db):
    for s in DDL:
        db.execute(s)
    db.commit()


def ensure_path(path):
    c = sqlite3.connect(path, timeout=30)
    try:
        ensure(c)
    finally:
        c.close()


def event(db, item_id, what, channel="", text="", who=""):
    db.execute("INSERT INTO lic_event(item_id, at, what, channel, by_whom, text) VALUES(?,?,?,?,?,?)",
               (item_id, now_s(), what, channel, who or "", str(text or "")[:400]))


def vendor_of(db, vid):
    if not vid:
        return None
    return db.execute("SELECT * FROM vendors WHERE id=?", (vid,)).fetchone()


def vendor_by_name(db, name):
    n = str(name or "").strip()
    if not n:
        return None
    rows = db.execute("SELECT * FROM vendors WHERE LOWER(TRIM(name))=LOWER(?)", (n,)).fetchall()
    return rows[0] if len(rows) == 1 else None


def wa_digits(phone):
    d = re.sub(r"\D", "", str(phone or ""))
    if len(d) == 10:
        d = "91" + d
    return d if len(d) >= 11 else ""


def email_of(v):
    e = str((v["email"] if v is not None else "") or "").strip()
    return e if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", e) else ""


# ------------------------------------------------------------------------------------------------------------- the data
def meta(db, r):
    """The licence's settings: its lic_meta row, else the defaults (nothing is written by reading)."""
    m = db.execute("SELECT * FROM lic_meta WHERE item_id=?", (r["id"],)).fetchone()
    if m is not None:
        return dict(m)
    return {"item_id": r["id"], "kind": "subscription" if SUBS.search(r["what"] or "") else "licence", "asset_id": None,
            "vendor_id": None, "issuer": "", "remind_mk": 1, "remind_sh": 0 if r["grp"] in RN.OWNER_ONLY else 1,
            "vmode": "off", "v_wa": 1, "v_em": 1, "updated_at": "", "updated_by": ""}


def put_meta(db, item_id, **kw):
    r = db.execute("SELECT * FROM renewal_item WHERE id=?", (item_id,)).fetchone()
    m = meta(db, r)
    m.update(kw)
    m["item_id"] = item_id
    cols = ("item_id", "kind", "asset_id", "vendor_id", "issuer", "remind_mk", "remind_sh", "vmode", "v_wa", "v_em", "updated_at", "updated_by")
    m["updated_at"] = now_s()
    db.execute("INSERT OR REPLACE INTO lic_meta(%s) VALUES(%s)" % (",".join(cols), ",".join("?" * len(cols))), tuple(m.get(c) for c in cols))


def carry(db, old_id, new_id):
    """The settings follow the licence to its next period (renew_item made new_id from old_id)."""
    m = db.execute("SELECT * FROM lic_meta WHERE item_id=?", (old_id,)).fetchone()
    if m is not None and db.execute("SELECT 1 FROM lic_meta WHERE item_id=?", (new_id,)).fetchone() is None:
        d = dict(m)
        d["item_id"] = new_id
        db.execute("INSERT INTO lic_meta(%s) VALUES(%s)" % (",".join(d), ",".join("?" * len(d))), tuple(d.values()))


def is_licence(db, r, role):
    if r["grp"] not in RN.groups_for(role):
        return False
    if db.execute("SELECT 1 FROM lic_meta WHERE item_id=?", (r["id"],)).fetchone():
        return True
    if r["grp"] not in dict(PLACES):
        return False
    return (r["source"] or "") != "rm" and not SKIP.search(r["what"] or "")


def paper_state(db, r, m):
    """('kept', href) | ('asset', href) | ('', '')."""
    p = RN.paper_of(db, r["id"])
    if p is not None:
        try:
            return "kept", url_for("s1130_paper_file", pid=p["id"])
        except Exception:                                            # noqa: BLE001
            return "kept", ""
    if m.get("asset_id"):
        a = db.execute("SELECT id FROM attachments WHERE entity='asset' AND entity_id=? ORDER BY id DESC LIMIT 1", (m["asset_id"],)).fetchone()
        if a is not None:
            return "asset", url_for("asset_view", aid=m["asset_id"]) if "asset_view" in AR.app.view_functions else ""
    return "", ""


def row_view(db, r):
    m = meta(db, r)
    d = RN.days_left(r["expires_on"], today())
    st = "red" if d <= 30 else ("amber" if d <= int(r["remind_days"] or 45) else "")      # board 1: inside 30 days red
    ps, phref = paper_state(db, r, m)
    v = vendor_of(db, m.get("vendor_id"))
    by = (v["name"] if v is not None else "") or m.get("issuer") or ""
    vm = dict(VMODES).get(m.get("vmode") or "off", "Off")
    if (m.get("vmode") or "off") != "off":
        ch = [w for k, w in (("v_wa", "WhatsApp"), ("v_em", "e-mail")) if m.get(k)]
        vm += (" · " + " + ".join(ch)) if ch else ""
    return {"id": r["id"], "what": r["what"], "grp": r["grp"], "by": by, "till": dmy(r["expires_on"]), "days": d,
            "left": days_word(d), "state": st or "", "paper": {"kept": "✓ kept", "asset": "scan on the asset"}.get(ps, "missing"),
            "paper_href": phref, "msg": vm, "kind": m["kind"], "remind": int(r["remind_days"] or 45)}


def licences(db, role):
    out = []
    for r in db.execute("SELECT * FROM renewal_item WHERE closed=0 ORDER BY expires_on, what").fetchall():
        if is_licence(db, r, role):
            out.append(row_view(db, r))
    return out


def pending(db, role):
    gs = set(RN.groups_for(role)) | {""}
    return [dict(p) for p in db.execute("SELECT * FROM lic_pending WHERE closed_at IS NULL ORDER BY id").fetchall() if p["grp"] in gs]


def history(db, r):
    """The licence's earlier periods (newest first) and its events, for the page."""
    periods, cur = [], r["id"]
    for _ in range(40):
        p = db.execute("SELECT * FROM renewal_item WHERE replaced_by=? ORDER BY id DESC LIMIT 1", (cur,)).fetchone()
        if p is None:
            break
        dn = db.execute("SELECT d.*, a.account FROM renewal_done d LEFT JOIN lic_done_acct a ON a.done_id=d.id WHERE d.item_id=? "
                        "ORDER BY d.id DESC LIMIT 1", (p["id"],)).fetchone()
        pp = RN.paper_of(db, p["id"])
        periods.append({"till": dmy(p["expires_on"]), "renewed": dmy(p["renewed_on"]) if p["renewed_on"] else "",
                        "paid": ("Rs %s" % _inr(dn["paid"])) if dn is not None and dn["paid"] not in (None, "") else "",
                        "account": (dn["account"] or "") if dn is not None else "",
                        "paper": url_for("s1130_paper_file", pid=pp["id"]) if pp is not None else ""})
        cur = p["id"]
    ids = [r["id"]] + [x for x in _chain_ids(db, r["id"])]
    evs = db.execute("SELECT * FROM lic_event WHERE item_id IN (%s) ORDER BY id DESC LIMIT 40" % ",".join("?" * len(ids)), ids).fetchall()
    events = [{"at": dmy(e["at"][:10]) + " " + e["at"][11:16], "line": _ev_line(e)} for e in evs]
    return periods, events


def _chain_ids(db, item_id):
    out, cur = [], item_id
    for _ in range(40):
        p = db.execute("SELECT id FROM renewal_item WHERE replaced_by=? ORDER BY id DESC LIMIT 1", (cur,)).fetchone()
        if p is None:
            break
        out.append(p["id"])
        cur = p["id"]
    return out


def _ev_line(e):
    by = (" · by %s" % e["by_whom"]) if e["by_whom"] else ""
    w = e["what"]
    if w == "asked":
        return "asked the vendor (%s)%s" % ({"wa": "WhatsApp", "em": "e-mail"}.get(e["channel"], e["channel"]), by)
    if w == "renewed":
        return "renewed — %s%s" % (e["text"], by)
    if w == "settings":
        return "settings changed — %s%s" % (e["text"], by)
    if w == "added":
        return "added to the list%s" % by
    return "%s %s%s" % (w, e["text"], by)


def _inr(x):
    try:
        v = int(round(float(x)))
    except (TypeError, ValueError):
        return str(x or "")
    s = "%d" % v
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return s


def ask_text(r, v, who):
    what = r["what"]
    till = dmy(r["expires_on"])
    wa = ("Namaste, this is %s. Our %s is valid till %s. Please send the renewal and the new certificate. — %s, the clinic"
          % (CLINIC, what, till, who or "Dr Manoj Agarwal"))
    subj = "Renewal — %s (valid till %s)" % (what, till)
    body = ("Dear %s team,\n\nOur %s ends on %s. Kindly share the renewal amount and the new certificate.\n\nRegards,\n%s"
            % ((v["name"] if v is not None else "") or "", what, till, CLINIC))
    return wa, subj, body


# ------------------------------------------------------------------------------------------------------------- the data step
def heal_s1229(db, dry=False):
    """His 10:43 answers applied, once (a second run changes nothing). Returns (changes, lines). No commit."""
    lines, n = [], 0
    who = WHO_STEP

    def one(sql, args=()):
        rows = db.execute(sql, args).fetchall()
        return rows[0] if len(rows) == 1 else None

    def ent_asset(name_like, ent_like):
        return one("SELECT a.* FROM assets a LEFT JOIN entities e ON e.id=a.entity_id WHERE a.category='Document / Licence' "
                   "AND LOWER(a.name) LIKE ? AND LOWER(COALESCE(e.name,'')) LIKE ?", (name_like, ent_like))

    def resolve_asset_dates(a):
        c = 0
        if a is not None:
            c = db.execute("UPDATE expiries SET resolved=1 WHERE entity='asset' AND entity_id=? AND resolved=0", (a["id"],)).rowcount
        return c

    env = one("SELECT * FROM vendors WHERE UPPER(name) LIKE 'ENVIRAD MEDICARE%'")
    fuj = one("SELECT * FROM vendors WHERE UPPER(name) LIKE 'FUJIFILM INDIA%'")
    # 1 . Nagar Nigam -- valid till 31-03-2027 (both), each linked to its asset, the asset's own date retired
    for place, el in (("Clinic", "%clinic%"), ("NK Pathology", "%nk%")):
        r = one("SELECT * FROM renewal_item WHERE closed=0 AND LOWER(what) LIKE 'nagar nigam renewal%' AND LOWER(what) LIKE ?",
                ("%clinic%" if place == "Clinic" else "%nk%",))
        a = ent_asset("nagar nigam%", el)
        if r is None:
            lines.append("  nagar nigam %s: the renewal row NOT FOUND exactly once" % place)
            continue
        ch = 0
        if r["expires_on"] != "2027-03-31":
            if not dry:
                RN.fix_expiry(db, r["id"], "2027-03-31", who=who)
            ch += 1
        if db.execute("SELECT 1 FROM lic_meta WHERE item_id=?", (r["id"],)).fetchone() is None:
            if not dry:
                put_meta(db, r["id"], kind="licence", asset_id=a["id"] if a is not None else None, issuer="Nagar Nigam", vmode="off",
                         updated_by=who)
            ch += 1
        ch += resolve_asset_dates(a) if not dry else 0
        n += ch
        lines.append("  nagar nigam %s: valid till 31-03-2027, the asset %s (%d change%s)"
                     % (place, "linked" if a is not None else "NOT FOUND", ch, "" if ch == 1 else "s"))
    # 2 . Envirad -- the one 'x2' row becomes two: NK Pathology 31-12-2026, Clinic 31-03-2027
    x2 = one("SELECT * FROM renewal_item WHERE closed=0 AND LOWER(what) LIKE 'biomedical waste authori%'")
    if x2 is not None:
        if not dry:
            db.execute("UPDATE renewal_item SET closed=1, closed_at=?, note=TRIM(note || ' -- S1229: split into two rows (Clinic, NK "
                       "Pathology), his word 12-Dec') WHERE id=? AND closed=0", (now_s(), x2["id"]))
            db.execute("DELETE FROM renewal_nag WHERE item_id=?", (x2["id"],))
        n += 1
        lines.append("  biomedical waste: the one row for both places closed (kept as history)")
    for place, el, till in (("NK Pathology", "%nk%", "2026-12-31"), ("Clinic", "%clinic%", "2027-03-31")):
        a = ent_asset("envirad%", el)
        what = "Biomedical waste agreement — %s (Envirad)" % place
        have = one("SELECT r.* FROM renewal_item r WHERE r.closed=0 AND r.what=?", (what,))
        if have is None:
            if not dry:
                iid = RN.add_item(db, what, place, till, remind_days=30, every_months=12, source="licences", who=who)
                put_meta(db, iid, kind="licence", asset_id=a["id"] if a is not None else None, vendor_id=env["id"] if env is not None else None,
                         issuer=env["name"] if env is not None else "Envirad", remind_mk=1, remind_sh=1, vmode="tap", v_wa=1, v_em=1,
                         updated_by=who)
                event(db, iid, "added", who=who)
            n += 1
            n += resolve_asset_dates(a) if not dry else 0
            lines.append("  biomedical waste %s: valid till %s, Envirad, the asset %s" % (place, dmy(till), "linked" if a is not None else "NOT FOUND"))
        else:
            lines.append("  biomedical waste %s: already there" % place)
    # 3 . Marg ERP licence -- Sanjeevni, valid till 03-12-2027
    mg = one("SELECT * FROM renewal_item WHERE closed=0 AND LOWER(what) LIKE 'marg erp licen%'")
    if mg is None:
        lines.append("  marg: the row NOT FOUND exactly once")
    else:
        ch = 0
        if mg["grp"] != "Sanjeevni":
            if not dry:
                db.execute("UPDATE renewal_item SET grp='Sanjeevni' WHERE id=? AND closed=0", (mg["id"],))
            ch += 1
        if mg["expires_on"] != "2027-12-03":
            if not dry:
                RN.fix_expiry(db, mg["id"], "2027-12-03", who=who)
            ch += 1
        if db.execute("SELECT 1 FROM lic_meta WHERE item_id=?", (mg["id"],)).fetchone() is None:
            if not dry:
                put_meta(db, mg["id"], kind="licence", issuer="Marg", vmode="off", updated_by=who)
            ch += 1
        n += ch
        lines.append("  marg ERP licence: Sanjeevni, valid till 03-12-2027 (%d change%s)" % (ch, "" if ch == 1 else "s"))
    # 4 . the two vendor doubles: the assets point at the full name; the double is marked, never deleted
    for short, main in (("Envirad", env), ("Fujifilm", fuj)):
        dup = one("SELECT * FROM vendors WHERE LOWER(TRIM(name))=LOWER(?)", (short,))
        if main is None or dup is None:
            lines.append("  vendor %s: nothing to merge" % short)
            continue
        c = db.execute("SELECT COUNT(*) FROM assets WHERE TRIM(vendor)=?", (dup["name"],)).fetchone()[0]
        mark = "merged into %s (S1229)" % main["name"]
        c2 = 0 if mark in (dup["notes"] or "") else 1
        c3 = db.execute("SELECT COUNT(*) FROM vendor_contacts WHERE vendor_id=?", (dup["id"],)).fetchone()[0]
        if not dry:
            db.execute("UPDATE assets SET vendor=? WHERE TRIM(vendor)=?", (main["name"], dup["name"]))
            db.execute("UPDATE vendor_contacts SET vendor_id=? WHERE vendor_id=?", (main["id"], dup["id"]))
            if c2:
                db.execute("UPDATE vendors SET notes=TRIM(COALESCE(notes,'') || ' ' || ?) WHERE id=?", (mark, dup["id"]))
        n += c + c2 + c3
        lines.append("  vendor %s -> %s: %d asset%s, %d contact%s moved%s" % (short, main["name"], c, "" if c == 1 else "s", c3,
                                                                                "" if c3 == 1 else "s", ", the double marked" if c2 else ""))
    # 5 . papers he will add (no date yet)
    lab_nk = one("SELECT * FROM assets WHERE LOWER(name) LIKE '%labmate%' AND LOWER(name) LIKE '%lab pc%'")
    lab_dth = one("SELECT * FROM assets WHERE LOWER(name) LIKE '%labmate%' AND LOWER(name) LIKE '%dth%'")
    for what, grp, a, issuer, note in (("Labmate ERP licence — lab PC (under AMC)", "NK Pathology", lab_nk, "Labmate", "details to come"),
                                        ("Labmate ERP licence — DTH laptop", "NK Pathology", lab_dth, "Labmate", "details to come"),
                                        ("Drug licence", "Sanjeevni", None, "", "he will add the paper"),
                                        ("GST registration", "", None, "", "he will add the paper; the place is chosen when added")):
        if db.execute("SELECT 1 FROM lic_pending WHERE what=?", (what,)).fetchone() is None:
            if not dry:
                db.execute("INSERT INTO lic_pending(what, grp, asset_id, issuer, note, created_at) VALUES(?,?,?,?,?,?)",
                           (what, grp, a["id"] if a is not None else None, issuer, note, now_s()))
            n += 1
            lines.append("  to add: %s" % what)
    lines.append("DATA: %d change%s%s" % (n, "" if n == 1 else "s", " (dry)" if dry else ""))
    return n, lines


# ------------------------------------------------------------------------------------------------------------- the pages
STYLE = """<style>
.s1229{max-width:960px;margin:0 auto;font-size:15px}
.s1229 .hd{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin:0 0 10px}
.s1229 h2{margin:0}.s1229 .m{color:#5A5A5A;font-size:13px}
.s1229 .chips{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 12px}
.s1229 .chip{border-radius:999px;padding:6px 12px;font-size:13px;background:#fff;border:1px solid #C9CFCF}
.s1229 .chip.red{background:#FDECEC;color:#8A0016;border-color:#F2C4C4;font-weight:600}.s1229 .chip.amber{background:#FFF4E5;color:#8A4B00;border-color:#F0D3A6;font-weight:600}
.s1229 details.grp,.s1229 .box{background:#fff;border:1px solid #DDE2E2;border-radius:12px;margin:0 0 12px}
.s1229 details.grp>summary{cursor:pointer;padding:12px 14px;font-weight:700;list-style:none;min-height:24px}
.s1229 table{width:100%;border-collapse:collapse;font-size:14px}.s1229 th{text-align:left;font-size:12px;color:#5A5A5A;font-weight:600;padding:6px 14px;border-top:1px solid #EEF1F1}
.s1229 td{padding:9px 14px;border-top:1px solid #EEF1F1;vertical-align:top}.s1229 tr.red td{background:#FDF5F5}
.s1229 .d-red{color:#8A0016;font-weight:700}.s1229 .d-amber{color:#8A4B00;font-weight:700}
.s1229 .box{padding:12px 14px}.s1229 .btn{display:inline-block;background:#0B5F5F;color:#fff;border:0;border-radius:10px;padding:10px 14px;font:inherit;font-weight:700;text-decoration:none;cursor:pointer;min-height:24px}
.s1229 .btn.ghost{background:#fff;color:#0B5F5F;border:1px solid #0B5F5F}.s1229 .btn.small{padding:6px 10px;font-size:13px}
.s1229 label{display:flex;flex-direction:column;gap:4px;font-size:14px;font-weight:600;margin:0 0 10px}
.s1229 input[type=text],.s1229 input[type=date],.s1229 select{font:inherit;padding:8px 10px;border:1px solid #C9CFCF;border-radius:8px;min-height:24px;max-width:420px}
.s1229 .row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}.s1229 .opt{font-weight:400;flex-direction:row;align-items:center;gap:6px;margin:0}
.s1229 .big{border-radius:12px;padding:12px 14px;display:flex;justify-content:space-between;align-items:center;margin:0 0 12px}
.s1229 .err{background:#FDECEC;color:#8A0016;border-radius:10px;padding:10px 12px;margin:0 0 12px}
</style>"""

LIST_TPL = STYLE + """<div class=s1229>
<div class=hd><div><h2>Licences &amp; agreements</h2><div class=m>Every licence, agreement, certificate and contract — one list, one date each (the renewals list's own row)</div></div>
<a class=btn href="{{url_for('s1229_add')}}">+ Add new</a></div>
<div class=chips>{% if n_red %}<span class="chip red">{{n_red}} due inside 30 days or over</span>{% endif %}{% if n_amber %}<span class="chip amber">{{n_amber}} inside their reminder time</span>{% endif %}
{% if pend %}<span class=chip>{{pend|length}} still to add</span>{% endif %}<span class=chip>{{n_nopaper}} without the current paper</span></div>
{% if pend %}<div class=box id=s1229pend><b>Still to add — a paper or a date</b>
{% for p in pend %}<div class=row style="justify-content:space-between;border-top:1px solid #EEF1F1;padding:8px 0;margin-top:6px"><span>{{p.what}}{% if p.grp %} <span class=m>· {{p.grp}}</span>{% endif %}{% if p.note %} <span class=m>· {{p.note}}</span>{% endif %}</span>
<a class="btn small ghost" href="{{url_for('s1229_add', pending=p.id)}}">Add it</a></div>{% endfor %}</div>{% endif %}
{% for g in groups %}<details class=grp {{'open' if g.open}} id="s1229g{{loop.index}}"><summary>{{g.name}} <span class=m>({{g.rows|length}})</span></summary>
<div style="overflow-x:auto"><table><tr><th style="width:34%">What</th><th style="width:20%">Issued by</th><th style="width:16%">Valid till</th><th style="width:12%">Paper</th><th style="width:18%">Vendor message</th></tr>
{% for r in g.rows %}<tr class="{{'red' if r.state=='red'}}"><td><a href="{{url_for('s1229_item', item_id=r.id)}}" style="font-weight:600">{{r.what}}</a></td><td>{{r.by}}</td>
<td><span class="{{'d-red' if r.state=='red' else ('d-amber' if r.state=='amber' else '')}}">{{r.till}}</span><div class=m>{{r.left}}</div></td>
<td>{% if r.paper_href %}<a href="{{r.paper_href}}">{{r.paper}}</a>{% else %}{{r.paper}}{% endif %}</td><td class=m>{{r.msg}}</td></tr>{% endfor %}
</table></div></details>{% endfor %}
{% if not groups %}<div class=box>Nothing on the list yet.</div>{% endif %}
<div class=m style="margin:4px 0 10px">Shavez sees Clinic, NK Pathology, Civic and Sanjeevni; your personal papers and the vehicles stay yours alone (Vehicles: Repair &amp; maintenance → Vehicles). Reminders today: the 08:42 renewals mail; the phone and Shavez's morning list come with the next step.</div>
{% if is_owner %}<form method=post action="{{url_for('s1229_switch')}}" class=box id=s1229sw><b>Shavez sees this page:</b> {{'ON' if sw else 'OFF'}}
<button class="btn small {{'ghost' if sw}}" name=on value="{{'0' if sw else '1'}}">{{'Switch off' if sw else 'Switch on'}}</button></form>{% endif %}
</div>"""

ITEM_TPL = STYLE + """<div class=s1229>
<div class=m><a href="{{url_for('s1229_list')}}">‹ Licences &amp; agreements</a></div>
<h2 style="margin:4px 0 10px">{{r.what}} <span class=m style="font-weight:400">· {{r.grp}}</span></h2>
{% if msg %}<div class=err>{{msg}}</div>{% endif %}
<div class=big style="background:{{'#FDECEC' if v.state=='red' else ('#FFF4E5' if v.state=='amber' else '#EEF5F5')}}"><div><div class=m>Valid till</div><b style="font-size:20px">{{v.till}}</b></div><b>{{v.left}}</b></div>
<div class=box><div><span class=m>Issued by</span> · <b>{{v.by or '—'}}</b>{% if vend %} <span class=m>· phone {{'✓' if wa else '✗'}} · e-mail {{'✓' if em else '✗'}} (from the Vendors page)</span>{% endif %}</div>
<div><span class=m>Number</span> · {{('…' + r.last4) if r.last4 else '—'}} <span class=m>· repeats {{every}} · remind {{v.remind}} days before</span></div>
{% if asset_href %}<div><a href="{{asset_href}}">Its asset page (the scan kept there) ›</a></div>{% endif %}
{% if v.paper_href %}<div style="margin-top:6px"><a href="{{v.paper_href}}" style="font-weight:600">View the current paper ›</a></div>{% else %}<div class=m style="margin-top:6px">No paper kept with this row yet.</div>{% endif %}
{% if can %}<details id=paper {{'open' if open_paper}}><summary style="cursor:pointer;margin-top:8px;font-weight:600;color:#0B5F5F">Add the paper</summary>{{keep|safe}}</details>{% endif %}</div>
{% if can %}<form method=post action="{{url_for('s1229_settings', item_id=r.id)}}" class=box id=s1229set>
<b>Who is reminded</b><div class=row style="margin:6px 0 10px"><label class=opt><input type=checkbox name=mk value=1 {{'checked' if m.remind_mk}}> Dr Manoj</label><label class=opt><input type=checkbox name=sh value=1 {{'checked' if m.remind_sh}}> Shavez</label>
<label class=opt>Remind before <select name=remind>{% for d in remind_opts %}<option value="{{d}}" {{'selected' if d==v.remind}}>{{d}} days</option>{% endfor %}</select></label></div>
<b>Message to the vendor</b><div class=row style="margin:6px 0">{% for k, w in vmodes %}<label class=opt><input type=radio name=vmode value="{{k}}" {{'checked' if m.vmode==k}}> {{w}}</label>{% endfor %}</div>
<div class=row style="margin:0 0 8px"><label class=opt><input type=checkbox name=v_wa value=1 {{'checked' if m.v_wa}}> WhatsApp</label><label class=opt><input type=checkbox name=v_em value=1 {{'checked' if m.v_em}}> E-mail</label></div>
<label>Issued by (a name on the Vendors page joins its phone and e-mail)<input type=text name=issuer value="{{v.by}}" list=s1229vendors></label>
<datalist id=s1229vendors>{% for n in vendor_names %}<option value="{{n}}">{% endfor %}</datalist>
<div class=m style="margin:0 0 8px">Automatic sending starts when the reception phone's queue is joined (the next step); until then you get the reminder and tap Ask.</div>
<button class="btn small">Save</button></form>
<div class=box id=s1229ask><b>Ask {{v.by or 'the vendor'}} to renew now</b><div class=row style="margin-top:8px">
{% if wa %}<form method=post action="{{url_for('s1229_ask', item_id=r.id)}}" target=_blank style="margin:0"><input type=hidden name=ch value=wa><button class="btn ghost">WhatsApp</button></form>{% endif %}
{% if em %}<form method=post action="{{url_for('s1229_ask', item_id=r.id)}}" target=_blank style="margin:0"><input type=hidden name=ch value=em><button class="btn ghost">E-mail</button></form>{% endif %}
{% if not wa and not em %}<span class=m>No phone or e-mail for the issuer — add them on the Vendors page, or choose the issuer above.</span>{% endif %}</div>
<div class=m style="margin-top:6px">WhatsApp / your mail opens on the phone that taps, with the message ready; the tap is written in the history.</div></div>
<details class=box id=s1229done {{'open' if open_done}}><summary style="cursor:pointer;font-weight:700;color:#0B5F5F">Renewed ✓</summary>
<form method=post action="{{url_for('s1229_renewed', item_id=r.id)}}" style="margin-top:10px">
<div class=row><label>Renewed on<input type=date name=renewed_on value="{{today}}" required></label><label>New valid till<input type=date name=new_till value="{{next_till}}"></label></div>
<div class=m style="margin:-4px 0 8px">Valid till is filled one period on; change it if the paper says otherwise.</div>
<div class=row><label>Paid Rs<input type=text name=paid inputmode=decimal placeholder="optional" style="max-width:160px"></label>
<label>Paid from<select name=account><option value="">—</option>{% for a in accounts %}<option>{{a}}</option>{% endfor %}</select></label></div>
<div class=row style="margin:0 0 10px"><label class=opt><input type=radio name=how value=renewed checked> The new paper is here (add it on the next page)</label><label class=opt><input type=radio name=how value=paper_to_come> The paper is to come</label></div>
<button class=btn>Save</button></form></details>{% endif %}
<div class=box><b>History</b>
{% for p in periods %}<div style="border-top:1px solid #EEF1F1;padding:7px 0;font-size:14px">Valid till {{p.till}}{% if p.renewed %} · renewed {{p.renewed}}{% endif %}{% if p.paid %} · {{p.paid}}{% endif %}{% if p.account %} · {{p.account}}{% endif %} · {% if p.paper %}<a href="{{p.paper}}">paper ✓</a>{% else %}paper — none kept{% endif %}</div>{% endfor %}
{% for e in events %}<div style="border-top:1px solid #EEF1F1;padding:7px 0;font-size:14px">{{e.at}} · {{e.line}}</div>{% endfor %}
{% if not periods and not events %}<div class=m>Nothing yet.</div>{% endif %}</div>
</div>"""

ADD_TPL = STYLE + """<div class=s1229>
<div class=m><a href="{{url_for('s1229_list')}}">‹ Licences &amp; agreements</a></div>
<h2 style="margin:4px 0 10px">Add a licence or agreement</h2>
{% if msg %}<div class=err>{{msg}}</div>{% endif %}
<form method=post enctype="multipart/form-data" action="{{url_for('s1229_add')}}" class=box id=s1229add>
<input type=hidden name=pending value="{{f.pending}}">
<b>The paper first</b><div class=row style="margin:6px 0 10px"><label class=opt><input type=radio name=how value=file {{'checked' if f.how=='file'}}> A file / photo</label>
<label class=opt><input type=radio name=how value=scan {{'checked' if f.how=='scan'}}> Scan it now (after Save)</label><label class=opt><input type=radio name=how value=pick {{'checked' if f.how=='pick'}}> Already scanned</label>
<label class=opt><input type=radio name=how value=later {{'checked' if f.how=='later'}}> Later</label></div>
<div class=row><input type=file name=file accept="application/pdf,image/*"><input type=text name=pick value="{{f.pick}}" placeholder="B-0412 (already scanned)" style="max-width:200px"></div>
<label style="margin-top:10px">What is it<input type=text name=what value="{{f.what}}" required></label>
<b>For which place</b><div class=row style="margin:6px 0 10px">{% for p in places %}<label class=opt><input type=radio name=grp value="{{p}}" {{'checked' if f.grp==p}}> {{p}}</label>{% endfor %}</div>
<label>Issued by (from the Vendors page, or a new name)<input type=text name=issuer value="{{f.issuer}}" list=s1229vendors></label>
<datalist id=s1229vendors>{% for n in vendor_names %}<option value="{{n}}">{% endfor %}</datalist>
<label>Number on it (last 4 kept)<input type=text name=number value="{{f.number}}" style="max-width:220px"></label>
<div class=row><label>Valid from<input type=date name=valid_from value="{{f.valid_from}}"></label><label>Valid till<input type=date name=valid_till value="{{f.valid_till}}" required></label></div>
<div class=row><label>Remind before<select name=remind>{% for d in remind_opts %}<option value="{{d}}" {{'selected' if d|string==f.remind|string}}>{{d}} days</option>{% endfor %}</select></label></div>
<b>Remind</b><div class=row style="margin:6px 0 10px"><label class=opt><input type=checkbox name=mk value=1 {{'checked' if f.mk}}> Dr Manoj</label><label class=opt><input type=checkbox name=sh value=1 {{'checked' if f.sh}}> Shavez</label></div>
<b>Message the issuer</b><div class=row style="margin:6px 0 12px">{% for k, w in vmodes %}<label class=opt><input type=radio name=vmode value="{{k}}" {{'checked' if f.vmode==k}}> {{w}}</label>{% endfor %}</div>
<button class=btn>Save</button><div class=m style="margin-top:8px">Repeats: worked out from the two dates (a year when 'valid from' is empty).</div>
</form></div>"""


def _gate():
    db = AR.get_db()
    if not may_use(db, _role()):
        abort(403)
    return db


def page_list():
    db = _gate()
    role = _role()
    rows = licences(db, role)
    groups = []
    for k, w in PLACES:
        rs = [r for r in rows if r["grp"] == k and r["kind"] != "subscription"]
        if rs:
            groups.append({"name": w, "rows": rs})
    extra = [r for r in rows if r["grp"] not in dict(PLACES) and r["kind"] != "subscription"]
    if extra:
        groups.append({"name": "Personal", "rows": extra})
    subs = [r for r in rows if r["kind"] == "subscription"]
    if subs:
        groups.append({"name": "Software & web subscriptions", "rows": subs})
    for i, gp in enumerate(groups):
        gp["open"] = i < 2 or any(r["state"] in ("red", "amber") for r in gp["rows"])
    n_red = sum(1 for r in rows if r["days"] <= 30)
    n_amber = sum(1 for r in rows if 30 < r["days"] <= r["remind"])
    n_nopaper = sum(1 for r in rows if r["paper"] == "missing")
    return AR.page(LIST_TPL, groups=groups, pend=pending(db, role), n_red=n_red, n_amber=n_amber, n_nopaper=n_nopaper,
                   sw=switch_on(db), flow=AR._flow("Licences & agreements", url_for("renewals")))


def _item_or_404(db, item_id, role):
    r = db.execute("SELECT * FROM renewal_item WHERE id=?", (item_id,)).fetchone()
    if r is None or r["grp"] not in RN.groups_for(role):
        abort(404)
    return r


def page_item(item_id, msg="", code=200):
    db = _gate()
    role = _role()
    r = _item_or_404(db, item_id, role)
    if r["closed"] and r["replaced_by"]:
        return redirect(url_for("s1229_item", item_id=r["replaced_by"]))
    m = meta(db, r)
    v = row_view(db, r)
    vend = vendor_of(db, m.get("vendor_id")) or vendor_by_name(db, m.get("issuer"))
    can = (not r["closed"]) and RN.may_edit(role, r["grp"])
    back = url_for("s1229_item", item_id=r["id"]) + "#paper"
    keep = RN._keep_form(r, back) + RN.CSS1142 if can else ""
    periods, events = history(db, r)
    asset_href = url_for("asset_view", aid=m["asset_id"]) if m.get("asset_id") and "asset_view" in AR.app.view_functions else ""
    every = RN.every_word(r["every_months"]) if r["every_months"] else "once"
    nt = add_months(r["expires_on"], r["every_months"] or 12)
    names = [x["name"] for x in db.execute("SELECT name FROM vendors ORDER BY name").fetchall()]
    body = AR.page(ITEM_TPL, r=r, v=v, m=m, vend=vend, wa=wa_digits(vend["phone"]) if vend is not None else "",
                   em=email_of(vend), can=can, keep=keep, periods=periods, events=events, asset_href=asset_href, every=every,
                   today=today().isoformat(), next_till=nt, accounts=ACCOUNTS, remind_opts=sorted(set(REMIND) | {v["remind"]}),
                   vmodes=VMODES, vendor_names=names, msg=msg, open_paper=request.args.get("paper") == "1",
                   open_done=request.args.get("done") == "1", flow=AR._flow(r["what"], url_for("s1229_list")))
    return (body, code) if code != 200 else body


def post_settings(item_id):
    db = _gate()
    role = _role()
    r = _item_or_404(db, item_id, role)
    if r["closed"] or not RN.may_edit(role, r["grp"]):
        abort(403)
    f = request.form
    try:
        remind = int(f.get("remind") or r["remind_days"] or 45)
    except ValueError:
        remind = int(r["remind_days"] or 45)
    remind = max(1, min(remind, 400))
    vmode = f.get("vmode") if f.get("vmode") in dict(VMODES) else "off"
    issuer = str(f.get("issuer") or "").strip()[:120]
    vend = vendor_by_name(db, issuer)
    kw = dict(remind_mk=1 if f.get("mk") else 0, remind_sh=1 if f.get("sh") else 0, vmode=vmode, v_wa=1 if f.get("v_wa") else 0,
              v_em=1 if f.get("v_em") else 0, issuer=(vend["name"] if vend is not None else issuer),
              vendor_id=vend["id"] if vend is not None else None, updated_by=_who())
    old = meta(db, r)
    changed = [k for k in ("remind_mk", "remind_sh", "vmode", "v_wa", "v_em", "issuer") if str(old.get(k)) != str(kw[k])]
    if remind != int(r["remind_days"] or 45):
        db.execute("UPDATE renewal_item SET remind_days=? WHERE id=? AND closed=0", (remind, item_id))
        changed.append("remind %d days" % remind)
    put_meta(db, item_id, **kw)
    if changed:
        event(db, item_id, "settings", text=", ".join(changed), who=_who())
    db.commit()
    RN._state_quiet(db)
    return redirect(url_for("s1229_item", item_id=item_id))


def post_ask(item_id):
    db = _gate()
    role = _role()
    r = _item_or_404(db, item_id, role)
    if r["closed"] or not RN.may_edit(role, r["grp"]):
        abort(403)
    m = meta(db, r)
    vend = vendor_of(db, m.get("vendor_id")) or vendor_by_name(db, m.get("issuer"))
    ch = request.form.get("ch")
    wa, subj, body = ask_text(r, vend, _who())
    if ch == "wa" and vend is not None and wa_digits(vend["phone"]):
        event(db, item_id, "asked", channel="wa", text=wa, who=_who())
        db.commit()
        return redirect("https://wa.me/%s?text=%s" % (wa_digits(vend["phone"]), urllib.parse.quote(wa)))
    if ch == "em" and email_of(vend):
        event(db, item_id, "asked", channel="em", text=subj, who=_who())
        db.commit()
        return redirect("mailto:%s?subject=%s&body=%s" % (email_of(vend), urllib.parse.quote(subj), urllib.parse.quote(body)))
    return page_item(item_id, msg="The issuer has no %s on the Vendors page." % ("WhatsApp number" if ch == "wa" else "e-mail"), code=400)


def post_renewed(item_id):
    db = _gate()
    role = _role()
    r = _item_or_404(db, item_id, role)
    if r["closed"]:
        if r["replaced_by"]:
            return redirect(url_for("s1229_item", item_id=r["replaced_by"]))
        abort(404)
    if not RN.may_edit(role, r["grp"]):
        abort(403)
    f = request.form
    how = f.get("how") if f.get("how") in ("renewed", "paper_to_come") else "renewed"
    on = to_iso(f.get("renewed_on")) or today().isoformat()
    if on > today().isoformat():
        return page_item(item_id, msg="Not saved: 'Renewed on' is after today.", code=400)
    till = to_iso(f.get("new_till"))
    acct = f.get("account") if f.get("account") in ACCOUNTS else ""
    try:
        did, target = RN.done_item(db, item_id, how, new_expiry=till, paid=f.get("paid"), who=_who())
        db.execute("UPDATE renewal_item SET renewed_on=? WHERE id=?", (on, item_id))
        if acct:
            db.execute("INSERT OR REPLACE INTO lic_done_acct(done_id, account) VALUES(?,?)", (did, acct))
        event(db, target, "renewed", text="valid till %s%s%s" % (dmy(till), (" · Rs %s" % _inr(f.get("paid"))) if (f.get("paid") or "").strip() else "",
                                                                  (" · " + acct) if acct else ""), who=_who())
        db.commit()
    except ValueError as ex:
        db.rollback()
        return page_item(item_id, msg="Not saved: %s" % ex, code=400)
    RN._state_quiet(db)
    return redirect(url_for("s1229_item", item_id=target, paper="1" if how == "renewed" else None) + ("#paper" if how == "renewed" else ""))


def _months_between(a, b):
    da, db_ = datetime.date.fromisoformat(a), datetime.date.fromisoformat(b)
    n = (db_.year - da.year) * 12 + (db_.month - da.month) + (1 if db_.day >= da.day - 1 else 0)
    choices = [k for k, _w in RN.EVERY if k]
    return min(choices, key=lambda k: abs(k - n)) if n > 0 else 12


def page_add():
    db = _gate()
    role = _role()
    places = [p for p in ADD_PLACES if p in RN.groups_for(role)]
    names = [x["name"] for x in db.execute("SELECT name FROM vendors ORDER BY name").fetchall()]
    pend = None
    pid = request.values.get("pending") or ""
    if pid.isdigit():
        pend = db.execute("SELECT * FROM lic_pending WHERE id=? AND closed_at IS NULL", (int(pid),)).fetchone()
    f = {"how": "file", "pick": "", "what": "", "grp": "", "issuer": "", "number": "", "valid_from": "", "valid_till": "", "remind": 45,
         "mk": 1, "sh": 1, "vmode": "off", "pending": pend["id"] if pend is not None else ""}
    if pend is not None:
        f.update(what=pend["what"], grp=pend["grp"], issuer=pend["issuer"])

    def again(msg):
        body = AR.page(ADD_TPL, f=f, places=places, vendor_names=names, remind_opts=REMIND, vmodes=VMODES, msg=msg,
                       flow=AR._flow("Add a licence", url_for("s1229_list")))
        return body, 400

    if request.method == "GET":
        return AR.page(ADD_TPL, f=f, places=places, vendor_names=names, remind_opts=REMIND, vmodes=VMODES, msg="",
                       flow=AR._flow("Add a licence", url_for("s1229_list")))
    rf = request.form
    for k in ("how", "pick", "what", "grp", "issuer", "number", "valid_from", "valid_till", "remind", "vmode"):
        f[k] = str(rf.get(k) or "").strip()
    f["mk"], f["sh"] = (1 if rf.get("mk") else 0), (1 if rf.get("sh") else 0)
    if not f["what"]:
        return again("Not saved: say what it is.")
    if f["grp"] not in places:
        return again("Not saved: choose the place.")
    till = to_iso(f["valid_till"])
    if not till:
        return again("Not saved: 'Valid till' is not a date.")
    frm = to_iso(f["valid_from"])
    if frm and frm >= till:
        return again("Not saved: 'Valid from' must be before 'Valid till'.")
    every = _months_between(frm, till) if frm else 12
    try:
        remind = int(f["remind"] or 45)
    except ValueError:
        remind = 45
    vend = vendor_by_name(db, f["issuer"])
    how = f["how"] if f["how"] in ("file", "scan", "pick", "later") else "later"
    name, bill = "", None
    try:
        if how == "pick":
            bill = RN.find_paper(db, f["pick"])
            if bill is None:
                return again("Not saved: type the scanned paper's number, e.g. B-0412.")
        if how == "file":
            name = RN._save_file(request.files.get("file"))
            if not name:
                return again("Not saved: choose the file or the photo (or 'Later').")
        iid = RN.add_item(db, f["what"], f["grp"], till, remind_days=remind, every_months=every,
                          note=("valid from %s" % dmy(frm)) if frm else "", number=f["number"], source="licences", who=_who())
        put_meta(db, iid, kind="subscription" if SUBS.search(f["what"]) else "licence", vendor_id=vend["id"] if vend is not None else None,
                 issuer=(vend["name"] if vend is not None else f["issuer"][:120]), remind_mk=f["mk"], remind_sh=f["sh"],
                 vmode=f["vmode"] if f["vmode"] in dict(VMODES) else "off",
                 asset_id=pend["asset_id"] if pend is not None else None, updated_by=_who())
        if name or bill is not None:
            RN.add_paper(db, iid, file=name, bill=bill, who=_who())
        if pend is not None:
            db.execute("UPDATE lic_pending SET item_id=?, closed_at=? WHERE id=? AND closed_at IS NULL", (iid, now_s(), pend["id"]))
        event(db, iid, "added", who=_who())
        db.commit()
    except ValueError as ex:
        db.rollback()
        RN._drop(name)
        return again("Not saved: %s" % ex)
    RN._state_quiet(db)
    if how == "scan":
        return redirect(url_for("s1142_scan", item_id=iid, back=url_for("s1229_item", item_id=iid)))
    return redirect(url_for("s1229_item", item_id=iid))


def post_switch():
    db = AR.get_db()
    if _role() != "owner":
        abort(403)
    on = request.form.get("on") == "1"
    db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (SWITCH, "on" if on else "off"))
    db.commit()
    return redirect(url_for("s1229_list"))


# ------------------------------------------------------------------------------------------------------------- the re-binds
def renew_item(db, item_id, new_expiry, *a, **k):
    nid = OLD["renew_item"](db, item_id, new_expiry, *a, **k)
    try:
        carry(db, item_id, nid)
    except sqlite3.Error as ex:
        print("S1229 carry: %s" % ex, file=sys.stderr)
    return nid


def section_top(show_all=False):
    out = OLD["section_top"](show_all)
    try:
        if may_use(AR.get_db(), _role()):
            out = ('<p id=s1229link style="margin:0 0 8px"><a href="%s" style="font-weight:700">Licences &amp; agreements ›</a> '
                   '<span class=muted>every licence, agreement and certificate in one place</span></p>' % esc(url_for("s1229_list"))) + str(out)
    except Exception as ex:                                          # noqa: BLE001
        print("S1229 renewals link: %s" % ex, file=sys.stderr)
    return out


def parts(u):
    pin, tail, groups = OLD["parts"](u)
    try:
        if may_use(AR.get_db(), AR._s559_role(u)):
            item = ("s1229_list", "Licences & agreements", url_for("s1229_list"), "", "")
            out, put = [], False
            for title, rs in groups:
                if not put and title.strip()[:1] == ("5" if AR._s559_role(u) == "owner" else "4"):   # S1246: his in 5 . Yours only
                    rs, put = list(rs) + [item], True
                out.append((title, rs))
            if not put:
                out.append(("Other pages", [item]))
            groups = out
    except Exception as ex:                                          # noqa: BLE001
        print("S1229 Go to: %s" % ex, file=sys.stderr)
    return pin, tail, groups


def init(ar, home_mod=None):
    """Called from scanapp_home.py's init (S1229): the tables, the pages, then Sanjeevni, renew_item, the renewals link, Go to."""
    global AR, RN, MOUNTED
    AR = ar
    RN = sys.modules.get("renewals_one")
    if RN is None:
        import renewals_one as RN                                    # noqa: N811
    try:
        ensure_path(ar.DB_PATH if hasattr(ar, "DB_PATH") else ar.app.config.get("DATABASE"))
    except Exception as ex:                                          # noqa: BLE001
        print("S1229 ensure at mount: %s" % ex, file=sys.stderr)
    gate = ar.checker_required
    ar.app.add_url_rule("/licences", "s1229_list", gate(page_list))
    ar.app.add_url_rule("/licences/<int:item_id>", "s1229_item", gate(page_item))
    ar.app.add_url_rule("/licences/<int:item_id>/settings", "s1229_settings", gate(post_settings), methods=["POST"])
    ar.app.add_url_rule("/licences/<int:item_id>/ask", "s1229_ask", gate(post_ask), methods=["POST"])
    ar.app.add_url_rule("/licences/<int:item_id>/renewed", "s1229_renewed", gate(post_renewed), methods=["POST"])
    ar.app.add_url_rule("/licences/add", "s1229_add", gate(page_add), methods=["GET", "POST"])
    ar.app.add_url_rule("/licences/switch", "s1229_switch", gate(post_switch), methods=["POST"])
    if "Sanjeevni" not in RN.GROUPS:
        RN.GROUPS = tuple(RN.GROUPS) + ("Sanjeevni",)
    if "renew_item" not in OLD and callable(getattr(RN, "renew_item", None)):
        OLD["renew_item"] = RN.renew_item
        RN.renew_item = renew_item
    if "section_top" not in OLD and callable(getattr(RN, "section_top", None)):
        OLD["section_top"] = RN.section_top
        RN.section_top = section_top
        ar.app.jinja_env.globals["s890_top"] = RN._wrap(section_top)
    sd = sys.modules.get("sorting_desk")
    if sd is not None and callable(getattr(sd, "_s838_parts", None)) and "parts" not in OLD:
        OLD["parts"] = sd._s838_parts
        sd._s838_parts = parts
    MOUNTED = all(k in OLD for k in ("renew_item", "section_top", "parts"))
    _s1265_mount(ar, gate)                                           # S1265: the Papers to upload box (his word 15:59 13-Dec)
    return VERSION



# =================================================================================================== S1265_LICENCES_UPLOAD_BOX
# Scan App S686, 13-Dec-2026, his 'okay to build now' 15:59 IST on mock-up QqcpfkUppgWynD382EeBPr (screen 1). On the list, one box at the
# top: 'Papers to upload' -- every open licence with no paper (Add the paper . No paper) and every 'still to add' row (Add it . No paper);
# under it, folded, 'No paper -- kept so' with Undo. 'No paper' is the owner's alone and follows the licence through its renewals. A
# follow-up note on a licence: an orange line on its page with Done, and 'Follow up' beside its name on the list. Tables (additive):
# lic_nopaper (a mark is undone, never deleted) and lic_followup. Data step heal_s1265 (once, guarded): the NK cylinder's own fire row;
# Marg ERP, Webuzo and the DTH laptop's Labmate kept without paper (his word 13-12); NK's CMO follow-up moved out of its 'Issued by' line.
S1265 = "S1265"
S1265_MOUNTED = False
S1265_LIST_TPL = None
S1265_WHO = "S1265 (his word 13-12)"
NOPAPER_TXT = "no paper · kept so"
S1265_DDL = (
    """CREATE TABLE IF NOT EXISTS lic_nopaper(
         id INTEGER PRIMARY KEY, kind TEXT NOT NULL, ref INTEGER NOT NULL, why TEXT NOT NULL DEFAULT '', at TEXT NOT NULL,
         by_whom TEXT NOT NULL DEFAULT '', undone_at TEXT, undone_by TEXT NOT NULL DEFAULT '')""",
    "CREATE INDEX IF NOT EXISTS lic_nopaper_ref ON lic_nopaper(kind, ref)",
    """CREATE TABLE IF NOT EXISTS lic_followup(
         id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, text TEXT NOT NULL, at TEXT NOT NULL, by_whom TEXT NOT NULL DEFAULT '',
         done_at TEXT, done_by TEXT NOT NULL DEFAULT '')""",
    "CREATE INDEX IF NOT EXISTS lic_followup_item ON lic_followup(item_id, id)",
)
S1265_BOX = """<div class=box id=s1265up style="border:2px solid #0B5F5F"><b style="font-size:17px;color:#0B5F5F">Papers to upload ({{up|length + pend|length}})</b>
{% for r in up %}<div class=row style="justify-content:space-between;border-top:1px solid #EEF1F1;padding:8px 0;margin-top:6px"><span><b>{{r.what}}</b><br><span class=m>{{r.gname}} · till {{r.till}}</span></span>
<span class=row><a class="btn small" href="{{url_for('s1229_item', item_id=r.id, paper=1)}}#paper">Add the paper</a>{% if is_owner %}<form method=post action="{{url_for('s1265_nopaper', kind='item', ref=r.id)}}" style="margin:0"><button class="btn small ghost" name=on value=1 style="color:#5A3D00;border-color:#B08A3E">No paper</button></form>{% endif %}</span></div>{% endfor %}
{% for p in pend %}<div class=row style="justify-content:space-between;border-top:1px solid #EEF1F1;padding:8px 0;margin-top:6px"><span><b>{{p.what}}</b><br><span class=m>{{p.grp or '—'}} · no date yet{% if p.note %} · {{p.note}}{% endif %}</span></span>
<span class=row><a class="btn small ghost" href="{{url_for('s1229_add', pending=p.id)}}">Add it</a>{% if is_owner %}<form method=post action="{{url_for('s1265_nopaper', kind='pending', ref=p.id)}}" style="margin:0"><button class="btn small ghost" name=on value=1 style="color:#5A3D00;border-color:#B08A3E">No paper</button></form>{% endif %}</span></div>{% endfor %}
{% if not up and not pend %}<div class=m style="padding-top:6px">Nothing to upload — every licence has its paper, or is kept without one.</div>{% endif %}
{% if kept %}<details style="border-top:1px solid #EEF1F1;margin-top:8px;padding-top:8px"><summary style="cursor:pointer;font-weight:600;color:#5A3D00">No paper — kept so ({{kept|length}})</summary>
{% for k in kept %}<div class=row style="justify-content:space-between;padding:6px 0"><span>{{k.what}}{% if k.why %} <span class=m>· {{k.why}}</span>{% endif %}</span>{% if is_owner %}<form method=post action="{{url_for('s1265_nopaper', kind=k.kind, ref=k.id)}}" style="margin:0"><button class="btn small ghost" name=on value=0>Undo</button></form>{% endif %}</div>{% endfor %}</details>{% endif %}
</div>
"""
S1265_PEND_FROM = "{% if pend %}<div class=box id=s1229pend>"
S1265_PEND_TO = "{% for g in groups %}"
S1265_NAME_AT = """<a href="{{url_for('s1229_item', item_id=r.id)}}" style="font-weight:600">{{r.what}}</a></td>"""
S1265_NAME_TO = ("""<a href="{{url_for('s1229_item', item_id=r.id)}}" style="font-weight:600">{{r.what}}</a>{% if r.fu %} <span style="background:#FFF4E5;"""
                 """color:#7A4200;border-radius:999px;padding:2px 8px;font-size:12px;font-weight:700;white-space:nowrap">Follow up</span>{% endif %}</td>""")


def s1265_tpl():
    """The list template with the box in place of the old 'Still to add' box; None if the template is not the one this was built on."""
    t = LIST_TPL
    if t.count(S1265_PEND_FROM) != 1 or t.count(S1265_NAME_AT) != 1:
        return None
    a = t.index(S1265_PEND_FROM)
    b = t.find(S1265_PEND_TO, a)
    if b < 0 or t.count(S1265_PEND_TO) != 1:
        return None
    return (t[:a] + S1265_BOX + t[b:]).replace(S1265_NAME_AT, S1265_NAME_TO, 1)


def s1265_ensure(db):
    for s in S1265_DDL:
        db.execute(s)
    db.commit()


def nopaper_map(db, kind):
    """{ref: why} of the open 'no paper' marks of one kind ('item' -- a licence row, or 'pending' -- a 'still to add' row)."""
    try:
        return {r[0]: r[1] for r in db.execute("SELECT ref, why FROM lic_nopaper WHERE kind=? AND undone_at IS NULL ORDER BY id", (kind,))}
    except sqlite3.Error:
        return {}


def set_nopaper(db, kind, ref, on, why="", who=""):
    """Mark or unmark; True when something changed. An undo marks the row undone -- nothing is deleted."""
    cur = nopaper_map(db, kind)
    if on and ref not in cur:
        db.execute("INSERT INTO lic_nopaper(kind, ref, why, at, by_whom) VALUES(?,?,?,?,?)", (kind, ref, str(why or "")[:200], now_s(), who or ""))
        return True
    if not on and ref in cur:
        db.execute("UPDATE lic_nopaper SET undone_at=?, undone_by=? WHERE kind=? AND ref=? AND undone_at IS NULL", (now_s(), who or "", kind, ref))
        return True
    return False


def open_followups(db, item_id=None):
    try:
        if item_id is None:
            return [dict(r) for r in db.execute("SELECT * FROM lic_followup WHERE done_at IS NULL ORDER BY id")]
        return [dict(r) for r in db.execute("SELECT * FROM lic_followup WHERE item_id=? AND done_at IS NULL ORDER BY id", (item_id,))]
    except sqlite3.Error:
        return []


def s1265_page_list():
    db = _gate()
    role = _role()
    rows = licences(db, role)
    npi, npp = nopaper_map(db, "item"), nopaper_map(db, "pending")
    fu = {f["item_id"] for f in open_followups(db)}
    names = dict(PLACES)
    up, kept = [], []
    for r in rows:
        r["fu"] = r["id"] in fu
        if r["paper"] == "missing":
            if r["id"] in npi:
                r["paper"] = NOPAPER_TXT
                kept.append({"kind": "item", "id": r["id"], "what": r["what"], "why": npi[r["id"]]})
            else:
                up.append(dict(r, gname="Subscriptions" if r["kind"] == "subscription" else names.get(r["grp"], r["grp"] or "Personal")))
    pend_all = pending(db, role)
    pend = [p for p in pend_all if p["id"] not in npp]
    kept += [{"kind": "pending", "id": p["id"], "what": p["what"], "why": npp[p["id"]]} for p in pend_all if p["id"] in npp]
    groups = []
    for k, w in PLACES:
        rs = [r for r in rows if r["grp"] == k and r["kind"] != "subscription"]
        if rs:
            groups.append({"name": w, "rows": rs})
    extra = [r for r in rows if r["grp"] not in dict(PLACES) and r["kind"] != "subscription"]
    if extra:
        groups.append({"name": "Personal", "rows": extra})
    subs = [r for r in rows if r["kind"] == "subscription"]
    if subs:
        groups.append({"name": "Software & web subscriptions", "rows": subs})
    for i, gp in enumerate(groups):
        gp["open"] = i < 2 or any(r["state"] in ("red", "amber") or r["fu"] for r in gp["rows"])
    n_red = sum(1 for r in rows if r["days"] <= 30)
    n_amber = sum(1 for r in rows if 30 < r["days"] <= r["remind"])
    return AR.page(S1265_LIST_TPL, groups=groups, pend=pend, up=up, kept=kept, n_red=n_red, n_amber=n_amber, n_nopaper=len(up),
                   sw=switch_on(db), flow=AR._flow("Licences & agreements", url_for("renewals")))


def s1265_post_nopaper(kind, ref):
    db = AR.get_db()
    if _role() != "owner" or kind not in ("item", "pending"):
        abort(403)
    if kind == "item":
        r = db.execute("SELECT id FROM renewal_item WHERE id=? AND closed=0", (ref,)).fetchone()
    else:
        r = db.execute("SELECT id FROM lic_pending WHERE id=? AND closed_at IS NULL", (ref,)).fetchone()
    if r is None:
        abort(404)
    on = request.form.get("on") == "1"
    if set_nopaper(db, kind, ref, on, request.form.get("why") or "", _who()) and kind == "item":
        event(db, ref, "no paper", text="kept without a paper" if on else "undone -- a paper will come", who=_who())
    db.commit()
    return redirect(url_for("s1229_list") + "#s1265up")


def s1265_post_followup(item_id):
    db = AR.get_db()
    if _role() != "owner":
        abort(403)
    if db.execute("SELECT 1 FROM renewal_item WHERE id=? AND closed=0", (item_id,)).fetchone() is None:
        abort(404)
    t = str(request.form.get("text") or "").strip()[:300]
    if t:
        db.execute("INSERT INTO lic_followup(item_id, text, at, by_whom) VALUES(?,?,?,?)", (item_id, t, now_s(), _who()))
        event(db, item_id, "follow up", text=t, who=_who())
        db.commit()
    return redirect(url_for("s1229_item", item_id=item_id))


def s1265_post_followup_done(fid):
    db = AR.get_db()
    if _role() != "owner":
        abort(403)
    f = db.execute("SELECT * FROM lic_followup WHERE id=? AND done_at IS NULL", (fid,)).fetchone()
    if f is None:
        abort(404)
    db.execute("UPDATE lic_followup SET done_at=?, done_by=? WHERE id=? AND done_at IS NULL", (now_s(), _who(), fid))
    event(db, f["item_id"], "follow up done --", text=f["text"], who=_who())
    db.commit()
    return redirect(url_for("s1229_item", item_id=f["item_id"]))


def s1265_banner(db, item_id):
    """The follow-up lines for one licence's page (owner: Done + a box to add one); '' when there is nothing to show."""
    owner = _role() == "owner"
    out = []
    for f in open_followups(db, item_id):
        done = ('<form method=post action="%s" style="margin:0"><button class="btn small ghost" style="color:#5A3300;border-color:#B08A3E">'
                'Done ✓</button></form>' % esc(url_for("s1265_followup_done", fid=f["id"]))) if owner else ""
        out.append('<div class=row id=s1265fu style="justify-content:space-between;background:#FFF4E5;border:1px solid #F0D3A6;border-radius:12px;'
                   'padding:10px 14px;margin:0 0 12px"><span style="color:#5A3300"><b>Follow up:</b> %s</span>%s</div>' % (esc(f["text"]), done))
    if owner:
        out.append('<details style="margin:0 0 12px"><summary class=m style="cursor:pointer">+ Add a follow-up note</summary>'
                   '<form method=post action="%s" class=row style="margin-top:6px"><input type=text name=text maxlength=300 '
                   'placeholder="e.g. get the printed period corrected at the office" style="min-width:280px">'
                   '<button class="btn small">Save</button></form></details>' % esc(url_for("s1265_followup", item_id=item_id)))
    return "".join(out)


def s1265_item_view(**kw):
    out = OLD["s1265_item"](**kw)
    try:
        body, rest = (out[0], out[1:]) if isinstance(out, tuple) else (out, None)
        if isinstance(body, str) and body.count("<div class=big") >= 1:
            b = s1265_banner(AR.get_db(), int(kw.get("item_id")))
            if b:
                i = body.index("<div class=big")
                body = body[:i] + b + body[i:]
            return (body,) + rest if rest is not None else body
    except Exception as ex:                                          # noqa: BLE001
        print("S1265 item banner: %s" % ex, file=sys.stderr)
    return out


def s1265_renew_item(db, item_id, new_expiry, *a, **k):
    """renew_item as before; a 'no paper' mark and any open follow-up go with the licence to its next period."""
    nid = OLD["s1265_renew_item"](db, item_id, new_expiry, *a, **k)
    try:
        why = nopaper_map(db, "item").get(item_id)
        if why is not None:
            set_nopaper(db, "item", nid, True, why, "carried from the last period")
        db.execute("UPDATE lic_followup SET item_id=? WHERE item_id=? AND done_at IS NULL", (nid, item_id))
    except sqlite3.Error as ex:
        print("S1265 carry: %s" % ex, file=sys.stderr)
    return nid


def heal_s1265(db, dry=False):
    """The data step (once, guarded; a second run changes nothing). Returns the lines it did, or would do on dry."""
    out = []
    if not dry:
        s1265_ensure(db)
    fire = db.execute("SELECT * FROM renewal_item WHERE closed=0 AND grp='Clinic' AND lower(what) LIKE 'fire extinguisher%' ORDER BY id").fetchall()
    nkf = db.execute("SELECT 1 FROM renewal_item WHERE closed=0 AND grp='NK Pathology' AND lower(what) LIKE 'fire extinguisher%'").fetchone()
    if len(fire) == 1 and nkf is None:
        f = fire[0]
        if not dry:
            iid = RN.add_item(db, "Fire extinguisher cylinder refill — NK Pathology", "NK Pathology", f["expires_on"], remind_days=f["remind_days"],
                              every_months=f["every_months"], source="licences", who=S1265_WHO)
            put_meta(db, iid, kind="licence", updated_by=S1265_WHO)
            event(db, iid, "added", who=S1265_WHO)
        out.append("added: Fire extinguisher cylinder refill — NK Pathology, till %s (its own row; the clinic's row as it was)" % dmy(f["expires_on"]))
    marks = (("item", "SELECT id, what FROM renewal_item WHERE closed=0 AND grp='Sanjeevni' AND lower(what) LIKE 'marg erp licence%'", "no paper issued"),
             ("item", "SELECT id, what FROM renewal_item WHERE closed=0 AND lower(what) LIKE '%webuzo%'", "auto-renew off, no paper"),
             ("pending", "SELECT id, what FROM lic_pending WHERE closed_at IS NULL AND lower(what) LIKE 'labmate%' AND lower(what) LIKE '%dth laptop%'",
              "one-time purchase, no AMC"))
    try:
        have = {"item": nopaper_map(db, "item"), "pending": nopaper_map(db, "pending")}
    except sqlite3.Error:
        have = {"item": {}, "pending": {}}
    for kind, q, why in marks:
        for r in db.execute(q).fetchall():
            if r[0] in have[kind] or (kind == "item" and RN.paper_of(db, r[0]) is not None):
                continue
            if not dry:
                set_nopaper(db, kind, r[0], True, why, S1265_WHO)
                if kind == "item":
                    event(db, r[0], "no paper", text="kept without a paper -- " + why, who=S1265_WHO)
            out.append("kept without paper: %s (%s)" % (RN.mask(r[1]) if hasattr(RN, "mask") else r[1], why))
    nk = db.execute("SELECT * FROM renewal_item WHERE closed=0 AND grp='NK Pathology' AND lower(what) LIKE 'nk pathology registration cmo%' ORDER BY id").fetchall()
    if len(nk) == 1:
        r = nk[0]
        try:
            fu = db.execute("SELECT 1 FROM lic_followup WHERE item_id=?", (r["id"],)).fetchone()
        except sqlite3.Error:
            fu = None
        if fu is None:
            t = "The certificate prints 30-04-2026 as its end although it is a 5-year renewal: get the period corrected at the CMO office."
            if not dry:
                db.execute("INSERT INTO lic_followup(item_id, text, at, by_whom) VALUES(?,?,?,?)", (r["id"], t, now_s(), S1265_WHO))
                event(db, r["id"], "follow up", text=t, who=S1265_WHO)
            out.append("follow-up on NK Pathology's CMO registration: " + t)
        m = meta(db, r)
        if "FOLLOW UP" in (m.get("issuer") or ""):
            if not dry:
                put_meta(db, r["id"], issuer="CMO Bareilly", updated_by=S1265_WHO)
            out.append("NK Pathology's CMO registration: 'Issued by' back to 'CMO Bareilly' (the note is now its follow-up line)")
    if not dry:
        db.commit()
    return out


def _s1265_mount(ar, gate):
    """Called once, at the end of init: the tables, the list with the box, the item page's follow-up line, the three doors."""
    global S1265_MOUNTED, S1265_LIST_TPL
    try:
        c = sqlite3.connect(ar.DB_PATH if hasattr(ar, "DB_PATH") else ar.app.config.get("DATABASE"), timeout=30)
        try:
            s1265_ensure(c)
        finally:
            c.close()
    except Exception as ex:                                          # noqa: BLE001
        print("S1265 ensure at mount: %s" % ex, file=sys.stderr)
    tpl = s1265_tpl()
    if tpl is None or "s1265_item" in OLD:
        print("S1265 NOT mounted: the list template is not the one S1265 was built on", file=sys.stderr)
        return
    S1265_LIST_TPL = tpl
    ar.app.view_functions["s1229_list"] = gate(s1265_page_list)
    OLD["s1265_item"] = ar.app.view_functions["s1229_item"]
    ar.app.view_functions["s1229_item"] = s1265_item_view
    ar.app.add_url_rule("/licences/nopaper/<kind>/<int:ref>", "s1265_nopaper", gate(s1265_post_nopaper), methods=["POST"])
    ar.app.add_url_rule("/licences/<int:item_id>/followup", "s1265_followup", gate(s1265_post_followup), methods=["POST"])
    ar.app.add_url_rule("/licences/followup/<int:fid>/done", "s1265_followup_done", gate(s1265_post_followup_done), methods=["POST"])
    if "s1265_renew_item" not in OLD:
        OLD["s1265_renew_item"] = RN.renew_item
        RN.renew_item = s1265_renew_item
    S1265_MOUNTED = True


# =================================================================================================== S1273_LICENCE_PAPER_SETS
# Scan App S689, 13-Dec-2026, his 'go' 17:10 IST on part 2 of D1392 -- mock-up QqcpfkUppgWynD382EeBPr screen 2 ('A CMO licence --
# one page', his 'okay to build now' 15:59). On a licence's page, the papers KEPT WITH IT as a set per period: 'Papers submitted in
# 2025 (N)', folded, each paper by name (its file one tap away), 'fresh in <year>' on those that need a new copy at the next renewal,
# the line 'Nothing to do now ...', and '+ Add papers'; above it 'View the certificate' and 'Open the CMO portal'. A paper with no file
# yet says so and takes its file ('add the file'). '+ Keep a set of papers with this licence' starts a set on any licence. Only the
# owner adds; Shavez sees while his licences page is open to him. Sets follow the licence to its next period (renew). Tables
# (additive): lic_set, lic_set_paper. Data step heal_s1273 (once, guarded): the two CMO registrations (clinic, NK Pathology) get their
# 2025 set by name from D:\Downloads\Clinic-Admin\CMO_2025_INVENTORY.md -- names and marks only, no file (the files come through the
# page). The portal button opens the mock-up's address, janhit.dgmhup.in/online -- his word 17:41: up-health.in is no longer current.
# Mounted by re-binding _s1265_mount at load (init calls it by name): no line above this block changes.
import os                                                            # noqa: E402 -- S1273 (the file serves its papers)
S1273 = "S1273"
S1273_MOUNTED = False
S1273_WHO = "S1273 (his word 17:10 13-Dec)"
S1273_FILE_EXT = ".pdf,.jpg,.jpeg,.png,.webp,.heic,.heif"
CMO_PORTAL = ("https://janhit.dgmhup.in/online", "Open the CMO portal")
CMO_SET_TITLE = "Papers submitted in 2025"
CMO_MKA = (("Application (06-06-2025)", 1), ("Previous CMO registration 2024-25", 1), ("Owner’s affidavit", 1), ("Doctor’s affidavit", 1),
           ("MBBS degree", 0), ("MBBS registration (UPMC)", 0), ("Additional degree registration", 0), ("HPR ID", 0), ("HFR certificate", 0),
           ("Pollution Board authorisation (one-time)", 0), ("Envirad waste certificate", 1), ("Fire extinguisher bill", 1),
           ("Electricity bill", 1), ("Clinic layout", 0), ("Yellow board", 0), ("Photo and signature", 1))
CMO_NK = (("Application (06-06-2025)", 1), ("Previous CMO registration 2024-25", 1), ("Owner’s affidavit", 1), ("Doctor’s affidavit", 1),
          ("MBBS degree and registration", 0), ("Aadhaar and HPR card", 0), ("HFR", 0), ("Paramedic Parvesh Kumari: affidavit", 1),
          ("Paramedic Parvesh Kumari: 8 certificates", 0), ("Pollution Board authorisation (one-time)", 0), ("Envirad waste certificate", 1),
          ("Fire extinguisher bill (missing)", 1), ("Electricity bill", 1), ("Lab layout", 0), ("Yellow board", 0), ("Photo and signature", 1))
S1273_DDL = (
    """CREATE TABLE IF NOT EXISTS lic_set(
         id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, title TEXT NOT NULL, portal_url TEXT NOT NULL DEFAULT '',
         portal_label TEXT NOT NULL DEFAULT '', at TEXT NOT NULL, by_whom TEXT NOT NULL DEFAULT '', voided_at TEXT)""",
    "CREATE INDEX IF NOT EXISTS lic_set_item ON lic_set(item_id, id)",
    """CREATE TABLE IF NOT EXISTS lic_set_paper(
         id INTEGER PRIMARY KEY, set_id INTEGER NOT NULL, name TEXT NOT NULL, fresh INTEGER NOT NULL DEFAULT 0, file TEXT NOT NULL DEFAULT '',
         sort INTEGER NOT NULL DEFAULT 0, at TEXT NOT NULL, by_whom TEXT NOT NULL DEFAULT '', file_at TEXT, file_by TEXT NOT NULL DEFAULT '',
         voided_at TEXT)""",
    "CREATE INDEX IF NOT EXISTS lic_set_paper_set ON lic_set_paper(set_id, sort, id)",
)
S1273_BOX = """<div id=s1273>
{% if cert or portal %}<div class=row style="margin:0 0 12px">{% if cert %}<a class=btn href="{{cert}}">View the certificate</a>{% endif %}
{% if portal %}<a class="btn ghost" href="{{portal.url}}" target=_blank rel=noopener>{{portal.label}}</a>{% endif %}</div>{% endif %}
{% for s in sets %}<details class=box id="s1273set{{s.id}}" {{'open' if s.id == open_id}}><summary style="cursor:pointer;font-weight:700;font-size:16px">{{s.title}} ({{s.papers|length}}) <span class=m style="font-weight:400">— tap to open</span></summary>
{% if s.n_fresh %}<div style="font-size:14px;color:#3A4444;margin:8px 0 6px"><b>Nothing to do now.</b> At the next renewal ({{year}}), get a fresh copy of the papers marked 'fresh in {{year}}'. The rest go again as they are.</div>{% endif %}
{% for p in s.papers %}<div class=row style="justify-content:space-between;border-top:1px solid #EEF1F1;padding:8px 0">
<span>{% if p.file %}<a href="{{url_for('s1273_file', pid=p.id)}}" style="font-size:15px">{{p.name}}</a>{% else %}<span style="font-size:15px">{{p.name}}</span> <span class=m>· file not added yet</span>{% endif %}</span>
<span class=row>{% if p.fresh %}<span style="font-size:12px;background:#FFF4E5;color:#7A4200;border-radius:999px;padding:3px 9px;font-weight:700">fresh in {{year}}</span>{% endif %}
{% if owner and not p.file %}<details><summary class=m style="cursor:pointer">add the file</summary><form method=post enctype=multipart/form-data action="{{url_for('s1273_pfile', pid=p.id)}}" class=row style="margin-top:6px">
<input type=file name=file accept="{{ext}}" required><button class="btn small">Save</button></form></details>{% endif %}</span></div>{% endfor %}
{% if owner %}<details style="border-top:1px solid #EEF1F1;margin-top:8px;padding-top:8px"><summary style="cursor:pointer;font-weight:700;font-size:14px;color:#0B5F5F">+ Add papers</summary>
<form method=post enctype=multipart/form-data action="{{url_for('s1273_add', item_id=r.id)}}" style="margin-top:8px"><input type=hidden name=set_id value="{{s.id}}">
<label>The paper's name<input type=text name=name maxlength=120 required></label>
<label class=opt style="margin:0 0 10px"><input type=checkbox name=fresh value=1> fresh in {{year}} — a new copy is needed at the next renewal</label>
<label>The file — a PDF or a photo (it can be added later)<input type=file name=file accept="{{ext}}"></label>
<button class="btn small">Save</button></form></details>{% endif %}
</details>{% endfor %}
{% if owner %}<details class=box id=s1273new><summary style="cursor:pointer;font-weight:700;color:#0B5F5F">+ Keep a set of papers with this licence</summary>
<form method=post enctype=multipart/form-data action="{{url_for('s1273_add', item_id=r.id)}}" style="margin-top:8px">
<label>The set's name<input type=text name=title maxlength=80 placeholder="e.g. Papers submitted in 2025" required></label>
<label>The first paper's name<input type=text name=name maxlength=120 required></label>
<label class=opt style="margin:0 0 10px"><input type=checkbox name=fresh value=1> fresh in {{year}} — a new copy is needed at the next renewal</label>
<label>The file — a PDF or a photo (it can be added later)<input type=file name=file accept="{{ext}}"></label>
<button class="btn small">Save</button></form></details>{% endif %}
</div>"""


def s1273_ensure(db):
    for s in S1273_DDL:
        db.execute(s)
    db.commit()


def sets_of(db, item_id):
    """The sets kept with one licence row, each with its papers (voided ones left out); [] when the tables are not there yet."""
    try:
        sets = [dict(s) for s in db.execute("SELECT * FROM lic_set WHERE item_id=? AND voided_at IS NULL ORDER BY id", (item_id,))]
        for s in sets:
            s["papers"] = [dict(p) for p in db.execute("SELECT * FROM lic_set_paper WHERE set_id=? AND voided_at IS NULL ORDER BY sort, id",
                                                       (s["id"],))]
            s["n_fresh"] = sum(1 for p in s["papers"] if p["fresh"])
        return sets
    except sqlite3.Error:
        return []


def add_set(db, item_id, title, portal=("", ""), who=""):
    t = str(title or "").strip()[:80]
    if not t:
        raise ValueError("the set needs a name")
    return db.execute("INSERT INTO lic_set(item_id, title, portal_url, portal_label, at, by_whom) VALUES(?,?,?,?,?,?)",
                      (item_id, t, portal[0], portal[1], now_s(), who or "")).lastrowid


def add_set_paper(db, set_id, name, fresh=0, file="", who=""):
    n = str(name or "").strip()[:120]
    if not n:
        raise ValueError("the paper needs a name")
    srt = (db.execute("SELECT COALESCE(MAX(sort), 0) FROM lic_set_paper WHERE set_id=?", (set_id,)).fetchone()[0] or 0) + 1
    return db.execute("INSERT INTO lic_set_paper(set_id, name, fresh, file, sort, at, by_whom, file_at, file_by) VALUES(?,?,?,?,?,?,?,?,?)",
                      (set_id, n, 1 if fresh else 0, file or "", srt, now_s(), who or "", now_s() if file else None,
                       (who or "") if file else "")).lastrowid


def _set_row(db, set_id):
    return db.execute("SELECT s.*, i.grp FROM lic_set s JOIN renewal_item i ON i.id=s.item_id WHERE s.id=? AND s.voided_at IS NULL",
                      (set_id,)).fetchone()


def _paper_row(db, pid):
    return db.execute("SELECT p.*, s.item_id, i.grp FROM lic_set_paper p JOIN lic_set s ON s.id=p.set_id JOIN renewal_item i ON i.id=s.item_id "
                      "WHERE p.id=? AND p.voided_at IS NULL AND s.voided_at IS NULL", (pid,)).fetchone()


def s1273_box(db, item_id):
    r = db.execute("SELECT * FROM renewal_item WHERE id=?", (item_id,)).fetchone()
    if r is None:
        return ""
    owner = _role() == "owner"
    sets = sets_of(db, item_id)
    if not sets and not (owner and not r["closed"]):
        return ""
    v = row_view(db, r)
    portal = next(({"url": s["portal_url"], "label": s["portal_label"] or "Open the portal"} for s in sets
                   if re.match(r"^https://[A-Za-z0-9.-]+(/[^\s\"'<>]*)?$", s["portal_url"] or "")), None)
    try:
        open_id = int(request.args.get("set") or 0)
    except ValueError:
        open_id = 0
    return render_template_string(S1273_BOX, r=r, sets=sets, owner=owner and not r["closed"], year=(r["expires_on"] or "")[:4],
                                  cert=v["paper_href"] if (sets and v["paper"] != "missing") else "", portal=portal, open_id=open_id,
                                  ext=S1273_FILE_EXT)


def s1273_item_view(**kw):
    out = OLD["s1273_item"](**kw)
    try:
        body, rest = (out[0], out[1:]) if isinstance(out, tuple) else (out, None)
        if isinstance(body, str):
            i = body.find("id=s1229set")
            i = body.rfind("<form", 0, i) if i >= 0 else body.find("<div class=box><b>History</b>")
            if i >= 0:
                b = s1273_box(AR.get_db(), int(kw.get("item_id")))
                if b:
                    body = body[:i] + b + body[i:]
            return (body,) + rest if rest is not None else body
    except Exception as ex:                                          # noqa: BLE001
        print("S1273 item sets: %s" % ex, file=sys.stderr)
    return out


def _s1273_back(item_id, set_id=None, msg=""):
    if msg:
        return s1273_item_view(item_id=item_id, msg=msg, code=400)
    return redirect(url_for("s1229_item", item_id=item_id, set=set_id or None) + ("#s1273set%d" % set_id if set_id else "#s1273"))


def s1273_post_add(item_id):
    db = _gate()
    if _role() != "owner":
        abort(403)
    r = _item_or_404(db, item_id, "owner")
    if r["closed"]:
        return _s1273_back(item_id, msg="This period is closed — add papers on the licence's current page.")
    who = _who()
    try:
        sid = request.form.get("set_id")
        if sid:
            s = _set_row(db, int(sid))
            if s is None or s["item_id"] != item_id:
                abort(404)
            sid = s["id"]
            name = request.form.get("name")
            if not str(name or "").strip():
                raise ValueError("the paper needs a name")
            f = RN._save_file(request.files.get("file"))
        else:
            title = request.form.get("title")
            if not str(title or "").strip():
                raise ValueError("the set needs a name")
            if not str(request.form.get("name") or "").strip():
                raise ValueError("the paper needs a name")
            f = RN._save_file(request.files.get("file"))
            sid = add_set(db, item_id, title, who=who)
        add_set_paper(db, sid, request.form.get("name"), request.form.get("fresh") == "1", f, who)
        event(db, item_id, "paper kept", text="kept with the licence: %s" % str(request.form.get("name") or "")[:120], who=who)
        db.commit()
    except ValueError as ex:
        db.rollback()
        return _s1273_back(item_id, msg="Not saved: %s." % ex)
    return _s1273_back(item_id, sid)


def s1273_post_file(pid):
    db = _gate()
    if _role() != "owner":
        abort(403)
    p = _paper_row(db, pid)
    if p is None:
        abort(404)
    if p["file"]:
        return _s1273_back(p["item_id"], p["set_id"])
    try:
        f = RN._save_file(request.files.get("file"))
        if not f:
            raise ValueError("no file was chosen")
    except ValueError as ex:
        return _s1273_back(p["item_id"], msg="Not saved: %s." % ex)
    db.execute("UPDATE lic_set_paper SET file=?, file_at=?, file_by=? WHERE id=? AND file=''", (f, now_s(), _who(), pid))
    event(db, p["item_id"], "paper kept", text="file added: %s" % p["name"][:120], who=_who())
    db.commit()
    return _s1273_back(p["item_id"], p["set_id"])


def s1273_get_file(pid):
    from flask import send_file
    db = _gate()
    p = _paper_row(db, pid)
    if p is None or not p["file"]:
        abort(404)
    if p["grp"] not in RN.groups_for(_role()):
        abort(403)
    fp = os.path.join(AR.UPLOAD_DIR, p["file"])
    if ".." in p["file"] or not os.path.isfile(fp):
        abort(404)
    return send_file(fp)


def s1273_renew_item(db, item_id, new_expiry, *a, **k):
    """renew_item as before; the papers kept with the licence go with it to its next period."""
    nid = OLD["s1273_renew_item"](db, item_id, new_expiry, *a, **k)
    try:
        if nid and nid != item_id:
            db.execute("UPDATE lic_set SET item_id=? WHERE item_id=? AND voided_at IS NULL", (nid, item_id))
    except sqlite3.Error as ex:
        print("S1273 carry: %s" % ex, file=sys.stderr)
    return nid


def heal_s1273(db, dry=False, notes=None):
    """The data step (once, guarded; a second run changes nothing): each CMO registration's 2025 set, by name, no file. A row not found
    exactly once is left for the page and said in notes (a list the caller passes), never in the lines it returns."""
    out = []
    if not dry:
        s1273_ensure(db)
    for grp, like, papers, label in (("Clinic", "clinic registration cmo%", CMO_MKA, "the clinic's"),
                                     ("NK Pathology", "nk pathology registration cmo%", CMO_NK, "NK Pathology's")):
        rows = db.execute("SELECT * FROM renewal_item WHERE closed=0 AND grp=? AND lower(what) LIKE ?", (grp, like)).fetchall()
        if len(rows) != 1:
            if notes is not None:
                notes.append("NOT seeded: %s CMO registration -- %d open rows match, not exactly one (left for the page)" % (label, len(rows)))
            continue
        r = rows[0]
        try:
            have = db.execute("SELECT 1 FROM lic_set WHERE item_id=? AND voided_at IS NULL", (r["id"],)).fetchone()
        except sqlite3.Error:
            have = None
        if have is not None:
            continue
        if not dry:
            sid = add_set(db, r["id"], CMO_SET_TITLE, CMO_PORTAL, S1273_WHO)
            for n, fr in papers:
                add_set_paper(db, sid, n, fr, "", S1273_WHO)
            event(db, r["id"], "paper kept", text="the 2025 submission kept as a set (%d papers, names only)" % len(papers), who=S1273_WHO)
        out.append("set kept: %s CMO registration -- '%s', %d papers (%d marked fresh), files to add" % (
            label, CMO_SET_TITLE, len(papers), sum(1 for _n, fr in papers if fr)))
    if not dry:
        db.commit()
    return out


_s1265_mount_pre1273 = _s1265_mount


def _s1265_mount(ar, gate):                                          # noqa: F811 -- S1273: S1265's mount, then the sets
    global S1273_MOUNTED
    _s1265_mount_pre1273(ar, gate)
    if not S1265_MOUNTED or "s1273_item" in OLD:
        print("S1273 NOT mounted: S1265 did not mount", file=sys.stderr)
        return
    try:
        c = sqlite3.connect(ar.DB_PATH if hasattr(ar, "DB_PATH") else ar.app.config.get("DATABASE"), timeout=30)
        try:
            s1273_ensure(c)
        finally:
            c.close()
    except Exception as ex:                                          # noqa: BLE001
        print("S1273 ensure at mount: %s" % ex, file=sys.stderr)
    OLD["s1273_item"] = ar.app.view_functions["s1229_item"]
    ar.app.view_functions["s1229_item"] = s1273_item_view
    ar.app.add_url_rule("/licences/<int:item_id>/papers/add", "s1273_add", gate(s1273_post_add), methods=["POST"])
    ar.app.add_url_rule("/licences/papers/<int:pid>/file", "s1273_pfile", gate(s1273_post_file), methods=["POST"])
    ar.app.add_url_rule("/licences/papers/<int:pid>", "s1273_file", gate(s1273_get_file))
    if "s1273_renew_item" not in OLD:
        OLD["s1273_renew_item"] = RN.renew_item
        RN.renew_item = s1273_renew_item
    S1273_MOUNTED = True
# =================================================================================================== S1273 end


# =================================================================================================== S1279_LICENCE_REMINDERS
# Scan App S689, 13-Dec-2026, his word 19:53 IST and 'Daily right after the 3rd':
#   Reminder pattern, per licence (the 08:42 renewals mail's pace for that row; the console shows every due row anyway):
#     std     the renewals list's own pace (as before)
#     fire    1 month before, a week later, a week later again (30 . 23 . 16 days), then DAILY from 15 days before until done
#     weekly  weekly from the reminder start until done; daily once overdue
#   Vendor WhatsApp from the reception phone (S1262's road: reception_phone_queue, kind 'renewal', 08:00-21:00 IST, each stage once per
#   expiry date in renewal_wa; the switch renewal_wa.on, his, already ON): a licence set to 'Automatic' with WhatsApp, its issuer on the
#   Vendors page with a number, and stages '1m' (1 month before) or '1m,7d' (+ 7 days before). Who and what are on the licence's page.
#   Table (additive): lic_plan. The plan follows the licence to its next period. The hourly run is licence_wa.py (cron # S1279_LICENCE_WA).
#   Data step heal_s1279 (once, guarded): fire refills (both) -> 'fire', remind 30 days; Nagar Nigam taxes -> due 30-06 each year,
#   'weekly' from 1 May (remind 60 days); PI Dr Bhawna -> Namit on Variety Stationers' number, 1m + 7d; PI Dr Manoj -> Rakesh (HICL),
#   1m (the vendor row made, his number to be added on the Vendors page); NK's paramedic line 'provisional registration' -> 'provisional
#   degree (B.Sc. MLT)' (the paper is a degree, S689's read). Mounted by re-binding _s1265_mount again: no line above this block changes.
S1279 = "S1279"
S1279_MOUNTED = False
S1279_WHO = "S1279 (his word 19:53 13-Dec)"
PLANS = (("std", "Standard (the renewals list's own pace)"),
         ("fire", "1 month before, then a week later twice, then daily from 15 days before"),
         ("weekly", "Weekly until done (daily once overdue)"))
WA_STAGES = (("", "No message"), ("1m", "1 month before"), ("1m,7d", "1 month and 7 days before"))
S1279_DDL = ("""CREATE TABLE IF NOT EXISTS lic_plan(
         item_id INTEGER PRIMARY KEY, plan TEXT NOT NULL DEFAULT 'std', wa_stages TEXT NOT NULL DEFAULT '', wa_name TEXT NOT NULL DEFAULT '',
         wa_label TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '', by_whom TEXT NOT NULL DEFAULT '')""",)
S1279_BOX = """<form method=post action="{{url_for('s1279_plan', item_id=r.id)}}" class=box id=s1279>
<b>How you are reminded</b> <span class=m>· in the 08:42 renewals mail (your console shows it every day it is due)</span>
<div style="margin:6px 0 10px">{% if owner %}{% for k, w in plans %}<label class=opt style="margin:0 0 4px"><input type=radio name=plan value="{{k}}" {{'checked' if p.plan == k}}> {{w}}</label>{% endfor %}
{% else %}{{plan_word}}{% endif %}</div>
<b>WhatsApp to the vendor</b> <span class=m>· from the reception phone, 8 am to 9 pm</span>
{% if owner %}<div class=row style="margin:6px 0">{% for k, w in stages %}<label class=opt><input type=radio name=wa_stages value="{{k}}" {{'checked' if p.wa_stages == k}}> {{w}}</label>{% endfor %}</div>
<div class=row style="margin:0 0 6px"><label style="margin:0">Say Namaste to<input type=text name=wa_name value="{{p.wa_name}}" maxlength=40 placeholder="e.g. Namit" style="max-width:160px"></label>
<label style="margin:0">The policy, as the message names it<input type=text name=wa_label value="{{p.wa_label}}" maxlength=90 placeholder="{{r.what}}" style="min-width:280px"></label></div>{% endif %}
<div class=m style="margin:4px 0 8px">{{wa_line}}</div>
{% if owner %}<button class="btn small">Save</button>{% endif %}
</form>"""


def s1279_ensure(db):
    for s in S1279_DDL:
        db.execute(s)
    db.commit()


def plan_of(db, item_id):
    try:
        r = db.execute("SELECT * FROM lic_plan WHERE item_id=?", (item_id,)).fetchone()
    except sqlite3.Error:
        r = None
    if r is None:
        return {"item_id": item_id, "plan": "std", "wa_stages": "", "wa_name": "", "wa_label": ""}
    return dict(r)


def put_plan(db, item_id, who="", **kw):
    p = plan_of(db, item_id)
    p.update({k: v for k, v in kw.items() if k in ("plan", "wa_stages", "wa_name", "wa_label")})
    if p["plan"] not in dict(PLANS) or p["wa_stages"] not in dict(WA_STAGES):
        raise ValueError("not a known reminder pattern")
    db.execute("INSERT OR REPLACE INTO lic_plan(item_id, plan, wa_stages, wa_name, wa_label, at, by_whom) VALUES(?,?,?,?,?,?,?)",
               (item_id, p["plan"], p["wa_stages"], str(p["wa_name"] or "")[:40], str(p["wa_label"] or "")[:90], now_s(), who or ""))


def plan_gap(plan, d):
    """Days between two mails for a row on this pattern; None = the renewals list's own pace."""
    if plan == "fire":
        return 1 if d <= 15 else 7
    if plan == "weekly":
        return 1 if d < 0 else 7
    return None


def s1279_due_list(db, on=None):
    """renewals_one.due_list with each row's own pattern (the 08:42 mail): its exact shape, the gap per row."""
    on = on or RN.today()
    nags = {r["item_id"]: r["last_nag_on"] for r in db.execute("SELECT * FROM renewal_nag")}
    try:
        plans = {r[0]: r[1] for r in db.execute("SELECT item_id, plan FROM lic_plan")}
    except sqlite3.Error:
        plans = {}
    items, nag_now = [], False
    for r, d in RN.due_rows(db, on):
        gap = plan_gap(plans.get(r["id"], "std"), d) or RN.gap_for(d, int(r["remind_days"]))
        last = nags.get(r["id"])
        since = (on - datetime.date.fromisoformat(last)).days if last else 999
        nag = since >= gap
        nag_now = nag_now or nag
        items.append({"id": r["id"], "what": r["what"], "group": r["grp"], "expires_on": r["expires_on"], "days": d,
                      "remind_days": int(r["remind_days"]), "last4": r["last4"], "note": r["note"], "nag_today": nag})
    return items, nag_now


def wa_vendor(db, r):
    """(vendor row or None, its phone as the Vendors page holds it, or '') for a licence: the vendor its settings name, else the issuer
    by name. The phone goes to the queue as stored (S1262's own way; the queue normalises it); '' when it holds no usable number."""
    m = meta(db, r)
    v = vendor_of(db, m.get("vendor_id")) or vendor_by_name(db, m.get("issuer"))
    return v, ((v["phone"] or "").strip() if v is not None and wa_digits(v["phone"]) else "")


def wa_stage(stages, exp_iso, on):
    """The stage to send today ('1m' | '7d' | None): S1262's own clock; '7d' falls back to '1m' when only '1m' is asked."""
    st, d = RN.s1262_stage(exp_iso, on)
    if st == "7d" and "7d" not in stages.split(","):
        st = "1m"
    return (st if st and st in stages.split(",") else None), d


def wa_text(p, r, st, d):
    name = (p.get("wa_name") or "").strip() or "Sir"
    what = (p.get("wa_label") or "").strip() or r["what"]
    left = "lagbhag 1 mahina baaki hai" if d > 21 else ("aaj aakhri din hai" if d == 0 else "sirf %d din baaki hain" % d)
    return ("Namaste %s ji,\nDr Manoj Agarwal Clinic: %s %s ko khatam ho rahi hai — %s.\n"
            "Kripya renewal karwa dein aur nayi policy / paper bhej dein.\nDhanyavaad." % (name, RN.mask(what), dmy(r["expires_on"]), left))


def wa_sent(db, item_id, stage, exp_iso):
    """The day (IST 'YYYY-MM-DD') this stage went for this expiry date, or ''."""
    r = db.execute("SELECT at FROM renewal_wa WHERE item_id=? AND stage=? AND expires_on=?", (item_id, stage, exp_iso)).fetchone()
    return (r[0] or "")[:10] if r is not None else ""


def wa_due(db, on=None):
    """[(row, plan, vendor, number, stage, days)] still to send, each stage once per expiry date."""
    on = on or RN.today()
    out = []
    try:
        ps = [dict(x) for x in db.execute("SELECT * FROM lic_plan WHERE wa_stages<>''")]
    except sqlite3.Error:
        return out
    for p in ps:
        r = db.execute("SELECT * FROM renewal_item WHERE id=? AND closed=0", (p["item_id"],)).fetchone()
        if r is None:
            continue
        m = meta(db, r)
        if (m.get("vmode") or "off") != "auto" or not m.get("v_wa"):
            continue
        st, d = wa_stage(p["wa_stages"], r["expires_on"], on)
        if not st or wa_sent(db, r["id"], st, r["expires_on"]):
            continue
        if st == "7d":                                               # the 1-month one went late (within 3 days): not two days running
            m1 = wa_sent(db, r["id"], "1m", r["expires_on"])
            if m1 and (on - datetime.date.fromisoformat(m1)).days < 3:
                continue
        v, num = wa_vendor(db, r)
        out.append((r, p, v, num, st, d))
    return out


def s1279_run(db_path, on=None, now_dt=None, out=print):
    """The hourly run (licence_wa.py). Switch renewal_wa.on off -> nothing. A refusal (hours, busy, off, no number) records nothing."""
    db = sqlite3.connect(db_path, timeout=30)
    db.row_factory = sqlite3.Row
    try:
        db.execute(RN.WA_DDL_S1262)
        db.commit()
        if not RN.s1262_on(db):
            out("licence_wa %s: switched OFF (renewal_wa.on) -- nothing sent" % S1279)
            return 0
        due = wa_due(db, on)
        if not due:
            out("licence_wa %s: nothing due" % S1279)
            return 0
        q = RN._s1262_queue_mod()
        for r, p, v, num, st, d in due:
            vname = v["name"] if v is not None else (meta(db, r).get("issuer") or "")
            kw = {"now": now_dt} if now_dt is not None else {}
            res = q.queue(kind="renewal", vendor=vname or "(no vendor)", to=num, text=wa_text(p, r, st, d), caller="renewals_one", **kw)
            if res.get("ok"):
                try:
                    db.execute("INSERT OR IGNORE INTO renewal_wa(item_id, stage, expires_on, at, msg_id, status) VALUES(?,?,?,?,?,?)",
                               (r["id"], st, r["expires_on"], now_dt.strftime("%Y-%m-%d %H:%M:%S") if now_dt is not None else now_s(),
                                res.get("id"), res.get("status") or ""))
                    event(db, r["id"], "asked", channel="WhatsApp (reception phone)", text="to %s, %s" % (vname, st), who=S1279_WHO)
                    db.commit()
                except sqlite3.Error as ex:
                    db.rollback()
                    out("licence_wa %s: %s (%s) queued as message %s but NOT recorded: %s" % (S1279, RN.mask(r["what"]), st, res.get("id"), ex))
                    continue
                out("licence_wa %s: %s (%s, %s) to %s queued as message %s" % (S1279, RN.mask(r["what"]), dmy(r["expires_on"]), st, vname, res.get("id")))
            else:
                out("licence_wa %s: %s (%s, %s) to %s NOT queued: %s" % (S1279, RN.mask(r["what"]), dmy(r["expires_on"]), st, vname or "?", res.get("error")))
        return 0
    finally:
        db.close()


def wa_check(db_path, on=None):
    """Reads only: the switch, each licence with a vendor message -- its vendor, whether a number is there (never shown), its next send."""
    db = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        on = on or RN.today()
        lines = ["switch renewal_wa.on %s" % ("ON" if RN.s1262_on(db) else "OFF")]
        for p in [dict(x) for x in db.execute("SELECT * FROM lic_plan WHERE wa_stages<>'' ORDER BY item_id")]:
            r = db.execute("SELECT * FROM renewal_item WHERE id=? AND closed=0", (p["item_id"],)).fetchone()
            if r is None:
                continue
            v, num = wa_vendor(db, r)
            st, d = wa_stage(p["wa_stages"], r["expires_on"], on)
            if st and wa_sent(db, r["id"], st, r["expires_on"]):
                st = None
                d = -1 if d < 0 else d
            sent = ", ".join("%s sent %s" % (k, dmy(wa_sent(db, r["id"], k, r["expires_on"]))) for k in ("1m", "7d") if wa_sent(db, r["id"], k, r["expires_on"]))
            first = add_months(r["expires_on"], -1)
            lines.append("%s till %s -> %s (%s), number %s, %s -- %s" % (
                RN.mask(r["what"]), dmy(r["expires_on"]), v["name"] if v is not None else "NO VENDOR", p["wa_stages"],
                "there" if num else "MISSING", "Automatic" if (meta(db, r).get("vmode") == "auto") else "NOT Automatic",
                ("due now (%s)" % st) if st else (sent or ("first on %s" % dmy(first) if d > 0 else "expired"))))
        return lines
    finally:
        db.close()


def s1279_box(db, item_id):
    r = db.execute("SELECT * FROM renewal_item WHERE id=?", (item_id,)).fetchone()
    if r is None or r["closed"]:
        return ""
    p = plan_of(db, item_id)
    v, num = wa_vendor(db, r)
    m = meta(db, r)
    if not p["wa_stages"]:
        wa_line = "No vendor message for this licence."
    elif v is None:
        wa_line = "Choose who issues it (Issued by, below, with a name on the Vendors page) -- no message can go without a number."
    elif not num:
        wa_line = "%s's number is not on the Vendors page yet -- add it there and the messages start." % v["name"]
    elif (m.get("vmode") or "off") != "auto" or not m.get("v_wa"):
        wa_line = "Set 'Message to the vendor' below to Automatic with WhatsApp for these to go."
    else:
        wa_line = "Goes to %s on %s's number: %s (the first on %s)." % (p["wa_name"] or v["name"], v["name"], dict(WA_STAGES)[p["wa_stages"]].lower(),
                                                                    dmy(add_months(r["expires_on"], -1)))
    return render_template_string(S1279_BOX, r=r, p=p, owner=_role() == "owner", plans=PLANS, stages=WA_STAGES,
                                  plan_word=dict(PLANS).get(p["plan"], ""), wa_line=wa_line)


def s1279_item_view(**kw):
    out = OLD["s1279_item"](**kw)
    try:
        body, rest = (out[0], out[1:]) if isinstance(out, tuple) else (out, None)
        if isinstance(body, str):
            i = body.find("id=s1229set")
            i = body.rfind("<form", 0, i) if i >= 0 else -1
            if i >= 0:
                b = s1279_box(AR.get_db(), int(kw.get("item_id")))
                if b:
                    body = body[:i] + b + body[i:]
            return (body,) + rest if rest is not None else body
    except Exception as ex:                                          # noqa: BLE001
        print("S1279 item box: %s" % ex, file=sys.stderr)
    return out


def s1279_post_plan(item_id):
    db = _gate()
    if _role() != "owner":
        abort(403)
    r = _item_or_404(db, item_id, "owner")
    if r["closed"]:
        abort(404)
    f = request.form
    try:
        put_plan(db, item_id, who=_who(), plan=f.get("plan") or "std", wa_stages=f.get("wa_stages") or "",
                 wa_name=(f.get("wa_name") or "").strip(), wa_label=(f.get("wa_label") or "").strip())
        event(db, item_id, "settings", text="reminder pattern %s; vendor WhatsApp %s" % (f.get("plan") or "std", f.get("wa_stages") or "none"), who=_who())
        db.commit()
    except ValueError as ex:
        db.rollback()
        return s1279_item_view(item_id=item_id, msg="Not saved: %s." % ex, code=400)
    return redirect(url_for("s1229_item", item_id=item_id) + "#s1279")


def s1279_renew_item(db, item_id, new_expiry, *a, **k):
    """renew_item as before; the licence's reminder pattern and vendor message go with it to its next period."""
    nid = OLD["s1279_renew_item"](db, item_id, new_expiry, *a, **k)
    try:
        if nid and nid != item_id:
            p = db.execute("SELECT * FROM lic_plan WHERE item_id=?", (item_id,)).fetchone()
            if p is not None and db.execute("SELECT 1 FROM lic_plan WHERE item_id=?", (nid,)).fetchone() is None:
                db.execute("INSERT INTO lic_plan(item_id, plan, wa_stages, wa_name, wa_label, at, by_whom) VALUES(?,?,?,?,?,?,?)",
                           (nid, p["plan"], p["wa_stages"], p["wa_name"], p["wa_label"], now_s(), "carried from the last period"))
    except sqlite3.Error as ex:
        print("S1279 carry: %s" % ex, file=sys.stderr)
    return nid


def _one(db, q, args=()):
    rows = db.execute(q, args).fetchall()
    return rows[0] if len(rows) == 1 else None


def heal_s1279(db, dry=False, notes=None):
    """The data step (once, guarded; a second run changes nothing). Lines it did (or would); a row not found once goes in notes."""
    out = []
    if not dry:
        s1279_ensure(db)

    def note(t):
        if notes is not None:
            notes.append(t)

    def have_plan(iid):
        try:
            return db.execute("SELECT 1 FROM lic_plan WHERE item_id=?", (iid,)).fetchone() is not None
        except sqlite3.Error:
            return False
    fires = db.execute("SELECT * FROM renewal_item WHERE closed=0 AND lower(what) LIKE 'fire extinguisher%' AND grp IN ('Clinic','NK Pathology') ORDER BY id").fetchall()
    if len(fires) != 2:
        note("fire refills: %d open rows, not 2 -- left for the page" % len(fires))
    for r in fires if len(fires) == 2 else ():
        if have_plan(r["id"]):
            continue
        if not dry:
            put_plan(db, r["id"], who=S1279_WHO, plan="fire")
            db.execute("UPDATE renewal_item SET remind_days=30 WHERE id=?", (r["id"],))
            event(db, r["id"], "settings", text="reminders: 1 month before, then weekly twice, then daily", who=S1279_WHO)
        out.append("%s: 1 month before (%s), a week later twice, then daily" % (r["what"], dmy(add_months(r["expires_on"], -1))))
    nn = _one(db, "SELECT * FROM renewal_item WHERE closed=0 AND grp='Civic' AND lower(what) LIKE 'nagar nigam%tax%'")
    if nn is None:
        note("Nagar Nigam taxes: not one open row -- left for the page")
    elif not have_plan(nn["id"]):
        due = "%s-06-30" % nn["expires_on"][:4]
        if due < RN.today().isoformat():                             # never a date already gone: the next 30 June
            due = "%d-06-30" % (RN.today().year + (1 if RN.today().isoformat() > "%d-06-30" % RN.today().year else 0))
        if not dry:
            RN.fix_expiry(db, nn["id"], due, who=S1279_WHO)
            db.execute("UPDATE renewal_item SET remind_days=60 WHERE id=?", (nn["id"],))
            put_plan(db, nn["id"], who=S1279_WHO, plan="weekly")
            event(db, nn["id"], "settings", text="due 30 June each year; weekly from 1 May", who=S1279_WHO)
        out.append("%s: due %s (was %s), weekly from %s" % (nn["what"], dmy(due), dmy(nn["expires_on"]), dmy("%s-05-01" % due[:4])))
    vv = _one(db, "SELECT * FROM vendors WHERE lower(name) LIKE 'variety%'")
    pb = _one(db, "SELECT * FROM renewal_item WHERE closed=0 AND lower(what) LIKE 'professional indemnity%' AND lower(what) LIKE '%bhawna%'")
    if pb is None or vv is None:
        note("PI Dr Bhawna: %s -- left for the page" % ("no single row" if pb is None else "no single Variety Stationers vendor"))
    elif not have_plan(pb["id"]):
        if not dry:
            event(db, pb["id"], "settings", text="WhatsApp to Namit (%s), 1 month and 7 days before; issued by was '%s'" % (vv["name"], meta(db, pb).get("issuer") or ""), who=S1279_WHO)
            put_meta(db, pb["id"], vendor_id=vv["id"], issuer=vv["name"], vmode="auto", v_wa=1, v_em=0, updated_by=S1279_WHO)
            put_plan(db, pb["id"], who=S1279_WHO, wa_stages="1m,7d", wa_name="Namit", wa_label="Dr Bhawna Agarwal ki Professional Indemnity policy")
        out.append("%s: WhatsApp to Namit on %s's number, 1 month and 7 days before (first %s)" % (pb["what"], vv["name"], dmy(add_months(pb["expires_on"], -1))))
    pm = _one(db, "SELECT * FROM renewal_item WHERE closed=0 AND lower(what) LIKE 'professional indemnity%' AND lower(what) LIKE '%manoj%'")
    if pm is None:
        note("PI Dr Manoj: no single row -- left for the page")
    elif not have_plan(pm["id"]):
        rk = vendor_by_name(db, "Rakesh (HICL)")
        if not dry:
            if rk is None:
                db.execute("INSERT INTO vendors(name, notes) VALUES(?, ?)", ("Rakesh (HICL)", "Dr Manoj's Professional Indemnity -- his number to be added (S1279)"))
                rk = vendor_by_name(db, "Rakesh (HICL)")
            event(db, pm["id"], "settings", text="WhatsApp to Rakesh (HICL), 1 month before; issued by was '%s'" % (meta(db, pm).get("issuer") or ""), who=S1279_WHO)
            put_meta(db, pm["id"], vendor_id=rk["id"], issuer=rk["name"], vmode="auto", v_wa=1, v_em=0, updated_by=S1279_WHO)
            put_plan(db, pm["id"], who=S1279_WHO, wa_stages="1m", wa_name="Rakesh", wa_label="Dr Manoj Agarwal ki Professional Indemnity policy")
        out.append("%s: WhatsApp to Rakesh (HICL), 1 month before (first %s)%s" % (pm["what"], dmy(add_months(pm["expires_on"], -1)),
                                                                              "" if rk is not None and rk["phone"] else " -- his number to be added on the Vendors page"))
    try:
        pv = db.execute("SELECT id FROM lic_set_paper WHERE name='Paramedic Parvesh Kumari: provisional registration' AND voided_at IS NULL").fetchall()
    except sqlite3.Error:
        pv = []
    if len(pv) == 1:
        if not dry:
            db.execute("UPDATE lic_set_paper SET name='Paramedic Parvesh Kumari: provisional degree (B.Sc. MLT)' WHERE id=?", (pv[0][0],))
        out.append("NK Pathology's CMO papers: 'provisional registration' renamed 'provisional degree (B.Sc. MLT)'")
    if not dry:
        db.commit()
    return out


_s1265_mount_pre1279 = _s1265_mount


def _s1265_mount(ar, gate):                                          # noqa: F811 -- S1279: S1265's and S1273's mounts, then this
    global S1279_MOUNTED
    _s1265_mount_pre1279(ar, gate)
    if not S1273_MOUNTED or "s1279_item" in OLD:
        print("S1279 NOT mounted: S1273 did not mount", file=sys.stderr)
        return
    try:
        c = sqlite3.connect(ar.DB_PATH if hasattr(ar, "DB_PATH") else ar.app.config.get("DATABASE"), timeout=30)
        try:
            s1279_ensure(c)
        finally:
            c.close()
    except Exception as ex:                                          # noqa: BLE001
        print("S1279 ensure at mount: %s" % ex, file=sys.stderr)
    OLD["s1279_item"] = ar.app.view_functions["s1229_item"]
    ar.app.view_functions["s1229_item"] = s1279_item_view
    ar.app.add_url_rule("/licences/<int:item_id>/reminders", "s1279_plan", gate(s1279_post_plan), methods=["POST"])
    if "s1279_renew_item" not in OLD:
        OLD["s1279_renew_item"] = RN.renew_item
        RN.renew_item = s1279_renew_item
    if "s1279_due_list" not in OLD and callable(getattr(RN, "due_list", None)):
        OLD["s1279_due_list"] = RN.due_list
        RN.due_list = s1279_due_list
    S1279_MOUNTED = True
# =================================================================================================== S1279 end


# =================================================================================================== S1285_NN_PROPERTIES
# Scan App S689, 13-Dec-2026, part 3 of D1392 (his 21:25: the two current receipts; 'bills are not compulsory').
#   On the Nagar Nigam taxes licence: 'Your properties' -- each property (its number as the Nagar Nigam prints it, ward, address) with
#   its receipts year by year (tax, rebate, paid, the date, the receipt to view); this year's line says paid or not yet; 'Pay on the
#   portal'. '+ Add a receipt': the PDF is read from its own text (no guess; a photo or a page without text is left for him to type),
#   what was read is SHOWN before anything is saved, and Save keeps it -- a new property number makes the property. When every
#   property has its receipt for the year due (30 June Y -> year Y-(Y+1)), the licence moves on to the next 30 June by itself.
#   Tables (additive): lic_prop, lic_prop_rcpt. No number of any kind in this file (F-185): every figure comes from his receipts.
#   Mounted by re-binding _s1265_mount again: no line above this block changes.
S1285 = "S1285"
S1285_MOUNTED = False
NN_PORTAL = ("https://ptms-citizen.nagarnigambareilly.com/", "Pay on the Nagar Nigam portal")
NN_PORTAL2 = ("https://e-nagarsewaup.gov.in/onlinepay/citlogin", "e-NagarSewa (the state portal)")
NN_NAME = re.compile(r"nagar\s*nigam.*tax", re.I)
NN_FILE = re.compile(r"^renewals/[0-9a-f]{32}\.(pdf|jpg|jpeg|png)$")
VENV_PY = "/root/wa/venv/bin/python3"
S1285_DDL = ("""CREATE TABLE IF NOT EXISTS lic_prop(
         id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, prop_no TEXT NOT NULL, ward TEXT NOT NULL DEFAULT '',
         address TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '', by_whom TEXT NOT NULL DEFAULT '', voided_at TEXT)""",
             """CREATE TABLE IF NOT EXISTS lic_prop_rcpt(
         id INTEGER PRIMARY KEY, prop_id INTEGER NOT NULL, period TEXT NOT NULL, receipt_no TEXT NOT NULL DEFAULT '',
         txn TEXT NOT NULL DEFAULT '', demand REAL, rebate REAL, paid REAL, mode TEXT NOT NULL DEFAULT '', paid_on TEXT NOT NULL DEFAULT '',
         file TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '', by_whom TEXT NOT NULL DEFAULT '', voided_at TEXT)""",
             "CREATE UNIQUE INDEX IF NOT EXISTS lic_prop_no ON lic_prop(prop_no) WHERE voided_at IS NULL",
             "CREATE UNIQUE INDEX IF NOT EXISTS lic_prop_rcpt_no ON lic_prop_rcpt(receipt_no) WHERE voided_at IS NULL AND receipt_no<>''",
             "CREATE UNIQUE INDEX IF NOT EXISTS lic_prop_rcpt_year ON lic_prop_rcpt(prop_id, period) WHERE voided_at IS NULL")
S1285_BOX = """<div class=box id=s1285><b>Your properties</b> <span class=m>· {{props|length}}{% if owed_n %} · <b style="color:#c62828">{{owed_n}} with an earlier year unpaid</b>{% endif %} · this year due: {{due_word}} {% if overdue %}<b style="color:#b35900">— overdue since {{due_by}}</b>{% else %}(by {{due_by}}){% endif %}</span>
<div class=row style="margin:8px 0"><a class="btn small" href="{{portal[0]}}" target=_blank rel=noopener>{{portal[1]}}</a>
<a class=m href="{{portal2[0]}}" target=_blank rel=noopener style="align-self:center">{{portal2[1]}}</a></div>
<div class=m style="margin:0 0 8px">On the portal, search by the property number (below).</div>
{% for p in props %}<div style="border-top:1px solid #ddd;padding:8px 0"><b>{{p.prop_no}}</b> <span class=m>· {{p.ward}}{% if p.address %} · {{p.address}}{% endif %}</span>
{% if owner %}<form method=post action="{{url_for('s1285_remove', pid=p.id)}}" style="display:inline" onsubmit="return confirm('Remove this property (sold or not yours)? Its receipts stay in the history.')"><button class="m" style="background:none;border:0;color:#b35900;cursor:pointer">Remove</button></form>{% endif %}
{% for w, since in p.owed %}<div style="margin:4px 0;color:#c62828"><b>{{w}} not paid — overdue since {{since}}</b></div>{% endfor %}
<div style="margin:4px 0">{% if p.due_paid %}<span style="color:#1a7f37">✓ {{due_word}} paid on {{p.due_paid}}</span>{% else %}<span style="color:#b35900">{{due_word}} not paid yet</span>{% endif %}</div>
{% for c in p.rcpts %}<div class=m>{{c.period_word}} · tax ₹{{c.demand_s}} · rebate ₹{{c.rebate_s}} · paid ₹{{c.paid_s}} on {{c.paid_on_s}}{% if c.mode %} ({{c.mode}}){% endif %}{% if c.file %} · <a href="{{url_for('s1285_file', rid=c.id)}}" target=_blank>View receipt</a>{% endif %}</div>{% endfor %}
</div>{% endfor %}
{% if read %}<form method=post action="{{url_for('s1285_save', item_id=r.id)}}" class=box style="background:#fffbe6;margin-top:10px">
<b>What the receipt says — check, then Save</b>{% if read.note %} <span style="color:#b35900">· {{read.note}}</span>{% endif %}
<input type=hidden name="file" value="{{read.file}}">
{% for k, w in fields %}<label style="margin:4px 0">{{w}}<input type=text name="{{k}}" value="{{read.get(k, '')}}" maxlength=80></label>{% endfor %}
<div class=row style="margin-top:8px"><button class="btn small">Save</button> <a class=m href="{{url_for('s1229_item', item_id=r.id)}}#s1285">Cancel</a></div></form>
{% elif owner %}<form method=post enctype=multipart/form-data action="{{url_for('s1285_read', item_id=r.id)}}" style="margin-top:10px">
<b>+ Add a receipt</b> <span class=m>· the PDF from the portal (a photo works too: you type the figures)</span>
<div class=row style="margin:6px 0"><input type=file name=file accept=".pdf,.jpg,.jpeg,.png" required> <button class="btn small">Read it</button></div></form>{% endif %}
</div>"""
NN_FIELDS = (("prop_no", "Property number (as printed)"), ("ward", "Ward / mohalla"), ("address", "Address"),
             ("period", "Tax year (e.g. 2027-2028)"), ("receipt_no", "Receipt number"), ("txn", "Transaction ID"),
             ("demand", "Tax (₹)"), ("rebate", "Rebate (₹)"), ("paid", "Paid (₹)"), ("paid_on", "Paid on (dd-mm-yyyy)"), ("mode", "Paid by"))


def s1285_ensure(db):
    for s in S1285_DDL:
        db.execute(s)
    db.commit()


def is_nn(r):
    return r is not None and r["grp"] == "Civic" and bool(NN_NAME.search(r["what"] or ""))


def due_period(r):
    y = int((r["expires_on"] or "0000")[:4])
    return "%d-%d" % (y, y + 1)


def year_word(per):
    """'2026-2027' -> '2026–27'; '2099-2100' -> '2099–2100'."""
    m = re.fullmatch(r"(\d{4})-(\d{4})", str(per or ""))
    if not m:
        return str(per or "")
    return "%s–%s" % (m.group(1), m.group(2)[2:] if m.group(2)[:2] == m.group(1)[:2] else m.group(2))


def _money(x):
    try:
        return "{:,.2f}".format(float(x))
    except (TypeError, ValueError):
        return ""


def _num(s):
    s = str(s or "").replace(",", "").replace("₹", "").strip()
    if not s:
        return None
    try:
        return round(float(s), 2)
    except ValueError:
        raise ValueError("'%s' is not an amount" % str(s)[:20])


# ------------------------------------------------------------------------------------------------ reading a receipt
def pdf_text(path):
    """The PDF's own text (no OCR), read in a separate python with a time limit (the venv's, which has pypdf; else this one's).
    '' when there is none or the reading fails."""
    import subprocess                                                # noqa: PLC0415
    src = "import sys\nfrom pypdf import PdfReader\nprint('\\n'.join((p.extract_text() or '') for p in PdfReader(sys.argv[1]).pages[:3]))\n"
    for py in ([VENV_PY] if os.path.exists(VENV_PY) else []) + [sys.executable]:
        try:
            r = subprocess.run([py, "-c", src, path], capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            continue
        if r.returncode == 0:
            return r.stdout
    return ""


def parse_receipt(text):
    """The figures a Nagar Nigam receipt prints, read only where the text plainly holds them; nothing is guessed."""
    t = str(text or "")
    out = {}
    m = re.search(r"(?<![\w])(\d{10,20}[A-Z])(?![\w])", t)
    if m:
        out["prop_no"] = m.group(1)
        a = re.search(re.escape(m.group(1)) + r"[ \t]+([^\n]+)", t)
        if a:
            addr = re.split(r"\s+\d{4}\s*-\s*\d{4}", a.group(1))[0].strip(" ,-")
            out["address"] = re.sub(r",?\s*Pin\W*$", "", addr, flags=re.I)[:80]
    for m in re.finditer(r"(?<!\d)(\d{4})\s*-\s*(\d{4})(?!\d)", t):
        if int(m.group(2)) == int(m.group(1)) + 1:
            out["period"] = "%s-%s" % (m.group(1), m.group(2))
            break
    m = re.search(r"(?<![\w])([A-Z]{2,6}TX[0-9A-Z]{8,})(?![\w])", t)
    if m:
        out["txn"] = m.group(1)
    lab = re.search(r"(?:रसीद|Receipt)[^\n0-9]{0,20}([0-9]{13,17})(?![0-9])", t, re.I)
    nums = [x for x in re.findall(r"(?<![\w.])(\d{13,17})(?![\w.])", t) if x not in out.get("prop_no", "")]
    if lab and lab.group(1) not in out.get("prop_no", ""):
        out["receipt_no"] = lab.group(1)
    elif nums:
        out["receipt_no"] = nums[0]
    m = re.search(r"(?<![\w/])(\d{1,3}/[A-Z][A-Z .]{2,40}?)\s*$", t, re.M)
    if m:
        out["ward"] = m.group(1).strip()
    m = re.search(r"\(\s*\d+(?:\.\d+)?\s*%\s*\)\s*:\s*([\d,]+\.\d{2})", t)
    if m:
        out["rebate"] = m.group(1).replace(",", "")
    for ln in t.splitlines():
        if "%" in ln and "/-" in ln:
            v = re.findall(r"([\d,]+\.\d{2})\s*/-", ln)
            if v:
                out["paid"] = v[-1].replace(",", "")
            mm = re.search(r":\s*(UPI|CASH|CHEQUE|DD|NEFT|RTGS|CARD|NET\s*BANKING|ONLINE)\b", ln, re.I)
            if mm:
                out["mode"] = mm.group(1).upper()
            break
    if "period" in out:
        m = re.search(re.escape(out["period"]).replace("\\-", r"\s*-\s*") + r"[^\n]*?([\d,]+\.\d{2})", t)
        if m:
            out["demand"] = m.group(1).replace(",", "")
    lab = re.search(r"(?:\u0924\u093f\u0925|\u0924\u093f\u0925\u093f|\u093f\u0924\u093f\u0925|Payment\s*Date|Paid\s*on)[^\n0-9]{0,12}([0-9]{2})/([0-9]{2})/([0-9]{4})", t, re.I)
    if lab:
        out["paid_on"] = "%s-%s-%s" % lab.groups()
        return out
    dates = [(m.group(0), m.start()) for m in re.finditer(r"(?<!\d)(\d{2})/(\d{2})/(\d{4})(?!\d)", t)]
    plain = [d for d, i in dates if not re.match(r"[^\n]*?\b(am|pm)\b", t[i:i + 40], re.I)]
    if plain or dates:
        dd, mo, yy = (plain or [dates[-1][0]])[-1].split("/")
        out["paid_on"] = "%s-%s-%s" % (dd, mo, yy)
    return out


def receipt_note(d):
    if not d.get("prop_no") and not d.get("paid"):
        return "this file has no text to read -- type the figures from the receipt"
    try:
        dm, rb, pd = (float(d[k]) if d.get(k) else None for k in ("demand", "rebate", "paid"))
    except ValueError:
        return "check the figures"
    if dm is not None and pd is not None and abs(dm - (rb or 0) - pd) > 0.05:
        return "the tax less the rebate is not the amount paid -- check the figures"
    missing = [w for k, w in NN_FIELDS if k in ("prop_no", "period", "paid", "paid_on") and not d.get(k)]
    return ("not read: " + ", ".join(missing)) if missing else ""


# ------------------------------------------------------------------------------------------------ the data
def props_of(db, item_id):
    try:
        return [dict(x) for x in db.execute("SELECT * FROM lic_prop WHERE item_id=? AND voided_at IS NULL ORDER BY id", (item_id,))]
    except sqlite3.Error:
        return []


def rcpts_of(db, prop_id):
    return [dict(x) for x in db.execute("SELECT * FROM lic_prop_rcpt WHERE prop_id=? AND voided_at IS NULL ORDER BY period DESC, id DESC",
                                        (prop_id,))]


def keep_receipt(db, item_id, d, file="", who=""):
    """Keep one receipt (no commit). A new property number makes the property. Returns (prop_id, rcpt_id). ValueError on a bad field."""
    pno = re.sub(r"\s+", "", str(d.get("prop_no") or "")).upper()
    if not re.fullmatch(r"[0-9A-Z/-]{4,30}", pno):
        raise ValueError("the property number is missing or not as printed")
    per = re.sub(r"\s+", "", str(d.get("period") or ""))
    m = re.fullmatch(r"(\d{4})-(\d{4})", per)
    if not m or int(m.group(2)) != int(m.group(1)) + 1:
        raise ValueError("the tax year should read like 2027-2028")
    po = to_iso(d.get("paid_on"))
    if not po:
        raise ValueError("the date paid is not a date")
    paid = _num(d.get("paid"))
    if paid is None or paid <= 0:
        raise ValueError("the amount paid is missing")
    rno = re.sub(r"\s+", "", str(d.get("receipt_no") or ""))[:40]
    if rno and db.execute("SELECT 1 FROM lic_prop_rcpt WHERE receipt_no=? AND voided_at IS NULL", (rno,)).fetchone():
        raise ValueError("this receipt is already kept")
    p = db.execute("SELECT * FROM lic_prop WHERE prop_no=? AND voided_at IS NULL", (pno,)).fetchone()
    if p is not None and p["item_id"] != item_id:
        raise ValueError("this property is kept on an older Nagar Nigam entry -- tell Claude")
    if p is None:
        cur = db.execute("INSERT INTO lic_prop(item_id, prop_no, ward, address, at, by_whom) VALUES(?,?,?,?,?,?)",
                         (item_id, pno, str(d.get("ward") or "")[:60], str(d.get("address") or "")[:80], now_s(), who))
        pid = cur.lastrowid
    else:
        pid = p["id"]
    if db.execute("SELECT 1 FROM lic_prop_rcpt WHERE prop_id=? AND period=? AND voided_at IS NULL", (pid, per)).fetchone():
        raise ValueError("a receipt for %s is already kept for this property" % per)
    cur = db.execute("INSERT INTO lic_prop_rcpt(prop_id, period, receipt_no, txn, demand, rebate, paid, mode, paid_on, file, at, by_whom) "
                     "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                     (pid, per, rno, str(d.get("txn") or "")[:40], _num(d.get("demand")), _num(d.get("rebate")), paid,
                      str(d.get("mode") or "")[:20].upper(), po, file, now_s(), who))
    return pid, cur.lastrowid


def arrears(db, prop_id, r):
    """The years before the one due that this property has not paid, counted from its latest receipt: ['2026-2027', ...]."""
    have = {x[0] for x in db.execute("SELECT period FROM lic_prop_rcpt WHERE prop_id=? AND voided_at IS NULL", (prop_id,))}
    if not have:
        return []
    y_due = int(due_period(r)[:4])
    first = min(int(x[:4]) for x in have)
    return ["%d-%d" % (y, y + 1) for y in range(first + 1, y_due) if "%d-%d" % (y, y + 1) not in have]


def all_paid(db, r):
    """True when there is at least one property and every one has its receipt for the year due and none from earlier years missing."""
    ps = props_of(db, r["id"])
    per = due_period(r)
    return bool(ps) and all(db.execute("SELECT 1 FROM lic_prop_rcpt WHERE prop_id=? AND period=? AND voided_at IS NULL",
                                       (p["id"], per)).fetchone() and not arrears(db, p["id"], r) for p in ps)


def s1285_box(db, item_id, read=None):
    r = db.execute("SELECT * FROM renewal_item WHERE id=?", (item_id,)).fetchone()
    props = props_of(db, item_id) if r is not None else []
    if r is None or not (is_nn(r) or props):
        return ""
    per = due_period(r)
    for p in props:
        p["rcpts"] = []
        p["due_paid"] = ""
        p["owed"] = [(year_word(a), dmy("%s-06-30" % a[:4])) for a in arrears(db, p["id"], r)]
        for c in rcpts_of(db, p["id"]):
            c.update(period_word=year_word(c["period"]),
                     demand_s=_money(c["demand"]), rebate_s=_money(c["rebate"]), paid_s=_money(c["paid"]), paid_on_s=dmy(c["paid_on"]))
            p["rcpts"].append(c)
            if c["period"] == per and not p["due_paid"]:
                p["due_paid"] = dmy(c["paid_on"])
    return render_template_string(S1285_BOX, r=r, props=props, owner=_role() == "owner" and not r["closed"], read=read,
                                  fields=NN_FIELDS, portal=NN_PORTAL, portal2=NN_PORTAL2, due_word=year_word(per),
                                  due_by=dmy(r["expires_on"]), overdue=r["expires_on"] < RN.today().isoformat(),
                                  owed_n=sum(1 for p in props if p["owed"]))


def s1285_item_view(**kw):
    read = kw.pop("_s1285_read", None)
    out = OLD["s1285_item"](**kw)
    try:
        body, rest = (out[0], out[1:]) if isinstance(out, tuple) else (out, None)
        if isinstance(body, str):
            i = body.find("id=s1229set")
            i = body.rfind("<form", 0, i) if i >= 0 else body.find("<div class=box><b>History</b>")
            if i >= 0:
                b = s1285_box(AR.get_db(), int(kw.get("item_id")), read)
                if b:
                    body = body[:i] + b + body[i:]
            return (body,) + rest if rest is not None else body
    except Exception as ex:                                          # noqa: BLE001
        print("S1285 item box: %s" % ex, file=sys.stderr)
    return out


def _s1285_row(db, item_id):
    if _role() != "owner":
        abort(403)
    r = _item_or_404(db, item_id, "owner")
    if r["closed"] or not (is_nn(r) or props_of(db, item_id)):
        abort(404)
    return r


def s1285_post_read(item_id):
    db = _gate()
    _s1285_row(db, item_id)
    from flask import session                                        # noqa: PLC0415
    f = ""
    try:
        f = RN._save_file(request.files.get("file"))
        if not f:
            raise ValueError("no file was chosen")
        if not NN_FILE.match(f):
            raise ValueError("a receipt is kept as a PDF or a photo (jpg, png)")
    except ValueError as ex:
        if f:
            RN._drop(f)
        return s1285_item_view(item_id=item_id, msg="Not read: %s." % ex, code=400)
    session["s1285_files"] = (list(session.get("s1285_files") or []) + [f])[-10:]
    d = parse_receipt(pdf_text(os.path.join(AR.UPLOAD_DIR, f))) if f.endswith(".pdf") else {}
    d["file"] = f
    d["note"] = receipt_note(d)
    return s1285_item_view(item_id=item_id, _s1285_read=d)


def renew_if_paid(db, r, who):
    """After a receipt (or a removal): when every property has paid the year due, move the licence on to the next 30 June.
    Returns (new id or None, a message for him or ''). Its own transaction: a refusal leaves the receipts as kept."""
    r = db.execute("SELECT * FROM renewal_item WHERE id=?", (r["id"],)).fetchone()
    if r is None or r["closed"] or not all_paid(db, r):
        return None, ""
    y = int(r["expires_on"][:4]) + 1
    try:
        nid = RN.renew_item(db, r["id"], "%d-06-30" % y, who=who, source="licences")
        event(db, r["id"], "renewed", text="every property paid for %s; next due 30-06-%d" % (due_period(r), y), who=who)
        db.commit()
    except (ValueError, sqlite3.Error) as ex:
        db.rollback()
        return None, "Receipt kept. The licence could not move on by itself (%s) -- use Renew on this page." % ex
    RN._state_quiet(db)
    return nid, ""


def s1285_post_save(item_id):
    from flask import session                                        # noqa: PLC0415
    db = _gate()
    r = _s1285_row(db, item_id)
    fm = request.form
    d = {k: (fm.get(k) or "").strip() for k, _ in NN_FIELDS}
    f = (fm.get("file") or "").strip()
    if f and (f not in (session.get("s1285_files") or []) or not NN_FILE.match(f) or not os.path.isfile(os.path.join(AR.UPLOAD_DIR, f))
              or db.execute("SELECT 1 FROM lic_prop_rcpt WHERE file=?", (f,)).fetchone()):
        f = ""
    who = _who()
    try:
        keep_receipt(db, item_id, d, f, who)
        event(db, item_id, "paper kept", text="Nagar Nigam receipt %s for %s, paid %s" % (d["period"], d["prop_no"][-6:], dmy(to_iso(d["paid_on"]))), who=who)
        db.commit()
    except (ValueError, sqlite3.Error) as ex:
        db.rollback()
        d["file"], d["note"] = f, "Not saved: %s." % (ex if isinstance(ex, ValueError) else "this receipt or year is already kept")
        return s1285_item_view(item_id=item_id, _s1285_read=d, code=400)
    session["s1285_files"] = [x for x in (session.get("s1285_files") or []) if x != f]
    nid, msg = renew_if_paid(db, r, who)
    if msg:
        return s1285_item_view(item_id=item_id, msg=msg, code=200)
    return redirect(url_for("s1229_item", item_id=nid or item_id) + "#s1285")


def s1285_post_remove(pid):
    db = _gate()
    if _role() != "owner":
        abort(403)
    p = db.execute("SELECT * FROM lic_prop WHERE id=? AND voided_at IS NULL", (pid,)).fetchone()
    if p is None:
        abort(404)
    r = _s1285_row(db, p["item_id"])
    db.execute("UPDATE lic_prop SET voided_at=? WHERE id=?", (now_s(), pid))
    event(db, r["id"], "settings", text="property %s removed from the list (its receipts kept)" % p["prop_no"][-6:], who=_who())
    db.commit()
    nid, msg = renew_if_paid(db, r, _who())
    if msg:
        return s1285_item_view(item_id=r["id"], msg=msg, code=200)
    return redirect(url_for("s1229_item", item_id=nid or r["id"]) + "#s1285")


def s1285_get_file(rid):
    from flask import send_file
    db = _gate()
    c = db.execute("SELECT c.file, i.grp FROM lic_prop_rcpt c JOIN lic_prop p ON p.id=c.prop_id JOIN renewal_item i ON i.id=p.item_id "
                   "WHERE c.id=? AND c.voided_at IS NULL", (rid,)).fetchone()
    if c is None or not c["file"]:
        abort(404)
    if c["grp"] not in RN.groups_for(_role()):
        abort(403)
    fp = os.path.join(AR.UPLOAD_DIR, c["file"])
    if not NN_FILE.match(c["file"]) or not os.path.isfile(fp):
        abort(404)
    return send_file(fp)


def s1285_renew_item(db, item_id, new_expiry, *a, **k):
    """renew_item as before; the properties go with the licence to its next period."""
    nid = OLD["s1285_renew_item"](db, item_id, new_expiry, *a, **k)
    try:
        if nid and nid != item_id:
            db.execute("UPDATE lic_prop SET item_id=? WHERE item_id=? AND voided_at IS NULL", (nid, item_id))
    except sqlite3.Error as ex:
        print("S1285 carry: %s" % ex, file=sys.stderr)
    return nid


_s1265_mount_pre1285 = _s1265_mount


def _s1265_mount(ar, gate):                                          # noqa: F811 -- S1285: S1265's, S1273's and S1279's mounts, then this
    global S1285_MOUNTED
    _s1265_mount_pre1285(ar, gate)
    if not S1279_MOUNTED or "s1285_item" in OLD:
        print("S1285 NOT mounted: S1279 did not mount", file=sys.stderr)
        return
    try:
        c = sqlite3.connect(ar.DB_PATH if hasattr(ar, "DB_PATH") else ar.app.config.get("DATABASE"), timeout=30)
        try:
            s1285_ensure(c)
        finally:
            c.close()
    except Exception as ex:                                          # noqa: BLE001
        print("S1285 ensure at mount: %s" % ex, file=sys.stderr)
    OLD["s1285_item"] = ar.app.view_functions["s1229_item"]
    ar.app.view_functions["s1229_item"] = s1285_item_view
    ar.app.add_url_rule("/licences/<int:item_id>/nn/read", "s1285_read", gate(s1285_post_read), methods=["POST"])
    ar.app.add_url_rule("/licences/<int:item_id>/nn/save", "s1285_save", gate(s1285_post_save), methods=["POST"])
    ar.app.add_url_rule("/licences/nn/receipt/<int:rid>", "s1285_file", gate(s1285_get_file))
    ar.app.add_url_rule("/licences/nn/prop/<int:pid>/remove", "s1285_remove", gate(s1285_post_remove), methods=["POST"])
    if "s1285_renew_item" not in OLD:
        OLD["s1285_renew_item"] = RN.renew_item
        RN.renew_item = s1285_renew_item
    S1285_MOUNTED = True
# =================================================================================================== S1285 end


# =================================================================================================== S1287_NN_READER_OLD_PYPDF
# Scan App S689, 13-Dec-2026: the live reader missed the property number, the year and the tax on his two December receipts -- the
#   box's pypdf is older and runs words together ('...418RRampur', 'Pincode-2430012026-2027'). parse_receipt is defined again here
#   (the later definition is the one the page calls); every other line above stays as it was. Tested on his three real receipts with
#   an old and a new pypdf (in scratch only).
S1287 = "S1287"


def parse_receipt(text):                                             # noqa: F811 -- S1287: robust to the box's older pypdf (words run together)
    """The figures a Nagar Nigam receipt prints, read only where the text plainly holds them; nothing is guessed.
    S1287: the box's pypdf runs words together ('...418RRampur', 'Pincode-2430012026-2027'), so no word boundary is assumed before a
    year or after a property number's letter."""
    t = str(text or "")
    out = {}
    m = re.search(r"(?<![0-9A-Za-z])([0-9]{12,20}[A-Z])(?![0-9a-z])(?![A-Z]{2})", t)   # '...418RRampur' yes; '...111UPI' no
    if m:
        out["prop_no"] = m.group(1)
        a = re.search(re.escape(m.group(1)) + r"[ \t]*([^\n]+)", t)
        if a:
            addr = re.split(r"\s*[0-9]{4}\s*-\s*[0-9]{4}", re.sub(r"Pin-?\s*$", "", a.group(1)))[0].strip(" ,-")
            out["address"] = re.sub(r",?\s*Pin\W*(code\W*[0-9]*)?$", "", addr, flags=re.I).strip(" ,-")[:80]
    for m in re.finditer(r"([0-9]{4})\s*-\s*([0-9]{4})(?![0-9])", t):
        if int(m.group(2)) == int(m.group(1)) + 1 and 1990 < int(m.group(1)) < 2200:
            out["period"] = "%s-%s" % (m.group(1), m.group(2))
            break
    m = re.search(r"(?<![0-9A-Za-z])([A-Z]{2,6}TX[0-9A-Z]{8,})(?![0-9A-Za-z])", t)
    if m:
        out["txn"] = m.group(1)
    lab = re.search(r"(?:रसीद|Receipt)[^\n0-9]{0,20}([0-9]{13,17})(?![0-9])", t, re.I)
    nums = [x for x in re.findall(r"(?<![0-9A-Za-z.])([0-9]{13,17})(?![0-9A-Za-z.])", t) if x not in out.get("prop_no", "")]
    if lab and lab.group(1) not in out.get("prop_no", ""):
        out["receipt_no"] = lab.group(1)
    elif nums:
        out["receipt_no"] = nums[0]
    m = re.search(r"(?<![0-9/])([0-9]{1,3}/[A-Z][A-Z .]{2,40}?)\s*$", t, re.M)
    if m:
        out["ward"] = m.group(1).strip()
    m = re.search(r"\(\s*[0-9]+(?:\.[0-9]+)?\s*%\s*\)\s*:\s*([0-9,]+\.[0-9]{2})", t)
    if m:
        out["rebate"] = m.group(1).replace(",", "")
    for ln in t.splitlines():
        if "%" in ln and "/-" in ln:
            v = re.findall(r"([0-9,]+\.[0-9]{2})\s*/-", ln)
            if v:
                out["paid"] = v[-1].replace(",", "")
            mm = re.search(r":\s*(UPI|CASH|CHEQUE|DD|NEFT|RTGS|CARD|NET\s*BANKING|ONLINE)\b", ln, re.I)
            if mm:
                out["mode"] = mm.group(1).upper()
            break
    if "period" in out:
        y1, y2 = out["period"].split("-")
        m = re.search(y1 + r"\s*-\s*" + y2 + r"[^\n]*?([0-9,]+\.[0-9]{2})", t)
        if m:
            out["demand"] = m.group(1).replace(",", "")
    lab = re.search(r"(?:तिथ|ितिथ|Payment\s*Date|Paid\s*on)[^\n0-9]{0,12}([0-9]{1,2})/([0-9]{1,2})/([0-9]{4})", t, re.I)
    if lab:
        out["paid_on"] = "%02d-%02d-%s" % (int(lab.group(1)), int(lab.group(2)), lab.group(3))
        return out
    dates = [(m.group(0), m.start()) for m in re.finditer(r"(?<![0-9])([0-9]{1,2})/([0-9]{1,2})/([0-9]{4})(?![0-9])", t)]
    plain = [d for d, i in dates if not re.match(r"[^\n]*?\b(am|pm)\b", t[i:i + 40], re.I)]
    if plain or dates:
        dd, mo, yy = (plain or [dates[-1][0]])[-1].split("/")
        out["paid_on"] = "%02d-%02d-%s" % (int(dd), int(mo), yy)
    return out
# =================================================================================================== S1287 end


# =================================================================================================== S1292_WA_SWITCH_WORDS
# Scan App S689, 13-Dec-2026, his 23:04 ('do 2 now'): the Switches card describes renewal_wa.on as S1262 left it ('Insurance WhatsApp
#   to Namit' -- scooty and bike only), but since S1279 the same switch also sends the indemnity WhatsApps (Dr Bhawna's to Namit, his
#   own to Rajesh (HICL), S1290). The words are set again after every other mount, before the first request (renewals_one's own
#   register at its init would otherwise put the old words back). Nothing else changes; the switch's state is untouched.
S1292 = "S1292"
S1292_DONE = {"n": 0}
S1292_LABEL = "Insurance WhatsApp to the agents"
S1292_WHAT = ("From the reception phone, before the expiry: scooty, bike and Dr Bhawna's indemnity to Namit (Variety Stationers), "
              "1 month and 7 days before; your indemnity to Rajesh (HICL), 1 month before. Cars stay on the Renewals list.")


def s1292_words():
    """Put the switch's words on the card (idempotent: switches.register updates by key). Never raises."""
    try:
        import switches as _sw1292                                   # noqa: PLC0415
        _sw1292.register(getattr(RN, "WA_KEY_S1262", "renewal_wa.on"), S1292_LABEL, "Machines, vehicles & repairs", S1292_WHAT, "off")
        S1292_DONE["n"] += 1
        return True
    except Exception as ex:                                          # noqa: BLE001
        print("S1292 switch words: %s" % ex, file=sys.stderr)
        return False


def _s1292_before():
    if S1292_DONE["n"] < 2:                                          # once at mount, once more before the first request
        s1292_words()


_s1265_mount_pre1292 = _s1265_mount


def _s1265_mount(ar, gate):                                          # noqa: F811 -- S1292: every earlier mount, then the words
    _s1265_mount_pre1292(ar, gate)
    if "s1292" in OLD:
        return
    OLD["s1292"] = True
    s1292_words()
    try:
        ar.app.before_request(_s1292_before)
    except Exception as ex:                                          # noqa: BLE001
        print("S1292 before_request: %s" % ex, file=sys.stderr)
# =================================================================================================== S1292 end


# =================================================================================================== S1296_NN_ENAGARSEWA_RECEIPT
# Scan App S696, 14-Dec-2026: he paid the third property on e-NagarSewa (the Nagar Nigam's own portal showed a lapsed certificate)
#   and its receipt would not save. The e-NagarSewa receipt prints no tax year, a dd-mm-yyyy date and 'Fees(Rs.)'; the reader left the
#   year empty and the save refuses a year typed '2026-27'. This block (nothing above it changes):
#   (1) parse_receipt reads the e-NagarSewa layout too -- property ID, transaction date, fees, its reference number and transaction
#       number; the year from the reference (PT + the city's 3 digits + '2627' = 2026-27); never the owner's name or mobile;
#   (2) on the reading, a year still empty is filled with that property's oldest unpaid year, and the note says so;
#   (3) the save takes '2026-27', '2026–27' or '2026/27' as 2026-2027;
#   (4) e-NagarSewa's HOME page is the first button (its login page refuses a direct link: 'Invalid Referrer'), with the login steps;
#       the Nagar Nigam's own portal stays as the second link;
#   (5) a receipt with no tax or rebate printed shows what was paid, without empty 'tax ₹ · rebate ₹'.
S1296 = "S1296"
NN_PORTAL = ("https://e-nagarsewaup.gov.in/", "Pay on e-NagarSewa")
NN_PORTAL2 = ("https://ptms-citizen.nagarnigambareilly.com/", "the Nagar Nigam's own portal")
S1296_HELP_OLD = '<div class=m style="margin:0 0 8px">On the portal, search by the property number (below).</div>'
S1296_HELP = ('<div class=m style="margin:0 0 8px">e-NagarSewa: the home page · <b>Citizen Login</b> · <b>Proceed to Citizen Login</b> · '
              'sign in with your mobile and password (the first time: <b>Register</b> — Nagar Nigam, Bareilly) · '
              '<b>View Your Property Bill &amp; Pay Online</b> · the property number (below). After paying, download the receipt and '
              'add it here with <b>+ Add a receipt</b>.</div>')
S1296_LINE_OLD = "{{c.period_word}} · tax ₹{{c.demand_s}} · rebate ₹{{c.rebate_s}} · paid"
S1296_LINE = ("{{c.period_word}}{% if c.demand_s %} · tax ₹{{c.demand_s}}{% endif %}{% if c.rebate_s %} · rebate ₹{{c.rebate_s}}{% endif %}"
              " · paid")
S1296_BOX_OK = S1285_BOX.count(S1296_HELP_OLD) == 1 and S1285_BOX.count(S1296_LINE_OLD) == 1
if S1296_BOX_OK:
    S1285_BOX = S1285_BOX.replace(S1296_HELP_OLD, S1296_HELP).replace(S1296_LINE_OLD, S1296_LINE)
else:
    print("S1296: the properties box is not as S1285 left it -- its words not changed", file=sys.stderr)


def _lab(s):
    """A printed label, matched with any spacing inside it (the box's older pypdf splits words: 'Pr operty', 'Bar eilly')."""
    return r"\s*".join(re.escape(ch) for ch in s.replace(" ", ""))


def is_enagarsewa(t):
    return bool(re.search(_lab("NagarSewa"), t, re.I) and re.search(_lab("Property ID"), t, re.I))


def parse_enagarsewa(t):
    """The figures an e-NagarSewa receipt prints; nothing guessed. The owner's name and the mobile number are never read."""
    out = {"mode": "ONLINE", "portal": "e-NagarSewa"}
    m = re.search(_lab("Property ID") + r"\.?\s*\[?\s*([0-9]{12,20}[A-Z])(?![0-9a-z])(?![A-Z]{2})", t)
    if m:
        out["prop_no"] = m.group(1)
    m = re.search(_lab("Transaction Date") + r"\s*:?\s*([0-9]{1,2})[-/.]([0-9]{1,2})[-/.]([0-9]{4})", t, re.I)
    if m:
        out["paid_on"] = "%02d-%02d-%s" % (int(m.group(1)), int(m.group(2)), m.group(3))
    m = re.search(_lab("Fees") + r"\s*\(\s*" + _lab("Rs") + r"\.?\s*\)\s*:?\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)(?![0-9.])(?!\s+[0-9])", t, re.I)
    if m:
        out["paid"] = "%.2f" % float(m.group(1).replace(",", ""))
    m = re.search(_lab("NagarSewa Ref No") + r"\.?\s*:?\s*([A-Z]{1,4}[0-9]{4,}[A-Z]?[0-9]*)", t, re.I)
    if m:
        out["receipt_no"] = m.group(1)[:40]
        y = re.fullmatch(r"PT[0-9]{3}([0-9]{2})([0-9]{2})[A-Z][0-9]*", m.group(1))
        if y and int(y.group(2)) == (int(y.group(1)) + 1) % 100:
            out["period"] = "20%s-%d" % (y.group(1), 2000 + int(y.group(1)) + 1)
    m = re.search(_lab("Transaction Number") + r"\s*:?\s*([A-Z0-9]{6,30}?)(?=\s|" + _lab("Property") + r"|$)", t)
    if m:
        out["txn"] = m.group(1)
    m = re.search(_lab("Address") + r"\s*:?\s*([^\n]+?)\s*(?:" + _lab("Pincode") + r"|\n|$)", t)
    if m:
        out["address"] = re.sub(r"\s+", " ", m.group(1)).strip(" ,-")[:80]
    return out


_parse_receipt_pre1296 = parse_receipt


def parse_receipt(text):                                             # noqa: F811 -- S1296: the e-NagarSewa receipt too
    t = str(text or "")
    return parse_enagarsewa(t) if is_enagarsewa(t) else _parse_receipt_pre1296(t)


_receipt_note_pre1296 = receipt_note


def receipt_note(d):                                                 # noqa: F811 -- S1296: say which portal's receipt, and where the year came from
    n = _receipt_note_pre1296(d)
    if d.get("portal") != "e-NagarSewa":
        return n
    w = "an e-NagarSewa receipt: no tax or rebate printed" + ("; the year read from its reference number -- check it" if d.get("period") else "")
    return w + ((" -- " + n) if n else "")


def norm_period(s):
    """'2026-27', '2026–27', '2026/27', '2026 - 2027' -> '2026-2027'; anything else is returned as typed (the save then refuses it)."""
    t = re.sub(r"\s+", "", str(s or "")).replace("–", "-").replace("—", "-").replace("/", "-")
    m = re.fullmatch(r"([0-9]{4})-([0-9]{2}|[0-9]{4})", t)
    if not m:
        return t
    y1, e = int(m.group(1)), m.group(2)
    if len(e) == 2:
        if int(e) != (y1 + 1) % 100:
            return t
        return "%d-%d" % (y1, y1 + 1)
    return "%d-%s" % (y1, e)


def oldest_unpaid(db, item_id, prop_no):
    """The property's oldest year not yet kept (an earlier year owed first, else the year due); '' for a property not on this page."""
    r = db.execute("SELECT * FROM renewal_item WHERE id=?", (item_id,)).fetchone()
    p = db.execute("SELECT * FROM lic_prop WHERE prop_no=? AND item_id=? AND voided_at IS NULL",
                   (re.sub(r"\s+", "", str(prop_no or "")).upper(), item_id)).fetchone()
    if r is None or p is None:
        return ""
    have = {x[0] for x in db.execute("SELECT period FROM lic_prop_rcpt WHERE prop_id=? AND voided_at IS NULL", (p["id"],))}
    for per in arrears(db, p["id"], r) + [due_period(r)]:
        if per not in have:
            return per
    return ""


_keep_receipt_pre1296 = keep_receipt


def keep_receipt(db, item_id, d, file="", who=""):                   # noqa: F811 -- S1296: '2026-27' is 2026-2027
    d["period"] = norm_period(d.get("period"))
    return _keep_receipt_pre1296(db, item_id, d, file, who)


_s1285_box_pre1296 = s1285_box


def s1285_box(db, item_id, read=None):                               # noqa: F811 -- S1296: an empty year filled with the oldest unpaid one
    if read and not str(read.get("period") or "").strip() and read.get("prop_no"):
        try:
            per = oldest_unpaid(db, item_id, read.get("prop_no"))
        except sqlite3.Error:
            per = ""
        if per:
            read = dict(read, period=per)
            w = "the year is not printed: filled with this property's oldest unpaid year, %s -- check" % year_word(per)
            n = re.sub(r"(^|; | -- )not read: Tax year \(e\.g\. 2027-2028\)$", "", str(read.get("note") or ""))
            n = re.sub(r"Tax year \(e\.g\. 2027-2028\), |, Tax year \(e\.g\. 2027-2028\)", "", n)
            read["note"] = w + ((" -- " + n) if n else "")
    elif read and read.get("portal") == "e-NagarSewa" and read.get("prop_no") and read.get("period"):
        try:
            per = oldest_unpaid(db, item_id, read.get("prop_no"))
        except sqlite3.Error:
            per = ""
        if per and per != norm_period(read.get("period")):
            read = dict(read, note="the reference says %s, but this property's oldest unpaid year is %s -- check which year was paid; %s"
                        % (year_word(norm_period(read.get("period"))), year_word(per), read.get("note") or ""))
    return _s1285_box_pre1296(db, item_id, read)
# =================================================================================================== S1296 end
