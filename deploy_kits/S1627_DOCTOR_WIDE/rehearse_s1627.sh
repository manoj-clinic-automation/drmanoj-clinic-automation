#!/bin/bash
# rehearse_s1627.sh -- S1627's installer on a MADE-UP root (never the server): the walk stubbed (WALK_CMD), a stand-in crontab (a file holding a
# copy of the live crontab's shape), health and log stubbed. Cases: dry, install, again, undo, undo again, install, undo, forced red at [4/6]
# and [5/6], a kill at [4/6] and at [5/6], a traceback in the log, no 'mounted' line, a door 404, a walk not green, a control that does not
# go red, a drifted FROM, a clock not IST, a crontab already marked by someone else, the crontab changed while the kit ran, an undo that keeps
# a line another kit added after the install.
# Usage: rehearse_s1624.sh <kit dir> <folder holding doctor_core.py at the FROM> <a crontab file> <scratch>
set -u
K="$1"; F="$2"; CT="$3"; R="$4/rehearse_root"; rm -rf "$R"; mkdir -p "$R/finance" "$R/wa/venv/bin" "$R/deploy" "$R/bin"
\cp -p "$F/doctor_core.py" "$F/job_marks.py" "$F/pulse_mark.sh" "$R/finance/"; chmod 755 "$R/finance/pulse_mark.sh"; echo "# stand-in" > "$R/finance/page_crawl.py"; echo "x" > "$R/staff_ledger.py"
python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); c.execute('create table t(a)'); c.commit()" "$R/finance/finance.db"
cat > "$R/wa/venv/bin/python3" <<PY
#!/bin/bash
if [ "\${1:-}" = "-c" ] && [ "\${2:-}" = "import flask" ]; then exit 0; fi
exec $(command -v python3) "\$@"
PY
chmod +x "$R/wa/venv/bin/python3"
\cp "$CT" "$R/cron.txt"; \cp "$CT" "$R/cron0.txt"
cat > "$R/bin/crontab" <<CR
#!/bin/bash
if [ "\$1" = "-l" ]; then
  n=\$(cat "$R/reads" 2>/dev/null || echo 0); echo \$((n+1)) > "$R/reads"
  if [ -n "\${CHANGE_AT_READ:-}" ] && [ "\$((n+1))" = "\$CHANGE_AT_READ" ]; then echo "1 1 * * * echo another kit # LATE" >> "$R/cron.txt"; fi
  cat "$R/cron.txt"
else cat "\$1" > "$R/cron.txt"; fi
CR
chmod +x "$R/bin/crontab"
ok200() { case "$2" in /finance/console/api/doctor/rows) echo 403;; *) echo 200;; esac; }; export -f ok200
c404() { case "$2" in /finance/packs/errors) echo 404;; *) echo 200;; esac; }; export -f c404
walk_ok() { if [ "$2" = new ]; then echo "RESULT S1627 43/43"; else echo "RESULT S1627 0/1"; fi; }; export -f walk_ok
walk_bad() { echo "RESULT S1627 42/43"; }; export -f walk_bad
walk_noctl() { echo "RESULT S1627 43/43"; }; export -f walk_noctl
E=(ROOT="$R" FD="$R/finance" SPY="$R/wa/venv/bin/python3" LOCK="$R/deploy/.lock" SYSTEMCTL=true CRONTAB="$R/bin/crontab" HEALTH_CMD=ok200 NAP=0
   TMPDIR="$4" TMPROOT="$4" PULSE_CRONTAB="$R/bin/crontab -l")
run() { rm -f "$R/reads"; env "${E[@]}" WALK_CMD="${WALKC:-walk_ok}" LOG_CMD="${LOGC:-echo doctor_core mounted S1621}" "$@" bash "$K/install_S1627_DOCTOR_WIDE.sh" ${ARG:-} 2>&1 | grep -v '^     ' | tail -1 | cut -c1-170; }
s8() { [ -f "$1" ] && md5sum "$1" | cut -c1-8 || echo none; }
st() { printf "core %s probe %s lines %s marks %s" "$(s8 "$R/finance/doctor_core.py")" "$(s8 "$R/finance/doctor_probe.py")" "$(grep -c '# S1627_DOCTOR_WIDE' "$R/cron.txt")" "$(grep -c 'pulse_mark.sh' "$R/cron.txt")"; }
echo "00 ground       : $(st)"
echo "01 dry          : $(run DRY=1) -> $(st)"
echo "02 install      : $(run) -> $(st)"
echo "03 again        : $(run) -> $(st)"
echo "04 undo         : $(ARG=--undo run) -> $(st)"
echo "05 undo again   : $(ARG=--undo run) -> $(st)"
echo "06 install2     : $(run) -> $(st)"
echo "1 2 * * * echo added after # AFTER" >> "$R/cron.txt"
echo "07 undo2 (+line): $(ARG=--undo run) -> $(st) . the added line kept: $(grep -c '# AFTER' "$R/cron.txt")"
sed -i '/# AFTER/d' "$R/cron.txt"
echo "08 red at 4     : $(run FORCE_RED_AT=4) -> $(st)"
echo "09 red at 5     : $(run FORCE_RED_AT=5) -> $(st)"
echo "10 kill at 4    : $(run FORCE_KILL_AT=4) -> $(st)"
echo "11 kill at 5    : $(run FORCE_KILL_AT=5) -> $(st)"
echo "12 traceback    : $(LOGC='printf doctor_core\x20mounted\x20S1621\nTraceback\x20x' run) -> $(st)"
echo "13 no mounted   : $(LOGC='echo nothing' run) -> $(st)"
echo "14 door 404     : $(run HEALTH_CMD=c404) -> $(st)"
echo "15 walk red     : $(WALKC=walk_bad run) -> $(st)"
echo "16 no control   : $(WALKC=walk_noctl run) -> $(st)"
\cp "$R/cron.txt" "$R/keep.txt"; sed -i 's# ; /root/finance/pulse_mark.sh [A-Za-z0-9._-]* \$?##' "$R/cron.txt"
echo "17 no S1624    : $(run) -> $(st)"
\cp "$R/keep.txt" "$R/cron.txt"; echo "1 3 * * * echo x # S1627_DOCTOR_WIDE" >> "$R/cron.txt"
echo "18 foreign tag  : $(run) -> $(st)"
\cp "$R/keep.txt" "$R/cron.txt"
echo "19 cron changed : $(run CHANGE_AT_READ=2) -> $(st)"
sed -i '/# LATE/d' "$R/cron.txt"
echo "# drift" >> "$R/finance/doctor_core.py"
echo "20 drifted      : $(run) -> $(st)"
rm -rf "$R"
