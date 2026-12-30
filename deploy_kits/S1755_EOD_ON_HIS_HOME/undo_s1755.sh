#!/bin/bash
# undo_s1755.sh -- darpan_home.py back to ce9daaaf from its backup; clinic-finance restarted.
set -u
FIN="${FIN:-/root/finance}"; B="$FIN/darpan_home.py.bak_S1755_ce9daaaf"
[ -s "$B" ] || { echo "no backup - nothing undone"; exit 1; }
cat "$B" > "$FIN/.darpan_home.py.u" && chmod --reference="$B" "$FIN/.darpan_home.py.u" && mv -f "$FIN/.darpan_home.py.u" "$FIN/darpan_home.py" && echo "darpan_home.py restored ($(md5sum "$FIN/darpan_home.py" | cut -c1-8))"
"${SYSTEMCTL:-systemctl}" restart "${SVC:-clinic-finance}"; echo "S1755 UNDONE"
