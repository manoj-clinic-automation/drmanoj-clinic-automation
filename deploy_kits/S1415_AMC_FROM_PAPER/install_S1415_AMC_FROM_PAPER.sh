#!/bin/bash
# =============================================================================
#  install_S1415_AMC_FROM_PAPER.sh · kit S1415 (16-Dec-2026, Scan App session 713) · his "Fix both" 15:00 IST (B-0448)
#   /root/assetapp/asset_machine.py  542e2649 -> TO and /root/assetapp/rm.py 8b38092a (S1372) -> TO: ONE appended block each, rebuilt
#  here from the box's own bytes. No data step. The scan app restarted. (DRY=1 before bash: NOTHING written.) The one line: README.md.
# =============================================================================
set -u
KIT="S1415_AMC_FROM_PAPER"
FROM="542e2649188d0d95257aaebc27c0aa54"; TO="52d1058671fcdb15060745b224c99279"
XFROM="8b38092a51f5cf3bf87a3596d5a533d5"; XTO="5e1a4714563ed80710ee567a40a4ee88"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LF="$ROOT/assetapp/asset_machine.py"; XF="$ROOT/assetapp/rm.py"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-4}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1415_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
BAK="$LF.bak_S1415_${FROM:0:8}"; STG="$ROOT/assetapp/.asset_machine.py.s1415"
XBAK="$XF.bak_S1415_${XFROM:0:8}"; XSTG="$ROOT/assetapp/.rm.py.s1415"
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$STG" "$XSTG"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
walk() { apy "$KDIR/walk_s1415.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$1" --mode "$2"; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BAK" ] && \cp -p "$BAK" "$LF"; [ -f "$XBAK" ] && \cp -p "$XBAK" "$XF"
  "$SYSTEMCTL" restart "$ASVC" || true
  say "   asset_machine.py $(m5 "$LF" | cut -c1-8) (expected ${FROM:0:8}); rm.py $(m5 "$XF" | cut -c1-8) (expected ${XFROM:0:8}); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/asset_machine.py")" = "$TO" ] && [ "$(m5 "$KDIR/rm.py")" = "$XTO" ] || { say "!! [1/5] the kit's files are not at their TO pins - nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
LIVE=$(m5 "$LF"); XLIVE=$(m5 "$XF")
[ "$LIVE" = "$TO" ] && [ "$XLIVE" = "$XTO" ] && { say "$KIT: ALREADY INSTALLED (asset_machine.py ${TO:0:8}, rm.py ${XTO:0:8})"; exit 0; }
[ "$XLIVE" = "$XFROM" ] || stop "!! [1/5] $XF is ${XLIVE:0:8}, expected ${XFROM:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."
[ "$LIVE" = "$FROM" ] || stop "!! [1/5] $LF is ${LIVE:0:8}, expected ${FROM:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/from" "$SCR/to"
\cp -p "$LF" "$XF" "$SCR/from/" && apy "$KDIR/make_s1415.py" "$SCR/from" "$KDIR" "$SCR/to" | grep -q "^MADE asset_machine.py $TO" \
  && cmp -s "$SCR/to/asset_machine.py" "$KDIR/asset_machine.py" && cmp -s "$SCR/to/rm.py" "$KDIR/rm.py" || stop "!! [2/5] the rebuild from the box's own files does not match the kit's - nothing installed"
for f in "$SCR/to/asset_machine.py" "$SCR/to/rm.py" "$KDIR/walk_s1415.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/5] $(basename "$f") does not compile - nothing installed"; done
say "[2/5] asset_machine.py ${LIVE:0:8}, rm.py ${XLIVE:0:8}: the kit's files rebuilt from the box's own bytes and equal; everything compiles"
WK=$(walk "$SCR/to" kit); FK=$(echo "$WK" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FK:-x}" = 0 ] || { echo "$WK" | grep -E "^RED|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/5] the walk with the new files: ${FK:-?} red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(walk "$SCR/from" control | awk '/^FAILS /{print $2}' | tail -1)
[ "${FO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/5] the control (the old files) fails ${FO:-?} (at least $CONTROL_RED_MIN expected) - nothing installed"
say "[3/5] the walk on the real app: $(echo "$WK" | awk '/^FAILS /{print $4}' | tail -1) green with the new files; the old files (the control) $FO red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/5] before the install scan app healthz $a0 - nothing installed"
{ \cp -p "$LF" "$BAK" && [ "$(m5 "$BAK")" = "$FROM" ]; } && \cp -p "$XF" "$XBAK" && [ "$(m5 "$XBAK")" = "$XFROM" ] || stop "!! [4/5] could not write the backups - nothing placed"
PLACING=1
put() { cat "$1" > "$2" && chmod --reference="$3" "$2" 2>/dev/null; chown --reference="$3" "$2" 2>/dev/null; [ "$(m5 "$2")" = "$4" ] && mv -f "$2" "$3" && [ "$(m5 "$3")" = "$4" ]; }
put "$KDIR/asset_machine.py" "$STG" "$LF" "$TO" || restore "placing asset_machine.py"
put "$KDIR/rm.py" "$XSTG" "$XF" "$XTO" || restore "placing rm.py"
EN=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B -c "import asset_machine as s, rm; print('loads:', s.K_S1415, rm.K21)" 2>&1 | tail -1)
[ "$EN" = "loads: S1415 S1415" ] || restore "the new files do not load: $EN"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|NOT opened|Traceback|S1415" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[4/5] asset_machine.py ${TO:0:8} and rm.py ${XTO:0:8} placed (backups $BAK, $XBAK); $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the log clean"
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1415.sh"
