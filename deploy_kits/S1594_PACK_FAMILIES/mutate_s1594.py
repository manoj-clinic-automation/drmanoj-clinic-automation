#!/usr/bin/env python3
# mutate_s1594.py -- each mutant breaks one rule of S1594; the walk must go red on every one. usage: mutate_s1594.py NEWDIR CTLDIR DB WALK
import os, shutil, subprocess, sys, tempfile
NEW, CTL, DB, WALK = sys.argv[1:5]
M = [("m1 family rows in same_items", "med_names.py", '''                                " AND COALESCE(why,'') NOT LIKE ?", (n, n, FAMILY_LIKE)):''', '''                                "", (n, n)):'''),
     ("m2 a same-pack pair asked", "med_names.py", "if not pa or not pb or pa == pb:", "if not pa or not pb:"),
     ("m3 the oldest pack made current", "med_names.py", "return max(keys, key=rank)", "return min(keys, key=rank)"),
     ("m4 red while held", "med_names.py", '"red" if on else "amber"', '"red"'),
     ("m5 learn() without the families", "med_names.py", "        learn_families(con, now)                              # S1594", "        pass                                                  # S1594"),
     ("m6 a rename pair asked", "med_names.py", " or (p in asked and not asked_too) or p in rn:", " or (p in asked and not asked_too):"),
     ("m7 an ask counted on its own morning", "med_names.py", 'if str(at or "")[:10] < today:', 'if str(at or "")[:10] <= today:'),
     ("m8 the ask names the old pack", "med_names.py", 'old = r["form"] if nm(cur) == nm(r["item"]) else r["item"]', 'old, cur = cur, (r["form"] if nm(cur) == nm(r["item"]) else r["item"])'),
     ("m9 the night check not run", "data_doctor.py", '    guard("S2g", s2g_families, con)\n', ''),
     ("m11 family rows in order_flow.identity", "order_flow.py", " AND COALESCE(why,'') NOT LIKE ?\",\n                                ('%\"how\": \"family\"%',)):", "\"):"),
     ("m10 the seed skips asked pairs", "med_names.py", "candidates(con, il, asked_too=bool(seed))", "candidates(con, il)")]
bad = 0
for name, f, a, b in M:
    d = tempfile.mkdtemp(prefix="m1594_")
    try:
        for x in os.listdir(NEW):
            if x.endswith((".py", ".json", ".html")):
                shutil.copy2(os.path.join(NEW, x), d)
        p = os.path.join(d, f)
        s = open(p, encoding="utf-8").read()
        if s.count(a) != 1:
            print("RED %s: anchor found %d times" % (name, s.count(a))); bad += 1; continue
        open(p, "w", encoding="utf-8").write(s.replace(a, b))
        out = subprocess.run([sys.executable, "-W", "ignore", "-B", WALK, d, CTL, DB], capture_output=True, text=True, timeout=160).stdout
        reds = [l.split()[1] for l in out.splitlines() if l.startswith("RED")]
        print("%s %s -> red %s" % ("ok " if reds else "RED", name, reds[:4] or "NONE"))
        bad += 0 if reds else 1
    finally:
        shutil.rmtree(d, ignore_errors=True)
print("MUTANTS %d/%d red" % (len(M) - bad, len(M)))
