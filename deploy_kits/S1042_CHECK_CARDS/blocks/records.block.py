

# ================================================================ S1042 (S588, 01-Dec-2026; his 13:10 + 13:22 IST, his OK 13:29): EVERY CHECK KAREIN CARD SAYS WHO
# AND WHAT, AND A PHOTO FILED UNDER THE WRONG ID IS FOUND BEFORE ANYONE IS ASKED.
#  * An "X-ray hua tha, file nahi aayi" card carries the patient's mobile, the X-ray's shift, each parchi's number and time with its
#    studies and side (or, from Docterz only, the amount), so staff can find the case on the X-ray PC.
#  * The REVERSE photo check: before a card asks for a file, every photo of the window (-3 .. +14 days) whose file name carries this
#    patient's name (whole words) or ID, or whose film printed the ID, but which is filed under ANOTHER ID or parked in X-ray check, is
#    shown on the card with one tap for Shavez / the doctors: "Haan, yeh isi ki photo hai" (a filed photo: its record moves, as the
#    doctors' Move does -- the Drive copy keeps its first name; a parked one: its ID is given and the filing run files it).
#  * His 11-Nov rule ("an ID one digit off: the name decides") settles the clear ones WITHOUT a tap, by the kit's one audited step
#    (s1042_strict): the file name names this patient and nobody else, carries one ID that is one digit off his, and the patient it
#    went to keeps a photo for every film of his.
#  * A parchi whose ID box holds a word or an unknown number ("NO", "0000", a name): the card offers that day's likely patients and
#    an ID box; the answer puts the right ID on the parchi (audited), and the X-ray then follows the real patient.
#  * A lab report whose ID the clinic does not know: the name and date the lab wrote are shown, with the likely patients one tap
#    away; two copies of one report (same day, same file name) are one card, and one answer settles both.
# These cards post to CP/answer42; every other answer goes on to checks_answer exactly as before. Any fault here: the card as before.
S1042_STOP = {"mrs", "smt", "shri", "sri", "devi", "kumar", "kumari", "mohd", "md", "ms", "mr", "km", "bano", "begum", "lal",
              "singh", "xray", "ray", "blood", "report", "pdf", "jpg", "jpeg", "png", "baby", "master", "miss", "dr", "the",
              "ap", "lat", "lateral", "view", "views", "knee", "ankle", "spine", "hip", "chest", "pelvis", "wrist", "hand", "foot",
              "elbow", "shoulder", "leg", "arm", "and"}
S1042_BEFORE, S1042_AFTER = 3, 14
S1042_SHIFT = {"morning": "subah", "evening": "shaam"}


def _s1042_words(s):
    return re.findall(r"[a-z]+", str(s or "").lower())


def _s1042_toks(name):
    return [t for t in _s1042_words(name) if len(t) >= 3 and t not in S1042_STOP]


def _s1042_nums(s):
    return re.findall(r"(?<!\d)\d{3,8}(?!\d)", str(s or ""))


def _s1042_real(con, cid):
    """A clinic ID of a real patient: digits, and on the patient list or a Docterz line (a parchi alone does not make it real)."""
    c = str(cid or "")
    if not re.fullmatch(r"\d{3,8}", c) or not c.strip("0"):
        return False
    return bool(_rows(con, "SELECT 1 FROM patient_ref WHERE clinic_id=? LIMIT 1", (c,))
                or _rows(con, "SELECT 1 FROM clinic_day_line WHERE clinic_id=? LIMIT 1", (c,)))


def _s1042_id_ok(con, nid):
    """An ID a person may give: digits (not all zeros), and one the clinic knows -- the old box's own test (_known_id)."""
    n = str(nid or "")
    return bool(re.fullmatch(r"\d{1,8}", n) and n.strip("0") and _known_id(con, n))


def _s1042_name(con, cid):
    p = person(con, cid) if cid else None
    return (p or {}).get("name", "") or ""


def _s1042_mobile(con, cid):
    """The mobile as Check karein's own search shows it (check_screens._mobile: the full number; the last four when only those are
    kept)."""
    try:
        if _s757 is not None and hasattr(_s757, "_mobile"):
            return _s757._mobile(con, cid) or ""
    except Exception:                                    # noqa: BLE001
        pass
    r = _rows(con, "SELECT mobile FROM patient_ref WHERE clinic_id=? AND mobile<>'' ORDER BY (merged_into IS NULL OR merged_into='') DESC, "
                   "id LIMIT 1", (cid,))
    m = re.sub(r"\D", "", str((r[0]["mobile"] if r else "") or ""))
    return m[-10:] if len(m) >= 10 else ""


def _s1042_day(v):
    try:
        return dt.date.fromisoformat(str(v or "")[:10])
    except (ValueError, TypeError):
        return None


def _s1042_hm(stamp):
    s = str(stamp or "")
    return s[11:16] if len(s) >= 16 else ""


def _s1042_studies(con, day, cid):
    """[(slip_no, 'HH:MM', ['Ankle AP & Lateral view (R)', ...]), ...] -- the X-ray parchis of this patient-day, in order."""
    out = []
    for s in _rows(con, "SELECT id, slip_no, logged_at, no_id_name, name_seen FROM slip WHERE day=? AND clinic_id=? AND series='xp' "
                        "AND state='ok' ORDER BY id", (day, cid)):
        st = []
        for it in _rows(con, "SELECT name, side FROM slip_item WHERE slip_id=? AND kind='xray' ORDER BY sort, id", (s["id"],)):
            st.append((it["name"] or "X-ray") + (" (%s)" % it["side"] if it["side"] else ""))
        out.append((s["slip_no"], _s1042_hm(s["logged_at"]), st, (s.get("no_id_name") or s.get("name_seen") or "")))
    return out


def _s1042_docterz(con, day, cid):
    return _rows(con, "SELECT amount_p, shift FROM clinic_day_line WHERE business_date=? AND clinic_id=? AND section='xray' ORDER BY sn",
                 (day, cid))


def _s1042_shift(con, day, cid):
    for r in _rows(con, "SELECT lower(trim(shift)) sh FROM clinic_day_line WHERE business_date=? AND clinic_id=? AND shift<>'' "
                        "ORDER BY section<>'xray', sn", (day, cid)):
        if r["sh"] in S1042_SHIFT:
            return S1042_SHIFT[r["sh"]]
    return ""


def _s1042_films(con, day, cid):
    try:
        return len(_day_studies(con, day, cid)[0])
    except Exception:                                    # noqa: BLE001
        return 0


def _s1042_filmids(con):
    out = {}
    for r in _rows(con, "SELECT src_id, ids FROM xray_filmdate"):
        try:
            out[str(r["src_id"])] = {str(x) for x in (json.loads(r["ids"] or "[]") or [])}
        except (ValueError, TypeError):
            pass
    return out


def s1042_photos(con, day, cid, toks=None, cache=None):
    """The reverse check for X-ray patient-day (day, cid): photos of the window whose file name carries this patient's name (every
    name word, whole) or his ID, or whose film printed his ID -- filed under ANOTHER ID, or parked in X-ray check. Nearest day first,
    at most 4. Each: {kind 'filed'|'parked', ref (record_file id | xray_filing src_id), fn, day, to, to_name, why, strict}."""
    d0 = _s1042_day(day)
    if d0 is None:
        return []
    real = _s1042_real(con, cid)
    if toks is None:
        toks = _s1042_toks(_s1042_name(con, cid)) if real else _s1042_toks(cid)
    lo, hi = (d0 - dt.timedelta(days=S1042_BEFORE)).isoformat(), (d0 + dt.timedelta(days=S1042_AFTER)).isoformat()
    cache = cache if cache is not None else {}
    if "film" not in cache:
        cache["film"] = _s1042_filmids(con)
    film = cache["film"]
    out, seen = [], set()

    def hit(fn, sid):
        w = set(_s1042_words(fn))
        why = []
        if real and (cid in _s1042_nums(fn) or cid in film.get(str(sid or ""), set())):
            why.append("ID")
        if toks and all(t in w for t in toks):
            why.append("naam")
        return why

    for r in _rows(con, "SELECT f.id, f.clinic_id, f.day, f.file_name, x.orig_name, x.src_id FROM record_file f LEFT JOIN xray_filing x "
                        "ON x.file_id=f.id WHERE f.kind='xray' AND f.state='ok' AND f.day>=? AND f.day<=? AND f.clinic_id<>? AND f.clinic_id<>'' "
                        "ORDER BY f.id", (lo, hi, cid)):
        fn = r["orig_name"] or r["file_name"] or ""
        why = hit(fn, r["src_id"])
        if why and ("f", r["id"]) not in seen:
            seen.add(("f", r["id"]))
            out.append({"kind": "filed", "ref": str(r["id"]), "fn": fn, "day": r["day"], "to": str(r["clinic_id"] or ""),
                        "why": "+".join(why), "strict": False})
    ans = {}
    for a in _rows(con, "SELECT key, answer FROM record_check WHERE key LIKE 'xf:%'"):
        ans[a["key"][3:]] = a["answer"]
    for r in _rows(con, "SELECT src_id, orig_name, day, file_time, clinic_id FROM xray_filing WHERE state='check'"):
        pd = (r["day"] if _s1042_day(r["day"]) else str(r["file_time"] or "")[:10])
        if not (lo <= pd <= hi) or ans.get(str(r["src_id"])) in ("not_xray", "id_fixed"):
            continue
        why = hit(r["orig_name"], r["src_id"])
        if why and str(r["clinic_id"] or "") != cid:
            out.append({"kind": "parked", "ref": str(r["src_id"]), "fn": r["orig_name"] or "", "day": pd, "to": "",
                        "why": "+".join(why), "strict": False, "free": ans.get(str(r["src_id"])) == "no_docterz"})
    for p in out:
        p["to_name"] = _s1042_name(con, p["to"]) if p["to"] else ""
        if p["kind"] == "filed" and real and toks:
            p["strict"] = _s1042_is_strict(con, cid, toks, p)
    out.sort(key=lambda p: (not p["strict"], abs(((_s1042_day(p["day"]) or d0) - d0).days), p["ref"]))
    return out[:4]


def _s1042_is_strict(con, cid, toks, p):
    """His 11-Nov rule, narrow: the file name names THIS patient and not the one it is filed under, carries exactly one ID -- the
    one it is filed under -- and that ID is one digit off this patient's."""
    o = p["to"]
    if "naam" not in str(p.get("why") or ""):
        return False                                     # the name on the file decides -- never a film's read ID alone
    nums = _s1042_nums(p["fn"])
    if len(nums) != 1 or nums[0] != o or len(o) != len(cid) or sum(a != b for a, b in zip(o, cid)) != 1:
        return False
    if not _s1042_real(con, o):
        return False
    w = set(_s1042_words(p["fn"]))
    otoks = _s1042_toks(_s1042_name(con, o))
    return bool(otoks) and not any(t in w for t in otoks) and not any(t in otoks for t in toks)


def s1042_strict(con):
    """The moves his 11-Nov rule settles without a tap, on the open X-ray-missing items: [{fid, frm, to, day, pday}]. The patient a
    photo leaves keeps a photo for every film of his that day; a patient-day takes no more photos than its films."""
    moves, left, took, used = [], {}, {}, set()
    try:
        items = [i for i in check_items(con) if i.get("kind") == "xray_missing"]
    except Exception:                                    # noqa: BLE001
        return []
    cache = {}
    for i in sorted(items, key=lambda i: (i["day"], i["clinic_id"])):
        cid, day = i["clinic_id"], i["day"]
        if not _s1042_real(con, cid):
            continue
        need = max(1, _s1042_films(con, day, cid))
        for p in s1042_photos(con, day, cid, cache=cache):
            if not p["strict"] or took.get((day, cid), 0) >= need or p["ref"] in used:
                continue
            o, pday = p["to"], p["day"]
            if (o, pday) not in left:
                left[(o, pday)] = len(_rows(con, "SELECT id FROM record_file WHERE kind='xray' AND state='ok' AND clinic_id=? AND day=?",
                                            (o, pday)))
            if left[(o, pday)] - 1 < _s1042_films(con, pday, o):
                continue                                 # he would be short of a photo of his own: a person looks (the card's tap)
            left[(o, pday)] -= 1
            used.add(p["ref"])
            took[(day, cid)] = took.get((day, cid), 0) + 1
            moves.append({"fid": int(p["ref"]), "frm": o, "to": cid, "day": day, "pday": pday})
    return moves


def s1042_move(con, fid, frm, to, who, via):
    """One filed X-ray photo's record from `frm` to `to` (as the doctors' Move: the Drive copy keeps its first name). Audited; the
    Move trail key mv:<fid>. Returns True when it moved."""
    note = "moved from %s to %s by %s at %s (%s)" % (frm, to, who, _stamp(), via)
    n = con.execute("UPDATE record_file SET clinic_id=?, note=CASE WHEN note IS NULL OR note='' THEN ? ELSE note || ' | ' || ? END "
                    "WHERE id=? AND kind='xray' AND state='ok' AND clinic_id=?", (to, note, note, int(fid), frm)).rowcount
    if n != 1:
        return False
    con.execute("INSERT INTO audit_log(table_name, row_id, action, before_json, after_json, by_whom, at) VALUES (?,?,?,?,?,?,?)",
                ("record_file", int(fid), "s1042_xray_move", json.dumps({"clinic_id": frm}), json.dumps({"clinic_id": to, "via": via}),
                 who, _stamp()))
    con.execute("INSERT INTO record_check(key, kind, clinic_id, answer, note, answered_by, answered_at) VALUES (?,?,?,?,?,?,?) "
                "ON CONFLICT(key) DO UPDATE SET clinic_id=excluded.clinic_id, answer=excluded.answer, note=excluded.note, "
                "answered_by=excluded.answered_by, answered_at=excluded.answered_at",
                ("mv:%d" % int(fid), "xray_move", to, "moved", "%s -> %s" % (frm, to), who, _stamp()))
    return True


def _s1042_pool(con, day):
    """Everyone who came on `day`: {cid: name} from the Docterz lines and the parchis with a real ID."""
    pool = {}
    for r in _rows(con, "SELECT clinic_id, patient FROM clinic_day_line WHERE business_date=? AND clinic_id<>''", (day,)):
        pool.setdefault(str(r["clinic_id"]), r["patient"] or "")
    for r in _rows(con, "SELECT DISTINCT clinic_id FROM slip WHERE day=? AND state='ok' AND clinic_id<>''", (day,)):
        c = str(r["clinic_id"])
        if c not in pool and _s1042_real(con, c):
            pool[c] = _s1042_name(con, c)
    return pool


def s1042_xray_cands(con, day, word, seen_name=""):
    """Likely patients for an X-ray parchi with no real ID: that day's patients whose name carries the word(s) written; then that
    day's Docterz X-ray patients with no X-ray parchi of their own. At most 4: [{id, name, mobile, why}]."""
    toks = _s1042_toks(word) + [t for t in _s1042_toks(seen_name) if t not in _s1042_toks(word)]
    pool = _s1042_pool(con, day)
    out = []
    for c, n in sorted(pool.items()):
        w = set(_s1042_words(n or _s1042_name(con, c)))
        if toks and any(t in w for t in toks):
            out.append({"id": c, "name": n or _s1042_name(con, c), "why": "naam milta hai",
                        "score": -sum(1 for t in toks if t in w)})
    have = {o["id"] for o in out}
    slipped = {str(r["clinic_id"]) for r in _rows(con, "SELECT DISTINCT s.clinic_id FROM slip s JOIN slip_item i ON i.slip_id=s.id "
                                                         "WHERE s.day=? AND s.series='xp' AND s.state='ok' AND i.kind='xray'", (day,))}
    for r in _rows(con, "SELECT DISTINCT clinic_id, patient FROM clinic_day_line WHERE business_date=? AND section='xray' AND clinic_id<>''",
                   (day,)):
        c = str(r["clinic_id"])
        if c not in have and c not in slipped:
            out.append({"id": c, "name": r["patient"] or _s1042_name(con, c), "why": "Docterz mein X-ray, parchi nahi", "score": 0})
    out.sort(key=lambda o: (o["score"], o["id"]))
    for o in out:
        o["mobile"] = _s1042_mobile(con, o["id"])
    return out[:4]


def _s1042_lab_name(file_name):
    parts = [p.strip() for p in str(file_name or "").split(" · ")]
    return parts[2] if len(parts) >= 4 else ""


def s1042_lab_cands(con, day, lab_id, lab_name):
    """Likely patients for a lab report whose ID the clinic does not know: an ID one digit off (or the lab's ID with a digit too
    many), and patients whose name carries the lab's name words, nearest visit to the report first. At most 3."""
    d0 = _s1042_day(day)
    toks = _s1042_toks(lab_name)
    found = {}
    lid = re.sub(r"\D", "", str(lab_id or ""))
    shapes = set()
    if len(lid) >= 4:
        for k in range(len(lid)):
            shapes.add(lid[:k] + lid[k + 1:])            # one digit too many
    for c in shapes:
        if _s1042_real(con, c):
            found[c] = "ID mein ek ank zyada"
    if toks:
        first = toks[0]
        for r in _rows(con, "SELECT DISTINCT clinic_id, name FROM patient_ref WHERE lower(name) LIKE ? AND (merged_into IS NULL OR "
                            "merged_into='') LIMIT 400", ("%" + first + "%",)):
            w = set(_s1042_words(r["name"]))
            if all(t in w for t in toks) and str(r["clinic_id"]) not in found:
                found[str(r["clinic_id"])] = "naam milta hai"
    out = []
    for c, why in found.items():
        near = 9999
        if d0 is not None:
            for v in _rows(con, "SELECT visit_date d FROM patient_visit WHERE clinic_id=? UNION SELECT day d FROM slip WHERE clinic_id=? "
                                "AND state='ok'", (c, c)):
                vd = _s1042_day(v["d"])
                if vd is not None and -14 <= (d0 - vd).days <= 1:
                    near = min(near, abs((d0 - vd).days))
        if why == "naam milta hai" and near == 9999:
            continue                                     # a namesake who did not come near the report's day
        out.append({"id": c, "name": _s1042_name(con, c), "mobile": _s1042_mobile(con, c), "why": why, "near": near})
    out.sort(key=lambda o: (o["near"], o["id"]))
    return out[:3]


def _s1042_lab_group(con, fid):
    """The lab report and its copies: the same day and the same file name, kind blood, filed."""
    r = _rows(con, "SELECT day, file_name FROM record_file WHERE id=?", (int(fid),))
    if not r:
        return [int(fid)]
    return [int(x["id"]) for x in _rows(con, "SELECT id FROM record_file WHERE kind='blood' AND state='ok' AND day=? AND file_name=? "
                                             "ORDER BY id", (r[0]["day"], r[0]["file_name"]))] or [int(fid)]


_s1042_check_items_before = check_items


def check_items(con):                                    # noqa: F811 -- S1042: two copies of one lab report are one card
    items = _s1042_check_items_before(con)
    try:
        answered = {a["key"] for a in _rows(con, "SELECT key FROM record_check WHERE key LIKE 'lu:%' AND answer='id_ok'")}
        keep, shown = [], set()
        for i in items:
            if i.get("kind") == "lab_id" and i.get("file_id") is not None:
                g = _s1042_lab_group(con, i["file_id"])
                if any(("lu:%d" % x) in answered for x in g if x != int(i["file_id"])) or tuple(g) in shown:
                    continue
                shown.add(tuple(g))
                if len(g) > 1:
                    i = dict(i, s1042_copies=len(g))
            keep.append(i)
        return keep
    except Exception:                                    # noqa: BLE001 -- the list as it was
        return items


def s1042_detail(con, i, u=None, cache=None):
    """The card's extra lines for one open item (filled by check_screens.staff_page): a dict, or None."""
    k = i.get("kind")
    can = False
    try:
        can = bool(_s757 is not None and u is not None and (_s757._lab_ok(con, u) or _s757._doctor(u)))
    except Exception:                                    # noqa: BLE001
        can = False
    if k == "xray_missing":
        cid, day = i.get("clinic_id", ""), i.get("day", "")
        real = _s1042_real(con, cid)
        sl = _s1042_studies(con, day, cid)
        seen = " ".join(x[3] for x in sl if x[3])
        d = {"mobile": _s1042_mobile(con, cid) if real else "", "shift": _s1042_shift(con, day, cid),
             "slips": [{"no": x[0], "at": x[1], "st": x[2]} for x in sl],
             "dz": [{"rs": _rs(x["amount_p"]) if x["amount_p"] else "", "sh": S1042_SHIFT.get(str(x["shift"] or "").lower(), "")}
                    for x in _s1042_docterz(con, day, cid)] if not sl else [],
             "real": real, "can": can, "seen": seen}
        d["photos"] = s1042_photos(con, day, cid, toks=None if real else (_s1042_toks(cid) + _s1042_toks(seen)), cache=cache)
        d["cands"] = s1042_xray_cands(con, day, cid, seen) if not real else []
        return d
    if k == "lab_id":
        fn = ""
        r = _rows(con, "SELECT file_name FROM record_file WHERE id=?", (int(i.get("file_id") or 0),))
        if r:
            fn = r[0]["file_name"] or ""
        nm = _s1042_lab_name(fn)
        return {"lab_name": nm, "copies": i.get("s1042_copies", 1), "cands": s1042_lab_cands(con, i.get("day"), i.get("clinic_id"), nm),
                "can": can}
    return None


def _s1042_btn(val, label, cls=""):
    return '<button name="a" value="%s"%s>%s</button>' % (_esc(val), (' class="%s"' % cls) if cls else "", _esc(label))


def _s1042_pick_html(d, lab):
    h = []
    for c in d.get("cands") or []:
        label = ("Yeh report %s ki hai · ID %s" if lab else "%s · ID %s") % (c["name"] or "—", c["id"])
        h.append('<div class="s42">%s</div>' % _s1042_btn("pick:" + c["id"], "%s%s · %s" % (
            label, (" · " + c["mobile"]) if c.get("mobile") else "", c["why"]), "b42"))
    return "".join(h)


def _s1042_extra_html(i):
    """(lines before the card's own buttons, lines after them). A typed ID is always the form's FIRST button (Enter in the box
    = 'Sahi ID lagayein', never a suggested patient -- the S752 rule): the suggested patients come after the box."""
    d = i.get("s1042")
    if not d:
        return "", ""
    h, post = [], ""
    if i.get("kind") == "xray_missing":
        if d.get("mobile"):
            h.append('<div class="s42">Mobile: <b>%s</b></div>' % _esc(d["mobile"]))
        when = _dmy(i.get("day"))[:6] + ((" · " + d["shift"]) if d.get("shift") else "")
        for s in d.get("slips") or []:
            h.append('<div class="s42">X-ray %s · Parchi <b>%s</b>%s · %s</div>' % (
                _esc(when), _esc(s["no"]), (" (" + _esc(s["at"]) + ")") if s.get("at") else "", _esc(", ".join(s["st"]) or "X-ray")))
        for z in d.get("dz") or []:
            h.append('<div class="s42">X-ray %s · Docterz mein%s (study ka naam Docterz mein nahi)</div>' % (
                _esc(when), (" " + _esc(z["rs"])) if z.get("rs") else ""))
        for p in d.get("photos") or []:
            where = ("abhi ID %s%s par file hai" % (p["to"], (" (" + p["to_name"] + ")") if p.get("to_name") else "")) if p["kind"] == "filed" \
                else ("X-ray check mein rukhi hai" + (" ('Free X-ray' maani gayi thi)" if p.get("free") else ""))
            line = '<div class="s42 ph42">%s: “%s” (%s) — %s.' % (
                "Photo mil gayi lagti hai" if p.get("strict") else "Shayad yeh photo", _esc(p["fn"]), _esc(_dmy(p["day"])[:6]), _esc(where))
            if d.get("can") and d.get("real"):
                line += " " + _s1042_btn(("pm:" if p["kind"] == "filed" else "pp:") + p["ref"], "Haan, yeh isi ki photo hai", "b42")
            h.append(line + "</div>")
        if not d.get("real"):
            h.append('<div class="s42"><b>Parchi par ID “%s” likhi hai — yeh kisi marij ki ID nahi.</b> Sahi ID likhiye ya neeche se marij chuniye:</div>'
                     % _esc(i.get("clinic_id")))
            h.append('<div class="ckb"><input name="new_id" inputmode="numeric" placeholder="Sahi clinic ID" maxlength="8" value="">'
                     + _s1042_btn("id_fixed", "Sahi ID lagayein") + "</div>")
            h.append(_s1042_pick_html(d, False))
    elif i.get("kind") == "lab_id":
        if d.get("lab_name"):
            h.append('<div class="s42">Lab ne naam likha: <b>%s</b> · report %s%s</div>' % (
                _esc(d["lab_name"]), _esc(_dmy(i.get("day"))[:6]), (" · %d copy, ek hi report" % d["copies"]) if d.get("copies", 1) > 1 else ""))
        post = _s1042_pick_html(d, True)                 # after the card's own ID box and its 'Sahi ID lagayein'
    return "".join(h), post


S1042_CSS = ('<style>.s42{font-size:15px;margin-top:6px;line-height:1.45;overflow-wrap:anywhere}.ph42{background:#FFF7E6;border-radius:8px;'
             'padding:6px 8px}button.b42{margin:4px 0 0;font-size:15px;min-height:42px}</style>')

_s1042_old_item_html_before = _old_item_html


def _old_item_html(i):                                   # noqa: F811 -- S1042: the card's who and what, and its own answer door
    h = _s1042_old_item_html_before(i)
    try:
        if i.get("s1042") and i.get("kind") in ("xray_missing", "lab_id"):
            pre, post = _s1042_extra_html(i)
            cut = h.rfind('<div class="ckb">')
            end = h.rfind("</form>")
            if cut > 0 and end > cut:
                h = h[:cut] + pre + h[cut:end] + post + h[end:]
            if S1042_DOOR:
                h = h.replace('action="%s/answer"' % CP, 'action="%s/answer42"' % CP, 1)
            if not h.startswith(S1042_CSS) and i.get("s1042_first"):
                h = S1042_CSS + h
    except Exception:                                    # noqa: BLE001 -- the card as before
        return _s1042_old_item_html_before(i)
    return h


def _s1042_done(msg):
    return redirect(CP + "?ok=" + quote(msg), code=303)


def checks_answer42():
    """S1042's answers (the X-ray card's parchi ID and its photo taps; a lab report's ID for every copy); anything else goes on to
    checks_answer exactly as before."""
    u, err = _check_gate()
    if err:
        return err
    a = (request.form.get("a") or "")[:40]
    key = (request.form.get("key") or "")[:80]
    if not (key.startswith(("xm:", "lu:")) and (a in ("id_fixed", "id_ok") or a.startswith(("pick:", "pm:", "pp:")))):
        return checks_answer()
    con = _db()
    ensure(con)
    item = next((i for i in check_items(con) if i["key"] == key), None)
    if not item:
        return _s1042_done("Yeh pehle hi ho chuka hai.")
    who = _who(u)
    if a.startswith("pick:"):
        nid = a[5:]
    else:
        nid = re.sub(r"\D", "", str(request.form.get("new_id") or ""))[:8]
    if item["kind"] == "lab_id":
        g = _s1042_lab_group(con, item["file_id"])
        if a == "id_ok":
            for x in g:
                con.execute("INSERT INTO record_check(key, kind, clinic_id, answer, note, answered_by, answered_at) VALUES (?,?,?,?,?,?,?) "
                            "ON CONFLICT(key) DO NOTHING", ("lu:%d" % x, "lab_id", item["clinic_id"], "id_ok", "", who, _stamp()))
            con.commit()
            return _s1042_done("Ho gaya.")
        if a.startswith(("pm:", "pp:")):
            return checks_answer()
        if not _s1042_id_ok(con, nid):
            return _s1042_done("Yeh ID marij ki list mein nahi hai — dobara dekhein.")
        n = 0
        for x in g:
            note = "ID corrected from %s by %s at %s" % (item["clinic_id"], who, _stamp())
            n += con.execute("UPDATE record_file SET clinic_id=?, note=? WHERE id=? AND clinic_id=?", (nid, note, x, item["clinic_id"])).rowcount
            con.execute("INSERT INTO record_check(key, kind, clinic_id, answer, note, answered_by, answered_at) VALUES (?,?,?,?,?,?,?) "
                        "ON CONFLICT(key) DO UPDATE SET answer=excluded.answer, note=excluded.note, answered_by=excluded.answered_by, "
                        "answered_at=excluded.answered_at", ("lu:%d" % x, "lab_id", item["clinic_id"], "id_fixed",
                                                             "%s -> %s" % (item["clinic_id"], nid), who, _stamp()))
        con.commit()
        return _s1042_done("Report ID %s par lag gayi (%d copy)." % (nid, n))
    if item["kind"] != "xray_missing":
        return checks_answer()
    day, cid = item["day"], item["clinic_id"]
    if a.startswith(("pm:", "pp:")):
        try:
            ok_user = bool(_s757 is not None and (_s757._lab_ok(con, u) or _s757._doctor(u)))
        except Exception:                                # noqa: BLE001
            ok_user = False
        if not ok_user:
            return _s1042_done("Yeh Shavez / Doctor sahab ka kaam hai.")
        if not _s1042_real(con, cid):
            return _s1042_done("Pehle parchi par sahi ID lagayein.")
        ref = a[3:]
        p = next((x for x in s1042_photos(con, day, cid) if x["ref"] == ref and x["kind"] == ("filed" if a.startswith("pm:") else "parked")),
                 None)
        if not p:
            return _s1042_done("Yeh photo ab yahan nahi dikhti — page dobara kholiye.")
        if a.startswith("pm:"):
            if not s1042_move(con, int(ref), p["to"], cid, who, "Check karein, the name on the photo"):
                con.rollback()
                return _s1042_done("Photo badal gayi hai — page dobara kholiye.")
            con.commit()
            return _s1042_done("Photo ID %s par aa gayi." % cid)
        old = _rows(con, "SELECT answer, note FROM record_check WHERE key=?", ("xf:" + ref,))
        con.execute("INSERT INTO audit_log(table_name, row_id, action, before_json, after_json, by_whom, at) VALUES (?,?,?,?,?,?,?)",
                    ("record_check", 0, "s1042_xf_id", json.dumps({"key": "xf:" + ref, "was": old[0] if old else None}),
                     json.dumps({"answer": "id_fixed", "note": cid}), who, _stamp()))
        con.execute("INSERT INTO record_check(key, kind, clinic_id, answer, note, answered_by, answered_at) VALUES (?,?,?,?,?,?,?) "
                    "ON CONFLICT(key) DO UPDATE SET answer=excluded.answer, note=excluded.note, answered_by=excluded.answered_by, "
                    "answered_at=excluded.answered_at", ("xf:" + ref, "xray_file", cid, "id_fixed", cid, who, _stamp()))
        con.commit()
        return _s1042_done("Photo ID %s ke naam ho gayi — agli filing mein file hogi." % cid)
    # a == id_fixed / pick: the parchi's ID (only for a parchi with no real ID)
    if _s1042_real(con, cid):
        return checks_answer()
    if not _s1042_id_ok(con, nid) or nid == cid:
        return _s1042_done("Yeh ID marij ki list mein nahi hai — dobara dekhein.")
    rows = _rows(con, "SELECT id, slip_no, no_id_name, name_seen FROM slip WHERE day=? AND clinic_id=? AND series='xp' AND state='ok'",
                 (day, cid))
    if not rows:
        return _s1042_done("Is ID ki X-ray parchi nahi mili — Parchi desk par dekhein.")
    if len({re.sub(r"\s+", " ", str(r.get("no_id_name") or r.get("name_seen") or "").strip().lower()) for r in rows}) > 1:
        return _s1042_done("Is din ki %d parchi par yahi ID likhi hai, alag naam ke saath — Parchi desk par ek-ek karke theek karein." % len(rows))
    for s in rows:
        con.execute("UPDATE slip SET clinic_id=?, name_seen='', updated_by=?, updated_at=? WHERE id=? AND clinic_id=?",
                    (nid, who, _stamp(), s["id"], cid))
        con.execute("INSERT INTO audit_log(table_name, row_id, action, before_json, after_json, by_whom, at) VALUES (?,?,?,?,?,?,?)",
                    ("slip", s["id"], "slip_id_fixed", json.dumps({"clinic_id": cid, "name_seen": s.get("name_seen") or ""}),
                     json.dumps({"clinic_id": nid, "via": "Check karein S1042"}),
                     who, _stamp()))
    con.execute("INSERT INTO record_check(key, kind, clinic_id, answer, note, answered_by, answered_at) VALUES (?,?,?,?,?,?,?) "
                "ON CONFLICT(key) DO UPDATE SET answer=excluded.answer, note=excluded.note, answered_by=excluded.answered_by, "
                "answered_at=excluded.answered_at", (key, "xray_missing", cid, "id_fixed", "%s -> %s" % (cid, nid), who, _stamp()))
    con.commit()
    return _s1042_done("Parchi %s par ab ID %s." % (", ".join(str(s["slip_no"]) for s in rows), nid))


S1042_DOOR = False
try:
    bp.add_url_rule(CP + "/answer42", "s1042_answer", checks_answer42, methods=["POST"])
    S1042_DOOR = True
except Exception:                                        # noqa: BLE001 -- without the door the cards post to the old answer, as before
    S1042_DOOR = False
