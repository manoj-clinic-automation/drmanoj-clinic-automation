#!/bin/bash
# =============================================================================
#  install_S1581_OT_CASES.sh · kit S1581 (23-Dec-2026, Scan App session 763) · Round 2 of the OT store (the OT sequence, step 5)
#   NEW /root/assetapp/ot_cases.py (a case on every 'used' and every kit given, by clinic ID; the DTH pharmacy borrow and its
#   settling; his open list) + /root/assetapp/asset_register.py 46617e65 -> ONE appended block (rebuilt here from the box's own
#   bytes). Needs S1581 installed first. Staff screens OFF until the switch ots.case is turned on. The clinic's patient master
#   (/root/finance/finance.db) is only read, never written.
#  (DRY=1 before bash: NOTHING written.)
# =============================================================================
set -u
KIT="S1581_OT_CASES"
FROM_AR="46617e65930298e1ffd808a8800749c8"; TO_AR="bc562dd48f462f451d7b61bd16ccb95a"; TO_OT="9fd491073836deb694bd595dc5f1eaac"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AR="$ROOT/assetapp/asset_register.py"; OT="$ROOT/assetapp/ot_cases.py"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-1}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1581_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
BAK="$AR.bak_S1581_${FROM_AR:0:8}"; STG="$ROOT/assetapp/.asset_register.py.s1581"; STG2="$ROOT/assetapp/.ot_cases.py.s1581"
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
walk() { apy "$KDIR/walk_s1581.py" --live "$ROOT/assetapp" --files "$1" --mode "$2"; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BAK" ] && \cp -p "$BAK" "$AR"; [ -f "$OT" ] && mv -f "$OT" "$OT.removed_$STAMP"; "$SYSTEMCTL" restart "$ASVC" || true
  say "   asset_register.py $(m5 "$AR" | cut -c1-8) (expected ${FROM_AR:0:8}); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/ot_cases.py")" = "$TO_OT" ] || { say "!! [1/5] the kit's ot_cases.py is not at its pin - nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
LIVE=$(m5 "$AR")
if [ "$LIVE" = "$TO_AR" ] && [ "$(m5 "$OT")" = "$TO_OT" ]; then say "$KIT: ALREADY INSTALLED (asset_register.py ${TO_AR:0:8}, ot_cases.py ${TO_OT:0:8})"; exit 0; fi
[ "$LIVE" = "fe81dcc9e19ef8756711923e9859844a" ] && stop "!! [1/5] S1577 (the OT store linked to the master list) is not installed yet - install it first, then this one. Nothing installed."
[ "$LIVE" = "$FROM_AR" ] || stop "!! [1/5] $AR is ${LIVE:0:8}, expected ${FROM_AR:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."
[ -e "$OT" ] && stop "!! [1/5] $OT already exists ($(m5 "$OT" | cut -c1-8)) - STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to"
apy "$KDIR/make_s1581.py" "$AR" "$KDIR/block_s1581.py" "$SCR/to/asset_register.py" | grep -q "^MADE $TO_AR" \
  || stop "!! [2/5] the rebuild from the box's own asset_register.py does not give the kit's pin - nothing installed"
\cp -p "$KDIR/ot_cases.py" "$SCR/to/ot_cases.py"
for f in "$SCR/to/asset_register.py" "$SCR/to/ot_cases.py" "$KDIR/walk_s1581.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/5] $(basename "$f") does not compile - nothing installed"; done
say "[2/5] asset_register.py ${LIVE:0:8}: the kit's file rebuilt from the box's own bytes; everything compiles"
WK=$(walk "$SCR/to" kit); FK=$(echo "$WK" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FK:-x}" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/5] the walk with the new files: ${FK:-?} red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(walk "$SCR/to" control | awk '/^FAILS /{print $2}' | tail -1)
[ "${FO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/5] the control (the old files) fails ${FO:-?} (at least $CONTROL_RED_MIN expected) - nothing installed"
say "[3/5] the walk on the real app: $(echo "$WK" | awk '/^FAILS /{print $4}' | tail -1) green with the new files; the old files (the control) red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/5] before the install scan app healthz $a0 - nothing installed"
{ \cp -p "$AR" "$BAK" && [ "$(m5 "$BAK")" = "$FROM_AR" ]; } || stop "!! [4/5] could not write the backup of asset_register.py - nothing placed"
PLACING=1
{ cat "$KDIR/ot_cases.py" > "$STG2" && chmod --reference="$AR" "$STG2" 2>/dev/null; chown --reference="$AR" "$STG2" 2>/dev/null; [ "$(m5 "$STG2")" = "$TO_OT" ]; } || restore "staging ot_cases.py"
{ cat "$SCR/to/asset_register.py" > "$STG" && chmod --reference="$AR" "$STG" 2>/dev/null; chown --reference="$AR" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$TO_AR" ]; } || restore "staging asset_register.py"
mv -f "$STG2" "$OT" && [ "$(m5 "$OT")" = "$TO_OT" ] || restore "the read back of ot_cases.py"
mv -f "$STG" "$AR" && [ "$(m5 "$AR")" = "$TO_AR" ] || restore "the read back of asset_register.py"
EN=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B -c "import ot_cases as s; print('loads:', s.VERSION)" 2>&1 | tail -1)
[ "$EN" = "loads: S1581" ] || restore "the new file does not load: $EN"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /ot/store/api/dth_open); case "$o2" in 302|401|403) ;; *) restore "/ot/store/api/dth_open answered $o2 after the restart";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|NOT opened|Traceback|S1581" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[4/5] ot_cases.py ${TO_OT:0:8} and asset_register.py ${TO_AR:0:8} placed (backup $BAK); $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, /ot/store/api/dth_open $o2, the log clean"
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). You have the case box, the DTH borrow and its list now; the team gets them when you turn on 'OT cases and the DTH borrow' (the Switches card). Undo: bash $KDIR/undo_s1581.sh"
