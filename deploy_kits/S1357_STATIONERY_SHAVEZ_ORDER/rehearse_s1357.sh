#!/bin/bash
# rehearse_s1357.sh -- kit S1357 on a MADE-UP root (never /root). usage: REH_DIR=<dir> bash rehearse_s1357.sh <tree with assetapp/ shared/> <part>
#   parts: mk (make the root) . dry . r4 . r5 . inst . again . undo . reinst . drift      (one made-up root kept in REH_DIR between calls)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; PART="$2"; R="${REH_DIR:?}"; mkdir -p "$R"
ok() { if [ "$1" = 0 ]; then echo "PASS $2"; else echo "FAIL $2"; fi; }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"\nexit 0\n' > "$R/fsys"; printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog" LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}"
export FINANCE_DB_FOR_STOCK="$R/fin.db" FINANCE_RENEWALS_STATE="$R/st.json" SHARED_LIB_DIR="$R/root/shared"
I="$KDIR/install_S1357_STATIONERY_SHAVEZ_ORDER.sh"; U="$KDIR/undo_s1357.sh"
sig() { echo "$(md5sum "$R/root/assetapp/stationery.py" | cut -c1-8) $(python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); r=c.execute(\"SELECT value FROM settings WHERE key='stationery.order_on'\").fetchone(); print(r[0] if r else 'absent', c.execute('SELECT COUNT(*) FROM stationery_item').fetchone()[0], c.execute('SELECT COUNT(*) FROM stk_print').fetchone()[0], c.execute(\"SELECT COUNT(*) FROM stk_meta WHERE src='physio'\").fetchone()[0])" "$R/root/assetapp/assets.db")"; }
case "$PART" in
mk) rm -rf "$R/root" "$R/fin.db" "$R/lock"; mkdir -p "$R/root/deploy"; cp -r "$LIVE/assetapp" "$LIVE/shared" "$R/root/"; rm -f "$R/root/assetapp/assets.db"*
  (cd "$R/root/assetapp" && ASSETS_DB="$R/root/assetapp/assets.db" ASSETS_UPLOADS="$R/up" CLINIC_PORTAL_DIR=/nonexistent python3 -B -c "
import sys; sys.path.insert(0, '.'); import asset_register as a, sqlite3, stationery as ST
d = sqlite3.connect(a.DB_PATH); d.row_factory = sqlite3.Row
i = ST.add_item(d, 'REH Register', 'piece', None, None, who='reh')[0]; ST.count(d, {i: 5}, who='reh'); j = ST.add_item(d, 'Physio slip', 'book', None, None, who='reh')[0]; ST._s1214_set_meta(d, j, 'numbered', 'clinic', src='', who='reh'); d.commit()" >/dev/null 2>&1); sig > "$R/s0"; echo "made-up root: $(cat "$R/s0")";;
dry) out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "DRY RUN: every gate" && [ "$(sig)" = "$(cat "$R/s0")" ]; ok $? "dry run: green, nothing written";;
r5) out=$(REHEARSE_RED_AT=5 bash "$I" 2>&1); echo "$out" | grep -E "RED after|data step:" | head -2; echo "$out" | grep -q "RED after placing" && [ "$(sig)" = "$(cat "$R/s0")" ] && [ ! -d "$R/lock" ]; ok $? "a red at [5/5]: the file and the data put back";;
r4) out=$(REHEARSE_RED_AT=4 bash "$I" 2>&1); echo "$out" | grep -E "RED after|expected" | head -2; echo "$out" | grep -q "RED after placing" && [ "$(sig)" = "$(cat "$R/s0")" ] && [ ! -d "$R/lock" ]; ok $? "a red at [4/5]: the file put back, the lock released";;
inst) out=$(bash "$I" 2>&1); echo "$out" | tail -4; echo "$out" | grep -q "INSTALLED" && echo "$out" | grep -q "switch=absent" && ls "$R/root/assetapp/"stationery.py.bak_S1357_* >/dev/null && sig > "$R/s1" && [ "$(cut -d' ' -f2-3 "$R/s1")" = "$(cut -d' ' -f2-3 "$R/s0")" ] && [ "$(cut -d' ' -f4- "$R/s1")" = "1 1" ]; ok $? "install: placed, the switch left absent (OFF), the running book + the reader entered, the backup kept";;
again) out=$(bash "$I" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "ALREADY INSTALLED" && [ "$(sig)" = "$(cat "$R/s1")" ]; ok $? "again: already installed";;
undo) out=$(bash "$U" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "UNDONE" && [ "$(sig)" = "$(cat "$R/s0")" ]; ok $? "undo: the file as before";;
reinst) out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && [ "$(sig)" = "$(cat "$R/s1")" ]; ok $? "reinstall: the same result";;
drift) bash "$U" >/dev/null 2>&1; echo "# drift" >> "$R/root/assetapp/stationery.py"; out=$(bash "$I" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "changed after this kit was built" && [ ! -d "$R/lock" ]; ok $? "a changed live file: STOP, nothing installed";;
esac
