#!/bin/bash
# undo_s1733.sh -- puts amir_day.py back to 41ffab10 (the line goes; the amir_marg_pay table stays), restarts clinic-finance.
set -u
ROOT="${ROOT:-/root}"; FIN="${FIN:-$ROOT/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
B="$FIN/amir_day.py.bak_S1733_41ffab10"
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
[ -s "$B" ] || { echo "!! no backup $B - nothing changed"; exit 1; }
cat "$B" > "$FIN/.amir_day.py.undo1733" && mv -f "$FIN/.amir_day.py.undo1733" "$FIN/amir_day.py" || { echo "!! could not put amir_day.py back"; exit 1; }
[ "$(md5sum "$FIN/amir_day.py" | cut -c1-8)" = 41ffab10 ] || { echo "!! amir_day.py read back is not 41ffab10"; exit 1; }
"$SYSTEMCTL" restart "$SVC"
h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done
echo "S1733 UNDONE: amir_day.py 41ffab10, finance $h"
