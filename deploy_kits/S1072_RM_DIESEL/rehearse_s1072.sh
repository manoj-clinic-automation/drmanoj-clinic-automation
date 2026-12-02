#!/bin/bash
# rehearse_s1072.sh -- kit S1072 on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] · install · again · undo · reinstall ·
# undo refused after a later change · a wrong FROM refused · the old server's traceback ignored · a new one stops it.
# The made-up database gets RM-0001 first (S1059's own first entries), so the data step finds the genset.
# usage: bash rehearse_s1072.sh <tree: assetapp/ (S1068 live) shared/> <made-up assets.db with B-0368> <repo dir holding deploy_kits/S1059_RM_CORE + S1068_RM_UPKEEP>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; FDB="$2"; RP="$3"
R=$(mktemp -d /tmp/s1072_reh_XXXX); PASS=0; FAILN=0
FOUR="rm.py asset_machine.py sorting_desk.py"
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/deploy"; cp -r "$LIVE/assetapp" "$LIVE/shared" "$R/root/"; cp "$FDB" "$R/root/assetapp/assets.db"
  (cd "$R/root/assetapp" && ASSETS_DB="$R/root/assetapp/assets.db" python3 -B rm.py --first "$R/root/assetapp/assets.db" >/dev/null 2>&1); }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"
printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog" REPO="$RP"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}"
I="$KDIR/install_S1072_RM_DIESEL.sh"; U="$KDIR/undo_s1072.sh"
same() { for f in $FOUR; do cmp -s "$LIVE/assetapp/$f" "$R/root/assetapp/$f" || return 1; done; }
allnew() { for f in $FOUR; do cmp -s "$KDIR/$f" "$R/root/assetapp/$f" || return 1; done; }
st() { python3 -c "import sqlite3,sys;d=sqlite3.connect(sys.argv[1]);r=d.execute(\"select value from settings where key=?\",(sys.argv[2],)).fetchone();print(r[0] if r else '')" "$R/root/assetapp/assets.db" "$1" 2>/dev/null; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "DRY RUN: every gate" && same && [ -z "$(st rm.genset_asset)" ]; ok $? "dry run: green, nothing written"
for at in 4 5; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [$at/6]: all three files put back"; done
mk; out=$(bash "$I" 2>&1); echo "$out" | tail -4; echo "$out" | grep -q "INSTALLED" && allnew && [ -n "$(st rm.genset_asset)" ] && [ "$(st rm.diesel_on)" != "on" ] \
  && ls "$R/root/assetapp/"assets.db.bak_S1072_* >/dev/null && echo "$out" | grep -q "genset set: machine"; ok $? "install: placed, the genset set, Shavez's switch still OFF, the database backed up"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
python3 -c "import sqlite3,sys;d=sqlite3.connect(sys.argv[1]);d.execute(\"insert or replace into settings(key,value) values('rm.diesel_on','on')\");d.commit()" "$R/root/assetapp/assets.db"
out=$(bash "$U" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "UNDONE" && same && [ "$(st rm.diesel_on)" = "off" ]; ok $? "undo: the three files back, Shavez's switch OFF"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && allnew && echo "$out" | grep -q "genset already set"; ok $? "reinstall: placed; the genset kept, not written twice"
echo "# a later kit" >> "$R/root/assetapp/asset_machine.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
mk; echo "# drift" >> "$R/root/assetapp/sorting_desk.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built"; ok $? "a wrong FROM refused, nothing placed"
printf '#!/bin/bash\necho "gunicorn[1]: Traceback (most recent call last):"\necho "gunicorn[1]: Message: Worker (pid:9) was sent SIGTERM!"\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: [INFO] Booting worker"\n' > "$R/flog_old"; chmod +x "$R/flog_old"
mk; out=$(LOG_CMD="$R/flog_old" bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && ! echo "$out" | grep -q "RED after placing"; ok $? "the OLD server's shutdown traceback does not stop the install"
printf '#!/bin/bash\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: Traceback (most recent call last):"\n' > "$R/flog_new"; chmod +x "$R/flog_new"
mk; out=$(LOG_CMD="$R/flog_new" bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a NEW server's traceback stops it and puts all three back"
rm -rf "$R"
echo "S1072 rehearsal $PASS/$((PASS+FAILN))"
