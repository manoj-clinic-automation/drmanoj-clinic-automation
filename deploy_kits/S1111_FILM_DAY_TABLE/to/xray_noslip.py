#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xray_noslip.py -- kit S1002_XRAY_NO_SLIP (the parent, session S562, 29-Nov-2026). NEW. D1109 screen 4 of the six
("X-ray hua, parchi nahi -- during the day"), his "ok" 13:42 28-Nov, FINAL.

THE OWNER'S DESIGN (the canvas "Refunds and gaps -- screens for your look", artboard 4): a photo arriving in the X-ray folder
with no X-ray slip that day makes a card on Shavez's desk, with Docterz's visit beside it so the patient is clear. One tap
closes it: write the slip, Free X-ray (his word), or it belongs to another slip. Evening X-rays, whose photos come only the
next afternoon, are caught next morning: the films-left figure reception types each morning (the film log) tells how many
films the day used, and more films than X-ray slips plus Free X-rays makes one card ("Film kharab / dobara li", "Photo baad
mein aayegi"). This card answers a film gap -- his 28-Nov FINAL word over the 31-Oct "no reason is asked" (a later word).

WHAT IT SHOWS (the slip desk, /finance/slips/desk, today only; a box only when there is a card):
  A  a patient (clinic ID) whose X-ray photos of today or yesterday reached the server (xray_filing: filed, or waiting in the
     check folder with an ID) and who has no 'ok' X-ray slip that day or the day before -- one card per patient per day: the
     name, the study, the photo's time, and what Docterz shows ("aaj OPD hua" / "X-ray ka bill hai" / "aaj koi entry nahi").
     "X-ray parchi likho" puts the ID in the X-ray slip's box (nothing written; the card goes when the slip is saved).
     "Free X-ray" and "Kisi aur parchi ka hai" are written here (xray_noslip_answer) and on the same patient-day's lines of
     Check karein and his lists (record_check nx: / xb:; a photo still waiting is filed under the card's patient, and a Free
     X-ray explained on it, pg:), in ONE transaction with the answer here, so nobody answers the same X-ray twice. A patient
     answered there already is not shown here. "Free X-ray" is not offered where Docterz billed the X-ray. NOTE for him: a tap
     here closes the line on his own "X-ray hua, parchi nahi" list too, noted "Shavez desk (S1002)".
  B  the film log's newest counted morning (xray_film.log_spans; not a late count still waiting for its next count): the films
     the machine used over the span, against the films on its X-ray slips plus the span's Free X-rays (one film each) -- more
     films used makes ONE card, answered once.
The photos reach the server when reception uploads them (mostly 17:00 - 19:00): a card appears after the upload.

ONE TABLE OF ITS OWN, created on first write (F-303 -- the readers never create it):
    xray_noslip_answer  key (xn:<day>:<clinic ID> | fg:<from>:<to>), kind (photo | film), day, clinic_id, act (free | other |
                        spoilt | later), films, who, at
It reads xray_filing, record_file, record_check, slip, slip_item, clinic_day_line, patient_ref and the film log (xray_film).
No patient name, number or secret in this file (F-185). XNS_ON=0 (portal config or the environment) hides the box.
"""
import datetime as dt
import html as _h
import json
import os
import re
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "S1025 1"
API = "/finance/slips/desk/api/xns"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
SEP = " · "
_U = {"db": None, "require": None, "audit": None, "unit": "slips"}
PHOTO_ACTS = ("free", "other")
FILM_ACTS = ("spoilt", "later")

DDL = """
CREATE TABLE IF NOT EXISTS xray_noslip_answer (
  key        TEXT PRIMARY KEY,
  kind       TEXT NOT NULL,
  day        TEXT NOT NULL,
  clinic_id  TEXT NOT NULL DEFAULT '',
  act        TEXT NOT NULL,
  films      INTEGER NOT NULL DEFAULT 0,
  who        TEXT NOT NULL,
  at         TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_xray_noslip_answer_day ON xray_noslip_answer(day);
"""


class AnswerError(Exception):
    pass


# ---------------------------------------------------------------------------------------------------------------- basics
def now_ist():
    """The IST clock; XNS_NOW=<iso> pins it for the walk."""
    v = os.environ.get("XNS_NOW", "")
    if v:
        try:
            return dt.datetime.fromisoformat(v)
        except ValueError:
            pass
    return dt.datetime.now(IST).replace(tzinfo=None, microsecond=0)


def _stamp(t=None):
    return (t or now_ist()).strftime("%Y-%m-%d %H:%M:%S")


def _d(day, n):
    return (dt.date.fromisoformat(day) + dt.timedelta(days=n)).isoformat()


def _dm(day):
    try:
        return dt.date.fromisoformat(day).strftime("%d-%m")
    except ValueError:
        return day


def _has(con, table):
    try:
        return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone() is not None
    except sqlite3.Error:
        return False


def _path():
    if HERE not in sys.path:
        sys.path.insert(0, HERE)


def is_on():
    """XNS_ON=0 hides the box -- read as the evening check reads its settings (portal config, then the environment)."""
    v = ""
    try:
        _path()
        import evening_check as EVC                       # noqa: PLC0415
        v = EVC.cfg("XNS_ON", "1")
    except Exception:                                     # noqa: BLE001
        v = os.environ.get("XNS_ON", "1")
    return (v or "1").strip().lower() not in ("0", "off", "no", "false")


def _mask(cid):
    c = str(cid or "")
    return ("…" + c[-4:]) if len(c) > 4 else c


def _name_of(con, cid):
    try:
        r = con.execute("SELECT name FROM patient_ref WHERE clinic_id=? AND (merged_into IS NULL OR merged_into='') ORDER BY id LIMIT 1",
                        (cid,)).fetchone()
        return (r[0] or "") if r else ""
    except sqlite3.Error:
        return ""


def _answers(con):
    out = {}
    if _has(con, "xray_noslip_answer"):
        for r in con.execute("SELECT key, act, who, at FROM xray_noslip_answer"):
            out[r[0]] = (r[1], r[2], r[3])
    return out


def _rc_keys(con, keys):
    """The record_check answers of these keys (Check karein's and his lists' own table) -- read only."""
    if not keys or not _has(con, "record_check"):
        return {}
    keys = sorted(set(keys))
    out = {}
    for i in range(0, len(keys), 400):
        part = keys[i:i + 400]
        for r in con.execute("SELECT key, answer, note FROM record_check WHERE key IN (%s)" % ",".join("?" * len(part)), part):
            out[r[0]] = (r[1], r[2] or "")
    return out


# ---------------------------------------------------------------------------------------------------------------- card A
def photo_cards(con, today=None):
    """Card A: [{key, day, cid, name, study, hm, photos, sids, parked, dz}] -- patients whose X-ray photos of today or yesterday
    are here and who have no 'ok' X-ray slip that day or the day before. Newest first."""
    today = today or now_ist().date().isoformat()
    if not _has(con, "xray_filing"):
        return []
    rows = [dict(r) for r in con.execute(
        "SELECT f.src_id, f.orig_name, f.file_time, f.clinic_id, f.day, f.state, f.action, f.file_id, rf.clinic_id AS fcid, "
        "rf.state AS fstate FROM xray_filing f LEFT JOIN record_file rf ON rf.id=f.file_id "
        "WHERE f.day IN (?,?) AND f.state IN ('planned','check','done') AND f.action<>'dup' ORDER BY f.file_time, f.src_id",
        (_d(today, -1), today))]
    fixed = _rc_keys(con, ["xf:" + r["src_id"] for r in rows])
    try:                                                  # S1025 (K1): the one rule -- a photo that serves one of his X-ray slip
        _path()                                           # days (xray_match: -3 .. +14 days, nearest first) is no card
        import xray_match as _s1025_xm                    # noqa: PLC0415
        xm = _s1025_xm.compute(con, today + " 23:59:59")
    except Exception as ex:                               # noqa: BLE001 -- the slip-the-day-before / that day / after test alone
        xm = None
        print("S1025 xray_noslip: card A without the match: %s" % type(ex).__name__, file=sys.stderr, flush=True)
    groups = {}
    for r in rows:
        if r.get("file_id") and r.get("fstate") != "ok":
            continue                                      # filed, then voided (or its record gone)
        a = fixed.get("xf:" + r["src_id"])
        if a and a[0] in ("no_docterz", "not_xray"):
            continue                                      # answered on Check karein: a free X-ray / not an X-ray
        cid = str((r.get("fcid") if r.get("file_id") else "") or (a[1] if a and a[0] == "id_fixed" else "") or r.get("clinic_id") or "").strip()
        if not re.fullmatch(r"\d{1,12}", cid):
            continue                                      # no ID: Check karein's own work
        if xm is not None and _s1025_served(xm, r, cid):
            continue                                      # S1025: it is the photo of one of his X-ray slips
        groups.setdefault((r["day"], cid), []).append(r)
    if not groups:
        return []
    slips = set()
    if _has(con, "slip") and _has(con, "slip_item"):
        for r in con.execute("SELECT DISTINCT s.clinic_id, s.day FROM slip s JOIN slip_item i ON i.slip_id=s.id WHERE s.series='xp' "
                             "AND s.state='ok' AND i.kind='xray' AND s.day BETWEEN ? AND ?", (_d(today, -2), _d(today, 1))):
            slips.add((str(r[0] or "").strip(), r[1]))
    mine = _answers(con)
    keys = []
    for (day, cid), g in groups.items():
        keys += ["nx:%s:%s" % (day, cid), "xb:%s:%s" % (day, cid)]
    rc = _rc_keys(con, keys)
    out = []
    for (day, cid), g in groups.items():
        if any((cid, x) in slips for x in (_d(day, -1), day, _d(day, 1))):
            continue                                      # a slip the day before, that day or the day after (nox_items' rule)
        key = "xn:%s:%s" % (day, cid)
        if key in mine or "nx:%s:%s" % (day, cid) in rc or "xb:%s:%s" % (day, cid) in rc:
            continue
        studies = []
        for x in g:
            s = (x.get("orig_name") or "").split(SEP)[-1].strip()
            s = re.sub(r"\.[A-Za-z0-9]{2,4}$", "", s)
            if s and s not in studies:
                studies.append(s)
        out.append(dict(key=key, day=day, cid=cid, name=_name_of(con, cid), study=", ".join(studies)[:80],
                        hm=str(g[-1].get("file_time") or "")[11:16], photos=len(g), sids=[x["src_id"] for x in g],
                        parked=[x["src_id"] for x in g if x["state"] == "check" and ("xf:" + x["src_id"]) not in fixed],
                        dz=_docterz(con, cid, day)))
    out.sort(key=lambda x: (x["day"], x["hm"], x["cid"]), reverse=True)
    return out


def _s1025_served(xm, r, cid):
    """S1025: a filed photo the match gave to an X-ray SLIP day; a picture not filed yet whose patient has an X-ray slip day it
    could serve (-3 .. +14). A day only Docterz shows stays a card: the card is about the missing slip."""
    try:
        fid = int(r.get("file_id") or 0)
    except (TypeError, ValueError):
        fid = 0
    if fid and fid in xm.photo_day:
        return xm.src.get(xm.photo_day[fid]) == "slip"
    return xm.near(cid, str(r.get("day") or ""), ("slip",))


def _docterz(con, cid, day):
    """What the day shows of this patient elsewhere: 'xray' (Docterz billed an X-ray), 'opd' (a Docterz line or an OPD slip),
    '' (nothing)."""
    secs = set()
    try:
        if _has(con, "clinic_day_line"):
            secs = {r[0] for r in con.execute("SELECT DISTINCT section FROM clinic_day_line WHERE business_date=? AND clinic_id=?", (day, cid))}
        if "xray" in secs:
            return "xray"
        if secs:
            return "opd"
        if _has(con, "slip") and con.execute("SELECT 1 FROM slip WHERE series='opd' AND state='ok' AND day=? AND clinic_id=? LIMIT 1",
                                             (day, cid)).fetchone():
            return "opd"
    except sqlite3.Error:
        pass
    return ""


def day_counts(con, today=None):
    """(patients with an X-ray photo today, patients with an X-ray slip today)."""
    today = today or now_ist().date().isoformat()
    ph = sl = 0
    try:
        if _has(con, "xray_filing"):
            ph = con.execute("SELECT COUNT(DISTINCT clinic_id) FROM xray_filing WHERE day=? AND state IN ('planned','check','done') "
                             "AND action<>'dup' AND clinic_id<>''", (today,)).fetchone()[0]
        if _has(con, "slip"):
            sl = con.execute("SELECT COUNT(DISTINCT s.clinic_id) FROM slip s JOIN slip_item i ON i.slip_id=s.id WHERE s.series='xp' "
                             "AND s.state='ok' AND i.kind='xray' AND s.day=?", (today,)).fetchone()[0]
    except sqlite3.Error:
        pass
    return int(ph or 0), int(sl or 0)


# ---------------------------------------------------------------------------------------------------------------- card B
def _free_films(con, d0, d1):
    """The Free X-rays of d0..d1 (one film each): answered here, or a waiting photo closed as a free X-ray on Check karein."""
    pats = set()
    try:
        if _has(con, "xray_noslip_answer"):
            pats |= {(r[0], r[1]) for r in con.execute("SELECT clinic_id, day FROM xray_noslip_answer WHERE kind='photo' AND act='free' "
                                                       "AND day BETWEEN ? AND ?", (d0, d1))}
        if _has(con, "record_check") and _has(con, "xray_filing"):
            for r in con.execute("SELECT f.clinic_id, f.day, f.src_id FROM record_check c JOIN xray_filing f ON c.key='pg:' || f.src_id "
                                 "WHERE c.answer='explained' AND c.note LIKE 'free X-ray%' AND f.day BETWEEN ? AND ?", (d0, d1)):
                c = str(r[0] or "").strip()
                pats.add((c, r[1]) if c else ("src:" + str(r[2]), r[1]))
    except sqlite3.Error:
        pass
    return len(pats)


def film_card(con, today=None):
    """Card B, or None: the film log's newest counted span ending at today's (or yesterday's) count, when the machine used more
    films than its X-ray slips carry plus its Free X-rays. {key, p, end, used, slips, free, extra}."""
    today = today or now_ist().date().isoformat()
    try:
        _path()
        import xray_film as XF                            # noqa: PLC0415
        sp, _ds = XF.log_spans(con, today)
    except Exception:                                     # noqa: BLE001 -- the desk stands without it
        return None
    sp = [x for x in sp if not x.get("pending") and not x.get("check") and x["q"] in (today, _d(today, -1))]
    if not sp:
        return None
    x = sp[-1]
    key = "fg:%s:%s" % (x["p"], x["end"])
    if key in _answers(con):
        return None
    used = sum(int(v or 0) for v in x["machine"].values())
    on = sum(int(v or 0) for v in x["slips"].values())
    free = _free_films(con, x["p"], x["end"])
    over = sum(max(0, int(x["machine"].get(k) or 0) - int(x["slips"].get(k) or 0) - int((x.get("waste") or {}).get(k) or 0))
               for k in x["machine"])                         # S1111: the films Dr Manoj wrote off are never asked about
    extra = over - int(x["slips"].get("") or 0) - free     # size by size: a film short on one size never hides one over on the other
    if extra <= 0:
        return None
    return dict(key=key, p=x["p"], end=x["end"], q=x["q"], used=used, slips=on, free=free, extra=extra,
                waste=sum(int(v or 0) for v in (x.get("waste") or {}).values()))       # S1111


# ---------------------------------------------------------------------------------------------------------------- the box
def box_inner(con, eng=False, at=None):
    """The box's inside -- '' when there is no card."""
    if not is_on():
        return ""
    at = at or now_ist()
    today = at.date().isoformat()
    A = photo_cards(con, today)
    B = film_card(con, today)
    if not A and not B:
        return ""
    E = _h.escape
    ph, sl = day_counts(con, today)
    btn = ('<button type="button" class="xnsb" data-key="%s" data-act="%s"%s style="min-height:44px;padding:0 12px;border-radius:10px;'
           'font-size:15px;%s">%s</button>')
    PRI = "border:1px solid #1D4ED8;background:#1D4ED8;color:#fff"
    OUT = "border:1px solid #1D4ED8;background:#fff;color:#1D4ED8"
    GRY = "border:1px solid #9AA5B1;background:#fff;color:#3b4a55"
    cards = []
    for c in A:
        when = "" if c["day"] == today else (("Yesterday (%s) · " if eng else "Kal (%s) · ") % _dm(c["day"]))
        top = "%s%s · %s · %s" % (when, c["name"] or "—", c["study"] or ("X-ray" if eng else "X-ray"), c["hm"] or "?")
        if c["photos"] > 1:
            top += " · %d photo" % c["photos"]
        dzw = {"xray": ("X-ray billed in Docterz", "X-ray ka bill hai"), "opd": ("visited today", "aaj OPD hua"),
               "": ("no entry today", "aaj koi entry nahi")}[c["dz"]]
        if c["day"] != today:
            dzw = {"xray": ("X-ray billed in Docterz that day", "us din X-ray ka bill tha"), "opd": ("visited that day", "us din OPD hua"),
                   "": ("no entry that day", "us din koi entry nahi")}[c["dz"]]
        line = ("Docterz: ID %s, %s · no X-ray slip" if eng else "Docterz: ID %s, %s · X-ray ki parchi nahi") % (
            _mask(c["cid"]), dzw[0] if eng else dzw[1])
        b = (btn % (E(c["key"]), "slip", ' data-cid="%s" data-day="%s"' % (E(c["cid"]), E(c["day"])), PRI,
                    E("Write the X-ray slip" if eng else "X-ray parchi likho"))
             + (btn % (E(c["key"]), "free", "", OUT, E("Free X-ray")) if c["dz"] != "xray" else "")
             + btn % (E(c["key"]), "other", "", GRY, E("Belongs to another slip" if eng else "Kisi aur parchi ka hai")))
        cards.append('<div style="border:1px solid #E0B266;background:#FFF8EC;border-radius:10px;padding:8px 10px;margin-top:6px">'
                     '<div style="font-weight:600">%s</div><div style="font-size:14px;color:#3b4a55;margin-top:2px">%s</div>'
                     '<div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:6px">%s</div></div>' % (E(top), E(line), b))
    if B:
        if B["p"] == B["end"]:
            span = (("Yesterday (%s)" if eng else "Kal (%s)") % _dm(B["p"])) if B["end"] == _d(today, -1) else _dm(B["p"])
        else:
            span = "%s – %s" % (_dm(B["p"]), _dm(B["end"]))
        t1 = ("%s: %d film(s) more than the slips" if eng else "%s: %d film zyada lagi") % (span, B["extra"])
        t2 = (("From the morning film count: %d films used · X-ray slips + Free X-ray %d" if eng else
               "Subah ki film ginti se: %d film lagi · X-ray parchi + Free X-ray %d") % (B["used"], B["slips"] + B["free"])
              + (((" · wasted (Dr Manoj) %d" if eng else " · kharab film (Dr Manoj) %d") % B["waste"]) if B.get("waste") else ""))  # S1111
        b = (btn % (E(B["key"]), "spoilt", "", OUT, E("Film spoilt / retaken" if eng else "Film kharab / dobara li"))
             + btn % (E(B["key"]), "later", "", GRY, E("The photo comes later" if eng else "Photo baad mein aayegi")))
        cards.append('<div style="border:1px solid #E0B266;background:#FFF8EC;border-radius:10px;padding:8px 10px;margin-top:6px">'
                     '<div style="font-weight:600">%s</div><div style="font-size:14px;color:#3b4a55;margin-top:2px">%s</div>'
                     '<div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:6px">%s</div></div>' % (E(t1), E(t2), b))
    n = len(A) + (1 if B else 0)
    head = "X-ray taken, no slip" if eng else "X-ray hua, parchi nahi"
    summ = ("Today: X-ray photos %d · X-ray slips %d" if eng else "Aaj: X-ray photo %d aayi · X-ray parchi %d ki") % (ph, sl)
    return ('<section id="xns" class="box" style="margin:0 0 10px;border:2px solid #8A5200;border-radius:10px;padding:10px 12px">'
            '<div style="display:flex;align-items:center;gap:8px;font-size:18px;font-weight:700;color:#6B3F00">%s'
            '<span style="background:#F59E0B;color:#fff;border-radius:999px;padding:0 9px;font-size:14px">%d</span></div>'
            '<div style="font-size:13px;color:#3b4a55;margin-top:2px">%s</div>%s</section>' % (E(head), n, E(summ), "".join(cards)))


BOX_JS = ('<script>(function(){var A=%s,T=%s;function msg(t){var m=document.getElementById("xnsm");if(m)m.textContent=t||"";}'
          'function load(){fetch(A,{credentials:"same-origin"}).then(function(r){return r.json();}).then(function(r){if(!r||!r.ok)return;'
          'if(r.today)T=r.today;var w=document.getElementById("xnsw");if(w){w.innerHTML=r.html||"";vis();}}).catch(function(){});}'
          'function vis(){var s=document.getElementById("day"),w=document.getElementById("xnsw");if(!w)return;'
          'w.style.display=(s&&s.value&&T&&s.value!==T)?"none":"";}'
          'document.addEventListener("click",function(ev){var b=ev.target&&ev.target.closest?ev.target.closest(".xnsb"):null;if(!b)return;'
          'var act=b.getAttribute("data-act");if(act==="slip"){var e=document.getElementById("xp_id");'
          'if(e){e.value=b.getAttribute("data-cid")||"";try{e.dispatchEvent(new Event("input",{bubbles:true}));}catch(_){}'
          'e.scrollIntoView({block:"center"});e.focus();}'
          'msg(b.getAttribute("data-day")!==T?%s:%s);return;}'
          'b.disabled=true;fetch(A+"/answer",{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json"},'
          'body:JSON.stringify({key:b.getAttribute("data-key"),act:act})}).then(function(r){return r.json();})'
          '.then(function(r){if(r.ok){msg("");var m=document.getElementById("xnsm");if(m){m.style.color="#1f6b3a";m.textContent=r.msg||"";}load();}'
          'else{b.disabled=false;var m2=document.getElementById("xnsm");if(m2)m2.style.color="#9c2a20";msg(r.err||"");}})'
          '.catch(function(){b.disabled=false;msg(%s);});});'
          'var sd=document.getElementById("day");if(sd)sd.addEventListener("change",vis);vis();document.addEventListener("DOMContentLoaded",vis);'
          'setInterval(load,60000);})();</script>')


def desk_box(con, eng=False, at=None):
    """What parchi_desk.page() puts on the desk: the box in its own wrapper (always there, so a card can appear later)."""
    at = at or now_ist()
    inner = ""
    try:
        inner = box_inner(con, eng, at)
    except Exception:                                     # noqa: BLE001 -- the desk stands without it
        inner = ""
    j = json.dumps
    return '<div id="xnsw">%s</div><div id="xnsm" style="color:#9c2a20;font-weight:600;margin:-4px 0 8px"></div>%s' % (inner, BOX_JS % (
        j(API), j(at.date().isoformat()),
        j("Yesterday's X-ray: pick yesterday in the slip's day, then save." if eng else "Kal ki X-ray: parchi mein kal ki tareekh chunein, phir save."),
        j("The ID is in the X-ray slip — fill the rest and save." if eng else "ID X-ray parchi mein aa gayi — baaki bhar kar save karein."),
        j("Not done — try again." if eng else "Nahi hua — dobara koshish karein.")))


# ---------------------------------------------------------------------------------------------------------------- the answer
def ensure(con):
    con.executescript(DDL)
    con.commit()


def _audit_w(con, table, row_id, action, after, who):
    if _U["audit"]:
        try:
            _U["audit"](con, table, row_id, action, before=None, after=after, who=who)
        except Exception:                                 # noqa: BLE001 -- the audit never blocks the work
            pass


def answer(con, u, key, act, at=None):
    """One tap on a card of TODAY's box. A: 'free' | 'other'; B: 'spoilt' | 'later'. Written here, and A on the same patient-day's
    lines of Check karein / his lists. Returns the words to show."""
    at = at or now_ist()
    today = at.date().isoformat()
    who = str((u or {}).get("user", "") or "")
    if not who:
        raise AnswerError("Login nahi mila.")
    ensure(con)
    if key.startswith("xn:"):
        c = next((x for x in photo_cards(con, today) if x["key"] == key), None)
        if c is None:
            raise AnswerError("Yeh card ab list mein nahi — page taaza hai.")
        if act not in PHOTO_ACTS or (act == "free" and c["dz"] == "xray"):
            raise AnswerError("Yeh jawab is card ke liye nahi.")
        con.commit()
        con.execute("BEGIN IMMEDIATE")                    # the answer and the lists' lines in ONE transaction (cold review M3)
        try:
            con.execute("INSERT INTO xray_noslip_answer (key, kind, day, clinic_id, act, films, who, at) VALUES (?,?,?,?,?,?,?,?)",
                        (key, "photo", c["day"], c["cid"], act, 1 if act == "free" else 0, who, _stamp(at)))
            _tell_lists(con, u, c, act)
        except sqlite3.IntegrityError:
            con.rollback()
            raise AnswerError("Pehle hi jawab diya ja chuka hai.")
        except Exception as ex:                           # noqa: BLE001
            con.rollback()
            sys.stderr.write("xray_noslip S1002: the answer was not written (%s)\n" % type(ex).__name__)
            raise AnswerError("Abhi nahi hua — dobara koshish karein.")
        con.commit()
        _audit_w(con, "xray_noslip_answer", 0, "xray_noslip_%s_s1002" % act, json.dumps({"key": key, "act": act, "photos": c["photos"]}), who)
        try:
            con.commit()
        except sqlite3.Error:
            pass
        return "Free X-ray — band ho gaya." if act == "free" else "Theek hai — kisi aur parchi ka X-ray, band ho gaya."
    if key.startswith("fg:"):
        b = film_card(con, today)
        if b is None or b["key"] != key:
            raise AnswerError("Yeh card ab list mein nahi — page taaza hai.")
        if act not in FILM_ACTS:
            raise AnswerError("Yeh jawab is card ke liye nahi.")
        try:
            con.execute("INSERT INTO xray_noslip_answer (key, kind, day, clinic_id, act, films, who, at) VALUES (?,?,?,?,?,?,?,?)",
                        (key, "film", b["end"], "", act, int(b["extra"]), who, _stamp(at)))
        except sqlite3.IntegrityError:
            con.rollback()
            raise AnswerError("Pehle hi jawab diya ja chuka hai.")
        _audit_w(con, "xray_noslip_answer", 0, "xray_noslip_%s_s1002" % act, json.dumps({"key": key, "act": act, "films": b["extra"]}), who)
        con.commit()
        return ("Theek hai — film kharab / dobara li, likh liya." if act == "spoilt" else
                "Theek hai — photo aate hi parchi se milegi.")
    raise AnswerError("Samajh nahi aaya.")


def _tell_lists(con, u, c, act):
    """The same patient-day closed on Check karein and his lists, inside the caller's transaction (no commit here; any error is
    the caller's to roll back): his 'X-ray hua, parchi nahi' (nx:) and Shavez's 'send to bill' (xb:) take the answer, noted
    'Shavez desk'; on a Free X-ray a photo still waiting in the check folder is filed under the card's patient ('ID fixed' to
    its own ID, so the picture reaches his record) and explained as one (pg:) -- the S918 free X-ray's own row. 'Kisi aur parchi
    ka hai' leaves a waiting photo to Check karein (its ID is the wrong one)."""
    _path()
    import check_screens as CS                            # noqa: PLC0415
    R = CS._rec() if hasattr(CS, "_rec") else None
    note = "Shavez desk (S1002): %s" % ("free X-ray" if act == "free" else "kisi aur parchi ka")
    nx, xb = "nx:%s:%s" % (c["day"], c["cid"]), "xb:%s:%s" % (c["day"], c["cid"])
    rc = _rc_keys(con, [nx, xb])
    if nx not in rc:
        CS._write(con, nx, "xray_noslip", c["cid"], "free_xray" if act == "free" else "charged_elsewhere", note, u)
    if xb not in rc:
        CS._write(con, xb, "xray_bill", c["cid"], "free_xray" if act == "free" else "other_slip", note, u)
    known = bool(re.fullmatch(r"\d{1,8}", c["cid"]) and R is not None and hasattr(R, "_known_id")
                 and R._known_id(con, c["cid"]))            # the filing run files an 'ID fixed' of 1-8 digits only
    for sid in c["parked"]:
        if known and act == "free":                      # 'another slip' leaves the photo to Check karein: its ID is wrong
            CS._write(con, "xf:" + sid, "xray_file", c["cid"], "id_fixed", c["cid"], u)
        if act == "free":
            if not known:
                CS._write(con, "xf:" + sid, "xray_file", c["cid"], "no_docterz", "free X-ray (S1002)", u)
            CS._write(con, "pg:" + sid, "xray_payment", "", "explained", getattr(CS, "PG_WHY", {}).get("muft", "free X-ray"), u)


def init(app, db_getter, require_fn, audit_fn=None, unit="slips"):
    """Mount the box's two doors (called by parchi_desk.init); touches no database (F-303). Flask is imported only here."""
    from flask import jsonify, request                    # noqa: PLC0415

    _U.update(db=db_getter, require=require_fn, audit=audit_fn, unit=unit)

    def _gate():
        return require_fn("maker", "checker", unit=_U["unit"])

    def _eng(u):
        rs = set((u or {}).get("roles") or [])
        return "checker" in rs and "maker" not in rs

    def api_box():
        u, err = _gate()
        if err:
            return jsonify(ok=False, err="not allowed"), 403
        try:
            return jsonify(ok=True, html=box_inner(db_getter(), _eng(u)), today=now_ist().date().isoformat())
        except Exception:                                 # noqa: BLE001
            return jsonify(ok=False, err="could not be read"), 200

    def api_answer():
        u, err = _gate()
        if err:
            return jsonify(ok=False, err="not allowed"), 403
        j = request.get_json(silent=True) or {}
        key, act = str(j.get("key") or "")[:80], str(j.get("act") or "")[:12]
        if not key.startswith(("xn:", "fg:")):
            return jsonify(ok=False, err="Samajh nahi aaya."), 200
        try:
            msg = answer(db_getter(), u, key, act)
        except AnswerError as ex:
            return jsonify(ok=False, err=str(ex)), 200
        except Exception:                                 # noqa: BLE001 -- a busy database or anything else: words, not a 500
            return jsonify(ok=False, err="Abhi nahi hua — dobara koshish karein."), 200
        return jsonify(ok=True, msg=msg)

    app.add_url_rule(API, "s1002_xns", api_box, methods=["GET"])
    app.add_url_rule(API + "/answer", "s1002_xns_answer", api_answer, methods=["POST"])
    return True


def main(argv=None):
    import argparse                                       # noqa: PLC0415
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.environ.get("FINANCE_DB", os.path.join(HERE, "finance.db")))
    ap.add_argument("--status", action="store_true")
    a = ap.parse_args(argv)
    con = sqlite3.connect("file:%s?mode=ro" % os.path.abspath(a.db), uri=True)
    con.row_factory = sqlite3.Row
    t = now_ist().date().isoformat()
    A, B = photo_cards(con, t), film_card(con, t)
    ph, sl = day_counts(con, t)
    print("XNS %s %s: photo cards %d · film card %d · photos %d · X-ray slips %d" % (VERSION, t, len(A), 1 if B else 0, ph, sl))
    return 0


if __name__ == "__main__":
    sys.exit(main())
