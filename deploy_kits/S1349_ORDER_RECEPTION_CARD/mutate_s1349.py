#!/usr/bin/env python3
"""S1349 mutants: each breaks ONE rule and has a case only it turns red. python mutate_s1349.py <to porders_s454.py> <out dir>"""
import os, sys
src = open(sys.argv[1]).read(); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
M = {
 "m1_swapped": ('out["send_wa"], out["send_call"] = len(q), len(nonum) + len(call)', 'out["send_call"], out["send_wa"] = len(q), len(nonum) + len(call)'),
 "m2_no_withdrawn": ('out["send_wa"], out["send_call"] = len(q), len(nonum) + len(call)', 'out["send_wa"], out["send_call"] = len(q), len(nonum)'),
 "m3_writes": ('    out = dict(ok=True, kit=KIT_S1349,', '    _every_read(con)\n    con.execute("UPDATE setting SET value=value WHERE key=\'book.pages\'")\n    out = dict(ok=True, kit=KIT_S1349,'),
 "m4_no_frozen": ('        out["frozen"] = bool(order_rules._frozen(con))\n', '        out["frozen"] = False\n'),
 "m5_fault_zero": ('        print("S1349 order counts not read: %r" % (e,), file=sys.stderr)\n',
                   '        out["send_wa"] = out["send_call"] = 0\n'),
}
for k, (a, b) in M.items():
    assert src.count(a) == 1, k
    open(os.path.join(out, k + ".py"), "w").write(src.replace(a, b))
print("mutants:", " ".join(sorted(M)))
