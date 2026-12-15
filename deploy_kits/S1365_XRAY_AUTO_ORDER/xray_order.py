#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xray_order.py -- S1365_XRAY_AUTO_ORDER (built by the Scan App chat, session 711, 15-Dec-2026; a PLANNED line on the board for the
parent's X-ray module). The owner's FINAL ('Build', 12:07 IST) on the X-ray mock-up v5 (canvas GdvJuByneS8KAXPteykjVG) and his words
11:45-12:06: "Turn default order to 1 box per size needed ... fully automate orders, with reminders and alerts to me and shavez, and a
whatsapp to awdhesh from reception mobile when the jugnu order goes out to inform him accordingly".

WHAT IT DOES (everything behind ONE switch on his Switches card: xray.auto_order in the Scan App's settings -- absent = OFF):
  1 THE ORDER MAKES ITSELF. Each run (cron every 30 minutes, 08:00-20:30 IST): for each film size xray_film already calls DUE (days
    left under order.days with no spare box -- its own size_state, never a second rule) and with no open order of that size, an order of
    1 box is made (xo_order). It goes out on WhatsApp from the reception phone to the films supplier (xf_contact role films_supplier)
    through Sanjeevni's server door reception_phone_queue.queue (kind xray_film, caller xray_order), and Awdhesh (xf_contact role
    xray_tech) is told the same way. Outside 08:00-21:00 the phone does not send: the next run tries again. Never two open orders of
    one size; the same text the same day is queued once.
  2 THE FILMS COME. Reception scans Jugnu's bill as now; xray_film copies it (sync_purchases). Each film bill of the size, dated on or
    after the order, is given to the oldest open order of that size (xo_alloc) -- its boxes count; when they reach the order, it closes
    by itself, and Awdhesh, the owner and Shavez are told. The bill check page (/finance/slips/film/order/<id>) lets the owner or
    Shavez set a bill's size and boxes (xray_film's own xf_bill_size / xf_bill_qty rows, as the owner's taps write them).
  3 REMINDERS (once a day each): no bill 3 days after the order went -> the owner and Shavez every morning (Shavez calls Jugnu); a
    bill with no size or held boxes after an order -> Shavez in the evening; the order could not go (no number, the phone failed) ->
    the owner.
  4 HIS PAGES: the X-rays page's film card shows the order's state instead of the WhatsApp link, and its envelope line (read in his
    browser from the Scan App's /scanapp/stationery/api/envelopes); two cards on Today (his settings, who hears what); Shavez's
    morning film count page shows the order's state. The console door /finance/slips/film/order/api/console (the owner).
Tables of its own in finance.db: xo_order, xo_alloc, xo_note. Writes xray_film's xf_bill_size / xf_bill_qty only from the check page.
Reads assets.db (the switch) mode=ro. No number in this file (F-185): the numbers live in xf_contact, typed on the page.
CLI: python3 xray_order.py --tick [<finance.db>]   |   --ensure <finance.db>   |   --selfcheck [<finance.db>]
"""
import datetime as dt
import importlib.util
import json
import os
import re
import sqlite3
import sys

KIT = "S1365_XRAY_AUTO_ORDER"
VERSION = "S1365"
HERE = os.path.dirname(os.path.abspath(__file__))
SWITCH = "xray.auto_order"                                           # the Scan App's settings (his Switches card)
BOXES = 1                                                            # his word: 1 box per size needed
REMIND_DAYS = 3                                                      # no bill this many days after the order -> reminders
EVENING = 17                                                         # an unchecked bill: Shavez is told from 17:00
OWNER, SHAVEZ = "manoj", "shavez"
TECH_ROLE = ("xray_tech", "X-ray technician (told of film orders)")
KIND, CALLER = "xray_film", "xray_order"
BASE = "/finance/slips/film/order"
CLINIC = "Dr Manoj Agarwal Clinic, Bareilly"
DDL = """
CREATE TABLE IF NOT EXISTS xo_order (id INTEGER PRIMARY KEY, size TEXT NOT NULL, boxes REAL NOT NULL, day TEXT NOT NULL, at TEXT NOT NULL,
  by_whom TEXT NOT NULL, how TEXT NOT NULL DEFAULT 'auto', text TEXT NOT NULL DEFAULT '', msg_id INTEGER, msg_status TEXT NOT NULL DEFAULT '',
  msg_at TEXT NOT NULL DEFAULT '', msg_error TEXT NOT NULL DEFAULT '', tech_id INTEGER, tech_status TEXT NOT NULL DEFAULT '',
  closed_at TEXT NOT NULL DEFAULT '', closed_by TEXT NOT NULL DEFAULT '', closed_why TEXT NOT NULL DEFAULT '', told_done INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS xo_alloc (id INTEGER PRIMARY KEY, src TEXT NOT NULL UNIQUE, order_id INTEGER NOT NULL, boxes REAL NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS xo_note (id INTEGER PRIMARY KEY, key TEXT NOT NULL UNIQUE, at TEXT NOT NULL);
"""
XF = None                                                            # xray_film, handed in by init (or imported by the CLI)


# ---------------------------------------------------------------- small things
def now_ist():
    pin = os.environ.get("XRAYORDER_NOW", "")
    if pin:
        return dt.datetime.fromisoformat(pin)
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=5, minutes=30)).replace(tzinfo=None, microsecond=0)


def _stamp(now=None):
    return (now or now_ist()).strftime("%Y-%m-%d %H:%M:%S")


def ensure(con):
    con.executescript(DDL)
    con.commit()


def _assets_path():
    return os.environ.get("ASSETS_DB", "/root/assetapp/assets.db")


def auto_on():
    """His switch on the Scan App's Switches card (assets.db settings, READ ONLY). Unreadable = OFF."""
    p = _assets_path()
    if not os.path.exists(p):
        return False
    try:
        a = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=3)
        try:
            r = a.execute("SELECT value FROM settings WHERE key=?", (SWITCH,)).fetchone()
        finally:
            a.close()
    except sqlite3.Error:
        return False
    return bool(r and str(r[0] or "").strip().lower() in ("on", "1", "yes"))


def _label(size):
    return XF.SIZE_LABEL.get(size, size)


def _boxes_w(n):
    n = float(n or 0)
    s = ("%d" % n) if n == int(n) else ("%g" % n)
    return "%s box%s" % (s, "" if n == 1 else "es")


def _dm(iso):
    try:
        return dt.date.fromisoformat(str(iso)[:10]).strftime("%d-%m")
    except ValueError:
        return str(iso)


def open_orders(con, size=None):
    q, a = "SELECT * FROM xo_order WHERE closed_at=''", ()
    if size:
        q, a = q + " AND size=?", (size,)
    return list(con.execute(q + " ORDER BY id", a))


def contact(con, role):
    r = con.execute("SELECT * FROM xf_contact WHERE active=1 AND role=? ORDER BY (phone=''), id LIMIT 1", (role,)).fetchone()
    return r


def order_text(size, boxes, day):
    return "%s — X-ray film order\nDate - %s\n\n1. %s film — %s" % (CLINIC, dt.date.fromisoformat(day).strftime("%d-%m-%Y"), _label(size), _boxes_w(boxes))


def tech_text(o, came=False):
    if came:
        return "%s films came today: %s. — %s" % (_label(o["size"]), _boxes_w(o["boxes"]), CLINIC)
    return "X-ray film ordered from Jugnu Medicos today: %s, %s. Tell reception when it comes. — %s" % (_label(o["size"]), _boxes_w(o["boxes"]), CLINIC)


# ---------------------------------------------------------------- the reception phone and the phones (Sanjeevni's door, the portal's push)
def _rpq():
    p = os.environ.get("RECEPTION_PHONE_QUEUE", os.path.join(HERE, "reception_phone_queue.py"))
    s = importlib.util.spec_from_file_location("reception_phone_queue", p)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def send_wa(vendor, to, text, now=None):
    stub = os.environ.get("XRAYORDER_WA_STUB", "")
    if stub:
        with open(stub, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(dict(vendor=vendor, to=bool(to), text=text), ensure_ascii=False) + "\n")
        if not to:
            return {"ok": False, "error": "no_number"}
        n = sum(1 for _ in open(stub, encoding="utf-8"))
        return {"ok": True, "id": n, "status": "queued"}
    try:
        return _rpq().queue(kind=KIND, vendor=vendor, to=to, text=text, caller=CALLER, now=now)
    except Exception as ex:                                          # noqa: BLE001
        return {"ok": False, "error": "door", "message": repr(ex)[:120]}


def wa_status(mid):
    if os.environ.get("XRAYORDER_WA_STUB", ""):
        return {"ok": True, "status": os.environ.get("XRAYORDER_WA_STATUS", "sent")}
    try:
        return _rpq().status(mid, caller=CALLER)
    except Exception as ex:                                          # noqa: BLE001
        return {"ok": False, "error": repr(ex)[:80]}


def push(user, title, body, url, tag):
    payload = dict(kind="xray_film", title=title, body=body, url=url, tag=tag, ttl=6 * 3600, renotify=True)
    stub = os.environ.get("XRAYORDER_PUSH_STUB", "")
    if stub:
        with open(stub, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(dict(user=user, payload=payload), ensure_ascii=False) + "\n")
        return 1, 0
    try:
        pd = os.environ.get("RING_PORTAL_DIR", "/root/portal")
        if pd not in sys.path:
            sys.path.insert(0, pd)
        import ring_common as rc                                     # noqa: PLC0415
        return rc.push_user(user, payload)
    except Exception:                                                # noqa: BLE001
        return 0, 1


def once(con, key, now):
    """True the first time this key is asked for (the note kept), False after."""
    try:
        con.execute("INSERT INTO xo_note (key, at) VALUES (?, ?)", (key, _stamp(now)))
        return True
    except sqlite3.IntegrityError:
        return False


# ---------------------------------------------------------------- the order
def make_order(con, size, boxes, how, who, now=None):
    now = now or now_ist()
    if open_orders(con, size):
        return None
    day = now.date().isoformat()
    oid = con.execute("INSERT INTO xo_order (size, boxes, day, at, by_whom, how, text) VALUES (?,?,?,?,?,?,?)",
                      (size, float(boxes), day, _stamp(now), who, how, order_text(size, boxes, day))).lastrowid
    XF._audit_safe(con, "xo_order", oid, "make", None, dict(size=size, boxes=boxes, how=how), who)
    con.commit()
    return oid


def send_order(con, o, now=None):
    """Queue the order to the films supplier (and, once it is queued, tell Awdhesh). Returns the order's words for the log."""
    now = now or now_ist()
    sup = contact(con, "films_supplier")
    r = send_wa(sup["firm"] or sup["name"] if sup is not None else "films supplier", sup["phone"] if sup is not None else "", o["text"], now)
    if not r.get("ok"):
        err = r.get("error") or "?"
        con.execute("UPDATE xo_order SET msg_error=? WHERE id=?", (err, o["id"]))
        con.commit()
        if err != "hours" and once(con, "notsent:%d:%s" % (o["id"], now.date().isoformat()), now):
            push(OWNER, "X-ray film order not sent", "%s film, %s — %s. Open the order to copy it." % (_label(o["size"]), _boxes_w(o["boxes"]),
                 "no WhatsApp number for the films supplier" if err == "no_number" else "the reception phone could not take it"),
                 "%s/%d" % (BASE, o["id"]), "xo-notsent-%d" % o["id"])
            con.commit()
        return "not sent (%s)" % err
    con.execute("UPDATE xo_order SET msg_id=?, msg_status=?, msg_at=?, msg_error='' WHERE id=?", (r.get("id"), r.get("status") or "queued", _stamp(now), o["id"]))
    tech = contact(con, TECH_ROLE[0])
    if tech is not None and tech["phone"]:
        t = send_wa(tech["name"] + " (X-ray)", tech["phone"], tech_text(o), now)
        con.execute("UPDATE xo_order SET tech_id=?, tech_status=? WHERE id=?", (t.get("id"), t.get("status") or t.get("error") or "", o["id"]))
    else:
        con.execute("UPDATE xo_order SET tech_status='no number' WHERE id=?", (o["id"],))
    con.commit()
    body = "%s film, %s — sent to %s from the reception phone." % (_label(o["size"]), _boxes_w(o["boxes"]), (sup["firm"] or sup["name"]) if sup is not None else "the supplier")
    for u in (OWNER, SHAVEZ):
        push(u, "X-ray film ordered", body, "%s/%d" % (BASE, o["id"]), "xo-sent-%d" % o["id"])
    return "queued"


def came_for(con, o):
    return sum(float(r[0]) for r in con.execute("SELECT boxes FROM xo_alloc WHERE order_id=?", (o["id"],)))


def allocate(con):
    """Each film bill of a size, dated on or after an open order of that size and not given to an order yet, goes to the oldest one."""
    for size in XF.SIZE_KEYS:
        for o in open_orders(con, size):
            for p in con.execute("SELECT * FROM xf_purchase WHERE size=? AND gone_at='' AND held=0 AND bill_day>=? AND src NOT IN "
                                 "(SELECT src FROM xo_alloc) ORDER BY bill_day, id", (size, o["day"])).fetchall():
                con.execute("INSERT OR IGNORE INTO xo_alloc (src, order_id, boxes, at) VALUES (?,?,?,?)",
                            (p["src"], o["id"], float(p["boxes"]) if p["boxes"] is not None else 1.0, _stamp()))
    # a bill the desk no longer lists gives its boxes back
    con.execute("DELETE FROM xo_alloc WHERE src IN (SELECT src FROM xf_purchase WHERE gone_at<>'' OR held=1)")
    con.commit()


def settle(con, now=None):
    now = now or now_ist()
    allocate(con)
    n = 0
    for o in open_orders(con):
        c = came_for(con, o)
        if c >= float(o["boxes"]):
            con.execute("UPDATE xo_order SET closed_at=?, closed_by='auto', closed_why='everything came' WHERE id=? AND closed_at=''", (_stamp(now), o["id"]))
            XF._audit_safe(con, "xo_order", o["id"], "closed", None, dict(by="auto", came=c), "xray_order")
            n += 1
    con.commit()
    for o in con.execute("SELECT * FROM xo_order WHERE closed_by='auto' AND told_done=0").fetchall():
        tech = contact(con, TECH_ROLE[0])
        if tech is not None and tech["phone"]:
            send_wa(tech["name"] + " (X-ray)", tech["phone"], tech_text(o, came=True), now)
        for u in (OWNER, SHAVEZ):
            push(u, "X-ray films came", "%s film — %s came; the order closed." % (_label(o["size"]), _boxes_w(came_for(con, o))),
                 "%s/%d" % (BASE, o["id"]), "xo-came-%d" % o["id"])
        con.execute("UPDATE xo_order SET told_done=1 WHERE id=?", (o["id"],))
        con.commit()
    return n


def remind(con, now=None):
    now = now or now_ist()
    today = now.date().isoformat()
    for o in open_orders(con):
        if not o["msg_at"]:
            continue
        age = (now.date() - dt.date.fromisoformat(o["msg_at"][:10])).days
        if age >= REMIND_DAYS and came_for(con, o) < float(o["boxes"]) and now.hour >= 9 and once(con, "late:%d:%s" % (o["id"], today), now):
            body = "%s film order of %s — no bill in %d days. Shavez: call Jugnu." % (_label(o["size"]), _dm(o["day"]), age)
            for u in (OWNER, SHAVEZ):
                push(u, "X-ray films not come yet", body, "%s/%d" % (BASE, o["id"]), "xo-late-%d" % o["id"])
    if now.hour >= EVENING and open_orders(con):
        d0 = min(o["day"] for o in open_orders(con))
        n = con.execute("SELECT COUNT(*) FROM xf_purchase WHERE gone_at='' AND (size='' OR held=1) AND bill_day>=?", (d0,)).fetchone()[0]
        if n and once(con, "check:%s" % today, now):
            push(SHAVEZ, "X-ray film bill to check", "%d film bill%s scanned — set the size and boxes." % (n, "" if n == 1 else "s"),
                 "%s/%d" % (BASE, open_orders(con)[0]["id"]), "xo-check")
    con.commit()


def refresh_status(con):
    for o in open_orders(con):
        if o["msg_id"] and o["msg_status"] not in ("sent",):
            s = wa_status(o["msg_id"])
            if s.get("ok") and s.get("status") and s["status"] != o["msg_status"]:
                con.execute("UPDATE xo_order SET msg_status=? WHERE id=?", (s["status"], o["id"]))
    con.commit()


def tick(con, now=None):
    """One run: the switch; the film bills copied; due sizes ordered; unsent orders sent; the statuses; the came; the reminders."""
    now = now or now_ist()
    ensure(con)
    if not auto_on():
        return {"ok": True, "off": True}
    XF._ensure(con)
    try:
        XF.sync_purchases(con)
    except Exception:                                                # noqa: BLE001
        pass
    made, sent = [], []
    for size in XF.SIZE_KEYS:
        st = XF.size_state(con, size, now.date())
        if st.get("due") and not open_orders(con, size):
            oid = make_order(con, size, BOXES, "auto", "system", now)
            if oid:
                made.append(size)
    for o in open_orders(con):
        if not o["msg_at"]:
            sent.append("%s: %s" % (o["size"], send_order(con, o, now)))
    refresh_status(con)
    closed = settle(con, now)
    remind(con, now)
    return {"ok": True, "made": made, "sent": sent, "closed": closed}


# ---------------------------------------------------------------- the pages (the owner and Shavez; English)
def _who_ok():
    u, lang, owner = XF._user()
    if u is None:
        return None, False
    return XF._who(u), owner


def _page(title, body, code=200):
    from flask import Response                                       # noqa: PLC0415
    css = ("<style>.xo-st{font-size:15px;font-weight:700}.xo-s{font-size:14px;color:#3c464e}.xo-ok{color:#2c6e2f;font-weight:700}"
           ".xo-warn{color:#8c2f2f;font-weight:700}.xo-btn{min-height:44px;padding:0 16px;border-radius:10px;border:0;background:#14456e;color:#fff;"
           "font:600 16px system-ui,sans-serif;cursor:pointer}.xo-b2{min-height:40px;padding:0 14px;border-radius:10px;border:1px solid #14456e;"
           "background:#fff;color:#14456e;font:600 15px system-ui,sans-serif;cursor:pointer}.xo-msg{background:#e6f2ee;border-radius:10px;padding:10px;"
           "white-space:pre-line;font-size:15px}</style>")
    return Response(XF._shell(title, css + body, "en"), status=code, mimetype="text/html")


def _esc(s):
    return XF._esc(s)


def order_view(oid):
    from flask import request                                        # noqa: PLC0415
    who, owner = _who_ok()
    if who is None:
        return XF._denied("en")
    con = XF._db()
    ensure(con)
    try:
        XF.sync_purchases(con)
    except Exception:                                                # noqa: BLE001
        pass
    settle(con)
    o = con.execute("SELECT * FROM xo_order WHERE id=?", (oid,)).fetchone()
    if o is None:
        return _page("Film order", "<div class='card'><p>No such order.</p></div>", 404)
    came = came_for(con, o)
    left = max(0.0, float(o["boxes"]) - came)
    closed = bool(o["closed_at"])
    head = ("Film order closed" if closed else ("Film order — sent, waiting for it" if o["msg_at"] else "Film order — not sent yet"))
    h = ["<p><a class=back href='%s'>‹ X-ray film</a></p>" % (XF.BASE + "/subah" if not owner else "/finance/slips/xray"),
         "<div class='card'><h2>%s</h2><p class=xo-s>%s · %s · %s%s</p>" % (head, _esc(_label(o["size"])), _esc(o["day"]),
                                                                       "made by the system" if o["how"] == "auto" else "made by " + _esc(o["by_whom"]),
                                                                       (" · " + _esc(o["closed_why"])) if closed else ""),
         "<table class=grid><tr><th>Film</th><th>Order</th><th>Came</th><th>Still to come</th></tr><tr><td>%s film (150 a box)</td><td>%s</td><td>%s</td><td>%s</td></tr></table>"
         % (_esc(_label(o["size"])), _boxes_w(o["boxes"]), _boxes_w(came), ("<span class=xo-warn>%s</span>" % _boxes_w(left)) if left else "<span class=xo-ok>0 ✓</span>"),
         "<div class=xo-msg style='margin-top:10px'>%s</div></div>" % _esc(o["text"])]
    st = []
    if o["msg_at"]:
        st.append("%s · to the films supplier — <span class=%s>%s</span>" % (_esc(o["msg_at"][11:16]), "xo-ok" if o["msg_status"] == "sent" else "xo-s",
                                                                            {"sent": "sent ✓", "queued": "queued on the reception phone", "failed": "the phone could not send it yet"}.get(o["msg_status"], _esc(o["msg_status"]))))
        st.append("Awdhesh — %s" % ("told ✓" if o["tech_id"] else _esc(o["tech_status"] or "not told")))
    elif o["msg_error"]:
        st.append("<span class=xo-warn>Not sent: %s</span>" % _esc({"no_number": "no WhatsApp number for the films supplier (Film &amp; stock → Contacts)",
                                                                    "hours": "the reception phone sends from 08:00 — the next run sends it"}.get(o["msg_error"], o["msg_error"])))
    else:
        st.append("Goes out at the next run (every 30 minutes, 08:00–20:30).")
    h.append("<div class='card'><h3>What went out</h3><p class=xo-s>%s</p>" % "<br>".join(st))
    if not closed:
        h.append("<form method=post action='%s/resend' style='display:inline'><input type=hidden name=id value='%d'><button class=xo-b2>Send again</button></form> "
                 "<button class=xo-b2 type=button onclick=\"navigator.clipboard&&navigator.clipboard.writeText(%s);this.textContent='Copied'\">Copy</button>"
                 % (BASE, o["id"], _esc(json.dumps(o["text"]))))
    h.append("</div>")
    # the bills since the order: size and boxes, the owner or Shavez checks them
    bills = con.execute("SELECT p.*, a.order_id AS oid FROM xf_purchase p LEFT JOIN xo_alloc a ON a.src=p.src WHERE p.gone_at='' AND p.bill_day>=? "
                        "AND (p.size IN (?, '') OR p.held=1) ORDER BY p.bill_day, p.id", (o["day"], o["size"])).fetchall()
    h.append("<div class='card'><h3>The films came — Jugnu's bill</h3><p class=xo-s>Reception scans the bill as now. Check its size and boxes against the photo, then Save — the order updates.%s</p>"
             % ("" if bills else " No film bill scanned since the order yet."))
    for b in bills:
        ok_ = (b["size"] == o["size"] and not b["held"])
        h.append("<form method=post action='%s/check' style='margin:8px 0;display:flex;flex-wrap:wrap;gap:8px;align-items:center'><input type=hidden name=id value='%d'>"
                 "<input type=hidden name=src value='%s'><span class=xo-s>%s · %s%s</span>"
                 "<select name=size aria-label='Film size'>%s</select><input name=boxes inputmode=decimal value='%s' style='width:80px' aria-label='Boxes'> boxes"
                 "<button class=xo-btn>Correct — Save</button>%s</form>"
                 % (BASE, o["id"], _esc(b["src"]), _esc(b["bill_day"]), _esc(b["vendor"] or "film bill"), " (held — check the boxes)" if b["held"] else "",
                    "".join("<option value='%s'%s>%s</option>" % (k, " selected" if b["size"] == k else "", _esc(v)) for k, v in
                            (("8x10", "8×10"), ("11x14", "11×14"), ("none", "Not film"))),
                    ("%g" % b["boxes"]) if b["boxes"] is not None else "1", " <span class=xo-ok>counted ✓</span>" if (ok_ and b["oid"] == o["id"]) else ""))
    h.append("</div>")
    if not closed:
        h.append("<form method=post action='%s/close'><input type=hidden name=id value='%d'><button style='background:none;border:0;color:#3c464e;"
                 "text-decoration:underline;cursor:pointer;font-size:14px'>Supplier refused? Close the order without the films</button></form>" % (BASE, o["id"]))
    return _page("X-ray film order", "".join(h))


def _form_id():
    from flask import request                                        # noqa: PLC0415
    v = request.form.get("id") or ""
    return int(v) if v.isdigit() else 0


def check_post():
    from flask import redirect, request                              # noqa: PLC0415
    who, owner = _who_ok()
    if who is None:
        return XF._denied("en")
    con = XF._db()
    oid, src = _form_id(), (request.form.get("src") or "").strip()
    size = (request.form.get("size") or "").strip()
    try:
        q = float(request.form.get("boxes") or "")
    except ValueError:
        q = None
    row = con.execute("SELECT * FROM xf_purchase WHERE src=?", (src,)).fetchone()
    if row is not None and size in ("8x10", "11x14", "none") and q is not None and 0 < q <= 50:
        at = XF._stamp()
        if size != row["size"]:
            rid = con.execute("INSERT INTO xf_bill_size (src, size, set_at, set_by) VALUES (?,?,?,?)", (src, size, at, who)).lastrowid
            XF._audit_safe(con, "xf_bill_size", rid, "set", None, dict(src=src, size=size, via=KIT), who)
        if row["boxes"] is None or float(row["boxes"]) != q or row["held"]:
            rid = con.execute("INSERT INTO xf_bill_qty (src, boxes, set_at, set_by) VALUES (?,?,?,?)", (src, q, at, who)).lastrowid
            XF._audit_safe(con, "xf_bill_qty", rid, "set", dict(src=src, boxes=row["boxes"], held=row["held"]), dict(src=src, boxes=q, via=KIT), who)
        con.commit()
        try:
            XF.sync_purchases(con)
        except Exception:                                            # noqa: BLE001
            pass
        settle(con)
    return redirect("%s/%d" % (BASE, oid))


def close_post():
    from flask import redirect                                       # noqa: PLC0415
    who, owner = _who_ok()
    if who is None:
        return XF._denied("en")
    con = XF._db()
    oid = _form_id()
    if con.execute("UPDATE xo_order SET closed_at=?, closed_by=?, closed_why='closed without the films' WHERE id=? AND closed_at=''",
                   (_stamp(), who, oid)).rowcount:
        XF._audit_safe(con, "xo_order", oid, "closed", None, dict(by=who, why="refused"), who)
        con.commit()
    return redirect("%s/%d" % (BASE, oid))


def resend_post():
    from flask import redirect                                       # noqa: PLC0415
    who, owner = _who_ok()
    if who is None:
        return XF._denied("en")
    con = XF._db()
    oid = _form_id()
    o = con.execute("SELECT * FROM xo_order WHERE id=? AND closed_at=''", (oid,)).fetchone()
    if o is not None:
        send_order(con, o)
    return redirect("%s/%d" % (BASE, oid))


def new_post():
    from flask import redirect, request                              # noqa: PLC0415
    who, owner = _who_ok()
    if who is None:
        return XF._denied("en")
    con = XF._db()
    ensure(con)
    size = (request.form.get("size") or "").strip()
    try:
        n = float(request.form.get("boxes") or BOXES)
    except ValueError:
        n = BOXES
    if size not in XF.SIZE_KEYS or not (0 < n <= 10):
        return redirect("/finance/slips/xray")
    oid = make_order(con, size, n, "manual", who)
    o = con.execute("SELECT * FROM xo_order WHERE id=?", (oid,)).fetchone() if oid else (open_orders(con, size) or [None])[0]
    if o is not None and not o["msg_at"]:
        send_order(con, o)
    return redirect("%s/%d" % (BASE, o["id"])) if o is not None else redirect("/finance/slips/xray")


def console_lines(con, now=None):
    now = now or now_ist()
    ensure(con)
    out = []
    for o in open_orders(con):
        url = "%s/%d" % (BASE, o["id"])
        came = came_for(con, o)
        if o["msg_error"] and not o["msg_at"]:
            out.append({"level": "flag", "url": url, "text": "X-ray film order %s not sent — %s" % (_dm(o["day"]), o["msg_error"].replace("_", " "))})
        elif came and came < float(o["boxes"]):
            out.append({"level": "flag", "url": url, "text": "X-ray film SHORT — %s: %s of %s came" % (_label(o["size"]), _boxes_w(came), _boxes_w(o["boxes"]))})
        elif o["msg_at"] and (now.date() - dt.date.fromisoformat(o["msg_at"][:10])).days >= REMIND_DAYS:
            out.append({"level": "flag", "url": url, "text": "X-ray film order %s — no bill in %d days (Shavez to call Jugnu)" % (_dm(o["day"]), (now.date() - dt.date.fromisoformat(o["msg_at"][:10])).days)})
        elif o["msg_at"]:
            out.append({"level": "info", "url": url, "text": "X-ray film ordered %s — %s %s, waiting%s" % (_dm(o["day"]), _label(o["size"]), _boxes_w(o["boxes"]),
                                                                                                        " (Awdhesh told)" if o["tech_id"] else "")})
        else:
            out.append({"level": "info", "url": url, "text": "X-ray film order %s made — goes out at the next run" % _dm(o["day"])})
    for o in con.execute("SELECT * FROM xo_order WHERE closed_by='auto' AND substr(closed_at,1,10)=?", (now.date().isoformat(),)):
        out.append({"level": "info", "url": "%s/%d" % (BASE, o["id"]), "text": "X-ray films came — %s, order received in full" % _label(o["size"])})
    if not auto_on():
        for size in XF.SIZE_KEYS:
            st = XF.size_state(con, size, now.date())
            if st.get("due") and not open_orders(con, size):
                out.append({"level": "flag", "url": "/finance/slips/xray", "text": "X-ray film %s: order needed (automatic orders are off)" % _label(size)})
    return out


def console():
    from flask import jsonify                                        # noqa: PLC0415
    who, owner = _who_ok()
    if who is None or not owner:
        return jsonify(ok=False, error="owner only"), 403
    try:
        return jsonify(ok=True, lines=console_lines(XF._db()))
    except Exception as ex:                                          # noqa: BLE001
        return jsonify(ok=False, error=repr(ex)[:200], lines=[])


# ---------------------------------------------------------------- his X-rays page and Shavez's morning page
def status_html(con, size, today):
    os_ = open_orders(con, size)
    if os_:
        o = os_[0]
        came = came_for(con, o)
        if o["msg_at"]:
            w = "Ordered automatically — %s" % _boxes_w(o["boxes"]) if o["how"] == "auto" else "Ordered — %s" % _boxes_w(o["boxes"])
            sub = "Sent %s %s from the reception phone%s · %s" % (_dm(o["msg_at"]), o["msg_at"][11:16], " · Awdhesh told" if o["tech_id"] else "",
                                                                  ("%s came" % _boxes_w(came)) if came else "waiting for the films")
        else:
            w, sub = "Order made — %s" % _boxes_w(o["boxes"]), ("Not sent: %s" % o["msg_error"].replace("_", " ")) if o["msg_error"] else "goes out at the next run"
        return ("<a href='%s/%d' style='display:block;text-decoration:none;background:#fff4e5;border-radius:10px;padding:10px 12px;color:#8a4b0b;margin-top:8px'>"
                "<b>%s ›</b><br><span style='font-size:13px'>%s</span></a>" % (BASE, o["id"], _esc(w), _esc(sub)))
    st = XF.size_state(con, size, today)
    if st.get("due"):
        return ("<p class='xp-14' style='color:#8a4b0b'><b>%s</b></p>" % ("Ordering automatically at the next run" if auto_on() else "Automatic orders are off — order a box:")
                + ("" if auto_on() else "<form method=post action='%s/new' style='margin:4px 0'><input type=hidden name=size value='%s'><input type=hidden name=boxes value='1'>"
                   "<button class='xp-pill'>Order 1 box now</button></form>" % (BASE, size)))
    return ""


def env_html(size):
    word = {"8x10": "small", "11x14": "large"}.get(size, "")
    return "<p class='xp-14 xo-env' data-env='%s' style='background:#f6f6f3;border-radius:10px;padding:8px 10px;margin-top:8px'>Envelopes %s — reading…</p>" % (word, word)


TODAY_CARDS = """<section class='xp-card' style='grid-column:1/-1'><div class='xp-ch'><h3>Automatic orders — your settings</h3><span class='xp-chip %s'>%s</span></div>
<p class='xp-14'>Film: <b>1 box</b> per size needed, when under <b>%s</b> days left and no spare box; one open order per size at a time. Sent from the reception phone to
the films supplier (every 30 minutes, 08:00–20:30). Awdhesh: WhatsApp when the order goes out and when the films come. Reminders: no bill %d days after
sending — every morning to you and Shavez; a bill not checked by evening — to Shavez. Envelopes: 250 of a size go on the stationery order when under a month is
left. Switch: <b>Automatic X-ray film orders</b> on your Switches card.</p>
<p class='xp-14'><b>Who hears what</b> — <b>You</b> (console + phone): order sent · films came / short · no bill in %d days · order not sent. <b>Shavez</b>
(phone): order sent · call Jugnu when no bill · check the scanned bill. <b>Awdhesh</b> (WhatsApp): the order went · the films came.%s</p></section>"""

ENV_JS = """<script>(function(){var els=document.querySelectorAll('.xo-env');if(!els.length)return;
fetch('/scanapp/stationery/api/envelopes',{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.json();}).then(function(j){
var E=(j&&j.envelopes)||{};Array.prototype.forEach.call(els,function(el){var e=E[el.getAttribute('data-env')];if(!e){el.textContent='Envelopes: not on the stationery list';return;}
var d=e.days===null?'':(e.days<31?' · about '+e.days+' days':' · about '+Math.round(e.days/30*2)/2+' months');
el.innerHTML='<b>Envelopes '+el.getAttribute('data-env')+'</b> · '+(e.left===null?'?':e.left)+' left'+d+(e.per30!==null?' <span style=\"color:#5c5c57\">(one per patient · '+e.per30+' in 30 days)</span>':'')
+(e.low?' <span style=\"color:#8a4b0b;font-weight:700\">· '+e.print+' on the stationery order</span>':'');});}).catch(function(){
Array.prototype.forEach.call(els,function(el){el.textContent='Envelopes: the stationery stock could not be read just now';});});})();</script>"""


def _mount_pages(XP):
    was_card, was_today = XP._size_card, XP.page_today

    def _size_card(con, size, today):
        h = was_card(con, size, today)
        try:
            ensure(con)
            if auto_on() or open_orders(con, size):
                h = re.sub(r"<a class='xp-pill wa'[^>]*>.*?</a>", "", h, count=1, flags=re.S)
            add = status_html(con, size, today) + env_html(size)
            if h.endswith("</section>"):
                h = h[:-len("</section>")] + add + "</section>"
        except Exception as ex:                                      # noqa: BLE001 -- the card as before
            print("xray_order S1365 card: %s" % ex, file=sys.stderr)
        return h

    def page_today(today):
        resp = was_today(today)
        try:
            con = XF._db()
            ensure(con)
            nd = XF.setting(con, "order.days")
            on = auto_on()
            tech = contact(con, TECH_ROLE[0])
            miss = "" if (tech is not None and tech["phone"]) else " <span style='color:#8a4b0b'>Awdhesh's number is not on the Contacts list yet (Film &amp; stock).</span>"
            cards = TODAY_CARDS % ("ok" if on else "mut", "On" if on else "Off", XF._esc(nd), REMIND_DAYS, REMIND_DAYS, miss)
            body = resp.get_data(as_text=True)
            mark = "<p class='xp-foot'>"
            if mark in body:
                body = body.replace(mark, cards + mark, 1)
            body = body.replace("</body>", ENV_JS + "</body>", 1)
            resp.set_data(body)
        except Exception as ex:                                      # noqa: BLE001
            print("xray_order S1365 today: %s" % ex, file=sys.stderr)
        return resp

    XP._size_card, XP.page_today = _size_card, page_today


def _after(resp):
    """Shavez's morning film count page: the order's state under its title."""
    try:
        from flask import request                                    # noqa: PLC0415
        if request.method != "GET" or request.path != XF.BASE + "/subah" or resp.status_code != 200 or "html" not in (resp.mimetype or ""):
            return resp
        con = XF._db()
        ensure(con)
        parts = []
        for size in XF.SIZE_KEYS:
            s = status_html(con, size, XF._today())
            if s:
                parts.append("<div class='card'><b>%s film</b>%s</div>" % (XF._esc(_label(size)), s))
        if parts:
            body = resp.get_data(as_text=True)
            if "</h1>" in body:
                resp.set_data(body.replace("</h1>", "</h1>" + "".join(parts), 1))
    except Exception as ex:                                          # noqa: BLE001
        print("xray_order S1365 morning: %s" % ex, file=sys.stderr)
    return resp


def init(app, xf_module):
    """Mount: the order pages, his page's cards, Shavez's line; Awdhesh's role on the contacts list. Touches no database (F-303)."""
    global XF
    XF = xf_module
    if TECH_ROLE[0] not in XF.ROLE_LABEL:
        XF.ROLE_LABEL[TECH_ROLE[0]] = TECH_ROLE[1]
        XF.ROLES = tuple(XF.ROLES) + (TECH_ROLE,)
    app.add_url_rule(BASE + "/<int:oid>", "xo_order", order_view)
    app.add_url_rule(BASE + "/check", "xo_check", check_post, methods=["POST"])
    app.add_url_rule(BASE + "/close", "xo_close", close_post, methods=["POST"])
    app.add_url_rule(BASE + "/resend", "xo_resend", resend_post, methods=["POST"])
    app.add_url_rule(BASE + "/new", "xo_new", new_post, methods=["POST"])
    app.add_url_rule(BASE + "/api/console", "xo_console", console)
    XP = sys.modules.get("xray_place")
    if XP is not None and getattr(XP, "XF", None) is not None:
        _mount_pages(XP)
    app.after_request(_after)
    return VERSION


# ---------------------------------------------------------------- the CLI (cron)
def _cli_xf():
    global XF
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import xray_film as xf                                           # noqa: PLC0415
    XF = xf
    return xf


def main(argv):
    if len(argv) >= 2 and argv[1] in ("--tick", "--ensure", "--selfcheck"):
        p = argv[2] if len(argv) >= 3 else os.environ.get("FINANCE_DB", os.path.join(HERE, "finance.db"))
        _cli_xf()
        con = sqlite3.connect(p, timeout=30)
        con.row_factory = sqlite3.Row
        try:
            if argv[1] == "--ensure":
                ensure(con)
                print("xray_order %s: tables ready (xo_order, xo_alloc, xo_note)" % VERSION)
            elif argv[1] == "--selfcheck":
                print("xray_order %s: switch %s; open orders %d" % (VERSION, "ON" if auto_on() else "OFF",
                                                                   len(open_orders(con)) if con.execute("SELECT 1 FROM sqlite_master WHERE name='xo_order'").fetchone() else 0))
            else:
                if os.path.exists(os.environ.get("XRAYORDER_OFF", "/root/finance/_off/S1365_OFF")):
                    print("xray_order: _off/S1365_OFF present -- nothing done")
                    return 0
                print("xray_order %s %s: %s" % (VERSION, _stamp(), json.dumps(tick(con), ensure_ascii=False)))
        finally:
            con.close()
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
