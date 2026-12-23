#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  sys_preview.py  ·  v1.0  ·  kit S1565_SYSORDER_PREVIEW  ·  Sanjeevni session 751  ·  23-Dec-2026
#  His ask 11:41 IST: "I need the system to generate an order today so that I can see what it generates."
#
#  THE SYSTEM'S ORDER OF THE DAY, FOR HIS EYES ONLY, WHILE IT IS HELD. order_rules' tick makes the day's list (order_proposal) every day,
#  held or not (D1240 holds only its showing: sysorder.on 0). This page draws that list as his English order sheet (order_today's own
#  sheet_html, every dealer and every line with its stock, days left and why) -- from a THROW-AWAY COPY of finance.db in which sysorder.on is
#  set to 1. The live database is only read (the copy is made by SQLite's own backup and deleted at once); the hold stays; Darpan's tab,
#  reception's cards and the pushes are not touched; nothing is sent.
#  GET /finance/porders/system-preview   (the owner's login only; anyone else: 403)
#  Mounted by owner_book.init (its S1565 block). Any fault: a one-line page saying the preview could not be made; nothing else changes.
#  No phone number, no patient detail is read or printed here.
# =============================================================================
import os
import shutil
import sqlite3
import sys
import tempfile

KIT = "S1565_SYSORDER_PREVIEW"
VERSION = "1.0"
ROUTE = "/finance/porders/system-preview"
BANNER = ("<div style='font:14px/1.45 system-ui,sans-serif;background:#fff4d6;border:1px solid #f0c987;color:#4a3500;border-radius:8px;"
          "padding:10px 12px;margin:10px auto;max-width:900px'><b>Preview — the system's own order for today, as it would be made.</b> "
          "The system order is still on hold: nothing here has been sent, and Darpan and reception do not see it. "
          "Made from the system's list of %s.</div>")


def log(where, e):
    try:
        print("sys_preview %s: %r" % (where, e), file=sys.stderr)
    except Exception:                                             # noqa: BLE001
        pass


def _main_path(con):
    for r in con.execute("PRAGMA database_list"):
        if r[1] == "main" and r[2]:
            return r[2]
    return None


def copy_on(con):
    """(copy_con, tmpdir): a copy of the live database by SQLite's backup, with sysorder.on 1 in the copy only."""
    src = _main_path(con)
    if not src:
        raise RuntimeError("no database file")
    tmp = tempfile.mkdtemp(prefix="s1565_")
    d = None
    try:
        os.chmod(tmp, 0o700)
        p = os.path.join(tmp, "copy.db")
        s = sqlite3.connect("file:%s?mode=ro" % src, uri=True, timeout=30)
        d = sqlite3.connect(p)
        try:
            s.backup(d)
        finally:
            s.close()
        d.execute("UPDATE setting SET value='1' WHERE key='sysorder.on'")
        d.execute("UPDATE setting SET value='0' WHERE key='sysorder.push'")
        d.commit()
        return d, tmp
    except Exception:
        if d is not None:
            try:
                d.close()
            except sqlite3.Error:
                pass
        shutil.rmtree(tmp, ignore_errors=True)
        raise


def page(con, who="manoj"):
    """The preview page's html (str)."""
    d, tmp = None, None
    try:
        d, tmp = copy_on(con)
        import order_today as OT                                  # noqa: PLC0415 -- beside this file
        h = OT.sheet_html(d, "owner", who)
        made = ""
        try:
            p = OT.payload(d, "owner", who)
            made = ("%s %s" % (p.get("ddmmyyyy") or "", ("(made %s)" % p["made_at"]) if p.get("made_at") else "")).strip()
            if not p.get("list_exists") and not p.get("n_lines"):
                made += " — the system has not made today's list yet (it is made in the morning and again at 12:50)"
        except Exception as e:                                    # noqa: BLE001
            log("payload", e)
        i = h.find("<div class='pg'>")
        b = BANNER % made
        return (h[:i] + b + h[i:]) if i >= 0 else (b + h)
    finally:
        if d is not None:
            try:
                d.close()
            except sqlite3.Error:
                pass
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


def mount(app, auth):
    """Add the route (once). auth() -> (u, con, kind, err), porders' own login check."""
    if ROUTE in {r.rule for r in app.url_map.iter_rules()}:
        return False
    from flask import Response                                    # noqa: PLC0415

    def s1565_preview():
        u, con, kind, err = auth()
        if err:
            return err
        if kind != "owner":
            return Response("<p>For the owner only.</p>", status=403, mimetype="text/html")
        try:
            return Response(page(con, str(u.get("user") or u.get("login") or "manoj").lower()), mimetype="text/html",
                            headers={"Cache-Control": "no-store"})
        except Exception as e:                                    # noqa: BLE001
            log("page", e)
            return Response("<p style='font:15px system-ui'>The preview could not be made just now. Open the page again in a minute.</p>",
                            status=503, mimetype="text/html")

    app.add_url_rule(ROUTE, "s1565_preview", s1565_preview)
    return True
