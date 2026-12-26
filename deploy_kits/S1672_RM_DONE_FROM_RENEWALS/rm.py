#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rm.py -- S1059_RM_CORE (D1217, D1219; the owner's word 08:22 IST 02-Dec-2026: the mock-up v2 is FINAL).

THE OWNER'S RULINGS (S595_RM_FINAL_PLAN s1; mock-up v2 FINAL, six screens)
    ONE Repair & Maintenance section in the scan app -- every fix and upkeep, every trade. Construction work stays its own
    section; R&M is never Clinic equipment (that makes an asset purchase). A JOB is one problem attended: trade, where, date,
    who attended, its paper(s), the FINAL amount beside the printed total (never silently overwritten), paid / unpaid, for
    whom (Clinic / Dr MK personal / NK Pathology), an optional machine, a note, "repeat every N months". Contractors and
    technicians: one list for every trade, SEVERAL contacts each, Call and WhatsApp buttons as the films supplier's (wa.me
    for a ten-digit mobile, Call only for a landline); ready messages open on the tapping phone and the tap is recorded.
    NO SERVER-SIDE SENDING (the parent's /root/wa is not touched). No back-fill: the section starts at B-0368 (RM-0001).

WHAT THIS FILE IS (K1 of four)
    A part of the asset app (asset_register.py), mounted by one guarded hook at its foot (the S1059 block): if this file is
    absent or cannot load, the app runs exactly as before -- the bar's tile and the desk's choice give nothing. Its tables
    come from its own ensure(db) (additive, idempotent):
        rm_job          a job: title, trade, place, what was done, date of work, who attended (rm_person), machine (an
                        assets row, with its created_at fingerprint), for whom, final amount, paid (mode + date), repeat
                        every N months, the job it is "done again" of, a note, the "to confirm" line, made / changed
        rm_job_paper    a job's papers: bill id + its created_at fingerprint (S557's rule), role estimate / bill / receipt;
                        ONE live job per paper (a unique index); a mistake is voided, never deleted
        rm_person       a contractor / technician: name, trade(s), what they do, usual for, note
        rm_contact      several per person: name, role, phone (in the database only -- F-185)
        rm_msg          every Call / WhatsApp tap: who, when, which contact, which job, which message
        rm_audit        every change
    THE MONEY: a job's printed total = its bills' totals when it has a bill, else its estimates' (an estimate followed by
    its bill is counted ONCE); receipts pay, they never count. Its spend = the final amount when one is typed, else the
    printed total. Diesel is NOT here (K3: fuel, apart).
    THE PAPER'S PLACE (the desk's Save, sorting_desk's S1059 part): For whom = Clinic -> the clinic lane, group 'rm'
    (clinic_papers keeps it apart from the consumables); Dr MK personal -> his expense lane; NK Pathology -> the lab lane.
    The accountants' pack therefore takes them as it takes those lanes today (K4 tells the parent: R&M = clinic repairs).
    Addresses (the /scanapp prefix is added by the app's middleware):
        GET  /rm                    the section: open jobs, papers not yet a job, by month, recurring upkeep
        GET  /rm/job/<id>           the job card;  POST: save it
        GET  /rm/job/new            a new job (?again=<id>: "Done again -- new job");  POST: make it
        POST /rm/join               a paper the desk sent to R&M joins a job
        GET  /rm/people             contractors & technicians;  POST: add a person
        GET  /rm/people/<id>        a person's page;  POST: edit, a contact added / changed / removed
        POST /rm/tap                a Call / WhatsApp tap: recorded, then the phone's own tel: / wa.me opens
        GET  /rm/view               his view (the owner only): by month, trade, person, machine, place
    Who: the owner sees everything. A manager (Shavez) sees the section WITHOUT the Dr MK personal jobs, and only while the
    switch rm.on is ON (absent = OFF; a row on the owner's Switches card). Reception never (the app's checker gate). A
    manager's change of For whom, or a final amount that differs from the paper, carries "to confirm" until the owner saves.

THE FIRST ENTRIES (the installer's data step, once: python3 rm.py --first <assets.db>; done-key rm.first_s1059)
    The machine record "Genset — Eicher 15 kVA"; RM-0001 from B-0368 through the desk's own Save (estimate slip, Machines &
    equipment, Generator room, Agarwal Associates, final Rs 5,200, Clinic, not yet paid, repeat 6 months). Made only when
    B-0368 is exactly as read on 02-Dec (that supplier, printed Rs 5,593, not yet sorted, on no job); else NOTHING is written
    and the reason is printed. Agarwal Associates goes on the list with NO contact numbers -- he types them (F-185).
"""
import datetime
import json
import re
import sqlite3
import sys
import time
import urllib.parse

from flask import abort, flash, g, get_flashed_messages, redirect, render_template_string, request, url_for
from markupsafe import Markup

VERSION = "S1059"
K4 = "S1077"                  # S1077_FUEL_PAGE: tank % only, a scan for the slip, English for the owner
K3 = "S1072"                  # S1072_RM_DIESEL: the genset diesel log (fuel -- never a repair)
K2 = "S1068"                  # S1068_RM_UPKEEP: a repeating job is ONE item on the Renewals list (renewals_one's own functions)
AR = None                     # the asset app's module, handed in by init()
TODAY = None                  # the walk sets a made-up day here
MOUNTED = False
SWITCH = "rm.on"
FIRST_KEY = "rm.first_s1059"
OFF_LINE = "Repair & maintenance opens for you when Dr Manoj switches it on."
CLINIC_NAME = "Dr Manoj Agarwal Clinic, Bareilly"

TRADES = (("electrical", "Electrical"), ("plumbing", "Plumbing"), ("carpentry", "Carpentry"), ("painting", "Painting"),
          ("civil", "Civil / masonry"), ("machine", "Machines & equipment"), ("ac", "AC & cooling"), ("misc", "Miscellaneous"))
TRADE_WORD = dict(TRADES)
PLACES = ("Generator room", "OPD", "Procedure room", "Reception", "Waiting area", "Lab (NK Pathology)", "Terrace / outside",
          "Residence (Dr MK personal)")
FOR_WHOM = (("clinic", "Clinic"), ("mk", "Dr MK personal"), ("nk", "NK Pathology"))
FW_WORD = dict(FOR_WHOM)
PAID = (("", "Not yet"), ("cash", "Paid — cash"), ("bank", "Paid — Bank / UPI"), ("cheque", "Paid — cheque"))
PAID_WORD = dict(PAID)
ROLES = (("estimate", "Estimate slip"), ("bill", "Bill"), ("receipt", "Receipt"), ("paper", "Paper"))
ROLE_WORD = dict(ROLES, credit_note="Credit note")             # a credit note: kept with its job, counted nowhere, pays nothing
MSGS = (("call", "Bulane ka message"), ("due", "Service due — reminder"), ("paid", "Payment ho gaya"), ("own", "Khud likhein"))
MSG_WORD = dict(MSGS)
NOT_JOB = ("receipt", "statement", "credit_note")     # filed with the R&M bill they pay / lower -- never a job of their own, never spend

DDL = (
    "CREATE TABLE IF NOT EXISTS rm_job(id INTEGER PRIMARY KEY, title TEXT NOT NULL DEFAULT '', trade TEXT NOT NULL DEFAULT '', "
    "place TEXT NOT NULL DEFAULT '', what TEXT NOT NULL DEFAULT '', work_date TEXT, person_id INTEGER, asset_id INTEGER, "
    "asset_created_at TEXT NOT NULL DEFAULT '', for_whom TEXT NOT NULL DEFAULT '', final_amount REAL, paid_mode TEXT NOT NULL DEFAULT '', "
    "paid_on TEXT, repeat_months INTEGER, again_of INTEGER, note TEXT NOT NULL DEFAULT '', confirm TEXT NOT NULL DEFAULT '', "
    "made_from INTEGER, made_by TEXT, made_at TEXT, changed_by TEXT, changed_at TEXT, voided_at TEXT NOT NULL DEFAULT '', "
    "voided_by TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS rm_job_paper(id INTEGER PRIMARY KEY, job_id INTEGER NOT NULL, bill_id INTEGER NOT NULL, "
    "bill_created_at TEXT NOT NULL DEFAULT '', role TEXT NOT NULL DEFAULT 'paper', added_by TEXT, added_at TEXT, "
    "voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '')",
    "CREATE UNIQUE INDEX IF NOT EXISTS rm_job_paper_live ON rm_job_paper(bill_id) WHERE voided_at=''",
    "CREATE TABLE IF NOT EXISTS rm_person(id INTEGER PRIMARY KEY, name TEXT NOT NULL, trades TEXT NOT NULL DEFAULT '', "
    "does TEXT NOT NULL DEFAULT '', usual_for TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '', active INTEGER NOT NULL DEFAULT 1, "
    "added_by TEXT, added_at TEXT, changed_by TEXT, changed_at TEXT)",
    "CREATE TABLE IF NOT EXISTS rm_contact(id INTEGER PRIMARY KEY, person_id INTEGER NOT NULL, name TEXT NOT NULL DEFAULT '', "
    "role TEXT NOT NULL DEFAULT '', phone TEXT NOT NULL DEFAULT '', sort INTEGER NOT NULL DEFAULT 0, active INTEGER NOT NULL DEFAULT 1, "
    "added_by TEXT, added_at TEXT)",
    "CREATE TABLE IF NOT EXISTS rm_msg(id INTEGER PRIMARY KEY, at TEXT NOT NULL, who TEXT, person_id INTEGER, contact_id INTEGER, "
    "job_id INTEGER, msg TEXT NOT NULL DEFAULT '', channel TEXT NOT NULL DEFAULT 'wa')",
    "CREATE TABLE IF NOT EXISTS rm_audit(id INTEGER PRIMARY KEY, at TEXT NOT NULL, who TEXT, job_id INTEGER, action TEXT NOT NULL, detail TEXT)",
    # S1068: a repeating job <-> its item on the Renewals list (renewal_item); one live link per job; a link moves when the item is renewed
    "CREATE TABLE IF NOT EXISTS rm_renewal(id INTEGER PRIMARY KEY, job_id INTEGER NOT NULL, item_id INTEGER NOT NULL, made_at TEXT, "
    "voided_at TEXT NOT NULL DEFAULT '')",
    "CREATE UNIQUE INDEX IF NOT EXISTS rm_renewal_live ON rm_renewal(job_id) WHERE voided_at=''",
    # S1072: a diesel refill of a machine (the genset): fuel, NEVER a repair -- its own table, counted apart
    "CREATE TABLE IF NOT EXISTS rm_fuel(id INTEGER PRIMARY KEY, asset_id INTEGER NOT NULL, asset_created_at TEXT NOT NULL DEFAULT '', "
    "day TEXT NOT NULL, litres REAL NOT NULL, rupees REAL NOT NULL, tank_before INTEGER, tank_after INTEGER, source TEXT NOT NULL DEFAULT '', "
    "slip_file TEXT NOT NULL DEFAULT '', by_whom TEXT, by_role TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '')",
)
TABLES = ('rm_job', 'rm_job_paper', 'rm_person', 'rm_contact', 'rm_msg', 'rm_audit', 'rm_renewal', 'rm_fuel', 'rm_vehicle', 'rm_vreading', 'rm_vfuel', 'rm_logrenewal')    # S1059 + S1120's vehicles + S1213's link (S789 fold: the final value once)


class Refused(Exception):
    pass


# ---------------------------------------------------------------------------------------------- the database's part


def ensure_at_mount(db_path, tries=3, wait=1.0, timeout=3):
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
    print("rm: the database stayed locked at mount; its tables are left to the installer's data step", file=sys.stderr)
    return False


# ---------------------------------------------------------------------------------------------- small helpers
def _today():
    return TODAY or datetime.date.today()


# S789 fold: the first _who(), bound once under the name the layer after it calls
def _who_s1059():
    try:
        return g.user["display_name"] or g.user["username"]
    except Exception:                                                # noqa: BLE001
        return ""


def _role():
    try:
        return g.user["role"] or ""
    except Exception:                                                # noqa: BLE001
        return ""


def _owner():
    return _role() == "owner"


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


def switch_on(db):
    return (_setting(db, SWITCH, "off") or "").strip().lower() == "on"


def may_see(db, role=None):
    """The owner always; a manager only while rm.on is ON; anyone else never."""
    role = _role() if role is None else role
    return role == "owner" or (role == "manager" and switch_on(db))


def _amount(v):
    """'5,200' / 'Rs 5200' / '5200.50' -> float; '' -> None; anything else -> Refused."""
    s = str(v if v is not None else "").strip()
    s = re.sub(r"(?i)^(rs\.?|inr|₹)\s*", "", s).replace(",", "").strip()
    if not s:
        return None
    try:
        x = float(s)
    except ValueError:
        raise Refused("The amount “%s” is not a number." % str(v)[:20])
    if x < 0 or x > 10000000:
        raise Refused("The amount “%s” is out of range." % str(v)[:20])
    return round(x, 2)


def _int(v, lo=0, hi=10 ** 9):
    try:
        x = int(str(v).strip())
    except (TypeError, ValueError):
        return None
    return x if lo <= x <= hi else None


def iso(s):
    """dd-mm-yyyy / yyyy-mm-dd / dd/mm/yy -> 'yyyy-mm-dd'; '' -> None; not understood -> Refused."""
    s = str(s or "").strip()
    if not s:
        return None
    m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    else:
        m = re.match(r"^(\d{1,2})[-/.](\d{1,2})[-/.](\d{2}|\d{4})$", s)
        if not m:
            raise Refused("The date “%s” is not understood — write it as dd-mm-yyyy." % s[:20])
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if y < 100:
            y += 2000
    try:
        return datetime.date(y, mo, d).isoformat()
    except ValueError:
        raise Refused("The date “%s” is not a real day." % s[:20])


def dmy(s):
    s = str(s or "")[:10]
    return ("%s-%s-%s" % (s[8:10], s[5:7], s[0:4])) if re.match(r"^\d{4}-\d{2}-\d{2}$", s) else ""


def due_after(iso_d, n):
    """add_months, or None for a date that cannot be read (an old paper's date): such a job shows no due date, never an error."""
    try:
        return add_months(iso_d, n)
    except (ValueError, TypeError):
        return None


def add_months(iso_d, n):
    d = datetime.date.fromisoformat(iso_d[:10])
    m = d.month - 1 + int(n)
    y, m = d.year + m // 12, m % 12 + 1
    last = [31, 29 if (y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
    return datetime.date(y, m, min(d.day, last)).isoformat()


def rs(x):
    """Indian grouping, whole rupees: 'Rs 5,200'; None -> '—'."""
    if x is None:
        return "—"
    n = int(round(abs(float(x))))
    s = str(n)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head)
        s = head + "," + tail
    return ("-" if float(x) < 0 else "") + "Rs " + s


def _txt(v, n=200):
    return re.sub(r"\s+", " ", str(v or "")).strip()[:n]


def job_no(jid):
    return "RM-%04d" % int(jid)


def _audit(db, job_id, action, detail):
    db.execute("INSERT INTO rm_audit(at, who, job_id, action, detail) VALUES(?,?,?,?,?)",
               (_now(), _who() or "system", job_id, action, json.dumps(detail or {}, ensure_ascii=False)[:1500]))


# phones -- the films supplier's own rules (xray_film.py, S688): +91 only before a ten-digit mobile; else dialled as typed
def phone(v):
    s = str(v or "").strip()
    if not s:
        return ""
    if not re.match(r"^\+?[\d\s\-()]{6,24}$", s):
        raise Refused("The number “%s” is not a phone number." % ("x" * min(len(s), 6)))
    d = re.sub(r"\D", "", s)
    if len(d) == 12 and d.startswith("91") and d[2] in "6789":
        d = d[2:]
    if not 8 <= len(d) <= 13:
        raise Refused("A phone number has 8 to 13 digits.")
    return d


def is_mobile(d):
    d = str(d or "")
    return len(d) == 10 and d.isdigit() and d[0] in "6789"


def tel_href(d):
    return ("tel:+91" + d) if is_mobile(d) else ("tel:" + str(d or ""))


def wa_href(d, text=""):
    if not is_mobile(d):
        return None
    return "https://wa.me/91" + d + (("?text=" + urllib.parse.quote(text)) if text else "")


# ---------------------------------------------------------------------------------------------- reading
def _bill(db, bid):
    return db.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()


def _stamp(b):
    return (b["stamp_no"] if b and b["stamp_no"] else ("#%d" % b["id"])) if b else ""


def on_rm_place(b, fw):
    """Is this paper still where an R&M paper of a job FOR fw sits? Clinic: the clinic lane, group 'rm'; Dr MK: his expense lane,
    no group; NK: the lab lane, no group. A paper a person has placed elsewhere since is not counted on the job (cold review M2)."""
    lane, sg = (b["lane"] or "clinic"), (b["subgroup"] or "")
    return {"clinic": lane == "clinic" and sg == "rm", "mk": lane == "owner_expense" and not sg,
            "nk": lane == "lab_purchase" and not sg}.get(fw or "", False) and b["status"] != "rejected" and not b["page_of"]


def _links(db, jid):
    out = []
    for l in db.execute("SELECT * FROM rm_job_paper WHERE job_id=? AND voided_at='' ORDER BY id", (jid,)).fetchall():
        b = _bill(db, l["bill_id"])
        if b is not None and (b["created_at"] or "") == (l["bill_created_at"] or ""):
            out.append((l, b))
    return out


def papers_of(db, jid):
    """The job's live papers whose fingerprint still matches (S557's rule) AND that are still on R&M: [(link row, bill row)]."""
    j = db.execute("SELECT for_whom FROM rm_job WHERE id=?", (jid,)).fetchone()
    fw = j[0] if j else ""
    return [(l, b) for l, b in _links(db, jid) if on_rm_place(b, fw)]


def elsewhere_of(db, jid):
    """Linked papers a person has placed elsewhere since (shown on the card, never counted)."""
    j = db.execute("SELECT for_whom FROM rm_job WHERE id=?", (jid,)).fetchone()
    fw = j[0] if j else ""
    return [(l, b) for l, b in _links(db, jid) if not on_rm_place(b, fw)]


def _s560_paid(db, ids):
    """A bill of the job paid through the desk's own payment record (S560: a receipt, a statement, 'Paid?' on a bill)."""
    if not ids:
        return False
    try:
        return db.execute("SELECT 1 FROM paper_payment_bill pb JOIN paper_payment pp ON pp.id=pb.payment_id WHERE pb.bill_id IN (%s) "
                          "AND pb.voided_at='' AND pp.voided_at='' LIMIT 1" % ",".join("?" * len(ids)), ids).fetchone() is not None
    except sqlite3.Error:
        return False


def printed(db, jid, papers=None):
    """The printed total: the bills' when the job has a bill, else the estimates', else any other paper's; receipts never."""
    ps = papers if papers is not None else papers_of(db, jid)
    for want in (("bill",), ("estimate",), ("paper",)):
        sel = [b for l, b in ps if l["role"] in want and b["total_amount"] is not None]
        if sel:
            return round(sum(float(b["total_amount"]) for b in sel), 2)
    return None


def spend(j, pr):
    return float(j["final_amount"]) if j["final_amount"] is not None else (float(pr) if pr is not None else 0.0)


def job_on_paper(db, bid):
    r = db.execute("SELECT l.job_id, l.bill_created_at, b.created_at FROM rm_job_paper l JOIN bills b ON b.id=l.bill_id "
                   "JOIN rm_job j ON j.id=l.job_id WHERE l.bill_id=? AND l.voided_at='' AND j.voided_at=''", (bid,)).fetchone()
    return r[0] if (r and (r[1] or "") == (r[2] or "")) else None


def job(db, jid):
    return db.execute("SELECT * FROM rm_job WHERE id=? AND voided_at=''", (jid,)).fetchone()


def visible(j, owner):
    return bool(j) and (owner or (j["for_whom"] or "") != "mk")


def person(db, pid):
    return db.execute("SELECT * FROM rm_person WHERE id=?", (pid,)).fetchone() if pid else None


def people(db):
    return db.execute("SELECT * FROM rm_person WHERE active=1 ORDER BY lower(name)").fetchall()


def contacts(db, pid):
    return db.execute("SELECT * FROM rm_contact WHERE person_id=? AND active=1 ORDER BY sort, id", (pid,)).fetchall()


def machine(db, aid, created=None):
    if not aid:
        return None
    a = db.execute("SELECT * FROM assets WHERE id=?", (aid,)).fetchone()
    if a is None or (created is not None and created != "" and (a["created_at"] or "") != created):
        return None
    return a


def machines(db, owner):
    """The machine records this person may see (the app's own rule: a manager sees no hidden / owner-only one)."""
    real = ("COALESCE(a.status,'Active') NOT IN ('Retired','Sold') AND COALESCE(a.category,'')<>'Document / Licence' "
            "AND COALESCE(a.kind,'Asset')<>'Consumable'")                  # S1068: real machines only (his 10:0x read: licences were offered)
    try:
        if owner:
            rows = db.execute("SELECT a.id, a.name FROM assets a WHERE " + real + " ORDER BY lower(a.name)").fetchall()
        else:
            rows = db.execute("SELECT a.id, a.name FROM assets a JOIN locations l ON l.id=a.location_id WHERE a.hidden=0 "
                              "AND l.visibility='general' AND " + real + " ORDER BY lower(a.name)").fetchall()
        return [(r[0], r[1]) for r in rows]
    except sqlite3.Error:
        return []


def _month(j):
    return (j["work_date"] or (j["made_at"] or "")[:10] or "")[:7]


def view_row(db, j, vis=None):
    """One job as the pages show it. vis: the machine ids this person may see (None = all)."""
    ps = papers_of(db, j["id"])
    pr = printed(db, j["id"], ps)
    p = person(db, j["person_id"])
    a = machine(db, j["asset_id"], j["asset_created_at"])
    if a is not None and vis is not None and a["id"] not in vis:
        a = None
    paid = bool(j["paid_mode"]) or any(l["role"] == "receipt" for l, _b in ps) or _s560_paid(db, [b["id"] for _l, b in ps])
    fill = [w for w, v in (("trade", j["trade"]), ("where", j["place"]), ("who attended", j["person_id"]), ("date", j["work_date"]))
            if not v]
    if j["final_amount"] is None and pr is None:
        fill.append("amount")
    return {"j": j, "no": job_no(j["id"]), "papers": ps, "printed": pr, "spend": spend(j, pr), "person": p, "machine": a,
            "title": j["title"] or j["what"] or TRADE_WORD.get(j["trade"], "") or "Job",
            "trade": TRADE_WORD.get(j["trade"], ""), "fw": FW_WORD.get(j["for_whom"], "to fill"),
            "paid": paid, "fill": fill, "month": _month(j),
            "diff": (j["final_amount"] is not None and pr is not None and abs(float(j["final_amount"]) - pr) >= 0.5)}


def jobs(db, owner, where="", args=()):
    rows = db.execute("SELECT * FROM rm_job WHERE voided_at=''" + where + " ORDER BY COALESCE(work_date, substr(made_at,1,10)) DESC, id DESC",
                      args).fetchall()
    vis = None if owner else {a for a, _n in machines(db, owner)}
    return [view_row(db, j, vis) for j in rows if visible(j, owner)]


def upkeep(db, owner, rows=None):
    """Recurring upkeep: a job with 'repeat every N months' and no later job made 'again' of it -> its next due date."""
    rows = rows if rows is not None else jobs(db, owner)
    again = {r[0] for r in db.execute("SELECT again_of FROM rm_job WHERE voided_at='' AND again_of IS NOT NULL")}
    out = []
    for v in rows:
        j = v["j"]
        if j["repeat_months"] and j["id"] not in again and j["work_date"] and due_after(j["work_date"], j["repeat_months"]):
            out.append(dict(v, every=j["repeat_months"], last=j["work_date"], due=due_after(j["work_date"], j["repeat_months"])))
    out.sort(key=lambda x: x["due"])
    return out


def loose_papers(db, owner):
    """A paper on R&M with no job: the clinic lane's group 'rm', not on a live job (the desk makes the job at its Save, so
    this is a paper put on R&M another way, or whose job was voided)."""
    rows = db.execute("SELECT b.* FROM bills b WHERE COALESCE(b.lane,'clinic')='clinic' AND COALESCE(b.subgroup,'')='rm' "
                      "AND b.status<>'rejected' AND b.dup_of IS NULL AND b.page_of IS NULL ORDER BY b.id DESC").fetchall()
    return [b for b in rows if job_on_paper(db, b["id"]) is None and (b["doc_kind"] or "") not in NOT_JOB]


# ---------------------------------------------------------------------------------------------- S1068: upkeep on the Renewals list
RGROUP = {"clinic": "Clinic", "mk": "Personal", "nk": "NK Pathology"}


def _ro():
    m = sys.modules.get("renewals_one")
    return m if (m is not None and hasattr(m, "add_item") and hasattr(m, "renew_item")) else None


def _open_item(db, iid):
    """The open item a link leads to: itself, or the one a person's 'Mark renewed' replaced it with (followed, never overruled)."""
    for _i in range(60):
        if not iid:
            return None
        r = db.execute("SELECT * FROM renewal_item WHERE id=?", (iid,)).fetchone()
        if r is None:
            return None
        if not r["closed"]:
            return r
        iid = r["replaced_by"]
    return None


def _close_item(ro, db, it, why):
    db.execute("UPDATE renewal_item SET closed=1, closed_at=? WHERE id=? AND closed=0", (ro.now_s(), it["id"]))
    _audit(db, None, "renewal_closed", {"item": it["id"], "why": why})


def _s1672_done_again(ro, db, j, l, it):
    """S1672 (F-1956, its second half): a person's Done / Mark renewed / mail Apply on this job's row of the Renewals page is the
    upkeep done again -- the 'Done again' job made here by itself, one for each such renewal since the link's row: dated the day
    it was marked, the name, trade, place, contractor, machine, for whom and repeat copied as 'Done again' copies them, the Paid
    amount typed on the Renewals page as its final amount, Paid? left for a person (how it was paid is not asked there). The
    person's new expiry stands (the link moves to their row; R&M renews nothing). Returns the last job made, or None when the
    chain holds no person's renewal (then the link is only followed, as before)."""
    steps, cur, reached = [], l["item_id"], False
    for _i in range(60):
        o = db.execute("SELECT * FROM renewal_item WHERE id=?", (cur,)).fetchone()
        if o is None or not o["replaced_by"]:
            break
        nw = db.execute("SELECT * FROM renewal_item WHERE id=?", (o["replaced_by"],)).fetchone()
        if nw is None:
            break
        if (nw["source"] or "") != "rm":
            steps.append((o, nw))
        if nw["id"] == it["id"]:
            reached = True
            break
        cur = nw["id"]
    if not steps or not reached:
        return None
    prev = j["id"]
    for o, nw in steps:
        day = (o["renewed_on"] or "")[:10] or _today().isoformat()
        try:
            pr = db.execute("SELECT paid FROM renewal_done WHERE new_item_id=? ORDER BY id DESC LIMIT 1", (nw["id"],)).fetchone()
        except sqlite3.Error:
            pr = None
        paid = float(pr[0]) if (pr is not None and pr[0] is not None) else None
        note = "Done again — marked done on the Renewals page %s%s" % (dmy(day), (
            " (Paid %s entered there: choose how it was paid; scan its bill onto this job)." % rs(paid)) if paid is not None
            else " (scan its bill onto this job).")
        fields = {k: j[k] for k in ("title", "trade", "place", "person_id", "asset_id", "asset_created_at", "for_whom", "repeat_months")}
        fields.update(work_date=day, final_amount=paid, paid_mode="", paid_on=None, note=note)
        prev = make_job(db, fields, True, made_from=None, again_of=prev)
        _audit(db, prev, "done_from_renewals", {"item": nw["id"], "renewed_on": day, "of": j["id"], "paid": paid})
    db.execute("UPDATE rm_renewal SET voided_at=? WHERE id=?", (_now(), l["id"]))
    db.execute("INSERT INTO rm_renewal(job_id, item_id, made_at) VALUES(?,?,?)", (prev, it["id"], _now()))
    return prev


def sync_renewals(db):
    """A job with 'repeat every N months', a date of work and no live 'Done again' job after it = ONE open item on the Renewals list:
    what = the job's name, group Clinic / Personal (Dr MK) / NK Pathology, expires on the next due date, every N months, source 'rm'.
    A 'Done again' job renews its predecessor's item (renewals_one.renew_item: the old row closed as history, a new one opened). A
    'Mark renewed' a person taps on the Renewals page is followed -- its date stands. Repeat removed, or the job voided -> the item
    R&M made is closed. Idempotent; no commit (the caller's transaction). Returns the number of items made or renewed."""
    ro = _ro()
    if ro is None:
        return 0
    n = 0
    live = {j["id"]: j for j in db.execute("SELECT * FROM rm_job WHERE voided_at=''").fetchall()}
    succ = {}
    for j in live.values():
        if j["again_of"] and j["work_date"]:                         # a 'Done again' job not yet dated supersedes nothing (review R1)
            succ.setdefault(j["again_of"], []).append(j["id"])
    want = {jid: j for jid, j in live.items() if j["repeat_months"] and j["work_date"] and jid not in succ}
    links = {r["job_id"]: r for r in db.execute("SELECT * FROM rm_renewal WHERE voided_at=''").fetchall()}
    for jid, l in links.items():                                     # 1. a link no longer wanted
        if jid in want or any(x in want for x in succ.get(jid, [])):
            continue                                                 #    (a 'Done again' job wanted after it takes the item over)
        it = _open_item(db, l["item_id"])
        if it is not None and (it["source"] or "") == "rm":
            _close_item(ro, db, it, "%s: no repeat now, voided, or done again without repeat" % job_no(jid))
        db.execute("UPDATE rm_renewal SET voided_at=? WHERE id=?", (_now(), l["id"]))
    for jid, j in sorted(want.items(), key=lambda kv: (kv[1]["work_date"] or "", kv[0])):   # 2. every wanted job: its one open item
        try:
            due = add_months(j["work_date"], j["repeat_months"])
        except (ValueError, TypeError):                              # an unreadable date on one job never stops the others (review R3)
            print("S1068 note: %s has an unreadable date of work -- no Renewals item for it" % job_no(jid), file=sys.stderr)
            continue
        title = (j["title"] or j["what"] or TRADE_WORD.get(j["trade"], "") or "Upkeep")
        try:
            title_m = ro.mask(title)[:ro.WHAT_MAX]
        except Exception:                                            # noqa: BLE001
            title_m = title[:120]
        grp = RGROUP.get(j["for_whom"] or "", "Clinic")
        l = links.get(jid)
        if l is not None:
            it = _open_item(db, l["item_id"])
            if it is not None:
                if it["id"] != l["item_id"]:                         # a person's 'Mark renewed' on the Renewals page: follow it
                    if _s1672_done_again(ro, db, j, l, it):          # S1672: the 'Done again' job made, the link moved to it
                        n += 1
                        continue
                    db.execute("UPDATE rm_renewal SET item_id=? WHERE id=?", (it["id"], l["id"]))
                elif (it["source"] or "") == "rm" and (it["expires_on"], int(it["every_months"] or 0), it["grp"], it["what"]) != (due, int(j["repeat_months"]), grp, title_m):
                    db.execute("UPDATE renewal_item SET expires_on=?, every_months=?, grp=?, what=? WHERE id=? AND closed=0",
                               (due, int(j["repeat_months"]), grp, title_m, it["id"]))      # the job card's date / repeat / For whom / name changed
                    _audit(db, jid, "renewal_changed", {"item": it["id"], "expires_on": due, "every": j["repeat_months"], "grp": grp, "what": title_m})
                continue
            db.execute("UPDATE rm_renewal SET voided_at=? WHERE id=?", (_now(), l["id"]))
        prev = (db.execute("SELECT * FROM rm_renewal WHERE job_id=? AND voided_at=''", (j["again_of"],)).fetchone()
                if j["again_of"] else None)                          # read now: a second 'Done again' of the same job never shares it (R2)
        pit = _open_item(db, prev["item_id"]) if prev is not None else None
        who = "R&M %s" % job_no(jid)
        if pit is not None and due >= ro.today().isoformat():
            nid = ro.renew_item(db, pit["id"], due, who=who, source="rm", renewed_on=j["work_date"])
            if (pit["grp"], int(pit["every_months"] or 0)) != (grp, int(j["repeat_months"])):
                db.execute("UPDATE renewal_item SET grp=?, every_months=? WHERE id=?", (grp, int(j["repeat_months"]), nid))
            what = "renewed"
        else:
            if pit is not None:                                      # the next due is already past: the old row closed, a new one opened
                _close_item(ro, db, pit, "%s done again (its next due already past)" % job_no(jid))
            nid = ro.add_item(db, title, grp, due,
                              every_months=int(j["repeat_months"]),
                              note="Repair & maintenance %s%s" % (job_no(jid), (" · " + j["place"]) if j["place"] else ""), source="rm", who=who)
            if pit is not None:
                db.execute("UPDATE renewal_item SET replaced_by=? WHERE id=?", (nid, pit["id"]))
            what = "added"
        if prev is not None:
            db.execute("UPDATE rm_renewal SET voided_at=? WHERE id=? AND voided_at=''", (_now(), prev["id"]))
        db.execute("INSERT INTO rm_renewal(job_id, item_id, made_at) VALUES(?,?,?)", (jid, nid, _now()))
        _audit(db, jid, "renewal_" + what, {"item": nid, "expires_on": due, "grp": grp})
        n += 1
    return n


# S789 fold: the first sync_safe(), bound once under the name the layer after it calls
def _sync_safe_pre1213(db):
    """sync_renewals inside a savepoint: a failure undoes only its own writes and never refuses the save around it."""
    try:
        db.execute("SAVEPOINT rm_s1068")
    except sqlite3.Error:
        return 0
    try:
        n = sync_renewals(db)
        db.execute("RELEASE SAVEPOINT rm_s1068")
        return n
    except Exception as ex:                                          # noqa: BLE001
        try:
            db.execute("ROLLBACK TO SAVEPOINT rm_s1068")
            db.execute("RELEASE SAVEPOINT rm_s1068")
        except sqlite3.Error:
            pass
        print("S1068 renewals sync: %s" % ex, file=sys.stderr)
        return 0


def _state(db):
    """After a commit: the health page's renewals file refreshed, as renewals_one does at every change (best effort)."""
    ro = _ro()
    try:
        if ro is not None and hasattr(ro, "write_state"):
            ro.write_state(db)
    except Exception as ex:                                          # noqa: BLE001
        print("S1068 renewals state: %s" % ex, file=sys.stderr)


def renewal_of(db, jid):
    l = db.execute("SELECT item_id FROM rm_renewal WHERE job_id=? AND voided_at=''", (jid,)).fetchone()
    return _open_item(db, l[0]) if l else None


# ---------------------------------------------------------------------------------------------- writing a job
def _clean(db, f, owner, old=None):
    """The job's fields from a form or the desk's panel. An empty field stays empty ('to fill') -- nothing guessed (D664)."""
    out = {}
    if "title" in f:
        out["title"] = _txt(f.get("title"), 120)
    if "trade" in f:
        t = str(f.get("trade") or "").strip()
        if t and t not in TRADE_WORD:
            raise Refused("Choose a trade from the list.")
        out["trade"] = t
    if "place" in f:
        out["place"] = _txt(f.get("place"), 80)
    if "what" in f:
        out["what"] = _txt(f.get("what"), 400)
    if "work_date" in f:
        out["work_date"] = iso(f.get("work_date"))
    if "person" in f:
        pv = str(f.get("person") or "").strip()
        if pv:
            pid = _int(pv, 1)
            if not pid or person(db, pid) is None:
                raise Refused("That contractor is not on the list.")
            out["person_id"] = pid
        else:
            out["person_id"] = None
    if "machine" in f:
        mv = str(f.get("machine") or "").strip()
        if not mv and old is not None and old["asset_id"] and not owner and old["asset_id"] not in {a for a, _n in machines(db, owner)}:
            pass                                                      # a machine hidden from a manager stays as the owner set it
        elif mv:
            aid = _int(mv, 1)
            ok = {a for a, _n in machines(db, owner)}
            if not aid or aid not in ok:
                raise Refused("That machine is not on the list.")
            out["asset_id"] = aid
            out["asset_created_at"] = db.execute("SELECT created_at FROM assets WHERE id=?", (aid,)).fetchone()[0] or ""
        else:
            out["asset_id"], out["asset_created_at"] = None, ""
    if "for_whom" in f:
        fw = str(f.get("for_whom") or "").strip()
        if fw not in FW_WORD:
            raise Refused("Choose for whom: Clinic, Dr MK personal or NK Pathology.")
        out["for_whom"] = fw
    if "final" in f:
        out["final_amount"] = _amount(f.get("final"))
    if "paid" in f:
        pm = str(f.get("paid") or "").strip()
        if pm not in PAID_WORD:
            raise Refused("Choose how it was paid.")
        out["paid_mode"] = pm
        if pm:
            out["paid_on"] = iso(f.get("paid_on")) if str(f.get("paid_on") or "").strip() else ((old["paid_on"] if old and old["paid_mode"] else None) or _today().isoformat())
        else:
            out["paid_on"] = None
    if "repeat" in f:
        rv = str(f.get("repeat") or "").strip()
        if rv:
            n = _int(rv, 1, 120)
            if not n:
                raise Refused("Repeat every 1 to 120 months — or leave it empty.")
            out["repeat_months"] = n
        else:
            out["repeat_months"] = None
    if "note" in f:
        out["note"] = _txt(f.get("note"), 600)
    return out


def _confirm_line(db, jid, before, after, owner):
    """A manager's For whom change, or a final amount that differs from the paper -> 'to confirm' until the owner saves."""
    if owner:
        return ""
    why = []
    if before is not None and (before["for_whom"] or "") != (after.get("for_whom", before["for_whom"]) or ""):
        why.append("for whom")
    fin = after.get("final_amount", before["final_amount"] if before is not None else None)
    pr = printed(db, jid) if jid else None
    if fin is not None and pr is not None and abs(float(fin) - pr) >= 0.5:
        why.append("the final amount")
    old = (before["confirm"] if before is not None else "") or ""
    return "; ".join(sorted(set([x for x in old.split("; ") if x] + why)))


def _s1671(db):
    """S1671 (F-1956): after a write that can change a job's paid line or papers, the desk's payment for it brought level
    (rm_pay.py, beside this file; its own savepoints -- a fault there never stops this save)."""
    try:
        return _s1671_mod().sync_all(db)
    except Exception as ex:                                          # noqa: BLE001
        print("S1671 rm_pay: %s" % ex, file=sys.stderr)
        return None


def _s1671_mod():
    m = sys.modules.get("rm_pay")
    if m is None:
        import importlib.util
        import os
        spec = importlib.util.spec_from_file_location("rm_pay", os.path.join(os.path.dirname(os.path.abspath(__file__)), "rm_pay.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        sys.modules["rm_pay"] = m
    return m


def _s1671_line(j):
    """S1671: the job card's line under Paid on (what was written to the paper's payment; read only)."""
    try:
        return _s1671_mod().line(AR.get_db(), j)
    except Exception as ex:                                          # noqa: BLE001
        print("S1671 rm_pay line: %s" % ex, file=sys.stderr)
        return Markup("")


def make_job(db, fields, owner, made_from=None, again_of=None):
    now, who = _now(), _who() or "system"
    cols = dict(fields)
    cols.update(made_by=who, made_at=now, made_from=made_from, again_of=again_of)
    ks = list(cols)
    jid = db.execute("INSERT INTO rm_job(%s) VALUES(%s)" % (",".join(ks), ",".join("?" * len(ks))), [cols[k] for k in ks]).lastrowid
    _audit(db, jid, "job_made", {"from": made_from, "again_of": again_of, **{k: v for k, v in fields.items() if k != "asset_created_at"}})
    _s1671(db)
    return jid


def update_job(db, jid, fields, owner):
    before = job(db, jid)
    if before is None:
        raise Refused("There is no such job.")
    ch = {k: v for k, v in fields.items() if before[k] != v}
    conf = _confirm_line(db, jid, before, fields, owner) if not owner else ""
    if (before["confirm"] or "") != conf:
        ch["confirm"] = conf
    if not ch:
        return before, {}
    ch.update(changed_by=_who() or "system", changed_at=_now())
    db.execute("UPDATE rm_job SET %s WHERE id=?" % ",".join("%s=?" % k for k in ch), list(ch.values()) + [jid])
    _audit(db, jid, "job_changed", {"from": {k: before[k] for k in ch if k not in ("changed_by", "changed_at")},
                                    "to": {k: v for k, v in ch.items() if k not in ("changed_by", "changed_at")}})
    _s1671(db)
    return before, ch


def link_paper(db, jid, b, role):
    have = job_on_paper(db, b["id"])
    if have == jid:
        return False
    if have is not None:
        raise Refused("%s is already on %s — open that job's card." % (_stamp(b), job_no(have)))
    db.execute("INSERT INTO rm_job_paper(job_id, bill_id, bill_created_at, role, added_by, added_at) VALUES(?,?,?,?,?,?)",
               (jid, b["id"], b["created_at"] or "", role if role in ROLE_WORD else "paper", _who() or "system", _now()))
    _audit(db, jid, "paper_joined", {"bill": b["id"], "stamp": _stamp(b), "role": role})
    _s1671(db)
    return True


def add_person(db, name, trades=(), does="", usual="", note=""):
    name = _txt(name, 80)
    if not name:
        raise Refused("Type the name.")
    for t in trades:
        if t not in TRADE_WORD:
            raise Refused("Choose the trade(s) from the list.")
    pid = db.execute("INSERT INTO rm_person(name, trades, does, usual_for, note, added_by, added_at) VALUES(?,?,?,?,?,?,?)",
                     (name, ",".join(trades), _txt(does, 200), _txt(usual, 200), _txt(note, 400), _who() or "system", _now())).lastrowid
    _audit(db, None, "person_added", {"person": pid, "name": name, "trades": list(trades)})
    return pid


def person_by_name(db, name):
    k = re.sub(r"[^a-z0-9]+", " ", str(name or "").lower()).strip()
    if not k:
        return None
    for p in people(db):
        if re.sub(r"[^a-z0-9]+", " ", p["name"].lower()).strip() == k:
            return p["id"]
    return None


# ---------------------------------------------------------------------------------------------- the desk's part (sorting_desk S1059)
def desk_offer(db, b, owner):
    """paper_json's R&M panel: the lists, the paper's supplier (known or not), its job if it is already on one."""
    on = job_on_paper(db, b["id"])
    oj = job(db, on) if on else None
    if not visible(oj, owner):
        on, oj = None, None                                           # a job this person may not see is never named or pre-chosen
    open_jobs = [(v["j"]["id"], "%s · %s · %s" % (v["no"], v["title"], v["fw"])) for v in jobs(db, owner)
                 if (not v["paid"] or v["fill"] or v["j"]["confirm"] or v["j"]["id"] == on)][:80]
    vend = (b["vendor"] or "").strip()
    return {"rm": {"trades": [list(t) for t in TRADES], "places": list(PLACES), "fw_list": [list(x) for x in FOR_WHOM],
                   "paid_list": [list(x) for x in PAID], "people": [[p["id"], p["name"]] for p in people(db)],
                   "machines": [list(m) for m in machines(db, owner)], "jobs": open_jobs,
                   "vendor": vend, "vendor_known": person_by_name(db, vend) or 0,
                   "printed_word": rs(b["total_amount"]) if b["total_amount"] is not None else "nothing",
                   "on_job": on or 0, "on_job_word": ("On %s — its card holds the rest." % job_no(on)) if oj else "",
                   "fw": (oj["for_whom"] if oj else "")}}


# S789 fold: the first desk_for_whom(), bound once under the name the layer after it calls
def _desk_for_whom_pre1220(db, b, prm, owner):
    """For whom, before the paper is placed: its own job's (a re-save), else the joined job's, else the panel's (required --
    never guessed)."""
    prm = prm if isinstance(prm, dict) else {}
    jv = str(prm.get("join") or "").strip()
    on = job_on_paper(db, b["id"])
    if on is not None and (not jv or _int(jv, 1) == on):
        oj = job(db, on)
        if not visible(oj, owner):
            raise Refused("Repair & maintenance is not open to you for this paper.")
        return oj["for_whom"] or "clinic"
    if jv:
        j = job(db, _int(jv, 1) or 0)
        if not visible(j, owner):
            raise Refused("That job is not open to you.")
        return j["for_whom"] or "clinic"
    fw = str(prm.get("fw") or "").strip()
    if fw not in FW_WORD:
        raise Refused("Repair & maintenance: choose for whom — Clinic, Dr MK personal or NK Pathology.")
    return fw


def receipt_filed(db, b, p, owner):
    """A receipt / statement / credit note filed with an R&M bill (the desk's S560 / S835): it joins that bill's job as its
    receipt -- no job of its own, never counted as spend. Returns the desk's message lines."""
    if job_on_paper(db, b["id"]) is not None:
        return []
    src = None
    for k in ("receipt", "cn"):
        v = p.get(k) if isinstance(p.get(k), dict) else {}
        x = str(v.get("pays") or v.get("against") or "").strip()
        if x.isdigit():
            src = int(x)
            break
    jid = job_on_paper(db, src) if src else None
    j = job(db, jid) if jid else None
    if not visible(j, owner):
        return []
    link_paper(db, jid, b, "credit_note" if str(p.get("kind") or "") == "credit_note" else "receipt")
    return ["Filed with %s." % job_no(jid)]


def left_rm(db, bid, owner=True):
    """After a desk Save that put the paper somewhere other than R&M: if it is no longer where its job's papers sit, its link is
    voided (kept, audited) so the job never counts it. A Dr MK / NK paper re-saved on its own lane stays on its job."""
    on = job_on_paper(db, bid)
    if on is None:
        return []
    j = job(db, on)
    b = _bill(db, bid)
    if j is None or b is None or on_rm_place(b, j["for_whom"]):
        return []
    db.execute("UPDATE rm_job_paper SET voided_at=?, voided_by=? WHERE bill_id=? AND voided_at=''", (_now(), _who() or "system", bid))
    _audit(db, on, "paper_left", {"bill": bid, "stamp": _stamp(b), "lane": b["lane"], "group": b["subgroup"]})
    _s1671(db)
    return ["Off %s (placed elsewhere)." % job_no(on)] if visible(j, owner) else []


def from_desk(db, b, prm, kind, owner):
    """After the desk placed the paper: a new job made from it, or it joins an open job. Returns (message, job id)."""
    prm = prm if isinstance(prm, dict) else {}
    role = kind if kind in ("estimate", "bill", "receipt") else "paper"
    on = job_on_paper(db, b["id"])
    jv = str(prm.get("join") or "").strip()
    if on is not None and (not jv or _int(jv, 1) == on):
        return "Still on %s." % job_no(on), on
    if jv:
        jid = _int(jv, 1)
        j = job(db, jid or 0)
        if not visible(j, owner):
            raise Refused("That job is not open to you.")
        link_paper(db, jid, b, role)
        return "Joined to %s." % job_no(jid), jid
    pv = str(prm.get("person") or "").strip()
    if not pv and prm.get("addv") and (b["vendor"] or "").strip():
        pv = str(person_by_name(db, b["vendor"]) or add_person(db, b["vendor"], [prm.get("trade")] if prm.get("trade") in TRADE_WORD else []))
    f = {"trade": prm.get("trade"), "place": prm.get("place"), "person": pv, "machine": prm.get("machine"),
         "for_whom": prm.get("fw"), "final": prm.get("final"), "paid": prm.get("paid") or ""}
    fields = _clean(db, f, owner)
    fields["work_date"] = (b["bill_date"] or None)          # the paper's own date (read, not guessed); changed on the card
    jid = make_job(db, fields, owner, made_from=b["id"])
    link_paper(db, jid, b, role)
    conf = _confirm_line(db, jid, None, fields, owner)
    if conf:
        db.execute("UPDATE rm_job SET confirm=? WHERE id=?", (conf, jid))
    return "Job %s made." % job_no(jid), jid


# ---------------------------------------------------------------------------------------------- pages
CSS = """<style>
#rm1059 .tot{display:flex;flex-wrap:wrap;gap:12px;margin:8px 0 14px}
#rm1059 .tot div{background:#fff;border:1px solid #DEDED8;border-radius:10px;padding:10px 16px;min-width:160px}
#rm1059 .tot b{display:block;font-size:22px;font-weight:600}
#rm1059 section{background:#fff;border:1px solid #DEDED8;border-radius:10px;overflow:hidden;margin:0 0 16px}
#rm1059 section .gh{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;padding:10px 16px;background:#EDEDE8;border-bottom:1px solid #DEDED8}
#rm1059 section h3{margin:0;font-size:17px;font-weight:600;color:#1C1C1A}
#rm1059 .scroll{overflow-x:auto}
#rm1059 table{width:100%;border-collapse:collapse;font-size:14px}
#rm1059 th{text-align:left;font-weight:500;color:#4A4A45;padding:8px 12px}
#rm1059 td{padding:8px 12px;border-top:1px solid #ECECE6;vertical-align:top}
#rm1059 .sub{font-size:12px;color:#5A5A55}
#rm1059 .bdg{font-size:12px;padding:2px 7px;border-radius:6px;white-space:nowrap;display:inline-block;margin:1px 2px 1px 0}
#rm1059 .bdg.ok{background:#E6F2EE;color:#0E5A45}#rm1059 .bdg.amber{background:#FFF1D6;color:#7A4E00}#rm1059 .bdg.none{background:#EEF0F2;color:#5A5A55}
#rm1059 a.btn,#rm1059 button.btn{display:inline-block;font-size:13px;padding:6px 11px;border-radius:8px;border:1px solid #0B5F5F;color:#0B5F5F;background:#fff;text-decoration:none;white-space:nowrap;cursor:pointer}
#rm1059 .btn.wa{border-color:#1f7a3d;color:#1f7a3d}
#rm1059 .note{border-radius:8px;padding:10px 12px;font-size:14px;margin:6px 0}
#rm1059 .note.amber{background:#FFF1D6;color:#7A4E00}#rm1059 .note.green{background:#E6F2EE;color:#0E5A45}
#rm1059 form.job{display:grid;grid-template-columns:1fr 1fr;gap:8px 14px;align-items:end}
#rm1059 form.job .full{grid-column:1/-1}
#rm1059 form.job label{display:flex;flex-direction:column;gap:3px;font-size:14px;margin:0}
#rm1059 form.job input,#rm1059 form.job select,#rm1059 form.job textarea{padding:6px 8px;margin:0;max-width:none;width:100%;box-sizing:border-box}
#rm1059 .filters{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 12px;font-size:14px}
#rm1059 .filters select{padding:4px 6px;margin:0}
#rm1059 .two{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:16px}
#rm1059 .box{background:#fff;border:1px solid #DEDED8;border-radius:10px;padding:12px 16px;margin:0 0 14px}
@media (max-width:820px){ #rm1059 .two{grid-template-columns:1fr} #rm1059 form.job{grid-template-columns:1fr}}
</style>"""

FLASH = """{% for fm in get_flashed_messages() %}<div class="note {{'green' if fm.startswith(('Saved','Job','Added','Joined','Recorded')) else 'amber'}}">{{fm}}</div>{% endfor %}"""

STATE = """{% macro state(v) %}{% if v.paid %}<span class="bdg ok">Paid</span>{% else %}<span class="bdg amber">Unpaid</span>{% endif %}<span class="bdg none">{{v.fw}}</span>{% if v.j.confirm %}<span class="bdg amber">to confirm: {{v.j.confirm}}</span>{% endif %}{% if v.fill %}<span class="bdg none">to fill: {{v.fill|join(', ')}}</span>{% endif %}{% endmacro %}"""

# S789 fold: MAIN_TPL's final text written once (its later edits folded in).
MAIN_TPL = """<style>
#rm1059 .tot{display:flex;flex-wrap:wrap;gap:12px;margin:8px 0 14px}
#rm1059 .tot div{background:#fff;border:1px solid #DEDED8;border-radius:10px;padding:10px 16px;min-width:160px}
#rm1059 .tot b{display:block;font-size:22px;font-weight:600}
#rm1059 section{background:#fff;border:1px solid #DEDED8;border-radius:10px;overflow:hidden;margin:0 0 16px}
#rm1059 section .gh{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;padding:10px 16px;background:#EDEDE8;border-bottom:1px solid #DEDED8}
#rm1059 section h3{margin:0;font-size:17px;font-weight:600;color:#1C1C1A}
#rm1059 .scroll{overflow-x:auto}
#rm1059 table{width:100%;border-collapse:collapse;font-size:14px}
#rm1059 th{text-align:left;font-weight:500;color:#4A4A45;padding:8px 12px}
#rm1059 td{padding:8px 12px;border-top:1px solid #ECECE6;vertical-align:top}
#rm1059 .sub{font-size:12px;color:#5A5A55}
#rm1059 .bdg{font-size:12px;padding:2px 7px;border-radius:6px;white-space:nowrap;display:inline-block;margin:1px 2px 1px 0}
#rm1059 .bdg.ok{background:#E6F2EE;color:#0E5A45}#rm1059 .bdg.amber{background:#FFF1D6;color:#7A4E00}#rm1059 .bdg.none{background:#EEF0F2;color:#5A5A55}
#rm1059 a.btn,#rm1059 button.btn{display:inline-block;font-size:13px;padding:6px 11px;border-radius:8px;border:1px solid #0B5F5F;color:#0B5F5F;background:#fff;text-decoration:none;white-space:nowrap;cursor:pointer}
#rm1059 .btn.wa{border-color:#1f7a3d;color:#1f7a3d}
#rm1059 .note{border-radius:8px;padding:10px 12px;font-size:14px;margin:6px 0}
#rm1059 .note.amber{background:#FFF1D6;color:#7A4E00}#rm1059 .note.green{background:#E6F2EE;color:#0E5A45}
#rm1059 form.job{display:grid;grid-template-columns:1fr 1fr;gap:8px 14px;align-items:end}
#rm1059 form.job .full{grid-column:1/-1}
#rm1059 form.job label{display:flex;flex-direction:column;gap:3px;font-size:14px;margin:0}
#rm1059 form.job input,#rm1059 form.job select,#rm1059 form.job textarea{padding:6px 8px;margin:0;max-width:none;width:100%;box-sizing:border-box}
#rm1059 .filters{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 12px;font-size:14px}
#rm1059 .filters select{padding:4px 6px;margin:0}
#rm1059 .two{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:16px}
#rm1059 .box{background:#fff;border:1px solid #DEDED8;border-radius:10px;padding:12px 16px;margin:0 0 14px}
@media (max-width:820px){ #rm1059 .two{grid-template-columns:1fr} #rm1059 form.job{grid-template-columns:1fr}}
</style>{% macro state(v) %}{% if v.paid %}<span class="bdg ok">Paid</span>{% else %}<span class="bdg amber">Unpaid</span>{% endif %}<span class="bdg none">{{v.fw}}</span>{% if v.j.confirm %}<span class="bdg amber">to confirm: {{v.j.confirm}}</span>{% endif %}{% if v.fill %}<span class="bdg none">to fill: {{v.fill|join(', ')}}</span>{% endif %}{% endmacro %}<div id=rm1059>
<p style="margin:0 0 2px"><a href="{{url_for('dashboard')}}">Scan app ›</a></p>
<h2 style="margin:0 0 4px">Repair &amp; Maintenance</h2>
<p class=muted style="margin:0 0 10px">fixes and upkeep — every trade, every place · Construction work stays its own section</p>
<p style="display:flex;gap:8px;flex-wrap:wrap;margin:0 0 10px"><a class=btn href="{{url_for('s1059_people')}}">Contractors &amp; technicians</a>{% if is_owner %} <a class=btn href="{{url_for('s1059_view')}}">Your view</a>{% endif %} {% if s1220_quick %}<a class=btn href="{{url_for('s1220_log')}}" style="background:#0B5F5F;color:#fff">+ Log a service</a> {% endif %}<a class=btn href="{{url_for('s1059_job_new')}}">+ New job</a> <a class=btn href="{{url_for('s1059_rm')}}/vehicles">Vehicles</a></p>
{% for fm in get_flashed_messages() %}<div class="note {{'green' if fm.startswith(('Saved','Job','Added','Joined','Recorded')) else 'amber'}}">{{fm}}</div>{% endfor %}
<div class=tot><div><b>{{tot.open_n}}</b>Open jobs · unpaid {{rs(tot.unpaid)}}</div><div><b>{{rs(tot.this)}}</b>This month ({{tot.this_word}}) · {{tot.this_n}} job{{'' if tot.this_n==1 else 's'}}</div>
<div><b>{{rs(tot.last)}}</b>{{tot.last_word}} · {{tot.last_n}} job{{'' if tot.last_n==1 else 's'}}</div>
<div><b>{{tot.next_word}}</b>Upkeep due next{% if tot.next_sub %} · {{tot.next_sub}}{% endif %}</div>
{% if tot.diesel is not none %}<div><b>{{rs(tot.diesel[0])}}</b>Genset diesel ({{tot.this_word}}) · {{'%g' % tot.diesel[1]}} L{% if tot.gen_href %} · <a href="{{tot.gen_href}}">fuel by month</a>{% endif %}<div class=sub>fuel — apart from the repairs</div></div>{% endif %}</div>
<form class=filters method=get><span>Show:</span>
<select name=trade><option value="">All trades</option>{% for k, w in trades %}<option value="{{k}}"{{' selected' if f.trade==k}}>{{w}}</option>{% endfor %}</select>
<select name=person><option value="">Any person</option>{% for p in plist %}<option value="{{p.id}}"{{' selected' if f.person==p.id|string}}>{{p.name}}</option>{% endfor %}</select>
<select name=machine><option value="">Any machine</option>{% for a, n in mlist %}<option value="{{a}}"{{' selected' if f.machine==a|string}}>{{n}}</option>{% endfor %}</select>
<select name=place><option value="">Any place</option>{% for p in places %}<option{{' selected' if f.place==p}}>{{p}}</option>{% endfor %}</select>
{% if is_owner %}<label style="display:flex;gap:4px;align-items:center"><input type=checkbox name=clinic value=1{{' checked' if f.clinic}} style="width:auto"> Clinic only (hide Dr MK personal)</label>{% endif %}
<button class=btn>Show</button>{% if f.any %} <a href="{{url_for('s1059_rm')}}">clear</a>{% endif %}</form>
<section id=rmopen><div class=gh><h3>Open — waiting on something ({{open|length}})</h3><span class=sub>unpaid · a field still to fill · a figure to confirm</span></div><div class=scroll>
<table><tr><th>Date</th><th>Trade</th><th>What · where</th><th>Who attended</th><th>Paper</th><th>Amount</th><th>State</th></tr>
{% for v in open %}<tr><td style="white-space:nowrap">{{dmy(v.j.work_date) or '—'}}</td><td>{{v.trade or '—'}}</td>
<td><a href="{{url_for('s1059_job', jid=v.j.id)}}" style="font-weight:500">{{v.title}}</a>{% if v.j.what and v.j.what!=v.title %} — {{v.j.what}}{% endif %}<div class=sub>{{v.no}}{% if v.j.place %} · {{v.j.place}}{% endif %}{% if v.machine %} · machine: {{v.machine.name}}{% endif %}{% if v.j.repeat_months %} · repeats every {{v.j.repeat_months}} months{% endif %}</div></td>
<td>{{v.person.name if v.person else '—'}}</td><td>{% for l, b in v.papers %}<div>{{b.stamp_no or ('#%d' % b.id)}} {{roles.get(l.role, '')|lower}}{% if b.total_amount is not none %} · printed {{rs(b.total_amount)}}{% endif %}</div>{% else %}—{% endfor %}</td>
<td style="white-space:nowrap">{{rs(v.spend)}}{% if v.diff %}<div class=sub>final (your word)</div>{% endif %}</td><td>{{state(v)}}</td></tr>
{% else %}<tr><td colspan=7 class=muted>Nothing open.</td></tr>{% endfor %}</table></div></section>
<section id=rmloose><div class=gh><h3>Papers not yet made into a job ({{loose|length}})</h3><span class=sub>a paper put on Repair &amp; maintenance with no job card yet</span></div>
{% if loose %}<div class=scroll><table><tr><th>Paper</th><th>Supplier</th><th>Date</th><th>Printed</th><th></th></tr>{% for b in loose %}<tr><td>{{b.stamp_no or ('#%d' % b.id)}}</td><td>{{b.vendor or '—'}}</td><td>{{dmy(b.bill_date) or '—'}}</td><td>{{rs(b.total_amount)}}</td>
<td style="text-align:right"><a class=btn href="{{url_for('s1059_job_new', paper=b.id)}}">Make its job</a></td></tr>{% endfor %}</table></div>
{% else %}<p class=muted style="margin:10px 16px">Nothing waiting. (When Shavez picks “Repair &amp; maintenance” on the desk, its Save makes the job card.)</p>{% endif %}</section>
<section id=rmmonths><div class=gh><h3>By month</h3><span class=sub>every job, newest first · the month's total on its line</span></div>
{% for m in months %}<div style="padding:8px 16px;background:#F7F7F4;border-top:1px solid #ECECE6;font-size:14px"><b>{{m.word}}</b> · {{m.n}} job{{'' if m.n==1 else 's'}} · {{rs(m.total)}}{% if is_owner %} · Clinic {{rs(m.clinic)}} · Dr MK {{rs(m.mk)}} · NK {{rs(m.nk)}}{% endif %}</div>
<div class=scroll><table>{% for v in m.rows %}<tr><td style="white-space:nowrap;width:70px">{{dmy(v.j.work_date)[:5] or '—'}}</td><td>{{v.trade or '—'}}</td><td><a href="{{url_for('s1059_job', jid=v.j.id)}}">{{v.title}}</a>{% if v.j.place %} · {{v.j.place}}{% endif %}</td><td>{{v.person.name if v.person else '—'}}</td>
<td>{% for l, b in v.papers %}{{b.stamp_no or ('#%d' % b.id)}} {% endfor %}</td><td style="white-space:nowrap">{{rs(v.spend)}}</td><td>{{state(v)}}</td></tr>{% endfor %}</table></div>
{% else %}<p class=muted style="margin:10px 16px">No job recorded yet. Older repairs are not back-filled by the system — add one only if you want it counted.</p>{% endfor %}</section>
{% set lu = s1228_lu() %}<section id=rmupkeep><div class=gh><h3>Recurring upkeep ({{up|length + lu|length}})</h3><span class=sub>a job with “repeat every N months” · “Done again — new job” moves it forward</span></div>
{% if up %}<div class=scroll><table><tr><th>Upkeep</th><th>Machine / place</th><th>Every</th><th>Last done</th><th>Next due</th><th>Usual person</th><th></th></tr>
{% for u in up %}<tr><td><a href="{{url_for('s1059_job', jid=u.j.id)}}">{{u.title}}</a></td><td>{{u.machine.name if u.machine else ''}}{% if u.machine and u.j.place %} · {% endif %}{{u.j.place}}</td><td>{{u.every}} months</td>
<td>{{dmy(u.last)}} ({% for l, b in u.papers %}{{b.stamp_no}}{% endfor %})</td><td><b>{{dmy(u.due)}}</b>{% if u.due < today %} <span class="bdg amber">overdue</span>{% endif %}{% if ren.get(u.j.id) %}<div class=sub>on Renewals{% if ren[u.j.id].expires_on != u.due %} — Mark renewed there: {{dmy(ren[u.j.id].expires_on)}}{% endif %}</div>{% endif %}</td><td>{{u.person.name if u.person else '—'}}</td>
<td style="text-align:right"><a class=btn href="{{url_for('s1059_job_new', again=u.j.id)}}">Done again — new job</a></td></tr>{% endfor %}</table></div>
{% elif not lu %}<p class=muted style="margin:10px 16px">None yet. Set “Repeat every N months” on a job card.</p>{% endif %}{% if lu %}<div class=gh style="margin-top:12px"><h3 style="font-size:15px">From the machines’ service logs ({{lu|length}})</h3><span class=sub>a Service-log entry’s “next due” · log the next one and its date moves forward</span></div><div class=scroll><table><tr><th>Service</th><th>Machine</th><th>Last done</th><th>Next due</th><th>Done by</th><th></th></tr>{% for x in lu %}<tr><td>{{x.what}}</td><td>{{x.name}}</td><td>{{dmy(x.last)}}</td><td><b>{{dmy(x.due)}}</b>{% if x.due < today %} <span class="bdg amber">overdue</span>{% endif %}</td><td>{{x.by or '—'}}</td><td style="text-align:right"><a class=btn href="{{x.href}}">Log the next one</a></td></tr>{% endfor %}</table></div>{% endif %}
<p class=sub style="margin:8px 16px">Each line is also one item on the <a href="{{url_for('renewals')}}">Renewals</a> list; a new job of the same kind moves its date forward. Add upkeep (water-tank cleaning, AC service, fire-extinguisher refill …): <a href="{{url_for('s1059_job_new')}}">+ New job</a> with “Repeat every N months”.</p></section>
<p class=sub>Who sees this page: Dr Manoj, whole. Shavez: the same page without the Dr MK personal jobs, when its switch is on. Reception: not this page.</p>
</div>"""

# S789 fold: JOB_TPL's final text written once (its later edits folded in).
JOB_TPL = """<style>
#rm1059 .tot{display:flex;flex-wrap:wrap;gap:12px;margin:8px 0 14px}
#rm1059 .tot div{background:#fff;border:1px solid #DEDED8;border-radius:10px;padding:10px 16px;min-width:160px}
#rm1059 .tot b{display:block;font-size:22px;font-weight:600}
#rm1059 section{background:#fff;border:1px solid #DEDED8;border-radius:10px;overflow:hidden;margin:0 0 16px}
#rm1059 section .gh{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;padding:10px 16px;background:#EDEDE8;border-bottom:1px solid #DEDED8}
#rm1059 section h3{margin:0;font-size:17px;font-weight:600;color:#1C1C1A}
#rm1059 .scroll{overflow-x:auto}
#rm1059 table{width:100%;border-collapse:collapse;font-size:14px}
#rm1059 th{text-align:left;font-weight:500;color:#4A4A45;padding:8px 12px}
#rm1059 td{padding:8px 12px;border-top:1px solid #ECECE6;vertical-align:top}
#rm1059 .sub{font-size:12px;color:#5A5A55}
#rm1059 .bdg{font-size:12px;padding:2px 7px;border-radius:6px;white-space:nowrap;display:inline-block;margin:1px 2px 1px 0}
#rm1059 .bdg.ok{background:#E6F2EE;color:#0E5A45}#rm1059 .bdg.amber{background:#FFF1D6;color:#7A4E00}#rm1059 .bdg.none{background:#EEF0F2;color:#5A5A55}
#rm1059 a.btn,#rm1059 button.btn{display:inline-block;font-size:13px;padding:6px 11px;border-radius:8px;border:1px solid #0B5F5F;color:#0B5F5F;background:#fff;text-decoration:none;white-space:nowrap;cursor:pointer}
#rm1059 .btn.wa{border-color:#1f7a3d;color:#1f7a3d}
#rm1059 .note{border-radius:8px;padding:10px 12px;font-size:14px;margin:6px 0}
#rm1059 .note.amber{background:#FFF1D6;color:#7A4E00}#rm1059 .note.green{background:#E6F2EE;color:#0E5A45}
#rm1059 form.job{display:grid;grid-template-columns:1fr 1fr;gap:8px 14px;align-items:end}
#rm1059 form.job .full{grid-column:1/-1}
#rm1059 form.job label{display:flex;flex-direction:column;gap:3px;font-size:14px;margin:0}
#rm1059 form.job input,#rm1059 form.job select,#rm1059 form.job textarea{padding:6px 8px;margin:0;max-width:none;width:100%;box-sizing:border-box}
#rm1059 .filters{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 12px;font-size:14px}
#rm1059 .filters select{padding:4px 6px;margin:0}
#rm1059 .two{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:16px}
#rm1059 .box{background:#fff;border:1px solid #DEDED8;border-radius:10px;padding:12px 16px;margin:0 0 14px}
@media (max-width:820px){ #rm1059 .two{grid-template-columns:1fr} #rm1059 form.job{grid-template-columns:1fr}}
</style>{% macro state(v) %}{% if v.paid %}<span class="bdg ok">Paid</span>{% else %}<span class="bdg amber">Unpaid</span>{% endif %}<span class="bdg none">{{v.fw}}</span>{% if v.j.confirm %}<span class="bdg amber">to confirm: {{v.j.confirm}}</span>{% endif %}{% if v.fill %}<span class="bdg none">to fill: {{v.fill|join(', ')}}</span>{% endif %}{% endmacro %}<div id=rm1059>
<p style="margin:0 0 2px"><a href="{{url_for('s1059_rm')}}">‹ Repair &amp; Maintenance</a></p>
{% if v %}<h2 style="margin:0 0 4px">Job · {{v.title}}</h2>
<p style="margin:0 0 4px">{% if v.trade %}<span class="bdg none">{{v.trade}}</span>{% endif %}{{state(v)}}</p>
<p class=sub style="margin:0 0 10px">job no. {{v.no}}{% if v.j.made_from %} · made from {{made_from}}{% endif %} on {{dmy(v.j.made_at)}} by {{v.j.made_by}}</p>
{% else %}<h2 style="margin:0 0 8px">{{'New job — done again' if again else 'New job'}}</h2>{% endif %}
{% for fm in get_flashed_messages() %}<div class="note {{'green' if fm.startswith(('Saved','Job','Added','Joined','Recorded')) else 'amber'}}">{{fm}}</div>{% endfor %}
<div class=two><div>
<div class=box><b>The job</b> <span class=sub>what you type here is the record; the paper is its proof</span>
<form class=job method=post style="margin-top:8px">{% if again %}<input type=hidden name=again value="{{again}}">{% endif %}{% if paper %}<input type=hidden name=paper value="{{paper.id}}">{% endif %}
<label class=full>Job (a short name)<input name=title value="{{d.title}}" placeholder="e.g. Genset service"></label>
<label>Trade<select name=trade><option value="">— to fill —</option>{% for k, w in trades %}<option value="{{k}}"{{' selected' if d.trade==k}}>{{w}}</option>{% endfor %}</select></label>
<label>Where (place)<select name=place><option value="">— to fill —</option>{% for p in places %}<option{{' selected' if d.place==p}}>{{p}}</option>{% endfor %}{% if d.place and d.place not in places %}<option selected>{{d.place}}</option>{% endif %}</select></label>
<label class=full>What was done<input name=what value="{{d.what}}"></label>
<label>Date of work<input name=work_date value="{{dmy(d.work_date)}}" placeholder="dd-mm-yyyy"></label>
<label>Who attended<select name=person><option value="">— to fill —</option>{% for p in plist %}<option value="{{p.id}}"{{' selected' if d.person_id==p.id}}>{{p.name}}</option>{% endfor %}</select><span class=sub><a href="{{url_for('s1059_people', add=1)}}">add a new contractor / technician</a></span></label>
<label>Machine (optional)<select name=machine><option value="">— none —</option>{% for a, n in mlist %}<option value="{{a}}"{{' selected' if d.asset_id==a}}>{{n}}</option>{% endfor %}</select></label>
<label>For whom<select name=for_whom><option value="">— choose —</option>{% for k, w in fws %}<option value="{{k}}"{{' selected' if d.for_whom==k}}>{{w}}</option>{% endfor %}</select></label>
<label>Final amount (Rs)<input name=final inputmode=decimal value="{{'' if d.final_amount is none else ('%g' % d.final_amount)}}"><span class=sub>{% if pr is not none %}paper printed {{rs(pr)}} — the difference is kept visible, never silently overwritten{% else %}no printed total yet{% endif %}</span></label>
<label>Paid?<select name=paid>{% for k, w in paids %}<option value="{{k}}"{{' selected' if (d.paid_mode or '')==k}}>{{w}}</option>{% endfor %}</select></label>
<label>Paid on<input name=paid_on value="{{dmy(d.paid_on)}}" placeholder="dd-mm-yyyy (today if empty)"></label>
{% if v and s1671_line is defined %}{{ s1671_line(v.j) }}{% endif %}<label>Repeat every … months<input name=repeat inputmode=numeric value="{{d.repeat_months or ''}}" placeholder="empty = no repeat"><span class=sub>{% if v and v.j.repeat_months and v.j.work_date %}next due {{dmy(next_due)}} — a “Done again” job moves it forward{% else %}a repeat shows under Recurring upkeep{% endif %}</span></label>
{% if v and s1220_extra is defined %}{{ s1220_extra(v.j) }}{% endif %}<label class=full>Note<textarea name=note rows=2>{{d.note}}</textarea></label>
<div class=full><button class=btn style="background:#0B5F5F;color:#fff">Save</button>{% if v and not is_owner %} <span class=sub>Shavez can fill and save; “For whom” and the final amount are Dr Manoj's to confirm when they differ from the paper.</span>{% endif %}</div>
</form></div>
{% if v %}<div class=box><b>Papers on this job</b>
{% for l, b in v.papers %}<div style="border-top:1px solid #ECECE6;padding:8px 0;font-size:14px"><b>{{b.stamp_no or ('#%d' % b.id)}}</b> · {{b.vendor or 'supplier not read'}}{% if b.bill_no %} · no. {{b.bill_no}}{% endif %}{% if b.bill_date %} · {{dmy(b.bill_date)}}{% endif %}
{% if b.source_stored %} · <a href="{{url_for('bill_file', bid=b.id)}}" target=_blank>scan</a>{% endif %}
<div class=sub>{{roles.get(l.role, 'Paper')}} · printed total {{rs(b.total_amount)}}{% if items[b.id] %} · read lines: {{items[b.id]}}{% endif %}</div></div>
{% else %}<p class=muted>No paper yet.</p>{% endfor %}
{% if loose %}<form method=post action="{{url_for('s1059_join')}}" style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin-top:8px"><input type=hidden name=job value="{{v.j.id}}"><span class=sub>Bill came — join it:</span>
<select name=paper>{% for b in loose %}<option value="{{b.id}}">{{b.stamp_no}} · {{b.vendor or ''}} · {{rs(b.total_amount)}}</option>{% endfor %}</select>
<select name=role>{% for k, w in roleopts %}<option value="{{k}}">{{w}}</option>{% endfor %}</select><button class=btn>Join</button></form>{% endif %}
{% for l, b in elsewhere %}<div class=sub style="margin-top:6px">{{b.stamp_no or ('#%d' % b.id)}} — placed elsewhere since by a person; not counted here.</div>{% endfor %}
<p class=sub style="margin:8px 0 0">An estimate followed by a bill: scan the bill, pick “Repair &amp; maintenance” on the desk and choose this job — the two sit together, counted once.</p></div>
{% if is_owner %}<form method=post action="{{url_for('s1059_void', jid=v.j.id)}}" onsubmit="return confirm('Void {{v.no}}? It is kept on record, out of every total; its papers wait under “Papers not yet made into a job”.')" style="margin:0 0 14px"><button class=btn style="border-color:#8F2D0E;color:#8F2D0E">Void this job (a mistake)</button></form>{% endif %}{% endif %}
</div><div>
{% if v and v.person %}<div class=box><b>{{v.person.name}}</b> <a class=sub href="{{url_for('s1059_person', pid=v.person.id)}}">their page ›</a>
{% if cts %}{% for c in cts %}<div style="margin-top:8px;font-size:14px">{{c.name or v.person.name}}{% if c.role %} · {{c.role}}{% endif %}<div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:4px">
<form method=post action="{{url_for('s1059_tap')}}" target=_blank style="margin:0"><input type=hidden name=contact value="{{c.id}}"><input type=hidden name=job value="{{v.j.id}}"><input type=hidden name=channel value=call><button class=btn>Call</button></form>
{% if mobile(c.phone) %}{% for k, w in msgs %}<form method=post action="{{url_for('s1059_tap')}}" target=_blank style="margin:0"><input type=hidden name=contact value="{{c.id}}"><input type=hidden name=job value="{{v.j.id}}"><input type=hidden name=msg value="{{k}}"><input type=hidden name=channel value=wa><button class="btn wa" title="WhatsApp">{{w}}</button></form>{% endfor %}{% endif %}
</div></div>{% endfor %}{% else %}<p class=sub>No contact yet — add one on their page.</p>{% endif %}
<p class=sub style="margin:8px 0 0">WhatsApp opens on the phone that taps, with a ready message for this job; the tap is recorded.</p></div>{% endif %}
{% if v and v.machine %}<div class=box><b>{{v.machine.name}}</b> <a class=sub href="{{url_for('asset_view', aid=v.machine.id)}}">machine page ›</a>
<div class=sub style="margin-top:4px">{{v.j.place}}{% if v.j.repeat_months %} · every {{v.j.repeat_months}} months · last {{dmy(v.j.work_date)}}{% if next_due %} · next {{dmy(next_due)}}{% endif %}{% endif %}</div></div>{% endif %}
{% if v %}<div class=box><b>History</b>{% for h in hist %}<div class=sub style="margin-top:4px">{{h.at[:16]}} — {{h.who}} — {{h.text}}</div>{% else %}<div class=sub>—</div>{% endfor %}</div>{% endif %}
</div></div></div>"""

PEOPLE_TPL = CSS + """<div id=rm1059>
<p style="margin:0 0 2px"><a href="{{url_for('s1059_rm')}}">‹ Repair &amp; Maintenance</a></p>
<h2 style="margin:0 0 4px">Contractors &amp; technicians</h2>
<p class=muted style="margin:0 0 10px">one list for every trade · a person's page shows their jobs, what was paid, the last visit</p>
""" + FLASH + """
<form class=filters method=get><select name=trade><option value="">All trades</option>{% for k, w in trades %}<option value="{{k}}"{{' selected' if ft==k}}>{{w}}</option>{% endfor %}</select><button class=btn>Show</button></form>
<section><div class=gh><h3>Everyone ({{rows|length}})</h3></div><div class=scroll>
<table><tr><th>Name</th><th>Trade(s)</th><th>Contacts</th><th>Jobs</th><th>Paid in all</th><th>Last job</th><th>Open</th><th></th></tr>
{% for r in rows %}<tr><td><a href="{{url_for('s1059_person', pid=r.p.id)}}" style="font-weight:500">{{r.p.name}}</a>{% if r.p.does %}<div class=sub>{{r.p.does}}</div>{% endif %}</td><td>{{r.trades}}</td>
<td>{{r.nc}}{% if r.roles %} · {{r.roles}}{% endif %}</td><td>{{r.n}}</td><td>{{rs(r.paid)}}</td><td>{{dmy(r.last) or '—'}}</td><td>{% if r.unpaid %}{{rs(r.unpaid)}} unpaid{% else %}—{% endif %}</td>
<td style="text-align:right"><a class=btn href="{{url_for('s1059_person', pid=r.p.id)}}">Page</a></td></tr>
{% else %}<tr><td colspan=8 class=muted>Nobody yet.</td></tr>{% endfor %}</table></div></section>
<p class=sub>Names come in two ways: typed here, or offered by the desk when a repair paper carries a name the list does not have (one tap, never added by itself).</p>
<div class=box id=rmadd><b>Add a person</b>
<form class=job method=post style="margin-top:8px"><input type=hidden name=do value=add>
<label class=full>Name<input name=name></label>
<div class=full><span style="font-size:14px">Trade(s)</span><div style="display:flex;flex-wrap:wrap;gap:10px;font-size:14px">{% for k, w in trades %}<label style="flex-direction:row;gap:4px"><input type=checkbox name=trades value="{{k}}" style="width:auto"> {{w}}</label>{% endfor %}</div></div>
<label>Does<input name=does placeholder="e.g. genset service, repairs, spares"></label><label>Usual for<input name=usual placeholder="e.g. genset service — every 6 months"></label>
{% for i in range(3) %}<label>Contact {{i+1}} — name<input name=c_name></label><label>Role · mobile<span style="display:flex;gap:6px"><input name=c_role placeholder="Owner / Mechanic"><input name=c_phone inputmode=tel placeholder="10 digits"></span></label>{% endfor %}
<label class=full>Note<input name=note></label>
<div class=full><button class=btn style="background:#0B5F5F;color:#fff">Save</button> <span class=sub>Contacts are shown whole to Dr Manoj and Shavez; a landline gets Call only.</span></div></form></div>
</div>"""

PERSON_TPL = CSS + STATE + """<div id=rm1059>
<p style="margin:0 0 2px"><a href="{{url_for('s1059_people')}}">‹ Contractors &amp; technicians</a></p>
<h2 style="margin:0 0 4px">{{p.name}}</h2><p class=muted style="margin:0 0 10px">{{trades}}</p>
""" + FLASH + """
<div class=two><div>
<div class=box><b>Contacts</b> <span class=sub>as many as needed; the first is the one the job card messages</span>
<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:8px 0;font-size:14px" id=rmmsgs>Ready message:
{% for k, w in msgs %}<label style="display:flex;gap:4px;align-items:center"><input type=radio name=rmmsg value="{{k}}"{{' checked' if loop.first}} style="width:auto"> {{w}}</label>{% endfor %}</div>
<p class=sub style="margin:0 0 6px">e.g. “{{example}}”</p>
<table><tr><th>Who</th><th>Role</th><th>Number</th><th></th></tr>
{% for c in cts %}<tr><td>{{c.name or '—'}}</td><td>{{c.role or '—'}}</td><td>{{c.phone or '—'}}</td><td style="white-space:nowrap">
{% if c.phone %}<form method=post action="{{url_for('s1059_tap')}}" target=_blank style="display:inline;margin:0"><input type=hidden name=contact value="{{c.id}}"><input type=hidden name=channel value=call><button class=btn>Call</button></form>
{% if mobile(c.phone) %}<form method=post action="{{url_for('s1059_tap')}}" target=_blank style="display:inline;margin:0" class=rmwa><input type=hidden name=contact value="{{c.id}}"><input type=hidden name=channel value=wa><input type=hidden name=msg value=call><button class="btn wa">WhatsApp</button></form>{% endif %}{% endif %}</td></tr>
{% else %}<tr><td colspan=4 class=muted>No contact yet.</td></tr>{% endfor %}</table>
<p class=sub>WhatsApp opens on whichever phone taps — yours, Shavez's, reception's; the tap is recorded.</p></div>
<div class=box><b>Edit</b>
<form class=job method=post style="margin-top:8px"><input type=hidden name=do value=edit>
<label class=full>Name<input name=name value="{{p.name}}"></label>
<div class=full><div style="display:flex;flex-wrap:wrap;gap:10px;font-size:14px">{% for k, w in tradelist %}<label style="flex-direction:row;gap:4px"><input type=checkbox name=trades value="{{k}}"{{' checked' if k in mine}} style="width:auto"> {{w}}</label>{% endfor %}</div></div>
<label>Does<input name=does value="{{p.does}}"></label><label>Usual for<input name=usual value="{{p.usual_for}}"></label>
<label class=full>Note<input name=note value="{{p.note}}"></label>
{% for c in cts %}<input type=hidden name=c_id value="{{c.id}}"><label>Contact — name<input name=c_name value="{{c.name}}"></label><label>Role · number<span style="display:flex;gap:6px"><input name=c_role value="{{c.role}}"><input name=c_phone value="{{c.phone}}" inputmode=tel></span></label>{% endfor %}
<input type=hidden name=c_id value=""><label>New contact — name<input name=c_name></label><label>Role · number<span style="display:flex;gap:6px"><input name=c_role><input name=c_phone inputmode=tel placeholder="10 digits"></span></label>
<div class=full><button class=btn style="background:#0B5F5F;color:#fff">Save</button> <span class=sub>Empty a contact's name and number to remove it (kept on record). <a href="{{url_for('s1059_job_new', person=p.id)}}">+ New job with them</a></span></div></form></div>
</div><div>
<div class=box><b>Their jobs ({{rows|length}} · {{rs(total)}})</b>
<table>{% for v in rows %}<tr><td style="white-space:nowrap">{{dmy(v.j.work_date) or '—'}}</td><td><a href="{{url_for('s1059_job', jid=v.j.id)}}">{{v.title}}</a>{% for l, b in v.papers %} · {{b.stamp_no}}{% endfor %}</td><td>{{rs(v.spend)}}</td><td>{{state(v)}}</td></tr>
{% else %}<tr><td class=muted>None yet.</td></tr>{% endfor %}</table></div>
</div></div>
<script>(function(){function set(){var r=document.querySelector('input[name=rmmsg]:checked');var v=r?r.value:'call';Array.prototype.forEach.call(document.querySelectorAll('form.rmwa input[name=msg]'),function(i){i.value=v;});}
document.addEventListener('change',function(e){if(e.target&&e.target.name=='rmmsg'){set();}});set();})();</script>
</div>"""

VIEW_TPL = CSS + """<div id=rm1059>
<p style="margin:0 0 2px"><a href="{{url_for('s1059_rm')}}">‹ Repair &amp; Maintenance</a></p>
<h2 style="margin:0 0 4px">Your view</h2><p class=muted style="margin:0 0 10px">you only · each block folds · every figure opens to its jobs</p>
<form class=filters method=get>{% for k, w in periods %}<label style="display:flex;gap:4px;align-items:center"><input type=radio name=p value="{{k}}"{{' checked' if per==k}} style="width:auto" onchange="this.form.submit()"> {{w}}</label>{% endfor %}
<label style="display:flex;gap:4px;align-items:center"><input type=checkbox name=clinic value=1{{' checked' if clinic}} style="width:auto" onchange="this.form.submit()"> Clinic only</label></form>
<div class=tot><div><b>{{rs(t.spend)}}</b>Repairs &amp; upkeep, {{pword}} · {{t.n}} job{{'' if t.n==1 else 's'}}<div class=sub>Clinic {{rs(t.clinic)}} · Dr MK {{rs(t.mk)}} · NK {{rs(t.nk)}}</div></div>
<div><b>{{rs(t.unpaid)}}</b>Unpaid now · {{t.unpaid_n}} job{{'' if t.unpaid_n==1 else 's'}}{% if t.oldest %} · oldest {{dmy(t.oldest)[:5]}}{% endif %}</div>
<div><b>{{t.overdue}}</b>Upkeep overdue{% if t.next %}<div class=sub>next: {{t.next}}</div>{% endif %}</div>
<div><b>{{rs(t.diesel_rs)}}</b>Genset diesel, {{pword}}<div class=sub>{{'%g' % t.diesel_l}} L · shown apart — fuel, not a repair</div></div></div>
{% for title, head, rows in blocks %}<details class=box open><summary style="cursor:pointer;font-weight:600">{{title}}</summary><div class=scroll><table><tr>{% for h in head %}<th>{{h}}</th>{% endfor %}</tr>
{% for r in rows %}<tr>{% for c in r %}<td>{{c}}</td>{% endfor %}</tr>{% else %}<tr><td class=muted colspan={{head|length}}>Nothing yet.</td></tr>{% endfor %}</table></div></details>{% endfor %}
<p class=sub>Months with no job show nothing — the section starts from its first entry; older repairs are not back-filled unless you add them.</p>
</div>"""


# ---------------------------------------------------------------------------------------------- S1072: the genset diesel log
DIESEL_SWITCH = "rm.diesel_on"
GENSET_KEY = "rm.genset_asset"
TANKS = (("0", "Khali"), ("25", "¼"), ("50", "½"), ("75", "¾"), ("100", "Full"))
TANK_WORD = {0: "Khali", 25: "¼", 50: "½", 75: "¾", 100: "Full"}
SOURCES = (("pump", "Petrol pump — jerry can"), ("drum", "Drum (ghar se)"), ("tanker", "Tanker / home delivery"))
SOURCE_WORD = dict(SOURCES)
SLIP_EXT = (".jpg", ".jpeg", ".png", ".webp", ".heic", ".pdf")
SLIP_MAX = 12 * 1024 * 1024


def diesel_on(db):
    return (_setting(db, DIESEL_SWITCH, "off") or "").strip().lower() == "on"


# S789 fold: the first may_fuel(), bound once under the name the layer after it calls
def _may_fuel_s1072(db, role=None):
    """The refill screen: the owner always; Shavez (manager) while rm.diesel_on is ON. No reception door (his word, 02-Dec)."""
    role = _role() if role is None else role
    return role == "owner" or (role == "manager" and diesel_on(db))


def genset(db):
    """The machine the refill screen fills: the setting rm.genset_asset (laid by the installer from the first entries)."""
    v = str(_setting(db, GENSET_KEY, "") or "").strip()
    aid = _int(v, 1) if v else None
    if not aid:
        return None
    return db.execute("SELECT * FROM assets WHERE id=?", (aid,)).fetchone()


def tank_word(p):
    if p is None:
        return "—"
    return "%d%%" % int(p)                                            # S1077: the tank in % only (his word)


def fuel_rows(db, aid, start="", end="9999"):
    a = db.execute("SELECT created_at FROM assets WHERE id=?", (aid,)).fetchone()
    if a is None:
        return []
    return db.execute("SELECT * FROM rm_fuel WHERE asset_id=? AND asset_created_at=? AND voided_at='' AND day>=? AND day<? "
                      "ORDER BY day DESC, id DESC", (aid, a["created_at"] or "", start, end)).fetchall()


def fuel_months(rows):
    out = {}
    for r in rows:
        m = out.setdefault(r["day"][:7], {"ym": r["day"][:7], "n": 0, "litres": 0.0, "rupees": 0.0, "tanks": [], "slips": 0})
        m["n"] += 1
        m["litres"] += float(r["litres"])
        m["rupees"] += float(r["rupees"])
        m["tanks"].append("%s → %s" % (tank_word(r["tank_before"]), tank_word(r["tank_after"])))
        m["slips"] += 1 if r["slip_file"] else 0
    for m in out.values():
        m["rpl"] = (m["rupees"] / m["litres"]) if m["litres"] else None
        m["word"] = _ym_word(m["ym"])
    return sorted(out.values(), key=lambda m: m["ym"], reverse=True)


def fuel_total(db, start="", end="9999"):
    """All diesel (every machine) in a period: (rupees, litres, refills) -- shown APART, never in a repair total."""
    try:
        r = db.execute("SELECT COALESCE(SUM(rupees),0), COALESCE(SUM(litres),0), COUNT(*) FROM rm_fuel WHERE voided_at='' AND day>=? AND day<?",
                       (start, end)).fetchone()
        return float(r[0]), float(r[1]), int(r[2])
    except sqlite3.Error:
        return 0.0, 0.0, 0


def _num(v):
    """'20' / '20.5' / 'Rs 1,860' -> float > 0; anything else -> None (the staff screen says it in Hinglish)."""
    try:
        x = _amount(v)
    except Refused:
        return None
    return x if (x is not None and x > 0) else None


def _pct(v, word="Tank % 0 se 100 ke beech likhein."):
    s = str(v if v is not None else "").strip().rstrip("%").strip()
    if not s:
        return None
    x = _int(s, 0, 100)
    if x is None:
        raise Refused(word)
    return x


# S1077: the refill screen's words -- English for the owner (his word 12:13 02-Dec), Roman Hinglish for Shavez
FUEL_WORDS = {
    "en": {"lang": "en", "sub": "log a refill here", "day": "Date filled", "litres": "Litres", "rupees": "Amount (Rs)",
           "before": "Tank before the refill (%)", "after": "Tank after the refill (%)", "source": "Where from", "choose": "— choose —",
           "sources": (("pump", "Petrol pump — jerry can"), ("drum", "Drum (from home)"), ("tanker", "Tanker / home delivery")),
           "file": "Fuel slip — choose a file (photo / PDF)", "noslip": "No slip? It saves without one, marked “no slip”.",
           "save": "Save", "savescan": "Save, then scan the slip", "last": "Last", "pehle": "before", "baad": "after", "noslipw": "no slip",
           "notset": "The genset is not set yet.", "page": "The genset's page — fuel by month",
           "saved": "Saved — %s L, %s, %s.", "slip_on": " Slip attached.",
           "e_future": "A date ahead of today cannot be taken.", "e_litres": "Enter the litres (for example 20).",
           "e_rupees": "Enter the amount (for example 1860).", "e_pct": "Tank % must be between 0 and 100.",
           "e_before": "Enter the tank % before the refill.", "e_after": "Enter the tank % after the refill.",
           "e_type": "Only a photo or a PDF can be the slip.", "e_big": "The slip file is too big (up to 12 MB).",
           "scan_title": "Scan the fuel slip"},
    "hi": {"lang": "hi", "sub": "tank bhara to yahan likhein", "day": "Kab bhara? (date)", "litres": "Kitna litre", "rupees": "Kitne rupaye",
           "before": "Bharne se PEHLE tank kitna tha (%)", "after": "Bharne ke BAAD tank (%)", "source": "Kahan se (pump / drum)",
           "choose": "— chunein —", "sources": SOURCES,
           "file": "Fuel slip — file chunein (photo / PDF)", "noslip": "slip nahi hai? — bina slip bhi save hoga, “no slip” likha rahega",
           "save": "Save", "savescan": "Save karke slip scan karein", "last": "Pichhla", "pehle": "pehle", "baad": "baad",
           "noslipw": "no slip", "notset": "Genset abhi set nahi hai — Dr sahab ko batayein.", "page": "Genset ka page — mahine ka fuel",
           "saved": "Save ho gaya — %s L, %s, %s.", "slip_on": " Slip lag gayi.",
           "e_future": "Aage ki date nahi chalegi.", "e_litres": "Litre sahi likhein (jaise 20).", "e_rupees": "Rupaye sahi likhein (jaise 1860).",
           "e_pct": "Tank % 0 se 100 ke beech likhein.", "e_before": "Bharne se pehle tank kitne % tha — likhein.",
           "e_after": "Bharne ke baad tank kitne % hai — likhein.", "e_type": "Slip ki photo ya PDF hi chalegi.",
           "e_big": "Slip ki file bahut badi hai (12 MB tak).", "scan_title": "Fuel slip scan karein"},
}


def fuel_words(role=None):
    role = _role() if role is None else role
    return FUEL_WORDS["en" if role == "owner" else "hi"]


def _save_slip(f, w=None):
    import os as _os
    import uuid as _uuid
    w = w or FUEL_WORDS["hi"]
    if f is None or not (f.filename or "").strip():
        return ""
    ext = _os.path.splitext(f.filename.lower())[1]
    if ext not in SLIP_EXT:
        raise Refused(w["e_type"])
    data = f.read(SLIP_MAX + 1)
    if not data:
        return ""
    if len(data) > SLIP_MAX:
        raise Refused(w["e_big"])
    d = _os.path.join(AR.UPLOAD_DIR, "rm_fuel")
    _os.makedirs(d, exist_ok=True)
    name = "rm_fuel/%s%s" % (_uuid.uuid4().hex, ext)
    with open(_os.path.join(AR.UPLOAD_DIR, name), "wb") as fh:
        fh.write(data)
    return name


FUEL_TPL = """<!doctype html><html lang={{w.lang}}><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Genset diesel</title>
<style>body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#F4F4F0;color:#1C1C1A}.w{max-width:440px;margin:0 auto;padding:14px}
h2{margin:4px 0}.sub{font-size:13px;color:#5A5A55}label{display:block;margin:10px 0 0;font-size:15px}input,select{display:block;width:100%;box-sizing:border-box;font-size:17px;padding:9px;margin-top:4px;border:1px solid #CFCFC8;border-radius:8px;background:#fff}
.two{display:flex;gap:10px}.two label{flex:1}
button{width:100%;font-size:18px;padding:12px;margin:14px 0 0;border:0;border-radius:10px;background:#0B5F5F;color:#fff}button.alt{background:#fff;color:#0B5F5F;border:2px solid #0B5F5F}
.note{border-radius:8px;padding:10px 12px;margin:8px 0;font-size:15px}.ok{background:#E6F2EE;color:#0E5A45}.bad{background:#FDE8E1;color:#8F2D0E}</style></head>
<body><div class=w><h2>Genset diesel</h2><p class=sub>{{gname}} · {{w.sub}}</p>
{% if msg %}<div class="note {{cls}}">{{msg}}</div>{% endif %}
{% if not gid %}<div class="note bad">{{w.notset}}</div>{% else %}
<form method=post enctype=multipart/form-data>
<label>{{w.day}}<input type=date name=day value="{{f.day}}" max="{{today}}" required></label>
<div class=two><label>{{w.litres}}<input name=litres inputmode=decimal value="{{f.litres}}" required></label>
<label>{{w.rupees}}<input name=rupees inputmode=numeric value="{{f.rupees}}" required></label></div>
<div class=two><label>{{w.before}}<input name=before_pct type=number min=0 max=100 step=1 inputmode=numeric value="{{f.before_pct}}" required></label>
<label>{{w.after}}<input name=after_pct type=number min=0 max=100 step=1 inputmode=numeric value="{{f.after_pct}}" required></label></div>
<label>{{w.source}}<select name=source><option value="">{{w.choose}}</option>{% for k, x in w.sources %}<option value="{{k}}"{{' selected' if f.source==k}}>{{x}}</option>{% endfor %}</select></label>
<label>{{w.file}}<input type=file name=slip accept="image/*,application/pdf"></label>
<p class=sub>{{w.noslip}}</p>
<button name=go value=save>{{w.save}}</button>
<button name=go value=scan class=alt>📷 {{w.savescan}}</button></form>{% endif %}
{% if last %}<p class=sub>{{w.last}}: {{last}}</p>{% endif %}
{% if owner_link %}<p class=sub><a href="{{owner_link}}">{{w.page}}</a></p>{% endif %}</div></body></html>"""

FUEL_BLANK = {"day": "", "litres": "", "rupees": "", "before_pct": "", "after_pct": "", "source": ""}


def _may_slip(db, r):
    """A refill's slip may be added later by the owner, or by the person who entered it, while it has none."""
    return r is not None and not r["voided_at"] and not r["slip_file"] and (_owner() or (r["by_whom"] or "") == (_who() or "?"))


def page_fuel():
    db = AR.get_db()
    if not may_fuel(db):
        return "Yeh screen Dr sahab ke switch on karne par khulegi.", 403
    w = fuel_words()
    g0 = genset(db)
    today = _today()
    f = dict(FUEL_BLANK, day=today.isoformat())
    msg, cls = "", ""
    sv = _int(request.args.get("saved") or "", 1)
    if request.method == "GET" and sv:                                    # back from the slip scan (or a Save)
        r = db.execute("SELECT * FROM rm_fuel WHERE id=? AND voided_at=''", (sv,)).fetchone()
        if r is not None:
            msg, cls = (w["saved"] % ("%g" % r["litres"], rs(r["rupees"]), dmy(r["day"]))) + (w["slip_on"] if r["slip_file"] else ""), "ok"
    if request.method == "POST" and g0 is not None:
        fm = request.form
        f.update({k: (fm.get(k) or "").strip() for k in FUEL_BLANK})
        try:
            day = iso(f["day"]) or today.isoformat()
            if day > today.isoformat():
                raise Refused(w["e_future"])
            lit = _num(f["litres"])
            if not lit or lit > 1000:
                raise Refused(w["e_litres"])
            rup = _num(f["rupees"])
            if not rup or rup > 1000000:
                raise Refused(w["e_rupees"])
            before = _pct(f["before_pct"], w["e_pct"])
            if before is None:
                raise Refused(w["e_before"])
            after = _pct(f["after_pct"], w["e_pct"])
            if after is None:
                raise Refused(w["e_after"])
            src = f["source"] if f["source"] in SOURCE_WORD else ""
            slip = _save_slip(request.files.get("slip"), w)
            fid = db.execute("INSERT INTO rm_fuel(asset_id, asset_created_at, day, litres, rupees, tank_before, tank_after, source, slip_file, "
                             "by_whom, by_role, at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                             (g0["id"], g0["created_at"] or "", day, lit, rup, before, after, src, slip, _who() or "?", _role(), _now())).lastrowid
            _audit(db, None, "fuel_added", {"fuel": fid, "asset": g0["id"], "day": day, "litres": lit, "rupees": rup, "slip": bool(slip)})
            db.commit()
            if fm.get("go") == "scan" and not slip:
                return redirect(url_for("s1077_scan", fid=fid))
            msg, cls = (w["saved"] % (("%g" % lit), rs(rup), dmy(day))) + (w["slip_on"] if slip else ""), "ok"
            f = dict(FUEL_BLANK, day=today.isoformat())
        except Refused as e:
            db.rollback()
            msg, cls = str(e), "bad"
    last = ""
    if g0 is not None:
        lr = fuel_rows(db, g0["id"])
        if lr:
            r = lr[0]
            last = "%s · %g L · %s · %s %s → %s %s%s" % (dmy(r["day"]), r["litres"], rs(r["rupees"]), w["pehle"], tank_word(r["tank_before"]),
                                                       w["baad"], tank_word(r["tank_after"]), "" if r["slip_file"] else " · " + w["noslipw"])
    return render_template_string(FUEL_TPL, f=f, w=w, msg=msg, cls=cls, today=today.isoformat(), last=last,
                                  gid=g0["id"] if g0 is not None else None, gname=(g0["name"] if g0 is not None else ""),
                                  owner_link=(url_for("asset_view", aid=g0["id"]) if (g0 is not None and _role() in ("owner", "manager")) else ""))


def fuel_scan(fid):
    """The slip of a refill just saved, through the scan app's own scanner (scanner_widget.js, used as the asset pages use it)."""
    db = AR.get_db()
    r = db.execute("SELECT * FROM rm_fuel WHERE id=?", (fid,)).fetchone()
    if not may_fuel(db) or r is None:
        abort(404)
    if not _may_slip(db, r):
        return redirect(url_for("s1072_fuel") + "?saved=%d" % fid)
    w = fuel_words()
    cfg = {"title": w["scan_title"], "uploadUrl": url_for("s1077_slip", fid=fid), "fileField": "file", "uploadFields": {},
           "nameBase": "Diesel_slip_" + (r["day"] or ""), "backUrl": url_for("s1072_fuel") + "?saved=%d" % fid,
           "allowIdCard": False, "allowBatch": False}
    widget_url = url_for("scanner_widget_js") + "?v=" + str(AR._widget_version())
    return AR.page(AR.SCAN_TPL, config=cfg, widget_url=widget_url)


def fuel_slip_add(fid):
    """The scanner's upload (or any later slip) for a refill with none: kept as the refill's slip."""
    db = AR.get_db()
    r = db.execute("SELECT * FROM rm_fuel WHERE id=?", (fid,)).fetchone()
    if not may_fuel(db) or r is None:
        abort(404)
    back = url_for("s1072_fuel") + "?saved=%d" % fid
    if not _may_slip(db, r):
        return redirect(back)
    try:
        name = _save_slip(request.files.get("file"), fuel_words())
    except Refused:
        return redirect(back)
    if name:
        n = db.execute("UPDATE rm_fuel SET slip_file=? WHERE id=? AND slip_file='' AND voided_at=''", (name, fid)).rowcount
        if n:
            _audit(db, None, "fuel_slip_added", {"fuel": fid})
        db.commit()
    return redirect(back)


def fuel_slip(fid):
    import os as _os
    from flask import send_file
    db = AR.get_db()
    r = db.execute("SELECT * FROM rm_fuel WHERE id=?", (fid,)).fetchone()
    if r is None or not r["slip_file"] or ".." in r["slip_file"]:
        abort(404)
    p = _os.path.join(AR.UPLOAD_DIR, r["slip_file"])
    if not _os.path.isfile(p):
        abort(404)
    return send_file(p)


def fuel_void(fid):
    db = AR.get_db()
    r = db.execute("SELECT * FROM rm_fuel WHERE id=? AND voided_at=''", (fid,)).fetchone()
    if r is None:
        abort(404)
    db.execute("UPDATE rm_fuel SET voided_at=?, voided_by=? WHERE id=? AND voided_at=''", (_now(), _who() or "owner", fid))
    _audit(db, None, "fuel_voided", {"fuel": fid})
    db.commit()
    flash("Refill of %s voided (kept on record)." % dmy(r["day"]))
    return redirect(url_for("asset_view", aid=r["asset_id"]))


# S789 fold: FOLDS_TPL's final text written once (its later edits folded in).
FOLDS_TPL = """{% if fuel_shown %}<details class=card id=s1072fuel open><summary style="cursor:pointer;font-weight:600">Fuel — by month <span class=muted style="font-weight:400">— diesel this FY {{rs(fy_rs)}} · {{'%g' % fy_l}} L · tank now {{tank_now}}</span></summary>
<p class=muted style="margin:6px 0">litres · rupees · Rs per litre · refills · tank before → after. Diesel is a running cost, not a repair: counted here as fuel, apart from the R&amp;M jobs' total.</p>
<table style="width:100%;border-collapse:collapse;font-size:14px"><tr><th style="text-align:left">Month</th><th style="text-align:left">Refills</th><th style="text-align:left">Litres</th><th style="text-align:left">Rupees</th><th style="text-align:left">Rs / L</th><th style="text-align:left">Tank before → after</th><th style="text-align:left">Slips</th></tr>
{% for m in months %}<tr><td>{{m.word}}</td><td>{{m.n}}</td><td>{{'%g' % m.litres}}</td><td>{{rs(m.rupees)}}</td><td>{{rs(m.rpl) if m.rpl else '—'}}</td><td>{{m.tanks|join(', ')}}</td><td>{{m.slips}}</td></tr>
{% else %}<tr><td colspan=7 class=muted>No refill logged yet.</td></tr>{% endfor %}</table>
<p style="margin:10px 0 4px"><b>Every refill</b> {% if fuel_link %}<a class="btn small" href="{{fuel_link}}">+ Refill</a>{% endif %}</p>
<table style="width:100%;border-collapse:collapse;font-size:14px"><tr><th style="text-align:left">Date</th><th style="text-align:left">Litres</th><th style="text-align:left">Rupees</th><th style="text-align:left">Before → after</th><th style="text-align:left">From</th><th style="text-align:left">Slip</th><th style="text-align:left">Entered by</th><th></th></tr>
{% for r in rows %}<tr><td>{{dmy(r.day)}}</td><td>{{'%g' % r.litres}}</td><td>{{rs(r.rupees)}}</td><td>{{tw(r.tank_before)}} → {{tw(r.tank_after)}}</td><td>{{srcw.get(r.source, '—')}}</td>
<td>{% if r.slip_file %}<a href="{{url_for('s1072_slip', fid=r.id)}}" target=_blank>slip</a>{% else %}no slip{% endif %}</td><td>{{r.by_whom}}</td>
<td>{% if owner %}<form method=post action="{{url_for('s1072_void', fid=r.id)}}" style="margin:0" onsubmit="return confirm('Void this refill? It is kept on record, out of every total.')"><button class="btn small">void</button></form>{% endif %}</td></tr>
{% else %}<tr><td colspan=8 class=muted>None yet.</td></tr>{% endfor %}</table></details>{% endif %}"""


# S789 fold: the first machine_folds(), bound once under the name the layer after it calls
def _machine_folds_pre1213(a):
    """For the machine page (asset_machine's S1072 hook): Service & repairs (this machine's R&M jobs) and, for the genset or any
    machine with a refill, Fuel by month and every refill. '' for anyone who may not see R&M."""
    db = AR.get_db()
    owner = _owner()
    if not may_see(db):
        return ""
    jl = [v for v in jobs(db, owner) if v["j"]["asset_id"] == a["id"] and (v["j"]["asset_created_at"] or "") == (a["created_at"] or "")]
    ups = [u for u in upkeep(db, owner, jl)]
    g0 = genset(db)
    rows = fuel_rows(db, a["id"])
    fuel_shown = bool(rows) or (g0 is not None and g0["id"] == a["id"])
    if not jl and not fuel_shown:
        return ""
    t = _today()
    fy = datetime.date(t.year if t.month >= 4 else t.year - 1, 4, 1).isoformat()
    fyr = [r for r in rows if r["day"] >= fy]
    return render_template_string(FOLDS_TPL, jobs=jl, jtotal=sum(v["spend"] for v in jl), up=(ups[0] if ups else None), rs=rs, dmy=dmy, stamp=_stamp,
                                  fuel_shown=fuel_shown, months=fuel_months(rows), rows=rows, tw=tank_word, srcw=SOURCE_WORD, owner=owner,
                                  fy_rs=sum(float(r["rupees"]) for r in fyr), fy_l=sum(float(r["litres"]) for r in fyr),
                                  tank_now=(tank_word(rows[0]["tank_after"]) if rows else "—"),
                                  fuel_link=(url_for("s1072_fuel") if may_fuel(db) else ""))


def setup_genset(db):
    """The installer's data step: rm.genset_asset from the first entries' record ('... asset N ...'), once; never overwritten."""
    if str(_setting(db, GENSET_KEY, "") or "").strip():
        return "genset already set (machine %s)" % _setting(db, GENSET_KEY, "")
    v = str(_setting(db, FIRST_KEY, "") or "")
    m = re.search(r"\basset (\d+)\b", v)
    if not m:
        return "genset NOT set: the first entries' record names no machine -- nothing written"
    aid = int(m.group(1))
    a = db.execute("SELECT id, name FROM assets WHERE id=?", (aid,)).fetchone()
    if a is None or "genset" not in (a["name"] or "").lower():
        return "genset NOT set: machine %d is not the genset -- nothing written" % aid
    db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (GENSET_KEY, str(aid)))
    _audit(db, None, "genset_set", {"asset": aid})
    return "genset set: machine %d (%s)" % (aid, a["name"])


def _gate(fn):
    def w(*a, **k):
        if not may_see(AR.get_db()):
            return OFF_LINE, 403
        return fn(*a, **k)
    w.__name__ = fn.__name__
    return w


def _owner_only(fn):
    def w(*a, **k):
        if not _owner():
            abort(403)
        return fn(*a, **k)
    w.__name__ = fn.__name__
    return w


def _ym_word(ym):
    try:
        return datetime.date(int(ym[:4]), int(ym[5:7]), 1).strftime("%B %Y")
    except (ValueError, TypeError):
        return "No date"


# S789 fold: the first _ctx(), bound once under the name the layer after it calls
def _ctx_pre1220():
    return dict(rs=rs, dmy=dmy, trades=TRADES, places=PLACES, fws=FOR_WHOM, paids=PAID, roles=ROLE_WORD, msgs=MSGS,
                roleopts=[r for r in ROLES if r[0] != "paper"], mobile=is_mobile, today=_today().isoformat(),
                get_flashed_messages=get_flashed_messages)


# S789 fold: the first page_main(), bound once under the name the layer after it calls
def _page_main_pre1221():
    db = AR.get_db()
    owner = _owner()
    a = request.args
    f = {"trade": a.get("trade", ""), "person": a.get("person", ""), "machine": a.get("machine", ""), "place": a.get("place", ""),
         "clinic": owner and a.get("clinic") == "1"}
    f["any"] = any(f.values())
    allrows = jobs(db, owner)
    rows = [v for v in allrows if (not f["trade"] or v["j"]["trade"] == f["trade"]) and (not f["person"] or str(v["j"]["person_id"]) == f["person"])
            and (not f["machine"] or str(v["j"]["asset_id"]) == f["machine"]) and (not f["place"] or v["j"]["place"] == f["place"])
            and (not f["clinic"] or v["j"]["for_whom"] != "mk")]
    t = _today()
    this, last = t.strftime("%Y-%m"), (t.replace(day=1) - datetime.timedelta(days=1)).strftime("%Y-%m")
    up = upkeep(db, owner, rows)
    tot = {"open_n": len([v for v in rows if not v["paid"]]), "unpaid": sum(v["spend"] for v in rows if not v["paid"]),
           "this": sum(v["spend"] for v in rows if v["month"] == this), "this_n": len([v for v in rows if v["month"] == this]),
           "this_word": t.strftime("%b"), "last": sum(v["spend"] for v in rows if v["month"] == last),
           "last_n": len([v for v in rows if v["month"] == last]), "last_word": _ym_word(last).split(" ")[0],
           "next_word": dmy(up[0]["due"]) if up else "—", "next_sub": up[0]["title"] if up else ""}
    g0 = genset(db)                                                   # S1072: the month's diesel, apart
    if g0 is not None:
        _d = fuel_total(db, this + "-01", (t.replace(day=28) + datetime.timedelta(days=4)).replace(day=1).isoformat())
        tot.update(diesel=(_d[0], _d[1]), gen_href=url_for("asset_view", aid=g0["id"]))
    else:
        tot.update(diesel=None, gen_href="")
    months = {}
    for v in rows:
        m = months.setdefault(v["month"], {"ym": v["month"], "word": _ym_word(v["month"]), "rows": [], "total": 0.0, "n": 0,
                                           "clinic": 0.0, "mk": 0.0, "nk": 0.0})
        m["rows"].append(v)
        m["total"] += v["spend"]
        m["n"] += 1
        if v["j"]["for_whom"] in ("clinic", "mk", "nk"):
            m[v["j"]["for_whom"]] += v["spend"]
    opn = [v for v in rows if (not v["paid"]) or v["fill"] or v["j"]["confirm"]]
    ren = {}
    for u in up:
        try:
            it = renewal_of(db, u["j"]["id"])
        except sqlite3.Error:
            it = None
        if it is not None:
            ren[u["j"]["id"]] = it
    return AR.page(MAIN_TPL, tot=tot, open=opn, months=sorted(months.values(), key=lambda m: m["ym"], reverse=True), up=up, ren=ren,
                   loose=loose_papers(db, owner), f=f, plist=people(db), mlist=machines(db, owner), **_ctx())


# S789 fold: the first _job_form_defaults(), bound once under the name the layer after it calls
def _job_form_defaults_pre1213(db, owner):
    a = request.args
    d = {"title": "", "trade": "", "place": "", "what": "", "work_date": None, "person_id": None, "asset_id": None, "for_whom": "",
         "final_amount": None, "paid_mode": "", "paid_on": None, "repeat_months": None, "note": ""}
    again = _int(a.get("again") or request.form.get("again") or "", 1)
    if again:
        o = job(db, again)
        if visible(o, owner):
            d.update({k: o[k] for k in ("title", "trade", "place", "person_id", "asset_id", "for_whom", "repeat_months")})
        else:
            again = None
    pid = _int(a.get("person") or "", 1)
    if pid and person(db, pid):
        d["person_id"] = pid
    paper = None
    pv = _int(a.get("paper") or request.form.get("paper") or "", 1)
    if pv:
        paper = next((b for b in loose_papers(db, owner) if b["id"] == pv), None)
        if paper is not None:
            d["work_date"] = paper["bill_date"]
            d["for_whom"] = "clinic"                                  # a loose R&M paper is on the clinic lane: its place says Clinic
            d["person_id"] = d["person_id"] or person_by_name(db, paper["vendor"])
    return d, again, paper


def _form_fields(form):
    keys = ("title", "trade", "place", "what", "work_date", "person", "machine", "for_whom", "final", "paid", "paid_on", "repeat", "note")
    return {k: form.get(k, "") for k in keys}


def page_job_new():
    db = AR.get_db()
    owner = _owner()
    d, again, paper = _job_form_defaults(db, owner)
    if request.method == "POST":
        try:
            fields = _clean(db, _form_fields(request.form), owner)
            if paper is not None and fields.get("for_whom") != "clinic":
                raise Refused("%s is on the clinic lane — its job is a Clinic job. (Move the paper on the desk to change that.)" % _stamp(paper))
            jid = make_job(db, fields, owner, made_from=(paper["id"] if paper is not None else None), again_of=again)
            if paper is not None:
                dk = paper["doc_kind"] or "bill"
                link_paper(db, jid, paper, "estimate" if dk == "estimate" else ("bill" if dk == "bill" else ("receipt" if dk in NOT_JOB else "paper")))
            conf = _confirm_line(db, jid, None, fields, owner)
            if conf:
                db.execute("UPDATE rm_job SET confirm=? WHERE id=?", (conf, jid))
            sync_safe(db)                                             # S1068
            db.commit()
            _state(db)
            flash("Job %s made." % job_no(jid))
            return redirect(url_for("s1059_job", jid=jid))
        except Refused as e:
            db.rollback()
            flash(str(e))
            fm = request.form
            d.update({k: fm.get(k) for k in ("title", "trade", "place", "what", "for_whom", "note") if k in fm})
            d.update(person_id=_int(fm.get("person") or "", 1), asset_id=_int(fm.get("machine") or "", 1), paid_mode=fm.get("paid") or "",
                     repeat_months=_int(fm.get("repeat") or "", 1, 120))
            for k, src in (("work_date", "work_date"), ("paid_on", "paid_on")):
                try:
                    d[k] = iso(fm.get(src))
                except Refused:
                    d[k] = None
            try:
                d["final_amount"] = _amount(fm.get("final"))
            except Refused:
                d["final_amount"] = None
    return AR.page(JOB_TPL, v=None, d=d, again=again, paper=paper, pr=(paper["total_amount"] if paper is not None else None),
                   plist=people(db), mlist=machines(db, owner), next_due=None, loose=[], cts=[], hist=[], items={}, made_from="", elsewhere=[], **_ctx())


def post_void(jid):
    """The owner voids a job made by mistake: kept on record (voided_at), out of every total and list; its paper links voided too,
    so its papers wait under 'Papers not yet made into a job'. Nothing is deleted; the papers are not moved."""
    db = AR.get_db()
    j = job(db, jid)
    if j is None:
        abort(404)
    now, who = _now(), _who() or "system"
    db.execute("UPDATE rm_job SET voided_at=?, voided_by=? WHERE id=? AND voided_at=''", (now, who, jid))
    db.execute("UPDATE rm_job_paper SET voided_at=?, voided_by=? WHERE job_id=? AND voided_at=''", (now, who, jid))
    _audit(db, jid, "job_voided", {})
    _s1671(db)
    sync_safe(db)                                                     # S1068: its Renewals item closed
    db.commit()
    _state(db)
    flash("%s voided (kept on record)." % job_no(jid))
    return redirect(url_for("s1059_rm"))


# S789 fold: the first _hist_text(), bound once under the name the layer after it calls
def _hist_text_pre1220(a):
    try:
        d = json.loads(a["detail"] or "{}")
    except ValueError:
        d = {}
    if a["action"] == "job_made":
        return "job made" + ((" from paper %s" % d.get("from")) if d.get("from") else "") + ((" (done again of %s)" % job_no(d["again_of"])) if d.get("again_of") else "")
    if a["action"] == "job_changed":
        to = d.get("to") or {}
        return "changed: " + ", ".join("%s → %s" % (k.replace("_", " "), "" if v is None else v) for k, v in to.items() if k != "asset_created_at")
    if a["action"] == "paper_joined":
        return "paper %s joined (%s)" % (d.get("stamp", ""), ROLE_WORD.get(d.get("role"), ""))
    if a["action"] == "tap":
        return "%s to %s%s" % ("Call" if d.get("channel") == "call" else "WhatsApp", d.get("name") or "contact", (" — " + MSG_WORD.get(d.get("msg"), "")) if d.get("msg") else "")
    return a["action"].replace("_", " ")


def page_job(jid):
    db = AR.get_db()
    owner = _owner()
    j = job(db, jid)
    if not visible(j, owner):
        abort(404)
    if request.method == "POST":
        try:
            fields = _clean(db, _form_fields(request.form), owner, old=j)
            here = papers_of(db, jid)                                  # read BEFORE For whom changes: the papers still on R&M
            _before, ch = update_job(db, jid, fields, owner)
            left = elsewhere_of(db, jid) if "for_whom" in ch else []
            if "for_whom" in ch:
                for _l, b in here:
                    _place_paper(db, b, ch["for_whom"])
            sync_safe(db)                                             # S1068
            db.commit()
            _state(db)
            flash(("Saved." if ch else "Saved — nothing changed.") + ((" Not moved (placed elsewhere by a person): %s." %
                                                                       ", ".join(_stamp(b) for _l, b in left if not any(b["id"] == x["id"] for _y, x in here))) if left else ""))
        except Refused as e:
            db.rollback()
            flash(str(e))
        return redirect(url_for("s1059_job", jid=jid))
    v = view_row(db, j)
    items = {}
    for _l, b in v["papers"]:
        ln = db.execute("SELECT item_name, amount FROM bill_items WHERE bill_id=? ORDER BY id LIMIT 12", (b["id"],)).fetchall()
        items[b["id"]] = " · ".join(("%s %s" % (r[0], rs(r[1])[3:]) if r[1] is not None else r[0]) for r in ln if r[0])
    hist = [{"at": a["at"], "who": a["who"], "text": _hist_text(a)} for a in
            db.execute("SELECT * FROM rm_audit WHERE job_id=? ORDER BY id DESC LIMIT 40", (jid,)).fetchall()]
    mf = _bill(db, j["made_from"]) if j["made_from"] else None
    nd = due_after(j["work_date"], j["repeat_months"]) if (j["repeat_months"] and j["work_date"]) else None
    ml = machines(db, owner)
    if j["asset_id"] and j["asset_id"] not in {a for a, _n in ml}:   # the job's own machine stays offered (review R5)
        a0 = machine(db, j["asset_id"])
        if a0 is not None and (owner or a0["id"] in {a for a, _n in machines(db, True)} and not a0["hidden"]):
            ml = ml + [(a0["id"], a0["name"])]
    return AR.page(JOB_TPL, v=v, d=j, again=None, paper=None, pr=v["printed"], plist=people(db), mlist=ml, next_due=nd,
                   loose=loose_papers(db, owner), cts=(contacts(db, j["person_id"]) if j["person_id"] else []), hist=hist, items=items,
                   elsewhere=elsewhere_of(db, jid),
                   made_from=_stamp(mf) if mf else "", **_ctx())


# S789 fold: the first _place_paper(), bound once under the name the layer after it calls
def _place_paper_pre1220(db, b, fw):
    """A job's For whom changed on its card -> its papers move as the desk would place them (sorting_desk's S1059 helper)."""
    sd = sys.modules.get("sorting_desk")
    if sd is None or not hasattr(sd, "_s1059_lane"):
        raise Refused("The sorting desk is not mounted — the papers cannot follow For whom now.")
    try:
        sd._s1059_lane(db, b, fw, b["status"])
    except Exception as ex:                                          # noqa: BLE001 -- the desk's DeskError: a refusal, never a 500
        if type(ex).__name__ == "DeskError":
            raise Refused(str(ex))
        raise
    b2 = _bill(db, b["id"])
    cp = sys.modules.get("clinic_papers")
    if (fw == "clinic" and cp is not None and b2["status"] == "draft" and (b2["doc_kind"] or "") not in NOT_JOB
            and not ((b2["doc_kind"] or "") == "challan" and (b2["challan_state"] or "awaiting") != "final")):
        try:
            cp._accept(db, b2["id"], _who() or "system")              # as the desk's Save accepts a clinic group's paper
        except Exception as ex:                                      # noqa: BLE001
            print("S1059 accept after For whom: %s" % ex, file=sys.stderr)


def post_join():
    db = AR.get_db()
    owner = _owner()
    jid = _int(request.form.get("job") or "", 1)
    j = job(db, jid or 0)
    if not visible(j, owner):
        abort(404)
    try:
        b = next((x for x in loose_papers(db, owner) if x["id"] == _int(request.form.get("paper") or "", 1)), None)
        if b is None:
            raise Refused("That paper is not waiting on Repair & maintenance.")
        if (j["for_whom"] or "") != "clinic":
            _place_paper(db, b, j["for_whom"])
        role = request.form.get("role") or "bill"
        link_paper(db, jid, b, role if role in ROLE_WORD else "paper")
        db.commit()
        flash("Joined %s." % _stamp(b))
    except Refused as e:
        db.rollback()
        flash(str(e))
    return redirect(url_for("s1059_job", jid=jid))


def _person_rows(db, owner, trade=""):
    allj = jobs(db, owner)
    out = []
    for p in people(db):
        if trade and trade not in (p["trades"] or "").split(","):
            continue
        mine = [v for v in allj if v["j"]["person_id"] == p["id"]]
        cs = contacts(db, p["id"])
        out.append({"p": p, "trades": ", ".join(TRADE_WORD[t] for t in (p["trades"] or "").split(",") if t in TRADE_WORD) or "—",
                    "nc": len(cs), "roles": ", ".join(c["role"].lower() for c in cs if c["role"]), "n": len(mine),
                    "paid": sum(v["spend"] for v in mine if v["paid"]), "unpaid": sum(v["spend"] for v in mine if not v["paid"]),
                    "last": max((v["j"]["work_date"] or "" for v in mine), default="")})
    return out


def _save_contacts(db, pid, form, existing=None):
    ids = form.getlist("c_id") if existing is not None else [""] * len(form.getlist("c_name"))
    names, rls, phs = form.getlist("c_name"), form.getlist("c_role"), form.getlist("c_phone")
    have = {c["id"]: c for c in (existing or [])}
    n = 0
    for i in range(min(len(ids), len(names), len(rls), len(phs))):
        nm, rl = _txt(names[i], 60), _txt(rls[i], 40)
        ph = phone(phs[i])
        cid = _int(ids[i], 1) if ids[i] else None
        if cid and cid in have:
            c = have[cid]
            if not nm and not ph:
                db.execute("UPDATE rm_contact SET active=0 WHERE id=?", (cid,))
                _audit(db, None, "contact_removed", {"person": pid, "contact": cid})
            elif (c["name"], c["role"], c["phone"]) != (nm, rl, ph):
                db.execute("UPDATE rm_contact SET name=?, role=?, phone=? WHERE id=?", (nm, rl, ph, cid))
                _audit(db, None, "contact_changed", {"person": pid, "contact": cid, "name": nm, "role": rl, "phone": "changed" if c["phone"] != ph else "same"})
        elif nm or ph:
            srt = (db.execute("SELECT COALESCE(MAX(sort),0) FROM rm_contact WHERE person_id=?", (pid,)).fetchone()[0] or 0) + 1
            c2 = db.execute("INSERT INTO rm_contact(person_id, name, role, phone, sort, added_by, added_at) VALUES(?,?,?,?,?,?,?)",
                            (pid, nm, rl, ph, srt, _who() or "system", _now())).lastrowid
            _audit(db, None, "contact_added", {"person": pid, "contact": c2, "name": nm, "role": rl})
            n += 1
    return n


def page_people():
    db = AR.get_db()
    owner = _owner()
    if request.method == "POST":
        try:
            pid = add_person(db, request.form.get("name"), request.form.getlist("trades"), request.form.get("does"),
                             request.form.get("usual"), request.form.get("note"))
            _save_contacts(db, pid, request.form)
            db.commit()
            flash("Added %s." % _txt(request.form.get("name"), 80))
            return redirect(url_for("s1059_person", pid=pid))
        except Refused as e:
            db.rollback()
            flash(str(e))
    ft = request.args.get("trade", "")
    return AR.page(PEOPLE_TPL, rows=_person_rows(db, owner, ft), ft=ft, **_ctx())


def msg_text(key, j=None, who=""):
    what = (j["title"] or j["what"] or TRADE_WORD.get(j["trade"], "")) if j is not None else ""
    what = what or "kaam"
    sign = (" — " + who) if who else ""
    if key == "call":
        return "%s: %s ke liye aapko bulana hai%s. Kab aa sakte hain?%s" % (CLINIC_NAME, what, (" (%s)" % j["place"]) if (j is not None and j["place"]) else "", sign)
    if key == "due":
        due = (due_after(j["work_date"], j["repeat_months"]) or "") if (j is not None and j["work_date"] and j["repeat_months"]) else ""
        return "%s: %s ki service due hai%s. Kab aa sakte hain?%s" % (CLINIC_NAME, what, (" (%s)" % dmy(due)) if due else "", sign)
    if key == "paid":
        amt = spend(j, printed(AR.get_db(), j["id"])) if j is not None else 0
        return "%s: %s%s ka payment %s ho gaya hai. Dhanyavaad.%s" % (CLINIC_NAME, what, (" (%s)" % dmy(j["work_date"])) if (j is not None and j["work_date"]) else "",
                                                                     rs(amt) if amt else "", sign)
    return ""


def page_person(pid):
    db = AR.get_db()
    owner = _owner()
    p = person(db, pid)
    if p is None or not p["active"]:
        abort(404)
    if request.method == "POST":
        try:
            name = _txt(request.form.get("name"), 80)
            if not name:
                raise Refused("The name cannot be empty.")
            trs = [t for t in request.form.getlist("trades") if t in TRADE_WORD]
            new = (name, ",".join(trs), _txt(request.form.get("does"), 200), _txt(request.form.get("usual"), 200), _txt(request.form.get("note"), 400))
            if new != (p["name"], p["trades"], p["does"], p["usual_for"], p["note"]):
                db.execute("UPDATE rm_person SET name=?, trades=?, does=?, usual_for=?, note=?, changed_by=?, changed_at=? WHERE id=?",
                           new + (_who(), _now(), pid))
                _audit(db, None, "person_changed", {"person": pid, "name": name, "trades": trs})
            _save_contacts(db, pid, request.form, contacts(db, pid))
            db.commit()
            flash("Saved.")
        except Refused as e:
            db.rollback()
            flash(str(e))
        return redirect(url_for("s1059_person", pid=pid))
    rows = [v for v in jobs(db, owner) if v["j"]["person_id"] == pid]
    return AR.page(PERSON_TPL, p=p, cts=contacts(db, pid), rows=rows, total=sum(v["spend"] for v in rows), mine=(p["trades"] or "").split(","),
                   tradelist=TRADES, trades=", ".join(TRADE_WORD[t] for t in (p["trades"] or "").split(",") if t in TRADE_WORD),
                   example=msg_text("call", None, "Reception"), **{k: v for k, v in _ctx().items() if k != "trades"})


def post_tap():
    """A Call / WhatsApp tap: recorded (who, when, which contact, job and message), then the tapping phone's own tel: / wa.me.
    Nothing is sent by the server."""
    db = AR.get_db()
    owner = _owner()
    c = db.execute("SELECT * FROM rm_contact WHERE id=? AND active=1", (_int(request.form.get("contact") or "", 1) or 0,)).fetchone()
    if c is None or not c["phone"]:
        abort(404)
    jid = _int(request.form.get("job") or "", 1)
    j = job(db, jid) if jid else None
    if jid and not visible(j, owner):
        abort(404)
    ch = "call" if request.form.get("channel") == "call" else "wa"
    key = request.form.get("msg") or ""
    key = key if key in MSG_WORD else ("call" if ch == "wa" else "")
    if ch == "wa":
        href = wa_href(c["phone"], msg_text(key, j, _who()))
        if not href:
            abort(400)
    else:
        href, key = tel_href(c["phone"]), ""
    db.execute("INSERT INTO rm_msg(at, who, person_id, contact_id, job_id, msg, channel) VALUES(?,?,?,?,?,?,?)",
               (_now(), _who(), c["person_id"], c["id"], jid, key, ch))
    _audit(db, jid, "tap", {"contact": c["id"], "name": c["name"], "channel": ch, "msg": key})
    db.commit()
    return redirect(href)


PERIODS = (("fy", "This FY"), ("12m", "Last 12 months"), ("lm", "Last month"))


def page_view():
    db = AR.get_db()
    per = request.args.get("p") if request.args.get("p") in dict(PERIODS) else "fy"
    clinic = request.args.get("clinic") == "1"
    t = _today()
    if per == "fy":
        start, end = datetime.date(t.year if t.month >= 4 else t.year - 1, 4, 1).isoformat(), "9999"
        pword = "this FY (Apr %d →)" % (t.year if t.month >= 4 else t.year - 1)
    elif per == "12m":
        start, end, pword = add_months(t.isoformat(), -12), "9999", "last 12 months"
    else:
        lm = t.replace(day=1) - datetime.timedelta(days=1)
        start, end, pword = lm.replace(day=1).isoformat(), t.replace(day=1).isoformat(), _ym_word(lm.strftime("%Y-%m"))
    allj = [v for v in jobs(db, True) if not (clinic and v["j"]["for_whom"] == "mk")]
    rows = [v for v in allj if start <= (v["j"]["work_date"] or (v["j"]["made_at"] or "")[:10]) < end]
    unpaid = [v for v in allj if not v["paid"]]
    up = upkeep(db, True, allj)
    tt = {"spend": sum(v["spend"] for v in rows), "n": len(rows), "unpaid": sum(v["spend"] for v in unpaid), "unpaid_n": len(unpaid),
          "oldest": min((v["j"]["work_date"] for v in unpaid if v["j"]["work_date"]), default=""), "overdue": len([u for u in up if u["due"] < t.isoformat()]),
          "next": ("%s %s" % (up[0]["title"], dmy(up[0]["due"]))) if up else ""}
    for k in ("clinic", "mk", "nk"):
        tt[k] = sum(v["spend"] for v in rows if v["j"]["for_whom"] == k)
    _d = fuel_total(db, start, end)                                   # S1072: diesel apart
    tt["diesel_rs"], tt["diesel_l"] = _d[0], _d[1]

    def agg(keyf):
        d = {}
        for v in rows:
            k = keyf(v)
            x = d.setdefault(k, {"s": 0.0, "n": 0, "u": 0.0, "last": "", "c": 0.0, "m": 0.0, "nk": 0.0})
            x["s"] += v["spend"]
            x["n"] += 1
            x["u"] += 0 if v["paid"] else v["spend"]
            x["last"] = max(x["last"], v["j"]["work_date"] or "")
            x[{"clinic": "c", "mk": "m", "nk": "nk"}.get(v["j"]["for_whom"], "c")] += v["spend"]
        return d
    bm = agg(lambda v: v["month"])
    bt = agg(lambda v: v["trade"] or "to fill")
    bp = agg(lambda v: v["person"]["name"] if v["person"] else "to fill")
    bmc = agg(lambda v: v["machine"]["name"] if v["machine"] else "")
    bpl = agg(lambda v: v["j"]["place"] or "to fill")
    nxt = {}
    for u in up:
        if u["machine"]:
            nxt.setdefault(u["machine"]["name"], "%s %s" % (u["title"], dmy(u["due"])))
    blocks = [("By month", ("Month", "Spend", "Jobs", "Clinic · Dr MK · NK"),
               [(_ym_word(k), rs(x["s"]), x["n"], "%s · %s · %s" % (rs(x["c"])[3:], rs(x["m"])[3:], rs(x["nk"])[3:])) for k, x in sorted(bm.items(), reverse=True)]),
              ("By trade", ("Trade", "Spend", "Jobs", "Last"), [(k, rs(x["s"]), x["n"], dmy(x["last"])) for k, x in sorted(bt.items(), key=lambda kv: -kv[1]["s"])]),
              ("By contractor / technician", ("Person", "Spend", "Jobs", "Unpaid", "Last"),
               [(k, rs(x["s"]), x["n"], rs(x["u"]) if x["u"] else "—", dmy(x["last"])) for k, x in sorted(bp.items(), key=lambda kv: -kv[1]["s"])]),
              ("By machine", ("Machine", "Repairs & service", "Next upkeep"),
               [(k, "%s · %d job%s" % (rs(x["s"]), x["n"], "" if x["n"] == 1 else "s"), nxt.get(k, "—")) for k, x in sorted(bmc.items(), key=lambda kv: -kv[1]["s"]) if k]),
              ("By place", ("Place", "Spend", "Jobs"), [(k, rs(x["s"]), x["n"]) for k, x in sorted(bpl.items(), key=lambda kv: -kv[1]["s"])])]
    return AR.page(VIEW_TPL, t=tt, blocks=blocks, per=per, periods=PERIODS, clinic=clinic, pword=pword, rs=rs, dmy=dmy)


# S789 fold: the first console_line(), bound once under the name the layer after it calls
def _console_line_pre1372(db):
    """For the parent's console (K4 asks the parent to show it): 'R&M: 1 open · Rs 5,200 unpaid · next upkeep ...'. '' on any error."""
    try:
        rows = jobs(db, True)
        un = [v for v in rows if not v["paid"]]
        up = upkeep(db, True, rows)
        return "R&M: %d open · %s unpaid%s" % (len(un), rs(sum(v["spend"] for v in un)),
                                              (" · next upkeep %s %s" % (up[0]["title"], dmy(up[0]["due"]))) if up else "")
    except Exception:                                                # noqa: BLE001
        return ""


# S789 fold: the first menu_items(), bound once under the name the layer after it calls
def _menu_s1059(role):
    """The scan app's bar: 'Repair & maintenance' -- the owner; a manager while rm.on is ON. Nothing for anyone else."""
    try:
        if role == "owner" or (role == "manager" and switch_on(AR.get_db())):
            return [("s1059_rm", "Repair & maintenance", url_for("s1059_rm"))]
    except Exception:                                                # noqa: BLE001
        pass
    return []


# ---------------------------------------------------------------------------------------------- the first entries (data step)
FIRST = {"stamp": "B-0368", "vendor_word": "agarwal associates", "printed": 5593.0, "final": "5200", "machine": "Genset — Eicher 15 kVA",
         "machine_note": "Generator room · its battery place is asset 20 (Generator battery) on the Batteries page · made by S1059 (his word 08:22 02-Dec-2026)",
         "person": "Agarwal Associates", "person_does": "genset service, repairs, spares (Eicher)", "person_usual": "Genset service — every 6 months",
         "person_note": "Paid on estimate — no bill comes.", "title": "Genset service",
         "what": "oil + diesel filters, coolant, pipe, lub oil 7.5 L", "place": "Generator room", "repeat": "6",
         "note": "Estimate slip; final settled at Rs 5,200 on the side of the paper."}


def _first_why(db, b):
    """'' when B-0368 is exactly as read on 02-Dec -- else why not (cold review M3: its lane, its group, any person's tap since)."""
    st = FIRST["stamp"]
    if b is None:
        return "%s is not on this database" % st
    if FIRST["vendor_word"] not in re.sub(r"\s+", " ", (b["vendor"] or "").lower()):
        return "%s's supplier is not as read on 02-Dec" % st
    if b["total_amount"] is None or abs(float(b["total_amount"]) - FIRST["printed"]) >= 0.5:
        return "%s's printed total is not as read on 02-Dec" % st
    if ((b["lane"] or "clinic") != "other_doc" or (b["subgroup"] or "") or (b["doc_kind"] or "") != "challan" or b["status"] == "rejected"
            or b["page_of"] or b["dup_of"]):
        return "%s has been placed or set aside since 02-Dec (a person's place stands)" % st
    if db.execute("SELECT 1 FROM bill_audit WHERE bill_id=? AND action IN ('relane','subgroup','desk_saved','doc_kind') LIMIT 1", (b["id"],)).fetchone():
        return "%s has been placed by a person since 02-Dec (a person's place stands)" % st
    if job_on_paper(db, b["id"]) is not None:
        return "%s is already on a job" % st
    if db.execute("SELECT COUNT(*) FROM rm_job").fetchone()[0]:
        return "a job already exists -- RM-0001 would not be its number"
    return ""


def first_entries(db_path, dry=False):
    """Once, on his server line (done-key rm.first_s1059). Through the desk's OWN Save (sorting_desk.save) under an owner's
    identity, so B-0368 is placed exactly as a desk tap would place it. Returns one line for the installer."""
    ar = AR
    if ar is None:
        return "first entries NOT made: the scan app is not loaded -- nothing written"
    sd = sys.modules.get("sorting_desk")
    db = sqlite3.connect(db_path, timeout=20)
    db.row_factory = sqlite3.Row
    try:
        ensure(db)
        if _setting(db, FIRST_KEY, ""):
            return "first entries: already made (%s)" % _setting(db, FIRST_KEY, "")
        if sd is None or not hasattr(sd, "save"):
            return "first entries NOT made: the sorting desk is not mounted -- nothing written"
        import os
        if os.path.realpath(ar.DB_PATH) != os.path.realpath(db_path):
            return "first entries NOT made: the app's database is not %s -- nothing written" % db_path
        b = db.execute("SELECT * FROM bills WHERE upper(stamp_no)=?", (FIRST["stamp"],)).fetchone()
        why = _first_why(db, b)
        if b is None:
            why = "%s is not on this database" % FIRST["stamp"]
        elif FIRST["vendor_word"] not in re.sub(r"\s+", " ", (b["vendor"] or "").lower()):
            why = "%s's supplier is not as read on 02-Dec" % FIRST["stamp"]
        elif b["total_amount"] is None or abs(float(b["total_amount"]) - FIRST["printed"]) >= 0.5:
            why = "%s's printed total is not as read on 02-Dec" % FIRST["stamp"]
        if why:
            return "first entries NOT made: %s -- nothing written; make it on the desk if wanted" % why
        if dry:
            return "first entries: ready (dry run, nothing written)"
        u = db.execute("SELECT * FROM users WHERE role='owner' AND active=1 ORDER BY id LIMIT 1").fetchone()
        if u is None:
            return "first entries NOT made: no owner login on this database -- nothing written"
        with ar.app.test_request_context("/rm/first"):
            g.user = {"id": u["id"], "username": u["username"], "role": "owner", "display_name": "S1059 first entries (his word 08:22 02-Dec)"}
            ar_db = ar.get_db()
            try:
                ar_db.execute("BEGIN IMMEDIATE")
                again_why = _first_why(ar_db, ar_db.execute("SELECT * FROM bills WHERE upper(stamp_no)=?", (FIRST["stamp"],)).fetchone())
                if again_why:
                    raise Refused(again_why)
                ent = ar_db.execute("SELECT id FROM entities WHERE name=?", ("Dr Manoj Clinic",)).fetchone()
                loc = ar.entity_default_location_id("Dr Manoj Clinic")
                if loc is None:
                    loc = ar_db.execute("SELECT id FROM locations ORDER BY id LIMIT 1").fetchone()[0]
                aid = ar_db.execute("INSERT INTO assets(name, location_id, category, status, contract_type, notes, created_by, entity_id, kind) "
                                    "VALUES(?,?,?,'Active','None',?,?,?,'Asset')",
                                    (FIRST["machine"], loc, "Electrical (Battery/Inverter/Stabilizer)", FIRST["machine_note"], u["id"],
                                     ent[0] if ent else None)).lastrowid
                _audit(ar_db, None, "first_machine", {"asset": aid, "name": FIRST["machine"]})
                pid = add_person(ar_db, FIRST["person"], ["machine"], FIRST["person_does"], FIRST["person_usual"], FIRST["person_note"])
                p = {"id": b["id"], "kind": "estimate", "dest": "rm",
                     "rm": {"trade": "machine", "place": FIRST["place"], "person": str(pid), "machine": str(aid), "final": FIRST["final"],
                            "fw": "clinic", "paid": "", "join": ""}}
                res = sd.save(ar_db, b["id"], p)
                jid = job_on_paper(ar_db, b["id"])
                if jid != 1:
                    raise Refused("the desk's Save did not make RM-0001 (%s)" % res.get("message"))
                update_job(ar_db, jid, {"title": FIRST["title"], "what": FIRST["what"], "repeat_months": int(FIRST["repeat"]), "note": FIRST["note"]}, True)
                sync_safe(ar_db)                                      # S1068 (when its kit is live): Genset service on the Renewals list
                ar_db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (FIRST_KEY, "%s RM-0001 asset %d person %d" % (_now(), aid, pid)))
                ar_db.commit()
                b2 = _bill(ar_db, b["id"])
                return "first entries made: RM-0001 from %s (%s, lane %s, group %s, %s) . machine record %d . contractor %d" % (
                    FIRST["stamp"], b2["doc_kind"], b2["lane"], b2["subgroup"], b2["status"], aid, pid)
            except Exception as ex:                                  # noqa: BLE001
                ar_db.rollback()
                return "first entries NOT made: %s -- nothing written" % (str(ex)[:160] or type(ex).__name__)
    finally:
        db.close()


# ---------------------------------------------------------------------------------------------- the mount


# ====================================================================================================== S1120_VEHICLES_CORE
# V1 of S624_VEHICLES_RENEWALS_PLAN (his word "final" 10:52 IST 06-Dec-2026 on mock-up v2: Vehicles list + one vehicle's page).
# Five vehicles as machine records (Scooty, Bike, Wagon R, VW Vento, Kia Carnival -- the Nile out); everything counts from
# 01-12-2026, nothing earlier filled in. Km per vehicle from its own source: the scooty's tracker mail (the door is V3), the
# bike's morning meter (the staff screen is V2), a car's odometer noted at a refuel (optional). Fuel apart from repairs (as the
# genset's diesel); a service or repair is an ordinary R&M job with the vehicle as its machine. The papers (RC, insurance, PUC)
# are READ from the Renewals list (renewal_item, renewals_one's own rows -- Done and the scan link are V4); the battery is READ
# from the Batteries page (battery_place + battery_fit through batteries.place_view -- one record, shown in both places).
# New tables only (rm_vehicle, rm_vreading, rm_vfuel); nothing of the R&M section's own changes meaning -- its trades and places lists
# stay as they are (a vehicle's job: trade 'Machines & equipment', the vehicle its machine, place 'Vehicle').
K5 = "S1120"
VEH_FROM = "2026-12-01"
VEH_KEY = "rm.vehicles_s1120"
VEH_DDL = (
    "CREATE TABLE IF NOT EXISTS rm_vehicle(id INTEGER PRIMARY KEY, vkey TEXT NOT NULL UNIQUE, name TEXT NOT NULL, model TEXT NOT NULL DEFAULT '', "
    "last4 TEXT NOT NULL DEFAULT '', wheels TEXT NOT NULL DEFAULT 'car', km_source TEXT NOT NULL DEFAULT 'odometer', tracker_dev TEXT NOT NULL DEFAULT '', "
    "for_whom TEXT NOT NULL DEFAULT 'clinic', battery_place_id INTEGER, asset_id INTEGER, asset_created_at TEXT NOT NULL DEFAULT '', "
    "words TEXT NOT NULL DEFAULT '', sort INTEGER NOT NULL DEFAULT 0, active INTEGER NOT NULL DEFAULT 1, made_by TEXT, made_at TEXT)",
    "CREATE TABLE IF NOT EXISTS rm_vreading(id INTEGER PRIMARY KEY, vehicle_id INTEGER NOT NULL, day TEXT NOT NULL, meter REAL, km REAL, "
    "source TEXT NOT NULL, by_whom TEXT, by_role TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '')",
    "CREATE UNIQUE INDEX IF NOT EXISTS rm_vreading_live ON rm_vreading(vehicle_id, day, source) WHERE voided_at=''",
    "CREATE TABLE IF NOT EXISTS rm_vfuel(id INTEGER PRIMARY KEY, vehicle_id INTEGER NOT NULL, day TEXT NOT NULL, rupees REAL NOT NULL, litres REAL, "
    "odometer REAL, slip_file TEXT NOT NULL DEFAULT '', by_whom TEXT, by_role TEXT, at TEXT, voided_at TEXT NOT NULL DEFAULT '', "
    "voided_by TEXT NOT NULL DEFAULT '')",
)
# (key, name, model, wheels, km source, for whom, the words that name it on the Renewals list, its battery place: seed key or name, sort)
VEHICLES = (
    ("scooty", "Scooty", "Honda Aviator", "two", "tracker", "clinic", r"\b(scooty|scooter|aviator)\b", "vehicles.scooty", 1),
    ("bike", "Bike", "TVS Star City", "two", "meter", "clinic", r"\b(bike|tvs|star city)\b", "Bike", 2),
    ("wagonr", "Wagon R", "", "car", "odometer", "mk", r"\bwagon\s*-?\s*r\b", "vehicles.wagon_r", 3),
    ("vento", "VW Vento", "", "car", "odometer", "mk", r"\bvento\b", "vehicles.vento", 4),
    ("carnival", "Kia Carnival", "", "car", "odometer", "mk", r"\b(carnival|kia)\b", "vehicles.carnival", 5),
)
PAPER_KINDS = (("rc", "RC", r"\b(rc|registration)\b"), ("ins", "Insurance", r"\binsurance\b"), ("puc", "PUC certificate", r"\b(puc|pollution)\b"))
KM_WORD = {"tracker": "the tracker mail", "meter": "the morning meter", "odometer": "the odometer at refuels"}


def vtitle(v):
    return v["name"] + ((" — " + v["model"]) if v["model"] else "") + ((" …" + v["last4"]) if v["last4"] else "")


def vehicles(db, owner):
    """The five, in their order. Shavez (a manager): the two-wheelers only -- the cars are Dr Manoj's own."""
    try:
        rows = db.execute("SELECT * FROM rm_vehicle WHERE active=1 ORDER BY sort, id").fetchall()
    except sqlite3.Error:
        return []
    return [v for v in rows if owner or (v["for_whom"] or "") != "mk"]


def vehicle_by_key(db, vkey, owner):
    return next((v for v in vehicles(db, owner) if v["vkey"] == vkey), None)


def vmachine(db, v):
    return machine(db, v["asset_id"], v["asset_created_at"]) if v["asset_id"] else None


def _ym_bounds(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    a = datetime.date(y, m, 1)
    b = datetime.date(y + (m == 12), 1 if m == 12 else m + 1, 1)
    return a.isoformat(), b.isoformat()


def _ym_list():
    t = _today().strftime("%Y-%m")
    out, ym = [], VEH_FROM[:7]
    while ym <= t:
        out.append(ym)
        ym = (datetime.date(int(ym[:4]), int(ym[5:7]), 28) + datetime.timedelta(days=4)).strftime("%Y-%m")
    return out or [VEH_FROM[:7]]


def _pick_ym(v):
    ys = _ym_list()
    return v if v in ys else ys[-1]


def vfuel_rows(db, vid, start="", end="9999"):
    return db.execute("SELECT * FROM rm_vfuel WHERE vehicle_id=? AND voided_at='' AND day>=? AND day<? ORDER BY day, id",
                      (vid, max(start, VEH_FROM), end)).fetchall()


def _points(db, v):
    """The vehicle's odometer points [(day, reading)] by its own source: the bike's meter readings, or a car's odometer at refuels."""
    if v["km_source"] == "meter":
        rows = db.execute("SELECT day, meter FROM rm_vreading WHERE vehicle_id=? AND source='meter' AND voided_at='' AND meter IS NOT NULL "
                          "AND day>=? ORDER BY day, id", (v["id"], VEH_FROM)).fetchall()
    else:
        rows = db.execute("SELECT day, odometer FROM rm_vfuel WHERE vehicle_id=? AND voided_at='' AND odometer IS NOT NULL AND day>=? "
                          "ORDER BY day, id", (v["id"], VEH_FROM)).fetchall()
    return [(r[0], float(r[1])) for r in rows]


def km_of(db, v, start, end):
    """(km, note). Tracker: the day's km summed. Meter / odometer: the last reading in the period less the last one before it (or the
    period's first); none where nothing was noted; a reading that goes DOWN gives no km and a quiet word -- never a guess."""
    if v["km_source"] == "tracker":
        r = db.execute("SELECT COALESCE(SUM(km),0), COUNT(*) FROM rm_vreading WHERE vehicle_id=? AND source='tracker' AND voided_at='' "
                       "AND day>=? AND day<?", (v["id"], max(start, VEH_FROM), end)).fetchone()
        return (float(r[0]) if r[1] else None), ("" if r[1] else "no tracker mail yet")
    pts = _points(db, v)
    inside = [p for p in pts if start <= p[0] < end]
    if not inside:
        return None, ("no meter reading yet" if v["km_source"] == "meter" else "no odometer noted at a refuel")
    before = [p for p in pts if p[0] < start]
    base = before[-1][1] if before else inside[0][1]
    km = inside[-1][1] - base
    if km < 0 or any(b[1] < a[1] for a, b in zip(pts, pts[1:])):
        return None, "a reading is lower than the one before it -- check the entries"
    return km, ""


def _paper_rows(db, v):
    """The vehicle's papers on the Renewals list (open rows naming it), by kind: [(key, word, rows)]. Read only (V4 links them)."""
    try:
        items = db.execute("SELECT * FROM renewal_item WHERE closed=0 ORDER BY expires_on, id").fetchall()
    except sqlite3.Error:
        return [(k, w, []) for k, w, _r in PAPER_KINDS]
    mine = [r for r in items if re.search(v["words"] or r"(?!)", (r["what"] or "") + " " + (r["note"] or ""), re.I)]
    return [(k, w, [r for r in mine if re.search(rx, r["what"] or "", re.I)]) for k, w, rx in PAPER_KINDS]


def _paper_state(r):
    try:
        d = (datetime.date.fromisoformat(r["expires_on"][:10]) - _today()).days
    except (TypeError, ValueError):
        return None, "none"
    rem = int(r["remind_days"] or 45)
    return d, ("red" if d < 0 else ("amber" if d <= rem else "ok"))


def _s1131_pid(db, item_id):
    """S1131: the id of the paper kept with a Renewals row (renewals_one.paper_of, S1130) -- read only; None when none or not mounted."""
    ro = sys.modules.get("renewals_one")
    try:
        p = ro.paper_of(db, item_id) if (ro is not None and hasattr(ro, "paper_of")) else None
        return p["id"] if p is not None else None
    except Exception:                                                # noqa: BLE001
        return None


def papers(db, v):
    out = []
    for k, w, rows in _paper_rows(db, v):
        if rows:
            r = rows[0]
            d, st = _paper_state(r)
            out.append({"key": k, "word": w, "row": r, "till": r["expires_on"], "days": d, "state": st, "more": len(rows) - 1,
                        "pid": _s1131_pid(db, r["id"])})
        else:
            out.append({"key": k, "word": w, "row": None, "till": None, "days": None, "state": "none", "more": 0, "pid": None})
    return out


def battery(db, v):
    """The Batteries page's own view of the vehicle's place (batteries.place_view) -- read only. None when it cannot be read."""
    bm = sys.modules.get("batteries")
    if bm is None or not hasattr(bm, "place_view") or not v["battery_place_id"]:
        return None
    try:
        p = db.execute("SELECT * FROM battery_place WHERE id=? AND active=1", (v["battery_place_id"],)).fetchone()
        if p is None:
            return None
        pv = bm.place_view(db, dict(p))
        cur = pv.get("cur") or {}
        till = pv.get("till")
        return {"pid": p["id"], "battery": pv.get("battery") or "—", "fitted": pv.get("fitted"), "till": till,
                "months": cur.get("warranty_months"), "supplier": (cur.get("supplier") or p["supplier"] or ""),
                "in_warranty": bool(till and till >= _today()), "badge": (pv.get("badge") or ("", ""))[0], "recorded": bool(cur)}
    except Exception as ex:                                          # noqa: BLE001
        print("S1120 battery: %s" % ex, file=sys.stderr)
        return None


def vjobs(db, v, owner):
    a = vmachine(db, v)
    if a is None:
        return [], []
    jl = [x for x in jobs(db, owner) if x["j"]["asset_id"] == a["id"] and (x["j"]["asset_created_at"] or "") == (a["created_at"] or "")]
    return jl, upkeep(db, owner, jl)


# S789 fold: the first vsummary(), bound once under the name the layer after it calls
def _vsummary_pre1213(db, v, ym, owner):
    start, end = _ym_bounds(ym)
    fl = vfuel_rows(db, v["id"], start, end)
    fuel = sum(float(r["rupees"]) for r in fl)
    km, knote = km_of(db, v, start, end)
    jl, up = vjobs(db, v, owner)
    t = _today()
    fy = datetime.date(t.year if t.month >= 4 else t.year - 1, 4, 1).isoformat()
    svc = [x for x in jl if x["j"]["repeat_months"] or "service" in (x["title"] or "").lower()]
    return {"v": v, "title": vtitle(v), "km": km, "knote": knote, "fuel": fuel, "fuel_n": len(fl),
            "rpk": (fuel / km) if (km and fuel) else None, "jobs": jl, "up": (up[0] if up else None),
            "month_jobs": sum(x["spend"] for x in jl if start <= (x["j"]["work_date"] or "") < end),
            "year_jobs": sum(x["spend"] for x in jl if (x["j"]["work_date"] or "") >= fy),
            "last_service": max((x["j"]["work_date"] or "" for x in svc), default=""),
            "entered": {"tracker": "tracker km · staff fuel", "meter": "staff, morning meter", "odometer": "you, at refuels"}.get(v["km_source"], ""),
            "machine": vmachine(db, v)}


def _rpk(x):
    return ("Rs %.2f" % x) if x is not None else "—"


# S789 fold: VEH_TPL's final text written once (its later edits folded in).
VEH_TPL = """<style>
#rm1059 .tot{display:flex;flex-wrap:wrap;gap:12px;margin:8px 0 14px}
#rm1059 .tot div{background:#fff;border:1px solid #DEDED8;border-radius:10px;padding:10px 16px;min-width:160px}
#rm1059 .tot b{display:block;font-size:22px;font-weight:600}
#rm1059 section{background:#fff;border:1px solid #DEDED8;border-radius:10px;overflow:hidden;margin:0 0 16px}
#rm1059 section .gh{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;padding:10px 16px;background:#EDEDE8;border-bottom:1px solid #DEDED8}
#rm1059 section h3{margin:0;font-size:17px;font-weight:600;color:#1C1C1A}
#rm1059 .scroll{overflow-x:auto}
#rm1059 table{width:100%;border-collapse:collapse;font-size:14px}
#rm1059 th{text-align:left;font-weight:500;color:#4A4A45;padding:8px 12px}
#rm1059 td{padding:8px 12px;border-top:1px solid #ECECE6;vertical-align:top}
#rm1059 .sub{font-size:12px;color:#5A5A55}
#rm1059 .bdg{font-size:12px;padding:2px 7px;border-radius:6px;white-space:nowrap;display:inline-block;margin:1px 2px 1px 0}
#rm1059 .bdg.ok{background:#E6F2EE;color:#0E5A45}#rm1059 .bdg.amber{background:#FFF1D6;color:#7A4E00}#rm1059 .bdg.none{background:#EEF0F2;color:#5A5A55}
#rm1059 a.btn,#rm1059 button.btn{display:inline-block;font-size:13px;padding:6px 11px;border-radius:8px;border:1px solid #0B5F5F;color:#0B5F5F;background:#fff;text-decoration:none;white-space:nowrap;cursor:pointer}
#rm1059 .btn.wa{border-color:#1f7a3d;color:#1f7a3d}
#rm1059 .note{border-radius:8px;padding:10px 12px;font-size:14px;margin:6px 0}
#rm1059 .note.amber{background:#FFF1D6;color:#7A4E00}#rm1059 .note.green{background:#E6F2EE;color:#0E5A45}
#rm1059 form.job{display:grid;grid-template-columns:1fr 1fr;gap:8px 14px;align-items:end}
#rm1059 form.job .full{grid-column:1/-1}
#rm1059 form.job label{display:flex;flex-direction:column;gap:3px;font-size:14px;margin:0}
#rm1059 form.job input,#rm1059 form.job select,#rm1059 form.job textarea{padding:6px 8px;margin:0;max-width:none;width:100%;box-sizing:border-box}
#rm1059 .filters{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 12px;font-size:14px}
#rm1059 .filters select{padding:4px 6px;margin:0}
#rm1059 .two{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:16px}
#rm1059 .box{background:#fff;border:1px solid #DEDED8;border-radius:10px;padding:12px 16px;margin:0 0 14px}
@media (max-width:820px){ #rm1059 .two{grid-template-columns:1fr} #rm1059 form.job{grid-template-columns:1fr}}
</style><div id=rm1059>
<p style="margin:0 0 2px"><a href="{{url_for('s1059_rm')}}">‹ Repair &amp; Maintenance</a></p>
<h2 style="margin:0 0 4px">Repair &amp; maintenance — Vehicles</h2>
<p class=muted style="margin:0 0 10px">One place for the vehicles: running, fuel, service and repairs{% if is_owner %}, the three papers (RC, insurance, PUC) and the battery{% endif %}. Everything counts from <b>01-12-2026</b>; nothing earlier is filled in.</p>
{% for fm in get_flashed_messages() %}<div class="note {{'green' if fm.startswith(('Saved','Job','Added','Joined','Recorded')) else 'amber'}}">{{fm}}</div>{% endfor %}
<form class=filters method=get><span>Month:</span><select name=ym onchange="this.form.submit()">{% for y in yms %}<option value="{{y}}"{{' selected' if y==ym}}>{{ymw(y)}}</option>{% endfor %}</select></form>
{% if s1151_table is defined %}{{ s1151_table(ym) }}{% endif %}
{% if not rows %}<div class="note amber">The vehicles are not set up yet (their first entries come with the installer).</div>{% endif %}
<div class=two style="grid-template-columns:repeat(auto-fit,minmax(340px,1fr))">
{% for s in rows %}<div class=box style="margin:0"><div style="display:flex;justify-content:space-between;gap:8px;align-items:baseline"><b style="font-size:16px">{{s.title}}</b><a class=btn href="{{url_for('s1120_vehicle', vkey=s.v.vkey)}}">Open →</a></div>
<div style="font-size:14px;margin-top:6px">{{ymw(ym)}}: {% if s.v.km_source != 'odometer' %}<b>{{km(s.km)}}</b> ({{kmw[s.v.km_source]}}){% if s.knote %} <span class=sub>— {{s.knote}}</span>{% endif %} · fuel <b>{{rs(s.fuel)}}</b>{% else %}fuel <b>{{rs(s.fuel)}}</b> (you enter) · <b>{{km(s.km)}}</b> between refuels, where you wrote the odometer{% endif %} · <b>{{rpk(s.rpk)}}/km</b></div>
<div style="font-size:14px;margin-top:4px">Service: last {{dmy(s.last_service) or '—'}} · next <b>{{dmy(s.up.due) if s.up else '—'}}</b> · repairs this year {{rs(s.year_jobs)}}</div>
{% if is_owner %}<div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px">{% for p in s.papers %}<span class="bdg {{ {'ok':'ok','amber':'amber','red':'amber','none':'none'}[p.state] }}"{% if p.state=='red' %} style="background:#FDE8E1;color:#8F2D0E"{% endif %}>{{p.word if p.key!='puc' else 'PUC'}} · {{dmy(p.till) or 'not on the list'}}</span>{% endfor %}</div>
<div class=sub style="margin-top:4px">Battery: {% if s.bat and s.bat.recorded %}{{s.bat.battery}} · fitted {{dmy(s.bat.fitted.isoformat()) if s.bat.fitted else '—'}}{% if s.bat.months %} · warranty {{s.bat.months}} months{% endif %}{% if s.bat.supplier %} · {{s.bat.supplier}}{% endif %}{% elif s.bat %}not recorded yet on the Batteries page{% else %}—{% endif %}</div>{% endif %}
</div>{% endfor %}
{% if is_owner and cars %}<div class=box style="margin:0;border-style:dashed"><b>Add for a car (yours only)</b>
<form class=job method=post action="{{url_for('s1120_add')}}" enctype=multipart/form-data style="margin-top:8px">
<label>Car<select name=vkey>{% for c in cars %}<option value="{{c.vkey}}">{{c.name}}</option>{% endfor %}</select></label>
<label>What<select name=what><option value=fuel>Fuel</option><option value=service>Service</option><option value=repair>Repair</option></select></label>
<label>Date<input type=date name=day value="{{today}}" min="{{vfrom}}" max="{{today}}" required></label>
<label>Rs<input name=rupees inputmode=decimal placeholder="Rs" required></label>
<label>Odometer (optional)<input name=odometer inputmode=numeric placeholder="skip if not noted"></label>
<label>Fuel slip (optional)<input type=file name=slip accept="image/*,application/pdf"></label>
<div class=full><button class=btn style="background:#0B5F5F;color:#fff">Save</button> <span class=sub>A service or repair opens its job card, where its bill (scanned on the desk) is joined. Chips: green valid · amber inside its reminder time · red expired · grey no paper yet.</span></div></form></div>{% endif %}
</div>
{{ staff_box }}
<section style="margin-top:16px"><div class=gh><h3>{{ymw(ym)}} — side by side</h3><span class=sub>fuel apart from repairs (as the genset's diesel)</span></div><div class=scroll>
<table><tr><th>Vehicle</th><th>Km</th><th>Fuel</th><th>Rs/km</th><th>Service &amp; repairs</th><th>Entered by</th></tr>
{% for s in rows %}<tr><td><a href="{{url_for('s1120_vehicle', vkey=s.v.vkey)}}">{{s.v.name}}</a></td><td>{{km(s.km)}}</td><td>{{rs(s.fuel)}}</td><td>{{rpk(s.rpk)}}</td><td>{{rs(s.month_jobs)}}</td><td>{{s.entered}}</td></tr>{% endfor %}</table></div></section>
<p class=sub>A repair is an ordinary R&amp;M job with the vehicle as its machine.{% if not is_owner %} The cars are Dr Manoj's own and are not shown here.{% endif %}</p>
</div>"""

# S789 fold: VONE_TPL's final text written once (its later edits folded in).
VONE_TPL = """<style>
#rm1059 .tot{display:flex;flex-wrap:wrap;gap:12px;margin:8px 0 14px}
#rm1059 .tot div{background:#fff;border:1px solid #DEDED8;border-radius:10px;padding:10px 16px;min-width:160px}
#rm1059 .tot b{display:block;font-size:22px;font-weight:600}
#rm1059 section{background:#fff;border:1px solid #DEDED8;border-radius:10px;overflow:hidden;margin:0 0 16px}
#rm1059 section .gh{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;padding:10px 16px;background:#EDEDE8;border-bottom:1px solid #DEDED8}
#rm1059 section h3{margin:0;font-size:17px;font-weight:600;color:#1C1C1A}
#rm1059 .scroll{overflow-x:auto}
#rm1059 table{width:100%;border-collapse:collapse;font-size:14px}
#rm1059 th{text-align:left;font-weight:500;color:#4A4A45;padding:8px 12px}
#rm1059 td{padding:8px 12px;border-top:1px solid #ECECE6;vertical-align:top}
#rm1059 .sub{font-size:12px;color:#5A5A55}
#rm1059 .bdg{font-size:12px;padding:2px 7px;border-radius:6px;white-space:nowrap;display:inline-block;margin:1px 2px 1px 0}
#rm1059 .bdg.ok{background:#E6F2EE;color:#0E5A45}#rm1059 .bdg.amber{background:#FFF1D6;color:#7A4E00}#rm1059 .bdg.none{background:#EEF0F2;color:#5A5A55}
#rm1059 a.btn,#rm1059 button.btn{display:inline-block;font-size:13px;padding:6px 11px;border-radius:8px;border:1px solid #0B5F5F;color:#0B5F5F;background:#fff;text-decoration:none;white-space:nowrap;cursor:pointer}
#rm1059 .btn.wa{border-color:#1f7a3d;color:#1f7a3d}
#rm1059 .note{border-radius:8px;padding:10px 12px;font-size:14px;margin:6px 0}
#rm1059 .note.amber{background:#FFF1D6;color:#7A4E00}#rm1059 .note.green{background:#E6F2EE;color:#0E5A45}
#rm1059 form.job{display:grid;grid-template-columns:1fr 1fr;gap:8px 14px;align-items:end}
#rm1059 form.job .full{grid-column:1/-1}
#rm1059 form.job label{display:flex;flex-direction:column;gap:3px;font-size:14px;margin:0}
#rm1059 form.job input,#rm1059 form.job select,#rm1059 form.job textarea{padding:6px 8px;margin:0;max-width:none;width:100%;box-sizing:border-box}
#rm1059 .filters{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 12px;font-size:14px}
#rm1059 .filters select{padding:4px 6px;margin:0}
#rm1059 .two{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:16px}
#rm1059 .box{background:#fff;border:1px solid #DEDED8;border-radius:10px;padding:12px 16px;margin:0 0 14px}
@media (max-width:820px){ #rm1059 .two{grid-template-columns:1fr} #rm1059 form.job{grid-template-columns:1fr}}
</style>{% macro state(v) %}{% if v.paid %}<span class="bdg ok">Paid</span>{% else %}<span class="bdg amber">Unpaid</span>{% endif %}<span class="bdg none">{{v.fw}}</span>{% if v.j.confirm %}<span class="bdg amber">to confirm: {{v.j.confirm}}</span>{% endif %}{% if v.fill %}<span class="bdg none">to fill: {{v.fill|join(', ')}}</span>{% endif %}{% endmacro %}<div id=rm1059>
<p style="margin:0 0 2px"><a href="{{url_for('s1120_vehicles', ym=ym)}}">‹ Vehicles</a></p>
<h2 style="margin:0 0 4px">{{s.title}}</h2>
<p class=muted style="margin:0 0 10px">Km from {{kmw[v.km_source]}}{% if v.km_source=='meter' %} (any time of the day; a day may be skipped — when a tracker is fitted, its mail takes over){% elif v.km_source=='odometer' %}, when noted{% endif %}. From 01-12-2026.</p>
{% for fm in get_flashed_messages() %}<div class="note {{'green' if fm.startswith(('Saved','Job','Added','Joined','Recorded')) else 'amber'}}">{{fm}}</div>{% endfor %}
{{ s1213_vtop(v) }}
<form class=filters method=get><span>Month:</span><select name=ym onchange="this.form.submit()">{% for y in yms %}<option value="{{y}}"{{' selected' if y==ym}}>{{ymw(y)}}</option>{% endfor %}</select></form>
{% if is_owner %}<div class=two style="grid-template-columns:1fr 1fr">
<div class=box><b>Papers</b>
<table style="margin-top:6px"><tr><th>Paper</th><th>Valid till</th><th>Scan</th><th></th></tr>
{% for p in s.papers %}<tr{% if p.state=='amber' %} style="background:#FFF4E5"{% elif p.state=='red' %} style="background:#FDE8E1"{% endif %}><td>{{p.word}}</td>
<td>{% if p.till %}{{dmy(p.till)}}{% if p.days is not none %} · {{p.days}} day{{'' if p.days in (1,-1) else 's'}}{% if p.days < 0 %} ago{% endif %}{% endif %}{% if p.more %}<div class=sub>{{p.more}} more row{{'' if p.more==1 else 's'}} on the list name it</div>{% endif %}{% else %}<span class=sub>not on the Renewals list</span>{% endif %}</td>
<td>{% if p.pid %}<a href="{{url_for('s1130_paper_file', pid=p.pid)}}" target=_blank rel=noopener>Open</a>{% else %}<span class=sub>not on file</span>{% endif %}</td><td>{% set c1142 = s1142_vcell(p, v) if s1142_vcell is defined else '' %}{% if c1142 %}{{ c1142 }}{% else %}{% if p.row %}<a href="{{url_for('renewals', all=1)}}#s1130x{{p.row.id}}" style="font-weight:600">Done ✓</a>{% else %}<a href="{{url_for('renewals')}}">Renewals ›</a>{% endif %}{% endif %}</td></tr>{% if s1142_vrow is defined %}{{ s1142_vrow(p, v) }}{% endif %}{% endfor %}</table>{% if s1142_vfoot is defined %}{{ s1142_vfoot() }}{% endif %}
<div class=sub style="margin-top:6px">The dates are the Renewals list's own rows. “Add the paper” keeps the paper you hold with its row and leaves it open. “Done ✓” opens that row on the Renewals list, for a renewal; a paper kept with it opens here.</div></div>
<div class=box><b>Battery</b>{% if s.bat and s.bat.recorded %}
<div style="font-size:14px;margin-top:6px">{{s.bat.battery}} · fitted <b>{{dmy(s.bat.fitted.isoformat()) if s.bat.fitted else '—'}}</b>{% if s.bat.months %} · warranty <b>{{s.bat.months}} months</b>{% if s.bat.till %} (to {{dmy(s.bat.till.isoformat())[3:]}}){% endif %}{% endif %}</div>
{% if s.bat.supplier %}<div style="font-size:14px">From {{s.bat.supplier}}</div>{% endif %}
<div style="font-size:14px">Status: <b style="color:{{'#1f6b3a' if s.bat.in_warranty else '#4A4A45'}}">{{'in warranty' if s.bat.in_warranty else (s.bat.badge or 'recorded')}}</b></div>
{% elif s.bat %}<div class=sub style="margin-top:6px">No battery recorded yet for this place.</div>{% else %}<div class=sub style="margin-top:6px">—</div>{% endif %}
{% if s.bat %}<div class=sub style="margin-top:6px">Read from the <a href="{{url_for('s571_place', pid=s.bat.pid)}}">Batteries page</a> — one record, shown in both places; a new battery is fitted there as today.</div>{% endif %}</div>
</div>{% endif %}
<section><div class=gh><h3>Running &amp; fuel — {{ymw(ym)}}</h3><span class=sub>from 01-12-2026</span></div>
<div class=tot style="padding:0 16px"><div><b>{{km(s.km)}}</b>Km this month</div><div><b>{{rs(s.fuel)}}</b>Fuel · {{s.fuel_n}} fill{{'' if s.fuel_n==1 else 's'}}</div><div><b>{{rpk(s.rpk)}}</b>Rs per km</div><div><b>{{dmy(last_word) or '—'}}</b>{{last_label}}</div></div>
{% if s.knote %}<p class=sub style="margin:0 16px 8px">{{s.knote}}</p>{% endif %}
<div class=scroll><table><tr><th>Date</th><th>{{col_km}}</th><th>Fuel</th><th>By</th><th>Check</th><th></th></tr>
{% for d in days %}<tr><td>{{dmy(d.day)[:5]}}</td><td>{{d.km}}</td><td>{% for f in d.fuel %}<div>{{rs(f.rupees)}}{% if f.litres %} · {{'%g' % f.litres}} L{% endif %}{% if f.slip_file %} · <a href="{{url_for('s1120_slip', fid=f.id)}}" target=_blank>slip</a>{% endif %}</div>{% else %}—{% endfor %}</td>
<td>{{d.by}}</td><td style="color:#8a4b00">{{d.check}}</td><td>{% if is_owner %}{% for f in d.fuel %}<form method=post action="{{url_for('s1120_void', fid=f.id)}}" style="margin:0" onsubmit="return confirm('Void this fuel entry? It is kept on record, out of every total.')"><button class="btn" style="font-size:12px;padding:2px 8px">void</button></form>{% endfor %}{% endif %}</td></tr>
{% else %}<tr><td colspan=6 class=muted>Nothing entered for this month yet.</td></tr>{% endfor %}</table></div>
<p class=sub style="margin:8px 16px">{% if v.km_source=='tracker' %}Km come from the tracker mail your Apps Script reads each day; a day with no tracker mail is a quiet amber word, never an alarm.{% elif v.km_source=='meter' %}The bike's km come from the meter staff write each morning (their phone screen is the next step).{% else %}A car's km come from the odometer you note at a refuel; none where skipped.{% endif %}</p></section>
</div>"""


# S789 fold: the first _vctx(), bound once under the name the layer after it calls
def _vctx_s1120():
    c = _ctx()
    c.update(km=lambda x: ("%s km" % format(int(round(x)), ",")) if x is not None else "—", rpk=_rpk, ymw=_ym_word, kmw=KM_WORD,
             vfrom=VEH_FROM)
    return c


def page_vehicles():
    db = AR.get_db()
    owner = _owner()
    ym = _pick_ym(request.args.get("ym") or "")
    rows = []
    for v in vehicles(db, owner):
        s = vsummary(db, v, ym, owner)
        if owner:
            s.update(papers=papers(db, v), bat=battery(db, v))
        rows.append(s)
    return AR.page(VEH_TPL, rows=rows, ym=ym, yms=_ym_list(), cars=[v for v in vehicles(db, owner) if v["wheels"] == "car"] if owner else [],
                   **_vctx())


def _day_rows(db, v, ym):
    start, end = _ym_bounds(ym)
    start = max(start, VEH_FROM)
    stop = min(end, _today().isoformat())
    fuel = {}
    for f in vfuel_rows(db, v["id"], start, end):
        fuel.setdefault(f["day"], []).append(f)
    out = []
    if v["km_source"] == "tracker":
        tr = {r["day"]: r for r in db.execute("SELECT * FROM rm_vreading WHERE vehicle_id=? AND source='tracker' AND voided_at='' AND day>=? AND day<?",
                                              (v["id"], start, end)).fetchall()}
        first = db.execute("SELECT MIN(day) FROM rm_vreading WHERE vehicle_id=? AND source='tracker' AND voided_at=''", (v["id"],)).fetchone()[0]
        d = datetime.date.fromisoformat(start)
        while d.isoformat() < stop:
            k = d.isoformat()
            t = tr.get(k)
            if t is not None or k in fuel or (first and k >= first):
                out.append({"day": k, "km": ("%g" % t["km"]) if t is not None else "—", "fuel": fuel.get(k, []),
                            "by": ", ".join(sorted({f["by_whom"] or "" for f in fuel.get(k, [])})),
                            "check": "" if (t is not None or not first or k < first) else "no tracker mail that day"})
            d += datetime.timedelta(days=1)
        return out
    rd = {}
    if v["km_source"] == "meter":
        for r in db.execute("SELECT * FROM rm_vreading WHERE vehicle_id=? AND source='meter' AND voided_at='' AND day>=? AND day<?",
                            (v["id"], start, end)).fetchall():
            rd[r["day"]] = r
    for k in sorted(set(rd) | set(fuel)):
        fl = fuel.get(k, [])
        if v["km_source"] == "meter":
            kmv = ("%g" % rd[k]["meter"]) if k in rd and rd[k]["meter"] is not None else "—"
            by = ", ".join(sorted({x for x in [rd[k]["by_whom"] if k in rd else ""] + [f["by_whom"] or "" for f in fl] if x}))
        else:
            odo = [f["odometer"] for f in fl if f["odometer"] is not None]
            kmv = ("odometer %g" % odo[-1]) if odo else "—"
            by = ", ".join(sorted({f["by_whom"] or "" for f in fl if f["by_whom"]}))
        out.append({"day": k, "km": kmv, "fuel": fl, "by": by, "check": ""})
    return out


def page_vehicle(vkey):
    db = AR.get_db()
    owner = _owner()
    v = vehicle_by_key(db, vkey, owner)
    if v is None:
        abort(404)
    ym = _pick_ym(request.args.get("ym") or "")
    s = vsummary(db, v, ym, owner)
    if owner:
        s.update(papers=papers(db, v), bat=battery(db, v))
    if v["km_source"] == "tracker":
        lw = db.execute("SELECT MAX(day) FROM rm_vreading WHERE vehicle_id=? AND source='tracker' AND voided_at=''", (v["id"],)).fetchone()[0]
        ll, ck = "Last tracker mail", "Km (tracker)"
    elif v["km_source"] == "meter":
        lw = db.execute("SELECT MAX(day) FROM rm_vreading WHERE vehicle_id=? AND source='meter' AND voided_at=''", (v["id"],)).fetchone()[0]
        ll, ck = "Last meter reading", "Meter (morning)"
    else:
        pts = _points(db, v)
        lw = pts[-1][0] if pts else ""
        ll, ck = "Last odometer noted", "Odometer"
    return AR.page(VONE_TPL, v=v, s=s, ym=ym, yms=_ym_list(), days=_day_rows(db, v, ym), last_word=lw or "", last_label=ll, col_km=ck,
                   **_vctx())


def _num_or_none(v, what):
    s = str(v or "").strip()
    if not s:
        return None
    x = _amount(s)
    if x is None or x <= 0:
        raise Refused("The %s must be a number above 0." % what)
    return x


def post_vadd():
    """'Add for a car' (the owner only): Fuel -> a fuel row (rupees, an optional odometer and slip); Service / Repair -> an ordinary R&M
    job with the car as its machine (a service repeats every 6 months and moves the Renewals item; the job card takes its bill)."""
    db = AR.get_db()
    f = request.form
    back = url_for("s1120_vehicles")
    try:
        v = vehicle_by_key(db, f.get("vkey") or "", True)
        if v is None or v["wheels"] != "car":
            raise Refused("Choose one of the cars.")
        what = f.get("what") or ""
        if what not in ("fuel", "service", "repair"):
            raise Refused("Choose Fuel, Service or Repair.")
        day = iso(f.get("day"))
        if not day:
            raise Refused("Type the date.")
        if day > _today().isoformat():
            raise Refused("A date ahead of today cannot be taken.")
        if day < VEH_FROM:
            raise Refused("Entries start on 01-12-2026 — nothing earlier is filled in.")
        rup = _num_or_none(f.get("rupees"), "amount")
        if rup is None:
            raise Refused("Type the amount in Rs.")
        odo = _num_or_none(f.get("odometer"), "odometer")
        if what == "fuel":
            if odo is not None:
                for d0, o0 in _points(db, v):
                    if (d0 <= day and o0 > odo) or (d0 > day and o0 < odo):
                        raise Refused("The odometer %g does not fit the one noted on %s (%g)." % (odo, dmy(d0), o0))
            slip = _save_slip(request.files.get("slip"), FUEL_WORDS["en"])
            fid = db.execute("INSERT INTO rm_vfuel(vehicle_id, day, rupees, odometer, slip_file, by_whom, by_role, at) VALUES(?,?,?,?,?,?,?,?)",
                             (v["id"], day, rup, odo, slip, _who() or "?", _role(), _now())).lastrowid
            _audit(db, None, "vfuel_added", {"fuel": fid, "vehicle": v["vkey"], "day": day, "rupees": rup, "odometer": odo, "slip": bool(slip)})
            db.commit()
            flash("Saved — %s fuel %s on %s%s." % (v["name"], rs(rup), dmy(day), (", odometer %g" % odo) if odo is not None else ""))
            return redirect(url_for("s1120_vehicle", vkey=v["vkey"], ym=day[:7]))
        a = vmachine(db, v)
        if a is None:
            raise Refused("%s has no machine record yet." % v["name"])
        prev = None
        if what == "service":
            again = {r[0] for r in db.execute("SELECT again_of FROM rm_job WHERE voided_at='' AND again_of IS NOT NULL")}
            r = db.execute("SELECT id FROM rm_job WHERE voided_at='' AND asset_id=? AND asset_created_at=? AND repeat_months IS NOT NULL "
                           "AND work_date IS NOT NULL ORDER BY work_date DESC, id DESC", (a["id"], a["created_at"] or "")).fetchall()
            prev = next((x[0] for x in r if x[0] not in again), None)
        fields = {"title": "%s %s" % (v["name"], what), "trade": "machine", "place": "Vehicle", "work_date": day, "asset_id": a["id"],
                  "asset_created_at": a["created_at"] or "", "for_whom": v["for_whom"] or "mk", "final_amount": rup,
                  "repeat_months": 6 if what == "service" else None, "note": ("odometer %g" % odo) if odo is not None else ""}
        jid = make_job(db, fields, True, again_of=prev)
        sync_safe(db)
        db.commit()
        _state(db)
        flash("Job %s made — %s %s, %s. Join its bill here when it is scanned." % (job_no(jid), v["name"], what, rs(rup)))
        return redirect(url_for("s1059_job", jid=jid))
    except Refused as e:
        db.rollback()
        flash(str(e))
        return redirect(back)


def vfuel_slip(fid):
    import os as _os
    from flask import send_file
    db = AR.get_db()
    r = db.execute("SELECT f.*, v.for_whom FROM rm_vfuel f JOIN rm_vehicle v ON v.id=f.vehicle_id WHERE f.id=?", (fid,)).fetchone()
    if r is None or not r["slip_file"] or ".." in r["slip_file"] or (not _owner() and (r["for_whom"] or "") == "mk"):
        abort(404)
    p = _os.path.join(AR.UPLOAD_DIR, r["slip_file"])
    if not _os.path.isfile(p):
        abort(404)
    return send_file(p)


def vfuel_void(fid):
    db = AR.get_db()
    r = db.execute("SELECT f.*, v.vkey FROM rm_vfuel f JOIN rm_vehicle v ON v.id=f.vehicle_id WHERE f.id=? AND f.voided_at=''", (fid,)).fetchone()
    if r is None:
        abort(404)
    db.execute("UPDATE rm_vfuel SET voided_at=?, voided_by=? WHERE id=? AND voided_at=''", (_now(), _who() or "owner", fid))
    _audit(db, None, "vfuel_voided", {"fuel": fid})
    db.commit()
    flash("Fuel entry of %s voided (kept on record)." % dmy(r["day"]))
    return redirect(url_for("s1120_vehicle", vkey=r["vkey"], ym=r["day"][:7]))


# ---------------------------------------------------------------------------------------------- the first entries (data step)
def _last4_of(db, words):
    """The vehicle's last four from its own Renewals rows (renewals_one masks a registration to '…NNNN'): one value, or ''."""
    try:
        rows = db.execute("SELECT what FROM renewal_item").fetchall()
    except sqlite3.Error:
        return ""
    got = {m for r in rows if re.search(words, r[0] or "", re.I) for m in re.findall(r"…\s*(\d{4})\b", r[0] or "")}
    return got.pop() if len(got) == 1 else ""


def _battery_place(db, key):
    try:
        if key.startswith("vehicles."):
            r = db.execute("SELECT id FROM battery_place WHERE seed_key=? AND active=1", (key,)).fetchall()
        else:
            r = db.execute("SELECT id FROM battery_place WHERE grp='vehicles' AND name=? AND active=1", (key,)).fetchall()
    except sqlite3.Error:
        return None
    return r[0][0] if len(r) == 1 else None


def seed_vehicles(db_path, dry=False):
    """Once per vehicle (idempotent; done-key rm.vehicles_s1120): each of the five gets a machine record (category Other -- never
    'Vehicle', which would make the Batteries page add a second place) and its rm_vehicle row: its battery place, its last four from its
    own Renewals rows. Cars on the Personal entity, hidden from staff; the two-wheelers on the clinic's. Returns one line."""
    ar = AR
    if ar is None:
        return "vehicles NOT set up: the scan app is not loaded -- nothing written"
    import os
    if os.path.realpath(ar.DB_PATH) != os.path.realpath(db_path):
        return "vehicles NOT set up: the app's database is not %s -- nothing written" % db_path
    db0 = sqlite3.connect(db_path, timeout=20)
    try:
        ensure(db0)
    finally:
        db0.close()
    u = None
    with ar.app.test_request_context("/rm/vehicles/first"):
        adb = ar.get_db()
        u = adb.execute("SELECT * FROM users WHERE role='owner' AND active=1 ORDER BY id LIMIT 1").fetchone()
        if u is None:
            return "vehicles NOT set up: no owner login on this database -- nothing written"
        g.user = {"id": u["id"], "username": u["username"], "role": "owner", "display_name": "S1120 first entries (his word 10:52 06-Dec)"}
        made, have, bats, l4s = [], [], 0, 0
        try:
            adb.execute("BEGIN IMMEDIATE")
            for (k, name, model, wheels, ks, fw, words, bkey, srt) in VEHICLES:
                if adb.execute("SELECT 1 FROM rm_vehicle WHERE vkey=?", (k,)).fetchone():
                    have.append(name)
                    continue
                l4 = _last4_of(adb, words)
                bp = _battery_place(adb, bkey)
                bats += 1 if bp else 0
                l4s += 1 if l4 else 0
                made.append(name)
                if dry:
                    continue
                ent_name = "Personal" if fw == "mk" else "Dr Manoj Clinic"
                ent = adb.execute("SELECT id FROM entities WHERE name=?", (ent_name,)).fetchone()
                loc = ar.entity_default_location_id(ent_name)
                if loc is None:
                    raise Refused("no location on this database")
                aname = name + ((" — " + model) if model else "") + ((" …" + l4) if l4 else "")
                aid = adb.execute("INSERT INTO assets(name, location_id, category, status, contract_type, notes, hidden, created_by, entity_id, kind) "
                                  "VALUES(?,?,'Other','Active','None',?,?,?,?,'Asset')",
                                  (aname, loc, "A vehicle -- its R&M page: Repair & maintenance > Vehicles. Made by S1120 (his word 10:52 06-Dec-2026).",
                                   1 if fw == "mk" else 0, u["id"], ent[0] if ent else None)).lastrowid
                ac = adb.execute("SELECT created_at FROM assets WHERE id=?", (aid,)).fetchone()[0] or ""
                adb.execute("INSERT INTO rm_vehicle(vkey, name, model, last4, wheels, km_source, tracker_dev, for_whom, battery_place_id, asset_id, "
                            "asset_created_at, words, sort, made_by, made_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                            (k, name, model, l4, wheels, ks, l4 if ks == "tracker" else "", fw, bp, aid, ac, words, srt, "S1120", _now()))
                _audit(adb, None, "vehicle_made", {"vehicle": k, "asset": aid, "battery_place": bp, "last4": bool(l4)})
            if not dry and made:
                adb.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (VEH_KEY, "%s %d made" % (_now(), len(made))))
            if dry:
                adb.rollback()
            else:
                adb.commit()
        except Exception as ex:                                      # noqa: BLE001
            adb.rollback()
            return "vehicles NOT set up: %s -- nothing written" % (str(ex)[:160] or type(ex).__name__)
        bits = []
        for v in vehicles(adb, True):
            n = sum(1 for p in papers(adb, v) if p["row"] is not None)
            bits.append("%s %d/3" % (v["name"], n))
        return "vehicles: %s%d made%s . already there %d . battery places linked %d . last four found %d%s" % (
            "DRY (nothing written) " if dry else "", len(made), (" (" + ", ".join(made) + ")") if made else "", len(have), bats, l4s,
            (" . papers on Renewals: " + ", ".join(bits)) if bits else "")


# ---------------------------------------------------------------------------------------------- the mount


# ==================================================================================================== S1120 end


# ====================================================================================================== S1124_VEHICLE_STAFF_SCREEN
# V2 of S624_VEHICLES_RENEWALS_PLAN (mock-up v2 FINAL, board "Bike reading aur petrol"): the staff phone screen -- the bike's MORNING
# meter (any time of the day; a day may be skipped) and scooty / bike petrol (rupees, the slip scanned through the scan app's own scanner,
# scanner_widget.js used as the fuel page uses it -- never changed). Roman Hinglish for Shavez, English for the owner. Installed OFF:
# the switch rm.vehicles_staff_on (absent = OFF) -- one button on the owner's Vehicles page. Only today's date; one meter reading a day
# (a second one the same day replaces it, the old kept voided); a reading lower than an earlier day's, or 2,000 km past it, is refused.
# The scooty has no meter here -- its km come from the tracker mail (V3).
K6 = "S1124"
STAFF_SWITCH = "rm.vehicles_staff_on"
STAFF_JUMP = 2000

STAFF_WORDS = {
    "en": {"lang": "en", "title": "Bike reading and petrol", "off": "Staff screen OFF — Shavez sees it only after you switch it on (Vehicles page).",
           "sub": "The bike's morning reading — any time of the day. The scooty has no meter here — its km come from the tracker.",
           "meter": "Bike — morning meter", "meter_ph": "morning reading", "skip": "No reading taken? Leave it empty.",
           "petrol": "Petrol filled?", "which": "Which vehicle", "none": "— none —", "rupees": "Amount (Rs)", "rupees_ph": "e.g. 200",
           "save": "Save", "savescan": "Save, then scan the slip", "last": "Last", "nothing": "Nothing typed — fill the meter or the petrol.",
           "e_meter": "The meter reading must be a number.", "e_low": "The reading %s is lower than %s on %s.",
           "e_jump": "The reading %s is more than 2,000 km past %s on %s — check it.", "e_rupees": "Type the petrol amount (e.g. 200).",
           "e_which": "Choose the vehicle for the petrol.", "saved_m": "Bike reading %s saved.", "saved_f": "%s petrol %s saved.",
           "replaced": " (today's earlier reading %s replaced)", "slip_on": " Slip attached.", "scan_title": "Scan the petrol slip",
           "page": "Vehicles page"},
    "hi": {"lang": "hi", "title": "Bike reading aur petrol", "off": "Abhi OFF — Dr sahab ke switch se khulega",
           "sub": "Bike ki subah ki reading — din mein kabhi bhi likh sakte hain. Scooty ka meter nahi — woh tracker se aata hai.",
           "meter": "Bike — subah ka meter", "meter_ph": "subah ki reading", "skip": "Reading nahi li? khaali chhod dein — chalega.",
           "petrol": "Petrol bhara?", "which": "Kaunsi gaadi", "none": "— koi nahi —", "rupees": "Kitne rupaye", "rupees_ph": "jaise 200",
           "save": "Save", "savescan": "Save karke slip scan karein", "last": "Pichhla", "nothing": "Kuch likha nahi — meter ya petrol bharein.",
           "e_meter": "Meter ki reading number mein likhein.", "e_low": "Reading %s pichhli %s (%s) se kam hai — dobara dekhein.",
           "e_jump": "Reading %s pichhli %s (%s) se 2,000 km se zyada hai — dobara dekhein.", "e_rupees": "Petrol ke rupaye likhein (jaise 200).",
           "e_which": "Petrol kis gaadi mein bhara — chunein.", "saved_m": "Bike reading %s save ho gayi.", "saved_f": "%s petrol %s save ho gaya.",
           "replaced": " (aaj ki pichhli reading %s badal di)", "slip_on": " Slip lag gayi.", "scan_title": "Petrol slip scan karein",
           "page": "Gaadiyon ka page"},
}


def staff_on(db):
    return (_setting(db, STAFF_SWITCH, "off") or "").strip().lower() == "on"


# S789 fold: the first may_log(), bound once under the name the layer after it calls
def _may_log_s1124(db, role=None):
    """The staff screen: the owner always; Shavez (manager) while rm.vehicles_staff_on is ON. Nobody else."""
    role = _role() if role is None else role
    return role == "owner" or (role == "manager" and staff_on(db))


def staff_words(role=None):
    role = _role() if role is None else role
    return STAFF_WORDS["en" if role == "owner" else "hi"]


def _two(db):
    """The two-wheelers the screen fills: the bike (meter + petrol) and the scooty (petrol only)."""
    return [v for v in vehicles(db, True) if v["wheels"] == "two"]


def _meter_bounds(db, v, day):
    before = db.execute("SELECT day, meter FROM rm_vreading WHERE vehicle_id=? AND source='meter' AND voided_at='' AND meter IS NOT NULL "
                        "AND day<? ORDER BY day DESC, id DESC LIMIT 1", (v["id"], day)).fetchone()
    after = db.execute("SELECT day, meter FROM rm_vreading WHERE vehicle_id=? AND source='meter' AND voided_at='' AND meter IS NOT NULL "
                       "AND day>? ORDER BY day, id LIMIT 1", (v["id"], day)).fetchone()
    return before, after


# S1486 (19-Dec-2026): the screen's page and template moved to the S1486 block below (S1124's and S1153's versions replaced).


def _may_vslip(r):
    return r is not None and not r["voided_at"] and not r["slip_file"] and (_owner() or (r["by_whom"] or "") == (_who() or "?"))


def staff_scan(fid):
    db = AR.get_db()
    r = db.execute("SELECT * FROM rm_vfuel WHERE id=?", (fid,)).fetchone()
    if not may_log(db) or r is None:
        abort(404)
    back = url_for("s1124_log") + "?saved=%d" % fid
    if not _may_vslip(r):
        return redirect(back)
    w = staff_words()
    cfg = {"title": w["scan_title"], "uploadUrl": url_for("s1124_slipadd", fid=fid), "fileField": "file", "uploadFields": {},
           "nameBase": "Petrol_slip_" + (r["day"] or ""), "backUrl": back, "allowIdCard": False, "allowBatch": False}
    widget_url = url_for("scanner_widget_js") + "?v=" + str(AR._widget_version())
    return AR.page(AR.SCAN_TPL, config=cfg, widget_url=widget_url)


def staff_slip_add(fid):
    db = AR.get_db()
    r = db.execute("SELECT * FROM rm_vfuel WHERE id=?", (fid,)).fetchone()
    if not may_log(db) or r is None:
        abort(404)
    back = url_for("s1124_log") + "?saved=%d" % fid
    if not _may_vslip(r):
        return redirect(back)
    try:
        name = _save_slip(request.files.get("file"), FUEL_WORDS["en" if _owner() else "hi"])
    except Refused:
        return redirect(back)
    if name:
        if db.execute("UPDATE rm_vfuel SET slip_file=? WHERE id=? AND slip_file='' AND voided_at=''", (name, fid)).rowcount:
            _audit(db, None, "vfuel_slip_added", {"fuel": fid})
        db.commit()
    return redirect(back)


def post_staff_switch():
    db = AR.get_db()
    on = (request.form.get("on") or "") == "1"
    db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (STAFF_SWITCH, "on" if on else "off"))
    _audit(db, None, "vehicles_staff_switch", {"on": on})
    db.commit()
    flash("Saved — the staff screen is %s." % ("ON: Shavez can open it" if on else "OFF"))
    return redirect(url_for("s1120_vehicles"))


# S789 fold: the first _staff_box(), bound once under the name the layer after it calls
def _staff_box_s1124():
    """The Vehicles page's line about the staff screen: the owner's switch, or Shavez's door while it is on."""
    try:
        db = AR.get_db()
        u = url_for("s1124_log")
        if _owner():
            on = staff_on(db)
            return Markup(render_template_string(
                """<div class=box style="margin:12px 0"><b>Staff phone screen</b> <span class=sub>— the bike's morning meter, scooty / bike petrol, the slip</span>
<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:6px"><span class="bdg {{'ok' if on else 'amber'}}">{{'ON — Shavez can open it' if on else 'OFF — Shavez cannot open it yet'}}</span>
<form method=post action="{{url_for('s1124_switch')}}" style="margin:0"><input type=hidden name=on value="{{'0' if on else '1'}}"><button class=btn>{{'Switch off' if on else 'Switch on'}}</button></form>
<a class=btn href="{{u}}">Open the screen ›</a></div><div class=sub style="margin-top:4px">Its address for his phone: https://followup.dr-manoj.in/scanapp/rm/vehicles/log</div></div>""", on=on, u=u))
        if staff_on(db) and _role() == "manager":
            return Markup('<div class=box style="margin:12px 0"><a class=btn href="%s">Scooty aur Bike ›</a></div>' % u)
    except Exception as ex:                                          # noqa: BLE001
        print("S1124 staff box: %s" % ex, file=sys.stderr)
    return Markup("")


# S789 fold: step 2 of _vctx(), bound once under the name the layer after it calls
def _vctx_s1151():
    c = _vctx_s1120()
    c["staff_box"] = _staff_box()
    return c


# S789 fold: step 2 of menu_items(), bound once under the name the layer after it calls
def _menu_pre1220(role):
    """The bar: S1059's 'Repair & maintenance', and for Shavez while the staff screen is on, 'Bike reading aur petrol'."""
    out = list(_menu_s1059(role))
    try:
        if role == "manager" and staff_on(AR.get_db()):
            out.append(("s1124_log", "Scooty aur Bike", url_for("s1124_log")))
    except Exception:                                                # noqa: BLE001
        pass
    return out


# ==================================================================================================== S1124 end


# ====================================================================================================== S1126_TRACKER_DOOR
# V3 of S624_VEHICLES_RENEWALS_PLAN: the tracker door. The tracker company mails a daily report to the owner's Gmail; the owner's own
# Apps Script (the Janitor, Tracker_Feed.gs) reads its Summary.csv and posts each day's km here, one row per device:
#     POST /rm/vehicles/api/tracker   {"rows": [{"dev": "<last 4 of the device name>", "day": "YYYY-MM-DD", "km": 14.6}, ...]}
# The token is the renewals door's own (renewals_one._tok_ok: header X-Finance-Renewals or X-Renewals-Token) -- no second secret.
# A device is the vehicle whose tracker_dev is its last four (or, while tracker_dev is empty, whose own last four it is) AND whose km
# come from the tracker; any other device (the bike's tracker while its km come from the meter) is counted 'not tracked', never saved.
# One live row per vehicle, day and source: the same km again changes nothing; a different km replaces it (the old kept, voided).
# Days before 01-12-2026, days in the future and km outside 0..1500 are refused per row. The last call is kept in rm.tracker_last.
# Idempotent: the script may post the same days every run. Read by the vehicle page's day rows (S1120): a day with no row after the
# first one reads 'no tracker mail that day' -- a quiet amber word.
from flask import jsonify                                              # noqa: E402

K7 = "S1126"
TRACKER_LAST = "rm.tracker_last"
TRACKER_MAX_KM = 1500.0
TRACKER_MAX_ROWS = 400


def _dev4(s):
    t = re.sub(r"[^A-Za-z0-9]", "", str(s or ""))
    return t[-4:].upper() if len(t) >= 4 else ""


def tracker_vehicle(db, dev):
    """The vehicle a device's last four belongs to, or (None, why)."""
    d = _dev4(dev)
    if not d:
        return None, "no device"
    for v in db.execute("SELECT * FROM rm_vehicle ORDER BY sort, id").fetchall():
        mine = (v["tracker_dev"] or "").upper() == d or (not (v["tracker_dev"] or "") and (v["last4"] or "").upper() == d)
        if mine:
            return (v, "") if v["km_source"] == "tracker" else (None, "not tracked")
    return None, "unknown device"


def tracker_take(db, rows, who="tracker"):
    """Save the rows; returns the counts. Never raises on one bad row -- that row is counted and skipped."""
    n = {"saved": 0, "same": 0, "replaced": 0, "not_tracked": 0, "unknown": 0, "refused": 0}
    today = _today().isoformat()
    for r in (rows or [])[:TRACKER_MAX_ROWS]:
        try:
            day = str((r or {}).get("day") or "")[:10]
            datetime.date.fromisoformat(day)
            km = float(str(r.get("km")).replace(",", ""))
        except Exception:                                            # noqa: BLE001
            n["refused"] += 1
            continue
        if day < VEH_FROM or day > today or not (0 <= km <= TRACKER_MAX_KM):
            n["refused"] += 1
            continue
        v, why = tracker_vehicle(db, r.get("dev"))
        if v is None:
            n["not_tracked" if why == "not tracked" else "unknown"] += 1
            continue
        old = db.execute("SELECT * FROM rm_vreading WHERE vehicle_id=? AND day=? AND source='tracker' AND voided_at=''", (v["id"], day)).fetchone()
        if old is not None and old["km"] is not None and abs(float(old["km"]) - km) < 0.05:
            n["same"] += 1
            continue
        if old is not None:
            db.execute("UPDATE rm_vreading SET voided_at=?, voided_by=? WHERE id=?", (_now(), who, old["id"]))
        rid = db.execute("INSERT INTO rm_vreading(vehicle_id, day, km, source, by_whom, by_role, at) VALUES(?,?,?,'tracker',?,'system',?)",
                         (v["id"], day, km, who, _now())).lastrowid
        _audit(db, None, "vtracker_added", {"reading": rid, "vehicle": v["vkey"], "day": day, "km": km,
                                            "replaced": old["id"] if old is not None else None})
        n["replaced" if old is not None else "saved"] += 1
    line = "%s rows %d . saved %d . same %d . replaced %d . not tracked %d . unknown %d . refused %d" % (
        _now(), min(len(rows or []), TRACKER_MAX_ROWS), n["saved"], n["same"], n["replaced"], n["not_tracked"], n["unknown"], n["refused"])
    db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (TRACKER_LAST, line))
    db.commit()
    return n


def api_tracker():
    ro = sys.modules.get("renewals_one")
    if ro is None or not hasattr(ro, "_tok_ok") or not ro._token():
        return jsonify(ok=False, error="not_enabled"), 503
    if not ro._tok_ok(request.headers.get("X-Finance-Renewals") or request.headers.get("X-Renewals-Token")):
        return jsonify(ok=False, error="bad_token"), 401
    body = request.get_json(silent=True) or {}
    rows = body.get("rows")
    if not isinstance(rows, list):
        return jsonify(ok=False, error="no_rows"), 400
    db = AR.get_db()
    ensure(db)
    n = tracker_take(db, rows)
    return jsonify(ok=True, kit=K7, **n)


# ==================================================================================================== S1126 end


# ====================================================================================================== S1150_RECEPTION_FUEL_DOORS
# The owner's word 18:10 / 18:57 IST 06-Dec-2026 (the parent's S638 plan s1; messages/parent_S638_2) and 05:22 IST 07-Dec ("build it"):
# the genset diesel screen (S1072/S1077, /rm/fuel) and the scooty / bike petrol + bike meter screen (S1124, /rm/vehicles/log) open to the
# RECEPTION login too -- each while its own switch is ON (rm.diesel_on . rm.vehicles_staff_on), as Shavez's door already was. This
# supersedes "No reception door (his word, 02-Dec)" in may_fuel's note. The screens themselves are unchanged (Roman Hinglish for staff).
#   * the six doors (the screen, its slip scan, its slip upload -- for each screen) are re-registered with a gate that admits owner,
#     manager AND reception; owner and manager pass exactly as checker_required passed them; any other role is refused as before;
#   * may_fuel / may_log re-bound: + reception while the screen's switch is ON; nothing else of the section opens to reception
#     (the R&M pages, the Vehicles page, the slips' view stay checker_required);
#   * the shared Reception login records WHO from the "Kaun kaam kar raha hai?" picker (S441's clinic_who cookie): 'Shivani (Reception)';
#     the picker is put on these two screens (and their scan pages) for the shared login only;
#   * the owner's Vehicles page line reads "Shavez and reception".
# Nothing written by this block; the switches are set ON by the installer's data step (his word), each with an rm_audit row.
K8 = "S1150"
S1150_ROLES = ("owner", "manager", "reception")
S1150_RECEPTION = "reception"


def may_fuel(db, role=None):
    """S1150: S1072's rule, and reception while rm.diesel_on is ON (his word 18:10 06-Dec)."""
    role = _role() if role is None else role
    return _may_fuel_s1072(db, role) or (role == S1150_RECEPTION and diesel_on(db))


def may_log(db, role=None):
    """S1150: S1124's rule, and reception while rm.vehicles_staff_on is ON (his word 18:57 06-Dec)."""
    role = _role() if role is None else role
    return _may_log_s1124(db, role) or (role == S1150_RECEPTION and staff_on(db))


def _s1150_s441():
    return getattr(AR, "S441", None) if AR is not None else None


def _who():
    """S1150: the shared Reception login is recorded as the person its picker named ('Shivani (Reception)'); everyone else unchanged."""
    try:
        s = _s1150_s441()
        u = g.user
        if s is not None and s.is_shared_login(u["username"]):
            return s.who_label(u["username"], u["display_name"], request.cookies) or _who_s1059()
    except Exception:                                                # noqa: BLE001
        pass
    return _who_s1059()


def _staff_box():
    """S1150: the owner's line on the Vehicles page names reception too."""
    s = str(_staff_box_s1124())
    s = s.replace("ON — Shavez can open it", "ON — Shavez and reception can open it").replace(
        "OFF — Shavez cannot open it yet", "OFF — Shavez and reception cannot open it yet")
    return Markup(s)


def _s1150_with_who(out):
    """The picker on a page served to the shared Reception login (once); any other answer passes unchanged."""
    try:
        s = _s1150_s441()
        if s is None or not isinstance(out, str) or "__whoS441" in out or "</body>" not in out:
            return out
        js = s.who_script(g.user["username"])
        if not js:
            return out
        i = out.rfind("</body>")
        return out[:i] + js + out[i:]
    except Exception:                                                # noqa: BLE001
        return out


def _s1150_door(fn):
    """checker_required's own steps, with reception admitted; the screen's own gate (may_fuel / may_log) decides the rest."""
    import functools

    @functools.wraps(fn)
    def w(*a, **k):
        u = AR.current_user()
        if not u:
            return redirect(url_for("login", next=request.path))
        if u["role"] not in S1150_ROLES:
            abort(403)
        g.user = u
        return _s1150_with_who(fn(*a, **k))
    return w


S1150_DOORS = (("s1072_fuel", "page_fuel"), ("s1077_scan", "fuel_scan"), ("s1077_slip", "fuel_slip_add"),
               ("s1124_log", "page_staff"), ("s1124_scan", "staff_scan"), ("s1124_slipadd", "staff_slip_add"))
S1150_OPENED = []


# ==================================================================================================== S1150 end


# ====================================================================================================== S1151_FUEL_DAY_TABLE
# The owner's word 05:22 IST 07-Dec-2026 ("I need to see scooty bike genset fuel and odometer in one single table") and his 'ok' 05:46 on
# mock-up v1 (https://claude.ai/artifact/FoSxh5mQJrAT9bbgzzJvTy, the Main artboard = the specification). On HIS Vehicles page, at the top,
# under the page's own Month: one row a day from 01-12-2026 (or the month's first day) to today --
#   Scooty: petrol (Rs, a slip link) . km (the tracker mail; it arrives next day)
#   Bike:   petrol (Rs, a slip link) . the morning meter . km (this reading less the one before it)
#   Genset: diesel litres . Rs (a slip link) . tank before -> after
#   Entered by (every name on that day's entries)
# a day with a reading missing (the bike's meter not noted, the scooty's tracker mail not come -- before today) shaded amber; then the
# month's totals and the cost per km / per litre. READ ONLY: rm_vfuel . rm_vreading . rm_fuel, voided rows left out; nothing written.
# The cars stay on their own pages. No genset hour meter (his word 06-Dec, S638). Owner only -- Shavez's and reception's pages unchanged.
# The page's template is RE-BOUND at load (one counted anchor; absent -> the page as before) -- no walked byte replaced (F-2038).
K9 = "S1151"


def _s1151_d(s):
    try:
        return datetime.date.fromisoformat(s[:10])
    except (TypeError, ValueError):
        return None


def s1151_model(db, ym):
    """The table's rows and totals for one month (read only)."""
    start, end = _ym_bounds(ym)
    start = max(start, VEH_FROM)
    today = _today()
    stop = min(end, (today + datetime.timedelta(days=1)).isoformat())          # today included
    two = _two(db)
    sc = next((v for v in two if v["km_source"] == "tracker"), None)
    bk = next((v for v in two if v["km_source"] == "meter"), None)
    g0 = genset(db)

    def vf(v):
        out = {}
        if v is None:
            return out
        for f in db.execute("SELECT * FROM rm_vfuel WHERE vehicle_id=? AND voided_at='' AND day>=? AND day<? ORDER BY day, id",
                            (v["id"], start, stop)).fetchall():
            out.setdefault(f["day"], []).append(f)
        return out

    sc_f, bk_f = vf(sc), vf(bk)
    tr, first = {}, None
    if sc is not None:
        tr = {r["day"]: r for r in db.execute("SELECT * FROM rm_vreading WHERE vehicle_id=? AND source='tracker' AND voided_at='' "
                                              "AND day>=? AND day<?", (sc["id"], start, stop)).fetchall()}
        first = db.execute("SELECT MIN(day) FROM rm_vreading WHERE vehicle_id=? AND source='tracker' AND voided_at=''", (sc["id"],)).fetchone()[0]
    mt, prev = {}, None
    if bk is not None:
        for r in db.execute("SELECT * FROM rm_vreading WHERE vehicle_id=? AND source='meter' AND voided_at='' AND meter IS NOT NULL "
                            "AND day>=? AND day<? ORDER BY day, id", (bk["id"], start, stop)).fetchall():
            mt[r["day"]] = r
        p = db.execute("SELECT meter FROM rm_vreading WHERE vehicle_id=? AND source='meter' AND voided_at='' AND meter IS NOT NULL "
                       "AND day<? ORDER BY day DESC, id DESC LIMIT 1", (bk["id"], start)).fetchone()
        prev = float(p[0]) if p is not None else None
    gf = {}
    if g0 is not None:
        for r in reversed(fuel_rows(db, g0["id"], start, stop)):
            gf.setdefault(r["day"], []).append(r)
    rows = []
    tot = {"sc_rs": 0.0, "sc_km": 0.0, "bk_rs": 0.0, "bk_km": 0.0, "g_l": 0.0, "g_rs": 0.0, "g_n": 0}
    d = _s1151_d(start)
    while d is not None and d.isoformat() < stop:
        k = d.isoformat()
        past = d < today
        r = {"day": k, "dname": "%s %s" % (d.strftime("%a"), d.strftime("%d-%m")), "sc_fuel": sc_f.get(k, []), "bk_fuel": bk_f.get(k, []),
             "g_fuel": gf.get(k, []), "sc_km": "—", "sc_flag": False, "bk_meter": "—", "bk_km": "—", "bk_flag": False}
        t = tr.get(k)
        if t is not None and t["km"] is not None:
            r["sc_km"] = "%g" % t["km"]
            tot["sc_km"] += float(t["km"])
        elif sc is not None and first and k >= first and past:
            r["sc_flag"] = True
        m = mt.get(k)
        if m is not None:
            r["bk_meter"] = format(int(round(float(m["meter"]))), ",")
            if prev is not None and float(m["meter"]) >= prev:
                km = float(m["meter"]) - prev
                r["bk_km"] = "%g" % km
                tot["bk_km"] += km
            prev = float(m["meter"])
        elif bk is not None and past:
            r["bk_flag"] = True
        for f in r["sc_fuel"]:
            tot["sc_rs"] += float(f["rupees"])
        for f in r["bk_fuel"]:
            tot["bk_rs"] += float(f["rupees"])
        for f in r["g_fuel"]:
            tot["g_l"] += float(f["litres"])
            tot["g_rs"] += float(f["rupees"])
            tot["g_n"] += 1
        r["g_tank"] = "; ".join("%s → %s" % (tank_word(f["tank_before"]), tank_word(f["tank_after"])) for f in r["g_fuel"]) or "—"
        names = [f["by_whom"] for f in r["sc_fuel"] + r["bk_fuel"] + r["g_fuel"]] + ([m["by_whom"]] if m is not None else [])
        seen = []
        for n in names:
            if n and n not in seen:
                seen.append(n)
        r["by"] = ", ".join(seen)
        r["amber"] = r["sc_flag"] or r["bk_flag"]
        rows.append(r)
        d += datetime.timedelta(days=1)
    per = {"sc": (tot["sc_rs"] / tot["sc_km"]) if tot["sc_km"] else None, "bk": (tot["bk_rs"] / tot["bk_km"]) if tot["bk_km"] else None,
           "g": (tot["g_rs"] / tot["g_l"]) if tot["g_l"] else None}
    cur = ym == today.strftime("%Y-%m")
    return {"rows": rows, "tot": tot, "per": per, "label": ("%s so far" % _ym_word(ym).split(" ")[0]) if cur else ("%s total" % _ym_word(ym)),
            "has": {"sc": sc is not None, "bk": bk is not None, "g": g0 is not None}}


# S789 fold: S1151_TPL's final text written once (its later edits folded in).
S1151_TPL = """<section id=s1151 style="margin:0 0 14px"><div class=gh><h3>Fuel &amp; readings — {{ymw(ym)}}</h3><span class=sub>one row a day</span></div>
<p class=sub style="margin:0 16px 8px">One row a day, from 01-12-2026. Scooty km from the tracker mail (it arrives next day) · bike from the morning meter · genset tank before → after.</p>
<div class=scroll style="overflow-x:auto"><table style="border-collapse:collapse;width:100%;font-size:14px">
<tr style="background:#EEF1F7;color:#1f3864;font-size:12px;text-transform:uppercase;letter-spacing:.04em"><th rowspan=2 style="text-align:left;vertical-align:bottom">Date</th>
<th colspan=2 style="text-align:center;border-left:2px solid #C9D2E3">Scooty</th><th colspan=3 style="text-align:center;border-left:2px solid #C9D2E3">Bike</th>
<th colspan=3 style="text-align:center;border-left:2px solid #C9D2E3">Genset</th><th rowspan=2 style="text-align:left;vertical-align:bottom;border-left:2px solid #C9D2E3">Entered by</th></tr>
<tr style="background:#EEF1F7;color:#4A4A45;font-size:12px"><th style="text-align:right;border-left:2px solid #C9D2E3">Petrol</th><th style="text-align:right">Km</th>
<th style="text-align:right;border-left:2px solid #C9D2E3">Petrol</th><th style="text-align:right">Meter</th><th style="text-align:right">Km</th>
<th style="text-align:right;border-left:2px solid #C9D2E3">Diesel</th><th style="text-align:right">Rs</th><th style="text-align:right">Tank</th></tr>
{% for r in m.rows %}<tr{% if r.amber %} style="background:#FFF4E5"{% endif %}><td style="white-space:nowrap">{{r.dname}}</td>
<td style="text-align:right;border-left:2px solid #EEF1F7;white-space:nowrap">{% for f in r.sc_fuel %}<div>{{rs(f.rupees)}}{% if f.slip_file %} · <a href="{{url_for('s1120_slip', fid=f.id)}}" target=_blank>slip</a>{% endif %}</div>{% else %}—{% endfor %}</td>
<td style="text-align:right{% if r.sc_flag %};color:#8a4b00{% endif %}">{{'no mail' if r.sc_flag else r.sc_km}}</td>
<td style="text-align:right;border-left:2px solid #EEF1F7;white-space:nowrap">{% for f in r.bk_fuel %}<div>{{rs(f.rupees)}}{% if f.slip_file %} · <a href="{{url_for('s1120_slip', fid=f.id)}}" target=_blank>slip</a>{% endif %}</div>{% else %}—{% endfor %}</td>
<td style="text-align:right{% if r.bk_flag %};color:#8a4b00{% endif %}">{{'not noted' if r.bk_flag else r.bk_meter}}</td><td style="text-align:right">{{r.bk_km}}</td>
<td style="text-align:right;border-left:2px solid #EEF1F7;white-space:nowrap">{% for f in r.g_fuel %}<div>{{'%g' % f.litres}} L</div>{% else %}—{% endfor %}</td>
<td style="text-align:right;white-space:nowrap">{% for f in r.g_fuel %}<div>{{rs(f.rupees)}}{% if f.slip_file %} · <a href="{{url_for('s1072_slip', fid=f.id)}}" target=_blank>slip</a>{% endif %}</div>{% else %}—{% endfor %}</td>
<td style="text-align:right;white-space:nowrap">{{r.g_tank}}</td><td style="border-left:2px solid #EEF1F7">{{r.by}}</td></tr>
{% else %}<tr><td colspan=10 class=muted>Nothing for this month yet.</td></tr>{% endfor %}
<tr style="background:#F4F6FA;font-weight:700;border-top:2px solid #1f3864"><td>{{m.label}}</td><td style="text-align:right;border-left:2px solid #EEF1F7">{{rs(m.tot.sc_rs)}}</td><td style="text-align:right">{{km(m.tot.sc_km)}}</td>
<td style="text-align:right;border-left:2px solid #EEF1F7">{{rs(m.tot.bk_rs)}}</td><td style="text-align:right">—</td><td style="text-align:right">{{km(m.tot.bk_km)}}</td>
<td style="text-align:right;border-left:2px solid #EEF1F7">{{'%g' % m.tot.g_l}} L</td><td style="text-align:right">{{rs(m.tot.g_rs)}}</td><td style="text-align:right">{{m.tot.g_n}} refill{{'' if m.tot.g_n == 1 else 's'}}</td><td style="border-left:2px solid #EEF1F7"></td></tr>
<tr style="color:#4A4A45;font-size:13px"><td>Per unit</td><td colspan=2 style="border-left:2px solid #EEF1F7">{{ ('Rs %.1f per km' % m.per.sc) if m.per.sc else '—' }}</td><td colspan=3 style="border-left:2px solid #EEF1F7">{{ ('Rs %.1f per km' % m.per.bk) if m.per.bk else '—' }}</td>
<td colspan=3 style="border-left:2px solid #EEF1F7">{{('Rs %.0f per litre' % m.per.g) if m.per.g else '—'}}</td><td style="border-left:2px solid #EEF1F7"></td></tr>
</table></div>
<p class=sub style="margin:6px 16px 0"><span style="display:inline-block;width:12px;height:12px;background:#FFF4E5;border:1px solid #E8C99A;vertical-align:-1px"></span> a day with a reading missing · a “slip” link beside an amount opens its slip · the cars (Wagon R, Vento, Carnival) stay on their own pages</p></section>
"""


def s1151_table(ym):
    """The table as page markup -- the owner only; '' for anyone else or on any fault (the page then shows as before)."""
    try:
        if not _owner():
            return Markup("")
        db = AR.get_db()
        return Markup(render_template_string(S1151_TPL, m=s1151_model(db, ym), ym=ym, **_vctx_s1151()))
    except Exception as ex:                                          # noqa: BLE001
        print("S1151 table: %s" % ex, file=sys.stderr)
        return Markup("")


S1151_PLACED = True                                              # S789 fold: the template below/above carries it


# S789 fold: step 3 of _vctx(), bound once under the name the layer after it calls
def _vctx_pre1213():
    c = _vctx_s1151()
    c["s1151_table"] = s1151_table
    return c
# ==================================================================================================== S1151 end


# ====================================================================================================== S1153_PETROL_AAJ_KAL
# The owner's word 05:46 IST 07-Dec-2026 ('yes' to "Kab bhara? Aaj / Kal") and his 'final' 05:57 on the mock-up
# (https://claude.ai/artifact/FoSxh5mQJrAT9bbgzzJvTy, the Petrol artboard = the specification): on the staff bike / scooty screen
# (/rm/vehicles/log, S1124; reception's door S1150) petrol may be entered for TODAY or YESTERDAY -- two big buttons above "Kaunsi gaadi",
# Aaj chosen unless the page is opened with ?kab=kal (the morning card's "kal petrol"). The bike's morning meter is always today's.
# A saved 'kal' entry says so: "Scooty petrol Rs 200 — kal (06-12) ka — save ho gaya." Nothing else of the screen changes.
# The screen's template and words are RE-BOUND at load (two counted anchors; absent -> the screen as before) and page_staff is
# re-bound beside S1124's (its bytes untouched, F-2038); the S1124 / S1150 mounts pick up this page_staff at init.
# Also (seen in the live read of S1151, 06:0x): his table's per-unit line read 'Rs 0.00' -- now 'Rs 1.9 per km' or a dash, as the mock-up.
K10 = "S1153"
STAFF_WORDS["en"].update(kab="When filled?", aaj="Today", kal="Yesterday", saved_f_kal="%s petrol %s — yesterday (%s) — saved.")
STAFF_WORDS["hi"].update(kab="Kab bhara?", aaj="Aaj", kal="Kal", saved_f_kal="%s petrol %s — kal (%s) ka — save ho gaya.")
# + the per-unit line of his table (S1151) as the mock-up wrote it: "Rs 1.9 per km"; a dash when there is nothing to divide.
S1153_PK_PLACED = True                                              # S789 fold: the template below/above carries it

# ==================================================================================================== S1153 end


# ====================================================================================================== S1486_SCOOTY_BIKE_CARD
# The owner's 'Build' 10:29 IST 19-Dec-2026 on https://claude.ai/artifact/LD83Pc1qfG2kyczabUNGMk (the specification): the staff screen
# /rm/vehicles/log, the same for Shivani, Alisha, the reception login and Shavez (Roman Hinglish), English for the owner.
#   * heading "Scooty aur Bike"; the bike's morning meter alone with its own Save; saved = a green box with the reading and the time, 'Badlein' the same day;
#   * petrol by taps: Scooty / Bike buttons, 'Nahi bhara' or 'Haan, bhara', Aaj / Kal, Rs 100 / 200 / 300 / Aur; 'Aaj dono mein petrol nahi bhara' = one tap;
#   * 'Nahi bhara' is written by the morning card's OWN door (/finance/subah/api/answer, the parent's morning_entry.py: one writer), and the late / done words
#     are read from its card (/finance/subah/api/card) in the person's browser; a missed day still open on that card stands below with its date;
#   * a saved form answers with a redirect: a refresh never writes it a second time.
# It REPLACES S1124's page_staff + STAFF_TPL and S1153's re-binding of them (S1153's checks of the meter and the money are kept word for word).
K22 = "S1486"
STAFF_WORDS["en"].update(title="Scooty and Bike", petrol="Petrol", left="not told yet", late="late", no="Not filled", yes="Yes, filled", both="No petrol in either today",
                         ask="%s — petrol filled?", other="Other", change="Change", m_saved="Saved", all_done="Today's petrol is recorded",
                         net="Not saved. Tap again.", preview="Staff write this", past="%s · %s — petrol filled?", e_empty="Type the amount.")
STAFF_WORDS["hi"].update(title="Scooty aur Bike", petrol="Petrol", left="baaki", late="late", no="Nahi bhara", yes="Haan, bhara", both="Aaj dono mein petrol nahi bhara",
                         ask="%s mein petrol bhara?", other="Aur", change="Badlein", m_saved="Saved", all_done="Aaj ka petrol likh diya",
                         net="Save nahi hua — dobara dabaiye.", preview="Staff likhte hain", past="%s · %s — petrol bhara?", e_empty="Rupaye likhiye.")
S1486_JS_WORDS = ("left", "late", "no", "yes", "both", "ask", "other", "all_done", "net", "preview", "past", "e_empty")
STAFF_TPL = """<!doctype html><html lang={{w.lang}}><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>{{w.title}}</title>
<style>body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#F4F4F0;color:#1C1C1A}.w{max-width:440px;margin:0 auto;padding:14px 16px 28px;box-sizing:border-box}
[hidden]{display:none!important}.sub{font-size:13px;color:#5A5A55}h2{margin:2px 0 12px;font-size:24px}h3{margin:0 0 10px;font-size:19px}.lb{display:block;font-size:16px;font-weight:700;margin:0 0 6px}
.w button{font-family:inherit;font-size:17px;font-weight:700;min-height:50px;border-radius:10px;border:2px solid #1f3864;background:#fff;color:#1f3864;padding:6px;margin:0;width:100%;cursor:pointer}
.w button.on,.w button.p{background:#1f3864;color:#fff}.w input.t{font-size:18px;box-sizing:border-box;width:100%;min-height:50px;padding:0 12px;border:1px solid #8b8b84;border-radius:10px;background:#fff;color:#1C1C1A}
.mr{display:flex;gap:8px}.mr .t{flex:1 1 auto;min-width:0}.mr button{flex:0 0 88px}.ms{display:flex;align-items:center;gap:10px;border:2px solid #2F7A62;border-radius:10px;background:#E6F2EE;color:#0E5A45;padding:5px 7px 5px 14px}
.ms b{font-size:22px}.ms span{flex:1;font-size:15px;font-weight:700}.w .ms button{width:auto;min-height:44px;padding:0 12px;border:1px solid #0E5A45;color:#0E5A45;font-size:15px}
hr{border:0;border-top:1px solid #DEDED8;margin:16px 0}.g2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:8px}.g4{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
.w button.v{min-height:76px;border-radius:12px;font-size:20px}.w button.v small{display:block;font-size:14px;margin-top:4px;color:#A5281B}.w button.v.d{background:#E6F2EE;border-color:#2F7A62;color:#0E5A45}
.w button.v.d small{color:#0E5A45}.w button.v.n small{color:#5A5A55}.w button.v.on{background:#1f3864;border-color:#1f3864;color:#fff}.w button.v.on small{color:#fff}
.pn{background:#fff;border:1px solid #CFCFC8;border-radius:14px;padding:14px;margin-top:12px}.pn b.q{display:block;font-size:17px;margin:0 0 10px}.pn b.s{display:block;font-size:15px;margin:14px 0 6px}.w .mt{margin-top:10px}
.note{border-radius:10px;padding:11px 14px;margin:10px 0 0;font-size:16px}.ok{background:#E6F2EE;color:#0E5A45;font-weight:700}.bad{background:#FDE8E1;color:#8F2D0E}.off{background:#FFF4E5;color:#8a4b00;font-size:13px}</style></head>
<body><div class=w>{% if not on %}<div class="note off">{{w.off}}</div>{% endif %}<h2>{{w.title}}</h2>
{% if bike %}<label class=lb for=mt>{{w.meter}}</label>
{% if mr and not mbad %}<div class=ms id=ms><b>{{mr.n}}</b><span>✓ {{w.m_saved}} · {{mr.at}}</span><button type=button id=mc>{{w.change}}</button></div>{% endif %}
<form method=post id=mf action="{{me}}"{{' hidden' if mr and not mbad}}><div class=mr><input class=t id=mt name=meter inputmode=numeric autocomplete=off value="{{f.meter}}" placeholder="{{w.meter_ph}}" required><button class=p name=go value=meter>{{w.save}}</button></div></form>
{% if mbad %}<div class="note bad">{{mbad}}</div>{% endif %}<hr>{% endif %}
<h3>{{w.petrol}}</h3>{% if msg %}<div class="note {{cls}}" style="margin:0 0 10px">{{msg}}</div>{% endif %}
<div class=g2>{% for v in two %}<button type=button class="v n" data-veh="{{v.vkey}}">{{v.name}}<small>…</small></button>{% endfor %}</div>
<button type=button class=mt id=both hidden>{{w.both}}</button><div class="note bad" id=er hidden></div>
<div class=pn id=pn hidden><b class=q id=q></b><div class=g2><button type=button id=no>{{w.no}}</button><button type=button id=yes>{{w.yes}}</button></div>
<form method=post id=pf action="{{me}}" hidden><input type=hidden name=vkey id=fv><input type=hidden name=kab id=fk><b class=s>{{w.kab}}</b>
<div class=g2><button type=button data-kab=aaj>{{w.aaj}} · {{d_aaj}}</button><button type=button data-kab=kal>{{w.kal}} · {{d_kal}}</button></div><b class=s>{{w.rupees}}</b>
<div class=g4><button type=button data-rup=100>100</button><button type=button data-rup=200>200</button><button type=button data-rup=300>300</button><button type=button data-rup="">{{w.other}}</button></div>
<input class="t mt" name=rupees id=fr inputmode=numeric autocomplete=off placeholder="{{w.rupees_ph}}" aria-label="{{w.rupees}}" hidden>
<button class="p mt" name=go value=save>{{w.save}}</button><button class=mt name=go value=scan>{{w.savescan}}</button></form></div>
<div id=old></div><div class="note ok" id=all hidden>✓ {{w.all_done}}</div>
{% if owner_link %}<p class=sub><a href="{{owner_link}}">{{w.page}} ›</a></p>{% endif %}</div>
<script>(function(){var S={{st|tojson}},W=S.w,CARD=null,SEL='',FILL=false,KAB=S.kab,RS=S.rs;
function $(i){return document.getElementById(i);}function all(q){return Array.prototype.slice.call(document.querySelectorAll(q));}
var V=all('.w [data-veh]'),N={};V.forEach(function(b){N[b.dataset.veh]=b.firstChild.nodeValue;});
function ln(k,d){return ((CARD&&CARD.open&&CARD.on!==false&&CARD.lines)||[]).filter(function(x){return x.key===k&&x.day===(d||S.today);})[0];}
function say(k){var x=ln(k),w=(x&&x.words)||'',r=/^Rs [\\d,]+/.exec(w),t=/\\d\\d:\\d\\d/.exec(w);
 if(x&&x.done)return {d:1,t:'✓ '+(r?r[0]:W.no)+(t?' · '+t[0]:'')};if(S.fills[k])return {d:1,t:'✓ '+S.fills[k]};
 if(x)return {d:0,l:x.late,t:x.late?W.late:W.left};return {d:0,t:CARD===null?'…':''};}
function err(t){$('er').hidden=!t;$('er').textContent=t||'';}
function paint(){var done=0,can=0;V.forEach(function(b){var k=b.dataset.veh,s=say(k),on=SEL===k;done+=s.d;if(ln(k)&&!s.d)can++;b.className='v'+(on?' on':(s.d?' d':(s.l?'':' n')));b.setAttribute('aria-pressed',on);b.lastChild.textContent=s.t;});
 $('both').hidden=!!SEL||V.length<2||can<V.length;$('all').hidden=!!SEL||done<V.length;$('pn').hidden=!SEL;
 if(SEL){var x=ln(SEL,KAB==='kal'&&S.past?S.past:'');$('q').textContent=W.ask.replace('%s',N[SEL]);$('no').hidden=!x||x.done;$('yes').className=FILL?'on':'';$('pf').hidden=!FILL;$('fv').value=SEL;$('fk').value=KAB;
  all('#pf [data-kab]').forEach(function(b){b.className=b.dataset.kab===KAB?'on':'';});var q=['100','200','300'].indexOf(RS)<0;all('#pf [data-rup]').forEach(function(b){b.className=(q?b.dataset.rup==='':b.dataset.rup===RS)?'on':'';});
  $('fr').hidden=!q;if(!q)$('fr').value=RS;}
 var o=$('old');o.textContent='';if(!SEL)((CARD&&CARD.open&&CARD.on!==false&&CARD.lines)||[]).forEach(function(x){if(x.done||x.day===S.today||!N[x.key])return;var p=document.createElement('div');p.className='pn';
  var b=document.createElement('b');b.className='q';b.textContent=W.past.replace('%s',N[x.key]).replace('%s',x.day.slice(8)+'-'+x.day.slice(5,7));p.appendChild(b);var g=document.createElement('div');g.className='g2';
  var n=document.createElement('button');n.type='button';n.textContent=W.no;n.onclick=function(){nahi([[x.key,x.day]],n);};g.appendChild(n);
  if(x.day===S.yday){var y=document.createElement('button');y.type='button';y.textContent=W.yes;y.onclick=function(){SEL=x.key;FILL=true;KAB='kal';RS='200';S.past=x.day;err('');paint();$('pn').scrollIntoView({block:'center'});};g.appendChild(y);}
  p.appendChild(g);o.appendChild(p);});}
function load(){return fetch('/finance/subah/api/card'+(S.own?'?as=reception':''),{credentials:'same-origin'}).then(function(r){return r.ok?r.json():null;}).catch(function(){return null;}).then(function(d){CARD=(d&&d.ok&&d.card)||false;paint();});}
var BUSY=false;
function nahi(L,b){if(BUSY)return;err('');if(S.own){err(W.preview);return;}BUSY=true;b.disabled=true;var bad='';
 (function next(i){if(i>=L.length){BUSY=false;b.disabled=false;if(!bad){SEL='';FILL=false;KAB='aaj';S.past='';}err(bad);load();return;}
  fetch('/finance/subah/api/answer',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({line:L[i][0],day:L[i][1],answer:'nahi'})})
   .then(function(r){return r.json();}).catch(function(){return null;}).then(function(x){if(!(x&&(x.ok||x.error==='already_done')))bad=(x&&x.message)||W.net;next(i+1);});})(0);}
V.forEach(function(b){b.onclick=function(){var k=b.dataset.veh;err('');if(SEL===k)SEL='';else{SEL=k;FILL=!(ln(k)&&!ln(k).done)&&CARD!==null;KAB=S.kab;RS='200';S.past='';}paint();};});
$('both').onclick=function(){nahi(V.map(function(b){return [b.dataset.veh,S.today];}),$('both'));};
$('no').onclick=function(){nahi([[SEL,KAB==='kal'&&S.past?S.past:S.today]],$('no'));};$('yes').onclick=function(){FILL=true;err('');paint();};
all('#pf [data-kab]').forEach(function(b){b.onclick=function(){KAB=b.dataset.kab;paint();};});
all('#pf [data-rup]').forEach(function(b){b.onclick=function(){RS=b.dataset.rup;if(!RS){$('fr').value='';}paint();if(!RS)$('fr').focus();};});
$('fr').oninput=function(){err('');};var SENT=false;$('pf').onsubmit=function(){if(SENT)return false;if(!$('fr').value.trim()){err(W.e_empty);return false;}SENT=true;return true;};
if($('mf')){var MS=false;$('mf').onsubmit=function(){if(MS)return false;MS=true;return true;};}
window.addEventListener('pageshow',function(e){SENT=false;MS=false;if(e.persisted)load();});
if($('mc'))$('mc').onclick=function(){$('ms').hidden=true;$('mf').hidden=false;$('mt').focus();};
if(S.sel&&N[S.sel]){SEL=S.sel;FILL=!!S.fill;if(FILL&&['100','200','300'].indexOf(RS)<0)$('fr').value=RS;}paint();load().then(function(){var x=SEL&&!FILL&&ln(SEL);if(x&&x.done){SEL='';paint();}});})();</script></body></html>"""


def _s1153_saved_word(w, name, rupees, day, today):
    if day and day != today:
        return w["saved_f_kal"] % (name, rs(rupees), dmy(day)[:5])
    return w["saved_f"] % (name, rs(rupees))


def page_staff():
    """The staff screen (S1486): the bike's meter of today; petrol dated today or yesterday. 'Nahi bhara' goes to the morning card's own door."""
    db = AR.get_db()
    if not may_log(db):
        return "Yeh screen Dr sahab ke switch on karne par khulegi.", 403
    w = staff_words()
    two = _two(db)
    bike = next((v for v in two if v["km_source"] == "meter"), None)
    t0 = _today()
    today = t0.isoformat()
    kal = (t0 - datetime.timedelta(days=1)).isoformat()
    blank = {"meter": "", "vkey": "", "rupees": "", "kab": "aaj"}
    f = dict(blank, kab="kal" if (request.args.get("kab") or "").strip().lower() == "kal" else "aaj")
    msg, cls, mbad, fill = "", "", "", False
    pick = (request.args.get("v") or "").strip()
    sv = _int(request.args.get("saved") or "", 1)
    if request.method == "GET" and sv:
        r = db.execute("SELECT f.*, v.name FROM rm_vfuel f JOIN rm_vehicle v ON v.id=f.vehicle_id WHERE f.id=? AND f.voided_at=''", (sv,)).fetchone()
        if r is not None:
            msg, cls = _s1153_saved_word(w, r["name"], r["rupees"], r["day"], today) + (w["slip_on"] if r["slip_file"] else ""), "ok"
    if request.method == "POST":
        fm = request.form
        f = {k: (fm.get(k) or "").strip() for k in blank}
        f["kab"] = "kal" if f["kab"].lower() == "kal" else "aaj"
        fday = kal if f["kab"] == "kal" else today
        at_meter = False
        try:
            said, fid = False, None
            if f["meter"] and bike is not None:
                at_meter = True
                try:
                    mt = float(f["meter"].replace(",", ""))
                except ValueError:
                    raise Refused(w["e_meter"])
                if not 0 <= mt <= 9999999:                            # 'nan' and 'inf' are refused with the rest
                    raise Refused(w["e_meter"])
                b0, a0 = _meter_bounds(db, bike, today)
                if b0 is not None and mt < float(b0["meter"]):
                    raise Refused(w["e_low"] % ("%g" % mt, "%g" % b0["meter"], dmy(b0["day"])))
                if b0 is not None and mt > float(b0["meter"]) + STAFF_JUMP:
                    raise Refused(w["e_jump"] % ("%g" % mt, "%g" % b0["meter"], dmy(b0["day"])))
                old = db.execute("SELECT * FROM rm_vreading WHERE vehicle_id=? AND day=? AND source='meter' AND voided_at=''", (bike["id"], today)).fetchone()
                if old is not None:
                    db.execute("UPDATE rm_vreading SET voided_at=?, voided_by=? WHERE id=?", (_now(), _who() or "?", old["id"]))
                rid = db.execute("INSERT INTO rm_vreading(vehicle_id, day, meter, source, by_whom, by_role, at) VALUES(?,?,?,'meter',?,?,?)",
                                 (bike["id"], today, mt, _who() or "?", _role(), _now())).lastrowid
                _audit(db, None, "vmeter_added", {"reading": rid, "vehicle": bike["vkey"], "day": today, "meter": mt,
                                                  "replaced": old["id"] if old is not None else None})
                said, at_meter = True, False
            if f["vkey"] or f["rupees"]:
                v = next((x for x in two if x["vkey"] == f["vkey"]), None)
                if v is None:
                    raise Refused(w["e_which"])
                rup = _num(f["rupees"])
                if not rup or rup > 100000:
                    raise Refused(w["e_rupees"])
                fid = db.execute("INSERT INTO rm_vfuel(vehicle_id, day, rupees, slip_file, by_whom, by_role, at) VALUES(?,?,?,'',?,?,?)",
                                 (v["id"], fday, rup, _who() or "?", _role(), _now())).lastrowid
                _audit(db, None, "vfuel_added", {"fuel": fid, "vehicle": v["vkey"], "day": fday, "rupees": rup, "by": "staff screen", "kab": f["kab"]})
                said = True
            if not said:
                raise Refused(w["nothing"])
            db.commit()
            if fm.get("go") == "scan" and fid:
                return redirect(url_for("s1124_scan", fid=fid))
            return redirect(url_for("s1124_log") + ("?saved=%d" % fid if fid else ""))
        except Refused as e:
            db.rollback()
            if at_meter:
                mbad = str(e)
            else:
                msg, cls, pick, fill = str(e), "bad", f["vkey"], True
    mr = None
    if bike is not None:
        r = db.execute("SELECT meter, at FROM rm_vreading WHERE vehicle_id=? AND day=? AND source='meter' AND voided_at=''", (bike["id"], today)).fetchone()
        if r is not None:
            mr = {"n": rs(r["meter"]).replace("Rs ", ""), "at": str(r["at"] or "")[11:16]}
            f["meter"] = f["meter"] or "%d" % r["meter"]
    fills = {}
    for r in db.execute("SELECT v.vkey, SUM(f.rupees) AS s, MAX(f.at) AS at FROM rm_vfuel f JOIN rm_vehicle v ON v.id=f.vehicle_id "
                        "WHERE v.wheels='two' AND f.day=? AND f.voided_at='' GROUP BY v.vkey", (today,)):
        fills[r["vkey"]] = "%s · %s" % (rs(r["s"]), str(r["at"] or "")[11:16])
    st = {"w": {k: w[k] for k in S1486_JS_WORDS}, "own": _role() == "owner", "today": today, "yday": kal, "past": "", "sel": pick, "fill": fill,
          "kab": f["kab"], "rs": f["rupees"] or "200", "fills": fills}
    return render_template_string(STAFF_TPL, w=w, f=f, msg=msg, cls=cls, mbad=mbad, mr=mr, two=two, bike=bike, st=st, on=staff_on(db), me=url_for("s1124_log"),
                                  d_aaj=dmy(today)[:5], d_kal=dmy(kal)[:5], owner_link=(url_for("s1120_vehicles") if _owner() or may_see(db) else ""))


def void_s1486(db_path, dry=False):
    """The data step, once: the bike's meter reading of 08-12-2026 leaves every page and count (voided, its row kept). His word 10:18 IST 19-Dec-2026."""
    db = sqlite3.connect(db_path, timeout=20)
    db.row_factory = sqlite3.Row
    try:
        rows = db.execute("SELECT r.id, r.meter FROM rm_vreading r JOIN rm_vehicle v ON v.id=r.vehicle_id WHERE v.vkey='bike' AND r.day='2026-12-08' "
                          "AND r.source='meter' AND r.voided_at=''").fetchall()
        if not rows:
            return "bike reading of 08-12-2026: none live -- nothing written"
        if len(rows) != 1:
            return "STOP: %d live bike readings of 08-12-2026" % len(rows)
        if dry:
            return "bike reading of 08-12-2026: 1 to void"
        db.execute("UPDATE rm_vreading SET voided_at=?, voided_by='owner (S1486)' WHERE id=? AND voided_at=''", (_now(), rows[0]["id"]))
        _audit(db, None, "vmeter_voided", {"reading": rows[0]["id"], "day": "2026-12-08", "meter": rows[0]["meter"], "by": "S1486, the owner's word"})
        db.commit()
        return "bike reading of 08-12-2026: voided (id %d)" % rows[0]["id"]
    finally:
        db.close()
# ==================================================================================================== S1486 end


# ====================================================================================================== S1213_RM_TOP_BLOCK
# The owner's word 10:11 IST 11-Dec-2026 ('mockup looks okay') on https://claude.ai/artifact/WfAjKm2kLBeRTZPTqaEfgv (Scooty,
# Genset and Bike boards = the specification), F-2101 / A-D271: EVERY repair / service of a machine and its next due date at the TOP
# of that machine's own page -- each vehicle's page (/rm/vehicles/<key>) and each machine page (/assets/<id>) -- one setup for all.
# The cause (read live 10:0x): his scooty repair of 09-Dec was saved in the machine page's older Service log (service_logs), which
# R&M never read; its 'next due' reached no list. Now the block reads BOTH: R&M jobs (rm_job) and service-log rows; a service log's
# next due (the newest log of a machine that names one, from 01-12-2026) becomes ONE item on the Renewals list (source 'rm_log',
# group Vehicle for a vehicle, else Clinic), moved by the next log, closed when no log names one; a person's Done on Renewals is
# followed, never overruled. The old 'Service & repairs' section at the bottom of both pages goes (the block replaces it); the
# vehicle page's wrong 'every 6 months' line goes with it. The Vehicles list card and his table read the logs too.
# Bike meter (his 10:13-10:16): a lower reading stays REFUSED; its message in Devanagari. Same reading = 0 km (as today).
# Everything RE-BOUND at load (F-2038): VONE_TPL and FOLDS_TPL on counted anchors (absent -> as before), vsummary / machine_folds /
# sync_safe / _job_form_defaults / _vctx / init wrapped, asset_machine.sections wrapped at init; nothing above this line changes.
K11 = "S1213"
S1213_FROM = "2026-12-01"
S1213_DDL = ("CREATE TABLE IF NOT EXISTS rm_logrenewal(id INTEGER PRIMARY KEY, asset_id INTEGER NOT NULL, log_id INTEGER NOT NULL, "
             "item_id INTEGER NOT NULL, made_at TEXT, voided_at TEXT NOT NULL DEFAULT '')",)


STAFF_WORDS["hi"]["e_low"] = "रीडिंग %s पिछली %s (%s) से कम है — सही रीडिंग लिखें।"


def _s1213_iso(s):
    s = str(s or "").strip()[:10]
    try:
        datetime.date.fromisoformat(s)
        return s
    except ValueError:
        return ""


def _s1213_months(d0, d1):
    try:
        a, b = datetime.date.fromisoformat(d0), datetime.date.fromisoformat(d1)
    except ValueError:
        return 0
    return max(1, int(round((b - a).days / 30.44)))


def _s1213_logs(db, aid):
    try:
        return db.execute("SELECT * FROM service_logs WHERE asset_id=? ORDER BY log_date DESC, id DESC", (aid,)).fetchall()
    except sqlite3.Error:
        return []


def _s1213_log_due(logs):
    """(log row, due) of the newest log that names a next due date; (None, '') when none does."""
    for s in logs:
        d = _s1213_iso(s["next_due"])
        if d:
            return s, d
    return None, ""


def _s1213_log_what(s):
    w = (s["work"] or "").strip() or "Service"
    k = (s["svc_type"] or "").strip() if "svc_type" in s.keys() else ""
    p = (s["part_replaced"] or "").strip() if "part_replaced" in s.keys() else ""
    return w + ((" — " + k.lower()) if k and k.lower() not in w.lower() else "") + ((" · part: " + p.lower()) if p else "")


def _s1213_group(db, aid):
    try:
        v = db.execute("SELECT for_whom FROM rm_vehicle WHERE asset_id=? AND active=1", (aid,)).fetchone()
    except sqlite3.Error:
        v = None
    return "Vehicle" if v is not None else "Clinic"


def sync_logs(db):
    """A machine's newest service log naming a next due date (on or after 01-12-2026) = ONE open item on the Renewals list, source
    'rm_log'. A newer log moves it (renewals_one.renew_item); a person's Done on the Renewals page is followed; no log naming a date
    any more -> the item it made closed. Idempotent; no commit (the caller's). Returns the number of items made, moved or closed."""
    ro = _ro()
    if ro is None:
        return 0
    n = 0
    links = {r["asset_id"]: r for r in db.execute("SELECT * FROM rm_logrenewal WHERE voided_at=''").fetchall()}
    aids = {r[0] for r in db.execute("SELECT DISTINCT asset_id FROM service_logs WHERE COALESCE(next_due,'')<>''")} | set(links)
    for aid in sorted(aids):
        a = db.execute("SELECT id, name FROM assets WHERE id=?", (aid,)).fetchone()
        s, due = _s1213_log_due(_s1213_logs(db, aid)) if a is not None else (None, "")
        l = links.get(aid)
        it = _open_item(db, l["item_id"]) if l is not None else None
        if s is None or due < S1213_FROM:                            # nothing wanted: the item this made is closed
            if it is not None and (it["source"] or "") == "rm_log":
                _close_item(ro, db, it, "machine %s: no service log names a next due date" % aid)
                n += 1
            if l is not None:
                db.execute("UPDATE rm_logrenewal SET voided_at=? WHERE id=?", (_now(), l["id"]))
            continue
        every = _s1213_months(s["log_date"], due)
        what = "%s — %s" % (a["name"], _s1213_log_what(s))
        try:
            what_m = ro.mask(what)[:ro.WHAT_MAX]
        except Exception:                                            # noqa: BLE001
            what_m = what[:120]
        grp = _s1213_group(db, aid)
        if l is not None and it is not None:
            if it["id"] != l["item_id"]:                             # a person's Done on the Renewals page: follow it
                db.execute("UPDATE rm_logrenewal SET item_id=? WHERE id=?", (it["id"], l["id"]))
            if l["log_id"] == s["id"]:
                if (it["source"] or "") == "rm_log" and (it["expires_on"], it["what"]) != (due, what_m):
                    db.execute("UPDATE renewal_item SET expires_on=?, what=?, every_months=? WHERE id=? AND closed=0", (due, what_m, every, it["id"]))
                    _audit(db, None, "logrenewal_changed", {"item": it["id"], "asset": aid, "log": s["id"], "expires_on": due})
                    n += 1
                continue
            if due >= ro.today().isoformat() and due > (it["expires_on"] or ""):   # a newer log: the item moves on
                nid = ro.renew_item(db, it["id"], due, who="Service log", source="rm_log", renewed_on=s["log_date"])
                db.execute("UPDATE renewal_item SET what=?, every_months=? WHERE id=?", (what_m, every, nid))
                db.execute("UPDATE rm_logrenewal SET log_id=?, item_id=? WHERE id=?", (s["id"], nid, l["id"]))
                _audit(db, None, "logrenewal_renewed", {"item": nid, "asset": aid, "log": s["id"], "expires_on": due})
                n += 1
                continue
            if (it["source"] or "") == "rm_log":
                _close_item(ro, db, it, "machine %s: a newer service log" % aid)
        if l is not None:
            db.execute("UPDATE rm_logrenewal SET voided_at=? WHERE id=?", (_now(), l["id"]))
        nid = ro.add_item(db, what, grp, due, every_months=every, note="Service log · %s" % a["name"], source="rm_log", who="Service log")
        db.execute("INSERT INTO rm_logrenewal(asset_id, log_id, item_id, made_at) VALUES(?,?,?,?)", (aid, s["id"], nid, _now()))
        _audit(db, None, "logrenewal_added", {"item": nid, "asset": aid, "log": s["id"], "expires_on": due, "grp": grp})
        n += 1
    return n


def sync_safe(db):
    """S1068's job sync, then the service logs' (S1213) in its own savepoint: a failure undoes only its own writes."""
    n = _sync_safe_pre1213(db)
    try:
        db.execute("SAVEPOINT rm_s1213")
    except sqlite3.Error:
        return n
    try:
        k = sync_logs(db)
        db.execute("RELEASE SAVEPOINT rm_s1213")
        return n + k
    except Exception as ex:                                          # noqa: BLE001
        try:
            db.execute("ROLLBACK TO SAVEPOINT rm_s1213")
            db.execute("RELEASE SAVEPOINT rm_s1213")
        except sqlite3.Error:
            pass
        print("S1213 renewals sync: %s" % ex, file=sys.stderr)
        return n


def s1213_model(db, a, owner):
    """The block's facts for machine a: every entry (R&M jobs + service logs) newest first, the next due, the last entry, open jobs."""
    jl = [x for x in jobs(db, owner) if x["j"]["asset_id"] == a["id"] and (x["j"]["asset_created_at"] or "") == (a["created_at"] or "")]
    ups = {u["j"]["id"]: u for u in upkeep(db, owner, jl)}
    rows, dues = [], []
    for x in jl:
        j = x["j"]
        u = ups.get(j["id"])
        on = renewal_of(db, j["id"]) is not None if u else False
        rows.append({"day": j["work_date"] or (j["made_at"] or "")[:10], "k": (0, j["id"]), "what": x["title"],
                     "href": url_for("s1059_job", jid=j["id"]), "stamps": [b["stamp_no"] or ("#%d" % b["id"]) for _l, b in x["papers"]],
                     "who": x["person"]["name"] if x["person"] else "", "amount": x["spend"], "paid": "Paid" if x["paid"] else "Unpaid",
                     "due": u["due"] if u else "", "every": int(j["repeat_months"] or 0) if u else 0, "src": "R&M job", "open": not x["paid"]})
        if u:
            dues.append((u["due"], x["title"], int(j["repeat_months"] or 0), on))
    logs = _s1213_logs(db, a["id"])
    s0, d0 = _s1213_log_due(logs)
    if s0 is not None:
        l = db.execute("SELECT item_id FROM rm_logrenewal WHERE asset_id=? AND log_id=? AND voided_at=''", (a["id"], s0["id"])).fetchone()
        on = l is not None and _open_item(db, l[0]) is not None
        dues.append((d0, _s1213_log_what(s0), _s1213_months(s0["log_date"], d0), on))
    for s in logs:
        mine = s0 is not None and s["id"] == s0["id"]
        rows.append({"day": s["log_date"] or "", "k": (1, s["id"]), "what": _s1213_log_what(s), "href": "", "stamps": [],
                     "who": s["done_by"] or "", "amount": float(s["cost"]) if s["cost"] is not None else None, "paid": "—",
                     "due": d0 if mine else "", "every": _s1213_months(s["log_date"], d0) if mine else 0,
                     "src": "service log", "open": False})
    rows.sort(key=lambda r: (r["day"], r["k"]), reverse=True)
    t = _today()
    fy = datetime.date(t.year if t.month >= 4 else t.year - 1, 4, 1).isoformat()
    nxt = min(dues, key=lambda d: d[0]) if dues else None
    days = (datetime.date.fromisoformat(nxt[0]) - t).days if nxt else None
    return {"rows": rows, "next": nxt, "days": days, "state": ("" if days is None else ("red" if days < 0 else ("amber" if days <= 30 else ""))),
            "last": rows[0] if rows else None, "open_n": len([r for r in rows if r["open"]]),
            "year": sum(r["amount"] or 0 for r in rows if r["day"] >= fy), "year_n": len([r for r in rows if r["day"] >= fy]),
            "all_href": url_for("s1059_rm", machine=a["id"]), "new_href": url_for("s1059_job_new", machine=a["id"])}


S1213_TPL = """<section id=s1213top style="background:#fff;border:2px solid #1f3864;border-radius:10px;padding:14px 16px;margin:0 0 16px">
<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:8px"><h3 style="margin:0;font-size:18px;color:#1f3864">Repairs &amp; upkeep</h3>
<div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center"><a class="btn small" href="{{m.new_href}}" style="background:#1f3864;color:#fff">+ Repair / service</a><a href="{{m.all_href}}" style="font-size:14px">All repairs of this {{noun}} ›</a></div></div>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;margin:12px 0">
<div style="border-radius:8px;padding:9px 12px;background:{{'#FDE8E1' if m.state=='red' else ('#FFF4E5' if m.state=='amber' else '#F1F3F6')}}"><div style="font-size:13px">Next due</div>
{% if m.next %}<div style="font-size:19px;font-weight:700">{{dmy(m.next[0])}}</div><div style="font-size:13px">{{m.next[1]}}{% if m.next[2] %} · every {{m.next[2]}} month{{'' if m.next[2]==1 else 's'}}{% endif %} · {% if m.days < 0 %}{{-m.days}} day{{'' if m.days==-1 else 's'}} ago{% else %}{{m.days}} day{{'' if m.days==1 else 's'}}{% endif %}{% if m.next[3] %} · on Renewals{% endif %}</div>
{% else %}<div style="font-size:19px;font-weight:700">—</div><div style="font-size:13px">No repeat set</div>{% endif %}</div>
<div style="border-radius:8px;padding:9px 12px;background:#F1F3F6"><div style="font-size:13px">Last repair / service</div>
{% if m.last %}<div style="font-size:19px;font-weight:700">{{dmy(m.last.day) or '—'}}</div><div style="font-size:13px">{{m.last.what}}{% if m.last.who %} · {{m.last.who}}{% endif %}{% if m.last.amount is not none %} · {{rs(m.last.amount)}}{% endif %}</div>
{% else %}<div style="font-size:19px;font-weight:700">—</div><div style="font-size:13px">None recorded</div>{% endif %}</div>
<div style="border-radius:8px;padding:9px 12px;background:#F1F3F6"><div style="font-size:13px">Open jobs</div><div style="font-size:19px;font-weight:700">{{m.open_n}}</div>
<div style="font-size:13px">This year {{rs(m.year)}} · {{m.year_n}} entr{{'y' if m.year_n==1 else 'ies'}}</div></div></div>
<div class=scroll><table style="width:100%;border-collapse:collapse;font-size:14px"><tr><th style="text-align:left">Date</th><th style="text-align:left">What</th><th style="text-align:left">Who</th><th style="text-align:left">Amount</th><th style="text-align:left">Paid</th><th style="text-align:left">Next due</th></tr>
{% for r in m.rows[:8] %}<tr><td>{{dmy(r.day) or '—'}}</td><td>{% if r.href %}<a href="{{r.href}}">{{r.what}}</a>{% else %}{{r.what}}{% endif %}{% for st in r.stamps %} · {{st}}{% endfor %}<div style="font-size:12px;color:#5A5A55">{{r.src}}</div></td>
<td>{{r.who or '—'}}</td><td>{{rs(r.amount) if r.amount is not none else '—'}}</td><td>{{r.paid}}</td><td>{% if r.due %}<b>{{dmy(r.due)}}</b>{% if r.every %} · every {{r.every}} month{{'' if r.every==1 else 's'}}{% endif %}{% else %}—{% endif %}</td></tr>
{% else %}<tr><td colspan=6 class=muted>No repair or service recorded yet.</td></tr>{% endfor %}</table></div>
{% if m.rows|length > 8 %}<p style="font-size:13px;margin:6px 0 0"><a href="{{m.all_href}}">{{m.rows|length - 8}} older ›</a></p>{% endif %}</section>"""


def s1213_top(a, noun="machine"):
    """The block for machine a ('' for anyone who may not see R&M, or on any fault -- the page as before)."""
    try:
        db = AR.get_db()
        if a is None or not may_see(db):
            return Markup("")
        return Markup(render_template_string(S1213_TPL, m=s1213_model(db, a, _owner()), noun=noun, rs=rs, dmy=dmy))
    except Exception as ex:                                          # noqa: BLE001
        print("S1213 block: %s" % ex, file=sys.stderr)
        return Markup("")


def s1213_vtop(v):
    try:
        return s1213_top(vmachine(AR.get_db(), v), "vehicle")
    except Exception as ex:                                          # noqa: BLE001
        print("S1213 vehicle block: %s" % ex, file=sys.stderr)
        return Markup("")


# the vehicle page: the block under the title, the old bottom section out (two counted anchors; either absent -> the page as before)
S1213_V_PLACED = True                                              # S789 fold: the template below/above carries it
# the machine page's R&M fold: only Fuel stays (the block at the top replaces 'Service & repairs')
S1213_F_PLACED = True                                              # S789 fold: the template below/above carries it


def _vctx():
    c = _vctx_pre1213()
    c["s1213_vtop"] = s1213_vtop
    return c


def vsummary(db, v, ym, owner):
    """S1120's summary, with the machine's service-log rows counted: last service, next due, this month's and this year's spend."""
    s = _vsummary_pre1213(db, v, ym, owner)
    a = s.get("machine")
    if a is None:
        return s
    logs = _s1213_logs(db, a["id"])
    if not logs:
        return s
    start, end = _ym_bounds(ym)
    t = _today()
    fy = datetime.date(t.year if t.month >= 4 else t.year - 1, 4, 1).isoformat()
    cost = lambda r: float(r["cost"]) if r["cost"] is not None else 0.0                # noqa: E731
    s["month_jobs"] = s["month_jobs"] + sum(cost(r) for r in logs if start <= (r["log_date"] or "") < end)
    s["year_jobs"] = s["year_jobs"] + sum(cost(r) for r in logs if (r["log_date"] or "") >= fy)
    s["last_service"] = max([s["last_service"] or ""] + [r["log_date"] or "" for r in logs])
    s0, d0 = _s1213_log_due(logs)
    if s0 is not None and (s["up"] is None or d0 < s["up"]["due"]):
        s["up"] = {"due": d0, "title": _s1213_log_what(s0)}
    return s


def machine_folds(a):
    """S1072's folds without 'Service & repairs' (the block at the top shows it); the genset's Fuel stays."""
    if not S1213_F_PLACED:
        return _machine_folds_pre1213(a)
    db = AR.get_db()
    if not may_see(db):
        return ""
    g0 = genset(db)
    if not fuel_rows(db, a["id"]) and not (g0 is not None and g0["id"] == a["id"]):
        return ""
    return _machine_folds_pre1213(a)


def _job_form_defaults(db, owner):
    """S1059's defaults, plus ?machine=<id> from a machine's or a vehicle's block: that machine chosen, trade Machines & equipment."""
    d, again, paper = _job_form_defaults_pre1213(db, owner)
    mid = _int(request.args.get("machine") or "", 1)
    if mid and not again and not d.get("asset_id") and any(x == mid for x, _n in machines(db, owner)):
        d["asset_id"] = mid
        d["trade"] = d["trade"] or "machine"
    return d, again, paper


def _s1213_sections(orig):
    def sections(a):
        top, folds = orig(a)
        return Markup(s1213_top(a)) + top, folds
    sections.s1213 = True
    return sections


def _s1213_after(resp):
    """After the machine page's own Service-log save (or a machine deleted): the Renewals list brought level, in its own connection."""
    try:
        if request.endpoint in ("service_add", "asset_delete", "s890_renewed", "s1130_done", "s890_mail") and request.method == "POST" \
                and resp.status_code < 400:                          # S1672: a renewal saved on the Renewals page -- R&M follows at once
            c = sqlite3.connect(AR.DB_PATH, timeout=5)
            c.row_factory = sqlite3.Row
            try:
                if sync_safe(c):
                    c.commit()
                    _state(c)
            finally:
                c.close()
    except Exception as ex:                                          # noqa: BLE001
        print("S1213 after save: %s" % ex, file=sys.stderr)
    return resp


# ==================================================================================================== S1213 end


# ====================================================================================================== S1220_RM_QUICK_LOG
# Part 1 of the R&M quick log -- the owner's 'Looks right' 22:41 IST 11-Dec-2026 on mock-up v3 (FINAL, D1364):
# https://claude.ai/artifact/Tu2kt6KQKyGKAzZFkLEKgR, board 1 'Log a service'. His words 21:13-22:18 11-Dec: printers' refill / drum /
# cartridge and every machine's service, mostly with NO paper -- the technician is paid and noted; no repeat reminder; later, when it
# was done on a machine and by whom (name + mobile). ONE phone screen for him and Shavez, in English:
#   pick the machine (recent 3 . seven groups . the group's list) -> tick what was done (several) -> done by (a saved name, or
#   + New person: name + mobile) -> parts Rs . service Rs -> Cash / UPI -> a slip scanned or uploaded (optional) ->
#   'Today . paid by <the machine's place> . change' -> Save -- Rs <total>.
# The record is an ordinary rm_job (A-D275: no second table for the same fact): title / what = the works, trade from the group, the
# machine, for whom = the payer (Sanjeevni added as 'sanj', D1363's places), final = parts + service, paid cash / bank on the day.
# New columns only (works, parts_rs, service_rs, slip_file, quick). A new person = rm_person + rm_contact (the phone in the database
# only -- F-185). Shavez: installed OFF -- the switch rm.quick_on (absent = OFF), its button on the screen for the owner. Reception never.
# Re-bound at load (F-2038): ensure, _ctx, _hist_text, _place_paper, desk_for_whom, menu_items, init; MAIN_TPL gains '+ Log a service'
# and JOB_TPL the quick log's line, each on one counted anchor (absent -> that page as before). Nothing above this line changes.
K12 = "S1220"
QUICK_SWITCH = "rm.quick_on"
QUICK_OFF = "Log a service opens for you when Dr Manoj switches it on."
S1220_COLS = (("works", "TEXT NOT NULL DEFAULT ''"), ("parts_rs", "REAL"), ("service_rs", "REAL"),
              ("slip_file", "TEXT NOT NULL DEFAULT ''"), ("quick", "INTEGER NOT NULL DEFAULT 0"))
FW_WORD["sanj"] = "Sanjeevni"                                         # a job paid by Sanjeevni (D1363); the desk never offers it
S1220_FWS = tuple(FOR_WHOM) + (("sanj", "Sanjeevni"),)
PAYERS = (("clinic", "Clinic"), ("nk", "NK Pathology"), ("sanj", "Sanjeevni"), ("mk", "Dr MK"))
PAYER_WORD = dict(PAYERS)
QGROUPS = (
    ("printers", "Printer / computer", ("Refill", "Drum", "Cartridge", "Service", "Other")),
    ("vehicles", "Vehicle", ("Service", "Oil", "Tyre", "Battery", "Puncture", "Other")),
    ("power", "Genset / UPS / inverter", ("Service", "Oil", "Filter", "Battery", "Other")),
    ("lab", "Lab machine", ("Repair", "Part replaced", "Service", "Other")),
    ("clinic", "Clinic machine", ("Repair", "Part replaced", "Service", "Other")),
    ("ac", "AC / appliance", ("Gas", "Service", "Cleaning", "Other")),
    ("building", "Building / wiring", ("Electrical", "Plumbing", "Civil", "Other")),
)
QG_WORKS = {k: w for k, _l, w in QGROUPS}
QG_TRADE = {"printers": "machine", "vehicles": "machine", "power": "machine", "lab": "machine", "clinic": "machine", "ac": "ac"}
BUILD_TRADE = {"Electrical": "electrical", "Plumbing": "plumbing", "Civil": "civil"}
BUILDING_PLACES = (("clinic", "Clinic building"), ("nk", "NK Pathology building"), ("sanj", "Sanjeevni shop"), ("mk", "Home"))
ENT_FW = {"Dr Manoj Clinic": "clinic", "NK Pathology": "nk", "Sanjeevni Medicos": "sanj", "Sanjeevni": "sanj", "Personal": "mk"}
FW_PLACE = {"clinic": "Clinic", "nk": "NK Pathology", "sanj": "Sanjeevni", "mk": "Home"}
QSLIP_DIR = "rm_quick"
QDAYS_BACK = 400
_PW_RE = re.compile(r"(?i)(genset|generator|\bdg\b|\bups\b|inverter|batter|stabili)")
_PR_RE = re.compile(r"(?i)(printer|laserjet|laser jet|epson|canon|brother|scanner|computer|laptop|desktop|\bpc\b|monitor|\bcpu\b)")


def quick_on(db):
    return (_setting(db, QUICK_SWITCH, "off") or "").strip().lower() == "on"


def may_quick(db, role=None):
    """The owner always; a manager (Shavez) only while rm.quick_on is ON; anyone else never."""
    role = _role() if role is None else role
    return role == "owner" or (role == "manager" and quick_on(db))


def _jcol(j, k, default=None):
    try:
        return j[k] if k in j.keys() else default
    except Exception:                                                # noqa: BLE001
        return default


def qmask(d):
    d = re.sub(r"\D", "", str(d or ""))
    if not d:
        return ""
    if len(d) == 10:
        return d[:2] + "•••• " + d[-4:]
    return "•••• " + d[-4:]


# S789 fold: the first qgroup(), bound once under the name the layer after it calls
def _qgroup_pre1222(a, vehicle_ids):
    """The machine's group on the screen: the register's category first, a few names (genset, UPS, printer...) to help."""
    cat = (_jcol(a, "category", "") or "").strip()
    nm = _jcol(a, "name", "") or ""
    if a["id"] in vehicle_ids or cat == "Vehicle":
        return "vehicles"
    if _PW_RE.search(nm) or cat.startswith("Electrical"):
        return "power"
    if _PR_RE.search(nm) or cat == "IT / Electronics":
        return "printers"
    if cat == "Lab Equipment":
        return "lab"
    if cat == "Dr MK Clinic Equipment":
        return "clinic"
    if cat == "Appliance":
        return "ac"
    return "building"


# S789 fold: the first quick_items(), bound once under the name the layer after it calls
def _quick_items_pre1222(db, owner):
    """Everything the screen offers: each machine this person may see (machines(), the app's own rule) with its group and payer, and
    the four building places (Home for the owner only). Key 'a<id>' for a machine, 'p<fw>' for a place."""
    vis = machines(db, owner)
    ids = [i for i, _n in vis]
    rows = {}
    for i in range(0, len(ids), 400):
        part = ids[i:i + 400]
        for a in db.execute("SELECT * FROM assets WHERE id IN (%s)" % ",".join("?" * len(part)), part):
            rows[a["id"]] = a
    vfw = {}
    try:
        for r in db.execute("SELECT asset_id, for_whom FROM rm_vehicle WHERE active=1 AND asset_id IS NOT NULL"):
            vfw[r[0]] = r[1] or ""
    except sqlite3.Error:
        pass
    ents = {}
    try:
        for r in db.execute("SELECT id, name FROM entities"):
            ents[r[0]] = r[1] or ""
    except sqlite3.Error:
        pass
    out = []
    for aid, name in vis:
        a = rows.get(aid)
        if a is None:
            continue
        grp = qgroup(a, set(vfw))
        if vfw.get(aid) in FW_PLACE:
            fw = vfw[aid]
        else:
            fw = ENT_FW.get(ents.get(_jcol(a, "entity_id"), ""), "clinic")
        out.append({"k": "a%d" % aid, "id": aid, "name": name, "g": grp, "fw": fw, "where": PAYER_WORD[fw],
                    "place": "Vehicle" if grp == "vehicles" else FW_PLACE[fw]})
    for fw, nm in BUILDING_PLACES:
        if fw == "mk" and not owner:
            continue
        out.append({"k": "p" + fw, "id": None, "name": nm, "g": "building", "fw": fw, "where": PAYER_WORD[fw], "place": FW_PLACE[fw]})
    return out


def quick_people(db):
    """Saved technicians: those who worked lately first, then the rest by name; each with a masked mobile."""
    ppl = {p["id"]: p for p in people(db)}
    seen = []
    for r in db.execute("SELECT person_id FROM rm_job WHERE voided_at='' AND person_id IS NOT NULL ORDER BY made_at DESC, id DESC LIMIT 300"):
        if r[0] in ppl and r[0] not in seen:
            seen.append(r[0])
    order = seen + [pid for pid in sorted(ppl, key=lambda i: (ppl[i]["name"] or "").lower()) if pid not in seen]
    out = []
    for pid in order:
        ph = next((c["phone"] for c in contacts(db, pid) if c["phone"]), "")
        out.append({"id": pid, "name": ppl[pid]["name"], "mob": qmask(ph)})
    return out


def quick_recent(db, keys):
    rec = []
    for r in db.execute("SELECT asset_id FROM rm_job WHERE voided_at='' AND asset_id IS NOT NULL ORDER BY made_at DESC, id DESC LIMIT 100"):
        k = "a%d" % r[0]
        if k in keys and k not in rec:
            rec.append(k)
            if len(rec) == 3:
                break
    return rec


def _q_read_slip(f):
    """A slip chosen on the form: checked before anything is written; (ext, bytes) or None."""
    import os as _os
    if f is None or not (f.filename or "").strip():
        return None
    ext = _os.path.splitext(f.filename.lower())[1]
    if ext not in SLIP_EXT:
        raise Refused("The slip must be a photo (jpg, png, webp, heic) or a PDF.")
    data = f.read(SLIP_MAX + 1)
    if not data:
        return None
    if len(data) > SLIP_MAX:
        raise Refused("The slip is larger than 12 MB.")
    return ext, data


def _q_keep_slip(slip):
    import os as _os
    import uuid as _uuid
    ext, data = slip
    _os.makedirs(_os.path.join(AR.UPLOAD_DIR, QSLIP_DIR), exist_ok=True)
    name = "%s/%s%s" % (QSLIP_DIR, _uuid.uuid4().hex, ext)
    with open(_os.path.join(AR.UPLOAD_DIR, name), "wb") as fh:
        fh.write(data)
    return name


# S789 fold: the first quick_save(), bound once under the name the layer after it calls
def _quick_save_pre1223(db, owner, form, files):
    """One service from the screen -> one rm_job (no paper). Everything checked before the first write; Refused on any gap."""
    items = {i["k"]: i for i in quick_items(db, owner)}
    it = items.get(str(form.get("item") or ""))
    if it is None:
        raise Refused("Pick the machine.")
    allowed = QG_WORKS[it["g"]]
    works = [w for w in allowed if w in form.getlist("work")]
    if not works:
        raise Refused("Tick what was done.")
    other = _txt(form.get("other"), 120)
    if "Other" in works and not other:
        raise Refused("Other — type in a few words what was done.")
    label = [other if w == "Other" else w for w in works]
    parts, service = _amount(form.get("parts")), _amount(form.get("service"))
    if parts is None and service is None:
        raise Refused("Type the parts or the service amount (0 if nothing was paid).")
    total = round((parts or 0.0) + (service or 0.0), 2)
    mode = str(form.get("mode") or "").strip()
    if mode not in ("cash", "upi"):
        raise Refused("Cash or UPI?")
    fw = str(form.get("fw") or "").strip()
    if fw not in PAYER_WORD:
        raise Refused("Paid by: Clinic, NK Pathology, Sanjeevni or Dr MK.")
    day = iso(form.get("day")) if str(form.get("day") or "").strip() else _today().isoformat()
    t = _today()
    if day > t.isoformat() or day < (t - datetime.timedelta(days=QDAYS_BACK)).isoformat():
        raise Refused("The date can be today or up to a year back.")
    slip = _q_read_slip(files.get("slip") if files is not None else None)
    if it["g"] == "building":
        tr = {BUILD_TRADE[w] for w in works if w in BUILD_TRADE}
        trade = tr.pop() if len(tr) == 1 and all(w in BUILD_TRADE for w in works) else "misc"
    else:
        trade = QG_TRADE[it["g"]]
    who = str(form.get("who") or "").strip()
    new_person = who == "new"
    if new_person:
        name = _txt(form.get("new_name"), 80)
        if not name:
            raise Refused("Type the name of the person who did it.")
        if not str(form.get("new_mobile") or "").strip():
            raise Refused("Type %s's mobile number." % name)
        ph = phone(form.get("new_mobile"))
    else:
        pid = _int(who, 1)
        p = person(db, pid) if pid else None
        if p is None or not p["active"]:
            raise Refused("Pick who did it — or + New person.")
        ph = phone(form.get("mobile")) if str(form.get("mobile") or "").strip() else ""
    # ---- every check passed: the writes
    if new_person:
        pid = person_by_name(db, name) or add_person(db, name, [trade] if trade in TRADE_WORD else [])
    if ph and ph not in {c["phone"] for c in contacts(db, pid)}:
        n = db.execute("SELECT COUNT(*) FROM rm_contact WHERE person_id=?", (pid,)).fetchone()[0]
        db.execute("INSERT INTO rm_contact(person_id, name, role, phone, sort, added_by, added_at) VALUES(?,?,?,?,?,?,?)",
                   (pid, "", "", ph, n, _who() or "system", _now()))
        _audit(db, None, "contact_added", {"person": pid, "from": "quick log"})
    f = {"title": " + ".join(label), "trade": trade, "place": it["place"], "what": ", ".join(label), "work_date": day,
         "person": str(pid), "machine": str(it["id"] or ""), "for_whom": fw, "final": str(total),
         "paid": "cash" if mode == "cash" else "bank", "paid_on": day}
    fields = _clean(db, f, owner)
    fields.update(works=", ".join(works), parts_rs=parts, service_rs=service, quick=1)
    jid = make_job(db, fields, owner)
    if slip is not None:
        db.execute("UPDATE rm_job SET slip_file=? WHERE id=?", (_q_keep_slip(slip), jid))
    _audit(db, jid, "quick_logged", {"works": label, "parts": parts, "service": service, "mode": mode, "slip": slip is not None})
    return jid


def quick_line(db, jid):
    """The green line after a save: 'RM-0012 · Refill + Drum · HP LaserJet — Reception · Rs 600 · paid by Clinic, cash'."""
    j = db.execute("SELECT * FROM rm_job WHERE id=? AND voided_at=''", (jid,)).fetchone()
    if j is None or not (_owner() or (j["made_by"] or "") == (_who() or "?")):
        return None
    a = machine(db, j["asset_id"], j["asset_created_at"])
    return {"no": job_no(jid), "what": j["title"], "where": a["name"] if a is not None else (j["place"] or ""),
            "rs": rs(spend(j, None)), "fw": PAYER_WORD.get(j["for_whom"], j["for_whom"]),
            "mode": "cash" if j["paid_mode"] == "cash" else "UPI", "slip": bool(_jcol(j, "slip_file", "")),
            "scan": url_for("s1220_scan", jid=jid) if not _jcol(j, "slip_file", "") else ""}


# S789 fold: QUICK_TPL's final text written once (its later edits folded in).
QUICK_TPL = """<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Log a service</title>
<style>body{font-family:Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#F7F7F5;color:#1C1C1C}
.hd{background:#0B5F5F;color:#fff;padding:14px 18px;display:flex;justify-content:space-between;align-items:center;gap:10px}.hd h1{margin:0;font-size:18px}
.hb{background:transparent;border:1px solid #fff;color:#fff;border-radius:8px;padding:6px 10px;font:inherit;font-size:13px;min-height:36px}
.w{max-width:440px;margin:0 auto;padding:16px 18px;display:flex;flex-direction:column;gap:14px}.sub{font-size:13px;color:#5A5A5A}.lbl{font-size:14px;font-weight:600}
.chips{display:flex;flex-wrap:wrap;gap:8px}.chip{border-radius:999px;padding:10px 14px;font:inherit;font-size:14px;min-height:44px;cursor:pointer;background:#fff;color:#1C1C1C;border:1px solid #C9CFCF}
.chip.on{background:#0B5F5F;color:#fff;border-color:#0B5F5F;font-weight:600}.tiles{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.tile{border-radius:12px;padding:12px 10px;font:inherit;font-size:14px;font-weight:600;min-height:52px;cursor:pointer;text-align:left;background:#fff;color:#1C1C1C;border:1px solid #C9CFCF}
.tile.on{background:#0B5F5F;color:#fff;border-color:#0B5F5F}.list{display:flex;flex-direction:column;background:#fff;border:1px solid #DDE2E2;border-radius:12px}
.li{display:flex;justify-content:space-between;align-items:center;padding:13px 14px;border:0;border-bottom:1px solid #EEF1F1;background:transparent;color:#1C1C1C;font:inherit;font-size:15px;min-height:46px;text-align:left;cursor:pointer}
.li span:last-child{color:#5A5A5A;font-size:12px;margin-left:8px}.two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
input,select{font:inherit;font-size:16px;background:#fff;border:1px solid #C9CFCF;border-radius:10px;padding:11px;min-width:0;box-sizing:border-box;width:100%}
label.f{display:flex;flex-direction:column;gap:6px;font-size:14px;font-weight:600}.dash{display:flex;align-items:center;justify-content:center;background:#fff;border:1px dashed #0B5F5F;color:#0B5F5F;border-radius:10px;min-height:48px;font:inherit;font-size:14px;font-weight:600;cursor:pointer}
.dash.on{background:#E6F2EE;border-style:solid}.big{background:#0B5F5F;color:#fff;border:0;border-radius:12px;padding:15px;font:inherit;font-size:17px;font-weight:700;min-height:52px;cursor:pointer}
.note{border-radius:8px;padding:10px 12px;font-size:15px}.ok{background:#E6F2EE;color:#0E5A45}.bad{background:#FDE8E1;color:#8F2D0E}.off{background:#FFF4E5;color:#8a4b00;font-size:13px}
a{color:#0B5F5F}[hidden]{display:none!important}</style></head>
<body><div class=hd><button type=button id=bk class=hb>‹ Back</button><h1 id=ttl style="flex:1">Log a service — which machine?</h1><button type=button id=chg class=hb hidden>Change</button></div>
<div class=w>
{% if owner %}<div class="note off" style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap"><span>Shavez: <b>{{'ON — he can log services' if on else 'OFF — he cannot open this yet'}}</b></span>
<form method=post action="{{url_for('s1220_switch')}}" style="margin:0"><input type=hidden name=on value="{{'0' if on else '1'}}"><button class=chip style="min-height:36px;padding:6px 12px">{{'Switch off' if on else 'Switch on'}}</button></form></div>{% endif %}
{% if saved %}<div class="note ok"><b>Saved — {{saved.no}}</b> · {{saved.what}} · {{saved.where}} · {{saved.rs}} · paid by {{saved.fw}}, {{saved.mode}}{% if saved.slip %} · slip kept{% elif saved.scan %} · <a href="{{saved.scan}}">scan the slip ›</a>{% endif %}</div>{% endif %}
{% if err %}<div class="note bad">{{err}}</div>{% endif %}
<div id=pick>
<div id=recentbox><div class=lbl style="margin-bottom:8px">Recent</div><div id=recent class=chips></div></div>
<div id=groups class=tiles style="margin-top:14px"></div>
<div id=items class=list style="margin-top:14px"></div>
</div>
<form id=form method=post enctype=multipart/form-data hidden style="display:flex;flex-direction:column;gap:18px">
<input type=hidden name=item id=f_item><input type=hidden name=who id=f_who><input type=hidden name=mode id=f_mode><input type=hidden name=fw id=f_fw><input type=hidden name=go id=f_go value=save>{% if request.form.get('back') == 'rm' %}<input type=hidden name=back value=rm>{% endif %}
<div><div class=lbl style="margin-bottom:8px">What was done? <span class=sub style="font-weight:400">(tick all that apply)</span></div><div id=works class=chips></div>
<input name=other id=other placeholder="Other — what was done" maxlength=120 hidden style="margin-top:8px"><div id=batbox hidden style="margin-top:10px;background:#E6F2EE;border-radius:10px;padding:10px;display:flex;flex-direction:column;gap:8px"><label style="display:flex;gap:8px;align-items:center;font-size:14px;font-weight:600"><input type=checkbox name=newbat value=1 id=newbat checked style="width:auto">New battery fitted — record it on the Batteries page</label><div class=sub id=batw></div><div class=two><input name=bat_brand id=bat_brand placeholder="Battery make / model" maxlength=80><input name=bat_wm id=bat_wm placeholder="Warranty (months)" inputmode=numeric></div><div class=sub>Its price is the Parts Rs below; the old battery goes to its history.</div></div></div>
<div><div class=lbl style="margin-bottom:8px">Done by</div><div id=people class=chips></div>
<select id=more hidden style="margin-top:8px"></select>
<div id=known class=sub style="margin-top:6px"></div>
<input name=mobile id=addmob placeholder="Mobile (none saved — add it)" inputmode=tel hidden style="margin-top:6px">
<div id=newp class=two hidden style="margin-top:8px"><input name=new_name id=new_name placeholder=Name maxlength=80><input name=new_mobile id=new_mobile placeholder=Mobile inputmode=tel></div></div>
<div class=two><label class=f>Parts Rs<input name=parts id=parts inputmode=decimal autocomplete=off></label><label class=f>Service Rs<input name=service id=service inputmode=decimal autocomplete=off></label></div>
<div id=modes class=chips style="flex-wrap:nowrap"></div>
<div class=two><button type=button id=scanb class=dash>Scan slip</button><label class=dash id=uplb>Upload scan<input type=file name=slip id=upl accept="image/*,application/pdf" hidden></label></div>
<div id=slipline class=sub hidden></div>
<div class=sub><span id=dayw></span> · paid by <b id=payw></b> · <a href="#" id=chgday>change</a></div>
<div id=daybox hidden style="display:flex;flex-direction:column;gap:10px"><label class=f>Date<input type=date name=day id=day max="{{today}}"></label><div id=payers class=chips></div></div>
<button class=big id=save>Save</button>
</form>
<p class=sub style="margin:0">{% if full %}<a href="{{full}}">Full R&amp;M page ›</a> · {% endif %}<a href="{{url_for('dashboard')}}">Scan app ›</a></p>
</div>
<noscript><p style="padding:16px">This screen needs JavaScript.</p></noscript>
<script>
var D = {{ data|tojson }};
(function(){
var $ = function(i){ return document.getElementById(i); };
var S = {g: D.groups[0][0], item: null, works: {}, who: null, mode: "cash", fw: null, day: D.today, scan: false};
var P = D.pre || {};
function el(tag, cls, txt){ var e = document.createElement(tag); if (cls) e.className = cls; if (txt !== undefined) e.textContent = txt; return e; }
function item(k){ for (var i = 0; i < D.items.length; i++) if (D.items[i].k === k) return D.items[i]; return null; }
function grp(k){ for (var i = 0; i < D.groups.length; i++) if (D.groups[i][0] === k) return D.groups[i]; return D.groups[0]; }
function person(id){ var a = D.people; for (var i = 0; i < a.length; i++) if (String(a[i].id) === String(id)) return a[i]; return null; }
function num(v){ v = String(v || "").replace(/[^0-9.]/g, ""); var x = parseFloat(v); return isNaN(x) ? 0 : x; }
function inr(x){ return "Rs " + Math.round(x).toString().replace(/\\B(?=(\\d{3})+(?!\\d))/g, ","); }
function dayword(d){ if (d === D.today) return "Today, " + D.today_word; var p = String(d).split("-"); return p.length === 3 ? p[2] + "-" + p[1] + "-" + p[0] : d; }
function pick(){
  $("ttl").textContent = "Log a service — which machine?"; $("chg").hidden = true; $("pick").hidden = false; $("form").hidden = true;
  var r = $("recent"); r.innerHTML = "";
  D.recent.forEach(function(k){ var it = item(k); if (!it) return; var b = el("button", "chip", it.name); b.type = "button"; b.onclick = function(){ openForm(k); }; r.appendChild(b); });
  $("recentbox").hidden = !D.recent.length;
  var g = $("groups"); g.innerHTML = "";
  D.groups.forEach(function(x){ var b = el("button", "tile" + (S.g === x[0] ? " on" : ""), x[1]); b.type = "button"; b.onclick = function(){ S.g = x[0]; pick(); }; g.appendChild(b); });
  var l = $("items"); l.innerHTML = ""; var n = 0;
  D.items.forEach(function(it){ if (it.g !== S.g) return; n++; var b = el("button", "li"); b.type = "button"; b.appendChild(el("span", "", it.name)); b.appendChild(el("span", "", it.where)); b.onclick = function(){ openForm(it.k); }; l.appendChild(b); });
  if (!n) l.appendChild(el("div", "li", "No machine in this group yet."));
}
function openForm(k){
  if ($("form").hidden && history.pushState) { try { history.pushState({f: 1}, ""); } catch (e) {} }
  var it = item(k); if (!it) return;
  if (S.item !== k) { S.works = {}; S.fw = it.fw; }
  S.item = k; S.g = it.g;
  $("ttl").textContent = it.name; $("chg").hidden = false; $("pick").hidden = true; $("form").hidden = false;
  $("f_item").value = k; drawForm(); window.scrollTo(0, 0);
}
function chip(txt, on, fn){ var b = el("button", "chip" + (on ? " on" : ""), (on ? "✓ " : "") + txt); b.type = "button"; b.onclick = fn; return b; }
function drawForm(){
  var it = item(S.item), w = $("works"); w.innerHTML = "";
  grp(it.g)[2].forEach(function(x){ w.appendChild(chip(x, !!S.works[x], function(){ S.works[x] = !S.works[x]; drawForm(); })); });
  $("other").hidden = !S.works["Other"];
  var bi = item(S.item); $("batbox").hidden = !(S.works["Battery"] && bi && bi.bp); if (bi && bi.bp) { $("batw").textContent = "On the Batteries page: " + bi.bpw; if (!$("bat_wm").value && bi.bpwm) $("bat_wm").value = bi.bpwm; }
  var pp = $("people"); pp.innerHTML = "";
  var top = D.people.slice(0, 8);
  if (S.who && S.who !== "new" && !top.some(function(p){ return String(p.id) === String(S.who); })) { var sp = person(S.who); if (sp) top = top.concat([sp]); }
  top.forEach(function(p){ var b = chip(p.name, String(S.who) === String(p.id), function(){ S.who = String(p.id); drawForm(); }); b.textContent = p.name; if (String(S.who) === String(p.id)) b.textContent = "✓ " + p.name; pp.appendChild(b); });
  pp.appendChild(chip("+ New person", S.who === "new", function(){ S.who = "new"; drawForm(); }));
  var mo = $("more");
  if (D.people.length > 8) { mo.hidden = false; mo.innerHTML = ""; var o0 = el("option", "", "Another saved name…"); o0.value = ""; mo.appendChild(o0);
    D.people.slice(8).forEach(function(p){ var o = el("option", "", p.name); o.value = p.id; mo.appendChild(o); }); mo.value = "";
    mo.onchange = function(){ if (mo.value) { S.who = mo.value; drawForm(); } }; } else mo.hidden = true;
  var kp = (S.who && S.who !== "new") ? person(S.who) : null;
  $("known").textContent = kp ? (kp.mob ? "Mobile " + kp.mob + " — already saved" : "") : "";
  $("addmob").hidden = !(kp && !kp.mob);
  $("newp").hidden = S.who !== "new";
  $("f_who").value = S.who || "";
  var m = $("modes"); m.innerHTML = "";
  [["cash", "Cash"], ["upi", "UPI"]].forEach(function(x){ var b = chip(x[1], S.mode === x[0], function(){ S.mode = x[0]; drawForm(); }); b.style.flex = "1"; b.textContent = x[1]; m.appendChild(b); });
  $("f_mode").value = S.mode;
  var py = $("payers"); py.innerHTML = "";
  D.payers.forEach(function(x){ var b = chip(x[1], S.fw === x[0], function(){ S.fw = x[0]; drawForm(); }); b.textContent = x[1]; if (S.fw === x[0]) b.textContent = "✓ " + x[1]; py.appendChild(b); });
  $("f_fw").value = S.fw; $("payw").textContent = D.payword[S.fw] || ""; $("dayw").textContent = dayword(S.day);
  $("scanb").className = "dash" + (S.scan ? " on" : ""); $("scanb").textContent = S.scan ? "✓ Scan after Save" : "Scan slip";
  var f = $("upl").files && $("upl").files[0];
  $("uplb").className = "dash" + (f ? " on" : ""); $("slipline").hidden = !f; $("slipline").textContent = f ? "Slip: " + f.name : "";
  $("f_go").value = (S.scan && !f) ? "scan" : "save";
  total();
}
function total(){ var t = num($("parts").value) + num($("service").value); $("save").textContent = "Save — " + inr(t); }
$("chg").onclick = function(){ pick(); };
$("chg").style.display = "none";
$("bk").onclick = function(){ if (!$("form").hidden) { if (history.state && history.state.f) history.back(); else pick(); } else location.href = D.home; };
window.addEventListener("popstate", function(){ if (!$("form").hidden) pick(); });
$("parts").oninput = total; $("service").oninput = total;
$("scanb").onclick = function(){ S.scan = !S.scan; if (S.scan && $("upl").value) $("upl").value = ""; drawForm(); };
$("upl").onchange = function(){ if ($("upl").files.length) S.scan = false; drawForm(); };
$("chgday").onclick = function(e){ e.preventDefault(); $("daybox").hidden = !$("daybox").hidden; };
$("day").value = S.day; $("day").onchange = function(){ S.day = $("day").value || D.today; drawForm(); };
$("form").onsubmit = function(){
  var b = $("save"); if (b.disabled) return false;
  var fm = $("form"), old = fm.querySelectorAll("input.wk"); for (var i = 0; i < old.length; i++) old[i].parentNode.removeChild(old[i]);
  grp(item(S.item).g)[2].forEach(function(x){ if (S.works[x]) { var h = document.createElement("input"); h.type = "hidden"; h.name = "work"; h.value = x; h.className = "wk"; fm.appendChild(h); } });
  $("f_who").value = S.who || ""; $("f_mode").value = S.mode; $("f_fw").value = S.fw;
  b.disabled = true; b.textContent = "Saving…"; return true; };
if (P.item && item(P.item)) {
  S.item = P.item; S.g = item(P.item).g; S.fw = P.fw || item(P.item).fw; S.mode = P.mode || "cash"; S.who = P.who || null; S.day = P.day || D.today; S.scan = P.go === "scan";
  (P.works || []).forEach(function(x){ S.works[x] = true; });
  $("other").value = P.other || ""; $("parts").value = P.parts || ""; $("service").value = P.service || ""; $("new_name").value = P.new_name || ""; $("new_mobile").value = P.new_mobile || "";
  $("addmob").value = P.mobile || ""; $("day").value = S.day; if (S.day !== D.today || S.fw !== item(P.item).fw) $("daybox").hidden = false;
  openForm(P.item);
} else pick();
})();
</script></body></html>"""


# S789 fold: the first _quick_page(), bound once under the name the layer after it calls
def _quick_page_pre1223(db, owner, saved=None, err="", pre=None):
    its = quick_items(db, owner)
    keys = {i["k"] for i in its}
    t = _today()
    data = {"groups": [[k, l, list(w)] for k, l, w in QGROUPS], "items": its, "recent": quick_recent(db, keys),
            "people": quick_people(db), "payers": [list(p) for p in PAYERS], "payword": PAYER_WORD,
            "today": t.isoformat(), "today_word": t.strftime("%d-%b"), "pre": pre or {}}
    full = url_for("s1059_rm") if may_see(db) else ""
    return render_template_string(QUICK_TPL, data=data, owner=owner, on=quick_on(db), saved=saved, err=err, today=t.isoformat(), full=full)


def page_quick():
    """GET: the screen (?saved=<job> shows the green line). POST: save one service."""
    db = AR.get_db()
    owner = _owner()
    if request.method == "POST":
        try:
            jid = quick_save(db, owner, request.form, request.files)
            sync_safe(db)
            db.commit()
            _state(db)
        except Refused as e:
            db.rollback()
            fm = request.form
            pre = {k: fm.get(k) or "" for k in ("item", "other", "who", "new_name", "new_mobile", "mobile", "parts", "service", "mode", "fw", "day", "go")}
            pre["works"] = fm.getlist("work")
            try:
                pre["day"] = (iso(pre["day"]) or "") if pre["day"] else ""
            except Refused:
                pre["day"] = ""
            return _quick_page(db, owner, err=str(e), pre=pre), 200
        if (request.form.get("go") or "") == "scan":
            return redirect(url_for("s1220_scan", jid=jid))
        return redirect(url_for("s1220_log") + "?saved=%d" % jid)
    sv = _int(request.args.get("saved") or "", 1)
    return _quick_page(db, owner, saved=quick_line(db, sv) if sv else None)


def _q_job_for_slip(jid):
    db = AR.get_db()
    j = db.execute("SELECT * FROM rm_job WHERE id=? AND voided_at=''", (jid,)).fetchone()
    if j is None or not _jcol(j, "quick", 0):
        abort(404)
    if not (_owner() or (j["made_by"] or "") == (_who() or "?")):
        abort(404)
    return db, j


def quick_scan(jid):
    """The slip of a service just saved, through the scan app's own scanner (scanner_widget.js, used as the fuel page uses it -- unchanged)."""
    db, j = _q_job_for_slip(jid)
    back = url_for("s1220_log") + "?saved=%d" % jid
    if _jcol(j, "slip_file", ""):
        return redirect(back)
    cfg = {"title": "Slip — " + (j["title"] or job_no(jid)), "uploadUrl": url_for("s1220_slipadd", jid=jid), "fileField": "file",
           "uploadFields": {}, "nameBase": "RM_slip_" + job_no(jid), "backUrl": back, "allowIdCard": False, "allowBatch": False}
    widget_url = url_for("scanner_widget_js") + "?v=" + str(AR._widget_version())
    return AR.page(AR.SCAN_TPL, config=cfg, widget_url=widget_url)


def quick_slip_add(jid):
    """The scanner's upload (or any later slip) for a quick-log service with none: kept as the job's slip."""
    db, j = _q_job_for_slip(jid)
    back = url_for("s1220_log") + "?saved=%d" % jid
    try:
        slip = _q_read_slip(request.files.get("file"))
    except Refused:
        return redirect(back)
    if slip is not None and not _jcol(j, "slip_file", ""):
        n = db.execute("UPDATE rm_job SET slip_file=? WHERE id=? AND slip_file='' AND voided_at=''", (_q_keep_slip(slip), jid)).rowcount
        if n:
            _audit(db, jid, "slip_added", {"from": "scanner"})
        db.commit()
    return redirect(back)


def quick_slip(jid):
    """The slip itself: the owner; whoever may see the job (R&M's own rule); or the person who logged it."""
    import os as _os
    from flask import send_file
    db = AR.get_db()
    j = db.execute("SELECT * FROM rm_job WHERE id=?", (jid,)).fetchone()
    sf = _jcol(j, "slip_file", "") if j is not None else ""
    if not sf or ".." in sf:
        abort(404)
    if not (_owner() or (may_see(db) and visible(j, False)) or (j["made_by"] or "") == (_who() or "?")):
        abort(404)
    p = _os.path.join(AR.UPLOAD_DIR, sf)
    if not _os.path.isfile(p):
        abort(404)
    return send_file(p)


def post_quick_switch():
    db = AR.get_db()
    on = (request.form.get("on") or "") == "1"
    db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (QUICK_SWITCH, "on" if on else "off"))
    _audit(db, None, "quick_switch", {"on": on})
    db.commit()
    return redirect(url_for("s1220_log"))


def _quick_door(fn):
    """checker_required's own steps (owner / manager), then the screen's gate: the owner, or Shavez while rm.quick_on is ON."""
    import functools

    @functools.wraps(fn)
    def w(*a, **k):
        u = AR.current_user()
        if not u:
            return redirect(url_for("login", next=request.path))
        if u["role"] not in ("owner", "manager"):
            abort(403)
        g.user = u
        if not may_quick(AR.get_db(), u["role"]):
            return QUICK_OFF, 403
        return fn(*a, **k)
    return w


def s1220_extra(j):
    """The job card's line for a quick-log service: the works, parts / service, the slip."""
    try:
        if j is None or not _jcol(j, "quick", 0):
            return Markup("")
        bits = []
        if _jcol(j, "works", ""):
            bits.append("ticked: " + j["works"])
        if _jcol(j, "parts_rs") is not None:
            bits.append("parts " + rs(j["parts_rs"]))
        if _jcol(j, "service_rs") is not None:
            bits.append("service " + rs(j["service_rs"]))
        if _jcol(j, "slip_file", ""):
            bits.append('<a href="%s" target=_blank>slip ›</a>' % url_for("s1220_slip", jid=j["id"]))
        elif _owner() or (j["made_by"] or "") == (_who() or "?"):
            bits.append('no slip — <a href="%s">scan it ›</a>' % url_for("s1220_scan", jid=j["id"]))
        return Markup('<div class=full style="font-size:13px;background:#E6F2EE;border-radius:8px;padding:8px 10px">From the quick log · '
                      + " · ".join(str(Markup.escape(b)) if not b.startswith(("<a", "no slip")) else b for b in bits) + "</div>")
    except Exception as ex:                                          # noqa: BLE001
        print("S1220 job line: %s" % ex, file=sys.stderr)
        return Markup("")


# the R&M page: '+ Log a service' before '+ New job'; the job card: the quick log's line above the Note (one counted anchor each)
S1220_M_PLACED = True                                              # S789 fold: the template below/above carries it
S1220_J_PLACED = True                                              # S789 fold: the template below/above carries it


# S789 fold: step 2 of _ctx(), bound once under the name the layer after it calls
def _ctx_pre1228():
    c = _ctx_pre1220()
    c["fws"] = S1220_FWS
    c["s1220_extra"] = s1220_extra
    c["s1671_line"] = _s1671_line                                    # S1671: the paper's payment on the job card
    try:
        c["s1220_quick"] = may_quick(AR.get_db())
    except Exception:                                                # noqa: BLE001
        c["s1220_quick"] = False
    return c


def _hist_text(a):
    if a["action"] == "quick_logged":
        try:
            d = json.loads(a["detail"] or "{}")
        except ValueError:
            d = {}
        return "logged from the quick log" + ((": " + ", ".join(d.get("works") or [])) if d.get("works") else "")
    if a["action"] == "slip_added":
        return "slip added"
    return _hist_text_pre1220(a)


def _place_paper(db, b, fw):
    """A Sanjeevni job takes no paper through the scan app's lanes (the pharmacy side owns its papers)."""
    if fw == "sanj":
        raise Refused("A job with a paper stays Clinic, Dr MK personal or NK Pathology — Sanjeevni papers go on the pharmacy side.")
    return _place_paper_pre1220(db, b, fw)


def desk_for_whom(db, b, prm, owner):
    fw = _desk_for_whom_pre1220(db, b, prm, owner)
    if fw == "sanj":
        raise Refused("That job is paid by Sanjeevni — its papers go on the pharmacy side, not on this desk.")
    return fw


def menu_items(role):
    """The bar: everything before, and for Shavez while rm.quick_on is ON 'Log a service' (the owner opens it from the R&M page)."""
    out = list(_menu_pre1220(role))
    try:
        if role == "manager" and quick_on(AR.get_db()):
            out.append(("s1220_log", "Log a service", url_for("s1220_log")))
    except Exception:                                                # noqa: BLE001
        pass
    return out


# ==================================================================================================== S1220 end


# ====================================================================================================== S1222_RM_GROUPS_BY_NAME
# The owner's report 02:11 IST 12-Dec-2026 on the live quick log (S1220): "Printer computer button opens other items also, similar issue
# with other buttons also". The cause (read on his live screen, 51 items): the groups followed the register's CATEGORY first, and the
# register files phones, a door lock, smart switches and LED lights under 'IT / Electronics', the ACs and TVs under 'Other'. Now the
# machine's NAME decides first, the category only when the name says nothing:
#   Vehicle            the five vehicles, and a vehicle's own battery (bike / scooty / Wagon R / Carnival / Vento ... battery)
#   Genset / UPS / inv genset, generator, DG, UPS, inverter, stabiliser, any other battery
#   AC / appliance     AC / air conditioner, TV / LED TV, telephone / mobile / phone, fridge, cooler, geyser, microwave, purifier, fan
#   Printer / computer printer, laser, Epson ..., laptop, computer, desktop, PC, monitor, CPU, Dell, scanner, tablet
#   Building / wiring  lights (LED / bulb / tube / round / slim), door lock, smart switch / wifi / node, lift / traction, wiring, CCTV, camera
#   then the category (Lab Equipment -> Lab, Dr MK Clinic Equipment -> Clinic, Appliance -> AC, IT -> Printer / computer), else Building.
# In a group the printers come first, then by name; two machines of the same name read 'Mobile (1)', 'Mobile (2)'.
# Re-bound at load (F-2038): qgroup and quick_items. Nothing above this line changes; nothing is stored.
K14 = "S1222"
_VEH_RE = re.compile(r"(?i)\b(bike|scooty|scooter|activa|wagon ?r|carnival|vento|car|motorcycle)\b")
_BAT_RE = re.compile(r"(?i)batter")
_POW_RE = re.compile(r"(?i)(genset|generator|\bdg\b|\bups\b|inverter|stabili[sz]er|stabili)")
_APP_RE = re.compile(r"(?i)(\bac\b|air ?condition|\btv\b|television|led tv|telephone|\bmobile\b|\bphone\b|fridge|refrigerator|cooler|geyser|"
                     r"microwave|purifier|\bro\b|\bfan\b|washing|oven)")
_PRN_RE = re.compile(r"(?i)(printer|laserjet|laser jet|\blaser\b|epson|canon|brother|laptop|computer|desktop|\bpc\b|monitor|\bcpu\b|\bdell\b|"
                     r"scanner|tablet|\bipad\b)")
_BLD_RE = re.compile(r"(?i)(\bled\b|bulb|tube ?light|\bround\b|slim|light|door ?lock|lock controller|smart|wifi|wi-fi|\bnode\b|smartnode|"
                     r"\blift\b|\bift\b|traction|wiring|\bcctv\b|camera|switch)")
_ONLY_PRN_RE = re.compile(r"(?i)(printer|laserjet|laser jet|\blaser\b|epson|canon|brother|deskjet|inkjet)")


# S789 fold: step 2 of qgroup(), bound once under the name the layer after it calls
def _qgroup_pre1223(a, vehicle_ids):
    """The machine's group: its NAME first (S1222), the register's category only when the name says nothing."""
    nm = _jcol(a, "name", "") or ""
    cat = (_jcol(a, "category", "") or "").strip()
    if a["id"] in vehicle_ids:
        return "vehicles"
    if _BAT_RE.search(nm) and _VEH_RE.search(nm):
        return "vehicles"
    if _POW_RE.search(nm) or _BAT_RE.search(nm):
        return "power"
    if _APP_RE.search(nm):
        return "ac"
    if _PRN_RE.search(nm):
        return "printers"
    if _BLD_RE.search(nm):
        return "building"
    if cat == "Vehicle":
        return "vehicles"
    if cat.startswith("Electrical"):
        return "power"
    if cat == "Lab Equipment":
        return "lab"
    if cat == "Dr MK Clinic Equipment":
        return "clinic"
    if cat == "Appliance":
        return "ac"
    if cat == "IT / Electronics":
        return "printers"
    return "building"


# S789 fold: step 2 of quick_items(), bound once under the name the layer after it calls
def _quick_items_pre1223(db, owner):
    """S1220's items, the machines of a group in order (printers first in theirs, then by name), same names numbered; places last."""
    its = _quick_items_pre1222(db, owner)
    mach = [i for i in its if i["id"]]
    places = [i for i in its if not i["id"]]
    seen = {}
    for i in sorted(mach, key=lambda x: x["id"]):
        seen.setdefault((i["name"] or "").strip().lower(), []).append(i)
    for same in seen.values():
        if len(same) > 1:
            for n, i in enumerate(same, 1):
                i["name"] = "%s (%d)" % (i["name"], n)
    gi = {k: n for n, (k, _l, _w) in enumerate(QGROUPS)}
    mach.sort(key=lambda x: (gi.get(x["g"], 9), 0 if (x["g"] == "printers" and _ONLY_PRN_RE.search(x["name"] or "")) else 1,
                             (x["name"] or "").lower()))
    return mach + places
# ==================================================================================================== S1222 end


# ====================================================================================================== S1223_RM_MACHINES_RIGHT
# The owner's words 05:00-05:14 IST 12-Dec-2026 on the live quick log (S1220 + S1222):
#   "Ups - many online and other ups not listed here" . "lab machine - the suppliers names are written" . "clinic machine - fdr amc ?" .
#   "Xray - it has FDR (the detector panel with its batteries and charger cable and laptop), along with its own router ..., dpx printer,
#   and xray machine" . "Ift and traction are in clinic, in physiotherapy" . "Mobiles 1 and 2 - need to name them properly too" .
#   "why have you mentioned batteries seperately" . "how to replace batteries in this flow" . "on opening a item, back navigation button
#   is missing" . "Any new ups comes with fitted battery".
# What this block does (read from the live records 05:0x, read only):
#   THE LIST  UPS and inverters come from the Batteries page's own places (battery_place: Online UPS, Small UPS, Generator and inverters),
#             each one line ('Online UPS — Digital X-ray', 'Small UPS — Medical PC', 'Clinic inverter'); a place tied to a machine already
#             listed is not listed twice, and the 'Generator' place is the genset's. The battery records in Machines (Bike battery, FDR
#             battery ...) are NOT listed: a battery is worked on as 'Battery' on its vehicle / UPS / machine. The X-ray family (x-ray, FDR,
#             DPX) and physiotherapy (IFT, traction, physio) go under Clinic machine.
#   BATTERY   'Battery' ticked on an item that has a battery place (its own UPS / inverter place; a vehicle's; the genset's 'Generator'; the
#             FDR panel's) asks 'New battery fitted' (on by default), make / model, warranty months: the Save records it on the Batteries
#             page through batteries.save_fit -- the page's own save, its rules (the old battery to history), in the same transaction.
#   UPS RULE  A UPS comes with its battery fitted: a UPS place tied to a machine, with no battery on record, gets one -- fitted on the
#             machine's purchase date, or on its B.L. statement line's date (stmt_allot 'added'), with that line's warranty. At start, after
#             the Batteries page makes a place, and at the installer's data step. Idempotent; a place with any battery is never touched.
#   BACK      '‹ Back' at the top of the quick log (the form -> the machine list -> the R&M page); the phone's own back gesture does the same.
#   REGISTER  (the installer's data step, once, idempotent; each row's old name kept in its notes): 'FDR AMC' -> 'X-ray — FDR detector panel
#             (Fujifilm FDR SE Lite C35)' (its AMC B-0203 covers the FDR SE Lite C35 and the DPX Smart); 'X RAY LAPTOP' -> 'X-ray — laptop';
#             'Ift' -> 'Physiotherapy — IFT machine'; 'Traction' -> 'Physiotherapy — traction unit'; the two 'Mobile' by their model (their
#             serial field); the two 'Beetel telephone' by their purchase date; added beside the FDR (its place): 'X-ray — machine',
#             'X-ray — DPX Smart printer (Fujifilm)', 'X-ray — router' (details to come). His 05:43: the three supplier-named lab rows are
#             reagent purchases -> kind Consumable (off the list, kept); the lab's machines added at the lab's place (NK: 5-part cell
#             counter, Mini VIDAS, Lamuno Plus, Transasia Chem 7, Labmate ERP (under AMC); DTH: Transasia Chem 5, Transasia 3-part, Labmate ERP).
# Re-bound at load (F-2038): ensure (one column rm_job.bplace_id), qgroup, quick_items, quick_save, QUICK_TPL (counted anchors), init.
K15 = "S1223"
S1223_UPS_GRPS = ("online_ups", "small_ups", "gen_inv")
S1223_BP_FW = {"clinic": "clinic", "nk": "nk", "owner": "mk", "confirm": "clinic"}
_XRAY_RE = re.compile(r"(?i)(x-?\s?ray|\bfdr\b|\bdpx\b|physio|\bift\b|traction)")


def ensure(db):
    """Additive and idempotent ('already exists' from a second gunicorn worker is normal).
    S789 fold: every layer of it written once below, in the order they ran."""
    for d in DDL:
        try:
            db.execute(d)
        except sqlite3.OperationalError as ex:
            if "already exists" not in str(ex).lower():
                raise
    db.commit()
    # was the layer over _ensure_s1059: S1059's tables, then the vehicles' own (additive, idempotent).
    for d in VEH_DDL:
        try:
            db.execute(d)
        except sqlite3.OperationalError as ex:
            if "already exists" not in str(ex).lower():
                raise
    db.commit()
    # was the layer over _ensure_pre1213: S1059's and S1120's tables, then S1213's link table (additive, idempotent).
    for d in S1213_DDL:
        try:
            db.execute(d)
        except sqlite3.OperationalError as ex:
            if "already exists" not in str(ex).lower():
                raise
    db.commit()
    # was the layer over _ensure_pre1220: Every earlier table, then rm_job's five quick-log columns (additive, idempotent).
    have = {r[1] for r in db.execute("PRAGMA table_info(rm_job)")}
    for c, t in S1220_COLS:
        if c in have:
            continue
        try:
            db.execute("ALTER TABLE rm_job ADD COLUMN %s %s" % (c, t))
        except sqlite3.OperationalError as ex:
            if "duplicate column" not in str(ex).lower():
                raise
    db.commit()
    # was the layer over _ensure_pre1223: 
    if "bplace_id" not in {r[1] for r in db.execute("PRAGMA table_info(rm_job)")}:
        try:
            db.execute("ALTER TABLE rm_job ADD COLUMN bplace_id INTEGER")
        except sqlite3.OperationalError as ex:
            if "duplicate column" not in str(ex).lower():
                raise
    db.commit()


def _bmod():
    m = sys.modules.get("batteries")
    return m if (m is not None and getattr(m, "MOUNTED", False) and hasattr(m, "save_fit")) else None


def _is_battery_asset(a):
    return bool(re.search(r"(?i)batter", _jcol(a, "name", "") or "")) and (_jcol(a, "category", "") or "").startswith("Electrical")


def qgroup(a, vehicle_ids):
    """S1222's name-first rule; the register's 'Lab Equipment' and the X-ray family / physiotherapy first."""
    if (_jcol(a, "category", "") or "").strip() == "Lab Equipment" and a["id"] not in vehicle_ids:
        return "lab"
    if (a["id"] not in vehicle_ids and _XRAY_RE.search(_jcol(a, "name", "") or "") and not _is_battery_asset(a)
            and not _APP_RE.search(_jcol(a, "name", "") or "")):                  # an AC in the X-ray room is an AC
        return "clinic"
    return _qgroup_pre1223(a, vehicle_ids)


def _bp_rows(db, owner):
    try:
        return [dict(r) for r in db.execute("SELECT * FROM battery_place WHERE active=1" + ("" if owner else " AND owner_only=0") + " ORDER BY sort, id")]
    except sqlite3.Error:
        return []


def _bp_for_asset(db, a, bps, vids):
    """The battery place a listed machine's 'Battery' work records into (None if it has none)."""
    for p in bps:
        if p.get("asset_id") == a["id"]:
            return p
    if a["id"] in vids:
        try:
            r = db.execute("SELECT battery_place_id FROM rm_vehicle WHERE asset_id=? AND active=1", (a["id"],)).fetchone()
        except sqlite3.Error:
            r = None
        if r and r[0]:
            return next((p for p in bps if p["id"] == r[0]), None)
    nm = (a["name"] or "").lower()
    if re.search(r"genset|generator", nm):
        return next((p for p in bps if p.get("seed_key") == "gen_inv.generator"), None)
    if re.search(r"\bfdr\b", nm):
        return next((p for p in bps if p["grp"] == "machine" and re.search(r"(?i)\bfdr\b", p["name"] or "")), None)
    return None


def quick_items(db, owner):
    """S1222's items without the battery records, with the Batteries page's UPS / inverter places, each item with its battery place."""
    its = _quick_items_pre1223(db, owner)
    bps = _bp_rows(db, owner)
    try:
        vids = {r[0] for r in db.execute("SELECT asset_id FROM rm_vehicle WHERE active=1 AND asset_id IS NOT NULL")}
    except sqlite3.Error:
        vids = set()
    ids = [i["id"] for i in its if i["id"]]
    rows = {}
    for k in range(0, len(ids), 400):
        part = ids[k:k + 400]
        for a in db.execute("SELECT * FROM assets WHERE id IN (%s)" % ",".join("?" * len(part)), part):
            rows[a["id"]] = a
    out, used = [], set()
    for i in its:
        a = rows.get(i["id"]) if i["id"] else None
        if a is not None and _is_battery_asset(a):
            continue
        if a is not None:
            p = _bp_for_asset(db, a, bps, vids)
            if p is not None:
                used.add(p["id"])
                i = dict(i, bp=p["id"], bpw=p["name"], bpwm=p.get("warranty_months"))
        out.append(i)
    extra = []
    for p in bps:
        if p["grp"] not in S1223_UPS_GRPS or p["id"] in used or p.get("seed_key") == "gen_inv.generator":
            continue
        if p.get("asset_id") and "a%d" % p["asset_id"] in {x["k"] for x in out}:
            continue
        fw = S1223_BP_FW.get(p.get("payer") or "", "clinic")
        if fw == "mk" and not owner:
            continue
        nm = ("Online UPS — " if p["grp"] == "online_ups" else ("Small UPS — " if p["grp"] == "small_ups" else "")) + (p["name"] or "")
        extra.append({"k": "b%d" % p["id"], "id": None, "bplace": p["id"], "name": nm, "g": "power", "fw": fw, "where": PAYER_WORD[fw],
                      "place": nm[:80], "bp": p["id"], "bpw": nm, "bpwm": p.get("warranty_months")})
    mach = [x for x in out if x["id"]] + extra
    gi = {k: n for n, (k, _l, _w) in enumerate(QGROUPS)}
    mach.sort(key=lambda x: (gi.get(x["g"], 9), 0 if (x["g"] == "printers" and _ONLY_PRN_RE.search(x["name"] or "")) else 1, (x["name"] or "").lower()))
    return mach + [x for x in out if not x["id"]]


def quick_save(db, owner, form, files):
    """S1220's save; a Batteries-page place's own job keeps its place id; 'Battery' + 'New battery fitted' -> the Batteries page's own save."""
    it = {i["k"]: i for i in quick_items(db, owner)}.get(str(form.get("item") or ""))
    newbat = it is not None and it.get("bp") and "Battery" in form.getlist("work") and (form.get("newbat") or "") == "1"
    B = _bmod() if newbat else None
    if newbat and B is None:
        raise Refused("The Batteries page is not running — untick 'New battery fitted', or try again in a minute.")
    jid = _quick_save_pre1223(db, owner, form, files)
    if it is not None and it.get("bplace"):
        db.execute("UPDATE rm_job SET bplace_id=? WHERE id=?", (it["bplace"], jid))
    if newbat:
        p = B.place(db, it["bp"])
        j = db.execute("SELECT * FROM rm_job WHERE id=?", (jid,)).fetchone()
        who_p = person(db, j["person_id"])
        f = {"fitted_on": j["work_date"] or _today().isoformat(), "brand": _txt(form.get("bat_brand"), 80),
             "warranty_months": str(form.get("bat_wm") or "").strip(), "price": "" if j["parts_rs"] is None else str(j["parts_rs"]),
             "supplier": who_p["name"] if who_p is not None else ""}
        try:
            fid = B.save_fit(db, p, f, owner, who=_who() or "system")
        except ValueError as e:
            raise Refused("Battery: %s" % e)
        _audit(db, jid, "battery_fitted_here", {"place": p["id"], "fit": fid})
    return jid


# ---- the UPS rule: a UPS comes with its battery fitted
def s1223_ups_fits(db, who="with the UPS (S1223)"):
    """A UPS place tied to a machine, with no battery on record: one fitted on the machine's purchase date, else its statement line's date.
    Returns a list of plain lines (what was recorded). No commit. Never touches a place that has any battery."""
    B = _bmod()
    if B is None:
        return []
    out = []
    for p in _bp_rows(db, True):
        if p["grp"] not in ("online_ups", "small_ups") or not p.get("asset_id"):
            continue
        if db.execute("SELECT 1 FROM battery_fit WHERE place_id=? AND voided_at=''", (p["id"],)).fetchone():
            continue
        a = db.execute("SELECT * FROM assets WHERE id=?", (p["asset_id"],)).fetchone()
        if a is None or (p.get("asset_created_at") and (a["created_at"] or "") != p["asset_created_at"]):
            continue
        day, wm, src = (str(a["purchase_date"] or "")[:10], None, "its purchase date")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
            day = ""
            try:
                r = db.execute("SELECT l.day, l.warranty_months FROM stmt_allot x JOIN stmt_line l ON l.id=x.line_id WHERE x.target='asset' "
                               "AND x.target_id=? AND x.mode='added' AND x.undone_at='' ORDER BY x.id LIMIT 1", (a["id"],)).fetchone()
            except sqlite3.Error:
                r = None
            if r is not None and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(r[0] or "")[:10]):
                day, wm, src = str(r[0])[:10], r[1], "its B.L. statement line"
        if not day:
            continue
        try:
            B.save_fit(db, p, {"fitted_on": day, "supplier": p.get("supplier") or "", "brand": "came with the UPS",
                               "warranty_months": str(wm or p.get("warranty_months") or "")}, True, who=who)
        except ValueError as e:
            out.append("%s: not recorded — %s" % (p["name"], e))
            continue
        out.append("%s: battery fitted %s (%s)" % (p["name"], dmy(day), src))
    return out


def _s1223_ups_safe(db):
    try:
        db.execute("SAVEPOINT rm_s1223")
    except sqlite3.Error:
        return []
    try:
        out = s1223_ups_fits(db)
        db.execute("RELEASE SAVEPOINT rm_s1223")
        return out
    except Exception as ex:                                          # noqa: BLE001
        try:
            db.execute("ROLLBACK TO SAVEPOINT rm_s1223")
            db.execute("RELEASE SAVEPOINT rm_s1223")
        except sqlite3.Error:
            pass
        print("S1223 UPS fits: %s" % ex, file=sys.stderr)
        return []


# ---- the register's names (the installer's data step)
S1223_RENAMES = (("FDR AMC", "X-ray — FDR detector panel (Fujifilm FDR SE Lite C35)"), ("X RAY LAPTOP", "X-ray — laptop"),
                 ("Ift", "Physiotherapy — IFT machine"), ("Traction", "Physiotherapy — traction unit"))
S1223_ADDS = ("X-ray — machine", "X-ray — DPX Smart printer (Fujifilm)", "X-ray — router")
S1223_REAGENT = "S1223: a reagent / consumables purchase, not a machine -- off the machine list (his word 05:45 12-Dec); nothing deleted"
S1223_LABNOTE = "S1223: added on his word 05:45 12-Dec (the lab's machines) -- details to come"
S1223_LAB = (("Lab PC (NK Pathology)", ("Lab (NK) — 5-part cell counter", "Lab (NK) — Mini VIDAS", "Lab (NK) — Lamuno Plus",
                                        "Lab (NK) — Transasia Chem 7 analyser", "Lab (NK) — Centrifuge 1", "Lab (NK) — Centrifuge 2",
                                        "Lab (NK) — Microscope", "Lab (NK) — Incubator", "Lab (NK) — Fridge",
                                        "Lab (NK) — Labmate ERP licence (lab PC, under AMC)")),
             ("DTH lab laptop", ("DTH lab — Transasia Chem 5 analyser", "DTH lab — Transasia 3-part cell counter", "DTH lab — Centrifuge",
                                 "DTH lab — Microscope", "DTH lab — Incubator", "DTH lab — Fridge", "DTH lab — Labmate ERP licence (lab laptop)",
                                 "DTH lab — Electrolyte analyser ST-200 (PSR)")))
S1223_LABBILL = {"DTH lab — Electrolyte analyser ST-200 (PSR)": " Billed by Gaurav Scientific Traders: B-0191, 16-10-2026 (with its electrolyte pack, cleaner and controls)."}
S1223_MORE = (("Lab PC (NK Pathology)", "Appliance", ("AC — Mitsubishi split 1 ton (NK lab)",)),
              ("X-ray — FDR detector panel (Fujifilm FDR SE Lite C35)", "Appliance", ("AC — Voltas split 1 ton (X-ray room)",)))   # his 05:48
S1223_AC_CHAMBER = "AC — Panasonic split 1 ton (Dr Manoj's chamber)"
S1223_AC_RECEPTION = "AC — Panasonic split 2 ton (reception)"
S1223_MOBILES = ((r"(?i)m\s*0?6", "Mobile — Samsung M06 5G"), (r"(?i)f\s*[o0]5", "Mobile — Samsung Galaxy F05"))


def _s1223_note(db, aid, old):
    db.execute("UPDATE assets SET notes = CASE WHEN COALESCE(notes,'')='' THEN ? ELSE notes || ' · ' || ? END WHERE id=?",
               ("S1223: was '%s' (his word 12-Dec)" % old, "S1223: was '%s' (his word 12-Dec)" % old, aid))


def s1223_register(db):
    """The register's names, once (a row already renamed or added is left). Returns plain lines. No commit."""
    out = []
    for old, new in S1223_RENAMES:
        for a in db.execute("SELECT id FROM assets WHERE name=?", (old,)).fetchall():
            db.execute("UPDATE assets SET name=? WHERE id=? AND name=?", (new, a[0], old))
            _s1223_note(db, a[0], old)
            out.append("renamed: %s -> %s" % (old, new))
    for a in db.execute("SELECT id, serial_no FROM assets WHERE name='Mobile'").fetchall():
        new = next((n for rx, n in S1223_MOBILES if re.search(rx, a[1] or "")), None)
        if new and not db.execute("SELECT 1 FROM assets WHERE name=?", (new,)).fetchone():
            db.execute("UPDATE assets SET name=? WHERE id=? AND name='Mobile'", (new, a[0]))
            _s1223_note(db, a[0], "Mobile")
            out.append("renamed: Mobile -> %s" % new)
    for a in db.execute("SELECT id, purchase_date FROM assets WHERE name='Beetel telephone' ORDER BY id").fetchall():
        d = str(a[1] or "")[:10]
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):
            new = "Beetel telephone (bought %s)" % dmy(d)
            db.execute("UPDATE assets SET name=? WHERE id=? AND name='Beetel telephone'", (new, a[0]))
            _s1223_note(db, a[0], "Beetel telephone")
            out.append("renamed: Beetel telephone -> %s" % new)
    for a in db.execute("SELECT id, name FROM assets WHERE name IN ('Aastha medical', 'Gaurav scientific') AND category='Lab Equipment' "
                        "AND COALESCE(kind,'Asset')<>'Consumable'").fetchall():
        db.execute("UPDATE assets SET kind='Consumable' WHERE id=?", (a[0],))
        db.execute("UPDATE assets SET notes = CASE WHEN COALESCE(notes,'')='' THEN ? ELSE notes || ' · ' || ? END WHERE id=?",
                   (S1223_REAGENT, S1223_REAGENT, a[0]))
        out.append("off the machine list (a reagent purchase): %s" % a[1])
    for sib, names in S1223_LAB:
        s0 = db.execute("SELECT * FROM assets WHERE name=?", (sib,)).fetchone()
        if s0 is None:
            out.append("lab items NOT added (no '%s' to place them beside)" % sib)
            continue
        cols = {r[1] for r in db.execute("PRAGMA table_info(assets)")}
        for nm in names:
            if db.execute("SELECT 1 FROM assets WHERE name=?", (nm,)).fetchone():
                continue
            row = {"name": nm, "location_id": s0["location_id"], "category": "Lab Equipment", "notes": S1223_LABNOTE + S1223_LABBILL.get(nm, "")}
            for c in ("entity_id", "zone_id", "hidden"):
                if c in cols:
                    row[c] = s0[c]
            ks = list(row)
            db.execute("INSERT INTO assets(%s) VALUES(%s)" % (",".join(ks), ",".join("?" * len(ks))), [row[k] for k in ks])
            out.append("added: %s" % nm)
    fdr = db.execute("SELECT * FROM assets WHERE name=?", (S1223_RENAMES[0][1],)).fetchone()
    if fdr is not None:
        cols = {r[1] for r in db.execute("PRAGMA table_info(assets)")}
        for nm in S1223_ADDS:
            if db.execute("SELECT 1 FROM assets WHERE name=?", (nm,)).fetchone():
                continue
            row = {"name": nm, "location_id": fdr["location_id"], "category": fdr["category"],
                   "notes": "S1223: added on his word 05:12 12-Dec (the X-ray family) -- details to come. The AMC B-0203 covers the FDR SE Lite C35 and the DPX Smart."}
            for c in ("entity_id", "zone_id", "hidden"):
                if c in cols:
                    row[c] = fdr[c]
            ks = list(row)
            db.execute("INSERT INTO assets(%s) VALUES(%s)" % (",".join(ks), ",".join("?" * len(ks))), [row[k] for k in ks])
            out.append("added: %s" % nm)
    for a in db.execute("SELECT id FROM assets WHERE name='Air conditioner' AND price=30000 AND purchase_date LIKE '2026-06-01%'").fetchall():
        db.execute("UPDATE assets SET name=? WHERE id=?", (S1223_AC_CHAMBER, a[0]))           # his 06:00: the 30k one, 1 ton, his chamber
        _s1223_note(db, a[0], "Air conditioner")
        out.append("renamed: Air conditioner -> %s" % S1223_AC_CHAMBER)
    pan = db.execute("SELECT id, serial_no FROM assets WHERE name='Panasonic AC' AND COALESCE(status,'Active') NOT IN ('Retired','Sold') ORDER BY id").fetchall()
    if pan:                                                           # his 06:00: one Panasonic 2 ton at reception (45k) -- entered twice
        db.execute("UPDATE assets SET name=? WHERE id=?", (S1223_AC_RECEPTION, pan[0][0]))
        _s1223_note(db, pan[0][0], "Panasonic AC")
        out.append("renamed: Panasonic AC -> %s" % S1223_AC_RECEPTION)
        for x in pan[1:]:
            if (x[1] or "") != (pan[0][1] or ""):
                continue                                              # a different serial is a different AC: left for him
            db.execute("UPDATE assets SET status='Retired' WHERE id=?", (x[0],))
            n = "S1223: a second entry of the reception AC (same model, price and date) -- off the lists, kept with its scan (his word 06:00 12-Dec)"
            db.execute("UPDATE assets SET notes = CASE WHEN COALESCE(notes,'')='' THEN ? ELSE notes || ' · ' || ? END WHERE id=?", (n, n, x[0]))
            out.append("off the lists (entered twice): Panasonic AC #%d" % x[0])
    for sib, cat, names in S1223_MORE:                                # his 05:48: the two split ACs, at their rooms' places
        s0 = db.execute("SELECT * FROM assets WHERE name=?", (sib,)).fetchone()
        if s0 is None:
            out.append("NOT added (no '%s' to place it beside): %s" % (sib, ", ".join(names)))
            continue
        cols = {r[1] for r in db.execute("PRAGMA table_info(assets)")}
        for nm in names:
            if db.execute("SELECT 1 FROM assets WHERE name=?", (nm,)).fetchone():
                continue
            row = {"name": nm, "location_id": s0["location_id"], "category": cat, "notes": "S1223: added on his word 05:48 12-Dec -- details to come"}
            for c in ("entity_id", "zone_id", "hidden"):
                if c in cols:
                    row[c] = s0[c]
            ks = list(row)
            db.execute("INSERT INTO assets(%s) VALUES(%s)" % (",".join(ks), ",".join("?" * len(ks))), [row[k] for k in ks])
            out.append("added: %s" % nm)
    return out


# ---- the quick log's screen: Back, the phone's back gesture, the battery box (counted anchors on QUICK_TPL; absent -> as before)
S1223_T_PLACED = True                                              # S789 fold: the template below/above carries it


def _quick_page(db, owner, saved=None, err="", pre=None):
    """S1220's screen with D.home (where Back goes from the machine list): the R&M page, or the scan app for whoever cannot see it."""
    out = _quick_page_pre1223(db, owner, saved=saved, err=err, pre=pre)
    try:
        home = url_for("s1059_rm") if may_see(db) else url_for("dashboard")
        return out.replace("var D = {", "var D = {\"home\": %s, " % json.dumps(home), 1)
    except Exception as ex:                                          # noqa: BLE001
        print("S1223 home: %s" % ex, file=sys.stderr)
        return out


# ==================================================================================================== S1223 end


# ====================================================================================================== S1221_RM_PAGE_BATCH
# Part 2 of the R&M quick log -- the owner's 'Looks right' 22:41 IST 11-Dec-2026 on mock-up v3 (FINAL, D1364):
# https://claude.ai/artifact/Tu2kt6KQKyGKAzZFkLEKgR, board 2 'the R&M page reworked' and board 3 'Batch entry'; his 'Go' 02:05 12-Dec.
# His words 21:44-22:18 11-Dec: R&M lists all machines, vehicles etc.; easy and clutter free; everything open inline on this page,
# collapsed, entries from this page too; a BATCH entry to add many in one sitting; the R&M page needs improvement over the current one.
#   /rm   one totals line (this month . last 12 months) . + Log a service . + Batch entry (inline, at the top) . + Job with a bill /
#         estimate . a search box . 'Needs attention' collapsed (unpaid . paper without a job . upkeep due within 30 days) . Machines by
#         the quick log's seven groups, collapsed, each with its 12-month spend; a machine opens inline: its history (R&M jobs and its
#         Service-log rows, newest first) and '+ Log a service' inline (the quick log's own save) . four tiles: By month . Recurring upkeep
#         . Technicians . Vehicles -- fuel & km.
#   The page as it was stays one tap away: /rm?view=list (and any of its filters: trade / person / place / clinic) -- By month and
#   Recurring upkeep open there. /rm?machine=<id> (the machine block's 'All repairs' link) opens that machine on the new page.
#   POST /rm/batch   several services in one sitting: date and paid-by copy down from the row above; 'work done' typed or picked
#         (comma for more than one; a word not on the machine's list is kept as 'Other'); a saved name fills its mobile; a slip per row;
#         ALL rows saved or NONE (a refusal names the row and keeps what was typed). Each row is the quick log's own save (S1220).
# Who: as the R&M page today (the owner whole; Shavez without the Dr MK personal entries while rm.on is ON); the inline entry and the
# batch only for whoever may use the quick log (the owner; Shavez while rm.quick_on is ON). Nothing new is stored: no table, no column.
# S1223 (built on it): a UPS / inverter place's jobs (bplace_id) show under that place; the inline entry has the battery box.
# Re-bound at load (F-2038): page_main (the old one kept for ?view=list), QUICK_TPL (one counted anchor: 'back'), init (the quick log's
# door re-pointed so a save from this page comes back here). Nothing above this line changes.
K13 = "S1221"
S1221_LIST_ARGS = ("view", "trade", "person", "place", "clinic")


def _s1221_mode(j):
    if not j["paid_mode"]:
        return ""
    return {"cash": "cash", "bank": "UPI", "cheque": "cheque"}.get(j["paid_mode"], j["paid_mode"])


# S789 fold: the first s1221_model(), bound once under the name the layer after it calls
def _s1221_model_pre1228(db, owner):
    """Everything the page shows, read once: the jobs this person may see, the machines' service logs, the quick log's items."""
    t = _today()
    this = t.strftime("%Y-%m")
    y0 = (t - datetime.timedelta(days=365)).isoformat()
    rows = jobs(db, owner)
    items = quick_items(db, owner)
    keyed = {i["k"]: dict(i, rows=[]) for i in items}
    order = [i["k"] for i in items]
    amap = {}
    for v in rows:
        j, a = v["j"], v["machine"]
        if a is not None:
            k = "a%d" % a["id"]
            if k not in keyed:                                        # a machine no longer on the list (retired / hidden): still shown
                try:
                    vids = {r[0] for r in db.execute("SELECT asset_id FROM rm_vehicle WHERE active=1 AND asset_id IS NOT NULL")}
                except sqlite3.Error:
                    vids = set()
                keyed[k] = {"k": k, "id": a["id"], "name": a["name"], "g": qgroup(a, vids), "fw": j["for_whom"] or "clinic",
                            "where": PAYER_WORD.get(j["for_whom"], "Clinic"), "place": j["place"] or "", "rows": [], "gone": True}
                order.append(k)
        elif _jcol(j, "bplace_id") and ("b%d" % j["bplace_id"]) in keyed:      # S1223: a UPS / inverter from the Batteries page
            k = "b%d" % j["bplace_id"]
        else:
            k = "p" + (j["for_whom"] if j["for_whom"] in PAYER_WORD else "clinic")
            if k not in keyed:                                        # Home for Shavez is not offered; its jobs are not his to see anyway
                continue
        day = j["work_date"] or (j["made_at"] or "")[:10]
        keyed[k]["rows"].append({"day": day, "what": v["title"], "who": v["person"]["name"] if v["person"] else "", "rs": v["spend"],
                                 "paid": (PAYER_WORD.get(j["for_whom"], v["fw"]) + (" · " + _s1221_mode(j) if _s1221_mode(j) else "")) if v["paid"] else "Unpaid",
                                 "href": url_for("s1059_job", jid=j["id"]), "open": not v["paid"], "src": "job", "id": j["id"]})
        amap.setdefault(k, 0)
    vis_ids = {i["id"]: i["k"] for i in keyed.values() if i["id"]}
    try:
        for s in db.execute("SELECT * FROM service_logs ORDER BY log_date DESC, id DESC"):
            k = vis_ids.get(s["asset_id"])
            if k is None:
                continue
            keyed[k]["rows"].append({"day": s["log_date"] or "", "what": _s1213_log_what(s), "who": s["done_by"] or "",
                                     "rs": float(s["cost"]) if s["cost"] is not None else 0.0, "paid": "service log", "href": "",
                                     "open": False, "src": "log", "id": s["id"]})
    except sqlite3.Error:
        pass
    groups = []
    for gk, gl, gw in QGROUPS:
        ms = []
        for k in order:
            m = keyed[k]
            if m["g"] != gk:
                continue
            m["rows"].sort(key=lambda r: (r["day"], 0 if r["src"] == "job" else 1, r["id"]), reverse=True)
            last = m["rows"][0] if m["rows"] else None
            m["last"] = ("%s · %s" % (last["what"], dmy(last["day"])[:5])) if last else "—"
            m["spent"] = sum(r["rs"] for r in m["rows"] if r["day"] >= y0)
            m["hay"] = " ".join([m["name"], m["where"]] + [r["what"] + " " + r["who"] for r in m["rows"]]).lower()
            ms.append(m)
        n_m = len([m for m in ms if m["id"]])
        groups.append({"k": gk, "name": gl, "works": list(gw), "machines": ms, "spent": sum(m["spent"] for m in ms),
                       "count": ("%d machine%s" % (n_m, "" if n_m == 1 else "s")) if gk != "building" else ("%d place%s" % (len(ms), "" if len(ms) == 1 else "s"))})
    allrows = [r for m in keyed.values() for r in m["rows"]]
    unpaid = [v for v in rows if not v["paid"]]
    up = upkeep(db, owner, rows)
    soon = (t + datetime.timedelta(days=30)).isoformat()
    due = [u for u in up if u["due"] <= soon]
    loose = loose_papers(db, owner)
    need = []
    for v in unpaid:
        need.append({"text": "Unpaid · %s%s · %s" % (v["title"], (" — " + v["person"]["name"]) if v["person"] else "", rs(v["spend"])),
                     "href": url_for("s1059_job", jid=v["j"]["id"]), "act": "mark paid"})
    for b in loose:
        need.append({"text": "Paper without a job · %s %s %s" % (b["stamp_no"] or ("#%d" % b["id"]), b["vendor"] or "", rs(b["total_amount"]) if b["total_amount"] is not None else ""),
                     "href": url_for("s1059_job_new", paper=b["id"]), "act": "make its entry"})
    for u in due:
        need.append({"text": "Upkeep due %s · %s (every %d month%s)" % (dmy(u["due"])[:5], u["title"], u["every"], "" if u["every"] == 1 else "s"),
                     "href": url_for("s1059_job_new", again=u["j"]["id"]), "act": "done — log it"})
    bits = []
    if unpaid:
        bits.append("%d unpaid" % len(unpaid))
    if loose:
        bits.append("%d paper%s without a job" % (len(loose), "" if len(loose) == 1 else "s"))
    if due:
        bits.append("upkeep due %s" % dmy(due[0]["due"])[:5])
    return {"groups": groups, "need": need, "need_sub": " · ".join(bits), "unpaid": sum(v["spend"] for v in unpaid),
            "month_word": t.strftime("%B"), "month": sum(r["rs"] for r in allrows if r["day"][:7] == this),
            "year": sum(r["rs"] for r in allrows if r["day"] >= y0), "up_n": len(up), "up_next": dmy(up[0]["due"])[:5] if up else ""}


# S789 fold: S1221_TPL's final text written once (its later edits folded in).
S1221_TPL = """<style>
#rm1221{font-family:Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1C1C1C;display:flex;flex-direction:column;gap:12px;max-width:1100px}
#rm1221 a{color:#0B5F5F}#rm1221 .sub{font-size:13px;color:#5A5A5A}#rm1221 .top{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;flex-wrap:wrap}
#rm1221 h2{margin:0;font-size:22px}#rm1221 .acts{display:flex;flex-wrap:wrap;gap:8px}
#rm1221 .b1{background:#0B5F5F;color:#fff;border-radius:10px;padding:11px 16px;font-size:14px;font-weight:700;text-decoration:none;min-height:44px;box-sizing:border-box;border:0;cursor:pointer;font-family:inherit}
#rm1221 .b2{background:#fff;color:#0B5F5F;border:1px solid #0B5F5F;border-radius:10px;padding:11px 16px;font-size:14px;font-weight:600;text-decoration:none;min-height:44px;box-sizing:border-box;cursor:pointer;font-family:inherit}
#rm1221 .srch{flex:1;min-width:220px;border:1px solid #C9CFCF;border-radius:10px;padding:10px 12px;font-size:14px;background:#fff}
#rm1221 .need{background:#FFF7E8;border:1px solid #F0D9A8;border-radius:12px}#rm1221 .card{background:#fff;border:1px solid #DDE2E2;border-radius:12px}
#rm1221 details>summary{list-style:none;cursor:pointer}#rm1221 details>summary::-webkit-details-marker{display:none}
#rm1221 .sum{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:12px 16px;min-height:48px;font-size:15px}
#rm1221 details>summary .ar::before{content:"▸ "}#rm1221 details[open]>summary .ar::before{content:"▾ "}
#rm1221 .ml{display:grid;grid-template-columns:34% 12% 34% 20%;align-items:center;padding:11px 16px 11px 34px;font-size:14px;min-height:44px;border-top:1px solid #EEF1F1}
#rm1221 .hr{display:grid;grid-template-columns:16% 30% 22% 12% 20%;font-size:13px;padding:6px 0;border-bottom:1px dashed #E3E7E7}
#rm1221 .tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}#rm1221 .tile{background:#fff;border:1px solid #DDE2E2;border-radius:12px;padding:12px 14px;color:#1C1C1C;text-decoration:none;font-size:14px;font-weight:600}
#rm1221 .chip{border-radius:999px;padding:8px 12px;font-size:13px;min-height:40px;font-family:inherit;cursor:pointer;background:#fff;color:#1C1C1C;border:1px solid #C9CFCF}
#rm1221 .chip.on{background:#0B5F5F;color:#fff;border-color:#0B5F5F;font-weight:600}
#rm1221 .lf{display:flex;flex-direction:column;gap:10px;background:#F2F6F6;border-radius:10px;padding:12px}
#rm1221 .lf input,#rm1221 .lf select,#rm1221 .bt input,#rm1221 .bt select{background:#fff;border:1px solid #C9CFCF;border-radius:8px;padding:9px;font-size:14px;min-width:0;box-sizing:border-box;width:100%;font-family:inherit}
#rm1221 .ok{background:#E6F2EE;color:#0E5A45;border-radius:8px;padding:10px 12px;font-size:14px}#rm1221 .bad{background:#FDE8E1;color:#8F2D0E;border-radius:8px;padding:10px 12px;font-size:14px}
#rm1221 .bt{border-collapse:separate;border-spacing:0;width:100%;background:#fff;border:1px solid #DDE2E2;border-radius:12px}
#rm1221 .bt th,#rm1221 .bt td{padding:6px 5px;border-bottom:1px solid #E3E7E7;text-align:left;vertical-align:middle;font-size:12px}
#rm1221 .bt th{background:#EEF3F3;color:#3E4A4A}#rm1221 [hidden]{display:none!important}
@media (max-width:820px){ #rm1221 .tiles{grid-template-columns:1fr 1fr}#rm1221 .ml{grid-template-columns:1fr 1fr;padding-left:20px}#rm1221 .hr{grid-template-columns:1fr 1fr}}
</style>
<div id=rm1221>
<div class=top><div><div class=sub><a href="{{url_for('dashboard')}}">Scan app</a> › Repair &amp; maintenance</div><h2>Repair &amp; maintenance</h2></div>
<div class=sub>{{m.month_word}} <b style="color:#1C1C1C">{{rs(m.month)}}</b> · last 12 months <b style="color:#1C1C1C">{{rs(m.year)}}</b></div></div>
{% if saved %}<div class=ok><b>Saved — {{saved.no}}</b> · {{saved.what}} · {{saved.where}} · {{saved.rs}} · paid by {{saved.fw}}, {{saved.mode}}{% if saved.slip %} · slip kept{% elif saved.scan %} · <a href="{{saved.scan}}">scan the slip ›</a>{% endif %}</div>{% endif %}
{% if batch_ok %}<div class=ok><b>Saved {{batch_ok}}</b></div>{% endif %}
{% for fm in get_flashed_messages() %}<div class=ok>{{fm}}</div>{% endfor %}
<div class=acts>{% if quick %}<a class=b1 href="{{url_for('s1220_log')}}">+ Log a service</a><button type=button class=b2 id=bopen>+ Batch entry</button>{% endif %}
<a class=b2 href="{{url_for('s1059_job_new')}}">+ Job with a bill / estimate</a><input class=srch id=srch placeholder="Search a machine, person or work…" aria-label=Search></div>
{% if quick %}<form id=batch method=post action="{{url_for('s1221_batch')}}" enctype=multipart/form-data {{'' if batch_err or batch_pre else 'hidden'}} style="display:flex;flex-direction:column;gap:10px">
<div class=top><b style="font-size:16px">Batch entry — several services in one sitting</b><span class=sub>Date and paid-by copy down from the row above</span></div>
{% if batch_err %}<div class=bad>{{batch_err}}</div>{% endif %}
<div style="overflow-x:auto"><table class=bt><thead><tr><th style="width:9%">Date</th><th style="width:18%">Machine (type to find)</th><th style="width:15%">Work done</th><th style="width:12%">Done by</th><th style="width:10%">Mobile</th>
<th style="width:7%">Parts Rs</th><th style="width:7%">Service Rs</th><th style="width:9%">Paid by</th><th style="width:6%">How</th><th style="width:7%">Slip</th></tr></thead><tbody id=brows></tbody></table></div>
<input type=hidden name=n id=bn value=0>
<div class=top><button type=button class=b2 id=badd>+ Add row</button><div style="display:flex;align-items:center;gap:14px;flex-wrap:wrap"><span class=sub id=btot></span><button class=b1 id=bsave>Save all</button></div></div>
<div class=sub>Work done: type or pick (comma for more than one). A name saved before fills its mobile. An empty row is ignored. All rows are saved together, or none.</div>
<datalist id=bnames>{% for p in people %}<option value="{{p.name}}">{% endfor %}</datalist></form>{% endif %}
{% if m.need %}<details class=need id=need><summary class=sum><span><b class=ar>Needs attention</b> <span style="color:#6B4E16;font-size:13px">· {{m.need_sub}}</span></span>{% if m.unpaid %}<b>{{rs(m.unpaid)}} unpaid</b>{% endif %}</summary>
<div style="display:flex;flex-direction:column;gap:6px;padding:0 16px 14px 34px;font-size:13px">{% for n in m.need %}<div>{{n.text}} · <a href="{{n.href}}">{{n.act}}</a></div>{% endfor %}</div></details>{% endif %}
<div style="font-size:13px;font-weight:700;color:#3E4A4A;margin-top:4px">Machines</div>
{% for g in m.groups %}<details class=card data-g="{{g.k}}"{{' open' if g.k == open_g}}><summary class=sum><span><b class=ar>{{g.name}}</b> <span class=sub>· {{g.count if g.machines else 'none yet'}}</span></span><b>{{rs(g.spent)}}</b></summary>
{% for x in g.machines %}<details class=mc data-k="{{x.k}}" data-hay="{{x.hay}}"{{' open' if x.k == open_k}}><summary class=ml><b class=ar>{{x.name}}</b><span class=sub>{{x.where}}{% if x.gone %} · off the list{% endif %}</span><span style="color:#3E4A4A;font-size:13px">{{x.last}}</span><b style="text-align:right">{{rs(x.spent)}}</b></summary>
<div style="display:flex;flex-direction:column;gap:10px;padding:4px 16px 16px 54px">
{% for r in x.rows[:12] %}<div class=hr><span class=sub>{{dmy(r.day)}}</span><span style="font-weight:600">{% if r.href %}<a href="{{r.href}}">{{r.what}}</a>{% else %}{{r.what}}{% endif %}</span><span>{{r.who or '—'}}</span><span style="text-align:right">{{rs(r.rs)}}</span><span class=sub style="text-align:right">{{r.paid}}</span></div>
{% else %}<div class=sub>Nothing recorded yet.</div>{% endfor %}
{% if x.rows|length > 12 %}<div class=sub>{{x.rows|length - 12}} older — {% if x.id %}<a href="{{url_for('asset_view', aid=x.id)}}">the machine's page ›</a>{% else %}<a href="{{url_for('s1059_rm')}}?view=list">the list view ›</a>{% endif %}</div>{% endif %}
{% if quick and not x.gone %}<div class=lfbox data-k="{{x.k}}"><button type=button class="b2 lfopen">+ Log a service</button></div>{% endif %}
</div></details>{% endfor %}</details>{% endfor %}
<div class=tiles style="margin-top:4px">
<a class=tile href="{{url_for('s1059_rm')}}?view=list#rmmonths">▸ By month<div class=sub style="font-weight:400">every entry, newest first</div></a>
<a class=tile href="{{url_for('s1059_rm')}}?view=list#rmupkeep">▸ Recurring upkeep<div class=sub style="font-weight:400">{{m.up_n}} item{{'' if m.up_n == 1 else 's'}}{% if m.up_next %} · next {{m.up_next}}{% endif %}</div></a>
<a class=tile href="{{url_for('s1059_people')}}">▸ Technicians<div class=sub style="font-weight:400">names, mobiles, Call / WhatsApp</div></a>
<a class=tile href="{{url_for('s1120_vehicles')}}">▸ Vehicles — fuel &amp; km<div class=sub style="font-weight:400">kept on the vehicle pages</div></a></div>
<div class=sub>{% if is_owner %}Shavez sees this page without the Dr MK personal entries, as today. · <a href="{{url_for('s1059_view')}}">Your view ›</a> · {% endif %}<a href="{{url_for('s1059_rm')}}?view=list">The list view ›</a></div>
</div>
{% if quick %}<script>
var Q = {{ qdata|tojson }};
(function(){
var $ = function(i){ return document.getElementById(i); };
function el(t, c, x){ var e = document.createElement(t); if (c) e.className = c; if (x !== undefined) e.textContent = x; return e; }
function item(k){ for (var i = 0; i < Q.items.length; i++) if (Q.items[i].k === k) return Q.items[i]; return null; }
function works(g){ for (var i = 0; i < Q.groups.length; i++) if (Q.groups[i][0] === g) return Q.groups[i][2]; return []; }
function pbyname(n){ n = String(n || "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim(); for (var i = 0; i < Q.people.length; i++) if (Q.people[i].name.toLowerCase().replace(/[^a-z0-9]+/g, " ").trim() === n) return Q.people[i]; return null; }
function num(v){ var x = parseFloat(String(v || "").replace(/[^0-9.]/g, "")); return isNaN(x) ? 0 : x; }
function inr(x){ return "Rs " + Math.round(x).toString().replace(/\\B(?=(\\d{3})+(?!\\d))/g, ","); }
function hid(f, n, v){ var h = el("input"); h.type = "hidden"; h.name = n; h.value = v; f.appendChild(h); return h; }
/* the inline '+ Log a service' on a machine: the quick log's own form, posted to it, coming back here */
function inline(box){
  var k = box.getAttribute("data-k"), it = item(k); if (!it) return;
  var S = {works: {}, who: null, mode: "cash", fw: it.fw};
  var f = el("form", "lf"); f.method = "post"; f.action = Q.log; f.enctype = "multipart/form-data";
  var wk = el("div"); wk.style.cssText = "display:flex;flex-wrap:wrap;gap:6px"; f.appendChild(wk);
  var other = el("input"); other.name = "other"; other.placeholder = "Other — what was done"; other.hidden = true; f.appendChild(other);
  var bb = el("div"); bb.style.cssText = "display:flex;flex-wrap:wrap;gap:8px;align-items:center;background:#E6F2EE;border-radius:8px;padding:8px"; bb.hidden = true;
  var nbl = el("label"); nbl.style.cssText = "display:flex;gap:6px;align-items:center;font-size:13px;font-weight:600"; var nb = el("input"); nb.type = "checkbox"; nb.name = "newbat"; nb.value = "1"; nb.checked = true; nb.style.width = "auto";
  nbl.appendChild(nb); nbl.appendChild(document.createTextNode("New battery fitted — record it on the Batteries page" + (it.bpw ? " (" + it.bpw + ")" : ""))); bb.appendChild(nbl);
  var bbr = el("input"); bbr.name = "bat_brand"; bbr.placeholder = "Battery make / model"; bbr.style.maxWidth = "220px"; bb.appendChild(bbr);
  var bwm = el("input"); bwm.name = "bat_wm"; bwm.placeholder = "Warranty (months)"; bwm.inputMode = "numeric"; bwm.style.maxWidth = "160px"; if (it.bpwm) bwm.value = it.bpwm; bb.appendChild(bwm);
  f.appendChild(bb);
  var pp = el("div"); pp.style.cssText = "display:flex;flex-wrap:wrap;gap:6px"; f.appendChild(pp);
  var known = el("div", "sub"); f.appendChild(known);
  var g4 = el("div"); g4.style.cssText = "display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px";
  var nn = el("input"); nn.name = "new_name"; nn.placeholder = "Done by (name)"; var nm = el("input"); nm.name = "new_mobile"; nm.placeholder = "Mobile (new person)"; nm.inputMode = "tel";
  var am = el("input"); am.name = "mobile"; am.placeholder = "Mobile (none saved)"; am.inputMode = "tel";
  var pa = el("input"); pa.name = "parts"; pa.placeholder = "Parts Rs"; pa.inputMode = "decimal"; var se = el("input"); se.name = "service"; se.placeholder = "Service Rs"; se.inputMode = "decimal";
  g4.appendChild(nn); g4.appendChild(nm); g4.appendChild(am); g4.appendChild(pa); g4.appendChild(se); f.appendChild(g4);
  var row = el("div"); row.style.cssText = "display:flex;flex-wrap:wrap;align-items:center;gap:8px;font-size:13px"; f.appendChild(row);
  var dl = el("span", "sub"); row.appendChild(dl);
  var mc = el("button", "chip", "Cash"), mu = el("button", "chip", "UPI"); mc.type = mu.type = "button"; row.appendChild(mc); row.appendChild(mu);
  var sc = el("button", "chip", "Scan"); sc.type = "button"; sc.style.borderStyle = "dashed"; row.appendChild(sc);
  var ul = el("label", "chip", "Upload"); ul.style.borderStyle = "dashed"; var up = el("input"); up.type = "file"; up.name = "slip"; up.accept = "image/*,application/pdf"; up.hidden = true; ul.appendChild(up); row.appendChild(ul);
  var pay = el("select"); pay.name = "fw"; pay.style.width = "auto"; Q.payers.forEach(function(x){ var o = el("option", "", "paid by " + x[1]); o.value = x[0]; pay.appendChild(o); }); pay.value = it.fw; row.appendChild(pay);
  var sv = el("button", "b1", "Save"); sv.style.marginLeft = "auto"; row.appendChild(sv);
  var go = hid(f, "go", "save"); hid(f, "item", k); hid(f, "back", "rm"); var mo = hid(f, "mode", "cash"); var wh = hid(f, "who", "");
  function draw(){
    wk.innerHTML = ""; works(it.g).forEach(function(w){ var b = el("button", "chip" + (S.works[w] ? " on" : ""), (S.works[w] ? "✓ " : "") + w); b.type = "button"; b.onclick = function(){ S.works[w] = !S.works[w]; draw(); }; wk.appendChild(b); });
    other.hidden = !S.works["Other"]; bb.hidden = !(S.works["Battery"] && it.bp);
    pp.innerHTML = ""; Q.people.slice(0, 8).forEach(function(p){ var b = el("button", "chip" + (String(S.who) === String(p.id) ? " on" : ""), p.name); b.type = "button"; b.onclick = function(){ S.who = String(p.id); draw(); }; pp.appendChild(b); });
    var nb = el("button", "chip" + (S.who === "new" ? " on" : ""), "+ New person"); nb.type = "button"; nb.onclick = function(){ S.who = "new"; draw(); }; pp.appendChild(nb);
    var kp = null; for (var i = 0; i < Q.people.length; i++) if (String(Q.people[i].id) === String(S.who)) kp = Q.people[i];
    known.textContent = kp && kp.mob ? "Mobile " + kp.mob + " — already saved" : "";
    nn.hidden = nm.hidden = S.who !== "new"; am.hidden = !(kp && !kp.mob); wh.value = S.who || "";
    mc.className = "chip" + (S.mode === "cash" ? " on" : ""); mu.className = "chip" + (S.mode === "upi" ? " on" : ""); mo.value = S.mode;
    sc.textContent = S.scan ? "✓ Scan after Save" : "Scan"; ul.firstChild.nodeValue = up.files && up.files[0] ? "✓ " + up.files[0].name : "Upload";
    go.value = (S.scan && !(up.files && up.files[0])) ? "scan" : "save";
    dl.textContent = "Today ·"; sv.textContent = "Save — " + inr(num(pa.value) + num(se.value));
  }
  mc.onclick = function(){ S.mode = "cash"; draw(); }; mu.onclick = function(){ S.mode = "upi"; draw(); };
  sc.onclick = function(){ S.scan = !S.scan; if (S.scan) up.value = ""; draw(); }; up.onchange = function(){ if (up.files.length) S.scan = false; draw(); };
  pa.oninput = se.oninput = draw;
  f.onsubmit = function(){ if (sv.disabled) return false; works(it.g).forEach(function(w){ if (S.works[w]) hid(f, "work", w); }); sv.disabled = true; sv.textContent = "Saving…"; return true; };
  box.innerHTML = ""; box.appendChild(f); draw();
}
document.querySelectorAll(".lfopen").forEach(function(b){ b.onclick = function(){ inline(b.parentNode); }; });
/* the search: a machine stays when its name, place, work or person has the words; its group opens */
var sr = $("srch");
sr.oninput = function(){
  var q = sr.value.toLowerCase().trim();
  document.querySelectorAll("#rm1221 details.card").forEach(function(g){
    var any = false; g.querySelectorAll("details.mc").forEach(function(mc){ var hit = !q || mc.getAttribute("data-hay").indexOf(q) >= 0; mc.hidden = !hit; if (hit) any = true; });
    g.hidden = q && !any; if (q && any) g.open = true; });
};
/* the batch */
var B = $("batch"), TB = $("brows"), N = 0;
/* S1226: the machine box's suggestions (name, its group beside it) and today, the latest date the picker offers */
var S1226_KEY = {}, S1226_LABEL = {}, S1226_TODAY = new Date(Date.now() + 19800000).toISOString().slice(0, 10);
if (B) { var S1226_DL = el("datalist"); S1226_DL.id = "bitems"; Q.groups.forEach(function(g){ Q.items.forEach(function(it){ if (it.g !== g[0]) return;
  var nm = it.name; if (S1226_KEY[nm.toLowerCase()]) nm = it.name + " (" + g[1] + ")"; S1226_KEY[nm.toLowerCase()] = it.k; S1226_LABEL[it.k] = nm;
  var o = el("option"); o.value = nm; o.label = g[1]; S1226_DL.appendChild(o); }); }); B.appendChild(S1226_DL); }
function opt(sel, v, t){ var o = el("option", "", t); o.value = v; sel.appendChild(o); return o; }
function addRow(p){
  p = p || {}; var i = N++; var tr = el("tr"); tr.setAttribute("data-i", i);
  function cell(x){ var td = el("td"); td.appendChild(x); tr.appendChild(td); return x; }
  var prev = TB.lastElementChild;
  var d = cell(el("input")); d.type = "date"; d.name = "r" + i + "_day"; d.max = S1226_TODAY; d.value = /^\\d{4}-\\d{2}-\\d{2}$/.test(p.day || "") ? p.day : ""; d.style.minWidth = "8.5em";
  var mtd = el("td"), mn = el("input"), m = el("input"); mn.setAttribute("list", "bitems"); mn.placeholder = "type a few letters…"; mn.autocomplete = "off";
  mn.setAttribute("aria-label", "Machine"); mn.style.minWidth = "12em"; m.type = "hidden"; m.name = "r" + i + "_item"; mtd.appendChild(mn); mtd.appendChild(m); tr.appendChild(mtd);
  m.value = p.item || ""; var it0 = item(m.value); mn.value = it0 ? S1226_LABEL[it0.k] : "";
  function pick(){ var v = mn.value.trim().toLowerCase(), k = S1226_KEY[v] || ""; m.value = k; mn.style.borderColor = (v && !k) ? "#B42318" : ""; mn.style.borderWidth = (v && !k) ? "2px" : ""; sync(); }
  mn.addEventListener("input", pick); mn.addEventListener("change", pick);
  var w = cell(el("input")); w.name = "r" + i + "_works"; w.value = p.works || ""; w.setAttribute("list", "bw" + i);
  var wl = el("datalist"); wl.id = "bw" + i; tr.appendChild(wl);
  var who = cell(el("input")); who.name = "r" + i + "_who"; who.value = p.who || ""; who.setAttribute("list", "bnames");
  var mtd = el("td"); var mob = el("input"); mob.name = "r" + i + "_mobile"; mob.inputMode = "tel"; mob.value = p.mobile || ""; var mk = el("span", "sub"); mtd.appendChild(mob); mtd.appendChild(mk); tr.appendChild(mtd);
  var pa = cell(el("input")); pa.name = "r" + i + "_parts"; pa.inputMode = "decimal"; pa.value = p.parts || "";
  var se = cell(el("input")); se.name = "r" + i + "_service"; se.inputMode = "decimal"; se.value = p.service || "";
  var fw = cell(el("select")); fw.name = "r" + i + "_fw"; Q.payers.forEach(function(x){ opt(fw, x[0], x[1]); });
  var hw = cell(el("select")); hw.name = "r" + i + "_mode"; opt(hw, "cash", "Cash"); opt(hw, "upi", "UPI");
  var std = el("td"); var sl = el("label", "sub"); sl.style.cssText = "color:#0B5F5F;font-weight:600;cursor:pointer"; sl.textContent = "Upload"; var sf = el("input"); sf.type = "file"; sf.name = "r" + i + "_slip"; sf.accept = "image/*,application/pdf"; sf.hidden = true; sl.appendChild(sf); std.appendChild(sl); tr.appendChild(std);
  if (prev) { var pd = prev.querySelector("input[name$=_day]"), pf = prev.querySelector("select[name$=_fw]"); if (!p.day) d.value = pd.value; fw.value = p.fw || pf.value; } else fw.value = p.fw || "clinic";
  hw.value = p.mode || "cash";
  function sync(){
    var it = item(m.value); wl.innerHTML = ""; if (it) works(it.g).forEach(function(x){ opt(wl, x, x); });
    if (it && !tr.getAttribute("data-fwset")) fw.value = it.fw;
    var kp = pbyname(who.value); mob.hidden = !!(kp && kp.mob); mk.textContent = kp && kp.mob ? kp.mob : "";
    sl.firstChild.nodeValue = sf.files && sf.files[0] ? "1 scan ✓" : "Upload"; total(); }
  m.onchange = sync; who.oninput = sync; pa.oninput = se.oninput = total; sf.onchange = sync;
  /* copy down: a date typed, or a payer chosen, fills the rows below that have none of their own */
  d.oninput = function(){ var nx = tr.nextElementSibling; while (nx) { var x = nx.querySelector("input[name$=_day]"); if (x.value && !nx.getAttribute("data-dayauto")) break; x.value = d.value; nx.setAttribute("data-dayauto", "1"); nx = nx.nextElementSibling; } };
  fw.onchange = function(){ tr.setAttribute("data-fwset", "1"); tr.removeAttribute("data-fwauto"); var nx = tr.nextElementSibling;
    while (nx) { if (nx.getAttribute("data-fwset") && !nx.getAttribute("data-fwauto")) break; nx.querySelector("select[name$=_fw]").value = fw.value; nx.setAttribute("data-fwset", "1"); nx.setAttribute("data-fwauto", "1"); nx = nx.nextElementSibling; }
    total(); };
  d.addEventListener("input", function(){ tr.removeAttribute("data-dayauto"); });
  if (p.fw) tr.setAttribute("data-fwset", "1");
  TB.appendChild(tr); $("bn").value = N; sync();
}
function total(){
  var n = 0, t = 0, by = {};
  TB.querySelectorAll("tr").forEach(function(tr){ var i = tr.getAttribute("data-i"); var r = num(B.elements["r" + i + "_parts"].value) + num(B.elements["r" + i + "_service"].value);
    if (!B.elements["r" + i + "_item"].value) return; n++; t += r; var w = Q.payword[B.elements["r" + i + "_fw"].value]; by[w] = (by[w] || 0) + r; });
  $("btot").textContent = n + " entr" + (n === 1 ? "y" : "ies") + Object.keys(by).map(function(k){ return " · " + k + " " + inr(by[k]); }).join("");
  $("bsave").textContent = "Save all " + n + " — " + inr(t);
}
if (B) {
  $("bopen").onclick = function(){ B.hidden = !B.hidden; if (!B.hidden && !TB.children.length) { for (var i = 0; i < 4; i++) addRow(); } };
  $("badd").onclick = function(){ addRow(); };
  B.onsubmit = function(){ var b = $("bsave"); if (b.disabled) return false; b.disabled = true; b.textContent = "Saving…"; return true; };
  if (Q.bpre && Q.bpre.length) { Q.bpre.forEach(function(p){ addRow(p); }); addRow(); }
}
})();
</script>{% endif %}"""


def _s1221_page(db, owner, batch_err="", batch_pre=None, batch_ok=""):
    m = s1221_model(db, owner)
    quick = may_quick(db)
    a = request.args
    open_k = ""
    mid = _int(a.get("machine") or "", 1)
    if mid:
        open_k = "a%d" % mid
    if a.get("open"):
        open_k = str(a.get("open"))[:20]
    open_g = next((x["g"] for gg in m["groups"] for x in gg["machines"] if x["k"] == open_k), "")
    sv = _int(a.get("saved") or "", 1)
    qdata = {}
    if quick:
        its = quick_items(db, owner)
        qdata = {"items": its, "groups": [[k, l, list(w)] for k, l, w in QGROUPS], "people": quick_people(db),
                 "payers": [list(p) for p in PAYERS], "payword": PAYER_WORD, "log": url_for("s1220_log"), "bpre": batch_pre or []}
    return AR.page(S1221_TPL, m=m, quick=quick, qdata=qdata, people=quick_people(db) if quick else [], open_k=open_k, open_g=open_g,
                   saved=quick_line(db, sv) if sv else None, batch_err=batch_err, batch_pre=batch_pre, batch_ok=batch_ok,
                   rs=rs, dmy=dmy, get_flashed_messages=get_flashed_messages)


def page_main():
    """The reworked page; the page as it was for ?view=list and its own filters (trade / person / place / clinic)."""
    if any(request.args.get(k) for k in S1221_LIST_ARGS):
        return _page_main_pre1221()
    db = AR.get_db()
    return _s1221_page(db, _owner(), batch_ok=request.args.get("batch_ok", "")[:80])


def _s1221_day(v):
    """A batch row's date: 'dd-mm' (this year; last year when that is ahead of today) or any form iso() takes; '' -> today."""
    s = str(v or "").strip()
    if not s:
        return ""
    mm = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})", s)
    if mm:
        t = _today()
        try:
            d = datetime.date(t.year, int(mm.group(2)), int(mm.group(1)))
        except ValueError:
            raise Refused("The date “%s” is not a date." % s[:12])
        if d > t:
            d = d.replace(year=t.year - 1)
        return d.isoformat()
    return iso(s) or ""


def _s1221_works(raw, grp):
    """'Refill, drum, roller' -> (['Refill', 'Drum', 'Other'], 'roller'): words on the machine's list ticked, the rest kept as Other."""
    allowed = QG_WORKS[grp]
    low = {w.lower(): w for w in allowed}
    ticked, other = [], []
    for part in re.split(r"[,+]", str(raw or "")):
        p = _txt(part, 60)
        if not p:
            continue
        w = low.get(p.lower())
        if w and w != "Other":
            if w not in ticked:
                ticked.append(w)
        else:
            other.append(p)
    if other:
        ticked.append("Other")
    return [w for w in allowed if w in ticked], ", ".join(other)[:120]


def post_batch():
    """Several services at once: every row through the quick log's own save (S1220); all rows or none."""
    import os as _os
    from werkzeug.datastructures import MultiDict
    db = AR.get_db()
    owner = _owner()
    if not may_quick(db):
        return QUICK_OFF, 403
    fm = request.form
    n = _int(fm.get("n") or "0", 0, 60) or 0
    items = {i["k"]: i for i in quick_items(db, owner)}
    keep = []
    for i in range(n):
        g = (lambda k, _i=i: (fm.get("r%d_%s" % (_i, k)) or "").strip())   # noqa: E731 -- each row's own reader (bound now, not at the loop's end)
        f = request.files.get("r%d_slip" % i)
        if not any(g(k) for k in ("item", "works", "who", "mobile", "parts", "service")) and not (f and f.filename):   # a copied-down date alone is an empty row
            continue
        keep.append((i, g, f))
    pre = [{k: g(k) for k in ("day", "item", "works", "who", "mobile", "parts", "service", "fw", "mode")} for _i, g, _f in keep]
    if not keep:
        return _s1221_page(db, owner, batch_err="Nothing to save — fill at least one row.", batch_pre=pre), 200
    qdir = _os.path.join(AR.UPLOAD_DIR, QSLIP_DIR)
    before = set(_os.listdir(qdir)) if _os.path.isdir(qdir) else set()
    total, by = 0.0, {}
    try:
        db.execute("SAVEPOINT rm_s1221")
        for row_no, (_i, g, f) in enumerate(keep, 1):
            try:
                it = items.get(g("item"))
                if it is None:
                    raise Refused("Pick the machine.")
                works, other = _s1221_works(g("works"), it["g"])
                who = g("who")
                pid = person_by_name(db, who) if who else None
                md = MultiDict([("item", g("item")), ("other", other), ("parts", g("parts")), ("service", g("service")),
                                ("mode", g("mode") or "cash"), ("fw", g("fw") or it["fw"]), ("day", _s1221_day(g("day")))]
                               + [("work", w) for w in works])
                if not who:
                    raise Refused("Type who did it.")
                if pid:
                    md.add("who", str(pid))
                    md.add("mobile", g("mobile"))
                else:
                    md.add("who", "new")
                    md.add("new_name", who)
                    md.add("new_mobile", g("mobile"))
                jid = quick_save(db, owner, md, {"slip": f} if (f and f.filename) else {})
                j = db.execute("SELECT final_amount, for_whom FROM rm_job WHERE id=?", (jid,)).fetchone()
                total += float(j[0] or 0)
                by[PAYER_WORD.get(j[1], j[1])] = by.get(PAYER_WORD.get(j[1], j[1]), 0.0) + float(j[0] or 0)
            except Refused as e:
                raise Refused("Row %d: %s" % (row_no, e))
        db.execute("RELEASE SAVEPOINT rm_s1221")
        sync_safe(db)
        db.commit()
        _state(db)
    except Refused as e:
        db.rollback()
        try:                                                          # the slips this batch wrote are removed with its rows
            for nm in set(_os.listdir(qdir)) - before if _os.path.isdir(qdir) else []:
                _os.remove(_os.path.join(qdir, nm))
        except OSError:
            pass
        return _s1221_page(db, owner, batch_err=str(e) + " Nothing was saved — correct it and Save all again (choose any slip again).",
                           batch_pre=pre), 200
    word = "%d entr%s — %s (%s)" % (len(keep), "y" if len(keep) == 1 else "ies", rs(total), " · ".join("%s %s" % (k, rs(v)) for k, v in by.items()))
    return redirect(url_for("s1059_rm") + "?" + urllib.parse.urlencode({"batch_ok": word}))


# the quick log's own form keeps 'back' after a refusal (one counted anchor); a save from this page comes back to this page
S1221_Q_PLACED = True                                              # S789 fold: the template below/above carries it


def page_quick_back():
    out = page_quick()
    try:
        if (request.method == "POST" and (request.form.get("back") or "") == "rm" and getattr(out, "status_code", 0) == 302
                and "saved=" in (out.headers.get("Location") or "")):
            jid = out.headers["Location"].split("saved=")[-1]
            return redirect(url_for("s1059_rm") + "?" + urllib.parse.urlencode({"open": request.form.get("item") or "", "saved": jid}))
    except Exception as ex:                                          # noqa: BLE001
        print("S1221 back: %s" % ex, file=sys.stderr)
    return out


# ==================================================================================================== S1221 end


# ====================================================================================================== S1225_RM_TILE_LINE
# Part 3 of the R&M quick log -- mock-up v3 (FINAL, D1364) https://claude.ai/artifact/Tu2kt6KQKyGKAzZFkLEKgR, board 0 'the portal
# tile', his 'Build here if possible' 06:38 IST 12-Dec-2026. The portal's 'Repair & maintenance' tile (kit S1224, the parent's file)
# carries one small line under its name, e.g. '2 unpaid . upkeep due 14-Dec'. This is where it is read:
#   GET /rm/api/tile   {"ok": true, "line": "...", "unpaid": n, "due": "yyyy-mm-dd" or ""} -- the same jobs the R&M page counts for
#         this login (the owner whole; Shavez without the Dr MK personal entries): the unpaid jobs, and the next recurring upkeep when it
#         falls within 30 days ('upkeep overdue' when it is past). Nothing to say = an empty line.
# Who: the quick log's own door (the owner; Shavez while rm.quick_on is ON; nobody else). Shavez with R&M itself off (rm.on): an
# empty line. Read only: nothing is stored, no table, no column, no setting. Re-bound at load (F-2038): init only (the address added).
# Nothing above this line changes.
K16 = "S1225"


# S789 fold: the first tile_line() was here; the one below REPLACED it (it never called it) -- removed.


def api_tile():
    db = AR.get_db()
    owner = _owner()
    if not owner and not may_see(db):
        return jsonify({"ok": True, "line": "", "unpaid": 0, "due": ""})
    try:
        return jsonify(tile_line(db, owner))
    except Exception as ex:                                          # noqa: BLE001 -- the tile without its line, and said
        print("S1225 tile line: %s" % ex, file=sys.stderr)
        return jsonify({"ok": False, "line": ""}), 500


# ==================================================================================================== S1225 end


# ====================================================================================================== S1226_RM_BATCH_PICKERS
# His words 06:46 IST 12-Dec-2026 on the R&M page's Batch entry (S1221): "date box - date picker needed, item name, I type a few
# letters and suggestions come"; and 07:04 on the portal tile's line (S1225): "Next upkeep is scooty in January?". Three changes:
#   Date    a date picker (the phone's / browser's own calendar), today the latest it offers; empty = today, as before. A date picked
#           still copies down to the rows below that have none of their own.
#   Machine a box to type in: a few letters of the machine, printer, vehicle or place and the matching names come up (its group
#           beside each); the one picked is saved exactly as before. A name typed that is on no list turns the box red and the row
#           counts as empty until it is put right.
#   Tile    the portal tile's line (GET /rm/api/tile) also reads the machines' Service-log rows (S1213: a log's 'next due' -- the
#           scooty's service is one), as the Vehicles page already does: the earliest of those and the R&M repeat jobs, within 30 days,
#           with the machine or job named ('upkeep due 09-Jan · Scooty'; 'upkeep overdue · ...' when past). Same people as before.
# The batch's server is unchanged: the same fields reach POST /rm/batch (r<i>_day as yyyy-mm-dd, r<i>_item the machine's key). Re-bound at load
# (F-2038): S1221_TPL by three counted replacements, and tile_line; if any anchor is not found exactly once the page stays as it was and says so
# in the log. Nothing above this line changes.
K17 = "S1226"
S1226_PLACED = True                                              # S789 fold: the template below/above carries it


def _s1226_short(name):
    n = str(name or "").split(" \u2014 ")[0].split(" (")[0].strip()
    return n[:28] or "a machine"


def tile_line(db, owner):
    """S1225's line with the machines' Service-log next-due dates counted too (the earliest of everything, within 30 days)."""
    t = _today()
    rows = jobs(db, owner)
    unpaid = [v for v in rows if not v["paid"]]
    cands = [(u["due"], u["title"]) for u in upkeep(db, owner, rows)[:1]]
    ms = dict(machines(db, owner))
    try:
        aids = [r[0] for r in db.execute("SELECT DISTINCT asset_id FROM service_logs WHERE asset_id IS NOT NULL")]
    except sqlite3.Error:
        aids = []
    for aid in aids:
        if aid not in ms:
            continue
        _s, d = _s1213_log_due(_s1213_logs(db, aid))
        if d:
            cands.append((d, ms[aid]))
    bits = []
    if unpaid:
        bits.append("%d unpaid" % len(unpaid))
    due, what = min(cands) if cands else ("", "")
    if due and due <= (t + datetime.timedelta(days=30)).isoformat():
        if due < t.isoformat():
            bits.append("upkeep overdue \u00b7 " + _s1226_short(what))
        else:
            try:
                bits.append("upkeep due %s \u00b7 %s" % (datetime.date.fromisoformat(due).strftime("%d-%b"), _s1226_short(what)))
            except ValueError:
                bits.append("upkeep due \u00b7 " + _s1226_short(what))
    return {"ok": True, "line": " \u00b7 ".join(bits), "unpaid": len(unpaid), "due": due}
# ==================================================================================================== S1226 end


# ====================================================================================================== S1227_RM_JOB_SIMPLE
# His words 06:46 IST 12-Dec-2026: "Job with bill estimate - check and refine, very cumbersome and confusing"; mock-up v3 board 4
# (https://claude.ai/artifact/Tu2kt6KQKyGKAzZFkLEKgR, 'Job with a bill or estimate -- simpler'), his 'Final, build here ?' 07:25.
#   /rm/job/new   the new form, in six steps on one screen:
#     1 Which machine or place?  type a few letters (the quick log's list: machines, printers, vehicles, UPS places, building) or a
#                                recent one; its place and who pays follow ('change' opens the payer)
#     2 The paper                'Scan / upload it now' (the phone's camera or a file -- it becomes a stamped paper on the desk, on
#                                this job's R&M place, read in the background as every scan is) or 'Already scanned (N waiting)'
#                                (the papers on R&M with no job yet); 'This paper is: Estimate / Bill / Receipt'
#     3 What was done?           the machine's own ticks, and 'anything more'
#     4 Done by                  recent people (the paper's supplier first when known), 'Someone else' (type to find), '+ New person'
#     5 Amount                   from the paper's printed total when it has one; change it only when the final differs (both kept)
#     6 Paid?                    Not yet / Cash / UPI / Bank
#     More (folded)              date of work (the paper's date, else today; a date picker), repeat every N months, note
#   Save -> the job card, as before. ?paper=<id> (the desk's 'make its entry', Needs attention) opens with that paper chosen;
#   ?again=<job> (Recurring upkeep's 'done again') opens with its machine, work, person and repeat; ?machine=<id> with that machine.
#   The form as it was stays one tap away: /rm/job/new?old=1 ('the full form' link at the bottom).
# The same saves underneath: _clean, make_job, link_paper, _place_paper, _confirm_line (Shavez's For whom / amount to confirm) --
# nothing new is stored, no table, no column. Every check passes before the first write; a new scan is made last (the scan app's own
# _create_intake_bill), placed on the job's R&M place and joined. Who: as the old form (the owner; Shavez while rm.on is ON).
# Re-bound at load (F-2038): init only (the address /rm/job/new re-pointed; the old page kept). Nothing above this line changes.
K18 = "S1227"
S1227_KIND = (("estimate", "Estimate"), ("bill", "Bill"), ("receipt", "Receipt"))
S1227_PAY = (("", "Not yet"), ("cash", "Cash"), ("upi", "UPI"), ("bank", "Bank"))
S1227_PAY_MODE = {"": "", "cash": "cash", "upi": "bank", "bank": "bank"}


def _s1227_items(db, owner):
    return quick_items(db, owner)


def _s1227_trade(it, works):
    if it["g"] == "building":
        tr = {BUILD_TRADE[w] for w in works if w in BUILD_TRADE}
        return tr.pop() if len(tr) == 1 and all(w in BUILD_TRADE for w in works) else "misc"
    return QG_TRADE.get(it["g"], "machine")


def _s1227_kind_of(b):
    dk = (b["doc_kind"] or "bill") if b is not None else "bill"
    return dk if dk in ("estimate", "bill", "receipt") else "bill"


def s1227_save(db, owner, form, files, again=None):
    """One job with (optionally) its paper. Every check before the first write; Refused on any gap. Returns the job id."""
    items = {i["k"]: i for i in _s1227_items(db, owner)}
    it = items.get(str(form.get("item") or ""))
    if it is None:
        raise Refused("1 · Pick the machine or place (type a few letters, then choose from the list).")
    allowed = QG_WORKS[it["g"]]
    works = [w for w in allowed if w in form.getlist("work")]
    more = _txt(form.get("more"), 200)
    if not works and not more:
        raise Refused("3 · Tick what was done (or write it under 'anything more').")
    label = [w for w in works if w != "Other"] + ([more] if more else [])
    if "Other" in works and not more:
        raise Refused("3 · Other — write in a few words what was done.")
    fw = str(form.get("fw") or it["fw"] or "clinic").strip()
    if fw not in PAYER_WORD:
        raise Refused("Paid by: Clinic, NK Pathology, Sanjeevni or Dr MK.")
    src = str(form.get("src") or "").strip()
    kind = str(form.get("kind") or "bill").strip()
    if kind not in dict(S1227_KIND):
        kind = "bill"
    paper, upload = None, None
    if src == "old":
        paper = next((b for b in loose_papers(db, owner) if b["id"] == _int(form.get("paper") or "", 1)), None)
        if paper is None:
            raise Refused("2 · Choose the paper from the list (or 'Scan / upload it now').")
    elif src == "new":
        f = files.get("paper_file") if files is not None else None
        if f is None or not (f.filename or "").strip() or "." not in f.filename:
            raise Refused("2 · Take the photo or choose the file of the paper (or pick one already scanned).")
        if f.filename.rsplit(".", 1)[1].lower() not in AR.ALLOWED_EXT:
            raise Refused("2 · That file type is not taken — a photo or a PDF.")
        upload = f
    if (paper is not None or upload is not None) and fw == "sanj":
        raise Refused("A job with a paper stays Clinic, Dr MK personal or NK Pathology — Sanjeevni papers go on the pharmacy side.")
    who = str(form.get("who") or "").strip()
    pid, ph, name = None, "", ""
    if who == "new":
        name = _txt(form.get("new_name"), 80)
        if not name:
            raise Refused("4 · Type the name of the person who did it.")
        if not str(form.get("new_mobile") or "").strip():
            raise Refused("4 · Type %s's mobile number." % name)
        ph = phone(form.get("new_mobile"))
    elif who == "find":
        nm = _txt(form.get("find_name"), 80)
        pid = person_by_name(db, nm) if nm else None
        if not pid:
            raise Refused("4 · '%s' is not a saved name — pick it from the list, or + New person." % (nm or ""))
    elif who:
        pid = _int(who, 1)
        if not (pid and person(db, pid) and person(db, pid)["active"]):
            raise Refused("4 · Pick who did it — or + New person.")
    final = _amount(form.get("final"))
    pay = str(form.get("pay") or "").strip()
    if pay not in S1227_PAY_MODE:
        raise Refused("6 · Paid? Not yet, Cash, UPI or Bank.")
    day = iso(form.get("work_date")) if str(form.get("work_date") or "").strip() else (
        (paper["bill_date"] if (paper is not None and paper["bill_date"]) else None) or _today().isoformat())
    if day > _today().isoformat():
        raise Refused("The date of work cannot be after today.")
    rep = str(form.get("repeat") or "").strip()
    if rep and not _int(rep, 1, 120):
        raise Refused("Repeat every … months: a number from 1 to 120, or leave it empty.")
    trade = _s1227_trade(it, works)
    f = {"title": " + ".join(label), "trade": trade, "place": it["place"], "what": ", ".join(label), "work_date": day,
         "person": "", "machine": str(it["id"] or ""), "for_whom": fw, "final": "" if final is None else str(final),
         "paid": S1227_PAY_MODE[pay], "paid_on": day if pay else "", "repeat": rep, "note": _txt(form.get("note"), 500)}
    fields = _clean(db, f, owner)                                     # its own checks (Refused) before any write
    # ---- every check passed: the writes
    if who == "new":
        pid = person_by_name(db, name) or add_person(db, name, [trade] if trade in TRADE_WORD else [])
    if pid and ph and ph not in {c["phone"] for c in contacts(db, pid)}:
        n = db.execute("SELECT COUNT(*) FROM rm_contact WHERE person_id=?", (pid,)).fetchone()[0]
        db.execute("INSERT INTO rm_contact(person_id, name, role, phone, sort, added_by, added_at) VALUES(?,?,?,?,?,?,?)",
                   (pid, "", "", ph, n, _who() or "system", _now()))
        _audit(db, None, "contact_added", {"person": pid, "from": "job with a paper"})
    fields["person_id"] = pid
    fields["works"] = ", ".join(works)
    jid = make_job(db, fields, owner, made_from=(paper["id"] if paper is not None else None), again_of=again)
    if it.get("bplace"):
        db.execute("UPDATE rm_job SET bplace_id=? WHERE id=?", (it["bplace"], jid))
    if upload is not None:
        bid = AR._create_intake_bill(upload, "R&M %s" % job_no(jid))   # commits: the job above is kept with it
        if not bid:
            raise Refused("2 · The paper's file could not be read — the job %s is saved without it; add the paper on its card." % job_no(jid))
        paper = _bill(db, bid)
    if paper is not None:
        if not on_rm_place(paper, fw):
            _place_paper(db, paper, fw)
            paper = _bill(db, paper["id"])
        link_paper(db, jid, paper, kind)
    conf = _confirm_line(db, jid, None, fields, owner)
    if conf:
        db.execute("UPDATE rm_job SET confirm=? WHERE id=?", (conf, jid))
    _audit(db, jid, "job_with_paper", {"src": src or "none", "kind": kind if (src or "") else "", "works": label})
    sync_safe(db)
    return jid


def _s1227_model(db, owner, form=None):
    a = request.args
    items = _s1227_items(db, owner)
    keys = {i["k"] for i in items}
    papers = []
    for b in loose_papers(db, owner)[:40]:
        papers.append({"id": b["id"], "stamp": _stamp(b), "vendor": (b["vendor"] or "supplier not read yet")[:40],
                       "day": dmy(b["bill_date"])[:5] if b["bill_date"] else "", "date": b["bill_date"] or "",
                       "amt": b["total_amount"], "kind": _s1227_kind_of(b), "who": person_by_name(db, b["vendor"]) or 0})
    pre = {"item": "", "works": [], "who": "", "paper": 0, "src": "", "repeat": "", "fw": ""}
    again = _int(a.get("again") or (form.get("again") if form else "") or "", 1)
    if again:
        o = job(db, again)
        if visible(o, owner):
            k = ("a%d" % o["asset_id"]) if o["asset_id"] else ""
            pre.update(item=k if k in keys else "", works=[w.strip() for w in (_jcol(o, "works", "") or "").split(",") if w.strip()],
                       who=str(o["person_id"] or ""), repeat=str(o["repeat_months"] or ""))
        else:
            again = None
    mid = _int(a.get("machine") or "", 1)
    if mid and ("a%d" % mid) in keys:
        pre["item"] = "a%d" % mid
    pv = _int(a.get("paper") or "", 1)
    if pv and any(p["id"] == pv for p in papers):
        pre.update(paper=pv, src="old")
    if form is not None:                                              # a refusal keeps what was typed
        pre.update(item=form.get("item") or "", works=form.getlist("work"), who=form.get("who") or "", paper=_int(form.get("paper") or "", 1) or 0,
                   src=form.get("src") or "", repeat=form.get("repeat") or "", fw=form.get("fw") or "")
    ppl = quick_people(db)
    data = {"items": items, "groups": [[k, l, list(w)] for k, l, w in QGROUPS], "recent": quick_recent(db, keys),
            "people": ppl[:4], "all_people": [p["name"] for p in ppl], "papers": papers, "pre": pre,
            "payers": [list(p) for p in PAYERS], "payword": PAYER_WORD, "today": _today().isoformat()}
    return data, again


def page_job_simple():
    if request.args.get("old"):
        return page_job_new()
    db = AR.get_db()
    owner = _owner()
    err, form = "", None
    data, again = _s1227_model(db, owner)
    if request.method == "POST":
        try:
            jid = s1227_save(db, owner, request.form, request.files, again=again)
            db.commit()
            _state(db)
            flash("Job %s made." % job_no(jid))
            return redirect(url_for("s1059_job", jid=jid))
        except Refused as e:
            db.rollback()
            err, form = str(e), request.form
            data, again = _s1227_model(db, owner, form)
    return AR.page(S1227_TPL, data=data, again=again, err=err, form=form or {}, kinds=S1227_KIND, pays=S1227_PAY, old=url_for("s1059_job_new", old=1),
                   back=url_for("s1059_rm"), log=url_for("s1220_log"))


S1227_TPL = """<style>
#rm1227{font-family:Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1C1C1C;max-width:560px;display:flex;flex-direction:column;gap:20px}
#rm1227 a{color:#0B5F5F}#rm1227 .sub{font-size:13px;color:#5A5A5A}#rm1227 h2{margin:0;font-size:20px}
#rm1227 .st{display:flex;flex-direction:column;gap:8px}#rm1227 .lb{font-size:15px;font-weight:700}
#rm1227 input[type=text],#rm1227 input[type=date],#rm1227 input[type=number],#rm1227 input:not([type]),#rm1227 select{background:#fff;border:1px solid #C9CFCF;border-radius:10px;padding:12px;font-size:16px;font-family:inherit;box-sizing:border-box;width:100%}
#rm1227 .chips{display:flex;flex-wrap:wrap;gap:8px}
#rm1227 .chip{position:relative}#rm1227 .chip input{position:absolute;opacity:0;width:1px;height:1px}
#rm1227 .chip span{display:inline-flex;align-items:center;border-radius:999px;padding:10px 14px;font-size:14px;min-height:44px;box-sizing:border-box;cursor:pointer;background:#fff;color:#1C1C1C;border:1px solid #C9CFCF}
#rm1227 .chip input:checked+span{background:#0B5F5F;color:#fff;border-color:#0B5F5F;font-weight:600}
#rm1227 .chip input:focus-visible+span{outline:2px solid #0B5F5F;outline-offset:2px}
#rm1227 .two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}#rm1227 .four{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
#rm1227 .four .chip span,#rm1227 .three .chip span{width:100%;justify-content:center}#rm1227 .three{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
#rm1227 .bx span{display:flex;align-items:center;justify-content:center;text-align:center;border-radius:10px;min-height:48px;font-size:14px;font-weight:600;background:#fff;color:#0B5F5F;border:1px dashed #0B5F5F;cursor:pointer;padding:6px}
#rm1227 .bx input:checked+span{background:#0B5F5F;color:#fff;border-style:solid}
#rm1227 .plist{display:flex;flex-direction:column;background:#fff;border:1px solid #DDE2E2;border-radius:12px}
#rm1227 .plist label{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:12px 14px;border-bottom:1px solid #EEF1F1;font-size:14px;min-height:46px;cursor:pointer}
#rm1227 .plist label:has(input:checked){background:#E6F2F2;color:#0B5F5F}#rm1227 .plist input{width:auto;accent-color:#0B5F5F}
#rm1227 details.more{background:#fff;border:1px solid #DDE2E2;border-radius:12px}#rm1227 details.more>summary{list-style:none;cursor:pointer;display:flex;justify-content:space-between;padding:13px 14px;min-height:46px;font-size:14px;box-sizing:border-box}
#rm1227 details.more>summary::-webkit-details-marker{display:none}#rm1227 details.more>summary b::before{content:"\\25B8  "}#rm1227 details.more[open]>summary b::before{content:"\\25BE  "}
#rm1227 .mv{display:flex;flex-direction:column;gap:10px;padding:0 14px 14px}#rm1227 .mv label{display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600}
#rm1227 .save{background:#0B5F5F;color:#fff;border:0;border-radius:12px;padding:15px;font-size:17px;font-weight:700;min-height:52px;font-family:inherit;cursor:pointer}
#rm1227 .bad{background:#FDECEC;border:1px solid #F3B8B8;color:#8F1D1D;border-radius:10px;padding:10px 12px;font-size:14px}
#rm1227 .hd{background:#0B5F5F;color:#fff;border-radius:12px;padding:14px 16px}#rm1227 .hd h2{color:#fff}#rm1227 .hd .sub{color:#E6F2F2}
#rm1227 .two .bx{display:flex}#rm1227 .two .bx span{flex:1;height:100%;box-sizing:border-box}
#rm1227 .st.need{border-left:4px solid #B42318;padding-left:10px}
</style>
<div id=rm1227>
<p style="margin:0"><a href="{{back}}">‹ Repair &amp; maintenance</a></p>
<div class=hd><h2>Job with a bill or estimate{% if again %} — done again{% endif %}</h2><div class=sub>For bigger work that comes with a paper. Small services: <a href="{{log}}" style="color:#fff;text-decoration:underline">Log a service</a>.</div></div>
{% if err %}<div class=bad>{{err}}</div>{% endif %}
<form method=post enctype=multipart/form-data id=jf style="display:flex;flex-direction:column;gap:20px">
{% if again %}<input type=hidden name=again value="{{again}}">{% endif %}
<div class=st data-n=1><div class=lb>1 · Which machine or place?</div>
<input id=mn list=jitems placeholder="type a few letters…" autocomplete=off aria-label="Machine or place"><input type=hidden name=item id=mk>
<datalist id=jitems></datalist>
<div class=chips id=rec></div>
<div class=sub id=pl>—</div>
<select name=fw id=fw hidden aria-label="Paid by"></select></div>
<div class=st data-n=2><div class=lb>2 · The paper</div>
<div class=two><label class="chip bx"><input type=radio name=src value=new id=srcn><span>Scan / upload it now</span></label>
<label class="chip bx"><input type=radio name=src value=old id=srco><span>Already scanned ({{data.papers|length}} waiting)</span></label></div>
<input type=file name=paper_file id=pf accept="image/*,application/pdf" hidden>
<div class=sub id=pfw hidden></div>
<div class=plist id=pls hidden>{% for p in data.papers %}<label><span><input type=radio name=paper value="{{p.id}}" data-amt="{{'' if p.amt is none else ('%g' % p.amt)}}" data-kind="{{p.kind}}" data-date="{{p.date}}" data-who="{{p.who}}" data-vendor="{{p.vendor}}"> {{p.stamp}} · {{p.vendor}}{% if p.day %} · {{p.day}}{% endif %}</span><b>{{'' if p.amt is none else ('Rs %s' % ('{:,.0f}'.format(p.amt)))}}</b></label>
{% else %}<div class=sub style="padding:12px 14px">No paper is waiting on R&amp;M — use 'Scan / upload it now'.</div>{% endfor %}</div>
<div class=sub>This paper is:</div>
<div class=three>{% for k, w in kinds %}<label class=chip><input type=radio name=kind value="{{k}}"{{' checked' if k == (form.get('kind') or 'bill')}}><span>{{w}}</span></label>{% endfor %}</div></div>
<div class=st data-n=3><div class=lb>3 · What was done? <span class=sub style="font-weight:400">(tick all that apply)</span></div>
<div class=chips id=wk></div>
<input name=more placeholder="anything more (optional)" aria-label="Anything more" value="{{form.get('more') or ''}}"></div>
<div class=st data-n=4><div class=lb>4 · Done by</div>
<div class=chips id=ppl></div>
<div id=fnd hidden><input name=find_name list=jppl placeholder="type a name…" autocomplete=off aria-label="Name" value="{{form.get('find_name') or ''}}"><datalist id=jppl>{% for n in data.all_people %}<option value="{{n}}">{% endfor %}</datalist></div>
<div class=two id=nw hidden><input name=new_name placeholder=Name aria-label=Name value="{{form.get('new_name') or ''}}"><input name=new_mobile placeholder=Mobile inputmode=tel aria-label=Mobile value="{{form.get('new_mobile') or ''}}"></div>
<div class=sub id=wl></div></div>
<div class=st data-n=5><div class=lb>5 · Amount</div>
<input name=final id=fa inputmode=decimal aria-label="Final amount" value="{{form.get('final') or ''}}" style="font-size:17px;font-weight:600">
<div class=sub id=al>The amount on the paper.</div></div>
<div class=st data-n=6><div class=lb>6 · Paid?</div>
<div class=four>{% for k, w in pays %}<label class=chip><input type=radio name=pay value="{{k}}"{{' checked' if k == (form.get('pay') or '')}}><span>{{w}}</span></label>{% endfor %}</div></div>
<details class=more{{' open' if (form.get('repeat') or form.get('note') or form.get('work_date')) else ''}}><summary><b>More</b><span class=sub>date · repeat · note</span></summary><div class=mv>
<label>Date of work <span class=sub id=dl style="font-weight:400">(from the paper; else today)</span><input type=date name=work_date id=wd max="{{data.today}}" value="{{form.get('work_date') or ''}}"></label>
<label>Repeat every … months<input name=repeat inputmode=numeric placeholder="empty = no repeat" value="{{data.pre.repeat}}"></label>
<label>Note<input name=note value="{{form.get('note') or ''}}"></label></div></details>
<button class=save id=sv>Save job</button>
<div class=sub>An estimate now, the bill later: save it with the estimate. When the bill comes, open the job and add the bill — counted once.</div>
<div class=sub><a href="{{old}}">the full form (every field)</a></div>
</form></div>
<script>
(function(){
var D = {{ data|tojson }}, P = D.pre;
function $(i){ return document.getElementById(i); }
function el(t, c, x){ var e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; }
function inr(n){ return "Rs " + Math.round(n).toLocaleString("en-IN"); }
var byk = {}, byn = {}, glab = {};
D.groups.forEach(function(g){ glab[g[0]] = g[1]; });
var dl = $("jitems");
D.groups.forEach(function(g){ D.items.forEach(function(it){ if (it.g !== g[0]) return; var nm = it.name; if (byn[nm.toLowerCase()]) nm = it.name + " (" + g[1] + ")";
  byn[nm.toLowerCase()] = it.k; it.label = nm; byk[it.k] = it; var o = el("option"); o.value = nm; o.label = g[1]; dl.appendChild(o); }); });
D.payers.forEach(function(p){ var o = el("option", "", "Paid by " + p[1]); o.value = p[0]; $("fw").appendChild(o); });
function chip(box, name, val, label, on, type){ var l = el("label", "chip"), i = el("input"); i.type = type || "radio"; i.name = name; i.value = val; i.checked = !!on; var s = el("span", "", label); l.appendChild(i); l.appendChild(s); box.appendChild(l); return i; }
var fwset = !!P.fw;
function setItem(k){
  var it = byk[k]; $("mk").value = it ? k : ""; if (it) $("mn").value = it.label;
  $("mn").style.borderColor = ($("mn").value.trim() && !it) ? "#B42318" : ""; $("mn").style.borderWidth = ($("mn").value.trim() && !it) ? "2px" : "";
  if (it && !fwset) $("fw").value = it.fw;
  $("pl").innerHTML = ""; if (it) { $("pl").appendChild(document.createTextNode((it.place ? it.place + " · " : "") + "paid by " + (D.payword[$("fw").value] || "") + " · "));
    var ch = el("a", "", "change"); ch.href = "#"; ch.onclick = function(e){ e.preventDefault(); $("fw").hidden = false; ch.remove(); }; $("pl").appendChild(ch); }
  var had = {}; $("wk").querySelectorAll("input:checked").forEach(function(x){ had[x.value] = 1; });
  $("wk").innerHTML = ""; var g = it ? D.groups.find(function(x){ return x[0] === it.g; }) : null;
  (g ? g[2] : []).forEach(function(w){ chip($("wk"), "work", w, w, had[w] || P.works.indexOf(w) >= 0, "checkbox"); });
  $("rec").querySelectorAll("input").forEach(function(x){ x.checked = x.value === k; });
}
D.recent.forEach(function(k){ var it = byk[k]; if (!it) return; var i = chip($("rec"), "_rec", k, it.name.split(" — ")[0], false); i.onchange = function(){ fwset = false; setItem(k); }; });
$("mn").addEventListener("input", function(){ var k = byn[$("mn").value.trim().toLowerCase()] || ""; fwset = false; setItem(k); });
$("fw").onchange = function(){ fwset = true; var k = $("mk").value; var keep = $("fw").value; setItem(k); $("fw").value = keep; $("fw").hidden = false; };
function people(sel){
  $("ppl").innerHTML = "";
  D.people.forEach(function(p){ chip($("ppl"), "who", String(p.id), p.name, String(p.id) === String(sel)).onchange = whoLine; });
  chip($("ppl"), "who", "find", "Someone else", sel === "find").onchange = whoLine;
  chip($("ppl"), "who", "new", "+ New person", sel === "new").onchange = whoLine; whoLine();
}
function whoLine(){
  var v = ($("ppl").querySelector("input:checked") || {}).value || ""; $("fnd").hidden = v !== "find"; $("nw").hidden = v !== "new";
  var p = D.people.find(function(x){ return String(x.id) === v; }); $("wl").textContent = p ? (p.mob ? "Mobile " + p.mob + " — already saved" : "No mobile saved yet") : "";
}
function src(){
  var s = ($("jf").querySelector("input[name=src]:checked") || {}).value || "";
  $("pls").hidden = s !== "old"; $("pf").hidden = s !== "new";
  if (s === "new" && !$("pf").files.length && !src.asked) { src.asked = 1; $("pf").click(); }
  $("pfw").hidden = s !== "new"; $("pfw").textContent = $("pf").files.length ? ("1 file ✓ " + $("pf").files[0].name) : "Take the photo or choose the file";
}
$("srcn").onchange = function(){ src.asked = 0; src(); }; $("srco").onchange = src; $("pf").onchange = src;
$("pls").querySelectorAll("input").forEach(function(r){ r.onchange = function(){
  var a = r.getAttribute("data-amt"); if (a) { $("fa").value = Number(a).toLocaleString("en-IN"); $("al").textContent = "From the paper (" + inr(Number(a)) + "). Change it only if the final amount differs — both stay visible."; }
  var k = r.getAttribute("data-kind"); var kr = $("jf").querySelector("input[name=kind][value=" + k + "]"); if (kr) kr.checked = true;
  var d = r.getAttribute("data-date"); if (d && !$("wd").value) { $("wd").value = d; }
  var w = r.getAttribute("data-who"); if (w && w !== "0" && !$("ppl").querySelector("input:checked")) {
    if (!D.people.some(function(p){ return String(p.id) === w; })) { D.people.unshift({id: parseInt(w, 10), name: r.getAttribute("data-vendor"), mob: ""}); } people(w); }
  sv(); }; });
function sv(){ var a = parseFloat(String($("fa").value).replace(/[^0-9.]/g, "")); var pay = ($("jf").querySelector("input[name=pay]:checked") || {}).value || "";
  $("sv").textContent = "Save job" + (a > 0 ? " — " + inr(a) : "") + (pay ? "" : " (unpaid)"); }
$("fa").addEventListener("input", sv); $("jf").querySelectorAll("input[name=pay]").forEach(function(x){ x.onchange = sv; });
$("jf").onsubmit = function(){ var b = $("sv"); if (b.disabled) return false; b.disabled = true; b.textContent = "Saving…"; return true; };
// start
if (P.fw) { $("fw").value = P.fw; $("fw").hidden = false; }
setItem(P.item || "");
if (P.src) { var s = $("jf").querySelector("input[name=src][value=" + P.src + "]"); if (s) s.checked = true; }
if (P.paper) { var pr = $("pls").querySelector("input[value='" + P.paper + "']"); if (pr) { pr.checked = true; pr.onchange(); } }
src.asked = 1; src();
people(P.who); sv();
var E = {{ err|tojson }}, mm = /^(\\d) \u00b7/.exec(E || ""); if (mm) { var st = document.querySelector("#rm1227 .st[data-n='" + mm[1] + "']"); if (st) { st.classList.add("need"); st.scrollIntoView({block: "center"}); } }
})();
</script>"""


def init(ar):
    """Called once, at the foot of asset_register.py (the S1059 block).
    S789 fold: every layer of it written once below, in the order they ran."""
    global AR, MOUNTED
    AR = ar
    if not ensure_at_mount(ar.DB_PATH):                               # its tables not made (the database stayed locked): not mounted --
        return VERSION                                                # the app runs exactly as before until the next start
    app, cr = ar.app, ar.checker_required
    try:                                                              # S1068: at start, the Renewals list brought level (idempotent)
        _c = sqlite3.connect(ar.DB_PATH, timeout=3)
        _c.row_factory = sqlite3.Row
        try:
            if _ro() is not None and sync_safe(_c):
                _c.commit()
        finally:
            _c.close()
    except Exception as _ex:                                          # noqa: BLE001 -- 'locked' at a busy start: the next save levels it
        print("S1068 start sync: %s" % _ex, file=sys.stderr)
    app.add_url_rule("/rm", "s1059_rm", cr(_gate(page_main)))
    app.add_url_rule("/rm/job/new", "s1059_job_new", cr(_gate(page_job_new)), methods=["GET", "POST"])
    app.add_url_rule("/rm/job/<int:jid>", "s1059_job", cr(_gate(page_job)), methods=["GET", "POST"])
    app.add_url_rule("/rm/join", "s1059_join", cr(_gate(post_join)), methods=["POST"])
    app.add_url_rule("/rm/job/<int:jid>/void", "s1059_void", cr(_gate(_owner_only(post_void))), methods=["POST"])
    app.add_url_rule("/rm/people", "s1059_people", cr(_gate(page_people)), methods=["GET", "POST"])
    app.add_url_rule("/rm/people/<int:pid>", "s1059_person", cr(_gate(page_person)), methods=["GET", "POST"])
    app.add_url_rule("/rm/tap", "s1059_tap", cr(_gate(post_tap)), methods=["POST"])
    app.add_url_rule("/rm/view", "s1059_view", cr(_gate(_owner_only(page_view))))
    app.add_url_rule("/rm/fuel", "s1072_fuel", cr(page_fuel), methods=["GET", "POST"])     # S1072: owner / Shavez; gated inside (may_fuel)
    app.add_url_rule("/rm/fuel/slip/<int:fid>", "s1072_slip", cr(_gate(fuel_slip)))
    app.add_url_rule("/rm/fuel/<int:fid>/void", "s1072_void", cr(_gate(_owner_only(fuel_void))), methods=["POST"])
    app.add_url_rule("/rm/fuel/<int:fid>/scan", "s1077_scan", cr(fuel_scan))                                   # S1077: the slip by the scanner
    app.add_url_rule("/rm/fuel/<int:fid>/slip", "s1077_slip", cr(fuel_slip_add), methods=["POST"])
    MOUNTED = True
    # was the layer over _init_s1059: S1059's mount, then the vehicles' pages (only when S1059 mounted).
    app, cr = ar.app, ar.checker_required
    try:
        app.add_url_rule("/rm/vehicles", "s1120_vehicles", cr(_gate(page_vehicles)))
        app.add_url_rule("/rm/vehicles/add", "s1120_add", cr(_gate(_owner_only(post_vadd))), methods=["POST"])
        app.add_url_rule("/rm/vehicles/fuel/slip/<int:fid>", "s1120_slip", cr(_gate(vfuel_slip)))
        app.add_url_rule("/rm/vehicles/fuel/<int:fid>/void", "s1120_void", cr(_gate(_owner_only(vfuel_void))), methods=["POST"])
        app.add_url_rule("/rm/vehicles/<vkey>", "s1120_vehicle", cr(_gate(page_vehicle)))
    except Exception as ex:                                          # noqa: BLE001
        print("S1120 vehicles NOT mounted: %s" % ex, file=sys.stderr)
    # was the layer over _init_s1120: S1120's mount, then the staff screen (only when R&M mounted).
    app, cr = ar.app, ar.checker_required
    try:
        app.add_url_rule("/rm/vehicles/log", "s1124_log", cr(page_staff), methods=["GET", "POST"])        # owner / Shavez; gated inside
        app.add_url_rule("/rm/vehicles/fuel/<int:fid>/scan", "s1124_scan", cr(staff_scan))
        app.add_url_rule("/rm/vehicles/fuel/<int:fid>/slipadd", "s1124_slipadd", cr(staff_slip_add), methods=["POST"])
        app.add_url_rule("/rm/vehicles/staffswitch", "s1124_switch", cr(_owner_only(post_staff_switch)), methods=["POST"])
    except Exception as ex:                                          # noqa: BLE001
        print("S1124 staff screen NOT mounted: %s" % ex, file=sys.stderr)
    # was the layer over _init_s1124: S1124's mount, then the tracker door (only when R&M mounted). The door carries no login: the token is its gate.
    try:
        ar.app.add_url_rule("/rm/vehicles/api/tracker", "s1126_tracker", api_tracker, methods=["POST"])
    except Exception as ex:                                          # noqa: BLE001
        print("S1126 tracker door NOT mounted: %s" % ex, file=sys.stderr)
    # was the layer over _init_s1126: S1126's mount chain, then the six doors re-registered for reception (only when R&M mounted).
    try:
        for ep, name in S1150_DOORS:
            fn = globals().get(name)
            if ep in ar.app.view_functions and fn is not None:
                ar.app.view_functions[ep] = _s1150_door(fn)
                S1150_OPENED.append(ep)
    except Exception as ex:                                          # noqa: BLE001
        print("S1150 doors NOT opened: %s" % ex, file=sys.stderr)
    # was the layer over _init_pre1213: S1059's init (its start sync now carries the service logs too), then the machine page's block and the after-save sync.
    try:
        am = sys.modules.get("asset_machine")
        if am is not None and getattr(am, "MOUNTED", False) and hasattr(am, "sections") and not getattr(am.sections, "s1213", False):
            am.sections = _s1213_sections(am.sections)
        ar.app.after_request(_s1213_after)
    except Exception as ex:                                          # noqa: BLE001
        print("S1213 mount: %s" % ex, file=sys.stderr)
    # was the layer over _init_pre1220: Every earlier mount, then the quick log's five addresses (only when R&M mounted).
    app = ar.app
    try:
        app.add_url_rule("/rm/log", "s1220_log", _quick_door(page_quick), methods=["GET", "POST"])
        app.add_url_rule("/rm/log/switch", "s1220_switch", ar.checker_required(_owner_only(post_quick_switch)), methods=["POST"])
        app.add_url_rule("/rm/log/<int:jid>/scan", "s1220_scan", _quick_door(quick_scan))
        app.add_url_rule("/rm/log/<int:jid>/slip", "s1220_slipadd", _quick_door(quick_slip_add), methods=["POST"])
        app.add_url_rule("/rm/log/<int:jid>/slip/view", "s1220_slip", ar.checker_required(quick_slip))
    except Exception as ex:                                          # noqa: BLE001
        print("S1220 quick log NOT mounted: %s" % ex, file=sys.stderr)
    # was the layer over _init_pre1223: Every earlier mount; then the UPS rule at start and after the Batteries page makes a place (only when R&M mounted).
    try:
        _c = sqlite3.connect(ar.DB_PATH, timeout=3)
        _c.row_factory = sqlite3.Row
        try:
            ensure(_c)
            if _s1223_ups_safe(_c):
                _c.commit()
        finally:
            _c.close()
    except Exception as ex:                                          # noqa: BLE001 -- 'locked' at a busy start: the next place made levels it
        print("S1223 start: %s" % ex, file=sys.stderr)
    try:
        B = _bmod()
        if B is not None and hasattr(B, "auto_places") and not getattr(B.auto_places, "s1223", False):
            _ap = B.auto_places

            def auto_places(db):
                n = _ap(db)
                try:
                    if _s1223_ups_safe(db):
                        db.commit()
                except Exception as ex:                              # noqa: BLE001
                    print("S1223 after places: %s" % ex, file=sys.stderr)
                return n
            auto_places.s1223 = True
            B.auto_places = auto_places
    except Exception as ex:                                          # noqa: BLE001
        print("S1223 batteries hook: %s" % ex, file=sys.stderr)
    # was the layer over _init_pre1221: Every earlier mount, then the batch's address and the quick log's door re-pointed (only when R&M mounted).
    try:
        ar.app.add_url_rule("/rm/batch", "s1221_batch", ar.checker_required(_gate(post_batch)), methods=["POST"])
        if "s1220_log" in ar.app.view_functions:
            ar.app.view_functions["s1220_log"] = _quick_door(page_quick_back)
    except Exception as ex:                                          # noqa: BLE001
        print("S1221 page NOT mounted: %s" % ex, file=sys.stderr)
    # was the layer over _init_pre1225: Every earlier mount, then the tile's line (only when R&M mounted).
    try:
        ar.app.add_url_rule("/rm/api/tile", "s1225_tile", _quick_door(api_tile))
    except Exception as ex:                                          # noqa: BLE001
        print("S1225 tile line NOT mounted: %s" % ex, file=sys.stderr)
    # was the layer over _init_pre1227: Every earlier mount, then /rm/job/new re-pointed to the simpler form (the old one at ?old=1); only when R&M mounted.
    try:
        if "s1059_job_new" in ar.app.view_functions:
            ar.app.view_functions["s1059_job_new"] = ar.checker_required(_gate(page_job_simple))
    except Exception as ex:                                          # noqa: BLE001
        print("S1227 job form NOT mounted: %s" % ex, file=sys.stderr)
    return VERSION
# ==================================================================================================== S1227 end


# ====================================================================================================== S1228_RM_UPKEEP_LOGS
# His words 08:42 IST 12-Dec-2026 on the R&M page's Recurring upkeep (https://followup.dr-manoj.in/scanapp/rm?view=list#rmupkeep):
# "it also doesn't show scooty dec job done and 9th January due". The scooty's December service sits on its Service log (S1213:
# a log's 'next due'), which the portal tile (S1226) and the Vehicles page read but Recurring upkeep did not. Now:
#   Recurring upkeep (the list view)   a second table under the R&M repeat jobs -- 'From the machines' service logs': each machine
#        whose newest log names a next due: the service, the machine, last done, next due (overdue marked), done by, and 'Log the
#        next one' (opens that machine on the R&M page, its '+ Log a service' there). The count in the heading includes them.
#   The R&M page                        'Needs attention' lists a service-log due within 30 days ('Upkeep due 09-01 . Scooty ...');
#        the Recurring upkeep tile counts them and shows the earliest next date.
# Same people as before (Shavez never sees Dr MK's own machines). Read only: nothing stored. Re-bound at load (F-2038): MAIN_TPL by two
# counted replacements (an anchor not found once = the section as it was, said in the log), _ctx (one name added) and s1221_model.
# Nothing above this line changes.
K19 = "S1228"


def s1228_log_upkeep(db, owner):
    """[{aid, name, what, last, due, by, href}] -- each visible machine whose newest log naming a next due names one; earliest first."""
    ms = dict(machines(db, owner))
    out = []
    try:
        aids = [r[0] for r in db.execute("SELECT DISTINCT asset_id FROM service_logs WHERE asset_id IS NOT NULL")]
    except sqlite3.Error:
        return out
    for aid in aids:
        if aid not in ms:
            continue
        logs = _s1213_logs(db, aid)
        s, d = _s1213_log_due(logs)
        if not d:
            continue
        out.append({"aid": aid, "name": ms[aid], "what": _s1213_log_what(s), "last": max((r["log_date"] or "") for r in logs), "due": d,
                    "by": (s["done_by"] or "").strip(), "href": url_for("s1059_rm") + "?machine=%d" % aid})
    out.sort(key=lambda x: (x["due"], x["name"]))
    return out


S1228_PLACED = True                                              # S789 fold: the template below/above carries it


def _ctx():
    c = _ctx_pre1228()

    def lu():
        try:
            return s1228_log_upkeep(AR.get_db(), _owner())
        except Exception as ex:                                      # noqa: BLE001 -- the section as it was, and said
            print("S1228 service-log upkeep: %s" % ex, file=sys.stderr)
            return []
    c["s1228_lu"] = lu
    return c


def s1221_model(db, owner):
    """S1221's model, with the machines' service-log next-due dates in Needs attention (within 30 days) and the Recurring upkeep tile."""
    m = _s1221_model_pre1228(db, owner)
    try:
        lu = s1228_log_upkeep(db, owner)
        t = _today()
        soon = (t + datetime.timedelta(days=30)).isoformat()
        due = [x for x in lu if x["due"] <= soon]
        for x in due:
            m["need"].append({"text": "Upkeep %s %s · %s — %s (service log)" % ("overdue since" if x["due"] < t.isoformat() else "due",
                                                                                        dmy(x["due"])[:5], x["name"], x["what"]),
                              "href": x["href"], "act": "log the next one"})
        if due and "upkeep due" not in (m.get("need_sub") or ""):
            m["need_sub"] = " · ".join([b for b in [m.get("need_sub") or ""] if b] + ["upkeep due %s" % dmy(due[0]["due"])[:5]])
        if lu:
            up = upkeep(db, owner, jobs(db, owner))
            m["up_n"] = len(up) + len(lu)
            m["up_next"] = dmy(min([u["due"] for u in up[:1]] + [lu[0]["due"]]))[:5]
    except Exception as ex:                                          # noqa: BLE001 -- the page as it was, and said
        print("S1228 needs attention: %s" % ex, file=sys.stderr)
    return m


# ==================================================================================================== S1228 end


# ====================================================================================================== S1372_RM_CONSOLE_UPKEEP
# His words 07:36 IST 15-Dec-2026 on his console's R&M line (the parent's parent_S710_scanapp_rm_line): it named the Genset's service of
# May 2027 while the scooty's upkeep is due 09-Jan, and "Renewals should also come here". The line read only the repeating jobs; the
# scooty's date sits on its Service log (S1213), as the tile (S1226) and the R&M page (S1228) already know. Now:
#   'next upkeep' = the EARLIEST of the repeating jobs and the machines' service logs ('upkeep overdue' when it is past);
#   + 'next renewal' = the nearest open item of the Renewals list (R&M's own upkeep items left out: they are the line's first half).
# Read only. The parent's console loads this file by path and calls console_line(db) on a read-only connection, as before.
# Re-bound at load (F-2038): console_line only. Any fault: the line as it was. Nothing above this line changes.
K20 = "S1372"


def s1372_next_upkeep(db, rows):
    """(due iso, what) of the earliest next upkeep -- a repeating job's or a service log's; ('', '') when there is none."""
    c = [(u["due"], u["title"]) for u in upkeep(db, True, rows)[:1]]
    ms = dict(machines(db, True))
    for aid in [r[0] for r in db.execute("SELECT DISTINCT asset_id FROM service_logs WHERE asset_id IS NOT NULL")]:
        if aid in ms:
            s, d = _s1213_log_due(_s1213_logs(db, aid))
            if d:
                c.append((d, _s1226_short(ms[aid]) + " service"))
    return min(c) if c else ("", "")


# S789 fold: the first s1372_next_renewal(), bound once under the name the layer after it calls
def _next_renewal_pre1415(db):
    r = db.execute("SELECT what, expires_on FROM renewal_item WHERE closed=0 AND COALESCE(source,'') NOT IN ('rm','rm_log') AND COALESCE(expires_on,'')<>'' "
                   "ORDER BY expires_on, what LIMIT 1").fetchone()
    return (r["expires_on"], r["what"]) if r is not None else ("", "")


def console_line(db):
    """'R&M: 0 open . Rs 0 unpaid . next upkeep Scooty service 09-01-2027 . next renewal Fire NOC 20-12-2026'. '' on any error."""
    try:
        rows = jobs(db, True)
        un = [v for v in rows if not v["paid"]]
        t = _today().isoformat()
        out = "R&M: %d open · %s unpaid" % (len(un), rs(sum(v["spend"] for v in un)))
        for word, f in (("upkeep", lambda: s1372_next_upkeep(db, rows)), ("renewal", lambda: s1372_next_renewal(db))):
            try:
                due, what = f()
            except sqlite3.Error:                                    # a table not there: that half is left out
                continue
            if due:
                w = str(what or "").strip()
                out += " · %s %s %s" % ((word + " overdue") if due < t else ("next " + word), (w[:47] + "…") if len(w) > 48 else w, dmy(due))
        return out
    except Exception:                                                # noqa: BLE001
        return _console_line_pre1372(db)
# ==================================================================================================== S1372 end


# ====================================================================================================== S1415_AMC_FROM_PAPER (rm.py)
# S1415 (Scan App S713, 16-Dec-2026; his "Fix both" 15:00). S1372's 'next renewal' on his console read the Renewals list only; a
# machine's AMC, CMC or insurance lives on the machine's own Cover history and was never in it. Now the nearer of the two is named
# ('Mini VIDAS AMC'). Of one machine only the cover that runs longest counts (the new year replaces the old); a warranty is not a
# renewal; a cover that ended more than 60 days ago is a decision taken, not a reminder. Read only; any fault: the line as it was.
K21 = "S1415"
COVER_GONE_DAYS = 60


def s1415_cover_name(name):
    """'Lab (NK) — Mini VIDAS' -> 'Mini VIDAS'; 'X-ray — FDR detector panel (Fujifilm ...)' -> 'FDR detector panel'."""
    n = str(name or "").split(" — ")[-1].split(" (")[0].strip()
    return n[:34] or "a machine"


def s1415_next_cover(db):
    import datetime as _d
    ms = dict(machines(db, True))
    best = {}
    for r in db.execute("SELECT c.asset_id, c.kind, c.till_day FROM asset_cover c JOIN assets a ON a.id=c.asset_id AND a.created_at=c.asset_created_at "
                        "WHERE c.voided_at='' AND c.kind IN ('amc','cmc','insurance') AND COALESCE(c.till_day,'')<>''"):
        if r[0] in ms:
            k = (r[0], "insurance" if r[1] == "insurance" else "service")
            if k not in best or r[2] > best[k][0]:
                best[k] = (r[2], r[1])
    lo = (_today() - _d.timedelta(days=COVER_GONE_DAYS)).isoformat()
    c = [(t, "%s %s" % (s1415_cover_name(ms[k[0]]), "insurance" if kd == "insurance" else kd.upper())) for k, (t, kd) in best.items() if t >= lo]
    return min(c) if c else ("", "")


def s1372_next_renewal(db):                                          # noqa: F811 -- S1415: the machines' covers too
    a = _next_renewal_pre1415(db)
    try:
        b = s1415_next_cover(db)
    except Exception:                                                # noqa: BLE001 -- no cover table, or a fault: the list alone
        b = ("", "")
    c = [x for x in (a, b) if x[0]]
    return min(c) if c else ("", "")
# ==================================================================================================== S1415 end


if __name__ == "__main__":
    # the installer's data steps:  python3 rm.py --ensure <assets.db>   |   python3 rm.py --first <assets.db> [--dry]
    if len(sys.argv) >= 3 and sys.argv[1] == "--ensure":
        c = sqlite3.connect(sys.argv[2], timeout=20)
        try:
            ensure(c)
        finally:
            c.close()
        print("rm %s: tables ready (%s)" % (VERSION, ", ".join(TABLES)))
    elif len(sys.argv) >= 3 and sys.argv[1] == "--genset":
        c = sqlite3.connect(sys.argv[2], timeout=20)
        c.row_factory = sqlite3.Row
        try:
            ensure(c)
            print(setup_genset(c))
            c.commit()
        finally:
            c.close()
    elif len(sys.argv) >= 3 and sys.argv[1] == "--sync":
        # the installer's step: run beside the app (the real app loaded, so renewals_one is mounted), the Renewals list brought level
        import os
        os.environ["ASSETS_DB"] = sys.argv[2]
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import asset_register as _a                                   # noqa: F401
        M = sys.modules.get("rm")
        if M is None or not getattr(M, "MOUNTED", False) or M._ro() is None:
            print("renewals sync NOT run: rm.py or renewals_one.py not mounted")
        else:
            c = sqlite3.connect(sys.argv[2], timeout=20)
            c.row_factory = sqlite3.Row
            try:
                M.ensure(c)
                k = M.sync_safe(c)
                c.commit()
                M._state(c)
                n = c.execute("SELECT COUNT(*) FROM rm_renewal r JOIN renewal_item i ON i.id=r.item_id WHERE r.voided_at='' AND i.closed=0").fetchone()[0]
                print("renewals sync: %d made or renewed now . %d R&M upkeep item(s) open on the Renewals list" % (k, n))
            finally:
                c.close()
    elif len(sys.argv) >= 3 and sys.argv[1] == "--vehicles":
        # S1120's data step, beside the app (the REAL app loaded): the five vehicles' records and rows, once each
        import os
        os.environ["ASSETS_DB"] = sys.argv[2]
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import asset_register                                         # noqa: F401
        M = sys.modules.get("rm")
        if M is None or not getattr(M, "MOUNTED", False) or not hasattr(M, "seed_vehicles"):
            print("vehicles NOT set up: rm.py is not mounted in the app -- nothing written")
        else:
            print(M.seed_vehicles(sys.argv[2], dry="--dry" in sys.argv))
    elif len(sys.argv) >= 3 and sys.argv[1] == "--first":
        # run beside the app (cwd /root/assetapp, ASSETS_DB = the database): the REAL app is loaded, which mounts the module
        # 'rm' (this file) with every part -- its first_entries runs, not this __main__ copy
        import os
        os.environ["ASSETS_DB"] = sys.argv[2]                       # the app opens exactly the database the checks read
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import asset_register                                         # noqa: F401
        M = sys.modules.get("rm")
        if M is None or not getattr(M, "MOUNTED", False):
            print("first entries NOT made: rm.py is not mounted in the app -- nothing written")
        else:
            print(M.first_entries(sys.argv[2], dry="--dry" in sys.argv))
    else:
        print(__doc__)
