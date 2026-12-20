#!/usr/bin/env python3
"""walk_s1502.py OLD_DIR NEW_DIR FIN_DIR FINANCE_DB SCRATCH -- S1502: the folded xray_film.py and xray_place.py answer exactly as the ones before.
Each pair runs alone among a copy of FIN_DIR's modules, on its own copy of the database, mounted in a test app as finance_app does; the same clock, the
same logins, the same made-up counts, slips and wasted films added. Every page, Excel, figure, post and table is compared. Counts only are printed."""
import contextlib, datetime as dt, glob, hashlib, io, json, os, re, shutil, sqlite3, subprocess, sys
sys.dont_write_bytecode = True


def digest(x):
    return hashlib.md5(json.dumps(x, default=lambda v: list(v) if isinstance(v, (sqlite3.Row, set)) else str(v), ensure_ascii=False, sort_keys=True).encode("utf-8", "replace")).hexdigest()


def worker(fin, db, tmp, outp):
    T = dt.date.fromisoformat(os.environ["S1502_DAY"])
    D = lambda n: (T - dt.timedelta(days=n)).isoformat()                  # noqa: E731
    os.environ.update(FINANCE_DB=db, FINANCE_DIR=fin, ASSETS_DB=os.path.join(tmp, "assets.db"), XRAYORDER_WA_STUB=os.path.join(tmp, "wa"), XRAYORDER_PUSH_STUB=os.path.join(tmp, "push"),
                      OWNER_SHEET_SEED_DIR=tmp, XRAYORDER_OFF=os.path.join(tmp, "off"))

    def clock(day, hm):
        for k in ("XRAYFILM_NOW", "CLINICLISTS_NOW", "SLIP_NOW", "XRAYORDER_NOW"):
            os.environ[k] = "%sT%s" % (day, hm)
    clock(D(0), "09:00:00")
    sys.path.insert(0, fin)
    from flask import Flask, g, jsonify, request
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    WHO = {"manoj": (["checker"], "doctor"), "bhawna": (["checker"], "doctor"), "shavez": (["maker"], "staff"), "alisha": (["maker"], "staff"), "walkin": (["maker"], "staff"), "nobody": ([], "")}

    def require(*roles, unit="slips"):
        u = request.headers.get("X-User", "")
        have, role = WHO.get(u, ([], ""))
        if not set(have) & set(roles):
            return None, (jsonify(ok=False, error="not_permitted"), 403)
        return {"user": u, "role": role, "roles": have}, None
    audits = []
    app = Flask("walk")
    app.testing = True
    mount = io.StringIO()
    with contextlib.redirect_stderr(mount):
        import xray_film as XF
        XF.init(app, lambda: con, require, lambda *a, **k: audits.append([str(x) for x in a[1:]] + [str(k)]), unit="slips")
        import xray_place as XP
        import clinic_lists as CL
        import owner_sheets as OS
        CL.init(app, lambda: con, require, None, unit="slips")
        OS.init(app, lambda: con, require, None)
    c = app.test_client()
    out, seen = {}, {}

    def case(name, fn):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            try:
                v = fn()
            except Exception as ex:
                v = ["raised", type(ex).__name__, str(ex)]
        assert name not in out, name
        out[name] = digest([v, "" if isinstance(v, list) and v[:1] == ["raised"] else err.getvalue()])     # a page that fails fails the same; its log may say one line more or less
        return v
    MARKS = {"hint": "Parchi ke hisaab se naya box", "hint en": "By the slips a new box has gone in", "waste card": "id='xf-waste'", "daily table": "id='xf-daily'", "machine check": "id='xf-check'", "worked out": "Worked out from",
             "box gone in": "A new box has likely gone in", "may be due": "Order may be due", "wasted line": "data-s1111w", "added": "added (a missing morning)", "twice": "times within a minute", "kharab": "kharab film",
             "wasted yours": "wasted (yours)", "order now": "Order now", "ticked": "form='cf' checked>", "gap": "class='gapc'", "check": "several days uncounted", "auto order": "Automatic orders — your settings"}

    def get(u, p):
        r = c.get(p, headers={"X-User": u})
        b = r.get_data()
        if r.status_code == 200 and "sheet" in (r.mimetype or ""):
            import zipfile
            z = zipfile.ZipFile(io.BytesIO(b))
            return [r.status_code, {n: z.read(n).decode("utf-8", "replace") for n in z.namelist()}]
        t = b.decode("utf-8", "replace")
        for k, m in MARKS.items():
            seen[k] = seen.get(k, 0) + (m in t)
        t = t.replace("Set on your X-rays &amp; procedures page &mdash; tap an X-ray there. <a href='/finance/clinic/sheets?kind=xray'>", "Set under X-rays › Prices &amp; films per X-ray &mdash; tap an X-ray there. <a href='/finance/slips/xray?tab=prices&amp;kind=xray'>")
        return [r.status_code, r.headers.get("Location", ""), t]

    def dump():
        con.commit()
        return [[t, [tuple(r) for r in con.execute("SELECT * FROM %s ORDER BY id" % t)]] for t in XF.TABLES] + [audits[-6:]]
    B, P = XF.BASE, XP.BASE
    case("the doors", lambda: sorted("%s %s" % (r.rule, sorted(r.methods)) for r in app.url_map.iter_rules()))
    case("the tables and words", lambda: [XF.TABLES, XF.WASTE_WHY, XF.WASTE_WHY_LABEL, XF.ROLES, XF.VERSION, XP.VERSION])
    get("manoj", B + "/log")                                              # the tables made

    def pages(tag, users=("manoj", "bhawna", "shavez", "nobody"), months=True):
        t0 = XF._today()
        ms = [t0.isoformat()[:7], XF.ym_shift(t0.isoformat()[:7], -1)] if months else [t0.isoformat()[:7]]
        for u in users:
            case("%s . %s . morning" % (tag, u), lambda: get(u, B + "/subah"))
            for m in ms:
                case("%s . %s . log %s" % (tag, u, m), lambda: get(u, B + "/log?m=" + m))
                case("%s . %s . log excel %s" % (tag, u, m), lambda: get(u, B + "/log.xlsx?m=" + m))
        for m in ms:
            case("%s . his film tab %s" % (tag, m), lambda: get("manoj", P + "?tab=film&m=" + m))
        case(tag + " . his today", lambda: get("manoj", P)); case(tag + " . his costs", lambda: get("manoj", P + "?tab=costs"))
        case(tag + " . the figures", lambda: [[XF.spans(con, t0), XF.log_spans(con, t0), XF.s1111_gapdays(con, ms[0], t0), XF.month_log(con, ms[0], t0), XF.daily(con, ms[0], t0), XF.late_count(con, t0)],
                                              [[XF.size_state(con, k, t0), XF.s1123_estimate(con, k, t0), XF._s1123_next(con, k, (t0 - dt.timedelta(days=3)).isoformat())] for k in XF.SIZE_KEYS]])
    # 1 . the record as it stands, nine mornings back
    for n in (0, 1, 2, 5, 9, 14, 20, 30, 44):
        clock(D(n), "09:00:00"); pages("as it stands, %d days back" % n, months=n in (0, 14))
    clock(D(0), "09:00:00")
    # 2 . a made-up world: the counts of the last days made again
    E = con.execute

    def count(day, a, b, hm="09:30:00", kind="count", note="", by="shavez", void=0, at=None):
        s = E("INSERT INTO xf_save (day, saved_at, saved_by, kind, note) VALUES (?,?,?,?,?)", (day, (at or day + " " + hm), by, kind, note)).lastrowid
        for k, v in (("8x10", a), ("11x14", b)):
            E("INSERT INTO xf_count (save_id, day, size, remaining, saved_at, saved_by, void) VALUES (?,?,?,?,?,?,?)", (s, day, k, v, (at or day + " " + hm), by, void))

    def slips(day, n8, n14, no=[800000]):
        st = XF.studies(con)
        one_ = {z: next((i for i, x in st.items() if x[0] == z and x[1] == 1), None) for z in XF.SIZE_KEYS}
        for z, n in (("8x10", n8), ("11x14", n14)):
            for _ in range(n):
                no[0] += 1
                s = E("INSERT INTO slip(series, slip_no, day, clinic_id, name_seen, state, logged_by, logged_at) VALUES ('xp',?,?,'970001','Aarav Walkone','ok','walk',?)", (no[0], day, day + " 10:00:00")).lastrowid
                E("INSERT INTO slip_item(slip_id, kind, service_id, name, side, price_p, sort) VALUES (?, 'xray', ?, 'walk study', '', 40000, 0)", (s, one_[z]))
    d0 = D(12)
    E("DELETE FROM xf_count WHERE day>=?", (d0,)); E("DELETE FROM xf_save WHERE day>=?", (d0,)); E("UPDATE slip SET state='void' WHERE series='xp' AND day>=?", (d0,))
    for n, a, b in ((12, 120, 90), (11, 110, 85), (10, 96, 85), (5, 30, 60), (4, 12, 41), (3, 140, 41), (2, 130, 20)):
        count(D(n), a, b, "11:40:00" if n in (11, 2) else "09:30:00")
    for n, a, b in ((12, 10, 5), (11, 12, 0), (10, 20, 8), (9, 20, 8), (8, 20, 9), (5, 16, 19), (4, 22, 0), (3, 10, 17), (2, 3, 1)):
        slips(D(n), a, b)
    for n, z, f, why, void in ((11, "8x10", 2, "jam", 0), (4, "8x10", 1, "newbox", 0), (3, "11x14", 4, "repeat", 0), (3, "8x10", 1, "other", 1), (36, "8x10", 3, "blank", 0)):
        E("INSERT INTO xf_waste (day, size, films, why, saved_at, saved_by, void, void_at, void_by) VALUES (?,?,?,?,?,'manoj',?,?,?)", (D(n), z, f, why, D(n) + " 20:00:00", void, (D(n) + " 20:05:00") if void else "", "manoj" if void else ""))
    con.commit()
    pages("made up")
    for nd in range(1, 80):                                                 # the worked-out figure says an order is due, the count does not yet
        E("INSERT INTO xf_setting (key, value, set_at, set_by) VALUES ('order.days',?,'x','walk')", (str(nd),))
        if any((XF.s1123_estimate(con, k, T) or {}).get("due") and not XF.size_state(con, k, T)["due"] for k in XF.SIZE_KEYS):
            con.commit(); pages("an order may be due", months=False); break
    E("INSERT INTO xf_setting (key, value, set_at, set_by) VALUES ('order.days','10','x','walk')"); con.commit()
    clock(D(1), "18:00:00"); pages("made up, the evening before", months=False); clock(D(0), "09:00:00")
    slips(D(2), 135, 6); con.commit(); pages("the slips ran past the box", months=False)
    for m in ("boxlow", "sure", "risen", "tick", "risenote", "blank", "bad", "over", "note", "notvoid", "nocount", "owner", "s1123exists", "s1123today", "s1123early", "s1123void", "s1123next", "none", "saved"):
        for u in ("manoj", "shavez"):
            q = "?msg=%s&what=8x10&v_8x10=140&v_11x14=5&nb_8x10=1&id=1" % m
            case("a message: %s, morning, %s" % (m, u), lambda: get(u, B + "/subah" + q)); case("a message: %s, log, %s" % (m, u), lambda: get(u, (P + "?tab=film&" if u == "manoj" else B + "/log?") + q[1:]))
    for w in ("contact", "settings", "study", "billsize", "billqty", "count", "waste", "x"):
        case("saved: " + w, lambda: [get("manoj", P + "?tab=film&msg=saved&what=" + w), get("bhawna", B + "/log?msg=saved&what=" + w)])
    case("saved costs", lambda: [get("manoj", P + "?tab=costs&msg=" + m) for m in ("saved", "bad", "same", "x")])
    case("the list and the other tabs", lambda: [get("manoj", P + "?tab=" + t) for t in ("list", "prices", "zzz")] + [get(u, B + "/list") for u in ("manoj", "shavez")] + [get("shavez", B + "/list.xlsx"), get("bhawna", P), get("shavez", B), get("manoj", B)])
    E("INSERT INTO xf_setting (key, value, set_at, set_by) VALUES ('order.days','40','x','walk')"); con.commit(); pages("an order is due", months=False)
    E("INSERT INTO xf_setting (key, value, set_at, set_by) VALUES ('order.days','10','x','walk')"); con.commit()

    # 3 . the posts, the tables after each
    def post(u, p, **f):
        n = len(audits)
        r = c.post(B + p, data=f, headers={"X-User": u})
        return [r.status_code, r.headers.get("Location", ""), audits[n:], dump()]
    for i, (u, p, f) in enumerate([
            ("shavez", "/subah", {"c_8x10": "", "c_11x14": "9"}), ("shavez", "/subah", {"c_8x10": "149", "c_11x14": "12"}), ("shavez", "/subah", {"c_8x10": "149", "c_11x14": "12", "newbox_8x10": "1"}),
            ("shavez", "/subah", {"c_8x10": "149", "c_11x14": "12", "newbox_8x10": "1", "sure_8x10": "1", "sure_11x14": "1"}), ("manoj", "/owner/count", {"day": D(2), "c_8x10": "128", "c_11x14": "20", "op": "edit", "note": "n"}),
            ("manoj", "/owner/count", {"day": D(4), "op": "void"}), ("manoj", "/owner/count", {"day": D(4), "op": "unvoid"}), ("manoj", "/owner/count", {"day": D(7), "op": "edit", "c_8x10": "50", "c_11x14": "70"}),
            ("manoj", "/owner/countadd", {"day": D(7), "c_8x10": "50", "c_11x14": "70"}), ("manoj", "/owner/countadd", {"day": D(7), "c_8x10": "50", "c_11x14": "70"}), ("manoj", "/owner/countadd", {"day": D(8), "c_8x10": "4", "c_11x14": "70"}),
            ("manoj", "/owner/countadd", {"day": D(0), "c_8x10": "4", "c_11x14": "70"}), ("shavez", "/owner/countadd", {"day": D(8), "c_8x10": "60", "c_11x14": "70"}),
            ("manoj", "/owner/waste", {"op": "add", "day": D(1), "size": "8x10", "films": "2", "why": "newbox"}), ("manoj", "/owner/waste", {"op": "add", "day": D(1), "size": "8x10", "films": "2", "why": "zzz"}),
            ("manoj", "/owner/waste", {"op": "void", "id": "1"}), ("bhawna", "/owner/waste", {"op": "void", "id": "2"}), ("manoj", "/owner/contact", {"op": "add", "name": "Walk", "role": "other"}), ("manoj", "/owner/settings", {"order_days": "12"})]):
        case("post %d %s %s" % (i, u, p), lambda: post(u, p, **f))
    count(D(0), 149, 12, at=D(0) + " 09:31:00"); count(D(0), 149, 12, at=D(0) + " 09:31:20"); con.commit()
    pages("after the posts")

    # 4 . a fault in each part
    def boom(*a, **k):
        raise RuntimeError("made-up fault")
    for name, mod, attr in (("the daily table", XF, "s1111_daily_html"), ("the wastage card", XF, "s1111_waste_card"), ("the saves", XF, "_s1111_saves_html"), ("the gap days", XF, "s1111_gapdays"), ("the Excel's first sheet", XF, "_s1111_sheet"),
                            ("the hints", XF, "s1128_hints"), ("the estimate", XF, "s1123_estimate"), ("the wastage by day", XF, "waste_by_day"), ("the wastage of a month", XF, "waste_sum"), ("the bar", XP, "_level"),
                            ("the film bills", XP, "film_bills"), ("the slips' films", XF, "slip_films")):
        keep = getattr(mod, attr); setattr(mod, attr, boom)
        pages("a fault in " + name, users=("manoj", "shavez"), months=False); setattr(mod, attr, keep)
    E("DELETE FROM xf_count"); E("DELETE FROM xf_save"); con.commit(); pages("no count at all", months=False)
    E("DROP TABLE xf_waste"); con.commit(); XF._schema_done = False; pages("the wastage table made again", months=False)
    case("the tables there after it", lambda: [tuple(r) for r in E("SELECT name, sql FROM sqlite_master WHERE name LIKE 'xf_%' ORDER BY name")])
    con.commit()
    json.dump(dict(out=out, seen=seen, mount=mount.getvalue()), open(outp, "w"))


if sys.argv[1] == "--worker":
    worker(*sys.argv[2:6])
    sys.exit(0)

OLD, NEW, FIN, DB, TMP = sys.argv[1:6]
TMP = os.path.abspath(TMP)
os.environ.setdefault("S1502_DAY", (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)).date().isoformat())


def copydb(src, dst):
    s = sqlite3.connect("file:%s?mode=ro" % os.path.abspath(src), uri=True); d = sqlite3.connect(dst)
    s.backup(d); d.close(); s.close(); os.chmod(dst, 0o600)


def run(name, src):
    d = os.path.join(TMP, name); fin = os.path.join(d, "fin"); tmp = os.path.join(d, "x")
    shutil.rmtree(d, ignore_errors=True); os.makedirs(fin); os.makedirs(tmp); os.chmod(d, 0o700)
    for e in ("py", "json", "html", "js", "sql"):
        for p in glob.glob(os.path.join(FIN, "*." + e)):
            if os.path.getsize(p) < 5e6:
                shutil.copy(p, fin)
    for f in ("xray_film.py", "xray_place.py"):
        shutil.copy(os.path.join(src, f), os.path.join(fin, f))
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
        print("FAIL a run did not finish: %s: %s" % (os.path.basename(d), open(os.path.join(d, "err.txt")).read()[-500:].replace("\n", " | ")))
        print("RESULT S1502 0"); sys.exit(1)
    shutil.rmtree(d, ignore_errors=True)
o, n = res
bad = [k for k in o["out"] if o["out"][k] != n["out"].get(k)] + [k for k in n["out"] if k not in o["out"]]
for k in bad[:int(os.environ.get("WALK_SHOW", "12"))]:
    print("FAIL " + k)
thin = sorted(k for k, v in o["seen"].items() if not v)
if thin:
    print("FAIL the made-up world is thin: never seen: " + ", ".join(thin)); bad.append("world")
if o["mount"] != n["mount"] or "NOT mounted" in n["mount"]:
    print("FAIL the mount: " + n["mount"][:200].replace("\n", " | ")); bad.append("mount")
print("   %d cases, old beside new: pages, Excel files, figures, posts and tables . seen: %s" % (len(o["out"]), ", ".join("%s %d" % kv for kv in sorted(o["seen"].items()))))
print("RESULT S1502 %s" % ("EQUAL" if not bad else "%d DIFFER" % len(bad)))
sys.exit(0 if not bad else 1)
