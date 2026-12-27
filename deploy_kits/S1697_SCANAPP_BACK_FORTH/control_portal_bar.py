#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""portal_bar.py -- S1324_SCANAPP_PORTAL_HOME_BAR (Scan App S700, 14-Dec-2026).

The parent's ask (board message parent_S697_bhawna_home_scanapp) on the owner's FINAL mock-up M2RCeCApPEmLUaUe96GUxZ (board 'Inside any
page', his FINAL 09:28 IST 14-Dec): Dr Bhawna's new portal home opens the Scan App from its 'Scan a paper' tile; every Scan App page she
lands on carries the fixed green 'Portal home' bar at the top, so she can always get back to her home (/portal/ opens her home).

How: one after_request hook. For the logins in WHO only (bhawna), on a 200 text/html answer that has a <body> tag and no bar yet, the bar
(one style block, one line, one spacer) is put right after <body ...>. Every other login, every JSON / file / redirect / error answer and
every encoded answer is left byte for byte as it was. Any fault in here leaves the answer as it was (never a broken page).
Mounted by ONE guarded block in scanapp_home.init (after S1247's). Undo: the kit's undo line (scanapp_home.py put back, this file out).
"""
import re
import sys

from flask import g

VERSION = "S1324"
# S1347 (Scan App S700, 15-Dec-2026): the parent's S706 ask (his word 14-Dec 21:53 + 15-Dec 05:13) -- the new staff homes: the bar's
# logins are the scan app's setting portal_bar.who (names, comma or space between; set at the install); absent -> WHO below.
S1347 = True
WHO = ("bhawna", "shivani", "alisha", "shavez", "sukhveer", "ranjit", "sandeep", "surendra", "vikky")   # the default (S1347)
WHO_KEY = "portal_bar.who"
HOME = "/portal/"                       # same origin; the portal opens each login's own home
BAR_H = 64
AR = None
MOUNTED = False
_BODY = re.compile(r"<body\b[^>]*>", re.I)

BAR = ('<style id="s1324css">'
       '#s1324bar{position:fixed;top:0;left:0;right:0;z-index:65;height:%dpx;box-sizing:border-box;display:flex;align-items:center;gap:10px;'
       'background:#0E6E5C;color:#fff;padding:10px 12px;box-shadow:0 2px 6px rgba(0,0,0,.22);'
       'font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}'
       '#s1324bar a{display:flex;align-items:center;gap:6px;background:#fff;color:#0E6E5C;font-size:14px;font-weight:800;border-radius:10px;'
       'padding:9px 12px;min-height:44px;box-sizing:border-box;text-decoration:none;white-space:nowrap}'
       '#s1324bar span{font-size:15px;font-weight:700;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}'
       '.s1324sp{height:%dpx}'
       '.s440bar{top:%dpx!important}'
       '</style>'
       '<div id="s1324bar"><a href="%s">'
       '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#0E6E5C" stroke-width="2.2" stroke-linecap="round" '
       'stroke-linejoin="round" aria-hidden="true"><path d="M3 11l9-7 9 7"/><path d="M5 10v10h14V10"/></svg>Portal home</a>'
       '<span>Scan App</span></div><div class="s1324sp" aria-hidden="true"></div>') % (BAR_H, BAR_H, BAR_H, HOME)


def _who():
    """The login of this request, lower case; '' when there is none."""
    u = getattr(g, "user", None)
    if u is None and AR is not None and callable(getattr(AR, "current_user", None)):
        u = AR.current_user()
    if u is None:
        return ""
    try:
        return str(u["username"] or "").strip().lower()
    except Exception:                                                # noqa: BLE001
        return ""


def who_list():
    """The logins that get the bar: the setting portal_bar.who when it is there (an empty one = nobody), else WHO."""
    try:
        if AR is not None and callable(getattr(AR, "setting_or", None)):
            v = AR.setting_or(WHO_KEY, None)
            if v is not None:
                return tuple(x for x in re.split(r"[\s,]+", str(v).strip().lower()) if x)
    except Exception as ex:                                          # noqa: BLE001
        print("S1347 portal bar list: %s" % ex, file=sys.stderr)
    return WHO


def _after(resp):
    try:
        if resp.status_code != 200 or resp.direct_passthrough or resp.is_streamed:
            return resp
        if (resp.mimetype or "") != "text/html" or resp.headers.get("Content-Encoding"):
            return resp
        if _who() not in who_list():
            return resp
        h = resp.get_data(as_text=True)
        if 'id="s1324bar"' in h:
            return resp
        m = _BODY.search(h)
        if not m:
            return resp
        resp.set_data(h[:m.end()] + BAR + h[m.end():])
    except Exception as ex:                                          # noqa: BLE001
        print("S1324 portal bar: %s" % ex, file=sys.stderr)
    return resp


def init(ar, home_mod=None):
    """Called from scanapp_home.py's init (S1324): the hook added once."""
    global AR, MOUNTED
    AR = ar
    if not MOUNTED:
        ar.app.after_request(_after)
        MOUNTED = True
    return VERSION
