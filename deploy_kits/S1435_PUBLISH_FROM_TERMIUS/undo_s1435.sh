#!/bin/bash
# undo_s1435.sh -- S1435_PUBLISH_FROM_TERMIUS back out: the door from its backup, the word publish removed. No table or setting was made.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in "marg_door.py:fcbcfb13"; do f=${p%%:*}; h=${p##*:}; B="$ROOT/finance/$f.bak_S1435_$h"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
BIN="${BIN:-/usr/local/bin}"; grep -q S1435 "$BIN/publish" 2>/dev/null && rm -f "$BIN/publish" && echo "the word publish removed"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
