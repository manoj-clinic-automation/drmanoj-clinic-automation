"""walk_s1071.py -- S1071_PHYSIO_IN_RECORD: the real patient_events.py + records.py (new) beside the live ones (old), on a COPY of
the database. usage: python walk_s1071.py <finance dir (new: the kit's two files over the live *.py)> <finance dir (old: the live *.py)> <db copy>
Prints PASS/FAIL lines and 'RESULT a/b GREEN|RED'. Counts and words only -- no patient name, number or clinic ID is printed."""
import importlib.util, json, os, shutil, sqlite3, sys, tempfile
NEW, OLD, DBSRC = sys.argv[1], sys.argv[2], sys.argv[3]
res = []


def ok(name, cond, info=""):
    res.append(bool(cond))
    print("%s %s%s" % ("PASS" if cond else "FAIL", name, ("  -- " + str(info)[:160]) if (info and not cond) else ""))


def load(d):
    """records + patient_events from one folder, as the app holds them (sys.modules by their own names)."""
    for n in ("records", "patient_events"):
        sys.modules.pop(n, None)
    sys.path.insert(0, d)
    mods = {}
    for n in ("patient_events", "records"):
        spec = importlib.util.spec_from_file_location(n, os.path.join(d, n + ".py"))
        m = importlib.util.module_from_spec(spec)
        sys.modules[n] = m
        spec.loader.exec_module(m)
        mods[n] = m
    sys.path.remove(d)
    return mods


def use(mods):
    sys.modules["records"], sys.modules["patient_events"] = mods["records"], mods["patient_events"]


tmp = tempfile.mkdtemp(prefix="w1071_")
db = os.path.join(tmp, "w.db")
shutil.copy(DBSRC, db)
try:
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    old, new = load(OLD), load(NEW)
    PO, PN, RO, RN = old["patient_events"], new["patient_events"], old["records"], new["records"]
    try:
        RN.ensure(con)
    except Exception:                            # noqa: BLE001
        pass
    # the physio patient with the most sessions, and a patient with none (the scene: counts only)
    cid = con.execute("SELECT p.clinic_id FROM physio_session s JOIN physio_course c ON c.id=s.course_id JOIN physio_patient p ON p.id=c.patient_id "
                      "WHERE p.clinic_id<>'' AND s.voided_at='' GROUP BY p.clinic_id ORDER BY COUNT(*) DESC LIMIT 1").fetchone()[0]
    nop = con.execute("SELECT clinic_id FROM clinic_day_line WHERE clinic_id<>'' AND UPPER(clinic_id) NOT IN (SELECT UPPER(TRIM(clinic_id)) FROM physio_patient) "
                      "GROUP BY clinic_id ORDER BY COUNT(*) DESC LIMIT 1").fetchone()[0]
    nsql = con.execute("SELECT COUNT(*) FROM physio_session s JOIN physio_course c ON c.id=s.course_id JOIN physio_patient p ON p.id=c.patient_id "
                       "WHERE UPPER(TRIM(p.clinic_id))=UPPER(?) AND s.voided_at=''", (cid,)).fetchone()[0]
    gsql = con.execute("SELECT COUNT(*) FROM (SELECT s.day, c.kind FROM physio_session s JOIN physio_course c ON c.id=s.course_id JOIN physio_patient p "
                       "ON p.id=c.patient_id WHERE UPPER(TRIM(p.clinic_id))=UPPER(?) AND s.voided_at='' GROUP BY s.day, c.kind)", (cid,)).fetchone()[0]

    def phys(r):
        return [e for d in r["days"] for e in d["events"] if e["kind"] == "physio"]

    def strip(r):
        x = json.loads(json.dumps(r, default=str))
        x["days"] = [dict(d, events=[e for e in d["events"] if e["kind"] != "physio"]) for d in x["days"]]
        x["days"] = [d for d in x["days"] if d["events"]]
        x.pop("physio_sessions", None)
        x.pop("first_seen", None)
        return x

    # W01 (the control's red): the physio patient's record carries one physio line per (day, clinic/home)
    use(new)
    rn = PN.events(con, cid)
    ok("W01 physio lines on the record: %d sessions in %d day lines" % (nsql, gsql), len(phys(rn)) == gsql and gsql > 0
       and rn.get("physio_sessions") == nsql, (len(phys(rn)), gsql))
    # W02 everything else on that record is exactly the old record (same days, same events, same order)
    use(old)
    ro = PO.events(con, cid)
    ok("W02 the rest of the record unchanged", strip(rn) == strip(ro))
    # W03 a patient with no physio: the record is byte-for-byte the old one
    use(new)
    a = json.dumps(PN.events(con, nop), default=str, sort_keys=True)
    use(old)
    b = json.dumps(PO.events(con, nop), default=str, sort_keys=True)
    ok("W03 a patient with no physio: the record unchanged", a == b)
    # W04 days newest first; within a day the physio line after a procedure, before a blood report; amounts in rupees
    use(new)
    ds = [d["date"] for d in rn["days"]]
    order_ok = all([PN.ORDER.get(e["kind"], 9) for e in d["events"]] == sorted(PN.ORDER.get(e["kind"], 9) for e in d["events"]) for d in rn["days"])
    import re as _re
    total = sum(int(_re.search(r"₹([\d,]+)", e["text"]).group(1).replace(",", "")) for e in phys(rn) if "₹" in e["text"])
    paid = con.execute("SELECT COALESCE(SUM(s.amount_p),0) FROM physio_session s JOIN physio_course c ON c.id=s.course_id JOIN physio_patient p "
                       "ON p.id=c.patient_id WHERE UPPER(TRIM(p.clinic_id))=UPPER(?) AND s.voided_at=''", (cid,)).fetchone()[0]
    ok("W04 newest first, physio in its place, the money = the sessions' (Rs %d)" % (paid // 100), ds == sorted(ds, reverse=True)
       and order_ok and abs(total * 100 - paid) <= 100 * len(phys(rn)) and PN.ORDER["physio"] == 2.5
       and all(e["money"] is None for e in phys(rn)))
    # W05 a voided session leaves the record
    sid = con.execute("SELECT s.id FROM physio_session s JOIN physio_course c ON c.id=s.course_id JOIN physio_patient p ON p.id=c.patient_id "
                      "WHERE UPPER(TRIM(p.clinic_id))=UPPER(?) AND s.voided_at='' ORDER BY s.id LIMIT 1", (cid,)).fetchone()[0]
    con.execute("UPDATE physio_session SET voided_at='2026-12-02 10:00:00', voided_by='walk', void_why='walk' WHERE id=?", (sid,))
    con.commit()
    ok("W05 a voided session is not counted", PN.events(con, cid).get("physio_sessions") == nsql - 1)
    con.execute("UPDATE physio_session SET voided_at='', voided_by='', void_why='' WHERE id=?", (sid,))
    con.commit()
    # W06 a home visit (made up, in the copy): its own line 'Physio -- home visit' on a day of its own
    pid = con.execute("SELECT id FROM physio_patient WHERE UPPER(TRIM(clinic_id))=UPPER(?) ORDER BY id LIMIT 1", (cid,)).fetchone()[0]
    con.execute("INSERT INTO physio_course (patient_id, kind, rate_p, status, started) VALUES (?, 'home', 50000, 'active', '2026-12-01')", (pid,))
    hc = con.execute("SELECT MAX(id) FROM physio_course").fetchone()[0]
    con.execute("INSERT INTO physio_session (course_id, day, amount_p, mode) VALUES (?, '2026-12-01', 50000, '')", (hc,))
    con.commit()
    r6 = PN.events(con, cid)
    d1 = [d for d in r6["days"] if d["date"] == "2026-12-01"]
    ok("W06 a home visit (paid on its course, mode ''): 'Physio — home visit · Rs 500', never 'not paid yet'", d1 and any(
        e["head"] == "Physio — home visit" and e["text"] == " · ₹500" and e["sub"] == "" for e in d1[0]["events"]))
    # W07 the Hub's door answers the same record (the one reader)
    from flask import Flask                      # noqa: E402
    app = Flask("w1071")
    app.config["TESTING"] = True
    PN.init(app, lambda: con, lambda *a, **k: ({"user": "manoj"}, None))
    j = app.test_client().get("/finance/sanjeevni/api/patient/%s/record" % cid).get_json()
    ok("W07 the Hub's door: ok, the physio lines in it", j and j.get("ok") and sum(1 for d in j["days"] for e in d["events"] if e["kind"] == "physio") == gsql + 1)
    # W08 the records page: the chip 'N physio sessions (1 at home)' in the banner, the physio lines in the day cards
    rq = app.test_request_context("/finance/records/p/x")
    rq.push()
    h = RN._patient_html(con, cid)
    ok("W08 the records page: the physio chip + 'Physiotherapy' rows", isinstance(h, str) and ("%d physio sessions (1 at home)</span>" % (nsql + 1)) in h
       and h.count("<b>Physiotherapy</b>") >= 1 and "<b>Physio — home visit</b>" in h)
    # W09 a patient with no physio: the records page is the old page byte for byte
    use(old)
    h0 = RO._patient_html(con, nop)
    use(new)
    h1 = RN._patient_html(con, nop)
    ok("W09 a patient with no physio: the records page unchanged", h0 == h1 and "physio session" not in h1)
    # W10 without physio_book's tables the record and the page are as before (no error)
    rq.pop()
    con.execute("ALTER TABLE physio_session RENAME TO physio_session_w")
    con.commit()
    r10 = PN.events(con, cid)
    ok("W10 no physio tables: no physio line, no error", not phys(r10) and "physio_sessions" not in r10)
    con.execute("ALTER TABLE physio_session_w RENAME TO physio_session")
    con.commit()
except Exception as ex:                          # noqa: BLE001
    import traceback
    traceback.print_exc()
    ok("W99 the walk ran to the end", False, repr(ex))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("RESULT %d/%d %s" % (sum(res), len(res), "GREEN" if res and all(res) else "RED"))
