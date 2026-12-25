#!/bin/bash
# rehearse_s1622.sh -- S1622's installer on a MADE-UP root in the device VM (never the server): the walks stubbed (WALK_CMD), a stand-in crontab
# (a file), health and log stubbed: dry, install, again, undo, install, undo, forced red at [4/6] and [5/6], a kill at [4/6], a traceback in the
# log, no 'mounted' line, a drifted FROM, a crontab already carrying the tag, a walk not green, a control that does not go red.
# Usage: rehearse_s1622.sh <kit dir> <folder holding doctor_core.py at the FROM> <scratch>
set -u
K="$1"; F="$2"; R="$3/rehearse_root"; rm -rf "$R"; mkdir -p "$R/finance" "$R/wa/venv/bin" "$R/deploy" "$R/bin"
\cp -p "$F/doctor_core.py" "$R/finance/"
python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); c.execute('create table t(a)'); c.commit()" "$R/finance/finance.db"
cat > "$R/wa/venv/bin/python3" <<PY
#!/bin/bash
if [ "\${1:-}" = "-c" ] && [ "\${2:-}" = "import flask" ]; then exit 0; fi
exec $(command -v python3) "\$@"
PY
chmod +x "$R/wa/venv/bin/python3"
printf '0 1 * * * echo one # ONE\n5 2 * * * echo two # TWO\n' > "$R/cron.txt"
cat > "$R/bin/crontab" <<CR
#!/bin/bash
if [ "\$1" = "-l" ]; then cat "$R/cron.txt"; else cat > "$R/cron.txt"; fi
CR
chmod +x "$R/bin/crontab"
ok200() { echo 200; }; export -f ok200
c404() { case "$2" in /finance/packs/errors) echo 404;; *) echo 200;; esac; }; export -f c404
walk_ok() { if [ "$2" = new ]; then echo "RESULT S1622 31/31"; else echo "RESULT S1622 0/1"; fi; }; export -f walk_ok
walk_bad() { echo "RESULT S1622 30/31"; }; export -f walk_bad
walk_noctl() { echo "RESULT S1622 31/31"; }; export -f walk_noctl
E=(ROOT="$R" FD="$R/finance" WD="$R/wa" SPY="$R/wa/venv/bin/python3" LOCK="$R/deploy/.lock" SYSTEMCTL=true CRONTAB="$R/bin/crontab" HEALTH_CMD=ok200 NAP=0 TMPDIR="$3" TMPROOT="$3")
run() { env "${E[@]}" WALK_CMD="${WALKC:-walk_ok}" LOG_CMD="${LOGC:-echo doctor_core mounted S1621}" "$@" bash "$K/install_S1622_NIGHTLY_CRAWL.sh" ${ARG:-} 2>&1 | grep -v '^     ' | tail -1; }
s8() { [ -f "$1" ] && md5sum "$1" | cut -c1-8 || echo none; }
st() { printf "core %s crawl %s cron %s lines %s" "$(s8 "$R/finance/doctor_core.py")" "$(s8 "$R/finance/page_crawl.py")" "$(grep -c S1622_NIGHTLY_CRAWL "$R/cron.txt")" "$(wc -l < "$R/cron.txt")"; }
echo "00 ground     : $(st)"
echo "01 dry        : $(run DRY=1) -> $(st)"
echo "02 install    : $(run) -> $(st)"
echo "03 again      : $(run) -> $(st)"
echo "04 undo       : $(ARG=--undo run) -> $(st)"
echo "05 undo again : $(ARG=--undo run) -> $(st)"
echo "06 install2   : $(run) -> $(st)"
echo "07 undo2      : $(ARG=--undo run) -> $(st)"
echo "08 red at 4   : $(run FORCE_RED_AT=4) -> $(st)"
echo "09 red at 5   : $(run FORCE_RED_AT=5) -> $(st)"
echo "10 kill at 4  : $(run FORCE_KILL_AT=4) -> $(st)"
echo "11 traceback  : $(LOGC='printf doctor_core\x20mounted\x20S1621\nTraceback\x20x' run) -> $(st)"
echo "12 no mounted : $(LOGC='echo nothing' run) -> $(st)"
echo "13 door 404   : $(run HEALTH_CMD=c404) -> $(st)"
echo "14 walk red   : $(WALKC=walk_bad run) -> $(st)"
echo "15 no control : $(WALKC=walk_noctl run) -> $(st)"
echo "# S1622_NIGHTLY_CRAWL already" >> "$R/cron.txt"
echo "16 tag there  : $(run) -> $(st)"
sed -i '/already/d' "$R/cron.txt"
echo "# drift" >> "$R/finance/doctor_core.py"
echo "17 drifted    : $(run) -> $(st)"
rm -rf "$R"
