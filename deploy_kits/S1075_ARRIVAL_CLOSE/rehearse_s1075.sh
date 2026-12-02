#!/bin/bash
# rehearse_s1075.sh -- the installer on a made-up root (a copy of the bundle's /root/finance + /root/shared + a database copy): install,
# again, undo, a FROM mismatch, a forced red at [4/6] and [5/6], DRY. Usage: bash rehearse_s1075.sh BUNDLE_ROOT DB_COPY
set -u; KD="$(cd "$(dirname "$0")" && pwd)"; BR="$1"; DBC="$2"; n=0; g=0
chk() { n=$((n+1)); if eval "$2"; then g=$((g+1)); echo "ok   R$n $1"; else echo "RED  R$n $1"; fi; }
mk() { rm -rf "$T"; mkdir -p "$T/root/finance" "$T/root/shared" "$T/lock"; cp -rp "$BR/root/finance/." "$T/root/finance/"; cp -p "$BR"/root/shared/*.py "$T/root/shared/" 2>/dev/null; cp "$DBC" "$T/root/finance/finance.db"; rmdir "$T/lock"; }
T="${TMPDIR:-/tmp}/r1075"; O2="${TMPDIR:-/tmp}/ok200_s1075.sh"; printf '#!/bin/sh\necho 200\n' > "$O2"; chmod +x "$O2"
export ROOT="$T/root" LOCK="$T/lock" VPY="${VPY:-python3}" SYSTEMCTL=true HEALTH_CMD="$O2" DOOR_CMD="$O2" LOG_CMD=true NAP=0 TMPW="${TMPDIR:-/tmp}"
TO_H=$(awk '/hub_panels/{print $1}' "$KD/TO_PINS.md5"); TO_S=$(awk '/stock_watch/{print $1}' "$KD/TO_PINS.md5")
bill() { python3 -c "import sqlite3,sys;print(sqlite3.connect(sys.argv[1]).execute('SELECT COALESCE(billed_bill_no,\"-\") FROM purchase_order_line WHERE id=67').fetchone()[0])" "$ROOT/finance/finance.db"; }
mk; o=$(bash "$KD/install_S1075_ARRIVAL_CLOSE.sh" 2>&1); chk "install ends INSTALLED" '[[ "$o" == *"S1075_ARRIVAL_CLOSE INSTALLED"* ]]'
chk "the two files at TO" '[ "$(md5sum "$ROOT/finance/hub_panels.py" | cut -c1-32)" = "$TO_H" ] && [ "$(md5sum "$ROOT/finance/stock_watch.py" | cut -c1-32)" = "$TO_S" ]'
chk "[3/6] walk 12/12 twice + the control red + the data step dry clean" '[[ "$o" == *"[3/6] the walk on a copy of the live database: S1075 walk 12/12, twice; the control: CONTROL: "*" went red as they must; the data step dry: S1075 answers (dry): 7 done, 0 skipped, 0 red"* ]]'
chk "[5/6] the seven answered, FLACORT 6 closed on A000211" '[[ "$o" == *"[5/6] the seven answered (undo: --undo): S1075 answers: 7 done, 0 skipped, 0 red"* ]] && [ "$(bill)" = A000211 ]'
o=$(bash "$KD/install_S1075_ARRIVAL_CLOSE.sh" 2>&1); chk "second run: ALREADY INSTALLED" '[[ "$o" == *"ALREADY INSTALLED"* ]]'
ou=$(bash "$KD/undo_s1075.sh" 2>&1); chk "undo: the seven put back, the FROM bytes back" '[[ "$ou" == *"S1075 undo: 7 line(s) put back"* ]] && [ "$(bill)" = - ] && [ "$(md5sum "$ROOT/finance/hub_panels.py" | cut -c1-8)" = 2e63986b ] && [ "$(md5sum "$ROOT/finance/stock_watch.py" | cut -c1-8)" = 02894900 ]'
mk; echo "# x" >> "$ROOT/finance/stock_watch.py"; o=$(bash "$KD/install_S1075_ARRIVAL_CLOSE.sh" 2>&1); chk "a FROM mismatch stops at [2/6], nothing placed" '[[ "$o" == *"[2/6]"*"changed after this kit"* ]] && [ "$(md5sum "$ROOT/finance/hub_panels.py" | cut -c1-8)" = 2e63986b ]'
for r in 4 5; do mk; o=$(REHEARSE_RED_AT=$r bash "$KD/install_S1075_ARRIVAL_CLOSE.sh" 2>&1)
  chk "a forced red at [$r/6] puts all back, no line answered" '[[ "$o" == *"putting it back"* ]] && [ "$(md5sum "$ROOT/finance/hub_panels.py" | cut -c1-8)" = 2e63986b ] && [ "$(md5sum "$ROOT/finance/stock_watch.py" | cut -c1-8)" = 02894900 ] && [ "$(bill)" = - ]'; done
mk; o=$(DRY=1 bash "$KD/install_S1075_ARRIVAL_CLOSE.sh" 2>&1); chk "DRY=1 writes nothing" '[[ "$o" == *"DRY RUN: every gate"* ]] && [ "$(md5sum "$ROOT/finance/hub_panels.py" | cut -c1-8)" = 2e63986b ] && [ "$(bill)" = - ]'
rm -rf "$T" "$O2"; echo "S1075 rehearsal $g/$n"
