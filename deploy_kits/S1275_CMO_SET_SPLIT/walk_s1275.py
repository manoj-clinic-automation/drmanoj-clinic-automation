#!/usr/bin/env python3
# walk_s1275.py -- kit S1275_CMO_SET_SPLIT on a MADE-UP database: the box's own licences.py / renewals_one.py (--live) give the tables
# and seed the two CMO sets exactly as S1273's data step did; every line then carries a made-up file (as the 13-Dec uploads did, NK's
# fire bill excepted). The kit's data_s1275.py (--files; absent = the CONTROL, every check red) is then run on it. Temp folder only.
#   python3 walk_s1275.py --live /root/assetapp --files <dir with data_s1275.py> [--expect-red]
import hashlib, importlib.util, os, shutil, sqlite3, subprocess, sys, tempfile
A = sys.argv[1:]
LIVE, FILES, RED = A[A.index("--live") + 1], A[A.index("--files") + 1], "--expect-red" in A
T = tempfile.mkdtemp(prefix="w1275_")
RES = []


def chk(n, fn):
    try:
        RES.append((bool(fn()), n, ""))
    except Exception as ex:                                            # noqa: BLE001
        RES.append((False, n, "%s: %s" % (type(ex).__name__, str(ex)[:120])))


def load(name):
    sp = importlib.util.spec_from_file_location("w1275_" + name, os.path.join(LIVE, name + ".py"))
    m = importlib.util.module_from_spec(sp)
    sys.dont_write_bytecode = True
    sp.loader.exec_module(m)
    return m


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


try:
    ro, lic = load("renewals_one"), load("licences")
    lic.RN = ro
    dbp = os.path.join(T, "assets.db")
    db = sqlite3.connect(dbp)
    db.row_factory = sqlite3.Row
    for s in tuple(ro.DDL) + tuple(lic.DDL) + tuple(lic.S1273_DDL):
        db.execute(s)
    C = ro.add_item(db, "Clinic registration CMO/UPMC (5-yearly)", "Clinic", "2099-06-06", source="licences", who="walk")
    N = ro.add_item(db, "NK Pathology registration CMO/UPMC (5-yearly)", "NK Pathology", "2099-06-06", source="licences", who="walk")
    db.commit()
    lic.heal_s1273(db)
    db.execute("UPDATE lic_set_paper SET file='renewals/walk_' || id || '.pdf', file_by='Walk owner', file_at='2026-12-13 17:55:00' WHERE name<>'Fire extinguisher bill (missing)'")
    db.commit()
    db.close()
    S = os.path.join(FILES, "data_s1275.py")

    def run(*extra):
        r = subprocess.run([sys.executable, "-B", S, "--db", dbp] + list(extra), capture_output=True, text=True, timeout=120)
        return r.returncode, r.stdout

    def rows(grp):
        d = sqlite3.connect(dbp)
        d.row_factory = sqlite3.Row
        q = d.execute("SELECT p.* FROM lic_set_paper p JOIN lic_set s ON s.id=p.set_id JOIN renewal_item i ON i.id=s.item_id "
                      "WHERE i.grp=? AND p.voided_at IS NULL ORDER BY p.sort, p.id", (grp,)).fetchall()
        d.close()
        return q
    m0 = md5(dbp)
    O = {}
    chk("01 --check on the set as S1273 left it: RED (the old shape)", lambda: run("--check")[0] == 1 and "CHECK RED" in run("--check")[1])
    chk("02 the dry run: says 5 renames, 11 new lines, 5 drafts + the HFR stub taken off; writes nothing",
        lambda: (lambda rc, o: rc == 0 and o.strip().endswith("DONE 22") and o.count("->") == 5 and o.count("+ '") == 11
                 and o.count("typed draft") == 5 and o.count("2 KB stub") == 1)(*run("--dry")) and md5(dbp) == m0)
    chk("03 the run: DONE 22; --check OK", lambda: (O.update(r=run()) or True) and O["r"][1].strip().endswith("DONE 22") and run("--check")[0] == 0)
    chk("04 the clinic: 17 lines in order, Photo then Signature at the end, both fresh, neither with a file",
        lambda: (lambda r: len(r) == 17 and [x["name"] for x in r][-2:] == ["Photo", "Signature"] and all(x["fresh"] for x in r[-2:])
                 and not r[-2]["file"] and not r[-1]["file"] and [x["sort"] for x in r] == list(range(1, 18)))(rows("Clinic")))
    chk("05 the clinic: the two typed affidavits off; every other line keeps its file (13)",
        lambda: (lambda r: sum(1 for x in r if x["file"]) == 13 and all(not x["file"] for x in r if "affidavit" in x["name"]))(rows("Clinic")))
    NKN = ["Application (06-06-2025)", "Previous CMO registration 2024-25", "Owner’s affidavit", "Doctor’s affidavit", "MBBS degree",
           "MBBS registration (UPMC)", "Aadhaar", "HPR card", "HFR", "Paramedic Parvesh Kumari: affidavit", "Paramedic Parvesh Kumari: Aadhaar",
           "Paramedic Parvesh Kumari: high school", "Paramedic Parvesh Kumari: intermediate", "Paramedic Parvesh Kumari: internship completion",
           "Paramedic Parvesh Kumari: provisional registration", "Paramedic Parvesh Kumari: SMF registration",
           "Paramedic Parvesh Kumari: AHPR details", "Paramedic Parvesh Kumari: signature", "Pollution Board authorisation (one-time)",
           "Envirad waste certificate", "Fire extinguisher bill (missing)", "Electricity bill", "Lab layout", "Yellow board", "Photo", "Signature"]
    chk("06 NK Pathology: 26 lines, exactly in this order (each part right after where its joined line was)",
        lambda: [x["name"] for x in rows("NK Pathology")] == NKN)
    chk("07 NK Pathology: 7 lines keep their file; the affidavits, the HFR stub and every split part wait for their own paper",
        lambda: (lambda r: sum(1 for x in r if x["file"]) == 7 and all(not x["file"] for x in r if x["name"] in
                 ("HFR", "Owner’s affidavit", "Doctor’s affidavit", "Paramedic Parvesh Kumari: affidavit", "MBBS degree", "Aadhaar", "Photo")))(rows("NK Pathology")))
    chk("08 the fresh marks: the paramedic's 8 and HPR / MBBS registration not fresh; Photo and Signature fresh",
        lambda: (lambda r: sum(1 for x in r if x["name"].startswith("Paramedic Parvesh Kumari: ")) == 9 and sum(1 for x in r if x["name"] in ("Photo", "Signature", "HPR card", "MBBS registration (UPMC)")) == 4
                 and all(not x["fresh"] for x in r if x["name"].startswith("Paramedic Parvesh Kumari: ") and x["name"] != "Paramedic Parvesh Kumari: affidavit")
                 and all(not x["fresh"] for x in r if x["name"] in ("HPR card", "MBBS registration (UPMC)"))
                 and all(x["fresh"] for x in r if x["name"] in ("Photo", "Signature")))(rows("NK Pathology")))
    chk("09 one history line per licence", lambda: (lambda d: d.execute("SELECT COUNT(*) FROM lic_event WHERE by_whom LIKE 'S1275%'").fetchone()[0] == 2)(sqlite3.connect(dbp)))
    m1 = md5(dbp)
    chk("10 a second run: DONE 0, nothing written", lambda: run()[1].strip().endswith("DONE 0") and md5(dbp) == m1)

    def signed():
        d = sqlite3.connect(dbp)
        d.execute("UPDATE lic_set_paper SET file='renewals/walk_signed.pdf', file_by='Walk owner', file_at='2026-12-13 19:00:00' WHERE name='Owner’s affidavit'")
        d.commit()
        d.close()
        return md5(dbp)
    chk("11 after a signed affidavit is put on later, a third run still changes nothing and --check stays OK",
        lambda: (lambda m: run()[1].strip().endswith("DONE 0") and md5(dbp) == m and run("--check")[1].strip() == "CHECK OK")(signed()))
    bad = os.path.join(T, "bad.db")
    shutil.copy(dbp, bad)

    def odd():
        d = sqlite3.connect(bad)
        d.execute("UPDATE lic_set_paper SET name='Walk odd line' WHERE name='HPR card'")
        d.commit()
        d.close()
        m = md5(bad)
        r = subprocess.run([sys.executable, "-B", S, "--db", bad], capture_output=True, text=True, timeout=120)
        return r.returncode == 1 and "REFUSED" in r.stdout and md5(bad) == m
    chk("12 a set in neither shape is refused, nothing written", odd)
    keep = os.path.join(T, "keep.db")

    def early_signed():
        d0 = sqlite3.connect(dbp)
        d0.close()
        sh = sqlite3.connect(keep)
        for s2 in tuple(ro.DDL) + tuple(lic.DDL) + tuple(lic.S1273_DDL):
            sh.execute(s2)
        ro.add_item(sh, "Clinic registration CMO/UPMC (5-yearly)", "Clinic", "2099-06-06", source="licences", who="walk")
        ro.add_item(sh, "NK Pathology registration CMO/UPMC (5-yearly)", "NK Pathology", "2099-06-06", source="licences", who="walk")
        sh.commit()
        sh.row_factory = sqlite3.Row
        lic.heal_s1273(sh)
        sh.execute("UPDATE lic_set_paper SET file='renewals/walk_' || id || '.pdf', file_at='2026-12-13 17:55:00'")
        sh.execute("UPDATE lic_set_paper SET file='renewals/walk_signed_early.pdf', file_at='2026-12-13 18:30:00' WHERE name='Doctor’s affidavit'")
        sh.commit()
        sh.close()
        r = subprocess.run([sys.executable, "-B", S, "--db", keep], capture_output=True, text=True, timeout=120)
        k = sqlite3.connect(keep)
        f = [x[0] for x in k.execute("SELECT file FROM lic_set_paper WHERE name='Doctor’s affidavit'")]
        k.close()
        return r.returncode == 0 and f == ["renewals/walk_signed_early.pdf"] * 2
    chk("13 a signed paper put on AFTER his word 18:03 (before this install) is never taken off", early_signed)
finally:
    shutil.rmtree(T, ignore_errors=True)
for ok, n, why in RES:
    print(("OK  " if ok else "RED ") + n + ((" -- " + why) if why else ""))
g = sum(1 for r in RES if r[0])
if RED:
    print("CONTROL: %d went red as they must" % len(RES) if g == 0 else "CONTROL WRONG: %d stayed green" % g)
else:
    print("WALK: %d green, %d red" % (g, len(RES) - g))
