#!/bin/bash
# rehearse_s1700.sh -- on a made-up root in the device VM (never the server): dry, install, again, undo, undo again, forced red 4 / 5, kill, drift.
# Usage: rehearse_s1700.sh <kit dir> <home_frame.py at 1b3b2152> <login_walk.py> <scratch>
set -u
K="$1"; FROM="$2"; LW="$3"; S="$4"; R="$S/r1700"
mk() { rm -rf "$R"; mkdir -p "$R/portal" "$R/deploy"; \cp -p "$FROM" "$R/portal/home_frame.py"; \cp -p "$LW" "$R/portal/login_walk.py"; }
printf '#!/bin/bash\necho 200\n' > "$S/hz.sh"; chmod +x "$S/hz.sh"; printf '#!/bin/bash\ntrue\n' > "$S/log.sh"; chmod +x "$S/log.sh"
run() { env ROOT="$R" SPY="$(command -v python3)" LOCK="$R/deploy/.lock" TMPROOT="$S" SYSTEMCTL=true HEALTH_CMD="$S/hz.sh" LOG_CMD="$S/log.sh" NAP=0 "$@" bash "$K/install_S1700_BARS_EVERY_LOGIN.sh" ${ARG:-} 2>&1 | tail -1 | cut -c1-150; }
st() { printf "hf %s lock %s" "$(md5sum "$R/portal/home_frame.py" | cut -c1-8)" "$( [ -d "$R/deploy/.lock" ] && echo HELD || echo free)"; }
mk; echo "0 ground  : $(st)"; echo "1 dry     : $(run DRY=1) -> $(st)"; echo "2 install : $(run) -> $(st)"; echo "3 again   : $(run) -> $(st)"
echo "4 undo    : $(ARG=--undo run) -> $(st)"; echo "5 undo2   : $(ARG=--undo run) -> $(st)"
for at in 4 5; do mk; echo "6 red $at  : $(run FORCE_RED_AT=$at) -> $(st)"; done
mk; echo "7 kill 4  : $(run FORCE_KILL_AT=4) -> $(st)"; mk; echo x >> "$R/portal/home_frame.py"; echo "8 drift   : $(run) -> $(st)"
rm -rf "$R" "$S/hz.sh" "$S/log.sh"
