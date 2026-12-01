#!/bin/bash
# undo_s1050.sh · kit S1050_FULL_MOBILE -- push_patient_join.py back from its .bak_S1050_7d3d9ef3 copy; the next tracker pass (and the
# hourly sync) then send and store the workbook without the full number again. Refused when a later kit changed the file. Nothing deleted.
set -u
KIT="S1050_FULL_MOBILE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; N="followup_tracker/push_patient_join.py"; FR="7d3d9ef3"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
TO="$(awk -v f="$N" '$2==f{print $1}' "$KDIR/TO_PINS.md5")"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing undone. Run it again in five minutes."; exit 3; }
echo "$KIT undo $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
[ "$(m5 "$ROOT/$N")" = "$TO" ] || { echo "!! $ROOT/$N is $(m5 "$ROOT/$N" | cut -c1-8), not S1050's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }
B="$ROOT/$N.bak_S1050_$FR"; [ -f "$B" ] && [ "$(m5 "$B" | cut -c1-8)" = "$FR" ] || { echo "!! the backup is missing - STOP, nothing undone. Tell Claude."; exit 1; }
T="$ROOT/followup_tracker/.push_patient_join.py.u1050"
\cp -p "$B" "$T" && mv -f "$T" "$ROOT/$N" || { echo "!! could not put the file back - send a photo of this screen to Claude."; exit 1; }
[ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$FR" ] || { echo "!! the file is not back at $FR - send a photo of this screen to Claude."; exit 1; }
echo "$KIT: UNDONE (push_patient_join.py back at $FR; the next tracker pass sends the workbook without the full number)"
