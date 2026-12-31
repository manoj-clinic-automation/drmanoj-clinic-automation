#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ot_count.py -- S1584_OT_FIRST_COUNT (the Scan App chat, session 763, 24-Dec-2026). NEW file, this project's.

HIS WORDS 04:04 IST 24-Dec (relayed by the parent's S765, board line parent_S765_to_scanapp_count_page): the staff do ONE first-time
count and expiry check of the OT store; the old page (shelf by shelf, plus and minus one at a time through a long list) is too
cumbersome. The new /ot/store/count:
  STEP 1 -- the stock itself, in sections: टाँके (sutures) · इंजेक्शन (antibiotics, medicines and injections) · Injection बॉक्स
            (its own section, his 04:22, kit S1585) · OT का सामान (everything else). WHERE (his 04:28, kit S1586): sutures
            live in the suture box and injection-box lines in the injection box -- set by themselves when counted, no choice shown;
            injections and OT items get a small drawing of the steel almirah's three shelves x left / middle / right, one tap. Each line: how many (typed), the nearest expiry (typed as 03/27), and, if they like,
            the shelf: the steel almirah's top three shelves (1, 2, 3; the bottom two hold the instruments, not counted here), the OT
            almirah or the injection box. Each line saves by itself as it is typed (a tick shows it is in; a failed save says so and
            tries again). A line counted in this pass shows as done; each section shows how many are done.
  STEP 2 -- the lines with no place yet: one tap puts each on its shelf.
  Implants and K-wires are NOT counted here (the category 'इम्प्लांट और K-wire' is left out of both steps).
The team gets the new page while the switch ots.count1 is ON (the Switches card); the owner always. With it OFF, the old shelf count
stays for them. The old save door is untouched.
Also (the parent's S1582, board installed_S765_S1582): a store line linked to a master-list item that was merged into another is
re-pointed to the new item (otl_merge read read-only), at mount and before his library page or the counts door answer.
S1592 (his 07:10: no automatic coordination between the two projects): before his library page or the counts door answer, the store
also takes the parent's own word (table otl_store_link, 'ots:<id>' -> item id, when the parent keeps one) and links by name any line
the master list now holds (S1577's own rule) -- so a line the parent adds to the master list is linked here without anyone's tap.
It writes ots_item (qty, expiry, place, cell, counted_at, updated_*), ots_move (kind 'count', ref 'first count') and, for the merge,
ots_item.lib_item_id only. No number in this file.
S1596 (his 11:59, board parent_S767_to_scanapp_count_expiries): one line can hold pieces of more than one expiry -- five pieces may
be three of 03/27 and two of 09/27. Each line on the count page takes its count split by expiry ("+ दूसरी expiry"); the split is
kept in the new table ots_lot (item_id, qty, expiry), the line's qty is the total and its expiry the NEAREST of the split -- so the
counts door's nearest_expiry (the parent's contract, D1645) is read from ots_item exactly as before. A line with one expiry saves
as it always did. The split is shown only while it still adds up to the line's count (a use or a receipt after the count changes
the count, not the split).
S1689 (his FINAL 09:35 27-Dec, F-2501): the page saves as it is typed (700 ms after the last key), so a count typed 4 -> 402 ->
40229 -> 9 wrote four ots_move rows and many '+0' rows. The line itself is still saved at every pause (the count stays live as
typed); the CHANGE LOG now keeps one row per settled value: when the newest move of the same line is this person's own 'first count'
within the last minute, that row is brought up to date (its change counted from the value before it, its time moved) instead of a
new row; a count that leaves the line where it was writes no row (and a re-type back to where it was removes its own row).
S1693 (his 12:41 27-Dec: 'so staff can reach the uncounted ones quickly'): step 1 lists each section's lines still to count first
(the counted ones after them, as before), and each heading says how many are left ('N बाकी'). A line keeps its place while it is
being typed; the order is made when the page opens.
S1771 (his 15:36 31-Dec: Shavez could not enter the OT almirah): the page drew the iron almirah only. Now a bar on top, always in
sight, says which almirah one is standing at -- लोहे वाली / OT वाली -- and every line's drawing is that almirah's three shelves x
left / middle / right, saved as his own page saves them ('rack', 'L-T' ... 'R-L').
"""
import datetime
import functools
import json
import os
import sqlite3
import sys

from flask import jsonify, request, url_for

VERSION = "S1771"
AR = None
OS = None
MOUNTED = False
IMPLANT = "इम्प्लांट और K-wire"
NEW_CAT = "नया (डॉ. साहब देखेंगे)"
SECTIONS = [
    ("sut", "टाँके (Sutures)", ["टाँके"]),
    ("inj", "इंजेक्शन", ["एंटीबायोटिक इंजेक्शन", "दवा और इंजेक्शन"]),
    ("box", "Injection बॉक्स", ["Injection बॉक्स"]),
    ("ot", "OT का सामान", None),
]
SEC_CAT = {"sut": "टाँके", "inj": "दवा और इंजेक्शन", "box": "Injection बॉक्स", "ot": NEW_CAT}
SHELVES = [("main", "S1", "1"), ("main", "S2", "2"), ("main", "S3", "3"), ("rack", "", "OT अलमारी"), ("box", "B", "Injection बॉक्स"),
           ("sbox", "", "टाँके का बॉक्स")]
FIXED = {"sut": ("sbox", None), "box": ("box", "B")}          # these sections have one place: set when counted
GRID_ROWS = [("T", "शेल्फ 1 (ऊपर)"), ("M", "शेल्फ 2"), ("L", "शेल्फ 3")]
GRID_COLS = [("L", "बायाँ"), ("M", "बीच"), ("R", "दायाँ")]
_SHELF_HI = {"S1": "शेल्फ 1 (सबसे ऊपर)", "S2": "शेल्फ 2", "S3": "शेल्फ 3"}
_SHELF_EN = {"S1": "shelf 1 (top)", "S2": "shelf 2", "S3": "shelf 3"}
LIB_DB = os.environ.get("OTS_LIBRARY_DB", "/root/finance/finance.db")
LOT_MAX = 8


def _lots_table(db):
    db.execute("CREATE TABLE IF NOT EXISTS ots_lot(id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, qty INTEGER NOT NULL, "
               "expiry TEXT, at TEXT, by_whom TEXT)")
    db.execute("CREATE INDEX IF NOT EXISTS ots_lot_item ON ots_lot(item_id)")


def all_lots(db):
    """item id -> [(qty, expiry YYYY-MM or None), ...], the nearest expiry first."""
    out = {}
    try:
        rows = db.execute("SELECT item_id, qty, expiry FROM ots_lot ORDER BY item_id, expiry IS NULL, expiry, id").fetchall()
    except sqlite3.Error:
        return out
    for iid, n, e in rows:
        out.setdefault(iid, []).append((n, e))
    return out


def _lot_view(lots, q):
    """The split as the page shows it -- only while it still adds up to the line's count."""
    if not lots or sum(n for n, _e in lots) != (q or 0):
        return []
    return [[n, _exp_hi(e)] for n, e in lots]


def _write_lots(db, iid, pairs, who, now):
    db.execute("DELETE FROM ots_lot WHERE item_id=?", (iid,))
    for n, e in sorted(pairs, key=lambda p: (p[1] is None, p[1] or "")):
        db.execute("INSERT INTO ots_lot(item_id, qty, expiry, at, by_whom) VALUES(?,?,?,?,?)", (iid, n, e, now, who))


def _sync_single(db, iid, who, now, q_given):
    """A line saved the one-expiry way: its split becomes that one count and expiry (a split of several is kept when only
    the expiry was typed)."""
    x = db.execute("SELECT qty, expiry FROM ots_item WHERE id=?", (iid,)).fetchone()
    n = db.execute("SELECT COUNT(*) FROM ots_lot WHERE item_id=?", (iid,)).fetchone()[0]
    if not q_given and n > 1:
        return
    _write_lots(db, iid, [(x[0], x[1])] if (x[0] or 0) > 0 else [], who, now)


def section_of(cat):
    if (cat or "") == IMPLANT:
        return None
    for key, _label, cats in SECTIONS:
        if cats and (cat or "") in cats:
            return key
    return "ot"


def since(db):
    s = OS._setting(db, "ots.count1_since")
    if not s:
        s = OS._now()
        OS._set(db, "ots.count1_since", s)
        db.commit()
    return s


def count1_on(db):
    return str(OS._setting(db, "ots.count1", "off")).strip().lower() in ("on", "1", "yes", "true")


def _exp_hi(ym):
    return (ym[5:7] + "/" + ym[2:4]) if ym else ""


def lines(db):
    s0 = since(db)
    out = {k: [] for k, _l, _c in SECTIONS}
    lots = all_lots(db)
    for r in db.execute("SELECT id, name, cat, qty, expiry, place, cell, counted_at FROM ots_item WHERE active=1 ORDER BY sort, id"):
        sec = section_of(r[2])
        if sec is None:
            continue
        out[sec].append({"id": r[0], "n": r[1], "q": r[3], "e": _exp_hi(r[4]), "p": r[5] or "", "c": r[6] or "",
                         "w": OS.where(r[5], r[6]), "done": bool(r[7] and r[7] >= s0), "l": _lot_view(lots.get(r[0]), r[3])})
    return out


def _shelf_ok(place, cell):
    return any(p == place and (c or "") == (cell or "") for p, c, _l in SHELVES) or (place, cell) in getattr(OS, "SHELF_CELLS", OS.CELLS)


def save_one(db, body, who):
    """One line typed in: its count, its nearest expiry and/or its shelf. Returns the line as it now stands."""
    if not isinstance(body, dict):
        raise ValueError("कुछ नहीं मिला")
    iid = OS._int(body.get("id"), 1, 10 ** 9)
    by_name = not iid
    if not iid:
        sec = body.get("sec") if body.get("sec") in SEC_CAT else "ot"
        iid = OS._new_item(db, body.get("name"), who)
        db.execute("UPDATE ots_item SET cat=? WHERE id=? AND cat=?", (SEC_CAT[sec] if sec != "ot" else NEW_CAT, iid, NEW_CAT))
    r = db.execute("SELECT id, qty, expiry, cat, place, cell FROM ots_item WHERE id=? AND active=1", (iid,)).fetchone()
    if not r:
        raise ValueError("यह चीज़ नहीं मिली")
    if (r[3] or "") == IMPLANT:
        raise ValueError("इम्प्लांट यहाँ नहीं गिने जाते")
    now = OS._now()
    if isinstance(body.get("lots"), list):
        return _save_lots(db, iid, r, body, who, now)
    old_q, old_ex = r[1], r[2]
    sets, vals = [], []
    if "q" in body and body.get("q") not in (None, ""):
        q = OS._int(body.get("q"), 0, 99999)
        if q is None:
            raise ValueError("गिनती सिर्फ़ अंक में")
        sets += ["qty=?", "counted_at=?"]
        vals += [q, now]
        fx = FIXED.get(section_of(r[3]))
        if fx and "shelf" not in body and ((r[4] or None), (r[5] or None)) != fx:
            sets += ["place=?", "cell=?"]
            vals += [fx[0], fx[1]]
        if "exp" not in body:
            body["exp"] = None
    else:
        q = None
    if "exp" in body and body.get("exp") is not None:
        raw = str(body.get("exp") or "").strip()
        if raw:
            ex = OS._month(raw)
            if ex is None:
                raise ValueError("एक्सपायरी ऐसे लिखें: 03/27")
        else:
            ex = old_ex if (q is None or q > 0) else None
        sets.append("expiry=?")
        vals.append(ex)
    if "shelf" in body:
        sp = str(body.get("shelf") or "")
        if sp:
            place, _x, cell = sp.partition(":")
            cell = cell or None
            if not _shelf_ok(place, cell or ""):
                raise ValueError("यह जगह नहीं है")
        else:
            place, cell = None, None
        sets += ["place=?", "cell=?"]
        vals += [place, cell]
    if not sets and not by_name:
        raise ValueError("कुछ नहीं मिला")
    if sets:
        sets += ["updated_at=?", "updated_by=?"]
        vals += [now, who, iid]
        db.execute("UPDATE ots_item SET %s WHERE id=?" % ", ".join(sets), vals)
    if q is not None:
        count_move(db, iid, q, old_q, who)
    if q is not None or ("exp" in body and body.get("exp") is not None):
        _sync_single(db, iid, who, now, q is not None)
    return _answer(db, iid)


FOLD_SECS = 60
REF = "first count"


def _stamp(x):
    """'YYYY-MM-DD HH:MM[:SS]' (the app's clock writes minutes) -> datetime, or None."""
    x = (x or "").strip()
    for f, n in (("%Y-%m-%d %H:%M:%S", 19), ("%Y-%m-%d %H:%M", 16)):
        try:
            return datetime.datetime.strptime(x[:n], f)
        except ValueError:
            continue
    return None


def _secs_between(a, b):
    ta, tb = _stamp(a), _stamp(b)
    return (tb - ta).total_seconds() if (ta and tb) else None


def count_move(db, iid, new_q, old_q, who):
    """S1689: one ots_move row per settled value (F-2501). Returns 'new', 'folded', 'dropped' (a re-type back to where it was)
    or 'none' (a count that changes nothing)."""
    now = OS._now()
    last = db.execute("SELECT id, at, who, kind, delta, qty_after, ref FROM ots_move WHERE item_id=? ORDER BY id DESC LIMIT 1",
                      (iid,)).fetchone()
    if last and last[3] == "count" and (last[2] or "") == (who or "") and (last[6] or "") == REF:
        gap = _secs_between(last[1], now)
        if gap is not None and 0 <= gap <= FOLD_SECS:
            base = (last[5] or 0) - (last[4] or 0)
            delta = (new_q or 0) - base
            if delta == 0:
                db.execute("DELETE FROM ots_move WHERE id=?", (last[0],))
                return "dropped"
            db.execute("UPDATE ots_move SET at=?, delta=?, qty_after=? WHERE id=?", (now, delta, new_q, last[0]))
            return "folded"
    if (new_q or 0) - (old_q or 0) == 0:
        return "none"
    OS._move(db, iid, "count", new_q, old_q, who, REF)
    return "new"


def _answer(db, iid):
    x = db.execute("SELECT qty, expiry, place, cell, counted_at FROM ots_item WHERE id=?", (iid,)).fetchone()
    return {"ok": True, "id": iid, "q": x[0], "e": _exp_hi(x[1]), "p": x[2] or "", "c": x[3] or "", "w": OS.where(x[2], x[3]),
            "done": bool(x[4] and x[4] >= since(db)), "l": _lot_view(all_lots(db).get(iid), x[0])}


def _save_lots(db, iid, r, body, who, now):
    """S1596: a line's count split by expiry -- [{q, e}, ...]. The total becomes the line's count, the nearest expiry its expiry."""
    raw = body.get("lots")
    if len(raw) > LOT_MAX:
        raise ValueError("ज़्यादा से ज़्यादा %d अलग expiry" % LOT_MAX)
    pairs = {}
    for p in raw:
        if not isinstance(p, dict):
            raise ValueError("कुछ नहीं मिला")
        qv, ev = p.get("q"), str(p.get("e") or "").strip()
        if qv in (None, "") and not ev:
            continue
        if qv in (None, ""):
            raise ValueError("हर expiry के साथ उसकी गिनती लिखें")
        n = OS._int(qv, 0, 99999)
        if n is None:
            raise ValueError("गिनती सिर्फ़ अंक में")
        ex = None
        if ev:
            ex = OS._month(ev)
            if ex is None:
                raise ValueError("एक्सपायरी ऐसे लिखें: 03/27")
        pairs[ex] = pairs.get(ex, 0) + n
    if not pairs:
        raise ValueError("कुछ नहीं मिला")
    total = sum(pairs.values())
    if total > 99999:
        raise ValueError("गिनती बहुत बड़ी है")
    old_q, old_ex = r[1], r[2]
    dated = sorted(e for e, n in pairs.items() if e and n > 0)
    if dated:
        ex = dated[0]
    elif list(pairs) == [None] and total > 0:
        ex = old_ex
        if ex:
            pairs = {ex: total}
    else:
        ex = None
    sets, vals = ["qty=?", "counted_at=?", "expiry=?"], [total, now, ex]
    fx = FIXED.get(section_of(r[3]))
    if fx and ((r[4] or None), (r[5] or None)) != fx:
        sets += ["place=?", "cell=?"]
        vals += [fx[0], fx[1]]
    sets += ["updated_at=?", "updated_by=?"]
    vals += [now, who, iid]
    db.execute("UPDATE ots_item SET %s WHERE id=?" % ", ".join(sets), vals)
    _write_lots(db, iid, [(n, e) for e, n in pairs.items() if n > 0], who, now)
    count_move(db, iid, total, old_q, who)
    return _answer(db, iid)


# ------------------------------------------------------------------ the page (staff, Devanagari)
TPL = """<div class=os>
<div class=row style="justify-content:space-between"><b style="font-size:17px">स्टोर गिनती — एक बार</b><span class=sm id=tot></span></div>
<div class=ptabs><a href="{{url_for('ots_count')}}" class="{{'on' if step == 1}}">1 · गिनती और expiry</a><a href="{{url_for('ots_count', step=2)}}" class="{{'on' if step == 2}}">2 · बाकी की जगह{% if loose %} ({{loose}}){% endif %}</a></div>
{% if step == 1 %}<p class=sm>हर चीज़ की गिनती और expiry लिखें (जैसे 03/27) — लिखते ही save होता है ✓। एक ही चीज़ अलग-अलग expiry की हो तो "+ दूसरी expiry" दबाकर हर expiry की गिनती अलग लिखें। शेल्फ चुनना ज़रूरी नहीं: लोहे की अलमारी के ऊपर के तीन शेल्फ 1 · 2 · 3। इम्प्लांट यहाँ नहीं गिने जाते।</p>
{% else %}<p class=sm>जिन चीज़ों की जगह अभी दर्ज नहीं, एक टैप में शेल्फ चुनें।</p>{% endif %}
<div id=alm class=alm role=group aria-label="अलमारी"><span class=sm>आप किस अलमारी पर हैं?</span><div class=row style="gap:6px"><button type=button data-al=main>लोहे वाली</button><button type=button data-al=rack>OT वाली</button></div></div>
<div id=secs></div><div class=sm id=msg></div>
</div>
<style>.os .ln{background:#fff;border-radius:10px;padding:8px 10px;margin:5px 0}.os .ln.done{background:#EEF7F1}.os .ln input{width:72px;font-size:18px;padding:7px;text-align:center}
.os .ln .ex{width:84px}.os .sh{display:flex;gap:5px;flex-wrap:wrap;margin-top:6px}.os .sh button{border:1px solid #1D4E89;background:#fff;color:#1D4E89;border-radius:8px;padding:6px 10px;
font-size:13px;font-weight:700;min-height:34px}.os .sh button.on{background:#1D4E89;color:#fff}.os .st{font-size:13px;min-width:20px;text-align:center}
.os details.sec{background:#F1EEE6;border-radius:12px;padding:6px 8px;margin:8px 0}.os details.sec>summary{font-weight:700;font-size:16px;cursor:pointer;padding:6px 2px}
.os .xp{color:#8A1C12;font-weight:700;font-size:12px}
.os .alm{position:sticky;top:0;z-index:5;background:#F6F4EE;border:1px solid #CFC9BB;border-radius:10px;padding:6px 8px;margin:6px 0}.os .alm button{flex:1;min-height:42px;font-size:16px;font-weight:700;border:2px solid #1D4E89;background:#fff;color:#1D4E89;border-radius:9px}.os .alm button.on{background:#1D4E89;color:#fff}
.os .gw{margin-top:6px}.os .gd{display:grid;grid-template-columns:auto repeat(3,46px);gap:3px;align-items:center;margin-top:3px;width:max-content;
background:#D9D3C5;border:2px solid #8C8577;border-radius:6px;padding:4px}.os .gd .gh{font-size:11px;color:#4A4843;text-align:center;padding:0 3px}
.os .gd button{height:30px;border:1px solid #9C978C;border-radius:4px;background:#fff;padding:0;min-height:0}.os .gd button.on{background:#1D4E89;border-color:#1D4E89}
.os .add{border:1px dashed #1D4E89;background:#fff;color:#1D4E89;border-radius:8px;padding:5px 10px;font-size:13px;font-weight:700;min-height:32px}
.os .rm{border:1px solid #9C978C;background:#fff;color:#8A1C12;border-radius:8px;width:34px;height:34px;padding:0;font-size:15px}.os .tl{font-weight:700}</style>
<script id=ocdata type="application/json">{{data|safe}}</script>
<script>(function(){var D=JSON.parse(document.getElementById('ocdata').textContent),root=document.getElementById('secs'),T={},L={};
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
var now=new Date(),NM=now.getFullYear()*12+now.getMonth();
function expired(e){var m=/^(\\d{1,2})\\/(\\d{2})$/.exec(e||'');if(!m)return false;return (2000+ +m[2])*12+(+m[1]-1)<NM;}
var A="main";try{if(sessionStorage.getItem("ocalm")==="rack")A="rack";}catch(e){}
function shelves(r,k){var f=D.fixed[k];if(f){var on=(r.p===f[0]&&(r.c||'')===f[1]);
  if(D.step===2)return '<div class=sh><button type=button data-sh="'+f[0]+':'+f[1]+'" class="'+(on?'on':'')+'">'+esc(f[2])+'</button></div>';
  return '<div class="sm fx" style="margin-top:4px">जगह: '+esc(f[2])+(on?' \u2713':' (गिनते ही दर्ज)')+'</div>';}
 var h='<div class=gd><span></span>'+D.cols.map(function(c){return '<span class=gh>'+esc(c[1])+'</span>';}).join('');
 D.rows.forEach(function(rw){h+='<span class=gh style="text-align:right">'+esc(rw[1])+'</span>'+D.cols.map(function(c){var cell=c[0]+'-'+rw[0],on=(r.p===A&&r.c===cell);
  return '<button type=button data-sh="'+A+':'+cell+'" class="'+(on?'on':'')+'" aria-label="'+esc(rw[1]+' '+c[1])+'"></button>';}).join('');});
 return '<div class=gw><div class=sm>'+(A==='rack'?'OT वाली अलमारी':'लोहे वाली अलमारी')+' — जगह पर टैप करें'+(r.p&&r.p!==A?' · अभी: '+esc(r.w):'')+'</div>'+h+'</div></div>';}
function lotsOf(r){if(r.done&&r.l&&r.l.length)return r.l.map(function(x){return [x[0]==null?'':String(x[0]),x[1]||''];});
 return [[r.done&&r.q!=null?String(r.q):'',r.e||'']];}
function tot(ls){var t=0;ls.forEach(function(p){var n=parseInt(p[0],10);if(!isNaN(n))t+=n;});return t;}
function lotRow(p,i,r){return '<div class=lw><div class="row lr" style="gap:8px;margin-top:4px"><input type=text inputmode=numeric class=qt placeholder="गिनती" value="'+esc(p[0])+'"><input type=text inputmode=numeric class=ex placeholder="03/27" value="'+esc(p[1])+'">'+
 (i===0?'<span class=sm style="flex:1">'+(r.q!=null&&!r.done?'पिछली '+r.q:'')+'</span>':'<button type=button class=rm aria-label="यह expiry हटाएँ">\\u2715</button><span style="flex:1"></span>')+'</div>'+
 (expired(p[1])?'<span class=xp>एक्सपायर — अलग करें</span>':'')+'</div>';}
function inner(r,ls){return '<div class=lots>'+ls.map(function(p,i){return lotRow(p,i,r);}).join('')+'</div><div class=row style="gap:8px;margin-top:4px">'+
 (ls.length<D.lotmax?'<button type=button class=add>+ दूसरी expiry</button>':'')+'<span class="sm tl">'+(ls.length>1?'कुल '+tot(ls):'')+'</span></div>';}
function split(r){if(!r.l||r.l.length<2)return '';return ' ('+r.l.map(function(x){return x[0]+(x[1]?' · '+esc(x[1]):'');}).join(', ')+')';}
var K='';function row(r){
 if(D.step===2)return '<div class=ln data-id="'+r.id+'"><div class=row style="justify-content:space-between"><b>'+esc(r.n)+'</b><span class=st></span></div><div class=sm>'+(r.q==null?'गिनती नहीं':'गिनती '+r.q+split(r))+(r.e?' · exp '+esc(r.e):'')+'</div>'+shelves(r,K)+'</div>';
 var ls=L[r.id]||(L[r.id]=lotsOf(r));
 return '<div class="ln'+(r.done?' done':'')+'" data-id="'+r.id+'"><div class=row style="justify-content:space-between;gap:6px"><b style="flex:1">'+esc(r.n)+'</b><span class=st>'+(r.done?'\\u2713':'')+'</span></div>'+
 '<div class=lb>'+inner(r,ls)+'</div>'+shelves(r,K)+'</div>';}
function draw(){var all=0,dn=0;root.innerHTML=D.secs.map(function(s){var rs=s.rows;if(D.step===2)rs=rs.filter(function(r){return !r.p;});
  var d=rs.filter(function(r){return r.done;}).length;all+=rs.length;dn+=d;if(D.step===2&&!rs.length)return '';
  K=s.key;return '<details class=sec open data-sec="'+s.key+'"><summary>'+esc(s.label)+' <span class=sm>'+(D.step===1?(d+' / '+rs.length+' हो गए · '+(rs.length-d)+' बाकी'):(rs.length+' बाकी'))+'</span></summary>'+rs.map(row).join('')+
  (D.step===1?'<div class=row style="margin:6px 0"><input type=text class=nw placeholder="+ इस section में नई चीज़ का नाम" style="flex:1;width:auto;text-align:left;font-size:15px"><button type=button class=tick data-nw="'+s.key+'">+</button></div>':'')+'</details>';}).join('')||'<div class=card>सब की जगह दर्ज ✓</div>';
 document.getElementById('tot').textContent=D.step===1?(dn+' / '+all):'';wire();}
function find(id){for(var i=0;i<D.secs.length;i++){for(var j=0;j<D.secs[i].rows.length;j++){if(D.secs[i].rows[j].id==id)return D.secs[i].rows[j];}}return null;}
function mark(el,t,c){var s=el.querySelector('.st');if(s){s.textContent=t;s.style.color=c||'';}}
function send(el,body,tries){var id=el.dataset.id;body.id=+id;mark(el,'\\u2026');
 fetch(D.save,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}).then(function(r){return r.json().then(function(j){return [r.status,j];});})
 .then(function(a){var j=a[1];if(!j.ok){mark(el,'\\u2717','#8A1C12');document.getElementById('msg').textContent=j.error||'save नहीं हुआ';return;}
  var r=find(id);if(r){r.q=j.q;r.e=j.e;r.p=j.p;r.c=j.c;r.done=j.done;r.l=j.l||[];}mark(el,'\\u2713','#17603C');if(j.done)el.classList.add('done');
  if(body.shelf!==undefined){el.querySelectorAll('[data-sh]').forEach(function(b){b.classList.toggle('on',b.dataset.sh===(j.p+':'+j.c));});if(D.step===2&&j.p){el.style.opacity=.5;}}
  var fx=el.querySelector('.fx');if(fx&&j.p)fx.textContent='जगह: '+j.w+' \u2713';upd();})
 .catch(function(){mark(el,'\\u2717','#8A1C12');tries=(tries||0)+1;if(tries<4)setTimeout(function(){send(el,body,tries);},2500*tries);else document.getElementById('msg').textContent='internet नहीं — फिर से लिखें';});}
function upd(){if(D.step!==1)return;var all=0,dn=0;D.secs.forEach(function(s){var d=s.rows.filter(function(r){return r.done;}).length;all+=s.rows.length;dn+=d;
 var sm=root.querySelector('[data-sec="'+s.key+'"] summary .sm');if(sm)sm.textContent=d+' / '+s.rows.length+' हो गए · '+(s.rows.length-d)+' बाकी';});document.getElementById('tot').textContent=dn+' / '+all;}
function fmt(v){v=v.replace(/[^0-9]/g,'').slice(0,4);return v.length>2?v.slice(0,2)+'/'+v.slice(2):v;}
function read(el){return Array.prototype.map.call(el.querySelectorAll('.lr'),function(lr){return [lr.querySelector('.qt').value.trim(),lr.querySelector('.ex').value.trim()];});}
function okx(e){return e===''||/^\\d{2}\\/\\d{2}$/.test(e);}
function go(el){var id=el.dataset.id;if(T[id])clearTimeout(T[id]);T[id]=setTimeout(function(){var ls=read(el);L[id]=ls;var tl=el.querySelector('.tl');if(tl)tl.textContent=ls.length>1?'कुल '+tot(ls):'';
  if(ls.length===1){var b={};if(ls[0][0]!=='')b.q=ls[0][0];if(okx(ls[0][1]))b.exp=ls[0][1];if(b.q===undefined&&(b.exp===undefined||b.exp===''))return;send(el,b);return;}
  var lots=ls.filter(function(p){return p[0]!==''||p[1]!=='';});if(!lots.length)return;
  for(var i=0;i<lots.length;i++){if(lots[i][0]===''||!okx(lots[i][1]))return;}
  send(el,{lots:lots.map(function(p){return {q:p[0],e:p[1]};})});},700);}
function redrawLots(el){var r=find(el.dataset.id);el.querySelector('.lb').innerHTML=inner(r,L[el.dataset.id]);wireLots(el);}
function wireLots(el){el.querySelectorAll('.lr').forEach(function(lr){var qt=lr.querySelector('.qt'),ex=lr.querySelector('.ex');
  qt.addEventListener('input',function(){qt.value=qt.value.replace(/[^0-9]/g,'').slice(0,5);go(el);});
  ex.addEventListener('input',function(){ex.value=fmt(ex.value);var lw=lr.parentNode,tg=lw.querySelector('.xp');if(expired(ex.value)){if(!tg){var s=document.createElement('span');s.className='xp';s.textContent='एक्सपायर — अलग करें';lw.appendChild(s);}}else if(tg){tg.remove();}go(el);});
  var rm=lr.querySelector('.rm');if(rm)rm.onclick=function(){var all=Array.prototype.slice.call(el.querySelectorAll('.lw')),i=all.indexOf(lr.parentNode),ls=read(el);ls.splice(i,1);L[el.dataset.id]=ls;redrawLots(el);go(el);};});
 var ad=el.querySelector('.add');if(ad)ad.onclick=function(){var ls=read(el);ls.push(['','']);L[el.dataset.id]=ls;redrawLots(el);var q=el.querySelectorAll('.qt');if(q.length)q[q.length-1].focus();};}
function wireSh(el){el.querySelectorAll('[data-sh]').forEach(function(b){b.onclick=function(){var v=b.classList.contains('on')?'':b.dataset.sh;send(el,{shelf:v});};});}
function wire(){root.querySelectorAll('.ln').forEach(function(el){if(D.step===1&&el.querySelector('.lb'))wireLots(el);
  wireSh(el);});
 root.querySelectorAll('[data-nw]').forEach(function(b){b.onclick=function(){var inp=b.parentNode.querySelector('.nw'),n=inp.value.trim();if(!n)return;b.disabled=true;
  fetch(D.save,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:n,sec:b.dataset.nw})}).then(function(r){return r.json();}).then(function(j){
  b.disabled=false;if(!j.ok){document.getElementById('msg').textContent=j.error||'';return;}var s=D.secs.filter(function(x){return x.key===b.dataset.nw;})[0];
  if(!find(j.id))s.rows.push({id:j.id,n:n,q:j.q,e:j.e,p:j.p,c:j.c,done:j.done,l:j.l||[]});draw();}).catch(function(){b.disabled=false;});};});}
document.querySelectorAll('#alm [data-al]').forEach(function(b){b.classList.toggle('on',b.dataset.al===A);b.onclick=function(){A=b.dataset.al;try{sessionStorage.setItem('ocalm',A);}catch(e){}
 document.querySelectorAll('#alm [data-al]').forEach(function(x){x.classList.toggle('on',x===b);});
 root.querySelectorAll('.ln').forEach(function(el){var gw=el.querySelector('.gw'),r=find(el.dataset.id);if(!gw||!r)return;var t=document.createElement('div');t.innerHTML=shelves(r,el.closest('[data-sec]').dataset.sec);gw.replaceWith(t.firstChild);wireSh(el);});};});
draw();})();</script>"""


def page_view(orig):
    @functools.wraps(orig)
    def w(*a, **kw):
        db = AR.get_db()
        if OS._role() != "owner" and not count1_on(db):
            return orig(*a, **kw)
        step = 2 if request.args.get("step") == "2" else 1
        ls = lines(db)
        secs = [{"key": k, "label": lab, "rows": sorted(ls[k], key=lambda r: bool(r["done"])) if step == 1 else ls[k]}
                for k, lab, _c in SECTIONS]                          # S1693: the lines still to count first
        loose = sum(1 for s in secs for r in s["rows"] if not r["p"])
        data = {"step": step, "secs": secs, "save": url_for("s1584_save"),
                "rows": GRID_ROWS, "cols": GRID_COLS, "lotmax": LOT_MAX,
                "fixed": {k: [v[0], v[1] or "", OS.where(v[0], v[1])] for k, v in FIXED.items()}}
        return AR.page(OS.CSS + TPL, step=step, loose=loose, data=OS._js(data), flow=AR._flow("स्टोर गिनती", url_for("ots_home")))
    w._s1584 = True
    return w


def save_view():
    db = AR.get_db()
    if OS._role() != "owner" and not count1_on(db):
        return jsonify(ok=False, error="यह अभी बंद है"), 403
    try:
        out = save_one(db, request.get_json(silent=True) or {}, OS._who())
        db.commit()
        return jsonify(out)
    except (ValueError, TypeError) as e:
        db.rollback()
        return jsonify(ok=False, error=str(e)), 400


# ------------------------------------------------------------------ the master list's merges (the parent's S1582)
def repoint(db):
    """A store line linked to a merged master item follows it to the item it was merged into. Returns how many moved."""
    try:
        cols = {r[1] for r in db.execute("PRAGMA table_info(ots_item)")}
        if "lib_item_id" not in cols:
            return 0
        con = sqlite3.connect("file:%s?mode=ro" % LIB_DB, uri=True, timeout=5)
        try:
            m = dict(con.execute("SELECT old_id, new_id FROM otl_merge").fetchall())
        finally:
            con.close()
    except sqlite3.Error:
        return 0
    n = 0
    for old in list(m):
        new, seen = m[old], {old}
        while new in m and new not in seen:
            seen.add(new)
            new = m[new]
        c = db.execute("UPDATE ots_item SET lib_item_id=?, lib_at=?, lib_by=? WHERE lib_item_id=?",
                       (new, OS._now(), "S1584 (merged in the master list)", old)).rowcount
        n += c or 0
    if n:
        db.commit()
    return n


def store_links(db):
    """S1592: the parent's own word on which master item a store line is -- table otl_store_link(ots_key 'ots:<id>', item_id) in
    finance.db, read read-only when it exists. Links only lines with no link of his own. Returns how many were linked."""
    try:
        con = sqlite3.connect("file:%s?mode=ro" % LIB_DB, uri=True, timeout=5)
        try:
            if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='otl_store_link'").fetchone():
                return 0
            pairs = con.execute("SELECT l.ots_key, l.item_id FROM otl_store_link l JOIN otl_item i ON i.id=l.item_id WHERE i.active=1").fetchall()
        finally:
            con.close()
    except sqlite3.Error:
        return 0
    n = 0
    for key, iid in pairs:
        if not (key or "").startswith("ots:") or not key[4:].isdigit():
            continue
        c = db.execute("UPDATE ots_item SET lib_item_id=?, lib_how='auto', lib_at=?, lib_by=? WHERE id=? AND active=1 "
                       "AND COALESCE(lib_how,'') IN ('', 'auto') AND COALESCE(lib_item_id,'')<>?",
                       (iid, OS._now(), "S1592 (the master list says so)", int(key[4:]), iid)).rowcount
        n += c or 0
    if n:
        db.commit()
    return n


def sync_links(db):
    """S1592: the two projects kept in step without anyone opening a page -- merges followed, the master's word taken, names matched."""
    n = repoint(db)
    n += store_links(db)
    ol = sys.modules.get("ot_library_link")
    if ol is not None and getattr(ol, "MOUNTED", False):
        try:
            ol.auto_link(db)
        except Exception as ex:                                      # noqa: BLE001
            print("S1592 auto_link: %s" % ex, file=sys.stderr)
    return n


def _wrap_repoint(v):
    @functools.wraps(v)
    def w(*a, **kw):
        try:
            sync_links(AR.get_db())
        except Exception as ex:                                      # noqa: BLE001
            print("S1592 sync: %s" % ex, file=sys.stderr)
        return v(*a, **kw)
    w._s1584 = True
    return w


_ORIG = {}


def _place_name(p, en=False):
    if p == "sbox":
        return "Suture box" if en else "टाँके का बॉक्स"
    return _ORIG["place_name"](p, en)


def _cell_name(p, c, en=False):
    if p == "main" and c in _SHELF_HI:
        return _SHELF_EN[c] if en else _SHELF_HI[c]
    return _ORIG["cell_name"](p, c, en)


def init(ar):
    global AR, OS, MOUNTED
    if MOUNTED:
        return VERSION
    AR = ar
    OS = sys.modules.get("ot_store")
    if OS is None or not getattr(OS, "MOUNTED", False):
        raise RuntimeError("ot_store is not mounted")
    if "cell_name" not in _ORIG:
        _ORIG["cell_name"] = OS.cell_name
        OS.cell_name = _cell_name
    if "place_name" not in _ORIG:
        _ORIG["place_name"] = OS.place_name
        OS.place_name = _place_name
    app = ar.app
    db = sqlite3.connect(ar.DB_PATH)
    try:
        _lots_table(db)
        db.commit()
        if not db.execute("SELECT value FROM settings WHERE key='ots.count1_since'").fetchone():
            db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('ots.count1_since', ?)", (OS._now(),))
            db.commit()
    except sqlite3.Error as ex:
        print("S1584 since: %s" % ex, file=sys.stderr)
    finally:
        db.close()
    app.add_url_rule("/ot/store/count/one", "s1584_save", OS._gate()(save_view), methods=["POST"])
    vf = app.view_functions
    if "ots_count" in vf and not getattr(vf["ots_count"], "_s1584", False):
        w = OS._gate()(page_view(OS.count_view))
        w._s1584 = True
        vf["ots_count"] = w
    for ep in ("s1577_library", "s1577_counts"):
        if ep in vf and not getattr(vf[ep], "_s1584", False):
            vf[ep] = _wrap_repoint(vf[ep])
    try:
        sw = sys.modules.get("switches")
        if sw is not None and hasattr(sw, "register"):
            sw.register("ots.count1", "OT store — the one-time count page", "Stock & procedure room",
                        "The team's 'स्टोर गिनती' becomes the one-time count: sections (sutures, injections, OT items), how many and "
                        "the expiry typed in, the shelf if they like, then the lines without a place. Implants not counted. "
                        "You have it always.", "off")
    except Exception as _ex:                                         # noqa: BLE001
        print("S1584 switch: %s" % _ex, file=sys.stderr)
    MOUNTED = True
    return VERSION
