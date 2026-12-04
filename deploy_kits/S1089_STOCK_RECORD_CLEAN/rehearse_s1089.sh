#!/bin/bash
# rehearse_s1089.sh -- the installer on a MADE-UP root (never /root): a copy of the bundle's /root/finance (+ spine/), a database copy and a
# spine copy. Steps, one per call (each runs the walk + control): dry . red4 . red5 . install (+ again) . undo (+ reinstall, + undo refused after
# a later change) . from (a file not at its FROM pin refused) . sum.
# usage: bash rehearse_s1089.sh BUNDLE_ROOT DB_COPY SPINE_COPY STEP
set -u; KD="$(cd "$(dirname "$0")" && pwd)"; BR="$1"; DBC="$2"; SPC="$3"; STEP="$4"
T="${TMPDIR:-/tmp}/r1089"; LOGF="${TMPDIR:-/tmp}/r1089.log"; O2="${TMPDIR:-/tmp}/ok200_s1089.sh"; printf '#!/bin/sh\necho 200\n' > "$O2"; chmod +x "$O2"
chk() { if eval "$2"; then echo "ok   $1" | tee -a "$LOGF"; else echo "RED  $1" | tee -a "$LOGF"; fi; }
mk() { rm -rf "$T"; mkdir -p "$T/root/finance" "$T/root/shared"; cp -rp "$BR/root/finance/." "$T/root/finance/"; cp -p "$BR"/root/shared/*.py "$T/root/shared/" 2>/dev/null
  cp "$DBC" "$T/root/finance/finance.db"; mkdir -p "$T/root/finance/spine"; cp "$SPC" "$T/root/finance/spine/spine.db"; }
export ROOT="$T/root" LOCK="$T/lock" VPY="${VPY:-python3}" SYSTEMCTL=true HEALTH_CMD="$O2" DOOR_CMD="$O2" LOG_CMD=true NAP=0 TMPW="${TMPDIR:-/tmp}"
I="$KD/install_S1089_STOCK_RECORD_CLEAN.sh"; U="$KD/undo_s1089.sh"
atfrom() { for n in stock_record item_ledger data_doctor; do [ "$(md5sum "$ROOT/finance/$n.py" | cut -c1-32)" = "$(awk -v f="finance/$n.py" '$2==f{print $1}' "$KD/FROM_PINS.md5")" ] || return 1; done; }
atto() { for n in stock_record item_ledger data_doctor; do [ "$(md5sum "$ROOT/finance/$n.py" | cut -c1-32)" = "$(awk -v f="finance/$n.py" '$2==f{print $1}' "$KD/TO_PINS.md5")" ] || return 1; done; }
ver() { python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); print(dict(c.execute('SELECT key,value FROM stock_record_meta').fetchall()).get('version'))" "$ROOT/finance/finance.db" 2>/dev/null; }
case "$STEP" in
dry)  : > "$LOGF"; mk; o=$(DRY=1 bash "$I" 2>&1); echo "$o" | grep "\[3/6\]" | cut -c1-200; chk "R1 DRY=1: every gate green, nothing written" '[[ "$o" == *"DRY RUN: every gate"* ]] && atfrom && [ ! -e "$LOCK" ]';;
red4) mk; o=$(REHEARSE_RED_AT=4 bash "$I" 2>&1); chk "R2 a forced red at [4/6]: the three files back" '[[ "$o" == *"putting it back"* ]] && atfrom && [ ! -e "$LOCK" ]';;
red5) mk; o=$(REHEARSE_RED_AT=5 bash "$I" 2>&1); echo "$o" | grep "rebuilt by the old file" | cut -c1-200; chk "R3 a forced red at [5/6] (after the live rebuild): the files back, the record v1.3 again" '[[ "$o" == *"putting it back"* ]] && atfrom && [ "$(ver)" = 1.3 ]';;
install) mk; o=$(bash "$I" 2>&1); echo "$o" | grep -E "\[5/6\]|\[6/6\]" | cut -c1-200; chk "R4 install: INSTALLED, the files at TO, the record v2.0" '[[ "$o" == *"S1089_STOCK_RECORD_CLEAN INSTALLED"* ]] && atto && [ "$(ver)" = 2.0 ]'
  o=$(bash "$I" 2>&1); chk "R5 again: ALREADY INSTALLED" '[[ "$o" == *"ALREADY INSTALLED"* ]]';;
undo) o=$(bash "$U" 2>&1); echo "$o" | tail -1 | cut -c1-200; chk "R6 undo: the old files back, the record v1.3" '[[ "$o" == *"UNDONE"* ]] && atfrom && [ "$(ver)" = 1.3 ]'
  o=$(bash "$U" 2>&1); chk "R7 undo again: nothing to undo" '[[ "$o" == *"nothing to undo"* ]]';;
later) echo "# a later kit" >> "$ROOT/finance/item_ledger.py"; o=$(bash "$U" 2>&1); chk "R8 undo refused after a later change" '[[ "$o" == *"a later change"* ]]';;
from) mk; echo "# someone's" >> "$ROOT/finance/data_doctor.py"; o=$(bash "$I" 2>&1); chk "R9 a file not at its FROM pin: STOP at [2/6], nothing placed" '[[ "$o" == *"[2/6]"*"changed after this kit"* ]] && [ "$(md5sum "$ROOT/finance/stock_record.py" | cut -c1-8)" = eecd6dbb ] && [ ! -e "$LOCK" ]';;
sum) g=$(grep -c "^ok" "$LOGF"); n=$(grep -c "^ok\|^RED" "$LOGF"); rm -rf "$T" "$O2"; echo "S1089 rehearsal $g/$n";;
esac
