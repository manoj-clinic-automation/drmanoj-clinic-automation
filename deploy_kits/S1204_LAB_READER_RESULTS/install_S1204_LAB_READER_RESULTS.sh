#!/bin/bash
# =============================================================================
#  install_S1204_LAB_READER_RESULTS.sh . kit S1204 (09-Dec-2026, NK Pathology session 665; the owner's "complete the lab
#  database" 08:15 + "write reader part" 08:55). Every Labmate column used was PROVEN on the live copy first
#  (j_prove_S665, lab PC 08:43: 126,560 result lines . 7,537 bills . 11,604 log rows . 507 receipts).
#   lab.db gains, from every copy the lab PC sends (patient data: server only, lab.db stays mode 600):
#     lm_results       every result line: value, unit, normal range, reported time / Labmate's note, login, printed
#     lm_report        per bill: printed, first print, last reprint, reporting, promised, login, PC
#     lm_activity      Labmate's activity log, APPEND ONLY (a row gone from Labmate kept and marked; an altered row keeps
#                      its first values) -- and in the nightly encrypted bundle (lab_state_export KEEP + lm_activity)
#     lm_receipt_user  each receipt's login, amount, cancelled
#   /root/labdata/lab_reader.py        f95bb414 -> TO   (part 3 + a one-time fill from the copies held; no bill touched)
#   /root/labdata/lab_state_export.py  c3843fc6 -> TO   (KEEP + lm_activity; nothing else)
#   No service restart: both run from cron (# S1190_LAB_READER */15 . # S1199_LAB_STATE 01:40).
#  [3/6] the reader walk on made-up Labmate copies (17, incl. the nightly and the undo) + the control (7 mutants red).
#  [5/6] one reader pass (the fill), the nightly copy made once, then live_s1204.py: counts against the proven minimums;
#        the nightly copy holds every activity row and no result or bill.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1204_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1204kit && \cp -rp /root/deploy/repo/deploy_kits/S1204_LAB_READER_RESULTS /tmp/s1204kit && : > /root/deploy/S1204_install.log && (setsid nohup bash /tmp/s1204kit/install_S1204_LAB_READER_RESULTS.sh > /root/deploy/S1204_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1204_install.log)
# =============================================================================
set -u
KIT="S1204_LAB_READER_RESULTS"
KDIR="$(cd "$(dirname "$0")" && pwd)"
LAB="${LAB:-/root/labdata}"; PY="${PY:-/usr/bin/python3}"; RPY="${RPY:-$LAB/rvenv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; CRONTAB="${CRONTAB:-crontab}"
R_FROM="f95bb414"; X_FROM="c3843fc6"
RWALK_MIN="${RWALK_MIN:-17}"; CONTROL_MIN="${CONTROL_MIN:-7}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1204_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$LAB/.lab_reader.py.s1204" "$LAB/.lab_state_export.py.s1204"; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  LAB="$LAB" bash "$KDIR/undo_s1204.sh" 2>&1 | sed 's/^/   /'
  say "   Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
rwalk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$RPY" -u -W ignore -B "$KDIR/walk_reader_s1204.py" "$KDIR/to" ${1:-} 2>&1); }
red() { case "$1" in "WALK "*) a=${1#WALK }; [ "${a%%/*}" != "${a#*/}" ];; *) true;; esac; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in lab_reader.py lab_state_export.py; do
  [ "$(m5 "$KDIR/to/$f")" = "$(to_of "labdata/$f")" ] || { say "!! [1/6] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
if [ "$(m5 "$LAB/lab_reader.py")" = "$(to_of labdata/lab_reader.py)" ] && [ "$(m5 "$LAB/lab_state_export.py")" = "$(to_of labdata/lab_state_export.py)" ]; then
  say "$KIT: ALREADY INSTALLED."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$LAB/lab_reader.py" | cut -c1-8)" = "$R_FROM" ] || stop "!! [2/6] $LAB/lab_reader.py is $(m5 "$LAB/lab_reader.py" | cut -c1-8), not $R_FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$LAB/lab_state_export.py" | cut -c1-8)" = "$X_FROM" ] || stop "!! [2/6] $LAB/lab_state_export.py is $(m5 "$LAB/lab_state_export.py" | cut -c1-8), not $X_FROM - STOP, nothing installed. Tell Claude."
for f in lab_reader.py lab_state_export.py; do [ "$(m5 "$KDIR/was/$f" | cut -c1-8)" = "$( [ $f = lab_reader.py ] && echo $R_FROM || echo $X_FROM)" ] || stop "!! [2/6] the kit's was/$f is not the live file - nothing installed"; done
[ -s "$LAB/lab.db" ] || stop "!! [2/6] $LAB/lab.db is not there - STOP. Tell Claude."
"$CRONTAB" -l 2>/dev/null | grep -q -F "# S1190_LAB_READER" || stop "!! [2/6] the reader's crontab line is not there - STOP. Tell Claude."
"$CRONTAB" -l 2>/dev/null | grep -q -F "# S1199_LAB_STATE" || stop "!! [2/6] the nightly export's crontab line is not there - STOP. Tell Claude."
for f in to/lab_reader.py walk_reader_s1204.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$RPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
for f in to/lab_state_export.py live_s1204.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$PY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
say "[2/6] lab_reader.py at $R_FROM, lab_state_export.py at $X_FROM; lab.db and both crontab lines there; the kit compiles"
nred=0; W0=""
for m in nogone older nounit archlog noonce pairkey noexport; do R=$(rwalk $m | tail -1); W0="$W0 $m:${R#WALK }"; red "$R" && nred=$((nred+1)); done
[ "$nred" -ge "$CONTROL_MIN" ] || stop "!! [3/6] the control: only $nred of 7 mutants went red ($W0) - nothing installed"
W2=$(rwalk); R2=$(echo "$W2" | tail -1)
case "$R2" in "WALK "*) a=${R2#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$RWALK_MIN" ] || { echo "$W2" | grep -E "^RED" | head -6 | cut -c1-260; stop "!! [3/6] the reader walk: $R2 - nothing installed"; };;
  *) echo "$W2" | tail -4 | cut -c1-220; stop "!! [3/6] the reader walk did not finish: $R2 - nothing installed";; esac
say "[3/6] the reader walk on made-up Labmate copies $R2; the control: $nred of 7 mutants red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$LAB/lab_reader.py" "$LAB/lab_reader.py.bak_S1204_$R_FROM" && cp -p "$LAB/lab_state_export.py" "$LAB/lab_state_export.py.bak_S1204_$X_FROM" || restore "the backups"
for f in lab_reader.py lab_state_export.py; do
  { cat "$KDIR/to/$f" > "$LAB/.$f.s1204" && chmod 700 "$LAB/.$f.s1204" && mv -f "$LAB/.$f.s1204" "$LAB/$f"; } || restore "placing $f"
  [ "$(m5 "$LAB/$f")" = "$(to_of "labdata/$f")" ] || restore "the read back of $f"; done
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
say "[4/6] lab_reader.py and lab_state_export.py placed (backups .bak_S1204_*), read back $(TZ=Asia/Kolkata date '+%H:%M IST')"
P5=$(cd "$LAB" && LAB_HOME="$LAB" TZ=Asia/Kolkata timeout 3000 "$RPY" -B "$LAB/lab_reader.py" run --wait 2>&1); rc=$?
echo "$P5" | grep -v "overflow record" | sed 's/^/   /' | cut -c1-300
[ $rc = 0 ] || restore "the reader pass ended $rc"
X5=$(cd "$LAB" && LAB_HOME="$LAB" TZ=Asia/Kolkata timeout 600 "$PY" -B "$LAB/lab_state_export.py" run 2>&1); rc=$?
echo "$X5" | tail -1 | sed 's/^/   /' | cut -c1-300
[ $rc = 0 ] || restore "the nightly export ended $rc"
L5=$(PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$PY" -B "$KDIR/live_s1204.py" "$LAB/lab.db" "$LAB/state/lab_state.db" 2>&1); rc=$?
echo "$L5" | sed 's/^/   /' | cut -c1-300
[ $rc = 0 ] || restore "the live check: $(echo "$L5" | tail -1 | cut -c1-160)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
R6=$(cd "$LAB" && LAB_HOME="$LAB" "$RPY" -B "$LAB/lab_reader.py" report 2>&1 | grep -F "(S1204)")
echo "$R6" | sed 's/^/   /' | cut -c1-300
say "[5/6] the fill done; results, reports, the activity log and receipts' logins in lab.db; the nightly copy carries the log"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1204.sh"
