#!/bin/bash
# =============================================================================
#  install_S1677_PROCROOM_WRITTEN_ONCE.sh · kit S1677 (26-Dec-2026, Scan App session 794) · plan card c2c, tidy-up 3 of 8:
#   /root/assetapp/procroom.py WRITTEN ONCE -- init's 6 layers as one body, in the order they ran (the page wrappers and S1406's
#   reading step where they were); 16 re-bound functions each bound once (each step keeps the name the next step already calls);
#   the first read_photos (replaced, held by nothing) removed; VERSION and the four patched templates as their final text.
#   Nothing the pages show changes. One file. No data step.   (DRY=1: NOTHING written.)
# =============================================================================
set -u
KIT="S1677_PROCROOM_WRITTEN_ONCE"
FROM="procroom.py:5e33f6c107b01938d9202dbdc6ed25b6"
STAY=""
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AD="$ROOT/assetapp"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1677_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/SUMS.md5"; }
bak() { echo "$AD/$1.bak_S1677_${2:0:8}"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$AD"/.*.py.s1677; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
inapp() { (cd "$AD" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B "$@" 2>&1); }
fails() { awk '/^FAILS /{n=$2} END{print (n==""?"x":n)}'; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  b=$(bak procroom.py "${FROM##*:}"); [ -f "$b" ] && \cp -p "$b" "$AD/procroom.py"
  find "$AD" -maxdepth 2 -name "procroom*.pyc" -delete 2>/dev/null
  "$SYSTEMCTL" restart "$ASVC" || true
  say "   back: procroom.py $(m5 "$AD/procroom.py" | cut -c1-8) (expected 5e33f6c1); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { local src="$1" dst="$2" p="$3" ref="$4" stg; stg="$AD/.$(basename "$dst").s1677"
  { cat "$src" > "$stg" && chmod --reference="$ref" "$stg" 2>/dev/null; chown --reference="$ref" "$stg" 2>/dev/null; [ "$(m5 "$stg")" = "$p" ]; } || restore "staging $(basename "$dst")"
  mv -f "$stg" "$dst" && [ "$(m5 "$dst")" = "$p" ] || restore "the read back of $(basename "$dst")"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ -n "$(pin procroom.py)" ] && [ -n "$(pin control_s1677.py)" ] || { say "!! [1/6] SUMS.md5 has no pin for procroom.py or the control - nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "$(m5 "$AD/procroom.py")" = "$(pin procroom.py)" ]; then say "$KIT: ALREADY INSTALLED (procroom.py $(pin procroom.py | cut -c1-8))"; exit 0; fi
[ "$(m5 "$AD/procroom.py")" = "${FROM##*:}" ] || stop "!! [1/6] procroom.py $(m5 "$AD/procroom.py" | cut -c1-8), expected 5e33f6c1 - changed since. STOP, nothing installed. Tell Claude."
for p in $STAY; do [ "$(m5 "$AD/${p%%:*}")" = "${p##*:}" ] || stop "!! [1/6] ${p%%:*} $(m5 "$AD/${p%%:*}" | cut -c1-8), expected $(echo "${p##*:}" | cut -c1-8) - changed since. STOP, nothing installed. Tell Claude."; done
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/app" "$SCR/ctl"
\cp -p "$KDIR/procroom.py" "$SCR/to/"; \cp -p "$KDIR/control_s1677.py" "$SCR/ctl/procroom.py"
\cp -p "$AD"/*.py "$AD"/*.js "$AD"/*.json "$SCR/app/" 2>/dev/null; \cp -p "$SCR/to/procroom.py" "$SCR/app/"
for f in "$SCR/to/procroom.py" "$KDIR"/walk_s1*.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/6] $(basename "$f") does not compile - nothing installed"; done
say "[2/6] everything compiles"
WK=$(apy "$KDIR/walk_s1677.py" --live "$AD" --files "$SCR/to"); FK=$(echo "$WK" | fails)
[ "$FK" = 0 ] || { echo "$WK" | grep -E "^FAIL|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the proof with the new file: $FK red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(apy "$KDIR/walk_s1677.py" --live "$AD" --files "$SCR/ctl" | fails)
[ "$FO" != x ] && [ "$FO" -ge 1 ] || stop "!! [3/6] the control (one layer dropped) fails ${FO} (at least 1 expected) - nothing installed"
W0=$(apy "$KDIR/walk_s1410.py" --live "$AD" --shared "$ROOT/shared" --files "$SCR/to" --mode kit | fails)
[ "$W0" = 0 ] || stop "!! [3/6] S1410's walk on the new file: $W0 red - nothing installed. Send a photo of this screen to Claude."
W1=$(apy "$KDIR/walk_s1406.py" --live "$AD" --shared "$ROOT/shared" --files "$SCR/to" --mode kit | fails)
[ "$W1" = 0 ] || stop "!! [3/6] S1406's walk on the new file: $W1 red - nothing installed. Send a photo of this screen to Claude."
say "[3/6] the proof: the new file answers byte for byte as the live one (the new procedure room off, on with Yuvika's challans home and the morning screen, on alone); the control ${FO} red; S1410's and S1406's walks green on it"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
b=$(bak procroom.py "${FROM##*:}"); { \cp -p "$AD/procroom.py" "$b" && [ "$(m5 "$b")" = "${FROM##*:}" ]; } || stop "!! [4/6] could not write the backup of procroom.py - nothing placed"
PLACING=1
place "$KDIR/procroom.py" "$AD/procroom.py" "$(pin procroom.py)" "$b"
EN=$(inapp -c "import procroom as s; print('loads:', s.VERSION, len(s.DDL))" | tail -1)
[ "$EN" = "loads: S1362 13" ] || restore "the new file does not load: $EN"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red after placing"
say "[4/6] procroom.py $(pin procroom.py | cut -c1-8) placed (backup $(basename "$b")); it loads"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /procroom); case "$o2" in 302|401|403) ;; *) restore "/procroom answered $o2 after the restart";; esac
o3=$(hz "$A_PORT" /procroom/morning); case "$o3" in 302|401|403) ;; *) restore "/procroom/morning answered $o3 after the restart";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|NOT opened|S1677|procroom S1362|procroom S14" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[5/6] $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, /procroom $o2, /procroom/morning $o3, the log clean"
say "[6/6] no data step in this kit"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1677.sh"
