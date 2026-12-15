#!/bin/bash
# =============================================================================
#  install_S1396_ENVELOPE_LOT_500.sh · kit S1396 (15-Dec-2026, Scan App session 713) · his word 20:46 IST: "a lot is 500 envelopes"
#   /root/assetapp/stationery.py  5747310e (S1371) -> TO: ONE appended block (the lot 250 -> 500), rebuilt here from the box's own bytes.
#   /root/finance/xray_order.py   c45b88b2 (S1365) -> TO: ONE word in the sentence on his X-ray Today card (planned_S711_xray).
#  No data step. Both services restarted. (DRY=1 before bash: NOTHING written.) The one line is in README.md.
# =============================================================================
set -u
KIT="S1396_ENVELOPE_LOT_500"
FROM="5747310ebd962242b44105998bf58d80"; TO="ff8f3bdd610df9c35222f8c50c1f7959"
XFROM="c45b88b25ec8623f5bde0d7da0293636"; XTO="2935906794f3e5030e1df8b79ce9d007"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FSVC="${FSVC:-clinic-finance}"; F_PORT="${F_PORT:-8106}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
LF="$ROOT/assetapp/stationery.py"; XF="$ROOT/finance/xray_order.py"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-4}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1396_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
BAK="$LF.bak_S1396_${FROM:0:8}"; STG="$ROOT/assetapp/.stationery.py.s1396"
XBAK="$XF.bak_S1396_${XFROM:0:8}"; XSTG="$ROOT/finance/.xray_order.py.s1396"
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$STG" "$XSTG"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
walk() { apy "$KDIR/walk_s1396.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$1" --mode "$2"; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BAK" ] && \cp -p "$BAK" "$LF"; [ -f "$XBAK" ] && \cp -p "$XBAK" "$XF"
  "$SYSTEMCTL" restart "$ASVC" || true; "$SYSTEMCTL" restart "$FSVC" || true
  say "   stationery.py $(m5 "$LF" | cut -c1-8) (expected ${FROM:0:8}); xray_order.py $(m5 "$XF" | cut -c1-8) (expected ${XFROM:0:8}); scan app $(wait200 "$A_PORT" /healthz); finance $(wait200 "$F_PORT" /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/stationery.py")" = "$TO" ] && [ "$(m5 "$KDIR/xray_order.py")" = "$XTO" ] || { say "!! [1/5] the kit's files are not at their TO pins - nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
LIVE=$(m5 "$LF"); XLIVE=$(m5 "$XF")
[ "$LIVE" = "$TO" ] && [ "$XLIVE" = "$XTO" ] && { say "$KIT: ALREADY INSTALLED (stationery.py ${TO:0:8}, xray_order.py ${XTO:0:8})"; exit 0; }
[ "$XLIVE" = "$XFROM" ] || stop "!! [1/5] $XF is ${XLIVE:0:8}, expected ${XFROM:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."
[ "$LIVE" = "$FROM" ] || stop "!! [1/5] $LF is ${LIVE:0:8}, expected ${FROM:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/from" "$SCR/to"
\cp -p "$LF" "$XF" "$SCR/from/" && apy "$KDIR/make_s1396.py" "$SCR/from" "$KDIR/block_s1396.py" "$SCR/to" | grep -q "^MADE stationery.py $TO" \
  && cmp -s "$SCR/to/stationery.py" "$KDIR/stationery.py" && cmp -s "$SCR/to/xray_order.py" "$KDIR/xray_order.py" || stop "!! [2/5] the rebuild from the box's own files does not match the kit's - nothing installed"
for f in "$SCR/to/stationery.py" "$SCR/to/xray_order.py" "$KDIR/walk_s1396.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/5] $(basename "$f") does not compile - nothing installed"; done
say "[2/5] stationery.py ${LIVE:0:8}, xray_order.py ${XLIVE:0:8}: the kit's files rebuilt from the box's own bytes and equal; everything compiles"
WK=$(walk "$SCR/to" kit); FK=$(echo "$WK" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FK:-x}" = 0 ] || { echo "$WK" | grep -E "^RED|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/5] the walk with the new files: ${FK:-?} red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(walk "$SCR/from" control | awk '/^FAILS /{print $2}' | tail -1)
[ "${FO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/5] the control (the old files) fails ${FO:-?} (at least $CONTROL_RED_MIN expected) - nothing installed"
say "[3/5] the walk on the real app: $(echo "$WK" | awk '/^FAILS /{print $4}' | tail -1) green with the new files; the old files (the control) $FO red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/5] before the install scan app healthz $a0 - nothing installed"
f0=$(hz "$F_PORT" /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/5] before the install finance healthz $f0 - nothing installed"
{ \cp -p "$LF" "$BAK" && [ "$(m5 "$BAK")" = "$FROM" ]; } && \cp -p "$XF" "$XBAK" && [ "$(m5 "$XBAK")" = "$XFROM" ] || stop "!! [4/5] could not write the backups - nothing placed"
PLACING=1
put() { cat "$1" > "$2" && chmod --reference="$3" "$2" 2>/dev/null; chown --reference="$3" "$2" 2>/dev/null; [ "$(m5 "$2")" = "$4" ] && mv -f "$2" "$3" && [ "$(m5 "$3")" = "$4" ]; }
put "$KDIR/stationery.py" "$STG" "$LF" "$TO" || restore "placing stationery.py"
put "$KDIR/xray_order.py" "$XSTG" "$XF" "$XTO" || restore "placing xray_order.py"
EN=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B -c "import stationery as s; print('loads:', s.S1396, s.ENV_PRINT_S1364)" 2>&1 | tail -1)
[ "$EN" = "loads: S1396 500" ] || restore "the new stationery.py does not load: $EN"
XN=$(cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -W ignore -B -c "import ast; ast.parse(open('xray_order.py', encoding='utf-8').read()); print('reads')" 2>&1 | tail -1)
[ "$XN" = "reads" ] || restore "the new xray_order.py: $XN"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"; "$SYSTEMCTL" restart "$FSVC" || restore "the restart of $FSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
c3=$(wait200 "$F_PORT" /finance/healthz); [ "$c3" = 200 ] || restore "finance healthz $c3 after the restart"
sleep "${NAP:-3}"; bad=$(alog | grep -E "stationery:? .*(NOT |not mounted)|stationery S1(364|371)|xray_(order|film|place) NOT mounted|S1396" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[4/5] stationery.py ${TO:0:8} and xray_order.py ${XTO:0:8} placed (backups $BAK, $XBAK); both services restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2 / $c3, the log clean"
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1396.sh"
