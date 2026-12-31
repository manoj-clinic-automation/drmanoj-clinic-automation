#!/bin/bash
# undo_s1767.sh -- the three files back from their backups, clinic-finance and clinic-portal restarted. The log goes on as S1761 left it; no messages.
set -u
FIN="${FIN:-/root/finance}"; L="${LIST:-anydesk_book.py:fb27369e marg_door.py:788b9e1a}"
for x in $L; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1767_$p"; [ -s "$b" ] || { echo "no backup of $f"; continue; }
  cat "$b" > "$FIN/.$f.u" && chmod --reference="$b" "$FIN/.$f.u" && mv -f "$FIN/.$f.u" "$FIN/$f"; echo "$f $(md5sum "$FIN/$f" | cut -c1-8) (was $p)"; done
PORT="${PORT:-/root/portal}"; B="$PORT/portal.py.bak_S1767_16f32977"; [ -s "$B" ] && { cat "$B" > "$PORT/.portal.py.u" && chmod --reference="$B" "$PORT/.portal.py.u" && chown --reference="$B" "$PORT/.portal.py.u" && mv -f "$PORT/.portal.py.u" "$PORT/portal.py"; echo "portal.py $(md5sum "$PORT/portal.py" | cut -c1-8) (was 16f32977)"; "${SYSTEMCTL:-systemctl}" restart "${PSVC:-clinic-portal}"; }
"${SYSTEMCTL:-systemctl}" restart "${SVC:-clinic-finance}"; echo "S1767 UNDONE"
