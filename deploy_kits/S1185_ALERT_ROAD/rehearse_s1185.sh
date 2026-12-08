#!/bin/bash
# rehearse_s1185.sh ROOTDIR [STEP] (ROOTDIR/root holds a live-shaped finance/ with finance.db) -- the installer on a made-up root (service,
# doors, log and crontab faked): dry . install . again . undo . red at 4 . red at 5 . red after the reading -- files at FROM, crontab back.
set -u; F="$1"; ONLY="${2:-}"; K="$(cd "$(dirname "$0")" && pwd)"; n=0; t=0
mkdir -p "$F/bin" "$F/root/deploy" "$F/tmp"; printf '#!/bin/bash\necho 200\n' > "$F/bin/ok200"; chmod +x "$F/bin/ok200"
CT="$F/cron.txt"; [ -s "$CT" ] || printf '*/5 * * * * cd /root/finance && true # S702\n' > "$CT"
printf '#!/bin/bash\nif [ "$1" = "-l" ]; then cat "%s"; elif [ "$1" = "-" ]; then cat > "%s"; fi\n' "$CT" "$CT" > "$F/bin/crontab"; chmod +x "$F/bin/crontab"
E="ROOT=$F/root LOCK=$F/root/deploy/.lock TMPW=$F/tmp APY=python3 VPY=python3 SYSTEMCTL=true HEALTH_CMD=$F/bin/ok200 DOOR_CMD=$F/bin/ok200 LOG_CMD=true NAP=0 LIVE_DB=$F/root/finance/finance.db CRONTAB=$F/bin/crontab"
I="$K/install_S1185_ALERT_ROAD.sh"
files() { echo "$(md5sum "$F/root/finance/porders.py" | cut -c1-8) $(md5sum "$F/root/finance/sanjeevni_approvals.py" | cut -c1-8) $(md5sum "$F/root/finance/aaj_duties.json" | cut -c1-8) $(md5sum "$F/root/finance/aaj_seed.py" | cut -c1-8) $([ -e "$F/root/finance/pharm_alert.py" ] && echo new || echo none) $(grep -c S1185_PHARM_ALERT "$CT")"; }
FROM="0dd465c5 4629f569 e25e91ef 3fe6b45a none 0"
chk() { t=$((t+1)); if echo "$2" | grep -q -e "$3"; then n=$((n+1)); echo "ok   R$t $1"; else echo "RED  R$t $1: $(echo "$2" | tail -3 | tr '\n' ' ' | cut -c1-300)"; fi; }
go() { [ -z "$ONLY" ] || [ "$ONLY" = "$1" ]; }
go 1 && { a=$(env $E DRY=1 bash "$I" 2>&1); chk "dry run" "$a" "DRY RUN: every gate"; chk "dry run writes nothing" "$(files)" "^$FROM$"; }
go 2 && { b=$(env $E bash "$I" 2>&1); chk "install" "$b" "S1185_ALERT_ROAD INSTALLED"; chk "install places all and the crontab line" "$(files)" "^[0-9a-f]\{8\} [0-9a-f]\{8\} [0-9a-f]\{8\} [0-9a-f]\{8\} new 1$"; echo "$b" | grep -E "^\[" | cut -c1-240; }
go 3 && { c=$(env $E bash "$I" 2>&1); chk "again" "$c" "ALREADY INSTALLED"; }
go 4 && { d=$(env ROOT=$F/root SYSTEMCTL=true CRONTAB=$F/bin/crontab bash "$K/undo_s1185.sh" 2>&1); chk "undo" "$d" "UNDONE"; chk "undo puts all back" "$(files)" "^$FROM$"; }
go 5 && { e=$(env $E REHEARSE_RED_AT=4 bash "$I" 2>&1); chk "red at 4 put back" "$(files)" "^$FROM$"; }
go 6 && { f=$(env $E REHEARSE_RED_AT=5 bash "$I" 2>&1); chk "red at 5 put back" "$(files)" "^$FROM$"; }
go 7 && { g=$(env $E REHEARSE_RED_AT=6 bash "$I" 2>&1); chk "red after the reading put back" "$(files)" "^$FROM$"; }
echo "REHEARSAL $n/$t"
