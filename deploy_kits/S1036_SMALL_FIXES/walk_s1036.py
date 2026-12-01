"""walk_s1036.py -- S1036_SMALL_FIXES (S584, 01-Dec-2026). The real finance modules (argv[1], with the kit's four files) on a COPY of
the database (argv[2]); Drive from stub files in argv[3]. Made-up pictures and IDs only; counts printed, never a patient's.
Last line: RESULT n/m GREEN|RED. The control (the live files, before S1036) goes red at V01."""
import json, os, sys, sqlite3
FIN, DBP, STUB = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(STUB, exist_ok=True)
NOW = "2026-12-01 12:00:00"
os.environ.update(RECORDS_DRIVE_STUB=STUB, RECORDS_NOW=NOW, SLIP_NOW=NOW, XRAY_MAILBOX_STAMP=os.path.join(STUB, "mailbox.stamp"),
                  XS_STATE=os.path.join(STUB, "settle.state.json"), FINANCE_DB=DBP, XD_FIN_DIR=FIN)
sys.path.insert(0, FIN)
import records as R                                      # noqa: E402
import xray_match as XM                                  # noqa: E402
import xray_settle as XS                                 # noqa: E402
import day_check as D                                    # noqa: E402
import slip_log as L                                     # noqa: E402
import xray_day_messages as M                            # noqa: E402
ok = bad = 0


def t(name, cond, why=""):
    global ok, bad
    if cond:
        ok += 1; print("ok   %s" % name)
    else:
        bad += 1; print("FAIL %s %s" % (name, why))


def put(name, obj):
    with open(os.path.join(STUB, name), "w") as fh:
        json.dump(obj, fh)


con = sqlite3.connect(DBP); con.row_factory = sqlite3.Row
R.xray_ensure(con)
con.execute("UPDATE xray_filing SET state='gone' WHERE state IN ('planned','check')")
for k, v in {"root_id": "walkroot000001", "xray_inbox_id": "walkinbox00001", "xray_test_id": "walktest000001",
             "xray_check_id": "walkcheck00001"}.items():
    con.execute("INSERT INTO record_setting(key, value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (k, v))
DAY, FD = "2026-11-24", "walkfd30nov001"
put("folders_walkroot000001.json", [{"id": "walkxray000001", "name": "X-ray"}])
put("folders_walkxray000001.json", [{"id": "walkmonth00001", "name": "Nov 2026"}])
put("folders_walkmonth00001.json", [{"id": "walkday0000001", "name": "24-Nov"}])
put("folders_walkinbox00001.json", [{"id": "walkfiled00001", "name": "_filed"}])
put("folders_walkfiled00001.json", [{"id": FD, "name": "30-Nov"}])
put("folders_walktest000001.json", [])
put("list_walkday0000001.json", [])
# four made-up X-ray days (a Docterz X-ray line each); three already have a photo filed
PICS = {"walksupsame001": ("91", FD, "mS", "walkfiledph001", "mS"),      # the same photo filed -> superseded
        "walksupdiff001": ("92", FD, "mX", "walkfiledph002", "mY"),      # another film filed -> NOT superseded
        "walksupgone001": ("93", "404", "", "walkfiledph003", "mZ"),     # gone, a photo filed later -> NOT superseded (never a guess)
        "walksupnone001": ("94", "404", "", None, ""),                   # gone, nothing filed -> nowhere
        "walksupchk0001": ("95", "walkcheck00001", "mC", "walkfiledph005", "mC")}   # parked in X-ray check, same md5 -> NOT superseded
for i, (sid, (cid, par, md5, fph, fmd5)) in enumerate(sorted(PICS.items())):
    con.execute("INSERT OR REPLACE INTO clinic_day_line(business_date, section, sn, patient, clinic_id, amount_p) VALUES (?,?,?,?,?,?)",
                (DAY, "xray", 90000 + i, "Walk", cid, 50000))
    con.execute("INSERT OR REPLACE INTO xray_filing(src_id, orig_name, action, clinic_id, day, new_name, state, verdict, planned_at) "
                "VALUES (?,?,?,?,?,?,?,?,?)", (sid, "walk_%d.jpg" % i, "file", cid, DAY, "%s · %s · Walk · X-ray 1.jpg" % (DAY, cid),
                                               "planned", "walk", "2026-11-28 10:00:00"))
    con.execute("CREATE TABLE IF NOT EXISTS xray_replan (src_id TEXT PRIMARY KEY, replanned_at TEXT NOT NULL, planned_before TEXT NOT NULL DEFAULT '')")
    con.execute("INSERT OR REPLACE INTO xray_replan(src_id, replanned_at, planned_before) VALUES (?,?,?)", (sid, "2026-11-29 10:00:00", "x"))
    if par != "404":
        put("meta_%s.json" % sid, {"id": sid, "parents": [par], "trashed": False, "md5Checksum": md5})
    if fph:
        con.execute("INSERT INTO record_file(clinic_id, kind, day, drive_id, file_name, mime, bytes, source, source_ref, note, added_by, "
                    "added_at) VALUES (?,'xray',?,?,?, 'image/jpeg', 0, 'xray_inbox', ?, 'walk', 'mailbox', '2026-11-30 09:00:00')",
                    (cid, DAY, fph, "walk film %s" % cid, "walksrc%s00001" % cid))
        put("meta_%s.json" % fph, {"id": fph, "parents": ["walkday0000001"], "trashed": False, "md5Checksum": fmd5})
con.commit()
st0 = {x["src_id"] for x in XM.filing_rows(con, NOW)[2]}
t("V00 the four made-up filings are stuck", st0 >= set(PICS), str(len(st0 & set(PICS))))
cd = XS.run(con, dry=True, now=NOW)
st_d = {r[0]: r[1] for r in con.execute("SELECT src_id, state FROM xray_filing WHERE src_id LIKE 'walksup%'")}
c = XS.run(con, now=NOW)
oc = R.s1032_outcomes(con)
st = {r[0]: (r[1], r[2]) for r in con.execute("SELECT src_id, state, verdict FROM xray_filing WHERE src_id LIKE 'walksup%'")}
want = {"walksupsame001": "superseded", "walksupdiff001": "filed_nocopy", "walksupgone001": "nowhere", "walksupnone001": "nowhere",
        "walksupchk0001": "check"}
got = {k: oc.get(k, ("?",))[0] for k in want}
t("V01 only the SAME photo (md5) supersedes; a gone picture, a different film, a parked picture: as before",
  got == want, " ".join("%s=%s" % (k[7:], v) for k, v in sorted(got.items()) if want[k] != v))
t("V02 superseded rows leave the plan ('gone', the verdict says why); the others stay planned",
  st["walksupsame001"][0] == "gone" and "S1036" in st["walksupsame001"][1] and st["walksupgone001"][0] == "planned"
  and st["walksupdiff001"][0] == "planned" and st["walksupnone001"][0] == "planned" and st["walksupchk0001"][0] == "planned")
t("V03 a different film of the same day is never closed (no record_file added, row planned)", st["walksupdiff001"][0] == "planned"
  and con.execute("SELECT COUNT(*) FROM record_file WHERE source_ref='walksupdiff001'").fetchone()[0] == 0)
t("V04 the dry look changed nothing", all(v == "planned" for v in st_d.values()) and cd.get("superseded") == 1, str(cd))
items = [i for i in R.check_items(con) if i.get("kind") == "xray_stuck" and i["key"][3:] in PICS]
t("V05 the doctors' list no longer carries the superseded row", sorted(i["key"][3:] for i in items) ==
  ["walksupchk0001", "walksupdiff001", "walksupgone001", "walksupnone001"], str(len(items)))
# --- day check: a refusal in English on his English page
hi = "Clinic ID mein sirf number likhein — Docterz mein jis ID par bill bana tha."
t("V06 the refusals read in English", D.s1036_en(hi).startswith("A clinic ID is digits only") and
  D.s1036_en("Yeh parchi 7 din se purani hai.") == "This parchi is older than 7 days." and D.s1036_en("something else") == "something else"
  and D.s1036_en("OPD parchi nahi mili.") == "The OPD parchi was not found." and D.s1036_en("Parchi nahi mili.") == "The parchi was not found.")
chk = D.check_day(con, "2026-11-28")
h_en = D.cards_html(con, chk, {"user": "walk", "roles": ["checker"]}, True, "<div class='bad'>%s</div>" % hi)
h_hi = D.cards_html(con, chk, {"user": "walk", "roles": ["checker"]}, False, "<div class='bad'>%s</div>" % hi)
t("V07 his English page shows it in English; a Hindi page as it came", "A clinic ID is digits only" in h_en and hi not in h_en and hi in h_hi)
# --- Report baaki: one split per request while nothing is written
import flask                                             # noqa: E402
n = {"c": 0}
keep = L._s1036_split_before
def counting(con_):
    n["c"] += 1
    return keep(con_)
L._s1036_split_before = counting
try:
    with flask.Flask("walk").test_request_context("/"):
        a1 = L._s1029_split(con); a2 = L._s1029_split(con); c1 = n["c"]
        con.execute("CREATE TABLE IF NOT EXISTS walk_s1036 (x INTEGER)"); con.execute("INSERT INTO walk_s1036 VALUES (1)"); con.commit()
        L._s1029_split(con); c2 = n["c"]
    L._s1029_split(con); L._s1029_split(con); c3 = n["c"]
finally:
    L._s1036_split_before = keep
t("V08 one request: the X-ray match once; after a write, again; outside a request, every time", c1 == 1 and c2 == 2 and c3 == 4
  and a1 == a2 and a1 == keep(con), "%d %d %d" % (c1, c2, c3))
# --- the evening message names Report baaki's total when it differs
kb, kp = M._s1036_build_before, L.xray_pending
try:
    M._s1036_build_before = lambda mode: ({"staff": ("T", "2 ki photo nahi aayi. Kal 3 baje tak.")} if mode == "evening" else {"staff": ("M", "b")},
                                          {"x_due": 5, "x_in": 3})
    L.xray_pending = lambda con_: [{"day": DAY}] * 9
    e1 = M.build("evening"); m1 = M.build("morning")
    L.xray_pending = lambda con_: [{"day": DAY}] * 2
    e2 = M.build("evening")
    L.xray_pending = lambda con_: 1 / 0
    e3 = M.build("evening")
finally:
    M._s1036_build_before, L.xray_pending = kb, kp
t("V09 evening: 'Report baaki mein kul 9 X-ray' when it differs; not when equal; morning untouched; a fault: as before",
  e1[0]["staff"][1].endswith("Report baaki mein kul 9 X-ray.") and "kul" not in e2[0]["staff"][1] and m1[0]["staff"] == ("M", "b")
  and "kul" not in e3[0]["staff"][1])
# V10 the evening total on a READ-ONLY connection, slip_log fresh (as in the cron): the real Report baaki count is read
keep2 = M._s1036_build_before
for _f in ("_schema_done", "_emr_done", "_blood_done", "_pend_done", "_noid_done"):
    if hasattr(L, _f):
        setattr(L, _f, False)
try:
    M._s1036_build_before = lambda mode: ({"staff": ("T", "x.")}, {"x_due": 900, "x_in": 0})
    e4 = M.build("evening")
finally:
    M._s1036_build_before = keep2
t("V10 the evening total read on the cron's read-only connection", "report_baaki" in e4[1] and "Report baaki mein kul" in e4[0]["staff"][1],
  str(e4[1].get("report_baaki")))
print("RESULT %d/%d %s" % (ok, ok + bad, "GREEN" if bad == 0 else "RED"))
