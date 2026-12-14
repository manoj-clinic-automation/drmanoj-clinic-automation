#!/bin/bash
# =============================================================================
#  install_S1345_LAB_RECEPTION_CARD.sh . NK Pathology, session 708, 15-Dec-2026 -- the Clinic chat's S706 list for the new staff
#  homes, his word 04:46 (off-time stays Sukhveer only):
#   /root/finance/lab_journey_web.py  bf5fcb6e (S1343) -> TO   (GET /finance/lab/api/reception_card -- the reception card's three
#                                                              counts; the module list v4: reception card, centre entry, DTH entry,
#                                                              morning list, home bookings). Needs S1343 first.
#   finance settings (never a login taken away): lab.balance.readers + shivani, alisha . lab.staff.logins + STAFF_ADD.txt's logins
#  [3/6] walk_s1345 18/18 (the old file red) + every earlier lab walk on the new file. Run after 10:05 IST (two earlier walks
#  check a night sample turning late at the lab's 10:00 morning time).
#  One line (keeps running if the window closes; its output also in /root/deploy/S1345_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1345kit && \cp -rp /root/deploy/repo/deploy_kits/S1345_LAB_RECEPTION_CARD /tmp/s1345kit && : > /root/deploy/S1345_install.log && (setsid nohup bash /tmp/s1345kit/install_S1345_LAB_RECEPTION_CARD.sh >> /root/deploy/S1345_install.log 2>&1 &) ; sleep 2 ; tail -f /root/deploy/S1345_install.log
# =============================================================================
set -u
KIT="S1345_LAB_RECEPTION_CARD"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
FILES="lab_journey_web.py"
FROM_lab_journey_web="bf5fcb6e"; J_PIN="6d6dc31d"
B_PIN="b0d604b6"; C_PIN="7e360819"; M_PIN="c56a5a6e"; R_PIN="f62a924a"; D_PIN="bc784a18"
WALK_MIN="${WALK_MIN:-18}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1345_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
from_of() { local v="FROM_${1%.py}"; echo "${!v}"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' -H "X-Finance-Cron: $TOK" "http://127.0.0.1:8106$1"; fi; }
labpost() { if [ -n "${LABPOST_CMD:-}" ]; then $LABPOST_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' -X POST -H 'Content-Type: application/json' --data '{}' "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in $FILES; do rm -f "$FIN/.$f.s1345"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1345.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$FPY" -W ignore -B "$KDIR/$1.py" "$2" "$3" "$KDIR/agent/lab_agent.py" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in $FILES; do [ "$(m5 "$KDIR/to/$f")" = "$(to_of finance/$f)" ] || { say "!! [1/6] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
n_to=0; for f in $FILES; do [ "$(m5 "$FIN/$f")" = "$(to_of finance/$f)" ] && n_to=$((n_to+1)); done
if [ "$n_to" = 1 ]; then say "$KIT: ALREADY INSTALLED."; exit 0; fi
HM=$(TZ=Asia/Kolkata date +%H%M)
if [ "${EARLY_OK:-0}" != 1 ] && [ "$((10#$HM))" -lt 1005 ]; then
  say "$KIT: it is $(TZ=Asia/Kolkata date '+%H:%M IST') -- run this line again after 10:05 IST (two earlier walks check a night sample turning late at the lab's 10:00 morning time). Nothing installed."; exit 0; fi
STAFF_ADD=$(tr -d ' \r\n' < "$KDIR/STAFF_ADD.txt" 2>/dev/null); [ -n "$STAFF_ADD" ] || STAFF_ADD="-"
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for f in $FILES; do
  [ "$(m5 "$FIN/$f" | cut -c1-8)" = "$(from_of $f)" ] || stop "!! [2/6] $FIN/$f is $(m5 "$FIN/$f" | cut -c1-8), not $(from_of $f) - STOP, nothing installed. Tell Claude."
  [ "$(m5 "$KDIR/was/$f")" = "$(m5 "$FIN/$f")" ] || stop "!! [2/6] the kit's was/$f is not the live file - nothing installed"; done
for p in "lab_bhawna.py $B_PIN" "lab_collect.py $C_PIN" "lab_masters_page.py $M_PIN" "lab_door.py $D_PIN" "lab_journey.py $J_PIN"; do set -- $p
  [ "$(m5 "$FIN/$1" | cut -c1-8)" = "$2" ] || stop "!! [2/6] $FIN/$1 is not at $2 - STOP, nothing installed. Tell Claude."; done
[ "$(m5 "$LAB/lab_reader.py" | cut -c1-8)" = "$R_PIN" ] || stop "!! [2/6] $LAB/lab_reader.py is not at $R_PIN (S1317) - STOP, nothing installed. Tell Claude."
TOK=$("$SYSTEMCTL" show -p Environment "$SVC" 2>/dev/null | tr ' ' '\n' | sed -n 's/^FINANCE_CRON_TOKEN=//p')
[ -n "$TOK" ] || [ -n "${DOOR_CMD:-}" ] || stop "!! [2/6] the finance service's cron token could not be read - nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/6] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" && \cp -p "$FIN"/lab_*.py "$SCR/live/" && \cp -p "$LAB/lab_reader.py" "$SCR/live/" && \cp -p "$KDIR"/to/*.py "$SCR/live/" || stop "!! [2/6] could not lay out the walk folder"
EARLIER="walk_s1342 walk_s1341 walk_s1338 walk_s1336 walk_s1334 walk_s1330 walk_s1329 walk_s1311 walk_s1304 walk_s1291 walk_s1293 walk_s1295 walk_s1297 walk_s1301 walk_s1302 walk_s1303 walk_s1312 walk_s1317"
for f in to/lab_journey_web.py agent/lab_agent.py walk_s1345.py settings_s1345.py $(for w in $EARLIER; do echo $w.py; done); do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
say "[2/6] lab_journey_web $FROM_lab_journey_web; lab_journey $J_PIN . lab_door $D_PIN . lab_bhawna $B_PIN . lab_collect $C_PIN . lab_masters_page $M_PIN . lab_reader $R_PIN (/root/labdata); finance $f0; the kit compiles"
W1=$(walk walk_s1345 "$KDIR/to" "$FIN"); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
W0=$(walk walk_s1345 "$KDIR/was" "$FIN" | tail -1)
case "$W0" in "WALK "*) a=${W0#WALK }; [ "${a%/*}" != "${a#*/}" ] || stop "!! [3/6] the walk is green on the OLD files too ($W0) - it proves nothing; nothing installed";; *) ;; esac
for RW in $EARLIER; do
  RR=$(walk $RW "$SCR/live" "$SCR/live" | tail -1)
  case "$RR" in "WALK "*) a=${RR#WALK }; [ "${a%/*}" = "${a#*/}" ] || stop "!! [3/6] the earlier walk $RW on the new files: $RR - nothing installed";; *) stop "!! [3/6] the earlier walk $RW did not finish: $RR - nothing installed";; esac
  say "      the earlier walk $RW on the new files: $RR"; done
say "[3/6] the walk through the real mount on a made-up lab.db: $R1 (the old files: $W0)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
PLACING=1
for f in $FILES; do
  cp -p "$FIN/$f" "$FIN/$f.bak_S1345_$(from_of $f)" || restore "the backup of $f"
  tmp="$FIN/.$f.s1345"
  { cat "$KDIR/to/$f" > "$tmp" && chmod --reference="$FIN/$f" "$tmp" && chown --reference="$FIN/$f" "$tmp" && mv -f "$tmp" "$FIN/$f"; } || restore "placing $f"
  [ "$(m5 "$FIN/$f")" = "$(to_of finance/$f)" ] || restore "the read back of $f"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(door /finance/lab/api/reception_card); d2=$(door /finance/lab/statement); d3=$(door /finance/lab/api/modules); d4=$(labpost /finance/api/lab/heartbeat)
[ "$d1$d2$d3" = 403403403 ] || restore "the pages answer $d1/$d2/$d3 to an unsigned caller (403 wanted)"
[ "$d4" = 401 ] || restore "the lab PC's door answers $d4 to an unsigned heartbeat (401 wanted)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|is not mounted|are not mounted|NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
say "[4/6] 1 file placed (backups .bak_S1345_*), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the pages mounted and closed to an unsigned caller; the lab PC's door refuses an unsigned heartbeat; the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] the finance settings (logins only ever added; the old values kept in $FIN/.s1345_settings_before.json for the undo):"
"$FPY" "$KDIR/settings_s1345.py" apply "$FIN/finance.db" "$FIN/.s1345_settings_before.json" "$STAFF_ADD" || restore "writing the settings"
say "      the card door reads only; Claude reads the module list and the card from your login"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1345.sh"
