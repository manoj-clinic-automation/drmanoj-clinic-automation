#!/bin/bash
# rehearse_s1176.sh ROOTDIR [STEP] (ROOTDIR/root holds a live-shaped finance/ with finance.db) -- the installer on a made-up root (service,
# doors and log faked): dry . install . again . undo . red at 4 . red at 5 . red after the data step . file at FROM and the seven lines back.
set -u; F="$1"; ONLY="${2:-}"; K="$(cd "$(dirname "$0")" && pwd)"; n=0; t=0
mkdir -p "$F/bin" "$F/root/deploy" "$F/tmp"; printf '#!/bin/bash\necho 200\n' > "$F/bin/ok200"; chmod +x "$F/bin/ok200"
E="ROOT=$F/root LOCK=$F/root/deploy/.lock TMPW=$F/tmp APY=python3 VPY=python3 SYSTEMCTL=true HEALTH_CMD=$F/bin/ok200 DOOR_CMD=$F/bin/ok200 LOG_CMD=true NAP=0 LIVE_DB=$F/root/finance/finance.db SPINE=$F/root/finance/spine/spine.db"
I="$K/install_S1176_WRONG_TAPS_CLOSED.sh"
sev() { python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); print(c.execute(\"SELECT group_concat(id||':'||COALESCE(supplied,'n')||':'||COALESCE(arrived_by,'-'),'|') FROM purchase_order_line WHERE id IN (31,174,245,269,364,365,366)\").fetchone()[0])" "$F/root/finance/finance.db"; }
S0=$(sev)
chk() { t=$((t+1)); if echo "$2" | grep -q -e "$3"; then n=$((n+1)); echo "ok   R$t $1"; else echo "RED  R$t $1: $(echo "$2" | tail -3 | tr '\n' ' ' | cut -c1-300)"; fi; }
go() { [ -z "$ONLY" ] || [ "$ONLY" = "$1" ]; }
go 1 && { a=$(env $E DRY=1 bash "$I" 2>&1); chk "dry run" "$a" "DRY RUN: every gate"; chk "dry run writes no line" "$(sev)" "^$S0$"; }
go 2 && { b=$(env $E bash "$I" 2>&1); chk "install" "$b" "S1176_WRONG_TAPS_CLOSED INSTALLED"; chk "the seven closed" "$b" "S1176 closed: 31 closed | 174 closed | 245 closed | 269 closed | 364 closed | 365 closed | 366 closed"; echo "$b" | grep -E "^\[|      " | cut -c1-240; }
go 3 && { c=$(env $E bash "$I" 2>&1); chk "again" "$c" "ALREADY INSTALLED"; }
go 4 && { d=$(env ROOT=$F/root SYSTEMCTL=true VPY=python3 LIVE_DB=$F/root/finance/finance.db bash "$K/undo_s1176.sh" 2>&1); chk "undo" "$d" "UNDONE"; chk "undo puts the file back" "$d" "hub_panels.py back at 7277e141"; chk "undo puts the seven back" "$(sev)" "^$S0$"; }
go 5 && { e=$(env $E REHEARSE_RED_AT=4 bash "$I" 2>&1); chk "red at 4 put back" "$e" "hub_panels.py back at 7277e141"; }
go 6 && { f=$(env $E REHEARSE_RED_AT=5 bash "$I" 2>&1); chk "red at 5 put back" "$f" "hub_panels.py back at 7277e141"; }
go 7 && { g=$(env $E REHEARSE_RED_AT=6 bash "$I" 2>&1); chk "red after the data step put back" "$g" "hub_panels.py back at 7277e141"; chk "red after the data step: the seven back" "$(sev)" "^$S0$"; }
go 8 && { h=$(md5sum "$F/root/finance/hub_panels.py" | cut -c1-8); chk "the file at FROM after the reds" "$h" "^7277e141$"; chk "the seven as they were after the reds" "$(sev)" "^$S0$"; }
echo "REHEARSAL $n/$t"
