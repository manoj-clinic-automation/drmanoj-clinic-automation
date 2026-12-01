"""walk_s1050.py -- S1050_FULL_MOBILE (S588, 01-Dec-2026). The tracker's push_patient_join.py from argv[1], the server's
finance_patient_sync.py from argv[2], a COPY of the database argv[3], scratch argv[4]. Made-up patients and made-up numbers only
(built from parts at run time); counts printed, never a number. Last line: RESULT n/m GREEN|RED. The control (the live
push_patient_join.py) goes red at M01."""
import csv, os, sqlite3, subprocess, sys
TRK, FIN, DBP, TMP = sys.argv[1:5]
os.makedirs(TMP, exist_ok=True)
sys.path.insert(0, TRK); sys.path.insert(1, FIN)
import push_patient_join as PJ                           # noqa: E402
import finance_patient_sync as FS                        # noqa: E402
ok = bad = 0


def t(name, cond, why=""):
    global ok, bad
    if cond:
        ok += 1; print("ok   %s" % name)
    else:
        bad += 1; print("FAIL %s %s" % (name, why))


t("M01 the patient workbook has a 'mobile' column, after the last four", "mobile" in PJ.MASTER_COLS
  and PJ.MASTER_COLS.index("mobile") == PJ.MASTER_COLS.index("mobile_last4") + 1)
good = "9" + "8" * 8 + "1"                               # a made-up ten-digit mobile
good2 = "7" + "0" * 8 + "2"
master = os.path.join(TMP, "patient_master.csv")
with open(master, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["Clinic_Specific_Id", "Patient_UID", "Patient_Name", "Mobile_Clean", "Mobile_Duplicate_Count", "Identity_Status",
                "First_Seen_Date", "Last_Seen_Date"])
    w.writerow(["S1050A", "U1", "WALK ONE", "+91 " + good, "0", "ok", "2026-11-01", "2026-12-01"])
    w.writerow(["S1050B", "U2", "WALK TWO", good2, "0", "ok", "2026-11-01", "2026-12-01"])
    w.writerow(["S1050C", "U3", "WALK THREE", "0581 2345678", "0", "ok", "2026-11-01", "2026-12-01"])
rows, c = PJ.build_master("walk-salt", master, os.path.join(TMP, "none.csv"))
i = PJ.MASTER_COLS.index("mobile")
t("M02 every row is as long as the header; the full number sits in its column", rows and all(len(r) == len(PJ.MASTER_COLS) for r in rows)
  and rows[0][i] == good and rows[1][i] == good2)
t("M03 the fingerprint and the last four still travel, unchanged", rows[0][PJ.MASTER_COLS.index("mobile_fp")] == PJ.fingerprint(good, "walk-salt")
  and rows[0][PJ.MASTER_COLS.index("mobile_last4")] == good[-4:])
t("M04 a landline-shaped number travels as nothing (no number invented)", rows[2][i] == "" and rows[2][PJ.MASTER_COLS.index("mobile_last4")] == "")
xl = PJ.write_workbook(os.path.join(TMP, PJ.MASTER_XLSX), PJ.MASTER_COLS, rows)
back = FS.read_workbook(xl)
con = sqlite3.connect(DBP); con.row_factory = sqlite3.Row
FS.ensure_columns(con)
r1 = FS.sync_patients(con, back); con.commit()
got = {r[0]: r[1] for r in con.execute("SELECT clinic_id, mobile FROM patient_ref WHERE clinic_id IN ('S1050A','S1050B','S1050C')")}
t("M05 the server's own sync stores the full number in patient_ref.mobile", got.get("S1050A") == good and got.get("S1050B") == good2
  and got.get("S1050C") == "", "%d rows" % len(got))
r2 = FS.sync_patients(con, back); con.commit()
t("M06 the same workbook again changes nothing", r2.get("updated", 0) == 0 and r2.get("inserted", 0) == 0 and r2.get("unchanged", 0) >= 3)
t("M07 the visit workbook is unchanged in shape", PJ.VISIT_COLS == ["visit_id", "visit_date", "clinic_id", "patient_uid", "mobile_fp",
                                                                    "had_procedure"])
st = subprocess.run([sys.executable, "-B", os.path.join(TRK, "push_patient_join.py"), "--selftest"], capture_output=True, text=True, timeout=60)
t("M08 the script's own selftest passes", st.returncode == 0, st.stdout[-120:])
print("RESULT %d/%d %s" % (ok, ok + bad, "GREEN" if bad == 0 else "RED"))
