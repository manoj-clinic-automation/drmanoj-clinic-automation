#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_home_rule.py -- S1452_LAB_STAFF_TOOLS (NK Pathology, session 734, 18-Dec-2026; his rulings of 17-Dec 07:40 and 07:49, C6, D1507): what a
home collection costs and where we go. Nothing here knows a test or a rate: the Estimate hands over an amount and the codes, this file says the charge.

  THE RULE  the packages of lab.home.free_packs always free . a visit whose payable amount is above lab.home.free_above free . else lab.home.charge,
            once a visit . a locality marked 'ask first', or one not on the list, waits for Dr Manoj or Dr Bhawna: the first answer stands, the one who says yes sets the charge.
  THE STORE lab.db's new table lab_home_visit, one row a home booking (place, charge, why, the answer, who, when). The booking itself stays in lab_booking:
            its state is 'ask' while it waits (so it is on no list of reception's or a collector's), 'open' after a yes, 'refused' after a no. The charge is one more line
            of the booking ('Home collection'), so every page that shows the booking shows it, and the amount is the whole amount.
  CALLED BY lab_journey_web.book (the Estimate's and Dr Bhawna's booking both), lab_alerts (the phones), lab_due (his console), lab_bhawna_pages (her 'For you'), lab_tools (the pages).
Labmate is never written."""
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_journey as J                                                    # noqa: E402 -- and nothing of Flask: the phone alerts' cron reads this file too

KIT = "S1452_LAB_STAFF_TOOLS"
ASK = "/finance/lab/tools/ask"
CODE, WORD = "VISIT", "Home collection"
ABOVE, CHARGE = 1500, 100
FREE = ("Screen 1", "Screen 2", "Screen 3", "Screen 4")
INSIDE = ("Rampur Garden", "Gandhi Udyan", "Satellite", "Shahamatganj", "Qutubkhana", "Chaupla", "Koharapeer", "Model Town", "Civil Lines", "Junction", "Madhinath", "Qila",
          "Gulab Nagar", "Subhash Nagar", "DD Puram", "Sanjay Nagar", "Janakpuri", "Ekta Nagar", "Prem Nagar")
OUTSIDE = ("Green Park", "Rajendra Nagar", "Cantt Sadar", "Suresh Sharma Nagar", "Izzatnagar", "Kargaina", "Mahanagar", "CB Ganj")
KM = {"sanjay nagar": 3.1, "janakpuri": 3.2, "ekta nagar": 3.4, "green park": 3.6, "rajendra nagar": 3.8, "cantt sadar": 3.8, "suresh sharma nagar": 3.9, "izzatnagar": 4.0,
      "kargaina": 4.6, "mahanagar": 4.9, "cb ganj": 7.1}
# S1464 (his 13:38, 18-Dec-2026): one place, many spellings. The first of each is shown beside the name; the others only find it. Two names are one place when their key is the same.
SPELT = {"Shahamatganj": ("Shyamganj", "Shamganj", "Shamatganj", "Shahmatganj", "Shahamadganj", "Shamadganj", "Sahmatganj", "Shahmadganj", "Shah Matganj", "शाहमतगंज", "श्यामगंज", "शहामतगंज", "शामतगंज"),
         "Qutubkhana": ("Kutubkhana", "Kutub Khana", "Qutub Khana", "Kotubkhana", "कुतुबखाना"), "Chaupla": ("Chopla", "Chaupula", "Chopula", "Choupla", "चौपला", "चौपुला"),
         "Koharapeer": ("Koharapir", "Kohrapeer", "Kohrapir", "Kohadapeer", "Kohadapir", "Koharaapeer", "कोहाड़ापीर", "कोहरापीर"), "Madhinath": ("Madinath", "Marhinath", "Madhi Nath", "Marhi Nath", "मढ़ीनाथ"),
         "Qila": ("Kila", "Killa", "Qilla", "किला"), "DD Puram": ("Deen Dayal Puram", "Deendayal Puram", "Din Dayal Puram", "D D Puram", "डीडी पुरम", "दीनदयाल पुरम"), "Cantt Sadar": ("Sadar", "Sadar Cantt", "Cantt", "Cantonment", "सदर", "कैंट"),
         "Izzatnagar": ("Izatnagar", "Izzat Nagar", "Izat Nagar", "इज्जतनगर", "इज़्ज़तनगर"), "CB Ganj": ("C B Ganj", "Clutterbuckganj", "सीबीगंज"), "Satellite": ("Satelite", "Setelite", "Satellite Bus Stand", "सैटेलाइट"),
         "Junction": ("Bareilly Junction", "Railway Junction", "जंक्शन"), "Civil Lines": ("Civil Line", "Civillines", "सिविल लाइन", "सिविल लाइंस"), "Rampur Garden": ("Rampur Gardan", "रामपुर गार्डन"), "Gandhi Udyan": ("गांधी उद्यान",),
         "Model Town": ("मॉडल टाउन",), "Gulab Nagar": ("गुलाबनगर", "गुलाब नगर"), "Subhash Nagar": ("Subhas Nagar", "सुभाषनगर", "सुभाष नगर"), "Sanjay Nagar": ("संजयनगर", "संजय नगर"), "Janakpuri": ("Janak Puri", "जनकपुरी"),
         "Ekta Nagar": ("एकता नगर",), "Prem Nagar": ("प्रेमनगर", "प्रेम नगर"), "Green Park": ("ग्रीन पार्क",), "Rajendra Nagar": ("Rajinder Nagar", "Rajender Nagar", "राजेंद्र नगर"), "Suresh Sharma Nagar": ("सुरेश शर्मा नगर",),
         "Kargaina": ("Kargena", "Karghaina", "Kargaena", "करगैना"), "Mahanagar": ("Maha Nagar", "महानगर")}
SHOWN = ("Shahamatganj", "Qutubkhana", "Chaupla", "Qila", "DD Puram", "Koharapeer")      # the names of two common spellings: both stand in the Estimate's list
SCHEMA = ("CREATE TABLE IF NOT EXISTS lab_home_visit (booking_id INTEGER PRIMARY KEY, place TEXT NOT NULL, visit REAL NOT NULL DEFAULT 0, why TEXT, state TEXT NOT NULL, who TEXT, "
          "at TEXT, ans_by TEXT, ans_at TEXT, told_at TEXT)")
COLS = ("booking_id", "place", "visit", "why", "state", "who", "at", "ans_by", "ans_at", "told_at")


def clean(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def sq(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s or "").lower()).strip()


def _num(key, default):
    try:
        v = float(str(J.setting_fin(key, default)).replace(",", ""))
    except (TypeError, ValueError):
        return default
    return int(v) if 0 <= v <= 100000 else default


def _names(key, default):
    v = J.setting_fin(key, None)
    return list(default) if v is None else [x for x in (clean(y) for y in v.split("|")) if x]


def rule():
    return {"above": _num("lab.home.free_above", ABOVE), "charge": _num("lab.home.charge", CHARGE), "free": _names("lab.home.free_packs", FREE), "inside": _names("lab.home.inside", INSIDE),
            "ask": _names("lab.home.ask", OUTSIDE)}


def place_key(s):
    """'Kutub Khana', 'Qutubkhana' and 'qutub khana' have one key: no spaces, no doubled letters, q as k, sh as s, and no difference of vowels but for the first letter's."""
    t = re.sub(r"[^a-z\u0900-\u097f]+", "", str(s or "").lower())
    if re.search(r"[\u0900-\u097f]", t):
        return t.replace("\u093c", "")
    for a, b in (("sh", "s"), ("ph", "f"), ("q", "k"), ("ck", "k"), ("w", "v"), ("z", "j")):
        t = t.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", t[:1] + re.sub(r"[aeiouyh]", "", t[1:]))


def spellings(r):
    """{the key of every spelling: the name as the lists write it}; a spelling of a place that he has taken off both lists is not known."""
    out, names = {}, r["inside"] + r["ask"]
    for n in names:
        out.setdefault(place_key(n), n)
    by = dict((sq(k), v) for k, v in SPELT.items())
    for n in names:
        for x in by.get(sq(n), ()):
            out.setdefault(place_key(x), n)
    return out


def place_of(r, name):
    """(the locality as the list writes it, is it inside) -- by any of its spellings"""
    known = spellings(r).get(place_key(name)) if len(place_key(name)) >= 2 else None
    k = sq(known or name)
    for x in r["inside"]:
        if sq(x) == k:
            return x, True
    return next((x for x in r["ask"] if sq(x) == k), clean(name)[:60]), False


def charge(r, amount, codes):
    """(the charge of this visit, why) -- amount = what the patient pays for the tests after the discount."""
    free = dict((sq(x), x) for x in r["free"])
    for c in codes:
        if str(c).startswith("PKG:") and sq(str(c)[4:]) in free:
            return 0, free[sq(str(c)[4:])]
    if amount > r["above"]:
        return 0, "above"
    return r["charge"], "below"


def ensure(c):
    c.execute(SCHEMA)


BK = ("id", "day", "slot", "name", "mobile", "address", "time_text", "items", "total", "discount", "amount", "fasting", "who", "at", "state")


def booking(c, bid):
    r = c.execute("SELECT %s FROM lab_booking WHERE id=?" % ", ".join(BK), (bid,)).fetchone() if bid and J.has(c, "lab_booking") else None
    if r is None:
        return None
    b = dict(zip(BK, r))
    try:
        b["its"] = json.loads(b["items"] or "[]")
    except ValueError:
        b["its"] = []
    return b


def row(c, bid):
    if not J.has(c, "lab_home_visit"):
        return None
    r = c.execute("SELECT %s FROM lab_home_visit WHERE booking_id=?" % ", ".join(COLS), (bid,)).fetchone()
    return dict(zip(COLS, r)) if r else None


def rows(c, where, args=()):
    """[(the booking, its visit)]"""
    if not J.has(c, "lab_home_visit"):
        return []
    out = []
    for r in c.execute("SELECT %s FROM lab_home_visit WHERE %s ORDER BY booking_id" % (", ".join(COLS), where), args).fetchall():
        v = dict(zip(COLS, r))
        b = booking(c, v["booking_id"])
        if b:
            out.append((b, v))
    return out


def waiting(c):
    """What waits for an answer, the day not over."""
    return [(b, v) for b, v in rows(c, "state='ask'") if b["state"] == "ask" and b["day"] >= J.today()]


def tests(b):
    return [x for x in b["its"] if x.get("c") != CODE]


def bill(b):
    """(the tests' names, what they come to after the discount)"""
    xs = tests(b)
    return ", ".join(clean(x.get("n")) for x in xs), sum(float(x.get("r") or 0) for x in xs) - float(b["discount"] or 0)


class _Hold(object):
    """The database handed to the Estimate's own booking: it writes, the save is made here, with the visit's row."""

    def __init__(self, c):
        self._c = c

    def __getattr__(self, k):
        return getattr(self._c, k)

    def commit(self):
        pass


def _write(c, bid, base, visit):
    """The booking with this charge: one line more (none when it is free), the total, the amount."""
    b = booking(c, bid)
    its = tests(b)
    if visit:
        its = its + [{"c": CODE, "n": WORD, "r": visit, "k": "visit"}]
    c.execute("UPDATE lab_booking SET items=?, total=?, amount=? WHERE id=?", (json.dumps(its, ensure_ascii=False), sum(float(x.get("r") or 0) for x in its), base + visit, bid))


def wrap_book(fn):
    """lab_journey_web.book with the visit: everything else of a booking is checked, priced and kept as before."""
    def book(c, who, j):
        if str(j.get("slot") or "") != "home":
            return fn(c, who, j)
        own = who in doctors()
        r = rule()
        name = clean(j.get("place"))
        if len(name) < 3 and not own:
            raise ValueError("मोहल्ला चुनें")
        if not own and not re.search(r"[6-9]\d{9}$", re.sub(r"\D", "", str(j.get("mob") or ""))):
            raise ValueError("घर से सैंपल के लिए Mobile ज़रूरी, 10 अंक")
        place, inside = place_of(r, name) if name else ("", True)
        ensure(c)
        addr = clean(j.get("addr"))
        if place and len(addr) >= 4 and sq(place) not in sq(addr):
            j = dict(j, addr="%s, %s" % (addr[:100], place))               # the collector's map and card need the locality too
        try:
            bid, day = fn(_Hold(c), who, j)
            b = booking(c, bid)
            base = float(b["amount"] or 0)
            visit, why = charge(r, base, [x.get("c") for x in b["its"]])
            if own and j.get("visit") is not None:                         # the doctors set the charge themselves
                try:
                    v = float(j["visit"])
                except (TypeError, ValueError):
                    raise ValueError("charge")
                if not 0 <= v <= 5000:
                    raise ValueError("charge")
                visit, why = int(round(v)), why if int(round(v)) == visit else "set"
            first = None if own or not b["mobile"] else same_visit(c, b)
            if first and visit:
                visit, why = 0, "same"
            ask = not inside and not own
            _write(c, bid, base, 0 if ask else visit)
            if ask:
                c.execute("UPDATE lab_booking SET state='ask' WHERE id=?", (bid,))
            c.execute("INSERT INTO lab_home_visit (booking_id, place, visit, why, state, who, at) VALUES (?,?,?,?,?,?,?)",
                      (bid, place or clean(b["address"])[:60] or "-", visit, why, "ask" if ask else "ok", who, J.stamp()))
            c.commit()
            return bid, day
        except Exception:
            c.rollback()
            raise
    book._s1452 = True
    return book


def same_visit(c, b):
    """Another home booking of this mobile on this day that already carries the charge: one visit, one charge."""
    for o, v in rows(c, "state='ok' AND visit>0"):
        if o["id"] != b["id"] and o["day"] == b["day"] and o["mobile"] == b["mobile"] and o["state"] in ("open", "arrived"):
            return o
    return None


def doctors():
    """Dr Manoj and Dr Bhawna: the two who may say yes."""
    import lab_alerts as A                                                 # noqa: PLC0415
    return [x for x in A.desk_logins()] + [x for x in A.owner_logins()]


def answer(c, bid, who, yes, visit=0):
    """The first answer stands. -> None, or what the second one is told."""
    c.execute("BEGIN IMMEDIATE")
    v, b = row(c, bid), booking(c, bid)
    if v is None or b is None:
        c.rollback()
        return "This booking is not there any more."
    if v["state"] != "ask" or b["state"] != "ask":
        c.rollback()
        if v["ans_by"]:
            return "%s has already answered: %s." % ({"bhawna": "Dr Bhawna", "manoj": "Dr Manoj"}.get(v["ans_by"], str(v["ans_by"]).capitalize()), said(v))
        return "Reception has cancelled this booking."
    if yes:
        _n, base = bill(b)
        _write(c, bid, base, visit)
    c.execute("UPDATE lab_booking SET state=? WHERE id=? AND state='ask'", ("open" if yes else "refused", bid))
    c.execute("UPDATE lab_home_visit SET state=?, visit=?, why=CASE WHEN ? THEN 'set' ELSE why END, ans_by=?, ans_at=? WHERE booking_id=? AND state='ask'",
              ("ok" if yes else "no", visit if yes else 0, 1 if yes else 0, who, J.stamp(), bid))
    c.commit()
    return None


def said(v):
    return "no, the patient comes to the lab" if v["state"] == "no" else "yes, free" if not v["visit"] else "yes, %s for the visit" % J.inr(v["visit"])


def cancel(c, bid, who):
    """A booking that still waits, taken back by the staff. False when it waits no more."""
    n = c.execute("UPDATE lab_booking SET state='cancelled', done_by=?, done_at=? WHERE id=? AND state='ask'", (who, J.stamp(), bid)).rowcount
    if n:
        c.execute("UPDATE lab_home_visit SET state='cancelled' WHERE booking_id=?", (bid,))
    c.commit()
    return bool(n)


def told(c, bid):
    n = c.execute("UPDATE lab_home_visit SET told_at=? WHERE booking_id=? AND ans_at IS NOT NULL AND told_at IS NULL", (J.stamp(), bid)).rowcount
    c.commit()
    return bool(n)


def to_tell(c):
    """Answered, and nobody has tapped 'told the patient' yet (the day before yesterday's go by themselves)."""
    d = (dt.date.fromisoformat(J.today()) - dt.timedelta(days=1)).isoformat()
    return [(b, v) for b, v in rows(c, "ans_at IS NOT NULL AND told_at IS NULL") if b["day"] >= d and b["state"] in ("open", "refused")]


def when_en(b):
    t = J.today()
    return ", ".join(x for x in ("Today" if b["day"] == t else J.dm(b["day"]), clean(b.get("time_text"))) if x)


def pushes(c):
    """[(key, login, title, body, url, tag)] for lab_alerts: a question to the two doctors, the answer to the one who asked. No patient's name."""
    out = []
    asks = waiting(c)
    if asks:
        for b, v in asks:
            names, amt = bill(b)
            for u in doctors():
                out.append(("hv|ask|%d|%s" % (b["id"], u), u, "Home collection outside the area", "%s · %s · %s, %s" % (v["place"], when_en(b), names[:60], J.inr(amt)), ASK, "lab-home-%d" % b["id"]))
    lo = J.stamp(J.now() - dt.timedelta(hours=12))
    for b, v in to_tell(c):
        if v["who"] and (v["ans_at"] or "") >= lo:
            out.append(("hv|ans|%d|%s" % (b["id"], v["who"]), v["who"], "घर से सैंपल: %s" % v["place"],
                        "इस बार नहीं। मरीज़ को लैब आने को कहें।" if v["state"] == "no" else "हाँ, %s। मरीज़ को बता दें।" % ("फ़्री" if not v["visit"] else "Home collection %s, कुल %s" % (J.inr(v["visit"]), J.inr(b["amount"]))),
                        "/finance/lab/r/estimate", "lab-home-%d" % b["id"]))
    return out
