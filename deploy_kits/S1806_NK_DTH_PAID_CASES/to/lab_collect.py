#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_collect.py -- install 2 of the NK lab journey (NK Pathology, session 701, 14-Dec-2026). NK PATHOLOGY'S FILE.
Three kits, one install (his word 06:05 14-Dec: "all 3 together"), drawn from the owner's mock-up v6
(46e4jNkwzZgwp2d2vVcKPW -- V6_HomeJob, V6_Centre, V6_DTHStaff, the board V6_Next A; his rulings 20:28 and 20:37 13-Dec)
and S691_NK_JOURNEY_BUILD_PLAN_v1 kits 7, 9, 8:

  S1304_LAB_HOME_COLLECTION  /finance/lab/r/home  reception's Home tab (Dr Bhawna and the owner too): the home bookings
                                                  by day and time, allot to a collector; seen . collected . arrived
                             /finance/lab/c       the collector's phone (Home): only his jobs -- call, map, "देख लिया",
                                                  the payment, "सैंपल लिया" (offline-safe), the next days' jobs
  S1305_LAB_CENTRE_STAFF     /finance/lab/c       the same app for a centre's staff: सैंपल (slip from their own book,
                                                  cash / UPI / balance, Urgent) -> "NK को देना है" -> NK's status ->
                                                  "दी"; रिपोर्ट; हिसाब (their balance account)
  S1306_LAB_DTH_STAFF        /finance/lab/dth     the DTH lab staff: OPD . IPD paid . Ayushman . TPA, "सैंपल लिया", the
                                                  batch sent with a named carrier, every row's state at NK,
                                                  "वार्ड को दी"
  POST /finance/lab/c/api    every tap of the three (JSON only)

Reception's Samples page gains "रास्ते में" (centre and DTH entries on their way; one tap "आ गए → Lab No." fills the
card) and each home booking's collector line; a Save links the entry to its sample (by the tap, or by the same slip /
the same IPD). Reception's tabs gain "Home"; Dr Bhawna's desk and the owner's check page gain the home-collection
line. All by wrapping the mounted pages (bp.record), as lab_journey_web does; lab_journey_web.py, lab_journey.py and
Labmate are NOT changed. Mounted by lab_door.py (one appended block, as S1281's).

THE SWITCH: the finance setting lab.collect.on AND lab.journey.on. While either is not 1 only the owner opens these
pages (a preview; on /finance/lab/c he picks whose view) and reception's pages are exactly as before.
Logins: the collectors lab.collect.logins (default the portal logins sandeep, surendra, vikky, ranjit, shavez,
awdhesh), their names lab.collect.names (login:Name); a collector is a centre's staff when his name is among a slip
family's takers (lab_journey.FAMILIES: Vikki, Ranjit -> Dr Bhatia, Dr Mehta); the DTH lab staff lab.dth.logins (none
until his word). Staff screens Hindi with English field names; Dr Bhawna's and the owner's lines English.
Writes only lab.db: the new table lab_collect, lab_event rows (pre_entry, staff_gave) and lab_alert rows (a home
collection not allotted / not seen / not collected by its time). Mobile numbers masked on screen (tap-to-call keeps
the number in the link only).
"""
import datetime as dt
import json
import os
import re
import sys
from urllib.parse import quote

from flask import Response, jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_journey as J                                                    # noqa: E402
import lab_staff as LS                                                     # noqa: E402
import lab_journey_web as W                                                # noqa: E402
import lab_look as LK                                                     # noqa: E402 -- S1408

KIT = "S1304_S1305_S1306_LAB_COLLECT"
HOME = "/finance/lab/r/home"
APP = "/finance/lab/c"
DTH = "/finance/lab/dth"
CAPI = "/finance/lab/c/api"
DEF_COLLECT = "ranjit,vikky,shavez,surendra,shivani,alisha"          # his word 06:11 14-Dec: the collectors
DEF_CENTRE = "vikky,ranjit,surendra,alisha,shivani"                 # his word 06:11: they cover the centres, any of them
DEF_DTH = "sandeep,surendra"                                        # his word 06:11: no fixed DTH staff; either covers
DEF_NAMES = ("sandeep:Sandeep,surendra:Surendra,vikky:Vikki,ranjit:Ranjit,shavez:Shavez,awdhesh:Avdesh,"
             "shivani:Shivani,alisha:Alisha")
CENTRE_FAMS = ("Dr Bhatia", "Dr Mehta", "Dr Anju", "Dr Renuka")
DTH_KINDS = ("dth_opd", "dth_ipd", "dth_ayushman", "dth_tpa")
DTH_T = {"opd": "dth_opd", "ipd": "dth_ipd", "ayushman": "dth_ayushman", "tpa": "dth_tpa"}
T_OF = dict((v, k) for k, v in DTH_T.items())
LOOK_DAYS = 3                    # the staff apps' rows: today and the two days before
REP_DAYS = 7                     # reports handed to a staff: the last 7 days
ALLOT_BEFORE = 120               # minutes before a home job's time: not allotted -> reception + Dr Bhawna
LATE_AFTER = 60                  # minutes after: not collected -> reception + Dr Bhawna
SCHEMA = (
    "CREATE TABLE IF NOT EXISTS lab_collect (id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL,"
    " booking_id INTEGER, staff TEXT, place TEXT, day TEXT NOT NULL, slip_no TEXT, ipd_no TEXT, receipt_no TEXT,"
    " cash REAL, upi REAL, balance REAL, urgent INTEGER NOT NULL DEFAULT 0, state TEXT NOT NULL, allot_by TEXT,"
    " allot_at TEXT, seen_at TEXT, taken_at TEXT, taken_offline INTEGER NOT NULL DEFAULT 0, sent_at TEXT,"
    " sent_with TEXT, sample_id INTEGER, arrived_by TEXT, arrived_at TEXT, given_at TEXT, given_by TEXT, who TEXT,"
    " at TEXT, cancelled_at TEXT, cancelled_by TEXT, bkey TEXT, bill_day TEXT)",
    "CREATE UNIQUE INDEX IF NOT EXISTS lab_collect_bk ON lab_collect (booking_id) WHERE booking_id IS NOT NULL",
    "CREATE INDEX IF NOT EXISTS lab_collect_sd ON lab_collect (state, day)",
)
COLS = ("id", "kind", "booking_id", "staff", "place", "day", "slip_no", "ipd_no", "receipt_no", "cash", "upi",
        "balance", "urgent", "state", "allot_by", "allot_at", "seen_at", "taken_at", "taken_offline", "sent_at",
        "sent_with", "sample_id", "arrived_by", "arrived_at", "given_at", "given_by", "who", "at", "bkey", "bill_day")
OPEN_PRE = ("here", "sent")
# S1619_LAB_CENTRE_NO_LABNO (NK, session 771, 25-Dec-2026; his 16:14): "the collectors will only add their details of sample, the pick and
# the booking slip number; the lab number is assigned when the sample is entered here by reception." Shivani, sitting at Dr Anju's, saved
# a Dr Anju slip through reception's own form, whose Lab No. box is filled 'last + 1': the sample took Lab No. 5 before it reached NK and
# the next patient was refused at 5. Now a slip of a centre's book (CENTRE_FAMS) saved on reception's form for today, with no arrival
# tap ('pe'), no home booking and no Labmate bill of that slip yet, is written as the centre's entry 'on its way' (raaste mein) with NO
# Lab No.; reception gives the Lab No. when it arrives ('aa gaye -> Lab No.'), and Labmate's own bill links it as before (bill_links).


# ------------------------------------------------------------------------------------------------- mounting
def attach(bp, fin_db_getter=None):
    """Called by lab_door.py at import time, after lab_journey_web has put its routes on bp."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    bp.add_url_rule(HOME, "s1304_home", home_page)
    bp.add_url_rule(APP, "s1304_app", app_page)
    bp.add_url_rule(DTH, "s1306_dth", dth_page)
    bp.add_url_rule(CAPI, "s1304_api", api, methods=["POST"])
    bp.record(_wrap_pages)
    return bp


WRAPS = {}


def _wrap_pages(state):
    """Reception's pages, Dr Bhawna's desk and the owner's check page gain this install's lines -- only while the
    switch is on (the owner: always, a preview). Any fault inside a wrapper: the page exactly as before."""
    vf = state.app.view_functions
    for ep, fn in list(vf.items()):
        tail = ep.rsplit(".", 1)[-1]
        w = {"s1282_samples": _w_samples, "s1282_reports": _w_tabs, "s1282_books": _w_tabs,
             "s1297_estimate": _w_tabs, "s1282_api": _w_api, "s1284_desk": _w_summary,
             "s1284_check": _w_summary, "s1198_subah": _w_subah}.get(tail)
        if w is not None and not getattr(fn, "_s1304", False):
            vf[ep] = w(fn)
            vf[ep]._s1304 = True
            WRAPS[tail] = True


# ---------------------------------------------------------------------------------------------------- who may
def on():
    return W.on() and str(LS.setting("lab.collect.on", "0")).strip() == "1"


def _list(key, default):
    v = LS.setting(key, "") or default
    out = []
    for w in (v or "").split(","):
        w = w.strip().lower()
        if w and w not in out:
            out.append(w)
    return out


def collectors():
    return _list("lab.collect.logins", DEF_COLLECT)


def dth_logins():
    return _list("lab.dth.logins", DEF_DTH)


def centre_logins():
    return _list("lab.centre.logins", DEF_CENTRE)


def names():
    out = {}
    for p in (LS.setting("lab.collect.names", "") or DEF_NAMES).split(","):
        if ":" in p:
            k, v = p.split(":", 1)
            if k.strip() and v.strip():
                out[k.strip().lower()] = v.strip()
    return out


def name_of(login):
    return names().get((login or "").lower(), (login or "").capitalize())


def families_of(login):
    """The centres' slip families for a centre's staff -- every centre (his word 06:11: whoever is free covers any
    centre): [(from, to, english, hindi)]; none for a login that is not a centre's staff."""
    if (login or "").lower() not in centre_logins():
        return []
    return [(a, z, en, hi) for a, z, en, hi, tk in J.FAMILIES if en in CENTRE_FAMS]


def _staff_all():
    out = []
    for x in collectors() + centre_logins():
        if x not in out:
            out.append(x)
    return out


def is_owner(u):
    return LS.is_owner(u)


def may_collect(u):
    return is_owner(u) or (on() and bool(u) and (u in collectors() or u in centre_logins()))


def may_dth(u):
    return is_owner(u) or (on() and bool(u) and u in dth_logins())


def may_home(u):
    return is_owner(u) or (on() and bool(u) and (u in W.rec_logins() or u in W.desk_logins()))


def acting(u, j=None):
    """The staff whose view / tap this is: the login itself; the owner may name a collector (?as= / 'as')."""
    a = ((j or {}).get("as") if j is not None else request.args.get("as")) or ""
    a = str(a).strip().lower()
    if is_owner(u):
        return a if (a in collectors() or a in centre_logins()) else ""
    return u


# --------------------------------------------------------------------------------------------------- data
def con():
    c = J.con()
    for s in SCHEMA:
        c.execute(s)
    if "amt" not in J.cols(c, "lab_collect"):                              # S1802: what a DTH cash patient paid at DTH, by its receipt
        try:
            c.execute("ALTER TABLE lab_collect ADD COLUMN amt REAL")
        except Exception:                                                  # noqa: BLE001 (another worker added it)
            pass
    for k in ("dbal", "ddisc"):                                            # S1804: what a DTH cash patient still owes, and was let off
        if k not in J.cols(c, "lab_collect"):
            try:
                c.execute("ALTER TABLE lab_collect ADD COLUMN %s REAL" % k)
            except Exception:                                              # noqa: BLE001 (another worker added it)
                pass
    c.execute("CREATE TABLE IF NOT EXISTS lab_dth_rcv (id INTEGER PRIMARY KEY AUTOINCREMENT, cid INTEGER NOT NULL, receipt_no TEXT, amt REAL NOT NULL DEFAULT 0, disc REAL NOT NULL DEFAULT 0,"
              " who TEXT, at TEXT NOT NULL, gone_at TEXT, gone_by TEXT)")
    if "via" not in J.cols(c, "lab_dth_rcv"):                              # S1806: 'hospital' = paid with the hospital's discharge bill
        try:
            c.execute("ALTER TABLE lab_dth_rcv ADD COLUMN via TEXT")
        except Exception:                                                  # noqa: BLE001 (another worker added it)
            pass
    c.commit()
    return c


def rupees(v, what):
    """S1804: a typed amount in whole rupees; None when empty or 0."""
    v = re.sub(r"[,\s₹]", "", str(v or ""))
    if v and not re.fullmatch(r"\d{1,6}", v):
        raise ValueError("%s सही नहीं — सिर्फ़ नंबर लिखें" % what)
    return int(v or 0) or None


def dth_asked(c, its):
    """S1806: what the lab asks the DTH staff: their amount or receipt number is not Labmate's."""
    import lab_dthfix as F                                                 # noqa: PLC0415
    out, n, done = "", 0, set()
    for x, i in F.asked(c):
        if i in done:
            continue
        done.add(i)
        r = one(c, i)
        a = c.execute("SELECT amt, dbal, ddisc FROM lab_collect WHERE id=?", (i,)).fetchone()
        b = c.execute("SELECT name FROM bills WHERE source=? AND refno=?", tuple(x["bkey"].split("|", 1))).fetchone()
        n += 1
        v = lambda y: int(round(y)) if y else ""                           # noqa: E731
        out += ("<div class='cd' style='border-left:5px solid #9E2318'><div class='ln'><b>%s · %s</b> · %s</div><div class='sm2'>आपने लिखा: <b>%s</b></div><div class='sm2'>Labmate में: <b>%s</b></div><div><div class='lbl'>Receipt no.</div>"
                "<input class='in' id='ar%d' inputmode='numeric' value='%s' style='width:100%%'></div><div class='pay'><div><div class='lbl'>Amount ₹</div><input class='in' id='aa%d' inputmode='numeric' maxlength='6' value='%s'></div>"
                "<div><div class='lbl'>Balance ₹</div><input class='in' id='ab%d' inputmode='numeric' maxlength='6' value='%s'></div><div><div class='lbl'>Discount ₹</div><input class='in' id='ad%d' inputmode='numeric' maxlength='6' "
                "value='%s'></div></div>%s<div class='row'><button class='bt f1' onclick=\"cpost({a:'dth_fix',id:%d,receipt:cv('ar%d'),amt:cv('aa%d'),bal:cv('ab%d'),disc:cv('ad%d'),wid:'a%d'},this)\">सुधारकर Save</button>"
                "<button class='bt2' onclick=\"cpost({a:'dth_stands',id:%d,wid:'a%d'},this)\">हमारा सही है</button></div></div>") % (
                    esc(("IPD %s" % r["ipd_no"]) if r["ipd_no"] else "Slip %s" % (r["slip_no"] or "")), esc(J.dm(r["day"])), esc((b or ("",))[0] or ""), esc(x["ours"]), esc(x["lab"]), i, esc(r["receipt_no"] or ""), i, v(a[0]), i, v(a[1]),
                    i, v(a[2]), errbox("a%d" % i), i, i, i, i, i, i, i, i)
    return "<section><h2>लैब पूछ रही है · %d</h2>%s</section>" % (n, out) if n else ""


def dth_convert(c, its, ipd):
    """S1806: a paid patient who became Ayushman / TPA: that IPD's paid entries, each with the two taps."""
    ls = ""
    if ipd:
        for r in rows(c, "kind='dth_ipd' AND ipd_no=? AND state<>'cancelled' AND day>=?", (ipd, since(60)))[::-1]:
            i, nm = r["id"], (item_of(its, r) or {}).get("name") or ""
            ls += ("<div class='cd'><div class='ln'><b>IPD %s · %s</b>%s</div><div class='sm2 mu'>IPD paid%s</div>%s<div class='row'>%s</div></div>") % (
                esc(ipd), esc(J.dm(r["day"])), (" · " + esc(nm)) if nm else "", esc(dth_paid_words(c, r)), errbox("v%d" % i),
                "".join("<button class='bt2 f1' onclick=\"cpost({a:'dth_conv',id:%d,to:'%s',wid:'v%d'},this)\">%s करें</button>" % (i, k, i, J.KIND_EN[k]) for k in ("dth_ayushman", "dth_tpa")))
        ls = ls or "<div class='cd'>इस IPD की कोई paid एंट्री नहीं मिली।</div>"
    return ("<section><details%s><summary style='min-height:44px;font-weight:700;color:#0B5F5F'>Paid मरीज़ Ayushman / TPA में बदल गया?</summary><div class='cd'><div class='sm2'>जो पैसा मरीज़ दे चुका है, वह paid ही रहेगा। "
            "सिर्फ़ वही जाँच बदलें जिसका पैसा अब Ayushman / TPA से आएगा।</div><div class='lbl'>IPD no.</div><div class='row'><input class='in f1' id='vi' inputmode='numeric' maxlength='7' value='%s'><button class='bt2' "
            "onclick=\"location.href='%s?t=ipd&conv='+encodeURIComponent(cv('vi'))\">खोजें</button></div></div>%s</details></section>") % (" open" if ipd else "", esc(ipd or ""), DTH, ls)


def dth_rcv(c, rid):
    return c.execute("SELECT id, receipt_no, amt, disc, who, at, via FROM lab_dth_rcv WHERE cid=? AND gone_at IS NULL ORDER BY id", (rid,)).fetchall()


def dth_left(c, rid):
    """S1804: what is still due of a DTH cash entry."""
    x = c.execute("SELECT dbal FROM lab_collect WHERE id=?", (rid,)).fetchone()
    return max(0, round(((x[0] if x else 0) or 0) - sum((r[2] or 0) + (r[3] or 0) for r in dth_rcv(c, rid)), 2))


def dth_balances(c, its, u):
    """S1804: the DTH cash patients with a balance, oldest first, each with the boxes to take it; what was taken today stays below, to be undone."""
    out, n, total = "", 0, 0
    for r in rows(c, "kind IN ('dth_opd','dth_ipd') AND state<>'cancelled' AND COALESCE(dbal,0)>0"):
        left = dth_left(c, r["id"])
        got = [x for x in dth_rcv(c, r["id"]) if x[5][:10] == J.today()]
        if not left and not got:
            continue
        i, nm = r["id"], (item_of(its, r) or {}).get("name") or ""
        h = "<div class='ln'><b>%s%s</b></div><div class='sm2 mu'>%s · %s</div>" % (
            esc(("IPD %s" % r["ipd_no"]) if r["ipd_no"] else "Slip %s" % (r["slip_no"] or "")), (" · " + esc(nm)) if nm else "", esc(J.dm(r["day"])), "बाकी %s" % J.inr(left) if left else "बाकी पूरा")
        if left:
            n, total = n + 1, total + left
            h = ("<div class='row'><div class='f1'>%s</div><button class='bt2' onclick=\"cshow('rb%d',1)\">पैसा मिला</button></div><div id='rb%d' style='display:none'><div class='pay'><div><div class='lbl'>Receipt no.</div>"
                 "<input class='in' id='rr%d' inputmode='numeric'></div><div><div class='lbl'>Amount ₹</div><input class='in' id='ra%d' inputmode='numeric' maxlength='6' value='%d'></div><div><div class='lbl'>Discount ₹</div>"
                 "<input class='in' id='rd%d' inputmode='numeric' maxlength='6'></div></div><label class='row' style='font-size:15px'><input type='checkbox' id='rh%d' style='width:22px;height:22px'> <b>पैसा hospital के discharge बिल में मिला</b></label>"
                 "%s<button class='big dark' onclick=\"cpost({a:'dth_rcv',hosp:document.getElementById('rh%d').checked?1:0,id:%d,receipt:cv('rr%d'),amt:cv('ra%d'),disc:cv('rd%d'),wid:'r%d'},this)\">Save</button></div>") % (
                     h, i, i, i, i, left, i, i, errbox("r%d" % i), i, i, i, i, i, i)
        for x in got:
            h += "<div class='row'><div class='f1 sm2'>✓ आज मिला%s%s%s</div>%s</div>" % (
                (" · R-%s" % esc(x[1])) if x[1] else " · hospital बिल" if x[6] else "", (" · %s" % J.inr(x[2])) if x[2] else "", (" · Discount %s" % J.inr(x[3])) if x[3] else "",
                "<button class='x' onclick=\"arm(this,function(){cpost({a:'dth_rcv_x',id:%d})})\">हटाएँ</button>" % x[0] if x[4] == u or is_owner(u) else "")
        out += "<div class='cd'>%s</div>" % h
    return "<section><h2>बाकी पैसा · %d%s</h2>%s</section>" % (n, (" · %s" % J.inr(total)) if total else "", out) if out else ""


def dth_paid_words(c, r):
    """S1802: ' · R-2096 · ₹600' of a DTH cash entry, what there is of it."""
    x = c.execute("SELECT amt, dbal, ddisc FROM lab_collect WHERE id=?", (r["id"],)).fetchone() or (None, None, None)
    left = dth_left(c, r["id"]) if x[1] else 0
    return "".join(((" · R-%s" % r["receipt_no"]) if r["receipt_no"] else "", (" · %s" % J.inr(x[0])) if x[0] else "", (" · Balance %s" % J.inr(left)) if left else " · Balance मिला" if x[1] else "",
                    (" · Discount %s" % J.inr(x[2])) if x[2] else ""))


def receipt_used(c, rc, kind, ipd, day):
    """S1802: another DTH entry of the last 60 days with this receipt number (the same IPD's own second sample is not one)."""
    d60 = (dt.date.fromisoformat(day) - dt.timedelta(days=60)).isoformat()
    for d, i, s in c.execute("SELECT day, ipd_no, slip_no FROM lab_collect WHERE receipt_no=? AND state<>'cancelled' AND day>=? AND kind IN ('dth_opd','dth_ipd')", (rc, d60)):
        if not (kind == "dth_ipd" and i == ipd):
            return "रसीद %s पहले से %s (%s) पर लिखी है।" % (rc, ("IPD %s" % i) if i else "स्लिप %s" % s, J.dm(d))
    x = c.execute("SELECT at FROM lab_dth_rcv WHERE receipt_no=? AND gone_at IS NULL AND at>=?", (rc, d60)).fetchone()      # S1804
    return "रसीद %s पहले से एक बाकी पैसे पर लिखी है (%s)।" % (rc, J.dm(x[0][:10])) if x else None


def rows(c, where, args=()):
    return [dict(zip(COLS, r)) for r in c.execute("SELECT %s FROM lab_collect WHERE %s ORDER BY day, id"
                                                  % (", ".join(COLS), where), args)]


def one(c, rid):
    r = rows(c, "id=?", (rid,)) if rid else []
    return r[0] if r else None


def home_row(c, bid):
    r = rows(c, "booking_id=? AND kind='home'", (bid,))
    return r[0] if r else None


def since(n):
    return (dt.date.fromisoformat(J.today()) - dt.timedelta(days=n)).isoformat()


def mask(m):
    m = re.sub(r"\D", "", m or "")
    return (m[:2] + "XXXX" + m[-4:]) if len(m) >= 8 else m


def maps_url(addr):
    a = (addr or "").strip()
    if a and "bareilly" not in a.lower():
        a += ", Bareilly"
    return "https://www.google.com/maps/search/?api=1&query=" + quote(a)


def due_of(b):
    """A home job's time: the first H or H:MM in what reception typed (pm / शाम after noon); else 08:00."""
    t = b.get("time_text") or ""
    h, mi = 8, 0
    m = re.search(r"(\d{1,2})(?:[:.](\d{2}))?", t)
    if m:
        h, mi = int(m.group(1)), int(m.group(2) or 0)
        if h < 12 and re.search(r"pm|p\.m|शाम|दोपहर|रात", t, re.I):
            h += 12
        if h > 23 or mi > 59:
            h, mi = 8, 0
    d = dt.date.fromisoformat(b["day"])
    return dt.datetime(d.year, d.month, d.day, h, mi, tzinfo=J.IST)


def client_time(v):
    """The phone's own time of a tap (offline-safe): kept when within the last 36 hours, else the server's."""
    t = J.parse_t(v) if v else None
    n = J.now()
    if t is None or t > n + dt.timedelta(minutes=5) or t < n - dt.timedelta(hours=36):
        return J.stamp(), 0
    return J.stamp(t), (1 if (n - t) > dt.timedelta(minutes=2) else 0)


def home_bookings(c, lo=None, hi=None, states=("open",)):
    q = "slot='home' AND state IN (%s)" % ",".join("'%s'" % s for s in states)
    a = []
    if lo:
        q += " AND day>=?"
        a.append(lo)
    if hi:
        q += " AND day<=?"
        a.append(hi)
    return W._bk_rows(c, q, tuple(a))


def money3(j):
    return J.money(j.get("cash")), J.money(j.get("upi")), J.money(j.get("bal") if "bal" in j else j.get("balance"))


class Items(object):
    """J.items per day, looked up by sample id or Labmate key (one J.items per day per request)."""

    def __init__(self, c):
        self.c, self.days, self.by_sid, self.by_bk = c, set(), {}, {}

    def day(self, d):
        if d and d not in self.days:
            self.days.add(d)
            for x in J.items(self.c, d):
                if x["sid"]:
                    self.by_sid[x["sid"]] = x
                if x["bkey"]:
                    self.by_bk[x["bkey"]] = x

    def of(self, sid=None, bk=None, day=None):
        if sid and sid not in self.by_sid:
            s = J.sample(self.c, sid)
            if s:
                self.day(s["day"])
        if bk and bk not in self.by_bk and day:
            self.day(day)
        return self.by_sid.get(sid) if sid else self.by_bk.get(bk)


def item_of(its, r):
    if r.get("sample_id"):
        return its.of(sid=r["sample_id"])
    if r.get("bkey"):
        return its.of(bk=r["bkey"], day=r.get("bill_day"))
    return None


def bill_links(c):
    """A centre / DTH entry still open whose Labmate bill has come (the same slip as Labmate's Req. No, or the same
    IPD no., from the entry's day to 2 days on): linked to that bill -- to its sample when reception's entry already
    claims the bill, else to the bill itself. Works with or without reception's entry. Exactly one bill, else none."""
    if not J.has(c, "bills"):
        return 0
    bc = J.cols(c, "bills")
    n = 0
    for r in rows(c, "state IN ('here','sent') AND kind<>'home' AND day>=?", (since(2),)):
        hi = (dt.date.fromisoformat(r["day"]) + dt.timedelta(days=2)).isoformat() + " 99"
        sid = slip_sample(c, r, hi)                    # S1727: reception's entry of the very same slip, however it was entered
        if sid:
            link(c, r["id"], sid, "slip")
            n += 1
            continue
        if r["slip_no"] and "req_no" in bc:
            col, v = "req_no", J.norm_num(r["slip_no"])
        elif r["ipd_no"] and "ipd_no" in bc:
            col, v = "ipd_no", J.norm_num(r["ipd_no"])
        else:
            continue
        found = [(x[0], x[1], x[2]) for x in c.execute(
            "SELECT source, refno, substr(bill_date,1,10), %s FROM bills WHERE source=? AND COALESCE(cancelled,0)=0 AND"
            " bill_date>=? AND bill_date<=?" % col, (J.MACHINE, r["day"], hi)) if J.norm_num(x[3]) == v]
        if not found and r["kind"] == "centre":
            found = by_referrer(c, r, hi, bc)
        if len(found) > 1:                             # S1604: a second sample of the same IPD on a day -- the bill another
            found = [x for x in found if not _claimed(c, J.bkey(x[0], x[1]), r["id"])]      # entry already claims is not this one's
        if len(found) != 1:
            continue
        bk = J.bkey(found[0][0], found[0][1])
        if c.execute("SELECT 1 FROM lab_collect WHERE bkey=? AND id<>?", (bk, r["id"])).fetchone():
            continue
        m = c.execute("SELECT sample_id FROM lab_match WHERE bkey=?", (bk,)).fetchone()
        if m and m[0]:
            if c.execute("SELECT 1 FROM lab_collect WHERE sample_id=?", (m[0],)).fetchone():
                continue
            link(c, r["id"], m[0], "labmate")
        else:
            c.execute("UPDATE lab_collect SET state='arrived', bkey=?, bill_day=?, arrived_by='labmate', arrived_at=?"
                      " WHERE id=? AND state IN ('here','sent')", (bk, found[0][2], J.stamp(), r["id"]))
            J.add_event(c, "pre_entry", "labmate", None, bk, value=json.dumps(
                {"id": r["id"], "kind": r["kind"], "staff": r["staff"], "at": r["at"]}, ensure_ascii=False))
            c.commit()
        n += 1
    return n


def slip_sample(c, r, hi):
    """S1727 (his OK 29-Dec-2026 21:51): the one sample entered at reception with this entry's own slip number, of the same slip book and
    the same days, that no other entry holds -- so the slip's photo shows on its card. Not certain in every point = None."""
    slip = J.norm_num(r["slip_no"])
    if not slip or r["kind"] not in ("centre", "dth_opd"):
        return None
    xs = [(i, k, b) for i, k, b, s in c.execute("SELECT id, kind, book, slip_no FROM lab_sample WHERE cancelled_at IS NULL AND day>=? AND day<=?", (r["day"], hi))
          if J.norm_num(s) == slip]
    if len(xs) != 1:
        return None
    sid, kind, book = xs[0]
    if not (book == r["place"] if r["kind"] == "centre" else kind == "dth_opd" or book == "DTH OPD"):
        return None
    for i, s, x in c.execute("SELECT id, slip_no, sample_id FROM lab_collect WHERE cancelled_at IS NULL AND id<>?", (r["id"],)):
        if x == sid or J.norm_num(s) == slip:
            return None
    m = c.execute("SELECT bkey FROM lab_match WHERE sample_id=?", (sid,)).fetchone()
    if m and m[0] and c.execute("SELECT 1 FROM lab_collect WHERE bkey=? AND id<>?", (m[0], r["id"])).fetchone():
        return None
    return sid


def _claimed(c, bk, rid):
    if c.execute("SELECT 1 FROM lab_collect WHERE bkey=? AND id<>?", (bk, rid)).fetchone():
        return True
    m = c.execute("SELECT sample_id FROM lab_match WHERE bkey=?", (bk,)).fetchone()
    return bool(m and m[0] and c.execute("SELECT 1 FROM lab_collect WHERE sample_id=? AND id<>?", (m[0], rid)).fetchone())


def by_referrer(c, r, hi, bc):
    """S1310 (his 06:25): a centre's entry whose slip Labmate did not carry in Req. No -- the one unclaimed self-paying
    bill of the same days whose referring doctor names this centre and whose amount is the entry's cash + UPI + balance.
    Exactly one, else none."""
    if not hasattr(J, "centre_of_ref") or "refby" not in bc or "req_no" not in bc:
        return []
    amt = float(r["cash"] or 0) + float(r["upi"] or 0) + float(r["balance"] or 0)
    if amt <= 0:
        return []
    out = []
    for src, ref, bd, rb, co, net, req in c.execute(
            "SELECT source, refno, substr(bill_date,1,10), refby, company, net, req_no FROM bills WHERE source=? AND"
            " COALESCE(cancelled,0)=0 AND bill_date>=? AND bill_date<=?", (J.MACHINE, r["day"], hi)):
        if (J.norm_num(req) or "").isdigit():
            continue                                   # a bill with its own slip belongs to that slip
        if J.centre_of_ref(rb, co) != r["place"] or abs(float(net or 0) - amt) > 0.5:
            continue
        if not _claimed(c, J.bkey(src, ref), r["id"]):
            out.append((src, ref, bd))
    return out


def gave_ev(d):
    return J.last_of(d["events"], "staff_gave") if d else None


def handed_to(c, nm, lo):
    """handed_over events to this name since lo: [(sample_id, bkey, at, value)] newest first."""
    out = []
    for sid, bk, at, val in c.execute("SELECT sample_id, bkey, at, value FROM lab_event WHERE kind='handed_over' AND"
                                      " at>=? ORDER BY at DESC, id DESC", (lo,)):
        try:
            v = json.loads(val or "{}")
        except ValueError:
            continue
        if (v.get("to") or "").strip().lower() == (nm or "").lower():
            out.append((sid, bk, at, v))
    return out


# ---------------------------------------------------------------------------------------------- the alerts
def home_alerts(c):
    """A home job not allotted 2 h before its time, not seen by its time, not collected an hour after: reception
    (Hindi) and Dr Bhawna (English), once each. Only while the switch is on."""
    if not on():
        return 0
    n, now = 0, J.now()
    for b in home_bookings(c, since(7), J.today()):
        due = due_of(b)
        r = home_row(c, b["id"])
        tag = "%s %s · %s" % (J.dm(b["day"]), due.strftime("%H:%M"), b.get("name") or "—")
        cases = []
        if (r is None or r["state"] == "cancelled") and J.mins(now, due) >= -ALLOT_BEFORE:
            cases.append(("allot", "Home collection %s — अभी किसी को नहीं दिया" % tag,
                          "Home collection %s — not allotted yet" % tag))
        elif r is not None and r["state"] == "allotted" and J.mins(now, due) >= 0:
            nm = name_of(r["staff"])
            cases.append(("seen", "Home collection %s — %s ने अभी देखा नहीं" % (tag, nm),
                          "Home collection %s — %s has not seen it" % (tag, nm)))
        if r is not None and r["state"] in ("allotted", "seen") and J.mins(now, due) >= LATE_AFTER:
            nm = name_of(r["staff"])
            cases.append(("late", "Home collection %s — सैंपल अभी नहीं लिया (%s)" % (tag, nm),
                          "Home collection %s — not collected yet (%s)" % (tag, nm)))
        for k, hi, en in cases:
            for to, text in (("reception", hi), ("bhawna", en)):
                cur = c.execute("INSERT OR IGNORE INTO lab_alert (akey, sample_id, bkey, level, to_whom, text, at)"
                                " VALUES (?,NULL,NULL,?,?,?,?)", ("home|%d|%s|%s" % (b["id"], k, to),
                                                                  "red" if k == "late" else "amber", to, text,
                                                                  J.stamp()))
                n += cur.rowcount or 0
    c.commit()
    return n


# ------------------------------------------------------------------------------------------------------ shell
CSS = (".hm .tel{font-weight:700}.hm .ok{color:#1f6b45;font-weight:700}.pill{border-radius:10px;padding:2px 9px;"
       "font-size:13px;font-weight:700;display:inline-block;white-space:nowrap}.p-here{background:#fff4dc;"
       "color:#8a5a00}.p-lab{background:#f1ece4;color:#7a5a2e}.p-pr{background:#fff4dc;color:#8a5a00}.p-rep{"
       "background:#e6eefb;color:#1d4f91}.p-give{background:#fdeeee;color:#a12626}.p-done{background:#e3f2ec;"
       "color:#1f6b45}.p-way{background:#e8f3f3;color:#0B5F5F}.qmsg{background:#fff4dc;border:1px solid #e7c98a;"
       "color:#8a5a00;border-radius:8px;padding:6px 8px;font-size:13px;display:none}.pk{display:flex;gap:8px;"
       "align-items:center}.pk input{width:22px;height:22px}.sec{font-size:13px;color:#56636f;font-weight:700;"
       "margin:2px 0}.dis{background:#eef1f3!important}")
CJS = r"""
var CAPI='%CAPI%',ME='%ME%',QK='labq_'+ME;
function nowl(){var d=new Date();function p(x){return('0'+x).slice(-2)}return d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+
 p(d.getDate())+' '+p(d.getHours())+':'+p(d.getMinutes())}
function qget(){try{return JSON.parse(localStorage.getItem(QK)||'[]')}catch(e){return[]}}
function qset(a){try{localStorage.setItem(QK,JSON.stringify(a))}catch(e){}}
function qshow(){var a=qget(),e=document.getElementById('qm');if(e){e.style.display=a.length?'block':'none';
 e.textContent=a.length?('नेट नहीं — '+a.length+' टैप फ़ोन में रखे हैं, नेट आते ही जाएँगे'):''}}
function send(b){return fetch(CAPI,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},
 body:JSON.stringify(b)}).then(function(r){return r.json()})}
function cpost(b,el){if(el){el.disabled=true}if(b.q&&!b.tc){b.tc=nowl()}if(window.AS){b.as=window.AS}
 send(b).then(function(j){if(j.ok){if(j.go){location.href=j.go}else{location.reload()}return}
  if(j.warn){var w=document.getElementById('warn'+(b.wid||''));if(w){w.style.display='block';w.textContent=j.warn}
   b.confirm=1;if(el){el.disabled=false;el.textContent='Save दोबारा';el.onclick=function(){cpost(b,el)}}return}
  var e=document.getElementById('err'+(b.wid||''));if(e){e.style.display='block';e.textContent=j.error||'नहीं हुआ'}
  else{alert(j.error||'नहीं हुआ')}if(el){el.disabled=false}})
 .catch(function(){if(b.q){var a=qget();a.push(b);qset(a);qshow();if(el){el.textContent='✓ फ़ोन में रखा'}}
  else{alert('नेट नहीं है — फिर से कीजिए');if(el){el.disabled=false}}})}
function flush(){var a=qget();if(!a.length){qshow();return}var b=a[0];send(b).then(function(j){var x=qget();x.shift();
 qset(x);if(!j.ok&&!j.warn){alert(j.error||'नहीं हुआ')}if(x.length){flush()}else{location.reload()}}).catch(function(){qshow()})}
function cv(id){var e=document.getElementById(id);return e?e.value.trim():''}
function cshow(id,on){var e=document.getElementById(id);if(e){e.style.display=on?'block':'none'}}
function arm(el,fn){if(el.getAttribute('data-arm')){fn();return}el.setAttribute('data-arm','1');el.classList.add('red');
 el.textContent='पक्का?'}
window.addEventListener('online',flush);setInterval(flush,20000);setTimeout(flush,800);
"""


def shell(title, body, me="", code=200, lang="hi"):
    r = W.shell(title, body, code, lang)
    r.set_data(r.get_data(as_text=True).replace("</style>", CSS + "</style>", 1)
               .replace("</script>", CJS.replace("%CAPI%", CAPI).replace("%ME%", re.sub(r"[^a-z0-9_]", "", me or "x"))
                        + "</script>", 1))
    return r


def closed(title):
    return W.closed(title)


def broken(title, ex):
    return W.broken(title, ex)


def preview(u, extra=""):
    if on() or not is_owner(u):
        return ""
    return ("<div class='warn'>Preview — collection apps OFF (finance settings lab.collect.on and lab.journey.on). "
            "Staff do not see these pages; only you do.%s</div>" % extra)


def esc(x):
    return LS.esc(x)


def tabs(items, active):
    return "<div class='tabs'>%s</div>" % "".join(
        "<a class='%s' href='%s'>%s</a>" % ("on" if k == active else "", esc(h), w) for k, h, w in items)


def errbox(wid=""):
    return ("<div class='warn' id='warn%s' style='display:none'></div><div class='err' id='err%s' style='display:none'>"
            "</div>" % (wid, wid))


def pay_boxes(p, amt=None):
    v = lambda x: (" value='%d'" % int(round(x))) if x else ""                              # noqa: E731
    a = amt or {}
    return ("<div class='pay'><div><div class='lbl'>Cash ₹</div><input class='in' id='%sc' inputmode='numeric'%s></div>"
            "<div><div class='lbl'>UPI ₹</div><input class='in' id='%su' inputmode='numeric'%s></div><div><div "
            "class='lbl'>Balance ₹</div><input class='in' id='%sb' inputmode='numeric'%s></div></div>"
            % (p, v(a.get("cash")), p, v(a.get("upi")), p, v(a.get("balance"))))


def paid_words(r):
    bits = ["%s %s" % (n, J.inr(r[k])) for k, n in (("cash", "Cash"), ("upi", "UPI"), ("balance", "Balance")) if r.get(k)]
    return " + ".join(bits) or "₹0"


def _hm(stamp_s):
    return (stamp_s or "")[11:16]


def _when(stamp_s):
    if not stamp_s:
        return ""
    return (_hm(stamp_s) if stamp_s[:10] == J.today() else "%s %s" % (J.dm(stamp_s[:10]), _hm(stamp_s)))


# ================================================================================ S1304 the home collections
def _bk_line(b):
    due = due_of(b)
    return "%s %s · %s · %s%s" % ("आज" if b["day"] == J.today() else J.dm(b["day"]), b.get("time_text") or
                                  due.strftime("%H:%M"), esc(W._bk_tests(b)), J.inr(b["amount"]),
                                  " <span class='chipf'>Fasting</span>" if b["fasting"] else "")


def _state_words(r, lang="hi"):
    """The collector's progress on one home job, for reception / the desk."""
    if r is None or r["state"] == "cancelled":
        return "<span class='late'>%s</span>" % ("अभी किसी को नहीं दिया" if lang == "hi" else "not allotted")
    nm = esc(name_of(r["staff"]))
    bits = [nm]
    if r["seen_at"]:
        bits.append("%s %s ✓" % ("देख लिया" if lang == "hi" else "seen", _when(r["seen_at"])))
    else:
        bits.append("<span class='mu'>%s</span>" % ("देखा नहीं" if lang == "hi" else "not seen yet"))
    if r["taken_at"]:
        bits.append("%s %s ✓ · %s%s" % ("सैंपल लिया" if lang == "hi" else "collected", _when(r["taken_at"]),
                                       esc(paid_words(r)), (" (offline)" if r["taken_offline"] else "")))
    if r["state"] == "arrived":
        bits.append("NK ✓")
    return " · ".join(bits)


def home_page():
    u = LS.user()
    if not may_home(u):
        return closed("Home collection")
    lang = "en" if (u in W.desk_logins() and u not in W.rec_logins()) else "hi"
    tr = (lambda hi, en: hi) if lang == "hi" else (lambda hi, en: en)                     # noqa: E731
    try:
        c = con()
    except Exception as ex:                                                # noqa: BLE001
        return broken("Home collection", ex)
    try:
        home_alerts(c)
        t = J.today()
        now_b = home_bookings(c, since(7), t)
        later = home_bookings(c, (dt.date.fromisoformat(t) + dt.timedelta(days=1)).isoformat(), None)
        done = home_bookings(c, t, t, states=("arrived",))
        cl = collectors()

        def card(b, i):
            r = home_row(c, b["id"])
            taken = r is not None and r["state"] in ("taken", "arrived")
            g = "h%d" % i
            picks = ""
            if not taken:
                picks = ("<div class='lbl'>%s</div><div class='names'>%s</div>" % (
                    tr("किसे देना है?", "Allot to"), "".join(
                        "<button class='bt2%s' onclick=\"cpost({a:'allot',bid:%d,to:'%s'},this)\">%s</button>" % (
                            " on" if (r and r["staff"] == x and r["state"] != "cancelled") else "", b["id"], x,
                            esc(name_of(x))) for x in cl)))
            arrive = ("<a class='bt' href='%s?bk=%d'>%s</a>" % (W.R, b["id"], tr("आ गए → Lab No.", "Arrived → Lab No."))
                      if taken else "")
            mob = ("<a class='tel' href='tel:%s'>%s</a>" % (esc(b["mobile"]), esc(mask(b["mobile"])))
                   if b.get("mobile") else "")
            return ("<div class='cd bk hm%s'><div class='ln'><b class='f1'>%s</b><span class='amt'>%s</span></div>"
                    "<div class='sm2'>%s</div><div class='sm2'>%s%s</div><div class='sm2 mu'>%s %s · %s</div>"
                    "<div class='sm2'>%s</div>%s%s<div class='row'>%s</div></div>" % (
                        " edge" if (not taken and J.mins(J.now(), due_of(b)) >= 0) else "",
                        esc(b.get("name") or "—"), J.inr(b["amount"]), _bk_line(b), mob,
                        (" · <a href='%s' target='_blank' rel='noopener'>%s</a>" % (esc(maps_url(b.get("address"))),
                                                                                  esc(b.get("address") or "")))
                        if b.get("address") else "", tr("बुक किया:", "Booked:"), esc(name_of(b.get("who") or "")),
                        esc(_when(b.get("at") or "")), _state_words(r, lang), picks, errbox(g), arrive))

        secs = ("<section><h2>%s · %d</h2>%s</section>" % (
            tr("आज", "Today"), len(now_b), "".join(card(b, i) for i, b in enumerate(now_b)) or
            "<div class='cd'>%s</div>" % tr("आज कोई home collection नहीं।", "No home collection today.")))
        if later:
            secs += "<section><h2>%s · %d</h2>%s</section>" % (tr("आगे", "Later"), len(later), "".join(
                card(b, 100 + i) for i, b in enumerate(later)))
        if done:
            secs += "<section><h2 class='gr'>%s · %d</h2>%s</section>" % (tr("आज NK पहुँचे", "Arrived today"), len(done),
                                                                         "".join(
                "<div class='cd okedge'><div class='sm2'><b>%s</b> · %s · %s</div></div>" % (
                    esc(b.get("name") or "—"), esc(W._bk_tests(b)), _state_words(home_row(c, b["id"]), lang))
                for b in done))
        note = tr("Home collection की बुकिंग Estimate से होती है (Home collection चुनें)।",
                  "Home collections are booked from the Estimate (choose Home collection).")
        head = W.rec_head(u) + _rec_tabs_html("home", c) if lang == "hi" else LS.header(
            "Home collection", "%s · %s" % (J.dm(t), esc(W.display(u))))
        return shell("Home collection — NK Pathology", head + "<div class='bd'>%s%s<div class='msg'>%s</div></div>" % (
            preview(u), secs, note), me=u, lang=lang)
    finally:
        c.close()


def _home_count(c):
    t = J.today()
    return len(home_bookings(c, since(7), t))


def _rec_tabs_html(active, c):
    h = W.rec_tabs(active)
    return _add_home_tab(h, c, active == "home")


def _add_home_tab(h, c, is_on):
    i = h.find("<div class='tabs'>")
    if i < 0:
        return h
    j = h.find("</div>", i)
    if j < 0:
        return h
    n = _home_count(c)
    tab = "<a class='%s' href='%s'>Home%s</a>" % ("on" if is_on else "", HOME, (" %d" % n) if n else "")
    return h[:j] + tab + h[j:]


def _job_card(c, r, b, me_view):
    """One home job on the collector's phone (V6_HomeJob)."""
    due = due_of(b)
    seen = ("<div class='sm2 ok'>देख लिया ✓ %s → रिसेप्शन और Dr Bhawna को पता है</div>" % esc(_when(r["seen_at"]))
            if r["seen_at"] else ("<button class='bt' onclick=\"cpost({a:'seen',id:%d,q:1},this)\">देख लिया — करूँगा"
                                  "</button>" % r["id"]))
    mob = ("<div class='sm2'><b>%s</b> · <a class='tel' href='tel:%s'>%s — कॉल करें</a></div>" % (
        esc(b.get("name") or "—"), esc(b["mobile"]), esc(mask(b["mobile"])))) if b.get("mobile") else (
        "<div class='sm2'><b>%s</b></div>" % esc(b.get("name") or "—"))
    addr = ("<div class='sm2'>%s — <a href='%s' target='_blank' rel='noopener'>नक्शा खोलें</a></div>" % (
        esc(b.get("address") or ""), esc(maps_url(b.get("address"))))) if b.get("address") else ""
    booked = "<div class='sm2 mu'>बुक किया: %s %s%s</div>" % (
        esc(name_of(b.get("who") or "")), esc(_when(b.get("at") or "")),
        " · 10–12 घं खाली पेट बताया" if b["fasting"] else "")
    if r["state"] in ("taken", "arrived"):
        take = "<div class='sm2 ok'>सैंपल लिया ✓ — %s · %s%s</div>" % (
            esc(_when(r["taken_at"])), esc(paid_words(r)), " · NK पहुँचा ✓" if r["state"] == "arrived" else "")
    elif b["day"] > J.today():
        take = ""
    else:
        g = "j%d" % r["id"]
        take = ("<div class='lbl'>घर पर — सैंपल लेने के बाद <span class='hint'>कुल %s</span></div>%s%s<button class='big "
                "dark' onclick=\"cpost({a:'taken',id:%d,q:1,wid:'%s',cash:cv('%sc'),upi:cv('%su'),bal:cv('%sb')},"
                "this)\">सैंपल लिया</button>" % (J.inr(b["amount"]), pay_boxes(g), errbox(g), r["id"], g, g, g, g))
    head = "%s %s · %s · %s%s" % ("आज" if b["day"] == J.today() else J.dm(b["day"]),
                                 esc(b.get("time_text") or due.strftime("%H:%M")), esc(W._bk_tests(b)),
                                 J.inr(b["amount"]), " <span class='chipf'>Fasting</span>" if b["fasting"] else "")
    return "<div class='cd bk hm'><div class='ln'><b>%s</b></div>%s%s%s%s%s</div>" % (head, mob, addr, booked, seen, take)


def _home_tab(c, me):
    t = J.today()
    mine = rows(c, "kind='home' AND staff=? AND state IN ('allotted','seen','taken') AND day>=?", (me, since(7)))
    today, later = [], []
    for r in mine:
        b = W._bk_one(c, r["booking_id"])
        if b is None or b["state"] == "cancelled":
            continue
        (later if r["day"] > t else today).append((r, b))
    today.sort(key=lambda x: due_of(x[1]))
    later.sort(key=lambda x: due_of(x[1]))
    h = "<section><h2>Home · %d</h2>%s</section>" % (len(today), "".join(_job_card(c, r, b, me) for r, b in today) or
                                                     "<div class='cd'>आज कोई home collection नहीं।</div>")
    if later:
        h += "<section><h2>अगले दिन · %d</h2>%s</section>" % (len(later), "".join(
            _job_card(c, r, b, me) for r, b in later))
    return h, len(today)


# =============================================================================== S1305 the centre staff
def next_slip(c, fam):
    a, z = fam[0], fam[1]
    for bk in J.books(c):
        if bk["family"] == fam[2]:
            a, z = bk["first_no"], bk["last_no"]
            break
    hi = 0
    for (x,) in c.execute("SELECT slip_no FROM lab_sample WHERE slip_no IS NOT NULL AND cancelled_at IS NULL"):
        n = J.as_int(x)
        if n is not None and a <= n <= z:
            hi = max(hi, n)
    for (x,) in c.execute("SELECT slip_no FROM lab_collect WHERE slip_no IS NOT NULL AND state<>'cancelled'"):
        n = J.as_int(x)
        if n is not None and a <= n <= z:
            hi = max(hi, n)
    if "req_no" in J.cols(c, "bills"):                     # S1408: a slip that reached only Labmate is used too
        lo = (dt.date.fromisoformat(J.today()) - dt.timedelta(days=120)).isoformat()
        for (x,) in c.execute("SELECT DISTINCT req_no FROM bills WHERE +source=? AND bill_date>=? AND cancelled=0 AND req_no"
                              " IS NOT NULL", (J.MACHINE, lo)):
            n = J.as_int(x)
            if n is not None and a <= n <= z:
                hi = max(hi, n)
    return (a, z, (hi + 1) if (hi and hi < z) else a)


def _pill(cls, txt):
    return "<span class='pill p-%s'>%s</span>" % (cls, esc(txt))


def _nk_line(c, its, r):
    """(left line, right pill or button) for one centre / DTH entry -- the state at NK in the staff's words."""
    if r["state"] == "here":
        return ("लिया %s · अभी यहीं" % _when(r["at"]), None)
    if r["state"] == "sent":
        return ("भेजा %s · %s ले जा रहा" % (_when(r["sent_at"]), r["sent_with"] or ""), _pill("way", "रास्ते में"))
    d = item_of(its, r)
    if d is None:
        return ("NK पर पहुँचा %s" % _when(r["arrived_at"]), _pill("lab", "लैब में"))
    return _nk_of_item(d, r)


def _nk_of_item(d, r=None, ward=False):
    lab = "NK पर Lab No. %s · %s" % (d["lab_no"], _when((d["sample"] or {}).get("at") or (d["bill"] or {}).get(
        "bill_date") or ""))
    if r is not None and r.get("sent_at"):
        lab = "भेजा %s · %s" % (_when(r["sent_at"]), lab)
    g = gave_ev(d)
    if g is not None:
        v = json.loads(g["value"] or "{}")
        return ("रिपोर्ट %s %s" % ("वार्ड को दी" if v.get("to") == "ward" else "मरीज़ को दी", _when(g["at"])),
                _pill("done", "दी ✓"))
    if d["over"]:
        v = json.loads(d["over"]["value"] or "{}")
        to = v.get("to") or ""
        tm = v.get("time") or _hm(d["over"]["at"])
        if to == "मरीज़":
            return ("रिपोर्ट NK पर मरीज़ को दी %s" % tm, _pill("done", "दी ✓"))
        return ("रिपोर्ट %s लाया %s · %s" % (to, tm, "वार्ड को देनी है" if ward else "मरीज़ को देनी है"), "GIVE")
    st = d["status"][0]
    if st == "at_rec":
        return (lab, _pill("rep", "रिपोर्ट तैयार — ले आएँ"))
    if st == "printed":
        return (lab, _pill("pr", "छपी · चेक होना है"))
    if st == "late":
        return (lab, _pill("give", "लैब में · देर"))
    return (lab, _pill("lab", "NK लैब में"))


def _give_btn(d, to):
    return ("<button class='bt' onclick=\"cpost({a:'gave',sid:%s,bk:%s,to:'%s'},this)\">%s</button>" % (
        json.dumps(d["sid"]), json.dumps(d["bkey"]), to, "वार्ड को दी" if to == "ward" else "दी"))


def _centre_row(c, its, r):
    left, right = _nk_line(c, its, r)
    d = item_of(its, r)
    if right == "GIVE":
        right = _give_btn(d, "patient")
    if r["state"] == "here":
        right = ("%s <button class='x' onclick=\"arm(this,function(){cpost({a:'cancel',id:%d})})\">हटाएँ</button>"
                 % (_pill("here", "NK को देना है"), r["id"]))
    nm = (d or {}).get("name") or ""
    bal = " · Balance %s" % J.inr(r["balance"]) if r.get("balance") else ""
    return ("<div class='cd%s'><div class='row'><div class='f1'><div class='ln'><b>%s%s</b> · %s%s%s</div><div "
            "class='sm2 mu'>%s</div></div><div class='right'>%s</div></div></div>" % (
                " edge" if right and "p-give" in right else "", esc(r["slip_no"] or ""),
                (" · " + esc(nm)) if nm else "", esc(paid_words(r)) if not bal else esc(paid_words(r)), "",
                " <span class='urg'>URGENT</span>" if r["urgent"] else "", esc(left), right or ""))


def _centre_tab(c, me, its):
    fams = families_of(me)
    t = J.today()
    nx = [next_slip(c, (a, z, en)) + (en,) for a, z, en, hi in fams]
    hint = ("अगला %d" % nx[0][2]) if len(nx) == 1 else ""
    books = json.dumps([[a, z, en] for a, z, n, en in nx], ensure_ascii=False)
    first = nx[0][2] if len(nx) == 1 else ""
    form = ("<section><div class='cd'><div><div class='lbl'>Booking slip no. <span class='hint'>%s</span></div>"
            "<input class='in' id='cs' inputmode='numeric' style='width:100%%' value='%s' oninput='corg()'><div "
            "class='org' id='cog'></div></div>%s<label class='row' style='font-size:15px'><input type='checkbox' id='cu' "
            "style='width:22px;height:22px'> <b>Urgent</b></label>%s<button class='big dark' onclick=\"cpost({a:"
            "'centre_save',slip:cv('cs'),cash:cv('cc'),upi:cv('cu2'),bal:cv('cb'),urgent:document.getElementById('cu')."
            "checked?1:0},this)\">सैंपल लिया — Save</button></div></section>" % (
                esc(hint), first or "", pay_boxes("c").replace("id='cu'", "id='cu2'"), errbox()))
    script = ("<script>var CBK=%s;function corg(){var n=parseInt(cv('cs'),10),o=document.getElementById('cog');if(!o)"
              "return;if(!n){o.textContent='';return}var f=null;for(var i=0;i<CBK.length;i++){if(n>=CBK[i][0]&&n<="
              "CBK[i][1]){f=CBK[i]}}o.className='org'+(f?'':' bad');o.textContent=f?('स्लिप '+n+' → '+f[2]+' सही ✓'):"
              "'ये नंबर आपकी बुक में नहीं'}corg();</script>" % books)
    mine = rows(c, "kind='centre' AND staff=? AND state<>'cancelled' AND day>=?", (me, since(LOOK_DAYS - 1)))
    show = []
    for r in reversed(mine):
        d = item_of(its, r)
        if r["day"] == t or r["state"] in OPEN_PRE or (d is not None and gave_ev(d) is None):
            show.append(r)
    owe = sum(1 for r in show if r["state"] in OPEN_PRE)
    lst = "<section><h2>आज · %d सैंपल%s</h2>%s</section>" % (
        len([r for r in show if r["day"] == t]), (" · NK को देने हैं %d" % owe) if owe else "",
        "".join(_centre_row(c, its, r) for r in show) or "<div class='cd'>अभी कोई सैंपल नहीं।</div>")
    return form + lst + script


def _reports_tab(c, me, its, ward=False):
    """Reports handed to this staff by name (the last 7 days), still to give -- and given ones today."""
    nm = name_of(me)
    out, seen = [], set()
    for sid, bk, at, v in handed_to(c, nm, since(REP_DAYS)):
        k = sid or bk
        if k in seen:
            continue
        seen.add(k)
        d = its.of(sid=sid, bk=bk, day=at[:10])
        if d is None:
            continue
        g = gave_ev(d)
        if g is not None and g["at"][:10] != J.today():
            continue
        out.append(d)
    return _rep_rows(out, ward), sum(1 for d in out if gave_ev(d) is None)


def _rep_rows(out, ward):
    h = ""
    for d in out:
        left, right = _nk_of_item(d, None, ward)
        if right == "GIVE":
            right = _give_btn(d, "ward" if ward else "patient")
        bal = d["balance"]
        h += ("<div class='cd%s'><div class='row'><div class='f1'><div class='ln'><b>%s</b> · %s%s</div><div class='sm2 "
              "mu'>%s</div></div><div class='right'>%s</div></div></div>" % (
                  " edge2" if bal else "", esc(d["name"] or "—"), esc(d["origin"]),
                  (" · <b>Balance %s लेना है</b>" % J.inr(bal)) if bal and not ward else "", esc(left), right or ""))
    return h or "<div class='cd'>अभी कोई रिपोर्ट नहीं।</div>"


def _hisab_tab(c, me):
    """S1418: his account, patient by patient -- whose money he still has to bring, and what he has deposited for whom."""
    nm = name_of(me)
    due = [x["row"] for x in J.staff_dues(c) if x["staff"] == nm]
    bal = round(sum(r["due"] for r in due), 2)

    def line(r, amt, cls, sign="", day=""):
        return ("<div class='cd'><div class='row'><div class='f1'><b>%s</b><div class='sm2'>%s</div></div><b class='%s'>%s%s</b>"
                "</div></div>" % (esc(r["name"] or "—"), esc(" · ".join(x for x in (
                    "Lab No. %s" % r["lab_no"] if r["lab_no"] else "", J.dm(r["day"]) if r["day"] else "", LK.doc(r.get("doctor")),
                    day) if x)), cls, sign, J.inr(amt)))
    days = [r[0] for r in c.execute(
        "SELECT DISTINCT d FROM (SELECT IFNULL(paid_on, substr(at,1,10)) d FROM lab_bal WHERE kind='taken' AND staff=? UNION "
        "SELECT IFNULL(paid_on, substr(at,1,10)) FROM staff_balance WHERE kind='paid' AND staff=?) ORDER BY d DESC LIMIT 15",
        (nm, nm))]
    paid = [(d, p) for d in days for p in J.payments_on(c, d) if p["staff"] == nm][:40]
    return ("<section><div class='cd'><div class='ln'>%s <b style='font-size:22px'>%s</b></div><div class='sm2 mu'>"
            "मरीज़ से लेकर रिसेप्शन पर जमा करें — जमा रिसेप्शन लिखता है।</div></div></section>%s%s" % (
                "Balance" if bal > J.BAL_MIN else "जमा करना है", J.inr(bal),
                ("<section><h2 class='am'>इन मरीज़ों का पैसा जमा करना है · %d</h2>%s</section>" % (
                    len(due), "".join(line(r, r["due"], "late") for r in due))) if due else "",
                "<section><h2 class='gn'>रिसेप्शन पर जमा किया</h2>%s</section>" % "".join(
                    line(p["row"], p["cash"] + p["upi"], "ok", day="जमा %s" % J.dm(d)) for d, p in paid) if paid else "")), bal


def app_page():
    u = LS.user()
    if not may_collect(u):
        return closed("NK Pathology")
    me = acting(u)
    if not me:                                     # the owner without ?as= : whose view
        return shell("Collection app — NK Pathology", LS.header("Collection app", "preview") + "<div class='bd'>%s"
                     "<section><h2>Whose view?</h2><div class='names'>%s</div></section></div>" % (
                         preview(u), "".join("<a class='bt2' href='%s?as=%s'>%s</a>" % (APP, x, esc(name_of(x)))
                                             for x in _staff_all())), me=u, lang="en")
    try:
        c = con()
    except Exception as ex:                                                # noqa: BLE001
        return broken("NK Pathology", ex)
    try:
        bill_links(c)
        its = Items(c)
        centre = bool(families_of(me))
        home_h, n_home = _home_tab(c, me)
        rep_h, n_rep = _reports_tab(c, me, its)
        his_h, bal = _hisab_tab(c, me)
        q = ("?as=%s&" % me) if is_owner(u) else "?"
        items = []
        if centre:
            items.append(("s", APP + q + "t=s", "सैंपल"))
        if centre or n_rep:
            items.append(("r", APP + q + "t=r", "रिपोर्ट%s" % ((" %d" % n_rep) if n_rep else "")))
        if centre or bal:
            items.append(("h", APP + q + "t=h", "हिसाब%s" % ((" " + J.inr(bal)) if bal else "")))
        items.append(("home", APP + q + "t=home", "Home%s" % ((" %d" % n_home) if n_home else "")))
        if me in dth_logins() and not is_owner(u):
            items.append(("dth", DTH, "DTH लैब"))
        keys = [k for k, _h, _w in items if k != "dth"]
        t = request.args.get("t") if request.args.get("t") in keys else keys[0]
        body = {"s": lambda: _centre_tab(c, me, its), "r": lambda: rep_h, "h": lambda: his_h,
                "home": lambda: home_h}[t]()
        fams = families_of(me)
        title = ((fams[0][2] if len(fams) == 1 else "") + " सेंटर").strip() if (centre and t != "home") else "Home collection"
        pre = preview(u, " You see %s's view; a tap is recorded as yours." % esc(name_of(me))) if is_owner(u) else ""
        js = "<script>window.AS=%s;</script>" % json.dumps(me if is_owner(u) else "")
        return shell("NK Pathology", LS.header(title, "%s · %s" % (J.dm(J.today()), esc(name_of(me)))) +
                     tabs(items, t) + "<div class='bd'>%s<div class='qmsg' id='qm'></div>%s</div>%s" % (pre, body, js),
                     me=me)
    finally:
        c.close()


# ================================================================================ S1306 the DTH lab staff
def _dth_row(c, its, r, sel=True):
    left, right = _nk_line(c, its, r)
    d = item_of(its, r)
    if right == "GIVE":
        right = _pill("rep", "रिपोर्ट आ रही")
    if r["state"] == "here":
        right = ("<label class='pk'><input type='checkbox' class='snd' value='%d' checked> %s</label> <button class='x' "
                 "onclick=\"arm(this,function(){cpost({a:'cancel',id:%d})})\">हटाएँ</button>"
                 % (r["id"], _pill("here", "भेजना है"), r["id"]))
    num = (("IPD %s" % r["ipd_no"]) if r["ipd_no"] else "Slip %s" % (r["slip_no"] or "")) + dth_paid_words(c, r)
    nm = (d or {}).get("name") or ""
    return ("<div class='cd'><div class='row'><div class='f1'><div class='ln'><b>%s · %s%s</b>%s</div><div class='sm2 mu'>"
            "%s</div></div><div class='right'>%s</div></div></div>" % (
                esc(J.KIND_EN[r["kind"]]), esc(num), (" · " + esc(nm)) if nm else "",
                " <span class='urg'>URGENT</span>" if r["urgent"] else "", esc(left), right or ""))


def _dth_reports(c, its):
    """DTH's reports: every DTH entry of the last days, linked at NK, its report printed or on its way -- and
    'वार्ड को दी' once reception has handed it to the carrier."""
    out, seen = [], set()
    for r in reversed(rows(c, "kind IN ('dth_opd','dth_ipd','dth_ayushman','dth_tpa') AND (sample_id IS NOT NULL OR bkey"
                           " IS NOT NULL) AND day>=?", (since(REP_DAYS),))):
        d = item_of(its, r)
        if d is None or (d["sid"] or d["bkey"]) in seen:
            continue
        seen.add(d["sid"] or d["bkey"])
        g = gave_ev(d)
        if g is not None and g["at"][:10] != J.today():
            continue
        if d["over"] or d["status"][0] in ("printed", "at_rec"):
            out.append(d)
    for s in J.samples(c, since=since(REP_DAYS)):              # DTH samples entered at NK without an entry here
        if s["kind"] in DTH_KINDS and s["id"] not in seen:
            d = its.of(sid=s["id"])
            if d is not None and (d["over"] or d["status"][0] in ("printed", "at_rec")):
                g = gave_ev(d)
                if g is None or g["at"][:10] == J.today():
                    seen.add(s["id"])
                    out.append(d)
    return _rep_rows(out, True), sum(1 for d in out if d["over"] and gave_ev(d) is None)


def dth_page():
    u = LS.user()
    if not may_dth(u):
        return closed("DTH लैब → NK")
    try:
        c = con()
    except Exception as ex:                                                # noqa: BLE001
        return broken("DTH लैब → NK", ex)
    try:
        bill_links(c)
        its = Items(c)
        t = J.today()
        rep_h, n_rep = _dth_reports(c, its)
        tab = "r" if request.args.get("v") == "r" else "s"
        sub = request.args.get("t") if request.args.get("t") in DTH_T else "opd"
        kind = DTH_T[sub]
        if tab == "r":
            body = "<section><h2>रिपोर्ट</h2>%s</section>" % rep_h
        else:
            tiles = "<div class='tiles'>%s</div>" % "".join("<a class='%s' href='%s?t=%s'>%s</a>" % (
                "on" if sub == x else "", DTH, x, w) for x, w in (("opd", "OPD"), ("ipd", "IPD paid"),
                                                                  ("ayushman", "Ayushman"), ("tpa", "TPA")))
            if kind == "dth_opd":
                f = ("<div><div class='lbl'>Booking slip no. <span class='hint'>DTH OPD 7700–7799</span></div><input "
                     "class='in' id='ds' inputmode='numeric' style='width:100%'></div><div><div class='lbl'>Receipt no. "
                     "(R-)</div><input class='in' id='dr' inputmode='numeric' style='width:100%'></div>")
            else:
                f = ("<div><div class='lbl'>IPD no.</div><input class='in' id='di' inputmode='numeric' style='width:100%'>"
                     "</div><div><div class='lbl'>Booking slip no. <span class='hint'>सिर्फ़ OPD में</span></div><input "
                     "class='in dis' disabled style='width:100%'></div>")
            amt = ("<div class='pay'><div><div class='lbl'>Amount ₹</div><input class='in' id='da' inputmode='numeric' maxlength='6'></div><div><div class='lbl'>Balance ₹</div><input class='in' id='db' "
                   "inputmode='numeric' maxlength='6'></div><div><div class='lbl'>Discount ₹</div><input class='in' id='dx' inputmode='numeric' maxlength='6'></div></div><div class='sm2 mu'>Amount = रसीद की रकम। "
                   "Balance और Discount सिर्फ़ हो तो लिखें।</div>") if kind in ("dth_opd", "dth_ipd") and (request.args.get("t") or "opd") in DTH_T else ""      # S1802
            if kind == "dth_ipd":
                f = ("<div><div class='lbl'>IPD no.</div><input class='in' id='di' inputmode='numeric' style='width:100%'></div><div><div class='lbl'>Receipt no. "
                     "(R-)</div><input class='in' id='dr' inputmode='numeric' style='width:100%'></div>")
            f += amt
            form = ("<section><div class='cd'>%s%s<label class='row' style='font-size:15px'><input type='checkbox' id='du' "
                    "style='width:22px;height:22px'> <b>Urgent</b></label>%s<button class='big dark' onclick=\"cpost({a:"
                    "'dth_save',kind:'%s',slip:cv('ds'),receipt:cv('dr'),ipd:cv('di'),amt:cv('da'),bal:cv('db'),disc:cv('dx'),urgent:document.getElementById('du')"
                    ".checked?1:0},this)\">सैंपल लिया — Save</button></div></section>" % (tiles, f, errbox(), kind))
            mine = rows(c, "kind IN ('dth_opd','dth_ipd','dth_ayushman','dth_tpa') AND state<>'cancelled' AND day>=?",
                        (since(LOOK_DAYS - 1),))
            show = []
            for r in reversed(mine):
                d = item_of(its, r)
                if r["day"] == t or r["state"] in OPEN_PRE or (d is not None and gave_ev(d) is None):
                    show.append(r)
            here = [r for r in show if r["state"] == "here"]
            sent_today = [r for r in show if r["sent_at"] and r["sent_at"][:10] == t]
            carriers = list(J.DTH_TAKERS) + [x for x in J.OTHER_STAFF if x not in J.DTH_TAKERS]
            batch = ""
            if here:
                batch = ("<div class='batch'><div class='ln'><b>भेजना है · %d</b> — कौन ले जा रहा?</div><div class='names'>"
                         "%s</div><select class='x' id='dco' onchange=\"pkc(this.value,null)\"><option value=''>और ▾"
                         "</option>%s</select><input type='hidden' id='dc'><div class='err' id='errb' style='display:none'>"
                         "</div><button class='big dark' onclick=\"sendb(this)\">भेजें →</button></div>" % (
                             len(here), "".join("<button class='bt2 cr' onclick=\"pkc('%s',this)\">%s</button>" % (
                                 esc(x), esc(x)) for x in J.DTH_TAKERS),
                             "".join("<option>%s</option>" % esc(x) for x in carriers if x not in J.DTH_TAKERS)))
            last = sent_today[-1] if sent_today else None
            ttl = "आज · %d सैंपल NK को भेजे%s" % (len(sent_today), (" — %d · %s ले जा रहा" % (
                len([r for r in sent_today if r["sent_at"] == last["sent_at"]]), last["sent_with"])) if last else "")
            script = ("<script>function pkc(n,el){document.getElementById('dc').value=n;var b=document.querySelectorAll("
                      "'.cr');for(var i=0;i<b.length;i++){b[i].classList.remove('on')}if(el){el.classList.add('on')}}"
                      "function sendb(el){var ids=[];var x=document.querySelectorAll('.snd');for(var i=0;i<x.length;i++)"
                      "{if(x[i].checked){ids.push(parseInt(x[i].value,10))}}cpost({a:'dth_send',ids:ids,to:cv('dc'),"
                      "wid:'b'},el)}</script>")
            if kind in ("dth_opd", "dth_ipd"):
                try:
                    form = dth_asked(c, its) + form                        # S1806
                except Exception as ex:                                    # noqa: BLE001 -- the page without it
                    print("lab_collect: lab_dthfix: %r" % ex, file=sys.stderr)
                batch += dth_balances(c, its, u)                           # S1804
            if kind == "dth_ipd":
                batch += dth_convert(c, its, J.norm_num(re.sub(r"\D", "", request.args.get("conv") or "")[:7]) or None)
            body = form + batch + "<section><h2>%s</h2>%s</section>%s" % (
                esc(ttl), "".join(_dth_row(c, its, r) for r in show) or "<div class='cd'>अभी कोई सैंपल नहीं।</div>",
                script)
        tl = [("s", DTH, "सैंपल"), ("r", DTH + "?v=r", "रिपोर्ट%s" % ((" %d" % n_rep) if n_rep else ""))]
        if not is_owner(u) and (u in collectors() or u in centre_logins()):
            tl.append(("c", APP + "?t=home", "Home / सेंटर"))
        tb = tabs(tl, tab)
        return shell("DTH लैब → NK", LS.header("DTH लैब → NK", "%s · %s" % (J.dm(t), esc(
            name_of(u) if u in names() else "DTH staff"))) + tb + "<div class='bd'>%s<div class='qmsg' id='qm'></div>%s"
                     "</div>" % (preview(u), body), me=u)
    finally:
        c.close()


# ===================================================================================================== the taps
def _bad(msg, code=400):
    return jsonify({"ok": False, "error": msg}), code


def slip_taken(c, slip, day):
    d60 = (dt.date.fromisoformat(day) - dt.timedelta(days=60)).isoformat()
    r = c.execute("SELECT day, lab_no FROM lab_sample WHERE slip_no=? AND cancelled_at IS NULL AND day>=?",
                  (slip, d60)).fetchone()
    if r:
        return "स्लिप %s पहले से Lab No. %s (%s) पर है" % (slip, r[1], J.dm(r[0]))
    r = c.execute("SELECT day FROM lab_collect WHERE slip_no=? AND state<>'cancelled' AND day>=?", (slip, d60)).fetchone()
    if r:
        return "स्लिप %s पहले से लिखी है (%s)" % (slip, J.dm(r[0]))
    return None


def api():
    u = LS.user()
    j = request.get_json(silent=True)
    if not isinstance(j, dict):
        return _bad("JSON only", 415)
    a = str(j.get("a") or "")
    try:
        c = con()
    except Exception:                                                      # noqa: BLE001
        return _bad("लैब का डेटा अभी नहीं मिला", 503)
    try:
        if a == "allot":
            if not may_home(u):
                return _bad("ये आपके लिए नहीं", 403)
            to = str(j.get("to") or "").strip().lower()
            if to not in collectors():
                return _bad("ये नाम collector में नहीं")
            b = W._bk_one(c, J.as_int(j.get("bid")))
            if b is None or b["slot"] != "home" or b["state"] != "open":
                return _bad("ये बुकिंग खुली नहीं है")
            r = home_row(c, b["id"])
            if r is not None and r["state"] in ("taken", "arrived"):
                return _bad("सैंपल पहले ही लिया जा चुका")
            if r is None:
                c.execute("INSERT INTO lab_collect (kind, booking_id, staff, day, state, allot_by, allot_at, who, at)"
                          " VALUES ('home',?,?,?,'allotted',?,?,?,?)", (b["id"], to, b["day"], u, J.stamp(), u, J.stamp()))
            else:
                same = r["staff"] == to and r["state"] != "cancelled"
                c.execute("UPDATE lab_collect SET staff=?, day=?, state=?, allot_by=?, allot_at=?, seen_at=? WHERE id=?",
                          (to, b["day"], r["state"] if same else "allotted", u, J.stamp(),
                           r["seen_at"] if same else None, r["id"]))
            c.commit()
            return jsonify({"ok": True})
        if a in ("seen", "taken"):
            if not may_collect(u):
                return _bad("ये आपके लिए नहीं", 403)
            me = acting(u, j)
            r = one(c, J.as_int(j.get("id")))
            if r is None or r["kind"] != "home" or r["state"] == "cancelled":
                return _bad("ये काम नहीं मिला")
            if r["staff"] != me:
                return _bad("ये काम अब आपके पास नहीं")
            b = W._bk_one(c, r["booking_id"])
            if b is None or b["state"] == "cancelled":
                return _bad("ये बुकिंग रद्द हो गई")
            at, off = client_time(j.get("tc"))
            if a == "seen":
                if not r["seen_at"]:
                    c.execute("UPDATE lab_collect SET seen_at=?, state=CASE WHEN state='allotted' THEN 'seen' ELSE state"
                              " END WHERE id=?", (at, r["id"]))
                    c.commit()
                return jsonify({"ok": True})
            if r["state"] in ("taken", "arrived"):
                return jsonify({"ok": True})
            if b["day"] > J.today():
                return _bad("ये काम %s का है" % J.dm(b["day"]))
            cash, upi, bal = money3(j)
            tot = cash + upi + bal
            if abs(tot - float(b["amount"] or 0)) > 0.5 and not j.get("confirm"):
                return jsonify({"ok": False, "warn": "कुल %s, लिखा %s — ठीक है तो Save दोबारा" % (
                    J.inr(b["amount"]), J.inr(tot))})
            c.execute("UPDATE lab_collect SET state='taken', taken_at=?, taken_offline=?, seen_at=COALESCE(seen_at, ?),"
                      " cash=?, upi=?, balance=? WHERE id=?", (at, off, at, cash or None, upi or None, bal or None,
                                                               r["id"]))
            c.commit()
            return jsonify({"ok": True})
        if a == "centre_save":
            if not may_collect(u):
                return _bad("ये आपके लिए नहीं", 403)
            me = acting(u, j)
            fams = families_of(me)
            if not fams:
                return _bad("आपकी कोई सेंटर बुक नहीं")
            slip = J.norm_num(j.get("slip"))
            if not re.fullmatch(r"\d{3,6}", slip or ""):
                return _bad("स्लिप नं. लिखें")
            f = J.family_of(slip, J.books(c))
            if f is None or f[0] not in [x[2] for x in fams]:
                return _bad("ये नंबर आपकी बुक में नहीं")
            t = J.today()
            w = slip_taken(c, slip, t)
            if w:
                return _bad(w)
            cash, upi, bal = money3(j)
            c.execute("INSERT INTO lab_collect (kind, staff, place, day, slip_no, cash, upi, balance, urgent, state, who, at)"
                      " VALUES ('centre',?,?,?,?,?,?,?,?,'here',?,?)", (me, f[0], t, slip, cash or None, upi or None,
                                                                        bal or None, 1 if j.get("urgent") else 0, u,
                                                                        J.stamp()))
            c.commit()
            return jsonify({"ok": True})
        if a == "dth_save":
            if not may_dth(u):
                return _bad("ये आपके लिए नहीं", 403)
            kind = str(j.get("kind") or "")
            if kind not in DTH_KINDS:
                return _bad("कौन सा सैंपल?")
            t = J.today()
            slip = ipd = rc = amt = bal = disc = None
            asks = []                                                      # S1802: everything to ask, in one line
            if kind in ("dth_opd", "dth_ipd"):
                v = re.sub(r"[,\s₹]", "", str(j.get("amt") or ""))
                if v and not (re.fullmatch(r"\d{1,6}", v) and int(v) > 0):
                    return _bad("रकम सही नहीं — सिर्फ़ नंबर लिखें")
                amt = int(v) if v else None
                try:
                    bal, disc = rupees(j.get("bal"), "Balance"), rupees(j.get("disc"), "Discount")      # S1804
                except ValueError as ex:
                    return _bad(str(ex))
            if kind == "dth_opd":
                slip = J.norm_num(j.get("slip"))
                rc = J.norm_num(j.get("receipt")) or None
                if not re.fullmatch(r"\d{3,6}", slip or ""):
                    return _bad("स्लिप नं. लिखें")
                if (J.family_of(slip, J.books(c)) or ("",))[0] != "DTH OPD":
                    return _bad("DTH OPD की स्लिप 7700–7799 होती है")
                if rc and not re.fullmatch(r"\d{1,7}", rc):
                    return _bad("रसीद नं. सही नहीं")
                w = slip_taken(c, slip, t)
                if w:
                    return _bad(w)
            else:
                if kind == "dth_ipd":
                    rc = J.norm_num(j.get("receipt")) or None
                    if rc and not re.fullmatch(r"\d{1,7}", rc):
                        return _bad("रसीद नं. सही नहीं")
                ipd = J.norm_num(j.get("ipd"))
                if not re.fullmatch(r"\d{1,7}", ipd or ""):
                    return _bad("IPD नं. लिखें")
                if c.execute("SELECT 1 FROM lab_collect WHERE kind=? AND ipd_no=? AND day=? AND state IN ('here','sent')",
                             (kind, ipd, t)).fetchone():
                    asks.append("IPD %s का एक सैंपल अभी यहीं / रास्ते में है — दूसरा है तो Save दोबारा" % ipd)
                w = J.ipd_warning(c, ipd)
                if w:
                    asks.append(w)
                try:                                                       # S1803: paid till now, Ayushman today (or the other way)
                    import lab_dthfix as F                                 # noqa: PLC0415
                    w = F.changed_kind(c, kind, ipd)
                except Exception as ex:                                    # noqa: BLE001 -- the entry is saved without the question
                    print("lab_collect: lab_dthfix: %r" % ex, file=sys.stderr)
                    w = None
                if w:
                    asks.append(w)
            if kind in ("dth_opd", "dth_ipd"):
                w = receipt_used(c, rc, kind, ipd, t) if rc else None
                if w:
                    asks.append(w)
                no = [x for x, y in (("रसीद नं.", rc), ("रकम", amt)) if not y]
                if no and (amt or rc or not (bal or disc)):                # S1804: all of it still due, or let off: no receipt yet
                    asks.append("%s नहीं लिखी। पैसा बाकी है तो Balance में लिखें; नहीं तो Save दोबारा दबाएँ।" % " और ".join(no))
            if asks and not j.get("confirm"):
                return jsonify({"ok": False, "warn": " ".join(asks)})
            c.execute("INSERT INTO lab_collect (kind, staff, place, day, slip_no, ipd_no, receipt_no, urgent, state, who, at, amt, dbal, ddisc)"
                      " VALUES (?,?,'DTH',?,?,?,?,?,'here',?,?,?,?,?)", (kind, u, t, slip, ipd, rc,
                                                                      1 if j.get("urgent") else 0, u, J.stamp(), amt, bal, disc))
            c.commit()
            return jsonify({"ok": True, "go": "%s?t=%s" % (DTH, T_OF[kind])})
        if a in ("dth_fix", "dth_stands", "dth_conv"):                     # S1806
            if not may_dth(u):
                return _bad("ये आपके लिए नहीं", 403)
            import lab_dthfix as F                                         # noqa: PLC0415
            r = one(c, J.as_int(j.get("id")))
            if r is None or r["state"] == "cancelled" or r["kind"] not in ("dth_opd", "dth_ipd"):
                return _bad("ये एंट्री अब नहीं है। पेज दोबारा खोलें।")
            m = F.money(c).get(r["id"]) or {"amt": 0, "got": 0, "off": 0}
            if a == "dth_conv":
                k = str(j.get("to") or "")
                if k not in ("dth_ayushman", "dth_tpa") or r["kind"] != "dth_ipd":
                    return _bad("Ayushman या TPA चुनें")
                if m["amt"] + m["got"] and not j.get("confirm"):
                    return jsonify({"ok": False, "warn": "इस जाँच के %s मरीज़ दे चुका है। वह पैसा मरीज़ को वापस हो गया है तो ही Save दोबारा।" % J.inr(m["amt"] + m["got"])})
                F.set_kind(c, u, r["id"], k)
                J.add_event(c, "dth_conv", u, r["sample_id"], r["bkey"], value=k, detail=json.dumps({"entry": r["id"], "receipt": r["receipt_no"], "money": m}))
                c.execute("UPDATE lab_collect SET amt=NULL, dbal=NULL, ddisc=NULL, receipt_no=NULL WHERE id=?", (r["id"],))
                c.execute("UPDATE lab_dth_rcv SET gone_at=?, gone_by=? WHERE cid=? AND gone_at IS NULL", (J.stamp(), u, r["id"]))
                c.commit()
                return jsonify({"ok": True})
            L = [x for x, i in F.asked(c) if i == r["id"]]
            if not L:
                return _bad("ये अब बाकी नहीं है। पेज दोबारा खोलें।")
            if a == "dth_stands":
                for x in L:
                    F.stands(c, u, x["key"])
                c.commit()
                return jsonify({"ok": True})
            try:
                amt, bal, disc = rupees(j.get("amt"), "Amount"), rupees(j.get("bal"), "Balance"), rupees(j.get("disc"), "Discount")
            except ValueError as ex:
                return _bad(str(ex))
            rc = J.norm_num(j.get("receipt")) or None
            if rc and not re.fullmatch(r"\d{1,7}", rc):
                return _bad("रसीद नं. सही नहीं")
            if not (amt or bal or disc):
                return _bad("Amount, Balance या Discount लिखें")
            if (bal or 0) < m["got"] + m["off"]:
                return _bad("Balance में से %s मिल चुका है; Balance इससे कम नहीं हो सकता" % J.inr(m["got"] + m["off"]))
            if amt and not rc and not j.get("confirm"):
                return jsonify({"ok": False, "warn": "रसीद नं. नहीं लिखी। सही है तो Save दोबारा।"})
            J.add_event(c, "dth_money", u, r["sample_id"], r["bkey"], value=json.dumps([rc, amt, bal, disc]), detail=json.dumps({"entry": r["id"], "receipt": r["receipt_no"], "money": m}))
            c.execute("UPDATE lab_collect SET receipt_no=?, amt=?, dbal=?, ddisc=? WHERE id=?", (rc, amt, bal, disc, r["id"]))
            for x in L:
                F.stands(c, u, x["key"])
            c.commit()
            import lab_correct as X                                        # noqa: PLC0415
            X.fresh(c)
            return jsonify({"ok": True})
        if a in ("dth_rcv", "dth_rcv_x"):                                  # S1804: a balance received, or that taken back the same day
            if not may_dth(u):
                return _bad("ये आपके लिए नहीं", 403)
            if a == "dth_rcv_x":
                x = c.execute("SELECT who, at FROM lab_dth_rcv WHERE id=? AND gone_at IS NULL", (J.as_int(j.get("id")) or 0,)).fetchone()
                if not x or x[1][:10] != J.today() or not (x[0] == u or is_owner(u)):
                    return _bad("ये अब हटाया नहीं जा सकता")
                c.execute("UPDATE lab_dth_rcv SET gone_at=?, gone_by=? WHERE id=?", (J.stamp(), u, J.as_int(j.get("id"))))
                c.commit()
                return jsonify({"ok": True})
            c.execute("BEGIN IMMEDIATE")                                   # two taps at once: the second sees the first
            r = one(c, J.as_int(j.get("id")))
            left = dth_left(c, r["id"]) if r and r["state"] != "cancelled" and r["kind"] in ("dth_opd", "dth_ipd") else 0
            if not left:
                return _bad("इसका पैसा बाकी नहीं है। पेज दोबारा खोलें।")
            try:
                amt, disc = rupees(j.get("amt"), "Amount") or 0, rupees(j.get("disc"), "Discount") or 0
            except ValueError as ex:
                return _bad(str(ex))
            rc = J.norm_num(j.get("receipt")) or None
            if rc and not re.fullmatch(r"\d{1,7}", rc):
                return _bad("रसीद नं. सही नहीं")
            if not amt + disc:
                return _bad("Amount या Discount लिखें")
            if amt + disc > left:
                return _bad("बाकी सिर्फ़ %s है" % J.inr(left))
            asks = [x for x in (receipt_used(c, rc, "", None, J.today()) if rc else None, "रसीद नं. नहीं लिखी। सही है तो Save दोबारा।" if amt and not rc else None) if x]
            hosp = bool(j.get("hosp"))                                     # S1806
            if hosp and rc:
                return _bad("Hospital बिल में मिला है तो रसीद नं. खाली रखें")
            if hosp:
                asks = []
            if asks and not j.get("confirm"):
                return jsonify({"ok": False, "warn": " ".join(asks)})
            c.execute("INSERT INTO lab_dth_rcv (cid, receipt_no, amt, disc, who, at, via) VALUES (?,?,?,?,?,?,?)", (r["id"], rc, amt, disc, u, J.stamp(), "hospital" if hosp and amt else None))
            c.commit()
            return jsonify({"ok": True})
        if a == "dth_send":
            if not may_dth(u):
                return _bad("ये आपके लिए नहीं", 403)
            to = re.sub(r"\s+", " ", str(j.get("to") or "")).strip()[:40]
            if not to:
                return _bad("कौन ले जा रहा? नाम चुनें")
            ids = [J.as_int(x) for x in (j.get("ids") or []) if J.as_int(x)]
            if not ids:
                return _bad("कोई सैंपल नहीं चुना")
            st = J.stamp()
            n = 0
            for rid in ids:
                cur = c.execute("UPDATE lab_collect SET state='sent', sent_at=?, sent_with=? WHERE id=? AND state='here' AND"
                                " kind IN ('dth_opd','dth_ipd','dth_ayushman','dth_tpa')", (st, to, rid))
                n += cur.rowcount or 0
            c.commit()
            return jsonify({"ok": True, "n": n})
        if a == "cancel":
            r = one(c, J.as_int(j.get("id")))
            if r is None or r["state"] != "here":
                return _bad("ये अब हटाया नहीं जा सकता")
            if r["kind"] == "centre":
                if not may_collect(u) or r["staff"] != acting(u, j):
                    return _bad("ये आपके लिए नहीं", 403)
            elif not may_dth(u):
                return _bad("ये आपके लिए नहीं", 403)
            c.execute("UPDATE lab_collect SET state='cancelled', cancelled_at=?, cancelled_by=? WHERE id=? AND state='here'",
                      (J.stamp(), u, r["id"]))
            c.commit()
            return jsonify({"ok": True})
        if a == "gave":
            to = "ward" if j.get("to") == "ward" else "patient"
            if to == "ward" and not may_dth(u):
                return _bad("ये आपके लिए नहीं", 403)
            if to == "patient" and not may_collect(u):
                return _bad("ये आपके लिए नहीं", 403)
            sid = J.as_int(j.get("sid"))
            bk = str(j.get("bk")) if j.get("bk") else None
            if not sid and not bk:
                return _bad("सैंपल नहीं मिला")
            if sid and not J.sample(c, sid):
                return _bad("सैंपल नहीं मिला")
            evs = J.events_for(c, sid, bk)
            if J.last_of(evs, "staff_gave") is None:
                me = acting(u, j) or u
                J.add_event(c, "staff_gave", u, sid, bk, value=json.dumps({"to": to, "staff": me}, ensure_ascii=False))
                if sid:
                    c.execute("UPDATE lab_collect SET given_at=?, given_by=? WHERE sample_id=? AND given_at IS NULL",
                              (J.stamp(), u, sid))
                c.commit()
            return jsonify({"ok": True})
        return _bad("unknown act")
    except (ValueError, TypeError) as ex:
        return _bad(str(ex) or "नहीं हुआ")
    finally:
        c.close()


# ======================================================================== reception's pages, the desk, the check
def _html(r):
    if getattr(r, "status_code", 200) != 200 or not hasattr(r, "get_data"):
        return None
    return r.get_data(as_text=True)


def _w_subah(fn):
    """The portal's Lab tile (/finance/lab/subah) while the switch is on: a collector or a centre's staff -> his app, the
    DTH lab staff -> the DTH app. Reception, Dr Bhawna, the lab staff and the owner: exactly as before."""
    def w(*a, **k):
        try:
            u = LS.user()
            if on() and u and not is_owner(u) and not LS.is_staff(u) and u not in W.rec_logins() and \
                    u not in W.desk_logins() and not request.args.get("batch"):
                if u in collectors() or u in centre_logins():
                    return Response("", 302, {"Location": APP})
                if u in dth_logins():
                    return Response("", 302, {"Location": DTH})
        except Exception:                                                  # noqa: BLE001
            pass
        r = fn(*a, **k)
        try:                                 # a lab staff who also collects (Ranjit): his lab tabs gain his app
            u = LS.user()
            if on() and u and LS.is_staff(u) and not is_owner(u) and (u in collectors() or u in centre_logins()):
                h = _html(r)
                i = h.find("<div class='tabs'>") if h else -1
                e = h.find("</div>", i) if i >= 0 else -1
                if e >= 0:
                    r.set_data(h[:e] + "<a href='%s'>Home / सेंटर</a>" % APP + h[e:])
        except Exception:                                                  # noqa: BLE001
            pass
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


def _w_tabs(fn):
    def w(*a, **k):
        r = fn(*a, **k)
        try:
            u = LS.user()
            if not (on() or is_owner(u)):
                return r
            h = _html(r)
            if h is None or "<div class='tabs'>" not in h:
                return r
            c = con()
            try:
                home_alerts(c)
                r.set_data(_add_home_tab(h, c, False))
            finally:
                c.close()
        except Exception:                                                  # noqa: BLE001
            pass
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


def _pre_card(r):
    num = ("Slip %s" % r["slip_no"]) if r["slip_no"] else ("IPD %s" % r["ipd_no"])
    if r["kind"] == "centre":
        href = "%s?pe=%d" % (W.R, r["id"])
        who = "%s · %s" % (r["place"] or "", name_of(r["staff"]))
        money = " · " + paid_words(r)
        tm = "लिया %s" % _when(r["at"])
    else:
        href = "%s?k=dth&t=%s&pe=%d" % (W.R, T_OF[r["kind"]], r["id"])
        who = "%s%s" % (J.KIND_EN[r["kind"]], (" · R-%s" % r["receipt_no"]) if r["receipt_no"] else "")
        money = ""
        tm = ("भेजा %s · %s" % (_when(r["sent_at"]), r["sent_with"] or "")) if r["state"] == "sent" else (
            "लिया %s · अभी DTH पर" % _when(r["at"]))
    return ("<div class='cd bk'><div class='ln'><b class='f1'>%s · %s</b>%s</div><div class='sm2 mu'>%s%s</div><div "
            "class='row' style='margin-top:6px'><a class='bt' href='%s'>आ गए → Lab No.</a></div></div>" % (
                esc(num), esc(who), " <span class='urg'>URGENT</span>" if r["urgent"] else "", esc(tm), esc(money),
                href))


def _w_samples(fn):
    def w(*a, **k):
        r = fn(*a, **k)
        try:
            u = LS.user()
            if not (on() or is_owner(u)) or not W.may_rec(u):
                return r
            h = _html(r)
            if h is None:
                return r
            c = con()
            try:
                home_alerts(c)
                bill_links(c)
                h = _add_home_tab(h, c, False)
                dth = request.args.get("k") == "dth"
                t = J.today()
                pre = [x for x in rows(c, "state IN ('here','sent') AND kind<>'home' AND day>=?", (since(2),))
                       if (x["kind"] in DTH_KINDS) == dth]
                # the home bookings on "आने वाले": the collector's line
                for b in home_bookings(c, since(7), t):
                    hr = home_row(c, b["id"])
                    anchor = "<div class='row' style='margin-top:6px'><a class='bt' href='%s?bk=%d'>" % (W.R, b["id"])
                    if anchor in h:
                        h = h.replace(anchor, "<div class='sm2'>Home · %s</div>%s" % (_state_words(hr), anchor), 1)
                # a pre-entry tapped: the card filled
                pe = one(c, J.as_int(request.args.get("pe"))) if request.args.get("pe") else None
                if pe is not None and pe["kind"] != "home":
                    if pe["state"] in OPEN_PRE and "{a:'save'," in h:
                        h = h.replace("{a:'save',", "{a:'save',pe:%d," % pe["id"], 1)
                        for fid, val in (("slip", pe["slip_no"]), ("ipd", pe["ipd_no"]), ("rc", pe["receipt_no"]),
                                         ("cash", pe["cash"]), ("upi", pe["upi"]), ("bal", pe["balance"])):
                            if val:
                                v = int(round(val)) if isinstance(val, float) else val
                                h = h.replace("id='%s' inputmode='numeric'" % fid,
                                              "id='%s' inputmode='numeric' value='%s'" % (fid, esc(v)), 1)
                        if pe["urgent"]:
                            h = h.replace("<input type='checkbox' id='urg'", "<input type='checkbox' id='urg' checked", 1)
                            h = h.replace("<div id='ut' style='display:none'>", "<div id='ut'>", 1)
                        note = ("<div class='pre'><div class='lbl'>%s से</div><div class='sm2'>%s · %s</div><div "
                                "class='sm2 mu'>भरा हुआ है — Lab No. देखकर Save करें।</div></div>" % (
                                    esc(name_of(pe["staff"]) if pe["kind"] == "centre" else "DTH"),
                                    esc(("Slip %s" % pe["slip_no"]) if pe["slip_no"] else "IPD %s" % pe["ipd_no"]),
                                    esc(paid_words(pe) if pe["kind"] == "centre" else J.KIND_EN[pe["kind"]])))
                        h = h.replace("<section><div class='cd'>", "<section><div class='cd'>" + note, 1)
                    elif pe["state"] not in OPEN_PRE:
                        h = h.replace("<section><div class='cd'>", "<section><div class='cd'><div class='warn'>ये सैंपल "
                                      "पहले ही आ चुका / हटाया गया।</div>", 1)
                held = one(c, J.as_int(request.args.get("held"))) if request.args.get("held") else None      # S1619
                if held is not None and held["kind"] == "centre" and "<section><div class='cd'>" in h:
                    h = h.replace("<section><div class='cd'>", "<section><div class='cd'>" + _held_note(held), 1)
                # a home booking tapped: the collector's payment in the three boxes
                bk = W._bk_one(c, J.as_int(request.args.get("bk"))) if request.args.get("bk") else None
                hr = home_row(c, bk["id"]) if bk is not None else None
                if bk is not None and bk["state"] == "open" and hr is not None and hr["state"] == "taken":
                    h = re.sub(r"id='cash' inputmode='numeric' value='\d+'", "id='cash' inputmode='numeric' value='%s'"
                               % (int(round(hr["cash"])) if hr["cash"] else ""), h, count=1)
                    for fid, val in (("upi", hr["upi"]), ("bal", hr["balance"])):
                        if val:
                            h = h.replace("id='%s' inputmode='numeric'" % fid,
                                          "id='%s' inputmode='numeric' value='%d'" % (fid, int(round(val))), 1)
                    h = h.replace("Amount Cash ₹ में भरा है — UPI हो तो बदलें।", "%s ने लिया %s · %s — वही भरा है।" % (
                        esc(name_of(hr["staff"])), esc(_when(hr["taken_at"])), esc(paid_words(hr))), 1)
                if pre:
                    sec = "<section><h2>रास्ते में · %d</h2>%s</section>" % (len(pre), "".join(_pre_card(x) for x in pre))
                    i = h.find("<section><h2>आने वाले")
                    if i >= 0:
                        e = h.find("</section>", i)
                        i = e + len("</section>") if e >= 0 else i
                    else:
                        i = h.find("<section><h2>")
                    if i >= 0:
                        h = h[:i] + sec + h[i:]
                r.set_data(h)
            finally:
                c.close()
        except Exception:                                                  # noqa: BLE001
            pass
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


def link(c, rid, sid, who):
    c.execute("UPDATE lab_collect SET state='arrived', sample_id=?, arrived_by=?, arrived_at=? WHERE id=? AND state IN"
              " ('here','sent','taken','allotted','seen')", (sid, who, J.stamp(), rid))
    r = one(c, rid)
    J.add_event(c, "pre_entry", who, sid, value=json.dumps({"id": rid, "kind": r["kind"], "staff": r["staff"],
                                                           "at": r["taken_at"] or r["at"]}, ensure_ascii=False))
    c.commit()


def auto_match(c, s):
    """A sample saved at reception without the tap: the open entry with the same slip (centre, DTH OPD), or the one
    open entry of the same kind and IPD (indoor DTH, the last 2 days)."""
    if s["slip_no"]:
        kinds = ("centre",) if s["kind"] == "lab" else (("dth_opd",) if s["kind"] == "dth_opd" else ())
        if kinds:
            m = rows(c, "slip_no=? AND kind=? AND state IN ('here','sent')", (s["slip_no"], kinds[0]))
            return m[0]["id"] if len(m) == 1 else None
    if s["ipd_no"] and s["kind"] in DTH_KINDS:
        m = rows(c, "ipd_no=? AND kind=? AND state IN ('here','sent') AND day>=?", (s["ipd_no"], s["kind"], since(2)))
        return m[0]["id"] if len(m) == 1 else None
    return None


def _billed(c, slip):
    """S1619: Labmate (at NK) already holds a bill of this slip (Req. No), yesterday or today -- the sample is here. When that cannot be
    read, True: the save as ever."""
    if not J.has(c, "bills") or "req_no" not in J.cols(c, "bills"):
        return True
    for (rq,) in c.execute("SELECT req_no FROM bills WHERE source=? AND COALESCE(cancelled,0)=0 AND bill_date>=?", (J.MACHINE, since(1))):
        if J.norm_num(rq) == slip:
            return True
    return False


def centre_hold(j, u):
    """S1619: reception's Save of a centre's slip that is not at NK yet -> its 'on its way' entry, no Lab No. Returns the answer to send
    instead of the save, or None for the save as ever."""
    if not on() or str(j.get("kind") or "") != "lab" or J.as_int(j.get("pe")) or j.get("bk"):
        return None
    t = J.today()
    if str(j.get("day") or "") != t:
        return None
    slip = J.norm_num(j.get("slip"))
    if not re.fullmatch(r"\d{3,6}", slip or ""):
        return None
    c = con()
    try:
        f = J.family_of(slip, J.books(c))
        if f is None or f[0] not in CENTRE_FAMS or _billed(c, slip):
            return None
        if rows(c, "slip_no=? AND kind='centre' AND state IN ('here','sent')", (slip,)):
            return _bad("स्लिप %s पहले से 'रास्ते में' लिखी है — सैंपल NK आ गया हो तो 'रास्ते में' पर 'आ गए → Lab No.' दबाएँ" % slip)
        if c.execute("SELECT 1 FROM lab_sample WHERE slip_no=? AND cancelled_at IS NULL AND day>=?", (slip, since(60))).fetchone():
            return None                                                    # entered before: the save says so, as ever
        cash, upi, bal = money3(j)
        cur = c.execute("INSERT INTO lab_collect (kind, staff, place, day, slip_no, cash, upi, balance, urgent, state, who, at)"
                        " VALUES ('centre',?,?,?,?,?,?,?,?,'here',?,?)", (u, f[0], t, slip, cash or None, upi or None, bal or None,
                                                                          1 if j.get("urgent") else 0, u, J.stamp()))
        rid = cur.lastrowid
        c.commit()
        return jsonify({"ok": True, "held": rid, "go": "%s?held=%d" % (W.R, rid)})
    finally:
        c.close()


def _held_note(r):
    """S1619: the line reception's page shows after a centre's slip was written 'on its way'."""
    return ("<div class='pre'><div class='lbl'>रास्ते में लिखा — Lab No. नहीं लगा</div><div class='sm2'>Slip %s · %s · %s</div><div "
            "class='sm2 mu'>सेंटर का सैंपल। NK पहुँचने पर 'रास्ते में' पर 'आ गए → Lab No.' दबाएँ।</div></div>" % (
                esc(r["slip_no"]), esc(r["place"] or ""), esc(paid_words(r))))


def _w_api(fn):
    def w(*a, **k):
        j = request.get_json(silent=True)
        if not isinstance(j, dict) or j.get("a") != "save":
            return fn(*a, **k)
        try:
            held = centre_hold(j, LS.user())                               # S1619
        except Exception as ex:                                            # noqa: BLE001 -- the save as ever
            print("lab_collect: centre_hold %s" % type(ex).__name__, file=sys.stderr)
            held = None
        if held is not None:
            return held
        pe = J.as_int(j.get("pe"))
        if pe:
            try:
                c = con()
                try:
                    r = one(c, pe)
                finally:
                    c.close()
                if r is None or r["state"] not in OPEN_PRE:
                    return _bad("ये सैंपल पहले ही आ चुका")
            except Exception:                                              # noqa: BLE001
                pass
        resp = fn(*a, **k)
        try:
            rr = resp[0] if isinstance(resp, tuple) else resp
            d = rr.get_json(silent=True) if hasattr(rr, "get_json") else None
            if d and d.get("ok") and d.get("id"):
                c = con()
                try:
                    sid = int(d["id"])
                    u = LS.user()
                    s = J.sample(c, sid)
                    if pe:
                        link(c, pe, sid, u)
                    elif j.get("bk"):
                        hr = home_row(c, J.as_int(j.get("bk")))
                        if hr is not None and hr["state"] != "cancelled":
                            link(c, hr["id"], sid, u)
                    elif s is not None:
                        m = auto_match(c, s)
                        if m:
                            link(c, m, sid, u)
                finally:
                    c.close()
        except Exception:                                                  # noqa: BLE001
            pass
        return resp
    w.__name__ = getattr(fn, "__name__", "w")
    return w


def summary_line(c, plain=False):
    t = J.today()
    bs = home_bookings(c, since(7), t)
    if not bs:
        return ""
    st = [home_row(c, b["id"]) for b in bs]
    na = sum(1 for r in st if r is None or r["state"] == "cancelled")
    ns = sum(1 for r in st if r is not None and r["state"] == "allotted")
    nt = sum(1 for r in st if r is not None and r["state"] == "taken")
    if plain:                                        # the owner's check page (its own layout)
        return ("<div class='warn'><b>Home collections · %d</b> — not allotted %d · not seen %d · collected %d · "
                "<a href='%s'>Open ›</a></div>" % (len(bs), na, ns, nt, HOME))
    return ("<div class='cd%s'><div class='row'><span class='f1'><b>Home collections · %d</b> — not allotted %d · not "
            "seen %d · collected %d</span><a class='x' href='%s' style='line-height:34px;text-decoration:none'>Open ›</a>"
            "</div></div>" % (" edge2" if (na or ns) else "", len(bs), na, ns, nt, HOME))


def _w_summary(fn):
    def w(*a, **k):
        try:
            u = LS.user()
            if on() or is_owner(u):
                c = con()
                try:
                    home_alerts(c)
                    line, plain = summary_line(c), summary_line(c, True)
                finally:
                    c.close()
            else:
                line = plain = ""
        except Exception:                                                  # noqa: BLE001
            line = plain = ""
        r = fn(*a, **k)
        try:
            h = _html(r)
            if h is not None and "Your check — today's slips vs Labmate" in h and getattr(J, "lead", None) and \
                    J.lead() == "labmate":
                h = h.replace("Your check — today's slips vs Labmate", "Your check — Labmate, with what reception and the "
                              "staff added", 1)
                h = h.replace("Reception entry</th>", "Entered by</th>", 1)
                r.set_data(h)
            if h is not None and line and "<div class='bd'>" in h:
                r.set_data(h.replace("<div class='bd'>", "<div class='bd'>" + line, 1))
            elif h is not None and plain and "<div class='tiles'>" in h:
                r.set_data(h.replace("<div class='tiles'>", plain + "<div class='tiles'>", 1))
        except Exception:                                                  # noqa: BLE001
            pass
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


# =====================================================================================================================
# S1311_LAB_PAGES_LIVE (NK Pathology, session 701, 14-Dec-2026) -- his 06:46: an open page never refreshed itself, "a
# drawback to be noted and worked upon". ONE APPENDED BLOCK; everything above is unchanged; attach is re-bound.
#   GET /finance/lab/c/stamp  -> {"s": "..."} -- a stamp of what the lab pages show: Labmate's last copy read, every
#       tap and entry (lab_event, lab_sample, cancels), the alerts, the collection entries' states and the bookings.
#       Opening a page never changes it (the matcher's own rows are not in it), so a page never reloads itself in a loop.
#   Every lab journey page (reception's Samples . Reports . Slip books; the lab's list and the morning list; Dr
#   Bhawna's desk and PS; his check page; Home; the collection and DTH apps) asks every 20 s while it is on screen. A
#   changed stamp: the page reloads itself where it was; while someone is typing, has picked something, or a tap waits
#   for its second press, a bar shows instead ("नई जानकारी — देखें" / "New information — refresh") and waits for them.
#   The Estimate and the rates page are never refreshed (forms).
# =====================================================================================================================
KIT_S1311 = "S1311_LAB_PAGES_LIVE"
STAMP = "/finance/lab/c/stamp"
LIVE_EVERY = 20
LIVE_PAGES = ("s1282_samples", "s1282_reports", "s1282_books", "s1283_pending", "s1198_subah", "s1284_desk", "s1284_ps",
              "s1284_check", "s1304_home", "s1304_app", "s1306_dth")
STATE_N = "CASE state WHEN 'here' THEN 1 WHEN 'sent' THEN 2 WHEN 'allotted' THEN 3 WHEN 'seen' THEN 4 WHEN 'taken' THEN 5" \
          " WHEN 'arrived' THEN 6 WHEN 'open' THEN 7 ELSE 9 END"


def stamp_of(c):
    """What the lab pages show, in one line. Never touched by a page being opened."""
    parts = []
    for t, q, empty in (("settings", "SELECT IFNULL(MAX(CASE WHEN k='last_read' THEN v END),'') FROM settings", ""),
                        ("lab_event", "SELECT IFNULL(MAX(id),0) FROM lab_event", "0"),
                        ("lab_sample", "SELECT IFNULL(MAX(id),0)||'.'||COUNT(cancelled_at) FROM lab_sample", "0.0"),
                        ("lab_alert", "SELECT IFNULL(MAX(id),0)||'.'||COUNT(seen_at) FROM lab_alert", "0.0"),
                        ("lab_collect", "SELECT COUNT(*)||'.'||IFNULL(SUM(%s),0)||'.'||COUNT(given_at) FROM lab_collect"
                         % STATE_N, "0.0.0"),
                        ("lab_booking", "SELECT COUNT(*)||'.'||IFNULL(SUM(%s),0) FROM lab_booking" % STATE_N, "0.0"),
                        ("staff_balance", "SELECT IFNULL(MAX(id),0) FROM staff_balance", "0")):
        try:                                       # a table not made yet reads as an empty one (made by a page's open)
            parts.append(str(c.execute(q).fetchone()[0]) if J.has(c, t) else empty)
        except Exception:                                                  # noqa: BLE001
            parts.append("?")
    k = LK.link()                                          # S1408: the pages turn to / from 'not online' by themselves
    parts.append("off" if k and k["off"] else "on")
    return "|".join(parts)


def may_any(u):
    return bool(u) and (is_owner(u) or W.may_rec(u) or W.may_lab(u) or W.may_desk(u) or may_collect(u) or may_dth(u))


def stamp_api():
    u = LS.user()
    if not may_any(u):
        return jsonify({"ok": False}), 403
    try:
        c = J.con()
    except Exception:                                                      # noqa: BLE001
        return jsonify({"ok": False}), 503
    try:
        return jsonify({"ok": True, "s": stamp_of(c)})
    finally:
        c.close()


LIVE_JS = r"""
(function(){var S=%S%,U='%U%',EV=%EV%,HI=(document.documentElement.lang||'hi')!=='en',K='laby_'+location.pathname+location.search,
 bar=null,O0=null;
function ons(){var b=document.querySelectorAll('button.on'),a=[],all=document.querySelectorAll('button');
 for(var i=0;i<all.length;i++){if(all[i].classList.contains('on')){a.push(i)}}return a.join(',')}
function busy(){var a=document.activeElement;if(a&&/^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName))return true;
 var x=document.querySelectorAll('input,textarea,select');for(var i=0;i<x.length;i++){var e=x[i];
  if(e.type==='checkbox'||e.type==='radio'){if(e.checked!==e.defaultChecked)return true}
  else if(e.tagName==='SELECT'){for(var k=0;k<e.options.length;k++){if(e.options[k].selected!==e.options[k].defaultSelected)return true}}
  else if(e.type!=='hidden'&&e.value!==e.defaultValue)return true}
 if(document.querySelector('[data-arm]')||window._confirm)return true;
 try{if((localStorage.getItem('labq_'+(window.ME||''))||'[]')!=='[]')return true}catch(e){}
 return ons()!==O0}
function go(){try{sessionStorage.setItem(K,String(window.scrollY||0))}catch(e){}location.reload()}
function show(){if(bar)return;bar=document.createElement('div');bar.textContent=HI?'नई जानकारी — देखें':'New information — refresh';
 bar.setAttribute('style','position:fixed;left:0;right:0;bottom:0;z-index:99;background:#0B5F5F;color:#fff;text-align:center;'+
 'padding:12px;font-size:16px;font-weight:700;cursor:pointer');bar.onclick=go;document.body.appendChild(bar)}
function ask(){if(document.visibilityState&&document.visibilityState!=='visible')return;
 fetch(U,{credentials:'same-origin',cache:'no-store'}).then(function(r){if(r.status===403){clearInterval(T);return null}return r.json()})
 .then(function(j){if(!j||!j.ok||j.s===S)return;if(busy()){show()}else{go()}}).catch(function(){})}
try{var y=sessionStorage.getItem(K);if(y!==null){sessionStorage.removeItem(K);window.scrollTo(0,parseInt(y,10)||0)}}catch(e){}
O0=ons();var T=setInterval(ask,EV*1000);document.addEventListener('visibilitychange',function(){if(document.visibilityState==='visible'){ask()}});
})();
"""


def _live_script():
    try:
        c = J.con()
        try:
            s = stamp_of(c)
        finally:
            c.close()
    except Exception:                                                      # noqa: BLE001
        return ""
    return "<script>%s</script>" % LIVE_JS.replace("%S%", json.dumps(s)).replace("%U%", STAMP).replace(
        "%EV%", str(LIVE_EVERY))


def _w_live(fn):
    def w(*a, **k):
        r = fn(*a, **k)
        try:
            h = _html(r)
            if h is not None and "</body>" in h and "laby_" not in h:
                r.set_data(h.replace("</body>", _live_script() + "</body>", 1))
        except Exception:                                                  # noqa: BLE001
            pass
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


def _wrap_live(state):
    vf = state.app.view_functions
    for ep, fn in list(vf.items()):
        if ep.rsplit(".", 1)[-1] in LIVE_PAGES and not getattr(fn, "_s1311", False):
            vf[ep] = _w_live(fn)
            vf[ep]._s1311 = True


_attach_s1304 = attach


def attach(bp, fin_db_getter=None):
    _attach_s1304(bp, fin_db_getter)
    bp.add_url_rule(STAMP, "s1311_stamp", stamp_api)
    bp.record(_wrap_live)
    return bp
