#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1527.py -- kit S1527_CHECKS_SLIPS_DAY_FOLD's proof (on COPIES; D656: the device VM or the server's [3/5]).
  walk_s1527.py <dir holding the three files> <finance dir> <finance.db> <out.json>
      loads slip_log, records (-> check_screens) and day_check from the first dir (the rest of /root/finance from the second) in a bare
      Flask app with made-up logins, the clock pinned; on its own copy of the database: every GET door of the three (and records') for
      the doctor, a desk login and a viewer, the day check of the last 45 days read directly with its cards in both languages, the
      pending lists, the no-ID matches for the held reports' names, the photo pick lists, then the writes (the auto rules, the check
      answers in their 'check' form, an ID correction refused for letters) -- each answer's md5, and every table's rows after.
  walk_s1527.py --compare <old dir> <new dir> <finance dir> <finance.db> <scratch>   -> 'RESULT S1527 EQUAL' or 'RESULT S1527 DIFFER ...'
Prints counts only; never a row."""
import datetime as _dtm, hashlib, json, os, shutil, sqlite3, subprocess, sys, tempfile
if sys.argv[1] == "--compare":
    OLD, NEW, FD, DBF, SC = sys.argv[2:7]
    SNAP = os.path.join(SC, "w1527_snap.db")                            # ONE copy for both sides: the live database moves while the clinic works
    _a, _b = sqlite3.connect("file:%s?mode=ro" % DBF, uri=True), sqlite3.connect(SNAP)
    _a.backup(_b); _b.close(); _a.close()
    outs = []
    for side in (OLD, NEW):
        o = os.path.join(SC, "w1527_%d.json" % len(outs))
        r = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), side, FD, SNAP, o], capture_output=True, text=True, timeout=900)
        print("   %s: %s" % ("old" if side == OLD else "new", (r.stdout.strip().splitlines() or ["(nothing) " + r.stderr[-200:]])[-1][:140]))
        outs.append(open(o).read() if os.path.exists(o) else "missing")
    os.remove(SNAP)
    if outs[0] == outs[1] and outs[0] != "missing":
        print("RESULT S1527 EQUAL")
    else:
        a, b = (json.loads(x) if x != "missing" else {} for x in outs)
        print("RESULT S1527 DIFFER " + " ".join(sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k)))[:200])
    sys.exit(0)

THREE, FIN, SRC, OUT = sys.argv[1:5]
CLOCK = os.environ.get("W1527_CLOCK", "2026-12-20T19:30:00")
FROZEN = _dtm.datetime.fromisoformat(CLOCK)


class _FDT(_dtm.datetime):
    @classmethod
    def now(cls, tz=None):
        return cls.fromisoformat(CLOCK) if tz is None else cls.fromisoformat(CLOCK).replace(tzinfo=tz)

    @classmethod
    def utcnow(cls):
        return cls.fromisoformat(CLOCK) - _dtm.timedelta(hours=5, minutes=30)

    @classmethod
    def today(cls):
        return cls.fromisoformat(CLOCK)


class _FD(_dtm.date):
    @classmethod
    def today(cls):
        return cls.fromisoformat(CLOCK[:10])


_dtm.datetime, _dtm.date = _FDT, _FD                                   # every module's dt.datetime.now() / dt.date.today() reads the pinned clock
os.environ["SLIP_NOW"] = os.environ["RECORDS_NOW"] = CLOCK
TMP = tempfile.mkdtemp(prefix="w1527_")
DB = os.path.join(TMP, "finance.db")
_s, _d = sqlite3.connect("file:%s?mode=ro" % SRC, uri=True), sqlite3.connect(DB)
_s.backup(_d); _d.close(); _s.close()
ROOT = os.path.dirname(os.path.abspath(FIN.rstrip("/")))
sys.path[:0] = [THREE, FIN, os.path.join(ROOT, "shared"), os.path.join(ROOT, "marg_ingest")]
from flask import Flask, g                                              # noqa: E402
import slip_log as SL                                                   # noqa: E402
import records as REC                                                   # noqa: E402
import day_check as DC                                                  # noqa: E402
import check_screens as CS                                              # noqa: E402

app = Flask("w1527"); app.secret_key = "w"
WHO = {"manoj": ["checker"], "shavez": ["maker"], "shivani": ["maker"], "bhawna": ["viewer"]}
cur = {"u": "manoj"}


def db_get():
    if "c" not in g:
        g.c = sqlite3.connect(DB, timeout=10); g.c.row_factory = sqlite3.Row
    return g.c


@app.teardown_appcontext
def _close(_e):
    c = g.pop("c", None)
    if c is not None:
        c.commit(); c.close()


def req(*roles, unit=None):
    r = WHO.get(cur["u"], [])
    if not any(x in r for x in roles):
        return None, ("no", 403)
    return {"user": cur["u"], "roles": r, "unit": unit}, None


def aud(*a, **k):
    pass


SL.init(app, db_get, req, aud, unit="slips")
REC.init(app, db_get, req, aud, unit="records")
DC.init(app, db_get, req, aud, unit="clinic")
C = app.test_client()
res = {"routes": sorted("%s %s" % (r.rule, r.endpoint) for r in app.url_map.iter_rules())}


def h(x):
    if not isinstance(x, (str, bytes)):
        x = json.dumps(x, default=str, sort_keys=True)
    return hashlib.md5(x.encode("utf-8") if isinstance(x, str) else x).hexdigest()


def keep(k, fn):
    try:
        res[k] = h(fn())
    except Exception as e:                                              # noqa: BLE001 -- a fault is an answer too
        res[k] = "ERR " + type(e).__name__ + " " + str(e)[:80]


con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
# made-up rows (W1527): a no-ID X-ray parchi and a parked photo of the same made-up name on the newest parked photo's day, so S1054's
# pick list, its 'P<slip>' answer and its auto rule have something to do; nothing real is changed (this copy only)
MADE = {}
try:
    r0 = con.execute("SELECT * FROM xray_filing WHERE state='check' AND day<? AND day>=? ORDER BY day DESC, src_id LIMIT 1",
                     (CLOCK[:10], (FROZEN.date() - _dtm.timedelta(days=20)).isoformat())).fetchone()
    if r0 is not None:
        dd = r0["day"]
        sid = con.execute("INSERT INTO slip(series, slip_no, day, clinic_id, no_id_name, state, logged_by, logged_at, updated_by, updated_at) "
                          "VALUES ('xp', 999901, ?, '', 'WZQX PLOVTRAN', 'ok', 'w1527', ?, 'w1527', ?)", (dd, CLOCK.replace("T", " "), CLOCK.replace("T", " "))).lastrowid
        con.execute("INSERT INTO slip_item(slip_id, kind, name, price_p) VALUES (?, 'xray', 'W1527 made-up X-ray', 40000)", (sid,))
        cols = [k for k in r0.keys()]
        row = dict(r0); row.update(src_id="w1527src", orig_name="WZQX PLOVTRAN.jpg", clinic_id="", file_id=None)
        con.execute("INSERT INTO xray_filing(%s) VALUES (%s)" % (",".join(cols), ",".join("?" * len(cols))), [row[k] for k in cols])
        MADE = dict(slip=sid, src="w1527src")
        try:                                                            # the film read: its own day, no ID printed
            fc = [r[1] for r in con.execute("PRAGMA table_info(xray_filmdate)")]
            if fc:
                vals = {k: "" for k in fc}; vals.update(src_id="w1527src", dates=json.dumps([dd]), ids="[]")
                con.execute("INSERT INTO xray_filmdate(%s) VALUES (%s)" % (",".join(fc), ",".join("?" * len(fc))), [vals[k] for k in fc])
        except Exception as e:                                          # noqa: BLE001
            print("film row not added: %s" % type(e).__name__)
    ago = lambda n: (FROZEN.date() - _dtm.timedelta(days=n)).isoformat()                                     # noqa: E731
    real = [r[0] for r in con.execute("SELECT DISTINCT clinic_id FROM slip WHERE state='ok' AND clinic_id GLOB '[0-9]*' AND day>=? ORDER BY day DESC LIMIT 3", (ago(10),))]
    MADE["cids"] = real
    for n_, oc in ((20, "lab_missed"), (5, "lab_missed"), (18, "")):  # a missed report older than 14 days leaves the list (S1023); a newer one stays
        con.execute("INSERT INTO blood_order(day, clinic_id, name_seen, state, outcome, outcome_by, outcome_at, logged_by, logged_at) "
                    "VALUES (?, ?, 'W1527 MADE UP', 'ok', ?, 'w1527', ?, 'w1527', ?)", (ago(n_), "99999%d" % n_, oc, ago(n_) + " 12:00:00", ago(n_) + " 10:00:00"))
    try:                                                                # a made-up patient on the desk yesterday (S1468), with an X-ray two days ago (S1029)
        pc = [r[1] for r in con.execute("PRAGMA table_info(patient_ref)")]
        vals = {k: "" for k in pc}; vals.update(id=None, clinic_id="9999771", name="WZQX PLOVTRAN", phone_last4="0000", merged_into=None)
        con.execute("INSERT INTO patient_ref(%s) VALUES (%s)" % (",".join(pc), ",".join("?" * len(pc))), [vals[k] for k in pc])
        for ser, n_, kind in (("opd", 1, None), ("xp", 2, "xray")):
            i_ = con.execute("INSERT INTO slip(series, slip_no, day, clinic_id, state, logged_by, logged_at, updated_by, updated_at) VALUES (?, ?, ?, '9999771', 'ok', "
                             "'w1527', ?, 'w1527', ?)", (ser, 999990 + n_, ago(n_), ago(n_) + " 10:00:00", ago(n_) + " 10:00:00")).lastrowid
            if kind:
                con.execute("INSERT INTO slip_item(slip_id, kind, name, price_p) VALUES (?, 'xray', 'W1527 made-up X-ray', 40000)", (i_,))
        MADE["desk"] = ago(1)
    except Exception as e:                                              # noqa: BLE001
        print("made-up patient not added: %s" % type(e).__name__)
    if real:                                                            # a lab report whose name is not its ID's patient (S1462 holds it)
        rc = [r[1] for r in con.execute("PRAGMA table_info(record_file)")]
        vals = {k: "" for k in rc}
        vals.update(id=None, clinic_id=real[0], kind="blood", day=ago(3), drive_id="w1527drive", file_name="%s · %s · MR. WZQX PLOVTRAN · Blood Report.pdf" % (ago(3), real[0]),
                    mime="application/pdf", bytes=1, source="lab_mail", source_ref="w1527msg#1", state="ok", note="", added_by="w1527", added_at=ago(3) + " 12:00:00")
        con.execute("INSERT INTO record_file(%s) VALUES (%s)" % (",".join(rc), ",".join("?" * len(rc))), [vals[k] for k in rc])
    con.commit()
except Exception as e:                                                  # noqa: BLE001
    print("made-up rows not added: %s" % type(e).__name__)
days = [(FROZEN.date() - _dtm.timedelta(days=i)).isoformat() for i in range(45)]
q1 = lambda sql, a=(): [r[0] for r in con.execute(sql, a)]                # noqa: E731
sids = ([MADE["src"]] if MADE else []) + q1("SELECT src_id FROM xray_filing WHERE state='check' AND src_id<>'w1527src' ORDER BY day DESC, src_id LIMIT 4")
try:
    fids = q1("SELECT id FROM record_file ORDER BY id DESC LIMIT 4")
except Exception:                                                       # noqa: BLE001
    fids = []
slipids = q1("SELECT id FROM slip WHERE state='ok' ORDER BY id DESC LIMIT 4")
con.close()

# 1 . every GET door, three logins
n = 0
for r in app.url_map.iter_rules():
    if "GET" not in r.methods or r.endpoint == "static":
        continue
    paths = [r.rule]
    for a in r.arguments:
        vals = {"date": days[:3] + ["2026-12-15"], "d": days[:3], "day": days[:3], "sid": [str(x) for x in sids[:3]] or ["1"],
                "fid": [str(x) for x in fids[:2]] or ["1"], "id": [str(x) for x in slipids[:2]] or ["1"]}.get(a, ["1"])
        paths = [p.replace("<%s>" % a, v).replace("<int:%s>" % a, v).replace("<path:%s>" % a, v) for p in paths for v in vals]
    for p in paths[:6]:
        for qs in ("", "?en=1", "?go=first", "?tab=xray", "?tab=blood"):
            for who in ("manoj", "shavez", "bhawna"):
                cur["u"] = who
                try:
                    rr = C.get(p + qs)
                    res["GET %s%s %s" % (p, qs, who)] = [rr.status_code, rr.headers.get("Location", ""), h(rr.get_data())]
                except Exception as e:                                  # noqa: BLE001
                    res["GET %s%s %s" % (p, qs, who)] = "ERR " + type(e).__name__
                n += 1

# 2 . the day check, read directly: every day, its cards in both languages, the refusal words
with app.test_request_context("/"):
    con = db_get()
    for d in days:
        keep("check_day " + d, lambda: DC.check_day(con, d))
        keep("reg " + d, lambda: DC._s999_reg(con, d))
        for en in (True, False):
            for msg in ("", "Docterz ki is ID mein akshar hain", "Yeh parchi 7 din se purani hai.", "x"):
                keep("cards %s %s %s" % (d, en, msg), lambda: DC.cards_html(con, DC.check_day(con, d), {"user": "manoj", "roles": ["checker"]}, en, msg))
    # 3 . the pending lists, the split inside a request (twice: the memo) and the X-ray / blood pages' parts
    for k in range(2):
        keep("split %d" % k, lambda: SL._s1029_split(con))
    xs = SL.xray_pending(con)
    if xs:                                                             # one X-ray answered 'X-ray nahi hua' an hour ago (S1029's 2-day net)
        con.execute("INSERT INTO record_check(key, kind, clinic_id, answer, note, answered_by, answered_at) VALUES (?, 'xray_missing', ?, 'not_done', '', 'w1527', ?)",
                    (xs[0].get("key"), str(xs[0].get("clinic_id") or ""), (FROZEN - _dtm.timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")))
        con.commit()
    keep("split after", lambda: SL._s1029_split(con))
    keep("xray_pending", lambda: SL.xray_pending(con))
    keep("blood_pending", lambda: SL.blood_pending(con))
    keep("name_mismatches", lambda: SL.name_mismatches(con))
    for who, roles in (("manoj", ["checker"]), ("shavez", ["maker"])):
        u = {"user": who, "roles": roles}
        keep("pend_x " + who, lambda: SL._pend_xray_html(con, u, SL.xray_pending(con)))
        keep("pend_b " + who, lambda: SL._pend_blood_html(con, u, *SL.blood_pending(con)))
    try:
        held = [(r[0], r[1]) for r in con.execute("SELECT rep_name, received_at FROM lab_hold ORDER BY msg_id LIMIT 12")]
    except Exception:                                                   # noqa: BLE001
        held = []
    tests = []
    for cid in MADE.get("cids") or []:                                   # a real ID with its own patient's name, the ID one digit long, the name alone on its day
        p = SL.patient(con, cid)
        dday = (con.execute("SELECT MAX(day) FROM slip WHERE clinic_id=? AND state='ok'", (cid,)).fetchone()[0] or days[1])
        if p and p[0]:
            tests += [("%s ( %s)" % (p[0], cid), dday + " 12:00:00"), ("%s ( %s7)" % (p[0], cid), dday + " 12:00:00"), (p[0], dday + " 12:00:00"),
                      ("%s ( %s)" % ("WZQX PLOVTRAN", cid), dday + " 12:00:00")]
    if MADE.get("desk"):
        tests += [("WZQX PLOVTRAN", MADE["desk"] + " 15:00:00"), ("PLOVTRAN WZQX", MADE["desk"] + " 15:00:00")]
    for nm, at in held + tests + [("RAM KUMAR 1234", days[1] + " 10:00:00"), ("SITA DEVI", days[2] + " 11:00:00"), ("X 99", days[0] + " 09:00:00")]:
        keep("noid_match %s" % h(nm + str(at)), lambda: SL.noid_match(con, nm, at))
        keep("noid_cand %s" % h(nm + str(at)), lambda: SL.noid_candidates(con, nm, at))
    # 4 . the photo check: the staff page, its pick lists, the bar
    for who, roles in (("shavez", ["maker"]), ("manoj", ["checker"])):
        u = {"user": who, "roles": roles}
        keep("staff_page " + who, lambda: CS.staff_page(con, u, []))
        for sid in sids[:4]:
            keep("pick %s %s" % (who, sid), lambda: [CS.pick_list(con, dict(rw)) for rw in CS.group_of(con, sid, nodz=True)])
    keep("view", lambda: CS._s1022_view({"n": 1}, "shavez", ["shavez"], False, False, 2))
# 5 . the writes, last: the auto rules, the answers in their 'check' form, an ID with letters refused
with app.test_request_context("/"):
    con = db_get()
    for sid in sids[:3]:
        for nid in (["P%d" % MADE["slip"]] if MADE else []) + ["P%d" % (slipids[0] if slipids else 1), "12345", "AB12"]:
            keep("answer %s %s" % (sid, nid), lambda: CS.answer(con, {"user": "shavez", "roles": ["maker"]}, {"key": "xf:%s" % sid, "new_id": nid, "check": True}, False))
    keep("s787_auto", lambda: CS.s787_auto(con))
    for d in days[:3]:
        for card in [c for c in (DC.check_day(con, d).get("cards") or [])][:2]:
            keep("fix_id %s %s" % (d, card.get("key")), lambda: DC._fix_id(con, card, slipids[0] if slipids else 1, "AB12", "manoj", True))
    con.commit()
con = sqlite3.connect(DB)
tabs = {}
for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
    try:
        tabs[t] = h(con.execute("SELECT * FROM \"%s\" ORDER BY 1" % t).fetchall())
    except Exception:                                                   # noqa: BLE001
        tabs[t] = "unreadable"
con.close()
res["tables"] = tabs
res["globals"] = {m.__name__: h({k: repr(v)[:4000] for k, v in vars(m).items() if isinstance(v, (str, int, float, tuple)) and not k.startswith("__")})
                  for m in (SL, DC, CS)}
json.dump(res, open(OUT, "w"), sort_keys=True, indent=0)
shutil.rmtree(TMP, ignore_errors=True)
errs = sum(1 for v in res.values() if isinstance(v, str) and v.startswith("ERR"))
print("WALK %d doors . %d answers . %d tables . %d faults (same faults on both sides are fine)" % (n, len(res), len(tabs), errs))
