#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""switches.py -- S1247_SWITCHES_ONE_PLACE (Scan App S683, 13-Dec-2026). His word 08:13 IST: "It lists only few switches, not the recent
ones ... it should be such that this section is well made, proper, and gets updated whenever a new switch is created so that all the
switch I know are at this place."

WHAT IT IS
    A part of the asset app, mounted from scanapp_home.py's init (one guarded block): if this file is absent or cannot load, the old card
    (sorting_desk's eleven) is served exactly as before. It edits no other file. At mount it re-binds, as earlier kits do:
      sorting_desk.switches_card            -- The month page's card (#s551switches)
      jinja global s551_switches_card       -- the front page's card (asset_register's hook)
      the view of /desk/switch (s551_switch) -- the one tap that switches any listed switch (the owner only, as before)
    THE CARD: every switch of the scan app in one place, grouped by area, each with one line on what it does and ON / OFF.
      REGISTRY below is the list. A later kit adds its switch with register(key, label, area, what) at its own mount -- and if it forgets,
      THE NET still shows it: at start-up the app's own .py files are read for switch keys (a quoted key with a dot ending '.on', '_on' or
      '.many'), and the settings table for such keys; anything not in the register is listed under "Found, not yet described" with its
      key, and can be switched like the rest.
      The finance app's switches made for the same work (Darpan's vehicles card; Sukhveer's morning-list line) are shown read-only with a
      link to the page that switches them -- this file never writes the finance database.
    Switching sj.on ON also writes sj.since (staff_jobs' own rule: nothing before the switch-on is ever late), as its own page does.
"""
import datetime
import functools
import os
import re
import sqlite3
import sys

from flask import redirect, render_template_string, request, url_for
from markupsafe import Markup

VERSION = "S1247"
AR = None
SD = None
MOUNTED = False
OLD = {}
FIN_DB = os.environ.get("FINANCE_DB_FOR_SCANS", "/root/finance/finance.db")
_IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
AREAS = ("Scanning & papers", "Sorting desk", "Stock & procedure room", "Machines, vehicles & repairs", "Licences & staff jobs")
# (key, label, area, what it does, default when the setting is absent)
REGISTRY = [
    ("scan.cv", "Smart scanner", "Scanning & papers", "Reception's camera finds the paper's edges and straightens it.", "off"),
    ("scan.lanes5", "Reception buttons", "Scanning & papers", "The five lane buttons on reception's scan screen.", "off"),
    ("recent.on", "Recent scans on the home page", "Scanning & papers", "The last scans listed at the top of the scan-app home.", "off"),
    ("reader_watch.on", "Message me when reading stops", "Scanning & papers", "A WhatsApp to you when scans stop being read.", "on"),
    ("desk.on", "Sorting desk for Shavez", "Sorting desk", "Shavez sorts the clinic papers on the desk.", "off"),
    ("desk.yuvika", "Yuvika slips on the desk", "Sorting desk", "Yuvika's slips come to the desk to be joined to their bill.", "off"),
    ("desk.cn", "Credit notes on the desk", "Sorting desk", "Credit notes come to Shavez's desk (you see them always).", "off"),
    ("bar.goto", "Go to menu for Shavez", "Sorting desk", "Shavez gets the Go to menu (you see it always).", "off"),
    ("stationery.issue_on", "Stationery diya for managers", "Stock & procedure room", "Shavez can record stationery given out.", "off"),
    ("stationery.many", "Stationery: many items on one screen", "Stock & procedure room", "The issue screen takes several items at once.", "off"),
    ("proc.morning", "Kal ke procedures for Shavez", "Stock & procedure room", "Shavez's next-morning procedure-room screen.", "off"),
    ("machine.on", "Machine pages for Shavez", "Machines, vehicles & repairs", "Shavez opens the machines' pages.", "off"),
    ("batteries.on", "Batteries for Shavez", "Machines, vehicles & repairs", "Shavez sees the clinic and lab battery places.", "off"),
    ("rm.on", "Repair & maintenance for Shavez", "Machines, vehicles & repairs", "Shavez enters repairs and services.", "off"),
    ("rm.quick_on", "Quick service log for Shavez", "Machines, vehicles & repairs", "Shavez logs a service in three taps (his portal tile too).", "off"),
    ("rm.diesel_on", "Genset diesel for Shavez", "Machines, vehicles & repairs", "Shavez enters genset diesel refills.", "off"),
    ("rm.vehicles_staff_on", "Vehicle readings for staff", "Machines, vehicles & repairs", "Shavez and reception enter fuel and meter readings.", "off"),
    ("s1218.on", "Computers & statements for Shavez", "Machines, vehicles & repairs", "Shavez sees the Computers page and supplier statements.", "off"),
    ("lic.on", "Licences & agreements for Shavez", "Licences & staff jobs", "Shavez sees the Licences page (your personal papers stay yours).", "off"),
    ("sj.on", "Sukhveer's jobs", "Licences & staff jobs", "His page, his count screen and his morning line; nothing before the switch-on is late.", "off"),
]
# The finance app's switches made for the same work: shown read-only, switched on their own page.
FINANCE = (("gaadiyan.on", "Darpan's vehicles card (गाड़ियाँ)", "His monthly vehicle check, PUCs and services, on his list.",
            "https://followup.dr-manoj.in/finance/monthjobs/gaadiyan", "mj"),)
FIX = "S1248"                                                         # S1248: Sukhveer's list line is governed by sj.on above
NOT_SWITCHES = {"read.sarvam", "read.pharmacy_cn", "read.stock_voucher", "read.summary_every_lane", "read.summary_recognise"}   # Claude reading: its own page
_NET_RE = re.compile(r"""["']([a-z0-9]+(?:[._][a-z0-9]+)*\.(?:[a-z0-9_]*_on|on|many))["']""")
NET = {}                                                              # key -> the file it was found in (filled at mount)


def register(key, label, area, what, default="off"):
    """A later kit's switch: one line at its own mount. Idempotent by key (a second call updates the words)."""
    for i, r in enumerate(REGISTRY):
        if r[0] == key:
            REGISTRY[i] = (key, label, area if area in AREAS else "Licences & staff jobs", what, default)
            return
    REGISTRY.append((key, label, area if area in AREAS else "Licences & staff jobs", what, default))


def _setting(db, key):
    try:
        r = db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return r[0] if r else None
    except sqlite3.Error:
        return None


def is_on(db, key, default="off"):
    v = _setting(db, key)
    v = (default if v is None else str(v)).strip().lower()
    return v in ("on", "1", "yes", "true")


def _state_special(db, key):
    """The two switches whose reader is more than the setting: the smart scanner needs its library on disk."""
    if key == "scan.cv":
        try:
            return bool(AR._scan_cv_on())
        except Exception:                                            # noqa: BLE001
            return None
    if key == "desk.on" and SD is not None and callable(getattr(SD, "desk_on", None)):
        try:
            return bool(SD.desk_on(db))
        except Exception:                                            # noqa: BLE001
            return None
    return None


def scan_net(app_dir):
    """THE NET: switch keys named in the app's own code, and in the settings table, that the register does not hold."""
    found = {}
    try:
        for f in sorted(os.listdir(app_dir)):
            if not re.fullmatch(r"[A-Za-z0-9_]+\.py", f) or "BACKUP" in f or f.startswith(("patch_", "diag_", "inspect_", "smoke_", "delete_")):
                continue
            try:
                t = open(os.path.join(app_dir, f), encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            for k in _NET_RE.findall(t):
                found.setdefault(k, f)
    except OSError:
        pass
    return found


def rows(db):
    known = {r[0] for r in REGISTRY} | {f[0] for f in FINANCE if f[0]}   # the finance app's are shown in their own group
    out = []
    for area in AREAS:
        items = []
        for key, label, ar_, what, default in REGISTRY:
            if ar_ != area:
                continue
            sp = _state_special(db, key)
            items.append({"key": key, "label": label, "what": what, "on": is_on(db, key, default) if sp is None else sp})
        if items:
            out.append({"area": area, "sw": items})
    extra = dict(NET)
    try:
        for (k,) in db.execute("SELECT key FROM settings"):
            if k and _NET_RE.fullmatch('"%s"' % k):
                extra.setdefault(k, "settings")
    except sqlite3.Error:
        pass
    found = [{"key": k, "label": k, "what": "Found in %s -- not yet described." % w, "on": is_on(db, k)}
             for k, w in sorted(extra.items()) if k not in known and k not in NOT_SWITCHES]
    if found:
        out.append({"area": "Found, not yet described", "sw": found})
    return out


def finance_rows():
    out = []
    con = None
    try:
        if os.path.isfile(FIN_DB):
            con = sqlite3.connect("file:%s?mode=ro" % FIN_DB, uri=True, timeout=3)
    except sqlite3.Error:
        con = None
    for key, label, what, href, kind in FINANCE:
        st = None
        if key and kind == "mj" and con is not None:
            try:
                r = con.execute("SELECT value FROM mj_setting WHERE key=? ORDER BY id DESC LIMIT 1", (key,)).fetchone()
                st = bool(r) and str(r[0]).strip() == "1"
            except sqlite3.Error:
                st = None
        out.append({"label": label, "what": what, "href": href, "on": st})
    if con is not None:
        con.close()
    return out


# ---- S1325 (Scan App S700, 14-Dec-2026): 'What went out' -- his FINAL mock-up FNkGRC9TtmVZ4dXPNzaL1Q ("a short list on your Switches
# card: date . to whom . sent or waiting"). Sanjeevni's table supplier_msg in finance.db, read ONLY; the scan app's kinds only.
S1325 = True
SENT_KINDS = ("renewal", "stationery", "procroom")
SENT_WHAT = {"renewal": "renewal reminder", "stationery": "stationery order", "procroom": "procedure room order"}
SENT_ST = {"sent": ("sent", "#2b6e4f"), "queued": ("waiting", "#a9730e"), "failed": ("not sent", "#b23a2e"), "skipped": ("skipped", "#8a97a5")}


def _dm(s):
    s = str(s or "")
    return "%s-%s" % (s[8:10], s[5:7]) if len(s) >= 10 and s[4] == "-" and s[7] == "-" else ""


def sent_rows(days=30, n=20):
    """[{day, to, what, st, col}] newest first -- or None when finance.db cannot be read (the card then shows nothing of it)."""
    con = None
    try:
        if not os.path.isfile(FIN_DB):
            return None
        con = sqlite3.connect("file:%s?mode=ro" % FIN_DB, uri=True, timeout=3)
        since = (datetime.datetime.now(_IST) - datetime.timedelta(days=days)).strftime("%Y-%m-%d")
        q = ("SELECT vendor, kind, status, queued_at, sent_at FROM supplier_msg WHERE kind IN (%s) AND substr(queued_at,1,10) >= ? "
             "ORDER BY queued_at DESC, id DESC LIMIT ?" % ",".join("?" * len(SENT_KINDS)))
        rows = con.execute(q, SENT_KINDS + (since, int(n))).fetchall()
    except sqlite3.Error:
        return None
    finally:
        if con is not None:
            con.close()
    out = []
    for vendor, kind, status, queued_at, sent_at in rows:
        st, col = SENT_ST.get(str(status or ""), (str(status or "?"), "#5A5A55"))
        out.append({"day": _dm(sent_at if status == "sent" and sent_at else queued_at), "to": str(vendor or "?"),
                    "what": SENT_WHAT.get(str(kind or ""), str(kind or "")), "st": st, "col": col})
    return out
# ---- S1325 end


CARD_TPL = """<div class=card id=s551switches style="padding:14px 16px">
<div style="display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:8px;margin-bottom:8px">
<b style="font-size:17px;color:#2c4258">Switches — every on / off in one place</b>
<span style="font-size:13px;color:#5A5A55">{{n_on}} on · {{n_off}} off · tap to change</span></div>
{% for g in groups %}<div style="margin:10px 0 4px;font-size:12px;font-weight:700;letter-spacing:.04em;color:#5A5A55;text-transform:uppercase">{{g.area}}</div>
<div style="border:1px solid #E3E6EA;border-radius:8px;overflow:hidden">
{% for s in g.sw %}<form method=post action="{{url_for('s551_switch')}}" style="display:flex;align-items:center;justify-content:space-between;gap:12px;margin:0;padding:8px 12px;{{'border-top:1px solid #EEF0F2;' if not loop.first}}background:#FFFFFF">
<input type=hidden name=key value="{{s.key}}"><input type=hidden name=on value="{{'0' if s.on else '1'}}"><input type=hidden name=back value="{{back}}">
<span style="font-size:14px;line-height:1.3"><b style="font-weight:600">{{s.label}}</b><span style="display:block;font-size:12.5px;color:#5A5A55">{{s.what}}</span></span>
<button style="flex:none;min-width:58px;padding:6px 12px;border:0;border-radius:14px;font-size:12.5px;font-weight:700;color:#FFFFFF;background:{{'#2b6e4f' if s.on else '#8a97a5'}}" title="tap to switch {{'off' if s.on else 'on'}}">{{'ON' if s.on else 'OFF'}}</button></form>
{% endfor %}</div>{% endfor %}
<div style="margin:12px 0 4px;font-size:12px;font-weight:700;letter-spacing:.04em;color:#5A5A55;text-transform:uppercase">In the finance app — switched on their own page</div>
<div style="border:1px solid #E3E6EA;border-radius:8px;overflow:hidden">
{% for s in fin %}<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;padding:8px 12px;{{'border-top:1px solid #EEF0F2;' if not loop.first}}background:#FAFBFC">
<span style="font-size:14px;line-height:1.3"><b style="font-weight:600">{{s.label}}</b><span style="display:block;font-size:12.5px;color:#5A5A55">{{s.what}}</span></span>
<span style="flex:none;font-size:12.5px;white-space:nowrap">{% if s.on is not none %}<b style="color:{{'#2b6e4f' if s.on else '#8a97a5'}}">{{'ON' if s.on else 'OFF'}}</b> · {% endif %}<a href="{{s.href}}">open ›</a></span></div>
{% endfor %}</div>
{% if sent is defined and sent is not none %}<div id=s1325sent style="margin:12px 0 4px;font-size:12px;font-weight:700;letter-spacing:.04em;color:#5A5A55;text-transform:uppercase">What went out — the reception phone, last 30 days</div>
{% if sent %}<div style="border:1px solid #E3E6EA;border-radius:8px;overflow:hidden">
{% for m in sent %}<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;padding:7px 12px;{{'border-top:1px solid #EEF0F2;' if not loop.first}}background:#FFFFFF">
<span style="font-size:14px;line-height:1.3">{{m.day}} · <b style="font-weight:600">{{m.to}}</b> <span style="font-size:12.5px;color:#5A5A55">{{m.what}}</span></span>
<b style="flex:none;font-size:12.5px;color:{{m.col}}">{{m.st}}</b></div>
{% endfor %}</div>{% else %}<p style="margin:2px 0 0;font-size:13px;color:#5A5A55">Nothing has gone out in the last 30 days.</p>{% endif %}{% endif %}
<p style="margin:10px 0 0;font-size:13px"><a href="{{url_for('admin')}}#claude-reads">Claude reading →</a> <span style="color:#5A5A55">· a new switch joins this card by itself</span></p></div>"""


def card(back=None):
    """The owner's card (the month page and the front page). '' for anyone else; the OLD card on any fault here."""
    try:
        if SD is None or not SD._owner():                            # sorting_desk's own owner test, as the old card
            return ""
    except Exception:                                                # noqa: BLE001
        return ""
    try:
        db = AR.get_db()
        groups = rows(db)
        n = [s["on"] for g in groups for s in g["sw"]]
        return Markup(render_template_string(CARD_TPL, groups=groups, fin=finance_rows(), sent=sent_rows(), back=back or AR._here(full=True),
                                             n_on=sum(1 for x in n if x), n_off=sum(1 for x in n if not x)))
    except Exception as ex:                                          # noqa: BLE001
        print("S1247 card: %s" % ex, file=sys.stderr)
        return OLD["card"](back) if OLD.get("card") else ""


def _now_s():
    return datetime.datetime.now(_IST).strftime("%Y-%m-%d %H:%M:%S")


def switch():
    """The one tap: any switch on the card (the register, or one the net found). The owner only (the route's gate, as before)."""
    key = (request.form.get("key") or "").strip()
    on = request.form.get("on") or ""
    db = AR.get_db()
    allowed = {r[0] for r in REGISTRY} | {k for g in rows(db) for k in (s["key"] for s in g["sw"])}
    if key not in allowed or key in NOT_SWITCHES or on not in ("0", "1"):
        from flask import abort                                      # noqa: PLC0415
        abort(400)
    old = _setting(db, key)
    was_on = is_on(db, key, next((r[4] for r in REGISTRY if r[0] == key), "off"))
    db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (key, "on" if on == "1" else "off"))
    if key == "sj.on" and on == "1" and not was_on:                  # staff_jobs' own rule: the switch-on is the start line
        db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('sj.since',?)", (_now_s(),))
    try:
        SD._audit_desk(db, "switch", {"key": key, "from": old, "to": "on" if on == "1" else "off", "by": "S1247"})
    except Exception:                                                # noqa: BLE001
        pass
    db.commit()
    back = None
    try:
        back = AR._safe_from(request.form.get("back"))
    except Exception:                                                # noqa: BLE001
        back = None
    return redirect(back or url_for("s551_desk"))


def _bind():
    """Re-bind the card (both pages) and the tap. Safe to call twice."""
    if SD is None:
        return False
    if "card" not in OLD and callable(getattr(SD, "switches_card", None)):
        OLD["card"] = SD.switches_card
    SD.switches_card = card
    AR.app.jinja_env.globals["s551_switches_card"] = card
    if "s551_switch" in AR.app.view_functions:
        if "view" not in OLD:
            OLD["view"] = AR.app.view_functions["s551_switch"]
        AR.app.view_functions["s551_switch"] = AR.owner_required(switch)
        return True
    return False


def _late():
    if OLD.get("late_done"):
        return None
    OLD["late_done"] = True
    try:
        _bind()
    except Exception as ex:                                          # noqa: BLE001
        print("S1247 switches NOT bound: %s" % ex, file=sys.stderr)
    return None


def init(ar, home_mod=None):
    """Called from scanapp_home.py's init (S1247): the net read once, then the card and the tap re-bound (now, and again at the first request
    in case sorting_desk mounts after us)."""
    global AR, SD, MOUNTED
    AR = ar
    SD = sys.modules.get("sorting_desk")
    NET.clear()
    NET.update(scan_net(os.path.dirname(os.path.abspath(getattr(ar, "__file__", __file__)))))
    ok = _bind()
    ar.app.before_request(_late)
    MOUNTED = ok or SD is not None
    return VERSION
