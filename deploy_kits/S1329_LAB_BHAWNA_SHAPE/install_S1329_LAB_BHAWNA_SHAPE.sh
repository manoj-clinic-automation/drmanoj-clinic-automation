#!/bin/bash
# =============================================================================
#  install_S1329_LAB_BHAWNA_SHAPE.sh . NK Pathology, session 702, 14-Dec-2026 -- F-2162 (his 'ok' 12:52, his word 12:45).
#   /root/finance/lab_bhawna.py d755ef5f -> TO : /finance/lab/api/bhawna_home in the parent's exact shape (her home's lab
#       tile then shows the lab instead of 'Lab data coming'); samples of the last 3 days not yet reported carried onto
#       her list (long tests -- culture, FNAC, Pap, biopsy -- up to 30 days, his word 13:00); NK's own 'Portal home' bar removed. Nothing else changes.
#  [3/6] walk_s1329 7/7 (the old file red) + the S1311 . S1304 . S1291 . S1293 . S1295 . S1297 . S1301 . S1302 . S1303
#  walks on the new file.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1329_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1329kit && \cp -rp /root/deploy/repo/deploy_kits/S1329_LAB_BHAWNA_SHAPE /tmp/s1329kit && : > /root/deploy/S1329_install.log && (setsid nohup bash /tmp/s1329kit/install_S1329_LAB_BHAWNA_SHAPE.sh >> /root/deploy/S1329_install.log 2>&1 &) ; sleep 2 ; tail -f /root/deploy/S1329_install.log
#  RE-PLACED 13:3x: the first run stopped at [4/6] and put everything back -- its closed-door check called without the
#  finance cron header (302 from the login, not the 403 it wants). The header is back, as S1322 had it.
# =============================================================================
set -u
KIT="S1329_LAB_BHAWNA_SHAPE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; FPY="${FPY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
B_FROM="d755ef5f"; D_PIN="703205fd"; C_PIN="7e360819"; J_PIN="9e6f7f54"; W_PIN="b1cb7646"; M_PIN="c56a5a6e"
WALK_MIN="${WALK_MIN:-7}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1329_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' -H "X-Finance-Cron: $TOK" "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN/.lab_bhawna.py.s1329"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1329.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$FPY" -W ignore -B "$KDIR/$1.py" "$2" "$FIN" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/to/lab_bhawna.py")" = "$(to_of finance/lab_bhawna.py)" ] || { say "!! [1/6] the kit's file is not at its TO pin - nothing installed"; exit 1; }
if [ "$(m5 "$FIN/lab_bhawna.py")" = "$(to_of finance/lab_bhawna.py)" ]; then say "$KIT: ALREADY INSTALLED."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$FIN/lab_bhawna.py" | cut -c1-8)" = "$B_FROM" ] || stop "!! [2/6] $FIN/lab_bhawna.py is $(m5 "$FIN/lab_bhawna.py" | cut -c1-8), not $B_FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/lab_bhawna.py")" = "$(m5 "$FIN/lab_bhawna.py")" ] || stop "!! [2/6] the kit's was/lab_bhawna.py is not the live file - nothing installed"
for p in "lab_door.py $D_PIN" "lab_collect.py $C_PIN" "lab_journey.py $J_PIN" "lab_journey_web.py $W_PIN" "lab_masters_page.py $M_PIN"; do set -- $p
  [ "$(m5 "$FIN/$1" | cut -c1-8)" = "$2" ] || stop "!! [2/6] $FIN/$1 is not at $2 - STOP, nothing installed. Tell Claude."; done
TOK=$("$SYSTEMCTL" show -p Environment "$SVC" 2>/dev/null | tr ' ' '\n' | sed -n 's/^FINANCE_CRON_TOKEN=//p')
[ -n "$TOK" ] || [ -n "${DOOR_CMD:-}" ] || stop "!! [2/6] the finance service's cron token could not be read - nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/6] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" && \cp -p "$KDIR"/to/*.py "$SCR/live/" || stop "!! [2/6] could not lay out the walk folder"
for f in to/lab_bhawna.py walk_s1329.py walk_s1311.py walk_s1304.py walk_s1291.py walk_s1293.py walk_s1295.py walk_s1297.py walk_s1301.py walk_s1302.py walk_s1303.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
say "[2/6] lab_bhawna.py at $B_FROM; lab_door $D_PIN . lab_collect $C_PIN . lab_journey $J_PIN . lab_journey_web $W_PIN . lab_masters_page $M_PIN; finance $f0; the kit compiles"
W1=$(walk walk_s1329 "$KDIR/to"); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
W0=$(walk walk_s1329 "$KDIR/was" | tail -1)
case "$W0" in "WALK "*) a=${W0#WALK }; [ "${a%/*}" != "${a#*/}" ] || stop "!! [3/6] the walk is green on the OLD file too ($W0) - it proves nothing; nothing installed";; *) ;; esac
for RW in walk_s1311 walk_s1304 walk_s1291 walk_s1293 walk_s1295 walk_s1297 walk_s1301 walk_s1302 walk_s1303; do
  RR=$(walk $RW "$SCR/live" | tail -1)
  case "$RR" in "WALK "*) a=${RR#WALK }; [ "${a%/*}" = "${a#*/}" ] || stop "!! [3/6] the earlier walk $RW on the new file: $RR - nothing installed";; *) stop "!! [3/6] the earlier walk $RW did not finish: $RR - nothing installed";; esac
  say "      the earlier walk $RW on the new file: $RR"; done
say "[3/6] the walk through the real mount on a made-up lab.db: $R1 (the old file: $W0)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$FIN/lab_bhawna.py" "$FIN/lab_bhawna.py.bak_S1329_$B_FROM" || restore "the backup of lab_bhawna.py"
tmp="$FIN/.lab_bhawna.py.s1329"
{ cat "$KDIR/to/lab_bhawna.py" > "$tmp" && chmod --reference="$FIN/lab_bhawna.py" "$tmp" && chown --reference="$FIN/lab_bhawna.py" "$tmp" && mv -f "$tmp" "$FIN/lab_bhawna.py"; } || restore "placing lab_bhawna.py"
[ "$(m5 "$FIN/lab_bhawna.py")" = "$(to_of finance/lab_bhawna.py)" ] || restore "the read back of lab_bhawna.py"
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(door /finance/lab/api/bhawna_home); d2=$(door /finance/lab/report); d3=$(door /finance/lab/desk)
[ "$d1$d2$d3" = 403403403 ] || restore "the pages answer $d1/$d2/$d3 to an unsigned caller (403 wanted)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|is not mounted|are not mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
say "[4/6] lab_bhawna.py placed (backup .bak_S1329_$B_FROM), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the feed mounted and closed to an unsigned caller; the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] nothing to read on the live data here: Claude reads her tile from your login"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1329.sh"
