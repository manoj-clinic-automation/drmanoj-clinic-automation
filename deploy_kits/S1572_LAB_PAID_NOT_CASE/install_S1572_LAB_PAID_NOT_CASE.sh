#!/bin/bash
# =============================================================================
#  install_S1572_LAB_PAID_NOT_CASE.sh . NK Pathology, session 761, 23-Dec-2026 -- his 19:41 (Jagdish: admitted under Ayushman, a CBC billed DTH OPD, "a paid sample").
#  /root/finance/lab_register.py 01d5fa75 -> TO: a bill Labmate holds under a PAID company (DTH OPD, DTH IPD paid, 1 NKP) is shown on the case card marked
#  "Paid sample, not part of this case", never ticked by itself, never in a case's Labmate figure; every Labmate line says how Labmate billed it.
#  No table, setting, cron line or grant. Proof: walk_s1572 (control = the old file, red; 8 mutants red), walk_s1547 on the new file, reg_look on a copy of the
#  live lab.db (old beside new, counts only).
# =============================================================================
set -u
KIT="S1572_LAB_PAID_NOT_CASE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
FROM="01d5fa75"; FRAME="${FRAME:-/root/portal/home_frame.py}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1572_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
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
on_exit() { rm -f "$FIN"/.lab_register.py.s1572; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1572.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/to/lab_register.py")" = "$(to_of lab_register.py)" ] || { say "!! [1/5] the kit's lab_register.py is not at its TO pin - nothing installed"; exit 1; }
[ "$(m5 "$FIN/lab_register.py")" = "$(to_of lab_register.py)" ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"; fi
[ "$(m5 "$FIN/lab_register.py" | cut -c1-8)" = "$FROM" ] || stop "!! [2/5] $FIN/lab_register.py is $(m5 "$FIN/lab_register.py" | cut -c1-8), not $FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/lab_register.py")" = "$(m5 "$FIN/lab_register.py")" ] || stop "!! [2/5] the kit's was/lab_register.py is not the live file - nothing installed"
for x in "$FRAME" "$LAB/lab_reader.py" "$LAB/lab.db" "$FIN/lab_correct.py" "$FIN/lab_door.py" "$FIN/lab_staff.py"; do [ -f "$x" ] || stop "!! [2/5] $x is not there - nothing installed"; done
grep -q 'def klass(company)' "$FIN/lab_staff.py" && grep -q '^SCHEME_HI = ' "$FIN/lab_staff.py" || stop "!! [2/5] lab_staff.py has no klass() / SCHEME_HI - nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" "$SCR/new" && \cp -p "$FIN"/lab_*.py "$FIN/staff_home.py" "$FIN/home_foot.py" "$FIN/bhawna_home.py" "$FIN/reception_home.py" "$FIN/shavez_home.py" "$LAB/lab_reader.py" "$SCR/live/" \
  && \cp -p "$KDIR/to/lab_register.py" "$SCR/live/lab_correct.py" "$SCR/new/" || stop "!! [2/5] could not lay out the walk folders"
for f in to/lab_register.py walk_s1572.py walk_s1547.py reg_look.py log_look.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
NEED=$(( $(du -k "$LAB/lab.db" 2>/dev/null | awk '{print $1}') * 2 + 200000 )); FREE=$(df -Pk "$SCR" | awk 'NR==2{print $4}')
[ "${FREE:-0}" -gt "$NEED" ] || stop "!! [2/5] not enough room in $SCR for a copy of the lab's database - nothing installed. Tell Claude."
say "[2/5] lab_register.py at $FROM; finance $f0; the kit compiles"
W1=$( (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$FPY" -W ignore -B "$KDIR/walk_s1572.py" "$SCR/new" "$SCR/live" "$FRAME" 2>&1) )
R1=$(echo "$W1" | grep "^WALK" | tail -1); C1=$(echo "$W1" | grep "^CONTROL" | tail -1); M1=$(echo "$W1" | grep "^MUTANTS" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge 16 ] || { echo "$W1" | grep -E "RED" | head -8 | cut -c1-260; stop "!! [3/5] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/5] the walk did not finish: $R1 - nothing installed";; esac
[ "$C1" = "CONTROL red" ] && [ "$M1" = "MUTANTS 8/8 red" ] || stop "!! [3/5] the walk's control or mutants did not go red: $C1 / $M1 - it proves nothing; nothing installed"
say "[3/5] paid bills on made-up data: $R1; its control (the old lab_register.py) red; $M1"
for _try in 1 2 3; do
  W2=$( (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$FPY" -W ignore -B "$KDIR/walk_s1547.py" "$SCR/new" "$SCR/live" "$FRAME" 2>&1) )
  R2=$(echo "$W2" | grep "^WALK" | tail -1); M2=$(echo "$W2" | grep "^MUTANTS" | tail -1); GOOD=0
  case "$R2" in "WALK "*) a=${R2#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge 46 ] && [ "$M2" = "MUTANTS 20/20 red" ] && GOOD=1;; esac
  [ "$GOOD" = 1 ] && break; sleep "${NAP:-5}"; done
[ "$GOOD" = 1 ] || { echo "$W2" | grep -E "^RED" | head -6 | cut -c1-260; stop "!! [3/5] the backlog's own walk (S1547) on the new file: $R2 / $M2 - nothing installed"; }
say "      the backlog's own walk (S1547) on the new file: $R2, $M2"
rm -rf "$SCR/copy"; mkdir -p "$SCR/copy" && chmod 700 "$SCR/copy"
LK=$( (cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$FPY" -W ignore -B "$KDIR/reg_look.py" "$SCR/new" "$SCR/live" "$LAB" "$SCR/copy" 2>&1) | tail -1); rm -rf "${SCR:?}/copy"
case "$LK" in "LOOK ok;"*) ;; *) stop "!! [3/5] the backlog on a copy of the live data: $(echo "$LK" | cut -c1-400) - nothing installed";; esac
say "      on a copy of the live lab.db:${LK#LOOK ok;}"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$FIN/lab_register.py" "$FIN/lab_register.py.bak_S1572_$FROM" && chmod 600 "$FIN/lab_register.py.bak_S1572_$FROM" || restore "the backup of lab_register.py"
ref="$FIN/lab_register.py"; tmp="$FIN/.lab_register.py.s1572"
{ cat "$KDIR/to/lab_register.py" > "$tmp" && chmod --reference="$ref" "$tmp" && chown --reference="$ref" "$tmp" && mv -f "$tmp" "$ref"; } || restore "placing lab_register.py"
[ "$(m5 "$FIN/lab_register.py")" = "$(to_of lab_register.py)" ] || restore "the read back of lab_register.py"
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
DD=""
for d in /finance/lab/register /finance/lab/me /finance/lab/subah /finance/lab/r /finance/lab/dthpay /finance/lab/pending /finance/lab/month /finance/lab/discharge; do
  x=$(door $d); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller (closed wanted)";; esac; done
sleep "${NAP:-6}"
bad=$(flog | grep -iE "is not mounted|are not mounted|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
LL=$(loglook --since "@$T0"); ll=$?; LOGSAID="the log clean"
if [ "$ll" = 2 ]; then T1=$(( $(date +%s) + 5 )); sleep "${NAP:-25}"; loglook --since "@$T1" >/dev/null; [ $? = 0 ] || ll=1; fi
[ "$ll" = 1 ] && { echo "$LL" | sed 's/^/      /'; restore "an error in the lab's own pages after the restart (above)"; }
[ "$LL" = "LOG no error" ] || { echo "$LL" | sed 's/^/      /'; LOGSAID="the lab's pages clean in the log"; }
say "[4/5] lab_register.py placed (backup .bak_S1572_$FROM), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the pages closed to an unsigned caller ($DD); $LOGSAID"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The backlog: https://followup.dr-manoj.in/finance/lab/register . Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1572.sh"
