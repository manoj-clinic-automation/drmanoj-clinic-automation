#!/bin/bash
# rehearse_s1059.sh -- kit S1059: the installer and undo on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] · install ·
# again (ALREADY INSTALLED) · undo · reinstall · undo refused after a later change · a wrong FROM refused.
# usage: bash rehearse_s1059.sh <live tree: assetapp/ shared/ at FROM> <made-up assets.db> <repo dir holding deploy_kits/S973_VOUCHER_SCANS>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; FDB="$2"; RP="$3"
R=$(mktemp -d /tmp/s1059_reh_XXXX); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/deploy"; cp -r "$LIVE/assetapp" "$LIVE/shared" "$R/root/"; rm -f "$R/root/assetapp/rm.py"; cp "$FDB" "$R/root/assetapp/assets.db"; }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"
printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog" REPO="$RP"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}"
I="$KDIR/install_S1059_RM_CORE.sh"; U="$KDIR/undo_s1059.sh"
same() { for f in asset_register sorting_desk clinic_papers; do cmp -s "$LIVE/assetapp/$f.py" "$R/root/assetapp/$f.py" || return 1; done; [ ! -e "$R/root/assetapp/rm.py" ]; }
jobs() { python3 -c "import sqlite3,sys;d=sqlite3.connect(sys.argv[1]);print(d.execute(\"select count(*) from sqlite_master where name='rm_job'\").fetchone()[0] and d.execute('select count(*) from rm_job').fetchone()[0])" "$R/root/assetapp/assets.db"; }
sub368() { python3 -c "import sqlite3,sys;d=sqlite3.connect(sys.argv[1]);print(d.execute(\"select coalesce(subgroup,'-') from bills where stamp_no='B-0368'\").fetchone()[0])" "$R/root/assetapp/assets.db"; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "DRY RUN: every gate" && same && [ "$(jobs)" = 0 ]; ok $? "dry run: green, nothing written"
for at in 4 5; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same && [ "$(jobs)" = 0 ]; ok $? "a red at [$at/6]: everything put back, no data step"; done
mk; out=$(bash "$I" 2>&1); echo "$out" | tail -5; echo "$out" | grep -q "INSTALLED" && ! same && echo "$out" | grep -q "first entries made: RM-0001" && [ "$(jobs)" = 1 ] && [ "$(sub368)" = rm ] && ls "$R/root/assetapp/"assets.db.bak_S1059_* >/dev/null; ok $? "install: files placed, RM-0001 made, the database backed up"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "UNDONE" && same && [ "$(sub368)" = - ]; ok $? "undo: the files back, rm.py aside, B-0368 not sorted again"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && echo "$out" | grep -q "already made" && [ "$(jobs)" = 1 ]; ok $? "reinstall: the first entries not made twice"
echo "# a later kit" >> "$R/root/assetapp/sorting_desk.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
mk; echo "# drift" >> "$R/root/assetapp/clinic_papers.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built" && [ ! -e "$R/root/assetapp/rm.py" ]; ok $? "a wrong FROM refused, nothing placed"
rm -rf "$R"
echo "S1059 rehearsal $PASS/$((PASS+FAILN))"
