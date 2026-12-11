#!/bin/bash
# rehearse_s1218.sh -- kit S1218 on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] (scanapp_home.py put back,
# supplier_statement.py taken out) · install (+ the data step) · again · undo · reinstall · undo refused after a later change · a wrong
# FROM refused · a supplier_statement.py already there refused · the old server's traceback ignored · a new one stops it.
# The made-up database is made by the real app itself, with one made-up owner login; it has no B-0432 (the live check runs with --any).
# parts: 1 (dry) · r (the two reds) · 2 (install, again, undo, reinstall, undo refused) · 3 (wrong FROM, already there, the logs)
# usage: bash rehearse_s1218.sh <tree: assetapp/ (the box's files today) shared/> <repo dir holding deploy_kits/ (the other kits' walks)> [part]
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; RP="$2"; PART="${3:-all}"
part() { [ "$PART" = all ] || [ "$PART" = "$1" ]; }
R=$(mktemp -d "${REH_TMP:-/tmp}/s1218_reh_XXXX"); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/deploy"; cp -r "$LIVE/assetapp" "$LIVE/shared" "$R/root/"; rm -f "$R/root/assetapp/assets.db"* "$R/root/assetapp/supplier_statement.py"
  (cd "$R/root/assetapp" && ASSETS_DB="$R/root/assetapp/assets.db" ASSETS_UPLOADS="$R/up" SHARED_LIB_DIR="$R/root/shared" python3 -B -c "
import sys; sys.path.insert(0, '.'); import asset_register as a, sqlite3
d = sqlite3.connect(a.DB_PATH); d.execute(\"INSERT INTO users(username, display_name, role, password_hash, active) VALUES('reh_owner','Rehearsal owner','owner','x',1)\")
d.execute(\"INSERT OR IGNORE INTO locations(name) VALUES('Clinic')\"); d.commit()" >/dev/null 2>&1); }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"
printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog" REPO="$RP"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}" LIVE_ANY="--any" SHARED_LIB_DIR="$R/root/shared"
I="$KDIR/install_S1218_SUPPLIER_STATEMENT.sh"; U="$KDIR/undo_s1218.sh"
same() { cmp -s "$LIVE/assetapp/scanapp_home.py" "$R/root/assetapp/scanapp_home.py" && [ ! -e "$R/root/assetapp/supplier_statement.py" ]; }
allnew() { cmp -s "$KDIR/scanapp_home.py" "$R/root/assetapp/scanapp_home.py" && cmp -s "$KDIR/supplier_statement.py" "$R/root/assetapp/supplier_statement.py"; }
machines() { python3 -c "import sqlite3,sys; print(sqlite3.connect(sys.argv[1]).execute('SELECT COUNT(*) FROM it_machine').fetchone()[0])" "$R/root/assetapp/assets.db" 2>/dev/null; }
part 1 && { mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -5; echo "$out" | grep -q "DRY RUN: every gate" && same; ok $? "dry run: green, nothing written"; }
part r && { for at in 4 5; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [$at/6]: scanapp_home.py put back, supplier_statement.py taken out"; done; }
if part 2; then mk; out=$(bash "$I" 2>&1); echo "$out" | tail -9; echo "$out" | grep -q "INSTALLED" && allnew && ls "$R/root/assetapp/"assets.db.bak_S1218_* >/dev/null && [ "$(machines)" = 10 ]
ok $? "install: placed, read back, the database backed up, the data step made the ten machines"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: scanapp_home.py back, supplier_statement.py taken out"
rm -f "$R/root/assetapp/"supplier_statement.py.off_S1218_*
out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && allnew && [ "$(machines)" = 10 ]; ok $? "reinstall: placed; the data step added nothing twice"
echo "# a later kit" >> "$R/root/assetapp/scanapp_home.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"; fi
if part 3; then mk; echo "# drift" >> "$R/root/assetapp/scanapp_home.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built"; ok $? "a wrong FROM refused, nothing placed"
mk; echo "# someone's" > "$R/root/assetapp/supplier_statement.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "is already there"; ok $? "a supplier_statement.py already there refused"
printf '#!/bin/bash\necho "gunicorn[1]: Traceback (most recent call last):"\necho "gunicorn[1]: Message: Worker (pid:9) was sent SIGTERM!"\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: [INFO] Booting worker"\n' > "$R/flog_old"; chmod +x "$R/flog_old"
mk; out=$(LOG_CMD="$R/flog_old" bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && ! echo "$out" | grep -q "RED after placing"; ok $? "the OLD server's shutdown traceback does not stop the install"
printf '#!/bin/bash\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: Traceback (most recent call last):"\n' > "$R/flog_new"; chmod +x "$R/flog_new"
mk; out=$(LOG_CMD="$R/flog_new" bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a NEW server's traceback stops it: scanapp_home.py put back, supplier_statement.py out"; fi
rm -rf "$R"
echo "S1218 rehearsal $PASS/$((PASS+FAILN))"
