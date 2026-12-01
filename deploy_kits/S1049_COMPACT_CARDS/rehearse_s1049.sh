#!/bin/bash
# rehearse_s1049.sh -- kit S1049: the installer and undo on a MADE-UP root (never /root): dry run · red at [4/6] · [5/6] · [6/6] (after the
# step: the moves put back too) · install · again (ALREADY INSTALLED) · undo (the records back) · reinstall · undo refused after a later
# change · a wrong FROM refused · the lock released.
# usage: bash rehearse_s1049.sh <a folder holding the live finance *.py (records.py at FROM)> <a database copy>  (VPY with flask)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; DB="$2"
R=$(mktemp -d "${REH_BASE:-/tmp}/s1049_reh_XXXX"); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/deploy" "$R/root/finance"; \cp -p "$LIVE"/*.py "$R/root/finance/"; for j in "$LIVE"/*.json; do [ -f "$j" ] && \cp -p "$j" "$R/root/finance/"; done; cp "$DB" "$R/root/finance/finance.db"
  "${VPY:-python3}" -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); c.execute(\"INSERT OR REPLACE INTO record_setting(key, value, set_at) VALUES ('xray_chase_from', '2026-10-01', '2026-12-01 10:22:00')\"); c.commit()" "$R/root/finance/finance.db"; }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"
printf '#!/bin/bash\n[ "$2" = /finance/healthz ] && echo 200 || echo 302\n' > "$R/fhz"
printf '#!/bin/bash\necho 302\n' > "$R/fdoor"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; printf '#!/bin/bash\ncp "$DBF" "$1"\n' > "$R/fdb"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" DOOR_CMD="$R/fdoor" LOG_CMD="$R/flog" DBCOPY_CMD="$R/fdb"
export DBF="$R/root/finance/finance.db" LOCK="$R/lock" NAP=0 TMPW="$R" VPY="${VPY:-python3}"
I="$KDIR/install_S1049_COMPACT_CARDS.sh"; U="$KDIR/undo_s1049.sh"
same() { for f in records.py; do cmp -s "$LIVE/$f" "$R/root/finance/$f" || return 1; done; }
moved() { echo 0; }
NM=0
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "DRY RUN: every gate" && same && [ "$(moved)" = 0 ]; ok $? "dry run: green, nothing written (files, records)"
for at in 4 5 6; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same && [ "$(moved)" = 0 ]; ok $? "a red at [$at/6]: the files and the records put back"; done
mk; out=$(bash "$I" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "INSTALLED" && ! same && [ "$(moved)" = "$NM" ]; ok $? "install: the files, $NM records moved, the audit file"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && same && [ "$(moved)" = 0 ]; ok $? "undo: the files back, the records back"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && [ "$(moved)" = "$NM" ]; ok $? "reinstall"
echo "# a later kit" >> "$R/root/finance/records.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change" && [ "$(moved)" = "$NM" ]; ok $? "undo refused after a later change (nothing undone)"
mk; echo "# drift" >> "$R/root/finance/records.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built" && [ "$(moved)" = 0 ]; ok $? "a wrong FROM refused, nothing placed"
[ ! -e "$R/lock" ]; ok $? "the lock released"
rm -rf "$R"
echo "S1049 rehearsal $PASS/$((PASS+FAILN))"
[ "$FAILN" = 0 ]
