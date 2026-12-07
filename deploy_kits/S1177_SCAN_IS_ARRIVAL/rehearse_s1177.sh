#!/bin/bash
# rehearse_s1177.sh ROOTDIR [STEP] (ROOTDIR/root holds a live-shaped finance/ with finance.db) -- the installer on a made-up root (service,
# doors and log faked): dry . install . again . undo . red at 4 . red at 5 . red after placing . the three files at FROM.
set -u; F="$1"; ONLY="${2:-}"; K="$(cd "$(dirname "$0")" && pwd)"; n=0; t=0
mkdir -p "$F/bin" "$F/root/deploy" "$F/tmp"; printf '#!/bin/bash\necho 200\n' > "$F/bin/ok200"; chmod +x "$F/bin/ok200"
E="ROOT=$F/root LOCK=$F/root/deploy/.lock TMPW=$F/tmp APY=python3 VPY=python3 SYSTEMCTL=true HEALTH_CMD=$F/bin/ok200 DOOR_CMD=$F/bin/ok200 LOG_CMD=true NAP=0 LIVE_DB=$F/root/finance/finance.db SPINE=$F/root/finance/spine/spine.db"
I="$K/install_S1177_SCAN_IS_ARRIVAL.sh"
pins() { (cd "$F/root/finance" && md5sum order_flow.py porders_s454.py order_track_page.py | cut -c1-8 | tr '\n' ' '); }
P0="2e9720f0 0a1cc1ce 2cf6ad50 "
chk() { t=$((t+1)); if echo "$2" | grep -q -e "$3"; then n=$((n+1)); echo "ok   R$t $1"; else echo "RED  R$t $1: $(echo "$2" | tail -3 | tr '\n' ' ' | cut -c1-300)"; fi; }
go() { [ -z "$ONLY" ] || [ "$ONLY" = "$1" ]; }
go 1 && { a=$(env $E DRY=1 bash "$I" 2>&1); chk "dry run" "$a" "DRY RUN: every gate"; chk "dry run places nothing" "$(pins)" "^$P0$"; }
go 2 && { b=$(env $E bash "$I" 2>&1); chk "install" "$b" "S1177_SCAN_IS_ARRIVAL INSTALLED"; chk "the strip drawn after placing" "$b" "reception strip: "; echo "$b" | grep -E "^\[|      " | cut -c1-240; }
go 3 && { c=$(env $E bash "$I" 2>&1); chk "again" "$c" "ALREADY INSTALLED"; }
go 4 && { d=$(env ROOT=$F/root SYSTEMCTL=true VPY=python3 LIVE_DB=$F/root/finance/finance.db bash "$K/undo_s1177.sh" 2>&1); chk "undo" "$d" "UNDONE"; chk "undo puts the three back" "$(pins)" "^$P0$"; }
go 5 && { e=$(env $E REHEARSE_RED_AT=4 bash "$I" 2>&1); chk "red at 4 put back" "$e" "order_track_page.py back at 2cf6ad50"; }
go 6 && { f=$(env $E REHEARSE_RED_AT=5 bash "$I" 2>&1); chk "red at 5 put back" "$f" "porders_s454.py back at 0a1cc1ce"; }
go 7 && { g=$(env $E REHEARSE_RED_AT=6 bash "$I" 2>&1); chk "red after placing put back" "$g" "order_flow.py back at 2e9720f0"; }
go 8 && chk "the three files at FROM after the reds" "$(pins)" "^$P0$"
echo "REHEARSAL $n/$t"
