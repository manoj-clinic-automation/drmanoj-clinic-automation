

# ================================================================ S1049 (S588, 01-Dec-2026; his 15:36 on the live cards, the mock-up he passed at 15:45 --
# https://claude.ai/artifact/Pa1DLryXNyaVKmsRDv5J6c -- and his 15:43 "sachin, kusum etc are out-of-Docterz cases with only X-ray slips,
# add an option for them"): COMPACT CARDS THAT MEAN SOMETHING.
#  * Only X-ray studies are an X-ray: a parchi carrying only a procedure is never shown on an X-ray card. A card from Docterz alone says
#    "Docterz mein X-ray Rs .. . X-ray parchi nahi bani".
#  * Today's X-rays are not asked about (their photos come the next afternoon).
#  * A photo is shown only on strong proof: the file name names THIS patient and carries an ID one digit off his (his 11-Nov rule),
#    filed under that other ID -- or, for a parchi with only a name, a picture in X-ray check whose file name carries that name, no
#    clinic ID, from the X-ray day to 3 days after. Nothing else ("Shayad yeh photo" is gone).
#  * A parchi with only a name (an X-ray-only patient, not in Docterz): one tap "Sirf X-ray -- Docterz mein nahi" settles it; the
#    named pictures in X-ray check are marked with it (Free X-ray, linked in the answer's note). The ID box stays.
#  * A new patient's ID (today's or a recent day's parchi, Docterz not yet in) is a real ID (S1047, folded in, 3 days).
#  * The card is drawn compact, as on the mock-up. Answers post to CP/answer49: "Photo daal di" and "Sirf X-ray" here; every other
#    answer goes on to answer42 / the old answer exactly as before. Any fault: the S1042 card.
S1049_NEW_DAYS = 3

_s1049_real_before = _s1042_real


def _s1042_real(con, cid):                               # noqa: F811 -- S1049 (S1047 folded in): a new patient's ID is real
    if _s1049_real_before(con, cid):
        return True
    try:
        c = str(cid or "")
        if not re.fullmatch(r"\d{3,8}", c) or not c.strip("0"):
            return False
        lo = (dt.date.fromisoformat(_today()) - dt.timedelta(days=S1049_NEW_DAYS)).isoformat()
        for r in _rows(con, "SELECT DISTINCT day FROM slip WHERE clinic_id=? AND state='ok' AND day>=?", (c, lo)):
            if r["day"] and not _rows(con, "SELECT 1 FROM clinic_day_line WHERE business_date=? LIMIT 1", (r["day"],)):
                return True
    except Exception:                                    # noqa: BLE001
        return False
    return False


_s1049_check_items_before = check_items


def check_items(con):                                    # noqa: F811 -- S1049: today's X-rays are not asked about
    items = _s1049_check_items_before(con)
    try:
        t = _today()
        return [i for i in items if not (i.get("kind") == "xray_missing" and str(i.get("day") or "") >= t)]
    except Exception:                                    # noqa: BLE001
        return items


def _s1049_short(name):
    n = re.sub(r"\s+", " ", str(name or "X-ray")).strip()
    n = re.sub(r"\s*AP\s*&\s*Lateral\s*views?", " AP/Lat", n, flags=re.I)
    n = re.sub(r"\s*Lateral\s*views?", " Lat", n, flags=re.I)
    return re.sub(r"\s+", " ", n).strip()


def _s1049_xslips(con, day, cid):
    """The X-ray parchis of this patient-day: [{no, at, studies}] -- only parchis that carry an X-ray; a study's sides joined."""
    out = []
    for s in _rows(con, "SELECT id, slip_no, logged_at FROM slip WHERE day=? AND clinic_id=? AND series='xp' AND state='ok' ORDER BY id",
                   (day, cid)):
        groups, order = {}, []
        for it in _rows(con, "SELECT name, side FROM slip_item WHERE slip_id=? AND kind='xray' ORDER BY sort, id", (s["id"],)):
            n = _s1049_short(it["name"])
            if n not in groups:
                groups[n] = []
                order.append(n)
            sd = str(it["side"] or "").strip()
            if sd and sd not in groups[n]:
                groups[n].append(sd)
        if order:
            out.append({"no": s["slip_no"], "at": _s1042_hm(s["logged_at"]),
                        "studies": [n + (" (%s)" % ", ".join(groups[n]) if groups[n] else "") for n in order]})
    return out


def _s1049_shift(con, day, cid, xslips):
    sh = _s1042_shift(con, day, cid)
    if sh:
        return sh
    try:
        if xslips and xslips[0].get("at"):
            return "subah" if int(xslips[0]["at"][:2]) < 15 else "shaam"
    except (ValueError, TypeError):
        pass
    return ""


def _s1049_word_name(con, day, cid):
    """The name written for a parchi with no real ID: the word in the ID box when it is a name, else what the parchi saw."""
    w = str(cid or "").strip()
    if re.search(r"[A-Za-z]{3,}", w) and w.upper() not in ("NO", "NA", "NIL", "NONE"):
        return w.title()
    for s in _rows(con, "SELECT no_id_name, name_seen FROM slip WHERE day=? AND clinic_id=? AND series='xp' AND state='ok' ORDER BY id",
                   (day, cid)):
        n = (s.get("no_id_name") or s.get("name_seen") or "").strip()
        if n:
            return n.title()
    return ""


def s1049_photos(con, day, cid, name=""):
    """Only strong proof. A real ID: the photos his 11-Nov rule names (filed under a neighbouring ID). A parchi with only a name:
    pictures in X-ray check whose file name carries every word of that name and no clinic ID, from the X-ray day to 3 days after."""
    d0 = _s1042_day(day)
    if d0 is None:
        return []
    if _s1042_real(con, cid):
        try:
            return [p for p in _s1042_photos_all(con, day, cid) if p["kind"] == "filed" and p.get("strict")][:4]
        except Exception:                                # noqa: BLE001
            return []
    toks = _s1042_toks(name)
    if not toks:
        return []
    for k in range(0, 4):                                # a registered patient of those days carrying the name: never by name alone
        for c, n in _s1042_pool(con, (d0 + dt.timedelta(days=k)).isoformat()).items():
            if _s1042_real(con, c) and all(t in set(_s1042_words(n or _s1042_name(con, c))) for t in toks):
                return []
    ans = {a["key"][3:]: a["answer"] for a in _rows(con, "SELECT key, answer FROM record_check WHERE key LIKE 'xf:%'")}
    out = []
    for r in _rows(con, "SELECT src_id, orig_name, day, file_time FROM xray_filing WHERE state='check' ORDER BY src_id"):
        pd = _s1042_day(r["day"]) or _s1042_day(str(r["file_time"] or "")[:10])
        if pd is None or not 0 <= (pd - d0).days <= 3:
            continue
        fn = str(r["orig_name"] or "")
        if _s1042_nums(fn) or not all(t in set(_s1042_words(fn)) for t in toks):
            continue
        if ans.get(str(r["src_id"])) in ("not_xray", "id_fixed"):
            continue
        out.append({"kind": "parked", "ref": str(r["src_id"]), "fn": fn, "day": pd.isoformat(), "to": "", "why": "naam",
                    "strict": True, "free": ans.get(str(r["src_id"])) == "no_docterz"})
    return out[:3]


_s1042_photos_all = s1042_photos


def s1042_photos(con, day, cid, toks=None, cache=None):  # noqa: F811 -- S1049: the S1042 taps follow the strong-proof list only
    try:
        if _s1042_real(con, cid):
            return s1049_photos(con, day, cid)
        return [p for p in s1049_photos(con, day, cid, _s1049_word_name(con, day, cid)) if p["kind"] == "parked"]
    except Exception:                                    # noqa: BLE001
        return []


_s1049_detail_before = s1042_detail


def s1042_detail(con, i, u=None, cache=None):            # noqa: F811 -- S1049: what the compact card needs
    d = _s1049_detail_before(con, i, u, cache)
    if d is None or i.get("kind") != "xray_missing":
        return d
    try:
        cid, day = i.get("clinic_id", ""), i.get("day", "")
        real = _s1042_real(con, cid)
        xs = _s1049_xslips(con, day, cid)
        d.update({"v": 1049, "real": real, "xslips": xs, "shift": _s1049_shift(con, day, cid, xs),
                  "dz": [{"rs": _rs(x["amount_p"]) if x["amount_p"] else ""} for x in _s1042_docterz(con, day, cid)] if not xs else [],
                  "word": "" if real else _s1049_word_name(con, day, cid),
                  "mobile": _s1042_mobile(con, cid) if real else ""})
        d["photos"] = s1049_photos(con, day, cid, d["word"])
    except Exception:                                    # noqa: BLE001 -- the S1042 card
        d.pop("v", None)
    return d


def _s1049_mob(m):
    m = str(m or "")
    digits = re.sub(r"\D", "", m)
    if len(digits) == 10:
        return '<a class="m49" href="tel:+91%s">📞 %s %s</a>' % (digits, digits[:5], digits[5:])
    if m:
        return '<span class="m49">📞 xxxxxx%s</span>' % _esc(digits[-4:])
    return ""


def _s1049_btn(val, label, cls="b49"):
    return '<button name="a" value="%s" class="%s">%s</button>' % (_esc(val), cls, _esc(label))


S1049_DEFAULT = ('<button name="a" value="id_fixed" tabindex="-1" aria-hidden="true" '
                 'style="position:absolute;left:-9999px;width:1px;height:1px;overflow:hidden">.</button>')

S1049_CSS = ('<style>form.c49{background:#fff;border:1px solid #E5E8EC;border-radius:12px;padding:12px 14px;margin:0 0 12px;'
             'display:flex;flex-direction:column;gap:6px;position:relative}.c49 .h{display:flex;justify-content:space-between;gap:8px;'
             'align-items:baseline}.c49 .n{font-size:16px;font-weight:700}.c49 .age{font-size:12px;font-weight:700;color:#9C2A20;'
             'white-space:nowrap}.c49 .t{font-size:14px;line-height:1.4}.c49 .r{font-size:13px;color:#9C2A20;font-weight:600}'
             '.c49 .g{font-size:13px;color:#4B5563}.c49 .y{background:#FFF4D6;border-radius:9px;padding:8px 10px;font-size:14px;'
             'line-height:1.4}.c49 .row{display:flex;gap:8px;flex-wrap:wrap}.c49 .box{display:flex;gap:8px}.c49 .box input{flex:1;'
             'min-width:0;min-height:44px;border:2px solid #9CA3AF;border-radius:9px;padding:0 10px;font-size:16px}.m49{font-size:15px;'
             'color:#0F5E57;font-weight:600;text-decoration:none}.c49 button.b49,.c49 button.o49,.c49 button.l49{min-height:44px;'
             'padding:0 14px;border-radius:9px;font-size:14px;font-weight:600;cursor:pointer}.c49 button.b49{border:0;'
             'background:#0F5E57;color:#fff}.c49 button.o49{border:2px solid #0F5E57;background:#fff;color:#0F5E57}'
             '.c49 button.l49{border:0;background:#F0F2F4;color:#374151;font-weight:400}</style>')


def _s1049_head(title, i):
    return ('<div class="h"><span class="n">%s</span><span class="age">%d din</span></div>' % (_esc(title), _age(i.get("day"))))


def _s1049_xray_card(i, d):
    real, cid, day = d.get("real"), i.get("clinic_id", ""), i.get("day", "")
    when = _dmy(day)[:6] + ((" " + d["shift"]) if d.get("shift") else "")
    h = ['<input type="hidden" name="key" value="%s">' % _esc(i["key"])]
    if not real:
        h.append(S1049_DEFAULT)                          # Enter in the ID box = 'Lagayein', never another button
    title = ("%s · %s" % (cid, i.get("name") or "—")) if real else ("%s · ID nahi" % (d.get("word") or "Parchi"))
    h.append(_s1049_head(title, i))
    if real and d.get("mobile"):
        h.append(_s1049_mob(d["mobile"]))
    for s in d.get("xslips") or []:
        h.append('<div class="t"><b>X-ray hua</b> · %s · Parchi %s<br>%s</div>' % (
            _esc(when), _esc(s["no"]), _esc(" · ".join(s["studies"]))))
    if not d.get("xslips"):
        rs = " ".join(z["rs"] for z in (d.get("dz") or []) if z.get("rs"))
        h.append('<div class="t"><b>X-ray hua</b> · %s · Docterz mein X-ray%s<br>X-ray parchi nahi bani</div>' % (
            _esc(when), (" " + _esc(rs)) if rs else ""))
    if not real:
        h.append('<div class="g">Parchi par ID ki jagah: “%s”</div>' % _esc(cid))
    photos = d.get("photos") or []
    for p in photos:
        if p["kind"] == "filed":
            h.append('<div class="y"><b>Photo mil gayi</b> — galat ID <b>%s</b>%s par file hui thi.<br><span class="g">File ka naam: “%s” · %s'
                     '</span></div>' % (_esc(p["to"]), (" (" + _esc(p.get("to_name")) + ")") if p.get("to_name") else "",
                                        _esc(p["fn"]), _esc(_dmy(p["day"])[:6])))
            if d.get("can"):
                h.append('<div class="row">%s</div>' % _s1049_btn("pm:" + p["ref"], "Haan, yeh isi ki hai"))
        else:
            h.append('<div class="y"><b>Photo mil gayi</b> — “%s” · %s<br><span class="g">X-ray check mein rukhi hai</span></div>' % (
                _esc(p["fn"]), _esc(_dmy(p["day"])[:6])))
    if i.get("why"):
        h.append('<div class="g">%s</div>' % _esc(i["why"]))
    if real:
        if not photos:
            h.append('<div class="r">Photo nahi aayi</div>')
        h.append('<div class="row">%s%s%s</div>' % (_s1049_btn("uploaded", "Photo daal di"), _s1049_btn("not_done", "X-ray nahi hua", "o49"),
                                                   _s1049_btn("asked", "Baad mein", "l49")))
    else:
        h.append('<div class="row">%s</div>' % _s1049_btn("xray_only", "Sirf X-ray — Docterz mein nahi"))
        h.append('<div class="g">%s Docterz mein ho to ID likhiye:</div>' % (
            "Sirf X-ray dabane par photo isi parchi se jud jayegi." if photos else "Sirf X-ray dabane par parchi isi naam se band ho jayegi."))
        h.append('<div class="box"><input name="new_id" inputmode="numeric" placeholder="Sahi clinic ID" maxlength="8" '
                 'aria-label="Sahi clinic ID">%s</div>' % _s1049_btn("id_fixed", "Lagayein"))
        h.append('<div class="row">%s</div>' % _s1049_btn("not_done", "X-ray nahi hua", "o49"))
    return "".join(h)


def _s1049_lab_card(i, d):
    h = ['<input type="hidden" name="key" value="%s">' % _esc(i["key"]), S1049_DEFAULT,
         _s1049_head("Lab report · ID %s galat" % i.get("clinic_id", ""), i)]
    line = _dmy(i.get("day"))[:6]
    if d.get("lab_name"):
        line += " · Lab ne naam likha: <b>%s</b>" % _esc(d["lab_name"])
    h.append('<div class="t">%s</div>' % line)
    if d.get("copies", 1) > 1:
        h.append('<div class="g">%d copy aayi thi — ek hi report, ek jawab</div>' % d["copies"])
    h.append('<div class="box"><input name="new_id" inputmode="numeric" placeholder="Sahi clinic ID" maxlength="8" '
             'aria-label="Sahi clinic ID">%s</div>' % _s1049_btn("id_fixed", "Lagayein"))
    btns = []
    for c in (d.get("cands") or [])[:2]:
        h.append('<div class="g">Shayad: <b>%s · %s</b>%s · %s</div>' % (
            _esc(c["id"]), _esc(c.get("name") or "—"), (" · " + _s1049_mob(c["mobile"])) if c.get("mobile") else "", _esc(c["why"])))
        btns.append(_s1049_btn("pick:" + c["id"], "Haan, %s" % c["id"], "o49"))
    btns.append(_s1049_btn("id_ok", "ID sahi hai", "l49"))
    h.append('<div class="row">%s</div>' % "".join(btns))
    return "".join(h)


_s1049_old_item_html_before = _old_item_html


def _old_item_html(i):                                   # noqa: F811 -- S1049: the compact card
    d = i.get("s1042")
    try:
        if S1049_DOOR and d and i.get("kind") == "xray_missing" and d.get("v") == 1049:
            body = _s1049_xray_card(i, d)
        elif S1049_DOOR and d and i.get("kind") == "lab_id":
            body = _s1049_lab_card(i, d)
        else:
            return _s1049_old_item_html_before(i)
        return ((S1049_CSS if i.get("s1042_first") else "") +
                '<form class="ck c49" method="post" action="%s/answer49">%s</form>' % (CP, body))
    except Exception:                                    # noqa: BLE001 -- the S1042 card
        return _s1049_old_item_html_before(i)


ANS_EN["xray_only"] = "X-ray only, not in Docterz"
ANS_EN["uploaded"] = "photo uploaded"


def checks_answer49():
    """S1049's two answers -- 'Photo daal di' (as 'asked', noted; it comes back after REASK_DAYS if no photo) and 'Sirf X-ray --
    Docterz mein nahi' (a parchi with only a name: closed, its named pictures in X-ray check marked 'Free X-ray'); anything else goes
    on to answer42 exactly as before."""
    u, err = _check_gate()
    if err:
        return err
    a = (request.form.get("a") or "")[:40]
    key = (request.form.get("key") or "")[:80]
    if a not in ("uploaded", "xray_only") or not key.startswith("xm:"):
        return checks_answer42()
    con = _db()
    ensure(con)
    item = next((i for i in check_items(con) if i["key"] == key), None)
    if not item:
        return _s1042_done("Yeh pehle hi ho chuka hai.")
    who, now = _who(u), _stamp()
    real = _s1042_real(con, item["clinic_id"])
    if a == "uploaded" and not real:
        return _s1042_done("Is parchi par ID nahi — 'Sirf X-ray' ya sahi ID lagayein.")
    if a == "xray_only":
        try:
            ok_user = bool(_s757 is not None and (_s757._lab_ok(con, u) or _s757._doctor(u)))
        except Exception:                                # noqa: BLE001
            ok_user = False
        if not ok_user:
            return _s1042_done("Yeh Shavez / Doctor sahab ka kaam hai.")
    if a == "uploaded":
        con.execute("INSERT INTO record_check(key, kind, clinic_id, answer, note, answered_by, answered_at) VALUES (?,?,?,?,?,?,?) "
                    "ON CONFLICT(key) DO UPDATE SET answer=excluded.answer, note=excluded.note, answered_by=excluded.answered_by, "
                    "answered_at=excluded.answered_at", (key, "xray_missing", item["clinic_id"], "asked", "photo daal di", who, now))
        con.commit()
        return _s1042_done("Theek hai — photo aate hi yeh band ho jayega.")
    day, cid = item["day"], item["clinic_id"]
    if real:
        return _s1042_done("Is parchi par sahi ID hai — 'Photo daal di' ya 'X-ray nahi hua' dabaiye.")
    name = _s1049_word_name(con, day, cid)
    photos = s1049_photos(con, day, cid, name)
    for p in photos:
        old = _rows(con, "SELECT answer, note FROM record_check WHERE key=?", ("xf:" + p["ref"],))
        if old and old[0]["answer"] == "no_docterz":
            continue
        con.execute("INSERT INTO audit_log(table_name, row_id, action, before_json, after_json, by_whom, at) VALUES (?,?,?,?,?,?,?)",
                    ("record_check", 0, "s1049_xf_free", json.dumps({"key": "xf:" + p["ref"], "was": old[0] if old else None}),
                     json.dumps({"answer": "no_docterz", "for": key}), who, now))
        con.execute("INSERT INTO record_check(key, kind, clinic_id, answer, note, answered_by, answered_at) VALUES (?,?,?,?,?,?,?) "
                    "ON CONFLICT(key) DO UPDATE SET answer=excluded.answer, note=excluded.note, answered_by=excluded.answered_by, "
                    "answered_at=excluded.answered_at", ("xf:" + p["ref"], "xray_file", "", "no_docterz", "S1049: " + key, who, now))
    con.execute("INSERT INTO record_check(key, kind, clinic_id, answer, note, answered_by, answered_at) VALUES (?,?,?,?,?,?,?) "
                "ON CONFLICT(key) DO UPDATE SET answer=excluded.answer, note=excluded.note, answered_by=excluded.answered_by, "
                "answered_at=excluded.answered_at",
                (key, "xray_missing", cid, "xray_only", ("photos: " + ",".join(p["ref"] for p in photos)) if photos else "", who, now))
    con.commit()
    return _s1042_done("Ho gaya — sirf X-ray, Docterz mein nahi%s." % (" (photo jud gayi)" if photos else ""))


S1049_DOOR = False
try:
    bp.add_url_rule(CP + "/answer49", "s1049_answer", checks_answer49, methods=["POST"])
    S1049_DOOR = True
except Exception:                                        # noqa: BLE001 -- without the door the S1042 card stands
    S1049_DOOR = False
