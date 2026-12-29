#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_ipdseq.py -- S1710_LAB_IPD_SERIES (NK Pathology, session 810, 29-Dec-2026). NK PATHOLOGY'S FILE.

HIS WORDS (29-Dec 11:58): "Flagging of incorrect sequencing of IPD numbers in subsequent patient entries. Like I noticed 6,000 series was going
on and one patient was entered in 4,000 series without any flags or checks or warnings." His rule of 10-Dec (S668): IPD numbers run
incrementally -- an out-of-sequence number is monitored and flagged as a wrong entry.

FOUND (S810): an Ayushman sample, IPD 4372, logged at DTH on 27-Dec while the series ran at about 6,300-6,400. The check at entry
(lab_journey.ipd_warning) stood silent because a number 'seen before' was never warned about -- with no date and no financial year, and
IPD numbers restart every 1 April, so last year's 4372 counted as known. Its line was amber, a second Save took it, and nothing was kept
afterwards. Numbers typed straight into Labmate were never judged at all.

THE RULE (one place, here):
  the series   the top of this financial year's DTH indoor IPD numbers of the last 30 days -- reception's and DTH's entries and Labmate's
               bills -- the highest number with another within 150 below it (one wrong high number does not move it).
  out of it    a number more than AHEAD (150, about six days of admissions) above the top, or more than BEHIND (400, about two weeks of admissions) below it that this
               financial year has not seen in the 45 days before (a patient still admitted is seen: his earlier samples carry it).
S1711 (the same day): a listed 'ahead' number is judged again against today's series; once the series has reached it, it leaves the
               list (a jump in the hospital's numbering, as on 18-21 Dec). At entry the first number of a jump still warns.
AT ENTRY       reception's form and DTH's app (lab_journey.ipd_warning, re-bound here): the same amber line as before, now with the
               series beside it; Save again keeps it, as before.
AFTERWARDS     every such number of the last 7 days stays on a list until it is corrected (in reception's entry or in Labmate -- the
               line goes by itself) or someone says it is right (reception, the lab, Dr Bhawna, him): on the lab's page and reception's
               page (Hindi), on his NK page (English). Reception's entries and Labmate's bills alike; a bill joined to an entry is one line.
  lab.db's new table lab_ipdseq_ok keeps who said 'right', and when. Nothing else is written. Labmate is never written.
  POST /finance/lab/ipdseq/do {a: 'ok', k}      Off: touch /root/labdata/_off/IPDSEQ_OFF (the list and the new line go; the old line comes back)."""
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_journey as J                                                    # noqa: E402

KIT = "S1710_LAB_IPD_SERIES" + " / S1711_LAB_IPD_SERIES_JUMP"
DO = "/finance/lab/ipdseq/do"
LAB, REC, ME = "/finance/lab/pending", "/finance/lab/r", "/finance/lab/me"
AHEAD, BEHIND, SEEN_DAYS, SERIES_DAYS, LIST_DAYS, CLUSTER = 150, 400, 45, 30, 7, 150
INDOOR_CO = ("AYUSH", "TPA", "CASHLESS", "DTH IPD")
OFF = os.path.join(os.path.dirname(J.LAB_DB), "_off", "IPDSEQ_OFF")
SCHEMA = "CREATE TABLE IF NOT EXISTS lab_ipdseq_ok (key TEXT PRIMARY KEY, ipd TEXT, day TEXT, who TEXT, at TEXT)"
_OLD = {"warn": None}
ERR = {"last": None}


def off():
    return os.path.exists(OFF)


def fy_of(iso):
    y, m = int(iso[:4]), int(iso[5:7])
    a = y if m >= 4 else y - 1
    return "%d-%02d" % (a, (a + 1) % 100)


def fy_start(iso):
    return "%s-04-01" % fy_of(iso)[:4]


def _d(iso, k):
    return (dt.date.fromisoformat(iso[:10]) + dt.timedelta(days=k)).isoformat()


def indoor_co(co):
    co = ("%s" % (co or "")).upper()
    return any(x in co for x in INDOOR_CO) and "OPD" not in co


# ------------------------------------------------------------------------------------------------------------ the numbers
def numbers(c, a, b):
    """[(day, ipd int, where, key)] of DTH indoor IPD numbers with a <= day <= b: reception's / DTH's entries and Labmate's bills."""
    out = []
    if J.has(c, "lab_sample"):
        for sid, day, ipd in c.execute("SELECT id, day, ipd_no FROM lab_sample WHERE ipd_no IS NOT NULL AND cancelled_at IS NULL AND kind IN (%s)"
                                       " AND day>=? AND day<=?" % ",".join("?" * len(J.DTH_INDOOR)), tuple(J.DTH_INDOOR) + (a, b)):
            n = J.as_int(ipd)
            if n:
                out.append((day, n, "entry", "s%s" % sid))
    if J.has(c, "bills") and "ipd_no" in J.cols(c, "bills"):
        for src, ref, bd, ipd, co, srl in c.execute("SELECT source, refno, substr(bill_date,1,10), ipd_no, company, srlno FROM bills WHERE ipd_no IS NOT NULL"
                                                     " AND COALESCE(cancelled,0)=0 AND substr(bill_date,1,10)>=? AND substr(bill_date,1,10)<=?", (a, b)):
            n = J.as_int(ipd)
            if n and n < 100000 and indoor_co(co) and not J.is_bulk(srl):
                out.append((bd, n, "labmate", "b%s" % J.bkey(src, ref)))
    return out


def top_of(c, day):
    """The top of this financial year's series in the 30 days to `day`: the highest number with another within CLUSTER below it (S1711:
    one, not two -- the lab sees only a few of the hospital's admissions a day; a lone wrong high number still has no neighbour)."""
    a = max(_d(day, -SERIES_DAYS), fy_start(day))
    xs = sorted(set(n for _d0, n, _w, _k in numbers(c, a, day)))
    for v in reversed(xs):
        if any(v - CLUSTER <= y < v for y in xs):                          # S1711: one other within 150 (the lab sees a few admissions a day)
            return v
    return xs[-1] if xs else None


def seen_before(c, n, day, key=None):
    """This financial year has the number on an earlier day of the SEEN_DAYS before `day` (the same day never vouches: an entry and its
    own Labmate bill carry the same wrong number), other than `key` itself."""
    a = max(_d(day, -SEEN_DAYS), fy_start(day))
    return any(m == n and k != key for d0, m, _w, k in numbers(c, a, _d(day, -1)) if d0 < day)


def judge(c, ipd, day, key=None, now_top=None):
    """None, or (top, 'ahead' | 'behind') for an IPD number written on `day`. S1711: with `now_top` (the series today), a number that was
    ahead on its day but which the series has since reached is not ahead -- the hospital's numbering jumped 4442 -> 5041 -> 6007 in
    18-21 Dec, and the first 6000s were judged against the 4000 run."""
    n = J.as_int(ipd)
    if not n or n >= 100000:
        return None
    top = top_of(c, day)
    if not top:
        return None
    if n > top + AHEAD:
        if now_top and n <= now_top + AHEAD:
            return None
        return (top, "ahead")
    if n < top - BEHIND and not seen_before(c, n, day, key):
        return (top, "behind")
    return None


# ------------------------------------------------------------------------------------------------------------ at entry
def ipd_warning(c, ipd):
    """lab_journey.ipd_warning, re-bound: the amber line reception and DTH see before a second Save."""
    if off():
        return _OLD["warn"](c, ipd) if _OLD["warn"] else None
    try:
        j = judge(c, ipd, J.today())
    except Exception as ex:                                                # noqa: BLE001 -- the old line then
        ERR["last"] = repr(ex)[:200]
        return _OLD["warn"](c, ipd) if _OLD["warn"] else None
    if not j:
        return None
    return "IPD %s लिखा — अभी IPD %d के आसपास चल रहे हैं। अस्पताल की स्लिप से मिलाएँ · सही है तो Save दोबारा" % (J.as_int(ipd), j[0])


# ------------------------------------------------------------------------------------------------------------ afterwards
def ensure(c):
    c.execute(SCHEMA)


def said_ok(c):
    if not J.has(c, "lab_ipdseq_ok"):
        return {}
    return dict((k, (w, a)) for k, w, a in c.execute("SELECT key, who, at FROM lab_ipdseq_ok"))


def items(c, today=None):
    """[{key, day, ipd, top, why, where, lab_no, sid, bkey}] open: the last LIST_DAYS days, oldest first, one line per patient entry."""
    t = today or J.today()
    a = max(_d(t, -(LIST_DAYS - 1)), str(J.setting_fin("lab.journey.since", "") or "0000")[:10])
    match = {}
    if J.has(c, "lab_match"):
        for bk, sid in c.execute("SELECT bkey, sample_id FROM lab_match WHERE bkey IS NOT NULL AND sample_id IS NOT NULL"):
            match["s%s" % sid] = "b%s" % bk
    ok, out, done = said_ok(c), [], set()
    now_top = top_of(c, t)                                                 # S1711: an 'ahead' number the series has since reached is not listed
    for day, n, where, key in sorted(numbers(c, a, t)):
        k = "%s|%d" % (match.get(key, key), n)
        if k in done or k in ok:
            continue
        j = judge(c, n, day, key, now_top)
        if not j:
            continue
        done.add(k)
        x = {"key": k, "day": day, "ipd": n, "top": j[0], "why": j[1], "where": where, "sid": None, "bkey": None, "lab_no": None}
        if key.startswith("s"):
            x["sid"] = int(key[1:])
            r = c.execute("SELECT lab_no FROM lab_sample WHERE id=?", (x["sid"],)).fetchone()
            x["lab_no"] = r[0] if r else None
            x["bkey"] = match.get(key, "b")[1:] or None
        else:
            x["bkey"] = key[1:]
            src, ref = x["bkey"].split("|", 1)
            r = c.execute("SELECT srlno FROM bills WHERE source=? AND refno=?", (src, ref)).fetchone()
            x["lab_no"] = J.norm_num(r[0]) if r else None
        out.append(x)
    return out


def esc(v):
    import lab_staff as LS                                                 # noqa: PLC0415
    return LS.esc(v)


JS = ("<script>function ipq(k,el){if(!el.getAttribute('data-a')){el.setAttribute('data-a','1');el.setAttribute('data-l',el.textContent);"
      "el.textContent=el.getAttribute('data-sure');setTimeout(function(){if(el.getAttribute('data-a')){el.removeAttribute('data-a');el.textContent=el.getAttribute('data-l');}},5000);return;}"
      "el.disabled=true;fetch('" + DO + "',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({a:'ok',k:k})})"
      ".then(function(r){return r.json()}).then(function(j){if(j.ok){var c=el.closest('.ipq');if(c)c.remove();}else{el.disabled=false;"
      "var e=el.parentNode.querySelector('.ipe');if(e){e.hidden=false;e.textContent=j.error||'';}}}).catch(function(){el.disabled=false;});}</script>")
BTN = "min-height:44px;border:0;border-radius:10px;background:#0B5F5F;color:#fff;font:inherit;font-size:15px;font-weight:700;padding:0 14px;cursor:pointer"


def section(c, english):
    xs = items(c)
    if not xs:
        return ""
    W = {True: ("IPD number out of the series · %d", "Lab No. %s", "%s written · the series is at about %d", "Reception's entry", "Labmate", "Ahead of the series",
                "Far behind the series, not seen since 1 April", "Check the hospital slip. Corrected in reception's entry or in Labmate, this goes by itself.", "It is right", "Tap again: it is right"),
         False: ("IPD नंबर क्रम से बाहर · %d", "Lab No. %s", "IPD %s लिखा · अभी लगभग %d चल रहे हैं", "रिसेप्शन / DTH की एंट्री", "Labmate", "क्रम से आगे",
                 "क्रम से बहुत पीछे, इस साल पहले नहीं दिखा", "अस्पताल की स्लिप से मिलाएँ। एंट्री या Labmate में ठीक होते ही यह अपने आप हट जाएगा।", "सही है", "फिर दबाएँ: सही है")}[english]
    h = "<h2 style='margin:6px 2px 6px;font-size:15px;font-weight:800;color:#9E2318'>%s</h2>" % (W[0] % len(xs))
    for x in xs:
        h += ("<div class='ipq' style='background:#fff;border:1px solid #A9BAB3;border-left:5px solid #9E2318;border-radius:12px;padding:10px 12px;margin-bottom:8px;color:#101C19'>"
              "<div style='display:flex;gap:8px;align-items:baseline'><b style='flex:1;font-size:16px'>%s</b><span style='font-size:13px;font-weight:700'>%s · %s</span></div>"
              "<div style='font-size:14px;font-weight:700;color:#2C3A36'>%s · %s</div><div style='font-size:13px;color:#2C3A36;margin:4px 0'>%s</div>"
              "<div style='display:flex;justify-content:flex-end'><button type='button' style='%s' data-sure='%s' onclick=\"ipq('%s',this)\">%s</button></div>"
              "<div class='ipe' hidden style='color:#9E2318;font-size:13px;font-weight:700'></div></div>") % (
            esc(W[2] % (x["ipd"], x["top"]) if english else W[2] % (x["ipd"], x["top"])), esc(W[1] % (x["lab_no"] or "—")), esc(J.dm(x["day"])),
            esc(W[3] if x["where"] == "entry" else W[4]), esc(W[5] if x["why"] == "ahead" else W[6]), esc(W[7]), BTN, esc(W[9]), esc(x["key"]), esc(W[8]))
    return "<section id='ipdseq'>%s</section>%s" % (h, JS)


def do():
    from flask import jsonify, request                                     # noqa: PLC0415
    import lab_journey_web as W                                            # noqa: PLC0415
    import lab_staff as LS                                                 # noqa: PLC0415
    u = LS.user()
    j = request.get_json(silent=True) if request.is_json else None
    if not isinstance(j, dict) or j.get("a") != "ok":
        return jsonify(ok=False, error="Unknown."), 400
    if not (W.may_rec(u) or W.may_lab(u) or W.may_desk(u)):
        return jsonify(ok=False, error="This is not for this login."), 403
    c = J.con()
    try:
        x = next((y for y in items(c) if y["key"] == j.get("k")), None)
        if not x:
            return jsonify(ok=False, error="Already settled. Please open the page again."), 400
        ensure(c)
        c.execute("INSERT OR REPLACE INTO lab_ipdseq_ok (key, ipd, day, who, at) VALUES (?,?,?,?,?)", (x["key"], str(x["ipd"]), x["day"], u, J.stamp()))
        J.add_event(c, "ipd_series_ok", u, x["sid"], x["bkey"], value=str(x["ipd"]), detail=json.dumps({"top": x["top"], "why": x["why"]}))
        c.commit()
        return jsonify(ok=True)
    finally:
        c.close()


def after(resp):
    from flask import request                                              # noqa: PLC0415
    try:
        p = request.path
        if off() or p not in (LAB, REC, ME) or request.method != "GET" or resp.status_code != 200 or (resp.mimetype or "") != "text/html" or \
                (p == LAB and request.args.get("tab")) or (p == REC and (request.args.get("din") or request.args.get("k"))):
            return resp
        import lab_journey_web as W                                        # noqa: PLC0415
        import lab_staff as LS                                             # noqa: PLC0415
        u = LS.user()
        if p == ME:
            if not LS.is_owner(u):
                return resp
            mark = "<main>"
        else:
            if not (W.may_rec(u) if p == REC else W.may_lab(u)):
                return resp
            mark = "<div class='bd'>"
        t = resp.get_data(as_text=True)
        if mark not in t:
            return resp
        c = J.con()
        try:
            h = section(c, p == ME)
        finally:
            c.close()
        if h:
            resp.set_data(t.replace(mark, mark + h, 1))
    except Exception as ex:                                                # noqa: BLE001 -- the page as it was
        ERR["last"] = repr(ex)[:200]
    return resp


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py: the warning re-bound, the list on three pages, its one save."""
    import lab_staff as LS                                                 # noqa: PLC0415
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    if _OLD["warn"] is None:
        _OLD["warn"] = J.ipd_warning
    J.ipd_warning = ipd_warning
    bp.add_url_rule(DO, "s1710_ipdseq_do", do, methods=["POST"])
    bp.after_request(after)
    return bp
