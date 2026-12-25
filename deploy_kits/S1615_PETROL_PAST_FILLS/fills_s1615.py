#!/usr/bin/env python3
"""fills_s1615.py <assets.db> [--dry | --undo] -- kit S1615_PETROL_PAST_FILLS (the parent, S767, 25-Dec-2026; his 12:18 IST).
The staff petrol page refused every Save from 19 to 25-Dec (S1613 repaired it). His two fills of those days, written as the page
itself writes a fill (rm_vfuel + an rm_audit line), by 'owner (S1615)':
    20-Dec-2026  Scooty  Rs 200        23-Dec-2026  Bike  Rs 200
A fill already there (the same vehicle, day and amount, not voided) is not written again. --undo voids the rows this kit wrote
(kept, voided_at / voided_by set) and says so. Prints one line per fill and 'S1615 <what> n'."""
import datetime as dt, json, sqlite3, sys
FILLS = (("scooty", "2026-12-20", 200.0), ("bike", "2026-12-23", 200.0))
WHO = "owner (S1615)"


def now():
    return (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d %H:%M:%S")


def main(db, mode):
    con = sqlite3.connect(db, timeout=30)
    con.row_factory = sqlite3.Row
    need = {"rm_vfuel": {"vehicle_id", "day", "rupees", "slip_file", "by_whom", "by_role", "at", "voided_at", "voided_by"},
            "rm_vehicle": {"id", "vkey"}, "rm_audit": {"at", "who", "job_id", "action", "detail"}}
    for t, cols in need.items():
        have = {r[1] for r in con.execute("PRAGMA table_info(%s)" % t)}
        if not cols <= have:
            print("S1615 REFUSED: table %s lacks %s" % (t, sorted(cols - have)))
            return 2
    n = 0
    if mode == "undo":
        for r in con.execute("SELECT id, day, rupees FROM rm_vfuel WHERE by_whom=? AND voided_at=''", (WHO,)).fetchall():
            con.execute("UPDATE rm_vfuel SET voided_at=?, voided_by=? WHERE id=?", (now(), WHO + " undo", r["id"]))
            con.execute("INSERT INTO rm_audit(at, who, job_id, action, detail) VALUES(?,?,?,?,?)",
                        (now(), WHO, None, "vfuel_voided", json.dumps({"fuel": r["id"], "why": "S1615 --undo"})))
            print("  voided fill %d (%s, Rs %g)" % (r["id"], r["day"], r["rupees"]))
            n += 1
        con.commit()
        print("S1615 UNDONE %d" % n)
        return 0
    for vkey, day, rup in FILLS:
        v = con.execute("SELECT id FROM rm_vehicle WHERE vkey=?", (vkey,)).fetchone()
        if v is None:
            print("S1615 REFUSED: no vehicle %s" % vkey)
            con.rollback()
            return 2
        have = con.execute("SELECT id FROM rm_vfuel WHERE vehicle_id=? AND day=? AND rupees=? AND voided_at=''", (v["id"], day, rup)).fetchone()
        if have:
            print("  %s %s Rs %g: already there (fill %d)" % (vkey, day, rup, have["id"]))
            continue
        if mode == "dry":
            print("  %s %s Rs %g: would be written" % (vkey, day, rup))
            n += 1
            continue
        fid = con.execute("INSERT INTO rm_vfuel(vehicle_id, day, rupees, slip_file, by_whom, by_role, at) VALUES(?,?,?,'',?,?,?)",
                          (v["id"], day, rup, WHO, "owner", now())).lastrowid
        con.execute("INSERT INTO rm_audit(at, who, job_id, action, detail) VALUES(?,?,?,?,?)",
                    (now(), WHO, None, "vfuel_added", json.dumps({"fuel": fid, "vehicle": vkey, "day": day, "rupees": rup,
                                                                  "by": "S1615 (his word 25-Dec 12:18; the staff page refused it then)"})))
        print("  %s %s Rs %g: written (fill %d)" % (vkey, day, rup, fid))
        n += 1
    if mode == "dry":
        con.rollback()
        print("S1615 DRY %d" % n)
    else:
        con.commit()
        print("S1615 WRITTEN %d" % n)
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], "dry" if "--dry" in sys.argv else ("undo" if "--undo" in sys.argv else "write")))
