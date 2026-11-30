#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1025.py -- S1025_XRAY_TRUTH: the kit's TO files made from the FROM files, byte for byte, by exact replacements (each must
fit exactly once) and appended S1025 blocks. Reproducible: run it on the FROM files and compare with TO_PINS.md5.
usage: python3 make_s1025.py <FROM dir: records.py check_screens.py slip_log.py clinic_lists.py xray_photo_nudge.py xray_noslip.py>
                             <TO dir> [<DUTY_MAP.json v26> <DUTY_MAP.md> <dir for DUTY_MAP_v27.json, DUTY_MAP.md>
                             [<freshness_legs.json at 21dd3539 (S1013's TO)>]]"""
import json
import os
import sys



def rep(s, old, new, n=1, what=""):
    c = s.count(old)
    assert c == n, "%s: expected %d, found %d: %r" % (what, n, c, old[:90])
    return s.replace(old, new)

def records(s):
    s = rep(s, '''    try:
        out.extend(xray_items(con))                         # S373
    except Exception:                                   # noqa: BLE001
        pass
    out.sort(key=lambda i: (i["day"], i["key"]))
    return out
''', '''    try:
        out.extend(xray_items(con))                         # S373
    except Exception as ex:                             # noqa: BLE001 -- S1025 (K2 c): a fault is said in red, never an empty list
        out.append(_s1025_check_error(con, ex))
    out.sort(key=lambda i: (i["day"], i["key"]))
    return out
''', what="records.check_items")
    s = rep(s, '''        for (day, cid), how in sorted(want.items()):
            if not how:
                continue
            day2 = (dt.date.fromisoformat(day) + dt.timedelta(days=2)).isoformat()
            if _rows(con, "SELECT 1 FROM record_file WHERE kind='xray' AND state='ok' AND clinic_id=? AND day>=? AND day<=? LIMIT 1",
                     (cid, day, day2)):                       # S834: a photo within two days counts
                continue
            if _rows(con, "SELECT 1 FROM xray_filing WHERE clinic_id=? AND day>=? AND day<=? AND state IN ('planned','check') LIMIT 1",
                     (cid, day, day2)):
                continue
''', '''        xm = s1025_match(con)                                  # S1025 (K1): the one filed rule, xray_match.py
        for (day, cid), how in sorted(want.items()):
            if not how:
                continue
            if xm.state(day, cid) in ("filed", "filing", "issue"):   # S1025: a photo matched to this X-ray day (-3 .. +14, one
                continue                                       # photo one day), or a picture of his on its way / parked
''', what="records.xray_items")
    assert s.endswith("\n")
    s = rep(s, '''                    con.execute("UPDATE xray_filing SET action='file', clinic_id=?, new_name=?, state='planned', verdict=? WHERE src_id=?",
                                (cid, name, "ID %s given by %s" % (cid, a["answered_by"]), sid))
''', '''                    con.execute("UPDATE xray_filing SET action='file', clinic_id=?, new_name=?, state='planned', verdict=?, "
                                "planned_at=CASE WHEN state='planned' THEN planned_at ELSE ? END WHERE src_id=?",   # S1025: its
                                (cid, name, "ID %s given by %s" % (cid, a["answered_by"]), stamp, sid))          # plan starts now
''', what="records.id_fixed planned_at")
    return s + RECORDS_BLOCK

RECORDS_BLOCK = r'''

# ================================================================ S1025 (S580, 30-Nov-2026; D1182 K1 + K2 -- the S574 plan he passed 29-Nov
# 20:15 IST): THE X-RAY TRUTH. ONE "filed" rule for every reader -- xray_match.py beside this file: a photo filed for the patient from
# 3 days BEFORE the X-ray day to 14 days after it, nearest first, one photo for one X-ray day (a day may take several); a picture on
# its way matched the same way, one picture to one day. records.xray_items asks it (above); so do check_screens (the date strip, its
# "no slip" list, S836's pairs), slip_log's Report baaki, clinic_lists' photo links, the Parchi desk's card A and the 3 pm / 6 pm nudge.
#  * NOTHING STUCK INSIDE (K2 a): a planned filing older than 24 h is re-planned ONCE at the next filing run -- its planned_at made
#    now, its verdict marked, the picture given to the mailbox again (xray_replan keeps when). Still planned 24 h after that re-plan,
#    it is STUCK: no longer on its way (the missing X-ray day shows again) and a red item "Filing ruki hui hai" goes to the owner and
#    Shavez (the doctors' and the lab logins' Check karein, as S1023 routes its old items). Shavez answers "Dekh liya": it leaves his
#    list and his red bar; the owner's console keeps it until the picture is filed or leaves the plan. Nothing is deleted. A picture
#    given its ID from the check folder starts its plan's clock when it goes back to 'planned' (planned_at).
#  * (K2 b) a parked picture answered "not an X-ray" / "not in Docterz", or explained, is never on its way (xray_match's filter).
#  * (K2 c) when the X-ray list cannot be built, Check karein says so in red ("X-ray list nahi ban payi") and the log has one line
#    (the error's kind and place only); the date strip then reads a due unfiled X-ray as 'pending', never 'not due'.
# records.XRAY_FILED keeps its name for any importer; no reader uses its two-day window any more.
import sys as _s1025_sys                                 # noqa: E402

S1025_RED = "border:2px solid #b42318;background:#fdecea"
S1025_RED_KINDS = ("xray_stuck", "check_error")
ANS["xray_stuck"] = [("seen", "Dekh liya")]             # Shavez: off his list and his bar; the owner's console keeps it until filed
ANS["check_error"] = []
ANS_EN["seen"] = "seen"


def s1025_match(con):
    """The one X-ray match (xray_match.compute) at records' clock. Raises when it cannot be built -- the callers say so."""
    import xray_match as _xm                             # noqa: PLC0415
    return _xm.compute(con, _stamp())


def _s1025_log(what):
    try:
        print("%s S1025 records: %s" % (_stamp(), what), file=_s1025_sys.stderr, flush=True)
    except Exception:                                    # noqa: BLE001
        pass


def _s1025_where(ex):
    tb, last = getattr(ex, "__traceback__", None), None
    while tb is not None:
        last, tb = tb, tb.tb_next
    return "%s:%d" % (os.path.basename(last.tb_frame.f_code.co_filename), last.tb_lineno) if last is not None else "?"


def _s1025_check_error(con, ex, what="xray"):
    """K2 c: the red item that says a list could not be built, and one log line (the error's kind and place -- never its words,
    which may carry a patient's ID)."""
    _s1025_log("the %s list could not be built: %s at %s" % (what, type(ex).__name__, _s1025_where(ex)))
    today = _today()
    return {"key": "ce:%s:%s" % (what, today), "kind": "check_error", "clinic_id": "", "day": today, "name": "",
            "hi": "X-ray list nahi ban payi — Claude ko batayein", "en": "the X-ray list could not be built -- tell Claude",
            "why": "%s (%s)" % (type(ex).__name__, what)}


def _s1025_stuck_items(con):
    """K2 a: one red item per stuck filing (xray_match.filing_rows) -- the owner's and Shavez's only (_floor_items below)."""
    import xray_match as _xm                             # noqa: PLC0415
    _f, _i, stuck = _xm.filing_rows(con, _stamp())
    rp = _xm.replan_rows(con) if stuck else {}
    answers = _answers(con) if stuck else {}
    out = []
    for x in stuck:
        a = answers.get("xs:" + x["src_id"])
        seen = bool(a and a["answer"] == "seen" and str(a["answered_at"] or "") >= str(rp.get(x["src_id"]) or ""))   # since its re-plan
        out.append({"key": "xs:" + x["src_id"], "kind": "xray_stuck", "clinic_id": x["cid"], "day": x["day"],
                    "name": (person(con, x["cid"]) or {}).get("name", ""),
                    "hi": "Filing ruki hui hai: %s" % x["orig_name"], "en": "X-ray filing stuck (%s)" % x["orig_name"],
                    "why": "re-planned %s, still not filed%s" % (str(rp.get(x["src_id"]) or "")[:16],
                                                                 (" · %s ne dekh liya" % a["answered_by"]) if seen else ""),
                    "seen": seen})
    return out


_s1025_check_items_before = check_items


def check_items(con):                                    # noqa: F811 -- S1025: + the stuck filings
    items = _s1025_check_items_before(con)
    try:
        items = items + _s1025_stuck_items(con)
    except Exception as ex:                              # noqa: BLE001 -- said in red, never silent
        items = items + [_s1025_check_error(con, ex, "stuck")]
    items.sort(key=lambda i: (i["day"], i["key"]))
    return items


_s1025_floor_before = _floor_items


def _floor_items(con, u, items):                         # noqa: F811 -- S1025: a stuck filing is the owner's and Shavez's
    items = _s1025_floor_before(con, u, items)
    lab = doc = False
    try:
        lab = _s757 is not None and _s757._lab_ok(con, u)
        doc = lab and _s757._doctor(u)
    except Exception:                                    # noqa: BLE001
        pass
    if doc:
        return items                                     # the doctors keep it until the picture is filed or leaves the plan
    if lab:
        return [i for i in items if not (i.get("kind") == "xray_stuck" and i.get("seen"))]   # Shavez: until "Dekh liya"
    return [i for i in items if i.get("kind") != "xray_stuck"]


_s1025_old_item_html_before = _old_item_html


def _old_item_html(i):                                   # noqa: F811 -- S1025: the two new kinds drawn red
    h = _s1025_old_item_html_before(i)
    if i.get("kind") in S1025_RED_KINDS:
        h = h.replace('<form class="ck"', '<form class="ck" style="%s"' % S1025_RED, 1)
    return h


def s1025_replan(con, items):
    """K2 a: every filing planned more than STUCK_HOURS ago and not yet re-planned is re-planned ONCE: planned_at now, the verdict
    marked, xray_replan noted, and -- unless this run already gives it -- the picture handed to the mailbox again (it fetches by
    the picture's own Drive id, wherever it is). A picture whose record is already filed is left alone. Returns the new items."""
    import xray_match as _xm                             # noqa: PLC0415
    _xm.ensure_replan(con)
    con.execute("DELETE FROM xray_replan WHERE src_id NOT IN (SELECT src_id FROM xray_filing WHERE state='planned')")
    now = _now()
    stamp = now.strftime("%Y-%m-%d %H:%M:%S")
    cut = (now - dt.timedelta(hours=_xm.STUCK_HOURS)).strftime("%Y-%m-%d %H:%M:%S")
    done = set(_xm.replan_rows(con))
    filed = {str(r["source_ref"]) for r in _rows(con, "SELECT source_ref FROM record_file WHERE kind='xray' AND state='ok' "
                                                     "AND source='xray_inbox' AND source_ref<>''")}
    gone = {r["key"][3:] for r in _rows(con, "SELECT key, answer FROM record_check WHERE key LIKE 'pg:%%' OR (key LIKE 'xf:%%' AND "
                                         "answer IN (%s))" % ",".join("'%s'" % g for g in _xm.GONE_ANSWERS))}
    have = {str(i.get("id") or "") for i in items}
    room = max(0, XRAY_BATCH - len(items))
    out = []
    for r in _rows(con, "SELECT * FROM xray_filing WHERE state='planned' AND action='file' AND planned_at<>'' AND planned_at<? "
                        "ORDER BY planned_at, src_id", (cut,)):
        sid = str(r["src_id"] or "")
        if not sid or sid in done or sid in filed or sid in gone or not r["clinic_id"] or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["day"] or ""):
            continue
        give = sid not in have and bool(r["new_name"])
        if give and room <= 0:
            continue                                     # the batch is full: the next run
        mark = "" if _xm.REPLAN_MARK in (r["verdict"] or "") else _xm.REPLAN_MARK
        con.execute("UPDATE xray_filing SET planned_at=?, verdict=verdict || ? WHERE src_id=? AND state='planned'", (stamp, mark, sid))
        con.execute("INSERT OR REPLACE INTO xray_replan(src_id, replanned_at, planned_before) VALUES (?,?,?)",
                    (sid, stamp, str(r["planned_at"] or "")))
        if give:
            out.append({"id": sid, "action": "file", "name": r["new_name"], "path": _xray_path(r["day"])})
            room -= 1
        _s1025_log("re-planned one filing planned %s" % str(r["planned_at"] or "")[:16])
    con.commit()
    return out


_s1025_xray_actions_before = xray_actions


def xray_actions(con):                                   # noqa: F811 -- S1025 (K2 a): the one re-plan rides on the filing run
    items, notes = _s1025_xray_actions_before(con)
    try:
        items = items + s1025_replan(con, items)
    except Exception as ex:                              # noqa: BLE001 -- the run stands without it
        try:
            con.rollback()
        except Exception:                                # noqa: BLE001
            pass
        notes.append("S1025 re-plan skipped: %s" % type(ex).__name__)
    return items[:XRAY_BATCH], notes
'''


def check_screens(s):
    s = rep(s, '''def _no_photo(con, day, answers):
    """The X-ray patients of this day with no photo: none filed that day or the two after, not answered 'X-ray nahi hua', no picture
    of theirs on its way -- planned, or a waiting picture of those days already given his ID by a person or a rule (the filing run
    files it next; cold review R1)."""
    ph = _photos(con, day, day)
    plan = {r["clinic_id"] for r in R._rows(con, "SELECT clinic_id FROM xray_filing WHERE state='planned' AND clinic_id<>'' "
                                                 "AND day>=? AND day<=?", (day, _d(day, 2)))}
    for r in R._rows(con, "SELECT src_id FROM xray_filing WHERE state='check' AND day>=? AND day<=?", (_d(day, -1), _d(day, 2))):
        a = answers.get("xf:" + r["src_id"])
        if a and a["answer"] == "id_fixed" and a.get("note"):
            plan.add(a["note"])
    out = []
    for (d_, cid) in sorted(_xray_days(con, day, day)):
        a = answers.get("xm:%s:%s" % (d_, cid))
        if _has_photo(ph, cid, d_) or cid in plan or (a and a["answer"] == "not_done"):
            continue
        out.append(cid)
    return out
''', '''def _no_photo(con, day, answers):
    """The X-ray patients of this day with no photo: not filed, no picture of theirs on its way -- planned, or a waiting picture
    already given his ID by a person or a rule (the filing run files it next; cold review R1) -- and not answered 'X-ray nahi hua'.
    S1025 (K1): filed and on its way are xray_match's (records.s1025_match), the one rule every reader asks. When the match cannot
    be built: nobody (one log line) -- a pair is never made on a guess."""
    try:
        xm = R.s1025_match(con)
    except Exception as ex:                             # noqa: BLE001
        R._s1025_log("_no_photo without the match: %s" % type(ex).__name__)
        return []
    out = []
    for (d_, cid) in sorted(_xray_days(con, day, day)):
        a = answers.get("xm:%s:%s" % (d_, cid))
        if xm.state(d_, cid) in ("filed", "filing") or (a and a["answer"] == "not_done"):
            continue
        out.append(cid)
    return out
''', what="cs._no_photo")
    s = rep(s, '''    state, and the day's unplaced pictures. X-ray: filed (a photo that day or the two after) / filing (on its way) / issue (a picture
    of his parked) / pending (records.xray_items' open 'xray_missing') / notdue (records.XRAY_DUE not reached) / notdone (answered
    'X-ray nahi hua'). Blood: in (a lab report that day or the 7 after) / pending (records.check_items' open 'blood') / answered /
    notdue."""''', '''    state, and the day's unplaced pictures. X-ray: filed / filing (on its way) / issue (a picture of his parked) -- S1025: all three
    from xray_match (records.s1025_match), the one rule -- / pending (records.xray_items' open 'xray_missing'; and, when Check
    karein's list could not be built, every due unanswered X-ray not filed) / notdue (records.XRAY_DUE not reached) / notdone
    (answered 'X-ray nahi hua'). Blood: in (a lab report that day or the 14 after -- S1023's window, records.S1023_AFTER) / pending
    (records.check_items' open 'blood') / answered / notdue."""''', what="cs.day_strip doc")
    s = rep(s, '''    openb = {i["key"] for i in ck if i["kind"] == "blood"}
    xd, ph = _xray_days(con, d0, today), _photos(con, d0, today)
    park = {}
    for r in R._rows(con, "SELECT clinic_id, day, state FROM xray_filing WHERE state IN ('planned','check') AND clinic_id<>'' AND day>=?", (d0,)):
        park.setdefault(r["clinic_id"], []).append((r["day"], r["state"]))
''', '''    openb = {i["key"] for i in ck if i["kind"] == "blood"}
    xfail = any(i.get("kind") == "check_error" for i in ck)   # S1025 (K2 c): the X-ray list could not be built
    xd, ph = _xray_days(con, d0, today), {}
    try:
        xm = R.s1025_match(con)                          # S1025 (K1): filed / filing / issue -- the one rule
    except Exception as ex:                             # noqa: BLE001 -- the strip stands: the kept two-day test says filed,
        xm, xfail = None, True                           # every other due unanswered day 'pending'
        ph = _photos(con, d0, today)
        R._s1025_log("day_strip without the match: %s" % type(ex).__name__)
''', what="cs.day_strip head")
    s = rep(s, '''    def near(cid, day, state):
        return any(day <= d_ <= _d(day, 2) and s_ == state for d_, s_ in park.get(cid, []))

''', '', what="cs.near")
    s = rep(s, '''        if _has_photo(ph, cid, day):
            return "filed"
        if near(cid, day, "planned"):
            return "filing"
        if near(cid, day, "check"):
            return "issue"
        if key in openx:
            return "pending"
        if due and due > nows:
            return "notdue"
        if a and a["answer"] == "not_done":
            return "notdone"
        return "pending" if a else "notdue"         # 'asked' (comes back after 3 days) / a Docterz line not yet due
''', '''        st = xm.state(day, cid) if xm is not None else None
        if st in ("filed", "filing", "issue"):
            return st
        if xm is None and _has_photo(ph, cid, day):
            return "filed"                          # S1025: without the match, the kept S834 test (a photo that day or two after)
        if key in openx:
            return "pending"
        if due and due > nows:
            return "notdue"
        if a and a["answer"] == "not_done":
            return "notdone"
        if xfail and (due or _window_over(day, nows)):
            return "pending"                        # S1025 (K2 c): the list failed -- a due X-ray not filed is never 'not due'
        return "pending" if a else "notdue"         # 'asked' (comes back after 3 days) / a Docterz line not yet due
''', what="cs.xst")
    s = rep(s, '''        if any(day <= x <= _d(day, 7) for x in lr.get(cid, ())):
            return "in"''', '''        if any(day <= x <= _d(day, R.S1023_AFTER) for x in lr.get(cid, ())):   # S1025 (K4 carry): S1023's 14 days
            return "in"''', what="cs.bst")
    s = rep(s, '''    seen, out, cache = set(), [], {}
    for f in files:
        cid, day = f["clinic_id"], f["day"]
        if (cid, day) in seen or not _ok_day(day):
            continue
        seen.add((cid, day))
        if any((cid, x) in xs for x in (_d(day, -1), day, _d(day, 1))):
            continue
''', '''    seen, out, cache = set(), [], {}
    try:
        served = R.s1025_match(con).photo_day           # S1025 (K1): the photos the one rule gave to an X-ray day
    except Exception as ex:                             # noqa: BLE001 -- the day-before / day-after test alone, and a log line
        served = {}
        R._s1025_log("nox_items without the match: %s" % type(ex).__name__)
    for f in files:
        cid, day = f["clinic_id"], f["day"]
        if (cid, day) in seen or not _ok_day(day):
            continue
        if f["id"] in served:
            continue                                     # S1025: this photo serves one of his X-ray days; another photo of
        seen.add((cid, day))                             # the same patient-day that serves none still makes its card
        if any((cid, x) in xs for x in (_d(day, -1), day, _d(day, 1))):
            continue
''', what="cs.nox_items")
    return s


def slip_log(s):
    s = rep(s, '''    if not noid and (f.get("clinic_id") or "").strip() and not cid:
        return _form_err("Clinic ID mein sirf number likhein.")
''', '''    if not noid and (f.get("clinic_id") or "").strip() and not cid:
        return _form_err("Clinic ID mein sirf number likhein.")
    if series == "xp" and cid and not _s1025_id_ok(con, cid):   # S1025 (K3): an X-ray slip's ID -- digits, or a known patient's
        return _form_err(S1025_ID_MSG)
''', what="sl.save")
    s = rep(s, '''            cid = _clean_id(f.get("clinic_id") or f.get("pick"))
            if not cid:
                msg_err = "Mareez chunein ya clinic ID likhein."
            else:
                day = _today()''', '''            cid = _clean_id(f.get("clinic_id") or f.get("pick"))
            if not cid:
                msg_err = "Mareez chunein ya clinic ID likhein."
            elif not _s1025_id_ok(con, cid):             # S1025 (K3): digits, or a known patient's ID
                msg_err = S1025_ID_MSG
            else:
                day = _today()''', what="sl.blood_page")
    s = rep(s, '''            cid = _clean_id(request_cid) or typed or _clean_id(request.form.get("cid"))
            if not cid:
                return _pend_back("blood", err="Mareez chunein ya clinic ID likhein.")
''', '''            cid = _clean_id(request_cid) or typed or _clean_id(request.form.get("cid"))
            if not cid:
                return _pend_back("blood", err="Mareez chunein ya clinic ID likhein.")
            if not _s1025_id_ok(con, cid):               # S1025 (K3): digits, or a known patient's ID
                return _pend_back("blood", err=S1025_ID_MSG)
''', what="sl.noid_pick")
    s = rep(s, '''    cid = _clean_id(request.form.get("clinic_id"))
    if not cid:
        return _pend_back("blood", err="Clinic ID likhein.")
''', '''    cid = _clean_id(request.form.get("clinic_id"))
    if not cid:
        return _pend_back("blood", err="Clinic ID likhein.")
    if not _s1025_id_ok(con, cid):                       # S1025 (K3): digits, or a known patient's ID
        return _pend_back("blood", err=S1025_ID_MSG)
''', what="sl.pending_new")
    s = rep(s, '''    out = []
    nows = now.strftime("%Y-%m-%d %H:%M:%S")
    for s in con.execute("SELECT s.*, " + XRAY_DUE + " AS s834_due FROM slip s WHERE s.series='xp' AND s.state='ok' AND s.day>=? "''',
            '''    out = []
    nows = now.strftime("%Y-%m-%d %H:%M:%S")
    try:
        import xray_match as _s1025_xm                   # noqa: PLC0415 -- S1025 (K1): the one filed rule
        xm = _s1025_xm.compute(con, nows)
    except Exception as ex:                              # noqa: BLE001 -- the S834 two-day test below, and a log line
        xm = None
        _s1025_log("xray_pending without the match: %s" % type(ex).__name__)
    for s in con.execute("SELECT s.*, " + XRAY_DUE + " AS s834_due FROM slip s WHERE s.series='xp' AND s.state='ok' AND s.day>=? "''',
            what="sl.xp head")
    s = rep(s, '''        cid, day = s["clinic_id"], s["day"]
        day2 = (dt.date.fromisoformat(day) + dt.timedelta(days=2)).isoformat()
        try:
            if con.execute("SELECT 1 FROM record_file WHERE kind='xray' AND state='ok' AND clinic_id=? AND day>=? AND day<=? LIMIT 1",
                           (cid, day, day2)).fetchone():      # S834: a photo within two days counts
                continue
        except Exception:                                # noqa: BLE001 -- no records table: nothing is filed
            pass
''', '''        cid, day = s["clinic_id"], s["day"]
        day2 = (dt.date.fromisoformat(day) + dt.timedelta(days=2)).isoformat()
        xs = xm.state(day, cid) if xm is not None else None
        if xs == "filed":
            continue                                     # S1025 (K1): a photo matched to this X-ray day (-3 .. +14, one photo one day)
        try:
            if xm is None and con.execute("SELECT 1 FROM record_file WHERE kind='xray' AND state='ok' AND clinic_id=? AND day>=? "
                                          "AND day<=? LIMIT 1", (cid, day, day2)).fetchone():   # S834 (only without the match)
                continue
        except Exception:                                # noqa: BLE001 -- no records table: nothing is filed
            pass
''', what="sl.xp filed")
    s = rep(s, '''        infold = False
        try:
            infold = bool(con.execute("SELECT 1 FROM xray_filing WHERE clinic_id=? AND day>=? AND day<=? AND state IN ('planned','check') "
                                      "LIMIT 1", (cid, day, day2)).fetchone())
        except Exception:                                # noqa: BLE001
            pass
''', '''        infold = xs in ("filing", "issue")               # S1025: a picture of his on its way / parked with his ID (xray_match)
        try:
            if xm is None:
                infold = bool(con.execute("SELECT 1 FROM xray_filing WHERE clinic_id=? AND day>=? AND day<=? AND state IN "
                                          "('planned','check') LIMIT 1", (cid, day, day2)).fetchone())
        except Exception:                                # noqa: BLE001
            pass
''', what="sl.xp infold")
    assert s.endswith("\n")
    return s + SLIP_BLOCK

SLIP_BLOCK = r'''

# ================================================================ S1025 (S580, 30-Nov-2026; D1182 K1 + K3): THE X-RAY TRUTH, Report baaki's part.
# (K1) xray_pending asks xray_match.py (beside this file) whether an X-ray day is filed or on its way -- the one rule every reader
# asks; XRAY_FILED above is no longer read. (K3) A clinic ID on the X-ray slip and on the blood forms (the blood test page, the
# walk-in blood test, a no-ID lab report's pick) is DIGITS -- or exactly a patient the master knows (one such ID exists): a name
# goes in "ID nahi hai". _clean_id itself is unchanged for its other callers; the Parchi desk's S844 guard stays in front.
S1025_ID_MSG = "Clinic ID mein sirf number likhein — naam ke liye 'ID nahi hai' chunein."


def _s1025_id_ok(con, cid):
    c = str(cid or "")
    if re.fullmatch(r"\d{1,12}", c):
        return True
    return bool(c) and patient(con, c) is not None


def _s1025_log(what):
    try:
        import sys as _s1025_sys                         # noqa: PLC0415
        print("%s S1025 slip_log: %s" % (_now().strftime("%Y-%m-%d %H:%M:%S"), what), file=_s1025_sys.stderr, flush=True)
    except Exception:                                    # noqa: BLE001
        pass
'''


def clinic_lists(s):
    s = rep(s, '''        strip = CS.day_strip(con, min(days, 3000))
        due = CS._xray_days(con, d0, d1)
    except Exception:                                                  # noqa: BLE001 -- the sheet as it was
        return None
''', '''        strip = CS.day_strip(con, min(days, 3000))
        due = CS._xray_days(con, d0, d1)
        xm = CS.R.s1025_match(con)                                     # S1025 (K1): the photo the one rule gave each X-ray day
    except Exception:                                                  # noqa: BLE001 -- the sheet as it was
        return None
''', what="cl.try")
    s = rep(s, '''    want = {}
    for (day, cid), v in out.items():
        if v[0] == "filed":
            want.setdefault(cid, []).append(day)
    if want:
        hi = (_d(d1) + dt.timedelta(days=2)).isoformat()
        for f in con.execute("SELECT id, clinic_id, day FROM record_file WHERE kind='xray' AND state='ok' AND day>=? AND day<=? "
                             "ORDER BY day, id", (d0, hi)):
            for day in want.get(f["clinic_id"], ()):
                v = out[(day, f["clinic_id"])]
                if not v[1] and day <= f["day"] <= (_d(day) + dt.timedelta(days=2)).isoformat():
                    v[1] = int(f["id"])
    return out
''', '''    for (day, cid), v in out.items():
        if v[0] == "filed":
            v[1] = int(xm.photo_for(day, cid) or 0)                     # S1025: the nearest photo the match gave this day
    return out
''', what="cl.want")
    return s


def nudge(s):
    s = rep(s, '''VERSION = "S834 1"''', '''VERSION = "S1025 1"''', what="nz.version")
    s = rep(s, '''SQL_TODAY_ALL = (''', '''# S1025 (K1, the parent S580, 30-Nov-2026): FILED and ON ITS WAY are xray_match.py's (beside this file, by sys.path, read only) --
# the one rule every reader asks: a photo from 3 days before the X-ray day to 14 after, nearest first, one photo for one day. The
# SQL below picks the DUE slip days of the look-back with no 'X-ray not done'; the match takes out the filed ones and those on
# their way. Without the match (it cannot be loaded) the S834 SQL above counts, and the state file says rule "S834".
SQL_DUE = ("SELECT s.day AS day, s.clinic_id AS cid FROM slip s JOIN slip_item i ON i.slip_id = s.id AND i.kind = 'xray' "
           "WHERE s.series = 'xp' AND s.state = 'ok' AND s.clinic_id <> '' AND s.day >= ? AND s.day <= ? "
           "AND " + XRAY_DUE + " <= ? "
           "AND NOT EXISTS (SELECT 1 FROM pend_mark m WHERE m.key = 'xm:' || s.day || ':' || s.clinic_id AND m.act = 'not_done') "
           "AND NOT EXISTS (SELECT 1 FROM record_check c WHERE c.key = 'xm:' || s.day || ':' || s.clinic_id AND c.answer = 'not_done') "
           "GROUP BY s.day, s.clinic_id")
HERE = os.path.dirname(os.path.abspath(__file__))
RULE = ["S834"]


def _match(con, now):
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import xray_match                                    # noqa: PLC0415
    return xray_match.compute(con, now)


SQL_TODAY_ALL = (''', what="nz.sql")
    s = rep(s, '''    since = (dt.date.fromisoformat(today) - dt.timedelta(days=LOOKBACK_DAYS)).isoformat()
    rows = con.execute(SQL, (since, today, now)).fetchall()
''', '''    since = (dt.date.fromisoformat(today) - dt.timedelta(days=LOOKBACK_DAYS)).isoformat()
    try:
        xm = _match(con, now)                            # S1025: filed / on its way -- the one rule
        rows = [r for r in con.execute(SQL_DUE, (since, today, now)).fetchall() if xm.state(r[0], r[1]) not in ("filed", "filing")]
        RULE[0] = "S1025"
    except Exception:                                    # noqa: BLE001 -- the S834 rule, said in the state file
        rows = con.execute(SQL, (since, today, now)).fetchall()
        RULE[0] = "S834"
''', what="nz.counts")
    s = rep(s, '''          "pending_older": old, "xrays_today": total}''', '''          "pending_older": old, "xrays_today": total, "rule": RULE[0]}''', what="nz.state")
    return s


def noslip(s):
    s = rep(s, '''    fixed = _rc_keys(con, ["xf:" + r["src_id"] for r in rows])
    groups = {}
''', '''    fixed = _rc_keys(con, ["xf:" + r["src_id"] for r in rows])
    try:                                                  # S1025 (K1): the one rule -- a photo that serves one of his X-ray slip
        _path()                                           # days (xray_match: -3 .. +14 days, nearest first) is no card
        import xray_match as _s1025_xm                    # noqa: PLC0415
        xm = _s1025_xm.compute(con, today + " 23:59:59")
    except Exception as ex:                               # noqa: BLE001 -- the slip-the-day-before / that day / after test alone
        xm = None
        print("S1025 xray_noslip: card A without the match: %s" % type(ex).__name__, file=sys.stderr, flush=True)
    groups = {}
''', what="ns.head")
    s = rep(s, '''        if not re.fullmatch(r"\\d{1,12}", cid):
            continue                                      # no ID: Check karein's own work
        groups.setdefault((r["day"], cid), []).append(r)
''', '''        if not re.fullmatch(r"\\d{1,12}", cid):
            continue                                      # no ID: Check karein's own work
        if xm is not None and _s1025_served(xm, r, cid):
            continue                                      # S1025: it is the photo of one of his X-ray slips
        groups.setdefault((r["day"], cid), []).append(r)
''', what="ns.loop")
    s = rep(s, '''def _docterz(con, cid, day):''', '''def _s1025_served(xm, r, cid):
    """S1025: a filed photo the match gave to an X-ray SLIP day; a picture not filed yet whose patient has an X-ray slip day it
    could serve (-3 .. +14). A day only Docterz shows stays a card: the card is about the missing slip."""
    try:
        fid = int(r.get("file_id") or 0)
    except (TypeError, ValueError):
        fid = 0
    if fid and fid in xm.photo_day:
        return xm.src.get(xm.photo_day[fid]) == "slip"
    return xm.near(cid, str(r.get("day") or ""), ("slip",))


def _docterz(con, cid, day):''', what="ns.helper")
    s = rep(s, '''VERSION = "S1002 1"''', '''VERSION = "S1025 1"''', what="ns.version")
    return s


XP_OLD_FILED = ("AND NOT EXISTS (SELECT 1 FROM record_file f WHERE f.kind = 'xray' AND f.state = 'ok' AND f.clinic_id = s.clinic_id "
                "AND f.day >= s.day AND f.day <= date(s.day, '+2 day')) AND NOT EXISTS (SELECT 1 FROM pend_mark m")
XP_NEW_FILED = ("AND NOT (EXISTS (SELECT 1 FROM xray_day_state x WHERE x.day = s.day AND x.clinic_id = s.clinic_id AND x.state = 'filed') "
                "OR (EXISTS (SELECT 1 FROM xray_day_state x WHERE x.day = s.day AND x.clinic_id = s.clinic_id AND x.state = 'filing') "
                "AND COALESCE((SELECT MAX(x.at) FROM xray_day_state x), '') >= datetime('now','localtime','-30 minutes')) "
                "OR ((NOT EXISTS (SELECT 1 FROM xray_day_state x WHERE x.day = s.day AND x.clinic_id = s.clinic_id) "
                "OR COALESCE((SELECT MAX(x.at) FROM xray_day_state x), '') < datetime('now','localtime','-30 minutes')) "
                "AND EXISTS (SELECT 1 FROM record_file f WHERE f.kind = 'xray' AND f.state = 'ok' AND f.clinic_id = s.clinic_id "
                "AND f.day >= s.day AND f.day <= date(s.day, '+2 day')))) AND NOT EXISTS (SELECT 1 FROM pend_mark m")
BLOOD_T = "COALESCE(NULLIF(o.logged_at,''), o.day || ' 12:00:00')"
BLOOD_DUE = ("(CASE WHEN CAST(substr(%s, 12, 2) AS INTEGER) >= 17 THEN date(substr(%s, 1, 10), '+1 day') || ' 11:00:00' "
             "ELSE substr(%s, 1, 10) || ' 23:59:00' END)" % (BLOOD_T, BLOOD_T, BLOOD_T))
CB_OLD = ("WHERE o.state = 'ok' AND o.day >= '2026-09-19' AND o.day <= date('now','localtime','-2 days') AND COALESCE(o.outcome,'') = '' "
          "AND NOT EXISTS (SELECT 1 FROM lab_report r WHERE r.clinic_id = o.clinic_id AND r.received_at >= o.day AND r.received_at <= "
          "date(o.day,'+7 days') || ' 23:59:59')")
CB_NEW = ("WHERE o.state = 'ok' AND o.day >= '2026-09-19' AND o.day >= date('now','localtime','-30 days') AND o.day <= date('now','localtime') "
          "AND COALESCE(o.outcome,'') = '' AND datetime('now','localtime') > " + BLOOD_DUE + " "
          "AND NOT EXISTS (SELECT 1 FROM lab_report r WHERE r.clinic_id = o.clinic_id AND r.received_at >= o.day AND r.received_at <= "
          "date(o.day,'+14 days') || ' 23:59:59')")
BM_OLD = ("WHERE o.state = 'ok' AND o.day >= date('now','localtime','-14 days') AND o.day < date('now','localtime') "
          "AND COALESCE(o.outcome,'') <> 'not_tested' AND COALESCE(o.later_until,'') <= date('now','localtime') AND NOT EXISTS "
          "(SELECT 1 FROM lab_report r WHERE r.clinic_id = o.clinic_id AND r.received_at >= o.day AND r.received_at <= "
          "date(o.day,'+7 days') || ' 23:59:59')")
BM_NEW = ("WHERE o.state = 'ok' AND o.day >= date('now','localtime','-30 days') AND o.day < date('now','localtime') "
          "AND COALESCE(o.outcome,'') <> 'not_tested' AND NOT (COALESCE(o.outcome,'') = 'lab_missed' AND o.day < date('now','localtime','-14 days')) "
          "AND COALESCE(o.later_until,'') <= date('now','localtime') AND NOT EXISTS "
          "(SELECT 1 FROM lab_report r WHERE r.clinic_id = o.clinic_id AND r.received_at >= o.day AND r.received_at <= "
          "date(o.day,'+14 days') || ' 23:59:59')")
DUTY_TEXT = {
    "alisha.xray_photo": ("Report baaki (X-ray): put the X-ray photo of each X-ray slip in the folder by the 3 pm upload -- a morning X-ray the "
                          "same day, an evening one the next day (S834); filed (and, while the table is fresh, being filed) = xray_match's one "
                          "rule, read from xray_day_state (S1025)"),
    "alisha.check_blood": ("Check karein: a blood test with no lab report within 14 days, once it is late (Report baaki's 'der ho gayi': "
                           "the end of the day, a test after 5 pm the next day 11:00), for 30 days (S1023 / S1025) -- ask the lab or "
                           "mark not tested"),
}


def duty_map(raw):
    m = json.loads(raw)
    assert json.dumps(m, ensure_ascii=False, indent=1) + "\n" == raw, "the map's layout is not indent 1"
    got = []
    for du in m["duties"]:
        i = du.get("id")
        if i == "alisha.xray_photo":
            du["due_sql"] = rep(du["due_sql"], XP_OLD_FILED, XP_NEW_FILED, what=i)
        elif i == "alisha.check_blood":
            du["due_sql"] = rep(du["due_sql"], CB_OLD, CB_NEW, what=i)
        elif i == "sukhveer.blood_mail":
            du["due_sql"] = rep(du["due_sql"], BM_OLD, BM_NEW, what=i)
        else:
            continue
        if i in DUTY_TEXT:
            du["duty"] = DUTY_TEXT[i]
        got.append(i)
    assert sorted(got) == ["alisha.check_blood", "alisha.xray_photo", "sukhveer.blood_mail"], got
    assert m["version"] == 26, m["version"]
    m["version"] = 27
    m["kit"] = "S1025_XRAY_TRUTH"
    return json.dumps(m, ensure_ascii=False, indent=1) + "\n"


MD_ENTRY = ('''

**30-Nov-2026 · kit S1025_XRAY_TRUTH (D1182 K1 + K4 carry; the parent, S580 — map v26 → v27):** `[alisha.xray_photo]` counts an X-ray '''
            '''slip day as filed by the ONE rule every X-ray screen now asks (`xray_match.py`: a photo from 3 days before to 14 days after '''
            '''the X-ray day, nearest first, one photo for one day; a filed day takes a further photo only within 2 days or on the date '''
            '''of its other films), leaving out too a day being filed while the table is fresh — read from the table `xray_day_state`, which `xray_match.py --refresh` '''
            '''rewrites every 10 minutes 07:00–22:50 IST (cron tag S1025_XRAY_MATCH); while that table is older than 30 minutes the line '''
            '''also takes the old two-day rule, and keeps every day the table last called filed. `[alisha.check_blood]` and '''
            '''`[sukhveer.blood_mail]` take S1023's blood rules: a report up to 14 days after the order settles it; Check karein's line '''
            '''starts when the test is late (the end of the day; after 5 pm, the next day 11:00) and keeps it 30 days; Sukhveer's looks '''
            '''back 30 days (an order the lab missed leaves at 14). The floor's own pieces (`aaj_seed.REWRITE`) are untouched and still fit.''')


def duty_md(s):
    a = s.find("**30-Nov-2026 · kit S1012_DUTY_ORDERS_GONE")
    assert a > 0 and s.count("**30-Nov-2026 · kit S1012_DUTY_ORDERS_GONE") == 1
    e = s.find("\n", a)
    s = s[:e] + MD_ENTRY + s[e:]
    s = rep(s, "| Check karein: blood test with no report after 2 days `[alisha.check_blood]` | `blood_order` (from 19-Sep) with no `lab_report` within 7 days",
            "| Check karein: blood test with no report once late `[alisha.check_blood]` | `blood_order` (from 19-Sep, the last 30 days, late by S1023's rule) with no `lab_report` within 14 days",
            what="md.cb")
    s = rep(s, "`blood_order` (last 14 days, before today) with no `lab_report` within 7 days, not \"not tested\"",
            "`blood_order` (last 30 days, before today; one the lab missed 14) with no `lab_report` within 14 days, not \"not tested\"",
            what="md.bm")
    s = rep(s, "with no `record_file` X-ray for that ID on its day or the two days after |",
            "not filed by the one rule (`xray_match.py`, read from `xray_day_state`; S1025) |", what="md.xp")
    return s


LEG = {"name": "x-ray match table", "group": "Finance pipeline", "kind": "state_json", "target": "/root/finance/xray_match.state.json",
       "field": "watch_from_iso", "fail_field": "last_fail_iso", "max_age_h": 0.5,
       "note": "S1025 (D1182 K1) \u00b7 xray_match.py --refresh every 10 minutes 07:00-22:50 IST writes xray_day_state, which Aaj ka kaam's "
               "X-ray photo line reads (older than 30 minutes it adds the old two-day rule) \u00b7 red when no good run for 30 minutes "
               "between 07:00 and 22:30 IST, or the newest run failed \u00b7 silent at night: a run after 22:00 is watched from the next 07:00"}


def legs(raw):
    j = json.loads(raw)
    assert json.dumps(j, ensure_ascii=False, indent=1) == raw, "the legs file's layout is not indent 1 without a last newline"
    assert LEG["name"] not in {l.get("name") for l in j["legs"]}
    j["legs"].append(dict(LEG))
    return json.dumps(j, ensure_ascii=False, indent=1)


def main(argv):
    src, dst = argv[1], argv[2]
    os.makedirs(dst, exist_ok=True)
    for name, fn in (("records.py", records), ("check_screens.py", check_screens), ("slip_log.py", slip_log),
                     ("clinic_lists.py", clinic_lists), ("xray_photo_nudge.py", nudge), ("xray_noslip.py", noslip)):
        with open(os.path.join(src, name), encoding="utf-8", newline="") as fh:
            s = fh.read()
        with open(os.path.join(dst, name), "w", encoding="utf-8", newline="") as fh:
            fh.write(fn(s))
        print("made", name)
    if len(argv) > 5:
        with open(argv[3], encoding="utf-8", newline="") as fh:
            j = fh.read()
        with open(argv[4], encoding="utf-8", newline="") as fh:
            md = fh.read()
        with open(os.path.join(argv[5], "DUTY_MAP_v27.json"), "w", encoding="utf-8", newline="") as fh:
            fh.write(duty_map(j))
        with open(os.path.join(argv[5], "DUTY_MAP.md"), "w", encoding="utf-8", newline="") as fh:
            fh.write(duty_md(md))
        print("made DUTY_MAP_v27.json, DUTY_MAP.md")
    if len(argv) > 6:
        with open(argv[6], encoding="utf-8", newline="") as fh:
            lg = fh.read()
        with open(os.path.join(argv[5], "freshness_legs.json"), "w", encoding="utf-8", newline="") as fh:
            fh.write(legs(lg))
        print("made freshness_legs.json")


if __name__ == "__main__":
    main(sys.argv)
