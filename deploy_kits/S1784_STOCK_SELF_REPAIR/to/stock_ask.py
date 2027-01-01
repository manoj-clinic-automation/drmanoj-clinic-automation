#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""stock_ask.py -- S1784_STOCK_SELF_REPAIR (the parent, session 831, 1-Jan-2027; F-2566; the owner's 'Go' 06:00).

When the stock build sets a PURCHASE report aside (spine_state.json, 'aside'), Amir is asked on WhatsApp to export the pair again: once a day,
08:00 to 21:00, on the road his own messages already use (supplier_msg kind 'amir_visit', the number in setting amir_visit.amir_to, never
printed).  Sale and stock reports come again by themselves every day: nobody is asked for them.  The build drops the line by itself when a
fitting report arrives.  Called by doctor_core.py --run (every 15 minutes).  Writes one supplier_msg row, nothing else.
Off: setting stock_ask.on = off, or /root/finance/_off/S1784, or ALL_OFF.
"""
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.environ.get("DOCTOR_SPINE_STATE") or os.path.join(HERE, "spine", "spine_state.json")
OFF = tuple(os.path.join(os.environ.get("STOCK_ASK_OFF", os.path.join(HERE, "_off")), x) for x in ("S1784", "ALL_OFF"))
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
WINDOW = ("08:00", "21:00")
WHO = "AMIRAGAIN"


def now():
    return dt.datetime.now(IST)


def _setting(con, k, d=""):
    r = con.execute("SELECT value FROM setting WHERE key=?", (k,)).fetchone()
    return str(r[0]) if r and r[0] is not None else d


def _dmy(iso):
    return "%s-%s-%s" % (iso[8:10], iso[5:7], iso[:4])


def purchase(aside):
    return [a for a in aside or [] if str(a.get("family") or "").startswith("PURCHASE_") and re.match(r"^\d{4}-\d\d-\d\d$", str(a.get("date_from") or ""))
            and re.match(r"^\d{4}-\d\d-\d\d$", str(a.get("date_to") or ""))]


def text(aside):
    """One instruction, what he types into Marg, nothing else (D1776)."""
    spans = sorted({(a["date_from"], a["date_to"]) for a in purchase(aside)})
    out = ["*SANJEEVNI MEDICOS*", "Marg से ये 2 report फिर निकालिए:", "1. Item-detail purchase", "2. Bill-wise purchase"]
    for a, b in spans:
        out.append("FROM %s TO %s" % (_dmy(a), _dmy(b)))
    return "\n".join(out)


def tick(con, t=None, state=None):
    t = t or now()
    if any(os.path.exists(f) for f in OFF) or _setting(con, "stock_ask.on", "on").strip().lower() == "off":
        return "stock_ask: off"
    if state is None:
        try:
            with open(STATE, encoding="utf-8") as fh:
                state = json.load(fh) or {}
        except (OSError, ValueError):
            return "stock_ask: no state"
    aside = purchase(state.get("aside")) if state.get("passed") else []
    if not aside:
        return "stock_ask: nothing aside"
    if not WINDOW[0] <= t.strftime("%H:%M") < WINDOW[1]:
        return "stock_ask: waits for 08:00"
    day = t.strftime("%Y-%m-%d")
    if con.execute("SELECT 1 FROM supplier_msg WHERE month=? AND vendor_norm=? AND kind='amir_visit'", (day, WHO)).fetchone():
        return "stock_ask: asked today"
    to = re.sub(r"\D", "", _setting(con, "amir_visit.amir_to"))
    con.execute("INSERT OR IGNORE INTO supplier_msg (month, vendor_norm, vendor, kind, ref, to_number, body, status, queued_at) VALUES (?,?,?,?,?,?,?,?,?)",
                (day, WHO, "Purchase reports again (Amir)", "amir_visit", 1, to or None, text(aside), "queued" if to else "skipped", t.isoformat()))
    con.commit()
    return "stock_ask: Amir asked" if to else "stock_ask: no number for Amir"


def said(con, aside):
    """For the doctor's line: 'Amir asked 10:07' or ''."""
    if not purchase(aside):
        return ""
    since = min(str(a.get("since") or "") for a in aside)[:10]
    r = con.execute("SELECT queued_at, status FROM supplier_msg WHERE vendor_norm=? AND kind='amir_visit' AND month>=? ORDER BY id DESC LIMIT 1", (WHO, since)).fetchone()
    return "Amir asked %s%s" % (str(r[0])[5:16].replace("T", " "), "" if r[1] in ("queued", "sent") else " (not sent)") if r else ""


if __name__ == "__main__":
    import sqlite3
    c = sqlite3.connect(os.path.join(HERE, "finance.db"), timeout=30)
    print(tick(c) if sys.argv[1:] == ["tick"] else "by hand: tick")
    c.close()
