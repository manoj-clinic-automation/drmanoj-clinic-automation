#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""undo_state_s1008.py -- kit S1008, run by the installer's --undo ONLY, after the old clinic_state_backup.py is back.
The backup's state file lists the sources of its last good night; once a night has run on S1008's file it lists the
tracker's three trees. The old file never takes them, so the next night would read them as vanished (FATAL 41) and
refuse to ship, night after night. This takes exactly those three paths out of the list -- a copy of the state file is
kept beside it first, and the new one is written atomically by the backup's own save_state. Nothing else is touched.
    python3 undo_state_s1008.py <a clinic_state_backup.py to borrow its functions from>    (env S1008_CONF: rehearsal only)
Last line: STATE none | STATE unchanged | STATE cleaned N (copy <name>)"""
import importlib.util
import os
import shutil
import sys
import time

TREES = ("/root/followup_tracker/data", "/root/followup_tracker/uploads", "/root/followup_tracker/archive")
spec = importlib.util.spec_from_file_location("csb_undo", os.path.abspath(sys.argv[1]))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
if os.environ.get("S1008_CONF"):
    mod.CONF_PATH = os.environ["S1008_CONF"]
conf = mod.load_conf()
sp = mod.state_path(conf)
if not os.path.exists(sp):
    print("STATE none")
    sys.exit(0)
st = mod.load_state(conf)
src = list(st.get("sources") or [])
keep = [s for s in src if s not in TREES]
if keep == src:
    print("STATE unchanged")
    sys.exit(0)
bak = sp + ".bak_S1008_undo_" + time.strftime("%Y%m%d_%H%M%S")
shutil.copy2(sp, bak)
os.chmod(bak, 0o600)
st["sources"] = keep
mod.save_state(conf, st)
after = mod.load_state(conf).get("sources") or []
if any(t in after for t in TREES) or len(after) != len(keep):
    print("STATE FAILED -- the state file did not take the change; the copy is %s" % os.path.basename(bak))
    sys.exit(1)
print("STATE cleaned %d (copy %s)" % (len(src) - len(keep), os.path.basename(bak)))
