#!/bin/bash
# rehearse_s1606.sh -- S1606's installer on a MADE-UP root in the device VM (never the server): the walks stubbed (WALK_CMD), a stand-in
# crontab (a file), health and log stubbed: dry, install, again, undo, install, undo, forced red at [4/6] and [5/6], a kill at [4/6], a traceback
# in the log, no 'mounted' line, a drifted FROM, a crontab already carrying the tag.
# Usage: rehearse_s1606.sh <kit dir> <aaj_kaam.py at the FROM> <scratch>
set -u
K="$1"; R="$3/rehearse_root"; rm -rf "$R"; mkdir -p "$R/finance" "$R/wa/venv/bin" "$R/deploy" "$R/bin"; \cp -p "$2" "$R/finance/aaj_kaam.py"
python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); c.execute('create table t(a)'); c.commit()" "$R/finance/finance.db"
ln -s "$(command -v python3)" "$R/wa/venv/bin/python3"
printf '0 1 * * * echo one # ONE\n5 2 * * * echo two # TWO\n' > "$R/cron.txt"
cat > "$R/bin/crontab" <<CR
#!/bin/bash
if [ "\$1" = "-l" ]; then cat "$R/cron.txt"; else cat > "$R/cron.txt"; fi
CR
chmod +x "$R/bin/crontab"
ok200() { echo 200; }; export -f ok200
walk_ok() { if [ "$2" = new ]; then echo "RESULT S1606 35/35"; else echo "RESULT S1606 0/1"; fi; }; export -f walk_ok
E=(ROOT="$R" FD="$R/finance" SPY="$R/wa/venv/bin/python3" LOCK="$R/deploy/.lock" SYSTEMCTL=true CRONTAB="$R/bin/crontab" WALK_CMD=walk_ok HEALTH_CMD=ok200 NAP=0 TMPDIR="$3" TMPROOT="$3")
run() { env "${E[@]}" LOG_CMD="${LOGC:-echo gst_draft mounted S1606}" "$@" bash "$K/install_S1606_GST_DRAFT_GUIDE.sh" ${ARG:-} 2>&1 | tail -1; }
st() { printf "aaj %s gst %s cron %s lines %s" "$(md5sum "$R/finance/aaj_kaam.py" | cut -c1-8)" "$( [ -f "$R/finance/gst_draft.py" ] && md5sum "$R/finance/gst_draft.py" | cut -c1-8 || echo none)" "$(grep -c S1606_GST_TELL "$R/cron.txt")" "$(wc -l < "$R/cron.txt")"; }
echo "0 ground   : $(st)"
echo "1 dry      : $(run DRY=1) -> $(st)"
echo "2 install  : $(run) -> $(st)"
echo "3 again    : $(run) -> $(st)"
echo "4 undo     : $(ARG=--undo run) -> $(st)"
echo "5 install2 : $(run) -> $(st)"
echo "6 undo2    : $(ARG=--undo run) -> $(st)"
echo "7 red at 4 : $(run FORCE_RED_AT=4) -> $(st)"
echo "8 red at 5 : $(run FORCE_RED_AT=5) -> $(st)"
echo "9 kill at 4: $(run FORCE_KILL_AT=4) -> $(st)"
echo "10 bad log : $(LOGC='printf gst_draft\ mounted\ S1606\nTraceback\n' run) -> $(st)"
echo "11 no mount: $(LOGC='echo nothing' run) -> $(st)"
echo "x # S1606_GST_TELL" >> "$R/cron.txt"; echo "12 tag there: $(run) -> $(st)"; sed -i '/S1606_GST_TELL/d' "$R/cron.txt"
echo "x" >> "$R/finance/aaj_kaam.py"; echo "13 drifted : $(run) -> $(st)"
rm -rf "$R"
