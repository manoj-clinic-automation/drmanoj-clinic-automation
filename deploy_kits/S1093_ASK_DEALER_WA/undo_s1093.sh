#!/bin/bash
# undo_s1093.sh -- kit S1093_SUMMARY_HALVES: scan_register.py back to its FROM bytes from the .bak_S1093_* copy; finance restarted. Refused when
# the file is no longer the kit's own bytes (a later kit -- its undo first).
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"
FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
n="finance/scan_register.py"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
pin() { awk -v f="$2" '$2==f{print $1}' "$KDIR/$1"; }
fr="$(pin FROM_PINS.md5 "$n")"; to="$(pin TO_PINS.md5 "$n")"; f="$ROOT/$n"; b="$f.bak_S1093_${fr:0:8}"
[ "$(m5 "$f")" = "$fr" ] && { echo "S1093: nothing to undo - the old file is there."; exit 0; }
[ "$(m5 "$f")" = "$to" ] || { echo "!! $n is $(m5 "$f" | cut -c1-8) - a later change; undo that first. Nothing done."; exit 1; }
[ "$(m5 "$b")" = "$fr" ] || { echo "!! the backup $b is missing or not ${fr:0:8}. Nothing done. Tell Claude."; exit 1; }
\cp -p "$b" "$f" && [ "$(m5 "$f")" = "$fr" ] || { echo "!! could not put $n back. Tell Claude."; exit 1; }
"$SYSTEMCTL" restart "$FSVC" || true
echo "S1093 UNDONE $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'): scan_register.py back to ${fr:0:8}; $FSVC restarted"
