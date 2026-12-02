#!/bin/bash
# rehearse_s1064.sh -- the installer on a made-up root (a copy of the bundle's /root/finance + a database copy): install, again, a FROM
# mismatch, a forced red at [4/6] and [5/6], undo. Usage: bash rehearse_s1064.sh BUNDLE_ROOT DB_COPY
set -u; : "${S1057_TO:?}" "${S1058_TO:?}" "${S1063_TO:?}"; KD="$(cd "$(dirname "$0")" && pwd)"; BR="$1"; DBC="$2"; n=0; g=0
chk() { n=$((n+1)); if eval "$2"; then g=$((g+1)); echo "ok   R$n $1"; else echo "RED  R$n $1"; fi; }
mk() { rm -rf "$T"; mkdir -p "$T/root/finance" "$T/root/shared" "$T/lock"; cp -rp "$BR/root/finance/." "$T/root/finance/"; cp -p "$BR"/root/shared/*.py "$T/root/shared/" 2>/dev/null; cp "$DBC" "$T/root/finance/finance.db"; cp -p "$S1057_TO/order_sheet.py" "$S1058_TO/order_judge.py" "$S1058_TO/purchase_app.py" "$S1063_TO/order_flow.py" "$T/root/finance/"; rmdir "$T/lock"; }
T="${TMPDIR:-/tmp}/r1064"; O2="${TMPDIR:-/tmp}/ok200_s1064.sh"; printf '#!/bin/sh\necho 200\n' > "$O2"; chmod +x "$O2"
export ROOT="$T/root" LOCK="$T/lock" VPY="${VPY:-python3}" SYSTEMCTL=true HEALTH_CMD="$O2" DOOR_CMD="$O2" LOG_CMD=true NAP=0 TMPW="${TMPDIR:-/tmp}" S1064_NOW="${S1064_NOW:-}"
mk; o=$(bash "$KD/install_S1064_MONTH_LINE.sh" 2>&1); chk "install ends INSTALLED" '[[ "$o" == *"S1064_MONTH_LINE INSTALLED"* ]]'
chk "the three files at TO" '[ "$(md5sum "$ROOT/finance/purchase_month_line.py" | cut -c1-32)" = "$(awk "/purchase_month_line/{print \$1}" "$KD/TO_PINS.md5")" ] && [ "$(md5sum "$ROOT/finance/order_flow.py" | cut -c1-32)" = "$(awk "/order_flow/{print \$1}" "$KD/TO_PINS.md5")" ] && [ "$(md5sum "$ROOT/finance/order_d1053_msg.py" | cut -c1-32)" = "$(awk "/order_d1053/{print \$1}" "$KD/TO_PINS.md5")" ]'
chk "[5/6] printed the month line" '[[ "$o" == *"[5/6] the month line (read only): "*" so far:"* ]]'
o=$(bash "$KD/install_S1064_MONTH_LINE.sh" 2>&1); chk "second run: ALREADY INSTALLED" '[[ "$o" == *"ALREADY INSTALLED"* ]]'
ou=$(bash "$KD/undo_s1064.sh" 2>&1); chk "undo puts the FROM bytes back, the line gone" '[ ! -e "$ROOT/finance/purchase_month_line.py" ] && [ "$(md5sum "$ROOT/finance/order_flow.py" | cut -c1-8)" = 66eb1fcb ] && [ "$(md5sum "$ROOT/finance/order_d1053_msg.py" | cut -c1-8)" = d06f8bc4 ]'
mk; echo "# x" >> "$ROOT/finance/order_d1053_msg.py"; o=$(bash "$KD/install_S1064_MONTH_LINE.sh" 2>&1); chk "a FROM mismatch stops at [2/6], nothing placed" '[[ "$o" == *"[2/6]"*"changed after this kit"* ]] && [ ! -e "$ROOT/finance/purchase_month_line.py" ]'
for r in 4 5; do mk; o=$(REHEARSE_RED_AT=$r bash "$KD/install_S1064_MONTH_LINE.sh" 2>&1)
  chk "a forced red at [$r/6] puts all back" '[[ "$o" == *"putting it back"* ]] && [ ! -e "$ROOT/finance/purchase_month_line.py" ] && [ "$(md5sum "$ROOT/finance/order_flow.py" | cut -c1-8)" = 66eb1fcb ] && [ "$(md5sum "$ROOT/finance/order_d1053_msg.py" | cut -c1-8)" = d06f8bc4 ]'; done
mk; o=$(DRY=1 bash "$KD/install_S1064_MONTH_LINE.sh" 2>&1); chk "DRY=1 writes nothing" '[[ "$o" == *"DRY RUN: every gate"* ]] && [ ! -e "$ROOT/finance/purchase_month_line.py" ]'
rm -rf "$T" "$O2"; echo "S1064 rehearsal $g/$n"
