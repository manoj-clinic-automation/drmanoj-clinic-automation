#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_html_fix.py -- S1377_LAB_BUTTON_QUOTES (NK Pathology, session 709, 15-Dec-2026). URGENT, his word 17:35 and the
parent's parent_S715_nk_ok_buttons: Sukhveer's OK / Not OK buttons did nothing.

Cause: several lab pages write a value made by json.dumps -- a double-quoted string such as "labpc|r123" -- inside a
handler attribute that is itself double-quoted: onclick="jpost({a:'tap',k:'lab_ok',sid:null,bk:"labpc|r123"},this)".
The browser ends the attribute at bk: and the button runs nothing. Read live 15-Dec 17:3x from Ranjit's login:
/finance/lab/pending, 32 of 32 handlers dead (lab_journey_web._tid: OK, Not OK, SRL ko bheja, Reception ko di, Signed,
Back; the same pattern in the reception, balance and collection pages -- lab_collect._give_btn included).

Repair, in ONE place for every page of the lab: each text/html answer of the lab blueprint has, inside every
on...="..." handler attribute OUTSIDE <script> blocks, its inner double quotes written as &quot; -- what
html.escape(..., quote=True) on each value would have given. The browser turns &quot; back into " before it runs the
handler, so the code is the code the page meant. A sound attribute (no inner double quote) stays byte for byte.
lab_journey_web.py and lab_collect.py are NOT changed (both at drift 4); nothing is written anywhere.
Switch: /root/labdata/_off/HTML_FIX_OFF (the answers go out exactly as before).
"""
import os
import re

KIT = "S1377_LAB_BUTTON_QUOTES"
LAB_HOME = os.environ.get("LAB_HOME", "/root/labdata")
OFF = os.path.join(LAB_HOME, "_off", "HTML_FIX_OFF")
# a handler attribute: ` on<word>="`, then its value on one line up to the first `"` followed by white space, `>` or
# `/` (a quote inside the value -- the broken case -- is followed by a letter, a digit, `}`, `,` or `)`, never by those)
HANDLER = re.compile(r'(\son[a-z]+=")([^\n]*?)"(?=[\s>/])')
SCRIPT = re.compile(r'(<script\b.*?</script\s*>)', re.S | re.I)
STATS = {"pages": 0, "fixed": 0}


def _one(m, n):
    v = m.group(2)
    if '"' not in v:
        return m.group(0)
    n[0] += 1
    return m.group(1) + v.replace('"', "&quot;") + '"'


def fix(html):
    """(html, n) -- every inner double quote of every handler attribute outside <script> escaped; n = handlers mended."""
    n = [0]
    parts = SCRIPT.split(html)
    for i in range(0, len(parts), 2):                                      # even pieces: outside <script>...</script>
        if " on" in parts[i]:
            parts[i] = HANDLER.sub(lambda m: _one(m, n), parts[i])
    return ("".join(parts) if n[0] else html), n[0]


def after(resp):
    try:
        if os.path.exists(OFF) or resp.direct_passthrough or resp.is_streamed or resp.status_code != 200:
            return resp
        if (resp.mimetype or "") != "text/html":
            return resp
        body = resp.get_data(as_text=True)
        STATS["pages"] += 1
        new, n = fix(body)
        if n:
            STATS["fixed"] += n
            resp.set_data(new)
    except Exception:                                                      # noqa: BLE001 -- the answer as it was
        pass
    return resp


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py at import (before the blueprint is registered): one after_request on the lab blueprint."""
    if not getattr(bp, "_s1377", False):
        bp.after_request(after)
        bp._s1377 = True
    return bp
