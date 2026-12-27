#!/bin/bash
# undo_s1699.sh -- S1699_SANJ_BACK_FORTH back out: the seven files from their backups (the live files of 27-Dec), clinic-finance restarted.
# The ten pages are then sent as before (no Back / Home / Forward on them). Nothing else changes.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in darpan_app.py:fa851973 darpan_kal.py:3b25cce4 sale_check.py:00126cf6 section_count.py:222758e5 stockmatch.py:ffcbe936 stock_app.py:63c2d1b5 sanjeevni_approvals.py:b5bf79d8; do
  f=${p%%:*}; B="$ROOT/finance/$f.bak_S1699_${p##*:}"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"
done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
