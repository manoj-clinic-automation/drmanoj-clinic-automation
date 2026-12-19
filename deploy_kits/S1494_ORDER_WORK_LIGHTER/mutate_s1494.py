#!/usr/bin/env python3
"""mutate_s1494.py <new code dir> <old code dir> <db> <spine> [from] [to] -- each change taken back or bent, one at a time; the walk must go red."""
import os, shutil, subprocess, sys, tempfile
K = os.path.dirname(os.path.abspath(__file__)); N, O, DB, SP = [os.path.abspath(x) for x in sys.argv[1:5]]
D, S, F, H, M, G, W = "darpan_book.py", "order_sheet.py", "order_flow_due.py", "order_short.py", "med_names.py", "shelf_figure.py", "work_seen.py"
L = [("behind", D, "    _s1494_behind(con, today)\n    return c[\"val\"]", "    return _s1494_make(con, today)"), ("behind", D, "    _s1494_behind(con, today)\n    return c[\"val\"]", "    return c[\"val\"]"),
     ("behind", D, "if wait or c[\"bad\"]:", "if c[\"bad\"]:"), ("behind", D, "if wait or c[\"bad\"]:", "if wait:"), ("behind", D, "if c[\"val\"] is None or c[\"day\"] != today.isoformat():", "if c[\"val\"] is None:"),
     ("behind", D, "    if age > ASK_S and (c[\"mark\"] is None or _s1494_mark(con) != c[\"mark\"]):\n        return _s1494_make(con, today)\n", ""), ("behind", D, "_s1494_mark(con) != c[\"mark\"]", "True"),
     ("behind", D, "        if _BUSY[\"on\"]:\n            return\n", ""), ("behind", D, "                log(\"S1494 behind\", e)\n                _CACHE[\"bad\"] = True\n", "                log(\"S1494 behind\", e)\n"),
     ("behind", D, "    if age < KEEP_S:", "    if False:"), ("tab", D, "lo = 1", "lo = 1") if False else ("behind", D, "mark=mark, bad=False", "mark=None, bad=False"),
     ("ensure", S, "    if db is not None and db in _S1494_MADE:", "    if False:"), ("ensure", S, "        if con.in_transaction:\n            con.commit()\n        return\n    _s1494", "        return\n    _s1494"),
     ("ensure", S, "    if db is not None and db in _S1494_MADE:", "    if _S1494_MADE:"), ("ensure", S, "        return str(r[2]) if r and r[2] else None", "        return str(r[2])"),
     ("tick", M, "        con.commit()                                          # S1494: the reading below takes seconds -- the write lock is not held through it\n", ""),
     ("tick", G, "        rows.append((E, item,", "        con.execute(\"UPDATE s577_shelf_gap SET at=at WHERE 0\")\n        rows.append((E, item,"), ("tick", G, "    con.executemany(", "    0 and con.executemany("),
     ("tick", M, "        con.commit()                                          # S1494: one bill's names and its mark together, saved at once\n", "") if False else ("tick", G, "int(bool(f.get(\"approx\"))), flagged, why, now))", "0, flagged, why, now))"),
     ("due", F, "if was == mark and until and stamp < until:", "if was == mark:"), ("due", F, "if was == mark and until and stamp < until:", "if False:"), ("due", F, "if was == mark and until and stamp < until:", "if until and stamp < until:"),
     ("due", F, "return \"%s|%s|%s|%s|%d\" % (now.date().isoformat(), fin, scans, sp, int(old))", "return \"%s|%s|%s|%s|%d\" % (now.date().isoformat(), fin, 0, sp, int(old))"),
     ("due", F, "con.execute(\"UPDATE order_flow_due SET at=?\", (stamp,))", "pass"), ("due", F, "\"order_book_event\", \"order_book_line\", \"order_carry\",\n             \"order_d1053", "\"order_book_event\", \"order_carry\",\n             \"order_d1053"),
     ("due", H, "    if mark is not None and _s1494_same(con, mark):", "    if True:"), ("due", W, "SKIP_COLS = {\"built_at\"}", "SKIP_COLS = set()"), ("due", W, "        if k in STAMP_KEYS or", "        if False and k in STAMP_KEYS or"),
     ("due", H, "               \"stock_shelf_fix\", \"stock_snapshot\", \"stock_start", "               \"stock_shelf_fix\", \"stock_start")]
lo, hi = int(sys.argv[5]) if len(sys.argv) > 5 else 1, int(sys.argv[6]) if len(sys.argv) > 6 else len(L); live = 0
for i, (part, f, a, b) in enumerate(L, 1):
    if not lo <= i <= hi: continue
    t = tempfile.mkdtemp(prefix="m1494_"); d = os.path.join(t, "c"); shutil.copytree(N, d)
    s = open(os.path.join(d, f), encoding="utf-8", newline="").read(); assert s.count(a) == 1, (i, f, s.count(a)); open(os.path.join(d, f), "w", encoding="utf-8", newline="").write(s.replace(a, b))
    r = subprocess.run([sys.executable, "-B", "-W", "ignore", os.path.join(K, "walk_s1494.py"), d, O, DB, SP], capture_output=True, text=True, env=dict(os.environ, W_PARTS=part))
    mine = {"behind": range(4, 14), "ensure": range(14, 18), "tick": range(18, 21), "due": range(21, 27), "tab": range(1, 4)}[part]
    red = [x.split()[1] for x in r.stdout.splitlines() if x.startswith("RED") and int(x.split()[1][1:]) in mine]; live += not red
    print("M%02d %-8s %s %s" % (i, f[:16], "red " + ",".join(red) if red else "ALIVE", part), flush=True); shutil.rmtree(t, ignore_errors=True)
print("MUTANTS %d-%d of %d, alive %d" % (lo, hi, len(L), live)); sys.exit(1 if live else 0)
