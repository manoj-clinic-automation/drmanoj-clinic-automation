#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""measure_s1008.py -- kit S1008: READ-ONLY. What the kit's clinic_state_backup.py would take from the tracker's three trees,
by the kit's own walk: per tree the file count, the bytes, the largest file -- counts and sizes only, never a name.
    python3 measure_s1008.py <kit clinic_state_backup.py> [<tracker root, default /root/followup_tracker>]
Last line: MEASURE files=N bytes=B largest=L over=K   (over = files above the backup's 64 MB guard)"""
import importlib.util
import os
import sys

spec = importlib.util.spec_from_file_location("csb_measure", os.path.abspath(sys.argv[1]))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
root = sys.argv[2] if len(sys.argv) > 2 else "/root/followup_tracker"
cap = mod.MAX_FILE_MB_DEFAULT * 1024 * 1024
tf = tb = tl = to = 0
for real, opts in mod.TREE_OPTS.items():
    d = real.replace("/root/followup_tracker", root.rstrip("/"))
    if not os.path.isdir(d):
        print("tree %s: ABSENT" % opts["label"])
        tf = -1
        continue
    found, sec = mod._walk_tree(d, opts.get("skip_dirs") or ())
    sizes = [os.path.getsize(p) for p, _ in found]
    over = sum(1 for s in sizes if s > cap)
    print("tree %s: %d file(s) . %.1f MB . largest %.1f MB . secret-named skipped %d . over the guard %d"
          % (opts["label"], len(sizes), sum(sizes) / 1048576.0, (max(sizes) if sizes else 0) / 1048576.0, sec, over))
    if tf >= 0:
        tf += len(sizes)
    tb += sum(sizes)
    tl = max([tl] + sizes)
    to += over
print("MEASURE files=%d bytes=%d largest=%d over=%d" % (tf, tb, tl, to))
