#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ot_library_link.py -- S1577_OT_STORE_LIBRARY (the Scan App chat, session 763, 23-Dec-2026). NEW file, this project's.

THE OT SEQUENCE (board messages scanapp_S763_to_parent_ot_sequence 21:3x, parent_S765_to_scanapp_kit1_live 22:2x): the parent's OT
library (/root/finance/ot_library.py, tables otl_* in /root/finance/finance.db; items i0001 ... with stable ids) is THE master list of the
OT's medicines and consumables (D1631). Our OT store keeps the counts. This kit joins the two, read-only on the parent's side:
  - ots_item gets lib_item_id (the library's item id), lib_how ('auto' | 'his' | 'none'), lib_at, lib_by (columns added once).
  - AUTO: a store line whose name, without the words inj / injection / tab / box and without units, is word for word a library item's
    name is linked by itself; the implant and K-wire lines are 'not in the master list' by their group (the library holds medicines and
    consumables only). Nothing else is guessed: every other line waits for him with a suggestion picked (or 'not in the list').
  - HIS PAGE /ot/store/admin/library (the owner): the lines to check first, each with its suggestion chosen in a list he can change, one
    Save; the linked lines and the 'not in the master list' lines below, each changeable. A card on his OT store page says how many wait.
  - THE COUNTS DOOR (kit B of the sequence, read-only, owner and manager logins): GET /ot/store/api/counts ->
      {"ok", "version", "items": [{"item_id", "name", "unit", "have", "nearest_expiry", "places", "lines"}],
       "own": [{"key": "ots:<id>", "name", "cat", "have", "nearest_expiry", "place"}]}   (own = K-wires, implants, lines not in the list)
    so the parent's case pack can say 'in our OT store now'.
It writes only its own four columns of ots_item. The library is opened read-only (mode=ro); it is never written. No number in this file.
"""
import datetime
import functools
import os
import re
import sqlite3
import sys

from flask import abort, jsonify, redirect, render_template_string, request, url_for
from markupsafe import Markup

VERSION = "S1577"
AR = None
OS = None
MOUNTED = False
LIB_DB = os.environ.get("OTS_LIBRARY_DB", "/root/finance/finance.db")
IMPLANT_CAT = "इम्प्लांट और K-wire"
STOP = {"inj", "injection", "tab", "tablet", "box", "the", "of", "iv", "vial", "ampoule", "amp", "bottle", "with", "no"}
UNITS = {"ml", "mg", "g", "l", "cm", "inch", "mcg", "iu"}


# ------------------------------------------------------------------ names
def words(name):
    s = (name or "").lower().replace("\u00d7", "x").replace('"', " inch ")
    s = re.sub(r"\(box\)", " ", s)
    s = re.sub(r"(\d)(ml|mg|gm|g|l|cm|mcg)\b", r"\1 \2", s)
    s = re.sub(r"\b1000\s*ml\b", "1 l", s)
    s = re.sub(r"\b1000\s*mg\b", "1 g", s)
    s = re.sub(r"\bgm\b", "g", s)
    return [w for w in re.split(r"[^a-z0-9.]+", s) if w and w.strip(".") and w not in STOP]


def key(name):
    """The words that must agree for an automatic link: no stop words, no unit words; numbers kept."""
    return tuple(sorted(w.strip(".") for w in words(name) if w not in UNITS))


GENERIC = {"set", "kit", "sheet", "large", "small", "white", "pack", "drape", "no", "no.", "plain", "inch", "gloves", "glove", "syringe", "box"}


def score(a, b):
    A, B = words(a), words(b)
    wa = [w for w in A if not re.fullmatch(r"[\d.]+", w) and w not in UNITS]
    wb = [w for w in B if not re.fullmatch(r"[\d.]+", w) and w not in UNITS]
    if not wa or not wb:
        return 0.0

    def eq(x, y):
        return x == y or (len(x) >= 5 and len(y) >= 5 and (x.startswith(y[:5]) or y.startswith(x[:5])))
    hit = sum(1 for x in wa if x not in GENERIC and any(eq(x, y) for y in wb))
    if not hit:
        return 0.0
    na = {w.strip(".") for w in A if re.fullmatch(r"[\d.]+", w)}
    nb = {w.strip(".") for w in B if re.fullmatch(r"[\d.]+", w)}
    if na and nb and not (na & nb):
        return 0.0                                                   # 7.5 is not 7; 3328 is not 3336
    s = hit / float(max(len(wa), len(wb)))
    if na and nb:
        s += 0.3
    if eq(wa[0], wb[0]):
        s += 0.2
    return s


def suggest(name, items):
    """(item id, sure) -- the closest master item, or ('', False). Sure = close enough to stand chosen; else it is shown, not chosen."""
    best = sorted(((score(name, i["name"]), i["id"]) for i in items), reverse=True)
    if not best or best[0][0] < 0.5:
        return "", False
    top = [i for i in items if i["id"] == best[0][1]][0]["name"]
    return best[0][1], sure(name, top) and (len(best) < 2 or best[1][0] < best[0][0])


def sure(a, b):
    """Close enough to stand chosen: every word of the store name is a word of the master name, and the numbers are the same numbers."""
    A, B = words(a), words(b)
    na = {w.strip(".") for w in A if re.fullmatch(r"[\d.]+", w)}
    nb = {w.strip(".") for w in B if re.fullmatch(r"[\d.]+", w)}
    wa = {w for w in A if not re.fullmatch(r"[\d.]+", w) and w not in UNITS}
    wb = {w for w in B if not re.fullmatch(r"[\d.]+", w) and w not in UNITS}
    return bool(wa) and wa <= wb and na == nb


# ------------------------------------------------------------------ the library (read-only)
def lib_items():
    """The parent's active items, read-only: [{id, name, unit, kind}]. [] when the library cannot be read."""
    try:
        con = sqlite3.connect("file:%s?mode=ro" % LIB_DB, uri=True, timeout=10)
        con.row_factory = sqlite3.Row
        try:
            cols = {r[1] for r in con.execute("PRAGMA table_info(otl_item)")}
            if not {"id", "name"} <= cols:
                return []
            sel = ", ".join(c if c in cols else "'' AS %s" % c for c in ("id", "name", "unit", "kind"))
            act = " WHERE active=1" if "active" in cols else ""
            return [dict(r) for r in con.execute("SELECT %s FROM otl_item%s ORDER BY lower(name)" % (sel, act))]
        finally:
            con.close()
    except sqlite3.Error:
        return []


def lib_version():
    try:
        con = sqlite3.connect("file:%s?mode=ro" % LIB_DB, uri=True, timeout=10)
        try:
            r = con.execute("SELECT MAX(version) FROM otl_change").fetchone()
            return int(r[0] or 0)
        finally:
            con.close()
    except (sqlite3.Error, TypeError, ValueError):
        return 0


# ------------------------------------------------------------------ our side
def ensure(db):
    cols = {r[1] for r in db.execute("PRAGMA table_info(ots_item)")}
    for c in ("lib_item_id", "lib_how", "lib_at", "lib_by"):
        if c not in cols:
            db.execute("ALTER TABLE ots_item ADD COLUMN %s TEXT" % c)
    db.commit()


def _now():
    return (datetime.datetime.utcnow() + datetime.timedelta(minutes=330)).strftime("%Y-%m-%d %H:%M")


def auto_link(db, items=None):
    """Lines never decided: implants and K-wires -> 'none'; a word-for-word name -> 'auto'. Returns (linked, none). His own never moved."""
    items = lib_items() if items is None else items
    if not items:
        return 0, 0
    by = {}
    for i in items:
        by.setdefault(key(i["name"]), []).append(i["id"])
    n_link = n_none = 0
    for r in db.execute("SELECT id, name, cat FROM ots_item WHERE active=1 AND lib_how IS NULL").fetchall():
        if (r["cat"] or "") == IMPLANT_CAT:
            db.execute("UPDATE ots_item SET lib_how='none', lib_item_id=NULL, lib_at=?, lib_by='S1577 (implants and K-wires)' WHERE id=?",
                       (_now(), r["id"]))
            n_none += 1
            continue
        k = key(r["name"])
        hit = by.get(k) if k else None
        if hit and len(hit) == 1:
            db.execute("UPDATE ots_item SET lib_item_id=?, lib_how='auto', lib_at=?, lib_by='S1577 (same name)' WHERE id=?",
                       (hit[0], _now(), r["id"]))
            n_link += 1
    db.commit()
    return n_link, n_none


def counts(db):
    rows = db.execute("SELECT id, name, cat, qty, expiry, place, cell, lib_item_id, lib_how FROM ots_item WHERE active=1").fetchall()
    return {"auto": sum(1 for r in rows if r["lib_how"] == "auto"), "his": sum(1 for r in rows if r["lib_how"] == "his" and r["lib_item_id"]),
            "none": sum(1 for r in rows if r["lib_how"] in ("none",) or (r["lib_how"] == "his" and not r["lib_item_id"])),
            "todo": sum(1 for r in rows if not r["lib_how"]), "all": len(rows)}


# ------------------------------------------------------------------ his page
PAGE_TPL = """<style>.l77{border-collapse:collapse;width:100%;font-size:14px}.l77 td{border-top:1px solid #e6ebf0;padding:6px 6px;vertical-align:middle}
.l77 select{font-size:14px;max-width:100%;min-height:36px}.c77{font-size:12.5px;color:#4a5866}.s77{min-height:44px;padding:0 22px;border-radius:9px;border:0;
background:#2b6e4f;color:#fff;font-size:16px;font-weight:700}details.d77{margin-top:14px}details.d77>summary{cursor:pointer;font-size:15px;font-weight:600}</style>
<h2 style="margin-bottom:4px">OT store — link to the OT master list</h2>
<p class=c77 style="margin-top:0">The master list is the parent's OT order-set library ({{nlib}} items{% if ver %}, version {{ver}}{% endif %}). Linking says which
of your store lines is which master item, so the case pack can show what the OT store holds. Counts and places stay here.</p>
<p style="font-size:14px"><b>{{c.auto + c.his}}</b> linked ({{c.auto}} by the same name, {{c.his}} by you) · <b>{{c.none}}</b> not in the master list
(implants and K-wires by their group) · <b style="color:{{'#8a3b12' if c.todo else '#2b6e4f'}}">{{c.todo}}</b> to check</p>
{% if not nlib %}<p style="color:#8a2626">The master list cannot be read just now — nothing can be linked. Nothing has changed.</p>{% endif %}
<form method=post action="{{url_for('s1577_library_post')}}">
{% if todo %}<p style="margin:10px 0 4px"><b>To check — {{todo|length}} lines.</b> <span class=c77>Where the names are near-identical the match is already chosen; where they are only close, the closest
is named under the line — tap “Use it” if it is right. Lines with no likely match are set to “not in the master list”. Change any that is wrong, then Save once.</span></p>
<table class=l77>{% for r in todo %}<tr><td style="width:42%"><b>{{r.name}}</b><div class=c77>{{r.cat or ''}}{% if r.qty is not none %} · have {{r.qty}}{% endif %}</div></td>
<td><select name="link_{{r.id}}" data-v="{{(r.sug if r.sure else '') if r.sug else 'none'}}" data-und=1></select>{% if r.sug and not r.sure %}<div class=c77>Closest: <b>{{libname[r.sug]}}</b> <button type=button style="min-height:32px;margin-left:6px" onclick="var s=this.closest('td').querySelector('select');s.value='{{r.sug}}';this.textContent='✓ chosen'">Use it</button></div>{% endif %}</td></tr>{% endfor %}</table>{% else %}
<p style="color:#2b6e4f">Nothing to check.</p>{% endif %}
<details class=d77><summary>Linked — {{linked|length}} lines (change any)</summary><table class=l77>{% for r in linked %}<tr><td style="width:42%">{{r.name}}
<div class=c77>{{'same name' if r.lib_how == 'auto' else 'by you'}}</div></td><td><select name="link_{{r.id}}" data-v="{{r.lib_item_id}}"></select></td></tr>{% endfor %}</table></details>
<details class=d77><summary>Not in the master list — {{notin|length}} lines (change any){% if nimp %} · the {{nimp}} implant and K-wire lines are kept only here{% endif %}</summary><table class=l77>{% for r in notin %}<tr><td style="width:42%">{{r.name}}
<div class=c77>{{r.cat or ''}}</div></td><td><select name="link_{{r.id}}" data-v="none"></select></td></tr>{% endfor %}</table></details>
<p style="position:sticky;bottom:0;background:#fff;padding:10px 0;margin:12px 0 0"><button class=s77 type=submit>Save</button>
<span class=c77>Only what you change is saved; your choices are never changed by the system.</span></p></form>
<select id=lib77 hidden><option value="">— not decided —</option><option value="none">— not in the master list —</option>{% for i in lib %}<option value="{{i.id}}">{{i.name}}{% if i.unit %} ({{i.unit}}){% endif %}</option>{% endfor %}</select>
<script>(function(){var t=document.getElementById('lib77');Array.prototype.forEach.call(document.querySelectorAll('select[data-v]'),function(s){
for(var i=0;i<t.options.length;i++){if(i==0&&!s.getAttribute('data-und')){continue;}s.appendChild(t.options[i].cloneNode(true));}s.value=s.getAttribute('data-v')||'none';});})();</script>"""


def page_view():
    db = AR.get_db()
    ensure(db)
    items = lib_items()
    auto_link(db, items)
    known = {i["id"] for i in items}
    rows = [dict(r) for r in db.execute("SELECT id, name, cat, qty, lib_item_id, lib_how FROM ots_item WHERE active=1 ORDER BY sort, id")]
    todo, linked, none = [], [], []
    for r in rows:
        if not r["lib_how"]:
            r["sug"], r["sure"] = suggest(r["name"], items)
            todo.append(r)
        elif r["lib_item_id"] and r["lib_item_id"] in known:
            linked.append(r)
        elif r["lib_item_id"]:
            r["lib_how"] = None
            r["sug"], r["sure"] = "", False
            todo.append(r)                                           # linked to an item the master list no longer has
        elif (r["cat"] or "") != IMPLANT_CAT:
            none.append(r)
    nimp = sum(1 for r in rows if (r["cat"] or "") == IMPLANT_CAT)
    return AR.page(PAGE_TPL, c=counts(db), todo=todo, linked=linked, notin=none, lib=items, nlib=len(items), ver=lib_version(), nimp=nimp, libname={i["id"]: i["name"] for i in items},
                   flow=AR._flow("OT store — master list", url_for("ots_admin")))


def page_post():
    db = AR.get_db()
    ensure(db)
    items = {i["id"] for i in lib_items()}
    if not items:
        abort(503)
    who = (AR.current_user() or {})["display_name"] if AR.current_user() else ""
    cur = {r["id"]: (r["lib_item_id"], r["lib_how"]) for r in db.execute("SELECT id, lib_item_id, lib_how FROM ots_item WHERE active=1")}
    n = 0
    for k, v in request.form.items():
        m = re.fullmatch(r"link_(\d+)", k)
        if not m or int(m.group(1)) not in cur or v == "":
            continue
        iid = int(m.group(1))
        new = None if v == "none" else (v if v in items else False)
        if new is False:
            continue
        old_id, old_how = cur[iid]
        if old_how and (old_id or None) == new:
            continue
        db.execute("UPDATE ots_item SET lib_item_id=?, lib_how='his', lib_at=?, lib_by=? WHERE id=?", (new, _now(), who, iid))
        n += 1
    db.commit()
    return redirect(url_for("s1577_library") + "?saved=%d" % n)


# ------------------------------------------------------------------ the counts door
def counts_view():
    u = AR.current_user()
    if not u:
        abort(401)
    if u["role"] not in ("owner", "manager"):
        abort(403)
    db = AR.get_db()
    ensure(db)
    lib = {i["id"]: i for i in lib_items()}
    out, own = {}, []
    for r in db.execute("SELECT id, name, cat, qty, expiry, place, cell, lib_item_id FROM ots_item WHERE active=1 ORDER BY sort, id"):
        place = " ".join(x for x in (r["place"], r["cell"]) if x)
        if r["lib_item_id"] and r["lib_item_id"] in lib:
            i = lib[r["lib_item_id"]]
            o = out.setdefault(i["id"], {"item_id": i["id"], "name": i["name"], "unit": i.get("unit") or "", "have": 0,
                                         "nearest_expiry": "", "places": [], "lines": []})
            o["have"] += int(r["qty"] or 0)
            if r["expiry"] and (r["qty"] or 0) > 0 and (not o["nearest_expiry"] or r["expiry"] < o["nearest_expiry"]):
                o["nearest_expiry"] = r["expiry"]
            if place and place not in o["places"]:
                o["places"].append(place)
            o["lines"].append(r["name"])
        else:
            own.append({"key": "ots:%d" % r["id"], "name": r["name"], "cat": r["cat"] or "", "have": int(r["qty"] or 0),
                        "nearest_expiry": r["expiry"] or "", "place": place})
    return jsonify(ok=True, version=VERSION, library_version=lib_version(), items=sorted(out.values(), key=lambda x: x["item_id"]), own=own)


# ------------------------------------------------------------------ his OT store page: one card
def _card():
    try:
        db = AR.get_db()
        ensure(db)
        c = counts(db)
        return ('<div id=s1577card style="border:1px solid %s;background:%s;border-radius:10px;padding:10px 12px;margin:10px 0;font-size:14px">'
                '<b>OT master list:</b> %d linked · %d not in the list · <b>%d to check</b> — <a href="%s">%s</a></div>'
                % ("#e8c77a" if c["todo"] else "#9cc5a6", "#fff4dc" if c["todo"] else "#eaf3ec", c["auto"] + c["his"], c["none"], c["todo"],
                   url_for("s1577_library"), "check the links" if c["todo"] else "see the links"))
    except Exception as ex:                                          # noqa: BLE001
        print("S1577 card: %s" % ex, file=sys.stderr)
        return ""


def _wrap_admin(v):
    @functools.wraps(v)
    def w(*a, **kw):
        rv = v(*a, **kw)
        try:
            u = AR.current_user()
            if not u or u["role"] != "owner":
                return rv
            mark = "<p style=\"margin-top:12px\"><b>Kits — one of each kept ready</b>"
            card = _card()
            if not card:
                return rv
            if isinstance(rv, str) and mark in rv:
                return rv.replace(mark, card + mark, 1)
            if hasattr(rv, "get_data"):
                t = rv.get_data(as_text=True)
                if mark in t:
                    rv.set_data(t.replace(mark, card + mark, 1))
        except Exception as ex:                                      # noqa: BLE001
            print("S1577 admin wrap: %s" % ex, file=sys.stderr)
        return rv
    w._s1577 = True
    return w


def init(ar):
    global AR, OS, MOUNTED
    if MOUNTED:
        return VERSION
    AR = ar
    OS = sys.modules.get("ot_store")
    if OS is None or not getattr(OS, "MOUNTED", False):
        raise RuntimeError("ot_store is not mounted")
    app = ar.app
    try:
        db = sqlite3.connect(ar.DB_PATH)
        db.row_factory = sqlite3.Row
        try:
            ensure(db)
        finally:
            db.close()
    except sqlite3.Error as ex:
        print("S1577 ensure: %s" % ex, file=sys.stderr)
    app.add_url_rule("/ot/store/admin/library", "s1577_library", OS._gate(owner_only=True)(page_view))
    app.add_url_rule("/ot/store/admin/library", "s1577_library_post", OS._gate(owner_only=True)(page_post), methods=["POST"])
    app.add_url_rule("/ot/store/api/counts", "s1577_counts", counts_view)
    v = app.view_functions.get("ots_admin")
    if v is not None and not getattr(v, "_s1577", False):
        app.view_functions["ots_admin"] = _wrap_admin(v)
    MOUNTED = True
    return VERSION
