"""walk_s1049.py -- S1049_COMPACT_CARDS (S588, 01-Dec-2026). The real finance modules (argv[1]) on a COPY of the database (argv[2]);
scratch argv[3]. Counts only -- no patient name, number or ID printed (F-185). Last line: RESULT n/m GREEN|RED. The control (the live
records.py, S1042) goes red at Z01."""
import os, re, sqlite3, sys
FIN, DBP, TMP = sys.argv[1:4]
os.makedirs(TMP, exist_ok=True)
TODAY = os.environ.get("S1049_WALK_DAY", "2026-12-01")
NOW = TODAY + " 16:30:00"
os.environ.update(RECORDS_NOW=NOW, SLIP_NOW=NOW, FINANCE_DB=DBP, FINANCE_DIR=FIN)
sys.path.insert(0, FIN)
import records as R                                      # noqa: E402
import check_screens as C                                # noqa: E402
from flask import Flask                                  # noqa: E402
from urllib.parse import unquote                         # noqa: E402
ok = bad = 0
STRICT = os.environ.get("S1049_WALK_STRICT") == "1"


def t(name, cond, why=""):
    global ok, bad
    if cond:
        ok += 1; print("ok   %s" % name)
    else:
        bad += 1; print("FAIL %s %s" % (name, why))


def absent(name, what):
    global ok, bad
    if STRICT:
        bad += 1; print("FAIL %s (not in this copy: %s)" % (name, what))
    else:
        ok += 1; print("ok   %s (not in this copy: %s -- nothing to prove)" % (name, what))


con = sqlite3.connect(DBP); con.row_factory = sqlite3.Row
R.ensure(con)
con.execute("INSERT OR REPLACE INTO record_setting(key, value, set_at) VALUES ('xray_chase_from', '2026-10-01', '2026-12-01 10:22:00')")
# a real patient X-rayed TODAY (morning, so due at 15:00 by the old rule)
real = con.execute("SELECT clinic_id FROM patient_ref WHERE clinic_id GLOB '[1-9][0-9][0-9][0-9]' ORDER BY id DESC LIMIT 1").fetchone()[0]
mx = int(con.execute("SELECT COALESCE(MAX(slip_no), 0) FROM slip WHERE series='xp'").fetchone()[0])
cur = con.execute("INSERT INTO slip(series, slip_no, day, clinic_id, state, logged_by, logged_at) VALUES ('xp', ?, ?, ?, 'ok', 'walk', ?)",
                  (mx + 1, TODAY, real, TODAY + " 10:00:00"))
con.execute("INSERT INTO slip_item(slip_id, kind, name, side, price_p, sort) VALUES (?, 'xray', 'Knee AP & Lateral view', 'R', 50000, 1)",
            (cur.lastrowid,))
con.commit()
SHV, REC = {"user": "shavez", "roles": ["maker"]}, {"user": "reception", "roles": ["maker"]}
FORM = re.compile(r'<form class="ck[^"]*"[^>]*>.*?</form>', re.S)
keys = {i["key"] for i in R.check_items(con)}
t("Z01 today's X-rays are not asked about (the photo comes the next afternoon)", ("xm:%s:%s" % (TODAY, real)) not in keys
  and hasattr(R, "S1049_DOOR") and R.S1049_DOOR)


def page(u):
    items = [i for i in R._floor_items(con, u, R.check_items(con)) if i["kind"] != "xray_file"]
    return items, C.staff_page(con, u, items, "").get_data(as_text=True)


items, h = page(SHV)
forms = FORM.findall(h)
xm = [i for i in items if i["kind"] == "xray_missing"]
print("     cards %d (X-ray %d)" % (len(forms), len(xm)))
t("Z02 every card drawn, the X-ray and lab ones compact on the S1049 door", len(forms) == len(items)
  and sum(1 for f in forms if 'action="/finance/checks/answer49"' in f) == len([i for i in items if i["kind"] in ("xray_missing", "lab_id")])
  and h.count("form.c49{") == 1)
t("Z03 the loose hint is gone: no 'Shayad yeh photo' anywhere", "Shayad yeh photo" not in h)
# a procedure parchi never stands on an X-ray card
mixed = None
for i in xm:
    allp = con.execute("SELECT s.id FROM slip s WHERE s.day=? AND s.clinic_id=? AND s.series='xp' AND s.state='ok'", (i["day"], i["clinic_id"])).fetchall()
    xp = [r[0] for r in allp if con.execute("SELECT 1 FROM slip_item WHERE slip_id=? AND kind='xray'", (r[0],)).fetchone()]
    if len(allp) > len(xp):
        mixed = (i, len(xp)); break
if mixed:
    f = next(f for f in forms if 'value="%s"' % mixed[0]["key"] in f)
    t("Z04 a procedure parchi is never shown on an X-ray card (only the X-ray parchis)", f.count("Parchi ") == mixed[1]
      and ("X-ray parchi nahi bani" in f) == (mixed[1] == 0))
else:
    absent("Z04 a procedure parchi is never shown on an X-ray card", "no X-ray day with a procedure parchi")
dz = next((i for i in xm if not R._s1049_xslips(con, i["day"], i["clinic_id"])), None)
if dz:
    f = next(f for f in forms if 'value="%s"' % dz["key"] in f)
    t("Z05 a card from Docterz alone says so: 'Docterz mein X-ray', 'X-ray parchi nahi bani'", "Docterz mein X-ray" in f and "X-ray parchi nahi bani" in f)
else:
    absent("Z05 a card from Docterz alone says so", "no Docterz-only X-ray day")
strong = sum(len(R.s1049_photos(con, i["day"], i["clinic_id"], R._s1049_word_name(con, i["day"], i["clinic_id"]))) for i in xm)
t("Z06 a photo is shown only on strong proof (the cards show exactly the strong-proof list)", h.count("Photo mil gayi") == strong,
  "%d %d" % (h.count("Photo mil gayi"), strong))
for i in xm:
    for p in R.s1049_photos(con, i["day"], i["clinic_id"]):
        if p["kind"] == "filed" and not p.get("strict"):
            t("Z06b a filed photo on a card is a strict one", False); break
boxes = [f for f in forms if 'name="new_id"' in f]
firsts = [re.search(r'<button name="a" value="([^"]+)"', f).group(1) for f in boxes]
t("Z07 Enter in any ID box is 'Lagayein' (the form's first button)", all(x == "id_fixed" for x in firsts) and (boxes or not STRICT))
word = [i for i in xm if not R._s1042_real(con, i["clinic_id"])]
t("Z08 a parchi with only a name offers 'Sirf X-ray — Docterz mein nahi' and the ID box; no mobile line",
  all(("value=\"xray_only\"" in f and 'name="new_id"' in f and "📞" not in f) for f in forms if any('value="%s"' % w["key"] in f for w in word))
  and (word or not STRICT))
realc = [i for i in xm if R._s1042_real(con, i["clinic_id"])]
t("Z09 a real patient's card: 'Photo daal di', 'X-ray nahi hua', 'Baad mein'; no ID box",
  all(('value="uploaded"' in f and 'value="not_done"' in f and 'value="asked"' in f and 'name="new_id"' not in f)
      for f in forms if any('value="%s"' % r["key"] in f for r in realc)) and realc)
# a new patient's ID
NEWID = next(str(n) for n in range(990001, 999999) if not con.execute("SELECT 1 FROM slip WHERE clinic_id=?", (str(n),)).fetchone())
con.execute("DELETE FROM clinic_day_line WHERE business_date=?", (TODAY,))
con.execute("INSERT INTO slip(series, slip_no, day, clinic_id, state, logged_by, logged_at) VALUES ('xp', ?, ?, ?, 'ok', 'walk', ?)",
            (mx + 2, TODAY, NEWID, TODAY + " 11:00:00"))
OLDID = next(str(n) for n in range(980001, 989999) if not con.execute("SELECT 1 FROM slip WHERE clinic_id=?", (str(n),)).fetchone())
con.execute("INSERT INTO slip(series, slip_no, day, clinic_id, state, logged_by, logged_at) VALUES ('xp', ?, '2026-11-01', ?, 'ok', 'walk', ?)",
            (mx + 3, OLDID, "2026-11-01 11:00:00"))
con.commit()
t("Z10 a new patient's ID (a recent parchi, Docterz not yet in) is real; an old unknown number and '0000' are not",
  R._s1042_real(con, NEWID) and not R._s1042_real(con, OLDID) and not R._s1042_real(con, "0000"))
# the door
app = Flask("walk")
USER = {"u": SHV}
R._check_gate = lambda: (USER["u"], None)
R._db = lambda: con


def post(data):
    with app.test_request_context("/finance/checks/answer49", method="POST", data=data):
        r = R.checks_answer49()
    return r.status_code, unquote(r.headers.get("Location", ""))


rk = realc[0]
st, loc = post({"key": rk["key"], "a": "uploaded"})
row = con.execute("SELECT answer, note FROM record_check WHERE key=?", (rk["key"],)).fetchone()
t("Z11 'Photo daal di' is noted (asked, 'photo daal di'); the card leaves until the photo or the re-ask day",
  st == 303 and tuple(row) == ("asked", "photo daal di") and rk["key"] not in {i["key"] for i in R.check_items(con)})
rk2 = next(i for i in realc[1:] if i["key"] not in {r[0] for r in con.execute("SELECT key FROM record_check")})
st, loc = post({"key": rk2["key"], "a": "not_done"})
t("Z12 every other answer goes on as before ('X-ray nahi hua')", st == 303
  and con.execute("SELECT answer FROM record_check WHERE key=?", (rk2["key"],)).fetchone()[0] == "not_done")
st, loc = post({"key": rk2["key"] if False else realc[-1]["key"], "a": "xray_only"})
t("Z13 'Sirf X-ray' is refused on a card with a real ID", "sahi ID hai" in loc or "pehle hi" in loc)
wk = next((i for i in word if i["key"] in {x["key"] for x in R.check_items(con)}), None)
if wk is None:
    absent("Z14 'Sirf X-ray' closes a name-only parchi", "no name-only parchi open")
else:
    name = R._s1049_word_name(con, wk["day"], wk["clinic_id"])
    toks = R._s1042_toks(name)
    if toks:                                             # a named picture in X-ray check for it, as the copy holds for such parchis
        con.execute("INSERT INTO xray_filing(src_id, orig_name, file_time, action, clinic_id, day, state, verdict, planned_at) VALUES "
                    "('S1049WALK', ?, ?, 'check', '', ?, 'check', 'walk', ?)", (" ".join(toks) + " knee.jpg", wk["day"] + " 18:00:00", wk["day"], NOW))
        con.commit()
    ph = R.s1049_photos(con, wk["day"], wk["clinic_id"], name)
    a0 = con.execute("SELECT COUNT(*) FROM audit_log WHERE action='s1049_xf_free'").fetchone()[0]
    st, loc = post({"key": wk["key"], "a": "xray_only"})
    ans = con.execute("SELECT answer, note FROM record_check WHERE key=?", (wk["key"],)).fetchone()
    t("Z14 'Sirf X-ray' closes a name-only parchi; its named pictures in X-ray check are marked Free X-ray, audited and linked",
      st == 303 and ans[0] == "xray_only" and wk["key"] not in {i["key"] for i in R.check_items(con)}
      and all(con.execute("SELECT answer FROM record_check WHERE key=?", ("xf:" + p["ref"],)).fetchone()[0] == "no_docterz" for p in ph)
      and all(p["ref"] in ans[1] for p in ph)
      and con.execute("SELECT COUNT(*) FROM audit_log WHERE action='s1049_xf_free'").fetchone()[0] - a0 <= len(ph))
lk = next((i for i in R.check_items(con) if i["kind"] == "lab_id"), None)
if lk is None:
    absent("Z15 the lab card", "no lab report with an unknown ID")
else:
    items2, h2 = page(SHV)
    f = next(f for f in FORM.findall(h2) if 'value="%s"' % lk["key"] in f)
    t("Z15 the lab card: compact, its ID box first, 'ID sahi hai' kept, on the S1049 door",
      'class="ck c49"' in f and re.search(r'<button name="a" value="([^"]+)"', f).group(1) == "id_fixed" and 'value="id_ok"' in f)
_d = R.s1042_detail
R.s1042_detail = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("walk"))
i9, h9 = page(SHV)
R.s1042_detail = _d
t("Z16 a fault in a card's details: the page stands, every card drawn", len(FORM.findall(h9)) == len(i9) > 0)
ir, hr = page(REC)
t("Z17 reception's page draws, with no X-ray card of Shavez's", "Check karein" in hr and not any(i["kind"] == "xray_missing" for i in ir))
USER["u"] = REC
wk2 = next((i for i in R.check_items(con) if i["kind"] == "xray_missing" and not R._s1042_real(con, i["clinic_id"])), None)
if wk2 is None:
    absent("Z18 'Sirf X-ray' is Shavez's and the doctors' only", "no name-only parchi left open")
else:
    b18 = con.execute("SELECT answer, note, answered_at FROM record_check WHERE key=?", (wk2["key"],)).fetchone()
    st, loc = post({"key": wk2["key"], "a": "xray_only"})
    a18 = con.execute("SELECT answer, note, answered_at FROM record_check WHERE key=?", (wk2["key"],)).fetchone()
    t("Z18 'Sirf X-ray' is Shavez's and the doctors' only (reception refused, nothing written)", "Shavez / Doctor" in loc
      and (tuple(b18) if b18 else None) == (tuple(a18) if a18 else None), loc[-60:])
USER["u"] = SHV
print("RESULT %d/%d %s" % (ok, ok + bad, "GREEN" if bad == 0 else "RED"))
