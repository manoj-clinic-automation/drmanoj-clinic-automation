#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ot_cases.py -- S1581_OT_CASES (the Scan App chat, session 763, 23-Dec-2026). NEW file, this project's.

ROUND 2 of the OT store (D1632; mock-up v5 FINAL, screens S5 'used for a case', S6 'taken from the DTH pharmacy', S7 'a kit to a
case', Y4 'DTH borrow -- open list'); step 5 of the OT sequence agreed with the parent on the board.
  - A CASE on every 'used' and every kit given: the clinic ID (typing it fills the name from the clinic's own patient master, the
    parent's /root/finance/finance.db patient_ref, opened READ-ONLY), the name, and one of TPA / Paying / Package / Ayushman (a kit:
    Package or Ayushman only, the parent's ruling D1631). Kept in assets.db: the clinic ID and the name shown, nothing else.
  - THE DTH PHARMACY BORROW: what the OT took from the DTH pharmacy for a case (item, how many, who, when); settled either 'given back
    in kind' (what, on) or 'written to his DTH account' (amount, the day paid). His and Shavez's open list in English; the staff's
    screens in Devanagari Hinglish (D1623).
  - The store count is unchanged in its rules: 'used' takes it down; a kit given takes nothing (the count drops when a kit is MADE).
The staff screens change only while the switch ots.case is ON (the Switches card); the owner has them always. It writes only its two
tables ots_case and ots_borrow; ot_store.py's own functions are wrapped, never edited. No number in this file.
"""
import datetime
import functools
import json
import os
import re
import sqlite3
import sys

from flask import abort, flash, g, jsonify, redirect, request, url_for

VERSION = "S1581"
AR = None
OS = None
MOUNTED = False
FIN_DB = os.environ.get("OTS_FINANCE_DB", "/root/finance/finance.db")
TYPES = ("TPA", "Paying", "Package", "Ayushman")
KIT_TYPES = ("Package", "Ayushman")
_IST = datetime.timezone(datetime.timedelta(minutes=330))

DDL = """
CREATE TABLE IF NOT EXISTS ots_case(id INTEGER PRIMARY KEY, at TEXT NOT NULL, who TEXT, clinic_id TEXT, name TEXT NOT NULL,
    ctype TEXT NOT NULL, act TEXT NOT NULL, kit_id INTEGER, lines_n INTEGER, note TEXT);
CREATE TABLE IF NOT EXISTS ots_borrow(id INTEGER PRIMARY KEY, case_id INTEGER NOT NULL, at TEXT NOT NULL, who TEXT, item_id INTEGER,
    name TEXT NOT NULL, qty INTEGER NOT NULL, state TEXT NOT NULL DEFAULT 'open', back_what TEXT, back_on TEXT, amount TEXT,
    paid_on TEXT, settled_at TEXT, settled_by TEXT);
CREATE INDEX IF NOT EXISTS ots_case_at ON ots_case(at);
CREATE INDEX IF NOT EXISTS ots_borrow_state ON ots_borrow(state, at);
"""


def ensure(db):
    db.executescript(DDL)
    db.commit()


def _now():
    return OS._now()


def _who():
    return OS._who()


def _role():
    return OS._role()


def case_on(db):
    return str(OS._setting(db, "ots.case", "off")).strip().lower() in ("on", "1", "yes", "true")


def for_me(db):
    return _role() == "owner" or case_on(db)


# ------------------------------------------------------------------ the clinic's patient master (read-only)
def patient_name(cid):
    """The name the clinic's own patient master holds for a clinic ID, or '' -- opened read-only; a merged ID follows to its target."""
    cid = (cid or "").strip()
    if not cid or len(cid) > 40 or cid.upper() == "WALK-IN":
        return ""
    try:
        con = sqlite3.connect("file:%s?mode=ro" % FIN_DB, uri=True, timeout=5)
        try:
            cols = {r[1] for r in con.execute("PRAGMA table_info(patient_ref)")}
            if not {"clinic_id", "name"} <= cols:
                return ""
            mi = "merged_into" if "merged_into" in cols else "NULL"
            r = con.execute("SELECT name, %s FROM patient_ref WHERE clinic_id=?" % mi, (cid,)).fetchone()
            if r and r[1]:
                t = con.execute("SELECT name FROM patient_ref WHERE id=?", (r[1],)).fetchone()
                if t and t[0]:
                    return t[0].strip()
            return (r[0] or "").strip() if r else ""
        finally:
            con.close()
    except sqlite3.Error:
        return ""


# ------------------------------------------------------------------ the case
def read_case(form, kit=False):
    """(clinic_id, name, type) from a form carrying the case box, or None when the form has no box (an old page)."""
    if form.get("c_on") != "1":
        return None
    cid = re.sub(r"\s+", "", form.get("c_cid") or "")[:40]
    name = re.sub(r"\s+", " ", form.get("c_name") or "").strip()[:80]
    ctype = (form.get("c_type") or "").strip()
    if cid and not name:
        name = patient_name(cid)
    if not name:
        raise ValueError("केस का नाम लिखें (या clinic ID)")
    if ctype not in (KIT_TYPES if kit else TYPES):
        raise ValueError("Kit सिर्फ़ Package या Ayushman केस को" if kit else "केस का टाइप चुनें: TPA / Paying / Package / Ayushman")
    return cid, name, ctype


def new_case(db, c, act, who, kit_id=None, lines_n=None):
    return db.execute("INSERT INTO ots_case(at, who, clinic_id, name, ctype, act, kit_id, lines_n) VALUES(?,?,?,?,?,?,?,?)",
                      (_now(), who, c[0] or None, c[1], c[2], act, kit_id, lines_n)).lastrowid


def case_word(cid, c):
    return "केस #%d: %s (%s)%s" % (cid, c[1], c[2], (" · " + c[0]) if c[0] else "")


# ------------------------------------------------------------------ the store's own functions, wrapped
_ORIG = {}


def _save_out(db, lines, who, note=None):
    c = None
    try:
        c = read_case(request.form) if request else None
    except RuntimeError:                                             # outside a request
        c = None
    if c is None:
        return _ORIG["save_out"](db, lines, who, note)
    kid = new_case(db, c, "used", who)
    n = _ORIG["save_out"](db, lines, who, case_word(kid, c))
    db.execute("UPDATE ots_case SET lines_n=? WHERE id=?", (n, kid))
    return n


def _give_kit(db, kid, who, note):
    c = None
    try:
        c = read_case(request.form, kit=True) if request else None
    except RuntimeError:
        c = None
    if c is None:
        return _ORIG["give_kit"](db, kid, who, note)
    k = db.execute("SELECT ready FROM ots_kit WHERE id=? AND active=1", (kid,)).fetchone()
    if not k or (k[0] or 0) <= 0:
        return _ORIG["give_kit"](db, kid, who, note)                 # its own words for 'not found' / 'not ready'
    cid = new_case(db, c, "kit", who, kit_id=kid)
    return _ORIG["give_kit"](db, kid, who, case_word(cid, c))


# ------------------------------------------------------------------ the borrow
def save_borrow(db, c, lines, who):
    if not isinstance(lines, list) or not lines:
        raise ValueError("कम से कम एक चीज़ लिखें")
    rows = []
    for ln in lines:
        if not isinstance(ln, dict):
            continue
        q = OS._int(ln.get("q"), 1, 99999)
        iid = OS._int(ln.get("id"), 1, 10 ** 9)
        name = re.sub(r"\s+", " ", str(ln.get("name") or "")).strip()[:120]
        if iid:
            r = db.execute("SELECT name FROM ots_item WHERE id=? AND active=1", (iid,)).fetchone()
            if r:
                name = r[0]
            else:
                iid = None
        if q and name:
            rows.append((iid, name, q))
    if not rows:
        raise ValueError("कम से कम एक चीज़ लिखें")
    kid = new_case(db, c, "dth", who, lines_n=len(rows))
    for iid, name, q in rows:
        db.execute("INSERT INTO ots_borrow(case_id, at, who, item_id, name, qty) VALUES(?,?,?,?,?,?)", (kid, _now(), who, iid, name, q))
    return kid, len(rows)


def _day(v):
    v = (v or "").strip()
    for f in ("%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d", "%d-%m-%y", "%d/%m/%y"):
        try:
            return datetime.datetime.strptime(v, f).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return None


def settle(db, bid, how, form, who):
    r = db.execute("SELECT state, name, qty FROM ots_borrow WHERE id=?", (bid,)).fetchone()
    if not r:
        raise ValueError("Not found.")
    if r[0] != "open":
        raise ValueError("Already settled.")
    if how == "kind":
        what = re.sub(r"\s+", " ", form.get("what") or "").strip()[:120] or ("%s x %d" % (r[1], r[2]))
        on = _day(form.get("on")) or OS._today().strftime("%Y-%m-%d")
        db.execute("UPDATE ots_borrow SET state='kind', back_what=?, back_on=?, settled_at=?, settled_by=? WHERE id=?",
                   (what, on, _now(), who, bid))
    elif how == "acct":
        amt = re.sub(r"[^0-9.]", "", form.get("amount") or "")
        try:
            ok = amt and 0 < float(amt) < 10 ** 7
        except ValueError:
            ok = False
        if not ok:
            raise ValueError("Write the amount as DTH wrote it.")
        on = _day(form.get("on"))
        if (form.get("on") or "").strip() and not on:
            raise ValueError("Write the day as 23-12-2026.")
        db.execute("UPDATE ots_borrow SET state='acct', amount=?, paid_on=?, settled_at=?, settled_by=? WHERE id=?",
                   (amt, on, _now(), who, bid))
    else:
        raise ValueError("Choose how it was settled.")


def open_rows(db):
    q = """SELECT b.id, b.at, b.who, b.name, b.qty, c.name, c.ctype, c.clinic_id FROM ots_borrow b JOIN ots_case c ON c.id=b.case_id
           WHERE b.state='open' ORDER BY b.at, b.id"""
    return [dict(zip(("id", "at", "who", "item", "qty", "case", "ctype", "cid"), r)) for r in db.execute(q)]


def settled_rows(db, days=30):
    since = (OS._today() - datetime.timedelta(days=days)).strftime("%Y-%m-%d")
    q = """SELECT b.id, b.name, b.qty, b.state, b.back_what, b.back_on, b.amount, b.paid_on, b.settled_at, b.settled_by, c.name, c.ctype
           FROM ots_borrow b JOIN ots_case c ON c.id=b.case_id WHERE b.state<>'open' AND b.settled_at>=? ORDER BY b.settled_at DESC"""
    return [dict(zip(("id", "item", "qty", "state", "what", "on", "amount", "paid_on", "at", "by", "case", "ctype"), r))
            for r in db.execute(q, (since,))]


def recent_cases(db, days=30):
    since = (OS._today() - datetime.timedelta(days=days)).strftime("%Y-%m-%d")
    out = []
    for r in db.execute("SELECT id, at, who, clinic_id, name, ctype, act, kit_id, lines_n FROM ots_case WHERE at>=? ORDER BY at DESC, id DESC",
                        (since,)):
        c = dict(zip(("id", "at", "who", "cid", "name", "ctype", "act", "kit_id", "n"), r))
        if c["act"] == "used":
            c["what"] = ", ".join("%s x %d" % (m[0], -(m[1] or 0)) for m in db.execute(
                "SELECT i.name, m.delta FROM ots_move m JOIN ots_item i ON i.id=m.item_id WHERE m.kind='out' AND m.ref LIKE ?",
                ("केस #%d:%%" % c["id"],)))
        elif c["act"] == "kit":
            k = db.execute("SELECT name FROM ots_kit WHERE id=?", (c["kit_id"],)).fetchone()
            c["what"] = "kit: %s" % (k[0] if k else "?")
        else:
            c["what"] = "from DTH pharmacy: " + ", ".join("%s x %d" % (b[0], b[1]) for b in db.execute(
                "SELECT name, qty FROM ots_borrow WHERE case_id=? ORDER BY id", (c["id"],)))
        out.append(c)
    return out


# ------------------------------------------------------------------ the case box (staff, Devanagari)
BOX_CSS = """<style>#s1581box .ty{display:grid;gap:6px;margin-top:6px}#s1581box .ty button{border-radius:10px;padding:10px 2px;font-size:14px;font-weight:700;
min-height:44px;border:2px solid #1D4E89;background:#fff;color:#1D4E89}#s1581box .ty button.on{background:#1D4E89;color:#fff}
#s1581box label{font-size:13px;color:#4A4843;display:block;margin-top:6px}#s1581box input{width:100%;box-sizing:border-box}
#s1581err{display:none;background:#FDECEA;color:#8A1C12;border-radius:10px;padding:8px 12px;font-weight:600;margin:6px 0}</style>"""


def box_html(types, hint=""):
    btn = "".join('<button type=button data-ty="%s">%s</button>' % (t, t) for t in types)
    return (BOX_CSS + '<div class=card id=s1581box><input type=hidden name=c_on value=1><input type=hidden name=c_type id=s1581ty>'
            '<label>Clinic ID (अगर है) <input type=text name=c_cid id=s1581cid autocomplete=off placeholder="Clinic ID"></label>'
            '<div class=sm id=s1581cidm></div>'
            '<label>केस (मरीज़ का नाम) <input type=text name=c_name id=s1581nm autocomplete=off></label>'
            '<div class=ty style="grid-template-columns:repeat(%d,minmax(0,1fr))">%s</div>%s</div><div id=s1581err></div>'
            % (len(types), btn, ('<div class=sm style="margin-top:6px">%s</div>' % hint) if hint else ""))


BOX_JS = """<script>(function(){var b=document.getElementById('s1581box');if(!b)return;var f=b.closest('form'),ty=document.getElementById('s1581ty'),
nm=document.getElementById('s1581nm'),cid=document.getElementById('s1581cid'),m=document.getElementById('s1581cidm'),er=document.getElementById('s1581err'),t0=null;
b.querySelectorAll('[data-ty]').forEach(function(x){x.onclick=function(){b.querySelectorAll('[data-ty]').forEach(function(y){y.classList.remove('on');});
 x.classList.add('on');ty.value=x.dataset.ty;er.style.display='none';};});
function look(){var v=cid.value.trim();if(!v){m.textContent='';return;}m.textContent='…';
 fetch('%s?cid='+encodeURIComponent(v),{credentials:'same-origin'}).then(function(r){return r.json();}).then(function(j){
  if(cid.value.trim()!==v)return;if(j.name){nm.value=j.name;m.textContent='✓ '+j.name;}else{m.textContent='यह clinic ID नहीं मिला — नाम लिखें';}})
 .catch(function(){m.textContent='अभी नहीं मिला — नाम लिखें';});}
cid.addEventListener('input',function(){clearTimeout(t0);t0=setTimeout(look,400);});cid.addEventListener('change',look);
if(f)f.addEventListener('submit',function(e){var w='';if(!nm.value.trim())w='केस का नाम लिखें (या clinic ID)';else if(!ty.value)w='केस का टाइप चुनें';
 if(w){e.preventDefault();e.stopImmediatePropagation();er.textContent=w;er.style.display='block';er.scrollIntoView({block:'center'});}},true);})();</script>"""


def _box(types, hint=""):
    return box_html(types, hint), BOX_JS % url_for("s1581_patient")


def _insert(html, anchor, piece, before=True):
    i = html.find(anchor)
    if i < 0:
        return None
    return html[:i] + piece + html[i:] if before else html[:i + len(anchor)] + piece + html[i + len(anchor):]


def _text(rv):
    if isinstance(rv, str):
        return rv, None
    if hasattr(rv, "get_data") and getattr(rv, "mimetype", "") == "text/html" and getattr(rv, "status_code", 200) == 200:
        return rv.get_data(as_text=True), rv
    return None, None


def _back(rv, resp, html):
    if resp is None:
        return html
    resp.set_data(html)
    return resp


USE_FORM = '<form method=post enctype=multipart/form-data id=mf>'
USE_NOTE = '<input type=text name=note placeholder="केस (मरीज़ का नाम)" style="width:100%;box-sizing:border-box;margin:6px 0">'
DTH_LINK = ('<a href="%s" style="display:block;background:#FFF1E0;color:#7A3A06;border-radius:12px;padding:10px 12px;font-size:14px;'
            'font-weight:600;text-decoration:none;margin:8px 0">स्टोर में नहीं है? → DTH फ़ार्मेसी से लिया</a>')
GIVE_NOTE = '<input type=text name=note placeholder="मरीज़ का नाम" style="width:100%;box-sizing:border-box;margin:6px 0" '


def _wrap_use(v):
    @functools.wraps(v)
    def w(*a, **kw):
        rv = v(*a, **kw)
        try:
            db = AR.get_db()
            if not for_me(db):
                return rv
            html, resp = _text(rv)
            if not html or USE_NOTE not in html or USE_FORM not in html:
                return rv
            bx, js = _box(TYPES)
            html = html.replace(USE_NOTE, DTH_LINK % url_for("s1581_dth"), 1)
            html = html.replace(USE_FORM, USE_FORM + bx, 1)
            html = html.replace("</body>", js + "</body>", 1) if "</body>" in html else html + js
            html = html.replace(">Save</button></form>", ">Save — स्टोर से घटेगा</button></form>", 1)
            return _back(rv, resp, html)
        except Exception as ex:                                      # noqa: BLE001
            print("S1581 use page: %s" % ex, file=sys.stderr)
            return rv
    w._s1581 = True
    return w


def _wrap_kit(v):
    @functools.wraps(v)
    def w(*a, **kw):
        rv = v(*a, **kw)
        try:
            db = AR.get_db()
            if not for_me(db):
                return rv
            html, resp = _text(rv)
            if not html:
                return rv
            i = html.find(GIVE_NOTE)
            if i < 0:
                return rv
            j = html.find(">", i + len(GIVE_NOTE))
            ready = "disabled" not in html[i + len(GIVE_NOTE):j]
            if not ready:
                return rv
            bx, js = _box(KIT_TYPES, "Kit सिर्फ़ Package और Sir के चुने Ayushman केस को।")
            html = html[:i] + bx + html[j + 1:]
            html = html.replace("</body>", js + "</body>", 1) if "</body>" in html else html + js
            return _back(rv, resp, html)
        except Exception as ex:                                      # noqa: BLE001
            print("S1581 kit page: %s" % ex, file=sys.stderr)
            return rv
    w._s1581 = True
    return w


def _wrap_home(v):
    @functools.wraps(v)
    def w(*a, **kw):
        rv = v(*a, **kw)
        try:
            db = AR.get_db()
            if not for_me(db):
                return rv
            html, resp = _text(rv)
            mark = '<a class=card style="display:block;text-decoration:none;color:inherit" href="%s">' % url_for("ots_kits")
            if not html or mark not in html:
                return rv
            n = len(open_rows(db))
            piece = ('<a class=card style="display:block;text-decoration:none;color:inherit;background:#FFF1E0" href="%s"><b>DTH फ़ार्मेसी से लिया →</b>'
                     '<div class=sm>%s</div></a>' % (url_for("s1581_dth"), ("%d वापस / हिसाब बाकी" % n) if n else "जो स्टोर में नहीं था"))
            if _role() in ("owner", "manager") and n:
                piece += '<p class=sm><a href="%s">DTH का हिसाब — खुले %d →</a></p>' % (url_for("s1581_admin"), n)
            return _back(rv, resp, html.replace(mark, piece + mark, 1))
        except Exception as ex:                                      # noqa: BLE001
            print("S1581 home: %s" % ex, file=sys.stderr)
            return rv
    w._s1581 = True
    return w


def _wrap_admin(v):
    @functools.wraps(v)
    def w(*a, **kw):
        rv = v(*a, **kw)
        try:
            if _role() != "owner":
                return rv
            db = AR.get_db()
            html, resp = _text(rv)
            mark = "<p style=\"margin-top:12px\"><b>Kits — one of each kept ready</b>"
            if not html or mark not in html:
                return rv
            o = open_rows(db)
            n = len(o)
            old = ""
            if o:
                try:
                    d = (OS._today() - datetime.datetime.strptime(o[0]["at"][:10], "%Y-%m-%d").date()).days
                    old = " · oldest %d day%s" % (d, "" if d == 1 else "s")
                except ValueError:
                    old = ""
            card = ('<div id=s1581card style="border:1px solid %s;background:%s;border-radius:10px;padding:10px 12px;margin:10px 0;font-size:14px">'
                    '<b>Taken from DTH pharmacy:</b> %d unsettled%s — <a href="%s">%s</a></div>'
                    % ("#e8c77a" if n else "#9cc5a6", "#fff4dc" if n else "#eaf3ec", n, old, url_for("s1581_admin"),
                       "settle them" if n else "cases and the record"))
            return _back(rv, resp, html.replace(mark, card + mark, 1))
        except Exception as ex:                                      # noqa: BLE001
            print("S1581 admin card: %s" % ex, file=sys.stderr)
            return rv
    w._s1581 = True
    return w


# ------------------------------------------------------------------ the DTH borrow page (staff, Devanagari) -- S6
DTH_TPL = """<div class=os>
<b style="font-size:17px">DTH फ़ार्मेसी से लिया</b>
<div class=note style="font-weight:400">जो हमारे स्टोर में नहीं था, DTH फ़ार्मेसी से लिया। बाद में वापस करेंगे या Sir के खाते में लिखा जाएगा।</div>
<form method=post id=mf>{{box|safe}}
<div id=lines></div>
<div class=card><input type=search id=addq placeholder="चीज़ का नाम लिखें" style="width:100%;box-sizing:border-box"><div id=addhits></div></div>
<input type=hidden name=lines id=lj>
<button class=big id=save style="background:#B4570A;color:#fff">Save — DTH का उधार</button></form>
<p class=sm><a href="{{url_for('ots_use')}}">← सामान लगा</a></p></div>
<script id=osdata type="application/json">{{data|safe}}</script>
<script>(function(){var D=JSON.parse(document.getElementById('osdata').textContent),L=[],box=document.getElementById('lines');
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
function draw(){box.innerHTML=L.map(function(r,i){return '<div class=card><div class=row style="justify-content:space-between"><span><b>'+esc(r.n)+'</b><div class=sm>हमारे स्टोर में '+(r.have==null?'—':r.have)+'</div></span><a href="#" data-x="'+i+'" class=sm>हटाएँ</a></div><div class=row style="margin-top:6px"><div class=step>'+
 '<button type=button class=tick data-m="'+i+'">\\u2212</button><b>'+r.q+'</b><button type=button class=tick data-p="'+i+'">+</button></div></div></div>';}).join('');
 box.querySelectorAll('[data-m]').forEach(function(b){b.onclick=function(){var r=L[+b.dataset.m];r.q=Math.max(1,r.q-1);draw();};});
 box.querySelectorAll('[data-p]').forEach(function(b){b.onclick=function(){L[+b.dataset.p].q++;draw();};});
 box.querySelectorAll('[data-x]').forEach(function(a){a.onclick=function(e){e.preventDefault();L.splice(+a.dataset.x,1);draw();};});
 document.getElementById('save').textContent=L.length?'Save — DTH का उधार ('+L.length+')':'Save — DTH का उधार';}
var aq=document.getElementById('addq'),ah=document.getElementById('addhits');
aq.addEventListener('input',function(){var t=aq.value.trim().toLowerCase();if(!t){ah.innerHTML='';return;}
 var r=D.all.filter(function(x){return x.n.toLowerCase().indexOf(t)>=0;}).slice(0,8);
 ah.innerHTML=r.map(function(x){return '<div class=it><span style="flex:1">'+esc(x.n)+'<div class=sm>हमारे स्टोर में '+(x.q==null?'?':x.q)+'</div></span><button type=button class=tick data-add="'+x.id+'">+</button></div>';}).join('')+
 '<div class=it><span style="flex:1">नया: <b>'+esc(aq.value.trim())+'</b></span><button type=button class=tick id=addnew>+</button></div>';
 ah.querySelectorAll('[data-add]').forEach(function(b){b.onclick=function(){var x=D.all.filter(function(y){return y.id==b.dataset.add;})[0];L.push({id:x.id,n:x.n,have:x.q,q:1});aq.value='';ah.innerHTML='';draw();};});
 var an=document.getElementById('addnew');if(an)an.onclick=function(){L.push({id:null,n:aq.value.trim(),have:null,q:1});aq.value='';ah.innerHTML='';draw();};});
document.getElementById('mf').addEventListener('submit',function(e){if(!L.length){e.preventDefault();return;}document.getElementById('lj').value=JSON.stringify(L.map(function(r){return {id:r.id,name:r.n,q:r.q};}));});
draw();})();</script>"""


def dth_view():
    db = AR.get_db()
    if not for_me(db):
        return AR.page(OS.OFF_TPL, flow=AR._flow("DTH फ़ार्मेसी से लिया", url_for("ots_home")))
    if request.method == "POST":
        try:
            c = read_case(request.form)
            if c is None:
                raise ValueError("केस का नाम लिखें (या clinic ID)")
            _kid, n = save_borrow(db, c, json.loads(request.form.get("lines") or "[]"), _who())
            db.commit()
            flash("%d चीज़ें DTH के उधार में दर्ज ✓" % n)
            return redirect(url_for("ots_home"))
        except (ValueError, TypeError) as e:
            db.rollback()
            flash(str(e))
    bx, js = _box(TYPES)
    body = OS.CSS + DTH_TPL + js
    return AR.page(body, box=bx, data=OS._js({"all": OS._lite(OS.all_items(db))}),
                   flow=AR._flow("DTH फ़ार्मेसी से लिया", url_for("ots_use")))


# ------------------------------------------------------------------ his and Shavez's page (English) -- Y4
ADMIN_TPL = """<style>.oc{font-family:system-ui,sans-serif;max-width:760px;color:#1C1B19}.oc .box{background:#fff;border-radius:12px;padding:10px 12px;margin:8px 0}
.oc .sm{font-size:13px;color:#4A4843}.oc input{padding:5px;font-size:14px}.oc button{padding:6px 10px;font-size:13px;font-weight:600;border-radius:8px;min-height:34px;cursor:pointer}
.oc .k{border:1px solid #1F7A4D;background:#fff;color:#17603C}.oc .a{border:1px solid #B4570A;background:#fff;color:#7A3A06}.oc details summary{cursor:pointer;font-weight:600}
.oc table{border-collapse:collapse;width:100%}.oc td,.oc th{text-align:left;padding:5px 6px;border-bottom:1px solid #E6E1D6;font-size:13px;vertical-align:top}</style>
<div class=oc><h2 style="margin:4px 0">Taken from DTH pharmacy — unsettled</h2>
<p class=sm>{{rows|length}} open{% if oldest is not none %} · oldest {{oldest}} day{{'s' if oldest != 1}}{% endif %}. Settle each one: given back in kind, or written to your DTH account.</p>
{% for r in rows %}<div class=box><div style="display:flex;justify-content:space-between;gap:8px"><b>{{r.item}} × {{r.qty}}</b><span class=sm>{{r.at[8:10]}}-{{r.at[5:7]}} {{r.at[11:16]}}</span></div>
<div class=sm>Case: {{r.case}} ({{r.ctype}}){% if r.cid %} · {{r.cid}}{% endif %} · taken by {{r.who or '—'}}</div>
<details style="margin-top:6px"><summary class=sm>Given back in kind</summary><form method=post action="{{url_for('s1581_settle', bid=r.id)}}" style="margin-top:6px">
<input type=hidden name=how value=kind>What went back <input name=what value="{{r.item}} × {{r.qty}}" style="width:170px"> on <input name=on value="{{today}}" style="width:100px"> <button class=k>Save</button></form></details>
<details style="margin-top:4px"><summary class=sm>Written to my DTH account</summary><form method=post action="{{url_for('s1581_settle', bid=r.id)}}" style="margin-top:6px">
<input type=hidden name=how value=acct>Amount ₹ <input name=amount placeholder="as DTH wrote it" style="width:110px" inputmode=decimal> · settled on <input name=on placeholder="when paid" style="width:100px"> <button class=a>Save</button></form></details>
</div>{% else %}<div class=box>Nothing open.</div>{% endfor %}
<details class=box><summary>Settled (last 30 days) — {{done|length}}</summary>{% for d in done %}<div class=sm style="margin-top:4px">{{d.item}} × {{d.qty}} ({{d.case}}) —
{% if d.state == 'kind' %}given back in kind{% if d.what %}: {{d.what}}{% endif %} {{d.on[8:10] if d.on}}-{{d.on[5:7] if d.on}}{% else %}written to your account ₹ {{d.amount}}{% if d.paid_on %}, paid {{d.paid_on[8:10]}}-{{d.paid_on[5:7]}}{% else %}, not paid yet{% endif %}{% endif %} · {{d.by}}</div>{% else %}<div class=sm>None.</div>{% endfor %}</details>
<details class=box><summary>Cases (last 30 days) — {{cases|length}}</summary><table><thead><tr><th>When</th><th>Case</th><th>Type</th><th>What</th><th>By</th></tr></thead><tbody>
{% for c in cases %}<tr><td>{{c.at[8:10]}}-{{c.at[5:7]}} {{c.at[11:16]}}</td><td>{{c.name}}{% if c.cid %}<div class=sm>{{c.cid}}</div>{% endif %}</td><td>{{c.ctype}}</td><td>{{c.what}}</td><td>{{c.who or '—'}}</td></tr>
{% else %}<tr><td colspan=5>None yet.</td></tr>{% endfor %}</tbody></table></details>
{% if owner %}<p class=sm>The staff screens (a case on every 'used', the DTH borrow, a kit to a case): <b>{{'ON' if on else 'OFF'}}</b> — the Switches card, “OT cases and the DTH borrow”.</p>{% endif %}
</div>"""


def _mgr_gate():
    r = _role()
    if r == "owner":
        return
    if r == "manager" and case_on(AR.get_db()):
        return
    abort(403)


def admin_view():
    _mgr_gate()
    db = AR.get_db()
    rows = open_rows(db)
    oldest = None
    if rows:
        try:
            oldest = (OS._today() - datetime.datetime.strptime(rows[0]["at"][:10], "%Y-%m-%d").date()).days
        except ValueError:
            oldest = None
    back = url_for("ots_admin") if _role() == "owner" else url_for("ots_home")
    return AR.page(ADMIN_TPL, rows=rows, oldest=oldest, done=settled_rows(db), cases=recent_cases(db), today=OS._today().strftime("%d-%m-%Y"),
                   owner=_role() == "owner", on=case_on(db), flow=AR._flow("DTH pharmacy — unsettled", back))


def settle_post(bid):
    _mgr_gate()
    db = AR.get_db()
    try:
        settle(db, bid, request.form.get("how"), request.form, _who())
        db.commit()
        flash("Settled ✓")
    except ValueError as e:
        db.rollback()
        flash(str(e))
    return redirect(url_for("s1581_admin"))


def patient_api():
    cid = request.args.get("cid") or ""
    return jsonify(ok=True, name=patient_name(cid))


def api_open():
    return jsonify(ok=True, version=VERSION, open=len(open_rows(AR.get_db())))


def init(ar):
    global AR, OS, MOUNTED
    if MOUNTED:
        return VERSION
    AR = ar
    OS = sys.modules.get("ot_store")
    if OS is None or not getattr(OS, "MOUNTED", False):
        raise RuntimeError("ot_store is not mounted")
    db = sqlite3.connect(ar.DB_PATH)
    try:
        ensure(db)
    finally:
        db.close()
    if "save_out" not in _ORIG:
        _ORIG["save_out"] = OS.save_out
        _ORIG["give_kit"] = OS.give_kit
        OS.save_out = _save_out
        OS.give_kit = _give_kit
    app = ar.app
    gate = OS._gate()
    app.add_url_rule("/ot/store/dth", "s1581_dth", gate(dth_view), methods=["GET", "POST"])
    app.add_url_rule("/ot/store/api/patient", "s1581_patient", gate(patient_api))
    app.add_url_rule("/ot/store/api/dth_open", "s1581_open", gate(api_open))
    app.add_url_rule("/ot/store/admin/dth", "s1581_admin", gate(admin_view))
    app.add_url_rule("/ot/store/admin/dth/<int:bid>", "s1581_settle", gate(settle_post), methods=["POST"])
    vf = app.view_functions
    for ep, wrap in (("ots_use", _wrap_use), ("ots_kit", _wrap_kit), ("ots_home", _wrap_home), ("ots_admin", _wrap_admin)):
        if ep in vf and not getattr(vf[ep], "_s1581", False):
            vf[ep] = wrap(vf[ep])
    try:
        sw = sys.modules.get("switches")
        if sw is not None and hasattr(sw, "register"):
            sw.register("ots.case", "OT cases and the DTH borrow", "Stock & procedure room",
                        "The team's OT store screens ask the case (clinic ID, name, TPA / Paying / Package / Ayushman) on every 'used' "
                        "and every kit given, and record what is taken from the DTH pharmacy. You have them always.", "off")
    except Exception as _ex:                                         # noqa: BLE001
        print("S1581 switch: %s" % _ex, file=sys.stderr)
    MOUNTED = True
    return VERSION
