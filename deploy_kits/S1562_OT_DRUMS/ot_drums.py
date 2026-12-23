#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ot_drums.py -- S1562_OT_DRUMS (the Scan App chat, session 745, 23-Dec-2026). Module 1 of the OT system at Dhanwantari Tomar
Hospital: the drums. The owner's 'proceed' 09:54 IST on mock-up v4 (https://claude.ai/artifact/Uu1Wr6Wttx8VjtiUFwd7BJ).

HIS WORDS (23-Dec)
    07:21  an executable list for the OT staff, so they can re-assemble each drum after surgery and check it any time; they cannot
           always identify an item, so his own photos are the key; whatever the OT assistant does must be very, very simple.
    07:44  packs (large / small bone forceps box, the general instrument pack ...) have a defined list and one photo of the whole pack
           spread out -- the photo and the list are his part. The Manman set: drill handpiece 2, K-wire handpiece 1, saw handpiece 2,
           reamer handpiece 1; the saw piece with its spanner and blades.
    08:07  cable 1, no cable key -- the key is the drill handpiece's chuck key; 'Manman SAW pack' in English; 'Spanner (चाबी)'.
           Drums are a separate person's job: their own module. One-line headers, a bold back on every screen, little scrolling.
    08:41  the date of autoclaving of each drum, entered by the autoclave assistant, a team member or himself; an alert after a
           period he sets.
    09:49  drums are mostly autoclaved the same day: one tick selects all, then any can be unticked.
    09:54  Shavez, he, Awdhesh use it (Bhati the store only); he adds OT staff to the drums as and when needed.

WHAT THIS FILE IS
    A part of the asset app (asset_register.py), mounted by ONE guarded block at its foot (S1562 block): absent or failing, the app
    runs exactly as before. Its tables are its own (ensure_at_mount, additive, idempotent), seeded once from his Drive sheet
    Orthopedic_Drums_Inventory_Sets_Template.xlsx (Nov-2025) with his corrections of 23-Dec:
        otd_drum       a drum -- name (staff words), English name, order, its own autoclave period (NULL = his setting)
        otd_item       a line of a drum -- staff name, English name, how many, its group, is it a pack, its photo, order, active
        otd_pack_item  a line inside a pack -- name, how many (0 = not set yet: shown '?'), order, active
        otd_check      one refill (after surgery) or check (before) of a drum -- who, when, the short / broken count
        otd_mark       each line of that check -- ok / short (how many put back) / bad, and a pack's unticked lines
        otd_autoclave  a drum's autoclave on a day -- who entered it, when
        otd_people     the OT staff he adds (their portal login name) -- who may open the drums
    Settings: otd.on (the staff's switch, OFF at install -- the owner sees everything first), otd.period (days, default 7).
    Photos: <UPLOAD_DIR>/otd/ ; only the owner and a manager (Shavez) add them.

WHO OPENS WHAT
    the owner        everything, always; his page /ot/drums/admin (English)
    a manager        (Shavez) the drums while otd.on is on; adds photos
    a staff login    (Awdhesh, the OT staff he adds) the drums while otd.on is on, if the login is on his people list
    anyone else      403. Nothing here touches the reception allow-list: this module checks its own door.
No rupee anywhere. No patient detail anywhere.
"""
import datetime
import functools
import json
import os
import sqlite3
import sys
import time

from flask import abort, flash, g, jsonify, redirect, request, send_file, url_for

VERSION = "S1562"
KIT = "S1562_OT_DRUMS"
AR = None
MOUNTED = False
TODAY = None                       # a walk may pin the day
PHOTO_MAX = 8 * 1024 * 1024
_IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

# ------------------------------------------------------------------------------------------------- the seed (his sheet + his words)
# (staff name, English name, how many, group, is a pack, [pack lines (name, how many)])
SEED = [
    ("ड्रम 1 — कपड़े, पैक", "Drum 1 — linen and packs", [
        ("गाउन", "Gown", 4, "Gown set", 0, []),
        ("रबर शीट", "Rubber sheet", 4, "Rubber sheet pack", 0, []),
        ("सर्जिकल शीट", "Surgical sheet", 6, "Surgical sheet pack", 0, []),
        ("स्पंज", "Sponge", 4, "Sponge pack", 0, []),
        ("ड्रेसिंग पैक", "Dressing pack", 1, "Dressing pack", 1, [("Gauze", 0), ("Dressing pads", 0), ("6\" bandage", 2)]),
        ("जनरल इंस्ट्रूमेंट पैक", "General instrument pack", 1, "General instrument pack", 1, []),
        ("स्पंज होल्डर", "Sponge holder", 1, "Small items", 0, []),
        ("छोटा कटोरा", "Small bowl", 1, "Small items", 0, []),
        ("C-arm कवर", "C-arm image cover", 1, "C-arm / image pack", 0, []),
    ]),
    ("ड्रम 2 — औज़ार", "Drum 2 — instruments", [
        ("लूज़ औज़ार (मिले-जुले)", "Loose instruments (assorted)", 1, "Loose instruments", 1, []),
        ("Drill handpiece", "Manman drill handpiece", 2, "Manman power set", 0, []),
        ("K-wire handpiece", "Manman K-wire handpiece", 1, "Manman power set", 0, []),
        ("Cable", "Manman cable", 1, "Manman power set", 0, []),
        ("Drill chuck key (चाबी)", "Drill handpiece chuck key", 2, "Manman power set", 0, []),
        ("के-वायर पाइप डिब्बा", "K-wire pipe container", 1, "K-wire and drill storage", 0, []),
        ("ड्रिल बिट पाइप डिब्बा", "Drill bits pipe container", 1, "K-wire and drill storage", 0, []),
        ("टी-हैंडल", "T-handle", 3, "Reduction set", 0, []),
        ("गेल्पी रिट्रैक्टर", "Gelpi retractor", 2, "Retraction set", 0, []),
        ("मास्टॉइड रिट्रैक्टर", "Mastoid retractor", 3, "Retraction set", 0, []),
        ("एसएस वायर रील", "SS wire reel", 3, "Wire set", 0, []),
        ("टाइटेनियम वायर रील", "Titanium wire reel", 1, "Wire set", 0, []),
        ("बोन बायोप्सी सुई", "Bone biopsy needle", 1, "Biopsy", 0, []),
        ("6 इंच पट्टी", "6 inch bandage", 2, "Bandage", 0, []),
        ("बोन पैक", "Bone pack", 1, "Bone graft pack", 0, []),
        ("पेरीओस्टियल एलिवेटर", "Periosteum elevator", 3, "Periosteal set", 0, []),
        ("हथौड़ा", "Hammer", 1, "Striking set", 0, []),
        ("के-वायर बेंडर", "K-wire bender", 1, "K-wire working set", 0, []),
        ("के-वायर इम्पैक्टर", "K-wire impactor", 1, "K-wire working set", 0, []),
        ("ब्रिस्टो बोन लीवर", "Bristow bone lever", 2, "Lever set", 0, []),
        ("बोन लीवर", "Bone lever", 2, "Lever set", 0, []),
        ("प्लायर", "Pliers", 2, "Holding set", 0, []),
        ("बोन हुक", "Bone hook", 1, "Hook set", 0, []),
        ("बोन निबलर (बड़ा)", "Bone nibbler, large", 2, "Bone nibbling set", 0, []),
        ("बोन निबलर (छोटा)", "Bone nibbler, small", 1, "Bone nibbling set", 0, []),
        ("के-वायर टी-हैंडल", "K-wire T-handle", 1, "K-wire working set", 0, []),
    ]),
    ("ड्रम 3 — पैक, SAW", "Drum 3 — packs and SAW", [
        ("बड़ी हड्डी फ़ोर्सेप्स का डिब्बा", "Large bone forceps box", 1, "Forceps set", 1, []),
        ("छोटी हड्डी फ़ोर्सेप्स का डिब्बा", "Small bone forceps box", 1, "Forceps set", 1, []),
        ("स्क्रूड्राइवर, स्लीव, ड्रिल बिट का डिब्बा", "Screwdrivers + locking drill sleeves + drill bits box", 1, "Screw / drill set", 1, []),
        ("कोंडाइलर क्लैम्प", "Condylar clamp", 1, "Clamp set", 0, []),
        ("Manman SAW pack", "Manman SAW pack", 1, "Power saw set", 1, [("SAW handpiece", 1), ("Spanner (चाबी)", 1), ("SAW blades", 0)]),
        ("बोन फ़ाइल", "Bone file", 1, "Finishing set", 0, []),
    ]),
    ("Reamer ड्रम", "Reamer drum", [
        ("Reamer handpiece", "Manman reamer handpiece", 1, "Reamer handpiece set", 0, []),
        ("Flexible reamers", "Flexible reamers", 1, "Reamer set", 1, []),
        ("Fixed reamers", "Fixed reamers", 1, "Reamer set", 1, []),
        ("Clavicle reamers", "Clavicle reamers", 1, "Reamer set", 1, []),
    ]),
    ("Emergency ड्रम", "Emergency drum", [
        ("Forearm nail box (awl के साथ)", "Forearm nail box with awl", 1, "Forearm nail emergency set", 1, []),
        ("4 mm CCS set", "4 mm cannulated CCS with instruments", 1, "4 mm CCS emergency set", 1,
         [("CC screw 35", 0), ("CC screw 40", 0), ("CC screw 45", 0), ("CC screw 50", 0), ("CC screw 55", 0), ("CC screw 60", 0),
          ("CC screw 65", 0), ("CC screw 70", 0), ("CC screw 75", 0), ("CC screw 80", 0), ("CC screw 85", 0), ("CC screw 90", 0),
          ("Washers", 0), ("CC screwdriver", 1), ("CC drill bits", 0), ("1 mm guide wires", 0), ("CC tap", 1)]),
        ("Wrist distractor", "Wrist distractor", 1, "Wrist distractor emergency set", 0, []),
        ("Clavicle nail pack", "Clavicle nails pack", 1, "Clavicle trauma set", 1, []),
        ("Tubular fixator pack", "Tubular fixator pack", 1, "External fixator set", 1, []),
        ("JESS pack", "JESS fixator pack", 1, "JESS", 1, []),
        ("TENS nails (pipe में)", "TENS nails in pipe", 1, "TENS", 1,
         [("Titanium 1.5", 2), ("Titanium 2", 2), ("Titanium 2.5", 6), ("Titanium 3", 0), ("Titanium 3.5", 0), ("Titanium 4", 4),
          ("Steel 3.5", 2)]),
    ]),
    ("Dressing ड्रम", "Dressing drum", [
        ("Spinal और epidural set", "Spinal and epidural set pack", 1, "Anaesthesia / spinal set", 1, []),
        ("Steinmann pin", "Steinmann pin", 2, "Pins", 0, []),
        ("ड्रेसिंग पैड और गॉज़", "Dressing pads and gauze pieces", 0, "Dressing", 0, []),
        ("Autoclave किए हुए gloves", "Used and autoclaved gloves", 0, "Gloves", 0, []),
    ]),
]
SEED_PEOPLE = [("awdhesh", "Awdhesh")]          # his word 09:54; Shavez is a manager (allowed by his role); Bhati: the store only


# ------------------------------------------------------------------------------------------------- the tables
DDL = """
CREATE TABLE IF NOT EXISTS otd_drum(id INTEGER PRIMARY KEY, name TEXT NOT NULL, name_en TEXT, sort INTEGER DEFAULT 0,
    period_days INTEGER, active INTEGER DEFAULT 1, created_at TEXT);
CREATE TABLE IF NOT EXISTS otd_item(id INTEGER PRIMARY KEY, drum_id INTEGER NOT NULL, name TEXT NOT NULL, name_en TEXT,
    qty INTEGER DEFAULT 1, grp TEXT, is_pack INTEGER DEFAULT 0, photo TEXT, sort INTEGER DEFAULT 0, active INTEGER DEFAULT 1,
    updated_at TEXT, updated_by TEXT);
CREATE TABLE IF NOT EXISTS otd_pack_item(id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, name TEXT NOT NULL, qty INTEGER DEFAULT 0,
    sort INTEGER DEFAULT 0, active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS otd_check(id INTEGER PRIMARY KEY, drum_id INTEGER NOT NULL, mode TEXT NOT NULL, at TEXT NOT NULL,
    who TEXT, short_n INTEGER DEFAULT 0, lines_n INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS otd_mark(id INTEGER PRIMARY KEY, check_id INTEGER NOT NULL, item_id INTEGER NOT NULL, state TEXT NOT NULL,
    have INTEGER, missing TEXT);
CREATE TABLE IF NOT EXISTS otd_autoclave(id INTEGER PRIMARY KEY, drum_id INTEGER NOT NULL, day TEXT NOT NULL, at TEXT NOT NULL, who TEXT);
CREATE TABLE IF NOT EXISTS otd_people(username TEXT PRIMARY KEY, display TEXT, active INTEGER DEFAULT 1, added_at TEXT, added_by TEXT);
CREATE INDEX IF NOT EXISTS otd_item_drum ON otd_item(drum_id, sort);
CREATE INDEX IF NOT EXISTS otd_check_drum ON otd_check(drum_id, at);
CREATE INDEX IF NOT EXISTS otd_ac_drum ON otd_autoclave(drum_id, day);
"""


def ensure(db):
    db.executescript(DDL)
    if db.execute("SELECT COUNT(*) FROM otd_drum").fetchone()[0] == 0:
        now = _now()
        for di, (dname, den, items) in enumerate(SEED):
            cur = db.execute("INSERT INTO otd_drum(name, name_en, sort, created_at) VALUES(?,?,?,?)", (dname, den, di + 1, now))
            did = cur.lastrowid
            for ii, (nm, en, q, grp, pk, lines) in enumerate(items):
                c2 = db.execute("INSERT INTO otd_item(drum_id, name, name_en, qty, grp, is_pack, sort, updated_at, updated_by) "
                                "VALUES(?,?,?,?,?,?,?,?,?)", (did, nm, en, q, grp, pk, ii + 1, now, KIT))
                for pi, (pn, pq) in enumerate(lines):
                    db.execute("INSERT INTO otd_pack_item(item_id, name, qty, sort) VALUES(?,?,?,?)", (c2.lastrowid, pn, pq, pi + 1))
        for u, d in SEED_PEOPLE:
            db.execute("INSERT OR IGNORE INTO otd_people(username, display, added_at, added_by) VALUES(?,?,?,?)", (u, d, now, KIT))
    db.commit()


def ensure_at_mount(path):
    con = sqlite3.connect(path, timeout=30)
    try:
        ensure(con)
    finally:
        con.close()


# ------------------------------------------------------------------------------------------------- small helpers
def _now():
    try:
        return AR._now_ist()
    except Exception:                                                # noqa: BLE001
        return datetime.datetime.now(_IST).strftime("%Y-%m-%d %H:%M:%S")


def _today():
    return TODAY or datetime.datetime.now(_IST).date()


def _setting(db, key, default=None):
    try:
        r = db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return r[0] if (r and r[0] is not None) else default
    except sqlite3.Error:
        return default


def _set(db, key, value):
    db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (key, str(value)))


def staff_on(db):
    return str(_setting(db, "otd.on", "off")).strip().lower() in ("on", "1", "yes", "true")


def period(db):
    try:
        p = int(_setting(db, "otd.period", "7"))
        return p if 1 <= p <= 365 else 7
    except (TypeError, ValueError):
        return 7


def _who():
    try:
        return g.user["display_name"] or g.user["username"]
    except Exception:                                                # noqa: BLE001
        return ""


def _uname():
    try:
        return (g.user["username"] or "").strip().lower()
    except Exception:                                                # noqa: BLE001
        return ""


def _role():
    try:
        return g.user["role"] or ""
    except Exception:                                                # noqa: BLE001
        return ""


def _dm(day):
    try:
        d = datetime.date.fromisoformat(str(day)[:10])
        return d.strftime("%d-%m")
    except ValueError:
        return str(day or "")


def people(db, active_only=True):
    q = "SELECT username, display, active, added_at, added_by FROM otd_people" + (" WHERE active=1" if active_only else "")
    return [dict(zip(("username", "display", "active", "added_at", "added_by"), r)) for r in db.execute(q + " ORDER BY display")]


def may_open(db, user):
    """The module's own door: the owner always; a manager or a listed staff login while the staff's switch is on."""
    if not user:
        return False
    role = user["role"]
    if role == "owner":
        return True
    if not staff_on(db):
        return False
    if role == "manager":
        return True
    uname = (user["username"] or "").strip().lower()
    return bool(uname) and db.execute("SELECT 1 FROM otd_people WHERE username=? AND active=1", (uname,)).fetchone() is not None


def _gate(owner_only=False, photo=False):
    def deco(f):
        @functools.wraps(f)
        def w(*a, **k):
            u = AR.current_user()
            if not u:
                return redirect(url_for("login", next=request.path))
            g.user = u
            db = AR.get_db()
            if owner_only and u["role"] != "owner":
                abort(403)
            if photo and u["role"] not in ("owner", "manager"):
                abort(403)
            if not may_open(db, u):
                if u["role"] in ("manager",) or db.execute("SELECT 1 FROM otd_people WHERE username=? AND active=1",
                                                           ((u["username"] or "").lower(),)).fetchone():
                    return AR.page(OFF_TPL, flow=AR._flow("ड्रम"))
                abort(403)
            return f(*a, **k)
        return w
    return deco


# ------------------------------------------------------------------------------------------------- reading
def drums(db, with_items=False):
    out = []
    p_all = period(db)
    today = _today()
    for did, name, en, sort, pdays in db.execute(
            "SELECT id, name, name_en, sort, period_days FROM otd_drum WHERE active=1 ORDER BY sort, id").fetchall():
        n = db.execute("SELECT COUNT(*) FROM otd_item WHERE drum_id=? AND active=1", (did,)).fetchone()[0]
        ac = db.execute("SELECT day, who FROM otd_autoclave WHERE drum_id=? ORDER BY day DESC, id DESC LIMIT 1", (did,)).fetchone()
        ck = db.execute("SELECT id, mode, at, who, short_n FROM otd_check WHERE drum_id=? ORDER BY at DESC, id DESC LIMIT 1",
                        (did,)).fetchone()
        per = pdays or p_all
        age = None
        if ac:
            try:
                age = (today - datetime.date.fromisoformat(ac[0][:10])).days
            except ValueError:
                age = None
        late = age is None or age > per
        d = {"id": did, "name": name, "en": en or name, "n": n, "period": per, "own_period": pdays,
             "ac_day": ac[0] if ac else None, "ac_who": ac[1] if ac else None, "ac_age": age, "ac_late": late,
             "ac_due": (age is not None and age == per),
             "check": None, "short": [], "short_n": 0}
        if ck:
            d["check"] = {"id": ck[0], "mode": ck[1], "at": ck[2], "who": ck[3]}
            d["short_n"] = ck[4] or 0
            if ck[4]:
                d["short"] = [{"name": r[0], "en": r[1], "qty": r[2], "state": r[3], "have": r[4], "missing": r[5]}
                              for r in db.execute("SELECT i.name, i.name_en, i.qty, m.state, m.have, m.missing FROM otd_mark m "
                                                  "JOIN otd_item i ON i.id=m.item_id WHERE m.check_id=? AND m.state<>'ok' "
                                                  "ORDER BY i.sort", (ck[0],))]
        if with_items:
            d["rows"] = items(db, did)
        out.append(d)
    return out


def items(db, did):
    rows = db.execute("SELECT id, name, name_en, qty, grp, is_pack, photo, sort FROM otd_item WHERE drum_id=? AND active=1 "
                      "ORDER BY sort, id", (did,)).fetchall()
    out = []
    for r in rows:
        it = {"id": r[0], "name": r[1], "en": r[2] or "", "qty": r[3] or 0, "grp": r[4] or "", "pack": bool(r[5]),
              "photo": bool(r[6]), "sort": r[7], "lines": []}
        if it["pack"]:
            it["lines"] = [{"id": p[0], "name": p[1], "qty": p[2] or 0} for p in db.execute(
                "SELECT id, name, qty FROM otd_pack_item WHERE item_id=? AND active=1 ORDER BY sort, id", (r[0],))]
        out.append(it)
    return out


def summary(db):
    """For his card and the console: drums complete / short, autoclave late, photos still to add, counts not set."""
    ds = drums(db)
    photos_total = db.execute("SELECT COUNT(*) FROM otd_item i JOIN otd_drum d ON d.id=i.drum_id "
                              "WHERE i.active=1 AND d.active=1").fetchone()[0]
    photos_have = db.execute("SELECT COUNT(*) FROM otd_item i JOIN otd_drum d ON d.id=i.drum_id "
                             "WHERE i.active=1 AND d.active=1 AND i.photo IS NOT NULL AND i.photo<>''").fetchone()[0]
    unset = db.execute("SELECT COUNT(*) FROM otd_pack_item p JOIN otd_item i ON i.id=p.item_id JOIN otd_drum d ON d.id=i.drum_id "
                       "WHERE p.active=1 AND i.active=1 AND d.active=1 AND (p.qty IS NULL OR p.qty=0)").fetchone()[0]
    unset += db.execute("SELECT COUNT(*) FROM otd_item i JOIN otd_drum d ON d.id=i.drum_id "
                        "WHERE i.active=1 AND d.active=1 AND (i.qty IS NULL OR i.qty=0)").fetchone()[0]
    return {"ok": True, "kit": KIT, "drums": len(ds), "short": [{"drum": d["en"], "n": d["short_n"]} for d in ds if d["short_n"]],
            "autoclave_late": [{"drum": d["en"], "days": d["ac_age"], "period": d["period"]} for d in ds if d["ac_late"]],
            "photos": [photos_have, photos_total], "counts_not_set": unset, "staff_on": staff_on(db)}


# ------------------------------------------------------------------------------------------------- writing
def save_autoclave(db, drum_ids, day, who):
    ids = sorted({int(x) for x in drum_ids if str(x).isdigit()})
    known = {r[0] for r in db.execute("SELECT id FROM otd_drum WHERE active=1")}
    ids = [i for i in ids if i in known]
    if not ids:
        raise ValueError("कोई ड्रम नहीं चुना।")
    try:
        d = datetime.date.fromisoformat(str(day)[:10])
    except ValueError:
        raise ValueError("तारीख़ ठीक नहीं।")
    if d > _today() or (_today() - d).days > 30:
        raise ValueError("तारीख़ आज या पिछले 30 दिन में होनी चाहिए।")
    now = _now()
    for i in ids:
        if not db.execute("SELECT 1 FROM otd_autoclave WHERE drum_id=? AND day=?", (i, d.isoformat())).fetchone():
            db.execute("INSERT INTO otd_autoclave(drum_id, day, at, who) VALUES(?,?,?,?)", (i, d.isoformat(), now, who))
    return len(ids)


def save_check(db, did, mode, marks, who):
    """marks: {item_id: {"s": "ok"|"short"|"bad", "have": n, "miss": [pack line names]}} -- every active line of the drum must be
    there for a refill; a check may leave lines untouched (read as not looked at, never as ok)."""
    if mode not in ("refill", "check"):
        raise ValueError("mode")
    its = {it["id"]: it for it in items(db, did)}
    if not its:
        raise ValueError("ड्रम नहीं मिला।")
    rows = []
    for k, m in (marks or {}).items():
        try:
            iid = int(k)
        except (TypeError, ValueError):
            continue
        if iid not in its or not isinstance(m, dict):
            continue
        s = m.get("s")
        if s not in ("ok", "short", "bad"):
            continue
        have = None
        if s == "short":
            try:
                have = max(0, min(int(m.get("have")), max(0, its[iid]["qty"] - 1)))
            except (TypeError, ValueError):
                have = 0
        miss = m.get("miss") or []
        miss = [str(x)[:80] for x in miss if str(x).strip()][:40] if isinstance(miss, list) else []
        if s == "ok" and miss:
            s = "short"
        rows.append((iid, s, have, json.dumps(miss, ensure_ascii=False) if miss else None))
    if mode == "refill" and len(rows) < len(its):
        raise ValueError("सब item देखने बाकी हैं (%d / %d)।" % (len(rows), len(its)))
    if not rows:
        raise ValueError("कुछ नहीं चुना।")
    short_n = sum(1 for r in rows if r[1] != "ok")
    cur = db.execute("INSERT INTO otd_check(drum_id, mode, at, who, short_n, lines_n) VALUES(?,?,?,?,?,?)",
                     (did, mode, _now(), who, short_n, len(rows)))
    for iid, s, have, miss in rows:
        db.execute("INSERT INTO otd_mark(check_id, item_id, state, have, missing) VALUES(?,?,?,?,?)", (cur.lastrowid, iid, s, have, miss))
    return cur.lastrowid, short_n


def _photo_dir():
    p = os.path.join(AR.UPLOAD_DIR, "otd")
    os.makedirs(p, exist_ok=True)
    return p


def _kind(head):
    if head[:3] == b"\xff\xd8\xff":
        return "jpg", "image/jpeg"
    if head[:8] == b"\x89PNG\r\n\x1a\n":
        return "png", "image/png"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp", "image/webp"
    return None, None


def save_photo(db, iid, data, who):
    if not db.execute("SELECT 1 FROM otd_item WHERE id=? AND active=1", (iid,)).fetchone():
        raise ValueError("No such line.")
    if not data or len(data) > PHOTO_MAX:
        raise ValueError("The photo is empty or larger than 8 MB.")
    ext, _mt = _kind(data[:16])
    if not ext:
        raise ValueError("Not a JPEG, PNG or WebP picture.")
    name = "%d_%s.%s" % (iid, time.strftime("%Y%m%d%H%M%S"), ext)
    with open(os.path.join(_photo_dir(), name), "wb") as fh:
        fh.write(data)
    db.execute("UPDATE otd_item SET photo=?, updated_at=?, updated_by=? WHERE id=?", (name, _now(), who, iid))
    return name


# ------------------------------------------------------------------------------------------------- the pages' words and looks
CSS = """<style>
.od{font-family:'Noto Sans Devanagari',system-ui,sans-serif;max-width:560px;margin:0 auto;color:#1C1B19}
.od .row{display:flex;align-items:center;gap:8px}.od .card{background:#fff;border-radius:12px;padding:10px 12px;margin:8px 0}
.od .chip{font-size:13px;font-weight:700;padding:3px 10px;border-radius:999px;white-space:nowrap}
.od .ok{background:#E3F2EA;color:#17603C}.od .bad{background:#FDECEA;color:#8A1C12}.od .warn{background:#FFF1E0;color:#7A3A06}
.od .alert{background:#FDECEA;color:#8A1C12;border-radius:10px;padding:8px 12px;font-weight:600;margin:6px 0}
.od .tick{width:36px;height:36px;border-radius:8px;border:2px solid #1D4E89;background:#fff;color:#fff;font-weight:700;font-size:18px;flex-shrink:0}
.od .tick.on{background:#1D4E89}.od .big{display:block;width:100%;border:0;border-radius:14px;font-size:20px;font-weight:700;padding:14px;min-height:56px}
.od .go{background:#1F7A4D;color:#fff}.od .blue{background:#1D4E89;color:#fff}.od .out{background:#fff;border:2px solid #B4570A;color:#7A3A06}
.od .out2{background:#fff;border:2px solid #B42318;color:#8A1C12}.od .sm{font-size:13px;color:#4A4843}
.od .ph{height:190px;border-radius:12px;background:#E9E5DC;display:flex;align-items:center;justify-content:center;overflow:hidden}
.od .ph img{max-width:100%;max-height:190px}.od button{font-family:inherit;cursor:pointer}.od a{color:#1D4E89}
.od .seg{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}.od .seg a{display:block;text-align:center;border:1px solid #1F7A4D;border-radius:8px;padding:8px;font-weight:700;text-decoration:none;color:#17603C;min-height:28px}
.od .seg a.on{background:#1F7A4D;color:#fff}
</style>"""

OFF_TPL = CSS + """<div class=od><div class=card><b>ड्रम</b><p class=sm>यह screen अभी बंद है — Sir चालू करेंगे।</p></div></div>"""

HOME_TPL = CSS + """<div class=od>
{% for a in alerts %}<div class=alert>{{a}}</div>{% endfor %}
<form method=post action="{{url_for('otd_autoclave')}}" id=acf>
<div class="card row"><button type=button class=tick id=acall aria-label="सब ड्रम चुनें"></button>
<b style="flex:1;font-size:15px">Autoclave आज — सब चुनें</b>
<input type=hidden name=day value="{{today}}"><button class="chip" style="border:0;background:#1D4E89;color:#fff;font-size:14px;padding:8px 12px" id=acsave>Save</button></div>
{% for d in drums %}<div class=card>
 <a href="{{url_for('otd_drum', did=d.id)}}" class=row style="justify-content:space-between;text-decoration:none;color:inherit;min-height:32px">
  <span style="font-size:15px;font-weight:600">{{d.name}} <span class=sm>· {{d.n}} item</span></span>
  {% if d.short_n %}<span class="chip bad">{{d.short_n}} कम</span>{% elif d.check %}<span class="chip ok">तैयार</span>{% else %}<span class="chip warn">check नहीं हुआ</span>{% endif %}</a>
 <div class=row style="justify-content:space-between;margin-top:6px">
  <span class=sm style="{% if d.ac_late %}color:#8A1C12;font-weight:700{% endif %}">Autoclave: {% if d.ac_day %}{{dm(d.ac_day)}} · {{d.ac_age}} दिन{% if d.ac_late %} — पुराना{% endif %}{% else %}दर्ज नहीं{% endif %}</span>
  <button type=button class=tick data-d="{{d.id}}" aria-label="{{d.name}} का autoclave आज"></button>
  <input type=checkbox name=drum value="{{d.id}}" hidden></div>
</div>{% endfor %}
</form>
<p class=sm>Autoclave हर {{per}} दिन। {% if owner %}<a href="{{url_for('otd_admin')}}">Your drums page →</a>{% endif %}</p>
</div>
<script>
(function(){var f=document.getElementById('acf');if(!f)return;var ts=[].slice.call(f.querySelectorAll('.tick[data-d]')),all=document.getElementById('acall');
function box(t){return t.parentNode.querySelector('input[type=checkbox]');}
function paint(){var n=0;ts.forEach(function(t){var on=box(t).checked;t.classList.toggle('on',on);t.textContent=on?'\\u2713':'';if(on)n++;});
 all.classList.toggle('on',n===ts.length&&n>0);all.textContent=n===ts.length&&n>0?'\\u2713':(n?'\\u2013':'');document.getElementById('acsave').textContent=n?'Save ('+n+')':'Save';}
ts.forEach(function(t){t.addEventListener('click',function(){var b=box(t);b.checked=!b.checked;paint();});});
all.addEventListener('click',function(){var every=ts.every(function(t){return box(t).checked;});ts.forEach(function(t){box(t).checked=!every;});paint();});
f.addEventListener('submit',function(e){if(!ts.some(function(t){return box(t).checked;})){e.preventDefault();}});paint();})();
</script>"""

DRUM_TPL = CSS + """<div class=od>
<div class=seg><a href="{{url_for('otd_drum', did=d.id, mode='refill')}}" class="{{'on' if mode=='refill'}}">सर्जरी के बाद भरें</a>
<a href="{{url_for('otd_drum', did=d.id, mode='check')}}" class="{{'on' if mode=='check'}}">पहले check करें</a></div>
<div style="height:6px;background:#E2DDD2;border-radius:999px;margin:8px 0;overflow:hidden"><div id=bar style="height:6px;background:#1F7A4D;width:0"></div></div>
<div class=row style="justify-content:space-between"><b>{{d.name}}</b><span class=sm id=prog></span></div>
<div id=one></div><div id=list></div><div id=done class=card hidden></div>
</div>
<script id=otddata type="application/json">{{data|safe}}</script>
<script>
(function(){
var D=JSON.parse(document.getElementById('otddata').textContent),I=D.items,M={},i=0,shortOpen=false,have=0;
var one=document.getElementById('one'),list=document.getElementById('list'),done=document.getElementById('done');
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
function q(x){return x?String(x):'?';}
function photo(it){return '<div class=ph>'+(it.photo?'<img alt="" src="'+D.photo+it.id+'">':'<span class=sm>फ़ोटो अभी नहीं</span>')+'</div>';}
function packList(it,ro){if(!it.pack)return '';var h='<div class=sm style="margin-top:6px">'+(it.photo?'फ़ोटो से मिलाएँ — ':'')+'पैक के अंदर:</div>';
 it.lines.forEach(function(l,k){var on=(M[it.id]&&M[it.id].tk||{})[k];h+='<div class="row card" style="margin:4px 0;padding:6px 8px" data-pk="'+k+'"><button type=button class="tick'+(on?' on':'')+'" data-pk="'+k+'">'+(on?'\\u2713':'')+'</button><span style="flex:1">'+esc(l.name)+'</span><b>\\u00d7 '+q(l.qty)+'</b></div>';});
 if(!it.lines.length)h+='<div class=sm>पैक की लिस्ट डॉ. साहब भरेंगे।</div>';return h;}
function missOf(it){var tk=(M[it.id]&&M[it.id].tk)||{},m=[];it.lines.forEach(function(l,k){if(!tk[k])m.push(l.name);});return m;}
function prog(n){document.getElementById('prog').textContent=n+' / '+I.length;document.getElementById('bar').style.width=Math.round(n/I.length*100)+'%';}
function next(s){var it=I[i],m={s:s};if(s==='short')m.have=have;if(it.pack){m.tk=(M[it.id]||{}).tk||{};m.miss=missOf(it);if(s==='ok'&&m.miss.length&&it.lines.length)m.s='short';}M[it.id]=m;i++;shortOpen=false;draw();}
function drawOne(){if(i>=I.length){one.innerHTML='';finish();return;}var it=I[i];prog(i+1);
 var h='<div class=card>'+photo(it)+'<div class=sm style="margin-top:6px">'+esc(it.grp)+(it.pack?' · पैक':'')+'</div><div style="font-size:26px;font-weight:700;line-height:1.25">'+esc(it.name)+'</div><div class=sm>'+esc(it.en)+'</div>'+packList(it)+
 '<div class=row style="align-items:baseline;margin-top:6px"><span>ड्रम में चाहिए:</span><b style="font-size:32px;color:#1D4E89">'+q(it.qty)+'</b></div></div>';
 if(!shortOpen){h+='<button type=button class="big go" id=bok>\\u2713 रख दिया ('+q(it.qty)+')</button><div class=seg style="margin-top:10px"><button type=button class="big out" id=bsh style="font-size:16px">कम है</button><button type=button class="big out2" id=bbad style="font-size:16px">टूटा / ख़राब</button></div>';}
 else{h+='<div class=card style="background:#FFF1E0"><b>कितने रखे?</b><div class=row style="justify-content:center;gap:18px;margin:8px 0"><button type=button class=tick id=bm style="border-color:#B4570A;color:#1C1B19">\\u2212</button><b style="font-size:32px" id=hv>'+have+'</b><button type=button class=tick id=bp style="border-color:#B4570A;color:#1C1B19">+</button></div><button type=button class="big" style="background:#B4570A;color:#fff;font-size:17px" id=bss>ठीक — आगे</button></div>';}
 if(i>0)h+='<p><a href="#" id=bback>\\u2190 पिछली चीज़</a></p>';one.innerHTML=h;
 one.querySelectorAll('.tick[data-pk]').forEach(function(b){b.onclick=function(){var k=b.getAttribute('data-pk');M[it.id]=M[it.id]||{};M[it.id].tk=M[it.id].tk||{};M[it.id].tk[k]=!M[it.id].tk[k];drawOne();};});
 var e=function(id,f){var x=document.getElementById(id);if(x)x.onclick=f;};
 e('bok',function(){next('ok');});e('bbad',function(){next('bad');});e('bsh',function(){shortOpen=true;have=Math.max(0,(it.qty||1)-1);drawOne();});
 e('bm',function(){have=Math.max(0,have-1);drawOne();});e('bp',function(){have=Math.min(Math.max(0,(it.qty||1)-1),have+1);drawOne();});e('bss',function(){next('short');});
 e('bback',function(ev){ev.preventDefault();i=Math.max(0,i-1);shortOpen=false;drawOne();});}
function drawList(){var n=0,h='<div class=sm>हर चीज़ देख कर टिक करें। कम हो तो लाल टिक।</div>';I.forEach(function(it){var m=M[it.id];if(m)n++;
 h+='<div class="card row" style="padding:6px 10px"><button type=button class="tick'+(m&&m.s==='ok'?' on':'')+'" data-ok="'+it.id+'" aria-label="ठीक">'+(m&&m.s==='ok'?'\\u2713':'')+'</button><span style="flex:1;font-weight:600">'+esc(it.name)+(it.pack?' <span class=sm>पैक</span>':'')+'</span><b>\\u00d7 '+q(it.qty)+'</b><button type=button class=tick style="border-color:#B42318;'+(m&&m.s!=='ok'?'background:#B42318':'')+'" data-sh="'+it.id+'" aria-label="कम">'+(m&&m.s!=='ok'?'!':'')+'</button></div>';});
 h+='<button type=button class="big blue" id=lsave>'+(n?'Save ('+n+')':'Save')+'</button>';list.innerHTML=h;prog(n);
 list.querySelectorAll('[data-ok]').forEach(function(b){b.onclick=function(){var id=b.getAttribute('data-ok');M[id]=(M[id]&&M[id].s==='ok')?undefined:{s:'ok'};drawList();};});
 list.querySelectorAll('[data-sh]').forEach(function(b){b.onclick=function(){var id=b.getAttribute('data-sh');M[id]=(M[id]&&M[id].s!=='ok')?undefined:{s:'short',have:0};drawList();};});
 document.getElementById('lsave').onclick=function(){if(n)finish();};}
function finish(){var body=JSON.stringify({mode:D.mode,marks:M});var bad=0,lines=[];I.forEach(function(it){var m=M[it.id];if(m&&m.s!=='ok'){bad++;lines.push(esc(it.name)+(m.s==='bad'?' — टूटा / ख़राब':' — '+(m.have||0)+' / '+q(it.qty)+' रखे'));}});
 list.innerHTML='';done.hidden=false;done.innerHTML='<b style="font-size:20px">'+esc(D.name)+' — हो गया</b><div style="color:#17603C;font-weight:600">'+(Object.keys(M).filter(function(k){return M[k];}).length-bad)+' चीज़ें ठीक</div>'+lines.map(function(l){return '<div class=alert>'+l+'</div>';}).join('')+'<div class=sm>डॉ. साहब और शावेज़ को अपने आप दिख जाएगा।</div><p><a href="'+D.home+'">\\u2190 सब ड्रम</a></p><div class=sm id=sv>save हो रहा है…</div>';
 prog(I.length);fetch(D.save,{method:'POST',headers:{'Content-Type':'application/json'},body:body,credentials:'same-origin',keepalive:true}).then(function(r){return r.json();}).then(function(j){document.getElementById('sv').textContent=j.ok?'\\u2713 save हो गया':('save नहीं हुआ: '+(j.error||''));}).catch(function(){document.getElementById('sv').textContent='save नहीं हुआ — फिर से कोशिश करें';});}
function draw(){if(D.mode==='refill')drawOne();else drawList();}draw();})();
</script>"""

ADMIN_TPL = """<style>.oa{font-family:system-ui,sans-serif;max-width:1400px}.oa table{border-collapse:collapse;width:100%}.oa th,.oa td{text-align:left;padding:6px 8px;border-bottom:1px solid #E6E1D6;font-size:14px;vertical-align:top}
.oa th{font-size:12px;color:#4A4843}.oa .bad{color:#8A1C12;font-weight:700}.oa .box{background:#fff;border-radius:12px;padding:12px 14px;margin:12px 0}
.oa input[type=text],.oa input[type=number]{padding:5px;font-size:14px}.oa details summary{cursor:pointer;font-weight:600}</style>
<div class=oa>
<h2 style="margin:4px 0">OT drums — your page</h2>
<p>Staff screens: <b>{{'ON' if on else 'OFF'}}</b> (the Switches card: "OT drums for the team"). Autoclave every
<form method=post action="{{url_for('otd_drum_post')}}" style="display:inline"><input type=hidden name=act value=period>
<input type=number name=days min=1 max=365 value="{{per}}" style="width:70px"> days <button>Save</button></form>
· photos {{s.photos[0]}} of {{s.photos[1]}} · counts not set {{s.counts_not_set}} · <a href="{{url_for('otd_home')}}">the team's screen</a></p>
<div class=box><b>Drums</b><table><thead><tr><th>Drum</th><th>Lines</th><th>Last check</th><th>Short / broken</th><th>Last autoclave</th><th>Every (days)</th></tr></thead><tbody>
{% for d in drums %}<tr><td>{{d.en}}</td><td>{{d.n}}</td><td>{% if d.check %}{{d.check.at[5:16]}} · {{d.check.who}} · {{'refill' if d.check.mode=='refill' else 'check'}}{% else %}—{% endif %}</td>
<td>{% for x in d.short %}<div class=bad>{{x.en or x.name}} — {% if x.state=='bad' %}broken{% else %}{{x.have or 0}} of {{x.qty}}{% endif %}{% if x.missing %} ({{x.missing}}){% endif %}</div>{% else %}—{% endfor %}</td>
<td class="{{'bad' if d.ac_late}}">{% if d.ac_day %}{{d.ac_day}} ({{d.ac_age}} days){% if d.ac_late %} — overdue{% endif %} · {{d.ac_who}}{% else %}not entered{% endif %}</td>
<td><form method=post action="{{url_for('otd_drum_post')}}"><input type=hidden name=act value=drum_period><input type=hidden name=did value="{{d.id}}">
<input type=number name=days min=0 max=365 value="{{d.own_period or ''}}" placeholder="{{per}}" style="width:60px"> <button>Set</button></form></td></tr>{% endfor %}</tbody></table></div>
<div class=box><b>What is in each drum</b> <span style="font-size:13px;color:#4A4843">— the names the team sees, how many, packs and their lines, photos</span>
{% for d in drums %}<details style="margin:8px 0"><summary>{{d.en}} ({{d.n}})</summary><table><thead><tr><th>Photo</th><th>Team's name</th><th>English</th><th>How many</th><th>Pack</th><th></th></tr></thead><tbody>
{% for it in d.rows %}<tr><td>{% if it.photo %}<img src="{{url_for('otd_photo', iid=it.id)}}" alt="" style="height:44px">{% endif %}
<form method=post enctype=multipart/form-data action="{{url_for('otd_photo_up', iid=it.id)}}"><input type=file name=photo accept="image/*" capture=environment required><button>Add photo</button></form></td>
<td colspan=5><form method=post action="{{url_for('otd_item_post')}}"><input type=hidden name=act value=edit><input type=hidden name=iid value="{{it.id}}">
<input type=text name=name value="{{it.name}}" style="width:30%"> <input type=text name=name_en value="{{it.en}}" style="width:30%"> <input type=number name=qty min=0 max=999 value="{{it.qty}}" style="width:60px">
<label><input type=checkbox name=pack value=1 {{'checked' if it.pack}}> pack</label> <button>Save</button> <button name=act value=remove>Remove</button></form>
{% if it.pack %}<div style="margin:4px 0 0 18px">{% for l in it.lines %}<form method=post action="{{url_for('otd_item_post')}}" style="margin:2px 0"><input type=hidden name=act value=line_edit><input type=hidden name=lid value="{{l.id}}">
<input type=text name=name value="{{l.name}}"> × <input type=number name=qty min=0 max=999 value="{{l.qty}}" style="width:60px"> <button>Save</button> <button name=act value=line_remove>Remove</button></form>{% endfor %}
<form method=post action="{{url_for('otd_item_post')}}"><input type=hidden name=act value=line_add><input type=hidden name=iid value="{{it.id}}"><input type=text name=name placeholder="add a line inside the pack" required> × <input type=number name=qty min=0 max=999 value=1 style="width:60px"> <button>Add</button></form></div>{% endif %}</td></tr>{% endfor %}
<tr><td></td><td colspan=5><form method=post action="{{url_for('otd_item_post')}}"><input type=hidden name=act value=add><input type=hidden name=did value="{{d.id}}">
<input type=text name=name placeholder="team's name" required> <input type=text name=name_en placeholder="English"> <input type=number name=qty min=0 max=999 value=1 style="width:60px">
<label><input type=checkbox name=pack value=1> pack</label> <button>+ Add a line</button></form></td></tr></tbody></table></details>{% endfor %}
<form method=post action="{{url_for('otd_drum_post')}}"><input type=hidden name=act value=add_drum><input type=text name=name placeholder="new drum: team's name" required> <input type=text name=name_en placeholder="English"> <button>+ Add a drum</button></form></div>
<div class=box><b>Who opens the drums</b><p style="font-size:13px;color:#4A4843">You always. Shavez (manager) and these logins while the staff screens are ON. A person added here needs a portal staff login with the same user name (your Users page).</p>
<table><tbody>{% for p in people %}<tr><td>{{p.display}}</td><td>{{p.username}}</td><td>added {{p.added_at[:10] if p.added_at}}</td><td><form method=post action="{{url_for('otd_people_post')}}"><input type=hidden name=act value=remove><input type=hidden name=username value="{{p.username}}"><button>Remove</button></form></td></tr>{% endfor %}</tbody></table>
<form method=post action="{{url_for('otd_people_post')}}"><input type=hidden name=act value=add><input type=text name=display placeholder="name" required> <input type=text name=username placeholder="portal user name" required> <button>+ Add to drums</button></form></div>
</div>"""


# ------------------------------------------------------------------------------------------------- views
def home_view():
    db = AR.get_db()
    ds = drums(db)
    alerts = []
    for d in ds:
        if d["short_n"]:
            alerts.append("%s में %d item कम हैं — case से पहले पूरा करें" % (d["name"], d["short_n"]))
    for d in ds:
        if d["ac_late"]:
            alerts.append(("%s का autoclave %d दिन पुराना — आज करें" % (d["name"], d["ac_age"])) if d["ac_age"] is not None
                          else "%s का autoclave दर्ज नहीं" % d["name"])
    return AR.page(HOME_TPL, drums=ds, alerts=alerts, today=_today().isoformat(), per=period(db), dm=_dm,
                   owner=_role() == "owner", flow=AR._flow("ड्रम · DTH OT"))


def autoclave_post():
    db = AR.get_db()
    try:
        n = save_autoclave(db, request.form.getlist("drum"), request.form.get("day") or _today().isoformat(), _who())
        db.commit()
        flash("%d ड्रम का autoclave दर्ज हुआ।" % n)
    except ValueError as e:
        db.rollback()
        flash(str(e))
    return redirect(url_for("otd_home"))


def drum_view(did):
    db = AR.get_db()
    d = next((x for x in drums(db) if x["id"] == did), None)
    if d is None:
        abort(404)
    mode = request.args.get("mode") if request.args.get("mode") in ("refill", "check") else "refill"
    its = items(db, did)
    data = {"mode": mode, "name": d["name"], "items": its, "photo": url_for("otd_photo", iid=0)[:-1],
            "save": url_for("otd_save", did=did), "home": url_for("otd_home")}
    js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return AR.page(DRUM_TPL, d=d, mode=mode, data=js, flow=AR._flow(d["name"], url_for("otd_home")))


def save_view(did):
    db = AR.get_db()
    try:
        body = request.get_json(silent=True) or {}
        cid, n = save_check(db, did, body.get("mode"), body.get("marks"), _who())
        db.commit()
        return jsonify({"ok": True, "check": cid, "short_n": n})
    except ValueError as e:
        db.rollback()
        return jsonify({"ok": False, "error": str(e)}), 400


def photo_view(iid):
    db = AR.get_db()
    r = db.execute("SELECT photo FROM otd_item WHERE id=?", (iid,)).fetchone()
    if not r or not r[0]:
        abort(404)
    p = os.path.join(_photo_dir(), os.path.basename(r[0]))
    if not os.path.exists(p):
        abort(404)
    with open(p, "rb") as fh:
        _ext, mt = _kind(fh.read(16))
    return send_file(p, mimetype=mt or "application/octet-stream", max_age=3600)


def photo_post(iid):
    db = AR.get_db()
    f = request.files.get("photo")
    try:
        save_photo(db, iid, f.read() if f else b"", _who())
        db.commit()
    except ValueError as e:
        db.rollback()
        flash(str(e))
    return redirect(url_for("otd_admin"))


def admin_view():
    db = AR.get_db()
    return AR.page(ADMIN_TPL, drums=drums(db, with_items=True), people=people(db), per=period(db), on=staff_on(db),
                   s=summary(db), flow=AR._flow("OT drums"))


def _int(v, lo, hi, default=None):
    try:
        n = int(v)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, n))


def item_post():
    db = AR.get_db()
    f = request.form
    act = f.get("act")
    now, who = _now(), _who()
    if act == "add":
        did = _int(f.get("did"), 1, 10 ** 9)
        if did and (f.get("name") or "").strip():
            mx = db.execute("SELECT COALESCE(MAX(sort),0) FROM otd_item WHERE drum_id=?", (did,)).fetchone()[0]
            db.execute("INSERT INTO otd_item(drum_id, name, name_en, qty, is_pack, sort, updated_at, updated_by) VALUES(?,?,?,?,?,?,?,?)",
                       (did, f["name"].strip()[:120], (f.get("name_en") or "").strip()[:120], _int(f.get("qty"), 0, 999, 1),
                        1 if f.get("pack") else 0, mx + 1, now, who))
    elif act == "edit":
        iid = _int(f.get("iid"), 1, 10 ** 9)
        if iid and (f.get("name") or "").strip():
            db.execute("UPDATE otd_item SET name=?, name_en=?, qty=?, is_pack=?, updated_at=?, updated_by=? WHERE id=?",
                       (f["name"].strip()[:120], (f.get("name_en") or "").strip()[:120], _int(f.get("qty"), 0, 999, 1),
                        1 if f.get("pack") else 0, now, who, iid))
    elif act == "remove":
        iid = _int(f.get("iid"), 1, 10 ** 9)
        if iid:
            db.execute("UPDATE otd_item SET active=0, updated_at=?, updated_by=? WHERE id=?", (now, who, iid))
    elif act == "line_add":
        iid = _int(f.get("iid"), 1, 10 ** 9)
        if iid and (f.get("name") or "").strip():
            mx = db.execute("SELECT COALESCE(MAX(sort),0) FROM otd_pack_item WHERE item_id=?", (iid,)).fetchone()[0]
            db.execute("INSERT INTO otd_pack_item(item_id, name, qty, sort) VALUES(?,?,?,?)",
                       (iid, f["name"].strip()[:120], _int(f.get("qty"), 0, 999, 1), mx + 1))
    elif act == "line_edit":
        lid = _int(f.get("lid"), 1, 10 ** 9)
        if lid and (f.get("name") or "").strip():
            db.execute("UPDATE otd_pack_item SET name=?, qty=? WHERE id=?", (f["name"].strip()[:120], _int(f.get("qty"), 0, 999, 0), lid))
    elif act == "line_remove":
        lid = _int(f.get("lid"), 1, 10 ** 9)
        if lid:
            db.execute("UPDATE otd_pack_item SET active=0 WHERE id=?", (lid,))
    db.commit()
    return redirect(url_for("otd_admin"))


def drum_post():
    db = AR.get_db()
    f = request.form
    act = f.get("act")
    if act == "period":
        n = _int(f.get("days"), 1, 365)
        if n:
            _set(db, "otd.period", n)
    elif act == "drum_period":
        did = _int(f.get("did"), 1, 10 ** 9)
        n = _int(f.get("days"), 0, 365, 0)
        if did:
            db.execute("UPDATE otd_drum SET period_days=? WHERE id=?", (n or None, did))
    elif act == "add_drum" and (f.get("name") or "").strip():
        mx = db.execute("SELECT COALESCE(MAX(sort),0) FROM otd_drum").fetchone()[0]
        db.execute("INSERT INTO otd_drum(name, name_en, sort, created_at) VALUES(?,?,?,?)",
                   (f["name"].strip()[:80], (f.get("name_en") or f["name"]).strip()[:80], mx + 1, _now()))
    db.commit()
    return redirect(url_for("otd_admin"))


def people_post():
    db = AR.get_db()
    f = request.form
    uname = (f.get("username") or "").strip().lower()[:40]
    if f.get("act") == "add" and uname:
        disp = (f.get("display") or uname).strip()[:60]
        db.execute("INSERT OR IGNORE INTO otd_people(username, display, active, added_at, added_by) VALUES(?,?,1,?,?)",
                   (uname, disp, _now(), _who()))
        db.execute("UPDATE otd_people SET display=?, active=1 WHERE username=?", (disp, uname))
    elif f.get("act") == "remove" and uname:
        db.execute("UPDATE otd_people SET active=0 WHERE username=?", (uname,))
    db.commit()
    return redirect(url_for("otd_admin"))


def api_summary():
    return jsonify(summary(AR.get_db()))


# ------------------------------------------------------------------------------------------------- the one menu (owner / manager)
def menu_items(role):
    out = []
    try:
        db = AR.get_db()
        if role == "owner":
            out.append(("otd_admin", "OT drums", url_for("otd_admin")))
        elif role == "manager" and staff_on(db):
            out.append(("otd_home", "OT drums", url_for("otd_home")))
    except Exception:                                                # noqa: BLE001
        pass
    return out


def init(ar):
    """Called once, by the S1562 block at the foot of asset_register.py."""
    global AR, MOUNTED
    AR = ar
    ensure_at_mount(ar.DB_PATH)
    app = ar.app
    app.add_url_rule("/ot/drums", "otd_home", _gate()(home_view))
    app.add_url_rule("/ot/drums/autoclave", "otd_autoclave", _gate()(autoclave_post), methods=["POST"])
    app.add_url_rule("/ot/drums/<int:did>", "otd_drum", _gate()(drum_view))
    app.add_url_rule("/ot/drums/<int:did>/save", "otd_save", _gate()(save_view), methods=["POST"])
    app.add_url_rule("/ot/drums/photo/<int:iid>", "otd_photo", _gate()(photo_view))
    app.add_url_rule("/ot/drums/photo/<int:iid>/add", "otd_photo_up", _gate(photo=True)(photo_post), methods=["POST"])
    app.add_url_rule("/ot/drums/admin", "otd_admin", _gate(owner_only=True)(admin_view))
    app.add_url_rule("/ot/drums/admin/item", "otd_item_post", _gate(owner_only=True)(item_post), methods=["POST"])
    app.add_url_rule("/ot/drums/admin/drum", "otd_drum_post", _gate(owner_only=True)(drum_post), methods=["POST"])
    app.add_url_rule("/ot/drums/admin/people", "otd_people_post", _gate(owner_only=True)(people_post), methods=["POST"])
    app.add_url_rule("/ot/drums/api/summary", "otd_api", _gate(photo=True)(api_summary))
    try:
        sw = sys.modules.get("switches")
        if sw is not None and hasattr(sw, "register"):
            sw.register("otd.on", "OT drums for the team", "Stock & procedure room",
                        "Shavez, Awdhesh and the OT staff on your list open the drums (refill, check, autoclave).", "off")
    except Exception as _ex:                                         # noqa: BLE001
        print("S1562 switch: %s" % _ex, file=sys.stderr)
    MOUNTED = True
    return VERSION
