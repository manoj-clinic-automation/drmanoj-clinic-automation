#!/bin/bash
# =============================================================================
#  install_S1714_LAB_TEST_VOLUMES.sh . NK Pathology, session 814, 29-Dec-2026 -- the test-volume page (D1742; his FINAL 16:23 on mock-up v1):
#  /finance/lab/volumes for him and Dr Bhawna -- every test done each month since 1-Apr-2026 (Labmate's result lines), its reagents now and with the
#  EM200; five views, Excel. Closed months frozen in lab.db (NEW tables lab_vol_month, lab_vol_note) by a nightly line at 02:40 IST.
#  /root/finance: NEW lab_volumes.py; lab_door.py 178b28ea -> TO_PINS (one MOUNTS line). crontab +1 line # S1714_LAB_TEST_VOLUMES.
#  After the restart: closed months Apr..Nov frozen once, then the months read back (counts only). Restarts clinic-finance.
#  Off without a restart: touch /root/labdata/_off/VOLUMES_OFF (the nightly and the two links stop; the page stays, read-only).
#  Proof: walk_s1714 (control red); the page's script in jsdom on the PC (no node on the box).
# =============================================================================
set -u
KIT="S1714_LAB_TEST_VOLUMES"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; PD0="${PD:-/root/portal}"; FRAME="${FRAME:-$PD0/home_frame.py}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
NEWF="lab_volumes.py"; OLDF="lab_door.py"; FROM=178b28ea; MARK="# $KIT"
CRONLINE="40 2 * * * [ -e $LAB/_off/VOLUMES_OFF ] || (cd /tmp && TZ=Asia/Kolkata flock -n /tmp/s1714_vol.lock nice -n 10 $FPY -B $FIN/lab_volumes.py freeze >> $LAB/volumes.log 2>&1) ; $FIN/pulse_mark.sh lab_volumes.py \$? $MARK"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1714_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
flogcat() { if [ -n "${LOGCAT_CMD:-}" ]; then $LOGCAT_CMD "$@"; else journalctl -u "$SVC" -o cat --no-pager "$@" 2>/dev/null; fi; }
cr_read() { if [ -n "${CRONTAB_FILE:-}" ]; then cat "$CRONTAB_FILE" 2>/dev/null; else crontab -l 2>/dev/null; fi; }
cr_write() { if [ -n "${CRONTAB_FILE:-}" ]; then cat > "$CRONTAB_FILE"; else crontab -; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN/.$OLDF.s1714" "$FIN/.$NEWF.s1714"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" LAB="$LAB" FPY="$FPY" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" CRONTAB_FILE="${CRONTAB_FILE:-}" bash "$KDIR/undo_s1714.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
pyw() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout "${WT:-600}" "$FPY" -W ignore -B "$@" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for x in $NEWF $OLDF; do [ -n "$(to_of $x)" ] && [ "$(m5 "$KDIR/to/$x")" = "$(to_of $x)" ] || { say "!! [1/5] the kit's $x is not at its TO pin - nothing installed"; exit 1; }; done
[ "$(m5 "$FIN/$OLDF")" = "$(to_of $OLDF)" ] && [ "$(m5 "$FIN/$NEWF")" = "$(to_of $NEWF)" ] && cr_read | grep -qF "$MARK" && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"; fi
[ "$(m5 "$FIN/$OLDF" | cut -c1-8)" = "$FROM" ] || stop "!! [2/5] $FIN/$OLDF is $(m5 "$FIN/$OLDF" | cut -c1-8), not $FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/$OLDF")" = "$(m5 "$FIN/$OLDF")" ] || stop "!! [2/5] the kit's was/$OLDF is not the live file - nothing installed"
[ ! -e "$FIN/$NEWF" ] || [ "$(m5 "$FIN/$NEWF")" = "$(to_of $NEWF)" ] || stop "!! [2/5] $FIN/$NEWF is there already and is not this kit's - nothing installed. Tell Claude."
for p in "lab_master.py 589650eb" "lab_masters_page.py 3952da61" "lab_test_list.py ab3bbb0a" "lab_journey.py 3afc44ab" "lab_journey_web.py 3d36bd33" \
         "lab_month.py c9a23030" "lab_staff.py e750b91a" "lab_costs.py ad2177dd" "lab_owner.py b552f431" "lab_discharge.py b5f8acd0" "lab_look.py ad4af587"; do set -- $p
  [ "$(m5 "$FIN/$1" | cut -c1-8)" = "$2" ] || stop "!! [2/5] $FIN/$1 is not at $2 - STOP, nothing installed. Tell Claude."; done
[ -f "$FRAME" ] || stop "!! [2/5] $FRAME is not there - nothing installed"
[ -x "$FIN/pulse_mark.sh" ] || stop "!! [2/5] $FIN/pulse_mark.sh is not there - nothing installed"
(cd /tmp && "$FPY" -B -c "import flask, openpyxl") 2>/dev/null || stop "!! [2/5] $FPY has no flask or no openpyxl - nothing installed. Tell Claude."
cr_read | grep -qF "$MARK" && stop "!! [2/5] the crontab already has a $MARK line but the files are not this kit's - nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" "$SCR/new" && \cp -p "$FIN"/lab_*.py "$FIN/lab_msg_macro.json" "$FIN/staff_home.py" "$FIN/home_foot.py" "$FIN/bhawna_home.py" "$FIN/reception_home.py" \
  "$FIN/shavez_home.py" "$SCR/live/" && \cp -p "$SCR"/live/* "$SCR/new/" && \cp -p "$KDIR"/to/*.py "$SCR/new/" || stop "!! [2/5] could not lay out the walk folder"
for f in to/$OLDF to/$NEWF walk_s1714.py log_look.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
say "[2/5] lab_door.py and the lab files the new file stands on at their pins; flask and openpyxl here; finance $f0; the kit compiles"
W1=$(pyw "$KDIR/walk_s1714.py" "$SCR/new" "$SCR/live")
R1=$(echo "$W1" | grep "^WALK" | tail -1); C1=$(echo "$W1" | grep "^CONTROL" | tail -1 | cut -d' ' -f1-2)
[ "$R1" = "WALK 41/41" ] || { echo "$W1" | grep -E "RED" | head -8 | cut -c1-260; stop "!! [3/5] the walk: $R1 - nothing installed"; }
[ "$C1" = "CONTROL red" ] || stop "!! [3/5] the walk's control did not go red: $C1 - it proves nothing, nothing installed"
say "[3/5] the volumes on made-up data: $R1; its control (the live lab_door.py, no mount) red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
PLACING=1
b="$FIN/$OLDF.bak_S1714_$FROM"; cp -p "$FIN/$OLDF" "$b" && chmod 600 "$b" || restore "the backup of $OLDF"
for x in $NEWF $OLDF; do tmp="$FIN/.$x.s1714"
  { cat "$KDIR/to/$x" > "$tmp" && chmod --reference="$FIN/$OLDF" "$tmp" && chown --reference="$FIN/$OLDF" "$tmp" && mv -f "$tmp" "$FIN/$x"; } || restore "placing $x"
  [ "$(m5 "$FIN/$x")" = "$(to_of $x)" ] || restore "the read back of $x"; done
cr_read > "$SCR/cron.old"; \cp -p "$SCR/cron.old" "$LAB/crontab.bak_S1714_$STAMP" && chmod 600 "$LAB/crontab.bak_S1714_$STAMP" || restore "the crontab's backup"
{ cat "$SCR/cron.old"; echo "$CRONLINE"; } | cr_write || restore "writing the crontab"
[ "$(cr_read | grep -cF "$MARK")" = 1 ] || restore "the crontab's read back"
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
DD=""
for d in /finance/lab/volumes /finance/lab/volumes/api/state /finance/lab/volumes/xlsx /finance/lab/tests/costs /finance/lab/me; do
  x=$(door "$d"); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller (closed wanted)";; esac; done
sleep "${NAP:-6}"
bad=$(flog | grep -iE "is not mounted|are not mounted|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
LL=$(flogcat --since "@$T0" | "$FPY" -B "$KDIR/log_look.py"); ll=$?; LOGSAID="the log clean"
[ "$ll" = 1 ] && { echo "$LL" | sed 's/^/      /'; restore "an error in the lab's own pages after the restart (above)"; }
[ "$LL" = "LOG no error" ] || { echo "$LL" | sed 's/^/      /'; LOGSAID="the lab's pages clean in the log"; }
say "[4/5] lab_volumes.py and lab_door.py placed (backup .bak_S1714_$FROM), read back; the crontab line in (02:40 IST, backup $LAB/crontab.bak_S1714_$STAMP); $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the pages closed to an unsigned caller ($DD); $LOGSAID"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
FZ=$(cd /tmp && TZ=Asia/Kolkata timeout "${WT:-600}" "$FPY" -W ignore -B "$FIN/$NEWF" freeze 2>&1 | tail -1)
echo "$FZ" | grep -q "^20.*$KIT: " || restore "the first freeze of the closed months: $(echo "$FZ" | cut -c1-200)"
echo "$FZ" >> "$LAB/volumes.log"
CK=$(cd /tmp && TZ=Asia/Kolkata timeout "${WT:-600}" "$FPY" -W ignore -B "$FIN/$NEWF" check 2>&1)
echo "$CK" | grep -q "^20..-.. " || restore "the months read back: $(echo "$CK" | tail -1 | cut -c1-200)"
say "[5/5] the closed months frozen: $(echo "$FZ" | cut -d: -f3- | cut -c1-300)"
echo "$CK" | grep "^20..-.. " | sed 's/^/      /'
PLACING=0
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1714.sh"
