"""ot_library.py -- S1575_OT_LIBRARY (the parent, S765, 23-Dec-2026; D1636: his screens OK'd 21:1x IST,
https://claude.ai/artifact/6oNfSN16hUVECUYHP9M7cM, 'OT library' pages 5-8; his word: build).

THE OT ORDER-SET LIBRARY, kit 1 of 3. One place for what the case pack prints about an operation: the items (written once, with the
brand each kind of patient gets and 'in our store'), the OT lists (base . GA . viral . by operation . the THR infiltration pack), the
kits (OT, admission, day 1, day 2), before surgery (investigations, pre-op orders, the THR checklist), the ward after the operation,
the discharge sets with a Hindi line under each medicine, the vendor sets, emergency. Four kinds of patient everywhere: TPA . Paying .
Package . Ayushman. Seeded ONCE from his rulings page (ot_library_seed.py); after that it is what he edits here.

  /finance/ot                  his edit page (his login only): laptop as screens 6-8 (side menu), phone as screen 5.
  /finance/ot/api/state        the page's data (his login only)
  /finance/ot/api/do  (POST)   his edits (his login only). Two taps for a removal; never a confirm().
  /finance/ot/api/library      THE SCAN APP'S READ DOOR (board: parent_S764_to_scanapp_ot_library_door, scanapp_S763_to_parent_ot_sequence)
                               owner or manager logins, read only:
                               {ok, version, updated_at, changed_ids, kits:[{id,name,used_for,updated_at,items:[{item_id,name,qty,unit,
                               kind,updated_at}]}], brands:[{item_id,generic,kind,unit,brand_tpa_paying,brand_package,store_brand,
                               updated_at}], vendor_sets:[{id,operation,vendor,updated_at,items:[text]}]}. ?since=<version> -> the ids
                               changed after that version. library_doc(con) gives the same on the server (the Scan App may import this
                               file read-only by path, as renewals_one is read).
Nothing in the case pack changes in this kit (K2: its OT tab reads from here; K3: pre-op and discharge). The Scan App's OT store reads
the kits and brands from here and never writes (D1631). Tables otl_* in finance.db; nothing else is written. Mounted by one guarded
block at the end of aaj_kaam.py (no finance_app.py edit). Off: delete /root/finance/_off/S1575 to turn on again -- with that file
present every route answers 404 and nothing is written.
"""
import datetime as dt
import json
import os
import re
import sqlite3
import sys

HOME = "/finance/ot"
PATHS = (HOME, HOME + "/api/state", HOME + "/api/do", HOME + "/api/library")
OFF = os.environ.get("S1575_OFF", "/root/finance/_off/S1575")
OWNER = "manoj"
KINDS = ("TPA", "Paying", "Package", "Ayushman")
FORMS = ("injection", "tablet", "spray", "fluid", "consumable")
ITEM_KINDS = ("medicine", "consumable", "implant", "K-wire")
UNITS = ("strip", "vial", "ampoule", "bottle", "piece", "box")
# set kind -> (section on his page, shape of its lines)
SET_KINDS = {
    "base": ("ops", "four"), "ga": ("ops", "four"), "viral": ("ops", "four"), "op": ("ops", "four"), "infil": ("ops", "four"),
    "kit": ("kits", "kit"),
    "invest": ("before", "four"), "preop": ("before", "four"), "check": ("before", "list"),
    "ward": ("ward", "four"),
    "discharge": ("discharge", "discharge"),
    "vendor": ("vendor", "list"),
    "emergency": ("emergency", "four"),
}
NEW_ALLOWED = ("op", "kit", "discharge", "vendor")          # the kinds he can create, copy and remove (screens 7, 8)
MAX_TEXT = 400


class Say(Exception):
    """A refusal in plain words, shown on his page."""


def now_ist():
    return (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d %H:%M:%S")


def rows(con, sql, args=()):
    cur = con.execute(sql, args)
    names = [d[0] for d in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def one(con, sql, args=()):
    r = rows(con, sql, args)
    return r[0] if r else None


def clean(v, n=MAX_TEXT):
    s = re.sub(r"\s+", " ", str(v if v is not None else "")).strip()
    return s[:n]


# ------------------------------------------------------------------------------------------------------------------- the store
SCHEMA = """
CREATE TABLE IF NOT EXISTS otl_meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS otl_item (id TEXT PRIMARY KEY, name TEXT NOT NULL, generic TEXT DEFAULT '', form TEXT DEFAULT 'consumable',
  kind TEXT DEFAULT 'consumable', unit TEXT DEFAULT 'piece', brand_tpa TEXT DEFAULT '', brand_package TEXT DEFAULT '',
  store_brand INTEGER DEFAULT 0, active INTEGER DEFAULT 1, created_at TEXT, updated_at TEXT, updated_by TEXT DEFAULT '');
CREATE UNIQUE INDEX IF NOT EXISTS otl_item_name ON otl_item (lower(name));
CREATE TABLE IF NOT EXISTS otl_item_hist (id INTEGER PRIMARY KEY AUTOINCREMENT, item_id TEXT, field TEXT, old TEXT, new TEXT,
  by_whom TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS otl_set (id TEXT PRIMARY KEY, kind TEXT NOT NULL, name TEXT NOT NULL, note TEXT DEFAULT '',
  operation TEXT DEFAULT '', vendor TEXT DEFAULT '', used_for TEXT DEFAULT '', days TEXT DEFAULT '', advice TEXT DEFAULT '',
  pos INTEGER DEFAULT 0, active INTEGER DEFAULT 1, updated_at TEXT, updated_by TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS otl_line (id INTEGER PRIMARY KEY AUTOINCREMENT, set_id TEXT NOT NULL, pos INTEGER, item_id TEXT,
  note TEXT DEFAULT '', q1 TEXT DEFAULT '', q2 TEXT DEFAULT '', q3 TEXT DEFAULT '', q4 TEXT DEFAULT '', qty TEXT DEFAULT '',
  freq TEXT DEFAULT '', hindi TEXT DEFAULT '', hindi_ok INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS otl_line_set ON otl_line (set_id, pos);
CREATE TABLE IF NOT EXISTS otl_change (version INTEGER PRIMARY KEY, at TEXT, by_whom TEXT, what TEXT, ids TEXT);
"""


def ensure(con):
    """The tables, and the first contents once (his rulings page). Safe to call on every request."""
    have = one(con, "SELECT count(*) AS n FROM sqlite_master WHERE type='table' AND name IN "
                    "('otl_meta','otl_item','otl_item_hist','otl_set','otl_line','otl_change')")
    if not have or have["n"] < 6:
        con.executescript(SCHEMA)
    if one(con, "SELECT value FROM otl_meta WHERE key='seeded'"):
        return False
    _seed(con)
    con.commit()
    return True


def _seed(con):
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import ot_library_seed as S                                              # noqa: PLC0415
    at = now_ist()
    ids = {}
    for n, (name, v) in enumerate(S.ITEMS.items(), 1):
        iid = "i%04d" % n
        ids[name] = iid
        con.execute("INSERT INTO otl_item (id,name,generic,form,kind,unit,brand_tpa,brand_package,store_brand,active,created_at,updated_at,"
                    "updated_by) VALUES (?,?,?,?,?,?,?,?,?,1,?,?,'seed')",
                    (iid, name, v["generic"] or name, v["form"], v["kind"], v["unit"], v["tpa"], v["pkg"], v["store"], at, at))
    pos = 0
    for s in S.SETS:
        pos += 10
        shape = SET_KINDS[s["kind"]][1]
        con.execute("INSERT INTO otl_set (id,kind,name,note,operation,vendor,used_for,days,advice,pos,active,updated_at,updated_by) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,1,?,'seed')",
                    (s["id"], s["kind"], s["name"], s.get("note", ""), s.get("operation", ""), s.get("vendor", ""),
                     s.get("used_for", ""), s.get("days", ""), s.get("advice", ""), pos, at))
        for p, (item, note, cells) in enumerate(s["lines"], 1):
            iid = ids[item] if item else None
            if item and iid is None:
                raise RuntimeError("seed: no item %r" % item)
            q = list(cells) if shape == "four" else ["", "", "", ""]
            qty = cells if shape == "kit" else ""
            con.execute("INSERT INTO otl_line (set_id,pos,item_id,note,q1,q2,q3,q4,qty) VALUES (?,?,?,?,?,?,?,?,?)",
                        (s["id"], p, iid, note, q[0], q[1], q[2], q[3], qty))
    for sid, name, days, advice, lines in S.DISCHARGE:
        pos += 10
        con.execute("INSERT INTO otl_set (id,kind,name,note,days,advice,pos,active,updated_at,updated_by) "
                    "VALUES (?,?,?,?,?,?,?,1,?,'seed')", (sid, "discharge", name, "", days, advice, pos, at))
        for p, (item, note, freq, qty) in enumerate(lines, 1):
            if sid == "dis_injury" and item in S.HINDI_SEEN:
                hindi, ok = S.HINDI_SEEN[item], 1
            else:
                hindi, ok = S.hindi_draft(item, freq, S.ITEMS[item]["form"])
            con.execute("INSERT INTO otl_line (set_id,pos,item_id,note,qty,freq,hindi,hindi_ok) VALUES (?,?,?,?,?,?,?,?)",
                        (sid, p, ids[item], note, qty, freq, hindi, ok))
    con.execute("INSERT OR REPLACE INTO otl_meta (key,value) VALUES ('seeded',?)", (at,))
    con.execute("INSERT OR REPLACE INTO otl_meta (key,value) VALUES ('version','1')")
    con.execute("INSERT INTO otl_change (version,at,by_whom,what,ids) VALUES (1,?,'seed','first contents from the rulings page',?)",
                (at, json.dumps(sorted(ids.values()) + [s["id"] for s in S.SETS] + [d[0] for d in S.DISCHARGE])))


def version(con):
    r = one(con, "SELECT value FROM otl_meta WHERE key='version'")
    return int(r["value"]) if r else 0


def _bump(con, login, what, ids):
    v = version(con) + 1
    con.execute("INSERT OR REPLACE INTO otl_meta (key,value) VALUES ('version',?)", (str(v),))
    con.execute("INSERT INTO otl_change (version,at,by_whom,what,ids) VALUES (?,?,?,?,?)",
                (v, now_ist(), login, what[:200], json.dumps(sorted(set(i for i in ids if i)))))
    return v


# ------------------------------------------------------------------------------------------------------------------- reading
def _items(con, active_only=False):
    return rows(con, "SELECT * FROM otl_item %s ORDER BY lower(name)" % ("WHERE active=1" if active_only else ""))


def _sets(con):
    return rows(con, "SELECT * FROM otl_set WHERE active=1 ORDER BY pos, name")


def _lines(con, set_id):
    return rows(con, "SELECT * FROM otl_line WHERE set_id=? ORDER BY pos, id", (set_id,))


def print_name(item, kind):
    """What prints for a kind of patient: TPA and Paying the TPA brand; Package and Ayushman the package brand (or, with 'in our store',
    the store's brand that day -- the Scan App's counts, a later kit); the name when no brand is written."""
    if kind in ("TPA", "Paying"):
        return item.get("brand_tpa") or item.get("name")
    return item.get("brand_package") or item.get("brand_tpa") or item.get("name")


def state(con):
    items = _items(con)
    byid = {i["id"]: i for i in items}
    used = {}
    sets = []
    for s in _sets(con):
        ls = []
        for ln in _lines(con, s["id"]):
            it = byid.get(ln["item_id"]) if ln["item_id"] else None
            if it:
                used.setdefault(it["id"], set()).add(s["name"])
            ls.append({"id": ln["id"], "item_id": ln["item_id"] or "", "item": it["name"] if it else "", "note": ln["note"] or "",
                       "q": [ln["q1"], ln["q2"], ln["q3"], ln["q4"]], "qty": ln["qty"] or "", "freq": ln["freq"] or "",
                       "hindi": ln["hindi"] or "", "hindi_ok": bool(ln["hindi_ok"])})
        sec, shape = SET_KINDS.get(s["kind"], ("ops", "four"))
        sets.append({"id": s["id"], "kind": s["kind"], "section": sec, "shape": shape, "name": s["name"], "note": s["note"] or "",
                     "operation": s["operation"] or "", "vendor": s["vendor"] or "", "used_for": s["used_for"] or "",
                     "days": s["days"] or "", "advice": s["advice"] or "", "updated_at": s["updated_at"] or "",
                     "can_remove": s["kind"] in NEW_ALLOWED, "lines": ls})
    out_items = []
    for i in items:
        out_items.append({"id": i["id"], "name": i["name"], "generic": i["generic"] or "", "form": i["form"], "kind": i["kind"],
                          "unit": i["unit"], "brand_tpa": i["brand_tpa"] or "", "brand_package": i["brand_package"] or "",
                          "store_brand": bool(i["store_brand"]), "active": bool(i["active"]), "updated_at": i["updated_at"] or "",
                          "used_in": sorted(used.get(i["id"], ()))})
    hist = rows(con, "SELECT h.item_id, i.name, h.field, h.old, h.new, h.by_whom, h.at FROM otl_item_hist h LEFT JOIN otl_item i "
                     "ON i.id=h.item_id ORDER BY h.id DESC LIMIT 60")
    return {"ok": True, "version": version(con), "kinds": list(KINDS), "forms": list(FORMS), "item_kinds": list(ITEM_KINDS),
            "units": list(UNITS), "items": out_items, "sets": sets, "hist": hist}


def library_doc(con, since=None):
    """THE READ DOOR's document (the Scan App). Field names fixed by the board line of 23-Dec 21:5x; a change is a board line first."""
    ensure(con)
    items = _items(con)
    byid = {i["id"]: i for i in items}
    v = version(con)
    last = one(con, "SELECT at, ids FROM otl_change ORDER BY version DESC LIMIT 1")
    if since is not None:
        changed = set()
        for r in rows(con, "SELECT ids FROM otl_change WHERE version>?", (int(since),)):
            changed.update(json.loads(r["ids"] or "[]"))
        changed = sorted(changed)
    else:
        changed = json.loads(last["ids"]) if last else []
    kits = []
    vendor = []
    for s in _sets(con):
        if s["kind"] == "kit":
            its = []
            for ln in _lines(con, s["id"]):
                it = byid.get(ln["item_id"])
                if not it:
                    continue
                its.append({"item_id": it["id"], "name": it["name"], "qty": ln["qty"] or "", "unit": it["unit"], "kind": it["kind"],
                            "updated_at": it["updated_at"] or ""})
            kits.append({"id": s["id"], "name": s["name"], "used_for": s["used_for"] or "", "updated_at": s["updated_at"] or "",
                         "items": its})
        elif s["kind"] == "vendor":
            vendor.append({"id": s["id"], "operation": s["operation"] or s["name"], "vendor": s["vendor"] or "",
                           "updated_at": s["updated_at"] or "",
                           "items": [ln["note"] for ln in _lines(con, s["id"]) if ln["note"]]})
    brands = [{"item_id": i["id"], "generic": i["generic"] or i["name"], "name": i["name"], "kind": i["kind"], "unit": i["unit"],
               "brand_tpa_paying": i["brand_tpa"] or "", "brand_package": i["brand_package"] or "", "store_brand": bool(i["store_brand"]),
               "updated_at": i["updated_at"] or ""} for i in items if i["active"]]
    return {"ok": True, "version": v, "updated_at": last["at"] if last else "", "changed_ids": changed, "kits": kits, "brands": brands,
            "vendor_sets": vendor}


# ------------------------------------------------------------------------------------------------------------------- his edits
def _item_by_name(con, name):
    return one(con, "SELECT * FROM otl_item WHERE lower(name)=lower(?)", (name,))


def _new_item_id(con):
    r = one(con, "SELECT max(CAST(substr(id,2) AS INTEGER)) AS n FROM otl_item WHERE id LIKE 'i%'")
    return "i%04d" % ((r["n"] or 0) + 1)


def _make_item(con, login, name, form="consumable", kind="consumable", unit="piece"):
    at = now_ist()
    iid = _new_item_id(con)
    con.execute("INSERT INTO otl_item (id,name,generic,form,kind,unit,active,created_at,updated_at,updated_by) VALUES (?,?,?,?,?,?,1,?,?,?)",
                (iid, name, name, form, kind, unit, at, at, login))
    con.execute("INSERT INTO otl_item_hist (item_id,field,old,new,by_whom,at) VALUES (?,?,?,?,?,?)", (iid, "added", "", name, login, at))
    return iid


def item_save(con, login, b):
    name = clean(b.get("name"), 120)
    if not name:
        raise Say("Write the item's name.")
    form = b.get("form") if b.get("form") in FORMS else "consumable"
    kind = b.get("kind") if b.get("kind") in ITEM_KINDS else ("consumable" if form == "consumable" else "medicine")
    unit = b.get("unit") if b.get("unit") in UNITS else "piece"
    new = {"name": name, "generic": clean(b.get("generic"), 160) or name, "form": form, "kind": kind, "unit": unit,
           "brand_tpa": clean(b.get("brand_tpa"), 160), "brand_package": clean(b.get("brand_package"), 160),
           "store_brand": 1 if b.get("store_brand") else 0}
    iid = clean(b.get("id"), 12)
    at = now_ist()
    other = _item_by_name(con, name)
    if not iid:
        if other:
            raise Say("'%s' is already in the list." % other["name"])
        iid = _make_item(con, login, name, form, kind, unit)
        old = one(con, "SELECT * FROM otl_item WHERE id=?", (iid,))
        created = True
    else:
        old = one(con, "SELECT * FROM otl_item WHERE id=?", (iid,))
        if not old:
            raise Say("That item is no longer in the list. Open the page again.")
        if other and other["id"] != iid:
            raise Say("'%s' is already in the list." % other["name"])
        created = False
    changed = ["added"] if created else []
    for f, v in new.items():
        if str(old[f] if old[f] is not None else "") != str(v):
            changed.append(f)
            if created:
                continue
            con.execute("INSERT INTO otl_item_hist (item_id,field,old,new,by_whom,at) VALUES (?,?,?,?,?,?)",
                        (iid, f, str(old[f] if old[f] is not None else ""), str(v), login, at))
    if changed and changed != ["added"]:
        con.execute("UPDATE otl_item SET name=?,generic=?,form=?,kind=?,unit=?,brand_tpa=?,brand_package=?,store_brand=?,updated_at=?,"
                    "updated_by=? WHERE id=?", (new["name"], new["generic"], form, kind, unit, new["brand_tpa"], new["brand_package"],
                                                new["store_brand"], at, login, iid))
    return iid, changed


def item_remove(con, login, b):
    iid = clean(b.get("id"), 12)
    it = one(con, "SELECT * FROM otl_item WHERE id=?", (iid,))
    if not it:
        raise Say("That item is no longer in the list.")
    where = rows(con, "SELECT DISTINCT s.name FROM otl_line l JOIN otl_set s ON s.id=l.set_id WHERE l.item_id=? AND s.active=1", (iid,))
    if where:
        raise Say("'%s' is still on: %s. Take it off there first." % (it["name"], ", ".join(w["name"] for w in where)))
    at = now_ist()
    con.execute("UPDATE otl_item SET active=0, updated_at=?, updated_by=? WHERE id=?", (at, login, iid))
    con.execute("INSERT INTO otl_item_hist (item_id,field,old,new,by_whom,at) VALUES (?,?,?,?,?,?)", (iid, "removed", it["name"], "", login, at))
    return iid


def _set_id(con, kind, name):
    base = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")[:30] or "set"
    sid = "%s_%s" % (kind, base)
    n = 1
    while one(con, "SELECT 1 AS x FROM otl_set WHERE id=?", (sid,)):
        n += 1
        sid = "%s_%s_%d" % (kind, base, n)
    return sid


def set_save(con, login, b):
    """One set and all its lines, as on his screen. A line naming an item not in the list adds the item (said back to him)."""
    sid = clean(b.get("id"), 60)
    at = now_ist()
    added = []
    if sid:
        s = one(con, "SELECT * FROM otl_set WHERE id=? AND active=1", (sid,))
        if not s:
            raise Say("That list is no longer there. Open the page again.")
        kind = s["kind"]
    else:
        kind = b.get("kind")
        if kind not in NEW_ALLOWED:
            raise Say("A new list of that kind cannot be made here.")
        s = None
    shape = SET_KINDS[kind][1]
    name = clean(b.get("name"), 80) or (s["name"] if s else "")
    if not name:
        raise Say("Give the list a name.")
    dup = one(con, "SELECT id FROM otl_set WHERE kind=? AND lower(name)=lower(?) AND active=1 AND id<>?", (kind, name, sid or ""))
    if dup:
        raise Say("There is already a list called '%s'." % name)
    fields = {"name": name, "note": clean(b.get("note"), 400) if "note" in b else (s["note"] if s else ""),
              "operation": clean(b.get("operation"), 80) if "operation" in b else (s["operation"] if s else ""),
              "vendor": clean(b.get("vendor"), 80) if "vendor" in b else (s["vendor"] if s else ""),
              "used_for": b.get("used_for") if b.get("used_for") in ("package_ayushman", "ticked") else (s["used_for"] if s else ""),
              "days": clean(b.get("days"), 10) if "days" in b else (s["days"] if s else ""),
              "advice": clean(b.get("advice"), 400) if "advice" in b else (s["advice"] if s else "")}
    if kind == "kit" and not fields["used_for"]:
        fields["used_for"] = "package_ayushman"
    if kind == "vendor" and not fields["operation"]:
        raise Say("Write the operation this set comes with.")
    lines_in = b.get("lines")
    if not isinstance(lines_in, list):
        raise Say("That did not work. Open the page again.")
    if len(lines_in) > 200:
        raise Say("Too many lines in one list.")
    clean_lines = []
    ids = set()
    for ln in lines_in:
        if not isinstance(ln, dict):
            continue
        item = clean(ln.get("item"), 120)
        note = clean(ln.get("note"), 300)
        iid = None
        if shape in ("kit", "discharge") or (shape == "four" and item):
            if not item:
                if shape in ("kit", "discharge") and not note:
                    continue
                if shape in ("kit", "discharge"):
                    raise Say("Every line needs an item from the list (or a new name).")
            it = _item_by_name(con, item)
            if not it:
                form = "tablet" if shape == "discharge" else "consumable"
                iid = _make_item(con, login, item, form, "medicine" if form == "tablet" else "consumable", "strip" if form == "tablet" else "piece")
                added.append(item)
            else:
                iid = it["id"]
                if not it["active"]:
                    con.execute("UPDATE otl_item SET active=1, updated_at=?, updated_by=? WHERE id=?", (at, login, iid))
            ids.add(iid)
        elif not note:
            continue
        q = ln.get("q") if isinstance(ln.get("q"), list) else []
        q = [clean(x, 120) for x in (q + ["", "", "", ""])[:4]]
        hindi = clean(ln.get("hindi"), 300)
        clean_lines.append((iid, note, q, clean(ln.get("qty"), 20), clean(ln.get("freq"), 40), hindi,
                            1 if (ln.get("hindi_ok") and hindi) else 0))
    if shape in ("kit", "discharge", "vendor") and not clean_lines and kind in ("kit", "discharge", "vendor"):
        raise Say("A list needs at least one line.")
    if s is None:
        sid = _set_id(con, kind, fields["operation"] if kind == "vendor" and not name else name)
        pos = (one(con, "SELECT max(pos) AS p FROM otl_set")["p"] or 0) + 10
        con.execute("INSERT INTO otl_set (id,kind,name,pos,active,updated_at,updated_by) VALUES (?,?,?,?,1,?,?)",
                    (sid, kind, name, pos, at, login))
    old_items = set(r["item_id"] for r in rows(con, "SELECT item_id FROM otl_line WHERE set_id=? AND item_id IS NOT NULL", (sid,)))
    con.execute("UPDATE otl_set SET name=?,note=?,operation=?,vendor=?,used_for=?,days=?,advice=?,updated_at=?,updated_by=? WHERE id=?",
                (fields["name"], fields["note"], fields["operation"], fields["vendor"], fields["used_for"], fields["days"],
                 fields["advice"], at, login, sid))
    con.execute("DELETE FROM otl_line WHERE set_id=?", (sid,))
    for p, (iid, note, q, qty, freq, hindi, ok) in enumerate(clean_lines, 1):
        con.execute("INSERT INTO otl_line (set_id,pos,item_id,note,q1,q2,q3,q4,qty,freq,hindi,hindi_ok) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (sid, p, iid, note, q[0], q[1], q[2], q[3], qty, freq, hindi, ok))
    return sid, added, sorted(ids | old_items)


def set_copy(con, login, b):
    sid = clean(b.get("id"), 60)
    s = one(con, "SELECT * FROM otl_set WHERE id=? AND active=1", (sid,))
    if not s or s["kind"] not in NEW_ALLOWED:
        raise Say("That list cannot be copied.")
    name = clean(b.get("name"), 80) or ("%s (copy)" % s["name"])
    n = 2
    base = name
    while one(con, "SELECT 1 AS x FROM otl_set WHERE kind=? AND lower(name)=lower(?) AND active=1", (s["kind"], name)):
        name = "%s %d" % (base, n)
        n += 1
    new = _set_id(con, s["kind"], name)
    at = now_ist()
    pos = (one(con, "SELECT max(pos) AS p FROM otl_set")["p"] or 0) + 10
    con.execute("INSERT INTO otl_set (id,kind,name,note,operation,vendor,used_for,days,advice,pos,active,updated_at,updated_by) "
                "SELECT ?,kind,?,note,operation,vendor,used_for,days,advice,?,1,?,? FROM otl_set WHERE id=?", (new, name, pos, at, login, sid))
    con.execute("INSERT INTO otl_line (set_id,pos,item_id,note,q1,q2,q3,q4,qty,freq,hindi,hindi_ok) "
                "SELECT ?,pos,item_id,note,q1,q2,q3,q4,qty,freq,hindi,hindi_ok FROM otl_line WHERE set_id=? ORDER BY pos", (new, sid))
    return new


def set_remove(con, login, b):
    sid = clean(b.get("id"), 60)
    s = one(con, "SELECT * FROM otl_set WHERE id=? AND active=1", (sid,))
    if not s:
        raise Say("That list is no longer there.")
    if s["kind"] not in NEW_ALLOWED:
        raise Say("This list is part of every case; it can be changed, not removed.")
    con.execute("UPDATE otl_set SET active=0, updated_at=?, updated_by=? WHERE id=?", (now_ist(), login, sid))
    return sid


def do(con, login, b):
    """His one edit. Returns words for him. Every change bumps the version and records the ids that moved (the Scan App re-reads only those)."""
    op = b.get("op")
    if op == "item_save":
        iid, changed = item_save(con, login, b)
        if not changed:
            con.rollback()
            return "Nothing changed."
        if changed[0] == "added":
            _bump(con, login, "item %s added" % iid, [iid])
            con.commit()
            return "Added to the list."
        _bump(con, login, "item %s: %s" % (iid, ", ".join(changed)), [iid])
        con.commit()
        return "Saved. Every list that uses it prints the new name." if any(f.startswith("brand") or f == "name" for f in changed) else "Saved."
    if op == "item_remove":
        iid = item_remove(con, login, b)
        _bump(con, login, "item %s removed" % iid, [iid])
        con.commit()
        return "Removed from the list (kept in the history)."
    if op == "set_save":
        sid, added, ids = set_save(con, login, b)
        _bump(con, login, "list %s saved" % sid, [sid] + ids)
        con.commit()
        return "Saved." + (" Added to the brands list: %s." % ", ".join(added) if added else "")
    if op == "set_copy":
        sid = set_copy(con, login, b)
        _bump(con, login, "list %s copied" % sid, [sid])
        con.commit()
        return sid
    if op == "set_remove":
        sid = set_remove(con, login, b)
        _bump(con, login, "list %s removed" % sid, [sid])
        con.commit()
        return "Removed."
    raise Say("That did not work.")


# ------------------------------------------------------------------------------------------------------------------- the doors
def init(app, db_getter, require_fn, current_user_fn):
    """Mount only; touches no database until a request (F-303)."""
    from flask import Blueprint, Response, jsonify, request                  # noqa: PLC0415
    bp = Blueprint("ot_library", __name__)
    mod = sys.modules.get(app.import_name) or sys.modules.get("finance_app") or sys.modules.get("__main__")
    have = getattr(mod, "IDENTITY_ONLY_PATHS", None)
    if isinstance(have, tuple):                                              # signed in is enough to ask; each door below decides
        mod.IDENTITY_ONLY_PATHS = have + tuple(p for p in PATHS if p not in have)

    def off():
        return os.path.exists(OFF)

    def who():
        u = current_user_fn() or {}
        lg = str(u.get("user") or "").strip().lower()
        role = str(u.get("role") or "").strip().lower()
        owner = False
        try:
            ok, _e = require_fn("checker", unit="packs")
            owner = bool(ok) and lg == OWNER
        except Exception:                                                    # noqa: BLE001 -- fail closed
            owner = False
        return lg, role, owner

    def ns(r):
        r.headers["Cache-Control"] = "no-store"
        return r

    def con_():
        c = db_getter()
        ensure(c)
        return c

    def nope(code=404):
        return ns(jsonify(ok=False, error="not_here")), code

    @bp.route(HOME)
    def s1575_page():
        if off():
            return nope()
        lg, _r, owner = who()
        if not owner:
            return ns(Response("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
                               "<body style='font-family:system-ui;padding:24px'>The OT library is Dr Manoj's page.</body>",
                               status=403, mimetype="text/html"))
        return ns(Response(PAGE, mimetype="text/html"))

    @bp.route(HOME + "/api/state")
    def s1575_state():
        if off():
            return nope()
        _lg, _r, owner = who()
        if not owner:
            return ns(jsonify(ok=False, error="owner_only")), 403
        return ns(jsonify(**state(con_())))

    @bp.route(HOME + "/api/do", methods=["POST"])
    def s1575_do():
        if off():
            return nope()
        lg, _r, owner = who()
        if not owner:
            return ns(jsonify(ok=False, error="owner_only")), 403
        b = request.get_json(silent=True)
        if not isinstance(b, dict):
            return ns(jsonify(ok=False, error="That did not work.")), 400
        c = con_()
        try:
            said = do(c, lg, b)
        except Say as e:
            c.rollback()
            return ns(jsonify(ok=False, error=str(e))), 400
        except sqlite3.Error as e:
            c.rollback()
            print("ot_library S1575 do: %r" % (e,), file=sys.stderr)
            return ns(jsonify(ok=False, error="That could not be saved just now.")), 500
        out = state(c)
        out["said"] = said
        return ns(jsonify(**out))

    @bp.route(HOME + "/api/library")
    def s1575_library():
        if off():
            return nope()
        _lg, role, owner = who()
        if not (owner or role == "manager" or _lg == "shavez"):
            return ns(jsonify(ok=False, error="owner_or_manager_only")), 403
        since = request.args.get("since")
        try:
            since = int(since) if since not in (None, "") else None
        except ValueError:
            return ns(jsonify(ok=False, error="since must be a version number")), 400
        return ns(jsonify(**library_doc(con_(), since)))

    app.register_blueprint(bp)


# ------------------------------------------------------------------------------------------------------------------- his page
PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>OT library</title>
<style>
:root{--bg:#1b2726;--panel:#24302F;--line:#3D4F4D;--sel:#2F3E3D;--acc:#74C295;--tx:#E7EEEC;--mut:#9DB0AC;--warn:#E8B04B;--red:#E07A6B}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:15px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
a{color:var(--acc)}header{display:flex;align-items:center;gap:12px;padding:12px 18px;border-bottom:1px solid var(--line);position:sticky;top:0;background:var(--bg);z-index:5}
header h1{font-size:19px;margin:0}header .sub{color:var(--mut);font-size:13px}header .home{margin-left:auto;font-size:14px}
.wrap{display:flex;gap:18px;padding:16px 18px;max-width:1400px;margin:0 auto}
nav{width:230px;flex:none}nav a{display:block;padding:9px 12px;border-radius:10px;border:1px solid transparent;color:var(--mut);text-decoration:none;margin-bottom:2px;cursor:pointer}
nav a.on{background:var(--sel);border-color:var(--acc);color:var(--tx);font-weight:600}nav a .c{float:right;font-size:12px;color:var(--mut)}
main{flex:1;min-width:0}h2{font-size:18px;margin:2px 0 6px}.hint{color:var(--mut);font-size:13px;margin:0 0 12px}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 12px}.chip{padding:6px 12px;border-radius:16px;border:1px solid var(--line);color:var(--tx);font-size:13px;cursor:pointer;background:none}
.chip.on{background:var(--acc);color:#1b2726;font-weight:600;border-color:var(--acc)}.chip.new{border-style:dashed;color:var(--acc)}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px;margin-bottom:14px}
table{width:100%;border-collapse:collapse}th{text-align:left;color:var(--mut);font-weight:500;font-size:12.5px;padding:6px 6px;border-bottom:1px solid var(--line)}
td{padding:5px 6px;border-bottom:1px solid #2c3a39;vertical-align:middle}input[type=checkbox],input[type=radio]{accent-color:var(--acc);width:18px;height:18px}
td.q{width:78px}td.q input{max-width:70px}td.nt{min-width:230px}td.med{min-width:235px}td.hd{min-width:190px}td.fq{min-width:92px}td.qt{min-width:66px}td.qt{width:76px}td.qt input{max-width:70px}td.us{min-width:140px}main{overflow-x:hidden}.card{overflow-x:auto}td.n{white-space:nowrap}
input,select,textarea{background:#1E2A29;color:var(--tx);border:1px solid var(--line);border-radius:8px;padding:6px 8px;font:inherit;width:100%}
input:focus,select:focus,textarea:focus{outline:2px solid var(--acc);outline-offset:-1px}textarea{min-height:60px}textarea.g{min-height:0;resize:none;overflow:hidden;line-height:1.35;display:block}
.q input{text-align:center}.small{font-size:12.5px;color:var(--mut)}.gen{font-size:12.5px;color:var(--mut)}
button{font:inherit;border-radius:9px;padding:7px 13px;border:1px solid var(--line);background:none;color:var(--tx);cursor:pointer}
button.pri{background:var(--acc);color:#1b2726;border-color:var(--acc);font-weight:600}button.x{padding:3px 9px;color:var(--mut)}
button.arm{background:var(--red);border-color:var(--red);color:#fff}.row{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:12px}
.f{display:flex;flex-direction:column;gap:4px;min-width:160px;flex:1}.f label{font-size:12.5px;color:var(--mut)}
.msg{position:fixed;right:18px;top:64px;background:var(--sel);border:1px solid var(--acc);padding:10px 16px;border-radius:10px;display:none;z-index:9;max-width:90vw}
.msg.bad{border-color:var(--red)}.tag{display:inline-block;font-size:11.5px;padding:1px 7px;border-radius:9px;border:1px solid var(--warn);color:var(--warn);margin-left:6px}.tag.w{border-color:var(--red);color:var(--red)}
.hi{font-family:"Noto Sans Devanagari",system-ui,sans-serif}.used{font-size:12.5px;color:var(--mut)}
.menu-phone{display:none}@media (max-width:1180px){nav{width:205px}nav a{font-size:14px;padding:8px 10px}.wrap{gap:12px}}@media (max-width:860px){nav{display:none}.menu-phone{display:block;margin-bottom:12px}.wrap{padding:12px}
 table.resp thead{display:none}table.resp tr{display:block;border:1px solid var(--line);border-radius:10px;margin-bottom:10px;padding:6px}
 table.resp td{display:block;border:0;padding:3px 4px}table.resp td.inl{display:inline-block;width:auto;vertical-align:bottom}table.resp td.inl input[data-l=freq],table.resp td.inl input[data-l=qty]{width:90px}td.nt,td.med,td.us,td.hd,td.fq,td.qt{min-width:0}header .sub{display:none}table.resp td[data-l]:before{content:attr(data-l);display:block;font-size:12px;color:var(--mut)}}
</style></head><body>
<header><h1>OT library</h1><span class="sub">Your login only · changes reach the case pack and the OT store at once</span><a class="home" href="/portal">Portal home</a></header>
<div class="wrap"><nav id="nav"></nav><main><select class="menu-phone" id="navp"></select><div id="main">Opening…</div></main></div>
<div class="msg" id="msg"></div>
<script>
"use strict";
var S=null,SEC="brands",SEL={},FORM="all",EDIT=null,DRAFT={};
var SECTIONS=[["brands","Brands in use"],["ops","OT lists by operation"],["kits","The kits"],["before","Before surgery"],["ward","Ward after the operation"],["discharge","Discharge sets"],["vendor","Vendor sets"],["emergency","Emergency"]];
var FORMNAMES={all:"All",injection:"Injections",tablet:"Tablets and capsules",spray:"Sprays and syrups",fluid:"IV fluids",consumable:"Consumables"};
var NEWKIND={ops:"op",kits:"kit",discharge:"discharge",vendor:"vendor"};
function e(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});}
function say(t,bad){var m=document.getElementById("msg");m.textContent=t;m.className="msg"+(bad?" bad":"");m.style.display="block";clearTimeout(say.t);say.t=setTimeout(function(){m.style.display="none";},bad?6000:2200);}
function get(){return fetch("/finance/ot/api/state",{credentials:"same-origin",cache:"no-store"}).then(function(r){return r.json();}).then(function(j){if(!j.ok){say("This page could not be opened: "+(j.error||""),true);return;}S=j;draw();}).catch(function(){say("Not connected. Try again in a minute.",true);});}
function post(b){return fetch("/finance/ot/api/do",{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json"},body:JSON.stringify(b)}).then(function(r){return r.json();}).then(function(j){if(!j.ok){say(j.error||"That did not work.",true);return null;}S=j;return j;}).catch(function(){say("Not saved: not connected.",true);return null;});}
function sets(sec){return S.sets.filter(function(s){return s.section===sec;});}
function arm(btn,go){if(btn.dataset.armed){go();return;}btn.dataset.armed="1";var was=btn.textContent;btn.textContent="Tap again to remove";btn.classList.add("arm");setTimeout(function(){if(btn.isConnected){delete btn.dataset.armed;btn.textContent=was;btn.classList.remove("arm");}},4000);}
function draw(){
 var nav=SECTIONS.map(function(s){var n=s[0]==="brands"?S.items.filter(function(i){return i.active;}).length:sets(s[0]).length;return '<a data-s="'+s[0]+'" class="'+(s[0]===SEC?"on":"")+'">'+e(s[1])+'<span class="c">'+n+'</span></a>';}).join("");
 document.getElementById("nav").innerHTML=nav;
 document.getElementById("navp").innerHTML=SECTIONS.map(function(s){return '<option value="'+s[0]+'"'+(s[0]===SEC?" selected":"")+'>'+e(s[1])+'</option>';}).join("");
 document.getElementById("main").innerHTML=SEC==="brands"?brands():setsView(SEC);
 var dl=document.getElementById("itemlist");if(!dl){dl=document.createElement("datalist");dl.id="itemlist";document.body.appendChild(dl);}
 [].forEach.call(document.querySelectorAll("textarea.g"),grow);
 dl.innerHTML=S.items.filter(function(i){return i.active;}).map(function(i){return '<option value="'+e(i.name)+'">';}).join("");
}
function brands(){
 var its=S.items.filter(function(i){return i.active&&(FORM==="all"||i.form===FORM);});
 var h='<h2>Brands in use</h2><p class="hint">A medicine or item is written once. Change a brand once: every OT list, kit, order and discharge set that uses it prints the new name. The old name is kept in the history. "In our store" prints whichever brand the OT store holds that day; when the store has none, the name written here prints.</p>';
 h+='<div class="chips">'+Object.keys(FORMNAMES).map(function(k){var n=S.items.filter(function(i){return i.active&&(k==="all"||i.form===k);}).length;return '<button class="chip'+(k===FORM?" on":"")+'" data-form="'+k+'">'+FORMNAMES[k]+' · '+n+'</button>';}).join("")+'<button class="chip new" data-additem="1">+ Add a medicine or item</button></div>';
 h+='<div class="card"><table class="resp"><thead><tr><th>Medicine or item</th><th>TPA and paying print</th><th>Package and Ayushman print</th><th>Unit · kind</th><th>Used in</th><th></th></tr></thead><tbody>';
 if(EDIT==="new")h+=itemEditRow({id:"",name:"",generic:"",form:FORM==="all"?"injection":FORM,kind:"",unit:"",brand_tpa:"",brand_package:"",store_brand:false});
 its.forEach(function(i){
  if(EDIT===i.id){h+=itemEditRow(i);return;}
  h+='<tr><td data-l="Medicine or item"><b>'+e(i.name)+'</b>'+(i.generic&&i.generic!==i.name?'<div class="gen">'+e(i.generic)+'</div>':'')+'</td><td data-l="TPA and paying print">'+e(i.brand_tpa||i.name)+'</td><td data-l="Package and Ayushman print">'+e(i.brand_package||(i.brand_tpa||i.name))+(i.store_brand?' <span class="small">· or brand in our store</span>':'')+'</td><td data-l="Unit · kind" class="n small">'+e(i.unit)+' · '+e(i.kind)+'</td><td data-l="Used in" class="used us">'+(i.used_in.length?e(i.used_in.slice(0,4).join(" · "))+(i.used_in.length>4?" +"+(i.used_in.length-4):""):"—")+'</td><td class="n"><button data-edit="'+i.id+'">Change</button></td></tr>';
 });
 h+='</tbody></table></div>';
 if(S.hist&&S.hist.length){h+='<div class="card"><h2 style="font-size:15px">History (latest first)</h2><table class="resp"><tbody>'+S.hist.slice(0,25).map(function(r){return '<tr><td class="n small">'+e(r.at)+'</td><td>'+e(r.name||r.item_id)+'</td><td class="small">'+e(r.field)+'</td><td class="small">'+e(r.old)+' → '+e(r.new)+'</td></tr>';}).join("")+'</tbody></table></div>';}
 return h;
}
function opts(list,v,names){return list.map(function(x){return '<option value="'+e(x)+'"'+(x===v?" selected":"")+'>'+e(names?names[x]||x:x)+'</option>';}).join("");}
function itemEditRow(i){
 return '<tr><td colspan="6"><div class="row" style="margin-top:0"><div class="f"><label>Name (as it appears on the lists)</label><input id="it_name" value="'+e(i.name)+'"></div><div class="f"><label>Generic / what it is</label><input id="it_gen" value="'+e(i.generic)+'"></div></div>'+
 '<div class="row"><div class="f"><label>TPA and paying print</label><input id="it_tpa" value="'+e(i.brand_tpa)+'" placeholder="the name, if left empty"></div><div class="f"><label>Package and Ayushman print</label><input id="it_pkg" value="'+e(i.brand_package)+'" placeholder="as TPA, if left empty"></div></div>'+
 '<div class="row"><label style="display:flex;gap:8px;align-items:center;width:auto"><input type="checkbox" id="it_store" style="width:auto"'+(i.store_brand?" checked":"")+'> Package and Ayushman: brand in our store when it holds one</label></div>'+
 '<div class="row"><div class="f"><label>Shown under</label><select id="it_form">'+opts(S.forms,i.form,FORMNAMES)+'</select></div><div class="f"><label>Unit (the OT store counts in it)</label><select id="it_unit">'+opts(S.units,i.unit||"piece")+'</select></div><div class="f"><label>Kind</label><select id="it_kind">'+opts(S.item_kinds,i.kind||"medicine")+'</select></div></div>'+
 '<div class="row"><button class="pri" data-saveitem="'+e(i.id)+'">Save</button><button data-cancel="1">Cancel</button>'+(i.id?'<button data-rmitem="'+e(i.id)+'" style="margin-left:auto">Remove from the list</button>':'')+'</div></td></tr>';
}
function setsView(sec){
 var ss=sets(sec),title={ops:"OT lists by operation",kits:"The kits",before:"Before surgery",ward:"Ward after the operation",discharge:"Discharge sets",vendor:"Vendor sets",emergency:"Emergency"}[sec];
 var hint={ops:"The base list is on every case; GA and viral when ticked; each operation adds its own lines; the infiltration pack is THR only. Each count is per kind of patient: a number, 'opt' (on the list unticked) or '—'.",
  kits:"Package cases use the four kits; an Ayushman case when you choose. The OT store reads the kits from here and keeps one of each ready.",
  before:"Investigations and pre-op orders per kind of patient; the THR checklist.",ward:"TPA and paying cases get these post-op orders; package cases the kits.",
  discharge:"Every medicine a patient takes home carries a Hindi line. A line marked 'to check' was drafted from its frequency: read it, correct it, tick it.",
  vendor:"What the vendor sends for an operation. Choosing the operation on the case pack brings its set.",emergency:"The same for every patient."}[sec];
 if(!ss.length&&!NEWKIND[sec])return '<h2>'+title+'</h2><p class="hint">Nothing here.</p>';
 var cur=SEL[sec];if(cur!=="new"&&!ss.some(function(s){return s.id===cur;}))cur=SEL[sec]=ss.length?ss[0].id:"new";
 var h='<h2>'+e(title)+'</h2><p class="hint">'+e(hint)+'</p><div class="chips">'+ss.map(function(s){return '<button class="chip'+(s.id===cur?" on":"")+'" data-set="'+s.id+'">'+e(s.name)+' · '+s.lines.length+'</button>';}).join("")+
  (NEWKIND[sec]?'<button class="chip new'+(cur==="new"?" on":"")+'" data-set="new">+ New '+({ops:"operation list",kits:"kit",discharge:"discharge set",vendor:"vendor set"}[sec])+'</button>':'')+'</div>';
 var s=cur==="new"?{id:"",kind:NEWKIND[sec],shape:{op:"four",kit:"kit",discharge:"discharge",vendor:"list"}[NEWKIND[sec]],name:"",note:"",operation:"",vendor:"",used_for:"package_ayushman",days:"",advice:"",lines:[],can_remove:false}:ss.filter(function(x){return x.id===cur;})[0];
 var d=DRAFT[s.id||"new:"+s.kind];if(!d){d=DRAFT[s.id||"new:"+s.kind]=JSON.parse(JSON.stringify(s));if(!d.lines.length)d.lines.push(blank(d.shape));}
 return h+'<div class="card">'+setEditor(d)+'</div>';
}
function blank(shape){return {item:"",note:"",q:["","","",""],qty:"",freq:"",hindi:"",hindi_ok:false};}
function setEditor(d){
 var h='<div class="row" style="margin-top:0"><div class="f"><label>'+(d.kind==="vendor"?"Set name":d.kind==="discharge"?"Set name":"Name")+'</label><input data-f="name" value="'+e(d.name)+'"></div>';
 if(d.kind==="vendor")h+='<div class="f"><label>Operation it comes with</label><input data-f="operation" value="'+e(d.operation)+'"></div><div class="f"><label>Usual vendor (optional)</label><input data-f="vendor" value="'+e(d.vendor)+'"></div>';
 if(d.kind==="op")h+='<div class="f"><label>Operation</label><input data-f="operation" value="'+e(d.operation)+'"></div>';
 if(d.kind==="discharge")h+='<div class="f" style="max-width:120px"><label>Days</label><input data-f="days" value="'+e(d.days)+'"></div>';
 h+='</div>';
 if(d.kind==="kit")h+='<div class="row"><span class="small">Used for</span><label style="display:flex;gap:6px;width:auto"><input type="radio" name="uf" value="package_ayushman" style="width:auto"'+(d.used_for!=="ticked"?" checked":"")+'> Package always · Ayushman when you choose</label><label style="display:flex;gap:6px;width:auto"><input type="radio" name="uf" value="ticked" style="width:auto"'+(d.used_for==="ticked"?" checked":"")+'> Only when ticked on the case</label></div>';
 if(d.note||["base","ga","viral","op","infil","invest","preop","ward","emergency","kit","check"].indexOf(d.kind)>=0)h+='<div class="row"><div class="f"><label>Note</label><textarea class="g" rows="1" data-f="note">'+e(d.note)+'</textarea></div></div>';
 h+='<div style="overflow-x:auto;margin-top:12px"><table class="resp"><thead><tr>';
 var K=S.kinds;
 var TO=["invest","preop","ward","emergency"].indexOf(d.kind)>=0;if(d.shape==="four")h+=(TO?'<th colspan="2" style="min-width:150px">Line</th>':'<th>Item (from the brands list)</th><th>Note</th>')+K.map(function(k){return '<th style="min-width:'+(TO?"110":"70")+'px">'+k+'</th>';}).join("")+'<th></th>';
 if(d.shape==="kit")h+='<th>Item (from the brands list)</th><th>Note</th><th>In the kit</th><th></th>';
 if(d.shape==="discharge")h+='<th>Medicine (from the brands list)</th><th>How often</th><th>Qty</th><th>Hindi line for the patient</th><th>Checked</th><th></th>';
 if(d.shape==="list")h+='<th>'+(d.kind==="vendor"?"Item, one per line":"Line")+'</th><th></th>';
 h+='</tr></thead><tbody>';
 var textOnly=["invest","preop","ward","emergency"].indexOf(d.kind)>=0;
 d.lines.forEach(function(l,n){
  h+='<tr data-n="'+n+'">';
  if(d.shape==="four"){h+=(textOnly?'<td data-l="Line" colspan="2"><textarea class="g" rows="1" data-l="note">'+e(l.note)+'</textarea></td>':'<td data-l="Item" class="med"><input list="itemlist" data-l="item" value="'+e(l.item)+'"></td><td data-l="Note" class="nt"><textarea class="g" rows="1" data-l="note">'+e(l.note)+'</textarea></td>')+K.map(function(k,j){return '<td data-l="'+k+'" class="'+(textOnly?"":"q")+'">'+(textOnly?'<textarea class="g" rows="1" data-q="'+j+'">'+e(l.q[j])+'</textarea>':'<input data-q="'+j+'" value="'+e(l.q[j])+'" title="'+e(l.q[j])+'">')+'</td>';}).join("");}
  if(d.shape==="kit")h+='<td data-l="Item" class="med"><input list="itemlist" data-l="item" value="'+e(l.item)+'"></td><td data-l="Note"><input data-l="note" value="'+e(l.note)+'"></td><td data-l="In the kit" class="qt"><input data-l="qty" value="'+e(l.qty)+'"></td>';
  if(d.shape==="discharge")h+='<td data-l="Medicine" class="med"><input list="itemlist" data-l="item" value="'+e(l.item)+'" title="'+e(l.item)+'">'+(l.note?'<div class="small">'+e(l.note)+'</div>':'')+'</td><td data-l="How often" class="inl fq"><input data-l="freq" value="'+e(l.freq)+'"></td><td data-l="Qty" class="inl qt"><input data-l="qty" value="'+e(l.qty)+'"></td><td data-l="Hindi line" class="hi hd"><textarea class="hi g" rows="1" data-l="hindi">'+e(l.hindi)+'</textarea></td><td data-l="Checked" class="inl n"><input type="checkbox" data-l="hindi_ok" style="width:auto"'+(l.hindi_ok?" checked":"")+'>'+(!l.hindi_ok?'<span class="tag'+(l.hindi?"":" w")+'">'+(l.hindi?"to check":"to write")+'</span>':'')+'</td>';
  if(d.shape==="list")h+='<td data-l="Line"><input data-l="note" value="'+e(l.note)+'"></td>';
  h+='<td class="n inl"><button class="x" data-rmline="'+n+'" title="Remove this line">×</button></td></tr>';
 });
 h+='</tbody></table></div><div class="row"><button data-addline="1">+ Add '+(d.shape==="discharge"?"a medicine":d.shape==="kit"?"an item":"a line")+'</button></div>';
 if(d.kind==="discharge")h+='<div class="row"><div class="f"><label>Advice lines (printed under the medicines)</label><textarea data-f="advice">'+e(d.advice)+'</textarea></div></div>';
 h+='<div class="row"><button class="pri" data-saveset="1">Save</button>'+(d.id&&["kit","discharge","vendor","op"].indexOf(d.kind)>=0?'<button data-copyset="1">Copy as a new '+({kit:"kit",discharge:"set",vendor:"set",op:"list"}[d.kind])+'</button>':'')+(d.id&&d.can_remove?'<button data-rmset="1" style="margin-left:auto">Remove this '+({kit:"kit",discharge:"set",vendor:"set",op:"list"}[d.kind])+' (two taps)</button>':'')+'</div>';
 if(d.updated_at)h+='<p class="small" style="margin:10px 0 0">Last changed '+e(d.updated_at)+' IST</p>';
 return h;
}
function curDraft(){var sec=SEC,ss=sets(sec),cur=SEL[sec];var s=cur==="new"?null:ss.filter(function(x){return x.id===cur;})[0];return DRAFT[s?s.id:"new:"+NEWKIND[sec]];}
function grow(x){x.style.height="auto";x.style.height=(x.scrollHeight+2)+"px";}
document.addEventListener("input",function(ev){var t=ev.target,d=curDraft();if(t.classList&&t.classList.contains("g"))grow(t);if(!d)return;
 if(t.dataset.f){d[t.dataset.f]=t.value;return;}var tr=t.closest("tr[data-n]");if(!tr)return;var l=d.lines[+tr.dataset.n];
 if(t.dataset.q!=null){l.q[+t.dataset.q]=t.value;return;}if(t.dataset.l==="hindi_ok"){l.hindi_ok=t.checked;return;}if(t.dataset.l){l[t.dataset.l]=t.value;if(t.dataset.l==="hindi")l.hindi_ok=false;}});
document.addEventListener("change",function(ev){var t=ev.target;if(t.id==="navp"){SEC=t.value;EDIT=null;draw();return;}var d=curDraft();if(!d)return;
 if(t.name==="uf"){d.used_for=t.value;return;}if(t.dataset.l==="hindi_ok"){var tr=t.closest("tr[data-n]");d.lines[+tr.dataset.n].hindi_ok=t.checked;}});
document.addEventListener("click",function(ev){var t=ev.target.closest("[data-s],[data-form],[data-additem],[data-edit],[data-cancel],[data-saveitem],[data-rmitem],[data-set],[data-addline],[data-rmline],[data-saveset],[data-copyset],[data-rmset]");if(!t)return;
 if(t.dataset.s){SEC=t.dataset.s;EDIT=null;draw();window.scrollTo(0,0);return;}
 if(t.dataset.form){FORM=t.dataset.form;EDIT=null;draw();return;}
 if(t.dataset.additem){EDIT="new";draw();return;}
 if(t.dataset.edit){EDIT=t.dataset.edit;draw();return;}
 if(t.dataset.cancel){EDIT=null;draw();return;}
 if(t.dataset.saveitem!=null){var b={op:"item_save",id:t.dataset.saveitem,name:v("it_name"),generic:v("it_gen"),brand_tpa:v("it_tpa"),brand_package:v("it_pkg"),store_brand:document.getElementById("it_store").checked,form:v("it_form"),unit:v("it_unit"),kind:v("it_kind")};
  t.disabled=true;post(b).then(function(j){t.disabled=false;if(j){EDIT=null;say(j.said||"Saved.");draw();}});return;}
 if(t.dataset.rmitem){arm(t,function(){post({op:"item_remove",id:t.dataset.rmitem}).then(function(j){if(j){EDIT=null;say(j.said);draw();}});});return;}
 if(t.dataset.set){SEL[SEC]=t.dataset.set;draw();return;}
 var d=curDraft();if(!d)return;
 if(t.dataset.addline){d.lines.push(blank(d.shape));draw();var ins=document.querySelectorAll("tr[data-n] input");if(ins.length)ins[ins.length-(d.shape==="four"?6:d.shape==="discharge"?5:d.shape==="kit"?3:1)].focus();return;}
 if(t.dataset.rmline!=null){d.lines.splice(+t.dataset.rmline,1);draw();return;}
 if(t.dataset.saveset){var key=d.id||"new:"+d.kind;t.disabled=true;
  post({op:"set_save",id:d.id,kind:d.kind,name:d.name,note:d.note,operation:d.operation,vendor:d.vendor,used_for:d.used_for,days:d.days,advice:d.advice,lines:d.lines}).then(function(j){t.disabled=false;if(!j)return;delete DRAFT[key];
   if(!d.id){var mine=sets(SEC).filter(function(s){return s.kind===d.kind&&s.name.toLowerCase()===String(d.name).trim().toLowerCase();})[0];if(mine)SEL[SEC]=mine.id;}
   Object.keys(DRAFT).forEach(function(k){if(k.indexOf("new:")<0&&!S.sets.some(function(s){return s.id===k;}))delete DRAFT[k];});say(j.said||"Saved.");draw();});return;}
 if(t.dataset.copyset){post({op:"set_copy",id:d.id}).then(function(j){if(j){SEL[SEC]=j.said;say("Copied. Rename it and change what you need.");draw();}});return;}
 if(t.dataset.rmset){arm(t,function(){post({op:"set_remove",id:d.id}).then(function(j){if(j){delete DRAFT[d.id];SEL[SEC]=null;say(j.said);draw();}});});return;}
});
function v(id){var x=document.getElementById(id);return x?x.value:"";}
get();
</script></body></html>"""
