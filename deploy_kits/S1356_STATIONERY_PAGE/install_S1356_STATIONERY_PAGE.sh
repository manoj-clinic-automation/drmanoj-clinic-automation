#!/bin/bash
# =============================================================================
#  install_S1356_STATIONERY_PAGE.sh · kit S1356 (15-Dec-2026, Scan App session 711) · his 'build' 07:19 IST on mock-up v3
#   /root/assetapp/stationery.py 53aaeb25 -> TO (ONE appended block, rebuilt here from the box's own bytes). No data step.
#    the new Stationery page (four buttons, four boxes, one stock list with tabs and Issue buttons, four folds) and the new issue
#    screen ("Stationery issue": who, search, items in stock, a basket, one Save) -- BOTH behind the switch stationery.page_on,
#    which this installer leaves OFF. He switches it on from his Switches card; OFF = everything exactly as before.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1356_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1356kit && \cp -rp /root/deploy/repo/deploy_kits/S1356_STATIONERY_PAGE /tmp/s1356kit && : > /root/deploy/S1356_install.log && (setsid nohup bash /tmp/s1356kit/install_S1356_STATIONERY_PAGE.sh > /root/deploy/S1356_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1356_install.log)
#  (DRY=1 before bash: every gate and the walks; NOTHING written.)
# =============================================================================
set -u
KIT="S1356_STATIONERY_PAGE"
FROM="53aaeb25b7b48ccf8771a60834cf6a48"; TO="9fec588482fadeea1aaae065767c6ca6"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"; LF="$ROOT/assetapp/stationery.py"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-8}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1356_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
BAK="$LF.bak_S1356_${FROM:0:8}"; STG="$ROOT/assetapp/.stationery.py.s1356"
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$STG"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
walk() { apy "$KDIR/walk_s1356_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$1" --mode "$2"; }
sw() { apy -c "
import sqlite3, sys
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=30)
r = c.execute(\"SELECT value FROM settings WHERE key='stationery.page_on'\").fetchone()
print('switch=' + (r[0] if r else 'absent'))" "$ADB" | tail -1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BAK" ] && \cp -p "$BAK" "$LF"; "$SYSTEMCTL" restart "$ASVC" || true
  say "   stationery.py $(m5 "$LF" | cut -c1-8) (expected ${FROM:0:8}); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/stationery.py")" = "$TO" ] || { say "!! [1/5] the kit's stationery.py is not at its TO pin - nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
LIVE=$(m5 "$LF")
if [ "$LIVE" = "$TO" ]; then say "$KIT: ALREADY INSTALLED (stationery.py ${TO:0:8}; $(sw))"; exit 0; fi
[ "$LIVE" = "$FROM" ] || stop "!! [1/5] $LF is ${LIVE:0:8}, expected ${FROM:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/from" "$SCR/to"
\cp -p "$LF" "$SCR/from/" && apy "$KDIR/make_s1356.py" "$SCR/from" "$SCR/to" "$KDIR/block_s1356.py" | grep -q REBUILT \
  && cmp -s "$SCR/to/stationery.py" "$KDIR/stationery.py" || stop "!! [2/5] the rebuild from the box's own stationery.py does not match the kit's - nothing installed"
for f in "$SCR/to/stationery.py" "$KDIR/walk_s1356_app.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/5] $(basename "$f") does not compile - nothing installed"; done
say "[2/5] stationery.py ${LIVE:0:8}: the kit's file rebuilt from the box's own bytes and equal; everything compiles; $(sw)"
WK=$(walk "$SCR/to" kit); FK=$(echo "$WK" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FK:-x}" = 0 ] || { echo "$WK" | grep -E "^RED|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/5] the walk with the new file: ${FK:-?} red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(walk "$SCR/from" control | awk '/^FAILS /{print $2}' | tail -1)
[ "${FO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/5] the control (the old file) fails ${FO:-?} (at least $CONTROL_RED_MIN expected) - nothing installed"
say "[3/5] the walk on the real app: $(echo "$WK" | awk '/^FAILS /{print $4}' | tail -1) green with the new file; the old file (the control) $FO red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/5] before the install scan app healthz $a0 - nothing installed"
{ \cp -p "$LF" "$BAK" && [ "$(m5 "$BAK")" = "$FROM" ]; } || stop "!! [4/5] could not write the backup of stationery.py - nothing placed"
PLACING=1
{ cat "$KDIR/stationery.py" > "$STG" && chmod --reference="$LF" "$STG" 2>/dev/null; chown --reference="$LF" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$TO" ]; } || restore "staging the file"
mv -f "$STG" "$LF" && [ "$(m5 "$LF")" = "$TO" ] || restore "the read back of stationery.py"
EN=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B -c "import stationery as s; print('loads:', s.S1356, s.PARTS_S1356 is not None)" 2>&1 | tail -1)
[ "$EN" = "loads: S1356 True" ] || restore "the new file does not load: $EN"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|NOT opened|Traceback|S1356" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
PLACING=0
say "[4/5] stationery.py placed ${TO:0:8} (backup $BAK); $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the log clean"
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'); $(sw) -- OFF until he switches 'New stationery page' on (his Switches card). Undo: bash $KDIR/undo_s1356.sh"
