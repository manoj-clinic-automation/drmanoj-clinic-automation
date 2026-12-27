#!/bin/bash
# rehearse_s1698.sh -- S1698's installer on a MADE-UP root in the device VM (never the server): dry, install, again, undo, undo again, forced red, kill, drift, a missing cron line.
# Usage: rehearse_s1698.sh <kit dir> <bundle root (holds finance/)> <crontab.txt of the bundle> <scratch>
set -u
K="$1"; B="$2"; CT="$3"; S="$4"; R="$S/rr"
mk() { rm -rf "$R"; mkdir -p "$R/finance" "$R/deploy"; for f in month_read.py doctor_probe.py freshness_legs.json; do \cp -p "$B/finance/$f" "$R/finance/"; done; \cp "$CT" "$R/cron.txt"; }
run() { env ROOT="$R" SPY="$(command -v python3)" LOCK="$R/deploy/.lock" BAKDIR="$R/deploy" TMPROOT="$S" CRON_FILE="$R/cron.txt" "$@" bash "$K/install_S1698_MONTH_NK_MAILS_OFF.sh" ${ARG:-} 2>&1 | tail -1 | cut -c1-170; }
st() { printf "mr %s dp %s lg %s cron %s lock %s" "$(md5sum "$R/finance/month_read.py" | cut -c1-8)" "$(md5sum "$R/finance/doctor_probe.py" | cut -c1-8)" "$(md5sum "$R/finance/freshness_legs.json" | cut -c1-8)" "$(grep -cE 'att_mailer.py (morning|evening)|daily_digest.py --' "$R/cron.txt")/$(wc -l < "$R/cron.txt")" "$( [ -d "$R/deploy/.lock" ] && echo HELD || echo free)"; }
mk; echo "0 ground   : $(st)"
echo "1 dry      : $(run DRY=1) -> $(st)"
echo "2 install  : $(run) -> $(st)"
echo "3 again    : $(run) -> $(st)"
echo "4 undo     : $(ARG=--undo run) -> $(st)"
echo "5 undo2    : $(ARG=--undo run) -> $(st)"
mk; echo "6 red at 4 : $(run FORCE_RED_AT=4) -> $(st)"
mk; echo "7 kill at 4: $(run FORCE_KILL_AT=4) -> $(st)"
mk; echo "x" >> "$R/finance/doctor_probe.py"; echo "8 drifted  : $(run) -> $(st)"
mk; grep -v "att_mailer.py morning" "$R/cron.txt" > "$R/c2" && mv "$R/c2" "$R/cron.txt"; echo "9 cron 3/4 : $(run) -> $(st)"
rm -rf "$R"
