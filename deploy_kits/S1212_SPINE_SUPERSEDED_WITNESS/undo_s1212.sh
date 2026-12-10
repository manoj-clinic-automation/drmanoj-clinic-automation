#!/bin/bash
# undo_s1212.sh -- S1212_SPINE_SUPERSEDED_WITNESS taken back: /root/finance/spine/spine_build.py back to 402a4d7a from its backup.
# Nothing else was written by the kit (no table, no setting, no service). The next 10-minute cron build uses the old file again.
set -u
ROOT="${ROOT:-/root}"
B="$ROOT/finance/spine/spine_build.py.bak_S1212_402a4d7a"
[ -f "$B" ] && \cp -p "$B" "$ROOT/finance/spine/spine_build.py" && echo "spine_build.py back at $(md5sum "$ROOT/finance/spine/spine_build.py" | cut -c1-8)"
echo "S1212 undone $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST')"
