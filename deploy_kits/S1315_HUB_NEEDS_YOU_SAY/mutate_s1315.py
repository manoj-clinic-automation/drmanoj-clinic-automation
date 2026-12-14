#!/usr/bin/env python3
"""S1315 mutants: each breaks ONE rule; the walk must turn red. python mutate_s1315.py <to sanjeevni_approvals.py> <out dir>"""
import os, sys
src = open(sys.argv[1]).read(); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
M = {
 "m1_not_returned": ("lines=lines + info + unread, count=len(lines)", "lines=lines + info, count=len(lines)"),
 "m2_red_not_grey": ('unread.append(dict(cls="info", target="",', 'unread.append(dict(cls="warn", target="",'),
 "m3_one_silent": ("            _s1315_unread(unread, 'The stock watch', _e1315)\n", "            pass\n"),
}
for k, (a, b) in M.items():
    assert src.count(a) == 1, k
    open(os.path.join(out, k + ".py"), "w").write(src.replace(a, b))
print("mutants:", " ".join(sorted(M)))
