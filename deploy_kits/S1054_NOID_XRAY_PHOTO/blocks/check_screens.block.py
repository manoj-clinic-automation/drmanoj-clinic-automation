

# ---------------------------------------------------------------- S1054 (the parent, S590, 01-Dec-2026; his 'ok build' 20:23 IST)
# An X-ray-only patient (not in Docterz) is given an X-ray parchi with no clinic ID at the parchi desk -- her name only. Her photo
# comes to X-ray check under that name with no ID, and no screen offered that parchi: the card listed only patients with an ID
# (the 01-Dec case, parchi 1637, made at 20:19 for the 16:08 photo).
#  * THE PHOTO SETTLES ITSELF (s787_auto, which records' /api/xray-plan calls before each filing plan; S1054 runs first) only when
#    it is certain: the picture's name carries no number and is not a child's; the film has been read and prints no known patient's
#    ID; the picture's day is over; exactly ONE no-ID X-ray parchi (an X-ray on it) of that day or the 3 days before has the same
#    name, word for word (records._s752_strict_tokens, the order left out); every open picture of the person is certain on that same
#    parchi; and nobody the clinic knows by an ID has a name like it (_s791_name over _s791_everyone and the days' visitors). It is closed exactly as the 'Parchi bana di' tap closes a photo
#    not in Docterz: xf: no_docterz (note 'S1054: parchi N (day)') + pg: explained 'slip made -- parchi N', by 'system · S1054'.
#    So it leaves Check karein, the date strip's 'dikkat' and the owner's 'Not in Docterz' list together.
#  * NOT CERTAIN: the card's list carries each no-ID X-ray parchi of the 3 days before to the day after, a like name on top
#    ('Naam milta hai · ID nahi'); a tap and 'Haan, daalein' link it the same way, by the person. Such a row's id is 'P<slip id>'
#    -- never a clinic ID: answer() takes it here and never hands it on.
#  * Any fault: the card, the list and the plan exactly as before.
S1054_BY = {"user": "system · S1054: a no-ID X-ray parchi of the same name"}
S1054_BACK = 3                                           # a parchi up to 3 days before the picture (an evening X-ray, a late upload)
S1054_PID = re.compile(r"P(\d{1,9})")


def _s1054_slips(con, day):
    """The no-ID X-ray parchis (an X-ray on them) of day-3 .. day+1, oldest first."""
    if not _ok_day(day):
        return []
    return R._rows(con, "SELECT s.id, s.slip_no, s.day, s.no_id_name FROM slip s WHERE s.series='xp' AND s.state='ok' "
                        "AND s.clinic_id='' AND s.no_id_name<>'' AND s.day>=? AND s.day<=? AND EXISTS (SELECT 1 FROM slip_item i "
                        "WHERE i.slip_id=s.id AND i.kind='xray') ORDER BY s.day, s.slip_no, s.id", (_d(day, -S1054_BACK), _d(day, 1)))


def _s1054_same(stem, name):
    a, b = sorted(R._s752_strict_tokens(stem)), sorted(R._s752_strict_tokens(name))
    return bool(a) and a == b


def _s1054_open(answers, sid):
    """Still open for a link: no answer, or 'not in Docterz' that no tap has explained."""
    a = answers.get("xf:" + sid)
    return not a or (a["answer"] == "no_docterz" and ("pg:" + sid) not in answers)


def _s1054_link(con, sid, slip, u):
    """The picture (and the same person's other open pictures, group_of) closed on this parchi. A picture already marked 'not in
    Docterz' keeps that answer as it was given (who, when); only its pg: is written. Returns how many."""
    answers = R._answers(con)
    g = [x for x in group_of(con, sid, nodz=True) if _s1054_open(answers, x["src_id"])]
    if not any(x["src_id"] == sid for x in g):
        return 0
    for x in g:
        if not answers.get("xf:" + x["src_id"]):
            _write(con, "xf:" + x["src_id"], "xray_file", x["clinic_id"] or "", "no_docterz",
                   "S1054: parchi %s (%s)" % (slip["slip_no"], slip["day"]), u)
        _write(con, "pg:" + x["src_id"], "xray_payment", "", "explained", "%s \u2014 parchi %s (%s)" % (PG_WHY["slip"], slip["slip_no"],
                                                                                                    slip["day"]), u)
    return len(g)


def _s1054_one(con, r):
    """The ONE parchi this picture is certain to be, or None: its name carries no number and is not a child's; the film has been
    read and prints no known patient's ID; its day (the film's, else its own) is over; exactly one no-ID X-ray parchi of that day
    or the 3 days before has the same name, word for word."""
    name = r["orig_name"] or ""
    own, how = R.xray_id(name)
    stem = R.xray_stem(name)
    if how != "none" or not stem or R._s752_child(stem):
        return None
    fr = R._s772_film(con, r["src_id"])
    if fr is None or any(R._known_id(con, x) for x in (fr[1] or [])):
        return None                                      # not read yet: wait for the read (cold review MUST 2)
    day = fr[0][0] if fr[0] and _ok_day(fr[0][0]) else r["day"]
    if not _ok_day(day) or day >= R._today():
        return None                                      # the day's Docterz lines and registrations are in only once it is over
    hits = [s for s in _s1054_slips(con, day) if s["day"] <= day and _s1054_same(stem, s["no_id_name"])]
    if len(hits) != 1:
        return None
    s = hits[0]
    if R._rows(con, "SELECT 1 FROM record_check WHERE key LIKE 'pg:%' AND note LIKE ? LIMIT 1", ("%%parchi %s (%s)%%" % (s["slip_no"], s["day"]),)):
        return None                                      # second look: a parchi already holding a photo -- a person decides
    return dict(s, pday=day)


def s1054_auto(con):
    """The certain case (above). Every open picture of the person (group_of) must be certain on the SAME parchi (cold review
    MUST 1), and nobody the clinic knows by an ID -- any day (_s791_everyone), and whoever came from the day before the parchi to
    the day after the picture (_people) -- may have a name like it. Returns how many pictures were closed; commits its writes."""
    _rec()
    R.ensure(con)
    answers, cache, n = R._answers(con), {}, 0
    for r in _parked(con, nodz=True):
        if not _s1054_open(answers, r["src_id"]):
            continue
        s = _s1054_one(con, r)
        if not s:
            continue
        g = [x for x in group_of(con, r["src_id"], nodz=True) if _s1054_open(answers, x["src_id"])]
        if any((_s1054_one(con, x) or {}).get("id") != s["id"] for x in g):
            continue
        stem = R.xray_stem(r["orig_name"] or "")
        toks, fs = R._s752_tokens(stem), R._s752_strict_tokens(stem)
        if any(_s791_name(toks, fs, stem, nm) for p in _people(con, _d(s["day"], -1), _d(s["pday"], 1), cache).values()
               for nm in p["names"]):
            continue
        if any(_s791_name(toks, fs, stem, nm) for names in _s791_everyone(con, cache).values() for nm in names):
            continue
        k = _s1054_link(con, r["src_id"], s, S1054_BY)
        if k:
            n += k
            answers = R._answers(con)
    if n:
        con.commit()
    return n


_s1054_s787_before = s787_auto


def s787_auto(con):                                      # noqa: F811 -- S1054 first, then every earlier rule as before
    n = 0
    try:
        n = s1054_auto(con)
    except Exception as ex:                              # noqa: BLE001 -- the plan as before
        try:
            con.rollback()
            R._s1025_log("s1054_auto: %s" % type(ex).__name__)
        except Exception:                                # noqa: BLE001
            pass
    return n + _s1054_s787_before(con)


_s1054_pick_before = pick_list


def pick_list(con, row, cache=None):                     # noqa: F811 -- S1054: + the no-ID X-ray parchis of those days
    out = _s1054_pick_before(con, row, cache)
    try:
        stem = R.xray_stem(row["orig_name"] or "")
        toks, fs = R._s752_tokens(stem), R._s752_strict_tokens(stem)
        child = R._s752_child(stem)
        top, rest = [], []
        for s in _s1054_slips(con, row["day"]):
            like = bool(toks) and not child and (_s1054_same(stem, s["no_id_name"]) or _s791_name(toks, fs, stem, s["no_id_name"]))
            x = {"id": "P%d" % s["id"], "name": s["no_id_name"] or "—", "slip": "Parchi %s · ID nahi" % s["slip_no"],
                 "src": "X-ray parchi %s" % _short(s["day"]), "src_en": "X-ray slip %s, no clinic ID" % _short(s["day"]),
                 "tag": "Naam milta hai · ID nahi" if like else "ID nahi", "tag_en": "Name matches · no ID" if like else "No ID",
                 "rank": 1 if like else 4, "top": like, "nox": False, "near": False, "filed": False, "sp": 0.0}
            (top if like else rest).append(x)
        if not top and not rest:
            return out
        main = [x for x in out if not x.get("near")]
        far = [x for x in out if x.get("near")]
        return top + main + rest + far
    except Exception:                                    # noqa: BLE001 -- the list as before
        return out


def _s1054_answer(con, u, sid, slip_id, body, en):
    W = (lambda hi, e: e) if en else (lambda hi, e: hi)
    R.ensure(con)
    g = group_of(con, sid, nodz=True)
    row = next((r for r in g if r["src_id"] == sid), None)
    if not row or not _s1054_open(R._answers(con), sid):
        return 409, {"ok": False, "err": W("Yeh pehle hi ho chuka hai.", "This was already answered.")}
    s = next((x for x in _s1054_slips(con, row["day"]) if x["id"] == slip_id), None)
    if not s:
        return 400, {"ok": False, "err": W("Yeh parchi is photo ke dinon ki nahi — dobara chuniye.",
                                           "That slip is not from this photo's days — pick again.")}
    slip = "Parchi %s · ID nahi" % s["slip_no"]
    if body.get("check"):
        return 200, {"ok": True, "check": True, "id": "P%d" % s["id"], "name": s["no_id_name"] or "—", "nox": False, "slip": slip}
    k = _s1054_link(con, sid, s, u)
    con.commit()
    if not k:
        return 409, {"ok": False, "err": W("Yeh pehle hi ho chuka hai.", "This was already answered.")}
    many = W(" · %d photo" % k, " · %d photos" % k) if k > 1 else ""
    return 200, {"ok": True, "msg": W("Ho gaya — photo parchi %s (%s, ID nahi) se jud gayi" % (s["slip_no"], s["no_id_name"]),
                                      "Done — the photo is on slip %s (%s, no clinic ID)" % (s["slip_no"], s["no_id_name"])) + many}


_s1054_answer_before = answer


def answer(con, u, body, en=False):                      # noqa: F811 -- S1054: a 'P<slip id>' row is a no-ID parchi, never an ID
    body = body or {}
    key = str(body.get("key") or "")[:80]
    m = S1054_PID.fullmatch(str(body.get("new_id") or "").strip())
    if key.startswith("xf:") and m:
        try:
            return _s1054_answer(con, u, key[3:], int(m.group(1)), body, en)
        except Exception as ex:                          # noqa: BLE001 -- never handed on: 'P..' is not a clinic ID
            try:
                con.rollback()
                R._s1025_log("s1054 answer: %s" % type(ex).__name__)
            except Exception:                            # noqa: BLE001
                pass
            return 500, {"ok": False, "err": "Abhi nahi ho paya — dobara dabaiye." if not en else "Could not do it now — try again."}
    return _s1054_answer_before(con, u, body, en)


# The cards: a no-ID parchi row reads 'Parchi N · ID nahi' where an ID would be (each change only when its text is found once).
S1054_JS = (("STAFF", "<span class=\"sr\">ID '+esc(p.id)+' ", "<span class=\"sr\">'+(p.slip?esc(p.slip):'ID '+esc(p.id))+' "),
            ("STAFF", "(ID '+esc(CF.id)+')", "('+(CF.slip?esc(CF.slip):'ID '+esc(CF.id))+')"),
            ("STAFF", "CF={id:p.id,name:p.name,nox:p.nox};", "CF={id:p.id,name:p.name,nox:p.nox,slip:p.slip};"),
            ("OWNER", "<span class=\"s\">ID '+esc(p.id)+' ", "<span class=\"s\">'+(p.slip?esc(p.slip):'ID '+esc(p.id))+' "),
            ("OWNER", "File this photo on '+esc(CF.name)+' ('+esc(CF.id)+')?</b>",
             "File this photo on '+esc(CF.name)+' ('+(CF.slip?esc(CF.slip):esc(CF.id))+')?</b>"),
            ("OWNER", "CF={id:p.id,name:p.name,nox:p.nox};", "CF={id:p.id,name:p.name,nox:p.nox,slip:p.slip};"))
for _w, _a, _b in S1054_JS:
    if _w == "STAFF" and STAFF_PAGE.count(_a) == 1:
        STAFF_PAGE = STAFF_PAGE.replace(_a, _b)
    elif _w == "OWNER" and OWNER_PAGE.count(_a) == 1:
        OWNER_PAGE = OWNER_PAGE.replace(_a, _b)
