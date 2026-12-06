#!/bin/bash
# rehearse_s1113.sh -- kit S1113 on a MADE-UP root (never /root): dry . install . again . undo . reinstall . undo_refused . wrong_from
#   bash rehearse_s1113.sh <work folder> <the live assetapp_backup.py (FROM)>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; R="$1"; FROMF="$2"; P=0; T=0
I="$KDIR/install_S1113_ASSETS_DB_NIGHTLY.sh"; U="$KDIR/undo_s1113.sh"
ok() { T=$((T+1)); if [ "$1" = 0 ]; then P=$((P+1)); echo "PASS $2"; else echo "FAIL $2"; fi; }
mk() { rm -rf "$R"; mkdir -p "$R/root/state_backup" "$R/root/deploy"; cp -p "$FROMF" "$R/root/state_backup/assetapp_backup.py"; }
export ROOT="$R/root" LOCK="$R/lock" VPY="${VPY:-python3}"
F="$R/root/state_backup/assetapp_backup.py"; TO="$(awk '{print $1}' "$KDIR/TO_PINS.md5")"
m5() { md5sum "$1" | awk '{print $1}'; }
mk; o=$(DRY=1 bash "$I" 2>&1); echo "$o" | grep -q "DRY RUN: every gate" && cmp -s "$FROMF" "$F"; ok $? "dry: green, nothing written"
o=$(bash "$I" 2>&1); echo "$o" | tail -3; echo "$o" | grep -q "INSTALLED" && [ "$(m5 "$F")" = "$TO" ] && [ -f "$F.bak_S1113_b816504c" ] && [ ! -d "$R/lock" ]; ok $? "install: placed, read back, backup kept, lock released"
o=$(bash "$I" 2>&1); echo "$o" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
o=$(bash "$U" 2>&1); echo "$o" | grep -q "UNDONE" && cmp -s "$FROMF" "$F"; ok $? "undo: the old file back"
o=$(bash "$I" 2>&1); echo "$o" | grep -q "INSTALLED" && [ "$(m5 "$F")" = "$TO" ]; ok $? "reinstall: placed"
echo "# a later kit" >> "$F"; o=$(bash "$U" 2>&1); echo "$o" | grep -q "a later change"; ok $? "undo refused after a later change"
mk; echo "# drift" >> "$F"; o=$(bash "$I" 2>&1); echo "$o" | grep -q "changed after this kit was built" && [ ! -e "$F.bak_S1113_b816504c" ]; ok $? "a wrong FROM refused, nothing placed"
mk; mkdir -p "$R/lock"; o=$(bash "$I" 2>&1); echo "$o" | grep -q "another build holds the lock" && cmp -s "$FROMF" "$F"; ok $? "a held lock refused, nothing placed"
echo "S1113 rehearsal $P/$T"
