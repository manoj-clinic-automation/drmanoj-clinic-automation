#!/bin/bash
# rehearse_s1182.sh ROOTDIR [STEP] -- the installer on a made-up root (service, doors and log faked): dry . install . again . undo . red at 4,
# 5 and after placing -- both files at FROM, book.pages and the carries as before each time.
set -u; F="$1"; ONLY="${2:-}"; K="$(cd "$(dirname "$0")" && pwd)"; n=0; t=0
mkdir -p "$F/bin" "$F/root/deploy" "$F/tmp"; printf '#!/bin/bash\necho 200\n' > "$F/bin/ok200"; chmod +x "$F/bin/ok200"
E="ROOT=$F/root LOCK=$F/root/deploy/.lock TMPW=$F/tmp APY=python3 VPY=python3 SYSTEMCTL=true HEALTH_CMD=$F/bin/ok200 DOOR_CMD=$F/bin/ok200 LOG_CMD=true NAP=0 LIVE_DB=$F/root/finance/finance.db SPINE=$F/root/finance/spine/spine.db"
I="$K/install_S1182_NIGHT_CHECKS_AGREE.sh"; DB="$F/root/finance/finance.db"
chk() { t=$((t+1)); if echo "$2" | grep -q -e "$3"; then n=$((n+1)); echo "ok   R$t $1"; else echo "RED  R$t $1: $(echo "$2" | tail -3 | tr '\n' ' ' | cut -c1-300)"; fi; }
go() { [ -z "$ONLY" ] || [ "$ONLY" = "$1" ]; }
st() { echo "$(md5sum "$F/root/finance/data_doctor.py" | cut -c1-8) $(md5sum "$F/root/finance/order_track.py" | cut -c1-8) $(python3 -c "
import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); p=c.execute(\"SELECT value FROM setting WHERE key='book.pages'\").fetchone()[0]
print(('carry' in p.split(',')), c.execute('SELECT COUNT(*) FROM order_carry WHERE done_at IS NULL AND dropped_at IS NULL').fetchone()[0])" "$DB")"; }
[ -s "$F/S0" ] || st > "$F/S0"; S0=$(cat "$F/S0"); echo "     start: $S0"
go 1 && { a=$(env $E DRY=1 bash "$I" 2>&1); chk "dry run" "$a" "DRY RUN: every gate"; chk "dry run writes nothing" "$(st)" "^$S0$"; }
go 2 && { b=$(env $E bash "$I" 2>&1); chk "install" "$b" "S1182_NIGHT_CHECKS_AGREE INSTALLED"; echo "$b" | grep -E "^\[" | cut -c1-260; }
go 3 && { c=$(env $E bash "$I" 2>&1); chk "again" "$c" "ALREADY INSTALLED"; }
go 4 && { d=$(env ROOT=$F/root SYSTEMCTL=true VPY=python3 LIVE_DB=$DB bash "$K/undo_s1182.sh" 2>&1); chk "undo" "$d" "UNDONE"; chk "undo puts files, pages and carries back" "$(st)" "^$S0$"; }
go 5 && { e=$(env $E REHEARSE_RED_AT=4 bash "$I" 2>&1); chk "red at 4 put back" "$(st)" "^$S0$"; }
go 6 && { f=$(env $E REHEARSE_RED_AT=5 bash "$I" 2>&1); chk "red at 5 put back" "$(st)" "^$S0$"; }
go 7 && { g=$(env $E REHEARSE_RED_AT=6 bash "$I" 2>&1); chk "red after placing put back (pages, carries)" "$(st)" "^$S0$"; }
echo "REHEARSAL $n/$t"
