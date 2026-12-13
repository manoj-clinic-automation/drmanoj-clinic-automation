#!/usr/bin/env python3
"""S1274 mutants: each breaks ONE rule of the block; the walk must turn red. python mutate_s1274.py <to stock_app.py> <out dir>"""
import os, sys
src = open(sys.argv[1]).read(); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
M = {
 "m1_no_ttl": ("            if row and 0 <= now - float(row[0]) < lim:\n", "            if row:\n"),                                  # P3
 "m2_no_switch": ("        hit = dict.get(self, k)\n        if _s1274_off():\n            return hit if hit is not None else default\n",
                  "        hit = dict.get(self, k)\n"),                                                                                # P4
 "m3_no_guard": ("        except Exception as e:                                 # noqa: BLE001 -- the old road\n            _s1266_say(\"S1274 the shared proof could not be read: %s\" % e)\n",
                 "        except ZeroDivisionError:\n            pass\n"),                                                               # P5
 "m4_no_refresh": ("        lim = _S1274_REFRESH[0] or _S1274_TTL\n", "        lim = _S1274_TTL\n"),                                  # P7
 "m5_one_key": ("    return _h1274.md5(repr(ck).encode(\"utf-8\")).hexdigest()\n", "    return \"one\"\n"),                          # P6
}
for k, (a, b) in M.items():
    assert src.count(a) == 1, k
    open(os.path.join(out, k + ".py"), "w").write(src.replace(a, b))
print("mutants:", " ".join(sorted(M)))
