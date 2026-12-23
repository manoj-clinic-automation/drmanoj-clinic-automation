#!/bin/bash
# =============================================================================
#  install_S1573_LABMATE_NEW_PACKAGE.sh . NK Pathology, session 761, 23-Dec-2026 -- his 21:00 "ADD IT": PP3 is no package in Labmate.
#  /root/finance/lab_labmate.py 82d83497 -> TO: the For Labmate page (/finance/lab/tools/labmate) also asks support to MAKE a package Labmate does not carry
#  (setting lab.labmate.newpack, PP3 to begin with): in MKA PROFILES (G00S06), its rate and every test by code; in the message, the Excel and on the page.
#  No table, cron line or grant; the setting is read with PP3 as its default (nothing written). Proof: walk_s1573 through mut_s1573 (S1478's own checks of the page
#  kept; control = the old file, red; 8 mutants red), lm_look on a copy of the live lab.db (old beside new, counts only).
# =============================================================================
set -u
KIT="S1573_LABMATE_NEW_PACKAGE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
FROM="82d83497"; FRAME="${FRAME:-/root/portal/home_frame.py}"; PORTAL="${PORTAL:-/root/portal/portal.py}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1573_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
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
on_exit() { rm -f "$FIN"/.lab_labmate.py.s1573; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1573.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/to/lab_labmate.py")" = "$(to_of lab_labmate.py)" ] || { say "!! [1/5] the kit's lab_labmate.py is not at its TO pin - nothing installed"; exit 1; }
[ "$(m5 "$FIN/lab_labmate.py")" = "$(to_of lab_labmate.py)" ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"; fi
[ "$(m5 "$FIN/lab_labmate.py" | cut -c1-8)" = "$FROM" ] || stop "!! [2/5] $FIN/lab_labmate.py is $(m5 "$FIN/lab_labmate.py" | cut -c1-8), not $FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/lab_labmate.py")" = "$(m5 "$FIN/lab_labmate.py")" ] || stop "!! [2/5] the kit's was/lab_labmate.py is not the live file - nothing installed"
for x in "$FRAME" "$PORTAL" "$LAB/lab_reader.py" "$LAB/lab.db" "$FIN/finance.db" "$FIN/lab_door.py" "$FIN/lab_master.py" "$FIN/lab_masters_page.py"; do [ -f "$x" ] || stop "!! [2/5] $x is not there - nothing installed"; done
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" "$SCR/new" "$SCR/was" && \cp -p "$FIN"/lab_*.py "$FIN/staff_home.py" "$FIN/home_foot.py" "$FIN/bhawna_home.py" "$FIN/reception_home.py" "$FIN/shavez_home.py" "$LAB/lab_reader.py" "$SCR/live/" \
  && \cp -p "$KDIR/to/lab_labmate.py" "$SCR/new/" && \cp -p "$FIN/lab_labmate.py" "$SCR/was/" || stop "!! [2/5] could not lay out the walk folders"
for f in to/lab_labmate.py walk_s1573.py mut_s1573.py lm_look.py log_look.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
NEED=$(( $(du -k "$LAB/lab.db" 2>/dev/null | awk '{print $1}') * 2 + 200000 )); FREE=$(df -Pk "$SCR" | awk 'NR==2{print $4}')
[ "${FREE:-0}" -gt "$NEED" ] || stop "!! [2/5] not enough room in $SCR for a copy of the lab's database - nothing installed. Tell Claude."
say "[2/5] lab_labmate.py at $FROM; finance $f0; the kit compiles"
for _try in 1 2 3; do
  W1=$( (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$FPY" -W ignore -B "$KDIR/mut_s1573.py" "$SCR/new" "$SCR/was" "$SCR/live" "$FRAME" "$PORTAL" 2>&1) )
  R1=$(echo "$W1" | grep "^WALK" | tail -1); C1=$(echo "$W1" | grep "^CONTROL" | tail -1); M1=$(echo "$W1" | grep "^MUTANTS" | tail -1); GOOD=0
  case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge 12 ] && [ "$C1" = "CONTROL red" ] && [ "$M1" = "MUTANTS 8/8 red" ] && GOOD=1;; esac
  [ "$GOOD" = 1 ] && break; sleep "${NAP:-5}"; done
[ "$GOOD" = 1 ] || { echo "$W1" | grep -E "^RED|mutant|WALK|CONTROL|MUTANTS" | head -12 | cut -c1-260; stop "!! [3/5] the walk: $R1 / $C1 / $M1 - nothing installed"; }
say "[3/5] the For Labmate page on made-up data: $R1 (S1478's checks of it kept); its control (the old lab_labmate.py) red; $M1"
rm -rf "$SCR/copy"; mkdir -p "$SCR/copy" && chmod 700 "$SCR/copy"
LK=$( (cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata LAB="$LAB" timeout 600 "$FPY" -W ignore -B "$KDIR/lm_look.py" "$SCR/new" "$SCR/live" "$FIN" "$LAB" "$SCR/copy" 2>&1) | tail -1); rm -rf "${SCR:?}/copy"
case "$LK" in "LOOK ok;"*) ;; *) stop "!! [3/5] the list on a copy of the live data: $(echo "$LK" | cut -c1-400) - nothing installed";; esac
say "      on a copy of the live lab.db:${LK#LOOK ok;}"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$FIN/lab_labmate.py" "$FIN/lab_labmate.py.bak_S1573_$FROM" && chmod 600 "$FIN/lab_labmate.py.bak_S1573_$FROM" || restore "the backup of lab_labmate.py"
ref="$FIN/lab_labmate.py"; tmp="$FIN/.lab_labmate.py.s1573"
{ cat "$KDIR/to/lab_labmate.py" > "$tmp" && chmod --reference="$ref" "$tmp" && chown --reference="$ref" "$tmp" && mv -f "$tmp" "$ref"; } || restore "placing lab_labmate.py"
[ "$(m5 "$FIN/lab_labmate.py")" = "$(to_of lab_labmate.py)" ] || restore "the read back of lab_labmate.py"
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
DD=""
for d in /finance/lab/tools/labmate /finance/lab/tools/labmate.xlsx /finance/lab/tools /finance/lab/tests /finance/lab/register /finance/lab/me; do
  x=$(door $d); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller (closed wanted)";; esac; done
sleep "${NAP:-6}"
bad=$(flog | grep -iE "is not mounted|are not mounted|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
LL=$(loglook --since "@$T0"); ll=$?; LOGSAID="the log clean"
if [ "$ll" = 2 ]; then T1=$(( $(date +%s) + 5 )); sleep "${NAP:-25}"; loglook --since "@$T1" >/dev/null; [ $? = 0 ] || ll=1; fi
[ "$ll" = 1 ] && { echo "$LL" | sed 's/^/      /'; restore "an error in the lab's own pages after the restart (above)"; }
[ "$LL" = "LOG no error" ] || { echo "$LL" | sed 's/^/      /'; LOGSAID="the lab's pages clean in the log"; }
say "[4/5] lab_labmate.py placed (backup .bak_S1573_$FROM), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the pages closed to an unsigned caller ($DD); $LOGSAID"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The page: https://followup.dr-manoj.in/finance/lab/tools/labmate . Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1573.sh"
