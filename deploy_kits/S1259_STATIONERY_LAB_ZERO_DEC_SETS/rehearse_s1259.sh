#!/bin/bash
# rehearse_s1259.sh -- kit S1259 on a MADE-UP root (never /root): dry · red at [4/6] · red at [5/6] · install · again · undo · reinstall.
# usage: bash rehearse_s1259.sh <tree holding assetapp/ and shared/ (the box's files)>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; R=$(mktemp -d "${REH_TMP:-/tmp}/s1259_reh_XXXX"); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/deploy"; cp -r "$LIVE/assetapp" "$LIVE/shared" "$R/root/"; rm -f "$R/root/assetapp/assets.db"*
  (cd "$R/root/assetapp" && ASSETS_DB="$R/root/assetapp/assets.db" ASSETS_UPLOADS="$R/up" SHARED_LIB_DIR="$R/root/shared" FINANCE_RENEWALS_STATE="$R/st.json" CLINIC_PORTAL_DIR=/nonexistent python3 -B -c "
import sys; sys.path.insert(0, '.'); import asset_register as a, sqlite3, stationery as ST
d = sqlite3.connect(a.DB_PATH); d.row_factory = sqlite3.Row
ids = {}
for n, q in (('REH Register 72', 2), ('REH Register 104', 8), ('REH Copy 72', 3)):
    ids[n] = ST.add_item(d, n, 'piece', None, None, who='reh')[0]; ST.count(d, {ids[n]: q}, who='reh')
for n in ('REH Register 104', 'REH Copy 72'):
    d.execute(\"INSERT INTO stk_shelf(item_id, place, label, from_day, by_whom, at) VALUES(?, 'lab', '', '2026-09-30', 'reh', '')\", (ids[n],))
    for day, q in (('2026-11-01', 5), ('2026-12-06', 4)):
        d.execute(\"INSERT INTO stk_shelf_count(item_id, place, counted, day, ts, by_whom, at) VALUES(?, 'lab', ?, ?, ?, 'reh', '')\", (ids[n], q, day, ST._s1214_ts(day)))
d.execute(\"INSERT INTO stk_set(place, item_id, qty, by_whom, at) VALUES('reception', ?, 1, 'reh', '')\", (ids['REH Register 72'],))
d.execute(\"INSERT INTO stk_set(place, item_id, qty, by_whom, at) VALUES('xray', ?, 1, 'reh', '')\", (ids['REH Copy 72'],))
d.commit()" >/dev/null 2>&1); }
sig() { python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); print(c.execute(\"SELECT group_concat(place||':'||counted, ',') FROM stk_shelf_count\").fetchone()[0], c.execute('SELECT COUNT(*) FROM stk_set_issue').fetchone()[0], c.execute(\"SELECT COUNT(*) FROM settings WHERE key='stationery.s1259'\").fetchone()[0])" "$R/root/assetapp/assets.db"; }
printf '#!/bin/bash\necho 200\n' > "$R/fhz"; chmod +x "$R/fhz"
export ROOT="$R/root" HEALTH_CMD="$R/fhz" LOCK="$R/lock" TMPW="$R" APY="${APY:-python3}" YM=2026-12 DAY=2026-12-13
I="$KDIR/install_S1259_STATIONERY_LAB_ZERO_DEC_SETS.sh"; U="$KDIR/undo_s1259.sh"
mk; S0=$(sig); echo "made-up root: $S0"
out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "DRY RUN: every gate" && [ "$(sig)" = "$S0" ]; ok $? "dry run: green, nothing written"
for at in 4 5; do out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && [ "$(sig)" = "$S0" ]; ok $? "a red at [$at/6]: the data put back exactly"; done
out=$(bash "$I" 2>&1); echo "$out" | tail -5; echo "$out" | grep -q "INSTALLED" && ls "$R/root/assetapp/"assets.db.bak_S1259_* >/dev/null 2>&1 && [ "$(sig)" != "$S0" ]; ok $? "install: placed, read back, the database backed up"
S1=$(sig); out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED" && [ "$(sig)" = "$S1" ]; ok $? "again: already installed, nothing written"
out=$(bash "$U" 2>&1); echo "$out" | head -1; echo "$out" | grep -q "UNDONE" && [ "$(sig)" = "$S0" ]; ok $? "undo: the data exactly as before"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && [ "$(sig)" = "$S1" ]; ok $? "reinstall: placed again, the same result"
rm -rf "$R"; echo "S1259 rehearsal $PASS/$((PASS+FAILN))"
