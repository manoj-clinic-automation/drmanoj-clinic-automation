#!/bin/bash
# undo_s1769.sh -- S1769_SPINE_RETURNS_KEPT taken back: /root/finance/spine/spine_build.py back to 2df1d361 from its backup.
# Nothing else was written by the kit (no table, no setting, no service). The next 10-minute cron build uses the old file again.
set -u
ROOT="${ROOT:-/root}"
B="$ROOT/finance/spine/spine_build.py.bak_S1769_2df1d361"
[ -f "$B" ] && \cp -p "$B" "$ROOT/finance/spine/spine_build.py" && echo "spine_build.py back at $(md5sum "$ROOT/finance/spine/spine_build.py" | cut -c1-8)"
echo "S1769 undone $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST')"
