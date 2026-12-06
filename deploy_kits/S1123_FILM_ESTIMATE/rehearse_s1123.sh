#!/bin/bash
# rehearse_s1123.sh -- the installer on a MADE-UP root in the device VM (never the server), the walk stubbed (WALK_CMD): a dry run, an
# install, again, an undo, an install, an undo, a forced red at [5/6], a kill at [4/6], a log with an xray_place traceback (must put
# back), no S1111 mount line (must put back), a drifted FROM (must stop). One line per run.  Usage: rehearse_s1123.sh <kit dir> <bundle root (with finance/)> <scratch dir>
set -u
K="$1"; B="$2"; R="$3/rehearse_root"; rm -rf "$R"; mkdir -p "$R/finance" "$R/deploy"
\cp -p "$B"/finance/*.py "$B"/finance/*.html "$B"/finance/*.json "$R/finance/" 2>/dev/null; : > "$R/finance/finance.db"
ok200() { echo 200; }; export -f ok200
walk_ok() { if [ "$1" = new ]; then echo "RESULT S1123 19/19"; else echo "RESULT S1123 6/19"; fi; }; export -f walk_ok
E=(ROOT="$R" FD="$R/finance" APY="$(command -v python3)" LOCK="$R/deploy/.lock" SYSTEMCTL=true WALK_CMD=walk_ok
   HEALTH_CMD=ok200 DOOR_CMD=ok200 NAP=0 LIVE_DB="$R/finance/finance.db" TMPDIR="$3" TMPROOT="$3")
run() { env "${E[@]}" LOG_CMD="${LOGC:-echo xray_film mounted S1111}" "$@" bash "$K/install_S1123_FILM_ESTIMATE.sh" ${ARG:-} 2>&1 | tail -1; }
m8() { echo "$(md5sum "$R/finance/xray_film.py" | cut -c1-8)/$(md5sum "$R/finance/xray_place.py" | cut -c1-8)"; }
echo "0 ground   : $(m8)"
echo "1 dry      : $(run DRY=1) -> $(m8)"
echo "2 install  : $(run) -> $(m8)"
echo "3 again    : $(run) -> $(m8)"
echo "4 undo     : $(ARG=--undo run) -> $(m8)"
echo "5 install2 : $(run) -> $(m8)"
echo "6 undo2    : $(ARG=--undo run) -> $(m8)"
echo "7 red at 5 : $(run FORCE_RED_AT=5) -> $(m8)"
echo "8 kill at 4: $(run FORCE_KILL_AT=4) -> $(m8)"
echo "9 bad log  : $(LOGC='echo File "/root/finance/xray_film.py", line 2461' run) -> $(m8)"
echo "9b no mount : $(LOGC=true run) -> $(m8)"
echo "x" >> "$R/finance/xray_film.py"
echo "10 drifted : $(run) -> $(m8)"
rm -rf "$R"
