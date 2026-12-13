#!/usr/bin/env python3
"""S1266 mutants: each breaks ONE rule of the block; the walk must turn red on that rule's check. python mutate_s1266.py <to stock_app.py> <out dir>"""
import os, sys
src = open(sys.argv[1]).read(); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
M = {
 "m1_no_stamp": ("    if _s1266_stamp(con, root) != stamp:\n        return None\n", ""),                       # C5 red
 "m2_no_ttl": ("    if not (0 <= now - float(at) < _S1266_TTL):\n        return None\n", ""),             # C6 red
 "m3_no_switch": ("    if not cid or _s1266_off():\n", "    if not cid:\n"),                                  # C7 red
 "m5_no_root": ("    if _s1266_root_now(con, cid) != int(root):\n        return None\n", ""),                    # C11 red
 "m4_no_guard": ("        row = _s1266_get(cid)\n        d = _s1266_fresh(con, row, cid)\n        if d is not None:\n            return d\n    except Exception as e:",
                 "        pass\n    except Exception as e:\n        raise\n    row = _s1266_get(cid)\n    d = _s1266_fresh(con, row, cid)\n    if d is not None:\n        return d\n    if 0:"),  # C8 red
}
for k, (a, b) in M.items():
    assert src.count(a) == 1, k
    open(os.path.join(out, k + ".py"), "w").write(src.replace(a, b))
print("mutants:", " ".join(sorted(M)))
