"""walk_s1232.py -- kit S1232_UNKNOWN_ID_HOLD (Sanjeevni S670, 12-Dec-2026). The walk, on a COPY of the live finance.db.

    python walk_s1232.py CODE_DIR DB_COPY SCRATCH

CODE_DIR holds finance_ingest.py under test with its neighbours (/root/finance laid out). DB_COPY is copied again for every case
(the case writes only into its own copy under SCRATCH). Each case files a made-up test day (2030-01-0N, unit medical) and ingests
typed lines through the 'manual' adapter -- the same ingest_day the Marg exports go through.
  A  a bill with a clinic ID the patient list holds attaches to that patient; nothing created; no question opened.
  B  a bill with a clinic ID the list does NOT hold creates NO patient; the line rests on WALK-IN with its money; ONE open
     identity_dispute names the bill's own ID (no second one under WALK-IN).
  C  switch off (setting ingest.unknown_id_hold = 0): the old way -- a patient is created for the unknown ID.
  D  a bill with no ID and no name: WALK-IN as before, no question.
  E  the money: the day's sale_item total is the bills' total in every case above.
  F  the held bill of B has no second question under WALK-IN (the bill's own ID carries the one question).
Prints PASS/FAIL per case and FAILS n. The clock is pinned by the test days (2030); no 'today' is read by the cases.
"""
import importlib
import os
import shutil
import sqlite3
import sys

UNKNOWN = "WALKTEST-UNKNOWN"
NAME_B = "TESTPERSON ZZQX"


def fresh(src, scr, tag):
    p = os.path.join(scr, "w_%s.db" % tag)
    if os.path.exists(p):
        os.remove(p)
    s = sqlite3.connect("file:%s?mode=ro" % src, uri=True)
    d = sqlite3.connect(p)
    s.backup(d)
    s.close()
    d.close()
    con = sqlite3.connect(p)
    con.row_factory = sqlite3.Row
    return con


def day(con, d):
    con.execute("INSERT OR IGNORE INTO day_entry (unit,business_date,status,source,entered_by,entered_at) "
                "VALUES ('medical',?,'submitted','app','walk',?)", (d, d + "T10:00:00"))
    con.commit()


def main():
    code, src, scr = sys.argv[1:4]
    os.makedirs(scr, exist_ok=True)
    sys.path.insert(0, code)
    FI = importlib.import_module("finance_ingest")
    fails = 0

    def v(c, ok, why):
        nonlocal fails
        print("%s %s  %s" % ("PASS" if ok else "FAIL", c, why))
        fails += 0 if ok else 1

    base = sqlite3.connect("file:%s?mode=ro" % src, uri=True)
    known = base.execute("SELECT clinic_id, name FROM patient_ref WHERE patient_uid IS NOT NULL AND clinic_id GLOB '[0-9]*' "
                         "AND name IS NOT NULL AND name<>'' ORDER BY CAST(clinic_id AS INTEGER) DESC LIMIT 1").fetchone()
    assert not base.execute("SELECT 1 FROM patient_ref WHERE clinic_id=?", (UNKNOWN,)).fetchone(), "the made-up ID exists"
    base.close()

    def run(tag, d, lines, setting=None):
        con = fresh(src, scr, tag)
        if setting is not None:
            con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('ingest.unknown_id_hold', ?)", (setting,))
            con.commit()
        day(con, d)
        n0 = con.execute("SELECT COUNT(*) FROM patient_ref").fetchone()[0]
        res = FI.ingest_day(con, "medical", d, "manual", lines, run_by="walk")
        return con, n0, res

    # A
    con, n0, res = run("A", "2030-01-01", [dict(bill_no="W1232-A", bill_date="2030-01-01", clinic_id=known[0],
                                                  patient_name=known[1], amount="250", mode="cash")])
    r = con.execute("SELECT p.clinic_id FROM sale_item s JOIN patient_ref p ON p.id=s.patient_ref_id WHERE s.source_ref='W1232-A'").fetchone()
    nd = con.execute("SELECT COUNT(*) FROM identity_dispute WHERE bill_no='W1232-A'").fetchone()[0] if \
        con.execute("SELECT 1 FROM sqlite_master WHERE name='identity_dispute'").fetchone() else 0
    v("A", r and r[0] == known[0] and con.execute("SELECT COUNT(*) FROM patient_ref").fetchone()[0] == n0 and nd == 0,
      "known ID attaches to it (%s); patients +%d; questions %d" % ("yes" if r and r[0] == known[0] else "no", con.execute("SELECT COUNT(*) FROM patient_ref").fetchone()[0] - n0, nd))
    tot_a = con.execute("SELECT COALESCE(SUM(amount_p),0) FROM sale_item WHERE source_ref='W1232-A'").fetchone()[0]
    con.close()

    # B
    con, n0, res = run("B", "2030-01-02", [dict(bill_no="W1232-B", bill_date="2030-01-02", clinic_id=UNKNOWN,
                                                  patient_name=NAME_B, amount="408", mode="upi")])
    created = con.execute("SELECT COUNT(*) FROM patient_ref WHERE clinic_id=?", (UNKNOWN,)).fetchone()[0]
    r = con.execute("SELECT p.clinic_id, s.amount_p FROM sale_item s JOIN patient_ref p ON p.id=s.patient_ref_id WHERE s.source_ref='W1232-B'").fetchone()
    ds = con.execute("SELECT clinic_id, status, master_name FROM identity_dispute WHERE bill_no='W1232-B'").fetchall()
    own = [x for x in ds if x[0] == UNKNOWN and x[1] == "open"]
    v("B", created == 0 and r and r[0] == FI.WALK_IN and r[1] == 40800 and len(own) == 1,
      "unknown ID: patients created %d; line on %s Rs %s; questions %s" % (created, r[0] if r else None, (r[1] / 100) if r else None,
                                                                          [tuple(x) for x in ds]))
    walkin_q = [x for x in ds if x[0] == FI.WALK_IN]
    v("F", not walkin_q, "no second question under WALK-IN for that bill (%d)" % len(walkin_q))
    tot_b = r[1] if r else None
    con.close()

    # C
    con, n0, res = run("C", "2030-01-03", [dict(bill_no="W1232-C", bill_date="2030-01-03", clinic_id=UNKNOWN,
                                                  patient_name=NAME_B, amount="408", mode="upi")], setting="0")
    created = con.execute("SELECT COUNT(*) FROM patient_ref WHERE clinic_id=?", (UNKNOWN,)).fetchone()[0]
    v("C", created == 1, "switch off: the old way, a patient created for the unknown ID (%d)" % created)
    con.close()

    # D
    con, n0, res = run("D", "2030-01-04", [dict(bill_no="W1232-D", bill_date="2030-01-04", clinic_id=None, patient_name=None,
                                                  amount="120", mode="cash")])
    r = con.execute("SELECT p.clinic_id FROM sale_item s JOIN patient_ref p ON p.id=s.patient_ref_id WHERE s.source_ref='W1232-D'").fetchone()
    nd = con.execute("SELECT COUNT(*) FROM identity_dispute WHERE bill_no='W1232-D'").fetchone()[0] if \
        con.execute("SELECT 1 FROM sqlite_master WHERE name='identity_dispute'").fetchone() else 0
    v("D", r and r[0] == FI.WALK_IN and nd == 0, "no ID, no name: on %s; questions %d" % (r[0] if r else None, nd))
    con.close()

    v("E", tot_a == 25000 and tot_b == 40800, "the money stands: A Rs %s, B Rs %s" % ((tot_a or 0) / 100, (tot_b or 0) / 100))
    for f in os.listdir(scr):
        if f.startswith("w_") and f.endswith(".db"):
            os.remove(os.path.join(scr, f))
    print("FAILS %d" % fails)


if __name__ == "__main__":
    main()
