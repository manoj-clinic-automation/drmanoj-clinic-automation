#!/bin/bash
# rehearse_s1180.sh ROOTDIR [STEP] -- the installer on a made-up root (service, doors and log faked): dry . install . again . undo . red at 4,
# 5 and after placing -- the file at FROM each time.
set -u; F="$1"; ONLY="${2:-}"; K="$(cd "$(dirname "$0")" && pwd)"; n=0; t=0
mkdir -p "$F/bin" "$F/root/deploy" "$F/tmp"; printf '#!/bin/bash\necho 200\n' > "$F/bin/ok200"; chmod +x "$F/bin/ok200"
E="ROOT=$F/root LOCK=$F/root/deploy/.lock TMPW=$F/tmp APY=python3 VPY=python3 SYSTEMCTL=true HEALTH_CMD=$F/bin/ok200 DOOR_CMD=$F/bin/ok200 LOG_CMD=true NAP=0 LIVE_DB=$F/root/finance/finance.db SPINE=$F/root/finance/spine/spine.db"
I="$K/install_S1180_SHORT_LIST_RECENT.sh"; FILE="$F/root/finance/order_track_page.py"
chk() { t=$((t+1)); if echo "$2" | grep -q -e "$3"; then n=$((n+1)); echo "ok   R$t $1"; else echo "RED  R$t $1: $(echo "$2" | tail -3 | tr '\n' ' ' | cut -c1-300)"; fi; }
go() { [ -z "$ONLY" ] || [ "$ONLY" = "$1" ]; }
m8() { md5sum "$FILE" | cut -c1-8; }
go 1 && { a=$(env $E DRY=1 bash "$I" 2>&1); chk "dry run" "$a" "DRY RUN: every gate"; chk "dry run writes nothing" "$(m8)" "^1358ad32$"; }
go 2 && { b=$(env $E bash "$I" 2>&1); chk "install" "$b" "S1180_SHORT_LIST_RECENT INSTALLED"; echo "$b" | grep -E "^\[" | cut -c1-240; }
go 3 && { c=$(env $E bash "$I" 2>&1); chk "again" "$c" "ALREADY INSTALLED"; }
go 4 && { d=$(env ROOT=$F/root SYSTEMCTL=true VPY=python3 LIVE_DB=$F/root/finance/finance.db bash "$K/undo_s1180.sh" 2>&1); chk "undo" "$d" "UNDONE"; chk "undo puts the file back" "$(m8)" "^1358ad32$"; }
go 5 && { e=$(env $E REHEARSE_RED_AT=4 bash "$I" 2>&1); chk "red at 4 put back" "$(m8)" "^1358ad32$"; }
go 6 && { f=$(env $E REHEARSE_RED_AT=5 bash "$I" 2>&1); chk "red at 5 put back" "$(m8)" "^1358ad32$"; }
go 7 && { g=$(env $E REHEARSE_RED_AT=6 bash "$I" 2>&1); chk "red after placing put back" "$(m8)" "^1358ad32$"; }
echo "REHEARSAL $n/$t"
