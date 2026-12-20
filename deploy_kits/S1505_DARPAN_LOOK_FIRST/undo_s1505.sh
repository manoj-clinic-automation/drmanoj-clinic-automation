#!/bin/bash
# undo_s1505.sh -- S1505_DARPAN_LOOK_FIRST back out: order_d1053.py, darpan_book.py, darpan_kal.py and darpan_kal.html from their backups,
# look_first.py taken away (kept beside as look_first.py.undone_S1505). Darpan's tab and his OK as before; the answers already given stay in
# the table order_look (read by nothing).
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in order_d1053.py:846723dd darpan_book.py:48ab69be darpan_kal.py:3dc05d8b darpan_kal.html:595d5098; do f=${p%%:*}; h=${p##*:}; B="$ROOT/finance/$f.bak_S1505_$h"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
[ -e "$ROOT/finance/look_first.py" ] && mv -f "$ROOT/finance/look_first.py" "$ROOT/finance/look_first.py.undone_S1505" && echo "look_first.py taken away"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
