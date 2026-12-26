#!/bin/bash
# =============================================================================
#  install_S1672_RM_DONE_FROM_RENEWALS.sh · kit S1672 (26-Dec-2026, Scan App session 793) · F-1956, its second half:
#   a person's Done / Mark renewed / mail Apply on an R&M upkeep row of the Renewals page makes the 'Done again' job in R&M by
#   itself, at once. /root/assetapp/rm.py 3 counted edits on S1671's bytes; rm_pay.py stays as S1671 placed it; no data step.
#   (DRY=1: NOTHING written.)
# =============================================================================
set -u
KIT="S1672_RM_DONE_FROM_RENEWALS"
FROM="rm.py:bf93c6e7794719add6ce9c7dd220cf44"
STAY_PAY="7b25cd62b7eb427cd10e482525f9b2d7"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AD="$ROOT/assetapp"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1672_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/SUMS.md5"; }
FH="${FROM##*:}"; BAK="$AD/rm.py.bak_S1672_${FH:0:8}"
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$AD"/.*.py.s1672; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
inapp() { (cd "$AD" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B "$@" 2>&1); }
fails() { awk '/^FAILS /{n=$2} /^RESULT /{r=$2} END{print ((n=="" || r=="") ? "x" : n)}'; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BAK" ] && \cp -p "$BAK" "$AD/rm.py"
  find "$AD" -maxdepth 2 -name "rm.*.pyc" -delete 2>/dev/null
  "$SYSTEMCTL" restart "$ASVC" || true
  say "   back: rm.py $(m5 "$AD/rm.py" | cut -c1-8) (expected bf93c6e7); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { local src="$1" dst="$2" p="$3" ref="$4" stg; stg="$AD/.$(basename "$dst").s1672"
  { cat "$src" > "$stg" && chmod --reference="$ref" "$stg" 2>/dev/null; chown --reference="$ref" "$stg" 2>/dev/null; [ "$(m5 "$stg")" = "$p" ]; } || restore "staging $(basename "$dst")"
  mv -f "$stg" "$dst" && [ "$(m5 "$dst")" = "$p" ] || restore "the read back of $(basename "$dst")"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in rm.py walk_s1672.py walk_s1671.py data_s1671.py; do [ -n "$(pin $f)" ] || { say "!! [1/6] SUMS.md5 has no pin for $f - nothing installed"; exit 1; }; done
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "$(m5 "$AD/rm.py")" = "$(pin rm.py)" ]; then say "$KIT: ALREADY INSTALLED (rm.py $(pin rm.py | cut -c1-8))"; exit 0; fi
[ "$(m5 "$AD/rm.py")" = "${FROM##*:}" ] || stop "!! [1/6] rm.py $(m5 "$AD/rm.py" | cut -c1-8), expected bf93c6e7 - changed since. STOP, nothing installed. Tell Claude."
[ "$(m5 "$AD/rm_pay.py")" = "$STAY_PAY" ] || stop "!! [1/6] rm_pay.py $(m5 "$AD/rm_pay.py" | cut -c1-8), expected 7b25cd62 (S1671) - STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to"
\cp -p "$KDIR/rm.py" "$KDIR/data_s1671.py" "$SCR/to/"; \cp -p "$AD/rm_pay.py" "$SCR/to/"
for f in "$SCR/to/rm.py" "$KDIR/walk_s1672.py" "$KDIR/walk_s1671.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/6] $(basename "$f") does not compile - nothing installed"; done
say "[2/6] everything compiles"
WK=$(apy "$KDIR/walk_s1672.py" --live "$AD" --files "$SCR/to"); FK=$(echo "$WK" | fails)
[ "$FK" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk with the new rm.py: ${FK} red - nothing installed. Send a photo of this screen to Claude."; }
W1=$(apy "$KDIR/walk_s1671.py" --live "$AD" --files "$SCR/to" --data "$SCR/to/data_s1671.py"); F1=$(echo "$W1" | fails)
[ "$F1" = 0 ] || { echo "$W1" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] S1671's walk on the new rm.py: ${F1} red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(apy "$KDIR/walk_s1672.py" --live "$AD" | fails)
[ "$FO" != x ] && [ "$FO" -ge 1 ] || stop "!! [3/6] the control (the live rm.py) fails ${FO} (at least 1 expected) - nothing installed"
say "[3/6] the walks on the real app: S1672 green and S1671's green with the new rm.py; the live rm.py (the control) ${FO} red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
{ \cp -p "$AD/rm.py" "$BAK" && [ "$(m5 "$BAK")" = "${FROM##*:}" ]; } || stop "!! [4/6] could not write the backup of rm.py - nothing placed"
PLACING=1
place "$KDIR/rm.py" "$AD/rm.py" "$(pin rm.py)" "$BAK"
EN=$(inapp -c "import rm; print('loads:', hasattr(rm, '_s1672_done_again'))" | tail -1)
[ "$EN" = "loads: True" ] || restore "the new rm.py does not load: $EN"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red after placing"
say "[4/6] rm.py $(pin rm.py | cut -c1-8) placed (backup $(basename "$BAK")); it loads"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /rm); case "$o2" in 302|401|403) ;; *) restore "/rm answered $o2 after the restart";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|S1671|S1672" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[5/6] $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, /rm $o2, the log clean"
say "[6/6] no data step: the next Done on an R&M row of the Renewals page makes its job"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1672.sh"
