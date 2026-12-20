#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""home_feed.py -- S1509_HOME_TILE (the parent, S743, 20-Dec-2026; his 'final' 11:32 on the mock-ups QEcJBpk9LrawxivhJ6Dfp3). The calls on the Command
console tile of his portal home.

  GET /portal/console/api/feed    {ok, at, callback: {n, oldest}, wa: {n, oldest}, lists: [[key, name, connected, tried, total], x4]}   -- his login alone

Every figure is the Call Console's own, read through the readers it uses, never a second rule:
  callbacks   call_list_page.waiting   ('Waiting for a call back': missed calls of today and yesterday nobody has reached)
  WhatsApp    calls_console.wa_awaiting ('N awaiting', one per chat)
  the lists   calls_staff.s1405_figures (Today, Grace, Overdue, Lapsed as the page's sections say them: reached today / called today / of how many)
A part that cannot be read comes as null and the tile shows a dash for it, never a zero. Kept FEED_KEEP_S seconds. Numbers and times only: no name, no mobile.
Nothing is written."""
import datetime as _dt
import sys
import threading
import time

KIT = "S1509_HOME_TILE"
FEED_KEEP_S = 60
LISTS = (("today", "Today"), ("grace", "Grace"), ("overdue", "Overdue"), ("lapsed", "Lapsed"))
_KEPT = [0.0, None]
_LOCK = threading.Lock()


def _when(t, today):
    return t.strftime("%H:%M") if t.date() == today else t.strftime("%-d %b, %H:%M")


def _callback(conn, now):
    import call_list_page as CLP                                     # noqa: PLC0415
    rows = CLP.waiting(conn, now)
    old = None
    for r in rows:                                                   # the rows come oldest first; the first arrow of the first row is the oldest call
        ch = (r.get("line") or {}).get("chain") or []
        old = next((c.get("t_h") for c in ch if c.get("kind") == "in_miss" and c.get("t_h")), None)
        if old:
            break
    return {"n": len(rows), "oldest": old or ""}


def _wa(conn, now):
    import calls_console as CC                                       # noqa: PLC0415
    d = now.date().isoformat()
    a = CC.wa_awaiting(conn, CC.wa_load(conn, d, d, now, CC._cfg_path("PORTAL_INBOX_DB", CC.INBOX_DB_DEFAULT)), now)
    if a.get("failed") or not a.get("ok"):
        return None
    return {"n": int(a["n"]), "oldest": _when(a["chats"][0]["since"], now.date()) if a["chats"] else ""}


def _lists(conn, now):
    import calls_console as CC                                       # noqa: PLC0415
    import calls_staff as CS                                         # noqa: PLC0415
    fu = CC.followup_list(conn, now, fin_db=CC._cfg_path("FINANCE_DB_PATH", None), inbox_path=CC._cfg_path("PORTAL_INBOX_DB", CC.INBOX_DB_DEFAULT))
    if not fu.get("found"):
        return None
    f = CS.s1405_figures(fu)                                         # 'Reached / Called x of y' as the page's own sections say them
    return [[k, name] + [int(x) for x in (f.get(k) or [0, 0, 0])] for k, name in LISTS]


def feed(conn, now):
    """The three parts, each on its own: one that fails is null and says why in the log, the others stand."""
    out = {"ok": True, "kit": KIT, "at": now.strftime("%H:%M")}
    for key, fn in (("callback", _callback), ("wa", _wa), ("lists", _lists)):
        try:
            out[key] = fn(conn, now)
        except Exception as ex:                                      # noqa: BLE001
            print("%s %s: %s" % (KIT, key, type(ex).__name__), file=sys.stderr)      # the kind alone: an error's words can carry a number
            out[key] = None
    return out


def register(app, gate, conn_fn):
    """Called from portal.py after calls_console. gate = doctor_required; conn_fn() = calls_console's own connection (with the calls as they end)."""
    from flask import jsonify                                        # noqa: PLC0415

    @app.route("/portal/console/api/feed", endpoint="s1509_feed")
    @gate
    def _feed():
        with _LOCK:                                                  # two tabs at once: one reading
            if _KEPT[1] is None or time.time() - _KEPT[0] > FEED_KEEP_S:
                conn = conn_fn()
                if conn is None:
                    return jsonify(ok=False, error="no_console"), 503
                try:
                    d = feed(conn, _dt.datetime.now())
                finally:
                    conn.close()
                if all(d[k] is None for k in ("callback", "wa", "lists")):
                    return jsonify(ok=False, error="not_read"), 503
                _KEPT[0], _KEPT[1] = time.time(), d
            r = jsonify(_KEPT[1])
        r.headers["Cache-Control"] = "no-store"
        return r
