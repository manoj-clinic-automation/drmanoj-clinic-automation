#!/bin/bash
# undo_s1708.sh -- S1708_PACKS_ONE_SCREEN back out: packs.py (4f3a0d2c) and packs.html (57784c51) from their backups, the new packs_old.html
# taken away, clinic-finance restarted. Nothing in finance.db changed (the sends' files were already recorded; the ticks are the page's own).
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in packs.py:4f3a0d2c packs.html:57784c51; do f=${p%%:*}; B="$ROOT/finance/$f.bak_S1708_${p##*:}"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
[ -e "$ROOT/finance/packs_old.html" ] && rm -f "$ROOT/finance/packs_old.html" && echo "packs_old.html taken away"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
