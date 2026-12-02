"""walk_s1074.py -- S1074_NOID_JOIN: the real day_check.py (new) beside the live one (old) on a COPY of the database.
usage: python walk_s1074.py <finance dir (new)> <finance dir (old)> <db copy>
Prints PASS/FAIL lines and 'RESULT a/b GREEN|RED'. Counts and words only -- no patient name or number is printed."""
import datetime as dt, importlib.util, json, os, shutil, sqlite3, sys, tempfile
NEW, OLD, DBSRC = sys.argv[1], sys.argv[2], sys.argv[3]
res = []
D = "2026-12-01"


def ok(name, cond, info=""):
    res.append(bool(cond))
    print("%s %s%s" % ("PASS" if cond else "FAIL", name, ("  -- " + str(info)[:160]) if (info and not cond) else ""))


def load(d, as_name):
    sys.path.insert(0, d)
    spec = importlib.util.spec_from_file_location(as_name, os.path.join(d, "day_check.py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules[as_name] = m
    spec.loader.exec_module(m)
    sys.path.remove(d)
    return m


tmp = tempfile.mkdtemp(prefix="w1074_")
db = os.path.join(tmp, "w.db")
shutil.copy(DBSRC, db)
try:
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    # the scene of 01-Dec (the copy only): the register as reception wrote it on 02-Dec 08:16 (sums, no names) when the copy has none
    if con.execute("SELECT 1 FROM clinic_register_day WHERE business_date=?", (D,)).fetchone() is None:
        con.execute("INSERT INTO clinic_register_day (business_date, cons_cash_p, cons_upi_p, xray_cash_p, xray_upi_p, proc_cash_p, dress_cash_p, "
                    "refund_line, entered_by, entered_at, updated_by, updated_at) VALUES (?,540000,120000,200000,180000,50000,10000,1,"
                    "'walk','2026-12-02 08:16:09','walk','2026-12-02 08:16:09')", (D,))
        con.commit()
    O = load(OLD, "day_check_old")
    N = load(NEW, "day_check")
    for m in (O, N):
        try:
            m.ensure(con)
        except Exception:                        # noqa: BLE001
            pass
    sid = con.execute("SELECT id FROM slip WHERE day=? AND series='xp' AND clinic_id='' AND state='ok' ORDER BY id LIMIT 1", (D,)).fetchone()
    sid = sid[0] if sid else None
    o = O.check_day(con, D)
    onf = [c for c in o["cards"] if c["kind"] == "notfound"]
    ok("W00 the scene (old): 01-Dec has one 'whose was it?' card Rs 400 X-ray and the no-ID card of that parchi", sid is not None
       and len(onf) == 1 and onf[0]["amount"] == 40000 and onf[0]["section"] == "xray" and any(c["key"] == "noid:%d" % sid for c in o["cards"]),
       [(c["kind"], c["amount"]) for c in o["cards"]])
    # W01 (the control's red): joined -- both cards gone, one note naming the parchi, the day's sum counts it
    n = N.check_day(con, D)
    ok("W01 joined: no 'whose was it?' card, no no-ID card for that parchi, the note, left 0", n.get("s1074", {}).get("slip_id") == sid
       and not any(c["kind"] == "notfound" for c in n["cards"]) and not any(c["key"] == "noid:%d" % sid for c in n["cards"])
       and "kept outside Docterz" in n["notes"][0][0] and n["top"]["left"] == o["top"]["left"] - 40000 and n["top"]["left"] == 0
       and n["top"]["nid"] == o["top"]["nid"] + 40000, (n["top"].get("left"), [c["key"] for c in n["cards"]]))
    # W02 every other card of the day is untouched (the OPD no-ID card stays: another head)
    ok("W02 the other cards as before", [c["key"] for c in n["cards"]] == [c["key"] for c in o["cards"] if c["kind"] != "notfound" and c["key"] != "noid:%d" % sid])
    # W03 the words: his line no longer says 'not explained'; one fewer to check by hand
    ok("W03 his line: no 'not explained', one fewer by hand", "not explained" not in N.summary_en(n) and n["counts"]["hand"] == o["counts"]["hand"] - 1,
       N.summary_en(n))
    # W04 two parchis that could be it: no join (a second made-up no-ID X-ray parchi of Rs 400 on the day)
    con.execute("INSERT INTO slip (series, slip_no, day, clinic_id, no_id_name, state, logged_by, logged_at) VALUES ('xp', 999901, ?, '', 'walk', 'ok', 'walk', '2026-12-01 20:30:00')", (D,))
    s2 = con.execute("SELECT MAX(id) FROM slip").fetchone()[0]
    it = con.execute("SELECT service_id, name FROM slip_item WHERE slip_id=?", (sid,)).fetchone()
    con.execute("INSERT INTO slip_item (slip_id, kind, service_id, name, side, price_p, sort, discount_p) VALUES (?, 'xray', ?, ?, '', 40000, 0, 0)", (s2, it[0], it[1]))
    con.commit()
    n4, o4 = N.check_day(con, D), O.check_day(con, D)
    ok("W04 two candidates: the cards stay as before", "s1074" not in n4 and [c["key"] for c in n4["cards"]] == [c["key"] for c in o4["cards"]])
    con.execute("DELETE FROM slip_item WHERE slip_id=?", (s2,))
    con.execute("DELETE FROM slip WHERE id=?", (s2,))
    con.commit()
    # W05 a different amount: no join
    con.execute("UPDATE slip_item SET price_p=price_p+10000 WHERE slip_id=?", (sid,))
    con.commit()
    ok("W05 the parchi's amount differs: no join", "s1074" not in N.check_day(con, D))
    con.execute("UPDATE slip_item SET price_p=price_p-10000 WHERE slip_id=?", (sid,))
    con.commit()
    # W06 a radd in force on the parchi: no join
    con.execute("INSERT INTO slip_adjust (slip_id, kind, amount_p, day, made_by, made_at, state) VALUES (?, 'cancel', 40000, ?, 'walk', '2026-12-02 09:00:00', 'pending')", (sid, D))
    con.commit()
    ok("W06 a radd on the parchi: no join", "s1074" not in N.check_day(con, D))
    con.execute("DELETE FROM slip_adjust WHERE slip_id=? AND made_by='walk'", (sid,))
    con.commit()
    ok("W06b the scene back: joined again", N.check_day(con, D).get("s1074", {}).get("slip_id") == sid)
    # W06c a tick stored on the 'whose was it?' card (staff 'found'/'added'): with the card gone, no 're-export' / 'not fixed' words
    nfkey = onf[0]["key"]
    con.execute("INSERT INTO day_check_tick (day, key, act, who, at) VALUES (?, ?, 'added', 'walk', '2026-12-02 08:30:00')", (D, nfkey))
    con.commit()
    o6, n6 = O.check_day(con, D), N.check_day(con, D)
    ok("W06c a ticked card joined: no 'Re-export' in his line, not_fixed 0", n6.get("s1074") and not n6["reexport"] and n6["not_fixed"] == 0
       and "Re-export" not in N.summary_en(n6), (o6.get("reexport"), n6.get("reexport"), N.summary_en(n6)))
    con.execute("DELETE FROM day_check_tick WHERE who='walk'")
    con.commit()
    # W06d a parchi paid by UPI does not answer a cash gap
    pm0 = con.execute("SELECT paid_mode FROM slip WHERE id=?", (sid,)).fetchone()[0]
    other = "upi" if onf[0].get("tender") != "upi" else "cash"
    con.execute("UPDATE slip SET paid_mode=? WHERE id=?", (other, sid))
    con.commit()
    ok("W06d paid by %s, the gap in %s: no join" % (other, onf[0].get("tender")), "s1074" not in N.check_day(con, D))
    con.execute("UPDATE slip SET paid_mode=? WHERE id=?", (pm0, sid))
    con.commit()
    # W07 every other day from 01-Oct: the new reading = the old one, byte for byte (the joined days named by count)
    d0 = dt.date(2026, 10, 1)
    same = joined = diff = 0
    while d0 < dt.date(2026, 12, 2):
        ds = d0.isoformat()
        a, b = O.check_day(con, ds), N.check_day(con, ds)
        if "s1074" in b:
            joined += 1
        elif json.dumps(a, sort_keys=True, default=str) == json.dumps(b, sort_keys=True, default=str):
            same += 1
        else:
            diff += 1
        d0 += dt.timedelta(days=1)
    print("     days from 01-Oct: %d the same, %d joined, %d other" % (same, joined, diff))
    ok("W07 every day not joined reads exactly as before (%d days)" % same, diff == 0 and joined >= 1)
except Exception as ex:                          # noqa: BLE001
    import traceback
    traceback.print_exc()
    ok("W99 the walk ran to the end", False, repr(ex))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("RESULT %d/%d %s" % (sum(res), len(res), "GREEN" if res and all(res) else "RED"))
