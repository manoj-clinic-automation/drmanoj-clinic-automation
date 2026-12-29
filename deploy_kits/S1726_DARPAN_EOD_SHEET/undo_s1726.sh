#!/bin/bash
# undo_s1726.sh -- puts darpan_kal.py back from .bak_S1726_33d3c0fe, moves darpan_eod.py aside, restarts clinic-finance.
# The three darpan_eod_* tables stay (nothing reads them without darpan_eod.py).
set -u
ROOT="${ROOT:-/root}"; FIN="${FIN:-$ROOT/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
B="$FIN/darpan_kal.py.bak_S1726_33d3c0fe"
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
[ -s "$B" ] || { echo "!! no backup $B - nothing changed"; exit 1; }
cat "$B" > "$FIN/.darpan_kal.py.undo1726" && mv -f "$FIN/.darpan_kal.py.undo1726" "$FIN/darpan_kal.py" || { echo "!! could not put darpan_kal.py back"; exit 1; }
[ "$(md5sum "$FIN/darpan_kal.py" | cut -c1-8)" = 33d3c0fe ] || { echo "!! darpan_kal.py read back is not 33d3c0fe"; exit 1; }
[ -e "$FIN/darpan_eod.py" ] && mv -f "$FIN/darpan_eod.py" "$FIN/darpan_eod.py.undone_S1726_$(date +%Y%m%d_%H%M%S)"
"$SYSTEMCTL" restart "$SVC"
h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done
echo "S1726 UNDONE: darpan_kal.py 33d3c0fe, darpan_eod.py moved aside, finance $h"
