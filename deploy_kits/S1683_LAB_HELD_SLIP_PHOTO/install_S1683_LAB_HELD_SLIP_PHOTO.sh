#!/bin/bash
# =============================================================================
#  install_S1683_LAB_HELD_SLIP_PHOTO.sh . NK Pathology, session 798, 26-Dec-2026 -- reception's slip photo is no longer lost when the Save writes a
#  centre's slip 'on its way' (S1619): it goes to that entry, and the card shows Slip ✓ when the sample comes (Lab No. 11 of 26-Dec, Dr Mehta).
#  His Slip photos page names an entry still on its way instead of 'The entry was cancelled'.
#  Changed in /root/finance: lab_slip.py a42b4ec1 -> TO_PINS. No table, no setting, no crontab line. Restarts clinic-finance.
#  Proof: walk_s1683 (control red, mutants red), S1567's, S1569's and S1679's walks on the new file.
# =============================================================================
set -u
KIT="S1683_LAB_HELD_SLIP_PHOTO"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; PD0="${PD:-/root/portal}"; FRAME="${FRAME:-$PD0/home_frame.py}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
OLDF="lab_slip.py"; FROM=a42b4ec1
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1683_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
flogcat() { if [ -n "${LOGCAT_CMD:-}" ]; then $LOGCAT_CMD "$@"; else journalctl -u "$SVC" -o cat --no-pager "$@" 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN/.$OLDF.s1683"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1683.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
pyw() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout "${WT:-600}" "$FPY" -W ignore -B "$@" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ -n "$(to_of $OLDF)" ] && [ "$(m5 "$KDIR/to/$OLDF")" = "$(to_of $OLDF)" ] || { say "!! [1/5] the kit's $OLDF is not at its TO pin - nothing installed"; exit 1; }
[ "$(m5 "$FIN/$OLDF")" = "$(to_of $OLDF)" ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"; fi
[ "$(m5 "$FIN/$OLDF" | cut -c1-8)" = "$FROM" ] || stop "!! [2/5] $FIN/$OLDF is $(m5 "$FIN/$OLDF" | cut -c1-8), not $FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/$OLDF")" = "$(m5 "$FIN/$OLDF")" ] || stop "!! [2/5] the kit's was/$OLDF is not the live file - nothing installed"
for p in "lab_door.py 685db69f" "lab_collect.py 6db1d5b8" "lab_journey.py 3afc44ab" "lab_journey_web.py 3d36bd33" "lab_staff.py e750b91a" "lab_bhawna_pages.py 5b5b3fbf" \
         "lab_look.py ad4af587" "lab_card.py cc16a627" "lab_labno.py 14b0f327" "lab_missed_tap.py a8f7fee9"; do set -- $p
  [ "$(m5 "$FIN/$1" | cut -c1-8)" = "$2" ] || stop "!! [2/5] $FIN/$1 is not at $2 - STOP, nothing installed. Tell Claude."; done
[ "$(m5 "$LAB/lab_reader.py" | cut -c1-8)" = cc427ff8 ] || stop "!! [2/5] $LAB/lab_reader.py is not at cc427ff8 - STOP, nothing installed. Tell Claude."
[ -f "$FRAME" ] || stop "!! [2/5] $FRAME is not there - nothing installed"
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" "$SCR/new" "$SCR/to" && \cp -p "$FIN"/lab_*.py "$FIN/lab_msg_macro.json" "$FIN/staff_home.py" "$FIN/home_foot.py" "$FIN/bhawna_home.py" "$FIN/reception_home.py" \
  "$FIN/shavez_home.py" "$LAB/lab_reader.py" "$SCR/live/" && \cp -p "$SCR"/live/* "$SCR/new/" && \cp -p "$KDIR/to/$OLDF" "$SCR/new/" && \cp -p "$KDIR/to/$OLDF" "$SCR/to/" \
  || stop "!! [2/5] could not lay out the walk folder"
for f in to/$OLDF walk_s1683.py walk_s1567.py walk_s1569.py walk_s1679.py log_look.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
say "[2/5] lab_slip.py and the lab files it stands on at their pins; finance $f0; the kit compiles"
W1=$(pyw "$KDIR/walk_s1683.py" "$SCR/to" "$SCR/live")
R1=$(echo "$W1" | grep "^WALK" | tail -1); C1=$(echo "$W1" | grep "^CONTROL" | tail -1); M1=$(echo "$W1" | grep "^MUTANTS" | tail -1)
[ "$R1" = "WALK 10/10" ] || { echo "$W1" | grep -E "^RED" | head -8 | cut -c1-260; stop "!! [3/5] the walk: $R1 - nothing installed"; }
MA=${M1#MUTANTS }; MA=${MA% red}; [ "$C1" = "CONTROL red" ] && [ "${MA%/*}" = "${MA#*/}" ] && [ "${MA%/*}" -ge 4 ] || stop "!! [3/5] the walk's control or mutants did not go red: $C1 / $M1 - it proves nothing; nothing installed"
say "[3/5] the on-its-way slip photo on made-up data: $R1; its control (the old lab_slip.py) red; $M1"
W2=$(pyw "$KDIR/walk_s1567.py" "$SCR/new" "$SCR/new" "$FRAME" --one | grep "^ONE" | tail -1); [ "$W2" = "ONE 12/12" ] || stop "!! [3/5] the collectors' photo walk (S1567) on the new file: $W2 - nothing installed"
W3=$(pyw "$KDIR/walk_s1569.py" "$SCR/new" "$SCR/new" "$FRAME" --one | grep "^ONE" | tail -1); [ "$W3" = "ONE 9/9" ] || stop "!! [3/5] the DTH photo walk (S1569) on the new file: $W3 - nothing installed"
W4=$(pyw "$KDIR/walk_s1679.py" "$SCR/new" "$SCR/new" | grep "^WALK" | tail -1); [ "$W4" = "WALK 18/18" ] || stop "!! [3/5] the Lab No. walk (S1679) on the new file: $W4 - nothing installed"
say "      S1567's ($W2), S1569's ($W3) and S1679's ($W4) walks on the new file: green"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
PLACING=1
b="$FIN/$OLDF.bak_S1683_$FROM"; cp -p "$FIN/$OLDF" "$b" && chmod 600 "$b" || restore "the backup of $OLDF"
tmp="$FIN/.$OLDF.s1683"; { cat "$KDIR/to/$OLDF" > "$tmp" && chmod --reference="$FIN/$OLDF" "$tmp" && chown --reference="$FIN/$OLDF" "$tmp" && mv -f "$tmp" "$FIN/$OLDF"; } || restore "placing $OLDF"
[ "$(m5 "$FIN/$OLDF")" = "$(to_of $OLDF)" ] || restore "the read back of $OLDF"
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
DD=""
for d in /finance/lab/r /finance/lab/slip/photos /finance/lab/dth /finance/lab/c; do
  x=$(door "$d"); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller (closed wanted)";; esac; done
sleep "${NAP:-6}"
bad=$(flog | grep -iE "is not mounted|are not mounted|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
LL=$(flogcat --since "@$T0" | "$FPY" -B "$KDIR/log_look.py"); ll=$?; LOGSAID="the log clean"
[ "$ll" = 1 ] && { echo "$LL" | sed 's/^/      /'; restore "an error in the lab's own pages after the restart (above)"; }
[ "$LL" = "LOG no error" ] || { echo "$LL" | sed 's/^/      /'; LOGSAID="the lab's pages clean in the log"; }
say "[4/5] lab_slip.py placed (backup .bak_S1683_$FROM), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the pages closed to an unsigned caller ($DD); $LOGSAID"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1683.sh"
