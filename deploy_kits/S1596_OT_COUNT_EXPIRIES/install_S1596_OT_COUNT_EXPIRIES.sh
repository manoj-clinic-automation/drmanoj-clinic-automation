#!/bin/bash
# =============================================================================
#  install_S1596_OT_COUNT_EXPIRIES.sh · kit S1596 (24-Dec-2026, Scan App session 768) · his 11:59: one item, more than one expiry
#   /root/assetapp/ot_count.py f4ada19e -> dfe1c309: on the one-time count page each line takes its count split by expiry
#   ("+ दूसरी expiry"); the split kept in the new table ots_lot; the line's qty = the total, its expiry = the nearest of the split,
#   so the counts door's nearest_expiry is unchanged. No data step.
#  (DRY=1 before bash: NOTHING written.)
# =============================================================================
set -u
KIT="S1596_OT_COUNT_EXPIRIES"
AR_PIN="9dbadafe209ab22f6ae9a1cbedda815c"; FROM_A="f4ada19e2083d8fd5126251d8bd35e47"; FROM_B="f4ada19e2083d8fd5126251d8bd35e47"; TO_OT="dfe1c30931148aaf20e452849ee4d2c3"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AR="$ROOT/assetapp/asset_register.py"; OT="$ROOT/assetapp/ot_count.py"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1596_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
BAK=""; STG="$ROOT/assetapp/.ot_count.py.s1596"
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
walk() { apy "$KDIR/walk_s1596.py" --live "$ROOT/assetapp" --files "$1" --mode kit; }
DBL="${ASSETS_DB_LIVE:-$ROOT/assetapp/assets.db}"
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BAK" ] && \cp -p "$BAK" "$OT"; "$SYSTEMCTL" restart "$ASVC" || true
  say "   ot_count.py $(m5 "$OT" | cut -c1-8) (expected ${FROM_OT:0:8}); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/ot_count.py")" = "$TO_OT" ] || { say "!! [1/5] the kit's ot_count.py is not at its pin - nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
LIVE=$(m5 "$OT")
if [ "$LIVE" = "$TO_OT" ]; then say "$KIT: ALREADY INSTALLED (ot_count.py ${TO_OT:0:8})"; exit 0; fi
[ -e "$OT" ] || stop "!! [1/5] $OT is not there - S1592 (the count page) is not installed yet. Nothing installed."
if [ "$LIVE" = "$FROM_A" ] || [ "$LIVE" = "$FROM_B" ]; then FROM_OT="$LIVE"; BAK="$OT.bak_S1596_${LIVE:0:8}"; else FROM_OT="$FROM_A"; fi
[ "$LIVE" = "$FROM_OT" ] || stop "!! [1/5] $OT is ${LIVE:0:8}, expected ${FROM_A:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."
[ "$(m5 "$AR")" = "$AR_PIN" ] || stop "!! [1/5] $AR is $(m5 "$AR" | cut -c1-8), expected ${AR_PIN:0:8}. STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/was"
\cp -p "$AR" "$SCR/to/asset_register.py"; \cp -p "$KDIR/ot_count.py" "$SCR/to/ot_count.py"; \cp -p "$AR" "$SCR/was/asset_register.py"; \cp -p "$OT" "$SCR/was/ot_count.py"; for f in "$SCR/to/ot_count.py" "$KDIR/walk_s1596.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/5] $(basename "$f") does not compile - nothing installed"; done
say "[2/5] everything compiles"
WK=$(walk "$SCR/to"); FK=$(echo "$WK" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FK:-x}" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/5] the walk with the new file: ${FK:-?} red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(walk "$SCR/was" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FO:-0}" -ge 1 ] || stop "!! [3/5] the control (the live file) fails ${FO:-?} (at least 1 expected) - nothing installed"
say "[3/5] the walk on the real app: $(echo "$WK" | awk '/^FAILS /{print $4}' | tail -1) green with the new file; the live file (the control) red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/5] before the install scan app healthz $a0 - nothing installed"
{ \cp -p "$OT" "$BAK" && [ "$(m5 "$BAK")" = "$FROM_OT" ]; } || stop "!! [4/5] could not write the backup of ot_count.py - nothing placed"
PLACING=1
{ cat "$KDIR/ot_count.py" > "$STG" && chmod --reference="$OT" "$STG" 2>/dev/null; chown --reference="$OT" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$TO_OT" ]; } || restore "staging ot_count.py"
mv -f "$STG" "$OT" && [ "$(m5 "$OT")" = "$TO_OT" ] || restore "the read back of ot_count.py"
EN=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B -c "import ot_count as s; print('loads:', s.VERSION)" 2>&1 | tail -1)
[ "$EN" = "loads: S1596" ] || restore "the new file does not load: $EN"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /ot/store/count/one); case "$o2" in 405) ;; *) restore "/ot/store/count/one answered $o2 after the restart";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|NOT opened|Traceback|S1584|S1596" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[4/5] ot_count.py ${TO_OT:0:8} placed (backup $BAK); $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, /ot/store/count/one $o2, the log clean"
LT=$(cd /tmp && "$APY" -B -c "import sqlite3,sys; c=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro', uri=True); print(c.execute(\"SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='ots_lot'\").fetchone()[0])" "$DBL" 2>&1 | tail -1)
[ "$LT" = 1 ] || say "!! [5/5] the table ots_lot is not in $DBL yet ($LT) - it is made at the next opening of the page. Tell Claude."
say "[5/5] the table ots_lot in assets.db: $LT (1 = there)"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Each line on the count page can now hold its count split by expiry. Undo: bash $KDIR/undo_s1596.sh"
