#!/bin/bash
# =============================================================================
#  install_S1630_STATIONERY_BOOKING_READ.sh · kit S1630 (25-Dec-2026, Scan App session 768) · his 20:47: the booking slip's books left,
#   read from NK's lab.db (read only). /root/assetapp/stk_numbers.py 46906072 -> ab137b9e alone (stationery.py stays 7cc31178).
#  (DRY=1 before bash: NOTHING written.)
# =============================================================================
set -u
KIT="S1630_STATIONERY_BOOKING_READ"
AR_PIN="7cc31178ae83075304356202f89def15"; FROM_A="46906072450860a3fd3745f76f1db462"; FROM_B="46906072450860a3fd3745f76f1db462"; TO_OT="ab137b9e406f6f364d38e20b8f1efaad"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AR="$ROOT/assetapp/stationery.py"; OT="$ROOT/assetapp/stk_numbers.py"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1630_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
BAK=""; STG="$ROOT/assetapp/.stk_numbers.py.s1630"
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
walk() { apy "$KDIR/walk_s1630.py" --live "$ROOT/assetapp" --files "$1"; }
DBL="${ASSETS_DB_LIVE:-$ROOT/assetapp/assets.db}"
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BAK" ] && \cp -p "$BAK" "$OT"; "$SYSTEMCTL" restart "$ASVC" || true
  say "   stk_numbers.py $(m5 "$OT" | cut -c1-8) (expected ${FROM_OT:0:8}); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/stk_numbers.py")" = "$TO_OT" ] || { say "!! [1/5] the kit's stk_numbers.py is not at its pin - nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
LIVE=$(m5 "$OT")
if [ "$LIVE" = "$TO_OT" ]; then say "$KIT: ALREADY INSTALLED (stk_numbers.py ${TO_OT:0:8})"; exit 0; fi
[ -e "$OT" ] || stop "!! [1/5] $OT is not there - S1629 (the numbers card) is not installed yet. Install it first. Nothing installed."
if [ "$LIVE" = "$FROM_A" ] || [ "$LIVE" = "$FROM_B" ]; then FROM_OT="$LIVE"; BAK="$OT.bak_S1630_${LIVE:0:8}"; else FROM_OT="$FROM_A"; fi
[ "$LIVE" = "$FROM_OT" ] || stop "!! [1/5] $OT is ${LIVE:0:8}, expected ${FROM_A:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."
[ "$(m5 "$AR")" = "$AR_PIN" ] || stop "!! [1/5] $AR is $(m5 "$AR" | cut -c1-8), expected ${AR_PIN:0:8}. STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/was"
\cp -p "$AR" "$SCR/to/stationery.py"; \cp -p "$KDIR/stk_numbers.py" "$SCR/to/stk_numbers.py"; \cp -p "$AR" "$SCR/was/stationery.py"; \cp -p "$OT" "$SCR/was/stk_numbers.py"; for f in "$SCR/to/stk_numbers.py" "$KDIR/walk_s1630.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/5] $(basename "$f") does not compile - nothing installed"; done
say "[2/5] everything compiles"
WK=$(walk "$SCR/to"); FK=$(echo "$WK" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FK:-x}" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/5] the walk with the new file: ${FK:-?} red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(walk "$SCR/was" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FO:-0}" -ge 1 ] || stop "!! [3/5] the control (the live file) fails ${FO:-?} (at least 1 expected) - nothing installed"
say "[3/5] the walk on the real app: $(echo "$WK" | awk '/^FAILS /{print $4}' | tail -1) green with the new file; the live file (the control) red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/5] before the install scan app healthz $a0 - nothing installed"
{ \cp -p "$OT" "$BAK" && [ "$(m5 "$BAK")" = "$FROM_OT" ]; } || stop "!! [4/5] could not write the backup of stk_numbers.py - nothing placed"
PLACING=1
{ cat "$KDIR/stk_numbers.py" > "$STG" && chmod --reference="$OT" "$STG" 2>/dev/null; chown --reference="$OT" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$TO_OT" ]; } || restore "staging stk_numbers.py"
mv -f "$STG" "$OT" && [ "$(m5 "$OT")" = "$TO_OT" ] || restore "the read back of stk_numbers.py"
EN=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B -c "import stationery, stk_numbers as s; print('loads:', s.VERSION)" 2>&1 | tail -1)
[ "$EN" = "loads: S1630" ] || restore "the new file does not load: $EN"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /stationery/numbers/save); case "$o2" in 302|401|403|405) ;; *) restore "/stationery/numbers/save answered $o2 after the restart";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|S1625|S1630" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[4/5] stk_numbers.py ${TO_OT:0:8} placed (backup $BAK); $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the save door $o2, the log clean"
LK=$(cd "$ROOT/assetapp" && "$APY" -W ignore -B -c "import sys, stk_numbers as s; ps = s.look(sys.argv[1]); print('%d waiting: ' % len(ps) + '; '.join('%s %s books (suggested %s-%s)' % (p['name'], p['books'], p['from'], p['to']) for p in ps))" "$DBL" 2>&1 | tail -1)
say "[5/5] read only, numbered lines waiting for their numbers now: $LK"
BK=$(cd "$ROOT/assetapp" && "$APY" -W ignore -B -c "import sys, sqlite3, stationery as st, stk_numbers as s; s.ST = st; c = sqlite3.connect('file:' + sys.argv[1] + '?mode=ro', uri=True); c.row_factory = sqlite3.Row; m = st.s1214_meta(c); print('; '.join('%s' % s.booking_state(c, i, 100) for i, x in m.items() if (x['src'] or '') == 'lab_booking') or 'no booking-slip item')" "$DBL" 2>&1 | tail -1)
say "      the booking slip read from NK's lab.db: $BK"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The booking slip's books left are now read from NK's own records. Undo: bash $KDIR/undo_s1630.sh"
