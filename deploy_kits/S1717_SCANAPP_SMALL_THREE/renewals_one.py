#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""renewals_one.py -- S890_RENEWALS_ONE_LIST (D1017, 18-Nov-2026): every renewal on ONE list on the server.

Lives in /root/assetapp beside asset_register.py and is mounted from its foot by a guarded block (the S571 pattern): absent or
broken, the scan app runs exactly as before. Tables in the scan app's own assets.db (renewal_item, renewal_mail, renewal_nag).

What it gives the /renewals page (jinja globals, each wrapped so an error draws nothing, never a broken page):
  s890_top(show_all)    -- "Found in your mail" (only when there is something) + "Licences, documents and subscriptions"
  s890_staff(show_all)  -- "Staff documents" (the expiries rows of entity 'staff', which never reached the page before: F-1493)
Doors (all under the scan app, so /scanapp/renewals/one/... on the box):
  POST /renewals/one/add            the owner (any group) or a manager (Clinic / NK Pathology / Civic only)
  POST /renewals/one/renewed/<id>   Mark renewed: the old row closed (history kept), a new row opened with the new date
  POST /renewals/one/mail/<id>/<a>  a = apply | add | ignore -- the one tap that changes a date from a mail
  GET  /renewals/one/api/count      {"ok":true,"n":due-or-overdue}  for the home tile's red count (soft: not signed in -> n null)
  GET  /renewals/one/api/due        TOKEN: today's due list + the mail's subject and text (the Janitor sends it at 08:42)
  POST /renewals/one/api/due/sent   TOKEN: the Janitor says it sent -> the cadence remembers today
  POST /renewals/one/api/mail       TOKEN: the Janitor's feeder posts a renewal-type mail (sender, subject, date, excerpt ...)
  POST /renewals/one/api/seed       TOKEN: the one-time seed from the Janitor's typed lists; refused once seeded rows exist
The token: the environment's FINANCE_RENEWALS_TOKEN, else the file beside this module named by TOKEN_FILE (0600, written by the
installer from the finance service's own setting). No token anywhere -> every token door answers 503 (fail closed, F-84).
Numbers: any run of 5+ digits (and a vehicle registration) is cut to its last 4 BEFORE storing -- in names, notes, mail excerpts.
The health page's Renewals row keeps reading /root/finance/renewals_state.json: this module now writes that file from the one
list (at every change, at every due-list read, and by the installer's cron) -- finance_app.py is not touched.
Lead times (his rulings, D689 / D713 / S487): passport 365 days; vehicle insurance 30; PUC 7; RC 45; arms licence 45; else 45.
Cadence of the mail (as Renewal_Nag v4): inside 7 days daily; inside 21 every 3 days; inside the lead time weekly; a passport
between 365 and 45 days once a month; overdue kept 45 days past the expiry.

CLI (the installer and the walk):  --ensure <assets.db> | --state <assets.db> [<state.json>] | --selfcheck
"""
import datetime
import hmac
import json
import os
import re
import sqlite3
import sys

VERSION = "S890"
FOLDED = "S1717"              # S1717 (c2g): every name below bound once; behaviour unchanged
AR = None                       # the asset app's module, handed in by init()
MOUNTED = False
TODAY = None                    # the walk sets a made-up day here (an ISO string)
TOKEN_FILE = "renewals_one.token"
STATE_FILE = os.environ.get("FINANCE_RENEWALS_STATE", "/root/finance/renewals_state.json")
GROUPS = ("Clinic", "NK Pathology", "Personal", "Vehicle", "Civic")
OWNER_ONLY = {"Personal", "Vehicle"}
EVERY = ((12, "1 year"), (6, "6 months"), (24, "2 years"), (60, "5 years"), (120, "10 years"), (180, "15 years"), (240, "20 years"), (0, "Once"))
DEFAULT_REMIND, PASSPORT_REMIND, VEH_INS_REMIND, PUC_REMIND, RC_REMIND = 45, 365, 30, 7, 45
URGENT_DAYS, CLOSE_DAYS, EVERY_DAYS, WEEKLY_DAYS, PASSPORT_EARLY_EVERY, OVERDUE_KEEP = 7, 21, 3, 7, 30, 45
STATE_WINDOW, STATE_KEEP = 50, 45             # what the health row's file carries (as the Janitor's push did)
PAGE_QUIET_DAYS = 60                          # the page without "show all": items inside their lead time or 60 days
EXCERPT_MAX, ATTACH_MAX, SUBJECT_MAX, WHAT_MAX, NOTE_MAX = 1500, 400, 200, 120, 300
MAIL_WORDS = ("renew", "policy", "licence", "license", "subscription", "domain", "valid till", "valid upto", "valid up to",
              "expiry", "expires", "expiring", "due date", "registration", "insurance", "premium", "membership")

DDL = (
    """CREATE TABLE IF NOT EXISTS renewal_item(
         id INTEGER PRIMARY KEY, what TEXT NOT NULL, grp TEXT NOT NULL, expires_on TEXT NOT NULL,
         remind_days INTEGER NOT NULL DEFAULT 45, every_months INTEGER NOT NULL DEFAULT 12,
         note TEXT NOT NULL DEFAULT '', last4 TEXT NOT NULL DEFAULT '', source TEXT NOT NULL DEFAULT 'typed',
         closed INTEGER NOT NULL DEFAULT 0, closed_at TEXT, renewed_on TEXT, replaced_by INTEGER,
         created_at TEXT NOT NULL DEFAULT (datetime('now')), created_by TEXT NOT NULL DEFAULT '')""",
    """CREATE TABLE IF NOT EXISTS renewal_mail(
         id INTEGER PRIMARY KEY, mail_key TEXT NOT NULL UNIQUE, received_at TEXT NOT NULL DEFAULT '', sender TEXT NOT NULL DEFAULT '',
         subject TEXT NOT NULL DEFAULT '', excerpt TEXT NOT NULL DEFAULT '', attachments TEXT NOT NULL DEFAULT '',
         link TEXT NOT NULL DEFAULT '', date_found TEXT, words TEXT NOT NULL DEFAULT '', item_id INTEGER, score INTEGER NOT NULL DEFAULT 0,
         status TEXT NOT NULL DEFAULT 'open', decided_at TEXT, decided_by TEXT NOT NULL DEFAULT '',
         posted_at TEXT NOT NULL DEFAULT (datetime('now')))""",
    """CREATE TABLE IF NOT EXISTS renewal_nag(item_id INTEGER PRIMARY KEY, last_nag_on TEXT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS renewal_item_open ON renewal_item(closed, expires_on)",
    # S1130: each Done on a row, and a paper kept with a row (a file of its own, or a scanned paper's id + created_at)
    """CREATE TABLE IF NOT EXISTS renewal_done(
         id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, how TEXT NOT NULL, new_item_id INTEGER, new_expiry TEXT, paid REAL,
         paper_wanted INTEGER NOT NULL DEFAULT 1, by_whom TEXT NOT NULL DEFAULT '', at TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS renewal_paper(
         id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, file TEXT NOT NULL DEFAULT '', bill_id INTEGER,
         bill_created_at TEXT NOT NULL DEFAULT '', added_by TEXT NOT NULL DEFAULT '', added_at TEXT NOT NULL,
         voided_at TEXT NOT NULL DEFAULT '')""",
    "CREATE INDEX IF NOT EXISTS renewal_paper_item ON renewal_paper(item_id, voided_at)",
    # was S1140 (the desk's renewal offer, below): "Not this" kept per paper
    """CREATE TABLE IF NOT EXISTS renewal_desk_no(
         id INTEGER PRIMARY KEY, bill_id INTEGER NOT NULL, bill_created_at TEXT NOT NULL DEFAULT '', item_id INTEGER NOT NULL,
         by_whom TEXT NOT NULL DEFAULT '', at TEXT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS renewal_desk_no_bill ON renewal_desk_no(bill_id)",
    # was S1142 (Add the paper, below): each corrected date kept
    """CREATE TABLE IF NOT EXISTS renewal_fix(
         id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, old_expiry TEXT NOT NULL, new_expiry TEXT NOT NULL,
         by_whom TEXT NOT NULL DEFAULT '', at TEXT NOT NULL)""",
)
TABLES = ("renewal_item", "renewal_mail", "renewal_nag", "renewal_done", "renewal_paper",
          "renewal_desk_no",                                         # was S1140
          "renewal_fix")                                             # was S1142

_DIGITS = re.compile(r"\d{5,}")
_GROUPED = re.compile(r"\b\d{4}(?:[ -]\d{4}){2,}\b")                         # a number printed in blocks of four (Aadhaar, a card); never a date
_REG = re.compile(r"\b([A-Z]{2})[ -]?(\d{1,2})[ -]?([A-Z]{1,3})[ -]?(\d{4})\b")
_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_MONTHS = {m: i + 1 for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"))}
_DATE_WORDS = re.compile(r"(\d{1,2})[-/. ]([A-Za-z]{3,9}|\d{1,2})[-/. ](\d{4})")
_DATE_ISO = re.compile(r"(\d{4})-(\d{2})-(\d{2})")


# ------------------------------------------------------------------------------------------------------------- small helpers
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))        # his time zone; the service runs in UTC


def now_ist():
    return datetime.datetime.now(IST).replace(tzinfo=None)


def today():
    if TODAY:
        return datetime.date.fromisoformat(TODAY)
    return now_ist().date()


def now_s():
    return now_ist().strftime("%Y-%m-%d %H:%M:%S")


def mask(s):
    """Any run of 5+ digits -> '…' + its last 4; a vehicle registration (UP25AB1234) -> '…1234'. Idempotent."""
    s = str(s or "")
    s = _REG.sub(lambda m: "…" + m.group(4), s)
    s = _GROUPED.sub(lambda m: "…" + re.sub(r"\D", "", m.group(0))[-4:], s)
    return _DIGITS.sub(lambda m: "…" + m.group(0)[-4:], s)


def last4(s):
    d = re.sub(r"\D", "", str(s or ""))
    return d[-4:] if d else ""


def iso_ok(s):
    try:
        return bool(_ISO.match(str(s or ""))) and datetime.date.fromisoformat(s) is not None
    except ValueError:
        return False


def add_months(d, months):
    m = d.month - 1 + months
    y, m = d.year + m // 12, m % 12 + 1
    last = [31, 29 if (y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
    return datetime.date(y, m, min(d.day, last))


def dates_in(text):
    """Every date written in a text, as ISO, in order of appearance (dd-Mon-yyyy, dd/mm/yyyy, yyyy-mm-dd)."""
    out = []
    for m in _DATE_ISO.finditer(text or ""):
        try:
            out.append(datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat())
        except ValueError:
            pass
    for m in _DATE_WORDS.finditer(text or ""):
        mon = int(m.group(2)) if m.group(2).isdigit() else _MONTHS.get(m.group(2)[:3].lower())
        if not mon:
            continue
        try:
            out.append(datetime.date(int(m.group(3)), mon, int(m.group(1))).isoformat())
        except ValueError:
            pass
    seen, res = set(), []
    for d in out:
        if d not in seen:
            seen.add(d)
            res.append(d)
    return res


def remind_for(what, grp, note=""):
    """His lead times: a passport 365; vehicle insurance 30; PUC 7; RC 45; everything else (the arms licence too) 45."""
    t = ("%s %s" % (what, note)).lower()
    if "passport" in t:
        return PASSPORT_REMIND
    if grp == "Vehicle" or re.search(r"\b(vento|carnival|kia|tvs|honda|aviator|car|scooter|bike|vehicle)\b", t):
        if re.search(r"\bpuc\b|pollution", t):
            return PUC_REMIND
        if re.search(r"\brc\b|registration", t):
            return RC_REMIND
        if "insurance" in t or "policy" in t:
            return VEH_INS_REMIND
    return DEFAULT_REMIND


def every_word(months):
    return dict(EVERY).get(int(months or 0), "%d month%s" % (int(months or 0), "" if int(months or 0) == 1 else "s"))     # F-2106(b), S1717: "1 month"


def dmy(iso):
    try:
        if AR is not None and hasattr(AR, "_s559_dmy"):
            return AR._s559_dmy(iso)
        return datetime.date.fromisoformat(str(iso)[:10]).strftime("%d-%m-%Y")
    except Exception:                                                # noqa: BLE001
        return str(iso or "")


def esc(s):
    return (str(s if s is not None else "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


# ------------------------------------------------------------------------------------------------------------- the data
def ensure(db):
    for ddl in DDL:
        db.execute(ddl)
    db.commit()
    return TABLES


def ensure_path(path):
    db = sqlite3.connect(path, timeout=20)
    try:
        ensure(db)
        n = db.execute("SELECT COUNT(*) FROM renewal_item WHERE closed=0").fetchone()[0]
    finally:
        db.close()
    return TABLES, n


def ensure_at_mount(path):
    try:
        ensure_path(path)
    except sqlite3.Error as ex:
        print("renewals_one: tables not ensured: %s" % ex, file=sys.stderr)


def _role():
    try:
        from flask import g
        return g.user["role"] or ""
    except Exception:                                                # noqa: BLE001
        return ""


def _who():
    try:
        from flask import g
        return str(g.user["display_name"] or g.user["username"] or "")[:60]
    except Exception:                                                # noqa: BLE001
        return ""


def groups_for(role):
    return list(GROUPS) if role == "owner" else [g for g in GROUPS if g not in OWNER_ONLY]


def may_edit(role, grp):
    return role == "owner" or (role == "manager" and grp not in OWNER_ONLY)


def days_left(iso, on=None):
    return (datetime.date.fromisoformat(iso) - (on or today())).days


def state_of(days, remind):
    if days < 0:
        return "red"
    if days <= remind:
        return "amber"
    return ""


def open_items(db, role="owner"):
    gs = groups_for(role)
    q = "SELECT * FROM renewal_item WHERE closed=0 AND grp IN (%s) ORDER BY expires_on, what" % ",".join("?" * len(gs))
    return db.execute(q, gs).fetchall()


def add_item(db, what, grp, expires_on, remind_days=None, every_months=12, note="", number="", source="typed", who=""):
    what = mask(str(what or "").strip())[:WHAT_MAX]
    note = mask(str(note or "").strip())[:NOTE_MAX]
    if not what:
        raise ValueError("what is empty")
    if grp not in GROUPS:
        raise ValueError("unknown group")
    if not iso_ok(expires_on):
        raise ValueError("expires_on is not a date")
    try:
        every_months = int(every_months or 0)
    except (TypeError, ValueError):
        every_months = 12
    rd = int(remind_days) if remind_days not in (None, "", 0, "0") else remind_for(what, grp, note)
    l4 = last4(number)
    cur = db.execute("INSERT INTO renewal_item(what,grp,expires_on,remind_days,every_months,note,last4,source,created_by) "
                     "VALUES(?,?,?,?,?,?,?,?,?)", (what, grp, expires_on, rd, every_months, note, l4, source, who))
    return cur.lastrowid


def renew_item(db, item_id, new_expiry, who="", new_last4=None, source="typed", renewed_on=None):
    """Mark renewed: the old row is CLOSED (history), a new row opens with the new date. Returns the new id."""
    r = db.execute("SELECT * FROM renewal_item WHERE id=? AND closed=0", (item_id,)).fetchone()
    if r is None:
        raise ValueError("no such open item")
    if not iso_ok(new_expiry):
        raise ValueError("new expiry is not a date")
    if new_expiry < today().isoformat():
        raise ValueError("the new date is in the past")
    l4 = last4(new_last4) if new_last4 else r["last4"]
    cur = db.execute("UPDATE renewal_item SET closed=1, closed_at=?, renewed_on=? WHERE id=? AND closed=0",
                     (now_s(), renewed_on or today().isoformat(), item_id))
    if cur.rowcount != 1:
        raise ValueError("already renewed")                          # a second tap in flight: the first one won
    cur = db.execute("INSERT INTO renewal_item(what,grp,expires_on,remind_days,every_months,note,last4,source,created_by) "
                     "VALUES(?,?,?,?,?,?,?,?,?)",
                     (r["what"], r["grp"], new_expiry, r["remind_days"], r["every_months"], r["note"], l4, source, who))
    nid = cur.lastrowid
    db.execute("UPDATE renewal_item SET replaced_by=? WHERE id=?", (nid, item_id))
    db.execute("DELETE FROM renewal_nag WHERE item_id=?", (item_id,))
    return nid


def next_expiry(r, date_found=None):
    """The date Apply pre-fills: the date read in the mail when it is later than today's expiry, else one cycle on."""
    if date_found and iso_ok(date_found) and date_found > r["expires_on"]:
        return date_found
    if not int(r["every_months"] or 0):
        return r["expires_on"]                                       # 'Once': nothing to pre-fill
    d = datetime.date.fromisoformat(r["expires_on"])
    return add_months(d, int(r["every_months"])).isoformat()


# ------------------------------------------------------------------------------------------------------------- the due list
def due_rows(db, on=None):
    """[(row, days)] of every open item inside its lead time or up to OVERDUE_KEEP days past -- the 08:42 mail's list."""
    on = on or today()
    out = []
    for r in db.execute("SELECT * FROM renewal_item WHERE closed=0 ORDER BY expires_on, what"):
        d = days_left(r["expires_on"], on)
        if d <= int(r["remind_days"]) and d >= -OVERDUE_KEEP:
            out.append((r, d))
    out.sort(key=lambda x: (x[1], x[0]["what"]))
    return out


def gap_for(days, remind):
    if days <= URGENT_DAYS:
        return 1
    if days <= CLOSE_DAYS:
        return EVERY_DAYS
    if days <= DEFAULT_REMIND:
        return WEEKLY_DAYS
    return PASSPORT_EARLY_EVERY if remind > DEFAULT_REMIND else WEEKLY_DAYS


def due_list(db, on=None):
    """The due list with the cadence applied: each item says whether the mail should carry it TODAY."""
    on = on or today()
    nags = {r["item_id"]: r["last_nag_on"] for r in db.execute("SELECT * FROM renewal_nag")}
    items, nag_now = [], False
    for r, d in due_rows(db, on):
        gap = gap_for(d, int(r["remind_days"]))
        last = nags.get(r["id"])
        since = (on - datetime.date.fromisoformat(last)).days if last else 999
        nag = since >= gap
        nag_now = nag_now or nag
        items.append({"id": r["id"], "what": r["what"], "group": r["grp"], "expires_on": r["expires_on"], "days": d,
                      "remind_days": int(r["remind_days"]), "last4": r["last4"], "note": r["note"], "nag_today": nag})
    return items, nag_now


def mail_text(items, on=None):
    on = on or today()
    if not items:
        return "", ""
    lines = []
    for x in items:
        d = x["days"]
        when = ("OVERDUE — expired %d day(s) ago (%s)" % (-d, dmy(x["expires_on"])) if d < 0
                else "EXPIRES TODAY (%s)" % dmy(x["expires_on"]) if d == 0
                else "expires in %d day(s) (%s)" % (d, dmy(x["expires_on"])))
        lines.append("• %s — %s%s%s" % (when, x["what"], (" · …%s" % x["last4"]) if x["last4"] else "",
                                                  ("\n    " + x["note"]) if x["note"] else ""))
    worst = items[0]
    subject = ("OVERDUE RENEWAL: " if worst["days"] < 0 else "RENEWAL DUE: ") + worst["what"][:60] + \
              (" (+%d more)" % (len(items) - 1) if len(items) > 1 else "")
    text = ("Today's renewals, from the clinic server's one list (%s):\n\n%s\n\n"
            "Renewed? Open the Renewals page and tap Done ✓ on the row -- that is what silences this.\n"
            "https://followup.dr-manoj.in/scanapp/renewals\n— Renewal nag (Inbox Janitor, S890)" % (dmy(on.isoformat()), "\n".join(lines)))
    return subject, text


def mark_sent(db, ids, on=None):
    on = (on or today()).isoformat()
    n = 0
    for i in ids:
        try:
            i = int(i)
        except (TypeError, ValueError):
            continue
        db.execute("INSERT OR REPLACE INTO renewal_nag(item_id,last_nag_on) VALUES(?,?)", (i, on))
        n += 1
    db.commit()
    return n


def count_due(db, role="owner", on=None):
    on = on or today()
    n = 0
    for r in open_items(db, role):
        if days_left(r["expires_on"], on) <= int(r["remind_days"]):
            n += 1
    return n


# ------------------------------------------------------------------------------------------------------------- the health file
def state_items(db, on=None):
    on = on or today()
    out = []
    for r in db.execute("SELECT * FROM renewal_item WHERE closed=0 ORDER BY expires_on, what"):
        d = days_left(r["expires_on"], on)
        if d <= STATE_WINDOW and d >= -STATE_KEEP:
            alert = (datetime.date.fromisoformat(r["expires_on"]) - datetime.timedelta(days=int(r["remind_days"]))).isoformat()
            out.append({"vendor": r["what"][:120], "dateISO": alert, "expiryISO": r["expires_on"], "note": ""})
    return out


def write_state(db, path=None, on=None):
    """The file the finance health page reads (its push door wrote it until now). Written atomically; a missing folder = nothing."""
    path = path or STATE_FILE
    if not os.path.isdir(os.path.dirname(path) or "."):
        return False
    if not db.execute("SELECT 1 FROM renewal_item WHERE closed=0 LIMIT 1").fetchone():
        return False                                                 # before the seed the Janitor's own push file stands
    state = {"received_at": now_ist().isoformat(timespec="seconds"), "window_days": DEFAULT_REMIND,
             "items": state_items(db, on), "source": "renewals_one %s" % VERSION}
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False)
    os.replace(tmp, path)
    return True


def _state_quiet(db):
    try:
        write_state(db)
    except Exception as ex:                                          # noqa: BLE001
        print("renewals_one: state file not written: %s" % ex, file=sys.stderr)


# ------------------------------------------------------------------------------------------------------------- mail intake
def match_item(db, subject, excerpt, sender=""):
    """The open item a mail seems to speak of: its last 4 in the text (strong), its name's words (weak). (item_id, score) or (None, 0)."""
    text = ("%s %s %s" % (subject, excerpt, sender)).lower()
    digits = set(re.findall(r"\d{4}", text))
    best, best_s = None, 0
    for r in db.execute("SELECT * FROM renewal_item WHERE closed=0"):
        s = 0
        if r["last4"] and r["last4"] in digits:
            s += 5
        for w in re.findall(r"[a-z][a-z0-9.\-]{2,}", r["what"].lower()):
            if w in ("renewal", "insurance", "licence", "license", "the", "and", "for", "annual", "membership", "x2"):
                continue
            if w in text:
                s += 2 if len(w) > 5 else 1
        if s > best_s:
            best, best_s = r["id"], s
    return (best, best_s) if best_s >= 2 else (None, best_s)


def intake_mail(db, p):
    """One renewal-type mail from the feeder. Stored once (mail_key); numbers cut; a match proposed, never applied. Returns the row id or None."""
    key = str(p.get("mail_key") or p.get("id") or "").strip()[:120]
    if not key:
        raise ValueError("mail_key missing")
    if db.execute("SELECT 1 FROM renewal_mail WHERE mail_key=?", (key,)).fetchone():
        return None
    subject = mask(str(p.get("subject") or ""))[:SUBJECT_MAX]
    excerpt = mask(str(p.get("excerpt") or p.get("body") or ""))[:EXCERPT_MAX]
    sender = mask(str(p.get("sender") or p.get("from") or ""))[:160]
    att = p.get("attachments") or []
    if isinstance(att, str):
        att = [att]
    att = json.dumps([mask(str(a))[:80] for a in att][:10], ensure_ascii=False)[:ATTACH_MAX]
    link = str(p.get("link") or "")[:300]
    if link and not link.startswith("https://mail.google.com/"):
        link = ""
    received = str(p.get("received_at") or p.get("date") or "")[:25]
    found = [d for d in dates_in("%s %s" % (subject, excerpt)) if d >= today().isoformat()]
    date_found = p.get("date_found") if iso_ok(p.get("date_found") or "") else (max(found) if found else None)   # the latest: 'valid till'

    words = ", ".join(w for w in MAIL_WORDS if w in ("%s %s" % (subject, excerpt)).lower())[:200]
    item_id, score = match_item(db, subject, excerpt, sender)
    status = "open" if words.strip() else "no_words"             # S1667 (D11): a mail with none of the renewal words is kept, never offered
    cur = db.execute("INSERT OR IGNORE INTO renewal_mail(mail_key,received_at,sender,subject,excerpt,attachments,link,date_found,words,item_id,score,status) "
                     "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", (key, received, sender, subject, excerpt, att, link, date_found, words, item_id, score, status))
    return cur.lastrowid if cur.rowcount == 1 else None


def decide_mail(db, mail_id, action, who="", new_expiry=None, grp=None, what=None):
    m = db.execute("SELECT * FROM renewal_mail WHERE id=? AND status='open'", (mail_id,)).fetchone()
    if m is None:
        raise ValueError("no such open mail")
    if action == "ignore":
        st = "ignored"
    elif action == "apply":
        if not m["item_id"]:
            raise ValueError("no matched item to apply to")
        r = db.execute("SELECT * FROM renewal_item WHERE id=? AND closed=0", (m["item_id"],)).fetchone()
        if r is None:
            raise ValueError("the matched item is no longer open")
        renew_item(db, r["id"], new_expiry if iso_ok(new_expiry or "") else next_expiry(r, m["date_found"]), who=who, source="mail")
        st = "applied"
    elif action == "add":
        exp = new_expiry if iso_ok(new_expiry or "") else (m["date_found"] or add_months(today(), 12).isoformat())
        add_item(db, what or m["subject"][:WHAT_MAX], grp if grp in GROUPS else "Clinic", exp, note="from a mail of %s" % m["received_at"][:10],
                 source="mail", who=who)
        st = "added"
    else:
        raise ValueError("unknown action")
    db.execute("UPDATE renewal_mail SET status=?, decided_at=?, decided_by=? WHERE id=?", (st, now_s(), who, mail_id))
    return st


# ------------------------------------------------------------------------------------------------------------- the seed
def seed_rows(db, rows, who="seed"):
    """The Janitor's typed lists, once. Each row: what, group, expires_on (or dateISO/expiryISO/note as the script had them),
    every_months, note, number. Refused when seeded rows already exist. Returns the number added."""
    if db.execute("SELECT COUNT(*) FROM renewal_item WHERE source='seeded'").fetchone()[0]:
        raise ValueError("already seeded")
    n = 0
    for p in rows:
        if not isinstance(p, dict):
            continue
        what = str(p.get("what") or p.get("vendor") or p.get("title") or "").strip()
        what = re.sub(r"^ANNUAL:\s*", "", what)
        what = re.sub(r"\s*\(\s*[^)]*\d[^)]*\)", "", what).strip()
        if not what:
            continue
        exp = p.get("expires_on") or p.get("expiryISO") or ""
        if not iso_ok(exp):
            found = [d for d in dates_in(str(p.get("note") or "")) if d >= str(p.get("dateISO") or "")]
            exp = found[0] if found else (p.get("dateISO") or p.get("firstISO") or "")
        if not iso_ok(exp):
            continue
        grp = p.get("group") if p.get("group") in GROUPS else guess_group(what, str(p.get("note") or ""))
        every = p.get("every_months", p.get("cycleMonths", 12))
        try:
            every = int(every or 12)
        except (TypeError, ValueError):
            every = 12
        number = p.get("number") or p.get("last4") or ""
        if not number:
            m = re.search(r"\((?:[^)]*?)(\d{4,})\)", str(p.get("vendor") or p.get("title") or ""))
            number = m.group(1) if m else ""
        add_item(db, what, grp, exp, every_months=every, note=p.get("note") or "", number=number, source="seeded", who=who)
        n += 1
    db.commit()
    return n


def guess_group(what, note=""):
    t = ("%s %s" % (what, note)).lower()
    if re.search(r"\b(vento|carnival|kia|tvs|honda|aviator|\brc\b|puc|registration \(rc\))", t):
        return "Vehicle"
    if re.search(r"passport|\bdl\b|driving|arms licence|arms license|health insurance|mediclaim|club membership", t):
        return "Personal"
    if re.search(r"nagar nigam|municipal|civic", t):
        return "Civic"
    if re.search(r"marg|nk pathology|pathology|agilus", t):
        return "NK Pathology"
    return "Clinic"


# ------------------------------------------------------------------------------------------------------------- the pages
def _badge(days, remind):
    st = state_of(days, remind)
    if days < 0:
        return '<span class="badge red">overdue %d d</span>' % -days
    if st == "amber":
        return '<span class="badge amber">%d days</span>' % days
    return '<span class=muted>%d days</span>' % days


def _row_class(days, remind):
    return state_of(days, remind)


def _renew_form(r, action_url, extra=""):
    nxt = next_expiry(r)
    return ('<details class="s890d"><summary class="btn small">Mark renewed</summary>'
            '<form method=post action="%s" class="s890f">%s<label>Renewed — new expiry <input type=date name=new_expiry value="%s" required></label> '
            '<label>New number, last 4 (if changed) <input name=number maxlength=12 placeholder="%s" style="width:7em"></label> '
            '<button class="btn small" type=submit>Save</button></form></details>' % (esc(action_url), extra, esc(nxt), esc(r["last4"])))


def _s1143_top_was(show_all=False):                                    # S1717: the page's top, under the name S1143 calls
    db = AR.get_db()
    role = _role()
    on = today()
    gs = groups_for(role)
    base = AR.url_for("renewals")
    parts = []
    # --- Found in your mail (only when there is something) ---
    mails = db.execute("SELECT * FROM renewal_mail WHERE status='open' ORDER BY received_at DESC, id DESC LIMIT 20").fetchall()
    items = {r["id"]: r for r in db.execute("SELECT * FROM renewal_item WHERE closed=0")}
    if role != "owner":                                              # a manager: only a mail matched to a row of his groups (his personal Gmail stays his)
        mails = [m for m in mails if m["item_id"] in items and items[m["item_id"]]["grp"] in gs]
    if mails:
        h = ['<div class=card id=s890mail><h3 style="color:#1f3864">Found in your mail <span class=muted>(%d to look at)</span></h3>'
             '<p class=muted>Nothing changes until you tap. A mail once answered is never shown again.</p>' % len(mails)]
        for m in mails:
            it = items.get(m["item_id"]) if m["item_id"] else None
            looks = (" · looks like <b>%s</b> (expires %s)" % (esc(it["what"]), esc(dmy(it["expires_on"])))) if it else " · no row matched"
            found = (" · a date read in the mail: <b>%s</b>" % esc(dmy(m["date_found"]))) if m["date_found"] else " · no full date read"
            try:
                att = json.loads(m["attachments"] or "[]")
            except ValueError:
                att = []
            pre = esc(next_expiry(it, m["date_found"])) if it else esc(m["date_found"] or add_months(on, 12).isoformat())
            h.append('<div class="s890m" id="s890m%d"><div><b>%s</b>%s<br><span class=muted>%s · %s%s</span></div>'
                     % (m["id"], esc(m["subject"] or "(no subject)"), looks, esc(m["sender"] or "unknown sender"), esc(m["received_at"][:16] or "date unknown"), found))
            h.append('<details><summary class="btn small">Show mail · why this?</summary><div class="s890why">'
                     '<div class=muted>Why it was picked up: %s%s</div>'
                     '<pre class="s890pre">%s</pre>%s%s</div></details>'
                     % (esc("words found: " + (m["words"] or "none")),
                        (" · the row's last 4 (…%s) is in the mail" % esc(it["last4"])) if (it and it["last4"] and it["last4"] in re.sub(r"\D", " ", m["subject"] + " " + m["excerpt"])) else "",
                        esc(m["excerpt"] or "(no text)"),
                        ("<div class=muted>Attachments: %s</div>" % esc(", ".join(att))) if att else "",
                        ('<div><a href="%s" target=_blank rel=noopener>Open in Gmail ↗</a></div>' % esc(m["link"])) if m["link"] else
                        "<div class=muted>No Gmail link came with this mail.</div>"))
            h.append('<form method=post action="%s/one/mail/%d/apply" class="s890f">%s<button class="btn small" type=submit%s>Apply</button> '
                     '<label>new expiry <input type=date name=new_expiry value="%s"></label></form>'
                     % (esc(base), m["id"], "", "" if (it and may_edit(role, it["grp"])) else " disabled title=\"no matched row\"", pre))
            h.append('<form method=post action="%s/one/mail/%d/add" class="s890f"><button class="btn small" type=submit>Add as new</button> '
                     '<select name=grp>%s</select> <label>expires <input type=date name=new_expiry value="%s"></label> '
                     '<input name=what placeholder="what (as it should read)" maxlength=120 style="width:16em"></form>'
                     % (esc(base), m["id"], "".join('<option>%s</option>' % g for g in gs), esc(m["date_found"] or add_months(on, 12).isoformat())))
            h.append('<form method=post action="%s/one/mail/%d/ignore" class="s890f"><button class="btn small" type=submit>Not a renewal</button></form></div>'
                     % (esc(base), m["id"]))
        h.append("</div>")
        parts.append("".join(h))
    # --- Licences, documents and subscriptions ---
    rows = open_items(db, role)
    shown, hidden = [], 0
    for r in rows:
        d = days_left(r["expires_on"], on)
        if show_all or d <= max(int(r["remind_days"]), PAGE_QUIET_DAYS):
            shown.append((r, d))
        else:
            hidden += 1
    shown.sort(key=lambda x: (x[1], x[0]["what"]))
    h = ['<div class=card id=s890list><h3 style="color:#1f3864">Licences, documents and subscriptions <span class=muted>(%d%s)</span></h3>'
         % (len(rows), "" if show_all else ", by days left")]
    h.append('<details class="s890d" id=s890add><summary class="btn small">+ Add renewal</summary>'
             '<form method=post action="%s/one/add" class="s890f s890add">'
             '<label>What <input name=what maxlength=120 required style="width:18em"></label> '
             '<label>Group <select name=grp>%s</select></label> '
             '<label>Expires on <input type=date name=expires_on required></label> '
             '<label>Repeats every <select name=every_months>%s</select></label> '
             '<label>Remind before <select name=remind_days><option value="">by rule (45 d; passport 365; vehicle insurance 30; PUC 7)</option>'
             '<option value=45>45 days</option><option value=30>30 days</option><option value=7>7 days</option><option value=365>365 days</option></select></label> '
             '<label>Number — last 4 only <input name=number maxlength=12 style="width:7em"></label> '
             '<label>Note <input name=note maxlength=300 style="width:22em"></label> '
             '<button class="btn small" type=submit>Save</button></form></details>'
             % (esc(base), "".join('<option>%s</option>' % g for g in gs),
                "".join('<option value=%d%s>%s</option>' % (m, " selected" if m == 12 else "", w) for m, w in EVERY)))
    h.append(_s1130_come(db, role, base))                                # S1130: the papers to come; the pick list
    if shown:
        h.append("<table><tr><th>Days left</th><th>What</th><th>Group</th><th>Expires on</th><th>Every</th><th></th></tr>")
        for r, d in shown:
            h.append(_s1130_row(db, r, d, base, role))                     # S1130: Done ✓ + its folded form; the paper link
        h.append("</table>")
    else:
        h.append("<p class=muted>%s</p>" % ("No renewal on the list yet — the seed has not run." if not rows else "Nothing inside 60 days."))
    if hidden and not show_all:
        h.append('<p class=muted>… %d more beyond 60 days · <a href="%s">show all upcoming</a></p>' % (hidden, esc(AR.url_for("renewals", all=1))))
    h.append("</div>")
    parts.append("".join(h))
    return CSS + "".join(parts)


def section_staff(show_all=False):
    db = AR.get_db()
    on = today()
    rows = db.execute("SELECT e.id eid, e.label, e.due_date, e.threshold_days, s.id sid, s.name sname FROM expiries e "
                      "JOIN staff s ON e.entity='staff' AND s.id=e.entity_id WHERE e.resolved=0 AND s.hidden=0 ORDER BY e.due_date").fetchall()
    out = []
    for r in rows:
        try:
            d = days_left(str(r["due_date"])[:10], on)
        except ValueError:
            continue
        if show_all or d <= max(int(r["threshold_days"] or 45), PAGE_QUIET_DAYS):
            out.append((r, d))
    if not out:
        return ""
    h = ['<div class=card id=s890staff><h3 style="color:#1f3864">Staff documents <span class=muted>(%d)</span></h3>'
         '<table><tr><th>Days left</th><th>Who · what</th><th>Expires on</th><th></th></tr>' % len(out)]
    for r, d in out:
        try:
            href = AR.url_for("staff_view", sid=r["sid"])
        except Exception:                                            # noqa: BLE001
            href = "#"
        h.append('<tr class="%s"><td>%s</td><td><a href="%s">%s</a> — %s</td><td>%s</td><td><a class="btn small" href="%s">Open</a></td></tr>'
                 % (_row_class(d, int(r["threshold_days"] or 45)), _badge(d, int(r["threshold_days"] or 45)), esc(href), esc(r["sname"]),
                    esc(r["label"]), esc(dmy(r["due_date"])), esc(href)))
    h.append("</table></div>")
    return "".join(h)


CSS = """<style>
.s890f{display:inline-flex;flex-wrap:wrap;gap:8px;align-items:center;margin:6px 8px 2px 0;font-size:13px}
.s890f label{font-size:12px;color:#5b6b7b}.s890f input,.s890f select{font:inherit;padding:3px 6px;border:1px solid #cfd8e3;border-radius:6px}
.s890d summary{display:inline-block;list-style:none;cursor:pointer}.s890d summary::-webkit-details-marker{display:none}
.s890m{border-top:1px solid #e4e9ef;padding:10px 0}.s890m:first-of-type{border-top:0}
.s890why{background:#f6f8fb;border:1px solid #e4e9ef;border-radius:8px;padding:8px 10px;margin:6px 0;font-size:13px}
.s890pre{white-space:pre-wrap;font:12.5px/1.5 ui-monospace,Consolas,monospace;background:#fff;border-radius:6px;padding:8px;max-height:16em;overflow:auto}
</style>"""


def _wrap(fn):
    def w(*a, **k):
        try:
            from markupsafe import Markup
            return Markup(fn(*a, **k))
        except Exception as ex:                                      # noqa: BLE001
            print("renewals_one %s: %s" % (fn.__name__, ex), file=sys.stderr)
            return ""
    return w


# ------------------------------------------------------------------------------------------------------------- the doors
def _token():
    t = os.environ.get("FINANCE_RENEWALS_TOKEN", "").strip()
    if t:
        return t
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), TOKEN_FILE), encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def _tok_ok(given):
    t = _token()
    return bool(t) and bool(given) and hmac.compare_digest(str(given), t)


def _gate_token():
    from flask import jsonify, request
    if not _token():
        return jsonify(ok=False, error="not_enabled", message="no renewals token on this server"), 503
    if not _tok_ok(request.headers.get("X-Finance-Renewals") or request.headers.get("X-Renewals-Token")):
        return jsonify(ok=False, error="bad_token"), 401
    return None


def _back():
    from flask import redirect, request
    return redirect(request.form.get("back") or AR.url_for("renewals"))


def post_add():
    from flask import abort, request
    db = AR.get_db()
    f = request.form
    if not may_edit(_role(), f.get("grp", "")):
        abort(403)
    try:
        add_item(db, f.get("what"), f.get("grp"), f.get("expires_on"), f.get("remind_days") or None, f.get("every_months") or 12,
                 f.get("note"), f.get("number"), source="typed", who=_who())
        db.commit()
    except ValueError as ex:
        return "Not saved: %s" % esc(ex), 400
    _state_quiet(db)
    return _back()


def post_renewed(item_id):
    from flask import abort, request
    db = AR.get_db()
    r = db.execute("SELECT grp FROM renewal_item WHERE id=? AND closed=0", (item_id,)).fetchone()
    if r is None:
        abort(404)
    if not may_edit(_role(), r["grp"]):
        abort(403)
    try:
        renew_item(db, item_id, request.form.get("new_expiry"), who=_who(), new_last4=request.form.get("number") or None)
        db.commit()
    except ValueError as ex:
        return "Not saved: %s" % esc(ex), 400
    _state_quiet(db)
    return _back()


def post_mail(mail_id, action):
    from flask import abort, request
    db = AR.get_db()
    m = db.execute("SELECT * FROM renewal_mail WHERE id=? AND status='open'", (mail_id,)).fetchone()
    if m is None:
        abort(404)
    role = _role()
    if action == "apply":
        it = db.execute("SELECT grp FROM renewal_item WHERE id=?", (m["item_id"] or 0,)).fetchone()
        if it is None or not may_edit(role, it["grp"]):
            abort(403)
    elif action == "add":
        if not may_edit(role, request.form.get("grp") or "Clinic"):
            abort(403)
    elif action == "ignore":
        if role != "owner":                                          # a manager may dismiss only a mail matched to a row he may edit
            it = db.execute("SELECT grp FROM renewal_item WHERE id=?", (m["item_id"] or 0,)).fetchone()
            if it is None or not may_edit(role, it["grp"]):
                abort(403)
    else:
        abort(404)
    try:
        decide_mail(db, mail_id, action, who=_who(), new_expiry=request.form.get("new_expiry"), grp=request.form.get("grp"),
                    what=(request.form.get("what") or "").strip() or None)
        db.commit()
    except ValueError as ex:
        return "Not saved: %s" % esc(ex), 400
    _state_quiet(db)
    return _back()


def api_count():
    from flask import jsonify
    try:
        u = AR.current_user()
    except Exception:                                                # noqa: BLE001
        u = None
    if not u or u["role"] not in ("owner", "manager"):
        return jsonify(ok=True, n=None)
    db = AR.get_db()
    gs = groups_for(u["role"])
    mq = ("SELECT COUNT(*) FROM renewal_mail WHERE status='open'" if u["role"] == "owner" else
          "SELECT COUNT(*) FROM renewal_mail m JOIN renewal_item i ON i.id=m.item_id WHERE m.status='open' AND i.closed=0 AND i.grp IN (%s)"
          % ",".join("?" * len(gs)))
    return jsonify(ok=True, n=count_due(db, u["role"]), mails=db.execute(mq, () if u["role"] == "owner" else gs).fetchone()[0])


def api_due():
    from flask import jsonify
    g_ = _gate_token()
    if g_:
        return g_
    db = AR.get_db()
    items, nag_now = due_list(db)
    subject, text = mail_text(items)
    _state_quiet(db)
    return jsonify(ok=True, today=today().isoformat(), items=items, nag_now=nag_now, subject=subject, text=text,
                   html=mail_html(db, items),                                        # S1141: the table (V5)
                   ids_to_mark=[x["id"] for x in items if x["nag_today"]])


def api_due_sent():
    from flask import jsonify, request
    g_ = _gate_token()
    if g_:
        return g_
    p = request.get_json(silent=True) or {}
    n = mark_sent(AR.get_db(), p.get("ids") or [])
    return jsonify(ok=True, marked=n)


def api_mail():
    from flask import jsonify, request
    g_ = _gate_token()
    if g_:
        return g_
    p = request.get_json(silent=True)
    if not isinstance(p, dict):
        return jsonify(ok=False, error="bad_payload"), 400
    db = AR.get_db()
    mails = p.get("mails") if isinstance(p.get("mails"), list) else [p]
    stored, dup = 0, 0
    for m in mails[:50]:
        if not isinstance(m, dict):
            continue
        try:
            r = intake_mail(db, m)
        except ValueError:
            continue
        if r is None:
            dup += 1
        else:
            stored += 1
    db.commit()
    return jsonify(ok=True, stored=stored, already=dup, open=db.execute("SELECT COUNT(*) FROM renewal_mail WHERE status='open'").fetchone()[0])


def api_seed():
    from flask import jsonify, request
    g_ = _gate_token()
    if g_:
        return g_
    p = request.get_json(silent=True)
    rows = (p or {}).get("rows") if isinstance(p, dict) else None
    if not isinstance(rows, list):
        return jsonify(ok=False, error="bad_payload", message="expected {rows:[...]}"), 400
    db = AR.get_db()
    try:
        n = seed_rows(db, rows, who="Janitor seed")
    except ValueError as ex:
        return jsonify(ok=False, error=str(ex)), 409
    _state_quiet(db)
    return jsonify(ok=True, added=n, open=db.execute("SELECT COUNT(*) FROM renewal_item WHERE closed=0").fetchone()[0])


def _s1262_init_old(ar):                                              # S1717: the mount, under the name S1262 calls
    """Called once, at the foot of asset_register.py."""
    global AR, MOUNTED
    AR = ar
    ensure_at_mount(ar.DB_PATH)
    app, lr = ar.app, ar.login_required
    app.add_url_rule("/renewals/one/add", "s890_add", lr(post_add), methods=["POST"])
    app.add_url_rule("/renewals/one/renewed/<int:item_id>", "s890_renewed", lr(post_renewed), methods=["POST"])
    app.add_url_rule("/renewals/one/mail/<int:mail_id>/<action>", "s890_mail", lr(post_mail), methods=["POST"])
    app.add_url_rule("/renewals/one/api/count", "s890_count", api_count)
    app.add_url_rule("/renewals/one/api/due", "s890_due", api_due)
    app.add_url_rule("/renewals/one/api/due/sent", "s890_due_sent", api_due_sent, methods=["POST"])
    app.add_url_rule("/renewals/one/api/mail", "s890_mail_in", api_mail, methods=["POST"])
    app.add_url_rule("/renewals/one/api/seed", "s890_seed", api_seed, methods=["POST"])
    _s1130_mount(app, lr)
    _s1140_mount(app, lr)                                            # S1140: the desk's Not this
    _s1142_mount(app, lr)                                            # S1142: Add the paper; Add it here
    app.jinja_env.globals.update(s890_top=_wrap(section_top), s890_staff=_wrap(section_staff))
    MOUNTED = True
    return VERSION


# ====================================================================================================== S1130_RENEWAL_DONE
# V4a of S624_VEHICLES_RENEWALS_PLAN (his word "final" 10:52 IST 06-Dec-2026 on mock-up v2, board 4; "go" 13:02 IST).
# A plain Done ✓ on every row of "Licences, documents and subscriptions": renewed (the new expiry pre-filled one cycle on) /
# renewed, paper to come / not renewing -- close it; Paid (optional); the paper scanned now, chosen from a file or a photo, or
# picked from a paper already scanned (its stamp number). Save closes the old row (history kept) and opens the next through
# renew_item, as "Mark renewed" did (its door stays); "Not renewing" closes the row with nothing after it -- refused on a row a
# repeating R&M job keeps (the repeat comes off the job card). A renewal whose paper has not come keeps one quiet line on the page
# until the paper is scanned, chosen or picked. New tables only: renewal_done (each Done) and renewal_paper (a paper kept with a
# row: a file of its own, or a scanned paper's id + its created_at). Nothing of a scanned paper changes; no lane, desk or pack
# reads these tables. The desk's "this looks like the X renewal" line and the vehicle pages' paper link are V4b.
K_DONE = "S1130"
DONE_HOW = (("renewed", "Renewed — new expiry"), ("paper_to_come", "Renewed — paper to come"), ("not_renewing", "Not renewing — close it"))
PAPER_HOW = (("scan", "Scan it now"), ("file", "Choose a file / photo"), ("pick", "Already scanned — pick it"), ("later", "Paper to come"))
PAPER_EXT = (".pdf", ".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif")
PAPER_MAX = 20 * 1024 * 1024
PICK_N = 200
_STAMP = re.compile(r"^\s*([A-Za-z]?)\s*-?\s*0*(\d{1,6})\b")


def done_item(db, item_id, how, new_expiry=None, paid=None, who=""):
    """One Done on an open row. Returns (done id, the row its paper belongs to). No commit (the caller's transaction)."""
    r = db.execute("SELECT * FROM renewal_item WHERE id=? AND closed=0", (item_id,)).fetchone()
    if r is None:
        raise ValueError("this row is no longer open -- it was done already")
    if how not in dict(DONE_HOW):
        raise ValueError("choose how it is done")
    p = None
    if paid not in (None, ""):
        try:
            p = round(float(str(paid).replace(",", "").replace("Rs", "").replace("₹", "").strip()), 2)
        except ValueError:
            raise ValueError("Paid is not an amount")
        if p < 0 or p > 10000000:
            raise ValueError("Paid is not an amount")
    if how == "not_renewing":
        if (r["source"] or "") == "rm":
            raise ValueError("a repeating repair & maintenance job keeps this row -- take the repeat off its job card in R&M")
        cur = db.execute("UPDATE renewal_item SET closed=1, closed_at=? WHERE id=? AND closed=0", (now_s(), item_id))
        if cur.rowcount != 1:
            raise ValueError("already done")
        db.execute("DELETE FROM renewal_nag WHERE item_id=?", (item_id,))
        target, nexp, want, new_id = item_id, None, 0, None
    else:
        if not iso_ok(new_expiry or ""):
            raise ValueError("the new expiry is not a date")
        if new_expiry <= r["expires_on"]:
            raise ValueError("the new expiry must be after the old one (%s)" % dmy(r["expires_on"]))
        new_id = renew_item(db, item_id, new_expiry, who=who, source="done")
        target, nexp, want = new_id, new_expiry, 1
    cur = db.execute("INSERT INTO renewal_done(item_id, how, new_item_id, new_expiry, paid, paper_wanted, by_whom, at) VALUES(?,?,?,?,?,?,?,?)",
                     (item_id, how, new_id, nexp, p, want, who or "", now_s()))
    return cur.lastrowid, target


def find_paper(db, text):
    """A scanned paper by its stamp number as typed or picked ('B-0412', 'B-0412 · DEALER · date', '412'). None when nothing typed."""
    t = str(text or "").strip()
    if not t:
        return None
    m = _STAMP.match(t)
    if not m:
        raise ValueError("type the paper's number as on its stamp, e.g. B-0412")
    stamp = "%s-%04d" % ((m.group(1) or "B").upper(), int(m.group(2)))
    b = db.execute("SELECT * FROM bills WHERE stamp_no=? AND status<>'rejected' ORDER BY id DESC LIMIT 1", (stamp,)).fetchone()
    if b is None:
        raise ValueError("no scanned paper %s" % stamp)
    return b


def _save_file(f):
    import uuid
    if f is None or not (f.filename or "").strip():
        return ""
    ext = os.path.splitext(f.filename.lower())[1]
    if ext not in PAPER_EXT:
        raise ValueError("that file is not a PDF or a photo")
    data = f.read(PAPER_MAX + 1)
    if not data:
        return ""
    if len(data) > PAPER_MAX:
        raise ValueError("that file is larger than 20 MB")
    os.makedirs(os.path.join(AR.UPLOAD_DIR, "renewals"), exist_ok=True)
    name = "renewals/%s%s" % (uuid.uuid4().hex, ext)
    with open(os.path.join(AR.UPLOAD_DIR, name), "wb") as fh:
        fh.write(data)
    return name


def _drop(name):
    try:
        if name and ".." not in name:
            os.remove(os.path.join(AR.UPLOAD_DIR, name))
    except OSError:
        pass


def add_paper(db, item_id, file="", bill=None, who=""):
    """A paper kept with a row (open or closed). Returns its id, or None when there was nothing to keep. No commit."""
    if not file and bill is None:
        return None
    if db.execute("SELECT 1 FROM renewal_item WHERE id=?", (item_id,)).fetchone() is None:
        raise ValueError("no such row")
    if bill is not None and not file and db.execute("SELECT 1 FROM renewal_paper WHERE item_id=? AND bill_id=? AND voided_at=''",
                                                    (item_id, bill["id"])).fetchone():
        return None
    cur = db.execute("INSERT INTO renewal_paper(item_id, file, bill_id, bill_created_at, added_by, added_at) VALUES(?,?,?,?,?,?)",
                     (item_id, file or "", bill["id"] if bill is not None else None,
                      (bill["created_at"] or "") if bill is not None else "", who or "", now_s()))
    return cur.lastrowid


def paper_of(db, item_id):
    return db.execute("SELECT * FROM renewal_paper WHERE item_id=? AND voided_at='' ORDER BY id DESC LIMIT 1", (item_id,)).fetchone()


def papers_to_come(db, role="owner"):
    """Renewals done whose paper has not come: the open row a Done made, no paper kept with it yet."""
    gs = groups_for(role)
    rows = db.execute("SELECT d.id did, d.at, d.new_item_id, i.what, i.grp, i.expires_on FROM renewal_done d "
                      "JOIN renewal_item i ON i.id=d.new_item_id WHERE d.paper_wanted=1 AND i.closed=0 AND NOT EXISTS "
                      "(SELECT 1 FROM renewal_paper p WHERE p.item_id=i.id AND p.voided_at='') ORDER BY d.at, d.id").fetchall()
    return [r for r in rows if r["grp"] in gs]


def _picklist(db):
    try:
        rows = db.execute("SELECT id, stamp_no, vendor, kind, created_at FROM bills WHERE status<>'rejected' AND COALESCE(stamp_no,'')<>'' "
                          "ORDER BY id DESC LIMIT %d" % PICK_N).fetchall()
    except sqlite3.Error:
        return ""
    return "<datalist id=s1130bills>%s</datalist>" % "".join(
        '<option value="%s">' % esc("%s · %s · %s" % (r["stamp_no"], mask(r["vendor"] or r["kind"] or "")[:40], dmy((r["created_at"] or "")[:10])))
        for r in rows)


CSS1130 = """<style>
.s1130b{white-space:nowrap}.s1130b.s1130hot{background:#1f3864;color:#fff;border-color:#1f3864}
.s1130x>td{background:#f3f6fa;border-top:0}.s1130f{display:flex;flex-direction:column;gap:10px;padding:6px 4px;font-size:14px}
.s1130rs,.s1130in{display:flex;gap:18px;flex-wrap:wrap;align-items:flex-end}.s1130rs label{display:flex;gap:6px;align-items:center}
.s1130in label{display:flex;flex-direction:column;gap:4px;font-size:13px;color:#4a5563}.s1130in input,.s1130in select{min-height:38px}
.s1130come{background:#fffaf0;border:1px solid #ecd9b0;border-radius:8px;padding:8px 12px;margin:0 0 10px;font-size:14px}
.s1130come>div{padding:4px 0}.s1130come details{display:inline}.s1130come summary{display:inline;cursor:pointer;color:#1f3864}
</style><script>
function s1130t(i){var e=document.getElementById('s1130x'+i);if(!e){return;}e.hidden=!e.hidden;}
function s1130p(s){var f=s.form;f.querySelector('.s1130file').hidden=(s.value!=='file');f.querySelector('.s1130pick').hidden=(s.value!=='pick');}
document.addEventListener('DOMContentLoaded',function(){var h=location.hash||'';if(!/^#s1130x\\d+$/.test(h)){return;}var e=document.getElementById(h.slice(1));if(e){e.hidden=false;e.scrollIntoView({block:'center'});}});
document.addEventListener('DOMContentLoaded',function(){var h=location.hash||'';if(!/^#s1130x\\d+$/.test(h)){return;}var e=document.getElementById(h.slice(1));if(e){s1140pre(e);}});
function s1140pre(e){var q=new URLSearchParams(location.search),p=q.get('pick')||'',x=q.get('exp')||'',f=e.querySelector('form');if(!f||!p){return;}var s=f.querySelector('select[name=paper]');if(s){s.value='pick';s1130p(s);}var i=f.querySelector('input[name=pick]');if(i){i.value=p;}if(/^\\d{4}-\\d{2}-\\d{2}$/.test(x)){var d=f.querySelector('input[name=new_expiry]');if(d){d.value=x;}}var n=document.createElement('div');n.className='muted';n.id='s1140note';n.textContent='Paper '+p+' picked from the sorting desk'+(x?', new expiry as read on it':'')+' — check, then Save. Nothing is saved until you do.';f.insertBefore(n,f.firstChild.nextSibling);}
</script>"""


def _done_form(r, base):
    nxt = next_expiry(r)
    if nxt <= r["expires_on"]:
        nxt = ""                                                     # 'Once': nothing to pre-fill -- the person types the date
    rm_row = (r["source"] or "") == "rm"
    hows = "".join('<label><input type=radio name=how value="%s"%s%s> %s</label>' % (
        k, " checked" if k == "renewed" else "", " disabled" if (k == "not_renewing" and rm_row) else "", w) for k, w in DONE_HOW)
    return ('<form method=post enctype="multipart/form-data" action="%s" class=s1130f><b style="font-size:15px">%s — done</b>'
            '<div class=s1130rs>%s</div><div class=s1130in>'
            '<label>New expiry <input type=date name=new_expiry value="%s"></label>'
            '<label>Paid (optional) <input name=paid inputmode=decimal placeholder="Rs" style="width:9em"></label>'
            '<label>The paper <select name=paper onchange="s1130p(this)">%s</select></label>'
            '<label class=s1130file hidden>File or photo <input type=file name=file accept="application/pdf,image/*"></label>'
            '<label class=s1130pick hidden>Scanned paper <input name=pick list=s1130bills placeholder="B-0412" style="width:18em"></label>'
            '<button class="btn small" type=submit>Save</button></div>'
            '<div class=muted>One cycle on is filled in for you. Save closes the old row (kept as history), opens the next one, and the '
            'morning mail stops naming it. “Paper to come” keeps a quiet line until the paper is scanned.%s</div></form>'
            % (esc("%s/one/done/%d" % (base, r["id"])), esc(r["what"]), hows, esc(nxt),
               "".join('<option value="%s">%s</option>' % (k, w) for k, w in PAPER_HOW),
               " This row is kept by a repeating R&amp;M job: to stop it, take the repeat off the job card." if rm_row else ""))


def _s1142_row_was(db, r, d, base, role):                             # S1717: one row, under the name S1142 calls
    rd = int(r["remind_days"])
    pap = paper_of(db, r["id"])
    plink = (' · <a href="%s" target=_blank rel=noopener>paper</a>' % esc(AR.url_for("s1130_paper_file", pid=pap["id"]))) if pap else ""
    edit = may_edit(role, r["grp"])
    btn = ('<button type=button class="btn small s1130b%s" onclick="s1130t(%d)">Done ✓</button>' % (" s1130hot" if d < 0 else "", r["id"])
           if edit else "")
    row = ('<tr class="%s"><td>%s</td><td>%s%s%s</td><td class=muted>%s</td><td>%s</td><td class=muted>%s</td><td>%s</td></tr>'
           % (_row_class(d, rd), _badge(d, rd), esc(r["what"]), (' <span class=muted>· …%s</span>' % esc(r["last4"])) if r["last4"] else "",
              plink, esc(r["grp"]), esc(dmy(r["expires_on"])), esc(every_word(r["every_months"])), btn))
    if edit:
        row += '<tr class=s1130x id="s1130x%d" hidden><td colspan=6>%s</td></tr>' % (r["id"], _done_form(r, base))
    return row


def _s1142_come_was(db, role, base):                                  # S1717: under the name S1142 calls
    out = [CSS1130]
    rows = papers_to_come(db, role)
    if rows:
        out.append('<div class=s1130come id=s1130come><b>Paper to come (%d)</b>' % len(rows))
        for x in rows:
            out.append('<div>%s — renewed %s, new expiry %s · <a href="%s">Scan it now</a> · <details><summary>Choose a file / pick</summary> '
                       '<form method=post enctype="multipart/form-data" action="%s" style="display:inline-flex;gap:8px;flex-wrap:wrap;align-items:center">'
                       '<input type=file name=file accept="application/pdf,image/*"> or <input name=pick list=s1130bills placeholder="B-0412" '
                       'style="width:14em"> <button class="btn small" type=submit>Keep it</button></form></details></div>'
                       % (esc(x["what"]), esc(dmy((x["at"] or "")[:10])), esc(dmy(x["expires_on"])),
                          esc(AR.url_for("s1130_scan", item_id=x["new_item_id"])), esc(AR.url_for("s1130_paper_add", item_id=x["new_item_id"]))))
        out.append("</div>")
    if role in ("owner", "manager"):
        out.append(_picklist(db))
    return "".join(out)


def post_done(item_id):
    from flask import abort, redirect, request
    db = AR.get_db()
    r = db.execute("SELECT grp FROM renewal_item WHERE id=? AND closed=0", (item_id,)).fetchone()
    if r is None:
        abort(404)
    if not may_edit(_role(), r["grp"]):
        abort(403)
    f = request.form
    paper = f.get("paper") if f.get("paper") in dict(PAPER_HOW) else "later"
    name, target = "", item_id
    try:
        bill = find_paper(db, f.get("pick")) if paper == "pick" else None
        name = _save_file(request.files.get("file")) if paper == "file" else ""
        try:
            _did, target = done_item(db, item_id, f.get("how"), f.get("new_expiry"), f.get("paid"), who=_who())
            add_paper(db, target, file=name, bill=bill, who=_who())
            db.commit()
        except Exception:
            db.rollback()
            _drop(name)
            raise
    except ValueError as ex:
        return "Not saved: %s" % esc(ex), 400
    _state_quiet(db)
    if paper == "scan":
        return redirect(AR.url_for("s1130_scan", item_id=target))
    return redirect(AR.url_for("renewals") + "#s890list")


def post_paper_add(item_id):
    from flask import abort, redirect, request
    db = AR.get_db()
    r = db.execute("SELECT grp FROM renewal_item WHERE id=?", (item_id,)).fetchone()
    if r is None:
        abort(404)
    if not may_edit(_role(), r["grp"]):
        abort(403)
    name = ""
    try:
        bill = find_paper(db, request.form.get("pick"))
        name = _save_file(request.files.get("file"))
        if not name and bill is None:
            raise ValueError("choose a file or a photo, or type the scanned paper's number")
        try:
            add_paper(db, item_id, file=name, bill=bill, who=_who())
            db.commit()
        except Exception:
            db.rollback()
            _drop(name)
            raise
    except ValueError as ex:
        return "Not saved: %s" % esc(ex), 400
    return redirect(AR.url_for("renewals") + "#s890list")


def get_scan(item_id):
    from flask import abort
    db = AR.get_db()
    r = db.execute("SELECT * FROM renewal_item WHERE id=?", (item_id,)).fetchone()
    if r is None:
        abort(404)
    if not may_edit(_role(), r["grp"]):
        abort(403)
    cfg = {"title": "Renewal paper — %s" % r["what"], "uploadUrl": AR.url_for("s1130_paper_add", item_id=item_id), "fileField": "file",
           "uploadFields": {}, "nameBase": "Renewal_%d" % item_id, "backUrl": AR.url_for("renewals") + "#s890list",
           "allowIdCard": False, "allowBatch": False}
    widget_url = AR.url_for("scanner_widget_js") + "?v=" + str(AR._widget_version())
    return AR.page(AR.SCAN_TPL, config=cfg, widget_url=widget_url)


def get_paper_file(pid):
    from flask import abort, redirect, send_file
    db = AR.get_db()
    p = db.execute("SELECT p.*, i.grp FROM renewal_paper p JOIN renewal_item i ON i.id=p.item_id WHERE p.id=? AND p.voided_at=''",
                   (pid,)).fetchone()
    if p is None:
        abort(404)
    if p["grp"] not in groups_for(_role()):
        abort(403)
    if p["file"]:
        fp = os.path.join(AR.UPLOAD_DIR, p["file"])
        if ".." in p["file"] or not os.path.isfile(fp):
            abort(404)
        return send_file(fp)
    b = db.execute("SELECT id, created_at FROM bills WHERE id=?", (p["bill_id"] or 0,)).fetchone()
    if b is None or (b["created_at"] or "") != (p["bill_created_at"] or ""):
        abort(404)                                                   # the scanned paper is gone or its id was reused (S557's rule)
    return redirect(AR.url_for("bill_view", bid=b["id"]))


def _s1130_mount(app, lr):
    app.add_url_rule("/renewals/one/done/<int:item_id>", "s1130_done", lr(post_done), methods=["POST"])
    app.add_url_rule("/renewals/one/paper/<int:item_id>/scan", "s1130_scan", lr(get_scan))
    app.add_url_rule("/renewals/one/paper/<int:item_id>/add", "s1130_paper_add", lr(post_paper_add), methods=["POST"])
    app.add_url_rule("/renewals/one/paperfile/<int:pid>", "s1130_paper_file", lr(get_paper_file))


# ====================================================================================================== S1140_DESK_RENEWAL_LINE
# V4b-2 of S624_VEHICLES_RENEWALS_PLAN (mock-up v2 FINAL, board 4: "The scan finds the renewal by itself"). The sorting desk asks
# desk_offer() for ONE line: "This looks like the X renewal" -- when the paper's READ text (the reader's and the scan's own lines,
# handed in by the desk) speaks like a renewal and names one open row of this list: its last 4, or its name's words, as match_item
# scores a mail -- but only on its last 4 or on two words of its name at least (one shared word is never enough), the clinic's own
# words left out. Only rows this person may mark done (may_edit: a Personal / Vehicle row to the owner alone); a tie names nothing; a
# paper already kept with a row, or answered "Not this" once, gets nothing more. "Yes, mark it done" is a link to that row's
# Done ✓ form on /renewals with this paper picked by its stamp (and a new expiry read on the paper, when one was) -- nothing is saved
# until that form's Save (A-D234). "Not this" is its own POST, kept in renewal_desk_no; nothing of the paper changes.
K_DESK = "S1140"
# its table renewal_desk_no: in DDL and TABLES at the top (S1717, written once)
DESK_WORDS = re.compile(r"\b(?:renew\w*|polic(?:y|ies)|insurance|insured|premium|puc|pollution under control|licen[cs]e\w*|subscription"
                        r"|amc|annual maintenance|membership|valid\s+(?:till|upto|up\s+to)|validity|domain|registration certificate"
                        r"|fitness certificate)\b")
DESK_SKIP = ("renewal", "insurance", "licence", "license", "the", "and", "for", "annual", "membership", "x2",      # as match_item
             "clinic", "hospital", "centre", "center", "advanced", "orthopaedic", "orthopedic", "surgery", "manoj", "agarwal", "bareilly",
             "bhawna", "pathology", "renew", "renewed", "policy", "certificate", "agreement")      # the clinic's own words; a paper's kind
DESK_MIN = 2


def desk_speaks(text):
    """Does the paper's read text speak like a renewal (a policy, a PUC, a licence, an AMC, a subscription ...)?"""
    return bool(DESK_WORDS.search(str(text or "").lower()))


def desk_score(r, text):
    """match_item's scoring on whole words: the row's last 4 at the end of a run of digits read (5), each word of its name (2 when
    longer than 5 letters, else 1). 0 unless the last 4 was read or two words of the name at least."""
    t = str(text or "").lower()
    s, words = 0, 0
    l4 = (r["last4"] or "").strip()
    hit4 = bool(l4 and any(run.endswith(l4) for run in re.findall(r"\d{4,}", t)))
    if hit4:
        s += 5
    for w in set(re.findall(r"[a-z][a-z0-9.\-]{2,}", (r["what"] or "").lower())):
        w = w.rstrip(".-")
        if len(w) < 3 or w in DESK_SKIP:
            continue
        if re.search(r"(?<![a-z0-9])" + re.escape(w) + r"(?![a-z0-9])", t):
            s += 2 if len(w) > 5 else 1
            words += 1
    return s if (hit4 or words >= 2) else 0


def desk_expiry(r, text):
    """A new expiry read on the paper: the latest date written in the text after the row's expiry and within one cycle (+3 months)."""
    try:
        old = datetime.date.fromisoformat(r["expires_on"])
    except (TypeError, ValueError):
        return ""
    cap = add_months(old, max(int(r["every_months"] or 0), 12) + 3).isoformat()
    ds = [d for d in dates_in(text) if r["expires_on"] < d <= cap]
    return max(ds) if ds else ""


def _desk_kept(db, b):
    return db.execute("SELECT 1 FROM renewal_paper WHERE bill_id=? AND bill_created_at=? AND voided_at='' LIMIT 1",
                      (b["id"], b["created_at"] or "")).fetchone() is not None


def _desk_no(db, b):
    return {r[0] for r in db.execute("SELECT item_id FROM renewal_desk_no WHERE bill_id=? AND bill_created_at=?",
                                     (b["id"], b["created_at"] or ""))}


def desk_match(db, b, text, role):
    """The one open row the paper names, for this role -> (row, score, new expiry) or None. Never a guess between two."""
    if not desk_speaks(text) or _desk_kept(db, b) or _desk_no(db, b):
        return None
    scored = []
    for r in db.execute("SELECT * FROM renewal_item WHERE closed=0 ORDER BY id"):
        if not may_edit(role, r["grp"]):
            continue
        s = desk_score(r, text)
        if s >= DESK_MIN:
            scored.append((s, r))
    if not scored:
        return None
    scored.sort(key=lambda x: -x[0])
    if len(scored) > 1 and scored[1][0] == scored[0][0]:
        return None
    r = scored[0][1]
    return r, scored[0][0], desk_expiry(r, text)


def desk_offer(db, b, text, role=None):
    """For the desk's paper_json: {'what','item','exp','href','no'} or {}. The caller has already refused a paper not read."""
    role = _role() if role is None else role
    m = desk_match(db, b, text, role)
    if not m:
        return {}
    r, _s, exp = m
    from urllib.parse import urlencode
    q = {"all": 1}
    if (b["stamp_no"] or "").strip():
        q["pick"] = b["stamp_no"].strip()
    if exp:
        q["exp"] = exp
    href = "%s?%s#s1130x%d" % (AR.url_for("renewals"), urlencode(q), r["id"])
    return {"item": r["id"], "what": mask(r["what"]), "exp": dmy(exp) if exp else "", "href": href, "no": AR.url_for("s1140_desk_no")}


def post_desk_no():
    """The desk's "Not this": the line is hidden for this paper and this row. JSON {paper: bill id, item: row id}."""
    from flask import jsonify, request
    db = AR.get_db()
    p = request.get_json(silent=True) or {}
    try:
        bid, iid = int(p.get("paper")), int(p.get("item"))
    except (TypeError, ValueError):
        return jsonify(ok=False, error="Not understood — nothing saved."), 400
    b = db.execute("SELECT id, created_at FROM bills WHERE id=?", (bid,)).fetchone()
    r = db.execute("SELECT id, grp, what FROM renewal_item WHERE id=?", (iid,)).fetchone()
    if b is None or r is None:
        return jsonify(ok=False, error="No such paper or row — nothing saved."), 404
    if not may_edit(_role(), r["grp"]):
        return jsonify(ok=False, error="Not yours to answer."), 403
    if not db.execute("SELECT 1 FROM renewal_desk_no WHERE bill_id=? AND bill_created_at=? AND item_id=?",
                      (bid, b["created_at"] or "", iid)).fetchone():
        db.execute("INSERT INTO renewal_desk_no(bill_id, bill_created_at, item_id, by_whom, at) VALUES(?,?,?,?,?)",
                   (bid, b["created_at"] or "", iid, _who(), now_s()))
        db.commit()
    return jsonify(ok=True, message="Noted — this paper is not the %s renewal." % mask(r["what"]))


def _s1140_mount(app, lr):
    app.add_url_rule("/renewals/one/desk/no", "s1140_desk_no", lr(post_desk_no), methods=["POST"])


# ====================================================================================================== S1141_RENEWAL_MAIL_TABLE
# V5 of S624_VEHICLES_RENEWALS_PLAN (mock-up v2 FINAL, "Morning renewal mail"). api/due also returns `html`: one table -- Status ·
# What · Expires · Open · Done? -- every link complete. Open: the vehicle's own page when the row names one of the vehicles (rm_vehicle's
# words, read only), else the Renewals list; Done ✓: that row's Done box (#s1130x<id>). Below it the two addresses, and nothing else.
# The Janitor (Renewal_Nag.gs) sends it as htmlBody; the text, the subject and the cadence are unchanged -- the text stays the fallback.
K_MAIL = "S1141"
PUBLIC = "https://followup.dr-manoj.in/scanapp"


def _mail_vehicle(db, r):
    """(vkey, name) of the vehicle the row names, or None. rm.py's own table, read only; absent -> None."""
    try:
        rows = db.execute("SELECT vkey, name, words FROM rm_vehicle WHERE active=1 ORDER BY sort, id").fetchall()
    except sqlite3.Error:
        return None
    t = "%s %s" % (r["what"] or "", r["note"] or "")
    for v in rows:
        try:
            if v["words"] and re.search(v["words"], t, re.I):
                return v["vkey"], v["name"]
        except re.error:
            continue
    return None


def mail_html(db, items, on=None):
    """The 08:42 mail as a table (inline styles only: a mail reader keeps no <style>). '' when there is nothing."""
    on = on or today()
    if not items:
        return ""
    td = "padding:8px 10px;border:1px solid #dfe3ea;text-align:left;font-size:14px"
    rows = []
    for x in items:
        d, rem = int(x["days"]), int(x["remind_days"])
        st = state_of(d, rem)
        word = ("%d day%s over" % (-d, "" if d == -1 else "s")) if d < 0 else ("today" if d == 0 else "%d day%s" % (d, "" if d == 1 else "s"))
        if st == "red":
            bg, word = "#fdecec", '<b style="color:#8a0016">%s</b>' % esc(word)
        elif st == "amber":
            bg, word = "#fff4e5", '<b style="color:#8a4b00">%s</b>' % esc(word)
        else:
            bg, word = "#ffffff", esc(word)
        r = {"what": x["what"], "note": x.get("note") or ""}
        veh = _mail_vehicle(db, r)
        if veh:
            opn = '<a href="%s/rm/vehicles/%s">%s</a>' % (PUBLIC, esc(veh[0]), esc(veh[1]))
        else:
            opn = '<a href="%s/renewals">Renewals</a>' % PUBLIC
        done = '<a href="%s/renewals?all=1#s1130x%d">Done ✓</a>' % (PUBLIC, int(x["id"]))
        what = esc(x["what"]) + ((" …%s" % esc(x["last4"])) if x.get("last4") else "")
        rows.append('<tr style="background:%s"><td style="%s">%s</td><td style="%s">%s</td><td style="%s">%s</td><td style="%s">%s</td>'
                    '<td style="%s">%s</td></tr>' % (bg, td, word, td, what, td, esc(dmy(x["expires_on"])), td, opn, td, done))
    head = "".join('<th style="%s;background:#eef1f5">%s</th>' % (td, h) for h in ("Status", "What", "Expires", "Open", "Done?"))
    return ('<div style="font-family:Arial,Helvetica,sans-serif;color:#1d2430">'
            '<table style="border-collapse:collapse;width:100%%;max-width:900px"><tr>%s</tr>%s</table>'
            '<p style="font-size:14px;margin:14px 0 0">All renewals: <a href="%s/renewals">%s/renewals</a> · Vehicles: '
            '<a href="%s/rm/vehicles">%s/rm/vehicles</a></p></div>'
            % (head, "".join(rows), PUBLIC, PUBLIC, PUBLIC, PUBLIC))


# ====================================================================================================== S1142_ADD_THE_PAPER
# His words 17:21-17:32 IST 06-Dec-2026 and mock-up v2 (https://claude.ai/artifact/Hz1qWfDE6WDdjhTwH9ThB6, his "address this gap and
# then build it" 17:47): a paper he already holds (the current RC, insurance, PUC -- not a renewal) is kept with its Renewals row
# WITHOUT closing it -- "Add the paper" on every row of the Renewals list and on each vehicle page's paper row; its "Valid till" is
# shown filled from the row and may be corrected to what the paper says (each correction kept in renewal_fix: old date, new date,
# who, when; the row's reminder cadence starts afresh). A vehicle paper with no row on the list ("not on the Renewals list") is added
# right there from the vehicle's page: the vehicle (its own record) and the kind filled in, he types the date; the paper with it or
# later. Done ✓ is untouched (a renewal). Nothing of a scanned paper changes; papers kept here are S1130's renewal_paper rows.
K_KEEP = "S1142"
# its table renewal_fix: in DDL and TABLES at the top (S1717, written once)
KEEP_HOW = ("scan", "file", "pick",
            "date")                                                  # was S1147: Save the date
VPAPER = (("rc", "RC", r"\b(rc|registration)\b", 180), ("ins", "Insurance", r"\binsurance\b", 12),
          ("puc", "PUC certificate", r"\b(puc|pollution)\b", 12))          # as rm.PAPER_KINDS; RC repeats in 15 years, the rest yearly
VREMIND = (("", "by rule (PUC 7 · insurance 30 · RC 45 days)"), ("7", "7 days"), ("15", "15 days"), ("30", "30 days"), ("45", "45 days"))


def fix_expiry(db, item_id, valid_till, who=""):
    """The row's date corrected to the paper's. None when nothing changes. No commit."""
    r = db.execute("SELECT * FROM renewal_item WHERE id=? AND closed=0", (item_id,)).fetchone()
    if r is None:
        raise ValueError("this row is no longer open")
    v = str(valid_till or "").strip()
    if not v or v == r["expires_on"]:
        return None
    if not iso_ok(v):
        raise ValueError("Valid till is not a date")
    cur = db.execute("UPDATE renewal_item SET expires_on=? WHERE id=? AND closed=0", (v, item_id))
    if cur.rowcount != 1:
        raise ValueError("this row is no longer open")
    db.execute("DELETE FROM renewal_nag WHERE item_id=?", (item_id,))
    cur = db.execute("INSERT INTO renewal_fix(item_id, old_expiry, new_expiry, by_whom, at) VALUES(?,?,?,?,?)",
                     (item_id, r["expires_on"], v, who or "", now_s()))
    return cur.lastrowid


def keep_paper(db, item_id, valid_till, how, file="", bill=None, who=""):
    """Add the paper: the date corrected if the paper says another; the paper kept (scan: kept by the scanner after). No commit."""
    if how not in KEEP_HOW:
        raise ValueError("choose how the paper comes")
    if how == "file" and not file:
        raise ValueError("choose a file or a photo")
    if how == "pick" and bill is None:
        raise ValueError("type or pick the scanned paper's number, e.g. B-0412")
    fid = fix_expiry(db, item_id, valid_till, who=who)
    pid = add_paper(db, item_id, file=file, bill=bill, who=who) if how != "scan" else None
    return fid, pid


def _vehicle(db, vkey):
    try:
        return db.execute("SELECT * FROM rm_vehicle WHERE vkey=? AND active=1", (str(vkey or ""),)).fetchone()
    except sqlite3.Error:
        return None


def vehicle_rows(db, v, kind):
    """The open rows of the list that name this vehicle's paper of this kind -- as the vehicle page reads them."""
    rx = dict((k, x) for k, _w, x, _e in VPAPER)[kind]
    out = []
    for r in db.execute("SELECT * FROM renewal_item WHERE closed=0 ORDER BY expires_on, id"):
        if re.search(v["words"] or r"(?!)", (r["what"] or "") + " " + (r["note"] or ""), re.I) and re.search(rx, r["what"] or "", re.I):
            out.append(r)
    return out


def add_vehicle_row(db, vkey, kind, valid_till, remind_days=None, who=""):
    """Add it here: the vehicle's paper put on the list (group Vehicle). Refused when the list already names it. No commit."""
    v = _vehicle(db, vkey)
    if v is None:
        raise ValueError("no such vehicle")
    if kind not in dict((k, w) for k, w, _x, _e in VPAPER):
        raise ValueError("no such paper")
    if vehicle_rows(db, v, kind):
        raise ValueError("the Renewals list already has this paper -- use Add the paper on its row")
    if not iso_ok(str(valid_till or "")):
        raise ValueError("type the Valid till date from the paper")
    word, every = [(w, e) for k, w, _x, e in VPAPER if k == kind][0]
    rd = remind_days if str(remind_days or "") in [k for k, _w in VREMIND if k] else None
    nid = add_item(db, "%s %s" % (v["name"], word), "Vehicle", valid_till, rd, every, who=who)
    if not vehicle_rows(db, v, kind):                                # the row must read as this vehicle's paper on its page
        raise ValueError("the new row would not show on the vehicle's page")
    return nid


def _safe_back(b, dflt):
    b = str(b or "")
    if b.startswith("/") and not b.startswith("//") and "\\" not in b and len(b) < 300 and not re.search(r"[\s<>\"']", b):
        return b
    return dflt


def _list_back():
    return AR.url_for("renewals") + "#s890list"


CSS1142 = """<style>
.s1142x>td{background:#f3f6fa;border-top:0}
.s1142f{display:flex;flex-direction:column;gap:8px;padding:6px 4px;font-size:14px}
.s1142f .s1142d{display:flex;flex-direction:column;gap:3px;max-width:320px;font-size:13px}
.s1142f input[type=date],.s1142f input[name=pick],.s1142f select{min-height:38px;font:inherit;padding:4px 8px;border:1px solid #9bb3c9;border-radius:6px}
.s1142bs{display:flex;gap:8px;flex-wrap:wrap;align-items:center}.s1142bs .btn{min-height:38px;cursor:pointer}
.s1142bs label.btn input{display:none}.s1142hot{background:#0B5F5F!important;color:#fff!important;border-color:#0B5F5F!important}
.s1142g{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px 16px;max-width:640px}
.s1142g label{display:flex;flex-direction:column;gap:3px;font-size:13px}.s1142g input[readonly]{background:#f2f2ee;min-height:38px;padding:4px 8px;border:1px solid #DEDED8;border-radius:6px}
.s1142on{outline:2px solid #0B5F5F}
</style><script>
function s1142t(i){var e=document.getElementById('s1142x'+i);if(!e){return;}e.hidden=!e.hidden;}
function s1142go(el,h){var f=el.form;if(!f){return;}f.querySelector('input[name=how]').value=h;if(f.reportValidity&&!f.reportValidity()){return;}f.submit();}
function s1142pk(el){var d=el.form.querySelector('.s1142pk');d.hidden=false;var i=d.querySelector('input');if(i){i.focus();}}
function s1142h(el,h){var f=el.form;f.querySelector('input[name=how]').value=h;var b=f.querySelectorAll('.s1142bs .btn');for(var k=0;k<b.length;k++){b[k].classList.remove('s1142on');}var l=el.closest('.btn');if(l){l.classList.add('s1142on');}var p=f.querySelector('.s1142pk');if(p){p.hidden=(h!=='pick');}}
</script>""" """<style>
.s1147d input[type=date]{border:2px solid #b7791f!important;background:#fff8e6}
.s1147row{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:2px 0 6px}
</style>"""                                                          # was S1147: the date box's style


def _s1147_form_was(r, back):                                          # S1717: the panel, under the name S1147 calls
    """The Add the paper panel of one open row: Valid till (filled from the row) + Scan it now / a file / a scanned paper."""
    return ('<form method=post enctype="multipart/form-data" action="%s" class=s1142f>'
            '<input type=hidden name=how value=""><input type=hidden name=back value="%s">'
            '<b style="font-size:15px">The current paper — kept with %s</b>'
            '<div class=muted>The row stays open. Nothing is renewed or closed.</div>'
            '<label class=s1142d>Valid till (as on the paper) <input type=date name=valid_till value="%s" required>'
            '<span class=muted>Filled from the row. Change it only if the paper says another date.</span></label>'
            '<div class=s1142bs><button type=button class="btn s1142hot" onclick="s1142go(this,\'scan\')">Scan it now</button>'
            '<label class=btn>Choose a file / photo<input type=file name=file accept="application/pdf,image/*" onchange="s1142go(this,\'file\')"></label>'
            '<button type=button class=btn onclick="s1142pk(this)">Already scanned — pick it</button></div>'
            '<div class="s1142bs s1142pk" hidden><input name=pick list=s1130bills placeholder="B-0412" style="width:18em">'
            '<button type=button class="btn small" onclick="s1142go(this,\'pick\')">Keep it</button></div>'
            '<div class=muted>Once kept, the paper opens from this row. A newer paper is shown in its place; the older stays on record.</div></form>'
            % (esc(AR.url_for("s1142_keep", item_id=r["id"])), esc(back), esc(r["what"]), esc(r["expires_on"])))


def _vrow_form(v, kind, word, back):
    """Add it here: the vehicle's paper put on the list from its own page."""
    return ('<form method=post enctype="multipart/form-data" action="%s" class=s1142f>'
            '<input type=hidden name=how value="later"><input type=hidden name=back value="%s"><input type=hidden name=kind value="%s">'
            '<b style="font-size:15px">Put the %s’s %s on the Renewals list</b><div class=s1142g>'
            '<label>Vehicle<input value="%s" readonly></label><label>Paper<input value="%s" readonly></label>'
            '<label>Valid till (from the paper)<input type=date name=valid_till required></label>'
            '<label>Remind me before<select name=remind_days>%s</select></label></div>'
            '<div>The paper</div><div class=s1142bs>'
            '<label class=btn><input type=radio name=paperhow value=scan onchange="s1142h(this,\'scan\')">Scan it now</label>'
            '<label class=btn>Choose a file / photo<input type=file name=file accept="application/pdf,image/*" onchange="s1142h(this,\'file\')"></label>'
            '<label class=btn><input type=radio name=paperhow value=pick onchange="s1142h(this,\'pick\')">Already scanned — pick it</label>'
            '<label class="btn s1142on"><input type=radio name=paperhow value=later checked onchange="s1142h(this,\'later\')">Paper later</label></div>'
            '<div class="s1142bs s1142pk" hidden><input name=pick list=s1130bills placeholder="B-0412" style="width:18em"></div>'
            '<div class=s1142bs><button type=submit class="btn s1142hot" style="font-weight:600">Save</button>'
            '<span class=muted>The row appears on the Renewals list (Vehicle) and here, and the 08:42 mail counts it from now.</span></div></form>'
            % (esc(AR.url_for("s1142_vrow", vkey=v["vkey"])), esc(back), esc(kind), esc(v["name"]), esc(word), esc(v["name"]), esc(word),
               "".join('<option value="%s">%s</option>' % (k, w) for k, w in VREMIND)))


def _s1130_row(db, r, d, base, role):                                  # noqa: F811 -- S1142: Add the paper beside Done ✓
    row = _s1142_row_was(db, r, d, base, role)
    try:
        if not may_edit(role, r["grp"]):
            return row
        mark = '<button type=button class="btn small s1130b'
        if row.count(mark) != 1:
            return row
        btn = '<button type=button class="btn small s1142b" onclick="s1142t(\'%d\')">Add the paper</button> ' % r["id"]
        row = row.replace(mark, btn + mark, 1)
        row += '<tr class=s1142x id="s1142x%d" hidden><td colspan=6>%s</td></tr>' % (r["id"], _keep_form(r, _list_back()))
    except Exception as ex:                                          # noqa: BLE001
        print("renewals_one S1142 row: %s" % ex, file=sys.stderr)
    return row


def _s1130_come(db, role, base):                                       # noqa: F811 -- S1142: its style and script, once
    return _s1142_come_was(db, role, base) + CSS1142


def _vback(v):
    try:
        return AR.url_for("s1120_vehicle", vkey=v["vkey"])
    except Exception:                                                # noqa: BLE001
        return _list_back()


def _pid(p):
    return p.get("row")["id"] if p.get("row") is not None else None


def vcell(p, v):
    """The vehicle page's last cell: Add the paper + Done ✓ (as S1131 drew it) on a row; Add it here when the list has none."""
    if not may_edit(_role(), "Vehicle"):
        return ""
    if p.get("row") is not None:
        return ('<button type=button class=btn onclick="s1142t(\'%d\')" style="margin:0 8px 4px 0">Add the paper</button>'
                '<a href="%s#s1130x%d" style="font-weight:600">Done ✓</a>' % (_pid(p), esc(AR.url_for("renewals", all=1)), _pid(p)))
    return ('<button type=button class=btn onclick="s1142t(\'n%s\')" style="margin:0 8px 4px 0">Add it here</button>'
            '<a href="%s" class=sub>Renewals ›</a>' % (esc(p.get("key")), esc(AR.url_for("renewals"))))


def vrow(p, v):
    """The folded row under a vehicle paper: the keep panel, or the Add it here form."""
    if not may_edit(_role(), "Vehicle"):
        return ""
    word = dict((k, w) for k, w, _x, _e in VPAPER).get(p.get("key"))
    if word is None:
        return ""
    if p.get("row") is not None:
        inner, rid = _keep_form(p["row"], _vback(v)), str(_pid(p))
    else:
        inner, rid = _vrow_form(v, p["key"], word, _vback(v)), "n" + p["key"]
    return '<tr class=s1142x id="s1142x%s" hidden><td colspan=4>%s</td></tr>' % (esc(rid), inner)


def vfoot():
    """Once under the vehicle page's papers: the style, the script and the pick list of scanned papers."""
    if not may_edit(_role(), "Vehicle"):
        return ""
    return CSS1142 + _picklist(AR.get_db())


def _keep_scan_page(item_id, back):
    db = AR.get_db()
    r = db.execute("SELECT * FROM renewal_item WHERE id=?", (item_id,)).fetchone()
    cfg = {"title": "Renewal paper — %s" % r["what"], "uploadUrl": AR.url_for("s1130_paper_add", item_id=item_id), "fileField": "file",
           "uploadFields": {}, "nameBase": "Renewal_%d" % item_id, "backUrl": back, "allowIdCard": False, "allowBatch": False}
    widget_url = AR.url_for("scanner_widget_js") + "?v=" + str(AR._widget_version())
    return AR.page(AR.SCAN_TPL, config=cfg, widget_url=widget_url)


def post_keep(item_id):
    from flask import abort, redirect, request
    db = AR.get_db()
    r = db.execute("SELECT grp FROM renewal_item WHERE id=? AND closed=0", (item_id,)).fetchone()
    if r is None:
        abort(404)
    if not may_edit(_role(), r["grp"]):
        abort(403)
    f = request.form
    back = _safe_back(f.get("back"), _list_back())
    how = f.get("how") or ""
    name = ""
    try:
        bill = find_paper(db, f.get("pick")) if how == "pick" else None
        name = _save_file(request.files.get("file")) if how == "file" else ""
        try:
            keep_paper(db, item_id, f.get("valid_till"), how, file=name, bill=bill, who=_who())
            db.commit()
        except Exception:
            db.rollback()
            _drop(name)
            raise
    except ValueError as ex:
        return "Not saved: %s" % esc(ex), 400
    _state_quiet(db)
    if how == "scan":
        return redirect(AR.url_for("s1142_scan", item_id=item_id, back=back))
    return redirect(back)


def get_keep_scan(item_id):
    from flask import abort, request
    db = AR.get_db()
    r = db.execute("SELECT grp FROM renewal_item WHERE id=?", (item_id,)).fetchone()
    if r is None:
        abort(404)
    if not may_edit(_role(), r["grp"]):
        abort(403)
    return _keep_scan_page(item_id, _safe_back(request.args.get("back"), _list_back()))


def post_vrow(vkey):
    from flask import abort, redirect, request
    db = AR.get_db()
    if not may_edit(_role(), "Vehicle"):
        abort(403)
    f = request.form
    v = _vehicle(db, vkey)
    if v is None:
        abort(404)
    back = _safe_back(f.get("back"), _vback(v))
    how = f.get("how") if f.get("how") in KEEP_HOW else "later"
    name = ""
    try:
        bill = find_paper(db, f.get("pick")) if how == "pick" else None
        name = _save_file(request.files.get("file")) if how == "file" else ""
        if how == "file" and not name:
            raise ValueError("choose a file or a photo, or choose Paper later")
        try:
            nid = add_vehicle_row(db, vkey, f.get("kind"), f.get("valid_till"), f.get("remind_days"), who=_who())
            add_paper(db, nid, file=name, bill=bill, who=_who())
            db.commit()
        except Exception:
            db.rollback()
            _drop(name)
            raise
    except ValueError as ex:
        return "Not saved: %s" % esc(ex), 400
    _state_quiet(db)
    if how == "scan":
        return redirect(AR.url_for("s1142_scan", item_id=nid, back=back))
    return redirect(back)


def _s1142_mount(app, lr):
    app.add_url_rule("/renewals/one/keep/<int:item_id>", "s1142_keep", lr(post_keep), methods=["POST"])
    app.add_url_rule("/renewals/one/keep/<int:item_id>/scan", "s1142_scan", lr(get_keep_scan))
    app.add_url_rule("/renewals/one/vrow/<vkey>", "s1142_vrow", lr(post_vrow), methods=["POST"])
    app.jinja_env.globals.update(s1142_vcell=_wrap(vcell), s1142_vrow=_wrap(vrow), s1142_vfoot=_wrap(vfoot))


# ====================================================================================================== S1143_RENEWALS_VEHICLES_LINK
# His word 18:45 IST 06-Dec-2026: from his portal he goes Scan app -> Renewals -> the vehicles. The Renewals list now opens with one
# "Vehicles ›" link (the owner only: the vehicles' papers are his) to the Vehicles page (rm.py, S1120). Nothing else of the page moves;
# with R&M absent the link is simply not drawn.
K_VLINK = "S1143"


def section_top(show_all=False):                                       # noqa: F811 -- S1143: the Vehicles link above the list
    h = _s1143_top_was(show_all)
    try:
        if _role() != "owner":
            return h
        href = AR.url_for("s1120_vehicles")
    except Exception:                                                # noqa: BLE001
        return h
    return ('<p id=s1143v style="margin:0 0 12px"><a class="btn small" href="%s" style="font-weight:600">Vehicles ›</a> '
            '<span class=muted>each car and two-wheeler: its papers, battery, fuel</span></p>' % esc(href)) + h


# ====================================================================================================== S1147_SAVE_THE_DATE
# His 19:30 IST 06-Dec-2026: papers added to the Vento's RC and insurance, but their new dates were not taken -- in the Add the paper
# panel a file saves as soon as it is picked, and the date box above it (filled with the row's old date) went unnoticed on the phone;
# with the paper kept there was no way to change the date without adding a paper again. Now: the date box comes first, highlighted,
# with "Save the date" beside it -- the row's date corrected alone, no paper needed (S1142's fix_expiry: kept in renewal_fix, the
# reminder cadence afresh, the row still open). Nothing else of the panel or the doors changes.
K_DATE = "S1147"
# its "date" in KEEP_HOW and its style in CSS1142: where those are set (S1717, written once)
_S1147_AFTER = '<span class=muted>Filled from the row. Change it only if the paper says another date.</span></label>'


def _keep_form(r, back):                                               # noqa: F811 -- S1147: Save the date beside the date box
    h = _s1147_form_was(r, back)
    try:
        if h.count(_S1147_AFTER) != 1 or h.count("<label class=s1142d>") != 1:
            return h
        h = h.replace("<label class=s1142d>", "<label class=\"s1142d s1147d\">", 1)
        return h.replace(_S1147_AFTER, _S1147_AFTER +
                         '<div class=s1147row><button type=button class="btn s1147b" onclick="s1142go(this,\'date\')">Save the date</button>'
                         '<span class=muted>First check this date against the paper. Changed it? Save the date — no paper needed.</span></div>', 1)
    except Exception as ex:                                          # noqa: BLE001
        print("renewals_one S1147 form: %s" % ex, file=sys.stderr)
        return h


# ------------------------------------------------------------------------------------------------------------- CLI
def _selfcheck():
    ok = True

    def c(name, cond):
        nonlocal ok
        ok = ok and bool(cond)
        print(("ok   " if cond else "FAIL ") + name)
    c("mask cuts a long number to its last 4", mask("licence 141167 x") == "licence …1167 x")
    c("mask cuts a registration", mask("UP25 AB 0997 insurance") == "…0997 insurance")
    c("mask leaves a date and a 4-digit year", mask("valid till 04-12-2027 and 2026-12-05") == "valid till 04-12-2027 and 2026-12-05")
    c("mask leaves a date followed by a digit", mask("Expires 04-12-2027 1 year 2027 1234") == "Expires 04-12-2027 1 year 2027 1234")
    c("mask cuts a number printed in groups (Aadhaar-style, a card with dashes)", mask("no 1234 5678 9012 card 4111-1111-1111-1234") == "no …9012 card …1234")
    c("today is IST", today() == (datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)).date())
    c("dates_in reads dd-Mon-yyyy and dd/mm/yyyy", dates_in("valid till 04/12/2027 and Expires 13-Aug-2029") == ["2027-12-04", "2029-08-13"])
    c("remind: passport 365", remind_for("Manoj passport renewal", "Personal") == 365)
    c("remind: vehicle insurance 30", remind_for("TVS Star City insurance renewal", "Vehicle") == 30)
    c("remind: PUC 7", remind_for("Vento PUC", "Vehicle") == 7)
    c("remind: RC 45", remind_for("VW Vento registration (RC) renewal", "Vehicle") == 45)
    c("remind: arms licence 45", remind_for("Arms licence renewal - Manoj", "Personal") == 45)
    c("add_months end of month", add_months(datetime.date(2027, 1, 31), 1) == datetime.date(2027, 2, 28))
    c("gap: 7 -> 1, 21 -> 3, 45 -> 7, passport far -> 30", (gap_for(5, 45), gap_for(20, 45), gap_for(40, 45), gap_for(200, 365)) == (1, 3, 7, 30))
    c("guess_group vehicle / personal / civic / nk", (guess_group("VW Vento insurance"), guess_group("Bhawna passport renewal"),
                                                     guess_group("Nagar Nigam renewal - Clinic"), guess_group("Marg ERP licence")) ==
      ("Vehicle", "Personal", "Civic", "NK Pathology"))
    print("renewals_one %s selfcheck: %s" % (VERSION, "OK" if ok else "FAILED"))
    return 0 if ok else 1


# ============================================================================================== S1262_NAMIT_INSURANCE_WA
# S1262 (Scan App S684, 13-Dec-2026; his FINAL 19:43 12-Dec on mock-up HgW88RiUnNPrFeGxXU61VB, his word 13:14 13-Dec): the scooty and the
# bike's insurance -- a WhatsApp to Namit on Variety Stationers' number from the reception phone, one month before the expiry and again
# 7 days before, with no tap from anyone. Cars stay on the Renewals list as now. The message goes through the pharmacy chat's door
# /root/finance/reception_phone_queue.py (S1261: kind 'renewal', caller 'renewals_one'; 08:00-20:59 IST only). Each stage is sent once
# per expiry date (table renewal_wa); a renewed paper (a new date) starts again. Switch renewal_wa.on -- OFF until his tap on the
# Switches card. CLI: --wa <assets.db> (the hourly run, 09:23-20:23) | --wa-check <assets.db> (reads only; what is due, no sending).
S1262 = "S1262"
WA_KEY_S1262 = "renewal_wa.on"
WA_VEH_S1262 = ("scooty", "bike")
WA_VENDOR_S1262 = "Variety Stationers"
WA_RPQ_S1262 = os.environ.get("RECEPTION_PHONE_QUEUE", "/root/finance/reception_phone_queue.py")
WA_DDL_S1262 = ("CREATE TABLE IF NOT EXISTS renewal_wa(item_id INTEGER NOT NULL, stage TEXT NOT NULL, expires_on TEXT NOT NULL, at TEXT NOT NULL, "
                "msg_id INTEGER, status TEXT NOT NULL DEFAULT '', PRIMARY KEY(item_id, stage, expires_on))")
WA_WHAT_S1262 = ("Scooty and bike insurance: a WhatsApp to Namit (Variety Stationers) from the reception phone, "
                 "1 month and 7 days before the expiry. Cars stay on the Renewals list.")


def s1262_on(db):
    try:
        r = db.execute("SELECT value FROM settings WHERE key=?", (WA_KEY_S1262,)).fetchone()
    except sqlite3.Error:
        return False
    return bool(r) and str(r[0] or "").strip().lower() in ("on", "1", "yes", "true")


def s1262_number(db):
    """Variety Stationers' phone from the Vendors page (read only); never printed."""
    try:
        for r in db.execute("SELECT name, phone FROM vendors WHERE phone IS NOT NULL AND phone<>'' ORDER BY id"):
            if re.match(r"\s*variety\b", r[0] or "", re.I):
                return r[1] or ""
    except sqlite3.Error:
        pass
    return ""


def s1262_stage(exp_iso, on):
    """('1m' | '7d' | None, days left): '1m' from one month before the expiry; '7d' inside the last 7 days; nothing once expired."""
    exp = datetime.date.fromisoformat(exp_iso)
    d = (exp - on).days
    if d < 0:
        return None, d
    if d <= 7:
        return "7d", d
    if on >= add_months(exp, -1):
        return "1m", d
    return None, d


def s1262_text(v, r, stage, d):
    name = v["name"] + ((" (%s)" % v["model"]) if v["model"] else "")
    l4 = (v["last4"] or r["last4"] or "").strip()
    reg = (", gaadi no. …%s" % l4) if l4 else ""
    left = "lagbhag 1 mahina baaki hai" if stage == "1m" else ("aaj aakhri din hai" if d == 0 else "sirf %d din baaki hain" % d)
    return ("Namaste Namit ji,\nDr Manoj Agarwal Clinic: hamari %s%s ka insurance %s ko khatam ho raha hai — %s.\n"
            "Kripya renewal karwa dein aur nayi policy bhej dein.\nDhanyavaad." % (name, reg, dmy(r["expires_on"]), left))


def s1262_due(db, on=None):
    """[(row, vehicle, stage, days)] still to send: the scooty's and the bike's open insurance rows, each stage once per expiry date."""
    on = on or today()
    out = []
    for vk in WA_VEH_S1262:
        v = _vehicle(db, vk)
        if v is None:
            continue
        for r in vehicle_rows(db, v, "ins"):
            st, d = s1262_stage(r["expires_on"], on)
            if st and not db.execute("SELECT 1 FROM renewal_wa WHERE item_id=? AND stage=? AND expires_on=?", (r["id"], st, r["expires_on"])).fetchone():
                out.append((r, v, st, d))
    return out


def _s1262_queue_mod():
    import importlib.util as _u
    s = _u.spec_from_file_location("reception_phone_queue", WA_RPQ_S1262)
    q = _u.module_from_spec(s)
    s.loader.exec_module(q)
    return q


def s1262_run(db_path, on=None, now_dt=None, out=print):
    """The hourly run. Switch off -> nothing. A refusal (hours, busy, off, no number) records nothing: the next run tries again."""
    db = sqlite3.connect(db_path, timeout=30)
    db.row_factory = sqlite3.Row
    try:
        db.execute(WA_DDL_S1262)
        db.commit()
        if not s1262_on(db):
            out("renewal_wa %s: switched OFF -- nothing sent" % S1262)
            return 0
        due = s1262_due(db, on)
        if not due:
            out("renewal_wa %s: nothing due" % S1262)
            return 0
        num, q = s1262_number(db), _s1262_queue_mod()
        for r, v, st, d in due:
            kw = {"now": now_dt} if now_dt is not None else {}
            res = q.queue(kind="renewal", vendor=WA_VENDOR_S1262, to=num, text=s1262_text(v, r, st, d), caller="renewals_one", **kw)
            if res.get("ok"):
                db.execute("INSERT OR IGNORE INTO renewal_wa(item_id, stage, expires_on, at, msg_id, status) VALUES(?,?,?,?,?,?)",
                           (r["id"], st, r["expires_on"], now_s(), res.get("id"), res.get("status") or ""))
                db.commit()
                out("renewal_wa %s: %s insurance (%s, %s) queued as message %s%s" % (S1262, v["name"], dmy(r["expires_on"]), st, res.get("id"),
                                                                                    " (already)" if res.get("already") else ""))
            else:
                out("renewal_wa %s: %s insurance (%s, %s) NOT queued: %s" % (S1262, v["name"], dmy(r["expires_on"]), st, res.get("error")))
        return 0
    finally:
        db.close()


def s1262_check(db_path, on=None):
    """Reads only: the switch, whether a number is there (not shown), each two-wheeler's insurance row and its next WhatsApp."""
    db = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        on = on or today()
        lines = ["switch %s · Variety's number %s" % ("ON" if s1262_on(db) else "OFF", "there" if re.sub(r"\D", "", s1262_number(db)) else "MISSING")]
        for vk in WA_VEH_S1262:
            v = _vehicle(db, vk)
            if v is None:
                lines.append("%s: no such vehicle" % vk)
                continue
            rs = vehicle_rows(db, v, "ins")
            if not rs:
                lines.append("%s: no insurance row on the Renewals list" % v["name"])
            for r in rs:
                exp = datetime.date.fromisoformat(r["expires_on"])
                st, d = s1262_stage(r["expires_on"], on)
                nxt = ("due now (%s)" % st) if st else ("next on %s" % dmy(add_months(exp, -1).isoformat()) if d > 7 else "expired")
                lines.append("%s insurance till %s -- %s" % (v["name"], dmy(r["expires_on"]), nxt))
        return lines
    finally:
        db.close()


def init(ar):                                                         # noqa: F811  (S1262: re-bound -- the old mount, then the switch's words)
    v = _s1262_init_old(ar)
    try:
        import switches as _sw1262
        _sw1262.register(WA_KEY_S1262, "Insurance WhatsApp to Namit", "Machines, vehicles & repairs", WA_WHAT_S1262, "off")
    except Exception as ex:                                          # noqa: BLE001
        print("renewals_one S1262: the switch was not described on the card (%r)" % ex, file=sys.stderr)
    return v


if __name__ == "__main__" and sys.argv[1:2] in (["--wa"], ["--wa-check"]):
    if len(sys.argv) < 3:
        print("usage: renewals_one.py --wa | --wa-check <assets.db>")
        sys.exit(2)
    if sys.argv[1] == "--wa":
        sys.exit(s1262_run(sys.argv[2]))
    print("\n".join(s1262_check(sys.argv[2])))
    sys.exit(0)


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) >= 2 and a[0] == "--ensure":
        t, n = ensure_path(a[1])
        print("renewals_one %s: tables ready (%s); open items %d" % (VERSION, ", ".join(t), n))
    elif len(a) >= 2 and a[0] == "--state":
        db = sqlite3.connect(a[1], timeout=20)
        db.row_factory = sqlite3.Row
        ensure(db)
        wrote = write_state(db, a[2] if len(a) > 2 else None)
        print("renewals_one %s: state file %s (%d items)" % (VERSION, "written" if wrote else "NOT written (folder absent)", len(state_items(db))))
        db.close()
    elif a[:1] == ["--selfcheck"]:
        sys.exit(_selfcheck())
    else:
        print(__doc__)
