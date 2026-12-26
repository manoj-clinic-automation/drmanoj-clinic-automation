#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_msg.py -- S1554_LAB_MESSAGES (NK Pathology, session 756, 22-Dec-2026; the six screens of artifact PT7bPbn6YUaeTqMUSmjboY, his 'build' of 20:32). THE LAB MOBILE'S OWN ROAD.

  reception's Samples form    one box: the patient's mobile, or the clinic ID of a patient of Dr Manoj (the clinic's own number is taken); 'not given'; 'may be reminded'. No Save without one.
  /finance/lab/r/msgs         reception, Hindi: printed reports nobody has said are here (one button for all), patients with no number, a message to look at, today's messages (last four digits)
  /finance/lab/messages       him and Dr Bhawna: sent, waiting, the mobile, the switches, who took the mobile; the code that sets the mobile up (him)
  /finance/lab/messages/lines the line that goes with 'report ready' by the test done: words, and which package is shown (its tests, MRP and price from the master)
  THE MOBILE (public paths, each checks its own key):  GET /finance/api/lab/msg/next . POST /finance/api/lab/msg/done . /finance/api/lab/msg/setup (a six-digit code, once)

THE MESSAGES   got     the sample is received: once, when reception or Labmate has it, whichever is first
               ready   the report is given to reception: the lab's 'given' or reception's 'received', whichever is first (his 20:30); never while a part of it is still to come
               result  a patient of Dr Manoj: the short result to HIS WhatsApp, 20 minutes after Labmate prints it
No name, Lab No., result or money is in a patient's message. DTH's patients and the centres' get none. One message a minute at most, 8:30 am to 8:30 pm, each handed to the mobile ONCE
(F-960: a message handed twice is a message sent twice); one the mobile never confirmed is shown to reception, who sends it again or not.
THE NUMBER is kept in lab.db's lab_mob beside its patient, for later use (reminders, families). Only reception types it; every page shows the last four digits. A clinic ID in Labmate's name
gives the clinic's own number only when the first name there agrees.
NOT TOUCHED: the reception mobile, its key, its queue, its macro (the parent's and Sanjeevni's). Labmate is never written. Off until he turns it on (lab.msg.on)."""
import datetime as dt
import difflib
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import sys
import time

from flask import Response, jsonify, request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_bhawna_pages as B                                               # noqa: E402
import lab_card as C                                                       # noqa: E402
import lab_journey as J                                                    # noqa: E402
import lab_journey_web as W                                                # noqa: E402
import lab_look as LK                                                      # noqa: E402
import lab_msg_watch as V                                                  # noqa: E402
import lab_send as SD                                                      # noqa: E402
import lab_staff as LS                                                     # noqa: E402
import lab_tools as LT                                                     # noqa: E402

KIT = "S1554_LAB_MESSAGES"
# S1676_LAB_LINKS_POLL (the parent, S792, 26-Dec-2026; D9_NK_REVIEW fix 3; board planned_S792_nk_day_report_msg): the mobile's poll
# (msg/next) wrote 'seen' and 'battery' to lab.db on EVERY round -- a write transaction on the busy database each time. Now at most once
# a minute per worker (a battery that changed is written with the next one); the doctor's 'phones' check reads 'seen' at minute grain.
SEEN_EVERY_S = 60
_SEEN = {"at": 0.0}
PAGE, OWN, LINES = V.PAGE, V.OWN, V.OWN + "/lines"
API = "/finance/api/lab/msg"
MACRO = os.path.join(HERE, "lab_msg_macro.json")
K_TOK, K_CODE, K_ME = "lab.msg.token", "lab.msg.code", "lab.msg.mine_to"
KINDS = (("got", "Sample received", "From reception's entry or Labmate's, whichever is first"), ("ready", "Report ready", "When the report is given to reception"),
         ("result", "My patients' short result to me", "On your WhatsApp, 20 minutes after Labmate prints it"))
DAY_MOST, UNSURE_MIN, CODE_MIN, RESULT_WAIT = 80, 5, 15, 20
KEEP = {"got": 3 * 60, "ready": 48 * 60, "result": 48 * 60, "test": 30}      # minutes a message waits before it is out of date
MINE = re.compile(r"^Dr Manoj (Kumar )?Agarwal$", re.I)
NO_NAME = r"HCG|PREGN|HIV|HBS|HCV|HEPATIT|VDRL|SYPHIL|TPHA|FNAC|\bPAP\b|\bLBC\b|BIOPS|HISTO|CYTO|SEMEN|DUAL MARKER|ANTE ?-?NATAL|PRE ?-?MARITAL"
GROUPS = (                                                                 # the first that fits; the package shown and the words, both his to change
    ("body", "Full body package", r"\bSCREEN ?\d|ESSENTIAL|ELDERLY|YOUNG ADULT|FULL BODY|HEALTH CHECK", "साल में एक बार पूरी जाँच, परिवार की भी।", "Screen 4", "और भी Full body पैकेज उपलब्ध"),
    ("fever", "Fever tests", r"FEVER|WIDAL|TYPHI|DENGUE|MALARIA|CHIKUN", "बुखार ठीक न हो तो दोबारा जाँच में देर न करें।", "Fever Panel 2", "और भी Fever पैनल उपलब्ध"),
    ("sugar", "Sugar, HbA1c", r"SUGAR|GLUCOSE|HBA1C|HB ?A1C|GLYCO|DIABET", "शुगर की नियमित जाँच ज़रूरी है।", "Diabetic Panel Complete", "और भी Diabetic पैनल उपलब्ध"),
    ("thyroid", "Thyroid", r"\bTSH\b|THYRO|\bFT[34]\b|\bT[34]\b", "दोबारा जाँच डॉक्टर के बताए समय पर कराएँ।", "Thyroid Panel 2", "और भी Thyroid पैनल उपलब्ध"),
    ("vit", "Vitamin D, B12", r"VIT|25 ?-?OH|B ?-?12", "इलाज के बाद दोबारा जाँच डॉक्टर की सलाह से कराएँ।", "Vitamin+ Health Check Up", "और भी Vitamin पैनल उपलब्ध"),
    ("joint", "Joints: uric acid, CRP", r"URIC|\bCRP\b|C ?-?REACTIVE|\bR\.? ?A\.? ?FACTOR|RHEUMAT|ANTI ?-?CCP|BONE", "हड्डी और जोड़ की पूरी जाँच एक साथ।", "Bone and Joint Panel", "और भी पैनल उपलब्ध"),
    ("all", "Everything else", r".", "पूरे शरीर की जाँच एक साथ।", "Screen 1", "और भी Full body पैकेज उपलब्ध"))
esc = LK.esc
LINK = {ord("+"): "\u207a", ord("&"): "and", ord("#"): "No.", ord("%"): "\uff05"}      # the mobile opens a wa.me link: these four would cut or change the words in it
CARDS = {}                                                                 # S1556: more cards for his page, each a function(own) -> html
_SCAN = {"t": 0.0}


# ------------------------------------------------------------------------------------------------------------ settings
def on():
    return LS.setting(V.ON, "0") == "1"


def kind_on(k):
    return k == "test" or LS.setting("lab.msg.%s" % k, "1") == "1"


def put(key, value):
    """A finance setting that is written nowhere else (a key, a number)."""
    con = LS._fin()
    if con is None:
        raise ValueError("The settings could not be opened just now.")
    con.execute("INSERT INTO setting (key, value, note) VALUES (?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value, "S1554 (NK Pathology)"))
    con.commit()


def ten(v):
    n = re.sub(r"\D", "", "%s" % (v or ""))
    n = n[2:] if len(n) == 12 and n.startswith("91") else n[1:] if len(n) == 11 and n.startswith("0") else n
    return n if re.fullmatch(r"[6-9]\d{9}", n) else ""


# ------------------------------------------------------------------------------------------------------------ the number
def clinic_row(cid):
    """(name, mobile) of a clinic ID in the clinic's own list, or None."""
    con = LS._fin()
    cid = re.sub(r"\D", "", "%s" % (cid or "")).lstrip("0")
    if con is None or not cid:
        return None
    try:
        r = con.execute("SELECT name, mobile FROM patient_ref WHERE clinic_id=? ORDER BY (merged_into IS NULL OR merged_into='') DESC, id LIMIT 1", (cid,)).fetchone()
    except Exception:                                                      # noqa: BLE001
        return None
    return (r[0] or "", ten(r[1])) if r else None


def _first(s):
    ws = [w for w in re.sub(r"[^A-Z ]", " ", ("%s" % (s or "")).upper()).split() if w not in ("MR", "MRS", "MS", "SMT", "DR", "KM", "BABY", "MASTER", "MD", "MOHD", "SHRI")]
    return ws[0] if ws else ""


def same_first(a, b):
    a, b = _first(a), _first(b)
    return bool(a and b) and difflib.SequenceMatcher(None, a, b).ratio() >= 0.75


def read_box(v, no=False):
    """The one box of reception's form -> (mobile or None, 'typed' | 'clinic' | 'no', clinic ID)."""
    raw = re.sub(r"\D", "", "%s" % (v or ""))
    if no:
        return None, "no", ""
    if not raw:
        raise ValueError("मरीज़ का मोबाइल लिखें, या “नंबर नहीं दिया” चुनें")
    n = ten(raw)
    if n:
        if n == SD.phone():
            raise ValueError("ये लैब का अपना नंबर है। मरीज़ का नंबर लिखें।")
        return n, "typed", ""
    if len(raw) > 7:
        raise ValueError("मोबाइल 10 अंक का लिखें")
    r = clinic_row(raw)
    if r is None:
        raise ValueError("क्लिनिक ID %s नहीं मिली। मोबाइल लिखें।" % raw)
    if not r[1]:
        raise ValueError("इस क्लिनिक ID पर मोबाइल नहीं है। मोबाइल लिखें।")
    return r[1], "clinic", raw.lstrip("0")


def keep(c, sid, bk, mobile, src, cid, remind, who):
    c.execute("INSERT INTO lab_mob (sample_id, bkey, mobile, src, clinic_id, remind, who, at) VALUES (?,?,?,?,?,?,?,?)", (sid, bk, mobile, src, cid or None, remind, who, J.stamp()))
    c.commit()


def row_of(c, d):
    r = None
    if d["sid"]:
        r = c.execute("SELECT mobile, src FROM lab_mob WHERE sample_id=? ORDER BY id DESC LIMIT 1", (d["sid"],)).fetchone()
    if r is None and d["bkey"]:
        r = c.execute("SELECT mobile, src FROM lab_mob WHERE bkey=? ORDER BY id DESC LIMIT 1", (d["bkey"],)).fetchone()
    return r


def number_of(c, d):
    """This patient's mobile, or ''. What reception said stands; else the clinic's own number by the ID in Labmate's name, when the first name agrees."""
    r = row_of(c, d)
    if r is not None:
        return r[0] or ""
    b = d["bill"]
    p = clinic_row(b.get("clinic_id")) if b and b.get("clinic_id") else None
    if p and p[1] and same_first(p[0], b.get("name")):
        keep(c, d["sid"], d["bkey"], p[1], "clinic", b["clinic_id"], None, "")
        return p[1]
    return ""


# ------------------------------------------------------------------------------------------------------------ the words
def sign():
    return "*N. K. Pathology*\n_Accurate | Affordable | Reliable_\nरामपुर गार्डन, बरेली"


def m_got(day):
    return ("*आपका सैंपल मिल गया, धन्यवाद।*\n%s\n\nरिपोर्ट लेने आएँ तो *बुकिंग स्लिप*, जो आपको दी गई है, साथ लाएँ। रिपोर्ट तैयार होते ही यहीं बताएँगे।\n\n✓ फ़ुल-टाइम MD Pathologist, %d+ साल का अनुभव\n✓ हॉर्मोन और विटामिन की जाँच, urgent रिपोर्ट भी\n\n%s"
            % (hdate(day), LT.years(), sign()))


HMON = ("जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर")


def hdate(day):
    d = dt.date.fromisoformat(day)
    return "%d %s" % (d.day, HMON[d.month - 1])


def group_of(tests):
    """The line a patient gets, by the names of the tests booked. One of the private tests anywhere on the bill: the general line, always."""
    names = " | ".join("%s" % t[1] for t in tests).upper()
    if re.search(NO_NAME, names):
        return GROUPS[-1]
    return next(g for g in GROUPS if re.search(g[2], names or "-"))


def _pk(s):
    return re.sub(r"\s+", " ", ("%s" % (s or "")).replace("\u00a0", " ")).strip().lower()


def words(g):
    return (LS.setting("lab.msg.line.%s" % g[0], "") or g[3]).strip()


def shown(g, M):
    """The package of this line in the master, or None when it is not there or not sold."""
    want = _pk(LS.setting("lab.msg.pkg.%s" % g[0], "") or g[4])
    return next((p for p in SD.packs(M) if _pk(p["name"]) == want), None)


def line(g, LM, M):
    p, out = shown(g, M), [words(g)]
    if p:
        out.append("*%s: %d टेस्ट*" % (p["name"].replace("\u00a0", " "), LM.count(p["tests"], M["by"])))
        out.append("MRP %s, *आपके लिए %s*" % (J.inr(p["mrp"]), J.inr(p["price"])) if p["mrp"] and p["mrp"] > p["price"] else "*आपके लिए %s*" % J.inr(p["price"]))
    return "\n".join(out + [g[5]])


def m_ready(c, tests):
    LM, M = SD._master(c)
    return "*आपकी रिपोर्ट तैयार है।*\nबुकिंग स्लिप साथ लाएँ।\nसोमवार से शनिवार: %s\nरविवार: %s\n\n%s\n\n%s" % (SD.word("week"), SD.word("sunday"), line(group_of(tests), LM, M), sign())


def before(c, d):
    """{test: (value, day)} of this clinic ID's last earlier bill that holds it: only by the clinic ID, never by a name."""
    cid, out = (d["bill"] or {}).get("clinic_id"), {}
    if not cid:
        return out
    for src, ref, day in c.execute("SELECT source, refno, substr(bill_date,1,10) FROM bills WHERE clinic_id=? AND cancelled=0 AND bill_date<? AND NOT (source=? AND refno=?) ORDER BY bill_date DESC LIMIT 6",
                                   (cid, d["bill"]["bill_date"], d["bill"]["source"], d["bill"]["refno"])).fetchall():
        e = J.item_of(c, None, "%s|%s" % (src, ref))
        if e and e["bill"] and same_first(e["bill"]["name"], d["bill"]["name"]):
            R = C.readings(c, e)
            for x in R["out"] + R["in"]:
                out.setdefault(x[0], (x[1], day))
    return out


def m_result(c, d):
    """A patient of his, short: what is out of range first. None when no value is in Labmate."""
    R, b = C.readings(c, d), C.bill_row(c, d)
    if not (R["out"] or R["in"] or R["nc"] or R["paper"]):
        return None
    who = ", ".join(x for x in (W._stmt_name(d["name"]), " ".join(x for x in (re.sub(r"\s*Yr\.?", "", "%s" % (b.get("age") or "")).strip(), ("%s" % (b.get("sex") or "")).strip()[:1].upper()) if x)) if x)
    cid, was = (d["bill"] or {}).get("clinic_id"), before(c, d) if R["out"] else {}
    out = ["*%s*" % who, "%s%s" % (J.dm(d["day"]), ", clinic ID %s" % cid if cid else ""), ""]
    if R["out"]:
        out.append("*Outside range*")
        for n, v, rg, way, cr in R["out"][:25]:
            w = was.get(n)
            out.append("%s *%s*%s%s%s" % (n, v, {"low": " (low)", "high": " (high)"}.get(way, ""), " CRITICAL" if cr else "", ", was %s on %s" % (w[0], J.dm(w[1])) if w else ""))
        out.append("")
    ls, fine = C.lines(c, d), []
    for t in d["tests"]:
        js = [C.judge(x["v"], x["a"], x["b"], x["code"]) for x in C.mine(ls, t[0], d["tests"]) if x["v"]]
        if js and all(j == "in" for j in js):
            fine.append(t[1])
    if fine:
        out += ["*Normal:* " + ", ".join(fine), ""]
    elif R["in"]:
        out += ["%d other values in range" % len(R["in"]), ""]
    if R["nc"]:
        out += [", ".join("%s: %s" % (a, z) for a, z in R["nc"][:8]), ""]
    if R["paper"]:
        out += ["On the printed report: " + ", ".join(R["paper"][:8]), ""]
    return "\n".join(out + ["*N. K. Pathology*"])


# ------------------------------------------------------------------------------------------------------------ the queue
def _keys(kind, d):
    return ["%s|s%s" % (kind, d["sid"])] * bool(d["sid"]) + ["%s|b%s" % (kind, d["bkey"])] * bool(d["bkey"])


def have(c, kind, d):
    ks = _keys(kind, d)
    return bool(ks) and c.execute("SELECT 1 FROM lab_msgq WHERE key IN (%s) LIMIT 1" % ",".join("?" * len(ks)), ks).fetchone() is not None


def queue(c, kind, d, to, text):
    c.execute("INSERT OR IGNORE INTO lab_msgq (key, kind, sample_id, bkey, slip, mobile, last4, text, state, at) VALUES (?,?,?,?,?,?,?,?,'wait',?)",
              (_keys(kind, d)[0], kind, d["sid"], d["bkey"], V.slip(d), to, to[-4:], text, J.stamp()))
    c.commit()


def scan(c, force=False):
    """What has happened since the last look -> the messages to go. Read from the journey itself; nothing here waits for a tap but 'ready'."""
    if not on() or (not force and time.time() - _SCAN["t"] < 45):
        return
    _SCAN["t"] = time.time()
    now, since = J.now(), LS.setting(V.SINCE, "") or "9999"
    day = lambda k: (now.date() - dt.timedelta(days=k)).isoformat()        # noqa: E731
    if kind_on("got"):
        for d in J.items(c, day(0)):
            if V.counter(d) and d["received"] and J.stamp(d["received"]) >= since and J.mins(now, d["received"]) <= KEEP["got"] and not d["over"] and not have(c, "got", d) and not have(c, "ready", d):
                to = number_of(c, d)
                if to:
                    queue(c, "got", d, to, m_got(d["day"]))
    if kind_on("ready"):
        lo, seen = max(since, J.stamp(now - dt.timedelta(hours=24))), set()
        for sid, bk in c.execute("SELECT DISTINCT sample_id, bkey FROM lab_event WHERE kind IN ('lab_handed','rec_received') AND at>=?", (lo,)).fetchall():
            d = J.item_of(c, sid, bk) if (sid or bk) else None
            if d is None or (d["sid"], d["bkey"]) in seen:
                continue
            seen.add((d["sid"], d["bkey"]))
            if not V.counter(d) or d["over"] or not V.whole(d) or not (d["handed"] or d["rec"]) or (d["ok_ev"] and d["ok_ev"]["kind"] == "lab_notok") or have(c, "ready", d):
                continue
            to = number_of(c, d)
            if to:
                queue(c, "ready", d, to, m_ready(c, d["tests"]))
    me = ten(LS.setting(K_ME, ""))
    if kind_on("result") and me:
        for k in (1, 0):
            for d in J.items(c, day(k)):
                b = d["bill"]
                if not b or V.is_dth(d) or not MINE.match(LK.doc(b.get("refby")) or "") or not d["printed"] or not d["first_print"] or have(c, "result", d):
                    continue
                if J.stamp(d["first_print"]) < since or J.mins(now, d["first_print"]) < RESULT_WAIT or not V.whole(d):
                    continue
                t = m_result(c, d)
                if t:
                    queue(c, "result", d, me, t)


def take(c):
    """The next message for the mobile, marked as handed in the same step; None when there is none or it is not the hour."""
    now = J.now()
    for k, m in KEEP.items():
        c.execute("UPDATE lab_msgq SET state='skip', why='out of date' WHERE state='wait' AND kind=? AND at<?", (k, J.stamp(now - dt.timedelta(minutes=m))))
    c.commit()
    hours = V.open_now(now)
    if c.execute("SELECT COUNT(*) FROM lab_msgq WHERE out_at>=?", (J.today(),)).fetchone()[0] >= DAY_MOST:
        return None
    for i, kind, mob, text in c.execute("SELECT id, kind, mobile, text FROM lab_msgq WHERE state='wait' ORDER BY (kind='test') DESC, id").fetchall():
        if kind != "test" and not (hours and on()):
            continue
        if not kind_on(kind):
            c.execute("UPDATE lab_msgq SET state='skip', why='switched off' WHERE id=? AND state='wait'", (i,))
            c.commit()
            continue
        if kind == "got" and c.execute("SELECT 1 FROM lab_msgq WHERE kind='got' AND mobile=? AND state IN ('out','sent') AND out_at>=? LIMIT 1", (mob, J.stamp(now - dt.timedelta(minutes=30)))).fetchone():
            c.execute("UPDATE lab_msgq SET state='skip', why='the same number was just told' WHERE id=? AND state='wait'", (i,))      # a family that came together
            c.commit()
            continue
        got = c.execute("UPDATE lab_msgq SET state='out', out_at=? WHERE id=? AND state='wait'", (J.stamp(now), i)).rowcount
        c.commit()
        if got:
            return {"id": i, "to": "91" + mob, "text": text.translate(LINK)}
    return None


def unsure(c):
    """Handed to the mobile, never confirmed by it."""
    return c.execute("SELECT id, kind, slip, last4, out_at FROM lab_msgq WHERE state='out' AND out_at<? AND out_at>=? ORDER BY id",
                     (J.stamp(J.now() - dt.timedelta(minutes=UNSURE_MIN)), J.stamp(J.now() - dt.timedelta(days=2)))).fetchall()


# ------------------------------------------------------------------------------------------------------------ the mobile's doors
def _key_ok():
    tok, given = LS.setting(K_TOK, ""), request.headers.get("X-Phone-Token", "")
    return bool(tok and given) and hmac.compare_digest(str(given).strip(), tok)


BUSY_MS = 4000                                                             # S1620: the mobile's poll waits this long for a busy lab.db


def _busy(ex):
    """S1620 (the parent, S773, 25-Dec-2026; D1659): lab.db held by another writer -- sqlite's 'database is locked' / 'busy'."""
    return isinstance(ex, sqlite3.OperationalError) and ("locked" in str(ex) or "busy" in str(ex))


def api_next():
    """S1620: when lab.db is busy, a short wait, then 'nothing now' -- the mobile asks again on its next round (it was a 500, and a worker held
    20 s for every poll while the database was held)."""
    if not _key_ok():
        return jsonify(ok=False, error="bad_token"), 401
    c = None
    try:
        c = J.con()
        c.execute("PRAGMA busy_timeout=%d" % BUSY_MS)
        V.ensure(c)
        b = re.sub(r"\D", "", request.args.get("b") or "")[:3]
        if time.time() - _SEEN["at"] >= SEEN_EVERY_S:                     # S1676: at most once a minute
            V.put_kv(c, "seen", J.stamp())
            if b:
                V.put_kv(c, "battery", b)
            c.commit()
            _SEEN["at"] = time.time()
        try:
            scan(c)
        except Exception as ex:                                            # noqa: BLE001 -- what already waits still goes
            print("lab_msg: scan %s" % type(ex).__name__, file=sys.stderr)
        r = jsonify(take(c) or {})
        r.headers["Cache-Control"] = "no-store"
        return r
    except sqlite3.OperationalError as ex:
        if not _busy(ex):
            raise
        print("lab_msg: BUSY lab.db on msg/next (S1620) -- nothing now, the mobile asks again", file=sys.stderr)
        r = jsonify({})
        r.headers["Cache-Control"] = "no-store"
        return r
    finally:
        if c is not None:
            c.close()


def api_done():
    if not _key_ok():
        return jsonify(ok=False, error="bad_token"), 401
    j = request.get_json(silent=True) or {}
    c = J.con()
    try:
        V.ensure(c)
        n = c.execute("UPDATE lab_msgq SET state='sent', sent_at=? WHERE id=? AND state='out'", (J.stamp(), J.as_int(j.get("id")) or 0)).rowcount if j.get("ok") is True else 0
        c.commit()
        return jsonify(ok=bool(n))
    finally:
        c.close()


def _hash(code, salt):
    return hashlib.pbkdf2_hmac("sha256", code.encode(), salt.encode(), 60000).hex()


def new_code(key=None):
    code, salt = "%06d" % secrets.randbelow(1000000), secrets.token_hex(8)
    put(key or K_CODE, json.dumps({"h": _hash(code, salt), "salt": salt, "till": int(time.time()) + CODE_MIN * 60, "bad": 0}))
    return code


def check_code(key, code):
    """Do the six digits fit? They fit once; five wrong tries end the code."""
    try:
        k = json.loads(LS.setting(key, "") or "{}")
    except ValueError:
        k = {}
    code = re.sub(r"\D", "", "%s" % (code or ""))
    if not k.get("h") or k.get("bad", 0) >= 5 or time.time() > k.get("till", 0):
        return False
    if not hmac.compare_digest(_hash(code, k["salt"]), k["h"]):
        put(key, json.dumps(dict(k, bad=k.get("bad", 0) + 1)))
        return False
    put(key, "{}")
    return True


def use_code(code):
    """The six digits make a new key: a mobile set up before stops by itself. '' when they do not fit."""
    if not check_code(K_CODE, code):
        return ""
    tok = secrets.token_hex(24)
    put(K_TOK, tok)
    return tok


def api_setup():
    say = ""
    if request.method == "POST":
        tok = use_code(request.form.get("code"))
        if tok:
            with open(MACRO, encoding="utf-8") as fh:
                t = fh.read()
            t = t.replace("{{HOST}}", "https://followup.dr-manoj.in").replace("{{PHONE_TOKEN}}", tok)
            return Response(t, mimetype="application/octet-stream", headers={"Content-Disposition": 'attachment; filename="NK_WhatsApp.macro"', "Cache-Control": "no-store"})
        say = "<p style='color:#9E2318;font-weight:700'>This code does not fit, or its 15 minutes are over. Take a new one from the NK mobile page.</p>"
    h = ("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>NK mobile</title></head>"
         "<body style='font-family:system-ui,sans-serif;background:#E3EBE8;color:#101C19;margin:0;padding:20px;max-width:460px'><h1 style='font-size:22px'>Set up the NK mobile</h1>%s"
         "<form method='post'><label style='font-weight:700'>Six-digit code<input name='code' inputmode='numeric' maxlength='7' autocomplete='off' required style='display:block;width:100%%;box-sizing:border-box;font-size:26px;letter-spacing:4px;padding:10px;margin:6px 0 12px;border:1px solid #7F918B;border-radius:9px'></label>"
         "<button style='width:100%%;min-height:52px;border:0;border-radius:10px;background:#1B5E38;color:#fff;font-size:18px;font-weight:700'>Download the macro</button></form>"
         "<p style='line-height:1.5'>Then tap the downloaded file, open it with MacroDroid, and press Save.</p></body></html>" % say)
    return Response(h, mimetype="text/html", headers={"Cache-Control": "no-store"})


# ------------------------------------------------------------------------------------------------------------ reception's form
BOX = ("<div class='cd' id='mbx' style='background:#E6F3EB;border:2px solid #1B5E38;padding:12px;gap:8px'><label class='lbl' for='mob' style='color:#101C19;font-size:15px'>मरीज़ का मोबाइल, या क्लिनिक ID</label>"
       "<input class='in' id='mob' inputmode='numeric' maxlength='14' autocomplete='off' placeholder='10 अंक, या डॉ मनोज के मरीज़ की ID' style='width:100%;font-size:20px;font-weight:800' onchange='mbw()'><div class='sm2' id='mbs' role='status' style='color:#1B5E38;font-weight:700'></div>"
       "<label class='row' style='font-size:15px;min-height:44px'><input type='checkbox' id='mbr' style='width:24px;height:24px'> <b>पूछ लिया: आगे जाँच की याद भेज सकते हैं</b></label>"
       "<label class='row' style='font-size:15px;min-height:44px'><input type='checkbox' id='mbn' style='width:24px;height:24px'> <b>नंबर नहीं दिया / मैसेज नहीं चाहिए</b></label></div>")
BOX_JS = r"""
function mbv(i){var e=document.getElementById(i);return e?(e.type==='checkbox'?(e.checked?1:0):e.value):''}
function mbw(){var s=document.getElementById('mbs'),v=mbv('mob').replace(/\D/g,'');s.textContent='';if(!v||v.length>7)return;fetch('%DO%',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({a:'who',v:v})}).then(function(r){return r.json()}).then(function(j){s.textContent=j.ok?(j.name+' · मोबाइल •••• '+j.last4+' ✓'):(j.error||'')}).catch(function(){})}
if(typeof jpost==='function'){var _mbj=jpost;jpost=function(b,el,cb,to){if(b&&b.a==='save'&&document.getElementById('mbx')){b.mob=mbv('mob');b.mobno=mbv('mbn');b.mobok=mbv('mbr')}return _mbj(b,el,cb,to)}}
""".replace("%DO%", PAGE + "/do")
SAVE = re.compile(r"<button class='big dark' onclick=\"jpost\(\{a:'save',(?:\w+:\d+,)*kind:'lab'")


def _w_api(fn):
    """The Save of reception's form: the number is asked for first, kept after. Every other act goes by untouched."""
    def w(*a, **k):
        j = request.get_json(silent=True)
        if not (isinstance(j, dict) and j.get("a") == "save" and j.get("kind") == "lab" and on() and W.may_rec(LS.user())):
            return fn(*a, **k)
        fam = J.family_of(J.norm_num(j.get("slip")))
        ours = fam is None or fam[0] in V.COUNTER                          # a centre's patient: the number is welcome, never demanded
        try:
            got = read_box(j.get("mob"), bool(j.get("mobno")))
        except ValueError as ex:
            if ours or re.sub(r"\D", "", "%s" % (j.get("mob") or "")):
                return jsonify(ok=False, error=str(ex) if "mob" in j else "पेज फिर से खोलें, मोबाइल का खाना नया है"), 400
            got = None
        r = fn(*a, **k)
        try:
            x = (r[0] if isinstance(r, tuple) else r).get_json(silent=True) or {}
            if got and x.get("ok") and x.get("id"):
                c = J.con()
                try:
                    V.ensure(c)
                    keep(c, int(x["id"]), None, got[0], got[1], got[2], 1 if j.get("mobok") and got[0] else 0, LS.user())
                finally:
                    c.close()
        except Exception as ex:                                            # noqa: BLE001 -- the patient is saved; the number is then on the page's list of missing ones
            print("lab_msg: number not kept: %s" % type(ex).__name__, file=sys.stderr)
        return r
    w.__name__, w._s1554 = getattr(fn, "__name__", "w"), True
    return w


def _wrap(state):
    vf = state.app.view_functions
    for ep, fn in list(vf.items()):
        if ep.rsplit(".", 1)[-1] == "s1282_api" and not getattr(fn, "_s1554", False):
            vf[ep] = _w_api(fn)


def booked(bk):
    """The mobile of the open booking this form was opened from, as reception wrote it then."""
    if not J.as_int(bk):
        return ""
    c = J.con()
    try:
        r = c.execute("SELECT mobile FROM lab_booking WHERE id=? AND state='open'", (J.as_int(bk),)).fetchone() if J.has(c, "lab_booking") else None
        return ten(r[0]) if r else ""
    finally:
        c.close()


def after(resp):
    """The box in reception's form and the one line on top of its page."""
    try:
        if request.path != W.R or resp.status_code != 200 or (resp.mimetype or "") != "text/html" or not on() or not W.may_rec(LS.user()):
            return resp
        t = resp.get_data(as_text=True)
        m = SAVE.search(t)
        if m:
            t = t[:m.start()] + BOX.replace(" maxlength='14'", " maxlength='14' value='%s'" % booked(request.args.get("bk")), 1) + t[m.start():]
            i = t.rfind("</body>")
            t = t[:i] + "<script>" + BOX_JS + "</script>" + t[i:]
        c = J.con()
        try:
            V.ensure(c)
            n, u = len(V.not_said(c, J.now())), len(unsure(c))
            miss = len(missing(c))
        finally:
            c.close()
        bits = ["%d रिपोर्ट छपी, यहाँ आई?" % n] * bool(n) + ["%d का मोबाइल बाकी" % miss] * bool(miss) + ["%d मैसेज देखें" % u] * bool(u)
        i = t.find("<div class='bd'>")
        if i >= 0:
            t = t[:i + 16] + "<a class='kal' style='margin-bottom:8px%s' href='%s'><span>मरीज़ को मैसेज%s</span><span>खोलें</span></a>" % (
                ";background:#FFEFCB;color:#6B4200" if bits else "", PAGE, ": " + " · ".join(bits) if bits else "") + t[i + 16:]
        resp.set_data(t)
    except Exception:                                                      # noqa: BLE001 -- the page as it was
        pass
    return resp


# ------------------------------------------------------------------------------------------------------------ reception's page
def missing(c):
    """Today's patients of our counter, since the messages were turned on, with no number and nobody's word that there is none."""
    since = LS.setting(V.SINCE, "") or "9999"
    return [d for d in J.items(c, J.today()) if V.counter(d) and d["received"] and J.stamp(d["received"]) >= since and not d["over"] and not number_of(c, d) and row_of(c, d) is None]


K_HI = {"got": "सैंपल मिला", "ready": "रिपोर्ट तैयार", "result": "डॉ मनोज को रिज़ल्ट", "test": "टेस्ट"}
P_JS = r"""
function mp(b,el,ok){var s=document.getElementById('mps');if(el)el.disabled=true;s.hidden=true;fetch('%DO%',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json()}).then(function(j){if(j.ok){location.reload();return}if(el)el.disabled=false;s.hidden=false;s.textContent=j.error||'नहीं हुआ';s.scrollIntoView()}).catch(function(){if(el)el.disabled=false;s.hidden=false;s.textContent='नेट नहीं है, फिर से कीजिए'})}
function mpr(el){var k=[].map.call(document.querySelectorAll('.mk:checked'),function(x){return x.value});mp({a:'here',keys:k},el)}
function mpn(el,s,b){var i=el.closest('.cd').querySelector('.mn');mp({a:'num',sid:s,bk:b,v:i.value},el)}
""".replace("%DO%", PAGE + "/do")
GN = "min-height:50px;border:0;border-radius:10px;background:#1B5E38;color:#fff;font:inherit;font-size:16px;font-weight:800;width:100%"
WH = "min-height:46px;border:1px solid #7F918B;border-radius:10px;background:#fff;color:#101C19;font:inherit;font-size:15px;font-weight:700;width:100%"


def _what(d):
    s = V.slip(d)
    n = d["name"] or "—"
    return "<b>%s</b> <span class='mu'>%s</span>" % (esc(n), esc("Lab No. %s" % (d["lab_no"] or "—") if not s or n == "Slip %s" % s else "स्लिप %s" % s))


def page():
    u = LS.user()
    if not W.may_rec(u):
        return W.closed("NK मैसेज")
    c = J.con()
    try:
        V.ensure(c)
        if on():
            scan(c, True)
        now, h = J.now(), ""
        if not on():
            h += "<div class='cd'>मैसेज अभी चालू नहीं हैं।</div>"
        m = V.silent_for(c, now)
        if on() and V.open_now(now) and m is not None and m >= V.SILENT:
            h += "<div class='err'>NK का मोबाइल %d मिनट से बंद है। चार्ज और इंटरनेट देखें।</div>" % m
        ds = V.not_said(c, now)
        if ds:
            h += "<section><h2 class='rd'>छप गईं। रिसेप्शन पर आ गईं? · %d</h2><div class='cd' style='gap:4px'>%s<button type='button' style='%s;margin-top:6px' onclick='mpr(this)'>हाँ, ✓ वाली आ गईं</button><div class='sm2 mu'>हाँ कहते ही मरीज़ को “रिपोर्ट तैयार” जाएगा।</div></div></section>" % (
                len(ds), "".join("<label class='row' style='min-height:44px;font-size:16px'><input type='checkbox' class='mk' checked value='%s' style='width:24px;height:24px;flex:none'> <span>%s</span></label>" % (esc("%s~%s" % (d["sid"] or "", d["bkey"] or "")), _what(d)) for d in ds), GN)
        ms = missing(c)
        if ms:
            h += "<section><h2 class='am'>मोबाइल बाकी · %d</h2>%s</section>" % (len(ms), "".join(
                "<div class='cd' style='margin-bottom:8px'><div>%s</div><div class='row' style='gap:8px'><input class='in mn' inputmode='numeric' maxlength='14' autocomplete='off' aria-label='मोबाइल या क्लिनिक ID' placeholder='मोबाइल या क्लिनिक ID' style='flex:1;min-width:0;font-size:17px'><button type='button' style='%s;width:auto;padding:0 16px' onclick=\"mpn(this,%s,'%s')\">Save</button></div>"
                "<button type='button' style='%s' onclick=\"mp({a:'none',sid:%s,bk:'%s'},this)\">नंबर नहीं दिया</button></div>" % (_what(d), GN, d["sid"] or 0, esc(d["bkey"] or ""), WH, d["sid"] or 0, esc(d["bkey"] or "")) for d in ms))
        us = [r for r in unsure(c) if r[1] in ("got", "ready")]
        if us:
            h += "<section><h2 class='rd'>पक्का नहीं कि गया · %d</h2><div class='sm2 mu'>NK के मोबाइल का WhatsApp खोलकर देखें।</div>%s</section>" % (len(us), "".join(
                "<div class='cd' style='margin-bottom:8px'><div><b>•••• %s</b> %s <span class='mu'>स्लिप %s, %s</span></div><div style='display:grid;grid-template-columns:1fr 1fr;gap:8px'><button type='button' style='%s' onclick=\"mp({a:'went',id:%d},this)\">चला गया</button><button type='button' style='%s' onclick=\"mp({a:'again',id:%d},this)\">नहीं गया, फिर भेजें</button></div></div>"
                % (esc(r[3]), K_HI[r[1]], esc(r[2] or "—"), LK.t12(r[4]), GN, r[0], WH, r[0]) for r in us))
        rs = c.execute("SELECT kind, slip, last4, state, IFNULL(sent_at, IFNULL(out_at, at)) FROM lab_msgq WHERE kind IN ('got','ready') AND at>=? AND state<>'skip' ORDER BY id DESC", (J.today(),)).fetchall()
        st = {"sent": ("गया ✓", "#1B5E38"), "out": ("जा रहा है", "#6B4200"), "wait": ("बाकी", "#6B4200")}
        h += "<section><h2>आज के मैसेज · %d</h2><div class='cd' style='gap:0'>%s</div></section>" % (len(rs), "".join(
            "<div class='row' style='border-top:1px solid #C5D2CD;padding:9px 0'><span class='f1'><b>•••• %s</b> %s <span class='mu'>स्लिप %s</span></span><b style='color:%s'>%s %s</b></div>" % (esc(r[2]), K_HI[r[0]], esc(r[1] or "—"), st[r[3]][1], LK.t12(r[4]), st[r[3]][0]) for r in rs) or "अभी कोई नहीं।")
        return W.shell("मरीज़ को मैसेज — NK Pathology", LS.header("मरीज़ को मैसेज", back=W.R) + "<div class='bd'><div class='err' id='mps' role='alert' hidden></div>%s</div><script>%s</script>" % (h, P_JS))
    finally:
        c.close()


def do():
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    bad = lambda t, code=400: (jsonify(ok=False, error=t), code)           # noqa: E731
    if not isinstance(j, dict):
        return bad("JSON only", 415)
    if not W.may_rec(u):
        return bad("ये आपके लिए नहीं", 403)
    a = str(j.get("a") or "")
    if a == "who":
        r = clinic_row(j.get("v"))
        return jsonify(ok=True, name=r[0], last4=r[1][-4:]) if r and r[1] else bad("इस क्लिनिक ID का मोबाइल नहीं मिला", 200)
    c = J.con()
    try:
        V.ensure(c)
        if a == "here":
            open_ = dict(("%s~%s" % (d["sid"] or "", d["bkey"] or ""), d) for d in V.not_said(c, J.now()))
            ks = [k for k in (j.get("keys") if isinstance(j.get("keys"), list) else []) if k in open_]
            if not ks:
                return bad("कोई रिपोर्ट नहीं चुनी")
            for k in ks:
                J.lab_tap(c, u, "rec_received", open_[k]["sid"], open_[k]["bkey"])
            scan(c, True)
            return jsonify(ok=True, n=len(ks))
        if a in ("num", "none"):
            sid, bk = J.as_int(j.get("sid")) or None, str(j.get("bk") or "") or None
            d = next((x for x in missing(c) if x["sid"] == sid and x["bkey"] == bk), None)
            if d is None:
                return bad("पेज फिर से खोलें", 409)
            m, src, cid = read_box(j.get("v"), a == "none")
            keep(c, sid, bk, m, src, cid, 0, u)
            scan(c, True)
            return jsonify(ok=True)
        if a in ("went", "again"):
            n = c.execute("UPDATE lab_msgq SET state=?, sent_at=?, at=CASE WHEN ?='wait' THEN ? ELSE at END, out_at=CASE WHEN ?='wait' THEN NULL ELSE out_at END, who=? WHERE id=? AND state='out' AND out_at<?",
                          (("sent", J.stamp(), "", "", "") if a == "went" else ("wait", None, "wait", J.stamp(), "wait")) + (u, J.as_int(j.get("id")) or 0, J.stamp(J.now() - dt.timedelta(minutes=UNSURE_MIN)))).rowcount
            c.commit()
            return jsonify(ok=True) if n else bad("पेज फिर से खोलें", 409)
        return bad("?")
    except ValueError as ex:
        return bad(str(ex) or "नहीं हुआ")
    finally:
        c.close()


# ------------------------------------------------------------------------------------------------------------ his page and Dr Bhawna's
O_JS = r"""
function op(b,el,ok){var s=document.getElementById('ops');if(el)el.disabled=true;fetch('%DO%',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json()}).then(function(j){if(el)el.disabled=false;s.hidden=false;s.textContent=j.ok?(j.said||'Saved.'):(j.error||'Not saved.');s.style.color=j.ok?'#1B5E38':'#9E2318';if(j.ok&&ok){ok(j)}s.scrollIntoView({block:'nearest'})}).catch(function(){if(el)el.disabled=false;s.hidden=false;s.style.color='#9E2318';s.textContent='Not saved: no connection.'})}
function osw(el,k){op({a:'sw',k:k,v:el.checked?1:0},null,k==='on'?function(){setTimeout(function(){location.reload()},700)}:null)}
""".replace("%DO%", OWN + "/do")
CD = "background:#fff;border:1px solid #A9BAB3;border-radius:12px;padding:13px 14px;display:flex;flex-direction:column;gap:6px;margin-bottom:12px"


def _sw(k, t, d, checked, own):
    return ("<label style='display:flex;align-items:center;gap:12px;min-height:44px;border-top:1px solid #C5D2CD;padding:9px 0'><span style='flex:1'><b style='font-size:16px'>%s</b><span style='display:block;font-size:14px'>%s</span></span>"
            "<input type='checkbox'%s%s onchange=\"osw(this,'%s')\" style='width:26px;height:26px;accent-color:#1B5E38'></label>" % (esc(t), esc(d), " checked" if checked else "", "" if own else " disabled", k))


def own_page():
    u = LS.user()
    if not W.may_desk(u):
        return B.page("NK mobile", B.head("NK mobile"), B.none("This page is not for this login."), 403)
    own = LS.is_owner(u)
    c = J.con()
    try:
        V.ensure(c)
        t = J.today()
        n = dict(c.execute("SELECT state, COUNT(*) FROM lab_msgq WHERE kind<>'test' AND at>=? GROUP BY state", (t,)).fetchall())
        now, seen, bat = J.now(), V.kv(c, "seen"), V.kv(c, "battery")
        m = V.silent_for(c, now)
        mon = (now.date() - dt.timedelta(days=now.weekday())).isoformat()
        who, none = V.taken(c, mon, t)
        a, z = sum(v[0] for v in who.values()) + none, sum(v[1] for v in who.values())
        h = "<div id='ops' role='status' hidden style='font-weight:700;margin-bottom:10px'></div>"
        h += "<div style='%s'>%s</div>" % (CD, _sw("on", "Messages on", "Nothing goes to anyone while this is off", on(), own))
        h += "<div style='%s;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));text-align:center'>%s</div>" % (CD, "".join(
            "<div><b style='font-size:27px;display:block'>%s</b><span style='font-size:13px'>%s</span></div>" % (v, w) for v, w in ((n.get("sent", 0), "sent today"), (n.get("wait", 0), "waiting"), (len(unsure(c)), "not confirmed"))))
        if not LS.setting(K_TOK, ""):
            p = "The lab mobile is not set up yet."
        elif not seen:
            p = "The lab mobile has its key but has not asked for a message yet."
        else:
            p = "The mobile last asked %s%s.%s" % (LK.when(seen), ", battery %s%%" % esc(bat) if bat else "", " It has been silent for %d minutes." % m if m is not None and m >= V.SILENT and V.open_now(now) else "")
        h += "<div style='%s'>%s</div>" % (CD, p)
        h += "<div style='%s'><b style='color:#0B5F5F'>What goes by itself</b>%s<a href='%s' style='min-height:44px;display:flex;align-items:center;font-weight:700;color:#0B5F5F'>The line by test, and the package shown</a></div>" % (
            CD, "".join(_sw(k, w, d, kind_on(k), own) for k, w, d in KINDS), LINES)
        h += "<div style='%s'><b style='color:#0B5F5F'>Who took the mobile, this week</b><div>%s</div></div>" % (CD, "%d of %d patients%s%s" % (
            z, a, esc("".join(". " * bool(who)) + ", ".join("%s %d of %d" % (LS.who_name(k), v[1], v[0]) for k, v in sorted(who.items()))), ". Never entered at reception: %d" % none if none else "") if a else "No patient yet this week.")
        for f in list(CARDS.values()):
            try:
                h += f(own)
            except Exception as ex:                                        # noqa: BLE001 -- the page stands without it
                print("lab_msg: card %s" % type(ex).__name__, file=sys.stderr)
        if own:
            me = ten(LS.setting(K_ME, ""))
            h += ("<div style='%s'><b style='color:#0B5F5F'>Your WhatsApp number</b><div style='font-size:14px'>For your patients' short results, and the test.%s</div><div style='display:flex;gap:8px'><input id='me' class='bi' inputmode='tel' maxlength='14' autocomplete='off' aria-label='Your WhatsApp number' placeholder='10-digit mobile' style='flex:1;min-width:0'>"
                  "<button type='button' class='kbt go' onclick=\"op({a:'me',v:document.getElementById('me').value},this,function(){location.reload()})\">Save</button></div>%s</div>" % (
                      CD, " Now: •••• %s" % me[-4:] if me else "", "<button type='button' class='kbt' onclick=\"op({a:'test'},this)\">Send me a test message</button>" if me and LS.setting(K_TOK, "") else ""))
            h += ("<div style='%s'><b style='color:#0B5F5F'>A new lab mobile</b><div style='font-size:14px'>Only when the phone is changed: the one set up now stops. A code for 15 minutes, used once.</div><button type='button' class='kbt' onclick=\"op({a:'code'},this,function(j){document.getElementById('cd6').textContent=j.code;document.getElementById('cdw').hidden=false})\">Give me the code</button>"
                  "<div id='cdw' hidden><b id='cd6' style='font-size:32px;letter-spacing:6px'></b><div style='font-size:14px'>On the lab mobile, open followup.dr-manoj.in%s/setup and type it.</div></div></div>" % (CD, API))
        h += "<div style='font-size:14px'>One at a time, 8:30 am to 8:30 pm, each once. No name, Lab No., result or money in a patient's message. DTH's and the centres' patients get none.</div><script>%s</script>" % O_JS
        r = B.page("NK mobile", B.head("NK mobile"), h)
        r.headers["Cache-Control"] = "no-store"
        return r
    finally:
        c.close()


def lines_page():
    u = LS.user()
    if not W.may_desk(u):
        return B.page("Line by test", B.head("Line by test", back=OWN), B.none("This page is not for this login."), 403)
    own, c = LS.is_owner(u), J.con()
    try:
        LM, M = SD._master(c)
        ps = SD.packs(M)
        h = "<div id='ops' role='status' hidden style='font-weight:700;margin-bottom:10px'></div><div style='margin-bottom:10px'>One of these goes with Report ready, the first that fits. The number of tests, MRP and price come from your package list.</div>"
        for g in GROUPS:
            p = shown(g, M)
            h += "<div style='%s'><b style='color:#0B5F5F;font-size:16px'>%s</b><div lang='hi' style='white-space:pre-line;font-size:15px;line-height:1.5'>%s</div>" % (CD, esc(g[1]), re.sub(r"\*([^*\n]+)\*", r"<b>\1</b>", esc(line(g, LM, M))))
            if not p:
                h += "<div style='color:#9E2318;font-weight:700'>This package is not in your list now, so no price goes.</div>"
            if own:
                h += ("<label style='font-size:14px;font-weight:700'>Package<select class='bi' style='width:100%%' onchange=\"op({a:'pkg',k:'%s',v:this.value},null,function(){location.reload()})\">%s</select></label><label style='font-size:14px;font-weight:700'>First line<input class='bi' lang='hi' maxlength='120' style='width:100%%' value='%s' onchange=\"op({a:'line',k:'%s',v:this.value},null,function(){location.reload()})\"></label>"
                      % (g[0], ("" if p else "<option value=''>Choose</option>") + "".join("<option value='%s'%s>%s, %s</option>" % (esc(x["name"]), " selected" if x is p else "", esc(x["name"]), esc(J.inr(x["price"]))) for x in ps), esc(words(g)), g[0]))
            h += "</div>"
        h += "<div style='background:#FFEFCB;color:#6B4200;border-radius:12px;padding:11px 14px;font-weight:600'>Pregnancy, HIV, hepatitis, FNAC, PAP and biopsy: always the last line, so a family member who sees the phone learns nothing.</div><script>%s</script>" % O_JS
        return B.page("Line by test", B.head("Line by test", back=OWN), h)
    finally:
        c.close()


def own_do():
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    bad = lambda t, code=400: (jsonify(ok=False, error=t), code)           # noqa: E731
    if not isinstance(j, dict):
        return bad("JSON only", 415)
    if not LS.is_owner(u):
        return bad("Only Dr Manoj can change this.", 403)
    a, k, c = str(j.get("a") or ""), str(j.get("k") or ""), J.con()
    try:
        V.ensure(c)
        if a == "sw" and k in ("on",) + tuple(x[0] for x in KINDS):
            v = "1" if j.get("v") in (1, "1", True) else "0"
            if k == "on" and v == "1" and not on():
                LT.keep(c, V.SINCE, J.stamp(), u)                          # only what happens from now on: nothing of the days before
            LT.keep(c, "lab.msg.%s" % k, v, u)
            return jsonify(ok=True, said="On." if v == "1" else "Off.")
        if a == "me":
            n = ten(j.get("v"))
            if not n or n == SD.phone():
                return bad("Please write your own 10-digit mobile number.")
            put(K_ME, n)
            return jsonify(ok=True)
        if a == "test":
            n = ten(LS.setting(K_ME, ""))
            if not n:
                return bad("Please save your number first.")
            c.execute("INSERT INTO lab_msgq (key, kind, mobile, last4, text, state, at, who) VALUES (?,'test',?,?,?,'wait',?,?)", ("test|" + secrets.token_hex(6), n, n[-4:], m_got(J.today()), J.stamp(), u))
            c.commit()
            return jsonify(ok=True, said="The test is waiting. It reaches you within two minutes.")
        if a == "code":
            return jsonify(ok=True, code=new_code(), said="The code is ready.")
        g = next((x for x in GROUPS if x[0] == k), None)
        if a == "pkg" and g:
            _LM, M = SD._master(c)
            if not any(p["name"] == j.get("v") for p in SD.packs(M)):
                return bad("Please choose a package.")
            LT.keep(c, "lab.msg.pkg." + k, j["v"], u)
            return jsonify(ok=True)
        if a == "line" and g:
            v = re.sub(r"\s+", " ", "%s" % (j.get("v") or "")).strip()
            if len(v) > 120 or re.search(r"[*_~<>]", v):
                return bad("Plain words only, up to 120 letters.")
            LT.keep(c, "lab.msg.line." + k, v, u)
            return jsonify(ok=True)
        return bad("Unknown.")
    except ValueError as ex:
        return bad(str(ex))
    finally:
        c.close()


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py, after lab_pay and lab_disc."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    import lab_owner as O                                                  # noqa: PLC0415
    if not any(x[1] == OWN for x in O.TOOLS):
        O.TOOLS = O.TOOLS + (("NK mobile", OWN, ""),)
    bp.add_url_rule(API + "/next", "s1554_next", api_next)
    bp.add_url_rule(API + "/done", "s1554_done", api_done, methods=["POST"])
    bp.add_url_rule(API + "/setup", "s1554_setup", api_setup, methods=["GET", "POST"])
    bp.add_url_rule(PAGE, "s1554_page", page)
    bp.add_url_rule(PAGE + "/do", "s1554_do", do, methods=["POST"])
    bp.add_url_rule(OWN, "s1554_own", own_page)
    bp.add_url_rule(LINES, "s1554_lines", lines_page)
    bp.add_url_rule(OWN + "/do", "s1554_own_do", own_do, methods=["POST"])
    bp.after_request(after)
    bp.record(_wrap)
    return bp
