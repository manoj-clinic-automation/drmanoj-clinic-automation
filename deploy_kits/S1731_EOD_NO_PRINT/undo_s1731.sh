#!/bin/bash
# undo_s1731.sh -- S1731_EOD_NO_PRINT back out: darpan_eod.py (ea276230) and portal.py (a8e0779c, S1730's) from their backups; both services restarted.
set -u
ROOT="${ROOT:-/root}"; FIN="${FIN:-$ROOT/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; PSVC="${PSVC:-clinic-portal}"
B1="$FIN/darpan_eod.py.bak_S1731_ea276230"; B2="$ROOT/portal/portal.py.bak_S1731_a8e0779c"
[ -s "$B1" ] && cat "$B1" > "$FIN/.darpan_eod.py.undo1731" && mv -f "$FIN/.darpan_eod.py.undo1731" "$FIN/darpan_eod.py" \
  && echo "darpan_eod.py restored ($(md5sum "$FIN/darpan_eod.py" | cut -c1-8))"
[ -s "$B2" ] && \cp -p "$B2" "$ROOT/portal/portal.py" && echo "portal.py restored ($(md5sum "$ROOT/portal/portal.py" | cut -c1-8))"
"$SYSTEMCTL" restart "$SVC"; "$SYSTEMCTL" restart "$PSVC"
echo "S1731 UNDONE"
