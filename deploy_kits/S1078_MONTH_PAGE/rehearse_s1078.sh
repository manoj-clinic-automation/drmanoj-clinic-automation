#!/bin/bash
# rehearse_s1078.sh -- the installer on a made-up root (a copy of the bundle's /root/finance + /root/shared + a database copy): install,
# again, undo, a FROM mismatch, a forced red at [4/6] and [5/6], DRY. Usage: bash rehearse_s1078.sh BUNDLE_ROOT DB_COPY
set -u; KD="$(cd "$(dirname "$0")" && pwd)"; BR="$1"; DBC="$2"; n=0; g=0
chk() { n=$((n+1)); if eval "$2"; then g=$((g+1)); echo "ok   R$n $1"; else echo "RED  R$n $1"; fi; }
mk() { rm -rf "$T"; mkdir -p "$T/root/finance" "$T/root/shared" "$T/lock"; cp -rp "$BR/root/finance/." "$T/root/finance/"; cp -p "$BR"/root/shared/*.py "$T/root/shared/" 2>/dev/null; cp "$DBC" "$T/root/finance/finance.db"; rmdir "$T/lock"; }
T="${TMPDIR:-/tmp}/r1078"; O2="${TMPDIR:-/tmp}/ok200_s1078.sh"; printf '#!/bin/sh\necho 200\n' > "$O2"; chmod +x "$O2"
export ROOT="$T/root" LOCK="$T/lock" VPY="${VPY:-python3}" SYSTEMCTL=true HEALTH_CMD="$O2" DOOR_CMD="$O2" LOG_CMD=true NAP=0 TMPW="${TMPDIR:-/tmp}"
at_from() { [ "$(md5sum "$ROOT/finance/month_read.py" | cut -c1-8)" = cd7db9eb ]; }
at_to() { for f in month_read; do [ "$(md5sum "$ROOT/finance/$f.py" | cut -c1-32)" = "$(awk -v f="finance/$f.py" '$2==f{print $1}' "$KD/TO_PINS.md5")" ] || return 1; done; }
mk; o=$(bash "$KD/install_S1078_MONTH_PAGE.sh" 2>&1); chk "install ends INSTALLED" '[[ "$o" == *"S1078_MONTH_PAGE INSTALLED"* ]]'
chk "the file at TO" 'at_to'
chk "[3/6] walk 7/7 twice + the control red" '[[ "$o" == *"[3/6] the walk on a copy of the live database: S1078 walk 7/7, twice; the control: CONTROL: "*" went red as they must"* ]]'
chk "[5/6] the month page built with the new file: the jobs open on 31 Dec, the IPD count all months" '[[ "$o" == *"[5/6] the month page built once"*"IPD case register (all months)"* ]]'
o=$(bash "$KD/install_S1078_MONTH_PAGE.sh" 2>&1); chk "second run: ALREADY INSTALLED" '[[ "$o" == *"ALREADY INSTALLED"* ]]'
ou=$(bash "$KD/undo_s1078.sh" 2>&1); chk "undo puts the FROM bytes back" 'at_from'
mk; echo "# x" >> "$ROOT/finance/month_read.py"; o=$(bash "$KD/install_S1078_MONTH_PAGE.sh" 2>&1); chk "a FROM mismatch stops at [2/6], nothing placed" '[[ "$o" == *"[2/6]"*"changed after this kit"* ]] && [ ! -f "$ROOT/finance/month_read.py.bak_S1078_cd7db9eb" ]'
for r in 4 5; do mk; o=$(REHEARSE_RED_AT=$r bash "$KD/install_S1078_MONTH_PAGE.sh" 2>&1); chk "a forced red at [$r/6] puts all back" '[[ "$o" == *"putting it back"* ]] && at_from'; done
mk; o=$(DRY=1 bash "$KD/install_S1078_MONTH_PAGE.sh" 2>&1); chk "DRY=1 writes nothing" '[[ "$o" == *"DRY RUN: every gate"* ]] && at_from'
rm -rf "$T" "$O2"; echo "S1078 rehearsal $g/$n"
