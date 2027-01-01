#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""staff_jobs.py -- S1789_MONTH_LISTS (Sanjeevni S830, 01-Jan-2027; D1796: staff do not read phone messages; work that waits stands in the red
'Check karein' line they already have, by name, until it is done).

THE ONE PLACE that says what pharmacy work stands in a login's red line.  Each source gives [dict(key, short, text, sub, href, since)] for a
login; a source that fails says nothing and the line is as before.  Read by check_screens (the red line of every staff page and the cards on
top of Check karein: reception and Shavez) and by darpan_home (a row of his red box).  Writes nothing of its own; no patient data."""
import datetime as dt
import sys

SOURCES = (("purchase_statement", "red_jobs"), ("wrong_paper", "red_jobs"))     # S1791: a paper that is not a bill


def esc(s):
    return str("" if s is None else s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#39;")


def jobs(con, login):
    out = []
    for mod, fn in SOURCES:
        try:
            out += list(getattr(__import__(mod), fn)(con, login) or [])
        except Exception as e:                                     # noqa: BLE001 -- the other sources and the page stand
            print("staff_jobs %s: %r" % (mod, e), file=sys.stderr)
            try:
                if con.in_transaction:
                    con.rollback()
            except Exception:                                      # noqa: BLE001
                pass
    return out


def age(since, today=None, ro=False):
    try:
        n = ((today or dt.date.today()) - dt.date.fromisoformat(str(since)[:10])).days
    except ValueError:
        return ""
    return ("aaj aayi" if n <= 0 else "%d din se baaki" % n) if ro else ("आज आई" if n <= 0 else "%d दिन से बाकी" % n)


def bar(v, J, en=False):
    """The red line's own answer v with these jobs counted in it, named first."""
    if not J:
        return v
    n = int(v.get("open") or 0) + len(J)
    names = [j["short"] for j in J]                                # S1791: two of a kind are named once, with their count
    names = [n if names.count(n) == 1 else "%s %d" % (n, names.count(n)) for n in dict.fromkeys(names)]
    small = " · ".join(names + ([v["small"]] if v.get("small") else []))
    return dict(v, ok=True, bar=True, open=n, small=small, jobs=len(J), go="/finance/checks",
                big=("Check karein: %d open" % n) if en else ("Check karein: %d kaam baaki" % n))


def cards(J, today=None):
    """The same jobs as cards, on top of Check karein."""
    if not J:
        return ""
    return ('<div id="sjobs" style="max-width:1100px;margin:0 auto;padding:10px 12px 0">' + "".join(
        '<a href="%s" style="display:flex;justify-content:space-between;align-items:center;gap:12px;background:#0F5F5F;color:#fff;text-decoration:none;'
        'border-radius:10px;padding:12px 14px;margin:0 0 8px;font:700 17px/1.35 \'Noto Sans Devanagari\',Inter,Arial,sans-serif"><span>%s'
        '<span style="display:block;font-weight:400;font-size:13px">%s</span></span><span>खोलिए ›</span></a>'
        % (esc(j["href"]), esc(j["text"]), esc(" · ".join(x for x in (j.get("sub"), age(j.get("since"), today)) if x))) for j in J) + "</div>")
