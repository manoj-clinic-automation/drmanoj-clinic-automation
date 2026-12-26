#!/bin/bash
# =============================================================================
#  install_S1649_STATIONERY_WORDS.sh · kit S1649 (26-Dec-2026, Scan App session 784) · S780's review, kit 3 second half: every
#   stationery surface in simple English for every login (F-2453), the sort page's full answer (A12) with new products named (A7),
#   a listed challan never joined into another paper (A8). /root/assetapp/stationery.py daae6711 -> 58 counted word pairs + one
#   guarded block ; stk_counts.py c76bb571 -> the staff answer. No data step.   (DRY=1: NOTHING written.)
# =============================================================================
set -u
KIT="S1649_STATIONERY_WORDS"
FROM_S="daae671171646bfc4585449a2596fcf1"; FROM_C="c76bb571e82f69703105778d42ab7d7c"
STAY="stk_books.py:f1d01d351a07dd70aa13b5fb011fe818 stk_sets.py:2cdd8ffcb3ff550d65a3376e05bf81a3 stk_numbers.py:d4ac9c1c6cf6b0191c3a70e011ad95b9 stk_give.py:777b0e901afca6114edf449d65125989 stk_history.py:2405bf7dd7191802a531f2e6f3ea4ec1"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AD="$ROOT/assetapp"; SF="$AD/stationery.py"; CF="$AD/stk_counts.py"; BS="$SF.bak_S1649_${FROM_S:0:8}"; BC="$CF.bak_S1649_${FROM_C:0:8}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1649_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/SUMS.md5"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$AD/.stationery.py.s1649" "$AD/.stk_counts.py.s1649"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
inapp() { (cd "$AD" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B "$@" 2>&1); }
fails() { awk '/^FAILS /{n=$2} END{print (n==""?"x":n)}'; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BS" ] && \cp -p "$BS" "$SF"; [ -f "$BC" ] && \cp -p "$BC" "$CF"; "$SYSTEMCTL" restart "$ASVC" || true
  say "   stationery.py $(m5 "$SF" | cut -c1-8) . stk_counts.py $(m5 "$CF" | cut -c1-8) (expected ${FROM_S:0:8} . ${FROM_C:0:8}); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { local src="$1" dst="$2" p="$3" ref="$4" stg; stg="$AD/.$(basename "$dst").s1649"
  { cat "$src" > "$stg" && chmod --reference="$ref" "$stg" 2>/dev/null; chown --reference="$ref" "$stg" 2>/dev/null; [ "$(m5 "$stg")" = "$p" ]; } || restore "staging $(basename "$dst")"
  mv -f "$stg" "$dst" && [ "$(m5 "$dst")" = "$p" ] || restore "the read back of $(basename "$dst")"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
TO_S=$(pin stationery.py); TO_C=$(pin stk_counts.py)
[ -n "$TO_S" ] && [ -n "$TO_C" ] || { say "!! [1/6] SUMS.md5 has no pins for the files - nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "$(m5 "$SF")" = "$TO_S" ] && [ "$(m5 "$CF")" = "$TO_C" ]; then say "$KIT: ALREADY INSTALLED (stationery.py ${TO_S:0:8}, stk_counts.py ${TO_C:0:8})"; exit 0; fi
[ "$(m5 "$SF")" = "$FROM_S" ] || stop "!! [1/6] stationery.py $(m5 "$SF" | cut -c1-8), expected ${FROM_S:0:8} (S1642's) - changed since. STOP, nothing installed. Tell Claude."
[ "$(m5 "$CF")" = "$FROM_C" ] || stop "!! [1/6] stk_counts.py $(m5 "$CF" | cut -c1-8), expected ${FROM_C:0:8} (S1646's) - changed since. STOP, nothing installed. Tell Claude."
for p in $STAY; do [ "$(m5 "$AD/${p%%:*}")" = "${p##*:}" ] || stop "!! [1/6] ${p%%:*} $(m5 "$AD/${p%%:*}" | cut -c1-8), expected ${p##*:} (first 8) - changed since. STOP, nothing installed. Tell Claude."; done
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/was" "$SCR/app"
\cp -p "$KDIR/stationery.py" "$KDIR/stk_counts.py" "$SCR/to/"; \cp -p "$SF" "$CF" "$SCR/was/"
\cp -p "$AD"/*.py "$AD"/*.js "$SCR/app/" 2>/dev/null; \cp -p "$KDIR/stationery.py" "$KDIR/stk_counts.py" "$SCR/app/"
for f in "$SCR"/to/*.py "$KDIR"/walk_s16*.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/6] $(basename "$f") does not compile - nothing installed"; done
say "[2/6] everything compiles"
WK=$(apy "$KDIR/walk_s1649.py" --live "$AD" --files "$SCR/to"); FK=$(echo "$WK" | fails)
[ "$FK" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk with the new files: $FK red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(apy "$KDIR/walk_s1649.py" --live "$AD" --files "$SCR/was" | fails)
[ "$FO" != x ] && [ "$FO" -ge 1 ] || stop "!! [3/6] the control (the live files) fails ${FO} (at least 1 expected) - nothing installed"
W1=$(apy "$KDIR/walk_s1648.py" --live "$SCR/app" --files "$SCR/app" | fails); W2=$(apy "$KDIR/walk_s1646.py" --live "$SCR/app" --files "$SCR/app" | fails); W3=$(apy "$KDIR/walk_s1642.py" --live "$SCR/app" --files "$SCR/app" | fails)
[ "$W1" = 0 ] && [ "$W2" = 0 ] && [ "$W3" = 0 ] || stop "!! [3/6] the earlier walks on the new files: S1648 $W1, S1646 $W2, S1642 $W3 red - nothing installed. Send a photo of this screen to Claude."
say "[3/6] the walk on the real app: $(echo "$WK" | awk '/^FAILS /{print $4}' | tail -1) green with the new files; the live files (the control) ${FO} red; S1648's, S1646's and S1642's walks green"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [5/6] before the install scan app healthz $a0 - nothing installed"
{ \cp -p "$SF" "$BS" && [ "$(m5 "$BS")" = "$FROM_S" ] && \cp -p "$CF" "$BC" && [ "$(m5 "$BC")" = "$FROM_C" ]; } || stop "!! [5/6] could not write the backups - nothing placed"
PLACING=1
place "$KDIR/stk_counts.py" "$CF" "$TO_C" "$BC"; place "$KDIR/stationery.py" "$SF" "$TO_S" "$BS"
EN=$(inapp -c "import stationery as s; print('loads:', s.VERSION_S1649)" | tail -1)
[ "$EN" = "loads: S1649" ] || restore "the new files do not load: $EN"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red after placing"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /stationery); case "$o2" in 302|401|403) ;; *) restore "/stationery answered $o2 after the restart";; esac
o3=$(hz "$A_PORT" /stationery/diya); case "$o3" in 302|401|403) ;; *) restore "/stationery/diya answered $o3 after the restart";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|S1649" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[5/6] stationery.py ${TO_S:0:8} . stk_counts.py ${TO_C:0:8} placed (backups .bak_S1649_*); $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, /stationery $o2, /stationery/diya $o3, the log clean"
say "[6/6] no data step in this kit"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1649.sh"
