#!/bin/bash
# rehearse_s1575.sh -- S1575's installer on a MADE-UP root in the device VM (never the server), the walks stubbed (WALK_CMD): dry, install, again,
# undo, install, undo, a forced red at [4/5] and at [5/5], a kill at [4/5], a traceback in the log, no 'mounted' line, a drifted FROM.
# Usage: rehearse_s1575.sh <kit dir> <finance dir at the FROMs> <portal dir at the FROM> <scratch>
set -u
K="$1"; F="$2"; P="$3"; R="$4/rehearse_root"; rm -rf "$R"; mkdir -p "$R/finance" "$R/portal" "$R/wa/venv/bin" "$R/deploy"
\cp -p "$F"/aaj_kaam.py "$R/finance/"; \cp -p "$P"/portal.py "$P"/tile_grants.json "$R/portal/"; : > "$R/finance/finance.db"
ln -s "$(command -v python3)" "$R/wa/venv/bin/python3"
ok200() { echo 200; }; export -f ok200
walk_ok() { if [ "$2" = new ]; then echo "RESULT S1575 40/40"; else echo "RESULT S1575 0/40"; fi; }; export -f walk_ok
E=(ROOT="$R" FD="$R/finance" PD="$R/portal" WD="$R/wa" SPY="$R/wa/venv/bin/python3" LOCK="$R/deploy/.lock" SYSTEMCTL=true WALK_CMD=walk_ok
   HEALTH_CMD=ok200 NAP=0 TMPDIR="$4" TMPROOT="$4")
run() { env "${E[@]}" LOG_CMD="${LOGC:-echo ot_library mounted S1575}" "$@" bash "$K/install_S1575_OT_LIBRARY.sh" ${ARG:-} 2>&1 | tail -1; }
m8() { for f in finance/ot_library.py finance/ot_library_seed.py finance/aaj_kaam.py portal/portal.py; do [ -f "$R/$f" ] && printf '%s ' "$(md5sum "$R/$f" | cut -c1-8)" || printf 'ABSENT '; done; }
echo "0 ground   : $(m8)"
echo "1 dry      : $(run DRY=1) -> $(m8)"
echo "2 install  : $(run) -> $(m8)"
echo "3 again    : $(run) -> $(m8)"
echo "4 undo     : $(ARG=--undo run) -> $(m8)"
echo "5 install2 : $(run) -> $(m8)"
echo "6 undo2    : $(ARG=--undo run) -> $(m8)"
echo "7 red at 4 : $(run FORCE_RED_AT=4) -> $(m8)"
echo "8 red at 5 : $(run FORCE_RED_AT=5) -> $(m8)"
echo "9 kill at 4: $(run FORCE_KILL_AT=4) -> $(m8)"
echo "10 bad log : $(LOGC='echo ot_library mounted S1575; echo Traceback (most recent call last)' run) -> $(m8)"
echo "11 no mount: $(LOGC='echo nothing' run) -> $(m8)"
echo "x" >> "$R/portal/portal.py"
echo "12 drifted : $(run) -> $(m8)"
rm -rf "$R"
