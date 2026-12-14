#!/bin/bash
# rehearse_s1347.sh -- kit S1347 on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] (both files put back) · install ·
# again · undo · reinstall · undo refused after a later change · a wrong FROM refused · the old server's traceback ignored · a new one stops it.
# steps (REH_DIR keeps one made-up root between calls): 1 · r · 2i install · 2a again · 2u undo · 2r reinstall · 2x undo refused ·
#   3f wrong FROM · 3o the old traceback · 3n a new traceback   (part 2 = 2i..2x; part 3 = 3f..3n; all = everything)
# usage: bash rehearse_s1347.sh <tree: assetapp/ (the box's files today) shared/> <repo dir holding deploy_kits/ (the other kits' walks)> [part]
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; RP="$2"; PART="${3:-all}"
part() { [ "$PART" = all ] || [ "$PART" = "$1" ] || [ "$PART" = "${1:0:1}" ]; }
if [ -n "${REH_DIR:-}" ]; then R="$REH_DIR"; mkdir -p "$R"; else R=$(mktemp -d "${REH_TMP:-/tmp}/s1347_reh_XXXX"); fi; PASS=0; FAILN=0   # REH_DIR: one made-up root kept across steps
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/deploy"; cp -r "$LIVE/assetapp" "$LIVE/shared" "$R/root/"; rm -f "$R/root/assetapp/assets.db"*
  (cd "$R/root/assetapp" && ASSETS_DB="$R/root/assetapp/assets.db" ASSETS_UPLOADS="$R/up" SHARED_LIB_DIR="$R/root/shared" FINANCE_RENEWALS_STATE="$R/st.json" python3 -B -c "
import sys; sys.path.insert(0, '.'); import asset_register as a, sqlite3
d = sqlite3.connect(a.DB_PATH); d.execute(\"INSERT INTO users(username, display_name, role, password_hash, active) VALUES('reh_owner','Rehearsal owner','owner','x',1)\")
d.execute(\"INSERT OR IGNORE INTO locations(name) VALUES('Clinic')\"); d.commit()" >/dev/null 2>&1)
  mkdir -p "$R/root/finance"; python3 -c "
import sqlite3, sys; f = sqlite3.connect(sys.argv[1])
f.execute('CREATE TABLE IF NOT EXISTS mj_setting(id INTEGER PRIMARY KEY, key TEXT, value TEXT, set_at TEXT, set_by TEXT)')
f.execute('CREATE TABLE IF NOT EXISTS supplier_msg(id INTEGER PRIMARY KEY, vendor TEXT, kind TEXT, status TEXT, queued_at TEXT, sent_at TEXT)')
f.execute(\"INSERT INTO supplier_msg(vendor, kind, status, queued_at) VALUES('Rehearsal Vendor', 'renewal', 'queued', datetime('now', '+5 hours', '+30 minutes'))\"); f.commit()" "$R/root/finance/finance.db"; }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"\nif [ "$1" = restart ]; then (cd "$ROOT/assetapp" && ASSETS_DB="$ROOT/assetapp/assets.db" ASSETS_UPLOADS="$ROOT/up" CLINIC_PORTAL_DIR=/nonexistent python3 -B -c "import asset_register" >/dev/null 2>&1); fi\nexit 0\n' > "$R/fsys"
printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog" REPO="$RP"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}" LIVE_ANY="--any" SHARED_LIB_DIR="$R/root/shared" FINANCE_RENEWALS_STATE="$R/st.json"
I="$KDIR/install_S1347_PORTAL_BAR_STAFF_NOTICE_LINK.sh"; U="$KDIR/undo_s1347.sh"
same() { cmp -s "$LIVE/assetapp/portal_bar.py" "$R/root/assetapp/portal_bar.py" && cmp -s "$LIVE/assetapp/reader_watch.py" "$R/root/assetapp/reader_watch.py"; }
allnew() { cmp -s "$KDIR/portal_bar.py" "$R/root/assetapp/portal_bar.py" && cmp -s "$KDIR/reader_watch.py" "$R/root/assetapp/reader_watch.py"; }
pend() { python3 -c "import sqlite3,sys; print(sqlite3.connect(sys.argv[1]).execute('SELECT COUNT(*) FROM sj_job').fetchone()[0])" "$R/root/assetapp/assets.db" 2>/dev/null; }
part 1 && { mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -5; echo "$out" | grep -q "DRY RUN: every gate" && same; ok $? "dry run: green, nothing written"; }
part r && { for at in 4 5; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [$at/6]: both files put back"; done; }
part 2i && { mk; out=$(bash "$I" 2>&1); echo "$out" | tail -9; echo "$out" | grep -q "INSTALLED" && allnew && ls "$R/root/assetapp/"assets.db.bak_S1347_* >/dev/null && \
  [ "$(python3 -c "import sqlite3,sys;print(sqlite3.connect(sys.argv[1]).execute(\"SELECT value FROM settings WHERE key='portal_bar.who'\").fetchone()[0])" "$R/root/assetapp/assets.db")" = "bhawna, shivani, alisha, shavez, sukhveer, ranjit, sandeep, surendra, vikky" ]
  ok $? "install: placed, read back, the database backed up, both files placed, the setting written"; }
part 2a && { out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"; }
part 2u && { out=$(bash "$U" 2>&1); echo "$out" | tail -4; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: both files back"; }
part 2r && { out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && allnew 
  ok $? "reinstall: placed; placed again"; }
part 2x && { echo "# a later kit" >> "$R/root/assetapp/portal_bar.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"; }
part 3f && { mk; echo "# drift" >> "$R/root/assetapp/reader_watch.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built"; ok $? "a wrong FROM refused, nothing placed"; }
part 3o && { printf '#!/bin/bash\necho "gunicorn[1]: Traceback (most recent call last):"\necho "gunicorn[1]: Message: Worker (pid:9) was sent SIGTERM!"\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: [INFO] Booting worker"\n' > "$R/flog_old"; chmod +x "$R/flog_old"
  mk; out=$(LOG_CMD="$R/flog_old" bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && ! echo "$out" | grep -q "RED after placing"; ok $? "the OLD server's shutdown traceback does not stop the install"; }
part 3n && { printf '#!/bin/bash\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: Traceback (most recent call last):"\n' > "$R/flog_new"; chmod +x "$R/flog_new"
  mk; out=$(LOG_CMD="$R/flog_new" bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a NEW server's traceback stops it: both files put back"; }
[ -n "${REH_DIR:-}" ] || rm -rf "$R"
echo "S1347 rehearsal $PASS/$((PASS+FAILN))"
