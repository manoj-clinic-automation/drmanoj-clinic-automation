#!/bin/bash
# undo_s1735.sh -- puts sanjeevni_revenue.py back to c63ac460 (GST and stationery as typed in again; his entries stay), restarts clinic-finance.
set -u
ROOT="${ROOT:-/root}"; FIN="${FIN:-$ROOT/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
B="$FIN/sanjeevni_revenue.py.bak_S1735_c63ac460"
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
[ -s "$B" ] || { echo "!! no backup $B - nothing changed"; exit 1; }
cat "$B" > "$FIN/.sanjeevni_revenue.py.undo1735" && mv -f "$FIN/.sanjeevni_revenue.py.undo1735" "$FIN/sanjeevni_revenue.py" || { echo "!! could not put sanjeevni_revenue.py back"; exit 1; }
[ "$(md5sum "$FIN/sanjeevni_revenue.py" | cut -c1-8)" = c63ac460 ] || { echo "!! sanjeevni_revenue.py read back is not c63ac460"; exit 1; }
"$SYSTEMCTL" restart "$SVC"
h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done
echo "S1735 UNDONE: sanjeevni_revenue.py c63ac460, finance $h"
