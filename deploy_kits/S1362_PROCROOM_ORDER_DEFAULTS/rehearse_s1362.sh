#!/bin/bash
# rehearse_s1362.sh -- kit S1362 on a MADE-UP root (never /root). usage: REH_DIR=<dir> bash rehearse_s1362.sh <tree with assetapp/ shared/> <part>
#   parts: mk (make the root) . dry . r4 . r5 . inst . again . undo . reinst . drift      (one made-up root kept in REH_DIR between calls)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; PART="$2"; R="${REH_DIR:?}"; mkdir -p "$R"
ok() { if [ "$1" = 0 ]; then echo "PASS $2"; else echo "FAIL $2"; fi; }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"\nexit 0\n' > "$R/fsys"; printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog" LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}"
export FINANCE_DB_FOR_SCANS="$R/fin.db" SHARED_LIB_DIR="$R/root/shared"
I="$KDIR/install_S1362_PROCROOM_ORDER_DEFAULTS.sh"; U="$KDIR/undo_s1362.sh"
sig() { echo "$(md5sum "$R/root/assetapp/procroom.py" | cut -c1-8) $(python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); t={r[0] for r in c.execute(\"SELECT name FROM sqlite_master WHERE type='table'\")}; r=c.execute(\"SELECT value FROM settings WHERE key='procroom.new_on'\").fetchone(); print(r[0] if r else 'absent', len(t & {'proc_order','proc_order_line','proc_order_paper','proc_default','proc_pack'}), c.execute('SELECT COUNT(*) FROM proc_item').fetchone()[0])" "$R/root/assetapp/assets.db")"; }
case "$PART" in
mk) rm -rf "$R/root" "$R/fin.db" "$R/lock"; mkdir -p "$R/root/deploy"; cp -r "$LIVE/assetapp" "$LIVE/shared" "$R/root/"; rm -f "$R/root/assetapp/assets.db"*
  (cd "$R/root/assetapp" && ASSETS_DB="$R/root/assetapp/assets.db" ASSETS_UPLOADS="$R/up" CLINIC_PORTAL_DIR=/nonexistent python3 -B -c "
import sys; sys.path.insert(0, '.'); import asset_register as a, procroom as P
P.seed_step(a.DB_PATH, out=lambda *x: None)" >/dev/null 2>&1); sig > "$R/s0"; echo "made-up root: $(cat "$R/s0")";;
dry) out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "DRY RUN: every gate" && [ "$(sig)" = "$(cat "$R/s0")" ]; ok $? "dry run: green, nothing written";;
r5) out=$(REHEARSE_RED_AT=5 bash "$I" 2>&1); echo "$out" | grep -E "RED after|expected" | head -2; echo "$out" | grep -q "RED after placing" && [ "$(sig | cut -d' ' -f1-2)" = "$(cut -d' ' -f1-2 "$R/s0")" ] && [ ! -d "$R/lock" ]; ok $? "a red at [5/5]: the file put back, the lock released";;
r4) out=$(REHEARSE_RED_AT=4 bash "$I" 2>&1); echo "$out" | grep -E "RED after|expected" | head -2; echo "$out" | grep -q "RED after placing" && [ "$(sig | cut -d' ' -f1-2)" = "$(cut -d' ' -f1-2 "$R/s0")" ] && [ ! -d "$R/lock" ]; ok $? "a red at [4/5]: the file put back, the lock released";;
inst) out=$(bash "$I" 2>&1); echo "$out" | tail -4; echo "$out" | grep -q "INSTALLED" && echo "$out" | grep -q "switch=absent" && ls "$R/root/assetapp/"procroom.py.bak_S1362_* >/dev/null && sig > "$R/s1" && [ "$(cut -d' ' -f2,4 "$R/s1")" = "$(cut -d' ' -f2,4 "$R/s0")" ] && [ "$(cut -d' ' -f3 "$R/s1")" = "5" ]; ok $? "install: placed, the switch left absent (OFF), the five tables made, the products untouched, the backup kept";;
again) out=$(bash "$I" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "ALREADY INSTALLED" && [ "$(sig)" = "$(cat "$R/s1")" ]; ok $? "again: already installed";;
undo) out=$(bash "$U" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "UNDONE" && [ "$(sig | cut -d' ' -f1)" = "$(cut -d' ' -f1 "$R/s0")" ]; ok $? "undo: the file as before (the empty tables stay)";;
reinst) out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && [ "$(sig)" = "$(cat "$R/s1")" ]; ok $? "reinstall: the same result";;
drift) bash "$U" >/dev/null 2>&1; echo "# drift" >> "$R/root/assetapp/procroom.py"; out=$(bash "$I" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "changed after this kit was built" && [ ! -d "$R/lock" ]; ok $? "a changed live file: STOP, nothing installed";;
esac
