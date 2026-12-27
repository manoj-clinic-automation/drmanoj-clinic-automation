#!/bin/bash
# =============================================================================
#  install_S1690_LICENCES_WRITTEN_ONCE.sh · kit S1690 (27-Dec-2026, Scan App session 805) · plan card c2d, tidy-up 4 of 8:
#   /root/assetapp/licences.py 399d505e -> TO, the file written once: the five mounts as one, the item page and renewals_one.renew_item
#   one chain each by name, the OLD dict gone, the receipt reader's names bound once. NO behaviour change; no data step.
#   (DRY=1: NOTHING written.)
# =============================================================================
set -u
KIT="S1690_LICENCES_WRITTEN_ONCE"
FROM="399d505eb7ad475d1117b72d5905d5ec"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AD="$ROOT/assetapp"; DB="${ASSETS_DB_FILE:-$AD/assets.db}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1690_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/SUMS.md5"; }
BAK="$AD/licences.py.bak_S1690_399d505e"
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$AD"/.*.py.s1690; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
inapp() { (cd "$AD" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B "$@" 2>&1); }
fails() { awk '/^FAILS /{n=$2} END{print (n==""?"x":n)}'; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BAK" ] && \cp -p "$BAK" "$AD/licences.py"
  find "$AD" -maxdepth 2 -name "licences*.pyc" -delete 2>/dev/null
  "$SYSTEMCTL" restart "$ASVC" || true
  say "   back: licences.py $(m5 "$AD/licences.py" | cut -c1-8) (expected 399d505e); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { local src="$1" dst="$2" p="$3" ref="$4" stg; stg="$AD/.$(basename "$dst").s1690"
  { cat "$src" > "$stg" && chmod --reference="$ref" "$stg" 2>/dev/null; chown --reference="$ref" "$stg" 2>/dev/null; [ "$(m5 "$stg")" = "$p" ]; } || restore "staging $(basename "$dst")"
  mv -f "$stg" "$dst" && [ "$(m5 "$dst")" = "$p" ] || restore "the read back of $(basename "$dst")"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in licences.py control_s1690.py walk_s1690.py; do [ -n "$(pin $f)" ] || { say "!! [1/6] SUMS.md5 has no pin for $f - nothing installed"; exit 1; }; done
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "$(m5 "$AD/licences.py")" = "$(pin licences.py)" ]; then say "$KIT: ALREADY INSTALLED (licences.py $(pin licences.py | cut -c1-8))"; exit 0; fi
[ "$(m5 "$AD/licences.py")" = "$FROM" ] || stop "!! [1/6] licences.py $(m5 "$AD/licences.py" | cut -c1-8), expected 399d505e - changed since. STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/ctl"
\cp -p "$KDIR/licences.py" "$SCR/to/"; \cp -p "$KDIR/control_s1690.py" "$SCR/ctl/licences.py"
for f in "$SCR/to/licences.py" "$KDIR/walk_s1690.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/6] $(basename "$f") does not compile - nothing installed"; done
say "[2/6] everything compiles"
WK=$(apy "$KDIR/walk_s1690.py" --live "$AD" --files "$SCR/to"); FK=$(echo "$WK" | fails)
[ "$FK" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk with the folded file: $FK red - nothing installed. Send a photo of this screen to Claude."; }
NW=$(echo "$WK" | awk '/^FAILS /{print $4}'); NP=$(echo "$WK" | sed -n 's/^PASS the same \([0-9]*\) probes.*/\1/p')
FO=$(apy "$KDIR/walk_s1690.py" --live "$AD" --files "$SCR/ctl" | fails)
[ "$FO" != x ] && [ "$FO" -ge 1 ] || stop "!! [3/6] the control (a carry dropped) fails ${FO} (at least 1 expected) - nothing installed"
mkdir -p "$SCR/wa_old" "$SCR/wa_new"
for d in wa_old wa_new; do \cp -p "$AD/licence_wa.py" "$AD/renewals_one.py" "$SCR/$d/"; done
\cp -p "$AD/licences.py" "$SCR/wa_old/"; \cp -p "$KDIR/licences.py" "$SCR/wa_new/"
C1=$(apy "$SCR/wa_old/licence_wa.py" --check "$DB"); C2=$(apy "$SCR/wa_new/licence_wa.py" --check "$DB")
[ -n "$C1" ] && [ "$C1" = "$C2" ] || stop "!! [3/6] the hourly vendor-message check reads differently on your data with the folded file - nothing installed. Tell Claude."
say "[3/6] the walk ${NW}/${NW} (${NP} answers, the store, the chain, the mount's other paths: all as before); the control ${FO} red; the hourly vendor-message check on your own data: the same $(echo "$C2" | wc -l) lines"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
{ \cp -p "$AD/licences.py" "$BAK" && [ "$(m5 "$BAK")" = "$FROM" ]; } || stop "!! [4/6] could not write the backup of licences.py - nothing placed"
PLACING=1
place "$KDIR/licences.py" "$AD/licences.py" "$(pin licences.py)" "$BAK"
EN=$(inapp -c "import licences as l; print('loads:', l.VERSION, l.FOLDED)" | tail -1)
[ "$EN" = "loads: S1229 S1690" ] || restore "the folded file does not load: $EN"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red after placing"
say "[4/6] licences.py $(pin licences.py | cut -c1-8) placed (backup $(basename "$BAK")); it loads"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /licences); case "$o2" in 302|401|403) ;; *) restore "/licences answered $o2 after the restart";; esac
o3=$(hz "$A_PORT" /renewals); case "$o3" in 302|401|403) ;; *) restore "/renewals answered $o3 after the restart";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|S1229 |S1265 |S1273 |S1279 |S1285 |S1292 " | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[5/6] $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, /licences $o2, /renewals $o3, the log clean"
say "[6/6] no data step in this kit"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1690.sh"
