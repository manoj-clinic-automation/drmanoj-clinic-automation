#!/bin/bash
# =============================================================================
#  install_S1371_STATIONERY_ONE_PAGE.sh · kit S1371 (15-Dec-2026, Scan App session 713) · his 'build' 16:53 IST on mock-up v10
#   /root/assetapp/stationery.py 826eb68b (S1364) -> TO: ONE appended block, rebuilt here from the box's own bytes.
#    + a data step, once, undoable: each place's own names; 'Expense copy' merged into the Anmol copy; his page ON
#      (stationery.one_page). Shavez's page stays OFF (stationery.one_page_staff) until switched on (his Switches card).
#  The one line is in README.md (it runs S1371, then S1372; output also in /root/deploy/S1371_install.log).
#  (DRY=1 before bash: every gate and the walks; NOTHING written.)
# =============================================================================
set -u
KIT="S1371_STATIONERY_ONE_PAGE"
FROM="826eb68b9f3f05aac4e6658f5399b495"; TO="5747310ebd962242b44105998bf58d80"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"; LF="$ROOT/assetapp/stationery.py"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-15}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1371_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; DATA=0
BAK="$LF.bak_S1371_${FROM:0:8}"; STG="$ROOT/assetapp/.stationery.py.s1371"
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
step() { apy "$KDIR/step_s1371.py" "$ADB" "$@" --mod "$ROOT/assetapp"; }
live() { apy "$KDIR/live_s1371.py" "$ADB" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" --step "$KDIR/step_s1371.py" --work "$SCR"; }
walk() { apy "$KDIR/walk_s1371_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --step "$KDIR/step_s1371.py" --files "$1" --mode "$2"; }
sw() { apy -c "
import sqlite3, sys
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=30)
r = c.execute(\"SELECT value FROM settings WHERE key='stationery.one_page_staff'\").fetchone()
print('switch=' + (r[0] if r else 'absent'))" "$ADB" | tail -1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ "$DATA" = 1 ] && step undo | tail -1 | sed 's/^/   data step: /'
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
NOW=$(step check | tail -1)
if [ "$LIVE" = "$TO" ] && echo "$NOW" | grep -q "marker=yes"; then say "$KIT: ALREADY INSTALLED (stationery.py ${TO:0:8}; $(sw); $NOW)"; exit 0; fi
echo "$NOW" | grep -q "^STATE " || stop "!! [1/5] the stationery tables could not be read: $(echo "$NOW" | cut -c1-140) - nothing installed"
[ "$LIVE" = "$TO" ] && { say "!! [1/5] stationery.py is already ${TO:0:8} but the data step is not done - running the data step only"; P=$(step apply); echo "$P"; echo "$P" | grep -qE "^(APPLIED|ALREADY)" || exit 1; say "$KIT INSTALLED (data step)"; exit 0; }
[ "$LIVE" = "$FROM" ] || stop "!! [1/5] $LF is ${LIVE:0:8}, expected ${FROM:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/from" "$SCR/to"
\cp -p "$LF" "$SCR/from/" && apy "$KDIR/make_s1371.py" "$SCR/from/stationery.py" "$KDIR/block_s1371.py" "$SCR/to/stationery.py" | grep -q "^MADE $TO" \
  && cmp -s "$SCR/to/stationery.py" "$KDIR/stationery.py" || stop "!! [2/5] the rebuild from the box's own stationery.py does not match the kit's - nothing installed"
for f in "$SCR/to/stationery.py" "$KDIR/walk_s1371_app.py" "$KDIR/step_s1371.py" "$KDIR/live_s1371.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/5] $(basename "$f") does not compile - nothing installed"; done
say "[2/5] stationery.py ${LIVE:0:8}: the kit's file rebuilt from the box's own bytes and equal; everything compiles; $(sw)"
WK=$(walk "$SCR/to" kit); FK=$(echo "$WK" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FK:-x}" = 0 ] || { echo "$WK" | grep -E "^RED|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/5] the walk with the new file: ${FK:-?} red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(walk "$SCR/from" control | awk '/^FAILS /{print $2}' | tail -1)
[ "${FO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/5] the control (the old file) fails ${FO:-?} (at least $CONTROL_RED_MIN expected) - nothing installed"
say "[3/5] the walk on the real app: $(echo "$WK" | awk '/^FAILS /{print $4}' | tail -1) green with the new file; the old file (the control) $FO red"
LV=$(live); echo "$LV" | tail -1 | grep -q "^LIVE OK" || stop "!! [3/5] on a copy of the live database: $(echo "$LV" | tail -1 | cut -c1-260) - nothing installed. Send a photo of this screen to Claude."
say "      on a copy of the live database: $(echo "$LV" | tail -1 | cut -c6-)"; rm -rf "${SCR:?}/live"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/5] before the install scan app healthz $a0 - nothing installed"
{ \cp -p "$LF" "$BAK" && [ "$(m5 "$BAK")" = "$FROM" ]; } || stop "!! [4/5] could not write the backup of stationery.py - nothing placed"
PLACING=1
{ cat "$KDIR/stationery.py" > "$STG" && chmod --reference="$LF" "$STG" 2>/dev/null; chown --reference="$LF" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$TO" ]; } || restore "staging the file"
mv -f "$STG" "$LF" && [ "$(m5 "$LF")" = "$TO" ] || restore "the read back of stationery.py"
EN=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B -c "import stationery as s; print('loads:', s.S1371, s.PARTS_S1371 is not None and s.S1371_CHECK_TPL is not None)" 2>&1 | tail -1)
[ "$EN" = "loads: S1371 True" ] || restore "the new file does not load: $EN"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|NOT opened|Traceback|S1371" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
P=$(step apply); DATA=1
echo "$P" | grep -q "^APPLIED" || { DATA=0; restore "the data step: $(echo "$P" | tail -1 | cut -c1-140)"; }
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[4/5] stationery.py placed ${TO:0:8} (backup $BAK); $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the log clean"
echo "$P" | sed 's/^/      /'
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'); $(sw) (Shavez's page: OFF until 'Stationery on one page (Shavez)' is switched on). Undo: bash $KDIR/undo_s1371.sh"
