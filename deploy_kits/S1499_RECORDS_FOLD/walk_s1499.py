#!/usr/bin/env python3
"""walk_s1499.py OLD.py NEW.py FIN_DIR FINANCE_DB SCRATCH -- S1499: the folded records.py answers exactly as the one before it.
Each file runs alone, as records.py among a copy of FIN_DIR's modules, on its own copy of the database, with the same made-up patients, slips,
photos and reports added and the same clock; then every list, card, page, answer and table is compared. Nothing of a patient is printed: only
the names of the cases. Nothing is written outside SCRATCH."""
import contextlib, datetime as dt, glob, hashlib, io, json, os, re, shutil, sqlite3, subprocess, sys
sys.dont_write_bytecode = True


def digest(x):
    return hashlib.md5(json.dumps(x, default=str, ensure_ascii=False, sort_keys=True).encode("utf-8", "replace")).hexdigest()


def worker(fin, db, tmp, outp):
    T = dt.date.fromisoformat(os.environ["S1499_DAY"])
    off, stamp, stub = os.path.join(tmp, "S1359_OFF"), os.path.join(tmp, "mailbox.stamp"), os.path.join(tmp, "stub")
    os.makedirs(stub, exist_ok=True)
    os.environ.update(FINANCE_DB=db, FINANCE_DIR=fin, S1359_OFF=off, XRAY_MAILBOX_STAMP=stamp, RECORDS_DRIVE_STUB=stub, CALL_RULES_STORE=os.path.join(tmp, "none.db"),
                      RECORDS_WA_DIR=tmp, RECORDS_INBOX=os.path.join(tmp, "in"))

    def clock(d, hm="16:30:00"):
        os.environ["RECORDS_NOW"] = os.environ["SLIP_NOW"] = "%s %s" % (D(d), hm)

    def D(n):
        return (T - dt.timedelta(days=n)).isoformat()
    clock(0)
    sys.path.insert(0, fin)
    import records as R
    import check_screens as C
    import xray_match as X
    import patient_events as PE
    import aaj_floor
    import slip_log
    from flask import Flask
    from urllib.parse import unquote
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    R.xray_ensure(con); R.wa_ensure(con); X.ensure_replan(con)
    con.execute(R.S1032_DDL)
    # ------------------------------------------------------------ the made-up world
    E = con.execute
    E("INSERT OR REPLACE INTO record_setting(key, value, set_at) VALUES ('xray_chase_from', ?, '')", (D(60),))
    for k in ("xray_inbox_id", "xray_test_id", "xray_check_id"):
        E("INSERT OR REPLACE INTO record_setting(key, value, set_at) VALUES (?, ?, '')", (k, "S1499folder_" + k))
    E("DELETE FROM clinic_day_line WHERE business_date>=?", (D(1),))

    def pat(cid, name):
        E("INSERT OR REPLACE INTO patient_ref(clinic_id, name) VALUES (?,?)", (cid, name))
    for n, nm in ((1, "Aarav Walkone"), (2, "Bina Walktwo"), (3, "Chand Walkthree"), (4, "Dev Walkfour"), (5, "Esha Walkfive"), (6, "Farid Walksix"), (7, "Gita Walkseven"),
                  (8, "Hari Walkeight"), (10, "Ishwar Zedten"), (12, "Jaya Zedtwelve"), (20, "Kiran Zedtwenty"), (21, "Lata Zedone"), (22, "Mohan Zedtwo"), (23, "Nisha Zedthree"),
                  (42, "Omkar Zedfour"), (45, "Strictname Walkwala"), (46, "Otherone Fullaan"), (50, "Parked Pictureman")):
        pat("9700%02d" % n, nm)

    def slip(day, cid, at="10:00:00", name="", items=(("xray", "Knee AP & Lateral view", "R"),), _n=[900000]):
        _n[0] += 1
        c = E("INSERT INTO slip(series, slip_no, day, clinic_id, no_id_name, state, logged_by, logged_at) VALUES ('xp',?,?,?,?,'ok','walk',?)", (_n[0], day, cid, name, day + " " + at))
        for s, (k, n, side) in enumerate(items):
            E("INSERT INTO slip_item(slip_id, kind, name, side, price_p, sort) VALUES (?,?,?,?,50000,?)", (c.lastrowid, k, n, side, s))

    def order(day, cid, at="10:00:00"):
        E("INSERT INTO blood_order(day, clinic_id, name_seen, state, logged_by, logged_at) VALUES (?,?,'','ok','walk',?)", (day, cid, day + " " + at))

    def rfile(kind, day, cid, fn, drive="DRIVE", ref="", source="walk", note="", _n=[0]):
        _n[0] += 1
        return E("INSERT INTO record_file(clinic_id, kind, day, drive_id, file_name, source, source_ref, state, note, added_by, added_at) VALUES (?,?,?,?,?,?,?,'ok',?,'walk',?)",
                 (cid, kind, day, drive, fn, source, ref or "S1499-%d" % _n[0], note, day + " 12:00:00")).lastrowid

    def filing(sid, name, day, state, action, cid="", planned=3, new="", fid=None):
        E("INSERT INTO xray_filing(src_id, orig_name, file_time, action, clinic_id, day, new_name, state, verdict, planned_at, file_id) VALUES (?,?,?,?,?,?,?,?,'walk',?,?)",
          (sid, name, day + " 12:00:00", action, cid, day, new, state, D(planned) + " 09:00:00", fid))
    # blood: open . settled late by S1023 . settled at once . not late yet . old . asked again . settled by a moved PDF
    order(D(2), "970001"); order(D(20), "970002"); order(D(20), "970003"); order(D(0), "970004"); order(D(40), "970005"); order(D(9), "970006"); order(D(5), "970007")
    order(D(1), "970004", "18:00:00")
    E("INSERT INTO lab_report VALUES ('S1499L2','970002',?,'')", (D(8) + " 10:00:00",)); E("INSERT INTO lab_report VALUES ('S1499L3','970003',?,'')", (D(15) + " 10:00:00",))
    E("INSERT INTO lab_report VALUES ('S1499M','970008',?,'')", (D(4) + " 10:00:00",))
    rfile("blood", D(4), "970007", "x.pdf", ref="S1499M#1", source="lab_mail", note="moved from 970008 by walk")
    E("INSERT INTO record_check VALUES (?,'blood','970006','asked','','walk',?)", ("bo:%s:970006" % D(9), D(4) + " 10:00:00"))
    rfile("blood", D(4), "970001", "a.pdf", drive=""); rfile("blood", D(35), "970005", "b.pdf", drive="")
    for c, d, n in (("980001", 3, 2), ("980002", 3, 2), ("980003", 35, 1)):
        ids = [rfile("blood", D(d), c, "%s · %s · GITA WALKSEVEN · Blood Report.pdf" % (D(d), c)) for _ in range(n)]
        if c == "980002":
            E("INSERT INTO record_check VALUES (?,'lab_id','980002','id_ok','','walk',?)", ("lu:%d" % ids[1], D(1)))
    # X-rays with no photo: real . old . before the cut-off . today . a name only . zeros . a new patient . Docterz alone . with a procedure
    slip(D(3), "970020"); slip(D(45), "970021"); slip(D(70), "970022"); slip(D(0), "970023", "08:00:00"); slip(D(4), "KUSUMT", name="Kusum Testwali")
    slip(D(6), "0000", name="Ramwati Noone"); slip(D(1), "970030", "09:00:00"); slip(D(3), "970020", items=(("proc", "Plaster", ""), ("xray", "Chest PA view", "")))
    E("INSERT INTO clinic_day_line(business_date, section, sn, patient, clinic_id, amount_p, shift) VALUES (?,'xray',99001,'Omkar Zedfour','970042',40000,'Evening')", (D(5),))
    # a photo filed one digit off
    slip(D(5), "970045"); f = rfile("xray", D(4), "970046", "y.jpg"); filing("S1499STRICTxx", "Strictname Walkwala 970046.jpg", D(4), "done", "file", "970046", fid=f)
    # parked pictures: a name on a slip day (S752) . an ID one digit off . the name-only slip's
    slip(D(7), "970050"); slip(D(7), "970010"); filing("S1499PARKnamexx", "parked pictureman.jpg", D(7), "check", "check"); filing("S1499PARKoffxxx", "970011.jpg", D(7), "check", "check")
    filing("S1499PARKkusumx", "kusum testwali knee.jpg", D(4), "check", "check"); filing("S1499GIVENxxxxx", "given.jpg", D(7), "check", "check")
    E("INSERT INTO record_check VALUES ('xf:S1499GIVENxxxxx','xray_file','970012','id_fixed','970012','walk',?)", (D(1),))
    # stuck filings, by what the system found
    for sid, oc, at, seen in (("S1499STUCKnone", None, 0, 0), ("S1499STUCKnowh", "nowhere", 1, 0), ("S1499STUCKinbx", "inbox", 1, 0), ("S1499STUCKoldl", "nowhere", 5, 0), ("S1499STUCKseen", "nowhere", 1, 1),
                              ("S1499STUCKxxxx", "strange", 1, 0)):
        filing(sid, sid[10:] + ".jpg", D(6), "planned", "file", "970012", planned=4, new=sid + "_new.jpg")
        E("INSERT INTO xray_replan VALUES (?,?,'')", (sid, D(3) + " 10:00:00"))
        if oc:
            E("INSERT INTO xray_settle VALUES (?,?,'',?)", (sid, oc, D(at) + " 10:00:00"))
        if seen:
            E("INSERT INTO record_check VALUES (?,'xray_stuck','970012','seen','','shavez',?)", ("xs:" + sid, D(1) + " 11:00:00"))
    filing("S1499REPLANonce", "once.jpg", D(3), "planned", "file", "970012", planned=2, new="once_new.jpg")
    filing("S1499VANISHEDxx", "vanished.jpg", D(3), "check", "check")
    E("INSERT INTO record_wa(msg_id, received_at, mtype, last4, suggest, state) VALUES ('S1499WA', ?, 'image', '0000', '970001', 'saved')", (D(2) + " 10:00:00",))
    con.commit()
    json.dump([dict(id="S1499INBOXnewxx", name="970020 Kiran Zedtwenty.jpg", mimeType="image/jpeg", createdTime=D(3) + "T06:00:00Z", modifiedTime=D(3) + "T06:00:00Z", size="1000")],
              open(os.path.join(stub, "list_S1499folder_xray_inbox_id.json"), "w"))
    json.dump([dict(id=s, name=n, mimeType="image/jpeg", createdTime=D(7) + "T06:00:00Z", modifiedTime=D(7) + "T06:00:00Z", size="1000") for s, n in
               (("S1499PARKnamexx", "parked pictureman.jpg"), ("S1499PARKoffxxx", "970011.jpg"), ("S1499PARKkusumx", "kusum testwali knee.jpg"), ("S1499GIVENxxxxx", "given.jpg"))],
              open(os.path.join(stub, "list_S1499folder_xray_check_id.json"), "w"))

    USERS = [dict(user="manoj", role="checker", roles=["checker"]), dict(user="bhawna", role="checker", roles=["checker"]), dict(user="shavez", role="maker", roles=["maker"]),
             dict(user="reception", role="maker", roles=["maker"]), dict(user="walkdoc", role="doctor", roles=["checker"]), {}]
    ME = {"u": USERS[0]}

    def require(*roles, **kw):
        u = ME["u"]
        ok = u.get("user") == "manoj" if kw.get("unit") == "packs" else bool(set(u.get("roles") or []) & set(roles))
        return (u, None) if ok else (None, ("no", 403))
    R._require = require
    R._db = lambda: con
    out, kinds, TAGS = {}, {}, set()

    def case(name, fn):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            try:
                v = fn()
            except Exception as ex:
                v = ["raised", type(ex).__name__, str(ex)]
        assert name not in out, name
        out[name] = digest([v, re.sub(r":\d+\b", ":0", err.getvalue())])      # a log line's own line number moves with the file
        return v
    app = Flask("walk")
    app.register_blueprint(R.bp)

    def everything(tag):
        items = case(tag + " . check_items", lambda: R.check_items(con))
        if not isinstance(items, list) or (items and items[0] == "raised"):
            items = []
        for i in items:
            kinds[i["kind"]] = kinds.get(i["kind"], 0) + 1
        for u in USERS:
            ME["u"] = u
            who = tag + " . " + (u.get("user") or "nobody")
            fl = case(who + " . floor", lambda: R._floor_items(con, u, items))
            if not isinstance(fl, list) or (fl and fl[0] == "raised"):
                fl = []

            def cards():
                h, cache = [], {}
                for n, i in enumerate(fl):
                    h.append(R._old_item_html(i))
                    d = R.s1042_detail(con, dict(i), u, cache)
                    h.append(d); j = dict(i, s1042=d, s1042_first=(n == 0)); h.append(R._old_item_html(j))
                    if d:
                        e = dict(d); e.pop("v", None); h.append(R._old_item_html(dict(j, s1042=e)))
                return h
            case(who + " . cards", cards)
            if u:
                with app.test_request_context(R.CP):
                    case(who + " . page", lambda: re.sub(r"\s+", " ", (lambda r: r.get_data(as_text=True) if hasattr(r, "get_data") else str(r))(R.checks_page())))
                with app.test_request_context(R.CP + "?list=1&ok=x"):
                    case(who + " . old list", lambda: str(R.checks_page()))
        ME["u"] = USERS[0]
        case(tag + " . the doctors' line", lambda: R._check_line_html(con))

    # 1 . the clock: twelve moments of the last eighty days
    for d, hm in ((0, "07:30:00"), (0, "16:30:00"), (0, "23:59:30"), (1, "11:30:00"), (3, "15:05:00"), (7, "18:00:00"), (12, "09:00:00"), (20, "16:00:00"), (30, "12:00:00"), (45, "16:00:00"), (60, "10:00:00"), (80, "10:00:00")):
        clock(d, hm); everything("the clock %d days back, %s" % (d, hm[:5]))
    clock(0)

    # 2 . a fault, or a switch, in each part
    def boom(*a, **k):
        raise RuntimeError("made-up fault")
    import types
    FA = [("the X-ray match fails", R, "s1025_match", boom), ("the stuck list fails", X, "filing_rows", boom), ("the outcomes fail", R, "s1032_outcomes", boom), ("who is a lab login: fault", C, "_lab_ok", boom),
          ("who is a doctor: fault", C, "_doctor", boom), ("no check_screens", R, "_s757", None), ("the floor fails", aaj_floor, "floor_for", boom), ("a floor ten days back", aaj_floor, "floor_for", lambda *a, **k: D(10)),
          ("a floor fifty days back", aaj_floor, "floor_for", lambda *a, **k: D(50)), ("no floor", aaj_floor, "floor_for", lambda *a, **k: None),
          ("no S1042 door", R, "S1042_DOOR", False), ("no S1049 door", R, "S1049_DOOR", False), ("the lab copies fail", R, "_s1042_lab_group", boom), ("the compact X-ray card fails", R, "_s1049_xray_card", boom),
          ("the compact lab card fails", R, "_s1049_lab_card", boom), ("the S1042 lines fail", R, "_s1042_extra_html", boom), ("the X-ray slips fail", R, "_s1049_xslips", boom), ("the photos fail", R, "s1049_photos", boom),
          ("the cut-off fails", R, "s1035_chase_from", boom), ("no cut-off", R, "s1035_chase_from", lambda c: ""), ("a cut-off ten days back", R, "s1035_chase_from", lambda c: D(10)), ("the likely ID fails", R, "_s752_suggest", boom),
          ("the due rule fails", slip_log, "blood_due", boom), ("the settle fails", R, "s1023_settle", boom), ("Docterz fails", R, "_s1042_docterz", boom), ("lab logins set", C, "LAB_LOGINS", ("reception",))]
    for name, mod, attr, val in FA:
        keep = getattr(mod, attr); setattr(mod, attr, val)
        everything(name); setattr(mod, attr, keep)
    both = R.S1049_DOOR, R.S1042_DOOR
    R.S1049_DOOR = R.S1042_DOOR = False; everything("no door at all"); R.S1049_DOOR, R.S1042_DOOR = both
    open(off, "w").close(); everything("the WhatsApp list back"); os.remove(off)

    # 3 . the small readers
    ids = ["970001", "970030", "970045", "980001", "0000", "", None, "KUSUMT", "97", "970023", "999999999"] + [r[0] for r in E("SELECT clinic_id FROM patient_ref ORDER BY id DESC LIMIT 40")]
    case("who is a real patient", lambda: [R._s1042_real(con, c) for c in ids])
    xm = [(i["day"], i["clinic_id"]) for i in R.check_items(con) if i["kind"] == "xray_missing"] + [(D(5), "970045"), ("x", "1")]
    case("the photos, all", lambda: [R._s1042_photos_all(con, d, c) for d, c in xm]); case("the photos, strong proof", lambda: [R.s1042_photos(con, d, c) for d, c in xm])
    case("the moves his rule settles", lambda: R.s1042_strict(con)); case("the constants", lambda: [R.BLOOD_WAIT_DAYS, R.ANS, R.ANS_EN, R.S1042_DOOR, R.S1049_DOOR])
    case("the doors", lambda: sorted("%s %s %s" % (r.rule, r.endpoint, sorted(r.methods)) for r in app.url_map.iter_rules()))

    # 4 . the patient page
    phys = [r[0] for r in E("SELECT DISTINCT p.clinic_id FROM physio_patient p JOIN physio_course c ON c.patient_id=p.id JOIN physio_session s ON s.course_id=c.id WHERE p.clinic_id<>'' ORDER BY 1 LIMIT 12")] \
        if {"physio_patient", "physio_course", "physio_session"} <= R._tables(con) else []
    some = ["970001", "970020", "970045", "970007"] + [r[0] for r in E("SELECT clinic_id FROM record_file WHERE state='ok' GROUP BY 1 ORDER BY COUNT(*) DESC, 1 LIMIT 25")]
    chips = 0
    with app.test_request_context(R.P):
        for c in phys + some:
            h = case("patient page %d" % len([k for k in out if k.startswith("patient page")]), lambda: R._patient_html(con, c))
            chips += "physio session" in str(h)
        for name, attr in (("the reader fails", "events"), ("the physio days fail", "s1071_sessions")):
            keep = getattr(PE, attr); setattr(PE, attr, boom)
            case("patient pages, " + name, lambda: [R._patient_html(con, c) for c in phys[:3] + some[:4]]); setattr(PE, attr, keep)
        keep, R._shell = R._shell, lambda *a, **k: ("x",)
        case("patient pages, not words but an answer", lambda: R._patient_html(con, "970001")); R._shell = keep

    # 5 . the filing run
    def dump():
        con.commit()
        return [[t, [tuple(r) for r in E("SELECT * FROM %s ORDER BY 1" % t)]] for t in ("xray_filing", "xray_replan", "record_check", "record_file", "lab_report", "slip", "record_wa", "xray_settle")
                ] + [[tuple(r) for r in E("SELECT table_name, row_id, action, before_json, after_json, by_whom, at FROM audit_log WHERE at>=? ORDER BY id", (D(0),))]]
    case("the tables before the filing run", dump)
    keep = R.s1025_replan; R.s1025_replan = boom
    case("the filing run, its re-plan fails", lambda: [R.xray_actions(con), os.path.exists(stamp), dump()]); R.s1025_replan = keep
    if os.path.exists(stamp):
        os.remove(stamp)
    keep, R.XRAY_BATCH = R.XRAY_BATCH, 2
    case("the filing run, a batch of two", lambda: [R.xray_actions(con), open(stamp).read(), dump()]); R.XRAY_BATCH = keep
    case("the filing run", lambda: [R.xray_actions(con), open(stamp).read(), dump()])
    keep, R.S1032_STAMP = R.S1032_STAMP, os.path.join(tmp, "no", "where")
    case("the filing run, no stamp", lambda: [R.xray_actions(con), dump()]); R.S1032_STAMP = keep

    # 6 . the answers, each door
    DO = {"answer": R.checks_answer, "answer42": R.checks_answer42, "answer49": R.checks_answer49}

    def post(door, u, **form):
        ME["u"] = u
        with app.test_request_context(R.CP + "/" + door, method="POST", data=form):
            r = DO[door]()
        return [getattr(r, "status_code", 0), unquote(getattr(r, "headers", {}).get("Location", ""))]
    SH, RC = USERS[2], USERS[3]
    key = lambda kind, cid: next((i["key"] for i in R.check_items(con) if i["kind"] == kind and i["clinic_id"] == cid), "none")
    plan = [("answer", SH, "blood", "970001", dict(a="asked")), ("answer", RC, "no_pdf", "970001", dict(a="not_needed")), ("answer42", SH, "lab_id", "980003", dict(a="pick:970007")), ("answer42", SH, "lab_id", "980003", dict(a="pick:970007")),
            ("answer49", SH, "lab_id", "980001", dict(a="id_fixed", new_id="970007")), ("answer49", SH, "xray_missing", "970020", dict(a="uploaded")), ("answer49", SH, "xray_missing", "970021", dict(a="not_done")),
            ("answer49", RC, "xray_missing", "KUSUMT", dict(a="xray_only")), ("answer49", SH, "xray_missing", "KUSUMT", dict(a="xray_only")), ("answer49", SH, "xray_missing", "970045", dict(a="pm:")),
            ("answer49", SH, "xray_missing", "0000", dict(a="uploaded")), ("answer49", SH, "xray_missing", "0000", dict(a="id_fixed", new_id="970022")), ("answer49", SH, "xray_missing", "970030", dict(a="asked")),
            ("answer", SH, "xray_stuck", "970012", dict(a="seen")), ("answer", SH, "xray_stuck", "970012", dict(a="wrong")), ("answer49", SH, "xray_missing", "970042", dict(a="xray_only"))]
    done = 0
    for n, (door, u, kind, cid, form) in enumerate(plan):
        k = key(kind, cid)
        done += k != "none"
        if form["a"] == "pm:":
            p = R.s1042_photos(con, k.split(":")[1] if k != "none" else D(5), cid)
            form["a"] = "pm:" + (p[0]["ref"] if p else "0")
        case("answer %d (%s, %s)" % (n, kind, form["a"].split(":")[0]), lambda: [post(door, u, key=k, **form), dump()])
    ME["u"] = USERS[0]
    everything("after the answers")
    E("UPDATE xray_filing SET planned_at=? WHERE state='planned'", (D(3) + " 09:00:00",)); E("DELETE FROM xray_replan"); con.commit()
    keep, R.XRAY_BATCH = R.XRAY_BATCH, 1
    case("the filing run, a batch of one, all planned long ago", lambda: [R.xray_actions(con), dump()]); R.XRAY_BATCH = keep
    json.dump(dict(out=out, kinds=kinds, chips=chips, done=done, plan=len(plan)), open(outp, "w"))


if sys.argv[1] == "--worker":
    worker(*sys.argv[2:6])
    sys.exit(0)

OLD, NEW, FIN, DB, TMP = sys.argv[1:6]
TMP = os.path.abspath(TMP)
os.environ.setdefault("S1499_DAY", (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)).date().isoformat())


def copydb(src, dst):
    s = sqlite3.connect("file:%s?mode=ro" % os.path.abspath(src), uri=True); d = sqlite3.connect(dst)
    s.backup(d); d.close(); s.close(); os.chmod(dst, 0o600)


def run(name, rec):
    d = os.path.join(TMP, name); fin = os.path.join(d, "fin"); tmp = os.path.join(d, "x")
    shutil.rmtree(d, ignore_errors=True); os.makedirs(fin); os.makedirs(tmp); os.chmod(d, 0o700)
    for e in ("py", "json", "html", "js", "sql"):
        for p in glob.glob(os.path.join(FIN, "*." + e)):
            if os.path.basename(p) != "records.py" and os.path.getsize(p) < 5e6:
                shutil.copy(p, fin)
    shutil.copy(rec, os.path.join(fin, "records.py"))
    copydb(DB, os.path.join(d, "f.db"))
    return subprocess.Popen([sys.executable, "-B", "-W", "ignore", os.path.abspath(__file__), "--worker", fin, os.path.join(d, "f.db"), tmp, os.path.join(d, "out.json")], cwd=tmp,
                            stdout=subprocess.DEVNULL, stderr=open(os.path.join(d, "err.txt"), "w")), d


jobs = [run("old", OLD)]
jobs[0][0].wait() if os.environ.get("WALK_ONE") else None
jobs.append(run("new", NEW))
res = []
for p, d in jobs:
    p.wait()
    try:
        res.append(json.load(open(os.path.join(d, "out.json"))))
    except Exception:
        print("FAIL a run did not finish: %s: %s" % (os.path.basename(d), open(os.path.join(d, "err.txt")).read()[-400:].replace("\n", " | ")))
        print("RESULT S1499 0"); sys.exit(1)
    shutil.rmtree(d, ignore_errors=True)
o, n = res
bad = [k for k in o["out"] if o["out"][k] != n["out"].get(k)] + [k for k in n["out"] if k not in o["out"]]
for k in bad[:12]:
    print("FAIL " + k)
WANT = {"blood", "no_pdf", "lab_id", "xray_file", "xray_missing", "xray_stuck", "check_error", "wa"}
miss = sorted(WANT - set(o["kinds"]))
if miss or o["done"] < 14:
    print("FAIL the made-up world is thin: no %s . %d of %d answers met their card" % (", ".join(miss) or "kind missing", o["done"], o["plan"])); bad.append("world")
print("   %d cases, old beside new: lists, cards, pages, answers and tables . cards seen: %s . patient pages with a physio chip %d . answers %d" % (
    len(o["out"]), ", ".join("%s %d" % kv for kv in sorted(o["kinds"].items())), o["chips"], o["done"]))
print("RESULT S1499 %s" % ("EQUAL" if not bad else "%d DIFFER" % len(bad)))
sys.exit(0 if not bad else 1)
