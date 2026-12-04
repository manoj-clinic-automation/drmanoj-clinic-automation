#!/bin/bash
# rehearse_s1092.sh -- the installer on a MADE-UP root (never /root): a copy of the bundle's /root/finance and a database copy; finance's restart,
# health and doors stood in. Steps, one per call: dry . red4 . red5 . install (+ again) . undo (+ again) . later . from . sum.
# usage: bash rehearse_s1092.sh BUNDLE_ROOT DB_COPY STEP
set -u; KD="$(cd "$(dirname "$0")" && pwd)"; BR="$1"; DBC="$2"; STEP="$3"
T="${TMPDIR:-/tmp}/r1092"; LOGF="${TMPDIR:-/tmp}/r1092.log"; O2="${TMPDIR:-/tmp}/ok200_s1092.sh"; printf '#!/bin/sh\necho 200\n' > "$O2"; chmod +x "$O2"
chk() { if eval "$2"; then echo "ok   $1" | tee -a "$LOGF"; else echo "RED  $1" | tee -a "$LOGF"; fi; }
mk() { rm -rf "$T"; mkdir -p "$T/root/finance" "$T/root/shared"; cp -rp "$BR/root/finance/." "$T/root/finance/"; cp -p "$BR"/root/shared/*.py "$T/root/shared/" 2>/dev/null
  cp "$DBC" "$T/root/finance/finance.db"; }
export ROOT="$T/root" LOCK="$T/lock" VPY="${VPY:-python3}" SYSTEMCTL=true HEALTH_CMD="$O2" DOOR_CMD="$O2" LOG_CMD=true NAP=0 TMPW="${TMPDIR:-/tmp}"
I="$KD/install_S1092_SUMMARY_HALVES.sh"; U="$KD/undo_s1092.sh"
at() { [ "$(md5sum "$ROOT/finance/scan_register.py" | cut -c1-32)" = "$(awk -v f=finance/scan_register.py '$2==f{print $1}' "$KD/$1")" ]; }
case "$STEP" in
dry)  : > "$LOGF"; mk; o=$(DRY=1 bash "$I" 2>&1); echo "$o" | grep "\[3/6\]" | cut -c1-200; chk "R1 DRY=1: every gate green, nothing written" '[[ "$o" == *"DRY RUN: every gate"* ]] && at FROM_PINS.md5 && [ ! -e "$LOCK" ]';;
red4) mk; o=$(REHEARSE_RED_AT=4 bash "$I" 2>&1); chk "R2 a forced red at [4/6]: the file back" '[[ "$o" == *"putting it back"* ]] && at FROM_PINS.md5 && [ ! -e "$LOCK" ]';;
red5) mk; o=$(REHEARSE_RED_AT=5 bash "$I" 2>&1); chk "R3 a forced red at [5/6] (after the live read): the file back" '[[ "$o" == *"putting it back"* ]] && at FROM_PINS.md5';;
install) mk; o=$(bash "$I" 2>&1); echo "$o" | grep -E "\[5/6\]|\[6/6\]" | cut -c1-230; chk "R4 install: INSTALLED, the file at TO" '[[ "$o" == *"S1092_SUMMARY_HALVES INSTALLED"* ]] && at TO_PINS.md5'
  o=$(bash "$I" 2>&1); chk "R5 again: ALREADY INSTALLED" '[[ "$o" == *"ALREADY INSTALLED"* ]]';;
undo) o=$(bash "$U" 2>&1); echo "$o" | tail -1 | cut -c1-200; chk "R6 undo: the old file back" '[[ "$o" == *"UNDONE"* ]] && at FROM_PINS.md5'
  o=$(bash "$U" 2>&1); chk "R7 undo again: nothing to undo" '[[ "$o" == *"nothing to undo"* ]]';;
later) mk; bash "$I" >/dev/null 2>&1; echo "# a later kit" >> "$ROOT/finance/scan_register.py"; o=$(bash "$U" 2>&1); chk "R8 undo refused after a later change" '[[ "$o" == *"a later change"* ]]';;
from) mk; echo "# someone's" >> "$ROOT/finance/scan_register.py"; o=$(bash "$I" 2>&1); chk "R9 a file not at its FROM pin: STOP at [2/6], nothing placed" '[[ "$o" == *"[2/6]"*"changed after this kit"* ]] && [ ! -e "$LOCK" ]';;
sum) g=$(grep -c "^ok" "$LOGF"); n=$(grep -c "^ok\|^RED" "$LOGF"); rm -rf "$T" "$O2"; echo "S1092 rehearsal $g/$n";;
esac
