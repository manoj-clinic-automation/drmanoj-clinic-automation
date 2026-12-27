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

S1697_SCANAPP_BACK_FORTH (Scan App S805, 27-Dec-2026; the parent's note parent_S804_to_scanapp_back_forth, his word 13:30 'back and forth
flow shd be everywhere' and 14:52): the bar gains Back and Forward beside 'Portal home' -- Wapas / Aage (Dr Bhawna: Back / Forward), the
parent's own pieces (home_frame.nav_pair + nav_js, S1694), Forward shown only when there is a screen to go forward to, the tab's trail in
the browser's session storage (paths only). A login that has no bar here (not on the list, not the owner) gets the same three as a small
pill at the foot-left (Wapas / Home / Aage), never on paper, never inside a frame. The owner's pages get the parent's own pill through
owner_boxes.py (home_frame.dialogs -> owner_nav): nothing for him here. /root/portal/home_frame.py is loaded READ-ONLY by its path
(HOME_FRAME); not loadable, or the parent's switch /root/finance/_off/S1694 there: every page exactly as before S1697.
"""
import importlib.util
import os
import re
import sys

from flask import g

VERSION = "S1324"
S1697 = "S1697"                         # Back / Home / Forward (the parent's S1694 pieces)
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


HF = None                               # S1697: the parent's home_frame, read only
NAV_ID = "s1697nav"
ENGLISH = ("bhawna",)                   # S1694: Dr Bhawna's words are English
_W = {"hi": ("Wapas", "Aage"), "en": ("Back", "Forward")}


def _hf():
    """S1697: the parent's home_frame, or None (not loadable / its switch S1694 off) -- then nothing is added."""
    try:
        if HF is None or HF.off(HF.NAV):
            return None
        return HF
    except Exception:                                                # noqa: BLE001
        return None


def _words(login):
    return _W["en" if login in ENGLISH else "hi"]


def bar_with_nav(login):
    """S1697: the bar as before with Back / Forward after 'Portal home' and the one script; the bar as before when the pieces are not there."""
    hf = _hf()
    if hf is None:
        return BAR
    try:
        b, f = hf.nav_pair("#0E6E5C", "#fff", _words(login))
        cut = BAR.index("Portal home</a>") + len("Portal home</a>")
        css = BAR.index("</style>")
        return (BAR[:css] + "#s1324bar span{min-width:0;flex:1 1 auto}@media print{#s1324bar .s1694b,#s1324bar .s1694f{display:none!important}}"
                + BAR[css:cut] + b + f + BAR[cut:] + hf.nav_js())
    except Exception as ex:                                          # noqa: BLE001
        print("S1697 bar: %s" % ex, file=sys.stderr)
        return BAR


def pill(login):
    """S1697: for a login with no bar here -- Wapas / Home / Aage at the foot-left, as the parent's owner pill (S1694); '' without the pieces."""
    hf = _hf()
    if hf is None:
        return ""
    try:
        w = _words(login)
        b, f = hf.nav_pair("#fff", "#2A3330", w)
        nb = getattr(hf, "_NB", "")
        return ('<div id="' + NAV_ID + '" style="position:fixed;left:12px;bottom:12px;z-index:99990;display:flex;gap:6px;align-items:center;'
                'background:#161C1A;border-radius:12px;padding:6px;box-shadow:0 2px 8px rgba(0,0,0,.3);font-family:Inter,system-ui,-apple-system,sans-serif">'
                + b + '<a href="' + HOME + '" aria-label="Home" style="' + nb + 'background:#2A3330;color:#fff">&#8962;</a>' + f + '</div>'
                '<style>body{padding-bottom:72px!important}@media print{#' + NAV_ID + '{display:none!important}}</style>'
                '<script>(function(){try{if(window.top!==window.self){var n=document.getElementById("' + NAV_ID + '");if(n)n.parentNode.removeChild(n);}}catch(e){}})();</script>'
                + hf.nav_js())
    except Exception as ex:                                          # noqa: BLE001
        print("S1697 pill: %s" % ex, file=sys.stderr)
        return ""


def _owner():
    """S1697: the scan app's owner (his pages get the parent's own pill through owner_boxes)."""
    try:
        u = getattr(g, "user", None)
        if u is None and AR is not None and callable(getattr(AR, "current_user", None)):
            u = AR.current_user()
        return u is not None and u["role"] == "owner"
    except Exception:                                                # noqa: BLE001
        return False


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
        who = _who()
        if who in who_list():
            piece = BAR if _owner() else bar_with_nav(who)              # S1697: Back / Forward on the bar (the owner's bar, if listed, as before)
            mark = 'id="s1324bar"'
        elif who and not _owner():
            piece, mark = pill(who), 'id="' + NAV_ID + '"'               # S1697: no bar here -> the small pill
        else:
            return resp
        if not piece:
            return resp
        h = resp.get_data(as_text=True)
        if mark in h:
            return resp
        m = _BODY.search(h)
        if not m:
            return resp
        resp.set_data(h[:m.end()] + piece + h[m.end():])
    except Exception as ex:                                          # noqa: BLE001
        print("S1324 portal bar: %s" % ex, file=sys.stderr)
    return resp


def init(ar, home_mod=None):
    """Called from scanapp_home.py's init (S1324): the hook added once; S1697: the parent's home_frame loaded once."""
    global AR, MOUNTED, HF
    AR = ar
    if HF is None:                                                   # S1697: the parent's pieces, read only, by path
        try:
            path = os.environ.get("HOME_FRAME", "/root/portal/home_frame.py")
            spec = importlib.util.spec_from_file_location("home_frame_s1697", path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            if all(callable(getattr(mod, n, None)) for n in ("nav_pair", "nav_js", "off")) and getattr(mod, "NAV", ""):
                HF = mod
            else:
                print("S1697 back/forth NOT on: home_frame.py has no nav_pair/nav_js", file=sys.stderr)
        except Exception as ex:                                      # noqa: BLE001 -- the bar as before
            print("S1697 back/forth NOT on: %s" % ex, file=sys.stderr)
    if not MOUNTED:
        ar.app.after_request(_after)
        MOUNTED = True
    return VERSION
