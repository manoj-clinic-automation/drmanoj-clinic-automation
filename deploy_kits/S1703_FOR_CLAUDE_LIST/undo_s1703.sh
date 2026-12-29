#!/bin/bash
# undo_s1703.sh -- S1703_FOR_CLAUDE_LIST back out: task_desk.py (d723feb5) and task_desk.html (fefc53c2) from their backups, clinic-finance restarted.
# The two new tables (my_pic, my_reply) and the 'For Claude' list stay in finance.db; the old page simply does not read them.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in task_desk.py:d723feb5 task_desk.html:fefc53c2; do f=${p%%:*}; B="$ROOT/finance/$f.bak_S1703_${p##*:}"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
