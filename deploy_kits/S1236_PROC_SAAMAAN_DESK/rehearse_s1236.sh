#!/bin/bash
# rehearse_s1236.sh -- kit S1236 on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] (both files put back) · install ·
# again · undo · reinstall · undo refused after a later change · a wrong FROM refused (each file) · the old server's traceback ignored ·
# a new one stops it. The made-up database is made by the real app itself, with one made-up owner login.
# usage: bash rehearse_s1236.sh <tree: assetapp/ shared/ finance/parchi_desk.py (the box's files today)> <repo dir holding deploy_kits/> [part]
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; RP="$2"; PART="${3:-all}"
part() { [ "$PART" = all ] || [ "$PART" = "$1" ]; }
R=$(mktemp -d "${REH_TMP:-/tmp}/s1236_reh_XXXX"); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/deploy" "$R/root/finance"; cp -r "$LIVE/assetapp" "$LIVE/shared" "$R/root/"; cp "$LIVE/finance/parchi_desk.py" "$R/root/finance/"; rm -f "$R/root/assetapp/assets.db"*
  (cd "$R/root/assetapp" && ASSETS_DB="$R/root/assetapp/assets.db" ASSETS_UPLOADS="$R/up" SHARED_LIB_DIR="$R/root/shared" FINANCE_RENEWALS_STATE="$R/st.json" python3 -B -c "
import sys; sys.path.insert(0, '.'); import asset_register as a, sqlite3
d = sqlite3.connect(a.DB_PATH); d.execute(\"INSERT INTO users(username, display_name, role, password_hash, active) VALUES('reh_owner','Rehearsal owner','owner','x',1)\"); d.commit()" >/dev/null 2>&1); }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"; printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog" REPO="$RP"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}" VPY="${VPY:-python3}" SHARED_LIB_DIR="$R/root/shared" FINANCE_RENEWALS_STATE="$R/st.json"
I="$KDIR/install_S1236_PROC_SAAMAAN_DESK.sh"; U="$KDIR/undo_s1236.sh"
same() { cmp -s "$LIVE/assetapp/procroom.py" "$R/root/assetapp/procroom.py" && cmp -s "$LIVE/finance/parchi_desk.py" "$R/root/finance/parchi_desk.py"; }
allnew() { cmp -s "$KDIR/procroom.py" "$R/root/assetapp/procroom.py" && cmp -s "$KDIR/parchi_desk.py" "$R/root/finance/parchi_desk.py"; }
part 1 && { mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -4; echo "$out" | grep -q "DRY RUN: every gate" && same; ok $? "dry run: green, nothing written"; }
part r && { for at in 4 5; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [$at/6]: both files put back"; done; }
if part 2; then mk; out=$(bash "$I" 2>&1); echo "$out" | tail -7; echo "$out" | grep -q "INSTALLED" && allnew; ok $? "install: both placed and read back"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: both files back"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && allnew; ok $? "reinstall: placed"
echo "# a later kit" >> "$R/root/finance/parchi_desk.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"; fi
if part 3; then for f in assetapp/procroom.py finance/parchi_desk.py; do mk; echo "# drift" >> "$R/root/$f"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built"; ok $? "a wrong FROM refused ($f), nothing placed"; done
printf '#!/bin/bash\necho "gunicorn[1]: Traceback (most recent call last):"\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: [INFO] Booting worker"\n' > "$R/flog_old"; chmod +x "$R/flog_old"
mk; out=$(LOG_CMD="$R/flog_old" bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && ! echo "$out" | grep -q "RED after placing"; ok $? "the OLD server's shutdown traceback does not stop the install"
printf '#!/bin/bash\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: Traceback (most recent call last):"\n' > "$R/flog_new"; chmod +x "$R/flog_new"
mk; out=$(LOG_CMD="$R/flog_new" bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a NEW server's traceback stops it: both files put back"; fi
rm -rf "$R"
echo "S1236 rehearsal $PASS/$((PASS+FAILN))"
