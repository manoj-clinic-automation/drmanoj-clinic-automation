#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_bhawna.py -- S1322_LAB_BHAWNA_FEED (NK Pathology, session 701, 14-Dec-2026). His word 09:39: 'read the parent's
message about Dr Bhawna's home and build your part' (the parent S697, owner FINAL 09:28, mock-up M2RCeCApPEmLUaUe96GUxZ).
NK's part of her new portal home -- the parent draws the home and reads THIS:

  GET  /finance/lab/api/bhawna_home   read-only JSON for her home's lab tile: today's counts, critical values not yet
                                      marked called, the URGENT and PENDING-TODAY lists (name, full lab no, tests, ref
                                      doctor, DTH flag, promised-by, the step it is at), waiting for her signature, at
                                      Agilus (count, oldest in days), PS sheets in hand (Lab, DTH), yesterday's lab cash
                                      against Labmate's receipts.
  POST /finance/lab/api/bhawna_called {bkey, rid}  -- 'Called': records who and when (lab_crit_call).
  GET  /finance/lab/report?k=<bkey>   the report check page: the readings staff saved, out of range in red, the five
                                      steps, entered by whom and when, Looks right / Ask to correct.
  POST /finance/lab/report/api        {a: ok|fix|fixed, k, note} -- 'Ask to correct' goes back to the lab: a card on
                                      the lab page (and the morning list) for the staff login who entered it, until one
                                      of them taps Corrected.
  The fixed green 'Portal home' bar at the top of every lab page SHE opens (the desk logins only).

Who: the owner always; the desk logins (lab.desk.logins, default bhawna) while lab.journey.on = 1. Everyone else 403.
Mounted by lab_door.py (one appended block) on its own blueprint at import time, as lab_collect is; finance_app.py and
Labmate's tables are never written. Its own tables only: lab_crit_call, lab_rep_check (lab.db).
CRITICAL VALUES: conservative panic limits by test name (Hb, platelets, WBC, K, Na, glucose, creatinine, calcium, INR),
unit-aware where Labmate's units differ; a finance setting lab.critical.rules (JSON [[name regex, low, high], ...])
replaces them -- Dr Bhawna's own limits when she gives them.

S1330_LAB_CRIT_UNITS (NK, session 702, 14-Dec-2026): read live 13:3x -- three FALSE criticals on her tile: a TLC in
'/cu mm' missed the per-cumm rule (the space) and was judged as x10^3; Serum Ionic Calcium 4.35 mg/dL judged by
total calcium's 6.5. The unit rules now read 'cu mm' / 'cmm'; ionised calcium has its own limits (3.2-6.2 mg/dL,
0.8-1.55 mmol/L). The setting lab.critical.rules still replaces all of them.

S1329_LAB_BHAWNA_SHAPE (NK, session 702, 14-Dec-2026; F-2162; his 'ok' 12:52 and his word 12:45):
  * /finance/lab/api/bhawna_home answers in the parent's exact shape (messages/parent_S697_bhawna_home_nkpath_2) --
    critical[{id,test,value,name,lab_no,doctor}] + called_url (POST {id}); ROW {name, lab_no (full), tests (text),
    doctor, dth, due, late_min, step, url}; pending at most 2 + pending_more; to_sign_url; agilus{n,oldest_days,url};
    money{total_p,matches,url}. The S1322 keys stay beside them (lab_no_short, tests_list, ref_doctor, promised_by,
    report_url, count, yesterday ...).
  * CARRIED: a sample of an earlier day (lab.carry.days, default 3) not yet printed, handed over or sent out stays in
    her urgent / pending list -- 'due' then says when it came in ('yday 21:40', '12-12 21:40'), late_min 0, carried
    true; counts.carried. His word 12:45: late-evening and night samples must be on the morning screens.
  * LONG TESTS (his word 13:00): a test whose own time is more than a day (culture ...) or has no fixed time
    (FNAC, Pap smear, biopsy / histopathology, cytology -- setting lab.variable.tat, a name regex) is carried for up
    to lab.carry.days (default 30) days: 'due' says 'due 16-12' while in its time, 'variable · day 4' for the
    variable ones, the came-in time once over due; long: true; counts.long. Ordinary tests are carried 3 days
    (lab.carry.short). Sent out (Agilus / SRL) stays in agilus{n, oldest_days} as before.
  * The S1322 'Portal home' bar is gone -- the parent's S1321 draws it on every /finance/lab page for her."""
import datetime as dt
import json
import re

from flask import Response, jsonify, request

import lab_journey as J
import lab_journey_web as W
import lab_staff as LS

KIT = "S1330_LAB_CRIT_UNITS"             # was S1329_LAB_BHAWNA_SHAPE, S1322_LAB_BHAWNA_FEED
API_HOME = "/finance/lab/api/bhawna_home"
API_CALLED = "/finance/lab/api/bhawna_called"
REPORT = "/finance/lab/report"
REPORT_API = "/finance/lab/report/api"
AGILUS_DAYS = 30
CARRY_DAYS = 30                                  # finance setting lab.carry.days: how far back a LONG test is carried
CARRY_SHORT = 3                                  # lab.carry.short: how far back an ordinary (same-day) test is carried
VARIABLE_TAT = r"FNAC|FINE NEEDLE|\bPAP\b|PAP SMEAR|BIOPSY|HISTOPATH|\bHPE\b|CYTOLOGY"   # lab.variable.tat
SCHEMA = (
    "CREATE TABLE IF NOT EXISTS lab_crit_call (bkey TEXT NOT NULL, rid TEXT NOT NULL, value TEXT, called_by TEXT,"
    " called_at TEXT, PRIMARY KEY (bkey, rid))",
    "CREATE TABLE IF NOT EXISTS lab_rep_check (id INTEGER PRIMARY KEY AUTOINCREMENT, bkey TEXT NOT NULL, kind TEXT NOT"
    " NULL, note TEXT, who TEXT, at TEXT, for_login TEXT, done_by TEXT, done_at TEXT)",
)
# (name regex, unit regex or None, low, high) -- the first rule whose name AND unit match decides; None = no limit
CRIT_DEFAULT = (
    (r"HAEMOGLOBIN|HEMOGLOBIN|^HB\b|\bHB\b", None, 7.0, 20.0),
    (r"PLATELET", r"LAKH", 0.2, None),
    (r"PLATELET", r"CU\s*MM|CMM|/MM|/UL|/µL", 20000.0, None),
    (r"PLATELET", None, 20.0, None),                                  # x10^3 /µL
    (r"TOTAL LEU|\bTLC\b|\bWBC\b|LEUCOCYTE COUNT|LEUKOCYTE COUNT", r"CU\s*MM|CMM|/MM|/UL|/µL", 2000.0, 30000.0),
    (r"TOTAL LEU|\bTLC\b|\bWBC\b|LEUCOCYTE COUNT|LEUKOCYTE COUNT", None, 2.0, 30.0),
    (r"POTASSIUM|\bK\+?\b", None, 2.8, 6.2),
    (r"SODIUM|\bNA\+?\b", None, 120.0, 160.0),
    (r"GLUCOSE|SUGAR", None, 50.0, 400.0),
    (r"CREATININE", None, None, 7.0),
    (r"IONI[SZC]", r"MMOL", 0.8, 1.55),                                # S1330: ionised calcium first --
    (r"IONI[SZC]", r"MG", 3.2, 6.2),                                  # never judged by total calcium's limits
    (r"CALCIUM", r"MG", 6.5, 13.0),
    (r"\bINR\b", None, None, 5.0),
)


# ---------------------------------------------------------------------------------------------------------- helpers
def _ensure(c):
    for s in SCHEMA:
        c.execute(s)
    c.commit()


def may(u):
    return bool(u) and (LS.is_owner(u) or (W.on() and u in W.desk_logins()))


def _num(v):
    m = re.match(r"^\s*[<>]?\s*(-?\d+(?:\.\d+)?)\s*$", ("%s" % (v,)) if v is not None else "")
    return float(m.group(1)) if m else None


def crit_rules():
    v = LS.setting("lab.critical.rules", "") or ""
    if v.strip():
        try:
            j = json.loads(v)
            return tuple((r[0], r[1] if len(r) > 3 else None, r[-2], r[-1]) for r in j)
        except (ValueError, TypeError, IndexError):
            pass
    return CRIT_DEFAULT


def is_critical(name, unit, value):
    """'low' / 'high' when the value passes a panic limit for this test, else None."""
    x = _num(value)
    if x is None:
        return None
    nm, un = ("%s" % (name or "")).upper(), ("%s" % (unit or "")).upper()
    for rx, urx, lo, hi in crit_rules():
        if re.search(rx, nm) and (urx is None or re.search(urx, un)):
            if lo is not None and x < float(lo):
                return "low"
            if hi is not None and x > float(hi):
                return "high"
            return None
    return None


def out_of_range(value, nfrom, nto):
    x, a, b = _num(value), _num(nfrom), _num(nto)
    if x is None:
        return None
    if a is not None and x < a:
        return "low"
    if b is not None and x > b:
        return "high"
    return None


def results(c, source, refno):
    """[(rid, code, name, value, unit, nfrom, nto, reported, login)] of one bill, as Labmate holds them."""
    if not J.has(c, "lm_results"):
        return []
    names, _days = J.test_master(c)
    out = []
    for rid, code, val, unit, a, b, rep, login in c.execute(
            "SELECT rid, code, value, unit, nfrom, nto, reported, login FROM lm_results WHERE source=? AND refno=?"
            " ORDER BY CAST(rid AS INTEGER), rid", (source, refno)):
        out.append((rid, code, names.get(code) or code, val, unit, a, b, rep, login))
    return out


def _filled(rs):
    return [r for r in rs if ("%s" % (r[3] or "")).strip()]


def step(c, d):
    """Where the report is now (her home's tag): Sent out / Printed / Entered · not printed / Running / Sample in."""
    if d["printed"]:
        return "Printed"
    if d["srl_sent"] or d["sent_out"]:
        return "Sent out"
    rs = results(c, d["bill"]["source"], d["bill"]["refno"]) if d["bill"] else []
    f = _filled(rs)
    if rs and len(f) == len(rs):
        return "Entered · not printed"
    if f:
        return "Running"
    if d["bill"] or d["sample"]:
        return "Sample in"
    return "Sample awaited"


def steps5(c, d):
    """The report check page's five steps, each True / False."""
    rs = results(c, d["bill"]["source"], d["bill"]["refno"]) if d["bill"] else []
    f = _filled(rs)
    return (("Registered", bool(d["bill"] or d["sample"])), ("Sample in", bool(d["sample"] or d["bill"])),
            ("Run", bool(f)), ("Entered", bool(rs) and len(f) == len(rs)), ("Printed", bool(d["printed"])))


def _dth(d):
    return (d["origin"] or "").upper().startswith(("DTH", "IPD", "AYUSHMAN", "TPA")) or \
        "DTH" in ("%s" % ((d["bill"] or {}).get("company") or "")).upper()


def _refby(c, d):
    b = d["bill"]
    if not b:
        return ""
    r = c.execute("SELECT refby FROM bills WHERE source=? AND refno=?", (b["source"], b["refno"])).fetchone()
    return (r[0] or "").strip() if r else ""


def _int_setting(k, dflt, hi):
    try:
        return max(0, min(hi, int(LS.setting(k, "") or dflt)))
    except (TypeError, ValueError):
        return dflt


def carry_days():
    return _int_setting("lab.carry.days", CARRY_DAYS, 60)


def carry_short():
    return min(carry_days(), _int_setting("lab.carry.short", CARRY_SHORT, 60))


def is_variable(d):
    rx = LS.setting("lab.variable.tat", "") or VARIABLE_TAT
    try:
        return any(re.search(rx, "%s" % t[1], re.I) for t in d["tests"])
    except re.error:
        return any(re.search(VARIABLE_TAT, "%s" % t[1], re.I) for t in d["tests"])


def is_long(d):
    return is_variable(d) or (d["hours"] or 0) > 24


def _since(d, today):
    """When a carried sample came in, in her words: 'yday 21:40' or '12-12 21:40'."""
    t = d["received"]
    if not t:
        return "since %s" % J.dm(d["day"]) if d["day"] else "earlier"
    y = (dt.date.fromisoformat(today) - dt.timedelta(days=1)).isoformat()
    return "%s %s" % ("yday" if t.date().isoformat() == y else J.dm(t.date().isoformat()), J.hm(t))


def _row(c, d, today=None):
    b = d["bill"] or {}
    full = b.get("refno") or d["lab_no"] or ""
    tl = [t[1] for t in d["tests"]]
    doc = _refby(c, d)
    url = ("%s?k=%s" % (REPORT, d["bkey"])) if d["bkey"] else W.DESK
    carried = bool(today) and (d["day"] or today) < today
    lng = is_long(d)
    var = is_variable(d)
    due = J.hm(d["due"]) if d["due"] else ""
    over = bool(d["late_min"])
    if var:
        n = (dt.date.fromisoformat(today or J.today()) - dt.date.fromisoformat((d["day"] or today or J.today())[:10])).days + 1
        due = "variable · day %d" % n
    elif carried and lng and not over and d["due"]:
        due = "due %s" % J.dm(d["due"].date().isoformat())
    elif carried:
        due = _since(d, today)
    return {"bkey": d["bkey"], "sid": d["sid"], "name": d["name"] or "", "lab_no": full, "lab_no_short": d["lab_no"] or "",
            "lab_no_full": b.get("refno") or "", "tests": ", ".join(tl), "tests_list": tl, "doctor": doc,
            "ref_doctor": doc, "dth": _dth(d), "urgent": bool(d["urgent"]), "due": due,
            "promised_by": J.hm(d["due"]) if d["due"] else "", "late_min": 0 if (carried or var) else (d["late_min"] or 0), "long": lng, "variable": var,
            "overdue": over and not var,
            "late_min_real": d["late_min"] or 0, "carried": carried, "since": _since(d, today) if carried else "",
            "step": step(c, d), "url": url, "report_url": ("%s?k=%s" % (REPORT, d["bkey"])) if d["bkey"] else None}


def criticals(c, its):
    out = []
    called = {}
    if J.has(c, "lab_crit_call"):
        called = {(k, r): (by, at) for k, r, by, at in c.execute("SELECT bkey, rid, called_by, called_at FROM lab_crit_call")}
    for d in its:
        b = d["bill"]
        if not b:
            continue
        for rid, code, nm, val, unit, a, bb, rep, login in results(c, b["source"], b["refno"]):
            k = is_critical(nm, unit, val)
            if not k:
                continue
            cb = called.get((d["bkey"], str(rid)))
            if cb:
                continue
            out.append({"id": "%s#%s" % (d["bkey"], rid), "doctor": _refby(c, d), "bkey": d["bkey"], "rid": str(rid), "test": nm, "value": val, "unit": unit or "",
                        "range": "%s–%s" % (a or "", bb or ""), "which": k, "name": d["name"] or "",
                        "lab_no": b.get("refno") or d["lab_no"] or "", "lab_no_short": d["lab_no"] or "",
                        "lab_no_full": b.get("refno") or "", "ref_doctor": _refby(c, d),
                        "report_url": "%s?k=%s" % (REPORT, d["bkey"])})
    return out


def agilus(c):
    if not J.has(c, "lab_event"):
        return {"count": 0, "n": 0, "oldest_days": None, "url": W.DESK}
    since = (dt.date.fromisoformat(J.today()) - dt.timedelta(days=AGILUS_DAYS)).isoformat()
    n, oldest = 0, None
    seen = set()
    for sid, bk, at in c.execute("SELECT sample_id, bkey, MIN(at) FROM lab_event WHERE kind='srl_sent' AND at>=? GROUP BY"
                                 " sample_id, bkey", (since,)):
        key = bk or ("sid:%s" % sid)
        if key in seen:
            continue
        seen.add(key)
        if bk and "|" in bk:
            src, ref = bk.split("|", 1)
            if J.print_info(c, src, ref)[1]:
                continue
        n += 1
        days = (dt.date.fromisoformat(J.today()) - dt.date.fromisoformat(at[:10])).days
        oldest = days if oldest is None else max(oldest, days)
    return {"count": n, "n": n, "oldest_days": oldest, "url": W.DESK}


def yesterday_cash(c):
    """Labmate's receipts on the lab PC's bills of yesterday against the cash + UPI the staff recorded for them."""
    y = (dt.date.fromisoformat(J.today()) - dt.timedelta(days=1)).isoformat()
    lm = 0.0
    for (r,) in c.execute("SELECT COALESCE(SUM(receipt),0) FROM bills WHERE source=? AND bill_date LIKE ? AND"
                          " COALESCE(cancelled,0)=0", (J.MACHINE, y + "%")):
        lm = float(r or 0)
    st = 0.0
    n_st = 0
    if J.has(c, "lab_sample"):
        for cash, upi in c.execute("SELECT cash, upi FROM lab_sample WHERE day=? AND machine=? AND cancelled_at IS NULL", (y, J.MACHINE)):
            st += float(cash or 0) + float(upi or 0)
            n_st += 1
    if J.has(c, "lab_collect"):
        cols = J.cols(c, "lab_collect")
        if "cash" in cols and "upi" in cols:
            for cash, upi in c.execute("SELECT cash, upi FROM lab_collect WHERE day=? AND cancelled_at IS NULL AND"
                                       " sample_id IS NULL", (y,)):
                if cash or upi:
                    st += float(cash or 0) + float(upi or 0)
                    n_st += 1
    return {"day": y, "labmate_total": round(lm, 2), "staff_total": round(st, 2),
            "matches": (abs(lm - st) < 1.0) if n_st else None}


def _open(d):
    return not d["printed"] and not d["over"] and not (d["srl_sent"] or d["sent_out"])


def _matched_ro(c, day):
    """The journey's own last match of each sample of an earlier day, READ ONLY (lab_match; the 2-minute matcher keeps
    it) -- so this JSON never re-matches or logs anything for past days."""
    by = {}
    for bl in J.day_bills(c, day).values():
        for b in bl:
            by[b["key"]] = b
    out = {}
    if not J.has(c, "lab_match"):
        return out
    for s in J.samples(c, day=day):
        r = c.execute("SELECT state, color, finding, bkey FROM lab_match WHERE sample_id=?", (s["id"],)).fetchone()
        if r:
            out[s["id"]] = (r[0], r[1], r[2], by.get(r[3]))
    return out


def carried_items(c, t):
    """Samples of the last lab.carry.days days before today that are still not printed, handed over or sent out."""
    out = []
    short = carry_short()
    for k in range(carry_days(), 0, -1):
        day = (dt.date.fromisoformat(t) - dt.timedelta(days=k)).isoformat()
        out += [d for d in J.items(c, day, _matched_ro(c, day)) if (d["sid"] or d["bill"]) and _open(d) and
                (k <= short or is_long(d))]
    return out


def home_data(c):
    t = J.today()
    its = [d for d in J.items(c, t) if d["sid"] or d["bill"]]
    old = carried_items(c, t)
    pend = old + [d for d in its if _open(d)]
    urg = [d for d in pend if d["urgent"]]
    rest = [d for d in pend if not d["urgent"]]
    far = dt.datetime.max.replace(tzinfo=J.IST)
    def key(d):
        old_ = (d["day"] or t) < t
        waiting = is_variable(d) or (is_long(d) and not d["late_min"])
        grp = 2 if waiting else (0 if old_ else 1)
        return (grp, 0 if d["late_min"] else 1, (d["received"] or far) if old_ else (d["due"] or far))
    urg.sort(key=key)
    rest.sort(key=key)
    sign = [d for d in its if d["lab_ok"] and not d["signed"] and not d["over"]]
    ps = {}
    if J.has(c, "lab_ps"):
        ps = {p: J.ps_state(c, p)["in_hand"] for p in J.PS_PLACES}
    y = yesterday_cash(c)
    tot = y["staff_total"] if y["matches"] is not None else y["labmate_total"]
    return {"ok": True, "kit": KIT, "asof": J.now().strftime("%Y-%m-%d %H:%M"), "day": t,
            "counts": {"samples": len(its), "reported": len([d for d in its if d["printed"]]), "pending": len(pend),
                       "urgent": len(urg), "carried": len(old),
                       "long": len([d for d in pend if is_long(d)])},
            "critical": criticals(c, its + old), "called_url": API_CALLED, "urgent": [_row(c, d, t) for d in urg],
            "pending": [_row(c, d, t) for d in rest[:2]], "pending_more": max(0, len(rest) - 2),
            "pending_all": [_row(c, d, t) for d in rest],
            "to_sign": len(sign), "to_sign_url": W.DESK, "agilus": agilus(c), "ps": ps, "yesterday": y,
            "money": {"total_p": int(round(tot * 100)), "matches": y["matches"], "url": W.DESK},
            "desk_url": W.DESK, "report_url": REPORT + "?k="}


# ------------------------------------------------------------------------------------------------------------ routes
def _deny():
    return jsonify(ok=False, status="REFUSED", message="not for this login"), 403


def api_home():
    u = LS.user()
    if not may(u):
        return _deny()
    c = J.con()
    try:
        _ensure(c)
        r = jsonify(home_data(c))
        r.headers["Cache-Control"] = "no-store"
        return r
    except Exception as ex:                                                # noqa: BLE001
        return jsonify(ok=False, status="ERROR", message=str(ex)[:160]), 500
    finally:
        c.close()


def api_called():
    u = LS.user()
    if not may(u):
        return _deny()
    j = request.get_json(silent=True) or {}
    bk, rid = str(j.get("bkey") or ""), str(j.get("rid") or "")
    if not bk and "#" in str(j.get("id") or ""):                      # S1329: the parent's tile posts {id: 'bkey#rid'}
        bk, rid = str(j["id"]).rsplit("#", 1)
    if not bk or not rid or "|" not in bk:
        return jsonify(ok=False, status="REFUSED", message="bkey and rid needed"), 400
    c = J.con()
    try:
        _ensure(c)
        src, ref = bk.split("|", 1)
        r = c.execute("SELECT value FROM lm_results WHERE source=? AND refno=? AND rid=?", (src, ref, rid)).fetchone() \
            if J.has(c, "lm_results") else None
        if not r:
            return jsonify(ok=False, status="REFUSED", message="no such reading"), 404
        c.execute("INSERT OR IGNORE INTO lab_crit_call (bkey, rid, value, called_by, called_at) VALUES (?,?,?,?,?)",
                  (bk, rid, r[0], u, J.stamp()))
        J.add_event(c, "crit_called", u, None, bk, rid, r[0])
        c.commit()
        row = c.execute("SELECT called_by, called_at FROM lab_crit_call WHERE bkey=? AND rid=?", (bk, rid)).fetchone()
        return jsonify(ok=True, status="CALLED", called_by=row[0], called_at=row[1])
    finally:
        c.close()


CSS = (".rb{background:#fff;border:1px solid #D9DFDB;border-radius:12px;overflow:hidden;margin:8px 0}"
       ".rr{display:grid;grid-template-columns:1.6fr 1fr 1.2fr;padding:8px 12px;font-size:14px;border-top:1px solid #EEF0EF}"
       ".rr.h{font-size:11px;font-weight:700;color:#5B6661;background:#F4F6F5;text-transform:uppercase;border-top:0}"
       ".rr.bad{background:#FBECEA}.rr.bad b{color:#B23A2E}.st5{display:flex;gap:4px;font-size:11px;font-weight:700;"
       "text-align:center;margin:8px 0}.st5 div{flex:1;border-radius:4px;padding:4px 0}.st5 .y{background:#0E6E5C;"
       "color:#fff}.st5 .n{background:#fff;color:#5B6661;border:1px dashed #9AA49F}.two{display:grid;"
       "grid-template-columns:1fr 1fr;gap:8px}.two button{min-height:48px;border-radius:10px;font-size:15px;"
       "font-weight:800}.ok{background:#0E6E5C;color:#fff;border:0}.fx{background:#fff;color:#B23A2E;"
       "border:2px solid #B23A2E}.mu{color:#5B6661;font-size:12px}")
RJS = r"""
function rpost(b,el){if(el){el.disabled=true;el.textContent='Saving…'}
fetch('%s',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(r=>r.json())
.then(j=>{if(j.ok){location.reload()}else{alert(j.message||'Not saved');if(el){el.disabled=false;el.textContent='Try again'}}})
.catch(()=>{if(el){el.disabled=false;el.textContent='Not saved — try again'}})}
function askfix(k,el){var n=document.getElementById('fixnote');rpost({a:'fix',k:k,note:n?n.value:''},el)}
""" % REPORT_API


def _find_item(c, bk):
    src, ref = bk.split("|", 1)
    r = c.execute("SELECT substr(bill_date,1,10) FROM bills WHERE source=? AND refno=?", (src, ref)).fetchone()
    if not r:
        return None
    for d in J.items(c, r[0]):
        if d["bkey"] == bk:
            return d
    return None


def report_page():
    u = LS.user()
    if not may(u):
        return W.closed("Report check")
    bk = request.args.get("k") or ""
    if "|" not in bk:
        return W.closed("Report check")
    c = J.con()
    try:
        _ensure(c)
        d = _find_item(c, bk)
        if not d or not d["bill"]:
            return W.shell("Report check", LS.header("Report check") + "<div class='bd'><div class='cd'>This report is "
                           "not in the lab's data (yet).</div></div>", lang="en")
        b = d["bill"]
        rs = results(c, b["source"], b["refno"])
        rows = []
        for rid, code, nm, val, unit, a, bb, rep, login in rs:
            o = out_of_range(val, a, bb)
            cr = is_critical(nm, unit, val)
            arrow = {"low": " ↓", "high": " ↑"}.get(cr or o, "")
            rows.append("<div class='rr%s'><span>%s%s</span><b>%s%s</b><span class='mu'>%s%s</span></div>" % (
                " bad" if (o or cr) else "", W.esc(nm), " · <b>CRITICAL</b>" if cr else "",
                W.esc(val if ("%s" % (val or "")).strip() else "—"), arrow,
                W.esc("%s–%s" % (a or "", bb or "") if (a or bb) else ""), (" " + W.esc(unit)) if unit else ""))
        logins = [r[8] for r in rs if r[8]]
        who = max(set(logins), key=logins.count) if logins else (d["entry_login"] or "")
        last = max([r[7] for r in rs if r[7]] or [""])
        st = "".join("<div class='%s'>%s</div>" % ("y" if v else "n", k) for k, v in steps5(c, d))
        chk = c.execute("SELECT kind, note, who, at, done_by, done_at FROM lab_rep_check WHERE bkey=? ORDER BY id DESC"
                        " LIMIT 1", (bk,)).fetchone()
        last_chk = ""
        if chk:
            last_chk = "<div class='mu'>%s · %s %s%s</div>" % (
                "Looks right" if chk[0] == "ok" else "Asked to correct%s" % (": " + W.esc(chk[1]) if chk[1] else ""),
                W.esc(chk[2] or ""), (chk[3] or "")[11:16],
                (" · corrected by %s %s" % (W.esc(chk[4]), (chk[5] or "")[11:16])) if chk[4] else "")
        info = "%s%s · %s%s" % (W.esc(_refby(c, d) or "—"), " · DTH" if _dth(d) else "", "Urgent · " if d["urgent"] else "",
                               "promised %s" % J.hm(d["due"]) if d["due"] else "")
        body = ("<div class='cd'><div class='ln'><b>%s</b> <span class='mu'>Lab No. %s · #%s</span></div><div class='mu'>"
                "%s</div></div><div class='st5'>%s</div><div class='rb'><div class='rr h'><span>Test</span><span>Result"
                "</span><span>Normal</span></div>%s</div><div class='mu'>Entered by %s%s · %s</div>%s"
                "<textarea id='fixnote' class='in' placeholder='What to correct (optional)' style='width:100%%;"
                "margin:8px 0;min-height:44px'></textarea><div class='two'><button class='ok' onclick=\"rpost({a:'ok',"
                "k:'%s'},this)\">Looks right</button><button class='fx' onclick=\"askfix('%s',this)\">Ask to correct"
                "</button></div>" % (
                    W.esc(d["name"] or "—"), W.esc(d["lab_no"]), W.esc(b["refno"]), info, st,
                    "".join(rows) or "<div class='rr'><span>No readings saved yet</span><b></b><span></span></div>",
                    W.esc(who or "—"), (" · %s" % last[11:16]) if last else "",
                    "printed %s" % J.hm(d["first_print"]) if d["printed"] else "not printed yet", last_chk,
                    W.esc(bk), W.esc(bk)))
        return W.shell("Report check — NK Pathology", "<style>%s</style>%s<div class='bd'>%s</div><script>%s</script>" % (
            CSS, LS.header("Report check", "%s · %s" % (J.dm(J.today()), W.esc(W.display(u)))), body, RJS), lang="en")
    finally:
        c.close()


def report_api():
    u = LS.user()
    j = request.get_json(silent=True) or {}
    a, bk = j.get("a"), str(j.get("k") or "")
    if a == "fixed":
        if not (LS.is_staff(u) or may(u)):
            return _deny()
    elif not may(u):
        return _deny()
    if a not in ("ok", "fix", "fixed") or "|" not in bk:
        return jsonify(ok=False, status="REFUSED", message="bad request"), 400
    c = J.con()
    try:
        _ensure(c)
        src, ref = bk.split("|", 1)
        if not c.execute("SELECT 1 FROM bills WHERE source=? AND refno=?", (src, ref)).fetchone():
            return jsonify(ok=False, status="REFUSED", message="no such report"), 404
        if a == "fixed":
            n = c.execute("UPDATE lab_rep_check SET done_by=?, done_at=? WHERE bkey=? AND kind='fix' AND done_at IS NULL",
                          (u, J.stamp(), bk)).rowcount
            J.add_event(c, "rep_fixed", u, None, bk)
            c.commit()
            return jsonify(ok=True, status="DONE", n=n)
        rs = results(c, src, ref)
        logins = [r[8] for r in rs if r[8]]
        fl = (max(set(logins), key=logins.count) if logins else "") or ""
        note = ("%s" % (j.get("note") or "")).strip()[:300]
        c.execute("INSERT INTO lab_rep_check (bkey, kind, note, who, at, for_login) VALUES (?,?,?,?,?,?)",
                  (bk, a, note, u, J.stamp(), fl.lower()))
        J.add_event(c, "rep_ok" if a == "ok" else "rep_fix", u, None, bk, None, note)
        c.commit()
        return jsonify(ok=True, status="SAVED")
    finally:
        c.close()


# --------------------------------------------------------------- the lab staff see an 'Ask to correct' until it is done
def open_fixes(c, login=None):
    if not J.has(c, "lab_rep_check"):
        return []
    q = ("SELECT r.id, r.bkey, r.note, r.who, r.at, r.for_login, b.srlno, b.name FROM lab_rep_check r LEFT JOIN bills b ON"
         " b.source || '|' || b.refno = r.bkey WHERE r.kind='fix' AND r.done_at IS NULL ORDER BY r.id")
    return [dict(zip(("id", "bkey", "note", "who", "at", "for_login", "lab_no", "name"), x)) for x in c.execute(q)]


def _fix_cards(c, u):
    fx = open_fixes(c)
    if not fx:
        return ""
    cards = "".join(
        "<div class='cd edge'><div class='ln'><b>सुधारें · Lab No. %s · %s</b></div><div class='sm2'>%s%s · %s %s</div>"
        "<div class='row'><a class='bt2' href='%s?k=%s'>रिपोर्ट</a><button class='bt' onclick=\"fetch('%s',{method:'POST',"
        "headers:{'Content-Type':'application/json'},body:JSON.stringify({a:'fixed',k:'%s'})}).then(()=>location.reload())"
        "\">ठीक कर दिया ✓</button></div></div>" % (
            W.esc(x["lab_no"] or "—"), W.esc(x["name"] or "—"), ("“%s” · " % W.esc(x["note"])) if x["note"] else "",
            "Dr Bhawna" if (x["who"] or "") in W.desk_logins() else W.esc(x["who"] or ""), (x["at"] or "")[11:16],
            ("· %s ने भरी" % W.esc(x["for_login"])) if x["for_login"] else "", REPORT, W.esc(x["bkey"]), REPORT_API,
            W.esc(x["bkey"])) for x in fx)
    return "<section><h2 class='am'>Dr Bhawna ने सुधार माँगा · %d</h2>%s</section>" % (len(fx), cards)


def _w_lab(fn):
    """The lab page and the morning list: Dr Bhawna's 'Ask to correct' cards on top, for the lab staff."""
    def w(*a, **k):
        r = fn(*a, **k)
        try:
            u = LS.user()
            if r.status_code == 200 and u and LS.is_staff(u) and W.on():
                c = J.con()
                try:
                    add = _fix_cards(c, u)
                finally:
                    c.close()
                if add:
                    h = r.get_data(as_text=True)
                    i = h.find("<div class='bd'>")
                    if i >= 0:
                        i += len("<div class='bd'>")
                        r.set_data(h[:i] + add + h[i:])
        except Exception:                                                  # noqa: BLE001
            pass
        return r
    w.__name__ = getattr(fn, "__name__", "w")
    return w


def _wrap(state):
    vf = state.app.view_functions
    for ep, fn in list(vf.items()):
        if ep.rsplit(".", 1)[-1] in ("s1283_pending", "s1198_subah") and not getattr(fn, "_s1322", False):
            vf[ep] = _w_lab(fn)
            vf[ep]._s1322 = True


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py at import time, after lab_journey_web and lab_collect have put their routes on bp."""
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    bp.add_url_rule(API_HOME, "s1322_home", api_home)
    bp.add_url_rule(API_CALLED, "s1322_called", api_called, methods=["POST"])
    bp.add_url_rule(REPORT, "s1322_report", report_page)
    bp.add_url_rule(REPORT_API, "s1322_report_api", report_api, methods=["POST"])
    bp.record(_wrap)
    return bp


# =====================================================================================================================
# S1334_LAB_BALANCE_LEDGER (NK Pathology, session 705, 14-Dec-2026) -- his FINAL 14:23: her tile carries one line of the
# balance ledger: home_data gains "balance": {total_p, n, old_n, old_total_p, taken_late_n, oldest_days, url}
# (lab_journey.bal_line). Any fault: the key is simply absent; everything else as before.
# =====================================================================================================================
_home_data_s1330 = home_data


def home_data(c):
    d = _home_data_s1330(c)
    try:
        d["balance"] = J.bal_line(c)
    except Exception:                                                      # noqa: BLE001
        pass
    return d


# =====================================================================================================================
# S1338_LAB_STAFF_FEED (NK Pathology, session 705, 14-Dec-2026) -- NK's part of Sukhveer's and Ranjit's homes (his FINAL
# 12:49, canvas M2RCeCApPEmLUaUe96GUxZ rev 10; the parent's shell S1332 reads these, message parent_S704_labstaff_nkpath):
#   GET  /finance/lab/api/staff_home   the lab staff (lab.staff.logins) and the owner (?as=<login> to preview): counts
#        {samples, reported, pending, urgent, carried}, carried[] (ROW.since = when it came in), urgent[], pending[] (2) +
#        pending_more, desk_url, subah{n, url}, offtime{rows[{ipd, at, tests, say, tone}]} -- Sukhveer's DTH off time box.
#   POST /finance/lab/api/offtime {ipd}  Sukhveer saves an off-time DTH sample (lab_event 'offtime'). Its line:
#        amber  saved -- open the DTH laptop and Labmate now
#        blue   the bill is on the server (dth/lab.db, read only) -- the report is being made
#        green  printed on the server -- now close Labmate and the laptop
#        red    the laptop stopped sending (heartbeat > 15 min) before the final report reached the server
#   Dr Bhawna's OK / Change / Retest on its values, and the phone alerts, come with the push kit (the parent's door
#   ring_common.push_user from a venv cron). DTH data is only READ from /root/labdata/dth/lab.db; nothing written there.
# =====================================================================================================================
import os as _os                                                          # noqa: E402
import sqlite3 as _sq                                                     # noqa: E402
import time as _time                                                      # noqa: E402

KIT_S1338 = "S1338_LAB_STAFF_FEED"
API_STAFF = "/finance/lab/api/staff_home"
API_OFFTIME = "/finance/lab/api/offtime"
OFF_BEAT_STALE = 15 * 60
OFF_DAYS = 2


def _dth_db():
    return _os.environ.get("LAB_DTH_DB", _os.path.join(J.LAB_HOME, "dth", "lab.db"))


def _dth_beat_age():
    p = _os.environ.get("LAB_BEAT_DTH", _os.path.join(J.LAB_HOME, "lab_heartbeat_dth.json"))
    try:
        with open(p, "r", encoding="utf-8") as fh:
            ts = int(json.load(fh).get("received_ts") or 0)
        return _time.time() - ts if ts else None
    except Exception:                                                      # noqa: BLE001
        return None


def _dth_find(ipd, since_day):
    """The DTH laptop's bill for this IPD from the day it was saved: (found, printed, tests text)."""
    p = _dth_db()
    if not _os.path.isfile(p):
        return False, False, ""
    try:
        d = _sq.connect("file:%s?mode=ro" % p, uri=True, timeout=10)
    except Exception:                                                      # noqa: BLE001
        return False, False, ""
    try:
        cols = [r[1] for r in d.execute("PRAGMA table_info(bills)")]
        if "ipd_no" not in cols:
            return False, False, ""
        rows = d.execute("SELECT source, refno, oth_refno, ipd_no FROM bills WHERE cancelled=0 AND bill_date>=? "
                         "ORDER BY bill_date DESC", (since_day,)).fetchall()
        hit = [r for r in rows if J.norm_num(r[3]) == ipd or J.ipd_of(r[2]) == ipd]
        if not hit:
            return False, False, ""
        src, ref = hit[0][0], hit[0][1]
        pr = False
        if d.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='lm_report'").fetchone():
            r = d.execute("SELECT printed, first_print FROM lm_report WHERE source=? AND refno=?", (src, ref)).fetchone()
            pr = bool(r and (r[1] or str(r[0] or "").strip().upper() in ("Y", "YES", "1", "TRUE")))
        return True, pr, ""
    except Exception:                                                      # noqa: BLE001
        return False, False, ""
    finally:
        d.close()


def offtime_rows(c):
    since = (dt.date.fromisoformat(J.today()) - dt.timedelta(days=OFF_DAYS)).isoformat()
    evs = c.execute("SELECT id, value, who, at FROM lab_event WHERE kind='offtime' AND at>=? ORDER BY id DESC",
                    (since,)).fetchall()
    age = _dth_beat_age()
    out, seen = [], set()
    for eid, ipd, who, at in evs:
        if ipd in seen:
            continue
        seen.add(ipd)
        found, printed, tests = _dth_find(ipd, (at or "")[:10])
        t_saved = J.parse_t(at)
        mins = J.mins(J.now(), t_saved) if t_saved else 0
        if printed:
            tone, say = "green", "Final रिपोर्ट सर्वर पर ✓ — अब Labmate और लैपटॉप बंद करें"
        elif age is not None and age > OFF_BEAT_STALE and mins > 10:
            tone, say = "red", "लैपटॉप बंद है — final रिपोर्ट अभी सर्वर पर नहीं। लैपटॉप और Labmate फिर खोलें"
        elif found:
            tone, say = "blue", "सर्वर पर पहुँचा ✓ — रिपोर्ट बन रही है, लैपटॉप खुला रखें"
        else:
            tone, say = "amber", "DTH लैब पहुँचते ही लैपटॉप और Labmate खोलें"
        out.append({"ipd": ipd, "at": (at or "")[11:16], "day": (at or "")[:10], "who": who, "tests": tests,
                    "say": say, "tone": tone})
    return out


def may_staff(u):
    return bool(u) and (LS.is_owner(u) or (W.on() and LS.is_staff(u)))


def _subah_n():
    try:
        cc = LS.con_rw()
        try:
            it = LS.items(cc)
            return sum(len(it.get(k, [])) for k in ("receipt", "ipd", "uhid", "open7", "register", "company"))
        finally:
            cc.close()
    except Exception:                                                      # noqa: BLE001
        return None


def staff_data(c, login):
    d = home_data(c)
    allp = d.get("pending_all") or []
    urg = d.get("urgent") or []
    carried = [r for r in urg + allp if r.get("carried")]
    urg_now = [r for r in urg if not r.get("carried")]
    pend = [r for r in allp if not r.get("carried")]
    off = login in ("sukhveer",) or (login or "") in [x.strip() for x in str(
        LS.setting("lab.offtime.logins", "sukhveer") or "sukhveer").split(",")]
    return {"ok": True, "kit": KIT_S1338, "asof": d.get("asof"), "day": d.get("day"), "login": login,
            "counts": {k: (d.get("counts") or {}).get(k, 0) for k in ("samples", "reported", "pending", "urgent", "carried")},
            "carried": carried, "urgent": urg_now, "pending": pend[:2], "pending_more": max(0, len(pend) - 2),
            "desk_url": W.LAB, "subah": {"n": _subah_n(), "url": "/finance/lab/subah"},
            "offtime": {"on": bool(off), "rows": offtime_rows(c) if off else []}}


def api_staff():
    u = LS.user()
    if not may_staff(u):
        return _deny()
    login = u
    if LS.is_owner(u) and request.args.get("as"):
        login = str(request.args.get("as"))[:30].lower()
    c = J.con()
    try:
        _ensure(c)
        r = jsonify(staff_data(c, login))
        r.headers["Cache-Control"] = "no-store"
        return r
    except Exception as ex:                                                # noqa: BLE001
        return jsonify(ok=False, status="ERROR", message=str(ex)[:160]), 500
    finally:
        c.close()


def api_offtime():
    u = LS.user()
    if not may_staff(u):
        return _deny()
    j = request.get_json(silent=True)
    if not isinstance(j, dict):
        return jsonify(ok=False, error="JSON only"), 415
    ipd = J.norm_num(j.get("ipd"))
    if not ipd or not re.fullmatch(r"\d{1,7}", ipd):
        return jsonify(ok=False, error="IPD नं. लिखें"), 400
    c = J.con()
    try:
        J.add_event(c, "offtime", u, None, None, value=ipd)
        c.commit()
        return jsonify(ok=True, ipd=ipd, say="Save ✓ — DTH लैब पहुँचते ही लैपटॉप और Labmate खोलें")
    finally:
        c.close()


_attach_s1334 = attach


def attach(bp, fin_db_getter=None):
    _attach_s1334(bp, fin_db_getter)
    bp.add_url_rule(API_STAFF, "s1338_staff_home", api_staff)
    bp.add_url_rule(API_OFFTIME, "s1338_offtime", api_offtime, methods=["POST"])
    return bp
