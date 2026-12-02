#!/bin/bash
# rehearse_s1079.sh -- the installer on a made-up root (a finance folder at the FROM pin + a database copy + a made-up asset database and
# the Scan App's rm.py): install, again, undo, a FROM mismatch, no console_line in rm.py, a forced red at [4/6] and [5/6], DRY.
# Usage: bash rehearse_s1079.sh FINANCE_DIR DB_COPY ASSETS_DB RM_PY   (PART=A|B|R4|R5|D runs one part; none = all)
set -u; KD="$(cd "$(dirname "$0")" && pwd)"; FD="$1"; DBC="$2"; ADB="$3"; RMP="$4"; n=0; g=0
chk() { n=$((n+1)); if eval "$2"; then g=$((g+1)); echo "ok   R$n $1"; else echo "RED  R$n $1"; fi; }
mk() { rm -rf "$T"; mkdir -p "$T/root/finance" "$T/root/shared" "$T/root/assetapp"; cp -rp "$FD/." "$T/root/finance/"; cp "$DBC" "$T/root/finance/finance.db"
  cp "$ADB" "$T/root/assetapp/assets.db"; cp "$RMP" "$T/root/assetapp/rm.py"; }
T="${TMPDIR:-/tmp}/r1079"; O2="${TMPDIR:-/tmp}/ok200_s1079.sh"; printf '#!/bin/sh\necho 200\n' > "$O2"; chmod +x "$O2"
export ROOT="$T/root" LOCK="$T/lock" VPY="${VPY:-python3}" SYSTEMCTL=true HEALTH_CMD="$O2" DOOR_CMD="$O2" LOG_CMD=true NAP=0 TMPW="${TMPDIR:-/tmp}"
at_from() { [ "$(md5sum "$ROOT/finance/owner_console.py" | cut -c1-8)" = fe3a608b ]; }
at_to() { [ "$(md5sum "$ROOT/finance/owner_console.py" | cut -c1-32)" = "$(awk '$2=="finance/owner_console.py"{print $1}' "$KD/TO_PINS.md5")" ]; }
want() { [ -z "${PART:-}" ] || [ "$PART" = "$1" ]; }
if want A; then mk; A0=$(md5sum "$ROOT/assetapp/assets.db" | cut -c1-32); o=$(bash "$KD/install_S1079_RM_CONSOLE_LINE.sh" 2>&1); chk "install ends INSTALLED" '[[ "$o" == *"S1079_RM_CONSOLE_LINE INSTALLED"* ]]'
chk "owner_console.py at TO" 'at_to'
chk "[3/6] walk 10/10 twice + the control red" '[[ "$o" == *"[3/6] the walk on copies of the live databases: S1079 walk 10/10, twice; the control: CONTROL: "*" went red as they must"* ]]'
chk "[5/6] the console built with the new file: the R&M line last in Scans & papers" '[[ "$o" == *"[5/6] the console built once"*"last line: R&M: "* ]]'
chk "the asset database untouched, no .pyc beside rm.py" '[ "$(md5sum "$ROOT/assetapp/assets.db" | cut -c1-32)" = "$A0" ] && [ ! -e "$ROOT/assetapp/__pycache__" ]'
o=$(bash "$KD/install_S1079_RM_CONSOLE_LINE.sh" 2>&1); chk "second run: ALREADY INSTALLED" '[[ "$o" == *"ALREADY INSTALLED"* ]]'
ou=$(bash "$KD/undo_s1079.sh" 2>&1); chk "undo puts the FROM bytes back" 'at_from'; fi
if want B; then mk; echo "# x" >> "$ROOT/finance/owner_console.py"; o=$(bash "$KD/install_S1079_RM_CONSOLE_LINE.sh" 2>&1); chk "a FROM mismatch stops at [2/6], nothing placed" '[[ "$o" == *"[2/6]"*"changed after this kit"* ]] && [ ! -e "$ROOT/finance/owner_console.py.bak_S1079_fe3a608b" ]'
mk; sed -i 's/^def console_line(db):/def console_line_x(db):/' "$ROOT/assetapp/rm.py"; o=$(bash "$KD/install_S1079_RM_CONSOLE_LINE.sh" 2>&1); chk "rm.py without console_line stops at [2/6], nothing placed" '[[ "$o" == *"[2/6]"*"has no console_line"* ]] && at_from'; fi
for r in 4 5; do want R$r || continue; mk; o=$(REHEARSE_RED_AT=$r bash "$KD/install_S1079_RM_CONSOLE_LINE.sh" 2>&1); chk "a forced red at [$r/6] puts all back" '[[ "$o" == *"putting it back"* ]] && at_from'; done
if want D; then mk; o=$(DRY=1 bash "$KD/install_S1079_RM_CONSOLE_LINE.sh" 2>&1); chk "DRY=1 writes nothing" '[[ "$o" == *"DRY RUN: every gate"* ]] && at_from'; fi
rm -rf "$T" "$O2"; echo "S1079 rehearsal $g/$n"
