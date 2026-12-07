#!/bin/bash
# rehearse_s1169.sh ROOTDIR [STEP] (ROOTDIR/root holds a live-shaped finance/ with finance.db) -- the installer on a made-up root (service,
# doors and log faked; no tick, WAIT_TICK=0): dry . install . again . undo . red at 4 . red at 5 . file at FROM.
set -u; F="$1"; ONLY="${2:-}"; K="$(cd "$(dirname "$0")" && pwd)"; n=0; t=0
mkdir -p "$F/bin" "$F/root/deploy" "$F/tmp"; printf '#!/bin/bash\necho 200\n' > "$F/bin/ok200"; chmod +x "$F/bin/ok200"
E="ROOT=$F/root LOCK=$F/root/deploy/.lock TMPW=$F/tmp APY=python3 VPY=python3 SYSTEMCTL=true HEALTH_CMD=$F/bin/ok200 DOOR_CMD=$F/bin/ok200 LOG_CMD=true NAP=0 WAIT_TICK=0 LIVE_DB=$F/root/finance/finance.db SPINE=$F/root/finance/spine/spine.db"
I="$K/install_S1169_STOPLIFT_ON_TICK.sh"
chk() { t=$((t+1)); if echo "$2" | grep -q -e "$3"; then n=$((n+1)); echo "ok   R$t $1"; else echo "RED  R$t $1: $(echo "$2" | tail -3 | tr '\n' ' ' | cut -c1-300)"; fi; }
go() { [ -z "$ONLY" ] || [ "$ONLY" = "$1" ]; }
go 1 && { a=$(env $E DRY=1 bash "$I" 2>&1); chk "dry run" "$a" "DRY RUN: every gate"; }
go 2 && { b=$(env $E bash "$I" 2>&1); chk "install" "$b" "S1169_STOPLIFT_ON_TICK INSTALLED"; chk "the data step ran" "$b" "\[5/6\] queued for the tick"; echo "$b" | grep -E "^\[|^   " | cut -c1-220; }
go 3 && { c=$(env $E bash "$I" 2>&1); chk "again" "$c" "ALREADY INSTALLED"; }
go 4 && { d=$(env ROOT=$F/root SYSTEMCTL=true bash "$K/undo_s1169.sh" 2>&1); chk "undo" "$d" "UNDONE"; chk "undo puts order_s778 back" "$d" "order_s778.py back at 1af64e87"; }
go 5 && { e=$(env $E REHEARSE_RED_AT=4 bash "$I" 2>&1); chk "red at 4 put back" "$e" "order_s778.py back at 1af64e87"; }
go 6 && { f=$(env $E REHEARSE_RED_AT=5 bash "$I" 2>&1); chk "red at 5 put back" "$f" "order_s778.py back at 1af64e87"; }
go 7 && { g=$(md5sum "$F/root/finance/order_s778.py" | cut -c1-8); chk "the file at FROM after the reds" "$g" "^1af64e87$"; }
echo "REHEARSAL $n/$t"
