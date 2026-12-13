#!/usr/bin/env python3
# walk_s1290.py -- kit S1290_RAJESH_HICL on a MADE-UP database: the box's own licences.py / renewals_one.py (--live) give the tables;
# a made-up vendor 'Rakesh (HICL)' with a made-up phone, PI Dr Manoj pointing at it as S1279 left it, and an unrelated vendor. The kit's
# data_s1290.py (--files; absent = the CONTROL, every check red) is then run on it. Temp folder only.
#   python3 walk_s1290.py --live /root/assetapp --files <dir with data_s1290.py> [--expect-red]
import hashlib, importlib.util, os, shutil, sqlite3, subprocess, sys, tempfile
A = sys.argv[1:]
LIVE, FILES, RED = A[A.index("--live") + 1], A[A.index("--files") + 1], "--expect-red" in A
T = tempfile.mkdtemp(prefix="w1290_")
RES = []


def chk(n, fn):
    try:
        RES.append((bool(fn()), n, ""))
    except Exception as ex:                                            # noqa: BLE001
        RES.append((False, n, "%s: %s" % (type(ex).__name__, str(ex)[:120])))


def load(name):
    sp = importlib.util.spec_from_file_location("w1290_" + name, os.path.join(LIVE, name + ".py"))
    m = importlib.util.module_from_spec(sp)
    sys.dont_write_bytecode = True
    sp.loader.exec_module(m)
    return m


try:
    ro, lic = load("renewals_one"), load("licences")
    lic.RN = ro
    dbp = os.path.join(T, "assets.db")
    db = sqlite3.connect(dbp)
    db.row_factory = sqlite3.Row
    db.execute("CREATE TABLE vendors(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, phone TEXT, email TEXT, address TEXT, gstin TEXT, notes TEXT, created_at TEXT)")
    for s in tuple(ro.DDL) + tuple(lic.DDL) + tuple(lic.S1279_DDL):
        db.execute(s)
    PH = str(7 * 10 ** 9 + 12345678)
    db.execute("INSERT INTO vendors(name, phone, notes) VALUES('Rakesh (HICL)', ?, 'walk')", (PH,))
    db.execute("INSERT INTO vendors(name, phone) VALUES('Variety Stationers', ?)", (PH,))
    PM = ro.add_item(db, "Professional Indemnity - Dr. Manoj", "Clinic", "2099-04-27", source="licences", who="walk")
    PB = ro.add_item(db, "Professional Indemnity - Bhawna", "Clinic", "2099-04-27", source="licences", who="walk")
    rk = db.execute("SELECT id FROM vendors WHERE name='Rakesh (HICL)'").fetchone()[0]
    vv = db.execute("SELECT id FROM vendors WHERE name='Variety Stationers'").fetchone()[0]
    lic.put_meta(db, PM, vendor_id=rk, issuer="Rakesh (HICL)", vmode="auto", v_wa=1, v_em=0, updated_by="walk")
    lic.put_meta(db, PB, vendor_id=vv, issuer="Variety Stationers", vmode="auto", v_wa=1, v_em=0, updated_by="walk")
    lic.put_plan(db, PM, who="walk", wa_stages="1m", wa_name="Rakesh", wa_label="Dr Manoj Agarwal ki Professional Indemnity policy")
    lic.put_plan(db, PB, who="walk", wa_stages="1m,7d", wa_name="Namit", wa_label="x")
    db.commit()
    db.close()
    S = os.path.join(FILES, "data_s1290.py")

    def run(*extra):
        r = subprocess.run([sys.executable, "-B", S, "--db", dbp] + list(extra), capture_output=True, text=True, timeout=120)
        return r.returncode, r.stdout

    def q(sql, args=()):
        d = sqlite3.connect(dbp)
        v = d.execute(sql, args).fetchone()
        d.close()
        return v[0] if v else None
    m0 = hashlib.md5(open(dbp, "rb").read()).hexdigest()
    rc, dry = run("--dry")
    chk("01 dry run: 2 lines (the vendor, Dr Manoj's PI), nothing written",
        lambda: rc == 0 and dry.strip().endswith("DONE 2") and hashlib.md5(open(dbp, "rb").read()).hexdigest() == m0)
    rc, c0 = run("--check")
    chk("02 before: CHECK NOT YET", lambda: c0.strip() == "CHECK NOT YET")
    rc, o1 = run()
    chk("03 the run: DONE 2", lambda: rc == 0 and o1.strip().endswith("DONE 2"))
    chk("04 the vendor is 'Rajesh (HICL)', the same row, its phone untouched; no 'Rakesh' left",
        lambda: q("SELECT id FROM vendors WHERE name='Rajesh (HICL)'") == rk and q("SELECT phone FROM vendors WHERE id=?", (rk,)) == PH
        and q("SELECT COUNT(*) FROM vendors WHERE name='Rakesh (HICL)'") == 0)
    chk("05 Dr Manoj's PI: issued by 'Rajesh (HICL)', greeting 'Rajesh', a history line",
        lambda: q("SELECT issuer FROM lic_meta WHERE item_id=?", (PM,)) == "Rajesh (HICL)" and q("SELECT wa_name FROM lic_plan WHERE item_id=?", (PM,)) == "Rajesh"
        and q("SELECT COUNT(*) FROM lic_event WHERE item_id=? AND text LIKE '%Rajesh%'", (PM,)) == 1)
    chk("06 Dr Bhawna's PI and Variety Stationers untouched",
        lambda: q("SELECT issuer FROM lic_meta WHERE item_id=?", (PB,)) == "Variety Stationers" and q("SELECT wa_name FROM lic_plan WHERE item_id=?", (PB,)) == "Namit"
        and q("SELECT COUNT(*) FROM lic_event WHERE item_id=?", (PB,)) == 0 and q("SELECT COUNT(*) FROM vendors WHERE name='Rajesh (HICL)'") == 1)
    rc, o2 = run()
    rc3, c1 = run("--check")
    chk("07 a second run: DONE 0; CHECK OK", lambda: o2.strip().endswith("DONE 0") and c1.strip() == "CHECK OK")
    chk("08 the WhatsApp text now greets Rajesh", lambda: "Namaste Rajesh ji" in lic.wa_text(
        {"wa_name": q("SELECT wa_name FROM lic_plan WHERE item_id=?", (PM,)), "wa_label": "x"}, {"what": "x", "expires_on": "2099-04-27"}, "1m", 30))
finally:
    shutil.rmtree(T, ignore_errors=True)
bad = [n for ok, n, _ in RES if not ok]
for ok, n, why in RES:
    print(("GREEN " if ok else "RED   ") + n + ((" -- " + why) if why else ""))
if RED:
    print("CONTROL: %d went red as they must" % len(bad) if len(bad) == len(RES) else "CONTROL WRONG: %s" % ",".join(n[:2] for ok, n, _ in RES if ok))
    sys.exit(0 if len(bad) == len(RES) else 1)
print("WALK: %d green, %d red" % (len(RES) - len(bad), len(bad)))
sys.exit(0 if not bad else 1)
