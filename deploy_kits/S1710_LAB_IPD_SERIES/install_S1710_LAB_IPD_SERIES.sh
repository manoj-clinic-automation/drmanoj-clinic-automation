#!/bin/bash
# =============================================================================
#  install_S1710_LAB_IPD_SERIES.sh . NK Pathology, session 810, 29-Dec-2026 -- an IPD number out of the series (his 11:58: a 4000-series entry
#  while the 6000s ran, with no flag). At entry the amber line names the series (lab_journey.ipd_warning re-bound at mount); afterwards a list
#  on the lab's page, reception's and his NK page until the number is corrected or said right. NEW table lab_ipdseq_ok in lab.db.
#  /root/finance: NEW lab_ipdseq.py; lab_door.py 7074d086 -> TO_PINS (one MOUNTS line). No setting, no crontab line. Restarts clinic-finance.
#  Off without a restart: touch /root/labdata/_off/IPDSEQ_OFF
#  Proof: walk_s1710 (control red), S1696's, S1685's, S1683's, S1666's, S1679's and S1643's walks on the new files.
# =============================================================================
set -u
KIT="S1710_LAB_IPD_SERIES"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; PD0="${PD:-/root/portal}"; FRAME="${FRAME:-$PD0/home_frame.py}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
NEWF="lab_ipdseq.py"; OLDF="lab_door.py"; FROM=7074d086
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1710_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
flogcat() { if [ -n "${LOGCAT_CMD:-}" ]; then $LOGCAT_CMD "$@"; else journalctl -u "$SVC" -o cat --no-pager "$@" 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN/.$OLDF.s1710" "$FIN/.$NEWF.s1710"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1710.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
pyw() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout "${WT:-600}" "$FPY" -W ignore -B "$@" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for x in $NEWF $OLDF; do [ -n "$(to_of $x)" ] && [ "$(m5 "$KDIR/to/$x")" = "$(to_of $x)" ] || { say "!! [1/5] the kit's $x is not at its TO pin - nothing installed"; exit 1; }; done
[ "$(m5 "$FIN/$OLDF")" = "$(to_of $OLDF)" ] && [ "$(m5 "$FIN/$NEWF")" = "$(to_of $NEWF)" ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"; fi
[ "$(m5 "$FIN/$OLDF" | cut -c1-8)" = "$FROM" ] || stop "!! [2/5] $FIN/$OLDF is $(m5 "$FIN/$OLDF" | cut -c1-8), not $FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/$OLDF")" = "$(m5 "$FIN/$OLDF")" ] || stop "!! [2/5] the kit's was/$OLDF is not the live file - nothing installed"
[ ! -e "$FIN/$NEWF" ] || [ "$(m5 "$FIN/$NEWF")" = "$(to_of $NEWF)" ] || stop "!! [2/5] $FIN/$NEWF is there already and is not this kit's - nothing installed. Tell Claude."
for p in "lab_slip.py 4a87e7a5" "lab_collect.py 6db1d5b8" "lab_correct.py af3dcfad" "lab_dthbook.py 0e22f67a" "lab_owner.py b552f431" "lab_journey.py 3afc44ab" "lab_journey_web.py 3d36bd33" "lab_staff.py e750b91a" "lab_bhawna_pages.py 5b5b3fbf" \
         "lab_look.py ad4af587" "lab_card.py cc16a627" "lab_labno.py 14b0f327" "lab_missed_tap.py a8f7fee9" "lab_slipnext.py a54d53a5" "lab_urine_later.py c57d80ce" \
         "lab_ps.py c4e66695" "lab_pay.py a2745831"; do set -- $p
  [ "$(m5 "$FIN/$1" | cut -c1-8)" = "$2" ] || stop "!! [2/5] $FIN/$1 is not at $2 - STOP, nothing installed. Tell Claude."; done
[ "$(m5 "$LAB/lab_reader.py" | cut -c1-8)" = cc427ff8 ] || stop "!! [2/5] $LAB/lab_reader.py is not at cc427ff8 - STOP, nothing installed. Tell Claude."
[ -f "$FRAME" ] || stop "!! [2/5] $FRAME is not there - nothing installed"
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" "$SCR/new" "$SCR/to" && \cp -p "$FIN"/lab_*.py "$FIN/lab_msg_macro.json" "$FIN/staff_home.py" "$FIN/home_foot.py" "$FIN/bhawna_home.py" "$FIN/reception_home.py" \
  "$FIN/shavez_home.py" "$LAB/lab_reader.py" "$SCR/live/" && \cp -p "$SCR"/live/* "$SCR/new/" && \cp -p "$KDIR"/to/*.py "$SCR/new/" && \cp -p "$KDIR"/to/*.py "$SCR/to/" \
  || stop "!! [2/5] could not lay out the walk folder"
for f in to/$OLDF to/$NEWF walk_s1710.py walk_s1696.py walk_s1685.py walk_s1683.py walk_s1666.py walk_s1679.py walk_s1643.py log_look.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
say "[2/5] lab_door.py and the lab files the new file stands on at their pins; finance $f0; the kit compiles"
W1=$(pyw "$KDIR/walk_s1710.py" "$SCR/new" "$SCR/live")
R1=$(echo "$W1" | grep "^WALK" | tail -1); C1=$(echo "$W1" | grep "^CONTROL" | tail -1)
[ "$R1" = "WALK 23/23" ] || { echo "$W1" | grep -E "^RED" | head -8 | cut -c1-260; stop "!! [3/5] the walk: $R1 - nothing installed"; }
[ "$C1" = "CONTROL red" ] || stop "!! [3/5] the walk's control did not go red: $C1 - it proves nothing, nothing installed"
say "[3/5] the IPD series on made-up data: $R1; its control (the live lab_door.py, no mount) red"
W0=$(pyw "$KDIR/walk_s1696.py" "$SCR/new" "$SCR/new" | grep "^WALK" | tail -1); [ "$W0" = "WALK 21/21" ] || stop "!! [3/5] the DTH lab book walk (S1696) on the new files: $W0 - nothing installed"
W2=$(pyw "$KDIR/walk_s1685.py" "$SCR/new" "$SCR/new" --one | grep "^ONE" | tail -1); [ "$W2" = "ONE 12/12" ] || stop "!! [3/5] the next NK slip walk (S1685) on the new files: $W2 - nothing installed"
W3=$(pyw "$KDIR/walk_s1683.py" "$SCR/new" "$SCR/new" --one | grep "^ONE" | tail -1); [ "$W3" = "ONE 10/10" ] || stop "!! [3/5] the slip photo walk (S1683) on the new files: $W3 - nothing installed"
W4=$(pyw "$KDIR/walk_s1666.py" "$SCR/new" "$SCR/new" | grep "^WALK" | tail -1); [ "$W4" = "WALK 24/24" ] || stop "!! [3/5] the missed-entry walk (S1666) on the new files: $W4 - nothing installed"
W5=$(pyw "$KDIR/walk_s1679.py" "$SCR/new" "$SCR/new" | grep "^WALK" | tail -1); [ "$W5" = "WALK 18/18" ] || stop "!! [3/5] the Lab No. walk (S1679) on the new files: $W5 - nothing installed"
W6=$(pyw "$KDIR/walk_s1643.py" "$SCR/new" "$SCR/new" | grep "^WALK" | tail -1); [ "$W6" = "WALK 30/30" ] || stop "!! [3/5] the urine-later walk (S1643) on the new files: $W6 - nothing installed"
say "      S1696's ($W0), S1685's ($W2), S1683's ($W3), S1666's ($W4), S1679's ($W5) and S1643's ($W6) walks on the new files: green"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
PLACING=1
b="$FIN/$OLDF.bak_S1710_$FROM"; cp -p "$FIN/$OLDF" "$b" && chmod 600 "$b" || restore "the backup of $OLDF"
for x in $NEWF $OLDF; do tmp="$FIN/.$x.s1710"
  { cat "$KDIR/to/$x" > "$tmp" && chmod --reference="$FIN/$OLDF" "$tmp" && chown --reference="$FIN/$OLDF" "$tmp" && mv -f "$tmp" "$FIN/$x"; } || restore "placing $x"
  [ "$(m5 "$FIN/$x")" = "$(to_of $x)" ] || restore "the read back of $x"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
DD=""
for d in /finance/lab/pending /finance/lab/r /finance/lab/me /finance/lab/dth; do
  x=$(door "$d"); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller (closed wanted)";; esac; done
sleep "${NAP:-6}"
bad=$(flog | grep -iE "is not mounted|are not mounted|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
LL=$(flogcat --since "@$T0" | "$FPY" -B "$KDIR/log_look.py"); ll=$?; LOGSAID="the log clean"
[ "$ll" = 1 ] && { echo "$LL" | sed 's/^/      /'; restore "an error in the lab's own pages after the restart (above)"; }
[ "$LL" = "LOG no error" ] || { echo "$LL" | sed 's/^/      /'; LOGSAID="the lab's pages clean in the log"; }
say "[4/5] lab_ipdseq.py and lab_door.py placed (backup .bak_S1710_$FROM), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the pages closed to an unsigned caller ($DD); $LOGSAID"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1710.sh"
