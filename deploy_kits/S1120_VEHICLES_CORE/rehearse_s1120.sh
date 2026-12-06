#!/bin/bash
# rehearse_s1120.sh -- kit S1120 on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] · install (the data step makes the
# five) · again · undo · reinstall (the data step makes none) · undo refused after a later change · a wrong FROM refused · the old server's
# traceback ignored · a new one stops it. The made-up database is made by the real app itself, with one made-up owner login.
# usage: bash rehearse_s1120.sh <tree: assetapp/ (the box's files today) shared/> <repo dir holding deploy_kits/S1059_RM_CORE, S1068_RM_UPKEEP, S1077_FUEL_PAGE>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; RP="$2"
R=$(mktemp -d /tmp/s1120_reh_XXXX); PASS=0; FAILN=0
FOUR="rm.py"
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/deploy"; cp -r "$LIVE/assetapp" "$LIVE/shared" "$R/root/"; rm -f "$R/root/assetapp/assets.db"
  (cd "$R/root/assetapp" && ASSETS_DB="$R/root/assetapp/assets.db" ASSETS_UPLOADS="$R/up" python3 -B -c "
import sys; sys.path.insert(0, '.'); import asset_register as a, sqlite3
d = sqlite3.connect(a.DB_PATH); d.execute(\"INSERT INTO users(username, display_name, role, password_hash, active) VALUES('reh_owner','Rehearsal owner','owner','x',1)\"); d.commit()" >/dev/null 2>&1); }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"
printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog" REPO="$RP"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}"
I="$KDIR/install_S1120_VEHICLES_CORE.sh"; U="$KDIR/undo_s1120.sh"
same() { for f in $FOUR; do cmp -s "$LIVE/assetapp/$f" "$R/root/assetapp/$f" || return 1; done; }
allnew() { for f in $FOUR; do cmp -s "$KDIR/$f" "$R/root/assetapp/$f" || return 1; done; }
nveh() { python3 -c "import sqlite3,sys;d=sqlite3.connect(sys.argv[1])
try: print(d.execute('select count(*) from rm_vehicle').fetchone()[0])
except Exception: print(0)" "$R/root/assetapp/assets.db" 2>/dev/null; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "DRY RUN: every gate" && same && [ "$(nveh)" = 0 ]; ok $? "dry run: green, nothing written"
for at in 4 5; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same && [ "$(nveh)" = 0 ]; ok $? "a red at [$at/6]: rm.py put back, no vehicle made"; done
mk; out=$(bash "$I" 2>&1); echo "$out" | tail -4; echo "$out" | grep -q "\[5/6\] the data step: vehicles: 5 made" && echo "$out" | grep -q "INSTALLED" && allnew && [ "$(nveh)" = 5 ] && ls "$R/root/assetapp/"assets.db.bak_S1120_* >/dev/null; ok $? "install: placed, read back, the database backed up, the five made"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "UNDONE" && same && [ "$(nveh)" = 5 ]; ok $? "undo: rm.py back, what was entered kept"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "the data step: vehicles: 0 made . already there 5" && allnew; ok $? "reinstall: placed, the data step makes none"
echo "# a later kit" >> "$R/root/assetapp/rm.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
mk; echo "# drift" >> "$R/root/assetapp/rm.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built"; ok $? "a wrong FROM refused, nothing placed"
printf '#!/bin/bash\necho "gunicorn[1]: Traceback (most recent call last):"\necho "gunicorn[1]: Message: Worker (pid:9) was sent SIGTERM!"\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: [INFO] Booting worker"\n' > "$R/flog_old"; chmod +x "$R/flog_old"
mk; out=$(LOG_CMD="$R/flog_old" bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && ! echo "$out" | grep -q "RED after placing"; ok $? "the OLD server's shutdown traceback does not stop the install"
printf '#!/bin/bash\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: Traceback (most recent call last):"\n' > "$R/flog_new"; chmod +x "$R/flog_new"
mk; out=$(LOG_CMD="$R/flog_new" bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a NEW server's traceback stops it and puts rm.py back"
rm -rf "$R"
echo "S1120 rehearsal $PASS/$((PASS+FAILN))"
