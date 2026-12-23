#!/bin/bash
# =============================================================================
#  install_S1574_LABMATE_READ_NOW.sh . NK Pathology, session 761, 23-Dec-2026 -- his 21:07: "a button on this page to refresh list from server".
#  /root/finance/lab_labmate.py a6038f08 -> TO: 'Read Labmate again' on /finance/lab/tools/labmate (his and Dr Bhawna's logins) starts
#  NEW /root/labdata/lab_masters_now.py: lab_masters.load() (S1201, 45ecf86c, not changed) from the newest lab PC copy that HOLDS lab.mdb.
#  NK's cron line '# S1201_LAB_MASTERS' runs the new reader every 2 hours (was lab_masters.py load every 6 hours, which took a change file when one was newest).
#  Proof: walk_s1574 through mut_s1574 (control = the old files, red; 10 mutants red); after placing, one real read of the newest copy.
# =============================================================================
set -u
KIT="S1574_LABMATE_READ_NOW"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; RPY="${RPY:-$LAB/rvenv/bin/python3}"; CRONTAB="${CRONTAB:-crontab}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
FROM="a6038f08"; MFROM="45ecf86c"; FRAME="${FRAME:-/root/portal/home_frame.py}"; PORTAL="${PORTAL:-/root/portal/portal.py}"
OLDCRON="25 */6 * * * cd $LAB && $RPY -B $LAB/lab_masters.py load >> $LAB/masters/load.log 2>&1 # S1201_LAB_MASTERS"
NEWCRON="25 */2 * * * cd $LAB && $RPY -B $LAB/lab_masters_now.py >> $LAB/masters/load.log 2>&1 # S1201_LAB_MASTERS S1574"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1574_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
flogcat() { if [ -n "${LOGCAT_CMD:-}" ]; then $LOGCAT_CMD "$@"; else journalctl -u "$SVC" -o cat --no-pager "$@" 2>/dev/null; fi; }
loglook() { flogcat "$@" | "$FPY" -B "$KDIR/log_look.py"; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN"/.lab_labmate.py.s1574 "$LAB"/.lab_masters_now.py.s1574; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" LAB="$LAB" CRONTAB="$CRONTAB" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1574.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for x in lab_labmate.py lab_masters_now.py; do [ "$(m5 "$KDIR/to/$x")" = "$(to_of $x)" ] || { say "!! [1/5] the kit's $x is not at its TO pin - nothing installed"; exit 1; }; done
[ "$(m5 "$FIN/lab_labmate.py")" = "$(to_of lab_labmate.py)" ] && [ "$(m5 "$LAB/lab_masters_now.py")" = "$(to_of lab_masters_now.py)" ] && "$CRONTAB" -l 2>/dev/null | grep -qF "$NEWCRON" && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"; fi
[ "$(m5 "$FIN/lab_labmate.py" | cut -c1-8)" = "$FROM" ] || stop "!! [2/5] $FIN/lab_labmate.py is $(m5 "$FIN/lab_labmate.py" | cut -c1-8), not $FROM (S1573) - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/lab_labmate.py")" = "$(m5 "$FIN/lab_labmate.py")" ] || stop "!! [2/5] the kit's was/lab_labmate.py is not the live file - nothing installed"
[ "$(m5 "$LAB/lab_masters.py" | cut -c1-8)" = "$MFROM" ] || stop "!! [2/5] $LAB/lab_masters.py is not at $MFROM - STOP, nothing installed. Tell Claude."
[ -e "$LAB/lab_masters_now.py" ] && stop "!! [2/5] $LAB/lab_masters_now.py is already there (not this kit's) - nothing installed. Tell Claude."
[ "$("$CRONTAB" -l 2>/dev/null | grep -c '# S1201_LAB_MASTERS')" = 1 ] && "$CRONTAB" -l 2>/dev/null | grep -qxF "$OLDCRON" || stop "!! [2/5] the crontab's '# S1201_LAB_MASTERS' line is not the one S1201 wrote - nothing installed. Tell Claude."
for x in "$FRAME" "$PORTAL" "$RPY" "$LAB/lab_reader.py" "$LAB/lab.db" "$FIN/finance.db"; do [ -e "$x" ] || stop "!! [2/5] $x is not there - nothing installed"; done
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" "$SCR/new" "$SCR/was" && \cp -p "$FIN"/lab_*.py "$FIN/staff_home.py" "$FIN/home_foot.py" "$FIN/bhawna_home.py" "$FIN/reception_home.py" "$FIN/shavez_home.py" "$LAB/lab_reader.py" "$LAB/lab_masters.py" "$SCR/live/" \
  && \cp -p "$KDIR"/to/*.py "$SCR/new/" && \cp -p "$FIN/lab_labmate.py" "$SCR/was/" || stop "!! [2/5] could not lay out the walk folders"
for f in to/lab_labmate.py to/lab_masters_now.py walk_s1574.py mut_s1574.py log_look.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
PYTHONPYCACHEPREFIX="$SCR/pyc" "$RPY" -W ignore -m py_compile "$KDIR/to/lab_masters_now.py" || stop "!! [2/5] lab_masters_now.py does not compile in the lab's own python - nothing installed"
say "[2/5] lab_labmate.py at $FROM, lab_masters.py at $MFROM, the cron line as S1201 wrote it; finance $f0; the kit compiles"
for _try in 1 2 3; do
  W1=$( (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$FPY" -W ignore -B "$KDIR/mut_s1574.py" "$SCR/new" "$SCR/was" "$SCR/live" "$FRAME" "$PORTAL" 2>&1) )
  R1=$(echo "$W1" | grep "^WALK" | tail -1); C1=$(echo "$W1" | grep "^CONTROL" | tail -1); M1=$(echo "$W1" | grep "^MUTANTS" | tail -1); GOOD=0
  case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge 20 ] && [ "$C1" = "CONTROL red" ] && [ "$M1" = "MUTANTS 10/10 red" ] && GOOD=1;; esac
  [ "$GOOD" = 1 ] && break; sleep "${NAP:-5}"; done
[ "$GOOD" = 1 ] || { echo "$W1" | grep -E "^RED|mutant|WALK|CONTROL|MUTANTS" | head -14 | cut -c1-260; stop "!! [3/5] the walk: $R1 / $C1 / $M1 - nothing installed"; }
say "[3/5] the button and the reader on made-up data: $R1 (S1573's and S1478's checks kept); control (the old files) red; $M1"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$FIN/lab_labmate.py" "$FIN/lab_labmate.py.bak_S1574_$FROM" && chmod 600 "$FIN/lab_labmate.py.bak_S1574_$FROM" || restore "the backup of lab_labmate.py"
"$CRONTAB" -l > "$LAB/crontab.bak_S1574" 2>/dev/null && chmod 600 "$LAB/crontab.bak_S1574" || restore "the backup of the crontab"
ref="$FIN/lab_labmate.py"; tmp="$FIN/.lab_labmate.py.s1574"
{ cat "$KDIR/to/lab_labmate.py" > "$tmp" && chmod --reference="$ref" "$tmp" && chown --reference="$ref" "$tmp" && mv -f "$tmp" "$ref"; } || restore "placing lab_labmate.py"
tmp="$LAB/.lab_masters_now.py.s1574"
{ cat "$KDIR/to/lab_masters_now.py" > "$tmp" && chmod --reference="$LAB/lab_masters.py" "$tmp" && chown --reference="$LAB/lab_masters.py" "$tmp" && mv -f "$tmp" "$LAB/lab_masters_now.py"; } || restore "placing lab_masters_now.py"
for x in "$FIN/lab_labmate.py lab_labmate.py" "$LAB/lab_masters_now.py lab_masters_now.py"; do set -- $x; [ "$(m5 "$1")" = "$(to_of $2)" ] || restore "the read back of $2"; done
"$CRONTAB" -l > "$SCR/ct.now" 2>/dev/null || restore "reading the crontab"
NCT=$(grep -v '# S1201_LAB_MASTERS' "$SCR/ct.now" | grep -c .)
{ grep -v '# S1201_LAB_MASTERS' "$SCR/ct.now"; echo "$NEWCRON"; } > "$SCR/ct.new" && "$CRONTAB" "$SCR/ct.new" || restore "writing the crontab"
[ "$("$CRONTAB" -l 2>/dev/null | grep -v '# S1201_LAB_MASTERS' | grep -c .)" = "$NCT" ] && "$CRONTAB" -l 2>/dev/null | grep -qxF "$NEWCRON" || restore "the crontab read back"
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
DD=""
for d in /finance/lab/tools/labmate /finance/lab/tools/labmate/read /finance/lab/tools/labmate.xlsx /finance/lab/tools /finance/lab/tests; do
  x=$(door $d); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller (closed wanted)";; esac; done
sleep "${NAP:-6}"
bad=$(flog | grep -iE "is not mounted|are not mounted|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
LL=$(loglook --since "@$T0"); ll=$?; LOGSAID="the log clean"
if [ "$ll" = 2 ]; then T1=$(( $(date +%s) + 5 )); sleep "${NAP:-25}"; loglook --since "@$T1" >/dev/null; [ $? = 0 ] || ll=1; fi
[ "$ll" = 1 ] && { echo "$LL" | sed 's/^/      /'; restore "an error in the lab's own pages after the restart (above)"; }
[ "$LL" = "LOG no error" ] || { echo "$LL" | sed 's/^/      /'; LOGSAID="the lab's pages clean in the log"; }
say "[4/5] lab_labmate.py (backup .bak_S1574_$FROM) and lab_masters_now.py placed, read back; the cron line every 2 hours; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); closed to an unsigned caller ($DD); $LOGSAID"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
RL=$(cd "$LAB" && LAB_HOME="$LAB" timeout 600 "$RPY" -B "$LAB/lab_masters_now.py" --by install 2>&1 | tail -1)
say "      one real read now: $(echo "$RL" | cut -c1-90)"
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The page: https://followup.dr-manoj.in/finance/lab/tools/labmate . Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1574.sh"
