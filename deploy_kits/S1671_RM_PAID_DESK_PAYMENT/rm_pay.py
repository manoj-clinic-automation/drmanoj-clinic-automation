"""rm_pay.py -- S1671_RM_PAID_DESK_PAYMENT (F-1956, its first half), the Scan App's own file.

An R&M job marked Paid writes the sorting desk's own payment record for its paper(s): ONE paper_payment with one
paper_payment_bill per paper, each carrying the paper's fingerprint (S557), written and changed only through the desk's own
functions (sorting_desk.record_payment / _s560_update_payment), its ref the job's number (RM-000n). The papers paid: the job's
bills, else its estimates (as R&M's printed total reads them). The amount: what the job says was paid (its final amount, else the
printed total), each paper given no more than it still owes. Never a second: a paper that already has a live payment the job did
not write (a receipt, a statement, the desk's own 'Paid?', a payment noted on the paper) is left alone. 'Not yet' voids only the
payment R&M wrote (kept on record, audited). A payment R&M wrote that a person voids on the desk is not written again until the
job's paid line itself changes. rm.py calls sync_all(db) after every write that can change a job's paid line or papers; any fault
here undoes only its own writes (a savepoint) and the R&M save goes on. No number in this file."""
import datetime
import sqlite3
import sys

from markupsafe import Markup

VERSION = "S1671.1"
DDL = ("CREATE TABLE IF NOT EXISTS rm_desk_pay(id INTEGER PRIMARY KEY, job_id INTEGER NOT NULL, payment_id INTEGER NOT NULL, "
       "made_at TEXT NOT NULL, made_by TEXT NOT NULL DEFAULT '', snap TEXT NOT NULL DEFAULT '', voided_at TEXT NOT NULL DEFAULT '', "
       "voided_by TEXT NOT NULL DEFAULT '', why TEXT NOT NULL DEFAULT '')")
MODE = {"cash": "cash", "bank": "bank", "cheque": "cheque"}          # R&M's Paid? -> the desk's mode (the same three)
MODE_WORD = {"cash": "cash", "bank": "bank / UPI", "cheque": "cheque"}
DESK_VOIDED = "voided on the desk"


def _rm():
    m = sys.modules.get("rm")
    return m if (m is not None and hasattr(m, "papers_of") and hasattr(m, "job")) else None


def _sd():
    m = sys.modules.get("sorting_desk")
    return m if (m is not None and getattr(m, "AR", None) is not None and hasattr(m, "record_payment")
                 and hasattr(m, "_s560_update_payment")) else None


def ensure(db):
    db.execute(DDL)


def _now(SD):
    try:
        return SD.AR._now_ist()
    except Exception:                                                # noqa: BLE001
        return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d %H:%M:%S")


def _who(SD):
    try:
        return SD._who() or "R&M"
    except Exception:                                                # noqa: BLE001
        return "R&M"


def _snap(j):
    """The job's paid line as it stands: a person's desk void holds until this changes."""
    if j is None:
        return ""
    return "%s|%s|%s" % (j["paid_mode"] or "", j["paid_on"] or "", "" if j["final_amount"] is None else "%.2f" % float(j["final_amount"]))


def _latest(db, jid):
    return db.execute("SELECT * FROM rm_desk_pay WHERE job_id=? ORDER BY id DESC LIMIT 1", (jid,)).fetchone()


def _pay(db, pid):
    return db.execute("SELECT * FROM paper_payment WHERE id=?", (pid,)).fetchone()


def _foreign(SD, db, b, pid):
    """Does this paper already carry a payment the job did not write (or a payment noted on the paper itself)?"""
    if any(p["id"] != pid for p in SD._s560_live_allocs(db, b)):
        return True
    return bool(SD._col(b, "paid_on")) and bool(SD._col(b, "paid_amount"))


def plan(db, jid, pid=None):
    """What the job asks the desk to hold: (allocations [(bill row, amount)], fields (paid_on, amount, mode, ref), the papers
    left alone because they are paid already, the papers looked at). Allocations empty = nothing to hold."""
    RM, SD = _rm(), _sd()
    j = RM.job(db, jid)
    if j is None or (j["paid_mode"] or "") not in MODE:
        return [], None, [], []
    ps = RM.papers_of(db, jid)
    pick = [b for l, b in ps if l["role"] == "bill"] or [b for l, b in ps if l["role"] == "estimate"]
    pick = [SD._row(db, b["id"]) for b in pick]
    pick = [b for b in pick if b is not None and (SD._col(b, "doc_kind") or "") not in SD.NOT_SPEND]
    done = [b for b in pick if _foreign(SD, db, b, pid)]
    gone = {b["id"] for b in done}
    left = round(float(RM.spend(j, RM.printed(db, jid, ps))), 2)
    allocs = []
    for b in pick:
        if b["id"] in gone or left <= 0:
            continue
        a = SD._s560_cap(left, SD._s560_outstanding(db, b, pid))
        if a > 0:
            allocs.append((b, a))
            left = round(left - a, 2)
    amt = round(sum(a for _b, a in allocs), 2)
    f = (j["paid_on"] or _now(SD)[:10], amt, MODE[j["paid_mode"]], RM.job_no(jid))
    return allocs, f, done, pick


def _void(SD, db, pay, why, who, now):
    bills = sorted(SD._s560_pay_bills(db, pay["id"]))
    db.execute("UPDATE paper_payment SET voided_at=?, voided_by=? WHERE id=? AND voided_at=''", (now, who, pay["id"]))
    SD._s560_void_allocs(db, pay["id"])
    for bid in bills:
        SD.AR._audit_bill(db, bid, "payment_voided", {"payment": pay["id"], "why": why, "via": "rm"})
    SD._audit_desk(db, "paper_payment_void", {"id": pay["id"], "amount": pay["amount"], "why": why, "via": "rm"})


def sync_job(db, jid):
    """Bring the desk's payment for one job level with the job. Returns 'made' | 'changed' | 'voided' | '' (nothing to do)."""
    RM, SD = _rm(), _sd()
    if RM is None or SD is None:
        return ""
    ensure(db)
    now, who = _now(SD), _who(SD)
    j = RM.job(db, jid)
    snap = _snap(j)
    last = _latest(db, jid)
    own, pay = None, None
    if last is not None and not last["voided_at"]:
        p = _pay(db, last["payment_id"])
        if p is None or p["voided_at"]:                              # a person voided it on the desk: honoured
            db.execute("UPDATE rm_desk_pay SET voided_at=?, voided_by=?, why=? WHERE id=?", (now, who, DESK_VOIDED, last["id"]))
            RM._audit(db, jid, "desk_payment_voided_on_desk", {"payment": last["payment_id"]})
            last = _latest(db, jid)
        else:
            own, pay = last, p
    if own is None and last is not None and last["why"] == DESK_VOIDED and last["snap"] == snap:
        return ""                                                    # not written again until the job's paid line changes
    allocs, f, _done, _pick = plan(db, jid, pay["id"] if pay is not None else None)
    if not allocs:
        if pay is None:
            return ""
        why = "R&M %s: %s" % (RM.job_no(jid), "job voided" if j is None else ("set to Not yet" if not (j["paid_mode"] or "")
                                                                                 else "nothing left to pay on its papers"))
        _void(SD, db, pay, why, who, now)
        db.execute("UPDATE rm_desk_pay SET voided_at=?, voided_by=?, why=? WHERE id=?", (now, who, why, own["id"]))
        RM._audit(db, jid, "desk_payment_voided", {"payment": pay["id"], "why": why})
        return "voided"
    if pay is not None:
        ch = SD._s560_update_payment(db, pay, None, allocs, f, "R&M %s" % RM.job_no(jid))
        if own["snap"] != snap:
            db.execute("UPDATE rm_desk_pay SET snap=? WHERE id=?", (snap, own["id"]))
        if ch:
            RM._audit(db, jid, "desk_payment_changed", {"payment": pay["id"], "amount": f[1], "mode": f[2], "paid_on": f[0],
                                                        "papers": [b["id"] for b, _a in allocs]})
        return "changed" if ch else ""
    pid = SD.record_payment(db, None, allocs, f, "R&M %s marked Paid" % RM.job_no(jid))
    db.execute("INSERT INTO rm_desk_pay(job_id, payment_id, made_at, made_by, snap) VALUES(?,?,?,?,?)", (jid, pid, now, who, snap))
    RM._audit(db, jid, "desk_payment_made", {"payment": pid, "amount": f[1], "mode": f[2], "paid_on": f[0],
                                           "papers": [b["id"] for b, _a in allocs]})
    return "made"


def sync_all(db):
    """Every job that is Paid, or whose payment R&M wrote, brought level. Each job in its own savepoint: a fault undoes only
    that job's writes here (printed to the log) -- the R&M save itself goes on. Returns {made, changed, voided, failed}."""
    out = {"made": 0, "changed": 0, "voided": 0, "failed": 0}
    if _rm() is None or _sd() is None:
        return out
    try:
        ensure(db)
        ids = [r[0] for r in db.execute("SELECT id FROM rm_job WHERE voided_at='' AND paid_mode<>'' UNION "
                                        "SELECT job_id FROM rm_desk_pay WHERE voided_at='' ORDER BY 1")]
    except sqlite3.Error as ex:
        print("S1671 rm_pay: %s" % ex, file=sys.stderr)
        return out
    if not db.in_transaction:                                        # inside the caller's transaction: a savepoint's RELEASE
        db.execute("BEGIN")                                          # never commits by itself (the caller commits or rolls back)
    for jid in ids:
        try:
            db.execute("SAVEPOINT rm_s1671")
        except sqlite3.Error:
            return out
        try:
            r = sync_job(db, jid)
            db.execute("RELEASE SAVEPOINT rm_s1671")
            if r:
                out[r] += 1
        except Exception as ex:                                      # noqa: BLE001
            try:
                db.execute("ROLLBACK TO SAVEPOINT rm_s1671")
                db.execute("RELEASE SAVEPOINT rm_s1671")
            except sqlite3.Error:
                pass
            out["failed"] += 1
            print("S1671 rm_pay job %s: %s" % (jid, ex), file=sys.stderr)
    return out


def line(db, j):
    """The job card's line under Paid on ('' when there is nothing to say)."""
    RM, SD = _rm(), _sd()
    if RM is None or SD is None or j is None:
        return Markup("")
    try:
        have = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='rm_desk_pay'").fetchone() is not None
        last = _latest(db, j["id"]) if have else None                # read only: a page never writes
        if last is not None and not last["voided_at"]:
            p = _pay(db, last["payment_id"])
            if p is not None and not p["voided_at"]:
                st = [RM._stamp(SD._row(db, b)) for b in sorted(SD._s560_pay_bills(db, p["id"]))]
                return Markup('<div class=full id=s1671 style="background:#E8F3EC;color:#1F5C3A;border-radius:8px;padding:6px 10px;font-size:13px">'
                              "Written to the paper's payment: %s · %s · %s · %s</div>") % (
                    ", ".join(st), RM.rs(p["amount"]), MODE_WORD.get(p["mode"], p["mode"]), RM.dmy(p["paid_on"]))
        if (j["paid_mode"] or "") not in MODE:
            return Markup("")
        if last is not None and last["why"] == DESK_VOIDED and last["snap"] == _snap(j):
            return Markup('<div class=full id=s1671 style="color:#6b6b6b;font-size:13px">The payment R&amp;M wrote was voided on the desk '
                          "— not written again unless Paid? changes.</div>")
        _al, _f, done, pick = plan(db, j["id"])
        if not pick:
            return Markup('<div class=full id=s1671 style="color:#6b6b6b;font-size:13px">No bill on this job yet — the paper\'s payment '
                          "is written when its bill is joined.</div>")
        if done:
            return Markup('<div class=full id=s1671 style="color:#6b6b6b;font-size:13px">%s already paid on the desk — nothing written '
                          "again.</div>") % ", ".join(RM._stamp(b) for b in done)
        return Markup("")
    except Exception as ex:                                          # noqa: BLE001
        print("S1671 rm_pay line: %s" % ex, file=sys.stderr)
        return Markup("")

