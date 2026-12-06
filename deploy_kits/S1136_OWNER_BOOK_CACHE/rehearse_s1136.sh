#!/bin/bash
# rehearse_s1136.sh ROOTDIR [STEP] (ROOTDIR/root holds a live-shaped finance/ with finance.db and finance/logs/) -- the installer on a made-up root (service, doors and log faked): dry . install . again . undo .
# red at 4 . red at 5 . files at FROM. STEP (1-7) runs one step only (each walks the real-shaped copies, so a step can take a minute).
set -u; F="$1"; ONLY="${2:-}"; K="$(cd "$(dirname "$0")" && pwd)"; n=0; t=0
mkdir -p "$F/bin" "$F/root/deploy" "$F/tmp"; printf '#!/bin/bash\necho 200\n' > "$F/bin/ok200"; chmod +x "$F/bin/ok200"
E="ROOT=$F/root LOCK=$F/root/deploy/.lock TMPW=$F/tmp APY=python3 VPY=python3 SYSTEMCTL=true HEALTH_CMD=$F/bin/ok200 DOOR_CMD=$F/bin/ok200 LOG_CMD=true NAP=0"
I="$K/install_S1136_OWNER_BOOK_CACHE.sh"
chk() { t=$((t+1)); if echo "$2" | grep -q "$3"; then n=$((n+1)); echo "ok   R$t $1"; else echo "RED  R$t $1: $(echo "$2" | tail -3 | tr '\n' ' ' | cut -c1-300)"; fi; }
go() { [ -z "$ONLY" ] || [ "$ONLY" = "$1" ]; }
python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); c.execute(\"UPDATE setting SET value='wa,darpan,reception,owner' WHERE key='book.pages'\"); c.commit()" "$F/root/finance/finance.db"
go 1 && { a=$(env $E DRY=1 bash "$I" 2>&1); chk "dry run" "$a" "DRY RUN: every gate"; }
go 2 && { b=$(env $E bash "$I" 2>&1); chk "install" "$b" "S1136_OWNER_BOOK_CACHE INSTALLED"; echo "$b" | grep -E "^\[|      " | cut -c1-200; }
go 3 && { c=$(env $E bash "$I" 2>&1); chk "again" "$c" "ALREADY INSTALLED"; }
go 4 && { d=$(env ROOT=$F/root SYSTEMCTL=true VPY=python3 bash "$K/undo_s1136.sh" 2>&1); chk "undo" "$d" "UNDONE"; chk "undo puts S1134's file back" "$d" "back at a7ba8ba3"; }
go 5 && { e=$(env $E REHEARSE_RED_AT=4 bash "$I" 2>&1); chk "red at 4 put back" "$e" "back at a7ba8ba3"; }
go 6 && { f=$(env $E REHEARSE_RED_AT=5 bash "$I" 2>&1); chk "red at 5 put back" "$f" "back at a7ba8ba3"; }
go 7 && { g=$(cd "$F/root/finance" && md5sum owner_book.py | cut -c1-8 | tr "\n" " "); chk "files at FROM after the reds" "$g" "^a7ba8ba3 $"; }
echo "REHEARSAL $n/$t"
