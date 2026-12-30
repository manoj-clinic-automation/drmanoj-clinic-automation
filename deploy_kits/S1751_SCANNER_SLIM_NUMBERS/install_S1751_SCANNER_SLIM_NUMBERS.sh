#!/bin/bash
# =============================================================================
#  install_S1751_SCANNER_SLIM_NUMBERS.sh · kit S1751 (30-Dec-2026, Scan App session 826) · his 20:22: the old number takes a lot of space
#   /root/assetapp/scanner_full.js 575af8d7 -> TO: a saved bill's number is one thin line, then a small chip; no tiles on the page behind.
#   Nothing else changes; the switches stay as they are; no data step. (DRY=1: NOTHING written.)
# =============================================================================
set -u
KIT="S1751_SCANNER_SLIM_NUMBERS"
FA="575af8d7f18206d92f3704c20e558bd8"; FW="b936f0f3d184556aca3007f1a4bdf014"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AD="$ROOT/assetapp"; SH="$ROOT/shared"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1751_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/SUMS.md5"; }
BA="$AD/scanner_full.js.bak_S1751_575af8d7"
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD "$@"; else journalctl -u "$ASVC" -o cat --no-pager "$@" 2>/dev/null; fi; }
lastblock() { awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}'; }
badlines() { grep -iE "NOT (mounted|installed|wrapped|on|bound)|Traceback|Error:|failed" | sed -E 's/[0-9]+/N/g' | sort -u; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$AD"/.*.s1751; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
fails() { awk '/^FAILS /{n=$2} END{print (n==""?"x":n)}'; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BA" ] && \cp -p "$BA" "$AD/scanner_full.js"
  "$SYSTEMCTL" restart "$ASVC" || true
  say "   back: scanner_full.js $(m5 "$AD/scanner_full.js" | cut -c1-8) (expected 575af8d7); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { local src="$1" dst="$2" p="$3" ref="$4" stg; stg="$(dirname "$dst")/.$(basename "$dst").s1751"
  { cat "$src" > "$stg" && chmod --reference="$ref" "$stg" 2>/dev/null; chown --reference="$ref" "$stg" 2>/dev/null; [ "$(m5 "$stg")" = "$p" ]; } || restore "staging $(basename "$dst")"
  mv -f "$stg" "$dst" && [ "$(m5 "$dst")" = "$p" ] || restore "the read back of $(basename "$dst")"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in scanner_full.js walk_s1751_app.py copied_s1751.py; do [ -n "$(pin $f)" ] || { say "!! [1/6] SUMS.md5 has no pin for $f - nothing installed"; exit 1; }; done
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "$(m5 "$AD/scanner_full.js")" = "$(pin scanner_full.js)" ]; then
  say "$KIT: ALREADY INSTALLED (scanner_full.js $(pin scanner_full.js | cut -c1-8))"; exit 0; fi
need() { [ "$(m5 "$AD/$1")" = "$2" ] || stop "!! [1/6] $1 $(m5 "$AD/$1" | cut -c1-8), expected $(echo "$2" | cut -c1-8) - changed since. STOP, nothing installed. Tell Claude."; }
need scanner_full.js "$FA"; need scanner_widget.js "$FW"
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/old"
\cp -p "$KDIR/scanner_full.js" "$SCR/to/"; \cp -p "$AD/scanner_full.js" "$SCR/old/"
for f in "$KDIR/walk_s1751_app.py" "$KDIR/copied_s1751.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/6] $(basename "$f") does not compile - nothing installed"; done
CO=$(apy "$KDIR/copied_s1751.py" --widget "$AD/scanner_widget.js" --full "$KDIR/scanner_full.js"); FC=$(echo "$CO" | fails)
[ "$FC" = 0 ] || { echo "$CO" | grep -E "^FAIL|Traceback|Error" | head -4 | cut -c1-220; stop "!! [2/6] the copied functions: $FC red - nothing installed. Send a photo of this screen to Claude."; }
say "[2/6] everything compiles; $(echo "$CO" | sed -n 's/^PASS \([0-9]*\) functions.*/\1/p') functions are the live scanner's own text"
WA=$(apy "$KDIR/walk_s1751_app.py" --live "$AD" --shared "$SH" --files "$SCR/to"); FF=$(echo "$WA" | fails)
[ "$FF" = 0 ] || { echo "$WA" | grep -E "^FAIL|Traceback|Error" | head -6 | cut -c1-220; stop "!! [3/6] the app's walk: $FF red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(apy "$KDIR/walk_s1751_app.py" --live "$AD" --shared "$SH" --files "$SCR/old" | fails)
[ "$FO" != x ] && [ "$FO" -ge 1 ] || stop "!! [3/6] the control (the live files) fails ${FO} (at least 1 expected) - nothing installed"
say "[3/6] the app's walk green: $(echo "$WA" | sed -n 's/^PASS \([0-9]*\) pages.*/\1/p') pages as today; the control ${FO} red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
B0=$(alog -n 4000 | lastblock | badlines)
{ \cp -p "$AD/scanner_full.js" "$BA" && [ "$(m5 "$BA")" = "$FA" ]; } || stop "!! [4/6] could not write the backup - nothing placed"
PLACING=1
place "$KDIR/scanner_full.js" "$AD/scanner_full.js" "$(pin scanner_full.js)" "$BA"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red after placing"
say "[4/6] scanner_full.js $(pin scanner_full.js | cut -c1-8) placed (backup .bak_S1751_)"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /intake); case "$o2" in 302|401|403) ;; *) restore "/intake answered $o2 after the restart";; esac
o3=$(hz "$A_PORT" /scan/full.js); [ "$o3" = 200 ] || restore "/scan/full.js answered $o3 after the restart"
o4=$(hz "$A_PORT" /scan/widget.js); [ "$o4" = 200 ] || restore "/scan/widget.js answered $o4 after the restart"
sleep "${NAP:-3}"; B1=$(alog --since "@$T0" | lastblock | badlines)
NEWBAD=$(comm -13 <(echo "$B0") <(echo "$B1") | sed '/^$/d' | head -3)
[ -z "$NEWBAD" ] || restore "the service log after the restart has a new line: $(echo "$NEWBAD" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[5/6] $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, /intake $o2, the new scanner $o3, today's scanner $o4, no new line in the log"
say "[6/6] no data step; the switches stay as he left them"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1751.sh"
