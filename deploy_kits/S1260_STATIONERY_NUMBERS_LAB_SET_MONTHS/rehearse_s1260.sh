#!/bin/bash
# rehearse_s1260.sh -- kit S1260 on a MADE-UP root (never /root). usage: REH_DIR=<dir> bash rehearse_s1260.sh <tree with assetapp/ shared/> <part>
#   parts: mk (make the root) · dry · r4 · r5 · inst · again · undo · reinst      (one made-up root kept in REH_DIR between calls)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; PART="$2"; R="${REH_DIR:?}"; mkdir -p "$R"
ok() { if [ "$1" = 0 ]; then echo "PASS $2"; else echo "FAIL $2"; fi; }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"\nexit 0\n' > "$R/fsys"; printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog" LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}"
export FINANCE_DB_FOR_STOCK="$R/fin.db" FINANCE_RENEWALS_STATE="$R/st.json" SHARED_LIB_DIR="$R/root/shared"
I="$KDIR/install_S1260_STATIONERY_NUMBERS_LAB_SET_MONTHS.sh"; U="$KDIR/undo_s1260.sh"
sig() { echo "$(md5sum "$R/root/assetapp/stationery.py" | cut -c1-8) $(python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); print(c.execute('SELECT COUNT(*) FROM stk_print').fetchone()[0], c.execute(\"SELECT COUNT(*) FROM stationery_item WHERE name='Physio slip'\").fetchone()[0], c.execute(\"SELECT COUNT(*) FROM settings WHERE key='stationery.s1260'\").fetchone()[0])" "$R/root/assetapp/assets.db")"; }
case "$PART" in
mk) rm -rf "$R/root" "$R/fin.db"; mkdir -p "$R/root/deploy"; cp -r "$LIVE/assetapp" "$LIVE/shared" "$R/root/"; rm -f "$R/root/assetapp/assets.db"*
  python3 -c "
import sqlite3, sys; c = sqlite3.connect(sys.argv[1]); c.execute('CREATE TABLE slip(id INTEGER PRIMARY KEY, series TEXT, slip_no INTEGER, day TEXT, clinic_id TEXT DEFAULT \"\", state TEXT DEFAULT \"ok\")')
c.execute('CREATE TABLE slip_item(id INTEGER PRIMARY KEY, slip_id INTEGER, kind TEXT, service_id INTEGER, name TEXT DEFAULT \"\")'); c.execute('CREATE TABLE xf_study(id INTEGER PRIMARY KEY, service_id INTEGER, size TEXT, films INTEGER DEFAULT 1)')
c.executemany('INSERT INTO slip(series, slip_no, day) VALUES(?,?,?)', [('opd', k, '2026-12-10') for k in range(20300, 20384)] + [('xp', k, '2026-12-10') for k in range(1700, 1721)]); c.commit()" "$R/fin.db"
  (cd "$R/root/assetapp" && ASSETS_DB="$R/root/assetapp/assets.db" ASSETS_UPLOADS="$R/up" CLINIC_PORTAL_DIR=/nonexistent python3 -B -c "
import sys; sys.path.insert(0, '.'); import asset_register as a, sqlite3, stationery as ST
d = sqlite3.connect(a.DB_PATH); d.row_factory = sqlite3.Row
for n, w, s in (('OPD slip', 'clinic', 'opd'), ('X-ray / procedure slip', 'clinic', 'xp'), ('Booking slip', 'lab', 'lab_booking'), ('Receipt book — NK', 'lab', 'nk_receipt')):
    i = ST.add_item(d, n, 'book', None, None, who='reh')[0]; ST._s1214_set_meta(d, i, 'numbered', w, src=s, who='reh')
d.commit()" >/dev/null 2>&1); sig > "$R/s0"; echo "made-up root: $(cat "$R/s0")";;
dry) out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "DRY RUN: every gate" && [ "$(sig)" = "$(cat "$R/s0")" ]; ok $? "dry run: green, nothing written";;
r4|r5) out=$(REHEARSE_RED_AT=${PART:1} bash "$I" 2>&1); echo "$out" | grep -E "RED after|data step:|expected" | head -3; echo "$out" | grep -q "RED after placing" && [ "$(sig)" = "$(cat "$R/s0")" ]; ok $? "a red at [${PART:1}/6]: the file and the data put back";;
inst) out=$(bash "$I" 2>&1); echo "$out" | tail -9; echo "$out" | grep -q "INSTALLED" && ls "$R/root/assetapp/"stationery.py.bak_S1260_* >/dev/null && sig > "$R/s1"; ok $? "install: placed, data entered, backups kept";;
again) out=$(bash "$I" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "ALREADY INSTALLED" && [ "$(sig)" = "$(cat "$R/s1")" ]; ok $? "again: already installed";;
undo) out=$(bash "$U" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "UNDONE" && [ "$(sig)" = "$(cat "$R/s0")" ]; ok $? "undo: the file and the data as before";;
reinst) out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && [ "$(sig)" = "$(cat "$R/s1")" ]; ok $? "reinstall: the same result";;
esac
