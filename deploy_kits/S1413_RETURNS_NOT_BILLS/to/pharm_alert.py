#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pharm_alert.py -- S1185_ALERT_ROAD (08-Dec-2026, Sanjeevni session 654; S653_PACK_STRENGTH_PLAN kit E1; the owner's 'All ok' 06:42 IST on
https://claude.ai/artifact/PzM685iq93kSFB5g6ks6Zg and 'proceed' 06:48).

ONE ROAD FOR THE PHARMACY'S ALERTS (a pack changed, a wrong strength, a substitute ...). This kit is the road only -- it raises nothing
by itself; the kinds that use it come in their own kits (E3 PACK_EDITED, E2 PACK_NEW_NAME, E4 STRENGTH_CHECK). One alert = one row of
pharm_alert (audited in pharm_alert_log), with one step per staff member concerned (pharm_alert_step):

  * HIM, in three places at once, the same alert: a red box at the top of his Purchase orders page (/finance/porders/flow), one line in
    the Sanjeevni Hub's Needs you (group Orders), and one line in his command console's Needs you (the parent's aaj_duties.json row
    manoj.pharm_alerts reads this table). 'Noted' in the red box clears all three together; so does the alert settling. The phone at once:
    one owner_notice row (key pharm_alert:<id>) for its five-minute tick -- recorded, retried (A-D251).
  * EACH STAFF MEMBER CONCERNED (Darpan, Amir, reception): one line on their own Aaj ka kaam from the next refresh (the parent's
    aaj_duties.json rows darpan./amir./reception.pharm_alerts, kind fetch, read from GET /finance/sanjeevni/alerts/api/line with the
    person's own login) until their step is done, and a phone push (this file's --tick, every five minutes 07-21) once. The line opens
    /finance/sanjeevni/alerts: the person's own cards, action lines only, Hinglish (his 01-Dec rule). A 'tap' step closes on the person's
    tap; a 'marg' step (Amir's Marg corrections) has no button and closes only when its kind's checker reads Marg right (--tick).
  * Settled when every step is done (or, with no step, when he notes it). He sees who has seen / done what as chips on the red box.

A kind plugs in with register(kind, check=, on_tap=, on_owner=). Nothing here returns, orders, edits Marg or touches the order book.

Switch: setting alert.on ('1' on, '0' off -- off: nothing raised, every place empty). Logins: alert.reception_logins (who is 'reception'
here), alert.reception_push (whom reception's push goes to). The off-switch files /root/finance/_off/ALL_OFF and PHARM_ALERT_OFF stop the
tick. Writes only its own three tables, owner_notice rows of kind pharm_alert, and its settings.
"""
import datetime as dt
import html
import json
import os
import re
import sqlite3
import sys

KIT = "S1185_ALERT_ROAD"
HERE = os.path.dirname(os.path.abspath(__file__))
LIVE_DB = os.environ.get("FINANCE_DB", os.path.join(HERE, "finance.db"))
OFF_DIR = os.environ.get("PHARM_ALERT_OFF_DIR", os.path.join(HERE, "_off"))
PAGE = "/finance/sanjeevni/alerts"
OWNER_PAGE = "/finance/porders/flow"
BOX_ID = "pa1185"
PERSONS = ("darpan", "amir", "reception")
PERSON_EN = {"darpan": "Darpan", "amir": "Amir", "reception": "Reception"}
MAX_TRIES = 3
PUSHER = None                       # the walk: (login, title, body, url, tag) -> True / False
CLOCK = None                        # the walk: a datetime for 'now'

SCHEMA = (
    "CREATE TABLE IF NOT EXISTS pharm_alert (id INTEGER PRIMARY KEY, kind TEXT NOT NULL, key TEXT UNIQUE NOT NULL, item TEXT NOT NULL DEFAULT '', "
    "dealer TEXT NOT NULL DEFAULT '', head_en TEXT NOT NULL, body_en TEXT NOT NULL DEFAULT '', owner_buttons TEXT NOT NULL DEFAULT '[]', "
    "data TEXT NOT NULL DEFAULT '{}', made_at TEXT NOT NULL, owner_noted_at TEXT, owner_noted_by TEXT, settled_at TEXT, settled_how TEXT)",
    "CREATE TABLE IF NOT EXISTS pharm_alert_step (id INTEGER PRIMARY KEY, alert_id INTEGER NOT NULL, person TEXT NOT NULL, need TEXT NOT NULL, "
    "title_hi TEXT NOT NULL, body_hi TEXT NOT NULL DEFAULT '', buttons TEXT NOT NULL DEFAULT '[]', made_at TEXT NOT NULL, seen_at TEXT, "
    "done_at TEXT, done_by TEXT, done_how TEXT, pushed_at TEXT, push_tries INTEGER NOT NULL DEFAULT 0, push_how TEXT)",
    "CREATE INDEX IF NOT EXISTS ix_pharm_alert_step ON pharm_alert_step (alert_id)",
    "CREATE INDEX IF NOT EXISTS ix_pharm_alert_open ON pharm_alert_step (person, done_at)",
    "CREATE TABLE IF NOT EXISTS pharm_alert_log (id INTEGER PRIMARY KEY, at TEXT NOT NULL, who TEXT NOT NULL DEFAULT '', alert_id INTEGER, "
    "step_id INTEGER, action TEXT NOT NULL, note TEXT NOT NULL DEFAULT '')",
)
SETTINGS = (
    ("alert.on", "1", "S1185: the pharmacy alert road (pharm_alert.py) -- '1' on, '0' off: nothing raised, every place empty"),
    ("alert.reception_logins", "reception,shivani,alisha", "S1185: logins that are 'reception' for the pharmacy alerts"),
    ("alert.reception_push", "reception", "S1185: logins reception's alert push goes to"),
    ("alert.push_hours", "08-21", "S1185: a staff push only between these hours (IST)"),
)
HANDLERS = {}


# ====================================================================== small things
def now():
    return (CLOCK or dt.datetime.now()).replace(microsecond=0)


def stamp(t=None):
    return (t or now()).isoformat(timespec="seconds")


def esc(s):
    return html.escape("" if s is None else str(s), quote=True)


def hm(ts):
    s = str(ts or "")
    return s[11:16] if len(s) >= 16 else ""


def dm(ts):
    s = str(ts or "")[:10]
    return "%s-%s" % (s[8:10], s[5:7]) if len(s) == 10 else ""


def log(where, e):
    print("pharm_alert %s: %r" % (where, e), file=sys.stderr)


def _table(con, name):
    try:
        return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None
    except sqlite3.Error:
        return False


def ensure(con):
    for s in SCHEMA:
        con.execute(s)
    for k, v, note in SETTINGS:
        con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, note))
    con.commit()


def setting(con, key, default=""):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    except sqlite3.Error:
        return default
    return default if r is None or r[0] is None else str(r[0])


def on(con):
    return _table(con, "pharm_alert") and setting(con, "alert.on", "0").strip() == "1"


def logins(con, key, default):
    return [x.strip().lower() for x in setting(con, key, default).split(",") if x.strip()]


def person_of(con, login):
    """A login -> 'darpan' / 'amir' / 'reception' / None."""
    lg = str(login or "").strip().lower()
    if lg in ("darpan", "amir"):
        return lg
    if lg and lg in logins(con, "alert.reception_logins", "reception,shivani,alisha"):
        return "reception"
    return None


def _log(con, who, aid, sid, action, note=""):
    con.execute("INSERT INTO pharm_alert_log (at, who, alert_id, step_id, action, note) VALUES (?,?,?,?,?,?)",
                (stamp(), str(who or ""), aid, sid, action, str(note or "")[:400]))


def register(kind, check=None, on_tap=None, on_owner=None):
    """A kind plugs in: check(con, alert, step) -> True when a 'marg' step is right in Marg now; on_tap(con, alert, step, how, who);
    on_owner(con, alert, code, who) -> a short English message. Each is called inside the request / the tick and may write its own tables."""
    HANDLERS[kind] = dict(check=check, on_tap=on_tap, on_owner=on_owner)


def _row(con, sql, args=()):
    cur = con.execute(sql, args)
    cols = [d[0] for d in cur.description]
    r = cur.fetchone()
    cur.close()                                                    # never keep a read lock open on the service's connection
    return dict(zip(cols, r)) if r is not None else None


def _rows(con, sql, args=()):
    cur = con.execute(sql, args)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def _jl(s, default):
    try:
        v = json.loads(s or "")
        return v if isinstance(v, type(default)) else default
    except (TypeError, ValueError):
        return default


# ====================================================================== raising and closing
def raise_alert(con, kind, key, head_en, body_en="", item="", dealer="", steps=(), owner_buttons=(), data=None, push=True):
    """One alert, once per key -> (id, new). steps: [dict(person, need 'tap'|'marg', title_hi, body_hi, buttons [[code, label_hi, style]])].
    owner_buttons: [[code, label_en, style]] beside his 'Noted' (each handled by the kind's on_owner). Refused (None, False) when off."""
    if not on(con):
        return None, False
    t = stamp()
    cur = con.execute("INSERT OR IGNORE INTO pharm_alert (kind, key, item, dealer, head_en, body_en, owner_buttons, data, made_at) "
                      "VALUES (?,?,?,?,?,?,?,?,?)",
                      (kind, key, item, dealer, head_en, body_en, json.dumps([list(b) for b in owner_buttons], ensure_ascii=False),
                       json.dumps(data or {}, ensure_ascii=False), t))
    if not cur.rowcount:
        r = con.execute("SELECT id FROM pharm_alert WHERE key=?", (key,)).fetchone()
        con.commit()                                               # the ignored insert opened a transaction: never leave it holding the lock
        return (int(r[0]) if r else None), False
    aid = int(cur.lastrowid)
    for s in steps:
        p = str(s.get("person") or "")
        if p not in PERSONS:
            raise ValueError("no such person: %r" % p)
        need = str(s.get("need") or "tap")
        if need not in ("tap", "marg"):
            raise ValueError("no such need: %r" % need)
        con.execute("INSERT INTO pharm_alert_step (alert_id, person, need, title_hi, body_hi, buttons, made_at) VALUES (?,?,?,?,?,?,?)",
                    (aid, p, need, str(s.get("title_hi") or ""), str(s.get("body_hi") or ""),
                     json.dumps([list(b) for b in (s.get("buttons") or [])], ensure_ascii=False), t))
    _log(con, "system", aid, None, "raised", "%s %s" % (kind, key))
    if push:
        try:
            import owner_notice                                    # noqa: PLC0415 -- beside this file; its tick sends (A-D251)
            owner_notice.ensure(con)
            con.execute("INSERT OR IGNORE INTO owner_notice (key, kind, title, body, made_at) VALUES (?,?,?,?,?)",
                        ("pharm_alert:%d" % aid, "pharm_alert", ("Sanjeevni: %s" % head_en)[:120], (body_en or head_en)[:600],
                         owner_notice.stamp(owner_notice.now_ist())))
        except Exception as e:                                     # noqa: BLE001 -- the alert stands; his three places show it
            log("owner_notice", e)
    con.commit()
    return aid, True


def _settle(con, aid, how):
    a = _row(con, "SELECT * FROM pharm_alert WHERE id=?", (aid,))
    if not a or a["settled_at"]:
        return False
    left = con.execute("SELECT COUNT(*) FROM pharm_alert_step WHERE alert_id=? AND done_at IS NULL", (aid,)).fetchone()[0]
    n = con.execute("SELECT COUNT(*) FROM pharm_alert_step WHERE alert_id=?", (aid,)).fetchone()[0]
    if left:
        return False
    if n == 0 and not a["owner_noted_at"]:
        return False                                               # an alert for him alone settles only on his word
    con.execute("UPDATE pharm_alert SET settled_at=?, settled_how=? WHERE id=?", (stamp(), how, aid))
    _log(con, "system", aid, None, "settled", how)
    return True


def withdraw(con, aid, why, who="system"):
    """S1413: an alert found false -- its open steps closed and the alert settled, with the reason; gone from every place. A step a person
    had already done keeps their tap. -> True when this call closed it."""
    a = _row(con, "SELECT * FROM pharm_alert WHERE id=?", (aid,))
    if not a or a["settled_at"]:
        return False
    t = stamp()
    con.execute("UPDATE pharm_alert_step SET done_at=?, done_by=?, done_how='withdrawn' WHERE alert_id=? AND done_at IS NULL", (t, str(who), aid))
    con.execute("UPDATE pharm_alert SET settled_at=?, settled_how=? WHERE id=? AND settled_at IS NULL", (t, ("withdrawn: %s" % why)[:300], aid))
    _log(con, who, aid, None, "withdrawn", why)
    con.commit()
    return True


def note(con, aid, who):
    """His 'Noted': gone from his three places together. The staff's open steps stay theirs until done."""
    a = _row(con, "SELECT * FROM pharm_alert WHERE id=?", (aid,))
    if not a:
        return False, "no such alert"
    if a["owner_noted_at"] or a["settled_at"]:
        return True, "already"
    con.execute("UPDATE pharm_alert SET owner_noted_at=?, owner_noted_by=? WHERE id=?", (stamp(), str(who or ""), aid))
    _log(con, who, aid, None, "noted")
    _settle(con, aid, "noted")
    con.commit()
    return True, "noted"


def owner_action(con, aid, code, who):
    a = _row(con, "SELECT * FROM pharm_alert WHERE id=?", (aid,))
    if not a:
        return False, "no such alert"
    if code == "noted":
        return note(con, aid, who)
    if code not in [str(b[0]) for b in _jl(a["owner_buttons"], [])]:
        return False, "no such button"
    h = (HANDLERS.get(a["kind"]) or {}).get("on_owner")
    if h is None:
        return False, "this alert's kind is not installed"
    msg = h(con, a, code, who)
    _log(con, who, aid, None, "owner:%s" % code, msg or "")
    con.commit()
    return True, msg or "done"


def tap(con, sid, how, person, who):
    s = _row(con, "SELECT * FROM pharm_alert_step WHERE id=?", (sid,))
    if not s:
        return 404, "no such step"
    if s["person"] != person:
        return 403, "not yours"
    if s["need"] != "tap":
        return 400, "this one closes by itself"
    if how not in [str(b[0]) for b in _jl(s["buttons"], [])]:
        return 400, "no such button"
    if s["done_at"]:
        return 200, "already"
    a = _row(con, "SELECT * FROM pharm_alert WHERE id=?", (s["alert_id"],))
    h = (HANDLERS.get(a["kind"]) or {}).get("on_tap") if a else None
    if h is not None:
        h(con, a, s, how, who)
    con.execute("UPDATE pharm_alert_step SET done_at=?, done_by=?, done_how=?, seen_at=COALESCE(seen_at, ?) WHERE id=?",
                (stamp(), str(who or ""), how, stamp(), sid))
    _log(con, who, s["alert_id"], sid, "tap", how)
    _settle(con, s["alert_id"], "all done")
    con.commit()
    return 200, "done"


# ====================================================================== what each place reads
def owner_open(con):
    """His alerts not noted and not settled, newest first, each with its steps."""
    if not on(con):
        return []
    out = _rows(con, "SELECT * FROM pharm_alert WHERE owner_noted_at IS NULL AND settled_at IS NULL ORDER BY id DESC")
    for a in out:
        a["steps"] = _rows(con, "SELECT * FROM pharm_alert_step WHERE alert_id=? ORDER BY id", (a["id"],))
        a["buttons"] = _jl(a["owner_buttons"], [])
    return out


def open_for(con, person):
    if not on(con) or person not in PERSONS:
        return []
    out = _rows(con, "SELECT s.*, a.kind, a.item, a.dealer, a.made_at AS alert_made FROM pharm_alert_step s JOIN pharm_alert a ON a.id = s.alert_id "
                     "WHERE s.person=? AND s.done_at IS NULL AND a.settled_at IS NULL ORDER BY s.id", (person,))
    for s in out:
        s["btns"] = _jl(s["buttons"], [])
    return out


def line(con, login):
    """The Aaj ka kaam door: {ok, mine_open, mine_text} for this login (0 for anyone without a step open)."""
    out = dict(ok=True, kit=KIT, mine_open=0, mine_text="")
    p = person_of(con, login)
    if not p:
        return out
    st = open_for(con, p)
    if st:
        out["mine_open"] = len(st)
        out["mine_text"] = st[0]["title_hi"] + ((" (aur %d)" % (len(st) - 1)) if len(st) > 1 else "")
    return out


def needs_lines(con):
    """The Hub's Needs you: one red line per alert open for him (group Orders), opening his red box."""
    try:
        return [dict(cls="bad", target="porders", href="%s#%s" % (OWNER_PAGE, BOX_ID), key="pharm_alert:%d" % a["id"],
                     text="Pharmacy alert: %s" % a["head_en"]) for a in owner_open(con)]
    except Exception as e:                                         # noqa: BLE001
        log("needs_lines", e)
        return []


CONSOLE_SQL = ("SELECT COUNT(*) AS n, MIN(substr(made_at,1,10)) AS since FROM pharm_alert WHERE owner_noted_at IS NULL AND settled_at IS NULL "
               "AND COALESCE((SELECT value FROM setting WHERE key = 'alert.on'), '0') = '1'")


# ====================================================================== his red box
CSS = ("<style>#pa1185{max-width:1080px;margin:8px auto 4px;padding:0 12px;font:15px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1d1d1b}"
       "#pa1185 .box{background:#fef2f2;border:2px solid #b91c1c;border-radius:12px;padding:12px 14px}"
       "#pa1185 h3{margin:0 0 10px;font-size:16px;color:#991b1b}"
       "#pa1185 .al{background:#fff;border:1px solid #fecaca;border-radius:10px;padding:12px 14px;margin:0 0 10px}"
       "#pa1185 .al:last-child{margin-bottom:0}#pa1185 .bd{font-size:13px;color:#334155;margin-top:4px}"
       "#pa1185 .ch{display:inline-block;padding:3px 10px;border-radius:999px;font-size:12px;margin:6px 6px 0 0}"
       "#pa1185 .ok{background:#dcfce7;color:#14532d}#pa1185 .wt{background:#fef3c7;color:#78350f}"
       "#pa1185 .bt{min-height:44px;padding:0 18px;border-radius:10px;font-weight:600;font-size:14px;margin:8px 8px 0 0;cursor:pointer}"
       "#pa1185 .b1{border:0;background:#1d4ed8;color:#fff}#pa1185 .b2{border:1px solid #1d4ed8;background:#fff;color:#1d4ed8}"
       "#pa1185 .b3{border:1px solid #b91c1c;background:#fff;color:#b91c1c}#pa1185 .ms{font-size:13px;color:#991b1b;margin-top:6px}</style>")
JS = ("<script>(function(){var R=document.getElementById('pa1185');if(!R)return;R.addEventListener('click',function(ev){"
      "var b=ev.target.closest('button[data-a]');if(!b)return;var two=b.getAttribute('data-two')==='1';"
      "if(two&&!b.getAttribute('data-armed')){b.setAttribute('data-armed','1');b.setAttribute('data-l',b.textContent);"
      "b.textContent='Tap again: '+b.textContent;setTimeout(function(){if(b.getAttribute('data-armed')){b.removeAttribute('data-armed');"
      "b.textContent=b.getAttribute('data-l');}},5000);return;}b.disabled=true;var m=b.parentNode.querySelector('.ms');"
      "fetch('/finance/sanjeevni/alerts/api/owner',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},"
      "body:JSON.stringify({id:+b.getAttribute('data-a'),code:b.getAttribute('data-c')})}).then(function(r){return r.json().then(function(j){return [r.ok,j];});})"
      ".then(function(x){if(x[0]&&x[1].ok){location.reload();}else{b.disabled=false;if(m)m.textContent=(x[1]&&x[1].message)||'Not done.';}})"
      ".catch(function(){b.disabled=false;if(m)m.textContent='Not done: no answer from the server.';});});})();</script>")
STYLE = {"main": "b1", "plain": "b2", "red": "b3"}


def _chip(s):
    who = PERSON_EN.get(s["person"], s["person"])
    if s["done_at"]:
        how = s["done_how"] or "done"
        if s["need"] == "marg":
            how = "Marg right"
        else:
            for b in _jl(s["buttons"], []):
                if str(b[0]) == how:
                    how = str(b[1])
        return '<span class="ch ok">%s: %s %s</span>' % (esc(who), esc(how), esc(hm(s["done_at"])))
    if s["need"] == "marg":
        return '<span class="ch wt">%s: Marg not right yet</span>' % esc(who)
    return '<span class="ch wt">%s: not done yet%s</span>' % (esc(who), (" (seen %s)" % hm(s["seen_at"])) if s["seen_at"] else "")


def box_html(con):
    al = owner_open(con)
    if not al:
        return ""
    h = [CSS, '<div id="%s" data-kit="%s"><div class="box"><h3>Needs you · %d alert%s</h3>' % (BOX_ID, KIT, len(al), "" if len(al) == 1 else "s")]
    for a in al:
        h.append('<div class="al" data-k="%s"><div><b>%s</b>%s</div>' % (esc(a["kind"]), esc(a["head_en"]),
                 (" — %s" % esc(a["body_en"])) if a["body_en"] else ""))
        if a["steps"]:
            h.append("<div>%s</div>" % "".join(_chip(s) for s in a["steps"]))
        h.append('<div class="bd">%s</div>' % esc(dm(a["made_at"]) + " " + hm(a["made_at"])))
        h.append('<div><button type="button" class="bt b1" data-a="%d" data-c="noted">Noted</button>' % a["id"])
        for b in a["buttons"]:
            h.append('<button type="button" class="bt %s" data-a="%d" data-c="%s" data-two="1">%s</button>'
                     % (STYLE.get(str(b[2]) if len(b) > 2 else "plain", "b2"), a["id"], esc(b[0]), esc(b[1])))
        h.append('<div class="ms"></div></div></div>')
    h.append("</div></div>")
    h.append(JS)
    return "".join(h)


def insert_box(page_html, box):
    """The red box first under the purchase navigation: right before his order-book section (S1134) when it is there, else right before
    the page's top bar. The page unchanged when neither is found once, or when the box is there already."""
    if not box or ('id="%s"' % BOX_ID) in page_html:
        return page_html
    try:
        import owner_book as OB                                    # noqa: PLC0415 -- its own constants
        cut, top = OB.CSS, OB.TOP
    except Exception:                                              # noqa: BLE001
        cut, top = None, '<div style="max-width:1080px;margin:0 auto;padding:8px 12px">'
    for a in (cut, top):
        if a and page_html.count(a) == 1:
            i = page_html.index(a)
            return page_html[:i] + box + page_html[i:]
    return page_html


# ====================================================================== the staff's page (Hinglish, action lines only)
SCSS = ("<style>body{margin:0;background:#f3f4f6;font:16px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#111827}"
        ".w{max-width:520px;margin:0 auto;padding:14px}h1{font-size:19px;margin:4px 0 12px}"
        ".c{background:#fff;border:2px solid #b91c1c;border-radius:12px;padding:14px;margin:0 0 12px}"
        ".t{font-size:16px;font-weight:700;margin-bottom:6px}.b{white-space:pre-line;margin-bottom:6px}"
        ".bt{display:block;width:100%;min-height:48px;border-radius:10px;font-weight:700;font-size:15px;margin-top:8px;cursor:pointer}"
        ".main{border:0;background:#1d4ed8;color:#fff}.plain{border:1px solid #1d4ed8;background:#fff;color:#1d4ed8}"
        ".red{border:1px solid #b91c1c;background:#fff;color:#b91c1c}.ms{color:#991b1b;font-size:14px;margin-top:6px}"
        ".none{background:#fff;border-radius:12px;padding:14px}a{color:#1d4ed8}</style>")
SJS = ("<script>document.addEventListener('click',function(ev){var b=ev.target.closest('button[data-s]');if(!b)return;b.disabled=true;"
       "var m=b.parentNode.querySelector('.ms');fetch('/finance/sanjeevni/alerts/api/tap',{method:'POST',credentials:'same-origin',"
       "headers:{'Content-Type':'application/json'},body:JSON.stringify({step:+b.getAttribute('data-s'),how:b.getAttribute('data-h')})})"
       ".then(function(r){return r.json().then(function(j){return [r.status,j];}).catch(function(){return [r.status,{}];});})"
       ".then(function(x){if(x[0]===200&&x[1].ok){location.reload();return;}b.disabled=false;"
       "if(m)m.textContent=x[0]===428?'Pehle apna naam chuniye.':((x[1]&&x[1].message)||'Nahi hua, dobara dabaiye.');})"
       ".catch(function(){b.disabled=false;if(m)m.textContent='Server se jawab nahi aaya, dobara dabaiye.';});});</script>")


def staff_html(con, person):
    st = open_for(con, person)
    if st:
        now_ = stamp()
        con.execute("UPDATE pharm_alert_step SET seen_at=? WHERE person=? AND done_at IS NULL AND seen_at IS NULL", (now_, person))
        con.commit()
    h = ['<!doctype html><html lang="hi-Latn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
         '<title>Dawa alert</title>', SCSS, '</head><body><div class="w" data-kit="%s"><h1>Dawa alert</h1>' % KIT]
    if not st:
        h.append('<div class="none">Kuch baaki nahi.</div>')
    for s in st:
        h.append('<div class="c"><div class="t">%s</div>' % esc(s["title_hi"]))
        if s["body_hi"]:
            h.append('<div class="b">%s</div>' % esc(s["body_hi"]))
        for b in s["btns"]:
            h.append('<button type="button" class="bt %s" data-s="%d" data-h="%s">%s</button>'
                     % (esc(str(b[2]) if len(b) > 2 and str(b[2]) in STYLE else "main"), s["id"], esc(b[0]), esc(b[1])))
        h.append('<div class="ms"></div></div>')
    h.append('<p><a href="/finance/aaj">&larr; Aaj ka kaam</a></p></div>%s</body></html>' % SJS)
    return "".join(h)


# ====================================================================== the tick (cron, every five minutes 07-21)
def _off():
    for name in ("ALL_OFF", "PHARM_ALERT_OFF"):
        if os.path.exists(os.path.join(OFF_DIR, name)):
            return name
    return ""


def _push(login, title, body, url, tag):
    if PUSHER is not None:
        return PUSHER(login, title, body, url, tag)
    import evening_check as ev                                     # noqa: PLC0415 -- the call-back clock's own road (morning_push's)
    cc = ev._cc()
    if cc is None:
        return False
    r = cc.send(cc.get_pusher(None), [login], title, body, url, tag)
    try:
        return bool(r and int(r[0] or 0) > 0)
    except (TypeError, ValueError, IndexError):
        return bool(r)


def _in_hours(con, t):
    m = re.match(r"^\s*(\d{1,2})\s*-\s*(\d{1,2})\s*$", setting(con, "alert.push_hours", "08-21"))
    a, b = (int(m.group(1)), int(m.group(2))) if m else (8, 21)
    return a <= t.hour < b


def tick(con):
    """Marg checks for the open 'marg' steps (each kind's checker), then the staff pushes not yet sent. -> dict of counts."""
    out = dict(checked=0, closed=0, pushed=0, failed=0)
    if not on(con):
        return out
    for s in _rows(con, "SELECT s.* FROM pharm_alert_step s JOIN pharm_alert a ON a.id=s.alert_id WHERE s.need='marg' AND s.done_at IS NULL "
                        "AND a.settled_at IS NULL ORDER BY s.id"):
        a = _row(con, "SELECT * FROM pharm_alert WHERE id=?", (s["alert_id"],))
        chk = (HANDLERS.get(a["kind"]) or {}).get("check")
        if chk is None:
            continue
        out["checked"] += 1
        try:
            ok = bool(chk(con, a, s))
        except Exception as e:                                     # noqa: BLE001 -- the step stays open
            log("check %s" % s["id"], e)
            ok = False
        if ok:
            con.execute("UPDATE pharm_alert_step SET done_at=?, done_by='system', done_how='marg' WHERE id=?", (stamp(), s["id"]))
            _log(con, "system", s["alert_id"], s["id"], "marg_right")
            _settle(con, s["alert_id"], "all done")
            out["closed"] += 1
    con.commit()
    t = now()
    if not _in_hours(con, t):
        return out
    for s in _rows(con, "SELECT s.* FROM pharm_alert_step s JOIN pharm_alert a ON a.id=s.alert_id WHERE s.done_at IS NULL AND s.pushed_at IS NULL "
                        "AND s.push_tries < ? AND a.settled_at IS NULL AND substr(s.made_at,1,10) >= ? ORDER BY s.id",
                        (MAX_TRIES, (t.date() - dt.timedelta(days=1)).isoformat())):
        who = logins(con, "alert.reception_push", "reception") if s["person"] == "reception" else [s["person"]]
        ok_any, hows = False, []
        for w in who:
            try:
                ok = bool(_push(w, "Sanjeevni", s["title_hi"], PAGE, "pharm_alert_%d" % s["id"]))
            except Exception as e:                                 # noqa: BLE001
                ok = False
                hows.append("%s: %s" % (w, str(e)[:60]))
            ok_any = ok_any or ok
            hows.append("%s %s" % (w, "sent" if ok else "not sent"))
        con.execute("UPDATE pharm_alert_step SET push_tries=push_tries+1, push_how=?, pushed_at=? WHERE id=?",
                    ("; ".join(hows)[:200], stamp() if ok_any else None, s["id"]))
        out["pushed" if ok_any else "failed"] += 1
    con.commit()
    return out


# ====================================================================== the doors
def init(app, auth, db_getter=None, require_fn=None):
    """auth: porders' own (_auth -> u, con, kind, err); db_getter / require_fn: the app's, for a login not on the purchase unit (Amir)."""
    from flask import jsonify, request, Response                   # noqa: PLC0415

    def who():
        """porders' own login first; a login that unit refuses (403 -- Amir) is asked of the pharmacy unit. A shared login with no name
        picked (428) is never passed on."""
        u, con, kind, err = auth()
        if not err:
            return u, con, kind, None
        status = err[1] if isinstance(err, tuple) and len(err) > 1 else None
        if status == 403 and require_fn is not None and db_getter is not None:
            u2, err2 = require_fn("maker", "checker", "viewer", unit="medical")
            if not err2:
                return u2, db_getter(), "medical", None
        return None, None, None, err

    def login_of(u):
        return str((u or {}).get("login") or (u or {}).get("user") or "").lower()

    def nostore(r):
        r.headers["Cache-Control"] = "no-store"
        return r

    def api_line():
        u, con, kind, err = who()
        if err:
            r = jsonify(ok=False, mine_open=0)
            r.status_code = 401
            return nostore(r)
        try:
            if con.in_transaction:
                con.commit()
            return nostore(jsonify(line(con, login_of(u))))
        except Exception as e:                                     # noqa: BLE001 -- the list shows the door failed, never 'nothing to do'
            log("line", e)
            r = jsonify(ok=False, mine_open=0)
            r.status_code = 500
            return nostore(r)

    def page():
        u, con, kind, err = who()
        if err:
            return err
        p = person_of(con, login_of(u))
        if p is None:
            if kind == "owner":
                return Response("", status=302, headers={"Location": "%s#%s" % (OWNER_PAGE, BOX_ID)})
            return Response("Yeh page aapke liye nahi hai.", status=403, mimetype="text/plain")
        return nostore(Response(staff_html(con, p), mimetype="text/html"))

    def api_tap():
        u, con, kind, err = who()
        if err:
            return err
        p = person_of(con, login_of(u))
        if p is None:
            return jsonify(ok=False, message="Yeh aapke liye nahi hai."), 403
        j = request.get_json(silent=True) or {}
        try:
            load_kinds(con)
            code, msg = tap(con, int(j.get("step") or 0), str(j.get("how") or ""), p, str((u or {}).get("user") or login_of(u)))
        except Exception as e:                                     # noqa: BLE001
            if con.in_transaction:
                con.rollback()
            log("tap", e)
            return jsonify(ok=False, message="Nahi hua, dobara dabaiye."), 500
        return jsonify(ok=code == 200, message=msg), code

    def api_owner():
        u, con, kind, err = auth()
        if err:
            return err
        if kind != "owner":
            return jsonify(ok=False, message="Only the owner."), 403
        j = request.get_json(silent=True) or {}
        try:
            load_kinds(con)
            ok, msg = owner_action(con, int(j.get("id") or 0), str(j.get("code") or ""), login_of(u))
        except Exception as e:                                     # noqa: BLE001
            if con.in_transaction:
                con.rollback()
            log("owner", e)
            return jsonify(ok=False, message="Not done: %s" % str(e)[:80]), 500
        return jsonify(ok=ok, message=msg), (200 if ok else 400)

    for rule, ep, fn, methods in ((PAGE, "s1185_page", page, ["GET"]), (PAGE + "/api/line", "s1185_line", api_line, ["GET"]),
                                  (PAGE + "/api/tap", "s1185_tap", api_tap, ["POST"]), (PAGE + "/api/owner", "s1185_owner", api_owner, ["POST"])):
        if ep not in app.view_functions:
            app.add_url_rule(rule, ep, fn, methods=methods)

    ep = "order_flow_s920.flow_page"
    vf = app.view_functions.get(ep)
    if vf is None or getattr(vf, "_s1185", False):
        return vf is not None

    def _s1185_flow_page(*a, **k):
        r = vf(*a, **k)
        try:
            if request.args.get("rec") == "1" or not isinstance(r, tuple) or len(r) < 2 or r[1] != 200 or not isinstance(r[0], str):
                return r
            u, con, kind, err = auth()
            if err or kind != "owner":
                return r
            return (insert_box(r[0], box_html(con)),) + tuple(r[1:])
        except Exception as e:                                     # noqa: BLE001 -- the page as before
            log("box", e)
            return r
    _s1185_flow_page._s1185 = True
    app.view_functions[ep] = _s1185_flow_page
    return True


def load_kinds(con):
    """The kinds' own modules (setting alert.kinds, comma list; each calls register() when imported) -> the names loaded."""
    got = []
    for m in [x.strip() for x in setting(con, "alert.kinds", "").split(",") if x.strip()]:
        if not re.match(r"^[a-z_][a-z0-9_]*$", m):
            continue
        try:
            __import__(m)
            got.append(m)
        except Exception as e:                                     # noqa: BLE001 -- that kind's steps wait; the others go on
            log("kind %s" % m, e)
    return got


# ====================================================================== command line
def main(argv=None):
    import argparse                                                # noqa: PLC0415
    ap = argparse.ArgumentParser(description="the pharmacy alert road (S1185)")
    ap.add_argument("--db", default=LIVE_DB)
    ap.add_argument("--tick", action="store_true")
    ap.add_argument("--ensure", action="store_true")
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args(argv)
    con = sqlite3.connect(a.db, timeout=30)
    if a.ensure:
        ensure(con)
        print("%s: tables and settings there; alert.on=%s" % (KIT, setting(con, "alert.on")))
        return 0
    if a.tick:
        off = _off()
        if off:
            print("%s %s: off (%s)" % (stamp(), KIT, off))
            return 0
        if not _table(con, "pharm_alert"):
            print("%s %s: no table yet" % (stamp(), KIT))
            return 0
        load_kinds(con)
        r = tick(con)
        if any(r.values()):
            print("%s %s tick: %s" % (stamp(), KIT, r))
        return 0
    if a.show:
        for x in _rows(con, "SELECT id, kind, key, head_en, made_at, owner_noted_at, settled_at FROM pharm_alert ORDER BY id DESC LIMIT 20"):
            print(x)
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
