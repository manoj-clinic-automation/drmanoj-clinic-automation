#!/bin/bash
# rehearse_s1111.sh -- the installer on a MADE-UP root in the device VM (never the server), the walk stubbed (WALK_CMD): a dry run, an
# install, again, an undo, an install, a forced red at [5/6], a kill at [4/6], a drifted FROM (must stop), a log without the mount line
# (must put back). One line per run.  Usage: rehearse_s1111.sh <kit dir> <bundle root (with finance/)> <scratch dir>
set -u
K="$1"; B="$2"; R="$3/rehearse_root"; rm -rf "$R"; mkdir -p "$R/finance" "$R/deploy"
\cp -p "$B"/finance/*.py "$B"/finance/*.html "$B"/finance/*.json "$R/finance/" 2>/dev/null; : > "$R/finance/finance.db"
ok200() { echo 200; }; export -f ok200
walk_ok() { if [ "$1" = new ]; then echo "RESULT S1111 20/20"; else echo "RESULT S1111 1/20"; fi; }; export -f walk_ok
E=(ROOT="$R" FD="$R/finance" APY="$(command -v python3)" LOCK="$R/deploy/.lock" SYSTEMCTL=true WALK_CMD=walk_ok
   HEALTH_CMD=ok200 DOOR_CMD=ok200 NAP=0 LIVE_DB="$R/finance/finance.db" TMPDIR="$3" TMPROOT="$3")
run() { env "${E[@]}" LOG_CMD="${LOGC:-echo xray_film mounted S1111}" "$@" bash "$K/install_S1111_FILM_DAY_TABLE.sh" ${ARG:-} 2>&1 | tail -1; }
m8() { local o=""; for f in xray_film.py xray_place.py clinic_lists.py xray_noslip.py; do o="$o$(md5sum "$R/finance/$f" | cut -c1-8)/"; done; echo "$o"; }
echo "0 ground   : $(m8)"
echo "1 dry      : $(run DRY=1) -> $(m8)"
echo "2 install  : $(run) -> $(m8)"
echo "3 again    : $(run) -> $(m8)"
echo "4 undo     : $(ARG=--undo run) -> $(m8)"
echo "5 install2 : $(run) -> $(m8)"
echo "6 undo2    : $(ARG=--undo run) -> $(m8)"
echo "7 red at 5 : $(run FORCE_RED_AT=5) -> $(m8)"
echo "8 kill at 4: $(run FORCE_KILL_AT=4) -> $(m8)"
echo "9 no mount : $(LOGC=true run) -> $(m8)"
echo "x" >> "$R/finance/xray_place.py"
echo "10 drifted : $(run) -> $(m8)"
rm -rf "$R"
