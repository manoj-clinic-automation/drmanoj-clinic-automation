#!/bin/bash
# =============================================================================
#  install_S1571_OTHERDOC_READ.sh · kit S1571 (23-Dec-2026, Scan App session 763) · his 'Proceed' 18:50 IST
#   NEW /root/assetapp/otherdoc_read.py + /root/assetapp/asset_register.py 172539ef -> ONE appended block (rebuilt here from the
#   box's own bytes) + ONE crontab line '# S1571_OTHERDOC_READ' (every 10 minutes). A bill scanned on Other document is checked on
#   this server (local text reading, nothing sent), read like a bill, and from a known supplier moved to that supplier's lane.
#   Switch odr.on (the Switches card), ON when absent.
#  (DRY=1 before bash: NOTHING written.)
# =============================================================================
set -u
KIT="S1571_OTHERDOC_READ"
FROM_AR="172539effc678b03bf9e943aac35c2dd"; TO_AR="c9e52f546be205380f57419634baea27"; TO_OD="1ceca058ddf7a7932194c40dcb18c732"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; OPY="${OPY:-/root/xray_ocr/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; CRONTAB="${CRONTAB:-crontab}"
AR="$ROOT/assetapp/asset_register.py"; OD="$ROOT/assetapp/otherdoc_read.py"
MARK="# S1571_OTHERDOC_READ"
CRON_LINE="*/10 * * * * sleep 137; [ -e /root/finance/_off/ALL_OFF ] || (cd $ROOT/assetapp && flock -n /tmp/s1571_odr.lock timeout 540 $APY -B otherdoc_read.py tick >> $ROOT/assetapp/otherdoc_read.log 2>&1) $MARK"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1571_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
BAK="$AR.bak_S1571_${FROM_AR:0:8}"; STG="$ROOT/assetapp/.asset_register.py.s1571"; STG2="$ROOT/assetapp/.otherdoc_read.py.s1571"
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$STG" "$STG2"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
walk() { apy "$KDIR/walk_s1571.py" --live "$ROOT/assetapp" --files "$SCR/to" --mode "$1"; }
cron_off() { local T="$SCR/cron.off"; "$CRONTAB" -l 2>/dev/null | grep -vF "$MARK" > "$T"; "$CRONTAB" - < "$T"; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BAK" ] && \cp -p "$BAK" "$AR"; [ -f "$OD" ] && mv -f "$OD" "$OD.removed_$STAMP"; cron_off; "$SYSTEMCTL" restart "$ASVC" || true
  say "   asset_register.py $(m5 "$AR" | cut -c1-8) (expected ${FROM_AR:0:8}); the crontab line taken out; scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/otherdoc_read.py")" = "$TO_OD" ] || { say "!! [1/5] the kit's otherdoc_read.py is not at its pin - nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
LIVE=$(m5 "$AR")
if [ "$LIVE" = "$TO_AR" ] && [ "$(m5 "$OD")" = "$TO_OD" ] && "$CRONTAB" -l 2>/dev/null | grep -qF "$MARK"; then
  say "$KIT: ALREADY INSTALLED (asset_register.py ${TO_AR:0:8}, otherdoc_read.py ${TO_OD:0:8}, the crontab line)"; exit 0; fi
[ "$LIVE" = "$FROM_AR" ] || stop "!! [1/5] $AR is ${LIVE:0:8}, expected ${FROM_AR:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."
[ -e "$OD" ] && stop "!! [1/5] $OD already exists ($(m5 "$OD" | cut -c1-8)) - STOP, nothing installed. Tell Claude."
"$CRONTAB" -l 2>/dev/null | grep -qF "$MARK" && stop "!! [1/5] the crontab already has a line '$MARK' - STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to"
apy "$KDIR/make_s1571.py" "$AR" "$KDIR/block_s1571.py" "$SCR/to/asset_register.py" | grep -q "^MADE $TO_AR" \
  || stop "!! [2/5] the rebuild from the box's own asset_register.py does not give the kit's pin - nothing installed"
\cp -p "$KDIR/otherdoc_read.py" "$SCR/to/otherdoc_read.py"
for f in "$SCR/to/asset_register.py" "$SCR/to/otherdoc_read.py" "$KDIR/walk_s1571.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/5] $(basename "$f") does not compile - nothing installed"; done
[ -x "$OPY" ] || stop "!! [2/5] the server's text reader $OPY is not there - nothing installed. Tell Claude."
ST=$(cd /tmp && TMPDIR="$SCR" timeout 300 "$OPY" -B "$SCR/to/otherdoc_read.py" selftest 2>&1 | tail -1)
case "$ST" in "SELFTEST OK"*) ;; *) stop "!! [2/5] this server could not read a made-up bill ($ST) - nothing installed. Send a photo of this screen to Claude.";; esac
say "[2/5] asset_register.py ${LIVE:0:8}: the kit's file rebuilt from the box's own bytes; everything compiles; $ST"
WK=$(walk kit); FK=$(echo "$WK" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FK:-x}" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/5] the walk with the new files: ${FK:-?} red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(walk control | awk '/^FAILS /{print $2}' | tail -1)
[ "${FO:-0}" -ge 5 ] || stop "!! [3/5] the control (the old asset_register.py) fails ${FO:-?} (at least 5 expected) - nothing installed"
say "[3/5] the walk on the real app: $(echo "$WK" | awk '/^FAILS /{print $4}' | tail -1) green with the new files; the old file (the control) red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/5] before the install scan app healthz $a0 - nothing installed"
{ \cp -p "$AR" "$BAK" && [ "$(m5 "$BAK")" = "$FROM_AR" ]; } || stop "!! [4/5] could not write the backup of asset_register.py - nothing placed"
PLACING=1
{ cat "$KDIR/otherdoc_read.py" > "$STG2" && chmod --reference="$AR" "$STG2" 2>/dev/null; chown --reference="$AR" "$STG2" 2>/dev/null; [ "$(m5 "$STG2")" = "$TO_OD" ]; } || restore "staging otherdoc_read.py"
{ cat "$SCR/to/asset_register.py" > "$STG" && chmod --reference="$AR" "$STG" 2>/dev/null; chown --reference="$AR" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$TO_AR" ]; } || restore "staging asset_register.py"
mv -f "$STG2" "$OD" && [ "$(m5 "$OD")" = "$TO_OD" ] || restore "the read back of otherdoc_read.py"
mv -f "$STG" "$AR" && [ "$(m5 "$AR")" = "$TO_AR" ] || restore "the read back of asset_register.py"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|S1571" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
CT="$SCR/cron.new"; NB=$("$CRONTAB" -l 2>/dev/null | grep -c .); { "$CRONTAB" -l 2>/dev/null; echo "$CRON_LINE"; } > "$CT"
[ "$(grep -c . "$CT")" = "$((NB + 1))" ] && "$CRONTAB" - < "$CT" && [ "$("$CRONTAB" -l 2>/dev/null | grep -cF "$MARK")" = 1 ] \
  && [ "$("$CRONTAB" -l 2>/dev/null | grep -c .)" = "$((NB + 1))" ] || restore "the crontab line"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
SH=$(cd "$ROOT/assetapp" && TMPDIR="$SCR" timeout 400 "$APY" -B otherdoc_read.py show 2>&1 | grep -E "would be|cannot|bill" | head -6)
say "[4/5] otherdoc_read.py ${TO_OD:0:8} and asset_register.py ${TO_AR:0:8} placed (backup $BAK); $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the log clean; the crontab line in (every 10 minutes)"
[ -n "$SH" ] && { say "   what the first run will do (nothing written yet):"; echo "$SH" | sed 's/^/     /' | cut -c1-160; }
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Switch odr.on on the Switches card (ON). Undo: bash $KDIR/undo_s1571.sh"
