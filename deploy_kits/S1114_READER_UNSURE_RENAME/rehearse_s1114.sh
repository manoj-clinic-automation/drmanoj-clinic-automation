#!/bin/bash
# rehearse_s1114.sh -- the installer on a made-up root (service, doors and log faked): dry . install . again . undo . red at 4 . red at 5.
set -u; F="$1"; K="$(cd "$(dirname "$0")" && pwd)"; n=0; t=0
mkdir -p "$F/bin"; printf '#!/bin/bash\necho 200\n' > "$F/bin/ok200"; chmod +x "$F/bin/ok200"
E="ROOT=$F/root LOCK=$F/root/deploy/.lock TMPW=$F/tmp APY=python3 VPY=python3 SYSTEMCTL=true HEALTH_CMD=$F/bin/ok200 DOOR_CMD=$F/bin/ok200 LOG_CMD=true NAP=0"
chk() { t=$((t+1)); if echo "$2" | grep -q "$3"; then n=$((n+1)); echo "ok   R$t $1"; else echo "RED  R$t $1: $(echo "$2" | tail -3 | tr '\n' ' ' | cut -c1-300)"; fi; }
a=$(env $E DRY=1 bash "$K/install_S1114_READER_UNSURE_RENAME.sh" 2>&1); chk "dry run" "$a" "DRY RUN: every gate"
b=$(env $E bash "$K/install_S1114_READER_UNSURE_RENAME.sh" 2>&1); chk "install" "$b" "S1114_READER_UNSURE_RENAME INSTALLED"
echo "$b" | grep -E "^\[|      " | cut -c1-200
c=$(env $E bash "$K/install_S1114_READER_UNSURE_RENAME.sh" 2>&1); chk "again" "$c" "ALREADY INSTALLED"
d=$(env ROOT=$F/root SYSTEMCTL=true bash "$K/undo_s1114.sh" 2>&1); chk "undo" "$d" "UNDONE"
e=$(env $E REHEARSE_RED_AT=4 bash "$K/install_S1114_READER_UNSURE_RENAME.sh" 2>&1); chk "red at 4 put back" "$e" "back at f6a46aec"
f=$(env $E REHEARSE_RED_AT=5 bash "$K/install_S1114_READER_UNSURE_RENAME.sh" 2>&1); chk "red at 5 put back" "$f" "back at 5ece2a07"
g=$(cd "$F/root/finance" && md5sum order_track.py bill_name.py | cut -c1-8 | tr '\n' ' '); chk "files at FROM after the reds" "$g" "f6a46aec 5ece2a07"
echo "REHEARSAL $n/$t"
