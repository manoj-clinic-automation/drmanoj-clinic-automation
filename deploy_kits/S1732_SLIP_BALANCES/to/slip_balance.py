#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""slip_balance.py -- kit S1732_SLIP_BALANCES (session S824, 30-Dec-2026; D1760). THE PARENT. NEW.
Mounted by parchi_desk.init(); lives beside slip_log.py / slip_adjust.py / parchi_desk.py. Flask only inside init().

THE OWNER, 29/30-Dec-2026 (FINAL 05:36 on mock-up v2): "a balance is marked ONLY on the slip desk; every balance is flagged to me; when the
money comes it is reconciled on the slip desk and that updates the system's data; Docterz is NEVER entered at a later date" . "The balance
slips can be made by me or shavez, change to simple English for all, if shavez makes them, it needs my approval on slip desk, and the
balances stand on slips desk, for me and shavez, to see, and accept payment when it comes, the payment, when accepted by shavez comes to me
on slips desk."

THE RULES
  who        manoj (slip_adjust.owner_logins) and shavez. Every door refuses every other login in words (403).
  a mark     one X-ray / procedure line of a slip: owed = its rate - its discount. Shavez's waits for the owner's OK; the owner's stands at once.
  a payment  cash or UPI, counted on the day it is taken, under the line's head. Part payments, but no part on the slip's own day. A payment
             Shavez takes is counted at once and waits for the owner's Accept (a check, not a hold); Undo: the taker the same day, or the owner.
  forgive    the owner alone: the rest becomes his discount on the line (slip_adjust), so the Discounts page carries it.
  taken off  'Send back' (the owner), or by the one who marked it the same day -- only while nothing has been paid.
  Docterz    nothing, ever. The slip's day asks nobody to enter it; the day the money comes counts it beside Docterz.

ITS TABLES (made on the first tap, F-303; the readers never make them)
  slip_balance      one row a marked line: pending -> open -> paid | forgiven, or back (a plain slip again)
  slip_balance_pay  one row a payment: taken -> accepted | queried, or undone
THE READERS (never raise; [] / {} / set() when the tables are not there): covered . received . marked . owed . needs . desk_state.
No patient name, number or secret in this file (F-185).
"""
import datetime as dt
import html as _h
import io
import json
import re
import sqlite3
import sys

VERSION = "S1732 1"
API = "/finance/slips/desk/api/balance"
DESK = "/finance/slips/desk?bal=1"
STAFF = ("shavez",)
LIVE = ("pending", "open", "paid", "forgiven")
_LIVE = "('pending','open','paid','forgiven')"
OLD_DAYS = 7
HEAD_EN = {"xray": "X-ray", "proc": "Procedure"}
MODE_EN = {"cash": "cash", "upi": "UPI"}
PUSHER = None                                             # the walk hands in a stub: (who, title, body, url, tag) -> (sent, why)
_U = {"db": None, "require": None, "audit": None, "unit": "slips"}

DDL = """
CREATE TABLE IF NOT EXISTS slip_balance (
  id        INTEGER PRIMARY KEY AUTOINCREMENT,
  slip_id   INTEGER NOT NULL,
  item_id   INTEGER NOT NULL,
  kind      TEXT NOT NULL CHECK (kind IN ('xray','proc')),
  what      TEXT NOT NULL DEFAULT '',
  amount_p  INTEGER NOT NULL CHECK (amount_p > 0),
  day       TEXT NOT NULL,
  made_by   TEXT NOT NULL,
  made_at   TEXT NOT NULL,
  state     TEXT NOT NULL CHECK (state IN ('pending','open','paid','forgiven','back')),
  ok_by     TEXT NOT NULL DEFAULT '',
  ok_at     TEXT NOT NULL DEFAULT '',
  note      TEXT NOT NULL DEFAULT '',
  paid_p    INTEGER NOT NULL DEFAULT 0,
  forgiven_p INTEGER NOT NULL DEFAULT 0,
  closed_at TEXT NOT NULL DEFAULT ''
);
CREATE UNIQUE INDEX IF NOT EXISTS slip_balance_live ON slip_balance(item_id) WHERE state IN ('pending','open','paid','forgiven');
CREATE INDEX IF NOT EXISTS slip_balance_day ON slip_balance(day, state);
CREATE TABLE IF NOT EXISTS slip_balance_pay (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  balance_id INTEGER NOT NULL,
  amount_p   INTEGER NOT NULL CHECK (amount_p > 0),
  mode       TEXT NOT NULL CHECK (mode IN ('cash','upi')),
  day        TEXT NOT NULL,
  taken_by   TEXT NOT NULL,
  taken_at   TEXT NOT NULL,
  state      TEXT NOT NULL CHECK (state IN ('taken','accepted','queried','undone')),
  acc_by     TEXT NOT NULL DEFAULT '',
  acc_at     TEXT NOT NULL DEFAULT '',
  query      TEXT NOT NULL DEFAULT '',
  answer     TEXT NOT NULL DEFAULT '',
  undone_by  TEXT NOT NULL DEFAULT '',
  undone_at  TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS slip_balance_pay_day ON slip_balance_pay(day, state);
CREATE INDEX IF NOT EXISTS slip_balance_pay_of ON slip_balance_pay(balance_id);
"""


class BalanceError(Exception):
    pass


# ---------------------------------------------------------------- small helpers
def _SL():
    import slip_log                                       # noqa: PLC0415 -- beside this file, mounted first
    return slip_log


def _SA():
    import slip_adjust                                    # noqa: PLC0415
    return slip_adjust


def _has(con, t):
    try:
        return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone() is not None
    except Exception:                                     # noqa: BLE001
        return False


def ensure(con):
    if not (_has(con, "slip_balance") and _has(con, "slip_balance_pay")):
        con.executescript(DDL)
        con.commit()


def _q(con, sql, a=()):
    """Rows as dicts whatever the connection's row factory."""
    cur = con.execute(sql, a)
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def rs(p):
    v = int(round(int(p or 0) / 100.0))
    s, neg = str(abs(v)), v < 0
    if len(s) > 3:
        head, tail, parts = s[:-3], s[-3:], []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return ("−" if neg else "") + "₹" + s


def dm(iso):
    try:
        return dt.date.fromisoformat(str(iso)[:10]).strftime("%d-%b")
    except (ValueError, TypeError):
        return str(iso or "")


def who_en(login):
    w = str(login or "").strip().lower()
    return "Dr Manoj" if w == "manoj" else w.title()


def role_of(con, login):
    """'owner' | 'staff' | '' -- who may work the balances."""
    w = str(login or "").strip().lower()
    if not w:
        return ""
    try:
        own = [str(x).lower() for x in _SA().owner_logins(con)]
    except Exception:                                     # noqa: BLE001
        own = ["manoj"]
    return "owner" if w in own else ("staff" if w in STAFF else "")


def _name(con, r):
    n = (r.get("name_seen") or r.get("no_id_name") or "").strip()
    if not n and r.get("clinic_id"):
        try:
            p = _SL().patient(con, r["clinic_id"])
            n = ((p[0] if p else "") or "").strip()
        except Exception:                                 # noqa: BLE001
            n = ""
    return n


# ---------------------------------------------------------------- the readers (every other page's; none of them raises or writes)
def covered(con, d0=None, d1=None):
    """{slip_item id} of the lines standing as a balance (waiting, open, paid or forgiven) on slips of d0..d1; every day without dates."""
    try:
        if not _has(con, "slip_balance"):
            return set()
        if d0:
            return {r[0] for r in con.execute("SELECT item_id FROM slip_balance WHERE state IN %s AND day BETWEEN ? AND ?" % _LIVE, (d0, d1 or d0))}
        return {r[0] for r in con.execute("SELECT item_id FROM slip_balance WHERE state IN %s" % _LIVE)}
    except Exception:                                     # noqa: BLE001
        return set()


def on_slip(con, slip_id):
    """The slip's live balance rows."""
    try:
        if not _has(con, "slip_balance"):
            return []
        return _q(con, "SELECT * FROM slip_balance WHERE slip_id=? AND state IN %s ORDER BY id" % _LIVE, (int(slip_id),))
    except Exception:                                     # noqa: BLE001
        return []


def marked(con, day):
    """The balances marked on that day's slips: [{slip_no, name, amount_p, state, ...}]."""
    try:
        if not _has(con, "slip_balance"):
            return []
        rows = _q(con, "SELECT b.*, s.slip_no, s.clinic_id, s.name_seen, s.no_id_name FROM slip_balance b JOIN slip s ON s.id=b.slip_id "
                       "WHERE b.day=? AND b.state IN %s AND s.state='ok' ORDER BY s.slip_no, b.id" % _LIVE, (day,))
        for r in rows:
            r["name"] = _name(con, r)
        return rows
    except Exception:                                     # noqa: BLE001
        return []


def received(con, d0, d1=None):
    """Every payment counted on d0..d1: [{day, mode, amount_p, kind, slip_no, slip_day, clinic_id, name, state, taken_by}]."""
    try:
        if not (_has(con, "slip_balance") and _has(con, "slip_balance_pay")):
            return []
        rows = _q(con, "SELECT p.id AS pay_id, p.day, p.mode, p.amount_p, p.state, p.taken_by, p.taken_at, b.kind, b.what, b.day AS slip_day, "
                       "b.id AS balance_id, s.slip_no, s.clinic_id, s.name_seen, s.no_id_name FROM slip_balance_pay p "
                       "JOIN slip_balance b ON b.id=p.balance_id JOIN slip s ON s.id=b.slip_id "
                       "WHERE p.state<>'undone' AND p.day BETWEEN ? AND ? ORDER BY p.day, p.id", (d0, d1 or d0))
        for r in rows:
            r["name"] = _name(con, r)
        return rows
    except Exception:                                     # noqa: BLE001
        return []


def owed(con):
    """dict(n, p, oldest, over) of the balances still owed (waiting or open): how many, paise, the oldest slip's day, how many over 7 days."""
    out = dict(n=0, p=0, oldest="", over=0)
    try:
        if not _has(con, "slip_balance"):
            return out
        edge = (_today() - dt.timedelta(days=OLD_DAYS)).isoformat()
        for a, p, d in con.execute("SELECT b.amount_p, b.paid_p, b.day FROM slip_balance b JOIN slip s ON s.id=b.slip_id "
                                   "WHERE b.state IN ('pending','open') AND s.state='ok' ORDER BY b.day"):
            out["n"] += 1
            out["p"] += int(a or 0) - int(p or 0)
            out["oldest"] = out["oldest"] or d
            out["over"] += 1 if d < edge else 0
        return out
    except Exception:                                     # noqa: BLE001
        return dict(n=0, p=0, oldest="", over=0)


def needs(con):
    """What waits for the owner: dict(marks_n, marks_p, pays_n, pays_p)."""
    out = dict(marks_n=0, marks_p=0, pays_n=0, pays_p=0)
    try:
        if not _has(con, "slip_balance"):
            return out
        r = con.execute("SELECT COUNT(*), COALESCE(SUM(b.amount_p),0) FROM slip_balance b JOIN slip s ON s.id=b.slip_id "
                        "WHERE b.state='pending' AND s.state='ok'").fetchone()
        out["marks_n"], out["marks_p"] = int(r[0]), int(r[1])
        r = con.execute("SELECT COUNT(*), COALESCE(SUM(amount_p),0) FROM slip_balance_pay WHERE state IN ('taken','queried')").fetchone()
        out["pays_n"], out["pays_p"] = int(r[0]), int(r[1])
        return out
    except Exception:                                     # noqa: BLE001
        return dict(marks_n=0, marks_p=0, pays_n=0, pays_p=0)


def needs_lines(con):
    """The console's Needs-you words, one a kind: [text]. [] when nothing waits."""
    n = needs(con)
    out = []
    if n["marks_n"]:
        out.append("%d new balance%s by Shavez (%s) -- needs your OK" % (n["marks_n"], "" if n["marks_n"] == 1 else "s", rs(n["marks_p"])))
    if n["pays_n"]:
        out.append("%d balance payment%s taken by Shavez (%s) -- accept" % (n["pays_n"], "" if n["pays_n"] == 1 else "s", rs(n["pays_p"])))
    return out


def day_lines(con, day):
    """The console's day line: what was marked and received on that day, and what is open for over 7 days."""
    out = []
    mk = marked(con, day)
    if mk:
        wait = sum(1 for r in mk if r["state"] == "pending")
        out.append("Balances marked: %d (%s, slip%s %s)%s" % (len(mk), rs(sum(r["amount_p"] for r in mk)), "" if len(mk) == 1 else "s",
                   " · ".join(str(x) for x in sorted({r["slip_no"] for r in mk})), (" -- %d wait%s your OK" % (wait, "s" if wait == 1 else "")) if wait else ""))
    rc = received(con, day)
    if rc:
        out.append("Balances received: %s (%s)" % (rs(sum(r["amount_p"] for r in rc)),
                                                   " · ".join("slip %s %s %s" % (r["slip_no"], rs(r["amount_p"]), MODE_EN[r["mode"]]) for r in rc[:4])))
    o = owed(con)
    if o["over"]:
        out.append("Open balances over %d days: %d" % (OLD_DAYS, o["over"]))
    return out


def slip_words(st, left_p):
    """The words on the desk's day row."""
    return {"pending": "balance %s · waiting OK" % rs(left_p), "open": "balance %s" % rs(left_p), "paid": "balance paid",
            "forgiven": "balance forgiven"}.get(st, "")


def desk_state(con, day, who, xp):
    """Laid on the desk's state(): each X-ray / procedure row's words (every login -- so nobody puts a balance in Docterz), and for the two
    logins the button's own figures. Changes xp in place; returns the summary or None."""
    try:
        by = {}
        if _has(con, "slip_balance"):
            for r in _q(con, "SELECT * FROM slip_balance WHERE day=? AND state IN %s" % _LIVE, (day,)):
                by.setdefault(r["slip_id"], []).append(r)
        for e in xp:
            bb = by.get(e["id"])
            if not bb:
                continue
            for it in e.get("items") or []:
                b = next((x for x in bb if x["item_id"] == it.get("i")), None)
                if b:
                    it["b"] = b["state"]
            st = next((s for s in ("pending", "open", "paid", "forgiven") if any(x["state"] == s for x in bb)), "")
            left = sum(x["amount_p"] - x["paid_p"] for x in bb if x["state"] in ("pending", "open"))
            e["bal"] = dict(st=st, w=slip_words(st, left))
        rl = role_of(con, who)
        if not rl:
            return None
        o, n = owed(con), needs(con)
        ask = 0
        if rl == "staff" and _has(con, "slip_balance_pay"):
            ask = int(con.execute("SELECT COUNT(*) FROM slip_balance_pay WHERE state='queried' AND answer='' AND lower(taken_by)=?",
                                  (str(who).lower(),)).fetchone()[0])
        return dict(n=o["n"], p=o["p"], wait=n["marks_n"], pays=n["pays_n"], need=(n["marks_n"] + n["pays_n"]) if rl == "owner" else ask, ask=ask)
    except Exception:                                     # noqa: BLE001 -- the desk as it was
        return None


# ---------------------------------------------------------------- the writing
def _today():
    return dt.date.fromisoformat(_SL()._today())


def _stamp():
    return _SL()._stamp()


def _audit(con, row_id, action, before, after, who, table="slip_balance"):
    fn = _U["audit"]
    if not fn:
        return
    try:
        fn(con, table, row_id, action, before=before, after=after, who=who)
    except Exception:                                     # noqa: BLE001 -- the audit never blocks the work
        pass


def _tx(con, work):
    """One immediate transaction: the check and the write together, or neither."""
    con.commit()
    con.execute("BEGIN IMMEDIATE")
    try:
        r = work()
        con.commit()
        return r
    except BaseException:
        try:
            con.rollback()
        except Exception:                                 # noqa: BLE001
            pass
        raise


def _may(con, who, only=""):
    rl = role_of(con, who)
    if not rl:
        raise BalanceError("Only Dr Manoj and Shavez work the balances.")
    if only == "owner" and rl != "owner":
        raise BalanceError("Only Dr Manoj can do this.")
    return rl


def _bal(con, bid):
    r = _q(con, "SELECT b.*, s.slip_no, s.clinic_id, s.name_seen, s.no_id_name, s.state AS sstate FROM slip_balance b JOIN slip s ON s.id=b.slip_id "
                "WHERE b.id=?", (int(bid or 0),))
    if not r:
        raise BalanceError("This balance was not found -- reload the page.")
    r[0]["name"] = _name(con, r[0])
    return r[0]


def _pay(con, pid):
    r = _q(con, "SELECT * FROM slip_balance_pay WHERE id=?", (int(pid or 0),))
    if not r:
        raise BalanceError("This payment was not found -- reload the page.")
    return r[0]


def _line_owed(con, it):
    """Rate - discount; a REJECTED discount puts the full rate back (as the day check reads it)."""
    disc = int(it["discount_p"] or 0)
    if disc and _has(con, "slip_adjust"):
        a = con.execute("SELECT state FROM slip_adjust WHERE item_id=? AND state<>'replaced' ORDER BY id DESC LIMIT 1", (it["id"],)).fetchone()
        if a is not None and a[0] == "rejected":
            disc = 0
    return max(0, int(it["price_p"] or 0) - disc)


def _billed(con, s, kind, item_id):
    """True when Docterz's own report of the slip's day already carries this line's money."""
    if not (s.get("clinic_id") and _has(con, "clinic_day_line")):
        return False
    doc = int(con.execute("SELECT COALESCE(SUM(amount_p),0) FROM clinic_day_line WHERE business_date=? AND clinic_id=? AND section=?",
                          (s["day"], s["clinic_id"], kind)).fetchone()[0] or 0)
    if doc <= 0:
        return False
    cov = covered(con, s["day"])
    slips = 0
    for it in _q(con, "SELECT i.* FROM slip_item i JOIN slip s ON s.id=i.slip_id WHERE s.day=? AND s.clinic_id=? AND s.state='ok' AND i.kind=?",
                 (s["day"], s["clinic_id"], kind)):
        if it["id"] not in cov:
            slips += _line_owed(con, it)
    return doc >= slips


def mark(con, who, slip_id, item_ids, note=""):
    """Mark lines of one saved slip as owed. -> [{id, amount_p, state, slip_no, what}]. All of them, or none."""
    ensure(con)
    _SA().ensure(con)
    rl = _may(con, who)
    ids = [int(x) for x in item_ids]
    if not ids:
        raise BalanceError("Pick the line.")

    def work():
        s = _q(con, "SELECT * FROM slip WHERE id=? AND state='ok'", (int(slip_id or 0),))
        if not s or s[0]["series"] != "xp":
            raise BalanceError("This X-ray / procedure slip was not found -- reload the page.")
        s = s[0]
        SL = _SL()
        if (_today() - dt.date.fromisoformat(s["day"])).days > SL.LATE_DAYS:
            raise BalanceError("This slip is older than %d days." % SL.LATE_DAYS)
        adj = _q(con, "SELECT * FROM slip_adjust WHERE slip_id=? AND state IN ('pending','approved')", (s["id"],))
        if any(a["kind"] == "cancel" for a in adj):
            raise BalanceError("Slip %d is refunded or cancelled -- no balance on it." % s["slip_no"])
        now, st, out = _stamp(), ("open" if rl == "owner" else "pending"), []
        for iid in ids:
            it = _q(con, "SELECT * FROM slip_item WHERE id=? AND slip_id=?", (iid, s["id"]))
            if not it or it[0]["kind"] not in ("xray", "proc"):
                raise BalanceError("This line was not found -- reload the page.")
            it = it[0]
            if con.execute("SELECT 1 FROM slip_balance WHERE item_id=? AND state IN %s" % _LIVE, (iid,)).fetchone():
                raise BalanceError("%s is already marked as a balance." % it["name"])
            if any(a["item_id"] == iid and (a.get("refund_t") or "").strip() for a in adj):
                raise BalanceError("Money was given back on this line -- it cannot be a balance.")
            amt = _line_owed(con, it)
            if amt <= 0:
                raise BalanceError("%s has nothing to pay -- it cannot be a balance." % it["name"])
            if _billed(con, s, it["kind"], iid):
                raise BalanceError("Docterz already carries this money for %s -- it is not a balance." % dm(s["day"]))
            what = (it["name"] or HEAD_EN[it["kind"]]) + ((" " + it["side"]) if it.get("side") else "")
            cur = con.execute("INSERT INTO slip_balance (slip_id, item_id, kind, what, amount_p, day, made_by, made_at, state, ok_by, ok_at, note) "
                              "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", (s["id"], iid, it["kind"], what[:120], amt, s["day"], who, now, st,
                                                                   who if rl == "owner" else "", now if rl == "owner" else "", (note or "")[:160]))
            _audit(con, cur.lastrowid, "slip_balance_marked", None, json.dumps({"slip": s["id"], "item": iid, "amount_p": amt, "state": st}), who)
            out.append(dict(id=cur.lastrowid, amount_p=amt, state=st, slip_no=s["slip_no"], what=what, name=_name(con, s)))
        return out

    try:
        out = _tx(con, work)
    except sqlite3.IntegrityError:
        raise BalanceError("This line is already marked as a balance.")
    if rl != "owner":
        tot = sum(x["amount_p"] for x in out)
        _ring(con, "owner", "Balance marked by %s · %s — needs your OK" % (who_en(who), rs(tot)),
              "Slip %s · %s · %s" % (out[0]["slip_no"], out[0]["name"] or "no name", ", ".join(x["what"] for x in out)), out[0]["id"])
    return out


def pick_items(con, slip_id, wanted):
    """The slip_item ids of the lines the desk's save flagged: [{id (service), k, side}] matched to the rows as written."""
    rows = _q(con, "SELECT * FROM slip_item WHERE slip_id=? ORDER BY sort, id", (int(slip_id),))
    out, used = [], set()
    for w in wanted:
        kind = "xray" if w.get("k") == "xray" else "proc"
        side = str(w.get("side") or "")
        d = int(re.sub(r"[^0-9]", "", str(w.get("disc") or "")) or 0) * 100
        c = [r for r in rows if r["id"] not in used and r["kind"] == kind and str(r["service_id"]) == str(w.get("id")) and (r["side"] or "") == side]
        c.sort(key=lambda r: 0 if int(r["discount_p"] or 0) == d else 1)
        if not c:
            raise BalanceError("The line to pay later was not found on the saved slip.")
        used.add(c[0]["id"])
        out.append(c[0]["id"])
    return out


def ok(con, who, bid):
    ensure(con)
    _may(con, who, "owner")

    def work():
        b = _bal(con, bid)
        if b["state"] != "pending":
            raise BalanceError("Already settled -- the page is fresh now.")
        con.execute("UPDATE slip_balance SET state='open', ok_by=?, ok_at=? WHERE id=? AND state='pending'", (who, _stamp(), b["id"]))
        _audit(con, b["id"], "slip_balance_ok", json.dumps({"state": "pending"}), json.dumps({"state": "open"}), who)
        return b
    b = _tx(con, work)
    _ring(con, b["made_by"], "Balance OK · slip %s · %s" % (b["slip_no"], rs(b["amount_p"])), "%s · %s. Dr Manoj has said OK." % (b["name"], b["what"]), b["id"])
    return "OK — slip %s, %s." % (b["slip_no"], rs(b["amount_p"]))


def back(con, who, bid, note=""):
    """The balance taken off: the owner at any time, the one who marked it the same day -- only while nothing has been paid."""
    ensure(con)
    rl = _may(con, who)

    def work():
        b = _bal(con, bid)
        if b["state"] not in ("pending", "open"):
            raise BalanceError("Already settled -- the page is fresh now.")
        if rl != "owner" and not (b["made_by"].lower() == who.lower() and b["made_at"][:10] == _today().isoformat()):
            raise BalanceError("You can take off only your own balance of today -- ask Dr Manoj.")
        if b["paid_p"]:
            raise BalanceError("Money has come on this balance -- undo the payment first.")
        con.execute("UPDATE slip_balance SET state='back', note=?, closed_at=? WHERE id=?", ((note or "")[:160], _stamp(), b["id"]))
        _audit(con, b["id"], "slip_balance_back", json.dumps({"state": b["state"]}), json.dumps({"state": "back", "note": note}), who)
        return b
    b = _tx(con, work)
    if rl == "owner":
        _ring(con, b["made_by"], "Balance sent back · slip %s" % b["slip_no"],
              "%s · %s. %s" % (b["name"], b["what"], ("Dr Manoj: " + note) if note else "It is a plain slip again."), b["id"])
    return "Taken off — slip %s is a plain slip again." % b["slip_no"]


def _resum(con, bid):
    """paid_p from the payments themselves; paid / open follows it."""
    p = int(con.execute("SELECT COALESCE(SUM(amount_p),0) FROM slip_balance_pay WHERE balance_id=? AND state<>'undone'", (bid,)).fetchone()[0])
    a = int(con.execute("SELECT amount_p FROM slip_balance WHERE id=?", (bid,)).fetchone()[0])
    st = "paid" if p >= a else "open"
    con.execute("UPDATE slip_balance SET paid_p=?, state=?, closed_at=? WHERE id=?", (p, st, _stamp() if st == "paid" else "", bid))
    return a - p


def pay(con, who, bid, amount_r, mode):
    ensure(con)
    rl = _may(con, who)
    mode = str(mode or "").lower()
    if mode not in MODE_EN:
        raise BalanceError("Tap Cash or UPI.")
    try:
        amt = int(str(amount_r).replace(",", "").strip()) * 100
    except (TypeError, ValueError):
        amt = 0
    if amt <= 0:
        raise BalanceError("Write the amount in rupees.")

    def work():
        b = _bal(con, bid)
        if b["state"] == "pending":
            raise BalanceError("This balance waits for Dr Manoj's OK first.")
        if b["state"] != "open":
            raise BalanceError("Already settled -- the page is fresh now.")
        left, today = b["amount_p"] - b["paid_p"], _today().isoformat()
        if amt > left:
            raise BalanceError("Only %s is left on this balance." % rs(left))
        if amt < left and b["day"] == today:
            raise BalanceError("No part payment on the slip's own day -- the full %s, or another day." % rs(left))
        st = "accepted" if rl == "owner" else "taken"
        cur = con.execute("INSERT INTO slip_balance_pay (balance_id, amount_p, mode, day, taken_by, taken_at, state, acc_by, acc_at) VALUES (?,?,?,?,?,?,?,?,?)",
                          (b["id"], amt, mode, today, who, _stamp(), st, who if rl == "owner" else "", _stamp() if rl == "owner" else ""))
        b["left"] = _resum(con, b["id"])
        b["pay_id"] = cur.lastrowid
        _audit(con, cur.lastrowid, "slip_balance_paid", None, json.dumps({"balance": b["id"], "amount_p": amt, "mode": mode, "left_p": b["left"]}), who,
               "slip_balance_pay")
        return b
    b = _tx(con, work)
    if rl != "owner":
        _ring(con, "owner", "Payment taken by %s · %s %s — accept" % (who_en(who), rs(amt), MODE_EN[mode]),
              "Slip %s of %s · %s · %s · %s" % (b["slip_no"], dm(b["day"]), b["name"], b["what"], "in full" if not b["left"] else rs(b["left"]) + " left"), b["id"])
    return "%s %s received — slip %s%s.%s" % (rs(amt), MODE_EN[mode], b["slip_no"], "" if not b["left"] else ", %s left" % rs(b["left"]),
                                            "" if rl == "owner" else " With Dr Manoj to accept.")


def accept(con, who, pid):
    ensure(con)
    _may(con, who, "owner")

    def work():
        p = _pay(con, pid)
        if p["state"] not in ("taken", "queried"):
            raise BalanceError("Already settled -- the page is fresh now.")
        con.execute("UPDATE slip_balance_pay SET state='accepted', acc_by=?, acc_at=? WHERE id=?", (who, _stamp(), p["id"]))
        _audit(con, p["id"], "slip_balance_pay_accepted", json.dumps({"state": p["state"]}), json.dumps({"state": "accepted"}), who, "slip_balance_pay")
        return p
    p = _tx(con, work)
    return "Accepted — %s %s." % (rs(p["amount_p"]), MODE_EN[p["mode"]])


def query(con, who, pid, text):
    ensure(con)
    _may(con, who, "owner")
    text = re.sub(r"\s+", " ", str(text or "")).strip()[:160]
    if not text:
        raise BalanceError("Write your question in one line.")

    def work():
        p = _pay(con, pid)
        if p["state"] not in ("taken", "queried"):
            raise BalanceError("Already settled -- the page is fresh now.")
        con.execute("UPDATE slip_balance_pay SET state='queried', query=?, answer='' WHERE id=?", (text, p["id"]))
        _audit(con, p["id"], "slip_balance_pay_asked", None, json.dumps({"query": text}), who, "slip_balance_pay")
        return p, _bal(con, p["balance_id"])
    p, b = _tx(con, work)
    _ring(con, p["taken_by"], "Dr Manoj asks · slip %s · %s %s" % (b["slip_no"], rs(p["amount_p"]), MODE_EN[p["mode"]]), text, b["id"])
    return "Asked. The money stays counted."


def answer(con, who, pid, text):
    ensure(con)
    _may(con, who)
    text = re.sub(r"\s+", " ", str(text or "")).strip()[:160]
    if not text:
        raise BalanceError("Write the answer in one line.")

    def work():
        p = _pay(con, pid)
        if p["state"] != "queried":
            raise BalanceError("Already settled -- the page is fresh now.")
        if p["taken_by"].lower() != who.lower():
            raise BalanceError("Only the one who took the payment answers.")
        con.execute("UPDATE slip_balance_pay SET answer=? WHERE id=?", (text, p["id"]))
        _audit(con, p["id"], "slip_balance_pay_answered", None, json.dumps({"answer": text}), who, "slip_balance_pay")
        return _bal(con, p["balance_id"])
    b = _tx(con, work)
    _ring(con, "owner", "%s answers · slip %s" % (who_en(who), b["slip_no"]), text, b["id"])
    return "Sent to Dr Manoj."


def undo(con, who, pid):
    """A payment taken back: by the one who took it the same day; by the owner while he has not accepted it, or his own the same day."""
    ensure(con)
    rl = _may(con, who)

    def work():
        p = _pay(con, pid)
        if p["state"] == "undone":
            raise BalanceError("Already undone.")
        own = p["taken_by"].lower() == who.lower() and p["taken_at"][:10] == _today().isoformat()
        if rl == "owner":
            may = own or p["state"] in ("taken", "queried")
        else:
            may = own and p["state"] in ("taken", "queried")
        if not may:
            raise BalanceError("This payment can no longer be undone here.")
        b = _bal(con, p["balance_id"])
        if b["state"] == "forgiven":
            raise BalanceError("The rest was forgiven after this payment -- it cannot be undone.")
        con.execute("UPDATE slip_balance_pay SET state='undone', undone_by=?, undone_at=? WHERE id=?", (who, _stamp(), p["id"]))
        _resum(con, p["balance_id"])
        _audit(con, p["id"], "slip_balance_pay_undone", json.dumps({"state": p["state"]}), json.dumps({"state": "undone"}), who, "slip_balance_pay")
        return p, b
    p, b = _tx(con, work)
    if rl == "owner" and p["taken_by"].lower() != who.lower():
        _ring(con, p["taken_by"], "Payment undone by Dr Manoj · slip %s · %s" % (b["slip_no"], rs(p["amount_p"])), "%s · the balance is open again." % b["name"], b["id"])
    return "Undone — the balance on slip %s is open again." % b["slip_no"]


def forgive(con, who, bid, reason, note=""):
    """The rest of the balance becomes the owner's own discount on the line (slip_adjust writes and approves it)."""
    ensure(con)
    SA = _SA()
    SA.ensure(con)
    _may(con, who, "owner")

    def work():
        b = _bal(con, bid)
        if b["state"] not in ("pending", "open"):
            raise BalanceError("Already settled -- the page is fresh now.")
        left = b["amount_p"] - b["paid_p"]
        it = _q(con, "SELECT * FROM slip_item WHERE id=?", (b["item_id"],))
        if not it:
            raise BalanceError("The slip's line was not found.")
        price = int(it[0]["price_p"] or 0)
        whole = min(price, price - b["amount_p"] + left)   # what was off already, and the rest
        SA.add_discount(con, who, b["slip_id"], b["item_id"], whole, whole >= price, reason,
                        ("balance forgiven" + ((": " + note) if note else ""))[:120], _commit=False)
        con.execute("UPDATE slip_balance SET state='forgiven', forgiven_p=?, closed_at=? WHERE id=?", (left, _stamp(), b["id"]))
        _audit(con, b["id"], "slip_balance_forgiven", json.dumps({"state": b["state"]}), json.dumps({"state": "forgiven", "amount_p": left, "reason": reason}), who)
        return b, left
    b, left = _tx(con, work)
    return "Forgiven — %s on slip %s. It is on your Discounts page." % (rs(left), b["slip_no"])


def slip_going(con, who, slip_id):
    """Asked before the desk takes a slip off (Undo / Remove): refuses once money has come; else its marks go with it (no commit of its own)."""
    bb = on_slip(con, slip_id)
    if not bb:
        return
    if any(b["paid_p"] or b["state"] == "forgiven" for b in bb):
        raise BalanceError("Balance money has come on this slip -- it cannot be taken off.")
    if role_of(con, who) != "owner" and any(b["made_by"].lower() != str(who).lower() for b in bb):
        raise BalanceError("This slip has a balance marked by %s -- it cannot be taken off here." % who_en(bb[0]["made_by"]))
    for b in bb:
        con.execute("UPDATE slip_balance SET state='back', note='the slip was taken off', closed_at=? WHERE id=?", (_stamp(), b["id"]))
        _audit(con, b["id"], "slip_balance_back", json.dumps({"state": b["state"]}), json.dumps({"state": "back", "why": "slip taken off"}), who)


# ---------------------------------------------------------------- the phone (his own devices / Shavez's own; never the staff topic; live database only)
def _ring(con, to, title, body, bid):
    try:
        if to == "owner":
            logins = [str(x).lower() for x in _SA().owner_logins(con)]
        else:
            logins = [str(to or "").lower()] if role_of(con, to) == "staff" else []   # the owner's own acts ring nobody
        if not logins:
            return 0, "nobody to ring"
        if PUSHER is not None:
            return PUSHER(logins, title, body, DESK, "bal-%s" % bid)
        import day_check                                  # noqa: PLC0415
        return day_check._s962_push(con, logins, title, body, DESK, "bal-%s" % bid)
    except Exception as ex:                               # noqa: BLE001
        return 0, "ring: %s" % str(ex)[:80]


# ---------------------------------------------------------------- the box's reading
def _mobile_hits(con, q, cids):
    """The clinic IDs whose mobile holds these digits (the Call Console's own mirror, read only; no number leaves this function)."""
    try:
        import not_in_docterz                             # noqa: PLC0415
        return {c for c, ms in not_in_docterz.mobiles(cids).items() if any(q in m for m in ms)}
    except Exception:                                     # noqa: BLE001
        return set()


def box(con, who, q=""):
    ensure(con)
    rl = role_of(con, who)
    today = _today().isoformat()
    rows = _q(con, "SELECT b.*, s.slip_no, s.clinic_id, s.name_seen, s.no_id_name FROM slip_balance b JOIN slip s ON s.id=b.slip_id "
                   "WHERE b.state IN ('pending','open') AND s.state='ok' ORDER BY b.day DESC, s.slip_no DESC, b.id")
    pays = {}
    for p in _q(con, "SELECT * FROM slip_balance_pay WHERE state<>'undone' ORDER BY id"):
        pays.setdefault(p["balance_id"], []).append(p)

    def out(b):
        it = _q(con, "SELECT price_p, discount_p FROM slip_item WHERE id=?", (b["item_id"],))
        price = int(it[0]["price_p"] or 0) if it else b["amount_p"]
        off = price - b["amount_p"]
        came = " · ".join("%s came %s (%s, %s%s)" % (rs(p["amount_p"]), dm(p["day"]), MODE_EN[p["mode"]], who_en(p["taken_by"]),
                                                      "" if p["taken_by"].lower() == "manoj" else (", accepted" if p["state"] == "accepted" else ", to accept"))
                         for p in pays.get(b["id"], []))
        mine = b["made_by"].lower() == str(who).lower() and b["made_at"][:10] == today
        return dict(id=b["id"], st=b["state"], no=b["slip_no"], cid=b["clinic_id"] or "", name=_name(con, b), day=dm(b["day"]), what=b["what"],
                    amt=b["amount_p"] // 100, left=(b["amount_p"] - b["paid_p"]) // 100, today=b["day"] == today,
                    sums=("%s − discount %s" % (rs(price), rs(off))) if off > 0 else "", by=who_en(b["made_by"]), at=b["made_at"][11:16],
                    age=(_today() - dt.date.fromisoformat(b["day"])).days, came=came, off=bool(not b["paid_p"] and (rl == "owner" or mine)))
    allr = [out(b) for b in rows]
    q = re.sub(r"\s+", " ", str(q or "")).strip().lower()
    if q:
        hit = _mobile_hits(con, q, {b["clinic_id"] for b in rows}) if q.isdigit() and len(q) >= 4 else set()
        allr = [r for r in allr if (q.isdigit() and (q == str(r["no"]) or q in str(r["cid"]) or r["cid"] in hit)) or q in r["name"].lower()]

    def pout(p):
        b = _bal(con, p["balance_id"])
        own = p["taken_by"].lower() == str(who).lower() and p["taken_at"][:10] == today
        return dict(id=p["id"], no=b["slip_no"], cid=b["clinic_id"] or "", name=b["name"], day=dm(b["day"]), what=b["what"], amt=p["amount_p"] // 100,
                    mode=MODE_EN[p["mode"]], by=who_en(p["taken_by"]), at=p["taken_at"][11:16], on=dm(p["day"]), st=p["state"], q=p["query"], a=p["answer"],
                    full="in full" if b["amount_p"] <= b["paid_p"] else "%s left" % rs(b["amount_p"] - b["paid_p"]), was=b["amount_p"] // 100,
                    mine=p["taken_by"].lower() == str(who).lower(),
                    undo=(own or p["state"] in ("taken", "queried")) if rl == "owner" else (own and p["state"] in ("taken", "queried")))
    every = [p for ps in pays.values() for p in ps]
    wait = [pout(p) for p in every if p["state"] in ("taken", "queried")]
    tod = [pout(p) for p in every if p["day"] == today]
    ym = today[:7]
    mon = [p for p in every if p["day"][:7] == ym]
    fg = con.execute("SELECT COUNT(*), COALESCE(SUM(forgiven_p),0) FROM slip_balance WHERE state='forgiven' AND substr(closed_at,1,7)=?", (ym,)).fetchone()
    o = owed(con)
    if not o["n"]:
        head = "nothing open"
    else:
        age = (_today() - dt.date.fromisoformat(o["oldest"])).days
        head = "open %d · %s · oldest %s · %s over %d days" % (o["n"], rs(o["p"]), "today" if age <= 0 else ("%d day%s" % (age, "" if age == 1 else "s")),
                                                              o["over"] or "none", OLD_DAYS)
    dz = None
    try:
        if _has(con, "clinic_day_revenue"):
            r = con.execute("SELECT total_amount_p FROM clinic_day_revenue WHERE business_date=?", (today,)).fetchone()
            dz = int(r[0]) // 100 if r and r[0] is not None else None
    except Exception:                                     # noqa: BLE001
        dz = None
    return dict(me=rl, head=head, new=[r for r in allr if r["st"] == "pending"], wait=wait, open=[r for r in allr if r["st"] == "open"], today=tod, docterz=dz,
                month="This month: received %d · %s · forgiven %d · %s" % (len(mon), rs(sum(p["amount_p"] for p in mon)), int(fg[0]), rs(fg[1])))


def month_rows(con, ym):
    """The month's balances for the Excel: every one marked on a slip of the month, or with money or a forgiving in it."""
    ensure(con)
    out = []
    for b in _q(con, "SELECT b.*, s.slip_no, s.clinic_id, s.name_seen, s.no_id_name FROM slip_balance b JOIN slip s ON s.id=b.slip_id WHERE b.state<>'back' "
                     "AND (substr(b.day,1,7)=? OR substr(b.closed_at,1,7)=? OR b.id IN (SELECT balance_id FROM slip_balance_pay WHERE state<>'undone' "
                     "AND substr(day,1,7)=?)) ORDER BY b.day, s.slip_no, b.id", (ym, ym, ym)):
        ps = _q(con, "SELECT * FROM slip_balance_pay WHERE balance_id=? AND state<>'undone' ORDER BY id", (b["id"],))
        left = b["amount_p"] - b["paid_p"]
        st = {"pending": "waiting OK", "open": "open", "paid": "paid", "forgiven": "forgiven %s" % rs(b["forgiven_p"])}[b["state"]]
        out.append([b["day"], b["slip_no"], _name(con, b), b["clinic_id"] or "", b["what"], b["amount_p"] / 100.0,
                    who_en(b["made_by"]) + ("" if not b["ok_by"] or b["ok_by"] == b["made_by"] else " · OK " + dm(b["ok_at"])),
                    " + ".join("%s %s %s%s" % (dm(p["day"]), rs(p["amount_p"]), MODE_EN[p["mode"]], "" if p["state"] == "accepted" else " (to accept)") for p in ps),
                    b["paid_p"] / 100.0, (left / 100.0) if b["state"] in ("pending", "open") else 0, st])
    return out


COLS = ["Slip day", "Slip", "Patient", "Clinic ID", "What", "Owed Rs", "Marked by", "Received", "Received Rs", "Left Rs", "State"]


def month_book(con, ym):
    from openpyxl import Workbook                         # noqa: PLC0415
    from openpyxl.styles import Font                      # noqa: PLC0415
    wb = Workbook()
    ws = wb.active
    ws.title = "Balances %s" % ym
    ws.append(COLS)
    for c in ws[1]:
        c.font = Font(bold=True)
    for r in month_rows(con, ym):
        ws.append(r)
    for i, w in enumerate((11, 8, 24, 10, 28, 10, 22, 34, 12, 10, 16)):
        ws.column_dimensions["ABCDEFGHIJK"[i]].width = w
    ws.freeze_panes = "A2"
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue()


# ---------------------------------------------------------------- the box on the desk (English for both logins: his 05:06, 30-Dec)
def desk_box(con, who):
    """What parchi_desk.page() puts on the desk of the two logins: the button (the desk moves it to its top row), the box, the 'To settle' note.
    '' for everyone else."""
    rl = role_of(con, who)
    if not rl:
        return ""
    try:
        reasons = [[k, e] for k, _h_, e in _SA().REASONS]
    except Exception:                                     # noqa: BLE001
        reasons = [["poor", "poor patient"], ["other", "other"]]
    js = json.dumps(dict(me=rl, api=API, reasons=reasons), ensure_ascii=False).replace("</", "<\\/")
    return BOX_HTML.replace("__B__", js)


BOX_HTML = r"""<style>
#balb{font:inherit;font-size:15px;font-weight:700;min-height:44px;padding:0 14px;border:1px solid #6b7b86;border-radius:8px;background:#fff;color:#14456e;cursor:pointer}
#balb.has{border:2px solid #9c2a20;color:#9c2a20}#balb.need{background:#9c2a20;color:#fff}
#balp{background:#fff;border:2px solid #9c2a20;border-radius:10px;padding:12px 14px;margin:8px 0 10px;font-size:14px;color:#1d2b36}
#balp button{font:inherit;min-height:40px;padding:0 14px;border:1px solid #9aa8b2;border-radius:8px;background:#fff;color:#1d2b36;cursor:pointer}
#balp button.g{border:0;background:#1f6b3a;color:#fff;font-weight:700}#balp button.gl{border:2px solid #1f6b3a;background:#e6f4ea;color:#1f6b3a;font-weight:700}
#balp button:disabled{opacity:.5}
#balp input{font:inherit;font-size:15px;min-height:38px;padding:5px 10px;border:1px solid #9aa8b2;border-radius:8px;background:#fff;width:auto;height:auto}
.blh{display:flex;align-items:center;gap:10px;flex-wrap:wrap}.blh b{font-size:16px;color:#9c2a20}.blh #balq{flex:1 1 220px;max-width:420px}.blh .r{margin-left:auto}
.blg{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-top:10px}.blg>div{display:flex;flex-direction:column;gap:8px;min-width:0}
.blg h4{margin:0;font-size:15px;color:#1d2b36}.blg h4.n{color:#9c2a20}
.blc{border:1px solid #d5dde3;border-radius:10px;padding:10px 12px;display:flex;flex-direction:column;gap:6px;background:#fff}.blc.n{border-color:#9c2a20;background:#fff7f6}
.blc .k{font-size:12px;font-weight:700;color:#9c2a20;text-transform:uppercase}.blc .t{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap}.blc .a{font-weight:700;color:#9c2a20}.blc .a.gn{color:#1f6b3a}
.blc .s{font-size:13px;color:#3b4a55}.blc .b{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.blf{display:flex;gap:8px;align-items:center;flex-wrap:wrap;padding:8px 10px;background:#fff;border:1px dashed #1f6b3a;border-radius:8px;font-size:14px}.blf input{flex:1 1 160px}
#balm{margin-top:8px;font-weight:600}#balm.ok{color:#1f6b3a}#balm.bad{color:#9c2a20}
.blt{border:1px solid #d5dde3;border-radius:10px;padding:8px 12px;font-size:13px;display:flex;flex-direction:column;gap:6px}.blt>div{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;align-items:center}
@media(min-width:761px){.dp-head #balb,.top #balb{min-height:34px;font-size:14px;padding:0 12px}#balp button{min-height:34px}}
#baln2{font:inherit;font-weight:700;min-height:36px;padding:0 14px;border:1px solid #14456e;border-radius:8px;background:#fff;color:#14456e;cursor:pointer}.blt button{margin-left:8px}.blc .a{white-space:nowrap}
@media(max-width:760px){.blg{grid-template-columns:minmax(0,1fr)}.blg>div{display:contents}.blt{order:9}.blc .t:not(.w){flex-wrap:nowrap}.blh>b{order:1}.blh .r{order:2}.blh #balq{order:3;flex:1 1 100%}.blh .s{order:4}
#baln2{display:block;margin:8px 0 0;min-height:44px}#balnote{margin:0 0 10px}#balb{margin:0 0 10px}#balp button{min-height:44px}#balp input{min-height:44px;font-size:16px}}
</style>
<div id="balw"><button type="button" id="balb" aria-expanded="false">Balances</button></div>
<div id="balnote"></div>
<section id="balp" hidden aria-label="Balances"></section>
<script>(function(){var B=__B__,A=B.api,OWN=B.me==='owner',D=null,F=null,open=false,busy=false,tm;
function $(i){return document.getElementById(i);}
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
function rs(n){return '₹'+Number(n||0).toLocaleString('en-IN');}
function call(p,b){var o={credentials:'same-origin',cache:'no-store'};if(b){o.method='POST';o.headers={'Content-Type':'application/json'};o.body=JSON.stringify(b);}
 return fetch(A+p,o).then(function(r){return r.json().catch(function(){return {ok:false,err:'HTTP '+r.status};});}).catch(function(){return {ok:false,err:'No connection -- try again.'};});}
function say(ok,t){var m=$('balm');if(!m)return;m.className=ok?'ok':'bad';m.textContent=(ok?'✓ ':'')+t;}
function sum(s){var b=$('balb');if(!s){return;}
 b.textContent='Balances'+(s.n?' · '+s.n+(OWN?' open':' · '+rs(Math.round(s.p/100))):'')+(s.need?' · '+s.need+(OWN?' need you':' to answer'):'');
 b.className=s.need?'has need':(s.n?'has':'');
 var t='';if(OWN&&s.need)t=(s.wait?s.wait+' new balance'+(s.wait===1?' needs':'s need')+' your OK':'')+(s.wait&&s.pays?' · ':'')+(s.pays?s.pays+' payment'+(s.pays===1?'':'s')+' to accept':'');
 else if(!OWN&&s.wait)t=s.wait+' balance'+(s.wait===1?'':'s')+' waiting for Dr Manoj\'s OK';
 var n=$('balnote'),h=t?'<div class="box" style="padding:10px 12px">'+esc(t)+' &nbsp;<button type="button" id="baln2">Open Balances</button></div>':'';
 if(n._t!==h){n._t=h;n.innerHTML=h;n.setAttribute('data-n',OWN?s.need:s.wait);var k=$('baln2');if(k)k.onclick=function(){show(true);};}
 if(open&&!F&&!busy&&document.activeElement!==$('balq'))load();}
function show(on){open=on;$('balp').hidden=!on;$('balb').setAttribute('aria-expanded',on?'true':'false');if(on){F=null;load(true);}}
$('balb').onclick=function(){show(!open);};
function load(top){var q=$('balq')?$('balq').value:'';return call('/list?q='+encodeURIComponent(q)).then(function(r){if(!r.ok){if(!D)$('balp').innerHTML='<div class="bad">'+esc(r.err||'')+'</div>';else say(false,r.err);return;}D=r.box;draw();
 if(top)$('balp').scrollIntoView({block:'nearest'});});}
function form(k,id){if(!F||F.k!==k||F.id!==id)return '';var f=F;
 if(f.t==='sure')return '<div class="blf"><b>'+esc(f.words)+'</b><button type="button" class="g" data-a="go">'+esc(f.yes||'Confirm')+'</button><button type="button" data-a="no">No</button></div>';
 if(f.t==='text')return '<div class="blf"><input id="bali" maxlength="160" placeholder="'+esc(f.ph)+'" value="'+esc(f.v||'')+'"><button type="button" class="g" data-a="send">'+esc(f.yes)+'</button><button type="button" data-a="no">Cancel</button></div>';
 if(f.t==='part')return '<div class="blf"><input id="bali" inputmode="numeric" placeholder="amount received" value="'+esc(f.v||'')+'"><button type="button" class="gl" data-a="pcash">Cash</button><button type="button" class="gl" data-a="pupi">UPI</button><button type="button" data-a="no">Cancel</button></div>';
 if(f.t==='why')return '<div class="blf"><span>Forgive '+rs(f.amt)+' — why?</span>'+B.reasons.map(function(r){return '<button type="button" data-a="why" data-v="'+esc(r[0])+'">'+esc(r[1])+'</button>';}).join('')+'<button type="button" data-a="no">Cancel</button></div>';
 return '';}
function bt(a,k,id,t,c){return '<button type="button"'+(c?' class="'+c+'"':'')+' data-a="'+a+'" data-k="'+k+'" data-id="'+id+'">'+t+'</button>';}
function pat(x){return '<b>'+esc(x.name||'(no name)')+'</b>'+(x.cid?' · ID '+esc(x.cid):'')+' · slip '+esc(x.no);}
function fresh(x){return '<div class="blc'+(OWN?' n':'')+'">'+(OWN?'<div class="k">New balance by '+esc(x.by)+'</div>':'')+'<div class="t"><div>'+pat(x)+' · '+esc(x.day)+' '+esc(x.at)+'</div><div class="a">'+rs(x.amt)+'</div></div>'+
 '<div class="s">'+esc(x.what)+(x.sums?' · '+esc(x.sums):'')+(OWN?'':' · waiting for Dr Manoj\'s OK')+'</div>'+
 '<div class="b">'+(OWN?bt('ok','b',x.id,'OK','g')+bt('back','b',x.id,'Send back…'):(x.off?bt('off','b',x.id,'Mistake? Take off'):''))+'</div>'+form('b',x.id)+'</div>';}
function paid(p){return '<div class="blc n"><div class="k">Payment taken by '+esc(p.by)+'</div><div class="t w"><div>'+pat(p)+' of '+esc(p.day)+' · '+esc(p.what)+'</div><div class="a gn">'+rs(p.amt)+' '+esc(p.mode)+' · '+esc(p.on)+' '+esc(p.at)+'</div></div>'+
 '<div class="s">'+esc(p.full)+' · the balance was '+rs(p.was)+'</div>'+(p.q?'<div class="s"><b>'+(OWN?'You asked':'Dr Manoj asks')+':</b> '+esc(p.q)+(p.a?' — <b>'+esc(p.by)+':</b> '+esc(p.a):'')+'</div>':'')+
 '<div class="b">'+(OWN?bt('accept','p',p.id,'Accept','g')+bt('ask','p',p.id,'Ask '+esc(p.by)+'…')+bt('undo','p',p.id,'Undo'):bt('answer','p',p.id,p.a?'Change the answer…':'Answer…','g'))+'</div>'+form('p',p.id)+'</div>';}
function row(x){return '<div class="blc"><div class="t"><div>'+pat(x)+' · '+esc(x.day)+' · '+esc(x.what)+'</div><div class="a">'+rs(x.left)+(x.left<x.amt?' left':'')+'</div></div>'+
 '<div class="s">'+(x.came?esc(x.came)+' · of '+rs(x.amt):'marked by '+esc(x.by)+' '+esc(x.at)+(x.sums?' · '+esc(x.sums):''))+(x.age>0?' · '+x.age+' day'+(x.age===1?'':'s'):'')+'</div>'+
 '<div class="b"><span class="s">'+rs(x.left)+' received —</span>'+bt('cash','b',x.id,'Cash','gl')+bt('upi','b',x.id,'UPI','gl')+(x.today?'':bt('part','b',x.id,'Part…'))+(OWN?bt('forgive','b',x.id,'Forgive…'):'')+(x.off?bt('off','b',x.id,'Take off'):'')+'</div>'+form('b',x.id)+'</div>';}
function draw(){var P=$('balp'),q=$('balq')?$('balq').value:'',had=$('balq')&&document.activeElement===$('balq'),d=D,ask=OWN?d.wait:d.wait.filter(function(p){return p.mine&&p.st==='queried';});
 var L=OWN?'<h4 class="n">Needs your OK · '+(d.new.length+ask.length)+'</h4>'+(d.new.map(fresh).join('')+ask.map(paid).join('')||'<div class="s">Nothing waits for you.</div>')
  :(ask.length?'<h4 class="n">Dr Manoj asks · '+ask.length+'</h4>'+ask.map(paid).join(''):'')+(d.new.length?'<h4>Waiting for Dr Manoj\'s OK · '+d.new.length+'</h4>'+d.new.map(fresh).join(''):'');
 var cash=0,upi=0;d.today.forEach(function(p){if(p.mode==='cash')cash+=p.amt;else upi+=p.amt;});
 var T='<div class="blt"><b>Taken today</b>'+(d.today.length?d.today.map(function(p){return '<div><span>'+pat(p)+' of '+esc(p.day)+' · '+esc(p.at)+' · by '+esc(p.by)+(p.st==='accepted'?'':' · with Dr Manoj to accept')+'</span><span><b>'+rs(p.amt)+' '+esc(p.mode)+'</b> '+(p.undo?bt('undo','t',p.id,'Mistake? Undo'):'')+'</span></div>'+form('t',p.id);}).join('')+
  '<div><span>Balances received today</span><b>'+rs(cash+upi)+' · cash '+rs(cash)+' · UPI '+rs(upi)+'</b></div>'+(d.docterz!=null?'<div><span>Docterz today '+rs(d.docterz)+' + balances</span><b>'+rs(d.docterz+cash+upi)+'</b></div>':''):'<span class="s">No balance money today.</span>')+
  '<span class="s">'+esc(d.month)+(OWN?' · <a href="'+A+'/month">Excel</a>':'')+'</span></div>';
 var O='<h4>Open balances · '+d.open.length+(d.new.length?' <span style="font-weight:400">('+d.new.length+' more wait'+(d.new.length===1?'s':'')+' for '+(OWN?'your':'Dr Manoj\'s')+' OK)</span>':'')+'</h4>'+(d.open.map(row).join('')||'<div class="s">'+(q?'No match.':'None open.')+'</div>');
 P.innerHTML='<div class="blh"><b>Balances</b><input id="balq" autocomplete="off" placeholder="find: Clinic ID / name / slip no. / mobile" aria-label="Find" value="'+esc(q)+'"><span class="s">'+esc(d.head)+'</span><button type="button" class="r" data-a="close">Close</button></div><div id="balm" aria-live="polite"></div>'+
  '<div class="blg">'+(OWN?'<div>'+L+T+'</div><div>'+O+'</div>':'<div>'+O+'</div><div>'+L+T+'</div>')+'</div><div class="s" style="font-size:13px;color:#3b4a55;margin-top:8px">Nothing goes into Docterz. The money counts on the day it comes.'+(OWN?'':' Only Dr Manoj can forgive a balance.')+'</div>';
 var qi=$('balq');qi.oninput=function(){clearTimeout(tm);tm=setTimeout(function(){F=null;load();},300);};if(had){qi.focus();qi.setSelectionRange(q.length,q.length);}
 var i=$('bali');if(i){i.focus();i.onkeydown=function(e){if(e.key==='Enter'&&F.t==='text'){e.preventDefault();act('send');}};}}
function find(k,id){var L=k==='b'?D.new.concat(D.open):D.wait.concat(D.today);return L.filter(function(x){return x.id===id;})[0];}
function post(p,b){if(busy)return;busy=true;$('balp').querySelectorAll('button').forEach(function(x){x.disabled=true;});
 call(p,b).then(function(r){busy=false;if(r.ok)F=null;load().then(function(){say(!!r.ok,r.ok?r.msg:(r.err||'Not saved.'));});if(r.ok&&window.DESK)DESK.refresh();});}
function sure(k,id,words,p,b,yes){F={t:'sure',k:k,id:id,words:words,p:p,b:b,yes:yes};draw();}
function payQ(k,x,n,m){sure('b',x.id,m+' '+rs(n)+', '+(x.name||'no name')+', slip '+x.no+(OWN?'':' · goes to Dr Manoj to accept'),'/pay',{id:x.id,amount:n,mode:m==='UPI'?'upi':'cash'});}
function act(a,k,id,v){var x=id?find(k==='t'?'p':k,id):null;
 if(a==='close')return show(false);if(a==='no'){F=null;return draw();}
 if(a==='go')return post(F.p,F.b);
 if(a==='send'){var t=$('bali').value.trim();if(!t&&F.must){say(false,'Write one line.');return;}F.b.text=t;F.v=t;return post(F.p,F.b);}
 if(a==='pcash'||a==='pupi'){var n=parseInt(($('bali').value||'').replace(/[^0-9]/g,''),10)||0,y=find('b',F.id);if(!n){say(false,'Write the amount.');return;}if(n>y.left){say(false,'Only '+rs(y.left)+' is left.');return;}return payQ('b',y,n,a==='pupi'?'UPI':'Cash');}
 if(a==='why'){var z=find('b',F.id);return sure('b',z.id,'Forgive '+rs(z.left)+', '+(z.name||'')+', slip '+z.no,'/forgive',{id:z.id,reason:v},'Forgive');}
 if(!x)return;
 if(a==='ok')return post('/ok',{id:id});if(a==='accept')return post('/accept',{id:id});
 if(a==='cash')return payQ('b',x,x.left,'Cash');if(a==='upi')return payQ('b',x,x.left,'UPI');
 if(a==='part')F={t:'part',k:'b',id:id};
 else if(a==='forgive')F={t:'why',k:'b',id:id,amt:x.left};
 else if(a==='back')F={t:'text',k:'b',id:id,ph:'a note for '+x.by,yes:'Send back',p:'/back',b:{id:id}};
 else if(a==='ask')F={t:'text',k:'p',id:id,ph:'your question, one line',yes:'Ask',must:1,p:'/query',b:{id:id}};
 else if(a==='answer')F={t:'text',k:'p',id:id,ph:'your answer, one line',yes:'Send',must:1,p:'/answer',b:{id:id}};
 else if(a==='off')return sure('b',id,'Take the balance off slip '+x.no+'? It becomes a plain slip.','/back',{id:id},'Take off');
 else if(a==='undo')return sure(k,id,'Undo '+rs(x.amt)+' '+x.mode+', slip '+x.no+'? The balance opens again.','/undo',{id:id},'Undo it');
 draw();}
$('balp').addEventListener('click',function(e){var b=e.target.closest('button');if(!b||busy||!D)return;act(b.getAttribute('data-a'),b.getAttribute('data-k'),Number(b.getAttribute('data-id'))||0,b.getAttribute('data-v'));});
window.BAL={sum:sum,show:show};
if(/[?&]bal=1/.test(location.search))show(true);
})();</script>"""


# ---------------------------------------------------------------- the doors
def init(app, db_getter, require_fn, audit_fn=None, unit="slips"):
    """Mount the doors (called by parchi_desk.init); touches no database (F-303)."""
    from flask import Response, jsonify, request          # noqa: PLC0415

    _U.update(db=db_getter, require=require_fn, audit=audit_fn, unit=unit)

    def door(name, methods, fn):
        def view():
            u, err = require_fn("maker", "checker", unit=_U["unit"])
            if err:
                return jsonify(ok=False, err="Not allowed."), 403
            who = str((u or {}).get("user", "") or "")
            con = db_getter()
            if not role_of(con, who):
                return jsonify(ok=False, err="Only Dr Manoj and Shavez work the balances."), 403
            f = request.get_json(force=True, silent=True) or {} if request.method == "POST" else request.args
            if not hasattr(f, "get"):
                f = {}
            try:
                return fn(con, who, f)
            except BalanceError as ex:
                return jsonify(ok=False, err=str(ex)), 200
            except _SA().AdjustError as ex:               # the discount's own refusal, in its own words
                return jsonify(ok=False, err=str(ex)), 200
            except sqlite3.OperationalError:
                return jsonify(ok=False, err="The system is busy -- try again."), 503
        view.__name__ = "s1732_balance_%s" % name
        app.add_url_rule(API + "/" + name, view.__name__, view, methods=methods)

    def said(fn, *keys):
        def run(con, who, f):
            i = int(re.sub(r"[^0-9]", "", str(f.get("id") or "")) or 0)
            return jsonify(ok=True, msg=fn(con, who, i, *[f.get(k) or "" for k in keys]))
        return run

    def d_mark(con, who, f):
        ids = [int(x) for x in (f.get("items") or []) if str(x).isdigit()][:12]
        out = mark(con, who, int(re.sub(r"[^0-9]", "", str(f.get("slip_id") or "")) or 0), ids)
        return jsonify(ok=True, msg="Slip %s: balance %s%s." % (out[0]["slip_no"], rs(sum(x["amount_p"] for x in out)),
                                                               "" if out[0]["state"] == "open" else " — waiting for Dr Manoj's OK"))

    def d_month(con, who, f):
        _may(con, who, "owner")
        ym = str(f.get("m") or "")[:7]
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", ym):
            ym = _today().isoformat()[:7]
        return Response(month_book(con, ym), mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": "attachment; filename=Balances_%s.xlsx" % ym, "Cache-Control": "no-store"})

    door("list", ["GET"], lambda con, who, f: jsonify(ok=True, box=box(con, who, str(f.get("q") or "")[:60])))
    door("month", ["GET"], d_month)
    door("mark", ["POST"], d_mark)
    door("ok", ["POST"], said(ok))
    door("back", ["POST"], said(back, "text"))
    door("pay", ["POST"], said(pay, "amount", "mode"))
    door("accept", ["POST"], said(accept))
    door("query", ["POST"], said(query, "text"))
    door("answer", ["POST"], said(answer, "text"))
    door("undo", ["POST"], said(undo))
    door("forgive", ["POST"], said(forgive, "reason", "text"))
    try:                                                  # a double tap writes one row (S1652 / S1659)
        import once_save                                  # noqa: PLC0415
        once_save.cover(r"^/finance/slips/desk/api/balance/(?:mark|pay)$", owner="parent")
    except Exception as ex:                               # noqa: BLE001 -- the doors work without it (the unique index, the amount left)
        print("slip_balance: once_save not joined: %s" % ex, file=sys.stderr)
    return True


def _html(s):                                             # for the evening check's grey line
    return _h.escape(str(s if s is not None else ""), quote=True)


def evening_html(con, day):
    """The evening check's one grey line -- no button, nobody asked to enter it. '' when the day has none."""
    mk = [r for r in marked(con, day)]
    if not mk:
        return ""
    return ('<div style="font-size:14px;color:#3b4a55;margin-top:6px">Balances: %s</div>'
            % " &middot; ".join("slip %s %s %s" % (_html(r["slip_no"]), _html(r["name"]), rs(r["amount_p"])) for r in mk))
