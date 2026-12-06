#!/usr/bin/env python3
# walk_s1107.py -- kit S1107_BILL_NAME_MAP. On COPIES only: runs names_learn.py the way cron does (learn + fill = the backfill), then
# checks the map, the reader and the two nightly checks.  args: FIN_DIR COPY.db ASSETS.db SPINE.db [--control]
# --control: the same walk on the live (FROM) files -- most checks must go red.
import datetime as dt, json, os, shutil, sqlite3, subprocess, sys, tempfile
FIN, DB, ASSETS, SPINE = [os.path.abspath(x) for x in sys.argv[1:5]]
CONTROL = "--control" in sys.argv
_KD = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [FIN] + [x for x in sys.path if os.path.abspath(x or ".") not in (_KD, FIN)]
WIDE_FROM_DEFAULT = "2026-10-10"
res = []
def ok(code, cond, text):
    res.append(bool(cond)); print("%s %s %s" % ("ok  " if cond else "RED ", code, text)[:400])
def q(con, s, *a):
    return con.execute(s, a).fetchall()
def cols(con, t):
    return {r[1] for r in con.execute("PRAGMA table_info(%s)" % t)}

work = tempfile.mkdtemp(prefix="s1107w_", dir=os.environ.get("TMPDIR") or None)
try:
    db = os.path.join(work, "f.db"); shutil.copy(DB, db)
    adb = os.path.join(work, "a.db"); shutil.copy(ASSETS, adb)
    spdb = os.path.join(work, "sp.db"); shutil.copy(SPINE, spdb)
    con = sqlite3.connect(db)
    M0 = {(r[0], r[1]): r[2] for r in q(con, "SELECT supplier_norm, scan_norm, marg_item FROM s454_item_name")}
    # N12's set-up: one learnt name struck before the run (S488) -- it must stay out
    struck = sorted(M0)[0] if M0 else None
    if struck:
        con.execute("CREATE TABLE IF NOT EXISTS s454_item_name_struck (supplier_norm TEXT NOT NULL, scan_norm TEXT NOT NULL, scan_name TEXT, marg_item TEXT NOT NULL, struck_at TEXT NOT NULL, struck_by TEXT, PRIMARY KEY (supplier_norm, scan_norm, marg_item))")
        con.execute("INSERT OR IGNORE INTO s454_item_name_struck (supplier_norm, scan_norm, scan_name, marg_item, struck_at, struck_by) VALUES (?,?,?,?,?,?)", (struck[0], struck[1], struck[1], M0[struck], "2026-12-06T00:00:00", "walk"))
        con.execute("DELETE FROM s454_item_name WHERE supplier_norm=? AND scan_norm=?", struck)
        con.commit()
    con.close()
    env = dict(os.environ, FINANCE_DB=db, ASSETS_DB=adb, SPINE_DB=spdb, TZ="Asia/Kolkata")
    os.environ["ASSETS_DB"] = adb                              # the in-process checks read the same copy
    p = subprocess.run([os.environ.get("WALK_PY") or sys.executable, "-W", "ignore", "-B", "names_learn.py"], cwd=FIN, env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, timeout=1500)
    out = p.stdout.strip().splitlines()
    print("   run: " + " | ".join(out[-2:])[:300])
    con = sqlite3.connect(db); con.row_factory = sqlite3.Row
    have = cols(con, "s454_item_name")
    six = {"item_key", "certainty", "source", "times_seen", "first_seen", "last_seen"}
    rows = q(con, "SELECT * FROM s454_item_name")
    nokey = [r for r in rows if "item_key" in have and not r["item_key"]]
    ok("N01", six <= have and rows and not nokey, "the map carries its six columns, every learnt row keyed: %d rows, %d without a key" % (len(rows), len(nokey) if six <= have else -1))
    M1 = {(r["supplier_norm"], r["scan_norm"]): r["marg_item"] for r in rows}
    lost = [k for k in M0 if k != struck and k not in M1]; moved = [k for k in M0 if k in M1 and M1[k] != M0[k]]
    ok("N02", not lost and not moved, "no learnt name lost or changed: %d before, %d after, lost %d, changed %d" % (len(M0), len(M1), len(lost), len(moved)))
    sys.path[:] = [FIN] + [x for x in sys.path if os.path.abspath(x or ".") not in (_KD, FIN)]
    import item_check as IC, item_name as IN
    wide_from = getattr(IC, "WIDE_FROM", WIDE_FROM_DEFAULT)
    new = [k for k in M1 if k not in M0]
    acon = sqlite3.connect(adb)
    bad3, wide_n, info = [], 0, []
    for k in new:
        r = q(con, "SELECT bill_id, asset_bill_id FROM s454_item_name WHERE supplier_norm=? AND scan_norm=?", *k)[0]
        b = q(con, "SELECT * FROM purchase_bill WHERE id=?", r[0])
        if not b:
            continue
        b = dict(b[0]); n_p = q(acon, "SELECT COUNT(*) FROM bill_items WHERE bill_id=?", r[1])[0][0]; n_m = len(IC.marg_lines(con, b))
        if n_p != n_m:
            wide_n += 1
            if str(b["bill_date"])[:10] < wide_from:
                bad3.append((k, b["bill_date"]))
        info.append("%s | %s -> %s (%s, paper %d / Marg %d)" % (k[0][:14], k[1], M1[k], b["bill_date"], n_p, n_m))
    ok("N03", not bad3, "new names %d (%d from a paper whose line count differs from Marg's), none from such a paper before %s%s" % (len(new), wide_n, wide_from, (": " + str(bad3[:3])) if bad3 else ""))
    for x in info[:40]:
        print("      new: " + x)
    dis = []
    for k in new:
        r = q(con, "SELECT bill_id FROM s454_item_name WHERE supplier_norm=? AND scan_norm=?", *k)[0]
        for (d,) in q(con, "SELECT detail FROM purchase_sarvam_check WHERE bill_id=?", r[0]):
            try:
                its = json.loads(d or "{}").get("items", [])
            except ValueError:
                its = []
            for i in its:
                if IC.name_norm(i.get("scan_item")) == k[1] and i.get("marg_item") and (i.get("score") or 0) >= 0.9 and i["marg_item"] != M1[k]:
                    dis.append((k, M1[k], i["marg_item"]))
    ok("N04", not dis, "every new name agrees with the bill check's own reading of that line%s" % ((": " + str(dis[:3])) if dis else ""))
    seen_n = q(con, "SELECT COUNT(*) FROM s454_item_name_seen")[0][0] if "s454_item_name_seen" in {r[0] for r in q(con, "SELECT name FROM sqlite_master")} else -1
    ok("N05", seen_n > 0, "the seen table holds the learner's pairs: %d" % seen_n)
    sp = IN.Spine(spdb)
    try:
        import bill_name as BN
        f2 = BN.fill(con, sp)
        ok("N06", f2["changed"] == 0, "a second fill changes nothing (idempotent): %s" % f2)
    except Exception as e:
        BN = None; ok("N06", False, "a second fill: %r" % e)
    cur, _al = IN._table(sp)
    try:
        r0 = rows[0]; k0, c0 = IN.of_bill_line(con, r0["supplier_norm"], r0["scan_name"] or r0["scan_norm"], sp)
        live = [(k, d["name"]) for k, d in cur.items() if not d["gone"] and d["name"]]
        ex = [x for x in live if IN.key_of(x[1], sp) == x[0]][0]
        k1, c1 = IN.of_bill_line(con, "NO SUCH DEALER", ex[1], sp)
        k2, c2 = IN.of_bill_line(con, "NO SUCH DEALER", "1.00", sp)
        cand = [x for x in live if len(BN._fold_index(sp)[0].get(BN.fold(x[1]), ())) == 1 and IN.key_of(x[1] + " TAB 10X10", sp) not in cur]
        k3, c3 = IN.of_bill_line(con, "NO SUCH DEALER", cand[0][1] + " TAB 10X10", sp) if cand else ("", "none")
        amb = [f for f, v in BN._fold_index(sp)[0].items() if len(v) > 1]
        c4 = IN.of_bill_line(con, "NO SUCH DEALER", amb[0] + " TAB", sp)[1] if amb else "unsure"
        good = (c0 == "known" and k0 == IN.key_of(r0["marg_item"], sp) and c1 == "known" and k1 == ex[0] and c2 == "unsure" and k2 == ""
                and c3 == "likely" and k3 == cand[0][0] and c4 == "unsure")
        ok("N07", good, "the reader: map row %s . Marg's own name %s . '1.00' %s . '%s TAB 10X10' %s . two items folding alike %s"
           % (c0, c1, c2, cand[0][1] if cand else "-", c3, c4))
    except Exception as e:
        ok("N07", False, "the reader: %r" % e)
    try:
        base = {x[2] for x in IN.doctor_checks(con, spdb) if x[0] == "MAP_CONFLICT"}     # the real ones, before the walk injects any
        free = [r for r in rows if "%s | %s" % (r["supplier_norm"], r["scan_norm"]) not in base]
        r0, r1 = free[0], free[1]
        other = [d["name"] for k, d in cur.items() if not d["gone"] and k != IN.key_of(r0["marg_item"], sp)][0]
        con.execute("INSERT INTO s454_item_name_seen (supplier_norm, scan_norm, bill_id, asset_bill_id, marg_item, bill_date, seen_at) VALUES (?,?,?,?,?,?,?)",
                    (r0["supplier_norm"], r0["scan_norm"], -1, None, other, "2026-12-06", "walk"))
        con.execute("INSERT INTO s454_item_name_seen (supplier_norm, scan_norm, bill_id, asset_bill_id, marg_item, bill_date, seen_at) VALUES (?,?,?,?,?,?,?)",
                    (r1["supplier_norm"], r1["scan_norm"], -2, None, r1["marg_item"].lower() + ".", "2026-12-06", "walk"))
        f = IN.doctor_checks(con, spdb)
        mc = [x for x in f if x[0] == "MAP_CONFLICT"]
        hit = [x for x in mc if x[2] == "%s | %s" % (r0["supplier_norm"], r0["scan_norm"]) and x[1] == "red"]
        same = [x for x in mc if x[2] == "%s | %s" % (r1["supplier_norm"], r1["scan_norm"])]
        ok("N08", hit and not same, "MAP_CONFLICT: a paper pairing a learnt spelling with another item is red and named; the same item spelt another way is not (%d conflict(s) in all, %d real before)" % (len(mc), len(base)))
        con.execute("DELETE FROM s454_item_name_seen WHERE bill_id IN (-1,-2)"); con.commit()
        real = [x for x in IN.doctor_checks(con, spdb) if x[0] == "MAP_CONFLICT"]
        print("      real MAP_CONFLICT on the copy: %d %s" % (len(real), [x[2] for x in real][:5]))
    except Exception as e:
        ok("N08", False, "MAP_CONFLICT: %r" % e)
    try:
        a2 = sqlite3.connect(adb); today = dt.date.today().isoformat()
        r0 = rows[0]
        mx = a2.execute("SELECT COALESCE(MAX(id),0) FROM bills").fetchone()[0]
        ac = {r[1] for r in a2.execute("PRAGMA table_info(bills)")}
        def paper(pid, vendor, names):
            cc = [c for c in ("id", "stamp_no", "vendor", "kind", "status", "created_at", "submitted_at") if c in ac]
            vals = dict(id=pid, stamp_no="W-%d" % pid, vendor=vendor, kind="Pharmacy", status="captured", created_at=today + "T10:00:00", submitted_at=today + "T10:00:00")
            a2.execute("INSERT INTO bills (%s) VALUES (%s)" % (",".join(cc), ",".join("?" * len(cc))), [vals[c] for c in cc])
            for nm in names:
                a2.execute("INSERT INTO bill_items (bill_id, item_name, quantity, rate) VALUES (?,?,?,?)", (pid, nm, 1, 1))
        paper(mx + 1, r0["supplier_norm"], [r0["scan_name"] or r0["scan_norm"], "ZZQX NOTANITEM 5"])
        paper(mx + 2, r0["supplier_norm"], [r0["scan_name"] or r0["scan_norm"]])
        paper(mx + 3, r0["supplier_norm"], ["1.00", "33BRC-06"])
        a2.commit(); a2.close()
        f = IN.doctor_checks(con, spdb)
        u = {x[2]: x for x in f if x[0] == "BILL_NAME_UNSURE"}
        good = ("W-%d" % (mx + 1)) in u and "1 of 2 lines" in u["W-%d" % (mx + 1)][3] and ("W-%d" % (mx + 2)) not in u and ("W-%d" % (mx + 3)) not in u
        if not good:
            print("      N09 saw: %s" % [(k, v[3][:120]) for k, v in u.items()])
        ok("N09", good, "BILL_NAME_UNSURE: a new paper with one unknown line is amber '1 of 2'; an all-known paper and a junk-only paper are not (%d paper(s) in all)" % len(u))
        for x in [x for x in f if x[0] == "BILL_NAME_UNSURE" and not str(x[2]).startswith("W-")][:8]:
            print("      real unsure: %s %s" % (x[2], x[3][:150]))
    except Exception as e:
        ok("N09", False, "BILL_NAME_UNSURE: %r" % e)
    f = IN.doctor_checks(con, spdb)
    failed = [x for x in f if x[0] == "CHECK_FAILED"]
    codes = sorted({x[0] for x in f})
    ok("N10", not failed and set(codes) <= {"UNSURE_RENAME", "FLAG_OPEN", "SALE_NO_ITEM", "MAP_CONFLICT", "BILL_NAME_UNSURE"},
       "the nightly check's step-2 list runs whole: codes %s, CHECK_FAILED %d" % (codes, len(failed)))
    hb = q(con, "SELECT value FROM setting WHERE key='names.learn_last'")
    hbm = json.loads(hb[0][0]).get("map", {}) if hb else {}
    ok("N11", p.returncode == 0 and any(x.startswith("S1104 learn ") for x in out) and any(x.startswith("S1107 map: rows ") for x in out)
       and hbm and "error" not in hbm and hbm.get("spine"), "the cron way: both lines printed, the heartbeat carries the map's counts %s" % {k: hbm.get(k) for k in ("rows", "keyed", "seen")})
    ok("N12", struck is None or struck not in M1, "a struck name is never learnt again (%s)" % (struck[1] if struck else "none to strike"))
    sp.close(); con.close()
finally:
    shutil.rmtree(work, ignore_errors=True)
n, g = len(res), sum(res)
if CONTROL:
    print("CONTROL: %d/%d went red as they must" % (n - g, n))
else:
    print("S1107 walk %d/%d" % (g, n))
