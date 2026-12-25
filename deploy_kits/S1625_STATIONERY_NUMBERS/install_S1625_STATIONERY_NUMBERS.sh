#!/bin/bash
# =============================================================================
#  install_S1625_STATIONERY_NUMBERS.sh · kit S1625 (25-Dec-2026, Scan App session 768) · his 19:56: a numbered item on a challan asks
#   for its numbers. NEW /root/assetapp/stk_numbers.py b01171f6; /root/assetapp/stationery.py ff8f3bdd -> 7cc31178 (one guarded
#   block before its __main__ part: mounts stk_numbers last). New table stk_numfor. No data step. (DRY=1 before bash: NOTHING written.)
# =============================================================================
set -u
KIT="S1625_STATIONERY_NUMBERS"
FROM_ST="ff8f3bdd610df9c35222f8c50c1f7959"; TO_ST="7cc31178ae83075304356202f89def15"; TO_SN="b01171f64720b44c2c546b0b4df7c735"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
ST="$ROOT/assetapp/stationery.py"; SN="$ROOT/assetapp/stk_numbers.py"; DBL="${ASSETS_DB_LIVE:-$ROOT/assetapp/assets.db}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1625_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; NEW_SN=0
BAK="$ST.bak_S1625_ff8f3bdd"; STG="$ROOT/assetapp/.stationery.py.s1625"; STG2="$ROOT/assetapp/.stk_numbers.py.s1625"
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
walk() { apy "$KDIR/walk_s1625.py" --live "$ROOT/assetapp" --files "$1"; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BAK" ] && \cp -p "$BAK" "$ST"; [ "$NEW_SN" = 1 ] && mv -f "$SN" "$SN.removed_S1625_$STAMP" 2>/dev/null; "$SYSTEMCTL" restart "$ASVC" || true
  say "   stationery.py $(m5 "$ST" | cut -c1-8) (expected ff8f3bdd); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/stationery.py")" = "$TO_ST" ] && [ "$(m5 "$KDIR/stk_numbers.py")" = "$TO_SN" ] || { say "!! [1/5] the kit's files are not at their pins - nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
LIVE=$(m5 "$ST"); LSN=$(m5 "$SN")
if [ "$LIVE" = "$TO_ST" ] && [ "$LSN" = "$TO_SN" ]; then say "$KIT: ALREADY INSTALLED (stationery.py ${TO_ST:0:8}, stk_numbers.py ${TO_SN:0:8})"; exit 0; fi
[ "$LIVE" = "$FROM_ST" ] || stop "!! [1/5] $ST is ${LIVE:0:8}, expected ${FROM_ST:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."
[ -z "$LSN" ] || [ "$LSN" = "$TO_SN" ] || stop "!! [1/5] $SN is there already (${LSN:0:8}) and is not this kit's. STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/was"
\cp -p "$KDIR/stationery.py" "$KDIR/stk_numbers.py" "$SCR/to/"; \cp -p "$ST" "$SCR/was/stationery.py"
for f in "$SCR/to/stationery.py" "$SCR/to/stk_numbers.py" "$KDIR/walk_s1625.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/5] $(basename "$f") does not compile - nothing installed"; done
say "[2/5] everything compiles"
WK=$(walk "$SCR/to"); FK=$(echo "$WK" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FK:-x}" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/5] the walk with the new files: ${FK:-?} red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(walk "$SCR/was" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FO:-0}" -ge 1 ] || stop "!! [3/5] the control (the live file) fails ${FO:-?} (at least 1 expected) - nothing installed"
say "[3/5] the walk on the real app: $(echo "$WK" | awk '/^FAILS /{print $4}' | tail -1) green with the new files; the live file (the control) red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/5] before the install scan app healthz $a0 - nothing installed"
{ \cp -p "$ST" "$BAK" && [ "$(m5 "$BAK")" = "$FROM_ST" ]; } || stop "!! [4/5] could not write the backup of stationery.py - nothing placed"
PLACING=1
if [ -z "$LSN" ]; then NEW_SN=1
  { cat "$KDIR/stk_numbers.py" > "$STG2" && chmod --reference="$ST" "$STG2" 2>/dev/null; chown --reference="$ST" "$STG2" 2>/dev/null; mv -f "$STG2" "$SN" && [ "$(m5 "$SN")" = "$TO_SN" ]; } || restore "placing stk_numbers.py"; fi
{ cat "$KDIR/stationery.py" > "$STG" && chmod --reference="$ST" "$STG" 2>/dev/null; chown --reference="$ST" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$TO_ST" ]; } || restore "staging stationery.py"
mv -f "$STG" "$ST" && [ "$(m5 "$ST")" = "$TO_ST" ] || restore "the read back of stationery.py"
EN=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B -c "import stationery, stk_numbers as s; print('loads:', s.VERSION, 'S1625' in open('stationery.py').read())" 2>&1 | tail -1)
[ "$EN" = "loads: S1625 True" ] || restore "the new files do not load: $EN"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /stationery/numbers/save); case "$o2" in 302|401|403|405) ;; *) restore "/stationery/numbers/save answered $o2 after the restart";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|S1625" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[4/5] stk_numbers.py ${TO_SN:0:8} and stationery.py ${TO_ST:0:8} placed (backup $BAK); $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the save door $o2, the log clean"
LK=$(cd "$ROOT/assetapp" && "$APY" -W ignore -B -c "import sys, stk_numbers as s; ps = s.look(sys.argv[1]); print('%d waiting: ' % len(ps) + '; '.join('%s %s books (suggested %s-%s)' % (p['name'], p['books'], p['from'], p['to']) for p in ps))" "$DBL" 2>&1 | tail -1)
say "[5/5] read only, numbered lines waiting for their numbers now: $LK"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). A numbered item on a sorted challan now asks for its number range. Undo: bash $KDIR/undo_s1625.sh"
