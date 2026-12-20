#!/usr/bin/env python3
"""mutate_s1500.py <new code dir> <old code dir> <copy of finance.db> <copy of spine.db> -- each mutant of the kit's files must turn the walk red."""
import os, shutil, subprocess, sys, tempfile
NEW, OLD, DB, SP = [os.path.abspath(x) for x in sys.argv[1:5]]
WALK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "walk_s1500.py")
M = [("m1 a WhatsApp bill dated before is not held", "order_book.py", 'call = [x for x in ah if x["via"] not in S1178_MSG_VIAS]', "call = list(ah)"),
     ("m2 a call order's bill is held too", "order_book.py", 'call = [x for x in ah if x["via"] not in S1178_MSG_VIAS]', "call = []"),
     ("m3 the window 7 days", "order_book.py", 'return max(0, min(15, int(setting(con, "arrival.back_days", "2") or 2)))', "return 7"),
     ("m4 the dropped line before the newer order", "order_book.py", 'share(a, _s1500_ahead(by_sn, a, K, back, room) + [x for x in cands(a["sn"], a["day"], a["at"], K.keyset(a["item"])) if x["drop"] < a["day"]])',
      'share(a, [x for x in cands(a["sn"], a["day"], a["at"], K.keyset(a["item"])) if x["drop"] < a["day"]] + _s1500_ahead(by_sn, a, K, back, room))'),
     ("m5 his picks not read", "order_book.py", "        picks = _s1500_picks(con)\n", "        picks = {}\n"),
     ("m6 the switch not read", "order_book.py", 'return setting(con, "book.bill_before", "1").strip() != "0"', "return True"),
     ("m7 MATCH_AGREE from the start", "data_doctor.py", ', OB.setting(con, "book.match_from", "") or "")', ', "")'),
     ("m8 MATCH_AGREE not run", "data_doctor.py", "        out.extend(s1500_match_agree(con))", "        pass"),
     ("m9 a bill that served an older order runs ahead", "order_book.py",
      'ah = _s1500_ahead(by_sn, a, K, back, room) if back and not any(x["drop"] >= a["day"] and room(x, a["day"]) > 0 for x in cs) else []',
      'ah = _s1500_ahead(by_sn, a, K, back, room) if back else []'),
     ("m10 held only to the bill's own day", "order_book.py", 'held.append((max(x["drop"] for x in ah) + "T23:59:59", len(held), a))', 'held.append((a["day"] + "T23:59:59", len(held), a))')]
live = 0
for name, f, old, new in M:
    t = tempfile.mkdtemp(prefix="s1500m_"); d = os.path.join(t, "code"); shutil.copytree(NEW, d, symlinks=True)
    p = os.path.join(d, f); s = open(p, encoding="utf-8").read()
    if s.count(old) != 1:
        print("MUTANT-ANCHOR-MISSING", name); live += 1; shutil.rmtree(t); continue
    open(p, "w", encoding="utf-8").write(s.replace(old, new))
    db = os.path.join(t, "w.db"); shutil.copy(DB, db)
    r = subprocess.run([sys.executable, "-B", WALK, d, OLD, db, SP], capture_output=True, text=True, timeout=900).stdout
    reds = [l.split()[1] for l in r.splitlines() if l.startswith("RED")]
    print("%-52s %s" % (name, ("red: " + " ".join(sorted(set(reds)))) if reds else "LIVE (walk green)")); live += 0 if reds else 1
    shutil.rmtree(t, ignore_errors=True)
print("MUTANTS %d/%d red" % (len(M) - live, len(M)))
