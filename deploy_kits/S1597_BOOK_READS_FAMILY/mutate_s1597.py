#!/usr/bin/env python3
# mutate_s1597.py -- each mutant breaks one rule of S1597; the walk must go red on every one. usage: mutate_s1597.py NEWDIR CTLDIR DB WALK
import os, shutil, subprocess, sys, tempfile
NEW, CTL, DB, WALK = sys.argv[1:5]
F = "order_book.py"
M = [("m1 no tablet count", "q = float(a[\"qty\"]) * float(pa) / float(px)", "q = float(a[\"qty\"])"),
     ("m2 own pack not first", "            continue                                              # its own pack has an open line", "            pass                                                  # its own pack has an open line"),
     ("m3 no rule c window", "or (d1 - d0).days > back or", "or"),
     ("m4 the switch ignored", 'return setting(con, "book.families", "1").strip() != "0"', "return True"),
     ("m5 the rest not given back", 'a["qty"] = max(0.0, float(a["qty"]) - used * float(px) / float(pa))', 'a["qty"] = 0.0'),
     ("m6 the words not changed", 'return "came as %s (%s) on bill %s" % (fm[0], fm[1], w[len("came on bill "):])', "return w"),
     ("m7 a missing line takes it", " or x[\"arrived_by\"].startswith(\"owner:\") or x[\"missing\"]:\n        return False", " or x[\"arrived_by\"].startswith(\"owner:\"):\n        return False"),
     ("m8 a fault not caught", "    except Exception as e:                                        # noqa: BLE001 -- fail-soft: nothing more given\n        log(\"s1597 family\", e)", "    except ZeroDivisionError as e:\n        log(\"s1597 family\", e)"),
     ("m9 not hooked", "_s1500_claim_before_s1597 = _s1500_claim\n", "_s1500_claim_before_s1597 = _s1500_claim\n_s1597_hook_off = True\n")]
M[-1] = ("m9 not hooked", "        n += _s1597_family(con, L, marg, give, K, events)", "        n += 0")
bad = 0
for name, a, b in M:
    d = tempfile.mkdtemp(prefix="m1597_")
    try:
        for x in os.listdir(NEW):
            if x.endswith((".py", ".json")):
                shutil.copy2(os.path.join(NEW, x), d)
        p = os.path.join(d, F)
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
