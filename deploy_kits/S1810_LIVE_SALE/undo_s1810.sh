#!/bin/bash
# undo_s1810.sh -- marg_door.py and portal.py back from their backups, the two new files away, clinic-finance and clinic-portal restarted. The bills kept so far stay in live_sale_print.
set -u
FIN="${FIN:-/root/finance}"; L="marg_door.py:8dd615da"
for x in $L; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1810_$p"; [ -s "$b" ] || { echo "no backup of $f"; continue; }
  cat "$b" > "$FIN/.$f.u" && chmod --reference="$b" "$FIN/.$f.u" && mv -f "$FIN/.$f.u" "$FIN/$f"; echo "$f $(md5sum "$FIN/$f" | cut -c1-8) (was $p)"; done
rm -f "$FIN/live_sale.py" "$FIN/live_sale_read.py"
PORT="${PORT:-/root/portal}"; B="$PORT/portal.py.bak_S1810_ddbb9cc0"; [ -s "$B" ] && { cat "$B" > "$PORT/.portal.py.u" && chmod --reference="$B" "$PORT/.portal.py.u" && chown --reference="$B" "$PORT/.portal.py.u" && mv -f "$PORT/.portal.py.u" "$PORT/portal.py"; echo "portal.py $(md5sum "$PORT/portal.py" | cut -c1-8) (was ddbb9cc0)"; "${SYSTEMCTL:-systemctl}" restart "${PSVC:-clinic-portal}"; }
"${SYSTEMCTL:-systemctl}" restart "${SVC:-clinic-finance}"; echo "S1810 UNDONE"
