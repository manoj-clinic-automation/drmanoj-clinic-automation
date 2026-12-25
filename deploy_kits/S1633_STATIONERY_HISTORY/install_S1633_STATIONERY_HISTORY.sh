#!/bin/bash
# =============================================================================
#  install_S1633_STATIONERY_HISTORY.sh · kit S1633 (25-Dec-2026, Scan App session 778) · his 'Mockup ok' 21:52: tap an item's name
#   on Stationery (and Stationery diya for who sorts) -> its whole history. NEW /root/assetapp/stk_history.py ; /root/assetapp/stk_numbers.py
#   ab137b9e -> TO_SN (one guarded mount line). stationery.py stays 7cc31178. READ ONLY door; no table, no data written.
#  (DRY=1 before bash: NOTHING written.)
# =============================================================================
set -u
KIT="S1633_STATIONERY_HISTORY"
AR_PIN="7cc31178ae83075304356202f89def15"; FROM_SN="ab137b9e406f6f364d38e20b8f1efaad"; TO_SN="8bae7a3b314ca54551a7ef68338e8f35"; TO_H="c4d58065356225f7c05c3d5359493726"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AR="$ROOT/assetapp/stationery.py"; SN="$ROOT/assetapp/stk_numbers.py"; HF="$ROOT/assetapp/stk_history.py"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1633_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
BAK="$SN.bak_S1633_${FROM_SN:0:8}"; STG1="$ROOT/assetapp/.stk_numbers.py.s1633"; STG2="$ROOT/assetapp/.stk_history.py.s1633"
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$STG1" "$STG2"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
walk() { apy "$KDIR/walk_s1633.py" --live "$ROOT/assetapp" --files "$1"; }
DBL="${ASSETS_DB_LIVE:-$ROOT/assetapp/assets.db}"
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BAK" ] && \cp -p "$BAK" "$SN"; rm -f "$HF"; "$SYSTEMCTL" restart "$ASVC" || true
  say "   stk_numbers.py $(m5 "$SN" | cut -c1-8) (expected ${FROM_SN:0:8}); stk_history.py $( [ -e "$HF" ] && echo still there || echo gone ); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/stk_numbers.py")" = "$TO_SN" ] && [ "$(m5 "$KDIR/stk_history.py")" = "$TO_H" ] || { say "!! [1/5] the kit's files are not at their pins - nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
LS=$(m5 "$SN"); LH=$(m5 "$HF")
if [ "$LS" = "$TO_SN" ] && [ "$LH" = "$TO_H" ]; then say "$KIT: ALREADY INSTALLED (stk_numbers.py ${TO_SN:0:8}, stk_history.py ${TO_H:0:8})"; exit 0; fi
[ -e "$SN" ] || stop "!! [1/5] $SN is not there - S1630 is not installed yet. Nothing installed."
[ "$LS" = "$FROM_SN" ] || stop "!! [1/5] $SN is ${LS:0:8}, expected ${FROM_SN:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."
[ -e "$HF" ] && stop "!! [1/5] $HF is already there (${LH:0:8}) but not this kit's. STOP, nothing installed. Tell Claude."
[ "$(m5 "$AR")" = "$AR_PIN" ] || stop "!! [1/5] $AR is $(m5 "$AR" | cut -c1-8), expected ${AR_PIN:0:8}. STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/was"
\cp -p "$AR" "$SCR/to/stationery.py"; \cp -p "$KDIR/stk_numbers.py" "$KDIR/stk_history.py" "$SCR/to/"; \cp -p "$AR" "$SCR/was/stationery.py"; \cp -p "$SN" "$SCR/was/stk_numbers.py"
for f in "$SCR/to/stk_numbers.py" "$SCR/to/stk_history.py" "$KDIR/walk_s1633.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/5] $(basename "$f") does not compile - nothing installed"; done
say "[2/5] everything compiles"
WK=$(walk "$SCR/to"); FK=$(echo "$WK" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FK:-x}" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/5] the walk with the new files: ${FK:-?} red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(walk "$SCR/was" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FO:-0}" -ge 1 ] || stop "!! [3/5] the control (the live files) fails ${FO:-?} (at least 1 expected) - nothing installed"
say "[3/5] the walk on the real app: $(echo "$WK" | awk '/^FAILS /{print $4}' | tail -1) green with the new files; the live files (the control) red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/5] before the install scan app healthz $a0 - nothing installed"
{ \cp -p "$SN" "$BAK" && [ "$(m5 "$BAK")" = "$FROM_SN" ]; } || stop "!! [4/5] could not write the backup of stk_numbers.py - nothing placed"
PLACING=1
{ cat "$KDIR/stk_history.py" > "$STG2" && chmod --reference="$SN" "$STG2" 2>/dev/null; chown --reference="$SN" "$STG2" 2>/dev/null; [ "$(m5 "$STG2")" = "$TO_H" ]; } || restore "staging stk_history.py"
mv -f "$STG2" "$HF" && [ "$(m5 "$HF")" = "$TO_H" ] || restore "the read back of stk_history.py"
{ cat "$KDIR/stk_numbers.py" > "$STG1" && chmod --reference="$SN" "$STG1" 2>/dev/null; chown --reference="$SN" "$STG1" 2>/dev/null; [ "$(m5 "$STG1")" = "$TO_SN" ]; } || restore "staging stk_numbers.py"
mv -f "$STG1" "$SN" && [ "$(m5 "$SN")" = "$TO_SN" ] || restore "the read back of stk_numbers.py"
EN=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B -c "import stationery, stk_numbers, stk_history as h; print('loads:', h.VERSION)" 2>&1 | tail -1)
[ "$EN" = "loads: S1633" ] || restore "the new files do not load: $EN"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /stationery/history/1); case "$o2" in 302|401|403) ;; *) restore "/stationery/history/1 answered $o2 after the restart (the door is not there)";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|S1633" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[4/5] stk_history.py ${TO_H:0:8} and stk_numbers.py ${TO_SN:0:8} placed (backup $BAK); $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the history door $o2 (no login), the log clean"
LK=$(cd "$ROOT/assetapp" && "$APY" -W ignore -B -c "
import sys, sqlite3, stationery as st, stk_history as h
xs = h.look(sys.argv[1]); c = sqlite3.connect('file:' + sys.argv[1] + '?mode=ro', uri=True); c.row_factory = sqlite3.Row
bk = st.stock_book(c); ids = {i['name']: i['id'] for i in st.item_rows(c, active_only=True)}
bad = [n for n, k, f in xs if f is not None and abs(f - bk.get(ids[n], {'stock': 0.0})['stock']) > 1e-6]
print('%d items, %d lines; the stock after the last line equals the page for %d of %d items%s' % (len(xs), sum(k for _n, k, _f in xs), len([1 for _n, _k, f in xs if f is not None]) - len(bad), len([1 for _n, _k, f in xs if f is not None]), ('; DIFFERS: ' + ', '.join(bad[:5])) if bad else ''))" "$DBL" 2>&1 | tail -1)
say "[5/5] read only, every item's history on the live database: $LK"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Tap an item's name on Stationery for its history. Undo: bash $KDIR/undo_s1633.sh"
