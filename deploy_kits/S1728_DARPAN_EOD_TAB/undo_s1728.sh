#!/bin/bash
# undo_s1728.sh -- puts darpan_eod.py back to S1726's 1c30ac5d (the sheet stays, the tab goes), restarts clinic-finance.
set -u
ROOT="${ROOT:-/root}"; FIN="${FIN:-$ROOT/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
B="$FIN/darpan_eod.py.bak_S1728_1c30ac5d"
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
[ -s "$B" ] || { echo "!! no backup $B - nothing changed"; exit 1; }
cat "$B" > "$FIN/.darpan_eod.py.undo1728" && mv -f "$FIN/.darpan_eod.py.undo1728" "$FIN/darpan_eod.py" || { echo "!! could not put darpan_eod.py back"; exit 1; }
[ "$(md5sum "$FIN/darpan_eod.py" | cut -c1-8)" = 1c30ac5d ] || { echo "!! darpan_eod.py read back is not 1c30ac5d"; exit 1; }
"$SYSTEMCTL" restart "$SVC"
h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done
echo "S1728 UNDONE: darpan_eod.py 1c30ac5d (the sheet stays, no tab), finance $h"
