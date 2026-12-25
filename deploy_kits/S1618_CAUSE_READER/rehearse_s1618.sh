#!/bin/bash
# rehearse_s1618.sh -- S1618's installer on a MADE-UP root in the device VM (never the server): the walks stubbed (WALK_CMD), health stubbed,
# a stand-in systemctl that, like the three apps' first answer, writes 'started' lines only when the placed home_frame.py has refusal();
# the service log stubbed -- for the red case with a REAL traceback printed by Python (F-2430). Cases: dry, install, again, undo, install,
# undo, forced red at [4/6] and [5/6], a kill at [4/6], a real traceback in a service log, no 'started' line, a drifted error_watch.py,
# a drifted home_frame.py, a control red for the wrong reason, undo when not installed.
# Usage: rehearse_s1618.sh <kit dir> <error_watch.py at the FROM> <home_frame.py at the FROM> <scratch>
set -u
K="$1"; S="$4"; R="$S/rehearse_root"; rm -rf "$R"; mkdir -p "$R/finance/logs" "$R/portal" "$R/wa/venv/bin" "$R/deploy" "$R/bin" "$R/logs_none"
\cp -p "$2" "$R/finance/error_watch.py"; \cp -p "$3" "$R/portal/home_frame.py"
ln -s "$(command -v python3)" "$R/wa/venv/bin/python3"
cat > "$R/bin/systemctl" <<SC
#!/bin/bash
[ -n "\${NOSTART:-}" ] && exit 0
grep -q "def refusal" "$R/portal/home_frame.py" || exit 0
case "\$2" in clinic-finance) a=finance;; clinic-portal) a=portal;; staff-register) a=register;; *) exit 0;; esac
echo "started \$(date '+%Y-%m-%d %H:%M:%S') \$a \$\$" >> "$R/finance/logs/refused.log"
SC
chmod +x "$R/bin/systemctl"
REALTB="$(python3 -c 'import json; json.loads("x{")' 2>&1 | tr '\n' ' ')"
ok200() { echo 200; }; export -f ok200
walk_ok() { case "$1" in new) echo "RESULT S1618 27/27";; old) printf 'FAIL B01 x\nFAIL H01 y\nRESULT S1618 4/27\n';; reg) echo "RESULT S1616 12/12";; esac; }; export -f walk_ok
walk_wrong() { case "$1" in new) echo "RESULT S1618 27/27";; old) printf 'FAIL C09 z\nRESULT S1618 26/27\n';; reg) echo "RESULT S1616 12/12";; esac; }; export -f walk_wrong
E=(ROOT="$R" FD="$R/finance" PD="$R/portal" SPY="$R/wa/venv/bin/python3" FPY="$(command -v python3)" LOCK="$R/deploy/.lock" SYSTEMCTL="$R/bin/systemctl"
   HEALTH_CMD=ok200 NAP=0 TMPDIR="$S" TMPROOT="$S" ERROR_WATCH_GLOBS="$R/logs_none/*" ERROR_WATCH_JOURNAL_CMD=true)
run() { env "${E[@]}" WALK_CMD="${WALKC:-walk_ok}" LOG_CMD="${LOGC:-echo all quiet}" "$@" bash "$K/install_S1618_CAUSE_READER.sh" ${ARG:-} 2>&1 | grep -v '^ ' | tail -1; }
st() { printf "watch %s frame %s baks %s started %s" "$(md5sum "$R/finance/error_watch.py" | cut -c1-8)" "$(md5sum "$R/portal/home_frame.py" | cut -c1-8)" \
  "$(ls "$R/finance" "$R/portal" | grep -c bak_S1618)" "$(grep -c '^started' "$R/finance/logs/refused.log" 2>/dev/null || echo 0)"; }
echo "0 ground     : $(st)"
echo "1 dry        : $(run DRY=1) -> $(st)"
echo "2 install    : $(run) -> $(st)"
echo "3 again      : $(run) -> $(st)"
echo "4 undo       : $(ARG=--undo run) -> $(st)"
echo "5 install2   : $(run) -> $(st)"
echo "6 undo2      : $(ARG=--undo run) -> $(st)"
echo "7 red at 4   : $(run FORCE_RED_AT=4) -> $(st)"
echo "8 red at 5   : $(run FORCE_RED_AT=5) -> $(st)"
echo "9 kill at 4  : $(run FORCE_KILL_AT=4) -> $(st)"
echo "10 real tb   : $(LOGC="echo $REALTB" run) -> $(st)"
echo "11 no start  : $(run NOSTART=1) -> $(st)"
echo "12 ctl wrong : $(WALKC=walk_wrong run) -> $(st)"
echo "13 undo none : $(ARG=--undo run) -> $(st)"
\cp -p "$R/finance/error_watch.py" "$S/ew.keep"; echo "#x" >> "$R/finance/error_watch.py"; echo "14 drift ew  : $(run) -> $(st)"; \cp -p "$S/ew.keep" "$R/finance/error_watch.py"
\cp -p "$R/portal/home_frame.py" "$S/hf.keep"; echo "#x" >> "$R/portal/home_frame.py"; echo "15 drift hf  : $(run) -> $(st)"; \cp -p "$S/hf.keep" "$R/portal/home_frame.py"
echo "16 install3  : $(run) -> $(st)"
echo "   the first run's state: $(python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print(sorted(d)[:9], d["report"].get("refusal_since"))' "$R/finance/logs/error_watch.json" 2>&1 | cut -c1-200)"
rm -rf "$R" "$S/ew.keep" "$S/hf.keep"
