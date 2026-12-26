#!/bin/bash
# =============================================================================
#  install_S1671_RM_PAID_DESK_PAYMENT.sh · kit S1671 (26-Dec-2026, Scan App session 793) · F-1956, its first half:
#   an R&M job marked Paid writes the sorting desk's own payment for its paper (one record, never a second; Not yet voids only
#   the one R&M wrote; the job card says what was written). NEW /root/assetapp/rm_pay.py + /root/assetapp/rm.py 9 counted edits.
#   The data step gives every job already Paid its payment once (RM-0001 today); undo voids them.   (DRY=1: NOTHING written.)
# =============================================================================
set -u
KIT="S1671_RM_PAID_DESK_PAYMENT"
FROM="rm.py:8dad6c316d24e866b0eff982e8ae79ec"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AD="$ROOT/assetapp"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1671_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/SUMS.md5"; }
FH="${FROM##*:}"; BAK="$AD/rm.py.bak_S1671_${FH:0:8}"
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$AD"/.*.py.s1671; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
inapp() { (cd "$AD" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B "$@" 2>&1); }
fails() { awk '/^FAILS /{n=$2} /^RESULT /{r=$2} END{print ((n=="" || r=="") ? "x" : n)}'; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BAK" ] && \cp -p "$BAK" "$AD/rm.py"; rm -f "$AD/rm_pay.py"
  find "$AD" -maxdepth 2 \( -name "rm.*.pyc" -o -name "rm_pay*.pyc" \) -delete 2>/dev/null
  "$SYSTEMCTL" restart "$ASVC" || true
  say "   back: rm.py $(m5 "$AD/rm.py" | cut -c1-8) (expected 8dad6c31), rm_pay.py $( [ -e "$AD/rm_pay.py" ] && echo present || echo gone); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { local src="$1" dst="$2" p="$3" ref="$4" stg; stg="$AD/.$(basename "$dst").s1671"
  { cat "$src" > "$stg" && chmod --reference="$ref" "$stg" 2>/dev/null; chown --reference="$ref" "$stg" 2>/dev/null; [ "$(m5 "$stg")" = "$p" ]; } || restore "staging $(basename "$dst")"
  mv -f "$stg" "$dst" && [ "$(m5 "$dst")" = "$p" ] || restore "the read back of $(basename "$dst")"; }
data() { (cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B "$KDIR/data_s1671.py" "$AD/assets.db" --app "$AD" "$@") 2>&1 | grep "^S1671\|^(dry" | tail -2; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in rm.py rm_pay.py data_s1671.py walk_s1671.py; do [ -n "$(pin $f)" ] || { say "!! [1/6] SUMS.md5 has no pin for $f - nothing installed"; exit 1; }; done
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "$(m5 "$AD/rm.py")" = "$(pin rm.py)" ] && [ "$(m5 "$AD/rm_pay.py")" = "$(pin rm_pay.py)" ]; then
  DS=""; [ "${DRY:-0}" = 1 ] || DS=$(data | tail -1)
  say "$KIT: ALREADY INSTALLED (rm.py $(pin rm.py | cut -c1-8), rm_pay.py $(pin rm_pay.py | cut -c1-8)); the data step again: ${DS:-not run (dry)}"; exit 0; fi
[ "$(m5 "$AD/rm.py")" = "${FROM##*:}" ] || stop "!! [1/6] rm.py $(m5 "$AD/rm.py" | cut -c1-8), expected 8dad6c31 - changed since. STOP, nothing installed. Tell Claude."
[ ! -e "$AD/rm_pay.py" ] || stop "!! [1/6] $AD/rm_pay.py is already there ($(m5 "$AD/rm_pay.py" | cut -c1-8)) - STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to"
\cp -p "$KDIR/rm.py" "$KDIR/rm_pay.py" "$KDIR/data_s1671.py" "$SCR/to/"
for f in "$SCR/to/rm.py" "$SCR/to/rm_pay.py" "$SCR/to/data_s1671.py" "$KDIR/walk_s1671.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/6] $(basename "$f") does not compile - nothing installed"; done
say "[2/6] everything compiles"
WK=$(apy "$KDIR/walk_s1671.py" --live "$AD" --files "$SCR/to" --data "$SCR/to/data_s1671.py"); FK=$(echo "$WK" | fails)
[ "$FK" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk with the new files: ${FK} red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(apy "$KDIR/walk_s1671.py" --live "$AD" | fails)
[ "$FO" != x ] && [ "$FO" -ge 1 ] || stop "!! [3/6] the control (the live rm.py) fails ${FO} (at least 1 expected) - nothing installed"
say "[3/6] the walk on the real app: green with the new files (the data step, its re-run and undo inside); the live rm.py (the control) ${FO} red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
{ \cp -p "$AD/rm.py" "$BAK" && [ "$(m5 "$BAK")" = "${FROM##*:}" ]; } || stop "!! [4/6] could not write the backup of rm.py - nothing placed"
PLACING=1
place "$KDIR/rm_pay.py" "$AD/rm_pay.py" "$(pin rm_pay.py)" "$BAK"
place "$KDIR/rm.py" "$AD/rm.py" "$(pin rm.py)" "$BAK"
EN=$(inapp -c "import rm, rm_pay; print('loads:', hasattr(rm, '_s1671_mod') and rm_pay.VERSION)" | tail -1)
[ "$EN" = "loads: S1671.1" ] || restore "the new files do not load: $EN"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red after placing"
say "[4/6] rm_pay.py $(pin rm_pay.py | cut -c1-8) (new) and rm.py $(pin rm.py | cut -c1-8) placed (backup $(basename "$BAK")); they load"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /rm); case "$o2" in 302|401|403) ;; *) restore "/rm answered $o2 after the restart";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|S1671" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[5/6] $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, /rm $o2, the log clean"
DS=$(data)
case "$DS" in *"S1671 data step:"*) say "[6/6] $DS";; *) say "!! [6/6] the data step did not finish ($DS) - the code is in and harmless; run it again or send a photo to Claude"; release_lock; exit 1;; esac
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1671.sh"
