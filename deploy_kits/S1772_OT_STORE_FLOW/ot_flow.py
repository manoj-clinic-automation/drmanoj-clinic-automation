#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ot_flow.py -- S1772_OT_STORE_FLOW (the Scan App chat, session 826, 31-Dec-2026). NEW file, this project's.

HIS WORDS 15:36 IST 31-Dec: 'Check the OT store. I think it requires some working because things are not very clear, flow is not good';
the mock-up of six screens (https://claude.ai/artifact/6W6hizrZAT68ESkW4cgB8c) FINAL at his 15:46 -- it is the specification (D1784):
  1 the first screen   a search that says where a thing is; four places to open; what happened: used / came / kits
  2 a place            the almirah drawn as it stands (3 shelves x left / middle / right), the tapped shelf's list, 'all correct here'
  3 one thing          how many now, its expiry (or split by expiry), where it is kept, Save
  4 used in a case     the patient's name, the kits opened, whatever else -- each line 'our store' or 'taken from DTH pharmacy', one Save
  5 stock came         the paper's photo, which thing, how many, expiry, where kept (the last place already chosen), the next line, Save
  6 his page (English) To order / Expiry / Not counted / No place yet; all items, recent changes, the staff screen
WHO SEES IT: the owner always; the team while the switch ots.flow is ON (the Switches card). With it OFF their pages are as before.
THE WAY BACK: every old page stands behind the same address with ?old=1 (his full page: ?all=1).
It is laid OVER ot_store / ot_count / ot_cases and writes through their own functions (save_one, save_in, save_out, give_kit,
save_borrow), so the counts, the change log, the parent's counts door and the library links stay one thing. Its own tables: otf_shelf
(a shelf said to be all correct: who, when) and otf_once (a Save that arrives twice is written once). A case written here carries the
patient's name only, no clinic ID and no type (his FINAL asks neither): ctype is stored as a dash.
"""
import datetime
import functools
import json
import re
import sqlite3
import sys

from flask import abort, g, jsonify, make_response, redirect, render_template_string, request, url_for

VERSION = "S1772"
AR = None
OS = None
OC = None
CS = None
MOUNTED = False
NO_TYPE = "—"
FIXED_P = {"sbox": "", "box": "B"}
SEC_OF_P = {"sbox": "sut", "box": "box"}
_SIDE = {"L": "बायाँ", "M": "बीच", "R": "दायाँ"}
_SHELF_N = {"T": 1, "M": 2, "L": 3}
PLACE_HI = {"main": "लोहे वाली अलमारी", "rack": "OT वाली अलमारी", "sbox": "टाँके का बॉक्स", "box": "Injection बॉक्स"}

DDL = """
CREATE TABLE IF NOT EXISTS otf_shelf(place TEXT NOT NULL, cell TEXT NOT NULL, at TEXT NOT NULL, who TEXT, n INTEGER, PRIMARY KEY(place, cell));
CREATE TABLE IF NOT EXISTS otf_once(token TEXT PRIMARY KEY, at TEXT NOT NULL, answer TEXT);
"""


# ------------------------------------------------------------------ small things
def flow_on(db):
    return str(OS._setting(db, "ots.flow", "off")).strip().lower() in ("on", "1", "yes", "true")


def for_me(db):
    return OS._role() == "owner" or flow_on(db)


def words(p, c):
    """'लोहे वाली अलमारी · शेल्फ 2 · बीच' -- the almirah's shelf as one stands before it."""
    if not p:
        return "जगह दर्ज नहीं"
    a = PLACE_HI.get(p) or OS.place_name(p) or p
    n, s = OS.shelf_parts(p, c)
    if not n:
        return a
    return "%s · शेल्फ %d%s" % (a, n, (" · " + _SIDE[s]) if s else "")


def lite(it):
    return {"id": it["id"], "n": it["name"], "q": it["qty"], "p": it["place"] or "", "c": it["cell"] or "", "w": words(it["place"], it["cell"]),
            "e": OC._exp_hi(it["expiry"]), "x": 1 if it["exp"] == "expired" and it["qty"] != 0 else 0}


def cell_of(it):
    """The key of the drawing a line stands in: 'M-M', 'B', '' ... or '~' (in this almirah, its shelf not said)."""
    p, c = it["place"], it["cell"] or ""
    if p in FIXED_P:
        return FIXED_P[p]
    return c if c in OS.GRID else "~"


def shelf_done(db):
    """{(place, cell)} said to be all correct within the count period."""
    days = OS.count_days(db)
    out = set()
    for p, c, at in db.execute("SELECT place, cell, at FROM otf_shelf"):
        try:
            if (OS._today() - datetime.date.fromisoformat((at or "")[:10])).days < days:
                out.add((p, c))
        except ValueError:
            continue
    return out


def good_place(p, c):
    return (p in ("main", "rack") and c in OS.GRID) or (p in FIXED_P and c == FIXED_P[p])


def split_place(v):
    p, _s, c = str(v or "").partition(":")
    return p, c


def once(db, token):
    """The answer already given to this Save, or None. The token is made by the page, one per entry."""
    t = re.sub(r"[^A-Za-z0-9]", "", str(token or ""))[:40]
    if len(t) < 8:
        return None, None
    r = db.execute("SELECT answer FROM otf_once WHERE token=?", (t,)).fetchone()
    return t, (json.loads(r[0]) if r and r[0] else None)


def remember(db, t, answer):
    if t:
        db.execute("DELETE FROM otf_once WHERE at<?", ((OS._today() - datetime.timedelta(days=30)).strftime("%Y-%m-%d"),))
        db.execute("INSERT INTO otf_once(token, at, answer) VALUES(?,?,?)", (t, OS._now(), json.dumps(answer, ensure_ascii=False)))


# ------------------------------------------------------------------ writing (through the store's own functions)
def write_thing(db, body, who):
    """Screen 3's Save: the count now, the expiry (or the split), the place."""
    if not isinstance(body, dict):
        raise ValueError("कुछ नहीं मिला")
    iid = OS._int(body.get("id"), 1, 10 ** 9)
    cur = db.execute("SELECT place, cell, qty, cat FROM ots_item WHERE id=? AND active=1", (iid,)).fetchone() if iid else None
    if iid and not cur:
        raise ValueError("यह चीज़ नहीं मिली")
    b = {}
    shelf = str(body.get("shelf") or "")
    p, c = split_place(shelf)
    moved = bool(shelf) and (cur is None or (p, c) != (cur[0] or "", cur[1] or ""))
    if moved and not good_place(p, c):
        raise ValueError("यह जगह नहीं है")
    if iid:
        b["id"] = iid
    else:
        b["name"] = body.get("name")
        b["sec"] = SEC_OF_P.get(p, "ot")
    # the place is always said, so a suture he keeps elsewhere is not sent back to its box by a count
    say = shelf if (shelf and OC._shelf_ok(p, c)) else None
    if isinstance(body.get("lots"), list):
        out = OC.save_one(db, dict(b, lots=body["lots"]), who)
        if say is not None:
            out = OC.save_one(db, {"id": out["id"], "shelf": say}, who)
        return out
    q = body.get("q")
    if q not in (None, ""):
        n = OS._int(q, 0, 99999)
        if n is None or not re.fullmatch(r"\d{1,5}", str(q).strip()):
            raise ValueError("गिनती सिर्फ़ अंक में")
        b["q"] = n
    if "exp" in body:
        b["exp"] = "" if b.get("q") == 0 else str(body.get("exp") or "").strip()
    if say is not None:
        b["shelf"] = say
    out = OC.save_one(db, b, who)
    if "exp" in body and not b.get("exp") and b.get("q") != 0 and out.get("e"):        # the box was emptied: no expiry any more
        now = OS._now()
        db.execute("UPDATE ots_item SET expiry=NULL, updated_at=?, updated_by=? WHERE id=?", (now, who, out["id"]))
        OC._sync_single(db, out["id"], who, now, True)
        out = OC._answer(db, out["id"])
    return out


def write_ok(db, p, c, who):
    """'इस जगह सब सही है': every counted line of the shelf is counted again as it stands. No change, so no row in the change log."""
    if not good_place(p, c):
        raise ValueError("यह जगह नहीं है")
    its = [it for it in OS.all_items(db) if it["place"] == p and cell_of(it) == c]
    now = OS._now()
    n = 0
    for it in its:
        if it["qty"] is None or (it["cat"] or "") == OC.IMPLANT:
            continue
        db.execute("UPDATE ots_item SET counted_at=?, updated_at=?, updated_by=? WHERE id=?", (now, now, who, it["id"]))
        n += 1
    db.execute("INSERT OR REPLACE INTO otf_shelf(place, cell, at, who, n) VALUES(?,?,?,?,?)", (p, c, now, who, n))
    return {"ok": True, "n": n, "left": sum(1 for it in its if it["qty"] is None)}


def write_used(db, body, who):
    """Screen 4's Save, whole or not at all: the kits given, the store's lines taken off, the DTH lines written as borrowed."""
    if not isinstance(body, dict):
        raise ValueError("कुछ नहीं मिला")
    name = re.sub(r"\s+", " ", str(body.get("name") or "")).strip()[:80]
    if not name:
        raise ValueError("मरीज़ का नाम लिखें")
    case = (None, name, NO_TYPE)
    kids = []
    for k in body.get("kits") or []:
        k = OS._int(k, 1, 10 ** 9)
        if k and k not in kids:
            kids.append(k)
    store, dth = [], []
    for ln in body.get("lines") or []:
        if not isinstance(ln, dict):
            continue
        q = OS._int(ln.get("q"), 1, 999)
        iid = OS._int(ln.get("id"), 1, 10 ** 9)
        if not q:
            continue
        if ln.get("dth") or not iid:
            dth.append({"id": iid, "name": ln.get("name"), "q": q})
        else:
            store.append((iid, q))
    if not kids and not store and not dth:
        raise ValueError("Kit चुनें या कोई चीज़ जोड़ें")
    for k in kids:
        cid = CS.new_case(db, case, "kit", who, kit_id=k)
        OS.give_kit(db, k, who, "केस #%d: %s" % (cid, name))
    if store:
        cid = CS.new_case(db, case, "used", who, lines_n=len(store))
        ref = "केस #%d: %s" % (cid, name)
        known = []
        for iid, q in store:
            r = OS._item(db, iid)
            if not r:
                raise ValueError("एक चीज़ अब लिस्ट में नहीं है")
            if r[1] is None:                                         # never counted: the use is written, the count stays unknown (not 0)
                db.execute("INSERT INTO ots_move(item_id, at, who, kind, delta, qty_after, ref) VALUES(?,?,?,?,?,?,?)",
                           (iid, OS._now(), who, "out", -q, None, ref))
            else:
                known.append({"id": iid, "q": q})
        if known:
            OS.save_out(db, known, who, ref)
    if dth:
        CS.save_borrow(db, case, dth, who)
    return {"ok": True, "kits": len(kids), "store": len(store), "dth": len(dth)}


def _lots_before(db, iid, q, ex):
    """The line's split before stock came, when it is known: its own split while it adds up, else its one count and expiry."""
    if not q:
        return []
    lots = OC.all_lots(db).get(iid) or []
    if lots and sum(n for n, _e in lots) == q:
        return list(lots)
    return [(q, ex)]


def write_came(db, lines, who, photo=None):
    """Screen 5's Save: every line of the paper -- the count up, the expiry kept apart when it differs, the place."""
    if not isinstance(lines, list) or not lines:
        raise ValueError("कौन सी चीज़ आई, लिखें")
    todo = []
    for ln in lines:
        if not isinstance(ln, dict):
            continue
        iid = OS._int(ln.get("id"), 1, 10 ** 9)
        name = re.sub(r"\s+", " ", str(ln.get("name") or "")).strip()[:120]
        q = OS._int(ln.get("q"), 0, 99999) if re.fullmatch(r"\d{1,5}", str(ln.get("q") or "").strip()) else None
        if not iid and not name:
            raise ValueError("कौन सी चीज़ आई, लिखें")
        if not q:
            raise ValueError("कितनी आईं, लिखें")
        raw = str(ln.get("exp") or "").strip()
        ex = OS._month(raw)
        if raw and ex is None:
            raise ValueError("एक्सपायरी ऐसे लिखें: 03/27")
        p, c = split_place(ln.get("shelf"))
        if p and not good_place(p, c):
            p = c = ""
        if not iid:
            iid = OS._new_item(db, name, who)
            cat = OC.SEC_CAT.get(SEC_OF_P.get(p, "ot"))
            db.execute("UPDATE ots_item SET cat=? WHERE id=? AND cat=? AND qty IS NULL AND place IS NULL", (cat, iid, OC.NEW_CAT))
        r = OS._item(db, iid)
        if not r:
            raise ValueError("यह चीज़ नहीं मिली")
        todo.append((iid, q, ex, p, c))
    if not todo:
        raise ValueError("कौन सी चीज़ आई, लिखें")
    before = {}
    for iid, _q, _ex, _p, _c in todo:
        r = OS._item(db, iid)
        before[iid] = [r[1], _lots_before(db, iid, r[1], r[2])]
    rid, n = OS.save_in(db, [{"id": i, "q": q, "exp": OC._exp_hi(ex)} for i, q, ex, _p, _c in todo], who, photo)
    now = OS._now()
    for iid, q, ex, p, c in todo:
        before[iid][1].append((q, ex))
        if p:
            db.execute("UPDATE ots_item SET place=?, cell=?, updated_at=?, updated_by=? WHERE id=?", (p, c or None, now, who, iid))
    for iid, (_old, lots) in before.items():
        sums = {}
        for q, ex in lots:
            sums[ex] = sums.get(ex, 0) + q
        dated = sorted(e for e in sums if e)
        db.execute("UPDATE ots_item SET expiry=? WHERE id=?", (dated[0] if dated else None, iid))
        OC._write_lots(db, iid, [(q, e) for e, q in sums.items()], who, now)
    return {"ok": True, "n": n, "paper": rid}


# ------------------------------------------------------------------ the pages: one look
HEAD = """<!doctype html><html lang="{{lang or 'hi'}}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{title}}</title><style>
html,body{margin:0;background:#EEF2F6}body{color:#17212B;font-family:{% if lang == 'en' %}'Noto Sans',system-ui,-apple-system,'Segoe UI',sans-serif{% else %}'Noto Sans Devanagari',system-ui,sans-serif{% endif %};font-size:16px}
*{box-sizing:border-box}[hidden]{display:none!important}
a{color:#1D4E89}button,input{font-family:inherit;color:inherit}button{cursor:pointer;margin:0}
.pg{max-width:430px;margin:0 auto;min-height:100vh;min-height:100dvh;padding:16px 16px 20px;display:flex;flex-direction:column;gap:14px}
.pg.fit{height:100vh;height:100dvh;gap:12px}
.top{display:flex;align-items:center;justify-content:space-between;gap:12px}.top h1{margin:0;font-size:22px;line-height:1.35;overflow-wrap:anywhere}
.top a{min-height:44px;display:flex;align-items:center;font-size:16px;font-weight:600;white-space:nowrap}
h2{margin:4px 0 0;font-size:17px;line-height:1.4}.mut{font-size:14px;color:#44525F;line-height:1.45}.red{color:#9A2A12}
.in{width:100%;height:50px;border:1px solid #8C9AA8;border-radius:10px;padding:0 14px;font-size:17px;background:#fff}
.in::placeholder,#x::placeholder{font-size:16px;color:#6B7A88;font-weight:400}
.in:focus,button:focus-visible,a:focus-visible{outline:3px solid #7FA9DB;outline-offset:1px}
.box{background:#fff;border-radius:12px;padding:14px;display:flex;flex-direction:column;gap:10px}
.g2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.alm{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:5px;background:#7B8794;padding:6px;border-radius:8px}
.alm button{min-height:46px;border:0;border-radius:4px;font-size:14px;line-height:1.35;background:#fff;color:#17212B;padding:4px 2px}
.alm button[aria-pressed=true]{background:#1D4E89;color:#fff}
.ch{min-height:48px;border:2px solid #1D4E89;border-radius:10px;font-size:15px;font-weight:600;background:#fff;color:#1D4E89;padding:4px 8px}
.ch[aria-pressed=true]{background:#1D4E89;color:#fff}.ch:disabled{border-color:#8C9AA8;color:#44525F;cursor:default}
.save{min-height:58px;border:0;border-radius:12px;background:#1F6E48;color:#fff;font-size:20px;font-weight:700;width:100%;flex:none}.save:disabled{background:#8FA89A}
.foot{position:sticky;bottom:0;background:#EEF2F6;padding:8px 0;margin:0;display:flex;flex-direction:column;gap:10px}
.pm{width:44px;height:44px;flex:none;border:2px solid #1D4E89;border-radius:10px;background:#fff;color:#1D4E89;font-size:20px;font-weight:700;padding:0;line-height:1}
.ln{border:0;background:none;color:#1D4E89;font-size:15px;font-weight:600;min-height:44px;padding:0;text-align:left;align-self:flex-start}
.hits{background:#fff;border-radius:12px;overflow:hidden}.hit{display:flex;align-items:center;gap:10px;width:100%;min-height:54px;padding:8px 14px;border:0;border-bottom:1px solid #DDE3E9;background:#fff;color:#17212B;text-decoration:none;text-align:left;font-size:16px}
.hit:last-child{border-bottom:0}.hit span{flex:1;line-height:1.35;overflow-wrap:anywhere}.hit small{display:block;font-size:14px;color:#44525F}.hit b{font-size:19px}
.err{background:#FBE9E5;color:#9A2A12;border-radius:10px;padding:10px 14px;font-weight:600}.done{background:#DDF0E5;color:#155537;border-radius:10px;padding:10px 14px;font-weight:600}
.sp{flex:1}.dk[aria-pressed=false],#pk .ch[aria-pressed=false]{color:#17212B}
@media (max-height:740px){.pg{padding-top:10px;gap:11px}.pg.fit{gap:9px}.pg.fit .hint{display:none}.pg.fit .alm button{min-height:46px!important}.pg.fit #list{flex-basis:110px!important}.pg.fit .save{min-height:50px!important}.tile{min-height:78px!important;padding:11px 14px!important}.act{min-height:54px!important}
.pg:not(.fit)>.save{position:sticky;bottom:8px;box-shadow:0 0 0 8px #EEF2F6}.foot.two{flex-direction:row}.foot.two>*{flex:1 1 0!important;min-height:54px!important;font-size:16px!important}}
</style></head><body><div class="pg{{' fit' if fit}}">{% for m in get_flashed_messages() %}<div class=done role=status>{{m|replace('किट', 'Kit')}}</div>{% endfor %}"""
FOOT = """</div></body></html>"""
JS = """<script>
var D=JSON.parse(document.getElementById('d').textContent);
function $(i){return document.getElementById(i);}
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return '&#'+c.charCodeAt(0)+';';});}
function dig(v,n){return String(v).replace(/[^0-9]/g,'').slice(0,n);}
function mon(v){v=dig(v,4);if(v.length===1&&+v>1)v='0'+v;return v.length>2?v.slice(0,2)+'/'+v.slice(2):v;}
function monok(v){return v===''||/^(0[1-9]|1[0-2])\\/[0-9][0-9]$/.test(v);}
function find(t,n){t=t.trim().toLowerCase();if(!t)return [];var a=[],b=[];D.all.forEach(function(x){var i=x.n.toLowerCase().indexOf(t);if(i===0)a.push(x);else if(i>0)b.push(x);});return a.concat(b).slice(0,n||8);}
function tell(s){try{sessionStorage.setItem('otf',s);}catch(e){}}
function err(s){var e=$('err');e.textContent=s||'';e.hidden=!s;if(s&&e.scrollIntoView)e.scrollIntoView({block:'nearest'});}
function tok(){var s='';while(s.length<20)s+=Math.random().toString(36).slice(2);return s.slice(0,20);}
document.addEventListener('focusin',function(e){var t=e.target;if(t&&t.getAttribute&&t.getAttribute('inputmode')==='numeric'&&!t.readOnly)setTimeout(function(){try{t.select();}catch(x){}},0);});
document.addEventListener('input',function(){if($('err'))err('');});document.addEventListener('click',function(e){if($('err')&&e.target.closest&&e.target.closest('button')&&e.target.id!=='save'&&e.target.id!=='next')err('');},true);
var busy=false;
function send(url,body,btn,then){if(busy)return;busy=true;err('');var t=btn.textContent;btn.disabled=true;btn.textContent='Save हो रहा है…';
 var o={method:'POST',credentials:'same-origin'};if(body instanceof FormData)o.body=body;else{o.headers={'Content-Type':'application/json'};o.body=JSON.stringify(body);}
 function back(m){busy=false;btn.disabled=false;btn.textContent=t;err(m);}
 fetch(url,o).then(function(r){return r.json().catch(function(){return {ok:false,error:r.redirected?'दोबारा login करें':'Save नहीं हुआ, फिर से दबाएँ'};});})
 .then(function(j){if(!j.ok){back(j.error||'Save नहीं हुआ, फिर से दबाएँ');return;}busy=false;btn.disabled=false;btn.textContent=t;then(j);})
 .catch(function(){back('internet नहीं चल रहा। जो लिखा है वह यहीं है, फिर से Save दबाएँ।');});}
(function(){var s=null;try{s=sessionStorage.getItem('otf');if(s)sessionStorage.removeItem('otf');}catch(e){}var m=$('said');if(s&&m){m.textContent=s;m.hidden=false;setTimeout(function(){m.hidden=true;},5000);}})();
</script>"""


def show(tpl, data=None, code=None, **ctx):
    ctx.setdefault("lang", "hi")
    d = '<script id=d type="application/json">%s</script>' % OS._js(data or {})
    html = render_template_string(HEAD + tpl, **ctx) + d + JS + (("<script>%s</script>" % code) if code else "") + FOOT
    r = make_response(html)
    r.headers["Cache-Control"] = "no-store"
    return r


# ------------------------------------------------------------------ 1 the first screen
HOME = """<div class=top><h1 style="font-size:24px">OT स्टोर</h1><a href="{{back}}">वापस</a></div>
<div class=done id=said role=status hidden></div>
<label class=mut style="display:flex;flex-direction:column;gap:4px">चीज़ का नाम लिखें, जगह दिख जाएगी
<input class=in type=search id=q placeholder="जैसे: Vicryl" autocomplete=off></label>
<div class=hits id=hits hidden></div>
<div id=rest style="display:flex;flex-direction:column;gap:14px">
<h2>कौन सी जगह खोलनी है?</h2>
<div class=g2 style="gap:10px">
{% for p in places %}<a class=tile href="{{p.u}}" style="display:flex;flex-direction:column;justify-content:space-between;padding:14px;border-radius:12px;text-decoration:none;{% if p.big %}min-height:112px;background:#1D4E89;color:#fff{% else %}min-height:88px;background:#fff;color:#17212B;border:2px solid #1D4E89{% endif %}"><b style="font-size:{{18 if p.big else 17}}px;line-height:1.35">{{p.n}}</b><span style="font-size:14px{% if not p.big %};color:{{'#9A2A12' if p.bad else '#44525F'}}{% endif %}">{{p.s}}</span></a>
{% endfor %}</div>
<h2>या, क्या हुआ?</h2>
<div style="display:flex;flex-direction:column;gap:10px">
<a class=act href="{{url_for('ots_use')}}" style="display:flex;align-items:center;justify-content:space-between;min-height:64px;padding:10px 16px;border-radius:12px;background:#1F6E48;color:#fff;text-decoration:none"><b style="font-size:19px">सामान लगा</b><span style="font-size:14px">केस में इस्तेमाल</span></a>
<a class=act href="{{url_for('ots_in')}}" style="display:flex;align-items:center;justify-content:space-between;min-height:64px;padding:10px 16px;border-radius:12px;background:#1F6E48;color:#fff;text-decoration:none"><b style="font-size:19px">सामान आया</b><span style="font-size:14px">नया माल</span></a>
<a class=act href="{{url_for('ots_kits')}}" style="display:flex;align-items:center;justify-content:space-between;gap:10px;min-height:56px;padding:10px 16px;border-radius:12px;background:#fff;color:#17212B;text-decoration:none"><b style="font-size:17px">Kit</b><span style="font-size:14px;text-align:right;color:{{'#9A2A12' if kitbad else '#1F6E48'}}">{{kits}}</span></a>
{% if dth %}<a href="{{dth.u}}" class=mut style="min-height:44px;display:flex;align-items:center">DTH फ़ार्मेसी का हिसाब: {{dth.n}} बाकी</a>{% endif %}
</div></div>"""
HOME_JS = """(function(){var q=$('q'),h=$('hits'),r=$('rest');q.addEventListener('input',function(){var t=q.value.trim();h.hidden=!t;r.hidden=!!t;if(!t)return;
 var a=find(t,30);h.innerHTML=a.length?a.map(function(x){return '<a class=hit href="'+esc(D.item.replace('/0','/'+x.id))+'?h=1"><span>'+esc(x.n)+'<small>'+esc(x.w)+'</small></span><b class="'+(x.q===0||x.x?'red':'')+'">'+(x.q==null?'?':x.q)+'</b></a>';}).join('')
 :'<div class=hit><span>इस नाम की चीज़ नहीं मिली</span></div>';});q.value='';})();"""


def home_view():
    db = AR.get_db()
    its = OS.all_items(db)
    n = {}
    for it in its:
        if it["place"] in PLACE_HI and cell_of(it) != "~":
            n[it["place"]] = n.get(it["place"], 0) + 1
    nil = sum(1 for it in its if it["place"] == "box" and not it["qty"])
    first = "अभी ख़ाली: पहली बार भरें"
    places = []
    for p in ("main", "rack", "sbox", "box"):
        k = n.get(p, 0)
        s = first if not k else "%d चीज़ें" % k
        if p == "box" and k and nil:
            s = "%d में से %d ख़ाली" % (k, nil)
        places.append({"n": PLACE_HI[p], "s": s, "u": url_for("otf_place", p=p), "big": p in ("main", "rack"), "bad": p == "box" and bool(k and nil)})
    ks = OS.kits(db)
    todo = [k["name"] for k in ks if k["todo"]]
    kw = ("%s बनानी है" % ", ".join(todo)) if todo else ("चारों तैयार" if len(ks) == 4 else "सब तैयार")
    dth = None
    if OS._role() in ("owner", "manager"):
        o = len(CS.open_rows(db))
        if o:
            dth = {"n": o, "u": url_for("s1581_admin")}
    return show(HOME, {"all": [lite(it) for it in its], "item": url_for("otf_thing", iid=0)}, HOME_JS, title="OT स्टोर", places=places, kits=kw,
                kitbad=bool(todo), dth=dth, back=AR._site(AR.S440_HUB_PATH))


# ------------------------------------------------------------------ 2 a place
PLACE = """<div class=top><h1>{{title}}</h1><a href="{{url_for('ots_home')}}">वापस</a></div>
<div class=done id=said role=status hidden></div>
{% if grid %}<div class="mut hint">अलमारी जैसी दिखती है, वैसी ही। शेल्फ पर टैप करें।</div>
<div class=alm id=alm role=group aria-label="{{title}}" style="flex:none"></div>{% endif %}
<div style="display:flex;align-items:baseline;justify-content:space-between;flex:none"><h2 style="margin:0" id=tt></h2><span style="font-size:13px;color:#44525F">गिनती · expiry</span></div>
<div id=list style="flex:1 0 170px;overflow-y:auto;background:#fff;border-radius:12px"></div>
<div id=addp hidden style="display:flex;flex-direction:column;gap:8px;min-height:0;flex:1 1 60%">
<input class=in type=search id=aq placeholder="कौन सी चीज़? नाम लिखें" autocomplete=off style="flex:none"><div class=hits id=ah style="overflow-y:auto"></div></div>
<div class=err id=err role=alert hidden></div>
<button type=button id=add style="min-height:48px;border:2px dashed #1D4E89;border-radius:12px;background:none;color:#1D4E89;font-size:16px;font-weight:600;flex:none">+ यहाँ और चीज़ रखी है</button>
<button type=button class=save id=ok style="min-height:56px;font-size:19px"></button>"""
PLACE_JS = """(function(){var at=D.at,ok=D.ok,left={},open=false;
function name(c){if(c==='~')return 'शेल्फ दर्ज नहीं';var g=D.cells.filter(function(x){return x[0]===c;})[0];return g?g[1]+' · '+g[2]:'सारी चीज़ें';}
function rows(c){return D.rows.filter(function(r){return r.k===c;});}
function draw(){var A=$('alm');if(A){A.innerHTML=D.cells.map(function(g){return '<button type=button data-c="'+g[0]+'" aria-pressed="'+(g[0]===at)+'" aria-label="'+esc(g[1]+' '+g[2]+', '+rows(g[0]).length+' चीज़ें')+'" style="min-height:58px"><b>'+g[2]+(ok[g[0]]?' ✓':'')+'</b><br>'+rows(g[0]).length+' चीज़ें</button>';}).join('')+
  (rows('~').length?'<button type=button data-c="~" aria-pressed="'+(at==='~')+'" style="grid-column:1/-1">शेल्फ दर्ज नहीं · '+rows('~').length+' चीज़ें</button>':'');
  A.querySelectorAll('button').forEach(function(b){b.onclick=function(){at=b.dataset.c;try{history.replaceState(null,'',D.here+'&c='+encodeURIComponent(at));}catch(e){}shut();draw();$('list').scrollTop=0;};});}
 $('tt').textContent=name(at);var rs=rows(at);
 $('list').innerHTML=rs.length?rs.map(function(r){var c=r.q===0||r.x?' red':'';return '<a class=hit style="min-height:50px;padding:6px 14px" href="'+esc(D.item.replace('/0','/'+r.id))+'"><span>'+esc(r.n)+'</span><b class="'+c+'">'+(r.q==null?'?':r.q)+'</b><i class="'+c+'" style="width:48px;text-align:right;font-size:14px;font-style:normal">'+esc(r.e)+'</i></a>';}).join('')
  :'<div class=mut style="padding:16px 14px">यहाँ अभी कुछ दर्ज नहीं। जो रखा है, नीचे से जोड़ें।</div>';
 var o=$('ok');o.textContent=ok[at]?('गिनती दर्ज ✓'+(left[at]?' · '+left[at]+' की गिनती लिखें':'')):'इस जगह सब सही है';o.hidden=open||at==='~';$('add').hidden=at==='~';}
$('ok').onclick=function(){var c=at;if(ok[c])return;send(D.okurl,{p:D.p,c:c},$('ok'),function(j){ok[c]=1;left[c]=j.left;draw();});};
function shut(){open=false;$('addp').hidden=true;$('list').hidden=false;$('add').textContent='+ यहाँ और चीज़ रखी है';}
function hits(){var t=$('aq').value.trim(),a;if(t)a=find(t,20);else a=D.all.filter(function(x){return !x.p;});
 a=a.filter(function(x){return !(x.p===D.p&&(x.c||'')===at);});
 $('ah').innerHTML=(t?'':'<div class=mut style="padding:10px 14px 4px">जिनकी जगह अभी दर्ज नहीं</div>')+a.map(function(x){return '<a class=hit href="'+esc(D.item.replace('/0','/'+x.id))+'?at='+encodeURIComponent(D.p+':'+at)+'"><span>'+esc(x.n)+(x.p?'<small>'+esc(x.w)+'</small>':'')+'</span><b>+</b></a>';}).join('')+
 (t&&!D.all.some(function(x){return x.n.toLowerCase()===t.toLowerCase();})?'<a class=hit href="'+esc(D.fresh)+'?at='+encodeURIComponent(D.p+':'+at)+'&name='+encodeURIComponent(t)+'"><span>नई चीज़: <b style="font-size:16px">'+esc(t)+'</b></span><b>+</b></a>':'');}
$('aq').addEventListener('input',hits);
$('add').onclick=function(){if(open){shut();draw();return;}open=true;$('addp').hidden=false;$('list').hidden=true;$('add').textContent='बंद करें';$('aq').value='';hits();draw();$('aq').focus();};
draw();})();"""


def place_view():
    db = AR.get_db()
    p = request.args.get("p") or "main"
    if p not in PLACE_HI:
        abort(404)
    its = OS.all_items(db)
    rows = [dict(lite(it), k=cell_of(it)) for it in its if it["place"] == p]
    grid = p in ("main", "rack")
    cells = [[c, "शेल्फ %d" % _SHELF_N[c[2]], _SIDE[c[0]]] for c in OS.GRID] if grid else []
    at = request.args.get("c")
    if grid:
        if at not in OS.GRID and not (at == "~" and any(r["k"] == "~" for r in rows)):
            at = next((c for c in OS.GRID if any(r["k"] == c for r in rows)), OS.GRID[0])
    else:
        at = FIXED_P[p]
    done = shelf_done(db)
    data = {"p": p, "name": PLACE_HI[p], "cells": cells, "rows": rows, "at": at, "ok": {c: 1 for q, c in done if q == p}, "all": [lite(it) for it in its],
            "item": url_for("otf_thing", iid=0), "fresh": url_for("otf_fresh"), "okurl": url_for("otf_ok"), "here": url_for("otf_place", p=p)}
    return show(PLACE, data, PLACE_JS, title=PLACE_HI[p], grid=grid, fit=True)


# ------------------------------------------------------------------ where a thing is kept: the chooser of screens 3 and 5
PICK_JS = """
function picker(el,val,all4,cb){var v=val||'',p=v.split(':')[0]||'main';
 function draw(){var P=[['main','लोहे वाली'],['rack','OT वाली']];if(all4)P=P.concat([['sbox','टाँके का बॉक्स'],['box','Injection बॉक्स']]);
  var h='<div class=g2>'+P.map(function(x){return '<button type=button class=ch data-p="'+x[0]+'" aria-pressed="'+(x[0]===p)+'">'+x[1]+'</button>';}).join('')+'</div>';
  if(p==='main'||p==='rack')h+='<div class=alm style="margin-top:10px">'+D.cells.map(function(c){return '<button type=button data-c="'+c[0]+'" aria-pressed="'+(v===p+':'+c[0])+'">'+c[1]+' · '+c[2]+'</button>';}).join('')+'</div>';
  el.innerHTML=h;
  el.querySelectorAll('[data-p]').forEach(function(b){b.onclick=function(){p=b.dataset.p;v=p==='sbox'?'sbox:':p==='box'?'box:B':'';cb(v);draw();};});
  el.querySelectorAll('[data-c]').forEach(function(b){b.onclick=function(){v=p+':'+b.dataset.c;cb(v);draw();};});}
 draw();}
"""
CELLS_SHORT = [[c, str(_SHELF_N[c[2]]), _SIDE[c[0]]] for c in ("L-T", "M-T", "R-T", "L-M", "M-M", "R-M", "L-L", "M-L", "R-L")]

# ------------------------------------------------------------------ 3 one thing
THING = """<div class=top><h1>{{title}}</h1><a href="{{back}}">वापस</a></div>
{% if implant %}<div class=box><b>गिनती</b><div style="font-size:46px;font-weight:700;line-height:1">{{q if q is not none else '?'}}</div><span class=mut>इम्प्लांट की गिनती यहाँ से नहीं बदलती।</span></div>
<div class=box><b>कहाँ रखी है</b><span style="font-size:15px;line-height:1.45">{{w}}</span></div>
{% else %}
<div class=box style="padding:16px"><b>अभी कितनी हैं?</b>
<div style="display:flex;align-items:center;justify-content:space-between;gap:12px">
<button type=button id=less aria-label="एक कम" style="width:64px;height:60px;border:2px solid #1D4E89;border-radius:12px;background:#fff;color:#1D4E89;font-size:28px;font-weight:700;flex:none">−</button>
<input type=text inputmode=numeric id=n aria-label="अभी कितनी हैं" autocomplete=off style="width:100%;min-width:0;height:60px;border:0;background:none;text-align:center;font-size:46px;font-weight:700;padding:0">
<button type=button id=more aria-label="एक ज़्यादा" style="width:64px;height:60px;border:2px solid #1D4E89;border-radius:12px;background:#fff;color:#1D4E89;font-size:28px;font-weight:700;flex:none">+</button></div>
<span class=mut id=last>{% if fresh %}नई चीज़{% elif q is none %}पिछली गिनती नहीं हुई{% else %}पिछली गिनती {{q}}{% endif %}</span></div>
<div class=box style="padding:16px"><label id=one style="display:flex;align-items:center;justify-content:space-between;font-size:16px;font-weight:700">Expiry
<input type=text inputmode=numeric id=x placeholder="महीना/साल" autocomplete=off style="width:120px;height:50px;border:1px solid #8C9AA8;border-radius:10px;text-align:center;font-size:20px;background:#fff"></label>
<div id=lots hidden style="display:flex;flex-direction:column;gap:8px"></div>
<button type=button class=ln id=split>+ कुछ की expiry अलग है</button></div>
<div class=box style="padding:16px"><div style="display:flex;align-items:center;justify-content:space-between;gap:10px">
<div style="display:flex;flex-direction:column;gap:2px"><b>कहाँ रखी है</b><span id=w style="font-size:15px;line-height:1.45"></span></div>
<button type=button class=ch id=mv style="padding:0 16px;font-size:16px;white-space:nowrap">जगह बदलें</button></div><div id=pk hidden></div></div>
<div class=sp></div>
<div class=err id=err role=alert hidden></div>
<button type=button class=save id=save>Save</button>{% endif %}"""
THING_JS = PICK_JS + """(function(){if(!$('save'))return;var I=D.it,n=$('n'),x=$('x'),L=I.l&&I.l.length>1?I.l.map(function(p){return [String(p[0]),p[1]||''];}):null,shelf=I.p?I.p+':'+(I.c||''):'';
if(D.to)shelf=D.to;n.value=I.q==null?'':I.q;x.value=I.e||'';if(I.q==null)n.placeholder='?';
function say(){var v=shelf.split(':'),w=v[0]?D.names[v[0]]:'जगह दर्ज नहीं',c=D.cells.filter(function(g){return g[0]===v[1];})[0];$('w').innerHTML=esc(w)+(c&&(v[0]==='main'||v[0]==='rack')?'<br>शेल्फ '+c[1]+' · '+c[2]:'');$('mv').textContent=v[0]?'जगह बदलें':'जगह चुनें';}
function total(){return L.reduce(function(t,p){return t+(parseInt(p[0],10)||0);},0);}
function lots(){var on=!!L;$('lots').hidden=!on;$('one').hidden=on;$('less').style.visibility=$('more').style.visibility=on?'hidden':'visible';n.readOnly=on;$('split').textContent=on?'+ एक और expiry':'+ कुछ की expiry अलग है';$('split').hidden=on&&L.length>=D.lotmax;
 if(!on)return;n.value=total();$('lots').innerHTML='<div class=mut style="display:flex;gap:8px"><span style="flex:1">कितनी</span><span style="flex:1">Expiry</span><span style="width:44px"></span></div>'+L.map(function(p,i){return '<div style="display:flex;gap:8px"><input class="in a" data-i="'+i+'" aria-label="कितनी" type=text inputmode=numeric style="flex:1;min-width:0;text-align:center;font-size:20px" value="'+esc(p[0])+'"><input class="in b" data-i="'+i+'" aria-label="Expiry" placeholder="महीना/साल" type=text inputmode=numeric style="flex:1;min-width:0;text-align:center;font-size:20px" value="'+esc(p[1])+'"><button type=button class=pm data-r="'+i+'" aria-label="हटाएँ" style="height:50px">✕</button></div>';}).join('');
 $('lots').querySelectorAll('.a').forEach(function(e){e.oninput=function(){e.value=dig(e.value,5);L[+e.dataset.i][0]=e.value;n.value=total();};});
 $('lots').querySelectorAll('.b').forEach(function(e){e.oninput=function(){e.value=mon(e.value);L[+e.dataset.i][1]=e.value;};});
 $('lots').querySelectorAll('[data-r]').forEach(function(b){b.onclick=function(){L.splice(+b.dataset.r,1);if(L.length<2){n.value=L[0]?L[0][0]:'';x.value=L[0]?L[0][1]:'';L=null;}lots();};});}
$('split').onclick=function(){if(L)L.push(['','']);else L=[[n.value,x.value],['','']];lots();var a=$('lots').querySelectorAll('.a');a[a.length-1].focus();};
$('less').onclick=function(){n.value=Math.max(0,(parseInt(n.value,10)||0)-1);};$('more').onclick=function(){n.value=Math.min(99999,(parseInt(n.value,10)||0)+1);};
n.oninput=function(){n.value=dig(n.value,5);};x.oninput=function(){x.value=mon(x.value);};
$('mv').onclick=function(){var p=$('pk');p.hidden=!p.hidden;if(!p.hidden)picker(p,shelf,true,function(v){if(v){shelf=v;say();}});};
$('save').onclick=function(){var b={shelf:shelf};if(I.id)b.id=I.id;else b.name=I.n;
 if(L){var a=L.filter(function(p){return p[0]!==''||p[1]!=='';});for(var i=0;i<a.length;i++){if(a[i][0]===''){err('हर expiry के साथ उसकी गिनती लिखें');return;}if(!monok(a[i][1])){err('Expiry ऐसे लिखें: 03/27');return;}}b.lots=a.map(function(p){return {q:p[0],e:p[1]};});}
 else{if(n.value===''){err('अभी कितनी हैं, लिखें');n.focus();return;}if(!monok(x.value)){err('Expiry ऐसे लिखें: 03/27');x.focus();return;}b.q=n.value;b.exp=x.value;}
 send(D.save,b,$('save'),function(j){tell('Save हो गया ✓ '+I.n+': '+j.q);location.replace(D.h?D.home:(j.p?D.place+'?p='+j.p+'&c='+encodeURIComponent(j.c):D.home));});};
say();lots();})();"""


def _thing(it, to, home, fresh=False):
    db = AR.get_db()
    p, c = split_place(to)
    to = to if (to and good_place(p, c)) else ""
    if home or not (to or it["place"]):
        back = url_for("ots_home")
    elif to:
        back = url_for("otf_place", p=p, c=c)
    else:
        back = url_for("otf_place", p=it["place"], c=cell_of(it))
    lots = OC._lot_view(OC.all_lots(db).get(it["id"]), it["qty"]) if it["id"] else []
    data = {"it": {"id": it["id"], "n": it["name"], "q": it["qty"], "e": OC._exp_hi(it["expiry"]), "p": it["place"] or "", "c": it["cell"] or "", "l": lots},
            "to": to, "h": 1 if home else 0, "names": PLACE_HI, "cells": CELLS_SHORT, "lotmax": OC.LOT_MAX, "all": [],
            "save": url_for("otf_save"), "place": url_for("otf_place"), "home": url_for("ots_home")}
    return show(THING, data, THING_JS, title=it["name"], back=back, q=it["qty"], fresh=fresh, implant=(it["cat"] or "") == OC.IMPLANT,
                w=words(it["place"], it["cell"]))


def thing_view(iid):
    it = next((x for x in OS.all_items(AR.get_db()) if x["id"] == iid), None)
    if it is None:
        abort(404)
    return _thing(it, request.args.get("at") or "", request.args.get("h") == "1")


def fresh_view():
    name = re.sub(r"\s+", " ", request.args.get("name") or "").strip()[:120]
    if not name:
        return redirect(url_for("ots_home"))
    it = next((x for x in OS.all_items(AR.get_db()) if x["name"].lower() == name.lower()), None)
    if it is not None:
        return _thing(it, request.args.get("at") or "", False)
    return _thing({"id": None, "name": name, "qty": None, "expiry": None, "place": None, "cell": None, "cat": None}, request.args.get("at") or "", False, True)


# ------------------------------------------------------------------ 4 used in a case
USED = """<div class=top><h1>सामान लगा</h1><a href="{{url_for('ots_home')}}">वापस</a></div>
<label style="display:flex;flex-direction:column;gap:4px;font-weight:700">1. किस मरीज़ का केस?
<input class=in type=text id=nm placeholder="मरीज़ का नाम" autocomplete=off maxlength=80></label>
<div style="display:flex;flex-direction:column;gap:8px"><b>2. कोई kit खोली?</b><div class=g2 id=kits></div></div>
<div style="display:flex;flex-direction:column;gap:8px"><b>3. और क्या लगा?</b>
<input class=in type=search id=q aria-label="चीज़ का नाम" placeholder="चीज़ का नाम लिखें" autocomplete=off><div class=hits id=hits hidden></div></div>
<div id=rows style="background:#fff;border-radius:12px"></div>
<div class=sp></div>
<div class=err id=err role=alert hidden></div>
<button type=button class=save id=save>Save</button>"""
USED_JS = """(function(){var K={},L=[],T=tok();
function kits(){$('kits').innerHTML=D.kits.map(function(k){return '<button type=button class=ch data-k="'+k.id+'" aria-pressed="'+(!!K[k.id])+'"'+(k.r?'':' disabled')+'>'+esc(k.n)+(K[k.id]?' ✓':'')+(k.r?'':'<br><span style="font-size:13px">तैयार नहीं, पहले बनाएँ</span>')+'</button>';}).join('');
 $('kits').querySelectorAll('[data-k]').forEach(function(b){b.onclick=function(){K[b.dataset.k]=!K[b.dataset.k];kits();};});}
function rows(){$('rows').innerHTML=L.map(function(r,i){return '<div style="display:flex;align-items:center;gap:8px;padding:10px 12px;border-bottom:1px solid #DDE3E9"><div style="flex:1;min-width:0;display:flex;flex-direction:column"><b style="line-height:1.35;overflow-wrap:anywhere">'+esc(r.n)+'</b>'+
 (r.id?'<button type=button class=ln data-s="'+i+'" style="font-size:14px;text-decoration:underline;color:'+(r.d?'#8A4A00':'#1F6E48')+'">'+(r.d?'DTH फ़ार्मेसी से लिया':'हमारे स्टोर से')+'</button>':'<span style="font-size:14px;font-weight:600;color:#8A4A00">DTH फ़ार्मेसी से लिया</span>')+
 '</div><button type=button class=pm data-m="'+i+'" aria-label="'+(r.q>1?'एक कम':'हटाएँ')+'">'+(r.q>1?'−':'✕')+'</button><b style="width:30px;text-align:center;font-size:21px">'+r.q+'</b><button type=button class=pm data-p="'+i+'" aria-label="एक ज़्यादा">+</button></div>';}).join('');
 var R=$('rows');R.querySelectorAll('[data-s]').forEach(function(b){b.onclick=function(){var r=L[+b.dataset.s];r.d=!r.d;rows();};});
 R.querySelectorAll('[data-m]').forEach(function(b){b.onclick=function(){var i=+b.dataset.m;if(L[i].q>1)L[i].q--;else L.splice(i,1);rows();};});
 R.querySelectorAll('[data-p]').forEach(function(b){b.onclick=function(){var r=L[+b.dataset.p];r.q=Math.min(999,r.q+1);rows();};});}
function put(id,n){var o=L.filter(function(r){return id?r.id===id:(!r.id&&r.n.toLowerCase()===n.toLowerCase());})[0];if(o)o.q++;else L.push({id:id,n:n,q:1,d:!id});$('q').value='';hits();rows();}
function hits(){var t=$('q').value.trim(),h=$('hits');h.hidden=!t;if(!t){h.innerHTML='';return;}
 h.innerHTML=find(t,8).map(function(x){return '<button type=button class=hit data-a="'+x.id+'"><span>'+esc(x.n)+'<small>'+esc(x.w)+' · '+(x.q==null?'गिनती नहीं':'स्टोर में '+x.q)+'</small></span><b>+</b></button>';}).join('')+
 (D.all.some(function(x){return x.n.toLowerCase()===t.toLowerCase();})?'':'<button type=button class=hit id=nw><span>'+esc(t)+'<small>लिस्ट में नहीं, DTH फ़ार्मेसी से लिया</small></span><b>+</b></button>');
 h.querySelectorAll('[data-a]').forEach(function(b){b.onclick=function(){var x=D.all.filter(function(y){return y.id==b.dataset.a;})[0];put(x.id,x.n);};});
 if($('nw'))$('nw').onclick=function(){put(null,t);};}
$('q').addEventListener('input',hits);
$('save').onclick=function(){if(!$('nm').value.trim()){err('मरीज़ का नाम लिखें');$('nm').focus();return;}var ks=D.kits.filter(function(k){return K[k.id];}).map(function(k){return k.id;});
 if($('q').value.trim()){err('“'+$('q').value.trim()+'” अभी जुड़ी नहीं है। लिस्ट में + दबाएँ या नाम हटाएँ।');return;}
 if(!ks.length&&!L.length){err('Kit चुनें या कोई चीज़ जोड़ें');return;}
 send(D.save,{t:T,name:$('nm').value,kits:ks,lines:L.map(function(r){return {id:r.id,name:r.n,q:r.q,dth:r.d?1:0};})},$('save'),function(){tell('दर्ज हो गया ✓ '+$('nm').value.trim());location.replace(D.home);});};
kits();rows();})();"""


def used_view():
    db = AR.get_db()
    data = {"all": [lite(it) for it in OS.all_items(db)], "kits": [{"id": k["id"], "n": k["name"], "r": k["ready"]} for k in OS.kits(db)],
            "save": url_for("otf_used"), "home": url_for("ots_home")}
    return show(USED, data, USED_JS, title="सामान लगा")


# ------------------------------------------------------------------ the kits, in the same look (their doors are the old ones)
KITS = """<div class=top><h1>Kit</h1><a href="{{url_for('ots_home')}}">वापस</a></div>
<div class=mut>हर kit की एक तैयार रखें। जो खोली गई, उसे यहाँ से फिर बनाएँ।</div>
<div class=hits>{% for k in kits %}<a class=hit style="min-height:64px" href="{{url_for('ots_kit', kid=k.id)}}"><span><b style="font-size:17px">{{k.name}}</b><small>{{k.n}} चीज़ें</small></span><i style="font-style:normal;font-size:15px;font-weight:600;color:{{'#9A2A12' if k.todo else '#1F6E48'}}">{{'बनानी है' if k.todo else 'तैयार ✓'}}</i></a>{% endfor %}</div>"""
KIT = """<div class=top><h1>{{k.name}}</h1><a href="{{url_for('ots_kits')}}">वापस</a></div>
<div class=mut>{% if k.todo %}यह kit बनानी है।{% else %}एक तैयार है। दूसरी बनानी हो तो:{% endif %} हर चीज़ रखकर उस पर टैप करें। <b id=pr></b></div>
<div class=hits>{% for r in k.lines %}<button type=button class=hit data-t aria-pressed=false><i style="font-style:normal;width:30px;height:30px;flex:none;border:2px solid #1D4E89;border-radius:8px;display:flex;align-items:center;justify-content:center;font-weight:700"></i><span>{{r.name}}<small>{{r.w if r.sname else 'स्टोर लिस्ट में नहीं'}}</small></span><b>{{r.qty}}</b></button>{% endfor %}</div>
<div class=sp></div>
<form method=post action="{{url_for('ots_kit_make', kid=k.id)}}" class=foot onsubmit="document.getElementById('save').disabled=true"><button class=save id=save disabled>Kit बन गई</button></form>"""
KIT_JS = """(function(){var t=[].slice.call(document.querySelectorAll('[data-t]'));function p(){var n=t.filter(function(b){return b.getAttribute('aria-pressed')==='true';}).length;$('pr').textContent=n+' / '+t.length;$('save').disabled=n<t.length;}
t.forEach(function(b){b.onclick=function(){var on=b.getAttribute('aria-pressed')!=='true';b.setAttribute('aria-pressed',on);b.querySelector('i').textContent=on?'✓':'';b.style.background=on?'#DDF0E5':'';p();};});p();})();"""


def kits_view():
    return show(KITS, title="Kit", kits=OS.kits(AR.get_db()))


def kit_view():
    k = next((x for x in OS.kits(AR.get_db()) if x["id"] == (request.view_args or {}).get("kid")), None)
    if k is None:
        abort(404)
    for ln in k["lines"]:
        ln["w"] = words(ln["place"], ln["cell"]) + ("" if ln["have"] is None else " · स्टोर में %d" % ln["have"])
    return show(KIT, {}, KIT_JS, title=k["name"], k=k)


# ------------------------------------------------------------------ 5 stock came
CAME = """<div class=top><h1>सामान आया</h1><a href="{{url_for('ots_home')}}">वापस</a></div>
<div style="display:flex;align-items:center;justify-content:space-between;gap:10px;background:#fff;border-radius:12px;padding:12px 14px"><span><b>पर्ची की फ़ोटो</b><br><span class=mut id=phs>हो तो लें</span></span>
<label class=ch style="display:flex;align-items:center;padding:0 18px;font-size:16px;cursor:pointer"><span id=phb>फ़ोटो लें</span><input type=file id=ph accept="image/*" capture=environment style="position:absolute;opacity:0;width:1px;height:1px"></label></div>
<div id=got class=hits hidden></div>
<label style="display:flex;flex-direction:column;gap:4px;font-weight:700">कौन सी चीज़ आई?
<input class=in type=search id=q placeholder="चीज़ का नाम लिखें" autocomplete=off></label><div class=hits id=hits hidden></div>
<div class=g2 style="gap:12px"><label style="display:flex;flex-direction:column;gap:4px;font-weight:700">कितनी
<input class=in type=text inputmode=numeric id=n autocomplete=off style="height:56px;text-align:center;font-size:24px"></label>
<label style="display:flex;flex-direction:column;gap:4px;font-weight:700">Expiry
<input class=in type=text inputmode=numeric id=x placeholder="महीना/साल" autocomplete=off style="height:56px;text-align:center;font-size:24px"></label></div>
<div class=box><b>कहाँ रखी?</b><div id=pk></div><span class=mut id=ph2></span></div>
<div class=sp></div>
<div class=err id=err role=alert hidden></div>
<div class="foot two"><button type=button id=next style="min-height:50px;border:2px solid #1F6E48;border-radius:12px;background:#fff;color:#1F6E48;font-size:17px;font-weight:700;flex:none">+ पर्ची की अगली चीज़</button>
<button type=button class=save id=save>Save</button></div>"""
CAME_JS = PICK_JS + """(function(){var L=[],T=tok(),it=null,shelf='',photo=null;
function place(){var fx=it&&(it.p==='sbox'||it.p==='box');if(fx){shelf=it.p==='sbox'?'sbox:':'box:B';$('pk').innerHTML='<span style="font-size:15px">'+esc(D.names[it.p])+'</span>';$('ph2').textContent='';return;}
 var known=it&&(it.p==='main'||it.p==='rack')&&D.cells.some(function(c){return c[0]===it.c;});shelf=known?it.p+':'+it.c:'';
 $('ph2').textContent=known?'पिछली बार यहीं रखी थी, इसलिए अपने आप चुनी है।':'';picker($('pk'),shelf||(it&&it.p?it.p+':':''),!(it&&it.p),function(v){shelf=v;$('ph2').textContent='';});}
function hits(){var t=$('q').value.trim(),h=$('hits');h.hidden=!t||!!(it&&it.n===t);if(h.hidden){h.innerHTML='';return;}
 h.innerHTML=find(t,8).map(function(x){return '<button type=button class=hit data-a="'+x.id+'"><span>'+esc(x.n)+'<small>'+esc(x.w)+'</small></span><b>'+(x.q==null?'?':x.q)+'</b></button>';}).join('')+
 (D.all.some(function(x){return x.n.toLowerCase()===t.toLowerCase();})?'':'<button type=button class=hit id=nw><span>नई चीज़: <b style="font-size:16px">'+esc(t)+'</b></span></button>');
 h.querySelectorAll('[data-a]').forEach(function(b){b.onclick=function(){take(D.all.filter(function(y){return y.id==b.dataset.a;})[0]);};});if($('nw'))$('nw').onclick=function(){take({id:null,n:t,p:'',c:''});};}
function take(x){it=x;$('q').value=x.n;hits();place();if(!$('n').value)$('n').focus();}
$('q').addEventListener('input',function(){var t=$('q').value.trim();if(it&&it.n!==t){it=null;place();}hits();});
$('n').oninput=function(){this.value=dig(this.value,5);};$('x').oninput=function(){this.value=mon(this.value);};
function blank(){return !$('q').value.trim()&&!$('n').value&&!$('x').value;}
function read(){var t=$('q').value.trim();if(!it&&t){it=D.all.filter(function(x){return x.n.toLowerCase()===t.toLowerCase();})[0]||null;if(it){var keep=shelf;place();if(keep)shelf=keep;}}
 if(!t){err('कौन सी चीज़ आई, लिखें');$('q').focus();return null;}if(!it){err('नीचे लिस्ट में से चुनें, या “नई चीज़” दबाएँ');hits();return null;}
 if(!+$('n').value){err('कितनी आईं, लिखें');$('n').focus();return null;}if(!monok($('x').value)){err('Expiry ऐसे लिखें: 03/27');$('x').focus();return null;}
 return {id:it.id,name:it.n,q:$('n').value,exp:$('x').value,shelf:shelf};}
function word(s){var v=(s||'').split(':'),c=D.cells.filter(function(g){return g[0]===v[1];})[0];return v[0]?D.names[v[0]]+(c&&(v[0]==='main'||v[0]==='rack')?' · शेल्फ '+c[1]+' · '+c[2]:''):'';}
function got(){var g=$('got');g.hidden=!L.length;g.innerHTML=L.map(function(r,i){return '<div class=hit><span>'+esc(r.name)+'<small>'+esc([r.exp,word(r.shelf)].filter(Boolean).join(' · '))+'</small></span><b>'+esc(r.q)+'</b><button type=button class=pm data-r="'+i+'" aria-label="हटाएँ">✕</button></div>';}).join('');
 g.querySelectorAll('[data-r]').forEach(function(b){b.onclick=function(){L.splice(+b.dataset.r,1);got();};});}
function clear(){it=null;$('q').value=$('n').value=$('x').value='';hits();place();}
$('next').onclick=function(){var r=read();if(!r)return;err('');L.push(r);got();clear();window.scrollTo(0,0);$('q').focus();};
$('ph').onchange=function(){var f=this.files&&this.files[0];if(!f)return;photo=f;$('phs').textContent='फ़ोटो जुड़ गई ✓';$('phb').textContent='दोबारा लें';
 try{var u=URL.createObjectURL(f),m=new Image();m.onload=function(){var k=Math.min(1,2000/Math.max(m.width,m.height)),c=document.createElement('canvas');c.width=Math.round(m.width*k);c.height=Math.round(m.height*k);c.getContext('2d').drawImage(m,0,0,c.width,c.height);URL.revokeObjectURL(u);
  c.toBlob(function(b){if(b&&photo===f&&b.size<f.size)photo=b;},'image/jpeg',.82);};m.src=u;}catch(e){}};
$('save').onclick=function(){var a=L.slice();if(!blank()||!a.length){var r=read();if(!r)return;a.push(r);}
 var F=new FormData();F.append('t',T);F.append('lines',JSON.stringify(a));if(photo)F.append('photo',photo,'paper.jpg');
 send(D.save,F,$('save'),function(j){tell('दर्ज हो गया ✓ '+(a.length===1?a[0].name+': +'+a[0].q:j.n+' चीज़ें'));location.replace(D.home);});};
place();})();"""


def came_view():
    db = AR.get_db()
    data = {"all": [lite(it) for it in OS.all_items(db)], "names": PLACE_HI, "cells": CELLS_SHORT, "save": url_for("otf_came"), "home": url_for("ots_home")}
    return show(CAME, data, CAME_JS, title="सामान आया")


# ------------------------------------------------------------------ 6 his page (English)
YOURS = """<div class=top><h1 style="font-size:23px;line-height:1.3">OT store</h1><a href="{{portal}}">Portal</a></div>
<div class=g2 id=tabs>{% for t in tabs %}<button type=button data-t="{{loop.index0}}" aria-pressed="{{'true' if loop.first else 'false'}}" class="ch dk" style="display:flex;align-items:center;gap:8px;min-height:58px;padding:0 12px;border-radius:12px;text-align:left"><b style="font-size:25px">{{t.n}}</b><span style="font-size:15px">{{t.name}}</span></button>{% endfor %}</div>
<div id=lists style="flex:1 1 0;min-height:200px;overflow-y:auto">{% for t in tabs %}<div data-g="{{loop.index0}}" {{'' if loop.first else 'hidden'}} style="display:flex;flex-direction:column;gap:10px">
{% for g in t.groups %}{% if g.fold %}<details style="background:#fff;border-radius:12px;padding:12px 14px"><summary style="cursor:pointer;line-height:1.5"><b>{{g.name}}</b><br><span style="font-size:15px;color:#44525F">{{g.fold}}</span></summary><div style="display:flex;flex-direction:column">{% else %}<div style="background:#fff;border-radius:12px;padding:12px 14px;display:flex;flex-direction:column"><b>{{g.name}}</b>{% endif %}
{% for r in g.rows %}<a href="{{full}}&amp;q={{r.a|urlencode}}" style="display:flex;justify-content:space-between;gap:10px;font-size:15px;line-height:1.4;padding:5px 0;color:inherit;text-decoration:none"><span>{{r.a}}</span><span style="color:{{'#9A2A12' if r.red else '#44525F'}};white-space:nowrap">{{r.b}}</span></a>{% endfor %}
{% if g.fold %}</div></details>{% else %}</div>{% endif %}{% else %}<div class=box><span style="font-size:15px;color:#44525F">{{t.none}}</span></div>{% endfor %}</div>{% endfor %}</div>
{% if dth %}<a href="{{dth.u}}" style="font-size:15px;min-height:44px;display:flex;align-items:center">Taken from DTH pharmacy: {{dth.n}} to settle</a>{% endif %}
<div style="display:flex;justify-content:space-between;font-size:15px;font-weight:600">{% for u, w in links %}<a href="{{u}}" style="min-height:44px;display:flex;align-items:center">{{w}}</a>{% endfor %}</div>
{% if not on %}<p class=mut style="margin:0">The team still sees the old screens. Turn on “OT store — the new screens for the team” on the <a href="{{switches}}">Switches card</a>.</p>{% endif %}"""
YOURS_JS = """(function(){var b=document.querySelectorAll('[data-t]');b.forEach(function(x){x.onclick=function(){b.forEach(function(y){y.setAttribute('aria-pressed',y===x);});document.querySelectorAll('[data-g]').forEach(function(d){d.hidden=d.dataset.g!==x.dataset.t;});$('lists').scrollTop=0;};});})();"""


def _months(yms):
    n = [datetime.date(int(m[:4]), int(m[5:7]), 1).strftime("%B") for m in yms]
    return n[0] if len(n) == 1 else ("%s and %s" % (n[0], n[1]) if len(n) == 2 else "%s to %s" % (n[0], n[-1]))


def yours(db):
    """His four lists: [{n, name, groups: [{name, rows: [{a, b, red}], fold}], none}]."""
    its = OS.all_items(db)
    lots = OC.all_lots(db)
    # to order, by supplier
    order = []
    for sup, grp in OS.to_order(its):
        rows = []
        for it in grp:
            b = "out" if it["qty"] == 0 else ("expired" if it["st"] == "expired" else "%d left, keep %d" % (it["qty"], it["minq"]))
            rows.append({"a": it["name"], "b": b, "red": b in ("out", "expired")})
        order.append({"name": sup or "No supplier set", "rows": rows})
    # expiry: what is expired, then the months ahead -- a split line only by the pieces that expire
    warn = OS.expiry_days(db)
    bad, soon = [], []
    for it in its:
        if it["qty"] == 0 or not it["exp"]:
            continue
        ls = lots.get(it["id"]) or []
        if len(ls) < 2 or sum(n for n, _e in ls) != (it["qty"] or 0):
            ls = [(it["qty"], it["expiry"])]
        for n, e in ls:
            st = OS.exp_state(e, warn)
            if st:
                (bad if st == "expired" else soon).append((e, it["name"], "%s · %s" % ("not counted" if n is None else n, OS._mon_label(e))))
    exp = []
    if bad:
        exp.append({"name": "Expired: take out", "rows": [{"a": a, "b": b, "red": True} for _e, a, b in sorted(bad)]})
    if soon:
        exp.append({"name": _months(sorted({e[:7] for e, _a, _b in soon})), "rows": [{"a": a, "b": b, "red": False} for _e, a, b in sorted(soon)]})
    # not counted since the count began (implants are not counted here)
    s0 = OS.count1_since(db)
    nc = [it for it in its if (it["cat"] or "") != OC.IMPLANT and (not it["counted_at"] or (s0 is not None and it["counted_at"] < s0))]
    box = [it for it in nc if it["place"] == "box"]
    oth = [it for it in nc if it["place"] != "box"]
    nbox = sum(1 for it in its if it["place"] == "box")
    names = lambda xs: [{"a": it["name"], "b": "", "red": False} for it in xs]        # noqa: E731
    ncg = []
    if box:
        ncg.append({"name": "Injection box", "fold": ("all %d items" % nbox) if len(box) == nbox else "%d of its %d items" % (len(box), nbox), "rows": names(box)})
    if oth:
        ncg.append({"name": "Other places" if box else "All places", "fold": "%d item%s" % (len(oth), "" if len(oth) == 1 else "s"), "rows": names(oth)})
    np_ = [it for it in its if not it["place"]]
    npg = [{"name": "Fills itself", "fold": "Staff add each item where they find it", "rows": names(np_)}] if np_ else []
    return [{"n": sum(len(x["rows"]) for x in order), "name": "To order", "groups": order, "none": "Nothing to order."},
            {"n": len(bad) + len(soon), "name": "Expiry", "groups": exp, "none": "Nothing expired or expiring in the next %d days." % warn},
            {"n": len(nc), "name": "Not counted", "groups": ncg, "none": "Everything is counted."},
            {"n": len(np_), "name": "No place yet", "groups": npg, "none": "Every item has its place."}], len(its)


def yours_view():
    db = AR.get_db()
    tabs, total = yours(db)
    o = len(CS.open_rows(db))
    full = url_for("ots_admin", all=1)
    sw = (url_for("s551_month") + "#s551switches") if "s551_month" in AR.app.view_functions else url_for("ots_admin", all=1)
    return show(YOURS, {}, YOURS_JS, title="OT store", lang="en", fit=True, tabs=tabs, full=full, portal=AR._site(AR.S440_HUB_PATH), on=flow_on(db), switches=sw,
                dth={"n": o, "u": url_for("s1581_admin")} if o else None,
                links=[(full, "All %d items" % total), (url_for("ots_admin", all=1, show="changes"), "Recent changes"), (url_for("ots_home"), "Staff screen")])


FULL_JS = """<script>(function(){var u=new URLSearchParams(location.search),q=u.get('q'),i=document.getElementById('o2q');
if(q&&i){i.value=q;i.dispatchEvent(new Event('input'));var t=document.querySelector('#o2list tr.r');if(t&&document.querySelectorAll('#o2list tr.r').length===1)t.click();document.getElementById('o2store').scrollIntoView();}
if(u.get('show')==='changes'){document.querySelectorAll('.o2 details.one').forEach(function(d){var h=d.querySelector('h2');if(h&&h.textContent.indexOf('40 changes')>=0){d.open=true;d.scrollIntoView();}});}
document.querySelectorAll('.o2 .band .l').forEach(function(l){var a=document.createElement('a');a.className='btn w';a.href=location.pathname;a.textContent='\\u2190 OT store';l.insertBefore(a,l.firstChild);});})();</script>"""


# ------------------------------------------------------------------ the doors that write
def _door(fn):
    @functools.wraps(fn)
    def w():
        db = AR.get_db()
        if not for_me(db):
            return jsonify(ok=False, error="यह अभी बंद है"), 403
        try:
            out = fn(db)
            db.commit()
            return jsonify(out)
        except (ValueError, TypeError) as e:
            db.rollback()
            return jsonify(ok=False, error=str(e)), 400
        except sqlite3.Error as e:
            db.rollback()
            print("S1772 %s: %s" % (fn.__name__, e), file=sys.stderr)
            return jsonify(ok=False, error="Save नहीं हुआ, फिर से दबाएँ"), 500
    return w


@_door
def save_door(db):
    return write_thing(db, request.get_json(silent=True), OS._who())


@_door
def ok_door(db):
    b = request.get_json(silent=True) or {}
    return write_ok(db, str(b.get("p") or ""), str(b.get("c") or ""), OS._who())


@_door
def used_door(db):
    b = request.get_json(silent=True) or {}
    t, seen = once(db, b.get("t"))
    if seen:
        return seen
    out = write_used(db, b, OS._who())
    remember(db, t, out)
    return out


@_door
def came_door(db):
    t, seen = once(db, request.form.get("t"))
    if seen:
        return seen
    try:
        lines = json.loads(request.form.get("lines") or "[]")
    except ValueError:
        raise ValueError("कौन सी चीज़ आई, लिखें")
    f = request.files.get("photo")
    out = write_came(db, lines, OS._who())
    if f:                                                            # the photo is kept last: a refused entry leaves no file behind
        ph = OS.keep_photo(f.read())
        if ph:
            db.execute("UPDATE ots_receipt SET photo=? WHERE id=?", (ph, out["paper"]))
    remember(db, t, out)
    return out


# ------------------------------------------------------------------ over the old pages
def _over(orig, mine):
    """The new page at the old address -- for the owner, and for the team while ots.flow is on. ?old=1, and every POST, is the old page."""
    @functools.wraps(orig)
    def w(*a, **kw):
        if request.method not in ("GET", "HEAD") or request.args.get("old") == "1":
            return orig(*a, **kw)
        try:
            if not for_me(AR.get_db()):
                return orig(*a, **kw)
            return mine()
        except Exception as ex:                                      # noqa: BLE001
            if getattr(ex, "code", None):
                raise
            print("S1772 %s: %s" % (getattr(mine, "__name__", "?"), ex), file=sys.stderr)
            return orig(*a, **kw)
    w._s1772 = True
    return w


def _find_over():
    p = request.args.get("place")
    return redirect(url_for("otf_place", p=p, c=request.args.get("cell") or None) if p in PLACE_HI else url_for("ots_home"))


def _dth_over():
    return redirect(url_for("ots_use"))


def _admin_over(orig):
    @functools.wraps(orig)
    def w(*a, **kw):
        if request.args.get("all") == "1" or request.args.get("old") == "1":
            rv = orig(*a, **kw)
            try:
                html, resp = CS._text(rv)
                if html and "</body>" in html:
                    return CS._back(rv, resp, html.replace("</body>", FULL_JS + "</body>", 1))
            except Exception as ex:                                  # noqa: BLE001
                print("S1772 full page: %s" % ex, file=sys.stderr)
            return rv
        return over(*a, **kw)
    over = _over(orig, yours_view)
    w._s1772 = True
    return w


def _back_to_full(orig):
    """An edit made on the full page returns to the full page, not to the short one."""
    @functools.wraps(orig)
    def w(*a, **kw):
        rv = orig(*a, **kw)
        try:
            if getattr(rv, "status_code", 0) in (302, 303) and (rv.headers.get("Location") or "").endswith(url_for("ots_admin")):
                rv.headers["Location"] = url_for("ots_admin", all=1)
        except Exception as ex:                                      # noqa: BLE001
            print("S1772 way back: %s" % ex, file=sys.stderr)
        return rv
    w._s1772 = True
    return w


def init(ar):
    global AR, OS, OC, CS, MOUNTED
    if MOUNTED:
        return VERSION
    mods = [sys.modules.get(n) for n in ("ot_store", "ot_count", "ot_cases")]
    for n, m in zip(("ot_store", "ot_count", "ot_cases"), mods):
        if m is None or not getattr(m, "MOUNTED", False):
            raise RuntimeError("%s is not mounted" % n)
    AR = ar
    OS, OC, CS = mods
    db = sqlite3.connect(ar.DB_PATH)
    try:
        db.executescript(DDL)
        db.commit()
    finally:
        db.close()
    app, vf, gate = ar.app, ar.app.view_functions, OS._gate()

    def mine(v):
        """A page of the new flow has no old one behind it: while the switch is off the team is sent to the store's first page."""
        @functools.wraps(v)
        def w(*a, **kw):
            return v(*a, **kw) if for_me(AR.get_db()) else redirect(url_for("ots_home"))
        return gate(w)
    r = app.add_url_rule
    r("/ot/store/place", "otf_place", mine(place_view))
    r("/ot/store/thing/<int:iid>", "otf_thing", mine(thing_view))
    r("/ot/store/thing/new", "otf_fresh", mine(fresh_view))
    r("/ot/store/thing/save", "otf_save", gate(save_door), methods=["POST"])
    r("/ot/store/place/ok", "otf_ok", gate(ok_door), methods=["POST"])
    r("/ot/store/used/save", "otf_used", gate(used_door), methods=["POST"])
    r("/ot/store/came/save", "otf_came", gate(came_door), methods=["POST"])
    for ep, v in (("ots_home", home_view), ("ots_find", _find_over), ("ots_use", used_view), ("ots_in", came_view), ("s1581_dth", _dth_over),
                  ("ots_kits", kits_view), ("ots_kit", kit_view)):
        if ep in vf and not getattr(vf[ep], "_s1772", False):
            w = gate(_over(vf[ep], v))
            w._s1772 = True
            vf[ep] = w
    if "ots_admin" in vf and not getattr(vf["ots_admin"], "_s1772", False):
        w = OS._gate(owner_only=True)(_admin_over(vf["ots_admin"]))
        w._s1772 = True
        vf["ots_admin"] = w
    for ep in ("ots_item_post", "ots_settings", "ots_people_post", "otd_people_post"):
        if ep in vf and not getattr(vf[ep], "_s1772", False):
            vf[ep] = _back_to_full(vf[ep])
    try:
        sw = sys.modules.get("switches")
        if sw is not None and hasattr(sw, "register"):
            sw.register("ots.flow", "OT store — the new screens for the team", "Stock & procedure room",
                        "Shavez, Awdhesh, Bhati and the logins on your list get the new OT store: search, the almirah as it stands, "
                        "used in a case, stock came. OFF = their old screens. You always have the new ones.", "off")
    except Exception as _ex:                                         # noqa: BLE001
        print("S1772 switch: %s" % _ex, file=sys.stderr)
    MOUNTED = True
    return VERSION
