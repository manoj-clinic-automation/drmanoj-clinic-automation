#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1008.py -- kit S1008 (the parent, S566, 30-Nov-2026): builds the two TO files from the FROM bytes by exact anchors.
    python3 make_s1008.py <from clinic_state_backup.py> <from code_bundle.py> <out dir>
Every anchor must occur exactly once in its FROM file, or nothing is written."""
import hashlib
import os
import sys

CSB_FROM = "02485a9ea185a03d352840c860186d33"
CB_FROM = "b5c955f5ca8bf74d00bf4c41c51abfb2"


def md5(b):
    return hashlib.md5(b).hexdigest()


def rep(text, old, new, what):
    n = text.count(old)
    if n != 1:
        raise SystemExit("ANCHOR %s found %d times -- nothing written" % (what, n))
    return text.replace(old, new)


csb_b = open(sys.argv[1], "rb").read()
cb_b = open(sys.argv[2], "rb").read()
if md5(csb_b) != CSB_FROM or md5(cb_b) != CB_FROM:
    raise SystemExit("FROM pins differ: %s %s -- nothing written" % (md5(csb_b)[:8], md5(cb_b)[:8]))
t = csb_b.decode("utf-8")

# 1 -- the three tracker trees, at the end of SRC_TREES
t = rep(t,
'''    "/root/wa/wa_logs",
]
TREE_SKIP_PARTS = (".tmp", ".bak", ".swp", ".lock")
''',
'''    "/root/wa/wa_logs",
    # S1008 (AF-46, the weekly audit's run 14; S566), 30-Nov-2026: the server Follow-up Tracker (S895; the switch 21/23-Nov)
    # keeps its live stores on this box -- the ledgers (data/), the staff call sheets it was given (uploads/) and the
    # pickup's archive with its state files (archive/). Written after S861, they were in NO backup leg (the code bundle
    # carries the tracker's top-level code only, S945, by design). Patient data: encrypted here like the case pack. Each a
    # TREE, ONE source. See TREE_OPTS: their own names inside the bundle, data/backups/ left out, the runner's lock held.
    # Not taken: venv/ logs/ outputs/ (rebuilt by every pass), intake/ (hard links of the finance store's exports),
    # replay/ (Replay 2's evidence of 20-Nov), the switch files OFF / SWITCHED_AT / SEEDED_AT (recorded in canon).
    "/root/followup_tracker/data",
    "/root/followup_tracker/uploads",
    "/root/followup_tracker/archive",
]
TREE_SKIP_PARTS = (".tmp", ".bak", ".swp", ".lock")
# S1008: per-tree options, by the tree's path. "label" -- its folder name inside the bundle (three trees are called data,
# uploads and archive; alone those names would collide with any later store of the same name). "skip_dirs" -- folders
# left out at the tree's top level only: data/backups/ is the processor's own 30 dated copies of data/ (pruned by it);
# the nightly slot's ~30-day revision history already is the dated history, so taking them would multiply the bundle.
# "lock" -- the runner's own flock (cron: flock -n /tmp/followup_tracker.lock), held while these trees are copied so a
# pass never rewrites a ledger half-way through the copy; waited for up to TREE_LOCK_WAIT_S, then copied without it.
TREE_OPTS = {
    "/root/followup_tracker/data": {"label": "followup_tracker/data", "skip_dirs": ("backups",),
                                    "lock": "/tmp/followup_tracker.lock"},
    "/root/followup_tracker/uploads": {"label": "followup_tracker/uploads", "lock": "/tmp/followup_tracker.lock"},
    "/root/followup_tracker/archive": {"label": "followup_tracker/archive", "lock": "/tmp/followup_tracker.lock"},
}
TREE_LOCK_WAIT_S = 240


def _hold_lock(path, wait_s):
    """S1008: an exclusive flock on path, waited for up to wait_s seconds. Returns the open file (close() releases it),
    or None -- the copy then goes ahead without it, and the log says so. Never refuses the night."""
    try:
        import fcntl
        fh = open(path, "a")
    except (ImportError, OSError) as ex:
        log("WARNING: the lock %s could not be opened (%s) -- copied without it" % (path, ex))
        return None
    end = time.time() + wait_s
    while True:
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            return fh
        except OSError:
            if time.time() >= end:
                log("WARNING: the lock %s was held for over %d s -- copied without it" % (path, wait_s))
                fh.close()
                return None
            time.sleep(1)
''', "SRC_TREES end")

# 2 -- _walk_tree learns skip_dirs (top level only)
t = rep(t,
'''def _walk_tree(d):
    """Every file under d at every depth -> [(fullpath, relpath)], plus the count of secrets skipped.
    Secret patterns FIRST (they win), then code (DIR_SKIP_EXT) and temp/backup names."""
    out, secrets = [], 0
    d = d.rstrip(os.sep)
    for base, dirs, files in os.walk(d):
        dirs[:] = sorted(x for x in dirs if x not in DIR_SKIP_NAMES)
''',
'''def _walk_tree(d, skip_dirs=()):
    """Every file under d at every depth -> [(fullpath, relpath)], plus the count of secrets skipped.
    Secret patterns FIRST (they win), then code (DIR_SKIP_EXT) and temp/backup names.
    S1008: skip_dirs -- folder names left out at d's own top level only (TREE_OPTS)."""
    out, secrets = [], 0
    d = d.rstrip(os.sep)
    for base, dirs, files in os.walk(d):
        dirs[:] = sorted(x for x in dirs if x not in DIR_SKIP_NAMES
                         and not (base == d and x in skip_dirs))
''', "_walk_tree")

# 3 -- gather's tree loop: label, skip_dirs, the lock
t = rep(t,
'''    for d in SRC_TREES:
        if not os.path.isdir(d):
            g.sources_missing.append(d)
            continue
        label = os.path.basename(d.rstrip("/"))
        before = len(g.sources_present)
        found, sec = _walk_tree(d)
        g.secrets_skipped += sec
        for src, rel in found:
            take(src, os.path.join(label, rel))
        del g.sources_present[before:]
        g.sources_present.append(d)
''',
'''    # S1008: a tree with TREE_OPTS takes its own label and skip_dirs; a tree naming a lock is copied with that lock
    # held (taken once, at the first such tree, released after the last tree). Trees without options are unchanged.
    held = {}
    try:
        for d in SRC_TREES:
            if not os.path.isdir(d):
                g.sources_missing.append(d)
                continue
            opts = TREE_OPTS.get(d) or {}
            label = opts.get("label") or os.path.basename(d.rstrip("/"))
            lk = opts.get("lock")
            if lk and lk not in held:
                held[lk] = _hold_lock(lk, TREE_LOCK_WAIT_S)
            before = len(g.sources_present)
            found, sec = _walk_tree(d, opts.get("skip_dirs") or ())
            g.secrets_skipped += sec
            for src, rel in found:
                take(src, os.path.join(label, rel))
            del g.sources_present[before:]
            g.sources_present.append(d)
            if opts:
                log("tree: %s . %d file(s)%s" % (label, len(found),
                    " . lock held" if (lk and held.get(lk)) else (" . WITHOUT its lock" if lk else "")))
    finally:
        for fh in held.values():
            if fh is not None:
                fh.close()
''', "gather trees")
# 4 -- take(): a file that goes between the walk and the copy is logged and not taken -- never a crash of the whole night
t = rep(t,
'''        size = os.path.getsize(src)
        if size > max_bytes:
''',
'''        try:                                     # S1008: a file gone since the walk is not a crash of the night
            size = os.path.getsize(src)
            mt = os.path.getmtime(src)
        except FileNotFoundError:
            log("WARNING: %s went before it was copied -- not taken" % name)
            return
        if size > max_bytes:
''', "take getsize")
t = rep(t,
'''        mt = os.path.getmtime(src)
        dst = os.path.join(data_dir, rel)
''',
'''        dst = os.path.join(data_dir, rel)
''', "take getmtime")
t = rep(t,
'''        else:
            shutil.copy2(src, dst)
        g.sources_present.append(src)
''',
'''        else:
            try:
                shutil.copy2(src, dst)
            except FileNotFoundError:                # S1008
                log("WARNING: %s went while it was copied -- not taken" % name)
                return
        g.sources_present.append(src)
''', "take copy2")
csb_to = t.encode("utf-8")

c = cb_b.decode("utf-8")
c = rep(c,
'''    ("root/followup_tracker",        ("*.py", "*.sh"),                               False, ("token", "secret", "users")),
]
''',
'''    ("root/followup_tracker",        ("*.py", "*.sh"),                               False, ("token", "secret", "users")),
    # --- S1008 (S566, 30-Nov-2026; the weekly audit's AF-45, runs 13 and 14): the portal's login MODULE. The "users"
    # wall on root/portal above was written for clinic_users.json (every login and its password hash -- it travels
    # ENCRYPTED in clinic_state_backup since S476); it caught the module too, so its live pin was never held by any
    # nightly. Named here exactly: the json stays out (not this pattern), and the content scan below reads the module
    # like every other file -- a secret literal in it would still keep it out, and the build log would say so.
    ("root/portal",                  ("clinic_users.py",),                           False, ("secret",)),
]
''', "code_bundle SOURCES end")
cb_to = c.encode("utf-8")

out = sys.argv[3]
os.makedirs(out, exist_ok=True)
open(os.path.join(out, "clinic_state_backup.py"), "wb").write(csb_to)
open(os.path.join(out, "code_bundle.py"), "wb").write(cb_to)
print("BUILT clinic_state_backup.py %s . code_bundle.py %s" % (md5(csb_to), md5(cb_to)))
