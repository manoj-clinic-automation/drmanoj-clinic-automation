#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""amir_punch.py -- has Amir punched on the biometric machine today?  And the red banner while he has not (Sanjeevni S830, 1-Jan-2027; D1792).

judge(today, now) -> (word, heard).  word: 'punched' . 'missing' . 'unknown'.  The punch file is read by reports_tile (the one reader of it for him).
The machine sends a punch the moment it is made and calls the server about every 12 seconds; att_silence_watch.py keeps the time of its last call.
A machine not heard for HEARD_MIN minutes, or a file that cannot be read, says nothing about him: 'unknown', and no banner.  Reads only.
Off: /root/finance/_off/AMIR_PUNCH_OFF or ALL_OFF."""
import json
import os
from datetime import datetime

STATE = os.environ.get("ASW_STATE", "/root/att_silence_watch.state.json")
HEARD_MIN = 15                                                  # the watch runs every five minutes


def off():
    here = os.path.dirname(os.path.abspath(__file__))
    return any(os.path.exists(os.path.join(here, "_off", f)) for f in ("ALL_OFF", "AMIR_PUNCH_OFF"))


def heard():
    try:
        with open(STATE, encoding="utf-8") as fh:
            t = str(json.load(fh).get("last_contact_iso") or "")
        return datetime.strptime(t[:19].replace("T", " "), "%Y-%m-%d %H:%M:%S")
    except (OSError, ValueError, AttributeError):
        return None


def judge(today, now):
    """today: a date; now: the naive IST time."""
    h = heard()
    if off():
        return "unknown", h
    try:
        import reports_tile                                    # noqa: PLC0415
        p = reports_tile._punched_today(today)
    except Exception:                                           # noqa: BLE001
        p = None
    if p:
        return "punched", h
    if p is None or h is None or abs((now - h).total_seconds()) > HEARD_MIN * 60:
        return "unknown", h
    return "missing", h


SAY = "Punch नहीं हुआ। AnyDesk से काम कर रहे हैं?"
CSS = """<style>#np{background:#b3261e;color:#fff;margin:0 -12px 10px;padding:10px 0 12px;position:sticky;top:0;z-index:3}#np~.bar{position:static}
#np .run{overflow:hidden;white-space:nowrap;font-size:23px;font-weight:700;line-height:1.4}#np .run span{display:inline-block;padding-right:48px;animation:run 9s linear infinite}@keyframes run{to{transform:translateX(-100%)}}
#np form{display:flex;gap:8px;padding:8px 12px 0;margin:0}#np form>*{flex:1;min-height:48px;padding:6px 4px;white-space:nowrap;font-size:15px;font-weight:700;border-radius:12px;border:2px solid #fff;background:#fff;color:#8c1d18;display:grid;place-items:center;text-decoration:none}#np form>a{background:none;color:#fff}#np form>input{display:none}
@media(prefers-reduced-motion:reduce){#np .run{white-space:normal;padding:0 12px}#np .run span{animation:none;padding:0}#np .run span+span{display:none}}</style>"""
# the page asks every 20 seconds and takes the banner away by itself; what he is typing stays
ASK = ("<script>setInterval(function(){fetch('/finance/amir?punch=1').then(function(r){return r.json()}).then(function(j){var b=document.getElementById('np');"
       "if(b&&!j.missing)b.remove()}).catch(function(){})},20000)</script>")


def banner(step1):
    """The banner: 'by AnyDesk' answers it, the other button leads to the punch step (step1: its address, escaped)."""
    return ("%s<div id=np role=alert><div class=run><span>%s</span><span aria-hidden=true>%s</span><span aria-hidden=true>%s</span></div>"
            "<form method=post action='/finance/amir/job'><input type=hidden name=key value='punch'><button name=v value='remote'>हाँ, AnyDesk से</button>"
            "<a href='%s'>नहीं, punch करता हूँ</a></form></div>%s" % (CSS, SAY, SAY, SAY, step1, ASK))
