#!/bin/bash
# rehearse_s1270.sh -- the installer on a made-up root (never /root): dry . red4 . red5 . install . again . undo . drift.
#   bash rehearse_s1270.sh <a folder holding the box's assetapp/*.py> <scratch folder>
set -u
K="$(cd "$(dirname "$0")" && pwd)"; SRC="$1"; R="$2/rroot"; rm -rf "$2/rroot"; mkdir -p "$R/assetapp" "$R/deploy"
cp -p "$SRC"/*.py "$R/assetapp/"; rm -f "$R/assetapp/due_door.py" "$R"/assetapp/*.bak*
python3 -B - "$R/assetapp" <<'PY'
import importlib.util, sqlite3, sys, os
d = sys.argv[1]
def load(n):
    s = importlib.util.spec_from_file_location("r_" + n, os.path.join(d, n + ".py")); m = importlib.util.module_from_spec(s)
    sys.dont_write_bytecode = True; s.loader.exec_module(m); return m
ro, lic, sj = load("renewals_one"), load("licences"), load("staff_jobs")
db = sqlite3.connect(os.path.join(d, "assets.db"))
db.execute("CREATE TABLE settings(key TEXT PRIMARY KEY, value TEXT)")
db.execute("CREATE TABLE attachments(id INTEGER PRIMARY KEY, entity TEXT, entity_id INTEGER)")
db.execute("CREATE TABLE battery_place(id INTEGER PRIMARY KEY, seed_key TEXT, grp TEXT, name TEXT, owner_only INTEGER DEFAULT 0, sort INTEGER DEFAULT 0, active INTEGER DEFAULT 1)")
for s in tuple(ro.DDL) + tuple(lic.DDL) + tuple(lic.S1265_DDL):
    db.execute(s)
sj.ensure(db)
db.execute("INSERT INTO renewal_item(what, grp, expires_on) VALUES('Fire NOC REHEARSAL', 'Clinic', date('now', '+10 days'))")
db.commit()
PY
E="ROOT=$R LOCK=$R/deploy/lock APY=python3 FPY=python3 TMPW=$2"
run() { env $E "$@" bash "$K/install_S1270_DUE_DOOR.sh" 2>&1 | tail -1; }
echo "dry:     $(env DRY=1 $E bash "$K/install_S1270_DUE_DOOR.sh" 2>&1 | tail -1)   file: $([ -f "$R/assetapp/due_door.py" ] && echo THERE || echo absent)"
echo "red4:    $(run REHEARSE_RED_AT=4)   file: $([ -f "$R/assetapp/due_door.py" ] && echo THERE || echo absent)"
rm -f "$R"/assetapp/due_door.py.off_*
echo "red5:    $(run REHEARSE_RED_AT=5)   file: $([ -f "$R/assetapp/due_door.py" ] && echo THERE || echo absent)"
rm -f "$R"/assetapp/due_door.py.off_*
echo "install: $(run X=1)"
echo "again:   $(run X=1)"
echo "undo:    $(env ROOT=$R LOCK=$R/deploy/lock bash "$K/undo_s1270.sh" 2>&1 | tail -1)   file: $([ -f "$R/assetapp/due_door.py" ] && echo THERE || echo absent)"
echo "# drift" >> "$R/assetapp/licences.py"
echo "drift:   $(run X=1)"
echo "lock:    $([ -d "$R/deploy/lock" ] && echo LEFT BEHIND || echo released)"
rm -rf "$2/rroot"
