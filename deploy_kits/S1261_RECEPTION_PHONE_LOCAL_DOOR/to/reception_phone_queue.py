#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""reception_phone_queue.py -- S1261_RECEPTION_PHONE_LOCAL_DOOR (13-Dec-2026, Sanjeevni session 685).

The reception phone's WhatsApp queue (table supplier_msg in /root/finance/finance.db) for a SERVER-SIDE job of another project.
The Scan App's ask (board message scanapp_S678_sanj, 12-Dec; the owner's FINAL 19:43): its daily renewals run
(/root/assetapp/renewals_one.py) sends the scooty / bike insurance reminders to Namit (Variety Stationers) by WhatsApp from the
reception phone, 1 month and 7 days before expiry, with no tap from anyone. The browser door of S1233
(POST /finance/api/supplier-msg/queue) takes the owner's session only; a server job has none -- so this module, imported by path.

    import importlib.util as u
    s = u.spec_from_file_location("reception_phone_queue", "/root/finance/reception_phone_queue.py")
    q = u.module_from_spec(s); s.loader.exec_module(q)
    q.queue(kind="renewal", vendor="Variety Stationers", to="<number>", text="...", caller="renewals_one")
        -> {"ok": True, "id": N, "status": "queued"}
         | {"ok": True, "id": N, "status": "<queued|sent|failed>", "already": True}     (same kind + supplier + text, same day)
         | {"ok": False, "error": "<off|caller|kind|vendor|text|no_number|hours|no_table|busy>", "message": "..."}
    q.status(N, caller="renewals_one")
        -> {"ok": True, "id", "kind", "status", "queued_at", "sent_at", "error"} | {"ok": False, "error": "no_such_message"|...}

Rules (the same as the S1233 door, read from the same settings table):
  - switch supplier_msg.ext_on ('0' refuses every call, here and at the browser door alike);
  - kind must be in supplier_msg.local_kinds (default 'renewal'); caller in supplier_msg.local_callers (default 'renewals_one');
  - 08:00 to 20:59 IST only (the phone sends as soon as it asks; no WhatsApp to a supplier at night) -- outside: error 'hours',
    nothing written, the caller tries at its next run;
  - the number is checked as a phone number and is NEVER answered back, printed or audited;
  - the same kind + supplier + text on the same day answers the first row (already) -- a daily run twice never sends twice.
The phone takes the row through /next and /done like every other row; a failed one is retried by the phone as a payment message is.
Staff screens count only payment kinds (neft, cheque), so these rows never appear on a staff list.
stdlib only; opens finance.db itself (FINANCE_DB, else beside this file); writes one supplier_msg row and one purchase_audit row.
Nothing else in finance is changed. CLI: --selfcheck [<finance.db>]   (reads only)
"""
import datetime as dt
import json
import os
import re
import sqlite3
import sys

KIT = "S1261_RECEPTION_PHONE_LOCAL_DOOR"
VERSION = "S1261"
HERE = os.path.dirname(os.path.abspath(__file__))
MAX_TEXT = 1500
HOUR_FROM, HOUR_TO = 8, 21            # 08:00 <= now < 21:00 IST
DEF_KINDS, DEF_CALLERS = "renewal", "renewals_one"


def _db_path(db_path=None):
    return db_path or os.environ.get("FINANCE_DB") or os.path.join(HERE, "finance.db")


def _now():
    """IST wall clock, whatever the process's TZ."""
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=5, minutes=30)).replace(tzinfo=None, microsecond=0)


def _setting(con, key, default=""):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
        return r[0] if r and r[0] is not None else default
    except sqlite3.Error:
        return default


def _list(con, key, default):
    return {w.strip().lower() for w in str(_setting(con, key, default) or "").split(",") if w.strip()}


def _digits(phone):
    """The same rule as purchase_app._wa_digits: '+91 98..', '098..', '98..' -> '9198..'; '' when unusable."""
    d = re.sub(r"\D", "", str(phone or ""))
    if len(d) == 10:
        d = "91" + d
    elif len(d) == 11 and d.startswith("0"):
        d = "91" + d[1:]
    return d if 12 <= len(d) <= 15 else ""


def _no(error, message):
    return {"ok": False, "error": error, "message": message}


def _connect(db_path):
    con = sqlite3.connect(_db_path(db_path), timeout=30, isolation_level=None)
    con.row_factory = sqlite3.Row
    return con


def queue(kind, vendor, to, text, caller, db_path=None, now=None):
    now = now or _now()
    try:
        con = _connect(db_path)
    except sqlite3.Error:
        return _no("no_table", "finance.db could not be opened.")
    try:
        if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='supplier_msg'").fetchone():
            return _no("no_table", "The reception-phone queue is not there.")
        if str(_setting(con, "supplier_msg.ext_on", "1")).strip().lower() in ("0", "off", "no", ""):
            return _no("off", "The reception-phone door is switched off.")
        who = str(caller or "").strip().lower()
        if not who or who not in _list(con, "supplier_msg.local_callers", DEF_CALLERS):
            return _no("caller", "This job may not send from the reception phone.")
        kind = str(kind or "").strip().lower()
        if kind not in _list(con, "supplier_msg.local_kinds", DEF_KINDS):
            return _no("kind", "This kind of message is not taken here.")
        vendor = re.sub(r"\s+", " ", str(vendor or "")).strip()[:80]
        if not vendor:
            return _no("vendor", "No supplier named.")
        text = str(text or "").replace("\r\n", "\n").strip()
        if not text or len(text) > MAX_TEXT:
            return _no("text", "The message is empty or longer than %d letters." % MAX_TEXT)
        num = _digits(to)
        if not num:
            return _no("no_number", "No WhatsApp number for %s." % vendor)
        if not (HOUR_FROM <= now.hour < HOUR_TO):
            return _no("hours", "Only between 08:00 and 21:00 IST; nothing queued.")
        vnorm = re.sub(r"[^A-Z0-9 ]+", "", vendor.upper()).strip() or vendor.upper()
        try:
            con.execute("BEGIN IMMEDIATE")
        except sqlite3.OperationalError:
            return _no("busy", "finance.db is busy; try at the next run.")
        try:
            day = now.strftime("%Y-%m-%d")
            r = con.execute("SELECT id, status FROM supplier_msg WHERE kind=? AND vendor_norm=? AND body=? AND substr(queued_at,1,10)=? "
                            "ORDER BY id LIMIT 1", (kind, vnorm, text, day)).fetchone()
            if r:
                con.execute("ROLLBACK")
                return {"ok": True, "id": r["id"], "status": r["status"], "already": True}
            ref = int(con.execute("SELECT COALESCE(MAX(ref), 0) + 1 FROM supplier_msg WHERE kind=?", (kind,)).fetchone()[0])
            cur = con.execute("INSERT INTO supplier_msg (month, vendor_norm, vendor, kind, ref, to_number, body, status, queued_at) "
                              "VALUES (?,?,?,?,?,?,?,?,?)",
                              (now.strftime("%Y-%m"), vnorm, vendor, kind, ref, num, text, "queued", now.isoformat()))
            mid = cur.lastrowid
            try:
                con.execute("INSERT INTO purchase_audit (at, who, action, ref, detail) VALUES (?,?,?,?,?)",
                            (now.isoformat(), "local:" + who, "supplier_msg_local_queued", str(mid),
                             json.dumps(dict(kit=KIT, kind=kind, vendor=vendor, chars=len(text)), ensure_ascii=False)))
            except sqlite3.Error:
                pass
            con.execute("COMMIT")
            return {"ok": True, "id": mid, "status": "queued"}
        except sqlite3.Error:
            try:
                con.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            return _no("busy", "finance.db refused the write; try at the next run.")
    finally:
        con.close()


def status(mid, caller, db_path=None):
    try:
        mid = int(mid)
    except (TypeError, ValueError):
        return _no("no_such_message", "No such message.")
    try:
        con = _connect(db_path)
    except sqlite3.Error:
        return _no("no_table", "finance.db could not be opened.")
    try:
        if str(caller or "").strip().lower() not in _list(con, "supplier_msg.local_callers", DEF_CALLERS):
            return _no("caller", "This job may not read the reception-phone queue.")
        try:
            r = con.execute("SELECT id, kind, status, queued_at, sent_at, last_error FROM supplier_msg WHERE id=?", (mid,)).fetchone()
        except sqlite3.Error:
            r = None
        if not r or str(r["kind"] or "").lower() not in _list(con, "supplier_msg.local_kinds", DEF_KINDS):
            return _no("no_such_message", "No such message.")
        return {"ok": True, "id": r["id"], "kind": r["kind"], "status": r["status"], "queued_at": r["queued_at"],
                "sent_at": r["sent_at"], "error": (r["last_error"] or "")[:120]}
    finally:
        con.close()


def selfcheck(db_path=None):
    con = sqlite3.connect("file:%s?mode=ro" % _db_path(db_path), uri=True, timeout=10)
    try:
        t = bool(con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='supplier_msg'").fetchone())
        return dict(version=VERSION, table=t, on=str(_setting(con, "supplier_msg.ext_on", "1")),
                    kinds=sorted(_list(con, "supplier_msg.local_kinds", DEF_KINDS)),
                    callers=sorted(_list(con, "supplier_msg.local_callers", DEF_CALLERS)))
    finally:
        con.close()


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--selfcheck":
        print(json.dumps(selfcheck(sys.argv[2] if len(sys.argv) > 2 else None)))
    else:
        print(__doc__.split("\n\n")[0])
