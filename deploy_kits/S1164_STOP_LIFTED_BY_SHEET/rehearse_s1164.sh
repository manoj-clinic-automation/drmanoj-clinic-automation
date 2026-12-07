#!/bin/bash
# rehearse_s1164.sh ROOTDIR [STEP] (ROOTDIR/root holds a live-shaped finance/ with finance.db) -- the installer on a made-up root (service, doors
# and log faked): dry . install . again . undo . red at 4 . red at 5 . file at FROM. STEP (1-7) runs one step only (each walks the real-shaped
# copies, so a step can take a minute or two).
set -u; F="$1"; ONLY="${2:-}"; K="$(cd "$(dirname "$0")" && pwd)"; n=0; t=0
mkdir -p "$F/bin" "$F/root/deploy" "$F/tmp"; printf '#!/bin/bash\necho 200\n' > "$F/bin/ok200"; chmod +x "$F/bin/ok200"
E="ROOT=$F/root LOCK=$F/root/deploy/.lock TMPW=$F/tmp APY=python3 VPY=python3 SYSTEMCTL=true HEALTH_CMD=$F/bin/ok200 DOOR_CMD=$F/bin/ok200 LOG_CMD=true NAP=0 LIVE_DB=$F/root/finance/finance.db SPINE=$F/root/finance/spine/spine.db"
I="$K/install_S1164_STOP_LIFTED_BY_SHEET.sh"
chk() { t=$((t+1)); if echo "$2" | grep -q -e "$3"; then n=$((n+1)); echo "ok   R$t $1"; else echo "RED  R$t $1: $(echo "$2" | tail -3 | tr '\n' ' ' | cut -c1-300)"; fi; }
go() { [ -z "$ONLY" ] || [ "$ONLY" = "$1" ]; }
go 1 && { a=$(env $E DRY=1 bash "$I" 2>&1); chk "dry run" "$a" "DRY RUN: every gate"; }
go 2 && { b=$(env $E bash "$I" 2>&1); chk "install" "$b" "S1164_STOP_LIFTED_BY_SHEET INSTALLED"; chk "install's first live pass reports" "$b" "lifted now:"; chk "install counts the cards" "$b" "the cards now:"; echo "$b" | grep -E "^\[|^lifted|^the cards" | cut -c1-220; }
go 3 && { c=$(env $E bash "$I" 2>&1); chk "again" "$c" "ALREADY INSTALLED"; }
go 4 && { d=$(env ROOT=$F/root SYSTEMCTL=true bash "$K/undo_s1164.sh" 2>&1); chk "undo" "$d" "UNDONE"; chk "undo puts order_s778 back" "$d" "order_s778.py back at 34c86e62"; chk "undo puts owner_book back" "$d" "owner_book.py back at e88e7826"; }
go 5 && { e=$(env $E REHEARSE_RED_AT=4 bash "$I" 2>&1); chk "red at 4 put back" "$e" "order_s778.py back at 34c86e62"; }
go 6 && { f=$(env $E REHEARSE_RED_AT=5 bash "$I" 2>&1); chk "red at 5 put back" "$f" "order_s778.py back at 34c86e62"; }
go 7 && { g=$(cd "$F/root/finance" && md5sum order_s778.py owner_book.py | cut -c1-8 | tr "\n" " "); chk "files at FROM after the reds" "$g" "^34c86e62 e88e7826 $"; }
echo "REHEARSAL $n/$t"
