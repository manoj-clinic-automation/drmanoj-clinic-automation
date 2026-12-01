"""walk_s1047.py -- S1047_NEW_ID_REAL (S588, 01-Dec-2026). The real finance modules (argv[1]) on a COPY of the database (argv[2]);
scratch argv[3]. Counts only -- no patient name, number or ID printed (F-185). Last line: RESULT n/m GREEN|RED. The control (the
live records.py, S1042 only) goes red at N01."""
import os, re, sqlite3, sys
FIN, DBP, TMP = sys.argv[1:4]
os.makedirs(TMP, exist_ok=True)
NOW = os.environ.get("S1047_WALK_NOW", "2026-12-01 15:30:00")
os.environ.update(RECORDS_NOW=NOW, SLIP_NOW=NOW, FINANCE_DB=DBP, FINANCE_DIR=FIN)
sys.path.insert(0, FIN)
import records as R                                      # noqa: E402
import check_screens as C                                # noqa: E402
ok = bad = 0


def t(name, cond, why=""):
    global ok, bad
    if cond:
        ok += 1; print("ok   %s" % name)
    else:
        bad += 1; print("FAIL %s %s" % (name, why))


con = sqlite3.connect(DBP); con.row_factory = sqlite3.Row
R.ensure(con)
con.execute("INSERT OR REPLACE INTO record_setting(key, value, set_at) VALUES ('xray_chase_from', '2026-10-01', '2026-12-01 10:22:00')")
DAY = "2026-12-31"                                       # a day no Docterz export holds, in this copy and on the server
con.execute("DELETE FROM clinic_day_line WHERE business_date=?", (DAY,))
used = {str(r[0]) for r in con.execute("SELECT clinic_id FROM patient_ref UNION SELECT clinic_id FROM clinic_day_line UNION SELECT clinic_id FROM slip")}
NEW = next(str(n) for n in range(990001, 999999) if str(n) not in used)
mx = con.execute("SELECT COALESCE(MAX(slip_no), 0) FROM slip WHERE series='xp'").fetchone()[0]
con.execute("INSERT INTO slip(series, slip_no, day, clinic_id, state, logged_by, logged_at) VALUES ('xp', ?, ?, ?, 'ok', 'walk', ?)",
            (int(mx) + 1, DAY, NEW, DAY + " 10:00:00"))
con.execute("INSERT INTO slip(series, slip_no, day, clinic_id, state, logged_by, logged_at) VALUES ('xp', ?, ?, 'NO', 'ok', 'walk', ?)",
            (int(mx) + 2, DAY, DAY + " 10:05:00"))
con.execute("INSERT INTO slip(series, slip_no, day, clinic_id, state, logged_by, logged_at) VALUES ('xp', ?, ?, '0000', 'ok', 'walk', ?)",
            (int(mx) + 3, DAY, DAY + " 10:06:00"))
con.commit()
t("N01 a new patient's ID on a parchi of a day Docterz has not reported yet is a real ID", R._s1042_real(con, NEW))
t("N02 a word and '0000' stay not real", not R._s1042_real(con, "NO") and not R._s1042_real(con, "0000"))
con.execute("INSERT INTO clinic_day_line(business_date, section, sn, patient, clinic_id, amount_p, mode, shift) VALUES (?, 'consult', 1, 'walk', '1', 0, '', '')", (DAY,))
con.commit()
t("N03 once Docterz has reported that day and does not hold the ID, it is not real (a true unknown)", not R._s1042_real(con, NEW))
con.execute("DELETE FROM clinic_day_line WHERE business_date=?", (DAY,)); con.commit()
known = con.execute("SELECT clinic_id FROM patient_ref WHERE clinic_id GLOB '[1-9][0-9][0-9][0-9]' LIMIT 1").fetchone()[0]
t("N04 a patient on the list stays real (S1042's rule first)", R._s1042_real(con, known))
d = R.s1042_detail(con, {"kind": "xray_missing", "clinic_id": NEW, "day": DAY, "key": "xm:%s:%s" % (DAY, NEW)}, {"user": "shavez", "roles": ["maker"]})
t("N05 the new patient's card: no 'not a patient's ID', no ID box, its parchi line", d and d["real"] and not d["cands"] and d["slips"])
html = R._old_item_html(dict({"kind": "xray_missing", "clinic_id": NEW, "day": DAY, "key": "xm:%s:%s" % (DAY, NEW), "name": "", "hi": "x",
                              "why": ""}, s1042=d, s1042_first=True))
t("N06 drawn: no 'Parchi par ID', no new_id box", "Parchi par ID" not in html and 'name="new_id"' not in html)
U = {"user": "shavez", "roles": ["maker"]}
items = [i for i in R._floor_items(con, U, R.check_items(con)) if i["kind"] != "xray_file"]
h = C.staff_page(con, U, items, "").get_data(as_text=True)
t("N07 the page stands for shavez (every card drawn)", len(re.findall(r'<form class="ck"', h)) == len(items) > 0)
print("RESULT %d/%d %s" % (ok, ok + bad, "GREEN" if bad == 0 else "RED"))
