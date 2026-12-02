#!/bin/bash
# rehearse_s1066.sh -- kit S1066: the installer and undo on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] · install ·
# again (ALREADY INSTALLED) · undo · reinstall · undo refused after a later change · a wrong FROM refused · the lock released.
# usage: bash rehearse_s1066.sh <a finance/ folder holding the live *.py (physio_book.py and aaj_duties.json at FROM)> <a database copy>   (VPY = a python with flask)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; DB="$2"
R=$(mktemp -d /tmp/s1066_reh_XXXX); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/deploy" "$R/root/finance"; \cp -p "$LIVE"/*.py "$LIVE"/aaj_duties.json "$R/root/finance/"; }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"
printf '#!/bin/bash\n[ "$2" = /finance/healthz ] && echo 200 || echo 302\n' > "$R/fhz"
printf '#!/bin/bash\necho 302\n' > "$R/fdoor"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; printf '#!/bin/bash\ncp "$DBSRC" "$1"\n' > "$R/fdb"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" DOOR_CMD="$R/fdoor" LOG_CMD="$R/flog" DBCOPY_CMD="$R/fdb" DBSRC="$DB"
export LOCK="$R/lock" NAP=0 TMPW="$R" VPY="${VPY:-python3}"
I="$KDIR/install_S1066_PHYSIO_DAY_SHEET.sh"; U="$KDIR/undo_s1066.sh"
same() { for f in physio_book.py aaj_duties.json; do cmp -s "$LIVE/$f" "$R/root/finance/$f" || return 1; done; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "DRY RUN: every gate" && same; ok $? "dry run: green, nothing written"
for at in 4 5; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [$at/6]: put back"; done
mk; out=$(bash "$I" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "INSTALLED" && ! same; ok $? "install"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: the file back"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED"; ok $? "reinstall"
echo "# a later kit" >> "$R/root/finance/physio_book.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
mk; echo "# drift" >> "$R/root/finance/physio_book.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built"; ok $? "a wrong FROM refused, nothing placed"
[ ! -e "$R/lock" ]; ok $? "the lock released"
rm -rf "$R"
echo "S1066 rehearsal $PASS/$((PASS+FAILN))"
[ "$FAILN" = 0 ]
