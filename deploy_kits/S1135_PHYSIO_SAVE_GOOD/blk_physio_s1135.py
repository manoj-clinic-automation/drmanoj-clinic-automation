

# ==================================================================================================================================
# S1135_PHYSIO_SAVE_GOOD (the parent, S632, 06-Dec-2026; his 14:17 + Bhati's screen 14:44: "Kuch lines theek kijiye -- kuch bhi save
# nahi hua" -- every one of his 1-5 Dec sheets was refused whole because one line on it was wrong, and nothing was kept).
# The day sheet now SAVES THE GOOD LINES and keeps ONLY the wrong ones on the screen, each with its reason, for him to fix and save
# again. Every check of S1066 is kept, line by line, unchanged (slip number, the same number twice on the sheet, a number already
# used, the patient, the amount, cash / UPI). The saving itself is S1066's: one transaction, the same rows and audit; a slip number
# taken by another tap at the same moment still refuses the whole save (nothing kept, as before). Nothing else changes.
# ==================================================================================================================================
S1135_KIT = "S1135_PHYSIO_SAVE_GOOD"
import sys as _s1135_sys  # noqa: E402
from flask import make_response  # noqa: E402


def _s1135_same(con, n, day, spec, amt, mode):
    """True when slip n is already kept for this very line: same day, amount, cash/UPI and the same patient."""
    r = con.execute("SELECT s.day, s.amount_p, s.mode, p.id, p.clinic_id, p.mobile FROM physio_session s JOIN physio_course c ON "
                    "c.id=s.course_id JOIN physio_patient p ON p.id=c.patient_id WHERE s.slip_no=? AND s.voided_at=''", (n,)).fetchone()
    if not r or r[0] != day or r[1] != amt or r[2] != mode:
        return False
    if spec[0] == "p":
        return r[3] == spec[1]
    if spec[0] == "c":
        return str(r[4] or "").lower() == str(spec[1]).lower()
    return str(r[5] or "") == str(spec[2])


def s1135_post_sheet():
    u, who, con, err = _write_gate()
    if err:
        return err
    _s1066_ensure(con)
    f = request.form
    day = f.get("day") or ""
    if not _day_ok(con, day):
        return _back("/finance/physio/book", err="day")
    sess = f.get("sess") if f.get("sess") in dict(S1066_SESS) else ""
    try:
        nrows = max(1, min(S1066_ROWS_MAX, int(f.get("rows") or S1066_ROWS)))
    except (TypeError, ValueError):
        nrows = S1066_ROWS
    lines, errs, good, seen, already = {}, {}, [], {}, 0
    for i in range(1, nrows + 1):
        v = dict(slip=(f.get("slip_%d" % i) or "").strip(), who=(f.get("who_%d" % i) or "").strip(),
                 amt=(f.get("amt_%d" % i) or "").strip(), mode=f.get("mode_%d" % i) or "")
        lines[i] = v
        if not v["slip"] and not v["who"]:
            continue
        if not re.fullmatch(r"\d{1,9}", v["slip"]) or int(v["slip"]) <= 0:
            errs[i] = "slip"
            continue
        n = int(v["slip"])
        if n in seen:
            errs[i] = "dupform"
            continue
        spec, label, e = s1066_resolve(con, v["who"])
        v["label"] = label
        if slip_owner(con, n):
            if spec and _s1135_same(con, n, day, spec, _paise(v["amt"]), v["mode"]):
                already += 1                     # a reload / second Save of a line already kept: not an error, never saved twice
                seen[n] = i
                continue
            errs[i] = "dup"
            continue
        if not spec:
            errs[i] = e
            continue
        amt = _paise(v["amt"])
        if amt is None:
            errs[i] = "amount"
            continue
        if v["mode"] not in ("cash", "upi"):
            errs[i] = "mode"
            continue
        seen[n] = i
        good.append((i, n, spec, amt, v["mode"]))
    if not good and already and not errs:
        return _back("/finance/physio/book", day=day, msg="sheet", n=0)
    if not good and already:                     # a reload: the kept lines stay out, only the wrong ones come back
        keep = sorted(errs)
        typed = dict(day=day, rows=max(len(keep), 1), sess=sess, lines={k + 1: lines[i] for k, i in enumerate(keep)})
        page = _s1066_page_again(con, u, typed, {k + 1: errs[i] for k, i in enumerate(keep)},
                                 "Neeche ki %d line%s save nahi hui — theek karke dobara Save dabaiye." % (len(keep), "" if len(keep) == 1 else "ein"))
        ok = "<div class='gbox'><b>✓ %d slip pehle se save hai</b> — neeche 'Saved slips' mein.</div>" % already
        return page.replace("<div class='bad'>", ok + "<div class='bad'>", 1) if isinstance(page, str) else page
    if not good:
        typed = dict(day=day, rows=nrows, sess=sess, lines=lines)
        top = "Kuch lines theek kijiye — kuch bhi save nahi hua." if errs else "Kam se kam ek slip likhiye."
        return _s1066_page_again(con, u, typed, errs, top)
    rate = _int_setting(con, CLINIC_RATE_KEY, CLINIC_RATE_P)
    if con.in_transaction:
        con.commit()
    con.execute("BEGIN IMMEDIATE")
    made, newp, newc = [], [], []
    try:
        for i, n, spec, amt, mode in good:
            if con.execute("SELECT 1 FROM physio_session WHERE slip_no=? AND voided_at=''", (n,)).fetchone():
                raise ValueError("dup:%d" % i)
            if spec[0] == "p":
                pid = spec[1]
            elif spec[0] == "c":
                r = con.execute("SELECT id FROM physio_patient WHERE clinic_id=? ORDER BY id LIMIT 1", (spec[1],)).fetchone()
                if r:
                    pid = r["id"]
                else:
                    d = con.execute("SELECT patient FROM clinic_day_line WHERE clinic_id=? ORDER BY business_date DESC LIMIT 1", (spec[1],)).fetchone()
                    pid = con.execute("INSERT INTO physio_patient (clinic_id, name, mobile, created_by, created_at) VALUES (?,?,?,?,?)",
                                      (spec[1], ((d["patient"] if d else "") or "?").strip(), "", who, _stamp())).lastrowid
                    newp.append((pid, dict(clinic_id=spec[1])))
            else:
                r = con.execute("SELECT id FROM physio_patient WHERE mobile=? AND name=? COLLATE NOCASE ORDER BY id LIMIT 1",
                                (spec[2], spec[1])).fetchone()
                if r:
                    pid = r["id"]
                else:
                    pid = con.execute("INSERT INTO physio_patient (clinic_id, name, mobile, created_by, created_at) VALUES ('',?,?,?,?)",
                                      (spec[1], spec[2], who, _stamp())).lastrowid
                    newp.append((pid, dict(name=spec[1], mobile=_mask(spec[2]))))
            c = con.execute("SELECT id FROM physio_course WHERE patient_id=? AND kind='clinic' ORDER BY (status='closed'), id DESC LIMIT 1",
                            (pid,)).fetchone()
            if c:
                cid = c["id"]
            else:
                cid = con.execute("INSERT INTO physio_course (patient_id, kind, rate_p, status, started, changed_at, changed_by) VALUES (?,?,?,?,?,?,?)",
                                  (pid, "clinic", rate, "active", day, _stamp(), who)).lastrowid
                newc.append((cid, dict(patient_id=pid, kind="clinic", rate_p=rate)))
            sid = con.execute("INSERT INTO physio_session (course_id, day, slip_no, amount_p, mode, by_whom, at, sess) VALUES (?,?,?,?,?,?,?,?)",
                              (cid, day, n, amt, mode, who, _stamp(), sess)).lastrowid
            made.append((sid, dict(course_id=cid, day=day, slip_no=n, amount_p=amt, mode=mode, sess=sess)))
        con.commit()
    except Exception as ex:                      # noqa: BLE001 -- another tap took a slip number first: nothing kept (as S1066)
        con.rollback()
        m = re.match(r"dup:(\d+)", str(ex))
        typed = dict(day=day, rows=nrows, sess=sess, lines=lines)
        return _s1066_page_again(con, u, typed, {int(m.group(1)): "dup"} if m else {}, "Kuch bhi save nahi hua — dobara dabaiye.")
    for pid, after in newp:
        _audit_safe(con, "physio_patient", pid, "insert", None, after, who)
    for cid, after in newc:
        _audit_safe(con, "physio_course", cid, "insert", None, after, who)
    for sid, after in made:
        _audit_safe(con, "physio_session", sid, "insert", None, after, who)
    if errs:                                     # the good lines are kept; only the wrong ones come back, renumbered 1..k
        keep = sorted(errs)
        typed = dict(day=day, rows=max(len(keep), 1), sess=sess, lines={k + 1: lines[i] for k, i in enumerate(keep)})
        e2 = {k + 1: errs[i] for k, i in enumerate(keep)}
        top = "Neeche ki %d line%s save nahi hui — theek karke dobara Save dabaiye." % (len(keep), "" if len(keep) == 1 else "ein")
        page = _s1066_page_again(con, u, typed, e2, top)
        ok = "<div class='gbox'><b>✓ %d slip save ho gayi</b>%s — neeche 'Saved slips' mein dikh rahi hain.</div>" % (
            len(made), (" (%d pehle se save thi)" % already) if already else "")
        resp = page.replace("<div class='bad'>", ok + "<div class='bad'>", 1) if isinstance(page, str) else page
    else:
        resp = _back("/finance/physio/book", day=day, msg="sheet", n=len(made))
    if sess:
        resp = make_response(resp)
        resp.set_cookie(S1066_SESS_COOKIE, sess, max_age=12 * 3600, samesite="Lax", secure=True, httponly=True)
    return resp


_s1135_init = init


def init(app, db_getter, require_fn, audit_fn=None, unit="physiobook"):   # noqa: F811 -- S1135: the day sheet keeps its good lines
    b = _s1135_init(app, db_getter, require_fn, audit_fn, unit)
    try:
        app.view_functions["physio_book.s1066_post_sheet"] = s1135_post_sheet
        print("physio_book mounted S1135", file=_s1135_sys.stderr)
    except Exception as ex:                      # noqa: BLE001 -- the S1066 sheet stays, nothing else changes
        print("S1135 NOT mounted: %s" % str(ex)[:120], file=_s1135_sys.stderr)
    return b
