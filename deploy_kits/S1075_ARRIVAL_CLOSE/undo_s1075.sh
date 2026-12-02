#!/bin/bash
# undo_s1075.sh -- first puts the seven lines of the data step back (s1075_answers.py --undo, while the S1075 code is still there), then
# hub_panels.py and stock_watch.py from their .bak_S1075_*; restarts finance. The table s1075_close stays (a record; nothing reads it then).
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FSVC="${FSVC:-clinic-finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
(cd "$ROOT/finance" && "$VPY" -W ignore -B "$KDIR/s1075_answers.py" --db "$LIVE_DB" --finance "$ROOT/finance" --undo 2>&1 | tail -1)
for e in "hub_panels.py 2e63986b" "stock_watch.py 02894900"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/finance/$n.bak_S1075_$fr"
  [ -f "$b" ] && \cp -p "$b" "$ROOT/finance/$n" && echo "restored finance/$n ($fr)" || echo "!! no backup $b"; done
"$SYSTEMCTL" restart "$FSVC" && echo "S1075 UNDONE -- $FSVC restarted"
