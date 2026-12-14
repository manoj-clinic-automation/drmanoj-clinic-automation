#!/usr/bin/env python3
"""S1344 mutants: each breaks ONE rule and has a case only it turns red. python mutate_s1344.py <to carry_close_night.py> <out dir>"""
import os, sys
src = open(sys.argv[1]).read(); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
M = {
 "m1_reads_only": ('        n = OT.s1182_close(con, now, who="night")\n', '        n = len(OT.s1182_settled(con, now))\n'),
 "m2_no_switch": ('    for off in OFFS:\n        if os.path.exists(off):', '    for off in OFFS[:1]:\n        if os.path.exists(off):'),
 "m3_fault_fails": ('        print("%s %s: nothing closed -- %s: %s" % (stamp.isoformat(" ")[:16], KIT, type(e).__name__, str(e)[:160]))\n',
                    '        print("%s %s: nothing closed -- %s: %s" % (stamp.isoformat(" ")[:16], KIT, type(e).__name__, str(e)[:160]))\n        return 1\n'),
 "m4_closes_all": ('        n = OT.s1182_close(con, now, who="night")\n',
                   '        n = OT.s1182_close(con, now, who="night")\n        con.execute("UPDATE order_carry SET dropped_at=\'x\', dropped_by=\'m4\' WHERE done_at IS NULL AND dropped_at IS NULL"); con.commit()\n'),
}
for k, (a, b) in M.items():
    assert src.count(a) == 1, k
    open(os.path.join(out, k + ".py"), "w").write(src.replace(a, b))
print("mutants:", " ".join(sorted(M)))
