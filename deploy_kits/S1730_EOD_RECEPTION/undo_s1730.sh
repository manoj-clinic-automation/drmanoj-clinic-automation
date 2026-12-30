#!/bin/bash
# undo_s1730.sh -- S1730_EOD_RECEPTION back out: darpan_eod.py (899bc292) and portal.py (8d1e609f) from their backups; both services restarted.
set -u
ROOT="${ROOT:-/root}"; FIN="${FIN:-$ROOT/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; PSVC="${PSVC:-clinic-portal}"
B1="$FIN/darpan_eod.py.bak_S1730_899bc292"; B2="$ROOT/portal/portal.py.bak_S1730_8d1e609f"
[ -s "$B1" ] && cat "$B1" > "$FIN/.darpan_eod.py.undo1730" && mv -f "$FIN/.darpan_eod.py.undo1730" "$FIN/darpan_eod.py" \
  && echo "darpan_eod.py restored ($(md5sum "$FIN/darpan_eod.py" | cut -c1-8))"
[ -s "$B2" ] && \cp -p "$B2" "$ROOT/portal/portal.py" && echo "portal.py restored ($(md5sum "$ROOT/portal/portal.py" | cut -c1-8))"
"$SYSTEMCTL" restart "$SVC"; "$SYSTEMCTL" restart "$PSVC"
echo "S1730 UNDONE"
