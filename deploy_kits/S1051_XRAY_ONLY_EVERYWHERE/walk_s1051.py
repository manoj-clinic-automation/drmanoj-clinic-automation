"""walk_s1051.py -- S1051_XRAY_ONLY_EVERYWHERE (S588, 01-Dec-2026). The real finance modules (argv[1]) on a COPY of the database
(argv[2]); scratch argv[3]. A made-up name-only X-ray parchi; counts only. Last line: RESULT n/m GREEN|RED. The control (the live
slip_log.py / xray_photo_nudge.py / check_screens.py) goes red at X01."""
import json, os, sqlite3, sys
FIN, DBP, TMP = sys.argv[1:4]
os.makedirs(TMP, exist_ok=True)
TODAY = "2026-12-01"
NOW = TODAY + " 16:30:00"
os.environ.update(RECORDS_NOW=NOW, SLIP_NOW=NOW, FINANCE_DB=DBP, FINANCE_DIR=FIN, XN_NOW=NOW)
sys.path.insert(0, FIN)
import records as R                                      # noqa: E402
import slip_log as L                                     # noqa: E402
import check_screens as C                                # noqa: E402
import xray_photo_nudge as N                             # noqa: E402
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
D, W = "2026-11-30", "walkname"
mx = int(con.execute("SELECT COALESCE(MAX(slip_no), 0) FROM slip WHERE series='xp'").fetchone()[0])
cur = con.execute("INSERT INTO slip(series, slip_no, day, clinic_id, state, logged_by, logged_at) VALUES ('xp', ?, ?, ?, 'ok', 'walk', ?)",
                  (mx + 1, D, W, D + " 10:00:00"))
con.execute("INSERT INTO slip_item(slip_id, kind, name, side, price_p, sort) VALUES (?, 'xray', 'Knee AP & Lateral view', 'R', 50000, 1)",
            (cur.lastrowid,))
con.commit()
KEY = "xm:%s:%s" % (D, W)
pend0 = [o["key"] for o in L.xray_pending(con)]
nud0 = N.counts(con, TODAY, NOW)
ck0 = KEY in {i["key"] for i in R.check_items(con)}
con.execute("INSERT INTO record_check(key, kind, clinic_id, answer, note, answered_by, answered_at) VALUES (?,?,?,?,?,?,?)",
            (KEY, "xray_missing", W, "xray_only", "", "walk", NOW))
con.commit()
pend1 = [o["key"] for o in L.xray_pending(con)]
nud1 = N.counts(con, TODAY, NOW)
t("X01 'Sirf X-ray' closes it on Report baaki (the list and its count)", KEY in pend0 and KEY not in pend1 and len(pend1) == len(pend0) - 1)
t("X02 ... and on the 3 pm / 6 pm nudge (one fewer older X-ray)", nud1[1] == nud0[1] - 1 and nud1[0] == nud0[0], "%s %s" % (nud0, nud1))
t("X03 ... and on Check karein (already, S1049)", ck0 and KEY not in {i["key"] for i in R.check_items(con)})
def _st():
    for d in C.day_strip(con):
        if str(d.get("day")) == D:
            return [r.get("st") for r in (d.get("x") or {}).get("rows", []) if r.get("cid") == W]
    return None


st1 = _st()
t("X04 Shavez's date strip shows that day's parchi closed ('notdone' family), never pending; not on the 'no photo' list",
  st1 == ["notdone"] and W not in str(C._no_photo(con, D, R._answers(con))), "%s" % st1)
con.execute("DELETE FROM record_check WHERE key=?", (KEY,)); con.commit()
st0 = _st()
t("X05 without the answer it is open again everywhere (nothing else changed)", [o["key"] for o in L.xray_pending(con)] == pend0
  and N.counts(con, TODAY, NOW) == nud0 and st0 is not None and st0 != ["notdone"], "%s" % st0)
con.execute("INSERT INTO record_check(key, kind, clinic_id, answer, note, answered_by, answered_at) VALUES (?,?,?,?,?,?,?)",
            (KEY, "xray_missing", W, "not_done", "", "walk", NOW)); con.commit()
t("X06 'X-ray nahi hua' still closes it as before", KEY not in [o["key"] for o in L.xray_pending(con)] and N.counts(con, TODAY, NOW)[1] == nud0[1] - 1)
print("RESULT %d/%d %s" % (ok, ok + bad, "GREEN" if bad == 0 else "RED"))
