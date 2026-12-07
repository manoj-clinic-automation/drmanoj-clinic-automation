#!/bin/bash
# rehearse_s1149.sh -- the installer on a MADE-UP root in the device VM (never the server): a fake crontab (a file), the walk and the
# live read stubbed. dry . install . again . undo . install . undo . red at 5 . kill at 4 . without S1145 (must stop) . a stray file.
# Usage: rehearse_s1149.sh <kit dir> <finance dir with S1145's morning_entry.py> <scratch dir>
set -u
K="$1"; B="$2"; R="$3/rehearse_root"; rm -rf "$R"; mkdir -p "$R/finance" "$R/deploy" "$R/bin"
\cp -p "$B"/*.py "$B"/*.html "$B"/*.json "$R/finance/" 2>/dev/null; : > "$R/finance/finance.db"
echo "0 3 * * * true # an old line" > "$R/cron.txt"
cat > "$R/bin/fcron" <<'EOC'
#!/bin/bash
if [ "${1:-}" = "-l" ]; then cat "$FCRON_FILE"; else cat > "$FCRON_FILE"; fi
EOC
chmod +x "$R/bin/fcron"; export FCRON_FILE="$R/cron.txt"
walk_ok() { if [ "$1" = new ]; then echo "RESULT 19/19 pass"; else echo "RESULT 0/18 pass"; fi; }; export -f walk_ok
st_ok() { echo "docterz open"; }; export -f st_ok
E=(ROOT="$R" FD="$R/finance" VPY="$(command -v python3)" LOCK="$R/deploy/.lock" CRONTAB="$R/bin/fcron" WALK_CMD=walk_ok STATUS_CMD=st_ok
   LIVE_DB="$R/finance/finance.db" TMPROOT="$3" TZ_CHECK=+0530 LOGDIR="$R")
run() { env "${E[@]}" "$@" bash "$K/install_S1149_MORNING_ALERTS.sh" ${ARG:-} 2>&1 | tail -1 | cut -c1-110; }
st() { echo "mp:$( [ -f "$R/finance/morning_push.py" ] && md5sum "$R/finance/morning_push.py" | cut -c1-8 || echo absent) cron:$(grep -c S1149 "$R/cron.txt") lines:$(wc -l < "$R/cron.txt")"; }
clr() { rm -f "$R/finance/.morning_push.py.off_S1149"; }
echo "0 ground    : $(st)"
echo "1 dry       : $(run DRY=1) -> $(st)"
echo "2 install   : $(run) -> $(st)"
echo "3 again     : $(run) -> $(st)"
echo "4 undo      : $(ARG=--undo run) -> $(st)"; clr
echo "5 install2  : $(run) -> $(st)"
echo "6 undo2     : $(ARG=--undo run) -> $(st)"; clr
echo "7 red at 5  : $(run FORCE_RED_AT=5) -> $(st)"; clr
echo "8 kill at 4 : $(run FORCE_KILL_AT=4) -> $(st)"; clr
mv "$R/finance/morning_entry.py" "$R/me.keep"
echo "9 no S1145  : $(run) -> $(st)"; mv "$R/me.keep" "$R/finance/morning_entry.py"
echo "# stray" > "$R/finance/morning_push.py"
echo "10 stray    : $(run) -> $(st)"; rm -f "$R/finance/morning_push.py"
echo "11 not IST  : $(run TZ_CHECK=+0000) -> $(st)"
echo "12 install3 : $(run) -> $(st)"
cp "$R/cron.txt" "$R/cron.keep"; printf '#!/bin/bash\nexit 1\n' > "$R/bin/fcron"
echo "13 bad read : $(ARG=--undo run) -> cron file lines kept: $(wc -l < "$R/cron.keep")"
rm -rf "$R"
