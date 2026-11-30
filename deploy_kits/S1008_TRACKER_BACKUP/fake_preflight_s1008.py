#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fake_preflight_s1008.py -- REHEARSAL ONLY (rehearse_s1008.sh; never on the box): stands in for
`clinic_state_backup.py preflight`, which needs the box's key and Drive. Loads the PLACED file from $FAKE_SB, points its
three tracker trees at $FAKE_FTR (and nothing else), runs its real gather() into a temp folder, prints PREFLIGHT OK."""
import importlib.util
import os
import sys
import tempfile

sb, ftr = os.environ["FAKE_SB"], os.environ["FAKE_FTR"]
spec = importlib.util.spec_from_file_location("csb_fake", os.path.join(sb, "clinic_state_backup.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
mod.SRC_FILES, mod.SRC_DIRS = [], []
mod.SRC_TREES = [t.replace("/root/followup_tracker", ftr) for t in mod.SRC_TREES if t.startswith("/root/followup_tracker")]
if hasattr(mod, "TREE_OPTS"):
    mod.TREE_OPTS = {k.replace("/root/followup_tracker", ftr): dict(v, lock=os.path.join(ftr, ".lock_fake")) for k, v in mod.TREE_OPTS.items()}
mod.CRONTAB_CMD = ["true"]
with tempfile.TemporaryDirectory() as d:
    g = mod.gather({"SYSTEMD_DIR": "/nonexistent", "VHOST_DIR": "/nonexistent"}, d)
    mod.log("would include %d files" % len(g.entries))
mod.log("encrypt -> decrypt -> compare: OK (rehearsal stand-in)")
mod.log("PREFLIGHT OK -- ready for 'run'")
