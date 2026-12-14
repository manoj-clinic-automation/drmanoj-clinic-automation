#!/bin/bash
# =============================================================================
#  install_S1317_LAB_DTH_APART.sh . NK Pathology, session 701, 14-Dec-2026 -- his 07:45: the DTH laptop's feed must not
#  get mixed with the lab PC's on the server.
#   /root/finance/lab_door.py   3ea3b99c -> TO  one block: a DTH key's heartbeat to its own file (lab_heartbeat_dth.json);
#       no server jobs for it; a day's copies thinned per computer; a DTH copy kept starts its OWN reader (LAB_SOURCES=dthpc).
#   /root/labdata/lab_reader.py 2a280baf -> TO  one block: the NK pass reads lab PC copies only (as today); a dthpc pass
#       reads DTH copies only, into its own database /root/labdata/dth/lab.db (own lock, work, keep, health file).
#   /root/labdata/lab_keys.txt  + the DTH laptop's PUBLIC key, labelled dthpc. Its sending stays OFF until its own job.
#  [3/6] walk 7/7 (the old files 0/7) + the S1312 . S1311 . S1308 . S1304 . S1291 . S1293 . S1295 . S1297 . S1301 . S1302 .
#  S1303 walks on the new files + the control.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1317_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1317kit && \cp -rp /root/deploy/repo/deploy_kits/S1317_LAB_DTH_APART /tmp/s1317kit && : > /root/deploy/S1317_install.log && (setsid nohup bash /tmp/s1317kit/install_S1317_LAB_DTH_APART.sh >> /root/deploy/S1317_install.log 2>&1 &) ; sleep 2 ; tail -f /root/deploy/S1317_install.log
# =============================================================================
set -u
KIT="S1317_LAB_DTH_APART"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; RPY="${RPY:-/root/labdata/rvenv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
D_FROM="3ea3b99c"; R_FROM="2a280baf"; DTH_PUB="79250""80437abd9cc21dab6ee12ce257542adfd43c3a5feb0da92aa5fc420e01d"; C_PIN="7e360819"; J_PIN="9e6f7f54"; W_PIN="b1cb7646"; M_PIN="c56a5a6e"
WALK_MIN="${WALK_MIN:-7}"; CONTROL_MIN="${CONTROL_MIN:-8}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1317_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' -H "X-Finance-Cron: $TOK" "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN/.lab_door.py.s1317" "$LAB/.lab_reader.py.s1317"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" LAB="$LAB" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1317.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { # $1 kit file, $2 target, $3 pin name
  local tmp; tmp="$(dirname "$2")/.$1.s1317"
  { cat "$KDIR/to/$1" > "$tmp" && chmod --reference="$2" "$tmp" && chown --reference="$2" "$tmp" && mv -f "$tmp" "$2"; } || restore "placing $1"
  [ "$(m5 "$2")" = "$(to_of "$3")" ] || restore "the read back of $1"; }
walk() { # $1 walk, $2 folder -> its output
  (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$FPY" -W ignore -B "$KDIR/$1.py" "$2" "$FIN" 2>&1); }
walkA() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$FPY" -W ignore -B "$KDIR/$1.py" "$2" "$FIN" "$KDIR/agent/lab_agent.py" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/to/lab_door.py")" = "$(to_of finance/lab_door.py)" ] && [ "$(m5 "$KDIR/to/lab_reader.py")" = "$(to_of labdata/lab_reader.py)" ] \
  || { say "!! [1/6] the kit's files are not at their TO pins - nothing installed"; exit 1; }
if [ "$(m5 "$FIN/lab_door.py")" = "$(to_of finance/lab_door.py)" ] && [ "$(m5 "$LAB/lab_reader.py")" = "$(to_of labdata/lab_reader.py)" ]; then
  say "$KIT: ALREADY INSTALLED."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$FIN/lab_door.py" | cut -c1-8)" = "$D_FROM" ] || stop "!! [2/6] $FIN/lab_door.py is $(m5 "$FIN/lab_door.py" | cut -c1-8), not $D_FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$LAB/lab_reader.py" | cut -c1-8)" = "$R_FROM" ] || stop "!! [2/6] $LAB/lab_reader.py is $(m5 "$LAB/lab_reader.py" | cut -c1-8), not $R_FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/lab_door.py")" = "$(m5 "$FIN/lab_door.py")" ] && [ "$(m5 "$KDIR/was/lab_reader.py")" = "$(m5 "$LAB/lab_reader.py")" ] \
  || stop "!! [2/6] the kit's was/ files are not the live files - nothing installed"
for p in "lab_collect.py $C_PIN" "lab_journey.py $J_PIN" "lab_journey_web.py $W_PIN" "lab_masters_page.py $M_PIN"; do set -- $p
  [ "$(m5 "$FIN/$1" | cut -c1-8)" = "$2" ] || stop "!! [2/6] $FIN/$1 is not at $2 - STOP, nothing installed. Tell Claude."; done
[ -s "$LAB/lab.db" ] || stop "!! [2/6] $LAB/lab.db is not there - STOP, nothing installed. Tell Claude."
[ -x "$RPY" ] || stop "!! [2/6] the reader's python $RPY is not there - STOP, nothing installed. Tell Claude."
TOK=$("$SYSTEMCTL" show -p Environment "$SVC" 2>/dev/null | tr ' ' '\n' | sed -n 's/^FINANCE_CRON_TOKEN=//p')
[ -n "$TOK" ] || [ -n "${DOOR_CMD:-}" ] || stop "!! [2/6] the finance service's cron token could not be read - nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/6] finance answers $f0 before the install - nothing installed"
for f in to/lab_door.py to/lab_reader.py agent/lab_agent.py walk_s1317.py control_s1317.py walk_s1312.py walk_s1311.py walk_s1308.py walk_s1304.py walk_s1303.py walk_s1302.py walk_s1291.py walk_s1293.py walk_s1295.py walk_s1297.py walk_s1301.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
PYTHONPYCACHEPREFIX="$SCR/pyc" "$RPY" -W ignore -m py_compile "$KDIR/to/lab_reader.py" || stop "!! [2/6] lab_reader.py does not compile under the reader's python - nothing installed"
say "[2/6] lab_door.py at $D_FROM, lab_reader.py at $R_FROM; lab_collect $C_PIN . lab_journey $J_PIN . lab_journey_web $W_PIN . lab_masters_page $M_PIN; lab.db there; finance $f0; the kit compiles"
W1=$(walkA walk_s1317 "$KDIR/to"); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
W0=$(walkA walk_s1317 "$KDIR/was" | tail -1)
case "$W0" in "WALK "*) a=${W0#WALK }; [ "${a%/*}" != "${a#*/}" ] || stop "!! [3/6] the walk is green on the OLD files too ($W0) - it proves nothing; nothing installed";; *) ;; esac
RR=$(walkA walk_s1312 "$KDIR/to" | tail -1)
case "$RR" in "WALK "*) a=${RR#WALK }; [ "${a%/*}" = "${a#*/}" ] || stop "!! [3/6] the earlier walk walk_s1312 on the new files: $RR - nothing installed";; *) stop "!! [3/6] the earlier walk walk_s1312 did not finish: $RR - nothing installed";; esac
say "      the earlier walk walk_s1312 on the new files: $RR"
for RW in walk_s1311 walk_s1308 walk_s1304 walk_s1291 walk_s1293 walk_s1295 walk_s1297 walk_s1301 walk_s1302 walk_s1303; do
  RR=$(walk $RW "$KDIR/to" | tail -1)
  case "$RR" in "WALK "*) a=${RR#WALK }; [ "${a%/*}" = "${a#*/}" ] || stop "!! [3/6] the earlier walk $RW on the new files: $RR - nothing installed";; *) stop "!! [3/6] the earlier walk $RW did not finish: $RR - nothing installed";; esac
  say "      the earlier walk $RW on the new files: $RR"; done
C1=$(cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 1800 "$FPY" -W ignore -B "$KDIR/control_s1317.py" "$KDIR/to" "$FIN" "$KDIR/agent/lab_agent.py" 2>&1); RC=$(echo "$C1" | tail -1)
case "$RC" in "CONTROL "*) a=${RC#CONTROL }; a=${a% red}; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$CONTROL_MIN" ] || { echo "$C1" | grep -v "^RED " | head -6; stop "!! [3/6] the control: $RC - nothing installed"; };;
  *) echo "$C1" | tail -3 | cut -c1-220; stop "!! [3/6] the control did not finish - nothing installed";; esac
say "[3/6] the walk through the real mount and the reader on a made-up lab.db: $R1 (the old files: $W0); the control: ${RC#CONTROL }"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$FIN/lab_door.py" "$FIN/lab_door.py.bak_S1317_$D_FROM" || restore "the backup of lab_door.py"
cp -p "$LAB/lab_reader.py" "$LAB/lab_reader.py.bak_S1317_$R_FROM" || restore "the backup of lab_reader.py"
cp -p "$LAB/lab_keys.txt" "$LAB/lab_keys.txt.bak_S1317" || restore "the backup of lab_keys.txt"
mkdir -p "$LAB/dth" && chmod 700 "$LAB/dth" || restore "making $LAB/dth"
place lab_reader.py "$LAB/lab_reader.py" labdata/lab_reader.py
place lab_door.py "$FIN/lab_door.py" finance/lab_door.py
grep -qi "^$DTH_PUB" "$LAB/lab_keys.txt" || printf '%s  dthpc (the DTH laptop, enrolled %s by S1317)\n' "$DTH_PUB" "$STAMP" >> "$LAB/lab_keys.txt" || restore "enrolling the DTH key"
[ "$(grep -ci "^$DTH_PUB  *dthpc" "$LAB/lab_keys.txt")" = 1 ] || restore "the DTH key's line read back"
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(door /finance/lab/c/stamp); d2=$(door /finance/lab/c); d3=$(door /finance/lab/desk); d4=$(door /finance/lab/r)
[ "$d1$d2$d3$d4" = 403403403403 ] || restore "the pages answer $d1/$d2/$d3/$d4 to an unsigned caller (403 wanted)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|is not mounted|are not mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
say "[4/6] lab_reader.py and lab_door.py placed, the DTH laptop's public key enrolled as dthpc (backups .bak_S1317_*), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the pages mounted; the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
rr=$(cd "$LAB" && TZ=Asia/Kolkata timeout 60 env -u LAB_SOURCES -u LAB_DB "$RPY" -B -c "import lab_reader as R; print(R.SOURCES_RULE, R.SOURCES, R.DB)" 2>&1 | tail -1)
[ "$rr" = "S1317 ('labpc',) $LAB/lab.db" ] || restore "the NK reader under its own python says: $(echo "$rr" | cut -c1-140)"
rd=$(cd "$LAB" && TZ=Asia/Kolkata timeout 60 env -u LAB_DB LAB_SOURCES=dthpc "$RPY" -B -c "import lab_reader as R; print(R.SOURCES, R.DB, R.HEALTH)" 2>&1 | tail -1)
[ "$rd" = "('dthpc',) $LAB/dth/lab.db $LAB/dth/reader_health.json" ] || restore "the DTH reader under its own python says: $(echo "$rd" | cut -c1-140)"
say "[5/6] the NK reader reads lab PC copies into $LAB/lab.db; a DTH pass reads DTH copies into $LAB/dth/lab.db only"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1317.sh"
