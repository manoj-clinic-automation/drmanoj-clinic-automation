#!/bin/bash
# rehearse_s1076.sh -- the installer on a made-up root (a copy of the bundle's /root/finance + /root/shared + a database copy): install,
# again, undo, a FROM mismatch, a forced red at [4/6] and [5/6], DRY. Usage: bash rehearse_s1076.sh BUNDLE_ROOT DB_COPY
set -u; KD="$(cd "$(dirname "$0")" && pwd)"; BR="$1"; DBC="$2"; n=0; g=0
chk() { n=$((n+1)); if eval "$2"; then g=$((g+1)); echo "ok   R$n $1"; else echo "RED  R$n $1"; fi; }
mk() { rm -rf "$T"; mkdir -p "$T/root/finance" "$T/root/shared" "$T/lock"; cp -rp "$BR/root/finance/." "$T/root/finance/"; cp -p "$BR"/root/shared/*.py "$T/root/shared/" 2>/dev/null; cp "$DBC" "$T/root/finance/finance.db"; rmdir "$T/lock"; }
T="${TMPDIR:-/tmp}/r1076"; O2="${TMPDIR:-/tmp}/ok200_s1076.sh"; printf '#!/bin/sh\necho 200\n' > "$O2"; chmod +x "$O2"
export ROOT="$T/root" LOCK="$T/lock" VPY="${VPY:-python3}" SYSTEMCTL=true HEALTH_CMD="$O2" DOOR_CMD="$O2" LOG_CMD=true NAP=0 TMPW="${TMPDIR:-/tmp}"
at_from() { [ "$(md5sum "$ROOT/finance/sanjeevni_approvals.py" | cut -c1-8)" = dd967726 ] && [ "$(md5sum "$ROOT/finance/amir_day.py" | cut -c1-8)" = 222477f6 ] && [ "$(md5sum "$ROOT/finance/owner_console.py" | cut -c1-8)" = 7ab2fbe1 ]; }
at_to() { for f in sanjeevni_approvals amir_day owner_console; do [ "$(md5sum "$ROOT/finance/$f.py" | cut -c1-32)" = "$(awk -v f="finance/$f.py" '$2==f{print $1}' "$KD/TO_PINS.md5")" ] || return 1; done; }
mk; o=$(bash "$KD/install_S1076_CONSOLE_ORDERS.sh" 2>&1); chk "install ends INSTALLED" '[[ "$o" == *"S1076_CONSOLE_ORDERS INSTALLED"* ]]'
chk "the three files at TO" 'at_to'
chk "[3/6] walk 10/10 twice + the control red" '[[ "$o" == *"[3/6] the walk on a copy of the live database: S1076 walk 10/10, twice; the control: CONTROL: "*" went red as they must"* ]]'
chk "[5/6] the console built with the new files: the purchase-flow line, no 'Orders:'" '[[ "$o" == *"[5/6] the console built once"*"Purchase orders: "* ]] && [[ "$o" != *"   Orders: "* ]]'
o=$(bash "$KD/install_S1076_CONSOLE_ORDERS.sh" 2>&1); chk "second run: ALREADY INSTALLED" '[[ "$o" == *"ALREADY INSTALLED"* ]]'
ou=$(bash "$KD/undo_s1076.sh" 2>&1); chk "undo puts the FROM bytes back" 'at_from'
mk; echo "# x" >> "$ROOT/finance/amir_day.py"; o=$(bash "$KD/install_S1076_CONSOLE_ORDERS.sh" 2>&1); chk "a FROM mismatch stops at [2/6], nothing placed" '[[ "$o" == *"[2/6]"*"changed after this kit"* ]] && [ "$(md5sum "$ROOT/finance/owner_console.py" | cut -c1-8)" = 7ab2fbe1 ]'
for r in 4 5; do mk; o=$(REHEARSE_RED_AT=$r bash "$KD/install_S1076_CONSOLE_ORDERS.sh" 2>&1); chk "a forced red at [$r/6] puts all back" '[[ "$o" == *"putting it back"* ]] && at_from'; done
mk; o=$(DRY=1 bash "$KD/install_S1076_CONSOLE_ORDERS.sh" 2>&1); chk "DRY=1 writes nothing" '[[ "$o" == *"DRY RUN: every gate"* ]] && at_from'
rm -rf "$T" "$O2"; echo "S1076 rehearsal $g/$n"
