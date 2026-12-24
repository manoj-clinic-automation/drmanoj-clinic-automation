#!/bin/bash
# =============================================================================
#  install_S1587_LAB_CODES.sh . NK Pathology, session 761, 24-Dec-2026 -- his 04:33 + 04:37: "structure the database and address the problem there" --
#  "Yes, build it properly".
#  NEW /root/labdata/lab_codes.py: Labmate's codes as tables of lab.db (lm_code, lm_pack, lm_code_use, lm_code_dup, lm_code_meta), rebuilt after every read
#  of Labmate, so they are in the nightly copy of lab.db; the same test under more than one code worked out there (keep / delete / packages to change first).
#  /root/labdata/lab_masters_now.py 1903cf7a -> TO: builds them after each read (the cron line of S1574 and the page's button; a failure never fails the read).
#  /root/finance/lab_labmate.py 04237abb -> TO: the For Labmate page, its message and its Excel carry 'Same test, more than one code'; his login also sees
#  'Our own list' (our packages' tests with no Labmate code, or only a code to delete).
#  Proof: walk_s1587 (S1574's 20 checks kept + 11), control = the old files (red), mut_s1587 19 mutants red; codes_look on a copy of the live lab.db.
# =============================================================================
set -u
KIT="S1587_LAB_CODES"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; RPY="${RPY:-$LAB/rvenv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
FROM="04237abb"; NFROM="1903cf7a"; MFROM="45ecf86c"; FRAME="${FRAME:-/root/portal/home_frame.py}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1587_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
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
on_exit() { rm -f "$FIN"/.lab_labmate.py.s1587 "$LAB"/.lab_masters_now.py.s1587 "$LAB"/.lab_codes.py.s1587; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" LAB="$LAB" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1587.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { # <kit file> <live path> <reference for mode/owner>
  local tmp; tmp="$(dirname "$2")/.$(basename "$2").s1587"
  cat "$1" > "$tmp" && chmod --reference="$3" "$tmp" && chown --reference="$3" "$tmp" && mv -f "$tmp" "$2"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for x in lab_labmate.py lab_masters_now.py lab_codes.py; do [ "$(m5 "$KDIR/to/$x")" = "$(to_of $x)" ] || { say "!! [1/5] the kit's $x is not at its TO pin - nothing installed"; exit 1; }; done
[ "$(m5 "$FIN/lab_labmate.py")" = "$(to_of lab_labmate.py)" ] && [ "$(m5 "$LAB/lab_masters_now.py")" = "$(to_of lab_masters_now.py)" ] && [ "$(m5 "$LAB/lab_codes.py")" = "$(to_of lab_codes.py)" ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"; fi
[ "$(m5 "$FIN/lab_labmate.py" | cut -c1-8)" = "$FROM" ] || stop "!! [2/5] $FIN/lab_labmate.py is $(m5 "$FIN/lab_labmate.py" | cut -c1-8), not $FROM (S1574) - STOP, nothing installed. Tell Claude."
[ "$(m5 "$LAB/lab_masters_now.py" | cut -c1-8)" = "$NFROM" ] || stop "!! [2/5] $LAB/lab_masters_now.py is not at $NFROM (S1574) - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/lab_labmate.py")" = "$(m5 "$FIN/lab_labmate.py")" ] && [ "$(m5 "$KDIR/was/lab_masters_now.py")" = "$(m5 "$LAB/lab_masters_now.py")" ] || stop "!! [2/5] the kit's was/ files are not the live files - nothing installed"
[ "$(m5 "$LAB/lab_masters.py" | cut -c1-8)" = "$MFROM" ] || stop "!! [2/5] $LAB/lab_masters.py is not at $MFROM - STOP, nothing installed. Tell Claude."
[ -e "$LAB/lab_codes.py" ] && stop "!! [2/5] $LAB/lab_codes.py is already there (not this kit's) - nothing installed. Tell Claude."
for x in "$FRAME" "$RPY" "$FIN/lab_door.py" "$LAB/lab_reader.py" "$LAB/lab.db" "$FIN/finance.db"; do [ -e "$x" ] || stop "!! [2/5] $x is not there - nothing installed"; done
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" "$SCR/new" "$SCR/was" && \cp -p "$FIN"/lab_*.py "$FIN/staff_home.py" "$FIN/home_foot.py" "$FIN/bhawna_home.py" "$FIN/reception_home.py" "$FIN/shavez_home.py" "$LAB/lab_reader.py" "$LAB/lab_masters.py" "$SCR/live/" \
  && \cp -p "$KDIR"/to/*.py "$SCR/new/" && \cp -p "$KDIR"/was/*.py "$SCR/was/" || stop "!! [2/5] could not lay out the walk folders"
for f in to/lab_labmate.py to/lab_masters_now.py to/lab_codes.py walk_s1587.py mut_s1587.py codes_look.py log_look.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
for f in to/lab_masters_now.py to/lab_codes.py codes_look.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$RPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile in the lab's own python - nothing installed"; done
say "[2/5] lab_labmate.py at $FROM, lab_masters_now.py at $NFROM, lab_masters.py at $MFROM, no lab_codes.py yet; finance $f0; the kit compiles"
wk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 600 "$FPY" -W ignore -B "$KDIR/$1" "$2" "$SCR/live" "$FRAME" 2>&1); }
for _try in 1 2 3; do
  W1=$(wk walk_s1587.py "$SCR/new"); R1=$(echo "$W1" | grep "^WALK" | tail -1)
  W0=$(wk walk_s1587.py "$SCR/was"); R0=$(echo "$W0" | grep -c "^RED")
  WM=$(wk mut_s1587.py "$SCR/new"); M1=$(echo "$WM" | grep "^MUTANTS" | tail -1); GOOD=0
  case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge 31 ] && [ "$R0" -ge 10 ] && [ "$M1" = "MUTANTS 19/19" ] && GOOD=1;; esac
  [ "$GOOD" = 1 ] && break; sleep "${NAP:-5}"; done
[ "$GOOD" = 1 ] || { echo "$W1" | grep -E "^RED|WALK" | head -8 | cut -c1-260; echo "$WM" | grep -E "ALIVE|MUTANTS" | head -6; stop "!! [3/5] the walk: $R1 / control reds $R0 / $M1 - nothing installed"; }
LK=$( (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 600 "$RPY" -B "$KDIR/codes_look.py" "$LAB/lab.db" "$SCR/new" 2>&1) ); lk=$?
[ "$lk" = 0 ] || { echo "$LK" | tail -4 | cut -c1-260; stop "!! [3/5] the tables on a copy of the live lab.db did not come out right - nothing installed"; }
say "[3/5] made-up data: $R1 (S1574's 20 checks kept); control (the old files) $R0 red; $M1"
say "      on a copy of the live lab.db: $(echo "$LK" | tail -1 | cut -c1-230)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$FIN/lab_labmate.py" "$FIN/lab_labmate.py.bak_S1587_$FROM" && chmod 600 "$FIN/lab_labmate.py.bak_S1587_$FROM" || restore "the backup of lab_labmate.py"
cp -p "$LAB/lab_masters_now.py" "$LAB/lab_masters_now.py.bak_S1587_$NFROM" && chmod 600 "$LAB/lab_masters_now.py.bak_S1587_$NFROM" || restore "the backup of lab_masters_now.py"
place "$KDIR/to/lab_codes.py" "$LAB/lab_codes.py" "$LAB/lab_masters.py" || restore "placing lab_codes.py"
place "$KDIR/to/lab_masters_now.py" "$LAB/lab_masters_now.py" "$LAB/lab_masters.py" || restore "placing lab_masters_now.py"
place "$KDIR/to/lab_labmate.py" "$FIN/lab_labmate.py" "$FIN/lab_door.py" || restore "placing lab_labmate.py"
for x in "$FIN/lab_labmate.py lab_labmate.py" "$LAB/lab_masters_now.py lab_masters_now.py" "$LAB/lab_codes.py lab_codes.py"; do set -- $x; [ "$(m5 "$1")" = "$(to_of $2)" ] || restore "the read back of $2"; done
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
say "[4/5] lab_codes.py (new), lab_masters_now.py (backup .bak_S1587_$NFROM) and lab_labmate.py (backup .bak_S1587_$FROM) placed, read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); closed to an unsigned caller ($DD); $LOGSAID"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
RL=$(cd "$LAB" && LAB_HOME="$LAB" timeout 600 "$RPY" -B "$LAB/lab_masters_now.py" --by install 2>&1 | tail -1)
say "      one real read now: $(echo "$RL" | sed 's/^.*lab_masters_now: //' | cut -c1-200)"
case "$RL" in *"codes NOT made"*|*"NOT loaded"*) RC=$(cd "$LAB" && LAB_HOME="$LAB" timeout 600 "$RPY" -B "$LAB/lab_codes.py" build 2>&1 | tail -1); say "      the tables built by themselves: $(echo "$RC" | cut -c1-200)";; esac
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The page: https://followup.dr-manoj.in/finance/lab/tools/labmate . Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1587.sh"
